//! The file port: FTP inside TLS from its first byte (FTPS), one visit for each thing done, as the
//! Python connector does it. The data connection resumes the control connection's TLS session,
//! and says goodbye before it closes. An upload's does not wait for the printer's own goodbye, and stays
//! open until the printer has answered.

use std::fs::File;
use std::io::{self, ErrorKind, Read};
use std::time::Instant;

use super::secure::{Secure, Tls};
use super::{Failure, Heard, Waits, each, one_line, reach, without};
use crate::ports::{Place, PortName, Removal, Spent, Upload, UploadError, Uploaded, Watching};
use crate::print_names::job_in_name;
use crate::printer_values::USER;

/// The size of the blocks a file goes in.
const BLOCK: usize = 32 * 1024;
/// The longest line of an answer or a listing, and the most of a listing.
const MOST_LINE: usize = 8 * 1024;
const MOST_LISTING: usize = 8 << 20;

/// A logged-in visit to the file port.
pub struct Visit<'a> {
    place: &'a Place,
    /// The longest silence borne.
    silence_s: f64,
    heard: Option<&'a Heard>,
    tls: Tls,
    control: Secure,
    came: Vec<u8>,
}

/// What ended a request.
enum No {
    /// The printer's answer, with its number.
    Answer(String),
    Failure(Failure),
}

impl From<io::Error> for No {
    fn from(error: io::Error) -> Self {
        Self::Failure(error.into())
    }
}

impl No {
    fn text(&self) -> String {
        match self {
            Self::Answer(answer) => one_line(answer),
            Self::Failure(failure) => one_line(failure),
        }
    }
}

impl<'a> Visit<'a> {
    /// Connect, check the serial number and only then log in.
    pub fn begin(place: &'a Place, silence_s: f64, heard: Option<&'a Heard>) -> Result<Self, Failure> {
        let tls = Tls::default();
        let control = connect(&tls, place, place.ports.file(), silence_s, heard)?;
        let mut visit = Self { place, silence_s, heard, tls, control, came: Vec::new() };
        let turned = |no: No| match no {
            No::Answer(answer) => Failure::TurnedDown(without(&one_line(answer), &place.access_code)),
            No::Failure(failure) => failure,
        };
        visit.answer().map_err(turned)?;
        for (word, given) in [("USER", USER), ("PASS", &place.access_code)] {
            match visit.ask(&format!("{word} {given}")) {
                // To the user's name it may say that it needs no password.
                Ok(answer) if answer.starts_with('2') => break,
                Ok(_) => {}
                Err(No::Answer(answer)) if answer.starts_with('5') => {
                    return Err(Failure::AccessCode(without(&one_line(answer), &place.access_code)));
                }
                Err(no) => return Err(turned(no)),
            }
        }
        // The data goes secure too.
        for line in ["PBSZ 0", "PROT P"] {
            visit.ask(line).map_err(turned)?;
        }
        Ok(visit)
    }

    /// The next line of the control connection.
    fn line(&mut self) -> io::Result<String> {
        loop {
            if let Some(end) = self.came.iter().position(|byte| *byte == b'\n') {
                let line = String::from_utf8_lossy(&self.came[..end]).trim_end().to_owned();
                self.came.drain(..=end);
                return Ok(line);
            }
            if self.came.len() > MOST_LINE {
                return Err(io::Error::new(ErrorKind::InvalidData, "the printer sent a line with no end"));
            }
            let more = self.control.receive(Some(&each(self.silence_s)))?;
            if more.is_empty() {
                return Err(io::Error::new(ErrorKind::UnexpectedEof, "the connection dropped"));
            }
            self.came.extend(more);
        }
    }

    /// The printer's next answer: its last line, which begins with its number. One of 400 or
    /// more is a no.
    fn answer(&mut self) -> Result<String, No> {
        let first = self.line()?;
        let number = first.get(..3).filter(|number| number.bytes().all(|byte| byte.is_ascii_digit()));
        let Some(number) = number.map(str::to_owned) else {
            return Err(io::Error::new(
                ErrorKind::InvalidData,
                "the printer answered something other than FTP",
            )
            .into());
        };
        let mut last = first;
        // `220-` begins an answer of several lines, which `220 ` ends.
        if last.as_bytes().get(3) == Some(&b'-') {
            let mut lines = 0;
            while !(last.starts_with(&number) && last.as_bytes().get(3) != Some(&b'-')) {
                last = self.line()?;
                lines += 1;
                if lines > 1000 {
                    return Err(io::Error::new(
                        ErrorKind::InvalidData,
                        "the printer sent an answer with no end",
                    )
                    .into());
                }
            }
        }
        if matches!(number.as_bytes()[0], b'1'..=b'3') { Ok(last) } else { Err(No::Answer(last)) }
    }

