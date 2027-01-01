//! What the run loop needs from outside itself, as interfaces
//! (docs/plans/2026-12-23-rust-connector-port-plan.md, "The interfaces, fixed first"). The
//! released program and the test build each give their own; `fakes.rs` holds one of each for
//! tests.
//!
//! **No lock is held while one of these is called,** but for `Clock`'s readings, `Tell` and
//! `Chance`. In the test build a call asks the harness a question, and the harness may run a
//! whole pass of the main loop before it answers, on the same thread. The one exception is the
//! lock that keeps two sync answers apart, which stays held across `ask_report`, `Command::Stop`
//! and `Command::AnswerWarning`.

use std::fmt;
use std::io;
use std::path::Path;
use std::sync::{Arc, Condvar, Mutex, PoisonError};
use std::time::Duration;

use serde_json::{Map, Value, json};

use crate::printer_values::{FILE_PORT, STATUS_PORT};
use crate::python_json;

// -- time -------------------------------------------------------------------------------------

/// The connector is stopping: asked once, by Ctrl-C or `close`, and never taken back. Clones are
/// the same one.
#[derive(Clone, Default)]
pub struct Stop(Arc<(Mutex<bool>, Condvar)>);

impl Stop {
    /// Ask everything to end. Each `wait` in hand ends now, and each later one at once.
    pub fn ask(&self) {
        *self.0.0.lock().unwrap_or_else(PoisonError::into_inner) = true;
        self.0.1.notify_all();
    }

    pub fn asked(&self) -> bool {
        *self.0.0.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// Wait for `seconds` of real time, or until asked. True when asked. For `Clock`'s real
    /// implementation and for real connections; everything else waits by `Clock::sleep`.
    pub fn wait(&self, seconds: f64) -> bool {
        let asked = self.0.0.lock().unwrap_or_else(PoisonError::into_inner);
        let (asked, _) = self
            .0
            .1
            .wait_timeout_while(asked, length(seconds), |asked| !*asked)
            .unwrap_or_else(PoisonError::into_inner);
        *asked
    }
}

/// `seconds` as a length of time: nothing for a number below zero or none at all.
pub fn length(seconds: f64) -> Duration {
    Duration::try_from_secs_f64(seconds).unwrap_or_default()
}

pub trait Clock: Send + Sync {
    /// Seconds that only go forward, from a start of no meaning.
    fn now(&self) -> f64;
    /// Seconds since 1970, on the computer's clock.
    fn wall(&self) -> f64;
    /// Wait. A stop ends it early, so whoever waits looks at `Stop` afterwards.
    fn sleep(&self, seconds: f64);
    /// Wait even while stopping: for the light, which is put back then too.
    fn pause(&self, seconds: f64);

    /// `now`, or the computer's clock that also goes on while it sleeps, where `now` stands still.
    fn counting(&self) -> f64 {
        self.now()
    }

    /// This moment, for `since` alone.
    fn moment(&self) -> Moment {
        Moment { now: self.now(), counting: self.counting(), wall: self.wall() }
    }

    /// The seconds since `moment`, a sleep of the computer included: the longest that any of the three
    /// clocks shows. Whatever a command to the printer rests on is aged by this, never by `now` alone.
    ///
    /// The wall clock counts only once it is more than `WALL_STEP_S` ahead: a time server's correction is
    /// no time that went by, and a wall clock put back hides nothing that the other two show.
    fn since(&self, moment: Moment) -> f64 {
        let own = self.now() - moment.now;
        let wall = self.wall() - moment.wall;
        own.max(self.counting() - moment.counting).max(if wall - own > WALL_STEP_S { wall } else { own })
    }
}

/// The wall clock ahead of `now` by at most this much is a correction, not a sleep.
pub const WALL_STEP_S: f64 = 5.0;

/// A moment on each of the three clocks.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Moment {
    now: f64,
    counting: f64,
    wall: f64,
}

// -- PenguinSlicer ----------------------------------------------------------------------------

