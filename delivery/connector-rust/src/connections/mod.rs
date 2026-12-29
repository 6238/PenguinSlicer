//! The connections to a printer: its status port, its file port and, for `camera_reader.rs`, its
//! camera. Each is a `secure::Secure`, which exists only once the device's certificate has named the
//! printer's serial number, so the access code goes to no other device.

pub mod announcements;
pub mod certificate;
pub mod file_port;
pub mod port;
pub mod prusalink;
pub mod prusalink_http;
pub mod secure;
pub mod status_port;

use std::fmt;
use std::io;
use std::net::{TcpStream, ToSocketAddrs};
use std::sync::{Mutex, PoisonError};
use std::time::{Duration, Instant};

use crate::faults::told;
use crate::limits::limit;
use crate::ports::{ConnectReason, Hear, PortName, PrinterEvent};
use crate::printer_values as values;
use crate::system::OnFault;
use crate::timing::Timing;
use secure::Secure;

/// CHOICE, the connection check's as well: the longest a login may take to be answered.
pub const LOGIN_LIMIT_S: f64 = 10.0;
/// The most characters of a printer's or a system's words in one line.
const MOST_WORDS: usize = 200;

/// How long each thing may take, in seconds. A person's connector runs at the defaults.
#[derive(Clone, Copy, Debug)]
pub struct Waits {
    /// To reach the status port and make its connection secure.
    pub connect_s: f64,
    pub login_s: f64,
    /// For a Prusa's PrusaLink to answer a request.
    pub answer_s: f64,
    /// Between two looks at a Prusa's PrusaLink, and while a print of ours goes on there.
    pub look_s: f64,
    pub look_printing_s: f64,
    /// The silence after which the status port is asked whether it is there, and then the time
    /// it has to answer.
    pub keep_alive_s: f64,
    /// For a command to leave.
    pub publish_s: f64,
    /// For the printer to say that it has a command, counted from its sending too.
    pub taken_s: f64,
    /// For the file port to move a byte.
    pub file_silence_s: f64,
    /// The real length of a second of the wait before the next try to connect. The wait told
    /// (`next_try_s`) does not change with it.
    pub reconnect_second_s: f64,
}

impl Waits {
    pub fn new(timing: &Timing) -> Self {
        let (look_s, look_printing_s) = (timing.prusa_look_seconds, timing.prusa_printing_look_seconds);
        Self { look_s, look_printing_s, ..Self::default() }
    }
}

impl Default for Waits {
    fn default() -> Self {
        Self {
            connect_s: values::CONNECT_LIMIT_S,
            login_s: LOGIN_LIMIT_S,
            answer_s: LOGIN_LIMIT_S,
            look_s: Timing::default().prusa_look_seconds,
            look_printing_s: Timing::default().prusa_printing_look_seconds,
            keep_alive_s: values::KEEP_ALIVE_S.into(),
            publish_s: values::PUBLISH_LIMIT_S,
            taken_s: values::PUBLISH_LIMIT_S,
            file_silence_s: values::FILE_PORT_SILENCE_S,
            reconnect_second_s: 1.0,
        }
    }
}

/// Why a connection to a printer failed. Its text holds no access code and, of a serial number, the
/// last four characters.
#[derive(Debug)]
pub enum Failure {
    /// The address is no address, or a name nobody knows.
    Name(String),
    Io(io::Error),
    /// The secure connection.
    Tls(String),
    /// The device is another than the printer. The last four characters of the serial number its
    /// certificate names, `""` when it names none.
    OtherSerial(String),
    /// The printer refused the access code.
    AccessCode(String),
    /// It answered the login, or a request, with another no.
    TurnedDown(String),
    /// What answers at a Prusa's address is not PrusaLink.
    NotPrusaLink(String),
    /// PrusaLink at that address tells of another printer: the last four characters of its serial number.
    OtherPrusa(String),
}

impl Failure {
    pub fn reason(&self) -> ConnectReason {
        use io::ErrorKind as Kind;
        match self {
            Self::Name(_) => ConnectReason::Name,
            Self::Tls(_) | Self::OtherSerial(_) => ConnectReason::Tls,
            Self::AccessCode(_) => ConnectReason::AccessCode,
            Self::TurnedDown(_) | Self::NotPrusaLink(_) | Self::OtherPrusa(_) => ConnectReason::Other,
            Self::Io(error) => match error.kind() {
                Kind::TimedOut | Kind::WouldBlock => ConnectReason::Timeout,
                Kind::ConnectionRefused => ConnectReason::Refused,
                Kind::HostUnreachable | Kind::NetworkUnreachable => ConnectReason::NoRoute,
                _ if host_down(error) => ConnectReason::NoRoute,
                _ => ConnectReason::Other,
            },
        }
    }
}

