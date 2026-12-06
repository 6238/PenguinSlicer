"""The development identity on an address other than the machine's own loopback address
(README-details.md, "The development identity"): the front server starts, since a person may
mean it, and says plainly at its start that anyone who reaches that address is signed in and
can pair a printer and start a print."""

import io
import json
import threading

import pytest
import waitress

from front_helpers import ONSHAPE_MADE_UP, make_dist, nobody_listens
from penguin_front.__main__ import parse_args
from penguin_front.server import is_loopback, serve, stop_server

VERSION = "20261127T221405Z-1a2b3c4"
COOKIE_KEY = "a-cookie-key-only-the-tests-use-7f3a"
RELAY_KEY = "ab" * 32


def environ(tmp_path, **extra):
    return {"PENGUIN_DEV_IDENTITY": "1", "PENGUIN_STATE_DIR": str(tmp_path / "state"),
            "PENGUIN_LOG_DIR": str(tmp_path / "log"), "PENGUIN_VERSION": VERSION,
            "PENGUIN_WIZARD_DIST": str(make_dist(tmp_path / "dist")),
            "PENGUIN_SLICE_URL": nobody_listens(), "PENGUIN_FRONT_THREADS": "2",
            **ONSHAPE_MADE_UP, **extra}


@pytest.mark.parametrize("host", ["127.0.0.1", "127.0.0.2", "127.255.255.254", "::1",
                                  "localhost", "LocalHost", "[::1]"])
def test_the_machines_own_loopback_addresses_are_loopback(host):
    assert is_loopback(host)


@pytest.mark.parametrize("host", ["0.0.0.0", "", "::", "[::]", "192.168.1.40", "10.0.0.5",
                                  "fe80::1", "print.example.com", "localhost.example.com",
                                  "127.0.0.1 0.0.0.0", None])
def test_every_other_host_is_not_loopback(host):
    assert not is_loopback(host)


def started_on(tmp_path, clock, monkeypatch, host, **extra):
    """Start the front server as if on `host`, stop it at once; gives (its lines, what it
    said on standard error). The web server itself listens on 127.0.0.1 whatever `host` is,
    so that no test listens beyond loopback: only the front server's own reading of its
    `--host` is under test."""
    made = waitress.create_server

    def on_loopback(app, **kwargs):
        # For `::` the front server hands waitress a socket of both families, bound and not
        # yet listening: it is closed unused, and loopback taken in its place.
        for sock in kwargs.pop("sockets", []):
            sock.close()
            kwargs["port"] = 0
        return made(app, **{**kwargs, "host": "127.0.0.1"})

    monkeypatch.setattr(waitress, "create_server", on_loopback)
    stdout, stderr = io.StringIO(), io.StringIO()
    status = serve(parse_args(["serve", "--host", host, "--port", "0"]),
                   environ=environ(tmp_path, **extra), stdout=stdout, stderr=stderr,
                   clock=clock, on_listening=lambda server: threading.Thread(
                       target=stop_server, args=(server,)).start())
    assert status == 0, stdout.getvalue()[-2000:]
    return [json.loads(line) for line in stdout.getvalue().splitlines()], stderr.getvalue()


@pytest.mark.parametrize("host", ["0.0.0.0", "192.168.1.40", "::"])
def test_the_development_identity_on_another_address_starts_with_a_plain_warning(
        tmp_path, clock, monkeypatch, host):
    lines, said = started_on(tmp_path, clock, monkeypatch, host)
    events = [line["event"] for line in lines]
    # Just after the start line, before anything is served.
    assert events[:2] == ["start", "dev_identity_reachable"], events
    warning = lines[1]
    assert warning["host"] == host
    for words in (host, "development identity", "anyone who can reach",
                  "pair a printer", "start a print", "127.0.0.1"):
        assert words in warning["detail"], (words, warning["detail"])
    # The relay takes plain HTTP always, so the warning says nothing of it.
    assert "plain HTTP" not in warning["detail"]
    # The same words for the person who typed the command.
    assert said.startswith("penguin_front serve: warning: ")
    assert warning["detail"] in said
    # And in the log folder, with every other line.
    written = [json.loads(text)["event"] for path in sorted((tmp_path / "log").rglob("*.jsonl"))
               for text in path.read_text().splitlines()]
    assert "dev_identity_reachable" in written


def test_the_development_identity_with_its_own_keys_on_another_address_still_warns(
        tmp_path, clock, monkeypatch):
    # The warning is about who is signed in, not about which keys are set: a cookie key
    # and a relay key given beside the development identity change nothing.
    lines, said = started_on(tmp_path, clock, monkeypatch, "0.0.0.0",
                             PENGUIN_COOKIE_KEY=COOKIE_KEY, PENGUIN_RELAY_SECRET_KEY=RELAY_KEY)
    assert lines[0]["event"] == "start" and lines[0]["dev_identity"] is True
    assert [line["event"] for line in lines][:2] == ["start", "dev_identity_reachable"]
    assert said.startswith("penguin_front serve: warning: ")


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "::1"])
def test_the_development_identity_on_loopback_starts_with_no_warning(
        tmp_path, clock, monkeypatch, host):
    lines, said = started_on(tmp_path, clock, monkeypatch, host)
    assert "dev_identity_reachable" not in [line["event"] for line in lines]
    assert said == ""


def test_a_front_server_without_the_development_identity_on_any_address_gives_no_warning(
        tmp_path, clock, monkeypatch):
    lines, said = started_on(tmp_path, clock, monkeypatch, "0.0.0.0",
                             PENGUIN_DEV_IDENTITY="0", PENGUIN_COOKIE_KEY=COOKIE_KEY,
                             PENGUIN_RELAY_SECRET_KEY=RELAY_KEY)
    assert lines[0]["event"] == "start" and lines[0]["dev_identity"] is False
    assert "dev_identity_reachable" not in [line["event"] for line in lines]
    assert said == ""
