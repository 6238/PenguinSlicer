"""The stand-in for Onshape: its OAuth approval page and token exchange, and the two calls of
a sign-in (who the user is, and their companies and classrooms), served on the loopback
address. It counts every call to Onshape's interface (`calls`), since each one counts against
the Onshape app's yearly allowance, and every token exchange apart (`exchanges`).

It is a model of Onshape, kept like code: extended when work touches a behaviour it does not
cover, and corrected when a calibration run (`python -m penguin_front onshape-calibration`,
README-details.md, "The calibration run") shows it wrong. Each behaviour below is marked:

- **SEEN**: from PenguinCAM's working integration against real Onshape
  (`/repos/popcornpenguins/PenguinCAM/onshape_integration.py` and `frc_cam_gui_app.py`, in
  production since 2026), or from Onshape's own documentation (the OAuth guide,
  https://onshape-public.github.io/docs/auth/oauth/, and the OpenAPI description,
  https://cad.onshape.com/api/openapi, read Sat 2026-12-05), each cited where it is used.
- **BELIEVED**: neither shows it; it is the first suspect when the real thing disagrees.

Seen from real Onshape in the calibration run of Sat 2026-12-05 22:01 PT (the record:
docs/orchestration/phase-3/trials/onshape.md): the tokens' lengths, the token answer's
fields, and the fields of the two calls' answers for an account in one company.

What is believed and matters most, in order: the answer for an account in no company or classroom
(`companies = []`); that `/companies` lists classrooms as well as companies; and that any
Onshape account can approve an app not yet in Onshape's App Store (the stand-in approves
anyone).
"""

import base64
import secrets
import string
from urllib.parse import parse_qs, urlencode

from flask import Flask, jsonify, redirect, request

import secret_watch
from front_fakes import LoopbackServer
from front_helpers import ONSHAPE_MADE_UP

#: The client id and secret the tests' front server is given; made up, never a real one.
CLIENT_ID = ONSHAPE_MADE_UP["PENGUIN_ONSHAPE_CLIENT_ID"]
CLIENT_SECRET = ONSHAPE_MADE_UP["PENGUIN_ONSHAPE_CLIENT_SECRET"]


