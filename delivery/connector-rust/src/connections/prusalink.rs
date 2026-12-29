//! A Prusa's PrusaLink as a `ports::PrinterPort`: it is asked for its state again and again, since it
//! says nothing by itself, and each answer is a message to who hears the printer
//! (`prusalink_report::message`). A file goes by one request, a start and a stop each by one more.
//!
//! There are two of them: the Raspberry Pi's, beside an MK3S+, and the one built into the firmware of
//! every later Prusa. `/api/version` tells which, never the model a person chose.
//!
//! Every line about PrusaLink marked READ is of its source, the Raspberry Pi's at 0.8.1 and the built-in one
//! in Prusa-Firmware-Buddy 9.2.0, and BELIEVED is a guess; none was seen from a printer.

use std::cell::Cell;
use std::fs::File;
use std::io::Read;
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError};
use std::time::Instant;

use serde_json::Value;

use super::prusalink_http::{Answered, Broken, Client, Sends, escaped, not_prusalink, words};
use super::{Failure, Heard, Waits};
use crate::ports::{
    Checked, Command, Hear, Place, PortName, PrinterEvent, PrinterPort, PrusaCheck, Removal, Sent, Upload,
    UploadError, Uploaded, Watching, length,
};
use crate::printer_values as values;
use crate::prusalink_report::{
    INFO, JOB, STATUS, VERSION, file_name, is_built_in, is_ours, message, of_upload,
};
use crate::system::OnFault;

/// READ: it says there whether there is a storage to write to: the built-in one's is a USB drive.
const STORAGE: &str = "/api/v1/storage";
/// READ: an MK3S and an MK3S+ are one type.
const MK3S: &str = "PrusaLink I3MK3S";
const UNKNOWN_TYPE: &str = "Unknown printer type";
/// READ: a file just sent is found once PrusaLink has looked at its folder again, about a second later.
/// CHOICE: ten tries.
const START_TRIES: u32 = 10;
const START_AGAIN_S: f64 = 1.0;
/// READ: 0.8.1 takes a file in blocks of so many bytes, and refuses one whose last block is one byte.
const BLOCK_WITH_A_FAULT: u64 = 65_365;
/// CHOICE: after a start, so many looks at the pace of a print until the print shows.
const LOOKS_FOR_A_START: u32 = 30;

// -- what is there ----------------------------------------------------------------------------

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Model {
    Mk3s,
    Other,
    /// PrusaLink has not read it yet.
    NotTold,
}

