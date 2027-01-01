"""The page's reports about itself (README-details.md, "The page's reports about itself";
contracts/wizard-front-server.md, "The page's reports about itself").

`POST /api/reports/failure` and `POST /api/reports/drawing` each write one log line,
component `wizard` (`failure_report`, `drawing_report`), and answer `204` with no body.

- A report comes from a browser like any other request, so only the contract's fields are
  written, in its order: each string cut to its length, each enumerated value checked
  against its list. A required field missing, of the wrong kind, or off its list is
  refused `400` `front.bad_request`; an optional field of the wrong kind is dropped;
  anything else the report carries is dropped. A drawing summary of the Layout view drops
  the fields that go only with the Preview step.
- It needs a signed-in user. The group is written when the page names one of the user's;
  a report is never refused for its group, and one naming another is written without it.
  The page's version is written when `X-PenguinSlicer-Page` has the version's form.
- Each page is held to `REPORTS_PER_PAGE_PER_MINUTE` reports in any minute, counted for the
  signed-in user and the report's `page`, and each user to `REPORTS_PER_USER_PER_MINUTE`
  whatever pages they name (the page's id is the browser's to choose); past either, `429`
  `front.too_many_reports`, which the page drops. A refused report is not counted.
- The help overlay's two lines (`screen_help_opened`, `screen_help_link_followed`) are a
  family of their own: counted on `SCREEN_HELP_LINES_PER_PAGE_PER_HOUR` and
  `SCREEN_HELP_LINES_PER_USER_PER_HOUR` over an hour instead, so they never cost a failure
  report its place, and a report never costs them theirs.
"""

import math
import re

from flask import Response, request

from .answers import json_body
from .context import context
from .errors import FrontError
from .identity import GROUP_HEADER, signed_in
from .ratelimit import RateLimit
from .version import is_version

#: Reports one page may send in any minute (*proposed*).
REPORTS_PER_PAGE_PER_MINUTE = 6
#: Reports one user may send in any minute, whatever page they name (*proposed*): the page's
#: id is the browser's to choose, so the limit for each page alone limits no user. Five
#: pages at their six.
REPORTS_PER_USER_PER_MINUTE = 30
#: The longest `page` written (*proposed*: the contract gives no length; a page's random id
#: is a UUID of 36 characters).
PAGE_CHARS = 64
#: The largest report read (*proposed*): a whole report with its longest strings is under
#: 2 kB, so a body larger than this is no honest report and is refused before it is read.
MAX_REPORT_BYTES = 16_384
_SHA256 = re.compile(r"[0-9a-f]{64}")

WHAT = ("part_not_drawable", "storage_refused", "storage_cleared", "drawing_context_lost",
        "layout_failed", "page_failed", "loop_guard_tripped", "printer_case_shown",
        "last_ending_badge_shown", "last_ending_seen", "source_chosen", "printer_chosen",
        "catalog_lost_shown", "printer_type_none", "config_file_chosen",
        "config_history_downloaded", "camera_picture_not_shown", "slicer_presets_read",
        "screen_help_opened", "screen_help_link_followed")