    fn ask(&mut self, line: &str) -> Result<String, No> {
        // A name with a line's end in it would be a second request.
        if line.contains(['\r', '\n', '\0']) {
            return Err(io::Error::new(ErrorKind::InvalidInput, "a name with a line's end in it").into());
        }
        self.control
            .send(format!("{line}\r\n").as_bytes(), &each(self.silence_s))
            .map_err(io::Error::from)?;
        self.answer()
    }

    /// Ask for something that needs a data connection, and that connection.
    fn data(&mut self, request: &str) -> Result<Secure, No> {
        let answer = self.ask("PASV")?;
        // By the printer's own address, whatever one the answer names.
        let port = passive_port(&answer).ok_or(No::Answer(answer))?;
        let tcp = reach(&self.place.host, port, &each(self.silence_s)).map_err(No::Failure)?;
        let answer = self.ask(request)?;
        if !answer.starts_with('1') {
            return Err(No::Answer(answer));
        }
        let (place, left) = (self.place, each(self.silence_s));
        let secure = self.tls.secure(tcp, &place.host, &place.serial, &left);
        if let Some(heard) = self.heard {
            heard.checked(PortName::File, &secure);
        }
        secure.map_err(No::Failure)
    }

    /// The lines of a folder's listing, `""` for the first folder.
    fn listing(&mut self, folder: &str) -> Result<Vec<String>, No> {
        // With its space even for no folder, as an H2S was seen to take it.
        let data = self.data(&format!("LIST {folder}"))?;
        let mut listing = Vec::new();
        loop {
            match data.receive(Some(&each(self.silence_s))) {
                Ok(more) if more.is_empty() => break,
                Ok(more) => listing.extend(more),
                // The end without a goodbye.
                Err(error) if error.kind() == ErrorKind::UnexpectedEof => break,
                Err(error) => return Err(error.into()),
            }
            if listing.len() > MOST_LISTING {
                return Err(io::Error::new(ErrorKind::InvalidData, "a listing with no end").into());
            }
        }
        let _ = data.goodbye(&each(self.silence_s));
        drop(data);
        self.answer()?;
        Ok(String::from_utf8_lossy(&listing).lines().map(str::to_owned).collect())
    }
}

fn connect(
    tls: &Tls,
    place: &Place,
    port: u16,
    silence_s: f64,
    heard: Option<&Heard>,
) -> Result<Secure, Failure> {
    let left = each(silence_s);
    let tcp = reach(&place.host, port, &left)?;
    let secure = tls.secure(tcp, &place.host, &place.serial, &left);
    if let Some(heard) = heard {
        heard.checked(PortName::File, &secure);
    }
    secure
}

/// The port in `227 Entering Passive Mode (h1,h2,h3,h4,p1,p2).`
fn passive_port(answer: &str) -> Option<u16> {
    let numbers = answer.get(3..)?.split(|letter: char| !letter.is_ascii_digit() && letter != ',');
    let six = numbers.map(|part| part.split(',').collect::<Vec<_>>()).find(|part| part.len() == 6)?;
    let six: Option<Vec<u8>> = six.into_iter().map(|number| number.parse().ok()).collect();
    let six = six?;
    Some(u16::from_be_bytes([six[4], six[5]])).filter(|port| *port != 0)
}

/// The size and the line of the file of that name in a listing.
fn listed(lines: &[String], names: [&str; 2]) -> Option<(u64, String)> {
    let read = |line: &String| {
        let (size, name) = entry(line)?;
        names.contains(&name).then(|| (size, line.clone()))
    };
    lines.iter().find_map(read)
}

/// The size and the name in a line of a listing.
fn entry(line: &str) -> Option<(u64, &str)> {
    // Permissions, links, owner, group, size, three of a date, and the name to the end.
    let (mut rest, mut size) = (line.trim(), None);
    for field in 0..8 {
        let end = rest.find(char::is_whitespace)?;
        if field == 1 || field == 4 {
            size = Some(rest[..end].parse::<u64>().ok()?);
        }
        rest = rest[end..].trim_start();
    }
    Some((size?, rest))
}

