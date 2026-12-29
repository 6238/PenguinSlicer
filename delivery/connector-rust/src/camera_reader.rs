//! One picture from a printer's camera (contracts/connector-relay.md, "A camera picture"): RTSP over
//! TLS on one connection, the video inside it, read until its first complete H.264 picture. No video
//! is decoded here: the page does that.
//!
//! `take` sends DESCRIBE, SETUP, PLAY and TEARDOWN and nothing else. The access code goes only to a
//! device whose certificate names the printer's serial number (`connections/secure.rs`).
//!
//! SEEN in the calibration run at the H2S, Wed 2026-12-23: port 322 with the path `/streaming/live/1`,
//! TLS 1.3, a certificate that names the serial number, the login by Digest, H.264 of 1680 x 1080 with the
//! video inside the same connection, and a key picture at once, 1.1 to 1.4 s after connecting began.
//! The video stopped 9 to 11 s after it began, the connection still open; one picture is long
//! taken by then. BELIEVED: a login by Basic, and every camera but the H2S's. The simulated camera
//! (../../simulator/camera.py) serves the same: change the two together.

use std::io::{self, ErrorKind};
use std::net::{Shutdown, TcpStream};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::{RecvTimeoutError, Sender, channel};
use std::sync::{Mutex, PoisonError};
use std::time::Duration;

use base64::prelude::{BASE64_STANDARD, Engine};
use md5::{Digest, Md5};
use regex_lite::Regex;

use crate::connections::secure::{Secure, Tls};
use crate::connections::{Failure, each, of_a_connection, reach};
use crate::faults::{carried, take as brought};
use crate::limits;
use crate::ports::{Clock, length};
use crate::printer_values::{CAMERA_FORMAT, CAMERA_LOGINS, MAX_PICTURE_BYTES, USER};

/// The most bytes of an answer that is not video, of one of its lines, and of its lines.
const MOST_BODY: usize = 1 << 20;
const MOST_LINE: usize = 8 * 1024;
const MOST_HEADERS: usize = 100;
/// What stands before each unit of a picture in the bytes handed on.
const START: [u8; 4] = [0, 0, 0, 1];
/// The kinds of an H.264 unit that a picture is made of.
const SLICE_OF_KEY_PICTURE: u8 = 5;
const SEQUENCE_SET: u8 = 7;
const PICTURE_SET: u8 = 8;

/// A picture that did not come: one of the contract's `failed` words, and a text that holds no
/// address, serial number or access code.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct NoPicture {
    pub reason: &'static str,
    pub detail: String,
}

fn no(reason: &'static str, detail: impl Into<String>) -> NoPicture {
    NoPicture { reason, detail: detail.into() }
}

/// Which camera, and how to log in there.
#[derive(Clone, Copy)]
pub struct Camera<'a> {
    pub host: &'a str,
    pub port: u16,
    pub path: &'a str,
    pub serial: &'a str,
    pub access_code: &'a str,
}

/// Ends a reading from another thread, whatever it waits for.
#[derive(Default)]
pub struct Cancel {
    asked: AtomicBool,
    tcp: Mutex<Option<TcpStream>>,
    connecting: Mutex<Option<Sender<Reached>>>,
}

type Reached = Option<Result<Result<TcpStream, Failure>, String>>;

impl Cancel {
    pub fn ask(&self) {
        self.asked.store(true, Ordering::SeqCst);
        if let Some(connecting) = &*self.connecting.lock().unwrap_or_else(PoisonError::into_inner) {
            let _ = connecting.send(None);
        }
        if let Some(tcp) = &*self.tcp.lock().unwrap_or_else(PoisonError::into_inner) {
            let _ = tcp.shutdown(Shutdown::Both);
        }
    }

    pub fn asked(&self) -> bool {
        self.asked.load(Ordering::SeqCst)
    }

