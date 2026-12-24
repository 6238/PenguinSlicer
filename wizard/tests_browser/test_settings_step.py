"""The Settings step and advanced settings, in Chromium (wizard/README-details.md, "The Settings
step", "Advanced settings"): the Filament and Profile menus in one column at most 480 px wide, the
quick changes, every menu's chevron, the caution, the changes box and its lines, advanced settings
drawn from the table of settings (the contract's example, and the slice service's real table less
the four settings not offered), its accordion and its rail, its controls on one right edge, its
three levels and its pinned section heading, what it remembers, its keyboard, a value refused where
it is typed, Reset all, and the changes kept through a refresh. Time is the page's fake clock;
each wait is on an event."""
import json
from pathlib import Path

import pytest

from tests_browser.fake_front_server import example, new_answer, settings_table_2
from tests_browser.test_panel import no_sideways_scroll, sideways_scroll_at

REAL_TABLE = Path(__file__).resolve().parents[2] / "slice" / "src" / "penguin_slice" / "settings" / "table.json"
HAND = example("configuration-hand-written.json")


@pytest.fixture
def settings_page(front_server, wizard):
    """The page opened at a width on the Settings step, with the hand-written configuration unless
    another is given (as the configuration's new form answers it, fake_front_server.new_answer),
    and the fake's table unless another is given."""
    def open_at(width=320, config=HAND, table=None):
        front_server.configuration_new = new_answer(config)
        if table is not None:
            front_server.script("GET", "/api/settings-table", (200, table), (200, table), (200, table))
        w = wizard(width)
        w.set({"step": "settings"})
        w.until("return document.querySelectorAll('#p-filament ~ .pick-list .pick-item').length > 0;")
        return w
    return open_at


def filament_rows(page):
    """The Filament menu's rows, the wizard's own menu of rows (unit 2W3)."""
    return page.locator("#p-filament ~ .pick-list .pick-item .pick-top .pick-label").all_inner_texts()


def pick_filament(page, name):
    """A filament picked on the Filament menu: the menu opened, then its row."""
    page.click("#p-filament")
    page.locator("#p-filament ~ .pick-list .pick-item", has_text=name).first.click()


def changes(w):
    return w.run("return wizard.settings.changes();")


def open_advanced(w):
    """By the Advanced settings button that shows: alone, or in the changes box."""
    w.page.click("#btn-advanced:visible, #adv-effect-btn:visible")
    w.page.wait_for_selector("#advanced:not([hidden])")


def width(w, px):
    """The panel at a new width, once advanced settings has followed it."""
    w.width(px)
    w.page.wait_for_selector("#advanced.wide" if px >= 480 else "#advanced:not(.wide)", state="attached")


# ---- the Filament and Profile menus

def test_the_filament_menu_lists_the_filaments_by_name_with_no_colour_and_the_profiles_their_purposes(settings_page):
    # the configuration's new form holds no colour, so no swatch is drawn
    w = settings_page()
    page = w.page
    assert filament_rows(page) == ["Black PETG", "Orange PETG", "PETG-CF"]
    assert page.locator(".filament-swatch").is_hidden()
    assert page.locator("#p-profile option").all_inner_texts() == ["Structural", "Draft"]
    assert page.locator("#p-profile option").first.get_attribute("title") == "For strong brackets and plates"
    pick_filament(page, "Orange PETG")
    assert page.locator("#p-filament .pick-label").inner_text() == "Orange PETG"
    assert page.locator(".filament-swatch").is_hidden()
    assert w.problems == []


def test_picking_a_filament_picks_its_first_profile_and_clears_the_changes_and_the_caution(settings_page):
    w = settings_page()
    page = w.page
    assert not page.locator("#p-profile-clears").is_visible()
    page.select_option("#ov-walls", "6")
    assert page.locator("#p-profile-clears").text_content() == "⚠Changing the filament or the profile clears your change."
    page.select_option("#ov-adhesion", "no_brim")
    assert page.locator("#p-profile-clears").inner_text().endswith("clears your 2 changes.")
    pick_filament(page, "PETG-CF")
    assert page.locator("#p-profile").input_value() == "Stiff bracket"
    assert changes(w) == []
    assert not page.locator("#p-profile-clears").is_visible()
    assert page.locator("#wiz-summary .sum-text").inner_text() == "PETG-CF · Stiff bracket"


