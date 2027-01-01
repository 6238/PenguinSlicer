//! What the connector believes or knows of a printer: its messages, the limits of age and time,
//! and what its connections take. Each value is written here and nowhere else in this program, and
//! stands under a mark:
//!
//! - **SEEN**: an H2S was seen to send or take it
//!   ([what the H2S sends](../../../docs/orchestration/printer/h2s-messages.md));
//! - **BELIEVED**: from other programs' source or accounts, not yet seen;
//! - **CHOICE**: the connector's own.
//!
//! `../connector/tests/fixtures/printer-values.json` holds the same values, and one test in each
//! connector holds it to that file. So a finding at a printer changes the file, one line here, one
//! in the Python connector, and the simulated printer.

use serde_json::{Value, json};

use crate::limits;
use crate::ports::{Command, Source, StartAddress, WarningAnswer};
use crate::python_json;

// -- the connections --------------------------------------------------------------------------

/// SEEN Sat 2026-12-05: the status port (MQTT over TLS) and the file port (FTPS, secure from its
/// first byte).
pub const STATUS_PORT: u16 = 8883;
pub const FILE_PORT: u16 = 990;
/// SEEN on both ports and of the camera. The password is the access code.
pub const USER: &str = "bblp";
/// BELIEVED, from the MQTT standard and OpenBambuAPI: the codes with which a printer refuses the
/// access code, of MQTT 3.1.1 and of MQTT 5.
pub const ACCESS_REFUSED: [u8; 4] = [4, 5, 134, 135];
/// In use since the first prints, as the printer library of the Python connector has them: the
/// most a connection of the status port may take, and the silence after which either side pings.
pub const CONNECT_LIMIT_S: f64 = 5.0;
pub const KEEP_ALIVE_S: u16 = 60;
/// The same library's wait before the next try to connect: this, doubled each time, to the most.
/// A login that worked begins it again.
pub const FIRST_RECONNECT_S: u64 = 1;
pub const MOST_RECONNECT_S: u64 = 120;
/// CHOICE: an upload that moves no byte for this long is given up.
pub const FILE_PORT_SILENCE_S: f64 = 60.0;
/// BELIEVED: where a printer announces itself on the network.
pub const ANNOUNCED_PORT: u16 = 2021;
pub const ANNOUNCED_GROUP: &str = "239.255.255.250";

/// SEEN: the topic a printer's messages come on.
pub fn report_topic(serial: &str) -> String {
    format!("device/{serial}/report")
}

/// SEEN: the topic it takes messages on.
pub fn request_topic(serial: &str) -> String {
    format!("device/{serial}/request")
}

// -- reports ----------------------------------------------------------------------------------

/// CHOICE, in use: the least gap between two requests for a whole report, until PenguinSlicer
/// names the printer's family.
pub const WHOLE_REPORT_S: f64 = 300.0;
/// CHOICE, in use: the age of the report a start rests on, at most.
pub const FRESH_REPORT_S: f64 = 15.0;
/// CHOICE: the report a warning answer rests on is younger than this. The H2S reports about
/// every 1.1 s (SEEN); how often while it is paused is not known.
pub const WARNING_REPORT_S: f64 = 3.0;

/// Whether a start may rest on a report of that age.
pub fn fresh(age_s: f64) -> bool {
    age_s <= limits::seconds(FRESH_REPORT_S)
}

/// Whether a warning answer may.
pub fn fresh_for_a_warning(age_s: f64) -> bool {
    age_s < limits::seconds(WARNING_REPORT_S)
}

/// SEEN: the request for a whole report.
pub fn whole_report_question() -> Value {
    json!({"pushing": {"command": "pushall"}})
}

/// The same as the connection check and the check of an addition send it. BELIEVED.
pub fn whole_report_question_of_a_check() -> Value {
    json!({"pushing": {"sequence_id": "0", "command": "pushall"}})
}

/// BELIEVED, from OpenBambuAPI: the question for the printer's model.
pub fn model_question() -> Value {
    json!({"info": {"sequence_id": "0", "command": "get_version"}})
}

/// BELIEVED: where the answer names the model: in `info`, whose `command` is `COMMAND`, the entry of
/// the list `MODULES` whose `name` is `MODULE_NAME`, its `FIELD`.
pub mod model_answer {
    pub const COMMAND: &str = "get_version";
    pub const MODULES: &str = "module";
    pub const MODULE_NAME: &str = "ota";
    pub const FIELD: &str = "product_name";
}

// -- commands ---------------------------------------------------------------------------------

