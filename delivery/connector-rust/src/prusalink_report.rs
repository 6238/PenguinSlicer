//! What a Prusa does, read from PrusaLink's answers: the picture a sync tells of it, and the report
//! passed on. The table of states is that of
//! `docs/specs/2026-12-29-prusa-printers-design-details.md`, held to
//! `../tests/fixtures/prusalink-answers.json`, which the relay's reading is held to as well.
//!
//! READ, all of it but what `BELIEVED` marks: a print's job is gone from both answers the moment it ends,
//! and FINISHED and STOPPED stay for 11 seconds, or, with the PrusaLink built into a printer, until someone
//! leaves that screen. So the last print's file and figures are remembered here, and an ending stays in the
//! picture until a sync has told PenguinSlicer.

use std::sync::Arc;
use std::time::Duration;

use serde_json::{Value, json};

use crate::print_names::job_in_name;
use crate::printer_link::{Picture, State, quoted};
use crate::printer_report::Report;

pub const VERSION: &str = "/api/version";
pub const INFO: &str = "/api/v1/info";
pub const STATUS: &str = "/api/v1/status";
pub const JOB: &str = "/api/v1/job";

/// PrusaLink's words for the two faults that mean it has no printer: switched off or its cable out, and
/// the port for a Raspberry Pi off in the printer's settings. Every other ERROR is the printer's own.
const WITHOUT_PRINTER: [&str; 2] = ["Serial device does not exist", "RPi port is not enabled"];

/// One of PrusaLink's answers as it is passed on, without what names its owner's things.
pub fn message(method: &str, path: &str, status: u16, body: &Value) -> Value {
    let mut body = body.clone();
    if let Value::Object(fields) = &mut body {
        // Only its answers about itself have them; elsewhere `name` is a file's or a storage's.
        if fields.contains_key("hostname") || path == INFO {
            fields.retain(|key, _| !["name", "hostname", "serial"].contains(&key.as_str()));
        }
    }
    json!({"prusalink": {"method": method, "path": path, "status": status, "body": body}})
}

/// What became of a file sent: PrusaLink's answer or why there was none, the bytes to send, those that went
/// and how long it took.
pub fn of_upload(
    path: &str,
    answer: Result<(u16, &Value), String>,
    bytes: u64,
    sent: u64,
    took: Duration,
) -> Value {
    let (status, body, broke) = match answer {
        Ok((status, body)) => (json!(status), body.clone(), Value::Null),
        Err(why) => (Value::Null, Value::Null, why.into()),
    };
    let took_ms = took.as_millis() as u64;
    let upload = json!({"bytes": bytes, "bytes_sent": sent, "took_ms": took_ms, "broke": broke});
    json!({"prusalink": {"method": "PUT", "path": path, "status": status, "body": body, "upload": upload}})
}

/// Whether that `/api/version` is of the PrusaLink in a printer's own firmware. READ: the Raspberry Pi's
/// always names its printer's type in `original`, and the built-in one has no such field.
pub fn is_built_in(version: &Value) -> bool {
    version.is_object() && !version["original"].is_string()
}

/// The name of a job's file. READ: the built-in PrusaLink has the short name of the USB drive in `name`.
pub fn file_name(job: &Value) -> &str {
    let named = |key: &str| job["file"][key].as_str().filter(|name| !name.is_empty());
    named("display_name").or_else(|| named("name")).unwrap_or_default()
}

/// Whether the file is one this connector sends to a Prusa.
pub fn is_ours(file: &str) -> bool {
    file.ends_with(".gcode") && job_in_name(file).is_some()
}

#[derive(Clone, Default)]
struct Print {
    file: String,
    percent: Option<i64>,
    remaining_min: Option<i64>,
}

/// What an answer meant for the one who hears it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Heard {
    /// Nothing about what the printer does.
    Else,
    Status,
}

/// PrusaLink's answers as heard since the link was made.
#[derive(Default)]
pub struct Reading {
    /// Its answer about itself.
    version: Value,
    status: Option<Value>,
    job: Value,
    nozzle_diameter: Value,
    /// PrusaLink itself said that it has no printer yet.
    not_ready: bool,
    /// The print going, or the last one.
    print: Print,
    going: bool,
    /// The ending not told yet, by its number.
    held: Option<(u64, Picture)>,
    endings: u64,
}

fn whole(number: &Value) -> Option<i64> {
    number.as_f64().map(|number| number as i64)
}

