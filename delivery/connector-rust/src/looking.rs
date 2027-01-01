//! What is done while a printer does not answer, from `looking.py`: the probe, the search, following the
//! printer to another address, hearing it announce itself, trying a changed address or access code, and
//! the file of the last connection.
//!
//! `Looking::tick` is called at each pass of the main loop, decides what is due, and gives at most one
//! piece of work at a time to its runner, so that the main loop goes on. `Hearing` is what the printer's
//! connection tells, and only records it.
//!
//! **Following.** A device at another address whose certificate names the printer's serial number is
//! the printer: its address is written to the settings, and the connection is made again there. An
//! announcement is not signed, so its address is followed, and its name taken, only after the same check.

use std::collections::VecDeque;
use std::io;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError, Weak};

use serde_json::{Value, json};

use crate::additions::read_prusa_address;
use crate::connection_change::{Changes, Outcome, Part, Report, Try};
use crate::connections::Failure;
use crate::connections::announcements::{self, Announced};
use crate::connections::certificate::{Certificate, reduced_issuer};
use crate::dates::time_of_day;
use crate::faults::told;
use crate::last_connection::{self, By, LastConnection};
use crate::observe::{self, Asked, Network, Probe, Search, digest, travelling};
use crate::outage::{Case, Outage};
use crate::ports::{Clock, Fault, Fields, Place, PortName, PrinterEvent, Runner, SecureForm, Tell};
use crate::printer_link::{Hears, PrinterLink};
use crate::printer_values::ANNOUNCED_PORT;
use crate::python_json;
use crate::settings::Printer;
use crate::settings_writer::{Changed, Key, SettingsWriter};
use crate::system::{OnFault, last_place};
use crate::telemetry::fields;
use crate::timing::Timing;
use crate::watches::PrinterWatch;

/// How the connector came to a printer's address.
const TYPED: &str = "typed";
const DISCOVERED: &str = "discovered";
const ENTERED: &str = "entered";
const SEARCHED: &str = "searched";

/// The most announcements held until they are looked at.
const MOST_ANNOUNCED: usize = 8;

fn held<T>(lock: &Mutex<T>) -> MutexGuard<'_, T> {
    lock.lock().unwrap_or_else(PoisonError::into_inner)
}

/// `name value, …` as the Python connector's log has it.
fn listed(own: &Fields) -> String {
    let one = |(name, value): (&String, &Value)| format!("{name} {}", python_json::words(value));
    own.iter().map(one).collect::<Vec<_>>().join(", ")
}

// -- what the connection tells ----------------------------------------------------------------------

/// One printer's outage as its connection tells it, and the notes of its certificate and of how it is
/// secured. One of those a `PrinterLink` tells.
pub struct Hearing {
    tell: Arc<dyn Tell>,
    serial: String,
    outage: Outage,
    /// Counts the connections made.
    connections: AtomicU64,
    heard: AtomicBool,
    secured: Mutex<Vec<(PortName, SecureForm)>>,
}

impl Hearing {
    /// `tell` is the printer's own (`PrinterTell`), and `last` its file of the last connection.
    pub fn new(
        tell: Arc<dyn Tell>,
        clock: Arc<dyn Clock>,
        timing: &Timing,
        serial: &str,
        last: Option<LastConnection>,
    ) -> Arc<Self> {
        Arc::new(Self {
            tell,
            serial: serial.to_owned(),
            outage: Outage::new(clock, timing.clone(), last),
            connections: AtomicU64::new(0),
            heard: AtomicBool::new(false),
            secured: Mutex::default(),
        })
    }

    /// The issuer's name may be the serial number, of which only the end is told.
    fn certificate(&self, port: PortName, common_name: &str, issuer: &str, key_digest: &str) {
        let (issuer, reduced) = reduced_issuer(issuer, &[&self.serial, common_name]);
        let said = match (issuer.as_str(), reduced) {
            (_, true) => format!("{issuer} (reduced: it held the serial number)"),
            ("", _) => "none".into(),
            _ => issuer.clone(),
        };
        let letters: Vec<char> = common_name.chars().collect();
        let end: String = letters[letters.len().saturating_sub(4)..].iter().collect();
        let port = port.word();
        let text =
            format!("printer_certificate: port {port}, serial ending {end}, issuer {said}, key {key_digest}");
        let issuer = Some(issuer).filter(|issuer| !issuer.is_empty());
        let of = json!({"port": port, "serial_end": end, "issuer": issuer, "key_digest": key_digest});
        self.tell.note("printer_certificate", &text, fields(of));
    }

