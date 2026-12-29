//! The connection check: the six steps by which the connector finds the first thing that keeps it
//! from the printer, and says that one thing (README-details.md, "The connection check"). And
//! the check of a printer to be added, which is a login and a first message.
//!
//! | Step | What it does | Its code when it fails |
//! |---|---|---|
//! | `ports` | opens the printer's two ports | `delivery.check_unreachable` |
//! | `system` | asked only when `ports` failed: is something on this computer in the way | `delivery.check_system_in_the_way` |
//! | `tls` | the secure connection on the status port, with the serial check | `delivery.check_secure_connection` |
//! | `login` | the login there | `delivery.check_access_code` |
//! | `first_message` | asks for a whole report under the serial number: one message must come | `delivery.check_no_message` |
//! | `file_port` | the same login on the file port, and one listing | `delivery.check_file_port` |
//!
//! They are taken in order as far as the first failure. The relay cannot do this: it cannot reach
//! the printer.

use crate::connections::prusalink;
use crate::connections::secure::{Secure, Tls};
use crate::connections::status_port::Session;
use crate::connections::{Failure, LOGIN_LIMIT_S, Waits, file_port, reach, within, without};
use crate::ports::{CheckPrinter, Checked, Clock, Place, PortName, PrusaCheck, Sent};
use crate::printer_values::{self as values, CONNECT_LIMIT_S};
use crate::python_json;
use crate::timing::Timing;

/// CHOICE: the longest the first message is waited for after asking for a whole report.
const FIRST_MESSAGE_WAIT_S: f64 = 10.0;
/// The most characters of a step's detail.
const MOST_DETAIL: usize = 300;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum StepName {
    Ports,
    System,
    Tls,
    Login,
    FirstMessage,
    FilePort,
}

impl StepName {
    /// In order.
    pub const ALL: [Self; 6] =
        [Self::Ports, Self::System, Self::Tls, Self::Login, Self::FirstMessage, Self::FilePort];

