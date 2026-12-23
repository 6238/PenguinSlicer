//! The commands: `run`, also when none is typed, and `version`. `pair` and `status` wait for the
//! rest of the connector, and `run` ends once it has brought itself up to date, saying so.

use std::ffi::OsString;
use std::path::{Path, PathBuf};
use std::time::Duration;

use crate::run_lock::{NotTaken, RunLock};
use crate::screen::say;
use crate::settings::{self, NotRead};
use crate::update::{self, Waits};
use crate::{interrupt, swap, version};

/// The settings folder, beside the program, as either connector keeps it.
const SETTINGS_FOLDER: &str = "printer-connector";

const FAILED: u8 = 1;
const REFUSED: u8 = 2;
/// The end of everything this program cannot do yet.
pub const NOT_BUILT: u8 = 69;

/// The Python connector's words when another run holds the lock.
pub const RUN_TWICE: &str = "The printer connector is already running from this folder, in \
    another window. Leave that one running, or stop it there first.";
const CANNOT_PRINT: &str = "This printer connector cannot print yet, so it stops here. Use \
    connector.py for now.";

const HELP: &str = "PenguinSlicer's printer connector

  penguinslicer-connector            start it
  penguinslicer-connector version    say which code this is

Options of a start:
  --backend ADDRESS   the PenguinSlicer to use, when there are no settings yet";

/// What was typed after `run`. The intervals are for the tests, and the help names none.
#[derive(Debug, Default)]
struct Run {
    backend: Option<String>,
    home: Option<PathBuf>,
    waits: Waits,
}

/// Run what was typed; the program's status.
pub fn main(given: &[OsString]) -> u8 {
    let words: Vec<String> = given.iter().map(|word| word.to_string_lossy().into_owned()).collect();
    let first = words.first().map(String::as_str);
    match first {
        Some("version" | "--version") => {
            println!("{}", version::words());
            0
        }
        Some("help" | "--help" | "-h") => {
            println!("{HELP}");
            0
        }
        Some("pair" | "status") => {
            say(&format!(
                "error: this printer connector has no command {} yet. Use connector.py for now.",
                words[0]
            ));
            NOT_BUILT
        }
        _ => {
            let options = if first == Some("run") { &words[1..] } else { &words[..] };
            match parse(options) {
                Ok(asked) => run(asked, given),
                Err(wrong) => {
                    say(&format!("error: {wrong}"));
                    println!("{HELP}");
                    REFUSED
                }
            }
        }
    }
}

fn parse(options: &[String]) -> Result<Run, String> {
    let mut asked = Run::default();
    let mut left = options.iter();
    while let Some(typed) = left.next() {
        let (name, mut value) = match typed.split_once('=') {
            Some((name, value)) => (name, Some(value.to_owned())),
            None => (typed.as_str(), None),
        };
        let mut value =
            || value.take().or_else(|| left.next().cloned()).ok_or(format!("{name} needs a value"));
        match name {
            "--backend" => {
                let address = value()?;
                if !settings::is_address(&address) {
                    return Err(format!(
                        "{address} is not an address of PenguinSlicer: it must be http:// or https:// with a \
                         host, an optional port and no path"
                    ));
                }
                asked.backend = Some(settings::normalized(&address).to_owned());
            }
            "--home" => asked.home = Some(PathBuf::from(value()?)),
            "--update-silence-seconds" => asked.waits.silence = seconds(&value()?)?,
            "--update-whole-seconds" => asked.waits.whole = seconds(&value()?)?,
            "--update-first-start-seconds" => asked.waits.first_start = seconds(&value()?)?,
            _ => return Err(format!("{typed} is not a command or an option of the printer connector")),
        }
    }
    Ok(asked)
}

fn seconds(text: &str) -> Result<Duration, String> {
    text.parse()
        .ok()
        .and_then(|n| Duration::try_from_secs_f64(n).ok())
        .ok_or(format!("{text} is not a number of seconds"))
}

