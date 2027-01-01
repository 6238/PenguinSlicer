//! The connector's main loop, from `run_loop.py`: one PenguinSlicer, one sync for every printer held, and
//! one `PrinterRun` for each. It pairs, syncs at the rhythm the printers call for, acts on each answer in
//! the contract's order (contracts/connector-relay.md), and acknowledges the jobs.
//!
//! **The locks.** `answering` keeps two answers apart, a held sync's and the loop's own, and is the only
//! one held while something is asked: a printer for a report, or for a stop or a warning answer. The jobs
//! of an answer are handed on after it is let go, since a runner may do the work at once and a pass of the
//! main loop inside it takes the lock again. `token` keeps apart what is decided about the token, and is
//! taken inside `answering`. `runs` and `state` are held for a few lines, and nothing is called with them.

use std::collections::{BTreeMap, BTreeSet, VecDeque};
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::path::PathBuf;
use std::sync::{Arc, Mutex, MutexGuard, PoisonError, Weak};

use serde_json::{Value, json};

use crate::additions::{self, Additions};
use crate::camera_pictures::{Ask, CameraPictures};
use crate::connection_change::{Changes, Report};
use crate::looking::Looking;
use crate::pairing;
use crate::paths::{self, Home};
use crate::planted::Planted;
use crate::ports::*;
use crate::print_names::job_in_name;
use crate::print_sighting::is_going;
use crate::printer_link::{Picture, PrinterLink, State as PrinterState};
use crate::printer_messages::PrinterMessages;
use crate::printer_run::{ForSync, PrinterRun, Progress, Shared, event, io_fault};
use crate::relay_client::{Ack, Paired, RelayClient, RelayError, SyncAnswer, ValuesAsked};
use crate::secrets::Secret;
use crate::settings::{MAX_PRINTERS, Printer, is_id};
use crate::settings_writer::{Changed, Key, SettingsWriter};
use crate::system::fault_of;
use crate::telemetry::{Telemetry, fields, round};
use crate::telling::PrinterTell;
use crate::timing::Timing;
use crate::update_when_idle::UpdateWhenIdle;
use crate::watches::{LoopWatch, RelayWatch, relay_reason};
use crate::{last_connection, retrying};

pub const PAIRED: &str = "The printer connector is paired with PenguinSlicer.";
pub const TOKEN_REFUSED: &str = "PenguinSlicer no longer accepts this printer connector's pairing. Type the \
                                 new pairing code into PenguinSlicer to pair it again. Its printers stay.";
const NOT_SENT: &str = "The print could not be sent to the printer.";

/// How many finished jobs, and answered asks, are remembered.
const ACKS_KEPT: usize = 200;
const ASKED_KEPT: usize = 200;
/// The most characters of an acknowledgement's detail.
const MAX_DETAIL_CHARS: usize = 2000;

/// The screen's sentence for a job that ended before it printed, by the code of its acknowledgement.
fn not_sent_line(code: &str) -> String {
    let words = match code.strip_prefix("delivery.").unwrap_or_default() {
        "download_failed" | "download_corrupt" => "This computer could not download the file.",
        "upload_failed" => "The printer did not take the file.",
        "printer_busy_at_start" | "earlier_start_unsettled" => "The printer was busy.",
        "filament_source_empty_at_start" | "filament_source_empty" => "The filament source was empty.",
        "filament_source_gone" | "filament_source_unnamable" => "The filament source cannot be used.",
        "printer_unreachable_at_start" => "The printer did not respond.",
        "printer_state_unrecognised_at_start"
        | "start_refused"
        | "start_timeout"
        | "start_other_file"
        | "printer_error_at_start" => "The printer did not start the print.",
        "start_not_recorded" => "This computer could not save a file.",
        "cancelled" => "Someone cancelled it in PenguinSlicer.",
        "job_failed" => "Something went wrong on this computer.",
        _ => return NOT_SENT.into(),
    };
    format!("{NOT_SENT} {words}")
}

fn capped(text: String) -> String {
    let length = text.chars().count();
    if length <= MAX_DETAIL_CHARS {
        return text;
    }
    let note = format!(" ... [{} more characters cut]", length - MAX_DETAIL_CHARS);
    text.chars().take(MAX_DETAIL_CHARS - note.len()).chain(note.chars()).collect()
}

/// A printer's link, and its looking at the network when it has one.
pub struct Serving {
    pub link: Arc<PrinterLink>,
    pub looks: Option<Arc<Looking>>,
}

pub type StartPrinter = Box<dyn Fn(Key, &Printer, Arc<PrinterTell>) -> Serving + Send + Sync>;

/// What the run loop stands on.
pub struct Around {
    pub home: PathBuf,
    pub writer: Arc<SettingsWriter>,
    pub relay: Arc<RelayClient>,
    pub clock: Arc<dyn Clock>,
    pub stop: Stop,
    pub chance: Arc<dyn Chance>,
    pub tell: Arc<dyn Tell>,
    pub timing: Timing,
    pub runners: Arc<dyn Runners>,
    pub check: Arc<dyn CheckPrinter>,
    pub points: Arc<dyn Points>,
    /// Names this process to the start gate.
    pub instance: String,
    /// The command `pair`, as a sentence names it.
    pub pair: String,
    /// Makes the link of a printer, not yet connected: at the start, and for each one added.
    pub start_printer: StartPrinter,
    /// Told of each picture the run loop takes of a printer.
    pub looked: Arc<dyn Fn(&Picture) + Send + Sync>,
    pub planted: Planted,
    /// Runs a held sync. None keeps an idle connector on a sync every `sync_seconds`.
    pub held_sync: Option<Arc<dyn Runner>>,
    /// `boot` and `os` of the sync body, with telemetry.
    pub run_facts: Option<(String, Option<String>)>,
    pub telemetry: Option<Arc<Telemetry>>,
    pub messages: Option<Arc<PrinterMessages>>,
    pub pictures: Option<CameraPictures>,
    /// None for a program that is not updated while it runs.
    pub update: Option<Arc<UpdateWhenIdle>>,
    /// This run goes on where the one before it left off, for an update.
    pub after_update: bool,
}

pub struct RunLoop {
    me: Weak<Self>,
    around: Around,
    shared: Arc<Shared>,
    additions: Arc<Additions>,
    /// The connection changes for printers not held here, each answered `not_this_printer`.
    foreign: Changes,
    relay_watch: RelayWatch,
    loop_watch: LoopWatch,
    runs: Mutex<Vec<Arc<PrinterRun>>>,
    answering: Mutex<()>,
    /// The pairing and token of the removal last acted on, so that two answers act once.
    token: Mutex<Option<(String, String)>>,
    state: Mutex<State>,
}

struct State {
    connector_name: Option<String>,
    model_marks: BTreeMap<String, String>,
    asks: VecDeque<ValuesAsked>,
    asked: VecDeque<String>,
    not_recognised_said: bool,
    unheld_said: BTreeSet<String>,
    /// The printer each of those names, by the change's id.
    foreign_printers: BTreeMap<String, String>,
    foreign_synced: u64,
    additions_synced: u64,