    /// Its name in a report.
    pub fn word(self) -> &'static str {
        match self {
            Self::Ports => "ports",
            Self::System => "system",
            Self::Tls => "tls",
            Self::Login => "login",
            Self::FirstMessage => "first_message",
            Self::FilePort => "file_port",
        }
    }

    /// Its name on the screen.
    pub fn title(self) -> &'static str {
        match self {
            Self::Ports => "reach the printer's two ports",
            Self::System => "nothing on this computer in the way",
            Self::Tls => "the secure connection",
            Self::Login => "the login",
            Self::FirstMessage => "the first printer message",
            Self::FilePort => "the file port",
        }
    }

    pub fn code(self) -> &'static str {
        match self {
            Self::Ports => "delivery.check_unreachable",
            Self::System => "delivery.check_system_in_the_way",
            Self::Tls => "delivery.check_secure_connection",
            Self::Login => "delivery.check_access_code",
            Self::FirstMessage => "delivery.check_no_message",
            Self::FilePort => "delivery.check_file_port",
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Outcome {
    Ok,
    /// `reason` is a word of a report. `detail` is for the screen, never sent, and without the
    /// access code. The system's is a whole sentence.
    Failed {
        reason: &'static str,
        detail: String,
    },
    NotReached,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Step {
    pub name: StepName,
    pub outcome: Outcome,
    pub took_ms: u64,
}

impl Step {
    fn failed(&self) -> bool {
        matches!(self.outcome, Outcome::Failed { .. })
    }

    /// The outcome and its reason, as a report has them.
    pub fn words(&self) -> (&'static str, Option<&'static str>) {
        match &self.outcome {
            Outcome::Ok => ("ok", None),
            Outcome::Failed { reason, .. } => ("failed", Some(reason)),
            Outcome::NotReached => ("not_reached", None),
        }
    }
}

/// The step whose sentence is said: `system` when it failed, being the cause of the ports'
/// failure, else the first that failed.
pub fn the_failure(steps: &[Step]) -> Option<&Step> {
    let system = steps.iter().find(|step| step.name == StepName::System && step.failed());
    system.or_else(|| steps.iter().find(|step| step.failed()))
}

/// What a person reads of a failed step, None of any other. `status` is the command `status`
/// as this computer takes it.
pub fn sentence(step: &Step, status: &str) -> Option<String> {
    let Outcome::Failed { reason, detail } = &step.outcome else { return None };
    let detail = if detail.is_empty() { "no reason given" } else { detail };
    Some(match (step.name, *reason) {
        (StepName::Ports, _) => format!(
            "This computer cannot reach the printer at that address: the printer is off, the address is wrong \
             or has changed, or this computer is on a network other than the printer's ({detail})."
        ),
        (StepName::System, _) => detail.to_owned(),
        (StepName::Tls, "serial") => format!(
            "The device at that address is not the printer with that serial number: {detail}. Check the \
             serial number on the printer's screen, under Settings, then Device and Serial Number."
        ),
        (StepName::Tls, _) => format!("The secure connection to the printer failed: {detail}."),
        (StepName::Login, "access_code") => {
            "The printer refused the access code. Read the access code on the printer's touchscreen. Then, in \
             PenguinSlicer, open the printer's screen in the configuration area, press Change beside Access \
             code and type it there."
                .into()
        }
        // Nothing says that the code is wrong.
        (StepName::Login, _) => format!(
            "The printer did not complete the login ({detail}). Run {status} again; if it goes on, turn the \
             printer off and on."
        ),
        (StepName::FirstMessage, _) => {
            "The printer accepted the access code and sent nothing under this serial number: check the serial \
             number, then that the printer is in LAN-only mode with Developer Mode on."
                .into()
        }
        (StepName::FilePort, _) => format!(
            "The printer's file port refused the same login: a send would fail at the upload ({detail})."
        ),
    })
}

/// The printer as the check meets it.
trait Printer {
    type Secure;
    type Session;
    fn open(&self, port: PortName) -> Result<(), Failure>;
    fn secure(&self) -> Result<Self::Secure, Failure>;
    fn log_in(&self, secure: Self::Secure) -> Result<Self::Session, Failure>;
    /// Whether a message came. The connection is over afterwards.
    fn first_message(&self, session: Self::Session) -> Result<bool, Failure>;
    fn file_port(&self) -> Result<(), Failure>;
}

/// Whether something on this computer keeps it from that host and port after that failure:
/// the sentence that says so.
pub type InTheWay<'a> = &'a dyn Fn(&Failure, &str, u16) -> Option<String>;

/// The six steps against the printer at `place`. `reach_only` stops after the first two, which need
/// neither the serial number nor the access code.
pub fn check(place: &Place, in_the_way: InTheWay, clock: &dyn Clock, reach_only: bool) -> Vec<Step> {
    steps(&RealPrinter { place, waits: Waits::default() }, place, in_the_way, clock, reach_only)
}

fn steps<P: Printer>(
    printer: &P,
    place: &Place,
    in_the_way: InTheWay,
    clock: &dyn Clock,
    reach_only: bool,
) -> Vec<Step> {
    let mut steps: Vec<Step> = Vec::new();
    // Stops at the first failure.
    let _ = (|| -> Option<()> {
        let mut began = clock.now();
        let mut done = |name, outcome: Outcome| {
            let now = clock.now();
            let took_ms = ((now - std::mem::replace(&mut began, now)) * 1000.0).round().max(0.0) as u64;
            let goes_on = outcome == Outcome::Ok;
            steps.push(Step { name, outcome, took_ms });
            goes_on.then_some(())
        };
        let detail = |text: String| -> String {
            without(&text, &place.access_code).chars().take(MOST_DETAIL).collect()
        };
        let failed = |failure: &Failure| Outcome::Failed {
            reason: failure.reason().word(),
            detail: detail(failure.to_string()),
        };

        for (port, number) in [(PortName::Status, place.ports.status()), (PortName::File, place.ports.file())]
        {
            let Err(failure) = printer.open(port) else { continue };
            let text = detail(format!("port {number}: {failure}"));
            done(StepName::Ports, Outcome::Failed { reason: failure.reason().word(), detail: text });
            // Nothing on this computer is in the way of a mistyped address.
            if !matches!(failure, Failure::Name(_)) {
                let found = in_the_way(&failure, &place.host, number);
                let found = found.map(|sentence| Outcome::Failed { reason: "in_the_way", detail: sentence });
                done(StepName::System, found.unwrap_or(Outcome::Ok));
            }
            return None;
        }
        done(StepName::Ports, Outcome::Ok)?;
        done(StepName::System, Outcome::Ok)?;
        if reach_only {
            return None;
        }

        let secure = printer.secure();
        let outcome = match &secure {
            Ok(_) => Outcome::Ok,
            Err(Failure::OtherSerial(end)) => {
                let detail = if end.is_empty() {
                    "its certificate cannot be read".into()
                } else {
                    format!("its serial number ends in {end}")
                };
                Outcome::Failed { reason: "serial", detail }
            }
            Err(failure) => failed(failure),
        };
        done(StepName::Tls, outcome)?;

        let session = printer.log_in(secure.ok()?);
        let outcome = match &session {
            Ok(_) => Outcome::Ok,
            Err(Failure::TurnedDown(why)) => {
                let why = format!("the printer turned down the login: {why}");
                failed(&Failure::TurnedDown(why))
            }
            Err(failure) => failed(failure),
        };
        done(StepName::Login, outcome)?;

        let outcome = match printer.first_message(session.ok()?) {
            Ok(true) => Outcome::Ok,
            Ok(false) => {
                Outcome::Failed { reason: "silent", detail: "no message under this serial number".into() }
            }
            Err(failure) => failed(&failure),
        };
        done(StepName::FirstMessage, outcome)?;
        done(
            StepName::FilePort,
            printer.file_port().map_or_else(|failure| failed(&failure), |()| Outcome::Ok),
        )
    })();
    for name in StepName::ALL {
        if !steps.iter().any(|step| step.name == name) {
            steps.push(Step { name, outcome: Outcome::NotReached, took_ms: 0 });
        }
    }
    steps
}

struct RealPrinter<'a> {
    place: &'a Place,
    waits: Waits,
}

impl Printer for RealPrinter<'_> {
    type Secure = Secure;
    type Session = Session;

    fn open(&self, port: PortName) -> Result<(), Failure> {
        let port = match port {
            PortName::Status => self.place.ports.status(),
            PortName::File => self.place.ports.file(),
        };
        reach(&self.place.host, port, &within(CONNECT_LIMIT_S)).map(drop)
    }

    fn secure(&self) -> Result<Secure, Failure> {
        secure(self.place, CONNECT_LIMIT_S)
    }

    fn log_in(&self, secure: Secure) -> Result<Session, Failure> {
        Session::log_in(secure, &self.place.access_code, &self.waits)
    }

    fn first_message(&self, session: Session) -> Result<bool, Failure> {
        first_message(&session, &self.place.serial, FIRST_MESSAGE_WAIT_S)
    }

    fn file_port(&self) -> Result<(), Failure> {
        file_port::try_it(self.place, LOGIN_LIMIT_S)
    }
}

