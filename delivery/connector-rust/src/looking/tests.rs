use std::sync::mpsc::channel;

use super::*;
use crate::connections::certificate;
use crate::fakes::{Asked as PortAsked, FakeChance, FakeClock, FakePort, FakeRunner, FakeTell, Folder, Told};
use crate::observe::fakes::{FakeNetwork, Login, Look, There, another, paired, recorded, tools};
use crate::ports::{ConnectReason, Stop};
use crate::printer_link;
use crate::settings::Settings;
use crate::system_check::System;

const PRINTER: &str = "192.168.1.40";
const FOUND: &str = "192.168.1.57";
const OLD_CODE: &str = "OLDCODE1";
const NEW_CODE: &str = "NEWCODE1";
const CHANGE: &str = "c4e1a9b07d2f3c681";

/// What is shared by the printers of one connector.
struct Computer {
    clock: Arc<FakeClock>,
    network: Arc<FakeNetwork>,
    tell: Arc<FakeTell>,
    settings: Arc<SettingsWriter>,
    saved: Arc<Mutex<Vec<(String, String)>>>,
    searcher: Arc<Searcher>,
    folder: Folder,
}

struct Kit {
    looking: Arc<Looking>,
    port: Arc<FakePort>,
    runner: Arc<FakeRunner>,
    key: Key,
}

impl Computer {
    /// A Linux whose printers have these serial numbers and are at .40, .41 …
    fn new(serials: &[String]) -> Self {
        let clock = FakeClock::new();
        let printers = serials.iter().enumerate().map(|(number, serial)| Printer {
            printer: format!("p{number:016x}"),
            printer_ip: format!("192.168.1.{}", 40 + number),
            printer_serial: serial.clone(),
            access_code: OLD_CODE.into(),
            ..Printer::default()
        });
        let settings = Settings {
            connector_id: "d3f8a61c09b27e450".into(),
            printers: printers.collect(),
            ..Settings::default()
        };
        let saved: Arc<Mutex<Vec<_>>> = Arc::default();
        let kept = saved.clone();
        let writer = SettingsWriter::saving_by(settings, move |settings| {
            let first = settings.printers.first().cloned().unwrap_or_default();
            held(&kept).push((first.printer_ip, first.access_code));
            Ok(())
        });
        let network = FakeNetwork::new(&clock);
        network.prints(tools(System::Linux, "ping_silent"));
        let (tell, folder) = (FakeTell::new(&clock), Folder::new());
        let (settings, searcher) = (Arc::new(writer), Arc::default());
        Self { clock, network, tell, settings, saved, searcher, folder }
    }

    fn looking(&self, number: usize, runner: Arc<FakeRunner>, listen: Option<Listen>) -> Kit {
        let (key, printer) = self.settings.printers()[number].clone();
        let (clock, tell, timing) = (self.clock.clone(), self.tell.clone(), Timing::default());
        let last = last_connection::load(&last_connection::path_in(self.folder.path(), &printer.printer));
        let hearing = Hearing::new(tell.clone(), clock.clone(), &timing, &printer.printer_serial, last);
        let port = FakePort::new();
        let around = printer_link::Around {
            port: port.clone(),
            clock: clock.clone(),
            stop: Stop::default(),
            chance: FakeChance::new(&[0.0]),
            tell: tell.clone(),
            hears: hearing.clone(),
            whole_report_s: 300.0,
            printer_wait_s: 600.0,
        };
        let link = PrinterLink::new(around, printer.place(), None, None);
        link.connect();
        let watch = PrinterWatch::new(tell.clone(), clock.clone(), &printer.printer_ip, TYPED, "");
        let looking = Looking::new(Around {
            hearing,
            link,
            watch: Arc::new(watch),
            network: self.network.clone(),
            tell,
            clock,
            runner: runner.clone(),
            settings: self.settings.clone(),
            key,
            timing,
            home: self.folder.path().to_owned(),
            listen,
            searcher: self.searcher.clone(),
        });
        Kit { looking, port, runner, key }
    }
}

impl Kit {
    fn fails(&self, reason: ConnectReason) {
        self.port.says(PrinterEvent::Failed { reason, detail: String::new(), next_try_s: None });
    }

    fn connects(&self) {
        self.port.says(PrinterEvent::Connected { tls_version: None });
    }

    fn hears(&self) {
        self.port.reports(&json!({"print": {"command": "push_status", "gcode_state": "IDLE"}}));
    }

    /// The addresses and access codes of each `connect` after the first.
    fn moves(&self) -> Vec<(String, String)> {
        let place = |asked| match asked {
            PortAsked::Connect(place) => Some((place.host, place.access_code)),
            _ => None,
        };
        self.port.asked().into_iter().filter_map(place).skip(1).collect()
    }

    fn host(&self) -> String {
        self.looking.around.link.place().host
    }
}

fn serial() -> String {
    paired().common_name
}

fn one() -> (Computer, Kit) {
    let computer = Computer::new(&[serial()]);
    let kit = computer.looking(0, FakeRunner::at_once(), None);
    (computer, kit)
}

