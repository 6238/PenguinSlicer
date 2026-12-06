"""A stand-in for Onshape's sign-in and interface, for the joined suite: its approval page, its
token exchange, the two calls a sign-in makes and, from phase 4, the calls of a pick, served on
the loopback address at a port the system chooses, on the standard library's HTTP server. The
joined suite reaches components only through their start commands and HTTP interfaces, so it
does not import the front server's own stand-in (`front/tests/onshape_standin.py`, the model
kept true by the calibration run, where each behaviour is marked SEEN or BELIEVED); this one
plays the same shapes, only as far as a browser's trip and a pick need them, and answers a
pick's calls from the same files, those of `contracts/examples/onshape-interface/`, so that a
calibration run corrects one place:

- `GET /oauth/authorize`: back to `redirect_uri` with `code` and `state`, or with
  `error=access_denied` and `state` when `refuse` is set;
- `POST /oauth/token`: HTTP Basic with the client's id and secret, `grant_type`, `code` and
  `redirect_uri` in the form, or `grant_type=refresh_token` with an unspent renewal token,
  which the renewal spends; two tokens and `expires_in`;
- `GET /api/v13/users/sessioninfo` and `GET /api/v13/companies`: the user and one company,
  each with the bearer token;
- the calls of a pick, each with the bearer token (BELIEVED, every one; that folder's README
  says from where): the element's kind, a Part Studio's parts, an assembly's definition, the
  document's units (millimetres), and the STL export, a `307` whose `Location`, signed in its query,
  is on this stand-in's own address and answers the bytes of the example spacer. Every answer
  of the interface carries `X-Rate-Limit-Remaining`.

`requests` records every request's path, so a test can say what reached Onshape.
`secrets_given` holds every code, token and signature the stand-in made, so that a test can
show none of them reached a line of the log.
"""

import base64
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlsplit

from .paths import EXAMPLES

#: The user and company of the sign-in, in the form of Onshape's ids (24 hexadecimal
#: characters), so that a page in the fake Onshape's page can name them as Onshape does.
USER = {"id": "5f1e0c2a9b3d4e6f7a8b9c0d", "name": "Joined User"}
COMPANY = {"id": "c0ffee0000000000000000aa", "name": "Joined Company"}

INTERFACE = EXAMPLES / "onshape-interface"
#: The bytes every export gives: the example spacer, a binary STL.
SPACER = (EXAMPLES / "parts" / "spacer.stl").read_bytes()
API = "/api/v13"


def _example(name):
    return json.loads((INTERFACE / name).read_text())


