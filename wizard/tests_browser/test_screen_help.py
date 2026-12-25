"""The help icon and the help overlay in Chromium (the user documentation's details, "The help icon
and the help overlay"): what only a browser shows, the laid-out places and sizes, focus, the modal
dialog's Tab and Escape and its backdrop. One page load per width (320, 480 and 640 px, and 1400 px, where the sheet is at its 800 px), moving
between the header, advanced settings and the configuration area: the icon's place left of the
printer-status icon on each surface, each "PenguinSlicer" line's height equal to its height without
the icon, no sideways scroll, the dialog's width; opening by press and by Enter; closing by Escape,
× and the backdrop; focus on × then back on the icon; Tab kept inside; one step's and one
configuration screen's help text as wiring cases; the link's target, rel and address. Everything a
Node test can show (the choice, text drawn as text, the lines) is in the page's fast suite."""
import pytest

from tests_browser.conftest import DIST, Wizard
from tests_browser.fake_front_server import FakeFrontServer
from tests_browser.test_panel import no_sideways_scroll

SURFACES = {
    "header": ("#screen-help-open", "#wiz-header .brand-row"),
    "advanced": ("#adv-screen-help-open", "#adv-brand"),
    "config": ("#cfg-screen-help-open", "#config .adv-brand"),
}

# The place of the icon in its line, the line's height with and without it, and the line's own
# height as laid out, with the printer-status icon where it sits.
PLACE = """([icon, row]) => {
  const b = document.querySelector(icon);
  const line = document.querySelector(row);
  const brand = line.querySelector('.brand').getBoundingClientRect();
  const pstat = document.getElementById('pstat');
  const box = b.getBoundingClientRect();
  const glyph = b.querySelector('svg').getBoundingClientRect();
  const header = document.getElementById('wiz-header');
  const heights = () => ({ line: line.getBoundingClientRect().height, header: header.getBoundingClientRect().height });
  const withIcon = heights();
  b.style.display = 'none';
  const without = heights();
  b.style.display = '';
  const p = pstat && line.contains(pstat) && pstat.offsetParent !== null ? pstat.getBoundingClientRect() : null;
  return {
    withIcon, without, glyph: glyph.width,
    afterBrand: box.left >= brand.right - 0.5,
    beforePstat: p ? box.right <= p.left + 0.5 : null,
    centred: Math.abs((box.top + box.height / 2) - (brand.top + brand.height / 2)) <= 2,
    target: getComputedStyle(b, '::before').width,
    visible: b.offsetParent !== null,
  };
}"""

DIALOG = """() => {
  const d = document.getElementById('screen-help');
  const r = d.getBoundingClientRect();
  return { open: d.open, left: r.left, right: r.right, width: r.width, height: r.height,
           vw: document.documentElement.clientWidth, vh: document.documentElement.clientHeight,
           panel: document.getElementById('wizard').getBoundingClientRect().height,
           active: document.activeElement ? document.activeElement.id : null,
           inside: d.contains(document.activeElement),
           title: document.getElementById('screen-help-title').textContent,
           open_flag: null };
}"""


@pytest.fixture
def help_server():
    with FakeFrontServer(DIST, printer=True) as server:
        yield server


def visible_icons(w):
    """The help icons a user can see and press: laid out, and on top at their centre (advanced
    settings and the configuration area cover the header's)."""
    return w.page.evaluate("""() => ['screen-help-open', 'adv-screen-help-open', 'cfg-screen-help-open'].filter((id) => {
        const b = document.getElementById(id);
        if (b.offsetParent === null) return false;
        const r = b.getBoundingClientRect();
        const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
        return top !== null && b.contains(top);
    })""")


def check_place(w, surface, width):
    icon, row = SURFACES[surface]
    got = w.page.evaluate(PLACE, [icon, row])
    assert got["visible"], (surface, width)
    assert got["withIcon"] == got["without"], f"{surface} at {width} px: the line's height changed with the icon"
    assert got["glyph"] == 20, (surface, width)
    assert got["target"] == "32px", (surface, width)
    assert got["afterBrand"] and got["centred"], (surface, width, got)
    assert got["beforePstat"] in (True, None), (surface, width, got)
    assert no_sideways_scroll(w.page) == [], (surface, width)
    assert len(visible_icons(w)) == 1, f"{surface} at {width} px: exactly one help icon visible"