fn text(note: &Fields, key: &str) -> String {
    python_json::words(&note[key])
}

/// In an outage in which nothing answers, a minute after its probe, with that minute's search made.
fn searching(there: &[(&str, There)]) -> (Computer, Kit) {
    let (computer, kit) = one();
    for (address, there) in there {
        computer.network.put(address, there.clone());
    }
    kit.port.says(PrinterEvent::Lost { detail: String::new() });
    kit.fails(ConnectReason::Timeout);
    kit.looking.tick();
    assert_eq!(kit.looking.outage().told().0, Some(Case::NoAnswer));
    computer.clock.advance(60.0);
    kit.looking.tick();
    (computer, kit)
}

// -- the search and following -------------------------------------------------------------------------

#[test]
fn the_search_reads_certificates_and_nothing_else() {
    let (computer, kit) = searching(&[]);
    let looks = computer.network.looks();
    let looked = looks.iter().filter(|look| matches!(look, Look::Certificate(_, 8883))).count();
    assert_eq!(looked, 254);
    assert!(!looks.iter().any(|look| matches!(look, Look::Login(..))));
    let outage = kit.looking.keys(true).outage.unwrap();
    assert_eq!(outage["search"], json!({"age_s": 0, "addresses": 254, "found": false}));
    // Only while the printer does not answer.
    assert_eq!(kit.looking.keys(false).outage, None);
}

#[test]
fn a_search_with_nowhere_to_look_is_not_told() {
    let (computer, kit) = one();
    computer.network.prints(|argv| {
        let read = tools(System::Linux, "ping_silent")(argv);
        if argv[1] == "-o" { None } else { read }
    });
    kit.fails(ConnectReason::Timeout);
    kit.looking.tick();
    computer.clock.advance(60.0);
    kit.looking.tick();
    assert!(!kit.looking.outage().search_due());
    assert_eq!(kit.looking.keys(true).outage.unwrap()["search"], Value::Null);
    let probes = computer.tell.noted("printer_probe");
    assert!(!probes.is_empty() && probes.iter().all(|note| !note.contains_key("search_addresses")));
}

#[test]
fn another_printer_found_is_never_followed() {
    let (computer, kit) = searching(&[("192.168.1.61", There::Shows(another()))]);
    assert_eq!((kit.host().as_str(), kit.moves()), (PRINTER, vec![]));
    let refused = computer.tell.noted("printer_follow_refused");
    let of = json!({"address": "192.168.1.61", "found_by": "searched", "other_serial_end": "9C31"});
    assert_eq!(refused, [fields(of)]);
    assert!(computer.tell.noted("printer_followed").is_empty() && held(&computer.saved).is_empty());
}

#[test]
fn the_printer_found_at_another_address_is_followed() {
    let there = [("192.168.1.61", There::Shows(another())), (FOUND, There::Shows(paired()))];
    let (computer, kit) = searching(&there);
    assert_eq!(kit.moves(), [(FOUND.to_owned(), OLD_CODE.to_owned())]);
    assert_eq!(*held(&computer.saved), [(FOUND.to_owned(), OLD_CODE.to_owned())]);
    assert_eq!(computer.settings.printer(kit.key).unwrap().printer_found_by, "searched");
    let followed = computer.tell.noted("printer_followed");
    assert_eq!(followed, [fields(json!({"from": PRINTER, "to": FOUND, "found_by": "searched"}))]);
    let shown = computer.tell.screen();
    let line = shown.iter().find(|line| line.starts_with("The printer's IP address")).unwrap();
    assert!(line.starts_with("The printer's IP address changed from 192.168.1.40 to 192.168.1.57 at "));
    assert!(line.ends_with("m. PenguinSlicer found the printer by its serial number and reconnected."));

    kit.connects();
    kit.hears();
    computer.clock.advance(254.0);
    let keys = kit.looking.keys(false);
    assert_eq!((keys.found_by.as_str(), keys.found_age_s), ("searched", Some(254)));
    assert_eq!((keys.followed, keys.outage), (Some(json!({"age_s": 254})), None));
    computer.clock.advance(24.0 * 3600.0);
    assert_eq!(kit.looking.keys(false).followed, None);
}

#[test]
fn how_the_address_was_found_is_known_after_a_restart() {
    let (computer, kit) = one();
    assert_eq!((kit.looking.keys(true).found_by.as_str(), kit.looking.keys(true).found_age_s), (TYPED, None));
    let wall = computer.clock.wall();
    let found = |by: &str| {
        let written = computer.settings.update(kit.key, |own| {
            own.printer_found_by = by.into();
            own.printer_found_at = wall - 90.0;
        });
        assert!(written.result);
        computer.looking(0, FakeRunner::at_once(), None).looking.keys(true)
    };
    assert_eq!(found(ENTERED).found_age_s, Some(90));
    assert_eq!((found(DISCOVERED).found_age_s, found(DISCOVERED).found_by.as_str()), (None, DISCOVERED));
}

