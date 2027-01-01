"""The test identity (walk_identity.py): its cookie, made with the front server's own cookie
code, is one the front server reads as any sign-in; its ids can never be Onshape's; the key
never leaves the command."""

import io
import json
import re

from front_fakes import START
from front_helpers import KEY, front
from penguin_front import walk_identity
from penguin_front.cookie import COOKIE_NAME, CookieKey

#: The form of Onshape's ids of users, companies and classrooms: the stand-in's
#: (onshape_standin.py, from the calibration's shapes) and the contract's examples.
ONSHAPE_ID = re.compile(r"[0-9a-f]{24}")


def made(*args, key=KEY):
    out, err = io.StringIO(), io.StringIO()
    status = walk_identity.main(list(args), stdin=io.StringIO(key + "\n"), stdout=out,
                                stderr=err, clock=lambda: START)
    return status, out.getvalue(), err.getvalue()


def test_the_cookie_opens_as_the_test_identity_with_its_one_group_and_marked_tokens():
    status, out, err = made("--local")
    assert status == 0 and err == ""
    answer = json.loads(out)
    assert answer["cookie_name"] == COOKIE_NAME
    opened = CookieKey(KEY).open(answer["cookie"], START + 60)
    assert (opened.user_id, opened.user_name) == (walk_identity.USER_ID, walk_identity.USER_NAME)
    assert opened.groups == ((walk_identity.GROUP_ID, walk_identity.GROUP_NAME),)
    assert set(opened.tokens) == {"access", "refresh", "expires_at"}
    assert all(opened.tokens[k].startswith(walk_identity.TOKEN_MARK) for k in ("access", "refresh"))
    assert answer["user"] == {"id": walk_identity.USER_ID, "name": walk_identity.USER_NAME}
    assert answer["groups"] == [{"id": walk_identity.GROUP_ID, "name": walk_identity.GROUP_NAME}]


def test_hosted_the_cookie_carries_the_hosted_name():
    _status, out, _err = made("--hosted")
    assert json.loads(out)["cookie_name"] == "__Host-" + COOKIE_NAME


def test_its_ids_can_never_be_onshape_ids_and_its_name_says_what_it_is():
    for made_up in (walk_identity.USER_ID, walk_identity.GROUP_ID):
        assert not ONSHAPE_ID.fullmatch(made_up)
    assert ONSHAPE_ID.fullmatch("5f1e0c2a9b3d4e6f7a8b9c0d")   # the stand-in's user id
    assert "made-up" in walk_identity.USER_NAME.replace(" ", "-")
    assert "team" not in (walk_identity.USER_NAME + walk_identity.GROUP_NAME).lower()
    assert walk_identity.is_test_identity(user_key=walk_identity.USER_ID)
    assert walk_identity.is_test_identity(group=walk_identity.GROUP_ID)
    assert not walk_identity.is_test_identity(user_key="5f1e0c2a9b3d4e6f7a8b9c0d", group="g")


def test_the_front_server_answers_who_is_signed_in_from_that_cookie(tmp_path, clock):
    """The cookie is the front server's own: `/api/me` answers the test identity, and the
    group it names is accepted for it, with nothing added to the front server."""
    _status, out, _err = made("--local")
    answer = json.loads(out)
    client = front(tmp_path, clock).test_client()
    client.set_cookie(answer["cookie_name"], answer["cookie"])
    me = client.get("/api/me")
    assert me.status_code == 200
    # Its groups count as read now: with its made-up tokens nothing is asked of Onshape.
    assert me.get_json() == {
        "user": answer["user"], "groups": answer["groups"], "last_printer": None,
        "configurations": [{"id": walk_identity.USER_ID, "name": "Only me"}] + answer["groups"]}
    opened = CookieKey(KEY).open(answer["cookie"], START + 60)
    assert opened.groups_read_at == int(START)
    configuration = client.get("/api/configuration",
                               headers={"X-PenguinSlicer-Group": walk_identity.GROUP_ID})
    assert configuration.status_code == 200 and configuration.get_json()["source"] == "default"


def test_no_key_stops_with_status_2_and_the_key_is_never_printed():
    status, out, err = made("--local", key="")
    assert status == 2 and out == "" and "cookie key" in err
    _status, out, err = made("--hosted")
    assert KEY not in out and KEY not in err
