"""The Layout step's selection colour and the same face down for every instance of a part, in
Chromium (the owner's review, items 29 and 30; wizard/README-details.md, "The selection's colour"
and "Laying an instance on a face"). The view is read through its test hooks (each instance's body
colour as drawn) and through its pixels, at 320 and 680 px, drawn in software as on a machine
without a graphics card: a selected instance is the one blue among unselected ones of every part
colour, alone and many at once; one that breaks a rule is a darker red; the coarse copies of a
heavy plate keep the colours, at rest and while moving; a click on a patch lays every instance of
the part on that face and an Alt-click only the one clicked; Auto-orient changes every instance
of the selected parts and with Alt, by the pointer or the keyboard, only the selected ones.

On the real clock, as the other Layout tests: every wait is for an event, never a duration."""
from pathlib import Path

import pytest

from tests_browser.conftest import DRAWING_BUFFER
from tests_browser.test_layout_step import FRAMES, open_layout, settle, spacer, bracket
from tests_browser.test_parts_step import box_stl

MADE = Path(__file__).resolve().parent.parent / "trials" / "parts"
SELECTED, BAD, SELECTED_BAD = 0x2F81F7, 0xD1242F, 0x7A0F1A
PART_COLOURS = [0xB4BF96, 0xD6A6C8, 0x9CC9B0, 0xD6C08F, 0xC9A0A0, 0xE0B090, 0xB0B0B0]

# Three solid boxes, three parts: their colours are the first three of the palette.
BOXES = [("A.stl", box_stl(b"a", (30.0, 20.0, 10.0))), ("B.stl", box_stl(b"b", (25.0, 25.0, 8.0))),
         ("C.stl", box_stl(b"c", (20.0, 30.0, 12.0)))]

# The picture read back. For each named instance, the pixels seen from above within the middle of
# its footprint's box (shrunk by a fifth on each side, so that no neighbour is counted), sorted by
# what a person would call their colour: the selection's blue, a red, a part's pale colour, or the
# grey of the plate seen through a hole; the instance's kind is the most common of the first three,
# with the mean colour of those pixels. And how many pixels of the whole view are of the blue.
PIXELS = """
    const v = wizard.layoutStep.view();
    const { width: w, height: h, pixels: px } = v.snapshot();
    const r = v.canvas.getBoundingClientRect();
    const sx = w / r.width, sy = h / r.height;
    const kindOf = (R, G, B) => (B - R >= 60 && B - G >= 20 ? 'blue' : R - B >= 60 && R - G >= 60 ? 'red'
        : Math.max(R, G, B) - Math.min(R, G, B) < 18 ? 'grey' : 'part');
    const at = (id) => {
        const i = wizard.layout.model().instances.find((n) => n.id === id);
        const [x0, y0, x1, y1] = i.bounds;
        const dx = (x1 - x0) / 5, dy = (y1 - y0) / 5;
        const corners = [[x0 + dx, y0 + dy], [x1 - dx, y1 - dy]].map(([x, y]) => v.plateAt(x, y));
        const cx = corners.map((c) => (c.x - r.left) * sx), cy = corners.map((c) => h - 1 - (c.y - r.top) * sy);
        const count = { blue: 0, red: 0, part: 0, grey: 0 };
        const sum = { blue: [0, 0, 0], red: [0, 0, 0], part: [0, 0, 0], grey: [0, 0, 0] };
        for (let y = Math.round(Math.min(...cy)); y <= Math.round(Math.max(...cy)); y++) {
            for (let x = Math.round(Math.min(...cx)); x <= Math.round(Math.max(...cx)); x++) {
                const k = (y * w + x) * 4;
                const c = kindOf(px[k], px[k + 1], px[k + 2]);
                count[c] += 1;
                for (let n = 0; n < 3; n++) sum[c][n] += px[k + n];
            }
        }
        const top = ['blue', 'red', 'part'].reduce((a, b) => (count[b] > count[a] ? b : a));
        return { kind: top, count, mean: sum[top].map((s) => Math.round(s / Math.max(1, count[top]))) };
    };
    let blue = 0;
    for (let i = 0; i < px.length; i += 4) if (kindOf(px[i], px[i + 1], px[i + 2]) === 'blue') blue++;
    return { blue, at: Object.fromEntries(arg.map((id) => [id, at(id)])) };
"""


