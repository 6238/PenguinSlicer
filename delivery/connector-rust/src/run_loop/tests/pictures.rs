use super::*;
use crate::printer_values::{LIGHT_OFF, LIGHT_ON};

/// A printer with its chamber light off, that does what it is told to the light.
fn world_with_light() -> Arc<World> {
    let world = World::made(Making { pictures: true, held_jobs: true, ..Making::default() });
    let machine = world.machine();
    lights(&machine, false);
    let of = Arc::downgrade(&machine);
    machine.port.on_send(move |command| {
        if let (Command::Light { on, .. }, Some(machine)) = (command, of.upgrade()) {
            lights(&machine, *on);
        }
        Sent::Left
    });
    world.tick(1.0);
    world
}

fn lights(machine: &Machine, on: bool) {
    let mode = if on { LIGHT_ON } else { LIGHT_OFF };
    let mut status = status("IDLE", "");
    status["lights_report"] =
        json!([{"node": "chamber_light", "mode": mode}, {"node": "chamber_light2", "mode": mode}]);
    *lock(&machine.status) = Some(status);
}

fn asks() -> Value {
    json!({"pictures_asked": [{"picture": "i0000000000000001", "printer": P1,
        "camera": {"form": "rtsps", "port": 322, "path": "/streaming/live/1"}}]})
}

fn switched(world: &World) -> Vec<bool> {
    let on = |command| if let Command::Light { on, .. } = command { Some(on) } else { None };
    world.machine().port.sent().into_iter().filter_map(on).collect()
}

#[test]
fn a_picture_a_sync_asks_for_is_taken_once_with_the_printers_own_light() {
    let world = world_with_light();
    world.answer(asks());
    world.tick(5.0);
    // On the printer's own thread, with passes of the main loop in its waits. PenguinSlicer asks for the
    // picture until it has it.
    let camera = world.runners.named(&format!("camera-{P1}"));
    assert!(camera.release());
    world.tick(5.0);
    assert!(!camera.release());
    let sent = lock(&world.pictures).clone();
    let [picture] = &sent[..] else { panic!("{sent:?}") };
    assert_eq!((&picture["picture"], &picture["printer"]), (&json!("i0000000000000001"), &json!(P1)));
    assert_eq!((&picture["light"], &picture["format"]), (&json!("turned_on"), &json!("h264")));
    let switched = switched(&world);
    assert!(switched.contains(&true) && switched.last() == Some(&false), "{switched:?}");
}

#[test]
fn a_run_that_stops_takes_no_more_pictures() {
    let world = world_with_light();
    world.run_loop.stop();
    world.run_loop.shutdown();
    // An answer that was on its way.
    world.answer(asks());
    world.run_loop.post_sync(Fields::new(), Carried::default(), false);
    assert!(!world.runners.named(&format!("camera-{P1}")).release());
}
