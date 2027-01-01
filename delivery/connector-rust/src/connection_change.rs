//! A changed address or access code of a printer, typed on the page, from `connection_change.py`
//! (README-details.md, "A connection change").
//!
//! Each value is tried at once, the address first, and kept only when the printer took it, so a wrong
//! one never replaces one that works. An access code that got no answer is kept in memory and tried
//! again when the printer next answers. Every sync names the change with each value's result: until
//! all are final and a sync with them was answered, and for ten minutes more, since that sync may have
//! been answered by a PenguinSlicer that does not hold the change.
//!
//! The values are secrets. None is shown, noted or sent back, and they are forgotten once every result is
//! final.
//!
//! A Prusa's values, its address, username and password, are a login only together: those given are tried
//! at once, the others as they are.

use std::collections::{BTreeMap, BTreeSet};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use serde_json::{Map, Value, json};

use crate::additions::{is_password, is_username};
use crate::ports::{Clock, Tell};
use crate::telemetry::fields;

/// How long the results of a finished change are named: PenguinSlicer holds one for as long.
const KEPT_S: f64 = 600.0;

/// What of a printer's connection is changed. In the order they are tried.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Part {
    Address,
    AccessCode,
    /// A Prusa's.
    Username,
    Password,
}

impl Part {
    const ALL: [Self; 4] = [Self::Address, Self::AccessCode, Self::Username, Self::Password];

    pub fn word(self) -> &'static str {
        match self {
            Self::Address => "address",
            Self::AccessCode => "access_code",
            Self::Username => "username",
            Self::Password => "password",
        }
    }

    /// The contract's form. An address is an IP address or a host name.
    fn takes(self, value: &str) -> bool {
        match self {
            Self::Address => {
                (1..=253).contains(&value.len())
                    && value
                        .bytes()
                        .all(|own| own.is_ascii_alphanumeric() || matches!(own, b'.' | b':' | b'-'))
            }
            Self::AccessCode => {
                (4..=32).contains(&value.len()) && value.bytes().all(|own| own.is_ascii_graphic())
            }
            Self::Username => is_username(value),
            Self::Password => is_password(value),
        }
    }
}

/// What came of a value.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Outcome {
    /// The printer took it, and it is written to the settings.
    Applied,
    Rejected,
    /// An access code that got no answer: the one that is not final.
    Pending,
    AddressSilent,
    /// The device there is another printer: the last four characters of its serial number.
    AddressOtherSerial(String),
    /// What answers at a Prusa's address is not PrusaLink.
    NotPrusalink,
    NotThisPrinter,
}

impl Outcome {
    pub fn word(&self) -> &'static str {
        match self {
            Self::Applied => "applied",
            Self::Rejected => "rejected",
            Self::Pending => "pending",
            Self::AddressSilent => "address_silent",
            Self::AddressOtherSerial(_) => "address_other_serial",
            Self::NotPrusalink => "not_prusalink",
            Self::NotThisPrinter => "not_this_printer",
        }
    }
}

type Results = Vec<(Part, Option<Outcome>)>;
type Values = Vec<(Part, String)>;

fn all_final(results: &Results) -> bool {
    results.iter().all(|(_, result)| result.as_ref().is_some_and(|result| *result != Outcome::Pending))
}

/// A change as a sync names it.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Report {
    pub id: String,
    pub results: Results,
}

impl Report {
    /// The entry of the sync's `connection_changes`, for the printer of that id, None for one of before.
    pub fn entry(&self, printer: Option<&str>) -> Value {
        let results: Map<_, _> = self
            .results
            .iter()
            .map(|(part, result)| (part.word().to_owned(), result.as_ref().map(Outcome::word).into()))
            .collect();
        let mut entry = json!({"id": self.id, "printer": printer, "results": results, "existing": null});
        for (_, result) in &self.results {
            if let Some(Outcome::AddressOtherSerial(end)) = result
                && !end.is_empty()
            {
                entry["other_serial_end"] = end.clone().into();
            }
        }
        entry
    }
}

/// A value to try. No `Debug`: it is a secret.
#[derive(Clone, PartialEq, Eq)]
pub struct Try {
    change: String,
    pub part: Part,
    pub value: String,
}