#: The help overlay's two lines (contracts/wizard-front-server.md, "The user documentation",
#: "The page's help lines"): a help text opened, with whether the page is in
#: Onshape's panel, and its link followed, with the documentation page it opens. Notes, counted
#: on a limit of their own (`SCREEN_HELP_LINES_PER_PAGE_PER_HOUR` for a page,
#: `SCREEN_HELP_LINES_PER_USER_PER_HOUR` for a user), never on the reports'.
SCREEN_HELP_OPENED, SCREEN_HELP_LINK_FOLLOWED = "screen_help_opened", "screen_help_link_followed"
SCREEN_HELP_LINES = (SCREEN_HELP_OPENED, SCREEN_HELP_LINK_FOLLOWED)
#: A page load sends each line at most once per help id: 38 for its 19 help texts (*proposed*).
SCREEN_HELP_LINES_PER_PAGE_PER_HOUR = 40
#: Five pages' worth, whatever pages one user names (*proposed*).
SCREEN_HELP_LINES_PER_USER_PER_HOUR = 200
HELP_ID = re.compile(r"[a-z0-9-]{1,40}")
DOCS_PAGE = re.compile(r"(?=.{1,64}$)[a-z0-9]+(?:-[a-z0-9]+)*")
#: The page's line of stage 3 before other Onshape groups (contracts/wizard-front-server.md,
#: "The page's line when a file is chosen for Put back from a file"): how a press of Put back from a
#: file ended, the file's size and whether the page could read it, never its name or contents, so
#: that the first use inside Onshape's panel shows whether the chooser opened there.
CONFIG_FILE_CHOSEN = "config_file_chosen"
CHOOSER_ENDS = ("file", "cancelled", "no_answer")
FILE_READS = ("configuration", "not_json", "not_configuration", "too_large", "unreadable")
#: The page's line when a History entry's file is downloaded (contracts/wizard-front-server.md,
#: "The page's line when a History entry's file is downloaded"): the entry's id and nothing of
#: the file, so that the first use inside Onshape's panel shows a Download was pressed.
CONFIG_HISTORY_DOWNLOADED = "config_history_downloaded"
HISTORY_ENTRY = re.compile(r"[a-z0-9]{20}")
#: The page's lines of several printers and the wider catalog (contracts/wizard-front-server.md,
#: "To be built: several printers and other Bambu Lab models", the page's lines): a user picking
#: another printer or printer type, the catalog's lost names shown, and a printer for which no
#: printer type and nozzle can be sliced.
PRINTER_CHOSEN, CATALOG_LOST_SHOWN, PRINTER_TYPE_NONE = \
    "printer_chosen", "catalog_lost_shown", "printer_type_none"
PRINTER_ID = re.compile(r"p[0-9a-f]{16}")
#: The page's line when a camera picture arrived and could not be shown (contracts/wizard-front-server.md,
#: "The page's line when a camera picture cannot be shown"): its printer, its id and why. Never the picture.
CAMERA_PICTURE_NOT_SHOWN = "camera_picture_not_shown"
CAMERA_PICTURE_ID = re.compile(r"i[0-9a-f]{16}")
NOT_SHOWN_REASONS = ("browser", "format", "damaged")
#: The page's line when files of Bambu Studio or Orca Slicer were read for the import
#: (contracts/wizard-front-server.md, "The page's line when presets are read"): counts, the
#: program and the names of settings not taken, never a file's or a preset's name.
SLICER_PRESETS_READ = "slicer_presets_read"
SLICER_PROGRAMS = ("bambu_studio", "orca_slicer")
SLICER_COUNTS = {
    "file_kinds": ("json", "zip", "bbscfg", "bbsflmt", "orca_printer", "orca_filament", "other"),
    "file_faults": ("kind", "unreadable", "damaged", "locked", "too_large", "empty"),
    "presets": ("process", "filament", "printer", "other"),
    "offered": ("process", "filament"),
    "refused": ("printer", "parent", "no_parent", "not_a_preset"),
}
SLICER_VERSION = re.compile(r"\d{1,3}(?:\.\d{1,3}){1,3}", re.ASCII)
SETTING_NAME = re.compile(r"[a-z][a-z0-9_]{0,63}")
MAX_SETTINGS_NOT_TAKEN = 100
CHOSEN_WHERE = ("settings", "send")
CHOSEN_OUTCOMES = ("same_slice", "slice_again", "lay_out", "change_settings", "kept_slice",
                   "download_only", "redrawn", "wait_for_swap", "slice_instead")
NOZZLE_FLOWS = ("standard", "high_flow")
TYPE_NONE_REASONS = ("model_not_known", "model_not_in_catalog", "nozzle_not_in_catalog",
                     "printer_type_and_nozzle_not_offered")
