//! The status port, MQTT 3.1.1 over TLS: one topic heard, and messages sent on another. A small
//! client of our own, since the usual ones send a message again after a new connection, and a
//! command to a printer must never go twice.

use std::collections::BTreeMap;
use std::io::{self, ErrorKind};
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError};
use std::time::{Duration, Instant};

use super::secure::{Secure, Tls, Unsent};
use super::{Failure, Heard, Left, Waits, in_words, reach, within};
use crate::limits::limit;
use crate::ports::{ConnectReason, Place, PortName, PrinterEvent, Sent, Stop};
use crate::printer_values as values;

/// Far more than a printer sends: an H2S's whole report is about 14 kB (SEEN).
const MOST_BYTES: usize = 4 << 20;
/// The number of our one SUBSCRIBE. Messages are numbered after it.
const SUBSCRIPTION: u16 = 1;

// -- packets ----------------------------------------------------------------------------------

const CONNACK: u8 = 2;
const PUBLISH: u8 = 3;
const PUBACK: u8 = 4;

struct Packet {
    kind: u8,
    flags: u8,
    body: Vec<u8>,
}

/// `kind` and its flags in one byte, as a packet begins.
fn packet(first: u8, parts: &[&[u8]]) -> Vec<u8> {
    let mut left: usize = parts.iter().map(|part| part.len()).sum();
    let mut made = vec![first];
    loop {
        let more = left >= 128;
        made.push((left % 128) as u8 | if more { 128 } else { 0 });
        left /= 128;
        if !more {
            break;
        }
    }
    parts.iter().for_each(|part| made.extend_from_slice(part));
    made
}

/// A text with its length before it.
fn text(text: &str) -> Vec<u8> {
    let length = u16::try_from(text.len()).expect("a topic, a user or an access code is short");
    [&length.to_be_bytes(), text.as_bytes()].concat()
}

/// The login: with no name of the client's own, and nothing kept from an earlier connection.
fn login(access_code: &str) -> Vec<u8> {
    const VERSION: u8 = 4;
    const USER_PASSWORD_AND_CLEAN: u8 = 0b1100_0010;
    let about = [&[VERSION, USER_PASSWORD_AND_CLEAN][..], &values::KEEP_ALIVE_S.to_be_bytes()].concat();
    packet(0x10, &[&text("MQTT"), &about, &text(""), &text(values::USER), &text(access_code)])
}

/// The first packet of `came`, taken out of it. None while it is not whole.
fn take(came: &mut Vec<u8>) -> io::Result<Option<Packet>> {
    let wrong = |what: &str| io::Error::new(ErrorKind::InvalidData, format!("the printer sent {what}"));
    let (mut length, mut at) = (0, 1);
    loop {
        let Some(byte) = came.get(at) else { return Ok(None) };
        length |= usize::from(byte & 127) << (7 * (at - 1));
        at += 1;
        if byte & 128 == 0 {
            break;
        }
        if at > 4 {
            return Err(wrong("something other than MQTT"));
        }
    }
    if length > MOST_BYTES {
        return Err(wrong("a message of an impossible size"));
    }
    if came.len() < at + length {
        return Ok(None);
    }
    let first = came[0];
    let body = came[at..at + length].to_vec();
    came.drain(..at + length);
    Ok(Some(Packet { kind: first >> 4, flags: first & 15, body }))
}

/// A PUBLISH as its topic, its number when it wants an answer, and its message.
fn published(packet: &Packet) -> Option<(&[u8], Option<u16>, &[u8])> {
    let two = |at: usize| Some(u16::from_be_bytes(packet.body.get(at..at + 2)?.try_into().ok()?));
    let mut at = 2 + usize::from(two(0)?);
    let topic = packet.body.get(2..at)?;
    let mut number = None;
    if packet.flags & 0b110 != 0 {
        number = Some(two(at)?);
        at += 2;
    }
    Some((topic, number, packet.body.get(at..)?))
}

