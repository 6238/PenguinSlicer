//! One printer as the connector sees it, above a `ports::PrinterPort`, from the half of `printer.py`
//! that reads: the picture made of its messages, the filament slots, the gap between two requests for
//! a whole report, the wait before a start, and the printer's replies to what was sent.
//!
//! Of the printer's report only the main state is read. What a stage, a figure or a fault means, and
//! every word about the printer, is the relay's.
//!
//! No lock is held while the port, the hearer or the teller is called.

use std::sync::{Arc, Mutex, MutexGuard, PoisonError, Weak};

use serde_json::{Map, Value, json};

use crate::ports::{
    Chance, Clock, Command, Fields, Moment, Place, PrinterEvent, PrinterPort, Removal, Sent, Source,
    StartAddress, Tell, Upload, Uploaded, WarningAnswer, Watching,
};
use crate::print_names::job_in_name;
use crate::printer_report::{self, Merged, Report, carries_main_state};
use crate::printer_values::{
    FIRST_SEQUENCE, REPLIES_KEPT, REPLY_TEXT_LIMIT, message, model_answer, warning_command,
};
use crate::prusalink_report::{self, Reading};
use crate::python_json::{self, whole_number, words};
use crate::secrets::ACCESS_CODE_MARK;

/// How often the wait before a start looks again.
const BEFORE_START_POLL_S: f64 = 1.0;
/// The greatest whole number a reply passes on: what a page reads exactly.
const MOST_IN_A_REPLY: i64 = 1 << 53;

// -- the picture -------------------------------------------------------------------------------

/// The printer's state in the contract's words.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum State {
    Idle,
    /// Preparing too.
    Running,
    Paused,
    Finished,
    /// The printer's own state says that the print ended without finishing.
    Error,
    #[default]
    Unreachable,
    /// Nobody can tell whether a print goes on. Never an end, and never free for a start.
    Unrecognised,
}

impl State {
    pub fn word(self) -> &'static str {
        match self {
            Self::Idle => "idle",
            Self::Running => "running",
            Self::Paused => "paused",
            Self::Finished => "finished",
            Self::Error => "error",
            Self::Unreachable => "unreachable",
            Self::Unrecognised => "unrecognised",
        }
    }
}

/// The one table: a main state (`gcode_state`) and what it is. None for one not known. `UNKNOWN` is
/// the printer library's own word for a state it could not read.
fn state_of(main_state: &str) -> Option<State> {
    Some(match main_state.to_uppercase().as_str() {
        "IDLE" => State::Idle,
        "PREPARE" | "RUNNING" => State::Running,
        "PAUSE" => State::Paused,
        "FINISH" => State::Finished,
        "FAILED" => State::Error,
        "UNKNOWN" => State::Unrecognised,
        _ => return None,
    })
}

#[derive(Clone, Default, PartialEq, Eq)]
pub struct Identity {
    pub model: Option<String>,
    pub name: Option<String>,
    pub serial: String,
}

/// The printer at one moment, as a sync tells it.
#[derive(Clone, Default, PartialEq)]
pub struct Picture {
    pub state: State,
    /// What was not recognised, when something was not.
    pub unrecognised: Option<String>,
    /// The print's name, or the file the printer names when it gives none.
    pub file: String,
    pub job_name: String,
    pub stage_code: Option<i64>,
    pub percent: Option<i64>,
    pub remaining_min: Option<i64>,
    pub layer: i64,
    pub layers: i64,
    /// The printer named its main state since this connection began.
    pub whole: bool,
    pub printer: Identity,
    /// The printer's report, within its limit. None while it is unreachable.
    pub printer_report: Option<Arc<Report>>,
    pub printer_report_cut: bool,
    /// Whole seconds since the printer last sent a status.
    pub report_age_s: u64,
    /// The number of a Prusa's ending that is told until a sync has carried it (`ending_told`).
    pub ending: Option<u64>,
}

impl Picture {
    pub fn to_json(&self) -> Map<String, Value> {
        let Value::Object(picture) = json!({
            "state": self.state.word(),
            "unrecognised": self.unrecognised,
            "file": self.file,
            "job_name": self.job_name,
            "stage_code": self.stage_code,
            "percent": self.percent,
            "remaining_min": self.remaining_min,
            "layer": self.layer,
            "layers": self.layers,
            "whole": self.whole,
            "printer": {
                "model": self.printer.model,
                "name": self.printer.name,
                "serial": self.printer.serial,
            },
            "printer_report": self.printer_report.as_deref(),
            "printer_report_cut": self.printer_report_cut,
            "report_age_s": self.report_age_s,
        }) else {
            unreachable!("it is an object")
        };
        picture
    }
}

/// `str(value or '')`.
fn said(report: &Report, key: &str) -> String {
    match report.get(key) {
        None | Some(Value::Null | Value::Bool(false)) => String::new(),
        Some(Value::Number(number)) if number.as_f64() == Some(0.0) => String::new(),
        Some(Value::Array(list)) if list.is_empty() => String::new(),
        Some(Value::Object(object)) if object.is_empty() => String::new(),
        Some(value) => words(value),
    }
}

/// A text as Python's `repr` shows it, for the line the relay reads.
pub fn quoted(text: &str) -> String {
    let quote = if text.contains('\'') && !text.contains('"') { '"' } else { '\'' };
    let mut out = String::from(quote);
    for one in text.chars() {
        match one {
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            one if one == quote => out.extend(['\\', one]),
            one if one.is_control() => out.push_str(&format!("\\x{:02x}", u32::from(one))),
            one => out.push(one),
        }
    }
    out.push(quote);
    out
}

/// The picture of one report, but for its age and for what is passed on of it.
fn picture_of(report: &Report) -> Picture {
    let number = |key: &str| report.get(key).and_then(whole_number);
    let whole = carries_main_state(report);
    let (state, unrecognised) = if whole {
        let main_state = words(&report["gcode_state"]);
        match state_of(&main_state) {
            Some(state) => (state, None),
            None => {
                let shown: String = main_state.chars().take(40).collect();
                (State::Unrecognised, Some(format!("gcode_state {}", quoted(&shown))))
            }
        }
    } else {
        (State::Unrecognised, Some("no main state (gcode_state) reported yet".into()))
    };
    // The H2S gives our name in `subtask_name`, without its extension, and in `gcode_file` the path
    // inside the file (SEEN), which names nothing a person knows.
    let job_name = said(report, "subtask_name");
    Picture {
        state,
        unrecognised,
        file: if job_name.is_empty() { said(report, "gcode_file") } else { job_name.clone() },
        job_name,
        stage_code: number("stg_cur"),
        percent: number("mc_percent"),
        remaining_min: number("mc_remaining_time"),
        layer: number("layer_num").unwrap_or(0),
        layers: number("total_layer_num").unwrap_or(0),
        whole,
        ..Picture::default()
    }
}

// -- the filament slots ------------------------------------------------------------------------

/// What a report says of an AMS slot.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Slot {
    Holds,
    Empty,
    /// Why, in a word.
    NotKnown(&'static str),
}

/// The slot by one path only, `ams.ams[].tray[]`, with units and trays found by their `id`. BELIEVED:
/// the tray of an empty slot has no `tray_type`.
pub fn slot_look(report: &Report, unit: u8, slot: u8) -> Slot {
    let is = |entry: &&Value, number: u8| match &entry["id"] {
        Value::String(text) => text.trim() == number.to_string(),
        id => id.as_i64() == Some(number.into()),
    };
    let Some(units) = report.get("ams").and_then(|ams| ams.get("ams")).and_then(Value::as_array) else {
        return Slot::NotKnown("no_units");
    };
    let Some(unit) = units.iter().find(|entry| is(entry, unit)) else {
        return Slot::NotKnown("unit_not_listed");
    };
    let trays = unit["tray"].as_array().into_iter().flatten();
    match trays.into_iter().find(|entry| is(entry, slot)).map(|tray| &tray["tray_type"]) {
        None => Slot::NotKnown("slot_not_listed"),
        Some(kind) if kind.is_null() || kind == "" => Slot::Empty,
        Some(_) => Slot::Holds,
    }
}

/// Why a job is not started.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Refusal {
    pub code: &'static str,
    pub reason: &'static str,
    pub detail: String,
}

