"""The timing of requests: the slow-request and summary lines for Sentry (the Sentry design's
details, "Slow requests"). Registered on the application by `app.create_app`; it adds its
loops to `ctx["loops"]` and its calls at the drain's end to `ctx["at_drain_end"]` from
`register`, never by editing `app.py` or `server.py`."""


def register(app):
    """Nothing yet."""
