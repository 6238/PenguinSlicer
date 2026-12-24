//! The connector's screen, log file and reports as one `ports::Tell`, from `telling.py`.
//!
//! The screen says only what the person who started the connector needs. Everything else is a note: a
//! line of the log file, and a report, so that what the log file holds can be read from the server. A
//! note's text never travels, only its fields do.

use std::collections::BTreeMap;
use std::sync::{Arc, Mutex, PoisonError, Weak};

use crate::dates::{stamp, time_of_day};
use crate::log_file::LogFile;
use crate::ports::{Clock, Ended, Fault, Fields, Lasting, Tell};
use crate::secrets::{Secret, Secrets};
use crate::settings::Settings;
use crate::telemetry::{self, Telemetry};

/// What `began` of a lasting condition holds for the time of day.
pub const SINCE: &str = "{since}";

/// How long a condition lasted, as its last line says it: `after 2 hours 5 minutes`.
pub fn after(seconds: f64) -> String {
    let count = |number: u64, unit| format!("{number} {unit}{}", if number == 1 { "" } else { "s" });
    let whole = seconds.max(0.0) as u64;
    match (whole / 3600, whole / 60 % 60) {
        (0, 0) => format!("after {}", count(whole, "second")),
        (0, minutes) => format!("after {}", count(minutes, "minute")),
        (hours, 0) => format!("after {}", count(hours, "hour")),
        (hours, minutes) => format!("after {} {}", count(hours, "hour"), count(minutes, "minute")),
    }
}

/// Shows one line, which has its date.
pub type Screen = Box<dyn Fn(&str) + Send + Sync>;

pub struct Teller {
    screen: Screen,
    log_file: Option<LogFile>,
    /// None before the settings are read.
    telemetry: Option<Arc<Telemetry>>,
    clock: Arc<dyn Clock>,
    secrets: Arc<Secrets>,
    lasting: Mutex<BTreeMap<String, Arc<Condition>>>,
    me: Weak<Teller>,
}

impl Teller {
    /// `secrets` are `RelayClient`'s. Those of the settings are added here.
    pub fn new(
        screen: Screen,
        log_file: Option<LogFile>,
        telemetry: Option<Arc<Telemetry>>,
        clock: Arc<dyn Clock>,
        secrets: Arc<Secrets>,
        settings: &Settings,
    ) -> Arc<Self> {
        secrets.add_settings(settings);
        Arc::new_cyclic(|me| Self {
            screen,
            log_file,
            telemetry,
            clock,
            secrets,
            lasting: Mutex::default(),
            me: me.clone(),
        })
    }

    fn write(&self, wall: f64, text: &str) {
        if let Some(file) = &self.log_file {
            file.write(wall, &self.secrets.line(text));
        }
    }
}

impl Tell for Teller {
    fn say(&self, text: &str) {
        let wall = self.clock.wall();
        (self.screen)(&format!("{} {}", stamp(wall), self.secrets.screen(text)));
        self.write(wall, text);
    }

    fn note(&self, kind: &str, text: &str, mut fields: Fields) {
        self.write(self.clock.wall(), text);
        let Some(telemetry) = &self.telemetry else { return };
        if telemetry::is_event(kind) && kind != telemetry::NOTE {
            telemetry.note(kind, fields);
        } else {
            fields.insert("kind".into(), kind.into());
            telemetry.note(telemetry::NOTE, fields);
        }
    }

    fn error(&self, doing: &str, fault: &Fault, delivery: Option<&str>, said: Option<&str>) {
        let place = fault.place.as_ref().map(|place| format!(" ({place})")).unwrap_or_default();
        let text = format!("{}: {}: {}{place}", said.unwrap_or(doing), fault.kind, fault.message);
        self.note(telemetry::ERROR, &text, telemetry::error_fields(doing, fault, delivery));
    }

