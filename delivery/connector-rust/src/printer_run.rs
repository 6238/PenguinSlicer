//! One printer of the connector's, from `run_loop.py`'s `PrinterRun`: its link, its delivery jobs one
//! at a time on a runner of its own, what holds it after a start command, what the main loop sees of a
//! print on it, its print stops and warning answers, and the files to remove from it. How one job goes
//! is in `job.rs`. The sync, the pairing and the acknowledgements are the connector's (`run_loop.rs`).
//!
//! **The locks.** `state` is held for a few lines at a time and never while the printer, PenguinSlicer
//! or a runner is called: in the test build each of those may run a pass of the main loop inside. What
//! the Python connector keeps apart by holding a lock for longer is kept apart here by a mark that is
//! set with the lock held: `running` for a job, `cancelling` for the acknowledgement of one that never
//! ran, `removing` for a file's removal. The order is this lock, then `RunLoop`'s own.

use std::collections::{BTreeMap, BTreeSet};
use std::io;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError, Weak};

use serde_json::{Map, Value, json};

use crate::connection_change::Report;
use crate::file_removal::{self, Named};
use crate::looking::Looking;
use crate::planted::{self, Planted};
use crate::ports::*;
use crate::print_names::job_in_name;
use crate::print_sighting::PrintSighting;
use crate::print_stop::{self, Acted};
use crate::printer_link::{Picture, PrinterLink, State as PrinterState, quoted};
use crate::relay_client::{Ack, PrintStop, RelayClient, WarningAsked};
use crate::run_loop::RunLoop;
use crate::settings::Printer;
use crate::settings_writer::Key;
use crate::start_hold::{StartHold, Started};
use crate::start_record::{self, Found, Note, Phase};
use crate::telemetry::fields;
use crate::telling::PrinterTell;
use crate::timing::Timing;
use crate::warning_answer::{self, Pause};
use crate::{paths, printer_values, python_json, retrying};

pub const STOPPING_PRINT: [&str; 2] = [
    "Stopping the print, as asked in PenguinSlicer.",
    "Stopping the print on {name}, as asked in PenguinSlicer.",
];
pub const ANSWERING: [&str; 2] = [
    "Answering the printer's warning, as asked in PenguinSlicer.",
    "Answering the warning on {name}, as asked in PenguinSlicer.",
];
pub const ARRIVED: [&str; 2] =
    ["A print arrived from PenguinSlicer.", "A print for {name} arrived from PenguinSlicer."];

/// What every printer's run reads of the connector's.
pub struct Shared {
    pub relay: Arc<RelayClient>,
    pub clock: Arc<dyn Clock>,
    pub stop: Stop,
    pub chance: Arc<dyn Chance>,
    pub timing: Timing,
    /// Names this process to the start gate, so that a second connector with the same settings, or this
    /// one after a restart, never starts a file again.
    pub instance: String,
    pub home: PathBuf,
    pub downloads: PathBuf,
    pub points: Arc<dyn Points>,
    pub planted: Planted,
    /// Told of each picture the run loop takes of a printer.
    pub looked: Arc<dyn Fn(&Picture) + Send + Sync>,
}

impl Shared {
    /// `wait` spread by a draw.
    pub fn jittered(&self, wait: f64) -> f64 {
        retrying::spread(wait, self.chance.number())
    }

    /// The note of a start command for the printer of that id, or for the printer of before.
    pub fn start_note(&self, printer: &str) -> PathBuf {
        let home = paths::Home(self.home.clone());
        if printer.is_empty() { home.start_record() } else { self.home.join(format!("start-{printer}.json")) }
    }
}

/// Where a delivery job is, as the sync tells it.
#[derive(Clone, Debug, PartialEq)]
pub struct Progress {
    pub job: String,
    pub stage: &'static str,
    pub fields: Fields,
}

impl Progress {
    fn to_json(&self) -> Value {
        let mut progress = fields(json!({"id": self.job, "stage": self.stage}));
        progress.extend(self.fields.clone());
        progress.into()
    }
}

/// What the sync body carries of a printer.
pub(crate) struct ForSync {
    pub entry: Fields,
    pub change: Option<Report>,
    pub progress: Option<Progress>,
    /// A Prusa's ending the entry tells, by its number (`PrinterLink::ending_told`).
    pub ending: Option<u64>,
}

pub struct PrinterRun {
    pub(crate) run_loop: Weak<RunLoop>,
    pub(crate) shared: Arc<Shared>,
    /// The printer in the settings file, whatever its id becomes.
    pub key: Key,
    pub link: Arc<PrinterLink>,
    pub tell: Arc<PrinterTell>,
    pub looks: Option<Arc<Looking>>,
    pub sighting: PrintSighting,
    runner: Arc<dyn Runner>,
    state: Mutex<State>,
}

