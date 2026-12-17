"""The profiles' routes of the HTTP interface (contracts/slice-http-interface.md, "The wider catalog and profiles"):

    POST /profiles/check     the one check of profiles' changes (profile_check.check_profiles):
                             at a save, with no printer; for the Settings step, for one printer
                             type and nozzle. 200 {"problems": [...]}, at most 50; a body over
                             512 kB is 413, one of another form 400, each slice.bad_request
    GET  /filament-values    ?alias=&printer=&nozzle_flow=, one catalog filament's values for one
                             printer type and nozzle (profile_check.filament_values); 404
                             slice.unknown_filament, 400 slice.bad_request for a missing field

Neither reads a part, starts anything or needs the user key: each answers for the whole slice
service, as the table of settings does. An answer of 200 writes one line (`profiles_check`,
`filament_values`), which names the catalog filament and the printer type asked, counts the
problems found and carries the first one's code and detail, and never holds a value a caller
sent beyond that detail; a refusal writes the HTTP interface's own line of a refusal
(`slice_http_refused`, web.create_app), as every route's does.
"""
import json

from flask import jsonify, request

from . import profile_check
from .errors import error_report, report_for_code

MAX_CHECK_BYTES = 524_288            # 512 kB (*proposed* figure of the contract)
CHECK_UNREADABLE_MESSAGE = "The slicer could not read the profiles it was asked to check."
CHECK_TOO_LARGE_MESSAGE = "The profiles the slicer was asked to check are too large to read."
VALUES_UNREADABLE_MESSAGE = "The slicer was not told which filament and printer to give the values of."
SHOWN_CHARS = 120


def _short(value):
    return value if len(value) <= SHOWN_CHARS else value[:SHOWN_CHARS] + "..."


def register(app, log):
    """Add this module's routes to `app` (web.create_app calls it once, after its own routes).
    `log` writes a line about the request being answered, as web.create_app's routes do."""

    @app.post("/profiles/check")
    def check_profiles():
        length = request.content_length
        if length is not None and length > MAX_CHECK_BYTES:
            return jsonify(report_for_code("slice.bad_request", CHECK_TOO_LARGE_MESSAGE,
                                           f"POST /profiles/check of {length:,} bytes, cap {MAX_CHECK_BYTES:,}")), 413
        data = request.get_data(cache=False)
        if len(data) > MAX_CHECK_BYTES:               # a body sent without its length
            return jsonify(report_for_code("slice.bad_request", CHECK_TOO_LARGE_MESSAGE,
                                           f"POST /profiles/check of more than {MAX_CHECK_BYTES:,} bytes")), 413
        try:
            parsed = json.loads(data)
        except (ValueError, RecursionError):
            parsed, problem = None, "the body is not JSON"
        else:
            problem = profile_check.body_problem(parsed)
        if problem:
            return jsonify(report_for_code("slice.bad_request", CHECK_UNREADABLE_MESSAGE,
                                           f"POST /profiles/check: {problem}")), 400
        problems = profile_check.check_profiles(parsed)
        line = {"event": "profiles_check", "http_status": 200, "bytes": len(data), "profiles": len(parsed["profiles"]),
                "printers": [_short(p["printer"]) + " " + p["nozzle_flow"] for p in parsed["printers"][:10]],
                "problems": len(problems), "codes": sorted({p["report"]["code"] for p in problems})}
        if problems:
            line.update(error_code=problems[0]["report"]["code"], error_detail=problems[0]["report"]["detail"])
        log(line)
        return jsonify({"problems": problems})

    @app.get("/filament-values")
    def filament_values():
        alias, printer, flow = (request.args.get(name) for name in ("alias", "printer", "nozzle_flow"))
        if not alias or not printer or flow not in profile_check.FLOWS:
            asked = {name: _short(request.args.get(name, ""))[:60] for name in ("alias", "printer", "nozzle_flow")}
            return jsonify(report_for_code("slice.bad_request", VALUES_UNREADABLE_MESSAGE,
                                           f"GET /filament-values with {asked}: alias, printer and nozzle_flow "
                                           f"(standard or high_flow) are each required")), 400
        try:
            answer = profile_check.filament_values(alias, printer, flow)
        except profile_check.UnknownFilament as exc:
            return jsonify(error_report(exc)), 404
        log({"event": "filament_values", "http_status": 200, "alias": _short(alias), "printer": _short(printer),
             "nozzle_flow": flow, "filament_profile": answer["filament_profile"]})
        return jsonify(answer)
