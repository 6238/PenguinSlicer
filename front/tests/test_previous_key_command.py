"""The command that lists the connectors still to be given a new token after the relay's secret
key is replaced (README-details.md, "Running the relay, from phase 5"; the architecture's
"Replacing a secret"; contracts/relay-caller.md, `previous_key_connectors`), with printer
delivery's real relay on the folder form of the state bucket and the fake clock."""

import io
import json

import pytest

import penguin_delivery_relay as real
import secret_watch
from front_helpers import DEV_GROUP, Lines, environ, shut, sign_in
from penguin_front import __main__ as command
from penguin_front.app import create_app
from penguin_front.buckets import FolderBucket
from penguin_front.relaying import make_relay
from penguin_front.settings import Settings

OLD_KEY = "1f" * 32
NEW_KEY = "2e" * 32
AGENT = "penguincam-printer/1.1.0"


def paired(tmp_path, clock, key, *pairs):
    """Each (group, connector, printer's name) paired, its token collected, through a relay made
    as the front server makes it, with `key` its current key."""
    settings = Settings.from_environ(environ(tmp_path, PENGUIN_RELAY_SECRET_KEY=key))
    relay, _made = make_relay(real, settings=settings,
                              bucket=FolderBucket(tmp_path / "state", clock), clock=clock,
                              log=Lines())
    for number, (group, connector, name) in enumerate(pairs):
        code = f"B6MQDN7{number}"
        offer = {"code": code, "connector": connector, "printer_name": name, "printer_model": "H2S"}
        relay.offer(offer, AGENT)
        asker = real.Asker(user_key=f"user-{number}", user_name=f"User {number}", group=group)
        assert relay.pair(asker, code).status == 201
        token, _connector, _group, _why = relay.offer(offer, AGENT)
        assert token
        secret_watch.current.secret(token)


def listed(tmp_path, clock, **settings):
    stdout, stderr = io.StringIO(), io.StringIO()
    status = command.main(["previous-key-connectors"], environ=environ(tmp_path, **settings),
                          stdout=stdout, stderr=stderr, clock=clock)
    return status, stdout.getvalue(), stderr.getvalue()


def log_lines(tmp_path):
    return [json.loads(text) for path in sorted((tmp_path / "log").rglob("*.jsonl"))
            for text in path.read_text().splitlines()]


def test_after_a_replacement_it_lists_each_connector_whose_token_is_under_the_previous_key(
        tmp_path, clock):
    paired(tmp_path, clock, OLD_KEY, ("group-a", "d" + "a" * 16, "Shop H2S"),
           ("group-b", "d" + "b" * 16, "Lab X1"))
    # A connector paired after the replacement holds a token under the new key.
    paired(tmp_path, clock, NEW_KEY, ("group-c", "d" + "c" * 16, "Annex P1S"))
    status, said, errors = listed(tmp_path, clock, PENGUIN_RELAY_SECRET_KEY=NEW_KEY,
                                  PENGUIN_RELAY_SECRET_KEY_PREVIOUS=OLD_KEY)
    assert status == 0, errors
    lines = said.splitlines()
    assert lines[0] == "2 connectors still to be given a new token:"
    assert sorted(lines[1:3]) == [
        f"  group group-a  connector d{'a' * 16}  printer Shop H2S",
        f"  group group-b  connector d{'b' * 16}  printer Lab X1"]
    assert "next sync" in lines[3] and "paired again" in lines[3]
    assert "Annex P1S" not in said
    # The keys are in no line, on the screen or in the log.
    everything = said + errors + json.dumps(log_lines(tmp_path))
    assert OLD_KEY not in everything and NEW_KEY not in everything
    [line] = [line for line in log_lines(tmp_path)
              if line["event"] == "previous_key_connectors_listed"]
    assert (line["component"], line["count"], line["previous_key"]) == ("front", 2, True)


def test_one_connector_is_one_connector(tmp_path, clock):
    paired(tmp_path, clock, OLD_KEY, ("group-a", "d" + "a" * 16, "Shop H2S"))
    status, said, _errors = listed(tmp_path, clock, PENGUIN_RELAY_SECRET_KEY=NEW_KEY,
                                   PENGUIN_RELAY_SECRET_KEY_PREVIOUS=OLD_KEY)
    assert status == 0
    assert said.splitlines()[0] == "1 connector still to be given a new token:"


def test_with_every_connector_renewed_it_says_the_previous_key_may_be_removed(tmp_path, clock):
    paired(tmp_path, clock, NEW_KEY, ("group-a", "d" + "a" * 16, "Shop H2S"))
    status, said, _errors = listed(tmp_path, clock, PENGUIN_RELAY_SECRET_KEY=NEW_KEY,
                                   PENGUIN_RELAY_SECRET_KEY_PREVIOUS=OLD_KEY)
    assert status == 0
    assert said == ("No connector is still to be given a new token: every paired connector uses a "
                    "token under the current key, so PENGUIN_RELAY_SECRET_KEY_PREVIOUS can "
                    "be removed.\n")


def front_server_with_keys(tmp_path, clock, standin, **keys):
    """The front server's application with the real relay, started, on the test's folders."""
    app = create_app(Settings.from_environ(environ(tmp_path, PENGUIN_SLICE_URL=standin.url,
                                                   **keys)),
                     clock=clock, log=Lines(), relay_package=real)
    app.extensions["penguin_front"]["relay"].start()
    return app


def ended(app, standin):
    app.extensions["penguin_front"]["relay"].stop()
    shut(app, standin)