    fn lasting(&self, key: &str, began: &str, ended: Ended) -> Arc<dyn Lasting> {
        let made = || {
            Arc::new(Condition {
                teller: self.me.clone(),
                began: began.to_owned(),
                ended,
                since: Mutex::default(),
            })
        };
        let mut held = self.lasting.lock().unwrap_or_else(PoisonError::into_inner);
        held.entry(key.to_owned()).or_insert_with(made).clone()
    }

    /// An access code: every other secret comes through `RelayClient`.
    fn add_secret(&self, secret: &str) {
        self.secrets.add(Secret::AccessCode, secret);
    }
}

struct Condition {
    teller: Weak<Teller>,
    began: String,
    ended: Ended,
    since: Mutex<Option<f64>>,
}

impl Lasting for Condition {
    fn begin(&self) -> bool {
        let Some(teller) = self.teller.upgrade() else { return false };
        let since = teller.clock.wall();
        let mut held = self.since.lock().unwrap_or_else(PoisonError::into_inner);
        if held.is_some() {
            return false;
        }
        *held = Some(since);
        teller.say(&self.began.replace(SINCE, &time_of_day(since)));
        true
    }

    fn end(&self) -> Option<f64> {
        let teller = self.teller.upgrade()?;
        let mut held = self.since.lock().unwrap_or_else(PoisonError::into_inner);
        let lasted = (teller.clock.wall() - held.take()?).max(0.0);
        teller.say(&(self.ended)(lasted));
        Some(lasted)
    }
}

/// The connector's telling as one printer's code uses it: each note names the printer by its id, and a
/// lasting condition is this printer's own.
pub struct PrinterTell {
    tell: Arc<dyn Tell>,
    printer: Mutex<String>,
}

impl PrinterTell {
    /// An empty id is that of the printer of before, until PenguinSlicer gives it one.
    pub fn new(tell: Arc<dyn Tell>, printer: &str) -> Arc<Self> {
        Arc::new(Self { tell, printer: Mutex::new(printer.to_owned()) })
    }

    pub fn set_printer(&self, printer: &str) {
        *self.printer.lock().unwrap_or_else(PoisonError::into_inner) = printer.to_owned();
    }

    fn printer(&self) -> String {
        self.printer.lock().unwrap_or_else(PoisonError::into_inner).clone()
    }
}

impl Tell for PrinterTell {
    fn say(&self, text: &str) {
        self.tell.say(text);
    }

    fn note(&self, kind: &str, text: &str, mut fields: Fields) {
        let printer = self.printer();
        if !printer.is_empty() && fields.get("printer").is_none_or(serde_json::Value::is_null) {
            fields.insert("printer".into(), printer.into());
        }
        self.tell.note(kind, text, fields);
    }

    fn error(&self, doing: &str, fault: &Fault, delivery: Option<&str>, said: Option<&str>) {
        self.tell.error(doing, fault, delivery, said);
    }

    fn lasting(&self, key: &str, began: &str, ended: Ended) -> Arc<dyn Lasting> {
        self.tell.lasting(format!("{key} {}", self.printer()).trim(), began, ended)
    }

    fn add_secret(&self, secret: &str) {
        self.tell.add_secret(secret);
    }
}

#[cfg(test)]
mod tests {
    use serde_json::{Value, json};

    use super::*;
    use crate::fakes::{FakeChance, FakeClock, FakeHttp, FakeTell, Folder, Told, json_answer};
    use crate::ports::NoAnswer;
    use crate::relay_client::{Download, RelayClient};
    use crate::settings::Printer;
    use crate::telemetry::{Sender, fields};

    const CODE: &str = "40917253";
    const TOKEN: &str = "eyJkYWVtb24iOiJkM2Y4In0.signed-token_Zz";
    const DOWNLOAD: &str = "WyJqOGYzYTJjMSJd.download-signature";
    const PAIRING: &str = "7F3K9XQ2";

    struct Kit {
        clock: Arc<FakeClock>,
        folder: Folder,
        screen: Arc<Mutex<Vec<String>>>,
        http: Arc<FakeHttp>,
        relay: Arc<RelayClient>,
        telemetry: Arc<Telemetry>,
        teller: Arc<Teller>,
    }

