"""A small fake front server for the browser tests: it serves the built page from wizard/dist/
as the contract says the front server does (`GET /` with the version filled in and the
content security policy, `GET /assets/<file>` as found), and answers the contract's requests in
the contract's shapes, its default answers taken whole from contracts/examples/ (but for an
upload, answered with the record of the bytes sent), on a port the system chooses. Every answer carries `X-PenguinSlicer-Version`; every answer but the page
files carries `Cache-Control: no-store`.

A test sets what the next requests to a path meet with `script(method, path, *answers)`: each
answer is `(status, body)` or `(status, body, headers)`, the body a dict sent as JSON, bytes sent
as they are (a sliced file; the default answer of `GET /api/slices/<slice>/file` is a real one), or a
progress stream, `stream(text, ...)`: server-sent events written at once, then the stream closed,
or with `hold=True` left open until the test calls `release()` or the server stops (the default
answer of `GET /api/slices/<slice>/events` is the contract's example of a stream, closed); or
`held(status, body)`, an answer that waits until `release()`. The
requests are recorded with their headers and their bodies. `files` maps a path to bytes that a
test's own code fetches (a part's STL file, which in use comes from the user's disk).

The printer's requests of phase 5 are answered only with `printer=True` (tests_browser/fake_printer.py,
the twin of the Node fake's): without it the fake is a front server of phase 2, which answers each
of them 404 front.no_such_request, so that the phase 2 tests meet the page as a phase 2 front server
shows it. With it, `set_printer`, `set_mine`, `set_delivery`, `feed_delivery`, `refuse` and
`restart` drive the printer's answers as the Node fake's methods of those names do.

Stage 1 of the plan before other Onshape groups (the contract's "The configuration format 2, its
history and the catalog"), from contracts/examples/,
as the Node fake answers it: `GET /api/configuration?shape=new` the built-in default merged with no
differences, named as the Onshape group the request names (with `configuration_unusable=True`, or
the attribute set later, the unusable example), `GET /api/settings-table?format=2` today's settings
in format 2, `POST /api/catalog/entries` worked out from the request over today's catalog, and
`GET /api/catalog/offered` the slice service's example, `POST /api/profiles/check` no problem. With `before=True` (or
`serve_as_before()` mid-test) the fake is a front server of before: `shape=new` and `format=2`
ignored, the catalog's routes 404 front.no_such_request, and every answer's
`X-PenguinSlicer-Version` BEFORE_VERSION unless `version` is given (the page's own HTML keeps the
version it was made with).

Stage 2 of that plan (the contract's "Several printers and other Bambu Lab models"),
with `printer=True`, as the Node fake answers it: `GET /api/printers` the list example (with
`slice`, the one for a plate), each of the six writes and the fetch of a printer's three values
its success, from contracts/examples/wizard-front/; `refuse_printers(method, path,
file)` refuses the next such request with a refusal example at the contract's status. A front
server of before (`before=True`), or of stage 1 (`printers_before=True`), answers every one of them
404 front.no_such_request. A front server of now has retired the pairing routes (404
front.no_such_request), as one of stage 2 does now that the page pairs from the Printers
section; `pairing_retired=False` keeps them, and one of stage 1 or before answers them as built.

Stage 3 of that plan (unit 3A), as the Node fake answers it (tests/fakes/front_server.js, "stage 3"):
the history, an entry, an entry's file, the file's preview, the filament values (`filament_values_fail`)
and the check (`profile_problems`) from the examples; with `keeps_configuration=True` (or
`keep_configuration(differences)` mid-test) the configuration kept, saved, repeated and answered
409 on a stale revision, its history with each save's differences, and `save_first(differences)`
writing another user's save first (tests_browser/fake_configuration.py); `refuse_configuration(method,
path, file or code)` refuses the next such request.
"""
import base64
import hashlib
import html
import json
import queue
import re
import struct
import sys
import threading
import urllib.parse
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from slow_and_stuck import waiting_for
from tests_browser.fake_configuration import KeptConfiguration, parsed
from tests_browser.fake_printer import FINAL, PRINTER_CODES, FakePrinter  # noqa: F401 (PRINTER_CODES for the tests)

PLACEHOLDER = "__PENGUINSLICER_VERSION__"
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; "
    "font-src 'self'; connect-src 'self'; worker-src 'self' blob:; object-src 'none'; "
    "base-uri 'none'; form-action 'self'; frame-ancestors 'self'")
TYPES = {".js": "text/javascript", ".css": "text/css", ".html": "text/html; charset=utf-8",
         ".woff2": "font/woff2", ".png": "image/png", ".svg": "image/svg+xml", ".json": "application/json"}
EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"
VERSION = "20261127T221405Z-0000000"
# The version a front server of before answers with (`before`), sorting before VERSION; the Node
# fake's BEFORE_VERSION.
BEFORE_VERSION = "20261120T090000Z-0000000"
# The front server's signed-out page, as plain as the contract describes it: the header's first
# line, the one sentence and Sign in with Onshape. The fake's own, standing in for the real one.
SIGNED_OUT_PAGE = (b'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>PenguinSlicer</title></head>'
                   b'<body><div class="brand">PenguinSlicer</div><p id="signed-out">You are signed out of PenguinSlicer.</p>'
                   b'<a href="/signin">Sign in with Onshape</a></body></html>')
# The sliced file answered by default for `GET /api/slices/<slice>/file`: a real one, made by Orca
# through the slice service (wizard/tests/sliced/README.md), under the example details' name.
SLICED = Path(__file__).resolve().parents[1] / "tests" / "sliced" / "spacer-1.gcode.3mf"


def example(name):
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


def choosing_example(name):
    """An example of choosing a printer, as the Node fake's `choosingExample` reads it: the one still
    to be built while it is there, then the one built, at the same path."""
    return example(f"to-be-built/{name}" if (EXAMPLES / "to-be-built" / name).exists() else name)


class stream:
    """A progress stream's answer: `chunks` (texts of server-sent events) written at once; then the
    stream is closed, or with `hold` left open until `release()` or the server's stop."""

    def __init__(self, *chunks, hold=False):
        self.chunks = chunks
        self.hold = hold
        self.released = threading.Event()

    def release(self):
        self.released.set()


class held:
    """An answer `(status, body)` that waits, unanswered, until `release()` or the server's stop:
    `arrived` is set when the request reaches the fake, so that a test sees the page while its
    request is on its way."""

    def __init__(self, status, body, headers=None):
        self.answer = (status, body, headers or {})
        self.arrived = threading.Event()
        self.released = threading.Event()

    def release(self):
        self.released.set()


def progress_event(report):
    return f"event: progress\nid: {report['sequence']}\ndata: {json.dumps(report)}\n\n"


