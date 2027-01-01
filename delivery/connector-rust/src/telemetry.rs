//! The connector's reports to PenguinSlicer, from `telemetry.py`: noted as things happen, kept in the
//! memory, and sent in a request of their own, at most one in ten seconds and one at a time. A problem
//! on a computer nobody else can see is understood from them.
//!
//! No report holds a secret, a folder's path, the contents of a file, or a thing of the environment.
//! Every text goes through `Secrets` before it is cut to its length, so no piece of a secret is left.
//!
//! The reports' names and fields are those of the relay's table. `events.json` keeps the two alike.

use std::collections::{BTreeMap, VecDeque};
use std::fs;
use std::io::{self, Read};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use serde_json::{Map, Value, json};

use crate::dates;
use crate::log_file::first_line;
use crate::ports::{Chance, Clock, Fault, Fields};
use crate::printer_messages::PrinterMessages;
use crate::python_json;
use crate::relay_client::{RelayClient, RelayError, Reported};
use crate::retrying;
use crate::secrets::{Pattern, Secrets};
use crate::watches::RelayWatch;

/// The most reports kept.
const QUEUE_REPORTS: usize = 500;
/// The shortest time between two requests that are answered.
const EVERY_S: f64 = 10.0;
/// The most reports of one request, and the most bytes of them with its head.
const MAX_REPORTS: usize = 50;
const MAX_BODY_BYTES: usize = 32_768;
/// The most bytes of a request with the printer's messages, which goes only with a token and to a
/// PenguinSlicer that lists `PRINTER_MESSAGES`.
const MAX_BODY_BYTES_WITH_MESSAGES: usize = 1_048_576;
const PRINTER_MESSAGES: &str = "printer_messages";
/// The most bytes of one report.
const MAX_REPORT_BYTES: usize = 2048;
/// The most characters of a text, by its field.
const LENGTHS: [(&str, usize); 3] = [("detail", 1000), ("trace", 2000), ("fetch_error", 400)];
const MAX_TEXT_CHARS: usize = 300;
/// The most fields of a note's own, and the most characters of a kind and of a field's name.
const MAX_NOTE_FIELDS: usize = 8;
const MAX_KIND_CHARS: usize = 64;
const MAX_FIELD_CHARS: usize = 32;

/// The report of a line of the log file that has none of its own.
pub const NOTE: &str = "note";
pub const ERROR: &str = "error";
const REPORTS_DROPPED: &str = "reports_dropped";

/// Each event, its level and its fields.
type Row = (&'static str, &'static str, &'static [&'static str]);
#[rustfmt::skip]
const EVENTS: [Row; 38] = [
    ("connector_started", "info",
     &["paired", "previous_run", "relay_host", "printer_model", "fetched", "fetch_error", "code_of"]),
    ("connector_stopping", "info", &["why", "ran_s"]),
    ("connector_unpaired", "warning", &[]),
    ("pairing_offered", "info", &["code_valid_s"]),
    ("printer_connecting", "info", &["attempt", "printer_address", "found_by"]),
    ("printer_connected", "info", &["attempt", "took_ms", "tls_version"]),
    ("printer_connect_failed", "warning", &["attempt", "reason", "took_ms", "next_try_s", "detail"]),
    ("printer_connection_lost", "warning", &["connected_s", "reason", "last_document_age_s", "detail"]),
    ("printer_reconnected", "info", &["out_of_reach_s", "attempts"]),
    ("relay_unreachable", "warning", &["for_s", "failures", "last_reason", "detail"]),
    ("computer_slept", "info", &["slept_s"]),
    ("connector_late", "warning", &["asked_s", "took_s", "doing"]),
    (REPORTS_DROPPED, "warning", &["count", "why", "since"]),
    ("printer_messages_dropped", "warning", &["count", "bytes", "reason"]),
    ("printer_report_cut", "warning", &["bytes"]),
    ("connection_checked", "warning", &["step", "outcome", "reason", "took_ms", "system", "command"]),
    ("job_received", "info", &["delivery", "size_bytes"]),
    ("fetch_done", "info", &["delivery", "took_ms", "bytes", "attempts"]),
    ("fetch_failed", "warning", &["delivery", "attempt", "reason", "detail"]),
    ("upload_done", "info", &["delivery", "took_ms", "bytes", "attempts", "tls_version", "send_ms", "close_ms", "answer_ms", "listing_ms"]),
    ("upload_failed", "warning", &["delivery", "attempt", "reason", "detail", "send_ms", "close_ms", "answer_ms", "listing_ms"]),
    ("gate_answered", "info", &["delivery", "outcome", "took_ms"]),
    ("start_sent", "info", &["delivery", "after_gate_ms"]),
    ("first_status_after_start", "info",
     &["delivery", "after_ms", "printer_state", "shows_print", "stage_code"]),
    ("job_ended", "info", &["delivery", "ok", "code", "stage"]),
    ("print_stop_sent", "info", &["print_stop", "watch", "delivery", "published"]),
    ("print_stop_held", "info", &["print_stop", "why", "delivery"]),
    ("warning_answer_sent", "info", &["warning_answer", "watch", "delivery", "published"]),
    ("warning_answer_held", "info", &["warning_answer", "why", "delivery"]),
    ("file_removed", "info", &["delivery", "outcome", "detail"]),
    ("printer_probe", "info",
     &["case", "tries", "last_reason", "status_port", "status_port_ms", "file_port", "file_port_ms", "ping",
       "ping_ms", "device", "device_digest_now", "device_digest_then", "address_now", "address_then",
       "same_network", "same_router", "router_digest_now", "router_digest_then", "other_serial_end",
       "search_addresses", "search_found", "search_ms"]),
    ("printer_certificate", "info", &["port", "serial_end", "issuer", "key_digest"]),
    ("printer_followed", "info", &["from", "to", "found_by"]),
    ("printer_follow_refused", "warning", &["address", "found_by", "other_serial_end"]),
    ("connection_change", "info", &["change_id", "value", "result"]),
    // Never a value.
    ("printer_values_given", "info", &["ask"]),
    (ERROR, "error", &["doing", "kind", "message", "where", "trace", "delivery"]),
    (NOTE, "info", &["kind"]),
];

