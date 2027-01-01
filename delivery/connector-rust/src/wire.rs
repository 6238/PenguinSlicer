//! The Rust end of the wire between the harness and a connector's process
//! (docs/plans/2026-12-23-rust-connector-plan.md, "The wire"). Only the test build has it.
//!
//! The connector is made here as `run` makes it, but for what the wire leaves out: the pictures always, and
//! the reports, the held sync and the looking at the network where `open` does not turn them on. Each
//! interface of `ports.rs` asks the harness, and so does the network of `observe.rs`.
//! Everything runs on one thread: a question carries out whatever the harness commands before it answers,
//! so a job's wait has the passes of the main loop inside it, and nothing here holds a lock while it asks.
//!
//! A mistake on the wire ends the process at once, from wherever it is found, and so does a fault in a
//! pass of the main loop, so that no test passes over one.

use std::collections::{BTreeMap, VecDeque};
use std::io::{self, BufRead, ErrorKind, Write};
use std::net::IpAddr;
use std::panic::resume_unwind;
use std::path::{Path, PathBuf};
use std::process::exit;
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use base64::Engine;
use base64::engine::general_purpose::STANDARD;
use serde_json::{Map, Value, json};

use crate::commands::RUN_TWICE;
use crate::connections::certificate::{self, Certificate};
use crate::connections::{Failure, LOGIN_LIMIT_S};
use crate::observe::Network;
use crate::pairing;
use crate::paths::{self, Home};
use crate::planted::Planted;
use crate::ports::*;
use crate::printer_messages::PrinterMessages;
use crate::printer_values;
use crate::relay_client::RelayClient;
use crate::run_lock::RunLock;
use crate::run_loop::{Around, RunLoop};
use crate::secrets::Secrets;
use crate::settings;
use crate::settings_writer::SettingsWriter;
use crate::starting::{self, Looks, tell_started, tell_stopped};
use crate::system::SystemChance;
use crate::system_check::System;
use crate::telemetry::{Sender, Telemetry};
use crate::telling::Teller;
use crate::timing::Timing;

const WIRE: u64 = 1;
/// A mistake on the wire, seen at once.
const WRONG: i32 = 70;
const FAILED: i32 = 1;
/// The settings of time `open` may replace.
const SECONDS: [&str; 5] = [
    "start_slow_seconds",
    "start_settle_seconds",
    "leftover_end_seconds",
    "printer_wait_seconds",
    "warning_report_wait_seconds",
];

fn held<T>(lock: &Mutex<T>) -> MutexGuard<'_, T> {
    lock.lock().unwrap_or_else(PoisonError::into_inner)
}

/// End the process, saying why.
fn wrong(why: impl std::fmt::Display) -> ! {
    eprintln!("the wire: {why}");
    exit(WRONG)
}

fn text<'a>(message: &'a Value, key: &str) -> &'a str {
    message[key].as_str().unwrap_or_else(|| wrong(format!("no {key} in {message}")))
}

/// Speak the wire until `close`, with the faults of these names planted.
pub fn speak(faults: impl IntoIterator<Item = String>) -> ! {
    let wire = Arc::new(Wire::default());
    let planted = Planted::these(faults).unwrap_or_else(|name| wrong(format!("no fault {name} to plant")));
    *held(&wire.planted) = planted;
    wire.tell(json!({"tell": "hello", "wire": WIRE, "connector": "rust"}));
    loop {
        let message = wire.next();
        if message.get("do").is_none() {
            wrong(format!("no question is open, and the harness said {message}"));
        }
        wire.carry_out(&message);
    }
}

// -- this end of the wire ---------------------------------------------------------------------------

/// The harness's clock. Between two lines time stands still, and nothing reads another.
#[derive(Clone, Copy)]
struct Time {
    now: f64,
    wall: f64,
}