/// What a printer's code for a refused login says, in MQTT's words.
fn refusal(code: u8) -> Failure {
    let words = match code {
        1 => "Unsupported protocol version".into(),
        2 => "Client identifier not valid".into(),
        3 => "Server unavailable".into(),
        4 | 134 => "Bad user name or password".into(),
        5 | 135 => "Not authorized".into(),
        other => format!("code {other}"),
    };
    if values::ACCESS_REFUSED.contains(&code) {
        Failure::AccessCode(words)
    } else {
        Failure::TurnedDown(words)
    }
}

// -- a silent printer ------------------------------------------------------------------------

#[derive(Debug, PartialEq)]
enum Look {
    After(Duration),
    Ask,
    Silent,
}

/// What is to be done now about a printer last sent something and last `heard` at these moments, and
/// `asked` whether it is there. Anything heard since is an answer.
fn next_look(
    asked: &mut Option<Instant>,
    (sent, heard): (Instant, Instant),
    every: Duration,
    now: Instant,
) -> Look {
    if asked.is_some_and(|at| heard > at) {
        *asked = None;
    }
    let left = (asked.unwrap_or(sent.min(heard)) + every).saturating_duration_since(now);
    match (left.is_zero(), &asked) {
        (false, _) => Look::After(left),
        (true, None) => Look::Ask,
        (true, Some(_)) => Look::Silent,
    }
}

// -- one connection ---------------------------------------------------------------------------

/// A logged-in connection. One thread hears, and any may send.
pub struct Session {
    secure: Secure,
    publish_s: f64,
    taken_s: f64,
    came: Mutex<Vec<u8>>,
    talk: Mutex<Talk>,
    answered: Condvar,
}

struct Talk {
    number: u16,
    /// The numbered messages sent and waited for, and whether each was answered.
    waited: BTreeMap<u16, bool>,
    over: Option<String>,
    last_sent: Instant,
    last_heard: Instant,
}

impl Session {
    /// Log in on a connection that passed the serial check.
    pub fn log_in(secure: Secure, access_code: &str, waits: &Waits) -> Result<Self, Failure> {
        let now = Instant::now();
        let talk = Talk {
            number: SUBSCRIPTION,
            waited: BTreeMap::new(),
            over: None,
            last_sent: now,
            last_heard: now,
        };
        let session = Self {
            secure,
            publish_s: waits.publish_s,
            taken_s: waits.taken_s,
            came: Mutex::default(),
            talk: Mutex::new(talk),
            answered: Condvar::new(),
        };
        let left = within(waits.login_s);
        let sent = session.secure.send(&login(access_code), &left).map_err(io::Error::from);
        let answer = sent.and_then(|()| session.next(Some(&left))).map_err(|error| match error.kind() {
            ErrorKind::TimedOut => io::Error::new(error.kind(), "the printer did not answer the login"),
            _ => error,
        })?;
        match (answer.kind, &answer.body[..]) {
            (CONNACK, [_, 0]) => Ok(session),
            (CONNACK, [_, code]) => Err(refusal(*code)),
            _ => Err(Failure::TurnedDown("something other than an answer to it".into())),
        }
    }

