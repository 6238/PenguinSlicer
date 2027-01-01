//! What each side of printer delivery says it can do (contracts/connector-relay.md, "Every
//! request"): the connector on every request, PenguinSlicer on every answer. The connector uses a
//! new thing only when PenguinSlicer's last answer listed it (`RelayClient::relay_can`).

use std::collections::BTreeSet;

pub const HEADER: &str = "X-PenguinSlicer-Abilities";

/// The connector's own, in the order of the alphabet. They are the Python connector's, and `prusa_link` and
/// `prusa_models`, which only this one has. scripts/pack.py reads them here for `version.json`.
pub const OURS: [&str; 15] = [
    "build_plate",
    "camera_picture",
    "connection_change",
    "connection_value_access_code",
    "connection_value_address",
    "fault_codes",
    "filament_sources",
    "print_stop",
    "printer_messages",
    "printer_values",
    "prusa_link",
    "prusa_models",
    "remove_files",
    "several_printers",
    "warning_answers",
];

/// The characters of a header that are read. A longer one is not PenguinSlicer's.
const MAX_HEADER_CHARS: usize = 512;

pub type Abilities = BTreeSet<&'static str>;

/// The abilities a header lists, of those the connector knows. No header lists none.
pub fn parse(header: Option<&str>) -> Abilities {
    let read: String = header.unwrap_or_default().chars().take(MAX_HEADER_CHARS).collect();
    let names: BTreeSet<_> = read.split(',').map(str::trim).collect();
    OURS.into_iter().filter(|name| names.contains(name)).collect()
}

/// The connector's own header.
pub fn ours() -> String {
    OURS.join(",")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_header_is_read_name_by_name() {
        assert_eq!(parse(Some(" printer_messages ,teleport")), Abilities::from(["printer_messages"]));
        assert_eq!(parse(Some(&ours())), Abilities::from(OURS));
        let past_the_limit = format!("{},printer_messages", "x".repeat(MAX_HEADER_CHARS));
        for none in [None, Some(""), Some("PRINTER_MESSAGES"), Some(past_the_limit.as_str())] {
            assert_eq!(parse(none), Abilities::new(), "{none:?}");
        }
    }

    /// The names are those of the Python connector, read from its own file, all but those for a Prusa.
    #[test]
    fn the_connectors_own_list_is_the_python_connectors_all_but_the_prusas() {
        const PYTHON: &str =
            concat!(env!("CARGO_MANIFEST_DIR"), "/../connector/penguin_delivery_connector/abilities.py");
        let text = std::fs::read_to_string(PYTHON).unwrap();
        let list = text.split("OURS: tuple[str, ...] = (").nth(1).unwrap().split(')').next().unwrap();
        let names: Vec<_> = list.split('\'').skip(1).step_by(2).collect();
        assert_eq!(names, OURS.into_iter().filter(|name| !name.starts_with("prusa_")).collect::<Vec<_>>());
        assert!(OURS.is_sorted());
        assert!(text.contains(&format!("HEADER = '{HEADER}'")));
    }
}
