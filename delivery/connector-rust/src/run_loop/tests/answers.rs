use std::sync::Barrier;

use super::*;
use crate::relay_client::PrintStop;

const STOP: &str = "s0123456789abcdef";
const ANSWER: &str = "a0123456789abcdef";
const MARK: &str = "0300400C00020001";
const ERROR: i64 = 0x0300_400C;

fn two_printers() -> Arc<World> {
    let of = vec![printer(P1, "SERIAL-ONE", "One"), printer(P2, "SERIAL-TWO", "Two")];
    World::made(Making { settings: paired(of), ..Making::default() })
}

fn watch(world: &World) -> String {
    world.run().sighting.sight().watch.unwrap().id
}

fn stop(watch: Value) -> Value {
    json!([{"id": STOP, "watch": watch, "job": JOB, "printer": P1}])
}

/// What the printer was sent but for starts.
fn commands(world: &World) -> Vec<Command> {
    let is_start = |command: &Command| matches!(command, Command::Start { .. });
    world.machine().port.sent().into_iter().filter(|command| !is_start(command)).collect()
}

/// The printer waits at a warning, and is asked to go on.
fn warned() -> (Arc<World>, Value) {
    let world = world();
    let mut shown = status("PAUSE", OURS);
    shown["print_error"] = ERROR.into();
    shown["err"] = MARK.into();
    shown["job_id"] = "77".into();
    *lock(&world.machine().status) = Some(shown);
    world.tick(1.0);
    let answer = json!([{"id": ANSWER, "watch": watch(&world), "answer": "ignore", "print_error": ERROR,
                         "mark": MARK, "printer": P1}]);
    (world, answer)
}

fn held_why(world: &World) -> Vec<Value> {
    world.tell.noted("warning_answer_held").iter().map(|note| note["why"].clone()).collect()
}

#[test]
fn a_connector_started_again_sends_no_stop() {
    let world = world();
    world.machine().shows("RUNNING", OURS);
    world.tick(1.0);
    let before = watch(&world);
    let again = World::made(Making { folder: world.folder.clone(), numbers: vec![0.5], ..Making::default() });
    again.machine().shows("RUNNING", OURS);
    // Its ids are drawn anew: past the earlier process's.
    again.machine().shows("PAUSE", "vase.gcode.3mf");
    again.tick(1.0);
    again.machine().shows("RUNNING", OURS);
    again.tick(1.0);
    assert_ne!(watch(&again), before);
    // Named the earlier process's watch, or no watch at all.
    for named in [json!(before), json!(null)] {
        again.answer(json!({"print_stops": stop(named)}));
        again.tick(10.0);
        again.answer(json!({}));
        again.tick(10.0);
    }
    assert!(commands(&again).is_empty());
    assert_eq!(again.synced()["printers"][0]["print_stops_sent"], json!([]));
    assert_eq!(again.tell.noted("print_stop_held").len(), 2);
}

#[test]
fn a_stop_sent_holds_every_later_answer_of_that_print() {
    let (world, answer) = warned();
    world.answer(json!({"print_stops": stop(watch(&world).into()), "warning_answers": answer}));
    world.tick(5.0);
    world.tick(5.0);
    assert!(matches!(commands(&world)[..], [Command::Stop { .. }]));
    assert_eq!(held_why(&world), ["stop_sent"]);
    assert_eq!(world.synced()["printers"][0]["print_stops_sent"], json!([STOP]));
    // Another answer, given once the stop is no longer.
    let mut later = answer;
    later[0]["id"] = "a1111111111111111".into();
    world.answer(json!({ "warning_answers": later }));
    world.tick(5.0);
    assert_eq!((commands(&world).len(), held_why(&world).len()), (1, 2));
}

