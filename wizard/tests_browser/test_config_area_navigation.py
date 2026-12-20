"""The configuration area in Chromium (the editing design's "The configuration button" and "The
configuration area", with the six rules of the approved navigation, docs/mockups/before-other-groups/
navigation-concept-a.html; the plan's "The navigation's six rules on every configuration screen"):
the gear opening the area over the step on Printers, one band with Close, the sections as a list
from 480 px and as the band's menu below, the back button naming where it goes, a title followed by
its line, one form with one foot, a confirmation in place of the foot, nothing opening below an
item (a nozzle's row and a changed field inside the printer's form), the question on every way off
a form with changes not saved, the area closing when the current Onshape group changes, the list
and the menu scrolling within their place, no sideways scroll, focus in and out by keyboard; and
For download with its task, saving through the fake front server.

What the frame draws is shown over the screens of the Printers section with For download, and of a
made-up section this test registers (an item with a form and Remove, and a task), since stage 2's
other sections come later; each later unit adds its own screens. Time is the page's fake clock."""
import copy

import pytest

from tests_browser.conftest import Wizard
from tests_browser.fake_front_server import built_in_default_answer, error_report, example
from tests_browser.test_panel import no_sideways_scroll

WIDTHS = [320, 479, 480, 640]
NAME = "6238 (Popcorn Penguins)"

#: A made-up section in the interface of src/config/sections.js: its list, an item with a form
#: (its name, Save, Revert, Remove this item with its confirmation) and a task with one field.
MADE_UP = """
const mk = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const section = (id, label, more = {}) => ({ id, label, first: 'list', ...more, screens: {
  list: (host) => {
    const row = mk('button', 'cfg-row', 'An item'); row.type = 'button'; row.id = `${id}-item`;
    row.addEventListener('click', () => host.open(id, 'item', {}));
    const task = mk('button', 'cfg-lk cfg-add', 'Add an item'); task.type = 'button'; task.id = `${id}-task`;
    task.addEventListener('click', () => host.open(id, 'task', {}));
    host.body().append(row, task);
  },
  item: (host) => {
    host.title('An item', `Item of ${label}`);
    host.back(label, () => host.open(id, null, {}));
    let saved = 'One';
    const input = mk('input', 'cfg-in'); input.id = 'made-up-name'; input.value = saved;
    input.addEventListener('input', () => host.changed());
    host.body().append(input);
    host.form({
      name: `An item of ${label}`, dirty: () => input.value !== saved, valid: () => input.value.trim() !== '',
      save: async () => { window.madeUpSaves = (window.madeUpSaves || 0) + 1; saved = input.value; host.changed(); return true; },
      revert: () => { input.value = saved; host.changed(); },
      remove: { label: 'Remove this item', confirm: { question: 'Remove An item?', line: null, yes: 'Remove', onYes: () => { window.madeUpRemoved = true; } } },
    });
  },
  task: (host) => {
    host.title('Add an item', `A new item of ${label}`);
    host.back(label, () => host.open(id, null, {}));
    const input = mk('input', 'cfg-in'); input.id = 'made-up-typed';
    input.addEventListener('input', () => host.changed());
    host.body().append(input);
    host.form({ task: 'Add an item', button: 'Add', dirty: () => input.value.trim() !== '', valid: () => true, save: async () => true, revert: () => {} });
  },
} });
wizard.configSections.register(section('made_up', 'Made-up section'));
for (let i = 1; i <= arg; i += 1) wizard.configSections.register(section(`filament_${String.fromCharCode(96 + i)}`, `Filament ${i}`, i === 1 ? { heading: 'Filaments' } : {}));
"""


def area(wizard, width, filaments=0):
    """The wizard at `width` with the made-up section and `filaments` more registered."""
    w = wizard(width)
    w.run(MADE_UP, filaments)
    return w


def open_area(w):
    w.page.click("#config-open")
    w.page.wait_for_selector("#config:not([hidden]) #cfg-body .cfg-download")


def wide(width):
    return width >= 480


def go_to(w, width, section):
    """Moves to a section by the list from 480 px, by the band's menu below."""
    if wide(width):
        w.page.click(f"#cfg-nav [data-section={section}]")
    else:
        w.page.click("#cfg-menu-btn")
        w.page.click(f"#cfg-menu [data-section={section}]")


