"""The front server's client for the slice service's HTTP interface (README-details.md, "The
slice service's requests"; contracts/slice-http-interface.md).

The front server is the slice service's only caller. A slice service that does not answer
(no connection, a connection cut, no answer within `SLICE_TIMEOUT_S`) is `SliceUnreachable`,
which a request answers `503` `front.slice_unreachable`, a quiet retry for the page. The
answer's bytes come back exactly as the slice service sent them, compressed or not, so that
what is passed to the page is passed unchanged. Every request about a part or a slice job
carries the user key in `USER_KEY_HEADER`, which only the front server's own code sets: no
header of the browser's is ever passed on.
"""

import json
import ssl
import threading
from contextlib import contextmanager
from dataclasses import dataclass

import httpx

from .errors import PassedReport
from .reduced_log import LOG_HEADER
from .requests_timing import slice_operation, untimed

#: How long the front server waits for the slice service to connect or to send the next
#: bytes of an answer before it takes the slice service as not answering (*proposed*). The
#: slice service answers every request but a progress stream at once, and repeats its latest
#: report every 15 seconds on a quiet stream, so this is a bound against a hang, far above
#: any honest answer.
SLICE_TIMEOUT_S = 30
#: The header that tells the slice service whose part or slice job a request is about.
USER_KEY_HEADER = "X-Penguin-User-Key"


_TLS = []
_TLS_LOCK = threading.Lock()


def _tls_context():
    """The one TLS context of the slice service's clients, made at first use: the system's
    certificates, verified, as httpx makes by default."""
    with _TLS_LOCK:
        if not _TLS:
            _TLS.append(ssl.create_default_context())
        return _TLS[0]


class SliceUnreachable(Exception):
    """The slice service did not answer."""


@dataclass(frozen=True)
class Raw:
    """An answer of the slice service: its status, its headers and its bytes as sent."""

    status: int
    headers: httpx.Headers
    body: bytes


class _Connections:
    """One set of open connections to the slice service (an httpx client and its pool), with
    the count of the requests using it, so that a set given up (`SliceClient._renew`) is
    closed only once the last request on it has ended: a progress stream of a slice job that
    the old slice service process is finishing is never cut by the renewal."""

    def __init__(self, client):
        self.client = client
        self.using = 0
        self.given_up = False