struct Change {
    /// Empty once every result is final.
    values: Values,
    results: Results,
    tried: Vec<Part>,
    /// When every result was final, or it was last given again since.
    final_at: Option<f64>,
    /// A sync with every final result was answered.
    answered: bool,
}

/// One change of a sync's answer, or None when it is not of the contract's form.
fn read(change: &Value) -> Option<(String, &str, Values)> {
    let id = change["id"].as_str()?;
    let hex = |own: u8| matches!(own, b'0'..=b'9' | b'a'..=b'f');
    if id.len() != 17 || !id.starts_with('c') || !id.bytes().skip(1).all(hex) {
        return None;
    }
    let printer = change["printer"].as_str().filter(|printer| !printer.is_empty())?;
    let given = change["values"].as_object()?;
    let of = |part: Part| {
        let value = given.get(part.word())?.as_str().filter(|value| part.takes(value))?;
        Some((part, value.to_owned()))
    };
    let values: Vec<_> = Part::ALL.into_iter().filter_map(of).collect();
    // One of another name, or of another form.
    (!values.is_empty() && values.len() == given.len()).then(|| (id.to_owned(), printer, values))
}

/// The changes given for one printer, and the one now named. The page's latest takes the place of
/// one before.
pub struct Changes {
    clock: Arc<dyn Clock>,
    tell: Arc<dyn Tell>,
    state: Mutex<State>,
}

#[derive(Default)]
struct State {
    version: u64,
    current: Option<String>,
    /// The current one, one whose value is being tried, and the finished ones for as long as they are kept.
    changes: BTreeMap<String, Change>,
    in_hand: Option<String>,
    seen: BTreeSet<String>,
    unread_said: Option<String>,
}

impl State {
    fn forget_old(&mut self, now: f64) {
        let held = [self.current.clone(), self.in_hand.clone()];
        self.changes.retain(|id, change| {
            held.iter().flatten().any(|own| own == id) || change.final_at.is_some_and(|at| now - at < KEPT_S)
        });
    }

    fn current(&mut self) -> Option<(&String, &mut Change)> {
        let current = self.current.as_ref()?;
        Some((current, self.changes.get_mut(current)?))
    }

    fn set(&mut self, id: &str, part: Part, outcome: Outcome, now: f64) {
        if let Some(change) = self.changes.get_mut(id) {
            for (_, result) in change.results.iter_mut().filter(|(own, _)| *own == part) {
                *result = Some(outcome.clone());
            }
            if all_final(&change.results) {
                change.values.clear();
                change.final_at = Some(now);
            }
        }
        self.version += 1;
    }
}

impl Changes {
    pub fn new(clock: Arc<dyn Clock>, tell: Arc<dyn Tell>) -> Self {
        Self { clock, tell, state: Mutex::default() }
    }

