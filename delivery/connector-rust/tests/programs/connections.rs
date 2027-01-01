//! The printer's connections, driven from outside (tests/test_connections.py): one command a line
//! in, each done on a thread of its own, and one line out for each answer and each event. Never
//! released.

use std::collections::BTreeMap;
use std::io::{BufRead, Write};
use std::path::Path;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex};
use std::time::Instant;

use base64::prelude::{BASE64_STANDARD, Engine};
use penguinslicer_connector::camera_reader::{self, Camera, Cancel};
use penguinslicer_connector::connection_check::{self, PrinterCheck};
use penguinslicer_connector::connections::port::Connections;
use penguinslicer_connector::connections::prusalink::PrusaLinkPort;
use penguinslicer_connector::connections::{Waits, secure};
use penguinslicer_connector::limits;
use penguinslicer_connector::ports::{
    CheckPrinter, Clock, Command, Place, Ports, PrinterEvent, PrinterPort, Sent, StartAddress, Stop, Upload,
    UploadError, WarningAnswer, Watching,
};
use penguinslicer_connector::printer_values::LIGHTS;
use penguinslicer_connector::system::SystemClock;
use serde_json::{Value, json};

fn say(line: &Value) {
    // Whole lines, whichever thread says them.
    let mut out = std::io::stdout().lock();
    let _ = writeln!(out, "{line}").and_then(|()| out.flush());
}

fn text(given: &Value, name: &str) -> String {
    given[name].as_str().unwrap_or_default().to_owned()
}

fn port(given: &Value, name: &str) -> Option<u16> {
    given[name].as_u64().and_then(|port| u16::try_from(port).ok())
}

fn place(given: &Value) -> Place {
    Place {
        host: "127.0.0.1".into(),
        ports: Ports { mqtt: port(given, "mqtt"), ftps: port(given, "ftps") },
        serial: text(given, "serial"),
        access_code: text(given, "access_code"),
        username: given["username"].as_str().map(str::to_owned),
    }
}

fn waits(given: &Value) -> Waits {
    let mut waits = Waits::default();
    for (name, field) in [
        ("connect_s", &mut waits.connect_s),
        ("login_s", &mut waits.login_s),
        ("keep_alive_s", &mut waits.keep_alive_s),
        ("publish_s", &mut waits.publish_s),
        ("taken_s", &mut waits.taken_s),
        ("file_silence_s", &mut waits.file_silence_s),
        ("answer_s", &mut waits.answer_s),
        ("look_s", &mut waits.look_s),
        ("look_printing_s", &mut waits.look_printing_s),
        ("reconnect_second_s", &mut waits.reconnect_second_s),
    ] {
        *field = given[name].as_f64().unwrap_or(*field);
    }
    waits
}

fn event(event: PrinterEvent) -> Value {
    match event {
        PrinterEvent::Attempting => json!({"event": "attempting"}),
        PrinterEvent::Failed { reason, detail, next_try_s } => {
            json!({"event": "failed", "reason": reason.word(), "detail": detail, "next_try_s": next_try_s})
        }
        PrinterEvent::Connected { tls_version } => json!({"event": "connected", "tls_version": tls_version}),
        PrinterEvent::Lost { detail } => json!({"event": "lost", "detail": detail}),
        PrinterEvent::Message(message) => {
            let message: Value = serde_json::from_slice(&message).unwrap_or_default();
            json!({"event": "message", "message": message})
        }
        PrinterEvent::Certificate { port, common_name, issuer, key_digest } => json!({
            "event": "certificate", "port": port.word(), "common_name": common_name, "issuer": issuer,
            "key_digest": key_digest,
        }),
        PrinterEvent::OtherSerial { port, serial_end } => {
            json!({"event": "other_serial", "port": port.word(), "serial_end": serial_end})
        }
        PrinterEvent::SecureForm { port, form } => json!({
            "event": "secure_form", "port": port.word(), "tls_version": form.tls_version,
            "cipher": form.cipher, "certificate_version": form.certificate_version,
            "key_type": form.key_type,
        }),
    }
}

