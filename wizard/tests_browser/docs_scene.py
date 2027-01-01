"""The scene of the documentation's pictures (make -C wizard docs-pictures, tests_browser/docs_pictures.py):
one made-up world that answers every request a pictured screen makes, and refuses any other.

Everything a picture can show of people, Onshape groups, printers, printer connectors, serial
numbers, addresses and times is this module's own: the user Sam Rivera and the other user Alex Chen
of the Onshape group Quillmont Makers (and a second Onshape group, Fernwick Print Lab, for the configuration area's menu
of configurations), the printer connector Shop with the printers Shop H2S and Lab P1S, IP addresses
in 192.0.2.0/24, serial numbers and access codes of letters that spell nothing, the parts bracket
and pulley, and a clock fixed at Tue 2026-12-15 10:30 in America/Los_Angeles. No contract example
and no fake default reaches a picture (but the words of a paused printer's warning, `waits_on_a_warning`): the fake front server's own answers are never asked
(`attach`), and a request this scene does not answer is recorded in `unanswered` and refused, which
refuses the picture.

What the scene takes from elsewhere is the product's own data, never a person's: the built-in
default configuration (`contracts/examples/configuration-default-2.json`, the default PenguinSlicer
ships) kept by the browser suite's `KeptConfiguration`, so that a save is answered as the front
server answers it; the table of settings, the catalog's entries and the offered list worked out by
the slice service's own code from its committed profile catalog (`slice_catalog`); one catalog
filament's values from the slice service's example (`slice-http/filament-values.json`), since the
code that works them out needs the slice service's whole environment; the sentences of the error
reports read from the front server's and the slice service's code; and a sliced file Orca made of a
hex spacer (`wizard/tests/sliced/spacer-1.gcode.3mf`), which the layer preview draws whatever the
parts are, since a sliced file of the scene's parts needs the real Orca.

A picture's reach puts the scene in the state its screen needs through the methods below (a print
going on, a last ending, a printer that cannot be connected to, another user's save first), or
queues a one-off answer with `once(method, route, answer)`.
"""
import ast
import copy
import datetime
import hashlib
import importlib.util
import json
import re
import struct
import sys
import threading
import urllib.parse
from pathlib import Path

from tests_browser.fake_configuration import KeptConfiguration, parsed
from tests_browser.fake_front_server import EXAMPLES, camera_picture, printers_example, progress_event, version_event
from tests_browser.fake_front_server import VERSION as VERSION_OF_SCENE   # the streams name the fake's: no reload

WIZARD = Path(__file__).resolve().parent.parent
#: The browser's clock in every picture: Tue 2026-12-15 10:30 in TIME_ZONE.
NOW = datetime.datetime(2026, 12, 15, 18, 30, tzinfo=datetime.timezone.utc)
TIME_ZONE = "America/Los_Angeles"

USER = {"id": "9b41d7e2c6a05f38e1d2c4a7", "name": "Sam Rivera"}
OTHER_USER = "Alex Chen"
GROUP = {"id": "7c3e9a51d2b04f68a1e2c3d4", "name": "Quillmont Makers"}
SECOND_GROUP = {"id": "3e8b1f6a0c9d2e47b5a6f1c2", "name": "Fernwick Print Lab"}

CONNECTOR_ID = "d4a7c2e9f1b3058d6"
CONNECTOR_NAME = "Shop"
H2S = {"id": "p7e3a9c1d5f20b846", "name": "Shop H2S", "model": "Bambu Lab H2S",
       "serial": "QXJWZKVTMPRBHDNL", "address": "192.0.2.41", "access_code": "KVQZXWJM",
       "nozzles": [{"diameter_mm": 0.6, "flow": "high_flow"}, {"diameter_mm": 0.4, "flow": "standard"}],
       "standing": "seen"}
P1S = {"id": "p1c8f4b2a6e90d357", "name": "Lab P1S", "model": "Bambu Lab P1S",
       "serial": "WZXQJMKVRTBPLHND", "address": "192.0.2.57", "access_code": "ZMQXWVKJ",
       "nozzles": [{"diameter_mm": 0.4, "flow": "standard"}],
       "standing": "believed"}
PRINTERS = (H2S, P1S)
#: The printer connector's code, a made-up hash, and its build time.
CONNECTOR_CODE = {"code_of": "a1b2c3d4e5f6", "build_time": "2026-12-14T17:00:00Z", "outdated": False}