/// CHOICE: the most a command may take to leave the computer.
pub const PUBLISH_LIMIT_S: f64 = 5.0;
/// SEEN Sat 2026-12-05, in the echo of the start the H2S took.
pub const START_SEQUENCE: &str = "10000000";
/// CHOICE: the first sequence number of the other commands is drawn from this to twice this. The
/// counts of the printer's own screen are small (`"285"` SEEN).
pub const FIRST_SEQUENCE: u64 = 100_000_000;
/// CHOICE: the replies to a stop, and to a warning answer, that are kept, and the length of a text
/// in one.
pub const REPLIES_KEPT: usize = 5;
pub const REPLY_TEXT_LIMIT: usize = 80;

/// The build plate a start names when its job names none.
pub const TEXTURED_PEI: &str = "textured_plate";

/// The source a job's `print_from` names, or why a start cannot name it. The external spool and
/// unit 0 slot 0 SEEN, every other slot and unit BELIEVED.
pub fn source(print_from: &Value) -> Result<Source, String> {
    let unreadable = || {
        let shown: String = python_json::text(print_from).chars().take(120).collect();
        format!("not a filament source the start command can name: {shown}")
    };
    let fields = print_from.as_object().ok_or_else(unreadable)?;
    let number = |name: &str| fields.get(name).and_then(Value::as_i64);
    match (fields.get("kind").and_then(Value::as_str), fields.len(), number("unit"), number("slot")) {
        (Some("external"), 1, _, _) => Ok(Source::External),
        (Some("ams"), 3, Some(unit @ (0..=3 | 128..=135)), Some(slot))
            if slot == 0 || (unit < 4 && (0..4).contains(&slot)) =>
        {
            Ok(Source::Ams { unit: unit as u8, slot: slot as u8 })
        }
        (Some("ams"), 3, Some(unit), Some(slot)) => {
            Err(format!("no AMS unit {unit} slot {slot} the start command can name"))
        }
        _ => Err(unreadable()),
    }
}

/// The message of a command, for `request_topic`.
pub fn message(command: &Command) -> Value {
    match command {
        // SEEN Sat 2026-12-05, field for field. The address of `Sdcard` is BELIEVED (the P1 and
        // A1 families), and of the build plates' words only `textured_plate` is SEEN: the others are
        // BELIEVED, being those Orca writes in the sliced file.
        Command::Start { name, named, build_plate, address } => {
            let url = match address {
                StartAddress::Store => format!("ftp:///{name}"),
                StartAddress::Sdcard => format!("file:///sdcard/{name}"),
            };
            let (use_ams, place) = match named.unwrap_or(Source::External) {
                Source::External => (false, 0),
                Source::Ams { unit, slot } if unit < 4 => (true, unit * 4 + slot),
                Source::Ams { unit, .. } => (true, unit),
            };
            json!({"print": {
                "command": "project_file",
                "param": "Metadata/plate_1.gcode",
                "file": name,
                "bed_leveling": true,
                "bed_type": build_plate.as_deref().unwrap_or(TEXTURED_PEI),
                "flow_cali": true,
                "vibration_cali": true,
                "url": url,
                "layer_inspect": false,
                "sequence_id": START_SEQUENCE,
                "use_ams": use_ams,
                "ams_mapping": [place],
                "skip_objects": null,
            }})
        }
        // SEEN Sat 2026-12-05 to stop a print, in OrcaSlicer's form. BELIEVED while the printer
        // prepares or waits for a person.
        Command::Stop { sequence } => {
            json!({"print": {"command": "stop", "param": "", "sequence_id": sequence.to_string()}})
        }
        // The two commands SEEN from the printer's own screen (Fri 2026-12-18), BELIEVED from the
        // network, in the form Bambu Studio and OrcaSlicer send.
        Command::AnswerWarning { answer, print_error, job_id, sequence } => json!({"print": {
            "command": warning_command(*answer),
            "err": print_error.to_string(),
            "param": "reserve",
            "job_id": job_id,
            "sequence_id": sequence.to_string(),
        }}),
        // SEEN Wed 2026-12-23 to switch both lights of the H2S. BELIEVED of every other model.
        Command::Light { light, on, sequence } => json!({"system": {
            "sequence_id": sequence.to_string(),
            "command": "ledctrl",
            "led_node": light,
            "led_mode": if *on { LIGHT_ON } else { LIGHT_OFF },
            "led_on_time": 500,
            "led_off_time": 500,
            "loop_times": 0,
            "interval_time": 0,
        }}),
    }
}