impl Default for Time {
    /// Before the first line, whatever time that one gives.
    fn default() -> Self {
        Self { now: f64::NEG_INFINITY, wall: 0.0 }
    }
}

#[derive(Default)]
struct Wire {
    time: Mutex<Time>,
    /// Kept until the next question or `done`, which go in the same write.
    said: Mutex<String>,
    asks: Mutex<u64>,
    commands: Mutex<u64>,
    /// What takes the events of each connected printer, by its serial number.
    listeners: Mutex<BTreeMap<String, Hear>>,
    events: Mutex<Events>,
    planted: Mutex<Planted>,
    connector: Mutex<Option<Arc<Connector>>>,
}

#[derive(Default)]
struct Events {
    waiting: VecDeque<Value>,
    taking: bool,
}

impl Wire {
    fn tell(&self, message: Value) {
        let mut said = held(&self.said);
        said.push_str(&message.to_string());
        said.push('\n');
        if message.get("tell") != Some(&json!("hello")) && message.get("tell").is_some() {
            return;
        }
        Self::write(&mut said);
    }

    /// What was told and waits for the next line that is answered.
    fn write_told(&self) {
        Self::write(&mut held(&self.said));
    }

    fn write(said: &mut String) {
        let mut out = io::stdout().lock();
        if out.write_all(said.as_bytes()).and_then(|()| out.flush()).is_err() {
            wrong("the harness went away");
        }
        said.clear();
    }

    /// Ask, and carry out whatever the harness commands before it answers.
    fn ask(self: &Arc<Self>, what: &str, fields: Value) -> Value {
        let number = {
            let mut asks = held(&self.asks);
            *asks += 1;
            *asks
        };
        let mut question = json!({"ask": what, "n": number});
        if let (Value::Object(question), Value::Object(fields)) = (&mut question, fields) {
            question.extend(fields);
        }
        self.tell(question);
        loop {
            let message = self.next();
            if message.get("do").is_some() {
                self.carry_out(&message);
            } else if message["answer"] == number {
                return message;
            } else {
                wrong(format!("question {number} is open, and the harness said {message}"));
            }
        }
    }

    fn next(&self) -> Value {
        let mut line = String::new();
        match io::stdin().lock().read_line(&mut line) {
            Ok(0) => wrong("the harness went away without close"),
            Ok(_) => {}
            Err(error) => wrong(error),
        }
        let message: Value = serde_json::from_str(&line).unwrap_or_else(|_| wrong("a line that is not JSON"));
        let part = |key: &str| {
            message[key].as_f64().unwrap_or_else(|| wrong(format!("a line with no {key}: {message}")))
        };
        let time = Time { now: part("now"), wall: part("wall") };
        let before = std::mem::replace(&mut *held(&self.time), time);
        if time.now < before.now {
            wrong("a clock that went back");
        }
        self.take(message["events"].as_array().cloned().unwrap_or_default());
        message
    }

    /// The events that came with a line, before anything is done about the line itself. One that comes
    /// while another is taken, which may ask a question, is taken after it.
    fn take(&self, events: Vec<Value>) {
        {
            let mut held = held(&self.events);
            held.waiting.extend(events);
            if std::mem::replace(&mut held.taking, true) {
                return;
            }
        }
        loop {
            let event = {
                let mut held = held(&self.events);
                let Some(event) = held.waiting.pop_front() else {
                    held.taking = false;
                    return;
                };
                event
            };
            let printer = event["printer"].as_str().unwrap_or_default();
            let Some(hear) = held(&self.listeners).get(printer).cloned() else {
                wrong(format!("an event of a printer that is not connected: {event}"));
            };
            hear(event_of(&event));
        }
    }