class SliceClient:
    """The slice service's client. Its connections are kept open and reused; an open
    connection still reaches the old slice service process after a deploy has moved the
    slice service's name to the new one (docs/specs/2026-12-05-phase-3-hosting-design.md,
    "The slice service at Railway"). So when a request's connection fails, or the slice
    service answers that it is stopping (`503` `slice.stopping`), the client gives up its
    open connections and sends the request once more on a new one, which reaches whatever
    holds the name now; only that second answer, or its failure, is the caller's. This is
    done only for a request its caller marks safe to make twice (`again=True`, a required
    argument of every request): submitting a plate (a repeat is answered with the first
    attempt's slice job), asking about a slice job, its summary and its sliced file, the
    listings, the table of settings and the gathering. The delete of a sliced file is not
    (made again, it would reach the new process, which does not know the slice job, and be
    taken for a delete done while the old process still holds its copy), nor is an upload
    passed on as it comes, which the front server does not keep."""

    #: Times each call, around it (requests_timing.Timing.out, set by the application); none
    #: by default.
    timer = None

    #: Whether a group's record is kept in full, and whether the group in use here is one: the
    #: application gives its log's word (`reduced_log.Record`).
    in_full = staticmethod(lambda group: False)
    in_full_here = staticmethod(lambda: False)

    def __init__(self, base_url, timeout_s=SLICE_TIMEOUT_S, transport=None):
        """`transport` replaces the network in a test, which then raises what a silent or
        cut-off slice service would make the network raise; every set of connections uses
        it."""
        self._base_url, self._timeout_s, self._transport = base_url, timeout_s, transport
        self._lock = threading.Lock()
        self._current = self._connections()
        #: How many times the connections were given up.
        self.renewals = 0

    def _connections(self):
        # trust_env off: the slice service's address is used as given, never through a proxy
        # or with credentials that the environment names (HTTP_PROXY, .netrc). One TLS
        # context serves every client: making one reads the system's certificates, about
        # 8 ms, which the fast suite would otherwise pay for each application it builds.
        return _Connections(httpx.Client(base_url=self._base_url, timeout=self._timeout_s,
                                         trust_env=False, transport=self._transport,
                                         verify=_tls_context()))

    def _take(self):
        with self._lock:
            self._current.using += 1
            return self._current

    def _let_go(self, connections):
        with self._lock:
            connections.using -= 1
            close = connections.given_up and connections.using == 0
        if close:
            connections.client.close()

    def _renew(self, failed):
        """Give up `failed` (the set a request just failed on), unless it was given up
        already by another request's failure: new requests take a new set; `failed` is
        closed once its last request ends."""
        with self._lock:
            if failed is not self._current:
                return
            failed.given_up = True
            self._current = self._connections()
            self.renewals += 1
            close = failed.using == 0
        if close:
            failed.client.close()

    def get_raw(self, path, *, again, headers=None):
        """`GET path`, its answer's bytes as sent, not decompressed."""
        return self.send("GET", path, again=again, headers=headers)

    def send(self, method, path, *, again, headers=None, params=None, content=None):
        """`method path` with `content` (bytes, or an iterable of byte pieces passed on as
        they come, which then needs `Content-Length` in `headers`), its answer's bytes as
        sent. Unless `headers` says otherwise the answer is asked for uncompressed. A failure
        of `content` itself (the browser's upload cut short) is raised as it is.

        `again` is the caller's choice, made at every call: whether the request may be made
        twice without harm, and so is tried once more on a new connection after a failed
        connection or a stopping answer (see the class). The connections are given up either
        way, so that the caller's own next request reaches whatever holds the name now. An
        iterable `content` cannot be sent twice and is never sent again."""
        with self._timed(method, path) as timed:
            raw = self._send(method, path, again=again, headers=headers, params=params,
                             content=content)
            timed.status = raw.status
            timed.bytes = len(raw.body) + (len(content) if isinstance(
                content, (bytes, bytearray)) else 0)
            return raw

    def _timed(self, method, path):
        return (self.timer or untimed)("call", slice_operation(method, path), method)

    def _send(self, method, path, *, again, headers=None, params=None, content=None):
        headers = {"Accept-Encoding": "identity", **log_header(self.in_full_here()), **(headers or {})}
        if not isinstance(again, bool):
            raise TypeError("again must be True or False: the caller's choice")
        again = again and (content is None or isinstance(content, (bytes, bytearray)))
        for last in (not again, True):
            connections = self._take()
            try:
                with connections.client.stream(method, path, headers=headers, params=params,
                                               content=content) as answer:
                    raw = Raw(answer.status_code, answer.headers,
                              b"".join(answer.iter_raw()))
            except httpx.TransportError as exc:
                self._renew(connections)
                if last:
                    raise SliceUnreachable(
                        f"{method} {path}: {type(exc).__name__}: {exc}") from None
                continue
            finally:
                self._let_go(connections)
            if not is_stopping(raw):
                return raw
            self._renew(connections)
            if last:
                return raw
        raise AssertionError("unreachable")  # pragma: no cover - the loop always returns

    @contextmanager
    def stream(self, path, headers=None, *, again):
        """`GET path` held open: the httpx answer, to read in pieces (a progress stream, a
        sliced file). Not answering, before the answer starts, is tried once more on a new
        connection when `again` (the caller's choice, as for `send`), then
        `SliceUnreachable`; a failure while it is read is httpx's own `TransportError`, for
        the reader."""
        headers = {"Accept-Encoding": "identity", **log_header(self.in_full_here()), **(headers or {})}
        if not isinstance(again, bool):
            raise TypeError("again must be True or False: the caller's choice")
        # Timed to its answer's start: what follows is the reader's.
        with self._timed("GET", path) as timed:
            opened = (again and self._open(path, headers, last=False)) \
                or self._open(path, headers, last=True)
            timed.status = opened[2].status_code
        connections, context, answer = opened
        try:
            yield answer
        finally:
            try:
                context.__exit__(None, None, None)
            finally:
                self._let_go(connections)

    def _open(self, path, headers, *, last):
        """`GET path` begun: (the connections, httpx's context, the answer); None when it did
        not connect, or `SliceUnreachable` when that was the `last` try."""
        connections = self._take()
        try:
            context = connections.client.stream("GET", path, headers=headers)
            return connections, context, context.__enter__()
        except httpx.TransportError as exc:
            self._let_go(connections)
            self._renew(connections)
            if last:
                raise SliceUnreachable(f"GET {path}: {type(exc).__name__}: {exc}") from None
            return None

    def close(self):
        with self._lock:
            connections = self._current
            connections.given_up = True
        connections.client.close()


