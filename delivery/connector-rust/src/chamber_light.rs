//! The chamber lights of one printer, turned on for a camera picture and put back
//! (docs/specs/2026-12-22-printer-camera-design.md, "The light").
//!
//! Only a light the printer reports `off` is turned on, and the lights turned on are **owed**: the debt
//! is on the disk before the first command goes, and ends when the printer reports them off again.
//! A debt that could not be paid (the printer out of reach, this program ended) is paid later: by
//! `put_back` again, or at the next start from the note. It is given up, the light left as it is,
//! once it is older than `LIGHT_OWED_S` or was tried `LIGHT_TRIES` times: by then someone may have
//! turned the light on for themselves.
//!
//! The note `light-<printer>.json` has the form of the Python connector's, so each pays the
//! other's debt.

use std::collections::BTreeSet;
use std::fs;
use std::io::{ErrorKind, Read, Write};
use std::path::{Path, PathBuf};
use std::sync::Arc;

use serde_json::{Map, Value, json};

use crate::limits;
use crate::ports::Clock;
use crate::printer_link::PrinterLink;
use crate::printer_values::{
    LIGHT_AGAIN_S, LIGHT_OFF, LIGHT_OFF_S, LIGHT_ON, LIGHT_ON_S, LIGHT_OWED_S, LIGHT_SETTLE_S, LIGHT_TRIES,
    LIGHTS,
};
use crate::python_json;

/// How often the report is looked at while waiting for it.
const LOOK_S: f64 = 0.25;

/// What the light needs of a printer: `PrinterLink` has both.
pub trait Lamp: Send + Sync {
    /// The printer's report as it is now. None while the printer is not connected.
    fn report(&self) -> Option<Map<String, Value>>;
    /// Send the light's command, `Command::Light`. True when it left.
    fn switch_light(&self, light: &'static str, on: bool) -> bool;
}

impl Lamp for PrinterLink {
    fn report(&self) -> Option<Map<String, Value>> {
        let report = self.current_report();
        (!report.is_empty()).then(|| (*report).clone())
    }

    fn switch_light(&self, light: &'static str, on: bool) -> bool {
        PrinterLink::switch_light(self, light, on).left()
    }
}

/// The light of a picture, in the contract's words.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Lit {
    AsItWas,
    TurnedOn,
    StayedOff,
}

impl Lit {
    pub fn word(self) -> &'static str {
        match self {
            Self::AsItWas => "as_it_was",
            Self::TurnedOn => "turned_on",
            Self::StayedOff => "off",
        }
    }
}

/// What the report says of a light: `on`, `off`, another word, or nothing.
fn reported(report: Option<&Map<String, Value>>, light: &str) -> Option<String> {
    let lights = report?.get("lights_report")?.as_array()?;
    // The last of a name, as the Python connector reads them.
    let own = lights.iter().rev().find(|one| one["node"] == light)?;
    own["mode"].as_str().map(str::to_owned)
}

/// The ids of the printers with a note in `home`: lights an earlier run left on.
pub fn owed_notes(home: &Path) -> BTreeSet<String> {
    let names = fs::read_dir(home).into_iter().flatten().flatten().map(|file| file.file_name());
    let id = |name: std::ffi::OsString| {
        let id = name.to_str()?.strip_prefix("light-")?.strip_suffix(".json")?;
        let digits = id.strip_prefix('p')?;
        let hex = |byte: u8| matches!(byte, b'0'..=b'9' | b'a'..=b'f');
        (digits.len() == 16 && digits.bytes().all(hex)).then(|| id.to_owned())
    };
    names.filter_map(id).collect()
}

/// The note of a printer's debt.
struct Note(PathBuf);

impl Note {
    fn of(home: &Path, printer: &str) -> Self {
        Self(home.join(format!("light-{printer}.json")))
    }

    /// The lights owed and when they were turned on. One with no time is too old to be paid.
    fn read(&self) -> (Vec<&'static str>, f64) {
        let read = || -> Option<_> {
            let mut text = String::new();
            fs::File::open(&self.0).ok()?.take(4096).read_to_string(&mut text).ok()?;
            let note: Value = serde_json::from_str(&text).ok()?;
            let named = note.get("turned_on")?.as_array()?;
            let lights: Vec<_> =
                LIGHTS.into_iter().filter(|light| named.iter().any(|one| one == light)).collect();
            Some((lights, note.get("at").and_then(Value::as_f64).unwrap_or(0.0)))
        };
        read().unwrap_or_default()
    }

