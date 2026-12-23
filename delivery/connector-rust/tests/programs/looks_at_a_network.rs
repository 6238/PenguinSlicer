//! The connector's look at the network for tests/test_network_alike.py and tests/test_network.py: a step a
//! line, `[<what>, <with>…]`, and after each what it told, wrote, reached and would say in a sync. With
//! `loopback` it meets the simulated printers there in place of a network of the test's. Never released.

use std::collections::BTreeMap;
use std::io::{Error, ErrorKind};
use std::net::{IpAddr, Ipv4Addr};
use std::sync::mpsc::{Receiver, Sender, channel};
use std::sync::{Arc, Mutex};
use std::time::Duration;

use penguinslicer_connector::connections::announcements::Announced;
use penguinslicer_connector::connections::certificate::Certificate;
use penguinslicer_connector::connections::port::Connections;
use penguinslicer_connector::connections::{Failure, Waits};
use penguinslicer_connector::fakes::{
    Asked, FakeChance, FakeClock, FakePort, FakeRunner, FakeTell, Folder, Told,
};
use penguinslicer_connector::last_connection;
use penguinslicer_connector::looking::{Around, Hearing, Looking, Searcher};
use penguinslicer_connector::observe::Network;
use penguinslicer_connector::observe::fakes::{FakeNetwork, Login, Look, There, another, paired};
use penguinslicer_connector::observe::this_computer::ThisComputer;
use penguinslicer_connector::ports::{
    ConnectReason, Place, PortName, PrinterEvent, PrinterPort, SecureForm, Stop,
};
use penguinslicer_connector::printer_link::{self, Hears, PrinterLink};
use penguinslicer_connector::python_json;
use penguinslicer_connector::settings::{Printer, Settings};
use penguinslicer_connector::settings_writer::SettingsWriter;
use penguinslicer_connector::system_check::{System, in_the_way};
use penguinslicer_connector::timing::Timing;
use penguinslicer_connector::watches::PrinterWatch;
use serde_json::{Value, json};

/// The longest a step waits for a simulated printer: only a hang meets it.
const HANG_GUARD: Duration = Duration::from_secs(60);

/// This computer's loopback as a network of six addresses, reached as any other.
struct Loopback;

impl Network for Loopback {
    fn system(&self) -> System {
        System::Linux
    }
    fn open(&self, host: &str, port: u16, limit_s: f64) -> Result<(), Failure> {
        ThisComputer.open(host, port, limit_s)
    }
    fn run(&self, argv: &[String], _: f64) -> Option<String> {
        argv.contains(&"-o".into()).then(|| "1: lo    inet 127.0.0.1/29 scope host lo\n".into())
    }
    fn own_address(&self, _: &str) -> Option<IpAddr> {
        Some(Ipv4Addr::LOCALHOST.into())
    }
    fn system_opens(&self, _: &str, _: u16) -> bool {
        false
    }
    fn certificate(&self, host: &str, port: u16, limit_s: f64) -> Option<Certificate> {
        ThisComputer.certificate(host, port, limit_s)
    }
    fn certificates(&self, hosts: &[String], port: u16, limit_s: f64) -> Vec<Option<Certificate>> {
        ThisComputer.certificates(hosts, port, limit_s)
    }
    fn log_in(&self, place: &Place) -> Result<(), Failure> {
        ThisComputer.log_in(place)
    }
    fn may_be_searched(&self, own: Ipv4Addr) -> bool {
        own.is_loopback()
    }
}

/// Tells the looking first, and then the step that waits for it.
struct Heard {
    hearing: Arc<Hearing>,
    heard: Mutex<Sender<&'static str>>,
}

impl Heard {
    fn say(&self, name: &'static str) {
        let _ = self.heard.lock().unwrap().send(name);
    }
}

