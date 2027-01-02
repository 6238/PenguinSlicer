//! A connector version as its signed statement names it.
//!
//! The statement is the `version.json` that GitHub wrote for the connector version, byte for byte: its code
//! id, its build time, and each file's size and SHA-256. The owner signs it with minisign, and nothing of it
//! is read before a key of `public-keys.txt` has verified it. The check itself is the library's.

use minisign_verify::{PublicKey, Signature};
use serde_json::Value;

use crate::version;

/// This system's file, by its one name: in the statement and in its download address.
pub const FILE: &str = if cfg!(windows) {
    "windows.exe"
} else if cfg!(target_os = "macos") {
    "mac"
} else {
    "linux"
};
/// A program is never larger than this.
const MAX_PROGRAM: u64 = 200 * 1024 * 1024;
/// The keys this program was built with.
const KEYS: &str = include_str!("../public-keys.txt");

/// A connector version, and this system's file of it.
#[derive(Clone, Debug, PartialEq)]
pub struct Signed {
    pub code: String,
    pub built: String,
    pub size: u64,
    pub sha256: String,
}

/// The public keys in a text of one to a line; `#` begins a remark.
fn keys_in(text: &str) -> Vec<PublicKey> {
    let lines = text.lines().map(str::trim).filter(|line| !line.is_empty() && !line.starts_with('#'));
    lines.filter_map(|line| PublicKey::from_base64(line).ok()).collect()
}

/// The keys one of which must have signed. A program of the feature `test-build` takes those of
/// PENGUIN_CONNECTOR_PUBLIC_KEYS instead: scripts/build.sh holds every built file to not knowing it.
pub fn keys() -> Vec<PublicKey> {
    #[cfg(feature = "test-build")]
    if let Ok(given) = std::env::var("PENGUIN_CONNECTOR_PUBLIC_KEYS") {
        return keys_in(&given);
    }
    keys_in(KEYS)
}

/// The connector version of a statement signed with one of `keys`; else why not, in words for the screen.
pub fn read(statement: &str, signature: &str, keys: &[PublicKey]) -> Result<Signed, String> {
    let signature = Signature::decode(signature).ok();
    let verifies = |key: &PublicKey| {
        signature.as_ref().is_some_and(|signature| key.verify(statement.as_bytes(), signature, false).is_ok())
    };
    if !keys.iter().any(verifies) {
        return Err("the signature in PenguinSlicer's answer is not valid".to_owned());
    }
    named(statement).ok_or_else(|| "the signed statement was not of the form expected".to_owned())
}

fn named(statement: &str) -> Option<Signed> {
    let statement: Value = serde_json::from_str(statement).ok()?;
    let code = statement.get("code")?.as_str().filter(|code| version::is_code_id(code))?;
    let built = statement.get("built")?.as_str().filter(|built| version::is_build_time(built))?;
    let file = statement.get("files")?.get(FILE)?;
    let size = file.get("size")?.as_u64().filter(|size| (1..=MAX_PROGRAM).contains(size))?;
    let sha256 = file
        .get("sha256")?
        .as_str()
        .filter(|text| text.len() == 64 && text.bytes().all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f')))?;
    Some(Signed { code: code.to_owned(), built: built.to_owned(), size, sha256: sha256.to_owned() })
}

#[cfg(all(test, feature = "test-build"))]
pub mod tests {
    use std::io::Cursor;

    use minisign::{KeyAlgorithm, KeyPair};
    use serde_json::json;

    use super::*;

    pub fn key_pair() -> KeyPair {
        KeyPair::generate_unencrypted_keypair(KeyAlgorithm::Ed25519).unwrap()
    }

    pub fn public(pair: &KeyPair) -> PublicKey {
        PublicKey::from_base64(&pair.pk.to_base64()).unwrap()
    }

    pub fn sign(pair: &KeyPair, statement: &str) -> String {
        let statement = Cursor::new(statement.as_bytes().to_vec());
        minisign::sign(Some(&pair.pk), &pair.sk, statement, None, None).unwrap().into_string()
    }

    pub fn statement() -> Value {
        json!({"format": 1, "code": "0123456789ab", "built": "2026-12-23T16:00:00Z", "later": 1,
               "files": {FILE: {"size": 5, "sha256": "a".repeat(64)}}})
    }

    #[test]
    fn a_statement_is_taken_with_a_good_signature_by_any_of_the_keys() {
        let (first, second) = (key_pair(), key_pair());
        let keys = [public(&first), public(&second)];
        let statement = statement().to_string();
        let named = Signed {
            code: "0123456789ab".to_owned(),
            built: "2026-12-23T16:00:00Z".to_owned(),
            size: 5,
            sha256: "a".repeat(64),
        };
        for pair in [&first, &second] {
            assert_eq!(read(&statement, &sign(pair, &statement), &keys), Ok(named.clone()));
        }
    }

    #[test]
    fn a_statement_changed_or_signed_by_another_is_not() {
        let (own, other) = (key_pair(), key_pair());
        let keys = [public(&own)];
        let said = statement().to_string();
        let good = sign(&own, &said);
        let changed = said.replace("2026-12-23", "2026-12-24");
        for (statement, signature) in [
            (&said, sign(&other, &said)),
            (&changed, good.clone()),
            (&said, String::new()),
            (&said, good.replace("trusted comment: ", "trusted comment: later ")),
            (&said, good.lines().take(2).collect::<Vec<_>>().join("\n")),
        ] {
            let why = read(statement, &signature, &keys).unwrap_err();
            assert!(why.contains("is not valid"), "{why}");
        }
        assert!(read(&said, &good, &[]).is_err());
    }

    #[test]
    fn a_signed_statement_is_read_only_in_its_own_form() {
        let own = key_pair();
        let changes = [
            ("/code", json!("0123456789AB")),
            ("/code", json!(7)),
            ("/built", json!("yesterday")),
            ("/files", json!({})),
            (&format!("/files/{FILE}/size"), json!(0)),
            (&format!("/files/{FILE}/size"), json!(MAX_PROGRAM + 1)),
            (&format!("/files/{FILE}/size"), json!("5")),
            (&format!("/files/{FILE}/sha256"), json!("a".repeat(63))),
        ];
        for (at, value) in changes {
            let mut wrong = statement();
            *wrong.pointer_mut(at).unwrap() = value;
            let wrong = wrong.to_string();
            let why = read(&wrong, &sign(&own, &wrong), &[public(&own)]).unwrap_err();
            assert!(why.contains("form expected"), "{wrong}");
        }
    }

    #[test]
    fn the_keys_are_one_to_a_line_and_remarks_are_none() {
        let (first, second) = (key_pair().pk.to_base64(), key_pair().pk.to_base64());
        assert_eq!(keys_in(&format!("# a remark\n\n{first}\n  {second}\r\n")).len(), 2);
        assert!(keys_in("# a remark\n").is_empty());
    }
}
