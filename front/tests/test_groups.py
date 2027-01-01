"""The current group's check and `GET /api/me` (README-details.md, "Groups and the current
group"; contracts/wizard-front-server.md, "The current group" and "`GET /api/me`")."""

import json
import re
from pathlib import Path

import pytest

import relay_fake
from front_helpers import KEY, Lines, environ, front, sign_in
from penguin_front.app import create_app
from penguin_front.buckets import BucketUnavailable
from penguin_front.cookie import COOKIE_NAME, CookieKey, Identity
from penguin_front.settings import Settings
from penguin_front.identity import acts_for_group, current_group, signed_in
from test_rules import BUILT, offered, stage_1_requests

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples" / "wizard-front"
#: The requests that act for a group (README-details.md, "Groups and the current group"),
#: as the application names them; those of this list the front server offers are checked.
ACTS_FOR_GROUP = {
    ("GET", "/api/configuration"), ("PUT", "/api/configuration"), ("POST", "/api/parts"),
    ("POST", "/api/slices"), ("GET", "/api/slices/<slice>"),
    ("GET", "/api/slices/<slice>/events"), ("GET", "/api/slices/<slice>/summary"),
    ("GET", "/api/slices/<slice>/file"),
    # Phase 4: a pick into a part.
    ("POST", "/api/onshape/parts"),
    # Before other Onshape groups, stage 1: the file's preview and the Settings step's check,
    # the history's three requests and one catalog filament's values.
    ("POST", "/api/configuration/file-preview"), ("POST", "/api/profiles/check"),
    ("GET", "/api/configuration/history"), ("GET", "/api/configuration/history/<entry>"),
    ("GET", "/api/configuration/history/<entry>/file"), ("GET", "/api/filament-values"),
}
#: The printer's requests (phase 5), every one of which acts for a group; offered only with
#: a relay.
PRINTER = {
    ("GET", "/api/printer"), ("POST", "/api/printer/pairing"),
    ("DELETE", "/api/printer/pairing"), ("POST", "/api/printer/deliveries"),
    ("GET", "/api/printer/deliveries/<delivery>"),
    ("GET", "/api/printer/deliveries/<delivery>/events"),
    ("POST", "/api/printer/deliveries/<delivery>/cancel"),
    ("POST", "/api/printer/deliveries/<delivery>/stop-following"),
    ("GET", "/api/printer/mine"), ("POST", "/api/printer/print-stop"),
    ("POST", "/api/printer/warning-answer"),
    ("POST", "/api/printer/connection-change"),
    # Several printers (the pairing routes above retired, still refused as these are).
    ("GET", "/api/printers"), ("POST", "/api/printer/connectors"),
    ("PATCH", "/api/printer/connectors/<connector>"),
    ("DELETE", "/api/printer/connectors/<connector>"), ("POST", "/api/printer/printers"),
    ("PATCH", "/api/printer/printers/<printer>"), ("DELETE", "/api/printer/printers/<printer>"),
    ("GET", "/api/printer/printers/<printer>/values"),
    ("POST", "/api/printer/printers/<printer>/pictures"),
    ("GET", "/api/printer/printers/<printer>/pictures/<picture>"),
}


def with_relay(tmp_path, clock, log=None):
    return create_app(Settings.from_environ(environ(tmp_path)), clock=clock,
                      log=log if log is not None else Lines(), relay_package=relay_fake)
EXAMPLE_ME = json.loads((EXAMPLES / "me.json").read_text())


def identity_of(answer, used_at):
    """The `Identity` an answer of `/api/me`'s form describes."""
    return Identity(answer["user"]["id"], answer["user"]["name"],
                    tuple((g["id"], g["name"]) for g in answer["groups"]), None, int(used_at))


def planted(app):
    @app.route("/api/test-group", methods=["GET", "POST"])
    @acts_for_group
    def for_group():
        return {"group": current_group(signed_in())}

    return app


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log):
    return planted(front(tmp_path, clock, log))


@pytest.fixture
def client(app, clock):
    """Signed in as the contract's example user, in its two groups."""
    client = app.test_client()
    client.set_cookie(COOKIE_NAME, CookieKey(KEY).seal(identity_of(EXAMPLE_ME, clock.now())))
    return client