/// Log in and list, for the connection check.
pub fn try_it(place: &Place, limit_s: f64) -> Result<(), Failure> {
    let mut visit = Visit::begin(place, limit_s, None)?;
    visit.listing("").map(|_| ()).map_err(|no| match no {
        No::Answer(answer) => Failure::TurnedDown(without(&one_line(answer), &place.access_code)),
        No::Failure(failure) => failure,
    })
}

/// Send a file. What decides is the size the printer then lists, whatever it answered: an H2S was
/// seen to answer 426 to a file it had whole.
pub fn upload(place: &Place, waits: &Waits, heard: &Heard, upload: &Upload, watching: &Watching) -> Uploaded {
    let mut seen = Seen::default();
    let outcome = send(place, waits, heard, upload, watching, &mut seen);
    let clean = |text: String| without(&text, &place.access_code);
    let outcome = match outcome {
        Err(UploadError::Failed { sentence, detail }) => {
            Err(UploadError::Failed { sentence: clean(sentence), detail: clean(detail) })
        }
        other => other.map(clean),
    };
    let Seen { tls_version, listing, spent } = seen;
    Uploaded { outcome, tls_version, listing: listing.map(clean), spent }
}

/// What was seen on an upload's way, however it ended.
#[derive(Default)]
struct Seen {
    tls_version: Option<String>,
    listing: Option<String>,
    spent: Spent,
}

fn ms_since(began: Instant) -> Option<u64> {
    u64::try_from(began.elapsed().as_millis()).ok()
}

fn send(
    place: &Place,
    waits: &Waits,
    heard: &Heard,
    upload: &Upload,
    watching: &Watching,
    seen: &mut Seen,
) -> Result<String, UploadError> {
    let failed = |sentence: String, detail: &str| UploadError::Failed { sentence, detail: detail.to_owned() };
    let unread = |error: io::Error| failed(format!("the file cannot be read: {}", one_line(error)), "");
    let mut file = File::open(upload.file).map_err(unread)?;
    let total = file.metadata().map_err(unread)?.len();
    let name = format!("{}{}", upload.folder, upload.name);
    let answer = {
        let mut visit = Visit::begin(place, waits.file_silence_s, Some(heard)).map_err(|failure| {
            failed(format!("the printer refused the upload: {}", one_line(failure)), "")
        })?;
        store(&mut visit, &mut file, total, &name, watching, seen)?
    };
    let said = match &answer {
        Ok(answer) => one_line(answer),
        Err(no) => no.text(),
    };
    let complete = said.starts_with("226");
    // By a visit of its own, since the first may have ended with the file.
    let began = Instant::now();
    let lines = Visit::begin(place, waits.file_silence_s, Some(heard))
        .map_err(No::Failure)
        .and_then(|mut visit| visit.listing(upload.folder));
    seen.spent.listing_ms = ms_since(began);
    let evidence = match &lines {
        Ok(_) => format!("the printer answered: {said}"),
        Err(no) => format!("the printer answered: {said}; its listing: {}", no.text()),
    };
    let found = lines.ok().and_then(|lines| listed(&lines, [upload.name, &name]));
    seen.listing = found.as_ref().map(|(_, line)| one_line(line));
    match found.map(|(size, _)| size) {
        Some(size) if size == total && complete => Ok(format!("the printer has all {total} bytes")),
        Some(size) if size == total => Ok(format!(
            "the printer has all {total} bytes (its FTP server answered {said}; that is harmless)"
        )),
        Some(size) => Err(failed(format!("the printer has {size} of {total} bytes"), &evidence)),
        None if complete => Ok(format!("sent {total} bytes; the printer did not list its files to confirm")),
        None => Err(failed("the printer did not confirm that the file arrived".into(), &evidence)),
    }
}

