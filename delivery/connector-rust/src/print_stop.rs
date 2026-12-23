//! A print stop, from `print_stop.py`: whether the stop message may go now, and what this process did
//! about each print stop.
//!
//! PenguinSlicer names a print stop at each sync until the print ends or the stop lapses. The message
//! goes to the printer at most once for each, and only by the rule here, which rests on what this
//! connector sees of the printer: PenguinSlicer cannot see that the watch of a print broke. Nothing is
//! kept on the disk. A restarted connector watches the print under another id, so it stops nothing it
//! was not asked to stop since.

use std::collections::VecDeque;

use crate::print_sighting::Sight;
use crate::relay_client::PrintStop;

/// The most print stops, or warning answers, that are remembered.
const ACTED_KEPT: usize = 50;

/// None when the stop message may go now for a print stop not acted on yet; else why not, in a word.
///
/// What is known of the printer is whole and fresh, a watch stands, and the stop names that watch; or it
/// names none, and this process started its job under that watch.
pub fn why_held(stop: &PrintStop, sight: &Sight) -> Option<&'static str> {
    if !sight.known {
        return Some("not_known");
    }
    let Some(watch) = &sight.watch else { return Some("no_print") };
    let meant = match &stop.watch {
        Some(named) => Some(named),
        None => {
            let started = sight.started_by_us.iter().find(|(job, _)| Some(job) == stop.job.as_ref());
            let Some((_, first)) = started else { return Some("not_started_here") };
            Some(first)
        }
    };
    (meant != Some(&watch.id)).then_some("another_watch")
}

/// What this process did about each print stop, or each warning answer: those it took, and whether the
/// message was handed over.
#[derive(Debug, Default)]
pub struct Acted {
    acted: VecDeque<(String, bool)>,
    /// The one PenguinSlicer gave in its last answer.
    pub last_given: Option<String>,
}

impl Acted {
    pub fn took(&self, id: &str) -> bool {
        self.acted.iter().any(|(own, _)| own == id)
    }

    /// Take it for good, `sent` when its message was handed over.
    pub fn take(&mut self, id: &str, sent: bool) {
        self.acted.retain(|(own, _)| own != id);
        self.acted.push_back((id.to_owned(), sent));
        if self.acted.len() > ACTED_KEPT {
            self.acted.pop_front();
        }
    }

    /// The one last given, when its message was handed over. Every sync names it, so none that is lost
    /// loses the word.
    pub fn sent(&self) -> Option<&str> {
        let given = self.last_given.as_deref()?;
        self.acted.iter().any(|(own, sent)| own == given && *sent).then_some(given)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::print_sighting::Watch;

    fn stop(watch: Option<&str>, job: Option<&str>) -> PrintStop {
        let [watch, job] = [watch, job].map(|text| text.map(str::to_owned));
        PrintStop { id: "s0".into(), watch, job, printer: None }
    }

    #[test]
    fn a_stop_goes_only_to_the_watch_it_is_meant_for() {
        let watch = Watch { id: "w1".into(), name: "a".into(), began: 0.0, job: None };
        let started_by_us = [("j1".to_owned(), "w1".to_owned()), ("j2".to_owned(), "w0".to_owned())];
        let sight = Sight { watch: Some(watch), known: true, started_by_us: started_by_us.into() };
        let unknown = Sight { known: false, ..sight.clone() };
        let nothing = Sight { watch: None, ..sight.clone() };
        for (stop, sight, why) in [
            (stop(Some("w1"), None), &sight, None),
            (stop(None, Some("j1")), &sight, None),
            // Named by its watch, the job says nothing.
            (stop(Some("w1"), Some("j9")), &sight, None),
            (stop(Some("w0"), Some("j1")), &sight, Some("another_watch")),
            (stop(None, Some("j2")), &sight, Some("another_watch")),
            (stop(None, Some("j9")), &sight, Some("not_started_here")),
            (stop(None, None), &sight, Some("not_started_here")),
            (stop(Some("w1"), None), &unknown, Some("not_known")),
            (stop(Some("w1"), None), &nothing, Some("no_print")),
        ] {
            assert_eq!(why_held(&stop, sight), why, "{stop:?}");
        }
    }

    #[test]
    fn a_stop_taken_is_remembered_and_named_while_it_is_given() {
        let mut acted = Acted::default();
        acted.last_given = Some("s1".into());
        assert_eq!((acted.took("s1"), acted.sent()), (false, None));
        acted.take("s1", false);
        assert_eq!((acted.took("s1"), acted.sent()), (true, None));
        acted.take("s1", true);
        assert_eq!(acted.sent(), Some("s1"));
        acted.last_given = None;
        assert_eq!(acted.sent(), None);
        for number in 0..ACTED_KEPT {
            acted.take(&format!("s1{number}"), true);
        }
        assert_eq!((acted.took("s1"), acted.took("s10")), (false, true));
    }
}