PARTS = {
    "bracket": EXAMPLES / "parts" / "bracket.stl",
    "pulley": EXAMPLES / "parts" / "real" / "pulley-v3.stl",
}
SLICED_FILE = WIZARD / "tests" / "sliced" / "spacer-1.gcode.3mf"
#: The sliced file's layers (wizard/tests/sliced/README.md): the summary and the print say the same.
LAYERS = 13
SLICE_ID = "5c2e8a1f"
SLICED_NAME = "bracket_pulley-20261215-1024.gcode.3mf"
DELIVERY_ID = "j3e7a1c94"

#: Every name of a person, an Onshape group, a printer and a printer connector this scene holds.
NAMES = frozenset({USER["name"], OTHER_USER, GROUP["name"], SECOND_GROUP["name"], CONNECTOR_NAME,
                   H2S["name"], P1S["name"]})
#: Every serial number this scene holds, with the end a printer's row shows.
SERIALS = frozenset({p["serial"] for p in PRINTERS} | {p["serial"][-4:] for p in PRINTERS})
#: Every IP address this scene holds.
ADDRESSES = frozenset({p["address"] for p in PRINTERS})


def iso(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def ago(minutes):
    return iso(NOW - datetime.timedelta(minutes=minutes))


def person(name, you=None):
    """A person as the printer's answers name one: `you` when it is the user."""
    return {"name": name, "you": name == USER["name"] if you is None else you}


def printer_object(p, **fields):
    """The printer object of the scene's printer `p`, free and nothing printed lately, in the
    contract's shape (every field of a printer of `GET /api/printers`)."""
    body = {
        "state": "free", "name": p["name"], "pairing": "complete", "silent_for_s": None,
        "silent_at_least": None, "current": None, "last_print": None, "connector": dict(CONNECTOR_CODE),
        "nozzle": dict(p["nozzles"][0]), "filament_sources": None, "for_plate": None, "id": p["id"],
        "serial_end": p["serial"][-4:], "address_source": {"found_by": "typed", "age_s": None, "by": None},
        "connector_os": "Windows", "paired": {"by": person(OTHER_USER), "at": "2026-12-08T17:05:00Z"},
        "outage": None, "followed": None, "connection_change": None, "last_ending": None,
        "printer_notice": None, "printer_connector": {"id": CONNECTOR_ID, "name": CONNECTOR_NAME},
        "model": p["model"], "kind": "bambu", "nozzles": copy.deepcopy(p["nozzles"]), "revision": 3,
        "model_standing": p["standing"], "printer_warnings": [],
        # the P1 family's camera is one PenguinSlicer cannot read
        "camera": {"can_ask": True, "why": None} if p is H2S else None,
    }
    body.update(fields)
    return body


def connector_object(**fields):
    body = {"id": CONNECTOR_ID, "name": CONNECTOR_NAME, "revision": 2, "state": "online", "silent_for_s": None,
            "silent_at_least": None, "connector_os": "Windows", "adds": {"prusa": "yes"},
            "paired": {"by": person(OTHER_USER), "at": "2026-12-08T16:58:00Z"}, "connector": dict(CONNECTOR_CODE)}
    body.update(fields)
    return body


def printing_progress(percent=61, layer=8, total_layers=LAYERS, remaining_min=24, sequence=88):
    """A delivery job's report while the printer prints the user's parts."""
    return {"job": DELIVERY_ID, "state": "running", "stage": "printing", "stage_label": "Printing",
            "fraction": percent / 100, "elapsed_s": 2280.0, "expected_s": 3720.0, "sequence": sequence,
            "file": SLICED_NAME, "printer_stage": "printing", "printer_stage_label": "Printing",
            "printer_stages_seen": ["heating_bed", "leveling_bed", "heating_nozzle", "printing"],
            "percent": percent, "layer": layer, "total_layers": total_layers, "remaining_min": remaining_min}


def stl_measure(data):
    """A binary STL's count of triangles and the size of its bounding box, as the front server
    measures a part; (0, [0, 0, 0]) for bytes that are not one."""
    if len(data) < 84:
        return 0, [0.0, 0.0, 0.0]
    count = struct.unpack_from("<I", data, 80)[0]
    if len(data) < 84 + 50 * count or count == 0:
        return 0, [0.0, 0.0, 0.0]
    low, high = [float("inf")] * 3, [float("-inf")] * 3
    for i in range(count):
        corners = struct.unpack_from("<9f", data, 84 + 50 * i + 12)
        for k in range(9):
            axis = k % 3
            low[axis] = min(low[axis], corners[k])
            high[axis] = max(high[axis], corners[k])
    return count, [round(high[a] - low[a], 3) for a in range(3)]


def summary():
    """The sliced file's summary: two parts of the scene, three instances, on Shop H2S."""
    return {"file": SLICED_NAME, "instances": 3, "print_time_s": 3720.0, "filament_m": 6.84,
            "filament_g": 20.71, "layer_count": LAYERS, "warnings": [], "part_warnings": [], "material": "PETG",
            "nozzle_diameter_mm": 0.6, "nozzle_flow": "high_flow", "printer_model": "Bambu Lab H2S",
            "filament_id": "GFG99", "filament_profile": "Generic PETG @BBL H2S"}


def sliced_file():
    ended = NOW - datetime.timedelta(minutes=2)
    return {"slice": SLICE_ID, "file": SLICED_NAME, "size_bytes": SLICED_FILE.stat().st_size, "summary": summary(),
            "slice_ended_at": iso(ended), "expires_at": iso(ended + datetime.timedelta(hours=2)),
            "expires_in_s": 7080}


def slice_progress(state="done", fraction=None, sequence=40):
    if state == "done":
        return {"job": SLICE_ID, "state": "done", "sequence": sequence, "elapsed_s": 48.2, "expected_s": 70,
                "sliced_file": sliced_file()}
    return {"job": SLICE_ID, "state": "running", "stage": "generating_infill", "stage_label": "Generating infill",
            "fraction": fraction if fraction is not None else 0.42, "elapsed_s": 29.0, "expected_s": 70,
            "sequence": sequence}


def history_entries():
    """The History's four entries, newest first."""
    return [
        {"entry": "m4k8q2x7c1v5n9b3z6wt", "at": "2026-12-15T17:52:10Z", "by": {"name": USER["name"]}, "kind": "save",
         "put_back": None, "has_document": True,
         "lines": [{"what": "profile_layers", "how": "changed", "name": "Structural", "filament": "PETG", "value": "thick"}]},
        {"entry": "t9c3m6x1q8k4v2n7b5zp", "at": "2026-12-14T21:15:44Z", "by": {"name": OTHER_USER}, "kind": "printers",
         "put_back": None, "has_document": False,
         "lines": [{"what": "printer", "how": "added", "name": P1S["name"], "connector_name": CONNECTOR_NAME}]},
        {"entry": "h2v7k5q9m3x8c1n6b4zr", "at": "2026-12-14T18:40:02Z", "by": {"name": OTHER_USER}, "kind": "save",
         "put_back": None, "has_document": True,
         "lines": [{"what": "filament", "how": "added", "name": "PLA", "profiles": ["Standard"]}]},
        {"entry": "default2026121400001", "at": "2026-12-14", "by": {"name": "PenguinSlicer"}, "kind": "default",
         "put_back": None, "has_document": False,
         "lines": [{"what": "filament", "how": "added", "name": "G-Flex PETG", "profiles": ["Standard"]}]},
    ]


def front_report(code, detail="made up by the documentation's scene"):
    """The front server's error report of `code`, its sentences read from the front server's own
    table (front/src/penguin_front/errors.py), so a picture shows the product's words."""
    path = WIZARD.parent / "front" / "src" / "penguin_front" / "errors.py"
    spec = importlib.util.spec_from_file_location("docs_scene_front_errors", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    row = module.FRONT_REPORTS[code]
    return {"code": code, "message": row["message"], "remedy": row["remedy"], "retryable": row["retryable"],
            "detail": detail}


def _slice_source(name):
    return ast.parse((WIZARD.parent / "slice" / "src" / "penguin_slice" / name).read_text(encoding="utf-8"))


def _slice_constant(name, constant):
    """A string constant of the slice service's module `name`, read from its source."""
    for node in ast.walk(_slice_source(name)):
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == constant for t in node.targets):
            return ast.literal_eval(node.value)
    raise LookupError(f"{constant} is not in slice/src/penguin_slice/{name}")


def _slice_remedy(code):
    """The remedy of `code` in the slice service's table of codes (errors.py), the last string of its row."""
    for node in ast.walk(_slice_source("errors.py")):
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if isinstance(key, ast.Constant) and key.value == code and isinstance(value, ast.Tuple):
                    return ast.literal_eval(value.elts[-1])
    raise LookupError(f"{code} is not in slice/src/penguin_slice/errors.py")


_CATALOG = {}


def slice_catalog():
    """The slice service's own profile catalog and table of settings (slice/src/penguin_slice/),
    read once: the table of settings in format 2, the process values and the offered list, as its
    catalog's routes answer them. The browser suite's fakes hold a sample of these (one printer type,
    three filaments); the pictures show the product's own lists."""
    if not _CATALOG:
        source = str(WIZARD.parent / "slice" / "src")
        if source not in sys.path:
            sys.path.insert(0, source)
        from penguin_slice import catalog, settings_table as stored
        loaded = catalog.load_catalog()
        _CATALOG.update(module=catalog, catalog=loaded, values=catalog.process_values(),
                        table=catalog.format_2_table(loaded, stored.load().data),
                        offered=catalog.offered_answer(loaded))
    return _CATALOG


def settings_table():
    return copy.deepcopy(slice_catalog()["table"])


def catalog_entries(request):
    """The answer of POST /api/catalog/entries, as the slice service works it out."""
    c = slice_catalog()
    if not isinstance(request, dict) or not isinstance(request.get("printers"), list) \
            or not isinstance(request.get("filaments"), list):
        return None
    return c["module"].entries_answer(c["catalog"], {k: request[k] for k in ("printers", "filaments", "process_names")
                                                     if k in request}, c["values"])


def configuration_file():
    """The file Download gives of the History's newest save, as Put back from a file reads it."""
    entry = history_entries()[0]
    return {"kind": "penguinslicer_configuration", "format": 1, "group": GROUP["id"], "group_name": GROUP["name"],
            "entry": entry["entry"], "at": entry["at"], "by": entry["by"],
            "default_version": _default_configuration()["default_version"],
            "differences": {"format": 2, "saved": {"save": entry["entry"], "by": entry["by"], "at": entry["at"]},
                            "filaments": {"changed": [{"id": "dpetg", "profiles": {"changed": [
                                {"id": "dpetgstruct", "layers": "thick"}]}}]}}}


def _default_configuration():
    return json.loads((EXAMPLES / "configuration-default-2.json").read_text(encoding="utf-8"))


_VALUES_PATH = re.compile(r"/api/printer/printers/(p[0-9a-f]{16})/values")
_PICTURE_PATH = re.compile(r"/api/printer/printers/p[0-9a-f]{16}/pictures(/i[0-9a-f]{16})?")
_SLICE_PATH = re.compile(r"/api/slices/([0-9a-z]+)(?:/(summary|events|file))?")
_DELIVERY_PATH = re.compile(r"/api/printer/deliveries/([0-9a-z]+)(?:/(events))?")
_ENTRY_PATH = re.compile(r"/api/configuration/history/([a-z0-9]{20})(?:/(file))?")


class Stream:
    """A progress stream's answer: `events` written at once, then held open until the scene stops."""

    def __init__(self, *events):
        self.events = events


class Scene:
    """The made-up world's state, changed by a picture's reach, and its answers."""

    def __init__(self):
        self.lock = threading.Lock()
        self.stopped = threading.Event()
        self.unanswered = []                 # each request the scene does not answer: "METHOD path"
        self.groups = [dict(GROUP)]
        self.kept = KeptConfiguration(_default_configuration(), GROUP["id"], GROUP["name"], USER["name"])
        self.printers = [printer_object(H2S), printer_object(P1S)]
        self.paused_on = {}                  # what a print going on adds while it waits on a warning
        self.connectors = [connector_object()]
        self.additions = []
        self.mine = {"live": None, "last_print": None}
        self.delivery = None                 # the user's delivery job's report, when a print goes on
        self.slice = slice_progress()        # what the slice's stream tells: done by default
        self.history = history_entries()
        self.part_refusals = {}              # a part's SHA-256: (status, error report) its upload meets
        self.answers = {}                    # (method, route): [answers], each used once

    # ---- the states a reach puts the scene in

    def printer(self, name):
        return next(p for p in self.printers if p["name"] == name)

    def print_going_on(self, percent=61):
        """Shop H2S prints the user's parts, sent from this page's Send step."""
        progress = printing_progress(percent=percent)
        self.delivery = progress
        current = {"from_penguinslicer": True, "sender": person(USER["name"]), "description": "3 instances of bracket and pulley",
                   "delivery": DELIVERY_ID, "sent_at": ago(38), "print": DELIVERY_ID, "stop_offered": True,
                   "print_stop": None, "percent": percent, "sent_percent": None, "layer": progress["layer"],
                   "total_layers": progress["total_layers"], "remaining_min": progress["remaining_min"],
                   "printer_stages_seen": progress["printer_stages_seen"], "printer_fault": None,
                   "at_the_printer": None, "stale": False, "stale_age_s": None}
        self.printer(H2S["name"]).update({"state": "printing", "current": current,
                                          "followed": {"age_s": 2280}})
        self.mine = {"live": {"id": DELIVERY_ID, "slice": SLICE_ID, "sent_at": ago(38), "ended_at": None,
                              "progress": progress}, "last_print": None}
        if self.paused_on:
            current.update(self.paused_on)
            self.printer(H2S["name"])["state"] = "waiting_for_person"
            progress.update({"stage": "waiting_for_person", "stage_label": "Waiting for a person",
                             "printer_fault": self.paused_on["printer_fault"]})

    def waits_on_a_warning(self):
        """A print sent from here on is paused on a warning about the build plate, in the words of the
        contract's example, which are the printer's and the relay's own and name nobody."""
        current = printers_example("printer-warning-bed.json")["printer"]["current"]
        self.paused_on = {k: current[k] for k in ("printer_fault", "at_the_printer", "pause_warning")}

    def other_printing(self, name=P1S["name"], percent=27):
        """Another user's print on a printer."""
        self.printer(name).update({"state": "printing", "current": {
            "from_penguinslicer": True, "sender": person(OTHER_USER), "description": "6 instances of pulley",
            "delivery": "j8b2d6f01", "sent_at": ago(52), "print": "j8b2d6f01", "stop_offered": False,
            "print_stop": None, "percent": percent, "sent_percent": None, "layer": 31, "total_layers": 114,
            "remaining_min": 71, "printer_stages_seen": ["heating_bed", "printing"], "printer_fault": None,
            "at_the_printer": None, "stale": False, "stale_age_s": None}})

    def last_ending(self, minutes=25):
        """Shop H2S free after the user's print finished `minutes` ago: news on the icon."""
        ended = ago(minutes)
        self.printer(H2S["name"]).update({"state": "free", "current": None, "last_print": {
            "sender": person(USER["name"]), "description": "3 instances of bracket and pulley", "delivery": DELIVERY_ID,
            "sent_at": ago(minutes + 62), "ended_at": ended, "ended": "done", "stopped_by": None, "error": None,
            "printer_fault": None, "layer": LAYERS, "total_layers": LAYERS}, "last_ending": {
            "id": DELIVERY_ID, "ended": "done", "from_penguinslicer": True, "sender": person(USER["name"]),
            "description": "3 instances of bracket and pulley", "delivery": DELIVERY_ID, "stopped_by": None,
            "printer_fault": None, "layer": LAYERS, "total_layers": LAYERS, "ended_at": ended,
            "ended_after": ago(minutes) if minutes else ended, "ended_age_s": minutes * 60}})

    def not_connected(self):
        """Shop H2S cannot be connected to: the printer refused the access code."""
        self.printer(H2S["name"]).update({"state": "unreachable", "nozzle": None, "camera": None, "outage": {
            "case": "access_code_rejected", "case_age_s": 25, "lost_at": ago(9), "lost_at_least": False,
            "last_message_from": "run", "tries": 41, "last_try_age_s": 20, "last_try_took_s": 0,
            "last_reason": "access_code", "rejected_age_s": 20, "ports": {"status_port": "open", "file_port": "open"},
            "ping": "not_read", "ping_ms": None, "device": "not_read",
            "computer": {"address_now": None, "address_then": None, "same_network": None, "same_router": None},
            "other_serial_end": None, "search": {"age_s": 480, "addresses": 254, "found": False}}})

    def slice_running(self, fraction=0.42):
        self.slice = slice_progress("running", fraction)

    def slice_fails_with_a_gap(self):
        """The slice fails: Orca finds nothing to print between two heights of bracket #1 (the slice
        service's slice.empty_layers, its sentences read from the slice service's code)."""
        message = _slice_constant("slicer.py", "EMPTY_LAYERS_MESSAGE").format(instance="bracket #1", low="4.2", high="5.6")
        self.slice = {"job": SLICE_ID, "state": "failed", "stage": "slicing", "stage_label": "Slicing", "fraction": 0.6,
                      "elapsed_s": 21.0, "expected_s": 70, "sequence": 20, "error": {
                          "code": "slice.empty_layers", "message": message,
                          "where": {"height_mm": 4.2, "instance": "bracket #1", "stage": "slicing"},
                          "remedy": _slice_remedy("slice.empty_layers"), "retryable": False,
                          "detail": "made up by the documentation's scene", "action": "enable_supports"}}

    def no_printers(self):
        self.printers, self.connectors = [], []

    def two_groups(self):
        self.groups = [dict(GROUP), dict(SECOND_GROUP)]

    def save_first(self, differences, by=OTHER_USER):
        """Another user's save, written now: the page's next save meets a conflict."""
        with self.lock:
            return self.kept.save_first(differences, by=by, at=iso(NOW - datetime.timedelta(minutes=1)))

    def once(self, method, route, answer):
        """The next `method` request to `route` (no query) meets `answer`, (status, body[, headers])."""
        with self.lock:
            self.answers.setdefault((method, route), []).append(answer)

    def stop(self):
        self.stopped.set()

    # ---- the answers

    def configurations(self):
        """The user's configurations: their own, then each Onshape group's."""
        return [{"id": USER["id"], "name": "Only me"}, *copy.deepcopy(self.groups)]

    def names(self):
        """Every name the scene holds (a person's, an Onshape group's, a printer's, a printer
        connector's), as the picture check reads them."""
        return NAMES | {g["name"] for g in self.groups} | {p["name"] for p in self.printers}

    def answer(self, method, path, body=b"", headers=None):
        """The scene's answer to a request: (status, body[, headers]) with the body a dict sent as
        JSON, bytes, None (no body) or a Stream; or None when the scene does not answer it, which
        is recorded in `unanswered`."""
        found = self._answer(method, path, body or b"", {k.lower(): v for k, v in (headers or {}).items()})
        if found is None:
            with self.lock:
                self.unanswered.append(f"{method} {path}")
        return found

    def _answer(self, method, path, body, headers):
        route = path.split("?")[0]
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query)
        with self.lock:
            queued = self.answers.get((method, route))
            if queued:
                return queued.pop(0)
        if method == "POST" and route in ("/api/reports/failure", "/api/reports/drawing"):
            return 204, None
        if method == "GET" and route == "/api/me":
            return 200, {"user": dict(USER), "groups": copy.deepcopy(self.groups),
                         "configurations": self.configurations(), "last_printer": None}
        if method == "GET" and route == "/api/configurations":
            # the scene keeps one configuration's contents, the Onshape group's
            with self.lock:
                downloads = self.kept.answer()["configuration"]["download_printers"]
            return 200, {"configurations": [{**c, "download_printers": downloads if c["id"] == GROUP["id"] else []}
                                            for c in self.configurations()]}
        if method == "GET" and route == "/api/configuration" and query.get("shape") == ["new"]:
            asked = headers.get("x-penguinslicer-group")
            name = next((c["name"] for c in self.configurations() if c["id"] == asked), GROUP["name"])
            with self.lock:
                return 200, {**self.kept.answer(), "name": name}
        if route.startswith("/api/configuration") or route in (
                "/api/settings-table", "/api/catalog/entries", "/api/catalog/offered", "/api/profiles/check",
                "/api/filament-values"):
            return self._configuration(method, route, query, body)
        if route.startswith("/api/printer"):
            return self._printer(method, route, query, body)
        if route == "/api/parts" and method == "POST":
            return self._part(path, body, headers)
        if route.startswith("/api/slices"):
            return self._slice(method, route)
        return None

    def _configuration(self, method, route, query, body):
        if method == "PUT" and route == "/api/configuration":
            with self.lock:
                status, answer = self.kept.save(parsed(body))
            if status == 200:
                return 200, answer
            if answer.get("code") == "front.configuration_changed":
                return 409, front_report("front.configuration_changed")
            return None
        if method == "GET" and route == "/api/configuration/history":
            return 200, {"entries": copy.deepcopy(self.history)}
        found = _ENTRY_PATH.fullmatch(route)
        if method == "GET" and found and found.group(2) is None:
            [entry] = [e for e in self.history if e["entry"] == found.group(1) and e["has_document"]] or [None]
            return (200, {"entry": entry["entry"], "differences": {
                "format": 2, "saved": {"save": entry["entry"], "by": entry["by"], "at": entry["at"]}}}) if entry else None
        if method == "POST" and route == "/api/configuration/file-preview":
            filaments = sorted({f["name"] for f in self.kept.answer()["configuration"]["filaments"]})
            profiles = sum(len(f["profiles"]) for f in self.kept.answer()["configuration"]["filaments"])
            return 200, {"filaments": filaments, "profiles": profiles}
        if method == "GET" and route == "/api/settings-table" and query.get("format") == ["2"]:
            return 200, settings_table()
        if method == "POST" and route == "/api/catalog/entries":
            answer = catalog_entries(parsed(body))
            return (200, answer) if answer is not None else None
        if method == "GET" and route == "/api/catalog/offered":
            return 200, copy.deepcopy(slice_catalog()["offered"])
        if method == "POST" and route == "/api/profiles/check":
            return 200, {"problems": []}
        if method == "GET" and route == "/api/filament-values":
            # the import's presets are for the H2S's 0.4 mm nozzle, whose values are an example of their own
            imported = query.get("printer") == ["Bambu Lab H2S 0.4 nozzle"] and query.get("nozzle_flow") == ["standard"]
            folder = "slicer-import" if imported else "slice-http"
            return 200, json.loads((EXAMPLES / folder / "filament-values.json").read_text(encoding="utf-8"))
        return None

    def _printer(self, method, route, query, body):
        if method == "GET" and route == "/api/printers":
            printers = copy.deepcopy(self.printers)
            if query.get("slice"):
                for p in printers:
                    fits = p["model"] == "Bambu Lab H2S"
                    p["for_plate"] = {"print_from": {"kind": "external"}, "send_allowed": fits,
                                      "refusal": None if fits else {
                                          "code": "delivery.plate_for_another_model",
                                          "message": f"These parts were sliced for a Bambu Lab H2S, and {p['name']} is a {p['model']}.",
                                          "remedy": f"Slice them again for {p['name']}, then send.", "retryable": False,
                                          "detail": "the sliced file's printer model differs"},
                                      "warnings": []}
            found = {"printers": printers, "connectors": copy.deepcopy(self.connectors),
                     "additions": copy.deepcopy(self.additions), "removed": []}
            if query.get("configurations") == ["all"]:
                # every printer, printer connector and addition of the scene is the Onshape group's
                for listed in found.values():
                    for item in listed:
                        item["configuration"] = GROUP["id"]
            return 200, found
        if method == "GET" and route == "/api/printer":
            if not self.printers:
                return 200, {"printer": None}
            first = {k: v for k, v in self.printers[0].items()
                     if k not in ("id", "printer_connector", "model", "nozzles", "revision")}
            return 200, {"printer": first}
        if method == "GET" and route == "/api/printer/mine":
            found = copy.deepcopy(self.mine)
            if query.get("configurations") == ["all"]:
                for job in (found["live"], found["last_print"]):
                    if job:
                        job["configuration"] = GROUP["id"]
            return 200, found
        found = _VALUES_PATH.fullmatch(route)
        if method == "GET" and found:
            [p] = [p for p in PRINTERS if p["id"] == found.group(1)] or [None]
            return (200, {"serial": p["serial"], "address": p["address"], "access_code": p["access_code"]}) if p else None
        found = _PICTURE_PATH.fullmatch(route)
        if found and method == ("GET" if found.group(1) else "POST"):
            # the simulated printer's drawn picture: nothing of a real room
            return (200, camera_picture()) if found.group(1) else (202, printers_example("printer-picture-asked.json"))
        found = _DELIVERY_PATH.fullmatch(route)
        if method == "GET" and found and found.group(1) == DELIVERY_ID and self.delivery:
            if found.group(2) == "events":
                return 200, Stream(version_event(VERSION_OF_SCENE), progress_event(self.delivery))
            return 200, {"progress": dict(self.delivery)}
        if method == "POST" and route == "/api/printer/deliveries":
            # the send of the user's parts to Shop H2S: accepted, and printing at once in the scene
            self.print_going_on()
            return 202, {"delivery": {"id": DELIVERY_ID, "slice": SLICE_ID, "sent_at": ago(38), "ended_at": None,
                                      "progress": dict(self.delivery)}}
        if method == "POST" and route == "/api/printer/connectors":
            return 201, {"connector": CONNECTOR_ID}
        if method == "POST" and route == "/api/printer/printers":
            return 202, {"addition": "c5e1a9d3f7b20c486", "printer": "p9d3b7f1a5c20e864"}
        return None

    def _part(self, path, body, headers):
        units = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query).get("units", ["mm"])[0]
        refusal = self.part_refusals.get(hashlib.sha256(body).hexdigest())
        if refusal is not None:
            return refusal
        triangles, size = stl_measure(body)
        scale = 25.4 if units == "in" else 1.0
        return 201, {"sha256": hashlib.sha256(body).hexdigest(), "units": units,
                     "measurements": {"triangles": triangles, "size_mm": [round(s * scale, 3) for s in size],
                                      "volume_mm3": 0.0},
                     "warnings": []}

    def _slice(self, method, route):
        if method == "POST" and route == "/api/slices":
            return 202, {"slice": {"id": SLICE_ID, "plate_id": "8a3c1e5f-2b7d-4c9e-a1f3-6d2b8e4c0a71",
                                   "submission_id": "e4b2c8a6-1f3d-4e7a-9c5b-0d8f2a6e4c13",
                                   "progress": {"job": SLICE_ID, "state": "queued", "ahead": 0, "stage": "queued",
                                                "stage_label": "Waiting for the slicer", "elapsed_s": 0,
                                                "expected_s": 70, "sequence": 1}}}
        found = _SLICE_PATH.fullmatch(route)
        if method != "GET" or not found or found.group(1) != SLICE_ID:
            return None
        what = found.group(2)
        if what == "events":
            return 200, Stream(version_event(VERSION_OF_SCENE), progress_event(self.slice))
        if what == "summary":
            return 200, {"sliced_file": sliced_file()}
        if what == "file":
            return 200, SLICED_FILE.read_bytes(), {"Content-Disposition": f'attachment; filename="{SLICED_NAME}"'}
        return 200, {"progress": dict(self.slice)}