#: The most names of each kind a `catalog_lost_shown` line keeps, and their length
#: (*proposed*: a configuration holds at most 20 filaments, and Orca's names are short).
LOST_NAMES, LOST_NAME_CHARS = 50, 120
#: The page's line when a user picks, on the Send step, a filament source other than the one
#: preselected (contracts/wizard-front-server.md, "The page's line when a user picks another
#: filament source"): the place shown as preselected (or null), the place picked and the
#: slice job's id.
SOURCE_CHOSEN = "source_chosen"
SLICE_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
#: The page's lines for an ending (contracts/wizard-front-server.md, "The page's lines for an
#: ending"): when it first draws an ending's badge, and when the user has seen the ending;
#: each with the ending's id and how it ended, one of the three that can be news.
ENDING_LINES = ("last_ending_badge_shown", "last_ending_seen")
ENDING_ID = re.compile(r"j[0-9a-f]{8}|e[0-9a-f]{16}")
NEWS_ENDED = ("done", "failed", "stopped")
#: The page's line when it first shows a case's text (contracts/wizard-front-server.md, "The
#: page's line when it shows a case"), and the cases it may name.
CASE_SHOWN = "printer_case_shown"
PRINTER_CASES = ("connector_offline", "access_code_rejected", "connected_no_status",
                 "connector_computer_moved", "other_device", "blocked_on_computer",
                 "printer_not_accepting", "no_answer", "not_known",
                 # the tenth, of several printers: a connector of before the release
                 "connector_needs_restart",
                 # a Prusa's two
                 "connector_lacks_kind", "prusalink_without_printer")
#: Each `what`'s kind, for Sentry (docs/specs/2026-12-15-sentry-design-details.md, the table
#: of the page's `what`): a failure the user can act on (a line), the service's (an error),
#: the loop guard's own row, or a note (nothing).
KIND_CAN_ACT_ON, KIND_SERVICE, KIND_OWN_ROW, KIND_NOTE = "can act on", "service", "own row", \
    "note"
WHAT_KINDS = {
    "part_not_drawable": KIND_CAN_ACT_ON, "storage_refused": KIND_CAN_ACT_ON,
    "storage_cleared": KIND_CAN_ACT_ON, "drawing_context_lost": KIND_CAN_ACT_ON,
    "layout_failed": KIND_SERVICE, "page_failed": KIND_SERVICE,
    "loop_guard_tripped": KIND_OWN_ROW,
    "printer_case_shown": KIND_NOTE, "last_ending_badge_shown": KIND_NOTE,
    "last_ending_seen": KIND_NOTE, "source_chosen": KIND_NOTE,
    # the Sentry design's row of the front server's lines that go nowhere
    "printer_chosen": KIND_NOTE, "catalog_lost_shown": KIND_NOTE,
    "printer_type_none": KIND_NOTE,
    # stage 3's routine page lines
    "config_file_chosen": KIND_NOTE, "config_history_downloaded": KIND_NOTE,
    # a camera picture the browser could not show
    CAMERA_PICTURE_NOT_SHOWN: KIND_NOTE,
    # the import from Bambu Studio or Orca Slicer
    SLICER_PRESETS_READ: KIND_NOTE,
    # the help overlay's lines
    "screen_help_opened": KIND_NOTE, "screen_help_link_followed": KIND_NOTE,
}
STEP = ("parts", "settings", "advanced", "layout", "preview", "send", "none")
VIEW = ("layout", "preview")
DRAWING = ("graphics_card", "software")


def _text(length):
    def check(value):
        return value[:length] if isinstance(value, str) else _Bad
    return check


def _page(value):
    """A page id: some character other than a space, and every character printable, so
    that a page cannot hide its id in control, invisible or lone surrogate characters."""
    if isinstance(value, str) and value.strip() and value.isprintable():
        return value[:PAGE_CHARS]
    return _Bad


def _one_of(allowed):
    def check(value):
        return value if isinstance(value, str) and value in allowed else _Bad
    return check


def _flag(value):
    return value if isinstance(value, bool) else _Bad


