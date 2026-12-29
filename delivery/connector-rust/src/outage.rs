//! An outage and its case, from `outage.py` (README-details.md, "A printer that cannot be connected to";
//! contracts/connector-relay.md, "The outage's keys").
//!
//! An **outage** begins when the connection to the printer ends, or at the first failed try when there
//! was none, and ends when a message from the printer arrives. Its **case** says why the printer does
//! not answer. It is decided from the last try and from a probe made after that try's reason came up,
//! by the first of `decide`'s rules that holds. A rule that needs something that was not read does not
//! hold, so the case is then `not_known`.
//!
//! A probe is due at the first failed try, at a new reason, and every ten minutes. A search is due at
//! the times of `Timing::search_after_seconds` and then every half hour, in the cases a search can help.
//! One due in another case waits, and runs once when a probe finds such a case.
//!
//! Ages are reported and not times, so a wrong clock on the computer changes only the age read from the
//! file of the last connection.

use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use serde_json::{Value, json};

use crate::last_connection::{By, LastConnection};
use crate::observe::{Device, Ping, PortSeen, Probe, Search};
use crate::ports::{Clock, ConnectReason};
use crate::timing::Timing;

/// How long PenguinSlicer is told that the printer was found again at another address.
const FOLLOWED_S: f64 = 24.0 * 3600.0;

/// Why the printer does not answer. In the order they are tried.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Case {
    AccessCodeRejected,
    ConnectedNoStatus,
    ConnectorComputerMoved,
    OtherDevice,
    BlockedOnComputer,
    PrinterNotAccepting,
    NoAnswer,
    /// PrusaLink answers, and its Prusa does not. PrusaLink says so itself.
    PrusalinkWithoutPrinter,
    NotKnown,
}

impl Case {
    pub fn word(self) -> &'static str {
        match self {
            Self::AccessCodeRejected => "access_code_rejected",
            Self::ConnectedNoStatus => "connected_no_status",
            Self::ConnectorComputerMoved => "connector_computer_moved",
            Self::OtherDevice => "other_device",
            Self::BlockedOnComputer => "blocked_on_computer",
            Self::PrinterNotAccepting => "printer_not_accepting",
            Self::NoAnswer => "no_answer",
            Self::PrusalinkWithoutPrinter => "prusalink_without_printer",
            Self::NotKnown => "not_known",
        }
    }

    /// Whether the printer may be at another address.
    fn is_searched_in(self) -> bool {
        matches!(
            self,
            Self::NoAnswer | Self::OtherDevice | Self::PrinterNotAccepting | Self::ConnectorComputerMoved
        )
    }
}

/// The case, from the last try's reason, whether a login was taken and brought no status, the probe, and
/// the end of another serial number that the standing connection met since.
fn decide(
    reason: Option<ConnectReason>,
    no_status: bool,
    probe: Option<&Probe>,
    other_serial_end: Option<&str>,
) -> Case {
    use ConnectReason as Reason;
    if reason == Some(Reason::AccessCode) {
        return Case::AccessCodeRejected;
    }
    if no_status {
        return Case::ConnectedNoStatus;
    }
    let Some(probe) = probe else { return Case::NotKnown };
    if probe.same_network == Some(false) || probe.same_router == Some(false) {
        return Case::ConnectorComputerMoved;
    }
    if other_serial_end.is_some() || probe.other_serial_end.is_some() || probe.device == Device::Other {
        return Case::OtherDevice;
    }
    if probe.blocked == Some(true) {
        return Case::BlockedOnComputer;
    }
    let ports = [probe.status_port, probe.file_port];
    let responds = matches!(probe.ping, Ping::Answered(_))
        || probe.device == Device::Printer
        || ports.iter().any(|port| matches!(port, PortSeen::Open | PortSeen::Refused));
    let not_taken = probe.status_port != PortSeen::Open
        || matches!(reason, None | Some(Reason::Timeout | Reason::Tls | Reason::Other));
    if responds && not_taken {
        return Case::PrinterNotAccepting;
    }
    if matches!(reason, Some(Reason::Timeout | Reason::NoRoute))
        && probe.ping == Ping::Silent
        && ports.iter().all(|port| matches!(port, PortSeen::Silent | PortSeen::NoRoute | PortSeen::HasNone))
        && matches!(probe.device, Device::Nobody | Device::NotRead)
    {
        return Case::NoAnswer;
    }
    Case::NotKnown
}

