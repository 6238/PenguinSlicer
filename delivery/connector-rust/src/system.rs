//! The computer's own clock, threads and chance, for the released program (`ports.rs`).

use std::any::Any;
use std::cell::RefCell;
use std::io;
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::path::Path;
use std::sync::mpsc::{Sender, channel};
use std::sync::{Arc, Mutex, PoisonError};
use std::thread::{Builder, JoinHandle};
use std::time::{Instant, SystemTime, UNIX_EPOCH};

use crate::ports::{Chance, Clock, Fault, Point, Points, Runner, Runners, Stop, Work, length};

pub struct SystemClock {
    /// It stands still while a computer that runs Linux or macOS sleeps, and goes on in Windows.
    began: Instant,
    stop: Stop,
}

impl SystemClock {
    pub fn new(stop: Stop) -> Self {
        Self { began: Instant::now(), stop }
    }
}

impl Clock for SystemClock {
    fn now(&self) -> f64 {
        self.began.elapsed().as_secs_f64()
    }

    fn wall(&self) -> f64 {
        SystemTime::now().duration_since(UNIX_EPOCH).map_or(0.0, |since| since.as_secs_f64())
    }

    fn sleep(&self, seconds: f64) {
        self.stop.wait(seconds);
    }

    fn pause(&self, seconds: f64) {
        std::thread::sleep(length(seconds));
    }

    /// By their documentation, CLOCK_BOOTTIME on Linux and CLOCK_MONOTONIC on macOS count a sleep.
    #[cfg(any(target_os = "linux", target_os = "macos"))]
    fn counting(&self) -> f64 {
        #[cfg(target_os = "linux")]
        const COUNTS_SLEEP: libc::clockid_t = libc::CLOCK_BOOTTIME;
        #[cfg(target_os = "macos")]
        const COUNTS_SLEEP: libc::clockid_t = libc::CLOCK_MONOTONIC;
        let mut time = libc::timespec { tv_sec: 0, tv_nsec: 0 };
        // SAFETY: the call writes to `time` alone.
        if unsafe { libc::clock_gettime(COUNTS_SLEEP, &mut time) } != 0 {
            return self.now();
        }
        time.tv_sec as f64 + time.tv_nsec as f64 / 1e9
    }
}

/// Told of a fault in a piece of work: the runner's name, and what the panic said.
pub type OnFault = Arc<dyn Fn(&str, &str) + Send + Sync>;

/// Real threads. A thread that cannot be started is a fault of whoever gives the work.
pub struct Threads {
    on_fault: OnFault,
}

impl Threads {
    pub fn new(on_fault: OnFault) -> Self {
        Self { on_fault }
    }
}

/// What a panic said, in one line.
pub fn said(panic: &(dyn Any + Send)) -> String {
    fault_of(panic).message
}

thread_local! {
    /// Where this thread last panicked, `module:line`.
    static PLACE: RefCell<Option<String>> = const { RefCell::new(None) };
}

/// Keep panics off the screen, and note where each happened, for `fault_of`. Whoever catches one tells it.
pub fn note_panics() {
    std::panic::set_hook(Box::new(|panic| {
        let place = panic.location().and_then(|at| place_of(at.file(), at.line()));
        let _ = PLACE.try_with(|last| *last.borrow_mut() = place);
    }));
}

/// `run_loop:1330` for a place in this program's own code, None in a library's.
fn place_of(file: &str, line: u32) -> Option<String> {
    let parts: Vec<_> = file.split(['/', '\\']).collect();
    let name = parts.last()?.strip_suffix(".rs").filter(|_| parts[0] == "src")?;
    Some(format!("{name}:{line}"))
}

/// Where this thread last panicked: for whoever is told of a panic in words alone.
pub fn last_place() -> Option<String> {
    PLACE.with(|last| last.borrow().clone())
}

/// A panic as the report `error` has it: one thrown as a `Fault` is that fault, any other of the kind
/// `Panic`.
pub fn fault_of(panic: &(dyn Any + Send)) -> Fault {
    if let Some(fault) = panic.downcast_ref::<Fault>() {
        return fault.clone();
    }
    let text = panic.downcast_ref::<String>().map(String::as_str);
    let text = text.or_else(|| panic.downcast_ref::<&str>().copied()).unwrap_or("no words");
    let message = text.lines().next().unwrap_or_default().to_owned();
    Fault { kind: "Panic".into(), message, place: last_place() }
}

/// Do `work`; a panic in it is told and goes no further.
fn caught(name: &str, on_fault: &OnFault, work: Work) {
    if let Err(panic) = catch_unwind(AssertUnwindSafe(work)) {
        // Nor does one in the telling.
        let _ = catch_unwind(AssertUnwindSafe(|| on_fault(name, &said(&*panic))));
    }
}

impl Runners for Threads {
    fn worker(&self, name: &str) -> Arc<dyn Runner> {
        let (give, given) = channel::<Work>();
        let (own, on_fault) = (name.to_owned(), self.on_fault.clone());
        let work = move || given.into_iter().for_each(|work| caught(&own, &on_fault, work));
        let thread = Builder::new().name(name.to_owned()).spawn(work).expect("a thread starts");
        Arc::new(Worker(Mutex::new(Some((give, thread)))))
    }

    fn each_its_own(&self, name: &str) -> Arc<dyn Runner> {
        Arc::new(EachItsOwn { name: name.to_owned(), on_fault: self.on_fault.clone() })
    }
}

/// Dropped without `finish`, it still does what it was given, and nobody waits for it.
struct Worker(Mutex<Option<(Sender<Work>, JoinHandle<()>)>>);