fn command(given: &Value) -> Command {
    let sequence = given["sequence"].as_u64().unwrap_or_default();
    match given["kind"].as_str() {
        Some("start") => Command::Start {
            name: text(given, "name"),
            named: None,
            build_plate: None,
            address: StartAddress::Store,
        },
        Some("stop") => Command::Stop { sequence },
        Some("answer") => Command::AnswerWarning {
            answer: WarningAnswer::Ignore,
            print_error: given["print_error"].as_i64().unwrap_or_default(),
            job_id: text(given, "job_id"),
            sequence,
        },
        Some("light") => Command::Light { light: LIGHTS[0], on: true, sequence },
        other => panic!("no such command: {other:?}"),
    }
}

/// It stands still until `passes`, which leaves a hundredth of a second of any limit.
struct HandClock(Mutex<Option<Instant>>);

impl HandClock {
    fn passes(&self) {
        *self.0.lock().unwrap() = Some(Instant::now());
    }
}

impl Clock for HandClock {
    fn now(&self) -> f64 {
        self.0.lock().unwrap().map_or(0.0, |passed| limits::NONE_S - 0.01 + passed.elapsed().as_secs_f64())
    }
    fn wall(&self) -> f64 {
        unreachable!("a picture is read by `now` alone")
    }
    fn sleep(&self, _: f64) {
        unreachable!("a picture is read without a sleep")
    }
    fn pause(&self, _: f64) {
        unreachable!("a picture is read without a pause")
    }
}

struct Program {
    port: Arc<dyn PrinterPort>,
    waits: Waits,
    /// The clock of the pictures that are `timed`: a new one for each.
    timed: Mutex<Arc<HandClock>>,
    reading: Mutex<BTreeMap<u64, Arc<Cancel>>>,
}

impl Program {
    fn connect(&self, given: &Value) -> Value {
        // A hearer that asks at `connected`, as the printer connector's does.
        let (asking, asks) = (Arc::downgrade(&self.port), given["asks"] == true);
        let hear = move |heard: PrinterEvent| {
            let connected = matches!(heard, PrinterEvent::Connected { .. });
            say(&event(heard));
            if let (true, true, Some(port)) = (asks, connected, asking.upgrade()) {
                port.ask_report();
                port.ask_model();
            }
        };
        self.port.connect(&place(given), Arc::new(hear));
        Value::Null
    }

    fn upload(&self, given: &Value) -> Value {
        let (file, sent) = (text(given, "file"), AtomicU64::new(0));
        let cancel_at = given["cancel_at"].as_u64().unwrap_or(u64::MAX);
        let watching = Watching {
            progress: &|bytes, _| sent.store(bytes, Ordering::SeqCst),
            cancelled: &|| sent.load(Ordering::SeqCst) >= cancel_at,
        };
        let (name, folder) = (text(given, "name"), text(given, "folder"));
        let upload = Upload { file: Path::new(&file), name: &name, folder: &folder };
        let uploaded = self.port.upload(&upload, &watching);
        let (note, failed, detail) = match uploaded.outcome {
            Ok(note) => (Some(note), None, None),
            Err(UploadError::Cancelled) => (None, Some("cancelled".to_owned()), None),
            Err(UploadError::Failed { sentence, detail }) => (None, Some(sentence), Some(detail)),
        };
        json!({
            "note": note, "failed": failed, "detail": detail, "tls_version": uploaded.tls_version,
            "listing": uploaded.listing, "spent": [uploaded.spent.send_ms, uploaded.spent.close_ms,
                uploaded.spent.answer_ms, uploaded.spent.listing_ms], "sent": sent.into_inner(),
        })
    }