    fn talk(&self) -> MutexGuard<'_, Talk> {
        self.talk.lock().unwrap_or_else(PoisonError::into_inner)
    }

    fn next(&self, left: Option<Left>) -> io::Result<Packet> {
        let mut came = self.came.lock().unwrap_or_else(PoisonError::into_inner);
        loop {
            if let Some(packet) = take(&mut came)? {
                self.talk().last_heard = Instant::now();
                return Ok(packet);
            }
            let more = self.secure.receive(left)?;
            if more.is_empty() {
                return Err(io::Error::new(ErrorKind::UnexpectedEof, "the printer ended the connection"));
            }
            came.extend_from_slice(&more);
        }
    }

    /// Hear `topic` from now on.
    pub fn subscribe(&self, topic: &str) -> io::Result<()> {
        let packet = packet(0x82, &[&SUBSCRIPTION.to_be_bytes(), &text(topic), &[0]]);
        Ok(self.secure.send(&packet, &within(self.publish_s))?)
    }

    /// The next message of `topic`. Other packets are seen to on the way.
    pub fn message(&self, topic: &str, left: Option<Left>) -> io::Result<Vec<u8>> {
        loop {
            let packet = self.next(left)?;
            match packet.kind {
                PUBLISH => {
                    let (from, number, message) = published(&packet).ok_or_else(|| {
                        io::Error::new(ErrorKind::InvalidData, "the printer sent a message cut short")
                    })?;
                    if let Some(number) = number {
                        let answer = self::packet(PUBACK << 4, &[&number.to_be_bytes()]);
                        self.secure.send(&answer, &within(self.publish_s))?;
                    }
                    if from == topic.as_bytes() {
                        return Ok(message.to_vec());
                    }
                }
                PUBACK => {
                    if let [one, two] = packet.body[..]
                        && let Some(answered) = self.talk().waited.get_mut(&u16::from_be_bytes([one, two]))
                    {
                        *answered = true;
                        self.answered.notify_all();
                    }
                }
                _ => {}
            }
        }
    }

    /// Send one message, once. At quality of service 0 it has left when the system took it, and
    /// at 1 when the printer has answered that it has it.
    pub fn publish(&self, topic: &str, message: &str, quality: u8) -> Sent {
        let end = Instant::now() + limit(self.taken_s);
        let mut number = None;
        {
            let mut talk = self.talk();
            if talk.over.is_some() {
                return Sent::No;
            }
            if quality > 0 {
                talk.number = talk.number.checked_add(1).unwrap_or(SUBSCRIPTION + 1);
                number = Some(talk.number);
                let own = talk.number;
                talk.waited.insert(own, false);
            }
        }
        let numbered = number.map(u16::to_be_bytes);
        let numbered = numbered.as_ref().map_or(&[][..], |number| number);
        let packet =
            packet(PUBLISH << 4 | u8::from(quality > 0) << 1, &[&text(topic), numbered, message.as_bytes()]);
        let sent = self.secure.send(&packet, &within(self.publish_s));
        let mut talk = self.talk();
        talk.last_sent = Instant::now();
        let outcome = match (sent, number) {
            (Err(Unsent::Nothing), _) => Sent::No,
            (Err(Unsent::Perhaps(error)), _) => Sent::MayHaveLeft(in_words(&error)),
            (Ok(()), None) => Sent::Left,
            (Ok(()), Some(number)) => {
                let waits = |talk: &mut Talk| talk.waited.get(&number) == Some(&false) && talk.over.is_none();
                let left = end.saturating_duration_since(Instant::now());
                talk = self
                    .answered
                    .wait_timeout_while(talk, left, waits)
                    .unwrap_or_else(PoisonError::into_inner)
                    .0;
                match (talk.waited.get(&number), &talk.over) {
                    (Some(true), _) => Sent::Left,
                    (_, Some(why)) => Sent::MayHaveLeft(why.clone()),
                    _ => Sent::MayHaveLeft("the printer did not answer that it has the message".into()),
                }
            }
        };
        if let Some(number) = number {
            talk.waited.remove(&number);
        }
        outcome
    }

    /// The connection is over, for this reason if it is the first.
    fn over(&self, why: String) -> String {
        // Said before it is ended, or the reader's own error would be the reason.
        let first = self.talk().over.get_or_insert(why).clone();
        self.answered.notify_all();
        self.secure.end();
        first
    }

    /// Say goodbye and end the connection.
    pub fn end(&self) {
        // One who sends may hold the connection: it is not waited for longer than a send may take.
        let _ = self.secure.send(&packet(0xe0, &[]), &within(self.publish_s));
        self.over("the connection was ended".into());
    }

    /// Ask a silent printer whether it is there, until the connection is over. A printer also
    /// ends a connection on which it hears nothing for so long.
    fn keep_alive(&self, every: Duration) {
        let mut asked = None;
        loop {
            let talk = self.talk();
            match next_look(&mut asked, (talk.last_sent, talk.last_heard), every, Instant::now()) {
                Look::After(left) => {
                    let waited = self.answered.wait_timeout_while(talk, left, |talk| talk.over.is_none());
                    if waited.unwrap_or_else(PoisonError::into_inner).0.over.is_some() {
                        return;
                    }
                    continue;
                }
                Look::Silent => {
                    drop(talk);
                    self.over("the printer went silent".into());
                    return;
                }
                Look::Ask => drop(talk),
            }
            // Before it is sent, or the answer could come first.
            let now = Instant::now();
            asked = Some(now);
            if self.secure.send(&packet(0xc0, &[]), &within(self.publish_s)).is_err() {
                self.over("the printer took nothing more".into());
                return;
            }
            self.talk().last_sent = now;
        }
    }
}

