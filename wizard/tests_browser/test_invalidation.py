"""No change to the inputs leaves an old sliced file on offer, in Chromium (phase 2 review, item
22; wizard/README-details.md, "A sliced plate is the plate as it stands"): the cases that take a
real page, whose every use of the sliced file is drawn from one model. A slice that ends on the
Layout step after an instance moved; the configuration read again on the Send step; a part still
arriving when the Preview step is entered. The fast suite's tests/invalidation.test.js holds every
input; the record of the review is
docs/orchestration/phase-2-feedback/records/invalidation-review.md.

Time in the page is Playwright's fake clock, moved by the test."""
from tests_browser.fake_front_server import (built_in_default_answer, example, held, part_record_of, progress_event,
                                             stream, version_event)
from tests_browser.test_parts_step import choose
from tests_browser.test_preview_step import PARTS, open_preview, running, submissions, submitted

JOB = "3f9a1c2b"
EVENTS = f"/api/slices/{JOB}/events"
SUMMARY = f"/api/slices/{JOB}/summary"
FILE = f"/api/slices/{JOB}/file"
DONE = example("wizard-front/slice-done.json")["progress"]


def asked_for_the_file(server):
    return [p for (m, p, _) in server.bodies if p.startswith(FILE) or p.startswith(SUMMARY)]


def test_a_slice_that_ends_after_an_instance_moved_on_the_layout_step_is_never_offered(page, front_server):
    first = stream(version_event(front_server.version), progress_event(running()), hold=True)
    front_server.script("GET", EVENTS, first, stream(version_event(front_server.version), progress_event(DONE)))
    w = open_preview(page, front_server)
    w.until("return wizard.slicing.model().kind === 'card';")
    w.page.click("#btn-back")
    w.until("return wizard.store.get().step === 'layout';")
    w.run("const [a] = wizard.layout.model().instances; wizard.layout.place([{ id: a.id, x: a.x + 5, y: a.y }]); "
          "await wizard.layout.endDrag(); await wizard.layout.idle();")
    moved = w.run("return wizard.storage.plate().instances[0].x;")
    first.release()
    for _ in range(200):                     # the page reopens the stream that closed, on its clock
        if w.run("return wizard.store.get().step === 'layout' && wizard.slicing.model().kind === 'changed';"):
            break
        w.page.clock.run_for(500)
    assert w.run("return wizard.slicing.model().kind;") == "changed"
    assert w.run("return wizard.store.get().sliced;") is False
    # the Send tab is held on the Layout step, and nothing of the old slice is asked for
    w.page.click("#stepbar li[data-step=send]")
    assert w.page.locator("#step-why").inner_text() == "Preview first: the plate is not sliced yet."
    assert w.run("return wizard.store.get().step;") == "layout"
    assert asked_for_the_file(front_server) == []
    # the Preview tab slices the plate as it stands
    w.page.click("#stepbar li[data-step=preview]")
    w.until("return wizard.store.get().step === 'preview' && wizard.slicing.model().kind === 'done';")
    sent = submissions(front_server)
    assert len(sent) == 2
    assert sent[1]["instances"][0]["x"] == moved
    assert w.problems == []


def test_the_configuration_read_again_on_the_send_step_waits_and_slice_again_takes_the_old_sliced_file_away(page, front_server):
    # From stage 3 (unit 3W5, the editing design's "A plate that is open when the configuration
    # changes") a newer configuration read on the Send step waits: the sliced file stays on offer
    # with the line "The configuration changed after these parts were sliced.", and its Slice again
    # takes the newer configuration, which takes the old sliced file away and slices again. Only a
    # browser shows the line drawn on the step and the button reaching the opening through main.js.
    w = open_preview(page, front_server, width=680)
    w.until("return wizard.slicing.model().kind === 'done';")
    w.page.click("#btn-next")
    w.until("return wizard.store.get().step === 'send';")
    assert w.page.locator("#send-summary .card").is_visible()
    assert not w.page.locator("#btn-do").is_disabled()
    # every profile of the built-in default edited, from this read on
    edited = {**built_in_default_answer(), "revision": "r-2"}
    for filament in edited["configuration"]["filaments"]:
        for profile in filament["profiles"]:
            profile["overrides"] = {**(profile.get("overrides") or {}), "wall_loops": "5"}
    front_server.configuration_new = edited
    w.run("await wizard.panel.reloadConfiguration();")
    w.until("return document.querySelector('#send-printer .config-changed') !== null;")
    line = w.page.locator("#send-printer .config-changed")
    assert line.inner_text() == "The configuration changed after these parts were sliced. Slice again"
    assert w.run("return wizard.store.get().step;") == "send"
    assert w.page.locator("#send-summary .card").is_visible()
    assert not w.page.locator("#btn-do").is_disabled()
    assert len(submissions(front_server)) == 1
    # the next slice's stream waits, so that the step it lands on can be seen
    front_server.script("GET", EVENTS, stream(version_event(front_server.version), progress_event(running()), hold=True))
    # The card shows as the submission starts, before it reaches the front server: the
    # submission's answer is the event that says the front server has it.
    with w.page.expect_response(submitted):
        line.locator("button.config-slice-again").click()
    w.until("return wizard.store.get().step === 'preview' && wizard.slicing.model().kind === 'card';")
    assert w.run("return wizard.store.get().configurationWaiting;") is None
    sent = submissions(front_server)
    assert len(sent) == 2
    assert sent[1]["overrides"]["wall_loops"] == "5"
    assert w.run("return wizard.store.get().sliced;") is False
    assert not w.page.locator("#preview-result").is_visible()
    w.page.click("#stepbar li[data-step=send]")
    assert w.page.locator("#step-why").inner_text() == "Preview first: the plate is not sliced yet."
    assert w.problems == []


def test_a_part_still_arriving_when_the_preview_step_is_entered_is_waited_for_and_sliced_with_the_plate(page, front_server):
    w = open_preview(page, front_server)
    w.until("return wizard.slicing.model().kind === 'done';")
    w.page.click("#stepbar li[data-step=parts]")
    w.until("return wizard.store.get().step === 'parts';")
    ring = (PARTS / "ring.stl").read_bytes()
    upload = held(201, part_record_of("/api/parts?units=mm", ring))
    front_server.script("POST", "/api/parts", upload)
    choose(w, ("Ring.stl", ring))
    upload.arrived.wait(10)
    w.page.click("#stepbar li[data-step=preview]")
    w.until("return wizard.store.get().step === 'preview' && wizard.slicing.model().kind === 'card';")
    assert w.page.locator("#slice-stage").inner_text() == "Waiting for your parts to arrive"
    assert not w.page.locator("#preview-result").is_visible()
    assert len(submissions(front_server)) == 1
    upload.release()
    w.until("return wizard.slicing.model().kind === 'done' && wizard.store.get().sliced;")
    sent = submissions(front_server)
    assert len(sent) == 2
    assert sorted(p["name"] for p in sent[1]["parts"].values()) == ["Bracket", "Ring", "Spacer"]
    # a part that joins the plate on this step says nothing of joining it later
    assert "arrived after you left" not in w.page.locator("#wizard").inner_text()
    assert w.problems == []