def foot_buttons(w):
    return w.page.locator("#cfg-body .cfg-foot-place button").all_inner_texts()


def config_reads(server):
    return len([p for p in server.requests if p.split("?")[0] == "/api/configuration"])


# ---- rules 1 and 2: the band, Close, the list or the menu; focus in and out

@pytest.mark.parametrize("width", WIDTHS)
def test_the_gear_opens_the_area_on_printers_with_one_band_and_close_returns(wizard, front_server, width):
    w = area(wizard, width)
    assert w.page.get_attribute("#config-open", "aria-label") == f"Configuration of {NAME}"
    # every title becomes the panel's own tooltip (src/panel/tooltips.js)
    assert w.page.get_attribute("#config-open", "data-tip") == "Configuration"
    open_area(w)
    assert w.page.locator("#cfg-band .cfg-cap").text_content() == f"Configuration · {NAME}"
    assert w.page.locator("#cfg-close").is_visible()
    assert w.run("return ['#wiz-header', '#wiz-body', '#wiz-nav'].every((s) => document.querySelector(s).inert);")
    assert w.run("return wizard.store.get().configOpen === true;")
    focused = w.page.evaluate("document.activeElement.id")
    if wide(width):
        assert w.page.locator("#cfg-nav").is_visible() and not w.page.locator("#cfg-line").is_visible()
        assert w.page.locator("#cfg-nav .cfg-rail-it.on").inner_text() == "Printers"
        assert focused == "cfg-close"
    else:
        assert not w.page.locator("#cfg-nav").is_visible()
        assert w.page.locator("#cfg-menu-btn").inner_text() == "Printers"
        assert focused == "cfg-menu-btn"
    assert no_sideways_scroll(w.page) == []
    reads = config_reads(front_server)
    w.page.click("#cfg-close")
    assert w.page.locator("#config").is_hidden()
    assert w.page.evaluate("document.activeElement.id") == "config-open"
    assert not w.run("return document.querySelector('#wiz-body').inert;")
    w.until("return wizard.store.get().configOpen === false;")
    assert config_reads(front_server) == reads + 1, "leaving the area reads the page's configuration again"
    assert w.problems == []


def test_at_320_px_a_long_name_is_cut_before_the_gear_never_the_gear(wizard, front_server):
    w = area(wizard, 320)
    w.set({"configName": "A very long name of an Onshape group that cannot fit in the header at all"})
    gear = w.page.locator("#config-open").bounding_box()
    panel = w.page.locator("#wizard").bounding_box()
    assert gear["x"] + gear["width"] <= panel["x"] + panel["width"]
    # a user in two Onshape groups (me.json) sees the name as the group details' button
    assert w.run("const n = ['config-name', 'group-name'].map((id) => document.getElementById(id)).find((e) => e.getClientRects().length); "
                 "return n.textContent.startsWith('A very long name') && n.scrollWidth > n.clientWidth;"), "the name is cut with …"
    assert no_sideways_scroll(w.page) == []


def test_the_area_opens_and_closes_by_keyboard(wizard, front_server):
    w = area(wizard, 640)
    w.page.focus("#config-open")
    w.page.keyboard.press("Enter")
    w.page.wait_for_selector("#config:not([hidden]) #cfg-body .cfg-download")
    assert w.page.evaluate("document.activeElement.id") == "cfg-close"
    w.page.keyboard.press("Tab")
    assert w.page.evaluate("document.activeElement.closest('#config') !== null"), "the keyboard stays in the area"
    w.page.focus("#cfg-close")
    w.page.keyboard.press("Enter")
    assert w.page.locator("#config").is_hidden()
    assert w.page.evaluate("document.activeElement.id") == "config-open"


