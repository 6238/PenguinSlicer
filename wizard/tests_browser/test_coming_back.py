"""Coming back, reloading for a new version and the page's reports about itself, in Chromium
(wizard/README-details.md, "When a user comes back", "Reloading for a new version", "What the
wizard reports about itself"): a refresh of a tab whose plate was sliced opens on the Preview step
with "Back where you were"; a page that sees a newer version reloads itself at a move between
steps, on the step it moved to, and says nothing; an uncaught error and a rejected promise nobody
handled are each sent as a page_failed report; leaving the Layout step after a drag, and the
Preview step after the layer preview drew, each sends one drawing summary with no part name; a
second use of either view is measured afresh.

The Layout view's tests of one drag are on the real clock, since the view draws on the browser's
animation frames; the test of a second use, which compares the two uses' figures, moves the
page's fake clock a frame at a time, so that no figure is the machine's. Every wait is for an
event, never a duration."""
import json

import pytest

from tests_browser.conftest import Wizard
from tests_browser.fake_front_server import progress_event, stream, version_event
from tests_browser.test_layout_step import bracket, open_layout, settle, spacer
from tests_browser.test_parts_step import choose
from tests_browser.test_preview_step import open_preview
from tests_browser.test_result_send import until_drawn

NEWER = "20261128T090000Z-ef45ab6"
BACK_SLICED = "Back where you were. Your plate was sliced and ready to send when you left."


def failure_reports(server):
    return [json.loads(body) for (method, path, body) in server.bodies if path == "/api/reports/failure"]


def drawing_reports(server):
    return [(json.loads(body), body.decode("utf-8")) for (method, path, body) in server.bodies if path == "/api/reports/drawing"]


def drawing_answered(response):
    return response.url.endswith("/api/reports/drawing")


def drive_layers(w, jump_ms=0):
    """Drives the layer preview's bar down and up on the fake clock, so that frames are drawn while
    the view moves. With `jump_ms`, the clock jumps that far once the drive has begun, firing each
    timer due at most once, as a thread held that long would: one interval between frames drawn
    while moving, and one gap between the hold meter's beats, of that length."""
    w.run("window.__driven = false; wizard.previewStep.view().drive('layers', 12).then(() => { window.__driven = true; });")
    if jump_ms:
        w.page.clock.run_for(50)
        assert not w.run("return window.__driven;"), "the drive ended before the jump"
        w.page.clock.fast_forward(jump_ms)
    w.move_until("return window.__driven;", 50)


def page_failed(response):
    request = response.request
    return request.url.endswith("/api/reports/failure") and '"page_failed"' in (request.post_data or "")


def notices(w):
    return w.page.locator("#notices .n-what").all_inner_texts()


def test_a_refresh_of_a_sliced_plate_opens_the_preview_step_with_back_where_you_were(page, front_server):
    w = open_preview(page, front_server)
    w.until("return wizard.slicing.model().kind === 'done';")
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.store.get().step === 'layout';")
    asked = len([p for p in front_server.requests if p == "/api/slices/3f9a1c2b"])
    w.reload()
    w.until("return wizard.store.get().step === 'preview' && wizard.slicing.model().kind === 'done';")
    assert len([p for p in front_server.requests if p == "/api/slices/3f9a1c2b"]) == asked + 1
    w.until("return document.querySelectorAll('#notices .n-what').length === 1;")
    assert notices(w) == [BACK_SLICED]
    assert len([b for (m, p, b) in front_server.bodies if m == "POST" and p == "/api/slices"]) == 1
    assert w.problems == []


def test_a_newer_version_reloads_the_page_at_a_move_between_steps_on_that_step_saying_nothing(page, front_server):
    w = open_preview(page, front_server)
    w.until("return wizard.slicing.model().kind === 'done';")
    # a deploy: the front server answers in a newer version, and serves the newer page
    front_server.version = NEWER
    front_server.page = front_server.page.replace("20261127T221405Z-0000000", NEWER)
    w.run("await wizard.api.get('/api/me');")
    assert w.run("return wizard.reloader.due();") is True
    with w.page.expect_navigation():
        w.page.click("#stepbar li[data-step=layout]")
    w.wait_opened()
    assert w.run("return wizard.version;") == NEWER
    w.until("return wizard.store.get().step === 'layout' && wizard.slicing.model().kind === 'done';")
    assert notices(w) == []
    assert w.run("return sessionStorage.getItem('penguinslicer.self_reload');") == ""
    assert w.run("return wizard.reloader.due();") is False
    assert w.problems == []


