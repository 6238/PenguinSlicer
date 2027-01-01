//! The connector whole, from `__main__.py` (`_run_locked`): the parts put together on this computer's own
//! clock, threads and network, run until someone stops them. `wire.rs` puts the same parts together on the
//! harness's.

use std::panic::{AssertUnwindSafe, catch_unwind};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, OnceLock, Weak};

use serde_json::{Value, json};

use crate::camera_pictures::{self, CameraPictures, Held};
use crate::connection_check::PrinterCheck;
use crate::connections::Waits;
use crate::connections::port::Connections;
use crate::connections::prusalink::PrusaLinkPort;
use crate::log_file::LogFile;
use crate::observe::this_computer::ThisComputer;
use crate::pairing;
use crate::paths::{self, Home};
use crate::planted::Planted;
use crate::ports::{Chance, Clock, Fault, Http, Runners, Stop, Tell};
use crate::printer_messages::PrinterMessages;
use crate::printer_run::made_by;
use crate::relay_client::over_https::Https;
use crate::relay_client::{RelayClient, RelayError};
use crate::run_loop::{Around, RunLoop};
use crate::settings::{Printer, Settings};
use crate::settings_writer::SettingsWriter;
use crate::starting::{self, Looks, tell_started, tell_stopped};
use crate::system::{NoPoints, SystemChance, Threads, fault_of, last_place};
use crate::telemetry::{Sender, Telemetry, fields, round};
use crate::telling::Teller;
use crate::timing::Timing;
use crate::typed::Typed;
use crate::update::InPlace;
use crate::update_when_idle::{self, Served, Taking, UpdateWhenIdle};
use crate::{camera_reader, computer, looking, screen, update, version};

/// What a run is started with.
pub struct Start {
    /// The settings folder, whose lock is held.
    pub home: PathBuf,
    pub settings: Settings,
    pub timing: Timing,
    pub typed: Typed,
    /// How the look for a newer program went (`update::GoesOn`).
    pub fetched: Option<Result<(), String>>,
    pub clock: Arc<dyn Clock>,
    /// What Ctrl-C asks.
    pub stop: Stop,
    /// This program in its file, for the update while it runs. None when it has no code id.
    pub update: Option<Updating>,
    /// This run goes on where the one before it left off, for an update.
    pub after_update: bool,
}

/// What an update of this run needs.
pub struct Updating {
    pub own: Served,
    pub program: PathBuf,
    pub waits: update::Waits,
    /// The program that did not start in the place of this one.
    pub not_started: Option<String>,
}

/// How a run ended.
pub enum Ended {
    Stopped,
    /// The program of this code id is in the place of this one, and is to start.
    Replaced(String, InPlace),
}

/// A printer as a person knows it: by its name, else its model, else its address.
pub fn named(printer: &Printer) -> String {
    match (&*printer.name, &*printer.printer_model, &*printer.printer_ip) {
        ("", "", "") => "the printer".into(),
        ("", "", address) => format!("the printer at {address}"),
        ("", model, _) => made_by(printer, model),
        (name, ..) => name.to_owned(),
    }
}

/// The printers held, as the first line of a run names them.
fn all_named(settings: &Settings) -> String {
    let known: Vec<_> = settings.printers.iter().filter(|printer| !printer.unknown).collect();
    match known[..] {
        [] => "no printer yet".into(),
        [only] => named(only),
        _ => format!("{} printers", known.len()),
    }
}

/// The folders whose names no report holds: the connector's and the user's.
pub fn homes(home: &Path) -> Vec<PathBuf> {
    [Some(home.to_owned()), std::env::home_dir()].into_iter().flatten().collect()
}

/// This run's name in the reports.
pub fn boot(chance: &dyn Chance) -> String {
    chance.hex16()[..8].to_owned()
}