def test_below_480_px_the_menu_of_sections_opens_from_the_band_and_closes_on_a_choice_escape_or_a_click_elsewhere(wizard, front_server):
    w = area(wizard, 320)
    open_area(w)
    w.page.click("#cfg-menu-btn")
    assert w.page.locator("#cfg-menu").is_visible()
    assert w.page.get_attribute("#cfg-menu-btn", "aria-expanded") == "true"
    # Printers first and the test's made-up section last; stage 3's real sections (a filament's,
    # Add a filament, History), registered after Printers by the page, stand between as they are built
    listed = w.page.locator("#cfg-menu button").all_inner_texts()
    assert (listed[0], listed[-1]) == ("Printers", "Made-up section")
    w.page.keyboard.press("Escape")
    assert w.page.locator("#cfg-menu").is_hidden()
    assert w.page.locator("#config").is_visible(), "Escape closes the menu of sections only"
    w.page.click("#cfg-menu-btn")
    w.page.click("#cfg-body", position={"x": 100, "y": 300})
    assert w.page.locator("#cfg-menu").is_hidden()
    go_to(w, 320, "made_up")
    assert w.page.locator("#cfg-menu").is_hidden()
    assert w.page.locator("#cfg-menu-btn").inner_text() == "Made-up section"
    assert w.page.locator("#made_up-item").is_visible()


# ---- rules 3 to 6: the way back, the title and its line, one form with one foot, a confirmation

@pytest.mark.parametrize("width", WIDTHS)
def test_an_item_has_its_way_back_its_title_and_line_and_one_form_with_one_foot(wizard, front_server, width):
    w = area(wizard, width)
    open_area(w)
    go_to(w, width, "made_up")
    w.page.click("#made_up-item")
    place = "#cfg-head" if wide(width) else "#cfg-line"
    assert w.page.locator(f"{place} .cfg-back").inner_text() == "‹ Made-up section"
    assert w.page.get_attribute(f"{place} .cfg-back", "aria-label") == "Back to Made-up section"
    assert w.page.locator(f"{place} .cfg-ttl, {place} .cfg-line-title").inner_text() == "An item"
    assert w.page.locator("#cfg-body .cfg-kind").inner_text() == "Item of Made-up section"
    assert foot_buttons(w) == ["Save", "Revert", "Remove this item"]
    assert w.page.locator("#cfg-save").is_disabled()
    assert not w.page.locator("#cfg-body .cfg-dirty").is_visible()
    w.page.fill("#made-up-name", "Two")
    assert w.page.locator("#cfg-save").is_enabled()
    assert w.page.locator("#cfg-body .cfg-dirty").inner_text() == "Changes not saved"
    assert w.run("return wizard.store.get().configDirty === true;")
    w.page.fill("#made-up-name", " ")
    assert w.page.locator("#cfg-save").is_disabled(), "Save is off while the form is not valid"
    w.page.fill("#made-up-name", "Two")
    w.page.click("#cfg-save")
    w.until("return window.madeUpSaves === 1 && wizard.store.get().configDirty === false;")
    assert w.page.locator("#cfg-save").is_disabled()
    # Remove asks in place of the foot
    w.page.click("#cfg-body .cfg-rm")
    assert w.page.locator("#cfg-body .cfg-confirm p").inner_text() == "Remove An item?"
    assert foot_buttons(w) == ["Remove", "Cancel"]
    w.page.click("#cfg-body .cfg-confirm [data-confirm=no]")
    assert foot_buttons(w) == ["Save", "Revert", "Remove this item"]
    assert no_sideways_scroll(w.page) == []
    w.page.click(f"{place} .cfg-back")
    assert w.page.locator("#made_up-item").is_visible()
    assert w.problems == []


@pytest.mark.parametrize("way", ["back", "section", "close"])
def test_leaving_a_form_with_changes_not_saved_asks_at_the_top_of_the_form(wizard, front_server, way):
    w = area(wizard, 640)
    open_area(w)
    go_to(w, 640, "made_up")
    w.page.click("#made_up-item")
    w.page.fill("#made-up-name", "Two")
    leave = {"back": "#cfg-head .cfg-back", "section": "#cfg-nav [data-section=printers]", "close": "#cfg-close"}[way]
    w.page.click(leave)
    ask = w.page.locator("#cfg-body .cfg-ask")
    assert ask.locator("b").inner_text() == "An item of Made-up section has changes that are not saved."
    assert ask.locator("button").all_inner_texts() == ["Save", "Leave without saving", "Keep editing"]
    w.page.click("#cfg-body .cfg-ask [data-ask=keep]")
    assert w.page.locator("#cfg-body .cfg-ask").count() == 0
    assert w.page.input_value("#made-up-name") == "Two", "Keep editing stays with what was typed"
    w.page.click(leave)
    if way == "back":
        w.page.click("#cfg-body .cfg-ask [data-ask=save]")
        w.until("return window.madeUpSaves === 1;")
        w.page.wait_for_selector("#made_up-item")
    else:
        w.page.click("#cfg-body .cfg-ask [data-ask=leave]")
        if way == "close":
            assert w.page.locator("#config").is_hidden()
        else:
            w.page.wait_for_selector("#cfg-body .cfg-download")
    assert w.problems == []


