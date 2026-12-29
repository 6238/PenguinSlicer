//! The printer's report, merged from its messages and passed on as the printer said it
//! (contracts/connector-relay.md, "The printer's report"). The connector reads only the main state of
//! it; what the rest means is the relay's to say.
//!
//! One reading for every model. An H2S sends its whole report each time (SEEN). A P1 or an A1 sends
//! what changed, and the whole only when asked (BELIEVED, from OrcaSlicer's source). So a message is
//! read by these rules:
//!
//! 1. `push_status` with `msg` 0 takes the place of the report held.
//! 2. `push_status` with `msg` 1 is merged: objects key by key at every depth, and a list by `id`
//!    when each of its entries, old and new, is an object with one. An entry not named stays
//!    (BELIEVED: a change never removes one). Any other list is replaced whole.
//! 3. With no `msg` it is as 1 when it names the main state, else as 2.
//! 4. A change that comes before any whole report asks for one.
//! 5. Any other message, a command's answer, is merged with its lists whole and without its `err`:
//!    there that is the command's own, and in a report it is the mark of the pause. A `msg` of
//!    another value is as 2, and noted once a connection.

use std::collections::HashMap;
use std::sync::Arc;

use serde_json::{Map, Value};

use crate::python_json;

pub type Report = Map<String, Value>;

/// The most bytes of a report passed on whole, as it is sent. A sync's body holds 65,536.
pub const LIMIT: usize = 49_152;

/// What is kept of a longer one: the contract's list, in its order.
pub const KEEP: [&str; 34] = [
    "gcode_state",
    "stg_cur",
    "mc_print_stage",
    "mc_print_sub_stage",
    "print_error",
    "mc_print_error_code",
    "hms",
    "mc_percent",
    "mc_remaining_time",
    "layer_num",
    "total_layer_num",
    "gcode_file_prepare_percent",
    "subtask_name",
    "subtask_id",
    "task_id",
    "job_id",
    "print_type",
    "nozzle_diameter",
    "nozzle_type",
    "flag3",
    "device",
    "ams",
    "vt_tray",
    "vir_slot",
    "command",
    "result",
    "reason",
    "fun",
    "home_flag",
    "aux",
    "ipcam",
    "lights_report",
    // A warning answer is judged by these two: the mark of the pause, and the kind of job.
    "err",
    "job_attr",
];

/// The report since the connection began.
#[derive(Default)]
pub struct Merged {
    /// Never changed once handed out.
    report: Arc<Report>,
    whole_seen: bool,
    odd_noted: bool,
}

/// What a message asks of whoever gave it.
#[derive(Debug, Default, PartialEq)]
pub struct Wants {
    /// A whole report is to be asked for (rule 4).
    pub whole_report: bool,
    /// A line about a `msg` of a value not known.
    pub note: Option<String>,
}

impl Merged {
    /// Merge in the `print` of one message.
    pub fn take(&mut self, mut report: Report) -> Wants {
        let mut wants = Wants::default();
        if report.get("command").is_some_and(|command| command != "push_status") {
            report.shift_remove("err");
            merge(Arc::make_mut(&mut self.report), report, false);
            return wants;
        }
        let msg = report.get("msg").cloned().unwrap_or_default();
        if msg.as_i64() == Some(0) || (msg.is_null() && carries_main_state(&report)) {
            self.report = Arc::new(report);
            self.whole_seen = true;
            return wants;
        }
        merge(Arc::make_mut(&mut self.report), report, true);
        if msg.as_i64() == Some(1) {
            wants.whole_report = !self.whole_seen;
        } else if !msg.is_null() && !self.odd_noted {
            self.odd_noted = true;
            let shown: String = python_json::words(&msg).chars().take(20).collect();
            wants.note = Some(format!(
                "the printer sent a status message with 'msg' {shown}, read as a report of what changed"
            ));
        }
        wants
    }

    pub fn report(&self) -> &Arc<Report> {
        &self.report
    }
}

/// Whether it names the printer's main state.
pub fn carries_main_state(report: &Report) -> bool {
    report.get("gcode_state").is_some_and(|state| !state.is_null() && state != "")
}

fn merge(into: &mut Report, new: Report, by_id: bool) {
    for (key, value) in new {
        match (into.get_mut(&key), value) {
            (Some(Value::Object(held)), Value::Object(value)) => merge(held, value, by_id),
            (Some(Value::Array(held)), Value::Array(value))
                if by_id && !value.is_empty() && with_ids(&value) && with_ids(held) =>
            {
                merge_by_id(held, value);
            }
            (_, value) => {
                into.insert(key, value);
            }
        }
    }
}

