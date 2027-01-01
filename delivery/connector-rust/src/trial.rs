//! The trial of a new program before it takes the place of this one: with its own code it reads the settings,
//! writing nothing and taking no lock, and has one answer from PenguinSlicer. So one that could do neither,
//! and could then not hear of a mended one either, is never put in place.
//!
//! It is the command `version` with `--trial` and what this one was started with. A program of before the
//! trial ignores all after `version`. What is said never changes its form, since the old program reads it
//! from a later one, and holds no secret: nothing of the settings is in it, and the request carries no token.

use std::path::Path;

use crate::settings::{self, NotRead};
use crate::update::NoNew;
use crate::version;

pub const OPTION: &str = "--trial";
const ANSWERED: &str = "PenguinSlicer answered";
const NO_ANSWER: &str = "no answer from PenguinSlicer: ";
/// Of a later program's words, as much as the screen's line takes.
const MAX_WORDS: usize = 200;

/// What a program could make of the settings in `home`.
fn settings_words(home: &Path) -> &'static str {
    match settings::read(home) {
        Ok(_) => "settings read",
        Err(NotRead::NotThere) => "settings not there",
        Err(_) => "settings not read",
    }
}

/// What the new program says after its code and its build time.
pub fn words(home: &Path, answer: Result<(), String>) -> String {
    let answer = answer.map_or_else(|reason| format!("{NO_ANSWER}{reason}"), |()| ANSWERED.to_owned());
    format!("{}\n{answer}", settings_words(home))
}

/// What the new program showed.
#[derive(Debug, PartialEq)]
pub enum Shown {
    /// It may take the place. With the build time it gives itself.
    Good(Option<String>),
    /// It did all but have an answer: whether that is its fault, this program's own question tells.
    NoAnswer(String),
}

/// Read what the program `code` said. `home` has this program's settings, and `own_built` is its build time.
pub fn read(said: &str, code: &str, home: &Path, own_built: Option<&str>) -> Result<Shown, NoNew> {
    let mut lines = said.lines();
    if lines.next() != Some(version::mark(code).as_str()) {
        return Err(NoNew::Failed("the new one is not the one PenguinSlicer named".to_owned()));
    }
    let built = lines.next().and_then(|line| line.strip_prefix("built "));
    let built = built.filter(|time| version::is_build_time(time));
    // An earlier release served again may be one of before the trial.
    let earlier = built.is_some_and(|built| own_built.is_some_and(|own| built < own));
    match (lines.next(), lines.next()) {
        (None, _) if earlier => Ok(Shown::Good(built.map(str::to_owned))),
        (Some(settings), Some(answer)) => {
            if settings != settings_words(home) {
                return Err(NoNew::Faulty("the new one could not read the settings".to_owned()));
            }
            if answer == ANSWERED {
                return Ok(Shown::Good(built.map(str::to_owned)));
            }
            let reason = answer.strip_prefix(NO_ANSWER).unwrap_or(answer);
            Ok(Shown::NoAnswer(reason.chars().take(MAX_WORDS).collect()))
        }
        _ => Err(NoNew::Faulty("the new one did not show that it works".to_owned())),
    }
}

/// The build time of a program that may take the place, by `try_it`, and by this program's own question
/// `asks` when the new one had no answer. It is tried again after that one, so that PenguinSlicer being away for
/// a moment is never laid at the new one.
pub fn judged(
    mut try_it: impl FnMut() -> Result<Shown, NoNew>,
    asks: impl FnOnce() -> Result<(), String>,
) -> Result<Option<String>, NoNew> {
    if let Shown::Good(built) = try_it()? {
        return Ok(built);
    }
    asks().map_err(NoNew::Failed)?;
    match try_it()? {
        Shown::Good(built) => Ok(built),
        Shown::NoAnswer(reason) => {
            Err(NoNew::Faulty(format!("the new one cannot reach PenguinSlicer: {reason}")))
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::fakes::Folder;

    const CODE: &str = "ba9876543210";
    const OWN: Option<&str> = Some("2026-12-23T16:00:00Z");

    fn said(built: &str, rest: &str) -> String {
        format!("{}\nbuilt {built}\n{rest}", version::mark(CODE))
    }

    #[test]
    fn a_program_that_read_the_settings_and_had_an_answer_is_good() {
        let folder = Folder::new();
        let later = "2026-12-24T16:00:00Z";
        let read = |said: &str| read(said, CODE, folder.path(), OWN);
        let good = Ok(Shown::Good(Some(later.to_owned())));
        assert_eq!(read(&said(later, &words(folder.path(), Ok(())))), good);
        let refused = words(folder.path(), Err("refused".to_owned()));
        assert_eq!(read(&said(later, &refused)), Ok(Shown::NoAnswer("refused".to_owned())));

        // This one can read them, and the new one could not.
        std::fs::write(folder.path().join(settings::FILE), "token = \"made-up\"\n").unwrap();
        assert!(matches!(
            read(&said(later, "settings not read\nPenguinSlicer answered")),
            Err(NoNew::Faulty(_))
        ));
        let whole = words(folder.path(), Ok(()));
        assert!(!whole.contains("made-up"));
        assert_eq!(read(&said(later, &whole)), good);
        // Nor can this one: then it is no fault of the new one's.
        std::fs::write(folder.path().join(settings::FILE), "token = ").unwrap();
        assert_eq!(read(&said(later, "settings not read\nPenguinSlicer answered")), good);
    }

    #[test]
    fn a_program_of_before_the_trial_is_taken_only_as_an_earlier_release() {
        let folder = Folder::new();
        let read = |built: &str| read(&said(built, ""), CODE, folder.path(), OWN);
        assert!(matches!(read("2026-12-22T16:00:00Z"), Ok(Shown::Good(Some(_)))));
        for built in ["2026-12-23T16:00:00Z", "2026-12-24T16:00:00Z", "at a time not known"] {
            assert!(matches!(read(built), Err(NoNew::Faulty(_))), "{built}");
        }
    }

    #[test]
    fn no_answer_is_the_new_ones_fault_only_when_this_one_has_one() {
        let no_answer = || Ok(Shown::NoAnswer("refused".to_owned()));
        let away = judged(no_answer, || Err("PenguinSlicer is away".to_owned()));
        assert_eq!(away, Err(NoNew::Failed("PenguinSlicer is away".to_owned())));
        assert!(matches!(judged(no_answer, || Ok(())), Err(NoNew::Faulty(_))));
        // Away for a moment, and back when this one asked.
        let mut turns = [Shown::Good(None), Shown::NoAnswer("refused".to_owned())].into_iter().rev();
        assert_eq!(judged(|| Ok(turns.next().unwrap()), || Ok(())), Ok(None));
    }
}
