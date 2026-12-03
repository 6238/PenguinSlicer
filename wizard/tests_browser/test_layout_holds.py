"""What holds Next on the Layout step (feedback items 2 and 13; wizard/README-details.md, "What is
on the step"): the status line at the top of the step, above the view, is one line of fixed height,
red in the Parts step's red message style while anything holds Next and green when the plate fits;
the red messages with their buttons sit under the view. Both are drawn at every change, during a
drag or a turn as well, so the words always agree with the colour of the instances; nothing above
the view changes height, so the view never moves on the page when the messages appear, grow or go
(the final review, round 1)."""
import pytest

from tests_browser.test_layout_step import FRAMES, bracket, open_layout, settle, spacer
from tests_browser.test_parts_step import box_stl

# where the view is on the screen
VIEW_TOP = "return document.querySelector('#layout-view').getBoundingClientRect().top;"


def plate_at(w, x, y):
    return w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [x, y])


def press_and_move(w, start, end, steps=8):
    p = w.page
    p.mouse.move(start["x"], start["y"])
    p.mouse.down()
    for k in range(1, steps + 1):
        p.mouse.move(start["x"] + (end["x"] - start["x"]) * k / steps, start["y"] + (end["y"] - start["y"]) * k / steps)


@pytest.mark.parametrize("width", [320, 680])
def test_the_status_line_sits_above_the_view_in_the_red_message_style_and_the_messages_under_it(page, front_server, width):
    w = open_layout(page, front_server, [spacer()], width=width, quantities={0: 2})
    w.run("wizard.layoutStep.view().topView(); " + FRAMES)
    a, b = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y }));")
    w.run("wizard.layout.place([{ id: arg[0], x: arg[1], y: arg[2] }]); await wizard.layout.endDrag();", [b["id"], a["x"] + 20, a["y"] + 5])
    settle(w)
    alert = w.page.locator("#layout-alert")
    error = w.page.locator("#layout-errors .msg.error")
    assert error.count() == 1
    view = w.page.locator("#layout-view").bounding_box()
    toolbar = w.page.locator("#layout-toolbar").bounding_box()
    line = alert.bounding_box()
    # the status line under the toolbar and above the view, the messages under the view
    assert toolbar["y"] + toolbar["height"] <= line["y"]
    assert line["y"] + line["height"] <= view["y"]
    assert view["y"] + view["height"] <= error.bounding_box()["y"]
    # the status line is red, in the red message's style: its red edge at the left, its colours
    assert alert.is_visible()
    assert alert.locator(".first").inner_text() == error.locator(".what").inner_text()
    line_style = w.run("const s = getComputedStyle(document.querySelector('#layout-alert')); "
                       "return [s.borderLeftWidth, s.borderLeftColor, s.backgroundColor, getComputedStyle(document.querySelector('#layout-alert .first')).fontWeight];")
    message_style = w.run("const s = getComputedStyle(document.querySelector('#layout-errors .msg.error')); "
                          "return [s.borderLeftWidth, s.borderLeftColor];")
    assert line_style[:2] == message_style, (line_style, message_style)
    assert line_style[3] == "600"
    assert w.page.locator("#btn-next").is_disabled()
    # a click on the status line brings the messages into sight
    alert.click()
    w.run(FRAMES)
    body = w.run("const r = document.querySelector('#wiz-body').getBoundingClientRect(); return [r.top, r.bottom];")
    box = error.bounding_box()
    assert box["y"] >= body[0] - 1 and box["y"] < body[1], (box, body)
    # fixed by its button: the status line green, the same height, the view where it was
    top = w.run(VIEW_TOP)
    error.locator(".acts .btn").click()
    settle(w)
    assert alert.inner_text() == "✓ All 2 instances fit the plate."
    assert alert.bounding_box()["height"] == line["height"]
    assert w.run(VIEW_TOP) == top
    assert w.problems == []


