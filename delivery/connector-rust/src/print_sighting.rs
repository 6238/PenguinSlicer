//! A print seen to start and to end, from `print_sighting.py`: what the main loop makes of the pictures
//! it takes of a printer.
//!
//! A watch begins when a whole, fresh picture shows a print going or waiting for a person. It ends when
//! one shows that print ended, and breaks on any picture that is not whole or not fresh, on another
//! state and on another name. The rules of a print stop and of a warning answer rest on it: neither
//! reaches a print that was out of sight for a moment.

use std::collections::{BTreeSet, VecDeque};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use serde_json::json;

use crate::limits;
use crate::ports::{Chance, Clock, Moment, Tell};
use crate::print_names::{job_in_name, strip_job_suffix};
use crate::printer_link::{Picture, State};
use crate::python_json::float;
use crate::telemetry::{fields, round};

pub const STARTED: &str = "The print started.";
pub const FINISHED: &str = "The print finished.";
pub const ENDED_AT_THE_PRINTER: &str = "The print ended at the printer.";
pub const LOST_SIGHT: &str = "The printer connector lost sight of the print.";
/// CHOICE: a look at the printer is what is known now for this long. The main loop looks far oftener:
/// only a sleep of the computer, or a loop that hangs, passes it.
const SIGHT_S: f64 = 15.0;
/// CHOICE: a watch whose last look is longer ago than this is broken: the print seen now may be another of
/// the same name. Far above the time that a request to PenguinSlicer can keep the loop.
const WATCH_GAP_S: f64 = 120.0;
/// The most jobs whose first watch is remembered.
const STARTED_KEPT: usize = 50;

/// One unbroken watch of a print. The same file printed again is another.
#[derive(Clone, Debug, PartialEq)]
pub struct Watch {
    /// `w` and 16 hexadecimal digits.
    pub id: String,
    /// The print's name on the printer.
    pub name: String,
    pub began: f64,
    /// The job whose id the name carries. The screen speaks of these alone.
    pub job: Option<String>,
}

/// What is known of the printer, read together.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Sight {
    pub watch: Option<Watch>,
    /// The last picture was whole and fresh.
    pub known: bool,
    /// Each job this process started, with the first watch that showed it. A restarted connector has
    /// none.
    pub started_by_us: VecDeque<(String, String)>,
}

pub struct PrintSighting {
    tell: Arc<dyn Tell>,
    clock: Arc<dyn Clock>,
    chance: Arc<dyn Chance>,
    state: Mutex<Inside>,
}

#[derive(Default)]
struct Inside {
    sight: Sight,
    /// When the last picture was taken.
    seen_at: Option<Moment>,
    /// The jobs this process sent the start command of, not seen printing yet.
    started: BTreeSet<String>,
}

/// How a watch ended: the word of its note, and the screen's line.
type How = (&'static str, &'static str);
const LOST: How = ("lost_sight", LOST_SIGHT);

/// A print that goes on, or waits for a person.
pub fn is_going(state: State) -> bool {
    matches!(state, State::Running | State::Paused)
}

impl PrintSighting {
    pub fn new(tell: Arc<dyn Tell>, clock: Arc<dyn Clock>, chance: Arc<dyn Chance>) -> Self {
        Self { tell, clock, chance, state: Mutex::default() }
    }

    fn state(&self) -> MutexGuard<'_, Inside> {
        self.state.lock().unwrap_or_else(PoisonError::into_inner)
    }

    pub fn sight(&self) -> Sight {
        let state = self.state();
        let recent = state.seen_at.is_some_and(|at| self.clock.since(at) <= limits::seconds(SIGHT_S));
        Sight { known: state.sight.known && recent, ..state.sight.clone() }
    }

    pub fn watching_ours(&self) -> bool {
        self.state().sight.watch.as_ref().is_some_and(|watch| watch.job.is_some())
    }

    /// This process sent the start command of this job.
    pub fn started(&self, job: &str) {
        self.state().started.insert(job.to_owned());
    }

    /// The sync body's `watching`: none when what is known is not whole and fresh.
    pub fn watching(&self) -> Option<Watch> {
        let sight = &self.state().sight;
        sight.watch.clone().filter(|_| sight.known)
    }

    /// One picture of the printer, `known` when it is whole and fresh.
    pub fn sees(&self, picture: &Picture, known: bool) {
        let name = if picture.file.is_empty() { &picture.job_name } else { &picture.file };
        let mut began = None;
        let ended = {
            let mut state = self.state();
            state.sight.known = known;
            let long_ago = |at| self.clock.since(at) > limits::seconds(WATCH_GAP_S);
            let gap = state.seen_at.replace(self.clock.moment()).is_some_and(long_ago);
            let same = state.sight.watch.as_ref().is_some_and(|watch| watch.name == *name);
            let how = match picture.state {
                _ if !known || gap => Some(LOST),
                State::Finished if same => Some(("finished", FINISHED)),
                State::Error if same => Some(("ended_at_the_printer", ENDED_AT_THE_PRINTER)),
                state if same && is_going(state) => None,
                _ => Some(LOST),
            };
            let ended = how.and_then(|how| state.sight.watch.take().map(|watch| (watch, how)));
            if known && state.sight.watch.is_none() && is_going(picture.state) && !name.is_empty() {
                let watch = Watch {
                    id: format!("w{}", self.chance.hex16()),
                    name: name.clone(),
                    began: self.clock.now(),
                    job: job_in_name(name).map(str::to_owned),
                };
                if let Some(job) = watch.job.clone().filter(|job| state.started.remove(job)) {
                    state.sight.started_by_us.retain(|(own, _)| *own != job);
                    state.sight.started_by_us.push_back((job, watch.id.clone()));
                    if state.sight.started_by_us.len() > STARTED_KEPT {
                        state.sight.started_by_us.pop_front();
                    }
                }
                state.sight.watch = Some(watch.clone());
                began = Some(watch);
            }
            ended
        };
        if let Some((watch, how)) = ended {
            self.say_ended(&watch, how);
        }
        if let Some(watch) = began {
            let word = picture.state.word();
            let ours = watch.job.is_some();
            let text = format!("the printer shows {} {word}", watch.name);
            self.tell.note("print_watch_began", &text, fields(json!({"ours": ours, "printer_state": word})));
            if ours {
                self.tell.say(STARTED);
            }
        }
    }

    fn say_ended(&self, watch: &Watch, (how, line): How) {
        let lasted = round(self.clock.now() - watch.began, 1);
        let ours = watch.job.is_some();
        let text = format!("the watch of {} ended: {how}, after {} s", watch.name, float(lasted));
        let given = json!({"ours": ours, "how": how, "watched_s": lasted});
        self.tell.note("print_watch_ended", &text, fields(given));
        if ours {
            self.tell.say(line);
        }
    }
}

