"""The Layout step in Chromium (wizard/README-details.md, "The Layout step"), its 3D view tested
coarsely as the details file asks: it draws, it fills roughly the expected part of the view, a drag
moves an instance, a problem shows its message, the rotation handle stays on its circle and Shift
snaps, a patch lays an instance down, the four keys do what the table says and Delete, Ctrl+D,
Ctrl+Z and Ctrl+Y do nothing, and the step works at 320 px with no sideways scroll at each width.
Chromium draws the view in software on a machine without a graphics card.

The page is left on the real clock here (`fake_clock=False`), since the view draws on the
browser's animation frames, which a paused fake clock never runs; every wait is for an event (the
page asked again until a state is reached), never a duration."""
from pathlib import Path

import pytest

from tests_browser.conftest import DRAWING_BUFFER, Wizard, zoom
from tests_browser.test_panel import no_sideways_scroll
from tests_browser.test_parts_step import choose

PARTS = Path(__file__).resolve().parent.parent.parent / "contracts" / "examples" / "parts"
LAYOUT = "section.step[data-step=layout]"
MAIN_THREAD_HOLD_MS = 250


def open_layout(page, server, files, width=320, quantities=None):
    w = Wizard(page, server, width=width, fake_clock=False)
    # The built-in default turns supports on; these tests are written at the 5 mm of supports off.
    w.run("wizard.settings.setQuick('supports', '0');")
    w.page.check("#upload-units input[value=mm]")       # the contract's parts are in millimetres
    choose(w, *files)
    w.until(f"return wizard.parts.rows().length === {len(files)} && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    for key_index, qty in (quantities or {}).items():
        w.run("wizard.parts.setQuantity(wizard.parts.rows()[arg[0]].key, arg[1]);", [key_index, qty])
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.store.get().step === 'layout' && wizard.layout.model().instances.length > 0 "
            "&& wizard.layout.model().instances.every((i) => i.bounds) && wizard.layoutStep.view() && wizard.layoutStep.view().frames() > 0;")
    w.answered()                # an answer of the opening still on its way could move what the step shows
    settle(w)
    return w


def settle(w):
    """Until the layout has nothing in hand and the view has drawn what it shows."""
    w.until("return (async () => { await wizard.layout.idle(); return true; })();")
    w.run("await wizard.layout.idle(); const v = wizard.layoutStep.view(); v.invalidate(); "
          "await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));")


def spacer():
    return ("Spacer.stl", (PARTS / "spacer.stl").read_bytes())


def bracket():
    return ("Bracket.stl", (PARTS / "bracket.stl").read_bytes())


def real(name):
    return (name, (PARTS / "real" / name).read_bytes())


PIXELS = """
    const { width: w, height: h, pixels: px } = wizard.layoutStep.view().snapshot();
    let background = 0, plate = 0, coloured = 0;
    for (let i = 0; i < px.length; i += 4) {
        const r = px[i], g = px[i + 1], b = px[i + 2];
        if (Math.abs(r - 0xf2) < 4 && Math.abs(g - 0xf4) < 4 && Math.abs(b - 0xf7) < 4) background++;
        else if (Math.max(r, g, b) - Math.min(r, g, b) > 24) coloured++;
        else plate++;
    }
    const n = w * h;
    return { background: background / n, plate: plate / n, coloured: coloured / n, w, h };
"""


@pytest.mark.draws
def test_the_view_draws_the_plate_and_its_instances_filling_roughly_the_expected_part_of_it(page, front_server):
    w = open_layout(page, front_server, [spacer(), bracket()])
    w.run("wizard.layoutStep.view().viewPlate(true); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));")
    shares = w.run(PIXELS)
    # seen from above, the plate fills most of the view and the two instances a small part of it
    assert 0.35 < shares["plate"] < 0.95, shares
    assert 0.002 < shares["coloured"] < 0.2, shares
    assert w.page.locator("#layout-alert").inner_text() == "✓ All 2 instances fit the plate."
    assert w.page.locator("#layout-info").inner_text() == "340 × 320 mm, up to 340 mm tall, 5 mm apart"
    assert w.page.locator("#layout-selection").inner_text() == "2 instances on the plate."
    assert w.problems == []