    fn kit() -> Kit {
        let (clock, folder) = (FakeClock::new(), Folder::new());
        let http = FakeHttp::new(|_| Ok(json_answer(200, &json!({"accepted_through": 1000}))));
        let relay = Arc::new(RelayClient::new(http.clone(), TOKEN, 20.0, 75.0));
        let sender = Sender {
            connector: "d0123456789abcdef",
            boot: "b71c0e2a".into(),
            platform: Fields::new(),
            homes: vec!["/home/alex".into()],
            folders: vec![],
        };
        let telemetry =
            Arc::new(Telemetry::new(relay.clone(), None, clock.clone(), FakeChance::new(&[]), sender));
        let screen = Arc::new(Mutex::new(Vec::new()));
        let shown = screen.clone();
        let printer = Printer { access_code: CODE.into(), ..Printer::default() };
        let settings = Settings { printers: vec![printer], ..Settings::default() };
        let teller = Teller::new(
            Box::new(move |line| shown.lock().unwrap().push(line.to_owned())),
            Some(LogFile::new(folder.path().join("logs"))),
            Some(telemetry.clone()),
            clock.clone(),
            relay.secrets().clone(),
            &settings,
        );
        Kit { clock, folder, screen, http, relay, telemetry, teller }
    }

    impl Kit {
        fn screen(&self) -> Vec<String> {
            self.screen.lock().unwrap().clone()
        }

        fn log(&self) -> String {
            std::fs::read_to_string(self.folder.path().join("logs/connector.log")).unwrap_or_default()
        }

        /// The event and the fields of each report not yet sent.
        fn reports(&self) -> Vec<(Value, Value)> {
            let before = self.http.asked().len();
            self.telemetry.flush();
            let asked = self.http.asked().split_off(before);
            let of = |request: &crate::ports::Request| {
                request.body.as_ref().unwrap()["reports"].as_array().unwrap().clone()
            };
            asked
                .iter()
                .flat_map(of)
                .map(|report| (report["event"].clone(), report["fields"].clone()))
                .collect()
        }
    }

    #[test]
    fn a_line_is_dated_on_the_screen_and_in_the_log_file_and_is_no_report() {
        let kit = kit();
        kit.teller.say("The printer connector is paired with PenguinSlicer.");
        let line = format!("{} The printer connector is paired with PenguinSlicer.", stamp(kit.clock.wall()));
        assert_eq!((kit.log(), kit.screen()), (format!("{line}\n"), vec![line]));
        assert_eq!(kit.reports(), []);
    }

    #[test]
    fn a_note_is_a_line_of_the_log_file_and_a_report_of_its_fields() {
        let kit = kit();
        let given = json!({"reason": "timeout", "wait_s": 5.0});
        kit.teller.note("relay_failed", "no answer from /home/alex; again in 5 s", fields(given));
        kit.teller.note("computer_slept", "the computer slept", fields(json!({"slept_s": 40})));
        // `note` is no kind of note.
        kit.teller.note("note", "x", Fields::new());
        let fault = Fault { kind: "Panic".into(), message: "index 3".into(), place: Some("job:12".into()) };
        kit.teller.error("uploading", &fault, Some("j1"), None);
        kit.teller.error("starting", &Fault { place: None, ..fault }, None, Some("the start"));
        let place = |doing, place: &str, delivery: Option<&str>| {
            let mut given = json!({"doing": doing, "kind": "Panic", "message": "index 3", "where": place});
            if let Some(delivery) = delivery {
                given["delivery"] = delivery.into();
            }
            if place != "unknown" {
                given["trace"] = place.into();
            }
            (json!("error"), given)
        };
        let reports = [
            (json!("note"), json!({"kind": "relay_failed", "reason": "timeout", "wait_s": 5.0})),
            (json!("computer_slept"), json!({"slept_s": 40})),
            (json!("note"), json!({"kind": "note"})),
            place("uploading", "job:12", Some("j1")),
            place("starting", "unknown", None),
        ];
        assert_eq!(kit.reports(), reports);
        assert_eq!(kit.screen(), Vec::<String>::new());
        let log = kit.log();
        let lines: Vec<_> = log.lines().map(|line| &line[20..]).collect();
        let expected = [
            "no answer from /home/alex; again in 5 s",
            "the computer slept",
            "x",
            "uploading: Panic: index 3 (job:12)",
            "the start: Panic: index 3",
        ];
        assert_eq!(lines, expected);
    }