    relay_holds: bool,
    held_in_flight: bool,
    /// After PenguinSlicer said that it is stopping: no sync before this time.
    quiet_until: Option<f64>,
    last_sync_at: Option<f64>,
    last_idle_log_at: Option<f64>,
    /// After an update: how long the first sync waits for the printers' first word.
    first_word_until: Option<f64>,

    /// The pairing code on offer. Never written to the settings file.
    code: String,
    /// The one whose token was collected: never offered again, even when its file stays.
    used_code: Option<String>,
    code_first_at: Option<f64>,
    last_exchange_at: Option<f64>,
    last_exchange_log_at: Option<f64>,
    next_exchange_at: Option<f64>,

    backoff_s: f64,
    backoff_until: Option<f64>,
    last_error_kind: Option<&'static str>,

    acknowledged: VecDeque<String>,
    pending: BTreeMap<String, Pending>,
    ended_said: VecDeque<String>,
}

/// An acknowledgement to be sent again.
struct Pending {
    ack: Ack,
    stage: &'static str,
    wait_s: f64,
    due: f64,
}

/// What a sync's body carried, to be marked as heard once it is answered.
#[derive(Default)]
struct Carried {
    progress: Vec<(Arc<PrinterRun>, Option<Progress>)>,
    /// Each with the printer it is of; none when that is not held here.
    changes: Vec<(Option<Arc<PrinterRun>>, Report)>,
    additions: Vec<Value>,
    /// The endings of prints on a Prusa.
    endings: Vec<(Arc<PrinterRun>, u64)>,
}

enum Due {
    No,
    Now,
    Held,
}

/// Remember `one`, and forget the oldest beyond `most`.
fn remember(kept: &mut VecDeque<String>, one: &str, most: usize) {
    if kept.len() >= most {
        kept.pop_front();
    }
    kept.push_back(one.to_owned());
}

/// What a printer is logged in to with, for a person.
fn login_words(prusa: bool) -> &'static str {
    if prusa { "username and password" } else { "access code" }
}

/// The line of a printer connector that someone removed, by whether each printer it served is a Prusa.
fn connector_removed(prusas: &[bool]) -> String {
    let secrets = match (prusas.contains(&false), prusas.contains(&true)) {
        (_, false) => "access codes",
        (false, true) => "usernames and passwords",
        (true, true) => "access codes, usernames and passwords",
    };
    format!(
        "Someone removed this printer connector in PenguinSlicer. It no longer keeps the {secrets} of the \
         printers it served there."
    )
}

fn held<T>(lock: &Mutex<T>) -> MutexGuard<'_, T> {
    lock.lock().unwrap_or_else(PoisonError::into_inner)
}

impl RunLoop {
    /// The connector for the settings that the writer holds, with a run for each printer. Nothing is
    /// connected to yet (`connect`).
    pub fn new(around: Around) -> Arc<Self> {
        let home = Home(around.home.clone());
        let shared = Arc::new(Shared {
            relay: around.relay.clone(),
            clock: around.clock.clone(),
            stop: around.stop.clone(),
            chance: around.chance.clone(),
            timing: around.timing.clone(),
            instance: around.instance.clone(),
            home: around.home.clone(),
            downloads: home.downloads(),
            points: around.points.clone(),
            planted: around.planted.clone(),
            looked: around.looked.clone(),
        });
        let settings = around.writer.settings();
        let run_loop = Arc::new_cyclic(|me: &Weak<Self>| {
            let added = me.clone();
            let additions = Arc::new(Additions::new(additions::Around {
                writer: around.writer.clone(),
                check: around.check.clone(),
                runner: around.runners.each_its_own("addition"),
                tell: around.tell.clone(),
                on_added: Box::new(move |key| {
                    if let Some(run_loop) = added.upgrade() {
                        run_loop.added(key);
                    }
                }),
                ports_allowed: !settings.backend_url.to_lowercase().starts_with("https://"),
            }));
            Self {
                me: me.clone(),
                relay_watch: RelayWatch::new(around.tell.clone(), around.clock.clone()),
                loop_watch: LoopWatch::new(around.tell.clone(), around.clock.clone()),
                runs: Mutex::default(),
                answering: Mutex::default(),
                token: Mutex::default(),
                state: Mutex::new(State {
                    connector_name: None,
                    model_marks: BTreeMap::new(),
                    asks: VecDeque::new(),
                    asked: VecDeque::new(),
                    not_recognised_said: false,
                    unheld_said: BTreeSet::new(),
                    foreign_printers: BTreeMap::new(),
                    foreign_synced: 0,
                    additions_synced: additions.news(),
                    relay_holds: false,
                    held_in_flight: false,
                    quiet_until: None,
                    last_sync_at: None,
                    last_idle_log_at: None,
                    first_word_until: around
                        .after_update
                        .then(|| around.clock.now() + around.timing.first_word_seconds),
                    code: settings.pairing_code.clone(),
                    used_code: None,
                    code_first_at: None,
                    last_exchange_at: None,
                    last_exchange_log_at: None,
                    next_exchange_at: None,
                    backoff_s: around.timing.retry_seconds,
                    backoff_until: None,
                    last_error_kind: None,
                    acknowledged: VecDeque::new(),
                    pending: BTreeMap::new(),
                    ended_said: VecDeque::new(),
                }),
                foreign: Changes::new(around.clock.clone(), around.tell.clone()),
                additions,
                shared,
                around,
            }
        });
        run_loop.clean_downloads();
        for (key, printer) in run_loop.around.writer.printers() {
            if printer.unknown {
                run_loop.say_unknown(&printer);
            } else {
                let run = run_loop.made_run(key, printer);
                held(&run_loop.runs).push(run);
            }
        }
        run_loop
    }

