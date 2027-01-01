//! Writing the settings file, from `config.py`: in the same bytes as the Python connector, so that a
//! user can go from either connector to the other and back.
//!
//! While `run` runs, one `SettingsWriter` holds the settings and writes the file whole after each
//! change. So no change puts back a printer just forgotten, or drops one just added. A write that
//! fails keeps the change in memory, and the next one writes it with the rest.

use std::collections::BTreeSet;
use std::fmt::Write;
use std::io;
use std::path::Path;
use std::sync::{Mutex, MutexGuard, PoisonError};

use crate::ports::{Clock, Place, Ports, Stop};
use crate::settings::{self, MAX_PRINTERS, NotRead, Pairing, Printer, Settings};
use crate::{paths, python_json};

impl Printer {
    pub fn ports(&self) -> Ports {
        let given = |port: u16| (port != 0).then_some(port);
        if self.is_prusa() {
            return Ports { mqtt: given(self.printer_mqtt_port).or(Some(80)), ftps: None };
        }
        Ports { mqtt: given(self.printer_mqtt_port), ftps: given(self.printer_ftps_port) }
    }

    /// Where it is, and how to log in there.
    pub fn place(&self) -> Place {
        Place {
            host: self.printer_ip.clone(),
            ports: self.ports(),
            serial: self.printer_serial.clone(),
            access_code: self.access_code.clone(),
            username: self.username.clone(),
        }
    }
}

/// Write the settings files of the settings folder `home`: the Prusa printers' first, so that a stop between
/// the two never leaves a printer in neither. That file is there only while there is one.
pub fn save(home: &Path, settings: &Settings) -> io::Result<()> {
    let path = home.join(settings::PRUSA_FILE);
    let text_of_prusas = prusa_text(settings);
    if text_of_prusas.is_empty() {
        paths::remove(&path)?;
    } else if std::fs::read(&path).ok().as_deref() != Some(text_of_prusas.as_bytes()) {
        paths::write_whole(&path, text_of_prusas.as_bytes())?;
    }
    paths::write_whole(&home.join(settings::FILE), text(settings).as_bytes())
}

/// The text of the Prusa printers' file, empty when there is none.
fn prusa_text(settings: &Settings) -> String {
    let mut out = String::new();
    for printer in &settings.printers {
        let Some(username) = &printer.username else { continue };
        if !out.is_empty() {
            out.push('\n');
        }
        out.push_str("[[printers]]\n");
        for (key, value) in [
            ("printer", &printer.printer),
            ("pairing", &printer.pairing),
            ("name", &printer.name),
            ("address", &printer.prusa_address()),
            ("username", username),
            ("password", &printer.access_code),
            ("serial", &printer.printer_serial),
            ("model", &printer.printer_model),
        ] {
            // Writing to memory does not fail.
            let _ = writeln!(out, "{key} = {}", quoted(value));
        }
    }
    out
}

/// Change the token alone, for a command that runs beside no `run`.
pub fn save_token(home: &Path, token: &str) -> io::Result<()> {
    let settings = settings::read(home).map_err(|error| io::Error::other(error.to_string()))?;
    save(home, &Settings { token: token.to_owned(), ..settings })
}

/// The file's text, as the Python connector's library writes it: what is empty and optional is left
/// out.
fn text(settings: &Settings) -> String {
    let mut out = String::new();
    let mut line = |key: &str, value: String| {
        // Writing to memory does not fail.
        let _ = writeln!(out, "{key} = {value}");
    };
    line("backend_url", quoted(settings::normalized(&settings.backend_url)));
    line("connector_id", quoted(&settings.connector_id));
    line("token", quoted(&settings.token));
    let printers: Vec<_> = settings.printers.iter().filter(|printer| !printer.is_prusa()).collect();
    if printers.is_empty() {
        line("printers", "[]".into());
    }
    if let Some(pairing) = &settings.pairing {
        out.push_str("\n[pairing]\n");
        let _ = writeln!(out, "group = {}", quoted(&pairing.group));
        let _ = writeln!(out, "paired_at = {}", quoted(&pairing.paired_at));
    }
    for printer in printers {
        out.push_str("\n[[printers]]\n");
        printer_lines(&mut out, printer);
    }
    out
}