# ---- the quick changes

def test_the_quick_changes_show_the_profiles_values_and_write_into_the_shared_changes(settings_page):
    w = settings_page()
    page = w.page
    assert [page.locator(f"#ov-{q} option").all_inner_texts() for q in ("infill", "walls", "supports", "adhesion")] == [
        ["10 %", "15 %", "20 %", "30 %", "40 %", "50 %", "90 %", "100 %"], ["2", "3", "4", "5", "6"],
        ["Off", "On (tree, auto)"], ["Auto", "Brim", "Raft", "Off"]]
    infill = page.locator("#ov-infill")
    assert (infill.get_attribute("data-tip") or infill.get_attribute("title")) == "Sparse infill density in advanced settings"
    # Structural: 4 walls and 40 % infill of its own
    assert page.locator("#ov-walls").input_value() == "4"
    assert page.locator("#ov-infill").input_value() == "40%"
    page.select_option("#ov-supports", "1")
    assert changes(w) == [{"name": "enable_support", "value": "1"}]
    assert "changed" in page.locator("#ov-supports").get_attribute("class")
    page.select_option("#ov-supports", "0")
    assert changes(w) == []


def test_a_profile_value_off_a_menus_list_is_its_top_entry_and_chosen(settings_page):
    w = settings_page()
    pick_filament(w.page, "PETG-CF")      # Stiff bracket: 35 % infill
    assert w.page.locator("#ov-infill option").all_inner_texts() == ["35 %", "10 %", "15 %", "20 %", "30 %", "40 %", "50 %", "90 %", "100 %"]
    assert w.page.locator("#ov-infill").input_value() == "35%"


MENUS = ["#p-filament", "#p-profile", "#ov-infill", "#ov-walls", "#ov-supports", "#ov-adhesion"]
# The menus that are the browser's own <select>, with the panel's chevron drawn on them: every menu
# but Filament, the wizard's own menu of rows from several printers (unit 2W3), whose chevron is
# an element of its own (test_settings_printer.py).
SELECTS = [m for m in MENUS if m != "#p-filament"]


def test_the_steps_menus_are_one_column_at_most_480_px_wide_held_at_the_left(settings_page):
    w = settings_page(320)
    for px in (320, 479, 480, 520, 680, 900):
        w.width(px)
        boxes = [w.page.locator(m).bounding_box() for m in MENUS]
        body = w.page.locator("#wiz-body").bounding_box()
        # one column: one left edge, each menu below the one before
        assert len({round(b["x"]) for b in boxes}) == 1, px
        assert all(b["y"] > a["y"] for a, b in zip(boxes, boxes[1:])), px
        assert round(boxes[2]["x"] - body["x"]) == 16, px   # the panel's edge (type.css)
        assert all(b["width"] <= 480 for b in boxes), px
        if px >= 680:
            assert all(round(b["width"]) == 480 for b in boxes), px


def test_every_menu_has_room_between_its_chevron_and_its_right_edge(settings_page):
    """The panel's own chevron, 12 px in from the menu's right edge (8 px in advanced settings),
    with the text kept clear of it."""
    w = settings_page(320)
    look = lambda sel: w.page.locator(sel).evaluate(
        "e => { const s = getComputedStyle(e); return [s.appearance, s.backgroundPositionX, s.backgroundImage.startsWith('url(\"data:image/svg+xml'), parseFloat(s.paddingRight)]; }")
    for menu in SELECTS:
        assert look(menu) == ["none", "calc(100% - 12px)", True, 34], menu
    open_advanced(w)
    assert look("#adv-sparse_infill_pattern") == ["none", "calc(100% - 8px)", True, 24]


def test_in_forced_colours_every_menu_shows_the_browsers_own_chevron(settings_page):
    """A high-contrast mode draws in the system's colours, where the panel's grey chevron could
    vanish: there each menu goes back to the browser's own chevron, drawn in those colours."""
    w = settings_page(320)
    w.page.emulate_media(forced_colors="active")
    look = lambda sel: w.page.locator(sel).evaluate("e => { const s = getComputedStyle(e); return [s.appearance, s.backgroundImage]; }")
    for menu in SELECTS:
        assert look(menu) == ["auto", "none"], menu
    open_advanced(w)
    assert look("#adv-sparse_infill_pattern") == ["auto", "none"]


