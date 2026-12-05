#!/usr/bin/env python3
"""The Layout view's frame rate while dragging, at 150 instances, on this machine
(wizard/README-details.md, "Performance targets": 10 frames a second without a graphics card, 30
with one, at 150 instances of parts up to 150,000 triangles).

Four plates, each of 150 instances: three arranged by the page itself, a mix of the real parts kept
in the repository (140 of Pulley v3 and one or two of each other real part, the second trial's
mix), 150 of `hub-150k.stl`, the largest part allowed, and 150 hex spacers; and 150 small L-shaped
parts nested by hand in rows of three, so that the placement check measures 100 pairs between
their true outlines at every movement. On each, one instance is dragged across the plate,
one pointer move on each animation frame, for DRAG_FRAMES frames, and then the selection of every
instance is turned by its rotation handle in the same way; the frames the view drew, their typical
and longest time, and the main thread's longest hold (the page's heartbeat) are recorded. Not a
test: the figures are written to docs/orchestration/phase-2/look/wizard-5b/frame-rate.json and
printed, with the machine's processors and memory as its cgroup gives them.

Usage: make -C wizard measure-layout (builds first). Run directly with a path as its one argument,
it writes the figures there instead.
"""
import json
import os
import platform
import struct
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WIZARD = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WIZARD))

from tests_browser.conftest import DIST, Wizard  # noqa: E402
from tests_browser.fake_front_server import FakeFrontServer  # noqa: E402

REAL = WIZARD.parent / "contracts" / "examples" / "parts" / "real"
MADE = WIZARD / "trials" / "parts"
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else WIZARD.parent / "docs" / "orchestration" / "phase-2" / "look" / "wizard-5b" / "frame-rate.json"
DRAG_FRAMES = 90
FPS_SOFTWARE = 10

PLATES = {
    "real-mix-150": [("pulley-v3.stl", REAL, 140), ("clamp-plate-inner.stl", REAL, 2), ("elevator-block-bottom-inner.stl", REAL, 1),
                     ("elevator-block-carriage.stl", REAL, 1), ("elevator-block-top.stl", REAL, 1), ("elevator-top-inner.stl", REAL, 1),
                     ("inner-spacer.stl", REAL, 2), ("outer-clamp.stl", REAL, 2)],
    "hub-150k-150": [("hub-150k.stl", MADE, 150)],
    "spacers-150": [("hex-spacer.stl", MADE, 150)],
    # 150 L-shaped parts nested by hand: 50 rows of three, each one's outer corner in the last
    # one's hollow, 5.5 mm apart between their true outlines, their footprints overlapping, so
    # that the placement check measures 100 pairs on their true outlines at every movement.
    "nested-l-150": [("nested-l.stl", None, 150)],
}

# The L of the nested plate: 16 by 16 mm, arms 4 mm wide, 5 mm tall, its outer corner at the
# origin; its outline fanned from that corner, which lies inside the L.
L_SIDE, L_ARM, L_HEIGHT, L_GAP = 16.0, 4.0, 5.0, 5.5


def l_stl():
    outline = [(0, 0), (L_SIDE, 0), (L_SIDE, L_ARM), (L_ARM, L_ARM), (L_ARM, L_SIDE), (0, L_SIDE)]
    tris = []
    for i in range(1, len(outline) - 1):
        a, b, c = outline[0], outline[i], outline[i + 1]
        tris.append([(a[0], a[1], L_HEIGHT), (b[0], b[1], L_HEIGHT), (c[0], c[1], L_HEIGHT)])
        tris.append([(a[0], a[1], 0), (c[0], c[1], 0), (b[0], b[1], 0)])
    for i, p in enumerate(outline):
        q = outline[(i + 1) % len(outline)]
        tris.append([(p[0], p[1], 0), (q[0], q[1], 0), (q[0], q[1], L_HEIGHT)])
        tris.append([(p[0], p[1], 0), (q[0], q[1], L_HEIGHT), (p[0], p[1], L_HEIGHT)])
    out = bytearray(b"nested L for measure_layout".ljust(80, b" "))
    out += struct.pack("<I", len(tris))
    for tri in tris:
        out += struct.pack("<3f", 0, 0, 0)
        for v in tri:
            out += struct.pack("<3f", *v)
        out += struct.pack("<H", 0)
    return bytes(out)