impl Reading {
    /// A new connection: nothing of the one before is the printer's word now.
    pub fn begin(&mut self) {
        (self.status, self.job, self.not_ready) = (None, Value::Null, false);
    }

    /// One of PrusaLink's answers, in `message`'s form.
    pub fn hear(&mut self, document: &Value) -> Heard {
        let answer = &document["prusalink"];
        let body = &answer["body"];
        // What it answered to a start, a stop or a file says nothing of its state.
        if answer["method"].as_str().is_some_and(|method| method != "GET") {
            return Heard::Else;
        }
        match (answer["path"].as_str().unwrap_or_default(), answer["status"].as_u64()) {
            (_, Some(503)) => {
                (self.status, self.not_ready) = (None, true);
                return Heard::Status;
            }
            (VERSION, Some(200)) => self.version = body.clone(),
            (INFO, Some(200)) => self.nozzle_diameter = body["nozzle_diameter"].clone(),
            (JOB, Some(200)) => {
                self.job = body.clone();
                let file = file_name(body);
                if self.print.file != file {
                    self.print = Print { file: file.to_owned(), ..Print::default() };
                }
            }
            (JOB, Some(204)) => self.job = Value::Null,
            (STATUS, Some(200)) if body["printer"]["state"].is_string() => {
                self.take_status(body);
                return Heard::Status;
            }
            _ => {}
        }
        Heard::Else
    }

    fn take_status(&mut self, body: &Value) {
        self.not_ready = false;
        let job = &body["job"];
        // READ: the built-in one is BUSY, without a job, while a print recovers from a crash or a power cut.
        let word = body["printer"]["state"].as_str();
        if self.going && !job.is_object() && word == Some("BUSY") && is_built_in(&self.version) {
            self.status = Some(body.clone());
            return;
        }
        if job.is_object() {
            self.print.percent = whole(&job["progress"]);
            self.print.remaining_min =
                job["time_remaining"].as_f64().map(|seconds| (seconds / 60.0).ceil() as i64);
        } else {
            self.job = Value::Null;
        }
        self.status = Some(body.clone());
        let was_going = std::mem::replace(&mut self.going, job.is_object());
        if self.going {
            self.held = None;
            return;
        }
        // An ERROR ends a print at once, and with it the job.
        let ended = was_going && matches!(self.word(), "FINISHED" | "STOPPED" | "ERROR");
        if ended {
            self.endings += 1;
            self.held = Some((self.endings, self.ending()));
        }
        if matches!(self.word(), "IDLE" | "READY" | "BUSY") {
            self.print = Print::default();
        }
    }

    fn word(&self) -> &str {
        self.status.as_ref().and_then(|status| status["printer"]["state"].as_str()).unwrap_or_default()
    }

    /// The picture of a print that ended, by the status just heard.
    fn ending(&self) -> Picture {
        let mut picture = self.of_print(State::Error);
        if self.word() == "FINISHED" {
            picture.state = State::Finished;
            (picture.percent, picture.remaining_min) = (Some(100), Some(0));
        }
        picture
    }

    fn of_print(&self, state: State) -> Picture {
        let Print { file, percent, remaining_min } = self.print.clone();
        Picture { state, job_name: file.clone(), file, percent, remaining_min, ..self.bare(state) }
    }

    /// A state without a print, with the report.
    fn bare(&self, state: State) -> Picture {
        let report = json!({
            "version": self.version,
            "status": self.status,
            "job": self.job,
            "nozzle_diameter": self.nozzle_diameter,
        });
        let Value::Object(report) = report else { unreachable!("it is an object") };
        Picture { state, whole: true, printer_report: Some(Arc::new(report)), ..Picture::default() }
    }

    /// PrusaLink answers, and has no printer.
    pub fn is_without_printer(&self) -> bool {
        let said = self.status.as_ref().map(|status| &status["printer"]["status_printer"]);
        let unplugged = said.is_some_and(|said| {
            said["ok"] == false
                && said["message"].as_str().is_some_and(|text| WITHOUT_PRINTER.contains(&text))
        });
        self.held.is_none() && (self.not_ready || self.word() == "ERROR" && unplugged)
    }

