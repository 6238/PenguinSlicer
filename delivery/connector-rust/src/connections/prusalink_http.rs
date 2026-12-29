//! Requests to a Prusa's PrusaLink: HTTP without a library, one connection for each request as
//! PrusaLink itself has it, signed by Digest.
//!
//! What PrusaLink takes was read in its source and its web framework's, at the versions
//! `docs/specs/2026-12-29-prusa-printers-design-details.md` names. None of it was seen from a printer.
//!
//! The password goes nowhere: a signature holds a hash of it. No request, challenge or signature is
//! ever noted.

use std::fmt::Write as _;
use std::io::{self, ErrorKind, Read, Write};
use std::net::TcpStream;
use std::sync::{Mutex, PoisonError};

use md5::{Digest, Md5};
use serde_json::Value;

use super::{Failure, Left, Waits, each, in_words, one_line, reach, within};
use crate::ports::Place;

/// READ: PrusaLink ties a challenge to the `User-Agent`, so this never changes in a run.
const USER_AGENT: &str = "PenguinSlicer-printer-connector";
/// CHOICE: far more than any of PrusaLink's answers.
const MOST_ANSWER: usize = 1 << 20;
const BLOCK: usize = 64 * 1024;

/// What a request sends beside its first lines.
pub struct Sends<'a> {
    pub file: &'a mut dyn Read,
    pub size: u64,
    /// The bytes sent so far, after each block.
    pub progress: &'a dyn Fn(u64),
    pub cancelled: &'a dyn Fn() -> bool,
}

/// An answer, whatever its status.
#[derive(Debug)]
pub struct Answered {
    pub status: u16,
    /// Its JSON, its text when it is none, and null without a body.
    pub body: Value,
    challenge: Option<String>,
}

impl Answered {
    /// PrusaLink's own words for a refusal: its `message`, else its `title`, else its lines of plain text.
    pub fn text(&self) -> String {
        let field = |name: &str| self.body[name].as_str().filter(|text| !text.is_empty());
        if let Some(words) = field("message").or_else(|| field("title")) {
            return one_line(words);
        }
        // READ: once a file has begun to come, the built-in one answers `507: Insufficient Storage`, an empty
        // line and the reason.
        let of_status = format!("{}:", self.status);
        let text = self.body.as_str().unwrap_or_default();
        let lines: Vec<_> = text.lines().map(str::trim).filter(|line| !line.is_empty()).collect();
        let more = if lines.len() > 1 { usize::from(lines[0].starts_with(&of_status)) } else { 0 };
        one_line(lines[more..].join(" "))
    }

    /// `409: Printer is not in state to print.`
    pub fn said(&self) -> String {
        let text = self.text();
        if text.is_empty() { self.status.to_string() } else { format!("{}: {text}", self.status) }
    }
}

/// Why there is no answer.
#[derive(Debug)]
pub struct Broken {
    pub failure: Failure,
    /// The request, or a part of it, went.
    pub went: bool,
    pub cancelled: bool,
}

impl Broken {
    fn before(failure: impl Into<Failure>) -> Self {
        Self { failure: failure.into(), went: false, cancelled: false }
    }

    fn after(failure: impl Into<Failure>) -> Self {
        Self { failure: failure.into(), went: true, cancelled: false }
    }
}

impl From<Broken> for Failure {
    fn from(broken: Broken) -> Self {
        broken.failure
    }
}

// -- signing ----------------------------------------------------------------------------------

/// A challenge that can be answered.
#[derive(Clone, Debug, PartialEq, Eq)]
struct Challenge {
    realm: String,
    nonce: String,
    opaque: Option<String>,
    /// As it was given. READ: PrusaLink of a Raspberry Pi says `MD5-sess`, and the one built into a printer
    /// says none, and no `qop`.
    algorithm: Option<String>,
    qop: bool,
}

fn md5(text: &str) -> String {
    Md5::digest(text.as_bytes()).iter().map(|byte| format!("{byte:02x}")).collect()
}

