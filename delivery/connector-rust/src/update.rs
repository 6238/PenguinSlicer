//! Bringing the program up to date, while the lock is held: at the start of `run` (the design's
//! "Updating at each start"), and the same steps for a connector that runs, which
//! `update_when_idle.rs` puts in their places.
//!
//! One start makes at most one update. Whatever fails, the program that runs goes on as it is
//! and says why in one line. This module, reading the settings and taking the lock are what no
//! later connector version can mend, so they stay small.

use std::ffi::OsString;
use std::fs::OpenOptions;
use std::io::{Read, Write};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::Arc;
use std::sync::mpsc::{Receiver, RecvTimeoutError, SyncSender, sync_channel};
use std::time::{Duration, Instant};

use serde_json::Value;
use sha2::{Digest, Sha256};

use crate::connections::one_line;
use crate::faults::carried;
use crate::limits::limit;
use crate::relay_client::{in_words, over_https};
use crate::run_lock::RunLock;
use crate::screen::say;
use crate::swap::{self, NotSwapped};
use crate::{interrupt, version};

/// This system's name in the download addresses.
pub const SYSTEM: &str = if cfg!(windows) {
    "windows"
} else if cfg!(target_os = "macos") {
    "mac"
} else {
    "linux"
};
/// How a program of this system begins: a Mac program for one or for both kinds of Mac, one
/// for Windows, one for Linux. Anything else is never started.
const BEGINNINGS: &[&[u8]] = if cfg!(windows) {
    &[b"MZ"]
} else if cfg!(target_os = "macos") {
    &[&[0xca, 0xfe, 0xba, 0xbe], &[0xcf, 0xfa, 0xed, 0xfe]]
} else {
    &[b"\x7fELF"]
};
/// The answer to "which connector version" is small, and a program is never larger than this.
const MAX_ANSWER: u64 = 64 * 1024;
const MAX_PROGRAM: u64 = 200 * 1024 * 1024;
const PIECE: usize = 64 * 1024;

/// The waits, as settings the tests shorten.
#[derive(Clone, Copy, Debug)]
pub struct Waits {
    /// Without an answer or a byte for this long, a request is given up.
    pub silence: Duration,
    /// How long all of an update's questions and downloads may take together, however steadily
    /// they answer. For a program of 15 MB, that is a connection of 1 Mbit/s.
    pub whole: Duration,
    /// How long the new program may take to say what it is. A Mac or a virus scanner may look
    /// at it first (believed).
    pub first_start: Duration,
}

impl Default for Waits {
    fn default() -> Waits {
        Waits {
            silence: Duration::from_secs(10),
            whole: Duration::from_secs(120),
            first_start: Duration::from_secs(30),
        }
    }
}

/// How long a request may take: `silence` without anything heard, and nothing past `end`.
#[derive(Clone, Copy)]
struct Limits {
    silence: Duration,
    end: Instant,
}

/// Why there was no update, in words for the screen.
type Reason = String;

/// What PenguinSlicer serves this system now.
#[derive(Debug, PartialEq)]
struct Current {
    code: String,
    /// The build time, when the answer names one.
    built: Option<String>,
    size: u64,
    sha256: String,
}

/// A start that goes on with the program as it is.
pub struct GoesOn {
    pub lock: RunLock,
    /// Whether PenguinSlicer said that this program is the one it serves, or why not. None when the
    /// program has no code id and asked nothing.
    pub fetched: Option<Result<(), String>>,
}

