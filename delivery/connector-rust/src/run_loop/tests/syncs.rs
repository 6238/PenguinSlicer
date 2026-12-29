use super::*;

/// The syncs made in each of the next `seconds`, a second at a time.
fn syncs_in(world: &World, seconds: usize) -> usize {
    let before = world.sent("sync").len();
    (0..seconds).for_each(|_| world.tick(1.0));
    world.sent("sync").len() - before
}

#[test]
fn a_failure_is_waited_out_longer_each_time_and_an_answer_begins_again() {
    let world = world();
    world.down(Some("sync"));
    world.tick(1.0);
    let mut times = vec![world.clock.now()];
    let mut asked = world.sent("sync").len();
    assert_eq!(asked, 1);
    for _ in 0..4000 {
        world.tick(0.1);
        if world.sent("sync").len() > asked {
            asked += 1;
            times.push(world.clock.now());
        }
    }
    let waits: Vec<_> = times.windows(2).map(|pair| pair[1] - pair[0]).collect();
    // Each is 1.414 times the last, to a minute, and never less than the rhythm of five seconds.
    for (wait, expected) in waits.iter().zip([5.0, 5.0, 5.0, 5.0, 5.0, 5.65, 8.0, 11.3]) {
        assert!((wait - expected).abs() < 0.2, "{waits:?}");
    }
    assert!((waits.last().unwrap() - 60.0).abs() < 0.2, "{waits:?}");

    world.down(None);
    world.tick(61.0);
    assert_eq!(world.tell.noted("relay_answering").len(), 1);
    world.down(Some("sync"));
    world.tick(6.0);
    let failed = world.sent("sync").len();
    world.tick(5.1);
    assert_eq!(world.sent("sync").len(), failed + 1);
}

#[test]
fn a_limit_named_by_penguinslicer_is_kept_and_grows_nothing() {
    let world = world();
    let limited = json!({"error": "too many"});
    world.next("sync", Reply::Json(429, limited));
    world.tick(1.0);
    let wait = world.tell.noted("relay_rate_limited")[0]["wait_s"].as_f64().unwrap();
    world.tick(wait - 1.0);
    assert_eq!(world.sent("sync").len(), 1);
    world.tick(1.5);
    assert_eq!(world.sent("sync").len(), 2);
    assert!(world.tell.noted("relay_failed").is_empty());
}

#[test]
fn the_busiest_printer_sets_the_rhythm() {
    let making = Making { held_jobs: true, ..Making::default() };
    let world = World::made(making);
    // One that does not hold syncs is asked every five seconds, printing or not.
    assert_eq!(syncs_in(&world, 20), 4);
    world.machine().shows("RUNNING", "vase.gcode.3mf");
    assert_eq!(syncs_in(&world, 1), 1, "a change of state goes at once");
    world.answer(json!({"holds": true}));
    syncs_in(&world, 10);
    assert_eq!(syncs_in(&world, 20), 2, "while it prints");
    // A job taken outranks the print, so that a cancel is heard within a second.
    world.answer(json!({"holds": true, "jobs": [job(JOB)]}));
    syncs_in(&world, 10);
    assert_eq!(syncs_in(&world, 10), 10);
}

#[test]
fn an_idle_connector_has_one_sync_held_and_a_change_is_told_beside_it() {
    let runner = FakeRunner::held();
    let making = Making { held_sync: Some(runner.clone()), ..Making::default() };
    let world = World::made(making);
    world.answer(json!({"holds": true}));
    world.tick(1.0);
    assert_eq!(world.synced().get("hold"), None);
    // The next is held, and no other goes beside it.
    assert_eq!(syncs_in(&world, 30), 0);
    world.machine().shows("RUNNING", "vase.gcode.3mf");
    assert_eq!(syncs_in(&world, 1), 1);
    world.machine().shows("IDLE", "");
    syncs_in(&world, 1);
    // Its answer's job is taken.
    world.answer(json!({"holds": true, "jobs": [job(JOB)]}));
    let before = world.sent("sync").len();
    assert!(runner.release());
    assert_eq!(world.sent("sync")[before]["hold"], true);
    assert_eq!(world.code(), "ok");
}

#[test]
fn a_held_sync_that_fails_is_waited_out_like_any_other() {
    let runner = FakeRunner::held();
    let world = World::made(Making { held_sync: Some(runner.clone()), ..Making::default() });
    world.answer(json!({"holds": true}));
    world.tick(1.0);
    world.tick(1.0);
    world.next("sync", Reply::Failed(NoAnswer::ReadTimeout));
    assert!(runner.release());
    world.tick(0.5);
    assert!(!runner.release());
    world.tick(1.0);
    assert!(runner.release());
}

#[test]
fn after_a_deploys_word_the_next_sync_waits_by_chance_but_for_a_printers_news() {
    let making = Making { numbers: vec![0.8], ..Making::default() };
    let world = World::made(making);
    world.next("sync", Reply::Json(200, json!({"stopping": true})));
    world.tick(1.0);
    assert_eq!(syncs_in(&world, 7), 0);
    assert_eq!(syncs_in(&world, 1), 1);

    world.next("sync", Reply::Json(200, json!({"stopping": true})));
    syncs_in(&world, 5);
    world.machine().shows("RUNNING", "vase.gcode.3mf");
    assert_eq!(syncs_in(&world, 1), 1);
}

#[test]
fn the_body_names_each_printer_by_its_id_and_never_what_it_is_reached_by() {
    let mut unknown = printer("p3333333333333333", "SERIAL-SIX", "Old");
    unknown.unknown = true;
    let of = vec![printer(P1, "SERIAL-ONE", "One"), printer(P2, "094-TWO", "Two"), unknown];
    let world = World::made(Making { settings: paired(of), ..Making::default() });
    world.answer(json!({"model_marks": {"094": "Bambu Lab H2D"}}));
    world.tick(1.0);
    world.tick(5.0);
    let body = world.synced();
    let named = |key: &str| {
        body["printers"].as_array().unwrap().iter().map(|entry| entry[key].clone()).collect::<Vec<_>>()
    };
    assert_eq!(named("printer"), [json!(P1), json!(P2), json!("p3333333333333333")]);
    assert_eq!(named("model"), [json!(null), json!("H2D"), json!(null)]);
    assert_eq!(named("state"), [json!("idle"), json!("idle"), json!("unreachable")]);
    assert_eq!(world.saved().printers[1].printer_model, "H2D");
    for secret in ["SERIAL", "094-TWO", "192.0.2.7", "11223344"] {
        assert!(!body.to_string().contains(secret), "{secret}");
    }
    // The unknown one is said at the start, and never connected to.
    assert_eq!(world.said("PenguinSlicer has no record of the printer Old."), 1);
    assert_eq!(world.machines.lock().unwrap().len(), 2);
}

#[test]
fn a_fault_in_a_pass_is_told_and_the_loop_goes_on_until_it_is_stopped() {
    let world = world();
    let (me, passes) = (Arc::downgrade(&world), Mutex::new(0));
    world.clock.in_sleep(move |_| {
        let mut passes = lock(&passes);
        *passes += 1;
        if *passes == 3 {
            me.upgrade().unwrap().run_loop.stop();
        }
    });
    world.http.answers(|_| panic!("a fault of ours"));
    world.run_loop.run_forever();
    let faults = world.tell.told().into_iter().filter(|told| matches!(told, Told::Error { .. })).count();
    assert!(faults >= 1);
    assert_eq!(world.tell.noted("relay_failed")[0]["failure"], "unexpected");
    world.run_loop.shutdown();
    assert_eq!(world.machine().port.asked().last(), Some(&Asked::Disconnect));
}
