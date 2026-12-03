#!/usr/bin/env python3
"""Pictures of the Layout step's rotation handle and its live red (the owner's review feedback,
items 11 and 13), at 320 and 680 px, on real parts from contracts/examples/parts/real/, seen from
above: one instance selected before a turn, during it (the pointer held on the handle) and after
it; three instances selected before, during and after a turn of the group; and an instance held
mid-drag against another, red with the status line above the view naming them. Written to the folder given as the
one argument, with no index: its README.md says what each shows.

Not a test: a person looks at the pictures. Each step waits on an event, never on a duration.

Usage: python tests_browser/look_layout_turning.py <folder> (after make -C wizard build).
"""
import math
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WIZARD = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WIZARD))

from tests_browser.conftest import DIST, Wizard  # noqa: E402
from tests_browser.fake_front_server import FakeFrontServer  # noqa: E402

REAL = WIZARD.parent / "contracts" / "examples" / "parts" / "real"
WIDTHS = [320, 680]
HEIGHT = 900
FRAMES = "await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));"


def settle(w):
    w.until("return (async () => { await wizard.layout.idle(); return true; })();")
    w.run(f"await wizard.layout.idle(); wizard.layoutStep.view().invalidate(); {FRAMES} {FRAMES}")


def shoot(page, out, name):
    page.locator("#wizard").screenshot(path=str(out / name), animations="disabled")


def open_layout(browser, server, width, file, quantity):
    page = browser.new_page()
    w = Wizard(page, server, width=width, height=HEIGHT, fake_clock=False)
    w.page.check("#upload-units input[value=mm]")
    w.page.set_input_files("#f-upload", [{"name": file, "mimeType": "application/octet-stream", "buffer": (REAL / file).read_bytes()}])
    w.until("return wizard.parts.rows().length === 1 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    w.run("wizard.parts.setQuantity(wizard.parts.rows()[0].key, arg);", quantity)
    w.page.click("#stepbar li[data-step=layout]")
    w.until(f"return wizard.layoutStep.view() && wizard.layout.model().instances.length === {quantity} && wizard.layout.model().instances.every((i) => i.bounds);")
    settle(w)
    w.run(f"wizard.layoutStep.view().topView(); {FRAMES}")
    return w


def turn(w, out, prefix, degrees, steps=8):
    """Before, during (held) and after a turn of the selection by its handle."""
    p = w.page
    settle(w)
    h = w.run("return wizard.layoutStep.view().handleOnPlate();")
    at = w.run("return wizard.layoutStep.view().handleAt();")
    p.mouse.move(at["x"], at["y"])
    w.run(FRAMES)
    shoot(p, out, f"{prefix}-before.png")
    px, py = h["pivot"]
    r = math.hypot(h["x"] - px, h["y"] - py)
    p.mouse.down()
    pressed = w.run("return wizard.layoutStep.view().pageToPlate(arg[0], arg[1]);", [at["x"], at["y"]])
    a0 = math.atan2(pressed[1] - py, pressed[0] - px)
    for k in range(1, steps + 1):
        ang = a0 + math.radians(degrees * k / steps)
        to = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [px + r * math.cos(ang), py + r * math.sin(ang)])
        p.mouse.move(to["x"], to["y"])
        w.run(FRAMES)
        if k == steps // 2:
            shoot(p, out, f"{prefix}-during.png")
    p.mouse.up()
    settle(w)
    shoot(p, out, f"{prefix}-after.png")


def pictures(browser, server, width, out):
    # one instance of a part with no symmetry
    w = open_layout(browser, server, width, "elevator-block-carriage.stl", 1)
    w.run("wizard.layout.select(wizard.layout.model().instances[0].id, 'only');")
    w.until("return wizard.layoutStep.view().handleOnPlate() !== null;")
    turn(w, out, f"{width}-turn-one", 60)
    w.page.close()
    # three instances turned about their group's centre
    w = open_layout(browser, server, width, "outer-clamp.stl", 3)
    w.run("wizard.layout.selectAll();")
    w.until("return wizard.layoutStep.view().handleOnPlate() !== null;")
    turn(w, out, f"{width}-turn-group", 45)
    w.page.close()
    # an instance held mid-drag against another: red, the status line above the view naming them
    w = open_layout(browser, server, width, "inner-spacer.stl", 2)
    a, b = w.run("return wizard.layout.model().instances.map((i) => ({ x: i.x, y: i.y }));")
    there = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [b["x"], b["y"]])
    onto = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [a["x"] + 8, a["y"]])
    p = w.page
    p.mouse.move(there["x"], there["y"])
    p.mouse.down()
    for k in range(1, 9):
        p.mouse.move(there["x"] + (onto["x"] - there["x"]) * k / 8, there["y"] + (onto["y"] - there["y"]) * k / 8)
    w.until("return !wizard.layout.model().status.ok;")
    w.run(FRAMES)
    shoot(p, out, f"{width}-drag-red-during.png")
    for k in range(7, -1, -1):
        p.mouse.move(there["x"] + (onto["x"] - there["x"]) * k / 8, there["y"] + (onto["y"] - there["y"]) * k / 8)
    w.until("return wizard.layout.model().status.ok;")
    w.run(FRAMES)
    shoot(p, out, f"{width}-drag-red-back.png")
    p.mouse.up()
    p.close()


def main():
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright, FakeFrontServer(DIST) as server:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in WIDTHS:
                pictures(browser, server, width, out)
                print(f"look-layout-turning: {width} px done")
        finally:
            browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
