//! The secrets this connector has seen, and every line, report and message cleaned of them. The Python
//! connector cleans its reports of each secret as it is written. Here a secret is also found
//! escaped (in JSON, in Rust's own form, in an address), with a dash, a quote or a line's end between
//! two of its characters, and as a piece of at least half that is a word or stands at an end of the text:
//! a line that a library cut or broke holds such a piece.
//!
//! A secret is kept from when it is first seen: `RelayClient` adds each that passes through it, and
//! `Teller` those of the settings. None is ever taken out, but for the oldest download addresses.

use std::sync::{Mutex, MutexGuard, PoisonError};

use serde_json::Value;

use crate::settings::Settings;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Secret {
    AccessCode,
    Token,
    /// The last part of a sliced file's address, which is all it takes to fetch the file.
    Download,
    /// The one secret that the screen shows.
    PairingCode,
}

/// What stands where an access code stood in a line and in a printer's message.
pub const ACCESS_CODE_MARK: &str = "[access code]";
/// What stands where any secret stood in a report, and any other in a line.
pub const SECRET_MARK: &str = "<secret>";
/// The part of a path before a download's token.
const DOWNLOAD: &str = "/download/";
/// A shorter text would be found by chance.
const LEAST: usize = 4;
/// From this length on, a secret is also found in pieces.
const LEAST_IN_PIECES: usize = 8;
/// The most characters between two of a secret's.
const MOST_BETWEEN: usize = 8;
/// A piece as long as this is taken for one, however long the secret.
const PIECE: usize = 12;
const DOWNLOADS_KEPT: usize = 32;

/// A text to find: a secret, or a folder.
#[derive(Clone, PartialEq)]
pub struct Pattern {
    text: Vec<char>,
    path: bool,
}

impl Pattern {
    fn new(text: &str, path: bool) -> Option<Self> {
        let mut text: Vec<char> = text.chars().collect();
        // A run of backslashes is one, however often it was escaped.
        text.dedup_by(|one, other| *one == '\\' && *other == '\\');
        (text.len() >= LEAST).then_some(Self { text, path })
    }

    /// A folder, found with either slash.
    pub fn folder(path: &str) -> Option<Self> {
        Self::new(path.trim_end_matches(['/', '\\']), true)
    }

    /// In characters.
    pub fn chars(&self) -> usize {
        self.text.len()
    }

    /// The least characters of a piece, or None when it is not looked for in pieces.
    fn piece(&self) -> Option<usize> {
        let long = !self.path && self.text.len() >= LEAST_IN_PIECES;
        long.then(|| self.text.len().div_ceil(2).min(PIECE))
    }
}

fn same(one: char, other: char) -> bool {
    one == other || one.to_lowercase().eq(other.to_lowercase())
}

/// The character at `at`, and where the next begins.
fn letter(text: &[u8], at: usize) -> Option<(char, usize)> {
    let length = match *text.get(at)? {
        0..=0x7f => 1,
        0xc2..=0xdf => 2,
        0xe0..=0xef => 3,
        0xf0..=0xf4 => 4,
        _ => return None,
    };
    let letter = std::str::from_utf8(text.get(at..at + length)?).ok()?.chars().next()?;
    Some((letter, at + length))
}

fn hex(text: &[u8], from: usize, to: usize) -> Option<u32> {
    let digits = std::str::from_utf8(text.get(from..to)?).ok()?;
    digits.bytes().all(|digit| digit.is_ascii_hexdigit()).then(|| u32::from_str_radix(digits, 16).ok())?
}

fn after_backslashes(text: &[u8], at: usize) -> usize {
    at + text[at..].iter().take_while(|byte| **byte == b'\\').count()
}