@pytest.mark.parametrize("width", [320, 680])
def test_the_view_never_moves_on_the_page_as_a_drag_makes_and_ends_a_problem(page, front_server, width):
    """Several drags in a row: one that makes a problem, one that changes its words, one that ends
    it. The view's place on the screen is the same before the press, while held and after the
    release, every time, and the words agree with the red instances while held."""
    w = open_layout(page, front_server, [spacer()], width=width, quantities={0: 3})
    w.run("wizard.layoutStep.view().topView(); " + FRAMES)
    a, b, c = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y }));")
    top = w.run(VIEW_TOP)
    # onto a, held: the problem in words at the top and under the view at once
    press_and_move(w, plate_at(w, b["x"], b["y"]), plate_at(w, a["x"] + 20, a["y"] + 5))
    w.until("return wizard.layout.model().problems.length === 1;")
    w.run(FRAMES)
    assert w.run(VIEW_TOP) == top
    assert w.run("return wizard.layoutStep.view().red(arg);", b["id"])
    assert w.page.locator("#layout-alert .first").inner_text().startswith("Spacer #1 and Spacer #2 are ")
    assert w.page.locator("#layout-errors .msg.error").count() == 1
    w.page.mouse.up()
    settle(w)
    assert w.run(VIEW_TOP) == top
    # the third onto them too, held, with a problem already shown at the press: the words change at once
    press_and_move(w, plate_at(w, c["x"], c["y"]), plate_at(w, a["x"] - 20, a["y"] - 5))
    w.until("return wizard.layout.model().problems[0].instances.length === 3;")
    w.run(FRAMES)
    assert w.run(VIEW_TOP) == top
    assert w.run("return wizard.layoutStep.view().red(arg);", c["id"])
    assert w.page.locator("#layout-alert .first").inner_text() == w.run("return wizard.layout.model().status.first;")
    assert w.page.locator("#layout-errors .msg.error .what").inner_text() == w.run("return wizard.layout.model().problems[0].what;")
    w.page.mouse.up()
    settle(w)
    assert w.run(VIEW_TOP) == top
    # Arrange ends it: the messages go, the view stays
    w.page.click("#btn-arrange")
    settle(w)
    assert w.page.locator("#layout-errors .msg.error").count() == 0
    assert w.run(VIEW_TOP) == top
    assert w.problems == []


@pytest.mark.parametrize("width", [320, 680])
def test_the_view_does_not_move_when_the_messages_under_it_go_with_the_panel_scrolled_to_its_end(page, front_server, width):
    w = open_layout(page, front_server, [spacer()], width=width, quantities={0: 3})
    w.run("wizard.layoutStep.view().topView(); " + FRAMES)
    a, b, c = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y }));")
    w.run("wizard.layout.place([{ id: arg[0], x: arg[1], y: arg[2] }, { id: arg[3], x: arg[4], y: arg[5] }]); await wizard.layout.endDrag();",
          [b["id"], a["x"] + 20, a["y"] + 5, c["id"], a["x"] + 200, a["y"] + 400])
    settle(w)
    assert w.page.locator("#layout-errors .msg.error").count() == 2
    # a short panel, scrolled to its end, so that a shorter page would pull the view down
    w.width(width, 520)
    w.run("const body = document.querySelector('#wiz-body'); body.scrollTop = body.scrollHeight; " + FRAMES)
    assert w.run("return document.querySelector('#wiz-body').scrollTop;") > 0
    top = w.run(VIEW_TOP)
    # moved back where it was (the instance may be out of sight in the scrolled panel, so the
    # move is the view's own call): the problem and its message go, and the view stays
    w.run("wizard.layout.place([{ id: arg[0], x: arg[1], y: arg[2] }]);", [b["id"], b["x"], b["y"]])
    w.until("return wizard.layout.model().problems.length === 1;")
    w.run(FRAMES)
    assert w.page.locator("#layout-errors .msg.error").count() == 1
    assert w.run(VIEW_TOP) == top
    w.run("await wizard.layout.endDrag();")
    settle(w)
    assert w.run(VIEW_TOP) == top
    # Arrange, pressed where it is (a click by the test's mouse would first scroll it into sight)
    w.run("document.querySelector('#btn-arrange').click();")
    settle(w)
    assert w.page.locator("#layout-errors .msg.error").count() == 0
    assert w.run(VIEW_TOP) == top
    assert w.problems == []


