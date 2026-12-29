//! The printer's messages on their way to PenguinSlicer, from `printer_messages.py`.
//!
//! Every message a printer sends is kept here until PenguinSlicer says that it has it. That is where
//! the messages are while PenguinSlicer cannot be reached. The access code, which only the connector knows, is taken
//! out of them. Nothing else is read or changed.
//!
//! Until the first sync answer the messages are held. After a yes they are held and offered. After a no
//! they are thrown away, uncounted. With a yes may come a filter, which says what does not count as a
//! change: a message equal, but for that, to the last of its kind is left out for a while, and the next one
//! passed on says how many were. The connector has no list of its own.

use std::collections::{BTreeMap, HashMap, VecDeque};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use base64::Engine;
use base64::engine::general_purpose::STANDARD;
use serde_json::{Map, Value, json};

use crate::dates;
use crate::ports::{Clock, Fields};
use crate::python_json;
use crate::secrets::Secrets;

/// The most bytes of one entry as it is sent. A larger one is dropped.
pub const MAX_ENTRY_BYTES: usize = 262_144;
/// The most bytes held. Past it the oldest go.
const MAX_HELD_BYTES: usize = 8_388_608;
/// The deepest a message goes as JSON, itself counted: PenguinSlicer's log writes 64 levels, its own line
/// being the first. A deeper one goes as bytes.
const MAX_DEPTH: usize = 63;
/// A filter past any of these is no filter.
const MAX_IGNORED_PATHS: usize = 64;
const MAX_PATH_CHARS: usize = 200;
const PASS_ON_EVERY_S: std::ops::RangeInclusive<f64> = 1.0..=3600.0;
/// The most kinds of message remembered. One of a kind past them is always passed on.
const MAX_KINDS: usize = 64;

/// PenguinSlicer's filter.
struct Filter {
    /// Each path as its keys, each with the number of lists it goes into.
    paths: Vec<Vec<(String, usize)>>,
    every_s: f64,
}

impl Filter {
    fn read(given: &Value) -> Result<Self, String> {
        let given = given.as_object().ok_or("not an object")?;
        let paths = given.get("ignored_paths").and_then(Value::as_array);
        let paths = paths.ok_or("ignored_paths is not a list")?;
        if paths.len() > MAX_IGNORED_PATHS {
            return Err(format!("more than {MAX_IGNORED_PATHS} ignored paths"));
        }
        let every_s = given.get("pass_on_every_s").and_then(Value::as_f64);
        let every_s = every_s.filter(|every| PASS_ON_EVERY_S.contains(every)).ok_or_else(|| {
            let (least, most) = (PASS_ON_EVERY_S.start(), PASS_ON_EVERY_S.end());
            format!("pass_on_every_s is not a number from {least} to {most}")
        })?;
        let read = |path: &Value| {
            let path = path.as_str().ok_or("an ignored path is not a text")?;
            if path.chars().count() > MAX_PATH_CHARS {
                return Err(format!("an ignored path is over {MAX_PATH_CHARS} characters"));
            }
            let steps: Option<Vec<_>> = path.split('.').map(step).collect();
            steps.ok_or_else(|| "an ignored path is not of the form a.b[].c".to_owned())
        };
        Ok(Self { paths: paths.iter().map(read).collect::<Result<_, _>>()?, every_s })
    }

    /// What is compared of the message.
    fn compared(&self, message: &Value) -> Value {
        let mut message = message.clone();
        self.paths.iter().for_each(|path| remove(&mut message, path));
        message
    }
}

/// `key[][]`: the key and the number of lists.
fn step(text: &str) -> Option<(String, usize)> {
    let end = text.find(['[', ']']).unwrap_or(text.len());
    let lists = text[end..].len() / 2;
    (end > 0 && text[end..] == "[]".repeat(lists)).then(|| (text[..end].to_owned(), lists))
}

fn remove(message: &mut Value, path: &[(String, usize)]) {
    let [(key, lists), rest @ ..] = path else { return };
    let Some(fields) = message.as_object_mut() else { return };
    if rest.is_empty() {
        fields.shift_remove(key);
    } else if let Some(value) = fields.get_mut(key) {
        remove_in(value, *lists, rest);
    }
}