impl Hears for Heard {
    fn event(&self, event: &PrinterEvent, age_s: Option<u64>) {
        self.hearing.event(event, age_s);
        self.say(match event {
            PrinterEvent::Failed { .. } => "failed",
            PrinterEvent::Connected { .. } => "connected",
            PrinterEvent::Lost { .. } => "lost",
            _ => "another",
        });
    }
    fn status(&self) {
        self.hearing.status();
        self.say("status");
    }
}

struct One {
    looking: Arc<Looking>,
    link: Arc<PrinterLink>,
    port: Arc<FakePort>,
    heard: Receiver<&'static str>,
    /// How many of the fake port's requests were said.
    said: usize,
}

struct Program {
    clock: Arc<FakeClock>,
    network: Arc<FakeNetwork>,
    tell: Arc<FakeTell>,
    told: usize,
    settings: Arc<SettingsWriter>,
    saved: Arc<Mutex<Vec<Value>>>,
    folder: Folder,
    printers: Vec<One>,
}

fn text(given: &Value) -> String {
    given.as_str().unwrap_or_default().to_owned()
}

fn printers_of(settings: &Settings) -> Value {
    let one =
        |own: &Printer| json!([own.printer_ip, own.access_code, own.printer_found_by, own.printer_found_at]);
    settings.printers.iter().map(one).collect()
}

impl Program {
    fn new(given: &Value) -> Self {
        let clock = FakeClock::new();
        let on_loopback = given["loopback"] == true;
        let port = |given: &Value| given.as_u64().unwrap_or_default() as u16;
        let printers = given["printers"].as_array().unwrap().iter().map(|own| Printer {
            printer: text(&own["printer"]),
            printer_ip: text(&own["address"]),
            printer_serial: text(&own["serial"]),
            access_code: text(&own["access_code"]),
            printer_mqtt_port: port(&own["mqtt"]),
            printer_ftps_port: port(&own["ftps"]),
            ..Printer::default()
        });
        let settings = Settings {
            connector_id: "d3f8a61c09b27e450".into(),
            printers: printers.collect(),
            ..Settings::default()
        };
        let saved: Arc<Mutex<Vec<Value>>> = Arc::default();
        let kept = saved.clone();
        let settings = Arc::new(SettingsWriter::saving_by(settings, move |settings| {
            kept.lock().unwrap().push(printers_of(settings));
            Ok(())
        }));
        let (network, tell, folder) = (FakeNetwork::new(&clock), FakeTell::new(&clock), Folder::new());
        let (searcher, timing) = (Arc::new(Searcher::default()), Timing::default());
        let printers = settings.printers().into_iter().map(|(key, own)| {
            let last = last_connection::load(&last_connection::path_in(folder.path(), &own.printer));
            let hearing = Hearing::new(tell.clone(), clock.clone(), &timing, &own.printer_serial, last);
            let (say, heard) = channel();
            // What the link and the watch tell has tests of its own.
            let (port, not_said) = (FakePort::new(), FakeTell::new(&clock));
            let waits = Waits { reconnect_second_s: 0.01, ..Waits::default() };
            let real = || Arc::new(Connections::new(waits, Arc::new(|_: &str, said: &str| panic!("{said}"))));
            let of_link: Arc<dyn PrinterPort> = if on_loopback { real() } else { port.clone() };
            let around = printer_link::Around {
                port: of_link,
                clock: clock.clone(),
                stop: Stop::default(),
                chance: FakeChance::new(&[0.0]),
                tell: not_said.clone(),
                hears: Arc::new(Heard { hearing: hearing.clone(), heard: Mutex::new(say) }),
                whole_report_s: 0.0,
                printer_wait_s: 600.0,
            };
            let link = PrinterLink::new(around, own.place(), None, None);
            link.connect();
            let watch = PrinterWatch::new(not_said, clock.clone(), &own.printer_ip, "typed", "");
            let looking = Looking::new(Around {
                hearing,
                link: link.clone(),
                watch: Arc::new(watch),
                network: if on_loopback { Arc::new(Loopback) } else { network.clone() },
                tell: tell.clone(),
                clock: clock.clone(),
                runner: FakeRunner::at_once(),
                settings: settings.clone(),
                key,
                timing: timing.clone(),
                home: folder.path().to_owned(),
                listen: None,
                searcher: searcher.clone(),
            });
            One { looking, link, port, heard, said: 1 }
        });
        let printers = printers.collect();
        Self { clock, network, tell, told: 0, settings, saved, folder, printers }
    }

