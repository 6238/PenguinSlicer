"""The layer preview in Chromium, drawing in software on a machine without a graphics card
(wizard/README-details.md, "The layer preview"), tested coarsely, as that section says: on the small
real sliced files of wizard/tests/sliced/, the view draws something and not a blank or an error,
fills roughly the expected part of the view, shows the four colours, changes when the layer bar or
the view moves, shows the ghost of what is still to print, and draws again after its drawing
context is lost, twice in one page. The page is left on the real clock, since drawing goes frame
by frame; every wait is on an event of the page (the first layer drawn, the full look on the
screen), never on a duration, and no test holds a duration measured on that clock to a target:
the figures against the targets are measure-preview's. Whether the view looks right is a person's
judgement of the test renders (make -C wizard measure-preview)."""
import json
from pathlib import Path

import pytest

from tests_browser.conftest import DRAWING_BUFFER, Wizard, zoom

WIZARD = Path(__file__).resolve().parent.parent
SLICED = WIZARD / "tests" / "sliced"
REAL = WIZARD.parent / "contracts" / "examples" / "parts" / "real"
MADE = WIZARD / "trials" / "parts"
# The coarse checks of the look, the first trial's (wizard/trials/preview/run.py).
COVERED = 0.05
SPACER_COVERED = 0.002       # one spacer 16 mm across, framed on itself
GROUP_SHOWN = 0.0005
CHANGED = 0.01
GHOST_SHOWN = 0.002


def asset(prefix):
    (found,) = (WIZARD / "dist" / "assets").glob(f"{prefix}.????????????.js")
    return f"/assets/{found.name}"


def part_file(ref):
    return MADE / f"{ref}.stl" if ref == "hex-spacer" else REAL / f"{ref}.stl"


def modules():
    return {name: asset(name) for name in ("layer-preview", "preview-worker", "frames", "clock", "drawing")}


# Puts a .gl-view in a step of its own, shown, and the layer preview in it, kept as
# window.__preview with what it reported; then shows the sliced file `arg.sliced` with the ghost
# of its plate's instances, each part read by the page's own worker.
OPEN = """
    const m = {};
    for (const [name, url] of Object.entries(arg.modules)) m[name] = await import(url);
    // A step of its own, the wizard's five out of sight by their style: the wizard's next drawing
    // (the printer's status arriving late) sets `hidden` on its steps again, and a view in a step
    // it then hid would draw nothing.
    for (const s of document.querySelectorAll('section.step')) s.style.display = 'none';
    const place = document.createElement('section');
    place.className = 'step';
    document.querySelector('section[data-step="preview"]').after(place);
    const host = document.createElement('div');
    host.className = 'gl-view';
    host.id = 'test-preview';
    place.append(host);
    const seen = window.__seen = { progress: [], layers: [], reports: [], failures: [], workers: [] };
    // Each worker the view starts, kept to see when the view stops it.
    const startWorker = () => {
        const port = m['preview-worker'].startPreviewWorker(), kept = { terminated: false };
        seen.workers.push(kept);
        return { ...port, terminate: () => { kept.terminated = true; port.terminate(); } };
    };
    const view = window.__preview = m['layer-preview'].createLayerPreview(host, {
        frames: m.frames.realFrames, clock: m.clock.realClock, startWorker,
        software: arg.software ?? true,
        report: (what, fields) => { seen.reports.push([what, fields.detail]); wizard.reports.failure(what, fields); },
        onFailure: (error) => seen.failures.push(error),
        onProgress: (p) => seen.progress.push(p.stage), onLayer: (l) => seen.layers.push(l.index) });
    window.__colours = m.drawing;
    window.__frames = m.frames.realFrames;
    if (arg.sliced === null) return { created: true };
    const bytes = await (await fetch('/test-files/' + arg.sliced)).arrayBuffer();
    let plate = null;
    if (arg.plate) {
        const meshes = {};
        for (const ref of Object.keys(arg.plate.parts)) {
            const stl = await (await fetch('/test-files/' + ref + '.stl')).arrayBuffer();
            const read = await wizard.geometry.read('preview-' + ref, stl, 'mm');
            if (!read.ok) return { read: read.error };
            meshes[ref] = wizard.geometry.mesh('preview-' + ref).positions;
        }
        plate = { instances: arg.plate.instances, meshes };
    }
    wizard.holdMeter.start();
    const answer = await view.show(bytes, plate);
    // read before the next frame: what the frame that settled the show drew
    const state = view.state();
    return { answer, state, held: wizard.holdMeter.stop(), summary: view.summary(), groups: view.groups() };
"""

