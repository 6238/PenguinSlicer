//! Lines on the connector's screen: the local date and time, then the sentence, as the Python
//! connector writes them.

use std::io::Write;
use std::time::{SystemTime, UNIX_EPOCH};

use crate::dates::stamp;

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
