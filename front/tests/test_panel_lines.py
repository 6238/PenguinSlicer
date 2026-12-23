"""`POST /api/onshape/lines`: every kind and field checked and cut; the reduced set with no
sign-in; each of the four limits counted and dropped, with `panel_lines_dropped`
(contracts/onshape-front-server.md, `POST /api/onshape/lines`)."""

import pytest

from front_helpers import RELAY_KEY, Lines, front, sign_in
from panel_helpers import PAGE_ID, CountingStream, example
from penguin_front.panel_lines import (PANEL_LINES_PER_ADDRESS_PER_HOUR,
                                       PANEL_LINES_PER_PAGE_PER_HOUR,
                                       PANEL_LINES_PER_USER_PER_HOUR,
                                       PANEL_LINES_UNSIGNED_PER_HOUR)

VERSION = "20261206T015410Z-1a2b3c4"
OTHER = "2a2e4c1a-6d2f-4a3b-9c7e-1f2a3b4c5d6e"


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log):
    return front(tmp_path, clock, log)


@pytest.fixture
def client(app):
    return app.test_client()


def send(client, body, page_id=PAGE_ID, address="127.0.0.1", **headers):
    given = {"X-PenguinSlicer-Wizard": "1", "X-PenguinSlicer-Page": VERSION, **headers}
    if page_id is not None:
        given["X-PenguinSlicer-Page-Id"] = page_id
    return client.post("/api/onshape/lines", json=body, headers=given,
                       environ_overrides={"REMOTE_ADDR": address})


def width_lines(count, start=1):
    return [{"seq": n, "at_ms": n, "kind": "width", "width_px": 300}
            for n in range(start, start + count)]


def written(log):
    return [line for line in log.lines if line.get("component") == "onshape"]


def test_a_signed_in_batch_is_written_one_line_each_with_its_fields(client, log):
    sign_in(client)
    answer = send(client, example("lines-request.json"))
    assert answer.status_code == 204 and answer.get_data() == b""
    lines = written(log)
    assert [line["event"] for line in lines] == [
        "panel_opened", "panel_message_sent", "panel_group_chosen", "panel_message_sent",
        "panel_message_heard", "panel_pick_heard", "panel_pick_sent", "panel_pick_ended",
        "panel_message_heard", "panel_width"]
    opened = lines[0]
    assert opened == {"event": "panel_opened", "component": "onshape", "page_id": PAGE_ID,
                      "seq": 1, "at_ms": 41, "user_key": "dev-user", "page_version": VERSION,
                      "home": "wizard",
                      "context_fields": ["document_id", "workspace_id", "element_id",
                                         "server", "company_id", "user_id"],
                      "width_px": 412, "framed": True,
                      "ancestor_origin": "https://cad.onshape.com", "target": "ancestor",
                      "target_origin": "https://cad.onshape.com", "storage": "kept",
                      "storage_access": True}
    assert lines[8]["why_not"] == "not_parent" and lines[8]["accepted"] is False
    assert log.events("panel_lines_dropped") == []


def test_without_a_sign_in_only_the_reduced_set_is_kept(client, log):
    answer = send(client, example("lines-request-not-signed-in.json"))
    assert answer.status_code == 204
    lines = written(log)
    assert [line["event"] for line in lines] == [
        "panel_opened", "panel_signin_window", "panel_signin_window", "panel_signin_window",
        "panel_signin_window", "panel_signin_check", "panel_signin_window",
        "panel_signin_window", "panel_script_fault"]
    assert all(line["signed_in"] is False and "user_key" not in line for line in lines)
    assert lines[3]["outcome"] == "sign_in_failed" and lines[3]["code"] == \
        "front.sign_in_refused"