#[test]
fn a_stop_counts_as_sent_only_when_it_left_and_is_never_sent_again() {
    for (sent, named) in
        [(Sent::Left, json!([STOP])), (Sent::No, json!([])), (Sent::MayHaveLeft("late".into()), json!([]))]
    {
        let world = world();
        world.machine().shows("RUNNING", OURS);
        world.tick(1.0);
        let left = sent == Sent::Left;
        world.machine().port.on_send(move |_| sent.clone());
        world.answer(json!({"print_stops": stop(watch(&world).into())}));
        (0..3).for_each(|_| world.tick(5.0));
        assert_eq!(commands(&world).len(), 1);
        assert_eq!(world.synced()["printers"][0]["print_stops_sent"], named);
        assert_eq!(world.said("Stopping the print, as asked in PenguinSlicer."), usize::from(left));
    }
}

#[test]
fn a_warning_answer_counts_as_sent_unless_nothing_went() {
    for (sent, went) in [(Sent::Left, true), (Sent::MayHaveLeft("late".into()), true), (Sent::No, false)] {
        let (world, answer) = warned();
        world.machine().port.on_send(move |_| sent.clone());
        world.answer(json!({ "warning_answers": answer }));
        (0..3).for_each(|_| world.tick(5.0));
        let [Command::AnswerWarning { print_error: ERROR, job_id, .. }] = &commands(&world)[..] else {
            panic!("{:?}", commands(&world))
        };
        assert_eq!(job_id, "77");
        let entry = &world.synced()["printers"][0];
        assert_eq!(entry["warning_answers_sent"], if went { json!([ANSWER]) } else { json!([]) });
        let held = json!([{"id": ANSWER, "why": "not_handed_over"}]);
        assert_eq!(entry["warning_answers_held"], if went { json!([]) } else { held });
        assert_eq!(world.run().state().answered_pause(), went);
    }
}

#[test]
fn a_pause_the_printer_left_may_come_back_and_be_answered() {
    let (world, answer) = warned();
    world.answer(json!({ "warning_answers": answer }));
    world.tick(5.0);
    assert!(world.run().state().answered_pause());
    world.answer(json!({}));
    world.machine().shows("RUNNING", OURS);
    world.tick(5.0);
    assert!(!world.run().state().answered_pause());
}

#[test]
fn the_printers_reply_goes_with_a_sync_at_once() {
    let (world, answer) = warned();
    world.answer(json!({"holds": true, "warning_answers": answer}));
    world.tick(10.0);
    world.tick(10.0);
    let [Command::AnswerWarning { sequence, .. }] = &commands(&world)[..] else { panic!("no answer") };
    let sequence = sequence.to_string();
    let syncs = world.sent("sync").len();
    world.machine().port.reports(
        &json!({"print": {"command": "ignore", "result": "FAIL", "reason": "no", "sequence_id": sequence}}),
    );
    world.tick(1.0);
    assert_eq!(world.sent("sync").len(), syncs + 1);
    let replies = &world.synced()["printers"][0]["warning_answer_replies"];
    assert_eq!((&replies["id"], &replies["sequence_id"]), (&json!(ANSWER), &json!(sequence)));
    assert_eq!(replies["answers"][0]["result"], "FAIL");
}

#[test]
fn a_penguinslicer_of_before_is_sent_no_key_it_does_not_know() {
    let world = world();
    lock(&world.relay).abilities = Some(String::new());
    world.tick(1.0);
    world.tick(5.0);
    let entry = &world.synced()["printers"][0];
    let keys = [
        "watching",
        "print_stops_sent",
        "print_stop_answers",
        "warning_answers_sent",
        "warning_answers_held",
        "warning_answer_replies",
        "removed",
    ];
    assert!(keys.iter().all(|key| entry.get(key).is_none()), "{entry}");
    world.answer(jobs(&[job(JOB)]));
    world.tick(5.0);
    assert_eq!((world.code().as_str(), world.acks()[0].get("printer_file")), ("ok", None));
}

// -- files to remove ------------------------------------------------------------------------------------

fn remove(file: &str) -> Value {
    json!({"remove": [{"printer": P1, "file": file}]})
}

fn deletes(world: &World) -> usize {
    world.machine().port.asked().iter().filter(|asked| matches!(asked, Asked::Delete(_))).count()
}