def kind(seen):
    """The colour a person would call the instance: the selection's blue, a red, or a part's own."""
    return seen["kind"]


def read(w, ids):
    w.run(f"wizard.layoutStep.view().invalidate(); {FRAMES}")
    return w.run(PIXELS, ids)


def instances(w):
    return w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, part: i.part, x: i.x, y: i.y, lay: i.lay }));")


def own_colours(w):
    """Each instance's id and its part's colour, by the part's place on the Parts step."""
    rows = w.run("return wizard.parts.rows().map((r) => r.key);")
    return {i["id"]: PART_COLOURS[rows.index(i["part"]) % len(PART_COLOURS)] for i in instances(w)}


def drawn(w):
    return {i: w.run("return wizard.layoutStep.view().colour(arg);", i) for i in own_colours(w)}


def from_above(w):
    w.run(f"wizard.layoutStep.view().topView(); {FRAMES}")


def at_each_width(w):
    """The view seen from above with the panel at 320 px, then at 680: what a test looks at in one
    state of the layout, it looks at in both. The pointer is taken off the view first: resting where
    a drag ended, it is over a face patch at the next width, which whitens under it."""
    for width in (320, 680):
        w.page.mouse.move(1, 1)
        w.width(width)
        w.until(DRAWING_BUFFER, ["#layout-view canvas.gl-canvas", 1])   # the view has followed the width
        from_above(w)
        yield width


@pytest.mark.draws
def test_a_selected_instance_is_the_one_blue_among_instances_of_every_part_colour(page, front_server):
    w = open_layout(page, front_server, BOXES, quantities={0: 2, 1: 2, 2: 2})
    from_above(w)
    own = own_colours(w)
    ids = list(own)
    assert len(ids) == 6 and len(set(own.values())) == 3
    assert drawn(w) == own
    for width in at_each_width(w):
        nothing = read(w, ids)
        assert all(kind(c) == "part" for c in nothing["at"].values()), (width, nothing)
        assert nothing["blue"] < 30, (width, nothing["blue"])
    # one selected
    w.run("wizard.layout.select(arg, 'only');", ids[0])
    settle(w)
    assert drawn(w) == {**own, ids[0]: SELECTED}
    for width in at_each_width(w):
        one = read(w, ids)
        assert kind(one["at"][str(ids[0])]) == "blue", (width, one)
        assert all(kind(c) == "part" for i, c in one["at"].items() if i != str(ids[0])), (width, one)
        assert one["blue"] > 300, (width, one["blue"])
    # several, one of each part
    several = [ids[1], ids[2], ids[5]]
    w.run("wizard.layout.select(arg, 'set');", several)
    settle(w)
    assert drawn(w) == {**own, **{i: SELECTED for i in several}}
    for width in at_each_width(w):
        many = read(w, ids)
        assert [kind(many["at"][str(i)]) for i in ids] == ["blue" if i in several else "part" for i in ids], (width, many)
    # the selection cleared: each instance its part's own colour again
    w.run("wizard.layout.clearSelection();")
    settle(w)
    assert drawn(w) == own
    for width in at_each_width(w):
        assert all(kind(c) == "part" for c in read(w, ids)["at"].values()), width
    assert w.problems == []


@pytest.mark.draws
def test_a_selected_instance_that_breaks_a_rule_is_a_darker_red_with_its_outline_and_handle(page, front_server):
    w = open_layout(page, front_server, [BOXES[0]], quantities={0: 2})
    a, b = instances(w)
    # 3 mm apart: too close with supports off
    w.run("wizard.layout.place([{ id: arg[0], x: arg[1], y: arg[2] }]); await wizard.layout.endDrag();", [b["id"], a["x"], a["y"] + 23])
    settle(w)
    from_above(w)
    w.run("wizard.layout.select(arg, 'only');", b["id"])
    settle(w)
    assert w.run("return wizard.layout.model().problems.length;") == 1
    assert drawn(w) == {a["id"]: BAD, b["id"]: SELECTED_BAD}
    assert w.run("return [arg.map((id) => wizard.layoutStep.view().red(id))];", [a["id"], b["id"]]) == [[True, True]]
    for width in at_each_width(w):
        seen = read(w, [a["id"], b["id"]])
        sel, other = seen["at"][str(b["id"])], seen["at"][str(a["id"])]
        assert kind(sel) == "red" and kind(other) == "red", (width, seen)
        # the selected one a darker red, under the white of its face patches: told apart from the other
        assert sel["mean"][0] < other["mean"][0] - 30, f"the selected red is the darker at {width} px: {sel} against {other}"
    # selection is not told by colour alone: the dashed outline and the handle stay
    assert len(w.run("return wizard.layoutStep.view().selectionOutline();")) > 0
    assert w.run("return wizard.layoutStep.view().handleAt();") is not None
    assert w.problems == []