    /// The printer now, but for its age and its identity. None until PrusaLink answered.
    pub fn picture(&self) -> Option<Picture> {
        if let Some((ending, picture)) = &self.held {
            return Some(Picture { ending: Some(*ending), ..picture.clone() });
        }
        self.status.as_ref()?;
        if self.is_without_printer() {
            return Some(self.bare(State::Unreachable));
        }
        Some(match self.word() {
            "BUSY" if self.going => self.of_print(State::Running),
            "IDLE" | "READY" | "BUSY" => self.bare(State::Idle),
            "PRINTING" => self.of_print(State::Running),
            "PAUSED" => self.of_print(State::Paused),
            "ATTENTION" if self.going => self.of_print(State::Paused),
            "ATTENTION" => self.bare(State::Idle),
            "FINISHED" | "STOPPED" => self.ending(),
            "ERROR" => self.bare(State::Error),
            other => {
                let shown: String = other.chars().take(40).collect();
                let unrecognised = Some(format!("PrusaLink's state {}", quoted(&shown)));
                Picture { unrecognised, ..self.bare(State::Unrecognised) }
            }
        })
    }

    /// PenguinSlicer heard of that ending.
    pub fn told(&mut self, ending: u64) {
        self.held.take_if(|(own, _)| *own == ending);
    }