    /// Write the debt, or remove the note when there is none. False when the note is not so.
    fn write(&self, owed: &[&str], at: f64) -> bool {
        if owed.is_empty() {
            return match fs::remove_file(&self.0) {
                Ok(()) => true,
                Err(error) => error.kind() == ErrorKind::NotFound,
            };
        }
        // Whole or not at all, and on the disk before the first command goes.
        let beside = self.0.with_extension("json.tmp");
        let write = || {
            let mut file = fs::File::create(&beside)?;
            file.write_all(python_json::text(&json!({"turned_on": owed, "at": at})).as_bytes())?;
            file.sync_all()?;
            fs::rename(&beside, &self.0)
        };
        write().is_ok()
    }
}

/// The printer is no longer this printer connector's: its debt goes with it.
pub fn forget(home: &Path, printer: &str) {
    Note::of(home, printer).write(&[], 0.0);
}

pub struct ChamberLight {
    clock: Arc<dyn Clock>,
    note: Note,
    owed: Vec<&'static str>,
    /// When the lights owed were last turned on, on the computer's clock.
    at: f64,
    tries: u32,
}

impl ChamberLight {
    /// With the debt an earlier run left in `home`, if any.
    pub fn new(home: &Path, printer: &str, clock: Arc<dyn Clock>) -> Self {
        let note = Note::of(home, printer);
        let (owed, at) = note.read();
        Self { clock, note, owed, at, tries: 0 }
    }

    pub fn owes(&self) -> bool {
        !self.owed.is_empty()
    }

    /// Nothing is owed any more.
    fn settle(&mut self) {
        self.owed.clear();
        self.note.write(&[], self.at);
    }

    /// Turn on each light reported off, and wait until the printer reports it on.
    pub fn turn_on(&mut self, lamp: &dyn Lamp) -> Lit {
        let report = lamp.report();
        let mut dark = LIGHTS.to_vec();
        dark.retain(|light| reported(report.as_ref(), light).as_deref() == Some(LIGHT_OFF));
        if dark.is_empty() {
            return if self.owes() { Lit::TurnedOn } else { Lit::AsItWas };
        }
        let mut owed = LIGHTS.to_vec();
        owed.retain(|light| self.owed.contains(light) || dark.contains(light));
        (self.at, self.tries) = (self.clock.wall(), 0);
        if !self.note.write(&owed, self.at) {
            // With no note a light left on would stay on for good: it is not touched.
            return Lit::StayedOff;
        }
        self.owed = owed;
        if !self.switched(lamp, &dark, true, limits::seconds(LIGHT_ON_S)) {
            return Lit::StayedOff;
        }
        self.clock.pause(LIGHT_SETTLE_S);
        Lit::TurnedOn
    }

    /// Say once that the lights owed go off, without waiting: the picture is sent meanwhile, and
    /// `put_back` sees to the rest.
    pub fn begin_to_put_back(&self, lamp: &dyn Lamp) {
        for light in &self.owed {
            lamp.switch_light(light, false);
        }
    }

    /// Whether the debt was too old, or tried too often, and is now dropped. A computer's clock set
    /// back since makes it too old as well.
    pub fn gave_up(&mut self) -> bool {
        let age = self.clock.wall() - self.at;
        if !self.owes() || ((0.0..limits::seconds(LIGHT_OWED_S)).contains(&age) && self.tries < LIGHT_TRIES) {
            return false;
        }
        self.settle();
        true
    }

    /// Turn off the lights owed, and wait until the printer reports them off. True when nothing is
    /// owed any more; else the debt stays, here and in the note.
    pub fn put_back(&mut self, lamp: &dyn Lamp) -> bool {
        self.tries += 1;
        if self.owes() && self.switched(lamp, &self.owed, false, limits::seconds(LIGHT_OFF_S)) {
            self.settle();
        }
        !self.owes()
    }

    /// Send the command until the report shows every light so. To turn off, each is told so at least
    /// once, since a report that shows it off may be older than the command that turned it on.
    fn switched(&self, lamp: &dyn Lamp, lights: &[&'static str], on: bool, wait_s: f64) -> bool {
        let mode = if on { LIGHT_ON } else { LIGHT_OFF };
        let (began, mut said_at, mut told) = (self.clock.now(), None, BTreeSet::new());
        loop {
            let (now, report) = (self.clock.now(), lamp.report());
            let mut left = lights.to_vec();
            left.retain(|light| {
                reported(report.as_ref(), light).as_deref() != Some(mode) || !(on || told.contains(light))
            });
            if left.is_empty() {
                return true;
            }
            if now - began >= wait_s {
                return false;
            }
            if said_at.is_none_or(|at| now - at >= LIGHT_AGAIN_S) {
                said_at = Some(now);
                told.extend(left.into_iter().filter(|light| lamp.switch_light(light, on)));
            }
            self.clock.pause(LOOK_S);
        }
    }
}

#[cfg(test)]
pub(crate) mod tests {
    use std::sync::Mutex;

