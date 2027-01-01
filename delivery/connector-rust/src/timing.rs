//! The connector's own intervals, in seconds. Every person's connector runs at the defaults. The
//! tests set them, by `run`'s options that the help does not show and by the wire's `seconds`.
//! What a printer sets the pace of is in `printer_values.rs`.

use crate::limits;

/// An option is the field's name with hyphens after `--`. A field with no option is changed by
/// the wire alone.
macro_rules! timing {
    ($($(#[$about:meta])* $name:ident = $default:expr, $setting:ident;)*) => {
        #[derive(Clone, Debug, PartialEq)]
        pub struct Timing {
            $($(#[$about])* pub $name: f64,)*
            /// `--search-after-seconds`, rising, joined by commas: the searches for the printer in
            /// an outage, from its beginning.
            pub search_after_seconds: Vec<f64>,
        }

        impl Default for Timing {
            fn default() -> Self {
                Self { $($name: $default,)* search_after_seconds: vec![60.0, 120.0, 300.0, 600.0] }
            }
        }

        impl Timing {
            fn field(&mut self, name: &str) -> Option<(&mut f64, Setting)> {
                match name {
                    $(stringify!($name) => Some((&mut self.$name, Setting::$setting)),)*
                    _ => None,
                }
            }
        }
    };
}

#[derive(Clone, Copy, PartialEq)]
enum Setting {
    /// An option of `run`, above zero.
    Option,
    /// An option of `run`, zero or more.
    OptionOrZero,
    /// Of the wire only.
    Wire,
}

timing! {
    /// Between two looks at settings that cannot be read. The Python connector's has no option.
    settings_look_seconds = 5.0, Option;
    // Talking to PenguinSlicer.
    /// Between two offers of the pairing code.
    pairing_offer_seconds = 6.0, Option;
    /// How long a pairing code is good for.
    pairing_code_seconds = 900.0, Wire;
    /// Between two syncs of an idle connector that has no held sync.
    sync_seconds = 5.0, Wire;
    /// While a job's progress moves, where syncs are not held.
    progress_sync_seconds = 1.0, Wire;
    /// While a job is taken.
    sync_taking_seconds = 1.0, Option;
    /// While the printer prints.
    sync_printing_seconds = 10.0, Option;
    /// The longest wait, drawn at random, after PenguinSlicer says that it is restarting.
    restart_jitter_seconds = 10.0, OptionOrZero;
    /// The first wait after a request that failed.
    retry_seconds = 1.0, Option;
    /// The longest wait for an answer, and for one to a held sync.
    request_seconds = 20.0, Wire;
    held_sync_seconds = 75.0, Wire;

    // The update of a connector that runs.
    /// The longest wait, drawn at random, between hearing of a newer program and taking it: every connector
    /// hears of it in the same minute.
    update_spread_seconds = 600.0, OptionOrZero;
    /// Before the first new try of an update that failed, and the longest it grows to.
    update_retry_seconds = 3600.0, Option;
    update_retry_most_seconds = 86_400.0, Wire;
    /// How long the first sync after an update waits for the printers' first word, so that none of them is
    /// told as one that cannot be connected to.
    first_word_seconds = 10.0, Option;

    // The main loop.
    /// Between two passes.
    tick_seconds = 1.0, Option;
    log_every_seconds = 60.0, Wire;
    idle_log_every_seconds = 600.0, Wire;

    // A job.
    /// How long a job waits for a printer that does not answer, and for the whole report before a
    /// start.
    printer_wait_seconds = 600.0, Wire;
    printer_poll_seconds = 5.0, Wire;
    /// How long the start gate is asked for.
    gate_wait_seconds = 600.0, Wire;
    /// Between two looks for the print after its start command.
    start_poll_seconds = 2.0, Option;
    /// When a start that does not show is told.
    start_slow_seconds = 60.0, Wire;
    /// The time of whole, fresh reports without the print that settles that it did not start.
    start_settle_seconds = 300.0, Wire;
    /// In which an end of the file, never seen going, is one of an earlier print.
    leftover_end_seconds = 120.0, Wire;
    /// Between two requests for a report while a wait needs one.
    report_request_seconds = 10.0, Wire;
    /// The age up to which a report keeps a wait at `waiting_for_earlier_print`.
    held_word_seconds = 60.0, Wire;
    /// Between two questions whether PenguinSlicer still holds the job, while it waits to start.
    hold_check_seconds = 30.0, Wire;
    /// How long a warning answer waits for a report young enough, once asked for.
    warning_report_wait_seconds = 5.0, Wire;

    // The printer's connection.
    /// The least gap between two requests for a whole report, and the most a family's may be.
    whole_report_seconds = crate::printer_values::WHOLE_REPORT_S, Option;
    /// Between two looks at a Prusa's PrusaLink, and while a print of ours goes on there.
    prusa_look_seconds = 5.0, Option;
    prusa_printing_look_seconds = 2.0, Option;
    /// The check of a printer being added: for the certificate, and for a first status.
    serial_check_seconds = 15.0, Option;
    first_status_seconds = 20.0, Option;

    // A printer that cannot be connected to.
    probe_seconds = 600.0, Option;
    /// Between two searches after the last of `search_after_seconds`.
    search_every_seconds = 1800.0, Option;
    /// How long a login may stay without a status.
    no_status_seconds = 10.0, Option;
    /// Between two writings of the file of the last connection.
    last_connection_seconds = 60.0, Option;
    /// How long a port may take to open, and one of the search.
    port_seconds = 5.0, Option;
    search_port_seconds = 1.0, Option;
    /// How long a try of an address typed on the page may take.
    address_try_seconds = 15.0, Option;
}

impl Timing {
    /// How long something is waited for before it is given up, each without its limit (`limits.rs`).
    pub fn without_limits(&mut self) {
        for limit_s in [
            &mut self.pairing_code_seconds,
            &mut self.printer_wait_seconds,
            &mut self.gate_wait_seconds,
            &mut self.start_slow_seconds,
            &mut self.held_word_seconds,
            &mut self.warning_report_wait_seconds,
            &mut self.serial_check_seconds,
            &mut self.first_status_seconds,
            &mut self.no_status_seconds,
            &mut self.port_seconds,
            &mut self.address_try_seconds,
        ] {
            *limit_s = limits::seconds(*limit_s);
        }
    }

    /// Take one of the wire's `seconds`. False for a name there is none of.
    pub fn set(&mut self, name: &str, seconds: f64) -> bool {
        self.field(name).map(|(field, _)| *field = seconds).is_some()
    }

    /// Take an option of `run`, `--tick-seconds` and `0.5`. None when it is no option of these; an
    /// error in words for a value it does not take.
    pub fn option(&mut self, option: &str, value: &str) -> Option<Result<(), String>> {
        let name = option.strip_prefix("--")?.replace('-', "_");
        if option.contains('_') {
            return None;
        }
        if name == "search_after_seconds" {
            let read: Result<Vec<f64>, _> = value.split(',').map(|part| part.trim().parse()).collect();
            return Some(match read {
                Ok(times) if rising(&times) => {
                    self.search_after_seconds = times;
                    Ok(())
                }
                _ => Err(format!("not rising numbers of seconds above zero: '{value}'")),
            });
        }
        let (field, setting) = self.field(&name).filter(|(_, setting)| *setting != Setting::Wire)?;
        let (least, what) = match setting {
            Setting::OptionOrZero => (0.0, "of zero or more"),
            _ => (f64::MIN_POSITIVE, "above zero"),
        };
        Some(match value.trim().parse::<f64>() {
            Ok(seconds) if seconds >= least && seconds.is_finite() => {
                *field = seconds;
                Ok(())
            }
            _ => Err(format!("not a number of seconds {what}: '{value}'")),
        })
    }
}

fn rising(times: &[f64]) -> bool {
    times.iter().all(|time| *time > 0.0 && time.is_finite()) && times.is_sorted_by(|one, next| one < next)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_wire_sets_any_by_its_name() {
        let mut timing = Timing::default();
        assert!(timing.set("start_slow_seconds", 1.5) && !timing.set("no_such_seconds", 1.0));
        assert_eq!(timing, Timing { start_slow_seconds: 1.5, ..Timing::default() });
    }

    #[test]
    fn run_takes_the_same_options_as_the_python_connector() {
        let mut timing = Timing::default();
        for option in [
            "--pairing-offer-seconds",
            "--sync-printing-seconds",
            "--restart-jitter-seconds",
            "--tick-seconds",
            "--sync-taking-seconds",
            "--start-poll-seconds",
            "--retry-seconds",
            "--whole-report-seconds",
            "--probe-seconds",
            "--search-after-seconds",
            "--search-every-seconds",
            "--no-status-seconds",
            "--last-connection-seconds",
            "--port-seconds",
            "--search-port-seconds",
            "--address-try-seconds",
            "--serial-check-seconds",
            "--first-status-seconds",
            // A Prusa's, which the Python connector does not serve.
            "--prusa-look-seconds",
            "--prusa-printing-look-seconds",
            // The update of one that runs, which the Python connector does not have.
            "--update-spread-seconds",
            "--update-retry-seconds",
            "--first-word-seconds",
        ] {
            assert_eq!(timing.option(option, "0.25"), Some(Ok(())), "{option}");
        }
        assert_eq!((timing.tick_seconds, timing.search_after_seconds), (0.25, vec![0.25]));
    }

    #[test]
    fn a_value_of_no_sense_is_refused() {
        let mut timing = Timing::default();
        let taken = |answer: Option<Result<(), String>>| answer.unwrap().is_ok();
        assert!(taken(timing.option("--restart-jitter-seconds", "0")));
        assert!(taken(timing.option("--search-after-seconds", "1,2.5")));
        for (option, value) in [
            ("--tick-seconds", "0"),
            ("--tick-seconds", "nan"),
            ("--tick-seconds", "inf"),
            ("--tick-seconds", "soon"),
            ("--restart-jitter-seconds", "-1"),
            ("--search-after-seconds", "2,1"),
            ("--search-after-seconds", ""),
        ] {
            assert!(!taken(timing.option(option, value)), "{option} {value}");
        }
        for other in ["--start-slow-seconds", "--tick_seconds", "--home", "tick-seconds"] {
            assert_eq!(timing.option(other, "1"), None, "{other}");
        }
    }
}