# ---- the changes box

def test_the_changes_box_takes_the_buttons_place_and_its_line_opens_advanced_settings_at_its_setting(settings_page):
    w = settings_page()
    page = w.page
    assert page.locator("#adv-entry").is_visible()
    assert not page.locator("#adv-effect").is_visible()
    assert page.locator("#btn-advanced").inner_text() == "Advanced settings"
    page.select_option("#ov-adhesion", "no_brim")
    assert not page.locator("#adv-entry").is_visible()
    assert page.locator("#adv-effect strong").inner_text() == "1 setting changed from Structural"
    assert page.locator("#adv-effect li").all_inner_texts() == ["Others › Bed adhesion: Off (profile Auto)"]
    assert page.locator("#adv-effect-btn").inner_text() == "Advanced settings"
    line = page.locator("#chg-line-brim_type")
    assert (line.get_attribute("data-tip") or line.get_attribute("title")) == "Open advanced settings at Brim type"
    # its section and setting group closed first, so that the line must open them
    open_advanced(w)
    page.click("#adv-grp-Others-Brim")
    assert page.locator("#adv-grp-Others-Brim").get_attribute("aria-expanded") == "false"
    page.click("#adv-sec-Others")
    page.click("#adv-done")
    page.click("#chg-line-brim_type")
    page.wait_for_selector("#advanced:not([hidden])")
    assert page.locator("#adv-sec-Others").get_attribute("aria-expanded") == "true"
    assert page.locator("#adv-grp-Others-Brim").get_attribute("aria-expanded") == "true"
    assert "flash" in page.locator("#adv-row-brim_type").get_attribute("class")
    assert page.evaluate("() => document.activeElement.id") == "adv-brim_type"
    page.click("#adv-done")
    assert page.evaluate("() => document.activeElement.id") == "chg-line-brim_type"


# ---- advanced settings

def test_advanced_settings_draw_a_control_for_each_kind_and_number_form_of_the_example_table(settings_page):
    w = settings_page()
    open_advanced(w)
    page = w.page
    kinds = page.evaluate("""() => Object.fromEntries([...document.querySelectorAll('#adv-body .adv-row')].map((r) => {
        const c = r.querySelector('.ctl input, .ctl select');
        return [r.id.slice(8), [c.tagName.toLowerCase(), c.type, c.step || '', c.min || '', c.max || '', r.querySelector('.unit').textContent]];
    }))""")
    assert kinds == {
        "layer_height": ["input", "number", "any", "0", "", "mm"],
        "initial_layer_line_width": ["input", "text", "", "", "", "mm or %"],
        "wall_loops": ["input", "number", "1", "0", "1000", ""],
        "sparse_infill_density": ["input", "number", "any", "0", "100", "%"],
        "sparse_infill_pattern": ["select", "select-one", "", "", "", ""],
        "outer_wall_speed": ["input", "number", "any", "0", "", "mm/s"],
        "enable_support": ["select", "select-one", "", "", "", ""],
        "support_type": ["select", "select-one", "", "", "", ""],
        "raft_layers": ["input", "number", "1", "0", "100", "layers"],
        "raft_contact_distance": ["input", "number", "any", "0", "", "mm"],
        "support_top_z_distance": ["input", "number", "any", "0", "", "mm"],
        "brim_type": ["select", "select-one", "", "", "", ""],
    }
    assert page.locator("#adv-enable_support option").all_inner_texts() == ["Off", "On"]
    assert page.locator("#adv-sparse_infill_density").input_value() == "40"
    assert page.locator("label[for=adv-layer_height]").get_attribute("data-tip") or page.locator("label[for=adv-layer_height]").get_attribute("title")
    assert w.problems == []


# The four text settings the owner left out of advanced settings (phase 2 review, item 27): the
# slice service's table no longer holds them, so the wizard shows nothing for them.
NOT_OFFERED = {"sparse_infill_rotate_template", "solid_infill_rotate_template", "extra_solid_infills", "notes"}