/// The events of which the relay reads the printer's id beside their fields. A note names it among its
/// own.
const PRINTER_EVENTS: [&str; 7] = [
    "printer_probe",
    "printer_certificate",
    "printer_connecting",
    "printer_followed",
    "printer_follow_refused",
    "connection_change",
    "printer_values_given",
];

pub fn is_event(name: &str) -> bool {
    EVENTS.iter().any(|(event, ..)| *event == name)
}

/// The fields of an object.
pub fn fields(of: Value) -> Fields {
    if let Value::Object(fields) = of { fields } else { Map::new() }
}

/// The report's fields of something that was caught.
pub fn error_fields(doing: &str, fault: &Fault, delivery: Option<&str>) -> Fields {
    let mut own = fields(json!({
        "doing": doing,
        "kind": fault.kind,
        "message": first_line(&fault.message),
        "where": fault.place.as_deref().unwrap_or("unknown"),
        "delivery": delivery,
    }));
    // A program knows the place of a panic and not the function: the trace is that one place.
    own.extend(fault.place.as_ref().map(|place| ("trace".to_owned(), json!(place))));
    own
}

/// A lowercase word: `printer_sleeps`.
fn is_word(text: &str, most: usize) -> bool {
    text.len() <= most
        && text.starts_with(|first: char| first.is_ascii_lowercase())
        && text.bytes().all(|byte| matches!(byte, b'a'..=b'z' | b'0'..=b'9' | b'_'))
}

fn is_printer_id(text: &str) -> bool {
    text.len() == 17
        && text.starts_with('p')
        && text[1..].bytes().all(|byte| matches!(byte, b'0'..=b'9' | b'a'..=b'f'))
}

/// A number to so many decimal places, as Python rounds it.
pub fn round(number: f64, places: usize) -> f64 {
    format!("{number:.places$}").parse().unwrap_or(number)
}

fn cut(text: &str, most: usize) -> &str {
    text.char_indices().nth(most).map_or(text, |(end, _)| &text[..end])
}

/// Shorten the report's longest texts until it is of `MAX_REPORT_BYTES`. None when it cannot be.
fn fit(mut report: Value) -> Option<Value> {
    // Not as it is sent, but as the relay measures it: every letter as itself, and no spaces.
    let over = |report: &Value| report.to_string().len().saturating_sub(MAX_REPORT_BYTES);
    for name in ["trace", "detail", "message"] {
        while let text = report["fields"][name].as_str().unwrap_or_default()
            && let length = text.chars().count()
            && length > 1
            && let more = over(&report)
            && more > 0
        {
            let kept = length.saturating_sub(more.max(length / 8).max(1) + 1);
            report["fields"][name] = format!("{}…", cut(text, kept)).into();
        }
    }
    (over(&report) == 0).then_some(report)
}

/// Whose reports these are.
pub struct Sender<'a> {
    pub connector: &'a str,
    /// Of this run alone.
    pub boot: String,
    /// `computer::facts`.
    pub platform: Fields,
    /// The user's home folder and the connector's, `<home>` in a report.
    pub homes: Vec<PathBuf>,
    /// The connector's other folders, `<folder>`.
    pub folders: Vec<PathBuf>,
}

pub struct Telemetry {
    relay: Arc<RelayClient>,
    /// `RelayClient`'s.
    secrets: Arc<Secrets>,
    messages: Option<Arc<PrinterMessages>>,
    clock: Arc<dyn Clock>,
    chance: Arc<dyn Chance>,
    /// The body with no report.
    head: Value,
    folders: Vec<(Pattern, &'static str)>,
    /// A request is on its way.
    sending: AtomicBool,
    state: Mutex<State>,
}

struct Report {
    n: u64,
    is_drop: bool,
    /// As it is sent.
    size: usize,
    report: Value,
}

struct Dropped {
    count: u64,
    since: String,
    /// The `n` of the first.
    first: u64,
}

struct State {
    queue: VecDeque<Report>,
    n: u64,
    /// By reason, not yet said.
    dropped: BTreeMap<&'static str, Dropped>,
    /// The highest `n` that PenguinSlicer may have: of an answered request what it took, and of one
    /// on its way or with no answer its last.
    may_have: u64,
    /// None is at once.
    next_at: Option<f64>,
    wait_s: f64,
    /// Never sent with a report again.
    refused_token: Option<String>,
}

impl State {
    /// `since` is the time of the first not yet said.
    fn count_dropped(&mut self, why: &'static str, count: u64, first: u64, since: String) {
        self.dropped.entry(why).or_insert(Dropped { count: 0, since, first }).count += count;
    }

    fn forget_through(&mut self, through: u64) {
        while self.queue.pop_front_if(|report| report.n <= through).is_some() {}
    }
}

impl Telemetry {
    pub fn new(
        relay: Arc<RelayClient>,
        messages: Option<Arc<PrinterMessages>>,
        clock: Arc<dyn Clock>,
        chance: Arc<dyn Chance>,
        sender: Sender,
    ) -> Self {
        let marked = |paths: Vec<PathBuf>, mark| {
            let pattern = move |path: PathBuf| Some((Pattern::folder(&path.to_string_lossy())?, mark));
            paths.into_iter().filter_map(pattern).collect::<Vec<_>>()
        };
        let mut folders = [marked(sender.folders, "<folder>"), marked(sender.homes, "<home>")].concat();
        // So that a folder in a home is named as the folder.
        folders.sort_by_key(|(pattern, _)| std::cmp::Reverse(pattern.chars()));
        let connector = Some(sender.connector).filter(|id| !id.is_empty());
        Self {
            secrets: relay.secrets().clone(),
            relay,
            messages,
            clock,
            chance,
            head: json!({
                "connector": connector, "boot": sender.boot, "platform": sender.platform, "reports": [],
            }),
            folders,
            sending: AtomicBool::new(false),
            state: Mutex::new(State {
                queue: VecDeque::new(),
                n: 0,
                dropped: BTreeMap::new(),
                may_have: 0,
                next_at: None,
                wait_s: retrying::FIRST_WAIT_S,
                refused_token: None,
            }),
        }
    }