def test_a_repeat_click_and_the_answer_to_a_stop_are_kept(client, log):
    # The page writes `pick_repeat` for a click that raised a part's quantity and sent
    # nothing, and `pick_heard` with `STOPPED` for the answer to a stop.
    sign_in(client)
    send(client, {"lines": [
        {"seq": 1, "at_ms": 1, "kind": "pick_heard", "message_id": "penguinslicer-2",
         "status": "STOPPED", "picks": 0},
        {"seq": 2, "at_ms": 2, "kind": "pick_repeat", "pick_number": 3, "extra": 1},
        {"seq": 3, "at_ms": 3, "kind": "pick_repeat", "pick_number": "3"}]})
    lines = written(log)
    assert [line["event"] for line in lines] == [
        "panel_pick_heard", "panel_pick_repeat", "panel_pick_repeat"]
    assert lines[0]["status"] == "STOPPED"
    assert lines[1]["pick_number"] == 3 and "extra" not in lines[1]
    assert "pick_number" not in lines[2]
    assert log.events("panel_lines_dropped") == []


def test_a_repeat_click_is_not_kept_without_a_sign_in(client, log):
    send(client, {"lines": [{"seq": 1, "at_ms": 1, "kind": "pick_repeat", "pick_number": 1}]})
    assert written(log) == []
    [dropped] = log.events("panel_lines_dropped")
    assert dropped["not_allowed"] == 1 and dropped["unknown"] == 0


def test_without_a_sign_in_the_other_kinds_are_counted_and_dropped(client, log):
    # `message_sent` is kept: the Connect page sends Onshape's page applicationInit.
    send(client, example("lines-request.json"))
    assert [line["event"] for line in written(log)] == [
        "panel_opened", "panel_message_sent", "panel_message_sent"]
    [dropped] = log.events("panel_lines_dropped")
    assert dropped == {"event": "panel_lines_dropped", "page_id": PAGE_ID, "signed_in": False,
                       "by_page": 0, "by_user": 0, "by_address": 0, "by_all": 0,
                       "not_allowed": 7, "unknown": 0, "page_dropped": 0}


@pytest.mark.parametrize("field, value, kept", [
    ("home", "elsewhere", None), ("home", "connect", "connect"),
    ("width_px", "412", None), ("width_px", True, None), ("framed", 1, None),
    ("ancestor_origin", None, None), ("ancestor_origin", "a" * 150, "a" * 100),
    ("ancestor_origin", 7, None), ("context_fields", "document_id", None),
    ("target_origin", "b" * 150, "b" * 100), ("storage_access", None, None),
    ("context_fields", ["document_id", "secret", 3] + ["element_id"] * 20,
     ["document_id"] + ["element_id"] * 11),
])
def test_each_field_is_checked_and_cut(client, log, field, value, kept):
    sign_in(client)
    line = {"seq": 1, "at_ms": 1, "kind": "opened", field: value}
    send(client, {"lines": [line]})
    [opened] = written(log)
    if kept is None and value is not None:
        assert field not in opened
    else:
        assert opened[field] == kept


def test_a_message_is_cut_to_16384_characters_and_marked(client, log):
    sign_in(client)
    send(client, {"lines": [{"seq": 1, "at_ms": 1, "kind": "message_heard",
                             "message": "m" * 20_000, "cut": False, "origin": "o" * 200,
                             "repeats": 3, "secret": "x", "why_not": "because"}]})
    [heard] = written(log)
    assert len(heard["message"]) == 16_384 and heard["cut"] is True
    assert len(heard["origin"]) == 100 and heard["repeats"] == 3
    assert "secret" not in heard and "why_not" not in heard


def test_a_shape_is_kept_in_its_form(client, log):
    sign_in(client)
    send(client, {"lines": [{"seq": 1, "at_ms": 1, "kind": "user_guard", "state": "fired",
                             "panel_user": {"length": 24, "classes": ["upper", "digit", "x"],
                                            "unfilled": False, "value": "leak"},
                             "user": {"length": "24"}}]})
    [guard] = written(log)
    assert guard["panel_user"] == {"length": 24, "classes": ["digit", "upper"],
                                   "unfilled": False}
    assert "user" not in guard