    #[test]
    fn a_condition_that_lasts_says_one_line_when_it_begins_and_one_when_it_ends() {
        let kit = kit();
        let away = || {
            kit.teller.lasting("printer", "away since {since}", Box::new(|s| format!("back {}", after(s))))
        };
        assert_eq!(away().end(), None);
        assert_eq!([away().begin(), away().begin()], [true, false]);
        let began = kit.clock.wall();
        kit.clock.advance(720.0);
        assert_eq!([away().end(), away().end()], [Some(720.0), None]);
        let expected = [
            format!("{} away since {}", stamp(began), time_of_day(began)),
            format!("{} back after 12 minutes", stamp(kit.clock.wall())),
        ];
        assert_eq!(kit.screen(), expected);
    }

    #[test]
    fn how_long_in_words() {
        for (seconds, words) in [
            (0.9, "after 0 seconds"),
            (1.0, "after 1 second"),
            (40.0, "after 40 seconds"),
            (60.0, "after 1 minute"),
            (779.0, "after 12 minutes"),
            (3600.0, "after 1 hour"),
            (7500.0, "after 2 hours 5 minutes"),
        ] {
            assert_eq!(after(seconds), words);
        }
    }

    #[test]
    fn a_printers_notes_name_it_and_its_conditions_are_its_own() {
        let clock = FakeClock::new();
        let tell = FakeTell::new(&clock);
        let [first, second] = ["", "p2"].map(|id| PrinterTell::new(tell.clone(), id));
        first.note("a", "", Fields::new());
        first.set_printer("p1");
        first.note("a", "", Fields::new());
        second.note("a", "", fields(json!({"printer": "p9"})));
        second.note("a", "", fields(json!({"printer": null})));
        let printers: Vec<_> = tell.noted("a").iter().map(|note| note.get("printer").cloned()).collect();
        assert_eq!(printers, [None, Some(json!("p1")), Some(json!("p9")), Some(json!("p2"))]);
        for printer in [&first, &second, &first] {
            printer.lasting("printer", "away", Box::new(|_| String::new())).begin();
        }
        assert_eq!(tell.screen(), ["away", "away"]);
        first.add_secret("40917253");
        assert_eq!(tell.told().last(), Some(&Told::Secret("40917253".into())));
    }

    // -- the secrets ----------------------------------------------------------------------------

    /// Every way a text can come to hold the secret: whole, over two lines or two fields, escaped, and in
    /// the words of a library.
    fn texts_with(secret: &str) -> Vec<[String; 2]> {
        let (first, second) = secret.split_at(secret.len() / 2);
        let json = json!({"said": secret, "more": [secret, 1]}).to_string();
        let one = |text: String| [text, String::new()];
        let parsing = serde_json::from_value::<u64>(json!(secret)).unwrap_err().to_string();
        let toml = toml::from_str::<toml::Table>(&format!("a = {secret}\nb = [")).unwrap_err().to_string();
        let opening = std::fs::File::open(format!("/{secret}/none")).unwrap_err();
        vec![
            one(secret.to_owned()),
            one(secret.to_lowercase()),
            one(format!("{first}\n{second}")),
            one(format!("{first} {second}")),
            [format!("it began with {first}"), format!("{second} was the rest")],
            one(json.clone()),
            one(python_json(&json)),
            one(python_json(&python_json(&json))),
            one(secret.chars().map(|c| format!("\\u{:04x}", c as u32)).collect()),
            one(format!("{:?}", Some(json))),
            one(secret.bytes().map(|byte| format!("%{byte:02X}")).collect()),
            one(format!("the page is GET /printer/download/{secret}?x=1")),
            one(parsing),
            one(toml),
            one(format!("cannot open /{secret}/none: {opening}")),
        ]
    }