    fn state(&self) -> MutexGuard<'_, State> {
        self.state.lock().unwrap_or_else(PoisonError::into_inner)
    }

    // -- noting ---------------------------------------------------------------------------------

    /// Note one report. An event of no name is none.
    pub fn note(&self, event: &str, fields: Fields) {
        self.note_as(event, fields, None);
    }

    /// A text without secrets and folders, and no longer than its field may be.
    fn clean(&self, text: &str, name: &str) -> String {
        let most = LENGTHS.iter().find(|(field, _)| *field == name).map_or(MAX_TEXT_CHARS, |(_, most)| *most);
        cut(&self.secrets.report(text, &self.folders), most).to_owned()
    }

    /// `n` is that of the report whose place this one takes.
    fn note_as(&self, event: &str, mut given: Fields, n: Option<u64>) {
        let Some((event, level, names)) = EVENTS.iter().find(|(name, ..)| *name == event) else { return };
        let mut names: Vec<String> = names.iter().map(|name| (*name).to_owned()).collect();
        if *event == NOTE {
            let word =
                given.get("kind").and_then(Value::as_str).is_some_and(|kind| is_word(kind, MAX_KIND_CHARS));
            if !word {
                given.insert("kind".into(), "other".into());
            }
            let own = given.iter().filter(|(name, value)| {
                *name != "kind"
                    && is_word(name, MAX_FIELD_CHARS)
                    && matches!(value, Value::String(_) | Value::Number(_) | Value::Bool(_))
            });
            names.extend(own.take(MAX_NOTE_FIELDS).map(|(name, _)| name.clone()));
        } else if PRINTER_EVENTS.contains(event)
            && given.get("printer").and_then(Value::as_str).is_some_and(is_printer_id)
        {
            names.insert(0, "printer".into());
        }
        let mut kept = Map::new();
        for name in names {
            let Some(value) = given.remove(&name).filter(|value| !value.is_null()) else { continue };
            let value = match self.secrets.field(value, &|text| self.clean(text, &name)) {
                Value::Number(number) if number.is_f64() => {
                    json!(round(number.as_f64().unwrap_or_default(), 3))
                }
                value => value,
            };
            kept.insert(name, value);
        }
        let at = dates::utc(self.clock.wall());
        let mut state = self.state();
        let n = n.unwrap_or_else(|| {
            state.n += 1;
            state.n
        });
        let report = json!({"n": n, "at": at, "event": event, "level": level, "fields": kept});
        let Some(report) = fit(report) else {
            state.count_dropped("too_large", 1, n, at);
            return;
        };
        let size = python_json::text(&report).len();
        let place = state.queue.partition_point(|other| other.n <= n);
        state.queue.insert(place, Report { n, is_drop: *event == REPORTS_DROPPED, size, report });
        if state.queue.len() > QUEUE_REPORTS
            && let Some(oldest) = state.queue.iter().position(|report| !report.is_drop)
            && let Some(oldest) = state.queue.remove(oldest)
        {
            state.count_dropped("memory_full", 1, oldest.n, at);
        }
    }

    // -- sending --------------------------------------------------------------------------------

    /// The token, when a report may go with it.
    fn token(&self) -> Option<String> {
        let refused = self.state().refused_token.clone();
        Some(self.relay.token()).filter(|token| !token.is_empty() && Some(token) != refused.as_ref())
    }

    /// The printer's messages, when they may go with this token.
    fn messages_for(&self, token: Option<&str>) -> Option<&PrinterMessages> {
        let can = token.is_some() && self.relay.relay_can(PRINTER_MESSAGES);
        self.messages.as_deref().filter(|_| can)
    }

    fn due(&self) -> bool {
        let (has, next_at) = {
            let state = self.state();
            (!state.queue.is_empty() || !state.dropped.is_empty(), state.next_at)
        };
        next_at.is_none_or(|at| self.clock.now() >= at)
            && (has
                || self.messages.as_ref().is_some_and(|messages| messages.has_dropped())
                || self.messages_for(self.token().as_deref()).is_some_and(PrinterMessages::has_waiting))
    }