    /// Once for each port, and again when it changed.
    fn secured(&self, port: PortName, form: &SecureForm) {
        {
            let mut said = held(&self.secured);
            if said.iter().any(|(own, before)| *own == port && before == form) {
                return;
            }
            said.retain(|(own, _)| *own != port);
            said.push((port, form.clone()));
        }
        let of = fields(json!({
            "port": port.word(), "tls_version": form.tls_version, "cipher": form.cipher,
            "certificate_version": form.certificate_version, "key_type": form.key_type,
        }));
        self.tell.note("printer_tls", &format!("printer_tls: {}", listed(&of)), of);
    }
}

impl Hears for Hearing {
    fn event(&self, event: &PrinterEvent, _: Option<u64>) {
        match event {
            PrinterEvent::Attempting => self.outage.attempting(),
            PrinterEvent::Failed { reason, .. } => self.outage.failed(*reason),
            PrinterEvent::Connected { .. } => {
                self.outage.connected();
                self.connections.fetch_add(1, Ordering::SeqCst);
            }
            PrinterEvent::Lost { .. } => self.outage.lost(),
            PrinterEvent::OtherSerial { serial_end, .. } => self.outage.other_serial(serial_end),
            PrinterEvent::Certificate { port, common_name, issuer, key_digest } => {
                self.certificate(*port, common_name, issuer, key_digest);
            }
            PrinterEvent::SecureForm { port, form } => self.secured(*port, form),
            PrinterEvent::Message(_) => {}
        }
    }

    fn status(&self) {
        self.outage.heard();
        self.heard.store(true, Ordering::SeqCst);
    }

    fn without_printer(&self) {
        self.outage.without_printer();
        self.heard.store(true, Ordering::SeqCst);
    }
}

// -- one search for every printer -------------------------------------------------------------------

/// Every printer's `Looking`, so that one pass of the network looks for all that do not answer.
#[derive(Default)]
pub struct Searcher(Mutex<Vec<Weak<Looking>>>);

impl Searcher {
    /// The others in a case that calls for a search, whether or not theirs is due.
    fn others(&self, asking: &Looking) -> Vec<Arc<Looking>> {
        let mut all = held(&self.0);
        all.retain(|one| one.strong_count() > 0);
        let others = all.iter().filter_map(Weak::upgrade).filter(|one| !std::ptr::eq(&**one, asking));
        others.filter(|one| one.outage().is_searched_for()).collect()
    }

    fn remove(&self, own: &Looking) {
        held(&self.0).retain(|one| !std::ptr::eq(one.as_ptr(), own));
    }
}

// -- the listener -----------------------------------------------------------------------------------

/// Gives the next announcement, or None after a short wait without one.
pub type NextAnnounced = Box<dyn FnMut() -> io::Result<Option<Announced>> + Send>;
/// Begins to listen. An error when the port cannot be had: then nothing is heard in this outage.
pub type Listen = Box<dyn Fn() -> io::Result<NextAnnounced> + Send + Sync>;

/// The announcements on this computer's network.
pub fn announcements() -> Listen {
    Box::new(|| {
        let listener = announcements::Listener::new(ANNOUNCED_PORT)?;
        Ok(Box::new(move || listener.hear()))
    })
}

// -- the looking ------------------------------------------------------------------------------------

/// What one printer's `Looking` stands on.
pub struct Around {
    /// One of those `link` tells.
    pub hearing: Arc<Hearing>,
    pub link: Arc<PrinterLink>,
    pub watch: Arc<PrinterWatch>,
    pub network: Arc<dyn Network>,
    /// The printer's own (`PrinterTell`).
    pub tell: Arc<dyn Tell>,
    pub clock: Arc<dyn Clock>,
    /// One that gives each piece of work a thread of its own (`each_its_own`).
    pub runner: Arc<dyn Runner>,
    pub settings: Arc<SettingsWriter>,
    /// Which printer of the settings.
    pub key: Key,
    pub timing: Timing,
    /// The settings folder, with the file of the last connection.
    pub home: PathBuf,
    /// None listens to nothing.
    pub listen: Option<Listen>,
    /// The one of all printers.
    pub searcher: Arc<Searcher>,
}

pub struct Looking {
    around: Around,
    changes: Changes,
    state: Mutex<State>,
}