#[test]
fn a_named_file_is_removed_only_while_the_printer_is_free() {
    let world = world();
    world.machine().port.files.lock().unwrap().insert(OURS.into(), vec![]);
    world.machine().shows("RUNNING", "vase.gcode.3mf");
    world.answer(remove(OURS));
    world.tick(1.0);
    world.tick(10.0);
    assert_eq!(deletes(&world), 0);
    // Quiet, so what it does now is not known.
    world.machine().shows("FINISH", "vase.gcode.3mf");
    world.tick(1.0);
    assert_eq!(deletes(&world), 1);
    world.tick(5.0);
    assert_eq!((deletes(&world), &world.synced()["printers"][0]["removed"]), (1, &json!([OURS])));

    let quiet = self::world();
    quiet.answer(remove(OURS));
    quiet.machine().is_quiet();
    quiet.tick(60.0);
    assert_eq!(deletes(&quiet), 0);
}

#[test]
fn no_file_is_removed_while_a_delivery_job_runs() {
    // The job is under way and has started nothing: the printer reads as free.
    let world = World::made(Making { held_jobs: true, ..Making::default() });
    world.answer(jobs(&[job(JOB)]));
    world.tick(1.0);
    world.answer(remove("vase-j7e2b1d0.gcode.3mf"));
    (0..3).for_each(|_| world.tick(5.0));
    assert_eq!(deletes(&world), 0);
    assert!(world.runners.named("printer's jobs").release());
    world.machine().shows("FINISH", OURS);
    world.tick(5.0);
    assert_eq!(deletes(&world), 1);
}

#[test]
fn a_file_is_kept_while_a_start_is_unsettled_or_its_note_names_it() {
    use crate::start_record::{Note, Phase, save};
    let world = world();
    world.answer(remove(OURS));
    let of = Started { job: OTHER_JOB.into(), name: "old.gcode.3mf".into() };
    let hold = StartHold::rebuilt(Some(of), world.clock.now(), 0.0, &Timing::default());
    world.run().state().hold = Some(hold);
    world.tick(1.0);
    assert_eq!(deletes(&world), 0);
    world.run().state().hold = None;
    let path = world.home().join(format!("start-{P1}.json"));
    let note = Note { job: JOB.into(), name: OURS.into(), printer: "SERIAL-ONE".into(), phase: Phase::Sent };
    save(&path, &note, 1.0).unwrap();
    world.tick(5.0);
    std::fs::write(&path, "cut sho").unwrap();
    world.tick(5.0);
    assert_eq!(deletes(&world), 0);
    std::fs::remove_file(&path).unwrap();
    world.tick(5.0);
    assert_eq!(deletes(&world), 1);
}

use crate::start_hold::{StartHold, Started};

#[test]
fn a_name_the_connector_does_not_write_is_refused_and_one_unconfirmed_is_tried_again() {
    let world = world();
    world.answer(remove("../timelapse/video.mp4"));
    (0..3).for_each(|_| world.tick(5.0));
    assert_eq!((deletes(&world), world.tell.noted("file_removed").len()), (0, 1));
    assert_eq!(world.tell.noted("file_removed")[0]["outcome"], "refused_name");

    world.machine().port.on_delete(|_| (Removal::Unconfirmed, "no answer".into()));
    world.answer(remove(OURS));
    world.tick(5.0);
    assert_eq!(world.synced()["printers"][0]["removed"], json!([]));
    let tried = deletes(&world);
    (0..600).for_each(|_| world.tick(1.0));
    assert!(deletes(&world) > tried);
}

#[test]
fn a_file_its_cancelled_job_removed_is_told_as_gone_and_not_asked_about_again() {
    let world = world();
    world.answer(jobs(&[job(JOB)]));
    world.down(Some("start"));
    world.after(20.0, |world| {
        let mut given = job(JOB);
        given["cancel"] = true.into();
        world.answer(jobs(&[given]));
    });
    world.tick(1.0);
    assert_eq!((world.code().as_str(), deletes(&world)), ("delivery.cancelled", 1));
    // An answer from before the acknowledgement does not name it yet.
    world.answer(json!({}));
    world.tick(5.0);
    world.answer(remove(OURS));
    world.tick(5.0);
    world.tick(5.0);
    assert_eq!((deletes(&world), &world.synced()["printers"][0]["removed"]), (1, &json!([OURS])));
}