/// One request to PenguinSlicer. The address it goes to is the implementation's own.
#[derive(Clone, Debug, PartialEq)]
pub struct Request {
    pub method: &'static str,
    /// With its query.
    pub path: String,
    /// All but `Content-Type` and `Content-Length`, which go with the body.
    pub headers: Vec<(String, String)>,
    pub body: Option<Value>,
    /// The longest wait for the connection, and then for each piece of the answer.
    pub timeout_s: f64,
    /// The answer is a file, which may take as long as its bytes come. Any other request has an end
    /// (`whole_s`).
    pub file: bool,
}

/// The bytes a second of the slowest line a request is sent on.
const SLOWEST_LINE: f64 = 16_384.0;

impl Request {
    /// The longest the whole request may take, from finding the host to the answer's last byte, or an
    /// answer that comes a byte at a time would never end. It is the request's one wait, and the time
    /// its body takes on a slow line: a report may be of a megabyte. None for a file, whose fetch a
    /// cancel and a stop end between two pieces.
    pub fn whole_s(&self, body_bytes: usize) -> Option<f64> {
        (!self.file).then_some(self.timeout_s + body_bytes as f64 / SLOWEST_LINE)
    }

    /// The body's text, exactly as it is sent: what a limit on size is measured on.
    pub fn body_text(&self) -> Option<String> {
        self.body.as_ref().map(python_json::text)
    }
}

/// How a request failed: one of the wire's seven words.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum NoAnswer {
    /// Refused.
    NoConnection,
    /// Reset by the other side.
    Reset,
    /// Closed before it answered, as a PenguinSlicer that restarts does. The sentence for it is
    /// another than for `Reset`.
    Closed,
    NoName,
    NotSecure,
    ConnectTimeout,
    ReadTimeout,
}

impl NoAnswer {
    pub const ALL: [Self; 7] = [
        Self::NoConnection,
        Self::Reset,
        Self::Closed,
        Self::NoName,
        Self::NotSecure,
        Self::ConnectTimeout,
        Self::ReadTimeout,
    ];

    pub fn word(self) -> &'static str {
        match self {
            Self::NoConnection => "no_connection",
            Self::Reset => "reset",
            Self::Closed => "closed",
            Self::NoName => "no_name",
            Self::NotSecure => "not_secure",
            Self::ConnectTimeout => "connect_timeout",
            Self::ReadTimeout => "read_timeout",
        }
    }

    pub fn from_word(word: &str) -> Option<Self> {
        Self::ALL.into_iter().find(|one| one.word() == word)
    }
}

/// The pieces of an answer's body, in order. A piece that failed is the last. Dropping it ends
/// the reading, as a cancelled download does.
pub type Body = Box<dyn Iterator<Item = Result<Vec<u8>, NoAnswer>> + Send>;

pub struct Answer {
    pub status: u16,
    pub headers: Vec<(String, String)>,
    pub body: Body,
}

impl Answer {
    /// The first header of that name, whatever its case.
    pub fn header(&self, name: &str) -> Option<&str> {
        self.headers.iter().find(|(own, _)| own.eq_ignore_ascii_case(name)).map(|(_, value)| value.as_str())
    }
}

/// Requests to PenguinSlicer. Several threads send at once: the main loop, a held sync, a job,
/// the reports, a picture. A redirect is an answer like another, and is never followed.
pub trait Http: Send + Sync {
    fn send(&self, request: &Request) -> Result<Answer, NoAnswer>;
}

// -- the printer ------------------------------------------------------------------------------

/// The ports of a printer that are not its own (the simulated printer's).
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Ports {
    pub mqtt: Option<u16>,
    pub ftps: Option<u16>,
}

impl Ports {
    /// The status port.
    pub fn status(self) -> u16 {
        self.mqtt.unwrap_or(STATUS_PORT)
    }

    /// The file port.
    pub fn file(self) -> u16 {
        self.ftps.unwrap_or(FILE_PORT)
    }

    /// The wire's form, `{"mqtt", "ftps"}` with the ports given, or null for a printer's own.
    pub fn to_json(self) -> Value {
        let given = [("mqtt", self.mqtt), ("ftps", self.ftps)];
        let ports: Map<_, _> =
            given.into_iter().filter_map(|(name, port)| Some((name.to_owned(), port?.into()))).collect();
        if ports.is_empty() { Value::Null } else { ports.into() }
    }
}

