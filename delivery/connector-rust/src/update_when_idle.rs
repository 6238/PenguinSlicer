//! The update of a connector that runs: PenguinSlicer names the program it serves in each of its answers
//! (`Served`), and the connector takes a newer one once it is idle (`RunLoop::busy`).
//!
//! Newer is by the build time alone, and strictly. So each update takes a later program than the last,
//! and no two servers, one of them still of before a deploy, can send a connector back and forth.
//!
//! The steps are the start's own (`update.rs`). Only the last, the start of the new program, ends the run.

use std::path::PathBuf;
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use serde_json::json;

use crate::faults::carried;
use crate::ports::{Chance, Clock, Runner, Tell};
use crate::telemetry::{fields, round};
use crate::timing::Timing;
use crate::update::{self, InPlace, New, NotInPlace, SYSTEM, Waits};
use crate::version;

/// For each system, the program served: `linux=<code id> <build time>, mac=…, windows=…`.
pub const SERVED_HEADER: &str = "X-PenguinSlicer-Connector";

/// A program as PenguinSlicer names it.
#[derive(Clone, Debug, PartialEq)]
pub struct Served {
    pub code: String,
    pub built: String,
}

impl Served {
    /// This system's in the header. None for one of another form.
    pub fn parse(header: &str) -> Option<Self> {
        let own = header.split(',').find_map(|part| part.trim().strip_prefix(SYSTEM)?.strip_prefix('='))?;
        let (code, built) = own.split_once(' ')?;
        (version::is_code_id(code) && version::is_build_time(built))
            .then(|| Self { code: code.to_owned(), built: built.to_owned() })
    }

    /// This program.
    pub fn own() -> Option<Self> {
        Some(Self { code: version::code_id()?, built: version::build_time()? })
    }
}

/// The two steps that change files.
pub trait Take: Send + Sync {
    /// Download the newer program, check it and try it.
    fn fetch(&self) -> Result<New, String>;
    fn put_in_place(&self, new: &New) -> Result<InPlace, NotInPlace>;
    /// A program that was fetched is not wanted any more.
    fn drop_it(&self, new: &New);
}

/// Those of `update.rs`.
pub struct Taking {
    pub address: String,
    pub program: PathBuf,
    /// The build time of the program that runs.
    pub built: String,
    pub waits: Waits,
}

impl Take for Taking {
    fn fetch(&self) -> Result<New, String> {
        update::fetch_newer(&self.address, &self.program, &self.built, self.waits)
    }

    fn put_in_place(&self, new: &New) -> Result<InPlace, NotInPlace> {
        update::put_in_place(&self.program, &new.file)
    }

    fn drop_it(&self, new: &New) {
        let _ = std::fs::remove_file(&new.file);
    }
}

pub struct Around {
    pub own: Served,
    pub take: Arc<dyn Take>,
    /// Runs the fetch, off the main loop's thread.
    pub runner: Arc<dyn Runner>,
    pub clock: Arc<dyn Clock>,
    pub chance: Arc<dyn Chance>,
    pub tell: Arc<dyn Tell>,
    pub timing: Timing,
    /// A program this computer did not start in the place of this one. It is not tried again in this run.
    pub not_started: Option<String>,
}

pub struct UpdateWhenIdle {
    around: Around,
    state: Mutex<State>,
}

#[derive(Default)]
struct State {
    /// The newer program PenguinSlicer names, from when it is heard of.
    newer: Option<Newer>,
    fetching: bool,
    /// Fetched, checked and tried.
    ready: Option<New>,
    /// With its code id.
    in_place: Option<(String, InPlace)>,
    /// This program's file could not be put back: nothing more is tried.
    lost: bool,
}

struct Newer {
    served: Served,
    /// The next step is taken no sooner.
    due: f64,
    /// The wait after the next failure.
    retry_s: f64,
    /// Why it was put off, as last noted.
    put_off: Option<&'static str>,
    failure_said: bool,
}

impl UpdateWhenIdle {
    pub fn new(around: Around) -> Arc<Self> {
        Arc::new(Self { around, state: Mutex::default() })
    }

