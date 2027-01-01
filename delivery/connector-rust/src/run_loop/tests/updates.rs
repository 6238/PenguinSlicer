//! When a connector that runs takes a newer program: which moments are idle ones, and what goes before.

use super::*;
use crate::start_hold::{StartHold, Started};
use crate::update::SYSTEM;
use crate::update_when_idle::tests::{NEWER, served};

/// A connector that holds syncs, whose PenguinSlicer serves a newer program, taken after five minutes.
fn updating(change: impl FnOnce(&mut Making)) -> (Arc<World>, Arc<FakeTake>, Arc<FakeRunner>) {
    let (take, held_sync) = (FakeTake::new(&served(NEWER, 23)), FakeRunner::held());
    let mut making =
        Making { take: Some(take.clone()), held_sync: Some(held_sync.clone()), ..Making::default() };
    change(&mut making);
    let world = World::made(making);
    lock(&world.relay).serves = Some(format!("{SYSTEM}={NEWER} {}", served(NEWER, 23).built));
    (world, take, held_sync)
}

/// The held sync is answered, and `seconds` later the main loop makes its pass.
fn answered(world: &World, held_sync: &FakeRunner, seconds: f64) {
    held_sync.release();
    world.tick(seconds);
}

/// Hear of the newer program, and let its wait go by with nothing else to do.
fn until_due(world: &World, held_sync: &FakeRunner) {
    world.answer(json!({"holds": true}));
    world.tick(1.0);
    // The first may still have news to tell, and only one without any looks for the update.
    answered(world, held_sync, 1.0);
    answered(world, held_sync, 1.0);
    world.clock.advance(300.0);
}

fn why(world: &World) -> Vec<Value> {
    world.tell.noted("update_put_off").iter().map(|of| of["why"].clone()).collect()
}

#[test]
fn an_idle_connector_ends_its_run_for_a_newer_program_between_two_syncs() {
    let (world, take, held_sync) = updating(|_| ());
    until_due(&world, &held_sync);
    // A sync is held: its answer may bring a print, so nothing is taken beside it.
    world.tick(1.0);
    world.tick(1.0);
    assert!(take.done().is_empty());
    answered(&world, &held_sync, 1.0);
    assert_eq!(take.done(), ["fetch"]);
    answered(&world, &held_sync, 1.0);
    assert_eq!(take.done(), [format!("place {NEWER}")]);
    let syncs = world.sent("sync").len();
    // No sync goes out that nobody would be there to hear, and the run ends by itself.
    world.run_loop.run_forever();
    assert!(!held_sync.release());
    assert_eq!(world.sent("sync").len(), syncs);
}

#[test]
fn a_print_that_comes_as_the_newer_program_is_ready_is_printed_first() {
    let (world, take, held_sync) = updating(|_| ());
    until_due(&world, &held_sync);
    answered(&world, &held_sync, 1.0);
    assert_eq!(take.done(), ["fetch"]);
    world.answer(json!({"holds": true, "jobs": [job(JOB)]}));
    answered(&world, &held_sync, 1.0);
    world.answer(json!({"holds": true}));
    assert_eq!((world.starts(), world.code()), (1, "ok".into()));
    for _ in 0..30 {
        answered(&world, &held_sync, 10.0);
    }
    assert!(take.done().is_empty());
    world.machine().shows("FINISH", OURS);
    world.tick(1.0);
    world.tick(1.0);
    assert_eq!(take.done(), [format!("place {NEWER}")]);
    assert_eq!((world.starts(), world.acks().len()), (1, 1));
}

#[test]
fn a_print_at_the_printer_puts_it_off_also_when_the_printer_is_lost_in_the_middle() {
    let (world, take, held_sync) = updating(|_| ());
    world.machine().shows("RUNNING", "vase.gcode.3mf");
    until_due(&world, &held_sync);
    world.tick(1.0);
    for state in ["PAUSE", "A STATE OF TOMORROW"] {
        world.machine().shows(state, "vase.gcode.3mf");
        world.tick(1.0);
        world.tick(1.0);
    }
    world.machine().port.says(PrinterEvent::Lost { detail: "reset".into() });
    world.machine().is_quiet();
    answered(&world, &held_sync, 1.0);
    answered(&world, &held_sync, 1.0);
    assert_eq!(why(&world), ["printing"]);
    assert!(take.done().is_empty());
}

