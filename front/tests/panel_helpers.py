"""What the tests of a page in Onshape's panel share (phase 4): a front server signing in
with the fake Onshape's interface (tests/onshape_standin.py), a user signed in by a real
trip, so that the cookie holds the stand-in's tokens, and the examples of
contracts/examples/onshape-front/.

Nothing here reads the real clock or sleeps."""

import io
import json
from pathlib import Path

from front_fakes import loopback_client
from front_helpers import DEV_GROUP, RELAY_KEY, front
from onshape_standin import query_of

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "contracts" / "examples" / "onshape-front"
PAGE_ID = "0b8e4c1a-6d2f-4a3b-9c7e-1f2a3b4c5d6e"
OTHER_PAGE_ID = "7c1d9e2f-3a4b-4c5d-8e6f-0a1b2c3d4e5f"
#: The stand-in's one company, the group a user signed in by a trip is in.
COMPANY = "c0ffee0000000000000000aa"


def example(name):
    return json.loads((EXAMPLES / name).read_text())


def panel_app(tmp_path, clock, log, onshape, **extra):
    """A front server signing in with Onshape, pointed at the stand-in; the waits between
    a pick's tries pass on the test's clock at once."""
    app = front(tmp_path, clock, log, PENGUIN_DEV_IDENTITY=None,
                PENGUIN_RELAY_SECRET_KEY=RELAY_KEY, **onshape.settings(), **extra)
    app.extensions["penguin_front"]["onshape_pause"] = clock.advance
    return app


def trip(client, onshape, path="/signin"):
    """A whole trip through the stand-in: the callback's answer."""
    answer = client.get(path)
    assert answer.status_code == 302, answer.get_data(as_text=True)
    approval = answer.headers["Location"]
    with loopback_client(onshape.url) as http:
        back = http.get(approval[len(onshape.url):])
    assert back.status_code == 302
    return client.get("/signin/callback", query_string=query_of(back.headers["Location"]))


def signed_in(app, onshape):
    """A test client signed in by a real trip: its cookie holds the stand-in's tokens. The
    stand-in's record of requests then starts afresh, so a test counts its own calls."""
    client = app.test_client()
    assert trip(client, onshape).status_code == 302
    onshape.requests.clear()
    onshape.calls.clear()
    return client


def panel_headers(group=COMPANY, page_id=OTHER_PAGE_ID, **extra):
    """The headers of a changing request of a page in Onshape's panel."""
    headers = {"X-PenguinSlicer-In": "onshape", "X-PenguinSlicer-Page-Id": page_id,
               "X-PenguinSlicer-Wizard": "1", "X-PenguinSlicer-Page": "20261206T015410Z-1a2b3c4"}
    if group is not None:
        headers["X-PenguinSlicer-Group"] = group
    headers.update(extra)
    return headers


def pick_body(name="pick-request-part-studio.json", **changes):
    body = example(name)
    body.update(changes)
    return body


def post_pick(client, body=None, **headers):
    return client.post("/api/onshape/parts", json=pick_body() if body is None else body,
                       headers=panel_headers(**headers))


def post_pick_to_its_end(client, body=None, **headers):
    """A pick sent again while it answers `onshape.still_reading`, as the page does: its end."""
    for _ in range(20):
        answer = post_pick(client, body, **headers)
        if answer.status_code != 503 or answer.get_json()["code"] != "onshape.still_reading":
            return answer
    raise AssertionError("still reading after 20 requests")


class CountingStream(io.BytesIO):
    """A request's body that counts the bytes the front server reads of it."""

    def __init__(self, data):
        super().__init__(data)
        self.read_bytes = 0

    def read(self, size=-1):
        data = super().read(size)
        self.read_bytes += len(data)
        return data

    def readinto(self, buffer):
        count = super().readinto(buffer)
        self.read_bytes += count
        return count


__all__ = ["DEV_GROUP"]
