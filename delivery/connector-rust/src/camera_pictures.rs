//! The camera pictures PenguinSlicer asks for (contracts/connector-relay.md, "A camera picture"):
//! each ask of a sync's answer taken once, on a thread of its printer's own, and answered with a
//! request of its own.
//!
//! On the run loop's thread are only `asked`, `tick` and `forget`, which wait for nothing, so no
//! sync, print or print stop waits for a picture, and a fault here ends in an answer and a line of
//! the log file. What is sent to the printer is the light's command (`chamber_light.rs`), and what
//! is read is its camera (`camera_reader.rs`). A picture is never written to disk or to a line.

use std::collections::{BTreeMap, BTreeSet, VecDeque};
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::path::PathBuf;
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError};

use base64::prelude::{BASE64_STANDARD, Engine};
use serde_json::{Value, json};

use crate::camera_reader::{Camera, Cancel, NoPicture};
use crate::chamber_light::{self, ChamberLight, Lamp, Lit};
use crate::limits::limit;
use crate::ports::{Clock, Fields, Place, Runners, Tell};
use crate::printer_values::{CAMERA_FORM, PICTURE_WAIT_S};
use crate::system::said;

/// How often in all an answer that did not get through is sent, and the wait between.
const SENDS: u32 = 3;
const SEND_AGAIN_S: f64 = 2.0;
const SEND_LIMIT_S: f64 = 30.0;
const SEND_LIMIT_STOPPING_S: f64 = 3.0;
/// How long a debt of the light waits before it is tried again.
const PUT_BACK_AGAIN_S: f64 = 30.0;
/// The most a stop waits for the lights to be put back.
const STOP_WAIT_S: f64 = 12.0;
/// The asks remembered, so that one named again by the next sync is not taken twice.
const MOST_SEEN: usize = 200;
/// The longest path an ask may name, after its first `/`.
const MOST_PATH: usize = 100;

/// One ask, as a sync's answer names it.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Ask {
    pub picture: String,
    pub printer: String,
    pub form: String,
    pub port: u16,
    pub path: String,
}

/// A printer held here.
pub struct Held {
    pub place: Place,
    pub lamp: Arc<dyn Lamp>,
}

type Printer = dyn Fn(&str) -> Option<Held> + Send + Sync;
type SendBody = dyn Fn(Value, f64) -> Result<(), String> + Send + Sync;
type Take = dyn Fn(&Camera, &dyn Clock, f64, &Cancel) -> Result<(Vec<u8>, f64), NoPicture> + Send + Sync;

/// What the pictures are taken with.
pub struct Around {
    pub clock: Arc<dyn Clock>,
    pub tell: Arc<dyn Tell>,
    pub runners: Arc<dyn Runners>,
    /// The connector's home, where the lights' notes are.
    pub home: PathBuf,
    /// The printer of that id as it is held now.
    pub printer: Box<Printer>,
    /// Send an answer's body within so many seconds. An error, in a word, is worth another try. An
    /// answer PenguinSlicer will never take is none, nor is one that removes the connector:
    /// the run loop's own sync acts on that.
    pub send: Box<SendBody>,
    /// `camera_reader::take`.
    pub take: Box<Take>,
}

/// An ask and when it was heard, or only a look at the light owed.
type Item = Option<(Ask, f64)>;

#[derive(Default)]
struct State {
    stopping: bool,
    seen: VecDeque<String>,
    /// What waits for each printer that has a thread.
    work: BTreeMap<String, VecDeque<Item>>,
    lights: BTreeMap<String, Arc<Mutex<ChamberLight>>>,
    reading: BTreeMap<String, Arc<Cancel>>,
    /// When each printer's debt was last tried.
    tried: BTreeMap<String, f64>,
    owing: BTreeSet<String>,
}

struct Inner {
    around: Around,
    state: Mutex<State>,
    /// A printer's thread ended.
    ended: Condvar,
}

