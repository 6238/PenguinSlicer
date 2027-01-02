"""Serving the printer connector's one file and its code: `GET /connector.py` and
`GET /connector/<wheel>` (README-details.md, "The printer connector's file and its code";
contracts/wizard-front-server.md, "The connector's file and its code").

Both are offered only when the front server runs a relay, and neither needs a sign-in, a
group or the wizard's mark, nor is limited: each answer is bytes held in memory. The
connector's folder (`PENGUIN_CONNECTOR_DIR`) is packed once, at start, by the relay package's
`pack_connector`, so that a change of the folder while the front server runs changes nothing
it serves; a folder that cannot be packed stops the start (`ConnectorFolderUnusable`), as a
page folder that cannot be served does.

The address written into `connector.py` is filled in per request, in one of two ways:

- Hosted (`PENGUIN_BASE_URL` begins `https://`, as identity.py and pages.py read it): the
  setting itself, never anything of the request, whatever its `Host` says. A hosted front
  server serves everything over HTTPS, so no `http` address is ever written.
- Not hosted: the address the request came to, its scheme and its `Host`. Anything that
  reaches a front server run on one machine is on a trusted network, and a home network's
  addresses change too often for one fixed address.

Either is held to a strict form (`strict_address`, `_usable`) and written as the inside of a
JSON string, since the template's placeholder stands inside string literals (a Python
string, and the TOML string of the PEP 723 block). Not hosted, a `Host` that is missing or
not of the strict form is refused with `HOST_NOT_USABLE`, and its line never holds the
header.
"""

import ipaddress
import json
import re
from dataclasses import dataclass

from flask import Response, request

from . import connector_signing, connector_versions
from .answers import target_path
from .context import context
from .errors import FrontError
from .settings import SettingError

#: Where the template of `connector.py` takes the front server's address (the plan's T4.4,
#: `ADDRESS_PLACEHOLDER`).
ADDRESS_PLACEHOLDER = "__PENGUINSLICER_ADDRESS__"
#: The answer to `GET /connector.py` when the request's `Host` is missing or cannot be
#: written into the file: read by a person in a browser's download or in the file `uv` was
#: asked to run, so a plain sentence, not an error report.
HOST_NOT_USABLE = ("This request did not name the address it was sent to in a form that can "
                   "be written into the printer connector, so the file was not handed out. "
                   "Download it again from this PenguinSlicer's address, a name or numbers "
                   "with perhaps a port, such as http://192.168.1.20:8600.")
#: The strict form of the address written into the file: `http` or `https`, a host of
#: letters, digits, dots and hyphens or a bracketed IPv6 literal, an optional port, and
#: nothing else.
_STRICT = re.compile(r"(https?)://([A-Za-z0-9.-]+|\[[0-9A-Fa-f:.]+\])(?::([0-9]{1,5}))?")


class ConnectorFolderUnusable(SettingError):
    """The printer connector's folder cannot be packed; the message names the folder and what
    is wrong with it."""

    def __init__(self, reason):
        super().__init__("PENGUIN_CONNECTOR_DIR", reason)


@dataclass(frozen=True)
class Served:
    """What the two requests answer, packed at start: `connector.py`'s template, filled in
    per request, and the wheel; with the code id and build time of the code packed, which
    the start line names."""
    template: str
    wheel_name: str
    wheel: bytes
    code_of: str
    build_time: str | None
    #: The `module:function` pairs and the class names the connector's package defines, read
    #: with `ast` at the packing: the frames and classes of its telemetry kept for Sentry
    #: (sentry.Sender.connector_frames).
    known_functions: frozenset = frozenset()
    known_classes: frozenset = frozenset()
    #: The printer connector as one executable: the connector version offered, and the one that waits.
    versions: connector_signing.Versions | None = None

    @property
    def version(self):
        """The connector version offered now; None when there is none."""
        return None if self.versions is None else self.versions.offered


def _usable(address):
    """Whether `address` is of the strict form, its IPv6 literal real and its port at most
    65535."""
    match = _STRICT.fullmatch(address)
    if match is None:
        return False
    if match.group(2).startswith("["):
        try:
            ipaddress.IPv6Address(match.group(2)[1:-1])
        except ValueError:
            return False
    return match.group(3) is None or int(match.group(3)) <= 65535