// -- a printer's connection, kept up ----------------------------------------------------------

/// Why a connection ended that a panic ended.
const FAULT: &str = "a fault in the printer connector";

/// The seconds before the next try, after a wait of `last`.
fn next(last: Option<u64>) -> u64 {
    last.map_or(values::FIRST_RECONNECT_S, |last| (last * 2).min(values::MOST_RECONNECT_S))
}

/// The connection to one printer's status port, made again after each failure and each loss
/// until it is closed.
pub struct StatusPort {
    place: Place,
    waits: Waits,
    heard: Arc<Heard>,
    closing: Stop,
    session: Mutex<Option<Arc<Session>>>,
}

impl StatusPort {
    pub fn open(place: Place, waits: Waits, heard: Arc<Heard>) -> Arc<Self> {
        let port =
            Arc::new(Self { place, waits, heard, closing: Stop::default(), session: Mutex::default() });
        let own = port.clone();
        std::thread::Builder::new()
            .name("printer".into())
            .spawn(move || own.keep_up(Self::once))
            .expect("a thread starts");
        port
    }

    fn session(&self) -> MutexGuard<'_, Option<Arc<Session>>> {
        self.session.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// Send one message on the printer's topic, when connected.
    pub fn publish(&self, message: &str, quality: u8) -> Sent {
        let session = self.session().clone();
        let topic = values::request_topic(&self.place.serial);
        session.map_or(Sent::No, |session| session.publish(&topic, message, quality))
    }

    /// End it. A try to connect that is in hand ends by itself, unheard.
    pub fn close(&self) {
        self.closing.ask();
        let session = self.session().take();
        if let Some(session) = session {
            session.end();
        }
    }

    /// One connection after another, each by `once`. A panic in one ends that one alone.
    fn keep_up(&self, once: impl Fn(&Self, Option<u64>) -> u64) {
        let mut wait = None;
        while !self.closing.asked() {
            let ended = self.heard.caught(|| once(self, wait));
            let next = ended.unwrap_or_else(|| {
                let next_try_s = next(wait);
                let held = self.session().take();
                let detail = FAULT.to_owned();
                self.heard.say(match held {
                    Some(session) => {
                        session.over(detail.clone());
                        PrinterEvent::Lost { detail }
                    }
                    None => {
                        let (reason, next_try_s) = (ConnectReason::Other, Some(next_try_s));
                        PrinterEvent::Failed { reason, detail, next_try_s }
                    }
                });
                next_try_s
            });
            wait = Some(next);
            if self.closing.wait(next as f64 * self.waits.reconnect_second_s) {
                return;
            }
        }
    }