/// The escaped character whose `u` or `x` is at `at`: `u0041`, `ud83d\udc27`, `u{e9}`, `x41`.
fn numbered(text: &[u8], at: usize) -> Option<(char, usize)> {
    if text[at] == b'x' {
        return Some((char::from_u32(hex(text, at + 1, at + 3)?)?, at + 3));
    }
    if text.get(at + 1) == Some(&b'{') {
        let end = at + 2 + text[at + 2..].iter().take(7).position(|byte| *byte == b'}')?;
        return Some((char::from_u32(hex(text, at + 2, end)?)?, end + 1));
    }
    let (first, end) = (hex(text, at + 1, at + 5)?, at + 5);
    if !(0xd800..0xdc00).contains(&first) {
        return Some((char::from_u32(first)?, end));
    }
    let second = after_backslashes(text, end);
    let low = (text.get(second) == Some(&b'u')).then(|| hex(text, second + 1, second + 5))??;
    let units = [u16::try_from(first).ok()?, u16::try_from(low).ok()?];
    Some((char::decode_utf16(units).next()?.ok()?, second + 5))
}

/// Where the text goes on when `wanted` stands at `at`, in any of its forms.
fn past(text: &[u8], at: usize, wanted: char, path: bool) -> Option<usize> {
    let first = *text.get(at)?;
    if first == b'\\' {
        let end = after_backslashes(text, at);
        match text.get(end) {
            Some(b'u' | b'x') => {
                let escaped = numbered(text, end).filter(|(escaped, _)| same(*escaped, wanted));
                if let Some((_, end)) = escaped {
                    return Some(end);
                }
            }
            Some(quoted @ (b'"' | b'\'' | b'/')) if wanted == char::from(*quoted) => return Some(end + 1),
            _ => {}
        }
        return (wanted == '\\' || (path && wanted == '/')).then_some(end);
    }
    if path && first == b'/' && wanted == '\\' {
        return Some(at + 1);
    }
    if first == b'%' {
        let form = |letter: char| {
            letter.encode_utf8(&mut [0; 4]).bytes().try_fold(at, |at, byte| {
                let found = text.get(at) == Some(&b'%') && hex(text, at + 1, at + 3) == Some(byte.into());
                found.then_some(at + 3)
            })
        };
        let lower = wanted.to_lowercase().next().unwrap_or(wanted);
        let upper = wanted.to_uppercase().next().unwrap_or(wanted);
        if let Some(end) = form(lower).or_else(|| form(upper)) {
            return Some(end);
        }
    }
    letter(text, at).filter(|(found, _)| same(*found, wanted)).map(|(_, end)| end)
}

/// Past what may stand between two pieces of a secret, `most` of it.
fn between(text: &[u8], mut at: usize, most: usize) -> usize {
    for _ in 0..most {
        match text.get(at) {
            Some(b' ' | b'\n' | b'\r' | b'\t' | b'"' | b'\'' | b',' | b'-' | b'+' | b'|') => at += 1,
            Some(b'\\') => {
                let end = after_backslashes(text, at);
                match text.get(end) {
                    Some(b'n' | b'r' | b't' | b'"' | b'\'') => at = end + 1,
                    _ => return at,
                }
            }
            _ => return at,
        }
    }
    at
}

/// How many of the pattern's characters, from the `from`th on, stand at `at`, and where they end.
fn matched(text: &[u8], mut at: usize, pattern: &Pattern, from: usize) -> (usize, usize) {
    let mut count = 0;
    for wanted in &pattern.text[from..] {
        let direct = past(text, at, *wanted, pattern.path);
        let next = direct.or_else(|| {
            let apart = count > 0 && pattern.piece().is_some();
            let skipped = if apart { between(text, at, MOST_BETWEEN) } else { at };
            (skipped > at).then(|| past(text, skipped, *wanted, false))?
        });
        let Some(next) = next else { break };
        (count, at) = (count + 1, next);
    }
    (count, at)
}

