"""Signing in and out, and the group details, in Chromium (wizard/README-details.md, "Signing in and
signing out", "A user in several groups, outside Onshape"), phase 3. Each test here shows what the
Node tests (tests/signing-in.test.js, tests/signing-out.test.js, tests/groups.test.js) cannot: a
real navigation of the tab and its sessionStorage across loads, the panel's style sheet hiding the
step behind the failed trip's message, the joined box's focus, Escape and click elsewhere, and a
reload into the new group. The navigating tests run on the real clock; every wait is for an event.
"""
from tests_browser.conftest import Wizard
from tests_browser.fake_front_server import error_report
from tests_browser.test_layout_step import spacer

ME = {"user": {"id": "5f0c2a9e1b7d4c3a8e6f1234", "name": "Alex Chen"},
      "groups": [{"id": "61a9c0d2e4b7f80012345678", "name": "6238 (Popcorn Penguins)"},
                 {"id": "6202bb11c0ffee0098765432", "name": "FRC 1678"}]}
WORK_KEPT = "Your parts, layout and settings are kept in this browser."


def configuration_named(name):
    from tests_browser.fake_front_server import built_in_default_answer
    return (200, {**built_in_default_answer(name), "revision": "r1"})


def test_a_trip_that_comes_back_still_not_signed_in_shows_its_message_in_place_of_the_step_and_does_not_leave_again(page, front_server):
    """The browser withholds the cookie: the page makes one trip, comes back refused, and shows the
    message with Sign in with Onshape in place of the step, the header's first line kept and
    nothing else of the panel; only a press of the button makes the trip again."""
    w = Wizard(page, front_server, fake_clock=False)
    w.answered()
    front_server.withhold_cookie = True
    front_server.new_cookie_key()
    with w.page.expect_navigation():
        w.run("wizard.api.get('/api/me');")
    w.page.wait_for_selector("#in-place .msg.error")
    assert [p for p in front_server.requests if p.startswith("/signin")] == ["/signin?return=%2Fapp"]
    message = w.page.locator("#in-place .msg")
    refusal = error_report("front.not_signed_in")
    assert message.locator(".what").inner_text() == refusal["message"]
    assert message.locator(".todo").all_inner_texts() == [refusal["remedy"], WORK_KEPT]
    for hidden in ("#stepbar", "#config-info", "#wiz-nav", "section.step[data-step=parts]", "#wiz-summary"):
        assert not w.page.locator(hidden).is_visible(), hidden
    assert w.page.locator("#wiz-header .brand").is_visible()
    assert w.page.locator("#pstat").is_visible() or front_server.printer is None
    # the button makes the trip again, and only it
    with w.page.expect_navigation():
        message.get_by_role("button", name="Sign in with Onshape").click()
    w.page.wait_for_selector("#in-place .msg.error")
    assert [p for p in front_server.requests if p.startswith("/signin")] == ["/signin?return=%2Fapp"] * 2
    assert [p for p in w.problems if "status of 401" not in p] == []


def test_sign_out_sits_under_back_and_next_on_every_step_and_leaves_for_the_signed_out_page_keeping_the_work(page, front_server):
    w = Wizard(page, front_server, fake_clock=False)
    w.page.check("#upload-units input[value=mm]")
    w.page.set_input_files("#f-upload", [{"name": spacer()[0], "mimeType": "application/octet-stream", "buffer": spacer()[1]}])
    w.until("return wizard.parts.rows().length === 1 && wizard.parts.rows().every((r) => !r.arriving);")
    link = w.page.locator("#sign-out")
    for step in ("parts", "settings"):
        w.set({"step": step})
        assert link.is_visible()
        assert link.inner_text() == "Sign out"
        back = w.page.locator("#btn-back").bounding_box()
        box = link.bounding_box()
        assert box["y"] >= back["y"] + back["height"], f"under Back and Next on the {step} step"
    plate = w.run("return wizard.storage.plate().plate_id;")
    with w.page.expect_navigation():
        link.click()
    w.page.wait_for_selector("#signed-out")
    signouts = [h for (m, p, h) in front_server.request_headers if p == "/api/signout"]
    assert len(signouts) == 1 and signouts[0].get("x-penguinslicer-wizard") == "1"
    # the stored work is left where it is: the same user, signing in again, finds it
    front_server.new_cookie_key()
    w.page.goto(front_server.url + "app")
    w.wait_opened()
    assert w.run("return wizard.storage.plate().plate_id;") == plate
    w.until("return wizard.parts.rows().length === 1;")


def test_the_group_details_open_from_the_name_close_three_ways_and_a_change_with_work_asks_then_opens_in_the_new_group(page, front_server):
    w = Wizard(page, front_server, fake_clock=False)
    name = w.page.locator("#group-name")
    assert name.is_visible() and not w.page.locator("#config-name").is_visible(), "a user in two groups: the name is a button"
    pop = w.page.locator("#group-pop")
    # name again, Escape, a click elsewhere
    name.click()
    assert pop.is_visible()
    rows = pop.locator(".gp-row")
    assert rows.locator(".gp-name").all_inner_texts() == ["6238 (Popcorn Penguins)", "FRC 1678"]
    assert rows.locator(".gp-check").all_inner_texts() == ["✓", ""]
    assert rows.nth(0).get_attribute("aria-checked") == "true"
    assert w.run("return document.activeElement.classList.contains('current');"), "the current row has the focus"
    name.click()
    assert not pop.is_visible()
    name.click()
    w.page.keyboard.press("Escape")
    assert not pop.is_visible()
    name.click()
    w.page.click("#wiz-body", position={"x": 5, "y": 5})
    assert not pop.is_visible()
    # with a part on the plate: the confirmation; Cancel keeps everything
    w.page.check("#upload-units input[value=mm]")
    w.page.set_input_files("#f-upload", [{"name": spacer()[0], "mimeType": "application/octet-stream", "buffer": spacer()[1]}])
    w.until("return wizard.parts.rows().length === 1 && wizard.parts.rows().every((r) => !r.arriving);")
    name.click()
    rows.nth(1).click()
    confirm = w.page.locator(".confirm-pop")
    assert confirm.locator("p").inner_text() == "Change to FRC 1678? Your parts, layout and settings are cleared."
    confirm.get_by_role("button", name="Cancel").click()
    assert w.run("return wizard.parts.rows().length;") == 1
    # going ahead: the page opens again in the new group, with an empty plate and its configuration
    front_server.script("GET", "/api/configuration", configuration_named("FRC 1678"))
    name.click()
    rows.nth(1).click()
    with w.page.expect_navigation():
        w.page.locator(".confirm-pop").get_by_role("button", name="Change").click()
    w.wait_opened()
    assert w.run("return wizard.store.get().group;") == ME["groups"][1]["id"]
    assert w.run("return wizard.storage.plate().parts.length;") == 0
    assert name.inner_text() == "FRC 1678"
    configuration = [h for (m, p, h) in front_server.request_headers if p.split("?")[0] == "/api/configuration"][-1]
    assert configuration["x-penguinslicer-group"] == ME["groups"][1]["id"]
    assert w.page.locator("#notices .notice").count() == 0
    assert w.problems == []
