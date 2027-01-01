//! The requests to PenguinSlicer, above a `ports::Http`, from `relay_client.py`
//! (contracts/connector-relay.md).
//!
//! Every answer is checked for its form before it is used: a web page in place of JSON, JSON cut
//! short, or JSON of another form is an error that says what came. No error holds the token, a
//! pairing code, a download's path or a printer's values.

pub mod over_https;

use std::collections::BTreeMap;
use std::fmt;
use std::fs::{self, File};
use std::io::{self, Write as _};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use serde_json::{Value, json};
use sha2::{Digest, Sha256};

use crate::abilities::{self, Abilities};
use crate::ports::{Answer, Fault, Fields, Http, NoAnswer, Request, WarningAnswer};
use crate::print_names::is_job_id;
use crate::secrets::{Secret, Secrets};
use crate::settings::{Pairing, Printer, is_id};
use crate::update_when_idle::{SERVED_HEADER, Served};
use crate::{python_json, version};

/// The most entries read of a sync answer's `remove`, and of each of its other lists. No honest
/// PenguinSlicer sends more for ten printers.
const MAX_REMOVE: usize = 200;
const MAX_LISTED: usize = 50;
const MAX_NAME_CHARS: usize = 64;
/// The most bytes of an answer that is not a file. Real ones are a few kilobytes.
const MAX_ANSWER: usize = 4 * 1024 * 1024;
/// The wait after a rate limit that names none, and the longest one that is kept to.
const RETRY_AFTER_S: f64 = 60.0;
const MAX_RETRY_AFTER_S: f64 = 300.0;
/// The longest wait for the answer to a report.
const TELEMETRY_S: f64 = 10.0;

/// Why a request to PenguinSlicer gave nothing to go on with.
#[derive(Clone, Debug, PartialEq)]
pub enum RelayError {
    /// No answer of PenguinSlicer's: the connection failed, or it or a proxy answered 500 or more.
    /// Most often a deploy.
    Unreachable(String),
    /// A redirect, which would take the token to wherever it points. It is never followed.
    Redirected(String),
    /// The sliced file came with another length or checksum than PenguinSlicer gave.
    Corrupt(String),
    /// 401: the token verifies under none of PenguinSlicer's keys. The connector pairs again.
    TokenRejected,
    /// 403 `unpaired`: no record names the token's pairing. The connector keeps everything and
    /// asks again.
    Unpaired {
        what: &'static str,
        sent: SentToken,
    },
    /// 403 `removed`: a user removed the printer connector. `pairing` is the `paired_at` of the
    /// pairing that was removed.
    Removed {
        what: &'static str,
        pairing: String,
        sent: SentToken,
    },
    RateLimited {
        retry_after_s: f64,
    },
    /// A web page where JSON belongs.
    Challenge(String),
    /// The job was cancelled during its download.
    Cancelled,
    Other(String),
}

/// The token a request carried, to be compared with the one held when its answer is acted on.
#[derive(Clone, PartialEq, Eq)]
pub struct SentToken(pub String);

impl fmt::Debug for SentToken {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        f.write_str("SentToken")
    }
}

impl RelayError {
    /// The name the Python connector's reports give this error.
    pub fn kind(&self) -> &'static str {
        match self {
            Self::Unreachable(_) => "RelayUnreachable",
            Self::Redirected(_) => "RelayRedirected",
            Self::Corrupt(_) => "DownloadCorrupt",
            Self::TokenRejected => "TokenRejected",
            Self::Unpaired { .. } => "Unpaired",
            Self::Removed { .. } => "Removed",
            Self::RateLimited { .. } => "RateLimited",
            Self::Challenge(_) => "ChallengeDetected",
            Self::Cancelled => "Cancelled",
            Self::Other(_) => "RelayError",
        }
    }

    pub fn fault(&self) -> Fault {
        Fault { kind: self.kind().into(), message: self.to_string(), place: None }
    }
}

impl fmt::Display for RelayError {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            Self::Unreachable(said)
            | Self::Redirected(said)
            | Self::Corrupt(said)
            | Self::Challenge(said)
            | Self::Other(said) => f.write_str(said),
            Self::TokenRejected => f.write_str("PenguinSlicer rejected the token"),
            Self::Unpaired { what, .. } => write!(
                f,
                "{what} answered 403: PenguinSlicer did not recognise this printer connector's pairing"
            ),
            Self::Removed { what, .. } => {
                write!(f, "{what} answered 403: this printer connector was removed in PenguinSlicer")
            }
            Self::RateLimited { retry_after_s } => write!(f, "rate limited, retry after {retry_after_s:?}s"),
            Self::Cancelled => f.write_str("the delivery job was cancelled during the download"),
        }
    }
}

impl std::error::Error for RelayError {}

type Outcome<T> = Result<T, RelayError>;

fn other<T>(said: String) -> Outcome<T> {
    Err(RelayError::Other(said))
}

/// A failed connection in plain words.
pub fn in_words(no_answer: NoAnswer) -> &'static str {
    match no_answer {
        NoAnswer::NoConnection => "PenguinSlicer refused the connection",
        NoAnswer::Reset => "the connection to PenguinSlicer was reset",
        NoAnswer::Closed => "PenguinSlicer closed the connection before answering (it may be restarting)",
        NoAnswer::NoName => "PenguinSlicer's name could not be looked up (DNS)",
        NoAnswer::NotSecure => "the secure connection to PenguinSlicer failed (TLS)",
        NoAnswer::ConnectTimeout => "PenguinSlicer did not accept the connection in time",
        NoAnswer::ReadTimeout => "PenguinSlicer did not answer in time",
    }
}

// -- what the answers say ----------------------------------------------------------------------

/// What the answer that gave a token says of the printers held.
#[derive(Clone, PartialEq, Eq)]
pub struct Paired {
    pub token: String,
    pub connector_name: Option<String>,
    /// The printers that stay. None when the answer says nothing of them, and all stay.
    pub kept: Option<Vec<String>>,
    pub earlier_removed: bool,
}

/// A print stop PenguinSlicer gives.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct PrintStop {
    pub id: String,
    /// The watch of the print it is for, or the job this connector started, or neither.
    pub watch: Option<String>,
    pub job: Option<String>,
    /// None when it names none, as a PenguinSlicer of before does: the only printer.
    pub printer: Option<String>,
}

/// A user's answer to a warning, given by PenguinSlicer.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct WarningAsked {
    pub id: String,
    pub watch: String,
    pub answer: WarningAnswer,
    /// The pause it answers: these two as the report showed them.
    pub print_error: i64,
    pub mark: String,
    pub printer: Option<String>,
}

/// A file to remove from a printer. Its name is not checked here.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Remove {
    pub printer: Option<String>,
    pub file: String,
}

/// A printer of this connector that PenguinSlicer knows.
#[derive(Clone, Debug, PartialEq)]
pub struct KnownPrinter {
    pub printer: String,
    pub name: String,
    /// The object `printer_family`, for `PrinterLink::take_family`.
    pub family: Option<Value>,
    /// None is a Bambu Lab printer.
    pub kind: Option<String>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ValuesAsked {
    pub ask: String,
    pub printer: String,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct PictureAsked {
    pub picture: String,
    pub printer: String,
    pub form: String,
    pub port: u16,
    pub path: String,
}

/// A sync's answer. An item of another form than the contract's is left out.
#[derive(Clone, Default, PartialEq)]
pub struct SyncAnswer {
    /// Each an object with an `id`.
    pub jobs: Vec<Value>,
    pub print_stops: Vec<PrintStop>,
    /// How many were of another form.
    pub print_stops_dropped: usize,
    pub warning_answers: Vec<WarningAsked>,
    pub warning_answers_dropped: usize,
    pub remove: Vec<Remove>,
    /// Objects, as sent: they hold access codes.
    pub connection_changes: Vec<Value>,
    pub printers: Vec<KnownPrinter>,
    pub forget: Vec<String>,
    /// The id of the printer of before.
    pub assign: Option<String>,
    pub connector_name: Option<String>,
    /// A serial number's first characters, and the model they are of.
    pub model_marks: BTreeMap<String, String>,
    pub values_asked: Vec<ValuesAsked>,
    pub pictures_asked: Vec<PictureAsked>,
    /// PenguinSlicer holds an idle sync.
    pub holds: bool,
    /// It is stopping for a deploy.
    pub stopping: bool,
    /// It takes the printers' messages, and by which filter, as sent.
    pub printer_messages: bool,
    pub printer_messages_filter: Value,
    /// A new token. The client goes on with the old one until `set_token`, once the new one is saved.
    pub token: Option<String>,
}

/// It holds secrets.
impl fmt::Debug for SyncAnswer {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "SyncAnswer(jobs={}, printers={})", self.jobs.len(), self.printers.len())
    }
}

impl fmt::Debug for Paired {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "Paired({:?}, kept={:?})", self.connector_name, self.kept)
    }
}

