//! Pairing, the connector's side, from `pairing.py`: its id, the pairing code's own file, and the
//! pairing a token names. `Chance` makes the codes; the lock of a run is `run_lock.rs`.
//!
//! The code is used once. It is in its own file until its token is collected, and never in the
//! settings file, so a code that `pair` writes while `run` runs is taken up at once.

use std::fs::File;
use std::io::{self, Read};
use std::path::Path;

use base64::Engine;
use base64::alphabet::URL_SAFE;
use base64::engine::{DecodePaddingMode, GeneralPurpose, GeneralPurposeConfig};
use serde_json::{Value, json};

use crate::ports::{Chance, Tell};
use crate::settings::{Pairing, Settings, is_id};
use crate::system::{CODE_LENGTH, CODE_LETTERS};
use crate::{paths, python_json, settings_writer};

/// The most characters PenguinSlicer keeps of a printer's name or model.
const MAX_PRINTER_TEXT: usize = 64;
/// A code's file is a few dozen bytes. A far larger one is another's.
const MAX_BYTES: u64 = 4096;
/// The most a token's payload may grow to. A real one is under a kilobyte.
const MAX_PAYLOAD: usize = 64 * 1024;

/// The connector's id, made once and kept for good.
pub fn new_connector_id(chance: &dyn Chance) -> String {
    format!("d{}", chance.hex16())
}

pub fn is_connector_id(text: &str) -> bool {
    is_id('d', text)
}

/// The eight letters of a code, without the dash a person sees.
pub fn is_code(text: &str) -> bool {
    text.len() == CODE_LENGTH && text.bytes().all(|letter| CODE_LETTERS.contains(&letter))
}

/// A code as a person reads it, `ABCD-EFGH`.
pub fn shown(code: &str) -> String {
    match code.split_at_checked(4) {
        Some((first, second)) => format!("{first}-{second}"),
        None => code.to_owned(),
    }
}

/// A printer's name or model as PenguinSlicer keeps it, or None when there is none.
pub fn printer_text(text: &str) -> Option<String> {
    let text = text.trim();
    (!text.is_empty()).then(|| text.chars().take(MAX_PRINTER_TEXT).collect())
}

/// The code in the file, or None when there is no file or no code in it.
pub fn load_code(path: &Path) -> Option<String> {
    let mut bytes = Vec::new();
    File::open(path).ok()?.take(MAX_BYTES + 1).read_to_end(&mut bytes).ok()?;
    if bytes.len() as u64 > MAX_BYTES {
        return None;
    }
    python_json::read(&bytes)?.get("code")?.as_str().filter(|code| is_code(code)).map(str::to_owned)
}

pub fn save_code(path: &Path, code: &str) -> io::Result<()> {
    paths::write_whole(path, python_json::text(&json!({"format": 1, "code": code})).as_bytes())
}

/// Give settings with no connector id one, kept for good, and take the lasting pairing code of before out
/// of the file. Only a connector with no token moves that code to the pairing code's file, so that a
/// restart before the pairing finds it. A paired one drops it, so that it is never offered again.
pub fn settle_connector_id(home: &Path, settings: &mut Settings, chance: &dyn Chance, tell: &dyn Tell) {
    if is_connector_id(&settings.connector_id) && settings.pairing_code.is_empty() {
        return;
    }
    if !is_connector_id(&settings.connector_id) {
        settings.connector_id = new_connector_id(chance);
    }
    let code_file = paths::Home(home.to_owned()).pairing_code();
    let moves =
        !settings.pairing_code.is_empty() && settings.token.is_empty() && load_code(&code_file).is_none();
    let moved = if moves { save_code(&code_file, &settings.pairing_code) } else { Ok(()) };
    if let Err(error) = moved.and_then(|()| settings_writer::save(home, settings)) {
        tell.say(&format!(
            "could not write {} ({error}); the connector id {} is kept for this run only",
            paths::Home(home.to_owned()).settings().display(),
            settings.connector_id
        ));
    }
}

