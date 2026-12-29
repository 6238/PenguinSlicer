//! The command `status`, from `__main__.py` (`cmd_status`): what the settings hold, the connection check of
//! each printer, and what PenguinSlicer says of this connector. It may run beside a run: it takes no lock,
//! changes no file, and its reports go without the token, so that they never pass for the run's.

use std::path::Path;
use std::sync::Arc;

use serde_json::{Value, json};

use crate::connection_check::{self, Step};
use crate::connections::{Failure, prusalink};
use crate::joined::{boot, homes, named};
use crate::pairing::{self, shown};
use crate::paths::Home;
use crate::ports::{Clock, Http, Stop};
use crate::relay_client::over_https::Https;
use crate::relay_client::{RelayClient, RelayError};
use crate::settings::{self, NotRead, Printer, Settings};
use crate::system::{SystemChance, SystemClock};
use crate::system_check::{System, in_the_way_here};
use crate::telemetry::{Sender, Telemetry, fields};
use crate::timing::Timing;
use crate::typed::Typed;
use crate::{computer, version};

/// Show the status, line by line as it is known; the program's status.
pub fn status(home: &Path, typed: &Typed, show: &dyn Fn(&str)) -> u8 {
    let file = home.join(settings::FILE);
    let settings = match settings::read(home) {
        Ok(settings) => settings,
        Err(NotRead::NotThere) => {
            show(&format!("There are no settings at {}. Run {} first.", file.display(), typed.say("pair")));
            return 1;
        }
        Err(error) => {
            show(&format!(
                "The settings at {} cannot be read: {error}. Run {} again to write new ones.",
                file.display(),
                typed.say("pair")
            ));
            return 1;
        }
    };
    let waiting = pairing::load_code(&Home(home.to_owned()).pairing_code())
        .or_else(|| Some(settings.pairing_code.clone()).filter(|code| pairing::is_code(code)));
    let or = |text: &str, none: &str| if text.is_empty() { none.to_owned() } else { text.to_owned() };
    show(&format!("The printer connector ({})", version::code_words()));
    show(&format!("PenguinSlicer's address: {}", or(&settings.backend_url, "(none)")));
    show(&format!("the printer connector's id: {}", or(&settings.connector_id, "(none yet)")));
    show(&format!("pairing code: {}", waiting.as_deref().map_or("(none)".into(), shown)));
    show(&format!("token: {}", if settings.token.is_empty() { "not set" } else { "set" }));

    let clock: Arc<dyn Clock> = Arc::new(SystemClock::new(Stop::default()));
    let timing = Timing::default();
    let reachable = settings::is_address(&settings.backend_url);
    let http: Arc<dyn Http> = Arc::new(Https::new(&settings.backend_url));
    let client =
        |token: &str| RelayClient::new(http.clone(), token, timing.request_seconds, timing.held_sync_seconds);
    let reports = reports(home, &settings, Arc::new(client("")), clock.clone());
    let held: Vec<_> = settings.printers.iter().filter(|printer| !printer.printer_ip.is_empty()).collect();
    if held.is_empty() {
        show("printer: none yet; add one on the page, under Add a printer");
    }
    for printer in held {
        let unknown = if printer.unknown { " (PenguinSlicer has no record of it)" } else { "" };
        if printer.is_prusa() {
            show(&format!("printer IP: {}", printer.prusa_address()));
            show(&format!("printer: {}{unknown}", named(printer)));
            show(&format!("printer: {}", prusa(prusalink::log_in(&printer.place()))));
            continue;
        }
        show(&format!("printer IP: {}", printer.printer_ip));
        show(&format!("serial: {}", printer.printer_serial));
        show(&format!("printer: {}{unknown}", named(printer)));
        let steps = connection_check::check(&printer.place(), &in_the_way_here, &*clock, false);
        for step in &steps {
            reports.note("connection_checked", report(printer, step));
        }
        show("connection check:");
        for step in &steps {
            show(&format!("  {:<12} {}", step.words().0, step.name.title()));
        }
        let failure = connection_check::the_failure(&steps);
        let sentence = failure.and_then(|step| connection_check::sentence(step, &typed.say("status")));
        let passed = "answering; all six steps of the connection check passed".into();
        show(&format!("printer: {}", sentence.unwrap_or(passed)));
    }
    let of_penguinslicer = match (settings.token.is_empty(), waiting) {
        _ if !reachable => format!("the settings hold no address for it: run {} again", typed.say("pair")),
        (true, Some(code)) => format!(
            "not paired yet: waiting for the pairing code {} to be typed into PenguinSlicer, under Add a \
             printer connector",
            shown(&code)
        ),
        (true, None) => format!("not paired: run {} to show a pairing code", typed.say("run")),
        (false, _) => paired(client(&settings.token).ping(), !settings.printers.is_empty(), typed),
    };
    show(&format!("PenguinSlicer: {of_penguinslicer}"));
    if reachable {
        reports.flush();
    }
    0
}