def _number(value):
    """A JSON number a float can hold. The reader refuses a fraction too large for a float
    (`1e999`), but JSON's whole numbers have no bound: one past a float's range
    (`10**400`) is of the wrong kind."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return _Bad
    try:
        finite = math.isfinite(value)
    except OverflowError:
        return _Bad
    return value if finite else _Bad


def _hash(value):
    return value if isinstance(value, str) and _SHA256.fullmatch(value) else _Bad


def _ending_id(value):
    return value if isinstance(value, str) and ENDING_ID.fullmatch(value) else _Bad


#: The highest unit and slot of a place: every unit (0 to 255) and slot (0 to 15) the relay
#: reads of a printer's report (printer_reading `_ams_sources`), so every place the printer
#: object gives a page passes; an AMS is units 0 to 3 and an AMS HT 128 to 135, slots 0 to 3.
MAX_PLACE_UNIT, MAX_PLACE_SLOT = 255, 15


def _whole(value, highest):
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= highest


def _place(value):
    """A place of the contract's: exactly `{"kind": "external"}` or exactly the keys `kind`
    (`"ams"`), `unit` and `slot`, each a JSON integer, as a send's `print_from` is, the unit
    from 0 to MAX_PLACE_UNIT and the slot from 0 to MAX_PLACE_SLOT."""
    if isinstance(value, dict):
        if value.keys() == {"kind"} and value["kind"] == "external":
            return {"kind": "external"}
        if value.keys() == {"kind", "unit", "slot"} and value["kind"] == "ams" and \
                _whole(value["unit"], MAX_PLACE_UNIT) and _whole(value["slot"], MAX_PLACE_SLOT):
            return {"kind": "ams", "unit": value["unit"], "slot": value["slot"]}
    return _Bad


def _place_or_null(value):
    return None if value is None else _place(value)


def _slice_id(value):
    return value if isinstance(value, str) and SLICE_ID.fullmatch(value) else _Bad


def _slice_or_null(value):
    return None if value is None else _slice_id(value)


def _printer_id(value):
    return value if isinstance(value, str) and PRINTER_ID.fullmatch(value) else _Bad


def _printer_id_or_null(value):
    return None if value is None else _printer_id(value)


def _printer_or_download(value):
    return "download" if value == "download" else _printer_id(value)


def _diameter(value):
    """A nozzle's diameter in millimetres: a plain number above 0 and at most 2."""
    value = _number(value)
    return value if value is not _Bad and 0 < value <= 2 else _Bad


def _flow_or_null(value):
    return value if value is None or value in NOZZLE_FLOWS else _Bad


def _nozzle(value):
    """A nozzle of the contract's: exactly `diameter_mm` and `flow` (`null` only where a
    printer does not report its flow)."""
    if isinstance(value, dict) and value.keys() == {"diameter_mm", "flow"}:
        diameter, flow = _diameter(value["diameter_mm"]), _flow_or_null(value["flow"])
        if diameter is not _Bad and flow is not _Bad:
            return {"diameter_mm": diameter, "flow": flow}
    return _Bad


def _nozzle_or_null(value):
    return None if value is None else _nozzle(value)


def _names(value):
    if not isinstance(value, list) or len(value) > LOST_NAMES or \
            not all(isinstance(name, str) for name in value):
        return _Bad
    return [name[:LOST_NAME_CHARS] for name in value]


def _lost(value):
    """The catalog's lost names shown: exactly `printers` and `filaments`, each a list of
    names."""
    if isinstance(value, dict) and value.keys() == {"printers", "filaments"}:
        printers, filaments = _names(value["printers"]), _names(value["filaments"])
        if printers is not _Bad and filaments is not _Bad:
            return {"printers": printers, "filaments": filaments}
    return _Bad


def _text_or_null(length):
    check = _text(length)
    return lambda value: None if value is None else check(value)


def _bytes_or_null(value):
    """A file's size: a JSON whole number from 0, or null."""
    if value is None:
        return None
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 \
        else _Bad


def _history_entry(value):
    """A history entry's id: 20 characters of a-z and 0-9."""
    return value if isinstance(value, str) and HISTORY_ENTRY.fullmatch(value) else _Bad


