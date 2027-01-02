"""Guards every test of the fast suite is held to, and the fixtures most tests share.

- No network beyond loopback: a connection to, or a name lookup of, anything but the
  loopback address fails the test where it is made, naming the address. So no test can
  reach Onshape, R2 or anything else real, from the first test on.
- No fixed ports: a connection to the front server's or the slice service's default port
  fails the test, so no test reaches a slice service or a front server that really runs on
  this machine.
- No sleeping: `time.sleep` fails the test. Time passes through the fake clock.
- The retry waits unspread: each is the policy's figure exactly (penguin_front.retrying).
- No secret written: a log line or an answer of the front server holding a secret the test
  used fails the test (tests/secret_watch.py).
- No real Sentry: the environment's Sentry settings are removed, and starting the library
  with a DSN that is not on loopback fails the test. The fake sender (`sentry_sent`,
  `sentry_lines`) holds what the gate hands to the library.
"""

import gc
import ipaddress
import socket
import sys
import time
from pathlib import Path

import pytest

# Imported before any test replaces `time.sleep`: the library binds `sleep` when it is
# first imported (its background worker), and must bind the real one.
import penguin_front.sentry  # noqa: F401
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "test_support"))
pytest.register_assert_rewrite("slow_and_stuck")      # a plugin, imported by the helpers first
import no_real_limits  # noqa: E402  (found through the path above)
import routes_once  # noqa: E402
from front_fakes import FakeClock  # noqa: E402

routes_once.install()     # before any application is made
no_real_limits.install()
pytest_plugins = ["slow_and_stuck"]      # no limit of time on a test


def _read_the_certificates_once():
    """One TLS context for the suite's own run of httpx: each `httpx.Client` made reads the
    certificates' file (10 to 30 ms, more than most tests), though no test speaks TLS, and
    the clients of a test's application are new for every test. Each client keeps its own
    connections."""
    from httpx._transports import default

    real, kept = default.create_ssl_context, {}

    def create_ssl_context(verify=True, cert=None, trust_env=True):
        if cert is not None or not isinstance(verify, bool):
            return real(verify=verify, cert=cert, trust_env=trust_env)
        key = (verify, trust_env)
        if key not in kept:
            kept[key] = real(verify=verify, cert=cert, trust_env=trust_env)
        return kept[key]

    default.create_ssl_context = create_ssl_context


_read_the_certificates_once()

#: The standard library's HTTP server looks up the full name of the address it binds, for a
#: field nothing here reads: about a millisecond for each stand-in, asked of the machine's
#: resolver, which the fast suite does not depend on.
socket.getfqdn = lambda name="": name


def pytest_collection_finish():
    """What importing and collecting the suite made is there for the whole run: Python's
    collector stops looking through it, a tenth of the suite's time."""
    gc.collect()
    gc.freeze()


_LOOPBACK_NAMES = {"localhost", "localhost.localdomain"}
_real_getaddrinfo = socket.getaddrinfo
_real_connect = socket.socket.connect
_real_connect_ex = socket.socket.connect_ex


class RealNetworkUsed(AssertionError):
    """A test reached for the network beyond the loopback address."""


def _is_loopback(host):
    if isinstance(host, bytes):
        host = host.decode()
    if host is None or host in _LOOPBACK_NAMES:
        return True
    try:
        return ipaddress.ip_address(host.split("%")[0]).is_loopback
    except ValueError:
        return False


def _fixed_ports():
    """The ports the components listen on by default on one machine: the front server's and
    the slice service's. A test reaching one would reach whatever really runs there."""
    from urllib.parse import urlsplit

    from penguin_front.__main__ import DEFAULT_PORT
    from penguin_front.settings import DEFAULT_SLICE_URL

    return {DEFAULT_PORT, urlsplit(DEFAULT_SLICE_URL).port}


_FIXED_PORTS = _fixed_ports()
#: The fixed ports the running test has tried to reach, from any thread.
fixed_ports_used = []


class FixedPortUsed(AssertionError):
    """A test connected to a component's default port: the fast suites use no fixed ports."""