def check_dialog_width(w, width):
    d = w.page.evaluate(DIALOG)
    assert d["open"], width
    if width < 480:
        assert (d["left"], d["width"]) == (0, d["vw"]), f"covers the panel at {width} px: {d}"
    else:
        want = min(800, max(420, d["vw"] * 2 / 3))
        assert abs(d["width"] - want) < 1, f"two thirds of the panel, 420 to 800 px, at {width} px: {d}"
        assert abs(d["right"] - d["vw"]) < 0.5, f"at the right edge at {width} px: {d}"
    assert abs(d["height"] - d["panel"]) < 0.5, f"the panel's height at {width} px: {d}"
    return d


def tab_stays_inside(w, presses=6):
    for _ in range(presses):
        w.page.keyboard.press("Tab")
        assert w.page.evaluate("document.getElementById('screen-help').contains(document.activeElement)"), "Tab left the dialog"


def store_help_open(w):
    return w.run("return wizard.store.get().screenHelpOpen;")


@pytest.mark.parametrize("width", [320, 480, 640, 1400])
def test_the_help_icon_and_overlay_on_each_surface(page, help_server, width):
    w = Wizard(page, help_server, width)
    w.until("return wizard.store.get().printerStatus !== null && !document.getElementById('pstat').hidden;")

    # ---- the header, on the Parts step: opened by a press, closed by Escape
    check_place(w, "header", width)
    w.page.click("#screen-help-open")
    d = check_dialog_width(w, width)
    assert d["active"] == "screen-help-close"
    assert d["title"] == w.run("return (await import(arg)).SCREEN_HELP_TEXTS['step-parts'].title;", help_texts_module(w))
    assert store_help_open(w) is True
    link = w.page.locator("#screen-help-foot a")
    assert link.get_attribute("target") == "_blank"
    assert link.get_attribute("rel") == "noopener"
    assert link.get_attribute("referrerpolicy") == "no-referrer"
    assert link.get_attribute("href").startswith("/docs/parts-step?from=help")
    tab_stays_inside(w)
    w.page.keyboard.press("Escape")
    w.until("return !document.getElementById('screen-help').open;")
    assert w.page.evaluate("document.activeElement.id") == "screen-help-open"
    assert store_help_open(w) is False

    # ---- advanced settings: opened by Enter, closed by ×
    w.set({"step": "settings", "advanced": True})
    w.until("return document.getElementById('adv-screen-help-open').offsetParent !== null;")
    check_place(w, "advanced", width)
    w.page.focus("#adv-screen-help-open")
    w.page.keyboard.press("Enter")
    d = check_dialog_width(w, width)
    assert d["active"] == "screen-help-close"
    w.page.click("#screen-help-close")
    w.until("return !document.getElementById('screen-help').open;")
    assert w.page.evaluate("document.activeElement.id") == "adv-screen-help-open"
    w.set({"advanced": False})

    # ---- the configuration area, on Printers: the Printers list's help text; closed by the
    # backdrop where there is one (from 480 px), else by ×
    w.open_configuration()
    w.until("return document.getElementById('cfg-screen-help-open').offsetParent !== null;")
    check_place(w, "config", width)
    w.page.click("#cfg-screen-help-open")
    d = check_dialog_width(w, width)
    expected = w.run("return (await import(arg)).SCREEN_HELP_TEXTS['config-printers'].title;", help_texts_module(w))
    assert d["title"] == expected
    tab_stays_inside(w, 3)
    if width >= 480:
        w.page.mouse.click(10, d["vh"] / 2)
    else:
        w.page.click("#screen-help-close")
    w.until("return !document.getElementById('screen-help').open;")
    assert w.page.evaluate("document.activeElement.id") == "cfg-screen-help-open"
    assert store_help_open(w) is False
    assert w.problems == []


def help_texts_module(w):
    """The built address of the help texts' module, which the build names by its hash."""
    (path,) = (DIST / "assets").glob("screen-help-texts.*.js")
    return f"/assets/{path.name}"