    fn state(&self) -> MutexGuard<'_, State> {
        self.state.lock().unwrap_or_else(PoisonError::into_inner)
    }

    fn note(&self, id: &str, part: Part, result: &str) {
        let text = format!("connection_change: change {id}, {}: {result}", part.word().replace('_', " "));
        let of = json!({"change_id": id, "value": part.word(), "result": result});
        self.tell.note("connection_change", &text, fields(of));
    }

    /// One change of a sync's answer. `names` is this printer's id, or its serial number while it has
    /// none. A change that names another is tried in no part; so is every one when `names` is empty.
    pub fn given(&self, change: &Value, names: &str) {
        let Some((id, printer, values)) = read(change) else { return self.not_read(change) };
        let now = self.clock.now();
        // Before anything else, for another printer's too.
        for (_, code) in values.iter().filter(|(part, _)| matches!(part, Part::AccessCode | Part::Password)) {
            self.tell.add_secret(code);
        }
        let same = |name: &str| name.trim().to_uppercase();
        let own = same(printer) == same(names);
        let parts: Vec<_> = values.iter().map(|(part, _)| *part).collect();
        {
            let mut state = self.state();
            if !state.seen.insert(id.clone()) {
                return state.given_again(&id, now);
            }
            let change = Change {
                values,
                results: parts.iter().map(|part| (*part, None)).collect(),
                tried: if own { Vec::new() } else { parts.clone() },
                final_at: None,
                answered: false,
            };
            state.changes.insert(id.clone(), change);
            state.current = Some(id.clone());
            state.forget_old(now);
            if !own {
                parts.iter().for_each(|part| state.set(&id, *part, Outcome::NotThisPrinter, now));
            }
            state.version += 1;
        }
        parts.iter().for_each(|part| self.note(&id, *part, "taken"));
        if !own {
            parts.iter().for_each(|part| self.note(&id, *part, Outcome::NotThisPrinter.word()));
        }
    }

    fn not_read(&self, change: &Value) {
        // Its keys alone: a value may be a secret.
        let shown = match change {
            Value::Object(own) => {
                let mut keys: Vec<_> = own.keys().map(|key| format!("'{key}'")).collect();
                keys.sort();
                format!("[{}]", keys.join(", ")).chars().take(120).collect()
            }
            Value::Array(_) => "list".to_owned(),
            Value::String(_) => "str".to_owned(),
            Value::Bool(_) => "bool".to_owned(),
            Value::Number(own) => if own.is_f64() { "float" } else { "int" }.to_owned(),
            // None was given.
            Value::Null => return,
        };
        if self.state().unread_said.replace(shown.clone()).as_ref() != Some(&shown) {
            let text = "PenguinSlicer gave a change of the printer's connection of a shape this version does \
                        not read; it is not taken";
            self.tell.note("connection_change_unread", text, fields(json!({ "keys": shown })));
        }
    }

    /// The change to name in a sync now.
    pub fn report(&self) -> Option<Report> {
        let now = self.clock.now();
        let mut state = self.state();
        let (id, change) = state.current()?;
        if change.answered && change.final_at.is_some_and(|at| now - at >= KEPT_S) {
            state.current = None;
            state.forget_old(now);
            return None;
        }
        Some(Report { id: id.clone(), results: change.results.clone() })
    }

    /// Whether a change has a value still to be tried, or a result PenguinSlicer has not heard.
    pub fn in_hand(&self) -> bool {
        self.state().current().is_some_and(|(_, change)| !change.answered)
    }

    /// A sync that named `sent` was answered.
    pub fn synced(&self, sent: &Report) {
        if let Some((id, change)) = self.state().current()
            && *id == sent.id
            && change.final_at.is_some()
            && all_final(&sent.results)
        {
            change.answered = true;
        }
    }

    /// Moves at each change taken and at each result.
    pub fn version(&self) -> u64 {
        self.state().version
    }

    /// The next value to try. An access code that is pending is given again once the printer has
    /// answered.
    pub fn next(&self, printer_answered: bool) -> Option<Try> {
        let mut state = self.state();
        let (id, change) = state.current()?;
        let pending =
            |part: Part| printer_answered && change.results.contains(&(part, Some(Outcome::Pending)));
        let (part, value) =
            change.values.iter().find(|(part, _)| !change.tried.contains(part) || pending(*part))?.clone();
        change.tried.push(part);
        let found = Try { change: id.clone(), part, value };
        state.in_hand = Some(found.change.clone());
        Some(found)
    }

    /// Every value to try now, for a Prusa, whose values are tried together.
    pub fn next_together(&self, printer_answered: bool) -> Option<Vec<Try>> {
        let mut state = self.state();
        let (id, change) = state.current()?;
        let pending =
            |part: Part| printer_answered && change.results.contains(&(part, Some(Outcome::Pending)));
        let due = |part: Part| !change.tried.contains(&part) || pending(part);
        let values = change.values.iter().filter(|(part, _)| due(*part)).cloned();
        let found: Vec<_> = values.map(|(part, value)| Try { change: id.clone(), part, value }).collect();
        change.tried.extend(found.iter().map(|one| one.part));
        let id = found.first()?.change.clone();
        state.in_hand = Some(id);
        Some(found)
    }

    /// What came of `tried`. A second `Pending` is no news.
    pub fn ended(&self, tried: &Try, outcome: Outcome) {
        let now = self.clock.now();
        let news = {
            let mut state = self.state();
            let before = state.changes.get(&tried.change).map(|change| &change.results);
            let news = !(outcome == Outcome::Pending
                && before.is_some_and(|all| all.contains(&(tried.part, Some(Outcome::Pending)))));
            if news {
                state.set(&tried.change, tried.part, outcome.clone(), now);
            }
            state.in_hand = None;
            state.forget_old(now);
            news
        };
        if news {
            self.note(&tried.change, tried.part, outcome.word());
        }
    }
}