def test_leaving_a_task_asks_once_something_was_typed_and_never_before(wizard, front_server):
    w = area(wizard, 320)
    open_area(w)
    go_to(w, 320, "made_up")
    w.page.click("#made_up-task")
    assert foot_buttons(w) == ["Add"]
    w.page.click("#cfg-line .cfg-back")
    assert w.page.locator("#made_up-item").is_visible(), "a task with nothing typed leaves at once"
    w.page.click("#made_up-task")
    w.page.fill("#made-up-typed", "Shop")
    w.page.click("#cfg-close")
    ask = w.page.locator("#cfg-body .cfg-ask")
    assert ask.locator("b").inner_text() == "Leave Add an item? What you typed is not kept."
    assert ask.locator("button").all_inner_texts() == ["Leave", "Keep going"]
    w.page.click("#cfg-body .cfg-ask [data-ask=leave]")
    assert w.page.locator("#config").is_hidden()


def test_a_change_of_onshape_group_closes_the_area_asking_first_when_a_form_has_changes(wizard, front_server):
    first, second = (g["id"] for g in example("wizard-front/me.json")["groups"])
    w = area(wizard, 640)
    open_area(w)
    w.set({"group": second})
    assert w.page.locator("#config").is_hidden()
    open_area(w)
    go_to(w, 640, "made_up")
    w.page.click("#made_up-item")
    w.page.fill("#made-up-name", "Two")
    w.set({"group": first})
    assert w.page.locator("#cfg-body .cfg-ask").is_visible()
    w.page.click("#cfg-body .cfg-ask [data-ask=leave]")
    assert w.page.locator("#config").is_hidden()


@pytest.mark.parametrize("filaments", [3, 9, 20])
@pytest.mark.parametrize("width", [320, 640])
def test_the_list_and_the_menu_scroll_within_their_place(wizard, front_server, width, filaments):
    w = area(wizard, width, filaments)
    open_area(w)
    last = f"filament_{chr(96 + filaments)}"
    if wide(width):
        # (the page's own filaments' heading, unit 3W1's, stands beside the test's made-up one)
        assert {t.lower() for t in w.page.locator("#cfg-nav .cfg-rail-lab").all_inner_texts()} == {"filaments"}
        w.page.locator(f"#cfg-nav [data-section={last}]").scroll_into_view_if_needed()
        w.page.click(f"#cfg-nav [data-section={last}]")
    else:
        w.page.click("#cfg-menu-btn")
        w.page.locator(f"#cfg-menu [data-section={last}]").scroll_into_view_if_needed()
        w.page.click(f"#cfg-menu [data-section={last}]")
        w.page.click("#cfg-menu-btn")
        assert w.run("const m = document.getElementById('cfg-menu'); const on = m.querySelector('[aria-current]').getBoundingClientRect(); "
                     "const box = m.getBoundingClientRect(); return on.top >= box.top - 1 && on.bottom <= box.bottom + 1;"), \
            "the current section is kept in view in the menu"
    assert w.run("const b = document.getElementById('config').getBoundingClientRect(); return b.height <= window.innerHeight + 1;"), \
        "the area stays within the panel's height: the list scrolls within it"
    assert no_sideways_scroll(w.page) == []


# ---- every configuration screen of stage 2 (unit 2J2): the Printers section's own screens, drawn
# from the printers list the page reads (a front server of now with the printer's requests), and
# For download's task