impl fmt::Display for Failure {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            Self::Name(text)
            | Self::Tls(text)
            | Self::AccessCode(text)
            | Self::TurnedDown(text)
            | Self::NotPrusaLink(text) => f.write_str(text),
            Self::OtherPrusa(end) => {
                write!(f, "PrusaLink tells of another printer, whose serial number ends in {end}")
            }
            Self::Io(error) => f.write_str(&in_words(error)),
            Self::OtherSerial(end) => {
                f.write_str("the device's certificate names another serial number, ")?;
                if end.is_empty() {
                    f.write_str("that could not be read")?;
                } else {
                    write!(f, "ending in {end}")?;
                }
                f.write_str(", not the paired printer's")
            }
        }
    }
}

impl From<io::Error> for Failure {
    fn from(error: io::Error) -> Self {
        Self::Io(error)
    }
}

/// Linux, Mac and Windows: the host is down, for which the standard library has no kind.
fn host_down(error: &io::Error) -> bool {
    const HOST_DOWN: [i32; 3] = [112, 64, 10064];
    error.raw_os_error().is_some_and(|number| HOST_DOWN.contains(&number))
}

/// What ended or prevented a connection, the same on each system: each has its own words for it,
/// and Windows a paragraph of them. None for what has no such words here.
pub fn of_a_connection(error: &io::Error) -> Option<&'static str> {
    use io::ErrorKind as Kind;
    Some(match error.kind() {
        Kind::TimedOut | Kind::WouldBlock => "timed out",
        Kind::ConnectionRefused => "the connection was refused",
        // Which of them the same end of a connection gives depends on the system.
        Kind::ConnectionReset | Kind::ConnectionAborted | Kind::BrokenPipe => "the connection was broken off",
        Kind::HostUnreachable | Kind::NetworkUnreachable => "no route to the address",
        _ if host_down(error) => "no route to the address",
        _ => return None,
    })
}

/// A connection's error for a log line and a sentence. One of the connector's own keeps its text.
pub fn in_words(error: &io::Error) -> String {
    match of_a_connection(error) {
        Some(said) if error.get_ref().is_none() => said.into(),
        _ => one_line(error),
    }
}

/// The first line of a text, at a length a log line bears.
pub fn one_line(text: impl fmt::Display) -> String {
    text.to_string().lines().next().unwrap_or_default().chars().take(MOST_WORDS).collect()
}

/// A device's words without the access code, which it might say back.
pub fn without(text: &str, access_code: &str) -> String {
    if access_code.is_empty() { text.to_owned() } else { text.replace(access_code, "<secret>") }
}

/// The time left for something, asked before each wait of it: an error once there is none, or once
/// it is to end for another reason.
pub type Left<'a> = &'a dyn Fn() -> io::Result<Duration>;

/// `seconds` from now on, in all.
pub fn within(seconds: f64) -> impl Fn() -> io::Result<Duration> {
    let end = Instant::now() + limit(seconds);
    move || some(end.saturating_duration_since(Instant::now()))
}

/// `seconds` for each wait, however many there are.
pub fn each(seconds: f64) -> impl Fn() -> io::Result<Duration> {
    move || some(limit(seconds))
}

fn some(left: Duration) -> io::Result<Duration> {
    if left.is_zero() { Err(io::Error::new(io::ErrorKind::TimedOut, "timed out")) } else { Ok(left) }
}

/// Not in the system's words, which differ.
fn nowhere() -> Failure {
    Failure::Name("the address leads nowhere".into())
}

/// A plain connection to `port` of `host`.
pub fn reach(host: &str, port: u16, left: Left) -> Result<TcpStream, Failure> {
    // Some systems ask the network for such a name, and others refuse it.
    if host.is_empty() || host.contains("..") {
        return Err(Failure::Name("the address has an empty part".into()));
    }
    let places = (host, port).to_socket_addrs().map_err(|_| nowhere())?;
    let mut failure = nowhere();
    for place in places {
        match left().and_then(|left| TcpStream::connect_timeout(&place, left)) {
            Ok(tcp) => {
                // What is sent goes at once. It works without, a little later.
                let _ = tcp.set_nodelay(true);
                return Ok(tcp);
            }
            Err(error) => failure = error.into(),
        }
    }
    Err(failure)
}

/// Where the events of one `connect` go, until it is closed.
pub struct Heard {
    hear: Hear,
    on_fault: OnFault,
    /// Held while the hearer hears, so that closing waits for it.
    open: Mutex<bool>,
}

impl Heard {
    pub fn new(hear: Hear, on_fault: OnFault) -> Self {
        Self { hear, on_fault, open: Mutex::new(true) }
    }

    /// One event at a time. A fault of the hearer is told, and ends nothing.
    pub fn say(&self, event: PrinterEvent) {
        let open = self.open.lock().unwrap_or_else(PoisonError::into_inner);
        if *open {
            self.caught(|| (self.hear)(event));
        }
    }