fn remove_in(value: &mut Value, lists: usize, rest: &[(String, usize)]) {
    if lists == 0 {
        remove(value, rest);
    } else if let Some(items) = value.as_array_mut() {
        items.iter_mut().for_each(|item| remove_in(item, lists - 1, rest));
    }
}

/// What makes two messages of one kind: their keys, each with its `command`, or with the `path` that
/// PrusaLink was asked.
fn kind(message: &Map<String, Value>) -> String {
    let mut keys: Vec<_> =
        message.iter().map(|(key, value)| (key, value.get("command").or(value.get("path")))).collect();
    keys.sort_by_key(|(key, _)| *key);
    format!("{keys:?}")
}

fn is_prusas(message: &Value) -> bool {
    message.get("prusalink").is_some()
}

fn deeper_than(value: &Value, levels: usize) -> bool {
    let inner = |item: &Value| deeper_than(item, levels.saturating_sub(1));
    match value {
        Value::Object(fields) => levels == 0 || fields.values().any(inner),
        Value::Array(items) => levels == 0 || items.iter().any(inner),
        _ => false,
    }
}

/// Whether a whole number stands in the JSON that is read as a float, and so not as it was sent.
fn number_too_long(json: &[u8]) -> bool {
    let (mut at, mut in_text) = (0, false);
    while let Some(byte) = json.get(at) {
        match byte {
            b'\\' if in_text => at += 1,
            b'"' => in_text = !in_text,
            b'-' | b'0'..=b'9' if !in_text => {
                let number = |byte: &&u8| matches!(byte, b'-' | b'+' | b'.' | b'e' | b'E' | b'0'..=b'9');
                let length = json[at..].iter().take_while(number).count();
                let whole = std::str::from_utf8(&json[at..at + length]).unwrap_or_default();
                if !whole.contains(['.', 'e', 'E'])
                    && whole.parse::<i64>().is_err()
                    && whole.parse::<u64>().is_err()
                {
                    return true;
                }
                at += length;
                continue;
            }
            _ => {}
        }
        at += 1;
    }
    false
}

/// The message as an object, when that says exactly what was sent and PenguinSlicer's log can hold it.
fn object(payload: &[u8]) -> Option<Value> {
    let value: Value = serde_json::from_slice(payload).ok()?;
    (value.is_object() && !deeper_than(&value, MAX_DEPTH) && !number_too_long(payload)).then_some(value)
}

struct Entry {
    seq: u64,
    /// Of the message as it came.
    bytes: usize,
    entry: Value,
    /// As it is sent.
    size: usize,
}

#[derive(Default)]
struct State {
    /// PenguinSlicer's word: None before the first sync answer.
    told: Option<bool>,
    /// Whether PenguinSlicer reads a Prusa's messages.
    prusas: bool,
    seq: u64,
    held: VecDeque<Entry>,
    held_bytes: usize,
    /// By reason: how many and how many bytes, dropped and not yet said.
    dropped: BTreeMap<&'static str, (u64, u64)>,
    filter: Option<Arc<Filter>>,
    /// The filter as it came, good or not.
    given: Option<Value>,
    /// The last message passed on of each printer's each kind, as compared, and when.
    last: HashMap<(String, String), (Value, f64)>,
    /// Since the last entry.
    left_out: u64,
}

impl State {
    fn count_dropped(&mut self, reason: &'static str, bytes: usize) {
        let dropped = self.dropped.entry(reason).or_default();
        *dropped = (dropped.0 + 1, dropped.1 + bytes as u64);
    }

    fn is_filter(&self, filter: Option<&Arc<Filter>>) -> bool {
        match (&self.filter, filter) {
            (Some(own), Some(other)) => Arc::ptr_eq(own, other),
            (own, other) => own.is_none() && other.is_none(),
        }
    }
}

pub struct PrinterMessages {
    secrets: Arc<Secrets>,
    clock: Arc<dyn Clock>,
    most_bytes: usize,
    state: Mutex<State>,
}

impl PrinterMessages {
    pub fn new(secrets: Arc<Secrets>, clock: Arc<dyn Clock>) -> Self {
        Self::of(secrets, clock, MAX_HELD_BYTES)
    }