def nested_places(count):
    """Where each L's footprint centre goes: rows of three along the diagonal, in a grid of 8 by 7."""
    step = L_ARM + L_GAP
    pitch = L_SIDE + 2 * step + L_GAP
    places = []
    for r in range(7):
        for c in range(8):
            for k in range(3):
                if len(places) < count:
                    places.append((10 + c * pitch + k * step + L_SIDE / 2, 10 + r * pitch + k * step + L_SIDE / 2))
    return places


def file_bytes(file, folder):
    return l_stl() if folder is None else (folder / file).read_bytes()

# One pointer move on each animation frame, along a path across the view; the view draws on its
# own frames. Returns the frames drawn, the time taken and each frame's time.
DRIVE = """
    const view = wizard.layoutStep.view();
    const c = view.canvas;
    const r = c.getBoundingClientRect();
    const from = arg.from, to = arg.to, frames = arg.frames;
    const ev = (type, x, y, shift) => new PointerEvent(type, { clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1,
        pointerId: 1, pointerType: 'mouse', isPrimary: true, bubbles: true, cancelable: true, shiftKey: Boolean(shift) });
    // each placement check asked during the movement, timed from the question to its answer
    // (the worker's work and any wait in its queue)
    const ask = wizard.geometry.check;
    const checks = [];
    wizard.geometry.check = (plate) => { const t = performance.now(); return ask(plate).then((r) => { checks.push(performance.now() - t); return r; }); };
    c.dispatchEvent(ev('pointerdown', from.x, from.y));
    const drawn0 = view.frames();
    wizard.holdMeter.start();
    const times = [];
    let last = performance.now();
    const t0 = last;
    await new Promise((done) => {
        let k = 0;
        function step(now) {
            times.push(now - last); last = now; k += 1;
            const t = k / frames;
            c.dispatchEvent(ev('pointermove', from.x + (to.x - from.x) * t, from.y + (to.y - from.y) * t));
            if (k < frames) requestAnimationFrame(step); else done();
        }
        requestAnimationFrame(step);
    });
    const elapsed = performance.now() - t0;
    const held = wizard.holdMeter.stop();
    // what the last frame drawn while moving drew
    const { triangles: moving_triangles, calls: moving_calls } = view.renderer.info.render;
    c.dispatchEvent(ev('pointerup', to.x, to.y));
    await wizard.layout.idle();
    wizard.geometry.check = ask;
    const drawn = view.frames() - drawn0;
    times.shift();
    const first_frames_ms = times.slice(0, 6).map((t) => Math.round(t));
    times.sort((a, b) => a - b);
    checks.sort((a, b) => a - b);
    return { frames: drawn, ms: elapsed, fps: drawn / (elapsed / 1000), median_frame_ms: times[Math.floor(times.length / 2)],
             worst_frame_ms: times[times.length - 1], held_ms: held, moving_triangles, moving_calls, first_frames_ms,
             checks: checks.length, median_check_ms: checks.length ? checks[Math.floor(checks.length / 2)] : null,
             worst_check_ms: checks.length ? checks[checks.length - 1] : null };
"""


def machine():
    cpu = Path("/sys/fs/cgroup/cpu.max").read_text().split()
    mem = Path("/sys/fs/cgroup/memory.max").read_text().strip()
    cpus = int(cpu[0]) / int(cpu[1]) if cpu[0] != "max" else os.cpu_count()
    return {"machine": platform.machine(), "processors": cpus, "memory_gb": round(int(mem) / 2**30, 1) if mem != "max" else None}