def version_event(version):
    return f"event: version\ndata: {json.dumps({'version': version})}\n\n"


EXAMPLE_EVENTS = (EXAMPLES / "wizard-front" / "slice-events.txt").read_text(encoding="utf-8")


def error_report(code, **fields):
    """An error report in the contract's shape, with sentences the test makes up."""
    return {"code": code, "message": f"The fake front server's sentence of what happened for {code}.",
            "remedy": f"The fake front server's sentence of what to do for {code}.",
            "retryable": False, "detail": f"fake detail for {code}, never shown", **fields}


def part_record_of(path, body):
    """The part's record a front server answers for an upload: the example's, with the hash of the
    bytes sent and the units label of the query, and no warning; a test that wants a warning or a
    refusal scripts it."""
    units = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query).get("units", [None])[0]
    return {**example("wizard-front/part-record.json"), "sha256": hashlib.sha256(body).hexdigest(),
            "units": units, "warnings": []}


# ---- phase 4, inside Onshape's panel (contracts/onshape-front-server.md)

def box_stl(header=b"onshape part", size=(20.0, 10.0, 5.0)):
    """A binary STL of a box, as Onshape's export of a part gives one."""
    x, y, z = size
    corners = [(0, 0, 0), (x, 0, 0), (x, y, 0), (0, y, 0), (0, 0, z), (x, 0, z), (x, y, z), (0, y, z)]
    faces = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5),
             (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    data = header.ljust(80, b" ")[:80] + struct.pack("<I", len(faces))
    for face in faces:
        data += struct.pack("<3f", 0, 0, 0)
        for i in face:
            data += struct.pack("<3f", *corners[i])
        data += b"\x00\x00"
    return data


def part_answer(name="Shooter Hood Rib", units="in", data=None, sha256=None):
    """The answer to POST /api/onshape/parts for a part: the STL's bytes, its name percent-encoded
    as encodeURIComponent reads it back, its units and the SHA-256 the front server reckoned (by
    default the bytes'; a test gives another to make the page's hash differ)."""
    data = box_stl() if data is None else data
    return (200, data, {
        "X-PenguinSlicer-Part-Name": urllib.parse.quote(name, safe="-._~!*'()"),
        "X-PenguinSlicer-Part-Units": units,
        "X-PenguinSlicer-Part-Sha256": sha256 or hashlib.sha256(data).hexdigest(),
    })


# The Connect page and the small window's last page, as the contract fixes their markup; the text
# in angle brackets there is filled in here.
CONNECT_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>PenguinSlicer</title>
<meta name="penguinslicer-version" content="{version}">
<meta name="penguinslicer-page-id" content="{page_id}">{tags}
<link rel="stylesheet" href="/open/open.css"></head>
<body data-penguinslicer-page="connect">
<header><h1>PenguinSlicer</h1></header>
<main>
<p id="connect-message" hidden></p>
<p id="connect-remedy" hidden></p>
<p><button id="connect" type="button">Connect</button></p>
<p><a id="connect-tab" href="/app" target="_blank" rel="noopener" hidden>Open PenguinSlicer in its own tab</a></p>
</main>
<script type="module" src="/open/connect.js"></script>
</body></html>
"""
WINDOW_END_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>PenguinSlicer</title>
<link rel="stylesheet" href="/open/open.css"></head>
<body data-penguinslicer-page="window-end" data-outcome="{outcome}">
<header><h1>PenguinSlicer</h1></header>
<main>{sentences}</main>
{report}<script type="module" src="/open/window-end.js"></script>
</body></html>
"""
SIGNED_IN_SENTENCE = "You are signed in to PenguinSlicer. This window closes by itself."
PRESS_SENTENCE = "You are signed in to PenguinSlicer. Press Continue to go back to Onshape."
CONTINUE = '<p><button id="window-end-continue" type="button">Continue</button></p>'


def window_end_page(report=None, press=False):
    """The small window's last page: signed in (closed by a press when `press`), or failed with `report`."""
    if report is None and press:
        return WINDOW_END_PAGE.format(outcome="signed_in", sentences=f"<p>{PRESS_SENTENCE}</p>{CONTINUE}", report="")
    if report is None:
        return WINDOW_END_PAGE.format(outcome="signed_in", sentences=f"<p>{SIGNED_IN_SENTENCE}</p>", report="")
    sentences = "".join(f"<p>{html.escape(s)}</p>" for s in (report["message"], report["remedy"]))
    held = json.dumps(report).replace("<", "\\u003c")
    return WINDOW_END_PAGE.format(outcome="sign_in_failed", sentences=sentences,
                                  report=f'<script type="application/json" id="window-end-report">{held}</script>\n')


def _folded_key(item):
    # by name after case folding as the page folds it (upper then lower case), then by the name itself
    return (item["name"].upper().lower(), item["name"])


def built_in_default_answer(name=None):
    """The shape=new answer for an Onshape group with no differences, named `name` (the first of
    me.json's groups when none): the built-in default merged with nothing, its filaments sorted by
    name, no revision. The Node fake's builtInDefaultAnswer."""
    d = example("configuration-default-2.json")
    name = name if name is not None else example("wizard-front/me.json")["groups"][0]["name"]
    return {"configuration": {"format": 2, "upload_units": d["upload_units"], "download_printers": [],
                              "filaments": sorted(d["filaments"], key=_folded_key)},
            "differences": None, "default_version": d["default_version"], "name": name,
            "revision": None, "unusable": None}


def new_answer(configuration, name="6238 (Popcorn Penguins)", revision="r1"):
    """A configuration of the format 1 form (the contract's examples, a test's own) as the
    shape=new read answers it, for the tests written before the new form: each filament with an
    id of the built-in default's form of its place (`df1`, `df2`…) and its profiles' filament
    profile's alias as its catalog filament, each profile with an id (`df1p1`…) and the Layers
    whose Orca print settings the H2S 0.6 mm nozzle's row names (Medium for any other), its
    overrides and no filament changes. The colour, which the new form does not hold, is dropped."""
    row = example("slice-http/catalog-entries.json")["layers"]["Bambu Lab H2S 0.6 nozzle"]
    word = {row[w]: w for w in ("thin", "medium", "thick")}
    filaments = []
    for i, f in enumerate(configuration["filaments"], start=1):
        filaments.append({
            "id": f"df{i}", "name": f["name"], "catalog_filament": f["profiles"][0]["filament"].split(" @")[0],
            "profiles": [{"id": f"df{i}p{j}", "name": p["name"], "purpose": p.get("purpose", ""),
                          "layers": word.get(p.get("process"), "medium"), "overrides": dict(p.get("overrides", {})),
                          "filament_overrides": {}} for j, p in enumerate(f["profiles"], start=1)]})
    d = example("configuration-default-2.json")
    return {"configuration": {"format": 2, "upload_units": configuration.get("upload_units", "mm"), "download_printers": [],
                              "filaments": sorted(filaments, key=_folded_key)},
            "differences": None, "default_version": d["default_version"], "name": name, "revision": revision,
            "unusable": None}


def settings_table_2():
    """The table of settings in format 2 the fake answers: today's settings, each the format 2
    example also holds taken as that example gives it (its `follows_nozzle` among them), with the
    format 2 example's filament settings and catalog. The Node fake's settingsTable2."""
    today = example("settings-table.json")
    two = example("settings-table-2.json")
    of_two = {s["name"]: s for s in two["settings"]}
    return {"format": 2, "orca_version": today["orca_version"],
            "settings": [of_two.get(s["name"], s) for s in today["settings"]],
            "filament_settings": two["filament_settings"], "catalog": two["catalog"]}


def _other_printer_profile(alias):
    """As the real answer gives each filament's fits on every printer type and nozzle of the catalog,
    whatever was asked, some marked no_high_flow_form: a P1S profile with its High Flow fit marked.
    The Node fake's otherPrinterProfile."""
    return {"name": f"{alias} @BBL P1S", "fits": [
        {"printer": "Bambu Lab P1S 0.4 nozzle", "nozzle_flow": "standard"},
        {"printer": "Bambu Lab P1S 0.4 nozzle", "nozzle_flow": "high_flow", "no_high_flow_form": True}]}


def catalog_entries_for(request):
    """The catalog entries' answer to a request ({printers, filaments}) over today's catalog and
    the examples' rows of layers and process values. The Node fake's catalogEntriesFor."""
    today = example("settings-table.json")
    ex = example("slice-http/catalog-entries.json")
    known = {f["name"].split(" @")[0]: f for f in today["catalog"]["filaments"]}
    request = request if isinstance(request, dict) else {}
    asked = request.get("filaments") if isinstance(request.get("filaments"), list) else []
    printers = request.get("printers") if isinstance(request.get("printers"), list) else []
    filaments = []
    for alias in asked:
        if alias not in known:
            continue
        vendor, *material = alias.split(" ")
        profile = known[alias]
        filaments.append({"alias": alias, "vendor": vendor, "material": " ".join(material), "offered": True,
                          "profiles": [{"name": profile["name"], "fits": [
                              {"printer": p, "nozzle_flow": flow} for p in profile["printers"] for flow in ("standard", "high_flow")]},
                              _other_printer_profile(alias)]})
    layers = {p["printer"]: ex["layers"][p["printer"]] for p in printers if p.get("printer") in ex["layers"]}
    names = []
    for row in layers.values():
        for word in ("thin", "medium", "thick"):
            if row[word] not in names:
                names.append(row[word])
    values = {**ex["process_values"], **today["process_values"]}
    return {"format": ex["format"], "orca_version": ex["orca_version"], "filaments": filaments, "layers": layers,
            "processes": [p for p in ex["processes"] if p["name"] in names],
            "process_values": {n: values[n] for n in names if n in values},
            "lost": {"printers": [p.get("printer") for p in printers if p.get("printer") not in ex["layers"]],
                     "filaments": [a for a in asked if a not in known]}}


def configuration_name(group, otherwise=None):
    """The name of the configuration a request asks for in its header, as the front server answers it."""
    named = [c["name"] for c in choosing_example("wizard-front/me.json")["configurations"] if c["id"] == group]
    return named[0] if named else otherwise


def stage1_answer(method, path, configuration_unusable=False, body=b"", group=None, configuration_new=None):
    """The answers of stage 1 of the plan before other Onshape groups, as the Node fake gives them
    (its tests/fakes/front_server.js says why these defaults), or None for any other request.
    `configuration_new`, when a test sets it, is the shape=new answer of every read, under the name of
    the configuration asked."""
    route = path.split("?")[0]
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query)
    if method == "GET" and route == "/api/configuration" and query.get("shape") == ["new"]:
        if configuration_new is not None:
            return 200, {**configuration_new, "name": configuration_name(group, configuration_new.get("name"))}
        if configuration_unusable:
            return 200, example("wizard-front/configuration-unusable.json")
        return 200, built_in_default_answer(configuration_name(group))
    if method == "GET" and route == "/api/settings-table" and query.get("format") == ["2"]:
        return 200, settings_table_2()
    if method == "POST" and route == "/api/catalog/entries":
        try:
            request = json.loads(body or b"null")
        except ValueError:
            request = None
        return 200, catalog_entries_for(request)
    if method == "GET" and route == "/api/catalog/offered":
        return 200, example("slice-http/catalog-offered.json")
    if method == "POST" and route == "/api/profiles/check":
        # no problem by default: a test that wants the check's refusal scripts the slice service's
        # example (slice-http/profiles-check.json)
        return 200, {"problems": []}
    return None


