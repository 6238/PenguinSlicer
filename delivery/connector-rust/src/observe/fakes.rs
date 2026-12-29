//! A network for tests, which reaches nothing. Each look moves the clock by what it would take, as the
//! Python tests' `FakeNetwork` does.

use std::collections::BTreeMap;
use std::io::ErrorKind;
use std::net::IpAddr;
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use super::Network;
use crate::connections::Failure;
use crate::connections::certificate::{self, Certificate};
use crate::fakes::FakeClock;
use crate::ports::Place;
use crate::system_check::System;

/// Two certificates made for the tests, which the Python connector's tests read too: the paired
/// printer's, and another's.
pub fn paired() -> Certificate {
    read(include_bytes!("../../../connector/tests/fixtures/certificates/serial-4f2a.der"))
}

pub fn another() -> Certificate {
    read(include_bytes!("../../../connector/tests/fixtures/certificates/serial-9c31.der"))
}

fn read(der: &[u8]) -> Certificate {
    certificate::read(der).expect("a certificate").0
}

/// What is at an address where something is.
#[derive(Clone)]
pub enum There {
    /// A device whose ports open and that shows this.
    Shows(Certificate),
    Refuses,
    NoRoute,
}

/// What came of an access code's try.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Login {
    Accepted,
    Refused,
    Silent,
    /// What answers is no PrusaLink, or that of another printer.
    NotPrusaLink,
    OtherPrusa,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Look {
    Port(String, u16),
    Certificate(String, u16),
    Tool(Vec<String>),
    /// An address and an access code sent there.
    Login(String, String),
}

type Prints = dyn Fn(&[String]) -> Option<String> + Send + Sync;

pub struct Around {
    pub system: System,
    pub own: Option<IpAddr>,
    /// Nothing is at an address that is not named.
    pub devices: BTreeMap<String, There>,
    /// What a tool prints.
    pub prints: Arc<Prints>,
    pub system_opens: bool,
    pub login: Login,
}

pub struct FakeNetwork {
    clock: Arc<FakeClock>,
    around: Mutex<Around>,
    looks: Mutex<Vec<Look>>,
}

impl FakeNetwork {
    /// A Linux at 192.168.1.23 whose tools print nothing, with no device.
    pub fn new(clock: &Arc<FakeClock>) -> Arc<Self> {
        let around = Around {
            system: System::Linux,
            own: Some([192, 168, 1, 23].into()),
            devices: BTreeMap::new(),
            prints: Arc::new(|_| None),
            system_opens: false,
            login: Login::Accepted,
        };
        Arc::new(Self { clock: clock.clone(), around: Mutex::new(around), looks: Mutex::default() })
    }

    /// The network, to be changed.
    pub fn around(&self) -> MutexGuard<'_, Around> {
        self.around.lock().unwrap_or_else(PoisonError::into_inner)
    }

    pub fn put(&self, address: &str, there: There) {
        self.around().devices.insert(address.to_owned(), there);
    }

    pub fn prints(&self, prints: impl Fn(&[String]) -> Option<String> + Send + Sync + 'static) {
        self.around().prints = Arc::new(prints);
    }

    /// Every look since this was last asked, in order.
    pub fn looks(&self) -> Vec<Look> {
        std::mem::take(&mut *self.looks.lock().unwrap_or_else(PoisonError::into_inner))
    }

    fn look(&self, look: Look) {
        self.looks.lock().unwrap_or_else(PoisonError::into_inner).push(look);
    }

    fn at(&self, host: &str) -> Option<There> {
        self.around().devices.get(host).cloned()
    }

    /// The certificate there, and the seconds until it is known.
    fn shown(&self, host: &str, port: u16, limit_s: f64) -> (Option<Certificate>, f64) {
        self.look(Look::Certificate(host.to_owned(), port));
        match self.at(host) {
            None => (None, limit_s),
            Some(There::Shows(own)) => (Some(own), 0.01),
            Some(_) => (None, 0.01),
        }
    }
}