/// The status port's secure connection, the serial check passed.
fn secure(place: &Place, limit_s: f64) -> Result<Secure, Failure> {
    let left = within(limit_s);
    let tcp = reach(&place.host, place.ports.status(), &left)?;
    Tls::default().secure(tcp, &place.host, &place.serial, &left)
}

/// Whether the printer takes the access code: one login on its status port, ended at once. For
/// trying a new code.
pub fn try_access_code(place: &Place) -> Result<(), Failure> {
    if place.is_prusa() {
        return prusalink::log_in(place);
    }
    let secure = secure(place, LOGIN_LIMIT_S)?;
    let session = Session::log_in(secure, &place.access_code, &Waits::default())?;
    session.end();
    Ok(())
}

/// Ask for a whole report under the serial number, and whether any message came. Then the
/// connection is ended.
fn first_message(session: &Session, serial: &str, wait_s: f64) -> Result<bool, Failure> {
    let heard = (|| {
        // They stand for other topics.
        if serial.contains(['#', '+']) {
            return Err(Failure::TurnedDown("Invalid subscription filter.".into()));
        }
        let topic = values::report_topic(serial);
        session.subscribe(&topic)?;
        let question = python_json::text(&values::whole_report_question_of_a_check());
        let asked = session.publish(&values::request_topic(serial), &question, 0);
        Ok(asked == Sent::Left && session.message(&topic, Some(&within(wait_s))).is_ok())
    })();
    session.end();
    heard
}

/// The check of a printer to be added, before it is held.
pub struct PrinterCheck {
    pub waits: Waits,
    /// The most until the certificate is read.
    pub certificate_s: f64,
    /// The most until the first message after the login.
    pub first_status_s: f64,
}

impl PrinterCheck {
    pub fn new(timing: &Timing) -> Self {
        Self {
            waits: Waits::default(),
            certificate_s: timing.serial_check_seconds,
            first_status_s: timing.first_status_seconds,
        }
    }
}