# The share of the view that is not background, and in each group's colour (the walls at any of
# their shades), of the pixels of the full look; the first trial's look.js.
LOOK = """
    const { BACKGROUND, COLOURS } = window.__colours;
    const look = await window.__preview.look({ ghost: arg.ghost });
    window.__looks = window.__looks || {};
    window.__looks[arg.name] = look.pixels;
    const px = look.pixels, shades = [0.66, 0.75, 0.83, 0.92, 1];
    const ramps = COLOURS.map((c, g) => (g === 0 ? shades : [1]).map((s) => c.map((v) => v * s * 255)));
    const bg = BACKGROUND.map((v) => v * 255);
    const counts = [0, 0, 0, 0];
    let background = 0;
    for (let i = 0; i < px.length; i += 4) {
        const r = px[i], g = px[i + 1], b = px[i + 2];
        if (Math.abs(r - bg[0]) < 3 && Math.abs(g - bg[1]) < 3 && Math.abs(b - bg[2]) < 3) { background++; continue; }
        ramps.forEach((ramp, k) => { if (ramp.some((c) => Math.abs(c[0] - r) + Math.abs(c[1] - g) + Math.abs(c[2] - b) < 24)) counts[k]++; });
    }
    const all = px.length / 4;
    return { covered: 1 - background / all, groups: counts.map((c) => c / all), width: look.width, height: look.height };
"""

CHANGED_SHARE = """
    const a = window.__looks[arg.a], b = window.__looks[arg.b];
    let changed = 0;
    for (let i = 0; i < a.length; i += 4) if (a[i] !== b[i] || a[i + 1] !== b[i + 1] || a[i + 2] !== b[i + 2]) changed++;
    return changed / (a.length / 4);
"""

LOSE = """
    const view = window.__preview, ext = view.canvas.getContext('webgl2').getExtension('WEBGL_lose_context');
    await new Promise((resolve) => { view.canvas.addEventListener('webglcontextlost', resolve, { once: true }); ext.loseContext(); });
    await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    await new Promise((resolve) => { view.canvas.addEventListener('webglcontextrestored', resolve, { once: true }); ext.restoreContext(); });
    await view.untilRest();
"""


def open_view(page, server, sliced, width=680):
    plate = json.loads((SLICED / f"{sliced}.json").read_text())
    server.files[f"/test-files/{sliced}.gcode.3mf"] = (SLICED / f"{sliced}.gcode.3mf").read_bytes()
    for ref in plate["parts"]:
        server.files[f"/test-files/{ref}.stl"] = part_file(ref).read_bytes()
    w = Wizard(page, server, width=width, height=900, fake_clock=False)
    opened = w.run(OPEN, {"modules": modules(), "sliced": f"{sliced}.gcode.3mf", "plate": plate})
    return w, opened


def look(w, name, ghost=True):
    return w.run(LOOK, {"name": name, "ghost": ghost})


def changed(w, a, b):
    return w.run(CHANGED_SHARE, {"a": a, "b": b})


