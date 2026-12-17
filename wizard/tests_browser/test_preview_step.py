"""The Preview step's submitting, following and failures in Chromium (wizard/README-details.md,
"The slicing card", "No room to wait", "When a slice fails"): the plate submitted on entering the
step, the slicing card drawn from the progress stream with no Cancel button, its times moving with
the page's clock, the placeholder once the plate is sliced and Next to the Send step, the amber
message of no room to wait, and a failure's red message with its buttons and Orca's sentence
under folded Details, each sentence as text, at 320 px with no sideways scroll.

Time in the page is Playwright's fake clock: the card's times move only when a test moves it. The
Layout step's view draws on animation frames, which the paused clock never runs; the plate's
instances join it all the same, from the worker, an event the test waits on."""
import json
import urllib.parse
from pathlib import Path

from tests_browser.conftest import Wizard
from tests_browser.fake_front_server import error_report, example, progress_event, stream, version_event
from tests_browser.test_parts_step import choose, no_sideways_scroll

PARTS = Path(__file__).resolve().parent.parent.parent / "contracts" / "examples" / "parts"
JOB = "3f9a1c2b"
EVENTS = f"/api/slices/{JOB}/events"


def running(**fields):
    return {"job": JOB, "state": "running", "stage": "generating_infill", "stage_label": "Generating infill",
            "fraction": 0.42, "elapsed_s": 31.5, "expected_s": 75, "sequence": 17, **fields}


def open_preview(page, server, width=320):
    """The wizard with the contract's bracket and spacer on the plate, laid out, on the Preview step."""
    w = Wizard(page, server, width=width)
    w.page.check("#upload-units input[value=mm]")
    choose(w, ("Bracket.stl", (PARTS / "bracket.stl").read_bytes()), ("Spacer.stl", (PARTS / "spacer.stl").read_bytes()))
    w.until("return wizard.parts.rows().length === 2 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.store.get().step === 'layout' && wizard.layout.model().instances.length === 2 "
            "&& wizard.layout.model().instances.every((i) => i.bounds) && wizard.layout.model().status.ok;")
    w.run("await wizard.layout.idle();")
    w.page.click("#stepbar li[data-step=preview]")
    w.until("return wizard.store.get().step === 'preview' && wizard.slicing.model().kind !== 'idle';")
    return w


def until_drawn(w):
    """Moves the page's clock a frame at a time until the layer preview has drawn its first layer."""
    for _ in range(400):
        if w.run("return !document.getElementById('btn-layer-up').disabled;"):
            return
        w.page.clock.run_for(50)
    raise AssertionError("the layer preview never drew its first layer")


def no_sideways_scroll_reading_and_drawn(w):
    """No sideways scroll in both states of a sliced plate's result, each reached on purpose: while
    the layer preview reads the sliced file (it stays so until the clock moves a frame) and once its
    first layer is drawn. Returns what reaches past the panel in each, and the readout when its
    words are cut rather than whole."""
    cut = "() => { const r = document.getElementById('layer-readout'); return r.scrollWidth > r.clientWidth ? ['layer-readout cut'] : []; }"
    w.until("return document.getElementById('layer-readout').getAttribute('aria-busy') === 'true';")
    reading = no_sideways_scroll(w.page) + w.page.evaluate(cut)
    until_drawn(w)
    return {"reading": reading, "drawn": no_sideways_scroll(w.page) + w.page.evaluate(cut)}


def submissions(server):
    return [json.loads(body) for (method, path, body) in server.bodies if method == "POST" and path == "/api/slices"]


def submitted(response):
    """Whether `response` is the front server's answer to a submission. The slicing card shows as
    a submission starts, before the front server has it; a test that counts submissions after a
    card waits for this answer first (`page.expect_response(submitted)`)."""
    return response.request.method == "POST" and urllib.parse.urlsplit(response.url).path == "/api/slices"