@pytest.mark.draws
def test_the_coarse_copies_of_a_heavy_plate_keep_the_colours_at_rest_and_while_moving(page, front_server):
    # two hubs of 150,000 triangles: past the figure at rest, so each unselected one is its coarse copy
    hub = ("Hub.stl", (MADE / "hub-150k.stl").read_bytes())
    w = open_layout(page, front_server, [hub], quantities={0: 2})
    from_above(w)
    a, b = instances(w)
    w.run("wizard.layout.select(arg, 'only');", a["id"])
    settle(w)
    w.until("return wizard.layoutStep.view().coarse(arg[1]) && !wizard.layoutStep.view().coarse(arg[0]);", [a["id"], b["id"]])
    assert drawn(w) == {a["id"]: SELECTED, b["id"]: PART_COLOURS[0]}
    for _width in at_each_width(w):
        rest = read(w, [a["id"], b["id"]])
        assert [kind(rest["at"][str(a["id"])]), kind(rest["at"][str(b["id"])])] == ["blue", "part"], rest
        # held mid-drag: every instance its coarse copy, the colours the same
        start = w.run("return wizard.layoutStep.view().screenOf(arg);", a["id"])
        other = w.run("return wizard.layoutStep.view().screenOf(arg);", b["id"])
        away = -1 if other["x"] > start["x"] else 1                # away from the other hub, breaking no rule
        p = w.page
        p.mouse.move(start["x"], start["y"])
        p.mouse.down()
        for k in range(1, 5):
            p.mouse.move(start["x"] + away * 3 * k, start["y"])
        w.until("return wizard.layoutStep.view().coarse(arg);", a["id"])
        assert drawn(w) == {a["id"]: SELECTED, b["id"]: PART_COLOURS[0]}
        moving = w.run(PIXELS, [a["id"], b["id"]])
        assert [kind(moving["at"][str(a["id"])]), kind(moving["at"][str(b["id"])])] == ["blue", "part"], moving
        p.mouse.up()
        settle(w)
    assert w.problems == []


def pickable_patch(w, id_):
    w.run("wizard.layout.select(arg, 'only');", id_)
    # the patches of this instance, not those of the last one selected, still shown until they come
    w.until("return wizard.layoutStep.view().patchesInSight().some((p) => p.pickable && p.id === arg);", id_)
    return w.run("return wizard.layoutStep.view().patchesInSight().find((p) => p.pickable && p.id === arg);", id_)


def lays(w):
    return {i["id"]: i["lay"] for i in instances(w)}


def test_a_click_on_a_patch_lays_every_instance_of_the_part_and_an_alt_click_only_the_one(page, front_server):
    w = open_layout(page, front_server, [spacer(), bracket()], quantities={0: 3})
    spacers = [i["id"] for i in instances(w) if i["part"] == w.run("return wizard.parts.rows()[0].key;")]
    assert len(spacers) == 3
    before = lays(w)
    patch = pickable_patch(w, spacers[0])
    w.page.mouse.move(patch["x"], patch["y"])
    line = w.run("return wizard.layoutStep.view().pointerLine();")
    assert line.startswith("Lay all 3 on this ") and line.endswith(" tall · Alt-click: only this one"), line
    w.page.mouse.click(patch["x"], patch["y"])
    w.until("return arg.every(([id, lay]) => wizard.layout.model().instances.find((i) => i.id === id).lay.join() !== lay.join());",
            [[i, before[i]] for i in spacers])
    settle(w)
    after = lays(w)
    assert [after[i] for i in after if i not in spacers] == [before[i] for i in before if i not in spacers], "the bracket is untouched"
    # Alt held: only the instance clicked
    patch = pickable_patch(w, spacers[1])
    w.page.mouse.move(patch["x"], patch["y"])
    w.page.keyboard.down("Alt")
    w.page.mouse.click(patch["x"], patch["y"])
    w.page.keyboard.up("Alt")
    w.until("return wizard.layout.model().instances.find((i) => i.id === arg[0]).lay.join() !== arg[1].join();", [spacers[1], after[spacers[1]]])
    settle(w)
    now = lays(w)
    assert now[spacers[0]] == after[spacers[0]] and now[spacers[2]] == after[spacers[2]], "the others stay as they were"
    assert w.problems == []