#[test]
fn a_printer_that_is_away_does_not_put_it_off() {
    let (world, take, held_sync) = updating(|_| ());
    world.machine().port.says(PrinterEvent::Lost { detail: "reset".into() });
    world.machine().is_quiet();
    until_due(&world, &held_sync);
    answered(&world, &held_sync, 1.0);
    answered(&world, &held_sync, 1.0);
    assert_eq!(take.done(), ["fetch".to_owned(), format!("place {NEWER}")]);
}

#[test]
fn a_file_that_cannot_be_removed_does_not_put_it_off() {
    let (world, take, held_sync) = updating(|_| ());
    world.machine().port.on_delete(|_| (Removal::Unconfirmed, "550 Delete operation failed.".into()));
    until_due(&world, &held_sync);
    world.answer(json!({"holds": true, "remove": [{"printer": P1, "file": OURS}]}));
    (0..3).for_each(|_| answered(&world, &held_sync, 1.0));
    assert!(world.machine().port.asked().contains(&Asked::Delete(OURS.into())));
    assert_eq!(take.done(), ["fetch".to_owned(), format!("place {NEWER}")]);
}

/// Each on its own: what a restart would cut beside a print.
#[test]
fn whatever_a_restart_would_cut_puts_it_off() {
    type Begin = fn(&World);
    let each: [(&str, Begin); 5] = [
        ("delivery", |world| {
            // The word on how a print went is still to be sent again.
            let ack = Ack { ok: true, ..Ack::default() };
            world.down(Some("ack"));
            world.run_loop.acknowledge(JOB, ack, Some(1e6), "");
        }),
        ("addition", |world| {
            world.next(
                "sync",
                Reply::Json(
                    200,
                    json!({"holds": true, "connection_changes": [{
                "id": "c0123456789abcdef", "printer": P2, "add": true, "values": {
                    "serial": "SERIALTWO", "access_code": "55667788", "address": "192.0.2.9"}}]}),
                ),
            );
        }),
        ("picture", |world| {
            world.next(
                "sync",
                Reply::Json(
                    200,
                    json!({"holds": true, "pictures_asked": [{
                "picture": "i0123456789abcdef", "printer": P1,
                "camera": {"form": "rtsps", "port": 322, "path": "/streaming/live/1"}}]}),
                ),
            );
        }),
        ("start", |world| {
            let of = Started { job: JOB.into(), name: OURS.into() };
            let hold = StartHold::sent(of, 1e9, PrinterState::Idle, &Timing::default());
            world.run().state().hold = Some(hold);
        }),
        ("settings_not_saved", |world| {
            // A file lies where the settings folder was, so the printer's new name is not written.
            std::fs::remove_dir_all(world.home()).unwrap();
            std::fs::write(world.home(), "").unwrap();
            let named = json!({"holds": true, "printers": [{"printer": P1, "name": "Another"}]});
            world.next("sync", Reply::Json(200, named));
        }),
    ];
    for (reason, begin) in each {
        // What is given to a thread of its own stays there.
        let (world, take, held_sync) = updating(|making| (making.pictures, making.held_jobs) = (true, true));
        begin(&world);
        until_due(&world, &held_sync);
        for _ in 0..3 {
            answered(&world, &held_sync, 1.0);
        }
        assert_eq!((why(&world), take.done()), (vec![json!(reason)], vec![]), "{reason}");
    }
}

#[test]
fn a_connector_that_is_not_paired_takes_none() {
    let (world, take, _) = updating(|making| making.settings = Settings::default());
    for _ in 0..3 {
        world.tick(600.0);
    }
    assert!(!world.sent("pair").is_empty() && take.done().is_empty());
}

/// The page would say that PenguinSlicer cannot connect to the printer.
#[test]
fn after_an_update_the_first_sync_waits_for_the_printers_first_word() {
    let world = World::made(Making { after_update: true, ..Making::default() });
    world.machine().port.says(PrinterEvent::Lost { detail: "not there yet".into() });
    world.machine().is_quiet();
    world.tick(1.0);
    assert!(world.sent("sync").is_empty());
    world.machine().port.says(PrinterEvent::Connected { tls_version: None });
    world.machine().shows("IDLE", "");
    world.tick(1.0);
    assert_eq!(world.synced()["printers"][0]["state"], "idle");

    // One that does not answer at all is told after a while.
    let world = World::made(Making { after_update: true, ..Making::default() });
    world.machine().port.says(PrinterEvent::Lost { detail: "off".into() });
    world.machine().is_quiet();
    world.tick(9.0);
    assert!(world.sent("sync").is_empty());
    world.tick(1.0);
    assert_eq!(world.synced()["printers"][0]["state"], "unreachable");
}
