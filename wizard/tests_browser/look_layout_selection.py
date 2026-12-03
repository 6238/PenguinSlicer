#!/usr/bin/env python3
"""Pictures of the Layout step's selection colour and of a lay carried to every instance of a part
(the owner's review, items 29 and 30), at 320 and 680 px, on real parts from
contracts/examples/parts/real/: one instance selected among instances of four parts; one instance
of each part selected; a selected instance that breaks a rule beside an unselected one that breaks
it too; and the plate before and after a click on a patch that lays every instance of a part on
that face (the pointer on the patch, its line saying so). Written to the folder given as the one
argument, with no index: its README.md says what each shows.

Not a test: a person looks at the pictures. Each step waits on an event, never on a duration.

Usage: python tests_browser/look_layout_selection.py <folder> (after make -C wizard build).
"""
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
PARTS = [("outer-clamp.stl", 3), ("inner-spacer.stl", 3), ("elevator-block-carriage.stl", 2), ("clamp-plate-inner.stl", 2)]


def settle(w):
    w.until("return (async () => { await wizard.layout.idle(); return true; })();")
    w.run(f"await wizard.layout.idle(); wizard.layoutStep.view().invalidate(); {FRAMES} {FRAMES}")


def shoot(page, out, name):
    page.locator("#wizard").screenshot(path=str(out / name), animations="disabled")


def open_layout(browser, server, width):
    page = browser.new_page()
    w = Wizard(page, server, width=width, height=HEIGHT, fake_clock=False)
    w.page.check("#upload-units input[value=mm]")
    w.page.set_input_files("#f-upload", [{"name": f, "mimeType": "application/octet-stream", "buffer": (REAL / f).read_bytes()} for f, _ in PARTS])
    w.until(f"return wizard.parts.rows().length === {len(PARTS)} && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    for n, (_, quantity) in enumerate(PARTS):
        w.run("wizard.parts.setQuantity(wizard.parts.rows()[arg[0]].key, arg[1]);", [n, quantity])
    w.page.click("#stepbar li[data-step=layout]")
    total = sum(q for _, q in PARTS)
    w.until(f"return wizard.layoutStep.view() && wizard.layout.model().instances.length === {total} && wizard.layout.model().instances.every((i) => i.bounds);")
    settle(w)
    w.run(f"wizard.layoutStep.view().zoomToInstances(); {FRAMES}")
    settle(w)
    return w


def ids_of_part(w, n):
    return w.run("const key = wizard.parts.rows()[arg].key; return wizard.layout.model().instances.filter((i) => i.part === key).map((i) => i.id);", n)


def pictures(browser, server, width, out):
    w = open_layout(browser, server, width)
    p = w.page
    # one instance selected among instances of four parts
    first = ids_of_part(w, 0)
    w.run("wizard.layout.select(arg, 'only');", first[0])
    w.until("return wizard.layoutStep.view().patchesInSight().length > 0;")
    settle(w)
    shoot(p, out, f"{width}-one-selected.png")
    # one instance of each part selected: no patches, every one the same blue
    several = [ids_of_part(w, n)[0] for n in range(len(PARTS))]
    w.run("wizard.layout.select(arg, 'set');", several)
    settle(w)
    shoot(p, out, f"{width}-several-selected.png")
    # a selected instance breaking a rule, 2 mm from an unselected one breaking it too
    a, b = ids_of_part(w, 0)[:2]
    one = w.run("return wizard.layout.model().instances.find((i) => i.id === arg);", a)
    two = w.run("return wizard.layout.model().instances.find((i) => i.id === arg);", b)
    x = one["bounds"][2] + 2 + (two["bounds"][2] - two["bounds"][0]) / 2
    w.run("wizard.layout.place([{ id: arg[0], x: arg[1], y: arg[2] }]); await wizard.layout.endDrag();", [b, x, one["y"]])
    settle(w)
    w.run("wizard.layout.select(arg, 'only');", b)
    w.until("return !wizard.layout.model().status.ok && wizard.layoutStep.view().patchesInSight().length > 0;")
    settle(w)
    shoot(p, out, f"{width}-selected-breaks-rule.png")
    w.page.click("#layout-errors .msg.error .acts .btn")      # Arrange, before the next pictures
    settle(w)
    # a lay carried to every instance of a part: before, the pointer on the patch that stands the
    # part tallest; after the click, every instance of the part stood on that face where it stood
    carriages = ids_of_part(w, 2)
    w.run(f"wizard.layoutStep.view().viewPlate(); {FRAMES}")
    w.run("wizard.layout.select(arg, 'only');", carriages[0])
    w.until("return wizard.layoutStep.view().patchesInSight().some((q) => q.pickable);")
    settle(w)
    patch = w.run("return wizard.layoutStep.view().patchesInSight().filter((q) => q.pickable).sort((m, n) => n.height - m.height)[0];")
    p.mouse.move(patch["x"], patch["y"])
    w.until("return wizard.layoutStep.view().pointerLine().startsWith('Lay both');")
    w.run(FRAMES)
    shoot(p, out, f"{width}-lay-all-before.png")
    p.mouse.click(patch["x"], patch["y"])
    settle(w)
    p.mouse.move(5, 5)
    settle(w)
    shoot(p, out, f"{width}-lay-all-after.png")
    p.close()


def main():
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright, FakeFrontServer(DIST) as server:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in WIDTHS:
                pictures(browser, server, width, out)
                print(f"look-layout-selection: {width} px done")
        finally:
            browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