/// The last try to connect.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct LastTry {
    pub reason: Option<ConnectReason>,
    /// In whole seconds.
    pub took_s: Option<u64>,
    /// Which wish for a probe this try is of: `take_probe` is given it back.
    pub wish: u64,
}

/// One printer's outage. The connection's thread, the main loop and the thread that looks at the
/// network all use it.
pub struct Outage {
    clock: Arc<dyn Clock>,
    timing: Timing,
    /// The file of the last connection as the connector found it at its start.
    last_file: Option<LastConnection>,
    state: Mutex<State>,
}

#[derive(Default)]
struct State {
    version: u64,
    /// When the outage began. None when there is none.
    began_at: Option<f64>,
    /// The last message of this run.
    last_message_at: Option<f64>,
    attempt_at: Option<f64>,
    /// When the printer took a login that brought no message yet.
    accepted_at: Option<f64>,
    answered: bool,
    /// The probes wished for so far, and the last one that was given.
    wishes: u64,
    given: u64,
    followed_at: Option<f64>,
    now: Now,
}

/// What is known of the present outage.
#[derive(Default)]
struct Now {
    tries: u64,
    last_try_at: Option<f64>,
    took_s: Option<u64>,
    reason: Option<ConnectReason>,
    rejected_at: Option<f64>,
    no_status: bool,
    probe: Option<Probe>,
    probe_at: Option<f64>,
    other_serial_end: Option<String>,
    search: Option<(Search, f64)>,
    search_waits: bool,
    /// How many searches fell due.
    searches: usize,
    /// Another printer's search looked for this one before its own fell due, which is then passed by.
    pass_by: bool,
    case: Option<(Case, f64)>,
}

impl State {
    fn begin(&mut self, now: f64) {
        if self.began_at.is_none() {
            self.began_at = Some(now);
            // One wished for in an outage that ended is not made in this one.
            self.given = self.wishes;
            self.now = Now::default();
            self.version += 1;
        }
    }

    fn decide(&mut self, now: f64) {
        let own = &mut self.now;
        let case = decide(own.reason, own.no_status, own.probe.as_ref(), own.other_serial_end.as_deref());
        if own.case.is_none_or(|(before, _)| before != case) {
            own.case = Some((case, now));
            self.version += 1;
        }
    }
}

impl Outage {
    pub fn new(clock: Arc<dyn Clock>, timing: Timing, last_file: Option<LastConnection>) -> Self {
        Self { clock, timing, last_file, state: Mutex::default() }
    }

