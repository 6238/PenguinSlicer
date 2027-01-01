use super::*;

fn with_job(change: impl Fn(&mut Value)) -> Arc<World> {
    let world = world();
    let mut given = job(JOB);
    change(&mut given);
    world.answer(jobs(&[given]));
    world
}

/// From the first byte of the file on the printer to the end of the job, in seconds.
fn took(world: &World) -> f64 {
    let before = world.clock.now();
    world.tick(0.0);
    world.clock.now() - before
}

#[test]
fn a_job_is_fetched_uploaded_granted_started_and_acknowledged_once() {
    let world = with_job(|_| {});
    world.tick(1.0);
    world.tick(5.0);
    let order: Vec<_> =
        world.http.asked().iter().map(route).filter(|route| !["sync", "other"].contains(route)).collect();
    assert_eq!(order, ["file", "start", "ack"]);
    assert_eq!((world.starts(), world.code()), (1, "ok".into()));
    assert_eq!(world.acks()[0]["printer_file"], OURS);
    assert_eq!(world.machine().port.files.lock().unwrap()[OURS], FILE);
    // Neither the fetched file nor the note is left.
    assert_eq!(std::fs::read_dir(world.home().join("downloads")).unwrap().count(), 0);
    assert!(!world.home().join(format!("start-{P1}.json")).exists());
    assert_eq!(world.said("A print arrived from PenguinSlicer."), 1);
}

#[test]
fn a_start_granted_before_is_never_made_again() {
    let world = with_job(|job| {
        job["start_granted"] = true.into();
        job["start_granted_age_s"] = 10.into();
    });
    world.tick(1.0);
    assert_eq!(world.starts(), 0);
    assert!(
        world.sent("file").is_empty()
            && world.sent("start").iter().all(|body| body["instance"] == "instance")
    );
    assert_eq!(world.code(), "delivery.start_timeout");
}

#[test]
fn a_cancel_is_heard_wherever_the_job_waits() {
    // While the printer is quiet, before anything is fetched.
    let cancel = |world: &World| {
        let mut given = job(JOB);
        given["cancel"] = true.into();
        world.answer(jobs(&[given]));
    };
    let world = with_job(|_| {});
    world.machine().is_quiet();
    world.clock.advance(60.0);
    world.after(20.0, cancel);
    assert!(took(&world) < 40.0);
    assert_eq!((world.code().as_str(), world.sent("file").len()), ("delivery.cancelled", 0));
    assert_eq!(world.tell.noted("cancel_requested").len(), 1);

    // In the pause between two asks of a gate that does not answer: the file goes from the printer.
    let world = with_job(|_| {});
    world.down(Some("start"));
    world.after(20.0, cancel);
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts()), ("delivery.cancelled", 0));
    assert!(world.machine().port.files.lock().unwrap().is_empty());

    // One cancelled before it was taken is acknowledged at once.
    let world = with_job(|job| job["cancel"] = true.into());
    world.tick(1.0);
    world.tick(5.0);
    assert_eq!((world.code().as_str(), world.sent("file").len()), ("delivery.cancelled", 0));
}

#[test]
fn a_cancel_cuts_the_upload_while_it_runs() {
    let world = with_job(|_| {});
    let me = Arc::downgrade(&world);
    world.machine().port.on_upload(move |_, watching| {
        let world = me.upgrade().unwrap();
        assert!(!(watching.cancelled)());
        let mut given = job(JOB);
        given["cancel"] = true.into();
        world.answer(jobs(&[given]));
        world.tick(2.0);
        assert!((watching.cancelled)());
        Uploaded::of(Err(UploadError::Cancelled))
    });
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts()), ("delivery.cancelled", 0));
    assert!(world.machine().port.asked().contains(&Asked::Delete(OURS.into())));
}

#[test]
fn a_gate_that_does_not_answer_is_asked_for_ten_minutes_and_no_longer() {
    let world = with_job(|_| {});
    world.down(Some("start"));
    let lasted = took(&world);
    assert!((600.0..=662.0).contains(&lasted), "{lasted}");
    assert_eq!((world.code().as_str(), world.starts()), ("delivery.job_failed", 0));
    assert!(world.machine().port.files.lock().unwrap().is_empty());

    // One that answers in time starts the file, once.
    let world = with_job(|_| {});
    world.next("start", Reply::Failed(NoAnswer::Reset));
    world.next("start", Reply::Json(500, json!({})));
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts(), world.sent("start").len()), ("ok", 1, 3));
}

