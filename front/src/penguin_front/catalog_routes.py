"""The catalog's pass-throughs to the slice service (contracts/wizard-front-server.md, "To be
built: the configuration format 2, its history and the catalog"): `POST /api/catalog/entries`,
`GET /api/catalog/offered` and `GET /api/filament-values`, beside `GET /api/settings-table`
(`settings_table`, which passes `format` on). Registered through `app.py`'s one tuple of routes
modules; every route this module serves is added in `register`.

Each is signed in and safe to repeat, and answers as `settings_table.pass_through` does: the
slice service's answer whole and unchanged, compressed when the browser accepts gzip; a
refusal of the slice service's passed byte for byte with its status; `503
front.slice_unreachable` when it does not answer.

- `POST /api/catalog/entries` acts for no Onshape group. The page's body is passed on as it
  came, but for `process_names`, which is the front server's own (its conversion of a format 1
  configuration asks the slice service by it; the plan's decision 6): a body holding it is
  passed on without it. A body over `MAX_ENTRIES_REQUEST_BYTES`, or that is not a JSON object,
  is `400 front.bad_request` before the slice service is asked.
- `GET /api/catalog/offered` acts for no Onshape group.
- `GET /api/filament-values` checks the Onshape group, then passes on `alias`, `printer` and
  `nozzle_flow` as the page sent them (a field left out is left out, and the slice service
  refuses it); no other parameter of the page's is passed.

`register` also registers the count of requests to the routes kept for pages of before
(`kept_routes`), so that nothing else changes `app.py`.
"""

import json

from flask import request

from . import kept_routes
from .answers import json_body
from .errors import FrontError
from .identity import acts_for_group, current_group, signed_in
from .settings_table import pass_through

#: The most bytes of a page's `POST /api/catalog/entries` (*proposed*): far above the slice
#: service's own bounds for the route (57 printer types and nozzles, 100 aliases of at most 120
#: characters, about 16 kB), so that only a request no page makes meets it.
MAX_ENTRIES_REQUEST_BYTES = 65_536
#: The field of the entries request that is the front server's own, never the page's.
FRONT_SERVERS_OWN = "process_names"
#: The query fields of `GET /filament-values`, passed on as the page sent them.
VALUES_FIELDS = ("alias", "printer", "nozzle_flow")


def register(app):
    """Add this module's routes to `app`, and the count of the kept routes' requests."""
    app.add_url_rule("/api/catalog/entries", "catalog_entries", catalog_entries,
                     methods=["POST"])
    app.add_url_rule("/api/catalog/offered", "catalog_offered", catalog_offered,
                     methods=["GET"])
    app.add_url_rule("/api/filament-values", "filament_values", filament_values,
                     methods=["GET"])
    kept_routes.register(app)


def catalog_entries():
    signed_in()
    length = request.content_length
    if length is not None and length > MAX_ENTRIES_REQUEST_BYTES:
        raise FrontError("front.bad_request", f"catalog entries asked in {length:,} bytes, over "
                                              f"the {MAX_ENTRIES_REQUEST_BYTES:,} allowed")
    # Read no further than one byte past the bound; the rest is never read.
    raw = request.stream.read(MAX_ENTRIES_REQUEST_BYTES + 1) if length is None \
        else request.get_data()
    if len(raw) > MAX_ENTRIES_REQUEST_BYTES:
        raise FrontError("front.bad_request", f"catalog entries asked in more than "
                                              f"{MAX_ENTRIES_REQUEST_BYTES:,} bytes")
    body = json_body(raw)
    if not isinstance(body, dict):
        raise FrontError("front.bad_request", "catalog entries asked in a body that is not "
                                              "a JSON object")
    if FRONT_SERVERS_OWN in body:
        del body[FRONT_SERVERS_OWN]
        raw = json.dumps(body).encode()
    return pass_through("POST", "/catalog/entries", content=raw,
                        headers={"Content-Type": "application/json"})


def catalog_offered():
    signed_in()
    return pass_through("GET", "/catalog/offered")


@acts_for_group
def filament_values():
    current_group(signed_in())
    params = {name: request.args[name] for name in VALUES_FIELDS if name in request.args}
    return pass_through("GET", "/filament-values", params=params)