/// What the start gate says.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Gate {
    Start,
    Cancelled,
    /// Another run of the connector holds the start.
    Refused,
    /// PenguinSlicer holds the job no longer.
    Unknown,
}

/// What became of a report.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Reported {
    Accepted {
        through: i64,
        /// The last of the printer's messages that PenguinSlicer took.
        printer_messages_through: Option<i64>,
    },
    Refused,
    RateLimited {
        retry_after_s: f64,
    },
    /// 401.
    Repair,
    /// 403, of a pairing removed and of one not recognised.
    Removed,
    Unpaired,
}

/// How a job ended.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Ack {
    pub ok: bool,
    pub error: Option<String>,
    pub code: Option<String>,
    pub detail: Option<String>,
    /// The figures of the failure's sentence.
    pub fields: Fields,
    /// The name of the file on the printer, once it was sent.
    pub printer_file: Option<String>,
    /// The printer's answer to the start.
    pub start_answer: Option<Value>,
}

/// A sliced file as PenguinSlicer described it, and how its download is followed.
pub struct Download<'a> {
    pub path: &'a str,
    pub to: &'a Path,
    pub size: Option<u64>,
    pub sha256: Option<&'a str>,
    /// The bytes received so far.
    pub progress: &'a dyn Fn(u64),
    /// Asked at each piece.
    pub cancelled: &'a dyn Fn() -> bool,
}

// -- reading them ------------------------------------------------------------------------------

/// The first `most` entries of a list, or none.
fn listed(value: &Value, most: usize) -> impl Iterator<Item = &Value> {
    value.as_array().into_iter().flatten().take(most)
}

/// A text of the object.
fn text<'a>(item: &'a Value, key: &str) -> Option<&'a str> {
    item.get(key)?.as_str()
}

/// An id of the object, of that letter.
fn id(item: &Value, key: &str, letter: char) -> Option<String> {
    text(item, key).filter(|text| is_id(letter, text)).map(str::to_owned)
}

fn printer_id(item: &Value) -> Option<String> {
    id(item, "printer", 'p')
}

fn trimmed(value: &Value) -> Option<String> {
    let name: String = value.as_str()?.trim().chars().take(MAX_NAME_CHARS).collect();
    (!name.is_empty()).then_some(name)
}

/// Whether the object has these keys and no other but `printer`.
fn has_only(item: &Value, keys: &[&str]) -> bool {
    item.as_object().is_some_and(|fields| {
        keys.iter().all(|key| fields.contains_key(*key))
            && fields.keys().all(|key| key == "printer" || keys.contains(&key.as_str()))
    })
}

/// A list whose items each have one form: those read, and how many were not.
fn checked<T>(value: Option<&Value>, read: impl Fn(&Value) -> Option<T>) -> (Vec<T>, usize) {
    match value {
        None | Some(Value::Null) => (vec![], 0),
        Some(value @ Value::Array(_)) => {
            let items: Vec<_> = listed(value, MAX_LISTED).map(read).collect();
            let dropped = items.iter().filter(|item| item.is_none()).count();
            (items.into_iter().flatten().collect(), dropped)
        }
        Some(_) => (vec![], 1),
    }
}

fn print_stop(item: &Value) -> Option<PrintStop> {
    // Null, or a text of that form.
    let maybe = |key: &str, form: &dyn Fn(&str) -> bool| match &item[key] {
        Value::Null => Some(None),
        value => value.as_str().filter(|text| form(text)).map(|text| Some(text.to_owned())),
    };
    has_only(item, &["id", "watch", "job"]).then_some(())?;
    Some(PrintStop {
        id: id(item, "id", 's')?,
        watch: maybe("watch", &|text| is_id('w', text))?,
        job: maybe("job", &is_job_id)?,
        printer: printer_id(item),
    })
}

/// The mark of a pause: 9 to 24 uppercase hexadecimal digits.
pub fn is_mark(text: &str) -> bool {
    (9..=24).contains(&text.len()) && text.bytes().all(|b| matches!(b, b'0'..=b'9' | b'A'..=b'F'))
}

fn warning_asked(item: &Value) -> Option<WarningAsked> {
    has_only(item, &["id", "watch", "answer", "print_error", "mark"]).then_some(())?;
    Some(WarningAsked {
        id: id(item, "id", 'a')?,
        watch: id(item, "watch", 'w')?,
        answer: WarningAnswer::from_word(text(item, "answer")?)?,
        print_error: item["print_error"].as_i64().filter(|error| (1..1 << 32).contains(error))?,
        mark: text(item, "mark").filter(|mark| is_mark(mark))?.to_owned(),
        printer: printer_id(item),
    })
}

fn known_printer(item: &Value) -> Option<KnownPrinter> {
    Some(KnownPrinter {
        printer: printer_id(item)?,
        name: trimmed(&item["name"]).unwrap_or_default(),
        family: item.get("printer_family").filter(|family| family.is_object()).cloned(),
        kind: text(item, "kind").map(str::to_owned),
    })
}

fn picture_asked(item: &Value) -> Option<PictureAsked> {
    let camera = item.get("camera")?;
    Some(PictureAsked {
        picture: id(item, "picture", 'i')?,
        printer: printer_id(item)?,
        form: text(camera, "form")?.to_owned(),
        port: camera.get("port")?.as_u64().and_then(|port| port.try_into().ok()).filter(|port| *port != 0)?,
        path: text(camera, "path")?.to_owned(),
    })
}

fn model_marks(value: &Value) -> BTreeMap<String, String> {
    let is_key = |key: &str| (1..=8).contains(&key.len()) && key.bytes().all(|b| b.is_ascii_alphanumeric());
    let marks = value.as_object().into_iter().flatten().take(MAX_LISTED);
    marks
        .filter_map(|(key, model)| Some((key, model.as_str()?)))
        .filter(|(key, model)| is_key(key) && (1..=MAX_NAME_CHARS).contains(&model.chars().count()))
        .map(|(key, model)| (key.clone(), model.to_owned()))
        .collect()
}

fn jobs(value: &Value) -> Outcome<Vec<Value>> {
    let jobs = match value {
        Value::Null => return Ok(vec![]),
        Value::Array(jobs) => jobs,
        _ => return other("sync answered jobs of the wrong shape (not a list)".into()),
    };
    // The id goes into the file's name here and on the printer, and into addresses.
    if jobs.iter().any(|job| !text(job, "id").is_some_and(is_job_id)) {
        return other("sync answered a job of the wrong shape (one with no id of a job's form)".into());
    }
    Ok(jobs.iter().take(MAX_LISTED).cloned().collect())
}

fn sync_answer(answer: &Value) -> Outcome<SyncAnswer> {
    let is = |key: &str| answer[key] == true;
    let (print_stops, print_stops_dropped) = checked(answer.get("print_stops"), print_stop);
    let (warning_answers, warning_answers_dropped) = checked(answer.get("warning_answers"), warning_asked);
    let printer = |item: &Value| item.as_str().filter(|text| is_id('p', text)).map(str::to_owned);
    Ok(SyncAnswer {
        jobs: jobs(&answer["jobs"])?,
        print_stops,
        print_stops_dropped,
        warning_answers,
        warning_answers_dropped,
        remove: listed(&answer["remove"], MAX_REMOVE)
            .filter_map(|item| {
                Some(Remove { file: text(item, "file")?.to_owned(), printer: printer_id(item) })
            })
            .collect(),
        connection_changes: listed(&answer["connection_changes"], MAX_LISTED)
            .filter(|item| item.is_object())
            .cloned()
            .collect(),
        printers: listed(&answer["printers"], MAX_LISTED).filter_map(known_printer).collect(),
        forget: listed(&answer["forget"], MAX_LISTED).filter_map(printer).collect(),
        assign: printer_id(&answer["assign"]),
        connector_name: trimmed(&answer["connector_name"]),
        model_marks: model_marks(&answer["model_marks"]),
        values_asked: listed(&answer["values_asked"], MAX_LISTED)
            .filter_map(|item| Some(ValuesAsked { ask: id(item, "ask", 'v')?, printer: printer_id(item)? }))
            .collect(),
        pictures_asked: listed(&answer["pictures_asked"], MAX_LISTED).filter_map(picture_asked).collect(),
        holds: is("holds"),
        stopping: is("stopping"),
        printer_messages: is("printer_messages"),
        printer_messages_filter: answer["printer_messages_filter"].clone(),
        token: text(answer, "token").filter(|token| !token.is_empty()).map(str::to_owned),
    })
}

// -- the client --------------------------------------------------------------------------------

/// An answer read whole.
struct Reply {
    /// The route in a word, for a line.
    what: &'static str,
    status: u16,
    content_type: String,
    retry_after_s: f64,
    body: Vec<u8>,
    sent: SentToken,
    secrets: Arc<Secrets>,
}