    fn look(&self) -> Result<(), NoPicture> {
        if self.asked() { Err(no("stopped", "the reading was ended")) } else { Ok(()) }
    }
}

/// The time the whole picture has, however slowly it comes.
struct Limit<'a> {
    clock: &'a dyn Clock,
    end: f64,
    cancel: &'a Cancel,
}

impl Limit<'_> {
    /// Looked at before each arrival is waited for, so a camera that sends a little at a time
    /// gains nothing by it.
    fn left(&self, reason: &'static str) -> Result<Duration, NoPicture> {
        let left = length(self.end - self.clock.now());
        self.cancel.look()?;
        match (left.is_zero(), reason) {
            (false, _) => Ok(left),
            (true, "no_picture") => Err(no(reason, "no complete picture in time")),
            (true, _) => Err(no(reason, "no connection in time")),
        }
    }

    /// The same for a wait of a connection's.
    fn wait(&self) -> io::Result<Duration> {
        self.left("no_picture").map_err(|_| ErrorKind::TimedOut.into())
    }
}

/// The picture, and the moment on `clock` that its first byte came. `wait_s` is the most the whole may
/// take, from the connection's beginning.
pub fn take(
    camera: &Camera,
    clock: &dyn Clock,
    wait_s: f64,
    cancel: &Cancel,
) -> Result<(Vec<u8>, f64), NoPicture> {
    let limit = Limit { clock, end: clock.now() + limits::seconds(wait_s), cancel };
    let secure = connect(camera, &limit)?;
    let host = if camera.host.contains(':') { format!("[{}]", camera.host) } else { camera.host.to_owned() };
    let address = format!("rtsps://{host}:{}{}", camera.port, camera.path);
    let mut reading = Reading {
        access_code: camera.access_code,
        limit,
        secure,
        base: address.clone(),
        address,
        came: Vec::new(),
        sent: 0,
        session: None,
        login: None,
        sets: [None, None],
    };
    let picture = reading.start_video().and_then(|()| reading.first_picture());
    reading.end();
    picture
}

/// The connector's words for a failure, or its kind and number: never its own text, which may hold
/// an address.
fn words(failure: &Failure) -> String {
    match failure {
        Failure::Io(error) => match (of_a_connection(error), error.raw_os_error()) {
            (Some(said), _) => said.into(),
            (None, Some(number)) => format!("{:?} {number}", error.kind()),
            (None, None) => format!("{:?}", error.kind()),
        },
        Failure::Name(_) => "the address leads nowhere".into(),
        Failure::Tls(why) => why.clone(),
        _ => "the connection failed".into(),
    }
}

fn connect(camera: &Camera, limit: &Limit) -> Result<Secure, NoPicture> {
    let host = camera.host.to_owned();
    let (port, left) = (camera.port, limit.left("not_reached")?.as_secs_f64());
    let tcp = reached(limit, move || reach(&host, port, &each(left)))?;
    // A second hold on the connection, for `Cancel`.
    let own = tcp.try_clone().map_err(|error| no("not_reached", words(&error.into())))?;
    *limit.cancel.tcp.lock().unwrap_or_else(PoisonError::into_inner) = Some(own);
    limit.cancel.look()?;
    let wait = || limit.wait();
    Tls::default().secure(tcp, camera.host, camera.serial, &wait).map_err(|failure| {
        if let Err(stopped) = limit.cancel.look() {
            return stopped;
        }
        match &failure {
            Failure::OtherSerial(_) => {
                no("other_serial", "the camera's certificate does not name the printer's serial number")
            }
            Failure::Io(error) if matches!(error.kind(), ErrorKind::TimedOut | ErrorKind::WouldBlock) => {
                no("not_reached", "no secure connection in time")
            }
            other => no("camera_off", format!("the connection ended before it was secure: {}", words(other))),
        }
    })
}