pub struct CameraPictures(Arc<Inner>);

impl CameraPictures {
    pub fn new(around: Around) -> Self {
        let state = State { owing: chamber_light::owed_notes(&around.home), ..State::default() };
        Self(Arc::new(Inner { around, state: Mutex::new(state), ended: Condvar::new() }))
    }

    /// The asks of a sync's answer, each taken once.
    pub fn asked(&self, asks: &[Ask]) {
        for ask in asks {
            {
                let mut state = self.0.state();
                if state.stopping || state.seen.contains(&ask.picture) {
                    continue;
                }
                if state.seen.len() == MOST_SEEN {
                    state.seen.pop_front();
                }
                state.seen.push_back(ask.picture.clone());
            }
            self.hand_over(&ask.printer, Some((ask.clone(), self.0.around.clock.now())));
        }
    }

    /// A light left on by an earlier picture, or an earlier run, is put back once its printer
    /// answers again.
    pub fn tick(&self) {
        let owing = self.0.state().owing.clone();
        let now = self.0.around.clock.now();
        for printer in owing {
            let tried = self.0.state().tried.get(&printer).copied();
            if tried.is_some_and(|at| now - at < PUT_BACK_AGAIN_S) {
                continue;
            }
            let held = (self.0.around.printer)(&printer);
            if held.is_some_and(|held| held.lamp.report().is_some()) {
                self.0.state().tried.insert(printer.clone(), now);
                self.hand_over(&printer, None);
            }
        }
    }

    /// No picture is being taken and no light put back. A light still owed to a printer that is away is in
    /// its note, for the next start too.
    pub fn is_idle(&self) -> bool {
        self.0.state().work.is_empty()
    }

    /// The printer is no longer held here.
    pub fn forget(&self, printer: &str) {
        let mut state = self.0.state();
        state.owing.remove(printer);
        state.lights.remove(printer);
        chamber_light::forget(&self.0.around.home, printer);
    }

    fn hand_over(&self, printer: &str, item: Item) {
        if let Some(waiting) = self.0.state().work.get_mut(printer) {
            waiting.push_back(item);
            return;
        }
        // Only the run loop's thread hands over, so nobody else begins one meanwhile.
        self.0.state().work.insert(printer.to_owned(), VecDeque::from([item]));
        let (inner, own) = (self.0.clone(), printer.to_owned());
        let runner = self.0.around.runners.each_its_own(&format!("camera-{printer}"));
        runner.run(Box::new(move || inner.work(&own)));
    }

    /// The printer connector stops: a reading in hand ends and the lights are put back, before the
    /// connections to the printers end. What a printer does not confirm in time stays in the
    /// note, for the next start.
    pub fn stop(&self) {
        let mut state = self.0.state();
        state.stopping = true;
        state.reading.values().for_each(|reading| reading.ask());
        let ended =
            self.0.ended.wait_timeout_while(state, limit(STOP_WAIT_S), |state| !state.work.is_empty());
        drop(ended.unwrap_or_else(PoisonError::into_inner));
    }
}

/// Fields of a line, from an object.
fn fields(object: Value) -> Fields {
    if let Value::Object(fields) = object { fields } else { Fields::new() }
}

