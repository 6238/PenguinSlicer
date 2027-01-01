//! Printers being added, from `additions.py`: a person typed a printer's serial number, address and
//! access code on the page, or a Prusa's address, username and password, and PenguinSlicer hands them to
//! this connector in a sync's answer. The check at the printer is `connection_check::PrinterCheck`.
//!
//! - The access code is a secret before anything else is done with it.
//! - Each addition is checked once, one at a time, off the main loop's thread. One handed out again is
//!   ignored while it is held, and its result is named again after that.
//! - Every sync names in `checking` those held and not reported, so PenguinSlicer goes on sending
//!   `forget` until each is gone.
//! - The printer is written only when it was not forgotten in this run and the token is still the one
//!   the addition came under. Any change of the token drops every addition, with no result.

use std::collections::{BTreeSet, VecDeque};
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use serde_json::{Value, json};

use crate::connections::prusalink::serial_end;
use crate::ports::{CheckPrinter, Checked, Place, Ports, PrusaCheck, Runner, Tell};
use crate::python_json;
use crate::settings::{self, MAX_PRINTERS, Printer, is_id};
use crate::settings_writer::{Key, SettingsWriter};
use crate::system::said;
use crate::telemetry::fields;

/// Another of the printers held has the serial number. Every other result is a `Checked`.
const ALREADY_ADDED: &str = "already_added";
/// The finished additions kept, for when PenguinSlicer hands one out again.
const FINISHED_KEPT: usize = 100;

/// An addition as it was read.
#[derive(Clone, PartialEq, Eq)]
struct Addition {
    id: String,
    printer: String,
    place: Place,
    /// The model of a Prusa a person chose. None from a PenguinSlicer that knows the MK3S+ alone.
    model: Option<String>,
    /// The token it came under.
    token: String,
}

impl Addition {
    /// Whether this printer connector holds its printer already, by what PenguinSlicer gave.
    fn is_held_as(&self, held: &Printer) -> bool {
        // A Prusa's serial number comes with the check. Its own id is enough: only a check adds it.
        self.place.is_prusa() || same_serial(&held.printer_serial, &self.place.serial)
    }
}

fn within(text: &str, lengths: std::ops::RangeInclusive<usize>, is: impl Fn(u8) -> bool) -> bool {
    lengths.contains(&text.len()) && text.bytes().all(is)
}

/// The host of an address, and the simulated printer's ports when it names them, `host:mqtt,ftps`.
fn read_address(address: &str) -> Option<(String, Ports)> {
    let plain = |byte: u8| byte.is_ascii_alphanumeric() || matches!(byte, b'.' | b'-');
    if let Some((host, ports)) = address.split_once(':')
        && let Some((mqtt, ftps)) = ports.split_once(',')
    {
        let port = |text: &str| {
            let digits = within(text, 1..=5, |byte| byte.is_ascii_digit());
            digits.then(|| text.parse::<u16>().ok()).flatten().filter(|port| *port > 0)
        };
        let ports = Ports { mqtt: Some(port(mqtt)?), ftps: Some(port(ftps)?) };
        return within(host, 1..=253, plain).then(|| (host.to_owned(), ports));
    }
    within(address, 1..=253, |byte| plain(byte) || byte == b':')
        .then(|| (address.to_owned(), Ports::default()))
}

/// The host of a Prusa's address, and PrusaLink's port when the address names one.
pub(crate) fn read_prusa_address(address: &str) -> Option<(String, Ports)> {
    let (host, port) = address.split_once(':').map_or((address, None), |(host, port)| (host, Some(port)));
    let plain = |byte: u8| byte.is_ascii_alphanumeric() || matches!(byte, b'.' | b'-');
    let port = match port {
        None => 80,
        Some(port) => within(port, 1..=5, |byte| byte.is_ascii_digit()).then(|| port.parse().ok())??,
    };
    (within(host, 1..=253, plain) && port > 0)
        .then(|| (host.to_owned(), Ports { mqtt: Some(port), ftps: None }))
}

/// READ: PrusaLink takes no shorter username, and a signature cannot hold the two letters.
pub(crate) fn is_username(text: &str) -> bool {
    text.chars().count() >= 3
        && text.len() <= 256
        && !text.chars().any(|letter| letter.is_control() || matches!(letter, ':' | '"'))
}

pub(crate) fn is_password(text: &str) -> bool {
    (1..=256).contains(&text.len()) && !text.chars().any(char::is_control)
}