def stage_2_screens():
    """Each stage 2 screen: (name, reach(w, width), its kind: the section's first screen, an item
    with a form, a task, or a question in place of the foot)."""
    def listed(w):
        # the page's own printers list (GET /api/printers), never one put in its state
        w.until("return wizard.store.get().printers !== null && wizard.store.get().printers.printers.length > 0;")
        w.page.click("#config-open")
        w.page.wait_for_selector("#config:not([hidden]) #cfg-body .cfg-conn")

    def then(*clicks, wait):
        def go(w, width):
            listed(w)
            for click in clicks:
                click(w)
            w.page.wait_for_selector(wait)
        return go

    def row(name):
        return lambda w: w.page.locator("#cfg-body .cfg-row", has_text=name).first.click()

    def link(text):
        return lambda w: w.page.locator("#cfg-body .cfg-add", has_text=text).click()

    def second_connector(w):
        # the printer connectors by name: Alex's house, then Shop
        w.page.locator("#cfg-body .cfg-conn").nth(1).click()

    def remove(w):
        w.page.wait_for_selector("#config .cfg-rm")
        w.page.click("#config .cfg-rm")
    return [
        ("printers", then(wait="#cfg-body .cfg-conn"), "first"),
        ("printer", then(row("Shop H2S"), wait="#cfg-body .cfg-whole"), "item"),
        ("connector", then(second_connector, wait="#cfg-body .cfg-guide"), "item"),
        ("pair", then(link("Add a printer connector"), wait="#cfg-task-button"), "task"),
        ("add", then(link("Add a printer to Shop"), wait="#cfg-task-button"), "task"),
        ("add_download", then(lambda w: w.page.click("#cfg-add-download"), wait="#cfg-task-button"), "task"),
        ("remove_printer", then(row("Shop H2S"), remove, wait="#config [data-confirm=yes]"), "question"),
        ("remove_connector", then(second_connector, remove, wait="#config [data-confirm=yes]"), "question"),
    ]


@pytest.fixture
def printer_server():
    from tests_browser.conftest import DIST
    from tests_browser.fake_front_server import FakeFrontServer
    with FakeFrontServer(DIST, printer=True) as server:
        yield server


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("name, reach, kind", stage_2_screens(), ids=[s[0] for s in stage_2_screens()])
def test_every_stage_2_screen_holds_the_six_rules(page, printer_server, width, name, reach, kind):
    w = Wizard(page, printer_server, width, 720)
    reach(w, width)
    # rule 1: one band, under the line "PenguinSlicer", with Close
    assert w.page.locator("#cfg-band").count() == 1
    assert w.page.locator("#cfg-close").is_visible()
    brand = w.run("const b = [...document.querySelectorAll('#config *')].find((e) => e.children.length === 0 && e.textContent.trim() === 'PenguinSlicer'); "
                  "return b ? b.getBoundingClientRect().bottom : null;")
    assert brand is not None and brand <= w.page.locator("#cfg-band").bounding_box()["y"] + 1
    # rule 2: the sections as a list from 480 px, as the band's menu below (on a section's own
    # screen: an item's or a task's second band row is its way back)
    assert w.page.locator("#cfg-nav").is_visible() == wide(width)
    assert w.page.locator("#cfg-menu-btn").is_visible() == (not wide(width) and kind == "first")
    # rule 3: the back button names where it goes, on every item and task
    place = "#cfg-head" if wide(width) else "#cfg-line"
    if kind in ("item", "task"):
        assert w.page.locator(f"{place} .cfg-back").inner_text() == "‹ Printers"
        assert w.page.get_attribute(f"{place} .cfg-back", "aria-label") == "Back to Printers"
        # rule 4: a title followed by its line
        assert w.page.locator(f"{place} .cfg-ttl, {place} .cfg-line-title").inner_text().strip()
        assert w.page.locator("#cfg-body .cfg-kind").inner_text().strip()
    # rule 5: one form with one foot, Save grey until something changed, Remove at the right
    foot = w.page.locator("#cfg-body .cfg-foot-place")
    assert foot.count() <= 1
    if kind == "item" and w.page.locator("#cfg-save").count():
        assert w.page.locator("#cfg-save").is_disabled()
        assert not w.page.locator("#cfg-body .cfg-dirty").is_visible()
        removing = w.page.locator("#cfg-body .cfg-rm")
        assert removing.count() == 1
        assert removing.bounding_box()["x"] > w.page.locator("#cfg-save").bounding_box()["x"]
    if kind == "task":
        assert foot_buttons(w) == [w.page.locator("#cfg-task-button").inner_text()]
    # rule 5 still: a confirmation in place of the foot
    if kind == "question":
        assert w.page.locator("#config [data-confirm=yes]").is_visible()
        assert not w.page.locator("#cfg-save").is_visible()
    # rule 6 (the mockup's "Nothing opens below an item"): on the printer's screen, Add a nozzle
    # adds a row of its list and Change opens its field, each inside the one form, above its one
    # foot, and saved by its Save
    if name == "printer":
        w.page.locator("#cfg-body .cfg-inlk", has_text="Change").first.click()
        w.page.locator("#cfg-body .cfg-add", has_text="Add a nozzle").click()
        assert w.page.locator("#cfg-body .cfg-foot-place").count() == 1
        foot_top = w.page.locator("#cfg-body .cfg-foot-place").bounding_box()["y"]
        bottoms = w.run("return [...document.querySelectorAll('#cfg-body input, #cfg-body select, #cfg-body .cfg-inlk, #cfg-body .cfg-add')]"
                        ".filter((e) => e.offsetParent !== null && !e.closest('.cfg-foot-place'))"
                        ".map((e) => e.getBoundingClientRect().bottom);")
        assert bottoms and max(bottoms) <= foot_top + 1, (bottoms, foot_top)
        assert w.page.locator("#cfg-save").is_enabled()
    assert no_sideways_scroll(w.page) == []
    assert w.problems == []