struct State {
    version: u64,
    /// A piece of work is being done.
    busy: bool,
    printer_answered: bool,
    announced: VecDeque<Announced>,
    /// Set to end the listener of this outage. Some also when the port could not be had.
    listening: Option<Arc<AtomicBool>>,
    found_by: String,
    found_at: Option<f64>,
    last: Option<LastConnection>,
    /// Of which connection the file has the network's facts, and when it was written.
    facts_of: Option<u64>,
    written_at: Option<f64>,
}

/// What a sync says of a printer beside its picture.
pub struct Keys {
    pub found_by: String,
    pub found_age_s: Option<u64>,
    pub outage: Option<Value>,
    pub followed: Option<Value>,
    /// For the sync's `connection_changes` (`Report::entry`), and then for `Looking::synced`.
    pub change: Option<Report>,
}

type Work = Box<dyn FnOnce(&Looking) + Send>;

/// Lets the next piece of work begin, also when this one failed or never began.
struct Busy(Arc<Looking>);

impl Drop for Busy {
    fn drop(&mut self) {
        self.0.state().busy = false;
    }
}

impl Looking {
    pub fn new(around: Around) -> Arc<Self> {
        let printer = around.settings.printer(around.key).unwrap_or_default();
        let printer_is_prusa = printer.is_prusa();
        let known = [ENTERED, SEARCHED].contains(&printer.printer_found_by.as_str());
        let found_at = (known && printer.printer_found_at != 0.0)
            .then(|| around.clock.now() - (around.clock.wall() - printer.printer_found_at).max(0.0));
        let found_by =
            if printer.printer_found_by.is_empty() { TYPED.into() } else { printer.printer_found_by };
        let state = State {
            version: 0,
            busy: false,
            printer_answered: false,
            announced: VecDeque::new(),
            listening: None,
            found_by,
            found_at,
            last: last_connection::load(&last_connection::path_in(&around.home, &printer.printer)),
            facts_of: None,
            written_at: None,
        };
        let changes = Changes::new(around.clock.clone(), around.tell.clone());
        let looking = Arc::new(Self { around, changes, state: Mutex::new(state) });
        // A Prusa has no certificate a search could know it by.
        if !printer_is_prusa {
            held(&looking.around.searcher.0).push(Arc::downgrade(&looking));
        }
        looking
    }

