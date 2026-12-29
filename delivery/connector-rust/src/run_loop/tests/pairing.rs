use super::*;

const CODE: &str = "ABCD2345";

fn unpaired() -> Arc<World> {
    let settings = Settings { token: String::new(), pairing_code: CODE.into(), ..paired(vec![]) };
    World::made(Making { settings, ..Making::default() })
}

fn gone(pairing: &str) -> Value {
    json!({"error": "unpaired", "removed": true, "pairing": pairing})
}

#[test]
fn a_code_is_offered_every_six_seconds_until_it_runs_out() {
    let world = unpaired();
    (0..61).for_each(|_| world.tick(1.0));
    assert_eq!(world.sent("pair").len(), 11);
    assert_eq!(world.sent("pair")[0]["code"], CODE);
    assert_eq!(world.said("Pairing code: ABCD-2345."), 1);
    assert_eq!(world.tell.noted("pairing_waiting").len(), 2);
    assert!(world.sent("sync").is_empty());
    world.tick(900.0);
    assert_eq!(world.said("The pairing code ABCD-2345 ran out after 15 minutes. The new pairing code: "), 1);
    let new = world.sent("pair").pop().unwrap()["code"].as_str().unwrap().to_owned();
    assert_ne!(new, CODE);
    assert_eq!(crate::pairing::load_code(&world.home().join("pairing-code.json")), Some(new));
}

#[test]
fn an_offer_that_fails_or_is_limited_waits() {
    let world = unpaired();
    world.next("pair", Reply::Json(429, json!({})));
    world.tick(1.0);
    let wait = world.tell.noted("pairing_rate_limited")[0]["wait_s"].as_f64().unwrap();
    world.tick(wait - 0.5);
    assert_eq!(world.sent("pair").len(), 1);
    world.next("pair", Reply::Failed(NoAnswer::NoConnection));
    world.tick(1.0);
    assert_eq!(world.sent("pair").len(), 2);
    // Its own six seconds, though the wait after the failure is one.
    world.tick(5.0);
    assert_eq!(world.sent("pair").len(), 2);
    world.tick(1.0);
    assert_eq!(world.sent("pair").len(), 3);
}

#[test]
fn a_code_that_the_command_pair_writes_is_taken_up_at_once_and_a_used_one_never_again() {
    let world = unpaired();
    world.tick(1.0);
    let file = Home(world.home()).pairing_code();
    crate::pairing::save_code(&file, "7F3K9XQ2").unwrap();
    world.next("pair", Reply::Json(200, json!({"token": "TOKEN-TWO", "connector_name": "Shop"})));
    world.tick(1.0);
    assert_eq!(world.sent("pair")[1]["code"], "7F3K9XQ2");
    assert_eq!((world.saved().token.as_str(), file.exists()), ("TOKEN-TWO", false));
    assert_eq!(world.said("The printer connector is paired with PenguinSlicer as Shop."), 1);
    world.tick(0.0);
    assert_eq!(world.sent("sync").len(), 1);

    // Its token refused, the used code is not offered from a file that came back.
    crate::pairing::save_code(&file, "7F3K9XQ2").unwrap();
    world.next("sync", Reply::Json(401, json!({"error": "repair"})));
    world.tick(5.0);
    world.tick(1.0);
    assert_ne!(world.sent("pair").pop().unwrap()["code"], "7F3K9XQ2");
}

#[test]
fn a_new_pairing_keeps_the_printers_and_marks_those_it_does_not_name() {
    let of = vec![printer(P1, "SERIAL-ONE", "One"), printer(P2, "SERIAL-TWO", "Two")];
    let settings = Settings { token: String::new(), pairing_code: CODE.into(), ..paired(of) };
    let world = World::made(Making { settings, ..Making::default() });
    world.next("pair", Reply::Json(200, json!({"token": "TOKEN-TWO", "kept": [P1]})));
    world.tick(1.0);
    assert_eq!(world.sent("pair")[0]["pairing"], json!({"group": "group", "paired_at": PAIRED_AT}));
    let kept: Vec<_> = world.saved().printers.iter().map(|own| (own.printer.clone(), own.unknown)).collect();
    assert_eq!(kept, [(P1.into(), false), (P2.into(), true)]);
    assert_eq!(world.run_loop.runs().len(), 1);
    assert_eq!(world.machine_of("SERIAL-TWO").port.asked().last(), Some(&Asked::Disconnect));
    assert_eq!(world.said("PenguinSlicer has no record of the printer Two."), 1);
}

