"""The stand-in relay: printer delivery's relay as the front server sees it, made from
contracts/relay-caller.md and the page's printer example files (README-details.md, "Phase 5:
the printer", item 1).

The front server is handed a *relay package*: an object offering the names the contract's
import lists (`Relay`, `RelaySettings`, `SecretKeys`, `Asker`, `SlicedFile`, `PlateNeeds`, `Answer`,
`Subscription`, `SliceUse` and the five exceptions), and from PR-4 `pack_connector` with
`ConnectorFiles` and `ConnectorUnusable`. This module is that package for the fast suite,
until printer delivery's `penguin_delivery_relay` replaces it (item 10).

What a test controls:

- `relay.answer(call, file)`: the call answers that example file of
  contracts/examples/wizard-front/, whole, with the status and `Retry-After` the examples'
  README gives it. Only a file the README gives as an answer to that call's request may be
  scripted, so the stand-in never answers what the real relay could not
  (tests/test_relay_fake.py holds the mapping to the contract). By default each call answers
  its first success in the README.
- `relay.fail(call, exception)`: the call raises it, until an answer is scripted again;
  `UnknownDelivery` only from the calls that name a delivery job.
- `relay.uses[(group, slice)]`: what `slice_use` answers; `relay.firsts[delivery]`: a
  subscription's first report (by default the first report of the events example);
  `relay.feed(delivery, report)`: a new report (or None, the record gone) to its listeners.
- `relay.connector_answer`: what `connector_app` answers, `(status, headers, body)`, or an
  exception it raises; `relay.connector_requests` records each request that reached it, and
  `relay.on_connector_request(request)` is called on its thread before it is answered.
- `relay.write(component, event, fields)`: a line through the `log` it was made with, as
  the real relay writes its own lines and each connector telemetry report it accepts.

A pairing code given to `pair` and a connector's token in a request's `Authorization` header
are noted as secrets for the watch (tests/secret_watch.py), so a line or an answer of the
front server holding one fails the test.

Every call is recorded in `relay.calls` as `(name, {argument: value})`, in order. Nothing
here reads the real clock or sleeps.
"""

import copy
import json
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path

import secret_watch
from front_fakes import BACKSTOP_S

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples" / "wizard-front"

#: The page's request each call answers, as the contract's table of the page's calls has it.
REQUESTS = {
    "printer": {("GET", "/api/printer")},
    "pair": {("POST", "/api/printer/pairing")},
    "unpair": {("DELETE", "/api/printer/pairing")},
    "send": {("POST", "/api/printer/deliveries")},
    "delivery": {("GET", "/api/printer/deliveries/<delivery>")},
    "cancel": {("POST", "/api/printer/deliveries/<delivery>/cancel")},
    "stop_following": {("POST", "/api/printer/deliveries/<delivery>/stop-following")},
    "mine": {("GET", "/api/printer/mine")},
    "subscribe": {("GET", "/api/printer/deliveries/<delivery>/events")},
    "stop_print": {("POST", "/api/printer/print-stop")},
}
#: The calls of the contract's sections "To be built" that the front server already makes, and
#: their requests: kept apart from REQUESTS, which holds the contract's table as built, until
#: the integration moves them into it. Each answers an `Answer` from tests/to_be_built/, copies
#: of the contract's examples still to be built, or one a test scripts with `answer_with`.
TO_BE_BUILT_REQUESTS = {
    "connection_change": {("POST", "/api/printer/connection-change")},
}
TO_BE_BUILT = Path(__file__).resolve().parent / "to_be_built"
#: The calls that name a delivery job (or, for `stop_print`, a print), the only ones that
#: raise `UnknownDelivery`.
NAMING_A_DELIVERY = {"delivery", "cancel", "stop_following", "subscribe", "stop_print"}
#: The states of a final report.
FINAL = {"done", "failed", "cancelled"}
#: The shortest secret key the relay takes.
MIN_KEY_BYTES = 32


# The exceptions the contract names.

class UnknownDelivery(LookupError):
    """The delivery job is not known, not the asker's, or of another group."""


class StoreUnavailable(Exception):
    """A read or a write of the store failed, or a record is of a format not read."""


