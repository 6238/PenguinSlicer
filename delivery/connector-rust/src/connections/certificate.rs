//! What a printer's certificate says, and the serial check: the certificate must name the
//! printer's serial number before anything is sent (README-details.md, "The serial check"). A
//! printer's certificate is signed by nobody a computer knows, so the serial number is all the
//! check demands.
//!
//! SEEN of an H2S: its certificate's common name is its serial number. BELIEVED of every printer.
//! This is a small reader of the certificate's binary form (DER). It never reads past the bytes
//! it was given, whatever they claim.

use sha2::{Digest, Sha256};

const SEQUENCE: u8 = 0x30;
const OBJECT_ID: u8 = 0x06;
/// 2.5.4.3, a name's common name.
const COMMON_NAME: &[u8] = &[0x55, 0x04, 0x03];
/// The most characters of the issuer's name kept.
const MOST_ISSUER: usize = 120;
/// The shortest value looked for as a serial number in the issuer's name. A serial number is
/// longer, and a shorter value would match ordinary words.
const SHORTEST_SERIAL: usize = 5;

/// What is read of a certificate. `Debug` is left out: the names may hold the serial number.
#[derive(Clone, PartialEq, Eq)]
pub struct Certificate {
    /// The subject's common name: the serial number.
    pub common_name: String,
    pub issuer: String,
    /// The first 16 hexadecimal digits of the SHA-256 of the public key, in its binary form.
    pub key_digest: String,
    /// The X.509 version, 1 to 3.
    pub version: u8,
    /// `RSA 2048`, `EC P-256`, or `other` for one not known here.
    pub key_type: String,
}

impl Certificate {
    /// The last four characters of the serial number.
    pub fn serial_end(&self) -> String {
        let letters: Vec<char> = self.common_name.chars().collect();
        letters[letters.len().saturating_sub(4)..].iter().collect()
    }

    /// Whether it names the printer of this serial number, whatever the case and the spaces round it.
    pub fn names(&self, serial: &str) -> bool {
        let same = |text: &str| text.trim().to_uppercase();
        !serial.trim().is_empty() && same(&self.common_name) == same(serial)
    }
}

struct Element<'a> {
    tag: u8,
    content: &'a [u8],
    whole: &'a [u8],
}

/// The first element of `data`, and what follows it.
fn element(data: &[u8]) -> Option<(Element<'_>, &[u8])> {
    let (&tag, &first) = (data.first()?, data.get(1)?);
    let (mut start, mut length) = (2, usize::from(first));
    if first & 0x80 != 0 {
        let count = usize::from(first & 0x7f);
        if !(1..=4).contains(&count) {
            return None;
        }
        length = data.get(2..2 + count)?.iter().fold(0, |sum, byte| (sum << 8) | usize::from(*byte));
        start += count;
    }
    let end = start.checked_add(length)?;
    Some((Element { tag, content: data.get(start..end)?, whole: &data[..end] }, &data[end..]))
}

/// Every element of `data`, which holds nothing else.
fn elements(mut data: &[u8]) -> Option<Vec<Element<'_>>> {
    let mut found = Vec::new();
    while !data.is_empty() {
        let (one, rest) = element(data)?;
        found.push(one);
        data = rest;
    }
    Some(found)
}

/// The first common name of a name, `""` when it has none.
fn common_name(name: &[u8]) -> Option<String> {
    for set in elements(name)? {
        for pair in elements(set.content)? {
            let parts = elements(pair.content)?;
            if let [id, value, ..] = &parts[..]
                && (id.tag, id.content) == (OBJECT_ID, COMMON_NAME)
                && let Some(text) = text(value)
            {
                return Some(text.trim().to_owned());
            }
        }
    }
    Some(String::new())
}

/// The text of a name's value, in whichever form it is written.
fn text(value: &Element) -> Option<String> {
    let data = value.content;
    match value.tag {
        0x0c | 0x13 | 0x16 => Some(String::from_utf8_lossy(data).into_owned()),
        0x14 => Some(data.iter().map(|byte| *byte as char).collect()),
        0x1e => {
            let letters = data.as_chunks().0.iter().map(|two| u16::from_be_bytes(*two));
            Some(String::from_utf16_lossy(&letters.collect::<Vec<_>>()))
        }
        0x1c => {
            let letters = data.as_chunks().0.iter().map(|four| u32::from_be_bytes(*four));
            Some(letters.map(|letter| char::from_u32(letter).unwrap_or('\u{fffd}')).collect())
        }
        _ => None,
    }
}

