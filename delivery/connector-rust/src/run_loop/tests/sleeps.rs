//! The computer sleeps, and what a command to the printer rests on is as old as it really is. The harness
//! shows the rest (delivery/tests/test_start_decided.py and test_print_stop_together.py), where only the
//! wall clock tells of a sleep.

use super::*;
use crate::relay_client::WarningAsked;

const HOURS: f64 = 3.0 * 3600.0;
/// Which clocks go on in a sleep: `now`, `counting`, the wall clock.
const SLEEPS: [(bool, bool, bool); 4] = [
    // Linux and macOS.
    (false, true, true),
    // Windows.
    (true, true, true),
    // Only the wall clock tells.
    (false, false, true),
    // The wall clock was put back meanwhile.
    (false, true, false),
];

#[test]
fn a_moment_is_as_old_as_the_longest_of_the_clocks_shows() {
    let clock = FakeClock::new();
    for how in SLEEPS {
        let moment = clock.moment();
        clock.advance(2.0);
        clock.computer_sleeps(HOURS, how);
        assert!(clock.since(moment) >= HOURS, "{how:?}");
    }
    // A time server's correction, and a clock put back.
    for step in [4.0, -4.0, -HOURS] {
        let moment = clock.moment();
        clock.advance(2.0);
        clock.set_wall(clock.wall() + step);
        assert_eq!(clock.since(moment), 2.0, "{step}");
    }
}

#[test]
fn nothing_is_started_on_a_yes_or_a_report_from_before_a_sleep() {
    for how in SLEEPS {
        // The yes is still good and the report is not; the yes is old and a new report came.
        for (slept, reports) in [(30.0, false), (HOURS, true)] {
            let world = world();
            let (me, relay) = (Arc::downgrade(&world), world.relay.clone());
            world.http.answers(move |request| {
                if route(request) == "start" {
                    let world = me.upgrade().unwrap();
                    world.clock.computer_sleeps(slept, how);
                    if reports {
                        world.reports();
                    }
                }
                answered(&relay, request)
            });
            world.answer(jobs(&[job(JOB)]));
            world.tick(1.0);
            assert_eq!((world.code().as_str(), world.starts()), ("delivery.printer_unreachable_at_start", 0));
            assert!(world.run().state().hold.is_none() && !world.run().state().start_note.exists());
            assert!(world.machine().port.files.lock().unwrap().is_empty());
        }
    }
}

const MARK: &str = "0300400C00020001";
const ERROR: i64 = 0x0300_400C;

fn paused(world: &World) {
    let mut shown = status("PAUSE", OURS);
    (shown["print_error"], shown["err"]) = (ERROR.into(), MARK.into());
    *lock(&world.machine().status) = Some(shown);
}

fn asked(world: &World, id: &str) -> WarningAsked {
    WarningAsked {
        id: id.into(),
        printer: Some(P1.into()),
        watch: world.run().sighting.sight().watch.unwrap().id,
        answer: WarningAnswer::Ignore,
        print_error: ERROR,
        mark: MARK.into(),
    }
}

fn answers_sent(world: &World) -> usize {
    let sent = world.machine().port.sent();
    sent.iter().filter(|command| matches!(command, Command::AnswerWarning { .. })).count()
}

fn give(world: &World, id: &str) {
    let given = asked(world, id);
    let _answering = held(&world.run_loop.answering);
    world.run().on_warning_answer(Some(&given));
}

#[test]
fn a_warning_answer_that_waited_through_a_sleep_does_not_go() {
    let world = world();
    paused(&world);
    world.tick(1.0);
    // Too old a report to answer on.
    world.clock.advance(4.0);
    give(&world, "a0123456789abcdef");
    // Shorter than breaks the watch.
    world.clock.computer_sleeps(60.0, SLEEPS[0]);
    world.tick(0.0);
    assert_eq!(answers_sent(&world), 0);
    assert_eq!(world.tell.noted("warning_answer_held")[0]["why"], "not_known");
}

/// The main loop took its picture; then the printer paused, and the held sync's thread answered that pause;
/// then the main loop went on with its picture.
#[test]
fn a_look_from_before_the_pause_does_not_forget_that_it_was_answered() {
    let (armed, its): (Arc<Mutex<bool>>, Arc<OnceLock<Weak<World>>>) = Default::default();
    let (is_armed, of) = (armed.clone(), its.clone());
    let looked = Arc::new(move |_: &Picture| {
        if std::mem::take(&mut *lock(&is_armed)) {
            let world = of.get().unwrap().upgrade().unwrap();
            paused(&world);
            world.reports();
            give(&world, "a0123456789abcdef");
        }
    });
    let world = World::made(Making { looked, ..Making::default() });
    its.set(Arc::downgrade(&world)).unwrap();
    world.machine().shows("RUNNING", OURS);
    world.tick(1.0);
    *lock(&armed) = true;
    world.run().look();
    assert_eq!(answers_sent(&world), 1);
    give(&world, "a1111111111111111");
    assert_eq!(answers_sent(&world), 1);
    assert_eq!(world.tell.noted("warning_answer_held")[0]["why"], "already_answered");
}

#[test]
fn a_fault_after_the_command_leaves_the_printer_held() {
    let points = FakePoints::new(|point| {
        assert_ne!(point, Point::Sent, "a fault of the connector's own");
        Ok(())
    });
    let world = World::made(Making { points, ..Making::default() });
    world.answer(jobs(&[job(JOB)]));
    world.tick(1.0);
    assert_eq!((world.code().as_str(), world.starts()), ("delivery.job_failed", 1));
    assert!(world.run().state().hold.as_ref().is_some_and(|hold| hold.is_for(JOB)));
}