impl Reply {
    fn is_json(&self) -> bool {
        self.content_type.contains("json")
    }

    /// The body, an object.
    fn object(&self) -> Outcome<Value> {
        if !self.is_json() {
            let kind = if self.content_type.is_empty() { "no content type" } else { &self.content_type };
            let page = String::from_utf8_lossy(&self.body);
            // Cleaned before it is cut, so that no piece of a secret is left at its end.
            let page: String = page.trim_start().chars().take(1000).collect();
            let page: String = self.secrets.line(&page).chars().take(200).collect();
            return Err(RelayError::Challenge(format!(
                "expected JSON from PenguinSlicer, got {kind} ({page:?}). A web page here is usually a \
                 captive portal, a proxy or a bot challenge between the connector's computer and \
                 PenguinSlicer."
            )));
        }
        match python_json::read(&self.body) {
            Some(answer @ Value::Object(_)) => {
                self.secrets.add_answer(&answer);
                Ok(answer)
            }
            Some(_) => other("PenguinSlicer's reply was JSON of the wrong shape (not an object)".into()),
            None => other("could not parse PenguinSlicer's reply: it is not whole JSON".into()),
        }
    }

    /// A refusal of a route that takes the token. Any other 403, such as a proxy's page, is left to
    /// `check`.
    fn refusal(&self) -> Outcome<()> {
        if self.status == 401 {
            return Err(RelayError::TokenRejected);
        }
        if self.status != 403 || !self.is_json() {
            return Ok(());
        }
        let Ok(answer) = self.object() else { return Ok(()) };
        if answer["error"] != "unpaired" {
            return Ok(());
        }
        let (what, sent) = (self.what, self.sent.clone());
        Err(match text(&answer, "pairing").filter(|at| !at.is_empty() && answer["removed"] == true) {
            Some(pairing) => RelayError::Removed { what, pairing: pairing.to_owned(), sent },
            None => RelayError::Unpaired { what, sent },
        })
    }

    /// 200 is well. Everything else that no route reads for itself is an error.
    fn check(&self) -> Outcome<()> {
        failed(self.what, self.status, self.retry_after_s)?;
        if self.status == 200 {
            return Ok(());
        }
        // A web page is named before the status.
        self.object()?;
        other(format!("{} answered {}", self.what, self.status))
    }

    /// Whether this is PenguinSlicer's own 404, `{"error": <error>}`: only that is final. A 404 of
    /// a proxy or of the host says nothing of the job, and the connector asks again.
    fn is_no(&self, error: &str) -> Outcome<bool> {
        if self.status != 404 {
            return Ok(false);
        }
        if self.object()?["error"] != error {
            return other(format!("{} answered 404 with JSON that is not PenguinSlicer's", self.what));
        }
        Ok(true)
    }
}

/// The two failures that no body is read for.
fn failed(what: &str, status: u16, retry_after_s: f64) -> Outcome<()> {
    match status {
        429 => Err(RelayError::RateLimited { retry_after_s }),
        500.. => Err(RelayError::Unreachable(format!(
            "{what} answered {status} (PenguinSlicer or a proxy in front of it failed)"
        ))),
        _ => Ok(()),
    }
}

fn retry_after(answer: &Answer) -> f64 {
    let named = answer.header("Retry-After").and_then(|text| text.trim().parse::<f64>().ok());
    named.filter(|seconds| !seconds.is_nan()).unwrap_or(RETRY_AFTER_S).clamp(0.0, MAX_RETRY_AFTER_S)
}

/// The body's pieces as one. None when it is longer than an answer may be.
fn whole(body: impl Iterator<Item = Result<Vec<u8>, NoAnswer>>) -> Result<Option<Vec<u8>>, NoAnswer> {
    let mut all = Vec::new();
    for piece in body {
        all.extend(piece?);
        if all.len() > MAX_ANSWER {
            return Ok(None);
        }
    }
    Ok(Some(all))
}

pub struct RelayClient {
    http: Arc<dyn Http>,
    request_s: f64,
    held_sync_s: f64,
    /// The token, and what PenguinSlicer's last answer said it can do.
    state: Mutex<(String, Abilities)>,
    /// The program PenguinSlicer serves this system, by its last answer.
    served: Mutex<Option<Served>>,
    secrets: Arc<Secrets>,
}

impl RelayClient {
    /// `request_s` and `held_sync_s` are `Timing`'s. No token is an empty one.
    pub fn new(http: Arc<dyn Http>, token: &str, request_s: f64, held_sync_s: f64) -> Self {
        let state = Mutex::new((token.to_owned(), Abilities::new()));
        let client =
            Self { http, request_s, held_sync_s, state, served: Mutex::default(), secrets: Arc::default() };
        client.secrets.add(Secret::Token, token);
        client
    }

    /// Every secret that passed through here: the tokens, the pairing code offered, the access codes
    /// and the download addresses that came. A line or a report is cleaned of them.
    pub fn secrets(&self) -> &Arc<Secrets> {
        &self.secrets
    }