def test_the_auto_orient_button_of_a_message_with_alt_from_the_keyboard_lays_only_the_instance_it_names(page, front_server):
    rib = ("Rib.stl", box_stl(b"rib", (10.0, 10.0, 353.0)))        # modelled standing, 353 mm tall
    w = open_layout(page, front_server, [rib], quantities={0: 2})
    a, b = [i["id"] for i in instances(w)]
    w.run("await wizard.layout.layOnNormal(arg, [0, 0, -1]);", a)     # both stood up: too tall
    settle(w)
    buttons = w.page.locator("#layout-errors .msg.error .acts .btn", has_text="Auto-orient")
    assert buttons.count() == 2
    names = w.run("return wizard.layout.model().problems.map((p) => p.instances[0]);")
    buttons.first.focus()
    w.page.keyboard.press("Alt+Enter")
    w.until("return wizard.layout.model().problems.length === 1;")
    settle(w)
    assert w.run("return wizard.layout.model().problems.map((p) => p.instances[0]);") == [names[1]], "only the one it names"
    buttons = w.page.locator("#layout-errors .msg.error .acts .btn", has_text="Auto-orient")
    buttons.first.focus()
    w.page.keyboard.press("Enter")
    w.until("return wizard.layout.model().problems.length === 0;")
    assert w.problems == []


def test_auto_orient_lays_every_instance_of_the_selected_part_and_with_alt_only_the_selected_by_pointer_and_keyboard(page, front_server):
    tile = ("Tile.stl", box_stl(b"tile", (60.0, 60.0, 4.0)))
    w = open_layout(page, front_server, [tile], quantities={0: 3})
    ids = [i["id"] for i in instances(w)]
    title = w.page.locator("#btn-orient").get_attribute("data-tip")      # the panel's tooltip
    assert title.endswith("Alt-click: only the selected ones."), title

    def stand_all():
        w.run("await wizard.layout.layOnNormal(arg[0], [1, 0, 0]); "
              "wizard.layout.place(arg.map((id, n) => ({ id, x: 60 + 110 * n, y: 60 + 100 * n }))); await wizard.layout.endDrag();", ids)
        settle(w)
        assert flat() == [False, False, False]

    # flat: the part's own -z down, whatever its turn about the vertical (no x or y in the lay)
    FLAT = "(i) => Math.hypot(i.lay[1], i.lay[2]) < 1e-6"

    def flat():
        return w.run(f"return wizard.layout.model().instances.map({FLAT});")

    stand_all()
    # Alt+click with the pointer: only the selected one
    w.run("wizard.layout.select(arg, 'only');", ids[0])
    w.page.click("#btn-orient", modifiers=["Alt"])
    w.until(f"return ({FLAT})(wizard.layout.model().instances[0]);")
    settle(w)
    assert flat() == [True, False, False]
    # Alt+Enter from the keyboard on the button: only the selected one
    w.run("wizard.layout.select(arg, 'only');", ids[1])
    w.page.focus("#btn-orient")
    w.page.keyboard.press("Alt+Enter")
    w.until(f"return ({FLAT})(wizard.layout.model().instances[1]);")
    settle(w)
    assert flat() == [True, True, False]
    # Enter alone, with the first selected: every instance of its part
    stand_all()
    w.run("wizard.layout.select(arg, 'only');", ids[0])
    w.page.focus("#btn-orient")
    w.page.keyboard.press("Enter")
    w.until(f"return wizard.layout.model().instances.every({FLAT});")
    settle(w)
    assert flat() == [True, True, True]
    assert w.problems == []


