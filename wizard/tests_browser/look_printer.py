#!/usr/bin/env python3
"""The look of the printer-status icon and the printer details beside the mockup's: pictures of
the mockup (docs/mockups/print-wizard, version 8, standalone, its Printer menu set to each of its
eight states) and of the built page (wizard/dist/, served by the fake front server answering the
printer's requests, set to the same states with the mockup's names and words) at 320, 480, 520 and
680 px, the header with the icon and the header with the details open, written in pairs to
docs/orchestration/printer/look/wizard-p1-fake-following-icon/ with index.html, which shows each
pair side by side, and the states the mockup never drew, the built page's alone. It also writes
the height of the header of each, header.json, so that a person sees whether the header with its
icon is now as tall as the mockup's.

Not a test: a person looks at the pairs. Each step waits on an event (an element appearing, a
word on the icon), never on a duration.

Usage: make -C wizard look-printer (builds first).
"""
import copy
import datetime
import html
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WIZARD = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WIZARD))

from tests_browser.conftest import DIST, START, main_module  # noqa: E402
from tests_browser.fake_front_server import EXAMPLES, FakeFrontServer  # noqa: E402

MOCKUP = (WIZARD.parent / "docs" / "mockups" / "print-wizard" / "index.html").as_uri()
OUT = WIZARD.parent / "docs" / "orchestration" / "printer" / "look" / "wizard-p1-fake-following-icon"
WIDTHS = [320, 480, 520, 680]
HEIGHT = 760
PAD = 6
OTHER = "Alex Chen"          # the mockup's other user (its ME is Sam Rivera)
MOCKUP_STATES = [
    ("idle", "Free, nothing printed lately"),
    ("other_sending", "Another user sending"),
    ("other_printing", "Another user printing"),
    ("other_waiting", "Another user's print waiting for a person (the front door open)"),
    ("finished", "Free, another user's print finished 25 minutes ago"),
    ("failed", "The last print failed"),
    ("offline", "Not heard from (offline)"),
    ("unpaired", "No printer paired"),
]
BUILT_ONLY = [
    ("paired", "Just paired: not heard from yet, the connector not finished pairing"),
    ("not-heard-from", "Not heard from yet (after a restart of the front server)"),
    ("heating", "Preparing (the mockup's Heating), the user's own print"),
    ("at-the-printer", "A print started at the printer's own screen"),
    ("gone-quiet", "Offline, with the user's followed print gone quiet"),
    ("offline-at-least", "Offline since before a restart of the front server: at least"),
    ("unreachable", "The connector cannot reach the printer"),
    ("not-understood", "A state not understood"),
    ("not-followed", "Offline, after the user stopped following a print"),
    ("outdated", "Free, with the connector out of date"),
    # the last print's ending (the design of Mon 2026-12-07), each with an id of its own, so that
    # one seen while its details are open leaves the next one's badge
    ("ending-finished-yours", "Free, news: the user's own print finished (the green tick)"),
    ("ending-stopped", "Free, news: a print stopped from the page (the grey square)"),
    ("ending-at-printer", "Free, news: a print started on the printer's screen failed"),
    ("ending-past", "Free, an ending past the news window: one grey line"),
    ("ending-span", "Free, an ending told as a span"),
    ("ending-printer-word", "Free, the printer's word alone"),
    ("ending-not-followed", "Free, after PenguinSlicer stopped following a print"),
    ("notice", "Free, with a printer notice (amber), Send on"),
]
#: The examples of the last print's ending, and the id each is given here.
ENDING_STATES = {
    "ending-finished-yours": ("printer-free-news-finished-yours.json", "j0000a001"),
    "ending-stopped": ("printer-free-stopped-from-page.json", "j0000a002"),
    "ending-at-printer": ("printer-free-at-printer-news.json", "e0000000000000a03"),
    "ending-past": ("printer-free-news-failed.json", "j0000a004"),
    "ending-span": ("printer-free-span.json", None),
    "ending-printer-word": ("printer-free-printer-word.json", None),
    "ending-not-followed": ("printer-free-not-followed.json", None),
    "notice": ("printer-free-notice.json", None),
}
#: Past the news window of 12 hours: 13 hours old.
PAST_WINDOW_S = 13 * 3600


def example(name):
    return json.loads((EXAMPLES / "wizard-front" / name).read_text(encoding="utf-8"))


def clip(page, *selectors):
    boxes = [page.locator(s).first.bounding_box() for s in selectors]
    boxes = [b for b in boxes if b]
    panel = page.locator("#wizard").bounding_box()
    left = max(panel["x"], min(b["x"] for b in boxes) - PAD)
    top = max(panel["y"], min(b["y"] for b in boxes) - PAD)
    right = min(panel["x"] + panel["width"], max(b["x"] + b["width"] for b in boxes) + PAD)
    bottom = min(panel["y"] + panel["height"], max(b["y"] + b["height"] for b in boxes) + PAD)
    return {"x": left, "y": top, "width": right - left, "height": bottom - top}


def shoot(page, name, *selectors):
    OUT.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(OUT / name), clip=clip(page, *selectors))