class NotFound(LookupError):
    """The store holds no record of that name."""


class ConditionFailed(Exception):
    """A conditional write of the store found its condition false; nothing was written."""


class SlicedFileGone(Exception):
    """The sliced file is no longer kept."""


class ConnectorUnusable(Exception):
    """The connector's folder cannot be packed; the message names what is wrong."""


# The connector's files (contracts/relay-caller.md, "To be built", "The connector's files"):
# a stand-in packing, so that the front server's serving of them is tested before, and apart
# from, printer delivery's own (the plan's T4.4).

#: The one name of the wheel (contracts/connector-relay.md, "The connector's code, as served").
WHEEL_NAME = "penguin_delivery_connector-1.1.0-py3-none-any.whl"
#: Where the template of `connector.py` takes the front server's address.
ADDRESS_PLACEHOLDER = "__PENGUINSLICER_ADDRESS__"
#: The fixed time of every member of the stand-in's wheel, so that two packings agree.
_WHEEL_TIME = (2026, 1, 1, 0, 0, 0)


@dataclass(frozen=True)
class ConnectorFiles:
    script_template: str
    wheel_name: str
    wheel: bytes = field(repr=False)
    code_of: str
    build_time: str | None = None


#: The stand-in's build time, the same at every packing.
BUILD_TIME = "2026-01-01T00:00:00Z"


def pack_connector(folder):
    """The stand-in for `penguin_delivery_relay.pack_connector`: the template `connector.py`
    as it stands in `folder`, and a wheel zipping every `.py` of its package in sorted order
    at a fixed time, so that two packings of one folder are the same bytes and a changed byte
    changes them. `ConnectorUnusable` without the package, without a readable template, or
    with a template that lacks the placeholder."""
    import hashlib
    import io
    import zipfile

    folder = Path(folder)
    package = folder / "penguin_delivery_connector"
    if not package.is_dir():
        raise ConnectorUnusable(f"{folder} holds no package penguin_delivery_connector")
    try:
        template = (folder / "connector.py").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ConnectorUnusable(f"{folder / 'connector.py'} cannot be read: {exc}") from None
    if ADDRESS_PLACEHOLDER not in template:
        raise ConnectorUnusable(f"{folder / 'connector.py'} holds no {ADDRESS_PLACEHOLDER}")
    digest, packed = hashlib.sha256(), io.BytesIO()
    with zipfile.ZipFile(packed, "w") as wheel:
        for path in sorted(package.rglob("*.py")):
            name = path.relative_to(folder).as_posix()
            data = path.read_bytes()
            digest.update(name.encode() + b"\0" + data)
            wheel.writestr(zipfile.ZipInfo(name, _WHEEL_TIME), data)
    return ConnectorFiles(script_template=template, wheel_name=WHEEL_NAME,
                          wheel=packed.getvalue(), code_of=digest.hexdigest()[:12],
                          build_time=BUILD_TIME)


# The objects the contract names.

@dataclass(frozen=True)
class RelaySettings:
    """The relay's figures. The front server sets `printer_messages`, and `held_wait_s`,
    `stale_after_s` and the counts a minute only when its settings give them."""
    held_wait_s: float = 55.0
    printer_messages: bool = True
    stale_after_s: float = 40.0
    status_per_minute: int = 120
    syncs_per_minute: int = 120
    offers_per_address_per_minute: int = 10


@dataclass(frozen=True)
class SecretKeys:
    current: bytes = field(repr=False)
    previous: bytes | None = field(default=None, repr=False)


@dataclass(frozen=True)
class Asker:
    user_key: str
    user_name: str
    group: str


@dataclass(frozen=True)
class PlateNeeds:
    material: str | None
    nozzle_diameter_mm: float | None
    nozzle_flow: str | None
    filament_id: str | None = None
    filament_profile: str | None = None


@dataclass(frozen=True)
class SlicedFile:
    slice: str
    user_key: str
    file: str
    size_bytes: int
    sha256: str
    description: str
    needs: PlateNeeds | None = None


@dataclass(frozen=True)
class Answer:
    status: int
    body: dict
    headers: dict = field(default_factory=dict)


@dataclass(frozen=True)
class SliceUse:
    live: bool
    last_ended_at: float | None


