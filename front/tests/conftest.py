"""Guards every test of the fast suite is held to, and the fixtures most tests share.

- No network beyond loopback: a connection to, or a name lookup of, anything but the
  loopback address fails the test where it is made, naming the address. So no test can
  reach Onshape, R2 or anything else real, from the first test on.
- No fixed ports: a connection to the front server's or the slice service's default port
  fails the test, so no test reaches a slice service or a front server that really runs on
  this machine.
- No sleeping: `time.sleep` fails the test. Time passes through the fake clock.
- No secret written: a log line or an answer of the front server holding a secret the test
  used fails the test (tests/secret_watch.py).
"""

import ipaddress
import socket
import time

import pytest

from front_fakes import FakeClock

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


def _no_sleep(seconds):
    raise AssertionError(f"time.sleep({seconds!r}) was called: no test sleeps; move the "
                         "fake clock and wait on an event")


@pytest.fixture(autouse=True)
def _guards(monkeypatch):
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

    watch = secret_watch.Watch()
    secret_watch.current = watch
    real_init, real_seal = CookieKey.__init__, CookieKey.seal_bytes
    real_print, real_gather = Log._print, Log.gather
    real_process = Flask.process_response

    def init(self, secret):
        watch.secret(secret)
        real_init(self, secret)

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
            watch.text(where, json.dumps([(k, v) for k, v in response.headers.items()
                                          if k.lower() != "set-cookie"]))
            if not response.is_streamed and not response.direct_passthrough:
                watch.text(where, response.get_data().decode("utf-8", "replace"))
        return response

    from penguin_front import relaying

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
    real_pair, real_issue = relay_class.pair, relay_class.issue_token
    real_path = relay_class.download_path

    def pair(self, asker, code):
        if isinstance(code, str):
            normal = re.sub(r"[^0-9A-Za-z]", "", code).upper()
            for form in (code, normal, f"{normal[:4]}-{normal[4:]}", f"{normal[:4]} {normal[4:]}"):
                watch.secret(form)
        return real_pair(self, asker, code)

    def issue_token(self, *args, **kwargs):
        token = real_issue(self, *args, **kwargs)
        watch.secret(token)
        return token

    def download_path(delivery_id, download):
        watch.secret(download)
        return real_path(delivery_id, download)

    monkeypatch.setattr(relay_class, "pair", pair)
    monkeypatch.setattr(relay_class, "issue_token", issue_token)
    monkeypatch.setattr(relay_class, "download_path", staticmethod(download_path))


@pytest.fixture(autouse=True)
def _the_relays_plate_names_until_the_join(monkeypatch):
    """A bridge while the relay's half of PR-13 and PR-14 is built in another tree: when the
    real `penguin_delivery_relay` does not yet offer `PlateNeeds`, it is lent the stand-in's,
    its `SlicedFile` a `needs` field, and its `printer` and `send` the contract's new
    arguments, which the real relay of before cannot act on, so a test giving one a value
    fails. Once the two halves are joined it does nothing, and is to be removed with the
    join (decisions-while-building.md, T13.4 and T14.3)."""
    import dataclasses

    import penguin_delivery_relay as real

    import relay_fake

    if hasattr(real, "PlateNeeds"):
        return
    relay_class = real.Relay
    real_printer, real_send = relay_class.printer, relay_class.send

    def printer(self, asker, plate=None):
        assert plate is None, "the real relay of before the join gives no verdict on a plate"
        return real_printer(self, asker)

    def send(self, asker, sliced_file, print_from=None):
        assert print_from is None, "the real relay of before the join takes no print_from"
        return real_send(self, asker, sliced_file)

    monkeypatch.setattr(real, "PlateNeeds", relay_fake.PlateNeeds, raising=False)
    monkeypatch.setattr(real, "SlicedFile", dataclasses.make_dataclass(
        "SlicedFile", [("needs", object, dataclasses.field(default=None))],
        bases=(real.SlicedFile,), frozen=True))
    monkeypatch.setattr(relay_class, "printer", printer)
    monkeypatch.setattr(relay_class, "send", send)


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
