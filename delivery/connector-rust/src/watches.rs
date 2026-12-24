//! What becomes a report only over time, from the watches of `telemetry.py`: PenguinSlicer out of reach,
//! a printer's connection, and a wait that took too long. The first two also say one line on the screen
//! when a silence begins and one when it ends.

use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use serde_json::{Value, json};

use crate::log_file::first_line;
use crate::ports::{Clock, Lasting, PrinterEvent, Tell};
use crate::printer_link::Hears;
use crate::python_json::float;
use crate::relay_client::RelayError;
use crate::telemetry::{fields, round};
use crate::telling::after;

/// The computer's clock going this much further than the connector's in a wait: the computer slept.
const SLEPT_S: f64 = 30.0;
/// A wait this much longer than asked is late, said at most once in `LATE_EVERY_S`.
const LATE_S: f64 = 5.0;
const LATE_EVERY_S: f64 = 600.0;

fn held<T>(state: &Mutex<T>) -> MutexGuard<'_, T> {
    state.lock().unwrap_or_else(PoisonError::into_inner)
}

fn note(tell: &dyn Tell, kind: &str, text: &str, given: Value) {
    tell.note(kind, text, fields(given));
}

/// The condition that `who` does not answer.
fn silence(tell: &dyn Tell, key: &str, who: &str) -> Arc<dyn Lasting> {
    let back = who.to_owned();
    let ended = move |seconds| format!("{back} is answering again, {}.", after(seconds));
    tell.lasting(key, &format!("{who} has not answered since {{since}}."), Box::new(ended))
}

// -- PenguinSlicer ----------------------------------------------------------------------------

/// PenguinSlicer out of reach. The report is noted once it answers again.
pub struct RelayWatch {
    tell: Arc<dyn Tell>,
    clock: Arc<dyn Clock>,
    silence: Arc<dyn Lasting>,
    failing: Mutex<Option<Failing>>,
}

struct Failing {
    since: f64,
    failures: u64,
    reason: &'static str,
    detail: String,
}

impl RelayWatch {
    pub fn new(tell: Arc<dyn Tell>, clock: Arc<dyn Clock>) -> Self {
        let silence = silence(&*tell, "server", "PenguinSlicer");
        Self { tell, clock, silence, failing: Mutex::default() }
    }

    /// A request got no answer of PenguinSlicer's.
    pub fn failed(&self, error: &RelayError) {
        let now = self.clock.now();
        let mut failing = held(&self.failing);
        let (since, failures) =
            failing.as_ref().map_or((now, 0), |failing| (failing.since, failing.failures));
        let detail = first_line(&error.to_string()).to_owned();
        *failing = Some(Failing { since, failures: failures + 1, reason: relay_reason(error), detail });
        self.silence.begin();
    }

    pub fn answered(&self) {
        let mut failing = held(&self.failing);
        let Some(Failing { since, failures, reason, detail }) = failing.take() else { return };
        let for_s = round(self.clock.now() - since, 1);
        let text = format!(
            "PenguinSlicer answered again after {} s and {failures} failed request(s); the last: {detail}",
            float(for_s)
        );
        let given = json!({"for_s": for_s, "failures": failures, "last_reason": reason, "detail": detail});
        note(&*self.tell, "relay_unreachable", &text, given);
        self.silence.end();
    }
}

/// `last_reason` of the report `relay_unreachable`.
pub fn relay_reason(error: &RelayError) -> &'static str {
    if matches!(error, RelayError::Challenge(_)) {
        return "challenge";
    }
    let text = error.to_string();
    let says = |words: &str| text.contains(words);
    if says(" answered 5") && says("failed)") {
        "http_5xx"
    } else if says("in time") {
        "timeout"
    } else if says("refused") {
        "refused"
    } else if says("TLS") {
        "tls"
    } else if says("DNS") {
        "name"
    } else {
        "other"
    }
}

// -- a printer --------------------------------------------------------------------------------

/// A printer's connection: each try, its end, a loss, and the first connection after one.
pub struct PrinterWatch {
    tell: Arc<dyn Tell>,
    clock: Arc<dyn Clock>,
    silence: Arc<dyn Lasting>,
    state: Mutex<PrinterState>,
}

