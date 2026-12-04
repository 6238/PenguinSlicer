"""Serving the printer connector's one file and its code: `GET /connector.py` and
`GET /connector/<wheel>` (README-details.md, "The printer connector's file and its code";
contracts/wizard-front-server.md, "The connector's file and its code").

Both are offered only when the front server runs a relay, and neither needs a sign-in, a
group or the wizard's mark, nor is limited: each answer is bytes held in memory. The
connector's folder (`PENGUIN_CONNECTOR_DIR`) is packed once, at start, by the relay package's
`pack_connector`, so that a change of the folder while the front server runs changes nothing
it serves; a folder that cannot be packed stops the start (`ConnectorFolderUnusable`), as a
page folder that cannot be served does.

The address written into `connector.py` is the setting `PENGUIN_BASE_URL`, never anything of
the request. It is checked again here against a strict form (`strict_address`) and written
as the inside of a JSON string, since the template's placeholder stands inside string
literals (a Python string, and the TOML string of the PEP 723 block). The file is answered
only when the setting was set and the request's `Host` names the setting's host and port
(`same_address`): the default address, `http://127.0.0.1:8600`, written into a file run on
another computer, would have it fetch its code from that computer itself. The header is
compared, never written.
"""

import ipaddress
import json
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from flask import Response, request

from .answers import target_path
from .context import context
from .errors import FrontError
from .settings import SettingError

#: Where the template of `connector.py` takes the front server's address (the plan's T4.4,
#: `ADDRESS_PLACEHOLDER`).
ADDRESS_PLACEHOLDER = "__PENGUINSLICER_ADDRESS__"
#: The answer to `GET /connector.py` when the front server was not told its own address, or
#: the request came to another: read by a person in a browser's download or in the file `uv`
#: was asked to run, so a plain sentence, not an error report. The start says it too.
NOT_TOLD = ("This PenguinSlicer has not been told its own address, so it cannot hand out the "
            "printer connector. Set PENGUIN_BASE_URL to the address this page was opened at "
            "and start it again.")
#: The strict form of the address written into the file: `http` or `https`, a host of
#: letters, digits, dots and hyphens or a bracketed IPv6 literal, an optional port, and
#: nothing else.
_STRICT = re.compile(r"(https?)://([A-Za-z0-9.-]+|\[[0-9A-Fa-f:.]+\])(?::([0-9]{1,5}))?")
#: A scheme's own port, which counts as given when an address or a `Host` names none.
_OWN_PORT = {"http": 80, "https": 443}


class ConnectorFolderUnusable(SettingError):
    """The printer connector's folder cannot be packed; the message names the folder and what
    is wrong with it."""

    def __init__(self, reason):
        super().__init__("PENGUIN_CONNECTOR_DIR", reason)


@dataclass(frozen=True)
class Served:
    """What the two requests answer, made at start."""
    script: bytes
    wheel_name: str
    wheel: bytes
    code_of: str


def strict_address(base_url):
    """`base_url` when it is of the strict form, else `SettingError` for `PENGUIN_BASE_URL`."""
    match = _STRICT.fullmatch(base_url)
    usable = match is not None
    if usable and match.group(2).startswith("["):
        try:
            ipaddress.IPv6Address(match.group(2)[1:-1])
        except ValueError:
            usable = False
    if not usable:
        raise SettingError("PENGUIN_BASE_URL", f"{base_url!r} cannot be written into the "
                           "printer connector's file: it must be http:// or https://, a host "
                           "of letters, digits, dots and hyphens or a bracketed IPv6 address, "
                           "and perhaps a port, with nothing else")
    return base_url


def pack(relay_package, settings):
    """The two answers, from the connector's folder packed by `relay_package`."""
    folder = settings.connector_dir
    address = strict_address(settings.base_url)
    try:
        files = relay_package.pack_connector(folder)
    except relay_package.ConnectorUnusable as exc:
        raise ConnectorFolderUnusable(f"the printer connector's folder {folder} cannot be "
                                      f"packed: {exc}") from None
    if ADDRESS_PLACEHOLDER not in files.script_template:
        raise ConnectorFolderUnusable(f"the printer connector's folder {folder} holds a "
                                      f"connector.py without {ADDRESS_PLACEHOLDER}")
    script = files.script_template.replace(ADDRESS_PLACEHOLDER, json.dumps(address)[1:-1])
    return Served(script=script.encode("utf-8"), wheel_name=files.wheel_name,
                  wheel=files.wheel, code_of=files.code_of)


def register(app):
    """Offer the two requests; called only with a relay."""
    app.add_url_rule("/connector.py", "connector_script", script, methods=["GET"])
    app.add_url_rule("/connector/<wheel>", "connector_wheel", wheel_file, methods=["GET"])


def _host_and_port(netloc, scheme):
    """(host in lower case, port) of an address's `netloc` or of a `Host` header, a scheme's
    own port counting as given; None when it is not of that form."""
    if netloc.startswith("["):
        end = netloc.find("]")
        host, rest = (netloc[:end + 1], netloc[end + 1:]) if end > 0 else ("", "")
    else:
        host, colon, port = netloc.partition(":")
        rest = colon + port
    if not host:
        return None
    if rest == "":
        return host.lower(), _OWN_PORT[scheme]
    if re.fullmatch(r":[0-9]{1,5}", rest):
        return host.lower(), int(rest[1:])
    return None


def same_address(base_url, host_header):
    """Whether a request whose `Host` is `host_header` came to `base_url`."""
    parts = urlsplit(base_url)
    asked = _host_and_port(host_header or "", parts.scheme)
    return asked is not None and asked == _host_and_port(parts.netloc, parts.scheme)


def _nosniff(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def script():
    ctx = context()
    settings = ctx["settings"]
    if not settings.base_url_was_set:
        reason = "address_not_set"
    elif not same_address(settings.base_url, request.environ.get("HTTP_HOST")):
        reason = "another_address"
    else:
        response = Response(ctx["connector_files"].script, 200,
                            content_type="text/x-python; charset=utf-8")
        response.headers["Content-Disposition"] = 'attachment; filename="connector.py"'
        return _nosniff(response)
    ctx["log"].write("connector_py_refused", reason=reason)
    return _nosniff(Response(NOT_TOLD, 409, content_type="text/plain; charset=utf-8"))


def wheel_file(wheel):
    served = context()["connector_files"]
    if wheel != served.wheel_name:
        raise FrontError("front.no_such_request",
                         f"{request.method} {target_path()} is not offered")
    return _nosniff(Response(served.wheel, 200, content_type="application/octet-stream"))