/// A model's name as PenguinSlicer has it, without `Prusa`: `MK4S`, `CORE One`.
fn is_model(text: &str) -> bool {
    within(text, 1..=40, |byte| byte.is_ascii_alphanumeric() || matches!(byte, b' ' | b'+' | b'-' | b'.'))
}

fn read_prusa(values: &Value) -> Option<Place> {
    let (host, ports) = read_prusa_address(values["address"].as_str()?)?;
    let username = values["username"].as_str().filter(|text| is_username(text))?.to_owned();
    let access_code = values["password"].as_str().filter(|text| is_password(text))?.to_owned();
    Some(Place { host, ports, serial: String::new(), access_code, username: Some(username) })
}

/// An entry of a sync's `connection_changes` with `add` true. None when it is of another shape. The
/// ports are taken only from a front server that is not hosted; from a hosted one the address names the
/// host alone.
fn read(change: &Value, ports_allowed: bool) -> Option<Addition> {
    let text = |value: &Value| value.as_str().map(str::to_owned);
    let values = &change["values"];
    let id = text(&change["id"]).filter(|id| is_id('c', id))?;
    let printer = text(&change["printer"]).filter(|id| is_id('p', id))?;
    match change["kind"].as_str() {
        Some("prusa") => {
            let model = match &change["model"] {
                Value::Null => None,
                given => Some(text(given).filter(|own| is_model(own))?),
            };
            return Some(Addition { id, printer, place: read_prusa(values)?, model, token: String::new() });
        }
        None if change["kind"].is_null() => {}
        _ => return None,
    }
    let serial = text(&values["serial"]).filter(|own| within(own, 8..=32, |b| b.is_ascii_alphanumeric()))?;
    let access_code =
        text(&values["access_code"]).filter(|own| within(own, 4..=32, |b| b.is_ascii_graphic()))?;
    let (host, ports) = read_address(values["address"].as_str()?)?;
    let ports = if ports_allowed { ports } else { Ports::default() };
    let place = Place { host, ports, serial, access_code, username: None };
    Some(Addition { id, printer, place, model: None, token: String::new() })
}

fn same_serial(one: &str, other: &str) -> bool {
    one.trim().to_uppercase() == other.trim().to_uppercase()
}

/// What a Prusa's result says beside its word.
#[derive(Default)]
struct Told {
    serial_end: Option<String>,
    /// PrusaLink's answer about itself.
    version: Value,
    /// Why there was none.
    detail: String,
}

type OnAdded = Box<dyn Fn(Key) + Send + Sync>;

pub struct Around {
    pub writer: Arc<SettingsWriter>,
    pub check: Arc<dyn CheckPrinter>,
    /// Runs the checks, off the main loop's thread.
    pub runner: Arc<dyn Runner>,
    pub tell: Arc<dyn Tell>,
    /// Told of each printer written.
    pub on_added: OnAdded,
    pub ports_allowed: bool,
}

pub struct Additions {
    around: Around,
    state: Mutex<State>,
}

#[derive(Default)]
struct State {
    waiting: VecDeque<Addition>,
    /// The one being checked. None once it is dropped, so what the check finds is then nobody's.
    checking: Option<Addition>,
    /// Whether a check runs, of a dropped addition too.
    busy: bool,
    /// The results no answered sync has carried yet, as the body gives them.
    results: Vec<Value>,
    finished: VecDeque<Value>,
    /// The additions of a Prusa among the results: only a relay with `prusa_link` hears of them.
    prusas: BTreeSet<String>,
    unread_said: String,
    version: u64,
}

impl State {
    fn held(&self) -> impl Iterator<Item = &Addition> {
        self.checking.iter().chain(&self.waiting)
    }

    fn name(&mut self, report: &Value) {
        if !self.results.contains(report) {
            self.results.push(report.clone());
        }
        self.version += 1;
    }
}

impl Additions {
    pub fn new(around: Around) -> Self {
        Self { around, state: Mutex::default() }
    }

