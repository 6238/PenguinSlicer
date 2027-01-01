//! The run loop whole, on `fakes.rs`: a PenguinSlicer by routes, printers that report by themselves, and a
//! clock that the waits move. Each wait of a job has a pass of the main loop inside it.
//!
//! What the tests moved to the harness show for this connector is not here again (delivery/tests/, the
//! starts, link faults, print stops and warning answers): the port list says which.

mod answers;
mod evidence;
mod jobs;
mod pairing;
mod pictures;
mod prusas;
mod sleeps;
mod starts_soon;
mod syncs;
mod threads;
mod updates;

use std::collections::{BTreeMap, VecDeque};
use std::path::PathBuf;
use std::sync::{Arc, Mutex, MutexGuard, OnceLock, PoisonError, Weak};

use serde_json::{Value, json};

use super::*;
use crate::abilities;
use crate::camera_pictures::{self, Held};
use crate::fakes::*;
use crate::printer_link::{self, Unheard};
use crate::settings::{Pairing, Settings};
use crate::system::Threads;
use crate::update_when_idle::SERVED_HEADER;
use crate::update_when_idle::tests::{self as updating, FakeTake};

pub const P1: &str = "p1111111111111111";
pub const P2: &str = "p2222222222222222";
pub const PAIRED_AT: &str = "2026-12-01T10:00:00Z";
pub const JOB: &str = "j8f3a2c1";
pub const OTHER_JOB: &str = "j7e2b1d0";
/// What `JOB` is called on the printer.
pub const OURS: &str = "bracket-j8f3a2c1.gcode.3mf";
pub const FILE: &[u8] = b"a sliced file";

fn lock<T>(of: &Mutex<T>) -> MutexGuard<'_, T> {
    of.lock().unwrap_or_else(PoisonError::into_inner)
}

/// What a route answers, once.
pub enum Reply {
    Json(u16, Value),
    Failed(NoAnswer),
    File(Vec<u8>),
}

#[derive(Default)]
pub struct Relay {
    /// Every sync's answer, until the test changes it.
    pub sync: Value,
    /// The abilities it lists. None is all of them.
    pub abilities: Option<String>,
    /// Answers of a route (its last word, `file` for the download) to be given first, in order.
    next: BTreeMap<&'static str, VecDeque<Reply>>,
    /// The program it serves, as its header names it.
    pub serves: Option<String>,
    /// A route that fails from now on.
    pub down: Option<&'static str>,
}

type OnStart = Box<dyn Fn(&str) -> Sent + Send>;

/// A printer that repeats its status before each pass and in each wait.
pub struct Machine {
    pub port: Arc<FakePort>,
    /// The `print` of its status, or a Prusa's messages; none while it is quiet.
    pub status: Mutex<Option<Value>>,
    /// The `print` of its whole report, which a printer that reports only changes gives once for each time it
    /// is asked. None for one that is not asked.
    pub whole: Mutex<Option<Value>>,
    /// How often it was asked when it last gave it.
    answered: Mutex<usize>,
    /// What a start command does to it, by the file's name.
    pub on_start: Mutex<OnStart>,
}

type Then = Box<dyn FnOnce(&World) + Send>;

pub struct World {
    pub folder: Arc<Folder>,
    pub clock: Arc<FakeClock>,
    pub http: Arc<FakeHttp>,
    pub relay: Arc<Mutex<Relay>>,
    pub tell: Arc<FakeTell>,
    pub runners: Arc<FakeRunners>,

    pub machines: Arc<Mutex<BTreeMap<String, Arc<Machine>>>>,
    pub run_loop: Arc<RunLoop>,
    /// The answers to the asks for a picture.
    pub pictures: Arc<Mutex<Vec<Value>>>,
    /// To be done in a wait, once the clock is there.
    then: Mutex<Vec<(f64, Then)>>,
}

pub struct Making {
    pub settings: Settings,
    pub folder: Arc<Folder>,
    pub held_jobs: bool,
    pub held_sync: Option<Arc<dyn Runner>>,
    pub numbers: Vec<f64>,
    pub timing: Timing,
    /// Takes the pictures PenguinSlicer asks for, with a camera that always has one.
    pub pictures: bool,
    /// Runs the jobs on this, in place of `runners`. No pass is then made in a job's waits.
    pub threads: Option<Arc<Threads>>,
    pub points: Arc<FakePoints>,
    pub looked: Arc<dyn Fn(&Picture) + Send + Sync>,
    /// Updates itself by these steps.
    pub take: Option<Arc<FakeTake>>,
    pub after_update: bool,
    /// The gap between two whole reports until the printer's family is named, and the most it may be.
    pub whole_report_s: f64,
}