def real_table():
    """The slice service's real table as it serves it in format 2 (the stored table's settings and
    filament settings without Orca's default, with the catalog's printers; here the fake's), as it
    is once the four text settings are not offered."""
    stored = json.loads(REAL_TABLE.read_text(encoding="utf-8"))

    def served(entries):
        return [{k: v for k, v in entry.items() if k != "default"} for entry in entries
                if entry["name"] not in NOT_OFFERED]
    return dict(settings_table_2(), orca_version=stored["orca_version"], settings=served(stored["settings"]),
                filament_settings=served(stored["filament_settings"]))


def test_advanced_settings_draw_every_setting_of_the_real_table_334_and_none_of_the_four_not_offered(settings_page):
    table = real_table()
    config = example("configuration-default.json")
    w = settings_page(320, config=config, table=table)
    open_advanced(w)
    assert w.page.locator("#adv-body .adv-row").count() == len(table["settings"]) == 334
    assert w.page.locator(", ".join(f"#adv-row-{n}" for n in sorted(NOT_OFFERED))).count() == 0
    assert w.page.locator("#adv-body .adv-sec-btn .nm").all_inner_texts() == list(dict.fromkeys(s["section"] for s in table["settings"]))
    width(w, 680)
    assert w.page.locator("#adv-body .adv-rail button").count() == 6
    assert no_sideways_scroll(w.page) == []
    assert w.problems == []


def right_edges(w):
    """The right edge of every value box and menu of advanced settings, and of each unit's text."""
    return w.page.evaluate("""() => [...document.querySelectorAll('#adv-body .adv-row')].map((r) => {
        const c = r.querySelector('.ctl input, .ctl select').getBoundingClientRect();
        const u = r.querySelector('.unit');
        return [r.id.slice(8), Math.round(c.right * 2) / 2, u.scrollWidth <= u.clientWidth + 0.5, u.textContent];
    })""")


@pytest.mark.parametrize("px", [320, 680])
def test_every_control_of_advanced_settings_keeps_one_right_edge_whatever_its_unit(settings_page, px):
    w = settings_page(px, config=example("configuration-default.json"), table=real_table())
    open_advanced(w)
    if px >= 480:
        w.page.click("#adv-tab-Speed")         # "mm/s or %" and "mm/s² or %" are there
    edges = right_edges(w)
    units = {u for _, _, _, u in edges}
    assert {"", "mm", "%"} <= units and ({"mm or %", "mm/s or %"} & units)
    assert len({edge for _, edge, _, _ in edges}) == 1, sorted({(e, u) for _, e, _, u in edges})
    assert all(fits for _, _, fits, _ in edges)
    assert no_sideways_scroll(w.page) == []


def look_of(w, selector):
    return w.page.locator(selector).first.evaluate("""e => { const s = getComputedStyle(e);
        return {bg: s.backgroundColor, weight: s.fontWeight, caps: s.fontVariantCaps, transform: s.textTransform,
                spacing: s.letterSpacing, colour: s.color, size: s.fontSize,
                rule: s.borderBottomWidth + ' ' + s.borderBottomStyle, top: parseFloat(s.paddingTop) + parseFloat(s.marginTop),
                bottom: parseFloat(s.paddingBottom) + parseFloat(s.marginBottom)}; }""")


def test_the_three_levels_of_advanced_settings_read_apart(settings_page):
    w = settings_page(320)
    open_advanced(w)
    band = look_of(w, "#adv-body .adv-sec-head")
    section = look_of(w, "#adv-body .adv-sec-btn")
    group = look_of(w, "#adv-body .adv-sub")
    chevrons = w.page.evaluate("""() => ['.adv-sec-btn .chev svg', '.adv-sub .chev svg'].map((s) => {
        const e = document.querySelector('#adv-body ' + s); const r = e.getBoundingClientRect();
        return [r.width, getComputedStyle(e.parentElement).opacity]; })""")
    # the section's heading: a tinted band across its card
    assert band["bg"] == "rgb(238, 241, 244)"
    head = w.page.locator("#adv-body .adv-sec-head").first.bounding_box()
    card = w.page.locator("#adv-body .adv-sec").first.bounding_box()
    assert abs(head["width"] - (card["width"] - 2)) <= 0.5
    # a setting group's heading: the type scale's capital label (micro, strong, uppercase, spaced),
    # muted, no rule under it, more space above; the section's heading is lead, strong, not capitals
    assert group["transform"] == "uppercase" and group["spacing"] != "normal" and group["size"] == "11px"
    assert group["colour"] == "rgb(90, 101, 112)" and group["weight"] == "600"
    assert section["transform"] == "none" and section["caps"] == "normal"
    assert section["weight"] == "600" and section["size"] == "16px"
    assert group["rule"].startswith("0px")
    assert group["top"] > group["bottom"]
    # the chevrons and the rows are as they were: one size, neither lighter
    assert chevrons[0] == chevrons[1] == [16, "1"]
    assert w.problems == []