/// Where a printer is and how to log in there. The serial number is what its certificate must
/// name before the access code is sent. `Debug` shows neither.
///
/// A Prusa has a username beside its password, which is `access_code`; `ports.mqtt` is the port of its
/// PrusaLink, and `serial` is what PrusaLink told when it was added.
#[derive(Clone, Default, PartialEq, Eq)]
pub struct Place {
    pub host: String,
    pub ports: Ports,
    pub serial: String,
    pub access_code: String,
    pub username: Option<String>,
}

impl Place {
    pub fn is_prusa(&self) -> bool {
        self.username.is_some()
    }
}

impl fmt::Debug for Place {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "Place({}, {:?})", self.host, self.ports)
    }
}

/// Why a try to connect failed, in the words of the report `printer_connect_failed`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ConnectReason {
    /// The printer refused the login (`printer_values::ACCESS_REFUSED`).
    AccessCode,
    Timeout,
    Refused,
    /// The secure connection, another serial number in the certificate included.
    Tls,
    Name,
    NoRoute,
    Other,
}

impl ConnectReason {
    pub fn word(self) -> &'static str {
        match self {
            Self::AccessCode => "access_code",
            Self::Timeout => "timeout",
            Self::Refused => "refused",
            Self::Tls => "tls",
            Self::Name => "name",
            Self::NoRoute => "no_route",
            Self::Other => "other",
        }
    }
}

/// Which of the printer's ports an event is about.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum PortName {
    Status,
    File,
}

impl PortName {
    pub fn word(self) -> &'static str {
        match self {
            Self::Status => "status",
            Self::File => "file",
        }
    }
}

/// What a connection to a printer says. Its time is the hearer's to take.
#[derive(Clone, Debug, PartialEq)]
pub enum PrinterEvent {
    /// A try to connect to the status port begins.
    Attempting,
    /// The try failed, or the printer refused the login. The next comes by itself.
    Failed { reason: ConnectReason, detail: String, next_try_s: Option<u64> },
    /// Logged in and subscribed.
    Connected { tls_version: Option<String> },
    /// A connection that stood has ended, not by `disconnect`. The next try comes by itself.
    Lost { detail: String },
    /// A message of the report topic, whole and as the printer sent it, JSON or not.
    Message(Vec<u8>),
    /// The serial check passed: what the certificate says. The names may hold the serial number.
    Certificate { port: PortName, common_name: String, issuer: String, key_digest: String },
    /// The serial check failed: the last four characters of the number read. On the status port
    /// `Failed` with `Tls` follows.
    OtherSerial { port: PortName, serial_end: String },
    /// The form of a connection whose serial check passed.
    SecureForm { port: PortName, form: SecureForm },
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SecureForm {
    pub tls_version: Option<String>,
    pub cipher: Option<String>,
    /// The certificate's X.509 version, 1 to 3.
    pub certificate_version: u8,
    pub key_type: String,
}

/// Where a connection's events go. The status port's come one at a time and in order, on a
/// thread of the connection's own. The file port's come on the thread that uploads or deletes.
/// In the test build they come on the thread that reads the wire. While it runs, the hearer may
/// call `ask_report` and `ask_model`, and nothing else of the port.
pub type Hear = Arc<dyn Fn(PrinterEvent) + Send + Sync>;

/// A filament source a start can name: a job's `print_from`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Source {
    External,
    /// An AMS slot, or the one slot of an AMS HT.
    Ams {
        unit: u8,
        slot: u8,
    },
}

/// Where the start message says the file is, by the printer's family (`start_address`).
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum StartAddress {
    /// The H2S's, and any printer's whose family is not known.
    #[default]
    Store,
    Sdcard,
}

/// What a user answered to a warning, in the contract's words.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum WarningAnswer {
    TryAgain,
    Ignore,
}

