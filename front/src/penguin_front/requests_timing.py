"""The timing of requests: the slow-request and summary lines for Sentry (the Sentry design's
details, "Slow requests"). Registered on the application by `app.create_app`; it adds its
loops to `ctx["loops"]` and its calls at the drain's end to `ctx["at_drain_end"]` from
`register`, never by editing `app.py` or `server.py`.

**What is timed.** Every request of the page's, from the first byte the WSGI application sees
to the answer's last byte handed to the web server (the close of its body), or for a progress
stream to its first report written (`front`); every request of the printer connector's, the
same, through the relay's own WSGI application, which `register` wraps (`connector`); and each
call out, around the call (`out`), which the slice service's client, the R2 bucket and the
client for Onshape make through their `timer`.

**The request types**, `PENGUIN_SENTRY_SLOW_S` naming each one's threshold: `entry` (the
page's first load and the sign-in trip), `transfer` (a part's upload, a sliced file served),
`stream_first`, `page` (every other request of the page's), `connector`, `connector_fetch` (the
connector's fetch of a sliced file), `call` (the slice service, R2 records), `store` (a file
written to R2: a sliced file or a log file) and `onshape`. The health routes, the
connector's held sync and the page's fetch of a camera picture, held while it is being taken,
are not timed at all.

**A slow-request line** (`slow_request`): `direction` (`in` or `out`), `type`, `route` (a
route's template, never the path: Flask's for the page's, a fixed table for the connector's,
`<service>:<operation>` for a call out; a request no route matched is named by its method and
the first segment of its path when that is one of `FIXED_PREFIXES`, else `other`), `method`,
`status` (None for a call that had no answer), `duration_s`, `bytes` (in and out),
`in_flight`, `threads_in_use`, and `user_key` when signed in; never a query string or a host.
A request without a signed-in user writes none, but for the entry type and the connector's
(whose token was not refused, `401` or `403`); every request is counted in the summary.

**The summary line** (`request_summary`), from the background round every `SUMMARY_S`
(`PENGUIN_SENTRY_SUMMARY_S`) and once more at the drain's end, for each type with at least one
request in the interval: `count`, the fixed buckets, `p50_s`, `p90_s`, `max_s` (nearest rank),
`status_5xx`, `status_4xx`, `threads_max`. A summary of the page's requests whose `p90_s`
passes `SLOW_P90_ALERT_S` with at least `SLOW_P90_MIN_COUNT` requests writes the early warning
`requests-slow`, once while it stands.
"""

import math
import re
import threading
from contextlib import nullcontext

from flask import g, request

from .context import EXTENSION
from .every import Every

#: The summary's buckets: each request in the first whose bound it does not pass.
BUCKETS = ((0.1, "b_0_1"), (0.25, "b_0_25"), (0.5, "b_0_5"), (1, "b_1"), (2, "b_2"),
           (5, "b_5"), (10, "b_10"), (30, "b_30"), (math.inf, "b_inf"))
#: The page's requests are running slow past this 90th percentile, over this many requests.
SLOW_P90_ALERT_S = 5.0
SLOW_P90_MIN_COUNT = 10
#: The first segments of a path a request no route matched may be named by.
FIXED_PREFIXES = ("api", "app", "assets", "printer", "signin", "guides", "docs", "open", "connector",
                  "health")
#: The requests not timed at all.
UNTIMED = {("GET", "/health"), ("GET", "/health/joints"),
           ("GET", "/api/printer/printers/<printer>/pictures/<picture>")}
_FRONT_TYPES = {
    ("GET", "/"): "entry", ("GET", "/app"): "entry", ("GET", "/signin"): "entry", ("GET", "/signin/callback"): "entry",
    ("POST", "/api/parts"): "transfer", ("GET", "/api/slices/<slice>/file"): "transfer",
    ("GET", "/api/slices/<slice>/events"): "stream_first",
    ("GET", "/api/printer/deliveries/<delivery>/events"): "stream_first"}
#: The connector's routes (the relay's), as templates, with the held sync left out.
_CONNECTOR_ROUTES = (
    (re.compile(r"/printer/connector/(pair|telemetry|ping|debug|picture)"), None),
    (re.compile(r"/printer/connector/jobs/[^/]+/(ack|start)"), "/printer/connector/jobs/<job_id>/"),
    (re.compile(r"/printer/download/[^/]+/[^/]+"), "/printer/download/<delivery_id>/<download>"))
_SYNC = "/printer/connector/sync"
#: The operations of the slice service's client, by method and path.
_SLICE_OPERATIONS = (
    ("POST", re.compile(r"/slices"), "submit"), ("GET", re.compile(r"/slices"), "list"),
    ("GET", re.compile(r"/slices/[^/]+"), "ask"),
    ("GET", re.compile(r"/slices/[^/]+/events"), "events"),
    ("GET", re.compile(r"/slices/[^/]+/summary"), "summary"),
    ("GET", re.compile(r"/slices/[^/]+/file"), "file"),
    ("DELETE", re.compile(r"/slices/[^/]+/file"), "delete_file"),
    ("GET", re.compile(r"/log"), "log"), ("POST", re.compile(r"/parts"), "upload_part"),
    ("GET", re.compile(r"/settings-table"), "settings_table"))


