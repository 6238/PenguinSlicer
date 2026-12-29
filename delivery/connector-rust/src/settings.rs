//! Reading the settings file, `config.toml` in the settings folder, in every form the Python
//! connector reads (its `config.py`). `settings_writer.rs` writes it.

use std::fmt;
use std::path::Path;

use toml::{Table, Value};

use crate::additions::read_prusa_address;

pub const FILE: &str = "config.toml";
/// The Prusa printers, in a file of their own: a printer connector of before reads and writes `config.toml`
/// whole, and would drop what it does not know.
pub const PRUSA_FILE: &str = "prusa-printers.toml";
/// The one kind of Prusa there is so far.
pub const PRUSA_MODEL: &str = "MK3S+";
/// The PenguinSlicer this program belongs to, used only when there are no settings.
pub const BUILT_IN_ADDRESS: &str = "https://penguinslicer.popcornpenguins.com";
/// The most printers a connector holds.
pub const MAX_PRINTERS: usize = 10;

/// The settings. The token and the access codes are secrets: `Debug` shows neither.
#[derive(Clone, Default, PartialEq)]
pub struct Settings {
    pub backend_url: String,
    pub connector_id: String,
    pub token: String,
    pub pairing: Option<Pairing>,
    pub printers: Vec<Printer>,
    /// A pairing code a file of before still holds.
    pub pairing_code: String,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Pairing {
    pub group: String,
    pub paired_at: String,
}

#[derive(Clone, Default, PartialEq)]
pub struct Printer {
    pub printer: String,
    pub pairing: String,
    pub unknown: bool,
    pub name: String,
    pub printer_ip: String,
    pub printer_serial: String,
    pub access_code: String,
    pub printer_model: String,
    pub printer_found_by: String,
    pub printer_found_at: f64,
    /// 0 is the printer's own port.
    pub printer_mqtt_port: u16,
    pub printer_ftps_port: u16,
    /// A Prusa's, whose password is `access_code` and whose PrusaLink's port is `printer_mqtt_port`. None
    /// for a Bambu Lab printer.
    pub username: Option<String>,
}

impl Printer {
    pub fn is_prusa(&self) -> bool {
        self.username.is_some()
    }

    /// A Prusa's address as a person types it: with its port when that is not 80.
    pub fn prusa_address(&self) -> String {
        match self.printer_mqtt_port {
            0 | 80 => self.printer_ip.clone(),
            port => format!("{}:{port}", self.printer_ip),
        }
    }
}

impl fmt::Debug for Settings {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "Settings({}, {}, printers={})", self.backend_url, self.connector_id, self.printers.len())
    }
}

impl fmt::Debug for Printer {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "Printer({}, {}, unknown={})", self.printer, self.printer_ip, self.unknown)
    }
}

/// Why the file could not be read. No form of it holds a value of the file.
#[derive(Debug, PartialEq)]
pub enum NotRead {
    NotThere,
    /// Saved by an editor in another encoding.
    NotUtf8,
    /// `[printers]` written for `[[printers]]`: read as no printer, every printer would be lost
    /// at the next write.
    PrintersNotAList,
    Other(String),
}

impl fmt::Display for NotRead {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            NotRead::NotThere => write!(f, "there is no such file"),
            NotRead::NotUtf8 => write!(f, "it is not saved as UTF-8 text"),
            NotRead::PrintersNotAList => write!(
                f,
                "Its printers are written as one [printers] table. Each printer is its own \
                 [[printers]] table, with two brackets on each side."
            ),
            NotRead::Other(reason) => write!(f, "{reason}"),
        }
    }
}

/// Read the settings in the settings folder `home`: `config.toml`, and the Prusa printers beside it. An
/// unknown key is ignored.
pub fn read(home: &Path) -> Result<Settings, NotRead> {
    let mut settings = parse(&text_of(&home.join(FILE))?)?;
    let prusas = match text_of(&home.join(PRUSA_FILE)) {
        Ok(text) => prusas(&text),
        Err(NotRead::NotThere) => return Ok(settings),
        Err(error) => Err(error),
    };
    // A person is told of `config.toml` unless the reason names another.
    let prusas =
        prusas.map_err(|error| NotRead::Other(format!("{PRUSA_FILE} in the same folder: {error}")))?;
    let own = settings.pairing.as_ref().map(|pairing| pairing.paired_at.as_str()).unwrap_or_default();
    let of_now = |printer: Printer| {
        // A printer connector of before paired anew, and knew nothing of this printer.
        let unknown = printer.pairing != own;
        Printer { unknown, ..printer }
    };
    settings.printers.extend(prusas.into_iter().map(of_now));
    settings.printers.truncate(MAX_PRINTERS);
    Ok(settings)
}

