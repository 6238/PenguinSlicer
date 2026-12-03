#!/usr/bin/env python3
"""Pictures of the screens the final review's round 2 for the wizard changed, at 320 and 680 px:
a plate still waiting when the slice service was asked to stop, submitted again while it stops
(the card says the slicer is restarting, without the line that the slice began again); a slice
that had begun, ended the same way (the card with that line, unchanged); and the Layout step after
one of two too-close parts was removed on the Parts step (one instance, green, Next free). The
built page (wizard/dist/, served by the fake front server), whole panel, written to
docs/orchestration/phase-2-feedback/look/wizard-r2/ with an index.html that shows each state at
both widths. The README.md beside them, written by hand, says what each shows.

Not a test: a person looks at them. Each step waits on an event, never on a duration.

Usage: make -C wizard look-wizard-r2 (builds first).
"""
import html
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WIZARD = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WIZARD))

from tests_browser.conftest import DIST, Wizard  # noqa: E402
from tests_browser.fake_front_server import FakeFrontServer, error_report, progress_event, stream, version_event  # noqa: E402
from tests_browser.test_layout_step import PARTS  # noqa: E402

OUT = WIZARD.parent / "docs" / "orchestration" / "phase-2-feedback" / "look" / "wizard-r2"
WIDTHS = [320, 680]
HEIGHT = 760
JOB = "3f9a1c2b"
EVENTS = f"/api/slices/{JOB}/events"
FRAMES = "await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));"
STATES = [
    ("waiting-restarting", "Preview: a plate still waiting when the slice service was asked to stop, submitted again while it stops; the card says the slicer is restarting, and nothing of beginning again"),
    ("began-restarted", "Preview: a slice that had begun, ended the same way and submitted again; the card has the line \"This slice began again from the start.\""),
    ("layout-after-remove", "Layout: one of two too-close parts removed on the Parts step; the one left drawn alone, the status line green, Next free"),
]


def shoot(page, name):
    OUT.mkdir(parents=True, exist_ok=True)
    page.locator("#wizard").screenshot(path=str(OUT / name), animations="disabled")


def part(name):
    return {"name": f"{name.capitalize()}.stl", "mimeType": "application/octet-stream", "buffer": (PARTS / f"{name}.stl").read_bytes()}


def queued(**fields):
    return {"job": JOB, "state": "queued", "stage": "queued", "stage_label": "Waiting for the slicer", "ahead": 1,
            "elapsed_s": 0, "sequence": 2, **fields}


def running(**fields):
    return {"job": JOB, "state": "running", "stage": "generating_infill", "stage_label": "Generating infill",
            "fraction": 0.42, "elapsed_s": 31.5, "expected_s": 75, "sequence": 17, **fields}


def to_preview(browser, server, width):
    page = browser.new_page()
    w = Wizard(page, server, width=width, height=HEIGHT)
    w.run("wizard.store.set({configName: '6238 (Popcorn Penguins)'});")
    w.page.check("#upload-units input[value=mm]")
    w.page.set_input_files("#f-upload", [part("bracket")])
    w.until("return wizard.parts.rows().length === 1 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.layout.model().instances.length === 1 && wizard.layout.model().status.ok;")
    w.run("await wizard.layout.idle();")
    w.page.click("#stepbar li[data-step=preview]")
    return w