    fn state(&self) -> MutexGuard<'_, State> {
        held(&self.state)
    }

    fn now(&self) -> f64 {
        self.around.clock.now()
    }

    fn say(&self, text: &str) {
        self.around.tell.say(text);
    }

    fn note(&self, kind: &str, text: &str, given: Value) {
        self.around.tell.note(kind, text, fields(given));
    }

    fn event(&self, name: &str, given: Value) {
        event(&*self.around.tell, name, given);
    }

    // -- the printers' runs ---------------------------------------------------------------------------

    /// The printers' runs as they are now.
    pub fn runs(&self) -> Vec<Arc<PrinterRun>> {
        held(&self.runs).clone()
    }

    fn made_run(&self, key: Key, printer: Printer) -> Arc<PrinterRun> {
        let tell = PrinterTell::new(self.around.tell.clone(), &printer.printer);
        let Serving { link, looks } = (self.around.start_printer)(key, &printer, tell.clone());
        let runner = self.around.runners.worker("printer's jobs");
        PrinterRun::new(self.me.clone(), self.shared.clone(), (key, printer), link, tell, looks, runner)
    }

    /// The run of the printer that `id` names. An item that names none is the only printer's, and nobody's
    /// when there are several.
    pub fn run_for(&self, id: Option<&str>) -> Option<Arc<PrinterRun>> {
        let runs = self.runs();
        match id {
            Some(id) => runs.into_iter().find(|run| !id.is_empty() && run.id() == id),
            None => <[_; 1]>::try_from(runs).ok().map(|[only]| only),
        }
    }

    /// The same for an item's `printer` as it was sent. One of another form names none.
    fn run_named(&self, printer: &Value) -> Option<Arc<PrinterRun>> {
        self.run_for(printer.as_str().filter(|id| is_id('p', id)))
    }

    /// An addition's printer was written: it runs from now on.
    fn added(&self, key: Key) {
        let Some(printer) = self.around.writer.printer(key) else { return };
        if self.run_for(Some(&printer.printer)).is_some() {
            return;
        }
        let run = self.made_run(key, printer);
        held(&self.runs).push(run.clone());
        // Forgotten while its run was made: the one who forgot it found no run to drop.
        if self.around.writer.printer(key).is_none() {
            return self.drop_run(&run);
        }
        run.link.connect();
        self.say(&format!("{} is added. This printer connector now sends prints to it.", run.name()));
    }

    fn drop_run(&self, run: &Arc<PrinterRun>) {
        held(&self.runs).retain(|own| !Arc::ptr_eq(own, run));
        let id = run.id();
        if let Some(pictures) = self.around.pictures.as_ref().filter(|_| !id.is_empty()) {
            pictures.forget(&id);
        }
        run.forget();
    }

    /// Every run whose printer the settings hold no longer, or as unknown to PenguinSlicer, stops.
    fn drop_runs_not_held(&self) {
        for run in self.runs() {
            if self.around.writer.printer(run.key).is_none_or(|printer| printer.unknown) {
                self.drop_run(&run);
            }
        }
    }

    fn say_unknown(&self, printer: &Printer) {
        let name = match (&*printer.name, &*printer.printer_ip) {
            ("", "") => String::new(),
            ("", address) => format!(" at {address}"),
            (name, _) => format!(" {name}"),
        };
        self.say(&format!(
            "PenguinSlicer has no record of the printer{name}. Add it again on the page, or delete this \
             printer connector's folder to remove its {}.",
            login_words(printer.is_prusa())
        ));
        let id = Some(&*printer.printer).filter(|id| !id.is_empty());
        let text = format!(
            "printer {} is not known to PenguinSlicer; kept, and never connected to",
            id.unwrap_or("(no id)")
        );
        self.note("printer_unknown", &text, json!({ "printer": id }));
    }

    /// Every printer's link begins to connect.
    pub fn connect(&self) {
        self.runs().iter().for_each(|run| run.link.connect());
    }

    /// End every wait. A job in hand ends at its next one, not acknowledged, and is never started by this
    /// process.
    pub fn stop(&self) {
        self.around.stop.ask();
    }

    /// After `stop`: the pictures end first, while the links they put a light back by still stand, then
    /// each printer's job and its link.
    pub fn shutdown(&self) {
        if let Some(pictures) = &self.around.pictures {
            pictures.stop();
        }
        self.runs().iter().for_each(|run| run.shutdown());
    }

    /// Remove what a job of an earlier process left. Only the names a job writes are touched.
    fn clean_downloads(&self) {
        let folder = &self.shared.downloads;
        let files = std::fs::read_dir(folder).into_iter().flatten().flatten();
        let mut count = 0;
        for file in files {
            let name = file.file_name().to_string_lossy().into_owned();
            let whole = name.strip_suffix(".part").unwrap_or(&name);
            if (whole.ends_with(".gcode.3mf") || whole.ends_with(".gcode")) && job_in_name(whole).is_some() {
                let _ = std::fs::remove_file(file.path());
                count += 1;
            }
        }
        if count > 0 {
            let text = format!("removed {count} file(s) an earlier run left in {}", folder.display());
            self.note("leftovers_removed", &text, json!({ "count": count }));
        }
    }

    /// Say it when a change of the settings could not be written. It is held in memory all the same.
    fn written<T>(&self, changed: Changed<T>) -> T {
        if let Err(error) = changed.saved {
            self.around.tell.error("saving_settings", &io_fault(&error), None, None);
        }
        changed.result
    }

    /// Change what is known of a printer, in the settings and in its run.
    fn keep(&self, run: &PrinterRun, change: impl Fn(&mut Printer)) {
        self.written(self.around.writer.update(run.key, &change));
        change(&mut run.state().entry);
    }

    // -- failures and waits -----------------------------------------------------------------------------------

    fn due(&self, last: Option<f64>, every: f64) -> bool {
        last.is_none_or(|at| self.now() - at >= every)
    }

    /// Name the failure and wait, longer each time.
    fn fail(&self, kind: &'static str, message: &str, error: Option<&RelayError>) {
        let backoff = self.state().backoff_s;
        let wait = self.shared.jittered(backoff);
        let now = self.now();
        {
            let mut state = self.state();
            state.last_error_kind = Some(kind);
            state.backoff_until = Some(now + wait);
            state.backoff_s = retrying::next_wait(backoff);
        }
        let text = format!("{kind}: {message}; retrying in {wait:.0}s");
        let given = json!({"failure": kind, "wait_s": round(wait, 1), "reason": error.map(relay_reason)});
        self.note("relay_failed", &text, given);
        if let Some(error) = error {
            self.relay_watch.failed(error);
        }
    }

    fn succeeded(&self) {
        let failed = {
            let mut state = self.state();
            state.backoff_s = self.around.timing.retry_seconds;
            state.backoff_until = None;
            state.last_error_kind.take()
        };
        if let Some(kind) = failed {
            self.note("relay_answering", "PenguinSlicer is answering again", json!({ "failure": kind }));
        }
        self.relay_watch.answered();
    }

    // -- pairing ------------------------------------------------------------------------------------------------

    fn code_file(&self) -> PathBuf {
        Home(self.around.home.clone()).pairing_code()
    }

    /// The code to offer, or None. One in its file that is not the one in hand, as `pair` writes while
    /// `run` runs, is taken up with a time of its own.
    fn current_code(&self) -> Option<String> {
        let path = self.code_file();
        let mut in_file = pairing::load_code(&path);
        if in_file.is_some() && in_file == self.state().used_code {
            // Its token was collected, and its file could not be removed then.
            if paths::remove(&path).is_ok() {
                let text = format!("removed {}: the code in it was used", path.display());
                self.note("used_code_removed", &text, json!({}));
            }
            in_file = None;
        }
        let mut state = self.state();
        if let Some(code) = in_file.filter(|code| *code != state.code) {
            state.code = code;
            (state.code_first_at, state.last_exchange_at, state.next_exchange_at) = (None, None, None);
        }
        Some(state.code.clone()).filter(|code| pairing::is_code(code))
    }

    fn code_minutes(&self) -> i64 {
        (self.around.timing.pairing_code_seconds / 60.0).floor() as i64
    }

    fn show_code(&self, code: &str, before: &str) {
        self.shared.relay.secrets().add(Secret::PairingCode, code);
        self.say(&format!(
            "{before}: {}. Type it into PenguinSlicer, under Add a printer connector, within {} minutes.",
            pairing::shown(code),
            self.code_minutes()
        ));
    }

    fn offered(&self) {
        let valid = self.around.timing.pairing_code_seconds as i64;
        self.event("pairing_offered", json!({ "code_valid_s": valid }));
    }

    /// A new code, in its file, or in memory alone when that cannot be written. It is offered at once.
    fn make_new_code(&self) -> String {
        let code = self.around.chance.code();
        self.shared.relay.secrets().add(Secret::PairingCode, &code);
        let path = self.code_file();
        if let Err(error) = pairing::save_code(&path, &code) {
            let text = format!(
                "could not write {} ({error}); the new code is kept in memory only, and a restart of the \
                 connector loses it",
                path.display()
            );
            self.note("code_not_written", &text, json!({ "error": "OSError" }));
        }
        let now = self.now();
        let mut state = self.state();
        state.code.clone_from(&code);
        (state.code_first_at, state.last_exchange_at, state.next_exchange_at) = (Some(now), None, None);
        code
    }

    /// Offer the pairing code until a user has typed it. With none, make one.
    fn pair(&self) {
        let mut code = match self.current_code() {
            Some(code) => code,
            None => {
                let code = self.make_new_code();
                self.state().code_first_at = None;
                code
            }
        };
        let now = self.now();
        let first_at = *self.state().code_first_at.get_or_insert(now);
        // A code offered for the first time is `now` old, and never too old.
        if first_at == now && self.state().last_exchange_at.is_none() {
            self.show_code(&code, "Pairing code");
            self.offered();
        } else if now - first_at >= self.around.timing.pairing_code_seconds {
            let old = std::mem::replace(&mut code, self.make_new_code());
            let before = format!(
                "The pairing code {} ran out after {} minutes. The new pairing code",
                pairing::shown(&old),
                self.code_minutes()
            );
            self.show_code(&code, &before);
            self.offered();
        }
        self.exchange(&code);
    }

    fn exchange(&self, code: &str) {
        let now = self.now();
        {
            let mut state = self.state();
            let every = self.around.timing.pairing_offer_seconds;
            if state.next_exchange_at.is_some_and(|at| now < at)
                || state.last_exchange_at.is_some_and(|at| now - at < every)
            {
                return;
            }
            state.last_exchange_at = Some(now);
        }
        let settings = self.around.writer.settings();
        match self.shared.relay.exchange(code, &settings.connector_id, settings.pairing.as_ref()) {
            Err(RelayError::RateLimited { retry_after_s }) => {
                let until = self.now() + retry_after_s;
                self.state().next_exchange_at = Some(until);
                let text = format!("pairing is rate limited; waiting {retry_after_s:.0}s");
                self.note("pairing_rate_limited", &text, json!({ "wait_s": round(retry_after_s, 1) }));
            }
            Err(error) => {
                let kind = if matches!(error, RelayError::Challenge(_)) { "challenge" } else { "network" };
                self.fail(kind, &error.to_string(), Some(&error));
            }
            Ok(None) => {
                let last = {
                    let mut state = self.state();
                    state.next_exchange_at = None;
                    state.last_exchange_log_at
                };
                // Once a minute: this is as it should be until a user has typed the code.
                if self.due(last, self.around.timing.log_every_seconds) {
                    let now = self.now();
                    self.state().last_exchange_log_at = Some(now);
                    let code = pairing::shown(code);
                    let text = format!("waiting for the pairing code {code} to be typed into PenguinSlicer");
                    self.note("pairing_waiting", &text, json!({}));
                }
            }
            Ok(Some(paired)) => {
                self.paired(paired);
                {
                    let mut state = self.state();
                    state.next_exchange_at = None;
                    // It is used, and kept nowhere from now on.
                    state.code.clear();
                    state.used_code = Some(code.to_owned());
                    state.code_first_at = None;
                    // Those of an earlier pairing are not this one's to send.
                    state.pending.clear();
                }
                let path = self.code_file();
                if paths::remove(&path).is_err() {
                    let text = format!(
                        "could not remove {}; the code in it is used and opens nothing",
                        path.display()
                    );
                    self.note("used_code_not_removed", &text, json!({}));
                }
                self.succeeded();
            }
        }
    }

    /// A code's token came, and what the answer says of the printers held (`SettingsWriter::paired`).
    fn paired(&self, paired: Paired) {
        self.additions.drop_all();
        let pairing = pairing::token_pairing(&paired.token);
        let changed =
            self.around.writer.paired(&paired.token, pairing, paired.kept.as_deref(), paired.earlier_removed);
        self.token_written(changed);
        *held(&self.token) = None;
        self.drop_runs_not_held();
        match &paired.connector_name {
            Some(name) => self.say(&format!("The printer connector is paired with PenguinSlicer as {name}.")),
            None => self.say(PAIRED),
        }
        if paired.connector_name.is_some() {
            self.state().connector_name = paired.connector_name;
        }
        for (_, printer) in self.around.writer.printers() {
            if printer.unknown {
                self.say_unknown(&printer);
            }
        }
    }

    fn token_written<T>(&self, changed: Changed<T>) -> T {
        if let Err(error) = &changed.saved {
            let text = format!(
                "could not save the printer connector's token ({error}); it is used for this run only"
            );
            self.note("token_not_saved", &text, json!({}));
        }
        self.written(changed)
    }

    /// PenguinSlicer said that this printer connector was removed. It is acted on only for the token held
    /// now and the connector's own pairing: then every printer of that pairing goes, and the token, and a
    /// new code is offered. One that names another pairing is as one not recognised.
    pub(crate) fn on_removed(&self, error: &RelayError) {
        let RelayError::Removed { pairing, sent, .. } = error else { return };
        let own = self.around.writer.settings().pairing.map(|pairing| pairing.paired_at).unwrap_or_default();
        let is_own = !own.is_empty() && *pairing == own;
        {
            let mut acted = held(&self.token);
            if sent.0.is_empty() || sent.0 != self.shared.relay.token() {
                return; // a late answer to a token no longer held
            }
            if is_own {
                let this = Some((own.clone(), sent.0.clone()));
                if *acted == this {
                    return;
                }
                *acted = this;
                self.shared.relay.set_token("");
                self.state().pending.clear();
            }
        }
        if !is_own {
            return self.not_recognised(error, &sent.0);
        }
        self.additions.drop_all();
        let served = self.around.writer.printers();
        let gone = self.written(self.around.writer.removed(&own));
        let served = served.iter().filter(|(_, own)| gone.contains(&own.printer));
        let prusas: Vec<bool> = served.map(|(_, own)| own.is_prusa()).collect();
        for id in gone {
            if !id.is_empty() {
                let _ = paths::remove(&last_connection::path_in(&self.around.home, &id));
            }
        }
        self.drop_runs_not_held();
        self.event("connector_unpaired", json!({}));
        self.say(&connector_removed(&prusas));
        let code = self.make_new_code();
        self.show_code(&code, "Pairing code");
        self.offered();
    }

    /// PenguinSlicer did not recognise this pairing, as after a lost record. Everything is kept, the screen
    /// says so once until an answer comes, and the request is tried again.
    fn not_recognised(&self, error: &RelayError, sent: &str) {
        if sent != self.shared.relay.token() {
            return;
        }
        if !std::mem::replace(&mut self.state().not_recognised_said, true) {
            self.say(&format!(
                "PenguinSlicer did not recognise this printer connector's pairing. It keeps trying. If this \
                 goes on, run {} on this computer to pair it again.",
                self.around.pair
            ));
        }
        // It answered, so this counts nothing toward its being out of reach.
        self.fail("not_recognised", &error.to_string(), None);
    }

    /// 401: the token opens nothing. The code is made before the token goes, so that the loop never finds
    /// neither. The printers stay.
    fn token_rejected(&self, sent: &str) {
        let code = {
            let _deciding = held(&self.token);
            let token = self.shared.relay.token();
            if token.is_empty() || token != sent {
                return; // the other thread's, or the user paired again meanwhile
            }
            let code = self.make_new_code();
            self.shared.relay.set_token("");
            self.token_written(self.around.writer.set_token(""));
            code
        };
        self.additions.drop_all();
        self.say(TOKEN_REFUSED);
        self.show_code(&code, "Pairing code");
    }

    /// PenguinSlicer's key was replaced, and the answer carries a new token. It is used only once it is
    /// saved, so that the next start reads the one in use. When that fails the old one is still accepted,
    /// and the new one comes again.
    fn take_new_token(&self, token: Option<&str>, sent: &str) {
        let Some(token) = token.filter(|token| !token.is_empty() && *token != sent) else { return };
        {
            let _deciding = held(&self.token);
            if self.shared.relay.token() != sent {
                return;
            }
            let changed = self.around.writer.set_token(token);
            if let Err(error) = changed.saved {
                // Back to the one in use, in memory. Writing it fails as the new one did, or puts back
                // what the file held.
                let _ = self.around.writer.set_token(sent);
                let text = format!(
                    "could not save the new token PenguinSlicer gave this connector ({error}); using the old \
                     one, which PenguinSlicer still accepts, and trying again at the next sync"
                );
                self.note("token_not_saved", &text, json!({}));
                self.around.tell.error("saving_settings", &io_fault(&error), None, None);
                return;
            }
            self.shared.relay.set_token(token);
        }
        let text = "PenguinSlicer's secret key was replaced: saved the new token it gave this connector";
        self.note("token_renewed", text, json!({}));
    }

    // -- the sync ----------------------------------------------------------------------------------------------------

    /// Whether there is something to tell at once: a change of case, a following, a connection change's
    /// result, an addition collected or checked.
    fn has_news(&self) -> bool {
        let (additions, foreign) = {
            let state = self.state();
            (state.additions_synced, state.foreign_synced)
        };
        self.runs().iter().any(|run| run.news_changed())
            || self.additions.news() != additions
            || self.foreign.version() != foreign
    }

    /// Whether a sync is due. The busiest printer sets the rhythm.
    fn sync_due(&self, runs: &[Arc<PrinterRun>], state_changed: bool) -> Due {
        let timing = &self.around.timing;
        let (relay_holds, in_flight, last) = {
            let state = self.state();
            (state.relay_holds, state.held_in_flight, state.last_sync_at)
        };
        let after = |every| if state_changed || self.due(last, every) { Due::Now } else { Due::No };
        if (!in_flight && runs.iter().any(|run| run.answer_unsynced())) || self.has_news() {
            return Due::Now;
        }
        if !relay_holds {
            let moved = runs.iter().any(|run| run.progress_moved());
            let every = if moved { timing.progress_sync_seconds } else { timing.sync_seconds };
            return after(every.min(timing.sync_seconds));
        }
        // A job outranks a print: while it waits for a free printer the printer may read `running`, and a
        // cancel must still reach it within a second.
        if runs.iter().any(|run| run.state().running.is_some()) {
            return after(timing.sync_taking_seconds);
        }
        if runs.iter().any(|run| run.seen_state().is_some_and(is_going)) {
            return after(timing.sync_printing_seconds);
        }
        if self.around.held_sync.is_none() {
            return after(timing.sync_seconds);
        }
        match (in_flight, state_changed) {
            (false, _) => Due::Held,
            (true, true) => Due::Now,
            (true, false) => Due::No,
        }
    }

    fn sync(&self) {
        let runs = self.runs();
        let changed: Vec<_> = runs.iter().map(|run| run.look()).collect();
        let changed = changed.contains(&true);
        let first_word_until = self.state().first_word_until;
        if let Some(until) = first_word_until {
            let waits = |run: &Arc<PrinterRun>| run.seen_state() == Some(PrinterState::Unreachable);
            if self.now() < until && runs.iter().any(waits) {
                return;
            }
            self.state().first_word_until = None;
        }
        let quiet_until = self.state().quiet_until;
        if let Some(until) = quiet_until {
            // The wait after a deploy holds back every sync but one with a printer's news, which ends it.
            if self.now() < until && !changed && !runs.iter().any(|run| run.answer_unsynced()) {
                return;
            }
            let mut state = self.state();
            (state.quiet_until, state.last_sync_at) = (None, None);
        }
        let due = self.sync_due(&runs, changed);
        let held = self.state().held_in_flight;
        // PenguinSlicer has heard all there is, and no answer is on its way that could bring work.
        if !matches!(due, Due::Now) && !held && self.updates() {
            return;
        }
        if matches!(due, Due::No) {
            return;
        }
        let now = self.now();
        self.state().last_sync_at = Some(now);
        runs.iter().for_each(|run| run.synced_now());
        let (body, carried) = self.body(&runs);
        match (&self.around.held_sync, due) {
            (Some(runner), Due::Held) => self.begin_held(&**runner, body, carried),
            _ => self.post_sync(body, carried, false),
        }
    }

    // -- the update ----------------------------------------------------------------------------------

    /// Take a newer program when this connector is idle. True once it is in the place of this one, and the
    /// run ends.
    fn updates(&self) -> bool {
        let Some(update) = &self.around.update else { return false };
        let served = self.shared.relay.served().clone();
        update.tick(served, || self.busy());
        update.is_in_place()
    }

    /// Why a restart now would cut something, in a word; None when the connector is idle.
    fn busy(&self) -> Option<&'static str> {
        let pictures = self.around.pictures.as_ref().is_some_and(|pictures| !pictures.is_idle());
        let of_all = [
            ("delivery", !self.state().pending.is_empty()),
            ("addition", !self.additions.is_idle()),
            ("picture", pictures),
            ("settings_not_saved", self.around.writer.in_memory_only()),
        ];
        let of_all = of_all.into_iter().find_map(|(why, holds)| holds.then_some(why));
        let of_a_printer = self.runs().iter().find_map(|run| run.busy());
        of_a_printer.or(of_all)
    }

    /// Post an idle connector's sync, which PenguinSlicer may keep until a job arrives.
    fn begin_held(&self, runner: &dyn Runner, body: Fields, carried: Carried) {
        self.state().held_in_flight = true;
        let me = self.me.upgrade().expect("it is running");
        runner.run(Box::new(move || {
            let done = catch_unwind(AssertUnwindSafe(|| me.post_sync(body, carried, true)));
            if let Err(panic) = done {
                me.broke("syncing", &fault_of(&*panic));
            }
            me.state().held_in_flight = false;
        }));
    }

    fn broke(&self, doing: &str, fault: &Fault) {
        self.fail("unexpected", &fault.message, None);
        self.around.tell.error(doing, fault, None, None);
    }

    /// The sync's body: an entry for each printer held, the connection changes' and additions' results, and
    /// the additions still being checked.
    fn body(&self, runs: &[Arc<PrinterRun>]) -> (Fields, Carried) {
        let mut body = Fields::new();
        if let Some((boot, os)) = &self.around.run_facts {
            body.extend(fields(json!({"boot": boot, "os": os})));
        }
        let marks = self.state().model_marks.clone();
        let mut carried = Carried::default();
        let mut results = vec![];
        let mut printers: Vec<Value> = vec![];
        let with_prusas = self.shared.relay.relay_can("prusa_link");
        for run in runs.iter().filter(|run| with_prusas || !run.is_prusa()) {
            let ForSync { entry, change, progress, ending } = run.entry_for_sync(&marks);
            carried.endings.extend(ending.map(|ending| (run.clone(), ending)));
            if let Some(model) = entry["model"].as_str().filter(|model| *model != run.entry().printer_model) {
                let model = model.to_owned();
                self.keep(run, |printer| printer.printer_model.clone_from(&model));
            }
            printers.push(entry.into());
            if let Some(change) = change {
                results.push(change.entry(Some(&*run.id()).filter(|id| !id.is_empty())));
                carried.changes.push((Some(run.clone()), change));
            }
            carried.progress.push((run.clone(), progress));
        }
        for (_, printer) in self.around.writer.printers() {
            if printer.unknown && !printer.printer.is_empty() && !printer.is_prusa() {
                printers.push(unknown_entry(&printer));
            }
        }
        printers.truncate(MAX_PRINTERS);
        // Before the report is read, so that what comes meanwhile is news again.
        let version = self.foreign.version();
        self.state().foreign_synced = version;
        if let Some(report) = self.foreign.report() {
            results.push(report.entry(self.state().foreign_printers.get(&report.id).map(String::as_str)));
            carried.changes.push((None, report));
        }
        let news = self.additions.news();
        self.state().additions_synced = news;
        carried.additions = self.additions.reports(with_prusas);
        results.extend_from_slice(&carried.additions);
        body.insert("connection_changes".into(), results.into());
        body.insert("checking".into(), self.additions.checking(with_prusas).into());
        body.insert("printers".into(), printers.into());
        (body, carried)
    }

    /// One sync and its answer, on the loop's thread or a held sync's.
    fn post_sync(&self, body: Fields, carried: Carried, hold: bool) {
        let sent = self.shared.relay.token();
        let answer = match self.shared.relay.sync(body, hold) {
            Ok(answer) => answer,
            Err(error) => {
                match &error {
                    RelayError::Removed { .. } => self.on_removed(&error),
                    RelayError::Unpaired { sent, .. } => self.not_recognised(&error, &sent.0),
                    RelayError::TokenRejected => self.token_rejected(&sent),
                    RelayError::RateLimited { retry_after_s } => {
                        let until = self.now() + retry_after_s;
                        self.state().backoff_until = Some(until);
                        let text = format!("PenguinSlicer is rate limiting us; waiting {retry_after_s:.0}s");
                        self.note("relay_rate_limited", &text, json!({ "wait_s": round(*retry_after_s, 1) }));
                    }
                    RelayError::Challenge(_) => self.fail("challenge", &error.to_string(), Some(&error)),
                    _ => self.fail("network", &error.to_string(), Some(&error)),
                }
                return;
            }
        };
        if !hold {
            for (run, progress) in &carried.progress {
                run.progress_synced(progress.clone());
            }
        }
        carried.endings.iter().for_each(|(run, ending)| run.link.ending_told(*ending));
        self.succeeded();
        self.state().not_recognised_said = false;
        let jobs = {
            let _answering = held(&self.answering);
            self.take_answer(answer, &carried, &sent)
        };
        for (run, job) in jobs {
            run.offer(job);
        }
    }

    // -- a sync's answer -------------------------------------------------------------------------------------------------

    /// Act on an answer, in the contract's order: what is forgotten before what is added, and each print
    /// stop before the warning answers, since a stop that was sent holds every later answer of its print.
    /// Gives the jobs, each with its printer, to be handed on with the lock let go.
    fn take_answer(
        &self,
        answer: SyncAnswer,
        carried: &Carried,
        sent: &str,
    ) -> Vec<(Arc<PrinterRun>, Value)> {
        self.take_new_token(answer.token.as_deref(), sent);
        self.written(self.around.writer.drop_unknown_prusas());
        self.state().relay_holds = answer.holds;
        if let Some(messages) = &self.around.messages {
            messages.take_prusas(self.shared.relay.relay_can("prusa_link"));
        }
        if let Some(messages) = &self.around.messages
            && let Some(why) = messages.told(answer.printer_messages, Some(&answer.printer_messages_filter))
        {
            let text = format!(
                "the server's filter of the printer's messages is not of the contract's shape ({why}); \
                 passing on every message"
            );
            self.note("printer_messages_filter_unread", &text, json!({ "reason": why }));
        }
        if answer.stopping {
            let most = self.around.timing.restart_jitter_seconds;
            let wait = most * self.around.chance.number().clamp(0.0, 1.0);
            let until = self.now() + wait;
            self.state().quiet_until = Some(until);
            let text = format!(
                "PenguinSlicer is stopping (a new version of it is starting); syncing again in {wait:.0}s"
            );
            self.note("relay_stopping", &text, json!({ "wait_s": round(wait, 1) }));
        }
        answer.forget.iter().for_each(|printer| self.forget(printer));
        if let Some(printer) = &answer.assign {
            self.assign(printer);
        }
        for known in &answer.printers {
            if let Some(kind) = known.kind.as_ref().filter(|kind| *kind != "prusa") {
                if self.state().unheld_said.insert(known.printer.clone()) {
                    let text = "PenguinSlicer names a printer of a kind this version does not know; it is left \
                                alone";
                    self.note("printer_kind_unknown", text, json!({"printer": known.printer, "kind": kind}));
                }
                continue;
            }
            let Some(run) = self.run_for(Some(&known.printer)) else { continue };
            if !known.name.is_empty() && known.name != run.entry().name {
                self.keep(&run, |printer| printer.name.clone_from(&known.name));
                run.link.set_name(&known.name);
            }
            run.link.take_family(known.family.as_ref());
        }
        if let Some(name) = answer.connector_name.filter(|name| !name.is_empty()) {
            let before = self.state().connector_name.replace(name.clone());
            if before.is_some_and(|before| before != name) {
                self.say(&format!("PenguinSlicer now names this printer connector {name}."));
            }
        }
        if !answer.model_marks.is_empty() {
            self.state().model_marks = answer.model_marks;
        }
        let is_for = |run: &Arc<PrinterRun>, printer: &Option<String>| {
            self.run_for(printer.as_deref()).is_some_and(|of| Arc::ptr_eq(run, &of))
        };
        let runs = self.runs();
        if answer.print_stops_dropped > 0 {
            let text =
                "PenguinSlicer gave a print stop of a shape this version does not know; it is not acted on";
            self.note("print_stop_dropped", text, json!({}));
        }
        for run in &runs {
            run.on_print_stop(answer.print_stops.iter().find(|stop| is_for(run, &stop.printer)));
        }
        if answer.warning_answers_dropped > 0 {
            let text = "PenguinSlicer gave a warning answer of a shape this version does not know; it is not acted on";
            self.note("warning_answer_dropped", text, json!({}));
        }
        for run in &runs {
            run.on_warning_answer(answer.warning_answers.iter().find(|own| is_for(run, &own.printer)));
        }
        self.take_changes(&answer.connection_changes, carried);
        for run in &runs {
            let named = answer.remove.iter().filter(|remove| is_for(run, &remove.printer));
            run.named_files(named.map(|remove| remove.file.clone()).collect());
        }
        {
            let mut state = self.state();
            for asked in answer.values_asked {
                if !state.asked.contains(&asked.ask) && !state.asks.contains(&asked) {
                    state.asks.push_back(asked);
                }
            }
        }
        if let Some(pictures) = &self.around.pictures {
            let asks = answer.pictures_asked.into_iter().map(|asked| Ask {
                picture: asked.picture,
                printer: asked.printer,
                form: asked.form,
                port: asked.port,
                path: asked.path,
            });
            pictures.asked(&asks.collect::<Vec<_>>());
        }
        if answer.jobs.is_empty() {
            self.say_idle();
        }
        let mut handed = vec![];
        for job in answer.jobs {
            if let Some(run) = self.run_named(&job["printer"]) {
                handed.push((run, job));
                continue;
            }
            let id = job["id"].as_str().unwrap_or_default();
            if self.state().unheld_said.insert(id.to_owned()) {
                let text = format!(
                    "job {id} names a printer this printer connector does not hold; left for PenguinSlicer"
                );
                self.note("job_for_printer_not_held", &text, json!({ "delivery": id }));
            }
        }
        handed
    }

    /// In the log file now and then, and never while a print this connector sent goes on.
    fn say_idle(&self) {
        let runs = self.runs();
        let last = self.state().last_idle_log_at;
        if !runs.iter().all(|run| run.is_idle()) || !self.due(last, self.around.timing.idle_log_every_seconds)
        {
            return;
        }
        let now = self.now();
        self.state().last_idle_log_at = Some(now);
        let state = |run: &Arc<PrinterRun>| run.seen_state().map_or("None", PrinterState::word);
        let states = runs.iter().map(state).collect::<Vec<_>>().join(", ");
        let reports = if runs.len() == 1 { "the printer reports" } else { "the printers report" };
        let shown = if states.is_empty() { "nothing" } else { &states };
        let text =
            format!("nothing sent to print: waiting for a print from PenguinSlicer ({reports} {shown})");
        let given = Some(&states).filter(|states| !states.is_empty());
        self.note("idle", &text, json!({ "printer_state": given }));
    }

    /// The connection changes the answer gives, and those the body carried, which are heard now.
    fn take_changes(&self, given: &[Value], carried: &Carried) {
        for (run, report) in &carried.changes {
            match run {
                Some(run) => {
                    if let Some(looks) = &run.looks {
                        looks.synced(report);
                    }
                }
                None => self.foreign.synced(report),
            }
        }
        self.additions.synced(&carried.additions);
        for change in given {
            if change["add"] == true {
                self.additions.given(change);
                continue;
            }
            if let Some(run) = self.run_named(&change["printer"]) {
                if let Some(looks) = &run.looks {
                    looks.given(change);
                }
                continue;
            }
            if let (Some(id), Some(printer)) = (change["id"].as_str(), change["printer"].as_str()) {
                self.state().foreign_printers.insert(id.to_owned(), printer.to_owned());
            }
            self.foreign.given(change, "");
        }
    }

    /// PenguinSlicer says to forget a printer: its check is dropped, it leaves the settings, and no job of
    /// it goes on.
    fn forget(&self, printer: &str) {
        self.additions.forget(printer);
        let was_held = self.written(self.around.writer.forget(printer));
        let _ = paths::remove(&last_connection::path_in(&self.around.home, printer));
        let run = self.run_for(Some(printer));
        if let Some(run) = &run {
            let name = run.name();
            self.drop_run(run);
            self.say(&format!(
                "{name} was removed in PenguinSlicer. This printer connector no longer keeps its {}.",
                login_words(run.is_prusa())
            ));
        }
        if was_held || run.is_some() {
            let text = format!("forgot printer {printer}, as PenguinSlicer asked");
            self.note("printer_forgotten", &text, json!({ "printer": printer }));
        }
    }

    /// PenguinSlicer names the printer of before. Its files take the names that go with its id.
    fn assign(&self, printer: &str) {
        let runs = self.runs();
        if runs.iter().any(|run| run.id() == printer) {
            return;
        }
        let Some(run) = runs.iter().find(|run| run.id().is_empty()) else { return };
        let paired_at = self.around.writer.settings().pairing.map(|pairing| pairing.paired_at);
        self.keep(run, |own| {
            own.printer = printer.to_owned();
            own.pairing = paired_at.clone().unwrap_or_default();
        });
        let _ = last_connection::moved(&self.around.home, printer);
        run.assigned(printer);
        let text = format!("the printer of before is printer {printer}, as PenguinSlicer named it");
        self.note("printer_assigned", &text, json!({ "printer": printer }));
    }

    /// Answer one ask for a printer's three values, once: a failure is not sent again, since the page
    /// offers to ask again. No value is said anywhere. True when one was tried.
    fn answer_ask(&self) -> bool {
        let asked = {
            let mut state = self.state();
            let Some(asked) = state.asks.pop_front() else { return false };
            remember(&mut state.asked, &asked.ask, ASKED_KEPT);
            asked
        };
        let printer = self.around.writer.with_id(&asked.printer).map(|(_, printer)| printer);
        let printer = printer.filter(|printer| !printer.unknown).map(|printer| {
            let (mqtt, ftps) = (printer.printer_mqtt_port, printer.printer_ftps_port);
            let address = &printer.printer_ip;
            let printer_ip =
                if mqtt > 0 && ftps > 0 { format!("{address}:{mqtt},{ftps}") } else { address.clone() };
            Printer { printer_ip, ..printer }
        });
        let ValuesAsked { ask, printer: id } = &asked;
        match self.shared.relay.printer_values(&asked, printer.as_ref()) {
            Err(error @ RelayError::Removed { .. }) => self.on_removed(&error),
            Err(error) => {
                let reason = relay_reason(&error);
                let text = format!(
                    "could not answer PenguinSlicer's ask {ask} for printer {id} ({reason}); not sent again"
                );
                self.note("printer_values_not_given", &text, json!({ "printer": id }));
            }
            Ok(taken) => {
                self.event("printer_values_given", json!({"printer": id, "ask": ask}));
                if !taken {
                    let text = format!("PenguinSlicer no longer waited for the ask {ask}");
                    self.note("printer_values_dropped", &text, json!({ "printer": id }));
                }
            }
        }
        true
    }

    // -- acknowledgements ---------------------------------------------------------------------------------------------------

    /// PenguinSlicer had this process's word on the job.
    pub(crate) fn has_acknowledged(&self, job: &str) -> bool {
        self.state().acknowledged.iter().any(|own| own == job)
    }

    /// The same, or the word is on its way.
    pub(crate) fn has_dealt_with(&self, job: &str) -> bool {
        self.has_acknowledged(job) || self.state().pending.contains_key(job)
    }

    fn send_due_ack(&self) -> bool {
        let now = self.now();
        let (job, pending) = {
            let mut state = self.state();
            let due = state.pending.iter().filter(|(_, pending)| pending.due <= now);
            let first = due.min_by(|(_, one), (_, other)| one.due.total_cmp(&other.due));
            let Some(job) = first.map(|(job, _)| job.clone()) else { return false };
            let Some(pending) = state.pending.remove(&job) else { return false };
            (job, pending)
        };
        self.acknowledge(&job, pending.ack, Some(pending.wait_s), pending.stage);
        true
    }

    /// Say how a job ended. It is remembered only when the answer was definite. After any other it is sent
    /// again later, and is not lost when this process dies before that: PenguinSlicer offers the job again,
    /// and the next process answers from the printer's own report without sending the file twice.
    ///
    /// `wait_s` is the wait before this try, for one sent again.
    pub(crate) fn acknowledge(&self, job: &str, mut ack: Ack, wait_s: Option<f64>, stage: &'static str) {
        ack.detail = ack.detail.map(capped);
        let first = {
            let mut state = self.state();
            let first = !state.ended_said.iter().any(|own| own == job);
            if first {
                remember(&mut state.ended_said, job, ACKS_KEPT);
            }
            first
        };
        if first {
            let code = ack.code.as_deref().unwrap_or_default();
            self.event("job_ended", json!({"delivery": job, "ok": ack.ok, "code": code, "stage": stage}));
            if !ack.ok {
                self.say(&not_sent_line(code));
            }
        }
        let mut told = ack.clone();
        if !self.shared.relay.relay_can("remove_files") {
            told.printer_file = None;
        }
        let holds = match self.shared.relay.ack(job, &told) {
            Ok(holds) => holds,
            // Nobody waits for it any more.
            Err(error @ RelayError::Removed { .. }) => return self.on_removed(&error),
            Err(error) => {
                let wait_s = wait_s.map_or(self.around.timing.retry_seconds, retrying::next_wait);
                let jittered = self.shared.jittered(wait_s);
                let due = self.now() + jittered;
                self.state().pending.insert(job.to_owned(), Pending { ack, stage, wait_s, due });
                let text = format!("could not acknowledge {job}: {error}; will try again in {jittered:.0}s");
                let given =
                    json!({"delivery": job, "wait_s": round(jittered, 1), "reason": relay_reason(&error)});
                return self.note("ack_failed", &text, given);
            }
        };
        if !self.has_acknowledged(job) {
            remember(&mut self.state().acknowledged, job, ACKS_KEPT);
        }
        let what = if ack.ok {
            "it started".into()
        } else {
            format!("it did not start: {}", ack.error.as_deref().unwrap_or("None"))
        };
        let text = format!("job {job}: PenguinSlicer has been told {what}");
        self.note("ack_sent", &text, json!({"delivery": job, "ok": ack.ok, "held": holds}));
        if !holds {
            let text = format!("PenguinSlicer no longer holds job {job}; treating it as finished");
            self.note("job_not_held", &text, json!({ "delivery": job }));
        }
    }

    // -- the loop --------------------------------------------------------------------------------------------------------------

    /// One pass. It does at most one request to PenguinSlicer of its own, but for a report, which has waits
    /// of its own and goes first.
    pub fn tick(&self) {
        if let Some(telemetry) = &self.around.telemetry {
            telemetry.send_due(Some(&self.relay_watch));
        }
        for run in self.runs() {
            if let Some(looks) = &run.looks {
                looks.tick();
            }
        }
        self.additions.work();
        if let Some(pictures) = &self.around.pictures {
            pictures.tick();
        }
        {
            let _answering = held(&self.answering);
            for run in self.runs() {
                run.forget_left_pause();
                run.settle_warning_answer(false);
            }
        }
        let blocked = self.state().backoff_until;
        if blocked.is_some_and(|until| self.now() < until) {
            return;
        }
        if self.shared.relay.token().is_empty() {
            return self.pair();
        }
        if self.send_due_ack() || self.answer_ask() {
            return;
        }
        self.sync();
        self.runs().iter().for_each(|run| run.remove_named_file());
    }

    fn doing(&self) -> &'static str {
        let of_a_job = self.runs().iter().find_map(|run| run.doing());
        of_a_job.unwrap_or(if self.shared.relay.token().is_empty() { "pairing" } else { "syncing" })
    }

    fn is_replaced(&self) -> bool {
        self.around.update.as_ref().is_some_and(|update| update.is_in_place())
    }

    /// Pass after pass until `stop`, or until a newer program is in the place of this one. A fault in one is told, and the next comes after a wait.
    pub fn run_forever(&self) {
        while !self.around.stop.asked() {
            if let Err(panic) = catch_unwind(AssertUnwindSafe(|| self.tick())) {
                self.broke(self.doing(), &fault_of(&*panic));
            }
            if self.is_replaced() {
                return;
            }
            let look = self.loop_watch.before();
            let tick = self.around.timing.tick_seconds;
            self.around.clock.sleep(tick);
            self.loop_watch.after(&look, tick, self.doing());
        }
    }
}

/// The body's entry of a printer kept as unknown to PenguinSlicer, which is never connected to.
fn unknown_entry(printer: &Printer) -> Value {
    let mut entry = Picture::default().to_json();
    let model = Some(&printer.printer_model).filter(|model| !model.is_empty());
    let found_by = Some(&*printer.printer_found_by).filter(|by| !by.is_empty()).unwrap_or("typed");
    entry.extend(fields(json!({
        "printer": printer.printer, "model": model, "found_by": found_by, "found_age_s": null,
        "report_age_s": null, "job_progress": null, "outage": null, "followed": null,
    })));
    entry.into()
}

#[cfg(test)]
mod tests;
