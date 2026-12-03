#!/usr/bin/env python3
"""Pictures of the Layout step with parts nested by hand (the owner's review feedback, item 14),
at 320 and 680 px, seen from above, on the contract's parts (contracts/examples/parts/): four
L-shaped corners nested in a row, 5.5 mm apart between what is printed, passing; the same row with
one pair 4 mm apart, red and named with its distance; a spacer standing in a ring's hole, passing;
and the four corners after Arrange, which packs convex outlines and so does not nest them.
Written to the folder given as the one argument, with no index: its README.md says what each
shows.

Not a test: a person looks at the pictures. Each step waits on an event, never on a duration.

Usage: python tests_browser/look_layout_nesting.py <folder> (after make -C wizard build).
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WIZARD = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WIZARD))

from tests_browser.conftest import DIST, Wizard  # noqa: E402
from tests_browser.fake_front_server import FakeFrontServer  # noqa: E402

PARTS = WIZARD.parent / "contracts" / "examples" / "parts"
WIDTHS = [320, 680]
HEIGHT = 900
FRAMES = "await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));"


def settle(w):
    w.until("return (async () => { await wizard.layout.idle(); return true; })();")
    w.run(f"await wizard.layout.idle(); wizard.layoutStep.view().invalidate(); {FRAMES} {FRAMES}")


def shoot(page, out, name):
    page.locator("#wizard").screenshot(path=str(out / name), animations="disabled")


def open_layout(browser, server, width, files):
    """`files` is [(file, quantity)] of the contract's parts."""
    page = browser.new_page()
    w = Wizard(page, server, width=width, height=HEIGHT, fake_clock=False)
    w.page.check("#upload-units input[value=mm]")
    w.page.set_input_files("#f-upload", [{"name": f.capitalize(), "mimeType": "application/octet-stream", "buffer": (PARTS / f).read_bytes()} for f, _ in files])
    w.until(f"return wizard.parts.rows().length === {len(files)} && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    for n, (_, quantity) in enumerate(files):
        w.run("wizard.parts.setQuantity(wizard.parts.rows()[arg[0]].key, arg[1]);", [n, quantity])
    total = sum(q for _, q in files)
    w.page.click("#stepbar li[data-step=layout]")
    w.until(f"return wizard.layoutStep.view() && wizard.layout.model().instances.length === {total} && wizard.layout.model().instances.every((i) => i.bounds);")
    settle(w)
    return w


def nest(w, places):
    ids = w.run("return wizard.layout.model().instances.map((i) => i.id);")
    w.run("wizard.layout.place(arg); await wizard.layout.endDrag();", [{"id": i, "x": x, "y": y} for i, (x, y) in zip(ids, places)])
    settle(w)
    w.run(f"wizard.layoutStep.view().topView(); {FRAMES}")
    settle(w)


def pictures(browser, server, width, out):
    w = open_layout(browser, server, width, [("corner.stl", 4)])
    nest(w, [(120 + 15.5 * k, 110 + 15.5 * k) for k in range(4)])
    shoot(w.page, out, f"{width}-nested-row-pass.png")
    nest(w, [(120, 110), (135.5, 125.5), (149.5, 139.5), (165, 155)])
    shoot(w.page, out, f"{width}-nested-pair-too-close.png")
    w.page.click("#layout-errors .msg.error .acts .btn")
    settle(w)
    w.run(f"wizard.layoutStep.view().topView(); {FRAMES}")
    settle(w)
    shoot(w.page, out, f"{width}-arranged-corners.png")
    w.page.close()
    w = open_layout(browser, server, width, [("ring.stl", 1), ("spacer.stl", 1)])
    nest(w, [(170, 160), (170, 160)])
    shoot(w.page, out, f"{width}-ring-pass.png")
    w.page.close()


def main():
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright, FakeFrontServer(DIST) as server:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in WIDTHS:
                pictures(browser, server, width, out)
                print(f"look-layout-nesting: {width} px done")
        finally:
            browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
