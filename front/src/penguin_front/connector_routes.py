"""Routing the connector's requests to the relay, from phase 5 (README-details.md, "Running the
relay, from phase 5"; contracts/relay-caller.md, "The connector's requests").

A request whose path begins `/printer/` goes to the relay's WSGI application,
`relay.connector_app`, before the front server's own application sees it: its method, path,
query, headers and body unchanged, and none of the rules of a page's request (no sign-in,
current group, wizard's mark, origin check or limit of the front server's own but one: the web
server's bound on any request's body, refused from 7,864,321 bytes by
`server.large_body_refusal` before the relay sees the request, far above the relay's own
65,536). Its answer is
sent back unchanged but for the two headers every answer of the front server carries,
`X-PenguinSlicer-Version` and `Cache-Control: no-store`, which replace any of the relay's of
those names, and a third, `X-PenguinSlicer-Connector`, while the front server serves the
printer connector as one executable: the program it serves for each system, by which a
connector that runs learns that a newer one is there.

The path must begin `/printer/` as sent (the request's target, still percent-encoded, as the
rules for every request read it), so that a target such as `//printer/x` (whose leading
slashes waitress drops) or `/printer%2Fx` (which it decodes into a slash) is the front
server's to refuse, never the relay's to serve; a path that begins so as sent begins so as
decoded too.

The front server sets `REMOTE_ADDR` to the client's address as it reckons it and
`wsgi.url_scheme` to the scheme the client used. On one machine those are the socket's
address and plain HTTP, as the web server gives them; a header the client sends claiming
another (`X-Forwarded-For`) is passed on as a header and never believed. Hosted, behind
Railway's edge, the address is the edge's `X-Real-IP` (never `CF-Connecting-IP`) and the
scheme `https`, reckoned in `client_of` alone.

An exception escaping `connector_app` before it began its answer is answered `500`
`front.unexpected`, with its trace in the log under an incident id, as any fault of the front
server's; the relay answers its own faults itself, so this is a backstop. One after it began
its answer is raised to the web server, which ends the connection.
"""

import ipaddress
import json
import re
import secrets
import traceback

from .answers import target_path_of
from .errors import error_report

#: The start of every path the relay serves.
PREFIX = "/printer/"
#: The start of a connector's download of a sliced file; the rest of its path is a secret.
DOWNLOAD_PREFIX = "/printer/download/"
#: The start of an address for one of Claude's files (claude_files.py); the rest is a secret too.
CLAUDE_FILES_PREFIX = "/claude/files/"
#: The headers the front server puts on every answer, the relay's own of these names
#: replaced.
OWN_HEADERS = ("X-PenguinSlicer-Version", "Cache-Control", "X-PenguinSlicer-Connector")


def own_headers(version, connector):
    """Those headers for the front server's `version`; `connector` is the connector version it
    serves, or None."""
    headers = [("X-PenguinSlicer-Version", version), ("Cache-Control", "no-store")]
    if connector is not None:
        served = ", ".join(f"{system}={program.code} {program.built}"
                           for system, program in sorted(connector.programs.items()))
        headers.append(("X-PenguinSlicer-Connector", served))
    return headers


def is_connector_request(environ):
    """Whether the request is the relay's: its path, as sent, begins `/printer/`."""
    return target_path_of(environ).startswith(PREFIX)


def logged_path(environ):
    """The path a line of the front server's may hold: cut to 200 characters, and for a
    connector's download or the address of one of Claude's files, the route alone, since what
    follows it is a secret, which no line holds (contracts/relay-caller.md). Such a path is known
    by the target as sent and by the decoded `PATH_INFO` the relay routes on (which both waitress
    and the test client decode from the target, `%2F` included), each with its runs of slashes
    made one, so that no spelling of the route (`/printer/%64ownload/`, `/printer/download%2F`,
    `/printer//download/`) brings its secret into a line. The web server's refusal of a large
    body, which has no environment, passes its decoded path as `PATH_INFO`."""
    path = target_path_of(environ)
    spellings = (path, environ.get("PATH_INFO", ""))
    for prefix in (DOWNLOAD_PREFIX, CLAUDE_FILES_PREFIX):
        if any(re.sub("/+", "/", spelling).startswith(prefix) for spelling in spellings):
            return prefix + "…"
    return path[:200]


def client_of(environ, settings):
    """(the client's address, the scheme it used), as the front server reckons them.

    The address: behind Railway's edge (`PENGUIN_BEHIND_RAILWAY_EDGE`), the address Railway's
    edge writes in `X-Real-IP`, when that is an IP address; otherwise, and on one machine, the
    connection's own (behind the edge, a Railway address). Seen on Sat 2026-12-05
    (docs/orchestration/phase-3/trials/railway.md, C and D): Railway's edge sets `X-Real-IP`
    itself, on the path through Cloudflare (to the true client's address, not Cloudflare's)
    and on the path straight to the edge, and drops a client's own. `CF-Connecting-IP` is never
    read: Railway serves the public name straight from its edge too, without Cloudflare, and a
    forged `CF-Connecting-IP` reached the container unchanged on that path.

    The scheme: `https` when the front server is hosted (`PENGUIN_BASE_URL` https), whose
    clients reach it only over HTTPS (Railway's edge ends the TLS), or when the web server
    says so; otherwise `http`."""
    address = environ.get("REMOTE_ADDR")
    if settings.behind_railway_edge:
        try:
            address = str(ipaddress.ip_address(environ.get("HTTP_X_REAL_IP", "").strip()))
        except ValueError:
            pass
    hosted = settings.base_url.startswith("https://")
    scheme = "https" if hosted or environ.get("wsgi.url_scheme") == "https" else "http"
    return address, scheme


def routing(front_app, ctx):
    """The front server's WSGI application, with the relay's paths routed to the relay."""

    def application(environ, start_response):
        relay = ctx["relay"]
        if relay is None or not is_connector_request(environ):
            return front_app(environ, start_response)
        own = own_headers(ctx["version"], ctx["connector_versions"].offered)
        return _to_relay(relay, environ, start_response, own, ctx["log"], ctx["settings"])

    return application


def _to_relay(relay, environ, start_response, own, log, settings):
    address, scheme = client_of(environ, settings)
    environ = dict(environ, REMOTE_ADDR=address)
    environ["wsgi.url_scheme"] = scheme
    began = []

    def start(status, headers, exc_info=None):
        began.append(True)
        kept = [(name, value) for name, value in headers
                if name.lower() not in {h.lower() for h in OWN_HEADERS}]
        kept += own
        if exc_info is not None:
            return start_response(status, kept, exc_info)
        return start_response(status, kept)

    try:
        return relay.connector_app(environ, start)
    except Exception as exc:
        if began:
            raise
        incident = secrets.token_hex(6)
        log.write("error", code="front.unexpected", status=500,
                  method=environ.get("REQUEST_METHOD"), path=logged_path(environ),
                  incident=incident, trace="".join(traceback.format_exception(exc)))
        body = json.dumps(error_report(
            "front.unexpected", f"unexpected failure, incident {incident}; its trace is in "
                                "the server log")).encode()
        start_response("500 Internal Server Error",
                       [("Content-Type", "application/json"),
                        ("Content-Length", str(len(body))), *own])
        return [body]