/// The `name=value` pairs of a challenge, a value in quotation marks or not.
fn pairs(text: &str) -> Vec<(String, String)> {
    let mut found = Vec::new();
    let mut rest = text;
    while let Some((name, after)) = rest.split_once('=') {
        let name = name.trim_matches([',', ' ', '\t']).to_ascii_lowercase();
        let after = after.trim_start();
        let (value, left) = match after.strip_prefix('"') {
            Some(quoted) => quoted.split_once('"').unwrap_or((quoted, "")),
            None => after.split_once(',').unwrap_or((after, "")),
        };
        found.push((name, value.trim().to_owned()));
        rest = left;
    }
    found
}

impl Challenge {
    /// None for one that is not by Digest with MD5.
    fn read(header: &str) -> Option<Self> {
        let (kind, rest) = header.trim().split_once(' ')?;
        if !kind.eq_ignore_ascii_case("digest") {
            return None;
        }
        let pairs = pairs(rest);
        let value = |name: &str| pairs.iter().find(|(own, _)| own == name).map(|(_, value)| value.to_owned());
        let algorithm = value("algorithm");
        let known = |own: &String| ["md5", "md5-sess"].contains(&own.to_ascii_lowercase().as_str());
        if algorithm.as_ref().is_some_and(|own| !known(own)) {
            return None;
        }
        let qop = value("qop");
        let auth = |own: &String| own.split(',').any(|one| one.trim().eq_ignore_ascii_case("auth"));
        if qop.as_ref().is_some_and(|own| !auth(own)) {
            return None;
        }
        Some(Self {
            realm: value("realm")?,
            nonce: value("nonce")?,
            opaque: value("opaque"),
            algorithm,
            qop: qop.is_some(),
        })
    }

    fn sign(&self, place: &Place, (method, path): (&str, &str), count: u32, cnonce: &str) -> String {
        let user = place.username.as_deref().unwrap_or_default();
        let Self { realm, nonce, .. } = self;
        let mut who = md5(&format!("{user}:{realm}:{}", place.access_code));
        if self.algorithm.as_ref().is_some_and(|own| own.eq_ignore_ascii_case("md5-sess")) {
            who = md5(&format!("{who}:{nonce}:{cnonce}"));
        }
        let what = md5(&format!("{method}:{path}"));
        let mut header =
            format!("Digest username=\"{user}\", realm=\"{realm}\", nonce=\"{nonce}\", uri=\"{path}\"");
        // Writing to memory does not fail.
        if let Some(algorithm) = &self.algorithm {
            let _ = write!(header, ", algorithm=\"{algorithm}\"");
        }
        if let Some(opaque) = &self.opaque {
            let _ = write!(header, ", opaque=\"{opaque}\"");
        }
        if self.qop {
            let proof = md5(&format!("{who}:{nonce}:{count:08x}:{cnonce}:auth:{what}"));
            let _ =
                write!(header, ", qop=\"auth\", nc={count:08x}, cnonce=\"{cnonce}\", response=\"{proof}\"");
        } else {
            let _ = write!(header, ", response=\"{}\"", md5(&format!("{who}:{nonce}:{what}")));
        }
        header
    }
}

/// Sixteen digits nobody can foresee.
fn cnonce() -> String {
    let mut bytes = [0; 8];
    // Without the system's chance it is a constant, and the signature is as good against this server.
    let _ = getrandom::fill(&mut bytes);
    bytes.iter().map(|byte| format!("{byte:02x}")).collect()
}

/// A file's name as a part of a path.
pub fn escaped(name: &str) -> String {
    let mut out = String::new();
    for byte in name.bytes() {
        if byte.is_ascii_alphanumeric() || matches!(byte, b'-' | b'.' | b'_' | b'~') {
            out.push(byte.into());
        } else {
            let _ = write!(out, "%{byte:02X}");
        }
    }
    out
}

// -- the client -------------------------------------------------------------------------------

/// The requests to one PrusaLink. Several threads ask at once.
pub struct Client {
    place: Place,
    waits: Waits,
    /// The last challenge, and how often it was answered.
    challenge: Mutex<Option<(Challenge, u32)>>,
}

impl Client {
    pub fn new(place: Place, waits: Waits) -> Self {
        Self { place, waits, challenge: Mutex::default() }
    }