fn with_ids(entries: &[Value]) -> bool {
    entries.iter().all(|entry| entry.get("id").is_some())
}

/// Each new entry into the old one of its id, and one of a new id after the others. `"0"` and `0` are
/// two ids.
fn merge_by_id(held: &mut Vec<Value>, new: Vec<Value>) {
    let id = |entry: &Value| python_json::text(&entry["id"]);
    let mut places = HashMap::new();
    for (place, entry) in held.iter().enumerate() {
        places.entry(id(entry)).or_insert(place);
    }
    for entry in new {
        let place = *places.entry(id(&entry)).or_insert(held.len());
        match (held.get_mut(place), entry) {
            (Some(Value::Object(held)), Value::Object(entry)) => merge(held, entry, true),
            (_, entry) => held.push(entry),
        }
    }
}

/// The bytes of a report as it is sent.
pub fn size(report: &Report) -> usize {
    python_json::text(report).len()
}

/// The report, or, when it is longer than `limit`, what `KEEP` names of it, and whether it was cut. A
/// kept key that alone would pass the limit goes too, so a sync can always be sent.
pub fn bounded(report: &Arc<Report>, limit: usize) -> (Arc<Report>, bool) {
    if size(report) <= limit {
        return (report.clone(), false);
    }
    let mut kept = Report::new();
    for key in KEEP {
        if let Some(value) = report.get(key) {
            kept.insert(key.to_owned(), value.clone());
            if size(&kept) > limit {
                kept.shift_remove(key);
            }
        }
    }
    (Arc::new(kept), true)
}

#[cfg(test)]
mod tests {
    use serde_json::json;

    use super::*;

    fn object(value: Value) -> Report {
        let Value::Object(report) = value else { panic!("not an object: {value}") };
        report
    }

    /// Take each message's `print`; what the last of them wants.
    fn take(merged: &mut Merged, prints: &[Value]) -> Wants {
        prints.iter().map(|print| merged.take(object(print.clone()))).last().unwrap()
    }

    fn status(msg: i64, print: Value) -> Value {
        let mut print = object(print);
        print.insert("command".into(), "push_status".into());
        print.insert("msg".into(), msg.into());
        print.into()
    }

    fn report_of(prints: &[Value]) -> Value {
        let mut merged = Merged::default();
        take(&mut merged, prints);
        Value::Object((**merged.report()).clone())
    }

    fn whole() -> Value {
        json!({"gcode_state": "IDLE", "nozzle_diameter": "0.4", "hms": [{"attr": 1}, {"attr": 2}],
            "ams": {"ams": [{"id": "0", "tray": [{"id": "0", "tray_type": "PLA"}, {"id": "1", "tray_type": "PETG"}]}],
                    "tray_now": "0"}})
    }

    #[test]
    fn a_whole_report_takes_the_place_of_what_was_held() {
        let later = status(0, json!({"gcode_state": "RUNNING"}));
        assert_eq!(report_of(&[status(0, whole()), later.clone()]), later);
        // With no `msg`, one that names the main state is whole.
        let later = json!({"gcode_state": "RUNNING"});
        assert_eq!(report_of(&[whole(), later.clone()]), later);
    }

    #[test]
    fn a_change_is_merged_at_every_depth_and_its_lists_by_id() {
        let change = json!({"mc_percent": 3, "hms": [{"attr": 5}], "ams": {"tray_now": "1", "ams": [
            {"id": "0", "tray": [{"id": "1", "tray_type": ""}, {"id": 1, "tray_type": "ABS"}]}, {"id": "1"}]}});
        let expected = json!({"gcode_state": "IDLE", "nozzle_diameter": "0.4", "hms": [{"attr": 5}],
            "ams": {"ams": [
                {"id": "0", "tray": [{"id": "0", "tray_type": "PLA"}, {"id": "1", "tray_type": ""},
                                     {"id": 1, "tray_type": "ABS"}]},
                {"id": "1"}], "tray_now": "1"},
            "mc_percent": 3});
        assert_eq!(report_of(&[whole(), change.clone()]), expected, "no `msg`");
        let got = report_of(&[status(0, whole()), status(1, change)]);
        assert_eq!(got["ams"], expected["ams"]);
        assert_eq!((&got["gcode_state"], &got["hms"]), (&expected["gcode_state"], &expected["hms"]));
    }

    #[test]
    fn a_list_not_all_of_ids_is_replaced_whole() {
        for list in
            [json!([]), json!([{"tray": []}]), json!([{"id": "0"}, {"x": 1}]), json!(["0"]), json!(null)]
        {
            let got = report_of(&[whole(), json!({"ams": {"ams": list}})]);
            assert_eq!((&got["ams"]["ams"], &got["ams"]["tray_now"]), (&list, &json!("0")));
        }
        let merged = report_of(&[json!({"gcode_state": "IDLE", "a": ["0"]}), json!({"a": [{"id": 1}]})]);
        assert_eq!(merged["a"], json!([{"id": 1}]), "the old list had no ids");
    }