def test_a_page_loaded_before_a_deploy_draws_the_layer_preview_when_its_files_are_gone_from_the_server(page, front_server):
    # the page fetches every file of its own code when it loads and nothing later by name: the
    # preview's worker, started only when a sliced plate is shown, included
    w = Wizard(page, front_server)
    w.until("return true;")
    front_server.assets_gone = True
    from tests_browser.test_preview_step import PARTS
    from tests_browser.test_parts_step import choose
    w.page.check("#upload-units input[value=mm]")
    choose(w, ("Bracket.stl", (PARTS / "bracket.stl").read_bytes()), ("Spacer.stl", (PARTS / "spacer.stl").read_bytes()))
    w.until("return wizard.parts.rows().length === 2 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.store.get().step === 'layout' && wizard.layout.model().instances.length === 2 "
            "&& wizard.layout.model().instances.every((i) => i.bounds) && wizard.layout.model().status.ok;")
    w.run("await wizard.layout.idle();")
    w.page.click("#stepbar li[data-step=preview]")
    w.until("return wizard.slicing.model().kind === 'done';")
    until_drawn(w)
    assert [p for p in front_server.requests if p.startswith("/assets/")] == [p for p in front_server.requests[:w.opening_requests] if p.startswith("/assets/")]
    assert w.page.locator(".preview-view-message").inner_text() == ""


def test_an_uncaught_error_and_an_unhandled_rejection_are_each_sent_as_page_failed(page, front_server):
    # on the real clock: Playwright's fake clock throws a timer's error to the test, not to the page
    w = Wizard(page, front_server, fake_clock=False)
    # each wait is for the front server's answer to the report, so the fake server holds its body
    with w.page.expect_response(page_failed):
        w.page.evaluate("() => { setTimeout(() => { throw new TypeError('a fault of the page made on purpose'); }, 0); }")
    with w.page.expect_response(page_failed):
        w.page.evaluate("() => { Promise.reject(new RangeError('a promise rejected on purpose')); }")
    sent = [r for r in failure_reports(front_server) if r["what"] == "page_failed"]
    assert [r["detail"].split("\n")[0] for r in sent] == [
        "uncaught: TypeError: a fault of the page made on purpose",
        "unhandled rejection: RangeError: a promise rejected on purpose"]
    assert all(r["step"] == "parts" for r in sent)


def test_leaving_the_layout_step_after_a_drag_sends_one_drawing_summary_with_no_part_name(page, front_server):
    w = open_layout(page, front_server, [spacer(), bracket()])
    w.run("wizard.layoutStep.view().topView(); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));")
    a = w.run("return wizard.layout.model().instances[0];")
    start = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [a["x"], a["y"]])
    end = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [a["x"] + 30, a["y"]])
    # held until frames are drawn as it moves: the summary's rate is of the time between two of them
    w.page.mouse.move(start["x"], start["y"])
    w.page.mouse.down()
    for share in (0.2, 0.4, 0.6, 0.8, 1):
        frames = w.run("return wizard.layoutStep.view().frames();")
        w.page.mouse.move(start["x"] + (end["x"] - start["x"]) * share, start["y"] + (end["y"] - start["y"]) * share)
        w.until("return wizard.layoutStep.view().frames() > arg;", frames)
    w.page.mouse.up()
    settle(w)
    with w.page.expect_response(lambda r: r.url.endswith("/api/reports/drawing")):
        w.page.click("#stepbar li[data-step=parts]")
    w.until("return wizard.store.get().step === 'parts';")
    [(summary, text)] = drawing_reports(front_server)
    assert summary["view"] == "layout"
    assert summary["instances"] == 2
    assert summary["fps_typical"] > 0 and summary["fps_worst"] > 0
    assert summary["longest_hold_ms"] >= 0
    assert summary["drawing"] in ("software", "graphics_card")
    assert summary["panel_width_px"] > 0
    assert summary["in_onshape"] is False
    assert "first_layer_ms" not in summary
    assert "Spacer" not in text and "Bracket" not in text
    assert w.problems == []