/// Run until `stop` is asked, or a newer program takes the place of this one. An error is why it could not
/// begin.
pub fn run(start: Start) -> Result<Ended, String> {
    let Start { home, mut settings, timing, typed, fetched, clock, stop, update, after_update } = start;
    let began = clock.now();
    let chance: Arc<dyn Chance> = Arc::new(SystemChance);
    let http: Arc<dyn Http> = Arc::new(Https::new(&settings.backend_url));
    let client = {
        let (http, timing) = (http.clone(), timing.clone());
        move |token: &str| {
            RelayClient::new(http.clone(), token, timing.request_seconds, timing.held_sync_seconds)
        }
    };
    let relay = Arc::new(client(&settings.token));
    let secrets = relay.secrets().clone();
    screen::hide(&secrets);
    let teller = |telemetry, settings: &Settings| {
        let log_file = LogFile::new(Home(home.clone()).logs());
        Teller::new(
            Box::new(screen::show),
            Some(log_file),
            telemetry,
            clock.clone(),
            secrets.clone(),
            settings,
        )
    };
    // The reports name the connector, so its id is settled before there are any.
    let first = teller(None, &settings);
    pairing::settle_connector_id(&home, &mut settings, &*chance, &*first);
    let downloads = Home(home.clone()).downloads();
    let messages = Arc::new(PrinterMessages::new(secrets.clone(), clock.clone()));
    let (boot, platform) = (boot(&*chance), computer::facts());
    let os = platform.get("os").and_then(Value::as_str).map(str::to_owned);
    let sender = Sender {
        connector: &settings.connector_id,
        boot: boot.clone(),
        platform,
        homes: homes(&home),
        folders: vec![downloads.clone(), std::env::temp_dir()],
    };
    let telemetry = Arc::new(Telemetry::new(
        relay.clone(),
        Some(messages.clone()),
        clock.clone(),
        chance.clone(),
        sender,
    ));
    let tell: Arc<dyn Tell> = teller(Some(telemetry.clone()), &settings);

    let stopped = |why| {
        let ran_s = round(clock.now() - began, 1);
        let text = format!("stopping ({why}) after {ran_s} s");
        tell_stopped(&*tell, &text, &telemetry, &home, why, ran_s);
    };
    // Whatever goes wrong before the loop runs is said, and told, as a start that failed.
    let failed = |fault: Fault| {
        tell.error("starting", &fault, None, None);
        stopped("error");
        format!("could not start: {}", screen::cleaned(&fault.message))
    };
    paths::own_folder(&downloads).map_err(|error| crate::commands::cannot_write(&home, &error))?;

    let code = version::code_words();
    tell.say(&format!(
        "The printer connector ({code}) is running for PenguinSlicer at {}, for {}.",
        settings.backend_url,
        all_named(&settings)
    ));
    let text = format!(
        "the printer connector ({code}) started for PenguinSlicer at {}; {} printer(s); files in {}",
        settings.backend_url,
        settings.printers.len(),
        home.display()
    );
    let mut more = fields(json!({ "code_of": version::code_id() }));
    if let Some(fetched) = &fetched {
        more.extend(fields(json!({"fetched": fetched.is_ok(), "fetch_error": fetched.as_ref().err()})));
    }
    tell_started(&*tell, &text, &settings, &home, more);

    let on_fault = {
        let (tell, shown) = (tell.clone(), AtomicBool::new(false));
        Arc::new(move |name: &str, said: &str| {
            // Once a run, since a fault may come again at each try.
            if !shown.swap(true, Ordering::SeqCst) {
                tell.say(
                    "Something went wrong inside the printer connector. It goes on. Its log file says what \
                     happened.",
                );
            }
            let fault = Fault { kind: "Panic".into(), message: said.to_owned(), place: last_place() };
            tell.error("other", &fault, None, Some(&format!("a fault in the work of {name}")));
        })
    };
    let runners: Arc<dyn Runners> = Arc::new(Threads::new(on_fault.clone()));
    let its_loop: Arc<OnceLock<Weak<RunLoop>>> = Arc::default();
    let made = catch_unwind(AssertUnwindSafe(|| {
        let pictures = CameraPictures::new(camera_pictures::Around {
            clock: clock.clone(),
            tell: tell.clone(),
            runners: runners.clone(),
            home: home.clone(),
            printer: {
                let its_loop = its_loop.clone();
                Box::new(move |id| {
                    let run = its_loop.get()?.upgrade()?.run_for(Some(id))?;
                    Some(Held { place: run.link.place(), lamp: run.link.clone() })
                })
            },
            send: {
                let relay = relay.clone();
                // A client of its own for each, so that a picture never holds up the loop's.
                Box::new(move |body, timeout_s| match client(&relay.token()).picture(body, timeout_s) {
                    // The loop's own sync acts on the last two.
                    Ok(_) | Err(RelayError::Removed { .. } | RelayError::TokenRejected) => Ok(()),
                    Err(error) => Err(error.kind().to_owned()),
                })
            },
            take: Box::new(camera_reader::take),
        });
        let writer = Arc::new(SettingsWriter::new(&home, settings.clone()));
        let start_printer = starting::start_printer(starting::Around {
            port: {
                let waits = Waits::new(&timing);
                Box::new(move |printer| match printer.is_prusa() {
                    true => Arc::new(PrusaLinkPort::new(waits, on_fault.clone())),
                    false => Arc::new(Connections::new(waits, on_fault.clone())),
                })
            },
            clock: clock.clone(),
            stop: stop.clone(),
            chance: chance.clone(),
            timing: timing.clone(),
            home: home.clone(),
            writer: writer.clone(),
            messages: Some(messages.clone()),
            looks: Some(Looks {
                network: Arc::new(ThisComputer),
                runner: runners.each_its_own("looking"),
                listen: Some(looking::announcements),
            }),
        });
        let update = update.map(|Updating { own, program, waits, not_started }| {
            let (address, built) = (settings.backend_url.clone(), own.built.clone());
            UpdateWhenIdle::new(update_when_idle::Around {
                own,
                take: Arc::new(Taking { address, program, built, waits }),
                runner: runners.each_its_own("update"),
                clock: clock.clone(),
                chance: chance.clone(),
                tell: tell.clone(),
                timing: timing.clone(),
                not_started,
            })
        });
        let run_loop = RunLoop::new(Around {
            home: home.clone(),
            writer,
            relay: relay.clone(),
            clock: clock.clone(),
            stop: stop.clone(),
            instance: chance.hex16(),
            chance: chance.clone(),
            tell: tell.clone(),
            check: Arc::new(PrinterCheck::new(&timing)),
            timing: timing.clone(),
            runners: runners.clone(),
            points: Arc::new(NoPoints),
            pair: typed.say("pair"),
            start_printer,
            looked: Arc::new(|_| {}),
            planted: Planted::default(),
            held_sync: Some(runners.each_its_own("held sync")),
            run_facts: Some((boot, os)),
            telemetry: Some(telemetry.clone()),
            messages: Some(messages.clone()),
            pictures: Some(pictures),
            update: update.clone(),
            after_update,
        });
        let _ = its_loop.set(Arc::downgrade(&run_loop));
        run_loop.connect();
        (run_loop, update)
    }));
    let (run_loop, update) = made.map_err(|panic| failed(fault_of(&*panic)))?;
    run_loop.run_forever();
    run_loop.stop();
    run_loop.shutdown();
    // For an update too: PenguinSlicer knows no other word for a stop on purpose, and the note before
    // it says which program comes.
    stopped("signal");
    Ok(update
        .and_then(|update| update.taken())
        .map_or(Ended::Stopped, |(code, new)| Ended::Replaced(code, new)))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_first_line_names_the_printers() {
        let printer = |name: &str, model: &str, address: &str| Printer {
            name: name.into(),
            printer_model: model.into(),
            printer_ip: address.into(),
            ..Printer::default()
        };
        let line = |printers: &[Printer]| {
            all_named(&Settings { printers: printers.to_vec(), ..Settings::default() })
        };
        assert_eq!(line(&[]), "no printer yet");
        assert_eq!(line(&[printer("Shop", "H2S", "192.0.2.5")]), "Shop");
        assert_eq!(line(&[printer("", "H2S", "192.0.2.5")]), "Bambu Lab H2S");
        assert_eq!(line(&[printer("", "", "192.0.2.5")]), "the printer at 192.0.2.5");
        assert_eq!(line(&[printer("", "", "")]), "the printer");
        let unknown = Printer { unknown: true, ..printer("Gone", "", "") };
        assert_eq!(line(std::slice::from_ref(&unknown)), "no printer yet");
        assert_eq!(line(&[unknown, printer("One", "", ""), printer("Two", "", "")]), "2 printers");
    }
}