/// The plain connection. It is made on a thread of its own, since nothing ends the system's wait
/// for one, and `Cancel` must end this one's.
fn reached(
    limit: &Limit,
    reach: impl FnOnce() -> Result<TcpStream, Failure> + Send + 'static,
) -> Result<TcpStream, NoPicture> {
    let (tell, told) = channel();
    *limit.cancel.connecting.lock().unwrap_or_else(PoisonError::into_inner) = Some(tell.clone());
    // `Cancel` asked before there was anyone to tell.
    limit.cancel.look()?;
    let connecting = std::thread::Builder::new().name("camera-connecting".into());
    let started = connecting.spawn(move || {
        let _ = tell.send(Some(carried(reach)));
    });
    started.map_err(|error| no("not_reached", words(&error.into())))?;
    let answer = told.recv_timeout(limit.left("not_reached")?);
    limit.cancel.look()?;
    match answer.map(|answer| answer.map(brought)) {
        Ok(Some(Ok(tcp))) => Ok(tcp),
        Ok(Some(Err(Failure::Io(error)))) if error.kind() == ErrorKind::ConnectionRefused => {
            Err(no("camera_off", "the printer refused the connection"))
        }
        Ok(Some(Err(failure))) => Err(no("not_reached", words(&failure))),
        Ok(None) | Err(RecvTimeoutError::Timeout | RecvTimeoutError::Disconnected) => {
            Err(no("not_reached", "no connection in time"))
        }
    }
}

/// The login in the form the camera asked for.
enum Login {
    Basic,
    Digest { realm: String, nonce: String },
}

struct Reading<'a> {
    access_code: &'a str,
    limit: Limit<'a>,
    secure: Secure,
    address: String,
    base: String,
    /// Arrived and not yet read.
    came: Vec<u8>,
    sent: u32,
    session: Option<String>,
    login: Option<Login>,
    /// The newest sequence set and picture set.
    sets: [Option<Vec<u8>>; 2],
}

/// An answer's number, its headers and its body.
type Answer = (u16, Vec<(String, String)>, String);

fn header<'h>(headers: &'h [(String, String)], name: &str) -> Option<&'h str> {
    headers.iter().find(|(own, _)| own == name).map(|(_, value)| value.as_str())
}