#[test]
fn what_the_gate_says_no_to_is_not_started() {
    let world = with_job(|_| {});
    world.next("start", Reply::Json(200, json!({"outcome": "cancelled"})));
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts()), ("delivery.cancelled", 0));

    // A job no longer held is not acknowledged either.
    let world = with_job(|_| {});
    world.next("start", Reply::Json(404, json!({"error": "unknown job"})));
    world.after(0.0, |world| world.answer(json!({})));
    world.tick(1.0);
    assert_eq!((world.acks().len(), world.starts()), (0, 0));
    assert!(world.machine().port.files.lock().unwrap().is_empty());
}

#[test]
fn a_fetch_is_tried_three_times_and_silence_counts_as_none() {
    let world = with_job(|_| {});
    for _ in 0..3 {
        world.next("file", Reply::File(b"cut".to_vec()));
    }
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.sent("file").len()), ("delivery.download_corrupt", 3));

    let world = with_job(|_| {});
    for _ in 0..5 {
        world.next("file", Reply::Failed(NoAnswer::NoConnection));
    }
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.sent("file").len()), ("ok", 6));

    let world = with_job(|_| {});
    world.down(Some("file"));
    let lasted = took(&world);
    assert!((600.0..=662.0).contains(&lasted), "{lasted}");
    assert_eq!(world.code(), "delivery.download_failed");
}

#[test]
fn each_report_of_an_upload_says_where_its_time_went() {
    let world = with_job(|_| {});
    let tries = Mutex::new(0);
    world.machine().port.on_upload(move |upload, _| {
        let mut tries = lock(&tries);
        *tries += 1;
        let error = || UploadError::Failed { sentence: "it hung up".into(), detail: String::new() };
        let (outcome, close_ms) =
            if *tries == 1 { (Err(error()), None) } else { (Ok(upload.name.into()), Some(1)) };
        let spent = Spent { send_ms: Some(900), close_ms, answer_ms: Some(20), listing_ms: Some(300) };
        Uploaded { spent, ..Uploaded::of(outcome) }
    });
    world.tick(1.0);
    for (kind, close_ms) in [("upload_failed", json!(null)), ("upload_done", json!(1))] {
        let [said] = &world.tell.noted(kind)[..] else { panic!("{kind}") };
        let spent = ["send_ms", "close_ms", "answer_ms", "listing_ms"].map(|name| said[name].clone());
        assert_eq!(spent, [json!(900), close_ms, json!(20), json!(300)]);
    }
}

#[test]
fn an_upload_is_tried_three_times_and_what_is_left_of_it_is_removed() {
    let world = with_job(|_| {});
    world.machine().port.on_upload(|_, _| {
        let error = UploadError::Failed { sentence: "the printer hung up".into(), detail: String::new() };
        Uploaded::of(Err(error))
    });
    world.tick(1.0);
    let asked = world.machine().port.asked();
    assert_eq!(asked.iter().filter(|asked| matches!(asked, Asked::Upload(_))).count(), 3);
    assert_eq!(asked.iter().filter(|asked| matches!(asked, Asked::Delete(_))).count(), 1);
    assert_eq!((world.code().as_str(), world.starts()), ("delivery.upload_failed", 0));
    assert_eq!(world.acks()[0]["error"], "the printer hung up");
    // The spread draws are all one half, so each wait is the policy's own.
    assert_eq!(
        world.tell.noted("upload_retry").iter().map(|note| note["wait_s"].clone()).collect::<Vec<_>>(),
        [json!(1.0), json!(1.4)]
    );
}

#[test]
fn what_became_of_the_start_command_is_read_from_the_printer() {
    // Nothing went: the job ends, and nothing holds the printer.
    let world = with_job(|_| {});
    *lock(&world.machine().on_start) = Box::new(|_| Sent::No);
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts()), ("delivery.start_refused", 1));
    assert!(world.run().state().hold.is_none());

    // It may have: the printer's report decides, and it is not sent again.
    let world = with_job(|_| {});
    *lock(&world.machine().on_start) = Box::new(|_| Sent::MayHaveLeft("no word".into()));
    world.after(20.0, |world| world.machine().shows("RUNNING", OURS));
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts()), ("ok", 1));

    // The printer starts another file.
    let world = with_job(|_| {});
    *lock(&world.machine().on_start) = Box::new(|_| Sent::MayHaveLeft("no word".into()));
    world.after(3.0, |world| world.machine().shows("RUNNING", "vase.gcode.3mf"));
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts()), ("delivery.start_other_file", 1));
    assert_eq!(world.acks()[0]["fields"], json!({"name": "vase.gcode.3mf"}));
}

#[test]
fn a_fault_while_the_command_goes_is_one_more_way_not_to_know() {
    let world = with_job(|_| {});
    *lock(&world.machine().on_start) = Box::new(|_| panic!("the connection broke"));
    world.after(4.0, |world| world.machine().shows("RUNNING", OURS));
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts()), ("ok", 1));
}

