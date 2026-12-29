"""The stand-in for Onshape: its OAuth approval page and token exchange, and the two calls of
a sign-in (who the user is, and their companies and classrooms), served on the loopback
address. It counts every call to Onshape's interface (`calls`), since each one counts against
the Onshape app's yearly allowance, and every token exchange apart (`exchanges`).

From phase 4 it is also the interface half of the fake Onshape: the calls of a pick (the
list of elements, a Part Studio's parts, an assembly's definition with a sub-assembly, the
document's units, the STL export with its redirect and the download it points to), each
answered from the files of contracts/examples/onshape-interface/, which the joined suite's
stand-in serves too, so that a calibration run corrects one place. Every one of those
behaviours is BELIEVED (that folder's README says where each belief comes from): a renewal
that spends its renewal token, a token whose hour is over (`expire_tokens`), the count of
calls left on every answer, a redirect whose query is signed, and each refusal a test plants
(`plan`: `402`, `403`, `404`, `429` with `Retry-After`, `5xx`). It records every request of
those calls (`requests`: the step, path, query, `Accept` value and whether the token came).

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

SEEN Sun 2026-12-06, in the owner's first use of the panel in real Onshape (its log; the
design docs/specs/2026-12-06-phase-4-after-first-use-design.md, "What was seen"): a first
pick of a part costs 4 calls and one download; the units answer as the file has them; the
export's redirect points to another Onshape host (`cad-usw2.onshape.com/modelexport`), which
takes the token; a linked part is exported from its own document at the version the assembly
names (`/parts/d/<other document>/v/<version>/e/<element>/partid/<id>/stl`, with
`linkDocumentId`); for one very large assembly the definition answers `500` with Onshape's
error body (`definition_fails`) while its bill of materials answers (`bom`); answers of `500`
are not counted against the year (the stand-in counts them in `calls` all the same, as the
front server's lines do; the log's reports count only 200 to 399); and Onshape refused one
renewal with `400`, cause not known (`refuse_renewals`, `next_exchange`).

What is believed and matters most, in order: the answer for an account in no company or classroom
(`companies = []`); that `/companies` lists classrooms as well as companies; and that any
Onshape account can approve an app not yet in Onshape's App Store (the stand-in approves
anyone).
"""