    /// Connect and hear the printer until the connection is over; the seconds to the next try, which
    /// `wait` had before this one.
    fn once(&self, wait: Option<u64>) -> u64 {
        self.heard.say(PrinterEvent::Attempting);
        match self.connect() {
            Ok(session) => {
                let detail = self.hear(&session);
                self.heard.say(PrinterEvent::Lost { detail });
                next(None)
            }
            Err(failure) => {
                let detail = match &failure {
                    Failure::AccessCode(why) | Failure::TurnedDown(why) => {
                        format!("the printer refused the connection: {why}")
                    }
                    other => other.to_string(),
                };
                let next_try_s = next(wait);
                let reason: ConnectReason = failure.reason();
                self.heard.say(PrinterEvent::Failed { reason, detail, next_try_s: Some(next_try_s) });
                next_try_s
            }
        }
    }

    fn connect(&self) -> Result<Arc<Session>, Failure> {
        let (place, left) = (&self.place, within(self.waits.connect_s));
        let tcp = reach(&place.host, place.ports.status(), &left)?;
        let secure = Tls::default().secure(tcp, &place.host, &place.serial, &left);
        self.heard.checked(PortName::Status, &secure);
        let closed = || io::Error::new(ErrorKind::Interrupted, "the connection was ended");
        let secure = secure?;
        if self.closing.asked() {
            return Err(closed().into());
        }
        let session = Arc::new(Session::log_in(secure, &place.access_code, &self.waits)?);
        session.subscribe(&values::report_topic(&place.serial))?;
        let mut held = self.session();
        // `close` asks before it looks for a connection, so one of the two sees the other.
        if self.closing.asked() {
            drop(held);
            session.end();
            return Err(closed().into());
        }
        *held = Some(session.clone());
        Ok(session)
    }

