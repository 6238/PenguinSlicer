"""Requests the front server makes for a person without their cookie, for Claude
(docs/specs/2027-01-01-claude-prints-design-details.md, "Acting for a person").

`ask` calls the front server's own application in this process with an `Acting` beside the
request, under a key of the WSGI environment that no request from the network can set: a
network request's headers arrive there as `HTTP_…`. `identity.identity_or_none` answers such a
request's identity from it, `from_wizard.check` lets it through when its endpoint and method are
on `ALLOWED`, and no cookie is set on its answer. Every other rule of a page's request holds
unchanged, the check of the current group among them.
"""

import contextvars
import io
from dataclasses import dataclass
from urllib.parse import unquote_to_bytes, urlsplit

from flask import has_request_context, request

from .context import EXTENSION
from .cookie import Identity

#: The environment's key. Not of the form `HTTP_…`, nor of any a web server makes.
KEY = "penguin.acting"
#: The value of `via` for everything asked through Claude.
CLAUDE = "claude"

#: The requests that may be asked so, each an endpoint and a method: those that read, and the
#: writes that slicing and printing need. Nothing asked through Claude changes a configuration, a
#: printer or a printer connector, or has a file read for such a change; nothing reads a printer's
#: three typed values. A test walks every `/api/` route and method, and fails for one that is
#: neither here nor on its own list of those refused.
ALLOWED = frozenset({
    # reading
    ("me", "GET"), ("configurations_list", "GET"), ("configuration_read", "GET"),
    ("configuration_history", "GET"), ("settings_table", "GET"), ("catalog_offered", "GET"),
    ("catalog_entries", "POST"), ("filament_values", "GET"), ("profiles_check", "POST"),
    ("printers_list", "GET"), ("printer_status", "GET"), ("printer_mine", "GET"),
    ("printer_delivery", "GET"), ("printer_delivery_events", "GET"), ("printer_picture", "GET"),
    ("ask_slice", "GET"), ("slice_events", "GET"), ("sliced_summary", "GET"),
    ("sliced_file", "GET"),
    # slicing
    ("upload_part", "POST"), ("submit_slice", "POST"),
    # printing (of a warning's answers only try_again, which printer.py holds)
    ("printer_send", "POST"), ("printer_cancel", "POST"), ("printer_stop_following", "POST"),
    ("printer_print_stop", "POST"), ("printer_ask_picture", "POST"),
    ("printer_warning_answer", "POST")})


@dataclass(frozen=True)
class Acting:
    """For whom a request is made: the person's `Identity` (no tokens, its groups from their
    Claude record), by what means, and the Claude connection's id."""

    identity: Identity
    via: str
    connection: str


def acting_now():
    """The `Acting` of the request in hand, or None."""
    return request.environ.get(KEY) if has_request_context() else None


def via_now():
    """`{"via": …}` of the request in hand, or `{}`: what a line or a record gains."""
    acting = acting_now()
    return {} if acting is None else {"via": acting.via}


def counted_as(identity):
    """What a limit counts a request of `identity` under: the user's id, and its own count,
    `claude:` before the id, while acting."""
    acting = acting_now()
    return identity.user_id if acting is None else f"{acting.via}:{identity.user_id}"


def ask(app, acting, method, path, headers=None, body=None):
    """(status, headers, body) of the front server's own answer to one request of the page's,
    made for `acting`. `path` begins `/api/` and may hold a query; `headers` is a dict; `body`
    bytes or None. The whole answer is read."""
    if not path.startswith("/api/"):
        raise ValueError(f"{path[:80]} is not a request of the page's")
    settings = app.extensions[EXTENSION]["settings"]
    target = urlsplit(settings.base_url)
    route, _mark, query = path.partition("?")
    body = body or b""
    environ = {
        "REQUEST_METHOD": method, "SCRIPT_NAME": "", "QUERY_STRING": query,
        "PATH_INFO": unquote_to_bytes(route).decode("latin-1"),
        "REQUEST_URI": path, "RAW_URI": path, "SERVER_PROTOCOL": "HTTP/1.1",
        "SERVER_NAME": target.hostname, "HTTP_HOST": target.netloc,
        "SERVER_PORT": str(target.port or (443 if target.scheme == "https" else 80)),
        "CONTENT_LENGTH": str(len(body)),
        "wsgi.version": (1, 0), "wsgi.url_scheme": target.scheme,
        "wsgi.input": io.BytesIO(body), "wsgi.errors": io.StringIO(),
        "wsgi.multithread": True, "wsgi.multiprocess": False, "wsgi.run_once": False,
        KEY: acting}
    for name, value in (headers or {}).items():
        key = name.upper().replace("-", "_")
        environ[key if key == "CONTENT_TYPE" else f"HTTP_{key}"] = str(value)
    answer = {}

    def start_response(status, sent, _exc_info=None):
        answer.update(status=int(status.split(" ", 1)[0]), headers=dict(sent))

    def whole():
        chunks = app(environ, start_response)
        try:
            return b"".join(chunks)
        finally:
            close = getattr(chunks, "close", None)
            if close is not None:
                close()

    # In a context of its own: nothing of a request this thread is answering reaches it.
    content = contextvars.Context().run(whole)
    return answer["status"], answer["headers"], content