def drag(w, start, end, steps=8, button="left", shift=False):
    p = w.page
    p.mouse.move(start["x"], start["y"])
    if shift:
        p.keyboard.down("Shift")
    p.mouse.down(button=button)
    for k in range(1, steps + 1):
        p.mouse.move(start["x"] + (end["x"] - start["x"]) * k / steps, start["y"] + (end["y"] - start["y"]) * k / steps)
    p.mouse.up(button=button)
    if shift:
        p.keyboard.up("Shift")


def test_a_drag_moves_an_instance_and_a_problem_shows_its_message(page, front_server):
    w = open_layout(page, front_server, [spacer()], quantities={0: 2})
    w.run("wizard.layoutStep.view().topView(); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));")
    a, b = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y }));")
    end = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [a["x"] + 20, a["y"] + 5])
    there = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [b["x"], b["y"]])
    # from the instance's middle on the plate, so the move on the plate is the pointer's
    drag(w, there, end)
    settle(w)
    moved = w.run("return wizard.layout.model().instances[1];")
    assert abs(moved["x"] - (a["x"] + 20)) < 3 and abs(moved["y"] - (a["y"] + 5)) < 3, (moved, a)
    errors = w.page.locator("#layout-errors .msg.error .what")
    assert errors.count() == 1
    assert errors.inner_text() == "Spacer #1 and Spacer #2 are 0 mm apart; instances need 5 mm between them with supports off."
    assert w.page.locator("#layout-alert").get_attribute("class") == "layout-alert"
    assert w.page.locator("#layout-alert .first").inner_text() == errors.inner_text()
    assert w.page.locator("#btn-next").is_disabled()
    assert w.page.locator("#layout-errors .fix-first").inner_text() == "Fix this before Next:"
    # its button fixes it
    w.page.click("#layout-errors .msg.error .acts .btn")
    settle(w)
    assert w.page.locator("#layout-errors .msg.error").count() == 0
    assert w.page.locator("#layout-errors .msg.ok .what").inner_text() == "Arranged 2 instances."
    assert not w.page.locator("#btn-next").is_disabled()
    assert w.problems == []


def test_supports_turned_on_in_the_settings_step_widen_the_layout_steps_spacing_and_move_nothing(page, front_server):
    w = open_layout(page, front_server, [spacer()], quantities={0: 2})
    a, b = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y }));")
    # 7 mm apart: enough with supports off
    w.run("wizard.layout.place([{ id: arg[0], x: arg[1], y: arg[2] }]); await wizard.layout.endDrag();", [b["id"], a["x"], a["y"] + 37])
    settle(w)
    assert w.run("return wizard.layout.model().problems.length;") == 0
    w.run("wizard.settings.setQuick('supports', '1');")
    settle(w)
    assert w.run("return wizard.layout.model().problems.map((p) => p.what);") == [
        "Spacer #1 and Spacer #2 are 7 mm apart; instances need 12 mm between them with supports on."]
    assert w.run("return wizard.layout.model().instances[1].y;") == a["y"] + 37
    assert w.problems == []


def corner():
    return ("Corner.stl", (PARTS / "corner.stl").read_bytes())


def ring():
    return ("Ring.stl", (PARTS / "ring.stl").read_bytes())


def nest(w, places):
    """Every instance moved to its place ([x, y] of its footprint's centre), as drags would."""
    ids = w.run("return wizard.layout.model().instances.map((i) => i.id);")
    w.run("wizard.layout.place(arg); await wizard.layout.endDrag();", [{"id": i, "x": x, "y": y} for i, (x, y) in zip(ids, places)])
    settle(w)


def test_l_shaped_parts_nested_by_hand_pass_and_a_pair_too_close_is_named_with_its_distance(page, front_server):
    # Three corners (an L of 60 mm with 10 mm arms), each one's outer corner in the last one's
    # hollow, 5.5 mm apart between what is printed, their convex outlines overlapping.
    w = open_layout(page, front_server, [corner()], quantities={0: 3})
    lies = w.run("return wizard.layout.model().instances.map((i) => [i.lay, i.angle]);")
    assert all(lay == [1, 0, 0, 0] and angle == 0 for lay, angle in lies), lies   # the L lies as modelled, its hollow towards +x +y
    nest(w, [(100 + 15.5 * k, 100 + 15.5 * k) for k in range(3)])
    assert w.page.locator("#layout-alert").inner_text() == "✓ All 3 instances fit the plate."
    assert not w.page.locator("#btn-next").is_disabled()
    # the third 1.5 mm nearer the second: 4 mm between them, and it alone is named
    nest(w, [(100, 100), (115.5, 115.5), (129.5, 129.5)])
    errors = w.page.locator("#layout-errors .msg.error .what")
    assert errors.count() == 1
    assert errors.inner_text() == "Corner #2 and Corner #3 are 4 mm apart; instances need 5 mm between them with supports off."
    assert w.run("return [...wizard.layout.model().marked].length;") == 2
    assert w.page.locator("#btn-next").is_disabled()
    assert w.problems == []