    /// Pass on what the printer says until the connection is over, and why it is.
    fn hear(&self, session: &Arc<Session>) -> String {
        let (own, every) = (session.clone(), limit(self.waits.keep_alive_s));
        let keeper = std::thread::Builder::new().name("printer-alive".into());
        let heard = self.heard.clone();
        let keep = move || {
            // With nobody to ask a silent printer, the connection would never be made anew.
            if heard.caught(|| own.keep_alive(every)).is_none() {
                own.over(FAULT.into());
            }
        };
        keeper.spawn(keep).expect("a thread starts");
        let tls_version = session.secure.form().tls_version.clone();
        self.heard.say(PrinterEvent::Connected { tls_version });
        let topic = values::report_topic(&self.place.serial);
        let why = loop {
            match session.message(&topic, None) {
                Ok(message) => self.heard.say(PrinterEvent::Message(message)),
                Err(error) => break in_words(&error),
            }
        };
        let why = session.over(why);
        self.session().take();
        format!("the connection to the printer closed: {why}")
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_login_is_the_one_the_printer_was_seen_to_take() {
        // MQTT 3.1.1, user and password, a clean session, 60 s, no client name.
        let made = login("12345678");
        assert_eq!(made, *b"\x10\x1c\x00\x04MQTT\x04\xc2\x00\x3c\x00\x00\x00\x04bblp\x00\x0812345678");
    }

    #[test]
    fn a_packet_comes_out_whole_however_it_arrives() {
        for size in [0, 1, 127, 128, 16_383, 16_384, 300_000] {
            let sent = [packet(0x30, &[&text("t"), &vec![7; size]]), packet(0xd0, &[])].concat();
            let (mut came, mut found) = (Vec::new(), Vec::new());
            for piece in sent.chunks(1 + size / 3) {
                came.extend_from_slice(piece);
                while let Some(one) = take(&mut came).unwrap() {
                    found.push(one);
                }
            }
            let [one, two] = &found[..] else { panic!("{} packets", found.len()) };
            assert_eq!((published(one).unwrap().2.len(), two.kind, came.len()), (size, 13, 0));
        }
    }

    #[test]
    fn what_is_no_packet_is_refused_and_never_read_past() {
        assert!(take(&mut b"\x30\xff\xff\xff\xff\x01".to_vec()).is_err());
        // A size within MQTT's bounds and past ours.
        assert!(take(&mut b"\x30\xff\xff\xff\x7f".to_vec()).is_err());
        assert!(take(&mut b"\x30".to_vec()).unwrap().is_none() && take(&mut vec![]).unwrap().is_none());
        let read = |flags, body: &[u8]| {
            let packet = Packet { kind: PUBLISH, flags, body: body.to_vec() };
            published(&packet).map(|(topic, number, message)| (topic.to_vec(), number, message.to_vec()))
        };
        for (flags, body) in [(0, &b""[..]), (0, b"\x00"), (0, b"\x00\x05ab"), (2, b"\x00\x01a\x00")] {
            assert_eq!(read(flags, body), None);
        }
        assert_eq!(read(0, b"\x00\x01am"), Some((b"a".to_vec(), None, b"m".to_vec())));
        assert_eq!(read(2, b"\x00\x01a\x00\x09m"), Some((b"a".to_vec(), Some(9), b"m".to_vec())));
    }

    #[test]
    fn a_silent_printer_is_asked_once_and_kept_when_it_answers() {
        let (began, every) = (Instant::now(), Duration::from_secs(60));
        let at = |seconds| began + Duration::from_secs(seconds);
        let mut asked = None;
        assert_eq!(next_look(&mut asked, (at(0), at(50)), every, at(50)), Look::After(at(10) - began));
        assert_eq!(next_look(&mut asked, (at(0), at(50)), every, at(60)), Look::Ask);
        asked = Some(at(60));
        // It answered, late but in time: it is asked again a minute after the question.
        assert_eq!(next_look(&mut asked, (at(60), at(110)), every, at(119)), Look::After(at(1) - began));
        assert_eq!((asked, next_look(&mut asked, (at(60), at(110)), every, at(120))), (None, Look::Ask));
        asked = Some(at(120));
        assert_eq!(next_look(&mut asked, (at(120), at(110)), every, at(179)), Look::After(at(1) - began));
        assert_eq!(next_look(&mut asked, (at(120), at(110)), every, at(180)), Look::Silent);
    }

    #[test]
    fn a_panic_ends_one_try_and_the_next_is_made() {
        let (tell, told) = std::sync::mpsc::channel();
        let (events, faults) = (tell.clone(), tell);
        let heard = Heard::new(
            Arc::new(move |event| events.send(format!("{event:?}")).unwrap()),
            Arc::new(move |name, said| faults.send(format!("{name}: {said}")).unwrap()),
        );
        let port = StatusPort {
            place: Place {
                host: "127.0.0.1".into(),
                ports: Default::default(),
                serial: "S".into(),
                access_code: "x".into(),
                username: None,
            },
            waits: Waits { reconnect_second_s: 0.0, ..Waits::default() },
            heard: Arc::new(heard),
            closing: Stop::default(),
            session: Mutex::default(),
        };
        let tries = std::cell::Cell::new(0);
        port.keep_up(|port, _| {
            tries.set(tries.get() + 1);
            if tries.get() < 3 {
                panic!("a fault");
            }
            port.closing.ask();
            0
        });
        let told: Vec<_> = told.try_iter().collect();
        assert_eq!((tries.get(), told.len()), (3, 4), "{told:?}");
        assert_eq!(told[0], "printer: a fault");
        assert!(told[1].contains("Failed") && told[1].contains(FAULT), "{}", told[1]);
    }

    #[test]
    fn only_a_refused_access_code_blames_it() {
        let reasons = [1, 2, 3, 4, 5, 6, 134, 135].map(|code| refusal(code).reason().word());
        let code = "access_code";
        assert_eq!(reasons, ["other", "other", "other", code, code, "other", code, code]);
    }
}