IDLE = {"state": "idle", "file": "", "percent": None, "remaining_min": None, "layer": 0,
        "layers": 0, "error": None,
        "printer": {"model": "H2S", "name": "Shop H2S", "serial": "01P00A"}}


def test_a_connector_given_its_new_token_at_its_sync_leaves_the_list(tmp_path, clock, standin):
    connector_id = "d" + "a" * 16
    headers = {"User-Agent": AGENT}
    # Paired under the old key, through the front server, as an administrator pairs it.
    before = front_server_with_keys(tmp_path, clock, standin, PENGUIN_RELAY_SECRET_KEY=OLD_KEY)
    page, connector = before.test_client(), before.test_client()
    sign_in(page)
    offer = {"code": "B6MQ-DN77", "connector": connector_id, "printer_name": "Shop H2S",
             "printer_model": "H2S"}
    assert connector.post("/printer/connector/pair", json=offer, headers=headers).status_code == 404
    assert page.post("/api/printer/pairing", json={"code": "b6mq-dn77"},
                     headers=DEV_GROUP).status_code == 201
    old_token = connector.post("/printer/connector/pair", json=offer, headers=headers).get_json()["token"]
    secret_watch.current.secret(old_token)
    ended(before, standin)
    # The key replaced: the front server restarted with the new key and the old beside it.
    keys = {"PENGUIN_RELAY_SECRET_KEY": NEW_KEY, "PENGUIN_RELAY_SECRET_KEY_PREVIOUS": OLD_KEY}
    status, said, _errors = listed(tmp_path, clock, **keys)
    assert (status, said.splitlines()[0]) == (0, "1 connector still to be given a new token:")
    assert connector_id in said
    after = front_server_with_keys(tmp_path, clock, standin, **keys)
    try:
        connector = after.test_client()
        # Its next sync, with the old token, is answered with a new one under the new key;
        # it is still listed until it has used the new one.
        answer = connector.post("/printer/connector/sync", json=IDLE,
                             headers=dict(headers, Authorization=f"Bearer {old_token}"))
        assert answer.status_code == 200, answer.get_json()
        new_token = answer.get_json()["token"]
        secret_watch.current.secret(new_token)
        assert new_token != old_token
        assert connector_id in listed(tmp_path, clock, **keys)[1]
        # The sync after, with the new token: it has saved it, and leaves the list.
        answer = connector.post("/printer/connector/sync", json=IDLE,
                             headers=dict(headers, Authorization=f"Bearer {new_token}"))
        assert answer.status_code == 200, answer.get_json()
        assert "token" not in answer.get_json()
    finally:
        ended(after, standin)
    status, said, _errors = listed(tmp_path, clock, **keys)
    assert status == 0
    assert said.startswith("No connector is still to be given a new token: every paired connector")


def test_with_no_previous_key_there_is_nothing_to_list(tmp_path, clock):
    paired(tmp_path, clock, OLD_KEY, ("group-a", "d" + "a" * 16, "Shop H2S"))
    status, said, _errors = listed(tmp_path, clock, PENGUIN_RELAY_SECRET_KEY=OLD_KEY)
    assert status == 0
    assert said == ("No previous relay secret key is set (PENGUIN_RELAY_SECRET_KEY_PREVIOUS): "
                    "no replacement is under way, so no connector waits for a new token.\n")
    [line] = [line for line in log_lines(tmp_path)
              if line["event"] == "previous_key_connectors_listed"]
    assert (line["count"], line["previous_key"]) == (0, False)


def test_a_state_bucket_that_cannot_be_read_is_said_with_status_1(tmp_path, clock,
                                                                   monkeypatch):
    def unreadable(self, prefix=""):
        raise real.StoreUnavailable("the state bucket did not answer")

    monkeypatch.setattr("penguin_front.relay_store.RelayStore.list", unreadable)
    status, said, errors = listed(tmp_path, clock, PENGUIN_RELAY_SECRET_KEY=NEW_KEY,
                                  PENGUIN_RELAY_SECRET_KEY_PREVIOUS=OLD_KEY)
    assert (status, said) == (1, "")
    assert errors.splitlines()[-1] == (
        "penguin_front previous-key-connectors: the state bucket could not be read, so the "
        "connectors could not be listed: the state bucket did not answer")
    [line] = [line for line in log_lines(tmp_path)
              if line["event"] == "previous_key_connectors_unlisted"]
    assert line["detail"] == "the state bucket did not answer"


def test_a_refused_setting_stops_it_with_status_2_naming_the_setting(tmp_path, clock):
    status, said, errors = listed(tmp_path, clock, PENGUIN_RELAY_SECRET_KEY="short")
    assert (status, said) == (2, "")
    refused, said_why = errors.splitlines()
    assert json.loads(refused)["event"] == "start_refused"
    assert json.loads(refused)["setting"] == "PENGUIN_RELAY_SECRET_KEY"
    assert said_why.startswith("penguin_front previous-key-connectors: PENGUIN_RELAY_SECRET_KEY: ")
    assert "short" not in errors


def test_without_the_development_identity_the_key_is_required(tmp_path, clock):
    status, _said, errors = listed(tmp_path, clock, PENGUIN_DEV_IDENTITY=None)
    assert status == 2
    assert "PENGUIN_RELAY_SECRET_KEY" in errors


@pytest.mark.parametrize("argv", [["previous-key-connectors", "--host", "x"], ["nothing"]])
def test_the_command_takes_no_other_arguments(argv):
    with pytest.raises(SystemExit):
        command.parse_args(argv)