    fn state(&self) -> MutexGuard<'_, State> {
        self.state.lock().unwrap_or_else(PoisonError::into_inner)
    }

    fn note(&self, kind: &str, text: &str, given: Value) {
        self.around.tell.note(kind, text, fields(given));
    }

    // -- from a sync's answer --------------------------------------------------------------------

    /// One entry with `add` true.
    pub fn given(&self, change: &Value) {
        let Some(mut addition) = read(change, self.around.ports_allowed) else {
            return self.say_unread(change);
        };
        self.around.tell.add_secret(&addition.place.access_code);
        {
            let mut state = self.state();
            if let Some(report) = state.finished.iter().find(|report| report["id"] == *addition.id).cloned() {
                if !state.results.contains(&report) {
                    state.name(&report);
                }
                return;
            }
            if state.held().any(|held| held.id == addition.id) {
                return;
            }
        }
        let (id, printer) = (addition.id.clone(), addition.printer.clone());
        let held = self.around.writer.with_id(&printer);
        if let Some((_, held)) = held.filter(|(_, held)| addition.is_held_as(held)) {
            return self.applied(&addition, &held.printer_serial, Value::Null);
        }
        if addition.place.is_prusa() {
            self.state().prusas.insert(id.clone());
        }
        addition.token = self.around.writer.settings().token;
        {
            let mut state = self.state();
            state.waiting.push_back(addition);
            state.version += 1;
        }
        let text = format!("collected the addition {id} of printer {printer}");
        self.note("addition_collected", &text, json!({"printer": printer, "addition": id}));
    }

    fn say_unread(&self, change: &Value) {
        let mut keys: Vec<_> =
            change.as_object().into_iter().flatten().map(|(key, _)| key.as_str()).collect();
        keys.sort_unstable();
        let shown: String = python_json::text(&keys).chars().take(120).collect();
        if std::mem::replace(&mut self.state().unread_said, shown.clone()) != shown {
            let text = "PenguinSlicer gave an addition of a printer of a shape this version does not read; \
                        it is not taken";
            self.note("addition_unread", text, json!({ "keys": shown }));
        }
    }

    /// The sync body's `checking`.
    pub fn checking(&self, with_prusas: bool) -> Vec<String> {
        let state = self.state();
        let named = state.held().filter(|addition| with_prusas || !addition.place.is_prusa());
        named.map(|addition| addition.printer.clone()).collect()
    }

    /// The results, as entries of the sync body's `connection_changes`.
    pub fn reports(&self, with_prusas: bool) -> Vec<Value> {
        let state = self.state();
        let is_prusas = |report: &Value| report["id"].as_str().is_some_and(|id| state.prusas.contains(id));
        state.results.iter().filter(|report| with_prusas || !is_prusas(report)).cloned().collect()
    }

    /// A sync that carried these results was answered.
    pub fn synced(&self, sent: &[Value]) {
        self.state().results.retain(|report| !sent.contains(report));
    }

    /// Moves with every addition taken, dropped or finished: a sync is then due at once.
    pub fn news(&self) -> u64 {
        self.state().version
    }

    // -- dropping them -----------------------------------------------------------------------------

    /// PenguinSlicer said to forget this printer.
    pub fn forget(&self, printer: &str) {
        self.drop_those(|addition| addition.printer == printer);
    }

    /// The token changed, or the pairing was removed.
    pub fn drop_all(&self) {
        self.drop_those(|_| true);
    }

    fn drop_those(&self, goes: impl Fn(&Addition) -> bool) {
        let mut state = self.state();
        state.waiting.retain(|addition| !goes(addition));
        state.checking.take_if(|addition| goes(addition));
        state.version += 1;
    }

    // -- the checks ----------------------------------------------------------------------------------

    /// Nothing waits, is checked, or is still to be told.
    pub fn is_idle(&self) -> bool {
        let state = self.state();
        state.waiting.is_empty() && !state.busy && state.results.is_empty()
    }

    /// Begin the next check when none runs.
    pub fn work(self: &Arc<Self>) {
        let addition = {
            let mut state = self.state();
            if state.busy {
                return;
            }
            let Some(addition) = state.waiting.pop_front() else { return };
            state.busy = true;
            state.checking = Some(addition.clone());
            addition
        };
        let me = self.clone();
        self.around.runner.run(Box::new(move || {
            me.check(&addition);
            let mut state = me.state();
            (state.busy, state.checking) = (false, None);
            state.version += 1;
        }));
    }

    fn is_gone(&self, addition: &Addition) -> bool {
        self.state().checking.is_none()
            || addition.token != self.around.writer.settings().token
            || self.around.writer.was_forgotten(&addition.printer)
    }

    fn check(&self, addition: &Addition) {
        if self.is_gone(addition) {
            return;
        }
        let (id, printer) = (&addition.id, &addition.printer);
        let about = json!({"printer": printer, "addition": id});
        let dropped =
            || self.note("addition_abandoned", &format!("the addition {id} was abandoned"), about.clone());
        let mut place = addition.place.clone();
        let breaks = |panic: Box<dyn std::any::Any + Send>| {
            let text = format!("the check of the addition {id} failed: {}", said(&*panic));
            self.note("addition_check_failed", &text, about.clone());
        };
        let mut version = Value::Null;
        // A Prusa's serial number is what PrusaLink tells, so it is asked before anything else.
        if place.is_prusa() {
            let any_model = addition.model.is_some();
            let asked = catch_unwind(AssertUnwindSafe(|| self.around.check.check_prusa(&place, any_model)));
            let PrusaCheck { found, serial, version: told, detail } = asked.unwrap_or_else(|panic| {
                breaks(panic);
                PrusaCheck::of(Checked::AddressSilent)
            });
            version = told;
            if self.is_gone(addition) {
                return dropped();
            }
            if found != Checked::Applied {
                let more = Told { version, detail, ..Told::default() };
                return self.report_with(id, printer, found.word(), None, more);
            }
            place.serial = serial;
        }
        let twin = self.around.writer.printers().into_iter().find(|(_, other)| {
            other.printer != *printer && !other.unknown && same_serial(&other.printer_serial, &place.serial)
        });
        if let Some((_, other)) = twin {
            return self.report(id, printer, ALREADY_ADDED, Some(&other.printer));
        }
        // A check that breaks is a printer that does not take the connection.
        let found = if place.is_prusa() {
            Checked::Applied
        } else {
            let checked = catch_unwind(AssertUnwindSafe(|| self.around.check.check(&place)));
            checked.unwrap_or_else(|panic| {
                breaks(panic);
                Checked::NotAccepting
            })
        };
        if self.is_gone(addition) {
            return dropped();
        }
        if found != Checked::Applied {
            return self.report(id, printer, found.word(), None);
        }
        let of_before = if place.is_prusa() { settings::PRUSA_MODEL } else { "" };
        let model = addition.model.as_deref().unwrap_or(of_before);
        let Place { host, ports, serial, access_code, username } = place;
        let entry = Printer {
            printer: printer.clone(),
            printer_ip: host,
            printer_serial: serial,
            access_code,
            username,
            printer_model: model.into(),
            printer_found_by: "typed".into(),
            printer_mqtt_port: ports.mqtt.unwrap_or(0),
            printer_ftps_port: ports.ftps.unwrap_or(0),
            ..Printer::default()
        };
        let added = self.around.writer.add(entry, &addition.token);
        if let Err(error) = added.saved {
            // It is held in memory: the printer runs, and the next write of the file holds it.
            let text = format!("the settings file could not be written for printer {printer} ({error})");
            self.note("addition_not_saved", &text, about.clone());
        }
        let Some(key) = added.result else {
            if self.is_gone(addition) {
                return dropped();
            }
            let text = format!(
                "the addition {id} was not written: this printer connector holds {MAX_PRINTERS} printers"
            );
            return self.note("addition_not_written", &text, about);
        };
        let serial = self.around.writer.printer(key).unwrap_or_default().printer_serial;
        self.applied(addition, &serial, version);
        (self.around.on_added)(key);
    }

    fn applied(&self, addition: &Addition, serial: &str, version: Value) {
        let serial_end = addition.place.is_prusa().then(|| serial_end(serial));
        let more = Told { serial_end, version, ..Told::default() };
        self.report_with(&addition.id, &addition.printer, Checked::Applied.word(), None, more);
    }

    fn report(&self, id: &str, printer: &str, result: &str, existing: Option<&str>) {
        self.report_with(id, printer, result, existing, Told::default());
    }

    fn report_with(&self, id: &str, printer: &str, result: &str, existing: Option<&str>, more: Told) {
        let mut report =
            json!({"id": id, "printer": printer, "results": {"add": result}, "existing": existing});
        if let Some(end) = more.serial_end {
            report["serial_end"] = end.into();
        }
        if more.version.is_object() {
            report["version"] = more.version;
        }
        if !more.detail.is_empty() {
            report["detail"] = more.detail.into();
        }
        {
            let mut state = self.state();
            state.finished.push_back(report.clone());
            if state.finished.len() > FINISHED_KEPT {
                state.finished.pop_front();
            }
            // Named as reported and as being checked at once, it would be handed out for nothing.
            state.checking.take_if(|addition| addition.id == id);
            state.name(&report);
        }
        let text = format!("the addition {id} of printer {printer}: {result}");
        let given = json!({"printer": printer, "addition": id, "result": result, "existing": existing});
        self.note("addition_checked", &text, given);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::fakes::{self, FakeClock, FakeRunner, FakeTell};
    use crate::settings::{Pairing, Settings};

    const P1: &str = "p2179899153f1b1a3";
    const P2: &str = "p8e04c6a1d93b257f";
    const P3: &str = "p4d7a2c90e1f3b685";
    const C1: &str = "c1e6b04a97d2f3c58";
    const C2: &str = "c5a0e93d17b4f628c";
    const SERIAL: &str = "STANDIN00002";
    const CODE: &str = "12345678";
    /// A made-up username and password.
    const LOGIN: (&str, &str) = ("maker", "made up words");

    /// The printers on the network: what the check finds, and what happens during it.
    struct Printers {
        finds: Checked,
        during: Mutex<Option<Box<dyn Fn() + Send>>>,
        checked: Mutex<Vec<Place>>,
    }

    impl CheckPrinter for Printers {
        fn check(&self, place: &Place) -> Checked {
            self.checked.lock().unwrap().push(place.clone());
            if let Some(during) = &*self.during.lock().unwrap() {
                during();
            }
            self.finds
        }

        /// An MK4S, which only will do when the addition names a model.
        fn check_prusa(&self, place: &Place, any_model: bool) -> PrusaCheck {
            let found = self.check(place);
            let applied = found == Checked::Applied;
            PrusaCheck {
                serial: if applied { "czpx4720x004xc34242".into() } else { String::new() },
                version: if any_model { json!({"printer": "1.4.1"}) } else { Value::Null },
                detail: if applied { String::new() } else { "why".into() },
                ..PrusaCheck::of(found)
            }
        }
    }

    struct Kit {
        additions: Arc<Additions>,
        writer: Arc<SettingsWriter>,
        printers: Arc<Printers>,
        runner: Arc<FakeRunner>,
        tell: Arc<FakeTell>,
        added: Arc<Mutex<Vec<Key>>>,
    }

    struct Made {
        held: Vec<Printer>,
        finds: Checked,
        at_once: bool,
        hosted: bool,
    }

    impl Default for Made {
        fn default() -> Self {
            Self { held: vec![], finds: Checked::Applied, at_once: true, hosted: false }
        }
    }

    impl Made {
        fn kit(self) -> Kit {
            let pairing = Some(Pairing { group: "group".into(), paired_at: "then".into() });
            let settings =
                Settings { token: "token-1".into(), pairing, printers: self.held, ..Settings::default() };
            let writer = Arc::new(SettingsWriter::saving_by(settings, |_| Ok(())));
            let printers =
                Arc::new(Printers { finds: self.finds, during: Mutex::default(), checked: Mutex::default() });
            let runner = if self.at_once { FakeRunner::at_once() } else { FakeRunner::held() };
            let tell = FakeTell::new(&FakeClock::new());
            let added = Arc::new(Mutex::new(vec![]));
            let on_added = added.clone();
            let additions = Arc::new(Additions::new(Around {
                writer: writer.clone(),
                check: printers.clone(),
                runner: runner.clone(),
                tell: tell.clone(),
                on_added: Box::new(move |key| on_added.lock().unwrap().push(key)),
                ports_allowed: !self.hosted,
            }));
            Kit { additions, writer, printers, runner, tell, added }
        }
    }

    impl Kit {
        fn results(&self) -> Vec<Value> {
            self.additions.reports(true)
        }

        fn checks(&self) -> usize {
            self.printers.checked.lock().unwrap().len()
        }

        fn during(&self, act: impl Fn() + Send + 'static) {
            *self.printers.during.lock().unwrap() = Some(Box::new(act));
        }

        /// Hand an addition out and do its check.
        fn does(&self, change: &Value) {
            self.additions.given(change);
            self.additions.work();
        }
    }

    fn addition(id: &str, printer: &str, serial: &str) -> Value {
        let values = json!({"serial": serial, "address": "192.0.2.52", "access_code": CODE});
        json!({"id": id, "printer": printer, "add": true, "values": values})
    }

    fn first() -> Value {
        addition(C1, P2, SERIAL)
    }

    fn with(key: &str, value: &str) -> Value {
        let mut change = first();
        change["values"][key] = value.into();
        change
    }

    fn result(printer: &str, word: &str) -> Value {
        json!({"id": C1, "printer": printer, "results": {"add": word}, "existing": null})
    }

    fn held(id: &str, serial: &str, unknown: bool) -> Printer {
        let (printer, printer_serial) = (id.to_owned(), serial.to_owned());
        Printer { printer, printer_serial, unknown, pairing: "then".into(), ..Printer::default() }
    }

    #[test]
    fn an_addition_is_checked_written_and_reported() {
        let kit = Made::default().kit();
        let news = kit.additions.news();
        kit.additions.given(&first());
        assert_eq!(kit.tell.told()[0], fakes::Told::Secret(CODE.into()));
        assert_eq!(kit.additions.checking(true), [P2]);
        assert_ne!(kit.additions.news(), news);
        kit.additions.work();
        let (key, entry) = kit.writer.with_id(P2).unwrap();
        let place = Place {
            host: "192.0.2.52".into(),
            ports: Ports::default(),
            serial: SERIAL.into(),
            access_code: CODE.into(),
            username: None,
        };
        assert!(entry.place() == place && *kit.printers.checked.lock().unwrap() == [place]);
        assert_eq!((entry.pairing.as_str(), entry.printer_found_by.as_str()), ("then", "typed"));
        assert_eq!(*kit.added.lock().unwrap(), [key]);
        assert!(kit.additions.checking(true).is_empty());
        let sent = kit.results();
        assert_eq!(sent, [result(P2, "applied")]);
        kit.additions.synced(&sent);
        assert!(kit.results().is_empty());
        let notes = format!("{:?}", &kit.tell.told()[1..]);
        assert!(!notes.contains(CODE) && !notes.contains(SERIAL));
        // Handed out again after that, its result is named again with no second check.
        kit.does(&first());
        assert_eq!((kit.results(), kit.checks()), (sent, 1));
    }

    fn a_prusa(address: &str) -> Value {
        let values = json!({"address": address, "username": LOGIN.0, "password": LOGIN.1});
        json!({"id": C1, "printer": P2, "add": true, "kind": "prusa", "values": values})
    }

    #[test]
    fn a_prusa_is_added_by_what_its_prusalink_tells() {
        let kit = Made::default().kit();
        kit.does(&a_prusa("prusalink.local:8080"));
        assert_eq!(kit.tell.told()[0], fakes::Told::Secret(LOGIN.1.into()));
        let mut applied = result(P2, "applied");
        applied["serial_end"] = "4242".into();
        assert_eq!(kit.results(), [applied.clone()]);
        let (_, held) = kit.writer.with_id(P2).unwrap();
        assert_eq!(
            (held.prusa_address().as_str(), held.username.as_deref()),
            ("prusalink.local:8080", Some(LOGIN.0))
        );
        assert_eq!(
            (held.access_code.as_str(), held.printer_model.as_str()),
            (LOGIN.1, settings::PRUSA_MODEL)
        );
        assert_eq!((held.pairing.as_str(), held.printer_serial.as_str()), ("then", "czpx4720x004xc34242"));
        // A PenguinSlicer that does not know of Prusas hears of none.
        assert!(kit.additions.reports(false).is_empty());
        let notes = format!("{:?}", &kit.tell.told()[1..]);
        assert!(!notes.contains(LOGIN.1) && !notes.contains("czpx4720"), "{notes}");

        // Handed out again to a run that holds it: there is nothing to check.
        let kit = Made { held: vec![held], ..Made::default() }.kit();
        kit.does(&a_prusa("prusalink.local:8080"));
        assert_eq!((kit.results(), kit.checks()), (vec![applied], 0));

        // The same Prusa under another id.
        let kit = Made {
            held: vec![Printer { username: Some(LOGIN.0.into()), ..held_as_prusa() }],
            ..Made::default()
        }
        .kit();
        kit.does(&a_prusa("192.0.2.60"));
        let mut twin = result(P2, "already_added");
        twin["existing"] = P1.into();
        assert_eq!(kit.results(), [twin]);

        let kit = Made { at_once: false, ..Made::default() }.kit();
        kit.additions.given(&a_prusa("192.0.2.60"));
        assert_eq!((kit.additions.checking(false).len(), kit.additions.checking(true).len()), (0, 1));
    }

    #[test]
    fn a_prusa_is_added_as_the_model_a_person_chose() {
        let mut chosen = a_prusa("192.0.2.60");
        chosen["model"] = "CORE One L".into();
        let kit = Made::default().kit();
        kit.does(&chosen);
        assert_eq!(kit.writer.with_id(P2).unwrap().1.printer_model, "CORE One L");
        assert_eq!(kit.results()[0]["version"], json!({"printer": "1.4.1"}));
        for wrong in [json!(""), json!(4), json!("a\nb")] {
            chosen["model"] = wrong;
            let kit = Made::default().kit();
            kit.does(&chosen);
            assert_eq!(kit.checks(), 0);
        }
    }

    fn held_as_prusa() -> Printer {
        held(P1, "CZPX4720X004XC34242", false)
    }

    #[test]
    fn a_prusa_that_fails_the_check_is_reported_with_no_serial_number() {
        use Checked::*;
        for finds in [Rejected, AddressSilent, NotPrusalink, OtherModel, PrinterNotTold, PrusalinkTooOld] {
            let kit = Made { finds, ..Made::default() }.kit();
            kit.does(&a_prusa("192.0.2.60"));
            let mut told = result(P2, finds.word());
            told["detail"] = "why".into();
            assert_eq!(kit.results(), [told]);
            assert!(kit.writer.printers().is_empty() && kit.added.lock().unwrap().is_empty());
        }
        let kit = Made::default().kit();
        kit.during(|| panic!("the check broke"));
        kit.does(&a_prusa("192.0.2.60"));
        assert_eq!(kit.results(), [result(P2, "address_silent")]);
    }

    #[test]
    fn a_prusas_values_have_a_form_too() {
        for right in ["192.168.1.60", "prusalink.local", "192.168.1.60:8080"] {
            assert!(read_prusa_address(right).is_some(), "{right}");
        }
        for wrong in ["", "http://prusalink.local", "a/b", "a:0", "a:99999", "a:", "a b", "a:80:90"] {
            assert_eq!(read_prusa_address(wrong), None, "{wrong}");
        }
        assert!(is_username("mak") && is_password("p") && is_password("two words: \"é\""));
        for wrong in ["ma", "a:bc", "a\"bc", "a\nbc"] {
            assert!(!is_username(wrong), "{wrong}");
        }
        assert!(!is_password("") && !is_password("a\nb"));
        // A kind of a later PenguinSlicer.
        let mut later = first();
        later["kind"] = "voron".into();
        let kit = Made::default().kit();
        kit.does(&later);
        assert_eq!((kit.checks(), kit.writer.printers().len()), (0, 0));
    }

    #[test]
    fn a_printer_that_fails_the_check_is_reported_and_not_written() {
        for finds in Checked::ALL.into_iter().filter(|found| *found != Checked::Applied) {
            let kit = Made { finds, ..Made::default() }.kit();
            kit.does(&first());
            assert_eq!(kit.results(), [result(P2, finds.word())]);
            assert!(kit.writer.printers().is_empty() && kit.added.lock().unwrap().is_empty());
        }
        let kit = Made::default().kit();
        kit.during(|| panic!("the check broke"));
        kit.does(&first());
        assert_eq!(kit.results(), [result(P2, "not_accepting")]);
        // The next one is checked all the same.
        kit.does(&addition(C2, P3, "STANDIN00003"));
        assert_eq!(kit.results().len(), 2);
    }

    #[test]
    fn one_check_at_a_time_in_order_and_each_once() {
        let kit = Made { at_once: false, ..Made::default() }.kit();
        kit.does(&first());
        kit.does(&first());
        kit.does(&addition(C2, P3, "STANDIN00003"));
        assert_eq!(kit.additions.checking(true), [P2, P3]);
        assert!(kit.runner.release() && !kit.runner.release());
        kit.additions.work();
        assert!(kit.runner.release());
        kit.additions.work();
        assert!(!kit.runner.release());
        let printers: Vec<_> = kit.results().iter().map(|report| report["printer"].clone()).collect();
        assert_eq!((printers, kit.checks()), (vec![P2.into(), P3.into()], 2));
    }

    #[test]
    fn a_serial_number_held_already() {
        // By this printer: there is nothing to do.
        let kit = Made { held: vec![held(P2, "standin00002", false)], ..Made::default() }.kit();
        kit.does(&first());
        assert_eq!((kit.results(), kit.checks()), (vec![result(P2, "applied")], 0));
        // By another.
        let kit = Made { held: vec![held(P1, SERIAL, false)], ..Made::default() }.kit();
        kit.does(&first());
        let mut twin = result(P2, "already_added");
        twin["existing"] = P1.into();
        assert_eq!((kit.results(), kit.checks()), (vec![twin], 0));
        // By one PenguinSlicer does not know, which gives way.
        let kit = Made { held: vec![held(P1, SERIAL, true)], ..Made::default() }.kit();
        kit.does(&first());
        assert_eq!(kit.checks(), 1);
        assert!(kit.writer.with_id(P1).is_none() && kit.writer.with_id(P2).is_some());
    }

    #[test]
    fn a_dropped_addition_writes_nothing_and_reports_nothing() {
        type Drop = fn(&Additions, &SettingsWriter);
        let forget: Drop = |additions, writer| {
            additions.forget(P2);
            let _ = writer.forget(P2);
        };
        let token: Drop = |_, writer| {
            let _ = writer.set_token("token-2");
        };
        let all: Drop = |additions, _| additions.drop_all();
        for how in [forget, token, all] {
            let kit = Made::default().kit();
            let (additions, writer) = (kit.additions.clone(), kit.writer.clone());
            kit.during(move || how(&additions, &writer));
            kit.does(&first());
            assert!(kit.writer.printers().is_empty() && kit.results().is_empty());
            assert!(kit.additions.checking(true).is_empty());
            assert_eq!(kit.tell.noted("addition_abandoned").len(), 1);
        }
        // One waiting behind another goes without its check.
        let kit = Made { at_once: false, ..Made::default() }.kit();
        kit.does(&first());
        kit.does(&addition(C2, P3, "STANDIN00003"));
        kit.additions.forget(P3);
        assert_eq!(kit.additions.checking(true), [P2]);
        kit.runner.release();
        kit.additions.work();
        assert!(!kit.runner.release() && kit.results().len() == 1);
    }

    #[test]
    fn an_addition_of_another_shape_is_not_taken_and_said_once() {
        let kit = Made::default().kit();
        let bad = [
            addition("x", P2, SERIAL),
            addition(C1, "y", SERIAL),
            addition(C1, P2, "short"),
            addition(C1, P2, &"0".repeat(33)),
            addition(C1, P2, "STANDIN0000!"),
            with("address", ""),
            with("address", "a b"),
            with("access_code", "abc"),
            with("access_code", "with space"),
            with("address", "127.0.0.1:1,2,3"),
            with("address", "127.0.0.1:a,b"),
            with("address", "127.0.0.1:0,990"),
            with("address", "127.0.0.1:8883,70000"),
            with("address", "127.0.0.1:-1,2"),
            json!({"id": C1, "printer": P2, "add": true}),
        ];
        bad.iter().for_each(|change| kit.does(change));
        assert!(kit.additions.checking(true).is_empty() && kit.checks() == 0);
        assert!(!kit.tell.told().contains(&fakes::Told::Secret(CODE.into())));
        // Once for each shape.
        assert_eq!(kit.tell.noted("addition_unread").len(), 2);
    }

    #[test]
    fn the_simulated_printers_ports_come_only_from_a_front_server_not_hosted() {
        for (hosted, ports) in [(false, (18_883, 1990)), (true, (0, 0))] {
            let kit = Made { hosted, ..Made::default() }.kit();
            kit.does(&with("address", "127.0.0.1:18883,1990"));
            let (_, entry) = kit.writer.with_id(P2).unwrap();
            assert_eq!(entry.printer_ip, "127.0.0.1");
            assert_eq!((entry.printer_mqtt_port, entry.printer_ftps_port), ports);
        }
        let kit = Made::default().kit();
        kit.does(&with("address", "fd00::52"));
        assert_eq!(kit.writer.with_id(P2).unwrap().1.printer_ip, "fd00::52");
    }

    #[test]
    fn a_connector_with_all_its_printers_writes_no_other() {
        let all = (0..10).map(|n| held(&format!("p{n:016x}"), &format!("STANDIN1{n:04}"), false)).collect();
        let kit = Made { held: all, ..Made::default() }.kit();
        kit.does(&first());
        assert!(kit.writer.with_id(P2).is_none() && kit.results().is_empty());
        assert_eq!(kit.tell.noted("addition_not_written").len(), 1);
    }
}
