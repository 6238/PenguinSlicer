"""The profiles' routes of the HTTP interface; unit 1C of stage 1 fills this module."""


def register(app, log):
    """Add this module's routes to `app` (web.create_app calls it once, after its own routes).
    `log` writes a line about the request being answered, as web.create_app's routes do. Adds
    no route yet."""