impl Reading<'_> {
    fn end(&self) {
        if self.session.is_some() && self.limit.cancel.look().is_ok() {
            let mut request = format!("TEARDOWN {} RTSP/1.0\r\nCSeq: {}\r\n", self.base, self.sent + 1);
            request += &self.credentials("TEARDOWN", &self.base);
            let _ = self.secure.send((request + "\r\n").as_bytes(), &each(1.0));
        }
        self.secure.end();
        self.limit.cancel.tcp.lock().unwrap_or_else(PoisonError::into_inner).take();
    }

    // -- its answers ------------------------------------------------------------------------

    fn read(&mut self, count: usize) -> Result<Vec<u8>, NoPicture> {
        while self.came.len() < count {
            self.limit.left("no_picture")?;
            let wait = || self.limit.wait();
            match self.secure.receive(Some(&wait)) {
                Ok(more) if more.is_empty() => {
                    self.limit.left("no_picture")?;
                    return Err(no("no_picture", "the camera ended the connection"));
                }
                Ok(more) => self.came.extend(more),
                Err(error) => {
                    self.limit.left("no_picture")?;
                    return Err(no(
                        "no_picture",
                        match error.kind() {
                            ErrorKind::TimedOut => "the camera sent nothing more".into(),
                            ErrorKind::UnexpectedEof => "the camera ended the connection".into(),
                            _ => words(&error.into()),
                        },
                    ));
                }
            }
        }
        Ok(self.came.drain(..count).collect())
    }

    fn line(&mut self) -> Result<String, NoPicture> {
        let mut line = Vec::new();
        while !line.ends_with(b"\n") {
            line.extend(self.read(1)?);
            if line.len() > MOST_LINE {
                return Err(no("no_picture", "the camera sent a line with no end"));
            }
        }
        Ok(String::from_utf8_lossy(&line).trim().to_owned())
    }

    /// The channel and the packet after a `$`.
    fn packet(&mut self) -> Result<(u8, Vec<u8>), NoPicture> {
        let head = self.read(3)?;
        let packet = self.read(usize::from(u16::from_be_bytes([head[1], head[2]])))?;
        Ok((head[0], packet))
    }

    /// The next answer, any video before it passed over.
    fn answer(&mut self) -> Result<Answer, NoPicture> {
        let mut first = self.read(1)?;
        while first == b"$" {
            self.packet()?;
            first = self.read(1)?;
        }
        let line = String::from_utf8_lossy(&first).into_owned() + &self.line()?;
        let mut parts = line.split_whitespace();
        let status = match (parts.next(), parts.next().map(str::parse)) {
            (Some(form), Some(Ok(status))) if form.starts_with("RTSP/") => status,
            _ => return Err(no("no_picture", "the camera answered something other than RTSP")),
        };
        let mut headers = Vec::new();
        loop {
            let line = self.line()?;
            if line.is_empty() {
                break;
            }
            let (name, value) = line.split_once(':').unwrap_or((&line, ""));
            headers.push((name.trim().to_lowercase(), value.trim().to_owned()));
            if headers.len() > MOST_HEADERS {
                return Err(no("no_picture", "the camera sent an answer with no end"));
            }
        }
        let size = header(&headers, "content-length").unwrap_or("0").parse().ok();
        let size = size.filter(|size| *size <= MOST_BODY);
        let size = size.ok_or_else(|| no("no_picture", "the camera sent an answer of an impossible size"))?;
        let body = String::from_utf8_lossy(&self.read(size)?).into_owned();
        Ok((status, headers, body))
    }

    /// The lines of a request that say who asks, and in which session.
    fn credentials(&self, method: &str, address: &str) -> String {
        let session = self.session.as_ref().map(|session| format!("Session: {session}\r\n"));
        let login = self.login.as_ref().map(|login| match login {
            Login::Basic => {
                let both = BASE64_STANDARD.encode(format!("{USER}:{}", self.access_code));
                format!("Authorization: Basic {both}\r\n")
            }
            Login::Digest { realm, nonce } => {
                let who = md5(&format!("{USER}:{realm}:{}", self.access_code));
                let what = md5(&format!("{method}:{address}"));
                let proof = md5(&format!("{who}:{nonce}:{what}"));
                format!(
                    "Authorization: Digest username=\"{USER}\", realm=\"{realm}\", nonce=\"{nonce}\", \
                     uri=\"{address}\", response=\"{proof}\"\r\n"
                )
            }
        });
        session.unwrap_or_default() + &login.unwrap_or_default()
    }

    fn send(&mut self, method: &str, address: &str, more: &str) -> Result<(), NoPicture> {
        self.sent += 1;
        let request = format!(
            "{method} {address} RTSP/1.0\r\nCSeq: {}\r\n{more}\r\n{}\r\n",
            self.sent,
            self.credentials(method, address)
        );
        let sent = self.secure.send(request.as_bytes(), &|| self.limit.wait());
        sent.map_err(|unsent| match self.limit.left("no_picture") {
            Err(over) => over,
            Ok(_) => no("no_picture", words(&io::Error::from(unsent).into())),
        })
    }

    /// The headers and the body of the camera's yes to one request, logging in when it asks.
    fn ask(
        &mut self,
        method: &str,
        address: &str,
        more: &str,
    ) -> Result<(Vec<(String, String)>, String), NoPicture> {
        self.limit.left("no_picture")?;
        self.send(method, address, more)?;
        let (mut status, mut headers, mut body) = self.answer()?;
        if status == 401 && self.login.is_none() {
            self.login = login(&headers);
            if self.login.is_some() {
                self.send(method, address, more)?;
                (status, headers, body) = self.answer()?;
            }
        }
        match status {
            200 => {}
            401 | 403 => return Err(no("login_refused", format!("the camera answered {status}"))),
            _ => return Err(no("no_picture", format!("the camera answered {status} to {method}"))),
        }
        if let Some(session) = header(&headers, "session") {
            self.session = Some(session.split(';').next().unwrap_or_default().to_owned());
        }
        Ok((headers, body))
    }

    // -- the video --------------------------------------------------------------------------

    fn start_video(&mut self) -> Result<(), NoPicture> {
        let address = self.address.clone();
        let (headers, about) = self.ask("DESCRIBE", &address, "Accept: application/sdp")?;
        if let Some(base) = header(&headers, "content-base") {
            self.base = base.trim_end_matches('/').to_owned();
        }
        let video = video_of(&about).ok_or_else(|| no("unknown_format", "the camera offers no video"))?;
        let coding = video.iter().filter(|line| line.starts_with("a=rtpmap"));
        let coding = coding.filter_map(|line| line.split_once(' ')).map(|(_, coding)| coding.trim()).next();
        let coding = coding.unwrap_or("nothing");
        if !coding.split('/').next().is_some_and(|name| name.eq_ignore_ascii_case(CAMERA_FORMAT)) {
            let shown: String = coding.chars().take(40).collect();
            return Err(no("unknown_format", format!("the camera sends {shown}")));
        }
        const SETS: &str = "sprop-parameter-sets=";
        for line in &video {
            let Some((_, sets)) = line.split_once(SETS) else { continue };
            let sets = sets.split([';', ' ']).next().unwrap_or_default();
            for set in sets.split(',') {
                if let Ok(set) = BASE64_STANDARD.decode(set) {
                    self.keep_set(&set);
                }
            }
        }
        let control = video.iter().find_map(|line| line.strip_prefix("a=control:")).unwrap_or_default();
        let track = match control {
            "" => self.base.clone(),
            whole if whole.contains("://") => whole.to_owned(),
            part => format!("{}/{part}", self.base),
        };
        self.ask("SETUP", &track, "Transport: RTP/AVP/TCP;unicast;interleaved=0-1")?;
        let base = self.base.clone();
        self.ask("PLAY", &base, "Range: npt=0.000-")?;
        Ok(())
    }

    fn keep_set(&mut self, unit: &[u8]) {
        match kind(unit) {
            Some(SEQUENCE_SET) => self.sets[0] = Some(unit.to_vec()),
            Some(PICTURE_SET) => self.sets[1] = Some(unit.to_vec()),
            _ => {}
        }
    }

    /// The first complete key picture, and when its first byte came. The pictures before it hold
    /// only changes, which show nothing alone.
    fn first_picture(&mut self) -> Result<(Vec<u8>, f64), NoPicture> {
        let mut units: Vec<Vec<u8>> = Vec::new();
        let mut part: Option<Vec<u8>> = None;
        let (mut began, mut size) = (None, 0);
        loop {
            if self.read(1)? != b"$" {
                // An answer among the video: passed over.
                while !self.line()?.is_empty() {}
                continue;
            }
            let came = self.limit.clock.now();
            let (channel, packet) = self.packet()?;
            let data = if channel == 0 { payload(&packet) } else { &[] };
            let Some(kind) = kind(data) else { continue };
            let first_byte = *began.get_or_insert(came);
            size += data.len();
            if size > MAX_PICTURE_BYTES {
                return Err(no("too_large", format!("a picture of over {MAX_PICTURE_BYTES} bytes")));
            }
            match kind {
                // Several units in one packet.
                24 => units.extend(units_of(data)),
                // One unit in several packets: the second byte marks the first and the last.
                28 if data.len() > 2 => {
                    if data[1] & 0x80 != 0 {
                        part = Some(vec![data[0] & 0xe0 | data[1] & 31]);
                    }
                    if let Some(so_far) = &mut part {
                        so_far.extend_from_slice(&data[2..]);
                        if data[1] & 0x40 != 0 {
                            units.extend(part.take());
                        }
                    }
                }
                1..=23 => units.push(data.to_vec()),
                _ => {}
            }
            // The picture's last packet.
            if packet[1] & 0x80 != 0 {
                if let Some(picture) = self.complete(&units)? {
                    return Ok((picture, first_byte));
                }
                (units, part, began, size) = (Vec::new(), None, None, 0);
            }
        }
    }

    /// The key picture these units make, its two sets first. None for another picture, or one joined
    /// part way: that lacks its first slice, whose first bit after the unit's head says that it
    /// begins at the picture's corner.
    fn complete(&mut self, units: &[Vec<u8>]) -> Result<Option<Vec<u8>>, NoPicture> {
        units.iter().for_each(|unit| self.keep_set(unit));
        let slices = || units.iter().filter(|unit| kind(unit) == Some(SLICE_OF_KEY_PICTURE));
        let whole = slices().next().and_then(|first| first.get(1)).is_some_and(|byte| byte & 0x80 != 0);
        let ([Some(sequence), Some(picture)], true) = (&self.sets, whole) else { return Ok(None) };
        let all: Vec<u8> = [sequence, picture]
            .into_iter()
            .chain(slices())
            .flat_map(|unit| [&START[..], unit].concat())
            .collect();
        if all.len() > MAX_PICTURE_BYTES {
            return Err(no("too_large", format!("a picture of {} bytes", all.len())));
        }
        Ok(Some(all))
    }
}