fn text_of(path: &Path) -> Result<String, NotRead> {
    let bytes = std::fs::read(path).map_err(|error| match error.kind() {
        std::io::ErrorKind::NotFound => NotRead::NotThere,
        _ => NotRead::Other(error.to_string()),
    })?;
    String::from_utf8(bytes).map_err(|_| NotRead::NotUtf8)
}

/// The Prusa printers of their file's text. One without an address, a username or an id is none.
fn prusas(text: &str) -> Result<Vec<Printer>, NotRead> {
    let file = table(text)?;
    let tables = match file.get("printers") {
        Some(Value::Array(tables)) => tables,
        Some(_) => return Err(NotRead::PrintersNotAList),
        None => return Ok(vec![]),
    };
    let one = |table: &Table| {
        let address = words(table, "address");
        let (host, ports) = read_prusa_address(&address)?;
        let printer = Printer {
            printer: words(table, "printer"),
            pairing: words(table, "pairing"),
            name: words(table, "name"),
            printer_ip: host,
            printer_serial: words(table, "serial"),
            access_code: words(table, "password"),
            printer_model: words(table, "model"),
            printer_found_by: "typed".into(),
            printer_mqtt_port: ports.mqtt.unwrap_or(0),
            username: Some(words(table, "username")).filter(|name| !name.is_empty()),
            ..Printer::default()
        };
        (printer.is_prusa() && is_id('p', &printer.printer)).then_some(printer)
    };
    Ok(tables.iter().filter_map(Value::as_table).filter_map(one).collect())
}

fn parse(text: &str) -> Result<Settings, NotRead> {
    let file = table(text)?;
    let printers = match file.get("printers") {
        Some(Value::Array(tables)) => {
            tables.iter().filter_map(Value::as_table).map(printer).take(MAX_PRINTERS).collect()
        }
        Some(_) => return Err(NotRead::PrintersNotAList),
        None => printer_of_before(&file).into_iter().collect(),
    };
    Ok(Settings {
        backend_url: normalized(&words(&file, "backend_url")).to_owned(),
        connector_id: words(&file, "connector_id"),
        token: words(&file, "token"),
        pairing: file.get("pairing").and_then(Value::as_table).and_then(pairing),
        printers,
        pairing_code: words(&file, "pairing_code"),
    })
}

fn table(text: &str) -> Result<Table, NotRead> {
    // An editor's mark before the text, which the Python connector does not read past either.
    if text.starts_with('\u{feff}') {
        return Err(NotRead::NotUtf8);
    }
    text.parse().map_err(|error: toml::de::Error| {
        // Its message alone: its long form quotes the line, which may hold an access code.
        let line = error.span().map(|span| 1 + text[..span.start].matches('\n').count());
        NotRead::Other(match line {
            Some(line) => format!("line {line} is not of the form the file takes"),
            None => "it is not of the form the file takes".to_owned(),
        })
    })
}

/// A text of the file. A hand edit that wrote a number where text belongs is no value.
fn words(table: &Table, key: &str) -> String {
    table.get(key).and_then(Value::as_str).unwrap_or_default().to_owned()
}

fn pairing(table: &Table) -> Option<Pairing> {
    let paired_at = words(table, "paired_at");
    (!paired_at.is_empty()).then(|| Pairing { group: words(table, "group"), paired_at })
}