fn printer_lines(out: &mut String, printer: &Printer) {
    let mut line = |key: &str, value: String| {
        let _ = writeln!(out, "{key} = {value}");
    };
    line("printer", quoted(&printer.printer));
    line("pairing", quoted(&printer.pairing));
    line("unknown", printer.unknown.to_string());
    line("name", quoted(&printer.name));
    line("printer_ip", quoted(&printer.printer_ip));
    line("printer_serial", quoted(&printer.printer_serial));
    line("access_code", quoted(&printer.access_code));
    line("printer_model", quoted(&printer.printer_model));
    if !printer.printer_found_by.is_empty() {
        line("printer_found_by", quoted(&printer.printer_found_by));
        line("printer_found_at", python_json::float(printer.printer_found_at));
    }
    for (key, port) in
        [("printer_mqtt_port", printer.printer_mqtt_port), ("printer_ftps_port", printer.printer_ftps_port)]
    {
        if port != 0 {
            line(key, port.to_string());
        }
    }
}

fn quoted(text: &str) -> String {
    let mut out = String::from('"');
    for letter in text.chars() {
        match letter {
            '\u{8}' => out.push_str("\\b"),
            '\n' => out.push_str("\\n"),
            '\u{c}' => out.push_str("\\f"),
            '\r' => out.push_str("\\r"),
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\t' => out.push(letter),
            '\0'..='\x1f' | '\x7f' => {
                let _ = write!(out, "\\u{:04x}", letter as u32);
            }
            _ => out.push(letter),
        }
    }
    out.push('"');
    out
}

/// A printer held, whatever its id is or becomes. A printer added later never has the same key.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct Key(u64);

/// A change made in memory, and what became of writing it.
#[must_use = "a write that failed is to be said"]
#[derive(Debug)]
pub struct Changed<T> {
    pub result: T,
    pub saved: io::Result<()>,
}

impl<T> Changed<T> {
    fn not(result: T) -> Self {
        Self { result, saved: Ok(()) }
    }
}

type Save = Box<dyn Fn(&Settings) -> io::Result<()> + Send + Sync>;

/// The one writer of the settings file while `run` runs.
pub struct SettingsWriter {
    save: Save,
    held: Mutex<Held>,
}

struct Held {
    settings: Settings,
    /// Of each printer in `settings.printers`, in the same order.
    keys: Vec<Key>,
    next: u64,
    /// The ids forgotten in this run. Whatever arrives late, none is written again.
    forgotten: BTreeSet<String>,
    in_memory_only: bool,
}

impl Held {
    fn new_key(&mut self) -> Key {
        self.next += 1;
        Key(self.next)
    }

    /// Keep the printers for which `stays` says so, and give those that go.
    fn retain(&mut self, mut stays: impl FnMut(&mut Printer) -> bool) -> Vec<Printer> {
        let mut gone = Vec::new();
        let printers = std::mem::take(&mut self.settings.printers);
        let keys = std::mem::take(&mut self.keys);
        for (mut printer, key) in printers.into_iter().zip(keys) {
            if stays(&mut printer) {
                self.settings.printers.push(printer);
                self.keys.push(key);
            } else {
                gone.push(printer);
            }
        }
        gone
    }

    fn paired_at(&self) -> String {
        self.settings.pairing.as_ref().map(|pairing| pairing.paired_at.clone()).unwrap_or_default()
    }

    /// Mark the ids of these as forgotten, and give them. The printer of before has none.
    fn forget(&mut self, gone: Vec<Printer>) -> Vec<String> {
        let ids: Vec<_> = gone.into_iter().map(|printer| printer.printer).collect();
        self.forgotten.extend(ids.iter().filter(|id| !id.is_empty()).cloned());
        ids
    }
}

impl SettingsWriter {
    /// For the settings folder `home`.
    pub fn new(home: &Path, settings: Settings) -> Self {
        let home = home.to_owned();
        Self::saving_by(settings, move |settings| save(&home, settings))
    }

    pub fn saving_by(
        settings: Settings,
        save: impl Fn(&Settings) -> io::Result<()> + Send + Sync + 'static,
    ) -> Self {
        let mut held =
            Held { settings, keys: vec![], next: 0, forgotten: BTreeSet::new(), in_memory_only: false };
        held.keys = (0..held.settings.printers.len()).map(|_| held.new_key()).collect();
        Self { save: Box::new(save), held: Mutex::new(held) }
    }

    fn held(&self) -> MutexGuard<'_, Held> {
        self.held.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// Written with the lock held, so that the last change is the last written.
    fn written<T>(&self, held: &mut Held, result: T) -> Changed<T> {
        let saved = (self.save)(&held.settings);
        held.in_memory_only = saved.is_err();
        Changed { result, saved }
    }

    /// Whether the last change could not be written, so that the next start would not know it.
    pub fn in_memory_only(&self) -> bool {
        self.held().in_memory_only
    }

    /// The settings as they are now.
    pub fn settings(&self) -> Settings {
        self.held().settings.clone()
    }