FIRST, SECOND = (g["id"] for g in EXAMPLE_ME["groups"])


# GET /api/me.

def test_me_lists_only_me_first_then_the_groups(app, client):
    app.extensions["penguin_front"]["state_bucket"].put(
        f"last-printer/{EXAMPLE_ME['user']['id']}.json",
        json.dumps({"format": 1, "printer": EXAMPLE_ME["last_printer"],
                    "at": "2026-11-28T18:12:30Z"}).encode())
    answer = client.get("/api/me")
    assert answer.status_code == 200 and answer.mimetype == "application/json"
    assert answer.get_json() == EXAMPLE_ME


def signed_in_as_example(app, clock, name):
    """(a client signed in as the example `name` of `/api/me`, the example)."""
    me = json.loads((EXAMPLES / name).read_text())
    client = app.test_client()
    client.set_cookie(COOKIE_NAME, CookieKey(KEY).seal(identity_of(me, clock.now())))
    return client, me


def test_only_me_of_a_user_in_no_group_is_the_group_they_had(app, clock):
    client, me = signed_in_as_example(app, clock, "me-only-me.json")
    assert client.get("/api/me").get_json() == me
    answer = client.get("/api/test-group", headers={"X-PenguinSlicer-Group": me["user"]["id"]})
    assert answer.get_json() == {"group": me["user"]["id"]}


def test_only_me_is_accepted_for_a_user_in_groups(client):
    only_me = EXAMPLE_ME["user"]["id"]
    answer = client.get("/api/configuration?shape=new",
                        headers={"X-PenguinSlicer-Group": only_me})
    assert answer.status_code == 200 and answer.get_json()["name"] == "Only me"


@pytest.mark.parametrize("named", ["5f0c2a9e1b7d4c3a8e6f9999", "Only me"])
def test_a_configuration_of_someone_else_is_refused(client, log, named):
    refused(client.get("/api/test-group", headers={"X-PenguinSlicer-Group": named}), log,
            "a group the cookie does not list")


def test_the_configurations_are_the_cookies_alone(app, client):
    expected = json.loads((EXAMPLES / "configurations.json").read_text())
    bucket = app.extensions["penguin_front"]["state_bucket"]
    with_a_type = expected["configurations"][1]
    for group in (with_a_type["id"], "a-group-of-someone-else"):
        bucket.put(f"config-2/{group}.json", json.dumps(
            {"format": 2,
             "download_printers": with_a_type["download_printers"]}).encode())
    answer = client.get("/api/configurations")
    assert (answer.status_code, answer.get_json()) == (200, expected)


def test_the_configurations_without_the_state_bucket_are_503(app, client, monkeypatch):
    def refuses(_name):
        raise BucketUnavailable("by the test")

    monkeypatch.setattr(app.extensions["penguin_front"]["state_bucket"], "open", refuses)
    answer = client.get("/api/configurations")
    assert answer.status_code == 503
    assert answer.get_json()["code"] == "front.state_bucket_unreachable"


def test_me_keeps_the_cookies_order_of_groups(app, clock):
    reordered = dict(EXAMPLE_ME, groups=list(reversed(EXAMPLE_ME["groups"])))
    client = app.test_client()
    client.set_cookie(COOKIE_NAME, CookieKey(KEY).seal(identity_of(reordered, clock.now())))
    assert client.get("/api/me").get_json()["groups"] == reordered["groups"]


def test_me_with_the_development_identity_answers_the_four_values_of_the_table(app):
    client = app.test_client()
    sign_in(client)
    assert client.get("/api/me").get_json() == {
        "user": {"id": "dev-user", "name": "Development User"},
        "groups": [{"id": "dev-group", "name": "Development Group"}],
        "configurations": [{"id": "dev-user", "name": "Only me"},
                           {"id": "dev-group", "name": "Development Group"}],
        "last_printer": None}


def test_me_without_a_cookie_is_front_not_signed_in(app):
    answer = app.test_client().get("/api/me")
    assert answer.status_code == 401 and answer.get_json()["code"] == "front.not_signed_in"


# The check of the current group.