LOSE_LAYOUT = """
    const view = wizard.layoutStep.view(), ext = view.renderer.getContext().getExtension('WEBGL_lose_context');
    await new Promise((resolve) => { view.canvas.addEventListener('webglcontextlost', resolve, { once: true }); ext.loseContext(); });
    await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    const before = view.frames();
    await new Promise((resolve) => { view.canvas.addEventListener('webglcontextrestored', resolve, { once: true }); ext.restoreContext(); });
    for (let i = 0; i < 200 && view.frames() === before; i += 1) await new Promise((r) => requestAnimationFrame(r));
    return view.frames() > before;
"""


@pytest.mark.draws
def test_the_layout_view_draws_again_after_its_drawing_context_is_lost_twice_and_reports_each_loss(page, front_server):
    from tests_browser.test_layout_step import PIXELS
    w = open_layout(page, front_server, [spacer(), bracket()])
    w.run("wizard.layoutStep.view().viewPlate(true); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));")
    for n in (1, 2):
        with page.expect_request(lambda r: r.url.endswith("/api/reports/failure")) as sent:
            assert w.run(LOSE_LAYOUT) is True, (n, "a frame drawn after the context came back")
        assert json.loads(sent.value.post_data)["what"] == "drawing_context_lost"
        assert json.loads(sent.value.post_data)["step"] == "layout"
        shares = w.run(PIXELS)
        assert 0.35 < shares["plate"] < 0.95, (n, shares)
        assert 0.002 < shares["coloured"] < 0.2, (n, shares)
    assert w.problems == []


def test_leaving_the_preview_step_after_the_layer_preview_drew_sends_its_drawing_summary(page, front_server):
    w = open_preview(page, front_server)
    w.until("return wizard.slicing.model().kind === 'done';")
    until_drawn(w)
    drive_layers(w)
    with w.page.expect_response(drawing_answered):
        w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.store.get().step === 'layout';")
    [(summary, text)] = drawing_reports(front_server)
    assert summary["view"] == "preview"
    assert summary["first_layer_ms"] >= 0
    assert summary["sliced_file_bytes"] > 0 and summary["sliced_file_lines"] > 0
    assert summary["instances"] == 2
    assert "Spacer" not in text and "Bracket" not in text
    assert w.problems == []


AWAY_MS = 60_000
JUMP_MS = 1_500


def test_a_second_use_of_the_layer_preview_is_timed_from_its_own_opening_and_measured_afresh(page, front_server):
    w = open_preview(page, front_server)
    w.until("return wizard.slicing.model().kind === 'done';")
    until_drawn(w)
    # the first use moves through one long interval, which is its worst frame and its longest hold
    drive_layers(w, jump_ms=JUMP_MS)
    with w.page.expect_response(drawing_answered):
        w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.store.get().step === 'layout';")
    # a minute away on the Layout step, then the same sliced plate's Preview step again
    w.move(AWAY_MS)
    opened = w.run("return Date.now();")
    w.page.click("#stepbar li[data-step=preview]")
    w.until("return wizard.store.get().step === 'preview';")
    w.move_until("return wizard.previewStep.view().summary().first_layer_ms !== null;", 50)
    since_opened = w.run("return Date.now();") - opened
    # a use is sent only with frames drawn while the view moved
    drive_layers(w)
    with w.page.expect_response(drawing_answered):
        w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.store.get().step === 'layout';")
    [(first, _), (second, _)] = drawing_reports(front_server)
    assert first["view"] == second["view"] == "preview"
    assert 0 <= second["first_layer_ms"] <= since_opened, ("timed from the second opening", second["first_layer_ms"])
    # a figure carried over from the first use would put the first use's jump in the second's
    assert first["fps_worst"] < 1 and first["longest_hold_ms"] >= JUMP_MS, first
    assert second["fps_worst"] > first["fps_worst"], (first, second)
    assert second["longest_hold_ms"] < JUMP_MS, (first, second)
    assert w.problems == []