    fn state(&self) -> MutexGuard<'_, (String, Abilities)> {
        self.state.lock().unwrap_or_else(PoisonError::into_inner)
    }

    pub fn token(&self) -> String {
        self.state().0.clone()
    }

    pub fn set_token(&self, token: &str) {
        self.secrets.add(Secret::Token, token);
        self.state().0 = token.to_owned();
    }

    /// Whether PenguinSlicer's last answer listed this ability.
    pub fn relay_can(&self, ability: &str) -> bool {
        self.state().1.contains(ability)
    }

    /// Send a request, with the token when there is one. Its answer is not read yet, and may be a
    /// redirect.
    fn send(
        &self,
        method: &'static str,
        path: String,
        body: Option<Value>,
        token: &str,
        timeout_s: f64,
        file: bool,
    ) -> Result<Answer, NoAnswer> {
        let mut headers =
            vec![("User-Agent".into(), version::user_agent()), (abilities::HEADER.into(), abilities::ours())];
        if !token.is_empty() {
            headers.push(("Authorization".into(), format!("Bearer {token}")));
        }
        self.http.send(&Request { method, path, headers, body, timeout_s, file })
    }

    /// The program PenguinSlicer serves this system, as its last answer named it.
    pub fn served(&self) -> MutexGuard<'_, Option<Served>> {
        self.served.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// An answer that came: a redirect is an error, and any other says what PenguinSlicer can do and which
    /// program it serves.
    fn hear(&self, shown: &str, answer: &Answer) -> Outcome<()> {
        if (300..400).contains(&answer.status) {
            return Err(RelayError::Redirected(format!(
                "{shown} answered {}, a redirect: the printer connector follows none; check \
                 PenguinSlicer's address",
                answer.status
            )));
        }
        // A failure that names none is not PenguinSlicer's own, but of what stands before it while it is
        // away: what it can do is as it was.
        let named = answer.header(abilities::HEADER);
        if named.is_some() || answer.status < 500 {
            self.state().1 = abilities::parse(named);
            *self.served() = answer.header(SERVED_HEADER).and_then(Served::parse);
        }
        Ok(())
    }

    fn ask(
        &self,
        (method, path, what): (&'static str, &str, &'static str),
        body: Option<Value>,
        token: String,
        timeout_s: f64,
    ) -> Outcome<Reply> {
        let shown = format!("{method} {path}");
        let unreachable = |error| RelayError::Unreachable(format!("{shown} failed: {}", in_words(error)));
        let mut answer =
            self.send(method, path.to_owned(), body, &token, timeout_s, false).map_err(unreachable)?;
        let pieces = std::mem::replace(&mut answer.body, Box::new(std::iter::empty()));
        let body = whole(pieces).map_err(unreachable)?;
        self.hear(&shown, &answer)?;
        let Some(body) = body else { return other(format!("{what} answered more than an answer holds")) };
        Ok(Reply {
            what,
            status: answer.status,
            content_type: answer.header("Content-Type").unwrap_or_default().to_lowercase(),
            retry_after_s: retry_after(&answer),
            body,
            sent: SentToken(token),
            secrets: self.secrets.clone(),
        })
    }

    /// A request of a route that takes the token, its refusals told.
    fn post(&self, path: &str, what: &'static str, body: Value, timeout_s: f64) -> Outcome<Reply> {
        let reply = self.ask(("POST", path, what), Some(body), self.token(), timeout_s)?;
        reply.refusal()?;
        Ok(reply)
    }

    /// Offer the pairing code, with the earlier pairing when one is held. None while no user has typed
    /// it. The client goes on with the token that comes.
    pub fn exchange(
        &self,
        code: &str,
        connector: &str,
        earlier: Option<&Pairing>,
    ) -> Outcome<Option<Paired>> {
        self.secrets.add(Secret::PairingCode, code);
        let mut body = json!({"code": code});
        if !connector.is_empty() {
            body["connector"] = connector.into();
        }
        body["pairing"] = earlier
            .filter(|pairing| !pairing.paired_at.is_empty())
            .map(|pairing| json!({"group": pairing.group, "paired_at": pairing.paired_at}))
            .into();
        let route = ("POST", "/printer/connector/pair", "pair");
        let reply = self.ask(route, Some(body), String::new(), self.request_s)?;
        if reply.is_no("not paired")? {
            return Ok(None);
        }
        reply.check()?;
        let answer = reply.object()?;
        let Some(token) = text(&answer, "token").filter(|token| !token.is_empty()) else {
            return other("pair answered 200 with no token".into());
        };
        self.set_token(token);
        let kept = answer["kept"].is_array().then(|| {
            let printers = listed(&answer["kept"], MAX_LISTED).filter_map(Value::as_str);
            printers.filter(|text| is_id('p', text)).map(str::to_owned).collect()
        });
        Ok(Some(Paired {
            token: token.to_owned(),
            connector_name: trimmed(&answer["connector_name"]),
            kept,
            earlier_removed: answer["earlier_removed"] == true,
        }))
    }

    /// One sync. With `hold` PenguinSlicer may keep it until there is something to say.
    pub fn sync(&self, mut body: Fields, hold: bool) -> Outcome<SyncAnswer> {
        let mut timeout_s = self.request_s;
        if hold {
            body.insert("hold".into(), true.into());
            timeout_s = timeout_s.max(self.held_sync_s);
        }
        let reply = self.post("/printer/connector/sync", "sync", body.into(), timeout_s)?;
        reply.check()?;
        sync_answer(&reply.object()?)
    }

    /// Give the three values of a printer, or say that it is not held. False when PenguinSlicer asks
    /// for them no longer.
    pub fn printer_values(&self, asked: &ValuesAsked, printer: Option<&Printer>) -> Outcome<bool> {
        let mut body = json!({"ask": asked.ask, "printer": asked.printer});
        match printer {
            None => body["missing"] = true.into(),
            Some(held) if held.is_prusa() => {
                body["values"] = json!({
                    "address": held.prusa_address(),
                    "username": held.username,
                    "password": held.access_code,
                });
            }
            Some(held) => {
                body["values"] = json!({
                    "serial": held.printer_serial,
                    "address": held.printer_ip,
                    "access_code": held.access_code,
                });
            }
        }
        let path = "/printer/connector/printer-values";
        let reply = self.post(path, "printer-values", body, self.request_s)?;
        if reply.status == 204 {
            return Ok(true);
        }
        if reply.is_no("unknown ask")? {
            return Ok(false);
        }
        reply.check()?;
        Ok(true)
    }

    /// Give a camera picture, or why there is none. False when PenguinSlicer will never take it.
    pub fn picture(&self, body: Value, timeout_s: f64) -> Outcome<bool> {
        let reply = self.post("/printer/connector/picture", "picture", body, timeout_s)?;
        match reply.status {
            204 => return Ok(true),
            400 | 413 => return Ok(false),
            _ => {}
        }
        if reply.is_no("unknown picture")? {
            return Ok(false);
        }
        reply.check()?;
        Ok(true)
    }

    /// Say how a job ended. False when PenguinSlicer holds it no longer, which is final.
    pub fn ack(&self, job: &str, ack: &Ack) -> Outcome<bool> {
        let mut body = json!({"ok": ack.ok, "error": ack.error, "code": ack.code, "detail": ack.detail});
        if !ack.fields.is_empty() {
            body["fields"] = ack.fields.clone().into();
        }
        if let Some(file) = &ack.printer_file {
            body["printer_file"] = file.as_str().into();
        }
        if let Some(answer) = &ack.start_answer {
            body["start_answer"] = answer.clone();
        }
        let reply = self.post(&format!("/printer/connector/jobs/{job}/ack"), "ack", body, self.request_s)?;
        if reply.is_no("unknown job")? {
            return Ok(false);
        }
        reply.check()?;
        reply.object()?;
        Ok(true)
    }

    /// Ask whether this run of the connector, `instance`, may start the job's file now.
    pub fn start_gate(&self, job: &str, instance: &str) -> Outcome<Gate> {
        let path = format!("/printer/connector/jobs/{job}/start");
        let reply = self.post(&path, "start", json!({"instance": instance}), self.request_s)?;
        if reply.is_no("unknown job")? {
            return Ok(Gate::Unknown);
        }
        reply.check()?;
        match text(&reply.object()?, "outcome") {
            Some("start") => Ok(Gate::Start),
            Some("cancelled") => Ok(Gate::Cancelled),
            Some("refused") => Ok(Gate::Refused),
            _ => other("start answered an outcome of the wrong shape".into()),
        }
    }

    /// Send a report, with `token` when it may be used: a connector that is not paired reports too.
    pub fn telemetry(&self, body: Value, token: Option<&str>) -> Outcome<Reported> {
        let route = ("POST", "/printer/connector/telemetry", "telemetry");
        let token = token.unwrap_or_default().to_owned();
        let reply = self.ask(route, Some(body), token, self.request_s.min(TELEMETRY_S))?;
        match reply.status {
            429 => return Ok(Reported::RateLimited { retry_after_s: reply.retry_after_s }),
            400 => return Ok(Reported::Refused),
            status => failed(reply.what, status, 0.0)?,
        }
        let answer = reply.object()?;
        match (reply.status, text(&answer, "error"), answer["accepted_through"].as_i64()) {
            (401, Some("repair"), _) => Ok(Reported::Repair),
            (403, Some("unpaired"), _) if answer["removed"] == true => Ok(Reported::Removed),
            (403, Some("unpaired"), _) => Ok(Reported::Unpaired),
            (200, _, Some(through)) => Ok(Reported::Accepted {
                through,
                printer_messages_through: answer["printer_messages_through"].as_i64(),
            }),
            (status, ..) => other(format!("telemetry answered {status}")),
        }
    }

    /// PenguinSlicer's word on this connector, for the command `status`. It changes nothing there.
    pub fn ping(&self) -> Outcome<Value> {
        let route = ("GET", "/printer/connector/ping", "ping");
        let reply = self.ask(route, None, self.token(), self.request_s)?;
        reply.refusal()?;
        reply.check()?;
        reply.object()
    }

    /// Fetch a sliced file. Its path is the whole authority, so no token goes with it, and no error
    /// names it. The file takes its name only once it is whole and as described.
    pub fn download(&self, wanted: &Download) -> Outcome<()> {
        self.secrets.add_download(wanted.path);
        // Written after the address, any other text could name another host.
        if !wanted.path.starts_with('/') {
            return other("the job's path to its file is of the wrong form".into());
        }
        let shown = "GET /printer/download/<token>";
        let answer = self
            .send("GET", wanted.path.to_owned(), None, "", self.request_s, true)
            .map_err(|error| RelayError::Unreachable(format!("{shown} failed: {}", in_words(error))))?;
        self.hear(shown, &answer)?;
        failed("download", answer.status, retry_after(&answer))?;
        if answer.status != 200 {
            return other(format!("download answered {}", answer.status));
        }
        let mut name = wanted.to.as_os_str().to_owned();
        name.push(".part");
        let part = PathBuf::from(name);
        let mut received = 0;
        let ended = take(answer, wanted, &part, &mut received).map_err(|error| match error {
            NotTaken::Relay(error) => error,
            NotTaken::Failed(reason) => {
                RelayError::Other(format!("the download failed after {received} bytes: {reason}"))
            }
        });
        if ended.is_err() {
            let _ = fs::remove_file(&part);
        }
        ended
    }
}

enum NotTaken {
    Relay(RelayError),
    Failed(String),
}

impl From<io::Error> for NotTaken {
    fn from(error: io::Error) -> Self {
        Self::Failed(error.to_string())
    }
}

/// Write the body to `part`, check it and give it its name.
fn take(answer: Answer, wanted: &Download, part: &Path, received: &mut u64) -> Result<(), NotTaken> {
    if let Some(folder) = part.parent() {
        fs::create_dir_all(folder)?;
    }
    let corrupt = |said: String| Err(NotTaken::Relay(RelayError::Corrupt(said)));
    let mut file = File::create(part)?;
    let mut sum = Sha256::new();
    for piece in answer.body {
        if (wanted.cancelled)() {
            return Err(NotTaken::Relay(RelayError::Cancelled));
        }
        let piece = piece.map_err(|error| NotTaken::Failed(in_words(error).to_owned()))?;
        if piece.is_empty() {
            continue;
        }
        *received += piece.len() as u64;
        // Before it is written, so that an answer with no end never fills the disk.
        if let Some(size) = wanted.size.filter(|size| *received > *size) {
            return corrupt(format!("the download gave more than the {size} bytes PenguinSlicer said"));
        }
        file.write_all(&piece)?;
        sum.update(&piece);
        (wanted.progress)(*received);
    }
    if let Some(size) = wanted.size.filter(|size| size != received) {
        return corrupt(format!("the download gave {received} bytes; PenguinSlicer said {size}"));
    }
    let sum: String = sum.finalize().iter().map(|byte| format!("{byte:02x}")).collect();
    if wanted.sha256.is_some_and(|sha256| !sha256.is_empty() && sha256 != sum) {
        return corrupt("the download's checksum does not match PenguinSlicer's".into());
    }
    // Windows renames no file that is open.
    drop(file);
    Ok(fs::rename(part, wanted.to)?)
}

