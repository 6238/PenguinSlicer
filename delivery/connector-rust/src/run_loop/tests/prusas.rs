//! A Prusa beside the rest: its entry of the sync, its print, and what a PenguinSlicer that does not know
//! of Prusas is not told.

use super::*;
use crate::prusalink_report::{INFO, JOB as JOB_PATH, STATUS, message};
use crate::settings::PRUSA_MODEL;
use crate::sliced_file;

/// What `JOB` is called on a Prusa.
const ITS_FILE: &str = "bracket-j8f3a2c1.gcode";
/// A made-up username and password.
const LOGIN: (&str, &str) = ("maker", "made up words");
const GCODE: &[u8] = b"G28\nG1 X10\n";

fn prusa(id: &str) -> Printer {
    Printer {
        printer_ip: "192.0.2.60".into(),
        username: Some(LOGIN.0.into()),
        access_code: LOGIN.1.into(),
        printer_model: PRUSA_MODEL.into(),
        printer_found_by: "typed".into(),
        ..printer(id, "SERIAL-ONE", "Bench")
    }
}

fn with(printers: Vec<Printer>) -> Arc<World> {
    World::made(Making { settings: paired(printers), ..Making::default() })
}

/// The contract's example.
fn example(name: &str) -> Value {
    let folder = concat!(env!("CARGO_MANIFEST_DIR"), "/../../contracts/examples/connector-relay");
    serde_json::from_str(&std::fs::read_to_string(format!("{folder}/{name}")).unwrap()).unwrap()
}

/// PrusaLink's answers in that state of the file of answers, for a print of `file`.
fn answers(state: &str, file: &str) -> Value {
    const PATH: &str = concat!(env!("CARGO_MANIFEST_DIR"), "/../tests/fixtures/prusalink-answers.json");
    let answers: Value = serde_json::from_str(&std::fs::read_to_string(PATH).unwrap()).unwrap();
    let state = answers["states"].as_array().unwrap().iter().find(|own| own["name"] == state).unwrap();
    let mut said = vec![message("GET", INFO, 200, &answers["info"])];
    if state["job"].is_object() {
        let mut job = state["job"].clone();
        (job["file"]["name"], job["file"]["display_name"]) = (file.into(), file.into());
        said.push(message("GET", JOB_PATH, 200, &job));
    }
    said.push(message("GET", STATUS, 200, &state["status"]));
    said.into()
}

impl Machine {
    fn prusa_shows(&self, state: &str, file: &str) {
        *lock(&self.status) = Some(answers(state, file));
    }

    /// It takes each start and prints the file.
    fn starts_as_a_prusa(self: &Arc<Self>) {
        self.prusa_shows("idle", "");
        let me = Arc::downgrade(self);
        *lock(&self.on_start) = Box::new(move |name| {
            me.upgrade().unwrap().prusa_shows("printing", name);
            Sent::Answered { ok: true, status: 204, text: String::new() }
        });
    }
}

fn sliced() -> Vec<u8> {
    sliced_file::tests::zip(&[("Metadata/plate_1.gcode", GCODE)], 8, false)
}

fn its_job(size: usize) -> Value {
    let mut given = job(JOB);
    given["size"] = size.into();
    given
}

fn its_entry(world: &World) -> Value {
    world.synced()["printers"][0].clone()
}

fn keys(of: &Value) -> Vec<&String> {
    let mut keys: Vec<_> = of.as_object().unwrap().keys().collect();
    keys.sort();
    keys
}