def test_a_part_standing_in_the_hole_of_a_ring_passes_when_it_clears_the_hole_by_the_spacing(page, front_server):
    # the ring: a frame 80 by 70 mm round a hole 60 by 50; the spacer 40 by 30, in its middle,
    # 10 mm clear all round
    w = open_layout(page, front_server, [ring(), spacer()])
    lies = w.run("return wizard.layout.model().instances.map((i) => [i.lay, i.angle]);")
    assert all(lay == [1, 0, 0, 0] and angle == 0 for lay, angle in lies), lies
    nest(w, [(170, 160), (170, 160)])
    assert w.page.locator("#layout-alert").inner_text() == "✓ All 2 instances fit the plate."
    # moved 6 mm towards the hole's side: 4 mm from it
    nest(w, [(170, 160), (164, 160)])
    assert w.page.locator("#layout-errors .msg.error .what").inner_text() == (
        "Ring #1 and Spacer #1 are 4 mm apart; instances need 5 mm between them with supports off.")
    assert w.problems == []


def test_a_click_selects_an_instance_and_the_selection_line_names_it(page, front_server):
    w = open_layout(page, front_server, [spacer()])
    w.run("wizard.layoutStep.view().topView(); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));")
    (a,) = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y }));")
    at = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [a["x"], a["y"]])
    w.page.mouse.click(at["x"], at["y"])
    w.until("return wizard.layout.model().selected.length === 1;")
    assert w.page.locator("#layout-selection").inner_text() == "Spacer #1 40 × 30 mm, 10 mm tall"
    assert w.page.locator("#layout-orient").is_hidden()
    # a click on empty plate clears it
    empty = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [a["x"], a["y"] + 40])
    w.page.mouse.click(empty["x"], empty["y"])
    w.until("return wizard.layout.model().selected.length === 0;")


FRAMES = "await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));"


def turn_by_handle(w, degrees, steps=8, release=True):
    """Drags the rotation handle `degrees` round the pivot, the pointer on the handle's circle on
    the plate, seen from above; returns the handle on the plate at each step and at the release."""
    import math
    p = w.page
    h = w.run("return wizard.layoutStep.view().handleOnPlate();")
    assert h is not None
    px, py = h["pivot"]
    r = math.hypot(h["x"] - px, h["y"] - py)
    at = w.run("return wizard.layoutStep.view().handleAt();")
    p.mouse.move(at["x"], at["y"])
    p.mouse.down()
    # the angle round the pivot of the pointer as pressed, which the turn is counted from
    pressed = w.run("return wizard.layoutStep.view().pageToPlate(arg[0], arg[1]);", [at["x"], at["y"]])
    a0 = math.atan2(pressed[1] - py, pressed[0] - px)
    seen = []
    for k in range(1, steps + 1):
        ang = a0 + math.radians(degrees * k / steps)
        to = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [px + r * math.cos(ang), py + r * math.sin(ang)])
        p.mouse.move(to["x"], to["y"])
        w.run(FRAMES)
        seen.append(w.run("return wizard.layoutStep.view().handleOnPlate();"))
    # where the pointer is on the plate: the page's pixels round it a little
    q = w.run("return wizard.layoutStep.view().pageToPlate(arg[0], arg[1]);", [to["x"], to["y"]])
    pointer = math.atan2(q[1] - py, q[0] - px)
    swept = round(math.degrees(math.remainder(pointer - a0, 2 * math.pi)))
    if release:
        p.mouse.up()
        settle(w)
    return {"press": h, "steps": seen, "pointer": pointer, "swept": swept, "r": r}


