//! The run loop on the released program's own threads (`system.rs`), where a lock held too long or not at
//! all shows. The threads are put in order by signals. A `recv_timeout` is the ceiling of a test that has
//! already failed, never a wait.

use std::sync::mpsc::{Receiver, Sender, channel};
use std::time::Duration;

use super::*;

const ANSWER: &str = "a0123456789abcdef";
const MARK: &str = "0300400C00020001";
const ERROR: i64 = 0x0300_400C;

/// A thing that happens once, on one thread, and is waited for on another.
struct Signal(Sender<()>, Mutex<Receiver<()>>);

impl Signal {
    fn new() -> Arc<Self> {
        let (give, take) = channel();
        Arc::new(Self(give, Mutex::new(take)))
    }

    fn give(&self) {
        self.0.send(()).unwrap();
    }

    /// False when it never came.
    fn came(&self) -> bool {
        lock(&self.1).recv_timeout(Duration::from_secs(10)).is_ok()
    }
}

fn threads() -> Arc<Threads> {
    Arc::new(Threads::new(Arc::new(|name, said| eprintln!("{name}: {said}"))))
}

/// The start command is out: `out` is given, and the printer takes it once `goes_on` is. It then says
/// nothing. Whether `goes_on` came is sent on.
fn start_held_open(world: &World) -> (Arc<Signal>, Arc<Signal>, Receiver<bool>) {
    let (out, goes_on, (tell, told)) = (Signal::new(), Signal::new(), channel());
    let (is_out, may_go) = (out.clone(), goes_on.clone());
    *lock(&world.machine().on_start) = Box::new(move |_| {
        is_out.give();
        tell.send(may_go.came()).unwrap();
        Sent::MayHaveLeft("no word".into())
    });
    (out, goes_on, told)
}

/// The main loop goes on while the start command is on its way, up to five seconds for a slow printer.
#[test]
fn a_pass_is_made_while_the_start_command_goes() {
    let world = World::made(Making { threads: Some(threads()), ..Making::default() });
    let (out, goes_on, told) = start_held_open(&world);
    world.answer(jobs(&[job(JOB)]));
    world.tick(1.0);
    assert!(out.came());
    let syncs = world.sent("sync").len();
    world.tick(5.0);
    goes_on.give();
    assert!(told.recv().unwrap(), "the pass waited for the start command");
    assert_eq!(world.sent("sync").len(), syncs + 1);
    assert_eq!(world.synced()["printers"][0]["job_progress"]["stage"], "starting");
    world.clock.stop.ask();
    world.run_loop.shutdown();
}

#[test]
fn a_connector_stopped_after_the_command_leaves_its_start_note() {
    let world = World::made(Making { threads: Some(threads()), ..Making::default() });
    let (out, goes_on, _told) = start_held_open(&world);
    world.answer(jobs(&[job(JOB)]));
    world.tick(1.0);
    assert!(out.came());
    world.clock.stop.ask();
    goes_on.give();
    world.run_loop.shutdown();
    assert!(world.run().state().start_note.exists() && world.acks().is_empty());
    // The next process holds the printer for it.
    let next = World::made(Making { folder: world.folder.clone(), ..Making::default() });
    assert!(next.run().state().hold.as_ref().is_some_and(|hold| hold.is_for(JOB)));
}

/// The main loop sends a warning answer that waited for a report, while the held sync's thread has an
/// answer in hand that withdraws it: that one waits for the whole of the first.
#[test]
fn a_waiting_warning_answer_is_sent_or_withdrawn_and_never_both() {
    let threads = threads();
    let held_sync = threads.worker("held sync");
    let making = Making { threads: Some(threads), held_sync: Some(held_sync.clone()), ..Making::default() };
    let world = World::made(making);
    let (relay, answers) = (world.relay.clone(), Signal::new());
    let may_answer = answers.clone();
    world.http.answers(move |request| {
        if request.body.as_ref().is_some_and(|body| body["hold"] == true) {
            assert!(may_answer.came());
            return Ok(json_answer(200, &json!({"holds": true})));
        }
        answered(&relay, request)
    });
    world.answer(json!({"holds": true}));
    world.tick(1.0);
    // The held sync goes out, and stays.
    world.tick(1.0);

    let mut shown = status("PAUSE", OURS);
    (shown["print_error"], shown["err"]) = (ERROR.into(), MARK.into());
    *lock(&world.machine().status) = Some(shown);
    world.tick(1.0);
    let watch = world.run().sighting.sight().watch.unwrap().id;
    let given = json!([{"id": ANSWER, "watch": watch, "answer": "ignore", "print_error": ERROR,
                        "mark": MARK, "printer": P1}]);
    world.answer(json!({"holds": true, "warning_answers": given}));
    // The last report is too old to answer on, so the answer waits.
    world.clock.advance(10.0);
    world.run_loop.tick();

    let (of, apart) = (Arc::downgrade(&world), Arc::new(Mutex::new(vec![])));
    let seen = apart.clone();
    world.machine().port.on_send(move |_| {
        lock(&seen).push(of.upgrade().unwrap().run_loop.answering.try_lock().is_err());
        answers.give();
        Sent::Left
    });
    world.tick(1.0);
    held_sync.finish();
    assert_eq!(*lock(&apart), [true], "the lock was not held as the answer went");
    assert!(world.tell.noted("warning_answer_held").is_empty());
    assert_eq!(world.tell.noted("warning_answer_sent").len(), 1);
}
