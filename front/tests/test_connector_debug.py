"""TEMPORARY: the debug mode's key and the operator's command (connector_debug.py), against the
front server with printer delivery's real relay and the printer connector's own check of a
signature. What it shows that no component's suite can: that the three agree on what is
signed."""

import base64
import importlib.util
import io
import json
from pathlib import Path

import pytest

from penguin_front import connector_debug
from front_helpers import KEY
from test_real_relay import app, bucket, client, connector, log, paired  # noqa: F401

SIGNATURES = Path(__file__).parents[2] / "delivery/connector/penguin_delivery_connector/debug_signature.py"
_spec = importlib.util.spec_from_file_location("debug_signature", SIGNATURES)
debug_signature = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(debug_signature)

SESSION = "ab" * 16
SCRIPT = "print('caf\u00e9', \"quoted\")\n"
PNG = base64.b64encode(b"\x89made up").decode()


def through(http):
    """The operator's request, over the application's test client."""
    def post(data, headers):
        answer = http.post(connector_debug.PATH, data=data, headers=headers)
        return answer.status_code, answer.data
    return post


class DebugConnector:
    """A paired connector in debug mode, which answers the script it is given when the operator
    waits."""

    def __init__(self, connector, name="../../picture 1.h264"):
        self.connector, self.verdict, self.name = connector, None, name

    def ask(self, **more):
        return self.connector.http.post(
            "/printer/connector/debug", headers=self.connector.headers(),
            json={"session": SESSION, "ends_in_s": 60, "printers": [self.connector.printer],
                  **more}).get_json()

    def answer(self, _seconds=None):
        given = self.ask()
        run = given["run"]
        self.verdict = debug_signature.verify(
            bytes.fromhex(given["key"]), bytes.fromhex(run["signature"]),
            debug_signature.signed_text(self.connector.connector, SESSION, run))
        self.script = run["script"]
        assert self.ask(result={"run": run["run"], "outcome": "ended", "status": 0,
                                "output": "took one", "files": [
                                    {"name": self.name, "data": PNG}]}) == {"taken": True}


def command(app, clock, connector, *argv, key=KEY):
    out, err = io.StringIO(), io.StringIO()
    status = connector_debug.main(
        ["--url", "http://x", *argv], stdin=io.StringIO(key + "\n"), stdout=out, stderr=err,
        post=through(app.test_client()), now=clock.now, sleep=connector.answer)
    return status, out.getvalue(), err.getvalue()


@pytest.fixture
def debugging(client, connector):  # noqa: F811
    paired(client, connector)
    made = DebugConnector(connector)
    made.ask()
    return made


def test_a_script_goes_out_signed_as_the_connector_checks_it_and_its_files_come_back(
        app, clock, debugging, tmp_path, log):  # noqa: F811
    script, more = tmp_path / "a.py", tmp_path / "b.py"
    script.write_text(SCRIPT, encoding="utf-8")
    more.write_text("print(2)", encoding="utf-8")
    status, out, err = command(app, clock, debugging, "run", "--script", str(script),
                               "--script", str(more), "--out", str(tmp_path / "out"))
    assert (status, err) == (0, "") and debugging.verdict is True
    assert debugging.script == SCRIPT + "\nprint(2)" and "took one" in out
    [written] = (tmp_path / "out").iterdir()
    assert written.read_bytes() == b"\x89made up" and "/" not in written.name
    # Nothing is left in the relay's memory, nor said in the log.
    assert app.extensions["penguin_front"]["relay"].debug._runs == {}
    said = json.dumps(log.lines, default=str)
    assert "debug_script_sent" in said and "quoted" not in said and PNG not in said
    assert KEY not in out + said


def test_another_key_lists_and_sends_nothing(app, clock, debugging, tmp_path):  # noqa: F811
    assert command(app, clock, debugging, "list")[0] == 0
    status, out, err = command(app, clock, debugging, "list", key="ab" * 16)
    assert (status, out) == (1, "") and "did not take the signed request" in err


def test_a_users_cookie_opens_nothing(client, debugging):  # noqa: F811
    assert client.post(connector_debug.PATH, json={"do": "list"}).status_code == 404


def test_with_no_cookie_key_given_the_relay_passes_no_script():
    class Relay:
        class debug:
            public_key = verify = None

    connector_debug.arm(Relay, None)
    assert Relay.debug.verify is None
    connector_debug.arm(None, KEY)      # a front server with no relay


def test_the_connectors_check_refuses_every_changed_byte():
    key = connector_debug.signing_key(KEY)
    public, message = bytes.fromhex(connector_debug.public_text(key)), b"some message"
    good = key.sign(message)
    assert debug_signature.verify(public, good, message)
    assert not debug_signature.verify(public, good, message + b".")
    for at in range(0, 64, 7):
        bad = bytearray(good)
        bad[at] ^= 1
        assert not debug_signature.verify(public, bytes(bad), message)
    # A key of small order would take a signature nobody made.
    identity = (1).to_bytes(32, "little")
    assert not debug_signature.verify(identity, identity + bytes(32), message)