def test_the_rotation_handle_turns_the_part_itself_about_its_own_steady_point(page, front_server):
    """The handle belongs to the part: the pivot is a point of the part that no turn moves, the
    handle keeps its distance and follows the pointer's angle, and after the release it is where
    the pointer left it, the outline the same as at the release."""
    import math
    w = open_layout(page, front_server, [real("elevator-block-carriage.stl")], width=680)
    w.run("wizard.layoutStep.view().topView(); " + FRAMES)
    (a,) = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y, angle: i.angle }));")
    w.run("wizard.layout.select(arg, 'only');", a["id"])
    settle(w)
    h = w.run("return wizard.layoutStep.view().handleAt();")
    w.page.mouse.move(h["x"], h["y"])
    assert w.run("return wizard.layoutStep.view().pointerLine();") == "Drag to turn · Shift: 45° steps"
    for degrees in [-40, 25, 30]:
        before = w.run("return wizard.layout.model().instances[0];")
        t = turn_by_handle(w, degrees, release=False)
        assert w.page.locator("#layout-view .turn-readout").inner_text()[:2] in ("↺ ", "↻ ")
        for s in t["steps"]:
            assert s["pivot"] == [a["x"], a["y"]], s
            assert abs(math.hypot(s["x"] - a["x"], s["y"] - a["y"]) - t["r"]) < 1e-6, (s, t["r"])
        # locked to the pointer: the handle on the pointer's line, to the nearest whole degree
        last = t["steps"][-1]
        handle_angle = math.atan2(last["y"] - a["y"], last["x"] - a["x"])
        assert abs(math.remainder(handle_angle - t["pointer"], 2 * math.pi)) < math.radians(0.51), (handle_angle, t["pointer"])
        outline = w.run("return wizard.layoutStep.view().selectionOutline();")
        w.page.mouse.up()
        settle(w)
        after = w.run("return wizard.layoutStep.view().handleOnPlate();")
        assert abs(after["x"] - last["x"]) < 1e-9 and abs(after["y"] - last["y"]) < 1e-9, (after, last)
        assert w.run("return wizard.layoutStep.view().selectionOutline();") == outline
        kept = w.run("return wizard.layout.model().instances[0];")
        assert (kept["x"], kept["y"]) == (a["x"], a["y"])
        assert t["swept"] == degrees
        assert kept["angle"] == (before["angle"] + degrees) % 360, (kept, before, t)
    assert w.problems == []


def test_several_instances_turn_about_their_groups_one_centre(page, front_server):
    w = open_layout(page, front_server, [bracket()], width=680, quantities={0: 3})
    w.run("wizard.layoutStep.view().topView(); " + FRAMES)
    w.run("wizard.layout.selectAll();")
    settle(w)
    start = w.run("return wizard.layout.model().instances.map((i) => [i.x, i.y]);")
    centre = [sum(p[0] for p in start) / 3, sum(p[1] for p in start) / 3]
    total = 0
    for _ in range(3):
        t = turn_by_handle(w, 30)
        total += t["swept"]
        for s in t["steps"]:
            assert abs(s["pivot"][0] - centre[0]) < 1e-9 and abs(s["pivot"][1] - centre[1]) < 1e-9, (s, centre)
    import math
    now = w.run("return wizard.layout.model().instances.map((i) => [i.x, i.y, i.angle]);")
    c, s = math.cos(math.radians(total)), math.sin(math.radians(total))
    for (x0, y0), (x, y, _) in zip(start, now):
        vx, vy = x0 - centre[0], y0 - centre[1]
        assert abs(x - (centre[0] + vx * c - vy * s)) < 1e-6 and abs(y - (centre[1] + vx * s + vy * c)) < 1e-6
    assert w.problems == []