/// The refusal of a start from `source` by the whole report read before it.
fn source_refusal(report: &Report, source: Option<Source>) -> Option<Refusal> {
    let Some(Source::Ams { unit, slot }) = source else { return None };
    let named = format!("AMS unit {unit} slot {slot}");
    match slot_look(report, unit, slot) {
        Slot::Holds => None,
        Slot::Empty => Some(Refusal {
            code: "delivery.filament_source_empty",
            reason: "the chosen filament slot holds no spool",
            detail: format!(
                "{named} has no material in the printer's whole report before the start; not started"
            ),
        }),
        Slot::NotKnown(why) => Some(Refusal {
            code: "delivery.filament_source_gone",
            reason: "the printer no longer reports the chosen filament source",
            detail: format!(
                "{named} is not in the printer's whole report before the start ({why}); not started"
            ),
        }),
    }
}

/// What the link says before a start.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum BeforeStart {
    Ready,
    Refused(Refusal),
    /// The job was cancelled or the connector is stopping, and nothing was found.
    Interrupted,
}

// -- the gap between whole reports -------------------------------------------------------------

/// At most one request for a whole report in `every_s` seconds, but for a start's, which goes at once. Any
/// other that comes sooner is held, and goes at the first `tick` after the gap. Many held are one.
#[derive(Clone, Debug, PartialEq)]
pub struct WholeReportGate {
    pub every_s: f64,
    held: bool,
    last: Option<f64>,
}

impl WholeReportGate {
    pub fn new(every_s: f64) -> Self {
        Self { every_s, held: false, last: None }
    }

    /// Whether a request goes now. The caller then sends it; it counts, whatever becomes of it.
    pub fn ask(&mut self, now: f64) -> bool {
        self.hold();
        self.tick(now)
    }

    /// Hold a request that cannot go now.
    pub fn hold(&mut self) {
        self.held = true;
    }

    /// Whether a held request goes now.
    pub fn tick(&mut self, now: f64) -> bool {
        let goes = self.held && self.last.is_none_or(|last| now - last >= self.every_s);
        if goes {
            self.goes(now);
        }
        goes
    }

    /// A request goes now, whatever the gap. The gap begins anew, and one that was held is this one.
    pub fn goes(&mut self, now: f64) {
        self.last = Some(now);
        self.held = false;
    }
}

// -- the printer's family ----------------------------------------------------------------------

/// What a sync answer names of the printer's model (`printer_family`).
#[derive(Clone, Debug, Default, PartialEq)]
struct Family {
    /// Nobody saw a printer of this model do what is believed of it, so what it says is noted.
    believed: bool,
    start_address: StartAddress,
    folder: String,
    reports_whole: bool,
    every_s: Option<f64>,
}

impl Family {
    fn read(family: &Value) -> Self {
        Self {
            believed: family["standing"] == "believed",
            start_address: if family["start_address"] == "sdcard" {
                StartAddress::Sdcard
            } else {
                StartAddress::Store
            },
            folder: folder(family["upload_folder"].as_str().unwrap_or_default()),
            reports_whole: family["reports"] == "whole" || family["reports"] == "prusalink",
            every_s: family["whole_report_every_s"].as_f64().filter(|seconds| *seconds > 0.0),
        }
    }
}

/// The folder as it stands before a file's name. One that climbs or names a drive is not followed.
fn folder(named: &str) -> String {
    let named = named.trim().trim_matches('/');
    let unusable = named.is_empty() || named.contains("..") || named.contains(['\\', ':']);
    if unusable { String::new() } else { format!("{named}/") }
}

// -- the printer's replies ---------------------------------------------------------------------

/// The replies to the last command of a kind, from when it was handed over.
#[derive(Clone, Default)]
struct Replies {
    /// The command's `sequence_id`. None before the first.
    sequence: Option<String>,
    kept: Vec<Fields>,
}

impl Replies {
    fn to(sequence: u64) -> Self {
        Self { sequence: Some(sequence.to_string()), kept: Vec::new() }
    }

    /// Keep one. False when nothing was asked, so that it is not this connector's.
    fn hear(&mut self, reply: Fields) -> bool {
        if self.sequence.is_none() {
            return false;
        }
        self.kept.push(reply);
        if self.kept.len() > REPLIES_KEPT {
            self.kept.remove(0);
        }
        true
    }
}

/// The `print` of a message when it is the printer's reply to one of these commands.
fn reply_to<'a>(print: &'a Report, commands: &[&str]) -> Option<&'a Report> {
    let command = print.get("command")?.as_str()?;
    (commands.contains(&command) && print.contains_key("result")).then_some(print)
}

fn cut(text: &str) -> String {
    text.chars().take(REPLY_TEXT_LIMIT).collect()
}

/// A reply as the relay is told of it: its plain fields.
fn reply_fields(print: &Report) -> Fields {
    let plain = |key: &str| match print.get(key)? {
        Value::String(text) => Some(cut(text).into()),
        value @ Value::Bool(_) => Some(value.clone()),
        value => value.as_i64().filter(|n| (-MOST_IN_A_REPLY..=MOST_IN_A_REPLY).contains(n)).map(Value::from),
    };
    let keys = ["result", "reason", "err_code", "sequence_id", "is_from_mqtt"];
    keys.into_iter().filter_map(|key| Some((key.to_owned(), plain(key)?))).collect()
}

/// The model the printer names in its answer to the question for it, without the maker's name.
fn model_in(document: &Value) -> Option<String> {
    let info = &document["info"];
    let modules =
        info[model_answer::MODULES].as_array().filter(|_| info["command"] == model_answer::COMMAND)?;
    let named = modules
        .iter()
        .filter(|module| module["name"] == model_answer::MODULE_NAME)
        .filter_map(|module| module[model_answer::FIELD].as_str())
        .find(|named| !named.trim().is_empty())?;
    let model: String = without_maker(named.trim()).chars().take(64).collect();
    (!model.is_empty()).then_some(model)
}

fn without_maker(named: &str) -> &str {
    let after = |text: &'_ str, word: &str| {
        text.get(..word.len()).filter(|start| start.eq_ignore_ascii_case(word)).map(|_| word.len())
    };
    let rest = after(named, "bambu").map(|end| named[end..].trim_start());
    let rest = rest.and_then(|rest| after(rest, "lab").map(|end| &rest[end..]));
    // "Bambu Labour" names no maker, and neither does "Bambu Lab" alone.
    rest.filter(|rest| rest.starts_with(char::is_whitespace)).map_or(named, str::trim_start)
}

/// The first line of a text, for a note.
fn one_line(text: &str) -> String {
    text.lines().next().unwrap_or_default().chars().take(200).collect()
}

// -- the link ----------------------------------------------------------------------------------

/// Who hears the printer beside the link. Called with no lock held, on the port's own thread.
pub trait Hears: Send + Sync {
    /// Everything a connection says but a message, with how long ago the printer last sent a status,
    /// in whole seconds. At `Connected` the picture is no longer whole.
    fn event(&self, _event: &PrinterEvent, _report_age_s: Option<u64>) {}
    /// Each message as the printer sent it, JSON or not, and the time on the computer's clock.
    fn message(&self, _payload: &[u8], _at: f64) {}
    /// After each status, once the picture holds it.
    fn status(&self) {}
    /// In place of `status`: a Prusa's PrusaLink answers, and has no printer.
    fn without_printer(&self) {}
}

/// Nobody.
pub struct Unheard;

impl Hears for Unheard {}

/// What a link stands on.
pub struct Around {
    pub port: Arc<dyn PrinterPort>,
    pub clock: Arc<dyn Clock>,
    pub chance: Arc<dyn Chance>,
    pub tell: Arc<dyn Tell>,
    pub hears: Arc<dyn Hears>,
    /// The gap between two whole reports until the printer's family is named, and the most it may be
    /// after (`Timing`).
    pub whole_report_s: f64,
    /// The longest wait for the printer before a start (`Timing`).
    pub printer_wait_s: f64,
}

pub struct PrinterLink {
    around: Around,
    me: Weak<PrinterLink>,
    state: Mutex<Inside>,
}

struct Inside {
    place: Place,
    model: Option<String>,
    name: Option<String>,
    /// Between `connect` and `disconnect`.
    open: bool,
    connected: bool,
    /// The report as merged since this connection began: what is passed on.
    merged: Merged,
    /// The `print` of every status since `connect`, merged one level deep and kept across a loss: what
    /// the picture's own figures are read from, as the Python connector's library keeps them.
    figures: Report,
    whole: bool,
    /// When the last status came, and when the first picture was taken.
    status_at: Option<Moment>,
    first_look_at: Option<Moment>,
    cut_said: bool,
    gate: WholeReportGate,
    /// None until a sync answer names one, be it as not known. A PenguinSlicer that names none knows
    /// only the H2S.
    family: Option<Family>,
    /// How many messages named the main state, how many whole reports were asked for, and the first
    /// figure when the last was asked for.
    main_states: u64,
    asks: u64,
    main_states_at_ask: u64,
    sequence: u64,
    started: Option<String>,
    start_answer: Option<Fields>,
    stop: Replies,
    warning: Replies,
    replies_heard: u64,
    /// The answer to the question for the model, until it is noted.
    model_answer: Option<String>,
    /// A Prusa's own reading, in place of `merged` and `figures`.
    prusa: Option<Reading>,
}

