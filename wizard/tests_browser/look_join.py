#!/usr/bin/env python3
"""Pictures of the one screen the joining of the owner's phase 2 review changed in the wizard,
at 320 and 680 px: the Layout step while a spacer is dragged, still held, onto its neighbour,
the status line above the view turned red in its place naming the pair, and both instances red
in the view (feedback items 2 and 13 together); then the same plate after the release, the view
where it was and the red message under it. Written to the folder given as the one argument; its README.md says what each
shows.

Not a test: a person looks at the pictures. Each step waits on an event, never on a duration.

Usage: python tests_browser/look_join.py <folder> (after make -C wizard build).
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WIZARD = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WIZARD))

from tests_browser.conftest import DIST  # noqa: E402
from tests_browser.fake_front_server import FakeFrontServer  # noqa: E402
from tests_browser.look_layout_nesting import FRAMES, open_layout, settle, shoot  # noqa: E402

WIDTHS = [320, 680]


def pictures(browser, server, width, out):
    w = open_layout(browser, server, width, [("spacer.stl", 2)])
    w.run(f"wizard.layoutStep.view().topView(); {FRAMES}")
    settle(w)
    a, b = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y }));")
    there = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [b["x"], b["y"]])
    onto = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [a["x"] + 10, a["y"]])
    p = w.page
    p.mouse.move(there["x"], there["y"])
    p.mouse.down()
    for k in range(1, 9):
        p.mouse.move(there["x"] + (onto["x"] - there["x"]) * k / 8, there["y"] + (onto["y"] - there["y"]) * k / 8)
    w.until("return !wizard.layout.model().status.ok;")
    w.run(f"{FRAMES} {FRAMES}")
    shoot(p, out, f"{width}-drag-held-red.png")
    p.mouse.up()
    settle(w)
    shoot(p, out, f"{width}-drag-released.png")
    p.close()


def main():
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright, FakeFrontServer(DIST) as server:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in WIDTHS:
                pictures(browser, server, width, out)
                print(f"look-join: {width} px done")
        finally:
            browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
