//! One delivery job, from its fetch to the evidence of its start, from `run_loop.py`: the riskiest
//! part of the connector. A mistake here starts a print twice, or on a plate that is not empty.
//!
//! The order is the safety. Every wait comes before the start gate, where a cancel still ends the job.
//! After the gate there is one look at the printer and no wait: the command goes then or never. The
//! note goes to the disk before the command, so that a connector that dies from there on still holds
//! the printer when it starts again. A command that may have gone counts as sent, and the printer's own
//! report says what became of it; it is never sent twice (delivery/README-details.md, "How a start is
//! decided").

use std::fs;
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::path::Path;
use std::sync::Arc;

use serde_json::{Value, json};

use crate::file_removal;
use crate::planted;
use crate::ports::*;
use crate::print_names::{prusa_name, reports_file, safe_file_name, strip_job_suffix, suffixed_name};
use crate::print_sighting::{for_a_person, is_going};
use crate::printer_link::{BeforeStart, Picture, Slot, State, quoted, slot_look};
use crate::printer_run::{PrinterRun, Progress, io_fault, is_fresh, one_line};
use crate::relay_client::{Ack, Download, Gate, RelayError};
use crate::start_hold::{Outcome, StartHold, Started};
use crate::start_record::Phase;
use crate::system::{fault_of, said};
use crate::telemetry::{fields, round};
use crate::{limits, paths, printer_values, python_json, retrying, sliced_file};

/// CHOICE: the start gate's yes is good for this long from the ask. Far above the time PenguinSlicer has to
/// answer: only a sleep of the computer passes it.
const GATE_YES_S: f64 = 60.0;
const DOWNLOAD_ATTEMPTS: u32 = 3;
const UPLOAD_ATTEMPTS: u32 = 3;

/// The job goes no further here.
enum Ended {
    /// It was acknowledged, or nobody waits for it any more.
    Done,
    /// The connector is stopping, or its printer was removed. The job is not acknowledged and its file
    /// is never started by this process.
    Stopped,
    /// PenguinSlicer's description of the job cannot be read.
    Broken(String),
}

type Step<T = ()> = Result<T, Ended>;

/// `value!r` of a number that may be missing.
fn shown(number: Option<i64>) -> String {
    number.map_or("None".into(), |number| number.to_string())
}

/// The printer's fault fields as it reported them, for the log and an acknowledgement's detail. What
/// they mean is PenguinSlicer's to read.
fn fault_numbers(picture: &Picture) -> Option<String> {
    let report = picture.printer_report.as_deref()?;
    let cut = |text: String, most| text.chars().take(most).collect::<String>();
    let mut parts = vec![];
    match report.get("print_error") {
        None | Some(Value::Null | Value::Bool(false)) => {}
        Some(Value::Number(number)) if number.as_f64() == Some(0.0) => {}
        Some(Value::String(text)) if text.is_empty() || text == "0" => {}
        Some(Value::String(text)) => parts.push(cut(format!("print_error {}", quoted(text)), 60)),
        Some(other) => parts.push(cut(format!("print_error {}", python_json::words(other)), 60)),
    }
    match report.get("hms") {
        None | Some(Value::Null) => {}
        Some(Value::Array(list)) if list.is_empty() => {}
        Some(hms) => parts.push(cut(format!("hms {}", python_json::text(hms)), 140)),
    }
    (!parts.is_empty()).then(|| parts.join("; "))
}

fn detail_of(picture: &Picture) -> String {
    format!(
        "state {}, file {}, faults {}, stage {}, {} percent",
        picture.state.word(),
        quoted(&picture.file),
        fault_numbers(picture).unwrap_or("none".into()),
        shown(picture.stage_code),
        shown(picture.percent)
    )
}

fn size_of(path: &Path) -> Option<u64> {
    fs::metadata(path).ok().map(|file| file.len())
}

fn failure(code: &str, reason: impl Into<String>, detail: impl Into<Option<String>>) -> Ack {
    Ack { error: Some(reason.into()), code: Some(code.to_owned()), detail: detail.into(), ..Ack::default() }
}

fn success() -> Ack {
    Ack { ok: true, ..Ack::default() }
}

/// A wait's own record of what the printer said, for the reason when it ends in vain.
struct Waited {
    from: f64,
    /// The seconds of whole, fresh pictures, and when the last one came.
    fresh_s: f64,
    last_fresh_at: Option<f64>,
}

impl PrinterRun {
    /// Run one job, and free the printer for the next however it ends.
    pub(crate) fn handle_job(self: &Arc<Self>, job: &str, given: &Value) {
        let ended = catch_unwind(AssertUnwindSafe(|| JobRun { run: self, job, given }.go()));
        let broke = |fault: Fault| {
            // The start command may have gone before the fault: its note holds the printer.
            if self.state().hold.is_none() {
                self.hold_from_note();
            }
            let fault = Fault { message: one_line(&fault.message), ..fault };
            let doing = self.doing().unwrap_or("other");
            let line = format!("job {job} failed unexpectedly: {}", fault.message);
            self.tell.error(doing, &fault, Some(job), Some(&line));
            if !self.run_loop().has_acknowledged(job) {
                let why = fault.message;
                self.acknowledge(job, failure("delivery.job_failed", why.clone(), why));
            }
        };
        match ended {
            Ok(Ok(()) | Err(Ended::Done)) => {}
            Ok(Err(Ended::Broken(why))) => {
                broke(Fault { kind: "BadJob".into(), message: why, place: None });
            }
            Ok(Err(Ended::Stopped)) => {
                let (kind, text) = if self.state().forgotten {
                    let text =
                        "PenguinSlicer removed this printer; the job goes no further and no start is sent";
                    ("job_dropped", text)
                } else {
                    let text = "the connector is stopping; the next run takes the job up where PenguinSlicer \
                                and the printer say it is";
                    ("job_left_for_next_run", text)
                };
                self.note(kind, &format!("job {job}: {text}"), json!({ "delivery": job }));
            }
            Err(panic) => broke(fault_of(&*panic)),
        }
        let mut state = self.state();
        (state.progress, state.printer_file) = (None, None);
        (state.running, state.cancel_requested) = (None, false);
    }
}

struct JobRun<'a> {
    run: &'a Arc<PrinterRun>,
    job: &'a str,
    /// PenguinSlicer's description of it.
    given: &'a Value,
}