def _camera_picture_id(value):
    return value if isinstance(value, str) and CAMERA_PICTURE_ID.fullmatch(value) else _Bad


def _help_id(value):
    return value if isinstance(value, str) and HELP_ID.fullmatch(value) else _Bad


def _docs_page(value):
    return value if isinstance(value, str) and DOCS_PAGE.fullmatch(value) else _Bad


def _counts(allowed):
    """An object of whole numbers from 1, each under a word of `allowed`."""
    def check(value):
        fine = isinstance(value, dict) and all(
            word in allowed and isinstance(n, int) and not isinstance(n, bool) and 0 < n < 10 ** 6
            for word, n in value.items())
        return value if fine else _Bad
    return check


def _slicer_version_or_null(value):
    fine = value is None or (isinstance(value, str) and SLICER_VERSION.fullmatch(value))
    return value if fine else _Bad


def _count(value):
    fine = isinstance(value, int) and not isinstance(value, bool) and 0 <= value < 10 ** 6
    return value if fine else _Bad


def _setting_names(value):
    fine = isinstance(value, list) and len(value) <= MAX_SETTINGS_NOT_TAKEN and all(
        isinstance(name, str) and SETTING_NAME.fullmatch(name) for name in value)
    return value if fine else _Bad


def _one_of_or_null(allowed):
    check = _one_of(allowed)
    return lambda value: None if value is None else check(value)


class _Bad:
    """A value of the wrong kind, or off its list."""


REQUIRED, OPTIONAL, PREVIEW, CASE = "required", "optional", "with preview", "with a case"
ENDING = "with an ending"
CHOSEN = "with a source chosen"