    fn python_json(text: &str) -> String {
        crate::python_json::text(&text)
    }

    /// What was written, with every escape undone and only its letters and digits.
    fn bare(written: &str) -> String {
        let mut text = String::new();
        let mut rest = written;
        while let Some(next) = rest.chars().next() {
            let code = |skip: usize, digits: usize| {
                let number = rest.get(skip..skip + digits).and_then(|hex| u32::from_str_radix(hex, 16).ok());
                number.and_then(char::from_u32)
            };
            let (letter, length) = match next {
                '\\' if rest.starts_with("\\u") => (code(2, 4), 6),
                '%' => (code(1, 2), 3),
                _ => (None, 0),
            };
            text.push(letter.unwrap_or(next));
            rest = &rest[if letter.is_some() { length } else { next.len_utf8() }..];
        }
        text.to_lowercase().replace("\\n", "").chars().filter(char::is_ascii_alphanumeric).collect()
    }

    /// Of no line of the screen, of the log file and of a request can anyone read half a secret. The
    /// screen shows the pairing code: it is there for the user to type.
    #[test]
    fn no_line_and_no_report_holds_a_secret_in_any_form() {
        for (secret, on_screen) in [(CODE, false), (TOKEN, false), (DOWNLOAD, false), (PAIRING, true)] {
            for [one, other] in texts_with(secret) {
                let kit = kit();
                // As each comes: with the settings, with the client, with a job and with an offer.
                kit.http.answers(|_| Err(NoAnswer::Reset));
                let path = format!("/printer/download/{DOWNLOAD}");
                let to = kit.folder.path().join("a.3mf");
                let wanted = Download {
                    path: &path,
                    to: &to,
                    size: None,
                    sha256: None,
                    progress: &|_| {},
                    cancelled: &|| false,
                };
                let failed = kit.relay.download(&wanted).unwrap_err();
                let unpaired = kit.relay.exchange(PAIRING, "", None).unwrap_err();
                kit.http.answers(|_| Ok(json_answer(200, &json!({"accepted_through": 1000}))));

                kit.teller.say(&one);
                kit.teller.say(&other);
                let given = json!({"one": one, "other": other, "number": secret.parse::<u64>().ok()});
                kit.teller.note("printer_sleeps", &one, fields(given));
                kit.teller.note("upload_failed", &other, fields(json!({"reason": one, "detail": other})));
                for message in [&one, &other, &failed.to_string(), &unpaired.to_string()] {
                    let fault = Fault { kind: "Error".into(), message: message.clone(), place: None };
                    kit.teller.error(&one, &fault, Some(&other), Some(&one));
                }
                kit.teller.lasting("a", &one, Box::new(|_| String::new())).begin();
                assert!(kit.telemetry.flush());

                let log = kit.log();
                let sent = kit.http.asked().pop().unwrap().body_text().unwrap();
                let mut written: Vec<String> = log.lines().map(|line| line[20..].to_owned()).collect();
                assert!(written.len() >= 8);
                written.push(sent);
                if !on_screen {
                    written.extend(kit.screen().iter().map(|line| line[20..].to_owned()));
                }
                let whole = bare(secret);
                let half = whole.len().div_ceil(2).min(12);
                for text in written {
                    let text = bare(&text);
                    for from in [0, whole.len() - half] {
                        assert!(!text.contains(&whole[from..from + half]), "{one:?} {other:?}: {text}");
                    }
                }
            }
        }
    }

    #[test]
    fn an_access_code_that_comes_later_is_taken_out_from_then_on() {
        let kit = kit();
        kit.teller.add_secret("99887766");
        kit.teller.say("the login 99887766 was refused");
        assert_eq!(&kit.screen()[0][20..], "the login [access code] was refused");
    }
}