impl WarningAnswer {
    /// The contract's word, a sync answer's `answer`.
    pub fn word(self) -> &'static str {
        match self {
            Self::TryAgain => "try_again",
            Self::Ignore => "ignore",
        }
    }

    pub fn from_word(word: &str) -> Option<Self> {
        [Self::TryAgain, Self::Ignore].into_iter().find(|one| one.word() == word)
    }
}

/// The only things ever sent to a printer to act on. `printer_values::message` makes each into
/// its message. `sequence` is `PrinterLink`'s count, which it must know to read the printer's
/// replies; a start's is always the same.
#[derive(Clone, Debug, PartialEq)]
pub enum Command {
    /// `named` is the job's own `print_from`: None when it had none, which starts from the
    /// external spool. `build_plate` is the job's own, None meaning Textured PEI.
    Start {
        name: String,
        named: Option<Source>,
        build_plate: Option<String>,
        address: StartAddress,
    },
    Stop {
        sequence: u64,
    },
    /// `print_error` and `job_id` are of the report the answer rests on.
    AnswerWarning {
        answer: WarningAnswer,
        print_error: i64,
        job_id: String,
        sequence: u64,
    },
    Light {
        light: &'static str,
        on: bool,
        sequence: u64,
    },
}

/// What became of a command.
#[derive(Clone, Debug, PartialEq)]
pub enum Sent {
    /// Certainly nothing went: there was no connection.
    No,
    /// It left the computer. Nothing says that the printer took it.
    Left,
    /// It was handed over and may still go: it did not leave within
    /// `printer_values::PUBLISH_LIMIT_S`, or something failed on the way. Why, in one line.
    MayHaveLeft(String),
    /// A Prusa's PrusaLink answered it: the status, and its own words.
    Answered { ok: bool, status: u16, text: String },
}

impl Sent {
    /// It left. What a stop and a light count as sent.
    pub fn left(&self) -> bool {
        matches!(self, Self::Left | Self::Answered { .. })
    }

    /// It left or may have. What a start and a warning answer count as sent: neither is ever
    /// sent a second time.
    pub fn handed_over(&self) -> bool {
        *self != Self::No
    }
}

/// A file to send.
#[derive(Clone, Copy, Debug)]
pub struct Upload<'a> {
    pub file: &'a Path,
    pub name: &'a str,
    /// The folder of the printer's family, `""` or ending in `/`.
    pub folder: &'a str,
}

/// How an upload is followed. The port holds no lock of its own when it calls either.
pub struct Watching<'a> {
    /// The bytes sent and the bytes in all, as they go.
    pub progress: &'a dyn Fn(u64, u64),
    /// Asked before each block. True ends the upload.
    pub cancelled: &'a dyn Fn() -> bool,
}

/// What became of an upload, with what was seen on the way.
#[derive(Clone, Debug, PartialEq)]
pub struct Uploaded {
    pub outcome: Result<String, UploadError>,
    /// Of the data connection.
    pub tls_version: Option<String>,
    /// The printer's own line for the file in its listing.
    pub listing: Option<String>,
    pub spent: Spent,
}

impl Uploaded {
    /// One of which no more is known than what became of it.
    pub fn of(outcome: Result<String, UploadError>) -> Self {
        Self { outcome, tls_version: None, listing: None, spent: Spent::default() }
    }
}

/// Where the time of an upload went, in milliseconds. None for a part it did not come to, and of a Prusa's.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Spent {
    /// From the data connection to the last byte handed over.
    pub send_ms: Option<u64>,
    /// The end of the data connection's sending side.
    pub close_ms: Option<u64>,
    /// The wait for the printer's answer.
    pub answer_ms: Option<u64>,
    /// The listing, with the login of its own.
    pub listing_ms: Option<u64>,
}

/// An upload that worked gives its note for the log. The size the printer lists decides.
#[derive(Clone, Debug, PartialEq)]
pub enum UploadError {
    /// `cancelled` said so. A part of the file may be on the printer.
    Cancelled,
    /// The sentence, and the evidence behind it, which may be empty.
    Failed { sentence: String, detail: String },
}