pub fn printer(id: &str, serial: &str, name: &str) -> Printer {
    Printer {
        printer: id.into(),
        pairing: PAIRED_AT.into(),
        name: name.into(),
        printer_ip: "192.0.2.7".into(),
        printer_serial: serial.into(),
        access_code: "11223344".into(),
        ..Printer::default()
    }
}

pub fn paired(printers: Vec<Printer>) -> Settings {
    Settings {
        backend_url: "http://relay.test".into(),
        connector_id: "d0123456789abcdef".into(),
        token: "TOKEN-ONE".into(),
        pairing: Some(Pairing { group: "group".into(), paired_at: PAIRED_AT.into() }),
        printers,
        ..Settings::default()
    }
}

impl Default for Making {
    fn default() -> Self {
        Self {
            settings: paired(vec![printer(P1, "SERIAL-ONE", "Shop H2S")]),
            folder: Arc::new(Folder::new()),
            held_jobs: false,
            held_sync: None,
            numbers: vec![0.5],
            timing: Timing::default(),
            pictures: false,
            threads: None,
            points: FakePoints::new(|_| Ok(())),
            looked: Arc::new(|_| {}),
            take: None,
            after_update: false,
            whole_report_s: 30.0,
        }
    }
}

pub fn status(state: &str, name: &str) -> Value {
    json!({"gcode_state": state, "subtask_name": name, "mc_percent": 0, "stg_cur": 255, "print_error": 0})
}

/// The route in a word.
fn route(request: &Request) -> &'static str {
    let path = &*request.path;
    ["sync", "pair", "ack", "start", "printer-values"]
        .into_iter()
        .find(|word| path.ends_with(&format!("/{word}")))
        .unwrap_or(if path.starts_with("/printer/download/") { "file" } else { "other" })
}

fn answered(relay: &Mutex<Relay>, request: &Request) -> Result<Answer, NoAnswer> {
    let mut relay = lock(relay);
    let route = route(request);
    let reply = relay.next.get_mut(route).and_then(VecDeque::pop_front);
    if reply.is_none() && relay.down == Some(route) {
        return Err(NoAnswer::NoConnection);
    }
    let reply = reply.unwrap_or_else(|| match route {
        "sync" => Reply::Json(200, relay.sync.clone()),
        "pair" => Reply::Json(404, json!({"error": "not paired"})),
        "start" => Reply::Json(200, json!({"outcome": "start"})),
        "file" => Reply::File(FILE.to_vec()),
        _ => Reply::Json(200, json!({"ok": true})),
    });
    let mut answer = match reply {
        Reply::Failed(no_answer) => return Err(no_answer),
        Reply::Json(status, body) => json_answer(status, &body),
        Reply::File(bytes) => Answer { status: 200, headers: vec![], body: pieces(vec![bytes], None) },
    };
    let abilities = relay.abilities.clone().unwrap_or_else(|| abilities::OURS.join(","));
    answer.headers.push((abilities::HEADER.into(), abilities));
    answer.headers.extend(relay.serves.clone().map(|serves| (SERVED_HEADER.into(), serves)));
    Ok(answer)
}

pub fn world() -> Arc<World> {
    World::made(Making::default())
}

