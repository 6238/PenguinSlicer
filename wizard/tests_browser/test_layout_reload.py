"""The Layout step after the page comes back to its stored plate (wizard/README-details.md, "The
stored layout"), in Chromium with real parts: after a reload or a sign-in trip that lands on the
Layout step, every stored instance is drawn where it was stored, lying and turned as stored, and the
placement check is run on the stored plate before the step says anything fits, so a stored plate that
breaks a rule shows its red instances, its message and a red status line, and holds Next and the
step tabs past the Layout step as it did before the reload; no slice is submitted. The same with a
second part still arriving, whose instances join the plate when it arrives; and with the page
opened on another step, the Layout step opened after.

On the real clock, as the other Layout tests: every wait is for an event, never a duration."""
import pytest

from tests_browser.fake_front_server import held, part_record_of
from tests_browser.test_layout_step import FRAMES, open_layout, real, settle
from tests_browser.test_parts_step import choose

# Each instance as the layout holds it and as the view draws it: its lay, angle and place, whether
# the check has given it a footprint, its body colour, whether it is drawn red, and its mesh's turn
# and position as drawn (null when it is not drawn).
SEEN = """
    const v = wizard.layoutStep.view();
    return wizard.layout.model().instances.map((i) => ({
        part: i.part, lay: i.lay, angle: i.angle, x: i.x, y: i.y, checked: Boolean(i.bounds),
        colour: v ? v.colour(i.id) : null, red: v ? v.red(i.id) : null, placed: v ? v.placed(i.id) : null,
    }));
"""
# Every instance checked and drawn.
ALL_DRAWN = ("const v = wizard.layoutStep.view(); const m = wizard.layout.model(); "
             "return wizard.store.get().step === 'layout' && v && m.instances.length === arg "
             "&& m.instances.every((i) => i.bounds && v.placed(i.id));")


def stored_plate_breaking_a_rule(page, front_server):
    """Three spacers and two pulleys of the real parts, arranged; the pulleys laid on their side
    (the lay carried to both), one spacer turned by 30 degrees and moved 1 mm from another: too
    close. Waits until the plate is stored."""
    w = open_layout(page, front_server, [real("inner-spacer.stl"), real("pulley-v3.stl")], quantities={0: 3, 1: 2})
    spacers, pulleys = w.run("const [s, p] = wizard.parts.rows().map((r) => r.key); const m = wizard.layout.model().instances; "
                             "return [m.filter((i) => i.part === s), m.filter((i) => i.part === p)];")
    w.run("await wizard.layout.layOnNormal(arg, [1, 0, 0]);", pulleys[0]["id"])
    settle(w)
    a, b = spacers[0], spacers[1]
    w.run("wizard.layout.place([{ id: arg[0], x: arg[1], y: arg[2], angle: 30 }]); await wizard.layout.endDrag();",
          [b["id"], a["x"] + 1, a["y"]])
    settle(w)
    w.run("wizard.layout.clearSelection();")
    settle(w)
    before = held_state(w)
    assert before["problems"] and not before["ok"] and before["next_disabled"], before
    w.run("await wizard.storage.written();")
    return w, w.run(SEEN), before


def held_state(w):
    return w.run("""
        const m = wizard.layout.model();
        return { ok: m.status.ok, problems: m.problems.map((p) => p.what), layoutProblem: wizard.store.get().layoutProblem,
                 alert: document.querySelector('#layout-alert .first').textContent,
                 alert_ok: document.querySelector('#layout-alert').classList.contains('ok'),
                 errors: [...document.querySelectorAll('#layout-errors .msg.error .what')].map((e) => e.textContent),
                 next_disabled: document.querySelector('#btn-next').disabled };
    """)


def close(a, b, tol=1e-6):
    return all(abs(x - y) <= tol for x, y in zip(a, b, strict=True))


def assert_drawn_as_stored(now, stored):
    assert len(now) == len(stored)
    for n, (i, s) in enumerate(zip(now, stored)):
        assert i["part"] == s["part"] and close(i["lay"], s["lay"]) and i["angle"] == s["angle"], (n, i, s)
        assert close([i["x"], i["y"]], [s["x"], s["y"]]), (n, i, s)
        assert i["checked"], f"instance {n} has no footprint: the placement check was not run on it"
        assert i["placed"] is not None, f"instance {n} is not drawn"
        # drawn lying, turned and placed as before the reload
        assert close(i["placed"]["q"], s["placed"]["q"]) and close(i["placed"]["p"], s["placed"]["p"], 1e-3), (n, i, s)
        assert i["colour"] == s["colour"] and i["red"] == s["red"], (n, i, s)