    /// The printers held now, in the file's order.
    pub fn printers(&self) -> Vec<(Key, Printer)> {
        let held = self.held();
        held.keys.iter().copied().zip(held.settings.printers.iter().cloned()).collect()
    }

    /// The printer of that key, while it is held.
    pub fn printer(&self, key: Key) -> Option<Printer> {
        self.printers().into_iter().find(|(own, _)| *own == key).map(|(_, printer)| printer)
    }

    /// The printer held under that id. An empty id names none.
    pub fn with_id(&self, id: &str) -> Option<(Key, Printer)> {
        self.printers().into_iter().find(|(_, printer)| !id.is_empty() && printer.printer == id)
    }

    /// Whether that id was forgotten in this run.
    pub fn was_forgotten(&self, id: &str) -> bool {
        self.held().forgotten.contains(id)
    }

    /// A new token, or none. The pairing stays, since the next pairing code is offered with it.
    pub fn set_token(&self, token: &str) -> Changed<()> {
        let mut held = self.held();
        held.settings.token = token.to_owned();
        self.written(&mut held, ())
    }

    /// A pairing code's token came. `kept` is what the answer says of the printers held. None when it
    /// says nothing: then all stay. Of the earlier pairing's printers, those named stay under the new
    /// pairing; the others become unknown to PenguinSlicer, or go when `earlier_removed`. The
    /// printer of before, which has no id, stays: PenguinSlicer gives it one. Gives the ids that
    /// went.
    pub fn paired(
        &self,
        token: &str,
        pairing: Option<Pairing>,
        kept: Option<&[String]>,
        earlier_removed: bool,
    ) -> Changed<Vec<String>> {
        let mut held = self.held();
        let earlier = held.paired_at();
        held.settings.token = token.to_owned();
        held.settings.pairing = pairing;
        let new = held.paired_at();
        let gone = held.retain(|printer| {
            let of_earlier = !printer.unknown && (printer.pairing.is_empty() || printer.pairing == earlier);
            let named = kept.is_some_and(|ids| ids.contains(&printer.printer));
            if of_earlier && earlier_removed {
                return false;
            }
            if named || (of_earlier && (kept.is_none() || printer.printer.is_empty())) {
                printer.pairing.clone_from(&new);
                printer.unknown = false;
            } else if of_earlier {
                printer.unknown = true;
            }
            true
        });
        let ids = held.forget(gone);
        self.written(&mut held, ids)
    }

    /// PenguinSlicer said that the pairing of that time was removed: its printers go, and the token.
    /// Those of an earlier pairing, unknown to PenguinSlicer, stay. Gives the ids that went, the
    /// empty one of a printer of before among them.
    pub fn removed(&self, paired_at: &str) -> Changed<Vec<String>> {
        let mut held = self.held();
        let gone = held.retain(|printer| {
            printer.unknown || !(printer.pairing.is_empty() || printer.pairing == paired_at)
        });
        held.settings.token.clear();
        let ids = held.forget(gone);
        self.written(&mut held, ids)
    }

    /// An addition's printer, collected under `token`. None when it is not written: its id was
    /// forgotten, the token is not the one held now, or there is no room. It takes the place of an
    /// unknown printer of the same serial number.
    pub fn add(&self, printer: Printer, token: &str) -> Changed<Option<Key>> {
        let mut held = self.held();
        let serial = |printer: &Printer| printer.printer_serial.trim().to_uppercase();
        let gives_way = |other: &Printer| {
            other.printer == printer.printer || (other.unknown && serial(other) == serial(&printer))
        };
        if printer.printer.is_empty()
            || held.forgotten.contains(&printer.printer)
            || token.is_empty()
            || token != held.settings.token
            || held.settings.printers.iter().filter(|other| !gives_way(other)).count() >= MAX_PRINTERS
        {
            return Changed::not(None);
        }
        held.retain(|other| !gives_way(other));
        let (key, pairing) = (held.new_key(), held.paired_at());
        held.settings.printers.push(Printer { pairing, unknown: false, ..printer });
        held.keys.push(key);
        self.written(&mut held, Some(key))
    }

    /// PenguinSlicer answered under this pairing, and gives nothing about a Prusa of an earlier one, which no
    /// screen shows: they go.
    pub fn drop_unknown_prusas(&self) -> Changed<()> {
        let mut held = self.held();
        if held.retain(|printer| !(printer.unknown && printer.is_prusa())).is_empty() {
            return Changed::not(());
        }
        self.written(&mut held, ())
    }

