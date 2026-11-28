"""One walk by hand as a user, scripted so that it can be seen twice: the servers started as
front/README-details.md "Running phase 2 on one machine" says (by the caller), this drives
Chromium at one width from adding parts to downloading, with a refresh mid-slice and a
quantity changed after slicing, and takes a picture of every step.

usage, from the repository's root, with the two servers running:
    PLAYWRIGHT_BROWSERS_PATH=~/.cache/ms-playwright wizard/.venv/bin/python \
        docs/orchestration/phase-2/look/final/walk.py 320 docs/orchestration/phase-2/look/final \
        http://127.0.0.1:8600
(the browsers' folder is the one `make -C wizard install` filled; it uses the joined suite's
`together/joined/browser.py` to drive the page)
"""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "together"))

from playwright.sync_api import sync_playwright  # noqa: E402

from joined.browser import Wizard  # noqa: E402

PARTS = ROOT / "contracts" / "examples" / "parts" / "real"
SLICE_MS = 180_000


class Front:
    def __init__(self, url):
        self.url = url


def main():
    width = int(sys.argv[1])
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    front = Front(sys.argv[3])
    notes = {"width": width, "steps": []}

    def shot(n, name, what):
        path = out / f"{width}-{n:02d}-{name}.png"
        w.page.screenshot(path=str(path), full_page=True)
        notes["steps"].append({"n": n, "name": name, "file": path.name, "what": what,
                               "at": time.strftime("%H:%M:%S")})
        print(f"{width} {n:02d} {name}: {what}", flush=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(accept_downloads=True)
        w = Wizard(context, front, width=width, height=900)
        w.open()
        shot(1, "parts-empty", "The Parts step, empty, on opening")

        w.add_parts([PARTS / "elevator-block-bottom-inner.stl", PARTS / "pulley-v3.stl"])
        # four blocks, so that the slice lasts long enough to refresh the page in its middle
        qty = w.page.locator("#parts-list .part-qty").nth(0)
        qty.fill("4")
        qty.press("Tab")
        w.until("return wizard.parts.rows()[0].quantity === 4;", what="four blocks")
        shot(2, "parts-listed", "Two real parts added and drawn, four of the block")

        w.next("settings")
        shot(3, "settings", "The Settings step")

        w.next("layout")
        w.layout_settled(5)
        shot(4, "layout", "The Layout step with the five instances placed")

        w.page.click("#btn-next")
        w.until("return wizard.store.get().step === 'preview' && wizard.slicing.model().kind === 'card';",
                what="the slicing card")
        shot(5, "slicing", "The slicing card while the real Orca slices")
        first_slice = w.run("return wizard.slicing.model().report?.job ?? wizard.store.get().slicing?.slice ?? null;")

        # A refresh mid-slice.
        w.page.reload()
        w.wait_opened()
        notes["kind_on_load"] = w.kind()
        w.until("return wizard.store.get().step === 'preview' && wizard.slicing.model().kind !== 'idle';",
                what="the Preview step following the slice again after the refresh")
        kind_after = w.kind()
        notes["kind_after_refresh"] = kind_after
        notes["card_after_refresh"] = w.run("const m = wizard.slicing.model(); return m.card ? {stage: m.card.stage} : null;")
        shot(6, "refreshed-mid-slice", f"After a refresh mid-slice: the Preview step shows {kind_after!r}")

        w.until("const m = wizard.slicing.model(); return (m.kind === 'done' && m.details) "
                "|| ['failed', 'busy', 'expired'].includes(m.kind);", what="the real Orca's slice",
                backstop_ms=SLICE_MS)
        details = w.sliced()
        notes["first"] = {"file": details["file"], "size_bytes": details["size_bytes"],
                          "instances": details["summary"]["instances"], "submissions_seen": first_slice}
        readout = w.layer_preview_drawn()
        notes["first"]["readout"] = readout
        shot(7, "result", f"The result with the layer preview drawn: {readout}")

        w.next("send")
        shot(8, "send", "The Send step with Download")
        download, body = w.download()
        notes["first"]["downloaded"] = {"name": download.suggested_filename, "bytes": len(body)}
        w.page.wait_for_selector("#notices .notice .n-what")
        notes["first"]["notice"] = w.page.locator("#notices .notice .n-what").all_inner_texts()
        shot(9, "downloaded", f"After Download: {download.suggested_filename}, {len(body):,} bytes")

        # A quantity changed after slicing.
        w.go("parts")
        qty = w.page.locator("#parts-list .part-qty").nth(1)
        qty.fill("2")
        qty.press("Tab")
        w.until("return wizard.parts.rows()[1].quantity === 2 && !wizard.store.get().sliced;",
                what="the quantity 2 and the plate no longer sliced")
        shot(10, "parts-quantity-changed", "Back on Parts, the pulley's quantity raised to 2")

        w.page.click("#stepbar li[data-step=send]")
        why = w.page.locator("#step-why").inner_text()
        step = w.step()
        notes["send_after_change"] = {"why": why, "step": step}
        shot(11, "send-held", f"The Send circle pressed: {why!r}, still on {step}")
        assert step != "send", "the Send step offered the old file"

        w.page.click("#stepbar li[data-step=preview]")
        w.until("return wizard.store.get().step === 'preview';", what="the Preview step")
        w.until("const m = wizard.slicing.model(); return m.kind === 'done' && Boolean(m.details) "
                "&& m.details.slice !== arg;", arg=details["slice"], what="the new slice's result",
                backstop_ms=SLICE_MS)
        again = w.run("return wizard.slicing.model().details;")
        notes["second"] = {"file": again["file"], "size_bytes": again["size_bytes"],
                           "instances": again["summary"]["instances"]}
        readout = w.layer_preview_drawn()
        shot(12, "result-again", f"Sliced again with six instances: {readout}")

        w.next("send")
        shot(13, "send-again", "The Send step for the new slice")
        download, body = w.download()
        notes["second"]["downloaded"] = {"name": download.suggested_filename, "bytes": len(body)}
        w.until("return [...document.querySelectorAll('#notices .notice .n-what')].some((e) => e.innerText.includes('6 instances'));",
                what="the notification of the second download")
        notes["second"]["notice"] = w.page.locator("#notices .notice .n-what").all_inner_texts()
        shot(14, "downloaded-again", f"After Download: {download.suggested_filename}, {len(body):,} bytes")
        notes["problems"] = w.problems
        browser.close()

    (out / f"walk-{width}.json").write_text(json.dumps(notes, indent=2))
    print(json.dumps(notes, indent=2))


if __name__ == "__main__":
    main()