#[test]
fn a_report_without_the_main_state_since_the_connection_says_nothing() {
    let world = with_job(|_| {});
    // Connected again, and only a temperature since. What the report held before is not believed.
    world.machine().port.says(PrinterEvent::Lost { detail: String::new() });
    world.machine().port.says(PrinterEvent::Connected { tls_version: None });
    *lock(&world.machine().status) = Some(json!({"nozzle_temper": 21}));
    world.after(60.0, |world| {
        assert_eq!((world.sent("file").len(), world.starts()), (0, 0));
        world.machine().shows("IDLE", "");
    });
    let lasted = took(&world);
    assert!(lasted >= 60.0, "{lasted}");
    assert_eq!((world.code().as_str(), world.starts()), ("ok", 1));
}

#[test]
fn a_printer_that_went_quiet_or_away_is_waited_for_and_never_believed() {
    for away in [false, true] {
        let world = with_job(|_| {});
        world.machine().is_quiet();
        if away {
            world.machine().port.says(PrinterEvent::Lost { detail: String::new() });
        } else {
            world.clock.advance(60.0);
        }
        let lasted = took(&world);
        assert!((600.0..610.0).contains(&lasted), "{lasted}");
        assert_eq!((world.code().as_str(), world.starts()), ("delivery.printer_unreachable_at_start", 0));
        assert_eq!(
            (world.acks()[0]["fields"].clone(), world.sent("file").len()),
            (json!({"minutes": 10}), 0)
        );
    }
}

#[test]
fn a_printer_that_is_busy_or_says_what_nobody_knows_ends_the_job() {
    for (state, code) in [
        ("RUNNING", "delivery.printer_busy_at_start"),
        ("PAUSE", "delivery.printer_busy_at_start"),
        ("DANCING", "delivery.printer_state_unrecognised_at_start"),
    ] {
        let world = with_job(|_| {});
        world.machine().shows(state, "vase.gcode.3mf");
        world.tick(1.0);
        assert_eq!((world.code().as_str(), world.sent("file").len()), (code, 0));
    }
    // One whose last print ended is free, whatever that print did.
    for state in ["FINISH", "FAILED"] {
        let world = with_job(|_| {});
        world.machine().shows(state, "vase.gcode.3mf");
        world.tick(1.0);
        assert_eq!(world.code(), "ok");
    }
}

#[test]
fn a_start_names_the_build_plate_of_its_job_and_textured_pei_when_the_job_names_none() {
    for (given, told) in [(Some("supertack_plate"), "supertack_plate"), (None, "textured_plate")] {
        let world = with_job(|job| {
            if let Some(word) = given {
                job["build_plate"] = word.into();
            }
        });
        world.tick(1.0);
        let sent = world.machine().port.sent();
        let starts: Vec<_> = sent.iter().filter(|one| matches!(one, Command::Start { .. })).collect();
        assert_eq!(starts.len(), 1);
        assert_eq!(crate::printer_values::message(starts[0])["print"]["bed_type"], told);
    }
}

#[test]
fn a_slot_emptied_before_the_start_refuses_it() {
    let world = with_job(|job| job["print_from"] = json!({"kind": "ams", "unit": 0, "slot": 1}));
    let shown = |kind: Value| {
        let mut status = status("IDLE", "");
        status["ams"] = json!({"ams": [{"id": "0", "tray": [{"id": "1", "tray_type": kind}]}]});
        status
    };
    let machine = world.machine();
    *lock(&machine.status) = Some(shown("PETG".into()));
    let me = Arc::downgrade(&world);
    // The spool goes while the gate is asked.
    let relay = world.relay.clone();
    world.http.answers(move |request| {
        if route(request) == "start" {
            let machine = me.upgrade().unwrap().machine();
            machine.port.reports(&json!({ "print": shown(Value::Null) }));
        }
        answered(&relay, request)
    });
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts()), ("delivery.filament_source_empty_at_start", 0));

    let world = with_job(|job| job["print_from"] = json!({"kind": "drawer"}));
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.sent("file").len()), ("delivery.filament_source_unnamable", 0));
}

#[test]
fn a_stop_or_a_removal_with_the_gates_yes_in_hand_sends_no_start() {
    for removed in [false, true] {
        let world = with_job(|_| {});
        let (me, relay) = (Arc::downgrade(&world), world.relay.clone());
        world.http.answers(move |request| {
            let answer = answered(&relay, request);
            if route(request) == "start" {
                let world = me.upgrade().unwrap();
                if removed {
                    world.run_loop.forget(P1);
                } else {
                    world.run_loop.stop();
                }
            }
            answer
        });
        world.tick(1.0);
        assert_eq!((world.starts(), world.acks().len()), (0, 0), "removed: {removed}");
        assert_eq!(world.tell.noted("job_dropped").len(), usize::from(removed));
    }
}