    /// Do a piece of the connection's own work; a panic in it is told, and None.
    pub fn caught<T>(&self, work: impl FnOnce() -> T) -> Option<T> {
        told("printer", &self.on_fault, work)
    }

    /// Nothing is heard once this returns.
    pub fn close(&self) {
        *self.open.lock().unwrap_or_else(PoisonError::into_inner) = false;
    }

    /// What the serial check found on `port`.
    pub fn checked(&self, port: PortName, checked: &Result<Secure, Failure>) {
        match checked {
            Ok(secure) => {
                let own = secure.certificate();
                self.say(PrinterEvent::Certificate {
                    port,
                    common_name: own.common_name.clone(),
                    issuer: own.issuer.clone(),
                    key_digest: own.key_digest.clone(),
                });
                self.say(PrinterEvent::SecureForm { port, form: secure.form().clone() });
            }
            Err(Failure::OtherSerial(end)) => {
                self.say(PrinterEvent::OtherSerial { port, serial_end: end.clone() });
            }
            Err(_) => {}
        }
    }
}

#[cfg(test)]
mod tests {
    use std::sync::Arc;

    use super::*;

    #[test]
    fn each_failure_has_its_word() {
        use io::ErrorKind as Kind;
        let of = |kind: Kind| Failure::from(io::Error::from(kind)).reason().word();
        let kinds = [Kind::WouldBlock, Kind::TimedOut, Kind::ConnectionRefused, Kind::HostUnreachable];
        assert_eq!(kinds.map(of), ["timeout", "timeout", "refused", "no_route"]);
        assert_eq!([Kind::NetworkUnreachable, Kind::ConnectionReset].map(of), ["no_route", "other"]);
        let others = [
            Failure::Tls("x".into()),
            Failure::OtherSerial("4F2A".into()),
            Failure::AccessCode("x".into()),
            Failure::TurnedDown("x".into()),
        ];
        assert_eq!(others.map(|one| one.reason().word()), ["tls", "tls", "access_code", "other"]);
    }

    /// By the numbers of the system the test runs on, and by the kinds all systems share.
    #[test]
    fn each_system_says_the_same_of_a_connection() {
        use io::ErrorKind as Kind;
        // Refused, reset, aborted, host unreachable, network unreachable, timed out, would block,
        // host down.
        let numbers = if cfg!(windows) {
            [10061, 10054, 10053, 10065, 10051, 10060, 10035, 10064]
        } else if cfg!(target_os = "macos") {
            [61, 54, 53, 65, 51, 60, 35, 64]
        } else {
            [111, 104, 103, 113, 101, 110, 11, 112]
        };
        let (refused, broken) = ("the connection was refused", "the connection was broken off");
        let (no_route, late) = ("no route to the address", "timed out");
        let said = |error: io::Error| Failure::from(error).to_string();
        assert_eq!(
            numbers.map(|number| said(io::Error::from_raw_os_error(number))),
            [refused, broken, broken, no_route, no_route, late, late, no_route]
        );
        let kinds = [
            Kind::ConnectionRefused,
            Kind::ConnectionReset,
            Kind::ConnectionAborted,
            Kind::BrokenPipe,
            Kind::HostUnreachable,
            Kind::NetworkUnreachable,
            Kind::TimedOut,
            Kind::WouldBlock,
        ];
        assert_eq!(
            kinds.map(|kind| said(kind.into())),
            [refused, broken, broken, broken, no_route, no_route, late, late]
        );
        // The connector's own text says more.
        assert_eq!(said(io::Error::new(Kind::TimedOut, "no answer to the login")), "no answer to the login");
    }

    #[test]
    fn an_address_that_is_none_is_the_names_failure() {
        for host in ["192.168.1..5", ""] {
            assert_eq!(reach(host, 1, &within(1.0)).unwrap_err().reason(), ConnectReason::Name);
        }
    }

    #[test]
    fn a_text_is_one_line_without_the_access_code() {
        assert_eq!(one_line("a\nb"), "a");
        assert_eq!(one_line("x".repeat(500)).len(), MOST_WORDS);
        assert_eq!(without("no 1234 here", "1234"), "no <secret> here");
        assert_eq!(without("abc", ""), "abc");
    }

    #[test]
    fn a_hearer_that_fails_ends_nothing_and_a_closed_one_hears_nothing() {
        let (tell, told) = std::sync::mpsc::channel();
        let faults = tell.clone();
        let heard = Heard::new(
            Arc::new(move |event| match event {
                PrinterEvent::Attempting => panic!("a fault"),
                _ => tell.send("heard".to_owned()).unwrap(),
            }),
            Arc::new(move |_, said| faults.send(said.to_owned()).unwrap()),
        );
        heard.say(PrinterEvent::Attempting);
        heard.say(PrinterEvent::Message(vec![]));
        heard.close();
        heard.say(PrinterEvent::Message(vec![]));
        assert_eq!(told.try_iter().collect::<Vec<_>>(), ["a fault", "heard"]);
    }
}