def test_the_sections_heading_stays_in_sight_while_its_rows_scroll(settings_page):
    w = settings_page(320, config=example("configuration-default.json"), table=real_table())
    open_advanced(w)
    page = w.page
    lst = page.locator("#adv-body .adv-list")
    # scrolled deep into Strength, its heading is pinned at the top of the list
    page.locator("#adv-row-wall_loops").scroll_into_view_if_needed()
    page.evaluate("() => { const l = document.querySelector('#adv-body .adv-list'); const r = document.querySelector('#adv-row-sparse_infill_density'); l.scrollTop += r.getBoundingClientRect().top - l.getBoundingClientRect().top - 120; }")
    top = lst.bounding_box()["y"]
    head = page.locator("#adv-sec-Strength").bounding_box()
    assert top - 0.5 <= head["y"] <= top + 12
    assert page.evaluate("() => { const h = document.getElementById('adv-sec-Strength').getBoundingClientRect(); const e = document.elementFromPoint(h.left + 40, h.top + h.height / 2); return e.closest('.adv-sec-head') !== null; }")
    # from 480 px the rail names the section, and the chosen section's name stays in sight
    width(w, 680)
    page.click("#adv-tab-Strength")
    page.evaluate("() => { const l = document.querySelector('#adv-body .adv-list'); l.scrollTop = l.scrollHeight; }")
    top = lst.bounding_box()["y"]
    name = page.locator(".adv-col-top").bounding_box()
    assert top - 0.5 <= name["y"] <= top + 12
    assert page.evaluate("() => { const h = document.querySelector('.adv-col-name').getBoundingClientRect(); return document.elementFromPoint(h.left + 4, h.top + h.height / 2).closest('.adv-col-top') !== null; }")


PINNED_GAP = """(selector) => { const l = document.querySelector('#adv-body .adv-list').getBoundingClientRect();
    const h = document.querySelector(selector).getBoundingClientRect(); return h.top - l.top; }"""

UNDER_FOCUS = """() => { const e = document.activeElement; const r = e.getBoundingClientRect();
    const at = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    return [e.id, at === e || e.contains(at)]; }"""


@pytest.mark.parametrize("px", [320, 680])
def test_a_focused_setting_is_never_hidden_under_the_pinned_heading(settings_page, px):
    w = settings_page(px, config=example("configuration-default.json"), table=real_table())
    open_advanced(w)
    page = w.page
    if px >= 480:
        page.click("#adv-tab-Strength")
    # the list scrolled so Sparse infill density sits just under the list's top, where the pinned heading is
    page.evaluate("() => { const l = document.querySelector('#adv-body .adv-list'); const r = document.querySelector('#adv-row-sparse_infill_density'); l.scrollTop += r.getBoundingClientRect().top - l.getBoundingClientRect().top - 6; }")
    after = page.evaluate("""() => { const rows = [...document.querySelectorAll('#adv-body .adv-row')];
        const i = rows.findIndex((r) => r.id === 'adv-row-sparse_infill_density'); return rows[i + 1].querySelector('input, select').id; }""")
    page.focus("#" + after)
    page.keyboard.press("Shift+Tab")
    focused, seen = page.evaluate(UNDER_FOCUS)
    assert focused == "adv-sparse_infill_density"
    assert seen, "the focused setting is drawn under the pinned heading"


@pytest.mark.parametrize("px, pinned", [(320, "#adv-sec-Strength"), (680, ".adv-col-top")])
def test_the_pinned_heading_sits_flush_with_the_lists_top(settings_page, px, pinned):
    w = settings_page(px, config=example("configuration-default.json"), table=real_table())
    open_advanced(w)
    page = w.page
    if px >= 480:
        page.click("#adv-tab-Strength")
    # scrolled until Sparse infill density, deep in Strength, reaches the list's top: the heading is
    # pinned, with no strip above it where a row shows through
    page.evaluate("() => { const l = document.querySelector('#adv-body .adv-list'); const r = document.querySelector('#adv-row-sparse_infill_density'); l.scrollTop += r.getBoundingClientRect().top - l.getBoundingClientRect().top; }")
    assert abs(page.evaluate(PINNED_GAP, pinned)) <= 0.5