def front_type(method, route):
    """The type of a request of the page's by its route's template; None for one not timed."""
    if (method, route) in UNTIMED:
        return None
    return _FRONT_TYPES.get((method, route), "page")


def connector_type(method, path):
    """(the type, the route's template) of a request of the connector's; the type None for the
    held sync, which is not timed."""
    if path == _SYNC:
        return None, _SYNC
    for pattern, template in _CONNECTOR_ROUTES:
        found = pattern.fullmatch(path)
        if found:
            route = path if template is None else (
                template + found.group(1) if template.endswith("/") else template)
            kind = "connector_fetch" if path.startswith("/printer/download/") else "connector"
            return kind, route
    return "connector", unmatched_route(method, path)


def unmatched_route(method, path):
    """A request no route matched: its method and the first segment of its path when that is
    a fixed prefix, else `other`."""
    first = path.lstrip("/").split("/", 1)[0]
    return f"{method} /{first}" if first in FIXED_PREFIXES else "other"


def slice_operation(method, path):
    """A call to the slice service as `slice:<operation>`."""
    for wanted, pattern, name in _SLICE_OPERATIONS:
        if method == wanted and pattern.fullmatch(path):
            return f"slice:{name}"
    return "slice:other"


def untimed(_kind, _route, _method):
    """A client's timer when none is given: times nothing."""
    return nullcontext(_Noted())


class _Noted:
    status = None
    bytes = None


class Timing:
    def __init__(self, *, clock, log, slow_s, busy=lambda: 0):
        self._clock = clock
        self._log = log
        self.slow_s = dict(slow_s)
        #: Threads busy beside the requests: the followings' (load.py counts them the same).
        self._busy = busy
        self._lock = threading.Lock()
        self._in_flight = 0
        #: Each type's interval so far: durations, statuses, the most threads in use.
        self._interval = {}
        self._slow_standing = False

    # What a request or a call ends with.

    def _threads(self):
        return self._in_flight + self._busy()

    def note(self, *, direction, kind, route, method, status, duration_s, size,
             user_key=None, lined=True):
        """One request or call ended: counted for the summary, and a slow-request line when
        it passed its type's threshold and `lined`."""
        duration_s = round(duration_s, 3)
        with self._lock:
            in_flight, threads = self._in_flight, self._threads()
            kept = self._interval.setdefault(kind, {"durations": [], "5xx": 0, "4xx": 0,
                                                    "threads_max": 0})
            kept["durations"].append(duration_s)
            if isinstance(status, int) and status >= 500:
                kept["5xx"] += 1
            elif isinstance(status, int) and status >= 400:
                kept["4xx"] += 1
            kept["threads_max"] = max(kept["threads_max"], threads)
        if not lined or duration_s <= self.slow_s.get(kind, math.inf):
            return
        line = {"direction": direction, "type": kind, "route": route, "method": method,
                "status": status, "duration_s": duration_s, "bytes": size,
                "in_flight": in_flight, "threads_in_use": threads}
        if user_key is not None:
            line["user_key"] = user_key
        self._log.write("slow_request", **line)

    # Requests in.

    def front(self, app):
        """The page's requests, timed; the route's template and the user are noted in the
        environment by the application (`register`'s teardown)."""
        def classify(environ, _status):
            noted = environ.get("penguin.timing") or {}
            method, route = environ.get("REQUEST_METHOD"), noted.get("route")
            kind = front_type(method, route) if route is not None else "page"
            user_key = noted.get("user_key")
            return (kind, route if route is not None else
                    unmatched_route(method, environ.get("PATH_INFO", "")),
                    user_key, user_key is not None or kind == "entry")
        return self._wsgi(app, classify)

    def connector(self, app):
        """The connector's requests to the relay, timed."""
        def classify(environ, status):
            kind, route = connector_type(environ.get("REQUEST_METHOD"),
                                         environ.get("PATH_INFO", ""))
            return kind, route, None, status not in (401, 403)
        return self._wsgi(app, classify)

    def _wsgi(self, app, classify):
        def timed(environ, start_response):
            started = self._clock.now()
            statuses = []

            def start(status, headers, exc_info=None):
                statuses.append(int(status.split(" ", 1)[0]))
                if exc_info is not None:
                    return start_response(status, headers, exc_info)
                return start_response(status, headers)

            with self._lock:
                self._in_flight += 1
            try:
                body = app(environ, start)
            except BaseException:
                with self._lock:
                    self._in_flight -= 1
                raise
            return _TimedBody(body, self, environ, started, statuses, classify)
        return timed

    def _ended(self, environ, started, first_at, statuses, sent, classify):
        status = statuses[0] if statuses else None
        try:
            kind, route, user_key, lined = classify(environ, status)
            if kind is not None:
                length = environ.get("CONTENT_LENGTH") or ""
                ended = first_at if kind == "stream_first" and first_at is not None \
                    else self._clock.now()
                self.note(direction="in", kind=kind, route=route,
                          method=environ.get("REQUEST_METHOD"), status=status,
                          duration_s=ended - started,
                          size=sent + (int(length) if str(length).isdigit() else 0),
                          user_key=user_key, lined=lined)
        finally:
            with self._lock:
                self._in_flight -= 1

    # Calls out.

    def out(self, kind, route, method):
        """A call out, timed around the `with` block; the block sets `.status` (and
        `.bytes`) on what it is given, and a call that raises is noted with no status."""
        return _Call(self, kind, route, method)

    # The summary.

    def summarise(self):
        """A `request_summary` line for each type with requests since the last, from the
        background round; `requests-slow` for the page's when they run slow."""
        with self._lock:
            interval, self._interval = self._interval, {}
        for kind in self.slow_s:
            kept = interval.get(kind)
            if not kept:
                continue
            durations = sorted(kept["durations"])
            buckets = dict.fromkeys((name for _bound, name in BUCKETS), 0)
            for duration in durations:
                buckets[next(name for bound, name in BUCKETS if duration <= bound)] += 1
            p90 = _rank(durations, 0.9)
            self._log.write("request_summary", type=kind, count=len(durations), **buckets,
                            p50_s=_rank(durations, 0.5), p90_s=p90, max_s=durations[-1],
                            status_5xx=kept["5xx"], status_4xx=kept["4xx"],
                            threads_max=kept["threads_max"])
            if kind == "page":
                self._page_summary(p90, len(durations))

    def _page_summary(self, p90, count):
        slow = p90 > SLOW_P90_ALERT_S and count >= SLOW_P90_MIN_COUNT
        if slow and not self._slow_standing:
            self._log.write("early_warning", warning="requests-slow", subject="page",
                            share=round(p90 / SLOW_P90_ALERT_S, 3), limit=SLOW_P90_ALERT_S,
                            p90_s=p90, count=count)
        self._slow_standing = slow