    fn state(&self) -> MutexGuard<'_, State> {
        self.state.lock().unwrap_or_else(PoisonError::into_inner)
    }

    // -- from the printer's connection ------------------------------------------------------------

    pub fn attempting(&self) {
        self.state().attempt_at = Some(self.clock.now());
    }

    pub fn failed(&self, reason: ConnectReason) {
        let now = self.clock.now();
        let mut state = self.state();
        state.begin(now);
        let took_s = state.attempt_at.map(|at| (now - at).round_ties_even().max(0.0) as u64);
        let rejected = reason == ConnectReason::AccessCode;
        let own = &mut state.now;
        let new = own.reason != Some(reason);
        own.tries += 1;
        (own.last_try_at, own.took_s, own.reason) = (Some(now), took_s, Some(reason));
        own.no_status = false;
        if rejected {
            own.rejected_at = Some(now);
        }
        // A rejection needs no probe. Any other new reason waits for the probe it calls for.
        let decides = rejected || own.case.is_none();
        state.answered |= rejected;
        state.wishes += u64::from(new);
        if decides {
            state.decide(now);
        }
    }

    /// The printer took the login. The outage ends at its first message.
    pub fn connected(&self) {
        let mut state = self.state();
        state.accepted_at = Some(self.clock.now());
        state.answered = true;
    }

    pub fn lost(&self) {
        let mut state = self.state();
        state.accepted_at = None;
        state.begin(self.clock.now());
    }

    /// The device at the address showed another serial number, with this end, empty when it named none.
    pub fn other_serial(&self, serial_end: &str) {
        let now = self.clock.now();
        let mut state = self.state();
        state.begin(now);
        state.now.other_serial_end = Some(serial_end.to_owned()).filter(|end| !end.is_empty());
        if state.now.probe.is_some() {
            state.decide(now);
        }
    }

    /// A message from the printer.
    pub fn heard(&self) {
        let mut state = self.state();
        state.last_message_at = Some(self.clock.now());
        state.answered = true;
        if state.began_at.take().is_some() {
            state.now = Now::default();
            state.version += 1;
        }
    }

    /// PrusaLink answers, and says that it has no printer.
    pub fn without_printer(&self) {
        const CASE: Case = Case::PrusalinkWithoutPrinter;
        let now = self.clock.now();
        let mut state = self.state();
        state.last_message_at = Some(now);
        state.answered = true;
        if state.began_at.is_none() || state.now.case.is_none_or(|(case, _)| case != CASE) {
            state.begin(now);
            // What was wrong before is right again. There is nothing to look for on the network.
            state.given = state.wishes;
            state.now = Now { case: Some((CASE, now)), ..Now::default() };
            state.version += 1;
        }
    }

    // -- from the main loop -----------------------------------------------------------------------

    /// What time alone brings: a login without a status, and the searches.
    pub fn tick(&self) {
        let now = self.clock.now();
        let mut state = self.state();
        if let Some(accepted) = state.accepted_at
            && now - accepted >= self.timing.no_status_seconds
            && state.last_message_at.is_none_or(|at| at < accepted)
        {
            state.accepted_at = None;
            state.begin(now);
            state.now.no_status = true;
            state.decide(now);
        }
        let Some(began) = state.began_at else { return };
        while now - began >= self.search_after(state.now.searches) {
            state.now.searches += 1;
            state.now.search_waits = true;
        }
    }

    /// When the search of that number falls due, in seconds of the outage.
    fn search_after(&self, number: usize) -> f64 {
        let first = &self.timing.search_after_seconds;
        first.get(number).copied().unwrap_or_else(|| {
            let later = (number - first.len() + 1) as f64;
            first.last().copied().unwrap_or_default() + self.timing.search_every_seconds * later
        })
    }

    pub fn is_on(&self) -> bool {
        self.state().began_at.is_some()
    }

    pub fn probe_due(&self) -> bool {
        let now = self.clock.now();
        let state = self.state();
        let old = state.now.probe_at.is_some_and(|at| now - at >= self.timing.probe_seconds);
        state.began_at.is_some() && (state.wishes != state.given || old)
    }

    /// Whether a search is to be made now.
    pub fn search_due(&self) -> bool {
        self.state().search_due()
    }

    /// Whether the search now due was made by another printer's before: then it is due no more.
    pub fn passes_by(&self) -> bool {
        let mut state = self.state();
        let passes_by = state.search_due() && std::mem::take(&mut state.now.pass_by);
        state.now.search_waits &= !passes_by;
        passes_by
    }

    /// Whether another printer's search is to look for this one too: its case calls for one, due or not.
    pub fn is_searched_for(&self) -> bool {
        let state = self.state();
        state.began_at.is_some() && state.now.case.is_some_and(|(case, _)| case.is_searched_in())
    }

    /// Whether the printer answered, with a no or with a message, since this was last asked.
    pub fn take_answered(&self) -> bool {
        std::mem::take(&mut self.state().answered)
    }

    // -- from the look at the network -------------------------------------------------------------

    pub fn last_try(&self) -> LastTry {
        let state = self.state();
        LastTry { reason: state.now.reason, took_s: state.now.took_s, wish: state.wishes }
    }

    /// The end of a probe that began when `last_try` gave `wish`. When a try has failed for another
    /// reason since, the case waits for the next probe.
    pub fn take_probe(&self, probe: Probe, wish: u64) {
        let now = self.clock.now();
        let mut state = self.state();
        state.given = state.given.max(wish);
        state.now.other_serial_end.clone_from(&probe.other_serial_end);
        (state.now.probe, state.now.probe_at) = (Some(probe), Some(now));
        if state.began_at.is_some() && state.wishes == wish {
            state.decide(now);
        }
    }

    /// A search ended. None when there was nowhere to look: the one before stays the one told.
    /// `by_another`: another printer's search looked for this one too.
    pub fn take_search(&self, search: Option<Search>, by_another: bool) {
        let now = self.clock.now();
        let mut state = self.state();
        if by_another {
            state.now.pass_by = !state.search_due();
        }
        state.now.search_waits = false;
        if let Some(search) = search {
            state.now.search = Some((search, now));
        }
    }

    /// The last probe's own address and the size of its network, to search it.
    pub fn network(&self) -> (Option<String>, Option<u32>) {
        let state = self.state();
        let probe = state.now.probe.as_ref();
        (probe.and_then(|probe| probe.address_now.clone()), probe.and_then(|probe| probe.prefix_now))
    }

    /// The printer was found at another address.
    pub fn followed(&self) {
        let mut state = self.state();
        state.followed_at = Some(self.clock.now());
        state.version += 1;
    }

    // -- what is told -----------------------------------------------------------------------------

    /// Moves at each change PenguinSlicer should hear of at once.
    pub fn version(&self) -> u64 {
        self.state().version
    }

    /// The case, the tries, and the end of another serial number, for the report `printer_probe`.
    pub fn told(&self) -> (Option<Case>, u64, Option<String>) {
        let state = self.state();
        (state.now.case.map(|(case, _)| case), state.now.tries, state.now.other_serial_end.clone())
    }

    /// The sync's `outage`: no address, and nothing of a serial number.
    pub fn report(&self) -> Value {
        let (now, wall) = (self.clock.now(), self.clock.wall());
        let state = self.state();
        let own = &state.now;
        let age = |at: Option<f64>| at.map(|at| (now - at).max(0.0) as u64);
        let (message_age_s, message_from) = match (state.last_message_at, &self.last_file) {
            (Some(at), _) => (age(Some(at)), Some("run")),
            (None, Some(file)) => {
                let from = if file.by == By::Pair { "pair" } else { "file" };
                (Some((wall - file.at).max(0.0) as u64), Some(from))
            }
            (None, None) => (None, None),
        };
        let probe = own.probe.as_ref();
        let port = |seen: Option<PortSeen>| seen.unwrap_or(PortSeen::NotRead).word();
        let ping = probe.map_or(Ping::NotRead, |probe| probe.ping);
        json!({
            "case": own.case.map_or(Case::NotKnown, |(case, _)| case).word(),
            "case_age_s": age(own.case.map(|(_, since)| since).or(state.began_at)).unwrap_or(0),
            "last_message_age_s": message_age_s,
            "last_message_from": message_from,
            "tries": own.tries,
            "last_try_age_s": age(own.last_try_at),
            "last_try_took_s": own.took_s,
            "last_reason": own.reason.map(ConnectReason::word),
            "rejected_age_s": age(own.rejected_at),
            "ports": {
                "status_port": port(probe.map(|probe| probe.status_port)),
                "file_port": port(probe.map(|probe| probe.file_port)),
            },
            "ping": ping.word(),
            "ping_ms": ping.ms(),
            "device": probe.map_or(Device::NotRead, |probe| probe.device).word(),
            "computer": {
                "same_network": probe.and_then(|probe| probe.same_network),
                "same_router": probe.and_then(|probe| probe.same_router),
            },
            "search": own.search.as_ref().map(|(search, at)| json!({
                "age_s": age(Some(*at)), "addresses": search.addresses, "found": search.found.is_some(),
            })),
        })
    }

    /// The sync's `followed`, for a day after the printer was found at another address.
    pub fn followed_report(&self) -> Option<Value> {
        let age = self.clock.now() - self.state().followed_at?;
        (age < FOLLOWED_S).then(|| json!({ "age_s": age.max(0.0) as u64 }))
    }
}