# Stage 3 (unit 3A): the Node fake's CONFIGURATION_REFUSALS and stage3Step (tests/fakes/front_server.js
# says each answer), the configuration kept by tests_browser/fake_configuration.py.
CONFIGURATION_REFUSALS = {
    "configuration-invalid.json": 422, "configuration-save-unknown.json": 404,
    "configuration-file-invalid-rule.json": 422, "configuration-file-invalid-value.json": 422,
}
# The status and `retryable` of the front server's codes a stage 3 refusal may name (the Node fake's
# FRONT_CODES, the contract's table "The front server's error reports").
FRONT_STATUS = {
    "front.configuration_changed": (409, False), "front.configuration_invalid": (422, False),
    "front.slice_unreachable": (503, True), "front.state_bucket_unreachable": (503, True),
    "front.too_many_requests": (429, True), "front.bad_request": (400, False),
    "front.no_such_request": (404, False), "front.unexpected": (500, True),
}


def front_refusal(code):
    """(status, the front server's report of `code`), its status and `retryable` the contract's."""
    status, retryable = FRONT_STATUS[code]
    return status, error_report(code, retryable=retryable)


_HISTORY_ENTRY = re.compile(r"/api/configuration/history/([^/]+)")
_HISTORY_FILE = re.compile(r"/api/configuration/history/([^/]+)/file")
_ENTRY_ID = re.compile(r"[a-z0-9]{20}")


def _kept_refusal(status, body):
    if body["code"] == "front.configuration_save_unknown":
        return status, example("wizard-front/configuration-save-unknown.json")
    return front_refusal(body["code"])