impl JobRun<'_> {
    // -- small things ------------------------------------------------------------------------------

    fn stage(&self, stage: &'static str, given: Value) {
        let progress = Progress { job: self.job.to_owned(), stage, fields: fields(given) };
        self.run.state().progress = Some(progress);
    }

    /// A line of the log file, with the job's name before it.
    fn note(&self, kind: &str, text: &str, given: Value) {
        self.run.note(kind, &format!("job {}: {text}", self.job), self.about(given));
    }

    fn event(&self, name: &str, given: Value) {
        self.run.event(name, self.about(given));
    }

    fn about(&self, given: Value) -> Value {
        let mut about = fields(json!({ "delivery": self.job }));
        about.extend(fields(given));
        about.into()
    }

    fn end<T>(&self, ack: Ack) -> Step<T> {
        self.run.acknowledge(self.job, ack);
        Err(Ended::Done)
    }

    fn cancelled(&self) -> bool {
        self.run.state().cancel_requested
    }

    fn is_stopping(&self) -> bool {
        self.run.shared.stop.asked() || self.run.state().forgotten
    }

    fn check_stop(&self) -> Step {
        if self.is_stopping() { Err(Ended::Stopped) } else { Ok(()) }
    }

    fn end_cancelled<T>(&self, uploaded: Option<&str>) -> Step<T> {
        if let Some(name) = uploaded {
            self.remove(name);
        }
        self.note("cancelled", "cancelled; it was never started on the printer", json!({}));
        self.end(failure("delivery.cancelled", "cancelled", None))
    }

    /// Remove the job's file. The line says what the printer answered to that.
    fn remove(&self, name: &str) {
        let (outcome, answer) = self.run.link.delete(name);
        self.run.own_file_removed(name, outcome);
        let text = match outcome {
            Removal::Removed => format!("removed {name} from the printer"),
            Removal::NotOnPrinter => format!("{name} was not on the printer"),
            Removal::Unconfirmed => format!(
                "warning: could not confirm that {name} was removed from the printer ({answer}); it is \
                 harmless there, but can be deleted on its screen"
            ),
        };
        self.note("file_removed", &text, json!({"outcome": outcome.word(), "detail": one_line(&answer)}));
    }

    /// Wait, a tick at a time. True when the job was cancelled.
    fn wait(&self, seconds: f64) -> Step<bool> {
        let end = self.run.now() + seconds;
        while self.run.now() < end {
            self.check_stop()?;
            if self.cancelled() {
                return Ok(true);
            }
            let left = end - self.run.now();
            self.run.shared.clock.sleep(self.run.shared.timing.tick_seconds.min(left));
        }
        self.check_stop()?;
        Ok(self.cancelled())
    }

    // -- the whole of it ----------------------------------------------------------------------------

    fn go(&self) -> Step {
        let filename = self.given["filename"].as_str();
        let filename = filename.ok_or_else(|| Ended::Broken("the job names no file".into()))?;
        // The name comes from PenguinSlicer: it is made safe before it is one on the printer or here.
        let name = &self.name_on_the_printer(filename, self.job);
        let granted = self.given["start_granted"] == true;
        let granted_age_s = age(&self.given["start_granted_age_s"]);

        self.adopt_previous_start();
        // 1. The printer already prints this job: a connector that died after the start command must not
        //    print the part a second time.
        let already = format!("the printer already has {name}; not uploading it again");
        if self.acknowledge_if_going(name, &self.run.picture(), Some(&already)) {
            return Ok(());
        }
        // 2. A start was granted before, to an earlier run or to another connector with the same pairing:
        //    whatever became of it, it is never started again. The note that names this job says the same,
        //    whatever PenguinSlicer says. A job with a start granted and no `previous_start` is the last
        //    start on this printer, so a damaged or older note gives way to it.
        if granted && !self.given["previous_start"].is_object() {
            self.note_overtaken(self.job, name, granted_age_s);
        }
        let held = self.run.state().hold.as_ref().is_some_and(|hold| hold.is_for(self.job));
        if granted || held {
            let text = "the start was already granted, so it is never started again from here; waiting for \
                        the printer to report it";
            self.note("start_already_granted", text, json!({}));
            // A start granted means that the file was uploaded.
            self.run.state().printer_file = Some(name.clone());
            self.stage("starting", json!({}));
            let hold = self.rebuilt_hold(self.job, name, granted_age_s);
            return self.await_start(name, hold, self.run.shared.clock.moment());
        }
        if self.given["cancel"] == true {
            return self.end_cancelled(None);
        }
        // Left out, it is the external spool, and the start command says nothing of it. A place that a
        // start cannot name is refused before anything is fetched.
        let source = match self.given.get("print_from").map(printer_values::source).transpose() {
            Ok(source) => source,
            Err(why) => {
                let reason = "the printer connector cannot start a print from the chosen filament source";
                let detail = format!("{}; not uploaded", one_line(&why));
                return self.end(failure("delivery.filament_source_unnamable", reason, detail));
            }
        };

        self.await_free_printer(None)?; // 3
        let sliced = self.run.shared.downloads.join(suffixed_name(&safe_file_name(filename), self.job));
        let file = self.run.shared.downloads.join(name);
        // 4 and 5
        let taken = self
            .download(&sliced)
            .and_then(|()| self.unpack(&sliced, &file))
            .and_then(|()| self.upload(&file, name));
        // It is PenguinSlicer's, not this computer's: it goes as soon as the printer has it.
        let _ = (paths::remove(&sliced), paths::remove(&file));
        taken?;
        self.before_start(name, source)?;
        self.gate(name)?; // 6
        self.start(name, source) // 7
    }

    /// The name a job's file has on this printer. A Prusa is sent the G-code alone.
    fn name_on_the_printer(&self, filename: &str, job: &str) -> String {
        let name = safe_file_name(filename);
        let name = if self.run.is_prusa() { prusa_name(&name) } else { name };
        suffixed_name(&name, job)
    }

    /// Take the G-code out of the sliced file for a Prusa. A Bambu Lab printer takes the file as it is.
    fn unpack(&self, sliced: &Path, file: &Path) -> Step {
        if sliced == file {
            return Ok(());
        }
        match sliced_file::take_gcode(sliced, file) {
            Ok(size) => {
                self.note("gcode_unpacked", "took the G-code out of the sliced file", json!({"bytes": size}));
                let _ = paths::remove(sliced);
                Ok(())
            }
            Err(error) => {
                let why = one_line(&error.to_string());
                let reason = "could not take the G-code out of the sliced file";
                self.end(failure("delivery.job_failed", reason, why))
            }
        }
    }

    // -- a start of before ------------------------------------------------------------------------------

    /// The hold for a start this process did not send, granted `age_s` ago. When this process holds the
    /// printer for this job already, from the note or its own command, that hold is kept, since it knows
    /// whether the command went, and one from the note takes the grant's age.
    fn rebuilt_hold(&self, job: &str, name: &str, age_s: Option<f64>) -> StartHold {
        let now = self.run.now();
        if let Some(hold) = self.run.state().hold.as_mut().filter(|hold| hold.is_for(job)) {
            if let (Some(age_s), false) = (age_s, hold.sent_here) {
                hold.take_age(age_s, now);
            }
            return hold.clone();
        }
        let of = Started { job: job.to_owned(), name: name.to_owned() };
        let shared = &self.run.shared;
        StartHold::rebuilt(Some(of), now, age_s.unwrap_or(0.0), &shared.timing).with(&shared.planted)
    }

    /// PenguinSlicer names the printer's last start granted. An earlier job's that this process has not
    /// settled holds the printer until the evidence settles it.
    fn adopt_previous_start(&self) {
        let previous = &self.given["previous_start"];
        let (Some(id), Some(filename)) = (previous["id"].as_str(), previous["filename"].as_str()) else {
            return;
        };
        if id == self.job || self.run.run_loop().has_acknowledged(id) {
            return;
        }
        let name = self.name_on_the_printer(filename, id);
        let hold = self.run.state().hold.clone();
        let age_s = age(&previous["age_s"]);
        let settled = age_s.is_some_and(|age_s| age_s >= self.run.shared.timing.start_settle_seconds);
        // The word that a younger start ended is not enough: the end PenguinSlicer read may be the previous
        // print's, left over, and the print still to come. It holds like any other.
        if previous["ended"] == true && settled {
            // PenguinSlicer followed that print to the printer's own report of its end, so it is settled,
            // and the hold rebuilt for it goes. So does one from a note that names another start: the last
            // start is the note's or a later one, granted only once the note's had settled.
            if let Some(hold) = hold.filter(|hold| !hold.sent_here && (hold.is_for(id) || hold.recorded)) {
                self.run.drop_hold(&hold);
            }
            let text =
                format!("the printer's earlier print {name} (job {id}) has ended, as PenguinSlicer saw");
            return self.note("earlier_print_ended", &text, json!({}));
        }
        if hold.is_some() {
            if !self.note_overtaken(id, &name, age_s) {
                // The note already holds the printer for that start, and takes the grant's age.
                let now = self.run.now();
                let mut state = self.run.state();
                let hold = state.hold.as_mut().filter(|hold| hold.is_for(id) && !hold.sent_here);
                if let (Some(hold), Some(age_s)) = (hold, age_s) {
                    hold.take_age(age_s, now);
                }
            }
            return;
        }
        let hold = self.rebuilt_hold(id, &name, age_s);
        self.run.state().hold = Some(hold);
        let text = format!(
            "the printer was sent {name} (job {id}) before this process started; no other print starts until \
             the printer shows what became of it"
        );
        self.note("earlier_start_held", &text, json!({}));
    }

    /// PenguinSlicer names `job` as the printer's last start granted. A hold from a note that is damaged
    /// or names another job gives way to it: a note is written only after its own grant, so the last
    /// grant is the note's start or a later one, granted only once the note's had settled. The printer
    /// stays held, now by the start named, and the note goes when that settles. True when it was replaced.
    fn note_overtaken(&self, job: &str, name: &str, age_s: Option<f64>) -> bool {
        let Some(hold) = self.run.state().hold.clone() else { return false };
        if !hold.recorded || hold.sent_here || hold.is_for(job) {
            return false;
        }
        let mut replaced = self.rebuilt_hold(job, name, age_s);
        replaced.recorded = true;
        self.run.state().hold = Some(replaced);
        let was = match &hold.of {
            None => "could not be read".to_owned(),
            Some(of) => format!("names an earlier start ({}, job {})", of.name, of.job),
        };
        let text = format!(
            "the note of the last start command {was}; PenguinSlicer's last start on this printer is {name} \
             (job {job}), so the printer is held for that one until it shows what became of it"
        );
        self.run.note("start_note_overtaken", &text, json!({ "delivery": job }));
        true
    }

    /// Show a picture to the hold another job left. True while it holds.
    fn watch_foreign_hold(&self, picture: &Picture) -> bool {
        let settled = {
            let now = self.run.now();
            let mut state = self.run.state();
            let Some(hold) = state.hold.as_mut().filter(|hold| !hold.is_for(self.job)) else { return false };
            let Some(outcome) = hold.watch(picture, now, is_fresh(picture), 0.0) else { return true };
            (hold.clone(), outcome)
        };
        let (hold, outcome) = settled;
        self.run.drop_hold(&hold);
        let word = match outcome {
            Outcome::Going => "going",
            Outcome::Ended => "ended",
            Outcome::NoPrint => "no_print",
        };
        let Some(of) = &hold.of else {
            let shows = match outcome {
                Outcome::Going => "the printer is printing a file",
                _ => "the printer showed no print going",
            };
            let text = format!("the start command of the unreadable note is settled: {shows}");
            self.run.note("earlier_start_settled", &text, json!({ "outcome": word }));
            return false;
        };
        let shows = match outcome {
            Outcome::Going => "the printer is printing it",
            Outcome::Ended => "the printer reports it ended",
            Outcome::NoPrint => "the printer did not start it",
        };
        let text = format!("the earlier start of {} (job {}) is settled: {shows}", of.name, of.job);
        self.run.note("earlier_start_settled", &text, json!({"outcome": word, "delivery": of.job}));
        false
    }

    // -- the wait for a free printer -----------------------------------------------------------------------

    /// Wait for a whole, fresh picture that shows no print going on, with no earlier start command still
    /// holding the printer. Asked when the job arrives, between tries of the upload and before each ask of
    /// the start gate, so two files can never overlap on a printer that went quiet or was slow to show the
    /// last print. `uploaded` is the file on the printer, removed when the job ends here.
    ///
    /// A fresh report of a print going on, or of a state this version does not know, ends the job at once,
    /// and so does `printer_wait_seconds` without a free printer.
    fn await_free_printer(&self, uploaded: Option<&str>) -> Step {
        let timing = &self.run.shared.timing;
        let mut waited = Waited { from: self.run.now(), fresh_s: 0.0, last_fresh_at: None };
        let (mut last_look, mut last_log, mut last_request) = (None, None, None);
        let due = |last: Option<f64>, now: f64, every: f64| last.is_none_or(|at| now - at >= every);
        loop {
            if self.cancelled() {
                return self.end_cancelled(uploaded);
            }
            let picture = self.run.picture();
            let held = self.watch_foreign_hold(&picture);
            let now = self.run.now();
            let fresh = is_fresh(&picture);
            if fresh {
                if let (Some(look), true) = (last_look, waited.last_fresh_at == last_look) {
                    waited.fresh_s += now - look;
                }
                waited.last_fresh_at = Some(now);
                self.refuse_if_not_free(&picture, uploaded)?;
                if !held {
                    return Ok(());
                }
            }
            last_look = Some(now);
            let so_far = now - waited.from;
            if so_far >= timing.printer_wait_seconds {
                return self.end_unstarted_after_wait(uploaded, &picture, held, &waited);
            }
            // One stage while the printer speaks now and then: a report that aged between two of a slow
            // printer's is asked for again, and the stage the user reads stays. A printer quiet for longer
            // is the wait for the printer.
            let speaks = waited.last_fresh_at.is_some_and(|at| now - at <= timing.held_word_seconds);
            let holds = held && speaks;
            self.stage(if holds { "waiting_for_earlier_print" } else { "waiting_for_printer" }, json!({}));
            if !(holds && fresh) && due(last_request, now, timing.report_request_seconds) {
                last_request = Some(now);
                self.run.link.whole_report();
            }
            if due(last_log, now, timing.log_every_seconds) {
                last_log = Some(now);
                self.say_waiting(&picture, holds, so_far as i64);
            }
            self.wait(timing.printer_poll_seconds)?;
        }
    }

    fn say_waiting(&self, picture: &Picture, holds: bool, waited: i64) {
        let (state, age) = (picture.state.word(), picture.report_age_s);
        if holds {
            let of = self.run.state().hold.as_ref().and_then(|hold| hold.of.clone());
            let what = match of {
                Some(of) => format!("{}, sent before this one", of.name),
                None => "the start command named in an unreadable note".into(),
            };
            let text = format!("waiting for the printer to show what became of {what} ({waited}s so far)");
            self.note("waiting_for_earlier_print", &text, json!({ "waited_s": waited }));
        } else if picture.state == State::Unreachable {
            let text = format!("waiting for the printer to answer ({waited}s so far)");
            self.note("waiting_for_printer", &text, json!({"waited_s": waited, "printer_state": state}));
        } else {
            let text = format!(
                "waiting for a fresh report from the printer (its last is {age} s old) before going on \
                 ({waited}s so far)"
            );
            let given = json!({"waited_s": waited, "printer_state": state, "report_age_s": age});
            self.note("waiting_for_printer", &text, given);
        }
    }

    /// The wait was in vain. An earlier start that still holds the printer is the reason whenever the
    /// printer answered at all; a printer that never did is.
    fn end_unstarted_after_wait(
        &self,
        uploaded: Option<&str>,
        picture: &Picture,
        held: bool,
        waited: &Waited,
    ) -> Step {
        let limit = self.run.shared.timing.printer_wait_seconds;
        let minutes = (limit / 60.0).floor() as i64;
        let now = self.run.now();
        if let Some(name) = uploaded {
            self.remove(name);
        }
        let so_far = (now - waited.from) as i64;
        let last = format!("the last report: {}, {} s old", detail_of(picture), picture.report_age_s);
        let answered = match waited.last_fresh_at {
            None => format!("no whole, fresh report from the printer in the {so_far} s waited"),
            Some(at) => format!(
                "whole, fresh reports from the printer for {} s of the {so_far} s waited, the last {} s ago",
                waited.fresh_s as i64,
                (now - at) as i64
            ),
        };
        let hold = self.run.state().hold.clone().filter(|_| held && waited.last_fresh_at.is_some());
        let fields = fields(json!({ "minutes": minutes }));
        let Some(hold) = hold else {
            let reason = format!("the printer did not answer for {minutes} min");
            let detail = format!("{answered}; {last}");
            let ack = failure("delivery.printer_unreachable_at_start", reason, detail);
            return self.end(Ack { fields, ..ack });
        };
        let what = match &hold.of {
            Some(of) => format!("job {} ({})", of.job, of.name),
            None => "the file named in an unreadable note".into(),
        };
        let sent = if hold.start_known { "was sent" } else { "may have been sent" };
        let detail = format!(
            "{what} {sent} a start command {} s ago; {} s of the {} s of whole, fresh reports that settle it \
             have come, none showing that print going; {answered}; {last}",
            (now - hold.sent_at) as i64,
            hold.counted as i64,
            hold.required as i64
        );
        let reason = format!(
            "the printer did not show within {minutes} min what became of the print sent before this one"
        );
        self.end(Ack { fields, ..failure("delivery.earlier_start_unsettled", reason, detail) })
    }

    /// End the job when a fresh picture shows a print going on, or a state this version does not know.
    fn refuse_if_not_free(&self, picture: &Picture, uploaded: Option<&str>) -> Step {
        if let Some(name) = uploaded
            && self.acknowledge_if_going(name, picture, None)
        {
            return Err(Ended::Done);
        }
        if is_going(picture.state) {
            let name = for_a_person(&picture.file);
            let mut figures = fields(json!({ "name": name }));
            let mut reason = format!("the printer is busy with {name}");
            if let Some(percent) = picture.percent {
                figures.insert("percent".into(), percent.into());
                reason.push_str(&format!(" at {percent} percent"));
            }
            if let Some(uploaded) = uploaded {
                self.remove(uploaded);
                reason = format!("someone started {name} at the printer before this print");
            }
            let ack = failure("delivery.printer_busy_at_start", reason, detail_of(picture));
            return self.end(Ack { fields: figures, ..ack });
        }
        // A state that is neither known to be free nor known to be going.
        if !file_removal::is_free(picture.state) {
            let value = picture.unrecognised.clone();
            let value = value.unwrap_or_else(|| format!("state {}", quoted(picture.state.word())));
            if let Some(uploaded) = uploaded {
                self.remove(uploaded);
            }
            let text = format!(
                "the printer reports something this version does not know ({value}); the print is not started"
            );
            self.note("printer_state_unrecognised", &text, json!({ "value": value }));
            let reason = format!("the printer reported something this version does not know: {value}");
            let detail = format!("{value}; {}", detail_of(picture));
            return self.end(failure("delivery.printer_state_unrecognised_at_start", reason, detail));
        }
        Ok(())
    }

    /// Acknowledge when a whole, fresh picture shows our file going. The name carries the job's id, so
    /// it is never the print before: that is how a restarted connector knows a job it had started. An end
    /// that names our file is not enough here, since only `StartHold` can tell it from one left over.
    fn acknowledge_if_going(&self, name: &str, picture: &Picture, text: Option<&str>) -> bool {
        if !(is_fresh(picture)
            && is_going(picture.state)
            && reports_file(&picture.file, &picture.job_name, name))
        {
            return false;
        }
        if let Some(text) = text {
            self.run.note("already_going", text, json!({ "delivery": self.job }));
        }
        let hold = self.run.state().hold.clone().filter(|hold| hold.is_for(self.job));
        if let Some(hold) = hold {
            self.run.drop_hold(&hold);
        }
        self.run.acknowledge(self.job, Ack { printer_file: Some(name.to_owned()), ..success() });
        true
    }

    // -- the file ----------------------------------------------------------------------------------------------

    /// Fetch the sliced file. No answer from PenguinSlicer, most often a deploy, is waited for up to
    /// `gate_wait_seconds` and counts as no attempt: only a fetch that was answered counts toward the
    /// three, and shows that PenguinSlicer is back.
    fn download(&self, file: &Path) -> Step {
        let shared = &self.run.shared;
        let path = self.given["download_path"].as_str();
        let path = path.ok_or_else(|| Ended::Broken("the job gives no path to its file".into()))?;
        self.stage("downloading", json!({}));
        self.note("fetching", "downloading the sliced file", json!({}));
        let size = self.given["size"].as_u64();
        let progress = |received: u64| {
            self.stage("downloading", json!({"bytes_sent": received, "bytes_total": size}));
        };
        let cancelled = || self.cancelled() || self.is_stopping();
        let began = self.run.now();
        let (mut wait, mut attempts, mut tries, mut silent_since) = (shared.timing.retry_seconds, 0, 0, None);
        loop {
            tries += 1;
            let wanted = Download {
                path,
                to: file,
                size,
                sha256: self.given["sha256"].as_str(),
                progress: &progress,
                cancelled: &cancelled,
            };
            let error = match shared.relay.download(&wanted) {
                Ok(()) => {
                    let took = ((self.run.now() - began) * 1000.0) as i64;
                    let given = json!({"took_ms": took, "bytes": size_of(file), "attempts": tries});
                    self.event("fetch_done", given);
                    return Ok(());
                }
                Err(RelayError::Cancelled) => {
                    self.check_stop()?;
                    return self.end_cancelled(None);
                }
                Err(error) => error,
            };
            let why = one_line(&error.to_string());
            let about =
                json!({"attempt": tries, "reason": why, "detail": format!("{}: {why}", error.kind())});
            self.event("fetch_failed", about);
            let unreachable = matches!(error, RelayError::Unreachable(_));
            if unreachable {
                let since = *silent_since.get_or_insert(self.run.now());
                let limit = shared.timing.gate_wait_seconds;
                if self.run.now() - since >= limit {
                    let minutes = (limit / 60.0).floor();
                    let detail =
                        format!("PenguinSlicer could not be reached for {minutes} minutes; last: {why}");
                    return self.end(failure("delivery.download_failed", why, detail));
                }
            } else {
                silent_since = None;
                attempts += 1;
                if attempts == DOWNLOAD_ATTEMPTS {
                    let code = match error {
                        RelayError::Corrupt(_) => "delivery.download_corrupt",
                        _ => "delivery.download_failed",
                    };
                    let detail = format!("{DOWNLOAD_ATTEMPTS} attempts; last: {why}");
                    return self.end(failure(code, why, detail));
                }
            }
            let pause = shared.jittered(wait);
            let text = if unreachable {
                format!(
                    "waiting for PenguinSlicer before fetching the sliced file ({why}); asking again in \
                     {pause:.0}s"
                )
            } else {
                format!("the download did not work ({why}); trying again in {pause:.0}s")
            };
            self.note("fetch_retry", &text, json!({"wait_s": round(pause, 1), "answered": !unreachable}));
            if self.wait(pause)? {
                return self.end_cancelled(None);
            }
            wait = retrying::next_wait(wait);
        }
    }

    fn upload(&self, file: &Path, name: &str) -> Step {
        let shared = &self.run.shared;
        self.note("uploading", &format!("uploading to the printer as {name}"), json!({}));
        // From the first byte it may be on the printer: every acknowledgement from here names it, so that
        // PenguinSlicer can name it back to be removed, whatever became of it.
        self.run.state().printer_file = Some(name.to_owned());
        let progress = |sent: u64, total: u64| {
            self.stage("uploading", json!({"bytes_sent": sent, "bytes_total": total}));
        };
        let cancelled = || self.cancelled() || self.is_stopping();
        let size = size_of(file).ok_or_else(|| Ended::Broken("the fetched file is gone".into()))?;
        let began = self.run.now();
        let mut wait = shared.timing.retry_seconds;
        for attempt in 1.. {
            progress(0, size);
            let uploaded =
                self.run.link.upload(file, name, &Watching { progress: &progress, cancelled: &cancelled });
            let Spent { send_ms, close_ms, answer_ms, listing_ms } = uploaded.spent;
            let (sentence, detail) = match uploaded.outcome {
                Ok(note) => {
                    self.note("uploaded", &format!("uploaded; {note}"), json!({}));
                    let took = ((self.run.now() - began) * 1000.0) as i64;
                    self.event(
                        "upload_done",
                        json!({"took_ms": took, "bytes": size, "attempts": attempt,
                               "tls_version": uploaded.tls_version, "send_ms": send_ms,
                               "close_ms": close_ms, "answer_ms": answer_ms, "listing_ms": listing_ms}),
                    );
                    return Ok(());
                }
                Err(UploadError::Cancelled) if self.is_stopping() => {
                    self.remove(name);
                    return Err(Ended::Stopped);
                }
                Err(UploadError::Cancelled) => return self.end_cancelled(Some(name)),
                Err(UploadError::Failed { sentence, detail }) => (one_line(&sentence), detail),
            };
            let detail = if detail.is_empty() { sentence.clone() } else { detail };
            self.event(
                "upload_failed",
                json!({"attempt": attempt, "reason": sentence, "detail": detail, "send_ms": send_ms,
                       "close_ms": close_ms, "answer_ms": answer_ms, "listing_ms": listing_ms}),
            );
            if attempt == UPLOAD_ATTEMPTS {
                self.remove(name);
                let detail = format!("{UPLOAD_ATTEMPTS} attempts; last: {detail}");
                return self.end(failure("delivery.upload_failed", sentence, detail));
            }
            let pause = shared.jittered(wait);
            let text = format!("the upload did not work ({sentence}); trying again in {pause:.0}s");
            self.note("upload_retry", &text, json!({"attempt": attempt, "wait_s": round(pause, 1)}));
            if self.wait(pause)? {
                return self.end_cancelled(Some(name));
            }
            self.await_free_printer(Some(name))?;
            wait = retrying::next_wait(wait);
        }
        unreachable!("the last try returned")
    }

    // -- the start --------------------------------------------------------------------------------------------------

    /// The link's word before the gate is asked: a printer that reports only changes gives a whole report
    /// first. A refusal ends the job here, so no start is ever granted for it.
    fn before_start(&self, name: &str, source: Option<Source>) -> Step {
        self.stage("waiting_for_printer", json!({}));
        match self.run.link.before_start(source, &|| self.cancelled() || self.is_stopping()) {
            BeforeStart::Ready => Ok(()),
            BeforeStart::Interrupted => {
                self.remove(name);
                self.check_stop()?;
                self.end_cancelled(None)
            }
            BeforeStart::Refused(refusal) => {
                self.remove(name);
                self.end(failure(refusal.code, refusal.reason, refusal.detail))
            }
        }
    }

    /// Ask the start gate until it answers. Only its yes returns. Before each ask the printer must be free
    /// on a whole, fresh picture, and it is asked for a whole report, whose answer comes while the gate's
    /// is on its way: so the one look after the gate finds a fresh picture whenever the printer answers.
    fn gate(&self, name: &str) -> Step {
        let shared = &self.run.shared;
        let began = self.run.now();
        let mut wait = shared.timing.retry_seconds;
        loop {
            self.check_stop()?;
            self.await_free_printer(Some(name))?;
            self.run.link.whole_report();
            self.stage("starting", json!({}));
            let asked = self.run.now();
            self.run.state().gate_asked = Some(shared.clock.moment());
            let answer = shared.relay.start_gate(self.job, &shared.instance);
            let took = ((self.run.now() - asked) * 1000.0) as i64;
            let answered =
                |outcome| self.event("gate_answered", json!({"outcome": outcome, "took_ms": took}));
            let outcome = match answer {
                Ok(Gate::Refused) if shared.planted.has(planted::START_AFTER_THE_GATES_NO) => Gate::Start,
                Ok(outcome) => outcome,
                Err(error @ RelayError::Removed { .. }) => {
                    // A user removed this printer connector: it is never started from here.
                    self.run.run_loop().on_removed(&error);
                    self.remove(name);
                    let text = "not started: PenguinSlicer no longer accepts this connector for the printer";
                    self.note("not_started_unpaired", text, json!({}));
                    return Err(Ended::Done);
                }
                Err(error) => {
                    answered("unreachable");
                    let why = one_line(&error.to_string());
                    if self.run.now() - began >= shared.timing.gate_wait_seconds {
                        self.remove(name);
                        let reason = "PenguinSlicer could not be reached to start the print";
                        return self.end(failure("delivery.job_failed", reason, why));
                    }
                    let pause = shared.jittered(wait);
                    let text = format!(
                        "waiting for PenguinSlicer before starting the print ({why}); asking again in \
                         {pause:.0}s"
                    );
                    self.note("gate_retry", &text, json!({ "wait_s": round(pause, 1) }));
                    // A cancel is seen by the wait for a free printer.
                    self.wait(pause)?;
                    wait = retrying::next_wait(wait);
                    continue;
                }
            };
            match outcome {
                Gate::Start => {
                    answered("start");
                    self.run.state().gate_yes_at = Some(self.run.now());
                    return Ok(());
                }
                Gate::Cancelled => {
                    answered("cancelled");
                    return self.end_cancelled(Some(name));
                }
                Gate::Unknown => {
                    answered("unknown");
                    self.remove(name);
                    let text = "PenguinSlicer no longer holds this job, so it is not started";
                    self.note("not_started_not_held", text, json!({}));
                    return Err(Ended::Done);
                }
                Gate::Refused => {
                    answered("refused");
                    let text = "another connector holds the start of this job; not starting it here";
                    self.note("start_held_elsewhere", text, json!({}));
                    self.await_start(name, self.rebuilt_hold(self.job, name, None), shared.clock.moment())?;
                    return Err(Ended::Done);
                }
            }
        }
    }

    /// The build plate the job's parts were sliced for. Left out, it is Textured PEI.
    fn build_plate(&self) -> Option<&str> {
        self.given.get("build_plate")?.as_str()
    }

    /// Past the gate: one look, no wait, then the start command or none at all. The yes and the picture may
    /// be from before the computer slept: right before the command, both must still be young.
    fn start(&self, name: &str, source: Option<Source>) -> Step {
        let run = self.run;
        let shared = &run.shared;
        // Removed since the gate was asked: its link has ended, and would read as out of reach.
        if run.state().forgotten {
            return Err(Ended::Stopped);
        }
        // Before the look, so that no sleep falls between.
        let looked = shared.clock.moment();
        let picture = run.picture_after_the_gate();
        // Started already, by another connector with the same pairing: never again.
        let already = format!("the printer is already printing {name}; not starting it again");
        if self.acknowledge_if_going(name, &picture, Some(&already)) {
            return Err(Ended::Done);
        }
        let held = self.watch_foreign_hold(&picture);
        if !is_fresh(&picture) {
            self.remove(name);
            let detail = format!(
                "past the start gate, no whole, fresh report: {}, {} s old; not started",
                detail_of(&picture),
                picture.report_age_s
            );
            let reason = "the printer stopped answering just before the start";
            return self.end(failure("delivery.printer_unreachable_at_start", reason, detail));
        }
        self.refuse_if_not_free(&picture, Some(name))?;
        if held {
            self.remove(name);
            let hold = run.state().hold.clone();
            let known = hold.as_ref().is_some_and(|hold| hold.start_known);
            let what = hold
                .and_then(|hold| hold.of)
                .map_or("the job of an unreadable note".into(), |of| format!("job {}", of.job));
            let detail = format!(
                "{what} {} a start command and the printer has not shown what became of it; not started",
                if known { "was sent" } else { "may have been sent" }
            );
            let reason = "an earlier start still holds the printer";
            return self.end(failure("delivery.earlier_start_unsettled", reason, detail));
        }
        self.refuse_if_empty(name, source, &picture)?;
        self.stage("starting", json!({}));
        // The last moment at which a stop comes in before the command. After it, never.
        self.check_stop()?;
        let of = Started { job: self.job.to_owned(), name: name.to_owned() };
        if let Err(error) = run.note_start(&of, Phase::Sending) {
            run.tell.error("starting_print", &io_fault(&error), Some(self.job), None);
            self.remove(name);
            let path = run.state().start_note.clone();
            let detail = format!("{}: {}; not started", path.display(), one_line(&error.to_string()));
            let reason = "could not save the note of the start command, so it was not sent";
            return self.end(failure("delivery.start_not_recorded", reason, detail));
        }
        let yes_s = run.state().gate_asked.map_or(f64::INFINITY, |at| shared.clock.since(at));
        let report_s = (picture.report_age_s as f64 + shared.clock.since(looked)).floor();
        if yes_s > limits::seconds(GATE_YES_S) || !printer_values::fresh(report_s) {
            let _ = paths::remove(&run.state().start_note.clone());
            self.remove(name);
            let detail = format!(
                "past the start gate, PenguinSlicer's yes was {yes_s:.0} s old and the printer's report \
                 {report_s:.0} s, as when the computer slept; not started"
            );
            let reason = "too much time went by just before the start";
            return self.end(failure("delivery.printer_unreachable_at_start", reason, detail));
        }
        self.note("starting", "starting the print", json!({}));
        // A fault on the way out is one more way not to know whether the command went.
        let sent = catch_unwind(AssertUnwindSafe(|| run.link.start(name, source, self.build_plate())))
            .unwrap_or_else(|panic| Sent::MayHaveLeft(said(&*panic)));
        let refused = match &sent {
            Sent::Left | Sent::Answered { ok: true, .. } => false,
            Sent::No | Sent::Answered { ok: false, .. } => true,
            Sent::MayHaveLeft(_) if shared.planted.has(planted::RAISED_START_IS_REFUSED) => true,
            Sent::MayHaveLeft(why) => {
                // The printer's own report decides. It is never sent twice.
                let why = one_line(why);
                let line = format!(
                    "job {}: the start command may not have reached the printer ({why}); waiting for the \
                     printer to report it",
                    self.job
                );
                let fault = Fault { kind: "StartInDoubt".into(), message: why, place: None };
                run.tell.error("starting_print", &fault, Some(self.job), Some(&line));
                false
            }
        };
        if refused {
            // Nothing went, so nothing holds the printer.
            let path = run.state().start_note.clone();
            let _ = paths::remove(&path);
            let reason = "the printer refused the print start command";
            let detail = match sent {
                Sent::Answered { status, text, .. } => {
                    Some(format!("POST /api/v1/files/local answered {status}: {text}"))
                }
                _ => None,
            };
            return self.end(failure("delivery.start_refused", reason, detail));
        }
        if let Err(error) = run.note_start(&of, Phase::Sent) {
            // The note that says `sending` stays, and holds the printer all the same.
            let text = format!(
                "could not mark the note of the start command as sent ({}); it still holds the printer",
                one_line(&error.to_string())
            );
            self.note("start_note_not_marked", &text, json!({}));
        }
        let now = run.now();
        let hold = StartHold::sent(of, now, picture.state, &shared.timing).with(&shared.planted);
        let gate_yes_at = {
            let mut state = run.state();
            state.hold = Some(hold.clone());
            state.first_status_seen = false;
            state.gate_yes_at
        };
        run.sighting.started(self.job);
        let after = gate_yes_at.map(|at| ((now - at) * 1000.0) as i64);
        self.event("start_sent", json!({ "after_gate_ms": after }));
        self.stage("starting", json!({ "start_sent": true }));
        let text = format!("start accepted; waiting for the printer to report {name}");
        self.note("start_accepted", &text, json!({}));
        self.await_start(name, hold, looked)
    }

    /// The look after the gate for an AMS slot. Only a slot that the report lists and shows empty refuses
    /// the start. One that is not known does not: this look never stands between PenguinSlicer's tables
    /// and a send. The external spool is not looked for.
    fn refuse_if_empty(&self, name: &str, source: Option<Source>, picture: &Picture) -> Step {
        let Some(Source::Ams { unit, slot }) = source else { return Ok(()) };
        let report = picture.printer_report.clone().unwrap_or_default();
        match slot_look(&report, unit, slot) {
            Slot::Holds => Ok(()),
            Slot::NotKnown(why) => {
                self.event("filament_source_not_seen", json!({"why": why, "unit": unit, "slot": slot}));
                Ok(())
            }
            Slot::Empty => {
                self.remove(name);
                let detail = format!(
                    "AMS unit {unit} slot {slot} has no material in the printer's report; not started"
                );
                let reason = "the chosen filament slot holds no spool";
                self.end(failure("delivery.filament_source_empty_at_start", reason, detail))
            }
        }
    }

    // -- the evidence -------------------------------------------------------------------------------------------------

    /// Hold the printer and wait for the evidence of what became of the start command: the print seen
    /// going, an end proven to be this one's, or the settle time of whole, fresh pictures without it.
    ///
    /// While the printer is silent nothing is counted, since it may be printing the file, and it is asked
    /// for a whole report. So this wait has no end of its own: PenguinSlicer marks the job stale, and it
    /// goes on the moment the printer speaks. `looked` is this process's last look at the printer, before the
    /// command.
    fn await_start(&self, name: &str, mut hold: StartHold, mut looked: Moment) -> Step {
        let run = self.run;
        let timing = &run.shared.timing;
        let due = |last: Option<f64>, now: f64, every: f64| last.is_none_or(|at| now - at >= every);
        // The printer's own hold is a copy of this one, kept in step: another's job is left alone.
        let keep = |hold: &StartHold| {
            let mut state = run.state();
            if state.hold.as_ref().is_none_or(|held| held.is_for(self.job)) {
                state.hold = Some(hold.clone());
            }
        };
        keep(&hold);
        let (mut last_request, mut last_log, mut last_slow_log) = (None, None, None);
        let mut last_hold_check = run.now();
        let mut asked_s = 0.0;
        let clock = &run.shared.clock;
        loop {
            self.check_stop()?;
            let picture = run.picture();
            // The computer slept: the print may have ended.
            hold.unwatched |= clock.since(looked) >= timing.leftover_end_seconds;
            looked = clock.moment();
            let now = run.now();
            let fresh = is_fresh(&picture);
            self.note_first_status(name, &hold, &picture, now, fresh);
            let outcome = hold.watch(&picture, now, fresh, std::mem::take(&mut asked_s));
            if let Some(outcome) = outcome {
                run.drop_hold(&hold);
                return self.settled(name, &hold, outcome, &picture);
            }
            keep(&hold);
            if now - last_hold_check >= timing.hold_check_seconds {
                last_hold_check = now;
                let holds = self.relay_still_holds();
                asked_s = run.now() - now;
                if !holds {
                    // Nobody waits for this answer any more. The file stays, since it may be printing, and
                    // the hold stays: the next job waits for it to settle.
                    let text = "PenguinSlicer no longer holds this job; no longer waiting for the printer to \
                                report it (the printer stays held until it shows what became of the start)";
                    self.note("job_not_held", text, json!({}));
                    return Err(Ended::Done);
                }
            }
            if !fresh {
                if due(last_request, now, timing.report_request_seconds) {
                    last_request = Some(now);
                    run.link.whole_report();
                }
                if due(last_log, now, timing.log_every_seconds) {
                    last_log = Some(now);
                    let text = "waiting for the printer to report the print; it is not answering just now, so \
                                the wait is not counted";
                    self.note("waiting_for_start", text, json!({ "answering": false }));
                }
            }
            let waited = now - hold.sent_at;
            if waited >= timing.start_slow_seconds {
                let (waited, counted) = (waited as i64, hold.counted as i64);
                // `start_sent` only when the command is known to have gone.
                self.stage("start_not_shown", json!({"start_sent": hold.start_known, "waited_s": waited}));
                if due(last_slow_log, now, timing.log_every_seconds) {
                    last_slow_log = Some(now);
                    let text = format!(
                        "the printer has {name} and has not shown the print yet ({waited}s since the start \
                         command, {counted}s of fresh reports without it)"
                    );
                    let given = json!({"answering": true, "waited_s": waited, "counted_s": counted});
                    self.note("waiting_for_start", &text, given);
                }
            }
            run.shared.clock.sleep(timing.start_poll_seconds);
        }
    }

    /// The first whole, fresh status after this process's own start command: how long it took to come, and
    /// whether it showed the print.
    fn note_first_status(&self, name: &str, hold: &StartHold, picture: &Picture, now: f64, fresh: bool) {
        let spoke_at = now - picture.report_age_s as f64;
        if !hold.sent_here || !fresh || spoke_at < hold.sent_at {
            return;
        }
        if std::mem::replace(&mut self.run.state().first_status_seen, true) {
            return;
        }
        let shows = is_going(picture.state) && reports_file(&picture.file, &picture.job_name, name);
        let after = ((spoke_at - hold.sent_at) * 1000.0) as i64;
        self.event(
            "first_status_after_start",
            json!({"after_ms": after, "printer_state": picture.state.word(), "shows_print": shows,
                   "stage_code": picture.stage_code}),
        );
    }

    /// Acknowledge what the evidence says. `picture` is the one that settled it.
    fn settled(&self, name: &str, hold: &StartHold, outcome: Outcome, picture: &Picture) -> Step {
        match outcome {
            Outcome::Going => return self.end(success()),
            Outcome::Ended if picture.state == State::Finished => return self.end(success()),
            Outcome::Ended => {
                let numbers = fault_numbers(picture);
                let reason = format!("printer error: {}", numbers.as_deref().unwrap_or("unknown"));
                let ack = failure("delivery.printer_error_at_start", reason, detail_of(picture));
                return self.end(Ack { fields: fields(json!({ "error": numbers })), ..ack });
            }
            Outcome::NoPrint => {}
        }
        if let Some(other) = &hold.other {
            let started = strip_job_suffix(&other.file);
            let reason = format!("the printer started {started} instead");
            let ack = failure("delivery.start_other_file", reason, detail_of(other));
            return self.end(Ack { fields: fields(json!({ "name": started })), ..ack });
        }
        let seconds = self.run.shared.timing.start_settle_seconds as i64;
        let since = if hold.start_known {
            "after the start command"
        } else {
            "after the start gate (this process cannot know whether the start command was sent)"
        };
        let detail = format!(
            "{} s of whole, fresh reports from the printer {since} never showed {name}; the last: {}",
            hold.counted as i64,
            detail_of(picture)
        );
        let reason = format!("the printer did not start the file within {seconds}s");
        let ack = failure("delivery.start_timeout", reason, detail);
        self.end(Ack { fields: fields(json!({ "seconds": seconds })), ..ack })
    }

    /// Whether PenguinSlicer still holds the job, asked through the start gate. Only its own word that it
    /// does not ends the wait.
    fn relay_still_holds(&self) -> bool {
        match self.run.shared.relay.start_gate(self.job, &self.run.shared.instance) {
            Ok(outcome) => outcome != Gate::Unknown,
            Err(error @ RelayError::Removed { .. }) => {
                self.run.run_loop().on_removed(&error);
                false
            }
            Err(_) => true,
        }
    }
}

/// How long ago a start was granted, as PenguinSlicer measured it. None when it says nothing usable.
fn age(value: &Value) -> Option<f64> {
    value.as_f64().filter(|age| *age >= 0.0)
}