def test_a_turn_begun_before_the_patches_arrive_fixes_the_handle_where_it_is(page, front_server):
    """The handle's one move away from the patches happens only before the user first takes it:
    patches that arrive while it is held never move it later, after the release."""
    w = open_layout(page, front_server, [bracket()], width=680)
    w.run("wizard.layoutStep.view().topView(); " + FRAMES)
    # the patches held back until the test lets them through
    w.run("const own = wizard.layout.patches; const gate = new Promise((r) => { window.__open = r; }); "
          "wizard.layout.patches = async (id) => { await gate; return own(id); };")
    w.run("wizard.layout.select(wizard.layout.model().instances[0].id, 'only');")
    settle(w)
    assert not w.run("return wizard.layoutStep.view().handleSettled();")
    at = w.run("return wizard.layoutStep.view().handleAt();")
    w.page.mouse.move(at["x"], at["y"])
    w.page.mouse.down()
    w.run(FRAMES)
    assert w.run("return wizard.layoutStep.view().handleSettled();")
    w.page.mouse.up()
    settle(w)
    released = w.run("return wizard.layoutStep.view().handleOnPlate();")
    w.run("window.__open();")
    w.until("return wizard.layoutStep.view().patchesInSight().length > 0;")
    # the pointer leaves the handle: the handle stays where the user left it
    w.page.mouse.move(5, 5)
    settle(w)
    assert w.run("return wizard.layoutStep.view().handleOnPlate();") == released
    assert w.problems == []


def test_shift_snaps_the_turn_to_45_degrees_mid_drag(page, front_server):
    w = open_layout(page, front_server, [bracket()])
    w.run("wizard.layoutStep.view().topView(); " + FRAMES)
    w.run("wizard.layout.select(wizard.layout.model().instances[0].id, 'only');")
    settle(w)
    import math
    first0 = w.run("return wizard.layout.plateAngle(wizard.layout.model().instances[0].id);")
    t = turn_by_handle(w, -40, release=False)
    # Shift, pressed mid-drag, snaps at once: to the multiple of 45 nearest the orientation the
    # pointer swept to, within the half degree the turn's whole degrees allow (decision 3)
    w.page.keyboard.down("Shift")
    w.run(FRAMES)
    snapped = w.run("return wizard.layout.plateAngle(wizard.layout.model().instances[0].id);")
    expected = round((first0 + t["swept"]) / 45) * 45
    assert abs(math.remainder(snapped - expected, 360)) <= 0.5, (snapped, expected, first0, t["swept"])
    w.page.mouse.up()
    w.page.keyboard.up("Shift")
    settle(w)
    kept = w.run("return wizard.layout.model().instances[0];")
    assert isinstance(kept["angle"], int)
    assert w.problems == []


def test_instances_turn_red_during_a_drag_with_the_message_at_the_top_and_back_at_once(page, front_server):
    """At every telling of the layout during a drag, the dragged instance is red exactly when the
    status line at the top is red and names it (feedback item 13). The status line keeps its
    place and its height, so the view does not move under the pointer (feedback item 2)."""
    w = open_layout(page, front_server, [spacer()], quantities={0: 2})
    w.run("wizard.layoutStep.view().topView(); " + FRAMES)
    a, b = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y }));")
    w.run("""
        window.__agree = [];
        wizard.layout.subscribe(() => {
            const m = wizard.layout.model(), v = wizard.layoutStep.view();
            window.__agree.push({ alert: !m.status.ok, red: v.red(arg[1]), other: v.red(arg[0]) });
        });""", [a["id"], b["id"]])
    there = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [b["x"], b["y"]])
    onto = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [a["x"] + 10, a["y"]])
    p = w.page
    view_top = "return document.querySelector('#layout-view').getBoundingClientRect().top;"
    top = w.run(view_top)
    p.mouse.move(there["x"], there["y"])
    p.mouse.down()
    for k in range(1, 9):
        p.mouse.move(there["x"] + (onto["x"] - there["x"]) * k / 8, there["y"] + (onto["y"] - there["y"]) * k / 8)
    # still held: the message at the top, in red, and the red instances together, and the view
    # where it was under the pointer
    w.until("return !wizard.layout.model().status.ok;")
    w.run(FRAMES)
    assert w.run("return wizard.layoutStep.view().red(arg[0]) && wizard.layoutStep.view().red(arg[1]);", [a["id"], b["id"]])
    assert w.page.locator("#layout-alert").is_visible()
    assert "ok" not in w.page.locator("#layout-alert").get_attribute("class").split()
    assert w.page.locator("#layout-alert .first").inner_text().startswith("Spacer #1 and Spacer #2 are ")
    assert w.run(view_top) == top
    # back where it was, still held: green and its own colour at once
    for k in range(7, -1, -1):
        p.mouse.move(there["x"] + (onto["x"] - there["x"]) * k / 8, there["y"] + (onto["y"] - there["y"]) * k / 8)
    w.until("return wizard.layout.model().status.ok;")
    assert not w.run("return wizard.layoutStep.view().red(arg[0]) || wizard.layoutStep.view().red(arg[1]);", [a["id"], b["id"]])
    p.mouse.up()
    settle(w)
    told = w.run("return window.__agree;")
    assert any(t["alert"] for t in told) and any(not t["alert"] for t in told), told
    assert all(t["alert"] == t["red"] == t["other"] for t in told), told
    assert w.problems == []