#[test]
fn a_file_that_cannot_be_removed_is_tried_by_the_retry_policy_and_keeps_no_other_waiting() {
    let world = world();
    let other = OURS.replace(JOB, OTHER_JOB);
    let gone = other.clone();
    world.machine().port.on_delete(move |name| match name == gone {
        true => (Removal::Removed, "250 done".into()),
        false => (Removal::Unconfirmed, "550 Delete operation failed.".into()),
    });
    let file = |name: &str| json!({"printer": P1, "file": name});
    world.answer(json!({"remove": [file(OURS), file(&other)]}));
    // The passes of the printer seen on Fri 2027-01-01.
    world.tick(2.8);
    world.tick(2.8);
    let asked = |name: &str| {
        world.machine().port.asked().iter().filter(|one| **one == Asked::Delete(name.to_owned())).count()
    };
    assert_eq!((asked(OURS), asked(&other)), (1, 1));
    (0..20).for_each(|_| world.tick(2.8));
    assert!((5..=12).contains(&asked(OURS)), "{}", asked(OURS));
    (0..200).for_each(|_| world.tick(2.8));
    let before = asked(OURS);
    // At the longest wait, over ten minutes.
    (0..215).for_each(|_| world.tick(2.8));
    assert!((8..=12).contains(&(asked(OURS) - before)), "{}", asked(OURS) - before);
    assert_eq!(asked(&other), 1);
}

#[test]
fn a_job_that_comes_during_a_removal_waits_for_its_end() {
    let world = world();
    let me = Arc::downgrade(&world);
    world.machine().port.on_delete(move |_| {
        // What a held sync's thread does meanwhile.
        let world = me.upgrade().unwrap();
        world.run().offer(job(JOB));
        assert!(world.sent("file").is_empty());
        (Removal::Removed, "250 done".into())
    });
    world.answer(remove(OURS.replace(JOB, OTHER_JOB).as_str()));
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts()), ("ok", 1));
}

// -- several printers -----------------------------------------------------------------------------------

#[test]
fn each_item_goes_to_its_printer_and_the_screen_names_it() {
    let world = two_printers();
    let mut second = job(JOB);
    second["printer"] = P2.into();
    let mut strange = job("jaaaaaaa");
    strange["printer"] = "p9999999999999999".into();
    let mut nobodys = job("jbbbbbbb");
    nobodys.as_object_mut().unwrap().remove("printer");
    world.answer(jobs(&[second, strange, nobodys]));
    world.tick(1.0);
    world.tick(5.0);
    assert_eq!(world.machine_of("SERIAL-TWO").port.sent().len(), 1);
    assert_eq!((world.machine().port.sent().len(), world.acks().len()), (0, 1));
    assert_eq!(world.said("A print for Two arrived from PenguinSlicer."), 1);
    assert_eq!(world.tell.noted("job_for_printer_not_held").len(), 2);
}

#[test]
fn a_name_changed_in_penguinslicer_is_kept_and_said() {
    let world = world();
    world.answer(json!({"connector_name": "Shop", "printers": [{"printer": P1, "name": "Big one"}]}));
    world.tick(1.0);
    assert_eq!((world.saved().printers[0].name.as_str(), world.run().name()), ("Big one", "Big one".into()));
    world.answer(json!({"connector_name": "Garage"}));
    world.tick(5.0);
    assert_eq!(world.said("PenguinSlicer now names this printer connector Garage."), 1);
    assert_eq!(world.said("PenguinSlicer now names this printer connector"), 1);
}

