//! The names of files: what a job's file is called on the printer, and which job a name the printer
//! reports belongs to. From `printer.py`.
//!
//! A file's name on the printer carries its job's id, `part-j8f3a2c1.gcode.3mf`. The H2S reports it
//! without its ending (SEEN), so every reading here takes both forms.

/// The endings of a sliced file, the longest first.
const ENDINGS: [&str; 3] = [".gcode.3mf", ".3mf", ".gcode"];
/// The most characters of a name, and the name of a file that came with none.
const MOST: usize = 120;
const NAMELESS: &str = "sliced_part.gcode.3mf";

/// The name without its ending, and the ending: one of a sliced file's, else what follows the last
/// dot.
fn split(name: &str) -> (&str, &str) {
    let known = ENDINGS.into_iter().find_map(|ending| name.strip_suffix(ending));
    let stem = known.unwrap_or_else(|| match name.rsplit_once('.') {
        Some((stem, _)) if !stem.trim_start_matches('.').is_empty() => stem,
        _ => name,
    });
    name.split_at(stem.len())
}

/// `part.gcode.3mf` and `j8f3a2c1` as `part-j8f3a2c1.gcode.3mf`.
pub fn suffixed_name(name: &str, job: &str) -> String {
    let (stem, ending) = split(name);
    format!("{stem}-{job}{ending}")
}

/// What stands before the job's id in a name this connector wrote, the id, and the ending.
fn parts(name: &str) -> Option<(&str, &str, &str)> {
    let stem = ENDINGS.into_iter().find_map(|ending| name.strip_suffix(ending)).unwrap_or(name);
    let (head, job) = stem.rsplit_once('-')?;
    is_job_id(job).then(|| (head, job, &name[stem.len()..]))
}

/// `j` and seven or eight hexadecimal digits, as the relay makes it. No looser: `part-jaded.3mf` is
/// a user's own name.
pub fn is_job_id(text: &str) -> bool {
    text.strip_prefix('j').is_some_and(|digits| {
        matches!(digits.len(), 7 | 8) && digits.bytes().all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f'))
    })
}

/// The id of the job whose file has this name.
pub fn job_in_name(name: &str) -> Option<&str> {
    parts(name).map(|(_, job, _)| job)
}

/// The name without the job's id, for a person. Another's name stays as it is.
pub fn strip_job_suffix(name: &str) -> String {
    parts(name).map_or_else(|| name.to_owned(), |(head, _, ending)| format!("{head}{ending}"))
}

/// What the H2S reports as `subtask_name` of this file.
pub fn name_without_extension(name: &str) -> &str {
    split(name).0
}

/// Whether a report's `file` or `job_name` is this file.
pub fn reports_file(file: &str, job_name: &str, name: &str) -> bool {
    [name, name_without_extension(name)].iter().any(|own| *own == file || *own == job_name)
}

/// The name as a plain file name of Windows, Mac and Linux: no folder, no character or name that is
/// forbidden there, and not too long. The relay's word is not taken for it.
pub fn safe_file_name(name: &str) -> String {
    let own = name.rsplit(['/', '\\']).next().unwrap_or_default();
    let allowed = |letter| {
        if matches!(letter, '<' | '>' | ':' | '"' | '|' | '?' | '*' | '\0'..='\x1f') { '_' } else { letter }
    };
    let own: String = own.chars().map(allowed).collect();
    let mut own = own.trim().trim_end_matches(['.', ' ']).to_owned();
    if own.is_empty() || own.starts_with('.') {
        own = NAMELESS.to_owned();
    }
    if is_a_windows_device(own.split('.').next().unwrap_or_default()) {
        own.insert(0, '_');
    }
    if own.chars().count() > MOST {
        let ending = ENDINGS.into_iter().find(|ending| own.ends_with(ending)).unwrap_or_default();
        own = own.chars().take(MOST - ending.len()).chain(ending.chars()).collect();
    }
    own
}