impl Inside {
    fn believed(&self) -> bool {
        self.family.as_ref().is_some_and(|family| family.believed)
    }

    fn folder(&self) -> String {
        self.family.as_ref().map(|family| family.folder.clone()).unwrap_or_default()
    }

    /// Whether a request for a whole report goes now. While there is no connection it is held, unlike in
    /// the Python connector: it would reach nobody and use up the gap.
    fn ask(&mut self, now: f64) -> bool {
        self.gate.hold();
        self.tick(now)
    }

    /// Whether a held one goes now.
    fn tick(&mut self, now: f64) -> bool {
        let goes = self.connected && self.gate.tick(now);
        if goes {
            self.count_ask();
        }
        goes
    }

    /// Whether a start's request goes now: at once, unless there is no connection.
    fn ask_for_start(&mut self, now: f64) -> bool {
        if self.connected {
            self.gate.goes(now);
            self.count_ask();
        }
        self.connected
    }

    fn count_ask(&mut self) {
        self.asks += 1;
        self.main_states_at_ask = self.main_states;
    }

    fn next_sequence(&mut self) -> u64 {
        self.sequence += 1;
        self.sequence
    }

    fn age_s(&self, clock: &dyn Clock) -> Option<u64> {
        self.status_at.map(|at| clock.since(at).max(0.0) as u64)
    }

    /// A note, its texts cleaned of the access code.
    fn note(&self, kind: &'static str, text: String, fields: Value) -> Note {
        let code = &self.place.access_code;
        let clean =
            |text: String| if code.len() >= 4 { text.replace(code.as_str(), ACCESS_CODE_MARK) } else { text };
        let Value::Object(fields) = fields else { unreachable!("the fields are an object") };
        let fields = fields.into_iter().map(|(name, value)| match value {
            Value::String(text) => (name, clean(text).into()),
            value => (name, value),
        });
        Note { kind, text: clean(text), fields: fields.collect() }
    }

    /// The model's answer, once its family is known to be a believed one.
    fn note_model_answer(&mut self) -> Option<Note> {
        if !self.believed() {
            return None;
        }
        let answer = self.model_answer.take()?;
        let text = format!("the printer answered the model question: {answer}");
        Some(self.note("believed_model_answer", text, json!({ "answer": answer })))
    }

    /// Merge a status into the figures. False when the message is no object of objects: then the
    /// Python connector's library stops at it, and it is no status.
    fn take_figures(&mut self, document: &Value) -> bool {
        let Value::Object(parts) = document else { return false };
        for (name, part) in parts {
            let Value::Object(part) = part else { return false };
            if name == "print" {
                self.figures.extend(part.iter().map(|(key, value)| (key.clone(), value.clone())));
            }
        }
        true
    }

    /// Keep the printer's replies in this message.
    fn hear_replies(&mut self, print: &Report, notes: &mut Vec<Note>) {
        if let Some(reply) = reply_to(print, &["stop"]) {
            self.replies_heard += u64::from(self.stop.hear(reply_fields(reply)));
        }
        let answers = [WarningAnswer::TryAgain, WarningAnswer::Ignore].map(warning_command);
        if let Some(reply) = reply_to(print, &answers)
            && self.warning.hear(reply_fields(reply))
        {
            self.replies_heard += 1;
            let text = python_json::text(reply);
            let line = format!("the printer answered: {text}");
            notes.push(self.note("warning_answer_reply", line, json!({ "message": text })));
        }
        if let Some(reply) = reply_to(print, &["project_file"])
            && self.started.is_some()
        {
            let texts: Fields = ["result", "reason"]
                .into_iter()
                .filter_map(|key| Some((key.to_owned(), cut(reply.get(key)?.as_str()?).into())))
                .collect();
            let mut answer = Fields::from_iter([("command".to_owned(), "project_file".into())]);
            answer.extend(texts.clone());
            if self.believed() {
                let line = format!("the printer answered the start: {}", python_json::text(&answer));
                notes.push(self.note("believed_model_start_answer", line, texts.into()));
            }
            self.start_answer = Some(answer);
        }
    }
}

struct Note {
    kind: &'static str,
    text: String,
    fields: Fields,
}

impl PrinterLink {
    /// A link not yet connected. `model` and `name` are those of the settings, None when not known.
    pub fn new(around: Around, place: Place, model: Option<String>, name: Option<String>) -> Arc<Self> {
        let inside = Inside {
            prusa: place.is_prusa().then(Reading::default),
            place,
            model,
            name,
            open: false,
            connected: false,
            merged: Merged::default(),
            figures: Report::new(),
            whole: false,
            status_at: None,
            first_look_at: None,
            cut_said: false,
            gate: WholeReportGate::new(around.whole_report_s),
            family: None,
            main_states: 0,
            asks: 0,
            main_states_at_ask: 0,
            // Far from the small counts of the printer's own screen.
            sequence: FIRST_SEQUENCE + around.chance.below(FIRST_SEQUENCE),
            started: None,
            start_answer: None,
            stop: Replies::default(),
            warning: Replies::default(),
            replies_heard: 0,
            model_answer: None,
        };
        Arc::new_cyclic(|me| Self { around, me: me.clone(), state: Mutex::new(inside) })
    }

