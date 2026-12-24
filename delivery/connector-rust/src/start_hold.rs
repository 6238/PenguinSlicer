//! What holds a printer after a start command, from `run_loop.py`'s `StartHold`: what is known of one
//! command from the moment it is sent until the evidence settles what became of it
//! (delivery/README-details.md, "How a start is decided"). While it is unsettled no other start command
//! goes to the printer.

use crate::limits;
use crate::planted::{self, Planted};
use crate::print_names::reports_file;
use crate::print_sighting::is_going;
use crate::printer_link::{Picture, State};
use crate::printer_values::FRESH_REPORT_S;
use crate::timing::Timing;

/// What the evidence says became of a start command.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Outcome {
    /// The print was seen going.
    Going,
    /// It ended, proven to be this one.
    Ended,
    NoPrint,
}

/// The file the command was for.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Started {
    pub job: String,
    /// Its name on the printer.
    pub name: String,
}

#[derive(Clone)]
pub struct StartHold {
    /// None for a damaged note's: which file it was for is not known, so only a print seen going, of any
    /// file, or the settle time without one settles it.
    pub of: Option<Started>,
    /// On the connector's clock.
    pub sent_at: f64,
    /// False for a hold rebuilt from the relay or from the note. What the printer did before the command
    /// is then not known.
    pub sent_here: bool,
    /// Whether the command is known to have gone.
    pub start_known: bool,
    /// The note in the connector's home stands for this hold, and goes when it settles.
    pub recorded: bool,
    /// The seconds of whole, fresh pictures without the print, and how many settle it.
    pub counted: f64,
    pub required: f64,
    /// A picture of another print going since.
    pub other: Option<Picture>,
    settle_s: f64,
    leftover_s: f64,
    /// The main state of the last whole, fresh picture, and whether it changed after the command.
    last_state: Option<State>,
    state_changed: bool,
    /// The printer was out of sight for so long that a change may have been missed.
    pub unwatched: bool,
    last_at: Option<f64>,
    first_watch_at: Option<f64>,
    last_fresh_at: f64,
    any_end: bool,
}

impl StartHold {
    /// Of a command this process sent. `before` is the printer's state in the picture it rested on.
    pub fn sent(of: Started, now: f64, before: State, timing: &Timing) -> Self {
        Self {
            of: Some(of),
            sent_at: now,
            sent_here: true,
            start_known: true,
            recorded: true,
            counted: 0.0,
            required: timing.start_settle_seconds,
            other: None,
            settle_s: timing.start_settle_seconds,
            leftover_s: timing.leftover_end_seconds,
            last_state: Some(before),
            state_changed: false,
            unwatched: false,
            last_at: None,
            first_watch_at: None,
            last_fresh_at: now,
            any_end: false,
        }
    }

    /// Of a command another process sent, or may have sent, `age_s` ago. That time counts as waited
    /// already, so the first whole, fresh picture without the print may settle it.
    pub fn rebuilt(of: Option<Started>, now: f64, age_s: f64, timing: &Timing) -> Self {
        let (settle_s, leftover_s) = (timing.start_settle_seconds, timing.leftover_end_seconds);
        Self {
            of,
            sent_at: now - age_s,
            sent_here: false,
            start_known: false,
            recorded: false,
            counted: 0.0,
            required: (settle_s - age_s).max(0.0),
            other: None,
            settle_s,
            leftover_s,
            last_state: None,
            state_changed: false,
            unwatched: true,
            last_at: None,
            first_watch_at: None,
            last_fresh_at: now - age_s,
            any_end: false,
        }
    }

    /// With `EVIDENCE_OF_AN_EARLIER_PRINT` planted, every end that names the file is this print's.
    pub fn with(mut self, planted: &Planted) -> Self {
        self.any_end = planted.has(planted::EVIDENCE_OF_AN_EARLIER_PRINT);
        self
    }

    pub fn is_for(&self, job: &str) -> bool {
        self.of.as_ref().is_some_and(|of| of.job == job)
    }

    /// The relay says the start was granted `age_s` ago, by its own clock. A hold from the note, which
    /// counts only what it watched, counts from there instead: the time before the first picture it
    /// watched is taken as waited. Never later than it already counts.
    pub fn take_age(&mut self, age_s: f64, now: f64) {
        let granted_at = now - age_s;
        let before = (self.first_watch_at.unwrap_or(now) - granted_at).max(0.0);
        self.sent_at = self.sent_at.min(granted_at);
        self.required = self.required.min((self.settle_s - before).max(0.0));
    }