    fn does(&mut self, step: &Value) -> Value {
        let which = step[1].as_u64().unwrap_or_default() as usize;
        match step[0].as_str() {
            Some("network") => self.set_network(&step[1]),
            Some("event") => {
                let one = &self.printers[which];
                match event(step) {
                    Some(event) => one.port.says(event),
                    None => one.port.reports(&json!({"print": {"command": "push_status"}})),
                }
            }
            Some("until") => {
                let heard = || self.printers[which].heard.recv_timeout(HANG_GUARD);
                while heard().unwrap_or_else(|_| panic!("not heard: {step}")) != step[2] {}
            }
            Some("announced") => self.printers[which].looking.announced(Announced {
                serial: text(&step[2]),
                model: text(&step[3]),
                name: text(&step[4]),
                host: text(&step[5]),
            }),
            Some("waits") => self.clock.advance(step[1].as_f64().unwrap()),
            Some("ticks") => self.printers[which].looking.tick(),
            Some("change") => self.printers[which].looking.given(&step[2]),
            Some("synced") => {
                let looking = &self.printers[which].looking;
                if let Some(report) = looking.keys(true).change {
                    looking.synced(&report);
                }
            }
            Some("stops") => self.printers[which].looking.stop(),
            Some("in_the_way") => {
                let kind = match step[2].as_str() {
                    Some("no_route") => ErrorKind::HostUnreachable,
                    Some("refused") => ErrorKind::ConnectionRefused,
                    _ => ErrorKind::TimedOut,
                };
                let status = step[3].as_i64().map(|status| status as i32);
                let failure = Failure::Io(Error::from(kind));
                return in_the_way(system(&step[1]), &failure, "192.168.1.40", 8883, |_, _| status).into();
            }
            _ => panic!("no such step: {step}"),
        }
        Value::Null
    }

    fn set_network(&self, given: &Value) {
        {
            let mut around = self.network.around();
            around.system = system(&given["system"]);
            around.own = given["own"].as_str().map(|own| own.parse().unwrap());
            around.system_opens = given["opens"] == true;
            around.login = match given["login"].as_str() {
                Some("accepted") => Login::Accepted,
                Some("refused") => Login::Refused,
                _ => Login::Silent,
            };
            let there = |there: &Value| match there.as_str() {
                Some("4f2a") => There::Shows(paired()),
                Some("9c31") => There::Shows(another()),
                Some("refuses") => There::Refuses,
                _ => There::NoRoute,
            };
            let devices = given["devices"].as_object().unwrap();
            around.devices = devices.iter().map(|(at, own)| (at.clone(), there(own))).collect();
        }
        let tools = given["tools"].clone();
        self.network.prints(move |argv| {
            let words: Vec<&str> = argv.iter().map(String::as_str).collect();
            let tool = match words[..] {
                ["ping", ..] => "ping",
                ["netsh" | "arp", ..] | ["ip", "neigh", ..] => "neighbours",
                ["ipconfig" | "ifconfig", ..] | ["ip", "-o", ..] => "network",
                _ => "route",
            };
            tools[tool].as_str().map(str::to_owned)
        });
    }