/// The transfer itself: the printer's answer to it, or what ended it. The outer error is the
/// job's cancelling, or a file that cannot be read.
fn store(
    visit: &mut Visit,
    file: &mut File,
    total: u64,
    name: &str,
    watching: &Watching,
    seen: &mut Seen,
) -> Result<Result<String, No>, UploadError> {
    if let Err(no) = visit.ask("TYPE I") {
        return Ok(Err(no));
    }
    let data = match visit.data(&format!("STOR {name}")) {
        Ok(data) => data,
        Err(no) => return Ok(Err(no)),
    };
    seen.tls_version.clone_from(&data.form().tls_version);
    let began = Instant::now();
    let (mut block, mut sent) = (vec![0; BLOCK], 0);
    loop {
        if (watching.cancelled)() {
            return Err(UploadError::Cancelled);
        }
        let count = match file.read(&mut block) {
            Ok(0) => break,
            Ok(count) => count,
            Err(error) if error.kind() == ErrorKind::Interrupted => continue,
            Err(error) => {
                let sentence = format!("the file cannot be read: {}", one_line(error));
                return Err(UploadError::Failed { sentence, detail: String::new() });
            }
        };
        if let Err(unsent) = data.send(&block[..count], &each(visit.silence_s)) {
            seen.spent.send_ms = ms_since(began);
            // The printer may have said why.
            let why = answer_to_it(visit, &mut seen.spent).map_err(|no| match no {
                No::Answer(answer) => No::Answer(answer),
                No::Failure(_) => io::Error::from(unsent).into(),
            });
            return Ok(why);
        }
        sent += count as u64;
        (watching.progress)(sent, total);
    }
    seen.spent.send_ms = ms_since(began);
    let began = Instant::now();
    // Whether it went well is the listing's to say. A P1P was BELIEVED, on Fri 2027-01-01, to answer the
    // goodbye only once the connection ends, so its own is not waited for.
    let _ = data.finish(&each(visit.silence_s));
    seen.spent.close_ms = ms_since(began);
    let answer = answer_to_it(visit, &mut seen.spent);
    // Not before the answer: an end with the printer's session tickets unread is a reset, which takes what
    // the printer has not read yet.
    drop(data);
    Ok(answer)
}

/// The printer's answer to a transfer.
fn answer_to_it(visit: &mut Visit, spent: &mut Spent) -> Result<String, No> {
    let began = Instant::now();
    let answer = visit.answer();
    spent.answer_ms = ms_since(began);
    answer
}

/// Remove a file. The printer's answer decides. Only after a 550 that does not say that the file is
/// missing does the printer's listing of the folder, in the same visit (`is_not_listed`). The answer is
/// given without the file's name, which may hold a part's.
pub fn delete(place: &Place, waits: &Waits, heard: &Heard, folder: &str, name: &str) -> (Removal, String) {
    let whole = format!("{folder}{name}");
    let unnamed = |text: String| text.replace(&whole, "[file]").replace(name, "[file]");
    let (removal, answer) = match Visit::begin(place, waits.file_silence_s, Some(heard)) {
        Err(failure) => (Removal::Unconfirmed, format!("no connection: {}", one_line(failure))),
        Ok(mut visit) => match visit.ask(&format!("DELE {whole}")) {
            Ok(answer) | Err(No::Answer(answer)) => {
                let answer = unnamed(one_line(answer));
                match removed(&answer) {
                    Removal::Unconfirmed if answer.starts_with("550") => {
                        let (removal, listing) = match visit.listing(folder) {
                            Ok(lines) if is_not_listed(&lines, name) => {
                                (Removal::NotOnPrinter, "its listing does not hold it".to_owned())
                            }
                            Ok(_) => (Removal::Unconfirmed, "its listing does not settle it".to_owned()),
                            Err(no) => (Removal::Unconfirmed, format!("its listing: {}", no.text())),
                        };
                        (removal, format!("{answer}; {listing}"))
                    }
                    removal => (removal, answer),
                }
            }
            Err(No::Failure(failure)) => (Removal::Unconfirmed, format!("no answer: {}", one_line(failure))),
        },
    };
    (removal, without(&unnamed(answer), &place.access_code))
}

/// Whether a listing that came whole shows that the file is not in the folder.
///
/// A listing may spell a name otherwise than it was sent: with its folder, in other capitals, with
/// letters outside ASCII changed, cut short, or as a short name of DOS (`PART-J~1.3MF`). The job's id in
/// the name is plain ASCII and no other file's, so a listing without it in any line holds the file only
/// under a name cut before the id or a short one. Each of those leaves it open, and so do a name outside
/// ASCII, whose cut form could not be told, a line that cannot be read, and an empty listing, which some
/// servers give for a folder that is not there.
fn is_not_listed(lines: &[String], name: &str) -> bool {
    let Some(job) = job_in_name(name).filter(|_| name.is_ascii()) else { return false };
    let own = name.to_ascii_lowercase();
    let mut lines = lines.iter().map(|line| line.trim()).filter(|line| !is_a_total(line)).peekable();
    lines.peek().is_some()
        && lines.all(|line| {
            let Some((_, listed)) = entry(line) else { return false };
            let listed = listed.rsplit('/').next().unwrap_or_default().to_ascii_lowercase();
            let short = listed.split('~').skip(1).any(|rest| rest.starts_with(|c: char| c.is_ascii_digit()));
            line.starts_with('d') || !(listed.contains(job) || own.starts_with(&listed) || short)
        })
}