/// On a printer's own thread.
impl Inner {
    fn state(&self) -> MutexGuard<'_, State> {
        self.state.lock().unwrap_or_else(PoisonError::into_inner)
    }

    fn work(&self, printer: &str) {
        loop {
            let item = {
                let mut state = self.state();
                match state.work.get_mut(printer).and_then(VecDeque::pop_front) {
                    Some(item) => item,
                    None => {
                        state.work.remove(printer);
                        self.ended.notify_all();
                        return;
                    }
                }
            };
            if let Some((ask, heard_at)) = item {
                self.caught(printer, || self.one(&ask, heard_at));
            }
            self.caught(printer, || self.put_back(printer));
        }
    }

    /// A fault goes no further than this, or the light would stay on.
    fn caught(&self, printer: &str, step: impl FnOnce()) {
        if let Err(panic) = catch_unwind(AssertUnwindSafe(step)) {
            let text = format!("a camera picture or its light failed: {}", said(&*panic));
            self.around.tell.note("picture_fault", &text, fields(json!({"printer": printer})));
        }
    }

    fn light(&self, printer: &str) -> Arc<Mutex<ChamberLight>> {
        let new = || {
            let light = ChamberLight::new(&self.around.home, printer, self.around.clock.clone());
            Arc::new(Mutex::new(light))
        };
        let light = self.state().lights.entry(printer.to_owned()).or_insert_with(new).clone();
        // Before a new debt would renew an old one.
        if light.lock().unwrap_or_else(PoisonError::into_inner).gave_up() {
            let text = "the light PenguinSlicer turned on for a camera picture could not be put back in \
                        time; it is left as it is";
            self.around.tell.note("light_left_on", text, fields(json!({"printer": printer})));
        }
        light
    }

    fn put_back(&self, printer: &str) {
        let Some(held) = (self.around.printer)(printer) else { return };
        let light = self.light(printer);
        let mut light = light.lock().unwrap_or_else(PoisonError::into_inner);
        if light.owes() {
            self.state().owing.insert(printer.to_owned());
        }
        if light.put_back(&*held.lamp) {
            self.state().owing.remove(printer);
        } else {
            self.state().tried.insert(printer.to_owned(), self.around.clock.now());
            let text = "the printer did not confirm that its light is off again; it is tried again";
            self.around.tell.note("light_not_put_back", text, fields(json!({"printer": printer})));
        }
    }

    /// One ask, from the light to the answer.
    fn one(&self, ask: &Ask, heard_at: f64) {
        let (began, mut lit) = (self.around.clock.now(), Lit::AsItWas);
        let mut fault = None;
        let taken = catch_unwind(AssertUnwindSafe(|| self.take(ask, &mut lit))).unwrap_or_else(|panic| {
            fault = Some(said(&*panic));
            Err(NoPicture { reason: "fault", detail: "a fault in the printer connector".into() })
        });
        self.state().reading.remove(&ask.printer);
        self.begin_to_put_back(&ask.printer);
        let mut body = json!({"picture": ask.picture, "printer": ask.printer, "light": lit.word()});
        let took_ms = ((self.around.clock.now() - began) * 1000.0).round() as u64;
        let mut line = body.clone();
        line["took_ms"] = took_ms.into();
        let (kind, words) = match taken {
            Ok((picture, came_at)) => {
                body["format"] = "h264".into();
                body["taken_s"] = (((came_at - heard_at).max(0.0) * 1000.0).round() / 1000.0).into();
                body["data"] = BASE64_STANDARD.encode(&picture).into();
                line["bytes"] = picture.len().into();
                ("picture_taken", "taken".to_owned())
            }
            Err(NoPicture { reason, detail }) => {
                body["failed"] = reason.into();
                body["detail"] = detail.as_str().into();
                line["reason"] = reason.into();
                line["detail"] = detail.as_str().into();
                ("picture_not_taken", format!("not taken: {reason}, {}", fault.unwrap_or(detail)))
            }
        };
        let text = format!("camera picture {}: {words}", ask.picture);
        self.around.tell.note(kind, &text, fields(line));
        self.answer(&ask.printer, body);
    }

    fn take(&self, ask: &Ask, lit: &mut Lit) -> Result<(Vec<u8>, f64), NoPicture> {
        let no = |reason, detail: &str| Err(NoPicture { reason, detail: detail.to_owned() });
        if self.state().stopping {
            return no("stopped", "the printer connector is stopping");
        }
        let Some(held) = (self.around.printer)(&ask.printer) else {
            return no("not_held", "this printer is not held here");
        };
        if ask.form != CAMERA_FORM || !is_path(&ask.path) {
            return no(
                "unknown_format",
                "the ask names a camera of a form this printer connector does not know",
            );
        }
        *lit = self.light(&ask.printer).lock().unwrap_or_else(PoisonError::into_inner).turn_on(&*held.lamp);
        let cancel = Arc::new(Cancel::default());
        {
            let mut state = self.state();
            state.reading.insert(ask.printer.clone(), cancel.clone());
            if state.stopping {
                cancel.ask();
            }
        }
        let camera = Camera {
            host: &held.place.host,
            port: ask.port,
            path: &ask.path,
            serial: &held.place.serial,
            access_code: &held.place.access_code,
        };
        (self.around.take)(&camera, &*self.around.clock, PICTURE_WAIT_S, &cancel)
    }

    fn begin_to_put_back(&self, printer: &str) {
        let light = self.state().lights.get(printer).cloned();
        if let (Some(light), Some(held)) = (light, (self.around.printer)(printer)) {
            light.lock().unwrap_or_else(PoisonError::into_inner).begin_to_put_back(&*held.lamp);
        }
    }

    fn answer(&self, printer: &str, body: Value) {
        for sends_left in (0..SENDS).rev() {
            let stopping = self.state().stopping;
            let limit_s = if stopping { SEND_LIMIT_STOPPING_S } else { SEND_LIMIT_S };
            let Err(why) = (self.around.send)(body.clone(), limit_s) else { return };
            if sends_left == 0 || self.state().stopping {
                let text = format!("a camera picture could not be sent to PenguinSlicer ({why})");
                self.around.tell.note("picture_not_sent", &text, fields(json!({"printer": printer})));
                return;
            }
            self.around.clock.pause(SEND_AGAIN_S);
        }
    }
}