    /// Everything since the step before, and what stands.
    fn all(&mut self, answer: &Value) -> Value {
        let told = self.tell.told().split_off(self.told);
        self.told += told.len();
        let told = told.into_iter().map(|told| match told {
            Told::Screen(line) => json!(["screen", line]),
            Told::Note { kind, text, fields } => json!(["note", kind, text, fields]),
            Told::Error { doing, fault, .. } => json!(["error", doing, fault.message]),
            Told::Secret(code) => json!(["secret", code]),
        });
        let looks = self.network.looks().into_iter().map(|look| match look {
            Look::Port(host, port) => json!(["port", host, port]),
            Look::Certificate(host, port) => json!(["certificate", host, port]),
            Look::Tool(argv) => json!(["tool", argv]),
            Look::Login(host, code) => json!(["login", host, code]),
        });
        let mut files = BTreeMap::new();
        for file in std::fs::read_dir(self.folder.path()).unwrap().map(Result::unwrap) {
            let data: Value = serde_json::from_slice(&std::fs::read(file.path()).unwrap()).unwrap();
            files.insert(file.file_name().into_string().unwrap(), data);
        }
        let printers = self.settings.printers();
        let said = self.printers.iter_mut().zip(&printers).map(|(one, (_, printer))| {
            let places = one.port.asked().split_off(one.said.min(one.port.asked().len()));
            one.said += places.len();
            let places = places.into_iter().filter_map(|asked| match asked {
                Asked::Connect(place) => Some(json!([place.host, place.access_code])),
                _ => None,
            });
            let (keys, own) = (one.looking.keys(true), one.link.identity());
            json!({
                "moves": places.collect::<Vec<_>>(), "found_by": keys.found_by, "found_age_s": keys.found_age_s,
                "outage": keys.outage, "followed": keys.followed,
                "change": keys.change.map(|change| change.entry(Some(&printer.printer))),
                "name": own.name, "model": own.model, "address": one.link.place().host,
            })
        });
        json!({
            "answer": answer, "told": told.collect::<Vec<_>>(), "looks": looks.collect::<Vec<_>>(),
            "saved": std::mem::take(&mut *self.saved.lock().unwrap()), "files": files,
            "printers": said.collect::<Vec<_>>(),
        })
    }
}

fn system(word: &Value) -> System {
    match word.as_str() {
        Some("Windows") => System::Windows,
        Some("macOS") => System::Mac,
        Some("Linux") => System::Linux,
        _ => System::Other,
    }
}

/// None for a message.
fn event(step: &Value) -> Option<PrinterEvent> {
    let port = if step[3] == "file" { PortName::File } else { PortName::Status };
    Some(match step[2].as_str()? {
        "attempting" => PrinterEvent::Attempting,
        "failed" => {
            use ConnectReason as Reason;
            let all = [
                Reason::Refused,
                Reason::Timeout,
                Reason::NoRoute,
                Reason::Name,
                Reason::Tls,
                Reason::AccessCode,
                Reason::Other,
            ];
            let reason = *all.iter().find(|reason| reason.word() == step[3]).expect("a reason");
            PrinterEvent::Failed { reason, detail: String::new(), next_try_s: None }
        }
        "connected" => PrinterEvent::Connected { tls_version: None },
        "lost" => PrinterEvent::Lost { detail: String::new() },
        "other_serial" => PrinterEvent::OtherSerial { port, serial_end: text(&step[4]) },
        "certificate" => PrinterEvent::Certificate {
            port,
            common_name: text(&step[4]),
            issuer: text(&step[5]),
            key_digest: "f318".into(),
        },
        "secured" => PrinterEvent::SecureForm {
            port,
            form: SecureForm {
                tls_version: step[4].as_str().map(str::to_owned),
                cipher: step[5].as_str().map(str::to_owned),
                certificate_version: 3,
                key_type: "RSA 2048".into(),
            },
        },
        "message" => return None,
        other => panic!("no such event: {other}"),
    })
}

fn main() {
    let mut lines = std::io::stdin().lines().map(|line| -> Value { line.unwrap().parse().expect("JSON") });
    let mut program = Program::new(&lines.next().expect("the printers"));
    for step in lines {
        let answer = program.does(&step);
        println!("{}", python_json::text(&program.all(&answer)));
    }
}