/// A public key as a certificate holds it.
pub struct PublicKey<'a> {
    /// The whole of it.
    whole: &'a [u8],
    /// Which kind of key, as the contents of an `AlgorithmIdentifier`.
    pub algorithm: &'a [u8],
    pub key: &'a [u8],
}

impl<'a> PublicKey<'a> {
    fn read(info: &Element<'a>) -> Option<Self> {
        let parts = elements(info.content)?;
        let [algorithm, key, ..] = &parts[..] else { return None };
        // A string of bits begins with how many of its last byte are not used.
        let (0, key) = key.content.split_first()? else { return None };
        Some(Self { whole: info.whole, algorithm: algorithm.content, key })
    }

    /// The check does not depend on it, so a key not known here is `other`.
    fn kind(&self) -> Option<String> {
        let named = elements(self.algorithm)?;
        let rsa = match named.first()?.content {
            [0x2a, 0x86, 0x48, 0x86, 0xf7, 0x0d, 0x01, 0x01, 0x01] => "RSA",
            [0x2a, 0x86, 0x48, 0x86, 0xf7, 0x0d, 0x01, 0x01, 0x0a] => "RSA-PSS",
            [0x2b, 0x65, 0x70] => return Some("Ed25519".into()),
            [0x2a, 0x86, 0x48, 0xce, 0x3d, 0x02, 0x01] => {
                let curve = match named.get(1).map(|curve| curve.content) {
                    Some([0x2a, 0x86, 0x48, 0xce, 0x3d, 0x03, 0x01, 0x07]) => "P-256",
                    Some([0x2b, 0x81, 0x04, 0x00, 0x22]) => "P-384",
                    Some([0x2b, 0x81, 0x04, 0x00, 0x23]) => "P-521",
                    _ => "other",
                };
                return Some(format!("EC {curve}"));
            }
            _ => return None,
        };
        // The modulus, then the exponent.
        let modulus = elements(element(self.key)?.0.content)?.first()?.content;
        let zeros = modulus.iter().take_while(|byte| **byte == 0).count();
        let first = modulus.get(zeros)?;
        let bits = (modulus.len() - zeros) * 8 - first.leading_zeros() as usize;
        Some(format!("{rsa} {bits}"))
    }
}

/// The certificate in `der`, and its public key. None for anything that is none.
pub fn read(der: &[u8]) -> Option<(Certificate, PublicKey<'_>)> {
    let sequence = |one: &Element| one.tag == SEQUENCE;
    let whole = element(der).map(|(whole, _)| whole).filter(sequence)?;
    let signed = element(whole.content).map(|(signed, _)| signed).filter(sequence)?;
    let mut parts = elements(signed.content)?;
    // One that names no version is of version 1.
    let mut version = 1;
    if parts.first()?.tag == 0xa0 {
        version = element(parts.remove(0).content)?.0.content.last()?.saturating_add(1);
    }
    // The serial number (the certificate's own), signature, issuer, validity, subject and key.
    let [_, signature, issuer, validity, subject, key, ..] = &parts[..] else { return None };
    if ![signature, issuer, validity, subject, key].into_iter().all(sequence) {
        return None;
    }
    let public = PublicKey::read(key)?;
    let digest = Sha256::digest(public.whole);
    let certificate = Certificate {
        common_name: common_name(subject.content)?,
        issuer: common_name(issuer.content)?.chars().take(MOST_ISSUER).collect(),
        key_digest: digest.iter().take(8).map(|byte| format!("{byte:02x}")).collect(),
        version,
        key_type: public.kind().unwrap_or_else(|| "other".into()),
    };
    Some((certificate, public))
}