@pytest.mark.parametrize("width", [320, 680])
def test_the_view_does_not_move_under_a_held_drag_when_a_message_goes_in_a_tall_panel_scrolled_to_its_end(page, front_server, width):
    """The final review, round 2: in a tall panel whose step fills its own kept height, the last
    line's bottom margin counts in the panel's height only while the step's content fills it; the
    kept height holds that margin too, so the panel's height and the view stay put under the pointer
    as a message goes and at the release."""
    w = open_layout(page, front_server, [spacer()], width=width, quantities={0: 4})
    w.width(width, 900)
    w.run("wizard.layoutStep.view().topView(); " + FRAMES)
    a, b, c, d = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y }));")
    # two problems: one too close, one across the plate's left edge
    w.run("wizard.layout.place([{ id: arg[0], x: arg[1], y: arg[2] }, { id: arg[3], x: arg[4], y: arg[5] }]); await wizard.layout.endDrag();",
          [b["id"], a["x"] + 20, a["y"] + 5, d["id"], -5, d["y"]])
    settle(w)
    assert w.page.locator("#layout-errors .msg.error").count() == 2
    # the step at its tallest holds its last line's bottom margin within its own height, so the
    # kept height counts it and nothing of the step reaches past it
    inside, margin = w.run("const s = document.querySelector(arg); const last = s.lastElementChild; "
                           "return [s.getBoundingClientRect().bottom - last.getBoundingClientRect().bottom, parseFloat(getComputedStyle(last).marginBottom)];",
                           "section.step[data-step=layout]")
    assert margin > 0 and inside >= margin, (inside, margin)
    w.run("const body = document.querySelector('#wiz-body'); body.scrollTop = body.scrollHeight; " + FRAMES)
    assert w.run("return document.querySelector('#wiz-body').scrollTop;") > 0
    top = w.run(VIEW_TOP)
    height = w.run("return document.querySelector('#wiz-body').scrollHeight;")
    # the one across the edge moved back, held: its message goes
    w.run("wizard.layout.place([{ id: arg[0], x: arg[1], y: arg[2] }]);", [d["id"], d["x"], d["y"]])
    w.until("return wizard.layout.model().problems.length === 1;")
    w.run(FRAMES)
    assert w.page.locator("#layout-errors .msg.error").count() == 1
    assert w.run("return document.querySelector('#wiz-body').scrollHeight;") == height
    assert w.run(VIEW_TOP) == top
    w.run("await wizard.layout.endDrag();")
    settle(w)
    assert w.run(VIEW_TOP) == top
    w.run("document.querySelector('#btn-arrange').click();")
    settle(w)
    assert w.page.locator("#layout-errors .msg.error").count() == 0
    assert w.run(VIEW_TOP) == top
    assert w.problems == []


HEADER_HEIGHT = "return document.querySelector('#wiz-header').getBoundingClientRect().height;"


@pytest.mark.parametrize("width", [320, 680])
def test_the_panel_line_coming_and_going_never_moves_the_view_and_the_handle_turns_at_the_next_press(page, front_server, width):
    """The final review, round 3: the panel line is drawn over the top of the body, so the header
    keeps its height when the line comes and when it goes, for a reason of several lines; a press on
    the rotation handle just after a tab was held takes the handle and turns the part."""
    from tests_browser.test_layout_step import turn_by_handle
    w = open_layout(page, front_server, [spacer()], width=width, quantities={0: 3})
    w.run("wizard.layoutStep.view().topView(); " + FRAMES)
    a, b, c = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y, angle: i.angle }));")
    w.run("wizard.layout.place([{ id: arg[0], x: arg[1], y: arg[2] }]); await wizard.layout.endDrag();", [b["id"], a["x"] + 20, a["y"] + 5])
    settle(w)
    w.run("wizard.layout.select(arg, 'only');", c["id"])
    settle(w)
    top = w.run(VIEW_TOP)
    header = w.run(HEADER_HEIGHT)
    line = w.page.locator("#step-why")
    assert line.is_hidden()
    # the Preview tab is held by the problem: the panel line says why, the view stays
    w.page.click("#stepbar li[data-step=preview]")
    w.run(FRAMES)
    assert line.is_visible()
    assert line.inner_text().startswith("Layout first: ")
    assert w.run(VIEW_TOP) == top
    assert w.run(HEADER_HEIGHT) == header
    # a reason of several lines takes no room either
    w.run("const p = document.querySelector('#step-why'); p.textContent = p.textContent.repeat(4); " + FRAMES)
    assert w.run("const p = document.querySelector('#step-why'); return p.getBoundingClientRect().height;") > 40
    assert w.run(VIEW_TOP) == top
    assert w.run(HEADER_HEIGHT) == header
    # the next press, on the rotation handle: the line goes, the view stays, the part turns
    t = turn_by_handle(w, -40)
    assert line.is_hidden()
    assert w.run(VIEW_TOP) == top
    assert w.run(HEADER_HEIGHT) == header
    assert t["swept"] == -40
    kept = w.run("return wizard.layout.model().instances.find((i) => i.id === arg);", c["id"])
    assert kept["angle"] == (c["angle"] - 40) % 360, (kept, c)
    assert w.run("return wizard.layout.model().selected;") == [c["id"]]
    assert w.problems == []


