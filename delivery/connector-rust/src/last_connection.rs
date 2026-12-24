//! The file of a printer's last connection, from `last_connection.py`: when a message of the printer
//! last came, by the computer's own clock, and what the computer saw of the network then. An outage
//! is judged against it, also by a connector that started during the outage.
//!
//! It stays on this computer, and holds no secret. What leaves the computer of its hardware
//! addresses is a digest.

use std::fs;
use std::io;
use std::path::{Path, PathBuf};

use serde_json::{Value, json};

use crate::{paths, python_json};

/// Who wrote the file.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum By {
    /// `run`, at a working connection.
    Run,
    /// `pair` of a connector of before, when the printer answered it.
    Pair,
}

impl By {
    fn word(self) -> &'static str {
        match self {
            Self::Run => "run",
            Self::Pair => "pair",
        }
    }
}

#[derive(Clone, Debug, PartialEq)]
pub struct LastConnection {
    /// Seconds since 1970.
    pub at: f64,
    pub by: By,
    /// This computer's address toward the printer, and the size of its network.
    pub address: Option<String>,
    pub prefix: Option<i64>,
    /// Hardware addresses, the printer's when the system gave one.
    pub router_mac: Option<String>,
    pub printer_mac: Option<String>,
    pub printer_address: Option<String>,
}

/// The file of one printer. The one printer of a settings folder of before, which has no id yet,
/// keeps the name of before.
pub fn path_in(home: &Path, printer: &str) -> PathBuf {
    if printer.is_empty() {
        home.join("last-connection.json")
    } else {
        home.join(format!("last-connection-{printer}.json"))
    }
}

/// The printer of before was given this id: its file takes the name that goes with it.
pub fn moved(home: &Path, printer: &str) -> io::Result<()> {
    fs::rename(path_in(home, ""), path_in(home, printer))
}

/// None when there is no file or it cannot be read.
pub fn load(path: &Path) -> Option<LastConnection> {
    let file: Value = python_json::read(&fs::read(path).ok()?)?;
    let text = |key: &str| file[key].as_str().filter(|text| !text.is_empty()).map(str::to_owned);
    Some(LastConnection {
        at: file["at"].as_f64()?,
        by: [By::Run, By::Pair].into_iter().find(|by| file["by"] == by.word())?,
        address: text("address"),
        prefix: file["prefix"].as_i64(),
        router_mac: text("router_mac"),
        printer_mac: text("printer_mac"),
        printer_address: text("printer_address"),
    })
}

impl LastConnection {
    pub fn save(&self, path: &Path) -> io::Result<()> {
        let file = json!({
            "at": self.at,
            "by": self.by.word(),
            "address": self.address,
            "prefix": self.prefix,
            "router_mac": self.router_mac,
            "printer_mac": self.printer_mac,
            "printer_address": self.printer_address,
        });
        paths::write_whole(path, python_json::text(&file).as_bytes())
    }

    /// The same network, seen again at a later time.
    pub fn refreshed(&self, at: f64) -> Self {
        Self { at, by: By::Run, ..self.clone() }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::fakes::Folder;

    fn seen() -> LastConnection {
        LastConnection {
            at: 1_766_500_000.0,
            by: By::Pair,
            address: Some("192.0.2.10".into()),
            prefix: Some(24),
            router_mac: Some("02:00:00:00:00:01".into()),
            printer_mac: None,
            printer_address: Some("192.0.2.20".into()),
        }
    }

    #[test]
    fn what_is_saved_is_read_back_and_refreshed_by_run() {
        let folder = Folder::new();
        let path = path_in(folder.path(), "");
        seen().save(&path).unwrap();
        assert_eq!(load(&path), Some(seen()));
        let later = load(&path).unwrap().refreshed(1_766_500_060.5);
        assert_eq!(later, LastConnection { at: 1_766_500_060.5, by: By::Run, ..seen() });
    }

    #[test]
    fn each_printer_has_its_own_file_and_the_one_of_before_moves_to_it() {
        let folder = Folder::new();
        let home = folder.path();
        assert!(moved(home, "p0123456789abcdef").is_err(), "there is none to move");
        seen().save(&path_in(home, "")).unwrap();
        moved(home, "p0123456789abcdef").unwrap();
        assert_eq!(load(&path_in(home, "")), None);
        assert_eq!(load(&home.join("last-connection-p0123456789abcdef.json")), Some(seen()));
    }

    #[test]
    fn a_file_of_another_form_is_none_and_a_field_of_another_form_is_left_out() {
        let folder = Folder::new();
        let path = folder.path().join("a.json");
        let read = |text: &str| {
            fs::write(&path, text).unwrap();
            load(&path)
        };
        for wrong in [
            "",
            "[]",
            "{",
            r#"{"at": "1", "by": "run"}"#,
            r#"{"at": true, "by": "run"}"#,
            r#"{"at": 1, "by": "me"}"#,
        ] {
            assert_eq!(read(wrong), None, "{wrong}");
        }
        let odd = r#"{"at": 5, "by": "run", "address": "", "prefix": "24", "router_mac": 7, "more": 1}"#;
        let none = LastConnection {
            at: 5.0,
            by: By::Run,
            address: None,
            prefix: None,
            router_mac: None,
            printer_mac: None,
            printer_address: None,
        };
        assert_eq!(read(odd), Some(none));
    }
}
