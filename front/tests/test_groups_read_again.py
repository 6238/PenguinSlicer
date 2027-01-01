"""The user's groups read again from Onshape: at a `GET /api/me` once 30 days have passed since
the last reading, in a tab and in Onshape's panel alike, and no failure of the reading fails the
request (contracts/wizard-front-server.md, "Choosing a printer")."""

from dataclasses import replace

import pytest

from front_helpers import Lines, front, sign_in
from onshape_standin import OnshapeStandIn
from panel_helpers import COMPANY, OTHER_PAGE_ID, panel_app, panel_headers, signed_in
from penguin_front.groups_again import GROUPS_READ_AGAIN_AFTER_S, GROUPS_READS_PER_HOUR

NEW = "61a9c0d2e4b7f80012345678"
PANEL = {"X-PenguinSlicer-Page-Id": OTHER_PAGE_ID, "X-PenguinSlicer-In": "onshape"}


@pytest.fixture
def onshape():
    standin = OnshapeStandIn()
    standin.start()
    yield standin
    standin.stop()


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log, onshape):
    return panel_app(tmp_path, clock, log, onshape)


@pytest.fixture
def client(app, onshape):
    signed = signed_in(app, onshape)
    onshape.companies = onshape.companies + [{"id": NEW, "name": "Another Robotics"}]
    return signed


def cookie(app, client, clock):
    """The sign-in the client's cookie holds now."""
    return app.extensions["penguin_front"]["cookie_key"].open(
        client.get_cookie("penguinslicer").value, clock.now())


def last_read(app, client, clock, seconds_ago):
    """The client's cookie as one whose groups were last read so long ago (None: a cookie of
    before, which does not say)."""
    held = cookie(app, client, clock)
    read_at = None if seconds_ago is None else int(clock.now()) - seconds_ago
    client.set_cookie("penguinslicer", app.extensions["penguin_front"]["cookie_key"].seal(
        replace(held, groups_read_at=read_at)))


def groups(answer):
    assert answer.status_code == 200, answer.get_json()
    return [group["id"] for group in answer.get_json()["groups"]]


@pytest.mark.parametrize("headers", [{}, PANEL], ids=["tab", "panel"])
def test_read_again_after_30_days(app, client, clock, log, onshape, headers):
    last_read(app, client, clock, GROUPS_READ_AGAIN_AFTER_S - 1)
    assert groups(client.get("/api/me", headers=headers)) == [COMPANY]
    assert onshape.stepped("groups") == []
    clock.advance(1)
    answer = client.get("/api/me", headers=headers)
    assert groups(answer) == [COMPANY, NEW]
    assert [c["id"] for c in answer.get_json()["configurations"]] == [
        onshape.user["id"], COMPANY, NEW]
    [line] = log.events("groups_read_again")
    assert line == {"event": "groups_read_again", "user_key": onshape.user["id"],
                    "groups": 2, "kept": 2, "calls": 1,
                    **({"page_id": OTHER_PAGE_ID} if headers else {})}
    [kept] = log.events("onshape_answer")
    assert kept["step"] == "groups" and "Another Robotics" in kept["body"]
    # The cookie holds the fresh list and when it was read: a repeat makes no call, and the
    # configuration is the user's.
    assert groups(client.get("/api/me", headers=headers)) == [COMPANY, NEW]
    assert len(onshape.stepped("groups")) == 1
    assert client.post("/api/onshape/lines", json={"lines": [
        {"seq": 1, "at_ms": 1, "kind": "width", "width_px": 1}]},
        headers=panel_headers(group=NEW)).status_code == 204


def test_a_sign_in_is_a_reading(app, client, clock, onshape):
    assert cookie(app, client, clock).groups_read_at == int(clock.now())
    assert groups(client.get("/api/me")) == [COMPANY] and onshape.calls == []


def test_a_cookie_of_before_is_read_again_once(app, client, clock, onshape):
    last_read(app, client, clock, None)
    assert groups(client.get("/api/me")) == [COMPANY, NEW]
    assert groups(client.get("/api/me")) == [COMPANY, NEW]
    assert len(onshape.stepped("groups")) == 1