def measure(browser, server, name, parts):
    page = browser.new_page(viewport={"width": 520, "height": 900})
    page.set_default_timeout(600_000)
    for file, folder, _ in parts:
        server.files[f"/test-files/{file}"] = file_bytes(file, folder)
    w = Wizard(page, server, width=520, height=900, fake_clock=False)
    w.page.check("#upload-units input[value=mm]")
    files = [{"name": f, "mimeType": "application/octet-stream", "buffer": file_bytes(f, folder)} for f, folder, _ in parts]
    w.page.set_input_files("#f-upload", files)
    w.until(f"return wizard.parts.rows().length === {len(parts)} && wizard.parts.rows().every((r) => !r.arriving && r.drawn);", hang_guard_s=600)
    for n, (_, _, qty) in enumerate(parts):
        w.run("wizard.parts.setQuantity(wizard.parts.rows()[arg[0]].key, arg[1]);", [n, qty])
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.layout.model().instances.length === 150 && wizard.layout.model().instances.every((i) => i.bounds) "
            "&& wizard.layoutStep.view() && wizard.layoutStep.view().frames() > 0;", tries=100_000)
    w.run("await wizard.layout.idle();")
    status = None
    if name == "nested-l-150":
        # nested by hand: every instance moved to its place in the rows, as a drag would
        ids = w.run("return wizard.layout.model().instances.map((i) => i.id);")
        moves = [{"id": i, "x": x, "y": y} for i, (x, y) in zip(ids, nested_places(len(ids)))]
        w.run("wizard.layout.place(arg); await wizard.layout.endDrag(); await wizard.layout.idle();", moves)
        status = w.run("const m = wizard.layout.model(); return { ok: m.status.ok, first: m.status.first, marked: m.marked.size };")
        # the placement check passes it (on true outlines; on footprints it would not)
        print(f"{name}: nested by hand; the status line {status}")
    w.run("wizard.layoutStep.view().viewPlate(); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));")
    model = w.run("const m = wizard.layout.model(); return { onPlate: m.instances.filter((i) => !i.beside).length, first: m.instances.find((i) => !i.beside) };")
    first = model["first"]
    start = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [first["x"], first["y"]])
    end = w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [first["x"] + 60, first["y"] + 40])
    dragging = w.run(DRIVE, {"from": start, "to": end, "frames": DRAG_FRAMES})
    # every instance selected, turned by its handle
    w.run("wizard.layout.selectAll(); await wizard.layout.idle(); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));")
    h = w.run("return wizard.layoutStep.view().handleAt();")
    turning = None
    if h:
        circle_end = w.run("const b = wizard.layout.model().instances.filter((i) => !i.beside).map((i) => i.bounds); "
                           "const x = (Math.min(...b.map((v) => v[0])) + Math.max(...b.map((v) => v[2]))) / 2; "
                           "const y = (Math.min(...b.map((v) => v[1])) + Math.max(...b.map((v) => v[3]))) / 2; "
                           "return wizard.layoutStep.view().plateAt(x + 150, y);")
        turning = w.run(DRIVE, {"from": h, "to": circle_end, "frames": DRAG_FRAMES})
    triangles = w.run("return wizard.layout.model().instances.reduce((n, i) => n + wizard.geometry.mesh(i.part).positions.length / 9, 0);")
    page.close()
    result = {"instances": 150, "on_plate": model["onPlate"], "triangles_drawn": triangles, "dragging": dragging, "turning_all": turning}
    if status is not None:
        result["nested_status"] = status
    return result


def main():
    results = {"target_fps_without_graphics_card": FPS_SOFTWARE, **machine(), "chromium": None, "plates": {}}
    with sync_playwright() as pw, FakeFrontServer(DIST) as server:
        browser = pw.chromium.launch(headless=True)
        results["chromium"] = browser.version
        for name, parts in PLATES.items():
            results["plates"][name] = measure(browser, server, name, parts)
            m = results["plates"][name]
            print(f"{name}: {m['on_plate']} of 150 on the plate, {m['triangles_drawn']:,} triangles; dragging {m['dragging']['fps']:.1f} fps "
                  f"(median frame {m['dragging']['median_frame_ms']:.0f} ms, worst {m['dragging']['worst_frame_ms']:.0f} ms, held {m['dragging']['held_ms']} ms, "
                  f"{m['dragging']['moving_triangles']:,} triangles in {m['dragging']['moving_calls']} draws a frame, "
                  f"the first frames {m['dragging']['first_frames_ms']} ms; {m['dragging']['checks']} checks, median "
                  f"{m['dragging']['median_check_ms']} ms, worst {m['dragging']['worst_check_ms']} ms)"
                  + (f"; turning all {m['turning_all']['fps']:.1f} fps" if m["turning_all"] else ""))
        browser.close()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"written {OUT}")


if __name__ == "__main__":
    main()