def stage3_answer(server, method, path, body, group=None):
    """The answer of a stage 3 request, or None for any other."""
    route = path.split("?")[0]
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query)
    kept = server.kept
    if kept and method == "GET" and route == "/api/configuration" and query.get("shape") == ["new"]:
        answer = kept.answer()
        return 200, {**answer, "name": configuration_name(group, answer["name"])}
    if kept and method == "PUT" and route == "/api/configuration":
        status, answer = kept.save(parsed(body))
        return (200, answer) if status == 200 else _kept_refusal(status, answer)
    if method == "GET" and route == "/api/configuration/history":
        return 200, kept.history() if kept else example("wizard-front/configuration-history.json")
    found = _HISTORY_FILE.fullmatch(route)
    if method == "GET" and found:
        if kept:
            status, answer, headers = kept.file(found.group(1))
            return (200, answer, headers) if status == 200 else _kept_refusal(status, answer)
        if not _ENTRY_ID.fullmatch(found.group(1)):
            return front_refusal("front.bad_request")
        group = query.get("group", [example("wizard-front/me.json")["groups"][0]["id"]])[0]
        return 200, example("configuration-file.json"), {
            "Content-Disposition": f'attachment; filename="penguinslicer-{group}-2026-12-15.json"'}
    found = _HISTORY_ENTRY.fullmatch(route)
    if method == "GET" and found:
        if kept:
            status, answer = kept.entry(found.group(1))
            return (200, answer) if status == 200 else _kept_refusal(status, answer)
        if not _ENTRY_ID.fullmatch(found.group(1)):
            return front_refusal("front.bad_request")
        return 200, {**example("wizard-front/configuration-history-entry.json"), "entry": found.group(1)}
    if method == "POST" and route == "/api/configuration/file-preview":
        return 200, example("wizard-front/configuration-file-preview.json")
    if method == "GET" and route == "/api/filament-values":
        if server.filament_values_fail:
            return front_refusal("front.slice_unreachable")
        return 200, example("slice-http/filament-values.json")
    if method == "POST" and route == "/api/profiles/check":
        return 200, {"problems": server.profile_problems or []}
    return None


def printers_example(name):
    """One example of stage 2's page requests (contracts/examples/wizard-front/)."""
    return example(f"wizard-front/{name}")


# The status of each refusal example of stage 2, as the contract gives it: the Node fake's
# PRINTERS_REFUSALS.
PRINTERS_REFUSALS = {
    "printer-connector-name-taken.json": 409, "printer-name-taken.json": 409,
    "printer-name-invalid.json": 422, "printer-serial-invalid.json": 422,
    "printer-connector-unknown.json": 404, "printer-connector-offline.json": 409,
    "printer-nozzles-invalid.json": 422, "printer-values-no-answer.json": 504,
    "printer-values-needs-restart.json": 409,
    "printer-was-removed.json": 404, "printer-too-many-printers.json": 409,
    "printer-too-many-connectors.json": 409, "printer-send-printer-not-named.json": 409,
    "printer-pairing-retired.json": 404, "printer-send-model-cannot-be-sent-to.json": 409,
    "printer-send-plate-for-another-model.json": 409, "printer-send-storage-card-missing.json": 409,
    "printer-send-storage-card-problem.json": 409,
    "printer-camera-none.json": 409, "printer-camera-off.json": 409, "printer-picture-unknown.json": 404,
    "printer-picture-failed.json": 502, "printer-picture-format.json": 502,
}
_CONNECTOR_PATH = re.compile(r"/api/printer/connectors/d[0-9a-f]{16}")
_PRINTER_PATH = re.compile(r"/api/printer/printers/p[0-9a-f]{16}")
_VALUES_PATH = re.compile(r"/api/printer/printers/p[0-9a-f]{16}/values")
_PICTURES_PATH = re.compile(r"/api/printer/printers/p[0-9a-f]{16}/pictures")
_PICTURE_PATH = re.compile(r"/api/printer/printers/p[0-9a-f]{16}/pictures/i[0-9a-f]{16}")
#: The drawn picture the simulated printer's camera gives: H.264 a browser can decode, where the
#: contract's example shortens its data.
DRAWN_PICTURE = Path(__file__).resolve().parents[2] / "delivery" / "simulator" / "camera_picture.h264"


def camera_picture(**more):
    """The answer that gives a camera picture: the contract's example with the drawn picture's bytes."""
    data = base64.b64encode(DRAWN_PICTURE.read_bytes()).decode("ascii")
    return {**printers_example("printer-picture.json"), "data": data, **more}


def stage2_answer(method, path, body=b""):
    """The default answers of stage 2 of the plan before other Onshape groups (the contract's "To
    be built: several printers and other Bambu Lab models"), as the Node fake gives them (its
    tests/fakes/front_server.js says why), or None for any other request."""
    route = path.split("?")[0]
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query)
    # choosing a printer, as the Node fake answers it: the list over every configuration, and a
    # printer connector moved to the configuration the body names
    if method == "GET" and route == "/api/printers" and query.get("configurations") == ["all"]:
        return 200, choosing_example("wizard-front/printers-every-configuration.json")
    if method == "PATCH" and _CONNECTOR_PATH.fullmatch(route) and body:
        asked = json.loads(body)
        if "configuration" in asked:
            return 200, {**choosing_example("wizard-front/printer-connector-moved.json"),
                         "connector": route.rsplit("/", 1)[1], **asked}
    if method == "GET" and route == "/api/printers":
        return 200, printers_example("printers-for-plate.json" if query.get("slice") else "printers.json")
    if method == "POST" and route == "/api/printer/connectors":
        return 201, printers_example("printer-connector-paired.json")
    if _CONNECTOR_PATH.fullmatch(route) and method in ("PATCH", "DELETE"):
        return 200, printers_example("printer-connector-renamed.json" if method == "PATCH" else "printer-removed.json")
    if method == "POST" and route == "/api/printer/printers":
        return 202, printers_example("printer-add-accepted.json")
    if _PRINTER_PATH.fullmatch(route) and method in ("PATCH", "DELETE"):
        return 200, printers_example("printer-updated.json" if method == "PATCH" else "printer-removed.json")
    if method == "GET" and _VALUES_PATH.fullmatch(route):
        return 200, printers_example("printer-values.json")
    if method == "POST" and _PICTURES_PATH.fullmatch(route):
        return 202, printers_example("printer-picture-asked.json")
    if method == "GET" and _PICTURE_PATH.fullmatch(route):
        return 200, camera_picture()
    return None