    fn of(secrets: Arc<Secrets>, clock: Arc<dyn Clock>, most_bytes: usize) -> Self {
        Self { secrets, clock, most_bytes, state: Mutex::default() }
    }

    fn state(&self) -> MutexGuard<'_, State> {
        self.state.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// One message as the printer sent it, at `at` on the computer's clock. The printer of before has no
    /// id. `seq` counts for the whole connector.
    pub fn arrived(&self, payload: &[u8], at: f64, printer: &str) {
        let filter = {
            let state = self.state();
            if state.told == Some(false) {
                return;
            }
            state.filter.clone()
        };
        let (message, raw, code_found) = match object(payload) {
            Some(message) => {
                let (message, found) = self.secrets.message(message);
                (Some(message), Vec::new(), found)
            }
            None => {
                let (raw, found) = self.secrets.bytes(payload);
                (None, raw, found)
            }
        };
        let compared = filter.as_deref().zip(message.as_ref()).map(|(filter, message)| {
            let kind = message.as_object().map(kind).unwrap_or_default();
            ((printer.to_owned(), kind), filter.compared(message), filter.every_s)
        });
        let now = self.clock.now();
        let mut state = self.state();
        let unread = state.told.is_some() && !state.prusas && message.as_ref().is_some_and(is_prusas);
        if state.told == Some(false) || unread {
            return;
        }
        // A filter that came meanwhile begins with the next message.
        let compared = compared.filter(|_| state.is_filter(filter.as_ref()));
        if let Some((key, compared, every_s)) = &compared
            && let Some((last, passed_on_at)) = state.last.get(key)
            && last == compared
            && now - passed_on_at < *every_s
        {
            state.left_out += 1;
            return;
        }
        state.seq += 1;
        let mut entry = json!({"seq": state.seq, "at": dates::utc(at), "bytes": payload.len()});
        if !printer.is_empty() {
            entry["printer"] = printer.into();
        }
        if state.left_out > 0 {
            entry["unchanged_left_out"] = state.left_out.into();
        }
        match message {
            Some(message) => entry["message"] = message,
            None => entry["raw_base64"] = STANDARD.encode(raw).into(),
        }
        if code_found {
            entry["access_code_found"] = true.into();
        }
        let size = python_json::text(&entry).len();
        if size > MAX_ENTRY_BYTES {
            state.count_dropped("too_large", payload.len());
            return;
        }
        state.left_out = 0;
        if let Some((key, compared, _)) = compared
            && (state.last.contains_key(&key) || state.last.len() < MAX_KINDS)
        {
            state.last.insert(key, (compared, now));
        }
        let seq = state.seq;
        state.held.push_back(Entry { seq, bytes: payload.len(), entry, size });
        state.held_bytes += size;
        while state.held_bytes > self.most_bytes
            && let Some(oldest) = state.held.pop_front()
        {
            state.held_bytes -= oldest.size;
            // The one a repeat is left out for may be the one that went.
            state.last.clear();
            state.count_dropped("memory", oldest.bytes);
        }
    }

    /// Whether PenguinSlicer reads a Prusa's messages, by a sync answer. What came before that is dropped
    /// when it does not.
    pub fn take_prusas(&self, yes: bool) {
        let mut state = self.state();
        state.prusas = yes;
        if !yes {
            state.held.retain(|held| !held.entry.get("message").is_some_and(is_prusas));
            state.held_bytes = state.held.iter().map(|held| held.size).sum();
        }
    }

    /// PenguinSlicer's word in a sync answer, with its filter. What is wrong with a filter, once for each
    /// that differs from the one before.
    pub fn told(&self, yes: bool, filter: Option<&Value>) -> Option<String> {
        let given = filter.filter(|given| yes && !given.is_null());
        let mut state = self.state();
        state.told = Some(yes);
        if !yes {
            state.held.clear();
            state.held_bytes = 0;
            state.dropped.clear();
            state.left_out = 0;
        }
        if state.given.as_ref() == given {
            return None;
        }
        state.given = given.cloned();
        state.last.clear();
        let read = given.map(Filter::read).transpose();
        let wrong = read.as_ref().err().cloned();
        state.filter = read.ok().flatten().map(Arc::new);
        wrong
    }