def test_a_kind_this_file_does_not_name_is_dropped_and_counted(client, log):
    sign_in(client)
    send(client, {"dropped": 4, "lines": [{"seq": 1, "at_ms": 1, "kind": "token"},
                                          {"seq": 2, "at_ms": 2, "kind": "width",
                                           "width_px": 3}]})
    assert [line["event"] for line in written(log)] == ["panel_width"]
    [dropped] = log.events("panel_lines_dropped")
    assert (dropped["unknown"], dropped["page_dropped"], dropped["user_key"]) == (
        1, 4, "dev-user")


def test_a_page_version_not_of_the_versions_form_is_left_out(client, log):
    sign_in(client)
    send(client, {"lines": width_lines(1)}, **{"X-PenguinSlicer-Page": "nonsense"})
    assert "page_version" not in written(log)[0]


@pytest.mark.parametrize("body, page_id", [
    ({"lines": width_lines(1)}, None), ({"lines": width_lines(1)}, "not-a-page-id"),
    ([], PAGE_ID), ({"lines": []}, PAGE_ID), ({"lines": width_lines(51)}, PAGE_ID),
    ({}, PAGE_ID), ({"lines": "x"}, PAGE_ID),
    ({"lines": [{"at_ms": 1, "kind": "width"}]}, PAGE_ID),
    ({"lines": [{"seq": 1, "kind": "width"}]}, PAGE_ID),
    ({"lines": [{"seq": 1, "at_ms": 1}]}, PAGE_ID),
    ({"lines": [{"seq": "1", "at_ms": 1, "kind": "width"}]}, PAGE_ID),
    ({"lines": ["width"]}, PAGE_ID),
])
def test_a_batch_of_the_wrong_form_is_front_bad_request_and_never_401(client, log, body,
                                                                    page_id):
    answer = send(client, body, page_id=page_id)
    assert (answer.status_code, answer.get_json()["code"]) == (400, "front.bad_request")
    assert written(log) == []


def test_a_body_over_64_kb_is_front_bad_request(client):
    big = {"lines": [{"seq": 1, "at_ms": 1, "kind": "width", "pad": "x" * 70_000}]}
    assert send(client, big).status_code == 400


def test_a_body_whose_length_is_over_64_kb_is_refused_before_it_is_read(client):
    # No sign-in is needed here, so a large body must cost the front server nothing.
    stream = CountingStream(b"x" * (65_536 + 10))
    answer = client.post("/api/onshape/lines", input_stream=stream,
                         environ_overrides={"CONTENT_LENGTH": str(40 * 1024 * 1024)},
                         headers={"X-PenguinSlicer-Wizard": "1",
                                  "X-PenguinSlicer-Page-Id": PAGE_ID})
    assert answer.get_json()["code"] == "front.bad_request"
    assert "41,943,040 bytes" in answer.get_json()["detail"] and stream.read_bytes == 0


def test_a_body_without_a_length_is_read_no_further_than_one_byte_past_64_kb(client):
    stream = CountingStream(b"x" * (3 * 65_536))
    answer = client.post("/api/onshape/lines", headers={
        "X-PenguinSlicer-Wizard": "1", "X-PenguinSlicer-Page-Id": PAGE_ID}, environ_overrides={
        "wsgi.input": stream, "CONTENT_LENGTH": None, "wsgi.input_terminated": True})
    assert answer.get_json()["code"] == "front.bad_request"
    assert "sent without Content-Length" in answer.get_json()["detail"]
    assert stream.read_bytes <= 65_537


