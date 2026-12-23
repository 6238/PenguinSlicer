//! Ctrl-C before the connector runs. It ends the program at once, except between the two
//! renames of an update, when it waits for them: ending there would leave the folder with no
//! program. On Windows the program that waits for the one it was replaced by ignores it, since
//! the window sends Ctrl-C to both.

use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Mutex, MutexGuard, PoisonError};

use crate::screen::say;

pub const INTERRUPTED: i32 = 130;
const STOPPING: &str = "The printer connector is stopping.";

static WHOLE: Mutex<()> = Mutex::new(());
static ASKED: AtomicBool = AtomicBool::new(false);
static IGNORED: AtomicBool = AtomicBool::new(false);

/// Take over Ctrl-C (and the window's closing). The handler runs on a thread of its own.
pub fn listen() {
    // A failure leaves the system's own rule, which ends the program.
    let _ = ctrlc::set_handler(|| {
        if IGNORED.load(Ordering::SeqCst) {
            return;
        }
        ASKED.store(true, Ordering::SeqCst);
        let _whole = whole();
        stop();
    });
}

fn whole() -> MutexGuard<'static, ()> {
    WHOLE.lock().unwrap_or_else(PoisonError::into_inner)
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