@dataclass
class ConnectorRequest:
    """One request that reached `connector_app`, as it reached it."""
    method: str
    path: str
    query: str
    headers: dict
    body: bytes
    remote_addr: str | None
    url_scheme: str | None


# The example files.

def _request_call(method, path):
    """The call answering a request the examples' README names (`POST …/cancel` names the
    end of a path), or None."""
    for call, requests in REQUESTS.items():
        for m, p in requests:
            if m == method and (p == path or (path.startswith("…") and p.endswith(path[1:]))):
                return call
    return None


def example_answers(folder=EXAMPLES):
    """{(call, file): (status, headers)} for every example file the README gives as a relay
    call's answer: a phase 5 row "The `<status>` answer to `<request>`", for each request it
    names that a call answers, unless the file is one of the front server's own reports
    (`front.*`), which no relay call answers.

    Only as-built rows are read: a row whose link leaves `folder` (an example under
    `to-be-built/`) or that names no request a call answers today (a request still to be
    built) is passed over, its file never opened."""
    answers = {}
    for line in (folder / "README.md").read_text().splitlines():
        row = re.match(r"^\| \[([\w.-]+)\]\(([^)]+)\) \| The `(\d{3})` answer to (.+) \| 5 \|$",
                       line)
        if not row:
            continue
        file, link, status, what = row.groups()
        calls = {_request_call(method, path)
                 for method, path in re.findall(r"`([A-Z]+) ([^`]+)`", what)} - {None}
        if link != file or not calls:
            continue
        body = json.loads((folder / file).read_text())
        if str(body.get("code", "")).startswith("front."):
            continue
        retry = re.search(r"`Retry-After: (\d+)`", what)
        headers = {"Retry-After": retry.group(1)} if retry else {}
        for method, path in re.findall(r"`([A-Z]+) ([^`]+)`", what):
            call = _request_call(method, path)
            if call is not None:
                answers[(call, file)] = (int(status), headers)
    return answers


def events_first():
    """The first progress report of the events example."""
    for line in (EXAMPLES / "printer-delivery-events.txt").read_text().splitlines():
        if line.startswith('data: {"job"'):
            return json.loads(line[len("data: "):])
    raise AssertionError("the events example holds no progress report")  # pragma: no cover


_ANSWERS = example_answers()

def _default(call):
    for (c, file), (status, _headers) in _ANSWERS.items():
        if c == call and status < 300:
            return file
    return None


# The relay.

class Subscription:
    def __init__(self, delivery_id, first, listener):
        self.first = first
        self.delivery_id = delivery_id
        self._listener = listener
        self._lock = threading.Lock()
        self.closed = False

    def close(self):
        with self._lock:
            self.closed = True

    def _take(self):
        """The listener while the subscription is open; None once it is closed."""
        with self._lock:
            return None if self.closed else self._listener