    fn carry_out(self: &Arc<Self>, message: &Value) {
        let number = message["n"].as_u64();
        {
            let mut last = held(&self.commands);
            *last += 1;
            if number != Some(*last) {
                wrong(format!("a command whose number does not follow the last one's: {message}"));
            }
        }
        let command = text(message, "do");
        let connector = held(&self.connector).clone();
        let mut done = json!({ "done": number });
        match (command, connector) {
            ("open", None) => {
                let connector = Arc::new(open(self, message));
                *held(&self.connector) = Some(connector.clone());
                connector.run_loop.connect();
            }
            ("open", Some(_)) => wrong("a second open"),
            ("tick", Some(connector)) => connector.run_loop.tick(),
            ("addition", Some(connector)) => done["ran"] = connector.additions.run_next().into(),
            ("held", Some(connector)) => done["ran"] = connector.held_syncs.run_next().into(),
            ("close", Some(connector)) => {
                connector.close(held(&self.time).now);
                self.tell(done);
                // The system lets the lock go with the process.
                exit(0);
            }
            ("tick" | "addition" | "held" | "close", None) => wrong(format!("{command} before open")),
            _ => wrong(format!("no command {command}")),
        }
        self.tell(done);
    }
}

/// What a connected printer did, as its connection says it.
fn event_of(event: &Value) -> PrinterEvent {
    let words = |key: &str| event[key].as_str().map(str::to_owned);
    if let Some(message) = event.get("message") {
        return PrinterEvent::Message(message.to_string().into_bytes());
    }
    if let Some(raw) = event.get("raw") {
        let bytes = raw.as_str().and_then(|raw| STANDARD.decode(raw).ok());
        return PrinterEvent::Message(bytes.unwrap_or_else(|| wrong("a message that is not base64")));
    }
    if event["connecting"] == true {
        return PrinterEvent::Attempting;
    }
    if let Some(failed) = event.get("failed") {
        let (reason, detail) = match failed.as_str() {
            Some("refused") => (ConnectReason::Refused, "[Errno 111] Connection refused"),
            Some("timeout") => (ConnectReason::Timeout, "timed out"),
            Some("no_route") => (ConnectReason::NoRoute, "[Errno 113] No route to host"),
            Some("access_code") => (ConnectReason::AccessCode, "Not authorized"),
            _ => wrong(format!("an unknown reason of a failed try: {event}")),
        };
        let detail = words("detail").unwrap_or_else(|| detail.to_owned());
        return PrinterEvent::Failed { reason, detail, next_try_s: event["next_try_s"].as_u64() };
    }
    match event["connected"].as_bool() {
        Some(true) => PrinterEvent::Connected { tls_version: words("tls_version") },
        Some(false) => {
            let why = words("why").map(|why| format!(": {why}")).unwrap_or_default();
            PrinterEvent::Lost { detail: format!("the connection to the printer closed{why}") }
        }
        None => wrong(format!("an unknown event: {event}")),
    }
}

// -- the connector ------------------------------------------------------------------------------------

struct Connector {
    run_loop: Arc<RunLoop>,
    additions: Arc<InTurn>,
    held_syncs: Arc<InTurn>,
    tell: Arc<dyn Tell>,
    reports: Option<Arc<Telemetry>>,
    home: PathBuf,
    _lock: RunLock,
}

impl Connector {
    /// As Ctrl-C ends it.
    fn close(&self, now: f64) {
        self.run_loop.stop();
        self.run_loop.shutdown();
        if let Some(reports) = &self.reports {
            tell_stopped(&*self.tell, "stopping", reports, &self.home, "signal", now);
        }
    }
}