#[test]
fn a_printer_forgotten_during_a_search_is_not_written_or_followed() {
    let computer = Computer::new(&[serial()]);
    let kit = computer.looking(0, FakeRunner::held(), None);
    computer.network.put(FOUND, There::Shows(paired()));
    kit.fails(ConnectReason::Timeout);
    computer.clock.advance(60.0);
    kit.looking.tick();
    let id = computer.settings.printer(kit.key).unwrap().printer;
    assert!(computer.settings.forget(&id).result);
    held(&computer.saved).clear();
    kit.looking.stop();
    assert!(kit.runner.release());
    assert_eq!(kit.moves(), []);
    assert!(held(&computer.saved).is_empty() && computer.tell.noted("printer_followed").is_empty());
}

#[test]
fn settings_that_cannot_be_written_are_told_and_the_printer_is_followed() {
    let mut computer = Computer::new(&[serial()]);
    let full = |_: &Settings| Err(io::Error::other("the disk is full"));
    computer.settings = Arc::new(SettingsWriter::saving_by(computer.settings.settings(), full));
    let kit = computer.looking(0, FakeRunner::at_once(), None);
    computer.network.put(FOUND, There::Shows(paired()));
    kit.fails(ConnectReason::Timeout);
    computer.clock.advance(60.0);
    kit.looking.tick();
    assert_eq!(kit.host(), FOUND);
    let told = computer.tell.told();
    assert!(told.iter().any(|told| matches!(told, Told::Error { doing, .. } if doing == "saving_settings")));
}

// -- several printers -----------------------------------------------------------------------------------

#[test]
fn one_pass_looks_for_every_printer_that_does_not_answer() {
    let computer = Computer::new(&[serial(), another().common_name, "01P00A0000AAAA".into()]);
    computer.network.put("192.168.1.61", There::Shows(another()));
    computer.network.put("192.168.1.70", There::Shows(paired()));
    let kits = [0, 1, 2].map(|number| computer.looking(number, FakeRunner::at_once(), None));
    for kit in &kits[..2] {
        kit.fails(ConnectReason::Timeout);
        kit.looking.tick();
    }
    computer.network.looks();
    computer.clock.advance(60.0);
    let certificates = || {
        let looks = computer.network.looks();
        looks.iter().filter(|look| matches!(look, Look::Certificate(..))).count()
    };
    kits[0].looking.tick();
    // Two batches: both were found by then. The third printer answers, so nobody looks for it.
    assert_eq!(certificates(), 100);
    assert_eq!([kits[0].host(), kits[1].host()], ["192.168.1.70", "192.168.1.61"]);
    let addresses = computer.settings.printers().into_iter().map(|(_, own)| own.printer_ip);
    assert_eq!(addresses.collect::<Vec<_>>(), ["192.168.1.70", "192.168.1.61", "192.168.1.42"]);
    kits[1].looking.tick();
    assert_eq!(certificates(), 0, "no second pass");
    assert!(computer.tell.noted("printer_follow_refused").is_empty());

    kits[1].looking.stop();
    assert_eq!(held(&computer.searcher.0).len(), 2);
}

// -- announcements ---------------------------------------------------------------------------------------

fn announce(kit: &Kit, host: &str, serial: &str) {
    let seen =
        Announced { serial: serial.into(), model: "H2S".into(), name: "Shop H2S".into(), host: host.into() };
    kit.looking.state().announced.push_back(seen);
    kit.looking.tick();
}

#[test]
fn an_announcement_alone_moves_and_names_nothing() {
    let (computer, kit) = one();
    computer.network.put(FOUND, There::Shows(another()));
    kit.fails(ConnectReason::Timeout);
    kit.looking.tick();
    announce(&kit, FOUND, &serial());
    announce(&kit, "192.168.1.58", &serial());
    let refused = |address: &str, end: Option<&str>| {
        fields(json!({"address": address, "found_by": "discovered", "other_serial_end": end}))
    };
    let expected = [refused(FOUND, Some("9C31")), refused("192.168.1.58", None)];
    assert_eq!(computer.tell.noted("printer_follow_refused"), expected);
    // Another printer's is none of this one's.
    announce(&kit, FOUND, &another().common_name);
    assert_eq!(computer.tell.noted("printer_follow_refused").len(), 2);
    let named = || (kit.looking.around.link.identity().name, kit.looking.around.link.identity().model);
    assert_eq!((kit.moves(), named()), (vec![], (None, None)));
    // At the address in use, the printer is there: its name is taken, and looked at once.
    computer.network.put(PRINTER, There::Shows(paired()));
    announce(&kit, PRINTER, &serial().to_lowercase());
    assert_eq!(named(), (Some("Shop H2S".into()), Some("H2S".into())));
    computer.network.looks();
    announce(&kit, PRINTER, &serial());
    assert_eq!(computer.network.looks(), []);
}