struct Told {
    model: Model,
    /// It is the one in the printer's own firmware.
    built_in: bool,
    version: Option<Answered>,
    takes_files: bool,
    /// Empty until PrusaLink has read it.
    serial: String,
    /// Its answer about itself, or the `503` in its place.
    info: (&'static str, Answered),
}

fn serial_in(info: &Answered) -> String {
    info.body["serial"].as_str().unwrap_or_default().trim().to_owned()
}

/// READ: PrusaLink answers every request so until it has a printer.
fn has_no_printer(answered: &Answered) -> bool {
    answered.status == 503 && answered.body["title"].is_string()
}

/// Ask PrusaLink what it is, and what its printer is.
fn identify(client: &Client) -> Result<Told, Failure> {
    let not_told = |path, answered, version: Option<Answered>| Told {
        model: Model::NotTold,
        built_in: version.as_ref().is_some_and(|version| is_built_in(&version.body)),
        version,
        takes_files: true,
        serial: String::new(),
        info: (path, answered),
    };
    let version = client.ask("GET", VERSION)?;
    if has_no_printer(&version) {
        return Ok(not_told(VERSION, version, None));
    }
    let word = |name: &str| version.body[name].as_str().unwrap_or_default();
    let is_one = ["text", "original"].iter().any(|name| word(name).contains("PrusaLink"));
    if version.status != 200 || !is_one {
        return Err(not_prusalink("GET", VERSION, &version));
    }
    let model = match word("original") {
        MK3S => Model::Mk3s,
        UNKNOWN_TYPE => Model::NotTold,
        _ => Model::Other,
    };
    let takes_files = version.body["capabilities"]["upload-by-put"] == true;
    let info = client.ask("GET", INFO)?;
    if has_no_printer(&info) {
        return Ok(not_told(INFO, info, Some(version)));
    }
    if info.status != 200 || !info.body.is_object() {
        return Err(not_prusalink("GET", INFO, &info));
    }
    let (built_in, serial) = (is_built_in(&version.body), serial_in(&info));
    Ok(Told { model, built_in, version: Some(version), takes_files, serial, info: (INFO, info) })
}

/// The last four characters of a serial number, as the contract has them.
pub fn serial_end(serial: &str) -> String {
    let letters: Vec<char> = serial.trim().to_uppercase().chars().collect();
    letters[letters.len().saturating_sub(4)..].iter().collect()
}

/// An error when that is the serial number of another printer than the one added.
fn same_printer(place: &Place, serial: &str) -> Result<(), Failure> {
    let same =
        serial.is_empty() || place.serial.is_empty() || serial.eq_ignore_ascii_case(place.serial.trim());
    if same { Ok(()) } else { Err(Failure::OtherPrusa(serial_end(serial))) }
}

/// The check of a Prusa to be added. With `any_model` it is what the person chose, whatever it says it is.
pub fn check(place: &Place, waits: Waits, any_model: bool) -> PrusaCheck {
    let told = match identify(&Client::new(place.clone(), waits)) {
        Ok(told) => told,
        Err(failure) => {
            let found = match failure {
                Failure::AccessCode(_) => Checked::Rejected,
                Failure::NotPrusaLink(_) => Checked::NotPrusalink,
                _ => Checked::AddressSilent,
            };
            return PrusaCheck { detail: failure.to_string(), ..PrusaCheck::of(found) };
        }
    };
    let found = match told.model {
        Model::Other if !any_model => Checked::OtherModel,
        _ if !told.takes_files => Checked::PrusalinkTooOld,
        Model::NotTold => Checked::PrinterNotTold,
        _ if told.serial.is_empty() => Checked::PrinterNotTold,
        _ => Checked::Applied,
    };
    let version = told.version.map(|version| message("GET", VERSION, version.status, &version.body));
    PrusaCheck {
        serial: if found == Checked::Applied { told.serial } else { String::new() },
        version: version.map(|said| said["prusalink"]["body"].clone()).unwrap_or_default(),
        ..PrusaCheck::of(found)
    }
}

/// Whether the PrusaLink there takes the username and the password, and is that printer's.
pub fn log_in(place: &Place) -> Result<(), Failure> {
    let told = identify(&Client::new(place.clone(), Waits::default()))?;
    same_printer(place, &told.serial)
}

// -- the state, asked again and again ---------------------------------------------------------

#[derive(Default)]
struct Asked {
    closing: bool,
    /// A whole report is wanted now.
    poked: bool,
    /// The looks left at the pace of a print, after a start.
    soon: u32,
    /// The job PrusaLink last told of.
    job: Option<i64>,
    /// It is the one in the printer's own firmware.
    built_in: bool,
}

/// One PrusaLink, asked until it is closed.
struct Watch {
    waits: Waits,
    place: Place,
    client: Client,
    heard: Arc<Heard>,
    asked: Mutex<Asked>,
    changed: Condvar,
}

/// What one connection has seen.
#[derive(Default)]
struct Seen {
    /// The job whose file was read, and whether the file is one of ours.
    job: Option<Value>,
    ours: bool,
    serial_told: bool,
}

fn next(last: Option<u64>) -> u64 {
    last.map_or(values::FIRST_RECONNECT_S, |last| (last * 2).min(values::MOST_RECONNECT_S))
}

impl Watch {
    fn open(place: Place, waits: Waits, heard: Arc<Heard>) -> Arc<Self> {
        let client = Client::new(place.clone(), waits);
        let watch =
            Arc::new(Self { waits, place, client, heard, asked: Mutex::default(), changed: Condvar::new() });
        let own = watch.clone();
        std::thread::Builder::new()
            .name("printer".into())
            .spawn(move || own.keep_up())
            .expect("a thread starts");
        watch
    }

    fn asked(&self) -> MutexGuard<'_, Asked> {
        self.asked.lock().unwrap_or_else(PoisonError::into_inner)
    }