    /// PenguinSlicer says to forget the printer of that id. Whether one was held under it.
    pub fn forget(&self, id: &str) -> Changed<bool> {
        let mut held = self.held();
        held.forgotten.insert(id.to_owned());
        if held.retain(|printer| id.is_empty() || printer.printer != id).is_empty() {
            return Changed::not(false);
        }
        self.written(&mut held, true)
    }

    /// Change a printer still held: its address, access code, name, model or id. False when it is
    /// held no more, which changes nothing.
    pub fn update(&self, key: Key, change: impl FnOnce(&mut Printer)) -> Changed<bool> {
        let mut held = self.held();
        let Some(place) = held.keys.iter().position(|own| *own == key) else { return Changed::not(false) };
        let before = held.settings.printers[place].clone();
        change(&mut held.settings.printers[place]);
        if held.settings.printers[place] == before {
            return Changed::not(true);
        }
        self.written(&mut held, true)
    }
}

/// How often the reason is said again.
const SAY_AGAIN_S: f64 = 60.0;

/// Wait until the settings can be read, since only a person at this computer can mend that. `pair` is
/// the command to type, as a sentence names it, and `look_s` how often to look. `say` is given a line at the start and at each new
/// reason, and then once a minute with true. None when the connector stops first.
pub fn wait_for_settings(
    home: &Path,
    clock: &dyn Clock,
    stop: &Stop,
    (pair, look_s): (&str, f64),
    say: &dyn Fn(&str, bool),
) -> Option<Settings> {
    let path = home.join(settings::FILE);
    let began = clock.now();
    let mut last: Option<(String, f64)> = None;
    while !stop.asked() {
        let reason = match settings::read(home) {
            Ok(settings) => return Some(settings),
            Err(NotRead::NotThere) => format!("run {pair} first"),
            Err(NotRead::NotUtf8) => format!(
                "cannot read it: it is not saved as UTF-8 text; save it as UTF-8, or run {pair} again"
            ),
            Err(error) => format!("cannot read it: {error}"),
        };
        let now = clock.now();
        let line = format!("waiting for {} -- {reason}", path.display());
        match &mut last {
            Some((said, at)) if *said == reason => {
                if now - *at >= SAY_AGAIN_S {
                    say(&format!("{line} (waited {}s)", (now - began) as u64), true);
                    *at = now;
                }
            }
            _ => {
                say(&line, false);
                last = Some((reason, now));
            }
        }
        clock.sleep(look_s);
    }
    None
}

#[cfg(test)]
mod tests {
    use std::collections::BTreeMap;
    use std::fs;
    use std::path::PathBuf;
    use std::sync::Arc;

    use super::*;
    use crate::fakes::{FakeClock, Folder};
    use crate::last_connection::{self, By, LastConnection};
    use crate::paths::Home;

    const P1: &str = "p0000000000000001";
    const P2: &str = "p0000000000000002";
    const P3: &str = "p0000000000000003";
    const P4: &str = "p0000000000000004";
    const EARLIER: &str = "2026-12-01T00:00:00Z";
    const NEW: &str = "2026-12-20T00:00:00Z";
    /// A made-up username and password, one letter of which is escaped in the file.
    const LOGIN: (&str, &str) = ("maker", "made \\ up words");

    fn printer(id: &str, serial: &str) -> Printer {
        Printer {
            printer: id.into(),
            pairing: if id.is_empty() { "" } else { EARLIER }.into(),
            printer_ip: "192.0.2.5".into(),
            printer_serial: serial.into(),
            access_code: "12345678".into(),
            ..Printer::default()
        }
    }

    fn unknown(id: &str, serial: &str) -> Printer {
        Printer { unknown: true, pairing: "2026-10-01T00:00:00Z".into(), ..printer(id, serial) }
    }

    fn pairing(paired_at: &str) -> Option<Pairing> {
        Some(Pairing { group: "a-group".into(), paired_at: paired_at.into() })
    }

    type Written = Arc<Mutex<Vec<Settings>>>;

    /// A writer of these printers under the token `tok-1`, and each write it makes.
    fn writer(printers: &[Printer]) -> (SettingsWriter, Written) {
        let settings = Settings {
            token: "tok-1".into(),
            pairing: pairing(EARLIER),
            printers: printers.to_vec(),
            ..Settings::default()
        };
        let written = Written::default();
        let keep = written.clone();
        let save = move |settings: &Settings| {
            keep.lock().unwrap().push(settings.clone());
            Ok(())
        };
        (SettingsWriter::saving_by(settings, save), written)
    }

    /// (id, pairing, unknown) of each printer held.
    fn held(writer: &SettingsWriter) -> Vec<(String, String, bool)> {
        writer.printers().into_iter().map(|(_, p)| (p.printer, p.pairing, p.unknown)).collect()
    }