#[test]
fn an_announcement_is_followed_once_the_certificate_names_the_printer() {
    let (computer, kit) = one();
    computer.network.put(FOUND, There::Shows(paired()));
    // While the printer answers, only its name is taken from elsewhere.
    announce(&kit, FOUND, &serial());
    assert_eq!((kit.host().as_str(), kit.looking.around.link.identity().name.is_some()), (PRINTER, true));
    kit.fails(ConnectReason::Timeout);
    kit.looking.tick();
    announce(&kit, FOUND, &serial());
    assert_eq!(kit.host(), FOUND);
    assert_eq!(text(&computer.tell.noted("printer_followed")[0], "found_by"), "discovered");
}

#[test]
fn announcements_are_heard_while_an_outage_lasts() {
    let computer = Computer::new(&[serial()]);
    let (begun, begins) = channel();
    let begun = Mutex::new(begun);
    let listen: Listen = Box::new(move || {
        let (say, said) = channel::<Announced>();
        held(&begun).send(say).unwrap();
        // The listener's own short wait ends when the test says something.
        Ok(Box::new(move || said.recv().map(Some).map_err(io::Error::other)))
    });
    let kit = computer.looking(0, FakeRunner::held(), Some(listen));
    kit.looking.tick();
    assert!(begins.try_recv().is_err());
    kit.fails(ConnectReason::Timeout);
    kit.looking.tick();
    kit.looking.tick();
    let say = begins.try_recv().unwrap();
    assert!(begins.try_recv().is_err(), "one listener for an outage");
    let seen = Announced { serial: serial(), model: String::new(), name: "A".into(), host: FOUND.into() };
    say.send(seen.clone()).unwrap();
    while kit.looking.state().announced.is_empty() {
        std::thread::yield_now();
    }
    // The outage ends: what comes late is not taken, and the thread lets go of the port.
    kit.looking.state().announced.clear();
    kit.hears();
    kit.looking.tick();
    let _ = say.send(seen.clone());
    while say.send(seen.clone()).is_ok() {
        std::thread::yield_now();
    }
    assert!(kit.looking.state().announced.is_empty());
    kit.fails(ConnectReason::Timeout);
    kit.looking.tick();
    assert!(begins.try_recv().is_ok(), "the next outage has its own");
}

#[test]
fn a_port_that_cannot_be_had_is_tried_once_in_an_outage() {
    let computer = Computer::new(&[serial()]);
    let tried = Arc::new(AtomicU64::new(0));
    let count = tried.clone();
    let listen: Listen = Box::new(move || {
        count.fetch_add(1, Ordering::SeqCst);
        Err(io::ErrorKind::AddrInUse.into())
    });
    let kit = computer.looking(0, FakeRunner::held(), Some(listen));
    kit.fails(ConnectReason::Timeout);
    kit.looking.tick();
    kit.looking.tick();
    assert_eq!(tried.load(Ordering::SeqCst), 1);
}

#[test]
fn a_panic_of_the_listener_is_told() {
    let computer = Computer::new(&[serial()]);
    let listen: Listen = Box::new(|| Ok(Box::new(|| panic!("a fault"))));
    let kit = computer.looking(0, FakeRunner::held(), Some(listen));
    kit.fails(ConnectReason::Timeout);
    kit.looking.tick();
    let told = || computer.tell.told().into_iter().find(|told| format!("{told:?}").contains("a fault"));
    while told().is_none() {
        std::thread::yield_now();
    }
    assert!(format!("{:?}", told()).contains("announcements"));
}

// -- the work ----------------------------------------------------------------------------------------------

#[test]
fn one_piece_of_work_at_a_time_and_one_that_fails_holds_up_nothing() {
    let computer = Computer::new(&[serial()]);
    let kit = computer.looking(0, FakeRunner::held(), None);
    kit.fails(ConnectReason::Timeout);
    computer.network.prints(|_| panic!("a fault"));
    kit.looking.tick();
    kit.looking.tick();
    let release = || std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| kit.runner.release()));
    assert!(release().is_err());
    assert_eq!(release().ok(), Some(false), "the second tick gave none");
    computer.network.prints(tools(System::Linux, "ping_silent"));
    kit.looking.tick();
    assert_eq!(release().ok(), Some(true));
    assert_eq!(computer.tell.noted("printer_probe").len(), 1);
}

#[test]
fn the_file_of_the_last_connection_is_written_at_each_connection_and_then_each_minute() {
    let (computer, kit) = one();
    computer.network.prints(tools(System::Linux, "ping_answered"));
    let path = last_connection::path_in(computer.folder.path(), "p0000000000000000");
    let message = || {
        kit.hears();
        kit.looking.tick();
        last_connection::load(&path).expect("the file")
    };
    kit.connects();
    let first = message();
    assert_eq!((first.address.as_deref(), first.prefix), (Some("192.168.1.23"), Some(24)));
    assert_eq!((first.by, first.router_mac.as_deref()), (By::Run, Some("02:00:00:00:00:01")));
    assert_eq!((first.printer_address.as_deref(), first.at), (Some(PRINTER), computer.clock.wall()));
    let looks = computer.network.looks();
    assert!(!looks.iter().any(|look| matches!(look, Look::Tool(argv) if argv[0] == "ping")));
    computer.clock.advance(59.0);
    assert_eq!(message().at, first.at);
    computer.clock.advance(1.0);
    assert_eq!(message().at, first.at + 60.0);
    assert_eq!(computer.network.looks(), [], "the network is the same");
    // A new connection: read again. The printer's hardware address stays when it is not read now.
    let mut known = first.clone();
    known.printer_mac = Some("02:00:00:4f:2a:01".into());
    kit.looking.state().last = Some(known);
    computer.network.prints(|_| None);
    kit.connects();
    let next = message();
    assert_eq!((next.printer_mac.as_deref(), next.router_mac), (Some("02:00:00:4f:2a:01"), None));
}