impl Runner for Worker {
    fn run(&self, work: Work) {
        let given = match &*self.0.lock().unwrap_or_else(PoisonError::into_inner) {
            Some((give, _)) => give.send(work).is_ok(),
            None => false,
        };
        assert!(given, "work given to a worker that has finished");
    }

    fn finish(&self) {
        let taken = self.0.lock().unwrap_or_else(PoisonError::into_inner).take();
        if let Some((give, thread)) = taken {
            drop(give);
            let _ = thread.join();
        }
    }
}

struct EachItsOwn {
    name: String,
    on_fault: OnFault,
}

impl Runner for EachItsOwn {
    fn run(&self, work: Work) {
        let (name, on_fault) = (self.name.clone(), self.on_fault.clone());
        let work = move || caught(&name, &on_fault, work);
        Builder::new().name(self.name.clone()).spawn(work).expect("a thread starts");
    }

    fn finish(&self) {}
}

/// The system's own random numbers.
pub struct SystemChance;

impl SystemChance {
    fn bits() -> u64 {
        // Ids and pairing codes must not be guessed, so there is nothing to fall back to.
        getrandom::u64().expect("the system gives random numbers")
    }
}

impl Chance for SystemChance {
    fn number(&self) -> f64 {
        // The 53 bits a float holds.
        (Self::bits() >> 11) as f64 / (1u64 << 53) as f64
    }

    fn below(&self, end: u64) -> u64 {
        // A remainder would favour the low numbers; by 64 bits more no one can tell.
        ((u128::from(Self::bits()) * u128::from(end)) >> 64) as u64
    }

    fn code(&self) -> String {
        loop {
            let code: String =
                (0..CODE_LENGTH).map(|_| CODE_LETTERS[self.below(32) as usize] as char).collect();
            // Digits alone would read as a number.
            if !code.bytes().all(|letter| letter.is_ascii_digit()) {
                return code;
            }
        }
    }
}

/// A pairing code's letters, without the four that are read as another.
pub const CODE_LETTERS: &[u8; 32] = b"0123456789ABCDEFGHJKMNPQRSTVWXYZ";
pub const CODE_LENGTH: usize = 8;

/// The released program's kill points: there are none.
pub struct NoPoints;

impl Points for NoPoints {
    fn reached(&self, _: Point, _: &Path) -> io::Result<()> {
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn threads() -> (Threads, std::sync::mpsc::Receiver<String>) {
        let (tell, told) = channel();
        (Threads::new(Arc::new(move |name, said| tell.send(format!("{name}: {said}")).unwrap())), told)
    }

    #[test]
    fn a_worker_does_its_work_in_turn_past_a_fault_and_finishes_it() {
        let (threads, told) = threads();
        let worker = threads.worker("jobs");
        let done = Arc::new(Mutex::new(Vec::new()));
        for n in 0..4 {
            let done = done.clone();
            worker.run(Box::new(move || {
                assert!(n != 1, "number {n}");
                done.lock().unwrap().push(n);
            }));
        }
        worker.finish();
        assert_eq!(*done.lock().unwrap(), [0, 2, 3]);
        assert_eq!(told.try_iter().collect::<Vec<_>>(), ["jobs: number 1"]);
        worker.finish();
        assert!(catch_unwind(AssertUnwindSafe(|| worker.run(Box::new(|| {})))).is_err());
    }

    #[test]
    fn each_its_own_waits_for_no_other() {
        let (threads, told) = threads();
        let looks = threads.each_its_own("looks");
        let ((first, second), (go, on)) = (channel(), channel::<()>());
        // The first ends only once the second has run.
        looks.run(Box::new(move || {
            on.recv().unwrap();
            first.send(()).unwrap();
        }));
        looks.run(Box::new(move || go.send(()).unwrap()));
        second.recv().unwrap();
        looks.run(Box::new(|| panic!("gone")));
        assert_eq!(told.recv().unwrap(), "looks: gone");
    }

    #[test]
    fn the_clock_goes_forward_and_a_stop_ends_a_sleep() {
        let stop = Stop::default();
        let clock = SystemClock::new(stop.clone());
        let before = clock.now();
        stop.ask();
        clock.sleep(3600.0);
        clock.pause(0.0);
        assert!(clock.now() >= before && clock.wall() > 1.7e9);
    }

    /// `counting` falls back to `now`, which starts with the program; the computer's own started earlier.
    #[test]
    #[cfg(any(target_os = "linux", target_os = "macos"))]
    fn the_clock_that_counts_a_sleep_is_the_computers_and_not_the_programs() {
        let clock = SystemClock::new(Stop::default());
        assert!(clock.counting() > clock.now());
    }

    #[test]
    fn a_place_is_named_in_this_programs_own_code_alone() {
        assert_eq!(place_of("src/run_loop.rs", 1330).unwrap(), "run_loop:1330");
        assert_eq!(place_of("src\\connections\\port.rs", 7).unwrap(), "port:7");
        for other in ["/rustc/0123/library/core/src/option.rs", "/home/x/ureq-3.6/src/run.rs", ""] {
            assert_eq!(place_of(other, 1), None);
        }
    }

    #[test]
    fn chance_has_the_forms_of_the_python_connector() {
        let chance = SystemChance;
        for _ in 0..200 {
            assert!((0.0..1.0).contains(&chance.number()) && chance.below(3) < 3);
            let (code, id) = (chance.code(), chance.hex16());
            assert!(code.len() == CODE_LENGTH && code.bytes().all(|letter| CODE_LETTERS.contains(&letter)));
            assert!(code.bytes().any(|letter| letter.is_ascii_uppercase()), "{code}");
            assert!(id.len() == 16 && id.bytes().all(|x| matches!(x, b'0'..=b'9' | b'a'..=b'f')), "{id}");
        }
        assert_ne!((chance.code(), chance.hex16()), (chance.code(), chance.hex16()));
    }
}