    fn state(&self) -> MutexGuard<'_, State> {
        self.state.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// The new program is in the place of this one: the run is to end, and it to start.
    pub fn is_in_place(&self) -> bool {
        self.state().in_place.is_some()
    }

    /// The new program and its code id, for when the run has ended.
    pub fn taken(&self) -> Option<(String, InPlace)> {
        self.state().in_place.take()
    }

    /// One look of the main loop, at a moment when no request of its own is under way: `served` by
    /// PenguinSlicer's last answer. `busy` says why the connector is not idle, and is asked only when
    /// there is something to take.
    pub fn tick(self: &Arc<Self>, served: Option<Served>, busy: impl FnOnce() -> Option<&'static str>) {
        let own = &self.around.own;
        let served = served.filter(|served| {
            served.built > own.built && Some(&served.code) != self.around.not_started.as_ref()
        });
        let now = self.around.clock.now();
        let ready = {
            let mut state = self.state();
            if state.fetching || state.lost || state.in_place.is_some() {
                return;
            }
            let Some(served) = served else {
                state.newer = None;
                return self.drop_ready(state);
            };
            if state.newer.as_ref().is_none_or(|newer| newer.served != served) {
                return self.noticed(state, served, now);
            }
            let Some(newer) = &mut state.newer else { return };
            if now < newer.due {
                return;
            }
            if let Some(why) = busy() {
                let again = newer.put_off.replace(why) == Some(why);
                drop(state);
                if !again {
                    let text = format!("a newer printer connector (code {}) waits: {why}", served.code);
                    let of = json!({"newer_code": served.code, "why": why});
                    self.around.tell.note("update_put_off", &text, fields(of));
                }
                return;
            }
            newer.put_off = None;
            state.fetching = state.ready.is_none();
            state.ready.clone()
        };
        match ready {
            Some(new) => self.put_in_place(&new),
            None => {
                let me = self.clone();
                self.around.runner.run(Box::new(move || me.fetch()));
            }
        }
    }

    fn drop_ready(&self, mut state: MutexGuard<'_, State>) {
        let ready = state.ready.take();
        drop(state);
        if let Some(new) = ready {
            self.around.take.drop_it(&new);
        }
    }

    fn noticed(&self, mut state: MutexGuard<'_, State>, served: Served, now: f64) {
        let wait_s = self.around.timing.update_spread_seconds * self.around.chance.number().clamp(0.0, 1.0);
        let (own, code) = (&self.around.own, served.code.clone());
        // One fetched meanwhile may be this very one, heard of before PenguinSlicer named it here.
        let keeps = state.ready.as_ref().is_some_and(|ready| ready.built >= served.built);
        let text = format!(
            "a newer printer connector is there: code {code}, built {}; this one is {}. It is taken in \
             {wait_s:.0} s, once this one is idle",
            served.built, own.code
        );
        let of = json!({"from_code": own.code, "to_code": code, "built": served.built,
                        "wait_s": round(wait_s, 1)});
        state.newer = Some(Newer {
            served,
            due: now + wait_s,
            retry_s: self.around.timing.update_retry_seconds,
            put_off: None,
            failure_said: false,
        });
        if keeps {
            drop(state);
        } else {
            self.drop_ready(state);
        }
        self.around.tell.note("update_noticed", &text, fields(of));
    }

    fn fetch(&self) {
        let fetched = carried(|| self.around.take.fetch()).flatten();
        {
            let mut state = self.state();
            state.fetching = false;
            if let Ok(new) = &fetched {
                state.ready = Some(new.clone());
            }
        }
        if let Err(reason) = fetched {
            self.failed(&reason);
        }
    }