struct PrinterState {
    address: String,
    found_by: String,
    /// The tries since the last connection.
    attempt: u64,
    attempt_at: Option<f64>,
    connected_at: Option<f64>,
    lost_at: Option<f64>,
}

impl PrinterWatch {
    /// `tell` is the printer's own (`PrinterTell`), and `name` its name in PenguinSlicer, when it has one.
    pub fn new(
        tell: Arc<dyn Tell>,
        clock: Arc<dyn Clock>,
        address: &str,
        found_by: &str,
        name: &str,
    ) -> Self {
        let silence = silence(&*tell, "printer", if name.is_empty() { "The printer" } else { name });
        let state = PrinterState {
            address: address.into(),
            found_by: found_by.into(),
            attempt: 0,
            attempt_at: None,
            connected_at: None,
            lost_at: None,
        };
        Self { tell, clock, silence, state: Mutex::new(state) }
    }

    /// The printer is at another address from now on.
    pub fn moved(&self, address: &str, found_by: &str) {
        let mut state = held(&self.state);
        (state.address, state.found_by) = (address.into(), found_by.into());
    }
}

impl Hears for PrinterWatch {
    fn event(&self, event: &PrinterEvent, report_age_s: Option<u64>) {
        let now = self.clock.now();
        let mut state = held(&self.state);
        let state = &mut *state;
        let address = &state.address;
        let took_ms = state.attempt_at.map(|at| ((now - at) * 1000.0) as u64);
        let given = |detail: &str| Some(detail.to_owned()).filter(|detail| !detail.is_empty());
        let why = |reason: &str, detail: &str| {
            if detail.is_empty() { format!("({reason})") } else { format!("({reason}: {detail})") }
        };
        match event {
            PrinterEvent::Attempting => {
                state.attempt += 1;
                state.attempt_at = Some(now);
                let attempt = state.attempt;
                let text = format!("connecting to the printer at {address} (attempt {attempt})");
                let given =
                    json!({"attempt": attempt, "printer_address": address, "found_by": state.found_by});
                note(&*self.tell, "printer_connecting", &text, given);
            }
            PrinterEvent::Failed { reason, detail, next_try_s } => {
                let next = next_try_s.map(|wait| format!("; trying again in {wait} s")).unwrap_or_default();
                let why = why(reason.word(), detail);
                let text = format!("the printer at {address} did not answer {why}{next}");
                let given = json!({
                    "attempt": state.attempt, "reason": reason.word(), "took_ms": took_ms,
                    "next_try_s": next_try_s, "detail": given(detail),
                });
                note(&*self.tell, "printer_connect_failed", &text, given);
                self.silence.begin();
            }
            PrinterEvent::Connected { tls_version } => {
                let attempt = state.attempt;
                let text = format!("connected to the printer at {address}");
                let given = json!({"attempt": attempt, "took_ms": took_ms, "tls_version": tls_version});
                note(&*self.tell, "printer_connected", &text, given);
                if let Some(lost_at) = state.lost_at.take() {
                    let away = now - lost_at;
                    let text = format!("the printer at {address} answered again after {} s", away as u64);
                    let given = json!({"out_of_reach_s": round(away, 1), "attempts": attempt});
                    note(&*self.tell, "printer_reconnected", &text, given);
                }
                self.silence.end();
                (state.connected_at, state.attempt) = (Some(now), 0);
            }
            PrinterEvent::Lost { detail } => {
                let Some(connected_at) = state.connected_at.take() else { return };
                let text = format!("the printer at {address} stopped answering {}", why("other", detail));
                let given = json!({
                    "connected_s": round(now - connected_at, 1), "reason": "other",
                    "last_document_age_s": report_age_s, "detail": given(detail),
                });
                note(&*self.tell, "printer_connection_lost", &text, given);
                state.lost_at = Some(now);
                self.silence.begin();
            }
            _ => {}
        }
    }
}

// -- a wait -----------------------------------------------------------------------------------

/// Looks at both clocks round a wait: whether the computer slept in it, and whether it was late.
pub struct LoopWatch {
    tell: Arc<dyn Tell>,
    clock: Arc<dyn Clock>,
    late_at: Mutex<Option<f64>>,
}

/// Both clocks before the wait.
pub struct Look {
    now: f64,
    wall: f64,
}

