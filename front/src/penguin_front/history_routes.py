"""The configuration history's routes (contracts/wizard-front-server.md, "To be built: the
configuration format 2, its history and the catalog", "The history"):
`GET /api/configuration/history`, `GET /api/configuration/history/<entry>` and
`GET /api/configuration/history/<entry>/file`.

A seam of unit 1A, registered through `app.py`'s one tuple of routes modules and adding no
route yet. Unit 1H fills it: every route it serves is added in `register` below, so nothing
else changes `app.py`.
"""


def register(app):
    """Add this module's routes to `app` (none yet)."""