    use super::*;
    use crate::fakes::FakeClock;

    pub const PRINTER: &str = "p00000000000000a1";
    pub const ON: [(&str, bool); 2] = [(LIGHTS[0], true), (LIGHTS[1], true)];
    pub const OFF: [(&str, bool); 2] = [(LIGHTS[0], false), (LIGHTS[1], false)];

    /// A folder of the test's own, gone with it.
    pub struct Home(pub PathBuf);

    impl Home {
        pub fn made() -> Self {
            let name = format!("connector-light-{:016x}", getrandom::u64().unwrap());
            let home = std::env::temp_dir().join(name);
            fs::create_dir(&home).unwrap();
            Self(home)
        }

        pub fn note(&self, text: &str) {
            fs::write(self.0.join(format!("light-{PRINTER}.json")), text).unwrap();
        }

        pub fn owed(&self) -> Vec<String> {
            owed_notes(&self.0).into_iter().collect()
        }
    }

    impl Drop for Home {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.0);
        }
    }

    /// Two chamber lights that follow a command half a second later.
    pub struct FakeLamp {
        clock: Arc<FakeClock>,
        pub state: Mutex<State>,
    }

    pub struct State {
        pub modes: [Option<&'static str>; 2],
        pub obeys: bool,
        pub connected: bool,
        pub sent: Vec<(&'static str, bool)>,
        coming: Vec<(f64, usize, &'static str)>,
    }

    impl FakeLamp {
        pub fn new(clock: &Arc<FakeClock>) -> Arc<Self> {
            let (modes, sent, coming) = ([Some(LIGHT_OFF); 2], vec![], vec![]);
            let state = State { modes, obeys: true, connected: true, sent, coming };
            Arc::new(Self { clock: clock.clone(), state: Mutex::new(state) })
        }

        pub fn set(&self, modes: [Option<&'static str>; 2]) {
            self.state.lock().unwrap().modes = modes;
        }

        /// The lights as they are now.
        pub fn modes(&self) -> [Option<&'static str>; 2] {
            let (now, mut state) = (self.clock.now(), self.state.lock().unwrap());
            for (at, which, mode) in std::mem::take(&mut state.coming) {
                if at <= now {
                    state.modes[which] = Some(mode);
                } else {
                    state.coming.push((at, which, mode));
                }
            }
            state.modes
        }

        pub fn sent(&self) -> Vec<(&'static str, bool)> {
            self.state.lock().unwrap().sent.clone()
        }
    }

    impl Lamp for FakeLamp {
        fn report(&self) -> Option<Map<String, Value>> {
            let modes = self.modes();
            let light = |at: usize| json!({"node": LIGHTS[at], "mode": modes[at]});
            let work = json!({"node": "work_light", "mode": "flashing"});
            let report = json!({"lights_report": [light(0), light(1), work]});
            self.state.lock().unwrap().connected.then(|| report.as_object().unwrap().clone())
        }

        fn switch_light(&self, light: &'static str, on: bool) -> bool {
            let (now, mut state) = (self.clock.now(), self.state.lock().unwrap());
            if !state.connected {
                return false;
            }
            state.sent.push((light, on));
            if state.obeys {
                let which = LIGHTS.iter().position(|own| *own == light).unwrap();
                state.coming.push((now + 0.5, which, if on { LIGHT_ON } else { LIGHT_OFF }));
            }
            true
        }
    }

    fn bench() -> (Arc<FakeClock>, Arc<FakeLamp>, Home) {
        let clock = FakeClock::new();
        (clock.clone(), FakeLamp::new(&clock), Home::made())
    }

    #[test]
    fn a_light_that_is_off_is_turned_on_and_put_back() {
        let (clock, lamp, home) = bench();
        let mut light = ChamberLight::new(&home.0, PRINTER, clock);
        assert_eq!(light.turn_on(&*lamp), Lit::TurnedOn);
        assert_eq!((lamp.modes(), home.owed()), ([Some("on"); 2], vec![PRINTER.to_owned()]));
        assert!(light.put_back(&*lamp));
        assert_eq!((lamp.modes(), home.owed()), ([Some("off"); 2], vec![]));
        assert_eq!(lamp.sent(), [ON, OFF].concat());
    }

    #[test]
    fn the_note_is_on_the_disk_before_the_first_command_in_the_python_connectors_form() {
        let (clock, lamp, home) = bench();
        lamp.state.lock().unwrap().obeys = false;
        let file = home.0.join(format!("light-{PRINTER}.json"));
        let (at, seen) = (file.clone(), Arc::new(Mutex::new(Vec::new())));
        let see = seen.clone();
        clock.in_sleep(move |_| see.lock().unwrap().push(fs::read_to_string(&at).unwrap()));
        let mut light = ChamberLight::new(&home.0, PRINTER, clock.clone());
        assert_eq!(light.turn_on(&*lamp), Lit::StayedOff);
        assert_eq!(
            seen.lock().unwrap()[0],
            r#"{"turned_on": ["chamber_light", "chamber_light2"], "at": 1766500000.0}"#
        );
    }

    #[test]
    fn a_light_that_is_on_or_not_known_is_left_alone() {
        for mode in [Some("on"), Some("flashing"), None] {
            let (clock, lamp, home) = bench();
            lamp.set([mode; 2]);
            let mut light = ChamberLight::new(&home.0, PRINTER, clock);
            assert_eq!(light.turn_on(&*lamp), Lit::AsItWas);
            assert!(light.put_back(&*lamp) && lamp.sent().is_empty());
        }
    }

    #[test]
    fn a_light_that_does_not_turn_on_is_still_told_to_go_off() {
        let (clock, lamp, home) = bench();
        lamp.state.lock().unwrap().obeys = false;
        let mut light = ChamberLight::new(&home.0, PRINTER, clock);
        assert_eq!(light.turn_on(&*lamp), Lit::StayedOff);
        // On at once and 3 s later, since the report never showed it.
        assert_eq!(lamp.sent(), [ON, ON].concat());
        assert!(light.put_back(&*lamp));
        assert_eq!(lamp.sent()[4..], OFF);
    }

    #[test]
    fn a_lost_connection_leaves_the_debt_for_the_next_start() {
        let (clock, lamp, home) = bench();
        let mut light = ChamberLight::new(&home.0, PRINTER, clock.clone());
        light.turn_on(&*lamp);
        lamp.state.lock().unwrap().connected = false;
        assert!(!light.put_back(&*lamp));
        assert_eq!(home.owed(), [PRINTER]);
        lamp.state.lock().unwrap().connected = true;
        let mut next = ChamberLight::new(&home.0, PRINTER, clock);
        assert!(next.put_back(&*lamp));
        assert_eq!((lamp.modes(), home.owed()), ([Some("off"); 2], vec![]));
    }

    #[test]
    fn with_no_place_for_its_note_no_light_is_switched() {
        let (clock, lamp, home) = bench();
        let mut light = ChamberLight::new(&home.0.join("no-folder"), PRINTER, clock);
        assert_eq!(light.turn_on(&*lamp), Lit::StayedOff);
        assert!(lamp.sent().is_empty() && !light.owes());
    }

    #[test]
    fn a_note_that_cannot_be_read_owes_nothing() {
        for text in ["", "[]", r#"{"turned_on": 3}"#, r#"{"turned_on": ["heater"]}"#] {
            let (clock, _, home) = bench();
            home.note(text);
            assert!(!ChamberLight::new(&home.0, PRINTER, clock).owes(), "{text}");
        }
    }

    #[test]
    fn the_tries_of_a_debt_have_a_ceiling_of_their_own() {
        let (clock, lamp, home) = bench();
        let mut light = ChamberLight::new(&home.0, PRINTER, clock.clone());
        light.turn_on(&*lamp);
        lamp.state.lock().unwrap().obeys = false;
        let mut tries = 0;
        while !light.gave_up() {
            assert!(!light.put_back(&*lamp));
            tries += 1;
            // So that its age alone never ends it.
            clock.set_wall(light.at);
        }
        assert_eq!((tries, light.owes()), (LIGHT_TRIES, false));
    }

    #[test]
    fn only_a_printers_own_note_is_one() {
        let home = Home::made();
        for name in
            ["light-p1.json", "light-x0000000000000001.json", "light-p00000000000000A1.json", "config.toml"]
        {
            fs::write(home.0.join(name), "").unwrap();
        }
        assert!(home.owed().is_empty() && owed_notes(&home.0.join("no-folder")).is_empty());
    }
}