impl LoopWatch {
    pub fn new(tell: Arc<dyn Tell>, clock: Arc<dyn Clock>) -> Self {
        Self { tell, clock, late_at: Mutex::default() }
    }

    pub fn before(&self) -> Look {
        Look { now: self.clock.now(), wall: self.clock.wall() }
    }

    /// The wait is over: `asked_s` of it were asked, in `doing`.
    pub fn after(&self, look: &Look, asked_s: f64, doing: &str) {
        let now = self.clock.now();
        let took = now - look.now;
        let slept = self.clock.wall() - look.wall - took;
        if slept > SLEPT_S {
            let slept = round(slept, 1);
            let text = format!("the computer slept for {} s", float(slept));
            note(&*self.tell, "computer_slept", &text, json!({"slept_s": slept}));
        }
        let mut late_at = held(&self.late_at);
        if took - asked_s > LATE_S && late_at.is_none_or(|at| now - at >= LATE_EVERY_S) {
            *late_at = Some(now);
            let (asked, took) = (round(asked_s, 3), round(took, 3));
            let text = format!("a wait of {} s took {} s ({doing})", float(asked), float(took));
            note(
                &*self.tell,
                "connector_late",
                &text,
                json!({"asked_s": asked, "took_s": took, "doing": doing}),
            );
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::fakes::{FakeClock, FakeTell, Told};
    use crate::ports::ConnectReason;

    /// The events noted, each with its fields.
    fn noted(tell: &FakeTell) -> Vec<(String, Value)> {
        let note = |told| match told {
            Told::Note { kind, fields, .. } => Some((kind, Value::Object(fields))),
            _ => None,
        };
        tell.told().into_iter().filter_map(note).collect()
    }

    fn texts(tell: &FakeTell) -> Vec<String> {
        let text = |told| if let Told::Note { text, .. } = told { Some(text) } else { None };
        tell.told().into_iter().filter_map(text).collect()
    }

    #[test]
    fn penguinslicer_out_of_reach_is_noted_once_it_answers() {
        let clock = FakeClock::new();
        let tell = FakeTell::new(&clock);
        let watch = RelayWatch::new(tell.clone(), clock.clone());
        watch.answered();
        for reason in ["PenguinSlicer refused the connection", "PenguinSlicer did not answer in time\nmore"] {
            watch.failed(&RelayError::Unreachable(reason.into()));
            clock.advance(61.5);
        }
        assert_eq!(noted(&tell), []);
        watch.answered();
        watch.answered();
        let detail = "PenguinSlicer did not answer in time";
        let given = json!({"for_s": 123.0, "failures": 2, "last_reason": "timeout", "detail": detail});
        assert_eq!(noted(&tell), [("relay_unreachable".to_owned(), given)]);
        let line =
            format!("PenguinSlicer answered again after 123.0 s and 2 failed request(s); the last: {detail}");
        assert_eq!(texts(&tell), [line]);
        let screen = [
            "PenguinSlicer has not answered since {since}.",
            "PenguinSlicer is answering again, after 2 minutes.",
        ];
        assert_eq!(tell.screen(), screen);
    }

    /// In the words `RelayClient` gives each.
    #[test]
    fn each_reason_of_a_request_that_failed() {
        use crate::ports::NoAnswer::*;
        use crate::relay_client::in_words;
        let reasons = [
            (NoConnection, "refused"),
            (Reset, "other"),
            (Closed, "other"),
            (NoName, "name"),
            (NotSecure, "tls"),
            (ConnectTimeout, "timeout"),
            (ReadTimeout, "timeout"),
        ];
        for (no_answer, reason) in reasons {
            let error =
                RelayError::Unreachable(format!("POST /printer/sync failed: {}", in_words(no_answer)));
            assert_eq!(relay_reason(&error), reason, "{error}");
        }
        let failed = "sync answered 502 (PenguinSlicer or a proxy in front of it failed)";
        assert_eq!(relay_reason(&RelayError::Unreachable(failed.into())), "http_5xx");
        assert_eq!(relay_reason(&RelayError::Challenge("a page in time".into())), "challenge");
    }

    #[test]
    fn a_printers_connection_is_told_from_its_first_try_to_the_next_connection_after_a_loss() {
        let clock = FakeClock::new();
        let tell = FakeTell::new(&clock);
        let watch = PrinterWatch::new(tell.clone(), clock.clone(), "192.0.2.4", "typed", "");
        let hears = |event, age| watch.event(&event, age);
        let failed = |reason, detail: &str, next_try_s| PrinterEvent::Failed {
            reason,
            detail: detail.into(),
            next_try_s,
        };
        let connected = || PrinterEvent::Connected { tls_version: Some("TLSv1.2".into()) };
        let lost = || PrinterEvent::Lost { detail: "the connection to the printer closed".into() };
        // The end of a try that was refused, said already.
        hears(lost(), None);
        hears(PrinterEvent::Attempting, None);
        clock.advance(0.5);
        hears(failed(ConnectReason::Refused, "refused", Some(1)), None);
        hears(PrinterEvent::Attempting, None);
        hears(failed(ConnectReason::AccessCode, "", None), None);
        watch.moved("192.0.2.5", "announced");
        hears(PrinterEvent::Attempting, None);
        clock.advance(0.25);
        hears(connected(), None);
        clock.advance(3600.0);
        hears(lost(), Some(2));
        clock.advance(45.0);
        hears(PrinterEvent::Attempting, None);
        hears(connected(), None);
        let expected = json!([
            ["printer_connecting", {"attempt": 1, "printer_address": "192.0.2.4", "found_by": "typed"}],
            ["printer_connect_failed", {"attempt": 1, "reason": "refused", "took_ms": 500, "next_try_s": 1, "detail": "refused"}],
            ["printer_connecting", {"attempt": 2, "printer_address": "192.0.2.4", "found_by": "typed"}],
            ["printer_connect_failed", {"attempt": 2, "reason": "access_code", "took_ms": 0, "next_try_s": null, "detail": null}],
            ["printer_connecting", {"attempt": 3, "printer_address": "192.0.2.5", "found_by": "announced"}],
            ["printer_connected", {"attempt": 3, "took_ms": 250, "tls_version": "TLSv1.2"}],
            ["printer_connection_lost", {
                "connected_s": 3600.0, "reason": "other", "last_document_age_s": 2,
                "detail": "the connection to the printer closed",
            }],
            ["printer_connecting", {"attempt": 1, "printer_address": "192.0.2.5", "found_by": "announced"}],
            ["printer_connected", {"attempt": 1, "took_ms": 0, "tls_version": "TLSv1.2"}],
            ["printer_reconnected", {"out_of_reach_s": 45.0, "attempts": 1}],
        ]);
        assert_eq!(json!(noted(&tell)), expected);
        let lines = texts(&tell);
        assert_eq!(
            lines[1],
            "the printer at 192.0.2.4 did not answer (refused: refused); trying again in 1 s"
        );
        assert_eq!(lines[3], "the printer at 192.0.2.4 did not answer (access_code)");
        assert_eq!(lines[9], "the printer at 192.0.2.5 answered again after 45 s");
        let screen = [
            "The printer has not answered since {since}.",
            "The printer is answering again, after 0 seconds.",
            "The printer has not answered since {since}.",
            "The printer is answering again, after 45 seconds.",
        ];
        assert_eq!(tell.screen(), screen);
    }

    #[test]
    fn a_wait_in_which_the_computer_slept_and_one_that_was_late() {
        let clock = FakeClock::new();
        let tell = FakeTell::new(&clock);
        let watch = LoopWatch::new(tell.clone(), clock.clone());
        let wait = |took, wall_more: f64| {
            let look = watch.before();
            clock.advance(took);
            clock.set_wall(look.wall + took + wall_more);
            watch.after(&look, 1.0, "waiting");
            tell.noted("computer_slept").len() + 10 * tell.noted("connector_late").len()
        };
        assert_eq!([wait(6.0, 30.0), wait(1.0, 3600.04)], [0, 1]);
        // Late on both clocks is no sleep, and is said once in ten minutes.
        assert_eq!([wait(40.0, 0.0), wait(40.0, 0.0), wait(600.0, 0.0)], [11, 11, 21]);
        assert_eq!(noted(&tell)[0].1, json!({"slept_s": 3600.0}));
        assert_eq!(noted(&tell)[1].1, json!({"asked_s": 1.0, "took_s": 40.0, "doing": "waiting"}));
    }
}