#[test]
fn the_probe_tells_what_it_saw_with_digests_in_place_of_hardware_addresses() {
    let (computer, kit) = one();
    kit.looking.state().last = Some(LastConnection {
        at: 0.0,
        by: By::Run,
        address: Some("192.168.1.23".into()),
        prefix: Some(24),
        router_mac: Some("02:00:00:00:00:01".into()),
        printer_mac: Some("02:00:00:4f:2a:01".into()),
        printer_address: None,
    });
    kit.port.says(PrinterEvent::Attempting);
    computer.clock.advance(5.0);
    kit.fails(ConnectReason::Timeout);
    kit.looking.tick();
    let told = computer.tell.told();
    let Some(Told::Note { text, fields: of, .. }) =
        told.iter().find(|told| matches!(told, Told::Note { kind, .. } if kind == "printer_probe"))
    else {
        panic!("no probe")
    };
    assert_eq!(
        text,
        "printer_probe: case no_answer, tries 1, last_reason timeout, status_port silent, status_port_ms 5000, \
         file_port silent, file_port_ms 5000, ping silent, device none, device_digest_then a41c5828e815, \
         address_now 192.168.1.23, address_then 192.168.1.23, same_network True, same_router True, \
         router_digest_now 8f136447bc73, router_digest_then 8f136447bc73"
    );
    assert_eq!((&of["ping_ms"], of.len()), (&Value::Null, 19));
}

// -- a changed address or access code --------------------------------------------------------------------

fn change(values: Value) -> Value {
    json!({"id": CHANGE, "printer": "p0000000000000000", "values": values})
}

/// The result of each value, what was written, and where the printer was then connected to.
fn changed(login: Login, there: &[(&str, There)], values: Value) -> (Computer, Kit, Value) {
    let (computer, kit) = one();
    computer.network.around().login = login;
    for (address, there) in there {
        computer.network.put(address, there.clone());
    }
    let before = kit.looking.news();
    kit.looking.given(&change(values));
    let taken = kit.looking.news();
    assert_ne!(before, taken);
    for _ in 0..3 {
        kit.looking.tick();
    }
    assert_ne!(taken, kit.looking.news(), "a sync is due");
    let entry = kit.looking.keys(true).change.unwrap().entry(None);
    (computer, kit, entry)
}