    /// Send a request when one is due and none is on its way. True when one was made. `watch` hears
    /// whether PenguinSlicer answered.
    pub fn send_due(&self, watch: Option<&RelayWatch>) -> bool {
        struct Sending<'a>(&'a AtomicBool);
        impl Drop for Sending<'_> {
            fn drop(&mut self) {
                self.0.store(false, Ordering::Release);
            }
        }
        if !self.due() || self.sending.swap(true, Ordering::Acquire) {
            return false;
        }
        let _sending = Sending(&self.sending);
        self.send(watch);
        true
    }

    /// At a stop: one last request, however short ago the one before was.
    pub fn flush(&self) -> bool {
        self.state().next_at = None;
        self.send_due(None)
    }

    /// Note what was dropped since the last request, a report for each reason. It takes the place of the
    /// first report it counts, unless PenguinSlicer may have that one's `n`.
    fn say_dropped(&self) {
        while let Some(dropped) = self.messages.as_ref().and_then(|messages| messages.dropped()) {
            self.note("printer_messages_dropped", dropped);
        }
        let (dropped, may_have) = {
            let mut state = self.state();
            (std::mem::take(&mut state.dropped), state.may_have)
        };
        for (why, Dropped { count, since, first }) in dropped {
            let said = fields(json!({"count": count, "why": why, "since": since}));
            self.note_as(REPORTS_DROPPED, said, Some(first).filter(|first| *first > may_have));
        }
    }

    /// The next request's body, and the first and the last `n` in it and how many.
    fn body(&self, token: Option<&str>) -> (Value, Option<(u64, u64, u64)>) {
        let (mut body, mut size) = (self.head.clone(), python_json::text(&self.head).len());
        let mut sent: Option<(u64, u64, u64)> = None;
        let mut reports = Vec::new();
        for report in self.state().queue.iter().take(MAX_REPORTS) {
            size += report.size + if reports.is_empty() { 0 } else { 2 };
            if size > MAX_BODY_BYTES {
                break;
            }
            reports.push(report.report.clone());
            sent =
                Some(sent.map_or((report.n, report.n, 1), |(first, _, count)| (first, report.n, count + 1)));
        }
        body["reports"] = reports.into();
        if let Some(messages) = self.messages_for(token) {
            body[PRINTER_MESSAGES] = json!([]);
            let waiting = messages.waiting(MAX_BODY_BYTES_WITH_MESSAGES - python_json::text(&body).len());
            if waiting.is_empty() {
                body.as_object_mut().map(|body| body.shift_remove(PRINTER_MESSAGES));
            } else {
                body[PRINTER_MESSAGES] = waiting.into();
            }
        }
        (body, sent)
    }

    fn send(&self, watch: Option<&RelayWatch>) {
        self.say_dropped();
        let token = self.token();
        let (body, sent) = self.body(token.as_deref());
        let with_messages = body.get(PRINTER_MESSAGES).is_some();
        let now = self.clock.now();
        let before = {
            let mut state = self.state();
            let before = state.may_have;
            state.may_have = before.max(sent.map_or(0, |(_, last, _)| last));
            before
        };
        let answer = self.relay.telemetry(body, token.as_deref());
        if let Some(watch) = watch {
            match &answer {
                Err(error @ (RelayError::Unreachable(_) | RelayError::Challenge(_))) => watch.failed(error),
                // Any other answer is PenguinSlicer's, also one that this request does not expect.
                _ => watch.answered(),
            }
        }
        if let Ok(Reported::Accepted { printer_messages_through: Some(through), .. }) = &answer
            && with_messages
            && let Some(messages) = &self.messages
        {
            messages.acknowledged(*through);
        }
        let at = dates::utc(self.clock.wall());
        let mut state = self.state();
        match answer {
            Ok(Reported::Accepted { through, .. }) => {
                let through = u64::try_from(through).unwrap_or(0);
                state.may_have = before.max(through);
                state.forget_through(through);
                state.wait_s = retrying::FIRST_WAIT_S;
                state.next_at = Some(now + EVERY_S);
            }
            // It took nothing, so the numbers are free again.
            Ok(Reported::RateLimited { retry_after_s }) => {
                state.may_have = before;
                state.next_at = Some(now + retry_after_s.max(EVERY_S));
            }
            Ok(Reported::Refused) => {
                state.may_have = before;
                if let Some((first, last, count)) = sent {
                    state.forget_through(last);
                    state.count_dropped("refused", count, first, at);
                }
                state.next_at = Some(now + EVERY_S);
            }
            // The same reports go again without it.
            Ok(Reported::Repair | Reported::Removed) => {
                state.refused_token = token;
                state.next_at = Some(now);
            }
            // A pairing not recognised may be again, as after a deploy, so the token stays.
            Ok(Reported::Unpaired) | Err(_) => {
                // Not `number`, which is the run loop's.
                let draw = self.chance.below(1 << 32) as f64 / f64::from(u32::MAX);
                state.next_at = Some(now + retrying::spread(state.wait_s, draw));
                state.wait_s = retrying::next_wait(state.wait_s);
            }
        }
    }
}

// -- the run before ---------------------------------------------------------------------------

/// What the settings folder's `running` holds.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Run {
    /// It runs, or was cut off.
    Running,
    /// It was stopped.
    Stopped,
}

impl Run {
    fn word(self) -> &'static str {
        if self == Self::Running { "running" } else { "stopped" }
    }
}

/// How the run before ended: `first` when there was none, `clean`, or `cut_off` by a crash, a power cut
/// or a closed window.
pub fn previous_run(path: &Path) -> &'static str {
    let mut text = Vec::new();
    match fs::File::open(path).and_then(|file| file.take(64).read_to_end(&mut text)) {
        Err(error) if error.kind() == io::ErrorKind::NotFound => "first",
        // Python ends the line in Windows's way there.
        Ok(_) if text.trim_ascii_end() == Run::Stopped.word().as_bytes() => "clean",
        _ => "cut_off",
    }
}