# ---- For download and its task, saving

def with_downloads(entries, revision="r2"):
    answer = built_in_default_answer(NAME)
    answer["configuration"]["download_printers"] = copy.deepcopy(entries)
    answer["differences"] = {"format": 2, "download_printers": copy.deepcopy(entries)}
    answer["revision"] = revision
    return answer


A1 = {"printer": "Bambu Lab A1 0.4 nozzle", "nozzle_flow": "standard"}


def put_bodies(server):
    import json
    return [json.loads(body) for method, path, body in server.bodies if method == "PUT" and path == "/api/configuration"]


def test_adding_a_printer_type_for_download_saves_it_and_shows_the_green_message(wizard, front_server):
    w = area(wizard, 640)
    open_area(w)
    assert w.page.locator("#cfg-body .cfg-download .cfg-grp").inner_text() == "For download"
    assert w.page.locator("#cfg-body .cfg-dl-none").inner_text() == "None. Add a printer type to slice for a printer PenguinSlicer does not send to."
    w.page.click("#cfg-add-download")
    assert w.page.locator("#cfg-head .cfg-ttl").inner_text() == "Add a printer type for download"
    assert w.page.locator("#cfg-body .cfg-kind").inner_text() == f"A printer type to slice for and download, for {NAME}"
    assert w.page.locator("#cfg-body select").count() == 2
    front_server.script("PUT", "/api/configuration", (200, example("wizard-front/configuration-saved.json")))
    front_server.configuration_new = with_downloads([A1])
    w.page.click("#cfg-task-button")
    w.page.wait_for_selector("#cfg-body .msg.ok")
    assert w.page.locator("#cfg-body .msg.ok").inner_text() == "Added Bambu Lab A1, 0.4 mm standard nozzle under For download."
    assert put_bodies(front_server)[0]["differences"] == {"format": 2, "download_printers": [A1]}
    assert put_bodies(front_server)[0]["based_on"] is None
    assert w.page.locator("#cfg-body .cfg-dl-row b").inner_text() == "Bambu Lab A1, 0.4 mm standard nozzle"
    assert w.page.locator("#cfg-nav .cfg-rail-it.on").inner_text() == "Printers"
    assert w.problems == []