def _check_address(address):
    if isinstance(address, tuple) and not _is_loopback(address[0]):
        raise RealNetworkUsed(f"a test connected to {address[0]!r}: the fast suite reaches "
                              "nothing beyond the loopback address")
    if isinstance(address, tuple) and len(address) > 1 and address[1] in _FIXED_PORTS:
        # Noted as well as raised: a following of the front server's catches every failure
        # and tries again, so the test is failed at its end even when nothing shows it.
        fixed_ports_used.append(address[1])
        raise FixedPortUsed(f"a test connected to port {address[1]}, a component's default: "
                            "the fast suite uses only ports the system chooses (give the "
                            "front server PENGUIN_SLICE_URL=nobody_listens() or a stand-in's)")


def _guarded_getaddrinfo(host, *args, **kwargs):
    if not _is_loopback(host):
        raise RealNetworkUsed(f"a test looked up {host!r}: the fast suite reaches nothing "
                              "beyond the loopback address")
    return _real_getaddrinfo(host, *args, **kwargs)


def _guarded_connect(self, address):
    _check_address(address)
    return _real_connect(self, address)


def _guarded_connect_ex(self, address):
    _check_address(address)
    return _real_connect_ex(self, address)


_real_sleep = time.sleep


def _no_sleep(seconds):
    # The standard library's `subprocess` polls a real process it waits on with a timeout
    # (`Popen._wait`): that is a real process's wait, bounded by its timeout, not a test
    # sleeping to see whether something happened. Seen failing a test under coverage on a
    # busy machine (git, run while packing the connector, slow to end); allowed alone.
    import sys

    if sys._getframe(1).f_globals.get("__name__") == "subprocess":
        return _real_sleep(seconds)
    raise AssertionError(f"time.sleep({seconds!r}) was called: no test sleeps; move the "
                         "fake clock and wait on an event")


@pytest.fixture(autouse=True, scope="session")
def _folders_only_read(tmp_path_factory):
    """The folders every front server of a test reads and none changes, made once
    (front_helpers.SHARED)."""
    import front_helpers

    folder = tmp_path_factory.mktemp("shared")
    front_helpers.make_shared(folder)
    yield
    front_helpers.unmake_shared(folder)


@pytest.fixture(autouse=True)
def _guards(monkeypatch):
    from penguin_front import retrying

    # The retry waits' spread at its middle, so that a test moving the fake clock knows each
    # wait (tests/test_retrying.py holds the spread itself).
    monkeypatch.setattr(retrying, "draw", lambda: 0.5)
    monkeypatch.setattr(socket, "getaddrinfo", _guarded_getaddrinfo)
    monkeypatch.setattr(socket.socket, "connect", _guarded_connect)
    monkeypatch.setattr(socket.socket, "connect_ex", _guarded_connect_ex)
    monkeypatch.setattr(time, "sleep", _no_sleep)
    fixed_ports_used.clear()
    yield
    used, fixed_ports_used[:] = sorted(set(fixed_ports_used)), []
    assert not used, (f"the test connected to the fixed port(s) {used}: the fast suite uses "
                      "only ports the system chooses")