    fn ids(writer: &SettingsWriter) -> Vec<String> {
        held(writer).into_iter().map(|(id, ..)| id).collect()
    }

    #[test]
    fn a_file_written_is_read_back_the_same() {
        let folder = Folder::new();
        let home = folder.path().join("home");
        let odd = "a \"b\" \\ é\t\n\r\u{8}\u{c}\u{1}\u{7f}🐧";
        let settings = Settings {
            backend_url: "https://penguinslicer.example".into(),
            connector_id: "d0123456789abcdef".into(),
            token: "tok".into(),
            pairing: pairing(NEW),
            printers: vec![
                Printer { name: odd.into(), printer_mqtt_port: 18883, ..printer(P1, "S1") },
                Printer {
                    printer_found_by: "searched".into(),
                    printer_found_at: 1_766_500_000.25,
                    printer_ftps_port: 10990,
                    ..unknown(P2, "S2")
                },
            ],
            pairing_code: String::new(),
        };
        save(&home, &settings).unwrap();
        assert_eq!(settings::read(&home), Ok(settings.clone()));
        // A pairing code of a file of before is never written again, and an address is tidied.
        let before = Settings {
            pairing_code: "7F3K9XQ2".into(),
            backend_url: " https://penguinslicer.example/ ".into(),
            ..settings.clone()
        };
        save(&home, &before).unwrap();
        assert_eq!(settings::read(&home), Ok(settings.clone()));
        save_token(&home, "").unwrap();
        assert_eq!(settings::read(&home), Ok(Settings { token: String::new(), ..settings }));
        assert!(save_token(&home.join("none"), "tok").is_err());
    }

    /// A printer connector of before reads and writes `config.toml` whole and knows of no other.
    #[test]
    fn the_prusas_have_a_file_of_their_own() {
        let folder = Folder::new();
        let home = folder.path();
        let bambu =
            Settings { pairing: pairing(NEW), printers: vec![printer(P1, "S1")], ..Settings::default() };
        save(home, &bambu).unwrap();
        let config = fs::read(home.join(settings::FILE)).unwrap();
        assert!(!home.join(settings::PRUSA_FILE).exists());

        let prusa = Printer {
            pairing: NEW.into(),
            name: "Bench \"MK3S+\"".into(),
            printer_ip: "prusalink.local".into(),
            printer_mqtt_port: 8080,
            username: Some(LOGIN.0.into()),
            access_code: LOGIN.1.into(),
            printer_model: settings::PRUSA_MODEL.into(),
            printer_found_by: "typed".into(),
            ..printer(P2, "CZPX4720X004XC34242")
        };
        let both = Settings { printers: vec![printer(P1, "S1"), prusa.clone()], ..bambu.clone() };
        save(home, &both).unwrap();
        assert_eq!(settings::read(home), Ok(both.clone()));
        assert_eq!(fs::read(home.join(settings::FILE)).unwrap(), config);

        // One of before was paired anew in between: the Prusa is held, and served no more.
        save(home, &Settings { pairing: pairing("2026-12-28T00:00:00Z"), ..both.clone() }).unwrap();
        let read = settings::read(home).unwrap();
        let of_before = Printer { unknown: true, ..prusa };
        assert_eq!(read.printers, [printer(P1, "S1"), of_before]);
        let writer = SettingsWriter::new(home, read);
        writer.drop_unknown_prusas().saved.unwrap();
        assert_eq!(ids(&writer), [P1]);
        assert!(!home.join(settings::PRUSA_FILE).exists());

        // What no person wrote is said to be of that file.
        fs::write(home.join(settings::PRUSA_FILE), format!("[[printers]]\npassword = \"{}", LOGIN.1))
            .unwrap();
        let said = settings::read(home).unwrap_err().to_string();
        assert!(said.contains(settings::PRUSA_FILE) && !said.contains("up words"), "{said}");
    }

    /// The files of `tests/fixtures/` that both connectors write alike. With `WRITE_ALIKE` set, a test
    /// writes its own part of them (`tests/with_packages/test_files_alike.py` says when).
    fn alike(name: &str) -> PathBuf {
        Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures").join(name)
    }

    /// The bytes of each file of a folder.
    fn files(folder: &Path) -> BTreeMap<String, String> {
        let entries = fs::read_dir(folder).unwrap().map(|entry| entry.unwrap());
        entries
            .map(|entry| {
                (entry.file_name().into_string().unwrap(), fs::read_to_string(entry.path()).unwrap())
            })
            .collect()
    }