    fn signature(&self, asked: (&str, &str)) -> Option<String> {
        let mut held = self.challenge.lock().unwrap_or_else(PoisonError::into_inner);
        let (challenge, count) = held.as_mut()?;
        *count += 1;
        Some(challenge.sign(&self.place, asked, *count, &cnonce()))
    }

    /// Take a `401`'s challenge. False when it is not one a PrusaLink gives.
    fn take_challenge(&self, answered: &Answered) -> bool {
        let read = answered.challenge.as_deref().and_then(Challenge::read);
        let is_one = read.is_some();
        *self.challenge.lock().unwrap_or_else(PoisonError::into_inner) = read.map(|read| (read, 0));
        is_one
    }

    /// Ask, sign once more at a `401`, and give any other answer.
    pub fn ask(&self, method: &str, path: &str) -> Result<Answered, Broken> {
        let mut signed = self.signature((method, path));
        for _ in 0..2 {
            let answered = self.once(method, path, signed.as_deref(), None)?;
            if answered.status != 401 {
                return Ok(answered);
            }
            if !self.take_challenge(&answered) {
                return Err(Broken::before(not_prusalink(method, path, &answered)));
            }
            signed = self.signature((method, path));
        }
        Err(Broken::before(refused()))
    }

    /// Send a file. PrusaLink reads none of it before it answers a `401`, so it is signed by a new
    /// challenge, which a request without a signature brings.
    pub fn put(&self, path: &str, sends: &mut Sends) -> Result<Answered, Broken> {
        const FIRST: (&str, &str) = ("GET", "/api/version");
        let answered = self.once(FIRST.0, FIRST.1, None, None)?;
        if answered.status == 401 && !self.take_challenge(&answered) {
            return Err(Broken::before(not_prusalink(FIRST.0, FIRST.1, &answered)));
        }
        let signed = self.signature(("PUT", path));
        let answered = self.once("PUT", path, signed.as_deref(), Some(sends))?;
        if answered.status == 401 { Err(Broken::before(refused())) } else { Ok(answered) }
    }

    fn once(
        &self,
        method: &str,
        path: &str,
        signed: Option<&str>,
        sends: Option<&mut Sends>,
    ) -> Result<Answered, Broken> {
        let Place { host, ports, .. } = &self.place;
        let port = ports.status();
        let tcp = reach(host, port, &within(self.waits.connect_s)).map_err(Broken::before)?;
        // The oldest HTTP there is: the answer comes in one piece and its end is the connection's.
        let mut head = format!("{method} {path} HTTP/1.0\r\nHost: {host}");
        if port != 80 {
            let _ = write!(head, ":{port}");
        }
        let _ = write!(head, "\r\nUser-Agent: {USER_AGENT}\r\nAccept: application/json\r\n");
        if let Some(signed) = signed {
            let _ = write!(head, "Authorization: {signed}\r\n");
        }
        if let Some(sends) = &sends {
            // READ: with `application/octet-stream` PrusaLink 0.8.1 looks for the file where it is not yet.
            let _ = write!(
                head,
                "Content-Type: text/x.gcode\r\nContent-Length: {}\r\nOverwrite: ?1\r\n",
                sends.size
            );
        }
        head.push_str("\r\n");
        let quiet = each(self.waits.file_silence_s);
        let whole = within(self.waits.answer_s);
        let left: Left = if sends.is_some() { &quiet } else { &whole };
        send(&tcp, head.as_bytes(), left).map_err(Broken::after)?;
        let mut stopped = None;
        if let Some(sends) = sends
            && let Err(broken) = send_file(&tcp, sends, left)
        {
            if broken.cancelled {
                return Err(broken);
            }
            // PrusaLink answers and closes before the whole file came when it refuses it: its answer is
            // worth more than the end of the connection.
            stopped = Some(broken);
        }
        match answer(&tcp, left) {
            Ok(answered) => Ok(answered),
            Err(failure) => Err(stopped.unwrap_or_else(|| Broken::after(failure))),
        }
    }
}

fn refused() -> Failure {
    Failure::AccessCode("PrusaLink refused the username and the password".into())
}

pub fn not_prusalink(method: &str, path: &str, answered: &Answered) -> Failure {
    Failure::NotPrusaLink(format!("{method} {path} answered {}, not as PrusaLink does", answered.said()))
}