fn printer(table: &Table) -> Printer {
    let mut entry = Printer {
        printer: words(table, "printer"),
        pairing: words(table, "pairing"),
        unknown: table.get("unknown") == Some(&Value::Boolean(true)),
        name: words(table, "name"),
        printer_ip: words(table, "printer_ip"),
        printer_serial: words(table, "printer_serial"),
        access_code: words(table, "access_code"),
        printer_model: words(table, "printer_model"),
        printer_found_by: words(table, "printer_found_by"),
        printer_found_at: 0.0,
        printer_mqtt_port: port(table, "printer_mqtt_port"),
        printer_ftps_port: port(table, "printer_ftps_port"),
        username: None,
    };
    if matches!(entry.printer_found_by.as_str(), "entered" | "searched" | "discovered") {
        entry.printer_found_at = match table.get("printer_found_at") {
            Some(Value::Float(at)) => *at,
            Some(Value::Integer(at)) => *at as f64,
            _ => 0.0,
        };
    } else {
        entry.printer_found_by.clear();
    }
    if !is_id('p', &entry.printer) {
        entry.printer.clear();
    }
    entry
}

/// The one printer of settings from before several printers, whose fields stand at the top of
/// the file.
fn printer_of_before(file: &Table) -> Option<Printer> {
    const SAME: [&str; 8] = [
        "printer_ip",
        "printer_serial",
        "access_code",
        "printer_model",
        "printer_found_by",
        "printer_found_at",
        "printer_mqtt_port",
        "printer_ftps_port",
    ];
    ["printer_ip", "printer_serial", "access_code"]
        .iter()
        .any(|key| file.get(*key).is_some_and(is_something))
        .then(|| {
            let mut table: Table =
                SAME.iter().filter_map(|key| Some((key.to_string(), file.get(*key)?.clone()))).collect();
            if let Some(name) = file.get("printer_name") {
                table.insert("name".to_owned(), name.clone());
            }
            printer(&table)
        })
}

/// What Python takes as true.
fn is_something(value: &Value) -> bool {
    match value {
        Value::String(text) => !text.is_empty(),
        Value::Integer(n) => *n != 0,
        Value::Float(n) => *n != 0.0,
        Value::Boolean(yes) => *yes,
        Value::Datetime(_) => true,
        Value::Array(items) => !items.is_empty(),
        Value::Table(table) => !table.is_empty(),
    }
}

fn port(table: &Table, key: &str) -> u16 {
    table.get(key).and_then(Value::as_integer).and_then(|n| u16::try_from(n).ok()).unwrap_or(0)
}

/// Whether this is `letter` and sixteen lowercase hexadecimal digits: the form of every id but a
/// job's. A printer's letter is `p`, the connector's `d`.
pub fn is_id(letter: char, text: &str) -> bool {
    text.strip_prefix(letter)
        .is_some_and(|rest| rest.len() == 16 && rest.bytes().all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f')))
}

/// An address without the space round it and its closing slashes.
pub fn normalized(address: &str) -> &str {
    address.trim().trim_end_matches('/')
}

/// The host of an address the connector may talk to, without its port.
pub fn host(address: &str) -> String {
    let rest = normalized(address).split_once("://").map_or("", |(_, rest)| rest);
    let host = match rest.strip_prefix('[') {
        Some(rest) => rest.split(']').next(),
        None => rest.split(':').next(),
    };
    host.unwrap_or_default().to_lowercase()
}

/// Whether this is an address the connector may talk to: `http` or `https`, a host of letters,
/// digits, dots and hyphens or an IPv6 address in brackets, perhaps a port, and no path.
pub fn is_address(address: &str) -> bool {
    let Some((scheme, rest)) = normalized(address).split_once("://") else { return false };
    if !scheme.eq_ignore_ascii_case("http") && !scheme.eq_ignore_ascii_case("https") {
        return false;
    }
    let (host_is_right, port) = match rest.strip_prefix('[') {
        Some(rest) => {
            let Some((host, port)) = rest.split_once(']') else { return false };
            (!host.is_empty() && host.bytes().all(|b| b.is_ascii_hexdigit() || b == b':' || b == b'.'), port)
        }
        None => {
            let (host, port) = rest.split_at(rest.find(':').unwrap_or(rest.len()));
            (
                !host.is_empty() && host.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'.' || b == b'-'),
                port,
            )
        }
    };
    host_is_right
        && (port.is_empty()
            || port.strip_prefix(':').is_some_and(|digits| {
                (1..=5).contains(&digits.len())
                    && digits.bytes().all(|b| b.is_ascii_digit())
                    && digits.parse::<u16>().is_ok_and(|n| n > 0)
            }))
}