def test_a_group_the_cookie_lists_is_accepted_in_the_header(client):
    for group in (FIRST, SECOND):
        answer = client.post("/api/test-group", headers={"X-PenguinSlicer-Group": group})
        assert answer.status_code == 200 and answer.get_json() == {"group": group}


def test_a_get_with_the_group_in_the_query_alone_is_accepted(client):
    answer = client.get("/api/test-group", query_string={"group": SECOND})
    assert answer.get_json() == {"group": SECOND}


def test_a_get_with_header_and_query_equal_is_accepted(client):
    answer = client.get("/api/test-group", query_string={"group": FIRST},
                        headers={"X-PenguinSlicer-Group": FIRST})
    assert answer.status_code == 200


def refused(answer, log, why):
    assert answer.status_code == 403
    report = answer.get_json()
    assert report["code"] == "front.group_not_allowed" and report["retryable"] is False
    [line] = log.events("refused")
    assert line["reason"] == "group_not_allowed" and line["why"] == why
    assert line["user_key"] == EXAMPLE_ME["user"]["id"]
    error = log.events("error")[-1]
    assert error["code"] == "front.group_not_allowed"
    assert error["user_key"] == EXAMPLE_ME["user"]["id"]
    return line


@pytest.mark.parametrize("method", ["GET", "POST"])
def test_a_group_the_cookie_does_not_list_is_refused(client, log, method):
    answer = client.open("/api/test-group", method=method,
                         headers={"X-PenguinSlicer-Group": "dev-group"})
    line = refused(answer, log, "a group the cookie does not list")
    assert line["header"] == "dev-group"


@pytest.mark.parametrize("method", ["GET", "POST"])
def test_no_group_named_is_refused(client, log, method):
    refused(client.open("/api/test-group", method=method), log, "no group named")


def test_an_empty_group_is_refused(client, log):
    refused(client.post("/api/test-group", headers={"X-PenguinSlicer-Group": ""}), log,
            "no group named")


def test_header_and_query_that_differ_are_refused(client, log):
    answer = client.get("/api/test-group", query_string={"group": SECOND},
                        headers={"X-PenguinSlicer-Group": FIRST})
    line = refused(answer, log, "the header and the query name different groups")
    assert (line["header"], line["query"]) == (FIRST, SECOND)


def test_a_get_naming_two_different_groups_in_the_query_is_refused(client, log):
    answer = client.get(f"/api/test-group?group={FIRST}&group={SECOND}")
    line = refused(answer, log, "the query names more than one group")
    assert line["query"] == FIRST


def test_a_get_naming_one_group_twice_in_the_query_is_accepted(client):
    answer = client.get(f"/api/test-group?group={FIRST}&group={FIRST}")
    assert answer.get_json() == {"group": FIRST}


def test_the_refusal_line_and_the_error_line_carry_the_same_path_as_sent(client, log):
    answer = client.post("/api/test-%67roup", headers={"X-PenguinSlicer-Group": "dev-group"})
    line = refused(answer, log, "a group the cookie does not list")
    assert line["path"] == log.events("error")[-1]["path"] == "/api/test-%67roup"


def test_a_changing_request_with_the_group_in_the_query_alone_is_refused(client, log):
    refused(client.post("/api/test-group", query_string={"group": FIRST}), log,
            "no group named")


def test_a_group_named_by_case_or_spaces_unlike_the_cookie_is_refused(client, log):
    refused(client.post("/api/test-group", headers={"X-PenguinSlicer-Group": FIRST.upper()}),
            log, "a group the cookie does not list")


def test_a_long_group_is_cut_in_the_refusal_line(client, log):
    answer = client.post("/api/test-group", headers={"X-PenguinSlicer-Group": "g" * 5000})
    assert len(refused(answer, log, "a group the cookie does not list")["header"]) == 200


def test_the_check_needs_a_sign_in_first(app):
    answer = app.test_client().post("/api/test-group", headers={"X-PenguinSlicer-Group": FIRST})
    assert answer.get_json()["code"] == "front.not_signed_in"