/// Bring the program at `program` up to date from `address`. On success the new program runs
/// and this never comes back. Otherwise it gives the lock back, or None when another start took
/// it meanwhile.
pub fn run(address: &str, program: &Path, given: &[OsString], waits: Waits, lock: RunLock) -> Option<GoesOn> {
    let Some(own) = version::code_id() else { return Some(GoesOn { lock, fetched: None }) };
    let another = |current: &Current| {
        let wanted = current.code != own;
        if wanted {
            say("Updating the printer connector.");
        }
        wanted
    };
    let new = match fetch_new(address, program, another, waits) {
        Ok(None) => return Some(GoesOn { lock, fetched: Some(Ok(())) }),
        Ok(Some((new, _))) => new,
        Err(reason) => return not_updated(reason, Some(lock)),
    };
    let in_place = match put_in_place(program, &new) {
        Ok(in_place) => in_place,
        Err(NotInPlace::Kept(reason)) => {
            let _ = std::fs::remove_file(&new);
            return not_updated(reason, Some(lock));
        }
        Err(NotInPlace::Lost(at)) => ends_without_its_file(&at),
    };
    match in_place.start(given, lock) {
        NotStarted { lock, reason, lost: None } => not_updated(reason, lock),
        NotStarted { lost: Some(at), .. } => ends_without_its_file(&at),
    }
}

fn ends_without_its_file(at: &Path) -> ! {
    say(&lost_words(at));
    crate::screen::keep_window();
    std::process::exit(1);
}

/// For a program that could be put neither in its place nor back.
pub fn lost_words(at: &Path) -> String {
    format!(
        "The printer connector could not be updated, and its file is now named {}. \
         Rename it back before the next start, or download the printer connector again.",
        at.display()
    )
}

/// The screen's line for an update that failed.
pub fn not_updated_words(reason: &str) -> String {
    format!("Could not update the printer connector ({reason}); running the one on this computer.")
}

fn not_updated(reason: Reason, lock: Option<RunLock>) -> Option<GoesOn> {
    say(&not_updated_words(&reason));
    lock.map(|lock| GoesOn { lock, fetched: Some(Err(reason)) })
}

/// A program checked and tried, in its file beside the one that runs.
#[derive(Clone, Debug, PartialEq)]
pub struct New {
    pub file: PathBuf,
    pub code: String,
    pub built: String,
}

/// For a connector that runs: the program PenguinSlicer serves now, when it was built after `built`.
pub fn fetch_newer(address: &str, program: &Path, built: &str, waits: Waits) -> Result<New, Reason> {
    let newer = |current: &Current| current.built.as_deref().is_some_and(|other| other > built);
    match fetch_new(address, program, newer, waits)? {
        Some((file, Current { code, built: Some(built), .. })) => Ok(New { file, code, built }),
        _ => Err("PenguinSlicer no longer has a newer one".to_owned()),
    }
}

/// The program PenguinSlicer serves, downloaded beside `program`, checked and tried; None when it is not
/// `wanted`.
fn fetch_new(
    address: &str,
    program: &Path,
    wanted: impl Fn(&Current) -> bool,
    waits: Waits,
) -> Result<Option<(PathBuf, Current)>, Reason> {
    let mut asked_again = false;
    let limits = Limits {
        silence: limit(waits.silence.as_secs_f64()),
        end: Instant::now() + limit(waits.whole.as_secs_f64()),
    };
    loop {
        let current = ask_current(address, limits)?;
        if !wanted(&current) {
            return Ok(None);
        }
        let new = swap::new_name(program).map_err(|error| cannot_write(&error))?;
        match download(address, &current, &new, limits).and_then(|matches| {
            if matches {
                try_new(&new, &current.code, limit(waits.first_start.as_secs_f64())).map(|()| true)
            } else {
                Ok(false)
            }
        }) {
            Ok(true) => return Ok(Some((new, current))),
            // A deploy between the question and the download: ask once more.
            Ok(false) if !asked_again => asked_again = true,
            Ok(false) => {
                let _ = std::fs::remove_file(&new);
                return Err("the file that arrived is not the one PenguinSlicer named".to_owned());
            }
            Err(reason) => {
                let _ = std::fs::remove_file(&new);
                return Err(reason);
            }
        }
        let _ = std::fs::remove_file(&new);
    }
}

/// A new program in the place of this one, which lies aside and still runs.
#[derive(Debug, PartialEq)]
pub struct InPlace {
    program: PathBuf,
    /// Where the new one came from, and goes back to when it does not start.
    new: PathBuf,
    aside: PathBuf,
}