@pytest.mark.draws
def test_a_sliced_file_with_supports_draws_its_four_colours_its_ghost_and_changes_with_the_bar(page, front_server):
    w, opened = open_view(page, front_server, "pair-supports")
    assert opened["answer"] == {"ok": True, "layers": 132}, opened
    assert opened["state"]["segments"] > 0, "the show is answered on the frame that drew the first layer"
    top = look(w, "top")
    assert top["covered"] >= COVERED, top
    assert top["width"] > 300 and top["height"] > 200, top
    look(w, "top-bare", ghost=False)
    assert changed(w, "top", "top-bare") == 0, "the ghost is gone when every layer is shown"
    layers = w.run("return window.__preview.layer();")
    assert layers["index"] == 131 and layers["layers"] == 132
    w.run("window.__preview.setLayer(65);")
    look(w, "mid")
    mid = look(w, "mid-bare", ghost=False)
    for g, name in enumerate(("walls", "infill", "surfaces", "supports")):
        assert max(top["groups"][g], mid["groups"][g]) >= GROUP_SHOWN, (name, top, mid)
    assert changed(w, "top", "mid-bare") >= CHANGED
    assert changed(w, "mid", "mid-bare") >= GHOST_SHOWN, "the ghost of what is still to print shows above the cut"
    # the view turned to look from above changes what is drawn
    w.run("await window.__preview.setView('top');")
    look(w, "from-above")
    assert changed(w, "mid", "from-above") >= CHANGED
    assert w.problems == []


@pytest.mark.draws
def test_the_view_draws_again_after_its_drawing_context_is_lost_twice_and_reports_each_loss(page, front_server):
    w, opened = open_view(page, front_server, "spacer-1")
    assert opened["answer"]["ok"] is True
    w.run("window.__preview.setLayer(6);")
    look(w, "before")
    look(w, "before-bare", ghost=False)
    assert changed(w, "before", "before-bare") >= GHOST_SHOWN
    for n in (1, 2):
        with page.expect_request(lambda r: r.url.endswith("/api/reports/failure")) as sent:
            w.run(LOSE)
        assert json.loads(sent.value.post_data)["what"] == "drawing_context_lost"
        assert look(w, f"after-{n}")["groups"][0] >= GROUP_SHOWN
        assert changed(w, "before", f"after-{n}") == 0, (n, "every layer and the ghost drawn again as they were")
        look(w, f"after-{n}-bare", ghost=False)
        assert changed(w, "before-bare", f"after-{n}-bare") == 0, (n, "and without the ghost")
    assert w.problems == []


@pytest.mark.draws
def test_a_plate_without_supports_draws_its_three_groups_and_no_fourth(page, front_server):
    w, opened = open_view(page, front_server, "spacer-1")
    assert opened["answer"] == {"ok": True, "layers": 13}
    assert opened["groups"][3] == 0
    top = look(w, "top")
    assert top["covered"] >= SPACER_COVERED, top
    w.run("window.__preview.setLayer(6);")
    mid = look(w, "mid-bare", ghost=False)
    for g in (0, 1, 2):
        assert max(top["groups"][g], mid["groups"][g]) >= GROUP_SHOWN, (g, top, mid)
    assert w.problems == []


def test_the_layer_bar_moves_by_keys_and_tells_a_screen_reader_its_layer(page, front_server):
    w, opened = open_view(page, front_server, "spacer-1")
    assert opened["answer"]["ok"] is True
    bar = page.locator("#test-preview .layer-slider")
    assert bar.get_attribute("role") == "slider"
    assert bar.get_attribute("aria-valuenow") == "13"
    assert bar.get_attribute("aria-valuetext") == "Layer 13 of 13, 3.2 mm high"
    bar.focus()
    page.keyboard.press("ArrowDown")
    assert bar.get_attribute("aria-valuenow") == "12"
    page.keyboard.press("Home")
    assert bar.get_attribute("aria-valuenow") == "1"
    assert page.locator("#test-preview .ls-thumb span").text_content() == "Layer 1"
    # the mockup's ids, for the Preview step around the view
    assert page.locator("#test-preview #layer-slider #ls-thumb #ls-label").text_content() == "Layer 1"
    assert page.locator("#test-preview #layer-slider #ls-fill").count() == 1
    page.keyboard.press("End")
    assert bar.get_attribute("aria-valuenow") == "13"
    assert w.run("return window.__seen.layers;")[-3:] == [11, 0, 12]
    # the two small buttons under the view step one layer, never past the ends
    w.run("window.__preview.stepLayer(-1); window.__preview.stepLayer(-1);")
    assert bar.get_attribute("aria-valuenow") == "11"
    w.run("window.__preview.stepLayer(1); window.__preview.stepLayer(1); window.__preview.stepLayer(1);")
    assert bar.get_attribute("aria-valuenow") == "13"


