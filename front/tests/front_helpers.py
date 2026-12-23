"""Helpers the tests of the front server's requests share: a log that keeps its lines, a
wizard's built folder made by the test, and the application built on fresh folders.

Nothing here reads the real clock or sleeps."""

import socket
import threading
from pathlib import Path

import secret_watch
from penguin_front.app import create_app
from penguin_front.settings import Settings

VERSION = "20261127T221405Z-1a2b3c4"
#: A cookie key only the tests use; never a real one.
#: A cookie key only the tests use, of the form the setup command makes (64 hexadecimal
#: digits), which the front server holds every cookie key to.
KEY = "7f3a" * 16
#: A relay secret key only the tests use (64 hexadecimal digits); never a real one.
RELAY_KEY = "5a" * 32
#: An Onshape app's credentials only the tests use; never a real one.
#: The id is of the real one's form, ending in `=`, which every sign-in against the stand-in
#: (which compares it at the approval page and in HTTP Basic) carries through intact.
ONSHAPE_MADE_UP = {"PENGUIN_ONSHAPE_CLIENT_ID": "TESTCLIENTIDNOTAREALONE00000000000000AB=",
                   "PENGUIN_ONSHAPE_CLIENT_SECRET": "test-client-secret-not-a-real-one"}
#: The placeholder the wizard's build leaves in its page (contracts/wizard-front-server.md,
#: "The wizard's built files").
PLACEHOLDER = '<meta name="penguinslicer-version" content="__PENGUINSLICER_VERSION__">'
#: The assets of the built folder the tests make, by name, with their bytes.
ASSETS = {
    "panel.3f9a1c2b7e04.js": b"console.log('the wizard');\n",
    "panel.0a1b2c3d4e5f.css": b"body { margin: 0; }\n",
    "plex-sans.9f8e7d6c5b4a.woff2": bytes(range(256)),
}


class Lines:
    """A stand-in for the log: every line written, in order."""

    def __init__(self):
        self.lines = []
        self._written = threading.Condition()

    def write(self, event, **fields):
        self._keep({"event": event, **fields})

    def write_as(self, component, event, printed=True, /, **fields):
        """A line written for another component, as for the page's reports; `printed`
        false (a printer message) is kept as any other."""
        self._keep({"event": event, "component": component, **fields})

    def _keep(self, line):
        secret_watch.current.text("a test's log", line)
        with self._written:
            self.lines.append(line)
            self._written.notify_all()

    def events(self, event):
        return [line for line in self.lines if line["event"] == event]

    def wait_for(self, event, timeout_s=30):
        """Block until a line of `event` is written (a line written by another thread); the
        time-out is a hang guard only."""
        with self._written:
            if not self._written.wait_for(lambda: self.events(event), timeout_s):
                raise AssertionError(f"no {event} line written")


def make_dist(folder, *, index=True, placeholder=True):
    """A wizard's built folder of the contract's layout: `index.html` naming its assets under
    `/assets/`, `assets/` holding them, flat, and `open/` holding the two small scripts a
    hosted front server needs to start."""
    folder = Path(folder)
    (folder / "assets").mkdir(parents=True, exist_ok=True)
    for name, data in ASSETS.items():
        (folder / "assets" / name).write_bytes(data)
    (folder / "open").mkdir(exist_ok=True)
    for name in ("connect.js", "window-end.js"):
        (folder / "open" / name).write_bytes(b"export {};\n")
    if index:
        meta = PLACEHOLDER if placeholder else '<meta name="penguinslicer-version" content="">'
        (folder / "index.html").write_text(
            "<!doctype html>\n<html><head>" + meta +
            '<link rel="stylesheet" href="/assets/panel.0a1b2c3d4e5f.css">'
            '<script type="module" src="/assets/panel.3f9a1c2b7e04.js"></script>'
            "</head><body></body></html>\n")
    return folder


#: The stand-in template of the printer connector's one file: the shape the plan gives the
#: real one (T4.6), a PEP 723 block whose one dependency is the wheel at the front server's
#: address, and the address again in a Python string.
CONNECTOR_TEMPLATE = """\
#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.11,<3.15"
# dependencies = [
#     "penguin-delivery-connector @ __PENGUINSLICER_ADDRESS__/connector/\
penguin_delivery_connector-1.1.0-py3-none-any.whl",
# ]
#
# [tool.uv]
# required-version = ">=0.8.14"
# ///
\"\"\"A stand-in for the printer connector's one file, for the front server's tests.\"\"\"

ADDRESS = "__PENGUINSLICER_ADDRESS__"
"""


def make_connector(folder, *, template=CONNECTOR_TEMPLATE):
    """A printer connector's folder of the layout the packing reads: the template
    `connector.py` (left out when `template` is None), `pyproject.toml` and the package."""
    folder = Path(folder)
    (folder / "penguin_delivery_connector").mkdir(parents=True, exist_ok=True)
    (folder / "penguin_delivery_connector" / "__init__.py").write_text(
        '"""A stand-in for the printer connector\'s package."""\n')
    (folder / "pyproject.toml").write_text(
        '[project]\nname = "penguin-delivery-connector"\nversion = "1.1.0"\n'
        'requires-python = ">=3.11"\ndependencies = ["requests==2.31.0"]\n')
    if template is not None:
        (folder / "connector.py").write_text(template)
    return folder