/// Where the token of a download's address that begins at `at` begins and ends.
fn download(text: &[u8], at: usize) -> Option<(usize, usize)> {
    static PATTERN: std::sync::LazyLock<Pattern> =
        std::sync::LazyLock::new(|| Pattern::folder("/download").expect("long enough"));
    if !matches!(text[at], b'/' | b'\\' | b'%') {
        return None;
    }
    let (count, end) = matched(text, at, &PATTERN, 0);
    if count < PATTERN.text.len() {
        return None;
    }
    let from = past(text, end, '/', true)?;
    let stops = |byte: &u8| byte.is_ascii_whitespace() || matches!(byte, b'"' | b'\'' | b'\\');
    let to = text[from..].iter().position(stops).map_or(text.len(), |length| from + length);
    // `<token>` stands there already.
    (to > from && text[from] != b'<').then_some((from, to))
}

/// Whether no word goes on from before `at`. The letter of a `\n` is of none.
fn begins_a_word(text: &[u8], at: usize) -> bool {
    let of_a_word = |byte: &u8| byte.is_ascii_alphanumeric() || !byte.is_ascii();
    !text[..at].last().is_some_and(of_a_word) || text[..at - 1].last() == Some(&b'\\')
}

fn ends_a_word(text: &[u8], at: usize) -> bool {
    text.get(at).is_none_or(|byte| byte.is_ascii() && !byte.is_ascii_alphanumeric())
}

/// Where a piece from a secret's end ends that begins at `at`.
fn last_piece(text: &[u8], at: usize, pattern: &Pattern) -> Option<usize> {
    let length = pattern.text.len();
    (1..=length - pattern.piece()?).find_map(|from| {
        let (count, end) = matched(text, at, pattern, from);
        (count == length - from).then_some(end)
    })
}