#[test]
fn a_refused_token_brings_a_new_code_and_the_printers_stay() {
    let world = world();
    world.next("sync", Reply::Json(401, json!({"error": "repair"})));
    world.tick(1.0);
    assert_eq!((world.saved().token.as_str(), world.saved().printers.len()), ("", 1));
    assert_eq!((world.said(TOKEN_REFUSED), world.said("Pairing code: CAFE-0001.")), (1, 1));
    // A late refusal of a token no longer held changes nothing.
    world.run_loop.shared.relay.set_token("TOKEN-TWO");
    world.run_loop.token_rejected("TOKEN-ONE");
    assert_eq!((world.said(TOKEN_REFUSED), world.run_loop.shared.relay.token().as_str()), (1, "TOKEN-TWO"));
}

#[test]
fn a_connector_that_someone_removed_forgets_that_pairings_printers_once() {
    let world = world();
    std::fs::write(world.home().join(format!("start-{P1}.json")), "{}").unwrap();
    world.next("sync", Reply::Json(403, gone(PAIRED_AT)));
    world.tick(1.0);
    let saved = world.saved();
    assert_eq!((saved.token.as_str(), saved.printers.len()), ("", 0));
    assert!(world.run_loop.runs().is_empty());
    assert!(!world.home().join(format!("start-{P1}.json")).exists());
    let sent = crate::relay_client::SentToken("TOKEN-ONE".into());
    world.run_loop.on_removed(&RelayError::Removed { what: "sync", pairing: PAIRED_AT.into(), sent });
    assert_eq!(world.said("It no longer keeps the access codes of the printers it served there."), 1);
    world.tick(1.0);
    assert_eq!(world.sent("pair").len(), 1);
}

#[test]
fn a_removal_heard_at_the_gate_starts_nothing() {
    let world = world();
    world.answer(jobs(&[job(JOB)]));
    world.next("start", Reply::Json(403, gone(PAIRED_AT)));
    world.tick(1.0);
    assert_eq!((world.starts(), world.acks().len(), world.saved().printers.len()), (0, 0, 0));
}

#[test]
fn a_pairing_not_recognised_changes_nothing_and_is_said_once() {
    for refusal in [json!({"error": "unpaired"}), gone("2020-01-01T00:00:00Z")] {
        let world = world();
        for _ in 0..3 {
            world.next("sync", Reply::Json(403, refusal.clone()));
        }
        (0..20).for_each(|_| world.tick(1.0));
        assert!(world.sent("sync").len() > 3);
        assert_eq!((world.saved().token.as_str(), world.saved().printers.len()), ("TOKEN-ONE", 1));
        assert_eq!(world.said("PenguinSlicer did not recognise this printer connector's pairing."), 1);
        // Said again when it comes again after an answer.
        world.next("sync", Reply::Json(403, refusal));
        world.tick(6.0);
        assert_eq!(world.said("PenguinSlicer did not recognise this printer connector's pairing."), 2);
    }
}

#[test]
fn a_new_token_is_used_once_it_is_saved() {
    let world = world();
    world.next("sync", Reply::Json(200, json!({"token": "TOKEN-TWO"})));
    world.tick(1.0);
    assert_eq!(world.saved().token, "TOKEN-TWO");
    assert_eq!(world.run_loop.shared.relay.token(), "TOKEN-TWO");

    // The settings file cannot be written: its second file is in the way.
    std::fs::create_dir(world.home().join("config.toml.tmp")).unwrap();
    world.next("sync", Reply::Json(200, json!({"token": "TOKEN-THREE"})));
    world.tick(5.0);
    assert_eq!(world.run_loop.shared.relay.token(), "TOKEN-TWO");
    assert_eq!(world.tell.noted("token_not_saved").len(), 1);
    std::fs::remove_dir(world.home().join("config.toml.tmp")).unwrap();
    world.next("sync", Reply::Json(200, json!({"token": "TOKEN-THREE"})));
    world.tick(5.0);
    assert_eq!(world.saved().token, "TOKEN-THREE");
}

#[test]
fn a_new_code_that_cannot_be_written_is_offered_from_memory() {
    let settings = Settings { token: String::new(), ..paired(vec![]) };
    let making = Making { settings, ..Making::default() };
    std::fs::create_dir(making.folder.path().join("pairing-code.json")).unwrap();
    let world = World::made(making);
    world.tick(1.0);
    world.tick(6.0);
    let offered: Vec<_> = world.sent("pair").iter().map(|body| body["code"].clone()).collect();
    assert_eq!((offered.len(), &offered[0]), (2, &offered[1]));
    assert_eq!(world.tell.noted("code_not_written").len(), 1);
}