def test_instances_turn_red_during_a_turn_by_the_handle_with_the_message_and_back_at_once(page, front_server):
    """A 40 by 30 mm spacer 7 mm from another, turned a quarter turn by the handle, comes within
    2 mm of it: both red with the message while the handle is still held, and back as it is
    turned back, still held."""
    w = open_layout(page, front_server, [spacer()], quantities={0: 2})
    w.run("wizard.layoutStep.view().topView(); " + FRAMES)
    a, b = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y, angle: i.angle }));")
    w.run("wizard.layout.place([{ id: arg[0], x: arg[1], y: arg[2], angle: arg[3] }]); await wizard.layout.endDrag();",
          [b["id"], a["x"], a["y"] + 37, a["angle"]])
    settle(w)
    assert w.run("return wizard.layout.model().status.ok;")
    w.run("wizard.layout.select(arg, 'only');", b["id"])
    settle(w)
    w.run("""
        window.__agree = [];
        wizard.layout.subscribe(() => {
            const m = wizard.layout.model(), v = wizard.layoutStep.view();
            window.__agree.push({ alert: !m.status.ok, red: v.red(arg[1]), other: v.red(arg[0]) });
        });""", [a["id"], b["id"]])
    t = turn_by_handle(w, 90, release=False)
    w.until("return !wizard.layout.model().status.ok;")
    w.run(FRAMES)
    assert w.run("return wizard.layoutStep.view().red(arg[0]) && wizard.layoutStep.view().red(arg[1]);", [a["id"], b["id"]])
    assert w.page.locator("#layout-alert").is_visible()
    assert w.page.locator("#layout-alert .first").inner_text().startswith("Spacer #1 and Spacer #2 are ")
    # turned back to where it was, still held: green and its own colour at once
    import math
    px, py = t["press"]["pivot"]
    a0 = math.atan2(t["press"]["y"] - py, t["press"]["x"] - px)
    for k in range(7, -1, -1):
        ang = a0 + math.radians(90 * k / 8)
        to = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [px + t["r"] * math.cos(ang), py + t["r"] * math.sin(ang)])
        w.page.mouse.move(to["x"], to["y"])
    w.until("return wizard.layout.model().status.ok;")
    w.run(FRAMES)
    assert not w.run("return wizard.layoutStep.view().red(arg[0]) || wizard.layoutStep.view().red(arg[1]);", [a["id"], b["id"]])
    w.page.mouse.up()
    settle(w)
    told = w.run("return window.__agree;")
    assert any(t["alert"] for t in told) and any(not t["alert"] for t in told), told
    assert all(t["alert"] == t["red"] == t["other"] for t in told), told
    assert w.problems == []


def test_a_click_on_a_patch_lays_the_instance_down_and_the_pointer_line_says_what_it_gives(page, front_server):
    w = open_layout(page, front_server, [spacer()])
    (a,) = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, lay: i.lay }));")
    w.run("wizard.layout.select(arg, 'only');", a["id"])
    w.until("return wizard.layoutStep.view().patchesInSight().some((p) => p.pickable);")
    patch = w.run("return wizard.layoutStep.view().patchesInSight().find((p) => p.pickable);")
    w.page.mouse.move(patch["x"], patch["y"])
    line = w.run("return wizard.layoutStep.view().pointerLine();")
    assert line.startswith("Lay it on this ") and line.endswith(" tall"), line
    w.page.mouse.click(patch["x"], patch["y"])
    w.until("return wizard.layout.model().instances[0].lay.join() !== arg.join();", a["lay"])
    settle(w)
    assert w.page.locator("#layout-orient .linkish").inner_text() == "Put back as modelled"
    assert w.problems == []