/// The connector of the settings folder that `open` names, as `run` starts it.
fn open(wire: &Arc<Wire>, message: &Value) -> Connector {
    if message["wire"] != WIRE {
        wrong(format!("this is wire {WIRE}, and the harness speaks another"));
    }
    let mut timing = Timing::default();
    for (name, seconds) in message["seconds"].as_object().into_iter().flatten() {
        match seconds.as_f64() {
            Some(seconds) if SECONDS.contains(&&**name) && timing.set(name, seconds) => {}
            _ => wrong(format!("no setting of time {name} of {seconds}")),
        }
    }
    let known = |word: &Value| Point::ALL.into_iter().find(|point| *word == point.word());
    let points = message["points"].as_array().into_iter().flatten();
    let points =
        points.map(|word| known(word).unwrap_or_else(|| wrong(format!("no kill point {word}")))).collect();
    let at_once = match message["additions"].as_str() {
        None | Some("at_once") => true,
        Some("held") => false,
        Some(other) => wrong(format!("no additions {other}")),
    };
    let codes = [&message["code"]].into_iter().chain(message["new_codes"].as_array().into_iter().flatten());
    let numbers: Vec<_> =
        message["rand"].as_array().into_iter().flatten().filter_map(Value::as_f64).collect();
    let chance = Arc::new(Given {
        numbers: if numbers.is_empty() { vec![0.5] } else { numbers },
        drawn: Mutex::default(),
        codes: Mutex::new(codes.filter_map(|code| code.as_str().map(str::to_owned)).collect()),
    });

    let home = PathBuf::from(text(message, "home"));
    let failed = |why: String| -> ! {
        wire.write_told();
        eprintln!("{why}");
        exit(FAILED)
    };
    let lock = RunLock::take(&home).unwrap_or_else(|_| {
        wire.tell(json!({"tell": "line", "text": RUN_TWICE, "screen": true}));
        failed(RUN_TWICE.into())
    });
    let mut settings =
        settings::read(&home).unwrap_or_else(|error| failed(format!("the settings cannot be read: {error}")));
    if !settings::is_address(&settings.backend_url) {
        failed(format!("not an address the connector talks to: {}", settings.backend_url));
    }
    let clock: Arc<dyn Clock> = Arc::new(OnWire(wire.clone()));
    let relay = Arc::new(RelayClient::new(
        Arc::new(OnWire(wire.clone())),
        &settings.token,
        timing.request_seconds,
        timing.held_sync_seconds,
    ));
    let secrets = relay.secrets().clone();
    let tells = |reports, settings: &settings::Settings| -> Arc<dyn Tell> {
        let screen = wire.clone();
        let shown = move |line: &str| screen.tell(json!({"tell": "line", "text": line, "screen": true}));
        let teller = Teller::new(Box::new(shown), None, reports, clock.clone(), secrets.clone(), settings);
        Arc::new(Lines { teller, wire: wire.clone(), secrets: secrets.clone() })
    };
    // The reports name the connector, so its id is settled before there are any.
    let first = tells(None, &settings);
    pairing::settle_connector_id(&home, &mut settings, &*chance, &*first);
    let about = message.get("reports").filter(|about| !about.is_null());
    let messages = about.map(|_| Arc::new(PrinterMessages::new(secrets.clone(), clock.clone())));
    let reports = about.map(|about| {
        let sender = Sender {
            connector: &settings.connector_id,
            boot: text(about, "boot").to_owned(),
            platform: about["platform"].as_object().cloned().unwrap_or_default(),
            homes: vec![home.clone()],
            folders: vec![Home(home.clone()).downloads()],
        };
        let chance = Arc::new(FromRand(chance.clone()));
        Arc::new(Telemetry::new(relay.clone(), messages.clone(), clock.clone(), chance, sender))
    });
    let tell = tells(reports.clone(), &settings);
    if let Err(error) = paths::own_folder(&Home(home.clone()).downloads()) {
        failed(format!("no folder for the downloads: {error}"));
    }

    let stop = Stop::default();
    let additions = Arc::new(InTurn { at_once, waiting: Mutex::default() });
    let held_syncs = Arc::new(InTurn { at_once: false, waiting: Mutex::default() });
    let writer = Arc::new(SettingsWriter::new(&home, settings.clone()));
    let runners: Arc<dyn Runners> = Arc::new(Turns(additions.clone()));
    let looks = message.get("network").filter(|about| !about.is_null()).map(|about| Looks {
        network: Arc::new(OnNetwork { wire: wire.clone(), system: system(text(about, "os")) }),
        runner: runners.each_its_own("looking"),
        listen: None,
    });
    let ports = wire.clone();
    let start_printer = starting::start_printer(starting::Around {
        port: Box::new(move |printer| {
            Arc::new(Printer { wire: ports.clone(), serial: printer.printer_serial.clone() })
        }),
        clock: clock.clone(),
        stop: stop.clone(),
        chance: chance.clone(),
        timing: timing.clone(),
        home: home.clone(),
        writer: writer.clone(),
        messages: messages.clone(),
        looks,
    });
    let looked = wire.clone();
    let run_loop = RunLoop::new(Around {
        writer,
        relay,
        clock,
        stop,
        tell: tell.clone(),
        timing,
        runners,
        check: Arc::new(OnWire(wire.clone())),
        points: Arc::new(AtPoints { wire: wire.clone(), points }),
        instance: chance.hex16(),
        chance,
        pair: "penguinslicer-connector pair".into(),
        start_printer,
        looked: Arc::new(move |picture| {
            looked.tell(json!({
                "tell": "read", "printer": picture.printer.serial, "state": picture.state.word(),
                "whole": picture.whole, "report_age_s": picture.report_age_s,
                "job_name": picture.job_name, "file": picture.file,
            }));
        }),
        planted: held(&wire.planted).clone(),
        held_sync: (message["held_sync"] == true).then(|| held_syncs.clone() as Arc<dyn Runner>),
        run_facts: about.map(|about| {
            let os = about["platform"]["os"].as_str().map(str::to_owned);
            (text(about, "boot").to_owned(), os)
        }),
        telemetry: reports.clone(),
        messages,
        pictures: None,
        update: None,
        after_update: false,
        home: home.clone(),
    });
    if reports.is_some() {
        tell_started(&*tell, "the printer connector started", &settings, &home, Fields::new());
    }
    Connector { run_loop, additions, held_syncs, tell, reports, home, _lock: lock }
}

