"""The development identity and the cookie, with one cookie key (README-details.md, "The
development identity", "The cookie", "Running phase 2 on one machine"; contracts/
wizard-front-server.md, "Signed in" and "`GET /signin`")."""

import base64
import json
import re

import pytest

from front_helpers import KEY, Lines, front, sign_in
from onshape_standin import OnshapeStandIn
from penguin_front.cookie import (COOKIE_EXTEND_AFTER_S, COOKIE_FORMAT, COOKIE_LIFETIME_S,
                                  COOKIE_NAME, COOKIE_SIZE_LINE_BYTES, CookieKey, Identity)
from penguin_front.errors import FrontError
from penguin_front.identity import DEV_IDENTITY, signed_in

#: Werkzeug warns of a cookie past the browsers' 4 KB, which these tests make on purpose.
too_large = pytest.mark.filterwarnings("ignore:The 'penguinslicer' cookie is too large")

DAY = 86_400
HOSTED_COOKIE = "__Host-" + COOKIE_NAME
DEV_COOKIE = {"user": ("dev-user", "Development User"),
              "groups": (("dev-group", "Development Group"),)}


def planted(app):
    """A request that needs a signed-in user and says who it is, planted by the test."""

    @app.get("/api/test-who")
    def who():
        identity = signed_in()
        return {"user": identity.user_id, "name": identity.user_name}

    @app.get("/api/test-refuse")
    def refuse():
        signed_in()
        raise FrontError("front.bad_request", "a refusal planted by the test")

    return app


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log):
    return planted(front(tmp_path, clock, log))


@pytest.fixture
def client(app):
    return app.test_client()


def cookie_header(answer, name=COOKIE_NAME):
    """The answer's Set-Cookie for the cookie (named `name`), or None."""
    found = [value for value in answer.headers.getlist("Set-Cookie")
             if value.startswith(name + "=")]
    assert len(found) <= 1
    return found[0] if found else None


def cookie_value(answer):
    return cookie_header(answer).split(";", 1)[0].split("=", 1)[1]


# The development identity.

def test_signin_with_the_development_identity_sets_its_cookie_and_goes_to_return(client, log):
    onshape = OnshapeStandIn()
    onshape.start()
    try:
        answer = client.get("/signin?return=/%3Fplate%3D2")
    finally:
        onshape.stop()
    assert answer.status_code == 302 and answer.headers["Location"] == "/app?plate=2"
    assert cookie_header(answer) is not None
    assert onshape.calls == []
    who = client.get("/api/test-who")
    assert who.status_code == 200
    assert who.get_json() == {"user": "dev-user", "name": "Development User"}
    [line] = log.events("sign_in")
    assert line == {"event": "sign_in", "user_key": "dev-user",
                    "user_name": "Development User",
                    "groups": [{"id": "dev-group", "name": "Development Group"}],
                    "dev_identity": True}


def test_the_development_identitys_four_values_are_the_tables():
    assert DEV_IDENTITY.user_id == "dev-user"
    assert DEV_IDENTITY.user_name == "Development User"
    assert DEV_IDENTITY.groups == (("dev-group", "Development Group"),)


@pytest.mark.parametrize("given", ["//other.example/", "https://other.example/", "x", "",
                                   "/\\other.example", "\\\\other.example", "/a\r\nSet-Cookie: x",
                                   "/a\tb", "/a\x7fb",
                                   # the landing page: a page of a release from before it asks so
                                   "/"])
def test_a_return_that_is_not_a_path_of_this_site_comes_back_to_the_app(client, given):
    answer = client.get("/signin", query_string={"return": given})
    assert answer.status_code == 302 and answer.headers["Location"] == "/app"


def test_a_signin_without_return_goes_to_the_app(client):
    assert client.get("/signin").headers["Location"] == "/app"


@pytest.mark.parametrize("given", ["/app", "/app?in=x&plate=2", "/?in=onshape&documentId=x", "/assets/a.js", "/a//b"])
def test_a_return_that_is_a_path_of_this_site_is_kept(client, given):
    answer = client.get("/signin", query_string={"return": given})
    assert answer.headers["Location"] == given


