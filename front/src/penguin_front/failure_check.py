"""The failure check: each background work late or failing, every minute, and the joints
report's `failing` (the Sentry design's details, "The failure check"). Registered on the
application by `app.create_app`; it adds its loop to `ctx["loops"]` from `register`, never by
editing `app.py` or `server.py`."""


def register(app):
    """Nothing yet."""