#[cfg(test)]
mod tests {
    use std::cell::RefCell;

    use super::*;
    use crate::fakes::{FakeHttp, Folder, json_answer, pieces};

    const P1: &str = "p2179899153f1b1a3";
    const P2: &str = "p8e04c6a1d93b257f";
    const TOKEN: &str = "made-up-token";

    fn example(name: &str) -> Value {
        let folder = concat!(env!("CARGO_MANIFEST_DIR"), "/../../contracts/examples/connector-relay/");
        serde_json::from_slice(&fs::read(format!("{folder}{name}")).unwrap()).unwrap()
    }

    fn client(http: Arc<FakeHttp>) -> RelayClient {
        RelayClient::new(http, TOKEN, 20.0, 75.0)
    }

    fn answering(status: u16, body: Value) -> (RelayClient, Arc<FakeHttp>) {
        let http = FakeHttp::new(move |_| Ok(json_answer(status, &body)));
        (client(http.clone()), http)
    }

    /// An answer with this one header more.
    fn with_header(mut answer: Answer, name: &str, value: &str) -> Answer {
        answer.headers.push((name.into(), value.into()));
        answer
    }

    fn page(status: u16, text: &str) -> Answer {
        let headers = vec![("Content-Type".into(), "text/html; charset=utf-8".into())];
        Answer { status, headers, body: pieces(vec![text.into()], None) }
    }

    fn asked_for(ask: &str) -> ValuesAsked {
        ValuesAsked { ask: ask.into(), printer: P1.into() }
    }