#[test]
fn a_printer_to_forget_goes_with_its_files_before_one_is_added() {
    let world = world();
    let last = last_connection::path_in(&world.home(), P1);
    std::fs::write(&last, "{}").unwrap();
    let values = json!({"serial": "SERIALNEW", "address": "192.0.2.9", "access_code": "55667788"});
    let addition = json!({"id": "c0123456789abcdef", "add": true, "printer": P2, "values": values});
    world.answer(json!({"forget": [P1], "connection_changes": [addition]}));
    world.tick(1.0);
    assert!(!last.exists());
    assert_eq!(world.said("Shop H2S was removed in PenguinSlicer."), 1);
    world.answer(json!({}));
    world.tick(1.0);
    let ids: Vec<_> = world.saved().printers.iter().map(|own| own.printer.clone()).collect();
    assert_eq!((ids, world.run_loop.runs().len()), (vec![P2.to_owned()], 1));
    // It is connected to, and its result told at once.
    let asked = world.machine_of("SERIALNEW").port.asked();
    assert!(matches!(asked[0], Asked::Connect(_)));
    world.tick(1.0);
    let told =
        world.sent("sync").iter().any(|body| body["connection_changes"].to_string().contains("applied"));
    assert!(told, "{:?}", world.synced());
}

#[test]
fn the_printer_of_before_takes_its_id_and_its_files_follow() {
    let settings = paired(vec![printer("", "SERIAL-ONE", "")]);
    let world = World::made(Making { settings, ..Making::default() });
    std::fs::write(world.home().join("start.json"), "{}").unwrap();
    world.answer(json!({"assign": {"printer": P1}}));
    world.tick(1.0);
    world.answer(json!({"assign": {"printer": P2}}));
    world.tick(5.0);
    assert_eq!(world.saved().printers[0].printer, P1);
    assert!(
        world.home().join(format!("start-{P1}.json")).exists() && !world.home().join("start.json").exists()
    );
    assert_eq!(world.synced()["printers"][0]["printer"], P1);
}

#[test]
fn a_connection_change_for_a_printer_not_held_is_answered_so() {
    let world = world();
    let change = json!({"id": "c0123456789abcdef", "printer": P2, "values": {"address": "192.0.2.9"}});
    world.answer(json!({ "connection_changes": [change] }));
    world.tick(1.0);
    world.answer(json!({}));
    world.tick(1.0);
    let entry = &world.synced()["connection_changes"][0];
    assert_eq!(entry["printer"], P2);
    assert!(entry.to_string().contains("not_this_printer"), "{entry}");
    // It is named for ten minutes after its answer, then no more.
    world.tick(601.0);
    world.tick(5.0);
    assert_eq!(world.synced()["connection_changes"], json!([]));
}

// -- acknowledgements and values ------------------------------------------------------------------------------

#[test]
fn an_acknowledgement_that_failed_is_sent_again_and_the_job_is_not_done_again() {
    let world = world();
    world.answer(jobs(&[job(JOB)]));
    world.down(Some("ack"));
    world.tick(1.0);
    assert_eq!(world.acks().len(), 1);
    (0..10).for_each(|_| world.tick(1.0));
    let tried = world.acks().len();
    assert!((3..=5).contains(&tried), "{tried}");
    world.down(None);
    (0..60).for_each(|_| world.tick(1.0));
    assert_eq!((world.acks().len(), world.starts()), (tried + 1, 1));
    assert_eq!(world.acks().pop().unwrap()["printer_file"], OURS);
    assert_eq!(world.tell.noted("job_ended").len(), 1);
}

#[test]
fn a_job_penguinslicer_no_longer_holds_is_finished_and_a_long_detail_is_cut() {
    let world = world();
    world.next("ack", Reply::Json(404, json!({"error": "unknown job"})));
    let ack =
        Ack { detail: Some("é".repeat(3000)), code: Some("delivery.job_failed".into()), ..Ack::default() };
    world.run_loop.acknowledge(JOB, ack, None, "");
    assert!(world.run_loop.has_acknowledged(JOB));
    let detail = world.acks()[0]["detail"].as_str().unwrap().to_owned();
    assert_eq!(detail.chars().count(), MAX_DETAIL_CHARS);
    assert!(detail.ends_with(" ... [1000 more characters cut]"));
}