/// What a printer answered to a file's removal.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Removal {
    Removed,
    NotOnPrinter,
    /// No answer, no connection, or an answer that says neither.
    Unconfirmed,
}

impl Removal {
    /// The word of the Python connector. The wire's `outcome` says `failed` for `Unconfirmed`.
    pub fn word(self) -> &'static str {
        match self {
            Self::Removed => "removed",
            Self::NotOnPrinter => "not_on_printer",
            Self::Unconfirmed => "unconfirmed",
        }
    }
}

/// One printer's connections. It keeps no picture of the printer and decides nothing: that is
/// `PrinterLink`'s, which stands above it.
pub trait PrinterPort: Send + Sync {
    /// Begin to connect to `place`, and go on by itself after each failure and each loss until
    /// `disconnect`. It returns at once; everything after it is an event. A second `connect` ends
    /// the first. `ask_report`, `upload`, `delete` and `send` go to the same place.
    fn connect(&self, place: &Place, hear: Hear);

    /// End the connection. Once it returns, no event of it comes any more; it waits at most for
    /// the hearer to be done with the one in hand, so it is called with no lock the hearer takes,
    /// and never by the hearer.
    fn disconnect(&self);

    /// Ask for a whole report (`printer_values::whole_report_question`), without waiting for it to
    /// leave. Nothing when not connected. The gap between two is `PrinterLink`'s.
    fn ask_report(&self);

    /// Ask for the printer's model (`printer_values::model_question`), in the same way. The test
    /// build asks nothing: the harness answers it after each `connected` by itself.
    fn ask_model(&self);

    /// Send a file, on this thread. Not connected is `Failed`.
    fn upload(&self, upload: &Upload, watching: &Watching) -> Uploaded;

    /// Remove a file, by its folder and name, and the printer's answer in one line.
    fn delete(&self, folder: &str, name: &str) -> (Removal, String);

    /// Send one command, once, and wait up to `printer_values::PUBLISH_LIMIT_S` for it to leave.
    /// A command that may have gone is never sent again, by a new connection either: any doubt is
    /// `MayHaveLeft`.
    fn send(&self, command: &Command) -> Sent;
}

/// What the check of a printer being added found, in the contract's words.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Checked {
    Applied,
    /// The access code was refused.
    Rejected,
    AddressSilent,
    AddressOtherSerial,
    /// The device is the printer, and gave no login or no status.
    NotAccepting,
    /// Something answered at a Prusa's address, not as PrusaLink does.
    NotPrusalink,
    /// PrusaLink is there, for a printer PenguinSlicer does not send to.
    OtherModel,
    /// PrusaLink is there, and has not read its printer's type and serial number.
    PrinterNotTold,
    /// A PrusaLink that takes no file by `PUT`.
    PrusalinkTooOld,
}

impl Checked {
    pub const ALL: [Self; 9] = [
        Self::Applied,
        Self::Rejected,
        Self::AddressSilent,
        Self::AddressOtherSerial,
        Self::NotAccepting,
        Self::NotPrusalink,
        Self::OtherModel,
        Self::PrinterNotTold,
        Self::PrusalinkTooOld,
    ];

    pub fn word(self) -> &'static str {
        match self {
            Self::Applied => "applied",
            Self::Rejected => "rejected",
            Self::AddressSilent => "address_silent",
            Self::AddressOtherSerial => "address_other_serial",
            Self::NotAccepting => "not_accepting",
            Self::NotPrusalink => "not_prusalink",
            Self::OtherModel => "other_model",
            Self::PrinterNotTold => "printer_not_told",
            Self::PrusalinkTooOld => "prusalink_too_old",
        }
    }

    pub fn from_word(word: &str) -> Option<Self> {
        Self::ALL.into_iter().find(|one| one.word() == word)
    }
}

pub trait CheckPrinter: Send + Sync {
    /// Connect to a printer not held yet, log in and wait for a first status.
    fn check(&self, place: &Place) -> Checked;

    /// Ask a Prusa's PrusaLink what it is. Without `any_model` only an MK3S+ will do.
    fn check_prusa(&self, place: &Place, any_model: bool) -> PrusaCheck;
}