def is_stopping(raw):
    """Whether an answer is the slice service's stopping answer (`503` `slice.stopping`)."""
    if raw.status != 503 or raw.headers.get("Content-Encoding") is not None:
        return False
    report = slice_report(raw.body)
    return report is not None and report["code"] == "slice.stopping"


def user_key_header(user_key):
    return {USER_KEY_HEADER: user_key}


def log_header(in_full):
    """The header that has the slice service write a request's lines whole, for an Onshape group
    whose record is kept in full (`reduced_log.Record`); without it they are reduced."""
    return {LOG_HEADER: "full"} if in_full else {}


class NotOffered(Exception):
    """The slice service answered a route of the wider catalog and profiles `404`: a slice
    service of before, which the front server takes as one that cannot answer (`503`
    `front.slice_unreachable`, nothing written)."""


def ask_json(client, method, path, body=None):
    """`method path` (with `body`, an object sent as JSON) to the slice service, safe to make
    twice: each route of the wider catalog and profiles reads and starts nothing. Gives the
    raw answer of a `200`; `SliceUnreachable` when the slice service does not answer (or
    answers `503`, stopping),
    `NotOffered` for its `404`; any other answer is a failure inside the front server (the
    front server's own request, of the contract's form, was refused)."""
    content = None if body is None else json.dumps(body).encode()
    headers = None if body is None else {"Content-Type": "application/json"}
    raw = client.send(method, path, again=True, content=content, headers=headers)
    if raw.status == 404:
        raise NotOffered(f"{method} {path}: the slice service answered 404")
    if raw.status == 503:
        # Stopping, as at a deploy, after the client's own second try: not answering now.
        raise SliceUnreachable(f"{method} {path}: the slice service answered 503")
    if raw.status != 200 or json_object(raw.body) is None:
        raise RuntimeError(f"{method} {path}: the slice service answered {raw.status}: "
                           f"{raw.body[:200]!r}")
    return raw


def settings_table_2(client):
    """The table of settings in format 2 (`GET /settings-table?format=2`), as an object. A
    slice service of before serves format 1 whatever it is asked: `NotOffered` too."""
    table = json_object(ask_json(client, "GET", "/settings-table?format=2").body)
    if table.get("format") != 2:
        raise NotOffered("GET /settings-table?format=2: the slice service answered format "
                         f"{table.get('format')!r}")
    return table


def catalog_entries(client, body):
    """`POST /catalog/entries` with `body`, its answer as an object."""
    return json_object(ask_json(client, "POST", "/catalog/entries", body).body)


def profiles_check(client, body):
    """`POST /profiles/check` with `body`: its raw `200` answer, `{"problems": [...]}`."""
    return ask_json(client, "POST", "/profiles/check", body)


def json_object(body):
    """`body` read as one JSON object, or None when it is not one."""
    try:
        value = json.loads(body)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def slice_report(body):
    """The slice service's error report in `body`, or None."""
    report = json_object(body)
    if report is not None and isinstance(report.get("code"), str) \
            and report["code"].startswith("slice."):
        return report
    return None


def refusal(raw, what):
    """What a failure answer of the slice service becomes for the page: its own error report,
    passed byte for byte with its status (`PassedReport`); or, for `slice.no_user_key` (a
    fault of the front server's) and for an answer that is not the slice service's report, a
    failure inside the front server, answered `500` `front.unexpected`."""
    report = slice_report(raw.body) if raw.headers.get("Content-Encoding") is None else None
    if report is None:
        return RuntimeError(f"{what}: the slice service answered {raw.status} with neither "
                            f"its answer nor its own error report: {raw.body[:200]!r}")
    if report["code"] == "slice.no_user_key":
        return RuntimeError(f"{what}: the slice service answered slice.no_user_key: the "
                            "front server sent no user key")
    return PassedReport(raw.status, raw.body, report)