#: Each kind's fields, in the contract's order: (name, check, when).
FIELDS = {
    "failure": (
        ("page", _page, REQUIRED), ("what", _one_of(WHAT), REQUIRED),
        ("step", _one_of(STEP), REQUIRED), ("browser", _text(40), REQUIRED),
        ("browser_version", _text(40), REQUIRED), ("software_3d", _flag, REQUIRED),
        ("part_sha256", _hash, OPTIONAL), ("detail", _text(1000), OPTIONAL),
        ("printer_case", _one_of(PRINTER_CASES), CASE),
        ("ending_id", _ending_id, ENDING), ("ended", _one_of(NEWS_ENDED), ENDING),
        ("preselected", _place_or_null, CHOSEN), ("picked", _place, CHOSEN),
        ("slice", _slice_id, CHOSEN),
        # the printer whose case is shown: sent by a page of several printers, not before
        ("printer", _printer_id, ("optional with", CASE_SHOWN)),
        ("where", _one_of(CHOSEN_WHERE), ("with", PRINTER_CHOSEN)),
        ("from", _printer_or_download, ("with", PRINTER_CHOSEN)),
        ("to", _printer_or_download, ("with", PRINTER_CHOSEN)),
        ("nozzle", _nozzle, ("with", PRINTER_CHOSEN)),
        ("fitted", _nozzle_or_null, ("with", PRINTER_CHOSEN)),
        ("outcome", _one_of(CHOSEN_OUTCOMES), ("with", PRINTER_CHOSEN)),
        ("slice", _slice_or_null, ("with", PRINTER_CHOSEN)),
        ("lost", _lost, ("with", CATALOG_LOST_SHOWN)),
        ("printer", _printer_id_or_null, ("with", PRINTER_TYPE_NONE)),
        ("model", _text_or_null(64), ("with", PRINTER_TYPE_NONE)),
        ("diameter_mm", _diameter, ("with", PRINTER_TYPE_NONE)),
        ("flow", _flow_or_null, ("with", PRINTER_TYPE_NONE)),
        ("reason", _one_of(TYPE_NONE_REASONS), ("with", PRINTER_TYPE_NONE)),
        ("chooser", _one_of(CHOOSER_ENDS), ("with", CONFIG_FILE_CHOSEN)),
        ("file_bytes", _bytes_or_null, ("with", CONFIG_FILE_CHOSEN)),
        ("file_read", _one_of_or_null(FILE_READS), ("with", CONFIG_FILE_CHOSEN)),
        ("entry", _history_entry, ("with", CONFIG_HISTORY_DOWNLOADED)),
        ("printer", _printer_id, ("with", CAMERA_PICTURE_NOT_SHOWN)),
        ("picture", _camera_picture_id, ("with", CAMERA_PICTURE_NOT_SHOWN)),
        ("reason", _one_of(NOT_SHOWN_REASONS), ("with", CAMERA_PICTURE_NOT_SHOWN)),
        ("file_kinds", _counts(SLICER_COUNTS["file_kinds"]), ("with", SLICER_PRESETS_READ)),
        ("file_faults", _counts(SLICER_COUNTS["file_faults"]), ("with", SLICER_PRESETS_READ)),
        ("program", _one_of_or_null(SLICER_PROGRAMS), ("with", SLICER_PRESETS_READ)),
        ("program_version", _slicer_version_or_null, ("with", SLICER_PRESETS_READ)),
        ("presets", _counts(SLICER_COUNTS["presets"]), ("with", SLICER_PRESETS_READ)),
        ("offered", _counts(SLICER_COUNTS["offered"]), ("with", SLICER_PRESETS_READ)),
        ("refused", _counts(SLICER_COUNTS["refused"]), ("with", SLICER_PRESETS_READ)),
        ("not_taken", _setting_names, ("with", SLICER_PRESETS_READ)),
        ("not_taken_unknown", _count, ("with", SLICER_PRESETS_READ)),
        ("help", _help_id, ("with", SCREEN_HELP_OPENED)),
        ("in_onshape", _flag, ("with", SCREEN_HELP_OPENED)),
        ("help", _help_id, ("with", SCREEN_HELP_LINK_FOLLOWED)),
        ("docs_page", _docs_page, ("with", SCREEN_HELP_LINK_FOLLOWED)),
    ),
    "drawing": (
        ("page", _page, REQUIRED), ("view", _one_of(VIEW), REQUIRED),
        ("fps_typical", _number, REQUIRED), ("fps_worst", _number, REQUIRED),
        ("first_layer_ms", _number, PREVIEW), ("longest_hold_ms", _number, REQUIRED),
        ("instances", _number, REQUIRED), ("sliced_file_bytes", _number, PREVIEW),
        ("sliced_file_lines", _number, PREVIEW), ("browser", _text(40), REQUIRED),
        ("browser_version", _text(40), REQUIRED), ("os", _text(40), REQUIRED),
        ("drawing", _one_of(DRAWING), REQUIRED), ("graphics_card", _text(120), OPTIONAL),
        ("processors", _number, OPTIONAL), ("memory_gb", _number, OPTIONAL),
        ("panel_width_px", _number, REQUIRED), ("pixel_ratio", _number, REQUIRED),
        ("in_onshape", _flag, REQUIRED),
    ),
}
EVENTS = {"failure": "failure_report", "drawing": "drawing_report"}


def register(app):
    app.add_url_rule("/api/reports/failure", "report_failure", lambda: _report("failure"),
                     methods=["POST"])
    app.add_url_rule("/api/reports/drawing", "report_drawing", lambda: _report("drawing"),
                     methods=["POST"])
    app.extensions["penguin_front"]["reports"] = RateLimit(
        app.extensions["penguin_front"]["clock"], REPORTS_PER_PAGE_PER_MINUTE)
    app.extensions["penguin_front"]["reports_of_user"] = RateLimit(
        app.extensions["penguin_front"]["clock"], REPORTS_PER_USER_PER_MINUTE)
    app.extensions["penguin_front"]["screen_help_lines"] = RateLimit(
        app.extensions["penguin_front"]["clock"], SCREEN_HELP_LINES_PER_PAGE_PER_HOUR,
        window_s=3600)
    app.extensions["penguin_front"]["screen_help_lines_of_user"] = RateLimit(
        app.extensions["penguin_front"]["clock"], SCREEN_HELP_LINES_PER_USER_PER_HOUR,
        window_s=3600)