    fn change(&self, change: impl FnOnce(&mut Asked)) {
        change(&mut self.asked());
        self.changed.notify_all();
    }

    /// Wait, and for a look also until one is wanted. True when closing.
    fn wait(&self, seconds: f64, for_a_look: bool) -> bool {
        let waits = |asked: &mut Asked| !asked.closing && !(for_a_look && asked.poked);
        let held = self.changed.wait_timeout_while(self.asked(), length(seconds), waits);
        held.unwrap_or_else(PoisonError::into_inner).0.closing
    }

    fn say(&self, method: &str, path: &str, answered: &Answered) {
        self.say_message(&message(method, path, answered.status, &answered.body));
    }

    fn say_message(&self, told: &Value) {
        self.heard.say(PrinterEvent::Message(told.to_string().into_bytes()));
    }

    /// One connection after another. A panic in one ends that one alone.
    fn keep_up(&self) {
        let mut wait = None;
        while !self.asked().closing {
            let next_try_s = self.heard.caught(|| self.once(wait)).unwrap_or_else(|| {
                let detail = "a fault in the printer connector".into();
                self.heard.say(PrinterEvent::Lost { detail });
                next(wait)
            });
            wait = Some(next_try_s);
            if self.wait(next_try_s as f64 * self.waits.reconnect_second_s, false) {
                return;
            }
        }
    }

    /// Ask until it fails; the seconds to the next try, which `wait` had before this one.
    fn once(&self, wait: Option<u64>) -> u64 {
        self.heard.say(PrinterEvent::Attempting);
        let told =
            identify(&self.client).and_then(|told| same_printer(&self.place, &told.serial).map(|()| told));
        let told = match told {
            Ok(told) => told,
            Err(failure) => {
                if let Failure::OtherPrusa(end) = &failure {
                    let (port, serial_end) = (PortName::Status, end.clone());
                    self.heard.say(PrinterEvent::OtherSerial { port, serial_end });
                }
                let (reason, detail, next_try_s) = (failure.reason(), failure.to_string(), next(wait));
                self.heard.say(PrinterEvent::Failed { reason, detail, next_try_s: Some(next_try_s) });
                return next_try_s;
            }
        };
        self.heard.say(PrinterEvent::Connected { tls_version: None });
        self.asked().built_in = told.built_in;
        if let Some(version) = &told.version {
            self.say("GET", VERSION, version);
        }
        self.say("GET", told.info.0, &told.info.1);
        let mut seen = Seen { serial_told: !told.serial.is_empty(), ..Seen::default() };
        // Said a moment ago, whoever asks for it at the connection.
        let mut info_due = false;
        let failure = loop {
            let looked = if info_due { self.look_at_itself(&mut seen) } else { Ok(()) };
            if let Err(failure) = looked.and_then(|()| self.look(&mut seen)) {
                break failure;
            }
            if self.wait(self.pace(&seen), true) {
                return next(None);
            }
            info_due = std::mem::take(&mut self.asked().poked) || !seen.serial_told;
        };
        self.heard
            .say(PrinterEvent::Lost { detail: format!("PrusaLink did not answer as before: {failure}") });
        next(None)
    }

    fn pace(&self, seen: &Seen) -> f64 {
        let mut asked = self.asked();
        let soon = asked.soon > 0;
        asked.soon = if seen.ours { 0 } else { asked.soon.saturating_sub(1) };
        if seen.ours || soon { self.waits.look_printing_s } else { self.waits.look_s }
    }

    fn look_at_itself(&self, seen: &mut Seen) -> Result<(), Failure> {
        let info = self.client.ask("GET", INFO)?;
        let serial = serial_in(&info);
        same_printer(&self.place, &serial)?;
        seen.serial_told = !serial.is_empty();
        self.say("GET", INFO, &info);
        Ok(())
    }