def test_an_error_line_after_the_check_carries_the_group(app, client, log):
    @app.get("/api/test-group-then-refuse")
    def group_then_refuse():
        from penguin_front.errors import FrontError

        current_group(signed_in())
        raise FrontError("front.bad_request", "a refusal planted by the test")

    client.get("/api/test-group-then-refuse", headers={"X-PenguinSlicer-Group": SECOND})
    assert log.events("error")[-1]["group"] == SECOND


# Every request that acts for a group, found from the application.

def marked(app):
    return {(method, rule.rule) for rule in app.url_map.iter_rules()
            for method in rule.methods - {"HEAD", "OPTIONS"}
            if getattr(app.view_functions[rule.endpoint], "penguin_acts_for_group", False)
            and not rule.rule.startswith("/api/test-")}


def test_the_requests_of_stage_1_acting_for_a_group_are_those_their_rows_say_are_checked():
    # The rows of the contract's table of stage 1: a row whose Onshape group is "checked" acts
    # for one, a row saying "none" does not.
    rows = stage_1_requests()
    assert ACTS_FOR_GROUP & set(rows) == {
        request for request in rows if rows[request].startswith("checked")}
    assert {request for request in rows if rows[request] == "none"} == {
        ("GET", "/api/settings-table"), ("POST", "/api/catalog/entries"),
        ("GET", "/api/catalog/offered")}


def test_the_requests_marked_as_acting_for_a_group_are_the_details_files_built_so_far(
        tmp_path, clock):
    app = front(tmp_path, clock)
    assert marked(app) == ACTS_FOR_GROUP & BUILT
    assert marked(app) <= offered(app)


def test_with_a_relay_every_printer_request_is_marked_as_acting_for_a_group(tmp_path, clock):
    app = with_relay(tmp_path, clock)
    assert marked(app) == (ACTS_FOR_GROUP & BUILT) | PRINTER
    assert marked(app) <= offered(app)


#: Each way of naming the group: the header, the query, and whether a `GET` and a changing
#: request are accepted (a changing request reads the header alone).
NAMINGS = [
    (FIRST, None, True, True),
    ("dev-group", None, False, False),
    (None, None, False, False),
    (FIRST, SECOND, False, True),
    (None, FIRST, True, False),
    (None, [FIRST, SECOND], False, False),
]


@pytest.mark.parametrize("relay", [False, True])
@pytest.mark.parametrize("header, query, get_accepted, change_accepted", NAMINGS)
def test_every_request_that_acts_for_a_group_checks_it(tmp_path, clock, header, query,
                                                       get_accepted, change_accepted, relay):
    log = Lines()
    app = with_relay(tmp_path, clock, log) if relay else front(tmp_path, clock, log)
    if relay:
        # A delivery job whose first report is final, so that an accepted stream ends at once.
        app.extensions["penguin_front"]["relay"].firsts["j1"] = {
            **relay_fake.events_first(), "state": "done", "sequence": 9}
    client = app.test_client()
    client.set_cookie(COOKIE_NAME, CookieKey(KEY).seal(identity_of(EXAMPLE_ME, clock.now())))
    headers = {"X-PenguinSlicer-Group": header} if header else {}
    query_string = {"group": query} if query else None
    refusals = 0
    for method, rule in sorted(marked(app)):
        path = re.sub(r"<[^>]+>", "j1", rule)
        answer = client.open(path, method=method, headers=headers, json={},
                             query_string=query_string)
        code = (answer.get_json() or {}).get("code")
        accepted = get_accepted if method == "GET" else change_accepted
        if accepted:
            assert code != "front.group_not_allowed", (method, rule)
        else:
            assert code == "front.group_not_allowed", (method, rule)
            refusals += 1
    assert len(log.events("refused")) == refusals


# A user in very many groups (the owner's feedback on the phase 2 review, item 24): the
# cookie keeps the groups in Onshape's order while it stays under 3,800 bytes.

def signed_in_as(monkeypatch, tmp_path, clock, identity, log):
    """A front server whose development identity is `identity`, signed in through
    `/signin` as the page's trip does."""
    from penguin_front import identity as identity_module

    monkeypatch.setattr(identity_module, "DEV_IDENTITY", identity)
    app = front(tmp_path, clock, log)
    client = app.test_client()
    sign_in(client)
    return app, client