impl State {
    fn search_due(&self) -> bool {
        self.began_at.is_some()
            && self.now.search_waits
            && self.now.case.is_some_and(|(case, _)| case.is_searched_in())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::fakes::FakeClock;

    /// Nothing answers, and the computer has not moved.
    fn silent() -> Probe {
        Probe {
            status_port: PortSeen::Silent,
            status_port_ms: 5000,
            file_port: PortSeen::Silent,
            file_port_ms: 5000,
            ping: Ping::Silent,
            device: Device::Nobody,
            device_mac_now: None,
            device_mac_then: None,
            address_now: Some("192.168.1.23".into()),
            address_then: Some("192.168.1.23".into()),
            prefix_now: Some(24),
            same_network: Some(true),
            same_router: Some(true),
            router_mac_now: None,
            router_mac_then: None,
            blocked: None,
            other_serial_end: None,
        }
    }

    const ANSWERS: Ping = Ping::Answered(Some(3));

    fn decided(reason: ConnectReason, probe: &Probe) -> &'static str {
        decide(Some(reason), false, Some(probe), None).word()
    }

    #[test]
    fn each_case_from_its_own_observations() {
        use ConnectReason::{AccessCode, NoRoute, Other, Timeout, Tls};
        use PortSeen::{NotRead, Open, Refused};
        let all_answer =
            Probe { status_port: Open, file_port: Open, ping: ANSWERS, device: Device::Printer, ..silent() };
        assert_eq!(decided(AccessCode, &all_answer), "access_code_rejected");
        assert_eq!(decide(None, true, None, None).word(), "connected_no_status");
        let moved = Probe { same_network: Some(false), ..silent() };
        assert_eq!(decided(Timeout, &moved), "connector_computer_moved");
        let moved = Probe { same_router: Some(false), ..silent() };
        assert_eq!(decided(Timeout, &moved), "connector_computer_moved");
        // The serial number that the standing connection met, one in the probe, a hardware address.
        let there = Probe { status_port: Open, file_port: Open, ping: ANSWERS, ..silent() };
        assert_eq!(decide(Some(Tls), false, Some(&there), Some("9C31")).word(), "other_device");
        let other = Probe { other_serial_end: Some("9C31".into()), ..there };
        assert_eq!(decided(Timeout, &other), "other_device");
        assert_eq!(decided(Timeout, &Probe { device: Device::Other, ..silent() }), "other_device");
        let blocked = Probe {
            status_port: PortSeen::NoRoute,
            file_port: PortSeen::NoRoute,
            ping: Ping::NotRead,
            device: Device::NotRead,
            blocked: Some(true),
            ..silent()
        };
        assert_eq!(decided(NoRoute, &blocked), "blocked_on_computer");
        for answers in [
            Probe { ping: ANSWERS, ..silent() },
            Probe { device: Device::Printer, ..silent() },
            Probe { status_port: Refused, file_port: Refused, ..silent() },
            Probe { status_port: Open, file_port: Open, ..silent() },
        ] {
            assert_eq!(decided(Timeout, &answers), "printer_not_accepting");
        }
        assert_eq!(decided(Timeout, &silent()), "no_answer");
        assert_eq!(decided(Other, &Probe { ping: Ping::NotRead, ..silent() }), "not_known");
        assert_eq!(decided(Timeout, &Probe { status_port: NotRead, ..silent() }), "not_known");
    }