def choosing_answer(server, method, path):
    """Who the user is and their configurations, choosing a printer: each configuration with the
    printer types for download the fake's own configuration holds, so that the two reads agree. A
    front server of before (`before` or `printers_before`) knows no configuration but the group's:
    `GET /api/me` without them, `GET /api/configurations` refused. None for any other request."""
    if method != "GET":
        return None
    route = path.split("?")[0]
    of_before = server.before or server.printers_before
    if route == "/api/me" and of_before:
        me = choosing_example("wizard-front/me.json")
        return 200, {"user": me["user"], "groups": me["groups"]}
    if route == "/api/configurations":
        if of_before:
            return 404, error_report("front.no_such_request")
        listed = choosing_example("wizard-front/configurations.json")["configurations"]
        first = example("wizard-front/me.json")["groups"][0]["id"]
        served = server.kept.answer() if server.kept else server.configuration_new
        downloads = served["configuration"]["download_printers"] if served else []
        return 200, {"configurations": [{**c, "download_printers": downloads if c["id"] == first else []} for c in listed]}
    return None


def default_answer(method, path, body=b""):
    route = path.split("?")[0]
    if method == "GET" and route == "/api/me":
        return 200, choosing_example("wizard-front/me.json")
    if method == "GET" and route == "/api/configuration":
        return 200, {"configuration": example("configuration-default.json"), "source": "default",
                     "name": "PenguinSlicer default", "revision": None}
    if method == "PUT" and route == "/api/configuration":
        return 200, example("wizard-front/configuration-written.json")
    if method == "GET" and route == "/api/settings-table":
        return 200, example("settings-table.json")
    if method == "POST" and route == "/api/parts":
        return 201, part_record_of(path, body)
    if method == "POST" and route == "/api/slices":
        return 202, example("wizard-front/slice-accepted.json")
    if method == "GET" and route.startswith("/api/slices/") and route.endswith("/summary"):
        return 200, example("wizard-front/slice-summary.json")
    if method == "GET" and route.startswith("/api/slices/") and route.endswith("/file"):
        name = example("wizard-front/slice-summary.json")["sliced_file"]["file"]
        return 200, SLICED.read_bytes(), {"Content-Disposition": f'attachment; filename="{name}"'}
    if method == "GET" and route.startswith("/api/slices/") and route.count("/") == 3:
        return 200, example("wizard-front/slice-done.json")
    if method == "POST" and route in ("/api/reports/failure", "/api/reports/drawing"):
        return 204, None
    if method == "POST" and route == "/api/onshape/parts":
        return part_answer()
    return 404, error_report("front.no_such_request")


class QuietServer(ThreadingHTTPServer):
    """A browser that closes a tab drops the connections it kept, some in the middle of an answer:
    that is the end of a connection, not a fault to print."""

    def handle_error(self, request, client_address):
        if not isinstance(sys.exception(), ConnectionError):
            super().handle_error(request, client_address)