fn send(mut tcp: &TcpStream, mut bytes: &[u8], left: Left) -> io::Result<()> {
    while !bytes.is_empty() {
        tcp.set_write_timeout(Some(left()?))?;
        match tcp.write(bytes) {
            Ok(0) => return Err(ErrorKind::BrokenPipe.into()),
            Ok(count) => bytes = &bytes[count..],
            Err(error) if error.kind() == ErrorKind::Interrupted => {}
            Err(error) => return Err(error),
        }
    }
    Ok(())
}

fn send_file(tcp: &TcpStream, sends: &mut Sends, left: Left) -> Result<(), Broken> {
    let mut block = vec![0; BLOCK];
    let mut sent = 0;
    while sent < sends.size {
        if (sends.cancelled)() {
            let failure = Failure::TurnedDown("cancelled".into());
            return Err(Broken { failure, went: true, cancelled: true });
        }
        let most = usize::try_from(sends.size - sent).map_or(BLOCK, |left| left.min(BLOCK));
        let count = sends.file.read(&mut block[..most]).map_err(Broken::after)?;
        if count == 0 {
            return Err(Broken::after(io::Error::other("the file is shorter than it was")));
        }
        send(tcp, &block[..count], left).map_err(Broken::after)?;
        sent += count as u64;
        (sends.progress)(sent);
    }
    Ok(())
}

/// Read the answer to its end: the length it gives, or the end of the connection.
fn answer(mut tcp: &TcpStream, left: Left) -> Result<Answered, Failure> {
    let mut came = Vec::new();
    let mut piece = [0; 16 * 1024];
    loop {
        if let Some(whole) = read(&came, false)? {
            return Ok(whole);
        }
        tcp.set_read_timeout(Some(left()?))?;
        match tcp.read(&mut piece) {
            Ok(0) => {
                let ended =
                    || Failure::Io(io::Error::new(ErrorKind::ConnectionReset, "it closed without an answer"));
                return read(&came, true)?.ok_or_else(ended);
            }
            Ok(count) => came.extend_from_slice(&piece[..count]),
            Err(error) if error.kind() == ErrorKind::Interrupted => {}
            Err(error) => return Err(error.into()),
        }
        if came.len() > MOST_ANSWER {
            return Err(Failure::NotPrusaLink("its answer is far longer than any of PrusaLink's".into()));
        }
    }
}

/// The answer in what came so far, or None while it is not whole.
fn read(came: &[u8], ended: bool) -> Result<Option<Answered>, Failure> {
    let no_http = || Failure::NotPrusaLink("what answers there does not speak HTTP".into());
    if !came.starts_with(&b"HTTP/"[..came.len().min(5)]) {
        return Err(no_http());
    }
    let Some(end) = came.windows(4).position(|four| four == b"\r\n\r\n") else {
        return if ended && !came.is_empty() { Err(no_http()) } else { Ok(None) };
    };
    let head = String::from_utf8_lossy(&came[..end]);
    let mut lines = head.split("\r\n");
    let status = lines.next().and_then(|line| line.split(' ').nth(1)?.parse().ok()).ok_or_else(no_http)?;
    let header = |name: &str| {
        let own = |line: &str| {
            let (own, value) = line.split_once(':')?;
            own.eq_ignore_ascii_case(name).then(|| value.trim().to_owned())
        };
        head.split("\r\n").skip(1).find_map(own)
    };
    let body = &came[end + 4..];
    let length = header("content-length").and_then(|text| text.parse::<usize>().ok());
    let body = match length {
        _ if status == 204 => &[][..],
        Some(length) if body.len() >= length => &body[..length],
        Some(_) if ended => {
            return Err(Failure::Io(io::Error::new(ErrorKind::ConnectionReset, "its answer was cut short")));
        }
        None if ended => body,
        _ => return Ok(None),
    };
    let body = if body.is_empty() {
        Value::Null
    } else {
        serde_json::from_slice(body).unwrap_or_else(|_| String::from_utf8_lossy(body).into_owned().into())
    };
    Ok(Some(Answered { status, body, challenge: header("www-authenticate") }))
}