/// A folder that cannot be written costs only the next start's word on this run.
pub fn mark_run(path: &Path, run: Run) {
    let _ = fs::write(path, format!("{}\n", run.word()));
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::abilities;
    use crate::fakes::{FakeChance, FakeClock, FakeHttp, Folder, json_answer};
    use crate::ports::{Answer, NoAnswer, Request};
    use crate::secrets::Secret;

    const TOKEN: &str = "signed-0123456789";
    /// 2025-12-23 14:26:40 UTC, where a `FakeClock` begins.
    const AT: &str = "2025-12-23T14:26:40.000Z";

    struct Kit {
        clock: Arc<FakeClock>,
        http: Arc<FakeHttp>,
        relay: Arc<RelayClient>,
        messages: Arc<PrinterMessages>,
        telemetry: Arc<Telemetry>,
    }

    fn sender() -> Sender<'static> {
        let platform = fields(json!({"os": "Linux", "os_version": "6", "machine": "x", "runtime": "Rust 1"}));
        let (homes, folders) = (vec!["/home/alex".into()], vec!["/home/alex/downloads".into()]);
        Sender { connector: "d0123456789abcdef", boot: "b71c0e2a".into(), platform, homes, folders }
    }

    fn kit_with(token: &str) -> Kit {
        let clock = FakeClock::new();
        let http = FakeHttp::new(|request| Ok(took_all(request)));
        let relay = Arc::new(RelayClient::new(http.clone(), token, 20.0, 75.0));
        let messages = Arc::new(PrinterMessages::new(relay.secrets().clone(), clock.clone()));
        let chance = FakeChance::new(&[]);
        let telemetry =
            Telemetry::new(relay.clone(), Some(messages.clone()), clock.clone(), chance, sender());
        Kit { clock, http, relay, messages, telemetry: Arc::new(telemetry) }
    }

    fn kit() -> Kit {
        kit_with(TOKEN)
    }

    fn body(request: &Request) -> &Value {
        request.body.as_ref().unwrap()
    }

    /// The `n` of each report of a request.
    fn numbers(request: &Request) -> Vec<u64> {
        let reports = body(request)["reports"].as_array().unwrap();
        reports.iter().map(|report| report["n"].as_u64().unwrap()).collect()
    }

    fn took(through: impl Into<Value>) -> Answer {
        json_answer(200, &json!({"accepted_through": through.into()}))
    }

    fn took_all(request: &Request) -> Answer {
        took(numbers(request).last().copied().unwrap_or(0))
    }

    impl Kit {
        fn note(&self, count: usize) {
            (0..count).for_each(|_| self.telemetry.note("job_received", Map::new()));
        }

        /// The one request that is due now, or None.
        fn sends(&self) -> Option<Request> {
            let before = self.http.asked().len();
            let sent = self.telemetry.send_due(None);
            let asked = self.http.asked().split_off(before);
            assert_eq!(asked.len(), usize::from(sent));
            asked.into_iter().next()
        }

        /// That of the next moment one may go.
        fn sends_next(&self) -> Request {
            self.clock.advance(300.0);
            self.sends().unwrap()
        }

        /// The fields of what is noted as this event.
        fn kept(&self, event: &str, given: Value) -> Value {
            self.telemetry.note(event, fields(given));
            body(&self.sends_next())["reports"][0]["fields"].clone()
        }

        fn answers(&self, status: u16, body: Value) {
            self.http.answers(move |_| Ok(json_answer(status, &body)));
        }
    }

    // -- a report -------------------------------------------------------------------------------

    #[test]
    fn each_event_has_the_level_and_the_fields_of_the_shared_table() {
        let path = concat!(env!("CARGO_MANIFEST_DIR"), "/../relay/tests/fixtures/telemetry/events.json");
        let table: Value = serde_json::from_slice(&fs::read(path).unwrap()).unwrap();
        let rows = table["reports"].as_array().unwrap();
        assert_eq!(rows.len(), EVENTS.len());
        for row in rows {
            let kit = kit();
            let event = row["event"].as_str().unwrap();
            let mut given = row["fields"].clone();
            given["no_such_field"] = Value::Null;
            kit.telemetry.note(event, fields(given));
            let sent = body(&kit.sends().unwrap())["reports"][0].clone();
            let report =
                json!({"n": 1, "at": AT, "event": event, "level": row["level"], "fields": row["fields"]});
            assert_eq!(sent.to_string(), report.to_string());
        }
        assert!(PRINTER_EVENTS.iter().all(|event| is_event(event)));
    }

    #[test]
    fn a_field_the_event_has_not_or_that_is_empty_does_not_go() {
        let kit = kit();
        let given = json!({"more": 1, "slept_s": 1.23456, "printer": "p0123456789abcdef"});
        assert_eq!(kit.kept("computer_slept", given), json!({"slept_s": 1.235}));
        assert_eq!(kit.kept("computer_slept", json!({"slept_s": null})), json!({}));
        kit.telemetry.note("no_such_event", Map::new());
        kit.clock.advance(300.0);
        assert_eq!(kit.sends(), None);
        let printer = json!({"printer": "p0123456789abcdef", "ask": "v1"});
        assert_eq!(kit.kept("printer_values_given", printer.clone()), printer);
        assert_eq!(kit.kept("printer_values_given", json!({"printer": "P1"})), json!({}));
    }

    #[test]
    fn a_note_has_a_word_and_eight_fields_of_its_own() {
        let kit = kit();
        let given = json!({
            "a": 1, "kind": "printer_sleeps", "b": 2.5, "c": true, "Not": 1, "d": "x", "e": null, "f": [1], "g": 1,
            "h": 1, "i": 1, "j": 1, "k": 1,
        });
        let kept = json!({"kind": "printer_sleeps", "a": 1, "b": 2.5, "c": true, "d": "x", "g": 1, "h": 1, "i": 1, "j": 1});
        assert_eq!(kit.kept(NOTE, given).to_string(), kept.to_string());
        for kind in [json!("Not a word"), json!(""), json!(1), json!("a".repeat(65)), Value::Null] {
            assert_eq!(kit.kept(NOTE, json!({"kind": kind})), json!({"kind": "other"}));
        }
    }

    #[test]
    fn numbers_are_rounded_as_python_does() {
        let rounded =
            [(0.0625, 3), (0.1875, 3), (2.675, 2), (1e22, 1), (-0.05, 1)].map(|(n, places)| round(n, places));
        assert_eq!(rounded, [0.062, 0.188, 2.67, 1e22, -0.1]);
    }

    #[test]
    fn a_text_is_cleaned_and_then_cut_to_the_length_of_its_field() {
        let kit = kit();
        let long = |length: usize| "é".repeat(length);
        let kept = kit.kept("upload_failed", json!({"reason": long(301), "detail": "x".repeat(1001)}));
        let expected = json!({"reason": long(300), "detail": "x".repeat(1000)});
        assert_eq!(kept, expected);
        assert_eq!(
            kit.kept("connector_started", json!({"fetch_error": long(401)})),
            json!({"fetch_error": long(400)})
        );
        // A secret that the cut would halve.
        let kept = kit.kept("upload_failed", json!({"reason": format!("{}{TOKEN}", "x".repeat(294))}));
        assert_eq!(kept, json!({"reason": format!("{}<secre", "x".repeat(294))}));
        let text = "/home/alex/downloads/a.3mf and /HOME/ALEX/b";
        assert_eq!(
            kit.kept("upload_failed", json!({"reason": text})),
            json!({"reason": "<folder>/a.3mf and <home>/b"})
        );
    }

    #[test]
    fn a_report_is_shortened_to_2048_bytes_and_dropped_when_that_cannot_be() {
        let kit = kit();
        let kept = kit.kept("upload_failed", json!({"attempt": 1, "detail": "é".repeat(1000)}));
        let detail = kept["detail"].as_str().unwrap();
        assert!(detail.ends_with("é…") && detail.chars().count() > 800, "{detail}");
        let sent = body(kit.http.asked().last().unwrap())["reports"][0].to_string();
        assert!((1700..=MAX_REPORT_BYTES).contains(&sent.len()), "{}", sent.len());
        // Nothing of a note is shortened.
        let own: Fields = (0..8).map(|n| (format!("f{n}"), "é".repeat(300).into())).collect();
        kit.telemetry.note(NOTE, own);
        let request = kit.sends_next();
        let report = &body(&request)["reports"][0];
        assert_eq!((&report["event"], &report["n"]), (&json!(REPORTS_DROPPED), &json!(2)));
        assert_eq!(
            report["fields"],
            json!({"count": 1, "why": "too_large", "since": "2025-12-23T14:31:40.000Z"})
        );
    }

    #[test]
    fn something_caught_has_its_kind_its_first_line_and_its_place() {
        let fault = Fault { kind: "Panic".into(), message: "one\ntwo".into(), place: Some("job:12".into()) };
        let kept = kit().kept(ERROR, Value::Object(error_fields("uploading", &fault, Some("j1"))));
        let expected = json!({"doing": "uploading", "kind": "Panic", "message": "one", "where": "job:12", "delivery": "j1", "trace": "job:12"});
        assert_eq!(kept, expected);
    }

    // -- a request ------------------------------------------------------------------------------

    #[test]
    fn the_first_report_goes_at_once_and_then_one_request_in_ten_seconds() {
        let kit = kit();
        assert_eq!(kit.sends(), None);
        kit.note(1);
        let request = kit.sends().unwrap();
        let platform = json!({"os": "Linux", "os_version": "6", "machine": "x", "runtime": "Rust 1"});
        let report = json!({"n": 1, "at": AT, "event": "job_received", "level": "info", "fields": {}});
        let expected = json!({"connector": "d0123456789abcdef", "boot": "b71c0e2a", "platform": platform, "reports": [report]});
        assert_eq!(body(&request).to_string(), expected.to_string());
        kit.note(1);
        assert_eq!(kit.sends(), None);
        kit.clock.advance(EVERY_S - 0.1);
        assert_eq!(kit.sends(), None);
        kit.clock.advance(0.1);
        assert_eq!(numbers(&kit.sends().unwrap()), [2]);
        // At a stop it goes at once.
        kit.note(1);
        assert!(kit.telemetry.flush());
        assert_eq!(numbers(kit.http.asked().last().unwrap()), [3]);
        assert!(!kit.telemetry.flush());
    }

    #[test]
    fn a_request_holds_fifty_reports_and_only_what_was_taken_is_forgotten() {
        let kit = kit();
        kit.note(60);
        assert_eq!(numbers(&kit.sends().unwrap()), (1..=50).collect::<Vec<_>>());
        kit.http.answers(|_| Ok(took(55)));
        assert_eq!(numbers(&kit.sends_next()), (51..=60).collect::<Vec<_>>());
        assert_eq!(numbers(&kit.sends_next()), (56..=60).collect::<Vec<_>>());
    }

    #[test]
    fn a_request_is_filled_to_32768_bytes_as_it_is_sent_and_never_past_them() {
        // Six bytes for each é.
        let full = |last: usize| {
            let kit = kit();
            for _ in 0..24 {
                kit.telemetry.note("upload_failed", fields(json!({"reason": "é".repeat(200)})));
            }
            let size = |kit: &Kit| {
                let (body, _) = kit.telemetry.body(None);
                python_json::text(&body).len()
            };
            let before = size(&kit);
            kit.telemetry.note("fetch_failed", fields(json!({"reason": "", "detail": "x"})));
            let room = MAX_BODY_BYTES - size(&kit);
            assert!(before < size(&kit) && room < 1000, "{room}");
            kit.telemetry.state().queue.pop_back();
            kit.telemetry
                .note("fetch_failed", fields(json!({"reason": "", "detail": "x".repeat(1 + room + last)})));
            kit.sends().unwrap()
        };
        let exact = full(0);
        assert_eq!((exact.body_text().unwrap().len(), numbers(&exact).len()), (MAX_BODY_BYTES, 25));
        assert_eq!(numbers(&full(1)).len(), 24);
    }

    #[test]
    fn no_request_goes_while_one_is_on_its_way() {
        let kit = kit();
        kit.note(1);
        let telemetry = kit.telemetry.clone();
        kit.http.answers(move |request| {
            telemetry.note("job_received", Map::new());
            assert!(!telemetry.send_due(None) && !telemetry.flush());
            Ok(took_all(request))
        });
        assert_eq!(numbers(&kit.sends().unwrap()), [1]);
        assert_eq!(numbers(&kit.sends_next()), [2]);
    }

    // -- the answers ----------------------------------------------------------------------------

    #[test]
    fn with_no_answer_the_reports_stay_and_the_waits_grow() {
        let kit = kit();
        kit.http.answers(|_| Err(NoAnswer::ReadTimeout));
        kit.note(1);
        let mut waits = Vec::new();
        for _ in 0..4 {
            assert_eq!(numbers(&kit.sends().unwrap()), [1]);
            let next = kit.telemetry.state().next_at.unwrap() - kit.clock.now();
            // `FakeChance` draws the shortest wait.
            waits.push(round(next / 0.9, 2));
            kit.clock.advance(next);
        }
        assert_eq!(waits, [1.0, 1.41, 2.0, 2.83]);
        kit.http.answers(|request| Ok(took_all(request)));
        kit.sends().unwrap();
        assert_eq!(kit.telemetry.state().wait_s, retrying::FIRST_WAIT_S);
    }

    #[test]
    fn a_refused_token_goes_with_no_report_again_and_an_unrecognised_one_does() {
        let bearer = |request: &Request| request.headers.iter().any(|(name, _)| name == "Authorization");
        for (status, answer, again) in [
            (401, json!({"error": "repair"}), false),
            (403, json!({"error": "unpaired", "removed": true, "pairing": "x"}), false),
            (403, json!({"error": "unpaired"}), true),
        ] {
            let kit = kit();
            kit.answers(status, answer);
            kit.note(1);
            assert!(bearer(&kit.sends().unwrap()));
            kit.clock.advance(if again { 1.0 } else { 0.0 });
            let request = kit.sends().unwrap();
            assert_eq!((bearer(&request), numbers(&request)), (again, vec![1]));
            kit.relay.set_token("another-token-of-a-new-pairing");
            assert!(bearer(&kit.sends_next()));
        }
        let kit = kit_with("");
        kit.note(1);
        assert!(!bearer(&kit.sends().unwrap()));
    }

    #[test]
    fn a_429_keeps_the_reports_for_as_long_as_it_says_and_ten_seconds_at_least() {
        for (says, waits) in [("3", 10.0), ("42", 42.0)] {
            let kit = kit();
            kit.note(1);
            kit.http.answers(move |_| {
                let mut answer = json_answer(429, &json!({}));
                answer.headers.push(("Retry-After".into(), says.into()));
                Ok(answer)
            });
            kit.sends().unwrap();
            assert_eq!(kit.telemetry.state().next_at, Some(kit.clock.now() + waits));
            assert_eq!(numbers(&kit.sends_next()), [1]);
        }
    }

    #[test]
    fn refused_reports_are_dropped_and_counted_in_the_place_of_the_first() {
        let kit = kit();
        kit.answers(400, json!({"error": "no"}));
        kit.note(3);
        kit.sends().unwrap();
        kit.note(1);
        kit.http.answers(|request| Ok(took_all(request)));
        let request = kit.sends_next();
        assert_eq!(numbers(&request), [1, 4]);
        assert_eq!(
            body(&request)["reports"][0]["fields"],
            json!({"count": 3, "why": "refused", "since": AT})
        );
    }

    #[test]
    fn past_500_the_oldest_goes_and_that_is_said_first() {
        let kit = kit();
        kit.note(1);
        kit.clock.advance(1.0);
        kit.note(502);
        let request = kit.sends().unwrap();
        // Its own place in the memory costs one more, which the next request says.
        assert_eq!(numbers(&request)[..3], [1, 5, 6]);
        let said = &body(&request)["reports"][0]["fields"];
        assert_eq!(*said, json!({"count": 3, "why": "memory_full", "since": "2025-12-23T14:26:41.000Z"}));
        let request = kit.sends_next();
        let last = numbers(&request);
        let said = &body(&request)["reports"][last.len() - 1];
        assert_ne!(said["event"], REPORTS_DROPPED, "in its turn, at the end of the queue");
        assert_eq!(kit.telemetry.state().queue.back().unwrap().report["fields"]["count"], 1);
    }

    /// PenguinSlicer may have the first report dropped: of an answered request what it took, and of one on
    /// its way everything.
    #[test]
    fn a_drop_of_what_penguinslicer_may_have_takes_a_new_number() {
        let place = |answer: fn(&Request) -> Result<Answer, NoAnswer>| {
            let kit = kit();
            kit.note(QUEUE_REPORTS);
            let telemetry = kit.telemetry.clone();
            kit.http.answers(move |request| {
                // Drops the report 1, which is on its way.
                telemetry.note("job_received", Map::new());
                answer(request)
            });
            kit.sends().unwrap();
            kit.http.answers(|request| Ok(took_all(request)));
            kit.clock.advance(300.0);
            kit.telemetry.say_dropped();
            let state = kit.telemetry.state();
            state.queue.iter().find(|report| report.is_drop).unwrap().n
        };
        assert_eq!(place(|request| Ok(took_all(request))), 502);
        assert_eq!(place(|_| Ok(took(1))), 502);
        assert_eq!(place(|_| Err(NoAnswer::Closed)), 502);
        // It took nothing.
        assert_eq!(place(|_| Ok(took(0))), 1);
        assert_eq!(place(|_| Ok(json_answer(429, &json!({})))), 1);
    }

    // -- the printer's messages -----------------------------------------------------------------

    /// PenguinSlicer takes the printer's messages, up to `through` of them.
    fn takes_messages(kit: &Kit, through: Option<u64>) {
        kit.http.answers(move |request| {
            let mut answer = json!({"accepted_through": numbers(request).last().copied().unwrap_or(0)});
            answer["printer_messages_through"] = through.into();
            let mut answer = json_answer(200, &answer);
            answer.headers.push((abilities::HEADER.into(), PRINTER_MESSAGES.into()));
            Ok(answer)
        });
    }

    /// The `seq` of each message of a request.
    fn seqs(request: &Request) -> Option<Vec<u64>> {
        let messages = body(request).get(PRINTER_MESSAGES)?.as_array().unwrap();
        Some(messages.iter().map(|entry| entry["seq"].as_u64().unwrap()).collect())
    }

    #[test]
    fn messages_go_when_penguinslicer_can_take_them_and_wants_them_and_the_connector_is_paired() {
        for (token, wants, can) in
            [(TOKEN, true, true), ("", true, true), (TOKEN, false, true), (TOKEN, true, false)]
        {
            let kit = kit_with(token);
            kit.messages.arrived(b"{}", 0.0, "");
            if can {
                takes_messages(&kit, Some(0));
            }
            kit.note(1);
            assert_eq!(seqs(&kit.sends().unwrap()), None);
            if wants {
                kit.messages.told(true, None);
            }
            kit.clock.advance(300.0);
            let goes = !token.is_empty() && wants && can;
            // With no report beside them too.
            assert_eq!(
                kit.sends().map(|request| (numbers(&request), seqs(&request))),
                goes.then(|| (vec![], Some(vec![1])))
            );
        }
    }

    #[test]
    fn a_message_is_forgotten_only_once_an_accepted_answer_names_it() {
        let kit = kit();
        takes_messages(&kit, None);
        kit.note(1);
        kit.sends().unwrap();
        kit.messages.told(true, None);
        (0..3).for_each(|_| kit.messages.arrived(b"{}", 0.0, ""));
        assert_eq!(seqs(&kit.sends_next()), Some(vec![1, 2, 3]));
        takes_messages(&kit, Some(2));
        assert_eq!(seqs(&kit.sends_next()), Some(vec![1, 2, 3]));
        for status in [0, 400, 429] {
            kit.http.answers(move |_| {
                let mut answer = json_answer(status, &json!({"printer_messages_through": 3}));
                answer.headers.push((abilities::HEADER.into(), PRINTER_MESSAGES.into()));
                if status == 0 { Err(NoAnswer::Reset) } else { Ok(answer) }
            });
            assert_eq!(seqs(&kit.sends_next()), Some(vec![3]));
        }
        assert_eq!(seqs(&kit.sends_next()), Some(vec![3]));
    }

    #[test]
    fn a_request_with_messages_is_of_1048576_bytes_at_most() {
        let kit = kit();
        takes_messages(&kit, Some(0));
        kit.note(1);
        kit.sends().unwrap();
        kit.messages.told(true, None);
        let message = format!(r#"{{"a": "{}"}}"#, "é".repeat(20_000));
        (0..20).for_each(|_| kit.messages.arrived(message.as_bytes(), 0.0, ""));
        kit.note(60);
        let request = kit.sends_next();
        let size = request.body_text().unwrap().len();
        assert_eq!((numbers(&request).len(), seqs(&request).unwrap().len()), (50, 8));
        assert!(
            (MAX_BODY_BYTES_WITH_MESSAGES - 120_200..=MAX_BODY_BYTES_WITH_MESSAGES).contains(&size),
            "{size}"
        );
    }

    /// Said at each look, a full store would push the first reports out of the memory.
    #[test]
    fn what_the_store_dropped_in_a_long_silence_is_said_once() {
        let kit = kit();
        kit.http.answers(|_| Err(NoAnswer::NoConnection));
        kit.messages.told(true, None);
        kit.note(1);
        let large = format!(r#"{{"a": "{}"}}"#, "x".repeat(300_000));
        for _ in 0..200 {
            kit.messages.arrived(large.as_bytes(), 0.0, "");
            kit.telemetry.send_due(None);
            kit.clock.advance(1.0);
        }
        kit.http.answers(|request| Ok(took_all(request)));
        let request = kit.sends_next();
        let reports = body(&request)["reports"].as_array().unwrap();
        assert_eq!(reports[0]["event"], "job_received");
        let dropped: Vec<_> =
            reports[1..].iter().map(|report| report["fields"]["count"].as_u64().unwrap()).collect();
        assert_eq!(dropped.iter().sum::<u64>(), 200);
        // One for each request, not for each look.
        assert!(dropped.len() < 20, "{dropped:?}");
    }

    #[test]
    fn a_secret_that_comes_later_is_cleaned_from_then_on() {
        let kit = kit();
        kit.relay.set_token("another-token");
        kit.relay.secrets().add(Secret::PairingCode, "7F3K9XQ2");
        let kept = kit.kept("upload_failed", json!({"reason": format!("{TOKEN} another-token 7f3k-9xq2")}));
        assert_eq!(kept, json!({"reason": "<secret> <secret> <secret>"}));
    }

    #[test]
    fn how_the_run_before_ended() {
        let folder = Folder::new();
        let path = folder.path().join("running");
        assert_eq!(previous_run(&path), "first");
        mark_run(&path, Run::Running);
        assert_eq!((previous_run(&path), fs::read(&path).unwrap()), ("cut_off", b"running\n".to_vec()));
        mark_run(&path, Run::Stopped);
        assert_eq!((previous_run(&path), fs::read(&path).unwrap()), ("clean", b"stopped\n".to_vec()));
        for (text, ended) in [("stopped\r\n", "clean"), ("", "cut_off"), ("stopped or not", "cut_off")] {
            fs::write(&path, text).unwrap();
            assert_eq!(previous_run(&path), ended, "{text:?}");
        }
        assert_eq!(previous_run(folder.path()), "cut_off");
        mark_run(&folder.path().join("none/running"), Run::Running);
    }
}
