//! What the printer shows of a start, and the starts of before: the ends of a job that `jobs.rs` does not
//! reach.

use super::*;

const EARLIER: &str = "vase-j7e2b1d0.gcode.3mf";

fn with_job(change: impl Fn(&mut Value)) -> Arc<World> {
    let world = world();
    let mut given = job(JOB);
    change(&mut given);
    world.answer(jobs(&[given]));
    world
}

/// The start command goes, and the printer shows nothing of it yet.
fn silent_start(world: &World) {
    *lock(&world.machine().on_start) = Box::new(|_| Sent::MayHaveLeft("no word".into()));
}

fn previous(ended: bool, age_s: i64) -> Value {
    json!({"id": OTHER_JOB, "filename": "vase.gcode.3mf", "ended": ended, "age_s": age_s})
}

#[test]
fn an_error_on_our_file_after_it_went_is_told_with_its_numbers() {
    let world = with_job(|_| {});
    silent_start(&world);
    world.after(4.0, |world| {
        let mut failed = status("FAILED", OURS);
        failed["print_error"] = 0x0300_400C.into();
        *lock(&world.machine().status) = Some(failed);
    });
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts()), ("delivery.printer_error_at_start", 1));
    assert_eq!(world.acks()[0]["fields"], json!({"error": "print_error 50348044"}));
}

#[test]
fn an_end_with_our_name_from_before_the_command_is_not_its_end() {
    let world = with_job(|_| {});
    world.machine().shows("FINISH", OURS);
    silent_start(&world);
    let before = world.clock.now();
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts()), ("delivery.start_timeout", 1));
    assert!(world.clock.now() - before >= 300.0);
    assert_eq!(world.acks()[0]["fields"], json!({"seconds": 300}));
}

#[test]
fn our_file_seen_going_is_acknowledged_and_never_started() {
    // When the job arrives, as after a restart, and when it waits its turn to start.
    let world = with_job(|_| {});
    world.machine().shows("PAUSE", OURS);
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts(), world.sent("file").len()), ("ok", 0, 0));

    let world = with_job(|_| {});
    let me = Arc::downgrade(&world);
    world.machine().port.on_upload(move |upload, _| {
        let world = me.upgrade().unwrap();
        world.machine().shows("RUNNING", OURS);
        world.reports();
        Uploaded { outcome: Ok(upload.name.into()), tls_version: None, listing: None }
    });
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts(), world.sent("start").len()), ("ok", 0, 0));
}

#[test]
fn another_print_begun_while_the_file_went_or_the_gate_was_asked_refuses_the_start() {
    for route_word in ["file", "start"] {
        let world = with_job(|_| {});
        let (me, relay) = (Arc::downgrade(&world), world.relay.clone());
        world.http.answers(move |request| {
            if route(request) == route_word {
                let world = me.upgrade().unwrap();
                world.machine().shows("RUNNING", "vase.gcode.3mf");
                world.reports();
            }
            answered(&relay, request)
        });
        world.tick(1.0);
        assert_eq!((world.code().as_str(), world.starts()), ("delivery.printer_busy_at_start", 0));
        assert_eq!(world.sent("start").len(), usize::from(route_word == "start"));
        assert!(world.machine().port.files.lock().unwrap().is_empty());
    }
}

#[test]
fn a_printer_gone_quiet_while_the_gate_was_asked_is_not_started_and_not_waited_for() {
    let world = with_job(|_| {});
    let (me, relay) = (Arc::downgrade(&world), world.relay.clone());
    world.http.answers(move |request| {
        if route(request) == "start" {
            let world = me.upgrade().unwrap();
            world.machine().is_quiet();
            world.clock.advance(60.0);
        }
        answered(&relay, request)
    });
    let before = world.clock.now();
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts()), ("delivery.printer_unreachable_at_start", 0));
    assert!(world.clock.now() - before < 90.0);
    assert!(world.machine().port.files.lock().unwrap().is_empty());
}

#[test]
fn the_last_start_that_penguinslicer_names_holds_the_printer_unless_it_ended_and_is_old() {
    let with_previous = |previous: Value| with_job(move |job| job["previous_start"] = previous.clone());
    let took = |world: &World| {
        let before = world.clock.now();
        world.tick(1.0);
        world.clock.now() - before
    };
    // A young one: the rest of its time is waited for first.
    // PenguinSlicer's word that it ended does not shorten that: the end may be one left over.
    for ended in [false, true] {
        let world = with_previous(previous(ended, 100));
        let lasted = took(&world);
        assert!((195.0..240.0).contains(&lasted), "{lasted}");
        assert_eq!((world.code().as_str(), world.starts()), ("ok", 1));
    }
    // One that ended, one long ago, and what is no start at all.
    for given in [previous(true, 300), previous(false, 4000), json!({"id": 7}), json!("no")] {
        let world = with_previous(given);
        assert!(took(&world) < 30.0);
        assert_eq!((world.code().as_str(), world.starts()), ("ok", 1));
    }
    // It shows itself: the printer is busy with it.
    for ended in [false, true] {
        let world = with_previous(previous(ended, 100));
        world.machine().shows("FINISH", EARLIER);
        world.after(20.0, |world| world.machine().shows("RUNNING", EARLIER));
        world.tick(1.0);
        assert_eq!((world.code().as_str(), world.starts()), ("delivery.printer_busy_at_start", 0));
        assert_eq!(world.acks()[0]["fields"]["name"], "vase.gcode.3mf");
    }
}