#: Each family's limits: (for a page, for a user, the page's count, the user's count, the
#: words of a refusal). The help lines have their own, so they never cost a report its place.
_LIMITS = {
    "reports": ("reports", "reports_of_user", REPORTS_PER_PAGE_PER_MINUTE,
                REPORTS_PER_USER_PER_MINUTE, "reports", "a minute"),
    "screen help": ("screen_help_lines", "screen_help_lines_of_user",
                    SCREEN_HELP_LINES_PER_PAGE_PER_HOUR, SCREEN_HELP_LINES_PER_USER_PER_HOUR,
                    "help lines", "an hour"),
}


def _report(kind):
    ctx = context()
    identity = signed_in()
    limit, length = MAX_REPORT_BYTES, request.content_length
    if length is not None and length > limit:
        raise FrontError("front.bad_request", f"a {kind} report of {length:,} bytes, over "
                                              f"the {limit:,} a report may hold")
    # Read no further than one byte past the limit; the rest is never read.
    raw = request.stream.read(limit + 1) if length is None else request.get_data()
    if len(raw) > limit:
        raise FrontError("front.bad_request", f"a {kind} report of more than {limit:,} "
                                              "bytes, sent without Content-Length")
    body = json_body(raw)
    if not isinstance(body, dict):
        raise FrontError("front.bad_request", f"a {kind} report that is not a JSON object")
    fields = _fields(kind, body)
    family = "screen help" if fields.get("what") in SCREEN_HELP_LINES else "reports"
    of_page, of_user, page_count, user_count, words, span = _LIMITS[family]
    if ctx[of_page].take((identity.user_id, fields["page"])) is not None:
        raise FrontError("front.too_many_reports",
                         f"more than {page_count} {words} from page {fields['page']} in {span}")
    if ctx[of_user].take(identity.user_id) is not None:
        # Refused for the user's limit: the page's use just counted is given back.
        ctx[of_page].give_back((identity.user_id, fields["page"]))
        raise FrontError("front.too_many_reports",
                         f"more than {user_count} {words} from one user in {span}")
    line = {"user_key": identity.user_id}
    group = request.headers.get(GROUP_HEADER)
    if group and identity.group_name(group) is not None:
        line["group"] = group
    page_version = request.headers.get("X-PenguinSlicer-Page", "")
    if is_version(page_version):
        line["page_version"] = page_version
    ctx["log"].write_as("wizard", EVENTS[kind], **line, **fields)
    return Response(status=204)


def _fields(kind, body):
    """The report's fields as written, in the contract's order; `front.bad_request` naming
    the first required field missing, of the wrong kind or off its list."""
    preview = body.get("view") == "preview"
    case_shown = kind == "failure" and body.get("what") == CASE_SHOWN
    ending_line = kind == "failure" and body.get("what") in ENDING_LINES
    source_chosen = kind == "failure" and body.get("what") == SOURCE_CHOSEN
    fields = {}
    for name, check, when in FIELDS[kind]:
        if when == PREVIEW and not preview:
            continue
        if when == CASE and not case_shown:
            continue            # a case only with `printer_case_shown`; dropped otherwise
        if when == ENDING and not ending_line:
            continue            # an ending's fields only with its two lines; dropped otherwise
        if when == CHOSEN and not source_chosen:
            continue            # the places and the slice only with `source_chosen`
        if isinstance(when, tuple) and not (kind == "failure" and body.get("what") == when[1]):
            continue            # a field of one `what` only with it; dropped otherwise
        value = check(body[name]) if name in body else _Bad
        if value is _Bad:
            if when == OPTIONAL or (isinstance(when, tuple) and when[0] == "optional with"):
                continue
            raise FrontError("front.bad_request",
                             f"a {kind} report whose {name} is missing, of the wrong kind or "
                             "off its list")
        fields[name] = value
    return fields