/// The pairing a token names, or None. The token is JSON in URL-safe base64, compressed when a dot
/// stands before it, then a dot and the signature, which only PenguinSlicer can check.
pub fn token_pairing(token: &str) -> Option<Pairing> {
    let (compressed, rest) = match token.strip_prefix('.') {
        Some(rest) => (true, rest),
        None => (false, token),
    };
    let (payload, _) = rest.split_once('.')?;
    let form = GeneralPurposeConfig::new()
        .with_decode_padding_mode(DecodePaddingMode::Indifferent)
        .with_decode_allow_trailing_bits(true);
    let mut data = GeneralPurpose::new(&URL_SAFE, form).decode(payload).ok()?;
    if compressed {
        data = miniz_oxide::inflate::decompress_to_vec_zlib_with_limit(&data, MAX_PAYLOAD).ok()?;
    }
    let claims: Value = python_json::read(&data)?;
    let claim = |name: &str| claims.get(name)?.as_str().filter(|text| !text.is_empty()).map(str::to_owned);
    Some(Pairing { group: claim("group")?, paired_at: claim("paired")? })
}

#[cfg(test)]
mod tests {
    use std::fs;

    use base64::prelude::BASE64_URL_SAFE_NO_PAD;

    use super::*;
    use crate::fakes::{FakeChance, Folder};

    #[test]
    fn the_forms_of_an_id_and_a_code() {
        assert!(is_connector_id(&new_connector_id(&*FakeChance::new(&[]))));
        for wrong in
            ["", "d", "d0123456789abcde", "d0123456789ABCDEF", "p0123456789abcdef", "d0123456789abcdef0"]
        {
            assert!(!is_connector_id(wrong), "{wrong}");
        }
        assert!(is_code("7F3K9XQ2") && is_code("ABCDEFGH"));
        for wrong in ["", "7F3K-9XQ2", "7F3K9XQ", "7F3K9XQI", "7f3k9xq2", "7F3K9XQé"] {
            assert!(!is_code(wrong), "{wrong}");
        }
        assert_eq!((shown("7F3K9XQ2"), shown("7F")), ("7F3K-9XQ2".into(), "7F".into()));
    }

    #[test]
    fn a_printers_text_is_trimmed_and_cut() {
        assert_eq!(printer_text(" The H2S \n"), Some("The H2S".into()));
        assert_eq!(printer_text(&"é".repeat(70)), Some("é".repeat(64)));
        assert_eq!(printer_text("  "), None);
    }

    #[test]
    fn a_saved_code_is_read_back_and_anything_else_is_none() {
        let folder = Folder::new();
        let path = folder.path().join("home/pairing-code.json");
        assert_eq!(load_code(&path), None);
        save_code(&path, "7F3K9XQ2").unwrap();
        assert_eq!(fs::read_to_string(&path).unwrap(), r#"{"format": 1, "code": "7F3K9XQ2"}"#);
        assert_eq!(load_code(&path), Some("7F3K9XQ2".into()));
        let long = format!(r#"{{"code": "7F3K9XQ2", "more": "{}"}}"#, "x".repeat(4096));
        for wrong in ["", "7F3K9XQ2", "[]", r#"{"code": 7}"#, r#"{"code": "7F3K-9XQ2"}"#, "{}", &long] {
            fs::write(&path, wrong).unwrap();
            assert_eq!(load_code(&path), None, "{wrong}");
        }
    }

    #[test]
    fn a_token_names_its_pairing() {
        let claims = br#"{"group": "a-group", "paired": "2026-12-19T01:02:03Z", "v": 1}"#;
        let expected = Pairing { group: "a-group".into(), paired_at: "2026-12-19T01:02:03Z".into() };
        let plain = BASE64_URL_SAFE_NO_PAD.encode(claims);
        assert_eq!(token_pairing(&format!("{plain}.made-up")), Some(expected.clone()));
        let packed = |bytes: &[u8]| {
            let small = miniz_oxide::deflate::compress_to_vec_zlib(bytes, 6);
            format!(".{}.made-up", BASE64_URL_SAFE_NO_PAD.encode(small))
        };
        assert_eq!(token_pairing(&packed(claims)), Some(expected));
        let no_group = BASE64_URL_SAFE_NO_PAD.encode(br#"{"group": "", "paired": "x"}"#);
        let endless = packed(&vec![b' '; MAX_PAYLOAD + 1]);
        for none in
            ["", "abc", ".", "..", "!!.x", &plain, &format!(".{plain}.x"), &format!("{no_group}.x"), &endless]
        {
            assert_eq!(token_pairing(none), None, "{none:.40}");
        }
    }
}