@pytest.fixture(autouse=True)
def _no_secret_written(monkeypatch):
    """No log line and no answer of the front server holds a secret the test used
    (tests/secret_watch.py). Set up before every other fixture, so torn down after them:
    what an application writes as it is shut is watched too."""
    import json

    from flask import Flask, request

    import secret_watch
    from penguin_front.cookie import CookieKey
    from penguin_front.log import Log, line_text

    from front_helpers import ONSHAPE_MADE_UP

    watch = secret_watch.Watch()
    secret_watch.current = watch
    # The Onshape app's secret every test's settings carry: never in a line or an answer.
    watch.secret(ONSHAPE_MADE_UP["PENGUIN_ONSHAPE_CLIENT_SECRET"])
    real_init, real_seal = CookieKey.__init__, CookieKey.seal_bytes
    real_print, real_gather = Log._print, Log.gather
    real_process = Flask.process_response

    def init(self, secret, previous=None):
        watch.secret(secret)
        if previous is not None:
            watch.secret(previous)
        real_init(self, secret, previous)

    def seal(self, plain):
        value = real_seal(self, plain)
        watch.secret(value)
        return value

    def printed(self, text):
        watch.text("the log", text)
        real_print(self, text)

    def gathered(self, lines):
        lines = list(lines)
        for line in lines:
            watch.text("the log's gathered lines", line_text(line))
        real_gather(self, lines)

    def process(self, response):
        response = real_process(self, response)
        if self.name == "penguin_front":
            where = f"the answer to {request.method} {request.path}"
            if request.endpoint == "claude_file":   # the address's own secret
                watch.secret(request.path.rsplit("/", 1)[1])
            # What each answer of Claude's sign-in is for carries a secret by design.
            by_design = {"set-cookie"} | (
                {"location"} if request.endpoint == "claude_connect" else set())
            watch.text(where, json.dumps([(k, v) for k, v in response.headers.items()
                                          if k.lower() not in by_design]))
            if not response.is_streamed and not response.direct_passthrough and (
                    request.endpoint, response.status_code) not in (
                    ("claude_token", 200), ("claude_code", 201)):
                watch.text(where, response.get_data().decode("utf-8", "replace"))
        return response

    from penguin_front import claude_codes, relaying

    real_make = claude_codes.make

    def make(*args):
        code, good_until = real_make(*args)
        watch.secret(code)
        return code, good_until

    monkeypatch.setattr(claude_codes, "make", make)

    real_keys = relaying.secret_keys

    def relay_keys(package, settings):
        keys, made = real_keys(package, settings)
        for key in (keys.current, keys.previous):
            if key is not None:
                watch.secret(key)
        return keys, made

    monkeypatch.setattr(relaying, "secret_keys", relay_keys)
    _watch_the_real_relay(monkeypatch, watch)
    monkeypatch.setattr(CookieKey, "__init__", init)
    monkeypatch.setattr(CookieKey, "seal_bytes", seal)
    monkeypatch.setattr(Log, "_print", printed)
    monkeypatch.setattr(Log, "gather", gathered)
    monkeypatch.setattr(Flask, "process_response", process)
    yield watch
    secret_watch.current = secret_watch.Watch()
    leaks = watch.leaks()
    assert not leaks, f"a secret was written: {leaks[:5]}"


def _watch_the_real_relay(monkeypatch, watch):
    """The secrets printer delivery's real relay hands out or is handed, noted for the watch
    as the stand-in notes its own (tests/relay_fake.py): each pairing code typed (as typed,
    normalised and in its display form), each connector's token the relay issues, and the
    unguessable part of each address a connector fetches a sliced file from. A line or an
    answer of the front server holding one fails the test."""
    import re

    import penguin_delivery_relay

    relay_class = penguin_delivery_relay.Relay
    real_pair, real_issue = relay_class.pair_connector, relay_class.issue_token
    real_path = relay_class.download_path
    real_add = relay_class.add_printer

    def pair_connector(self, asker, code, *args, **kwargs):
        if isinstance(code, str):
            normal = re.sub(r"[^0-9A-Za-z]", "", code).upper()
            for form in (code, normal, f"{normal[:4]}-{normal[4:]}", f"{normal[:4]} {normal[4:]}"):
                watch.secret(form)
        return real_pair(self, asker, code, *args, **kwargs)

    def add_printer(self, asker, connector, name, values, *args, **kwargs):
        # The three values typed for a printer: in no line and no answer of the front
        # server, as the stand-in holds them (tests/relay_fake.py).
        if isinstance(values, dict):
            for value in values.values():
                if isinstance(value, str) and value:
                    watch.secret(value)
        return real_add(self, asker, connector, name, values, *args, **kwargs)

    def issue_token(self, *args, **kwargs):
        token = real_issue(self, *args, **kwargs)
        watch.secret(token)
        return token

    def download_path(delivery_id, download):
        watch.secret(download)
        return real_path(delivery_id, download)

    real_change = relay_class.connection_change

    def connection_change(self, asker, printer, values, *args, **kwargs):
        # A printer's access code, or a Prusa's username and password, entered on the page: in
        # no line and no answer to a page.
        for name in ("access_code", "username", "password"):
            if isinstance(values, dict) and isinstance(values.get(name), str):
                watch.secret(values[name])
        return real_change(self, asker, printer, values, *args, **kwargs)

    monkeypatch.setattr(relay_class, "pair_connector", pair_connector)
    monkeypatch.setattr(relay_class, "add_printer", add_printer)
    monkeypatch.setattr(relay_class, "issue_token", issue_token)
    monkeypatch.setattr(relay_class, "connection_change", connection_change)
    monkeypatch.setattr(relay_class, "download_path", staticmethod(download_path))