    #[test]
    fn the_first_case_that_holds_decides() {
        use ConnectReason::{AccessCode, NoRoute, Timeout, Tls};
        let moved = Probe { same_network: Some(false), other_serial_end: Some("9C31".into()), ..silent() };
        // The paired printer answered, so where the computer is does not matter.
        assert_eq!(decided(AccessCode, &moved), "access_code_rejected");
        assert_eq!(decide(None, true, Some(&moved), None).word(), "connected_no_status");
        assert_eq!(decided(Tls, &moved), "connector_computer_moved");
        let other = Probe { device: Device::Other, blocked: Some(true), ..silent() };
        assert_eq!(decided(NoRoute, &other), "other_device");
        let blocked = Probe { ping: ANSWERS, blocked: Some(true), ..silent() };
        assert_eq!(decided(NoRoute, &blocked), "blocked_on_computer");
        assert_eq!(decided(Timeout, &Probe { ping: ANSWERS, ..silent() }), "printer_not_accepting");
    }

    #[test]
    fn a_case_that_needs_what_was_not_read_does_not_hold() {
        use ConnectReason::{AccessCode, NoRoute, Timeout};
        let without = [
            (Probe { ping: Ping::NotRead, ..silent() }, "not_known"),
            (Probe { file_port: PortSeen::NotRead, ..silent() }, "not_known"),
            // The computer did not move as far as is known, and the printer is silent.
            (Probe { same_network: None, same_router: None, ..silent() }, "no_answer"),
            (Probe { device: Device::NotRead, ..silent() }, "no_answer"),
        ];
        for (probe, case) in without {
            assert_eq!(decided(Timeout, &probe), case);
        }
        let asked = Probe { blocked: Some(false), ..silent() };
        assert_eq!([decided(NoRoute, &asked), decided(NoRoute, &silent())], ["no_answer"; 2]);
        assert_eq!(decide(Some(Timeout), false, None, None), Case::NotKnown);
        assert_eq!(decide(Some(AccessCode), false, None, None), Case::AccessCodeRejected);
    }

    fn outage(change: impl FnOnce(&mut Timing)) -> (Arc<FakeClock>, Outage) {
        let (clock, mut timing) = (FakeClock::new(), Timing::default());
        change(&mut timing);
        (clock.clone(), Outage::new(clock, timing, None))
    }

