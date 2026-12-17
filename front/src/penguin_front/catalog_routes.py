"""The catalog's pass-throughs to the slice service (contracts/wizard-front-server.md, "To be
built: the configuration format 2, its history and the catalog"): `GET /api/filament-values`,
`GET /api/settings-table?format=2`, `POST /api/catalog/entries` and `GET /api/catalog/offered`.

A seam of unit 1A, registered through `app.py`'s one tuple of routes modules and adding no
route yet. Unit 1P fills it: every route it serves is added in `register` below, so nothing
else changes `app.py`.
"""


def register(app):
    """Add this module's routes to `app` (none yet)."""
