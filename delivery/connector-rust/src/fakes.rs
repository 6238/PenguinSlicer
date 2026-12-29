//! One stand-in for each interface of `ports.rs`, for tests. None waits, and none reaches the
//! network, a real clock or a thread. Each does what is simplest and works; a test replaces a part
//! by a function of its own, which is called with no lock of the fake's held, so it may run a pass
//! of the main loop inside, as the harness does.

use std::collections::{BTreeMap, VecDeque};
use std::io;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use serde_json::Value;

use crate::ports::*;
use crate::python_json;

/// A test that failed elsewhere leaves its lock usable.
fn held<T>(lock: &Mutex<T>) -> MutexGuard<'_, T> {
    lock.lock().unwrap_or_else(PoisonError::into_inner)
}

type Shared<F> = Mutex<Arc<F>>;

/// The function of now, with the lock let go.
fn current<F: ?Sized>(function: &Shared<F>) -> Arc<F> {
    held(function).clone()
}

/// A folder of the test's own, gone with it.
pub struct Folder(PathBuf);

impl Default for Folder {
    fn default() -> Self {
        static MADE: AtomicU64 = AtomicU64::new(0);
        let number = MADE.fetch_add(1, Ordering::Relaxed);
        let name = format!("connector-test-{}-{number}", std::process::id());
        let path = std::env::temp_dir().join(name);
        std::fs::create_dir(&path).unwrap();
        Self(path)
    }
}

impl Folder {
    pub fn new() -> Self {
        Self::default()
    }