    fn hold(made: &Path, name: &str) {
        if std::env::var_os("WRITE_ALIKE").is_some() {
            fs::create_dir_all(alike(name)).unwrap();
            for (file, text) in files(made) {
                fs::write(alike(name).join(file), text).unwrap();
            }
        }
        assert_eq!(files(made), files(&alike(name)));
    }

    #[test]
    fn each_form_of_the_file_is_written_back_as_the_python_connector_does() {
        let written = Folder::new();
        for entry in fs::read_dir(alike("settings")).unwrap() {
            let entry = entry.unwrap();
            let home = Folder::new();
            fs::copy(entry.path(), home.path().join(settings::FILE)).unwrap();
            if entry.path().extension().is_some_and(|kind| kind == "toml")
                && let Ok(settings) = settings::read(home.path())
            {
                save(home.path(), &settings).unwrap();
                let text = fs::read(home.path().join(settings::FILE)).unwrap();
                fs::write(written.path().join(entry.file_name()), text).unwrap();
            }
        }
        hold(written.path(), "settings-written");
    }

    /// A settings folder goes from this connector to the Python one and back, each changing it:
    /// `handed-on/1-rust`, `2-python` and `3-rust`. The Python connector's half is in
    /// `tests/with_packages/test_files_alike.py`.
    #[test]
    fn a_settings_folder_goes_to_the_python_connector_and_back() {
        let folder = Folder::new();
        let home = Home(folder.path().to_owned());
        let named = Printer { name: "Shop \"1\" é\\".into(), printer_mqtt_port: 18883, ..printer(P1, "S1") };
        let found = Printer {
            printer_found_by: "searched".into(),
            printer_found_at: 1_766_500_000.25,
            ..unknown(P2, "S2")
        };
        let first = Settings {
            backend_url: "https://penguinslicer.example".into(),
            connector_id: "d0123456789abcdef".into(),
            token: "made-up-token".into(),
            pairing: pairing(EARLIER),
            printers: vec![named.clone(), found, printer("", "S9")],
            pairing_code: String::new(),
        };
        let seen = LastConnection {
            at: 1_766_500_000.0,
            by: By::Run,
            address: Some("192.0.2.10".into()),
            prefix: Some(24),
            router_mac: Some("02:00:00:00:00:01".into()),
            printer_mac: None,
            printer_address: Some("192.0.2.5".into()),
        };
        save(&home.0, &first).unwrap();
        crate::pairing::save_code(&home.pairing_code(), "7F3K9XQ2").unwrap();
        seen.save(&last_connection::path_in(&home.0, "")).unwrap();
        hold(&home.0, "handed-on/1-rust");

        // The Python connector moved a printer, forgot one, gave the one of before its id and added one.
        let folder = Folder::new();
        let home = Home(folder.path().to_owned());
        for (file, text) in files(&alike("handed-on/2-python")) {
            fs::write(home.0.join(file), text).unwrap();
        }
        let of_before = Printer { printer: P3.into(), ..printer("", "S9") };
        let added = Printer { printer_model: "P1S".into(), name: "Lab".into(), ..printer(P4, "S4") };
        let moved = Printer {
            printer_ip: "192.0.2.77".into(),
            printer_found_by: "discovered".into(),
            printer_found_at: 1_766_500_100.5,
            ..named
        };
        let second =
            Settings { printers: vec![moved, of_before, added], token: "made-up-token-2".into(), ..first };
        assert_eq!(settings::read(&home.0), Ok(second.clone()));
        assert_eq!(crate::pairing::load_code(&home.pairing_code()).as_deref(), Some("Q2XK9F37"));
        let path = last_connection::path_in(&home.0, P3);
        assert_eq!(last_connection::load(&path), Some(seen.refreshed(1_766_500_060.5)));

        let writer = SettingsWriter::new(&home.0, second);
        let key = writer.with_id(P4).unwrap().0;
        writer.update(key, |printer| printer.access_code = "87654321".into()).saved.unwrap();
        writer.set_token("").saved.unwrap();
        paths::remove(&home.pairing_code()).unwrap();
        last_connection::load(&path).unwrap().refreshed(1_766_500_120.0).save(&path).unwrap();
        hold(&home.0, "handed-on/3-rust");
    }

    #[test]
    fn a_printer_with_no_ports_has_its_own() {
        assert_eq!(printer(P1, "S1").place().ports, Ports::default());
        let ports = Printer { printer_mqtt_port: 18883, ..printer(P1, "S1") }.ports();
        assert_eq!(ports, Ports { mqtt: Some(18883), ftps: None });
    }

