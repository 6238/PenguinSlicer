//! The note of a start command, in the connector's home, from `start_record.py`: a connector that
//! starts and finds one holds its printer until the evidence settles what became of the command,
//! whatever PenguinSlicer remembers.
//!
//! It is written before the command goes, marked `sent` once it has gone, and removed when the evidence
//! settles it. The Python connector reads and writes the same form. The time in it is for a person: the
//! computer's clock may be wrong or jump, so no wait is measured from it.

use std::fs::File;
use std::io::{self, Read};
use std::path::Path;

use serde_json::{Value, json};

use crate::{dates, paths, python_json};

const VERSION: u64 = 1;
/// A note is a few hundred bytes. Anything far larger is not one.
const MAX_BYTES: u64 = 64 * 1024;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Phase {
    /// Written before the command goes: whether it reached the printer is not known.
    Sending,
    /// Written after it went, or may have gone.
    Sent,
}

impl Phase {
    pub fn word(self) -> &'static str {
        match self {
            Self::Sending => "sending",
            Self::Sent => "sent",
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Note {
    pub job: String,
    pub name: String,
    /// The printer's serial number, or nothing.
    pub printer: String,
    pub phase: Phase,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Found {
    Nothing,
    Note(Note),
    /// It is there and cannot be read or understood, and why, for the log. It holds the printer like
    /// any other, and never frees it.
    Damaged(String),
}

pub fn load(path: &Path) -> Found {
    let mut bytes = Vec::new();
    match File::open(path).and_then(|file| file.take(MAX_BYTES + 1).read_to_end(&mut bytes)) {
        Err(error) if error.kind() == io::ErrorKind::NotFound => return Found::Nothing,
        Err(error) => return Found::Damaged(format!("could not be read ({error})")),
        Ok(_) => {}
    }
    if bytes.len() as u64 > MAX_BYTES {
        return Found::Damaged(format!("is larger than {MAX_BYTES} bytes"));
    }
    read(&bytes).map_or_else(|why| Found::Damaged(why.to_owned()), Found::Note)
}

fn read(bytes: &[u8]) -> Result<Note, &'static str> {
    let note: Value = python_json::read(bytes).ok_or("is not readable JSON")?;
    if note.get("version").and_then(Value::as_f64) != Some(VERSION as f64) {
        return Err("is not a note of this version");
    }
    let text = |key: &str| note.get(key).and_then(Value::as_str);
    let named = |key: &str| text(key).filter(|text| !text.is_empty()).map(str::to_owned);
    Ok(Note {
        job: named("job_id").ok_or("has no usable job_id")?,
        name: named("remote_name").ok_or("has no usable remote_name")?,
        printer: text("printer").ok_or("has no usable printer")?.to_owned(),
        phase: [Phase::Sending, Phase::Sent]
            .into_iter()
            .find(|phase| text("phase") == Some(phase.word()))
            .ok_or("has no usable phase")?,
    })
}

/// Write it whole. On an error the note that was there, or none, is as it was.
pub fn save(path: &Path, note: &Note, wall: f64) -> io::Result<()> {
    let text = python_json::text(&json!({
        "version": VERSION,
        "job_id": note.job,
        "remote_name": note.name,
        "printer": note.printer,
        "phase": note.phase.word(),
        // To the second, as the Python connector writes it.
        "written_at": format!("{}Z", &dates::utc(wall)[..19]),
    }));
    paths::write_whole(path, text.as_bytes())
}

#[cfg(test)]
mod tests {
    use std::fs;

    use super::*;
    use crate::fakes::Folder;

    fn note(phase: Phase) -> Note {
        let [job, name, printer] = ["j8f3a2c1", "part-j8f3a2c1.gcode.3mf", "STANDIN0001"].map(str::to_owned);
        Note { job, name, printer, phase }
    }

    #[test]
    fn a_note_is_written_in_the_form_of_the_python_connector_and_read_back() {
        let folder = Folder::new();
        let path = folder.path().join("start.json");
        assert_eq!(load(&path), Found::Nothing);
        for phase in [Phase::Sending, Phase::Sent] {
            save(&path, &note(phase), 1_766_500_000.9).unwrap();
            assert_eq!(load(&path), Found::Note(note(phase)));
        }
        assert_eq!(
            fs::read_to_string(&path).unwrap(),
            r#"{"version": 1, "job_id": "j8f3a2c1", "remote_name": "part-j8f3a2c1.gcode.3mf", "printer": "STANDIN0001", "phase": "sent", "written_at": "2025-12-23T14:26:40Z"}"#
        );
    }

    #[test]
    fn a_note_that_cannot_be_understood_is_damaged_and_never_nothing() {
        let folder = Folder::new();
        let path = folder.path().join("start.json");
        let whole = |key: &str, value: Value| {
            let mut note = json!({"version": 1, "job_id": "j1234567", "remote_name": "a", "printer": "",
                                  "phase": "sent"});
            note[key] = value;
            note.to_string()
        };
        fs::write(&path, whole("printer", "".into())).unwrap();
        assert!(matches!(load(&path), Found::Note(_)));
        for (text, why) in [
            (String::new(), "is not readable JSON"),
            ("{\"version\": 1, \"job".into(), "is not readable JSON"),
            ("[]".into(), "is not a note of this version"),
            (whole("version", 2.into()), "is not a note of this version"),
            (whole("job_id", "".into()), "has no usable job_id"),
            (whole("remote_name", 7.into()), "has no usable remote_name"),
            (whole("printer", Value::Null), "has no usable printer"),
            (whole("phase", "gone".into()), "has no usable phase"),
            (" ".repeat(70_000), "is larger than 65536 bytes"),
        ] {
            fs::write(&path, text).unwrap();
            assert_eq!(load(&path), Found::Damaged(why.into()));
        }
        fs::write(&path, b"\xff\xfe").unwrap();
        assert!(matches!(load(&path), Found::Damaged(_)));
        // A folder in its place cannot be read as a file.
        fs::remove_file(&path).unwrap();
        fs::create_dir(&path).unwrap();
        assert!(matches!(load(&path), Found::Damaged(why) if why.starts_with("could not be read")));
    }

    #[test]
    fn a_note_that_cannot_be_written_leaves_the_one_before() {
        let folder = Folder::new();
        let path = folder.path().join("start.json");
        save(&path, &note(Phase::Sending), 0.0).unwrap();
        // The second file cannot be made where a folder has its name.
        fs::create_dir(folder.path().join("start.json.tmp")).unwrap();
        assert!(save(&path, &note(Phase::Sent), 0.0).is_err());
        assert_eq!(load(&path), Found::Note(note(Phase::Sending)));
    }
}