def test_opening_puts_focus_on_the_first_sections_heading_and_covers_the_panel(settings_page):
    w = settings_page()
    open_advanced(w)
    page = w.page
    assert page.evaluate("() => document.activeElement.id") == "adv-sec-Quality"
    assert page.evaluate("() => ['#wiz-header', '#wiz-body', '#wiz-nav'].every((s) => document.querySelector(s).inert)")
    assert page.locator(".adv-title strong").inner_text() == "Advanced settings"
    assert "advanced mode" not in page.locator("#wizard").inner_text().lower()
    assert page.locator("#adv-sub").inner_text() == "Structural, no changes"
    assert page.locator("#adv-reset-all").is_disabled()
    page.click("#adv-done")
    assert page.evaluate("() => document.activeElement.id") == "btn-advanced"
    assert page.evaluate("() => ['#wiz-header', '#wiz-body', '#wiz-nav'].every((s) => !document.querySelector(s).inert)")


def test_a_report_sent_while_advanced_settings_are_open_names_the_step_advanced(settings_page, front_server):
    w = settings_page()
    open_advanced(w)
    w.run("await wizard.reports.failure('page_failed', {detail: 'a test'});")
    w.page.click("#adv-done")
    w.run("await wizard.reports.failure('page_failed', {detail: 'a test'});")
    steps = [json.loads(body)["step"] for method, path, body in front_server.bodies if path == "/api/reports/failure"]
    assert steps == ["advanced", "settings"]


def test_escape_does_not_close_advanced_settings(settings_page):
    w = settings_page()
    open_advanced(w)
    w.page.keyboard.press("Escape")
    assert w.page.locator("#advanced").is_visible()


def test_a_value_out_of_range_is_refused_where_it_is_typed(settings_page):
    w = settings_page()
    open_advanced(w)
    page = w.page
    page.fill("#adv-wall_loops", "1001")
    page.locator("#adv-wall_loops").dispatch_event("change")
    assert page.locator("#adv-row-wall_loops .bad").inner_text() == "Wall loops must be between 0 and 1000. Kept 4."
    assert "invalid" in page.locator("#adv-wall_loops").get_attribute("class")
    assert changes(w) == []
    page.fill("#adv-wall_loops", "5")
    page.locator("#adv-wall_loops").dispatch_event("change")
    assert page.locator("#adv-row-wall_loops .bad").count() == 0
    assert changes(w) == [{"name": "wall_loops", "value": "5"}]


def test_a_changed_setting_is_marked_with_the_profiles_value_and_reset(settings_page):
    w = settings_page()
    open_advanced(w)
    page = w.page
    page.fill("#adv-layer_height", "0.2")
    page.locator("#adv-layer_height").dispatch_event("change")
    row = page.locator("#adv-row-layer_height")
    assert "changed" in row.get_attribute("class")
    assert row.locator(".was").inner_text() == "Profile 0.24 mm Reset"
    assert page.locator("#adv-sec-Quality .ct").inner_text() == "· 1 changed"
    # (the group's heading is a capital label: its words are read from the text, not as drawn)
    assert page.locator("#adv-grp-Quality-Layer-height .ct").text_content() == "· 1 changed"
    assert page.locator("#adv-sub").inner_text() == "Structural, 1 changed"
    page.click("#adv-reset-layer_height")
    assert changes(w) == []
    assert row.locator(".was").count() == 0
    assert page.evaluate("() => document.activeElement.id") == "adv-layer_height"