/// Why the new program is not in the place of this one.
#[derive(Debug, PartialEq)]
pub enum NotInPlace {
    /// This one is where it was.
    Kept(Reason),
    /// This one's file has this name now, and nothing has its own.
    Lost(PathBuf),
}

/// The new program did not start.
pub struct NotStarted {
    /// None when another start took it meanwhile.
    pub lock: Option<RunLock>,
    pub reason: Reason,
    /// The old program's file, when it could not be put back.
    pub lost: Option<PathBuf>,
}

fn renamed(from: &Path, to: &Path) -> std::io::Result<()> {
    std::fs::rename(from, to)
}

/// Swap the two files. Nothing that runs is touched.
pub fn put_in_place(program: &Path, new: &Path) -> Result<InPlace, NotInPlace> {
    let aside = swap::old_name(program).map_err(|error| NotInPlace::Kept(cannot_write(&error)))?;
    interrupt::held_off(|| swap::swap(program, new, &aside, &mut renamed)).map_err(|error| match error {
        NotSwapped::Kept(error) => NotInPlace::Kept(cannot_write(&error)),
        NotSwapped::Lost(at) => NotInPlace::Lost(at),
    })?;
    Ok(InPlace { program: program.to_owned(), new: new.to_owned(), aside })
}

impl InPlace {
    #[cfg(test)]
    pub fn for_tests(program: &Path) -> Self {
        Self { program: program.into(), new: "new".into(), aside: "aside".into() }
    }

    /// Start the new program. Comes back only when it did not start, with the old one in its place again.
    pub fn start(self, given: &[OsString], lock: RunLock) -> NotStarted {
        let InPlace { program, new, aside } = self;
        let home = lock.home().to_owned();
        drop(lock);
        let error = swap::start(&program, given);
        let reason = format!("the new one did not start: {}", one_line(error));
        let back = interrupt::held_off(|| swap::swap_back(&program, &new, &aside, &mut renamed));
        let lost = match back {
            Ok(()) => {
                let _ = std::fs::remove_file(&new);
                None
            }
            // The new program stays in the old one's place, and the next start tries it.
            Err(NotSwapped::Kept(_)) => None,
            Err(NotSwapped::Lost(at)) => Some(at),
        };
        NotStarted { lock: RunLock::take(&home).ok(), reason, lost }
    }
}

fn cannot_write(error: &std::io::Error) -> Reason {
    format!("its folder cannot be written to: {}", one_line(error))
}

/// Start the new program for a moment: this computer lets it run, and it says it is the code
/// PenguinSlicer named.
fn try_new(new: &Path, code: &str, limit: Duration) -> Result<(), Reason> {
    let refused =
        |error: std::io::Error| format!("this computer did not start the new one: {}", one_line(error));
    let mut command = Command::new(new);
    command.arg("version").stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::null());
    #[cfg(unix)]
    swap::never_by_a_shell(&mut command).map_err(refused)?;
    let mut child = command.spawn().map_err(refused)?;
    let until = Instant::now() + limit;
    let (tell, told) = sync_channel(1);
    if let Some(out) = child.stdout.take() {
        std::thread::spawn(move || {
            let mut said = Vec::new();
            let _ = out.take(MAX_ANSWER).read_to_end(&mut said);
            let _ = tell.send(said);
        });
    }
    let said = told.recv_timeout(limit);
    // It has said all it says, so it is about to end: a short wait at most.
    let ended = loop {
        match child.try_wait() {
            Ok(Some(status)) => break Some(status),
            Ok(None) if said.is_ok() && Instant::now() < until => {
                std::thread::sleep(Duration::from_millis(5))
            }
            _ => {
                let _ = child.kill();
                let _ = child.wait();
                break None;
            }
        }
    };
    match (said, ended) {
        (Ok(said), Some(status)) if status.success() => {
            if String::from_utf8_lossy(&said).lines().next() == Some(version::mark(code).as_str()) {
                Ok(())
            } else {
                Err("the new one is not the one PenguinSlicer named".to_owned())
            }
        }
        (Ok(_), Some(status)) => Err(format!("the new one stopped with an error: {status}")),
        _ => Err("the new one did not say what it is in time".to_owned()),
    }
}

