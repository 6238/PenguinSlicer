"""The closing walk of the printer work, in Chromium, against the five processes started by hand
as the front server's details give them ("With a host, a port and folders of one's own"), with a
picture of the wizard's panel at each step at 320 and at 680 px, for the record of batch
printer-closing-leftovers.

    together/.venv/bin/python together/look_closing_walk.py <front server's address> <pairing code> <folder>
    together/.venv/bin/python together/look_closing_walk.py index <folder>
    together/.venv/bin/python together/look_closing_walk.py last <front server's address> <folder>

From no printer paired: pairing with the connector's code, real parts laid out and sliced (the real
Orca, under the real-Orca lock, by the slice service the front server calls), the plate sent and
followed to a finished print and the last-print note; then a second plate, sent and cancelled
while it uploads; the same plate sent again and the page refreshed during its print; and
unpairing. The pairing code is the one the connector's `pair` showed; the connector's `run` must be
running and the printer must not be paired. The simulated printer must read an upload at a pace
(`--upload-bytes-per-second 40000`) so that Cancel sending meets it on its way, and play its print
slowly enough for the details to be pictured during it (`--step-seconds 15`).

Each step's picture is `<width>-<nn>-<step>-wizard.png`. The page is pictured at 320 px and, the
same moment, at 680 px (the window widened, then narrowed again). It waits on the page's own
state behind a backstop, as the joined suite does; it is not a test and asserts only what it must
to know that a step has settled.
"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))

from joined.browser import main_module  # noqa: E402
from joined.plates import CLAMP_PLATE, PULLEY  # noqa: E402

BACKSTOP_MS = 240_000
WIDTHS = (320, 680)


def main(url, code, folder):
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    module = main_module()
    shots = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_context().new_page()
        page.set_default_timeout(BACKSTOP_MS)
        page.set_viewport_size({"width": WIDTHS[0], "height": 900})
        problems = []
        page.on("pageerror", lambda e: problems.append(str(e)))

        def until(condition):
            page.wait_for_function(
                f"() => {{ const wizard = window.__w; if (!wizard) return false; return Boolean((() => {{ {condition} }})()); }}",
                timeout=BACKSTOP_MS)

        def shut():
            """The printer details closed, and the pointer away from the icon, whose hover
            opens them."""
            page.mouse.move(2, 880)
            if page.locator("#pstat-pop").is_visible():
                page.keyboard.press("Escape")
            page.wait_for_selector("#pstat-pop", state="hidden")

        def shot(name, details_open=False):
            """A picture at each width; the printer details closed unless the step is theirs."""
            number = len(shots) // len(WIDTHS) + 1
            for width in WIDTHS:
                page.set_viewport_size({"width": width, "height": 900})
                if not details_open:
                    shut()
                page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")
                path = out / f"{width}-{number:02d}-{name}-wizard.png"
                page.locator("#wizard").screenshot(path=str(path), animations="disabled")
                shots.append(path.name)
            page.set_viewport_size({"width": WIDTHS[0], "height": 900})

        def icon(test):
            until(f"const t = document.querySelector('#pstat .ptext').textContent; return {test};")

        def details():
            page.click("#pstat")
            page.wait_for_selector("#pstat-pop:not([hidden])")

        def opened():
            page.wait_for_selector('html[data-opened="true"]', state="attached")
            page.evaluate("async (u) => { window.__w = (await import(u)).wizard; }", module)

        def to_sliced(parts):
            page.check("#upload-units input[value=mm]")
            page.set_input_files("#f-upload", [str(p) for p in parts])
            until(f"return wizard.parts.rows().length === {len(parts)} "
                  "&& wizard.parts.rows().every((r) => !r.arriving && r.drawn);")

        def slice_it(parts, *, pictured):
            page.click("#btn-next")
            until("return wizard.store.get().step === 'settings';")
            if pictured:
                shot("settings")
            page.click("#btn-next")
            until(f"return wizard.store.get().step === 'layout' && wizard.layout.model().instances.length === {len(parts)} "
                  "&& wizard.layout.model().status.ok;")
            page.evaluate("async () => { await window.__w.layout.idle(); }")
            if pictured:
                shot("layout")
            page.click("#btn-next")
            until("const m = wizard.slicing.model(); return m.kind === 'card' || m.kind === 'done';")
            if pictured:
                shot("slicing")
            until("const m = wizard.slicing.model(); return m.kind === 'done' && m.details;")
            page.wait_for_function("() => !document.getElementById('btn-layer-up').disabled",
                                   timeout=BACKSTOP_MS)

        page.goto(url + "/")
        opened()
        # 1-4: pairing
        icon("t === 'No printer'")
        details()
        shot("no-printer", True)
        page.fill("#pp-code", code)
        shot("code-typed", True)
        page.press("#pp-code", "Enter")
        until("return document.querySelector('#notices .n-what') !== null;")
        shot("paired-waiting", True)
        icon("t === 'Free'")
        shot("free", True)
        page.keyboard.press("Escape")
        # 5-9: real parts, laid out and sliced
        to_sliced([CLAMP_PLATE, PULLEY])
        shot("parts")
        slice_it([CLAMP_PLATE, PULLEY], pictured=True)
        shot("sliced")
        # 10-18: sent and followed to its end
        page.click("#btn-next")
        until("return wizard.store.get().step === 'send' && wizard.sending.model().view.kind === 'ready';")
        shot("send")
        page.click("#btn-do")
        until("const c = wizard.printing.model().card; return c && c.kind === 'sending';")
        shot("sent")
        until("const c = wizard.printing.model().card; return c && c.kind === 'sending' && c.pct !== '' && c.pct !== '0%';")
        shot("sending")
        icon("/^Sending/.test(t)")
        details()
        shot("sending-details", True)
        page.keyboard.press("Escape")
        until("const c = wizard.printing.model().card; return c && ['starting', 'heating', 'printing'].includes(c.kind);")
        shot("starting")
        until("const c = wizard.printing.model().card; return c && c.kind === 'printing' && c.pct !== '' && c.pct !== '0%';")
        shot("printing")
        icon("/^Printing/.test(t)")
        details()
        shot("printing-details", True)
        page.keyboard.press("Escape")
        until("const n = document.querySelector('#last-print'); return n && !n.hidden && n.textContent;")
        icon("t === 'Free'")
        shot("finished")
        details()
        shot("finished-details", True)
        page.keyboard.press("Escape")
        # 19-22: a second plate, sent and cancelled while it uploads
        page.click("#stepbar li[data-step=parts]")
        until("return wizard.store.get().step === 'parts';")
        page.click(".remove-all button")
        page.locator(".confirm-pop .btn", has_text="Remove all").click()
        until("return wizard.parts.rows().length === 0;")
        to_sliced([PULLEY])
        shot("second-plate")
        slice_it([PULLEY], pictured=False)
        page.click("#btn-next")
        until("return wizard.store.get().step === 'send' && wizard.sending.model().view.kind === 'ready';")
        page.click("#btn-do")
        until("const c = wizard.printing.model().card; return c && c.kind === 'sending' && c.cancel.offered && c.pct !== '' && c.pct !== '0%';")
        shot("second-sending")
        page.click("#send-live .pc-cancel")
        until("return wizard.printing.model().card === null && !document.querySelector('#btn-do').disabled;")
        shot("second-cancelled")
        # 23-25: the same plate sent again, the page refreshed during its print
        page.click("#btn-do")
        until("const c = wizard.printing.model().card; return c && c.kind === 'printing' && c.pct !== '' && c.pct !== '0%';")
        shot("third-printing")
        page.reload()
        opened()
        until("const c = wizard.printing.model().card; return wizard.store.get().step === 'send' "
              "&& c && ['printing', 'heating', 'starting'].includes(c.kind);")
        shot("refreshed")
        until("const n = document.querySelector('#last-print'); return n && !n.hidden && n.textContent;")
        icon("t === 'Free'")
        shot("third-finished")
        # 26-27: unpairing
        details()
        page.click("#pstat-pop .pp-unpair-link")
        page.wait_for_selector(".confirm-pop")
        shot("unpair-confirm", True)
        page.locator(".confirm-pop .btn", has_text="Unpair").click()
        unpaired(page, until, shot)
        browser.close()
    print("\n".join(shots))
    if problems:
        print("the page's problems:", problems, file=sys.stderr)
        return 1
    return 0


def unpaired(page, until, shot):
    """The last step: No printer, the details (still open after the unpairing, else opened)
    holding the pairing form again."""
    until("const t = document.querySelector('#pstat .ptext').textContent; return t === 'No printer';")
    if page.locator("#pstat-pop").is_hidden():
        page.click("#pstat")
    page.wait_for_selector("#pstat-pop:not([hidden]) #pp-code")
    shot("unpaired", True)


def last_step(url, folder):
    """Only the last step, at its number, on a page opened afresh once the printer is
    unpaired: for a walk whose last picture was not taken."""
    out = Path(folder)
    module = main_module()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_context().new_page()
        page.set_default_timeout(BACKSTOP_MS)
        page.goto(url + "/")
        page.wait_for_selector('html[data-opened="true"]', state="attached")
        page.evaluate("async (u) => { window.__w = (await import(u)).wizard; }", module)

        def until(condition):
            page.wait_for_function(f"() => Boolean((() => {{ {condition} }})())", timeout=BACKSTOP_MS)

        def shot(name, _details_open=True):
            for width in WIDTHS:
                page.set_viewport_size({"width": width, "height": 900})
                page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")
                page.locator("#wizard").screenshot(
                    path=str(out / f"{width}-{len(STEPS):02d}-{name}-wizard.png"), animations="disabled")

        unpaired(page, until, shot)
        browser.close()
    return 0


#: Each step's picture's name, what it shows, and the mockup's picture of the same step where
#: the mockup draws one (a path from this folder, `{w}` the width; version 8, taken by the earlier
#: look folders).
FINAL = "../final/{w}-{n}-{name}-mockup.png"
STEPS = [
    ("no-printer", "No printer paired: the icon says so; its details hold the pairing form", FINAL),
    ("code-typed", "The connector's code typed into the form", FINAL),
    ("paired-waiting", "Paired: the notification, and the grey dot until the connector's first sync", None),
    ("free", "The printer free", FINAL),
    ("parts", "The Parts step with two real parts", FINAL),
    ("settings", "The Settings step", FINAL),
    ("layout", "The Layout step", FINAL),
    ("slicing", "The Preview step while the real Orca slices", FINAL),
    ("sliced", "The result with the layer preview", FINAL),
    ("send", "The Send step: the plate-clear line, Send naming the printer", FINAL),
    ("sent", "Sent: the print card, Sending lit, Cancel sending", FINAL),
    ("sending", "The file on its way: the share sent on the card", FINAL),
    ("sending-details", "The printer details while the plate is on its way", FINAL),
    ("starting", "Past the start: the card on its next step", FINAL),
    ("printing", "Printing: the printer's own figures (the icon can be one report behind the card, "
     "as the next step says)", FINAL),
    ("printing-details", "The printer details during the print. The icon and the details show the "
     "page's last ask of the printer's status, made every ten seconds, so they can be one of the "
     "printer's reports behind the print card, which follows the print's own progress as it comes",
     FINAL),
    ("finished", "Finished: no card, the last-print note, Send back", FINAL),
    ("finished-details", "The printer details after the print: nothing printing, the last print", FINAL),
    ("second-plate", "A second plate: Remove all parts, then one real part", None),
    ("second-sending", "The second plate on its way, Cancel sending offered", "../final/{w}-12-sending-mockup.png"),
    ("second-cancelled", "Cancelled while it uploads: the notification, Send back", None),
    ("third-printing", "The second plate sent again, printing", "../final/{w}-15-printing-mockup.png"),
    ("refreshed", "The page refreshed during the print: back on the Send step to its print card", "../final/{w}-15-printing-mockup.png"),
    ("third-finished", "That print finished: the last-print note", "../final/{w}-17-finished-mockup.png"),
    ("unpair-confirm", "Unpair this printer: the question first", None),
    ("unpaired", "Unpaired: No printer, the pairing form again", "../wizard-p2-pairing-send/{w}-unpaired-mockup.png"),
]


def index(folder):
    """index.html beside the pictures: each step at each width, the mockup's picture (where the
    mockup draws the step) beside the wizard's."""
    out = Path(folder)
    head = ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>The closing walk "
            "beside the mockup</title><style>body{margin:24px;font:14px/1.45 system-ui,sans-serif;"
            "background:#fff;color:#1f2328}.pair{display:flex;gap:24px;align-items:flex-start;"
            "flex-wrap:wrap}figure{margin:0}img{border:1px solid #d0d7de;display:block;max-width:100%}"
            "figcaption{color:#5a6570;font-size:12px;margin-top:4px}h3{font-size:14px;margin:24px 0 8px}"
            "</style></head><body>")
    parts = [head, "<h1>The closing walk of the printer work, beside the mockup</h1>",
             "<p>The wizard's panel at each step, against the five processes started by hand as the "
             "front server's details give them, on ports of their own, with the real Orca and the "
             "simulated printer (batch printer-closing-leftovers), beside the mockup's picture of the "
             "same step where it draws one (version 8; the pictures the earlier look folders took). "
             "The figures, names and times are this run's and the mockup's own. Made by "
             "<code>together/look_closing_walk.py</code>.</p>"]
    for width in WIDTHS:
        parts.append(f"<h2>{width} px</h2>")
        for number, (name, what, mockup) in enumerate(STEPS, 1):
            stem = f"{width}-{number:02d}-{name}"
            path = mockup.format(w=width, n=f"{number:02d}", name=name) if mockup else None
            left = (f"<figure><img src=\"{path}\" alt=\"the mockup\"><figcaption>Mockup, version 8"
                    "</figcaption></figure>") if path and (out / path).is_file() else \
                "<figure><p>The mockup has none.</p><figcaption>Mockup, version 8</figcaption></figure>"
            parts.append(f"<h3>{number}. {what}</h3><div class=\"pair\">{left}<figure><img src=\"{stem}-wizard.png\" "
                         "alt=\"the wizard\"><figcaption>The wizard, as built</figcaption></figure></div>")
    parts.append("</body></html>\n")
    (out / "index.html").write_text("".join(parts), encoding="utf-8")
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["index"]:
        sys.exit(index(sys.argv[2]))
    if sys.argv[1:2] == ["last"]:
        sys.exit(last_step(*sys.argv[2:]))
    sys.exit(main(*sys.argv[1:]))
