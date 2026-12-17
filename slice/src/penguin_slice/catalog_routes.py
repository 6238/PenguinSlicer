"""The catalog's routes of the HTTP interface: GET /settings-table as built (moved here from
web.py by unit 1A of stage 1, so that the table's format 2 is served without editing web.py),
and the routes unit 1B of stage 1 adds (contracts/slice-http-interface.md, "To be built")."""
from flask import Response, jsonify, request

from . import settings_table
from .errors import error_report


def register(app, log):
    """Add this module's routes to `app` (web.create_app calls it once, after its own routes).
    `log` writes a line about the request being answered, as web.create_app's routes do."""
    from .web import USER_KEY_HEADER, _logged  # web imports this module at its top

    @app.get("/settings-table")
    def settings():
        """The table of settings whole, gzip-encoded when the request accepts it. It answers
        for the whole slice service, so the user key is not looked at."""
        try:
            table = settings_table.load()
        except settings_table.TableUnreadable as exc:
            body = error_report(exc)
            log({"event": "slice_http_error", "path": request.path,
                 "user_key": _logged(request.headers.get(USER_KEY_HEADER)),
                 "error_code": body["code"], "error_detail": body["detail"]})
            return jsonify(body), 500
        if request.accept_encodings["gzip"] > 0:
            answer = Response(table.gzipped, mimetype="application/json")
            answer.headers["Content-Encoding"] = "gzip"
        else:
            answer = Response(table.raw, mimetype="application/json")
        answer.headers["Vary"] = "Accept-Encoding"
        return answer