    /// Ask for the state, and for the job once when it is a new one: its file's name is only there. The
    /// job is said first, so that no state is heard without its print's name.
    fn look(&self, seen: &mut Seen) -> Result<(), Failure> {
        let status = self.client.ask("GET", STATUS)?;
        if has_no_printer(&status) {
            (*seen, self.asked().job) = (Seen { serial_told: seen.serial_told, ..Seen::default() }, None);
            self.say("GET", STATUS, &status);
            return Ok(());
        }
        if status.status != 200 || !status.body["printer"]["state"].is_string() {
            self.say("GET", STATUS, &status);
            return Err(not_prusalink("GET", STATUS, &status));
        }
        let job = &status.body["job"];
        if !job.is_object() {
            (seen.job, seen.ours) = (None, false);
        } else if seen.job.as_ref() != Some(&job["id"]) {
            let read = self.client.ask("GET", JOB)?;
            // It ended, or another began, between the two: the next look sees which.
            if read.status == 204 || read.status == 200 && job["id"].is_i64() && read.body["id"] != job["id"]
            {
                return Ok(());
            }
            self.say("GET", JOB, &read);
            if read.status != 200 {
                return Err(not_prusalink("GET", JOB, &read));
            }
            let file = file_name(&read.body);
            seen.ours = is_ours(file);
            // READ: the id and the file may come later than the job. Until both are there it is asked again.
            seen.job = Some(job["id"].clone()).filter(|id| id.is_i64() && !file.is_empty());
        }
        self.asked().job = job["id"].as_i64();
        self.say("GET", STATUS, &status);
        Ok(())
    }

    // -- what is asked of it ------------------------------------------------------------------

    /// Ask for something done, and pass its answer on as well.
    fn ask(&self, method: &str, path: &str) -> Result<Answered, Broken> {
        let answered = self.client.ask(method, path)?;
        self.say(method, path, &answered);
        Ok(answered)
    }

    fn file_path(&self, name: &str) -> String {
        // READ: the Raspberry Pi's own storage, and the USB drive in the printer.
        let storage = if self.asked().built_in { "usb" } else { "local" };
        format!("/api/v1/files/{storage}/{}", escaped(name))
    }

    /// A start is asked for again only while PrusaLink says that it has no such file.
    fn start(&self, name: &str) -> Sent {
        let path = self.file_path(name);
        for _ in 1..START_TRIES {
            match self.ask("POST", &path) {
                Ok(answered) if answered.status == 404 => {}
                other => return self.started(other),
            }
            if self.wait(START_AGAIN_S * self.waits.reconnect_second_s, false) {
                return Sent::No;
            }
        }
        self.started(self.ask("POST", &path))
    }

    fn started(&self, answer: Result<Answered, Broken>) -> Sent {
        let sent = outcome(answer);
        if sent.handed_over() {
            self.change(|asked| (asked.poked, asked.soon) = (true, LOOKS_FOR_A_START));
        }
        sent
    }

    fn stop(&self) -> Sent {
        let Some(job) = self.asked().job else { return Sent::No };
        let sent = outcome(self.ask("DELETE", &format!("{JOB}/{job}")));
        self.change(|asked| asked.poked = true);
        sent
    }

    fn upload(&self, upload: &Upload, watching: &Watching) -> Result<String, UploadError> {
        let failed = |sentence: String, detail: String| UploadError::Failed { sentence, detail };
        let read = |error: std::io::Error| failed("the file could not be read".into(), error.to_string());
        let file = File::open(upload.file).map_err(read)?;
        let of_file = file.metadata().map_err(read)?.len();
        // An empty line more, which means nothing in G-code, keeps the last block from being one byte.
        let more: &[u8] = if of_file > 1 && of_file % BLOCK_WITH_A_FAULT == 1 { b"\n" } else { b"" };
        let size = of_file + more.len() as u64;
        let path = self.file_path(upload.name);
        let (began, gone) = (Instant::now(), Cell::new(0));
        let mut sends = Sends {
            file: &mut file.chain(more),
            size,
            progress: &|sent| {
                gone.set(sent);
                (watching.progress)(sent.min(of_file), of_file);
            },
            cancelled: watching.cancelled,
        };
        let answer = self.client.put(&path, &mut sends);
        let answered = answer.as_ref().map(|answered| (answered.status, &answered.body)).map_err(words);
        self.say_message(&of_upload(&path, answered, size, gone.get(), began.elapsed()));
        match answer {
            Err(broken) if broken.cancelled => Err(UploadError::Cancelled),
            Err(broken) => {
                let why = words(&broken);
                Err(failed(why.clone(), format!("PUT {path}: {why}")))
            }
            Ok(answered) => {
                if answered.status == 201 {
                    return Ok(format!("PrusaLink took the whole file, {size} bytes"));
                }
                // For who reads of the refusal later: whether it has a storage at all.
                let _ = self.ask("GET", STORAGE);
                let text = answered.text();
                let sentence = if text.is_empty() { "PrusaLink refused the file".into() } else { text };
                Err(failed(sentence, format!("PUT {path} answered {}", answered.said())))
            }
        }
    }