def test_leaving_the_preview_step_stops_the_layer_preview_measuring_its_holds(page, front_server):
    # as the Layout view's, the layer preview's heartbeat beats only while its step is shown
    w = open_preview(page, front_server)
    w.until("return wizard.slicing.model().kind === 'done';")
    until_drawn(w)
    drive_layers(w)
    with w.page.expect_response(drawing_answered):
        w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.store.get().step === 'layout';")
    left = w.run("return wizard.previewStep.view().summary().longest_hold_ms;")
    # a thread held while the view is not in use is no hold of the view's
    w.page.clock.fast_forward(JUMP_MS)
    w.page.clock.run_for(50)
    assert w.run("return wizard.previewStep.view().summary().longest_hold_ms;") == left
    assert left < JUMP_MS
    assert w.problems == []


WALL_STEP_MS = 200
FRAME_MS = 16


def layout_on_the_fake_clock(page, server):
    """The Layout step with the contract's spacer and bracket, on the page's fake clock."""
    w = Wizard(page, server, width=320)
    w.run("wizard.settings.setQuick('supports', '0');")
    w.page.check("#upload-units input[value=mm]")
    choose(w, spacer(), bracket())
    w.move_until("return wizard.parts.rows().length === 2 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);", FRAME_MS)
    w.page.click("#stepbar li[data-step=layout]")
    w.move_until("return wizard.store.get().step === 'layout' && wizard.layout.model().instances.length === 2 "
            "&& wizard.layout.model().instances.every((i) => i.bounds) && wizard.layoutStep.view() && wizard.layoutStep.view().frames() > 0;", FRAME_MS)
    return w


def drag_on_the_fake_clock(w, dx, jump_ms=0):
    """Drags the first instance `dx` millimetres, a frame of the page's clock after each move. With
    `jump_ms`, the clock jumps that far halfway, firing each timer due at most once, as a thread
    held that long would: one interval between frames drawn while moving, and one gap between the
    hold meter's beats, of that length; the wall clock is then set back WALL_STEP_MS, as a
    machine's time keeping steps it, and the hold, measured on a clock that never steps, still
    counts in full."""
    w.run("wizard.layoutStep.view().topView();")
    w.page.clock.run_for(2 * FRAME_MS)
    a = w.run("return wizard.layout.model().instances[0];")
    start = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [a["x"], a["y"]])
    end = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [a["x"] + dx, a["y"]])
    p, steps = w.page, 12
    p.mouse.move(start["x"], start["y"])
    p.mouse.down()
    for k in range(1, steps + 1):
        p.mouse.move(start["x"] + (end["x"] - start["x"]) * k / steps, start["y"] + (end["y"] - start["y"]) * k / steps)
        p.clock.run_for(FRAME_MS)
        if jump_ms and k == steps // 2:
            p.clock.fast_forward(jump_ms)
            p.clock.set_system_time(w.run("return Date.now();") - WALL_STEP_MS)
    p.mouse.up()
    w.run("await wizard.layout.idle();")
    p.clock.run_for(2 * FRAME_MS)


def test_a_second_use_of_the_layout_view_measures_its_figures_afresh(page, front_server):
    # On the page's fake clock (unit 2J2): on the real clock, the second use's worst frame and
    # longest hold were the machine's, and a busy machine could make them the first's.
    w = layout_on_the_fake_clock(page, front_server)
    drag_on_the_fake_clock(w, 30, jump_ms=JUMP_MS)
    with w.page.expect_response(drawing_answered):
        w.page.click("#stepbar li[data-step=parts]")
    w.until("return wizard.store.get().step === 'parts';")
    # the Layout step shown again, and one drag with no jump
    w.page.click("#stepbar li[data-step=layout]")
    w.move_until("return wizard.store.get().step === 'layout' && wizard.layoutStep.view() && wizard.layoutStep.view().frames() > 0;", FRAME_MS)
    drag_on_the_fake_clock(w, -30)
    with w.page.expect_response(drawing_answered):
        w.page.click("#stepbar li[data-step=parts]")
    w.until("return wizard.store.get().step === 'parts';")
    [(first, _), (second, _)] = drawing_reports(front_server)
    assert first["view"] == second["view"] == "layout"
    # a figure carried over from the first use would put the first use's jump in the second's
    assert first["fps_worst"] < 1 and first["longest_hold_ms"] >= JUMP_MS, first
    assert second["fps_worst"] > first["fps_worst"], (first, second)
    assert second["longest_hold_ms"] < JUMP_MS, (first, second)
    assert w.problems == []