    fn state(&self) -> MutexGuard<'_, Inside> {
        self.state.lock().unwrap_or_else(PoisonError::into_inner)
    }

    fn tell(&self, notes: impl IntoIterator<Item = Note>) {
        for note in notes {
            self.around.tell.note(note.kind, &note.text, note.fields);
        }
    }

    // -- the connection -------------------------------------------------------------------------

    /// Begin to connect. The picture begins anew; its age does not.
    pub fn connect(&self) {
        let place = {
            let mut state = self.state();
            state.open = true;
            state.connected = false;
            state.merged = Merged::default();
            state.figures = Report::new();
            state.whole = false;
            state.place.clone()
        };
        let me = self.me.clone();
        let hear = move |event| {
            if let Some(link) = me.upgrade() {
                link.hear(event);
            }
        };
        self.around.port.connect(&place, Arc::new(hear));
    }

    pub fn disconnect(&self) {
        self.around.port.disconnect();
        let mut state = self.state();
        state.open = false;
        state.connected = false;
    }

    /// Use the printer at another address from now on.
    pub fn move_to(&self, host: &str) {
        self.state().place.host = host.to_owned();
        self.again();
    }

    /// Log in with another access code from now on.
    pub fn use_access_code(&self, access_code: &str) {
        self.state().place.access_code = access_code.to_owned();
        self.again();
    }

    /// Use the printer with another address, port, username or password from now on.
    pub fn use_place(&self, place: &Place) {
        self.state().place = place.clone();
        self.again();
    }

    fn again(&self) {
        if self.state().open {
            self.disconnect();
            self.connect();
        }
    }

    fn hear(&self, event: PrinterEvent) {
        if let PrinterEvent::Message(payload) = event {
            return self.hear_message(&payload);
        }
        let now = self.around.clock.now();
        let connected = matches!(event, PrinterEvent::Connected { .. });
        let (age_s, asks) = {
            let mut state = self.state();
            match event {
                PrinterEvent::Connected { .. } => {
                    state.connected = true;
                    state.merged = Merged::default();
                    state.whole = false;
                    if let Some(prusa) = &mut state.prusa {
                        prusa.begin();
                    }
                }
                PrinterEvent::Attempting | PrinterEvent::Failed { .. } | PrinterEvent::Lost { .. } => {
                    state.connected = false;
                }
                _ => {}
            }
            (state.age_s(&*self.around.clock), connected && state.ask(now))
        };
        self.around.hears.event(&event, age_s);
        if connected {
            self.around.port.ask_model();
        }
        if asks {
            self.around.port.ask_report();
        }
    }

    fn hear_message(&self, payload: &[u8]) {
        let (now, wall) = (self.around.clock.now(), self.around.clock.wall());
        let document = python_json::read(payload).unwrap_or_default();
        if self.state().prusa.is_some() {
            return self.hear_prusa(payload, &document, wall);
        }
        let mut notes = Vec::new();
        let (asks, status) = {
            let mut state = self.state();
            let mut asks = false;
            let mut main_state = false;
            if let Some(Value::Object(print)) = document.get("print") {
                main_state = carries_main_state(print);
                state.main_states += u64::from(main_state);
                let wants = state.merged.take(print.clone());
                if let Some(text) = wants.note {
                    notes.push(state.note("printer_report_form", text, json!({})));
                }
                asks = wants.whole_report && state.ask(now);
                state.hear_replies(print, &mut notes);
            }
            if let Some(model) = model_in(&document) {
                state.model = Some(model);
                state.model_answer = Some(python_json::text(&document));
                notes.extend(state.note_model_answer());
            }
            let status = state.take_figures(&document);
            if status {
                state.status_at = Some(self.around.clock.moment());
                state.whole |= main_state;
            }
            (asks, status)
        };
        self.tell(notes);
        if asks {
            self.around.port.ask_report();
        }
        self.around.hears.message(payload, wall);
        if status {
            self.around.hears.status();
        }
    }

    fn hear_prusa(&self, payload: &[u8], document: &Value, wall: f64) {
        let (status, without) = {
            let mut state = self.state();
            let Some(prusa) = &mut state.prusa else { return };
            let status = prusa.hear(document) == prusalink_report::Heard::Status;
            let without = prusa.is_without_printer();
            if status {
                state.status_at = Some(self.around.clock.moment());
            }
            (status, without)
        };
        self.around.hears.message(payload, wall);
        if status && without {
            self.around.hears.without_printer();
        } else if status {
            self.around.hears.status();
        }
    }

    /// A sync that carried this ending of a Prusa's print was answered.
    pub fn ending_told(&self, ending: u64) {
        if let Some(prusa) = &mut self.state().prusa {
            prusa.told(ending);
        }
    }

    // -- what the printer is ----------------------------------------------------------------------

    /// Where the printer is now, with its secrets.
    pub fn place(&self) -> Place {
        self.state().place.clone()
    }

    pub fn identity(&self) -> Identity {
        let state = self.state();
        Identity { model: state.model.clone(), name: state.name.clone(), serial: state.place.serial.clone() }
    }

    pub fn set_model(&self, model: &str) {
        self.state().model = Some(model.to_owned());
    }

    pub fn set_name(&self, name: &str) {
        self.state().name = Some(name.to_owned());
    }

    /// The printer's family as a sync answer names it: an object, or None while its model is not
    /// known.
    pub fn take_family(&self, family: Option<&Value>) {
        let family = family.map(Family::read).unwrap_or_default();
        let note = {
            let mut state = self.state();
            let most = self.around.whole_report_s;
            state.gate.every_s = family.every_s.map_or(most, |every| every.min(most));
            state.family = Some(family);
            state.note_model_answer()
        };
        self.tell(note);
    }

    /// The gap between two whole reports now, in seconds.
    pub fn whole_report_gap_s(&self) -> f64 {
        self.state().gate.every_s
    }

    // -- the picture --------------------------------------------------------------------------------

    /// Ask the printer for its whole report, now or when the gap allows.
    pub fn whole_report(&self) {
        let now = self.around.clock.now();
        let asks = self.state().ask(now);
        if asks {
            self.around.port.ask_report();
        }
    }

    /// Send a request that was held, once its gap has ended.
    fn tick(&self) {
        let asks = self.state().tick(self.around.clock.now());
        if asks {
            self.around.port.ask_report();
        }
    }

    /// The printer now. Its age goes on across a loss, so old figures never come back as new.
    pub fn picture(&self) -> Picture {
        self.tick();
        let clock = &self.around.clock;
        let mut note = None;
        let mut state = self.state();
        let first_look_at = *state.first_look_at.get_or_insert_with(|| clock.moment());
        let mut picture = Picture::default();
        if let Some(prusa) = &state.prusa {
            picture = prusa.picture().filter(|_| state.connected).unwrap_or_default();
        } else if state.connected && !state.figures.is_empty() {
            let merged = state.merged.report().clone();
            let (report, cut) = printer_report::bounded(&merged, printer_report::LIMIT);
            picture = picture_of(&state.figures);
            picture.whole &= state.whole;
            (picture.printer_report, picture.printer_report_cut) = (Some(report), cut);
            if cut && !state.cut_said {
                let bytes = printer_report::size(&merged);
                let text = format!(
                    "the printer's report is {bytes} bytes, past the {} passed whole; only the keys of the \
                     contract's keep list go to the server",
                    printer_report::LIMIT
                );
                note = Some(state.note("printer_report_cut", text, json!({ "bytes": bytes })));
            }
        }
        // Said again only after one has fitted.
        state.cut_said = picture.printer_report_cut;
        picture.printer = Identity {
            model: state.model.clone(),
            name: state.name.clone(),
            serial: state.place.serial.clone(),
        };
        picture.report_age_s = clock.since(state.status_at.unwrap_or(first_look_at)).max(0.0) as u64;
        drop(state);
        self.tell(note);
        picture
    }

    /// The whole report as merged, or an empty one while the printer is unreachable.
    pub fn current_report(&self) -> Arc<Report> {
        let state = self.state();
        if let Some(prusa) = &state.prusa {
            prusa.report()
        } else if state.connected && !state.figures.is_empty() {
            state.merged.report().clone()
        } else {
            Arc::default()
        }
    }

    /// Whether a job that names `source` may go on to its start, asked before the start gate. A printer
    /// that sends its whole report each time may. Any other is asked for one, once and whatever the gap, and
    /// the slot is looked for in what came after that, since a slot may have been emptied after the user
    /// chose it. `interrupted` ends the wait.
    pub fn before_start(&self, source: Option<Source>, interrupted: &dyn Fn() -> bool) -> BeforeStart {
        let asks = {
            let state = self.state();
            if state.family.as_ref().is_none_or(|family| family.reports_whole) {
                return BeforeStart::Ready;
            }
            state.asks
        };
        let waited = self.around.printer_wait_s;
        let deadline = self.around.clock.now() + waited;
        loop {
            let goes = {
                let mut state = self.state();
                if state.asks > asks && state.main_states > state.main_states_at_ask {
                    let refusal = source_refusal(state.merged.report(), source);
                    return refusal.map_or(BeforeStart::Ready, BeforeStart::Refused);
                }
                // Once. With no connection, as soon as there is one.
                state.asks == asks && state.ask_for_start(self.around.clock.now())
            };
            if goes {
                self.around.port.ask_report();
            }
            if interrupted() {
                return BeforeStart::Interrupted;
            }
            let now = self.around.clock.now();
            if now >= deadline {
                return BeforeStart::Refused(Refusal {
                    code: "delivery.printer_unreachable_at_start",
                    reason: "the printer did not answer the request for its whole report before the start",
                    detail: format!(
                        "no whole report from the printer in the {waited} s after it was asked for one \
                         before the start; not started"
                    ),
                });
            }
            self.around.clock.sleep(BEFORE_START_POLL_S.min(deadline - now));
            self.tick();
        }
    }

    // -- what is sent ---------------------------------------------------------------------------------

    /// Start a file that was uploaded. `named` is the job's own `print_from`, `build_plate` its own too.
    pub fn start(&self, name: &str, named: Option<Source>, build_plate: Option<&str>) -> Sent {
        let command = {
            let mut state = self.state();
            state.started = Some(job_in_name(name).unwrap_or(name).to_owned());
            state.start_answer = None;
            let address = state.family.as_ref().map(|family| family.start_address).unwrap_or_default();
            Command::Start {
                name: name.to_owned(),
                named,
                build_plate: build_plate.map(str::to_owned),
                address,
            }
        };
        let sent = self.around.port.send(&command);
        let note = {
            let mut state = self.state();
            if let Sent::Answered { status, text, .. } = &sent {
                let answer = json!({
                    "command": "prusalink_start", "result": status.to_string(), "reason": cut(text),
                });
                state.start_answer = answer.as_object().cloned();
            }
            (sent.handed_over() && state.believed() && state.prusa.is_none()).then(|| {
                let message = message(&command);
                let text = python_json::text(&message);
                let fields = json!({"message": text, "url": message["print"]["url"]});
                state.note("believed_model_start", format!("the start as published: {text}"), fields)
            })
        };
        self.tell(note);
        sent
    }

    /// Stop the print. Which print, and whether, is for the run loop to say.
    pub fn stop(&self) -> Sent {
        let sent = self.send_for_reply(|state| &mut state.stop, |sequence| Command::Stop { sequence });
        if let Sent::Answered { ok, status, text } = &sent {
            // The answer to the request itself, where a Bambu Lab printer sends a message of its own.
            let result = if *ok { "SUCCESS" } else { "FAIL" };
            let reason = cut(format!("{status} {text}").trim());
            let reply = Fields::from_iter([
                ("result".to_owned(), result.into()),
                ("reason".to_owned(), reason.into()),
            ]);
            let mut state = self.state();
            state.stop = Replies { sequence: None, kept: vec![reply] };
            state.replies_heard += 1;
        }
        sent
    }

    /// Answer the warning a print paused on, with the `print_error` and `job_id` of the report the
    /// answer rests on.
    pub fn answer_warning(&self, answer: WarningAnswer, print_error: i64, job_id: &str) -> Sent {
        let job_id = job_id.to_owned();
        self.send_for_reply(
            |state| &mut state.warning,
            |sequence| Command::AnswerWarning { answer, print_error, job_id, sequence },
        )
    }

    /// Send a command whose replies are kept. The earlier one's stay when nothing went.
    fn send_for_reply(
        &self,
        replies: impl Fn(&mut Inside) -> &mut Replies,
        command: impl FnOnce(u64) -> Command,
    ) -> Sent {
        let (command, earlier) = {
            let mut state = self.state();
            let sequence = state.next_sequence();
            (command(sequence), std::mem::replace(replies(&mut state), Replies::to(sequence)))
        };
        let sent = self.around.port.send(&command);
        if !sent.handed_over() {
            *replies(&mut self.state()) = earlier;
        }
        sent
    }

    pub fn switch_light(&self, light: &'static str, on: bool) -> Sent {
        let sequence = self.state().next_sequence();
        self.around.port.send(&Command::Light { light, on, sequence })
    }

    /// The printer's answer to the start of this delivery job, for its acknowledgement: `command`,
    /// `result` and `reason` as heard.
    pub fn start_answer(&self, job: &str) -> Option<Fields> {
        let state = self.state();
        state.start_answer.clone().filter(|_| state.started.as_deref() == Some(job))
    }

    /// The last stop's `sequence_id` and the replies since it, oldest first.
    pub fn stop_answers(&self) -> (Option<String>, Vec<Fields>) {
        let stop = self.state().stop.clone();
        (stop.sequence, stop.kept)
    }

    /// The same of the last warning answer.
    pub fn warning_replies(&self) -> (Option<String>, Vec<Fields>) {
        let warning = self.state().warning.clone();
        (warning.sequence, warning.kept)
    }

    /// How many replies to a stop or a warning answer were heard in all. When it rises, there is
    /// something to tell PenguinSlicer.
    pub fn replies_heard(&self) -> u64 {
        self.state().replies_heard
    }

    /// Send a file into the folder of the printer's family.
    pub fn upload(&self, file: &std::path::Path, name: &str, watching: &Watching) -> Uploaded {
        let folder = self.state().folder();
        let uploaded = self.around.port.upload(&Upload { file, name, folder: &folder }, watching);
        let note = {
            let state = self.state();
            uploaded.listing.as_deref().filter(|_| state.believed()).map(|entry| {
                let entry = one_line(entry);
                let text = format!("the printer lists the file just sent: {entry}");
                state.note("believed_model_listing", text, json!({ "entry": entry }))
            })
        };
        self.tell(note);
        uploaded
    }

    /// Remove a file from that folder.
    pub fn delete(&self, name: &str) -> (Removal, String) {
        let folder = self.state().folder();
        self.around.port.delete(&folder, name)
    }
}