def test_a_signed_in_browser_makes_the_trip_as_well_and_gets_a_fresh_cookie(client, clock):
    first = cookie_value(sign_in(client))
    clock.advance(5)
    second = cookie_value(sign_in(client))
    assert first != second
    assert client.get("/api/test-who").status_code == 200


#: The printer connector as one executable, downloaded by a person or by itself.
CONNECTOR_VERSION = {f"/connector/{name}" for name in (
    "current", "mac", "mac.zip", "windows", "linux", "names.json", "waiting")}
#: The requests that need no signed-in user (README-details.md, "Which requests need a
#: signed-in user"), each answering in its own way without one.
NO_SIGN_IN = {"/", "/app", "/app/", "/signin", "/signin/callback", "/api/signout", "/signed-out",
              "/connector.py", "/connector/<wheel>", *CONNECTOR_VERSION, "/health",
              "/health/joints",
              "/guides/<guide>",
              # The documentation site, open to anyone given its address.
              "/docs", "/docs/", "/docs/<page>", "/docs/assets/<file>",
              # Phase 4: the small scripts, and the page's lines (a reduced set, never 401).
              "/open/<file>", "/api/onshape/lines",
              # The wizard's mark and the file for crawlers, asked by browsers and crawlers.
              "/favicon.ico", "/robots.txt"}


@pytest.mark.parametrize("relay", [False, True])
def test_every_request_but_the_exceptions_refuses_one_without_a_cookie(tmp_path, clock, relay):
    import relay_fake
    from test_rules import offered

    app = front(tmp_path, clock, relay_package=relay_fake) if relay else front(tmp_path, clock)
    client = app.test_client()
    found = offered(app)
    # The printer connector's file and its code are offered only with a relay.
    assert {path for _method, path in found} & NO_SIGN_IN == {
        "/", "/app", "/app/", "/signin", "/signin/callback", "/api/signout", "/signed-out", "/health",
        "/health/joints", "/guides/<guide>", "/open/<file>", "/api/onshape/lines",
        "/favicon.ico", "/robots.txt", "/docs", "/docs/", "/docs/<page>",
        "/docs/assets/<file>"} | (
        {"/connector.py", "/connector/<wheel>", *CONNECTOR_VERSION} if relay else set())
    for method, rule in sorted(found):
        if rule in NO_SIGN_IN:
            continue
        path = re.sub(r"<[^>]+>", "panel.3f9a1c2b7e04.js", rule)
        answer = client.open(path, method=method, json={},
                             headers={"X-PenguinSlicer-Group": "dev-group"})
        assert answer.status_code == 401, (method, rule)
        assert answer.get_json()["code"] == "front.not_signed_in"


# The cookie.

def test_the_cookie_on_one_machine_is_httponly_lax_and_not_secure(client):
    header = cookie_header(sign_in(client))
    attributes = {part.strip().split("=", 1)[0].lower(): part.strip()
                  for part in header.split(";")[1:]}
    assert "httponly" in attributes and attributes["path"] == "Path=/"
    assert attributes["samesite"] == "SameSite=Lax"
    assert "secure" not in attributes
    assert attributes["max-age"] == f"Max-Age={COOKIE_LIFETIME_S}"


def test_the_cookie_hosted_is_host_only_httponly_secure_samesite_none(tmp_path, clock):
    # Named with __Host-, which a browser accepts only with Secure, Path=/ and no Domain, and
    # then only from the address itself: no other site of the zone can set it.
    app = planted(front(tmp_path, clock,
                        PENGUIN_BASE_URL="https://penguinslicer.popcornpenguins.com"))
    client = app.test_client()
    answer = sign_in(client)
    assert cookie_header(answer) is None
    header = cookie_header(answer, HOSTED_COOKIE)
    parts = [part.strip() for part in header.split(";")[1:]]
    assert "HttpOnly" in parts and "Secure" in parts and "SameSite=None" in parts
    assert "Path=/" in parts and not any(p.lower().startswith("domain=") for p in parts)
    # Read under that name, and moved on under it a day later, never under the bare name.
    assert client.get("/api/test-who").status_code == 200
    clock.advance(COOKIE_EXTEND_AFTER_S + 1)
    later = client.get("/api/test-who")
    assert later.status_code == 200 and cookie_header(later, HOSTED_COOKIE) is not None
    assert cookie_header(later) is None