def slicing_pictures(browser, server, width):
    v = version_event(server.version)
    stopping = error_report("slice.stopping", message="The slicer is restarting.",
                            remedy="Your plate will be sliced as soon as the slicer is back.", retryable=True)
    # a plate still waiting, ended at the stop, submitted again while the slice service stops
    first = stream(v, progress_event(queued()), hold=True)
    server.script("GET", EVENTS, first)
    w = to_preview(browser, server, width)
    w.until("return wizard.slicing.model().kind === 'card' && wizard.slicing.model().card.stage.startsWith('Waiting for the slicer');")
    server.script("POST", "/api/slices", *[(503, stopping)] * 10)
    server.script("GET", EVENTS, stream(v, progress_event(queued(state="cancelled", cancel_reason="shutdown", ahead=None, sequence=3))))
    first.release()
    w.page.clock.run_for(5_000)
    w.until("return wizard.slicing.model().card.stage.startsWith('The slicer is restarting');")
    w.page.clock.run_for(3_000)
    shoot(w.page, f"{width}-waiting-restarting.png")
    w.page.close()
    server.scripts.pop(("POST", "/api/slices"), None)

    # a slice that had begun, ended the same way and submitted again
    server.script("GET", EVENTS, stream(v, progress_event(running()), progress_event(running(state="cancelled", cancel_reason="shutdown", sequence=18))),
                  stream(v, progress_event(queued(ahead=0, sequence=1)), hold=True))
    w = to_preview(browser, server, width)
    w.until("return wizard.slicing.model().kind === 'card' && wizard.slicing.model().card.conn && wizard.slicing.model().card.conn.kind === 'restart';")
    w.page.clock.run_for(1_000)
    shoot(w.page, f"{width}-began-restarted.png")
    w.page.close()


def layout_picture(browser, server, width):
    page = browser.new_page()
    w = Wizard(page, server, width=width, height=HEIGHT, fake_clock=False)
    w.run("wizard.store.set({configName: '6238 (Popcorn Penguins)'});")
    w.page.check("#upload-units input[value=mm]")
    w.page.set_input_files("#f-upload", [part("spacer"), part("bracket")])
    w.until("return wizard.parts.rows().length === 2 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.layoutStep.view() && wizard.layout.model().instances.length === 2 && wizard.layout.model().instances.every((i) => i.bounds);")
    w.run("await wizard.layout.idle(); wizard.layoutStep.view().topView(); " + FRAMES)
    a, b = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y }));")
    w.run("wizard.layout.place([{ id: arg[0], x: arg[1], y: arg[2] }]); await wizard.layout.endDrag(); await wizard.layout.idle();", [b["id"], a["x"] + 2, a["y"] + 2])
    w.until("return wizard.layout.model().problems.length === 1;")
    w.page.click("#stepbar li[data-step=parts]")
    w.until("return wizard.store.get().step === 'parts';")
    w.page.locator("#parts-list .remove").nth(1).click()
    w.until("return wizard.parts.rows().length === 1;")
    w.run("await wizard.parts.idle(); await wizard.layout.idle();")
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.store.get().step === 'layout' && wizard.layout.model().status.ok;")
    w.run("await wizard.layout.idle(); document.getElementById('wiz-body').scrollTop = 0; wizard.layoutStep.view().invalidate(); " + FRAMES)
    page.mouse.move(1, 1)
    shoot(page, f"{width}-layout-after-remove.png")
    page.close()


def write_index():
    rows = []
    for state, says in STATES:
        cells = "".join(f'<figure><img src="{width}-{state}.png" alt="{width} px"><figcaption>{width} px</figcaption></figure>'
                        for width in WIDTHS if (OUT / f"{width}-{state}.png").exists())
        rows.append(f'<h2>{html.escape(says)}</h2><div class="pair">{cells}</div>')
    (OUT / "index.html").write_text(
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>The final review, round 2: the wizard</title>"
        "<style>body{margin:24px;font:14px/1.45 system-ui,sans-serif;background:#fff;color:#1f2328}"
        ".pair{display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap}figure{margin:0}"
        "img{border:1px solid #d0d7de;display:block}figcaption{color:#5a6570;font-size:12px;margin-top:4px}"
        "h2{font-size:15px;margin:28px 0 8px}</style></head><body>"
        "<h1>The final review, round 2: the wizard's changed screens</h1>"
        "<p>The built page at 320 and 680 px. Made by <code>make -C wizard look-wizard-r2</code>.</p>"
        + "".join(rows) + "</body></html>", encoding="utf-8")


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in WIDTHS:
                with FakeFrontServer(DIST) as server:
                    slicing_pictures(browser, server, width)
                with FakeFrontServer(DIST) as server:
                    layout_picture(browser, server, width)
                print(f"look-wizard-r2: {width} px done")
        finally:
            browser.close()
    write_index()
    print(f"look-wizard-r2: wrote {OUT / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