#: A port held for the whole run by a socket that never listens: every connection to it is
#: refused, and nothing else can be given it meanwhile.
_HELD = socket.socket()
_HELD.bind(("127.0.0.1", 0))


def nobody_listens():
    """An address on the loopback where nothing listens, so no test reaches a slice service
    another program runs on its default port."""
    return f"http://127.0.0.1:{_HELD.getsockname()[1]}"


def a_free_port():
    """A port the system chose and gave back, for a server of the test that must be told its
    port."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


#: The wizard's built folder and the stand-in printer connector's folder of every front server
#: whose test made none of its own under its `tmp_path`: made once for a run, by conftest.py's
#: `_folders_only_read`, and read only, so a test that would change one fails.
SHARED = {}


def make_shared(folder):
    """Make the folders of SHARED under `folder`, read only."""
    SHARED.update(dist=make_dist(folder / "dist"), connector=make_connector(folder / "connector"))
    _set_modes(folder, 0o555, 0o444)


def unmake_shared(folder):
    """Let the folders of SHARED be removed again."""
    SHARED.clear()
    _set_modes(folder, 0o755, 0o644)


def _set_modes(folder, folders, files):
    for path in [folder, *folder.rglob("*")]:
        path.chmod(folders if path.is_dir() else files)


def health_checked(port):
    """Railway's health check of a running front server on `port`, answered: the front
    server claims its background work (README-details.md, "Two front servers at once")."""
    import httpx

    assert httpx.get(f"http://127.0.0.1:{port}/health", timeout=10).status_code == 200


def environ(tmp_path, **extra):
    """The settings of a front server on fresh folders under `tmp_path`, with the development
    identity on, a fixed cookie key and a stand-in printer connector's folder; a value of None
    in `extra` removes that setting. The wizard's built folder and the printer connector's are
    the run's shared ones (SHARED) unless the test made its own, `make_dist(tmp_path /
    "dist")` and `make_connector(tmp_path / "connector")`, as one that changes them does."""
    own = {name: tmp_path / name for name in ("dist", "connector")}
    dist, connector = (own[name] if own[name].exists() else SHARED[name] for name in own)
    settings = {"PENGUIN_DEV_IDENTITY": "1", "PENGUIN_COOKIE_KEY": KEY,
                "PENGUIN_STATE_DIR": str(tmp_path / "state"),
                "PENGUIN_LOG_DIR": str(tmp_path / "log"),
                "PENGUIN_WIZARD_DIST": str(dist), "PENGUIN_SLICE_URL": nobody_listens(),
                "PENGUIN_CONNECTOR_DIR": str(connector),
                # Made up, and ignored with the development identity on; with it off, a test
                # that signs in points the front server at the stand-in for Onshape
                # (`onshape_settings`), and one that does not reaches nothing by them.
                **ONSHAPE_MADE_UP}
    if str(extra.get("PENGUIN_BASE_URL") or "").startswith("https://") \
            and "PENGUIN_DEV_IDENTITY" not in extra:
        # Hosted, the development identity is refused (the security review's F3): a hosted
        # front server of the tests signs in with Onshape's stand-in or a planted cookie
        # (`planted_sign_in`), and is given the relay's key the development identity made.
        settings.update(PENGUIN_DEV_IDENTITY=None, PENGUIN_RELAY_SECRET_KEY=RELAY_KEY)
    settings.update(extra)
    return {name: value for name, value in settings.items() if value is not None}


def front(tmp_path, clock, log=None, *, version=VERSION, relay_package=None, **extra):
    """The front server's application on fresh folders, with the relay of `relay_package`
    when one is given; `extra` as for `environ`."""
    return create_app(Settings.from_environ(environ(tmp_path, **extra)), clock=clock,
                      log=log if log is not None else Lines(), version=version,
                      relay_package=relay_package)


def sign_in(client):
    """Sign the development identity's user in: through `/signin`, as the page's trip does;
    or, on a hosted front server, which refuses the development identity, by the cookie the
    front server itself sets for that user (`set_cookie_for`), planted in `client`. Gives the
    answer that set the cookie."""
    from flask import Response

    from penguin_front.identity import DEV_IDENTITY, set_cookie_for

    app = client.application
    ctx = app.extensions["penguin_front"]
    if ctx["settings"].dev_identity:
        answer = client.get("/signin")
        assert answer.status_code == 302, answer.get_data(as_text=True)
        return answer
    with app.test_request_context("/"):
        answer = Response(status=302)
        set_cookie_for(answer, DEV_IDENTITY.used(ctx["clock"].now()))
    name, _, rest = answer.headers["Set-Cookie"].partition("=")
    client.set_cookie(name, rest.split(";", 1)[0])
    return answer


#: The headers of a page's request that acts for the development identity's group.
DEV_GROUP = {"X-PenguinSlicer-Group": "dev-group", "X-PenguinSlicer-Wizard": "1"}


def shut(app, standin=None):
    """End what an application started: its following of slice jobs, then the stand-in's
    streams (which ends a following thread blocked on one), then wait for the following
    threads to end, and close the client for the slice service."""
    ctx = app.extensions["penguin_front"]
    for loop in ("collector", "gatherer"):
        if ctx.get(loop) is not None:
            ctx[loop].stop()
    if ctx.get("streams") is not None:
        ctx["streams"].stop()
    follower = ctx.get("follower")
    if follower is not None:
        follower.stop()
    if standin is not None:
        standin.stop()
    if follower is not None:
        follower.join()
    ctx["slice"].close()
