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

static WHOLE: Mutex<()> = Mutex::new(());
/// What the first Ctrl-C asks to stop, once the connector runs.
static RUNNING: Mutex<Option<Stop>> = Mutex::new(None);
static ASKED: AtomicBool = AtomicBool::new(false);
static IGNORED: AtomicBool = AtomicBool::new(false);

/// Take over Ctrl-C (and the window's closing). The handler runs on a thread of its own.
pub fn listen() {
    // A failure leaves the system's own rule, which ends the program.
    let _ = ctrlc::set_handler(|| {
        if IGNORED.load(Ordering::SeqCst) {
            return;
        }
        let again = ASKED.swap(true, Ordering::SeqCst);
        let _whole = whole();
        if let Some(running) = &*running() {
            if !again {
                say(STOPPING);
                running.ask();
            }
            return;
        }
        stop();
    });
}

fn whole() -> MutexGuard<'static, ()> {
    WHOLE.lock().unwrap_or_else(PoisonError::into_inner)
}

fn running() -> MutexGuard<'static, Option<Stop>> {
    RUNNING.lock().unwrap_or_else(PoisonError::into_inner)
}

/// From now on Ctrl-C asks `stop`.
pub fn asks(stop: &Stop) {
    let _whole = whole();
    *running() = Some(stop.clone());
}

/// From now on it ends the program at once again.
pub fn ends() {
    *running() = None;
}

fn stop() -> ! {
    say(STOPPING);
    std::process::exit(INTERRUPTED);
}

/// Do `work` whole: a Ctrl-C meanwhile ends the program only after it.
pub fn held_off<T>(work: impl FnOnce() -> T) -> T {
    let guard = whole();
    let done = work();
    drop(guard);
    if ASKED.load(Ordering::SeqCst) {
        stop();
    }
    done
}

/// Ignore Ctrl-C from now on.
pub fn ignore() {
    IGNORED.store(true, Ordering::SeqCst);
}

/// Whether someone pressed Ctrl-C.
pub fn asked() -> bool {
    ASKED.load(Ordering::SeqCst)
}