def crowded(count, name_chars=80, tokens_chars=40):
    """A user in `count` groups of `name_chars`-character names, with tokens of
    `tokens_chars` characters, in Onshape's order."""
    return Identity("5f0c2a9e1b7d4c3a8e6f1234", "A User",
                    tuple((f"{n:024x}", f"{n:03d} " + "g" * (name_chars - 4))
                          for n in range(count)),
                    {"access": "a" * tokens_chars, "refresh": "r" * tokens_chars}, 0)


def cookie_size(client):
    value = client.get_cookie(COOKIE_NAME).value
    return len(COOKIE_NAME) + 1 + len(value)


@pytest.mark.parametrize("count, name_chars, tokens_chars", [
    (80, 80, 40), (200, 40, 40), (60, 20, 40), (40, 80, 1_000), (30, 40, 1_200)])
def test_a_user_in_more_groups_than_fit_signs_in_with_the_first_that_fit(
        monkeypatch, tmp_path, clock, count, name_chars, tokens_chars):
    from penguin_front.cookie import COOKIE_SIZE_LINE_BYTES

    log = Lines()
    many = crowded(count, name_chars, tokens_chars)
    _app, client = signed_in_as(monkeypatch, tmp_path, clock, many, log)
    me = client.get("/api/me").get_json()
    kept = [(g["id"], g["name"]) for g in me["groups"]]
    # Onshape's order, the first ones, as many as keep the cookie under the line, and not
    # one more: the next group would have taken it to the line or past it.
    assert 1 <= len(kept) < count and tuple(kept) == many.groups[:len(kept)]
    assert cookie_size(client) < COOKIE_SIZE_LINE_BYTES
    one_more = CookieKey(KEY).seal(Identity(many.user_id, many.user_name,
                                            many.groups[:len(kept) + 1], many.tokens,
                                            int(clock.now())))
    assert len(COOKIE_NAME) + 1 + len(one_more) >= COOKIE_SIZE_LINE_BYTES
    [line] = log.events("groups_dropped")
    assert line == {"event": "groups_dropped", "user_key": many.user_id, "kept": len(kept),
                    "dropped": count - len(kept), "bytes": cookie_size(client)}
    assert log.events("cookie_large") == []


def test_a_user_in_more_groups_than_fit_uses_the_groups_kept_and_not_the_dropped(
        monkeypatch, tmp_path, clock):
    log = Lines()
    many = crowded(80)
    _app, client = signed_in_as(monkeypatch, tmp_path, clock, many, log)
    kept = client.get("/api/me").get_json()["groups"]
    last_kept, first_dropped = kept[-1]["id"], many.groups[len(kept)][0]
    answer = client.get("/api/configuration", headers={"X-PenguinSlicer-Group": last_kept})
    assert answer.status_code == 200
    assert answer.get_json()["source"] == "default"
    refused = client.get("/api/configuration",
                         headers={"X-PenguinSlicer-Group": first_dropped})
    assert refused.status_code == 403
    assert refused.get_json()["code"] == "front.group_not_allowed"
    [line] = log.events("refused")
    assert line["why"] == "a group the cookie does not list"


def test_a_user_in_a_few_groups_keeps_them_all_and_no_line_is_written(monkeypatch, tmp_path,
                                                                      clock):
    log = Lines()
    few = crowded(3, 80, 1_000)
    _app, client = signed_in_as(monkeypatch, tmp_path, clock, few, log)
    assert len(client.get("/api/me").get_json()["groups"]) == 3
    assert log.events("groups_dropped") == []


def test_a_cookie_moved_on_keeps_the_same_groups_and_drops_none_again(monkeypatch, tmp_path,
                                                                     clock):
    log = Lines()
    _app, client = signed_in_as(monkeypatch, tmp_path, clock, crowded(80), log)
    before = client.get("/api/me").get_json()["groups"]
    clock.advance(2 * 86_400)
    answer = client.get("/api/me")
    assert any(v.startswith(COOKIE_NAME + "=") for v in answer.headers.getlist("Set-Cookie"))
    assert client.get("/api/me").get_json()["groups"] == before
    assert len(log.events("groups_dropped")) == 1