#[cfg(test)]
mod tests {
    use std::path::Path;

    use super::*;
    use crate::fakes::{Asked, FakeChance, FakeClock, FakePort, FakeTell, Folder, Told};
    use crate::ports::{ConnectReason, Ports, Spent};

    const NAME: &str = "part-j8f3a2c1.gcode.3mf";
    const CODE: &str = "secret-code-1";

    /// What a link's hearer heard, in a word each.
    #[derive(Default)]
    struct Heard(Mutex<Vec<String>>);

    impl Hears for Heard {
        fn event(&self, event: &PrinterEvent, report_age_s: Option<u64>) {
            let kind = format!("{event:?}");
            let kind = kind.split([' ', '(']).next().unwrap().to_owned();
            self.0.lock().unwrap().push(format!("{kind} {report_age_s:?}"));
        }

        fn message(&self, payload: &[u8], at: f64) {
            self.0.lock().unwrap().push(format!("{} at {at}", String::from_utf8_lossy(payload)));
        }

        fn status(&self) {
            self.0.lock().unwrap().push("status".into());
        }
    }

    struct Kit {
        clock: Arc<FakeClock>,
        port: Arc<FakePort>,
        tell: Arc<FakeTell>,
        heard: Arc<Heard>,
        link: Arc<PrinterLink>,
    }

    fn kit() -> Kit {
        let clock = FakeClock::new();
        let (port, tell, heard) = (FakePort::new(), FakeTell::new(&clock), Arc::new(Heard::default()));
        let around = Around {
            port: port.clone(),
            clock: clock.clone(),
            chance: FakeChance::new(&[0.5]),
            tell: tell.clone(),
            hears: heard.clone(),
            whole_report_s: 300.0,
            printer_wait_s: 600.0,
        };
        let place = Place {
            host: "192.0.2.5".into(),
            ports: Ports::default(),
            serial: "MADEUPSERIAL001".into(),
            access_code: CODE.into(),
            ..Place::default()
        };
        let link = PrinterLink::new(around, place, None, None);
        Kit { clock, port, tell, heard, link }
    }

    /// A link that is connected, and of a printer of this family.
    fn connected(family: Option<Value>) -> Kit {
        let kit = kit();
        kit.link.connect();
        if let Some(family) = family {
            kit.link.take_family(Some(&family));
        }
        kit.logs_in();
        kit
    }

    fn h2s() -> Value {
        json!({"standing": "seen", "start_address": "store", "upload_folder": "",
               "whole_report_every_s": 3, "reports": "whole"})
    }

    fn p1() -> Value {
        json!({"standing": "believed", "start_address": "sdcard", "upload_folder": "",
               "whole_report_every_s": 300, "reports": "changes"})
    }

    impl Kit {
        fn logs_in(&self) {
            self.port.says(PrinterEvent::Connected { tls_version: None });
        }

        fn loses(&self) {
            self.port.says(PrinterEvent::Lost { detail: String::new() });
        }

        fn prints(&self, print: Value) {
            self.port.reports(&json!({ "print": print }));
        }

        /// The requests for a whole report so far.
        fn asks(&self) -> usize {
            self.port.asked().iter().filter(|asked| **asked == Asked::Report).count()
        }

        fn notes(&self) -> Vec<(String, String, Fields)> {
            let of = |told| match told {
                Told::Note { kind, text, fields } => Some((kind, text, fields)),
                _ => None,
            };
            self.tell.told().into_iter().filter_map(of).collect()
        }

        fn note_kinds(&self) -> Vec<String> {
            self.notes().into_iter().map(|(kind, ..)| kind).collect()
        }
    }

    fn fields(value: Value) -> Fields {
        let Value::Object(fields) = value else { panic!() };
        fields
    }

    // -- the picture ----------------------------------------------------------------------------

    fn read(report: Value) -> Picture {
        picture_of(&fields(report))
    }

    #[test]
    fn the_main_state_alone_says_what_the_printer_does() {
        for (main_state, state) in [
            ("IDLE", State::Idle),
            ("PREPARE", State::Running),
            ("running", State::Running),
            ("PAUSE", State::Paused),
            ("FINISH", State::Finished),
            ("FAILED", State::Error),
            ("UNKNOWN", State::Unrecognised),
        ] {
            let faulty = json!({"gcode_state": main_state, "stg_cur": 17, "print_error": 117473297,
                                "hms": [{"attr": 1, "code": 65537}]});
            let picture = read(faulty);
            assert_eq!((picture.state, picture.unrecognised, picture.whole), (state, None, true));
        }
    }

