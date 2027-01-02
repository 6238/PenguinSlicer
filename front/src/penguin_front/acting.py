"""Requests the front server makes for a person without their cookie, for Claude
(docs/specs/2027-01-01-claude-prints-design-details.md, "Acting for a person").

`ask` calls the front server's own application in this process with an `Acting` beside the
request, under a key of the WSGI environment that no request from the network can set: a
network request's headers arrive there as `HTTP_…`. `identity.identity_or_none` answers such a
request's identity from it, `from_wizard.check` lets it through when its endpoint is one of
`ALLOWED`, and no cookie is set on its answer. Every other rule of a page's request holds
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

#: The endpoints that may be asked so: the `/api/` requests the page makes, but signing out,
#: the Claude screen's own, Onshape's and the page's reports; and not a printer's three typed
#: values, since nothing asked through Claude reads a secret. A test holds every `/api/` route
#: to be on this list or refused.
ALLOWED = frozenset({
    "catalog_entries", "catalog_offered", "configuration_read", "configuration_write",
    "configuration_file_preview", "configuration_history", "configuration_history_entry",
    "configuration_history_file", "configurations_list", "filament_values", "me", "upload_part",
    "printer_status", "printer_connection_change", "printer_connector_pair",
    "printer_connector_rename", "printer_connector_remove", "printer_send", "printer_delivery",
    "printer_cancel", "printer_delivery_events", "printer_stop_following", "printer_mine",
    "printer_print_stop", "printer_add", "printer_update", "printer_remove",
    "printer_ask_picture", "printer_picture", "printer_warning_answer", "printers_list",
    "profiles_check", "settings_table", "submit_slice", "ask_slice", "slice_events",
    "sliced_file", "sliced_summary"})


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