#[test]
fn a_second_job_waits_its_turn_and_for_what_became_of_the_first_start() {
    let making = Making { held_jobs: true, ..Making::default() };
    let world = World::made(making);
    world.answer(jobs(&[job(JOB), job(OTHER_JOB)]));
    world.tick(1.0);
    world.tick(5.0);
    assert_eq!(world.tell.noted("job_deferred").len(), 1);

    // PenguinSlicer lets the first go while the printer has not shown it: the printer stays held.
    *lock(&world.machine().on_start) = Box::new(|_| Sent::MayHaveLeft("no word".into()));
    world.next("start", Reply::Json(200, json!({"outcome": "start"})));
    world.next("start", Reply::Json(404, json!({"error": "unknown job"})));
    world.answer(jobs(&[job(OTHER_JOB)]));
    let runner = world.runners.named("printer's jobs");
    assert!(runner.release());
    assert_eq!((world.starts(), world.acks().len()), (1, 0));
    // A later one is started only once the earlier did not show for the settle time.
    let before = world.clock.now();
    world.tick(1.0);
    assert!(runner.release());
    assert!(world.clock.now() - before >= 250.0);
    assert_eq!(world.starts(), 2);
}

#[test]
fn a_job_that_cannot_be_read_or_breaks_frees_the_printer_for_the_next() {
    let world = world();
    world.answer(jobs(&[json!({"id": OTHER_JOB, "printer": P1})]));
    world.tick(1.0);
    assert_eq!(world.code(), "delivery.job_failed");
    world.machine().port.on_upload(|_, _| panic!("no such thing"));
    world.answer(jobs(&[job(JOB)]));
    world.tick(5.0);
    assert_eq!(world.acks()[1]["code"], "delivery.job_failed");
    assert!(world.run().state().running.is_none());
    assert_eq!(world.said("Something went wrong on this computer."), 2);
}

#[test]
fn the_name_from_penguinslicer_stays_in_the_folder_and_its_address_out_of_every_line() {
    let world = with_job(|job| job["filename"] = "../../etc/a:b.gcode.3mf".into());
    world.next("file", Reply::Json(410, json!({})));
    world.tick(1.0);
    let files = world.machine().port.files.lock().unwrap().keys().cloned().collect::<Vec<_>>();
    assert!(files.len() == 1 && !files[0].contains(['/', ':']), "{files:?}");
    assert!(!format!("{:?}", world.tell.told()).contains("made-up"));
    assert_eq!(
        crate::printer_run::one_line("GET /download/abc' failed\nmore"),
        "GET /download/<token>' failed"
    );
}

#[test]
fn an_earlier_note_holds_the_printer_unless_it_names_another() {
    use crate::start_record::{Note, Phase, save};
    let noted = |serial: &str| {
        let making = Making::default();
        let path = making.folder.path().join(format!("start-{P1}.json"));
        let name = "old-j7e2b1d0.gcode.3mf".to_owned();
        let note = Note { job: OTHER_JOB.into(), name, printer: serial.into(), phase: Phase::Sending };
        save(&path, &note, 1.0).unwrap();
        let world = World::made(making);
        world.answer(jobs(&[job(JOB)]));
        (took(&world), world.starts(), path.exists())
    };
    let (lasted, starts, left) = noted("SERIAL-ONE");
    assert!(lasted >= 300.0 && starts == 1 && !left, "{lasted}");
    let (lasted, starts, left) = noted("SERIAL-TWO");
    assert!(lasted < 30.0 && starts == 1 && !left, "{lasted}");
}

#[test]
fn each_stage_is_told_to_penguinslicer_while_it_lasts() {
    let world = with_job(|_| {});
    *lock(&world.machine().on_start) = Box::new(|_| Sent::MayHaveLeft("no word".into()));
    world.after(100.0, |world| world.machine().shows("RUNNING", OURS));
    let me = Arc::downgrade(&world);
    world.machine().port.on_upload(move |upload, watching| {
        (watching.progress)(6, 13);
        me.upgrade().unwrap().tick(1.0);
        Uploaded::of(Ok(upload.name.into()))
    });
    world.tick(1.0);
    let told: Vec<_> =
        world.sent("sync").iter().map(|body| body["printers"][0]["job_progress"].clone()).collect();
    assert!(told.contains(&json!({"id": JOB, "stage": "uploading", "bytes_sent": 6, "bytes_total": 13})));
    assert!(told.contains(&json!({"id": JOB, "stage": "starting", "start_sent": true})));
    assert!(told.iter().any(|told| told["stage"] == "start_not_shown" && told["start_sent"] == true));
    world.tick(5.0);
    assert_eq!(world.synced()["printers"][0]["job_progress"], Value::Null);
}
