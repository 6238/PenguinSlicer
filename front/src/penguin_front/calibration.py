"""The calibration run of the stand-in for Onshape: one real sign-in, recorded as shapes
(README-details.md, "Calls to Onshape", "The calibration run"). Run by hand, outside every
suite, once the Onshape app's credentials exist:

    PENGUIN_BASE_URL=http://localhost:<port> \\
      uv run --project front python -m penguin_front onshape-calibration --host 0.0.0.0 --port <port>

It starts a front server of its own, with signing in with Onshape and on throwaway folders,
prints the address to open, and waits for one sign-in to come back to its callback
(`<PENGUIN_BASE_URL>/signin/callback`, which must be registered with the Onshape app). The
front server's client for Onshape tells the record the shape of every answer, and the
callback tells it how the sign-in ended; the record is then written as JSON, by default to
`docs/orchestration/phase-3/trials/onshape-calibration.json` of the checkout, and the command
stops.

The record holds no secret, no token and no personal value: of every answer only the names
of its fields and the type of each value, a text's length in place of the text, and the
values of the few fields that name no one (`KEPT_VALUES`). It holds the lengths of the access
and refresh tokens, the cookie's resulting size, the groups kept and dropped, and the number
of calls made.
"""

import json
import secrets
import socket
import tempfile
import threading
from pathlib import Path

from .settings import CHECKOUT

#: Where the record is written unless `--out` says otherwise: beside the phase's other
#: records of the real services, where the stand-in's author compares it.
DEFAULT_OUT = CHECKOUT / "docs" / "orchestration" / "phase-3" / "trials" / \
    "onshape-calibration.json"
#: The fields whose values are written as they are: each names no person and no secret.
KEPT_VALUES = {"expires_in", "token_type", "scope", "oauth2Scopes", "jsonType", "type",
               "enterpriseSubtype", "companyUserState", "error"}
#: How deep into an answer its shape is written.
_DEPTH = 4

_records = {}
_records_lock = threading.Lock()


def recording_for(path):
    """The one record of `path`, shared by the front server that fills it and the command that
    waits for it."""
    with _records_lock:
        return _records.setdefault(Path(path), Record(Path(path)))


def shape(value, key=None, depth=0):
    """The shape of a JSON value: its type, a text's length, a list's length and its items'
    shapes, never a value but those of `KEPT_VALUES`."""
    if key in KEPT_VALUES and isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float)):
        return type(value).__name__
    if isinstance(value, str):
        return f"str({len(value)})"
    if depth >= _DEPTH:
        return type(value).__name__
    if isinstance(value, dict):
        return {k: shape(v, k, depth + 1) for k, v in sorted(value.items())}
    if isinstance(value, list):
        shapes = []
        for item in value:
            itemshape = shape(item, None, depth + 1)
            if itemshape not in shapes:
                shapes.append(itemshape)
        return {"list_length": len(value), "item_shapes": shapes}
    return type(value).__name__  # pragma: no cover - JSON gives nothing else


class Record:
    """What one calibration sign-in saw. Each method is called by the front server; the
    record is written once, by `signed_in` or `failed`."""

    def __init__(self, path):
        self.path = path
        self.done = threading.Event()
        self.outcome = None
        self._fields = {"answers": []}

    def callback(self, args):
        # The code and the random value by their lengths; Onshape's error, if any, as it is.
        self._fields["callback_query"] = {name: args.get(name) if name == "error"
                                          else f"str({len(args.get(name, ''))})"
                                          for name in sorted(args)}

    def token_answer(self, status, body):
        lengths = {}
        if isinstance(body, dict):
            for name in ("access_token", "refresh_token"):
                if isinstance(body.get(name), str):
                    lengths[name] = len(body[name])
        self._fields["token_lengths"] = lengths
        self._fields["answers"].append({"request": "token exchange", "status": status,
                                        "shape": shape(body)})

    def call_answer(self, path, status, body):
        self._fields["answers"].append({"request": path, "status": status,
                                        "shape": shape(body)})

    def signed_in(self, cookie, calls, groups):
        self._fields.update(outcome="signed_in", calls=calls, groups_read=groups,
                            cookie_bytes=cookie["bytes"], groups_kept=cookie["kept"],
                            groups_dropped=cookie["dropped"])
        self._write("signed_in")

    def failed(self, code, calls):
        self._fields.update(outcome=code, calls=calls)
        self._write(code)

    def _write(self, outcome):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self._fields, indent=2, sort_keys=True) + "\n")
        self.outcome = outcome
        self.done.set()


def _free_loopback_address():
    """An address on the loopback where nothing listens: the calibration's front server asks
    no slice service, and must not reach one another program runs."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return f"http://127.0.0.1:{probe.getsockname()[1]}"


def environ_for(environ, out, folder):
    """The settings of the calibration's front server: the person's own (the Onshape app's
    credentials, `PENGUIN_BASE_URL`), the record's file, and, where the person gave none,
    throwaway keys and folders under `folder`, a slice service address nobody listens on, and
    a one-page wizard."""
    env = dict(environ)
    env.pop("PENGUIN_DEV_IDENTITY", None)
    env["PENGUIN_ONSHAPE_RECORD"] = str(out)
    made = {"PENGUIN_COOKIE_KEY": secrets.token_urlsafe(32),
            "PENGUIN_RELAY_SECRET_KEY": secrets.token_hex(32),
            "PENGUIN_STATE_DIR": str(folder / "state"),
            "PENGUIN_LOG_DIR": str(folder / "log"),
            "PENGUIN_SLICE_URL": _free_loopback_address()}
    for name, value in made.items():
        if not env.get(name):
            env[name] = value
    if not env.get("PENGUIN_WIZARD_DIST"):
        dist = folder / "dist"
        (dist / "assets").mkdir(parents=True, exist_ok=True)
        (dist / "index.html").write_text(
            '<!doctype html><html><head><meta name="penguinslicer-version" '
            'content="__PENGUINSLICER_VERSION__"><title>PenguinSlicer</title></head><body>'
            "<p>Signed in. The calibration record is written.</p></body></html>\n")
        env["PENGUIN_WIZARD_DIST"] = str(dist)
    return env


def run(args, *, environ, stdout, stderr, relay_package, serve=None):
    """Serve until one sign-in has come back and its record is written; 0 when it signed in,
    1 when the sign-in failed, the front server's own status when it could not start."""
    from . import server

    serve = serve or server.serve
    out = Path(args.out).resolve()
    record = recording_for(out)
    with tempfile.TemporaryDirectory(prefix="penguin-calibration-") as folder:
        env = environ_for(environ, out, Path(folder))
        base = env.get("PENGUIN_BASE_URL", "").rstrip("/")

        def listening(web_server):
            print(f"onshape-calibration: open {base}/signin in a browser and sign in with "
                  f"Onshape; the callback {base}/signin/callback must be registered with the "
                  "Onshape app", file=stdout, flush=True)

            def stop_when_recorded():
                record.done.wait()
                server.stop_server(web_server)

            threading.Thread(target=stop_when_recorded, daemon=True).start()

        status = serve(args, environ=env, stdout=stdout, stderr=stderr,
                       on_listening=listening, relay_package=relay_package)
    if status != 0 or record.outcome is None:
        return status or 1
    print(f"onshape-calibration: {record.outcome}; the record is in {out}", file=stdout,
          flush=True)
    return 0 if record.outcome == "signed_in" else 1