impl Network for FakeNetwork {
    fn system(&self) -> System {
        self.around().system
    }

    fn open(&self, host: &str, port: u16, limit_s: f64) -> Result<(), Failure> {
        self.look(Look::Port(host.to_owned(), port));
        let there = self.at(host);
        self.clock.advance(if there.is_none() { limit_s } else { 0.002 });
        match there {
            Some(There::Shows(_)) => Ok(()),
            Some(There::Refuses) => Err(ErrorKind::ConnectionRefused),
            Some(There::NoRoute) => Err(ErrorKind::HostUnreachable),
            None => Err(ErrorKind::TimedOut),
        }
        .map_err(|kind| Failure::Io(kind.into()))
    }

    fn run(&self, argv: &[String], _: f64) -> Option<String> {
        self.look(Look::Tool(argv.to_vec()));
        let prints = self.around().prints.clone();
        let output = prints(argv);
        if argv[0] == "ping" {
            let came = |output: &String| output.contains("bytes from") || output.contains("TTL=");
            self.clock.advance(if output.as_ref().is_some_and(came) { 0.003 } else { 2.0 });
        }
        output
    }

    fn own_address(&self, _: &str) -> Option<IpAddr> {
        self.around().own
    }

    fn system_opens(&self, _: &str, _: u16) -> bool {
        self.around().system_opens
    }

    fn certificate(&self, host: &str, port: u16, limit_s: f64) -> Option<Certificate> {
        let (shown, took_s) = self.shown(host, port, limit_s);
        self.clock.advance(took_s);
        shown
    }

    fn certificates(&self, hosts: &[String], port: u16, limit_s: f64) -> Vec<Option<Certificate>> {
        let (shown, took_s): (_, Vec<f64>) = hosts.iter().map(|host| self.shown(host, port, limit_s)).unzip();
        // Looked at together, they take as long as the slowest.
        self.clock.advance(took_s.into_iter().fold(0.0, f64::max));
        shown
    }

    fn log_in(&self, place: &Place) -> Result<(), Failure> {
        self.look(Look::Login(place.host.clone(), place.access_code.clone()));
        match self.around().login {
            Login::Accepted => Ok(()),
            Login::Refused => Err(Failure::AccessCode(format!("Not authorized ({})", place.access_code))),
            Login::Silent => Err(Failure::Io(ErrorKind::TimedOut.into())),
            Login::NotPrusaLink => Err(Failure::NotPrusaLink("a page".into())),
            Login::OtherPrusa => Err(Failure::OtherPrusa("9C31".into())),
        }
    }
}

/// What the tools of a system print, recorded: `ping_answered`, `ping_silent`, `neighbours`, `network`
/// and `route`.
pub fn recorded(system: System, name: &str) -> String {
    let folder = match system {
        System::Windows => "Windows",
        System::Mac => "macOS",
        _ => "Linux",
    };
    let tools = concat!(env!("CARGO_MANIFEST_DIR"), "/../connector/tests/fixtures/tools");
    let path = format!("{tools}/{folder}/{name}.txt");
    std::fs::read_to_string(&path).unwrap_or_else(|error| panic!("{path}: {error}"))
}

/// The recorded outputs as a system's tools give them, `ping` the one named.
pub fn tools(system: System, ping: &'static str) -> impl Fn(&[String]) -> Option<String> + Send + Sync {
    move |argv| {
        let words: Vec<&str> = argv.iter().map(String::as_str).collect();
        Some(recorded(
            system,
            match words[..] {
                ["ping", ..] => ping,
                ["netsh" | "arp", ..] | ["ip", "neigh", ..] => "neighbours",
                ["ipconfig" | "ifconfig", ..] | ["ip", "-o", ..] => "network",
                ["route" | "netstat", ..] | ["ip", "route", ..] => "route",
                _ => panic!("no such tool: {words:?}"),
            },
        ))
    }
}