@pytest.mark.draws
def test_reset_view_puts_the_camera_back_after_a_turn(page, front_server):
    w, opened = open_view(page, front_server, "spacer-1")
    assert opened["answer"]["ok"] is True
    look(w, "first")
    box = page.locator("#test-preview canvas").bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    page.mouse.move(box["x"] + box["width"] / 2 + 120, box["y"] + box["height"] / 2 + 40, steps=6)
    page.mouse.up()
    look(w, "turned")
    assert changed(w, "first", "turned") >= CHANGED, "a left-drag turns the view"
    w.run("window.__preview.resetView();")
    look(w, "reset")
    assert changed(w, "first", "reset") == 0


@pytest.mark.draws
def test_a_turn_pivots_about_the_point_under_the_pointer_which_stays_still_on_the_screen(page, front_server):
    # What no Node test can show: that three.js's real OrbitControls, driven by a real mouse, call
    # the entry points the orbit centre takes over (src/orbit.js), so the picked point stays put.
    w, opened = open_view(page, front_server, "spacer-1")
    assert opened["answer"]["ok"] is True
    look(w, "first")
    box = page.locator("#test-preview canvas").bounding_box()
    x0, y0 = box["width"] * 0.35, box["height"] * 0.7
    page.mouse.move(box["x"] + x0, box["y"] + y0)
    page.mouse.down()
    page.mouse.move(box["x"] + x0 + 60, box["y"] + y0 - 25, steps=4)
    where = "const c = window.__preview.orbitCentre(); return c && window.__preview.toScreen(c);"
    during = w.run(where)
    page.mouse.move(box["x"] + x0 + 140, box["y"] + y0 + 30, steps=4)
    page.mouse.up()
    after = w.run(where)
    look(w, "turned")
    assert changed(w, "first", "turned") >= CHANGED, "the view turned"
    for seen in (during, after):
        assert seen is not None, "a point was picked under the pointer"
        assert abs(seen[0] - x0) < 1.5 and abs(seen[1] - y0) < 1.5, (seen, (x0, y0))


def test_dragging_the_bar_goes_through_the_layers_with_the_look_while_moving(page, front_server):
    w, opened = open_view(page, front_server, "pair-supports")
    assert opened["answer"]["ok"] is True
    box = page.locator("#test-preview .layer-slider").bounding_box()
    x = box["x"] + box["width"] / 2
    page.mouse.move(x, box["y"] + 2)
    page.mouse.down()
    page.mouse.move(x, box["y"] + box["height"] / 2, steps=8)
    assert w.run("return window.__preview.atRest();") is False, "the bar held down is a move"
    assert w.run("return window.__preview.state().moving;") is True, "each frame of the drag draws the look while moving"
    page.mouse.up()
    assert w.run("return window.__preview.state().moving;") is False
    index = w.run("return window.__preview.layer().index;")
    assert 50 < index < 80, index
    w.run("await window.__preview.untilRest();")
    assert w.run("return window.__preview.atRest();") is True


def test_the_bar_pressed_and_held_without_moving_is_a_move_until_released(page, front_server):
    w, opened = open_view(page, front_server, "spacer-1")
    assert opened["answer"]["ok"] is True
    w.run("await window.__preview.untilRest();")
    box = page.locator("#test-preview .layer-slider").bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    assert w.run("return window.__preview.state().moving;") is True
    assert w.run("return window.__preview.atRest();") is False
    page.mouse.up()
    w.run("await window.__preview.untilRest();")
    assert w.run("return window.__preview.atRest();") is True