def test_entering_the_step_submits_the_plate_and_the_card_waits_behind_others_with_no_cancel(page, front_server):
    front_server.script("GET", EVENTS, stream(version_event(front_server.version), hold=True))
    with page.expect_response(submitted):
        w = open_preview(page, front_server)
    w.until("return wizard.slicing.model().kind === 'card';")
    [sent] = submissions(front_server)
    assert [i["ref"] for i in sent["instances"]] == ["p1", "p2"]
    assert sent["parts"]["p1"]["name"] == "Bracket"
    assert w.page.locator("#slice-card").is_visible()
    assert w.page.locator("#slice-stage").inner_text() == "Waiting for the slicer: 2 slices ahead of yours."
    assert w.page.locator("#slice-pct").inner_text() == ""
    assert w.page.locator("#slice-expected").inner_text() == ""
    assert w.page.locator(".slice-times").inner_text().startswith("0:00 waited")
    assert w.page.locator("#slice-stages li").count() == 13
    assert w.page.locator("#slice-stages li.now").inner_text() == "Waiting for the slicer"
    assert w.page.locator(".slice-actions").inner_text() == "Slicing goes on if you step back; change the plate and it starts again."
    assert w.page.locator("#slice-card button").count() == 0                  # no Cancel slice
    w.page.clock.run_for(12_000)
    assert w.page.locator("#slice-elapsed").inner_text() == "0:12"
    assert w.page.locator("#btn-next").is_disabled()
    assert no_sideways_scroll(page) == []
    assert w.problems == []


def test_slicing_draws_the_ring_the_stage_the_times_and_the_current_stage(page, front_server):
    front_server.script("GET", EVENTS, stream(version_event(front_server.version), progress_event(running()), hold=True))
    w = open_preview(page, front_server)
    w.until("return wizard.slicing.model().kind === 'card' && wizard.slicing.model().card.pct === '42%';")
    w.page.clock.run_for(1000)
    assert w.page.locator("#slice-pct").inner_text() == "42%"
    assert w.page.locator("#slice-stage").inner_text() == "Generating infill"
    # the time elapsed only: no time left, though the report carries the seconds expected (item 15)
    assert w.page.locator(".slice-times").inner_text() == "0:32 elapsed"
    assert w.page.locator("#slice-stages li.now").inner_text() == "Generating infill"
    assert w.page.locator("#slice-stages li.done").count() == 7
    width = w.page.evaluate("document.getElementById('slice-bar-fill').style.width")
    assert width == "42%"
    assert w.page.locator("#g-layers rect.on").count() == 2
    assert no_sideways_scroll(page) == []


def test_a_sliced_plate_shows_its_result_and_next_goes_to_the_send_step(page, front_server):
    w = open_preview(page, front_server)          # the default stream ends with the example's done report
    w.until("return wizard.slicing.model().kind === 'done';")
    assert not w.page.locator("#slice-card").is_visible()
    # the plate's filament: where a new plate starts, the built-in default's PETG
    assert w.page.locator("#preview-stats .stat strong").all_inner_texts() == ["36 min", "16 g PETG"]
    assert not w.page.locator("#btn-next").is_disabled()
    w.page.click("#btn-next")
    w.until("return wizard.store.get().step === 'send';")
    assert not w.page.locator("#btn-do").is_disabled()


