"""The Layout step's red messages that hold Next sit at the top of the step, above its 3D view, in
the Parts step's style (feedback item 2; wizard/README-details.md, "What is on the step"). The
one-line status stays for a plate that fits; while red messages show, they take its place."""
import pytest

from tests_browser.test_layout_step import drag, open_layout, settle, spacer


@pytest.mark.parametrize("width", [320, 680])
def test_the_layout_steps_red_messages_sit_above_the_view_in_the_parts_steps_style(page, front_server, width):
    w = open_layout(page, front_server, [spacer()], width=width, quantities={0: 2})
    w.run("wizard.layoutStep.view().topView(); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));")
    a, b = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y }));")
    end = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [a["x"] + 20, a["y"] + 5])
    there = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [b["x"], b["y"]])
    drag(w, there, end)
    settle(w)
    error = w.page.locator("#layout-errors .msg.error")
    assert error.count() == 1
    box = error.bounding_box()
    view = w.page.locator("#layout-view").bounding_box()
    toolbar = w.page.locator("#layout-toolbar").bounding_box()
    # under the toolbar, above the view
    assert toolbar["y"] + toolbar["height"] <= box["y"]
    assert box["y"] + box["height"] <= view["y"]
    # the Parts step's style: the same red message element and look
    style = w.run("const s = getComputedStyle(document.querySelector('#layout-errors .msg.error')); "
                  "return [s.borderLeftWidth, s.borderLeftColor, s.backgroundColor];")
    assert style[0] == "4px", style
    # the one-line status gives way to the messages themselves
    assert not w.page.locator("#layout-alert").is_visible()
    assert w.page.locator("#btn-next").is_disabled()
    # fixed: the status line is back, saying all fit
    w.page.click("#layout-errors .msg.error .acts .btn")
    settle(w)
    assert w.page.locator("#layout-alert").is_visible()
    assert w.page.locator("#layout-alert").inner_text() == "✓ All 2 instances fit the plate."
    assert w.problems == []


# where the view sits in its step, whatever the panel's scroll
VIEW_IN_STEP = ("return document.querySelector('#layout-view').getBoundingClientRect().top "
                "- document.querySelector('section.step[data-step=layout]').getBoundingClientRect().top;")


def frame(w):
    w.run("await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));")


@pytest.mark.parametrize("width", [320, 680])
def test_the_view_never_moves_under_a_drag_the_messages_come_when_it_is_let_go(page, front_server, width):
    w = open_layout(page, front_server, [spacer()], width=width, quantities={0: 2})
    w.run("wizard.layoutStep.view().topView(); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));")
    a, b = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y }));")
    end = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [a["x"] + 20, a["y"] + 5])
    there = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [b["x"], b["y"]])
    before = w.run(VIEW_IN_STEP)
    p = w.page
    p.mouse.move(there["x"], there["y"])
    p.mouse.down()
    for k in range(1, 9):
        p.mouse.move(there["x"] + (end["x"] - there["x"]) * k / 8, there["y"] + (end["y"] - there["y"]) * k / 8)
    # the instances overlap while the pointer is held: the layout knows, the view stays put
    w.until("return wizard.layout.model().problems.length === 1;")
    frame(w)
    assert w.run(VIEW_IN_STEP) == before
    assert w.page.locator("#layout-errors .msg.error").count() == 0
    p.mouse.up()
    settle(w)
    assert w.page.locator("#layout-errors .msg.error").count() == 1
    assert w.problems == []
