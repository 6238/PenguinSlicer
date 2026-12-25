"""Signing in with Onshape, in a browser, against the real front server with the development
identity off and its sign-in sent to a stand-in for Onshape on loopback (joined/onshape.py).

What only this shows, and no fast test can: the real wizard's build and the real front server's
trip agree in a real browser. The front server's fast tests drive the trip with a test client,
which keeps any cookie and follows nothing by a browser's rules; the wizard's fast tests drive it
against fake front servers. Here Chromium follows the real redirects across two origins (the
front server, Onshape, back to the callback), keeps the trip's own cookie by its real path and
attributes and sends it back to the callback, and the page opens signed in as the Onshape user;
the page's Sign out lands on the front server's signed-out page with nothing sent to Onshape;
and a refused trip ends on the front server's failed sign-in page, not the wizard's. Over plain
HTTP on one machine, so the hosted defences (the mark and the origin) are off here; they are
the front server's fast tests' (the wizard's record, "What the joined test should walk", items
2, 3 and the sign-in of 1).
"""

import secrets
import socket

import pytest

from joined.browser import WIZARD_DIST, Wizard
from joined.onshape import COMPANY, USER, OnshapeStandIn
from joined.servers import FrontServer


@pytest.fixture
def onshape():
    standin = OnshapeStandIn("joined-client-id", "joined-client-secret-" + secrets.token_hex(4))
    standin.start()
    try:
        yield standin
    finally:
        standin.stop()


@pytest.fixture
def onshape_front(tmp_path, slice_service, onshape):
    """The front server serving the wizard's build, signing in with the stand-in for Onshape:
    its public address must be known before it starts, since the callback names it."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    front = FrontServer(tmp_path / "front", slice_service.url, wizard_dist=WIZARD_DIST,
                        env={"PENGUIN_DEV_IDENTITY": "", **onshape.settings(),
                             "PENGUIN_BASE_URL": f"http://127.0.0.1:{port}"})
    front.port = port
    try:
        yield front.start()
    finally:
        front.close()


def me(w):
    return w.page.evaluate("async () => { const a = await fetch('/api/me'); "
                           "return [a.status, await a.json()]; }")


def test_a_browser_signs_in_with_onshape_signs_out_and_a_refused_trip_ends_on_the_front_servers_page(
        browser, onshape_front, onshape):
    context = browser.new_context()
    try:
        # The trip: /app → /signin → Onshape's approval page → /signin/callback → /app signed in.
        w = Wizard(context, onshape_front).open()
        status, who = me(w)
        assert status == 200 and who["user"]["name"] == USER["name"]
        assert [group["id"] for group in who["groups"]] == [COMPANY["id"]]
        assert onshape.requests == ["/oauth/authorize", "/oauth/token",
                                    "/api/v13/users/sessioninfo", "/api/v13/companies"]
        assert [path.split("?")[0] for _m, path, status in w.answers
                if path.startswith("/signin")] == ["/signin", "/signin/callback"]
        lines = onshape_front.running.events("sign_in")
        assert lines and lines[-1]["onshape_calls"] == 2

        # Sign out from the page: the front server's signed-out page, nothing sent to Onshape.
        asked = len(onshape.requests)
        # The page asks the front server first, then leaves: wait for where it lands, not for
        # "a navigation", which a request of the page's cut short by the leaving also ends.
        # (A request of the page's in flight as the cookie went, answered not signed in, once
        # sent the page on the trip, which cut the leaving short and signed the user straight
        # back in: the page now makes no trip while it signs out.)
        w.page.click("#sign-out")
        w.page.wait_for_url("**/signed-out")
        assert me(w)[0] == 401
        assert len(onshape.requests) == asked

        # A refused trip ends on the front server's failed sign-in page, with its one link.
        onshape.refuse = True
        answer = w.page.goto(onshape_front.url + "/app")
        assert answer.status == 401 and "/signin/callback" in w.page.url
        assert w.page.locator("a", has_text="Sign in with Onshape").count() == 1
        assert w.page.locator("html[data-started]").count() == 0, "not the wizard's page"
        assert w.problems == []
    finally:
        context.close()