def test_the_sliced_file_is_read_off_the_main_thread_with_progress_and_a_drawing_summary(page, front_server):
    w, opened = open_view(page, front_server, "pair-supports")
    assert w.run("return [...new Set(window.__seen.progress)];") == ["unpacking", "reading", "preparing"]
    summary = opened["summary"]
    assert summary["view"] == "preview"
    assert summary["instances"] == 2
    assert summary["sliced_file_bytes"] == (SLICED / "pair-supports.gcode.3mf").stat().st_size
    assert summary["sliced_file_lines"] > 200_000
    # Durations on the real clock: that they are measured, not how long they are (measure-preview's).
    assert summary["first_layer_ms"] > 0
    assert summary["longest_hold_ms"] >= 0
    assert summary["fps_typical"] is None and summary["fps_worst"] is None, "no frame rate before the view has moved"
    moved = w.run("return await window.__preview.drive('turn', 12);")
    assert moved["frames"] >= 12
    after = w.run("return window.__preview.summary();")
    assert after["fps_typical"] > 0 and after["fps_worst"] > 0


def test_a_browser_without_3d_drawing_ends_in_the_wizards_report_and_one_report_to_the_server(page, front_server):
    """A browser whose WebGL 2 is turned off gives no context: the view says so, never a blank."""
    front_server.files["/test-files/spacer-1.gcode.3mf"] = (SLICED / "spacer-1.gcode.3mf").read_bytes()
    page.add_init_script("""
        const get = HTMLCanvasElement.prototype.getContext;
        HTMLCanvasElement.prototype.getContext = function (kind, ...rest) { return kind === 'webgl2' && this.closest('#test-preview') ? null : get.call(this, kind, ...rest); };
    """)
    w = Wizard(page, front_server, width=680, height=900, fake_clock=False)
    with page.expect_request(lambda r: r.url.endswith("/api/reports/failure")) as sent:
        opened = w.run(OPEN, {"modules": modules(), "sliced": "spacer-1.gcode.3mf", "plate": None})
    error = opened["answer"]["error"]
    assert error["code"] == "wizard.preview_not_drawable"
    assert error["message"] == "This browser cannot draw the layer preview: its 3D drawing is turned off or missing."
    assert json.loads(sent.value.post_data)["what"] == "page_failed"
    assert w.problems == []


def test_a_file_that_is_not_a_sliced_file_ends_in_the_wizards_report_and_one_report_to_the_server(page, front_server):
    front_server.files["/test-files/bad.gcode.3mf"] = b"this is not an archive"
    w = Wizard(page, front_server, width=680, height=900, fake_clock=False)
    with page.expect_request(lambda r: r.url.endswith("/api/reports/failure")) as sent:
        opened = w.run(OPEN, {"modules": modules(), "sliced": "bad.gcode.3mf", "plate": None})
    assert opened["answer"]["ok"] is False
    error = opened["answer"]["error"]
    assert error["code"] == "wizard.preview_unreadable"
    assert error["message"] == "Something went wrong inside PenguinSlicer."      # the service's words
    body = json.loads(sent.value.post_data)
    assert body["what"] == "page_failed"
    assert "not a zip archive" in body["detail"]
    assert page.locator("#test-preview .layer-slider").is_hidden()
    assert [what for what, _ in w.run("return window.__seen.reports;")] == ["page_failed"], "reported once, not twice"
    assert w.problems == []