    fn put_in_place(&self, new: &New) {
        match self.around.take.put_in_place(new) {
            Ok(in_place) => {
                {
                    let mut state = self.state();
                    (state.ready, state.in_place) = (None, Some((new.code.clone(), in_place)));
                }
                let own = &self.around.own.code;
                let text = format!("updated from code {own} to code {}; it starts now", new.code);
                let of = json!({"from_code": own, "to_code": new.code});
                self.around.tell.note("update_taken", &text, fields(of));
            }
            Err(NotInPlace::Kept(reason)) => {
                self.drop_ready(self.state());
                self.failed(&reason);
            }
            Err(NotInPlace::Lost(at)) => {
                self.state().lost = true;
                self.around.tell.say(&update::lost_words(&at));
                let text = "the update failed, and the printer connector's file could not be put back";
                let of = json!({"to_code": new.code, "reason": "its file could not be put back"});
                self.around.tell.note("update_failed", text, fields(of));
            }
        }
    }

    /// The connector goes on as it is, and tries again later each time. The screen says it once for each
    /// newer program.
    fn failed(&self, reason: &str) {
        let now = self.around.clock.now();
        let (code, wait_s, said) = {
            let mut state = self.state();
            let Some(newer) = &mut state.newer else { return };
            let wait_s = newer.retry_s;
            newer.due = now + wait_s;
            newer.retry_s = (2.0 * wait_s).min(self.around.timing.update_retry_most_seconds);
            (newer.served.code.clone(), wait_s, std::mem::replace(&mut newer.failure_said, true))
        };
        if !said {
            self.around.tell.say(&update::not_updated_words(reason));
        }
        let text = format!("the update to code {code} failed: {reason}; trying again in {wait_s:.0} s");
        let of = json!({"to_code": code, "reason": reason, "wait_s": round(wait_s, 1)});
        self.around.tell.note("update_failed", &text, fields(of));
    }
}

#[cfg(test)]
pub mod tests {
    use std::path::Path;

    use super::*;
    use crate::fakes::{FakeChance, FakeClock, FakeRunner, FakeTell};

    pub const OWN: &str = "0123456789ab";
    pub const NEWER: &str = "ba9876543210";
    const THIRD: &str = "aaaabbbbcccc";

    pub fn served(code: &str, day: u8) -> Served {
        Served { code: code.into(), built: format!("2026-12-{day:02}T16:00:00Z") }
    }

    fn held<T>(lock: &Mutex<T>) -> MutexGuard<'_, T> {
        lock.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// Gives what the test says, and keeps what was done.
    pub struct FakeTake {
        pub fetched: Mutex<Result<New, String>>,
        pub placed: Mutex<Result<(), NotInPlace>>,
        pub done: Mutex<Vec<String>>,
    }

    impl FakeTake {
        pub fn new(of: &Served) -> Arc<Self> {
            let new = New { file: of.code.clone().into(), code: of.code.clone(), built: of.built.clone() };
            Arc::new(Self {
                fetched: Mutex::new(Ok(new)),
                placed: Mutex::new(Ok(())),
                done: Mutex::default(),
            })
        }

        pub fn done(&self) -> Vec<String> {
            std::mem::take(&mut held(&self.done))
        }
    }

    impl Take for FakeTake {
        fn fetch(&self) -> Result<New, String> {
            held(&self.done).push("fetch".into());
            held(&self.fetched).clone()
        }

        fn put_in_place(&self, new: &New) -> Result<InPlace, NotInPlace> {
            held(&self.done).push(format!("place {}", new.code));
            let placed = std::mem::replace(&mut *held(&self.placed), Ok(()));
            placed.map(|()| InPlace::for_tests(Path::new("program")))
        }

        fn drop_it(&self, new: &New) {
            held(&self.done).push(format!("drop {}", new.code));
        }
    }

    pub fn around(take: &Arc<FakeTake>, clock: &Arc<FakeClock>, tell: &Arc<FakeTell>) -> Around {
        Around {
            own: served(OWN, 20),
            take: take.clone(),
            runner: FakeRunner::at_once(),
            clock: clock.clone(),
            chance: FakeChance::new(&[0.5]),
            tell: tell.clone(),
            timing: Timing::default(),
            not_started: None,
        }
    }

    struct Updating {
        clock: Arc<FakeClock>,
        tell: Arc<FakeTell>,
        take: Arc<FakeTake>,
        update: Arc<UpdateWhenIdle>,
    }

