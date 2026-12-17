#!/usr/bin/env python3
"""The look of the configuration area beside the mockup "before other Onshape groups": a picture of
each configuration screen of the built page (wizard/dist/, served by the fake front server) at 320
and 640 px, written to docs/orchestration/before-other-teams/look/configuration/ with index.html,
which shows each beside the mockup's own picture of that screen
(docs/mockups/before-other-groups/screens/<setup>-<screen>-<width>.png), where the mockup has one.

The screens come from lists, one file for each unit that adds screens: every module
`look_configuration_<unit>.py` beside this one holds `SCREENS`, each (name, the mockup's picture's
name or None, what it shows, reach), `reach(w, width)` bringing the Wizard `w` to the screen. A unit
adds its screens in a file of its own, never in another unit's.

Not a test: a person looks at the pairs, and nothing passes or fails. Each step waits on an event,
never on a duration.

Usage: make -C wizard look-configuration (builds first).
"""
import html
import importlib
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WIZARD = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WIZARD))

from tests_browser.conftest import DIST, Wizard  # noqa: E402
from tests_browser.fake_front_server import FakeFrontServer  # noqa: E402

ROOT = WIZARD.parent
OUT = ROOT / "docs" / "orchestration" / "before-other-teams" / "look" / "configuration"
MOCKUP = ROOT / "docs" / "mockups" / "before-other-groups" / "screens"
WIDTHS = [320, 640]
HEIGHT = 720


def screen_lists():
    """Every unit's list, in the order of the units' names."""
    lists = []
    for path in sorted(Path(__file__).resolve().parent.glob("look_configuration_*.py")):
        module = importlib.import_module(f"tests_browser.{path.stem}")
        lists.append((path.stem.removeprefix("look_configuration_"), module.SCREENS))
    return lists


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            for unit, screens in screen_lists():
                for name, mockup, what, reach in screens:
                    for width in WIDTHS:
                        # a front server of now, with the printer's requests: a printer's screen
                        # shows its three values
                        with FakeFrontServer(DIST, printer=True) as server:
                            context = browser.new_context()
                            page = context.new_page()
                            page.set_default_timeout(60_000)    # a hang guard on each wait for an event
                            w = Wizard(page, server, width, HEIGHT)
                            reach(w, width)
                            picture = f"{name}-{width}.png"
                            page.screenshot(path=str(OUT / picture), clip={"x": 0, "y": 0, "width": width, "height": HEIGHT})
                            context.close()
                        theirs = MOCKUP / f"{mockup}-{width}.png" if mockup else None
                        rows.append((unit, name, what, width, picture, theirs if theirs and theirs.exists() else None))
        finally:
            browser.close()
    write_index(rows)
    print(f"look-configuration: wrote {len(rows)} pictures and index.html to {OUT}")


def write_index(rows):
    cells = []
    for unit, name, what, width, picture, theirs in rows:
        mockup = (f'<img src="{html.escape(str(Path("../../../../mockups/before-other-groups/screens") / theirs.name))}" alt="the mockup">'
                  if theirs else "<p>The mockup draws no picture of this screen.</p>")
        cells.append(f"<section><h2>{html.escape(name)} at {width} px ({html.escape(unit)})</h2><p>{html.escape(what)}</p>"
                     f'<div class="pair"><figure><img src="{html.escape(picture)}" alt="the built page"><figcaption>Built</figcaption></figure>'
                     f"<figure>{mockup}<figcaption>Mockup</figcaption></figure></div></section>")
    page = ("<!doctype html><meta charset=utf-8><title>The configuration area beside the mockup</title>"
            "<style>body{font:14px system-ui;margin:16px} .pair{display:flex;gap:16px;align-items:flex-start} "
            "img{border:1px solid #ccc} figure{margin:0}</style>"
            "<h1>The configuration area beside the mockup</h1>" + "".join(cells))
    (OUT / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