/// What the check of a Prusa found.
#[derive(Clone, Debug)]
pub struct PrusaCheck {
    pub found: Checked,
    /// Empty but for `Applied`.
    pub serial: String,
    /// PrusaLink's answer about itself, or null.
    pub version: serde_json::Value,
    /// Why there was no answer as PrusaLink's, or empty.
    pub detail: String,
}

impl PrusaCheck {
    pub fn of(found: Checked) -> Self {
        Self { found, serial: String::new(), version: serde_json::Value::Null, detail: String::new() }
    }
}

// -- work -------------------------------------------------------------------------------------

pub type Work = Box<dyn FnOnce() + Send>;

/// Where a piece of work runs. The caller lets go of every lock before `run`: a runner on this
/// thread has done the work when `run` returns. A fault in the work ends that work only and is
/// told; in the test build it ends the process.
pub trait Runner: Send + Sync {
    fn run(&self, work: Work);
    /// Do what was given, then take no more; `run` after it is a fault of the caller's. Returns
    /// when all is done. Never called by the work itself.
    fn finish(&self);
}

/// Makes the runners, since each printer has one from when it is added.
pub trait Runners: Send + Sync {
    /// One thread that does its work in turn: a printer's jobs.
    fn worker(&self, name: &str) -> Arc<dyn Runner>;
    /// A thread for each piece of work: a check of an addition, a held sync, a look at the
    /// network, a picture. Its `finish` waits for none of them.
    fn each_its_own(&self, name: &str) -> Arc<dyn Runner>;
}

// -- what is said -----------------------------------------------------------------------------

/// The fields of a report, in order.
pub type Fields = Map<String, Value>;

/// Something that went wrong and was caught, for the report `error`.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Fault {
    /// What kind of error, as a type is named (`RelayUnreachable`, `Panic`).
    pub kind: String,
    /// In one line.
    pub message: String,
    /// The place in the connector, `module:line`, when known.
    pub place: Option<String>,
}

/// A lasting condition's last line, from the seconds it lasted.
pub type Ended = Box<dyn Fn(f64) -> String + Send + Sync>;

/// A condition that lasts: one line on the screen when it begins and one when it ends.
pub trait Lasting: Send + Sync {
    /// True when this call began it.
    fn begin(&self) -> bool;
    /// How long it lasted, when this call ended it.
    fn end(&self) -> Option<f64>;
}

/// Everything the connector says. Never fails, asks nothing of the harness, and may be called
/// with a lock held; so it calls nothing back.
pub trait Tell: Send + Sync {
    /// A line for the person at the screen, written to the log file too. Dated by the teller.
    fn say(&self, text: &str);
    /// A line of the log file, and a report: the event `kind` when there is one of that name, else
    /// `note` with `kind` in it. The text never travels.
    fn note(&self, kind: &str, text: &str, fields: Fields);
    /// Something that was caught: `doing` is a word of the report `error`, and `said` begins the
    /// line in the log file in its place.
    fn error(&self, doing: &str, fault: &Fault, delivery: Option<&str>, said: Option<&str>);
    /// The condition of that key: the same one each time. `{since}` in `began` becomes the time of
    /// day it began.
    fn lasting(&self, key: &str, began: &str, ended: Ended) -> Arc<dyn Lasting>;
    /// No line and no report may hold this from now on.
    fn add_secret(&self, secret: &str);
}

// -- the kill points --------------------------------------------------------------------------

/// The moments round a start at which the harness may end the process.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Point {
    /// The relay granted the start. The note is not written.
    Gate,
    /// The note says `sending`. The command has not gone.
    Noted,
    /// The command went, or may have. The note still says `sending`.
    Sent,
    /// The note says `sent`.
    Marked,
}

impl Point {
    pub const ALL: [Self; 4] = [Self::Gate, Self::Noted, Self::Sent, Self::Marked];

    pub fn word(self) -> &'static str {
        match self {
            Self::Gate => "gate",
            Self::Noted => "noted",
            Self::Sent => "sent",
            Self::Marked => "marked",
        }
    }
}