def test_the_drawing_buffer_follows_the_browsers_zoom_where_3d_is_drawn_by_a_graphics_card(page, front_server):
    # Only a browser shows it: the drawing buffer against the screen's pixel ratio after a zoom.
    w = Wizard(page, front_server, width=680, height=900, fake_clock=False)
    w.run(OPEN, {"modules": modules(), "sliced": None, "plate": None, "software": False})
    canvas = "#test-preview canvas"
    w.until(DRAWING_BUFFER, [canvas, 1])
    for factor in (2, 1):
        zoom(page, factor, 680, 900)
        w.until(DRAWING_BUFFER, [canvas, factor])
    assert w.problems == []


def test_the_first_layer_is_timed_from_the_moment_the_caller_gives(page, front_server):
    front_server.files["/test-files/spacer-1.gcode.3mf"] = (SLICED / "spacer-1.gcode.3mf").read_bytes()
    w = Wizard(page, front_server, width=680, height=900, fake_clock=False)
    w.run(OPEN, {"modules": modules(), "sliced": None, "plate": None})
    r = w.run("""
        const view = window.__preview;
        const bytes = await (await fetch('/test-files/spacer-1.gcode.3mf')).arrayBuffer();
        const answer = await view.show(bytes, null, { since: window.__frames.now() - 100000 });
        return { answer, first: view.summary().first_layer_ms };
    """)
    assert r["answer"] == {"ok": True, "layers": 13}
    assert r["first"] >= 100000, r


# Every buffer, vertex array, framebuffer, renderbuffer, program, shader and fence made on the
# layer preview's own canvas, and every one deleted, counted by kind.
COUNT_GL = """
    window.__gl = { made: {}, deleted: {} };
    const kinds = ['Buffer', 'VertexArray', 'Framebuffer', 'Renderbuffer', 'Program', 'Shader'];
    const mine = (gl) => gl.canvas.closest && gl.canvas.closest('#test-preview');
    const proto = WebGL2RenderingContext.prototype;
    for (const kind of [...kinds, 'Sync']) {
        const make = kind === 'Sync' ? 'fenceSync' : 'create' + kind, drop = 'delete' + kind;
        const realMake = proto[make], realDrop = proto[drop];
        proto[make] = function (...args) {
            const o = realMake.apply(this, args);
            if (o && mine(this)) { window.__gl.made[kind] = (window.__gl.made[kind] || new Set()).add(o); }
            return o;
        };
        proto[drop] = function (o) {
            if (o && mine(this) && window.__gl.made[kind] && window.__gl.made[kind].has(o)) window.__gl.made[kind].delete(o);
            return realDrop.call(this, o);
        };
    }
"""


def test_a_new_show_and_destroy_give_back_every_object_of_the_earlier_drawing(page, front_server):
    """Nothing of an earlier drawing waits for garbage collection: with little memory to spare
    at the heaviest plate, a second show must not hold two drawings' worth."""
    front_server.files["/test-files/spacer-1.gcode.3mf"] = (SLICED / "spacer-1.gcode.3mf").read_bytes()
    page.add_init_script(COUNT_GL)
    w = Wizard(page, front_server, width=680, height=900, fake_clock=False)
    w.run(OPEN, {"modules": modules(), "sliced": None, "plate": None})
    left = w.run("""
        const view = window.__preview;
        const bytes = await (await fetch('/test-files/spacer-1.gcode.3mf')).arrayBuffer();
        const count = () => Object.fromEntries(Object.entries(window.__gl.made).map(([k, s]) => [k, s.size]));
        await view.show(bytes, null);
        await view.untilRest();
        const one = count();
        await view.show(bytes, null);
        await view.untilRest();
        const two = count();
        view.destroy();
        return { one, two, after: count() };
    """)
    assert left["one"].get("Buffer", 0) > 0, left
    assert left["two"] == left["one"], "a second show holds one drawing, not two"
    assert all(n == 0 for n in left["after"].values()), left
    assert w.problems == []