def header_height(page):
    return page.evaluate("document.getElementById('wiz-header').getBoundingClientRect().height")


# ---- the mockup

def mockup_pictures(browser, width):
    """Each state's pictures, and its details' figures for the built page to show alike."""
    page = browser.new_page(viewport={"width": max(1200, width + 700), "height": HEIGHT + 200})
    page.goto(MOCKUP)
    page.wait_for_selector("#stepbar li.active")
    page.select_option("#sc-context", "standalone")
    page.wait_for_selector("#sa-slot #wizard")
    page.evaluate("w => { document.documentElement.style.setProperty('--panel-width', w + 'px'); window.Wizard.resize(); }", width)
    page.wait_for_function("w => document.getElementById('wizard').getBoundingClientRect().width === w", arg=width)
    words = {"header": header_height(page)}
    for kind, _ in MOCKUP_STATES:
        page.select_option("#sc-printer", kind)
        page.wait_for_function("() => document.querySelector('#pstat .ptext').textContent.trim() !== ''")
        shoot(page, f"{width}-{kind}-icon-mockup.png", "#wiz-header")
        page.click("#pstat")
        page.wait_for_selector("#pstat-pop:not([hidden])")
        shoot(page, f"{width}-{kind}-details-mockup.png", "#wiz-header", "#pstat-pop")
        words[kind] = {
            "icon": page.inner_text("#pstat .ptext"),
            "grid": dict(zip(page.locator("#pstat-pop dt").all_inner_texts(), page.locator("#pstat-pop dd").all_inner_texts())),
            "notes": page.locator("#pstat-pop .pp-note").all_inner_texts(),
        }
        page.click("#pstat")
        page.wait_for_selector("#pstat-pop", state="hidden")
    page.close()
    return words


# ---- the built page

def minutes_of(text):
    m = re.match(r"(?:(\d+) h )?(\d+) min", text or "")
    return int(m.group(1) or 0) * 60 + int(m.group(2)) if m else None


def percent_of(text):
    m = re.search(r"(\d+)%", text or "")
    return int(m.group(1)) if m else None


def other_current(**fields):
    current = copy.deepcopy(example("printer-printing-yours.json")["printer"]["current"])
    current.update({"sender": {"name": OTHER, "you": False}, "delivery": None, "total_layers": 96, **fields})
    return current