/// The command that gives an answer to a warning, which the printer's reply names too.
pub fn warning_command(answer: WarningAnswer) -> &'static str {
    match answer {
        WarningAnswer::TryAgain => "resume",
        WarningAnswer::Ignore => "ignore",
    }
}

/// The MQTT quality of service of a command. A stop's is 1, as OrcaSlicer sends it. The others'
/// is 0. Whatever it is, a command goes once and is not sent again by a later connection.
pub fn quality_of_service(command: &Command) -> u8 {
    match command {
        Command::Stop { .. } => 1,
        Command::Start { .. } | Command::AnswerWarning { .. } | Command::Light { .. } => 0,
    }
}

// -- the light --------------------------------------------------------------------------------

/// Their names SEEN, in the report and in the command.
pub const LIGHTS: [&str; 2] = ["chamber_light", "chamber_light2"];
pub const LIGHT_ON: &str = "on";
pub const LIGHT_OFF: &str = "off";
/// How long the report may take to show the light on, how long the camera then needs, and how long the
/// report may take to show it off. SEEN Wed 2026-12-23 to be enough: the H2S showed a light on after 2.4 s
/// and off after 1.4 s.
pub const LIGHT_ON_S: f64 = 4.0;
pub const LIGHT_SETTLE_S: f64 = 1.0;
pub const LIGHT_OFF_S: f64 = 10.0;
/// CHOICE: while waiting, the command is said again this often.
pub const LIGHT_AGAIN_S: f64 = 3.0;
/// CHOICE: a light left on is given up after so long, or so many tries.
pub const LIGHT_OWED_S: f64 = 300.0;
pub const LIGHT_TRIES: u32 = 8;

// -- the camera -------------------------------------------------------------------------------

/// The one form of camera read. The port and the path come with the ask. SEEN Wed 2026-12-23:
/// RTSP over TLS with the video inside the same connection, the format, and the login, `USER` and the
/// access code by Digest. BELIEVED: a login by Basic. The first of these schemes that the camera offers is taken.
pub const CAMERA_FORM: &str = "rtsps";
pub const CAMERA_FORMAT: &str = "H264";
pub const CAMERA_LOGINS: [&str; 2] = ["Digest", "Basic"];
/// How long a whole picture may take from the connection's beginning (SEEN to take 1.1 to 1.4 s), and its
/// most bytes (BELIEVED to be enough).
pub const PICTURE_WAIT_S: f64 = 15.0;
pub const MAX_PICTURE_BYTES: usize = 2_000_000;

#[cfg(test)]
mod tests {
    use super::*;
    use crate::ports::source_json;

    const FILE: &str =
        concat!(env!("CARGO_MANIFEST_DIR"), "/../connector/tests/fixtures/printer-values.json");

    /// This connector's values in the form of the file.
    fn ours() -> Value {
        let sent =
            |command: Command| json!({"qos": quality_of_service(&command), "message": message(&command)});
        let asked = |message: Value| json!({"qos": 0, "message": message});
        let start = |address| {
            sent(Command::Start {
                name: "part-j0123abc.gcode.3mf".into(),
                named: None,
                build_plate: None,
                address,
            })
        };
        let warning = |answer| {
            let (print_error, job_id) = (83_902_496, "123456789".to_owned());
            sent(Command::AnswerWarning { answer, print_error, job_id, sequence: 100_000_001 })
        };
        let light = |light, on| sent(Command::Light { light, on, sequence: 100_000_001 });
        json!({
            "messages": {
                "start": start(StartAddress::Store),
                "stop": sent(Command::Stop { sequence: 100_000_001 }),
                "warning_try_again": warning(WarningAnswer::TryAgain),
                "warning_ignore": warning(WarningAnswer::Ignore),
                "light_on": light(LIGHTS[0], true),
                "light_off": light(LIGHTS[1], false),
                "whole_report_question": asked(whole_report_question()),
                "whole_report_question_of_a_check": asked(whole_report_question_of_a_check()),
                "model_question": asked(model_question()),
            },
            "commands": {
                "start_url_at_sdcard": start(StartAddress::Sdcard)["message"]["print"]["url"],
                "publish_limit_s": PUBLISH_LIMIT_S,
                "first_sequence": FIRST_SEQUENCE,
                "replies_kept": REPLIES_KEPT,
                "reply_text_limit": REPLY_TEXT_LIMIT,
            },
            "model_answer": {
                "command": model_answer::COMMAND,
                "modules": model_answer::MODULES,
                "module_name": model_answer::MODULE_NAME,
                "field": model_answer::FIELD,
            },
            "connections": {
                "status_port": STATUS_PORT,
                "file_port": FILE_PORT,
                "report_topic": report_topic("SERIAL"),
                "request_topic": request_topic("SERIAL"),
                "user": USER,
                "access_refused": ACCESS_REFUSED,
                "connect_limit_s": CONNECT_LIMIT_S,
                "keep_alive_s": KEEP_ALIVE_S,
                "first_reconnect_s": FIRST_RECONNECT_S,
                "most_reconnect_s": MOST_RECONNECT_S,
                "file_port_silence_s": FILE_PORT_SILENCE_S,
                "announced_port": ANNOUNCED_PORT,
                "announced_group": ANNOUNCED_GROUP,
            },
            "reports": {
                "whole_report_s": WHOLE_REPORT_S,
                "fresh_report_s": FRESH_REPORT_S,
                "warning_report_s": WARNING_REPORT_S,
            },
            "light": {
                "lights": LIGHTS,
                "on_s": LIGHT_ON_S,
                "settle_s": LIGHT_SETTLE_S,
                "off_s": LIGHT_OFF_S,
                "again_s": LIGHT_AGAIN_S,
                "owed_s": LIGHT_OWED_S,
                "tries": LIGHT_TRIES,
            },
            "camera": {
                "form": CAMERA_FORM,
                "format": CAMERA_FORMAT,
                "logins": CAMERA_LOGINS,
                "picture_wait_s": PICTURE_WAIT_S,
                "max_picture_bytes": MAX_PICTURE_BYTES,
            },
        })
    }