    #[test]
    fn a_commands_answer_is_merged_with_its_lists_whole_and_without_its_err() {
        let paused = status(0, json!({"gcode_state": "PAUSE", "err": "405008072", "ams": whole()["ams"]}));
        let answer = json!({"command": "ignore", "err": "83918962", "result": "SUCCESS",
                            "ams": {"ams": [{"id": "0"}]}});
        let got = report_of(&[paused, answer]);
        assert_eq!((&got["err"], &got["result"]), (&json!("405008072"), &json!("SUCCESS")));
        assert_eq!(got["ams"], json!({"ams": [{"id": "0"}], "tray_now": "0"}));
        assert_eq!((&got["command"], &got["gcode_state"]), (&json!("ignore"), &json!("PAUSE")));
        let none = report_of(&[whole(), json!({"command": null, "err": "1"})]);
        assert_eq!(none.get("err"), None, "a command of null is not a status either");
    }

    #[test]
    fn a_change_before_any_whole_report_asks_for_one() {
        let change = status(1, json!({"mc_percent": 3}));
        let asks = |prints: &[Value]| take(&mut Merged::default(), prints).whole_report;
        assert!(asks(std::slice::from_ref(&change)));
        assert!(asks(&[change.clone(), change.clone()]), "again until one comes");
        assert!(!asks(&[status(0, json!({})), change.clone()]));
        assert!(!asks(&[whole(), change.clone()]));
        assert!(!asks(&[json!({"mc_percent": 3})]), "with no `msg`");
        assert!(asks(&[json!({"command": "stop", "gcode_state": "IDLE"}), change]), "an answer is no report");
    }

    #[test]
    fn a_msg_of_another_value_is_a_change_and_noted_once() {
        let mut merged = Merged::default();
        let wants = take(&mut merged, &[whole(), json!({"msg": 2, "mc_percent": 5})]);
        let line = "the printer sent a status message with 'msg' 2, read as a report of what changed";
        assert_eq!(wants, Wants { whole_report: false, note: Some(line.into()) });
        assert_eq!(take(&mut merged, &[json!({"msg": "x", "mc_percent": 6})]), Wants::default());
        assert_eq!(
            (&merged.report()["gcode_state"], &merged.report()["mc_percent"]),
            (&json!("IDLE"), &json!(6))
        );
    }

    #[test]
    fn what_was_handed_out_never_changes() {
        let mut merged = Merged::default();
        take(&mut merged, &[whole()]);
        let before = merged.report().clone();
        take(&mut merged, &[json!({"ams": {"ams": [{"id": "0", "tray": [{"id": "0", "tray_type": ""}]}]}})]);
        assert_eq!(Value::Object((*before).clone()), whole());
        assert_ne!(before, *merged.report());
    }

    #[test]
    fn a_long_report_is_cut_to_what_is_kept() {
        let mut report: Report = KEEP.iter().map(|key| ((*key).to_owned(), json!(key))).collect();
        report.insert("net".into(), json!([1, 2, 3]));
        let whole = Arc::new(report.clone());
        assert_eq!(bounded(&whole, LIMIT), (whole.clone(), false));
        assert_eq!(bounded(&whole, size(&whole)), (whole.clone(), false), "at the limit");
        assert_eq!(bounded(&whole, size(&whole) - 1).0.len(), KEEP.len());
        report.insert("upgrade_state".into(), json!("x".repeat(60_000)));
        let (kept, cut) = bounded(&Arc::new(report.clone()), LIMIT);
        assert_eq!((kept.keys().map(String::as_str).collect::<Vec<_>>(), cut), (KEEP.to_vec(), true));
        // A key kept that would pass the limit by itself goes too, and the ones after it stay.
        report.insert("hms".into(), json!("y".repeat(60_000)));
        let kept = bounded(&Arc::new(report), LIMIT).0;
        assert_eq!((kept.len(), kept.contains_key("hms")), (KEEP.len() - 1, false));
    }