/// An empty line, or the `total 3` that some listings begin with.
fn is_a_total(line: &str) -> bool {
    line.is_empty() || line.strip_prefix("total ").is_some_and(|rest| rest.trim().parse::<u64>().is_ok())
}

/// What the answer to a removal says. A 550 with other words is a refusal, and no proof by itself that
/// the file is not there.
fn removed(answer: &str) -> Removal {
    const NOT_THERE: [&str; 4] = ["no such file", "not found", "does not exist", "doesn't exist"];
    let said = answer.to_lowercase();
    if said.starts_with("250") || said.starts_with("200") {
        Removal::Removed
    } else if said.starts_with("550") && NOT_THERE.iter().any(|words| said.contains(words)) {
        Removal::NotOnPrinter
    } else {
        Removal::Unconfirmed
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_answer_to_a_removal_decides() {
        for (answer, outcome) in [
            ("250 Delete operation successful.", Removal::Removed),
            ("200 OK", Removal::Removed),
            ("550 No such file or directory.", Removal::NotOnPrinter),
            ("550 x: The file DOES NOT EXIST", Removal::NotOnPrinter),
            ("550 Delete operation failed.", Removal::Unconfirmed),
            ("550 Permission denied.", Removal::Unconfirmed),
            ("450 File busy: not found out why.", Removal::Unconfirmed),
            ("226 Transfer complete.", Removal::Unconfirmed),
        ] {
            assert_eq!(removed(answer), outcome, "{answer}");
        }
    }

    #[test]
    fn a_listing_shows_that_a_file_is_gone_only_when_no_line_could_be_it() {
        const NAME: &str = "Part one-j8f3a2c1.gcode.3mf";
        let holds = |names: &[&str]| {
            let line = |name: &&str| format!("-rw-rw-rw- 1 root root 9 Nov 19 18:00 {name}");
            let folder = "drwxrwxrwx 1 root root 0 Nov 19 18:00 Part".to_owned();
            ["total 2".to_owned(), folder].into_iter().chain(names.iter().map(line)).collect::<Vec<_>>()
        };
        assert!(is_not_listed(&holds(&[]), NAME));
        assert!(is_not_listed(&holds(&["Part one.gcode.3mf", "Part one-j7e2b1d0.gcode.3mf"]), NAME));
        for other in [
            NAME,
            "sdcard/Part one-j8f3a2c1.gcode.3mf",
            "PART ONE-J8F3A2C1.GCODE.3MF",
            "Part_one-j8f3a2c1.gcode.3mf",
            "Part one-j8f",
            "PARTON~1.3MF",
        ] {
            assert!(!is_not_listed(&holds(&["other.3mf", other]), NAME), "{other}");
        }
        let unread = [holds(&[]), vec!["Part one".to_owned()]].concat();
        assert!(!is_not_listed(&unread, NAME));
        assert!(!is_not_listed(&[], NAME));
        assert!(!is_not_listed(&holds(&[]), "Größe-j8f3a2c1.gcode.3mf"));
        assert!(!is_not_listed(&holds(&[]), "part.3mf"));
    }

    #[test]
    fn a_listing_gives_the_size_of_the_name_alone() {
        let lines = [
            "total 3",
            "",
            "-rw-rw-rw- 1 root root x Nov 19 18:00 part.3mf",
            "-rw-rw-rw- 1 root root 11 Nov 19 18:00 other part.3mf",
            "-rw-rw-rw-   1 root  root   22 Nov 19 18:00 part.3mf",
            "-rw-rw-rw- 1 root root 33 Nov 19 18:00 sdcard/b c.3mf",
        ]
        .map(str::to_owned);
        let size = |names| listed(&lines, names).map(|(size, _)| size);
        assert_eq!(size(["part.3mf", "part.3mf"]), Some(22));
        assert_eq!(size(["b c.3mf", "sdcard/b c.3mf"]), Some(33));
        assert_eq!(size(["c.3mf", "none"]), None);
    }

    #[test]
    fn the_port_of_a_data_connection_is_read() {
        assert_eq!(passive_port("227 Entering Passive Mode (127,0,0,1,4,1)."), Some(1025));
        assert_eq!(passive_port("227 =10,0,0,1,0,80"), Some(80));
        for wrong in ["227", "", "227 (1,2,3,4,5)", "227 (1,2,3,4,999,1)", "227 (1,2,3,4,0,0)"] {
            assert_eq!(passive_port(wrong), None, "{wrong}");
        }
    }
}