/// What an ask's path may hold, since it goes into a request.
fn is_path(path: &str) -> bool {
    let allowed = |byte: u8| byte.is_ascii_alphanumeric() || b"_./-".contains(&byte);
    path.strip_prefix('/').is_some_and(|rest| rest.len() <= MOST_PATH && rest.bytes().all(allowed))
}

#[cfg(test)]
mod tests {
    use std::sync::mpsc::channel;

    use super::*;
    use crate::chamber_light::tests::{FakeLamp, Home, OFF, ON, PRINTER};
    use crate::fakes::{FakeClock, FakeRunners, FakeTell, Told};
    use crate::ports::Ports;
    use crate::printer_values::{LIGHT_TRIES, LIGHTS};
    use crate::system::Threads;

    const OTHER: &str = "p00000000000000b2";
    /// The moment on the test's clock of the wall.
    const NOW: f64 = 1_766_500_000.0;

    type Lights = [Option<&'static str>; 2];
    type Kept<T> = Arc<Mutex<Vec<T>>>;
    type Read = dyn Fn(&Cancel) -> Result<(), NoPicture> + Send + Sync;

    struct Bench {
        clock: Arc<FakeClock>,
        lamp: Arc<FakeLamp>,
        tell: Arc<FakeTell>,
        home: Home,
        /// Each body, the lights when it was sent, and its limit.
        sent: Kept<(Value, Lights, f64)>,
        /// What each send is answered, then yes.
        refused: Arc<Mutex<VecDeque<String>>>,
        /// Each camera opened, and the lights then.
        opened: Kept<(String, Lights)>,
        read: Arc<Mutex<Arc<Read>>>,
        pictures: CameraPictures,
    }

    fn bench_with(home: Home, runners: Arc<dyn Runners>) -> Bench {
        let clock = FakeClock::new();
        let (lamp, tell) = (FakeLamp::new(&clock), FakeTell::new(&clock));
        let (sent, refused, opened) =
            (Arc::default(), Arc::<Mutex<VecDeque<String>>>::default(), Arc::default());
        let read: Arc<Mutex<Arc<Read>>> = Arc::new(Mutex::new(Arc::new(|_: &Cancel| Ok(()))));
        let send = {
            let (sent, refused, lamp): (Kept<_>, _, _) = (Arc::clone(&sent), refused.clone(), lamp.clone());
            move |body, limit_s| {
                sent.lock().unwrap().push((body, lamp.modes(), limit_s));
                refused.lock().unwrap().pop_front().map_or(Ok(()), Err)
            }
        };
        let take = {
            let (opened, read, lamp): (Kept<_>, _, _) = (Arc::clone(&opened), read.clone(), lamp.clone());
            move |camera: &Camera, clock: &dyn Clock, _: f64, cancel: &Cancel| {
                let address = format!("{}:{}{}", camera.host, camera.port, camera.path);
                opened.lock().unwrap().push((address, lamp.modes()));
                let read = read.lock().unwrap().clone();
                read(cancel).map(|()| (b"picture".to_vec(), clock.now()))
            }
        };
        let held = lamp.clone();
        let printer = move |id: &str| {
            let ports = Ports::default();
            let place = Place {
                host: "127.0.0.1".into(),
                ports,
                serial: "S1".into(),
                access_code: "73915820".into(),
                username: None,
            };
            (id == PRINTER).then(|| Held { place, lamp: held.clone() })
        };
        let pictures = CameraPictures::new(Around {
            clock: clock.clone(),
            tell: tell.clone(),
            runners,
            home: home.0.clone(),
            printer: Box::new(printer),
            send: Box::new(send),
            take: Box::new(take),
        });
        Bench { clock, lamp, tell, home, sent, refused, opened, read, pictures }
    }

    fn bench() -> Bench {
        bench_with(Home::made(), FakeRunners::at_once())
    }

    fn threads() -> Arc<dyn Runners> {
        Arc::new(Threads::new(Arc::new(|_, said| panic!("{said}"))))
    }

    fn ask(number: u8) -> Ask {
        Ask {
            picture: format!("i{number:016x}"),
            printer: PRINTER.into(),
            form: "rtsps".into(),
            port: 322,
            path: "/streaming/live/1".into(),
        }
    }

    impl Bench {
        fn reads(&self, read: impl Fn(&Cancel) -> Result<(), NoPicture> + Send + Sync + 'static) {
            *self.read.lock().unwrap() = Arc::new(read);
        }

        fn bodies(&self) -> Vec<Value> {
            self.sent.lock().unwrap().iter().map(|(body, ..)| body.clone()).collect()
        }

        fn last(&self, ask: Ask) -> Value {
            self.pictures.asked(&[ask]);
            self.bodies().pop().expect("an answer")
        }

        fn kinds(&self) -> Vec<String> {
            let kind = |told| if let Told::Note { kind, .. } = told { Some(kind) } else { None };
            self.tell.told().into_iter().filter_map(kind).collect()
        }
    }

    #[test]
    fn an_ask_is_answered_once_and_the_light_put_back() {
        let bench = bench();
        let body = bench.last(ask(1));
        let example = include_str!("../../../contracts/examples/connector-relay/picture-taken.json");
        let example: Value = serde_json::from_str(example).unwrap();
        let names = |body: &Value| body.as_object().unwrap().keys().cloned().collect::<BTreeSet<_>>();
        assert_eq!(names(&body), names(&example));
        assert_eq!((&body["light"], &body["data"]), (&json!("turned_on"), &json!("cGljdHVyZQ==")));
        // Counted from hearing the ask: the light's half second and its settling second.
        assert_eq!(body["taken_s"], 1.5);
        let camera = ("127.0.0.1:322/streaming/live/1".to_owned(), [Some("on"); 2]);
        assert_eq!(*bench.opened.lock().unwrap(), [camera]);
        assert_eq!(bench.lamp.modes(), [Some("off"); 2]);
        // Named again by the next sync.
        bench.pictures.asked(&[ask(1)]);
        assert_eq!((bench.bodies().len(), bench.kinds()), (1, vec!["picture_taken".to_owned()]));
        assert!(!format!("{:?}", bench.tell.told()).contains("cGljdHVyZQ"));
    }

    #[test]
    fn a_camera_not_known_is_not_opened_and_a_printer_not_held_is_said() {
        let bench = bench();
        let mut asks = [ask(1), ask(2), ask(3), ask(4)];
        asks[0].form = "mjpeg".into();
        asks[1].path = "/../etc?x=1".into();
        asks[2].path = format!("/{}", "a".repeat(101));
        asks[3].printer = OTHER.into();
        let failed = asks.map(|ask| bench.last(ask)["failed"].as_str().unwrap().to_owned());
        assert_eq!(failed, ["unknown_format", "unknown_format", "unknown_format", "not_held"]);
        assert!(bench.opened.lock().unwrap().is_empty() && bench.lamp.sent().is_empty());
    }

    #[test]
    fn each_failure_is_answered_and_the_light_put_back() {
        let bench = bench();
        let why = NoPicture { reason: "camera_off", detail: "the printer refused the connection".into() };
        bench.reads(move |_| Err(why.clone()));
        let expected = json!({
            "picture": ask(1).picture, "printer": PRINTER, "light": "turned_on",
            "failed": "camera_off", "detail": "the printer refused the connection",
        });
        assert_eq!(bench.last(ask(1)), expected);
        bench.reads(|_| panic!("192.0.2.1"));
        let body = bench.last(ask(2));
        assert_eq!(body["failed"], "fault");
        assert!(!body.to_string().contains("192"));
        assert_eq!(bench.lamp.modes(), [Some("off"); 2]);
    }

    #[test]
    fn two_asks_for_one_printer_are_taken_one_after_the_other() {
        let bench = bench_with(Home::made(), threads());
        let ((begin, begun), (go, wait)) = (channel(), channel::<()>());
        let wait = Mutex::new(wait);
        bench.reads(move |_| {
            begin.send(()).unwrap();
            wait.lock().unwrap().recv().unwrap();
            Ok(())
        });
        // Returns while the picture is being taken.
        bench.pictures.asked(&[ask(1)]);
        begun.recv().unwrap();
        bench.pictures.asked(&[ask(1), ask(2)]);
        assert_eq!(bench.opened.lock().unwrap().len(), 1);
        go.send(()).unwrap();
        begun.recv().unwrap();
        go.send(()).unwrap();
        bench.pictures.stop();
        let pictures: Vec<_> = bench.bodies().iter().map(|body| body["picture"].clone()).collect();
        assert_eq!(pictures, [ask(1).picture, ask(2).picture]);
    }

    #[test]
    fn an_answer_that_did_not_get_through_is_sent_again_a_few_times() {
        let bench = bench();
        bench.refused.lock().unwrap().push_back("unreachable".into());
        bench.pictures.asked(&[ask(1)]);
        assert_eq!(bench.bodies().len(), 2);
        bench.refused.lock().unwrap().extend(vec!["unreachable".into(); 9]);
        bench.pictures.asked(&[ask(2)]);
        assert_eq!(bench.bodies().len(), 2 + SENDS as usize);
        assert_eq!(bench.kinds(), ["picture_taken", "picture_taken", "picture_not_sent"]);
    }

    #[test]
    fn a_stop_ends_the_reading_and_puts_the_light_back() {
        let bench = bench_with(Home::made(), threads());
        let (begin, begun) = channel();
        bench.reads(move |cancel| {
            begin.send(()).unwrap();
            // The stop is what ends it.
            while !cancel.asked() {
                std::thread::yield_now();
            }
            Err(NoPicture { reason: "stopped", detail: String::new() })
        });
        bench.pictures.asked(&[ask(1)]);
        begun.recv().unwrap();
        bench.pictures.stop();
        assert_eq!(bench.lamp.modes(), [Some("off"); 2]);
        {
            let sent = bench.sent.lock().unwrap();
            assert_eq!((&sent[0].0["failed"], sent[0].2), (&json!("stopped"), SEND_LIMIT_STOPPING_S));
        }
        bench.pictures.asked(&[ask(2)]);
        assert_eq!(bench.bodies().len(), 1);
    }

    fn owing(lights: &str, at: &str) -> Bench {
        let home = Home::made();
        home.note(&format!(r#"{{"turned_on": [{lights}]{at}}}"#));
        let bench = bench_with(home, FakeRunners::at_once());
        bench.lamp.set([Some("on"); 2]);
        bench
    }

    #[test]
    fn a_light_an_earlier_run_left_on_goes_off_when_the_printer_answers() {
        let bench = owing(r#""chamber_light""#, &format!(r#", "at": {}"#, NOW - 100.0));
        bench.lamp.state.lock().unwrap().connected = false;
        bench.pictures.tick();
        bench.lamp.state.lock().unwrap().connected = true;
        assert!(bench.lamp.sent().is_empty());
        bench.pictures.tick();
        // The other was on for someone else.
        assert_eq!(bench.lamp.modes(), [Some("off"), Some("on")]);
        bench.pictures.tick();
        assert_eq!((bench.lamp.sent(), bench.home.owed()), (vec![(LIGHTS[0], false)], vec![]));
    }

    #[test]
    fn a_debt_older_than_a_few_minutes_is_dropped_with_one_line() {
        // No time, an old one, no number, and a computer's clock since set back.
        for at in [
            String::new(),
            format!(r#", "at": {}"#, NOW - 400.0),
            r#", "at": "x""#.into(),
            format!(r#", "at": {}"#, NOW + 4000.0),
        ] {
            let bench = owing(r#""chamber_light""#, &at);
            for _ in 0..3 {
                bench.pictures.tick();
                bench.clock.advance(PUT_BACK_AGAIN_S);
            }
            assert!(bench.lamp.sent().is_empty() && bench.home.owed().is_empty());
            assert_eq!(bench.kinds(), ["light_left_on"], "{at}");
        }
    }

    #[test]
    fn a_new_picture_does_not_renew_an_old_debt() {
        let bench = owing(r#""chamber_light""#, &format!(r#", "at": {}"#, NOW - 400.0));
        bench.lamp.set([Some("on"), Some("off")]);
        bench.pictures.asked(&[ask(1)]);
        assert_eq!(bench.lamp.modes(), [Some("on"), Some("off")]);
    }

    #[test]
    fn a_light_never_reported_off_is_tried_a_few_times_only() {
        let bench = bench();
        let lamp = bench.lamp.clone();
        bench.reads(move |_| {
            lamp.state.lock().unwrap().obeys = false;
            Ok(())
        });
        bench.pictures.asked(&[ask(1)]);
        for _ in 0..40 {
            bench.pictures.tick();
            bench.clock.advance(PUT_BACK_AGAIN_S);
        }
        let kinds = bench.kinds();
        let count = |wanted: &str| kinds.iter().filter(|kind| *kind == wanted).count();
        assert!((1..=LIGHT_TRIES as usize).contains(&count("light_not_put_back")));
        assert_eq!((count("light_left_on"), kinds.last().unwrap().as_str()), (1, "light_left_on"));
        assert_eq!(bench.lamp.sent()[..4], [ON, OFF].concat());
        assert!(bench.home.owed().is_empty());
    }

    #[test]
    fn a_printer_forgotten_takes_its_debt_with_it() {
        let bench = owing(r#""chamber_light""#, &format!(r#", "at": {NOW}"#));
        bench.pictures.forget(PRINTER);
        bench.pictures.tick();
        assert!(bench.home.owed().is_empty() && bench.lamp.sent().is_empty());
    }
}