/// The issuer's name as the connector may tell it: each place that holds one of `serials` (the
/// printer's own, and the certificate's common name), in any case, becomes `<serial ending XXXX>`.
/// And whether anything was replaced. A certificate signed by itself names the serial number as
/// its issuer.
pub fn reduced_issuer(issuer: &str, serials: &[&str]) -> (String, bool) {
    let mut serials: Vec<Vec<char>> = serials.iter().map(|serial| serial.trim().chars().collect()).collect();
    serials.retain(|serial| serial.len() >= SHORTEST_SERIAL);
    serials.sort_by_key(|serial| std::cmp::Reverse(serial.len()));
    let (letters, mut told, mut at) = (issuer.chars().collect::<Vec<_>>(), String::new(), 0);
    let same = |one: &char, other: &char| one.to_lowercase().eq(other.to_lowercase());
    let mut reduced = false;
    while at < letters.len() {
        let here = |serial: &&Vec<char>| {
            letters[at..].len() >= serial.len() && serial.iter().zip(&letters[at..]).all(|(a, b)| same(a, b))
        };
        if let Some(serial) = serials.iter().find(here) {
            let end: String = serial[serial.len() - 4..].iter().collect();
            told += &format!("<serial ending {}>", end.to_uppercase());
            at += serial.len();
            reduced = true;
        } else {
            told.push(letters[at]);
            at += 1;
        }
    }
    (told, reduced)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The Python connector's tests read the same two.
    const OURS: &[u8] = include_bytes!("../../../connector/tests/fixtures/certificates/serial-4f2a.der");
    const OTHER: &[u8] = include_bytes!("../../../connector/tests/fixtures/certificates/serial-9c31.der");

    fn certificate(der: &[u8]) -> Certificate {
        read(der).expect("a certificate").0
    }

    #[test]
    fn its_names_and_its_key_are_read() {
        let ours = certificate(OURS);
        assert_eq!((ours.serial_end().as_str(), ours.issuer.as_str()), ("4F2A", "BBL CA"));
        assert_eq!((ours.key_digest.as_str(), ours.version), ("f318048e4c98f94b", 1));
        assert_eq!(ours.key_type, "RSA 2048");
        assert_eq!(certificate(OTHER).serial_end(), "9C31");
    }

    #[test]
    fn the_check_demands_the_serial_number_and_nothing_more() {
        let (ours, other) = (certificate(OURS), certificate(OTHER));
        let serial = ours.common_name.clone();
        assert!(ours.names(&serial) && ours.names(&format!(" {} ", serial.to_lowercase())));
        assert!(!ours.names(&other.common_name) && !ours.names("") && !ours.names(" "));
        let nameless = Certificate { common_name: String::new(), ..ours };
        assert!(!nameless.names("") && !nameless.names(&serial));
        assert_eq!(nameless.serial_end(), "");
    }

    #[test]
    fn bytes_that_are_no_certificate_are_refused_and_never_read_past() {
        for broken in [&b""[..], b"\x30\x03\x02\x01", b"\x04\x00", b"\x30\x80", b"\x30\x84\xff\xff\xff\xff"] {
            assert!(read(broken).is_none());
        }
        for end in 0..OURS.len() {
            assert!(read(&OURS[..end]).is_none(), "{end}");
        }
        // Each byte changed in turn: whatever comes of it, no panic.
        let mut bytes = OURS.to_vec();
        for at in 0..bytes.len() {
            for value in [0x00, 0x7f, 0x80, 0x84, 0xff] {
                let own = std::mem::replace(&mut bytes[at], value);
                let _ = read(&bytes);
                bytes[at] = own;
            }
        }
    }

    #[test]
    fn the_issuer_is_told_without_the_serial_number() {
        let told = |issuer: &str, serials: &[&str]| reduced_issuer(issuer, serials);
        let serial = "0930SIM00000002";
        assert_eq!(told(serial, &[serial]), ("<serial ending 0002>".into(), true));
        assert_eq!(
            told("Device 0930sim00000002 CA", &["0930SIM00000001", serial]),
            ("Device <serial ending 0002> CA".into(), true)
        );
        assert_eq!(told("BBL CA", &[serial, "CA", ""]), ("BBL CA".into(), false));
        assert_eq!(told("", &[serial]), (String::new(), false));
    }
}