// -- each interface, as questions ---------------------------------------------------------------------

/// The clock, PenguinSlicer and the check of a printer being added.
struct OnWire(Arc<Wire>);

impl Clock for OnWire {
    fn now(&self) -> f64 {
        held(&self.0.time).now
    }

    fn wall(&self) -> f64 {
        held(&self.0.time).wall
    }

    fn sleep(&self, seconds: f64) {
        self.0.ask("sleep", json!({ "seconds": seconds }));
    }

    fn pause(&self, seconds: f64) {
        self.sleep(seconds);
    }
}

fn no_answer(word: &Value) -> NoAnswer {
    let known = word.as_str().and_then(NoAnswer::from_word);
    known.unwrap_or_else(|| wrong(format!("no way to fail called {word}")))
}

impl Http for OnWire {
    fn send(&self, request: &Request) -> Result<Answer, NoAnswer> {
        let headers: Map<_, _> =
            request.headers.iter().map(|(name, value)| (name.clone(), value.clone().into())).collect();
        let answer = self.0.ask(
            "http",
            json!({"method": request.method, "path": request.path, "headers": headers, "body": request.body,
                   "timeout": request.timeout_s}),
        );
        if let Some(failed) = answer.get("failed") {
            return Err(no_answer(failed));
        }
        let status = answer["status"].as_u64().and_then(|status| u16::try_from(status).ok());
        let headers = answer["headers"].as_object().into_iter().flatten();
        let chunk = |chunk: &Value| {
            let bytes = chunk.as_str().and_then(|chunk| STANDARD.decode(chunk).ok());
            Ok(bytes.unwrap_or_else(|| wrong("a piece of an answer that is not base64")))
        };
        let mut body: Vec<_> = answer["chunks"].as_array().into_iter().flatten().map(chunk).collect();
        body.extend(answer.get("broken").map(|broken| Err(no_answer(broken))));
        Ok(Answer {
            status: status.unwrap_or_else(|| wrong(format!("an answer with no status: {answer}"))),
            headers: headers
                .map(|(name, value)| (name.clone(), value.as_str().unwrap_or_default().to_owned()))
                .collect(),
            body: Box::new(body.into_iter()),
        })
    }
}

