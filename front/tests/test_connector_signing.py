"""The signature of a connector version: read at start, taken from the owner's script and kept
(penguin_front/connector_signing.py; contracts/wizard-front-server.md, "The signature of a connector
version")."""

import json

import pytest

from penguin_front.buckets import BucketUnavailable
from penguin_front.connector_signing import MAX_SIGNATURE, NotValid, checked, read_keys
from penguin_front.context import EXTENSION
from penguin_front.settings import CHECKOUT, SettingError
from test_connector_versions import (CODE, FILES, app_with, key_pair, make_version, signed_by,
                                     write_keys)

NEWER, NEWER_BUILT = "ba9876543210", "2026-12-24T16:00:00Z"
NEWER_FILES = {**FILES, "linux": b"\x7fELF newer"}


def folders(tmp_path, *, waits=True):
    """A connector version offered, signed, and the newer one that waits."""
    offered = make_version(tmp_path / "version")
    (offered / "version.json.minisig").write_bytes(signed_by("ours", offered))
    if waits:
        make_version(offered / "waiting", NEWER_FILES, code=NEWER, built=NEWER_BUILT)
    return offered


def start(tmp_path, clock, folder, *keys, **more):
    """A front server on the one state bucket of the test."""
    return app_with(tmp_path, clock, folder, **more,
                    PENGUIN_CONNECTOR_KEYS_FILE=str(write_keys(tmp_path / "keys", *keys)))


def offers(app):
    return app.test_client().get("/connector/current").json["code"]


def test_the_one_offered_is_answered_with_its_statement_and_signature(tmp_path, clock):
    folder = folders(tmp_path)
    app = start(tmp_path, clock, folder)
    said = app.test_client().get("/connector/current").json
    assert said["code"] == CODE
    statement, signature = said["signed"]["statement"], said["signed"]["signature"]
    assert statement.encode() == (folder / "version.json").read_bytes()
    checked(statement.encode(), signature.encode(), [key_pair("ours").public_key])
    waiting = app.test_client().get("/connector/waiting")
    assert (waiting.status_code, waiting.get_data()) == (
        200, (folder / "waiting" / "version.json").read_bytes())


def test_a_good_signature_is_kept_and_the_version_offered_here_and_by_every_other(tmp_path, clock):
    folder = folders(tmp_path)
    app, other = (start(tmp_path, clock, folder) for _ in range(2))
    relay = app.extensions[EXTENSION]["relay"]
    relay.connector_answer = ("200 OK", [], b"")
    client = app.test_client()
    # Hosted or not, it needs no sign-in, no mark of the page and no cookie.
    answer = client.post("/connector/waiting", data=signed_by("ours", folder / "waiting"))
    assert (answer.status_code, answer.get_data(as_text=True)) == (
        200, f"PenguinSlicer now offers the connector version {NEWER}.\n")
    assert offers(app) == NEWER
    assert client.get("/connector/linux").get_data() == NEWER_FILES["linux"]
    assert NEWER in client.post("/printer/connector/sync").headers["X-PenguinSlicer-Connector"]
    assert client.get("/connector/waiting").status_code == 204
    assert client.post("/connector/waiting", data=b"x").status_code == 409
    # The one that ran beside it, at its next look; and one started again.
    assert offers(other) == CODE
    [look] = [loop for loop in other.extensions[EXTENSION]["loops"]
              if loop.name == "connector_signature"]
    look._action()
    assert offers(other) == offers(start(tmp_path, clock, folder)) == NEWER


def test_everything_but_a_good_signature_of_the_waiting_one_is_refused(tmp_path, clock):
    folder = folders(tmp_path)
    app = start(tmp_path, clock, folder)
    good = signed_by("ours", folder / "waiting")
    for body, status in ((signed_by("theirs", folder / "waiting"), 400), (signed_by("ours", folder), 400),
                         (b"\xff" * 300, 400), (good[:-30], 400),
                         (good + b" " * MAX_SIGNATURE, 413)):
        answer = app.test_client().post("/connector/waiting", data=body)
        assert (answer.status_code, answer.get_data(as_text=True).count("\n")) == (status, 1)
    unsaid = app.test_client().post("/connector/waiting", input_stream=None,
                                    headers={"Transfer-Encoding": "chunked"})
    assert unsaid.status_code in (400, 413)
    assert offers(app) == CODE and offers(start(tmp_path, clock, folder)) == CODE


def test_a_hosted_front_server_takes_it_from_outside_the_page(tmp_path, clock):
    folder = folders(tmp_path)
    app = start(tmp_path, clock, folder, PENGUIN_BASE_URL="https://print.example.org")
    client = app.test_client()
    assert client.post("/connector/waiting", data=b"x").status_code == 400
    assert client.post("/api/parts").status_code == 403