    fn probed(outage: &Outage, probe: Probe) {
        outage.take_probe(probe, outage.last_try().wish);
    }

    #[test]
    fn a_rejection_and_then_silence_is_no_answer_with_the_rejection_kept() {
        let (clock, outage) = outage(|_| {});
        outage.heard();
        outage.lost();
        for _ in 0..3 {
            clock.advance(10.0);
            outage.failed(ConnectReason::AccessCode);
        }
        assert_eq!(outage.report()["case"], "access_code_rejected");
        clock.advance(55.0);
        outage.attempting();
        clock.advance(5.0);
        outage.failed(ConnectReason::Timeout);
        // The case waits for the probe the new reason calls for.
        assert!(outage.probe_due() && outage.report()["case"] == "access_code_rejected");
        probed(&outage, silent());
        let report = outage.report();
        assert_eq!((&report["case"], &report["rejected_age_s"]), (&json!("no_answer"), &json!(60)));
        assert_eq!((&report["tries"], &report["last_reason"]), (&json!(4), &json!("timeout")));
        assert_eq!(report["last_try_took_s"], 5);
    }

    /// The Python connector would judge the new reason by what was seen before it.
    #[test]
    fn a_reason_that_comes_during_a_probe_waits_for_the_next() {
        let (_, outage) = outage(|_| {});
        outage.failed(ConnectReason::Timeout);
        let wish = outage.last_try().wish;
        outage.failed(ConnectReason::Refused);
        outage.take_probe(silent(), wish);
        assert!(outage.probe_due() && outage.report()["case"] == "not_known");
        probed(&outage, Probe { status_port: PortSeen::Refused, ..silent() });
        assert!(!outage.probe_due() && outage.report()["case"] == "printer_not_accepting");
    }

    #[test]
    fn a_message_ends_the_outage_and_the_next_begins_anew() {
        let (clock, outage) = outage(|_| {});
        outage.failed(ConnectReason::AccessCode);
        assert!(outage.take_answered() && !outage.take_answered());
        outage.heard();
        assert!(!outage.is_on() && !outage.probe_due());
        clock.advance(5.0);
        outage.failed(ConnectReason::Timeout);
        let report = outage.report();
        assert_eq!((&report["tries"], &report["rejected_age_s"]), (&json!(1), &Value::Null));
        assert_eq!((&report["last_message_age_s"], &report["last_message_from"]), (&json!(5), &json!("run")));
        assert!(outage.probe_due());
    }

    #[test]
    fn a_login_that_brings_no_status_is_a_case_of_its_own() {
        let (clock, outage) = outage(|_| {});
        outage.connected();
        clock.advance(9.9);
        outage.tick();
        assert!(!outage.is_on());
        clock.advance(0.2);
        outage.tick();
        assert!(outage.is_on() && outage.report()["case"] == "connected_no_status");
        outage.heard();
        outage.tick();
        assert!(!outage.is_on());
    }

    #[test]
    fn the_report_when_nothing_was_read() {
        let (clock, outage) = outage(|_| {});
        assert_eq!(
            outage.report(),
            json!({
                "case": "not_known", "case_age_s": 0, "last_message_age_s": null,
                "last_message_from": null, "tries": 0, "last_try_age_s": null, "last_try_took_s": null,
                "last_reason": null, "rejected_age_s": null,
                "ports": {"status_port": "not_read", "file_port": "not_read"},
                "ping": "not_read", "ping_ms": null, "device": "not_read",
                "computer": {"same_network": null, "same_router": null}, "search": null,
            })
        );
        // A connector that starts in an outage knows the last message from the file.
        let file = |by| LastConnection {
            at: clock.wall() - 90.5,
            by,
            address: None,
            prefix: None,
            router_mac: None,
            printer_mac: None,
            printer_address: None,
        };
        for (by, from) in [(By::Run, "file"), (By::Pair, "pair")] {
            let report = Outage::new(clock.clone(), Timing::default(), Some(file(by))).report();
            assert_eq!(
                (&report["last_message_age_s"], &report["last_message_from"]),
                (&json!(90), &json!(from))
            );
        }
    }

