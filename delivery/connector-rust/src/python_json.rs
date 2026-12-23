//! JSON as Python's `json.dumps` writes it: a space after each comma and colon, and nothing but
//! ASCII. A printer is sent the same bytes by either connector, since those are the ones an H2S
//! was seen to take, and a request to PenguinSlicer has the same size from either. An object's
//! keys keep their order (serde_json's `preserve_order`). A float of 1e16 or more is written
//! `1e16` where Python writes `1e+16`; the connector sends none.

use std::io::{self, Write};

use serde::Serialize;
use serde_json::Value;
use serde_json::ser::{Formatter, Serializer};

pub fn text(value: &Value) -> String {
    let mut out = Vec::new();
    // Writing to memory does not fail, and every key of a `Value` is a text.
    value.serialize(&mut Serializer::with_formatter(&mut out, AsPython)).expect("a value is written");
    String::from_utf8(out).expect("ASCII")
}

struct AsPython;

impl Formatter for AsPython {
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
        assert_eq!(serde_json::from_str::<Value>(python).unwrap(), value);
    }
}
