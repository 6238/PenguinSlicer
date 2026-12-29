//! The names of files: what a job's file is called on the printer, and which job a name the printer
//! reports belongs to. From `printer.py`.
//!
//! A file's name on the printer carries its job's id, `part-j8f3a2c1.gcode.3mf`. The H2S reports it
//! without its ending (SEEN), so every reading here takes both forms.

use crate::connections::prusalink_http::escaped;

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
/// READ: the PrusaLink in a printer's firmware takes 98 bytes, and 168 of the whole path, where a letter that
/// is not plain counts three for each of its bytes. The Raspberry Pi's takes far more; one length serves both.
pub fn prusa_name(name: &str) -> String {
    /// `-j8f3a2c1.gcode`
    const JOB_AND_ENDING: usize = 16;
    const MOST_BYTES: usize = 98 - JOB_AND_ENDING;
    const MOST_ESCAPED: usize = 168 - 1 - "/api/v1/files/local/".len() - JOB_AND_ENDING;
    let mut stem = split(name).0.replace(NOT_IN_A_PRUSAS, "_");
    while stem.len() > MOST_BYTES || escaped(&stem).len() > MOST_ESCAPED {
        stem.pop();
    }
    format!("{stem}.gcode")
}

/// Whether that is a name as this printer connector gives a Prusa's file, now or before.
pub fn is_prusa_name(name: &str) -> bool {
    name.ends_with(".gcode") && !name.contains(NOT_IN_A_PRUSAS)
}

/// READ: the Raspberry Pi's PrusaLink refuses a name with one of these letters.
const NOT_IN_A_PRUSAS: [char; 8] = ['\\', '?', '"', '%', '\u{af}', '\u{b0}', '#', '\u{2c7}'];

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
    fn a_prusas_name_fits_the_printers_own_prusalink() {
        assert_eq!(prusa_name("a#b.gcode.3mf"), "a_b.gcode");
        for (long, stem) in [("x".repeat(110), 82), ("é".repeat(110), 21), (" ".repeat(110), 43)] {
            let name = prusa_name(&format!("{long}.gcode.3mf"));
            assert_eq!(name.chars().count(), stem + ".gcode".len(), "{name}");
            let sent = suffixed_name(&name, "j8f3a2c1");
            assert!(sent.len() <= 98 && escaped(&sent).len() + "/api/v1/files/local/".len() < 168, "{sent}");
            assert!(job_in_name(&sent).is_some() && is_prusa_name(&name));
        }
        // One of before, longer, is still known.
        assert!(is_prusa_name(&format!("{}.gcode", "x".repeat(200))) && !is_prusa_name("a?.gcode"));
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