def test_a_quantity_changed_after_slicing_holds_the_send_tab_and_the_preview_tab_slices_the_new_quantity(page, front_server):
    w = open_preview(page, front_server)
    w.until("return wizard.slicing.model().kind === 'done' && wizard.store.get().sliced;")
    w.page.click("#stepbar li[data-step=parts]")
    w.until("return wizard.store.get().step === 'parts';")
    for n in ("2", "1", "3"):          # raised, put back, raised again: only the last stands
        qty = w.page.locator("#parts-list .part-qty").nth(0)
        qty.fill(n)
        qty.press("Tab")
    w.until("return wizard.parts.rows()[0].quantity === 3 && !wizard.store.get().sliced;")
    w.page.click("#stepbar li[data-step=send]")
    assert w.page.locator("#step-why").inner_text() == "Preview first: the plate is not sliced yet."
    assert w.run("return wizard.store.get().step;") == "parts"
    # past the Layout step by its tab: the plate sliced is the one of the quantities as they stand
    w.page.click("#stepbar li[data-step=preview]")
    # sliced again: the plate was unsliced until the new slice's done report
    w.until("return wizard.store.get().step === 'preview' && wizard.store.get().sliced;")
    sent = submissions(front_server)
    assert len(sent) == 2
    assert sorted(i["ref"] for i in sent[1]["instances"]) == ["p1", "p1", "p1", "p2"]
    assert len(w.run("return wizard.storage.plate().instances;")) == 4
    assert w.problems == []


def test_no_room_to_wait_is_an_amber_message_with_slice_again(page, front_server):
    busy = error_report("slice.busy", message="The slicer is busy with other plates.", remedy="Wait a minute and slice again.", retryable=True)
    front_server.script("POST", "/api/slices", (503, busy))
    w = open_preview(page, front_server)
    w.until("return wizard.slicing.model().kind === 'busy';")
    box = w.page.locator("#preview-errors .msg.warn")
    assert box.locator(".what").inner_text() == "The slicer is busy with other plates."
    assert box.locator(".todo").inner_text() == "Wait a minute and slice again. Your plate is unchanged."
    assert box.locator("button").all_inner_texts() == ["Slice again"]
    box.locator("button").click()
    w.until("return wizard.slicing.model().kind === 'done';")
    assert len(submissions(front_server)) == 2
    assert no_sideways_scroll_reading_and_drawn(w) == {"reading": [], "drawn": []}


def test_a_failed_slice_is_a_red_message_with_its_buttons_and_orcas_sentence_under_details(page, front_server):
    error = {**example("error-report-orca-sentence.json"), "message": "<b>Tower #1</b> has nothing to print & more."}
    front_server.script("GET", EVENTS, stream(version_event(front_server.version), progress_event(running(state="failed", error=error, sequence=20))))
    w = open_preview(page, front_server)
    w.until("return wizard.slicing.model().kind === 'failed';")
    box = w.page.locator("#preview-errors .msg.error")
    assert box.locator(".what").inner_text() == "<b>Tower #1</b> has nothing to print & more."
    assert box.locator(".what b").count() == 0                                # text, not markup
    assert box.locator(".todo").inner_text() == error["remedy"]
    assert box.locator(".acts button").all_inner_texts() == ["Turn on Supports and slice again", "Back to Layout"]
    details = box.locator("details")
    assert details.get_attribute("open") is None                             # folded
    assert details.locator("summary").inner_text() == "Details"
    details.locator("summary").click()
    assert details.inner_text().endswith("Orca Slicer: Object can't be printed for empty layer between 9.9 and 11.34.")
    assert "orca code" not in box.inner_text()                               # the detail is never shown
    assert w.page.locator("#btn-next").is_disabled()
    box.locator(".acts button", has_text="Back to Layout").click()
    w.until("return wizard.store.get().step === 'layout';")
    assert no_sideways_scroll(page) == []


def test_rests_on_an_edge_offers_back_to_layout_only(page, front_server):
    error = example("error-report-rests-on-an-edge.json")
    front_server.script("GET", EVENTS, stream(version_event(front_server.version), progress_event(running(state="failed", error=error, sequence=20))))
    w = open_preview(page, front_server)
    w.until("return wizard.slicing.model().kind === 'failed';")
    box = w.page.locator("#preview-errors .msg.error")
    assert box.locator(".what").inner_text() == error["message"]
    assert box.locator(".acts button").all_inner_texts() == ["Back to Layout"]
    assert box.locator("details").count() == 0