/// A failure's words, for a line and a report.
pub fn words(broken: &Broken) -> String {
    match &broken.failure {
        Failure::Io(error) => in_words(error),
        other => other.to_string(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn challenge(more: &str) -> Option<Challenge> {
        Challenge::read(&format!("Digest realm=\"Administrator\",{more}nonce=\"n0\",opaque=\"o, 1\""))
    }

    /// RFC 7616's own example, 3.9.1.
    const LOGIN: (&str, &str) = ("Mufasa", "Circle of Life");

    #[test]
    fn a_signature_is_the_one_of_the_standard() {
        let place = Place { username: Some(LOGIN.0.into()), access_code: LOGIN.1.into(), ..Place::default() };
        for (algorithm, response) in [
            ("MD5", "8ca523f5e9506fed4657c9700eebdbec"),
            // Worked out apart from this program by the standard's rule for `MD5-sess`, 3.4.2.
            ("MD5-sess", "e783283f46242139c486a698fec7211d"),
        ] {
            let given = format!(
                "Digest realm=\"http-auth@example.org\", qop=\"auth, auth-int\", algorithm={algorithm}, \
                 nonce=\"7ypf/xlj9XXwfDPEoM4URrv/xwf94BcCAzFZH4GiTo0v\", \
                 opaque=\"FQhe/qaU925kfnzjCev0ciny7QMkPqMAFRtzCUYo5tdS\""
            );
            let cnonce = "f2/wE4q74E6zIJEtWaHKaf5wv/H5QzzpXusqGemxURZJ";
            let signed = Challenge::read(&given).unwrap().sign(&place, ("GET", "/dir/index.html"), 1, cnonce);
            assert!(signed.contains(&format!("response=\"{response}\"")), "{signed}");
            assert!(!signed.contains(LOGIN.1));
        }
    }

    #[test]
    fn only_a_challenge_a_prusalink_gives_is_read() {
        let read = challenge("qop=\"auth\",algorithm=\"MD5-sess\",").unwrap();
        assert_eq!((read.opaque.as_deref(), read.qop), (Some("o, 1"), true));
        assert!(challenge("").is_some_and(|read| !read.qop && read.algorithm.is_none()));
        assert_eq!(challenge("algorithm=SHA-256,"), None);
        assert_eq!(challenge("qop=\"auth-int\","), None);
        assert_eq!(Challenge::read("Basic realm=\"x\""), None);
        assert_eq!(Challenge::read("Digest realm=\"x\""), None);
    }

    #[test]
    fn a_name_is_escaped_byte_by_byte() {
        assert_eq!(escaped("a b-é+1_~.gcode"), "a%20b-%C3%A9%2B1_~.gcode");
    }

    #[test]
    fn an_answer_is_read_however_it_ends() {
        let whole = |text: &str, ended| read(text.as_bytes(), ended);
        let with = "HTTP/1.0 409 Conflict\r\nContent-Length: 13\r\n\r\n{\"title\":\"x\"}";
        let answered = whole(with, false).unwrap().unwrap();
        assert_eq!((answered.status, answered.said()), (409, "409: x".into()));
        assert!(whole(&with[..with.len() - 1], false).unwrap().is_none());
        assert!(whole(&with[..with.len() - 1], true).is_err() && whole(&with[..30], true).is_err());
        let to_the_end = "HTTP/1.1 500 No\r\nx: y\r\n\r\nplain words\nmore";
        assert!(whole(to_the_end, false).unwrap().is_none());
        let answered = whole(to_the_end, true).unwrap().unwrap();
        assert_eq!(
            (answered.said(), &answered.body),
            ("500: plain words more".into(), &"plain words\nmore".into())
        );
        let of_the_built_in = "HTTP/1.1 507 No\r\n\r\n507: Insufficient Storage\n\nFailed to create file\n";
        assert_eq!(whole(of_the_built_in, true).unwrap().unwrap().said(), "507: Failed to create file");
        assert_eq!(whole("HTTP/1.0 204 No Content\r\n\r\n", false).unwrap().unwrap().body, Value::Null);
        assert!(whole("", true).unwrap().is_none() && whole("SSH-2.0-x\r\n", false).is_err());
    }
}