def test_drawing_code_that_fails_when_built_again_after_a_lost_context_is_told_to_the_caller(page, front_server):
    page.add_init_script(BREAK)
    w, opened = open_view(page, front_server, "spacer-1")
    assert opened["answer"]["ok"] is True
    w.run("window.__break = 'createVertexArray';")
    with page.expect_request(lambda r: r.url.endswith("/api/reports/failure")) as lost:
        w.run("""
            const view = window.__preview, ext = view.canvas.getContext('webgl2').getExtension('WEBGL_lose_context');
            await new Promise((resolve) => { view.canvas.addEventListener('webglcontextlost', resolve, { once: true }); ext.loseContext(); });
            window.__ext = ext;
        """)
    assert json.loads(lost.value.post_data)["what"] == "drawing_context_lost"
    with page.expect_request(lambda r: r.url.endswith("/api/reports/failure")) as sent:
        w.run("""
            await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
            window.__ext.restoreContext();
        """)
        w.until("return window.__seen.failures.length > 0;")
    seen = w.run("return window.__seen;")
    assert [f["code"] for f in seen["failures"]] == ["wizard.preview_failed"]
    assert "the drawing could not be built" in seen["failures"][0]["detail"]
    assert "broken on purpose in createVertexArray" in seen["failures"][0]["detail"]
    assert json.loads(sent.value.post_data)["what"] == "page_failed"
    assert [what for what, _ in seen["reports"]] == ["drawing_context_lost", "page_failed"]
    assert page.locator("#test-preview .layer-slider").is_hidden()
    assert w.run("return window.__preview.state().scheduled;") is False
    assert w.problems == []


# The view's WebGL 2 made to fail on purpose: `window.__break` names the call that throws, only on
# the layer preview's own canvas.
BREAK = """
    for (const name of ['createVertexArray', 'drawElements']) {
        const real = WebGL2RenderingContext.prototype[name];
        WebGL2RenderingContext.prototype[name] = function (...args) {
            if (window.__break === name && this.canvas.closest && this.canvas.closest('#test-preview')) throw new Error('broken on purpose in ' + name);
            return real.apply(this, args);
        };
    }
"""


def test_drawing_code_that_fails_while_building_ends_in_the_wizards_report_one_report_and_no_bar(page, front_server):
    front_server.files["/test-files/spacer-1.gcode.3mf"] = (SLICED / "spacer-1.gcode.3mf").read_bytes()
    page.add_init_script(BREAK)
    w = Wizard(page, front_server, width=680, height=900, fake_clock=False)
    w.run("window.__break = 'createVertexArray';")
    with page.expect_request(lambda r: r.url.endswith("/api/reports/failure")) as sent:
        opened = w.run(OPEN, {"modules": modules(), "sliced": "spacer-1.gcode.3mf", "plate": None})
    error = opened["answer"]["error"]
    assert error["code"] == "wizard.preview_failed"
    assert error["message"] == "Something went wrong inside PenguinSlicer."
    body = json.loads(sent.value.post_data)
    assert body["what"] == "page_failed"
    assert "broken on purpose in createVertexArray" in body["detail"]
    assert page.locator("#test-preview .layer-slider").is_hidden(), "a failed view shows no bar that moves nothing"
    seen = w.run("return window.__seen;")
    assert [what for what, _ in seen["reports"]] == ["page_failed"], "reported once"
    assert seen["failures"] == [], "a failure before the first layer is the show's answer"
    assert w.problems == []