def attach(server, scene):
    """Puts `scene` in front of the fake front server `server` (before it starts): every request
    under /api/ is answered by the scene alone, and one it does not answer is refused with 404 and
    recorded; the page's own files are served by the fake as usual."""
    base = server.httpd.RequestHandlerClass

    class SceneHandler(base):
        def handle_any(self, method):
            if not self.path.startswith("/api/"):
                return base.handle_any(self, method)
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length) if length else b""
            with server.lock:
                server.requests.append(self.path)
                server.bodies.append((method, self.path, body))
            answer = scene.answer(method, self.path, body, dict(self.headers.items()))
            if answer is None:
                self.json(404, {"code": "front.no_such_request", "message": "The scene does not answer this.",
                                "remedy": "Add it to the scene.", "retryable": False, "detail": self.path})
                return
            status, content, *rest = answer
            headers = rest[0] if rest else {}
            if isinstance(content, Stream):
                self.scene_stream(content)
            elif isinstance(content, bytes):
                self.answer(status, "application/octet-stream", content, headers=headers)
            elif content is None:
                self.answer(status, "application/json", b"", headers=headers)
            else:
                self.json(status, content, headers)

        def scene_stream(self, content):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("X-PenguinSlicer-Version", server.version)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            try:
                for event in content.events:
                    self.wfile.write(event.encode("utf-8"))
                self.wfile.flush()
                scene.stopped.wait()
            except (BrokenPipeError, ConnectionResetError):
                pass
            self.close_connection = True

    server.httpd.RequestHandlerClass = SceneHandler
    return server