def test_reset_all_asks_first_and_then_puts_every_setting_back(settings_page):
    w = settings_page()
    open_advanced(w)
    page = w.page
    page.select_option("#adv-brim_type", "brim_ears")
    page.select_option("#adv-sparse_infill_pattern", "cubic")
    page.click("#adv-reset-all")
    page.wait_for_selector(".confirm-pop")
    assert page.locator(".confirm-pop p").inner_text() == "Put all 2 changed settings back to Structural’s values?"
    assert page.evaluate("() => document.activeElement.textContent") == "Keep my changes"
    page.keyboard.press("Escape")
    assert len(changes(w)) == 2
    assert page.locator("#advanced").is_visible()
    assert page.evaluate("() => document.activeElement.id") == "adv-reset-all"
    page.click("#adv-reset-all")
    page.click(".confirm-pop .btn.primary")
    assert changes(w) == []
    assert page.locator("#adv-body .adv-row.changed").count() == 0
    # Reset all is disabled now, so the focus goes where opening puts it, never to the page's body
    assert page.locator("#adv-reset-all").is_disabled()
    assert page.evaluate("() => document.activeElement.id") == "adv-sec-Quality"


def test_reset_all_drops_a_refusal_whose_kept_value_it_changed_and_keeps_one_whose_value_stays(settings_page):
    w = settings_page()
    open_advanced(w)
    page = w.page
    page.fill("#adv-wall_loops", "5")
    page.locator("#adv-wall_loops").dispatch_event("change")
    page.fill("#adv-wall_loops", "1001")
    page.locator("#adv-wall_loops").dispatch_event("change")
    assert page.locator("#adv-row-wall_loops .bad").inner_text() == "Wall loops must be between 0 and 1000. Kept 5."
    # a refusal on a setting the reset leaves as it is: its sentence stays true, so it stays
    page.fill("#adv-layer_height", "-1")
    page.locator("#adv-layer_height").dispatch_event("change")
    assert page.locator("#adv-row-layer_height .bad").count() == 1
    page.click("#adv-reset-all")
    page.click(".confirm-pop .btn.primary")
    assert changes(w) == []
    assert page.locator("#adv-wall_loops").input_value() == "4"
    assert "invalid" not in (page.locator("#adv-wall_loops").get_attribute("class") or "")
    assert page.locator("#adv-row-wall_loops .bad").count() == 0
    assert page.locator("#adv-layer_height").input_value() == "-1"
    assert page.locator("#adv-row-layer_height .bad").inner_text().endswith("Kept 0.24 mm.")


def test_closed_sections_survive_leaving_and_a_resize_across_480_px_and_are_open_after_a_reload(settings_page):
    w = settings_page(320)
    open_advanced(w)
    page = w.page
    page.click("#adv-sec-Strength")
    page.click("#adv-grp-Quality-Layer-height")
    page.click("#adv-done")
    w.set({"step": "parts"})
    w.set({"step": "settings"})
    open_advanced(w)
    assert page.locator("#adv-sec-Strength").get_attribute("aria-expanded") == "false"
    width(w, 600)
    assert page.locator("#adv-grp-Quality-Layer-height").get_attribute("aria-expanded") == "false"
    width(w, 320)
    assert page.locator("#adv-sec-Strength").get_attribute("aria-expanded") == "false"
    w.reload()
    w.until("return document.querySelector('#advanced') && !document.querySelector('#advanced').hidden;")
    assert page.locator("#adv-sec-Strength").get_attribute("aria-expanded") == "true"
    assert page.locator("#adv-grp-Quality-Layer-height").get_attribute("aria-expanded") == "true"


def test_from_480_px_a_rail_of_sections_with_their_changed_counts(settings_page):
    w = settings_page(520)
    page = w.page
    page.select_option("#ov-walls", "6")
    open_advanced(w)
    assert page.locator("#adv-tab-Strength .n").inner_text() == "1"
    assert page.locator("#adv-tab-Quality .n").is_hidden()
    assert page.evaluate("() => document.activeElement.id") == "adv-tab-Quality"
    page.click("#adv-tab-Strength")
    assert page.locator(".adv-col-name").inner_text() == "Strength"
    page.click("#adv-expand-Strength")
    assert page.locator("#adv-body .adv-grp.open").count() == 0
    page.click("#adv-expand-Strength")
    assert page.locator("#adv-body .adv-grp.open").count() == 2