    #[test]
    fn the_size_is_of_the_bytes_sent() {
        assert_eq!(size(&object(json!({"a": "é"}))), r#"{"a": "\u00e9"}"#.len());
    }

    /// The names are those of the Python connector, read from its own file.
    #[test]
    fn the_keys_kept_are_the_python_connectors() {
        const PYTHON: &str =
            concat!(env!("CARGO_MANIFEST_DIR"), "/../connector/penguin_delivery_connector/printer_report.py");
        let text = std::fs::read_to_string(PYTHON).unwrap();
        let list = text.split("\nKEEP = (").nth(1).unwrap().split(')').next().unwrap();
        assert_eq!(list.split('\'').skip(1).step_by(2).collect::<Vec<_>>(), KEEP);
    }

    /// Any split of a report into a whole one and changes merges back to it (`make
    /// test-properties` of the Python connector). A small generator of its own makes the reports.
    #[test]
    fn any_split_into_a_whole_report_and_changes_merges_back() {
        for seed in 1..=300 {
            let mut dice = Dice(seed);
            let report = dice.object(3);
            let mut pieces: Vec<Value> = vec![json!({}); 4];
            split(&report, &mut pieces, &mut dice);
            let mut merged = Merged::default();
            for (n, piece) in pieces.into_iter().enumerate() {
                merged.take(object(status(i64::from(n > 0), piece)));
            }
            let mut got = (**merged.report()).clone();
            got.shift_remove("command");
            got.shift_remove("msg");
            assert_eq!(in_order(got.into()), in_order(report), "seed {seed}");
        }
    }

    /// Numbers that look drawn, the same for the same seed (xorshift).
    struct Dice(u64);

    impl Dice {
        fn below(&mut self, end: u64) -> u64 {
            self.0 ^= self.0 << 13;
            self.0 ^= self.0 >> 7;
            self.0 ^= self.0 << 17;
            self.0 % end
        }

        fn object(&mut self, depth: u32) -> Value {
            let keys = ["a", "b", "ams", "tray", "hms"];
            let count = 1 + self.below(4);
            (0..count)
                .map(|_| (keys[self.below(5) as usize].to_owned(), self.value(depth)))
                .collect::<Report>()
                .into()
        }

        fn value(&mut self, depth: u32) -> Value {
            match if depth == 0 { 0 } else { self.below(4) } {
                0 => json!([null, true, 7, "x", [1, 2], []])[self.below(6) as usize].take(),
                1 => json!({}),
                2 => self.object(depth - 1),
                _ => {
                    let count = 1 + self.below(3);
                    let entry = |n: u64, dice: &mut Self| {
                        let mut entry = object(dice.object(depth - 1));
                        entry.insert("id".into(), n.to_string().into());
                        entry.into()
                    };
                    (0..count).map(|n| entry(n, self)).collect::<Vec<Value>>().into()
                }
            }
        }
    }

    /// Give each leaf of `value` to one of the pieces, with the objects and ids it stands in.
    fn split(value: &Value, pieces: &mut [Value], dice: &mut Dice) {
        for (key, child) in value.as_object().unwrap() {
            let mut parts: Vec<Value> = vec![Value::Null; pieces.len()];
            let mut into = |part: &dyn Fn(&mut Value, Value), child: &Value, dice: &mut Dice| {
                let mut inner = vec![json!({}); pieces.len()];
                split(child, &mut inner, dice);
                let named = inner.iter().any(|part| part != &json!({}));
                let chosen = dice.below(pieces.len() as u64) as usize;
                for (n, inner) in inner.into_iter().enumerate() {
                    if inner != json!({}) || (!named && n == chosen) {
                        part(&mut parts[n], inner);
                    }
                }
            };
            match child {
                Value::Object(_) => into(&|part, inner| *part = inner, child, dice),
                Value::Array(entries) if !entries.is_empty() && with_ids(entries) => {
                    for entry in entries {
                        let mut rest = object(entry.clone());
                        let id = rest.shift_remove("id").unwrap();
                        let add = |part: &mut Value, mut inner: Value| {
                            inner["id"] = id.clone();
                            match part {
                                Value::Array(entries) => entries.push(inner),
                                _ => *part = json!([inner]),
                            }
                        };
                        into(&add, &rest.into(), dice);
                    }
                }
                _ => {
                    let n = dice.below(pieces.len() as u64) as usize;
                    pieces[n][key] = child.clone();
                    continue;
                }
            }
            for (piece, part) in pieces.iter_mut().zip(parts) {
                if !part.is_null() {
                    piece[key] = part;
                }
            }
        }
    }

    /// Lists with ids in the order of their ids: an entry first named in a later change comes last.
    fn in_order(value: Value) -> Value {
        match value {
            Value::Object(fields) => {
                fields.into_iter().map(|(key, child)| (key, in_order(child))).collect::<Report>().into()
            }
            Value::Array(entries) if with_ids(&entries) => {
                let mut entries: Vec<_> = entries.into_iter().map(in_order).collect();
                entries.sort_by_key(|entry| entry["id"].to_string());
                entries.into()
            }
            other => other,
        }
    }
}
