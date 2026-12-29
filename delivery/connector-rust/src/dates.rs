//! The dates and times the connector writes: on this computer's clock for the screen and the log
//! file, and in UTC for the reports.

/// The date and time on this computer's clock, `2026-12-04 20:51:07`, of `seconds` since 1970.
pub fn stamp(seconds: f64) -> String {
    let [year, month, day, hour, minute, second] = local(seconds);
    format!("{year:04}-{month:02}-{day:02} {hour:02}:{minute:02}:{second:02}")
}

/// The time of day as a person says it, `8:51 pm`.
pub fn time_of_day(seconds: f64) -> String {
    let [_, _, _, hour, minute, _] = local(seconds);
    said(hour, minute)
}

fn said(hour: i64, minute: i64) -> String {
    let half = if hour < 12 { "am" } else { "pm" };
    format!("{}:{minute:02} {half}", if hour % 12 == 0 { 12 } else { hour % 12 })
}

/// UTC to the millisecond, `2026-12-05T04:51:07.250Z`: when a report was noted.
pub fn utc(seconds: f64) -> String {
    let whole = seconds.floor();
    let micros = ((seconds - whole) * 1e6).round_ties_even() as i64;
    let (since, millis) = (whole as i64 + micros / 1_000_000, micros % 1_000_000 / 1000);
    let (days, second) = (since.div_euclid(86_400), since.rem_euclid(86_400));
    // A year that begins in March ends with its leap day, and 400 of them are 146,097 days.
    let from_0000 = days + 719_468;
    let (era, day) = (from_0000.div_euclid(146_097), from_0000.rem_euclid(146_097));
    let year = (day - day / 1460 + day / 36_524 - day / 146_096) / 365;
    let day = day - (365 * year + year / 4 - year / 100);
    let month = (5 * day + 2) / 153;
    let (day, month) = (day - (153 * month + 2) / 5 + 1, if month < 10 { month + 3 } else { month - 9 });
    let year = year + era * 400 + i64::from(month <= 2);
    let (hour, minute, second) = (second / 3600, second / 60 % 60, second % 60);
    format!("{year:04}-{month:02}-{day:02}T{hour:02}:{minute:02}:{second:02}.{millis:03}Z")
}

/// A build time in UTC, `2026-12-05T22:03:11Z`, on this computer's clock: `Sat 2026-12-05 14:03 PST`.
pub fn built(time: &str) -> Option<String> {
    let seconds = seconds_of(time)?;
    let [year, month, day, hour, minute, second] = local(seconds as f64);
    let day_number = days(year, month, day);
    // The first of January 1970 was a Thursday.
    let weekday = ["Thu", "Fri", "Sat", "Sun", "Mon", "Tue", "Wed"][day_number.rem_euclid(7) as usize];
    let ahead = (day_number * 86_400 + hour * 3600 + minute * 60 + second - seconds) / 60;
    let zone = zone(seconds).unwrap_or_else(|| {
        let sign = if ahead < 0 { '-' } else { '+' };
        format!("UTC{sign}{:02}:{:02}", ahead.abs() / 60, ahead.abs() % 60)
    });
    Some(format!("{weekday} {year:04}-{month:02}-{day:02} {hour:02}:{minute:02} {zone}"))
}

/// Seconds since 1970 of a time in UTC to the second.
fn seconds_of(time: &str) -> Option<i64> {
    let form: String = time.chars().map(|c| if c.is_ascii_digit() { '0' } else { c }).collect();
    if form != "0000-00-00T00:00:00Z" {
        return None;
    }
    let part = |from: usize, to: usize| time[from..to].parse::<i64>().ok();
    let seconds = part(11, 13)? * 3600 + part(14, 16)? * 60 + part(17, 19)?;
    Some(days(part(0, 4)?, part(5, 7)?, part(8, 10)?) * 86_400 + seconds)
}

/// The days from the first of January 1970 to a date.
fn days(year: i64, month: i64, day: i64) -> i64 {
    // As in `utc`, a year begins in March.
    let (year, month) = if month > 2 { (year, month - 3) } else { (year - 1, month + 9) };
    365 * year + year.div_euclid(4) - year.div_euclid(100)
        + year.div_euclid(400)
        + (153 * month + 2) / 5
        + day
        - 1
        - 719_468
}