    /// The oldest entries that fit in so many bytes as a list is sent. None before a yes.
    pub fn waiting(&self, room: usize) -> Vec<Value> {
        let state = self.state();
        let mut used = 0;
        let fits = |entry: &&Entry| {
            used += entry.size + if used > 0 { 2 } else { 0 };
            used <= room
        };
        let offered = if state.told == Some(true) { state.held.iter() } else { Default::default() };
        offered.take_while(fits).map(|entry| entry.entry.clone()).collect()
    }

    pub fn has_waiting(&self) -> bool {
        let state = self.state();
        state.told == Some(true) && !state.held.is_empty()
    }

    /// PenguinSlicer has every entry up to `through`.
    pub fn acknowledged(&self, through: i64) {
        let mut state = self.state();
        while let Some(entry) =
            state.held.pop_front_if(|entry| i64::try_from(entry.seq).is_ok_and(|seq| seq <= through))
        {
            state.held_bytes -= entry.size;
        }
    }

    /// The fields of a report `printer_messages_dropped`, for one reason not yet said.
    pub fn dropped(&self) -> Option<Fields> {
        let (reason, (count, bytes)) = self.state().dropped.pop_first()?;
        json!({"count": count, "bytes": bytes, "reason": reason}).as_object().cloned()
    }