    /// A connector of Sun 20 December that hears of one of the 23rd, with what `change` makes of it.
    fn updating(change: impl FnOnce(&mut Around)) -> Updating {
        let (clock, take) = (FakeClock::new(), FakeTake::new(&served(NEWER, 23)));
        let tell = FakeTell::new(&clock);
        let mut around = around(&take, &clock, &tell);
        change(&mut around);
        Updating { clock, tell, take, update: UpdateWhenIdle::new(around) }
    }

    impl Updating {
        /// `seconds` go by, and then the main loop looks.
        fn tick(&self, seconds: f64, served: Option<Served>, busy: Option<&'static str>) -> Vec<String> {
            self.clock.advance(seconds);
            self.update.tick(served, || busy);
            self.take.done()
        }

        fn noted(&self, kind: &str) -> Vec<String> {
            let notes = self.tell.noted(kind);
            notes.into_iter().map(|of| serde_json::Value::Object(of).to_string()).collect()
        }
    }

    #[test]
    fn the_header_is_read_for_this_system_and_only_in_its_own_form() {
        let of = |code: &str, built: &str| format!("one={THIRD} {built}, {SYSTEM}={code} {built}, two=x");
        let right = served(NEWER, 23);
        assert_eq!(Served::parse(&of(NEWER, &right.built)), Some(right));
        for wrong in [
            String::new(),
            format!("one={NEWER} 2026-12-23T16:00:00Z"),
            format!("{SYSTEM}={NEWER}"),
            of("BA9876543210", "2026-12-23T16:00:00Z"),
            of(NEWER, "2026-12-23 16:00:00Z"),
            of(NEWER, "2026-12-23T16:00:00Zz"),
        ] {
            assert_eq!(Served::parse(&wrong), None, "{wrong}");
        }
    }

    #[test]
    fn a_newer_one_is_fetched_after_its_drawn_wait_and_put_in_place_at_the_next_look() {
        let of = updating(|_| ());
        let newer = || Some(served(NEWER, 23));
        assert!(of.tick(0.0, newer(), None).is_empty());
        assert!(of.tick(299.0, newer(), None).is_empty());
        assert_eq!(of.tick(1.0, newer(), None), ["fetch"]);
        assert!(!of.update.is_in_place());
        assert_eq!(of.tick(1.0, newer(), None), [format!("place {NEWER}")]);
        assert!(of.update.is_in_place() && of.update.taken().is_some());
        assert!(of.noted("update_noticed")[0].contains(&format!("\"from_code\":\"{OWN}\"")));
        let taken = format!("{{\"from_code\":\"{OWN}\",\"to_code\":\"{NEWER}\"}}");
        assert_eq!(of.noted("update_taken"), [taken]);
        assert_eq!(of.tell.screen(), [""; 0]);
    }

    /// As two front servers give it while one takes the other's place, and after a release was put back.
    #[test]
    fn one_that_is_not_built_later_is_never_taken() {
        let of = updating(|around| around.not_started = Some(THIRD.into()));
        for other in [None, Some(served(NEWER, 19)), Some(served(NEWER, 20)), Some(served(THIRD, 25))] {
            assert!(of.tick(0.0, other.clone(), None).is_empty());
            assert!(of.tick(1e6, other, None).is_empty());
        }
        assert!(of.noted("update_noticed").is_empty());
    }

    #[test]
    fn it_waits_while_the_connector_is_busy_and_says_each_reason_once() {
        let of = updating(|_| ());
        let newer = || Some(served(NEWER, 23));
        of.tick(0.0, newer(), Some("printing"));
        assert!(of.noted("update_put_off").is_empty(), "nothing is due yet");
        for why in ["printing", "printing", "delivery", "delivery"] {
            assert!(of.tick(600.0, newer(), Some(why)).is_empty());
        }
        assert_eq!(of.noted("update_put_off").len(), 2);
        assert_eq!(of.tick(1.0, newer(), None), ["fetch"]);
        // Fetched, and a print came meanwhile: the file is kept for the next idle moment.
        assert!(of.tick(1.0, newer(), Some("delivery")).is_empty());
        assert_eq!(of.noted("update_put_off").len(), 3);
        assert_eq!(of.tick(1.0, newer(), None), [format!("place {NEWER}")]);
    }

