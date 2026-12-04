"""The walk from pairing to a finished print, in Chromium, against the five processes started by
hand as the front server's details give them ("The printer on one machine"), with a picture of
the wizard's panel at each step, for the record of batch printer-join-2-wizard-browser.

    together/.venv/bin/python together/look_printer_walk.py <front server's address> <width> <pairing code> <folder>
    together/.venv/bin/python together/look_printer_walk.py index <folder>

The pairing code is the one the connector's `pair` showed; the connector's `run` must be running and
the printer must not be paired. Each step's picture is `<width>-<nn>-<step>-wizard.png` in the
folder. It waits on the page's own state, as the joined suite does, behind a backstop; it is not
a test and asserts only what it must to know that a step has settled. Run it with the real Orca
under the real-Orca lock, as the slice service it drives slices with it. The simulated printer
must play its print slowly enough for the walk to picture the printer details during it
(`--step-seconds 15`, about two minutes for `whole_print`); the walk stops with a message rather
than picture the details after the print under that step's name.
"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))

from joined.browser import main_module  # noqa: E402
from joined.plates import CLAMP_PLATE, PULLEY  # noqa: E402

BACKSTOP_MS = 180_000


def main(url, width, code, folder):
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    width = int(width)
    module = main_module()
    shots = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_context().new_page()
        page.set_default_timeout(BACKSTOP_MS)
        page.set_viewport_size({"width": width, "height": 900})
        problems = []
        page.on("pageerror", lambda e: problems.append(str(e)))

        def until(condition):
            page.wait_for_function(
                f"() => {{ const wizard = window.__w; if (!wizard) return false; return Boolean((() => {{ {condition} }})()); }}",
                timeout=BACKSTOP_MS)

        def shot(name):
            page.wait_for_timeout(0)
            path = out / f"{width}-{len(shots) + 1:02d}-{name}-wizard.png"
            page.locator("#wizard").screenshot(path=str(path), animations="disabled")
            shots.append(path.name)

        def icon(test):
            until(f"const t = document.querySelector('#pstat .ptext').textContent; return {test};")

        page.goto(url + "/")
        page.wait_for_selector('html[data-opened="true"]', state="attached")
        page.evaluate("async (u) => { window.__w = (await import(u)).wizard; }", module)
        icon("t === 'No printer'")
        page.click("#pstat")
        page.wait_for_selector("#pstat-pop:not([hidden])")
        shot("no-printer")
        page.fill("#pp-code", code)
        shot("code-typed")
        page.press("#pp-code", "Enter")
        until("return document.querySelector('#notices .n-what') !== null;")
        shot("paired-waiting")
        icon("t === 'Free'")
        shot("free")
        page.keyboard.press("Escape")
        page.check("#upload-units input[value=mm]")
        page.set_input_files("#f-upload", [str(CLAMP_PLATE), str(PULLEY)])
        until("return wizard.parts.rows().length === 2 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
        shot("parts")
        page.click("#btn-next")
        until("return wizard.store.get().step === 'settings';")
        shot("settings")
        page.click("#btn-next")
        until("return wizard.store.get().step === 'layout' && wizard.layout.model().instances.length === 2 "
              "&& wizard.layout.model().status.ok;")
        page.evaluate("async () => { await window.__w.layout.idle(); }")
        shot("layout")
        page.click("#btn-next")
        until("const m = wizard.slicing.model(); return m.kind === 'card';")
        shot("slicing")
        until("const m = wizard.slicing.model(); return m.kind === 'done' && m.details;")
        page.wait_for_function("() => !document.getElementById('btn-layer-up').disabled", timeout=BACKSTOP_MS)
        shot("sliced")
        page.click("#btn-next")
        until("return wizard.store.get().step === 'send' && wizard.sending.model().view.kind === 'ready';")
        shot("send")
        page.click("#btn-do")
        until("const c = wizard.printing.model().card; return c && c.kind === 'sending';")
        shot("sent")
        until("const c = wizard.printing.model().card; return c && c.kind === 'sending' && c.pct !== '';")
        shot("sending")
        icon("/^Sending/.test(t)")
        page.click("#pstat")
        page.wait_for_selector("#pstat-pop:not([hidden])")
        shot("sending-details")
        page.keyboard.press("Escape")
        until("const c = wizard.printing.model().card; return c && ['starting', 'heating', 'printing'].includes(c.kind);")
        shot("starting")
        until("const c = wizard.printing.model().card; return c && c.kind === 'printing' && c.pct !== '' && c.pct !== '0%';")
        shot("printing")
        icon("/^Printing/.test(t)")
        page.click("#pstat")
        page.wait_for_selector("#pstat-pop:not([hidden])")
        # The details must show the print itself, never the printer free after it: a print too
        # short for this step (the simulated printer's --step-seconds) ends the walk here.
        print_shown = page.evaluate(
            "() => { const p = document.querySelector('#pstat-pop'); "
            "return /^Printing/.test(document.querySelector('#pstat .ptext').textContent) "
            "&& !p.textContent.includes('Nothing is printing.'); }")
        if not print_shown:
            browser.close()
            print("the print ended before the printer details could be pictured during it: "
                  "start the simulated printer with a longer --step-seconds", file=sys.stderr)
            return 1
        shot("printing-details")
        page.keyboard.press("Escape")
        until("const n = document.querySelector('#last-print'); return n && !n.hidden && n.textContent;")
        icon("t === 'Free'")
        shot("finished")
        page.click("#pstat")
        page.wait_for_selector("#pstat-pop:not([hidden])")
        shot("finished-details")
        page.keyboard.press("Escape")
        # Unpaired again, so that the walk can be made at the other width.
        page.click("#pstat")
        page.click("#pstat-pop .pp-unpair-link")
        page.locator(".confirm-pop .btn", has_text="Unpair").click()
        icon("t === 'No printer'")
        browser.close()
    print("\n".join(shots))
    if problems:
        print("the page's problems:", problems, file=sys.stderr)
        return 1
    return 0


#: Each step's picture's name and what it shows, for the index page.
STEPS = [
    ("no-printer", "No printer paired: the icon says so; its details hold the pairing form"),
    ("code-typed", "The connector's code typed into the form"),
    ("paired-waiting", "Paired: the notification, and the grey dot until the connector's first sync"),
    ("free", "The printer free, named as the relay names a printer found by its typed address"),
    ("parts", "The Parts step with two real parts"),
    ("settings", "The Settings step"),
    ("layout", "The Layout step"),
    ("slicing", "The Preview step while the real Orca slices"),
    ("sliced", "The result with the layer preview"),
    ("send", "The Send step: the plate-clear line, Send naming the printer"),
    ("sent", "Sent: the print card, Sending lit, Cancel sending"),
    ("sending", "The file on its way: the share sent on the card"),
    ("sending-details", "The printer details while the plate is on its way"),
    ("starting", "Past the start: the card on its next step, the icon at its last answer"),
    ("printing", "Printing: the printer's own figures"),
    ("printing-details", "The printer details during the print"),
    ("finished", "Finished: no card, the last-print note, Send back under the plate-clear line"),
    ("finished-details", "The printer details after the print: nothing printing, the last print"),
]


def index(folder):
    """index.html beside the pictures: each step at each width, the mockup's picture (where the
    mockup draws the step) beside the wizard's."""
    out = Path(folder)
    head = ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>The printer walk "
            "beside the mockup</title><style>body{margin:24px;font:14px/1.45 system-ui,sans-serif;"
            "background:#fff;color:#1f2328}.pair{display:flex;gap:24px;align-items:flex-start;"
            "flex-wrap:wrap}figure{margin:0}img{border:1px solid #d0d7de;display:block}figcaption"
            "{color:#5a6570;font-size:12px;margin-top:4px}h3{font-size:14px;margin:24px 0 8px}"
            "</style></head><body>")
    parts = [head, "<h1>From pairing to a finished print, beside the mockup</h1>",
             "<p>The wizard's panel at each step of the walk, against the five processes started "
             "by hand as the front server's details give them, with the real Orca and the "
             "simulated printer (batch printer-join-2-wizard-browser), beside the mockup's picture "
             "of the same step where it draws one (version 8; taken from the earlier look "
             "folders). The figures, names and times are this run's and the mockup's own. Made by "
             "<code>together/look_printer_walk.py</code>.</p>"]
    for width in (320, 680):
        parts.append(f"<h2>{width} px</h2>")
        for number, (name, what) in enumerate(STEPS, 1):
            stem = f"{width}-{number:02d}-{name}"
            mockup = out / f"{stem}-mockup.png"
            left = (f"<figure><img src=\"{mockup.name}\" alt=\"the mockup\"><figcaption>Mockup, "
                    "version 8</figcaption></figure>") if mockup.is_file() else \
                "<figure><p>The mockup has none.</p><figcaption>Mockup, version 8</figcaption></figure>"
            parts.append(f"<h3>{number}. {what}</h3><div class=\"pair\">{left}<figure><img src=\"{stem}-wizard.png\" "
                         "alt=\"the wizard\"><figcaption>The wizard, as built</figcaption></figure></div>")
    parts.append("</body></html>\n")
    (out / "index.html").write_text("".join(parts), encoding="utf-8")
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["index"]:
        sys.exit(index(sys.argv[2]))
    sys.exit(main(*sys.argv[1:]))