/// A print's name without its job's id, for a person; `a file` when the printer named none.
pub fn for_a_person(name: &str) -> String {
    let name = strip_job_suffix(name);
    if name.is_empty() { "a file".into() } else { name }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::fakes::{FakeChance, FakeClock, FakeTell};

    const OURS: &str = "part-j8f3a2c1.gcode.3mf";

    struct Kit {
        clock: Arc<FakeClock>,
        tell: Arc<FakeTell>,
        sighting: PrintSighting,
    }

    fn kit() -> Kit {
        let clock = FakeClock::new();
        let tell = FakeTell::new(&clock);
        let sighting = PrintSighting::new(tell.clone(), clock.clone(), FakeChance::new(&[0.5]));
        Kit { clock, tell, sighting }
    }

    impl Kit {
        fn sees(&self, name: &str, state: State) {
            self.clock.advance(1.0);
            let picture = Picture { state, file: name.into(), whole: true, ..Picture::default() };
            self.sighting.sees(&picture, state != State::Unreachable);
        }

        fn watch(&self) -> Option<String> {
            self.sighting.watching().map(|watch| watch.id)
        }
    }

    #[test]
    fn a_print_of_ours_is_said_to_start_and_how_it_ended() {
        for (end, line, how) in [
            (State::Finished, FINISHED, "finished"),
            (State::Error, ENDED_AT_THE_PRINTER, "ended_at_the_printer"),
            (State::Idle, LOST_SIGHT, "lost_sight"),
            (State::Unreachable, LOST_SIGHT, "lost_sight"),
            (State::Unrecognised, LOST_SIGHT, "lost_sight"),
        ] {
            let kit = kit();
            kit.sees(OURS, State::Running);
            kit.sees(OURS, State::Paused);
            kit.sees(OURS, end);
            kit.sees(OURS, end);
            assert_eq!(kit.tell.screen(), [STARTED, line]);
            let ended = &kit.tell.noted("print_watch_ended")[0];
            assert_eq!((&ended["how"], &ended["watched_s"]), (&how.into(), &2.0.into()));
        }
    }

    #[test]
    fn the_screen_says_nothing_of_a_print_that_is_not_ours() {
        let kit = kit();
        kit.sees("theirs.gcode.3mf", State::Running);
        assert!(!kit.sighting.watching_ours() && kit.watch().is_some());
        kit.sees("theirs.gcode.3mf", State::Finished);
        assert!(kit.tell.screen().is_empty());
        assert_eq!(kit.tell.noted("print_watch_began")[0]["ours"], false);
        assert_eq!(kit.tell.noted("print_watch_ended").len(), 1);
    }

    #[test]
    fn each_break_makes_another_watch_of_the_same_print() {
        let kit = kit();
        kit.sees(OURS, State::Running);
        let first = kit.watch();
        kit.sees(OURS, State::Paused);
        assert_eq!(kit.watch(), first);
        kit.sees(OURS, State::Unreachable);
        assert_eq!(kit.watch(), None);
        kit.sees(OURS, State::Running);
        let second = kit.watch();
        assert!(second.is_some() && second != first);
        // Another name is another print, with no moment between.
        kit.sees("other.gcode.3mf", State::Running);
        assert_ne!(kit.watch(), second);
        assert_eq!(kit.tell.noted("print_watch_began").len(), 3);
        // A print with no name is watched by nobody.
        kit.sees("", State::Running);
        assert_eq!(kit.watch(), None);
    }

    #[test]
    fn a_job_started_here_keeps_the_first_watch_that_showed_it_alone() {
        let kit = kit();
        kit.sees(OURS, State::Running);
        assert!(kit.sighting.sight().started_by_us.is_empty());
        kit.sees(OURS, State::Idle);
        kit.sighting.started("j8f3a2c1");
        kit.sees(OURS, State::Running);
        let first = kit.watch().unwrap();
        kit.sees(OURS, State::Idle);
        kit.sees(OURS, State::Running);
        assert_eq!(kit.sighting.sight().started_by_us, [("j8f3a2c1".to_owned(), first)]);
        for number in 0..60 {
            let job = format!("j{number:07x}");
            kit.sighting.started(&job);
            kit.sees(&format!("part-{job}.gcode.3mf"), State::Running);
        }
        assert_eq!(kit.sighting.sight().started_by_us.len(), STARTED_KEPT);
    }
}