def test_a_user_onshape_now_lists_in_no_group_has_only_me(app, client, clock, log, onshape):
    onshape.companies = []
    last_read(app, client, clock, None)
    me = client.get("/api/me").get_json()
    assert me["groups"] == [{"id": onshape.user["id"], "name": onshape.user["name"]}]
    assert me["configurations"] == [{"id": onshape.user["id"], "name": "Only me"}]
    [line] = log.events("groups_read_again")
    assert (line["groups"], line["kept"]) == (0, 1)


def test_the_company_header_is_ignored(client, onshape):
    answer = client.get("/api/me", headers={**PANEL, "X-PenguinSlicer-Onshape-Company": NEW})
    assert groups(answer) == [COMPANY]
    assert onshape.calls == []


def no_answer(onshape):
    onshape.stop()


def answers(status):
    return lambda onshape: onshape.plan("groups", status, {"message": "no"}, times=2)


def refuses_renewals(onshape):
    onshape.expire_tokens()
    onshape.refuse_renewals = True


@pytest.mark.parametrize("headers", [{}, PANEL], ids=["tab", "panel"])
@pytest.mark.parametrize("fails, failed", [
    (no_answer, "front.onshape_unreachable"), (answers(429), "front.onshape_unreachable"),
    (answers(500), "front.onshape_unreachable"), (answers(403), "refused"),
    (answers(401), "front.not_signed_in"), (refuses_renewals, "front.sign_in_renewing"),
], ids=["no answer", "429", "500", "refusal", "401 twice", "refused renewal"])
def test_a_failure_leaves_the_cookie(app, client, clock, log, onshape, fails, failed, headers):
    last_read(app, client, clock, None)
    fails(onshape)
    answer = client.get("/api/me", headers=headers)
    assert groups(answer) == [COMPANY]
    [line] = log.events("groups_read_again")
    assert line["failed"] == failed
    held = cookie(app, client, clock)
    assert held.groups_read_at is None and held.groups[0][0] == COMPANY


def test_tokens_renewed_for_a_reading_that_failed_are_kept(app, client, clock, onshape):
    before = cookie(app, client, clock).tokens
    last_read(app, client, clock, None)
    onshape.plan("groups", 500, {"message": "no"})
    clock.advance(3600)
    assert groups(client.get("/api/me")) == [COMPANY]
    after = cookie(app, client, clock).tokens
    assert onshape.renewals == 1 and after["refresh"] != before["refresh"]


def test_a_failed_reading_is_made_again_only_so_often_an_hour(app, client, clock, log, onshape):
    last_read(app, client, clock, None)
    onshape.plan("groups", 403, {"message": "no"}, times=GROUPS_READS_PER_HOUR)
    for _ in range(GROUPS_READS_PER_HOUR + 2):
        assert groups(client.get("/api/me")) == [COMPANY]
    assert len(onshape.stepped("groups")) == GROUPS_READS_PER_HOUR
    lines = log.events("groups_read_again")
    assert [(line["failed"], line["calls"]) for line in lines[-2:]] == [("too_often", 0)] * 2
    clock.advance(3000)
    assert groups(client.get("/api/me")) == [COMPANY]
    clock.advance(600)
    assert groups(client.get("/api/me")) == [COMPANY, NEW]


def test_no_other_request_reads_them(app, client, clock, onshape):
    last_read(app, client, clock, None)
    answer = client.post("/api/onshape/parts", json={}, headers=panel_headers(group=NEW))
    assert answer.get_json()["code"] == "front.group_not_allowed"
    assert onshape.stepped("groups") == []


def test_with_the_development_identity_nothing_calls_onshape(tmp_path, clock, onshape):
    client = front(tmp_path, clock, Lines(), **onshape.settings()).test_client()
    sign_in(client)
    assert groups(client.get("/api/me", headers=PANEL)) == ["dev-group"]
    assert onshape.calls == []


def test_a_sign_ins_own_answers_are_not_kept_whole(tmp_path, clock, log, onshape):
    signed_in(panel_app(tmp_path / "b", clock, log, onshape), onshape)
    assert log.events("onshape_answer") == []
    assert onshape.user["email"] not in str(log.lines)