    #[test]
    fn when_a_probe_is_due() {
        let (clock, outage) = outage(|_| {});
        outage.lost();
        assert!(!outage.probe_due(), "a connection that ended is no failed try");
        outage.failed(ConnectReason::Timeout);
        assert!(outage.probe_due());
        probed(&outage, silent());
        outage.failed(ConnectReason::Timeout);
        clock.advance(599.0);
        assert!(!outage.probe_due());
        clock.advance(1.0);
        assert!(outage.probe_due());
        probed(&outage, silent());
        outage.failed(ConnectReason::Refused);
        assert!(outage.probe_due());
    }

    /// The comparison with the Python connector found this one.
    #[test]
    fn a_probe_wished_for_in_an_outage_that_ended_is_not_made_in_the_next() {
        let (_, outage) = outage(|_| {});
        outage.failed(ConnectReason::Timeout);
        let wish = outage.last_try().wish;
        outage.heard();
        outage.lost();
        assert!(!outage.probe_due());
        // Nor does the end of a probe that began before it count for the next one's try.
        outage.failed(ConnectReason::Timeout);
        outage.take_probe(silent(), wish);
        assert!(outage.probe_due());
    }

    /// The seconds of the outage at which a search is due, each made at once.
    fn searches(clock: &FakeClock, outage: &Outage, until: f64) -> Vec<f64> {
        let mut due = Vec::new();
        while clock.now() - 1000.0 < until {
            clock.advance(1.0);
            outage.tick();
            if outage.search_due() && !outage.passes_by() {
                due.push(clock.now() - 1000.0);
                outage.take_search(Some(Search::default()), false);
            }
        }
        due
    }

    #[test]
    fn when_a_search_is_due_and_what_it_waits_for() {
        let (clock, outage) = outage(|_| {});
        outage.lost();
        outage.failed(ConnectReason::AccessCode);
        assert!(searches(&clock, &outage, 130.0).is_empty());
        outage.failed(ConnectReason::Timeout);
        assert!(!outage.search_due());
        probed(&outage, silent());
        // Once, however many fell due.
        assert!(outage.search_due());
        outage.take_search(Some(Search::default()), false);
        assert!(!outage.search_due());
        let due = [300.0, 600.0, 2400.0, 4200.0, 6000.0, 7800.0, 9600.0];
        assert_eq!(searches(&clock, &outage, 3.0 * 3600.0), due);
    }

    #[test]
    fn a_case_no_search_can_help_has_none() {
        let (clock, outage) = outage(|_| {});
        outage.failed(ConnectReason::Timeout);
        probed(&outage, Probe { ping: Ping::NotRead, ..silent() });
        assert!(searches(&clock, &outage, 700.0).is_empty());
    }

    #[test]
    fn the_times_are_settings() {
        let (clock, outage) = outage(|timing| {
            timing.search_after_seconds = vec![2.0, 3.0];
            (timing.search_every_seconds, timing.probe_seconds) = (5.0, 4.0);
        });
        outage.failed(ConnectReason::Timeout);
        probed(&outage, silent());
        assert_eq!(searches(&clock, &outage, 14.0), [2.0, 3.0, 8.0, 13.0]);
        assert!(outage.probe_due());
    }

    #[test]
    fn another_printers_search_takes_the_place_of_the_next_one_of_this_outage_only() {
        let (clock, outage) = outage(|_| {});
        outage.failed(ConnectReason::Timeout);
        probed(&outage, silent());
        assert!(outage.is_searched_for());
        outage.take_search(Some(Search::default()), true);
        assert_eq!(searches(&clock, &outage, 200.0), [120.0]);
        // One that was due already is this one, so the next is made.
        clock.advance(100.0);
        outage.tick();
        outage.take_search(Some(Search::default()), true);
        assert_eq!(searches(&clock, &outage, 700.0), [600.0]);

        outage.take_search(Some(Search::default()), true);
        outage.heard();
        outage.failed(ConnectReason::Timeout);
        probed(&outage, silent());
        clock.advance(60.0);
        outage.tick();
        assert!(outage.search_due());
    }

    #[test]
    fn a_printer_found_again_is_told_for_a_day() {
        let (clock, outage) = outage(|_| {});
        assert_eq!(outage.followed_report(), None);
        let before = outage.version();
        outage.followed();
        assert!(outage.version() > before);
        clock.advance(254.0);
        assert_eq!(outage.followed_report(), Some(json!({"age_s": 254})));
        clock.advance(FOLLOWED_S - 254.0);
        assert_eq!(outage.followed_report(), None);
    }
}