impl CheckPrinter for PrinterCheck {
    fn check(&self, place: &Place) -> Checked {
        let secure = match secure(place, self.certificate_s) {
            Ok(secure) => secure,
            // One that names a serial number is another printer, and one that names none is no printer.
            Err(Failure::OtherSerial(end)) if !end.is_empty() => return Checked::AddressOtherSerial,
            Err(_) => return Checked::AddressSilent,
        };
        let session = match Session::log_in(secure, &place.access_code, &self.waits) {
            Ok(session) => session,
            Err(Failure::AccessCode(_)) => return Checked::Rejected,
            Err(_) => return Checked::NotAccepting,
        };
        match first_message(&session, &place.serial, self.first_status_s) {
            Ok(true) => Checked::Applied,
            _ => Checked::NotAccepting,
        }
    }

    fn check_prusa(&self, place: &Place, any_model: bool) -> PrusaCheck {
        prusalink::check(place, self.waits, any_model)
    }
}

#[cfg(test)]
mod tests {
    use std::cell::RefCell;
    use std::io::{self, ErrorKind};
    use std::sync::Arc;

    use super::*;
    use crate::fakes::FakeClock;
    use crate::ports::Ports;

    const IN_THE_WAY: &str = "macOS is keeping the printer connector from reaching the printer.";
    const CODE: &str = "73915820";

    fn place() -> Place {
        let ports = Ports::default();
        Place {
            host: "192.0.2.1".into(),
            ports,
            serial: "S1".into(),
            access_code: CODE.into(),
            username: None,
        }
    }

    /// Fails at one piece, and moves the clock by what each took.
    struct FakePrinter {
        clock: Arc<FakeClock>,
        fails: RefCell<Option<(&'static str, Failure)>>,
        heard: bool,
        calls: RefCell<Vec<&'static str>>,
    }

    impl FakePrinter {
        fn call(&self, piece: &'static str, took_s: f64) -> Result<(), Failure> {
            self.calls.borrow_mut().push(piece);
            self.clock.advance(took_s);
            let fails = self.fails.borrow_mut().take_if(|(own, _)| *own == piece);
            fails.map_or(Ok(()), |(_, failure)| Err(failure))
        }
    }

    impl Printer for FakePrinter {
        type Secure = ();
        type Session = ();

        fn open(&self, port: PortName) -> Result<(), Failure> {
            self.call(if port == PortName::Status { "status port" } else { "file port" }, 0.01)
        }

        fn secure(&self) -> Result<(), Failure> {
            self.call("secure", 0.25)
        }

        fn log_in(&self, (): ()) -> Result<(), Failure> {
            self.call("login", 0.3)
        }

        fn first_message(&self, (): ()) -> Result<bool, Failure> {
            self.call("message", 0.4).map(|()| self.heard)
        }

        fn file_port(&self) -> Result<(), Failure> {
            self.call("listing", 0.5)
        }
    }

    struct Found {
        steps: Vec<Step>,
        calls: Vec<&'static str>,
        /// The port the system was asked of.
        asked: Option<u16>,
    }