    fn delete(&self, name: &str) -> (Removal, String) {
        match self.ask("DELETE", &self.file_path(name)) {
            Err(broken) => (Removal::Unconfirmed, words(&broken)),
            Ok(answered) => {
                let removal = match answered.status {
                    204 => Removal::Removed,
                    404 => Removal::NotOnPrinter,
                    _ => Removal::Unconfirmed,
                };
                (removal, answered.said())
            }
        }
    }
}

/// What became of a start or a stop. A fault of PrusaLink's own says nothing about whether it did it.
fn outcome(answer: Result<Answered, Broken>) -> Sent {
    match answer {
        Ok(answered) if answered.status >= 500 && answered.status != 503 => {
            Sent::MayHaveLeft(format!("PrusaLink answered {}", answered.said()))
        }
        Ok(answered) => Sent::Answered {
            ok: (200..300).contains(&answered.status),
            status: answered.status,
            text: answered.text(),
        },
        Err(Broken { failure: Failure::AccessCode(text), .. }) => {
            Sent::Answered { ok: false, status: 401, text }
        }
        Err(broken) if broken.went => Sent::MayHaveLeft(words(&broken)),
        Err(_) => Sent::No,
    }
}

// -- the port ---------------------------------------------------------------------------------

pub struct PrusaLinkPort {
    waits: Waits,
    /// Told of a fault in the hearer.
    on_fault: OnFault,
    held: Mutex<Option<Arc<Watch>>>,
}

impl PrusaLinkPort {
    pub fn new(waits: Waits, on_fault: OnFault) -> Self {
        Self { waits, on_fault, held: Mutex::default() }
    }

    fn held(&self) -> Option<Arc<Watch>> {
        self.held.lock().unwrap_or_else(PoisonError::into_inner).clone()
    }

    fn put(&self, watch: Option<Arc<Watch>>) {
        let before = std::mem::replace(&mut *self.held.lock().unwrap_or_else(PoisonError::into_inner), watch);
        if let Some(before) = before {
            before.heard.close();
            before.change(|asked| asked.closing = true);
        }
    }
}

impl PrinterPort for PrusaLinkPort {
    fn connect(&self, place: &Place, hear: Hear) {
        self.put(None);
        let heard = Arc::new(Heard::new(hear, self.on_fault.clone()));
        self.put(Some(Watch::open(place.clone(), self.waits, heard)));
    }

    fn disconnect(&self) {
        self.put(None);
    }

    fn ask_report(&self) {
        if let Some(watch) = self.held() {
            watch.change(|asked| asked.poked = true);
        }
    }

    /// Its model was told when it was added.
    fn ask_model(&self) {}

    fn upload(&self, upload: &Upload, watching: &Watching) -> Uploaded {
        let not_connected =
            || UploadError::Failed { sentence: "not connected".into(), detail: String::new() };
        let outcome = self.held().ok_or_else(not_connected).and_then(|watch| watch.upload(upload, watching));
        Uploaded { outcome, tls_version: None, listing: None }
    }

    fn delete(&self, _folder: &str, name: &str) -> (Removal, String) {
        match self.held() {
            Some(watch) => watch.delete(name),
            None => (Removal::Unconfirmed, "no connection: not connected".into()),
        }
    }

    fn send(&self, command: &Command) -> Sent {
        let Some(watch) = self.held() else { return Sent::No };
        match command {
            Command::Start { name, .. } => watch.start(name),
            Command::Stop { .. } => watch.stop(),
            // It has no light, and its questions are answered at the printer.
            Command::AnswerWarning { .. } | Command::Light { .. } => Sent::No,
        }
    }
}

impl Drop for PrusaLinkPort {
    fn drop(&mut self) {
        self.disconnect();
    }
}