    /// Whether an end that names the file, never seen going, is the end of this print. Soon after the
    /// command it is one left over from the print before, since no print ends that fast. Later it is
    /// this one's when the state changed after the command. A connector that could not watch all
    /// through cannot tell the two apart, and takes the end once the command is so old that a printer
    /// not showing the print would be taken not to have started it: a real end is never waited on for
    /// ever.
    fn end_counts(&self, now: f64) -> bool {
        let age = now - self.sent_at;
        if self.any_end {
            return true;
        }
        age >= self.leftover_s && (self.state_changed || (self.unwatched && age >= self.settle_s))
    }

    /// Take one picture into account, `fresh` when it is whole and fresh. None while nothing is settled.
    ///
    /// The time since the last look counts only when that look is recent: through a longer gap nobody
    /// watched, and the printer may have been silent. `asked_s` is what the wait itself spent since then
    /// asking PenguinSlicer: it was watching, so that time does not make the gap too long.
    pub fn watch(&mut self, picture: &Picture, now: f64, fresh: bool, asked_s: f64) -> Option<Outcome> {
        let since = self.last_at.map_or(0.0, |at| (now - at).max(0.0));
        let since = if since > limits::seconds(FRESH_REPORT_S) + asked_s.max(0.0) { 0.0 } else { since };
        self.first_watch_at.get_or_insert(now);
        self.last_at = Some(now);
        let state = picture.state;
        if !fresh || state == State::Unrecognised {
            self.unwatched |= now - self.last_fresh_at >= self.leftover_s;
            return None;
        }
        self.last_fresh_at = now;
        self.state_changed |= self.last_state.is_some_and(|last| last != state);
        self.last_state = Some(state);
        let going = is_going(state);
        let ours = match &self.of {
            Some(of) => reports_file(&picture.file, &picture.job_name, &of.name),
            // Any print going shows that the printer moved on. The next job's own look refuses a busy
            // printer.
            None => going,
        };
        if ours && going {
            return Some(Outcome::Going);
        }
        if ours && matches!(state, State::Finished | State::Error) && self.end_counts(now) {
            return Some(Outcome::Ended);
        }
        // Idle, another file, or an end that names the file and is not this print's.
        self.counted += since;
        if going && !picture.file.is_empty() {
            self.other = Some(picture.clone());
        }
        (self.counted >= self.required).then_some(Outcome::NoPrint)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const NAME: &str = "part-j8f3a2c1.gcode.3mf";
    const OTHER: &str = "other.gcode.3mf";

    fn of() -> Started {
        Started { job: "j8f3a2c1".into(), name: NAME.into() }
    }

    fn picture(state: State, file: &str) -> Picture {
        Picture { state, file: file.into(), whole: true, ..Picture::default() }
    }

    /// A hold and its clock, watched every two seconds as the wait does.
    struct Watched {
        hold: StartHold,
        now: f64,
    }

    impl Watched {
        fn sent(before: State) -> Self {
            Self { hold: StartHold::sent(of(), 1000.0, before, &Timing::default()), now: 1000.0 }
        }

        fn rebuilt(age_s: f64) -> Self {
            let hold = StartHold::rebuilt(Some(of()), 1000.0, age_s, &Timing::default());
            Self { hold, now: 1000.0 }
        }

        /// What settles it, and after how long, when the printer shows this for so many seconds.
        fn shows(&mut self, state: State, file: &str, seconds: f64) -> Option<(Outcome, f64)> {
            let until = self.now + seconds;
            while self.now < until {
                let fresh = state != State::Unreachable;
                if let Some(outcome) = self.hold.watch(&picture(state, file), self.now, fresh, 0.0) {
                    return Some((outcome, self.now - self.hold.sent_at));
                }
                self.now += 2.0;
            }
            None
        }
    }

    #[test]
    fn a_print_seen_going_settles_it_at_once() {
        for state in [State::Running, State::Paused] {
            for file in [NAME, "part-j8f3a2c1"] {
                assert_eq!(Watched::sent(State::Idle).shows(state, file, 1.0), Some((Outcome::Going, 0.0)));
            }
        }
    }

    #[test]
    fn whole_fresh_pictures_without_the_print_settle_it_after_the_settle_time() {
        assert_eq!(Watched::sent(State::Idle).shows(State::Idle, "", 600.0), Some((Outcome::NoPrint, 300.0)));
        let mut other = Watched::sent(State::Idle);
        assert_eq!(other.shows(State::Running, OTHER, 600.0), Some((Outcome::NoPrint, 300.0)));
        assert_eq!(other.hold.other.unwrap().file, OTHER);
    }

    #[test]
    fn silence_is_never_counted_and_neither_is_a_state_not_known() {
        for state in [State::Unreachable, State::Unrecognised] {
            let mut held = Watched::sent(State::Idle);
            assert_eq!(held.shows(state, "", 5000.0), None);
            assert_eq!(held.hold.counted, 0.0);
            // The look after the silence does not count it either.
            assert_eq!(held.shows(State::Idle, "", 290.0), None);
        }
    }

    #[test]
    fn a_gap_that_nobody_watched_does_not_count_but_one_spent_asking_does() {
        let mut hold = Watched::sent(State::Idle).hold;
        let idle = picture(State::Idle, "");
        hold.watch(&idle, 1000.0, true, 0.0);
        hold.watch(&idle, 1015.0, true, 0.0);
        assert_eq!(hold.counted, 15.0);
        hold.watch(&idle, 1031.0, true, 0.0);
        assert_eq!(hold.counted, 15.0);
        hold.watch(&idle, 1051.0, true, 18.0);
        assert_eq!(hold.counted, 35.0);
    }

    #[test]
    fn an_end_left_over_from_the_print_before_is_not_this_ones() {
        // It stays as it was before the command: never evidence.
        let mut stays = Watched::sent(State::Finished);
        assert_eq!(stays.shows(State::Finished, NAME, 600.0), Some((Outcome::NoPrint, 300.0)));
        // It comes after the command, and counts only once no print could have ended so fast.
        let mut comes = Watched::sent(State::Idle);
        assert_eq!(comes.shows(State::Error, NAME, 600.0), Some((Outcome::Ended, 120.0)));
    }

    #[test]
    fn a_connector_that_lost_the_printer_takes_an_end_once_the_command_is_old() {
        let mut lost = Watched::sent(State::Finished);
        assert_eq!(lost.shows(State::Unreachable, "", 130.0), None);
        assert_eq!(lost.shows(State::Finished, NAME, 600.0), Some((Outcome::Ended, 300.0)));
        // A shorter silence hides nothing.
        let mut short = Watched::sent(State::Finished);
        assert_eq!(short.shows(State::Unreachable, "", 100.0), None);
        assert!(matches!(short.shows(State::Finished, NAME, 600.0), Some((Outcome::NoPrint, _))));
    }

    #[test]
    fn a_rebuilt_hold_counts_the_time_since_the_grant() {
        assert_eq!(Watched::rebuilt(100.0).shows(State::Idle, "", 600.0), Some((Outcome::NoPrint, 300.0)));
        assert_eq!(Watched::rebuilt(400.0).shows(State::Idle, "", 1.0), Some((Outcome::NoPrint, 400.0)));
        assert_eq!(Watched::rebuilt(400.0).shows(State::Finished, NAME, 1.0), Some((Outcome::Ended, 400.0)));
        assert_eq!(Watched::rebuilt(0.0).shows(State::Finished, NAME, 600.0), Some((Outcome::Ended, 300.0)));
    }

    #[test]
    fn a_note_takes_the_grants_age_and_never_waits_longer_for_it() {
        // Not watched yet: all of the age counts.
        let mut held = Watched::rebuilt(0.0);
        held.hold.take_age(250.0, 1000.0);
        assert_eq!((held.hold.required, held.hold.sent_at), (50.0, 750.0));
        held.hold.take_age(10.0, 1000.0);
        assert_eq!((held.hold.required, held.hold.sent_at), (50.0, 750.0));
        // Watched for 40 s: what it counted since is its own.
        let mut held = Watched::rebuilt(0.0);
        assert_eq!(held.shows(State::Idle, "", 40.0), None);
        held.hold.take_age(140.0, 1040.0);
        assert_eq!((held.hold.required, held.hold.counted), (200.0, 38.0));
    }

    #[test]
    fn a_damaged_note_holds_until_any_print_goes_or_none_does_for_the_settle_time() {
        let hold =
            || Watched { hold: StartHold::rebuilt(None, 1000.0, 0.0, &Timing::default()), now: 1000.0 };
        assert_eq!(hold().shows(State::Running, OTHER, 1.0), Some((Outcome::Going, 0.0)));
        assert_eq!(hold().shows(State::Finished, OTHER, 600.0), Some((Outcome::NoPrint, 300.0)));
        assert!(!hold().hold.is_for("j8f3a2c1"));
    }
}