def test_a_signature_that_could_not_be_kept_offers_nothing(tmp_path, clock, monkeypatch):
    folder = folders(tmp_path)
    app = start(tmp_path, clock, folder)

    def fails(*args, **kwargs):
        raise BucketUnavailable("made to fail")

    bucket = app.extensions[EXTENSION]["state_bucket"]
    for name in ("put", "get"):
        monkeypatch.setattr(bucket, name, fails)
    answer = app.test_client().post("/connector/waiting",
                                    data=signed_by("ours", folder / "waiting"))
    assert answer.status_code == 503 and offers(app) == CODE
    # Nor does a look that cannot read it stop anything.
    app.extensions[EXTENSION]["connector_versions"].look()
    assert offers(app) == CODE


def test_any_key_of_the_file_suffices_and_minisigns_old_form_does_not(tmp_path):
    folder = make_version(tmp_path / "version")
    statement = (folder / "version.json").read_bytes()
    keys = read_keys(write_keys(tmp_path / "keys", "ours", "second"))
    for name in ("ours", "second"):
        assert checked(statement, signed_by(name, folder), keys)
    old = bytes(key_pair("ours").secret_key.sign(statement, prehash=False))
    for signature, held_to in ((signed_by("theirs", folder), keys), (signed_by("ours", folder), ()),
                               (old, keys)):
        with pytest.raises(NotValid):
            checked(statement, signature, held_to)


def test_a_version_offered_with_a_bad_signature_and_keys_of_another_form_stop_the_start(
        tmp_path, clock):
    with pytest.raises(SettingError, match="not a valid signature"):
        start(tmp_path, clock, folders(tmp_path), "theirs")
    (tmp_path / "bad").write_text("not a key\n")
    with pytest.raises(SettingError, match="cannot be read as public keys"):
        read_keys(tmp_path / "bad")
    # The checkout's own, which the printer connector is built with.
    read_keys(CHECKOUT / "delivery" / "connector-rust" / "public-keys.txt")


@pytest.mark.parametrize("name, data", [
    ("mac", b"half"), ("version.json", b"{"), ("version.json.minisig", b"not a signature")])
def test_nothing_that_waits_stops_the_start_or_what_is_offered(tmp_path, clock, name, data):
    folder = folders(tmp_path)
    (folder / "waiting" / name).write_bytes(data)
    app = start(tmp_path, clock, folder)
    assert offers(app) == CODE
    assert app.test_client().get("/connector/waiting").status_code == 204


def test_one_that_waits_with_its_signature_beside_it_is_offered_at_the_start(tmp_path, clock):
    folder = folders(tmp_path)
    waiting = folder / "waiting"
    (waiting / "version.json.minisig").write_bytes(signed_by("ours", waiting))
    assert offers(start(tmp_path, clock, folder)) == NEWER


def test_the_names_of_each_version_it_may_offer_are_kept_for_sentry_from_the_start(tmp_path, clock):
    folder = folders(tmp_path, waits=False)
    for name, code in (("waiting", NEWER), ("waited", "c" * 12)):
        names = {"functions": [f"{name}:run"], "classes": [name.capitalize()]}
        make_version(folder / name, {**FILES, "names.json": json.dumps(names).encode()}, code=code)
    versions = start(tmp_path, clock, folder).extensions[EXTENSION]["connector_versions"]
    assert versions.known_functions == \
        versions.offered.known_functions | {"waiting:run", "waited:run"}
    assert versions.known_classes == versions.offered.known_classes | {"Waiting", "Waited"}


def test_a_signature_taken_while_a_deploy_ran_is_used_by_the_front_server_after_it(tmp_path, clock):
    for name in ("before", "after"):
        (tmp_path / name).mkdir()
    before = start(tmp_path, clock, folders(tmp_path / "before"))
    signed = signed_by("ours", tmp_path / "before" / "version" / "waiting")
    # The deploy brings a newer one to wait, and the one that waited until now.
    folder = folders(tmp_path / "after", waits=False)
    newest = "c" * 12
    make_version(folder / "waiting", code=newest, built="2026-12-25T16:00:00Z")
    make_version(folder / "waited", NEWER_FILES, code=NEWER, built=NEWER_BUILT)
    after = start(tmp_path, clock, folder)
    assert offers(after) == CODE
    assert before.test_client().post("/connector/waiting", data=signed).status_code == 200
    versions = after.extensions[EXTENSION]["connector_versions"]
    versions.look()
    assert offers(after) == NEWER and versions.waiting.code == newest
    # Once the newest is offered, no earlier one takes its place.
    after.test_client().post("/connector/waiting", data=signed_by("ours", folder / "waiting"))
    versions.look()
    assert offers(after) == newest