    #[test]
    fn a_main_state_not_known_or_not_named_is_unrecognised_and_shown() {
        let shown = |report| {
            let picture = read(report);
            assert_eq!(picture.state, State::Unrecognised);
            (picture.unrecognised.unwrap(), picture.whole)
        };
        assert_eq!(shown(json!({"gcode_state": "O'K\n"})), ("gcode_state \"O'K\\n\"".into(), true));
        assert_eq!(shown(json!({"gcode_state": 7})), ("gcode_state '7'".into(), true));
        let long = shown(json!({"gcode_state": "x".repeat(60)})).0;
        assert_eq!(long, format!("gcode_state '{}'", "x".repeat(40)));
        for none in [json!({"mc_percent": 43}), json!({"gcode_state": null}), json!({"gcode_state": ""})] {
            assert_eq!(shown(none), ("no main state (gcode_state) reported yet".into(), false));
        }
    }

    #[test]
    fn figures_are_numbers_or_none() {
        let picture = read(json!({"gcode_state": "RUNNING", "stg_cur": "4", "mc_percent": "x",
            "mc_remaining_time": 31.9, "layer_num": null, "total_layer_num": 210,
            "subtask_name": "", "gcode_file": "/data/Metadata/plate_1.gcode"}));
        assert_eq!((picture.stage_code, picture.percent, picture.remaining_min), (Some(4), None, Some(31)));
        assert_eq!((picture.layer, picture.layers), (0, 210));
        assert_eq!((picture.file.as_str(), picture.job_name.as_str()), ("/data/Metadata/plate_1.gcode", ""));
    }

    #[test]
    fn the_printer_is_unreachable_until_it_speaks_and_while_it_is_lost() {
        let kit = kit();
        let unreachable = |kit: &Kit| {
            let picture = kit.link.picture();
            assert_eq!(
                (picture.state, picture.whole, picture.printer_report),
                (State::Unreachable, false, None)
            );
            assert!(kit.link.current_report().is_empty());
        };
        unreachable(&kit);
        kit.link.connect();
        kit.logs_in();
        unreachable(&kit);
        kit.prints(json!({"gcode_state": "IDLE"}));
        assert_eq!(kit.link.picture().state, State::Idle);
        assert_eq!(kit.link.current_report()["gcode_state"], "IDLE");
        kit.loses();
        unreachable(&kit);
        kit.logs_in();
        assert_eq!(kit.link.picture().state, State::Idle, "the last figures come back");
        kit.link.disconnect();
        unreachable(&kit);
    }

    #[test]
    fn the_picture_is_whole_only_after_a_main_state_since_the_connection() {
        let kit = connected(None);
        kit.prints(json!({"mc_percent": 3}));
        assert!(!kit.link.picture().whole);
        kit.prints(json!({"gcode_state": "RUNNING"}));
        assert!(kit.link.picture().whole);
        kit.loses();
        kit.logs_in();
        kit.prints(json!({"mc_percent": 4}));
        let picture = kit.link.picture();
        assert_eq!((picture.state, picture.whole, picture.percent), (State::Running, false, Some(4)));
        let passed = picture.printer_report.unwrap();
        assert_eq!(Value::Object((*passed).clone()), json!({"mc_percent": 4}), "of this connection only");
    }

    #[test]
    fn the_age_is_that_of_the_last_status_across_a_loss() {
        let kit = kit();
        let age = || kit.link.picture().report_age_s;
        assert_eq!(age(), 0);
        kit.clock.advance(5.5);
        assert_eq!(age(), 5, "from the first look");
        kit.link.connect();
        kit.logs_in();
        kit.prints(json!({"gcode_state": "IDLE"}));
        assert_eq!(age(), 0);
        kit.clock.advance(7.0);
        kit.port.says(PrinterEvent::Message(b"[1]".to_vec()));
        kit.port.reports(&json!({"print": 5}));
        assert_eq!(age(), 7, "neither is a status");
        kit.link.disconnect();
        kit.clock.advance(3.0);
        kit.link.connect();
        kit.logs_in();
        assert_eq!(age(), 10);
        kit.port.reports(&json!({"system": {}}));
        assert_eq!(age(), 0, "any document of the printer's is");
    }

