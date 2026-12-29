//! Printed files removed from the printer, from `file_removal.py`: which name may be removed, and what
//! became of each name PenguinSlicer gave.
//!
//! PenguinSlicer names the files, of jobs that have ended. That none is removed while it prints is the
//! connector's to see to, and so is that the name is one it wrote: only it sees the printer now.

use std::collections::BTreeSet;

use crate::ports::Removal;
use crate::print_names::{job_in_name, prusa_name, safe_file_name, strip_job_suffix, suffixed_name};
use crate::printer_link::State;

/// The outcome told of a name this connector does not write.
pub const REFUSED_NAME: &str = "refused_name";

/// Whether the name is exactly one the connector writes on the printer: plain, safe on every system,
/// and ending in a job's id and `.gcode.3mf`, or `.gcode` for a Prusa.
pub fn own_name(name: &str) -> bool {
    let Some(job) = job_in_name(name) else { return false };
    let base = strip_job_suffix(name);
    (name.ends_with(".gcode.3mf") || prusa_name(&base) == base)
        && safe_file_name(&base) == base
        && suffixed_name(&base, job) == name
}

/// No print is going or waiting. A state not known is not known to be free.
pub fn is_free(state: State) -> bool {
    matches!(state, State::Idle | State::Finished | State::Error)
}

/// The names of the last sync's answer, and what became of each. One not given any more is forgotten.
#[derive(Debug, Default)]
pub struct Named {
    names: Vec<String>,
    /// Removed, or found not on the printer.
    done: BTreeSet<String>,
    refused: BTreeSet<String>,
    /// Tried since the last answer and not confirmed. Tried again after the next.
    tried: BTreeSet<String>,
}

impl Named {
    pub fn given(&mut self, names: Vec<String>) {
        self.done.retain(|name| names.contains(name));
        self.refused.retain(|name| names.contains(name));
        self.tried.clear();
        self.names = names;
    }

    /// The first name still to act on.
    pub fn next(&self) -> Option<&str> {
        let settled = [&self.done, &self.refused, &self.tried];
        self.names.iter().find(|name| settled.iter().all(|set| !set.contains(*name))).map(String::as_str)
    }

    pub fn refuse(&mut self, name: &str) {
        self.refused.insert(name.to_owned());
    }

    pub fn tried(&mut self, name: &str, outcome: Removal) {
        let set = if outcome == Removal::Unconfirmed { &mut self.tried } else { &mut self.done };
        set.insert(name.to_owned());
    }

    /// The sync body's `removed`.
    pub fn removed(&self) -> Vec<String> {
        self.names.iter().filter(|name| self.done.contains(*name)).cloned().collect()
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
        named.given(given(&["a", "b", "c", "d"]));
        named.tried("a", Removal::Removed);
        named.tried("b", Removal::Unconfirmed);
        named.refuse("c");
        assert_eq!((named.next(), named.removed()), (Some("d"), given(&["a"])));
        named.tried("d", Removal::NotOnPrinter);
        assert_eq!((named.next(), named.removed()), (None, given(&["a", "d"])));
        // The next answer gives the one not confirmed another try.
        named.given(given(&["a", "b", "c"]));
        assert_eq!((named.next(), named.removed()), (Some("b"), given(&["a"])));
        named.given(vec![]);
        named.given(given(&["c"]));
        assert_eq!((named.next(), named.removed()), (Some("c"), vec![]));
    }
}