    fn run(fails: Option<(&'static str, Failure)>, heard: bool, finds: bool, reach_only: bool) -> Found {
        let (clock, asked) = (FakeClock::new(), RefCell::new(None));
        let printer =
            FakePrinter { clock: clock.clone(), fails: fails.into(), heard, calls: RefCell::default() };
        let in_the_way = |_: &Failure, _: &str, port: u16| {
            *asked.borrow_mut() = Some(port);
            finds.then(|| IN_THE_WAY.to_owned())
        };
        let steps = steps(&printer, &place(), &in_the_way, &*clock, reach_only);
        Found { steps, calls: printer.calls.into_inner(), asked: asked.into_inner() }
    }

    /// The failure's step, reason, and sentence, once the steps before and after it are as they
    /// must be.
    fn failing(piece: &'static str, failure: Failure) -> (StepName, &'static str, String) {
        let found = run(Some((piece, failure)), true, false, false);
        let failure = the_failure(&found.steps).expect("a failure");
        let at = found.steps.iter().position(|step| step == failure).unwrap();
        for (index, step) in found.steps.iter().enumerate() {
            // Asked after the ports failed.
            let expected = if index < at || step.name == StepName::System { "ok" } else { "not_reached" };
            assert!(index == at || step.words().0 == expected, "{step:?}");
        }
        (failure.name, failure.words().1.unwrap(), sentence(failure, "`status`").unwrap())
    }

    fn io(kind: ErrorKind) -> Failure {
        io::Error::from(kind).into()
    }

    #[test]
    fn all_six_pass_in_order_each_with_its_time() {
        let found = run(None, true, false, false);
        let order: Vec<_> = found.steps.iter().map(|step| (step.name, step.took_ms)).collect();
        let times = [20, 0, 250, 300, 400, 500];
        assert_eq!(order, StepName::ALL.into_iter().zip(times).collect::<Vec<_>>());
        assert_eq!(found.calls, ["status port", "file port", "secure", "login", "message", "listing"]);
        assert!(the_failure(&found.steps).is_none() && found.asked.is_none());
        assert!(found.steps.iter().all(|step| sentence(step, "").is_none()));
    }

    #[test]
    fn each_step_that_fails_first_is_said_in_its_own_words() {
        let (name, reason, said) = failing("file port", io(ErrorKind::ConnectionRefused));
        assert_eq!((name, reason), (StepName::Ports, "refused"));
        assert!(said.contains("cannot reach the printer at that address") && said.contains("port 990"));

        let (name, reason, said) = failing("secure", Failure::Tls("no version in common".into()));
        assert_eq!((name, reason), (StepName::Tls, "tls"));
        assert_eq!(said, "The secure connection to the printer failed: no version in common.");

        let (name, reason, said) = failing("secure", Failure::OtherSerial("4F2A".into()));
        assert_eq!((name, reason), (StepName::Tls, "serial"));
        assert!(said.contains("not the printer with that serial number: its serial number ends in 4F2A."));
        let (.., said) = failing("secure", Failure::OtherSerial(String::new()));
        assert!(said.contains("its certificate cannot be read"));

        let (name, reason, said) = failing("login", Failure::AccessCode(format!("no {CODE}")));
        assert_eq!((name, reason), (StepName::Login, "access_code"));
        assert!(said.contains("refused the access code") && said.contains("press Change"));

        let (name, reason, said) =
            failing("message", Failure::TurnedDown("Invalid subscription filter.".into()));
        assert_eq!((name, reason), (StepName::FirstMessage, "other"));
        assert!(said.contains("check the serial number"));

        let (name, reason, said) = failing("listing", Failure::AccessCode(format!("530 not {CODE}")));
        assert_eq!((name, reason), (StepName::FilePort, "access_code"));
        assert!(said.contains("file port refused the same login") && said.contains("(530 not <secret>)"));
    }

    #[test]
    fn a_login_that_failed_otherwise_does_not_blame_the_access_code() {
        let (name, reason, said) = failing("login", io(ErrorKind::TimedOut));
        assert_eq!((name, reason), (StepName::Login, "timeout"));
        assert!(said.contains("did not complete the login") && said.contains("Run `status` again"));
        let (_, reason, said) = failing("login", Failure::TurnedDown("Server unavailable".into()));
        assert_eq!(reason, "other");
        assert!(said.contains("(the printer turned down the login: Server unavailable)"));
    }

    #[test]
    fn a_printer_that_says_nothing_is_the_first_messages_failure() {
        let found = run(None, false, false, false);
        let failure = the_failure(&found.steps).unwrap();
        assert_eq!((failure.name, failure.words()), (StepName::FirstMessage, ("failed", Some("silent"))));
        assert!(!found.calls.contains(&"listing"));
    }

    #[test]
    fn the_system_is_asked_when_the_ports_failed_and_says_its_own_sentence() {
        let found = run(Some(("status port", io(ErrorKind::HostUnreachable))), true, true, true);
        let failure = the_failure(&found.steps).unwrap();
        assert_eq!((failure.name, failure.words().1), (StepName::System, Some("in_the_way")));
        assert_eq!((sentence(failure, "").as_deref(), found.asked), (Some(IN_THE_WAY), Some(8883)));
        assert_eq!(found.steps[0].words(), ("failed", Some("no_route")));
        // Not when another step failed, nor for an address that is none.
        assert!(run(Some(("secure", Failure::Tls("x".into()))), true, true, false).asked.is_none());
        let found = run(Some(("status port", Failure::Name("x".into()))), true, true, false);
        assert!(found.asked.is_none() && the_failure(&found.steps).unwrap().name == StepName::Ports);
        assert_eq!(found.steps[1].outcome, Outcome::NotReached);
    }

    #[test]
    fn reach_only_needs_neither_the_serial_number_nor_the_access_code() {
        let found = run(None, true, false, true);
        assert_eq!(found.calls, ["status port", "file port"]);
        assert!(the_failure(&found.steps).is_none());
        assert!(found.steps[2..].iter().all(|step| step.outcome == Outcome::NotReached));
    }
}
