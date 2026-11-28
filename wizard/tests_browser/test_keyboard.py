"""A plate taken from the Parts step to Download by keyboard alone, in Chromium
(wizard/README-details.md, "Accessibility"): the file added through the chooser that the upload
area opens on Enter, then only Tab, Shift+Tab, Enter and Space, step by step, to Download the sliced
file; at every element the focus reaches on the way, the focus is visible.

Time in the page is Playwright's fake clock, so the slicing card's times and the tooltips move only
when the test moves them; each wait is for an event in the page."""
from tests_browser.conftest import Wizard
from tests_browser.test_parts_step import box_stl
from tests_browser.test_preview_step import until_drawn

# Whether the focused element shows its focus: an outline of its own, one on its ::before (the step
# circles below 480 px), or the ring of the layer bar's thumb; and that it matches :focus-visible.
FOCUS_SEEN = """() => {
    const el = document.activeElement;
    if (!el || el === document.body) return {what: 'nothing', seen: false};
    const what = el.id || el.getAttribute('data-step') || el.className || el.tagName;
    const ring = (s) => s && s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0;
    const shadow = (s) => s && s.boxShadow && s.boxShadow !== 'none';
    const own = getComputedStyle(el);
    const before = getComputedStyle(el, '::before');
    const thumb = el.querySelector(':scope > .ls-thumb');
    const seen = el.matches(':focus-visible') && (ring(own) || shadow(own) || ring(before)
        || Boolean(thumb && shadow(getComputedStyle(thumb))));
    return {what, seen};
}"""


def tab_to(w, selector, back=False, most=60):
    """Presses Tab (Shift+Tab when `back`) until `selector` has the focus, checking at every element
    reached on the way that its focus is visible. Returns the elements passed."""
    passed = []
    for _ in range(most):
        w.page.keyboard.press("Shift+Tab" if back else "Tab")
        focus = w.page.evaluate(FOCUS_SEEN)
        if focus["what"] == "nothing":
            continue          # past the last element the focus leaves the page, and the next Tab brings it back
        assert focus["seen"], f"the focus on {focus['what']} is not visible"
        passed.append(focus["what"])
        if w.page.evaluate("(s) => document.activeElement.matches(s)", selector):
            return passed
    raise AssertionError(f"Tab never reached {selector}; it passed {passed}")


def press(w, key, step=None):
    w.page.keyboard.press(key)
    if step:
        w.until("return wizard.store.get().step === arg;", step)


def test_a_plate_is_taken_from_parts_to_download_by_keyboard_alone(page, front_server):
    w = Wizard(page, front_server, width=320)
    # Parts: the upload area opens the file chooser on Enter
    tab_to(w, "#dropzone")
    with page.expect_file_chooser() as chooser:
        w.page.keyboard.press("Enter")
    chooser.value.set_files([{"name": "Block.stl", "mimeType": "application/octet-stream",
                              "buffer": box_stl(b"block", (1.0, 0.75, 0.5))}])
    w.until("return wizard.parts.rows().length === 1 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    # its quantity raised from the keyboard, then Next
    tab_to(w, "#parts-list .part-qty")
    w.page.keyboard.press("Control+a")
    w.page.keyboard.type("2")
    tab_to(w, "#btn-next")
    w.until("return wizard.parts.rows()[0].quantity === 2;")
    press(w, "Enter", "settings")
    # Settings: Space works a button as Enter does
    tab_to(w, "#btn-next")
    press(w, " ", "layout")
    w.until("return wizard.layout.model().instances.length === 2 && wizard.layout.model().instances.every((i) => i.bounds) "
            "&& wizard.layout.model().status.ok;")
    w.run("await wizard.layout.idle();")
    # Layout: Next, reached past the view
    tab_to(w, "#btn-next")
    press(w, "Enter", "preview")
    w.until("return wizard.slicing.model().kind === 'done';")
    until_drawn(w)
    # Preview: the layer bar and the buttons under the view are reached, then Next
    passed = tab_to(w, "#btn-next")
    assert "layer-slider" in passed and "btn-layer-down" in passed and "btn-preview-view" in passed
    press(w, "Enter", "send")
    # Send: Download the sliced file
    tab_to(w, "#btn-do")
    with page.expect_download() as download:
        w.page.keyboard.press("Enter")
    assert download.value.suggested_filename.endswith(".gcode.3mf")
    # and back to the Parts step by the step circles, from the keyboard
    tab_to(w, "#stepbar li[data-step=parts]", back=True)
    press(w, "Enter", "parts")
    assert w.problems == []