#[test]
fn each_result_of_a_change() {
    let ours = [(FOUND, There::Shows(paired()))];
    let others = [(FOUND, There::Shows(another()))];
    let nameless =
        [(FOUND, There::Shows(certificate::Certificate { common_name: String::new(), ..paired() }))];
    let code = json!({"access_code": NEW_CODE});
    let address = json!({"address": FOUND});
    let both = json!({"access_code": NEW_CODE, "address": FOUND});
    type Case<'a> = (Login, &'a [(&'a str, There)], &'a Value, Value, &'a [(&'a str, &'a str)]);
    let cases: [Case; 8] = [
        (Login::Accepted, &[], &code, json!({"access_code": "applied"}), &[(PRINTER, NEW_CODE)]),
        (Login::Refused, &[], &code, json!({"access_code": "rejected"}), &[]),
        (Login::Silent, &[], &code, json!({"access_code": "pending"}), &[]),
        (Login::Accepted, &ours, &address, json!({"address": "applied"}), &[(FOUND, OLD_CODE)]),
        (Login::Accepted, &[], &address, json!({"address": "address_silent"}), &[]),
        (Login::Accepted, &others, &address, json!({"address": "address_other_serial"}), &[]),
        (Login::Accepted, &nameless, &address, json!({"address": "address_silent"}), &[]),
        (
            Login::Accepted,
            &ours,
            &both,
            json!({"address": "applied", "access_code": "applied"}),
            &[(FOUND, OLD_CODE), (FOUND, NEW_CODE)],
        ),
    ];
    for (login, there, values, results, kept) in cases {
        let (computer, kit, entry) = changed(login, there, values.clone());
        assert_eq!(entry["results"], results, "{values}");
        let other = results["address"] == "address_other_serial";
        assert_eq!(entry.get("other_serial_end").is_some_and(|end| end == "9C31"), other);
        // What is written is what is connected to: a wrong value takes the place of none.
        let kept: Vec<_> = kept.iter().map(|(host, code)| ((*host).into(), (*code).into())).collect();
        assert_eq!((&*held(&computer.saved), &kit.moves()), (&kept, &kept), "{values}");
        let found_by = if results["address"] == "applied" { ENTERED } else { TYPED };
        assert_eq!(kit.looking.keys(true).found_by, found_by);
        let told = format!("{:?} {entry}", computer.tell.told().split_off(1));
        assert!(!told.contains(NEW_CODE));
    }
}

/// A Prusa in the place of `one`'s printer.
fn one_prusa() -> (Computer, Kit) {
    let computer = Computer::new(&[serial()]);
    let key = computer.settings.printers()[0].0;
    let _ = computer.settings.update(key, |own| {
        (own.username, own.printer_mqtt_port) = (Some("maker".into()), 80);
    });
    held(&computer.saved).clear();
    let kit = computer.looking(0, FakeRunner::at_once(), None);
    (computer, kit)
}

#[test]
fn each_result_of_a_change_of_a_prusa() {
    use Login::*;
    let place = json!({"address": "192.168.1.57:8080"});
    let login = json!({"username": "another", "password": NEW_CODE});
    let all = json!({"address": FOUND, "username": "another", "password": NEW_CODE});
    let cases = [
        (Accepted, &place, json!({"address": "applied"}), Some(("192.168.1.57:8080", "maker", OLD_CODE))),
        (
            Accepted,
            &login,
            json!({"username": "applied", "password": "applied"}),
            Some((PRINTER, "another", NEW_CODE)),
        ),
        (
            Accepted,
            &all,
            json!({"address": "applied", "username": "applied", "password": "applied"}),
            Some((FOUND, "another", NEW_CODE)),
        ),
        (Silent, &place, json!({"address": "address_silent"}), None),
        (NotPrusaLink, &place, json!({"address": "not_prusalink"}), None),
        (OtherPrusa, &place, json!({"address": "address_other_serial"}), None),
        (Refused, &place, json!({"address": "rejected"}), None),
        (Refused, &login, json!({"username": "rejected", "password": "rejected"}), None),
        (Silent, &login, json!({"username": "pending", "password": "pending"}), None),
        (
            Silent,
            &all,
            json!({"address": "address_silent", "username": "pending", "password": "pending"}),
            None,
        ),
    ];
    for (login, values, results, kept) in cases {
        let (computer, kit) = one_prusa();
        computer.network.around().login = login;
        kit.looking.given(&change(values.clone()));
        kit.looking.tick();
        kit.looking.tick();
        let entry = kit.looking.keys(true).change.unwrap().entry(None);
        assert_eq!(entry["results"], results, "{login:?} {values}");
        assert_eq!(entry["other_serial_end"] == "9C31", login == OtherPrusa);
        let tries = computer.network.looks().iter().filter(|look| matches!(look, Look::Login(..))).count();
        assert_eq!(tries, 1, "the values are tried together");
        // What is written is what is connected to.
        let own = computer.settings.printers()[0].1.clone();
        let (address, username, password) = kept.unwrap_or((PRINTER, "maker", OLD_CODE));
        assert_eq!((own.prusa_address().as_str(), own.username.as_deref()), (address, Some(username)));
        assert_eq!((own.access_code.as_str(), kit.moves().len()), (password, usize::from(kept.is_some())));
        assert_eq!(kit.looking.around.link.place(), own.place());
        let told = format!(
            "{:?} {entry}",
            computer.tell.told().iter().filter(|told| !matches!(told, Told::Secret(_))).collect::<Vec<_>>()
        );
        assert!(!told.contains(NEW_CODE), "{told}");
    }
}

/// It has no certificate to be known by, so nothing on the network is asked for it.
#[test]
fn a_prusa_is_never_searched_for() {
    let (computer, kit) = one_prusa();
    computer.network.around().login = Login::Silent;
    kit.fails(ConnectReason::Timeout);
    kit.looking.tick();
    assert_eq!(kit.looking.outage().told().0, Some(Case::NoAnswer));
    computer.clock.advance(3600.0);
    kit.looking.tick();
    assert!(!computer.network.looks().iter().any(|look| matches!(look, Look::Certificate(..))));
    let outage = kit.looking.keys(true).outage.unwrap();
    assert_eq!(outage["ports"]["file_port"], "not_read");
}

#[test]
fn a_prusalink_without_its_printer_is_a_case_of_its_own() {
    let (_, kit) = one_prusa();
    kit.connects();
    let said = json!({"prusalink": {"path": "/api/v1/status", "status": 503, "body": {"title": "x"}}});
    kit.port.reports(&said);
    kit.looking.tick();
    assert_eq!(kit.looking.keys(true).outage.unwrap()["case"], "prusalink_without_printer");
}

#[test]
fn a_pending_code_is_tried_again_when_the_printer_next_answers() {
    let (computer, kit) = one();
    computer.network.around().login = Login::Silent;
    // An answer from before the change does not count.
    kit.connects();
    kit.looking.given(&change(json!({"access_code": NEW_CODE})));
    let logins = || {
        kit.looking.tick();
        kit.looking.tick();
        let looks = computer.network.looks();
        looks.into_iter().filter(|look| matches!(look, Look::Login(..))).count()
    };
    assert_eq!(logins(), 1);
    kit.fails(ConnectReason::Timeout);
    assert_eq!(logins(), 0);
    computer.network.around().login = Login::Accepted;
    kit.fails(ConnectReason::AccessCode);
    assert_eq!(logins(), 1);
    assert_eq!(*held(&computer.saved), [(PRINTER.to_owned(), NEW_CODE.to_owned())]);
    let results: Vec<_> =
        computer.tell.noted("connection_change").iter().map(|note| text(note, "result")).collect();
    assert_eq!(results, ["taken", "pending", "applied"]);
}

#[test]
fn a_change_for_another_printer_is_not_tried() {
    let (computer, kit) = one();
    let other = json!({"id": CHANGE, "printer": "p00000000000000ff", "values": {"access_code": NEW_CODE}});
    kit.looking.given(&other);
    kit.looking.tick();
    assert_eq!(computer.network.looks(), []);
    let report = kit.looking.keys(true).change.unwrap();
    assert_eq!(report.entry(None)["results"], json!({"access_code": "not_this_printer"}));
    kit.looking.synced(&report);
    computer.clock.advance(600.0);
    assert!(kit.looking.keys(true).change.is_none());
}

// -- the notes of a connection ---------------------------------------------------------------------------

#[test]
fn a_certificate_is_told_with_no_more_than_the_serial_numbers_end() {
    let (computer, kit) = one();
    let own = serial();
    for (issuer, told, said) in [
        ("BBL CA".to_owned(), json!("BBL CA"), "issuer BBL CA, key f318"),
        (String::new(), Value::Null, "issuer none, key f318"),
        (
            format!("Device {} CA", own.to_lowercase()),
            json!("Device <serial ending 4F2A> CA"),
            "issuer Device <serial ending 4F2A> CA (reduced: it held the serial number), key f318",
        ),
    ] {
        kit.port.says(PrinterEvent::Certificate {
            port: PortName::Status,
            common_name: own.clone(),
            issuer,
            key_digest: "f318".into(),
        });
        let Some(Told::Note { text, fields: of, .. }) = computer.tell.told().pop() else { panic!("no note") };
        assert_eq!(text, format!("printer_certificate: port status, serial ending 4F2A, {said}"));
        let expected = json!({"port": "status", "serial_end": "4F2A", "issuer": told, "key_digest": "f318"});
        assert_eq!(of, fields(expected));
    }
}

#[test]
fn how_a_port_is_secured_is_told_once_until_it_changes() {
    let (computer, kit) = one();
    let form = |cipher: &str| SecureForm {
        tls_version: Some("TLSv1.3".into()),
        cipher: Some(cipher.into()),
        certificate_version: 3,
        key_type: "RSA 2048".into(),
    };
    let (status, file) = (PortName::Status, PortName::File);
    for (port, cipher) in [(status, "A"), (status, "A"), (file, "A"), (status, "B"), (file, "A")] {
        kit.port.says(PrinterEvent::SecureForm { port, form: form(cipher) });
    }
    let told: Vec<_> =
        computer.tell.noted("printer_tls").iter().map(|of| (text(of, "port"), text(of, "cipher"))).collect();
    let expected = [("status", "A"), ("file", "A"), ("status", "B")];
    assert_eq!(told, expected.map(|(port, cipher)| (port.into(), cipher.into())));
    let Some(Told::Note { text, .. }) = computer.tell.told().into_iter().next_back() else {
        panic!("no note")
    };
    let said = "port status, tls_version TLSv1.3, cipher B, certificate_version 3, key_type RSA 2048";
    assert_eq!(text, format!("printer_tls: {said}"));
}

// -- the incident of Sun 2026-12-06 --------------------------------------------------------------------------

fn at(hour: u32, minute: u32, second: u32) -> f64 {
    f64::from((hour - 14) * 3600 + minute * 60 + second)
}

/// A Windows computer. The printer answers until 14:15:37, then refuses the access code six times, then
/// leaves the network until the evening and refuses it again. Second by second, as the page saw it.
#[test]
fn the_incident_minute_by_minute() {
    let (computer, kit) = one();
    let (clock, network) = (&computer.clock, &computer.network);
    let began = clock.now();
    let now = || clock.now() - began;
    network.around().system = System::Windows;
    let there = |is: bool| {
        if is {
            network.put(PRINTER, There::Shows(paired()));
        } else {
            network.around().devices.clear();
        }
        network.prints(move |argv| {
            let output = tools(System::Windows, if is { "ping_answered" } else { "ping_silent" })(argv)?;
            let entry = "02-00-00-4f-2a-01  ";
            assert!(argv[0] != "netsh" || output.contains(&format!("{entry}Stale")));
            Some(if is {
                output.replace(&format!("{entry}Stale"), &format!("{entry}Reachable"))
            } else {
                output
            })
        });
    };
    assert!(recorded(System::Windows, "ping_silent").contains("Reply from"));
    there(true);

    let mut events = vec![(at(14, 10, 0), "connected")];
    events.extend((1..338).map(|second| (at(14, 10, 0) + f64::from(second), "message")));
    events.push((at(14, 15, 38), "lost"));
    for (minute, second) in [(15, 39), (15, 52), (16, 4), (16, 17), (16, 29), (16, 42)] {
        events.push((at(14, minute, second), "rejected"));
    }
    events.push((at(14, 17, 0), "leaves"));
    let mut moment = at(14, 17, 51);
    while moment <= at(21, 54, 0) {
        events.push((moment, "timeout"));
        moment += 120.0;
    }
    events.push((at(22, 2, 0), "returns"));
    events.push((at(22, 2, 1), "rejected"));

    let mut cases = std::collections::BTreeMap::new();
    let (mut probes, mut searches) = (Vec::new(), Vec::new());
    let mut at_two_twenty = None;
    let mut queue = events.into_iter().peekable();
    while now() < at(22, 3, 0) {
        while let Some((_, event)) = queue.next_if(|(moment, _)| *moment <= now()) {
            match event {
                "connected" => kit.connects(),
                "message" => kit.hears(),
                "lost" => kit.port.says(PrinterEvent::Lost { detail: String::new() }),
                "rejected" => {
                    kit.port.says(PrinterEvent::Attempting);
                    clock.advance(0.2);
                    kit.fails(ConnectReason::AccessCode);
                }
                "timeout" => {
                    kit.port.says(PrinterEvent::Attempting);
                    clock.advance(5.0);
                    kit.fails(ConnectReason::Timeout);
                }
                "leaves" => there(false),
                _ => there(true),
            }
        }
        let before = now();
        network.looks();
        kit.looking.tick();
        let looks = network.looks();
        if looks.iter().any(|look| matches!(look, Look::Port(..))) {
            probes.push(before);
        }
        if looks.iter().filter(|look| matches!(look, Look::Certificate(..))).count() > 1 {
            searches.push(now());
        }
        let report = kit.looking.keys(true).outage.unwrap();
        if kit.looking.outage().is_on() {
            cases.entry((now() / 60.0) as u64).or_insert(report["case"].clone());
        }
        if now() >= at(14, 20, 0) && at_two_twenty.is_none() {
            at_two_twenty = Some((now(), kit.looking.keys(true)));
        }
        clock.advance(1.0);
    }

    let case = |hour, minute| cases[&((at(hour, minute, 0) / 60.0) as u64)].as_str().unwrap().to_owned();
    assert_eq!([case(14, 16), case(14, 17)], ["access_code_rejected"; 2]);
    for minute in 19..60 {
        assert_eq!(case(14, minute), "no_answer", "14:{minute}");
    }
    assert_eq!(case(21, 50), "no_answer");
    let last = kit.looking.keys(true).outage.unwrap();
    assert_eq!(last["case"], "access_code_rejected");
    assert_eq!(last["ports"], json!({"status_port": "open", "file_port": "open"}));

    // The first failed try, the new reason, then every ten minutes, and the new reason at the return.
    let within = |moment: f64, from: f64, most_s: f64| (from..=from + most_s).contains(&moment);
    assert!(within(probes[0], at(14, 15, 39), 1.0) && within(probes[1], at(14, 17, 51), 6.0), "{probes:?}");
    assert!(within(probes[probes.len() - 1], at(22, 2, 1), 1.0));
    // From one's beginning: its own 12 seconds, the ten minutes, and a try or a search in hand then.
    let gaps = probes[1..probes.len() - 1].windows(2).map(|two| two[1] - two[0]);
    assert!(gaps.into_iter().all(|gap| (611.9..=625.0).contains(&gap)), "{probes:?}");
    // None after one minute or two, in a case no search helps. One when the silence was seen.
    for (search, from) in searches.iter().zip([at(14, 18, 0), at(14, 20, 38), at(14, 25, 38), at(14, 55, 38)])
    {
        assert!(within(*search, from, 20.0), "{searches:?}");
    }
    assert_eq!(kit.moves(), []);

    // Everything the page's first example says at 2:20 pm.
    let (seen_at, keys) = at_two_twenty.unwrap();
    let outage = keys.outage.unwrap();
    let ago = |moment: f64| json!((seen_at - moment) as u64);
    assert_eq!((&outage["case"], &outage["last_message_from"]), (&json!("no_answer"), &json!("run")));
    assert_eq!(outage["last_message_age_s"], ago(at(14, 15, 37)));
    assert_eq!((&outage["tries"], &outage["last_reason"]), (&json!(8), &json!("timeout")));
    assert_eq!(outage["last_try_took_s"], 5);
    let rejected = outage["rejected_age_s"].as_f64().unwrap();
    assert!(within(seen_at - rejected, at(14, 16, 42), 3.0));
    assert_eq!(outage["ports"], json!({"status_port": "silent", "file_port": "silent"}));
    assert_eq!((&outage["ping"], &outage["device"]), (&json!("silent"), &json!("none")));
    assert_eq!(outage["computer"], json!({"same_network": true, "same_router": true}));
    assert_eq!((&outage["search"]["addresses"], &outage["search"]["found"]), (&json!(254), &json!(false)));
    assert!(!outage.to_string().contains("192.168") && keys.found_by == TYPED);
}