    #[test]
    fn an_addition_is_written_under_the_token_and_the_pairing_held_now() {
        let (writer, written) = writer(&[]);
        let key =
            writer.add(Printer { pairing: String::new(), ..printer(P2, "S2") }, "tok-1").result.unwrap();
        assert_eq!(writer.printer(key), Some(printer(P2, "S2")));
        assert_eq!(writer.with_id(P2), Some((key, printer(P2, "S2"))));
        assert_eq!(written.lock().unwrap().len(), 1);
    }

    #[test]
    fn an_addition_under_another_token_or_a_forgotten_id_is_never_written() {
        let (writer, written) = writer(&[]);
        assert!(!writer.forget(P3).result);
        assert!(writer.was_forgotten(P3) && !writer.was_forgotten(P2));
        for (id, token) in [(P2, "tok-0"), (P3, "tok-1"), ("", "tok-1")] {
            assert_eq!(writer.add(printer(id, "S"), token).result, None);
        }
        writer.set_token("").saved.unwrap();
        assert_eq!(writer.add(printer(P2, "S"), "").result, None);
        assert_eq!((ids(&writer), written.lock().unwrap().len()), (vec![], 1));
    }

    #[test]
    fn an_addition_takes_the_place_of_an_unknown_printer_of_its_serial_number() {
        let (writer, _) = writer(&[unknown(P1, "01S00C2"), printer(P3, "01S00C3")]);
        assert!(writer.add(printer(P2, " 01s00c2"), "tok-1").result.is_some());
        assert_eq!(ids(&writer), [P3, P2]);
    }

    #[test]
    fn there_is_no_room_past_ten_printers() {
        let ten: Vec<_> = (0..10).map(|n| printer(&format!("p{n:016x}"), &format!("S{n}"))).collect();
        let (writer, written) = writer(&ten);
        assert_eq!(writer.add(printer("pffffffffffffffff", "S99"), "tok-1").result, None);
        assert!(written.lock().unwrap().is_empty());
        assert!(writer.add(printer(P1, "S1"), "tok-1").result.is_some(), "one held already");
        assert_eq!(writer.printers().len(), 10);
    }

    #[test]
    fn a_late_change_does_not_put_a_forgotten_printer_back() {
        let (writer, written) = writer(&[printer(P1, "S1"), printer("", "S9")]);
        let key = writer.with_id(P1).unwrap().0;
        assert!(writer.forget(P1).result);
        assert!(!writer.update(key, |printer| printer.printer_ip = "192.0.2.77".into()).result);
        assert_eq!((writer.printer(key), ids(&writer)), (None, vec![String::new()]));
        assert!(!writer.forget(P1).result && !writer.forget("").result);
        assert_eq!(writer.with_id(""), None);
        assert_eq!(written.lock().unwrap().len(), 1);
    }

    #[test]
    fn a_change_is_written_once_and_the_printer_of_before_gets_its_id() {
        let (writer, written) = writer(&[printer("", "S9")]);
        let key = writer.printers()[0].0;
        for _ in 0..2 {
            assert!(writer.update(key, |printer| printer.printer = P1.into()).result);
        }
        assert_eq!(writer.with_id(P1).unwrap().0, key);
        assert_eq!(written.lock().unwrap().len(), 1);
    }

    #[test]
    fn changes_from_several_threads_lose_nothing() {
        let (writer, written) = writer(&[printer(P1, "S1"), printer(P2, "S2")]);
        let [staying, going] = [P1, P2].map(|id| writer.with_id(id).unwrap().0);
        std::thread::scope(|threads| {
            threads.spawn(|| writer.forget(P2).saved.unwrap());
            for (key, ip) in [(staying, "192.0.2.77"), (going, "192.0.2.78")] {
                let writer = &writer;
                threads.spawn(move || writer.update(key, |p| p.printer_ip = ip.into()).saved.unwrap());
            }
            threads.spawn(|| writer.add(printer(P3, "S3"), "tok-1").saved.unwrap());
        });
        assert_eq!(ids(&writer), [P1, P3]);
        assert_eq!(writer.printer(staying).unwrap().printer_ip, "192.0.2.77");
        assert_eq!(written.lock().unwrap().last(), Some(&writer.settings()));
    }

    #[test]
    fn pairing_again_keeps_the_printers_the_answer_names() {
        let (writer, _) =
            writer(&[printer(P1, "S1"), printer(P2, "S2"), printer("", "S9"), unknown(P3, "S3")]);
        let named = [P1.to_owned(), P3.to_owned()];
        assert_eq!(writer.paired("tok-2", pairing(NEW), Some(&named), false).result, Vec::<String>::new());
        let now = |id: &str| (id.to_owned(), NEW.to_owned(), false);
        assert_eq!(held(&writer), [now(P1), (P2.into(), EARLIER.into(), true), now(""), now(P3)]);
        assert_eq!((writer.settings().token, writer.settings().pairing), ("tok-2".into(), pairing(NEW)));
    }