class OnshapeStandIn:
    def __init__(self, client_id, client_secret):
        self.client = (client_id, client_secret)
        self.refuse = False
        self.requests = []
        self.secrets_given = [client_secret]
        self.rate_left = 2500
        self.elements = _example("elements-part-studio.json") + _example("elements-assembly.json")
        self.parts = _example("parts.json")
        self.definition = _example("assembly-definition.json")
        # Millimetres: the example spacer is 40 by 30 by 10 in millimetres, and read as inches
        # it is larger than any plate, which the slice service refuses.
        self.units = _example("unitinfo-millimeter.json")
        self._codes = set()
        self._tokens = set()
        self._refresh = set()
        self._lock = threading.Lock()
        self._server = None

    @property
    def url(self):
        return f"http://127.0.0.1:{self._server.server_port}"

    def settings(self):
        """The front server's settings that send its sign-in and its calls here."""
        return {"PENGUIN_ONSHAPE_CLIENT_ID": self.client[0],
                "PENGUIN_ONSHAPE_CLIENT_SECRET": self.client[1],
                "PENGUIN_ONSHAPE_AUTHORIZE_URL": self.url + "/oauth/authorize",
                "PENGUIN_ONSHAPE_TOKEN_URL": self.url + "/oauth/token",
                "PENGUIN_ONSHAPE_API_URL": self.url + API}

    def start(self):
        standin = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):     # quiet: a passing run prints little
                pass

            def _answer(self, status, body=None, location=None, data=None, kind="application/json"):
                self.send_response(status)
                if location is not None:
                    self.send_header("Location", location)
                if data is None:
                    data = json.dumps(body).encode() if body is not None else b""
                if self.path.startswith(API):
                    with standin._lock:
                        standin.rate_left -= 1
                        self.send_header("X-Rate-Limit-Remaining", str(standin.rate_left))
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                parts = urlsplit(self.path)
                standin.requests.append(parts.path)
                query = {k: v[0] for k, v in parse_qs(parts.query).items()}
                if parts.path == "/oauth/authorize":
                    self._answer(302, location=standin._back(query))
                    return
                if not self._known_token():
                    self._answer(401, {"message": "Unauthorized"})
                    return
                found = standin._interface(parts.path, query)
                if found is None:
                    self._answer(404, {"error": "not_found"})
                else:
                    self._answer(*found)

            def do_POST(self):
                standin.requests.append(urlsplit(self.path).path)
                length = int(self.headers.get("Content-Length") or 0)
                form = {k: v[0] for k, v in parse_qs(self.rfile.read(length).decode()).items()}
                status, body = standin._token(self.headers.get("Authorization", ""), form)
                self._answer(status, body)

            def _known_token(self):
                token = self.headers.get("Authorization", "").removeprefix("Bearer ")
                with standin._lock:
                    return token in standin._tokens

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        return self

    def stop(self):
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()

    def calls(self, prefix=API):
        """The paths of the calls of Onshape's interface received, in order."""
        return [path for path in self.requests if path.startswith(prefix)]

    def _interface(self, path, query):
        """The answer of one call of Onshape's interface, as (status, body[, location, data,
        kind]), or None for a path it does not play."""
        segments = path.removeprefix(API).strip("/").split("/")
        if path == API + "/users/sessioninfo":
            return 200, USER
        if path == API + "/companies":
            return 200, {"items": [COMPANY]}
        # /documents/d/{d}/{wvm}/{wvm_id}/elements and .../unitinfo
        if segments[:2] == ["documents", "d"] and len(segments) == 6:
            if segments[5] == "elements":
                return 200, [e for e in self.elements if e["id"] == query.get("elementId")]
            if segments[5] == "unitinfo":
                return 200, self.units
        # /documents/d/{d}/externaldata/{id}: where the export's redirect points
        if segments[:2] == ["documents", "d"] and len(segments) == 5 \
                and segments[3] == "externaldata":
            return 200, None, None, SPACER, "application/octet-stream"
        # /parts/d/{d}/{wvm}/{wvm_id}/e/{e} and .../partid/{part}/stl
        if segments[:2] == ["parts", "d"] and len(segments) == 7:
            return 200, self.parts
        if segments[:2] == ["parts", "d"] and len(segments) == 10 and segments[9] == "stl":
            signature = secrets.token_urlsafe(24)
            with self._lock:
                self.secrets_given.append(signature)
            location = (f"{self.url}{API}/documents/d/{segments[2]}/externaldata/"
                        f"0123456789abcdef01234561?signature={signature}")
            return 307, None, location, b""
        # /assemblies/d/{d}/{wvm}/{wvm_id}/e/{e}
        if segments[:2] == ["assemblies", "d"] and len(segments) == 7:
            return 200, self.definition
        return None

    def _back(self, query):
        back = {"state": query.get("state", "")}
        if self.refuse:
            back = {"error": "access_denied", **back}
        else:
            code = secrets.token_urlsafe(12)
            with self._lock:
                self._codes.add(code)
                self.secrets_given.append(code)
            back = {"code": code, **back}
        return f"{query.get('redirect_uri', '')}?{urlencode(back)}"

    def _token(self, authorization, form):
        basic = base64.b64encode(f"{self.client[0]}:{self.client[1]}".encode()).decode()
        if authorization != f"Basic {basic}":
            return 401, {"error": "invalid_client"}
        with self._lock:
            if form.get("grant_type") == "refresh_token":
                if form.get("refresh_token") not in self._refresh:
                    return 400, {"error": "invalid_grant"}
                self._refresh.discard(form["refresh_token"])
            elif form.get("code") not in self._codes:
                return 400, {"error": "invalid_grant"}
            else:
                self._codes.discard(form["code"])
            access, refresh = secrets.token_urlsafe(16), secrets.token_urlsafe(16)
            self._tokens.add(access)
            self._refresh.add(refresh)
            self.secrets_given.extend([access, refresh])
        return 200, {"access_token": access, "refresh_token": refresh,
                     "expires_in": 3600, "token_type": "bearer"}
