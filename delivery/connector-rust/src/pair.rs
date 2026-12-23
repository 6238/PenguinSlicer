//! The command `pair`, from `__main__.py` (`cmd_pair`): a new pairing code, to type into PenguinSlicer. It
//! asks nothing and forgets no printer: the token goes, and `run` offers the code with the pairing of
//! before, whose answer decides what stays.

use std::io;
use std::path::Path;

use crate::pairing::{is_connector_id, new_connector_id, save_code, shown};
use crate::paths::Home;
use crate::ports::Chance;
use crate::settings::{self, Settings};
use crate::settings_writer;
use crate::timing::Timing;
use crate::typed::Typed;

/// The settings with the pairing taken out, for PenguinSlicer at `backend`. Those of another
/// PenguinSlicer keep the connector's id alone: their pairing and printers are not this one's.
fn unpaired(before: Settings, backend: &str, chance: &dyn Chance) -> Settings {
    let same = before.backend_url.is_empty() || settings::same_address(&before.backend_url, backend);
    let mut settings =
        if same { before } else { Settings { connector_id: before.connector_id, ..Settings::default() } };
    if !is_connector_id(&settings.connector_id) {
        settings.connector_id = new_connector_id(chance);
    }
    Settings {
        backend_url: backend.to_owned(),
        token: String::new(),
        pairing_code: String::new(),
        ..settings
    }
}

/// Write the new code and settings; the lines to show. The lock of the settings folder is held.
pub fn pair(
    home: &Path,
    before: Settings,
    backend: &str,
    typed: &Typed,
    chance: &dyn Chance,
) -> io::Result<String> {
    let settings = unpaired(before, backend, chance);
    let code = chance.code();
    settings_writer::save(home, &settings)?;
    save_code(&Home(home.to_owned()).pairing_code(), &code)?;
    let minutes = (Timing::default().pairing_code_seconds / 60.0) as u64;
    let stay = if settings.printers.iter().any(|printer| !printer.unknown) {
        "The printers this printer connector holds stay. PenguinSlicer says which it still knows once the \
         code is typed.\n"
    } else {
        ""
    };
    Ok(format!(
        "PenguinSlicer:  {}
Settings:       {}

Pairing code:  {}

Type this code into PenguinSlicer, under Add a printer connector, within {minutes} minutes. The printer \
         connector offers it to PenguinSlicer, and shows a new code if this one runs out.
{stay}
Start the printer connector, if it is not running, and leave it running:
  {}",
        settings.backend_url,
        home.join(settings::FILE).display(),
        shown(&code),
        typed.form("run")
    ))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::fakes::Folder;
    use crate::pairing::load_code;
    use crate::settings::{Pairing, Printer};
    use crate::system::SystemChance;

    const HERE: &str = "https://penguinslicer.example";

    fn paired() -> Settings {
        Settings {
            backend_url: HERE.into(),
            connector_id: "d0123456789abcdef".into(),
            token: "made-up".into(),
            pairing: Some(Pairing { group: "g".into(), paired_at: "2026-12-01T00:00:00Z".into() }),
            printers: vec![Printer { printer: "p0000000000000001".into(), ..Printer::default() }],
            pairing_code: "ABCD2345".into(),
        }
    }

    #[test]
    fn the_pairing_of_before_and_the_printers_stay_and_the_token_goes() {
        let folder = Folder::new();
        let typed = Typed::of(Path::new("penguinslicer-connector"));
        let said = pair(folder.path(), paired(), &format!("{HERE}/"), &typed, &SystemChance).unwrap();
        let written = settings::read(folder.path()).unwrap();
        assert_eq!(
            (written.pairing.clone(), written.printers.clone()),
            (paired().pairing, paired().printers)
        );
        assert_eq!((&*written.token, &*written.pairing_code), ("", ""));
        assert_eq!(written.connector_id, paired().connector_id);
        let code = load_code(&Home(folder.path().to_owned()).pairing_code()).unwrap();
        assert!(said.contains(&format!("Pairing code:  {}\n", shown(&code))), "{said}");
        assert!(said.contains("within 15 minutes") && said.contains("holds stay"));
        assert!(said.ends_with(&typed.form("run")), "{said}");
    }

    #[test]
    fn another_penguinslicer_is_told_of_nothing_but_the_connector() {
        let settings = unpaired(paired(), "https://other.example", &SystemChance);
        let only = Settings {
            backend_url: "https://other.example".into(),
            connector_id: paired().connector_id,
            ..Settings::default()
        };
        assert_eq!(settings, only);
        assert!(is_connector_id(&unpaired(Settings::default(), HERE, &SystemChance).connector_id));
    }
}