pub(crate) struct State {
    /// The printer's entry of the settings, kept in step by `RunLoop::keep`.
    pub entry: Printer,
    pub start_note: PathBuf,
    /// The last start command while it is unsettled.
    pub hold: Option<StartHold>,
    /// The main loop's last picture, and the printer's state at the last sync.
    pub picture: Option<Picture>,
    /// Whether the printer's last word, whatever came since, leaves room for a print that goes on.
    may_print: bool,
    pub last_state: Option<PrinterState>,
    /// PenguinSlicer said to forget this printer: no job of it goes on, and no start goes to it, a yes
    /// from the gate in hand or not.
    pub forgotten: bool,

    pub running: Option<String>,
    pub cancel_requested: bool,
    cancelling: Option<String>,
    deferred_said: BTreeSet<String>,
    removing: bool,
    /// The jobs offered while a file is being removed.
    offered: Vec<Value>,

    pub progress: Option<Progress>,
    sent_progress: Option<Progress>,
    /// The name the running job wrote, or may have written, on the printer.
    pub printer_file: Option<String>,
    pub gate_yes_at: Option<f64>,
    /// When the gate was asked for that yes.
    pub gate_asked: Option<Moment>,
    pub first_status_seen: bool,

    stops: Acted,
    stop_held_said: Option<(String, &'static str)>,
    /// The print stop last sent.
    stop_sent: Option<String>,
    stopped_watch: Option<String>,

    answers: Acted,
    /// The warning answer waiting for a recent report, and when that wait ends.
    answer_waits: Option<(WarningAsked, Moment)>,
    /// The one held last, with why, and how many were held.
    answer_held: Option<(String, &'static str)>,
    answers_held: u64,
    /// The pause last answered, until a report shows that the printer left it.
    answered: Option<Pause>,
    /// The warning answer last sent.
    answer_sent: Option<String>,

    /// What `answers_heard` was at the last sync, and the looking's news.
    answers_synced: u64,
    news_synced: Option<[u64; 3]>,

    named: Named,
    /// For the fault `SKIP_THE_LOOK_AFTER_THE_GATE`.
    taken: Option<Picture>,
}

#[cfg(test)]
impl State {
    pub fn answered_pause(&self) -> bool {
        self.answered.is_some()
    }
}

/// The printer's own recent word, with its main state named since the connection began.
pub fn is_fresh(picture: &Picture) -> bool {
    picture.state != PrinterState::Unreachable
        && picture.whole
        && printer_values::fresh(picture.report_age_s as f64)
}

/// A model in PenguinSlicer's short form: without `Bambu Lab `.
fn short_model(model: &str) -> Option<String> {
    const MAKER: &str = "bambu lab ";
    let mut text = model.trim();
    if text.get(..MAKER.len()).is_some_and(|start| start.eq_ignore_ascii_case(MAKER)) {
        text = text[MAKER.len()..].trim();
    }
    (!text.is_empty()).then(|| text.chars().take(64).collect())
}

/// A model with its maker, as a person names it.
pub fn made_by(printer: &Printer, model: &str) -> String {
    format!("{} {model}", if printer.is_prusa() { "Prusa" } else { "Bambu Lab" })
}

/// One line for a status line and a report. A download's path is a token, so any that is left in the
/// text goes first.
pub fn one_line(text: &str) -> String {
    const PATH: &str = "/download/";
    let mut out = String::new();
    let mut rest = text;
    while let Some(at) = rest.find(PATH) {
        let (before, token) = rest.split_at(at + PATH.len());
        let end = token.find(|c: char| c.is_whitespace() || c == '\'' || c == '"').unwrap_or(token.len());
        out.push_str(before);
        if end > 0 {
            out.push_str("<token>");
        }
        rest = &token[end..];
    }
    out.push_str(rest);
    out.lines().next().unwrap_or_default().chars().take(200).collect()
}

pub fn io_fault(error: &io::Error) -> Fault {
    Fault { kind: "OSError".into(), message: error.to_string(), place: None }
}

/// An event with its line in the log file: the event and its fields, but for `detail`, which the lines
/// round it say in their own words.
pub fn event(tell: &dyn Tell, name: &str, given: Value) {
    let given = fields(given);
    let said: Vec<_> = given
        .iter()
        .filter(|(field, value)| !value.is_null() && *field != "detail")
        .map(|(field, value)| format!("{field} {}", python_json::words(value)))
        .collect();
    let text = if said.is_empty() { name.to_owned() } else { format!("{name}: {}", said.join(", ")) };
    tell.note(name, &text, given);
}

impl PrinterRun {
    pub(crate) fn new(
        run_loop: Weak<RunLoop>,
        shared: Arc<Shared>,
        (key, entry): (Key, Printer),
        link: Arc<PrinterLink>,
        tell: Arc<PrinterTell>,
        looks: Option<Arc<Looking>>,
        runner: Arc<dyn Runner>,
    ) -> Arc<Self> {
        let start_note = shared.start_note(&entry.printer);
        let sighting = PrintSighting::new(tell.clone(), shared.clock.clone(), shared.chance.clone());
        let run = Arc::new(Self {
            run_loop,
            shared,
            key,
            link,
            tell,
            looks,
            sighting,
            runner,
            state: Mutex::new(State {
                entry,
                start_note,
                hold: None,
                picture: None,
                may_print: false,
                last_state: None,
                forgotten: false,
                running: None,
                cancel_requested: false,
                cancelling: None,
                deferred_said: BTreeSet::new(),
                removing: false,
                offered: vec![],
                progress: None,
                sent_progress: None,
                printer_file: None,
                gate_yes_at: None,
                gate_asked: None,
                first_status_seen: false,
                stops: Acted::default(),
                stop_held_said: None,
                stop_sent: None,
                stopped_watch: None,
                answers: Acted::default(),
                answer_waits: None,
                answer_held: None,
                answers_held: 0,
                answered: None,
                answer_sent: None,
                answers_synced: 0,
                news_synced: None,
                named: Named::default(),
                taken: None,
            }),
        });
        run.hold_from_note();
        run
    }

    pub(crate) fn state(&self) -> MutexGuard<'_, State> {
        self.state.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// The connector, while it lives.
    pub(crate) fn run_loop(&self) -> Arc<RunLoop> {
        self.run_loop.upgrade().expect("the run loop outlives its printers' runs")
    }

    pub(crate) fn now(&self) -> f64 {
        self.shared.clock.now()
    }

    /// Empty for the printer of before, until PenguinSlicer names it.
    pub fn id(&self) -> String {
        self.state().entry.printer.clone()
    }

    pub fn entry(&self) -> Printer {
        self.state().entry.clone()
    }

    /// The printer as the screen names it.
    pub fn name(&self) -> String {
        let state = self.state();
        match (&*state.entry.name, &*state.entry.printer_model) {
            ("", "") => "The printer".into(),
            ("", model) => made_by(&state.entry, model),
            (name, _) => name.into(),
        }
    }

    pub fn is_prusa(&self) -> bool {
        self.state().entry.is_prusa()
    }

    /// A line of the screen, `[one, several]`: the first while the connector serves one printer, else the
    /// second, which names it.
    pub(crate) fn say(&self, [one, several]: [&str; 2]) {
        if self.run_loop().runs().len() > 1 {
            self.tell.say(&several.replace("{name}", &self.name()));
        } else {
            self.tell.say(one);
        }
    }

    pub(crate) fn note(&self, kind: &str, text: &str, given: Value) {
        self.tell.note(kind, text, fields(given));
    }

    pub(crate) fn event(&self, name: &str, given: Value) {
        event(&*self.tell, name, given);
    }

    /// The printer as it is now. The test build tells the harness of every one.
    pub(crate) fn picture(&self) -> Picture {
        let picture = self.link.picture();
        (self.shared.looked)(&picture);
        if self.shared.planted.has(planted::SKIP_THE_LOOK_AFTER_THE_GATE) {
            self.state().taken = Some(picture.clone());
        }
        picture
    }

    /// The one look after the gate.
    pub(crate) fn picture_after_the_gate(&self) -> Picture {
        if self.shared.planted.has(planted::SKIP_THE_LOOK_AFTER_THE_GATE)
            && let Some(taken) = self.state().taken.clone()
        {
            return taken;
        }
        self.picture()
    }

    // -- what the sync carries of this printer ------------------------------------------------------

    /// Take the picture of this pass. True when the printer's state changed since the last sync.
    pub fn look(&self) -> bool {
        let picture = self.picture();
        let fresh = is_fresh(&picture);
        self.sighting.sees(&picture, fresh);
        let mut state = self.state();
        let changed = state.last_state != Some(picture.state);
        if picture.state != PrinterState::Unreachable {
            state.may_print = !file_removal::is_free(picture.state);
        }
        state.picture = Some(picture);
        changed
    }

    pub fn seen_state(&self) -> Option<PrinterState> {
        self.state().picture.as_ref().map(|picture| picture.state)
    }

    /// The model: the printer's own word, else the one its serial number's first characters are a mark
    /// of. Never a part of the serial number.
    fn model(&self, marks: &BTreeMap<String, String>) -> Option<String> {
        if let Some(said) = self.link.identity().model.filter(|said| !said.trim().is_empty()) {
            return short_model(&said);
        }
        let entry = self.entry();
        let serial = entry.printer_serial.trim().to_uppercase();
        match serial.get(..3).and_then(|mark| marks.get(mark)).filter(|model| !model.is_empty()) {
            Some(model) => short_model(model),
            None => Some(entry.printer_model).filter(|model| !model.is_empty()),
        }
    }

    /// This printer's entry in the sync body, its model, and its connection change's report. No key
    /// holds its name, address or any character of its serial number.
    pub(crate) fn entry_for_sync(&self, marks: &BTreeMap<String, String>) -> ForSync {
        // Before the state is read, so that what comes meanwhile is news again.
        let heard = self.answers_heard();
        let news = self.looks.as_ref().map(|looks| looks.news());
        let model = self.model(marks);
        let picture = self.state().picture.clone();
        let picture = picture.unwrap_or_else(|| self.picture());
        let unreachable = picture.state == PrinterState::Unreachable;
        let looked = self.looks.as_ref().map(|looks| looks.keys(unreachable));
        let relay_can = |ability| self.shared.relay.relay_can(ability);
        let (stop_sequence, stop_answers) = self.link.stop_answers();
        let (warning_sequence, warning_replies) = self.link.warning_replies();
        let watching = self.sighting.watching();

        let mut state = self.state();
        (state.answers_synced, state.news_synced) = (heard, news);
        let held_by_prusa = state.entry.is_prusa();
        let held_by = &state.entry;
        let found_by = looked.as_ref().map_or(&held_by.printer_found_by, |looked| &looked.found_by);
        let mut entry: Map<_, _> = picture.to_json();
        entry.extend(fields(json!({
            "printer": Some(&held_by.printer).filter(|id| !id.is_empty()),
            "model": model,
            "found_by": Some(&**found_by).filter(|by| !by.is_empty()).unwrap_or("typed"),
            "found_age_s": looked.as_ref().and_then(|looked| looked.found_age_s),
            "outage": looked.as_ref().and_then(|looked| looked.outage.as_ref()),
            "followed": looked.as_ref().and_then(|looked| looked.followed.as_ref()),
            "job_progress": state.progress.as_ref().map(Progress::to_json),
        })));
        if relay_can("print_stop") {
            let ours = state.stops.last_given.clone().filter(|given| state.stop_sent.as_ref() == Some(given));
            let answers = ours
                .filter(|_| !stop_answers.is_empty())
                .map(|id| json!({"id": id, "sequence_id": stop_sequence, "answers": stop_answers}));
            entry.extend(fields(json!({
                "watching": watching.map(|watch| json!({"id": watch.id, "job": watch.job})),
                "print_stops_sent": state.stops.sent().into_iter().collect::<Vec<_>>(),
                "print_stop_answers": answers,
            })));
        }
        if relay_can("warning_answers") {
            let given = state.answers.last_given.clone();
            let held = state.answer_held.as_ref().filter(|(id, _)| Some(id) == given.as_ref());
            let ours = given.as_ref().filter(|given| state.answer_sent.as_ref() == Some(*given));
            let replies = ours
                .filter(|_| !warning_replies.is_empty())
                .map(|id| json!({"id": id, "sequence_id": warning_sequence, "answers": warning_replies}));
            entry.extend(fields(json!({
                "warning_answers_sent": state.answers.sent().into_iter().collect::<Vec<_>>(),
                "warning_answers_held":
                    held.map(|(id, why)| json!({"id": id, "why": why})).into_iter().collect::<Vec<_>>(),
                "warning_answer_replies": replies,
            })));
        }
        if relay_can("remove_files") {
            entry.insert("removed".into(), state.named.removed().into());
        }
        if held_by_prusa {
            entry.insert("kind".into(), "prusa".into());
        }
        ForSync {
            entry,
            change: looked.and_then(|looked| looked.change),
            progress: state.progress.clone(),
            ending: picture.ending,
        }
    }

    /// The sync that carried this was answered.
    pub(crate) fn progress_synced(&self, sent: Option<Progress>) {
        self.state().sent_progress = sent;
    }

    pub(crate) fn synced_now(&self) {
        let mut state = self.state();
        state.last_state = state.picture.as_ref().map(|picture| picture.state);
    }

    /// The job moved since the last sync.
    pub(crate) fn progress_moved(&self) -> bool {
        let state = self.state();
        state.progress.is_some() && state.progress != state.sent_progress
    }

    pub(crate) fn news_changed(&self) -> bool {
        self.looks.as_ref().is_some_and(|looks| Some(looks.news()) != self.state().news_synced)
    }

    /// The printer answered a stop or a warning answer, or a warning answer was held, since the last
    /// sync. One is then due at once.
    pub(crate) fn answer_unsynced(&self) -> bool {
        self.answers_heard() != self.state().answers_synced
    }

    fn answers_heard(&self) -> u64 {
        self.link.replies_heard() + self.state().answers_held
    }

    pub(crate) fn is_idle(&self) -> bool {
        self.state().running.is_none() && !self.sighting.watching_ours()
    }

    /// Why this printer needs the connector to go on as it is, in a word. None also while the printer is
    /// away, unless a print went on when it was last heard. The main loop removes a file itself, so none
    /// is under way while it asks this.
    pub(crate) fn busy(&self) -> Option<&'static str> {
        let (delivery, start, answer, print) = {
            let state = self.state();
            let delivery = state.running.is_some() || state.cancelling.is_some() || !state.offered.is_empty();
            // A Prusa's ending is told once.
            let print = state.may_print || state.picture.as_ref().is_some_and(|own| own.ending.is_some());
            (delivery, state.hold.is_some(), state.answer_waits.is_some(), print)
        };
        let looks = self.looks.as_ref().is_some_and(|looks| !looks.is_idle());
        [
            ("delivery", delivery),
            ("start", start),
            ("warning_answer", answer || self.answer_unsynced()),
            ("printing", print || self.sighting.sight().watch.is_some()),
            ("connection", looks),
        ]
        .into_iter()
        .find_map(|(why, holds)| holds.then_some(why))
    }

    /// PenguinSlicer said to forget this printer, or its pairing was removed. Only a start already sent
    /// goes on, with nobody following it.
    pub(crate) fn forget(&self) {
        let note = {
            let mut state = self.state();
            state.forgotten = true;
            state.start_note.clone()
        };
        self.link.disconnect();
        if let Some(looks) = &self.looks {
            looks.stop();
        }
        // Nothing holds a printer this connector no longer serves.
        let _ = paths::remove(&note);
    }

    /// The connector stops, and every wait has ended.
    pub(crate) fn shutdown(&self) {
        self.runner.finish();
        self.link.disconnect();
        if let Some(looks) = &self.looks {
            looks.stop();
        }
    }

    /// PenguinSlicer gave the printer of before its id. Its note takes the name that goes with it.
    pub(crate) fn assigned(&self, id: &str) {
        self.tell.set_printer(id);
        let mut state = self.state();
        let named = self.shared.start_note(id);
        let _ = std::fs::rename(&state.start_note, &named);
        state.start_note = named;
    }

    // -- the note of a start command ------------------------------------------------------------------

    /// A note left by an earlier process holds the printer from now on: its command may have gone, and
    /// the printer has not shown what became of it. Its time counts from the first picture it watches,
    /// until PenguinSlicer tells the grant's age. A damaged note holds the printer too. Only one that
    /// names another printer is set aside.
    pub(crate) fn hold_from_note(&self) {
        let (path, serial) = {
            let state = self.state();
            (state.start_note.clone(), state.entry.printer_serial.clone())
        };
        let hold = |of, known| {
            let hold = StartHold::rebuilt(of, self.now(), 0.0, &self.shared.timing);
            let mut hold = hold.with(&self.shared.planted);
            (hold.start_known, hold.recorded) = (known, true);
            hold
        };
        let note = match start_record::load(&path) {
            Found::Nothing => return,
            Found::Damaged(why) => {
                self.state().hold = Some(hold(None, false));
                let settle = self.shared.timing.start_settle_seconds as i64;
                let text = format!(
                    "the note of the last start command ({}) {why}; no print starts until the printer has \
                     shown, over {settle} s of whole, fresh reports, that no print of it is going",
                    path.display()
                );
                return self.note("start_note_damaged", &text, json!({ "reason": why }));
            }
            Found::Note(note) => note,
        };
        if !note.printer.is_empty() && !serial.is_empty() && note.printer != serial {
            // The serial numbers stay out of the line, which may be sent for support.
            let text = "the note of the last start command names another printer, so it is set aside";
            self.note("start_note_other_printer", text, json!({}));
            let _ = paths::remove(&path);
            return;
        }
        let sent = note.phase == Phase::Sent;
        let text = format!(
            "an earlier run of this connector {} the printer a start command for {} (job {}); no other \
             print starts until the printer shows what became of it",
            if sent { "sent" } else { "was sending" },
            note.name,
            note.job
        );
        let given = json!({"delivery": note.job, "phase": note.phase.word()});
        self.state().hold = Some(hold(Some(Started { job: note.job, name: note.name }), sent));
        self.note("start_note_held", &text, given);
    }

    /// Write the note, with the kill points round it.
    pub(crate) fn note_start(&self, of: &Started, phase: Phase) -> io::Result<()> {
        let (path, printer) = {
            let state = self.state();
            (state.start_note.clone(), state.entry.printer_serial.clone())
        };
        let (before, after) = match phase {
            Phase::Sending => (Point::Gate, Point::Noted),
            Phase::Sent => (Point::Sent, Point::Marked),
        };
        self.shared.points.reached(before, &path)?;
        if !(phase == Phase::Sending && self.shared.planted.has(planted::SKIP_THE_NOTE)) {
            let note = Note { job: of.job.clone(), name: of.name.clone(), printer, phase };
            start_record::save(&path, &note, self.shared.clock.wall())?;
        }
        self.shared.points.reached(after, &path)
    }

    /// The evidence settled `hold`: the printer is held no longer, and the note goes.
    pub(crate) fn drop_hold(&self, hold: &StartHold) {
        let path = {
            let mut state = self.state();
            // One of another command stays.
            state.hold.take_if(|held| held.of == hold.of);
            state.start_note.clone()
        };
        if hold.recorded && paths::remove(&path).is_err() {
            let text = format!(
                "could not remove {}; the next run of this connector holds the printer for a few minutes \
                 for nothing",
                path.display()
            );
            self.note("start_note_not_removed", &text, json!({}));
        }
    }

    // -- a print stop ------------------------------------------------------------------------------------

    /// The print stop this answer gives for this printer, or none. The stop message goes once, only by
    /// the rule (`print_stop::why_held`). Otherwise nothing is sent and PenguinSlicer is told nothing,
    /// which lapses the print stop at its minute.
    ///
    /// Called with the lock that keeps two answers apart, so nobody else acts on it meanwhile.
    pub(crate) fn on_print_stop(&self, stop: Option<&PrintStop>) {
        let planted = &self.shared.planted;
        {
            let mut state = self.state();
            state.stops.last_given = stop.map(|stop| stop.id.clone());
            if stop.is_none_or(|stop| state.stops.took(&stop.id) && !planted.has(planted::STOP_SENT_AGAIN)) {
                return;
            }
        }
        let Some(stop) = stop else { return };
        let sight = self.sighting.sight();
        let watch = sight.watch.clone();
        let why = match &watch {
            Some(watch) if planted.has(planted::STOP_FOR_ANOTHER_WATCH) => {
                print_stop::why_held(&PrintStop { watch: Some(watch.id.clone()), ..stop.clone() }, &sight)
            }
            _ => print_stop::why_held(stop, &sight),
        };
        let (None, Some(watch)) = (why, watch) else {
            let why = why.unwrap_or("no_print");
            let said = Some((stop.id.clone(), why));
            if std::mem::replace(&mut self.state().stop_held_said, said.clone()) != said {
                let given = json!({"print_stop": stop.id, "why": why, "delivery": stop.job});
                self.event("print_stop_held", given);
            }
            return;
        };
        {
            // Taken before the message goes: one that may have gone is never sent again.
            let mut state = self.state();
            state.stops.take(&stop.id, false);
            state.stopped_watch = Some(watch.id.clone());
        }
        let sent = self.link.stop().left();
        if sent {
            let mut state = self.state();
            state.stops.take(&stop.id, true);
            state.stop_sent = Some(stop.id.clone());
        }
        let delivery = stop.job.as_ref().or(watch.job.as_ref());
        self.event(
            "print_stop_sent",
            json!({"print_stop": stop.id, "watch": watch.id, "delivery": delivery, "published": sent}),
        );
        if sent {
            self.say(STOPPING_PRINT);
        }
    }

    // -- a warning answer ----------------------------------------------------------------------------------

    /// The warning answer this answer gives for this printer, or none. It is sent or held here, once.
    /// Only for want of a recent report does it wait (`settle_warning_answer`). Called with the lock that
    /// keeps two answers apart, as `settle_warning_answer` is.
    pub(crate) fn on_warning_answer(&self, answer: Option<&WarningAsked>) {
        let withdrawn = {
            let mut state = self.state();
            state.answers.last_given = answer.map(|answer| answer.id.clone());
            state.answer_waits.as_ref().is_some_and(|(waits, _)| answer.is_none_or(|own| own.id != waits.id))
        };
        if withdrawn {
            self.hold_warning_answer("withdrawn");
        }
        let Some(answer) = answer else { return };
        {
            let mut state = self.state();
            let again = self.shared.planted.has(planted::WARNING_ANSWER_SENT_AGAIN);
            if (state.answers.took(&answer.id) && !again) || state.answer_waits.is_some() {
                return;
            }
            state.answer_waits = Some((answer.clone(), self.shared.clock.moment()));
        }
        self.settle_warning_answer(true);
    }

    /// The pause last answered is remembered until a fresh report shows it left. That report is taken here,
    /// with the lock that keeps two answers apart: one taken before the lock may be from before the pause,
    /// and would let it be answered again.
    pub(crate) fn forget_left_pause(&self) {
        let Some(pause) = self.state().answered.clone() else { return };
        let picture = self.picture();
        if is_fresh(&picture)
            && picture.printer_report.as_ref().is_some_and(|report| warning_answer::left(report, &pause))
        {
            self.state().answered = None;
        }
    }

    /// Send the waiting answer's message, once, while the printer's report, taken again here and young
    /// enough, shows the pause it is for. Hold it for good on any other report, and when no such report
    /// came in time.
    pub(crate) fn settle_warning_answer(&self, asks: bool) {
        let Some((answer, since)) = self.state().answer_waits.clone() else { return };
        if self.shared.clock.since(since) >= self.shared.timing.warning_report_wait_seconds {
            return self.hold_warning_answer("not_known");
        }
        let planted = &self.shared.planted;
        let picture = self.picture();
        let sight = self.sighting.sight();
        let young = printer_values::fresh_for_a_warning(picture.report_age_s as f64)
            || planted.has(planted::WARNING_ANSWER_ON_AN_OLD_REPORT);
        let known = sight.known && is_fresh(&picture) && young;
        let report = picture.printer_report.clone().unwrap_or_default();
        let pause = warning_answer::pause_of(&report);
        let (mut stopped, mut answered) = {
            let state = self.state();
            (state.stopped_watch.clone(), state.answered.clone())
        };
        let mut rule = answer.clone();
        if planted.has(planted::WARNING_ANSWER_AFTER_A_STOP) {
            stopped = None;
        }
        if planted.has(planted::PAUSE_ANSWERED_AGAIN) || planted.has(planted::WARNING_ANSWER_SENT_AGAIN) {
            answered = None;
        }
        if let (true, Some(pause)) = (planted.has(planted::WARNING_ANSWER_FOR_ANOTHER_PAUSE), &pause) {
            (rule.print_error, rule.mark) = (pause.print_error, pause.mark.clone());
        }
        match warning_answer::why_held(&rule, &sight, known, &report, stopped.as_deref(), answered.as_ref()) {
            Some("not_known") => {
                if asks {
                    self.link.whole_report();
                }
                return;
            }
            Some(why) => return self.hold_warning_answer(why),
            None => {}
        }
        {
            let mut state = self.state();
            state.answer_waits = None;
            state.answers.take(&answer.id, false);
            // Remembered before the message goes, and forgotten only when it was not handed over.
            state.answered = pause;
        }
        let job_id = warning_answer::job_id(&report);
        let sent = self.link.answer_warning(answer.answer, answer.print_error, job_id).handed_over();
        {
            let mut state = self.state();
            if sent {
                state.answer_sent = Some(answer.id.clone());
                state.answers.take(&answer.id, true);
            } else {
                state.answered = None;
                state.answer_held = Some((answer.id.clone(), "not_handed_over"));
                state.answers_held += 1;
            }
        }
        let watch = sight.watch.as_ref();
        self.event(
            "warning_answer_sent",
            json!({"warning_answer": answer.id, "watch": watch.map(|watch| &watch.id),
                   "delivery": watch.and_then(|watch| watch.job.as_ref()), "published": sent}),
        );
        if sent {
            self.say(ANSWERING);
        }
    }

    /// The waiting answer ends unsent. It is never sent later, and the next sync, due at once, says why.
    fn hold_warning_answer(&self, why: &'static str) {
        let id = {
            let mut state = self.state();
            let Some((answer, _)) = state.answer_waits.take() else { return };
            state.answers.take(&answer.id, false);
            state.answer_held = Some((answer.id.clone(), why));
            state.answers_held += 1;
            answer.id
        };
        let job = self.sighting.sight().watch.and_then(|watch| watch.job);
        self.event("warning_answer_held", json!({"warning_answer": id, "why": why, "delivery": job}));
    }

    // -- printed files removed from the printer -------------------------------------------------------------

    /// The whole list PenguinSlicer names for this printer now.
    pub(crate) fn named_files(&self, names: Vec<String>) {
        self.state().named.given(names);
    }

    /// The job's own removal of its file was answered: one that is gone is told so once PenguinSlicer names
    /// it, and never asked about again.
    pub(crate) fn own_file_removed(&self, name: &str, outcome: Removal) {
        if outcome != Removal::Unconfirmed {
            self.state().named.gone(name);
        }
    }

    /// Remove at most one file that PenguinSlicer named, when the moment is free. A name the connector
    /// does not write is refused, and that is said once.
    pub(crate) fn remove_named_file(self: &Arc<Self>) {
        let Some(name) = self.state().named.next(self.now()).map(str::to_owned) else { return };
        let delivery = job_in_name(&name);
        if !file_removal::own_name(&name) {
            self.state().named.refuse(&name);
            let shown: String = quoted(&name).chars().take(200).collect();
            let text = format!(
                "PenguinSlicer named {shown} to remove from the printer, which is not a name this connector \
                 writes; not removed"
            );
            let given = json!({"delivery": delivery, "outcome": file_removal::REFUSED_NAME});
            return self.note("file_removed", &text, given);
        }
        let picture = self.picture();
        {
            let mut state = self.state();
            // Python holds its lock from here through the removal, since a job's upload would share the
            // printer's file connection. The mark does the same: a job offered meanwhile waits for it.
            if !is_fresh(&picture)
                || !file_removal::is_free(picture.state)
                || state.hold.is_some()
                || state.running.is_some()
                || state.removing
                || !note_allows(&state.start_note, &name)
            {
                return;
            }
            state.removing = true;
        }
        let _mark = Removing(self);
        let (outcome, answer) = self.link.delete(&name);
        let (now, first_wait_s) = (self.now(), self.shared.timing.retry_seconds);
        self.state().named.tried(&name, outcome, now, first_wait_s, |wait| self.shared.jittered(wait));
        let text = match outcome {
            Removal::Removed => format!("removed {name} from the printer, as PenguinSlicer asked"),
            Removal::NotOnPrinter => format!("{name} was not on the printer"),
            Removal::Unconfirmed => format!(
                "could not confirm that {name} was removed from the printer ({answer}); trying again later"
            ),
        };
        let given = json!({"delivery": delivery, "outcome": outcome.word(), "detail": one_line(&answer)});
        self.note("file_removed", &text, given);
    }

    // -- handing a job on --------------------------------------------------------------------------------------

    /// Give a job to the runner, unless this process has dealt with it. PenguinSlicer offers a job at each
    /// sync until it is acknowledged, so this decides at each one: a job finished, one whose
    /// acknowledgement is on its way, the one running. One that is running and now says `cancel` is asked
    /// to end.
    pub(crate) fn offer(self: &Arc<Self>, job: Value) {
        enum Next {
            Cancel,
            CancelUnstarted,
            Defer(String),
            Run,
        }
        let Some(id) = job["id"].as_str().filter(|id| !id.is_empty()).map(str::to_owned) else { return };
        let run_loop = self.run_loop();
        let next = {
            let mut state = self.state();
            if state.removing {
                return state.offered.push(job);
            }
            let cancel = job["cancel"] == true;
            if state.forgotten
                || self.shared.stop.asked()
                || state.cancelling.as_ref() == Some(&id)
                || run_loop.has_dealt_with(&id)
            {
                return;
            }
            match state.running.clone() {
                Some(running) if running == id => {
                    if !cancel || std::mem::replace(&mut state.cancel_requested, true) {
                        return;
                    }
                    Next::Cancel
                }
                Some(running) => {
                    // Said once, not at each sync.
                    if !state.deferred_said.insert(id.clone()) {
                        return;
                    }
                    Next::Defer(running)
                }
                None if cancel && job["start_granted"] != true => {
                    state.cancelling = Some(id.clone());
                    Next::CancelUnstarted
                }
                None => {
                    state.deferred_said.remove(&id);
                    (state.running, state.cancel_requested) = (Some(id.clone()), false);
                    Next::Run
                }
            }
        };
        let about = json!({ "delivery": id });
        match next {
            Next::Cancel => {
                let text = format!("job {id}: cancel requested; stopping before the print starts");
                self.note("cancel_requested", &text, about);
            }
            Next::Defer(running) => {
                let text = format!(
                    "job {id} offered while {running} is still running; leaving it for the next sync"
                );
                self.note("job_deferred", &text, about);
            }
            Next::CancelUnstarted => {
                let text = format!("job {id}: cancelled before it was started here");
                self.note("cancelled_before_start", &text, about);
                let error = Some("cancelled".into());
                let code = Some("delivery.cancelled".into());
                self.acknowledge(&id, Ack { error, code, ..Ack::default() });
                self.state().cancelling = None;
            }
            Next::Run => {
                self.say(ARRIVED);
                self.event("job_received", json!({"delivery": id, "size_bytes": job["size"].as_i64()}));
                let run = self.clone();
                self.runner.run(Box::new(move || run.handle_job(&id, &job)));
            }
        }
    }

    /// Acknowledge a delivery job of this printer, with the name it wrote on the printer and the
    /// printer's answer to its start.
    pub(crate) fn acknowledge(&self, job: &str, ack: Ack) {
        let start_answer = self.link.start_answer(job).map(Value::Object);
        let (stage, written) = {
            let state = self.state();
            let progress = state.progress.as_ref().filter(|progress| progress.job == job);
            let running = state.running.as_deref() == Some(job);
            (progress.map_or("", |progress| progress.stage), state.printer_file.clone().filter(|_| running))
        };
        let printer_file = ack.printer_file.clone().or(written);
        self.run_loop().acknowledge(job, Ack { printer_file, start_answer, ..ack }, None, stage);
    }

    /// What the connector is doing in the job's stage, for an error's `doing`.
    pub(crate) fn doing(&self) -> Option<&'static str> {
        Some(match self.state().progress.as_ref()?.stage {
            "downloading" => "fetching",
            "uploading" => "uploading",
            "starting" => "starting_print",
            "start_not_shown" => "watching_print",
            _ => "other",
        })
    }
}

/// Whether the note of a start says nothing against removing `name`. One that cannot be read may name
/// any file.
fn note_allows(path: &Path, name: &str) -> bool {
    match start_record::load(path) {
        Found::Nothing => true,
        Found::Note(note) => note.name != name,
        Found::Damaged(_) => false,
    }
}

/// The mark of a removal, taken back however it ends. The jobs offered meanwhile are then taken in turn.
struct Removing<'a>(&'a Arc<PrinterRun>);

impl Drop for Removing<'_> {
    fn drop(&mut self) {
        let offered = {
            let mut state = self.0.state();
            state.removing = false;
            std::mem::take(&mut state.offered)
        };
        offered.into_iter().for_each(|job| self.0.offer(job));
    }
}