import base64
import json
import secrets
import string
from pathlib import Path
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
        #: body[, headers])`; for a refusal or a failure of Onshape's.
        self.next_call = None
        #: A status the next token exchange answers instead (once).
        self.next_exchange = None
        #: Each call to Onshape's interface, as (method, path), in the order received.
        self.calls = []
        #: Each token exchange, as the form it received (no secret: the client's credentials
        #: come in the Authorization header, which is checked, not kept).
        self.exchanges = []
        #: Each request to the token address, as its form's shape: the path, the content
        #: type, whether the client's HTTP Basic credentials were right, the fields' names.
        self.token_requests = []
        #: Each approval asked, as its query.
        self.approvals = []
        # Phase 4: the answers of a pick's calls, from the shared files (BELIEVED, each; the
        # folder's README says from where).
        self.elements = _example("elements-part-studio.json") + \
            _example("elements-assembly.json")
        self.parts = _example("parts.json")
        self.definition = _example("assembly-definition.json")
        #: Whether the definition answers `500` with Onshape's error body, as it did for one
        #: very large assembly (SEEN Sun 2026-12-06).
        self.definition_fails = False
        self.bom = _example("assembly-bom.json")
        self.sub_definition = _example("sub-assembly-definition.json")
        self.units = _example("unitinfo-inch.json")
        #: The bytes every export gives: the example spacer, a binary STL.
        self.stl = SPACER
        #: How many redirects an export makes before the bytes (BELIEVED: one).
        self.redirects = 1
        #: A test's own address for a redirect, `f(document, hop)`; None for the stand-in's.
        self.redirect_location = None
        #: Planted answers by step (`plan`), each given once.
        self.plans = {}
        #: Something a test runs when a call of a step arrives (to move its clock).
        self.on_call = {}
        #: Each request of a pick's or a fresh read's call, recorded whole but its token.
        self.requests = []
        #: Onshape's count of calls left, on every answer.
        self.rate_left = 2500
        #: Whether every renewal is refused, as when another front server spent it first.
        self.refuse_renewals = False
        #: Each renewal asked, as the renewal token's position among those issued.
        self.renewals = 0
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
            standin.token_requests.append({
                "path": request.path, "content_type": request.headers.get("Content-Type"),
                "basic": standin._basic_ok(request.headers.get("Authorization", "")),
                "fields": sorted(form)})
            if standin.next_exchange is not None:
                status, body, *headers = standin.next_exchange
                standin.next_exchange = None
                return jsonify(body), status, *headers
            # SEEN (PenguinCAM, at `https://cad.onshape.com/oauth/token`, the front server's
            # default): the client authenticates with HTTP Basic, and the form holds
            # `grant_type`, `code` and `redirect_uri`; the OAuth guide asks that the
            # `redirect_uri` given to the approval page be given again here. HTTP Basic at
            # the documented host, `oauth.onshape.com`: BELIEVED, never seen.
            if not standin._basic_ok(request.headers.get("Authorization", "")):
                return jsonify(error="invalid_client"), 401
            if form.get("grant_type") == "refresh_token":
                # BELIEVED (the OAuth guide, "each refresh returns a new refresh token";
                # PenguinCAM's working code renews so): a renewal gives a new pair and spends
                # the renewal token used; a spent or unknown one is `400` `invalid_grant`.
                # SEEN Sun 2026-12-06: a `400` to the renewal of a cookie made the night
                # before, its body and cause not known.
                standin.renewals += 1
                if standin.refuse_renewals or form.get("refresh_token") not in standin._refresh:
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
                status, body, *headers = standin.next_call
                standin.next_call = None
                return jsonify(body), status, *headers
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
                         lambda: standin._answer("groups", lambda: (
                             200, {"href": request.url, "items": standin.companies})))
        standin._pick_routes(app)
        return app

    # Phase 4: the calls of a pick, answered from the files of
    # contracts/examples/onshape-interface/, each behaviour BELIEVED unless marked SEEN (that
    # folder's README says where each belief comes from).

    def _pick_routes(self, app):
        standin = self
        base = "/api/v13"

        @app.get(base + "/documents/d/<d>/<wvm>/<wvm_id>/elements")
        def elements(d, wvm, wvm_id):
            # BELIEVED: `elementId` narrows the list to the one element.
            wanted = request.args.get("elementId")
            return standin._answer("kind", lambda: (
                200, [e for e in standin.elements if e["id"] == wanted]))

        @app.get(base + "/parts/d/<d>/<wvm>/<wvm_id>/e/<e>")
        def parts(d, wvm, wvm_id, e):
            return standin._answer("parts", lambda: (200, standin.parts))

        @app.get(base + "/assemblies/d/<d>/<wvm>/<wvm_id>/e/<e>")
        def definition(d, wvm, wvm_id, e):
            # The linked sub-assembly of the bill of materials has a definition of its own
            # (SEEN Sun 2026-12-06, the owner's second use: a sub-assembly's definition
            # answered where the whole assembly's did not, and held its lower levels).
            if e == SUB_ELEMENT:
                return standin._answer("sub_definition",
                                       lambda: (200, standin.sub_definition))
            # SEEN Sun 2026-12-06: for one very large assembly with linked sub-assemblies,
            # Onshape answered every definition call `500` with its error body.
            return standin._answer("definition", lambda: (
                (500, DEFINITION_ERROR) if standin.definition_fails
                else (200, standin.definition)))

        @app.get(base + "/assemblies/d/<d>/<wvm>/<wvm_id>/e/<e>/bom")
        def bill_of_materials(d, wvm, wvm_id, e):
            # SEEN Sun 2026-12-06: the bill of materials answered where the definition did
            # not; the file is the answer seen, every name and id replaced, two of its rows
            # kept. That it answers its top level for these parameters is BELIEVED.
            return standin._answer("bom", lambda: (200, standin.bom))

        @app.get(base + "/documents/d/<d>/<wvm>/<wvm_id>/unitinfo")
        def unitinfo(d, wvm, wvm_id):
            # SEEN Sun 2026-12-06: the units answered, read as the file has them.
            return standin._answer("units", lambda: (200, standin.units))

        @app.get(base + "/parts/d/<d>/<wvm>/<wvm_id>/e/<e>/partid/<path:part>/stl")
        def export(  # `path`: a part id may hold `/`, sent as %2F, which WSGI decodes
                d, wvm, wvm_id, e, part):
            # SEEN Sun 2026-12-06: a redirect to another Onshape host
            # (`cad-usw2.onshape.com/modelexport`) that takes the token; the stand-in points
            # to its own address in its place. Its status `307` and a signed query: BELIEVED
            # (the prototype; Onshape's documentation of the export).
            return standin._answer("export", lambda: standin._redirect(d, 1))

        @app.get(base + "/documents/d/<d>/externaldata/<data>")
        def download(d, data):
            hop = int(request.args.get("hop", "1"))
            if hop < standin.redirects:
                return standin._answer("download", lambda: standin._redirect(d, hop + 1))
            return standin._answer("download", lambda: (200, standin.stl))

    def _redirect(self, document, hop):
        """A `307` to the stand-in's own download address, with a signed query (noted as a
        secret: a line holding it fails the test) and the hop it is."""
        signature = secrets.token_urlsafe(24)
        secret_watch.current.secret(signature)
        location = (self.redirect_location(document, hop) if self.redirect_location
                    else f"{self.url}/api/v13/documents/d/{document}/externaldata/"
                         f"0123456789abcdef0123456{hop}?hop={hop}&signature={signature}")
        return 307, b"", {"Location": location}

    def _answer(self, step, make):
        """The answer of one call of `step`: a planted answer first (`plan`), else the
        token's check (SEEN: `401` for a token that is not valid), else `make()`'s, as
        `(status, body[, headers])`. Every answer carries `X-Rate-Limit-Remaining`
        (BELIEVED: Onshape's documentation of errors). The request is recorded."""
        bearer = request.headers.get("Authorization", "")
        self.calls.append((request.method, request.path))
        self.requests.append({"step": step, "path": request.path,
                              "query": {k: v for k, v in request.args.items()},
                              "accept": request.headers.get("Accept"),
                              "token": bearer.startswith("Bearer ")})
        hook = self.on_call.get(step)
        if hook is not None:
            hook()
        planned = self.plans.get(step)
        if planned:
            made = planned.pop(0)
        elif self.next_call is not None:
            made, self.next_call = self.next_call, None
        elif not bearer.startswith("Bearer ") or bearer[7:] not in self._access:
            made = (401, {"message": "Unauthorized"})
        else:
            made = make()
        status, body = made[0], made[1]
        headers = dict(made[2]) if len(made) > 2 else {}
        self.rate_left -= 1
        headers.setdefault("X-Rate-Limit-Remaining", str(self.rate_left))
        if isinstance(body, (bytes, str)):
            return body, status, headers
        return jsonify(body), status, headers

    def plan(self, step, status, body=None, headers=None, times=1):
        """The next `times` calls of `step` answer `status` with `body` (JSON, or bytes)."""
        self.plans.setdefault(step, []).extend(
            [(status, {} if body is None else body, headers or {})] * times)

    def expire_tokens(self):
        """Every access token issued so far stops being taken: Onshape's hour is over."""
        self._access.clear()

    def stepped(self, step):
        """The requests of `step` received, in order."""
        return [r for r in self.requests if r["step"] == step]

    def _basic_ok(self, header):
        if not header.startswith("Basic "):
            return False
        try:
            given = base64.b64decode(header[6:]).decode()
        except ValueError:
            return False
        return given == f"{self._client[0]}:{self._client[1]}"


#: The files the fake Onshape's interface answers from, shared with the joined suite's
#: stand-in (contracts/examples/onshape-interface/README.md).
EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"
SPACER = (EXAMPLES / "parts" / "spacer.stl").read_bytes()


def _example(name):
    return json.loads((EXAMPLES / "onshape-interface" / name).read_text())


#: The body of Onshape's `500` to the definition (SEEN Sun 2026-12-06, its support code made
#: up).
DEFINITION_ERROR = _example("definition-internal-error.json")
#: The linked sub-assembly the bill of materials' first row stands for.
SUB_DOCUMENT = "5f0c2a9e1b7d4c3a8e6f0d01"
SUB_ELEMENT = "5f0c2a9e1b7d4c3a8e6f0d03"


def query_of(location):
    """The query of an address, one value for each name."""
    return {name: values[0] for name, values in
            parse_qs(location.split("?", 1)[1] if "?" in location else "").items()}