class FakeFrontServer:
    def __init__(self, dist, version=None, printer=False, extra_origin=None, panel_lines_s=None,
                 before=False, configuration_unusable=False, printers_before=False, pairing_retired=None,
                 keeps_configuration=False, profile_problems=None, filament_values_fail=False):
        # Stage 3 (the module's docstring): the configuration kept, what the check answers, the
        # filament values failing, and the refusals a test asked for with `refuse_configuration`.
        self.kept = None
        self.configuration_refusals = []
        self.profile_problems = profile_problems
        self.filament_values_fail = filament_values_fail
        # Stage 1 (the module's docstring): a front server of before, and the unusable form of
        # the merged configuration; both attributes a test may set later.
        self.before = before
        # Stage 2 (the module's docstring): a front server of stage 1, the pairing routes retired,
        # and the refusals a test asked for with `refuse_printers`.
        self.printers_before = printers_before
        # retired by default for a front server of now, which pairs from the Printers section; a
        # front server of stage 1 or before answers the pairing routes as built
        self.pairing_retired = not (before or printers_before) if pairing_retired is None else pairing_retired
        self.printers_refusals = []
        self.configuration_unusable = configuration_unusable
        # The shape=new answer of every read when a test sets it (`new_answer(...)` makes one from
        # a configuration of the format 1 form); the built-in default when None.
        self.configuration_new = None
        self.newer_version = version or VERSION
        version = version or (BEFORE_VERSION if before else VERSION)
        # Phase 4, inside Onshape's panel: `extra_origin` is the fake Onshape's page's origin (the
        # front server's PENGUIN_ONSHAPE_EXTRA_ORIGIN), allowed to frame the pages and written into
        # them; `panel_lines_s` the seconds between the page's batches of lines
        # (PENGUIN_PANEL_LINES_S). Every load of `/` with in=onshape gets a page id, kept in
        # `page_ids`; without a sign-in it is the Connect page. `/signin?window=1` answers the small
        # window's last page, failed with `window_report` when a test sets one.
        self.extra_origin = extra_origin
        self.panel_lines_s = panel_lines_s
        self.page_ids = []
        self.lines = []                 # each batch of POST /api/onshape/lines: (its headers, its body)
        self.lock = threading.Lock()
        if keeps_configuration:
            self.keep_configuration()
        self.lines_arrived = threading.Condition(self.lock)   # told of each batch, for a test to wait on
        self.request_arrived = threading.Condition(self.lock)  # told of each request recorded (until_body)
        self.window_report = None
        # the printer's requests (phase 5), and each delivery job's open streams: a queue each,
        # fed the job's reports, ended by the final one, by a restart or by the stop
        self.printer = FakePrinter(error_report) if printer else None
        self.delivery_streams = {}
        if self.printer:
            self.printer.on_report = self._to_streams
        self.dist = Path(dist)
        self.version = version
        self.page = (self.dist / "index.html").read_text(encoding="utf-8").replace(PLACEHOLDER, version)
        self.requests = []
        self.request_headers = []
        self.bodies = []                # (method, path, the request's body as bytes)
        self.files = {}                 # path: bytes, served to a test's own fetch (a part's STL file)
        self.scripts = {}
        self.stopping = threading.Event()        # set at the stop, which ends every stream held open
        self.held = []
        self.printer_gate = None                 # hold_printer_status(): the next GET /api/printer waits on it
        # True once a deploy has replaced the page files: this release's assets are answered 404,
        # as the new front server answers a name it does not have
        self.assets_gone = False
        # The sign-in, as the real front server keeps it: off until a test turns it on with
        # `new_cookie_key()`, which makes every cookie set before unreadable, as a front server
        # restarted on one machine with no cookie key given does. Then a request without the
        # current cookie is answered 401 front.not_signed_in (`/` sends the browser on the trip),
        # and `/signin` sets the cookie and sends the browser back to `return`.
        self.sign_in_required = False
        self.cookie = "0"
        # The cookie reaches the page's own loading but none of its requests (a browser that sends it
        # with the tab's navigation and withholds it from the page's fetches): every /api/ request is
        # answered 401 front.not_signed_in, while `/signin` and the page load as usual, so the page's
        # trip comes back still not signed in.
        self.withhold_cookie = False
        # How the small window's cookie is marked: as on one machine, or as hosted ("SameSite=None;
        # Secure"), which a browser sends to a page inside another site when it sends any.
        self.same_site = "SameSite=Lax"
        # The front server's check of the wizard's mark, from phase 3: a changing request without
        # `X-PenguinSlicer-Wizard: 1` is answered 403 front.not_from_wizard. BELIEVED: the
        # contract's rule, built by the front server's own lane; the joined run shows it.
        self.checks_mark = True
        server = self

        class Handler(BaseHTTPRequestHandler):
            # Connections kept, as the real front server keeps them: the page opens with about 200
            # requests, and a connection and a thread for each was most of a page load. Each answer
            # goes out whole, in one write, so that no small write waits for the last one's receipt.
            protocol_version = "HTTP/1.1"
            disable_nagle_algorithm = True
            wbufsize = -1

            def handle_any(self, method):
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else b""
                with server.lock:
                    server.requests.append(self.path)
                    server.request_headers.append((method, self.path, {k.lower(): v for k, v in self.headers.items()}))
                    server.bodies.append((method, self.path, body))
                    server.request_arrived.notify_all()
                    # a request refused for its sign-in never reaches the route, so it takes no
                    # scripted answer: the answer waits for the request made again after the trip
                    refused = server.sign_in_required and not self.signed_in() and not self.path.startswith("/signin")
                    queue = None if refused else server.scripts.get((method, self.path.split("?")[0]))
                    scripted = queue.pop(0) if queue else None
                    test_file = server.files.get(self.path) if method == "GET" else None
                if test_file is not None:
                    self.answer(200, "application/octet-stream", test_file)
                    return
                route = self.path.split("?")[0]
                query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
                if method == "GET" and route.startswith("/open/"):
                    # The small scripts of the Connect page and the small window's last page, from
                    # the build's open/ folder, with no sign-in (phase 4).
                    name = route.removeprefix("/open/")
                    found = server.dist / "open" / name
                    if "/" not in name and found.is_file():
                        self.answer(200, TYPES.get(found.suffix, "application/octet-stream"), found.read_bytes(),
                                    cache="no-cache", headers={"X-Content-Type-Options": "nosniff"})
                    else:
                        self.json(404, error_report("front.no_such_request"))
                    return
                if method == "POST" and route == "/api/onshape/lines":
                    # The page's lines, signed in or not, never 401 (phase 4): kept for the test.
                    if server.checks_mark and self.headers.get("X-PenguinSlicer-Wizard") != "1":
                        self.json(403, error_report("front.not_from_wizard"))
                        return
                    page_id = self.headers.get("X-PenguinSlicer-Page-Id") or ""
                    try:
                        batch = json.loads(body)
                    except ValueError:
                        batch = None
                    if len(page_id) != 36 or not isinstance(batch, dict) or not batch.get("lines"):
                        self.json(400, error_report("front.bad_request"))
                        return
                    with server.lines_arrived:
                        server.lines.append(({k.lower(): v for k, v in self.headers.items()}, batch))
                        server.lines_arrived.notify_all()
                    self.answer(204, "application/json", b"")
                    return
                if method == "GET" and self.path.startswith("/signin") and query.get("window") == ["1"]:
                    # The trip in the small window (phase 4), the development identity's: the small
                    # window's last page, signed in with its cookie, or failed with the test's report.
                    report = server.window_report
                    if report is not None:
                        self.answer(401, TYPES[".html"], window_end_page(report).encode("utf-8"), page=True)
                    else:
                        self.answer(200, TYPES[".html"], window_end_page(press=query.get("press") == ["1"]).encode("utf-8"), page=True, headers={
                            "Set-Cookie": f"penguinslicer={server.cookie}; HttpOnly; Path=/; {server.same_site}"})
                    return
                if method == "GET" and route == "/" and query.get("in") == ["onshape"]:
                    # Inside Onshape's panel (phase 4): a page id for every load, written into the
                    # page answered; without a sign-in, the Connect page.
                    page_id = str(uuid.uuid4())
                    with server.lock:
                        server.page_ids.append(page_id)
                    tags = f'\n<meta name="penguinslicer-page-id" content="{page_id}">'
                    if server.extra_origin:
                        tags += f'\n<meta name="penguinslicer-onshape-extra-origin" content="{server.extra_origin}">'
                    if server.panel_lines_s:
                        tags += f'\n<meta name="penguinslicer-panel-lines-s" content="{server.panel_lines_s}">'
                    if server.sign_in_required and not self.signed_in():
                        page = CONNECT_PAGE.format(version=server.version, page_id=page_id, tags=tags)
                    else:
                        version_tag = f'<meta name="penguinslicer-version" content="{server.version}">'
                        page = server.page.replace(version_tag, version_tag + tags, 1)
                    self.answer(200, TYPES[".html"], page.encode("utf-8"), page=True)
                    return
                if method == "GET" and self.path.startswith("/signin"):
                    # The development identity's trip: its cookie at once, and back to `return`.
                    back = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("return", ["/"])[0]
                    cookie = server.cookie
                    self.answer(302, "text/plain", b"", headers={
                        "Location": back if back.startswith("/") and not back.startswith("//") else "/",
                        "Set-Cookie": f"penguinslicer={cookie}; HttpOnly; Path=/; SameSite=Lax"})
                    return
                if method == "GET" and self.path == "/signed-out":
                    # The front server's plain page after Sign out (the contract's `GET /signed-out`).
                    self.answer(200, TYPES[".html"], SIGNED_OUT_PAGE, page=True)
                    return
                if method == "POST" and self.path == "/api/signout":
                    # Ends the sign-in, signed in or not: the cookie removed.
                    if server.checks_mark and self.headers.get("X-PenguinSlicer-Wizard") != "1":
                        self.json(403, error_report("front.not_from_wizard"))
                        return
                    self.json(200, example("wizard-front/signout.json"), {
                        "Set-Cookie": "penguinslicer=; HttpOnly; Path=/; SameSite=Lax; Max-Age=0"})
                    return
                if server.checks_mark and method in ("POST", "PUT", "PATCH", "DELETE") and self.headers.get("X-PenguinSlicer-Wizard") != "1":
                    self.json(403, error_report("front.not_from_wizard"))
                    return
                if server.withhold_cookie and self.path.startswith("/api/"):
                    self.json(401, error_report("front.not_signed_in"))
                    return
                if server.sign_in_required and not self.signed_in():
                    if method == "GET" and self.path.split("?")[0] == "/app":
                        self.answer(302, "text/plain", b"", headers={
                            "Location": "/signin?return=" + urllib.parse.quote(self.path, safe="")})
                    else:
                        self.json(401, error_report("front.not_signed_in"))
                    return
                if method == "GET" and self.path == "/app":
                    self.answer(200, TYPES[".html"], server.page.encode("utf-8"), page=True)
                    return
                if method == "GET" and self.path.startswith("/assets/"):
                    name = self.path.removeprefix("/assets/")
                    asset = server.dist / "assets" / name
                    if "/" not in name and asset.is_file() and not server.assets_gone:
                        self.answer(200, TYPES.get(asset.suffix, "application/octet-stream"), asset.read_bytes(),
                                    cache="private, max-age=31536000, immutable")
                    else:
                        self.json(404, error_report("front.no_such_request"))
                    return
                route = self.path.split("?")[0]
                if scripted is None and server.printer:
                    # stage 2 (the module's docstring): a refusal asked for, the pairing routes
                    # retired, then the printers list, the six writes and the fetch
                    with server.lock:
                        found = next((r for r in server.printers_refusals
                                      if r[0] == method and r[1] == route), None)
                        if found is not None:
                            server.printers_refusals.remove(found)
                    if found is not None:
                        self.json(PRINTERS_REFUSALS[found[2]], printers_example(found[2]))
                        return
                    if server.pairing_retired and route == "/api/printer/pairing" and method in ("POST", "DELETE"):
                        self.json(404, printers_example("printer-pairing-retired.json"))
                        return
                    if stage2_answer(method, self.path) is not None:
                        if server.before or server.printers_before:
                            self.json(404, error_report("front.no_such_request"))
                        elif not self.headers.get("X-PenguinSlicer-Group"):
                            self.json(403, error_report("front.group_not_allowed"))
                        else:
                            self.json(*stage2_answer(method, self.path, body))
                        return
                if scripted is None and server.printer and route.startswith("/api/printer"):
                    gate = None
                    if method == "GET" and route == "/api/printer":
                        with server.lock:
                            gate, server.printer_gate = server.printer_gate, None
                            if gate is not None:
                                server.held.append(gate)
                                if server.stopping.is_set():
                                    gate.release()
                    if gate is not None:
                        gate.arrived.set()
                        gate.released.wait()
                    lower = {k.lower(): v for k, v in self.headers.items()}
                    with server.lock:
                        printer = server.printer.answer(method, self.path, lower, body)
                    if printer and printer[0] == "stream":
                        self.delivery_stream(printer[1])
                        return
                    if printer:
                        self.json(printer[1], printer[2], printer[3])
                        return
                if scripted is None and method == "GET" and route.startswith("/api/slices/") and route.endswith("/events"):
                    scripted = stream(EXAMPLE_EVENTS)
                if isinstance(scripted, stream):
                    self.stream(scripted)
                    return
                if isinstance(scripted, held):
                    with server.lock:
                        server.held.append(scripted)
                        if server.stopping.is_set():
                            scripted.release()
                    scripted.arrived.set()
                    scripted.released.wait()
                    scripted = scripted.answer
                if scripted is None and not server.before:
                    # stage 3 (the module's docstring): a refusal asked for, then its routes
                    with server.lock:
                        refused = next((r for r in server.configuration_refusals if r[0] == method and r[1] == route), None)
                        if refused is not None:
                            server.configuration_refusals.remove(refused)
                        if refused is not None:
                            refusal = refused[2]
                            scripted = (CONFIGURATION_REFUSALS[refusal], example(f"wizard-front/{refusal}")) \
                                if refusal in CONFIGURATION_REFUSALS else front_refusal(refusal)
                        else:
                            scripted = stage3_answer(server, method, self.path, body, self.headers.get("X-PenguinSlicer-Group"))
                if scripted is None and not server.before:
                    scripted = stage1_answer(method, self.path, server.configuration_unusable, body,
                                             self.headers.get("X-PenguinSlicer-Group"), server.configuration_new)
                if scripted is None:
                    scripted = choosing_answer(server, method, self.path)
                answer = scripted if scripted is not None else default_answer(method, self.path, body)
                status, content, *rest = answer
                if isinstance(content, bytes):
                    self.answer(status, "application/octet-stream", content, headers=rest[0] if rest else {})
                else:
                    self.json(status, content, rest[0] if rest else {})

            def signed_in(self):
                cookies = [c.strip() for c in (self.headers.get("Cookie") or "").split(";")]
                return f"penguinslicer={server.cookie}" in cookies

            def stream(self, answer):
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("X-PenguinSlicer-Version", server.version)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.flush()
                try:
                    for chunk in answer.chunks:
                        self.wfile.write(chunk.encode("utf-8"))
                        self.wfile.flush()
                    if answer.hold:
                        with server.lock:
                            server.held.append(answer)
                            if server.stopping.is_set():
                                answer.release()
                        answer.released.wait()
                except (BrokenPipeError, ConnectionResetError):
                    pass
                self.close_connection = True

            def delivery_stream(self, delivery_id):
                """A delivery job's stream: the version and its latest report at once, then each
                report fed, until the final one, a restart or the stop."""
                with server.lock:
                    report = server.printer.snapshot(delivery_id)
                    feed = None
                    if report["state"] not in FINAL and not server.stopping.is_set():
                        feed = queue.Queue()
                        server.delivery_streams.setdefault(delivery_id, []).append(feed)
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("X-PenguinSlicer-Version", server.version)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.flush()
                try:
                    self.wfile.write((version_event(server.version) + progress_event(report)).encode("utf-8"))
                    self.wfile.flush()
                    while feed is not None:
                        item = feed.get()
                        if item[0] != "report":
                            break
                        self.wfile.write(progress_event(item[1]).encode("utf-8"))
                        self.wfile.flush()
                        if item[1]["state"] in FINAL:
                            break
                except (BrokenPipeError, ConnectionResetError):
                    pass
                finally:
                    if feed is not None:
                        with server.lock:
                            open_ = server.delivery_streams.get(delivery_id, [])
                            if feed in open_:
                                open_.remove(feed)
                self.close_connection = True

            def do_GET(self):
                self.handle_any("GET")

            def do_POST(self):
                self.handle_any("POST")

            def do_PUT(self):
                self.handle_any("PUT")

            def do_DELETE(self):
                self.handle_any("DELETE")

            def do_PATCH(self):
                self.handle_any("PATCH")

            def json(self, status, body, headers=None):
                data = b"" if body is None else json.dumps(body).encode("utf-8")
                self.answer(status, "application/json", data, headers=headers or {})

            def answer(self, status, content_type, body, page=False, cache="no-store", headers=None):
                self.send_response(status)
                if body or status != 204:
                    self.send_header("Content-Type", content_type)
                    self.send_header("Content-Length", str(len(body)))
                self.send_header("X-PenguinSlicer-Version", server.version)
                self.send_header("Cache-Control", "private, no-cache" if page else cache)
                for name, value in (headers or {}).items():
                    self.send_header(name, value)
                if page:
                    policy = CONTENT_SECURITY_POLICY
                    if server.extra_origin:
                        policy = policy.replace("frame-ancestors 'self'", f"frame-ancestors 'self' {server.extra_origin}")
                    self.send_header("Content-Security-Policy", policy)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self.httpd = QuietServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}/"
        # A short poll, so that shutting the server down at the end of a test is quick.
        self.thread = threading.Thread(target=self.httpd.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)

    def new_cookie_key(self):
        """Every cookie set so far becomes unreadable, and the sign-in is required from now on."""
        with self.lock:
            self.sign_in_required = True
            self.cookie = str(int(self.cookie) + 1)

    def script(self, method, path, *answers):
        with self.lock:
            self.scripts.setdefault((method, path), []).extend(answers)

    def until_body(self, holds):
        """Waits for the event of a request arriving whose (method, path, body) makes `holds` true,
        and returns every recorded (method, path, body); a request the page sends after what a test
        can see on the page (a report sent once a redraw is told) is waited for here, never read at
        once."""
        def recorded():
            seen = [f"{m} {p} {b[:80]!r}" if m == "POST" else f"{m} {p}" for m, p, b in self.bodies]
            return f"a request that has not arrived; recorded: {seen}"
        with waiting_for(recorded), self.request_arrived:
            self.request_arrived.wait_for(lambda: any(holds(*b) for b in self.bodies))
            return list(self.bodies)

    def until_asked(self, path, times):
        """Waits until `path` (without its query) has been asked for `times` times in all; the
        times it has been. For a request that nothing on the page waits for."""
        def asked():
            return sum(1 for p in self.requests if p.split("?")[0] == path)
        with waiting_for(lambda: f"{path} asked for {times} times; so far {asked()}"), self.request_arrived:
            self.request_arrived.wait_for(lambda: asked() >= times)
            return asked()

    def refuse_printers(self, method, path, file):
        """The next `method` request to `path` (stage 2's routes) is refused with that refusal
        example, at the status the contract gives it."""
        if file not in PRINTERS_REFUSALS:
            raise ValueError(f"{file} is not a refusal of stage 2's routes")
        with self.lock:
            self.printers_refusals.append((method, path, file))

    # ---- stage 3 (unit 3A): the configuration kept, the Node fake's methods of the same names

    def keep_configuration(self, differences=None):
        """From now on the Onshape group's configuration is kept, starting from `differences` as
        another user's save; gives the KeptConfiguration (its add_entry adds a test's entry)."""
        me = example("wizard-front/me.json")
        kept = KeptConfiguration(example("configuration-default-2.json"), me["groups"][0]["id"],
                                 me["groups"][0]["name"], me["user"]["name"], differences)
        with self.lock:
            self.kept = kept
        return kept

    def save_first(self, differences, by="Sam Rivera", at=None, save=None, lines=None):
        """Another user's save, written now, the configuration kept from now on if it was not."""
        kept = self.kept or self.keep_configuration()
        with self.lock:
            return kept.save_first(differences, by=by, at=at, save=save, lines=lines)

    def refuse_configuration(self, method, path, refusal):
        """The next `method` request to `path` is refused with a refusal example of stage 3
        (CONFIGURATION_REFUSALS) or the front server's report of a code (FRONT_STATUS)."""
        if refusal not in CONFIGURATION_REFUSALS and refusal not in FRONT_STATUS:
            raise ValueError(f"{refusal} is neither a refusal example of stage 3 nor a front server's code")
        with self.lock:
            self.configuration_refusals.append((method, path, refusal))

    def serve_as_before(self, on=True):
        """From now on a front server of before (on) or the newer one (off), its answers' version
        with it; the page's own HTML keeps the version it was made with."""
        with self.lock:
            self.before = on
            self.version = BEFORE_VERSION if on else self.newer_version

    # ---- the printer (with printer=True)

    def set_printer(self, body):
        """The body GET /api/printer answers ({"printer": …}), until a pairing or an unpairing sets it."""
        with self.lock:
            self.printer.printer = body

    def hold_printer_status(self):
        """The next GET /api/printer waits, unanswered, until the gate this returns is released (or
        the server stops); it then answers the body set at that moment. The gate's `arrived` is set
        when the request reaches the fake."""
        gate = stream(hold=True)
        gate.arrived = threading.Event()
        with self.lock:
            self.printer_gate = gate
        return gate

    def set_mine(self, body):
        """The body GET /api/printer/mine answers ({"live", "last_print"})."""
        with self.lock:
            self.printer.mine = body

    def set_delivery(self, delivery_id, report, slice=None, sent_at="2026-11-28T18:12:30Z", kept=None):
        """A delivery job known to the fake, with its latest report; `slice` the slice job it uses,
        and `kept` the sliced_file_kept its final report names (by default, one the fake makes up)."""
        with self.lock:
            self.printer.deliveries[delivery_id] = {"report": report, "slice": slice, "sent_at": sent_at, "kept": kept}

    def offer_code(self, code):
        """A pairing code a connector offers, besides the example files' B6MQDN77."""
        with self.lock:
            self.printer.offered.add(code)

    def feed_delivery(self, delivery_id, report):
        """A delivery job's new report, sent on each of its open streams; a final one ends them."""
        with self.lock:
            self.printer.feed(delivery_id, report)

    def refuse(self, kind, code, retry_after=None):
        """The next request of `kind` (printer-codes.json's kinds) is refused with `code`."""
        with self.lock:
            self.printer.refusals.append((kind, code, retry_after))

    @property
    def refusals(self):
        with self.lock:
            return list(self.printer.refusals)

    def restart(self, sequence):
        """A restart of the front server: every progress stream held open is ended, and each
        delivery job's report goes on from `sequence`, its print's figures left out."""
        with self.lock:
            for feeds in self.delivery_streams.values():
                for feed in feeds:
                    feed.put(("cut",))
            self.delivery_streams = {}
            for answer in self.held:
                answer.release()
            self.held = []
            self.printer.restart(sequence)

    def _to_streams(self, delivery_id, report):
        # told under the lock, by the model, of each new report
        for feed in self.delivery_streams.get(delivery_id, []):
            feed.put(("report", report))

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        with self.lock:
            self.stopping.set()
            for feeds in self.delivery_streams.values():
                for feed in feeds:
                    feed.put(("end",))
            for answer in self.held:
                answer.release()
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join()