def test_drawing_code_that_fails_after_the_first_layer_is_told_to_the_caller_and_reported_once(page, front_server):
    page.add_init_script(BREAK)
    w, opened = open_view(page, front_server, "spacer-1")
    assert opened["answer"]["ok"] is True
    # The show answers on the first frame with a layer drawn, and the drawing goes on over the
    # next frames (the real clock runs here), so the fault is armed only once the report is
    # listened for: armed before, the next frame failed and sent the report unseen.
    with page.expect_request(lambda r: r.url.endswith("/api/reports/failure")) as sent:
        w.run("window.__break = 'drawElements';")
        w.run("window.__preview.setLayer(3);")
        w.until("return window.__seen.failures.length > 0;")
    seen = w.run("return window.__seen;")
    assert [f["code"] for f in seen["failures"]] == ["wizard.preview_failed"]
    assert "broken on purpose in drawElements" in seen["failures"][0]["detail"]
    assert json.loads(sent.value.post_data)["what"] == "page_failed"
    assert [what for what, _ in seen["reports"]] == ["page_failed"]
    assert page.locator("#test-preview .layer-slider").is_hidden()
    assert w.run("return window.__preview.state().scheduled;") is False
    # The caller may show the file again, which draws once the fault is gone.
    again = w.run("""
        window.__break = null;
        const bytes = await (await fetch('/test-files/spacer-1.gcode.3mf')).arrayBuffer();
        return await window.__preview.show(bytes, null);
    """)
    assert again == {"ok": True, "layers": 13}
    assert page.locator("#test-preview .layer-slider").is_visible()
    assert w.problems == []


def test_a_later_show_or_destroy_stops_the_earlier_show_and_its_worker_at_once(page, front_server):
    front_server.files["/test-files/pair-supports.gcode.3mf"] = (SLICED / "pair-supports.gcode.3mf").read_bytes()
    w = Wizard(page, front_server, width=680, height=900, fake_clock=False)
    w.run(OPEN, {"modules": modules(), "sliced": None, "plate": None})
    r = w.run("""
        const view = window.__preview, seen = window.__seen;
        const bytes = await (await fetch('/test-files/pair-supports.gcode.3mf')).arrayBuffer();
        const first = view.show(bytes, null);
        const second = view.show(bytes, null);
        const firstStopped = seen.workers[0].terminated, secondStopped = seen.workers[1].terminated;
        const answers = [await first, await second];
        const third = view.show(bytes, null);
        view.destroy();
        const thirdStopped = seen.workers[2].terminated;
        return { answers, firstStopped, secondStopped, thirdStopped, third: await third, workers: seen.workers.length,
                 left: document.querySelectorAll('#test-preview canvas, #test-preview .layer-slider').length };
    """)
    assert r["answers"][0] == {"ok": False, "stopped": True}
    assert r["firstStopped"] is True and r["secondStopped"] is False, "the earlier worker is stopped at once"
    assert r["answers"][1] == {"ok": True, "layers": 132}
    assert r["third"] == {"ok": False, "stopped": True}
    assert r["thirdStopped"] is True
    assert r["workers"] == 3
    assert r["left"] == 0
    assert w.problems == []


# The walls' pixels of the full look without the ghost: the share at the walls' blue darkened (any
# shade under 0.95) and the share lightened (1.05 or over), each pixel's shade read from its blue.
WALL_SHADES = """
    const { COLOURS } = window.__colours;
    const look = await window.__preview.look({ ghost: false });
    const px = look.pixels, base = COLOURS[0].map((v) => v * 255);
    let darker = 0, lighter = 0;
    for (let i = 0; i < px.length; i += 4) {
        const s = px[i + 2] / base[2];
        if (Math.abs(px[i] - base[0] * s) + Math.abs(px[i + 1] - base[1] * s) > 10) continue;
        if (s < 0.95 && s > 0.5) darker++;
        else if (s >= 1.05 && s < 1.7) lighter++;
    }
    const all = px.length / 4;
    return { darker: darker / all, lighter: lighter / all };
"""


@pytest.mark.draws
def test_the_walls_are_shaded_by_darkening_only(page, front_server):
    w, opened = open_view(page, front_server, "spacer-1")
    assert opened["answer"]["ok"] is True
    w.run("window.__preview.setLayer(9);")
    for view in ("default", "edge-on", "edge-on-side"):
        w.run(f"await window.__preview.setView('{view}');")
        shades = w.run(WALL_SHADES)
        assert shades["darker"] >= GROUP_SHOWN, (view, shades)
        assert shades["lighter"] == 0, (view, shades)
    assert w.problems == []