/// What a Prusa's PrusaLink answered, in words.
fn prusa(answer: Result<(), Failure>) -> String {
    match answer {
        Ok(()) => "answering; PrusaLink took the username and password".into(),
        Err(Failure::AccessCode(_)) => "PrusaLink did not accept the username and password".into(),
        Err(Failure::NotPrusaLink(_)) => "what answers at its IP address is not PrusaLink".into(),
        Err(Failure::OtherPrusa(_)) => "PrusaLink at its IP address is another printer's".into(),
        Err(why) => format!("PrusaLink did not answer ({why})"),
    }
}

/// One step as its report.
fn report(printer: &Printer, step: &Step) -> crate::ports::Fields {
    let (outcome, reason) = step.words();
    let id = Some(&printer.printer).filter(|id| !id.is_empty());
    fields(json!({
        "printer": id, "step": step.name.word(), "outcome": outcome, "reason": reason,
        "took_ms": step.took_ms, "system": System::HERE.word(), "command": "status",
    }))
}

fn reports(home: &Path, settings: &Settings, relay: Arc<RelayClient>, clock: Arc<dyn Clock>) -> Telemetry {
    relay.secrets().add_settings(settings);
    crate::screen::hide(relay.secrets());
    let chance = Arc::new(SystemChance);
    let sender = Sender {
        connector: &settings.connector_id,
        boot: boot(&*chance),
        platform: computer::facts(),
        homes: homes(home),
        folders: vec![],
    };
    Telemetry::new(relay, None, clock, chance, sender)
}

/// PenguinSlicer's answer about a connector that has a token, in words.
fn paired(answer: Result<Value, RelayError>, holds_a_printer: bool, typed: &Typed) -> String {
    let type_the_code = || format!("run {} and type the code it shows into PenguinSlicer", typed.say("run"));
    match answer {
        Ok(said) => {
            let heard = if said["waiting"] == true {
                "has not yet heard the printer connector run since it started"
            } else {
                "hears the printer connector"
            };
            if !holds_a_printer {
                return format!("answering; it {heard}");
            }
            let online = if said["online"] == true { "online" } else { "offline" };
            format!("answering; it {heard} and shows the printer as {online}")
        }
        Err(RelayError::Challenge(said)) => format!("blocked by a bot challenge on the way ({said})"),
        Err(RelayError::TokenRejected) => format!(
            "answering, but it no longer accepts the printer connector's pairing: {}",
            type_the_code()
        ),
        Err(RelayError::Removed { .. }) => {
            format!("answering, but someone removed this printer connector there: {}", type_the_code())
        }
        Err(RelayError::Unpaired { .. }) => format!(
            "answering, but it did not recognise this printer connector's pairing: run {} to pair it again",
            typed.say("pair")
        ),
        Err(error) => format!("not reachable ({error})"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::relay_client::SentToken;

    #[test]
    fn each_answer_of_penguinslicer_has_its_words() {
        let sent = || SentToken("made-up".into());
        let typed = Typed::of(Path::new("connector"));
        let run = typed.say("run");
        for (answer, words) in [
            (
                Ok(json!({"online": true})),
                "it hears the printer connector and shows the printer as online".into(),
            ),
            (Ok(json!({"waiting": true})), "since it started and shows the printer as offline".into()),
            (
                Err(RelayError::TokenRejected),
                format!("no longer accepts the printer connector's pairing: run {run}"),
            ),
            (
                Err(RelayError::Removed { what: "ping", pairing: "".into(), sent: sent() }),
                format!("someone removed this printer connector there: run {run}"),
            ),
            (Err(RelayError::Unpaired { what: "ping", sent: sent() }), typed.say("pair")),
            (Err(RelayError::Challenge("a page".into())), "bot challenge".into()),
            (Err(RelayError::Unreachable("no answer".into())), "not reachable (no answer)".into()),
        ] {
            let said = paired(answer, true, &typed);
            assert!(said.contains(&words), "{said}");
        }
        let said = paired(Ok(json!({"online": false})), false, &typed);
        assert_eq!(said, "answering; it hears the printer connector");
    }
}