impl World {
    pub fn made(making: Making) -> Arc<Self> {
        let clock = FakeClock::new();
        let relay = Arc::new(Mutex::new(Relay { sync: json!({}), ..Relay::default() }));
        let answers = relay.clone();
        let http = FakeHttp::new(move |request| answered(&answers, request));
        let tell = FakeTell::new(&clock);
        let runners = if making.held_jobs { FakeRunners::held() } else { FakeRunners::at_once() };
        let check = FakeCheck::new(Checked::Applied);
        let machines: Arc<Mutex<BTreeMap<String, Arc<Machine>>>> = Arc::default();
        let chance = FakeChance::new(&making.numbers);
        let home = making.folder.path().to_owned();
        crate::settings_writer::save(&home, &making.settings).unwrap();

        let (made, link_clock, link_chance) = (machines.clone(), clock.clone(), chance.clone());
        let start_printer = move |_, printer: &Printer, tell: Arc<PrinterTell>| {
            let machine = Machine::made();
            lock(&made).insert(printer.printer_serial.clone(), machine.clone());
            let around = printer_link::Around {
                port: machine.port.clone(),
                clock: link_clock.clone(),
                chance: link_chance.clone(),
                tell,
                hears: Arc::new(Unheard),
                whole_report_s: making.whole_report_s,
                printer_wait_s: 600.0,
            };
            Serving { link: PrinterLink::new(around, printer.place(), None, None), looks: None }
        };
        let pictures: Arc<Mutex<Vec<Value>>> = Arc::default();
        let its_loop: Arc<OnceLock<Weak<RunLoop>>> = Arc::default();
        let taken = making.pictures.then(|| {
            let (sent, its_loop) = (pictures.clone(), its_loop.clone());
            CameraPictures::new(camera_pictures::Around {
                clock: clock.clone(),
                tell: tell.clone(),
                runners: runners.clone(),
                home: home.clone(),
                printer: Box::new(move |id| {
                    let run = its_loop.get()?.upgrade()?.run_for(Some(id))?;
                    Some(Held { place: run.link.place(), lamp: run.link.clone() })
                }),
                send: Box::new(move |body, _| {
                    lock(&sent).push(body);
                    Ok(())
                }),
                take: Box::new(|_, clock, _, _| Ok((b"picture".to_vec(), clock.now()))),
            })
        });
        let token = making.settings.token.clone();
        let run_loop = RunLoop::new(Around {
            writer: Arc::new(SettingsWriter::new(&home, making.settings)),
            relay: Arc::new(RelayClient::new(http.clone(), &token, 20.0, 75.0)),
            home,
            clock: clock.clone(),
            stop: clock.stop.clone(),
            chance,
            tell: tell.clone(),
            timing: making.timing,
            runners: making.threads.clone().map_or(runners.clone() as Arc<dyn Runners>, |threads| threads),
            check: check.clone(),
            points: making.points,
            instance: "instance".into(),
            pair: "connector pair".into(),
            start_printer: Box::new(start_printer),
            looked: making.looked,
            planted: Planted::default(),
            held_sync: making.held_sync,
            run_facts: None,
            telemetry: None,
            messages: None,
            pictures: taken,
            update: making.take.map(|take| UpdateWhenIdle::new(updating::around(&take, &clock, &tell))),
            after_update: making.after_update,
        });
        its_loop.set(Arc::downgrade(&run_loop)).unwrap();
        let world = Arc::new(Self {
            folder: making.folder,
            clock,
            http,
            relay,
            tell,
            runners,

            machines,
            run_loop,
            pictures,
            then: Mutex::default(),
        });
        let (me, on_threads): (Weak<Self>, _) = (Arc::downgrade(&world), making.threads.is_some());
        world.clock.in_sleep(move |_| {
            if let Some(world) = me.upgrade().filter(|_| !on_threads) {
                world.meanwhile();
            }
        });
        world.connect();
        world
    }

    /// Every printer is connected and gives its status.
    pub fn connect(&self) {
        self.run_loop.connect();
        for machine in self.all_machines() {
            machine.port.says(PrinterEvent::Connected { tls_version: None });
        }
        self.reports();
    }

    fn all_machines(&self) -> Vec<Arc<Machine>> {
        lock(&self.machines).values().cloned().collect()
    }

    pub fn machine(&self) -> Arc<Machine> {
        self.machine_of("SERIAL-ONE")
    }

    pub fn machine_of(&self, serial: &str) -> Arc<Machine> {
        lock(&self.machines)[serial].clone()
    }

    fn reports(&self) {
        for machine in self.all_machines() {
            machine.answers();
            let status = lock(&machine.status).clone();
            match status {
                // A Prusa's: each a whole message.
                Some(Value::Array(messages)) => messages.iter().for_each(|said| machine.port.reports(said)),
                Some(status) => machine.port.reports(&json!({ "print": status })),
                None => {}
            }
        }
    }