/// This program's own file, a link to it followed, so that an update replaces the program and
/// not the link.
fn own_file() -> std::io::Result<PathBuf> {
    let file = std::env::current_exe()?;
    // Windows' form of a path with its links followed is not one every program takes.
    if cfg!(windows) { Ok(file) } else { file.canonicalize() }
}

fn run(asked: Run, given: &[OsString]) -> u8 {
    interrupt::listen();
    let program = match own_file() {
        Ok(program) => program,
        Err(error) => {
            say(&format!("error: the printer connector cannot find its own file ({error})"));
            return FAILED;
        }
    };
    let home = asked.home.unwrap_or_else(|| program.with_file_name(SETTINGS_FOLDER));
    let read = settings::read(&home);
    let in_settings = read.as_ref().ok().map(|s| s.backend_url.as_str()).filter(|url| !url.is_empty());
    // A token is never pointed at another PenguinSlicer.
    if let (Some(held), Some(backend)) = (in_settings, &asked.backend)
        && !settings::same_address(held, backend)
    {
        say(&format!(
            "error: the settings in {} are for PenguinSlicer at {held}, not {backend}. Start the printer \
             connector without --backend, or from another folder.",
            home.join(settings::FILE).display()
        ));
        return REFUSED;
    }
    let lock = match take_lock(&home) {
        Ok(lock) => lock,
        Err(status) => return status,
    };
    swap::remove_leftovers(&program);
    let address = in_settings
        .filter(|url| settings::is_address(url))
        .or(asked.backend.as_deref())
        .unwrap_or(settings::BUILT_IN_ADDRESS);
    let _lock = if std::env::var_os(swap::FROM_UPDATE).is_some() {
        say("The printer connector is up to date.");
        lock
    } else {
        match update::run(address, &program, given, asked.waits, lock) {
            Some(lock) => lock,
            None => {
                say(RUN_TWICE);
                return FAILED;
            }
        }
    };
    if let Err(error) = read
        && error != NotRead::NotThere
    {
        say(&format!(
            "error: the settings in {} cannot be read: {error}",
            home.join(settings::FILE).display()
        ));
        return REFUSED;
    }
    say(CANNOT_PRINT);
    NOT_BUILT
}

/// The lock of the settings folder, or the status to end with, its reason said.
fn take_lock(home: &Path) -> Result<RunLock, u8> {
    RunLock::take(home).map_err(|not| {
        match not {
            NotTaken::HeldElsewhere => say(RUN_TWICE),
            NotTaken::CannotOpen(error) => say(&format!(
                "error: the settings folder {} cannot be made or written to ({error}). Put the printer \
                 connector in a folder you can write to, and start it from there.",
                home.display()
            )),
        }
        FAILED
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn parsed(typed: &[&str]) -> Result<Run, String> {
        parse(&typed.iter().map(|word| word.to_string()).collect::<Vec<_>>())
    }

    #[test]
    fn the_options_of_a_start() {
        let asked =
            parsed(&["--backend", "http://127.0.0.1:8600/", "--home=/x", "--update-silence-seconds", "0.5"])
                .unwrap();
        assert_eq!(asked.backend.as_deref(), Some("http://127.0.0.1:8600"));
        assert_eq!(asked.home, Some(PathBuf::from("/x")));
        assert_eq!(asked.waits.silence, Duration::from_millis(500));
        for wrong in [
            &["--backend"][..],
            &["--backend", "nowhere"],
            &["--backwards"],
            &["walk"],
            &["--update-silence-seconds", "-1"],
            &["--update-silence-seconds", "soon"],
        ] {
            assert!(parsed(wrong).is_err(), "{wrong:?}");
        }
    }

    #[test]
    fn the_help_names_no_interval() {
        assert!(!HELP.contains("seconds") && HELP.contains("--backend"));
    }
}