impl State {
    /// PenguinSlicer never heard the results: they are named again for as long as at first, and nothing
    /// is tried again. Nothing when they are kept no more, or a change that is not finished is named.
    fn given_again(&mut self, id: &str, now: f64) {
        if self.current().is_some_and(|(_, current)| current.final_at.is_none()) {
            return;
        }
        let Some(change) = self.changes.get_mut(id) else { return };
        if change.final_at.is_some_and(|at| now - at < KEPT_S) {
            (change.final_at, change.answered) = (Some(now), false);
            self.current = Some(id.to_owned());
            self.version += 1;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::fakes::{FakeClock, FakeTell, Told};

    const ID: &str = "c4e1a9b07d2f3c681";
    const PRINTER: &str = "p0123456789abcdef";

    fn changes() -> (Arc<FakeClock>, Arc<FakeTell>, Changes) {
        let clock = FakeClock::new();
        let tell = FakeTell::new(&clock);
        (clock.clone(), tell.clone(), Changes::new(clock, tell))
    }

    fn change(id: &str, values: Value) -> Value {
        json!({"id": id, "printer": PRINTER, "values": values})
    }

    fn results(changes: &Changes) -> Value {
        changes.report().expect("a change").entry(None)["results"].take()
    }

    fn told(tell: &FakeTell) -> Vec<(String, String)> {
        let word = |note: &crate::ports::Fields, key: &str| note[key].as_str().unwrap().to_owned();
        tell.noted("connection_change")
            .iter()
            .map(|note| (word(note, "value"), word(note, "result")))
            .collect()
    }

    #[test]
    fn the_address_is_tried_first_and_each_result_is_named_and_noted() {
        let (_, tell, changes) = changes();
        changes.given(&change(ID, json!({"access_code": "NEWCODE1", "address": "192.168.1.57"})), PRINTER);
        assert!(matches!(&tell.told()[0], Told::Secret(code) if code == "NEWCODE1"), "before all else");
        assert_eq!(
            changes.report().unwrap().entry(Some(PRINTER)),
            json!({"id": ID, "printer": PRINTER, "results": {"address": null, "access_code": null},
                   "existing": null})
        );
        let first = changes.next(false).unwrap();
        assert_eq!((first.part, first.value.as_str()), (Part::Address, "192.168.1.57"));
        changes.ended(&first, Outcome::AddressOtherSerial("9C31".into()));
        let second = changes.next(false).unwrap();
        assert_eq!((second.part, second.value.as_str()), (Part::AccessCode, "NEWCODE1"));
        changes.ended(&second, Outcome::Applied);
        assert!(changes.next(true).is_none());
        let entry = changes.report().unwrap().entry(None);
        assert_eq!(entry["results"], json!({"address": "address_other_serial", "access_code": "applied"}));
        assert_eq!((&entry["other_serial_end"], &entry["printer"]), (&json!("9C31"), &Value::Null));
        let words = [
            ("address", "taken"),
            ("access_code", "taken"),
            ("address", "address_other_serial"),
            ("access_code", "applied"),
        ];
        assert_eq!(told(&tell), words.map(|(value, result)| (value.into(), result.into())));
        assert!(!format!("{:?}", &tell.told()[1..]).contains("NEWCODE1"));
        assert!(changes.state().changes[ID].values.is_empty(), "forgotten");
    }

    #[test]
    fn a_pending_code_is_tried_again_only_when_the_printer_answers() {
        let (_, tell, changes) = changes();
        changes.given(&change(ID, json!({"access_code": "NEWCODE1"})), PRINTER);
        let tried = changes.next(false).unwrap();
        changes.ended(&tried, Outcome::Pending);
        assert!(changes.next(false).is_none());
        // Pending again: nothing new to say.
        let version = changes.version();
        let tried = changes.next(true).unwrap();
        changes.ended(&tried, Outcome::Pending);
        assert_eq!(changes.version(), version);
        let tried = changes.next(true).unwrap();
        changes.ended(&tried, Outcome::Rejected);
        assert!(changes.next(true).is_none() && changes.version() > version);
        assert_eq!(told(&tell).len(), 3);
        assert_eq!(results(&changes), json!({"access_code": "rejected"}));
    }

    #[test]
    fn it_is_named_until_a_sync_with_its_results_was_answered_and_ten_minutes_more() {
        let (clock, _, changes) = changes();
        changes.given(&change(ID, json!({"access_code": "NEWCODE1"})), PRINTER);
        let without = changes.report().unwrap();
        let tried = changes.next(false).unwrap();
        changes.ended(&tried, Outcome::Applied);
        changes.synced(&without);
        clock.advance(KEPT_S);
        let report = changes.report().expect("no sync with its results was answered");
        changes.synced(&report);
        assert_eq!(changes.report(), None);
        assert!(changes.state().changes.is_empty());
    }

    #[test]
    fn a_finished_change_given_again_is_named_again_and_not_tried() {
        let (clock, _, changes) = changes();
        let first = change(ID, json!({"access_code": "NEWCODE1"}));
        let second = change("c00000000000000aa", json!({"access_code": "NEWCODE2"}));
        for one in [&first, &second] {
            changes.given(one, PRINTER);
            // Given again while it is not finished: nothing.
            changes.given(one, PRINTER);
            let tried = changes.next(false).unwrap();
            assert!(changes.next(false).is_none());
            changes.ended(&tried, Outcome::Applied);
        }
        changes.synced(&changes.report().unwrap());
        clock.advance(KEPT_S - 1.0);
        changes.given(&first, PRINTER);
        let report = changes.report().unwrap();
        assert_eq!((report.id.as_str(), changes.next(true).is_none()), (ID, true));
        changes.synced(&report);
        clock.advance(KEPT_S - 1.0);
        assert_eq!(changes.report(), Some(report));
        clock.advance(1.0);
        assert_eq!(changes.report(), None);
        changes.given(&first, PRINTER);
        assert_eq!((changes.report(), changes.next(true).is_none()), (None, true));
    }

    #[test]
    fn a_later_change_takes_the_place_of_one_whose_try_is_in_hand() {
        let (_, _, changes) = changes();
        changes.given(&change(ID, json!({"address": "192.168.1.57", "access_code": "NEWCODE1"})), PRINTER);
        let tried = changes.next(false).unwrap();
        let later = "c00000000000000aa";
        changes.given(&change(later, json!({"access_code": "NEWCODE2"})), PRINTER);
        changes.ended(&tried, Outcome::Applied);
        assert_eq!(changes.report().unwrap().id, later);
        assert_eq!(changes.state().changes.keys().collect::<Vec<_>>(), [later], "its code is held no more");
        assert_eq!(changes.next(false).unwrap().value, "NEWCODE2");
    }

    #[test]
    fn a_change_for_another_printer_is_tried_in_no_part() {
        for names in ["p00000000000000ff", ""] {
            let (_, tell, changes) = changes();
            changes.given(&change(ID, json!({"access_code": "NEWCODE1", "address": "a.local"})), names);
            assert!(changes.next(true).is_none());
            let not = json!({"address": "not_this_printer", "access_code": "not_this_printer"});
            assert_eq!(results(&changes), not);
            assert!(tell.told().contains(&Told::Secret("NEWCODE1".into())));
        }
        // By a serial number, whatever its case.
        let (_, _, changes) = changes();
        changes.given(&change(ID, json!({"address": "a.local"})), " P0123456789ABCDEF");
        assert!(changes.next(false).is_some());
    }

    #[test]
    fn a_change_of_another_form_is_not_taken_and_said_once() {
        let (_, tell, changes) = changes();
        for wrong in [
            json!("x"),
            change("c1", json!({"access_code": "NEWCODE1"})),
            change("cG000000000000000", json!({"access_code": "NEWCODE1"})),
            change(ID, json!({})),
            change(ID, json!({"access_code": "has space"})),
            change(ID, json!({"access_code": "abc"})),
            change(ID, json!({"access_code": "x".repeat(33)})),
            change(ID, json!({"address": "a/b"})),
            change(ID, json!({"address": "a.local", "other": 1})),
            change(ID, json!({"address": "a.local", "access_code": 12345678})),
            json!({"id": ID, "printer": "", "values": {"address": "a.local"}}),
        ] {
            changes.given(&wrong, PRINTER);
            assert!(changes.report().is_none() && changes.next(true).is_none(), "{wrong}");
        }
        // The keys, once while they stay the same.
        let said = tell.noted("connection_change_unread");
        assert_eq!((said.len(), &said[1]["keys"]), (2, &json!("['id', 'printer', 'values']")));
        assert_eq!(tell.told().len(), 2);
    }
}
