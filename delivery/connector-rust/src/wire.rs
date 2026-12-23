//! The Rust end of the wire between the harness and a connector's process
//! (docs/plans/2026-12-23-rust-connector-plan.md, "The wire"). Only the test build has it.
//!
//! Built so far: `hello`, `open`, `close`, the clock, and a `tick` that does nothing. No question
//! is asked yet, `connect` among them, so no two commands are ever open at once and no line may
//! bring an event of a printer.

use std::io::{BufRead, Write};
use std::path::PathBuf;

use serde_json::{Value, json};

use crate::commands::RUN_TWICE;
use crate::run_lock::RunLock;
use crate::settings::{self, NotRead, Settings};

const WIRE: u64 = 1;
/// A mistake on the wire, seen at once.
pub const WRONG: u8 = 70;
const FAILED: u8 = 1;

/// The harness's clock. Between two lines time stands still, and nothing reads another.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Clock {
    pub now: f64,
    pub wall: f64,
}

/// The connector the harness opened.
struct Opened {
    _lock: RunLock,
    _settings: Option<Settings>,
}

/// Speak the wire until `close`; the process's status. What goes wrong is said to `errors`.
pub fn speak(lines: impl BufRead, mut out: impl Write, mut errors: impl Write) -> u8 {
    match exchange(lines, &mut out) {
        Ok(status) => status,
        Err(wrong) => {
            let _ = writeln!(errors, "the wire: {wrong}");
            WRONG
        }
    }
}

fn exchange(lines: impl BufRead, out: &mut impl Write) -> Result<u8, String> {
    let mut clock = Clock::default();
    let mut opened: Option<Opened> = None;
    let mut last = 0;
    write(out, &json!({"tell": "hello", "wire": WIRE, "connector": "rust"}))?;
    for line in lines.lines() {
        let line = line.map_err(|error| error.to_string())?;
        let message: Value = serde_json::from_str(&line).map_err(|_| "a line that is not JSON".to_owned())?;
        let Some(command) = message.get("do") else { return Err("a line with no command".to_owned()) };
        let n = message.get("n").and_then(Value::as_u64).filter(|n| *n == last + 1);
        last = n.ok_or("a command whose number does not follow the last one's")?;
        clock = read_clock(&message, clock)?;
        if message.get("events").is_some() {
            return Err("an event of a printer that is not connected".to_owned());
        }
        match command.as_str() {
            Some("open") if opened.is_none() => match open(&message, out)? {
                Some(connector) => opened = Some(connector),
                None => return Ok(FAILED),
            },
            Some("open") => return Err("a second open".to_owned()),
            Some("tick" | "addition" | "close") if opened.is_none() => {
                return Err(format!("{command} before open"));
            }
            Some("tick") => {}
            Some("addition") => {
                write(out, &json!({"done": last, "ran": false}))?;
                continue;
            }
            Some("close") => {
                drop(opened);
                write(out, &json!({"done": last}))?;
                return Ok(0);
            }
            _ => return Err(format!("no command {command}")),
        }
        write(out, &json!({"done": last}))?;
    }
    Err("the harness went away without close".to_owned())
}

fn write(out: &mut impl Write, message: &Value) -> Result<(), String> {
    writeln!(out, "{message}").and_then(|()| out.flush()).map_err(|error| error.to_string())
}

fn read_clock(message: &Value, before: Clock) -> Result<Clock, String> {
    let part = |key: &str| message.get(key).and_then(Value::as_f64).ok_or(format!("a command with no {key}"));
    let clock = Clock { now: part("now")?, wall: part("wall")? };
    if clock.now < before.now { Err("a clock that went back".to_owned()) } else { Ok(clock) }
}

/// Start from the settings folder, as `run` does; None when another connector runs there.
fn open(message: &Value, out: &mut impl Write) -> Result<Option<Opened>, String> {
    if message.get("wire").and_then(Value::as_u64) != Some(WIRE) {
        return Err(format!("this is wire {WIRE}, and the harness speaks another"));
    }
    let home = PathBuf::from(message.get("home").and_then(Value::as_str).ok_or("open with no home")?);
    let Ok(lock) = RunLock::take(&home) else {
        write(out, &json!({"tell": "line", "text": RUN_TWICE, "screen": true}))?;
        return Ok(None);
    };
    let settings = match settings::read(&home) {
        Ok(settings) => Some(settings),
        Err(NotRead::NotThere) => None,
        Err(error) => return Err(format!("the settings cannot be read: {error}")),
    };
    Ok(Some(Opened { _lock: lock, _settings: settings }))
}