    pub fn path(&self) -> &Path {
        &self.0
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

// -- time -------------------------------------------------------------------------------------

/// Far more steps than a test takes. Past it the code under test waits for ever.
const MOST_STEPS: u32 = 1_000_000;

/// A clock that only a test, or a wait, moves.
pub struct FakeClock {
    /// (now, wall, steps)
    time: Mutex<(f64, f64, u32)>,
    /// How far `counting` is ahead of `now`.
    asleep: Mutex<f64>,
    pub stop: Stop,
    slept: Mutex<Vec<f64>>,
    in_sleep: Shared<dyn Fn(f64) + Send + Sync>,
}

impl FakeClock {
    pub fn new() -> Arc<Self> {
        Arc::new(Self {
            time: Mutex::new((1000.0, 1_766_500_000.0, 0)),
            asleep: Mutex::default(),
            stop: Stop::default(),
            slept: Mutex::default(),
            in_sleep: Mutex::new(Arc::new(|_| {})),
        })
    }

    pub fn advance(&self, seconds: f64) {
        let mut time = held(&self.time);
        assert!(seconds >= 0.0 && time.2 < MOST_STEPS, "a wait with no end, or one backwards: {seconds}");
        *time = (time.0 + seconds, time.1 + seconds, time.2 + 1);
    }

    /// Set the computer's own clock, which `now` does not follow.
    pub fn set_wall(&self, wall: f64) {
        held(&self.time).1 = wall;
    }

    /// The computer sleeps, and these of its clocks go on in it: `now`, `counting`, the wall clock.
    pub fn computer_sleeps(&self, seconds: f64, (now, counting, wall): (bool, bool, bool)) {
        let mut time = held(&self.time);
        time.0 += if now { seconds } else { 0.0 };
        time.1 += if wall { seconds } else { -seconds };
        *held(&self.asleep) += if counting && !now { seconds } else { 0.0 };
    }

    /// Do this in each `sleep` and `pause`, before the time moves on.
    pub fn in_sleep(&self, act: impl Fn(f64) + Send + Sync + 'static) {
        *held(&self.in_sleep) = Arc::new(act);
    }

    /// Every wait so far.
    pub fn slept(&self) -> Vec<f64> {
        held(&self.slept).clone()
    }
}

impl Clock for FakeClock {
    fn now(&self) -> f64 {
        held(&self.time).0
    }

    fn wall(&self) -> f64 {
        held(&self.time).1
    }

    fn counting(&self) -> f64 {
        self.now() + *held(&self.asleep)
    }

    fn sleep(&self, seconds: f64) {
        if !self.stop.asked() {
            self.pause(seconds);
        }
    }

    fn pause(&self, seconds: f64) {
        held(&self.slept).push(seconds);
        current(&self.in_sleep)(seconds);
        self.advance(seconds.max(0.0));
    }
}

// -- PenguinSlicer ----------------------------------------------------------------------------

type Answers = dyn Fn(&Request) -> Result<Answer, NoAnswer> + Send + Sync;

/// PenguinSlicer as a function of the request.
pub struct FakeHttp {
    answers: Shared<Answers>,
    asked: Mutex<Vec<Request>>,
}

impl FakeHttp {
    pub fn new(answers: impl Fn(&Request) -> Result<Answer, NoAnswer> + Send + Sync + 'static) -> Arc<Self> {
        Arc::new(Self { answers: Mutex::new(Arc::new(answers)), asked: Mutex::default() })
    }

    pub fn answers(&self, answers: impl Fn(&Request) -> Result<Answer, NoAnswer> + Send + Sync + 'static) {
        *held(&self.answers) = Arc::new(answers);
    }

    /// Every request so far.
    pub fn asked(&self) -> Vec<Request> {
        held(&self.asked).clone()
    }
}

impl Http for FakeHttp {
    fn send(&self, request: &Request) -> Result<Answer, NoAnswer> {
        held(&self.asked).push(request.clone());
        current(&self.answers)(request)
    }
}

/// An answer of JSON.
pub fn json_answer(status: u16, body: &Value) -> Answer {
    let headers = vec![("Content-Type".to_owned(), "application/json".to_owned())];
    Answer { status, headers, body: pieces(vec![python_json::text(body).into()], None) }
}

/// A body of these pieces, which breaks after them when `broken` says how.
pub fn pieces(pieces: Vec<Vec<u8>>, broken: Option<NoAnswer>) -> Body {
    Box::new(pieces.into_iter().map(Ok).chain(broken.map(Err)))
}

// -- the printer ------------------------------------------------------------------------------

type Uploads = dyn Fn(&Upload, &Watching) -> Uploaded + Send + Sync;
type Sends = dyn Fn(&Command) -> Sent + Send + Sync;
type Deletes = dyn Fn(&str) -> (Removal, String) + Send + Sync;

/// A printer's connections: what is sent is kept, and the test says the events.
pub struct FakePort {
    hear: Mutex<Option<Hear>>,
    asked: Mutex<Vec<Asked>>,
    /// The files on the printer, by folder and name.
    pub files: Mutex<BTreeMap<String, Vec<u8>>>,
    uploads: Mutex<Option<Arc<Uploads>>>,
    deletes: Mutex<Option<Arc<Deletes>>>,
    sends: Mutex<Option<Arc<Sends>>>,
}

/// What a `FakePort` was asked, in order.
#[derive(Clone, Debug, PartialEq)]
pub enum Asked {
    Connect(Place),
    Disconnect,
    Report,
    Model,
    Upload(String),
    Delete(String),
    Send(Command),
}

impl FakePort {
    pub fn new() -> Arc<Self> {
        Arc::new(Self {
            hear: Mutex::default(),
            asked: Mutex::default(),
            files: Mutex::default(),
            uploads: Mutex::default(),
            deletes: Mutex::default(),
            sends: Mutex::default(),
        })
    }

    /// The connection says this. Nobody hears it before `connect` and after `disconnect`.
    pub fn says(&self, event: PrinterEvent) {
        let hear = held(&self.hear).clone();
        if let Some(hear) = hear {
            hear(event);
        }
    }

    /// Connected, and this message of the printer's.
    pub fn reports(&self, message: &Value) {
        self.says(PrinterEvent::Message(python_json::text(message).into()));
    }

    /// Everything asked so far.
    pub fn asked(&self) -> Vec<Asked> {
        held(&self.asked).clone()
    }

    /// The commands alone.
    pub fn sent(&self) -> Vec<Command> {
        let of = |asked| if let Asked::Send(command) = asked { Some(command) } else { None };
        self.asked().into_iter().filter_map(of).collect()
    }

    pub fn on_upload(&self, upload: impl Fn(&Upload, &Watching) -> Uploaded + Send + Sync + 'static) {
        *held(&self.uploads) = Some(Arc::new(upload));
    }

    /// Given the folder and the name as one.
    pub fn on_delete(&self, delete: impl Fn(&str) -> (Removal, String) + Send + Sync + 'static) {
        *held(&self.deletes) = Some(Arc::new(delete));
    }

    pub fn on_send(&self, send: impl Fn(&Command) -> Sent + Send + Sync + 'static) {
        *held(&self.sends) = Some(Arc::new(send));
    }

    fn note(&self, asked: Asked) {
        held(&self.asked).push(asked);
    }

    fn take(&self, upload: &Upload, watching: &Watching, place: String) -> Result<String, UploadError> {
        let failed = |sentence: String| UploadError::Failed { sentence, detail: String::new() };
        let bytes = std::fs::read(upload.file).map_err(|error| failed(error.to_string()))?;
        let total = bytes.len() as u64;
        (watching.progress)(total / 2, total);
        if (watching.cancelled)() {
            return Err(UploadError::Cancelled);
        }
        (watching.progress)(total, total);
        held(&self.files).insert(place, bytes);
        Ok(format!("the printer has all {total} bytes"))
    }
}

impl PrinterPort for FakePort {
    fn connect(&self, place: &Place, hear: Hear) {
        self.note(Asked::Connect(place.clone()));
        *held(&self.hear) = Some(hear);
    }

    fn disconnect(&self) {
        self.note(Asked::Disconnect);
        *held(&self.hear) = None;
    }

    fn ask_report(&self) {
        self.note(Asked::Report);
    }

    fn ask_model(&self) {
        self.note(Asked::Model);
    }

    fn upload(&self, upload: &Upload, watching: &Watching) -> Uploaded {
        let place = format!("{}{}", upload.folder, upload.name);
        self.note(Asked::Upload(place.clone()));
        let own = held(&self.uploads).clone();
        match own {
            Some(own) => own(upload, watching),
            None => {
                let outcome = self.take(upload, watching, place);
                Uploaded { outcome, tls_version: Some("TLSv1.2".into()), listing: None }
            }
        }
    }

    fn delete(&self, folder: &str, name: &str) -> (Removal, String) {
        let place = format!("{folder}{name}");
        self.note(Asked::Delete(place.clone()));
        let own = held(&self.deletes).clone();
        match own {
            Some(own) => own(&place),
            None if held(&self.files).remove(&place).is_some() => {
                (Removal::Removed, "250 Delete operation successful.".into())
            }
            None => (Removal::NotOnPrinter, "550 No such file.".into()),
        }
    }

    fn send(&self, command: &Command) -> Sent {
        self.note(Asked::Send(command.clone()));
        let own = held(&self.sends).clone();
        match own {
            Some(own) => own(command),
            None if held(&self.hear).is_some() => Sent::Left,
            None => Sent::No,
        }
    }
}

/// The check of an addition, which finds what the test says.
pub struct FakeCheck {
    pub finds: Mutex<Checked>,
    pub checked: Mutex<Vec<Place>>,
}

impl FakeCheck {
    pub fn new(finds: Checked) -> Arc<Self> {
        Arc::new(Self { finds: Mutex::new(finds), checked: Mutex::default() })
    }
}

impl CheckPrinter for FakeCheck {
    fn check(&self, place: &Place) -> Checked {
        held(&self.checked).push(place.clone());
        *held(&self.finds)
    }

    /// The serial number is that of the fixture's Prusa.
    fn check_prusa(&self, place: &Place, _: bool) -> PrusaCheck {
        let found = self.check(place);
        let serial = if found == Checked::Applied { "CZPX4720X004XC34242".into() } else { String::new() };
        PrusaCheck { serial, ..PrusaCheck::of(found) }
    }
}

// -- work -------------------------------------------------------------------------------------

/// A runner on the test's own thread: at once, or when the test says.
pub struct FakeRunner {
    at_once: bool,
    waiting: Mutex<VecDeque<Work>>,
    finished: Mutex<bool>,
}

impl FakeRunner {
    pub fn at_once() -> Arc<Self> {
        Self::new(true)
    }

    pub fn held() -> Arc<Self> {
        Self::new(false)
    }

    fn new(at_once: bool) -> Arc<Self> {
        Arc::new(Self { at_once, waiting: Mutex::default(), finished: Mutex::default() })
    }

    /// Do the next piece of work held. False when there is none.
    pub fn release(&self) -> bool {
        let next = held(&self.waiting).pop_front();
        next.map(|work| work()).is_some()
    }
}

impl Runner for FakeRunner {
    fn run(&self, work: Work) {
        assert!(!*held(&self.finished), "work given to a runner that has finished");
        if self.at_once {
            work();
        } else {
            held(&self.waiting).push_back(work);
        }
    }

    fn finish(&self) {
        *held(&self.finished) = true;
        while self.release() {}
    }
}

/// Gives one runner for each name, the same each time.
pub struct FakeRunners {
    at_once: bool,
    made: Mutex<BTreeMap<String, Arc<FakeRunner>>>,
}

impl FakeRunners {
    pub fn at_once() -> Arc<Self> {
        Arc::new(Self { at_once: true, made: Mutex::default() })
    }

    pub fn held() -> Arc<Self> {
        Arc::new(Self { at_once: false, made: Mutex::default() })
    }

    pub fn named(&self, name: &str) -> Arc<FakeRunner> {
        held(&self.made).entry(name.to_owned()).or_insert_with(|| FakeRunner::new(self.at_once)).clone()
    }
}

impl Runners for FakeRunners {
    fn worker(&self, name: &str) -> Arc<dyn Runner> {
        self.named(name)
    }

    fn each_its_own(&self, name: &str) -> Arc<dyn Runner> {
        self.named(name)
    }
}

// -- what is said -----------------------------------------------------------------------------

/// What was told, in order.
#[derive(Clone, Debug, PartialEq)]
pub enum Told {
    Screen(String),
    Note { kind: String, text: String, fields: Fields },
    Error { doing: String, fault: Fault, delivery: Option<String>, said: Option<String> },
    Secret(String),
}

/// Keeps what is told. A lasting condition is timed by `clock`.
pub struct FakeTell {
    clock: Arc<FakeClock>,
    told: Arc<Mutex<Vec<Told>>>,
    lasting: Mutex<BTreeMap<String, Arc<FakeLasting>>>,
}

impl FakeTell {
    pub fn new(clock: &Arc<FakeClock>) -> Arc<Self> {
        Arc::new(Self { clock: clock.clone(), told: Arc::default(), lasting: Mutex::default() })
    }

    pub fn told(&self) -> Vec<Told> {
        held(&self.told).clone()
    }

    /// The lines of the screen.
    pub fn screen(&self) -> Vec<String> {
        let line = |told| if let Told::Screen(line) = told { Some(line) } else { None };
        self.told().into_iter().filter_map(line).collect()
    }

    /// The fields of each note of that kind.
    pub fn noted(&self, wanted: &str) -> Vec<Fields> {
        let of = |told| match told {
            Told::Note { kind, fields, .. } if kind == wanted => Some(fields),
            _ => None,
        };
        self.told().into_iter().filter_map(of).collect()
    }
}

impl Tell for FakeTell {
    fn say(&self, text: &str) {
        held(&self.told).push(Told::Screen(text.to_owned()));
    }

    fn note(&self, kind: &str, text: &str, fields: Fields) {
        held(&self.told).push(Told::Note { kind: kind.to_owned(), text: text.to_owned(), fields });
    }

    fn error(&self, doing: &str, fault: &Fault, delivery: Option<&str>, said: Option<&str>) {
        let (doing, fault) = (doing.to_owned(), fault.clone());
        let [delivery, said] = [delivery, said].map(|text| text.map(str::to_owned));
        held(&self.told).push(Told::Error { doing, fault, delivery, said });
    }

    fn lasting(&self, key: &str, began: &str, ended: Ended) -> Arc<dyn Lasting> {
        let made = || {
            let (clock, told) = (self.clock.clone(), self.told.clone());
            Arc::new(FakeLasting { clock, told, began: began.to_owned(), ended, since: Mutex::default() })
        };
        held(&self.lasting).entry(key.to_owned()).or_insert_with(made).clone()
    }

    fn add_secret(&self, secret: &str) {
        held(&self.told).push(Told::Secret(secret.to_owned()));
    }
}

/// Its first line is said as given, `{since}` and all.
struct FakeLasting {
    clock: Arc<FakeClock>,
    told: Arc<Mutex<Vec<Told>>>,
    began: String,
    ended: Ended,
    since: Mutex<Option<f64>>,
}

impl Lasting for FakeLasting {
    fn begin(&self) -> bool {
        let mut since = held(&self.since);
        if since.is_some() {
            return false;
        }
        *since = Some(self.clock.wall());
        held(&self.told).push(Told::Screen(self.began.clone()));
        true
    }

    fn end(&self) -> Option<f64> {
        let lasted = self.clock.wall() - held(&self.since).take()?;
        held(&self.told).push(Told::Screen((self.ended)(lasted)));
        Some(lasted)
    }
}

// -- the kill points and chance ---------------------------------------------------------------

type Reached = dyn Fn(Point) -> io::Result<()> + Send + Sync;

/// Kill points at which the test does what it likes. An error is a note that cannot be written.
pub struct FakePoints {
    act: Shared<Reached>,
    reached: Mutex<Vec<Point>>,
}

impl FakePoints {
    pub fn new(act: impl Fn(Point) -> io::Result<()> + Send + Sync + 'static) -> Arc<Self> {
        Arc::new(Self { act: Mutex::new(Arc::new(act)), reached: Mutex::default() })
    }

    pub fn reached(&self) -> Vec<Point> {
        held(&self.reached).clone()
    }
}

impl Points for FakePoints {
    fn reached(&self, point: Point, _: &Path) -> io::Result<()> {
        held(&self.reached).push(point);
        current(&self.act)(point)
    }
}

/// Chance the test knows: `numbers` in turn and begun again, codes and ids that count up.
pub struct FakeChance {
    numbers: Vec<f64>,
    /// How many of (`number`, `below`, `code`) were drawn.
    drawn: Mutex<(usize, u64, u32)>,
}

impl FakeChance {
    pub fn new(numbers: &[f64]) -> Arc<Self> {
        Arc::new(Self { numbers: numbers.to_vec(), drawn: Mutex::default() })
    }
}

impl Chance for FakeChance {
    fn number(&self) -> f64 {
        let mut drawn = held(&self.drawn);
        drawn.0 += 1;
        self.numbers[(drawn.0 - 1) % self.numbers.len()]
    }

    fn below(&self, end: u64) -> u64 {
        let mut drawn = held(&self.drawn);
        drawn.1 += 1;
        (drawn.1 - 1) % end
    }

    fn code(&self) -> String {
        let mut drawn = held(&self.drawn);
        drawn.2 += 1;
        // Of a pairing code's own letters, or the code under test would not take it for one.
        format!("CAFE{:04}", drawn.2)
    }
}

#[cfg(test)]
mod tests {
    use std::sync::atomic::AtomicU32;

    use serde_json::json;

    use super::*;

    #[test]
    fn the_clock_moves_by_its_waits_and_a_stop_ends_only_sleep() {
        let clock = FakeClock::new();
        // What the harness does: a pass of the main loop inside a job's wait, which reads the
        // clock and may wait itself.
        let (inner, seen) = (clock.clone(), Arc::new(Mutex::new(Vec::new())));
        let see = seen.clone();
        clock.in_sleep(move |seconds| {
            see.lock().unwrap().push(inner.now());
            if seconds == 2.0 {
                inner.sleep(0.5);
            }
        });
        clock.sleep(2.0);
        assert_eq!((clock.now(), clock.slept()), (1002.5, vec![2.0, 0.5]));
        assert_eq!(*seen.lock().unwrap(), [1000.0, 1000.0]);
        clock.stop.ask();
        clock.sleep(5.0);
        clock.pause(1.0);
        assert_eq!((clock.now(), clock.wall()), (1003.5, 1_766_500_003.5));
        clock.set_wall(7.0);
        assert_eq!((clock.now(), clock.wall()), (1003.5, 7.0));
    }

    #[test]
    fn penguinslicer_answers_by_the_tests_function() {
        let request = |path: &str| Request {
            method: "POST",
            path: path.into(),
            headers: vec![],
            body: Some(json!({"a": [1, 2]})),
            timeout_s: 20.0,
            file: false,
        };
        let http = FakeHttp::new(|request| match request.path.as_str() {
            "/late" => Err(NoAnswer::ReadTimeout),
            _ => Ok(json_answer(200, &json!({"ok": true}))),
        });
        let answer = http.send(&request("/sync")).unwrap();
        assert_eq!((answer.status, answer.header("content-type")), (200, Some("application/json")));
        assert_eq!(answer.body.map(Result::unwrap).collect::<Vec<_>>().concat(), br#"{"ok": true}"#);
        assert_eq!(http.send(&request("/late")).err(), Some(NoAnswer::ReadTimeout));
        assert_eq!(http.asked()[1].body_text().unwrap(), r#"{"a": [1, 2]}"#);

        http.answers(|_| {
            let body = pieces(vec![b"ab".to_vec()], Some(NoAnswer::Reset));
            Ok(Answer { status: 200, headers: vec![], body })
        });
        let body: Vec<_> = http.send(&request("/file")).unwrap().body.collect();
        assert_eq!(body, [Ok(b"ab".to_vec()), Err(NoAnswer::Reset)]);
    }

    #[test]
    fn a_printer_is_heard_while_connected_and_keeps_what_it_is_sent() {
        let (port, heard) = (FakePort::new(), Arc::new(Mutex::new(Vec::new())));
        let (host, serial, access_code) = ("here".into(), "SERIAL".into(), "CODE".into());
        let place = Place { host, serial, access_code, ..Place::default() };
        let stop = Command::Stop { sequence: 1 };
        port.reports(&json!({"early": 1}));
        assert_eq!(port.send(&stop), Sent::No);
        // The hearer asks while it hears, as `PrinterLink` does at each connection.
        let (hears, asks) = (heard.clone(), port.clone());
        port.connect(
            &place,
            Arc::new(move |event| {
                asks.ask_model();
                asks.ask_report();
                hears.lock().unwrap().push(event);
            }),
        );
        port.reports(&json!({"print": {}}));
        assert_eq!(port.send(&stop), Sent::Left);
        port.on_send(|_| Sent::MayHaveLeft("late".into()));
        assert!(port.send(&stop).handed_over());
        port.disconnect();
        port.says(PrinterEvent::Attempting);
        assert_eq!(*heard.lock().unwrap(), [PrinterEvent::Message(br#"{"print": {}}"#.to_vec())]);
        assert_eq!(port.sent(), [stop.clone(), stop.clone(), stop.clone()]);
        let stop = Asked::Send(stop);
        let connect = Asked::Connect(place);
        let all = [stop.clone(), connect, Asked::Model, Asked::Report, stop.clone(), stop, Asked::Disconnect];
        assert_eq!(port.asked(), all);
    }

    #[test]
    fn a_file_goes_to_the_printer_and_away_again() {
        let port = FakePort::new();
        let file = Path::new(env!("CARGO_MANIFEST_DIR")).join("Cargo.toml");
        let upload = Upload { file: &file, name: "a.3mf", folder: "sdcard/" };
        let sent = Mutex::new(Vec::new());
        let progress = |done, total| sent.lock().unwrap().push((done, total));
        let ended = port.upload(&upload, &Watching { progress: &progress, cancelled: &|| true });
        assert_eq!((ended.outcome, port.files.lock().unwrap().len()), (Err(UploadError::Cancelled), 0));
        let done = port.upload(&upload, &Watching { progress: &progress, cancelled: &|| false });
        let total = std::fs::metadata(&file).unwrap().len();
        assert_eq!(done.outcome, Ok(format!("the printer has all {total} bytes")));
        assert_eq!(sent.lock().unwrap().last(), Some(&(total, total)));
        assert_eq!(port.delete("sdcard/", "a.3mf").0, Removal::Removed);
        assert_eq!(port.delete("sdcard/", "a.3mf").0, Removal::NotOnPrinter);
        port.on_delete(|_| (Removal::Unconfirmed, "no answer".into()));
        port.on_upload(|_, _| Uploaded { outcome: Ok("mine".into()), tls_version: None, listing: None });
        assert_eq!(port.delete("", "b").0, Removal::Unconfirmed);
        let own = port.upload(&upload, &Watching { progress: &progress, cancelled: &|| false });
        assert_eq!(own.outcome, Ok("mine".into()));
    }

    #[test]
    fn a_check_finds_what_the_test_says() {
        let check = FakeCheck::new(Checked::Rejected);
        let (host, serial, access_code) = ("here".into(), "SERIAL".into(), "CODE".into());
        let place = Place { host, serial, access_code, ..Place::default() };
        assert_eq!(check.check(&place), Checked::Rejected);
        *check.finds.lock().unwrap() = Checked::Applied;
        assert_eq!((check.check(&place), check.checked.lock().unwrap().len()), (Checked::Applied, 2));
    }

    #[test]
    fn work_runs_at_once_or_when_released() {
        let count = Arc::new(AtomicU32::new(0));
        let work = || -> Work {
            let count = count.clone();
            Box::new(move || {
                count.fetch_add(1, Ordering::SeqCst);
            })
        };
        FakeRunners::at_once().worker("jobs").run(work());
        assert_eq!(count.load(Ordering::SeqCst), 1);
        let runners = FakeRunners::held();
        for _ in 0..3 {
            runners.each_its_own("checks").run(work());
        }
        assert_eq!(count.load(Ordering::SeqCst), 1);
        assert!(runners.named("checks").release() && !runners.named("jobs").release());
        assert_eq!(count.load(Ordering::SeqCst), 2);
        runners.named("checks").finish();
        assert_eq!(count.load(Ordering::SeqCst), 4);
    }

    #[test]
    fn what_is_told_is_kept_and_a_lasting_condition_is_said_twice() {
        let clock = FakeClock::new();
        let tell = FakeTell::new(&clock);
        let fault = Fault { kind: "Panic".into(), message: "m".into(), place: None };
        tell.note("paired", "text", Fields::from_iter([("a".to_owned(), json!(1))]));
        tell.error("syncing", &fault, Some("j1"), None);
        tell.add_secret("CODE");
        let lasting =
            || tell.lasting("server", "silent", Box::new(|seconds| format!("back after {seconds}")));
        assert_eq!((lasting().end(), lasting().begin(), lasting().begin()), (None, true, false));
        clock.advance(40.0);
        assert_eq!(lasting().end(), Some(40.0));
        tell.say("bye");
        assert_eq!(tell.screen(), ["silent", "back after 40", "bye"]);
        assert_eq!(tell.noted("paired"), [Fields::from_iter([("a".to_owned(), json!(1))])]);
        let error = Told::Error { doing: "syncing".into(), fault, delivery: Some("j1".into()), said: None };
        assert_eq!(tell.told()[1..3], [error, Told::Secret("CODE".into())]);
    }

    #[test]
    fn a_kill_point_may_refuse_the_note() {
        let points = FakePoints::new(|point| match point {
            Point::Noted => Err(io::Error::other("the disk is full")),
            _ => Ok(()),
        });
        let at = |point| Points::reached(&*points, point, Path::new("start.json")).is_ok();
        assert_eq!(Point::ALL.map(at), [true, false, true, true]);
        assert_eq!(points.reached(), Point::ALL);
    }

    #[test]
    fn chance_is_known() {
        let chance = FakeChance::new(&[0.0, 1.0]);
        assert_eq!([(); 3].map(|()| chance.number()), [0.0, 1.0, 0.0]);
        assert_eq!([(); 3].map(|()| chance.below(2)), [0, 1, 0]);
        assert_eq!([chance.code(), chance.code()], ["CAFE0001", "CAFE0002"]);
        assert_ne!(chance.hex16(), chance.hex16());
    }
}