def test_hosted_a_batch_without_the_wizards_mark_is_refused(tmp_path, clock, log):
    client = front(tmp_path, clock, log, PENGUIN_BASE_URL="https://penguinslicer.example",
                   PENGUIN_RELAY_SECRET_KEY=RELAY_KEY).test_client()
    answer = client.post("/api/onshape/lines", json={"lines": width_lines(1)},
                         headers={"X-PenguinSlicer-Page-Id": PAGE_ID})
    assert answer.get_json()["code"] == "front.not_from_wizard"


def test_a_page_keeps_600_lines_an_hour(client, log, clock):
    sign_in(client)
    for start in range(1, PANEL_LINES_PER_PAGE_PER_HOUR, 50):
        send(client, {"lines": width_lines(50, start)})
    send(client, {"lines": width_lines(50, 601)})
    assert len(written(log)) == PANEL_LINES_PER_PAGE_PER_HOUR
    assert log.events("panel_lines_dropped")[-1]["by_page"] == 50
    clock.advance(3600)
    send(client, {"lines": width_lines(1, 700)})
    assert len(written(log)) == PANEL_LINES_PER_PAGE_PER_HOUR + 1


def test_a_user_keeps_3000_lines_an_hour_across_page_ids(app, client, log):
    # Seven pages of 450 lines each, every one under a page's 600.
    limits = app.extensions["penguin_front"]["panel_lines"]
    sign_in(client)
    pages = [f"{n:08x}-6d2f-4a3b-9c7e-1f2a3b4c5d6e" for n in range(7)]
    for page in pages:
        for start in range(1, 451, 50):
            send(client, {"lines": width_lines(50, start)}, page_id=page)
    kept = len(written(log))
    assert kept == PANEL_LINES_PER_USER_PER_HOUR
    dropped = log.events("panel_lines_dropped")
    assert sum(d["by_user"] for d in dropped) == 7 * 450 - PANEL_LINES_PER_USER_PER_HOUR
    assert sum(d["by_page"] for d in dropped) == 0
    assert limits["page"].users() == 7


def test_an_address_keeps_120_lines_an_hour_without_a_sign_in(client, log):
    opened = [{"seq": n, "at_ms": n, "kind": "opened"} for n in range(1, 51)]
    for _ in range(3):
        send(client, {"lines": opened})
    assert len(written(log)) == PANEL_LINES_PER_ADDRESS_PER_HOUR
    assert log.events("panel_lines_dropped")[-1]["by_address"] == 30
    # Another address, and an IPv6 address by its /64.
    send(client, {"lines": opened[:1]}, address="10.0.0.2")
    send(client, {"lines": opened[:1]}, address="2001:db8::1")
    send(client, {"lines": opened[:1]}, address="2001:db8::2")
    assert len(written(log)) == PANEL_LINES_PER_ADDRESS_PER_HOUR + 3


def test_every_address_together_keeps_2000_lines_an_hour(client, log):
    opened = [{"seq": n, "at_ms": n, "kind": "opened"} for n in range(1, 51)]
    for n in range(42):
        send(client, {"lines": opened}, address=f"10.0.{n}.1")
    assert len(written(log)) == PANEL_LINES_UNSIGNED_PER_HOUR
    assert sum(d["by_all"] for d in log.events("panel_lines_dropped")) == 42 * 50 - 2000


def test_a_page_id_of_another_page_is_counted_apart(client, log):
    sign_in(client)
    for start in range(1, 601, 50):
        send(client, {"lines": width_lines(50, start)})
    send(client, {"lines": width_lines(1)}, page_id=OTHER)
    assert written(log)[-1]["page_id"] == OTHER


def test_an_ask_for_the_browsers_access_is_kept_without_a_sign_in(client, log):
    line = {"seq": 1, "at_ms": 9, "kind": "storage_access", "when": "press",
            "outcome": "refused", "ms": 4}
    assert send(client, {"dropped": 0, "lines": [line]}).status_code == 204
    [kept] = written(log)
    assert kept["event"] == "panel_storage_access"
    assert (kept["when"], kept["outcome"], kept["ms"]) == ("press", "refused", 4)