pub trait Points: Send + Sync {
    /// The start of the note `file` is at `point`. An error is one of writing the note, at any of
    /// the four, and is treated as such: `gate` and `sent` come just before it is written, `noted`
    /// and `marked` just after.
    fn reached(&self, point: Point, file: &Path) -> io::Result<()>;
}

// -- chance -----------------------------------------------------------------------------------

pub trait Chance: Send + Sync {
    /// From 0 to 1, for the spread of a wait. In the test build the harness's `rand`, so it is
    /// drawn exactly where the Python run loop draws `rand`, and nowhere else.
    fn number(&self) -> f64;
    /// A whole number below `end`, apart from `number`.
    fn below(&self, end: u64) -> u64;
    /// A new pairing code.
    fn code(&self) -> String;
    /// Sixteen lowercase hexadecimal digits: the body of every id the connector makes.
    fn hex16(&self) -> String {
        format!("{:08x}{:08x}", self.below(1 << 32), self.below(1 << 32))
    }
}

/// `source` as a job's `print_from` has it.
pub fn source_json(source: Source) -> Value {
    match source {
        Source::External => json!({"kind": "external"}),
        Source::Ams { unit, slot } => json!({"kind": "ams", "unit": unit, "slot": slot}),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_stop_ends_a_wait_and_every_later_one() {
        let stop = Stop::default();
        assert!(!stop.wait(0.0));
        let (other, waits) = (
            stop.clone(),
            std::thread::spawn({
                let stop = stop.clone();
                // An hour: only the stop can end it.
                move || stop.wait(3600.0)
            }),
        );
        other.ask();
        assert!(waits.join().unwrap() && stop.asked() && stop.wait(3600.0));
    }

    #[test]
    fn a_length_of_no_sense_is_none() {
        assert_eq!(
            [-1.0, f64::NAN, f64::INFINITY, 0.5].map(length),
            [0, 0, 0, 500].map(Duration::from_millis)
        );
    }

    #[test]
    fn a_place_shows_no_secret() {
        let ports = Ports { mqtt: Some(1), ftps: None };
        let place = Place {
            host: "here".into(),
            ports,
            serial: "SERIAL".into(),
            access_code: "CODE".into(),
            username: None,
        };
        let shown = format!("{place:?}");
        assert!(shown.contains("here") && !shown.contains("SERIAL") && !shown.contains("CODE"));
    }

    #[test]
    fn ports_take_the_printers_own_where_none_is_given() {
        let ports = Ports { mqtt: Some(1), ftps: None };
        assert_eq!((ports.status(), ports.file()), (1, FILE_PORT));
        assert_eq!((ports.to_json(), Ports::default().to_json()), (json!({"mqtt": 1}), Value::Null));
    }

    #[test]
    fn what_counts_as_sent() {
        let answered = Sent::Answered { ok: false, status: 409, text: String::new() };
        let sent = [Sent::No, Sent::Left, Sent::MayHaveLeft("late".into()), answered];
        assert_eq!(sent.each_ref().map(Sent::left), [false, true, false, true]);
        assert_eq!(sent.each_ref().map(Sent::handed_over), [false, true, true, true]);
    }

    #[test]
    fn a_header_is_found_whatever_its_case() {
        let headers = vec![("Retry-After".to_owned(), "5".to_owned())];
        let answer = Answer { status: 429, headers, body: Box::new(std::iter::empty()) };
        assert_eq!((answer.header("retry-after"), answer.header("x")), (Some("5"), None));
    }

    #[test]
    fn every_word_reads_back() {
        assert!(NoAnswer::ALL.into_iter().all(|one| NoAnswer::from_word(one.word()) == Some(one)));
        assert!(Checked::ALL.into_iter().all(|one| Checked::from_word(one.word()) == Some(one)));
        assert_eq!(WarningAnswer::from_word("try_again"), Some(WarningAnswer::TryAgain));
        assert_eq!((NoAnswer::from_word("late"), WarningAnswer::from_word("resume")), (None, None));
    }
}