    fn state(&self) -> MutexGuard<'_, State> {
        held(&self.state)
    }

    fn outage(&self) -> &Outage {
        &self.around.hearing.outage
    }

    /// The printer in the settings. None once it was forgotten, and then nothing more is done for it.
    fn printer(&self) -> Option<Printer> {
        self.around.settings.printer(self.around.key)
    }

    fn note(&self, kind: &str, text: &str, of: Value) {
        self.around.tell.note(kind, text, fields(of));
    }

    // -- for the main loop ------------------------------------------------------------------------

    /// Give the next piece of work that is due to the runner, unless one is in hand.
    pub fn tick(self: &Arc<Self>) {
        self.outage().tick();
        self.listen_while_out();
        if self.state().busy {
            return;
        }
        let Some(work) = self.next_work() else { return };
        self.state().busy = true;
        let busy = Busy(self.clone());
        self.around.runner.run(Box::new(move || work(&busy.0)));
    }

    /// One change of a sync's answer for this printer.
    pub fn given(&self, change: &Value) {
        let names =
            self.printer().map(|own| if own.printer.is_empty() { own.printer_serial } else { own.printer });
        self.changes.given(change, &names.unwrap_or_default());
    }

    /// A sync that named `sent` was answered.
    pub fn synced(&self, sent: &Report) {
        self.changes.synced(sent);
    }

    /// Moves when there is something PenguinSlicer should hear of at once.
    pub fn news(&self) -> [u64; 3] {
        [self.outage().version(), self.changes.version(), self.state().version]
    }

    /// No look at the network is under way, and no connection change in hand.
    pub fn is_idle(&self) -> bool {
        !self.state().busy && !self.changes.in_hand()
    }

    /// None of it holds the printer's address or its serial number.
    pub fn keys(&self, unreachable: bool) -> Keys {
        let now = self.around.clock.now();
        let (found_by, found_at) = {
            let state = self.state();
            (state.found_by.clone(), state.found_at)
        };
        let tells_age = [ENTERED, SEARCHED].contains(&found_by.as_str());
        Keys {
            found_age_s: found_at.filter(|_| tells_age).map(|at| (now - at).max(0.0) as u64),
            found_by,
            outage: unreachable.then(|| self.outage().report()),
            followed: self.outage().followed_report(),
            change: self.changes.report(),
        }
    }

    /// The printer is held no more, or the connector stops: it is not searched for, and the listener ends.
    pub fn stop(&self) {
        self.around.searcher.remove(self);
        self.end_listening();
    }

    fn next_work(&self) -> Option<Work> {
        if self.outage().take_answered() {
            self.state().printer_answered = true;
        }
        let answered = self.state().printer_answered;
        let is_prusa = self.around.link.place().is_prusa();
        if is_prusa {
            if let Some(tried) = self.changes.next_together(answered) {
                self.state().printer_answered = false;
                return Some(Box::new(move |own| own.try_prusa(&tried)));
            }
        } else if let Some(tried) = self.changes.next(answered) {
            self.state().printer_answered = false;
            return Some(Box::new(move |own| own.try_value(&tried)));
        }
        if self.around.hearing.heard.load(Ordering::SeqCst) && self.file_due() {
            self.around.hearing.heard.store(false, Ordering::SeqCst);
            return Some(Box::new(Self::write_file));
        }
        if let Some(seen) = self.state().announced.pop_front() {
            return Some(Box::new(move |own| own.check_announced(&seen)));
        }
        if self.outage().probe_due() {
            return Some(Box::new(Self::probe));
        }
        if !is_prusa && self.outage().search_due() && !self.outage().passes_by() {
            return Some(Box::new(|own| drop(own.search())));
        }
        None
    }

    // -- the listener -----------------------------------------------------------------------------

    fn listen_while_out(self: &Arc<Self>) {
        let Some(listen) = &self.around.listen else { return };
        if !self.outage().is_on() {
            return self.end_listening();
        }
        let ended = Arc::new(AtomicBool::new(false));
        {
            let mut state = self.state();
            if state.listening.is_some() {
                return;
            }
            state.listening = Some(ended.clone());
        }
        // A slicer on the same computer, or a firewall, may have the port: then without a word.
        let Ok(mut next) = listen() else { return };
        let me = Arc::downgrade(self);
        let (name, tell) = ("announcements", self.around.tell.clone());
        let on_fault: OnFault = Arc::new(move |name: &str, said: &str| {
            let fault = Fault { kind: "Panic".into(), message: said.to_owned(), place: last_place() };
            tell.error("other", &fault, None, Some(&format!("a fault in the work of {name}")));
        });
        let hear = move || {
            while !ended.load(Ordering::SeqCst) {
                let Ok(seen) = next() else { return };
                let Some(own) = me.upgrade() else { return };
                if let Some(seen) = seen
                    && !ended.load(Ordering::SeqCst)
                {
                    own.announced(seen);
                }
            }
        };
        // Without a thread nothing is heard, as without the port. After a panic nothing more is until
        // the next outage: the search goes on without it.
        let _ = std::thread::Builder::new().name(name.into()).spawn(move || {
            let _ = told(name, &on_fault, hear);
        });
    }

    /// An announcement heard, any printer's. It is looked at in a later piece of work.
    pub fn announced(&self, seen: Announced) {
        let mut state = self.state();
        state.announced.push_back(seen);
        if state.announced.len() > MOST_ANNOUNCED {
            state.announced.pop_front();
        }
    }

    /// Its thread ends after the short wait in hand.
    fn end_listening(&self) {
        if let Some(ended) = self.state().listening.take() {
            ended.store(true, Ordering::SeqCst);
        }
    }

    // -- the file of the last connection ----------------------------------------------------------

    fn file_due(&self) -> bool {
        let state = self.state();
        let connection = self.around.hearing.connections.load(Ordering::SeqCst);
        let since = |at: f64| self.around.clock.now() - at;
        state.facts_of != Some(connection)
            || state.written_at.is_none_or(|at| since(at) >= self.around.timing.last_connection_seconds)
    }

    /// The network's facts are read once for each connection. After that only the time changes.
    fn write_file(&self) {
        let Some(printer) = self.printer() else { return };
        let connection = self.around.hearing.connections.load(Ordering::SeqCst);
        let at = self.around.clock.wall();
        let (last, facts_of) = {
            let state = self.state();
            (state.last.clone(), state.facts_of)
        };
        let file = match &last {
            Some(last) if facts_of == Some(connection) => last.refreshed(at),
            _ => {
                let host = self.around.link.place().host;
                let facts = observe::facts(&*self.around.network, &host, observe::Printer::HasAnswered);
                let before = last.filter(|last| last.printer_address.as_ref() == Some(&host));
                let printer_mac = match &facts.printer {
                    // Not read now, but known of the same address.
                    observe::Neighbour::NotRead => before.and_then(|last| last.printer_mac),
                    read => read.mac().map(str::to_owned),
                };
                LastConnection {
                    at,
                    by: By::Run,
                    address: facts.address,
                    prefix: facts.prefix.map(i64::from),
                    router_mac: facts.router.mac().map(str::to_owned),
                    printer_mac,
                    printer_address: Some(host),
                }
            }
        };
        // A folder that cannot be written costs only this file, and what it says is known here.
        let _ = file.save(&last_connection::path_in(&self.around.home, &printer.printer));
        let mut state = self.state();
        state.last = Some(file);
        (state.facts_of, state.written_at) = (Some(connection), Some(self.around.clock.now()));
    }

    // -- the probe and the search -----------------------------------------------------------------

    fn probe(&self) {
        let last_try = self.outage().last_try();
        let (place, then) = (self.around.link.place(), self.state().last.clone());
        let asked = Asked {
            place: &place,
            then: then.as_ref(),
            reason: last_try.reason,
            took_s: last_try.took_s,
            port_limit_s: self.around.timing.port_seconds,
        };
        let seen = observe::probe(&*self.around.network, &*self.around.clock, &asked);
        self.outage().take_probe(seen.clone(), last_try.wish);
        let search = if !place.is_prusa() && self.outage().search_due() { self.search() } else { None };
        self.note_probe(&seen, search.as_ref());
    }

    /// One pass for this printer and every other that does not answer. None when there is nowhere to
    /// look, and then nothing is told of it.
    fn search(&self) -> Option<Search> {
        let around = &self.around;
        let (own, prefix) = self.outage().network();
        let addresses = observe::to_search(&*around.network, own.as_deref(), prefix);
        if addresses.is_empty() {
            self.outage().take_search(None, false);
            return None;
        }
        let place = around.link.place();
        let others = around.searcher.others(self);
        let mut serials = vec![place.serial.clone()];
        serials.extend(others.iter().map(|one| one.around.link.place().serial));
        let mut found = observe::search(
            &*around.network,
            &*around.clock,
            &addresses,
            &serials,
            place.ports.status(),
            around.timing.search_port_seconds,
        )
        .into_iter();
        let own = found.next()?;
        for (other, found) in others.iter().zip(found) {
            other.take_search(found, true);
        }
        self.take_search(own.clone(), false);
        Some(own)
    }

    fn take_search(&self, search: Search, by_another: bool) {
        self.outage().take_search(Some(search.clone()), by_another);
        for (address, serial_end) in &search.others {
            let text = format!(
                "printer_follow_refused: {address}, found by the search, has a serial number ending \
                 {serial_end}"
            );
            self.refuse(&text, address, SEARCHED, Some(serial_end));
        }
        if let Some(found) = search.found
            && found != self.around.link.place().host
        {
            self.follow(&found, SEARCHED);
        }
    }

    fn refuse(&self, text: &str, address: &str, found_by: &str, serial_end: Option<&str>) {
        let address = travelling(address);
        let of = json!({"address": address, "found_by": found_by, "other_serial_end": serial_end});
        self.note("printer_follow_refused", text, of);
    }

    fn note_probe(&self, seen: &Probe, search: Option<&Search>) {
        let connector = self.around.settings.settings().connector_id;
        let last_try = self.outage().last_try();
        let (case, tries, other_serial_end) = self.outage().told();
        let digest = |mac: &Option<String>| digest(&connector, mac.as_deref());
        let address = |own: &Option<String>| own.as_deref().map(|own| travelling(own).to_owned());
        let mut of = fields(json!({
            "case": case.map(Case::word),
            "tries": tries,
            "last_reason": last_try.reason.map(|reason| reason.word()),
            "status_port": seen.status_port.word(),
            "status_port_ms": seen.status_port_ms,
            "file_port": seen.file_port.word(),
            "file_port_ms": seen.file_port_ms,
            "ping": seen.ping.word(),
            "ping_ms": seen.ping.ms(),
            "device": seen.device.word(),
            "device_digest_now": digest(&seen.device_mac_now),
            "device_digest_then": digest(&seen.device_mac_then),
            "address_now": address(&seen.address_now),
            "address_then": address(&seen.address_then),
            "same_network": seen.same_network,
            "same_router": seen.same_router,
            "router_digest_now": digest(&seen.router_mac_now),
            "router_digest_then": digest(&seen.router_mac_then),
            "other_serial_end": other_serial_end,
        }));
        if let Some(search) = search {
            of.insert("search_addresses".into(), search.addresses.into());
            of.insert("search_found".into(), search.found.is_some().into());
            of.insert("search_ms".into(), search.took_ms.into());
        }
        let known = of.iter().filter(|(_, value)| !value.is_null());
        let known = known.map(|(name, value)| (name.clone(), value.clone())).collect();
        self.around.tell.note("printer_probe", &format!("printer_probe: {}", listed(&known)), of);
    }

    // -- following --------------------------------------------------------------------------------

    fn check_announced(&self, seen: &Announced) {
        let place = self.around.link.place();
        let same = |serial: &str| serial.trim().to_uppercase();
        if same(&seen.serial) != same(&place.serial) || seen.host.is_empty() {
            return;
        }
        let own = self.around.link.identity();
        let new_name = !seen.name.is_empty() && own.name.as_ref() != Some(&seen.name);
        let new_model = !seen.model.is_empty() && own.model.as_deref().unwrap_or_default().is_empty();
        let follows = seen.host != place.host && self.outage().is_on();
        if !(new_name || new_model || follows) {
            return;
        }
        let found = self.certificate_at(&seen.host, self.around.timing.port_seconds);
        if found.as_ref().is_some_and(|found| found.names(&place.serial)) {
            if new_name {
                self.around.link.set_name(&seen.name);
            }
            if new_model {
                self.around.link.set_model(&seen.model);
            }
            if follows {
                self.follow(&seen.host, DISCOVERED);
            }
        } else if follows {
            let text = format!(
                "printer_follow_refused: the printer announced itself at {}, where the serial check failed",
                seen.host
            );
            let end = found.filter(|found| !found.common_name.is_empty()).map(|found| found.serial_end());
            self.refuse(&text, &seen.host, DISCOVERED, end.as_deref());
        }
    }

    fn certificate_at(&self, host: &str, limit_s: f64) -> Option<Certificate> {
        self.around.network.certificate(host, self.around.link.place().ports.status(), limit_s)
    }

    fn follow(&self, address: &str, found_by: &str) {
        let before = self.around.link.place().host;
        if !self.take_address(address, found_by) {
            return;
        }
        self.outage().followed();
        self.state().version += 1;
        let text = format!("printer_followed: from {before} to {address}, found by {found_by}");
        let (from, to) = (travelling(&before), travelling(address));
        self.note("printer_followed", &text, json!({"from": from, "to": to, "found_by": found_by}));
        self.around.tell.say(&format!(
            "The printer's IP address changed from {before} to {address} at {}. PenguinSlicer found the \
             printer by its serial number and reconnected.",
            time_of_day(self.around.clock.wall())
        ));
    }

    /// Write the address to the settings and connect there. False when the printer is held no more.
    fn take_address(&self, address: &str, found_by: &str) -> bool {
        let wall = self.around.clock.wall();
        let written = self.around.settings.update(self.around.key, |own| {
            own.printer_ip = address.to_owned();
            own.printer_found_by = found_by.to_owned();
            own.printer_found_at = wall;
        });
        if !self.is_saved(written) {
            return false;
        }
        {
            let mut state = self.state();
            state.found_by = found_by.to_owned();
            state.found_at = Some(self.around.clock.now());
        }
        self.around.watch.moved(address, found_by);
        self.around.link.move_to(address);
        true
    }

    /// Whether the printer is still held. A change that could not be written is in memory, and told.
    fn is_saved(&self, changed: Changed<bool>) -> bool {
        if let Err(error) = changed.saved {
            let fault = Fault { kind: "OSError".into(), message: error.to_string(), place: None };
            self.around.tell.error("saving_settings", &fault, None, None);
        }
        changed.result
    }

    // -- a changed address or access code -----------------------------------------------------------

    fn try_value(&self, tried: &Try) {
        let outcome = match tried.part {
            Part::Address => self.try_address(&tried.value),
            Part::AccessCode => self.try_access_code(&tried.value),
            // A Prusa's.
            Part::Username | Part::Password => Outcome::NotThisPrinter,
        };
        let pending = outcome == Outcome::Pending;
        self.changes.ended(tried, outcome);
        if pending {
            // Only an answer from now on is a reason to try it again.
            self.outage().take_answered();
        }
        self.state().version += 1;
    }

    fn try_address(&self, address: &str) -> Outcome {
        let found = self.certificate_at(address, self.around.timing.address_try_seconds);
        let place = self.around.link.place();
        match found {
            Some(found) if found.names(&place.serial) => {
                if address != place.host {
                    self.take_address(address, ENTERED);
                }
                Outcome::Applied
            }
            Some(found) if !found.common_name.is_empty() => Outcome::AddressOtherSerial(found.serial_end()),
            _ => Outcome::AddressSilent,
        }
    }

    /// A Prusa's values are tried together, since only together are they a login: at the address typed, or
    /// where the Prusa is.
    fn try_prusa(&self, tried: &[Try]) {
        let typed = |part: Part| tried.iter().find(|one| one.part == part).map(|one| one.value.clone());
        let mut place = self.around.link.place();
        let mut found = Ok(());
        if let Some(address) = typed(Part::Address) {
            match read_prusa_address(&address) {
                Some((host, ports)) => (place.host, place.ports) = (host, ports),
                None => found = Err(Failure::Name(String::new())),
            }
        }
        place.username = typed(Part::Username).or(place.username);
        place.access_code = typed(Part::Password).unwrap_or(place.access_code);
        let found = found.and_then(|()| self.around.network.log_in(&place));
        let at_another = typed(Part::Address).is_some();
        let outcome = |part: Part| match &found {
            Ok(()) => Outcome::Applied,
            Err(Failure::AccessCode(_)) => Outcome::Rejected,
            // Not tried where the Prusa is: they are, when it answers next.
            Err(_) if at_another && part != Part::Address => Outcome::Pending,
            Err(Failure::NotPrusaLink(_)) => Outcome::NotPrusalink,
            Err(_) if part != Part::Address => Outcome::Pending,
            Err(Failure::OtherPrusa(end)) => Outcome::AddressOtherSerial(end.clone()),
            Err(_) => Outcome::AddressSilent,
        };
        if found.is_ok() {
            self.take_place(&place);
        }
        let outcomes: Vec<_> = tried.iter().map(|one| outcome(one.part)).collect();
        let pending = outcomes.contains(&Outcome::Pending);
        tried.iter().zip(outcomes).for_each(|(one, outcome)| self.changes.ended(one, outcome));
        if pending {
            self.outage().take_answered();
        }
        self.state().version += 1;
    }

    /// Write where a Prusa is and its login to the settings, and connect so.
    fn take_place(&self, place: &Place) {
        let before = self.around.link.place();
        let moved = (&before.host, before.ports) != (&place.host, place.ports);
        let wall = self.around.clock.wall();
        let written = self.around.settings.update(self.around.key, |own| {
            own.printer_ip.clone_from(&place.host);
            own.printer_mqtt_port = place.ports.status();
            own.username.clone_from(&place.username);
            own.access_code.clone_from(&place.access_code);
            if moved {
                (own.printer_found_by, own.printer_found_at) = (ENTERED.to_owned(), wall);
            }
        });
        if !self.is_saved(written) {
            return;
        }
        if moved {
            let mut state = self.state();
            (state.found_by, state.found_at) = (ENTERED.to_owned(), Some(self.around.clock.now()));
            drop(state);
            self.around.watch.moved(&place.host, ENTERED);
        }
        self.around.link.use_place(place);
    }

    /// `Network::log_in` sends the code only to a device whose certificate names the serial number.
    fn try_access_code(&self, code: &str) -> Outcome {
        let place = Place { access_code: code.to_owned(), ..self.around.link.place() };
        match self.around.network.log_in(&place) {
            Ok(()) => {
                let changed = |own: &mut Printer| own.access_code = code.to_owned();
                if self.is_saved(self.around.settings.update(self.around.key, changed)) {
                    self.around.link.use_access_code(code);
                }
                Outcome::Applied
            }
            Err(Failure::AccessCode(_)) => Outcome::Rejected,
            // The port did not open, the login got no answer, or another device is there.
            Err(_) => Outcome::Pending,
        }
    }
}

#[cfg(test)]
mod tests;