def test_removing_one_of_two_too_close_parts_on_the_parts_step_frees_next_and_the_layout_step(page, front_server):
    """The final review, round 2: two instances too close, the user goes back to the Parts step
    and removes one of the two parts, as the message's remedy allows. The Layout view, which reads
    the layout at every change on any step, draws the one part left; nothing holds Next."""
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    w = open_layout(page, front_server, [spacer(), bracket()], width=320)
    a, b = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y }));")
    w.run("wizard.layout.place([{ id: arg[0], x: arg[1], y: arg[2] }]); await wizard.layout.endDrag();", [b["id"], a["x"] + 2, a["y"] + 2])
    settle(w)
    assert w.page.locator("#btn-next").is_disabled()
    w.page.click("#stepbar li[data-step=parts]")
    w.until("return wizard.store.get().step === 'parts';")
    w.page.locator("#parts-list .remove").nth(1).click()
    w.until("return wizard.parts.rows().length === 1;")
    w.run("await wizard.parts.idle(); await wizard.layout.idle(); " + FRAMES)
    assert w.run("return wizard.store.get().layoutProblem;") is None
    assert w.run("return wizard.storage.plate().instances.length;") == 1
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.store.get().step === 'layout';")
    settle(w)
    assert w.run("return wizard.layout.model().instances.map((i) => i.label);") == ["Spacer #1"]
    assert w.page.locator("#layout-alert").inner_text() == "✓ Spacer #1 fits the plate."
    assert w.page.locator("#layout-errors .msg.error").count() == 0
    assert not w.page.locator("#btn-next").is_disabled()
    w.page.click("#stepbar li[data-step=preview]")
    w.until("return wizard.store.get().step === 'preview';")
    assert errors == []
    assert w.problems == []


@pytest.mark.parametrize("width", [320, 680])
def test_an_instance_laid_down_with_no_room_holds_next_with_a_red_message(page, front_server, width):
    """A lay-down that leaves no free spot parks the instance beside the plate with an amber note and
    no problem; Next is held all the same, so the status line and a red message in the one style
    say why."""
    w = open_layout(page, front_server, [("Slab.stl", box_stl(b"slab", (10.0, 250.0, 200.0)))], width=width, quantities={0: 2})
    w.run("wizard.layout.selectAll(); await wizard.layout.model().link.run(); await wizard.layout.idle();")
    settle(w)
    ids = w.run("return wizard.layout.model().instances.map((i) => i.id);")
    w.run("wizard.layout.place([{ id: arg[0], x: 170, y: 160 }, { id: arg[1], x: 240, y: 160 }]); "
          "await wizard.layout.endDrag(); await wizard.layout.idle();", ids)
    settle(w)
    w.run("await wizard.layout.layOnNormal(arg, [-1, 0, 0]); await wizard.layout.idle();", ids[1])
    settle(w)
    model = w.run("const m = wizard.layout.model(); return { problems: m.problems.length, ok: m.status.ok, first: m.status.first };")
    # the case itself: no problem, yet the status is not ok
    assert model == {"problems": 0, "ok": False, "first": "1 instance does not fit on the plate."}
    assert w.page.locator("#btn-next").is_disabled()
    assert w.page.locator("#layout-alert .first").inner_text() == "1 instance does not fit on the plate."
    error = w.page.locator("#layout-errors .msg.error")
    assert error.count() == 1
    assert error.is_visible()
    assert error.locator(".what").inner_text() == "1 instance does not fit on the plate."
    assert w.page.locator("#layout-errors .fix-first").inner_text() == "Fix this before Next:"
    # first in the messages, above the amber note
    first = w.run("return document.querySelector('#layout-errors').firstElementChild.className;")
    assert "fix-first" in first
    # a click on it selects the instance beside the plate
    error.click()
    assert w.run("return wizard.layout.model().selected;") == [ids[1]]
    assert w.problems == []