class PartStored(AssertionError):
    """A part's bytes were found in a bucket: parts pass through and are never stored."""


#: The shortest stretch of a part's bytes the watch looks for; and the one it looks for in a
#: longer part, its first `PART_NEEDLE_BYTES` and its last, so that a part stored only in
#: part, as a write cut short leaves it, is found too.
PART_NEEDLE_BYTES = 64


def parts_found(roots, parts):
    """[(file, part's first bytes)] for each file under `roots` holding a needle of a part."""
    from pathlib import Path

    needles = set()
    for body in parts:
        if len(body) >= PART_NEEDLE_BYTES:
            needles.update({body[:PART_NEEDLE_BYTES], body[-PART_NEEDLE_BYTES:]})
    found = []
    for root in {Path(r) for r in roots}:
        if not root.is_dir():
            continue
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            data = path.read_bytes()
            found.extend((str(path), needle[:16]) for needle in needles if needle in data)
    return found


@pytest.fixture(autouse=True)
def _no_part_stored(monkeypatch):
    """No part's bytes are in the state bucket or the log bucket (README-details.md, "Where
    the front server sits", Tests): every part body the front server passed on during the
    test is looked for, at the test's end, in every file under every bucket folder the test
    made, temporary files included. Being per test, it holds after the whole fast suite."""
    from penguin_front import buckets, parts

    roots, uploaded = [], []
    real_init, real_pieces = buckets.FolderBucket.__init__, parts._pieces

    def init(self, root, *args, **kwargs):
        real_init(self, root, *args, **kwargs)
        roots.append(self.root)

    def pieces(stream, length):
        body = []
        try:
            for piece in real_pieces(stream, length):
                body.append(piece)
                yield piece
        finally:
            uploaded.append(b"".join(body))

    monkeypatch.setattr(buckets.FolderBucket, "__init__", init)
    monkeypatch.setattr(parts, "_pieces", pieces)
    yield uploaded, roots
    found = parts_found(roots, uploaded)
    if found:
        raise PartStored(f"a part's bytes are in a bucket: {found[:5]}")


class RealSentryUsed(AssertionError):
    """A test started Sentry's library with a DSN that is not on loopback."""


@pytest.fixture(autouse=True)
def _no_real_sentry(monkeypatch):
    """No test reaches Sentry: the environment's Sentry settings are removed, and the library
    is started only with a loopback DSN (the fake ingest's). The fake sender's doors are put
    back after each test, whatever a test started."""
    from penguin_front import sentry
    from penguin_front.settings import dsn_form

    for name in ("PENGUIN_SENTRY_DSN", "PENGUIN_SENTRY_REQUIRED"):
        monkeypatch.delenv(name, raising=False)
    # The library's own advice to a person setting it up, printed when it finds a coding
    # agent's variables in the environment (as in an agent's container): never in a run.
    monkeypatch.setenv("SENTRY_AGENT_HINTS", "0")
    real_init = sentry.init_sdk

    def init_sdk(settings, **kwargs):
        if settings.sentry_dsn is not None and dsn_form(settings.sentry_dsn) != "loopback":
            raise RealSentryUsed("a test started Sentry's library with a DSN that is not on "
                                 "loopback: the fast suite sends only to the fake ingest")
        return real_init(settings, **kwargs)

    monkeypatch.setattr(sentry, "init_sdk", init_sdk)
    yield
    if sentry.SENDER is sentry._capture_error:
        sentry.shutdown()


@pytest.fixture
def sentry_sent(monkeypatch):
    """The fake sender of errors: every error event the gate hands to the library."""
    from penguin_front import sentry

    sent = []
    monkeypatch.setattr(sentry, "SENDER", sent.append)
    return sent


@pytest.fixture
def sentry_lines(monkeypatch):
    """The fake sender of log lines: every line the gate hands to the library."""
    from penguin_front import sentry

    lines = []
    monkeypatch.setattr(sentry, "LINE_SENDER", lines.append)
    return lines


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def standin(clock):
    """The stand-in for the slice service on a port the system chooses, on the test's clock."""
    from slice_standin import SliceStandIn

    standin = SliceStandIn(clock)
    standin.start()
    yield standin
    standin.stop()