def test_the_four_keys_and_the_keys_that_do_nothing(page, front_server):
    w = open_layout(page, front_server, [spacer()], quantities={0: 3})
    before = w.run("return wizard.layout.model().instances.map(({ id, x, y, angle }) => ({ id, x, y, angle }));")
    w.page.focus("#layout-view canvas")
    w.page.keyboard.press("Control+a")
    w.until("return wizard.layout.model().selected.length === 3;")
    assert w.page.locator("#layout-selection").inner_text() == "3 instances move and turn together"
    for key in ["Delete", "Control+d", "Control+z", "Control+y", "Backspace"]:
        w.page.keyboard.press(key)
    settle(w)
    assert w.run("return wizard.layout.model().instances.map(({ id, x, y, angle }) => ({ id, x, y, angle }));") == before
    assert w.run("return wizard.parts.rows()[0].quantity;") == 3
    w.page.keyboard.press("Escape")
    w.until("return wizard.layout.model().selected.length === 0;")
    w.page.keyboard.press("Control+1")
    w.page.keyboard.press("f")
    settle(w)
    assert w.problems == []


def test_the_step_has_no_sideways_scroll_and_its_view_is_square_then_4_by_3(page, front_server):
    w = open_layout(page, front_server, [spacer(), bracket()], width=320)
    w.run("wizard.layout.select(wizard.layout.model().instances[0].id, 'only');")
    for width in (320, 479, 480, 519, 520, 679, 680):
        w.width(width)
        settle(w)
        assert no_sideways_scroll(w.page) == [], width
        box = w.page.locator("#layout-view").bounding_box()
        ratio = box["width"] / box["height"]
        panel = w.run("return document.getElementById('wizard').getBoundingClientRect().width;")
        assert panel == width
        assert abs(ratio - (4 / 3 if panel >= 520 else 1)) < 0.02, (panel, ratio)
    assert w.problems == []


def test_the_views_drawing_buffer_follows_the_browsers_zoom(page, front_server):
    # Only a browser shows it: the drawing buffer against the screen's pixel ratio after a zoom.
    w = open_layout(page, front_server, [spacer()], width=680)
    canvas = "#layout-view canvas.gl-canvas"
    assert w.run(DRAWING_BUFFER, [canvas, 1])
    for factor in (2, 1):
        zoom(page, factor, 680, 720)
        w.until(DRAWING_BUFFER, [canvas, factor])
    assert w.problems == []


def test_the_help_opens_with_the_list_of_gestures_and_closes_on_escape(page, front_server):
    w = open_layout(page, front_server, [spacer()])
    w.page.click("#btn-layout-help")
    assert w.page.locator("#layout-help").is_visible()
    assert w.page.locator("#layout-gestures").inner_text().startswith("Drag an instance to move it")
    assert w.page.locator("#layout-more li").count() == 6
    # a lay changes every instance of the part, Alt only the selected (item 30)
    assert w.page.locator("#layout-more li", has_text="Hold Alt").count() == 1
    w.page.keyboard.press("Escape")
    assert w.page.locator("#layout-help").is_hidden()


def test_a_malformed_stl_of_the_largest_size_ends_in_a_notification_without_holding_the_page(page, front_server, over_target):
    """What the second trial left to the page: a malformed file chosen on the Parts step ends in the
    notification of a part the page cannot draw, from the main thread, whose longest hold is
    reported against its target of 250 ms (a finding when over it, never a failure)."""
    bad = bytearray(7_500_084)
    bad[80:84] = (150_001).to_bytes(4, "little")
    front_server.files["/test-files/bad.stl"] = bytes(bad)
    w = Wizard(page, front_server, fake_clock=False)
    # The file as a drop hands it to the page (the test's own fetch stands in for the user's
    # disk, so that putting 7.5 MB into the page is not counted as the page's own hold).
    w.run("const bytes = await (await fetch('/test-files/bad.stl')).arrayBuffer(); "
          "window.__bad = new File([bytes], 'bad.stl', { type: 'application/octet-stream' });")
    w.run("wizard.holdMeter.start(); wizard.parts.addFiles([window.__bad]);")
    w.page.wait_for_selector("#notices .notice.error")
    held = w.run("return wizard.holdMeter.stop();")
    assert w.page.locator("#notices .n-what").inner_text() == "bad: PenguinSlicer could not read this part's shape and did not add it."
    over_target("the main thread's longest hold", held, MAIN_THREAD_HOLD_MS)
