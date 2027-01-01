//! Printed files removed from the printer, from `file_removal.py`: which name may be removed, and what
//! became of each name PenguinSlicer gave.
//!
//! PenguinSlicer names the files, of jobs that have ended. That none is removed while it prints is the
//! connector's to see to, and so is that the name is one it wrote: only it sees the printer now.

use std::collections::{BTreeMap, BTreeSet, VecDeque};

use crate::ports::Removal;
use crate::print_names::{is_prusa_name, job_in_name, safe_file_name, strip_job_suffix, suffixed_name};
use crate::printer_link::State;
use crate::retrying;

/// The outcome told of a name this connector does not write.
pub const REFUSED_NAME: &str = "refused_name";

/// Whether the name is exactly one the connector writes on the printer: plain, safe on every system,
/// and ending in a job's id and `.gcode.3mf`, or `.gcode` for a Prusa.
pub fn own_name(name: &str) -> bool {
    let Some(job) = job_in_name(name) else { return false };
    let base = strip_job_suffix(name);
    (name.ends_with(".gcode.3mf") || is_prusa_name(&base))
        && safe_file_name(&base) == base
        && suffixed_name(&base, job) == name
}

/// No print is going or waiting. A state not known is not known to be free.
pub fn is_free(state: State) -> bool {
    matches!(state, State::Idle | State::Finished | State::Error)
}

/// How many of the files removed by their own jobs are remembered.
const MOST_GONE: usize = 50;

/// The names of the last sync's answer, and what became of each. One not given any more is forgotten.
#[derive(Debug, Default)]
pub struct Named {
    names: Vec<String>,
    /// Removed, or found not on the printer.
    done: BTreeSet<String>,
    refused: BTreeSet<String>,
    /// Tried and not confirmed.
    failed: BTreeMap<String, Failed>,
    /// Those that their own jobs removed, which PenguinSlicer may name only later.
    gone: VecDeque<String>,
}

#[derive(Debug)]
struct Failed {
    /// The wait after this failure, before its spread.
    wait_s: f64,
    /// It is tried again no sooner.
    due: f64,
}

impl Named {
    pub fn given(&mut self, names: Vec<String>) {
        self.done.retain(|name| names.contains(name));
        self.refused.retain(|name| names.contains(name));
        self.failed.retain(|name, _| names.contains(name));
        self.names = names;
    }

    fn is_gone(&self, name: &String) -> bool {
        self.done.contains(name) || self.gone.contains(name)
    }

    /// The name to act on now: first one not tried yet, then the one that is due the longest, so that one
    /// that cannot be removed keeps no other waiting.
    pub fn next(&self, now: f64) -> Option<&str> {
        let due = |name: &String| self.failed.get(name).map_or(f64::NEG_INFINITY, |failed| failed.due);
        self.names
            .iter()
            .filter(|name| !self.is_gone(name) && !self.refused.contains(*name) && due(name) <= now)
            .min_by(|one, other| due(one).total_cmp(&due(other)))
            .map(String::as_str)
    }

    pub fn refuse(&mut self, name: &str) {
        self.refused.insert(name.to_owned());
    }

    /// What became of a name given, tried until `now`. One not confirmed waits by the retry policy, from
    /// `first_wait_s` on, each wait spread by `spread`.
    pub fn tried(
        &mut self,
        name: &str,
        outcome: Removal,
        now: f64,
        first_wait_s: f64,
        spread: impl FnOnce(f64) -> f64,
    ) {
        if outcome == Removal::Unconfirmed {
            let wait_s =
                self.failed.get(name).map_or(first_wait_s, |failed| retrying::next_wait(failed.wait_s));
            self.failed.insert(name.to_owned(), Failed { wait_s, due: now + spread(wait_s) });
        } else {
            self.failed.remove(name);
            self.done.insert(name.to_owned());
        }
    }

    /// Its own job removed this file, or found it not on the printer.
    pub fn gone(&mut self, name: &str) {
        if self.gone.len() >= MOST_GONE {
            self.gone.pop_front();
        }
        self.gone.push_back(name.to_owned());
    }

    /// The sync body's `removed`.
    pub fn removed(&self) -> Vec<String> {
        self.names.iter().filter(|name| self.is_gone(name)).cloned().collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_a_name_the_connector_writes_is_its_own() {
        for name in ["part-j8f3a2c1.gcode.3mf", "a b-j1234567.gcode.3mf", "x-j1234567-j8f3a2c1.gcode.3mf"] {
            assert!(own_name(name), "{name}");
        }
        for name in [
            "part.gcode.3mf",
            "part-j8f3a2c1.3mf",
            "part-j8f3a2c1",
            "part-j8f3a2c.gcode.3mf.gcode.3mf",
            "part-J8F3A2C1.gcode.3mf",
            "../part-j8f3a2c1.gcode.3mf",
            "a/part-j8f3a2c1.gcode.3mf",
            "a\\part-j8f3a2c1.gcode.3mf",
            " part-j8f3a2c1.gcode.3mf",
            "-j8f3a2c1.gcode.3mf",
            ".x-j8f3a2c1.gcode.3mf",
            "a:b-j8f3a2c1.gcode.3mf",
            "",
        ] {
            assert!(!own_name(name), "{name}");
        }
    }

    #[test]
    fn a_name_is_settled_until_it_is_not_given_any_more() {
        let mut named = Named::default();
        let given = |names: &[&str]| names.iter().map(|name| (*name).to_owned()).collect::<Vec<_>>();
        let tried = |named: &mut Named, name, outcome| named.tried(name, outcome, 0.0, 1.0, |wait| wait);
        named.given(given(&["a", "b", "c", "d"]));
        tried(&mut named, "a", Removal::Removed);
        tried(&mut named, "b", Removal::Unconfirmed);
        named.refuse("c");
        assert_eq!((named.next(9.0), named.removed()), (Some("d"), given(&["a"])));
        tried(&mut named, "d", Removal::NotOnPrinter);
        assert_eq!((named.next(0.9), named.removed()), (None, given(&["a", "d"])));
        // Another answer changes nothing for the one not confirmed.
        named.given(given(&["a", "b", "c"]));
        assert_eq!((named.next(0.9), named.next(1.0)), (None, Some("b")));
        assert_eq!(named.removed(), given(&["a"]));
        named.given(vec![]);
        named.given(given(&["c"]));
        assert_eq!((named.next(0.0), named.removed()), (Some("c"), vec![]));
    }
}