def test_a_request_answered_not_signed_in_makes_the_trip_and_comes_back_to_the_plate(page, front_server):
    """The front server restarted on one machine with no cookie key given: every cookie is
    unreadable, the next request is answered front.not_signed_in, and the page makes the trip,
    which the development identity's /signin ends at once, back on the same step with the plate
    as it was; the part whose upload was refused is uploaded again. On the real clock, since the
    page navigates."""
    w = Wizard(page, front_server, fake_clock=False)
    w.page.check("#upload-units input[value=mm]")
    w.page.set_input_files("#f-upload", [{"name": "Spacer.stl", "mimeType": "application/octet-stream", "buffer": spacer()[1]}])
    w.until("return wizard.parts.rows().length === 1 && wizard.parts.rows().every((r) => !r.arriving);")
    w.answered()                         # the next request refused is the upload, none of the opening's
    front_server.new_cookie_key()
    with w.page.expect_navigation():
        w.page.set_input_files("#f-upload", [{"name": "Bracket.stl", "mimeType": "application/octet-stream", "buffer": bracket()[1]}])
    w.wait_opened()
    w.until("return wizard.parts.rows().length === 2 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    assert [p for p in front_server.requests if p.startswith("/signin")] == ["/signin?return=%2Fapp"]
    uploads = [(m, p) for (m, p, _h) in front_server.request_headers if p.startswith("/api/parts")]
    assert len(uploads) == 3                     # the first part, the refused one, and it again
    assert w.run("return sessionStorage.getItem('penguinslicer.sign_in_trip');") == ""
    assert w.page.locator("#notices .notice").count() == 0
    # Chromium's own line for the refused upload, and nothing of the page's
    assert [p for p in w.problems if "status of 401" not in p] == []


def test_a_trip_made_while_following_a_slice_comes_back_to_the_slicing_card_saying_nothing(page, front_server):
    """The everyday case on one machine: the front server restarted with a new cookie key while a
    slice runs. The page was signed in once (the sign-in on from the start, so the opening made the
    trip); the new key makes that cookie unreadable, the progress stream's next asking is refused,
    and the page makes the trip and comes back to its running slice job on the Preview step, with
    no "Back where you were": the user sees only a moment's navigation. On the real clock, since
    the page navigates; each wait is for an event (the navigation, the page's state)."""
    from tests_browser.test_preview_step import EVENTS, JOB, PARTS, running
    from tests_browser.test_parts_step import choose
    front_server.new_cookie_key()
    first = stream(version_event(front_server.version), progress_event(running()), hold=True)
    front_server.script("GET", EVENTS, first, stream(version_event(front_server.version), progress_event(running(sequence=18)), hold=True))
    front_server.script("GET", f"/api/slices/{JOB}", (200, {"progress": running(sequence=18)}))
    w = Wizard(page, front_server, fake_clock=False)
    w.page.check("#upload-units input[value=mm]")
    choose(w, ("Bracket.stl", (PARTS / "bracket.stl").read_bytes()), ("Spacer.stl", (PARTS / "spacer.stl").read_bytes()))
    w.until("return wizard.parts.rows().length === 2 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.store.get().step === 'layout' && wizard.layout.model().instances.length === 2 "
            "&& wizard.layout.model().instances.every((i) => i.bounds) && wizard.layout.model().status.ok;")
    w.run("await wizard.layout.idle();")
    w.page.click("#stepbar li[data-step=preview]")
    w.until("return wizard.slicing.model().kind === 'card' && wizard.slicing.model().card.pct === '42%';")
    # the restart: a new key, and the open stream ends; the page's next asking is refused
    w.answered()
    front_server.new_cookie_key()
    with w.page.expect_navigation():
        first.release()
    w.wait_opened()
    w.until("return wizard.store.get().step === 'preview' && wizard.slicing.model().kind === 'card';")
    assert [p for p in front_server.requests if p.startswith("/signin")] == ["/signin?return=%2Fapp"] * 2
    assert w.run("return sessionStorage.getItem('penguinslicer.sign_in_trip');") == ""
    assert notices(w) == []
    assert len([b for (m, p, b) in front_server.bodies if m == "POST" and p == "/api/slices"]) == 1
    assert [p for p in w.problems if "status of 401" not in p] == []