def test_alt_is_read_when_the_pointer_button_is_released(page, front_server):
    """Alt let go before the button: every instance of the part; Alt pressed only before the
    release: the one clicked."""
    w = open_layout(page, front_server, [spacer()], quantities={0: 3})
    ids = [i["id"] for i in instances(w)]
    before = lays(w)
    patch = pickable_patch(w, ids[0])
    p = w.page
    p.mouse.move(patch["x"], patch["y"])
    p.keyboard.down("Alt")
    p.mouse.down()
    p.keyboard.up("Alt")
    p.mouse.up()
    w.until("return arg.every(([id, lay]) => wizard.layout.model().instances.find((i) => i.id === id).lay.join() !== lay.join());",
            [[i, before[i]] for i in ids])
    settle(w)
    after = lays(w)
    patch = pickable_patch(w, ids[1])
    p.mouse.move(patch["x"], patch["y"])
    p.mouse.down()
    p.keyboard.down("Alt")
    p.mouse.up()
    p.keyboard.up("Alt")
    w.until("return wizard.layout.model().instances.find((i) => i.id === arg[0]).lay.join() !== arg[1].join();", [ids[1], after[ids[1]]])
    settle(w)
    now = lays(w)
    assert now[ids[0]] == after[ids[0]] and now[ids[2]] == after[ids[2]]
    assert w.problems == []


@pytest.mark.draws
def test_the_face_patches_are_white_over_the_selected_blue(page, front_server):
    w = open_layout(page, front_server, [BOXES[0]])
    (a,) = [i["id"] for i in instances(w)]
    pickable_patch(w, a)
    settle(w)
    look = w.run("return wizard.layoutStep.view().patchLook();")
    assert look and all(p["colour"] == 0xFFFFFF and abs(p["opacity"] - 0.3) < 1e-9 for p in look), look
    assert w.run("return wizard.layoutStep.view().colour(arg);", a) == SELECTED
    for _width in at_each_width(w):
        # in the picture, the middle of a patch is still blue, whitened by the patch
        patch = w.run("return wizard.layoutStep.view().patchesInSight().find((p) => p.pickable);")
        seen = w.run("""
            const v = wizard.layoutStep.view();
            const { width: w, height: h, pixels: px } = v.snapshot();
            const r = v.canvas.getBoundingClientRect();
            const x = Math.round((arg.x - r.left) * w / r.width), y = Math.round(h - 1 - (arg.y - r.top) * h / r.height);
            const k = (y * w + x) * 4;
            return [px[k], px[k + 1], px[k + 2]];
        """, patch)
        assert seen[2] - seen[0] >= 40, f"still blue under the patch: {seen}"
        assert seen[0] > 0x2F + 40, f"whitened by the patch: {seen}"
    assert w.problems == []


def test_the_view_draws_after_a_reload_that_follows_a_carried_lay(page, front_server):
    """After a reload on the Layout step that follows a carried lay, the stored lays are taken up,
    checked, and drawn by the view without being told (test_layout_reload.py tests the reload
    itself)."""
    w = open_layout(page, front_server, [spacer()], quantities={0: 3})
    ids = [i["id"] for i in instances(w)]
    w.run("await wizard.layout.layOnNormal(arg, [1, 0, 0]);", ids[0])
    settle(w)
    stored = w.run("return wizard.layout.model().instances.map((i) => i.lay);")
    w.run("await wizard.storage.written();")
    w.reload()
    w.until("const v = wizard.layoutStep.view(); const m = wizard.layout.model(); "
            "return wizard.store.get().step === 'layout' && v && m.instances.length === 3 && m.instances.every((i) => i.bounds && v.placed(i.id));")
    settle(w)
    assert w.run("return wizard.layout.model().instances.map((i) => i.lay);") == stored
    # every instance drawn, in its part's colour, lying as stored
    drawn_now = w.run("return wizard.layout.model().instances.map((i) => wizard.layoutStep.view().colour(i.id));")
    assert drawn_now == [PART_COLOURS[0]] * 3, drawn_now
    assert w.problems == []