    #[test]
    fn a_report_that_is_cut_is_noted_once_until_one_fits() {
        let kit = connected(None);
        let long = json!({"gcode_state": "IDLE", "net": "x".repeat(60_000)});
        for (print, notes) in
            [(long.clone(), 1), (long.clone(), 1), (json!({"gcode_state": "IDLE"}), 1), (long, 2)]
        {
            kit.prints(print);
            assert_eq!(kit.link.picture().printer_report_cut, kit.link.current_report().len() == 2);
            assert_eq!(kit.tell.noted("printer_report_cut").len(), notes);
        }
        let (_, text, fields) = kit.notes().remove(0);
        assert_eq!(fields["bytes"], 60_000 + r#"{"gcode_state": "IDLE", "net": ""}"#.len());
        assert!(text.contains("past the 49152 passed whole"), "{text}");
    }

    // -- what is heard ----------------------------------------------------------------------------

    #[test]
    fn everything_the_printer_says_reaches_the_hearer() {
        let kit = connected(None);
        kit.port.says(PrinterEvent::Message(b"not JSON".to_vec()));
        kit.prints(json!({"gcode_state": "IDLE"}));
        kit.clock.advance(4.9);
        kit.loses();
        kit.port.says(PrinterEvent::Failed {
            reason: ConnectReason::Timeout,
            detail: String::new(),
            next_try_s: None,
        });
        let wall = kit.clock.wall() - 4.9;
        let heard = kit.heard.0.lock().unwrap().clone();
        let message = format!("{{\"print\": {{\"gcode_state\": \"IDLE\"}}}} at {wall}");
        let expected = [
            "Connected None",
            &format!("not JSON at {wall}"),
            &message,
            "status",
            "Lost Some(4)",
            "Failed Some(4)",
        ];
        assert_eq!(heard, expected);
    }

    #[test]
    fn the_model_is_asked_at_each_connection_and_read_from_the_answer() {
        let kit = connected(None);
        assert!(kit.port.asked().contains(&Asked::Model));
        let answers = |modules: Value| {
            kit.port.reports(&json!({"info": {"command": "get_version", "module": modules}}));
            kit.link.identity().model
        };
        assert_eq!(answers(json!([{"name": "mc", "product_name": "x"}, {"name": "ota"}])), None);
        let named = |name: &str| answers(json!([{"name": "ota", "product_name": name}]));
        assert_eq!(named("Bambu Lab H2S").as_deref(), Some("H2S"));
        assert_eq!(named(" bambulab  X1 Carbon ").as_deref(), Some("X1 Carbon"));
        assert_eq!(named("Bambu Labour").as_deref(), Some("Bambu Labour"));
        assert_eq!(named("é").as_deref(), Some("é"));
        assert_eq!(named(" ").as_deref(), Some("é"), "nothing is no name");
    }

    #[test]
    fn another_address_or_access_code_connects_again() {
        let kit = kit();
        kit.link.move_to("192.0.2.6");
        assert_eq!(kit.port.asked(), [], "not before it is connected");
        kit.link.connect();
        kit.link.use_access_code("other-code");
        kit.link.move_to("192.0.2.7");
        let place = |host: &str, code: &str| {
            let (host, access_code) = (host.to_owned(), code.to_owned());
            Asked::Connect(Place { host, access_code, ..kit.link.place() })
        };
        let first = place("192.0.2.6", CODE);
        let second = place("192.0.2.6", "other-code");
        let third = place("192.0.2.7", "other-code");
        assert_eq!(kit.port.asked(), [first, Asked::Disconnect, second, Asked::Disconnect, third]);
    }

    // -- whole reports -----------------------------------------------------------------------------

    #[test]
    fn many_requests_within_the_gap_are_one_at_its_end() {
        let mut gate = WholeReportGate::new(10.0);
        assert!(!gate.tick(0.0) && gate.ask(0.0) && !gate.ask(1.0) && !gate.ask(9.9));
        assert!(!gate.tick(9.9) && gate.tick(10.0) && !gate.tick(30.0));
        assert!(gate.ask(30.0));
    }

    #[test]
    fn the_family_names_the_gap_up_to_the_setting() {
        let kit = kit();
        for (family, gap) in [
            (Some(json!({"whole_report_every_s": 3})), 3.0),
            (Some(json!({"whole_report_every_s": 900})), 300.0),
            (Some(json!({"whole_report_every_s": 0})), 300.0),
            (Some(json!({"whole_report_every_s": true})), 300.0),
            (None, 300.0),
        ] {
            kit.link.take_family(family.as_ref());
            assert_eq!(kit.link.whole_report_gap_s(), gap);
        }
    }

    #[test]
    fn a_connection_asks_and_a_request_that_is_held_goes_at_the_next_picture() {
        let kit = connected(None);
        assert_eq!(kit.asks(), 1);
        kit.loses();
        kit.logs_in();
        kit.link.whole_report();
        kit.clock.advance(299.0);
        kit.link.picture();
        assert_eq!(kit.asks(), 1);
        kit.clock.advance(1.0);
        kit.link.picture();
        assert_eq!(kit.asks(), 2);
    }

    /// The Python connector sends it to nobody, and it uses up the gap. The port list names this.
    #[test]
    fn a_whole_report_asked_for_with_no_connection_is_held_until_there_is_one() {
        let kit = connected(None);
        kit.loses();
        kit.clock.advance(400.0);
        kit.link.whole_report();
        kit.link.picture();
        assert_eq!(kit.asks(), 1);
        kit.logs_in();
        assert_eq!(kit.asks(), 2);
    }

    #[test]
    fn a_change_before_any_whole_report_asks_for_one() {
        let kit = connected(None);
        kit.clock.advance(400.0);
        kit.prints(json!({"command": "push_status", "msg": 1, "mc_percent": 3}));
        kit.prints(json!({"command": "push_status", "msg": 1, "mc_percent": 4}));
        assert_eq!(kit.asks(), 2);
        kit.prints(json!({"msg": 7, "mc_percent": 4}));
        assert_eq!(kit.note_kinds(), ["printer_report_form"]);
    }

    // -- the filament slots and the wait before a start ---------------------------------------------

    fn slots(id: Value, trays: Value) -> Value {
        json!({"gcode_state": "IDLE", "ams": {"ams": [{"id": id, "tray": trays}]}})
    }

    #[test]
    fn a_slot_is_found_by_its_ids() {
        let look = |report: Value| slot_look(&fields(report), 1, 3);
        assert_eq!(look(slots(json!("1"), json!([{"id": "3", "tray_type": "PETG"}]))), Slot::Holds);
        assert_eq!(look(slots(json!(1), json!([{"id": 3, "tray_type": "PETG"}]))), Slot::Holds);
        assert_eq!(look(slots(json!("1"), json!([{"id": "3"}]))), Slot::Empty);
        assert_eq!(look(slots(json!("1"), json!([{"id": "3", "tray_type": ""}]))), Slot::Empty);
        assert_eq!(look(slots(json!("1"), json!([{"id": "2"}]))), Slot::NotKnown("slot_not_listed"));
        assert_eq!(look(slots(json!("1"), json!("x"))), Slot::NotKnown("slot_not_listed"));
        assert_eq!(look(slots(json!(true), json!([]))), Slot::NotKnown("unit_not_listed"));
        assert_eq!(look(json!({"ams": {"ams": "x"}})), Slot::NotKnown("no_units"));
        assert_eq!(look(json!({})), Slot::NotKnown("no_units"));
    }

    const SLOT_1: Option<Source> = Some(Source::Ams { unit: 0, slot: 1 });

    /// The word before a start for a printer that says `answer` to each request, and how long it took. It
    /// connected just now, so the gap has just begun.
    fn before_start(
        family: Option<Value>,
        answer: Option<Value>,
        source: Option<Source>,
    ) -> (BeforeStart, f64) {
        let kit = connected(None);
        kit.link.take_family(family.as_ref());
        let word = word_before_start(&kit, answer, source);
        (word, kit.clock.slept().iter().sum())
    }

    fn word_before_start(kit: &Kit, answer: Option<Value>, source: Option<Source>) -> BeforeStart {
        // One that came on its own before the request is not the answer to it.
        kit.prints(slots(json!("0"), json!([{"id": "1", "tray_type": "PLA"}])));
        let port = kit.port.clone();
        let answered = Mutex::new(kit.asks());
        kit.clock.in_sleep(move |_| {
            let asks = port.asked().iter().filter(|asked| **asked == Asked::Report).count();
            let fresh = std::mem::replace(&mut *answered.lock().unwrap(), asks) < asks;
            if let Some(answer) = answer.as_ref().filter(|_| fresh) {
                port.reports(&json!({ "print": answer }));
            }
        });
        kit.link.before_start(source, &|| false)
    }

    fn refused(word: BeforeStart) -> (&'static str, String) {
        let BeforeStart::Refused(refusal) = word else { panic!("{word:?}") };
        (refusal.code, refusal.detail)
    }

    #[test]
    fn a_printer_that_reports_whole_is_ready_at_once() {
        assert_eq!(before_start(Some(h2s()), None, SLOT_1), (BeforeStart::Ready, 0.0));
        let kit = connected(None);
        assert_eq!(
            kit.link.before_start(SLOT_1, &|| false),
            BeforeStart::Ready,
            "and one of no family named"
        );
    }

    #[test]
    fn a_slot_is_looked_for_in_a_report_asked_for_before_the_start() {
        let trays = |kind: &str| Some(slots(json!("0"), json!([{"id": "1", "tray_type": kind}])));
        let (word, waited) = before_start(Some(p1()), trays("PLA"), SLOT_1);
        assert_eq!(word, BeforeStart::Ready);
        assert!(waited <= 1.0, "the gap was waited for: {waited}");
        let (code, detail) = refused(before_start(Some(p1()), trays(""), SLOT_1).0);
        assert_eq!(code, "delivery.filament_source_empty");
        assert!(detail.starts_with("AMS unit 0 slot 1 has no material"), "{detail}");
        let gone = Some(slots(json!("0"), json!([])));
        let (code, detail) = refused(before_start(None, gone, SLOT_1).0);
        assert_eq!(code, "delivery.filament_source_gone", "a family not known is as one of changes");
        assert!(detail.contains("(slot_not_listed)"), "{detail}");
        for source in [None, Some(Source::External)] {
            assert_eq!(before_start(Some(p1()), trays(""), source).0, BeforeStart::Ready);
        }
    }

    #[test]
    fn a_printer_that_does_not_answer_is_waited_for_so_long() {
        let (word, waited) = before_start(Some(p1()), None, None);
        let (code, detail) = refused(word);
        assert_eq!((code, waited), ("delivery.printer_unreachable_at_start", 600.0));
        assert!(detail.starts_with("no whole report from the printer in the 600 s after"), "{detail}");
    }

    #[test]
    fn an_interrupted_wait_before_a_start_ends_at_its_next_look() {
        let kit = connected(Some(p1()));
        let clock = kit.clock.clone();
        let word = kit.link.before_start(None, &move || clock.slept().len() == 3);
        assert_eq!((word, kit.clock.slept()), (BeforeStart::Interrupted, vec![1.0; 3]));
        assert_eq!(kit.asks(), 2, "the connection's, and one for the start");
    }

    #[test]
    fn the_gap_begins_anew_at_a_starts_request_and_every_other_keeps_to_it() {
        let kit = connected(Some(p1()));
        kit.clock.advance(100.0);
        // Held, and then the start's own stands for it.
        kit.link.whole_report();
        assert_eq!(kit.asks(), 1);
        assert_eq!(word_before_start(&kit, Some(json!({"gcode_state": "IDLE"})), None), BeforeStart::Ready);
        assert_eq!(kit.asks(), 2);
        kit.clock.advance(250.0);
        kit.link.picture();
        assert_eq!(kit.asks(), 2);
        kit.link.whole_report();
        kit.clock.advance(48.0);
        kit.link.picture();
        assert_eq!(kit.asks(), 2, "299 s after the start's");
        kit.clock.advance(1.0);
        kit.link.picture();
        assert_eq!(kit.asks(), 3);
    }

    #[test]
    fn a_start_while_the_connection_is_lost_asks_as_soon_as_it_is_back() {
        let kit = connected(Some(p1()));
        kit.loses();
        let (port, clock) = (kit.port.clone(), kit.clock.clone());
        kit.clock.in_sleep(move |_| match clock.slept().len() {
            5 => port.says(PrinterEvent::Connected { tls_version: None }),
            7 => port.reports(&json!({"print": {"gcode_state": "IDLE"}})),
            _ => {}
        });
        assert_eq!(kit.link.before_start(None, &|| false), BeforeStart::Ready);
        assert_eq!((kit.clock.slept().len(), kit.asks()), (7, 2));
    }

    // -- what is sent ---------------------------------------------------------------------------------

    fn answer(result: &str, reason: Value) -> Value {
        json!({"command": "project_file", "result": result, "reason": reason, "err_code": 0})
    }

    #[test]
    fn a_start_goes_to_the_address_of_the_family() {
        let kit = connected(None);
        let start = |address, named| Command::Start { name: NAME.into(), named, build_plate: None, address };
        assert_eq!(kit.link.start(NAME, None, None), Sent::Left);
        kit.link.take_family(Some(&p1()));
        kit.link.start(NAME, SLOT_1, None);
        assert_eq!(kit.port.sent(), [start(StartAddress::Store, None), start(StartAddress::Sdcard, SLOT_1)]);
        kit.link.disconnect();
        assert_eq!(kit.link.start(NAME, None, None), Sent::No);
    }

    #[test]
    fn the_answer_to_a_start_is_kept_for_its_job() {
        let kit = connected(Some(h2s()));
        kit.prints(answer("SUCCESS", json!("early")));
        kit.link.start(NAME, None, None);
        assert_eq!(kit.link.start_answer("j8f3a2c1"), None, "one before any start is not ours");
        kit.prints(answer("failed", json!("mqtt message verify failed")));
        let kept =
            json!({"command": "project_file", "result": "failed", "reason": "mqtt message verify failed"});
        assert_eq!(kit.link.start_answer("j8f3a2c1"), Some(fields(kept)));
        assert_eq!(kit.link.start_answer("j00000000"), None);
        kit.prints(answer(&"x".repeat(200), json!(null)));
        let kept = json!({"command": "project_file", "result": "x".repeat(80)});
        assert_eq!(kit.link.start_answer("j8f3a2c1"), Some(fields(kept)));
        kit.link.start("other-j11111111.gcode.3mf", None, None);
        assert_eq!((kit.link.start_answer("j8f3a2c1"), kit.link.start_answer("j11111111")), (None, None));
        assert_eq!(kit.notes().len(), 0);
    }

    #[test]
    fn the_replies_to_a_stop_are_kept_from_the_stop_on() {
        let kit = connected(None);
        let refused =
            json!({"command": "stop", "is_from_mqtt": true, "reason": "ERROR COMMAND", "result": "FAIL"});
        kit.prints(refused.clone());
        assert_eq!((kit.link.stop_answers(), kit.link.replies_heard()), ((None, vec![]), 0));
        assert_eq!(kit.link.stop(), Sent::Left);
        assert_eq!(kit.port.sent(), [Command::Stop { sequence: FIRST_SEQUENCE + 1 }]);
        kit.prints(json!({"command": "stop"}));
        kit.prints(json!({"command": "resume", "result": "SUCCESS"}));
        kit.prints(refused.clone());
        kit.prints(json!({"command": "stop", "result": "SUCCESS", "err_code": 0, "sequence_id": "285",
                          "is_from_mqtt": 1u64 << 54, "param": "x", "reason": "r".repeat(200)}));
        let (sequence, replies) = kit.link.stop_answers();
        assert_eq!(sequence.as_deref(), Some("100000001"));
        let expected = [
            json!({"result": "FAIL", "reason": "ERROR COMMAND", "is_from_mqtt": true}),
            json!({"result": "SUCCESS", "reason": "r".repeat(80), "err_code": 0, "sequence_id": "285"}),
        ];
        assert_eq!((replies, kit.link.replies_heard()), (expected.map(fields).to_vec(), 2));
        kit.port.on_send(|_| Sent::No);
        kit.link.stop();
        assert_eq!(kit.link.stop_answers().1.len(), 2, "nothing went, so they stay");
        for _ in 0..7 {
            kit.prints(refused.clone());
        }
        assert_eq!(kit.link.stop_answers().1.len(), REPLIES_KEPT);
        kit.port.on_send(|_| Sent::MayHaveLeft("late".into()));
        assert!(!kit.link.stop().left());
        assert_eq!(kit.link.stop_answers(), (Some("100000003".into()), vec![]));
    }

    #[test]
    fn a_warning_answer_and_its_replies() {
        let kit = connected(None);
        kit.prints(json!({"command": "ignore", "result": "SUCCESS"}));
        assert_eq!(kit.link.warning_replies(), (None, vec![]));
        let sent = kit.link.answer_warning(WarningAnswer::Ignore, 83_902_496, "77");
        let (print_error, job_id, sequence) = (83_902_496, "77".into(), FIRST_SEQUENCE + 1);
        let command = Command::AnswerWarning { answer: WarningAnswer::Ignore, print_error, job_id, sequence };
        assert_eq!((sent, kit.port.sent()), (Sent::Left, vec![command]));
        kit.prints(json!({"command": "ignore", "result": "SUCCESS", "said": CODE}));
        kit.prints(json!({"command": "resume", "result": "FAIL"}));
        let replies = [json!({"result": "SUCCESS"}), json!({"result": "FAIL"})].map(fields).to_vec();
        assert_eq!(kit.link.warning_replies(), (Some("100000001".into()), replies));
        assert_eq!(kit.link.replies_heard(), 2);
        let whole = r#"{"command": "ignore", "result": "SUCCESS", "said": "[access code]"}"#;
        assert_eq!(kit.tell.noted("warning_answer_reply")[0]["message"], whole);
    }

    #[test]
    fn a_light_has_a_sequence_of_the_same_count() {
        let kit = connected(None);
        kit.link.stop();
        assert!(kit.link.switch_light("chamber_light", true).left());
        let light = Command::Light { light: "chamber_light", on: true, sequence: FIRST_SEQUENCE + 2 };
        assert_eq!(kit.port.sent()[1], light);
    }

    fn upload(kit: &Kit) {
        let file = Path::new(env!("CARGO_MANIFEST_DIR")).join("Cargo.toml");
        kit.link
            .upload(&file, NAME, &Watching { progress: &|_, _| {}, cancelled: &|| false })
            .outcome
            .unwrap();
    }

    #[test]
    fn a_file_goes_into_the_folder_of_the_family_and_away_from_it() {
        for (named, folder) in [
            (json!("models/"), "models/"),
            (json!(" /a/b "), "a/b/"),
            (json!("../x"), ""),
            (json!("c:"), ""),
            (json!("a\\b"), ""),
            (json!("/"), ""),
            (json!(5), ""),
        ] {
            let kit = connected(Some(json!({ "upload_folder": named })));
            upload(&kit);
            let on_printer: Vec<_> = kit.port.files.lock().unwrap().keys().cloned().collect();
            assert_eq!(on_printer, [format!("{folder}{NAME}")]);
            assert_eq!(kit.link.delete(NAME).0, Removal::Removed);
        }
    }

    // -- the notes -------------------------------------------------------------------------------------

    /// All that is believed of a model nobody saw print is noted, and none of it holds the access code.
    #[test]
    fn a_believed_model_is_noted_without_the_access_code() {
        let folder = Folder::new();
        let kit = connected(None);
        let said = json!({"info": {"command": "get_version", "note": CODE,
                                   "module": [{"name": "ota", "product_name": "Bambu Lab P1S"}]}});
        kit.port.reports(&said);
        assert_eq!(kit.notes().len(), 0, "the family is not named yet");
        kit.link.take_family(Some(&p1()));
        kit.link.take_family(Some(&p1()));
        let entry = format!("-rw-r--r-- 1 u g 12 Jan 1 00:00 {CODE}");
        kit.port.on_upload(move |_, _| Uploaded {
            outcome: Ok("sent".into()),
            tls_version: None,
            listing: Some(entry.clone()),
            spent: Spent::default(),
        });
        let file = folder.path().join(NAME);
        kit.link.upload(&file, NAME, &Watching { progress: &|_, _| {}, cancelled: &|| false });
        kit.link.start(&format!("{CODE}.3mf"), None, None);
        kit.prints(answer("failed", json!(CODE)));
        kit.port.on_send(|_| Sent::No);
        kit.link.start(NAME, None, None);
        let kinds = [
            "believed_model_answer",
            "believed_model_listing",
            "believed_model_start",
            "believed_model_start_answer",
        ];
        assert_eq!(kit.note_kinds(), kinds, "each once, and no start that did not go");
        for (kind, text, fields) in kit.notes() {
            let all = format!("{text} {fields:?}");
            assert!(!all.contains(CODE) && all.contains(ACCESS_CODE_MARK), "{kind}: {all}");
        }
        assert_eq!(kit.tell.noted(kinds[2])[0]["url"], "file:///sdcard/[access code].3mf");
        assert_eq!(
            kit.tell.noted(kinds[3])[0],
            fields(json!({"result": "failed", "reason": ACCESS_CODE_MARK}))
        );
    }
}
