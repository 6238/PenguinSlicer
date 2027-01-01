//! The commands: `run`, also when none is typed, `pair`, `status` and `version`. `run` brings the program
//! up to date before anything else, so that a fault in the rest is mended by the next start.

use std::ffi::OsString;
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::time::Duration;

use crate::joined::Ended;
use crate::ports::{Clock, Stop};
use crate::run_lock::{NotTaken, RunLock};
use crate::screen::{say, show};
use crate::settings::{self, NotRead, Settings};
use crate::system::{SystemChance, SystemClock};
use crate::timing::Timing;
use crate::typed::Typed;
use crate::update::{self, GoesOn, InPlace, NotStarted, Started, Waits};
use crate::update_when_idle::Served;
use crate::{interrupt, joined, limits, pair, pairing, settings_writer, status, swap, trial, version};

/// The settings folder, beside the program, as either connector keeps it.
const SETTINGS_FOLDER: &str = "printer-connector";

pub const FAILED: u8 = 1;
const REFUSED: u8 = 2;

/// The longest a `pair` that has written the settings takes to end, far more than it needs.
const PAIR_ENDS_S: f64 = 10.0;
/// The Python connector's words when another run holds the lock.
pub const RUN_TWICE: &str = "The printer connector is already running from this folder, in \
    another window. Leave that one running, or stop it there first.";

const HELP: &str = "PenguinSlicer's printer connector

  penguinslicer-connector            start it
  penguinslicer-connector pair       show a new pairing code; the printers stay
  penguinslicer-connector status     check the printers and PenguinSlicer
  penguinslicer-connector version    say which code this is

Option:
  --backend ADDRESS   the PenguinSlicer to use, when there are no settings yet";

/// What was typed after the command. The intervals are for the tests, and the help names none.
#[derive(Debug, Default)]
struct Asked {
    backend: Option<String>,
    home: Option<PathBuf>,
    waits: Waits,
    timing: Timing,
}

/// Run what was typed; the program's status.
pub fn main(given: &[OsString]) -> u8 {
    let words: Vec<String> = given.iter().map(|word| word.to_string_lossy().into_owned()).collect();
    let (command, mut options) = match words.split_first() {
        Some((first, options)) if !first.starts_with("--") || first == "--version" || first == "--help" => {
            (&**first, options)
        }
        _ => ("run", &words[..]),
    };
    let command: fn(Asked, &[OsString], PathBuf) -> u8 = match command {
        // All else after `version` is ignored, by every program ever released.
        "version" if options.first().is_some_and(|option| option == trial::OPTION) => {
            options = &options[1..];
            show_the_trial
        }
        "version" | "--version" => {
            println!("{}", version::words());
            return 0;
        }
        "help" | "--help" | "-h" => {
            println!("{HELP}");
            return 0;
        }
        "run" => run,
        "pair" => show_a_new_code,
        "status" => show_the_status,
        other => return refused(&format!("{other} is not a command or an option of the printer connector")),
    };
    match (parse(options), own_file()) {
        (Err(wrong), _) => refused(&wrong),
        (_, Err(error)) => {
            say(&format!("error: the printer connector cannot find its own file ({error})"));
            FAILED
        }
        (Ok(asked), Ok(program)) => command(asked, given, program),
    }
}

fn refused(wrong: &str) -> u8 {
    say(&format!("error: {wrong}"));
    println!("{HELP}");
    REFUSED
}

fn parse(options: &[String]) -> Result<Asked, String> {
    let mut asked = Asked::default();
    if limits::off() {
        asked.timing.without_limits();
    }
    let mut left = options.iter();
    while let Some(typed) = left.next() {
        let (name, mut value) = match typed.split_once('=') {
            Some((name, value)) => (name, Some(value.to_owned())),
            None => (typed.as_str(), None),
        };
        if !name.starts_with("--") {
            return Err(format!("{typed} is not a command or an option of the printer connector"));
        }
        let mut value =
            || value.take().or_else(|| left.next().cloned()).ok_or(format!("{name} needs a value"));
        match name {
            "--backend" => {
                let address = value()?;
                if !settings::is_address(&address) {
                    return Err(not_an_address(&address));
                }
                asked.backend = Some(settings::normalized(&address).to_owned());
            }
            "--home" => asked.home = Some(PathBuf::from(value()?)),
            "--update-silence-seconds" => asked.waits.silence = seconds(&value()?)?,
            "--update-whole-seconds" => asked.waits.whole = seconds(&value()?)?,
            "--update-first-start-seconds" => asked.waits.first_start = seconds(&value()?)?,
            _ => {
                let taken = Timing::default().option(name, "1").is_some();
                if !taken {
                    return Err(format!("{typed} is not a command or an option of the printer connector"));
                }
                asked.timing.option(name, &value()?).unwrap_or(Ok(()))?;
            }
        }
    }
    Ok(asked)
}