/// The text with each pattern replaced by its mark, the first pattern before the later ones. `pieces`:
/// also a piece of a secret, at an end of the text or as a word.
fn replaced(
    text: &[u8],
    patterns: &[(Pattern, &'static str)],
    pieces: bool,
    downloads: bool,
) -> Option<Vec<u8>> {
    let mut out = Vec::with_capacity(text.len());
    let (mut at, mut found) = (0, false);
    if pieces {
        let begins = between(text, 0, text.len());
        let piece =
            |(pattern, mark): &(Pattern, &'static str)| Some((last_piece(text, begins, pattern)?, *mark));
        if let Some((end, mark)) = patterns.iter().find_map(piece) {
            out.extend_from_slice(&text[..begins]);
            out.extend_from_slice(mark.as_bytes());
            (at, found) = (end, true);
        }
    }
    'text: while at < text.len() {
        let mut piece = None;
        let begins = pieces && begins_a_word(text, at);
        for (pattern, mark) in patterns {
            let (count, end) = matched(text, at, pattern, 0);
            if count == pattern.text.len() {
                out.extend_from_slice(mark.as_bytes());
                (at, found) = (end, true);
                continue 'text;
            }
            if !pieces || piece.is_some() {
                continue;
            }
            let last = || between(text, end, text.len()) == text.len();
            if pattern.piece().is_some_and(|least| count >= least)
                && (last() || (begins && ends_a_word(text, end)))
            {
                piece = Some((end, mark));
            } else if begins {
                let end = last_piece(text, at, pattern).filter(|end| ends_a_word(text, *end));
                piece = end.map(|end| (end, mark));
            }
        }
        if let Some((end, mark)) = piece {
            out.extend_from_slice(mark.as_bytes());
            (at, found) = (end, true);
            continue;
        }
        if downloads && let Some((from, to)) = download(text, at) {
            out.extend_from_slice(&text[at..from]);
            out.extend_from_slice(SECRET_MARK.as_bytes());
            (at, found) = (to, true);
            continue;
        }
        out.push(text[at]);
        at += 1;
    }
    found.then_some(out)
}

fn in_text(
    text: &str,
    patterns: &[(Pattern, &'static str)],
    pieces: bool,
    downloads: bool,
) -> Option<String> {
    // Whole characters are replaced by whole characters.
    replaced(text.as_bytes(), patterns, pieces, downloads)
        .map(|bytes| String::from_utf8_lossy(&bytes).into_owned())
}

#[derive(Default)]
pub struct Secrets(Mutex<Vec<(Secret, Pattern)>>);

impl Secrets {
    fn held(&self) -> MutexGuard<'_, Vec<(Secret, Pattern)>> {
        self.0.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// No line, report or message may hold this from now on, but for the screen's a pairing code.
    pub fn add(&self, secret: Secret, text: &str) {
        let Some(pattern) = Pattern::new(text, false) else { return };
        let mut held = self.held();
        if held.iter().any(|(own, other)| *own == secret && *other == pattern) {
            return;
        }
        let downloads =
            |held: &[(Secret, Pattern)]| held.iter().filter(|(own, _)| *own == Secret::Download).count();
        if secret == Secret::Download
            && downloads(&held) == DOWNLOADS_KEPT
            && let Some(oldest) = held.iter().position(|(own, _)| *own == Secret::Download)
        {
            held.remove(oldest);
        }
        held.push((secret, pattern));
        // The longest first, so that one inside another does not break it.
        held.sort_by_key(|(_, pattern)| std::cmp::Reverse(pattern.text.len()));
    }

    pub fn add_settings(&self, settings: &Settings) {
        for printer in &settings.printers {
            self.add(Secret::AccessCode, &printer.access_code);
        }
        self.add(Secret::Token, &settings.token);
        self.add(Secret::PairingCode, &settings.pairing_code);
    }

    /// The secrets of an answer of PenguinSlicer's, wherever in it they are.
    pub fn add_answer(&self, answer: &Value) {
        match answer {
            Value::Object(fields) => {
                for (name, value) in fields {
                    match (name.as_str(), value) {
                        ("access_code" | "password", Value::String(text)) => {
                            self.add(Secret::AccessCode, text)
                        }
                        ("token", Value::String(text)) => self.add(Secret::Token, text),
                        (_, value) => self.add_answer(value),
                    }
                }
            }
            Value::Array(items) => items.iter().for_each(|item| self.add_answer(item)),
            Value::String(text) => self.add_download(text),
            _ => {}
        }
    }

    /// The token of a sliced file's address, when this is one.
    pub fn add_download(&self, path: &str) {
        if let Some((_, token)) = path.split_once(DOWNLOAD) {
            self.add(Secret::Download, token);
        }
    }

    fn patterns(
        &self,
        wanted: impl Fn(Secret) -> bool,
        mark: impl Fn(Secret) -> &'static str,
    ) -> Vec<(Pattern, &'static str)> {
        let held = self.held();
        let wanted = held.iter().filter(|(secret, _)| wanted(*secret));
        wanted.map(|(secret, pattern)| (pattern.clone(), mark(*secret))).collect()
    }

    /// A line for the log file.
    pub fn line(&self, text: &str) -> String {
        in_text(text, &self.patterns(|_| true, mark), true, true).unwrap_or_else(|| text.to_owned())
    }

    /// A line for the screen, which may show the pairing code.
    pub fn screen(&self, text: &str) -> String {
        let patterns = self.patterns(|secret| secret != Secret::PairingCode, mark);
        in_text(text, &patterns, true, true).unwrap_or_else(|| text.to_owned())
    }

    /// A text of a report, each of the `folders` replaced by its mark too. They are longest first.
    pub fn report(&self, text: &str, folders: &[(Pattern, &'static str)]) -> String {
        let cleaned = in_text(text, &self.patterns(|_| true, |_| SECRET_MARK), true, true);
        let cleaned = cleaned.unwrap_or_else(|| text.to_owned());
        in_text(&cleaned, folders, false, false).unwrap_or(cleaned)
    }

    /// A field of a report: `text` cleans each text in it, and a number that is an access code is one.
    pub fn field(&self, value: Value, text: &impl Fn(&str) -> String) -> Value {
        match value {
            Value::String(own) => text(&own).into(),
            Value::Number(_) if self.numbers().iter().any(|code| is_number(&value, *code)) => {
                SECRET_MARK.into()
            }
            Value::Array(items) => items.into_iter().map(|item| self.field(item, text)).collect(),
            Value::Object(fields) => {
                let clean = |(name, value): (String, Value)| (text(&name), self.field(value, text));
                Value::Object(fields.into_iter().map(clean).collect())
            }
            value => value,
        }
    }

    /// The access codes as numbers. One whose number is short would be found by chance.
    fn numbers(&self) -> Vec<u64> {
        let held = self.held();
        let codes = held.iter().filter(|(secret, _)| *secret == Secret::AccessCode);
        let number = |pattern: &Pattern| pattern.text.iter().collect::<String>().parse().ok();
        codes.filter_map(|(_, pattern)| number(pattern)).filter(|number| *number >= 1000).collect()
    }

    /// A message of the printer's with each access code replaced, in a text, in a key and as a number,
    /// and whether there was one. What else it holds is passed on as it came.
    pub fn message(&self, mut message: Value) -> (Value, bool) {
        let patterns = self.patterns(|secret| secret == Secret::AccessCode, mark);
        let mut found = false;
        clean_message(&mut message, &patterns, &self.numbers(), &mut found);
        (message, found)
    }

    /// The same for bytes that are no message.
    pub fn bytes(&self, bytes: &[u8]) -> (Vec<u8>, bool) {
        let patterns = self.patterns(|secret| secret == Secret::AccessCode, mark);
        match replaced(bytes, &patterns, false, false) {
            Some(cleaned) => (cleaned, true),
            None => (bytes.to_vec(), false),
        }
    }
}

/// Of a line and of a printer's message.
fn mark(secret: Secret) -> &'static str {
    if secret == Secret::AccessCode { ACCESS_CODE_MARK } else { SECRET_MARK }
}

fn is_number(value: &Value, code: u64) -> bool {
    value.as_u64() == Some(code) || (value.is_f64() && value.as_f64() == Some(code as f64))
}

fn clean_message(value: &mut Value, patterns: &[(Pattern, &'static str)], numbers: &[u64], found: &mut bool) {
    match value {
        Value::String(text) => {
            if let Some(cleaned) = in_text(text, patterns, false, false) {
                (*text, *found) = (cleaned, true);
            }
        }
        Value::Number(_) if numbers.iter().any(|code| is_number(value, *code)) => {
            (*value, *found) = (ACCESS_CODE_MARK.into(), true);
        }
        Value::Array(items) => {
            items.iter_mut().for_each(|item| clean_message(item, patterns, numbers, found));
        }
        Value::Object(fields) => {
            if fields.keys().any(|name| in_text(name, patterns, false, false).is_some()) {
                *found = true;
                let renamed = std::mem::take(fields).into_iter();
                let clean = |name: String| in_text(&name, patterns, false, false).unwrap_or(name);
                *fields = renamed.map(|(name, value)| (clean(name), value)).collect();
            }
            fields.values_mut().for_each(|item| clean_message(item, patterns, numbers, found));
        }
        _ => {}
    }
}

#[cfg(test)]
mod tests {
    use serde_json::json;

    use super::*;
    use crate::settings::Printer;

    const CODE: &str = "40917253";
    const TOKEN: &str = "eyJkYWVtb24iOiJkM2Y4In0.signed-token_Zz";
    const DOWNLOAD_TOKEN: &str = "WyJqOGYzYTJjMSJd.download-signature";
    const PAIRING: &str = "7F3K9XQ2";

    fn secrets() -> Secrets {
        let secrets = Secrets::default();
        let printer = Printer { access_code: CODE.into(), ..Printer::default() };
        let settings = Settings { token: TOKEN.into(), printers: vec![printer], ..Settings::default() };
        secrets.add_settings(&settings);
        secrets.add(Secret::PairingCode, PAIRING);
        secrets.add_answer(&json!({"jobs": [{"path": format!("/printer/download/{DOWNLOAD_TOKEN}")}]}));
        secrets
    }

    fn report(secrets: &Secrets, text: &str) -> String {
        secrets.report(text, &[])
    }

    #[test]
    fn a_prusas_password_in_an_answer_is_a_secret_from_then_on() {
        let secrets = Secrets::default();
        secrets.add_answer(&json!({"connection_changes": [{"values": {"password": CODE}}]}));
        assert_eq!(report(&secrets, &format!("before {CODE}, after")), "before <secret>, after");
    }

    /// `letter` in each form a library may write it in.
    fn escaped(secret: &str, form: impl Fn(char) -> String) -> String {
        secret.chars().map(form).collect()
    }

    #[test]
    fn a_secret_is_found_in_every_form_and_nothing_round_it_is_lost() {
        let secrets = secrets();
        for (secret, mark) in [
            (CODE, ACCESS_CODE_MARK),
            (TOKEN, SECRET_MARK),
            (DOWNLOAD_TOKEN, SECRET_MARK),
            (PAIRING, SECRET_MARK),
        ] {
            let (first, second) = secret.split_at(3);
            let forms = [
                secret.to_owned(),
                secret.to_lowercase(),
                secret.to_uppercase(),
                escaped(secret, |letter| format!("\\u{:04x}", letter as u32)),
                escaped(secret, |letter| format!("\\\\\\u{:04X}", letter as u32)),
                escaped(secret, |letter| format!("\\u{{{:x}}}", letter as u32)),
                escaped(secret, |letter| format!("\\x{:02x}", letter as u32)),
                escaped(secret, |letter| format!("%{:02X}", letter as u32)),
                format!("{first}-{second}"),
                format!("{first}\n{second}"),
                format!("{first}\r\n  {second}"),
                format!("{first}\\n{second}"),
                format!("{first}\", \"{second}"),
                format!("{first}\\\" + \\\"{second}"),
            ];
            for form in forms {
                let text = format!("before {form}, after");
                assert_eq!(secrets.line(&text), format!("before {mark}, after"), "{form}");
                assert_eq!(report(&secrets, &text), "before <secret>, after", "{form}");
            }
        }
    }

    #[test]
    fn a_secret_that_json_escapes_is_found_escaped_once_and_twice() {
        let secrets = Secrets::default();
        let odd = "a\"b\\c/é🐧'";
        secrets.add(Secret::AccessCode, odd);
        let mut text = odd.to_owned();
        for _ in 0..3 {
            assert_eq!(secrets.line(&format!("<{text}>")), "<[access code]>", "{text}");
            text = crate::python_json::text(&json!(text)).trim_matches('"').to_owned();
        }
        assert_eq!(secrets.line(&format!("{:?}", [odd])), "[\"[access code]\"]");
        assert_eq!(secrets.line(&odd.replace('/', "\\/")), "[access code]");
    }

    /// Wherever a secret is broken in two texts, no text holds half of it, nor all of a long one's
    /// twelve characters.
    #[test]
    fn of_a_secret_broken_over_two_texts_neither_holds_a_long_piece() {
        let secrets = secrets();
        for secret in [CODE, TOKEN, DOWNLOAD_TOKEN, PAIRING] {
            let least = secret.len().div_ceil(2).min(PIECE);
            for at in 1..secret.len() {
                let (first, second) = secret.split_at(at);
                for clean in [Secrets::line, Secrets::report_alone] {
                    let begun = clean(&secrets, &format!("the login {first}"));
                    let ended = clean(&secrets, &format!("{second} was refused"));
                    assert_eq!(begun.contains(first), first.len() < least, "{begun}");
                    assert_eq!(ended.contains(second), second.len() < least, "{ended}");
                    assert!(begun.starts_with("the login ") && ended.ends_with(" was refused"));
                }
            }
        }
    }

    #[test]
    fn a_piece_that_is_a_word_is_found_anywhere_and_one_inside_a_word_is_not() {
        let secrets = secrets();
        for (text, clean) in [
            ("refused (4091), again", "refused ([access code]), again"),
            ("the rest is 17253; so", "the rest is [access code]; so"),
            (r#"{"a": "x\n7253", "b": 1}"#, r#"{"a": "x\n[access code]", "b": 1}"#),
            ("(eyJkYWVtb24iOi) left", "(<secret>) left"),
            ("x4091 97253 j4091a 253 409", "x4091 97253 j4091a 253 409"),
        ] {
            assert_eq!(secrets.line(text), clean);
        }
    }

    impl Secrets {
        fn report_alone(&self, text: &str) -> String {
            self.report(text, &[])
        }
    }

    #[test]
    fn the_screen_shows_the_pairing_code_and_no_other_secret() {
        let secrets = secrets();
        let line = format!("Pairing code: 7F3K-9XQ2, {CODE} {TOKEN} /download/{DOWNLOAD_TOKEN}");
        assert_eq!(
            secrets.screen(&line),
            "Pairing code: 7F3K-9XQ2, [access code] <secret> /download/<secret>"
        );
        assert_eq!(secrets.line(&line), "Pairing code: <secret>, [access code] <secret> /download/<secret>");
    }

    #[test]
    fn a_download_that_no_answer_named_is_known_by_its_address() {
        let secrets = Secrets::default();
        for (text, clean) in [
            (
                "GET https://a.example/printer/download/abc.d-e failed",
                "GET https://a.example/printer/download/<secret> failed",
            ),
            (r#"{"path": "\/printer\/download\/abc"}"#, r#"{"path": "\/printer\/download\/<secret>"}"#),
            ("GET /printer/download/<token> failed", "GET /printer/download/<token> failed"),
            ("the downloads/ folder and /download", "the downloads/ folder and /download"),
        ] {
            assert_eq!(secrets.line(text), clean);
        }
    }

    #[test]
    fn a_folder_is_found_with_either_slash_and_the_longest_first() {
        let folder = |path, mark| (Pattern::folder(path).unwrap(), mark);
        let folders = [folder(r"C:\Users\Alex\downloads", "<folder>"), folder(r"C:\Users\Alex\", "<home>")];
        let secrets = Secrets::default();
        for (text, clean) in [
            (r"C:\Users\Alex\x", r"<home>\x"),
            ("c:/users/alex/y", "<home>/y"),
            (r"C:\\Users\\Alex\\downloads\\z", r"<folder>\\z"),
            ("C: Users Alex", "C: Users Alex"),
        ] {
            assert_eq!(secrets.report(text, &folders), clean);
        }
        assert!(Pattern::folder("/").is_none() && Pattern::folder("/a/").is_none());
    }

    #[test]
    fn a_short_secret_is_found_whole_only_and_a_shorter_one_never() {
        let secrets = Secrets::default();
        secrets.add(Secret::AccessCode, "1234");
        secrets.add(Secret::AccessCode, "567");
        assert_eq!(secrets.line("12, 34 567 12"), "12, 34 567 12");
        assert_eq!(secrets.line("x1234"), "x[access code]");
    }

    #[test]
    fn a_field_is_cleaned_in_every_text_and_number() {
        let secrets = secrets();
        let value = json!({CODE: [40917253, 40917253.0, 40917254, true, {"a": TOKEN}]});
        let cleaned = secrets.field(value, &|text| secrets.report(text, &[]));
        assert_eq!(cleaned, json!({"<secret>": ["<secret>", "<secret>", 40917254, true, {"a": "<secret>"}]}));
    }

    #[test]
    fn only_the_latest_downloads_are_kept_and_every_other_secret() {
        let secrets = secrets();
        for n in 0..DOWNLOADS_KEPT {
            secrets.add_download(&format!("/printer/download/another-token-{n:04}"));
        }
        assert_eq!(secrets.held().len(), 3 + DOWNLOADS_KEPT);
        assert_eq!(secrets.line(&format!("x{DOWNLOAD_TOKEN}y")), format!("x{DOWNLOAD_TOKEN}y"));
        assert_eq!(secrets.line(TOKEN), SECRET_MARK);
    }
}
