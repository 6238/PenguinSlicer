//! A start on a printer that reports only changes, soon after it was last asked for its whole report.

use super::*;

/// What such a printer sends by itself: a change that names no main state.
fn small_change() -> Value {
    json!({"command": "push_status", "msg": 1, "wifi_signal": "-50dBm"})
}

/// PenguinSlicer's answer to a sync, with these jobs.
fn answer(of: &[Value]) -> Value {
    let family = json!({"standing": "believed", "start_address": "sdcard", "upload_folder": "",
                        "whole_report_every_s": 300, "reports": "changes"});
    let mut answer = jobs(of);
    answer["printers"] = json!([{"printer": P1, "name": "Shop P1P", "printer_family": family}]);
    answer
}

/// A P1P that connected just now, was asked for its whole report, gave it, and sends small changes since.
fn p1p() -> Arc<World> {
    let world = World::made(Making { whole_report_s: 300.0, ..Making::default() });
    let machine = world.machine();
    let mut whole = status("IDLE", "");
    (whole["command"], whole["msg"]) = ("push_status".into(), 0.into());
    *lock(&machine.whole) = Some(whole);
    *lock(&machine.status) = Some(small_change());
    world.answer(answer(&[]));
    world.tick(0.0);
    assert_eq!(machine.asks(), 1, "the connection's");
    world
}

/// Hand over this answer at the next sync. How long its job took.
fn takes(world: &World, given: &Value) -> f64 {
    world.answer(given.clone());
    world.clock.advance(10.0);
    let before = world.clock.now();
    world.tick(0.0);
    world.clock.now() - before
}

/// `seconds` go by with the printer's small changes.
fn goes_by(world: &World, seconds: u32) {
    (0..seconds / 10).for_each(|_| world.tick(10.0));
}

/// Fri 2027-01-01, a P1P: a send 210 s after the connection stood still until the 300 s were over.
#[test]
fn a_start_soon_after_the_connection_asks_at_once_and_goes_through() {
    let world = p1p();
    goes_by(&world, 200);
    assert_eq!(world.machine().asks(), 1);
    let took = takes(&world, &answer(&[job(JOB)]));
    assert_eq!((world.code().as_str(), world.starts()), ("ok", 1));
    assert!(took < 10.0, "{took}");
    assert_eq!(world.machine().asks(), 2, "once for the start");
}

#[test]
fn two_sends_within_the_gap_each_ask_once_and_go_through() {
    let world = p1p();
    for (sent, id) in [JOB, OTHER_JOB].into_iter().enumerate() {
        let took = takes(&world, &answer(&[job(id)]));
        assert!(took < 10.0, "{took}");
        assert_eq!((world.starts(), world.machine().asks()), (sent + 1, sent + 2));
        world.answer(answer(&[]));
        world.machine().shows("FINISH", "");
        world.tick(10.0);
        *lock(&world.machine().status) = Some(small_change());
    }
    assert!(world.acks().iter().all(|ack| ack["ok"] == true), "{:?}", world.acks());
}

/// A P1P that takes the file and then gives no whole report, with this done 3 s into the wait for it.
fn in_the_wait(act: impl FnOnce(&World) + Send + 'static) -> (Arc<World>, f64) {
    let world = p1p();
    *lock(&world.machine().whole) = None;
    world.after(13.0, act);
    let took = takes(&world, &answer(&[job(JOB)]));
    assert!(world.machine().port.asked().contains(&Asked::Delete(OURS.into())));
    assert!(world.machine().port.files.lock().unwrap().is_empty());
    assert_eq!((world.starts(), world.sent("start").len()), (0, 0));
    (world, took)
}

#[test]
fn a_cancel_ends_the_wait_for_the_whole_report() {
    let (world, took) = in_the_wait(|world| {
        let mut given = job(JOB);
        given["cancel"] = true.into();
        world.answer(answer(&[given]));
    });
    assert_eq!(world.code(), "delivery.cancelled");
    // 3 s, up to 5 to the next sync, which a held one does not take, and a second for the wait.
    assert!(took <= 9.0, "{took}");
}

/// The job is left for the next run, as after a stop during the upload.
#[test]
fn a_stop_ends_the_wait_for_the_whole_report() {
    let (world, took) = in_the_wait(|world| world.run_loop.stop());
    assert_eq!((world.acks().len(), world.tell.noted("job_left_for_next_run").len()), (0, 1));
    assert!(took <= 5.0, "{took}");
}