/// The letters of this computer's time zone at that moment, where the system has them.
#[cfg(unix)]
fn zone(seconds: i64) -> Option<String> {
    let mut parts: libc::tm = unsafe { std::mem::zeroed() };
    unsafe { libc::localtime_r(&(seconds as libc::time_t), &mut parts) };
    if parts.tm_zone.is_null() {
        return None;
    }
    let zone = unsafe { std::ffi::CStr::from_ptr(parts.tm_zone) }.to_str().ok()?;
    zone.starts_with(|first: char| first.is_ascii_alphabetic()).then(|| zone.to_owned())
}

#[cfg(windows)]
fn zone(_: i64) -> Option<String> {
    None
}

/// The year, month, day, hour, minute and second on this computer's clock.
#[cfg(unix)]
fn local(seconds: f64) -> [i64; 6] {
    let mut parts: libc::tm = unsafe { std::mem::zeroed() };
    let time = seconds.floor() as libc::time_t;
    unsafe { libc::localtime_r(&time, &mut parts) };
    [parts.tm_year + 1900, parts.tm_mon + 1, parts.tm_mday, parts.tm_hour, parts.tm_min, parts.tm_sec]
        .map(i64::from)
}

#[cfg(windows)]
fn local(seconds: f64) -> [i64; 6] {
    use windows_sys::Win32::Foundation::FILETIME;
    use windows_sys::Win32::System::Time::{FileTimeToSystemTime, SystemTimeToTzSpecificLocalTime};

    /// From the start of 1601 to that of 1970, and in a second.
    const TO_1970: u64 = 116_444_736_000_000_000;
    const IN_A_SECOND: u64 = 10_000_000;
    let since = seconds.floor().max(0.0) as u64 * IN_A_SECOND + TO_1970;
    let time = FILETIME { dwLowDateTime: since as u32, dwHighDateTime: (since >> 32) as u32 };
    let (mut utc, mut own) = unsafe { (std::mem::zeroed(), std::mem::zeroed()) };
    unsafe {
        FileTimeToSystemTime(&time, &mut utc);
        SystemTimeToTzSpecificLocalTime(std::ptr::null(), &utc, &mut own);
    }
    [own.wYear, own.wMonth, own.wDay, own.wHour, own.wMinute, own.wSecond].map(i64::from)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_time_of_day_in_words() {
        let times = [(20, 51), (0, 5), (12, 0), (9, 30)].map(|(hour, minute)| said(hour, minute));
        assert_eq!(times, ["8:51 pm", "12:05 am", "12:00 pm", "9:30 am"]);
    }

    /// Each as Python's `datetime` gives it.
    #[test]
    fn a_reports_date_is_utc_to_the_millisecond() {
        for (seconds, date) in [
            (0.0, "1970-01-01T00:00:00.000Z"),
            (1_766_500_000.250_9, "2025-12-23T14:26:40.250Z"),
            (951_782_400.0, "2000-02-29T00:00:00.000Z"),
            (1_709_251_199.999_999_9, "2024-03-01T00:00:00.000Z"),
            (4_107_542_399.5, "2100-02-28T23:59:59.500Z"),
            (4_107_542_400.0, "2100-03-01T00:00:00.000Z"),
        ] {
            assert_eq!(utc(seconds), date);
        }
    }

    #[test]
    fn a_build_time_is_shown_on_this_computers_clock() {
        for time in ["1970-01-01T00:00:00Z", "2000-02-29T12:00:00Z", "2026-12-05T22:03:11Z"] {
            let seconds = seconds_of(time).unwrap() as f64;
            assert_eq!(utc(seconds), time.replace('Z', ".000Z"));
            let shown = built(time).unwrap();
            let words: Vec<_> = shown.split(' ').collect();
            assert_eq!([words[1], words[2]].join(" "), stamp(seconds)[..16], "{shown}");
            assert!(words.len() == 4 && !words[3].is_empty(), "{shown}");
        }
        assert_eq!(days(2026, 12, 5).rem_euclid(7), 2, "a Saturday");
        for wrong in ["", "at a time not known", "2026-12-05 22:03:11", "2026-12-05T22:03:11.5Z"] {
            assert_eq!(built(wrong), None);
        }
    }

    /// The one test of the computer's own time zone: both ways of saying a moment agree to the minute's
    /// second, whatever the zone.
    #[test]
    fn the_date_on_the_computers_clock_has_the_form_of_the_design() {
        let shown = stamp(1_766_500_007.9);
        let form: String = shown.chars().map(|c| if c.is_ascii_digit() { '0' } else { c }).collect();
        assert_eq!((form.as_str(), &shown[17..]), ("0000-00-00 00:00:00", "47"));
        assert!(time_of_day(1_766_500_007.9).ends_with(['m']));
    }
}
