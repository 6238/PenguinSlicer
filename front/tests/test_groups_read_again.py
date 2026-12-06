"""The user's groups read again from Onshape: only `GET /api/me` inside Onshape's panel,
naming a company the cookie does not list, reads them, once; the company is kept straight
after the first group through the cut to 3,800 bytes (contracts/wizard-front-server.md,
"Inside Onshape's panel", `GET /api/me`)."""

import pytest

from front_helpers import Lines, front, sign_in
from onshape_standin import OnshapeStandIn
from panel_helpers import COMPANY, OTHER_PAGE_ID, panel_app, panel_headers, signed_in
from penguin_front.groups_again import GROUPS_READS_PER_HOUR, NOT_IN_COMPANY_S

NEW = "61a9c0d2e4b7f80012345678"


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
def client(tmp_path, clock, log, onshape):
    return signed_in(panel_app(tmp_path, clock, log, onshape), onshape)


def me(client, company=NEW, inside=True):
    headers = {"X-PenguinSlicer-Page-Id": OTHER_PAGE_ID}
    if inside:
        headers["X-PenguinSlicer-In"] = "onshape"
    if company is not None:
        headers["X-PenguinSlicer-Onshape-Company"] = company
    return client.get("/api/me", headers=headers)


def test_a_company_the_cookie_does_not_list_is_read_again_once(client, log, onshape):
    onshape.companies = onshape.companies + [{"id": NEW, "name": "Another Robotics"}]
    answer = me(client)
    assert answer.status_code == 200
    assert [g["id"] for g in answer.get_json()["groups"]] == [COMPANY, NEW]
    assert len(onshape.stepped("groups")) == 1
    [line] = log.events("groups_read_again")
    assert line == {"event": "groups_read_again", "page_id": OTHER_PAGE_ID,
                    "user_key": onshape.user["id"], "company": NEW, "found": True,
                    "groups": 2, "kept": 2, "calls": 1}
    [kept] = log.events("onshape_answer")
    assert kept["step"] == "groups" and "Another Robotics" in kept["body"]
    assert kept["status"] == 200 and kept["cut"] is False
    # The cookie now lists it: a repeat makes no call, and the group is accepted.
    assert me(client).status_code == 200
    assert len(onshape.stepped("groups")) == 1
    assert client.post("/api/onshape/lines", json={"lines": [
        {"seq": 1, "at_ms": 1, "kind": "width", "width_px": 1}]},
        headers=panel_headers(group=NEW)).status_code == 204


def test_a_company_onshape_does_not_list_leaves_the_fresh_list(client, log, onshape):
    answer = me(client)
    assert [g["id"] for g in answer.get_json()["groups"]] == [COMPANY]
    assert log.events("groups_read_again")[0]["found"] is False


def test_a_user_onshape_now_lists_in_no_company_is_a_group_of_one(client, log, onshape):
    onshape.companies = []
    groups = me(client).get_json()["groups"]
    assert groups == [{"id": onshape.user["id"], "name": onshape.user["name"]}]
    line = log.events("groups_read_again")[0]
    assert (line["found"], line["groups"], line["kept"]) == (False, 0, 1)


def test_the_company_is_kept_straight_after_the_first_group_through_the_cut(client, log,
                                                                         onshape):
    many = [{"id": f"{n:024x}", "name": "G" * 70 + str(n)} for n in range(1, 60)]
    onshape.companies = onshape.companies + many + [{"id": NEW, "name": "Last Robotics"}]
    groups = [g["id"] for g in me(client).get_json()["groups"]]
    assert groups[:2] == [COMPANY, NEW] and len(groups) < 61
    line = log.events("groups_read_again")[0]
    assert (line["groups"], line["kept"]) == (61, len(groups))
    assert [g["id"] for g in client.get("/api/me").get_json()["groups"]] == groups


@pytest.mark.parametrize("inside, company", [(False, NEW), (True, "nope"), (True, None),
                                             (True, COMPANY), (True, COMPANY.upper())])
def test_nothing_else_reads_the_groups_again(client, onshape, inside, company):
    assert me(client, company, inside).status_code == 200
    assert onshape.stepped("groups") == []


