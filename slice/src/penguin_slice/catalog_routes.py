"""The catalog's routes of the HTTP interface (contracts/slice-http-interface.md): GET
/settings-table in format 1 (the copy kept for pages of before) and format 2 (`?format=2`),
POST /catalog/entries and GET /catalog/offered (the wider profile catalog's details, "The
contracts, to be built"). Each answers for the whole slice service, so the user key is not
looked at.

The catalog is loaded when the routes are registered, at the slice service's start: an offered
list that breaks its rules stops the start (catalog.CatalogError). The process values of every
set of Orca print settings and the answers that never change are worked out then too; a table
of settings that cannot be read leaves them to the first request, which answers the server's
failure as GET /settings-table always has."""
import functools

from flask import Response, jsonify, request

from . import catalog as catalog_module
from . import settings_table
from .errors import error_report, report_for_code

#: POST /catalog/entries: the route's own bounds, above the configuration's limits (at most as
#: many printer types and nozzles as the catalog holds, read from it).
MAX_ENTRIES_FILAMENTS = 100
MAX_ENTRIES_PROCESS_NAMES = 100
MAX_ENTRIES_NAME_CHARS = 120
ENTRIES_FIELDS = ("printers", "filaments", "process_names")
ENTRIES_REQUIRED = ("printers", "filaments")
PRINTER_FIELDS = ("printer", "nozzle_flow")

BAD_FORMAT_MESSAGE = "The table of settings has no format {format}."
BAD_ENTRIES_MESSAGE = "The catalog's entries could not be read from this request: {problem}."


class _Served:
    """What the catalog's routes answer that never changes while the process runs."""

    def __init__(self):
        catalog = catalog_module.load_catalog()
        self.values = catalog_module.process_values()
        self.table_2 = catalog_module.compact(catalog_module.format_2_table(catalog, settings_table.load().data))
        self.table_2_gzipped = catalog_module.gzipped(self.table_2)
        self.offered = catalog_module.compact(catalog_module.offered_answer(catalog))
        self.offered_gzipped = catalog_module.gzipped(self.offered)


@functools.lru_cache(maxsize=1)
def served():
    """The answers worked out once per process (none kept when one cannot be made)."""
    return _Served()


def _answer(raw, zipped):
    """JSON bytes, gzip-encoded when the request accepts it."""
    if request.accept_encodings["gzip"] > 0:
        answer = Response(zipped, mimetype="application/json")
        answer.headers["Content-Encoding"] = "gzip"
    else:
        answer = Response(raw, mimetype="application/json")
    answer.headers["Vary"] = "Accept-Encoding"
    return answer


def _names(value, limit, field):
    """The problem with a list of names, or None."""
    if not isinstance(value, list):
        return f"{field} is not a list"
    if len(value) > limit:
        return f"{field} holds {len(value)} entries, more than {limit}"
    for name in value:
        if not isinstance(name, str):
            return f"{field} holds a value that is not text"
        if len(name) > MAX_ENTRIES_NAME_CHARS:
            return f"{field} holds a name of {len(name)} characters, more than {MAX_ENTRIES_NAME_CHARS}"
    return None


def entries_problem(body, pair_limit):
    """What is wrong with a POST /catalog/entries body, in words for the detail, or None."""
    if not isinstance(body, dict):
        return "the body is not a JSON object"
    unknown = sorted(set(body) - set(ENTRIES_FIELDS))
    if unknown:
        return f"it has fields the route does not have: {', '.join(repr(f)[:40] for f in unknown[:5])}"
    missing = [field for field in ENTRIES_REQUIRED if field not in body]
    if missing:
        return f"it lacks {', '.join(missing)}"
    printers = body["printers"]
    if not isinstance(printers, list):
        return "printers is not a list"
    if len(printers) > pair_limit:
        return f"printers holds {len(printers)} entries, more than {pair_limit}"
    for item in printers:
        if not isinstance(item, dict) or set(item) != set(PRINTER_FIELDS) or not all(
                isinstance(item[f], str) for f in PRINTER_FIELDS):
            return "printers holds an entry that is not a printer and a nozzle_flow, each text"
        if item["nozzle_flow"] not in catalog_module.FLOWS:
            return f'printers holds a nozzle_flow that is not "standard" or "high_flow" ({item["nozzle_flow"][:40]!r})'
        if len(item["printer"]) > MAX_ENTRIES_NAME_CHARS:
            return f"printers holds a name of {len(item['printer'])} characters, more than {MAX_ENTRIES_NAME_CHARS}"
    return (_names(body["filaments"], MAX_ENTRIES_FILAMENTS, "filaments")
            or ("process_names" in body
                and _names(body["process_names"], MAX_ENTRIES_PROCESS_NAMES, "process_names")) or None)


def register(app, log):
    """Add this module's routes to `app` (web.create_app calls it once, after its own routes).
    `log` writes a line about the request being answered, as web.create_app's routes do."""
    from .web import USER_KEY_HEADER, _logged  # web imports this module at its top

    catalog_module.load_catalog()        # the start fails on a catalog that cannot be loaded
    try:
        served()
    except settings_table.TableUnreadable:
        pass                             # answered as the server's failure by the routes

    def failed(exc):
        body = error_report(exc)
        log({"event": "slice_http_error", "path": request.path,
             "user_key": _logged(request.headers.get(USER_KEY_HEADER)),
             "error_code": body["code"], "error_detail": body["detail"]})
        return jsonify(body), 500

    def refused(message, detail):
        body = report_for_code("slice.bad_request", message, detail)
        log({"event": "slice_http_refused", "method": request.method, "path": request.path[:80], "job": None,
             "user_key": _logged(request.headers.get(USER_KEY_HEADER)), "http_status": 400,
             "error_code": body["code"], "error_detail": body["detail"]})
        return jsonify(body), 400

    @app.get("/settings-table")
    def settings():
        """The table of settings whole, in format 1 unless format 2 is asked for by name,
        gzip-encoded when the request accepts it."""
        wanted = request.args.get("format", "1")
        if wanted not in ("1", "2"):
            return refused(BAD_FORMAT_MESSAGE.format(format=wanted[:20]),
                           f"GET /settings-table with format {wanted[:40]!r}")
        try:
            if wanted == "1":
                table = settings_table.load_format_1()
                return _answer(table.raw, table.gzipped)
            answers = served()
        except settings_table.TableUnreadable as exc:
            return failed(exc)
        return _answer(answers.table_2, answers.table_2_gzipped)

    @app.post("/catalog/entries")
    def entries():
        """The catalog's entries for one configuration (catalog.entries_answer)."""
        catalog = catalog_module.load_catalog()
        body = request.get_json(silent=True)
        problem = entries_problem(body, len(catalog.pairs))
        if problem:
            return refused(BAD_ENTRIES_MESSAGE.format(problem=problem), f"POST /catalog/entries: {problem}")
        try:
            values = served().values
        except settings_table.TableUnreadable as exc:
            return failed(exc)
        return jsonify(catalog_module.entries_answer(catalog, body, values))

    @app.get("/catalog/offered")
    def offered():
        """Every offered catalog filament, for Add a filament (catalog.offered_answer)."""
        try:
            answers = served()
        except settings_table.TableUnreadable as exc:
            return failed(exc)
        return _answer(answers.offered, answers.offered_gzipped)