impl CheckPrinter for OnWire {
    fn check(&self, place: &Place) -> Checked {
        let asked = json!({"address": place.host, "ports": place.ports.to_json(), "serial": place.serial});
        let answer = self.0.ask("check_addition", asked);
        let result = Checked::from_word(text(&answer, "result"));
        result.unwrap_or_else(|| wrong(format!("no result of a check in {answer}")))
    }

    /// The harness has no Prusa: its relay's tests are of the Python connector's printers.
    fn check_prusa(&self, _: &Place, _: bool) -> PrusaCheck {
        wrong("the check of a Prusa is not on the wire")
    }
}

/// The system whose tools the connector asks for.
fn system(name: &str) -> System {
    match name {
        "Windows" => System::Windows,
        "Darwin" | "macOS" => System::Mac,
        "Linux" => System::Linux,
        _ => System::Other,
    }
}

/// The network of the connector's computer. A search's looks come one after another.
struct OnNetwork {
    wire: Arc<Wire>,
    system: System,
}

/// What a look at a device found, but for an open port.
fn not_open(outcome: &Value) -> Failure {
    Failure::Io(match outcome.as_str() {
        Some("refused") => ErrorKind::ConnectionRefused.into(),
        Some("silent") => ErrorKind::TimedOut.into(),
        Some("no_route") => ErrorKind::HostUnreachable.into(),
        _ => wrong(format!("no outcome {outcome} of a look at a device")),
    })
}

impl Network for OnNetwork {
    fn system(&self) -> System {
        self.system
    }

    fn open(&self, host: &str, port: u16, limit_s: f64) -> Result<(), Failure> {
        let answer = self.wire.ask("open_port", json!({"host": host, "port": port, "timeout": limit_s}));
        if answer["outcome"] == "open" { Ok(()) } else { Err(not_open(&answer["outcome"])) }
    }

    fn run(&self, argv: &[String], limit_s: f64) -> Option<String> {
        let answer = self.wire.ask("run_tool", json!({"argv": argv, "timeout": limit_s}));
        answer["output"].as_str().map(str::to_owned)
    }

    fn own_address(&self, host: &str) -> Option<IpAddr> {
        let answer = self.wire.ask("own_address", json!({ "host": host }));
        let address = answer["address"].as_str()?;
        Some(address.parse().unwrap_or_else(|_| wrong(format!("no address: {address}"))))
    }

    fn system_opens(&self, host: &str, port: u16) -> bool {
        self.wire.ask("system_opens", json!({"host": host, "port": port}))["opens"] == true
    }

    fn certificate(&self, host: &str, port: u16, limit_s: f64) -> Option<Certificate> {
        let asked = json!({"host": host, "port": port, "timeout": limit_s});
        let answer = self.wire.ask("read_certificate", asked);
        let Some(shown) = answer.get("certificate") else {
            not_open(&answer["outcome"]);
            return None;
        };
        let der = shown.as_str().and_then(|shown| STANDARD.decode(shown).ok());
        let der = der.unwrap_or_else(|| wrong("a certificate that is not base64"));
        certificate::read(&der).map(|(read, _)| read)
    }

    fn certificates(&self, hosts: &[String], port: u16, limit_s: f64) -> Vec<Option<Certificate>> {
        hosts.iter().map(|host| self.certificate(host, port, limit_s)).collect()
    }