    pub fn has_dropped(&self) -> bool {
        !self.state().dropped.is_empty()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::fakes::FakeClock;
    use crate::secrets::Secret;

    const CODE: &str = "40917253";
    const AT: f64 = 1_766_500_000.25;

    struct Kit {
        clock: Arc<FakeClock>,
        store: PrinterMessages,
    }

    fn kit_of(most_bytes: usize) -> Kit {
        let clock = FakeClock::new();
        let secrets = Arc::<Secrets>::default();
        secrets.add(Secret::AccessCode, CODE);
        let store = PrinterMessages::of(secrets, clock.clone(), most_bytes);
        Kit { clock, store }
    }

    fn kit() -> Kit {
        let kit = kit_of(MAX_HELD_BYTES);
        assert_eq!(kit.store.told(true, None), None);
        kit
    }

    impl Kit {
        fn hears(&self, message: &Value) {
            self.store.arrived(message.to_string().as_bytes(), AT, "");
        }

        fn all(&self) -> Vec<Value> {
            self.store.waiting(usize::MAX)
        }

        /// The one entry that this payload makes.
        fn entry(&self, payload: &[u8]) -> Value {
            self.store.acknowledged(i64::MAX);
            self.store.arrived(payload, AT, "");
            let [entry] = self.all().try_into().unwrap();
            entry
        }

        /// How many messages each entry says were left out before it.
        fn left_out(&self) -> Vec<u64> {
            self.all().iter().map(|entry| entry["unchanged_left_out"].as_u64().unwrap_or(0)).collect()
        }

        fn held_bytes(&self) -> usize {
            self.store.state().held_bytes
        }
    }

    fn status(fields: Value) -> Value {
        let mut message = json!({"print": {"command": "push_status"}});
        message["print"].as_object_mut().unwrap().extend(fields.as_object().unwrap().clone());
        message
    }

    #[test]
    fn a_message_is_an_entry_as_it_came_and_seq_counts_for_the_connector() {
        let kit = kit();
        let message = json!({"print": {"nozzle": 0.6000000238418579, "é": [1, -2, true, null]}});
        kit.hears(&message);
        kit.store.arrived(b"{\"a\": 1}", AT, "p0123456789abcdef");
        let expected = json!([
            {"seq": 1, "at": "2025-12-23T14:26:40.250Z", "bytes": message.to_string().len(), "message": message},
            {"seq": 2, "at": "2025-12-23T14:26:40.250Z", "bytes": 8, "printer": "p0123456789abcdef", "message": {"a": 1}},
        ]);
        // In their order too.
        assert_eq!(json!(kit.all()).to_string(), expected.to_string());
    }

    #[test]
    fn what_is_no_object_that_says_it_exactly_goes_as_its_bytes() {
        let kit = kit();
        let nested = |levels: usize| format!("{}1{}", "{\"a\":".repeat(levels), "}".repeat(levels));
        for payload in [
            &b"\xff\xfe{}"[..],
            b"not json",
            b"[1]",
            b"",
            b"{\"a\": NaN}",
            b"{\"a\": 1e999}",
            b"{\"a\": \"\\ud800\"}",
            b"{\"a\\\"\": [18446744073709551616]}",
            nested(MAX_DEPTH + 1).as_bytes(),
            nested(10_000).as_bytes(),
        ] {
            let entry = kit.entry(payload);
            assert_eq!(entry["raw_base64"], STANDARD.encode(payload));
            assert_eq!((entry.get("message"), &entry["bytes"]), (None, &json!(payload.len())));
        }
        for payload in [
            &nested(MAX_DEPTH),
            r#"{"99999999999999999999": "-99999999999999999999", "a": [18446744073709551615, 1e22]}"#,
        ] {
            let sent: Value = serde_json::from_str(payload).unwrap();
            assert_eq!(kit.entry(payload.as_bytes())["message"], sent);
        }
    }

    #[test]
    fn a_prusas_messages_go_only_to_a_penguinslicer_that_reads_them() {
        let kit = kit_of(MAX_HELD_BYTES);
        let status = br#"{"prusalink": {"path": "/api/v1/status", "status": 200, "body": {}}}"#;
        kit.store.arrived(status, 0.0, "");
        kit.store.arrived(b"{\"print\": {}}", 0.0, "");
        // The first answer says that this one does not.
        kit.store.take_prusas(false);
        kit.store.told(true, None);
        kit.store.arrived(status, 0.0, "");
        assert_eq!(kit.store.waiting(10_000).len(), 1);
        // One of each path is passed on, and then none that says the same.
        kit.store.take_prusas(true);
        kit.store.told(true, Some(&json!({"ignored_paths": ["prusalink.body.at"], "pass_on_every_s": 60})));
        let job = br#"{"prusalink": {"path": "/api/v1/job", "status": 200, "body": {}}}"#;
        for said in [&status[..], job, status, job] {
            kit.store.arrived(said, 0.0, "");
        }
        assert_eq!(kit.store.waiting(10_000).len(), 3);
    }

    #[test]
    fn the_access_code_is_replaced_wherever_it_is_and_nothing_else_is() {
        let kit = kit();
        let mark = "[access code]";
        let payload =
            r#"{"40917253": ["x40917253y", 40917253, 40917253.0, 409172530, "4091", "\u00340917253"]}"#;
        let entry = kit.entry(payload.as_bytes());
        assert_eq!(
            entry["message"],
            json!({mark: [format!("x{mark}y"), mark, mark, 409_172_530, "4091", mark]})
        );
        assert_eq!((&entry["access_code_found"], &entry["bytes"]), (&json!(true), &json!(payload.len())));
        let entry = kit.entry(b"\xff40917253 \\u0034\\u0030917253\xff");
        assert_eq!(entry["raw_base64"], STANDARD.encode(b"\xff[access code] [access code]\xff"));
        assert_eq!(entry["access_code_found"], true);
        assert_eq!(kit.entry(b"{\"a\": \"4091\"}").get("access_code_found"), None);
        // One that is given later is taken out from then on.
        kit.store.secrets.add(Secret::AccessCode, "77777777");
        assert_eq!(kit.entry(b"{\"a\": \"77777777\"}")["message"], json!({"a": mark}));
    }

    #[test]
    fn messages_are_held_before_the_first_word_and_thrown_away_after_a_no() {
        let kit = kit_of(100);
        kit.hears(&json!({"a": 1}));
        assert_eq!((kit.all().len(), kit.store.has_waiting()), (0, false));
        kit.store.told(true, None);
        assert_eq!((kit.all().len(), kit.store.has_waiting()), (1, true));
        // One too many for the memory, which would be said.
        kit.hears(&json!({"a": 2}));
        assert!(kit.store.has_dropped());
        kit.store.told(false, None);
        kit.hears(&json!({"a": 3}));
        assert_eq!((kit.held_bytes(), kit.store.has_dropped()), (0, false));
        kit.store.told(true, None);
        kit.hears(&json!({"a": 4}));
        assert_eq!(kit.all().iter().map(|entry| entry["seq"].clone()).collect::<Vec<_>>(), [3]);
    }

    #[test]
    fn only_what_fits_is_offered_and_only_what_was_taken_is_forgotten() {
        let kit = kit();
        (0..3).for_each(|n| kit.hears(&json!({"n": n})));
        let two = python_json::text(&json!(kit.all()[..2])).len() - 2;
        assert_eq!([two, two - 1, 0].map(|room| kit.store.waiting(room).len()), [2, 1, 0]);
        kit.store.acknowledged(2);
        assert_eq!((kit.all()[0]["seq"].clone(), kit.all().len()), (json!(3), 1));
        kit.store.acknowledged(-1);
        assert_eq!(kit.held_bytes(), python_json::text(&kit.all()[0]).len());
        kit.store.acknowledged(3);
        assert_eq!(kit.held_bytes(), 0);
    }

    #[test]
    fn an_entry_of_the_largest_size_is_kept_and_one_byte_more_is_dropped() {
        let kit = kit();
        let head = python_json::text(&kit.entry(br#"{"a": ""}"#)).len();
        // `bytes` has five digits more.
        let fill = |more: usize| format!(r#"{{"a": "{}"}}"#, "x".repeat(MAX_ENTRY_BYTES - head - 5 + more));
        let entry = kit.entry(fill(0).as_bytes());
        assert_eq!(python_json::text(&entry).len(), MAX_ENTRY_BYTES);
        kit.store.arrived(fill(1).as_bytes(), AT, "");
        assert_eq!(kit.all().len(), 1);
        let dropped = json!({"count": 1, "bytes": fill(1).len(), "reason": "too_large"});
        assert_eq!(kit.store.dropped().map(Value::Object), Some(dropped));
        assert_eq!(kit.store.dropped(), None);
    }

    #[test]
    fn past_the_memory_the_oldest_go_and_are_counted() {
        let size = python_json::text(&kit().entry(b"{\"n\": 1}")).len();
        let kit = kit_of(3 * size);
        (1..=5).for_each(|n| kit.hears(&json!({"n": n})));
        kit.store.told(true, None);
        assert_eq!(kit.all().iter().map(|entry| entry["seq"].clone()).collect::<Vec<_>>(), [3, 4, 5]);
        assert_eq!(
            kit.store.dropped().map(Value::Object),
            Some(json!({"count": 2, "bytes": 14, "reason": "memory"}))
        );
    }

    // -- the filter -----------------------------------------------------------------------------

    fn filter(paths: &[&str]) -> Value {
        json!({"ignored_paths": paths, "pass_on_every_s": 60})
    }

    #[test]
    fn a_message_changed_only_in_what_is_ignored_is_left_out_and_counted() {
        let kit = kit();
        kit.store.told(true, Some(&filter(&["print.wifi", "print.ams[].trays[][].dry"])));
        let message = |wifi, dry, state| {
            status(json!({"wifi": wifi, "ams": [{"trays": [[{"dry": dry, "state": state}]]}, 7]}))
        };
        kit.hears(&message(1, 1, 1));
        kit.hears(&message(2, 1, 1));
        // Another kind in between hides no repeat.
        kit.hears(&json!({"print": {"command": "gcode_line"}}));
        kit.hears(&message(3, 2, 1));
        kit.hears(&message(3, 2, 2));
        assert_eq!(kit.left_out(), [0, 1, 1]);
        // As it came, ignored parts and all.
        assert_eq!(kit.all()[2]["message"], message(3, 2, 2));
        // 1 and true and 1.0 are three things.
        kit.hears(&message(3, 2, 2).to_string().replace("\"state\":2", "\"state\":2.0").parse().unwrap());
        assert_eq!(kit.all().len(), 4);
    }

    #[test]
    fn one_of_each_kind_goes_at_least_once_in_the_interval() {
        let kit = kit();
        kit.store.told(true, Some(&filter(&[])));
        for _ in 0..13 {
            kit.hears(&status(json!({})));
            kit.clock.advance(10.0);
        }
        assert_eq!(kit.left_out(), [0, 5, 5]);
    }

    #[test]
    fn each_printers_messages_are_compared_with_its_own() {
        let kit = kit();
        kit.store.told(true, Some(&filter(&[])));
        for printer in ["p1", "p2", "p1", "p2"] {
            kit.store.arrived(b"{\"a\": 1}", AT, printer);
        }
        assert_eq!(kit.all().len(), 2);
    }

    #[test]
    fn a_new_filter_begins_afresh_and_the_same_one_does_not() {
        let kit = kit();
        let mut say = |given: Option<Value>| {
            kit.store.told(true, given.as_ref());
            kit.hears(&status(json!({})));
            kit.all().len()
        };
        let given =
            [Some(filter(&[])), Some(filter(&[])), Some(filter(&["a"])), None, None, Some(filter(&["a"]))];
        assert_eq!(given.map(&mut say), [1, 1, 2, 3, 4, 5]);
        // A no forgets the count.
        kit.hears(&status(json!({})));
        kit.store.told(false, None);
        kit.store.told(true, Some(&filter(&["a"])));
        kit.hears(&status(json!({})));
        assert_eq!(kit.left_out(), [0]);
    }

    #[test]
    fn what_was_dropped_hides_no_repeat_and_loses_no_count() {
        let kit = kit();
        kit.store.told(true, Some(&filter(&[])));
        let large = json!({"a": "x".repeat(MAX_ENTRY_BYTES)});
        [status(json!({})), status(json!({})), large.clone(), large, json!({"b": 1})]
            .iter()
            .for_each(|message| kit.hears(message));
        assert_eq!(kit.left_out(), [0, 1]);
        assert_eq!(kit.store.dropped().unwrap()["count"], 2);
        // The memory holds two: the third drops the one that the fourth repeats.
        let kit = kit_of(2 * python_json::text(&kit.all()[0]).len());
        kit.store.told(true, Some(&filter(&[])));
        [1, 2, 3, 1].iter().for_each(|n| kit.hears(&json!({"print": {"command": format!("push_statu{n}")}})));
        assert_eq!(kit.all().last().unwrap()["message"]["print"]["command"], "push_statu1");
    }

    #[test]
    fn a_kind_past_the_most_remembered_is_always_passed_on() {
        let kit = kit();
        kit.store.told(true, Some(&filter(&[])));
        for _ in 0..2 {
            (0..=MAX_KINDS).for_each(|n| kit.hears(&json!({format!("kind{n}"): 1})));
        }
        assert_eq!(kit.all().len(), MAX_KINDS + 2);
    }

    #[test]
    fn a_filter_that_is_not_of_the_form_is_none_and_is_named_once() {
        let every = "pass_on_every_s is not a number from 1 to 3600";
        let form = "an ignored path is not of the form a.b[].c";
        let with = |paths: Value| json!({"ignored_paths": paths, "pass_on_every_s": 60});
        let lasting = |every: Value| json!({"ignored_paths": [], "pass_on_every_s": every});
        for (given, wrong) in [
            (json!([]), "not an object"),
            (json!({"pass_on_every_s": 60}), "ignored_paths is not a list"),
            (with(json!(vec!["a"; 65])), "more than 64 ignored paths"),
            (json!({"ignored_paths": []}), every),
            (lasting(json!(0.99)), every),
            (lasting(json!(3601)), every),
            (lasting(json!(true)), every),
            (lasting(json!("60")), every),
            (with(json!([1])), "an ignored path is not a text"),
            (with(json!(["é".repeat(201)])), "an ignored path is over 200 characters"),
            (with(json!([""])), form),
            (with(json!(["a..b"])), form),
            (with(json!(["a[0].b"])), form),
            (with(json!(["a[]b"])), form),
            (with(json!(["[]"])), form),
            (with(json!(["a]"])), form),
        ] {
            let kit = kit();
            assert_eq!(kit.store.told(true, Some(&given)).as_deref(), Some(wrong), "{given}");
            assert_eq!(kit.store.told(true, Some(&given)), None);
            (0..2).for_each(|_| kit.hears(&status(json!({}))));
            assert_eq!(kit.all().len(), 2);
        }
        let largest = json!({"ignored_paths": vec!["é".repeat(200); 64], "pass_on_every_s": 3600.0});
        assert_eq!(kit().store.told(true, Some(&largest)), None);
        assert_eq!(
            kit().store.told(true, Some(&json!({"ignored_paths": ["a[][]"], "pass_on_every_s": 1}))),
            None
        );
        assert_eq!(kit().store.told(true, Some(&Value::Null)), None);
    }
}