#[test]
fn an_ask_for_a_printers_values_is_answered_once_and_no_line_holds_them() {
    let mut own = printer(P1, "SERIAL-ONE", "One");
    (own.printer_mqtt_port, own.printer_ftps_port) = (8883, 9990);
    let world = World::made(Making { settings: paired(vec![own]), ..Making::default() });
    let ask = |ask: &str, printer: &str| json!({"ask": ask, "printer": printer});
    let (held, missing) = (ask("v0123456789abcdef", P1), ask("v1111111111111111", P2));
    world.answer(json!({"values_asked": [held, missing]}));
    world.next("printer-values", Reply::Failed(NoAnswer::Reset));
    (0..10).for_each(|_| world.tick(1.0));
    let sent = world.sent("printer-values");
    assert_eq!(sent.len(), 2);
    assert_eq!(
        sent[0]["values"],
        json!({"serial": "SERIAL-ONE", "address": "192.0.2.7:8883,9990",
                                         "access_code": "11223344"})
    );
    assert_eq!(sent[1]["missing"], true);
    let told = format!("{:?}", world.tell.told());
    assert!(!told.contains("SERIAL-ONE") && !told.contains("11223344"), "{told}");
}

#[test]
fn what_an_earlier_run_left_of_its_fetches_is_removed() {
    let making = Making::default();
    let downloads = making.folder.path().join("downloads");
    std::fs::create_dir(&downloads).unwrap();
    for name in [OURS, "a-j7e2b1d0.gcode.3mf.part", "notes.txt"] {
        std::fs::write(downloads.join(name), "").unwrap();
    }
    let _world = World::made(making);
    let left: Vec<_> = std::fs::read_dir(downloads).unwrap().map(|file| file.unwrap().file_name()).collect();
    assert_eq!(left, ["notes.txt"]);
}

/// The held sync's answer and the loop's own are taken on two threads. The second waits for the whole of
/// the first, and a stop counts as sent from before its message goes.
#[test]
fn a_stop_given_by_two_answers_of_one_moment_is_sent_once() {
    let runner = FakeRunner::held();
    let world = World::made(Making { held_sync: Some(runner.clone()), ..Making::default() });
    world.answer(json!({"holds": true}));
    world.tick(1.0);
    world.tick(1.0);
    world.machine().shows("RUNNING", OURS);
    world.tick(1.0);
    let asked = world.sent("sync").len();

    let given = PrintStop {
        id: STOP.into(),
        printer: Some(P1.into()),
        watch: Some(watch(&world)),
        job: Some(JOB.into()),
    };
    let (of, kept_apart) = (Arc::downgrade(&world), Arc::new(Mutex::new(vec![])));
    let seen = kept_apart.clone();
    world.machine().port.on_send(move |command| {
        if let (Command::Stop { .. }, Some(world)) = (command, of.upgrade()) {
            lock(&seen).push(world.run_loop.answering.try_lock().is_err());
            if lock(&seen).len() == 1 {
                world.run().on_print_stop(Some(&given));
            }
        }
        Sent::Left
    });

    world.answer(json!({"holds": true, "print_stops": stop(watch(&world).into())}));
    let (relay, both) = (world.relay.clone(), Barrier::new(2));
    world.http.answers(move |request| {
        let answer = answered(&relay, request);
        both.wait();
        answer
    });
    std::thread::scope(|scope| {
        scope.spawn(|| assert!(runner.release()));
        world.tick(10.0);
    });
    assert_eq!(world.sent("sync").len(), asked + 2);
    assert!(matches!(commands(&world)[..], [Command::Stop { .. }]), "{:?}", commands(&world));
    assert_eq!(*lock(&kept_apart), [true]);
    assert_eq!(world.tell.noted("print_stop_sent").len(), 1);
}
