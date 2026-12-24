//! JSON as Python's `json` writes and reads it: a space after each comma and colon, and nothing but
//! ASCII. A printer is sent the same bytes by either connector, since those are the ones an H2S
//! was seen to take, and a request to PenguinSlicer has the same size from either. An object's
//! keys keep their order (serde_json's `preserve_order`), and a float is read exactly (its
//! `float_roundtrip`).

use std::io::{self, Write};

use serde::Serialize;
use serde_json::Value;
use serde_json::ser::{Formatter, Serializer};

/// The text of a value, or of an object by itself.
pub fn text(value: &impl Serialize) -> String {
    let mut out = Vec::new();
    // Writing to memory does not fail, and every key of a `Value` is a text.
    value.serialize(&mut Serializer::with_formatter(&mut out, AsPython)).expect("a value is written");
    String::from_utf8(out).expect("ASCII")
}

/// What `json.loads` reads of these bytes, or None when they are no JSON. Python also takes `NaN`,
/// `Infinity` and `-Infinity`, which a printer may send for a sensor it lacks: each is null here.
pub fn read(bytes: &[u8]) -> Option<Value> {
    serde_json::from_slice(bytes).ok().or_else(|| serde_json::from_slice(&without_no_numbers(bytes)?).ok())
}

/// The bytes with each `NaN`, `Infinity` and `-Infinity` that stands outside a text written as
/// null. None when there is none.
fn without_no_numbers(bytes: &[u8]) -> Option<Vec<u8>> {
    let mut out = Vec::with_capacity(bytes.len());
    let (mut at, mut in_text, mut found) = (0, false, false);
    while at < bytes.len() {
        let rest = &bytes[at..];
        let word: Option<&[u8]> = [&b"NaN"[..], b"Infinity", b"-Infinity"]
            .into_iter()
            .find(|word| !in_text && rest.starts_with(word));
        if let Some(word) = word {
            out.extend_from_slice(b"null");
            at += word.len();
            found = true;
            continue;
        }
        // An escaped character of a text goes with its backslash.
        let taken = if in_text && rest[0] == b'\\' { rest.len().min(2) } else { 1 };
        in_text ^= rest[0] == b'"';
        out.extend_from_slice(&rest[..taken]);
        at += taken;
    }
    found.then_some(out)
}

/// `str()` of a value, for a line of the log. An object or a list is shown as JSON.
pub fn words(value: &Value) -> String {
    match value {
        Value::Null => "None".into(),
        Value::Bool(true) => "True".into(),
        Value::Bool(false) => "False".into(),
        Value::String(text) => text.clone(),
        other => text(other),
    }
}

/// `int()` of a value, or None where Python raises.
pub fn whole_number(value: &Value) -> Option<i64> {
    match value {
        Value::Bool(yes) => Some(i64::from(*yes)),
        Value::Number(number) => {
            number.as_i64().or_else(|| number.as_f64().filter(|n| n.abs() < 9e18).map(|n| n as i64))
        }
        Value::String(text) => text.trim().parse().ok(),
        _ => None,
    }
}

/// A float as Python shows it: an exponent has its sign and two digits, and begins at 1e16 and below
/// 0.0001.
pub fn float(number: f64) -> String {
    let shown = format!("{number:?}").to_lowercase();
    match shown.split_once('e') {
        Some((digits, exponent)) => {
            let (sign, exponent) = exponent.strip_prefix('-').map_or(('+', exponent), |rest| ('-', rest));
            format!("{digits}e{sign}{exponent:0>2}")
        }
        None => shown,
    }
}

struct AsPython;

impl Formatter for AsPython {
    fn write_f64<W: ?Sized + Write>(&mut self, out: &mut W, number: f64) -> io::Result<()> {
        out.write_all(float(number).as_bytes())
    }

    fn begin_array_value<W: ?Sized + Write>(&mut self, out: &mut W, first: bool) -> io::Result<()> {
        if first { Ok(()) } else { out.write_all(b", ") }
    }

    fn begin_object_key<W: ?Sized + Write>(&mut self, out: &mut W, first: bool) -> io::Result<()> {
        if first { Ok(()) } else { out.write_all(b", ") }
    }

    fn begin_object_value<W: ?Sized + Write>(&mut self, out: &mut W) -> io::Result<()> {
        out.write_all(b": ")
    }

    fn write_string_fragment<W: ?Sized + Write>(&mut self, out: &mut W, fragment: &str) -> io::Result<()> {
        for letter in fragment.chars() {
            if matches!(letter, ' '..='~') {
                out.write_all(&[letter as u8])?;
            } else {
                for unit in letter.encode_utf16(&mut [0; 2]) {
                    write!(out, "\\u{unit:04x}")?;
                }
            }
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use serde_json::json;

    use super::*;

    #[test]
    fn as_python_writes_it() {
        let value = json!({"b": [1, 2.0, null, true], "a": {}, "é": "\"\\\n\u{1}\u{7f}ü🐧/"});
        // What `json.dumps` gives for the same value.
        let python =
            r#"{"b": [1, 2.0, null, true], "a": {}, "\u00e9": "\"\\\n\u0001\u007f\u00fc\ud83d\udc27/"}"#;
        assert_eq!(text(&value), python);
        assert_eq!(read(python.as_bytes()), Some(value));
    }

    #[test]
    fn a_float_is_written_as_python_shows_it() {
        let shown = [0.0, 1_766_500_000.5, 1e16, 2.5e-7, -1e300, 1e-5, 0.0001, 1e15, f64::INFINITY, f64::NAN];
        let python =
            ["0.0", "1766500000.5", "1e+16", "2.5e-07", "-1e+300", "1e-05", "0.0001", "1000000000000000.0"];
        assert_eq!(shown.map(float)[..8], python);
        assert_eq!(shown.map(float)[8..], ["inf", "nan"]);
        // As an H2S sent it, and Python reads it back.
        assert_eq!(text(&read(b"[0.6000000238418579, 1e-05]").unwrap()), "[0.6000000238418579, 1e-05]");
    }

    #[test]
    fn a_number_that_is_none_is_read_as_null() {
        let sent = br#"{"a": NaN, "b": [-Infinity, Infinity], "NaN": "\"NaN", "c": "\\"}"#;
        assert_eq!(read(sent), Some(json!({"a": null, "b": [null, null], "NaN": "\"NaN", "c": "\\"})));
        for wrong in [&b"not json"[..], b"NaNa", b"", b"\xff", b"{\"a\": \"NaN"] {
            assert_eq!(read(wrong), None, "{wrong:?}");
        }
    }

    #[test]
    fn values_in_words_and_numbers_as_python_has_them() {
        let values = [
            json!(null),
            json!(true),
            json!("7 "),
            json!(3.9),
            json!(-2),
            json!([1]),
            json!("3.5"),
            json!(1e300),
        ];
        assert_eq!(values.each_ref().map(words)[..6], ["None", "True", "7 ", "3.9", "-2", "[1]"]);
        let numbers = values.each_ref().map(whole_number);
        assert_eq!(numbers, [None, Some(1), Some(7), Some(3), Some(-2), None, None, None]);
    }
}