fn ask_current(address: &str, limits: Limits) -> Result<Current, Reason> {
    let mut body = Vec::new();
    twice(|| {
        body.clear();
        fetch(&format!("{address}/connector/current"), limits, &mut |piece| {
            body.extend_from_slice(piece);
            if body.len() as u64 > MAX_ANSWER { Err(not_as_expected()) } else { Ok(()) }
        })
    })?;
    read_current(&body).ok_or_else(not_as_expected)
}

fn not_as_expected() -> Reason {
    "PenguinSlicer's answer was not of the form expected".to_owned()
}

/// `GET /connector/current` for this system; None for anything of another form. A system whose program is
/// of an earlier connector version than the others' has it under `earlier`, with that version's code.
fn read_current(body: &[u8]) -> Option<Current> {
    let answer: Value = serde_json::from_slice(body).ok()?;
    let earlier = || answer.get("earlier")?.get(SYSTEM);
    let own = if answer.get("files")?.get(SYSTEM).is_some() { &answer } else { earlier()? };
    let code = own.get("code")?.as_str().filter(|code| version::is_code_id(code))?;
    let file = own.get("files")?.get(SYSTEM)?;
    let size = file.get("size")?.as_u64().filter(|size| (1..=MAX_PROGRAM).contains(size))?;
    let sha256 = file
        .get("sha256")?
        .as_str()
        .filter(|text| text.len() == 64 && text.bytes().all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f')))?;
    let built = own.get("built").and_then(Value::as_str).filter(|time| version::is_build_time(time));
    Some(Current { code: code.to_owned(), built: built.map(str::to_owned), size, sha256: sha256.to_owned() })
}

/// Download the program to `new`; whether its size, its SHA-256 and its beginning are right.
fn download(address: &str, current: &Current, new: &Path, limits: Limits) -> Result<bool, Reason> {
    let mut matches = false;
    twice(|| {
        let _ = std::fs::remove_file(new);
        let mut file = create(new).map_err(|error| NotFetched::Final(cannot_write(&error)))?;
        let (mut sum, mut size, mut beginning) = (Sha256::new(), 0u64, Vec::new());
        let done = fetch(&format!("{address}/connector/{SYSTEM}"), limits, &mut |piece| {
            size += piece.len() as u64;
            if size > current.size {
                return Err(String::new()); // not the one named: nothing more is read or kept
            }
            if beginning.len() < 4 {
                beginning.extend_from_slice(&piece[..piece.len().min(4)]);
            }
            sum.update(piece);
            file.write_all(piece).map_err(|error| cannot_write(&error))
        });
        if size > current.size {
            return Ok(());
        }
        done?;
        file.sync_all().map_err(|error| NotFetched::Final(cannot_write(&error)))?;
        let digest: String = sum.finalize().iter().map(|b| format!("{b:02x}")).collect();
        matches = size == current.size
            && digest == current.sha256
            && BEGINNINGS.iter().any(|begins| beginning.starts_with(begins));
        Ok(())
    })?;
    Ok(matches)
}

/// A new file that may be run, never one that is there.
fn create(path: &Path) -> std::io::Result<std::fs::File> {
    let mut options = OpenOptions::new();
    options.write(true).create_new(true);
    #[cfg(unix)]
    std::os::unix::fs::OpenOptionsExt::mode(&mut options, 0o755);
    options.open(path)
}

enum NotFetched {
    /// Worth one more try.
    Passing(Reason),
    Final(Reason),
}

/// Once, and once more when the first failure may pass.
fn twice(mut attempt: impl FnMut() -> Result<(), NotFetched>) -> Result<(), Reason> {
    match attempt() {
        Err(NotFetched::Passing(_)) => attempt(),
        other => other,
    }
    .map_err(|(NotFetched::Passing(reason) | NotFetched::Final(reason))| reason)
}

enum Heard {
    Status(u16),
    Piece(Vec<u8>),
    End,
    Failed(String),
}

/// `GET` an address, giving `keep` each piece of a `200` answer. The request runs on a thread of
/// its own, so that one rule covers all of it, from finding the host to the last byte: nothing
/// heard for `silence` gives it up, and so does the end of the whole time. A
/// thread given up on only waits, and ends with the program.
fn fetch(
    url: &str,
    limits: Limits,
    keep: &mut dyn FnMut(&[u8]) -> Result<(), Reason>,
) -> Result<(), NotFetched> {
    let (tell, heard) = sync_channel(4);
    let url = url.to_owned();
    std::thread::spawn(move || {
        let last = carried(|| request(&url, &tell)).flatten().unwrap_or_else(Heard::Failed);
        let _ = tell.send(last);
    });
    listen(&heard, limits, keep)
}

fn listen(
    heard: &Receiver<Heard>,
    limits: Limits,
    keep: &mut dyn FnMut(&[u8]) -> Result<(), Reason>,
) -> Result<(), NotFetched> {
    let too_long = || Err(NotFetched::Final("PenguinSlicer's answer took too long".to_owned()));
    loop {
        let left = limits.end.saturating_duration_since(Instant::now());
        if left.is_zero() {
            return too_long();
        }
        match heard.recv_timeout(limits.silence.min(left)) {
            Err(RecvTimeoutError::Timeout) if left < limits.silence => return too_long(),
            Ok(Heard::Status(200)) => {}
            Ok(Heard::Status(404)) => {
                return Err(NotFetched::Final("PenguinSlicer has no printer connector to give".to_owned()));
            }
            Ok(Heard::Status(status)) => {
                let reason = format!("PenguinSlicer answered {status}");
                return Err(if status >= 500 {
                    NotFetched::Passing(reason)
                } else {
                    NotFetched::Final(reason)
                });
            }
            Ok(Heard::Piece(piece)) => keep(&piece).map_err(NotFetched::Final)?,
            Ok(Heard::End) => return Ok(()),
            Ok(Heard::Failed(error)) => {
                return Err(NotFetched::Passing(error));
            }
            Err(RecvTimeoutError::Timeout | RecvTimeoutError::Disconnected) => {
                return Err(NotFetched::Passing("PenguinSlicer did not answer in time".to_owned()));
            }
        }
    }
}

/// The library of requests, as every request to PenguinSlicer uses it. No redirect is followed: the
/// address is the one in the settings.
pub fn agent() -> ureq::Agent {
    use ureq::tls::{RootCerts, TlsConfig, TlsProvider};
    // Marked deprecated only for lacking post-quantum key exchange; the library with it needs
    // more tools to build on each system.
    #[allow(deprecated)]
    let provider = rustls::crypto::ring::default_provider();
    let tls = TlsConfig::builder()
        .provider(TlsProvider::Rustls)
        .root_certs(RootCerts::PlatformVerifier)
        .unversioned_rustls_crypto_provider(Arc::new(provider))
        .build();
    ureq::Agent::config_builder()
        .http_status_as_error(false)
        .max_redirects(0)
        .max_redirects_will_error(false)
        .user_agent(version::user_agent())
        .tls_config(tls)
        .build()
        .new_agent()
}

/// The request itself.
fn request(url: &str, tell: &SyncSender<Heard>) -> Result<Heard, String> {
    let answer = agent().get(url).call().map_err(|error| words_of(&error))?;
    if tell.send(Heard::Status(answer.status().as_u16())).is_err() {
        return Ok(Heard::End);
    }
    let mut body = answer.into_body().into_reader();
    loop {
        let mut piece = vec![0; PIECE];
        match body.read(&mut piece) {
            Ok(0) => return Ok(Heard::End),
            Ok(n) => {
                piece.truncate(n);
                if tell.send(Heard::Piece(piece)).is_err() {
                    return Ok(Heard::End);
                }
            }
            Err(error) => return Err(words_of(&error.into())),
        }
    }
}

/// The same words as every other request to PenguinSlicer has, whatever the system calls it.
fn words_of(error: &ureq::Error) -> String {
    in_words(over_https::failure(error)).to_owned()
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn what_is_served_now_is_read_only_in_its_own_form() {
        let right = json!({"code": "0123456789ab", "built": "2026-12-23T16:00:00Z", "later": 1,
                           "files": {SYSTEM: {"size": 5, "sha256": "a".repeat(64)}}});
        let read = |value: &Value| read_current(value.to_string().as_bytes());
        assert_eq!(
            read(&right),
            Some(Current {
                code: "0123456789ab".to_owned(),
                built: Some("2026-12-23T16:00:00Z".to_owned()),
                size: 5,
                sha256: "a".repeat(64)
            })
        );
        // A start takes one without a build time, and a connector that runs does not.
        let mut untimed = right.clone();
        untimed["built"] = json!("last week");
        assert_eq!(read(&untimed).unwrap().built, None);
        let changes = [
            ("/code", json!("0123456789AB")),
            ("/code", json!(7)),
            ("/files", json!({})),
            (&format!("/files/{SYSTEM}/size"), json!(0)),
            (&format!("/files/{SYSTEM}/size"), json!(MAX_PROGRAM + 1)),
            (&format!("/files/{SYSTEM}/size"), json!("5")),
            (&format!("/files/{SYSTEM}/sha256"), json!("a".repeat(63))),
        ];
        for (at, value) in changes {
            let mut wrong = right.clone();
            *wrong.pointer_mut(at).unwrap() = value;
            assert_eq!(read(&wrong), None, "{wrong}");
        }
        assert_eq!(read_current(b"<!doctype html><title>Sign in</title>"), None);

        // GitHub had no Mac free: that system's program is of an earlier connector version.
        let mut without = right.clone();
        without["files"] = json!({"another": {"size": 9, "sha256": "b".repeat(64)}});
        without["earlier"] = json!({SYSTEM: {"code": "ba9876543210", "built": "2026-12-20T16:00:00Z",
                                             "files": right["files"]}});
        assert_eq!(
            read(&without).unwrap(),
            Current {
                code: "ba9876543210".to_owned(),
                built: Some("2026-12-20T16:00:00Z".to_owned()),
                ..read(&right).unwrap()
            }
        );
        without["earlier"][SYSTEM]["code"] = json!(7);
        assert_eq!(read(&without), None);
    }

    #[test]
    fn silence_gives_a_request_up_however_much_came_before() {
        let (tell, heard) = sync_channel(4);
        tell.send(Heard::Status(200)).unwrap();
        tell.send(Heard::Piece(vec![1])).unwrap();
        let mut kept = 0;
        let limits = Limits { silence: Duration::from_millis(1), end: Instant::now() + limit(60.0) };
        let ended = listen(&heard, limits, &mut |piece| {
            kept += piece.len();
            Ok(())
        });
        assert!(matches!(ended, Err(NotFetched::Passing(_))));
        assert_eq!(kept, 1);
    }

    #[test]
    fn once_the_whole_time_is_over_nothing_more_is_kept_or_tried() {
        let (tell, heard) = sync_channel(4);
        tell.send(Heard::Piece(vec![1])).unwrap();
        let limits = Limits { silence: Duration::from_secs(60), end: Instant::now() };
        let ended = listen(&heard, limits, &mut |_| panic!("kept"));
        assert!(matches!(ended, Err(NotFetched::Final(_))));
    }

    #[test]
    fn the_waits_a_person_has() {
        assert_eq!(Waits::default().silence, Duration::from_secs(10));
        assert_eq!(Waits::default().whole, Duration::from_secs(120));
        assert_eq!(Waits::default().first_start, Duration::from_secs(30));
    }
}
