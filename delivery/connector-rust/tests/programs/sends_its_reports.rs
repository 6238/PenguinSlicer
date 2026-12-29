//! The connector's teller, reports, watches and the printer's messages for tests/test_reports_alike.py:
//! it takes a step a line, `[<what>, <with>…]`, and says after each what it then sent to PenguinSlicer,
//! whole, and what it wrote. Never released.

use std::fs::File;
use std::io::{Read, Seek, SeekFrom};
use std::sync::{Arc, Mutex};

use penguinslicer_connector::fakes::{FakeChance, FakeClock, FakeHttp, Folder, json_answer};
use penguinslicer_connector::log_file::LogFile;
use penguinslicer_connector::ports::{Clock, ConnectReason, Fault, NoAnswer, PrinterEvent, Tell};
use penguinslicer_connector::printer_link::Hears;
use penguinslicer_connector::printer_messages::PrinterMessages;
use penguinslicer_connector::python_json;
use penguinslicer_connector::relay_client::RelayClient;
use penguinslicer_connector::settings::{Printer, Settings};
use penguinslicer_connector::telemetry::{Sender, Telemetry, fields};
use penguinslicer_connector::telling::{PrinterTell, Teller};
use penguinslicer_connector::watches::{LoopWatch, PrinterWatch, RelayWatch};
use serde_json::{Value, json};

fn main() {
    let (clock, folder) = (FakeClock::new(), Folder::new());
    let http = FakeHttp::new(|_| Err(NoAnswer::ReadTimeout));
    let settings = Settings {
        token: "signed-0123456789".into(),
        printers: vec![Printer { access_code: "40917253".into(), ..Printer::default() }],
        ..Settings::default()
    };
    let relay = Arc::new(RelayClient::new(http.clone(), &settings.token, 20.0, 75.0));
    let messages = Arc::new(PrinterMessages::new(relay.secrets().clone(), clock.clone()));
    let sender = Sender {
        connector: "d0123456789abcdef",
        boot: "b71c0e2a".into(),
        platform: fields(json!({"os": "Linux", "os_version": "6.1", "machine": "arm64", "runtime": "one"})),
        homes: vec!["/home/alex".into(), r"C:\Users\Alex".into()],
        folders: vec!["/home/alex/downloads".into()],
    };
    // Its one number is the shortest wait.
    let chance = FakeChance::new(&[0.0]);
    let telemetry =
        Arc::new(Telemetry::new(relay.clone(), Some(messages.clone()), clock.clone(), chance, sender));
    let screen = Arc::new(Mutex::new(Vec::new()));
    let shown = screen.clone();
    let log = folder.path().join("logs");
    let teller = Teller::new(
        Box::new(move |line| shown.lock().unwrap().push(line.to_owned())),
        Some(LogFile::new(log.clone())),
        Some(telemetry.clone()),
        clock.clone(),
        relay.secrets().clone(),
        &settings,
    );
    let relay_watch = RelayWatch::new(teller.clone(), clock.clone());
    let printer_tell = PrinterTell::new(teller.clone(), "p0123456789abcdef");
    let printer = PrinterWatch::new(printer_tell, clock.clone(), "192.0.2.5", "typed", "The H2S");
    let loop_watch = LoopWatch::new(teller.clone(), clock.clone());
    let mut read = 0;
    for line in std::io::stdin().lines() {
        let step: Value = serde_json::from_str(&line.unwrap()).unwrap();
        let text = |at: usize| step[at].as_str().unwrap_or_default();
        let number = |at: usize| step[at].as_f64().unwrap_or_default();
        let before = http.asked().len();
        match text(0) {
            "say" => teller.say(text(1)),
            "note" => teller.note(text(1), text(2), fields(step[3].clone())),
            "error" => {
                let fault =
                    Fault { kind: "OSError".into(), message: text(2).into(), place: Some("a:1".into()) };
                teller.error(text(1), &fault, Some("j8f3a2c1"), None);
            }
            "waits" => clock.advance(number(1)),
            "sleeps" => {
                let look = loop_watch.before();
                clock.advance(number(1));
                clock.set_wall(clock.wall() + number(2));
                loop_watch.after(&look, 1.0, "waiting");
            }
            "answers" => {
                let (status, body, headers) = (step[1].as_u64(), step[2].clone(), fields(step[3].clone()));
                http.answers(move |_| {
                    let Some(status) = status else { return Err(NoAnswer::ReadTimeout) };
                    let mut answer = json_answer(status as u16, &body);
                    let named =
                        |(name, value): (&String, &Value)| (name.clone(), value.as_str().unwrap().into());
                    answer.headers.extend(headers.iter().map(named));
                    Ok(answer)
                });
            }
            "sends" => drop(telemetry.send_due(Some(&relay_watch))),
            "hears" => messages.arrived(text(1).as_bytes(), clock.wall(), text(2)),
            "told" => {
                if let Some(wrong) = messages.told(step[1] == true, step.get(2)) {
                    teller.note("filter", &wrong, fields(json!({"wrong": wrong})));
                }
            }
            "printer" => printer.event(&event(text(1)), Some(2)),
            other => panic!("no such step: {other}"),
        }
        let asked = http.asked().split_off(before);
        let mut written = String::new();
        if let Ok(mut file) = File::open(log.join("connector.log")) {
            file.seek(SeekFrom::Start(read)).unwrap();
            read += file.read_to_string(&mut written).unwrap() as u64;
        }
        let new: Vec<_> = written.lines().collect();
        let sent: Vec<_> = asked.iter().map(|request| request.body_text()).collect();
        let shown = std::mem::take(&mut *screen.lock().unwrap());
        println!("{}", python_json::text(&json!({"sent": sent, "log": new, "screen": shown})));
    }
}

fn event(name: &str) -> PrinterEvent {
    match name {
        "attempting" => PrinterEvent::Attempting,
        "failed" => PrinterEvent::Failed {
            reason: ConnectReason::Refused,
            detail: "refused with 40917253".into(),
            next_try_s: Some(2),
        },
        "connected" => PrinterEvent::Connected { tls_version: Some("TLSv1.2".into()) },
        "lost" => PrinterEvent::Lost { detail: "the connection to the printer closed".into() },
        other => panic!("no such event: {other}"),
    }
}