/// Whether two addresses name the same PenguinSlicer: as written, but for the closing slash and
/// the case of the scheme and the host.
pub fn same_address(one: &str, other: &str) -> bool {
    normalized(one).eq_ignore_ascii_case(normalized(other))
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::{Value as Json, json};

    fn shown(settings: &Settings) -> Json {
        json!({
            "backend_url": settings.backend_url,
            "connector_id": settings.connector_id,
            "token": settings.token,
            "pairing": settings.pairing.as_ref().map(|p| json!({"group": p.group, "paired_at": p.paired_at})),
            "pairing_code": settings.pairing_code,
            "printers": settings.printers.iter().map(|p| json!({
                "printer": p.printer, "pairing": p.pairing, "unknown": p.unknown, "name": p.name,
                "printer_ip": p.printer_ip, "printer_serial": p.printer_serial,
                "access_code": p.access_code, "printer_model": p.printer_model,
                "printer_found_by": p.printer_found_by, "printer_found_at": p.printer_found_at,
                "printer_mqtt_port": p.printer_mqtt_port, "printer_ftps_port": p.printer_ftps_port,
            })).collect::<Vec<_>>(),
        })
    }

    /// tests/test_settings_alike.py holds the Python connector's own reading to the same files.
    #[test]
    fn every_form_of_the_file_is_read_as_the_python_connector_reads_it() {
        let folder = Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures/settings");
        let expected: Json =
            serde_json::from_slice(&std::fs::read(folder.join("expected.json")).unwrap()).unwrap();
        for (name, expected) in expected.as_object().unwrap() {
            let bytes = std::fs::read(folder.join(name)).unwrap();
            let got = match String::from_utf8(bytes).map_err(|_| NotRead::NotUtf8).and_then(|t| parse(&t)) {
                Ok(settings) => shown(&settings),
                Err(NotRead::PrintersNotAList) => json!("printers not a list"),
                Err(_) => json!("not read"),
            };
            assert_eq!(&got, expected, "{name}");
        }
    }

    #[test]
    fn a_file_that_cannot_be_read_is_told_from_none_and_names_no_value() {
        assert_eq!(read(Path::new("/nowhere/at/all")), Err(NotRead::NotThere));
        let Err(NotRead::Other(said)) = parse("token = \"t\"\naccess_code = \"SECRET99") else { panic!() };
        assert!(said.contains("line 2") && !said.contains("SECRET99"), "{said}");
        assert!(!format!("{:?}", parse("token = \"SECRET99\"").unwrap()).contains("SECRET99"));
    }

    #[test]
    fn the_address_rule() {
        for right in [
            "http://a",
            "https://penguinslicer.popcornpenguins.com",
            "HTTPS://A.example/",
            " http://1.2.3.4:8600 ",
            "http://[::1]:80",
            "http://host:65535",
        ] {
            assert!(is_address(right), "{right}");
        }
        for wrong in [
            "",
            "penguinslicer",
            "ftp://a",
            "http://",
            "http://a/b",
            "http://a?b",
            "http://user@a",
            "http://a:0",
            "http://a:65536",
            "http://a:",
            "http://a:+80",
            "http://a b",
            "http://[]",
            "http://[::1",
            "http://[::1]x",
            "http://é",
            "http://a:123456",
            "http://a:80:90",
        ] {
            assert!(!is_address(wrong), "{wrong}");
        }
        assert!(is_address(BUILT_IN_ADDRESS));
        for (address, name) in [
            ("https://Penguinslicer.example/", "penguinslicer.example"),
            ("http://127.0.0.1:5000", "127.0.0.1"),
            ("http://[::1]:5000", "::1"),
            ("nowhere", ""),
        ] {
            assert_eq!(host(address), name);
        }
    }

    #[test]
    fn two_spellings_of_one_address_are_the_same() {
        assert!(same_address("https://A.example/", "HTTPS://a.example"));
        assert!(!same_address("http://a.example", "https://a.example"));
        assert!(!same_address("http://a.example", "http://a.example:80"));
    }
}