    /// The access code stays here.
    fn log_in(&self, place: &Place) -> Result<(), Failure> {
        let asked = json!({"host": place.host, "port": place.ports.status(), "serial": place.serial,
                           "timeout": LOGIN_LIMIT_S});
        match text(&self.wire.ask("login", asked), "login") {
            "accepted" => Ok(()),
            "refused" => Err(Failure::AccessCode("Not authorized".into())),
            "silent" => Err(Failure::Io(ErrorKind::TimedOut.into())),
            other => wrong(format!("no end {other} of a login")),
        }
    }
}

/// A printer, by its serial number.
struct Printer {
    wire: Arc<Wire>,
    serial: String,
}

impl Printer {
    fn ask(&self, what: &str, fields: Value) -> Value {
        let mut asked = json!({ "printer": self.serial });
        if let (Value::Object(asked), Value::Object(fields)) = (&mut asked, fields) {
            asked.extend(fields);
        }
        self.wire.ask(what, asked)
    }

    fn accepted(answer: &Value) -> Sent {
        match (answer.get("failed"), &answer["accepted"]) {
            (Some(why), _) => Sent::MayHaveLeft(why.as_str().unwrap_or("it failed").to_owned()),
            (None, Value::Bool(true)) => Sent::Left,
            (None, Value::Bool(false)) => Sent::No,
            _ => wrong(format!("neither accepted nor failed: {answer}")),
        }
    }
}

impl PrinterPort for Printer {
    fn connect(&self, _: &Place, hear: Hear) {
        held(&self.wire.listeners).insert(self.serial.clone(), hear);
        self.ask("connect", json!({}));
    }

    fn disconnect(&self) {
        if held(&self.wire.listeners).remove(&self.serial).is_some() {
            self.wire.tell(json!({"tell": "disconnect", "printer": self.serial}));
        }
    }

    fn ask_report(&self) {
        self.ask("ask_report", json!({}));
    }

    /// Its answer is among the messages the harness gives after each connection.
    fn ask_model(&self) {}

    fn upload(&self, upload: &Upload, watching: &Watching) -> Uploaded {
        let size = std::fs::metadata(upload.file).map_or(0, |file| file.len());
        let answer = self.ask("upload", json!({"name": upload.name, "file": upload.file, "size": size}));
        if let Some(fault) = answer.get("fault") {
            // The job catches it, as it does any panic.
            resume_unwind(Box::new(Fault {
                kind: text(fault, "kind").to_owned(),
                message: text(fault, "message").to_owned(),
                place: None,
            }));
        }
        let outcome = match answer.get("failed") {
            Some(why) => Err(UploadError::Failed {
                sentence: why.as_str().unwrap_or("it failed").to_owned(),
                detail: String::new(),
            }),
            None => {
                (watching.progress)(size, size);
                Ok(format!("the printer has all {size} bytes"))
            }
        };
        Uploaded { outcome, tls_version: None, listing: None }
    }

    fn delete(&self, _: &str, name: &str) -> (Removal, String) {
        let answer = self.ask("delete", json!({ "name": name }));
        let outcome = match text(&answer, "outcome") {
            "removed" => Removal::Removed,
            "not_on_printer" => Removal::NotOnPrinter,
            "failed" => Removal::Unconfirmed,
            other => wrong(format!("no outcome {other} of a removal")),
        };
        (outcome, text(&answer, "said").to_owned())
    }

    fn send(&self, command: &Command) -> Sent {
        // The texts the message to the printer carries.
        let message = &printer_values::message(command)["print"];
        let answer = match command {
            Command::Start { name, named, .. } => {
                self.ask("start", json!({"name": name, "source": named.map(source_json)}))
            }
            Command::Stop { .. } => self.ask("stop", json!({"sequence_id": message["sequence_id"]})),
            Command::AnswerWarning { print_error, .. } => self.ask(
                "answer_warning",
                json!({"command": message["command"], "print_error": print_error,
                       "job_id": message["job_id"], "sequence_id": message["sequence_id"]}),
            ),
            Command::Light { .. } => wrong("a light, which the wire has no question for"),
        };
        Self::accepted(&answer)
    }
}