def coloured_pixels(w):
    return w.run("""
        const v = wizard.layoutStep.view(); v.invalidate();
        await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
        const { pixels: px } = v.snapshot();
        let n = 0;
        for (let i = 0; i < px.length; i += 4) if (Math.max(px[i], px[i + 1], px[i + 2]) - Math.min(px[i], px[i + 1], px[i + 2]) > 24) n++;
        return n;
    """)


def assert_held_as_before(w, before):
    now = held_state(w)
    assert now == before, (now, before)
    assert not now["alert_ok"] and now["alert"] == now["problems"][0]
    assert now["errors"] == now["problems"]


def back_on_the_layout_step(w, how, front_server):
    if how == "reload":
        w.reload()
    else:
        # a sign-in trip: the front server no longer reads the cookie, so the page goes to sign in
        # and comes back to the same address
        front_server.new_cookie_key()
        w.page.reload()
        w.wait_opened()
        assert any(p.startswith("/signin") for p in front_server.requests), "the page went on the sign-in trip"


@pytest.mark.parametrize("how", ["reload", "sign-in trip"])
def test_coming_back_on_the_layout_step_draws_and_checks_every_stored_instance(page, front_server, how):
    w, stored, before = stored_plate_breaking_a_rule(page, front_server)
    assert sum(1 for i in stored if i["red"]) == 2
    back_on_the_layout_step(w, how, front_server)
    w.until(ALL_DRAWN, len(stored))
    settle(w)
    assert_drawn_as_stored(w.run(SEEN), stored)
    assert coloured_pixels(w) > 0
    # the stored plate breaks a rule: its red instances, its message, a red status line, Next held
    assert_held_as_before(w, before)
    assert w.problems == []


def test_next_and_the_tabs_past_the_layout_step_stay_held_after_a_reload_and_nothing_is_sliced(page, front_server):
    w, stored, before = stored_plate_breaking_a_rule(page, front_server)
    w.reload()
    w.until(ALL_DRAWN, len(stored))
    settle(w)
    assert w.page.locator("#btn-next").is_disabled()
    w.page.click("#btn-next", force=True)          # a click on the held button moves nothing
    w.run(FRAMES)
    assert w.run("return wizard.store.get().step;") == "layout"
    line = w.page.locator("#step-why")
    for step in ("preview", "send"):
        w.page.click(f"#stepbar li[data-step={step}]")
        w.run(FRAMES)
        assert line.is_visible() and line.inner_text().startswith("Layout first: "), line.inner_text()
        assert w.run("return wizard.store.get().step;") == "layout"
    w.run("await wizard.layout.idle();")
    assert not [p for p in front_server.requests if p.startswith("/api/slices")], "no slice was submitted"
    assert w.problems == []


def test_a_reload_with_a_second_part_still_arriving_checks_the_plate_and_the_part_joins_when_it_arrives(page, front_server):
    w, stored, before = stored_plate_breaking_a_rule(page, front_server)
    third = real("elevator-block-top.stl")
    record = part_record_of("/api/parts?units=mm", third[1])
    # its upload unanswered when the page reloads, and the upload made again after it held too
    first, again = held(201, record), held(201, record)
    front_server.script("POST", "/api/parts", first, again)
    w.page.click("#stepbar li[data-step=parts]")
    choose(w, third)
    assert first.arrived.wait(10)
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.store.get().step === 'layout';")
    w.run("await wizard.storage.written();")
    w.reload()
    assert again.arrived.wait(10)
    w.until(ALL_DRAWN, len(stored))
    settle(w)
    assert w.run("return wizard.parts.rows().map((r) => r.arriving);") == [False, False, True]
    assert_drawn_as_stored(w.run(SEEN), stored)
    assert_held_as_before(w, before)
    # the part arrives and joins the plate; the stored instances stay where they were
    again.release()
    w.until(ALL_DRAWN, len(stored) + 1)
    settle(w)
    now = w.run(SEEN)
    assert_drawn_as_stored(now[:len(stored)], stored)
    assert held_state(w)["next_disabled"]
    assert w.problems == []


def test_opened_on_another_step_the_layout_step_opened_after_draws_and_checks_the_stored_plate(page, front_server):
    w, stored, before = stored_plate_breaking_a_rule(page, front_server)
    w.page.click("#stepbar li[data-step=parts]")
    w.run("await wizard.storage.written();")
    w.reload()
    w.until("return (async () => { await wizard.parts.idle(); await wizard.layout.idle(); return wizard.store.get().step === 'parts'; })();")
    w.page.click("#stepbar li[data-step=layout]")
    w.until(ALL_DRAWN, len(stored))
    settle(w)
    assert_drawn_as_stored(w.run(SEEN), stored)
    assert_held_as_before(w, before)
    assert w.problems == []