    type Route = (&'static str, fn(&RelayClient) -> Outcome<()>);

    /// Every request that takes the token.
    const WITH_TOKEN: [Route; 6] = [
        ("sync", |client| client.sync(Fields::new(), false).map(drop)),
        ("printer-values", |client| client.printer_values(&asked_for("v"), None).map(drop)),
        ("picture", |client| client.picture(json!({}), 5.0).map(drop)),
        ("ack", |client| client.ack("j1", &Ack::default()).map(drop)),
        ("start", |client| client.start_gate("j1", "i").map(drop)),
        ("ping", |client| client.ping().map(drop)),
    ];
    const OFFER: Route = ("pair", |client| client.exchange("7F3K9XQ2", "", None).map(drop));
    const REPORT: Route = ("telemetry", |client| client.telemetry(json!({}), Some(TOKEN)).map(drop));
    const FETCH: Route = ("download", |client| fetch(client, Path::new("/nowhere/file")));

    fn fetch(client: &RelayClient, to: &Path) -> Outcome<()> {
        let path = "/printer/download/DOWNLOADTOKEN";
        client.download(&Download {
            path,
            to,
            size: None,
            sha256: None,
            progress: &|_| {},
            cancelled: &|| false,
        })
    }

    fn every_route() -> impl Iterator<Item = Route> {
        WITH_TOKEN.into_iter().chain([OFFER, REPORT, FETCH])
    }

    #[test]
    fn a_request_says_who_asks_and_carries_the_token_where_it_belongs() {
        for (what, send) in every_route() {
            let (client, http) = answering(200, json!({"token": "t"}));
            let _ = send(&client);
            let [request] = &http.asked()[..] else { panic!("{what}") };
            let header =
                |name: &str| request.headers.iter().find(|(own, _)| own == name).map(|(_, v)| v.clone());
            assert_eq!(header("User-Agent"), Some(version::user_agent()));
            assert_eq!(header(abilities::HEADER), Some(abilities::ours()));
            let bare = ["pair", "download"].contains(&what);
            assert_eq!(header("Authorization"), (!bare).then(|| format!("Bearer {TOKEN}")), "{what}");
            let timeout_s = match what {
                "picture" => 5.0,
                "telemetry" => 10.0,
                _ => 20.0,
            };
            assert_eq!(request.timeout_s, timeout_s, "{what}");
            // Only the sliced file may take as long as its bytes come.
            let whole_s = (what != "download").then_some(timeout_s + 1.0);
            assert_eq!(request.whole_s(16_384), whole_s, "{what}");
        }
        let (client, http) = answering(200, json!({}));
        client.set_token("");
        let _ = client.ping();
        assert_eq!(http.asked()[0].headers.len(), 2, "no token, no header");
    }

    #[test]
    fn the_offer_and_its_answer() {
        let (offer, answer) = (example("offer-pairing.json"), example("pair-answer.json"));
        let (client, http) = answering(200, answer.clone());
        let earlier = Pairing {
            group: offer["pairing"]["group"].as_str().unwrap().into(),
            paired_at: offer["pairing"]["paired_at"].as_str().unwrap().into(),
        };
        let [code, connector] = ["code", "connector"].map(|key| offer[key].as_str().unwrap());
        let paired = client.exchange(code, connector, Some(&earlier)).unwrap().unwrap();
        assert_eq!(http.asked()[0].body.as_ref(), Some(&offer));
        let expected = Paired {
            token: answer["token"].as_str().unwrap().into(),
            connector_name: Some("Shop".into()),
            kept: Some(vec![P1.into(), P2.into()]),
            earlier_removed: false,
        };
        assert_eq!(paired, expected);
        assert_eq!(client.token(), expected.token);
        assert!(!format!("{paired:?}").contains(&expected.token));
    }

    #[test]
    fn an_offer_no_user_has_typed_yet() {
        let (client, http) = answering(404, json!({"error": "not paired"}));
        assert_eq!(client.exchange("7F3K9XQ2", "", None), Ok(None));
        assert_eq!(http.asked()[0].body, Some(json!({"code": "7F3K9XQ2", "pairing": null})));
        assert_eq!(client.token(), TOKEN);
    }

    #[test]
    fn a_pair_answer_that_says_less_or_nonsense() {
        let odd = json!({"token": "t", "kept": "all", "earlier_removed": "yes", "connector_name": 7});
        let paired = |answer| answering(200, answer).0.exchange("7F3K9XQ2", "", None);
        let said_nothing =
            Paired { token: "t".into(), connector_name: None, kept: None, earlier_removed: false };
        assert_eq!(paired(odd), Ok(Some(said_nothing)));
        let kept = json!({"token": "t", "kept": [P1, "x", 3, P2.to_uppercase()], "earlier_removed": true});
        let paired_again = paired(kept).unwrap().unwrap();
        assert_eq!((paired_again.kept, paired_again.earlier_removed), (Some(vec![P1.into()]), true));
        for none in [json!({}), json!({"token": ""}), json!({"token": 5})] {
            assert_eq!(paired(none), other("pair answered 200 with no token".into()));
        }
    }

    #[test]
    fn a_sync_is_sent_as_given_and_held_when_asked() {
        let (client, http) = answering(200, json!({}));
        let Value::Object(body) = example("sync-body-printers.json") else { panic!() };
        client.sync(body.clone(), false).unwrap();
        client.sync(body.clone(), true).unwrap();
        let asked = http.asked();
        assert_eq!((asked[0].path.as_str(), asked[0].timeout_s), ("/printer/connector/sync", 20.0));
        assert_eq!(asked[0].body, Some(body.clone().into()));
        let mut held = body;
        held.insert("hold".into(), true.into());
        assert_eq!((asked[1].body.clone(), asked[1].timeout_s), (Some(held.into()), 75.0));
    }

    #[test]
    fn every_key_of_a_sync_answer_is_read() {
        let given = example("sync-answer-printers.json");
        let answer = answering(200, given.clone()).0.sync(Fields::new(), false).unwrap();
        assert_eq!(Value::from(answer.jobs.clone()), given["jobs"]);
        assert_eq!(Value::from(answer.connection_changes.clone()), given["connection_changes"]);
        assert_eq!(json!(answer.forget), given["forget"]);
        assert_eq!(json!(answer.model_marks), given["model_marks"]);
        assert_eq!(json!({"printer": answer.assign}), given["assign"]);
        assert_eq!(answer.printer_messages_filter, given["printer_messages_filter"]);
        let stops = answer.print_stops.iter().map(
            |stop| json!({"id": stop.id, "printer": stop.printer, "watch": stop.watch, "job": stop.job}),
        );
        assert_eq!(stops.collect::<Value>(), given["print_stops"]);
        let remove = answer.remove.iter().map(|one| json!({"printer": one.printer, "file": one.file}));
        assert_eq!(remove.collect::<Value>(), given["remove"]);
        let asks = answer.values_asked.iter().map(|one| json!({"ask": one.ask, "printer": one.printer}));
        assert_eq!(asks.collect::<Value>(), given["values_asked"]);
        let printers = answer
            .printers
            .iter()
            .map(|one| json!({"printer": one.printer, "name": one.name, "printer_family": one.family}));
        assert_eq!(printers.collect::<Value>(), given["printers"]);
        assert_eq!(answer.connector_name.as_deref(), Some("Shop"));
        assert!(answer.holds && !answer.stopping && answer.printer_messages);
        assert_eq!((answer.print_stops_dropped, answer.token), (0, None));
    }

    #[test]
    fn an_answer_that_says_nothing_asks_for_nothing() {
        assert_eq!(answering(200, json!({})).0.sync(Fields::new(), false), Ok(SyncAnswer::default()));
    }

    fn synced(answer: Value) -> SyncAnswer {
        answering(200, answer).0.sync(Fields::new(), false).unwrap()
    }

    #[test]
    fn items_of_another_form_are_left_out() {
        let answer = synced(json!({
            "remove": [{"printer": P1, "file": 7}, "a.3mf", {"printer": "x", "file": "b.3mf"}],
            "connection_changes": ["x", {"id": "c"}],
            "printers": ["x", {"printer": "bad", "name": "n"}, {"printer": P1, "name": 9, "printer_family": 1}],
            "forget": [P1, "x", 5],
            "assign": {"printer": "x"},
            "model_marks": {"093": "H2S", "01S": 5, "": "x", "093-": "x", "123456789": "x", "1": ""},
            "values_asked": [{"ask": "v6e2a0c4d8b1f9357", "printer": P1}, {"ask": "w", "printer": P1},
                             {"ask": "v6e2a0c4d8b1f9358"}],
            "holds": 1, "stopping": "true", "printer_messages": null, "token": 7, "connector_name": " ",
        }));
        let expected = SyncAnswer {
            remove: vec![Remove { printer: None, file: "b.3mf".into() }],
            connection_changes: vec![json!({"id": "c"})],
            printers: vec![KnownPrinter {
                printer: P1.into(),
                name: String::new(),
                family: None,
                kind: None,
            }],
            forget: vec![P1.into()],
            model_marks: BTreeMap::from([("093".into(), "H2S".into())]),
            values_asked: vec![asked_for("v6e2a0c4d8b1f9357")],
            ..SyncAnswer::default()
        };
        assert!(answer == expected, "{answer:?}");
        assert_eq!(synced(json!({"remove": vec![json!({"file": "a"}); 300]})).remove.len(), MAX_REMOVE);
        assert_eq!(synced(json!({"forget": vec![P1; 60]})).forget.len(), MAX_LISTED);
        assert_eq!(synced(json!({"jobs": vec![json!({"id": "j0123456"}); 60]})).jobs.len(), MAX_LISTED);
    }

    /// Whether an item is read once `change` made it another, for each of the changes.
    fn reads(list: &str, right: &Value, changes: &[(&str, Value)]) -> Vec<bool> {
        let read = |item: Value| {
            let answer = synced(json!({ list: [item] }));
            let (read, dropped) = match list {
                "print_stops" => (answer.print_stops.len(), answer.print_stops_dropped),
                "warning_answers" => (answer.warning_answers.len(), answer.warning_answers_dropped),
                _ => (answer.pictures_asked.len(), 1 - answer.pictures_asked.len()),
            };
            assert_eq!(read + dropped, 1);
            read == 1
        };
        assert!(read(right.clone()), "{right}");
        let changed = changes.iter().map(|(at, value)| {
            let mut item = right.clone();
            match item.pointer_mut(at) {
                Some(place) => *place = value.clone(),
                None => item[&at[1..]] = value.clone(),
            }
            read(item)
        });
        changed.collect()
    }

    #[test]
    fn a_print_stop_has_the_contracts_form() {
        let right = json!({"id": "s4a9c0e2b7d1f3856", "printer": P1, "watch": null, "job": null});
        let changes = [
            ("/watch", json!("w4a9c0e2b7d1f3856")),
            ("/job", json!("j0123abc")),
            ("/id", json!("nope")),
            ("/watch", json!("s4a9c0e2b7d1f3856")),
            ("/watch", json!("")),
            ("/job", json!("j0123")),
            ("/more", json!(1)),
        ];
        let read = reads("print_stops", &right, &changes);
        assert_eq!(read, [true, true, false, false, false, false, false]);
        let answer = synced(json!({"print_stops": ["x", {"id": "s4a9c0e2b7d1f3856"}]}));
        assert_eq!((answer.print_stops, answer.print_stops_dropped), (vec![], 2));
        assert_eq!(synced(json!({"print_stops": {}})).print_stops_dropped, 1);
        assert_eq!(synced(json!({"print_stops": null})).print_stops_dropped, 0);
    }

    #[test]
    fn a_warning_answer_has_the_contracts_form() {
        let right = json!({"id": "a4a9c0e2b7d1f3856", "printer": P1, "watch": "w4a9c0e2b7d1f3856",
                           "answer": "try_again", "print_error": 83902496, "mark": "0123456789ABCDEF"});
        let changes = [
            ("/answer", json!("ignore")),
            ("/print_error", json!(4294967295u64)),
            ("/answer", json!("resume")),
            ("/print_error", json!(0)),
            ("/print_error", json!(4294967296u64)),
            ("/print_error", json!("83902496")),
            ("/print_error", json!(true)),
            ("/mark", json!("0123456789abcdef")),
            ("/mark", json!("01234567")),
            ("/watch", json!(null)),
            ("/id", json!("s4a9c0e2b7d1f3856")),
            ("/more", json!(1)),
        ];
        let read = reads("warning_answers", &right, &changes);
        assert_eq!((&read[..2], read[2..].iter().any(|read| *read)), (&[true, true][..], false));
        let expected = WarningAsked {
            id: "a4a9c0e2b7d1f3856".into(),
            watch: "w4a9c0e2b7d1f3856".into(),
            answer: WarningAnswer::TryAgain,
            print_error: 83_902_496,
            mark: "0123456789ABCDEF".into(),
            printer: Some(P1.into()),
        };
        assert_eq!(synced(json!({"warning_answers": [right]})).warning_answers, [expected]);
    }

    #[test]
    fn an_ask_for_a_picture_has_the_contracts_form() {
        let camera = json!({"form": "rtsps", "port": 322, "path": "/a"});
        let right = json!({"picture": "i4a9c0e2b7d1f3856", "printer": P1, "camera": camera});
        let changes = [
            ("/camera/port", json!(65535)),
            ("/camera/port", json!(0)),
            ("/camera/port", json!(65536)),
            ("/camera/port", json!(322.0)),
            ("/camera/form", json!(null)),
            ("/camera/path", json!(7)),
            ("/camera", json!("x")),
            ("/picture", json!("x")),
            ("/printer", json!(null)),
        ];
        let read = reads("pictures_asked", &right, &changes);
        assert_eq!((read[0], read[1..].iter().any(|read| *read)), (true, false));
        let expected = PictureAsked {
            picture: "i4a9c0e2b7d1f3856".into(),
            printer: P1.into(),
            form: "rtsps".into(),
            port: 322,
            path: "/a".into(),
        };
        assert_eq!(synced(json!({"pictures_asked": [right]})).pictures_asked, [expected]);
    }

    #[test]
    fn jobs_of_another_form_fail_the_sync_and_are_not_shown() {
        for wrong in [
            json!({}),
            json!([{"id": ""}]),
            json!([{"id": "j0123456"}, {"download": "/SECRET"}]),
            json!(["x"]),
            json!([{"id": "j../../SECRET"}]),
        ] {
            let error = answering(200, json!({"jobs": wrong})).0.sync(Fields::new(), false).unwrap_err();
            assert!(
                error.to_string().contains("of the wrong shape") && !error.to_string().contains("SECRET")
            );
        }
        let handed = synced(json!({"token": "new"}));
        assert_eq!(handed.token.as_deref(), Some("new"));
    }

    #[test]
    fn a_new_token_is_used_once_it_is_set() {
        let (client, http) = answering(200, json!({"token": "new"}));
        client.sync(Fields::new(), false).unwrap();
        assert_eq!(client.token(), TOKEN);
        client.set_token("new");
        client.sync(Fields::new(), false).unwrap();
        assert_eq!(http.asked()[1].headers[2].1, "Bearer new");
    }

    #[test]
    fn the_abilities_are_those_of_the_last_answer() {
        let http =
            FakeHttp::new(|_| Ok(with_header(json_answer(500, &json!({})), abilities::HEADER, "print_stop")));
        let client = client(http.clone());
        assert!(!client.relay_can("print_stop"));
        client.ping().unwrap_err();
        assert!(client.relay_can("print_stop") && !client.relay_can("camera_picture"));
        assert_eq!(*client.served(), None);
        http.answers(|_| {
            let serves = format!("{}=0123456789ab 2026-12-23T16:00:00Z", crate::update::SYSTEM);
            Ok(with_header(json_answer(200, &json!({})), SERVED_HEADER, &serves))
        });
        client.ping().unwrap();
        assert!(client.served().is_some());
        http.answers(|_| Ok(json_answer(502, &json!({}))));
        client.ping().unwrap_err();
        assert!(client.served().is_some(), "the page of a proxy says nothing of it");
        http.answers(|_| Ok(with_header(json_answer(500, &json!({})), abilities::HEADER, "print_stop")));
        client.ping().unwrap_err();
        http.answers(|_| Err(NoAnswer::Closed));
        client.ping().unwrap_err();
        assert!(client.relay_can("print_stop"), "no answer says nothing");
        http.answers(|_| Ok(json_answer(502, &json!({}))));
        client.ping().unwrap_err();
        assert!(client.relay_can("print_stop"), "nor does the page of a proxy");
        http.answers(|_| Ok(json_answer(200, &json!({}))));
        client.ping().unwrap();
        assert!(!client.relay_can("print_stop"), "no header lists none");
    }

    #[test]
    fn a_refusal_is_told_on_every_route_that_takes_the_token() {
        let removed = example("refused-removed.json");
        for (what, send) in WITH_TOKEN {
            let refused = |status, body| send(&answering(status, body).0).unwrap_err();
            let sent = SentToken(TOKEN.into());
            assert_eq!(refused(401, json!({"error": "repair"})), RelayError::TokenRejected);
            let unpaired = RelayError::Unpaired { what, sent: sent.clone() };
            assert_eq!(refused(403, json!({"error": "unpaired"})), unpaired);
            assert_eq!(refused(403, json!({"error": "unpaired", "removed": true})), unpaired);
            let pairing = removed["pairing"].as_str().unwrap().to_owned();
            assert_eq!(refused(403, removed.clone()), RelayError::Removed { what, pairing, sent });
            assert_eq!(
                refused(403, json!({"error": "https"})),
                RelayError::Other(format!("{what} answered 403"))
            );
        }
    }

    #[test]
    fn a_rate_limit_is_one_whatever_its_page() {
        for (header, seconds) in [("7", 7.0), ("soon", 60.0), ("86400", 300.0), ("-5", 0.0), ("nan", 60.0)] {
            for (what, send) in every_route() {
                let http =
                    FakeHttp::new(move |_| Ok(with_header(page(429, "<html>"), "Retry-After", header)));
                if what != "telemetry" {
                    let expected = RelayError::RateLimited { retry_after_s: seconds };
                    assert_eq!(send(&client(http)), Err(expected), "{what} {header}");
                }
            }
        }
        let http = FakeHttp::new(|_| Ok(page(429, "")));
        let limited = client(http).ping().unwrap_err();
        assert_eq!(limited.to_string(), "rate limited, retry after 60.0s");
    }

    #[test]
    fn a_failing_server_and_no_answer_are_penguinslicer_unreachable() {
        for (what, send) in every_route() {
            let said = |http| match send(&client(http)) {
                Err(RelayError::Unreachable(said)) => said,
                other => panic!("{what}: {other:?}"),
            };
            let failing = said(FakeHttp::new(|_| Ok(page(502, "<html>"))));
            assert_eq!(
                failing,
                format!("{what} answered 502 (PenguinSlicer or a proxy in front of it failed)")
            );
            let refused = said(FakeHttp::new(|_| Err(NoAnswer::NoConnection)));
            assert!(refused.ends_with(" failed: PenguinSlicer refused the connection"), "{refused}");
            if what != "download" {
                let cut = |_: &Request| {
                    let answer = json_answer(200, &json!({}));
                    Ok(Answer { body: pieces(vec![b"{".to_vec()], Some(NoAnswer::Reset)), ..answer })
                };
                let cut = said(FakeHttp::new(cut));
                assert!(cut.ends_with(" failed: the connection to PenguinSlicer was reset"), "{cut}");
            }
        }
    }

    #[test]
    fn a_redirect_is_an_error_and_its_place_is_not_named() {
        for (what, send) in every_route() {
            let http =
                FakeHttp::new(|_| Ok(with_header(page(307, ""), "Location", "https://elsewhere.example/")));
            let Err(RelayError::Redirected(said)) = send(&client(http.clone())) else { panic!("{what}") };
            assert!(said.contains("answered 307, a redirect: the printer connector follows none"), "{said}");
            assert!(!said.contains("elsewhere"));
            assert_eq!(http.asked().len(), 1);
        }
    }

    #[test]
    fn what_is_no_json_object_is_named() {
        for (what, send) in WITH_TOKEN.into_iter().chain([OFFER, REPORT]) {
            if ["printer-values", "picture"].contains(&what) {
                continue; // a 200 is enough
            }
            let error =
                |answer: fn() -> Answer| send(&client(FakeHttp::new(move |_| Ok(answer())))).unwrap_err();
            let portal = error(|| page(200, "  <!doctype html><title>Sign in</title>"));
            assert_eq!(portal.kind(), "ChallengeDetected");
            let said = portal.to_string();
            assert!(
                said.contains("text/html") && said.contains("Sign in") && said.contains("captive portal")
            );
            let bare = error(|| Answer { status: 200, headers: vec![], body: pieces(vec![], None) });
            assert!(bare.to_string().contains("no content type"));
            for (body, said) in [("[]", "JSON of the wrong shape"), ("{\"a\"", "could not parse")] {
                let http = FakeHttp::new(move |_| {
                    Ok(Answer { body: pieces(vec![body.into()], None), ..json_answer(200, &json!({})) })
                });
                let error = send(&client(http)).unwrap_err();
                assert!(error.kind() == "RelayError" && error.to_string().contains(said), "{what}: {error}");
            }
        }
        let http = FakeHttp::new(|_| {
            let body = pieces(vec![vec![b' '; MAX_ANSWER], vec![b' ']], None);
            Ok(Answer { body, ..json_answer(200, &json!({})) })
        });
        assert_eq!(client(http).ping(), other("ping answered more than an answer holds".into()));
    }

    #[test]
    fn only_penguinslicers_own_404_is_final() {
        let not_its_own: [fn() -> Answer; 2] = [
            || page(404, "<html>no such application"),
            || json_answer(404, &json!({"message": "Not found"})),
        ];
        type Final = (&'static str, fn(&RelayClient) -> Outcome<bool>);
        let routes: [Final; 5] = [
            ("not paired", |client| client.exchange("7F3K9XQ2", "", None).map(|paired| paired.is_some())),
            ("unknown job", |client| client.ack("j1", &Ack::default())),
            ("unknown job", |client| client.start_gate("j1", "i").map(|gate| gate != Gate::Unknown)),
            ("unknown ask", |client| client.printer_values(&asked_for("v"), None)),
            ("unknown picture", |client| client.picture(json!({}), 5.0)),
        ];
        for (error, send) in routes {
            assert_eq!(send(&answering(404, json!({"error": error})).0), Ok(false), "{error}");
            for answer in not_its_own {
                assert!(send(&client(FakeHttp::new(move |_| Ok(answer())))).is_err(), "{error}");
            }
        }
    }

    #[test]
    fn an_ack_says_what_is_known() {
        let (client, http) = answering(200, json!({"ok": true}));
        assert_eq!(client.ack("j8f3a2c1", &Ack { ok: true, ..Ack::default() }), Ok(true));
        let failed = Ack {
            ok: false,
            error: Some("no room".into()),
            code: Some("delivery.upload_failed".into()),
            detail: Some("reply 552".into()),
            fields: Fields::from_iter([("seconds".to_owned(), json!(5))]),
            printer_file: Some("a-j8f3a2c1.3mf".into()),
            start_answer: Some(json!({"command": "project_file"})),
        };
        client.ack("j8f3a2c1", &failed).unwrap();
        let asked = http.asked();
        assert_eq!(asked[0].path, "/printer/connector/jobs/j8f3a2c1/ack");
        let nothing_more = json!({"ok": true, "error": null, "code": null, "detail": null});
        assert_eq!(asked[0].body, Some(nothing_more));
        let all = json!({"ok": false, "error": "no room", "code": "delivery.upload_failed", "detail": "reply 552",
            "fields": {"seconds": 5}, "printer_file": "a-j8f3a2c1.3mf",
            "start_answer": {"command": "project_file"}});
        assert_eq!(asked[1].body, Some(all));
    }

    #[test]
    fn the_start_gate_gives_each_outcome() {
        for (word, gate) in
            [("start", Gate::Start), ("cancelled", Gate::Cancelled), ("refused", Gate::Refused)]
        {
            let (client, http) = answering(200, json!({"outcome": word}));
            assert_eq!(client.start_gate("j1", "me"), Ok(gate));
            assert_eq!(http.asked()[0].path, "/printer/connector/jobs/j1/start");
            assert_eq!(http.asked()[0].body, Some(json!({"instance": "me"})));
        }
        assert!(answering(200, json!({"outcome": "go"})).0.start_gate("j1", "me").is_err());
    }

    #[test]
    fn the_three_values_go_once_and_no_error_holds_them() {
        let held = Printer {
            printer_serial: "MADEUPSERIAL001".into(),
            printer_ip: "192.0.2.5".into(),
            access_code: "12345678".into(),
            ..Printer::default()
        };
        let asked = asked_for("v6e2a0c4d8b1f9357");
        let http = FakeHttp::new(|_| Ok(Answer { status: 204, headers: vec![], body: pieces(vec![], None) }));
        let client = client(http.clone());
        assert_eq!(client.printer_values(&asked, Some(&held)), Ok(true));
        assert_eq!(client.printer_values(&asked, None), Ok(true));
        let values = json!({"serial": "MADEUPSERIAL001", "address": "192.0.2.5", "access_code": "12345678"});
        assert_eq!(
            http.asked()[0].body,
            Some(json!({"ask": asked.ask, "printer": asked.printer, "values": values}))
        );
        assert_eq!(
            http.asked()[1].body,
            Some(json!({"ask": asked.ask, "printer": asked.printer, "missing": true}))
        );
        http.answers(|_| Ok(json_answer(400, &json!({"error": "bad"}))));
        let error = client.printer_values(&asked, Some(&held)).unwrap_err();
        assert_eq!(error.to_string(), "printer-values answered 400");
    }

    #[test]
    fn a_picture_that_is_refused_is_not_sent_again() {
        for (status, taken) in [(200, true), (204, true), (400, false), (413, false)] {
            assert_eq!(answering(status, json!({})).0.picture(json!({}), 5.0), Ok(taken), "{status}");
        }
    }

    #[test]
    fn a_report_has_each_of_its_outcomes() {
        let report = |status, body| answering(status, body).0.telemetry(json!({"a": 1}), None);
        let accepted =
            |through, printer_messages_through| Ok(Reported::Accepted { through, printer_messages_through });
        assert_eq!(report(200, json!({"accepted_through": 7})), accepted(7, None));
        let with_messages = json!({"accepted_through": 7, "printer_messages_through": 9});
        assert_eq!(report(200, with_messages), accepted(7, Some(9)));
        assert_eq!(report(401, json!({"error": "repair"})), Ok(Reported::Repair));
        assert_eq!(report(403, json!({"error": "unpaired"})), Ok(Reported::Unpaired));
        assert_eq!(report(403, json!({"error": "unpaired", "removed": true})), Ok(Reported::Removed));
        assert_eq!(report(400, json!({})), Ok(Reported::Refused));
        let limited = client(FakeHttp::new(|_| Ok(with_header(page(429, ""), "Retry-After", "9"))));
        assert_eq!(limited.telemetry(json!({}), None), Ok(Reported::RateLimited { retry_after_s: 9.0 }));
        assert!(report(200, json!({"accepted_through": true})).is_err() && report(404, json!({})).is_err());
    }

    // -- the download --------------------------------------------------------------------------

    /// Fetch a file whose body is these pieces, into a folder still to be made. The outcome, the
    /// progress, and what lies in the folder after it.
    fn downloaded(
        body: &'static [&'static str],
        broken: Option<NoAnswer>,
        size: Option<u64>,
        sha256: Option<&str>,
        cancel_at: usize,
    ) -> (Outcome<()>, Vec<u64>, Vec<(String, String)>) {
        let http = FakeHttp::new(move |_| {
            let body = pieces(body.iter().map(|piece| piece.as_bytes().to_vec()).collect(), broken);
            Ok(Answer { status: 200, headers: vec![], body })
        });
        let folder = Folder::new();
        let downloads = folder.path().join("downloads");
        let (seen, asked) = (RefCell::new(Vec::new()), RefCell::new(0));
        let ended = client(http).download(&Download {
            path: "/printer/download/DOWNLOADTOKEN",
            to: &downloads.join("a.3mf"),
            size,
            sha256,
            progress: &|received| seen.borrow_mut().push(received),
            cancelled: &|| {
                *asked.borrow_mut() += 1;
                *asked.borrow() == cancel_at
            },
        });
        let files = fs::read_dir(&downloads).unwrap().map(|entry| {
            let entry = entry.unwrap();
            (entry.file_name().into_string().unwrap(), fs::read_to_string(entry.path()).unwrap())
        });
        (ended, seen.into_inner(), files.collect())
    }

    const ABCDEF: &str = "bef57ec7f53a6d40beb640a780a639c83bc29ac8a9816f1fc6c5c6dcd93c4721";

    #[test]
    fn a_whole_file_is_kept_under_its_name() {
        let (ended, seen, files) = downloaded(&["abc", "", "def"], None, Some(6), Some(ABCDEF), 0);
        assert_eq!((ended, seen), (Ok(()), vec![3, 6]));
        assert_eq!(files, [("a.3mf".into(), "abcdef".into())]);
    }

    #[test]
    fn a_file_not_as_described_leaves_nothing() {
        let corrupt = |said: &str| Err(RelayError::Corrupt(said.into()));
        let (short, _, files) = downloaded(&["abc"], None, Some(6), None, 0);
        assert_eq!((short, files), (corrupt("the download gave 3 bytes; PenguinSlicer said 6"), vec![]));
        let (other, _, files) = downloaded(&["abcdeX"], None, Some(6), Some(ABCDEF), 0);
        assert_eq!(
            (other, files),
            (corrupt("the download's checksum does not match PenguinSlicer's"), vec![])
        );
    }

    #[test]
    fn a_file_longer_than_described_is_ended_at_once() {
        let (long, seen, files) = downloaded(&["abc", "defg", "h"], None, Some(6), None, 0);
        let said = "the download gave more than the 6 bytes PenguinSlicer said";
        assert_eq!((long, seen, files), (Err(RelayError::Corrupt(said.into())), vec![3], vec![]));
    }

    #[test]
    fn a_download_is_from_penguinslicers_own_address() {
        let (client, http) = answering(200, json!({}));
        let folder = Folder::new();
        let asked = Download {
            path: "@another.example/file",
            to: &folder.path().join("a.3mf"),
            size: None,
            sha256: None,
            progress: &|_| {},
            cancelled: &|| false,
        };
        assert!(client.download(&asked).is_err() && http.asked().is_empty());
    }

    #[test]
    fn a_cancel_or_a_break_leaves_nothing() {
        let (cancelled, seen, files) = downloaded(&["abc", "def"], None, None, None, 2);
        assert_eq!((cancelled, seen, files), (Err(RelayError::Cancelled), vec![3], vec![]));
        let (broken, _, files) = downloaded(&["abcd"], Some(NoAnswer::ReadTimeout), None, None, 0);
        let said = "the download failed after 4 bytes: PenguinSlicer did not answer in time";
        assert_eq!((broken, files), (super::other(said.into()), vec![]));
    }

    #[test]
    fn a_file_that_cannot_be_written_is_an_error() {
        let folder = Folder::new();
        fs::write(folder.path().join("a"), "").unwrap();
        let http = FakeHttp::new(|_| Ok(Answer { status: 200, headers: vec![], body: pieces(vec![], None) }));
        let error = fetch(&client(http), &folder.path().join("a/b.3mf")).unwrap_err();
        assert!(error.to_string().starts_with("the download failed after 0 bytes: "), "{error}");
        let gone = fetch(&answering(404, json!({})).0, &folder.path().join("b.3mf"));
        assert_eq!(gone, other("download answered 404".into()));
    }

    /// Every error of every route, for an answer that gives back whatever it was sent.
    #[test]
    fn no_error_holds_a_secret() {
        const SECRETS: [&str; 4] = [TOKEN, "7F3K9XQ2", "DOWNLOADTOKEN", "12345678"];
        let sent = |request: &Request| format!("{:?}", (&request.path, &request.headers, &request.body));
        let held = Printer { access_code: "12345678".into(), ..Printer::default() };
        for status in [200, 302, 400, 401, 403, 404, 418, 429, 503] {
            for json in [true, false] {
                let http = FakeHttp::new(move |request| {
                    let said = sent(request);
                    let echo = json!({"error": said, "jobs": said, "outcome": said, "token": 1, "accepted_through": said});
                    Ok(if json { json_answer(status, &echo) } else { page(status, &said) })
                });
                let client = client(http);
                let mut errors: Vec<_> = every_route().filter_map(|(_, send)| send(&client).err()).collect();
                errors.extend(client.printer_values(&asked_for("v"), Some(&held)).err());
                assert!(!errors.is_empty());
                for error in errors {
                    let shown = format!("{error} {error:?} {:?}", error.fault());
                    for secret in SECRETS {
                        assert!(!shown.contains(secret), "{status} {json}: {shown}");
                    }
                }
            }
        }
    }
}
