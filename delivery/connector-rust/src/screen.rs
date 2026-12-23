//! Lines on the connector's screen: the local date and time, then the sentence, as the Python
//! connector writes them.

use std::io::Write;

/// Say one line. A window that is gone stops nothing.
pub fn say(line: &str) {
    let mut out = std::io::stdout().lock();
    let _ = writeln!(out, "{} {line}", stamp());
    let _ = out.flush();
}

fn form(year: i64, month: i64, day: i64, hour: i64, minute: i64, second: i64) -> String {
    format!("{year:04}-{month:02}-{day:02} {hour:02}:{minute:02}:{second:02}")
}

#[cfg(unix)]
fn stamp() -> String {
    let mut parts: libc::tm = unsafe { std::mem::zeroed() };
    unsafe {
        let now = libc::time(std::ptr::null_mut());
        libc::localtime_r(&now, &mut parts);
    }
    form(
        i64::from(parts.tm_year) + 1900,
        i64::from(parts.tm_mon) + 1,
        parts.tm_mday.into(),
        parts.tm_hour.into(),
        parts.tm_min.into(),
        parts.tm_sec.into(),
    )
}

#[cfg(windows)]
fn stamp() -> String {
    let mut now = unsafe { std::mem::zeroed() };
    unsafe { windows_sys::Win32::System::SystemInformation::GetLocalTime(&mut now) };
    form(
        now.wYear.into(),
        now.wMonth.into(),
        now.wDay.into(),
        now.wHour.into(),
        now.wMinute.into(),
        now.wSecond.into(),
    )
}