/// The login a camera asks for: the first of `CAMERA_LOGINS` that it offers.
fn login(headers: &[(String, String)]) -> Option<Login> {
    let offers = || headers.iter().filter(|(name, _)| name == "www-authenticate").map(|(_, offer)| offer);
    let scheme_of = |offer: &str| offer.split_whitespace().next().unwrap_or_default().to_owned();
    CAMERA_LOGINS.into_iter().find_map(|scheme| {
        let offer = offers().find(|offer| scheme_of(offer).eq_ignore_ascii_case(scheme))?;
        if scheme == "Basic" {
            return Some(Login::Basic);
        }
        let given = Regex::new(r#"(\w+)="([^"]*)""#).expect("a pattern");
        let value = |name: &str| {
            let found = given.captures_iter(offer).find(|found| found[1].eq_ignore_ascii_case(name));
            found.map(|found| found[2].to_owned()).unwrap_or_default()
        };
        Some(Login::Digest { realm: value("realm"), nonce: value("nonce") })
    })
}

/// The lines of a description's video part.
fn video_of(about: &str) -> Option<Vec<&str>> {
    let mut lines = about.lines().map(str::trim).skip_while(|line| !line.starts_with("m=video"));
    let first = lines.next()?;
    Some(std::iter::once(first).chain(lines.take_while(|line| !line.starts_with("m="))).collect())
}

/// The kind of an H.264 unit.
fn kind(unit: &[u8]) -> Option<u8> {
    unit.first().map(|byte| byte & 31)
}

/// What an RTP packet carries, less its head, its extension and its padding: nothing when it
/// claims more than it has.
fn payload(packet: &[u8]) -> &[u8] {
    let inner = || {
        let mut start = 12 + 4 * usize::from(packet.first()? & 15);
        if packet[0] & 16 != 0 {
            let length = packet.get(start + 2..start + 4)?;
            start += 4 + 4 * usize::from(u16::from_be_bytes([length[0], length[1]]));
        }
        let padding = if packet[0] & 32 != 0 { usize::from(*packet.last()?) } else { 0 };
        packet.get(start..packet.len().checked_sub(padding)?)
    };
    inner().unwrap_or_default()
}

fn units_of(data: &[u8]) -> Vec<Vec<u8>> {
    let (mut units, mut rest) = (Vec::new(), &data[1..]);
    while rest.len() > 2 {
        let length = usize::from(u16::from_be_bytes([rest[0], rest[1]]));
        let end = rest.len().min(2 + length);
        units.push(rest[2..end].to_vec());
        rest = &rest[end..];
    }
    units
}

fn md5(text: &str) -> String {
    Md5::digest(text.as_bytes()).iter().map(|byte| format!("{byte:02x}")).collect()
}

#[cfg(test)]
mod tests {
    use std::sync::Arc;

    use super::*;
    use crate::fakes::FakeClock;

    #[test]
    fn hostile_bytes_are_never_read_past() {
        let long = [&b"\x9f\xff"[..], &[0xff; 30]].concat();
        let padded = [&b"\xa0"[..], &[0; 12], &[0xff]].concat();
        for packet in [&b""[..], &[0x80; 5], &[0xbf; 14], &long, &padded] {
            assert!(payload(packet).is_empty());
        }
        assert_eq!(payload(&[&[0x80][..], &[0; 11], b"unit"].concat()), b"unit");
        assert_eq!(units_of(b"\x18\xff\xff\x01"), [b"\x01"]);
        assert_eq!(units_of(b"\x18\x00\x02ab\x00\x01c"), [&b"ab"[..], b"c"]);
        assert!(units_of(b"\x18").is_empty());
    }

    #[test]
    fn digest_is_taken_before_basic_and_another_scheme_is_none() {
        let offered = |offers: &[&str]| {
            let headers: Vec<_> =
                offers.iter().map(|offer| ("www-authenticate".to_owned(), (*offer).to_owned())).collect();
            login(&headers)
        };
        match offered(&["Basic realm=\"b\"", "digest Realm=\"r\", nonce=\"n\""]) {
            Some(Login::Digest { realm, nonce }) => assert_eq!([realm, nonce], ["r", "n"]),
            _ => panic!("not by Digest"),
        }
        assert!(matches!(offered(&["Basic realm=\"b\""]), Some(Login::Basic)));
        // The access code goes in no form that was not asked for.
        assert!(offered(&["Bearer"]).is_none() && offered(&[]).is_none());
    }

    #[test]
    fn a_failures_words_hold_no_address() {
        let error = io::Error::new(ErrorKind::HostUnreachable, "no route to 192.0.2.1");
        assert_eq!(words(&error.into()), "no route to the address");
        let error = io::Error::new(ErrorKind::InvalidData, "192.0.2.1 sent it");
        assert_eq!(words(&error.into()), "InvalidData");
        assert!(!words(&Failure::Name("192.0.2.1 leads nowhere".into())).contains("192"));
    }

    /// A connection nobody answers: the system says nothing until the test ends.
    fn unanswered(wait_s: f64, cancel: Arc<Cancel>) -> NoPicture {
        let (let_go, held) = channel::<()>();
        let clock = FakeClock::new();
        let limit = Limit { clock: &*clock, end: clock.now() + wait_s, cancel: &cancel };
        let reach = move || {
            let _ = held.recv();
            Err(Failure::Name("late".into()))
        };
        let ended = reached(&limit, reach).map(|_| ()).unwrap_err();
        drop(let_go);
        ended
    }

    #[test]
    fn a_connection_nobody_answers_ends_at_the_limit() {
        assert_eq!(unanswered(0.01, Arc::default()).reason, "not_reached");
    }

    #[test]
    fn a_stop_ends_the_wait_for_a_connection() {
        let cancel = Arc::new(Cancel::default());
        let asks = cancel.clone();
        // An hour: only the stop can end it, before the wait begins or in it.
        let waits = std::thread::spawn(move || unanswered(3600.0, cancel));
        asks.ask();
        assert_eq!(waits.join().unwrap().reason, "stopped");
    }
}
