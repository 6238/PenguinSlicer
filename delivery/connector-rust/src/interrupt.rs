//! Ctrl-C. Before the connector runs it ends the program at once, except between the two
//! renames of an update, when it waits for them: ending there would leave the folder with no
//! program. Once the connector runs, the first asks it to stop and every later one is ignored. On
//! Windows the program that waits for the one it was replaced by ignores it, since the window sends
//! Ctrl-C to both.

use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Mutex, MutexGuard, PoisonError};

use crate::ports::Stop;
use crate::screen::say;

pub const INTERRUPTED: i32 = 130;
const STOPPING: &str = "The printer connector is stopping.";

/// What Ctrl-C finds. The program has one, and each test its own.
struct Presses {
    /// Held through what a Ctrl-C must not end.
    whole: Mutex<()>,
    /// What the first Ctrl-C asks to stop, once the connector runs.
    running: Mutex<Option<Stop>>,
    asked: AtomicBool,
    ignored: AtomicBool,
}

static CTRL_C: Presses = Presses::new();

impl Presses {
    const fn new() -> Self {
        Self {
            whole: Mutex::new(()),
            running: Mutex::new(None),
            asked: AtomicBool::new(false),
            ignored: AtomicBool::new(false),
        }
    }

    fn whole(&self) -> MutexGuard<'_, ()> {
        self.whole.lock().unwrap_or_else(PoisonError::into_inner)
    }

    fn running(&self) -> MutexGuard<'_, Option<Stop>> {
        self.running.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// Do `work` whole; what it gave, and whether a Ctrl-C ends the program now. A connector that runs
    /// ends by itself, asked by that Ctrl-C's own thread.
    fn held_off<T>(&self, work: impl FnOnce() -> T) -> (T, bool) {
        let whole = self.whole();
        let done = work();
        drop(whole);
        let ends = self.asked.load(Ordering::SeqCst) && self.running().is_none();
        (done, ends)
    }

    /// One Ctrl-C. Whether it ends the program at once.
    fn pressed(&self, say: impl Fn(&str)) -> bool {
        if self.ignored.load(Ordering::SeqCst) {
            return false;
        }
        let again = self.asked.swap(true, Ordering::SeqCst);
        let _whole = self.whole();
        let running = self.running();
        let Some(stop) = &*running else { return true };
        if !again {
            say(STOPPING);
            stop.ask();
        }
        false
    }
}

/// Take over Ctrl-C (and the window's closing). The handler runs on a thread of its own.
pub fn listen() {
    // A failure leaves the system's own rule, which ends the program.
    let _ = ctrlc::set_handler(|| {
        if CTRL_C.pressed(say) {
            stop();
        }
    });
}

/// From now on Ctrl-C asks `stop`.
pub fn asks(stop: &Stop) {
    let _whole = CTRL_C.whole();
    *CTRL_C.running() = Some(stop.clone());
}

/// From now on it ends the program at once again.
pub fn ends() {
    *CTRL_C.running() = None;
}

fn stop() -> ! {
    say(STOPPING);
    std::process::exit(INTERRUPTED);
}

/// Do `work` whole: a Ctrl-C meanwhile ends the program, or asks the connector to stop, only after it.
pub fn held_off<T>(work: impl FnOnce() -> T) -> T {
    let (done, ends) = CTRL_C.held_off(work);
    if ends {
        stop();
    }
    done
}

/// Ignore Ctrl-C from now on.
pub fn ignore() {
    CTRL_C.ignored.store(true, Ordering::SeqCst);
}

/// Whether someone pressed Ctrl-C.
pub fn asked() -> bool {
    CTRL_C.asked.load(Ordering::SeqCst)
}

#[cfg(test)]
mod tests {
    use std::cell::Cell;

    use super::*;

    #[test]
    fn it_ends_the_program_until_the_connector_runs_and_then_asks_it_once() {
        let said = Cell::new(0);
        let say = |_: &str| said.set(said.get() + 1);
        let presses = Presses::new();
        assert!(presses.pressed(say));

        let (presses, stop) = (Presses::new(), Stop::default());
        *presses.running() = Some(stop.clone());
        assert!(!presses.pressed(say) && stop.asked());
        // A later one never ends the program before its last reports.
        assert!(!presses.pressed(say) && !presses.pressed(say));
        assert_eq!(said.get(), 1);

        // One that comes between an update's renames ends the program after them, but not a connector
        // that runs: that one still has its last reports to send.
        presses.asked.store(false, Ordering::SeqCst);
        let pressed = |presses: &Presses| presses.held_off(|| presses.asked.store(true, Ordering::SeqCst)).1;
        assert!(!pressed(&presses));
        *presses.running() = None;
        assert!(pressed(&presses) && presses.held_off(|| ()).1);

        let presses = Presses::new();
        presses.ignored.store(true, Ordering::SeqCst);
        assert!(!presses.pressed(say));
    }
}
