"""The fixer's trial of the walk's steps 6.2, 6.4, 6.5, 6.8 and "When a step fails" against the
simulated printer, in Chromium, as a person does them (the icon, the Send step, the print card).

    together/.venv/bin/python trial.py <worktree> <front url> <pairing code> <out folder> <mqtt> <ftps>

The front server, the slice service and the daemon run already, started by the walk's commands.
This script starts the simulated printer itself, by the walk's command, once per scenario, and
stops it by its process id. It prints one line per thing seen, with the UTC time.
"""

import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

WT = Path(sys.argv[1])
sys.path.insert(0, str(WT / "together"))

from playwright.sync_api import sync_playwright  # noqa: E402

from joined.browser import Wizard  # noqa: E402

URL, CODE, OUT = sys.argv[2], sys.argv[3], Path(sys.argv[4])
MQTT, FTPS = sys.argv[5], sys.argv[6]
#: The simulated printer started by hand by the walk's command, paced, for pairing and 6.4.
HAND_PID = int(sys.argv[7])
OUT.mkdir(parents=True, exist_ok=True)
REAL = WT / "contracts" / "examples" / "parts" / "real"
LONG = 900_000


def say(*words):
    print(datetime.now(timezone.utc).strftime("%H:%M:%S.%f")[:-3], *words, flush=True)


sim = None


def start_sim(scenario, pace=None):
    global sim
    stop_sim()
    command = ["uv", "run", "--directory", "delivery", "python", "-m", "simulator",
               "--scenario", scenario, "--mqtt-port", MQTT, "--ftps-port", FTPS,
               "--keep-files", str(OUT / f"printer-files-{scenario}")]
    if pace:
        command += ["--upload-bytes-per-second", str(pace)]
    log = open(OUT / f"sim-{scenario}.log", "a")
    sim = subprocess.Popen(command, cwd=WT, stdout=log, stderr=subprocess.STDOUT)
    say("simulated printer started:", " ".join(command), "pid", sim.pid)


def stop_sim():
    global sim, HAND_PID
    if HAND_PID:
        subprocess.run(["kill", "-INT", str(HAND_PID)], check=False)
        for _ in range(300):
            if subprocess.run(["kill", "-0", str(HAND_PID)], capture_output=True).returncode:
                break
            time.sleep(0.1)
        say("simulated printer started by hand stopped, pid", HAND_PID)
        HAND_PID = None
    if sim is not None:
        sim.terminate()
        sim.wait(timeout=30)
        say("simulated printer stopped, pid", sim.pid)
        sim = None


def watch_card(w):
    w.run("""
        window.__cards = [];
        window.__icons = [];
        const keep = (list, v) => { if (JSON.stringify(list.at(-1)?.v) !== JSON.stringify(v)) list.push({t: new Date().toISOString(), v}); };
        const word = () => document.querySelector('#pstat .ptext').textContent;
        keep(window.__icons, word());
        new MutationObserver(() => keep(window.__icons, word()))
          .observe(document.querySelector('#pstat'), { subtree: true, childList: true, characterData: true });
        wizard.printing.subscribe(() => {
          const c = wizard.printing.model().card;
          keep(window.__cards, c ? {kind: c.kind, head: c.head, pct: c.pct, stage: c.stage ?? null,
                                    failure: c.failure ?? null, refusal: c.refusal ?? null} : null);
        });
    """)


def dump(w, name):
    seen = w.run("return {cards: window.__cards, icons: window.__icons};")
    (OUT / f"{name}-seen.json").write_text(json.dumps(seen, indent=1))
    for entry in seen["icons"]:
        say(f"  [{name}] icon", entry["t"], repr(entry["v"]))
    for entry in seen["cards"]:
        say(f"  [{name}] card", entry["t"], json.dumps(entry["v"]))
    w.run("window.__cards = []; window.__icons = [];")
    watch_card(w)


def shot(w, name):
    w.page.locator("#wizard").screenshot(path=str(OUT / f"{name}.png"), animations="disabled")


def wait_free(w):
    w.until("return document.querySelector('#pstat .ptext').textContent === 'Free' "
            "&& !document.querySelector('#btn-do').disabled;", what="Free and Send on", backstop_ms=LONG)


def send(w, name):
    wait_free(w)
    say(f"[{name}] Send pressed")
    w.page.click("#btn-do")
    w.until("return wizard.printing.model().card !== null;", what="the print card", backstop_ms=LONG)
    return w.run("return wizard.printing.model().card.id;")