    fn picture(&self, id: u64, given: &Value) -> Value {
        let (serial, access_code) = (text(given, "serial"), text(given, "access_code"));
        let camera = Camera {
            host: "127.0.0.1",
            port: port(given, "camera").unwrap_or_default(),
            path: "/streaming/live/1",
            serial: &serial,
            access_code: &access_code,
        };
        let cancel = Arc::new(Cancel::default());
        self.reading.lock().unwrap().insert(id, cancel.clone());
        let mut clock: Arc<dyn Clock> = Arc::new(SystemClock::new(Stop::default()));
        if given["timed"] == true {
            let by_hand = Arc::new(HandClock(Mutex::default()));
            *self.timed.lock().unwrap() = by_hand.clone();
            clock = by_hand;
        }
        match camera_reader::take(&camera, &*clock, 60.0, &cancel) {
            Ok((picture, _)) => json!({"picture": BASE64_STANDARD.encode(picture)}),
            Err(why) => json!({"failed": why.reason, "detail": why.detail}),
        }
    }

    fn check(&self, given: &Value) -> Value {
        let clock = SystemClock::new(Stop::default());
        let steps = connection_check::check(&place(given), &|_, _, _| None, &clock, false);
        let said =
            connection_check::the_failure(&steps).and_then(|step| connection_check::sentence(step, ""));
        let steps: Vec<_> = steps.iter().map(|step| json!([step.name.word(), step.words()])).collect();
        json!({"steps": steps, "said": said})
    }

    fn does(&self, id: u64, given: &Value) -> Value {
        match given["do"].as_str() {
            Some("connect") => self.connect(given),
            Some("disconnect") => {
                self.port.disconnect();
                Value::Null
            }
            Some("send") => match self.port.send(&command(given)) {
                Sent::No => json!(["no"]),
                Sent::Left => json!(["left"]),
                Sent::MayHaveLeft(why) => json!(["may_have_left", why]),
                Sent::Answered { ok, status, text } => json!(["answered", ok, status, text]),
            },
            Some("upload") => self.upload(given),
            Some("delete") => {
                let (removal, answer) = self.port.delete(&text(given, "folder"), &text(given, "name"));
                json!([format!("{removal:?}"), answer])
            }
            Some("picture") => self.picture(id, given),
            Some("cancel") => {
                self.reading.lock().unwrap().values().for_each(|reading| reading.ask());
                Value::Null
            }
            Some("time_passes") => {
                self.timed.lock().unwrap().passes();
                Value::Null
            }
            Some("check") => self.check(given),
            Some("check_addition") => {
                let limit_s = given["limit_s"].as_f64().unwrap_or(60.0);
                let check = PrinterCheck { waits: self.waits, certificate_s: 60.0, first_status_s: limit_s };
                let place = place(given);
                if place.is_prusa() {
                    let checked = check.check_prusa(&place, given["any_model"] == true);
                    let printer = &checked.version["printer"];
                    return json!([checked.found.word(), checked.serial, printer, checked.detail]);
                }
                json!(format!("{:?}", check.check(&place)))
            }
            Some("certificate") => {
                let port = port(given, "port").unwrap_or_default();
                match secure::read_certificate("127.0.0.1", port, 60.0) {
                    Ok(own) => json!({"common_name": own.common_name, "key_type": own.key_type}),
                    Err(failure) => json!({"failed": failure.reason().word(), "detail": failure.to_string()}),
                }
            }
            other => panic!("no such command: {other:?}"),
        }
    }
}

fn main() {
    let given: Value = std::env::args().nth(1).map_or(Value::Null, |given| given.parse().expect("JSON"));
    let waits = waits(&given);
    let on_fault = Arc::new(|_: &str, said: &str| say(&json!({"event": "fault", "said": said})));
    let port: Arc<dyn PrinterPort> = if given["prusa"] == true {
        Arc::new(PrusaLinkPort::new(waits, on_fault))
    } else {
        Arc::new(Connections::new(waits, on_fault))
    };
    let program = Arc::new(Program {
        port,
        waits,
        timed: Mutex::new(Arc::new(HandClock(Mutex::default()))),
        reading: Mutex::default(),
    });
    for line in std::io::stdin().lock().lines() {
        let given: Value = line.expect("a line").parse().expect("JSON");
        let program = program.clone();
        std::thread::spawn(move || {
            let id = given["id"].as_u64().unwrap_or_default();
            say(&json!({"id": id, "answer": program.does(id, &given)}));
        });
    }
}