    /// The report as heard, for who reads it beside a picture.
    pub fn report(&self) -> Arc<Report> {
        self.picture().and_then(|picture| picture.printer_report).unwrap_or_default()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fixture() -> Value {
        const PATH: &str = concat!(env!("CARGO_MANIFEST_DIR"), "/../tests/fixtures/prusalink-answers.json");
        serde_json::from_str(&std::fs::read_to_string(PATH).unwrap()).unwrap()
    }

    fn state<'a>(answers: &'a Value, name: &str) -> &'a Value {
        answers["states"].as_array().unwrap().iter().find(|state| state["name"] == name).unwrap()
    }

    /// PrusaLink's two answers of a state, in the order the connection gives them.
    fn hear(reading: &mut Reading, state: &Value) {
        if state["job"].is_object() {
            reading.hear(&message("GET", JOB, 200, &state["job"]));
        }
        assert_eq!(reading.hear(&message("GET", STATUS, 200, &state["status"])), Heard::Status);
    }

    fn after(answers: &Value, names: &[&str]) -> Reading {
        let mut reading = Reading::default();
        reading.hear(&message("GET", INFO, 200, &answers["info"]));
        names.iter().for_each(|name| hear(&mut reading, state(answers, name)));
        reading
    }

    /// The table of states, row by row.
    #[test]
    fn every_state_is_read_as_the_fixture_has_it() {
        let answers = fixture();
        for of in answers["states"].as_array().unwrap() {
            let name = of["name"].as_str().unwrap();
            let before = of["before"].as_str();
            let reading = after(&answers, &before.into_iter().chain([name]).collect::<Vec<_>>());
            let picture = reading.picture().unwrap();
            let case = reading.is_without_printer().then_some("prusalink_without_printer");
            let entry = json!({
                "state": picture.state.word(), "file": picture.file, "percent": picture.percent,
                "remaining_min": picture.remaining_min, "outage_case": case,
            });
            assert_eq!(entry, of["entry"], "{name}");
            assert_eq!(picture.job_name, picture.file);
            assert_eq!(picture.unrecognised.is_some(), name == "unknown_state");
            let report = picture.printer_report.unwrap();
            assert_eq!(report["status"], of["status"], "{name}");
            assert_eq!((&report["job"], &report["nozzle_diameter"]), (&of["job"], &json!(0.4)), "{name}");
            assert!(picture.whole && (picture.layer, picture.layers, picture.stage_code) == (0, 0, None));
        }
    }

    /// An ending seen, held until it was told: PrusaLink shows it for 11 seconds, and PenguinSlicer may
    /// be away for longer.
    #[test]
    fn an_ending_stays_until_it_is_told() {
        let answers = fixture();
        for (ending, state) in
            [("finished", State::Finished), ("stopped", State::Error), ("unplugged_in_a_print", State::Error)]
        {
            let mut reading = after(&answers, &["printing", ending, "idle"]);
            // A connection lost and made again takes nothing of it.
            reading.begin();
            let picture = reading.picture().unwrap();
            assert_eq!(picture.state, state, "{ending}");
            assert!(is_ours(&picture.file));
            hear(&mut reading, self::state(&answers, "idle"));
            let told = reading.picture().unwrap().ending.unwrap();
            reading.told(told + 1);
            assert_eq!(reading.picture().unwrap().state, state, "that was another's");
            reading.told(told);
            let picture = reading.picture().unwrap();
            assert_eq!((picture.state, picture.file.as_str(), picture.ending), (State::Idle, "", None));
        }
        // The next print goes before an ending nobody was told of.
        let reading = after(&answers, &["printing", "finished", "heating"]);
        assert_eq!(reading.picture().unwrap().state, State::Running);
    }

    #[test]
    fn an_unplugged_printer_is_an_outage_once_the_prints_end_was_told() {
        let answers = fixture();
        let mut reading = after(&answers, &["printing", "unplugged_in_a_print"]);
        assert!(!reading.is_without_printer());
        reading.told(reading.picture().unwrap().ending.unwrap());
        assert!(reading.is_without_printer());
        assert_eq!(reading.picture().unwrap().state, State::Unreachable);
    }

    #[test]
    fn an_ending_missed_leaves_a_free_printer_without_the_print() {
        let reading = after(&fixture(), &["printing", "idle"]);
        let picture = reading.picture().unwrap();
        assert_eq!((picture.state, picture.file.as_str(), picture.ending), (State::Idle, "", None));
    }

    /// The PrusaLink in a printer's own firmware: a short name beside the long one, a print that recovers from
    /// a crash, and an ending that stays.
    #[test]
    fn a_print_of_the_built_in_prusalink_goes_on_while_it_is_busy() {
        let answers = fixture();
        let mut reading = Reading::default();
        reading.hear(&message("GET", VERSION, 200, &answers["built_in_version"]));
        let mut printing = state(&answers, "printing").clone();
        let long = printing["job"]["file"]["display_name"].as_str().unwrap().to_owned();
        printing["job"]["file"]["name"] = "L_BRAC~1.GCO".into();
        hear(&mut reading, &printing);
        let before = reading.picture().unwrap();
        assert_eq!((before.state, &before.file), (State::Running, &long));
        hear(&mut reading, state(&answers, "busy"));
        let picture = reading.picture().unwrap();
        assert_eq!((picture.state, &picture.file, picture.percent), (State::Running, &long, before.percent));
        assert_eq!(picture.printer_report.unwrap()["version"]["printer"], "1.4.1");
        hear(&mut reading, state(&answers, "finished"));
        reading.told(reading.picture().unwrap().ending.unwrap());
        hear(&mut reading, state(&answers, "finished"));
        let picture = reading.picture().unwrap();
        assert_eq!((picture.state, &picture.file, picture.ending), (State::Finished, &long, None));
        hear(&mut reading, state(&answers, "busy"));
        assert_eq!(reading.picture().unwrap().state, State::Idle);
    }

    #[test]
    fn an_answer_to_a_start_or_a_file_says_nothing_of_the_state() {
        let mut reading = after(&fixture(), &["idle"]);
        for told in [
            message("POST", "/api/v1/files/usb/a.gcode", 503, &Value::Null),
            of_upload("/api/v1/files/usb/a.gcode", Ok((503, &Value::Null)), 9, 4, Duration::ZERO),
        ] {
            assert_eq!(reading.hear(&told), Heard::Else);
        }
        assert_eq!(reading.picture().unwrap().state, State::Idle);
    }

    #[test]
    fn a_prusalink_that_has_not_made_its_printer_is_without_one() {
        let answers = fixture();
        let mut reading = after(&answers, &["idle"]);
        assert_eq!(reading.hear(&message("GET", STATUS, 503, &json!({"title": "x"}))), Heard::Status);
        assert!(reading.is_without_printer() && reading.picture().is_none());
        hear(&mut reading, state(&answers, "idle"));
        assert!(!reading.is_without_printer());
    }

    #[test]
    fn what_names_the_owners_things_is_taken_out() {
        let answers = fixture();
        for (path, given) in [(INFO, &answers["info"]), ("/api/version", &answers["version"])] {
            let message = message("GET", path, 200, given);
            let body = message["prusalink"]["body"].as_object().unwrap();
            assert!(!body.contains_key("hostname") && !body.contains_key("serial"), "{path}");
            assert!(!body.contains_key("name") && !body.is_empty());
        }
        // A file's own name stays.
        let job = &state(&answers, "printing")["job"];
        assert_eq!(message("GET", JOB, 200, job)["prusalink"]["body"], *job);
    }
}
