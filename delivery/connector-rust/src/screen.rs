//! Lines on the connector's screen: the local date and time, then the sentence, as the Python
//! connector writes them.

use std::io::Write;
use std::sync::{Arc, OnceLock};
use std::time::{SystemTime, UNIX_EPOCH};

use crate::dates::stamp;
use crate::secrets::Secrets;

/// What a fault's own words are cleaned of, once a command knows it.
static SECRETS: OnceLock<Arc<Secrets>> = OnceLock::new();

pub fn hide(secrets: &Arc<Secrets>) {
    let _ = SECRETS.set(secrets.clone());
}

/// A text with a fault's own words in it, which may hold anything, as it may be shown.
pub fn cleaned(text: &str) -> String {
    SECRETS.get().map_or_else(|| text.to_owned(), |secrets| secrets.screen(text))
}

/// Say one line. A window that is gone stops nothing.
pub fn say(line: &str) {
    let now = SystemTime::now().duration_since(UNIX_EPOCH).map_or(0.0, |since| since.as_secs_f64());
    show(&format!("{} {line}", stamp(now)));
}

/// Show a line that has its date.
pub fn show(line: &str) {
    let mut out = std::io::stdout().lock();
    let _ = writeln!(out, "{line}");
    let _ = out.flush();
}

/// Keep the window of a program that a double-click started until Enter is pressed, so that what it
/// said last can be read: Windows closes it with the program. In a window that was there before, and
/// on the other systems, it does nothing.
pub fn keep_window() {
    #[cfg(windows)]
    if alone_in_its_window() {
        crate::interrupt::ends();
        show("Press Enter to close this window.");
        let _ = std::io::stdin().lines().next();
    }
}

/// No other program is in this window: the system made it for this one.
#[cfg(windows)]
fn alone_in_its_window() -> bool {
    use windows_sys::Win32::System::Console::GetConsoleProcessList;
    let mut programs = [0u32; 2];
    unsafe { GetConsoleProcessList(programs.as_mut_ptr(), 2) == 1 }
}