    #[test]
    fn pairing_again_after_a_removal_clears_the_earlier_pairings_printers() {
        let (writer, _) = writer(&[printer(P1, "S1"), unknown(P3, "S3")]);
        assert_eq!(writer.paired("tok-2", pairing(NEW), Some(&[]), true).result, [P1]);
        assert_eq!(ids(&writer), [P3]);
        assert!(writer.was_forgotten(P1));
    }

    #[test]
    fn an_answer_that_says_nothing_of_the_printers_keeps_them_all() {
        let (writer, _) = writer(&[printer(P1, "S1"), unknown(P3, "S3")]);
        assert_eq!(writer.paired("tok-2", pairing(NEW), None, false).result, Vec::<String>::new());
        let unknown = (P3.to_owned(), "2026-10-01T00:00:00Z".to_owned(), true);
        assert_eq!(held(&writer), [(P1.into(), NEW.into(), false), unknown]);
    }

    #[test]
    fn a_removed_pairing_takes_its_printers_and_the_token_and_nothing_else() {
        let (writer, _) = writer(&[printer(P1, "S1"), printer("", "S9"), unknown(P3, "S3")]);
        assert_eq!(writer.removed(EARLIER).result, [P1, ""]);
        assert_eq!(ids(&writer), [P3]);
        assert_eq!((writer.settings().token, writer.settings().pairing), (String::new(), pairing(EARLIER)));
        assert!(writer.was_forgotten(P1) && !writer.was_forgotten(""));
    }

    #[test]
    fn a_write_that_fails_keeps_the_change_in_memory() {
        let settings = Settings { printers: vec![printer(P1, "S1")], ..Settings::default() };
        let writer = SettingsWriter::saving_by(settings, |_| Err(io::Error::other("the disk is full")));
        let changed = writer.forget(P1);
        assert!(changed.result && changed.saved.is_err());
        assert_eq!(ids(&writer), Vec::<String>::new());
    }

    /// Wait for the settings of `folder`; at each look `act` is given its number. What was said.
    fn wait(
        folder: &Folder,
        act: impl Fn(u64) + Send + Sync + 'static,
    ) -> (Option<Settings>, Vec<(String, bool)>) {
        let clock = FakeClock::new();
        let looks = Mutex::new(0);
        clock.in_sleep(move |_| {
            *looks.lock().unwrap() += 1;
            act(*looks.lock().unwrap());
        });
        let said = Mutex::new(Vec::new());
        let say = |line: &str, again: bool| said.lock().unwrap().push((line.to_owned(), again));
        let got = wait_for_settings(folder.path(), &*clock, &clock.stop, ("`connector pair`", 5.0), &say);
        (got, said.into_inner().unwrap())
    }

    #[test]
    fn the_settings_are_waited_for_and_the_reason_said_once_a_minute() {
        let folder = Folder::new();
        let path = folder.path().join(settings::FILE);
        let at = path.clone();
        let (got, said) = wait(&folder, move |look| match look {
            20 => fs::write(&at, b"\xff\xfet\0").unwrap(),
            22 => fs::write(&at, "token = \"cut sh").unwrap(),
            23 => fs::write(&at, "token = \"tok\"").unwrap(),
            _ => {}
        });
        assert_eq!(got.unwrap().token, "tok");
        let line = |reason: &str| format!("waiting for {} -- {reason}", path.display());
        let first = line("run `connector pair` first");
        let utf_8 =
            "cannot read it: it is not saved as UTF-8 text; save it as UTF-8, or run `connector pair` again";
        let cut = "cannot read it: line 1 is not of the form the file takes";
        let expected = [
            (first.clone(), false),
            (first + " (waited 60s)", true),
            (line(utf_8), false),
            (line(cut), false),
        ];
        assert_eq!(said, expected);
        assert_eq!(wait(&folder, |_| panic!("no wait")).1, []);
    }

    #[test]
    fn a_stop_ends_the_wait_for_the_settings() {
        let clock = FakeClock::new();
        let stop = clock.stop.clone();
        clock.in_sleep(move |_| stop.ask());
        let folder = Folder::new();
        assert_eq!(wait_for_settings(folder.path(), &*clock, &clock.stop, ("pair", 5.0), &|_, _| {}), None);
        assert_eq!(clock.slept(), [5.0]);
    }
}