#[test]
fn a_prusas_print_goes_from_the_sliced_file_to_its_ending() {
    let world = with(vec![prusa(P1)]);
    world.machine().starts_as_a_prusa();
    world.next("file", Reply::File(sliced()));
    world.answer(jobs(&[its_job(sliced().len())]));
    world.tick(1.0);
    world.tick(5.0);
    assert_eq!((world.starts(), world.code()), (1, "ok".into()));
    assert_eq!(world.acks()[0]["printer_file"], ITS_FILE);
    assert_eq!(world.machine().port.files.lock().unwrap()[ITS_FILE], GCODE);
    assert_eq!(std::fs::read_dir(world.home().join("downloads")).unwrap().count(), 0);

    let mut entry = its_entry(&world);
    let expected = &example("sync-body-prusa.json")["printers"][0];
    assert_eq!(keys(&entry), keys(expected));
    for key in [
        "kind",
        "state",
        "stage_code",
        "percent",
        "layer",
        "layers",
        "whole",
        "model",
        "found_by",
        "print_stop_answers",
        "printer_report_cut",
        "outage",
        "warning_answers_sent",
    ] {
        assert_eq!(entry[key], expected[key], "{key}");
    }
    assert_eq!((&entry["file"], &entry["job_name"]), (&ITS_FILE.into(), &ITS_FILE.into()));
    assert_eq!(entry["watching"]["job"], JOB);
    assert_eq!(keys(&entry["printer_report"].take()), keys(&expected["printer_report"]));

    // The ending is there until a sync took it, however long PrusaLink shows it.
    world.down(Some("sync"));
    world.machine().prusa_shows("finished", "");
    world.tick(5.0);
    world.machine().prusa_shows("idle", "");
    world.tick(5.0);
    world.down(None);
    world.tick(120.0);
    let told = its_entry(&world);
    assert_eq!((&told["state"], &told["file"]), (&"finished".into(), &ITS_FILE.into()));
    world.tick(120.0);
    let told = its_entry(&world);
    assert_eq!((&told["state"], &told["file"]), (&"idle".into(), &"".into()));
}

#[test]
fn a_start_that_prusalink_refuses_is_acknowledged_with_its_answer() {
    let world = with(vec![prusa(P1)]);
    world.machine().starts_as_a_prusa();
    let expected = example("ack-start-refused-prusa.json");
    let reason = expected["start_answer"]["reason"].as_str().unwrap().to_owned();
    *lock(&world.machine().on_start) =
        Box::new(move |_| Sent::Answered { ok: false, status: 409, text: reason.clone() });
    world.next("file", Reply::File(sliced()));
    world.answer(jobs(&[its_job(sliced().len())]));
    world.tick(1.0);
    let [ack] = &world.acks()[..] else { panic!("{:?}", world.acks()) };
    assert_eq!(keys(ack), keys(&expected));
    for key in ["ok", "code", "detail", "start_answer"] {
        assert_eq!(ack[key], expected[key], "{key}");
    }
}

#[test]
fn a_sliced_file_without_g_code_goes_no_further() {
    let world = with(vec![prusa(P1)]);
    world.machine().starts_as_a_prusa();
    world.answer(jobs(&[job(JOB)]));
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts()), ("delivery.job_failed", 0));
    assert_eq!(std::fs::read_dir(world.home().join("downloads")).unwrap().count(), 0);
}

#[test]
fn a_print_stop_is_told_with_what_prusalink_answered() {
    let world = with(vec![prusa(P1)]);
    let machine = world.machine();
    machine.prusa_shows("printing", ITS_FILE);
    machine.port.on_send(|_| Sent::Answered { ok: false, status: 409, text: "Not now.".into() });
    world.tick(5.0);
    world.tick(5.0);
    let watch = its_entry(&world)["watching"]["id"].clone();
    let stop = json!({"id": "s0123456789abcdef", "printer": P1, "watch": watch, "job": JOB});
    world.answer(json!({ "print_stops": [stop] }));
    world.tick(5.0);
    world.tick(5.0);
    let entry = its_entry(&world);
    assert_eq!(entry["print_stops_sent"], json!(["s0123456789abcdef"]));
    assert_eq!(
        entry["print_stop_answers"],
        json!({"id": "s0123456789abcdef", "sequence_id": null,
               "answers": [{"result": "FAIL", "reason": "409 Not now."}]})
    );
}