def failed(w, name):
    w.until("const c = wizard.printing.model().card; return c && c.kind === 'failed';",
            what="the failed card", backstop_ms=LONG)
    c = w.run("return wizard.printing.model().card;")
    say(f"[{name}] failed card:", json.dumps(c.get("failure")))
    folded = w.page.locator("#send-live .print-card details")
    if folded.count():
        folded.locator("summary").click()
        say(f"[{name}] card text:", repr(w.page.locator("#send-live .print-card").inner_text()))
    shot(w, f"{name}-failed")


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        w = Wizard(context, SimpleNamespace(url=URL), width=480, height=1000)
        w.open()
        say("page opened")
        # Pairing (5.2).
        w.page.click("#pstat")
        w.page.wait_for_selector("#pstat-pop:not([hidden])")
        w.page.fill("#pp-code", CODE)
        w.page.press("#pp-code", "Enter")
        w.until("return document.querySelector('#notices .n-what') !== null;", what="paired notice")
        say("pairing notice:", w.page.locator("#notices .n-what").inner_text())
        w.page.keyboard.press("Escape")
        w.until(
            "return document.querySelector('#pstat .ptext').textContent === 'Free';",
            what="Free", backstop_ms=LONG)
        say("icon Free")
        # The large plate: every real part of the repository, in millimetres.
        parts = sorted(REAL.glob("*.stl"))
        w.add_parts(parts)
        w.next("settings")
        w.next("layout")
        w.until("const m = wizard.layout.model(); return m.instances.length === %d && m.status.ok;" % len(parts),
                what="layout settled", backstop_ms=LONG)
        w.next("preview")
        say("Preview: slicing", len(parts), "parts")
        w.until("const m = wizard.slicing.model(); return (m.kind === 'done' && m.details) "
                "|| ['failed', 'busy', 'expired'].includes(m.kind);", what="slice end", backstop_ms=LONG)
        details = w.run("return wizard.slicing.model().details;")
        say("sliced:", json.dumps(details)[:600])
        (OUT / "sliced-details.json").write_text(json.dumps(details, indent=1))
        print("SLICED", flush=True)
        w.next("send")
        watch_card(w)

        # 6.4: the share sent rising, at 256 KiB/s.
        send(w, "6.4")
        w.until("const c = wizard.printing.model().card; return c && c.kind === 'sending' && c.pct !== '' && c.pct !== '0%';",
                what="share on the card", backstop_ms=LONG)
        shot(w, "6.4-card-sending")
        w.until("return /^Sending \\d+%$/.test(document.querySelector('#pstat .ptext').textContent);",
                what="icon Sending N%", backstop_ms=LONG)
        say("[6.4] icon:", w.page.locator("#pstat .ptext").inner_text())
        shot(w, "6.4-icon-sending")
        w.until("const n = document.querySelector('#last-print'); return n && !n.hidden && n.textContent;",
                what="last print note", backstop_ms=LONG)
        say("[6.4] last print:", w.page.locator("#last-print").inner_text())
        dump(w, "6.4")

        # 6.5: cancel during the upload.
        send(w, "6.5")
        w.until("const c = wizard.printing.model().card; return c && c.kind === 'sending' && c.cancel.offered "
                "&& c.pct !== '' && c.pct !== '0%';", what="upload under way", backstop_ms=LONG)
        say("[6.5] card before cancel:", json.dumps(w.run("const c = wizard.printing.model().card; return {pct: c.pct, head: c.head};")))
        w.page.click("#send-live .pc-cancel")
        say("[6.5] Cancel sending pressed")
        w.until("return wizard.printing.model().card === null;", what="card gone", backstop_ms=LONG)
        say("[6.5] notices:", w.page.locator("#notices .n-what").all_inner_texts())
        shot(w, "6.5-after-cancel")
        dump(w, "6.5")

        # Failures (6.2, 6.8, When a step fails), each a scenario of its own, at full speed.
        for scenario, name in (("upload_refused", "fail-1-upload_refused"),
                               ("upload_cut", "fail-1-upload_cut"),
                               ("stopped_at_printer", "6.8-stopped_at_printer"),
                               ("error_mid_print", "6.8-error_mid_print"),
                               ("start_ignored", "6.2-start_ignored")):
            start_sim(scenario)
            send(w, name)
            if scenario == "start_ignored":
                w.until("const c = wizard.printing.model().card; return c && c.kind === 'starting';",
                        what="starting", backstop_ms=LONG)
                w.until("const c = wizard.printing.model().card; return c && /not shown|has not/.test((c.stage||'') + ' ' + (c.head||''));",
                        what="start not shown words", backstop_ms=LONG)
                c = w.run("return wizard.printing.model().card;")
                say(f"[{name}] card while not shown:", json.dumps({k: c.get(k) for k in ('kind', 'head', 'stage', 'pct')}))
                shot(w, f"{name}-not-shown")
            failed(w, name)
            dump(w, name)
        stop_sim()
        browser.close()
    say("done")


if __name__ == "__main__":
    try:
        main()
    finally:
        stop_sim()
