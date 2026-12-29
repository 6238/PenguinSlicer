//! What a run makes for each printer, and what it reports of itself, from `__main__.py`
//! (`_start_printer`, `Both` and the notes of a start and a stop). The wire makes its connector with the
//! same, so that the tests of both halves run what `run` runs.

use std::path::{Path, PathBuf};
use std::sync::Arc;

use serde_json::json;

use crate::last_connection;
use crate::looking::{self, Hearing, Listen, Looking, Searcher};
use crate::observe::Network;
use crate::paths::Home;
use crate::ports::{Chance, Clock, Fields, PrinterEvent, PrinterPort, Runner, Stop, Tell};
use crate::printer_link::{self, Hears, PrinterLink, Unheard};
use crate::printer_messages::PrinterMessages;
use crate::run_loop::{Serving, StartPrinter};
use crate::settings::{self, Printer, Settings};
use crate::settings_writer::{Key, SettingsWriter};
use crate::telemetry::{self, Run, Telemetry, fields};
use crate::telling::PrinterTell;
use crate::timing::Timing;
use crate::watches::PrinterWatch;

const TYPED: &str = "typed";

type MakePort = dyn Fn(&Printer) -> Arc<dyn PrinterPort> + Send + Sync;

/// What every printer's link and looking stand on.
pub struct Around {
    /// Makes the connections to a printer, not yet begun.
    pub port: Box<MakePort>,
    pub clock: Arc<dyn Clock>,
    pub stop: Stop,
    pub chance: Arc<dyn Chance>,
    pub timing: Timing,
    pub home: PathBuf,
    pub writer: Arc<SettingsWriter>,
    /// None passes no message of a printer on.
    pub messages: Option<Arc<PrinterMessages>>,
    /// None never looks at the network, and takes no change of an address or an access code.
    pub looks: Option<Looks>,
}

pub struct Looks {
    pub network: Arc<dyn Network>,
    /// One that gives each piece of work a thread of its own (`each_its_own`).
    pub runner: Arc<dyn Runner>,
    /// Makes a printer's listener. None hears no announcement.
    pub listen: Option<fn() -> Listen>,
}

/// Makes the link of each printer, and its looking, with one search for all of them.
pub fn start_printer(around: Around) -> StartPrinter {
    let searcher = Arc::new(Searcher::default());
    Box::new(move |key, printer, tell| started(&around, &searcher, key, printer, tell))
}

fn started(
    around: &Around,
    searcher: &Arc<Searcher>,
    key: Key,
    printer: &Printer,
    tell: Arc<PrinterTell>,
) -> Serving {
    let found_by = Some(&*printer.printer_found_by).filter(|by| !by.is_empty()).unwrap_or(TYPED);
    let watch = (around.messages.is_some() || around.looks.is_some()).then(|| {
        let clock = around.clock.clone();
        Arc::new(PrinterWatch::new(tell.clone(), clock, &printer.printer_ip, found_by, &printer.name))
    });
    let hearing = around.looks.is_some().then(|| {
        let last = last_connection::load(&last_connection::path_in(&around.home, &printer.printer));
        Hearing::new(tell.clone(), around.clock.clone(), &around.timing, &printer.printer_serial, last)
    });
    let hears: Arc<dyn Hears> = match &watch {
        None => Arc::new(Unheard),
        Some(watch) => Arc::new(All {
            watch: watch.clone(),
            hearing: hearing.clone(),
            messages: around.messages.clone(),
            writer: around.writer.clone(),
            key,
        }),
    };
    let known = |text: &String| Some(text.clone()).filter(|text| !text.is_empty());
    let link = PrinterLink::new(
        printer_link::Around {
            port: (around.port)(printer),
            clock: around.clock.clone(),
            stop: around.stop.clone(),
            chance: around.chance.clone(),
            tell: tell.clone(),
            hears,
            whole_report_s: around.timing.whole_report_seconds,
            printer_wait_s: around.timing.printer_wait_seconds,
        },
        printer.place(),
        known(&printer.printer_model),
        known(&printer.name),
    );
    let looks = around.looks.as_ref().zip(watch.zip(hearing)).map(|(looks, (watch, hearing))| {
        Looking::new(looking::Around {
            hearing,
            link: link.clone(),
            watch,
            network: looks.network.clone(),
            tell,
            clock: around.clock.clone(),
            runner: looks.runner.clone(),
            settings: around.writer.clone(),
            key,
            timing: around.timing.clone(),
            home: around.home.clone(),
            listen: looks.listen.filter(|_| !printer.is_prusa()).map(|listen| listen()),
            searcher: searcher.clone(),
        })
    });
    Serving { link, looks }
}

/// Everyone who hears a printer beside its link.
struct All {
    watch: Arc<PrinterWatch>,
    hearing: Option<Arc<Hearing>>,
    messages: Option<Arc<PrinterMessages>>,
    writer: Arc<SettingsWriter>,
    key: Key,
}

impl Hears for All {
    fn event(&self, event: &PrinterEvent, report_age_s: Option<u64>) {
        self.watch.event(event, report_age_s);
        if let Some(hearing) = &self.hearing {
            hearing.event(event, report_age_s);
        }
    }

    /// With the printer's id as it is now: the printer of before is given one later.
    fn message(&self, payload: &[u8], at: f64) {
        if let Some(messages) = &self.messages {
            let printer = self.writer.printer(self.key).unwrap_or_default().printer;
            messages.arrived(payload, at, &printer);
        }
    }

    fn status(&self) {
        if let Some(hearing) = &self.hearing {
            hearing.status();
        }
    }

    fn without_printer(&self) {
        if let Some(hearing) = &self.hearing {
            hearing.without_printer();
        }
    }
}

// -- the run's own reports ------------------------------------------------------------------------------

/// The first report of a run, with how the one before ended, and this one's mark. `more` holds the fields
/// that only a released connector has: which code runs, and how it was fetched.
pub fn tell_started(tell: &dyn Tell, text: &str, settings: &Settings, home: &Path, more: Fields) {
    let running = Home(home.to_owned()).running();
    let model = settings.printers.first().map(|own| &own.printer_model).filter(|model| !model.is_empty());
    let mut of = fields(json!({
        "paired": !settings.token.is_empty(),
        "previous_run": telemetry::previous_run(&running),
        "relay_host": settings::host(&settings.backend_url),
        "printer_model": model,
    }));
    of.extend(more);
    tell.note("connector_started", text, of);
    telemetry::mark_run(&running, Run::Running);
}

/// The last report of a run, sent now with whatever waits, and its mark. `why` is `signal` or `error`.
pub fn tell_stopped(tell: &dyn Tell, text: &str, telemetry: &Telemetry, home: &Path, why: &str, ran_s: f64) {
    tell.note("connector_stopping", text, fields(json!({"why": why, "ran_s": ran_s})));
    telemetry.flush();
    telemetry::mark_run(&Home(home.to_owned()).running(), Run::Stopped);
}