/// PenguinSlicer lists no `prusa_link`: it would read a Prusa's entry as a Bambu Lab printer's.
#[test]
fn a_penguinslicer_that_does_not_know_of_prusas_is_told_of_none() {
    let world = with(vec![prusa(P1), printer(P2, "SERIAL-TWO", "Shop H2S")]);
    let machine = world.machine();
    machine.starts_as_a_prusa();
    world.next("file", Reply::File(sliced()));
    world.answer(jobs(&[its_job(sliced().len())]));
    world.tick(1.0);
    assert_eq!(world.code(), "ok");
    // An earlier PenguinSlicer comes back in the middle of the print.
    let known: Vec<_> = abilities::OURS.into_iter().filter(|name| *name != "prusa_link").collect();
    lock(&world.relay).abilities = Some(known.join(","));
    let added = json!({"id": "c0123456789abcdef", "printer": "p3333333333333333", "add": true, "kind": "prusa",
        "values": {"address": "192.0.2.61", "username": LOGIN.0, "password": LOGIN.1}});
    world.answer(json!({ "connection_changes": [added] }));
    world.tick(120.0);
    world.answer(json!({}));
    machine.prusa_shows("finished", "");
    world.tick(120.0);
    machine.prusa_shows("idle", "");
    world.tick(120.0);
    let body = world.synced();
    let printers: Vec<_> = body["printers"].as_array().unwrap().iter().map(|own| &own["printer"]).collect();
    assert_eq!(printers, [P2]);
    assert!(!body.to_string().contains("c0123456789abcdef"), "{body}");
    // Both, and how the print ended, once it is listed again.
    lock(&world.relay).abilities = None;
    world.tick(120.0);
    world.tick(120.0);
    let body = world.synced();
    assert_eq!(body["printers"][0]["state"], "finished");
    let result = &body["connection_changes"][0];
    assert_eq!((&result["results"]["add"], &result["serial_end"]), (&"applied".into(), &"4242".into()));
}

#[test]
fn an_entry_of_a_kind_nobody_knows_is_left_alone() {
    let world = world();
    let odd = json!({"printer": P1, "name": "Renamed", "kind": "voron"});
    world.answer(json!({ "printers": [odd] }));
    world.tick(5.0);
    world.tick(120.0);
    assert_eq!(world.run().entry().name, "Shop H2S");
    assert_eq!(world.tell.noted("printer_kind_unknown").len(), 1);
}

#[test]
fn the_values_of_a_prusa_are_its_own_three() {
    let world = with(vec![prusa(P1)]);
    world.answer(json!({ "values_asked": [{"ask": "v0123456789abcdef", "printer": P1}] }));
    world.tick(5.0);
    world.tick(5.0);
    let expected = example("printer-values-answer-prusa.json");
    let sent = &world.sent("printer-values")[0];
    assert_eq!((keys(sent), keys(&sent["values"])), (keys(&expected), keys(&expected["values"])));
    let values = json!({"address": "192.0.2.60", "username": LOGIN.0, "password": LOGIN.1});
    assert_eq!(sent["values"], values);
}

#[test]
fn a_removed_connector_says_what_it_keeps_no_longer_by_the_kinds_of_its_printers() {
    let bambu = || printer(P2, "SERIAL-TWO", "Shop H2S");
    for (printers, secrets) in [
        (vec![bambu()], "access codes"),
        (vec![prusa(P1)], "usernames and passwords"),
        (vec![prusa(P1), bambu()], "access codes, usernames and passwords"),
    ] {
        let world = with(printers);
        let gone = json!({"error": "unpaired", "removed": true, "pairing": PAIRED_AT});
        world.next("sync", Reply::Json(403, gone));
        world.tick(1.0);
        assert_eq!(world.said(&format!("keeps the {secrets} of the printers")), 1, "{secrets}");
    }
}

#[test]
fn a_file_of_ours_is_removed_from_a_prusa() {
    let world = with(vec![prusa(P1)]);
    world.machine().prusa_shows("idle", "");
    world.machine().port.files.lock().unwrap().insert(ITS_FILE.into(), vec![1]);
    let files = [ITS_FILE, "someone_elses.gcode"].map(|file| json!({"printer": P1, "file": file}));
    world.answer(json!({ "remove": files }));
    world.tick(5.0);
    world.tick(5.0);
    assert!(world.machine().port.files.lock().unwrap().is_empty());
    assert_eq!(its_entry(&world)["removed"], json!([ITS_FILE]));
    let deleted = world.machine().port.asked().iter().filter(|one| matches!(one, Asked::Delete(..))).count();
    assert_eq!(deleted, 1);
}