def test_removing_a_printer_type_for_download_asks_in_its_row(wizard, front_server):
    front_server.configuration_new = with_downloads([A1])
    w = area(wizard, 320)
    open_area(w)
    w.page.click("#cfg-body .cfg-dl-row .cfg-rowlk")
    assert w.page.locator("#cfg-body .cfg-dl-row .cfg-confirm p").inner_text() == "Remove Bambu Lab A1 from For download?"
    front_server.script("PUT", "/api/configuration", (200, example("wizard-front/configuration-saved.json")))
    front_server.configuration_new = with_downloads([], revision="r3")
    w.page.click("#cfg-body .cfg-dl-row [class*=danger]")
    w.page.wait_for_selector("#cfg-body .msg.ok")
    assert w.page.locator("#cfg-body .msg.ok").inner_text() == "Removed Bambu Lab A1 from For download."
    assert put_bodies(front_server)[0] == {"differences": {"format": 2, "download_printers": []}, "based_on": "r2", "save": put_bodies(front_server)[0]["save"]}
    assert len(put_bodies(front_server)[0]["save"]) == 20
    assert no_sideways_scroll(w.page) == []


def test_add_a_printer_type_for_download_is_off_once_every_offered_one_is_there(wizard, front_server):
    front_server.configuration_new = with_downloads([A1, {"printer": "Bambu Lab H2S 0.4 nozzle", "nozzle_flow": "high_flow"},
                                                     {"printer": "Bambu Lab X1 Carbon 0.4 nozzle", "nozzle_flow": "standard"}])
    w = area(wizard, 640)
    open_area(w)
    assert w.page.locator("#cfg-add-download").is_disabled()
    assert w.page.get_attribute("#cfg-add-download", "data-tip") == "For download already holds every printer type PenguinSlicer offers."


def test_another_user_saved_first_the_task_keeps_its_choice_with_save_again_and_revert(wizard, front_server):
    w = area(wizard, 640)
    open_area(w)
    w.page.click("#cfg-add-download")
    theirs = with_downloads([{"printer": "Bambu Lab X1 Carbon 0.4 nozzle", "nozzle_flow": "standard"}], revision="r9")
    theirs["differences"]["saved"] = {"save": "q7m2c9xk4h8d1v6tz3pa", "by": {"name": "Alex Chen"}, "at": "2026-11-28T20:05:00Z"}
    front_server.script("PUT", "/api/configuration", (409, error_report("front.configuration_changed")),
                        (200, example("wizard-front/configuration-saved.json")))
    front_server.configuration_new = theirs
    w.page.click("#cfg-task-button")
    w.page.wait_for_selector("#cfg-body .cfg-said .msg.warn")
    assert w.page.locator("#cfg-body .cfg-said .what").inner_text().startswith("Alex Chen saved a change at ")
    assert w.page.locator("#cfg-body .cfg-said .todo").inner_text() == "Save again to add your change to theirs, or Revert to see theirs."
    assert foot_buttons(w) == ["Save again", "Revert"]
    w.page.click("#cfg-body .cfg-foot-place .pri")
    w.page.wait_for_selector("#cfg-body .msg.ok")
    second = put_bodies(front_server)[1]
    assert second["based_on"] == "r9"
    assert second["differences"]["download_printers"] == [{"printer": "Bambu Lab X1 Carbon 0.4 nozzle", "nozzle_flow": "standard"}, A1]
    assert second["save"] != put_bodies(front_server)[0]["save"]


def test_a_save_refused_by_a_rule_is_shown_as_a_failure_of_the_service_with_its_detail(wizard, front_server):
    w = area(wizard, 640)
    open_area(w)
    w.page.click("#cfg-add-download")
    front_server.script("PUT", "/api/configuration", (422, example("wizard-front/configuration-invalid.json")))
    w.page.click("#cfg-task-button")
    w.page.wait_for_selector("#cfg-body .cfg-said .msg.error")
    said = w.page.locator("#cfg-body .cfg-said")
    assert said.locator(".what").inner_text() == "Something went wrong inside PenguinSlicer."
    assert said.locator(".todo").inner_text() == "Tell PenguinSlicer developers what you were doing when it happened."
    assert said.locator("details div").text_content() == example("wizard-front/configuration-invalid.json")["detail"]
    assert foot_buttons(w) == ["Add"], "the task keeps what was chosen"