class OnshapeStandIn:
    def __init__(self, *, client_id=CLIENT_ID, client_secret=CLIENT_SECRET):
        # SEEN (OpenAPI, BTUserOAuth2SummaryInfo): sessioninfo answers `id` and `name` among
        # many fields; PenguinCAM reads `name` and `email` from it. The 24 hexadecimal digits of
        # an id are BELIEVED (the form of Onshape's ids in its documents' addresses).
        self.user = {"id": "5f1e0c2a9b3d4e6f7a8b9c0d", "name": "Pat Example",
                     "email": "pat@example.com", "firstName": "Pat", "lastName": "Example",
                     "isGuest": False, "isLight": False, "oauth2Scopes": 3}
        # SEEN (OpenAPI, BTListResponseBTCompanyInfo and BTCompanyInfo): `items`, each with
        # `id` and `name` and more. That classrooms are listed here as companies is BELIEVED,
        # though PenguinCAM's working code finds a classroom's documents through this very
        # listing (`get_companies`, read as "classrooms").
        self.companies = [{"id": "c0ffee0000000000000000aa", "name": "Example Robotics",
                           "type": 0, "admin": False, "state": 0}]
        #: The length of each token issued. SEEN (the calibration run of Sat 2026-12-05): the
        #: access token 24 characters, the refresh token 32.
        self.access_chars = 24
        self.refresh_chars = 32
        #: A test's own length for both tokens, in place of the two above; None for Onshape's.
        self.token_chars = None
        self.refuse_approval = False
        self.refuse_codes = False
        #: A status the next call of the interface answers instead (once), as `(status,
        #: body)`; for a refusal or a failure of Onshape's.
        self.next_call = None
        #: A status the next token exchange answers instead (once).
        self.next_exchange = None
        #: Each call to Onshape's interface, as (method, path), in the order received.
        self.calls = []
        #: Each token exchange, as the form it received (no secret: the client's credentials
        #: come in the Authorization header, which is checked, not kept).
        self.exchanges = []
        #: Each approval asked, as its query.
        self.approvals = []
        self._client = (client_id, client_secret)
        self._codes = {}
        self._access = set()
        self._refresh = set()
        self.app = self._make_app()
        self._server = LoopbackServer(self.app)

    def start(self):
        return self._server.start()

    @property
    def url(self):
        return self._server.url

    def settings(self):
        """The front server's settings that point it at this stand-in."""
        return {"PENGUIN_ONSHAPE_CLIENT_ID": self._client[0],
                "PENGUIN_ONSHAPE_CLIENT_SECRET": self._client[1],
                "PENGUIN_ONSHAPE_AUTHORIZE_URL": self.url + "/oauth/authorize",
                "PENGUIN_ONSHAPE_TOKEN_URL": self.url + "/oauth/token",
                "PENGUIN_ONSHAPE_API_URL": self.url + "/api/v13"}

    def stop(self):
        self._server.stop()

    def unreachable(self):
        self.stop()

    def reachable(self):
        self.start()

    def _token(self, chars):
        # Base64url text, as an opaque bearer token is. BELIEVED: the real alphabet is not
        # documented, and the calibration run records lengths only.
        chars = self.token_chars or chars
        return secrets.token_urlsafe(chars)[:chars].ljust(chars, "x")

    def _tokens(self):
        access, refresh = self._token(self.access_chars), self._token(self.refresh_chars)
        secret_watch.current.secret(access)
        secret_watch.current.secret(refresh)
        self._access.add(access)
        self._refresh.add(refresh)
        # SEEN (PenguinCAM reads `access_token`, `refresh_token` and `expires_in`, 3600 when
        # absent; the OAuth guide: an access token "can be used for the next 60 minutes").
        # SEEN (the calibration run of Sat 2026-12-05): exactly these five fields, `token_type`
        # as `bearer` in lower case and `scope` as the two scopes asked. A sign-in three
        # minutes after another of the same account and app answered `expires_in` 3437, not
        # 3600: Onshape gave what was left of the hour, which the stand-in does not model.
        return jsonify(access_token=access, refresh_token=refresh, expires_in=3600,
                       token_type="bearer", scope="OAuth2ReadPII OAuth2Read")

    def _make_app(self):
        app = Flask("onshape_standin", static_folder=None)
        standin = self

        @app.get("/oauth/authorize")
        def authorize():
            # The stand-in plays `https://cad.onshape.com/oauth/authorize`, the front server's
            # default. SEEN there (PenguinCAM): `response_type=code`, `client_id`,
            # `redirect_uri`, `scope` and `state`. SEEN for the PenguinSlicer app itself
            # (docs/orchestration/phase-3/trials/onshape.md, Sat 2026-12-05): an Integrated
            # cloud app's sign-in starts from outside Onshape, this address is accepted with the
            # client id's `=` sent as `%3D`, a return address of `http://localhost:6238` is
            # accepted, and Onshape sends the browser back to `redirect_uri` with a `code` of 24
            # letters and digits and the `state` unchanged. The same at the documented host,
            # `oauth.onshape.com`, which the setting switches to: BELIEVED, never seen. A
            # refusal comes back as `error=access_denied` with `state`: BELIEVED (OAuth 2's
            # rule; Onshape's guide only names a denied grant).
            standin.approvals.append(dict(request.args))
            back = {"state": request.args.get("state", "")}
            if request.args.get("client_id") != standin._client[0]:
                back = {"error": "invalid_client", **back}
            elif standin.refuse_approval:
                back = {"error": "access_denied", **back}
            else:
                code = "".join(secrets.choice(string.ascii_letters + string.digits)
                               for _ in range(24))         # SEEN: 24 letters and digits
                # The code is as good as a token until it is spent: never in a line.
                secret_watch.current.secret(code)
                standin._codes[code] = request.args.get("redirect_uri", "")
                back = {"code": code, **back}
            return redirect(f"{request.args.get('redirect_uri', '')}?{urlencode(back)}")

        @app.post("/oauth/token")
        def token():
            form = request.form
            standin.exchanges.append({k: v for k, v in form.items()})
            if standin.next_exchange is not None:
                status, body = standin.next_exchange
                standin.next_exchange = None
                return jsonify(body), status
            # SEEN (PenguinCAM, at `https://cad.onshape.com/oauth/token`, the front server's
            # default): the client authenticates with HTTP Basic, and the form holds
            # `grant_type`, `code` and `redirect_uri`; the OAuth guide asks that the
            # `redirect_uri` given to the approval page be given again here. HTTP Basic at
            # the documented host, `oauth.onshape.com`: BELIEVED, never seen.
            if not standin._basic_ok(request.headers.get("Authorization", "")):
                return jsonify(error="invalid_client"), 401
            if form.get("grant_type") == "refresh_token":
                if form.get("refresh_token") not in standin._refresh:
                    return jsonify(error="invalid_grant"), 400
                standin._refresh.discard(form["refresh_token"])
                return standin._tokens()
            code = form.get("code")
            if standin.refuse_codes or code not in standin._codes \
                    or standin._codes[code] != form.get("redirect_uri"):
                return jsonify(error="invalid_grant"), 400
            del standin._codes[code]
            return standin._tokens()

        def signed(answer):
            standin.calls.append((request.method, request.path))
            if standin.next_call is not None:
                status, body = standin.next_call
                standin.next_call = None
                return jsonify(body), status
            # SEEN (the OAuth guide): `Authorization: Bearer <access token>`, and 401 for one
            # that is not valid.
            bearer = request.headers.get("Authorization", "")
            if not bearer.startswith("Bearer ") or bearer[7:] not in standin._access:
                return jsonify(message="Unauthorized"), 401
            return jsonify(answer())

        # SEEN (PenguinCAM): `/api/v13/users/sessioninfo` and
        # `/api/v13/companies?activeOnly=true&includeAll=false`.
        app.add_url_rule("/api/v13/users/sessioninfo", "sessioninfo",
                         lambda: signed(lambda: standin.user))
        app.add_url_rule("/api/v13/companies", "companies",
                         lambda: signed(lambda: {"href": request.url,
                                                 "items": standin.companies}))
        return app

    def _basic_ok(self, header):
        if not header.startswith("Basic "):
            return False
        try:
            given = base64.b64decode(header[6:]).decode()
        except ValueError:
            return False
        return given == f"{self._client[0]}:{self._client[1]}"


def query_of(location):
    """The query of an address, one value for each name."""
    return {name: values[0] for name, values in
            parse_qs(location.split("?", 1)[1] if "?" in location else "").items()}
