"""A stand-in for Onshape's sign-in, for the joined suite: its approval page, its token
exchange and the two calls a sign-in makes, served on the loopback address at a port the
system chooses, on the standard library's HTTP server. The joined suite reaches components only
through their start commands and HTTP interfaces, so it does not import the front server's own
stand-in (`front/tests/onshape_standin.py`, the model kept true by the calibration run, where
each behaviour is marked SEEN or BELIEVED); this one plays the same shapes, only as far as a
browser's trip needs them:

- `GET /oauth/authorize`: back to `redirect_uri` with `code` and `state`, or with
  `error=access_denied` and `state` when `refuse` is set;
- `POST /oauth/token`: HTTP Basic with the client's id and secret, `grant_type`, `code` and
  `redirect_uri` in the form; two tokens and `expires_in`;
- `GET /api/v13/users/sessioninfo` and `GET /api/v13/companies`: the user and one company,
  each with the bearer token.

`requests` records every request's path, so a test can say what reached Onshape.
"""

import base64
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlsplit

USER = {"id": "joined-onshape-user", "name": "Joined User"}
COMPANY = {"id": "joined-company", "name": "Joined Company"}


class OnshapeStandIn:
    def __init__(self, client_id, client_secret):
        self.client = (client_id, client_secret)
        self.refuse = False
        self.requests = []
        self._codes = set()
        self._tokens = set()
        self._lock = threading.Lock()
        self._server = None

    @property
    def url(self):
        return f"http://127.0.0.1:{self._server.server_port}"

    def settings(self):
        """The front server's settings that send its sign-in here."""
        return {"PENGUIN_ONSHAPE_CLIENT_ID": self.client[0],
                "PENGUIN_ONSHAPE_CLIENT_SECRET": self.client[1],
                "PENGUIN_ONSHAPE_AUTHORIZE_URL": self.url + "/oauth/authorize",
                "PENGUIN_ONSHAPE_TOKEN_URL": self.url + "/oauth/token",
                "PENGUIN_ONSHAPE_API_URL": self.url + "/api/v13"}

    def start(self):
        standin = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):     # quiet: a passing run prints little
                pass

            def _answer(self, status, body=None, location=None):
                self.send_response(status)
                if location is not None:
                    self.send_header("Location", location)
                data = json.dumps(body).encode() if body is not None else b""
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                parts = urlsplit(self.path)
                standin.requests.append(parts.path)
                query = {k: v[0] for k, v in parse_qs(parts.query).items()}
                if parts.path == "/oauth/authorize":
                    self._answer(302, location=standin._back(query))
                elif parts.path == "/api/v13/users/sessioninfo":
                    self._bearer(USER)
                elif parts.path == "/api/v13/companies":
                    self._bearer({"items": [COMPANY]})
                else:
                    self._answer(404, {"error": "not_found"})

            def do_POST(self):
                standin.requests.append(urlsplit(self.path).path)
                length = int(self.headers.get("Content-Length") or 0)
                form = {k: v[0] for k, v in parse_qs(self.rfile.read(length).decode()).items()}
                status, body = standin._token(self.headers.get("Authorization", ""), form)
                self._answer(status, body)

            def _bearer(self, body):
                token = self.headers.get("Authorization", "").removeprefix("Bearer ")
                with standin._lock:
                    known = token in standin._tokens
                self._answer(200, body) if known else self._answer(401, {"error": "unauthorized"})

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        return self

    def stop(self):
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()

    def _back(self, query):
        back = {"state": query.get("state", "")}
        if self.refuse:
            back = {"error": "access_denied", **back}
        else:
            code = secrets.token_urlsafe(12)
            with self._lock:
                self._codes.add(code)
            back = {"code": code, **back}
        return f"{query.get('redirect_uri', '')}?{urlencode(back)}"

    def _token(self, authorization, form):
        basic = base64.b64encode(f"{self.client[0]}:{self.client[1]}".encode()).decode()
        if authorization != f"Basic {basic}":
            return 401, {"error": "invalid_client"}
        with self._lock:
            if form.get("code") not in self._codes:
                return 400, {"error": "invalid_grant"}
            self._codes.discard(form["code"])
            access = secrets.token_urlsafe(16)
            self._tokens.add(access)
        return 200, {"access_token": access, "refresh_token": secrets.token_urlsafe(16),
                     "expires_in": 3600, "token_type": "bearer"}