/// The name as the G-code of a Prusa's print has it, before the job's id: `part.gcode.3mf` as `part.gcode`.
/// READ: PrusaLink refuses a name with one of these letters, and its computer one of more than 255 bytes.
pub fn prusa_name(name: &str) -> String {
    const FORBIDDEN: [char; 8] = ['\\', '?', '"', '%', '\u{af}', '\u{b0}', '#', '\u{2c7}'];
    const MOST_BYTES: usize = 220;
    let mut stem = split(name).0.replace(FORBIDDEN, "_");
    while stem.len() > MOST_BYTES {
        stem.pop();
    }
    format!("{stem}.gcode")
}

fn is_a_windows_device(stem: &str) -> bool {
    let stem = stem.to_ascii_uppercase();
    matches!(stem.as_str(), "CON" | "PRN" | "AUX" | "NUL")
        || stem
            .strip_prefix("COM")
            .or_else(|| stem.strip_prefix("LPT"))
            .is_some_and(|number| matches!(number.as_bytes(), [b'1'..=b'9']))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_jobs_id_goes_before_the_ending_and_comes_off_again() {
        for (name, on_the_printer) in [
            ("part.gcode.3mf", "part-j8f3a2c1.gcode.3mf"),
            ("part.3mf", "part-j8f3a2c1.3mf"),
            ("part.gcode", "part-j8f3a2c1.gcode"),
            ("a-b", "a-b-j8f3a2c1"),
        ] {
            assert_eq!(suffixed_name(name, "j8f3a2c1"), on_the_printer);
            assert_eq!(job_in_name(on_the_printer), Some("j8f3a2c1"));
            assert_eq!(strip_job_suffix(on_the_printer), name);
        }
        assert_eq!(suffixed_name("part.v2.bin", "j1"), "part.v2-j1.bin");
        assert_eq!(suffixed_name(".hidden", "j1"), ".hidden-j1");
        assert_eq!(job_in_name("part-j0123abc"), Some("j0123abc"), "seven digits");
    }

    #[test]
    fn a_name_of_another_is_left_alone() {
        for name in [
            "someone-else.gcode.3mf",
            "part-jaded.gcode.3mf",
            "part-jbeadedface.gcode.3mf",
            "part-J8F3A2C1.3mf",
            "j8f3a2c1",
            "no-extension",
            "",
        ] {
            assert_eq!((job_in_name(name), strip_job_suffix(name).as_str()), (None, name));
        }
    }

    #[test]
    fn a_report_names_the_file_with_or_without_its_ending() {
        let ours = "part-j8f3a2c1.gcode.3mf";
        assert!(reports_file("", "part-j8f3a2c1", ours));
        assert!(reports_file(ours, "", ours));
        assert!(!reports_file("part-j00000001", "part-j00000001", ours));
        assert!(!reports_file("", "", ours));
        assert!(!reports_file("/data/Metadata/plate_1.gcode", "", ours));
    }

    #[test]
    fn a_name_is_made_safe_on_every_system() {
        let long = format!("{}.gcode.3mf", "é".repeat(200));
        for (given, safe) in [
            ("part.3mf", "part.3mf"),
            ("../../etc/passwd", "passwd"),
            (r"C:\temp\a.3mf", "a.3mf"),
            ("a<b>:\"|?*\n.3mf", "a_b_______.3mf"),
            (" a. . ", "a"),
            ("", NAMELESS),
            ("folder/", NAMELESS),
            (".3mf", NAMELESS),
            ("con.3mf", "_con.3mf"),
            ("LPT9", "_LPT9"),
            ("COM10.3mf", "COM10.3mf"),
            (&long, &format!("{}.gcode.3mf", "é".repeat(110))),
            (&"x".repeat(130), &"x".repeat(120)),
        ] {
            assert_eq!(safe_file_name(given), safe, "{given:?}");
        }
    }
}