    #[test]
    fn the_values_are_those_of_the_file() {
        let file: Value = serde_json::from_str(&std::fs::read_to_string(FILE).unwrap()).unwrap();
        let ours = ours();
        let parts = |value: &Value| value.as_object().unwrap().keys().cloned().collect::<Vec<_>>();
        assert_eq!(parts(&ours), parts(&file));
        for part in parts(&file) {
            assert_eq!(parts(&ours[&part]), parts(&file[&part]), "{part}");
            for name in parts(&file[&part]) {
                // As texts, so that the order of a message's fields counts too.
                let [ours, file] = [&ours, &file].map(|all| python_json::text(&all[&part][&name]));
                assert_eq!(ours, file, "{part}.{name}: left is src/printer_values.rs, right {FILE}");
            }
        }
    }

    /// The contract's list, which the Python connector and the relay read too.
    #[test]
    fn a_start_names_each_place_of_the_contract() {
        const PLACES: &str = concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../../contracts/examples/connector-relay/filament-source-places.json"
        );
        let all: Value = serde_json::from_str(&std::fs::read_to_string(PLACES).unwrap()).unwrap();
        for place in all["places"].as_array().unwrap() {
            let named = source(&place["print_from"]).unwrap();
            assert_eq!(source_json(named), place["print_from"]);
            let (name, address) = ("a.3mf".to_owned(), StartAddress::Store);
            let start =
                &message(&Command::Start { name, named: Some(named), build_plate: None, address })["print"];
            for field in ["use_ams", "ams_mapping"] {
                assert_eq!(start[field], place[field], "{place}");
            }
        }
    }

    #[test]
    fn a_job_that_names_another_place_is_refused() {
        let ams = |unit: i64, slot: i64| source(&json!({"kind": "ams", "unit": unit, "slot": slot}));
        for (unit, slot) in [(4, 0), (0, 4), (0, -1), (-1, 0), (127, 0), (128, 1), (136, 0)] {
            assert_eq!(
                ams(unit, slot),
                Err(format!("no AMS unit {unit} slot {slot} the start command can name"))
            );
        }
        for other in [
            json!(null),
            json!({}),
            json!({"kind": "external", "unit": 0}),
            json!({"kind": "ams", "unit": 0}),
            json!({"kind": "ams", "unit": 0, "slot": 0, "x": 0}),
            json!({"kind": "ams", "unit": true, "slot": 0}),
            json!({"kind": "ams", "unit": 1.0, "slot": 0}),
        ] {
            assert!(source(&other).unwrap_err().starts_with("not a filament source"), "{other}");
        }
    }

    #[test]
    fn the_ages_at_their_limits() {
        assert_eq!([15.0, 15.1].map(fresh), [true, false]);
        assert_eq!([2.9, 3.0].map(fresh_for_a_warning), [true, false]);
    }
}