def test_no_cookie_is_no_sign_in(client):
    answer = client.get("/api/test-who")
    assert answer.status_code == 401
    assert answer.get_json()["code"] == "front.not_signed_in"
    assert answer.get_json()["retryable"] is False


def test_a_cookie_changed_by_a_single_byte_is_no_sign_in(client):
    value = cookie_value(sign_in(client))
    raw = bytearray(base64.urlsafe_b64decode(value + "=" * (-len(value) % 4)))
    for position in (0, 13, len(raw) // 2, len(raw) - 1):
        changed = bytearray(raw)
        changed[position] ^= 0x01
        text = base64.urlsafe_b64encode(bytes(changed)).decode().rstrip("=")
        client.set_cookie(COOKIE_NAME, text)
        assert client.get("/api/test-who").status_code == 401, position


@too_large
@pytest.mark.parametrize("text", ["", "x", "!!!!", "a" * 10, "a" * 5000, "é"])
def test_a_cookie_that_is_not_one_of_ours_is_no_sign_in(client, text):
    client.set_cookie(COOKIE_NAME, text)
    assert client.get("/api/test-who").get_json()["code"] == "front.not_signed_in"


def test_a_cookie_made_with_an_unknown_key_is_no_sign_in(client, clock):
    other = CookieKey("another-key-the-front-server-never-had")
    client.set_cookie(COOKIE_NAME, other.seal(DEV_IDENTITY.used(clock.now())))
    assert client.get("/api/test-who").status_code == 401


def test_a_cookie_used_29_days_after_its_last_use_is_read_and_moves_the_30_days_on(client,
                                                                                  clock):
    sign_in(client)
    clock.advance(29 * DAY)
    answer = client.get("/api/test-who")
    assert answer.status_code == 200 and cookie_header(answer) is not None
    clock.advance(29 * DAY)
    assert client.get("/api/test-who").status_code == 200


def test_a_cookie_unused_for_30_days_is_no_sign_in(client, clock):
    sign_in(client)
    clock.advance(COOKIE_LIFETIME_S - 1)
    assert client.get("/api/test-who").status_code == 200
    client.get("/signin")  # a new cookie; then thirty days with no use
    clock.advance(COOKIE_LIFETIME_S)
    assert client.get("/api/test-who").get_json()["code"] == "front.not_signed_in"


def test_a_cookie_used_every_20_days_for_a_year_is_still_read(client, clock):
    sign_in(client)
    signed_in_at = clock.now()
    while clock.now() - signed_in_at < 365 * DAY:
        clock.advance(20 * DAY)
        assert client.get("/api/test-who").status_code == 200


def test_an_answer_within_a_day_of_the_last_extension_carries_no_set_cookie(client, clock):
    sign_in(client)
    clock.advance(COOKIE_EXTEND_AFTER_S)
    assert cookie_header(client.get("/api/test-who")) is None
    clock.advance(1)
    assert cookie_header(client.get("/api/test-who")) is not None
    clock.advance(DAY - 1)
    assert cookie_header(client.get("/api/test-who")) is None


def test_an_error_answer_to_a_signed_in_request_extends_the_cookie_too(client, clock):
    sign_in(client)
    clock.advance(2 * DAY)
    answer = client.get("/api/test-refuse")
    assert answer.status_code == 400 and cookie_header(answer) is not None


def test_an_answer_to_a_request_that_reads_no_cookie_carries_none(client, clock):
    sign_in(client)
    clock.advance(2 * DAY)
    assert cookie_header(client.get("/api/nothing")) is None


def test_a_restart_with_the_same_key_reads_every_cookie_set_before_it(tmp_path, clock):
    before = front(tmp_path, clock).test_client()
    value = cookie_value(sign_in(before))
    after = planted(front(tmp_path, clock)).test_client()
    after.set_cookie(COOKIE_NAME, value)
    assert after.get("/api/test-who").get_json()["user"] == "dev-user"


def test_a_restart_with_another_key_reads_no_cookie_set_before_it(tmp_path, clock):
    value = cookie_value(sign_in(front(tmp_path, clock).test_client()))
    after = planted(front(tmp_path, clock, PENGUIN_COOKIE_KEY="0d1e" * 16))
    client = after.test_client()
    client.set_cookie(COOKIE_NAME, value)
    assert client.get("/api/test-who").status_code == 401


# Two cookie keys (phase 3).

NEW_KEY = "c41d" * 16
OLD_KEY = "0b9e" * 16


def test_a_cookie_made_with_the_previous_key_is_accepted_and_renewed(tmp_path, clock):
    # A planned replacement: the key the cookie was made with becomes the previous one.
    value = cookie_value(sign_in(front(tmp_path, clock).test_client()))
    log = Lines()
    after = planted(front(tmp_path, clock, log, PENGUIN_COOKIE_KEY=NEW_KEY,
                          PENGUIN_COOKIE_KEY_PREVIOUS=KEY))
    client = after.test_client()
    client.set_cookie(COOKIE_NAME, value)
    answer = client.get("/api/test-who")
    assert answer.status_code == 200 and answer.get_json()["user"] == "dev-user"
    renewed = cookie_value(answer)
    assert CookieKey(NEW_KEY).open(renewed, clock.now()).user_id == "dev-user"
    assert CookieKey(KEY).open(renewed, clock.now()) is None
    [line] = log.events("cookie_previous_key")
    assert line["user_key"] == "dev-user" and line["path"] == "/api/test-who"
    # Renewed, the cookie is read with the current key alone, and its use is not logged again.
    client.set_cookie(COOKIE_NAME, renewed)
    again = client.get("/api/test-who")
    assert again.status_code == 200 and cookie_header(again) is None
    assert len(log.events("cookie_previous_key")) == 1


def test_once_the_previous_key_is_removed_its_cookie_is_no_sign_in(tmp_path, clock):
    value = cookie_value(sign_in(front(tmp_path, clock).test_client()))
    after = planted(front(tmp_path, clock, PENGUIN_COOKIE_KEY=NEW_KEY)).test_client()
    after.set_cookie(COOKIE_NAME, value)
    assert after.get("/api/test-who").get_json()["code"] == "front.not_signed_in"


def test_a_cookie_made_with_the_current_key_is_read_beside_a_previous_one(tmp_path, clock):
    log = Lines()
    app = planted(front(tmp_path, clock, log, PENGUIN_COOKIE_KEY_PREVIOUS=OLD_KEY))
    client = app.test_client()
    sign_in(client)
    assert client.get("/api/test-who").status_code == 200
    assert log.events("cookie_previous_key") == []


def test_a_cookie_of_the_previous_key_past_its_thirty_days_is_no_sign_in(tmp_path, clock):
    value = cookie_value(sign_in(front(tmp_path, clock).test_client()))
    clock.advance(COOKIE_LIFETIME_S)
    after = planted(front(tmp_path, clock, PENGUIN_COOKIE_KEY=NEW_KEY,
                          PENGUIN_COOKIE_KEY_PREVIOUS=KEY)).test_client()
    after.set_cookie(COOKIE_NAME, value)
    assert after.get("/api/test-who").status_code == 401


def test_a_previous_key_without_a_current_one_stops_the_start():
    from penguin_front.settings import Settings, SettingError

    with pytest.raises(SettingError, match="^PENGUIN_COOKIE_KEY_PREVIOUS: "):
        Settings.from_environ({"PENGUIN_DEV_IDENTITY": "1",
                               "PENGUIN_COOKIE_KEY_PREVIOUS": OLD_KEY})


def test_without_a_cookie_key_a_key_is_made_in_memory_and_a_restart_signs_in_again(
        tmp_path, clock):
    # The line saying so is written by the start (tests/test_server.py).
    first = front(tmp_path, clock, PENGUIN_COOKIE_KEY=None).test_client()
    value = cookie_value(sign_in(first))
    second = planted(front(tmp_path, clock, PENGUIN_COOKIE_KEY=None)).test_client()
    second.set_cookie(COOKIE_NAME, value)
    assert second.get("/api/test-who").get_json()["code"] == "front.not_signed_in"
    sign_in(second)
    assert second.get("/api/test-who").status_code == 200


# What the cookie holds, its format, and its size.

def test_the_cookie_holds_its_fields_encrypted_and_nothing_readable(client, clock):
    value = cookie_value(sign_in(client))
    raw = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    assert b"dev-user" not in raw and b"Development" not in raw
    opened = CookieKey(KEY).open(value, clock.now())
    assert opened == Identity("dev-user", "Development User",
                              (("dev-group", "Development Group"),), None, int(clock.now()))


def test_a_cookie_of_this_format_and_of_every_earlier_one_is_read(clock):
    key = CookieKey(KEY)
    for format_number in range(1, COOKIE_FORMAT + 1):
        text = key.seal_fields({"format": format_number, "user": {"id": "u", "name": "U"},
                                "groups": [{"id": "g", "name": "G"}], "tokens": None,
                                "used_at": int(clock.now())})
        assert key.open(text, clock.now()).user_id == "u"


@pytest.mark.parametrize("fields", [
    {"format": COOKIE_FORMAT + 1},
    {"format": 0}, {"format": "1"}, {"format": True}, {"format": None},
    {"used_at": "yesterday"}, {"used_at": None},
    {"user": "dev-user"}, {"user": {"id": "", "name": "U"}}, {"user": {"id": 5, "name": "U"}},
    {"groups": []}, {"groups": [{"id": "g"}]}, {"groups": "g"},
    {"groups": [{"id": "g", "name": 3}]},
])
def test_a_cookie_of_a_format_or_shape_this_front_server_does_not_read_is_no_sign_in(clock,
                                                                                    fields):
    key = CookieKey(KEY)
    whole = {"format": 1, "user": {"id": "u", "name": "U"},
             "groups": [{"id": "g", "name": "G"}], "tokens": None,
             "used_at": int(clock.now()), **fields}
    assert key.open(key.seal_fields(whole), clock.now()) is None


def test_sealed_text_that_is_not_a_json_object_is_no_sign_in(clock):
    key = CookieKey(KEY)
    assert key.open(key.seal_bytes(b"[1, 2]"), clock.now()) is None
    assert key.open(key.seal_bytes(b"\xff not json"), clock.now()) is None


def set_for(app, identity):
    """The answer `set_cookie_for` makes for `identity`."""
    from penguin_front.identity import set_cookie_for

    with app.test_request_context("/"):
        response = app.response_class("")
        set_cookie_for(response, identity)
    return response


def many_groups(count, name_chars=80, tokens_chars=40, used_at=0):
    return Identity("5f0c2a9e1b7d4c3a8e6f1234", "A" * 80,
                    tuple((f"{n:024x}", chr(65 + n % 26) * name_chars) for n in range(count)),
                    {"access": "a" * tokens_chars, "refresh": "r" * tokens_chars}, used_at)


def test_the_cookie_of_a_user_with_sixty_groups_of_80_character_names_keeps_the_first_that_fit(
        tmp_path, clock, capsys):
    log = Lines()
    app = front(tmp_path, clock, log)
    many = many_groups(60, used_at=int(clock.now()))
    size = len(cookie_header(set_for(app, many)).split(";", 1)[0])
    assert size < COOKIE_SIZE_LINE_BYTES and log.events("cookie_large") == []
    [line] = log.events("groups_dropped")
    assert line["user_key"] == "5f0c2a9e1b7d4c3a8e6f1234"
    assert line["kept"] + line["dropped"] == 60 and line["dropped"] > 0
    with capsys.disabled():
        print(f"\nsixty groups of 80-character names: {line['kept']} kept, a cookie of "
              f"{size} bytes")


@too_large
def test_a_first_group_that_alone_passes_the_line_is_kept_and_its_size_said(tmp_path, clock):
    # contracts/wizard-front-server.md, "`GET /api/me`": the first group is always kept, so a
    # sign-in never ends with no group; the cookie's size is then said.
    log = Lines()
    app = front(tmp_path, clock, log)
    huge = many_groups(3, tokens_chars=1_500, used_at=int(clock.now()))
    response = set_for(app, huge)
    size = len(cookie_header(response).split(";", 1)[0])
    opened = CookieKey(KEY).open(cookie_value(response), clock.now())
    assert opened.groups == huge.groups[:1]
    [line] = log.events("cookie_large")
    assert line["bytes"] == size and size > COOKIE_SIZE_LINE_BYTES and line["groups"] == 1
    assert log.events("groups_dropped")[0]["dropped"] == 2


def sealing_to(size, extra=0):
    """A user whose first groups seal to a cookie (`name=value`) of exactly `size` bytes, the
    last of those groups' name being tuned to hit it, followed by `extra` more groups. A
    sealed cookie's length depends on the fields alone, never on the nonce, so the size holds
    for every seal."""
    from penguin_front.cookie import cookie_size

    key = CookieKey(KEY)
    base = many_groups(1)
    for count in range(1, 60):
        fixed = tuple((f"{n:024x}", chr(65 + n % 26) * 80) for n in range(count - 1))
        for name_chars in range(1, 160):
            tuned = (f"{count - 1:024x}", "T" * name_chars)
            first = Identity(base.user_id, base.user_name, fixed + (tuned,), base.tokens, 0)
            reached = cookie_size(key.seal(first))
            if reached == size:
                more = tuple((f"{count + n:024x}", "X" * 80) for n in range(extra))
                return Identity(base.user_id, base.user_name, first.groups + more,
                                base.tokens, 0), count
            if reached > size:
                break
    raise AssertionError(f"no list of groups seals to a cookie of exactly {size} bytes")


# The line at 3,800 bytes held exactly (the final review of the phase 2 feedback, item 24):
# 3,798 is the largest cookie under the line a seal can make (a base64 text is never one
# character over a multiple of four, so 3,799 cannot be made), 3,800 is on the line.

@pytest.mark.parametrize("size, kept_whole", [
    (3_798, True), (3_800, False), (3_802, False), (3_900, False), (3_998, False)])
def test_a_full_list_is_kept_whole_only_when_its_cookie_is_under_3800_bytes(size, kept_whole):
    from penguin_front.cookie import cookie_size

    identity, count = sealing_to(size)
    value, kept = CookieKey(KEY).seal_fitted(identity)
    if kept_whole:
        assert kept.groups == identity.groups and cookie_size(value) == size
    else:
        assert kept.groups == identity.groups[:count - 1]
        assert cookie_size(value) < COOKIE_SIZE_LINE_BYTES


@pytest.mark.parametrize("size, kept_count", [(3_798, 0), (3_800, -1), (3_802, -1)])
def test_the_search_keeps_a_prefix_under_the_line_and_never_one_on_it(size, kept_count):
    # The first groups seal to `size`, and three more follow, so the full list is past the
    # line and the search decides between the prefix and one group fewer.
    from penguin_front.cookie import cookie_size

    identity, count = sealing_to(size, extra=3)
    value, kept = CookieKey(KEY).seal_fitted(identity)
    assert kept.groups == identity.groups[:count + kept_count]
    assert cookie_size(value) < COOKIE_SIZE_LINE_BYTES
    assert (cookie_size(value) == size) == (kept_count == 0)


def test_the_development_identitys_cookie_is_well_under_the_size_line(client, log):
    size = len(cookie_header(sign_in(client)).split(";", 1)[0])
    assert size < COOKIE_SIZE_LINE_BYTES and log.events("cookie_large") == []


def test_no_line_holds_the_cookie_or_the_key(client, clock, log):
    value = cookie_value(sign_in(client))
    clock.advance(2 * DAY)
    client.get("/api/test-who")
    client.get("/api/nothing")
    text = json.dumps(log.lines)
    assert value not in text and KEY not in text
    assert not re.search(r"penguinslicer=", text)