fn not_an_address(address: &str) -> String {
    format!(
        "{address} is not an address of PenguinSlicer: it must be http:// or https:// with a host, an optional \
         port and no path"
    )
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

/// The settings folder: the one beside the program, unless a test gives another.
fn home_of(asked: &Asked, program: &Path) -> PathBuf {
    asked.home.clone().unwrap_or_else(|| program.with_file_name(SETTINGS_FOLDER))
}

/// Why this connector does not start for `backend`, when its settings are for another: a token is never
/// pointed at another PenguinSlicer.
fn for_another(settings: &Settings, asked: &Asked, home: &Path) -> Option<String> {
    let backend = asked.backend.as_ref()?;
    let held = &settings.backend_url;
    (!held.is_empty() && !settings::same_address(held, backend)).then(|| {
        format!(
            "error: the settings in {} are for PenguinSlicer at {held}, not {backend}. Start the printer \
             connector without --backend, or from another folder.",
            home.join(settings::FILE).display()
        )
    })
}

/// PenguinSlicer's address for a start: the settings', else the one typed, else the built-in one.
fn address_of(asked: &Asked, read: &Result<Settings, NotRead>) -> String {
    let in_settings = read.as_ref().ok().map(|settings| &*settings.backend_url);
    in_settings
        .filter(|url| settings::is_address(url))
        .or(asked.backend.as_deref())
        .unwrap_or(settings::BUILT_IN_ADDRESS)
        .to_owned()
}

/// The trial of this program by the one it is to replace.
fn show_the_trial(asked: Asked, _: &[OsString], program: PathBuf) -> u8 {
    let home = home_of(&asked, &program);
    let answer = update::answers(&address_of(&asked, &settings::read(&home)));
    println!("{}\n{}", version::words(), trial::words(&home, answer));
    0
}

fn run(asked: Asked, given: &[OsString], program: PathBuf) -> u8 {
    interrupt::listen();
    let home = home_of(&asked, &program);
    let read = settings::read(&home);
    if let Some(why) = read.as_ref().ok().and_then(|settings| for_another(settings, &asked, &home)) {
        say(&why);
        return REFUSED;
    }
    let lock = match take_lock(&home, RUN_TWICE) {
        Ok(lock) => lock,
        Err(status) => return status,
    };
    swap::remove_leftovers(&program);
    let address = address_of(&asked, &read);
    let started = Started { program, given: given.to_vec(), home };
    let from_update = std::env::var_os(swap::FROM_UPDATE).is_some();
    let went_on = if from_update {
        say("The printer connector is up to date.");
        Some(GoesOn { lock, fetched: Some(Ok(())), faulty: None })
    } else {
        update::run(&address, &started, asked.waits, lock)
    };
    let Some(mut goes_on) = went_on else {
        say(RUN_TWICE);
        return FAILED;
    };
    let mut after_update = from_update;
    loop {
        let (code, in_place, lock) = match run_once(&asked, &started, &address, goes_on, after_update) {
            Ok(replaced) => replaced,
            Err(status) => return status,
        };
        interrupt::ends();
        if interrupt::asked() {
            return 0;
        }
        say("The printer connector is updating itself to a new version. It starts again at once.");
        let NotStarted { lock, reason, lost } = in_place.start(given, lock);
        say(&match &lost {
            Some(at) => update::lost_words(at),
            None => update::not_updated_words(&reason),
        });
        let Some(lock) = lock else {
            say(RUN_TWICE);
            return FAILED;
        };
        goes_on = GoesOn { lock, fetched: Some(Err(reason)), faulty: Some(code) };
        after_update = true;
    }
}

/// Run until the connector stops, its status then the error, or until a newer program is in the place of
/// this one: its code, and the lock still held.
fn run_once(
    asked: &Asked,
    started: &Started,
    address: &str,
    GoesOn { lock, fetched, faulty }: GoesOn,
    after_update: bool,
) -> Result<(String, InPlace, RunLock), u8> {
    let (home, program) = (&*started.home, &*started.program);
    let stop = Stop::default();
    let clock: Arc<dyn Clock> = Arc::new(SystemClock::new(stop.clone()));
    let typed = Typed::of(program);
    interrupt::asks(&stop);
    let look_s = asked.timing.settings_look_seconds;
    let Some((settings, lock)) = settings_to_run(home, address, &typed, look_s, &*clock, &stop, lock)? else {
        return Err(0);
    };
    if !settings::is_address(&settings.backend_url) {
        say(&format!(
            "error: the settings in {} hold no address for PenguinSlicer that the printer connector can use. \
             Run {} again, then start the printer connector again.",
            home.join(settings::FILE).display(),
            typed.say("pair")
        ));
        return Err(REFUSED);
    }
    if let Some(why) = for_another(&settings, asked, home) {
        say(&why);
        return Err(REFUSED);
    }
    let update = Served::own().map(|own| joined::Updating {
        own,
        started: started.clone(),
        waits: asked.waits,
        faulty,
    });
    let (home, timing) = (home.to_owned(), asked.timing.clone());
    match joined::run(joined::Start {
        home,
        settings,
        timing,
        typed,
        fetched,
        clock,
        stop,
        update,
        after_update,
    }) {
        Ok(Ended::Replaced(code, in_place)) => Ok((code, in_place, lock)),
        Ok(Ended::Stopped) => Err(0),
        Err(why) => {
            say(&format!("error: {why}"));
            Err(FAILED)
        }
    }
}

/// The settings to run with: new ones where there are none, and damaged ones once someone has mended them.
/// The lock is let go meanwhile, so that `pair` can write new ones. None when the connector was stopped.
fn settings_to_run(
    home: &Path,
    address: &str,
    typed: &Typed,
    look_s: f64,
    clock: &dyn Clock,
    stop: &Stop,
    lock: RunLock,
) -> Result<Option<(Settings, RunLock)>, u8> {
    match settings::read(home) {
        Ok(settings) => return Ok(Some((settings, lock))),
        Err(NotRead::NotThere) => {
            let settings = Settings {
                backend_url: address.to_owned(),
                connector_id: pairing::new_connector_id(&SystemChance),
                ..Settings::default()
            };
            return match settings_writer::save(home, &settings) {
                Ok(()) => Ok(Some((settings, lock))),
                Err(error) => {
                    say(&format!("error: {}", cannot_write(home, &error)));
                    Err(FAILED)
                }
            };
        }
        Err(_) => drop(lock),
    }
    let told = |line: &str, again: bool| {
        if !again {
            say(line);
        }
    };
    let Some(settings) =
        settings_writer::wait_for_settings(home, clock, stop, (&typed.say("pair"), look_s), &told)
    else {
        return Ok(None);
    };
    Ok(lock_after_pair(home, look_s, limits::seconds(PAIR_ENDS_S), clock, stop)?.map(|lock| (settings, lock)))
}

/// The lock again, once the settings can be read. `pair` wrote them holding it, and holds it until it ends a
/// moment later: only a lock held for longer is another run's. None when the connector was stopped.
fn lock_after_pair(
    home: &Path,
    look_s: f64,
    ends_s: f64,
    clock: &dyn Clock,
    stop: &Stop,
) -> Result<Option<RunLock>, u8> {
    let began = clock.now();
    while !stop.asked() {
        match RunLock::take(home) {
            Err(NotTaken::HeldElsewhere) if clock.now() - began < ends_s => clock.sleep(look_s.min(0.5)),
            Ok(lock) => return Ok(Some(lock)),
            Err(not) => return Err(say_not_taken(home, RUN_TWICE, not)),
        }
    }
    Ok(None)
}

fn show_a_new_code(asked: Asked, _: &[OsString], program: PathBuf) -> u8 {
    let (home, typed) = (home_of(&asked, &program), Typed::of(&program));
    let running = format!(
        "The printer connector is running in another window. Stop it there first, then run {} again.",
        typed.say("pair")
    );
    let _lock = match take_lock(&home, &running) {
        Ok(lock) => lock,
        Err(status) => return status,
    };
    // Damaged settings are replaced by new ones.
    let before = settings::read(&home).unwrap_or_default();
    let held = Some(before.backend_url.clone()).filter(|url| !url.is_empty());
    let backend = asked.backend.or(held).unwrap_or_else(|| settings::BUILT_IN_ADDRESS.into());
    if !settings::is_address(&backend) {
        say(&format!("error: {}", not_an_address(&backend)));
        return REFUSED;
    }
    match pair::pair(&home, before, &backend, &typed, &SystemChance) {
        Ok(said) => {
            show(&said);
            0
        }
        Err(error) => {
            say(&format!("error: {}", cannot_write(&home, &error)));
            FAILED
        }
    }
}

fn show_the_status(asked: Asked, _: &[OsString], program: PathBuf) -> u8 {
    status::status(&home_of(&asked, &program), &Typed::of(&program), &show)
}

/// For a settings folder that cannot be made or written to.
pub fn cannot_write(home: &Path, error: &std::io::Error) -> String {
    format!(
        "the settings folder {} cannot be made or written to ({error}). Put the printer connector in a folder \
         you can write to, and start it from there.",
        home.display()
    )
}

/// The lock of the settings folder, or the status to end with, its reason said: `held` when another run
/// holds it.
fn take_lock(home: &Path, held: &str) -> Result<RunLock, u8> {
    RunLock::take(home).map_err(|not| say_not_taken(home, held, not))
}

fn say_not_taken(home: &Path, held: &str, not: NotTaken) -> u8 {
    match not {
        NotTaken::HeldElsewhere => say(held),
        NotTaken::CannotOpen(error) => say(&format!("error: {}", cannot_write(home, &error))),
    }
    FAILED
}

#[cfg(test)]
mod tests {
    use std::sync::Mutex;

    use super::*;
    use crate::fakes::{FakeClock, Folder};

    fn parsed(typed: &[&str]) -> Result<Asked, String> {
        parse(&typed.iter().map(|word| word.to_string()).collect::<Vec<_>>())
    }

    /// Both connectors keep it there: with another name a user of the Python one would pair again.
    #[test]
    fn the_settings_folder_is_beside_the_program_under_the_name_both_connectors_use() {
        let program = Path::new("folder").join("penguinslicer-connector");
        assert_eq!(home_of(&Asked::default(), &program), Path::new("folder").join("printer-connector"));
    }

    /// A `pair` writes the settings and holds the lock until it ends.
    #[test]
    fn a_run_that_waited_for_settings_lets_the_pair_that_wrote_them_end() {
        let folder = Folder::new();
        let clock = FakeClock::new();
        let of_pair = Mutex::new(Some(RunLock::take(folder.path()).unwrap()));
        clock.in_sleep(move |_| drop(of_pair.lock().unwrap().take()));
        assert!(matches!(
            lock_after_pair(folder.path(), 5.0, PAIR_ENDS_S, &*clock, &clock.stop),
            Ok(Some(_))
        ));
        assert_eq!(clock.slept(), [0.5]);

        // Another run does not end.
        let _held = RunLock::take(folder.path()).unwrap();
        let clock = FakeClock::new();
        assert!(matches!(
            lock_after_pair(folder.path(), 5.0, PAIR_ENDS_S, &*clock, &clock.stop),
            Err(FAILED)
        ));
        assert_eq!(clock.slept().iter().sum::<f64>(), PAIR_ENDS_S);
        clock.stop.ask();
        assert!(matches!(lock_after_pair(folder.path(), 5.0, PAIR_ENDS_S, &*clock, &clock.stop), Ok(None)));
    }

    #[test]
    fn the_options_of_a_start() {
        let asked = parsed(&[
            "--backend",
            "http://127.0.0.1:8600/",
            "--home=/x",
            "--update-silence-seconds",
            "0.5",
            "--tick-seconds=0.25",
            "--search-after-seconds",
            "1,2",
        ])
        .unwrap();
        assert_eq!(asked.backend.as_deref(), Some("http://127.0.0.1:8600"));
        assert_eq!(asked.home, Some(PathBuf::from("/x")));
        assert_eq!(asked.waits.silence, Duration::from_millis(500));
        assert_eq!((asked.timing.tick_seconds, asked.timing.search_after_seconds), (0.25, vec![1.0, 2.0]));
        for wrong in [
            &["--backend"][..],
            &["--backend", "nowhere"],
            &["--backwards"],
            &["walk"],
            &["--update-silence-seconds", "-1"],
            &["--update-silence-seconds", "soon"],
            &["--tick-seconds", "0"],
            &["--tick-seconds"],
            // A setting of the wire alone.
            &["--sync-seconds", "1"],
        ] {
            assert!(parsed(wrong).is_err(), "{wrong:?}");
        }
    }

    #[test]
    fn the_help_names_no_interval() {
        assert!(!HELP.contains("seconds") && HELP.contains("--backend"));
    }
}