    #[test]
    fn a_failure_is_said_once_and_tried_again_after_longer_and_longer() {
        let of = updating(|_| ());
        let newer = || Some(served(NEWER, 23));
        *held(&of.take.fetched) = Err("no answer".into());
        of.tick(0.0, newer(), None);
        assert_eq!(of.tick(300.0, newer(), None), ["fetch"]);
        for hours in [1.0, 2.0, 4.0, 8.0, 16.0, 24.0, 24.0] {
            assert!(of.tick(hours * 3600.0 - 1.0, newer(), None).is_empty(), "{hours}");
            assert_eq!(of.tick(1.0, newer(), None), ["fetch"], "{hours}");
        }
        assert_eq!(of.tell.screen(), [update::not_updated_words("no answer")]);
        assert_eq!(of.noted("update_failed").len(), 8);
        // Another program is another matter.
        of.tick(0.0, Some(served(THIRD, 24)), None);
        assert_eq!(of.tick(300.0, Some(served(THIRD, 24)), None), ["fetch"]);
        assert_eq!(of.tell.screen().len(), 2);
    }

    #[test]
    fn a_file_that_cannot_be_replaced_leaves_the_connector_as_it_is() {
        let of = updating(|_| ());
        let newer = || Some(served(NEWER, 23));
        *held(&of.take.placed) = Err(NotInPlace::Kept("refused".into()));
        of.tick(0.0, newer(), None);
        of.tick(300.0, newer(), None);
        assert_eq!(of.tick(1.0, newer(), None), [format!("place {NEWER}"), format!("drop {NEWER}")]);
        assert!(!of.update.is_in_place());
        assert!(of.tick(3599.0, newer(), None).is_empty());

        // This program's own file could not be put back: it goes on, and tries nothing more.
        *held(&of.take.placed) = Err(NotInPlace::Lost("aside".into()));
        of.tick(1.0, newer(), None);
        of.tick(1.0, newer(), None);
        assert!(of.tick(1e6, newer(), None).is_empty() && !of.update.is_in_place());
        assert_eq!(of.tell.screen()[1], update::lost_words(Path::new("aside")));
    }

    #[test]
    fn a_fetched_one_gives_way_to_a_later_one_and_goes_when_it_is_withdrawn() {
        let of = updating(|_| ());
        let newer = |day| Some(served(NEWER, day));
        of.tick(0.0, newer(23), None);
        of.tick(300.0, newer(23), None);
        // The last answer named the one before: what came is as new as the next answer says.
        *held(&of.take.fetched) =
            Ok(New { file: "x".into(), code: THIRD.into(), built: served(THIRD, 24).built });
        assert_eq!(of.tick(1.0, newer(24), None), [format!("drop {NEWER}")]);
        assert_eq!(of.tick(300.0, newer(24), None), ["fetch"]);
        assert!(of.tick(1.0, Some(served(THIRD, 24)), None).is_empty());
        assert_eq!(of.tick(1.0, None, None), [format!("drop {THIRD}")]);
    }

    #[test]
    fn a_fault_in_the_fetch_is_a_failure_like_any_other() {
        struct Faulty;
        impl Take for Faulty {
            fn fetch(&self) -> Result<New, String> {
                panic!("a fault")
            }
            fn put_in_place(&self, _: &New) -> Result<InPlace, NotInPlace> {
                unreachable!()
            }
            fn drop_it(&self, _: &New) {}
        }
        let of = updating(|around| around.take = Arc::new(Faulty));
        of.tick(0.0, Some(served(NEWER, 23)), None);
        of.tick(300.0, Some(served(NEWER, 23)), None);
        assert!(of.noted("update_failed")[0].contains("a fault"));
    }
}