def body_of(kind, words, now):
    """The printer object of each state, with the mockup's names and figures."""
    free = example("printer-free.json")
    grid = words.get(kind, {}).get("grid", {})
    ago = lambda minutes: (now - datetime.timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")
    if kind == "idle":
        free["printer"]["last_print"] = None
        return free
    if kind == "finished":
        free["printer"]["last_print"].update({"sender": {"name": OTHER, "you": False}, "ended_at": ago(25),
                                              "description": "8 instances of Gusset Plate"})
        return free
    if kind == "other_sending":
        body = example("printer-printing-yours.json")
        body["printer"].update({"state": "sending", "last_print": None, "current": other_current(
            percent=None, layer=None, total_layers=None, remaining_min=None)})
        return body
    if kind == "other_printing":
        body = example("printer-printing-yours.json")
        body["printer"].update({"state": "printing", "last_print": None, "current": other_current(
            percent=percent_of(grid.get("Done")), layer=58, remaining_min=minutes_of(grid.get("Time left")))})
        return body
    if kind == "other_waiting":
        body = example("printer-waiting-for-person.json")
        note = (words[kind]["notes"] or ["Front door open. Close the front door, then resume the print on the printer’s screen."])[-1]
        label, _, todo = note.partition(". ")
        body["printer"]["current"].update(other_current(percent=percent_of(grid.get("Done")), waiting_label=label, at_the_printer=todo,
                                                        remaining_min=None))
        return body
    if kind == "failed":
        body = example("printer-free-news-failed.json")
        stopped = grid.get("Stopped", "")
        layer = re.search(r"layer (\d+) of (\d+)", stopped)
        body["printer"]["last_print"].update({"sender": {"name": OTHER, "you": False}, "ended_at": ago(12),
                                              "layer": int(layer.group(1)) if layer else 19, "total_layers": int(layer.group(2)) if layer else 96})
        return body
    if kind == "offline":
        body = example("printer-gone-quiet.json")
        body["printer"].update({"current": None, "silent_for_s": 420})
        return body
    if kind == "unpaired":
        return example("printer-no-printer.json")
    if kind == "paired":
        return example("printer-paired.json")
    if kind == "not-heard-from":
        body = example("printer-printing-yours.json")
        body["printer"].update({"state": "not_heard_from", "last_print": None, "connector": None})
        body["printer"]["current"].update({"percent": None, "layer": None, "total_layers": None, "remaining_min": None})
        return body
    if kind == "heating":
        body = example("printer-printing-yours.json")
        body["printer"].update({"state": "preparing", "last_print": None})
        body["printer"]["current"].update({"percent": 0, "layer": 0, "remaining_min": 60})
        return body
    if kind == "at-the-printer":
        return example("printer-busy-at-the-printer.json")
    if kind == "gone-quiet":
        return example("printer-gone-quiet.json")
    if kind == "offline-at-least":
        return example("printer-offline-at-least.json")
    if kind in ("unreachable", "not-understood"):
        free["printer"].update({"state": kind.replace("-", "_"), "last_print": None})
        return free
    if kind == "not-followed":
        return example("printer-not-followed.json")
    if kind == "outdated":
        free["printer"]["connector"] = {"version": "1.0.3", "outdated": True}
        return free
    if kind in ENDING_STATES:
        name, ending_id = ENDING_STATES[kind]
        body = example(name)
        ending = body["printer"].get("last_ending")
        if ending_id is not None:
            ending["id"] = ending_id
        if kind == "ending-past":
            ending["ended_age_s"] = PAST_WINDOW_S
        return body
    raise ValueError(kind)


def run(page, body, arg=None):
    return page.evaluate(
        f"async ([url, arg]) => {{ const {{ wizard }} = await import(url); return (async (wizard, arg) => {{ {body} }})(wizard, arg); }}",
        [main_module(), arg])


def wizard_pictures(browser, server, width, words):
    now = START + datetime.timedelta(minutes=10)
    page = browser.new_page(viewport={"width": width, "height": HEIGHT})
    page.clock.install(time=START)
    page.goto(server.url + "app")
    page.wait_for_selector('html[data-opened="true"]', state="attached")
    page.clock.pause_at(now)
    run(page, "wizard.store.set({configName: '6238 (Popcorn Penguins)'});")
    heights = {}
    for kind, _ in MOCKUP_STATES + BUILT_ONLY:
        server.set_printer(body_of(kind, words, now))
        # the status marked as asked for, then asked afresh: the answer replaces the marked one;
        # each state shown as if alone, never after the state "unpaired" (on the paused clock an
        # ending would otherwise belong to the pairing before)
        run(page, "wizard.store.set({printerStatus: {...wizard.store.get().printerStatus, asked: true, unpairedAt: null}}); wizard.printerStatus.refresh();")
        for _ in range(500):
            if run(page, "return !wizard.store.get().printerStatus.asked;"):
                break
        else:
            raise RuntimeError(f"the printer's status never came for {kind}")
        shoot(page, f"{width}-{kind}-icon-wizard.png", "#wiz-header")
        heights[kind] = header_height(page)
        page.click("#pstat")
        page.wait_for_selector("#pstat-pop:not([hidden])")
        shoot(page, f"{width}-{kind}-details-wizard.png", "#wiz-header", "#pstat-pop")
        page.click("#pstat")
        page.wait_for_selector("#pstat-pop", state="hidden")
    page.close()
    return heights


def write_index(heights):
    rows = []
    for width in WIDTHS:
        h = heights[width]
        rows.append(f"<h2>{width} px</h2><p>Header height: the mockup {h['mockup']:.1f} px, the wizard "
                    f"{min(h['wizard'].values()):.1f} to {max(h['wizard'].values()):.1f} px.</p>")
        for kind, says in MOCKUP_STATES + BUILT_ONLY:
            for part, what in (("icon", "the icon"), ("details", "the details open")):
                mock = f"{width}-{kind}-{part}-mockup.png"
                mine = f"{width}-{kind}-{part}-wizard.png"
                left = f'<img src="{mock}" alt="the mockup">' if (OUT / mock).exists() else "<p>The mockup has none.</p>"
                rows.append(f'<h3>{html.escape(says)}: {what}</h3><div class="pair"><figure>{left}<figcaption>Mockup, version 8</figcaption></figure>'
                            f'<figure><img src="{mine}" alt="the wizard"><figcaption>The wizard, as built</figcaption></figure></div>')
    (OUT / "index.html").write_text(
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>The printer-status icon beside the mockup</title>"
        "<style>body{margin:24px;font:14px/1.45 system-ui,sans-serif;background:#fff;color:#1f2328}"
        ".pair{display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap}figure{margin:0}"
        "img{border:1px solid #d0d7de;display:block}figcaption{color:#5a6570;font-size:12px;margin-top:4px}"
        "h3{font-size:14px;margin:24px 0 8px}</style></head><body>"
        "<h1>The printer-status icon and the printer details beside the mockup</h1>"
        "<p>Each pair is the mockup (left) and the built page (right) at the same width, in the same state, "
        "with the mockup's names and figures where the printer's answer can carry them. Made by "
        "<code>make -C wizard look-printer</code>.</p>" + "".join(rows) + "</body></html>",
        encoding="utf-8")
    (OUT / "header.json").write_text(json.dumps(heights, indent=2) + "\n", encoding="utf-8")


def main():
    heights = {}
    with sync_playwright() as playwright, FakeFrontServer(DIST, printer=True) as server:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in WIDTHS:
                words = mockup_pictures(browser, width)
                built = wizard_pictures(browser, server, width, words)
                heights[width] = {"mockup": words["header"], "wizard": built}
                print(f"look-printer: {width} px done; header {words['header']:.1f} px in the mockup, "
                      f"{built['idle']:.1f} px in the wizard")
        finally:
            browser.close()
    write_index(heights)
    print(f"look-printer: wrote {OUT / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