#[test]
fn an_earlier_start_that_never_settles_ends_the_next_job_unstarted() {
    let world = with_job(|job| job["previous_start"] = previous(false, 0));
    // The printer speaks now and then, never long enough to count to the settle time.
    for minute in 0..11 {
        world.after(60.0 * f64::from(minute), |world| world.machine().shows("IDLE", ""));
        world.after(60.0 * f64::from(minute) + 5.0, |world| world.machine().is_quiet());
    }
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts()), ("delivery.earlier_start_unsettled", 0));
    assert_eq!(world.acks()[0]["fields"], json!({"minutes": 10}));
}

#[test]
fn a_printer_lost_during_the_upload_is_waited_for_before_the_next_try() {
    let world = with_job(|_| {});
    let me = Arc::downgrade(&world);
    let tries = Mutex::new(0);
    world.machine().port.on_upload(move |upload, _| {
        *lock(&tries) += 1;
        if *lock(&tries) > 1 {
            return Uploaded { outcome: Ok(upload.name.into()), tls_version: None, listing: None };
        }
        let world = me.upgrade().unwrap();
        world.machine().is_quiet();
        world.machine().port.says(PrinterEvent::Lost { detail: String::new() });
        world.after(120.0, |world| {
            world.machine().shows("IDLE", "");
            world.machine().port.says(PrinterEvent::Connected { tls_version: None });
        });
        let error = UploadError::Failed { sentence: "it hung up".into(), detail: String::new() };
        Uploaded { outcome: Err(error), tls_version: None, listing: None }
    });
    let before = world.clock.now();
    world.tick(1.0);
    assert!(world.clock.now() - before >= 120.0);
    assert_eq!((world.code().as_str(), world.starts()), ("ok", 1));
}

#[test]
fn a_model_that_reports_changes_is_asked_for_a_whole_report_before_the_gate() {
    let world = with_job(|_| {});
    let family = json!({"standing": "believed", "start_address": "store", "upload_folder": "",
                        "whole_report_every_s": 300, "reports": "changes"});
    let mut answer = jobs(&[job(JOB)]);
    answer["printers"] = json!([{"printer": P1, "name": "Shop H2S", "printer_family": family}]);
    world.answer(answer);
    // It goes quiet with the file on it, and never gives the report.
    let me = Arc::downgrade(&world);
    world.machine().port.on_upload(move |upload, _| {
        me.upgrade().unwrap().machine().is_quiet();
        Uploaded { outcome: Ok(upload.name.into()), tls_version: None, listing: None }
    });
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts()), ("delivery.printer_unreachable_at_start", 0));
    assert!(world.sent("start").is_empty());
}

#[test]
fn a_refusal_that_is_not_a_removal_is_asked_again_at_the_gate() {
    let world = with_job(|_| {});
    world.next("start", Reply::Json(403, json!({"error": "unpaired"})));
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts()), ("ok", 1));
    assert_eq!(world.saved().printers.len(), 1);
}

#[test]
fn the_printers_answer_to_the_start_goes_with_the_acknowledgement() {
    let world = with_job(|_| {});
    silent_start(&world);
    world.after(3.0, |world| {
        world.machine().port.reports(&json!({"print": {"command": "project_file", "result": "FAIL",
                                                       "reason": "no such file", "err_code": 5}}));
    });
    world.tick(1.0);
    assert_eq!(world.code(), "delivery.start_timeout");
    assert_eq!(world.acks()[0]["start_answer"]["result"], "FAIL");
}

#[test]
fn a_note_that_cannot_be_written_means_no_start_command() {
    let world = with_job(|_| {});
    std::fs::create_dir(world.home().join(format!("start-{P1}.json.tmp"))).unwrap();
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts()), ("delivery.start_not_recorded", 0));
}

#[test]
fn a_stop_during_the_upload_or_a_wait_ends_the_job_with_nothing_left_on_the_printer() {
    let world = with_job(|_| {});
    let me = Arc::downgrade(&world);
    world.machine().port.on_upload(move |_, watching| {
        me.upgrade().unwrap().run_loop.stop();
        assert!((watching.cancelled)());
        Uploaded { outcome: Err(UploadError::Cancelled), tls_version: None, listing: None }
    });
    world.tick(1.0);
    assert_eq!((world.acks().len(), world.starts()), (0, 0));
    assert!(world.machine().port.asked().contains(&Asked::Delete(OURS.into())));

    let world = with_job(|_| {});
    world.machine().is_quiet();
    world.clock.advance(60.0);
    world.after(5.0, |world| world.run_loop.stop());
    let before = world.clock.now();
    world.tick(1.0);
    assert!(world.clock.now() - before < 20.0);
    assert_eq!((world.acks().len(), world.starts(), world.sent("file").len()), (0, 0, 0));
}