def strict_address(base_url):
    """`base_url` when it is of the strict form, else `SettingError` for `PENGUIN_BASE_URL`."""
    if not _usable(base_url):
        raise SettingError("PENGUIN_BASE_URL", f"{base_url!r} cannot be written into the "
                           "printer connector's file: it must be http:// or https://, a host "
                           "of letters, digits, dots and hyphens or a bracketed IPv6 address, "
                           "and perhaps a port, with nothing else")
    return base_url


def pack(relay_package, settings, *, bucket, log):
    """The two answers, from the connector's folder packed by `relay_package`, and the connector
    versions, whose signature may be in the state bucket `bucket`."""
    folder = settings.connector_dir
    strict_address(settings.base_url)
    try:
        files = relay_package.pack_connector(folder)
    except relay_package.ConnectorUnusable as exc:
        raise ConnectorFolderUnusable(f"the printer connector's folder {folder} cannot be "
                                      f"packed: {exc}") from None
    if ADDRESS_PLACEHOLDER not in files.script_template:
        raise ConnectorFolderUnusable(f"the printer connector's folder {folder} holds a "
                                      f"connector.py without {ADDRESS_PLACEHOLDER}")
    from .sentry import connector_names

    functions, classes = connector_names(folder)
    keys = connector_signing.read_keys(settings.connector_keys_file)
    folder = settings.connector_version_dir
    offered = connector_versions.load(folder, keys)
    waiting, waited = (_unsigned(folder / name, keys, log)
                       for name in (connector_versions.WAITING, connector_versions.WAITED))
    for version in filter(None, (offered, waiting, waited)):
        functions, classes = functions | version.known_functions, classes | version.known_classes
    versions = connector_signing.Versions(offered, waiting, waited, keys=keys, bucket=bucket, log=log)
    versions.look()
    return Served(template=files.script_template, wheel_name=files.wheel_name,
                  wheel=files.wheel, code_of=files.code_of, build_time=files.build_time,
                  known_functions=functions, known_classes=classes, versions=versions)


def _unsigned(folder, keys, log):
    """The connector version in `folder` that is not offered yet; None for none, or for one that cannot
    be used: what is offered already is served whatever lies there."""
    if not folder.is_dir():
        return None
    try:
        return connector_versions.load(folder, keys)
    except SettingError as exc:
        log.write("connector_version_not_read", detail=str(exc))
        return None


def register(app):
    """Offer the two requests, and the connector version's; called only with a relay."""
    app.add_url_rule("/connector.py", "connector_script", script, methods=["GET"])
    app.add_url_rule("/connector/<wheel>", "connector_wheel", wheel_file, methods=["GET"])
    connector_versions.register(app)


def _nosniff(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def address_to_write(base_url, scheme, host_header):
    """The address to write into `connector.py`: hosted (`base_url` begins `https://`),
    `base_url` itself, whatever the request; else the request's `scheme` and `host_header`,
    or None when the header is missing or that address is not of the strict form."""
    if base_url.startswith("https://"):
        return base_url
    if not host_header:
        return None
    address = f"{scheme}://{host_header}"
    return address if _usable(address) else None


def script():
    ctx = context()
    address = address_to_write(ctx["settings"].base_url, request.scheme,
                               request.environ.get("HTTP_HOST"))
    if address is None:
        ctx["log"].write("connector_py_refused", reason="host_not_usable")
        return _nosniff(Response(HOST_NOT_USABLE, 400,
                                 content_type="text/plain; charset=utf-8"))
    text = ctx["connector_files"].template.replace(ADDRESS_PLACEHOLDER,
                                                   json.dumps(address)[1:-1])
    response = Response(text.encode("utf-8"), 200, content_type="text/x-python; charset=utf-8")
    response.headers["Content-Disposition"] = 'attachment; filename="connector.py"'
    return _nosniff(response)


def wheel_file(wheel):
    served = context()["connector_files"]
    if wheel != served.wheel_name:
        raise FrontError("front.no_such_request",
                         f"{request.method} {target_path()} is not offered")
    return _nosniff(Response(served.wheel, 200, content_type="application/octet-stream"))