def test_no_other_request_reads_them(client, onshape):
    answer = client.post("/api/onshape/parts", json={},
                         headers=panel_headers(group=NEW,
                                               **{"X-PenguinSlicer-Onshape-Company": NEW}))
    assert answer.get_json()["code"] == "front.group_not_allowed"
    assert onshape.stepped("groups") == []


def test_onshape_not_answering_is_a_quiet_retry(client, log, onshape):
    onshape.stop()
    answer = me(client)
    assert answer.status_code == 503
    assert answer.get_json()["code"] == "front.onshape_unreachable"
    assert log.events("groups_read_again")[0]["failed"] == "front.onshape_unreachable"


@pytest.mark.parametrize("status", [429, 500])
def test_onshape_asking_to_wait_or_failing_is_a_quiet_retry(client, log, onshape, status):
    onshape.plan("groups", status, {"message": "later"})
    assert me(client).get_json()["code"] == "front.onshape_unreachable"
    assert log.events("groups_read_again")[0]["status"] == status


def test_any_other_refusal_answers_as_the_cookie_has_it(client, log, onshape):
    onshape.plan("groups", 403, {"message": "Forbidden"})
    answer = me(client)
    assert answer.status_code == 200
    assert [g["id"] for g in answer.get_json()["groups"]] == [COMPANY]
    line = log.events("groups_read_again")[0]
    assert (line["failed"], line["status"]) == ("refused", 403)
    assert log.events("onshape_answer")[0]["status"] == 403


def test_a_user_naming_many_companies_reads_again_only_so_often_an_hour(client, log, onshape,
                                                                         clock):
    # The page's own memory of a day is in the browser's storage, which a browser may refuse
    # and a script ignores: the front server bounds the reads itself.
    answers = [me(client, f"{n:024x}") for n in range(1, 21)]
    assert {a.status_code for a in answers} == {200}
    assert len(onshape.stepped("groups")) == GROUPS_READS_PER_HOUR
    assert [g["id"] for g in answers[-1].get_json()["groups"]] == [COMPANY]
    limited = [line for line in log.events("groups_read_again")
               if line.get("failed") == "too_often"]
    assert len(limited) == 20 - GROUPS_READS_PER_HOUR and limited[0]["calls"] == 0
    clock.advance(3600)
    me(client, f"{99:024x}")
    assert len(onshape.stepped("groups")) == GROUPS_READS_PER_HOUR + 1


def test_a_company_onshape_does_not_list_is_not_read_again_for_a_day(client, log, onshape,
                                                                    clock):
    me(client)
    assert me(client).status_code == 200
    assert me(client, NEW.upper()).status_code == 200
    assert len(onshape.stepped("groups")) == 1
    assert log.events("groups_read_again")[-1] == {
        "event": "groups_read_again", "page_id": OTHER_PAGE_ID,
        "user_key": onshape.user["id"], "company": NEW.upper(), "calls": 0,
        "failed": "not_in_company"}
    clock.advance(NOT_IN_COMPANY_S)
    me(client)
    assert len(onshape.stepped("groups")) == 2


def test_the_memory_of_users_not_in_a_company_is_bounded(clock):
    from penguin_front.groups_again import NOT_IN_COMPANY_ENTRIES, NotInCompany

    memory = NotInCompany(clock)
    for n in range(NOT_IN_COMPANY_ENTRIES + 1):
        memory.note("user", f"{n:024x}")
    assert not memory.knows("user", f"{0:024x}") and memory.knows("user", f"{1:024x}")
    clock.advance(NOT_IN_COMPANY_S)
    memory.note("user", "new")
    assert memory.held() == 1


def test_with_the_development_identity_nothing_calls_onshape(tmp_path, clock, onshape):
    client = front(tmp_path, clock, Lines(), **onshape.settings()).test_client()
    sign_in(client)
    answer = me(client)
    assert [g["id"] for g in answer.get_json()["groups"]] == ["dev-group"]
    assert onshape.calls == []


def test_a_sign_ins_own_answers_are_not_kept_whole(tmp_path, clock, log, onshape):
    signed_in(panel_app(tmp_path / "b", clock, log, onshape), onshape)
    assert log.events("onshape_answer") == []
    assert onshape.user["email"] not in str(log.lines)