class Relay:
    """The stand-in for `penguin_delivery_relay.Relay`."""

    def __init__(self, store, sliced_files, clock, log, secret_keys, settings):
        for key in (secret_keys.current, secret_keys.previous):
            if key is not None and len(key) < MIN_KEY_BYTES:
                raise ValueError(f"a secret key of {len(key)} bytes; at least "
                                 f"{MIN_KEY_BYTES} are needed")
        self.made_with = dict(store=store, sliced_files=sliced_files, clock=clock, log=log,
                              secret_keys=secret_keys, settings=settings)
        self.clock = clock
        self._lock = threading.Lock()
        self.calls = []
        #: Whether `stand_down()` was called, and no `take_up()` since: a newer front server
        #: holds the buckets.
        self.stood_down = False
        self._scripts = {call: _default(call) for call in REQUESTS}
        self._scripts["connection_change"] = Answer(202, json.loads(
            (TO_BE_BUILT / "printer-connection-change-accepted.json").read_text()))
        self.uses = {}
        self.firsts = {}
        #: delivery id -> reports (None among them: the relay stopping) handed to a new
        #: subscription's listener inside `subscribe`, before it returns, as the real relay
        #: does for a report made while it subscribes.
        self.during_subscribe = {}
        #: While set, each request to `connector_app` is held, as the real relay holds an idle
        #: connector's sync, until `stop()` answers it `{"job": null, "holds": true,
        #: "stopping": true}`; `held` is set once a request is being held.
        self.hold_connector_requests = False
        self.held = threading.Event()
        self._stopped_event = threading.Event()
        self._subscriptions = []
        self.connector_answer = ("200 OK", [("Content-Type", "application/json")],
                              b'{"stand_in": "connector_app"}')
        self.connector_requests = []
        self.started = False
        self.stopped = False
        self.started_at = None
        #: Called at the start of `stop()`, for a test to see the moment.
        self.on_stop = None
        #: Called with each `ConnectorRequest` on the request's thread before it is answered,
        #: as the real relay writes a `connector` line for each telemetry report it accepts.
        self.on_connector_request = None

    # Scripting.

    def answer(self, call, file):
        assert (EXAMPLES / file).is_file(), f"{file} is not an example"
        if (call, file) not in _ANSWERS:
            raise AssertionError(f"{file} is not an answer of {call} in the contract's "
                                 "examples" if any(f == file for _c, f in _ANSWERS)
                                 else f"{file} is not an example of a relay call's answer")
        with self._lock:
            self._scripts[call] = file

    def answer_with(self, call, answer):
        """A call of TO_BE_BUILT_REQUESTS answers `answer`, an `Answer`, until scripted
        again: its examples are not yet the contract's as built."""
        assert call in TO_BE_BUILT_REQUESTS, f"{call} answers the contract's examples"
        with self._lock:
            self._scripts[call] = answer

    def fail(self, call, exception):
        if isinstance(exception, UnknownDelivery):
            assert call in NAMING_A_DELIVERY, f"{call} never raises UnknownDelivery"
        with self._lock:
            self._scripts[call] = exception

    def _run(self, call, arguments):
        with self._lock:
            self.calls.append((call, arguments))
            script = self._scripts.get(call)
        if isinstance(script, BaseException):
            raise script
        return script

    def _answer(self, call, arguments):
        file = self._run(call, arguments)
        if isinstance(file, Answer):
            return Answer(file.status, copy.deepcopy(file.body), dict(file.headers))
        status, headers = _ANSWERS[(call, file)]
        return Answer(status, json.loads((EXAMPLES / file).read_text()), dict(headers))

    # The page's calls.

    def printer(self, asker, plate=None):
        return self._answer("printer", {"asker": asker, "plate": plate})

    def pair(self, asker, code):
        # A pairing code is a secret: in no line and no answer, in each form it could be
        # written (as typed, normalised, and in the display form of two groups of four).
        normal = re.sub(r"[^0-9A-Za-z]", "", code).upper()
        for form in (code, normal, f"{normal[:4]} {normal[4:]}"):
            secret_watch.current.secret(form)
        return self._answer("pair", {"asker": asker, "code": code})

    def unpair(self, asker):
        return self._answer("unpair", {"asker": asker})

    def send(self, asker, sliced_file, print_from=None):
        return self._answer("send", {"asker": asker, "sliced_file": sliced_file,
                                     "print_from": print_from})

    def delivery(self, asker, delivery_id):
        return self._answer("delivery", {"asker": asker, "delivery_id": delivery_id})

    def cancel(self, asker, delivery_id):
        return self._answer("cancel", {"asker": asker, "delivery_id": delivery_id})

    def stop_following(self, asker, delivery_id):
        return self._answer("stop_following", {"asker": asker, "delivery_id": delivery_id})

    def mine(self, asker):
        return self._answer("mine", {"asker": asker})

    def stop_print(self, asker, print_id):
        return self._answer("stop_print", {"asker": asker, "print_id": print_id})

    def connection_change(self, asker, printer, values, change=None, entered_age_s=0):
        # An access code is a secret: in no line and no answer of the front server.
        if isinstance(values, dict) and isinstance(values.get("access_code"), str):
            secret_watch.current.secret(values["access_code"])
        return self._answer("connection_change", {
            "asker": asker, "printer": printer, "values": values, "change": change,
            "entered_age_s": entered_age_s})

    def subscribe(self, asker, delivery_id, listener):
        self._run("subscribe", {"asker": asker, "delivery_id": delivery_id,
                                "listener": listener})
        with self._lock:
            first = copy.deepcopy(self.firsts.get(delivery_id) or events_first())
            subscription = Subscription(delivery_id, first, listener)
            if first.get("state") in FINAL:
                subscription.close()
            else:
                self._subscriptions.append(subscription)
            early = list(self.during_subscribe.pop(delivery_id, ()))
        # As the real relay does: a report made between `first` and the listener's joining
        # is handed over before `subscribe` returns, and a relay already stopping gives None.
        for report in early:
            listener_now = subscription._take()
            if listener_now is None:
                break
            if report is None or report.get("state") in FINAL:
                subscription.close()
            listener_now(copy.deepcopy(report))
        return subscription

    def feed(self, delivery_id, report):
        """A new report of the delivery job (None: its record has gone) to each open
        listener, called after the stand-in's lock is released, as the contract says."""
        with self._lock:
            subscriptions = [s for s in self._subscriptions if s.delivery_id == delivery_id]
        for subscription in subscriptions:
            listener = subscription._take()
            if listener is None:
                continue
            if report is None or report.get("state") in FINAL:
                subscription.close()
            listener(copy.deepcopy(report))

    # The log.

    def write(self, component, event, fields):
        """One line through the `log` the front server supplied, as the relay writes each
        of its lines (`relay`) and each connector telemetry report it accepts (`connector`)."""
        self.made_with["log"](component, event, fields)

    # What the front server asks for itself.

    def slice_use(self, group, slice):
        self._run("slice_use", {"group": group, "slice": slice})
        with self._lock:
            return self.uses.get((group, slice), SliceUse(live=False, last_ended_at=None))

    def previous_key_connectors(self):
        self._run("previous_key_connectors", {})
        return []

    # Start, stop.

    def start(self):
        with self._lock:
            self.calls.append(("start", {}))
            self.started = True
            self.started_at = self.clock.now()

    def tick(self):
        with self._lock:
            self.calls.append(("tick", {}))

    def stand_down(self):
        with self._lock:
            self.calls.append(("stand_down", {}))
            self.stood_down = True

    def take_up(self):
        with self._lock:
            self.calls.append(("take_up", {}))
            self.stood_down = False

    def stop(self):
        if self.on_stop is not None:
            self.on_stop()
        with self._lock:
            self.calls.append(("stop", {}))
            self.stopped = True
            subscriptions, self._subscriptions = self._subscriptions, []
        self._stopped_event.set()
        for subscription in subscriptions:
            listener = subscription._take()
            if listener is not None:
                subscription.close()
                listener(None)

    # The connector's requests.

    def connector_app(self, environ, start_response):
        length = environ.get("CONTENT_LENGTH") or "0"
        body = environ["wsgi.input"].read(int(length)) if int(length) else b""
        headers = {key[5:].replace("_", "-").title(): value for key, value in environ.items()
                   if key.startswith("HTTP_")}
        for key in ("CONTENT_TYPE", "CONTENT_LENGTH"):
            if environ.get(key):
                headers[key.replace("_", "-").title()] = environ[key]
        token = headers.get("Authorization", "")
        if token.startswith("Bearer "):
            secret_watch.current.secret(token[len("Bearer "):])  # a connector's token
        request = ConnectorRequest(
            method=environ["REQUEST_METHOD"], path=environ["PATH_INFO"],
            query=environ.get("QUERY_STRING", ""), headers=headers, body=body,
            remote_addr=environ.get("REMOTE_ADDR"),
            url_scheme=environ.get("wsgi.url_scheme"))
        with self._lock:
            self.connector_requests.append(request)
            answer = self.connector_answer
            hook = self.on_connector_request
            holding = self.hold_connector_requests and not self.stopped
        if hook is not None:
            hook(request)
        if holding:
            # The real relay's held wait: answered at once when it stops.
            self.held.set()
            assert self._stopped_event.wait(BACKSTOP_S), "the held request was never answered"
            answer = ("200 OK", [("Content-Type", "application/json")],
                      b'{"job": null, "holds": true, "stopping": true}')
        if isinstance(answer, BaseException):
            raise answer
        status, answer_headers, answer_body = answer
        start_response(status, list(answer_headers))
        return [answer_body]
