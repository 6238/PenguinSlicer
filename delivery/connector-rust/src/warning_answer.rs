//! A person's answer to the warning a print is paused on, from `warning_answer.py`: the rule by which
//! its message may go, and what a report says of a pause.
//!
//! The message goes at most once for each answer, and only while the printer's report, taken again at
//! that moment, shows the very pause it is for. One pause takes one message, whatever answer names it:
//! the pause last answered is remembered until a report shows that the printer left it. An answer that
//! cannot go at once is held for good. It waits only for want of a recent report.

use serde_json::Value;

use crate::print_sighting::Sight;
use crate::printer_report::Report;
use crate::relay_client::{WarningAsked, is_mark};

/// A pause, as the report shows it: the fault's number and its mark.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Pause {
    pub print_error: i64,
    pub mark: String,
}

/// None when the message may go now, else why not, in a word. `known`: what is known of the printer is
/// whole and fresh. `stopped`: the watch this process sent a stop under. `answered`: the pause it last
/// answered.
pub fn why_held(
    answer: &WarningAsked,
    sight: &Sight,
    known: bool,
    report: &Report,
    stopped: Option<&str>,
    answered: Option<&Pause>,
) -> Option<&'static str> {
    if !known {
        return Some("not_known");
    }
    if sight.watch.as_ref().is_none_or(|watch| watch.id != answer.watch) {
        return Some("another_watch");
    }
    if stopped == Some(&answer.watch) {
        return Some("stop_sent");
    }
    if main_state(report) != Some("PAUSE") {
        return Some("not_paused");
    }
    match pause_of(report) {
        Some(pause) if pause.print_error == answer.print_error && pause.mark == answer.mark => {
            (answered == Some(&pause)).then_some("already_answered")
        }
        _ => Some("another_pause"),
    }
}

fn main_state(report: &Report) -> Option<&str> {
    report.get("gcode_state")?.as_str()
}

/// The pause a paused print's report shows. None when it does not say both of it.
pub fn pause_of(report: &Report) -> Option<Pause> {
    if main_state(report) != Some("PAUSE") {
        return None;
    }
    let mark = report.get("err")?.as_str()?.to_uppercase();
    let print_error = report.get("print_error")?.as_i64()?.rem_euclid(1 << 32);
    is_mark(&mark).then_some(Pause { print_error, mark })
}

/// Whether the report shows that the printer left this pause. Not when it does not say.
pub fn left(report: &Report, pause: &Pause) -> bool {
    match main_state(report) {
        None | Some("") => false,
        Some("PAUSE") => pause_of(report).is_some_and(|shown| shown != *pause),
        Some(_) => true,
    }
}

/// The report's `job_id`, which the message carries back; `0` when it gives none.
pub fn job_id(report: &Report) -> &str {
    let is_number = |text: &&str| (1..=20).contains(&text.len()) && text.bytes().all(|b| b.is_ascii_digit());
    report.get("job_id").and_then(Value::as_str).filter(is_number).unwrap_or("0")
}

#[cfg(test)]
mod tests {
    use serde_json::json;

    use super::*;
    use crate::ports::WarningAnswer;
    use crate::print_sighting::Watch;
    use crate::telemetry::fields;

    const MARK: &str = "0300800300010001";

    fn paused(print_error: i64, mark: &str) -> Report {
        fields(json!({"gcode_state": "PAUSE", "print_error": print_error, "err": mark, "job_id": "41"}))
    }

    #[test]
    fn the_message_goes_only_for_the_pause_the_answer_is_for() {
        let answer = WarningAsked {
            id: "a1".into(),
            watch: "w1".into(),
            answer: WarningAnswer::Ignore,
            print_error: 7,
            mark: MARK.into(),
            printer: None,
        };
        let watch = |id: &str| Watch { id: id.into(), name: "a".into(), began: 0.0, job: None };
        let sight = |id: &str| Sight { watch: Some(watch(id)), known: true, ..Sight::default() };
        let why = |sight: &Sight, known, report: &Report, stopped, answered| {
            why_held(&answer, sight, known, report, stopped, answered)
        };
        let (this, other) = (sight("w1"), sight("w2"));
        let report = paused(7, MARK);
        let pause = pause_of(&report);
        let before = Pause { print_error: 8, mark: MARK.into() };
        assert_eq!(why(&this, true, &report, None, None), None);
        assert_eq!(why(&this, true, &report, Some("w0"), Some(&before)), None);
        assert_eq!(why(&this, false, &report, None, None), Some("not_known"));
        assert_eq!(why(&other, true, &report, None, None), Some("another_watch"));
        assert_eq!(why(&Sight::default(), true, &report, None, None), Some("another_watch"));
        assert_eq!(why(&this, true, &report, Some("w1"), None), Some("stop_sent"));
        let running = fields(json!({"gcode_state": "RUNNING", "print_error": 7, "err": MARK}));
        assert_eq!(why(&this, true, &running, None, None), Some("not_paused"));
        assert_eq!(why(&this, true, &paused(8, MARK), None, None), Some("another_pause"));
        assert_eq!(why(&this, true, &paused(7, "0300800300010002"), None, None), Some("another_pause"));
        assert_eq!(why(&this, true, &paused(7, "?"), None, None), Some("another_pause"));
        assert_eq!(why(&this, true, &report, None, pause.as_ref()), Some("already_answered"));
    }

    #[test]
    fn what_a_report_says_of_a_pause() {
        let pause = Pause { print_error: 0xFFFF_FFFF, mark: "0300ABCDE".into() };
        assert_eq!(pause_of(&paused(-1, "0300abcde")), Some(pause.clone()));
        assert!(!left(&paused(-1, "0300ABCDE"), &pause));
        assert!(left(&paused(5, "0300ABCDE"), &pause));
        // A paused report that does not say which, and one with no state, show nothing.
        assert!(!left(&fields(json!({"gcode_state": "PAUSE"})), &pause));
        assert!(!left(&Report::new(), &pause));
        assert!(left(&fields(json!({"gcode_state": "RUNNING"})), &pause));
        assert_eq!(job_id(&paused(1, MARK)), "41");
        for other in [json!(41), json!("4 1"), json!(""), json!("123456789012345678901")] {
            assert_eq!(job_id(&fields(json!({ "job_id": other }))), "0");
        }
    }
}
