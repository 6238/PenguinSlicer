//! `PrinterLink` for tests/test_pictures_alike.py: it takes a step a line, `[<what>, <with>]`, and
//! says after each, in a line, all that the link then gives. Never released.

use std::sync::Arc;

use penguinslicer_connector::fakes::{Asked, FakeChance, FakeClock, FakePort, FakeTell, Told};
use penguinslicer_connector::ports::{Place, Ports, PrinterEvent, Stop, WarningAnswer};
use penguinslicer_connector::printer_link::{Around, PrinterLink, Unheard};
use penguinslicer_connector::python_json;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};

fn main() {
    let clock = FakeClock::new();
    let (port, tell) = (FakePort::new(), FakeTell::new(&clock));
    let around = Around {
        port: port.clone(),
        clock: clock.clone(),
        stop: Stop::default(),
        chance: FakeChance::new(&[0.5]),
        tell: tell.clone(),
        hears: Arc::new(Unheard),
        whole_report_s: 300.0,
        printer_wait_s: 600.0,
    };
    let place = Place {
        host: "192.0.2.5".into(),
        ports: Ports::default(),
        serial: "MADEUPSERIAL001".into(),
        access_code: "12345678".into(),
        username: None,
    };
    let link = PrinterLink::new(around, place, None, None);
    for line in std::io::stdin().lines() {
        let step: Value = serde_json::from_str(&line.unwrap()).unwrap();
        let text = step[1].as_str().unwrap_or_default();
        match step[0].as_str().unwrap() {
            "connect" => link.connect(),
            "disconnect" => link.disconnect(),
            "connected" => port.says(PrinterEvent::Connected { tls_version: None }),
            "lost" => port.says(PrinterEvent::Lost { detail: String::new() }),
            "says" => port.says(PrinterEvent::Message(text.into())),
            "waits" => clock.advance(step[1].as_f64().unwrap()),
            "family" => link.take_family(step.get(1).filter(|family| !family.is_null())),
            "start" => drop(link.start(text, None, None)),
            "stop" => drop(link.stop()),
            "answer" => drop(link.answer_warning(WarningAnswer::Ignore, 1, "0")),
            other => panic!("no such step: {other}"),
        }
        let picture = link.picture().to_json();
        let notes = tell.told().into_iter().map(|told| match told {
            Told::Note { kind, text, fields } => json!([kind, text, fields]),
            _ => panic!("the link says nothing on the screen"),
        });
        let digest = |value: &Value| {
            let sum = Sha256::digest(python_json::text(value));
            sum.iter().map(|byte| format!("{byte:02x}")).collect::<String>()
        };
        let current: Vec<_> =
            link.current_report().iter().map(|(key, value)| (key.clone(), digest(value))).collect();
        let all = json!({
            "picture": picture,
            "current": current,
            "start_answer": link.start_answer("j8f3a2c1"),
            "stop_answers": link.stop_answers(),
            "warning_replies": link.warning_replies(),
            "replies_heard": link.replies_heard(),
            "asks": port.asked().iter().filter(|asked| **asked == Asked::Report).count(),
            "notes": notes.collect::<Value>(),
        });
        println!("{}", python_json::text(&all));
    }
}