def test_the_changes_survive_a_refresh_and_advanced_settings_reopen(settings_page):
    w = settings_page()
    page = w.page
    page.select_option("#ov-walls", "6")
    open_advanced(w)
    page.fill("#adv-layer_height", "0.2")
    page.locator("#adv-layer_height").dispatch_event("change")
    w.run("await wizard.storage.written();")
    w.reload()
    w.until("return !document.querySelector('#advanced').hidden;")
    assert changes(w) == [{"name": "wall_loops", "value": "6"}, {"name": "layer_height", "value": "0.2"}]
    page.click("#adv-done")
    assert page.locator("#adv-effect li").count() == 2
    assert page.locator("#wiz-summary #chg-chip").inner_text() == "+2 changes"


def test_the_step_and_advanced_settings_have_no_sideways_scroll(settings_page):
    widths = [320, 479, 480, 519, 520, 679, 680]
    w = settings_page(320)
    w.page.select_option("#ov-walls", "6")
    w.page.select_option("#ov-adhesion", "no_brim")
    assert sideways_scroll_at(w, widths) == {}
    open_advanced(w)
    for px in widths:
        width(w, px)                # once advanced settings has followed it: its tabs from 480 px
        assert no_sideways_scroll(w.page) == [], px
    assert w.problems == []


def test_hostile_words_of_the_table_and_configuration_are_shown_as_text(settings_page):
    table = example("settings-table.json")
    table["settings"][0]["label"] = "<img src=x onerror=alert(1)>"
    table["settings"][0]["section"] = "<b>Quality</b>"
    config = json.loads(json.dumps(HAND))
    config["filaments"][0]["name"] = "<i>PETG</i>"
    config["filaments"][0]["colour"] = "red; background-image: url(x)"
    w = settings_page(config=config, table=table)
    open_advanced(w)
    assert w.page.locator("#adv-body img, #adv-body b, .pick i").count() == 0
    assert w.page.locator("label[for=adv-layer_height]").inner_text() == "<img src=x onerror=alert(1)>"
    w.page.click("#adv-done")
    assert w.page.locator(".filament-swatch").is_hidden()
    assert w.problems == []


def test_a_text_field_takes_its_greatest_length_in_characters_outside_the_basic_plane_and_refuses_one_more(settings_page):
    table = example("settings-table.json")
    table["settings"].append({"name": "filename_format", "kind": "text", "label": "Name", "section": "Others",
                              "group": "Output", "explanation": "", "per_variant": False, "max_length": 4})
    w = settings_page(table=table)
    open_advanced(w)
    page = w.page
    # four penguins are eight UTF-16 units: the field lets all four in, and they are accepted
    page.click("#adv-filename_format")
    page.keyboard.insert_text("\U0001f427" * 4)
    assert page.locator("#adv-filename_format").input_value() == "\U0001f427" * 4
    page.locator("#adv-filename_format").dispatch_event("change")
    assert changes(w) == [{"name": "filename_format", "value": "\U0001f427" * 4}]
    # five plain characters get into the field, and the wizard refuses them in its own words
    page.fill("#adv-filename_format", "")
    page.keyboard.type("abcde")
    assert page.locator("#adv-filename_format").input_value() == "abcde"
    page.locator("#adv-filename_format").dispatch_event("change")
    assert page.locator("#adv-row-filename_format .bad").inner_text().startswith("Name can be at most 4 characters long.")


def test_sections_and_setting_groups_whose_words_fold_to_the_same_id_stay_apart(settings_page):
    table = example("settings-table.json")
    for i, (section, group) in enumerate([("A|B", "C"), ("A", "B|C"), ("A B", "X"), ("A/B", "X")]):
        table["settings"][i]["section"] = section
        table["settings"][i]["group"] = group
    w = settings_page(table=table)
    open_advanced(w)
    page = w.page
    ids = page.evaluate("() => [...document.querySelectorAll('#advanced [id]')].map((e) => e.id)")
    assert len(ids) == len(set(ids))
    groups = page.locator("#adv-body .adv-sub")
    assert groups.nth(0).get_attribute("aria-expanded") == "true"
    groups.nth(1).click()
    assert groups.nth(1).get_attribute("aria-expanded") == "false"
    assert groups.nth(0).get_attribute("aria-expanded") == "true"
    page.locator("#adv-body .adv-sec-btn").nth(3).click()
    assert page.locator("#adv-body .adv-sec-btn").nth(3).get_attribute("aria-expanded") == "false"
    assert page.locator("#adv-body .adv-sec-btn").nth(2).get_attribute("aria-expanded") == "true"