/// The kill points that `open` asks for.
struct AtPoints {
    wire: Arc<Wire>,
    points: Vec<Point>,
}

impl Points for AtPoints {
    fn reached(&self, point: Point, file: &Path) -> io::Result<()> {
        if self.points.contains(&point)
            && self.wire.ask("point", json!({"point": point.word(), "file": file})).get("fail").is_some()
        {
            return Err(io::Error::other(format!("the harness let the note fail at {}", point.word())));
        }
        Ok(())
    }
}

/// Work done at once, on this thread, or at the command `addition`. A fault in it ends the process.
struct InTurn {
    at_once: bool,
    waiting: Mutex<VecDeque<Work>>,
}

impl InTurn {
    fn run_next(&self) -> bool {
        let work = held(&self.waiting).pop_front();
        work.map(|work| work()).is_some()
    }
}

impl Runner for InTurn {
    fn run(&self, work: Work) {
        if self.at_once {
            work();
        } else {
            held(&self.waiting).push_back(work);
        }
    }

    fn finish(&self) {}
}

struct Turns(Arc<InTurn>);

impl Runners for Turns {
    fn worker(&self, _: &str) -> Arc<dyn Runner> {
        Arc::new(InTurn { at_once: true, waiting: Mutex::default() })
    }

    /// The checks of added printers may be held; any other work is done at once.
    fn each_its_own(&self, name: &str) -> Arc<dyn Runner> {
        if name == "addition" { self.0.clone() } else { self.worker(name) }
    }
}

/// The numbers and codes of `open`. An id the connector makes up is its own.
struct Given {
    numbers: Vec<f64>,
    drawn: Mutex<usize>,
    codes: Mutex<VecDeque<String>>,
}

impl Chance for Given {
    fn number(&self) -> f64 {
        let mut drawn = held(&self.drawn);
        let number = self.numbers[*drawn % self.numbers.len()];
        *drawn += 1;
        number
    }

    fn below(&self, end: u64) -> u64 {
        SystemChance.below(end)
    }

    fn code(&self) -> String {
        held(&self.codes).pop_front().unwrap_or_else(|| wrong("no pairing code is left"))
    }
}

/// The reports' waits, which draw from `rand` too: `below` is a number of `rand` so far on the way to `end`.
struct FromRand(Arc<Given>);

impl Chance for FromRand {
    fn number(&self) -> f64 {
        self.0.number()
    }

    fn below(&self, end: u64) -> u64 {
        ((self.number() * end as f64) as u64).min(end.saturating_sub(1))
    }

    fn code(&self) -> String {
        self.0.code()
    }
}

/// The screen's lines and those of the log file, each told once, and the reports.
struct Lines {
    teller: Arc<Teller>,
    wire: Arc<Wire>,
    secrets: Arc<Secrets>,
}

impl Lines {
    /// Of the log file only.
    fn line(&self, text: &str) {
        self.wire.tell(json!({"tell": "line", "text": self.secrets.line(text), "screen": false}));
    }
}

impl Tell for Lines {
    fn say(&self, text: &str) {
        self.teller.say(text);
    }

    fn note(&self, kind: &str, text: &str, fields: Fields) {
        self.line(text);
        self.teller.note(kind, text, fields);
    }

    fn error(&self, doing: &str, fault: &Fault, delivery: Option<&str>, said: Option<&str>) {
        self.line(&format!("{}: {}: {}", said.unwrap_or(doing), fault.kind, fault.message));
        self.teller.error(doing, fault, delivery, said);
    }

    fn lasting(&self, key: &str, began: &str, ended: Ended) -> Arc<dyn Lasting> {
        self.teller.lasting(key, began, ended)
    }

    fn add_secret(&self, secret: &str) {
        self.teller.add_secret(secret);
    }
}