def _rank(durations, share):
    """The nearest-rank percentile of sorted `durations`."""
    return durations[max(0, math.ceil(share * len(durations)) - 1)]


class _TimedBody:
    """An answer's body, noting its first piece and the bytes passed, and its end at close."""

    def __init__(self, body, timing, environ, started, statuses, classify):
        self._body = body
        self._timing = timing
        self._environ = environ
        self._started = started
        self._statuses = statuses
        self._classify = classify
        self._first_at = None
        self._sent = 0
        self._closed = False

    def __iter__(self):
        for piece in self._body:
            if piece and self._first_at is None:
                self._first_at = self._timing._clock.now()
            self._sent += len(piece)
            yield piece

    def close(self):
        if self._closed:
            return
        self._closed = True
        try:
            close = getattr(self._body, "close", None)
            if close is not None:
                close()
        finally:
            self._timing._ended(self._environ, self._started, self._first_at, self._statuses,
                                self._sent, self._classify)


class _Call:
    def __init__(self, timing, kind, route, method):
        self._timing = timing
        self._kind = kind
        self._route = route
        self._method = method
        self.status = None
        self.bytes = None

    def __enter__(self):
        self._started = self._timing._clock.now()
        return self

    def __exit__(self, *_exc):
        self._timing.note(direction="out", kind=self._kind, route=self._route,
                          method=self._method, status=self.status,
                          duration_s=self._timing._clock.now() - self._started,
                          size=self.bytes)
        return False


def _note_request(_exception=None):
    """At the end of each request of the page's: its route's template and its user, for the
    timing of the request, which ends only once its body is closed."""
    rule = request.url_rule
    who = g.get("penguin_identity")
    request.environ["penguin.timing"] = {
        "route": rule.rule if rule is not None else None,
        "user_key": getattr(who, "user_id", None)}


def register(app):
    ctx = app.extensions[EXTENSION]
    settings = ctx["settings"]
    timing = Timing(clock=ctx["clock"], log=ctx["log"], slow_s=settings.sentry_slow_s,
                    busy=lambda: len(ctx["follower"].followed()))
    ctx["requests_timing"] = timing
    app.teardown_request(_note_request)
    app.wsgi_app = timing.front(app.wsgi_app)
    relay = ctx.get("relay")
    if relay is not None:
        # The connector's requests reach the relay's own application before the page's rules
        # (connector_routes.routing, which reads `relay.connector_app` at each request).
        relay.connector_app = timing.connector(relay.connector_app)
    for client in (ctx["slice"], ctx["state_bucket"], getattr(ctx["log"], "bucket", None),
                   ctx.get("onshape")):
        if client is not None and hasattr(client, "timer"):
            client.timer = timing.out
    ctx["loops"].append(Every(ctx["clock"], settings.sentry_summary_s, timing.summarise,
                              ctx["log"], "request_summary"))
    ctx["at_drain_end"].append(timing.summarise)
