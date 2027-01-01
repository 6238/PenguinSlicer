"""Signing in and out in Chromium (wizard/README-details.md, "Signing in and signing out"), phase 3.
Each test here shows what the Node tests (tests/signing-in.test.js, tests/signing-out.test.js)
cannot: a real navigation of the tab and its sessionStorage across loads, and the panel's style
sheet hiding the step behind the failed trip's message. The navigating tests run on the real clock;
every wait is for an event.
"""
from tests_browser.conftest import Wizard
from tests_browser.fake_front_server import error_report
from tests_browser.test_layout_step import spacer

WORK_KEPT = "Your parts, layout and settings are kept in this browser."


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
    for hidden in ("#stepbar", "#config-open", "#wiz-nav", "section.step[data-step=parts]", "#wiz-summary"):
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