    /// What goes on while a job waits.
    fn meanwhile(&self) {
        let now = self.clock.now();
        let due: Vec<_> = lock(&self.then).extract_if(.., |(at, _)| *at <= now).collect();
        due.into_iter().for_each(|(_, act)| act(self));
        self.reports();
        self.run_loop.tick();
    }

    /// Do this in the first wait `seconds` from now or later.
    pub fn after(&self, seconds: f64, act: impl FnOnce(&World) + Send + 'static) {
        lock(&self.then).push((self.clock.now() + seconds, Box::new(act)));
    }

    /// `seconds` go by, the printers report, and a pass is made.
    pub fn tick(&self, seconds: f64) {
        self.clock.advance(seconds);
        self.reports();
        self.run_loop.tick();
    }

    pub fn answer(&self, sync: Value) {
        lock(&self.relay).sync = sync;
    }

    pub fn next(&self, route: &'static str, reply: Reply) {
        lock(&self.relay).next.entry(route).or_default().push_back(reply);
    }

    pub fn down(&self, route: Option<&'static str>) {
        lock(&self.relay).down = route;
    }

    /// The bodies sent to that route.
    pub fn sent(&self, to: &str) -> Vec<Value> {
        let asked = self.http.asked().into_iter().filter(|request| route(request) == to);
        asked.map(|request| request.body.unwrap_or_default()).collect()
    }

    pub fn synced(&self) -> Value {
        self.sent("sync").pop().unwrap()
    }

    pub fn acks(&self) -> Vec<Value> {
        self.sent("ack")
    }

    /// The code of the only acknowledgement so far.
    pub fn code(&self) -> String {
        let [ack] = &self.acks()[..] else { panic!("{:?}", self.acks()) };
        ack["code"].as_str().unwrap_or("ok").into()
    }

    pub fn starts(&self) -> usize {
        let is_start = |command: &Command| matches!(command, Command::Start { .. });
        self.all_machines()
            .iter()
            .map(|machine| machine.port.sent().iter().filter(|c| is_start(c)).count())
            .sum()
    }

    pub fn home(&self) -> PathBuf {
        self.folder.path().to_owned()
    }

    pub fn saved(&self) -> Settings {
        crate::settings::read(self.folder.path()).unwrap()
    }

    pub fn run(&self) -> Arc<PrinterRun> {
        self.run_loop.runs()[0].clone()
    }

    pub fn said(&self, part: &str) -> usize {
        self.tell.screen().iter().filter(|line| line.contains(part)).count()
    }
}

impl Machine {
    fn made() -> Arc<Self> {
        let machine = Arc::new(Self {
            port: FakePort::new(),
            status: Mutex::new(Some(status("IDLE", ""))),
            whole: Mutex::default(),
            answered: Mutex::default(),
            on_start: Mutex::new(Box::new(|_| Sent::Left)),
        });
        let me = Arc::downgrade(&machine);
        machine.port.on_send(move |command| match (command, me.upgrade()) {
            (Command::Start { name, .. }, Some(machine)) => {
                // It prints what it is told to, unless the test says otherwise.
                let sent = lock(&machine.on_start)(name);
                if sent == Sent::Left {
                    machine.shows("RUNNING", name);
                }
                sent
            }
            _ => Sent::Left,
        });
        machine
    }

    /// How often it was asked for its whole report.
    pub fn asks(&self) -> usize {
        self.port.asked().iter().filter(|asked| **asked == Asked::Report).count()
    }

    fn answers(&self) {
        let asks = self.asks();
        let unanswered = std::mem::replace(&mut *lock(&self.answered), asks) < asks;
        if let Some(whole) = lock(&self.whole).clone().filter(|_| unanswered) {
            self.port.reports(&json!({ "print": whole }));
        }
    }

    pub fn shows(&self, state: &str, name: &str) {
        *lock(&self.status) = Some(status(state, name));
    }

    pub fn is_quiet(&self) {
        *lock(&self.status) = None;
    }
}

pub fn job(id: &str) -> Value {
    json!({"id": id, "filename": "bracket.gcode.3mf", "size": FILE.len(), "printer": P1,
           "download_path": "/printer/download/made-up"})
}

pub fn jobs(of: &[Value]) -> Value {
    json!({ "jobs": of })
}
