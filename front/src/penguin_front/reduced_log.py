"""The reduced record (README-details.md, "The record of a group"): what the log keeps of a
line that is not of an Onshape group whose record is kept in full.

The setting `PENGUIN_LOG_IN_FULL` names the groups kept in full. `log.Log` hands every line it
writes or gathers to `Record.kept` before the line is printed, kept for the log bucket or
handed to Sentry, so nothing passes by another way. A line of a group kept in full is written as
it was; every other one, a line of no known group included, is reduced:

- a number, a yes or no and a null stay;
- a text stays only when its field is named in one of the sets below, in the form that set
  allows: an id, a word of the code's own, a moment, a version, a text the code wrote with the
  names, quoted texts, addresses and serial numbers in it replaced (`text`, the shared cases of
  contracts/examples/reduced-texts.json);
- a field that no set names is left out, so a line added later says nothing until its fields
  are named here;
- every reduced line says so with `reduced`, one that lost nothing too.

A printer's message is not kept at all: a line `printer_state` is, when what the
printer does changed (`_Printers`), and of a Prusa each request PrusaLink refused
(`prusalink_refused`), each upload (`prusalink_upload`) and the printer's storage after one it
refused (`prusalink_storage`): what explains a model nobody has tried.
"""

import collections
import json
import re
import threading
from datetime import datetime

from flask import g, has_app_context, has_request_context, request


#: The slice service's mark of a line of a request the front server made for a group kept in
#: full (contracts/slice-http-interface.md, "The record of a group").
IN_FULL = "in_full"
#: The header that asks the slice service for it.
LOG_HEADER = "X-Penguin-Log"
#: Onshape's own hosts that name no company.
ONSHAPE_HOST = re.compile(r"cad(?:-[a-z0-9]+)?\.onshape\.com")

_WORD = re.compile(r"[a-z0-9][a-z0-9_.:-]{0,79}|[A-Z][A-Z0-9_]{0,39}")
_ID = re.compile(r"[A-Za-z0-9_-]{1,64}(?:=)?")
_MOMENT = re.compile(r"(?:[A-Z][a-z]{2} \d\d-\d\d )?\d\d:\d\d|\d{4}-\d\d-\d\d(?:T\d\d:\d\d(?::\d\d(?:\.\d+)?)?Z?)?")
_CODE = re.compile(r"[\w./<>:-]{1,200}|[A-Z]+ /[\w./<>:-]*")
_SETTING = re.compile(r"[a-z][a-z0-9_]{0,63}")
#: The names of the profile catalog: a filament's or a profile's by its brand, Orca print settings by
#: the printer they are for, and a printer's or a model's.
_CATALOG = re.compile(
    r"(?:Bambu|Prusa|Prusament|Generic|G-Flex|addnorth|AliZ|BETA|COEX|DREMC|Elas|Elegoo|Eolas|eSUN|FDplast|fiberon|"
    r"FilAr|FILL3D|FusRock|GreenGate3D|NIT|Numakers|Overture|Panchroma|PolyLite|Polymaker|PolyTerra|SUNLU|"
    r"Valment)\b.*"
    r"|.*@(?:BBL|MINIIS|CORE One|Prusa)\b.*|.*@MK\d.*|(?:MK\d[.\dS]{0,3}\+?|MINI\+|XL|CORE One(?: L)?)", re.I)
_FILAMENT_TYPE = re.compile(r"[A-Z][A-Z0-9 +-]{0,19}")
_LAY = re.compile(r"[+-][xyz]")
_PAGE_FILE = re.compile(r"[a-z0-9][a-z0-9.-]{0,80}\.(?:js|css|woff2|png|svg|ico|map)")
_SERIAL_END = re.compile(r"[0-9A-Z]{4}")


def _set(names):
    return frozenset(names.split())


#: Ids: of a person, a group, a page, a document, a job. Never a name.
IDS = _set("""
    user_key page page_id plate_id submission_id config_filament_id config_profile_id
    job slice delivery connector printer print print_stop warning_answer watch ending_id change_id ask run
    picture boot stale_boot newer_boot incident message_id entry revision jobs sha256 part_sha256
    sha256_after_header document_id workspace_id version_id workspace_or_version_id element_id link_document_id
    company_id user_id id part_id wvm_id microversion_id selectionId workspaceMicroversionId
    source_microversion document_microversion element_microversion after previous process previous_process
    from_file_group put_back ref part_id_from path_from occurrencePath path_ids
    connection plate upload
    code_of filament_id profile_id
    """) | {"group"}
#: Words of the code's own, a fixed set each where the line is written.
WORDS = _set("""
    component event level kind what how why_not reason last_reason outcome state stage failed_stage
    stage_class status code codes error_code error_kind code_reported step route type direction method
    cancel_reason ended stopped_by rule by work loop warning warnings subject case printer_case result
    results found_by printer_state main_state fail_reason last_message_from notice printer_codes health
    status_port file_port port ping device previous_run command system doing grant endpoint_kind answer
    cookie home storage target when after_word context_fields workspace_or_version wvm element_kind
    failed_step units units_why field to from view drawing help docs_page
    chooser nozzle_flow build_plate flow material filament_type format light unit limit stop signal token_key was save
    on named_kind sec_fetch_site sec_fetch_dest entity_type page_kind marked scope where event_name
    kept left_out missing setting bucket model printer_model model_family limits process_word
    exception_class classes level_letters unmatched_letter types tls_version cipher key_type issuer_kind
    gcode_state nozzle_type hms place case_shown screen language last_ended family thread file_read failure volume_basis
    tool client via settings_not_taken
    """)
#: Moments.
MOMENTS = _set("""
    time connector_time started_at newer_started_at refreshed_at seen_at since lost_at silent_since
    ended_at ended_after slice_ended_at last_print_ended_at counted_since build_time
    until first_sent oldest_at
    """)
#: What a computer, a browser or a release is, its kind and version, each in its own form.
KINDS = {
    **dict.fromkeys(("version", "page_version", "stale_version", "previous_release", "release"),
                    re.compile(r"\d{8}T\d{6}Z-[0-9a-f]{7}|[0-9a-f]{7,40}")),
    **dict.fromkeys(("connector_version", "connector_waiting"), re.compile(r"[0-9a-f]{12}")),
    "tls_version": re.compile(r"TLSv1(?:\.\d)?"),
    "host": re.compile(r"::|0\.0\.0\.0|127\.0\.0\.1"),
    "relay_host": re.compile(r"penguinslicer\.popcornpenguins\.com|127\.0\.0\.1(?::\d+)?"),
    **dict.fromkeys(("browser", "os", "machine"), re.compile(r"[A-Za-z][\w-]{0,29}")),
    "browser_version": re.compile(r"\d{1,4}(?:\.\d{1,4})?"),
    "os_version": re.compile(r"\d{1,4}(?:\.\d{1,6}){0,2}(?:-[\w.+-]{1,40})?"),
    "runtime": re.compile(r"Rust [\w.+-]{1,30}"),
    "user_agent": re.compile(r"[\w.-]+/[\d.]+(?: .*)?"),
    # What a Prusa says of itself (the relay's `prusa_stated`): "1.4.1", "PrusaLink I3MK3S", "9.2.0+13478".
    "stated_as": re.compile(r"\d{1,3}(?:\.\d{1,3}){2}|PrusaLink [A-Z0-9]{1,12}"),
    **dict.fromkeys(("firmware", "prusalink_version", "api_version"),
                    re.compile(r"\d{1,4}(?:\.\d{1,5}){0,2}(?:[+-][\w.+-]{1,24})?")),
    # Claude's: a following's id, what a sign-in that is refused was asked by, and the program that
    # wrote a design file.
    "following": re.compile(r"follow\.[A-Za-z0-9_-]{1,32}"),
    "client_id": re.compile(r"https://(?:[a-z0-9-]+\.)+[a-z]{2,24}/[a-z0-9/._-]{0,160}"),
    "redirect_host": re.compile(r"localhost|(?:[a-z0-9-]+\.)+[a-z]{2,24}"),
    "program": re.compile(r"(?:Bambu ?Studio|Orca ?Slicer|PrusaSlicer|Claude|Onshape)(?:[ -][\w.+-]{1,24})?"),
    "graphics_card": re.compile(r".*\b(?:ANGLE|Apple|NVIDIA|AMD|ATI|Radeon|Intel|Mesa|Mali|Adreno|PowerVR|"
                                r"Google|Microsoft|llvmpipe|SwiftShader)\b.*"),
}
#: Names of the code: a function, a route's template, a record in the state bucket.
CODE = _set("function record names oldest newest slice_route type_name")
#: Names of the profile catalog's entries, which are Bambu Lab's, Prusa's and Orca's.
CATALOG = _set("model stated_model printer_model printer printers filament process printer_profile filament_profile alias")
#: Texts this repository's code wrote, which may quote a name.
FREE = _set("""
    detail why error error_detail exception_message trace traceback orca_reason orca_sentence memory_note
    stop_note message reason stop_note file_discarded answering
    """)
#: Texts from the page or from a connector's computer: only what `_outside` finds in one.
OUTSIDE = _set("detail error message trace exception_message fetch_error said why")
#: The events of a printer connector's and of the relay's that say what the printer answered when
#: something failed: their `reason` and `detail` are kept whole but for what `_printers_words`
#: replaces.
PRINTERS_ANSWERS = frozenset({
    ("connector", "printer_connect_failed"), ("connector", "printer_connection_lost"),
    ("connector", "upload_failed"), ("connector", "file_removed"), ("relay", "delivery_ended")})
#: The printer's own codes, as the relay writes them: "0300-400C", "0C00-0300-0002-0013".
FAULTS = _set("printer_codes fault err_code")
_FAULT = re.compile(r"[0-9A-F]{4}(?:-?[0-9A-F]{4}){1,3}|-?\d{1,12}")
#: Objects and lists of objects whose fields are kept by these same rules.
WITHIN = _set("""
    parts instances frames stage_s nozzle nozzles needs sources place print_from preselected picked loaded named
    context part read second_route selections status results health unsigned_errors lines panel_user user
    warnings from to walk slots trays filaments printers lost shape level_letters fitted nozzle_fits
    """) | {"groups"}
NUMBERS = (bool, int, float)

#: The parameters of the panel's address that the lines name, and the values that are words.
PARAMETERS = _set("""
    in after documentId workspaceId versionId elementId companyId userId workspaceOrVersion
    workspaceOrVersionId configuration server locale clientId theme redirectOnshapeUri tabId partId
    """)
#: What a panel message's reduced form keeps: its name and ids.
_MESSAGE_IDS = _set("""
    messageId documentId workspaceId versionId elementId companyId selectionId partId
    workspaceMicroversionId occurrencePath
    """)
_MESSAGE_WORDS = _set("""
    messageName statusCode filterType entityTypeSpecifier bodyTypeSpecifier selectionType entityType bodyType
    """)
#: The slice service's own paths; the front server's are taken from its routes (`path_words`).
SLICE_PATHS = _set("""
    parts slices events file summary log health settings-table catalog entries offered filament-values
    profiles check
    """)

_HIDDEN = "…"
_ADDRESS = "[address]"
_PART = re.compile(r"part [0-9]+")
_A_FILE = re.compile(r"((?:(?<=:)|^)\s*(?:\d{3}[ -])?)[^:\n]*(?:-j[0-9a-f]{7,8}|\.gcode|\.3mf)(?:\.gcode)?(?:\.3mf)?"
                     r"(?![0-9A-Za-z])")
#: A path on a computer, which may hold its user's name, to the next colon or semicolon.
_A_FOLDER = re.compile(r"(?:\b[A-Za-z]:\\|/(?:Users|home)/)[^:;\n]*")
_QUOTED_ID = re.compile(r"[a-z]?[0-9a-f]{8,64}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
_CODE_FILE = re.compile(r"[\w./<>-]+\.py|<[\w ]+>")
_CLOSING = {"'": "'", '"': '"', "“": "”", "‘": "’", "`": "`"}
_MAC = re.compile(r"(?<![\w:-])(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}(?![\w:-])")
_HOST = re.compile(r"(?<![\w.@-])(?:(?:\w(?:[\w-]*\w)?\.)+[A-Za-z][A-Za-z-]*[A-Za-z](?::\d+)?|[A-Za-z][\w-]*:\d{2,5})(?![\w-])")
_MAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_SERIAL = re.compile(r"(?<![0-9A-Za-z])(?=[0-9]*[A-Z])(?=(?:[A-Z]*[0-9]){4})[0-9A-Z]{8,32}(?![0-9A-Za-z])")
_PATH = re.compile(r"(?<![\w/.:…])/[\w%~+-](?:[^\s'\"“”‘’`,;)]*[^\s'\"“”‘’`,;):.])?")
_FOUND_OUTSIDE = re.compile(
    r"\b(?:[A-Z]\w*)?(?:Error|Exception)\b"                  # the class of a failure
    r"|\b[\w.-]+\.(?:js|mjs|py|rs):\d+(?::\d+)?"              # a place in the code
    r"|\bos error \d+\b"
    r"|\b(?:front|slice|wizard|onshape|delivery)\.[a-z_]+\b")   # a code of the error report


def text(value, names=None):
    """What a reduced line keeps of the text `value`; `names` maps each name in hand to what it
    is written as (contracts/examples/reduced-texts.json)."""
    from .sentry import replace_addresses
    names = {name: written for name, written in (names or {}).items() if name.strip()}
    if names:
        # A name already written as "part 1" stays, so that a text reduced twice is reduced once.
        pattern = "|".join([r"(?<![0-9A-Za-z])part [0-9]+(?![0-9A-Za-z])"] + [
            r"(?<![0-9A-Za-z])" * name[0].isalnum() + re.escape(name)
            + r"(?![0-9A-Za-z])" * name[-1].isalnum()
            for name in sorted(names, key=len, reverse=True)])
        value = re.sub(pattern, lambda found: found.group(0) if _PART.fullmatch(found.group(0))
                       else names.get(found.group(0), found.group(0)), value)
    value = _without_quoted(value)
    value = _MAC.sub(_ADDRESS, _MAIL.sub(_ADDRESS, value))
    value = replace_addresses(value)[0]
    return _SERIAL.sub(lambda found: _HIDDEN + found.group(0)[-4:], value)


def _without_hosts(value):
    """`value` with each host name written [address]: a Prusa's address may be typed as one, such as
    `prusalink.local`. A name of one word is told only by the port after it."""
    return _HOST.sub(_ADDRESS, value)


def _printers_words(value, names):
    """What a printer, its printer connector or the relay said of a failure, kept as `text` keeps
    it, with no host name, no file's name and no folder of a computer's. A file's name may hold
    anything but a colon, so all before its end goes, back to the last colon, but an answer's
    number."""
    value = _A_FOLDER.sub("[path]", _without_quoted(value))
    return _without_hosts(text(_A_FILE.sub(r"\1[file]", value), names))


def _without_quoted(value):
    """`value` with what stands between quotation marks written …, but a part's number, an id
    and a file of the code's own. A mark inside a word is an apostrophe; one never closed hides
    the rest."""
    out, at = [], 0
    while at < len(value):
        mark = value[at]
        out.append(mark)
        at += 1
        if mark not in _CLOSING:
            continue
        before = value[at - 2] if at > 1 else ""
        bytes_mark = before == "b" and not value[max(0, at - 3):at - 2].isalnum()
        if before.isalnum() and not bytes_mark:
            continue
        end = at
        while end < len(value):
            if value[end] == "\\":
                end += 2
                continue
            if value[end] == _CLOSING[mark] and not value[end + 1:end + 2].isalnum():
                break
            end += 1
        inside = value[at:end]
        kept = inside == "" or _PART.fullmatch(inside) or _QUOTED_ID.fullmatch(inside) \
            or _CODE_FILE.fullmatch(inside)
        out.append(inside if kept else _HIDDEN)
        at = end
        if at < len(value):
            out.append(value[at])
            at += 1
    return "".join(out)


def _outside(value):
    """Of a text from the page or a connector's computer: the classes of failures, the places in
    the code and the codes it names, or None."""
    found = list(dict.fromkeys(_FOUND_OUTSIDE.findall(value)))
    return " ".join(found[:40]) or None


def _origin(value):
    host = value.partition("://")[2]
    return value if value == "null" or ONSHAPE_HOST.fullmatch(host) \
        or host == "penguinslicer.popcornpenguins.com" or host.startswith("127.0.0.1:") else "other"


def _names_of_parts(parts):
    """{each part's name, and the form of it Orca is given: "part 1", …} for the `parts` of a
    slice job's line."""
    names = {}
    if isinstance(parts, dict):
        for number, part in enumerate(parts.values(), start=1):
            name = part.get("name") if isinstance(part, dict) else None
            if isinstance(name, str) and name:
                names.setdefault(name, f"part {number}")
                names.setdefault(re.sub(r"[^A-Za-z0-9_-]", "_", name)[:40], f"part {number}")
    return names


def _panel_message(value):
    """A message between the page and Onshape's, as its name, its status and its ids."""
    try:
        message = json.loads(value)
    except (ValueError, RecursionError):
        return None

    def kept(item, key=None):
        if isinstance(item, dict):
            within = {k: kept(v, k) for k, v in item.items()
                      if k in _MESSAGE_IDS or k in _MESSAGE_WORDS or k in ("status", "selections")}
            return {k: v for k, v in within.items() if v is not None}
        if isinstance(item, list):
            return [v for v in (kept(one, key) for one in item[:50]) if v is not None]
        if isinstance(item, str) and (key in _MESSAGE_IDS or key in _MESSAGE_WORDS):
            return item if _ID.fullmatch(item) else None
        return None
    return json.dumps(kept(message), separators=(",", ":")) if isinstance(message, dict) else None


def _parts_listed(body):
    """How many parts, elements or groups an answer of Onshape's listed, or None."""
    try:
        answer = json.loads(body)
    except (TypeError, ValueError, RecursionError):
        return None
    if isinstance(answer, dict):
        answer = next((answer[key] for key in ("parts", "items") if isinstance(answer.get(key), list)), None)
    return len(answer) if isinstance(answer, list) else None


class Record:
    """What the log keeps. `groups`: the ids of the Onshape groups kept in full, or None on one
    machine with no setting: every line is then whole."""

    def __init__(self, groups=None):
        self.groups = None if groups is None else frozenset(one.lower() for one in groups)
        #: The words of the front server's own paths (`know_paths`).
        self.path_words = SLICE_PATHS
        self._printers = _Printers()

    def know_paths(self, rules):
        """The fixed words of the application's routes, which a line's `path` may hold."""
        words = {word for rule in rules for word in str(rule).split("/") if word and "<" not in word}
        self.path_words = SLICE_PATHS | words

    def in_full(self, group):
        """Whether the record of the Onshape group with the id `group` is kept in full."""
        return self.groups is None or (isinstance(group, str) and group.lower() in self.groups)

    def in_full_here(self):
        """Whether that holds for the group in use in this request."""
        return self.groups is None or self.in_full(group_in_use())

    def kept(self, line):
        """The line as the log keeps it, or None when nothing of it is kept. `line` holds only
        what JSON can (`log.jsonable`)."""
        marked = line.get(IN_FULL) is True and line.get("component") == "slice"
        if IN_FULL in line and line.get("component") == "slice":
            line = {key: value for key, value in line.items() if key != IN_FULL}
        if marked or self.groups is None or self._line_in_full(line):
            return line
        try:
            return self._reduced(line)
        except Exception:  # noqa: BLE001 - a line that cannot be reduced is never written whole
            return {"time": line.get("time"), "component": line.get("component"),
                    "event": line.get("event"), "reduced": True}

    def _line_in_full(self, line):
        if line.get("event") == "sign_in":
            # The whole line names every group of the user's: whole only when each is kept so.
            groups = line.get("groups") or []
            return bool(groups) and all(self.in_full(one.get("id")) for one in groups if isinstance(one, dict))
        if line.get("event") == "onshape_answer" and line.get("step") == "groups":
            # Onshape's list of the user's groups, by the same rule; an answer that cannot be read
            # as one (cut, or a failure's) is reduced.
            return self._lists_groups_in_full(line.get("body"))
        if line.get("group") is not None:
            return self.in_full(line["group"])
        return line.get("component") not in ("slice", "connector") and self.in_full(group_in_use())

    def _lists_groups_in_full(self, body):
        try:
            answer = json.loads(body)
        except (TypeError, ValueError, RecursionError):
            return False
        items = answer.get("items") if isinstance(answer, dict) else None
        return isinstance(items, list) and bool(items) and all(
            isinstance(one, dict) and self.in_full(one.get("id")) for one in items)

    # Reducing.

    def _reduced(self, line):
        component, event = line.get("component"), line.get("event")
        if component == "connector" and event == "printer_message":
            return self._printers.changed(line)
        rules = _Rules(self, component, event, line)
        out = rules.fields(line)
        if event == "onshape_answer" and "body" in line:
            listed = _parts_listed(line["body"])
            if listed is not None:
                out["parts_listed"] = listed
        if isinstance(line.get("address_now"), str) and isinstance(line.get("address_then"), str):
            out["address_changed"] = line["address_now"] != line["address_then"]
        elif event == "printer_followed":
            out["address_changed"] = True
        serial = line.get("serial") or line.get("printer_serial")
        if isinstance(serial, str) and re.fullmatch(r"[0-9A-Za-z]{8,32}", serial):
            out["serial_end"] = serial[-4:]
        out["reduced"] = True       # also when nothing was taken out: Sentry's sender reads it
        return out

    def path(self, value):
        """A request's path with every part that is no word of a route and no id written …."""
        path = value.partition("?")[0].partition("#")[0]
        pages_own = path.startswith(("/assets/", "/open/", "/docs/assets/"))
        return "/".join(part if part in self.path_words or part == "" or _QUOTED_ID.fullmatch(part)
                        or pages_own and _PAGE_FILE.fullmatch(part) else _HIDDEN
                        for part in path.split("/"))


_LEFT_OUT = object()


class _Rules:
    """The rules for one line."""

    def __init__(self, record, component, event, line):
        self.record = record
        self.component = component
        self.of_an_addition = event == "printer_addition"
        self.outside = component in ("wizard", "connector") or event == "panel_script_fault"
        self.panel_message = event in ("panel_message_heard", "panel_message_sent")
        self.printers_answer = (component, event) in PRINTERS_ANSWERS
        self.names = {**_names_in_hand(line), **_names_of_parts(line.get("parts"))}

    def fields(self, value, inside=None):
        out = {}
        for key, item in value.items():
            if inside in ("unsigned_errors", "results"):      # by code, by the value changed
                known = _WORD.fullmatch(key)
            else:
                known = re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", key)
            if not known:
                continue
            kept = self.value(key, item, inside)
            if kept is not _LEFT_OUT:
                out[key] = kept
        return out

    def value(self, key, item, inside=None):
        if item is None or isinstance(item, NUMBERS):
            return item
        if isinstance(item, str):
            return self.text(key, item, inside)
        if key == "parameters":
            return [self.parameter(one) for one in item if isinstance(one, dict)]
        if key == "overrides" and isinstance(item, dict):
            return {name: one for name, one in item.items() if _SETTING.fullmatch(name)
                    and (not isinstance(one, str) or re.fullmatch(r"[\w.%-]{0,40}", one))}
        if isinstance(item, dict):
            if key == "parts":      # by the part's key, which the page made up
                return {ref: self.fields(part, key) for ref, part in item.items()
                        if isinstance(part, dict) and _ID.fullmatch(ref)}
            return self.fields(item, key) if key in WITHIN else _LEFT_OUT
        if key == "lost" or isinstance(item, list) and key == "groups" and inside is None \
                and not all(isinstance(one, dict) for one in item):
            return len(item)
        kept = [self.fields(one, key) if isinstance(one, dict) and key in WITHIN
                else _LEFT_OUT if isinstance(one, dict) else self.value(key, one, inside) for one in item]
        return [one for one in kept if one is not _LEFT_OUT]

    def text(self, key, item, inside):  # noqa: C901 - one row for each kind of field
        def when(form):
            return item if form.fullmatch(item) else _LEFT_OUT
        if item == "":
            return item
        if key in ("path", "return_path"):
            return self.record.path(item) if item.startswith("/") else when(_CODE)
        if key == "endpoint":
            parts = item.partition("?")[0].split("/")
            return "/".join(part if re.fullmatch(r"[a-z]{0,20}|[0-9a-f]{24}", part)
                            or before == "partid" and _ID.fullmatch(part) else _HIDDEN
                            for before, part in zip(["", *parts], parts, strict=False))
        if key in ("origin", "referer_origin", "target_origin", "ancestor_origin", "server"):
            return _origin(item)
        if key == "location_host":
            return when(ONSHAPE_HOST)
        if key == "message" and self.panel_message:
            kept = _panel_message(item)
            return _LEFT_OUT if kept is None else kept
        if key == "orientation":
            return when(_LAY)
        if key in ("serial_end", "other_serial_end"):
            return when(_SERIAL_END)
        if key in ("name", "file") and inside in (None, "parts", "instances") and self.component == "slice":
            return text(item, self.names)
        if key in ("tray_type", "material", "filament_type"):
            return when(_FILAMENT_TYPE)
        if key in FAULTS:
            return when(_FAULT)
        if self.printers_answer and key in ("reason", "detail"):
            return _PATH.sub(lambda found: self.record.path(found.group(0)), _printers_words(item, self.names))
        if self.outside and key in OUTSIDE:
            found = _outside(item)
            if found is None and key in WORDS | {"why"} and _WORD.fullmatch(item):
                return item
            return _LEFT_OUT if found is None else found
        # No word and no id has the form of an address or of a serial number.
        if (key in WORDS or inside == "results") and _WORD.fullmatch(item) and text(item) == item:
            return item
        if key in IDS and _ID.fullmatch(item) and text(item) == item:
            return item
        if key in CATALOG and _CATALOG.fullmatch(item):
            return item
        if key in MOMENTS:
            return when(_MOMENT)
        if key == "exception_class":
            return item if re.fullmatch(r"[A-Za-z_]\w{0,80}", item) and text(item) == item else _LEFT_OUT
        if key in KINDS:
            return when(KINDS[key]) if key != "graphics_card" or text(item) == item else _LEFT_OUT
        if key == "file":           # a frame's; any other may be a sliced file's name
            return when(_CODE_FILE) if inside == "frames" and text(item) == item else _LEFT_OUT
        if key == "route" or key in CODE:
            return when(_CODE) if text(item) == item else _LEFT_OUT
        if key in FREE:
            whole = text(item, self.names)
            if self.of_an_addition:
                whole = _without_hosts(whole)
            return whole if self.component == "slice" else \
                _PATH.sub(lambda found: found.group(0) if ".py" in found.group(0)
                          else self.record.path(found.group(0)), whole)
        return _LEFT_OUT

    def parameter(self, one):
        name, value = one.get("name"), one.get("value")
        kept = {key: self.value(key, one[key]) for key in ("length", "classes", "unfilled") if key in one}
        kept["name"] = name if name in PARAMETERS else "other"
        if isinstance(value, str) and name in PARAMETERS and name != "configuration":
            kept["value"] = _origin(value) if name == "server" else value if _ID.fullmatch(value) else _HIDDEN
        return kept


def _names_in_hand(line):
    """The names this line's texts may hold: those it carries itself, and those of the person
    whose request this is and of their groups."""
    names = {}

    def add(name, written):
        if isinstance(name, str) and len(name) > 1:
            names[name] = written
    identity = g.get("penguin_identity") if has_app_context() else None
    if identity is not None:
        add(identity.user_name, "[user]")
        for _gid, name in identity.groups:
            add(name, "[Onshape group]")
    for key, item in line.items():
        if key.endswith("_name") and key != "file_name":
            add(item, f"[{key[:-5]}]")
    for one in line.get("groups") or [] if isinstance(line.get("groups"), list) else []:
        if isinstance(one, dict):
            add(one.get("name"), "[Onshape group]")
    return names


def group_in_use():
    """The id of the Onshape group this request acts for, or None: the group its route checked,
    else the one it names, when the user is in it, else the user's only one. Reads what the
    request already knows and writes no line."""
    from .identity import GROUP_HEADER, GROUP_PARAMETER
    if not has_app_context():
        return None
    checked = g.get("penguin_group")
    if checked is not None:
        return checked
    identity = g.get("penguin_identity")
    if identity is None:
        return None
    groups = [gid for gid, _name in identity.groups]
    if has_request_context():
        named = request.headers.get(GROUP_HEADER) or request.args.get(GROUP_PARAMETER)
        if named:
            return next((gid for gid, _name in identity.configurations
                         if gid.lower() == named.lower()), None)
    return groups[0] if len(groups) == 1 else None


def _seconds(time):
    try:
        return datetime.fromisoformat(time.replace("Z", "+00:00")).timestamp()
    except (AttributeError, ValueError):
        return None


def _file_names(file):
    """What a sliced file's name is written as: it holds a part's."""
    from urllib.parse import unquote
    whole = unquote(file)
    return {name: "[file]" for name in (file, whole, file.rpartition(".")[0], whole.rpartition(".")[0])}


def _said_by_prusalink(body, file):
    """The words of a refusal, its title and its text or plain text, without the file's name; None for
    a page of another program's."""
    if isinstance(body, dict):
        body = " ".join(body[name] for name in ("title", "text", "message") if isinstance(body.get(name), str))
    if not isinstance(body, str) or "<" in body:
        return None
    return _without_hosts(text(body[:300], _file_names(file)))


class _Printers:
    """What each printer of the reduced record last did, in memory: its messages are not kept,
    and a line is written when one of `FIELDS` changed, or `AGAIN_S` after its last line: the
    release command reads from the last ten minutes of the log whether anybody prints."""

    #: The printers held at most; the one heard longest ago is forgotten first.
    HELD = 500
    AGAIN_S = 300
    FIELDS = {"gcode_state": _WORD, "stg_cur": None, "mc_percent": None, "print_error": None,
              "nozzle_diameter": re.compile(r"[0-9.]{1,8}"), "nozzle_type": _WORD}
    PRUSALINK_STATUS, PRUSALINK_STORAGE = "/api/v1/status", "/api/v1/storage"

    def __init__(self):
        self._lock = threading.Lock()
        self._last = collections.OrderedDict()
        #: The last question each Prusa refused.
        self._refused = collections.OrderedDict()

    def changed(self, line):
        """The line `printer_state` for a printer's message, or None when none is due."""
        message = line.get("message")
        message = message if isinstance(message, dict) else {}
        if isinstance(message.get("print"), dict):
            now = self._of_a_bambu(message["print"])
        elif isinstance(message.get("prusalink"), dict):
            if message["prusalink"].get("path") != self.PRUSALINK_STATUS:
                return self._asked_of_a_prusa(line, message["prusalink"])
            now = self._of_a_prusa(message["prusalink"])
        else:
            return None
        key = self._key(line)
        with self._lock:
            written, before = self._last.pop(key, (None, {}))
            whole, moment = {**before, **now}, _seconds(line.get("time"))
            same = all(name in before and before[name] == value for name, value in now.items())
            due = not same or (moment is not None and written is not None and moment - written >= self.AGAIN_S)
            self._last[key] = (moment if due else written, whole)
            while len(self._last) > self.HELD:
                self._last.popitem(last=False)
        if not due or not whole:
            return None
        return self._line(line, "printer_state", whole)

    @staticmethod
    def _key(line):
        return line.get("group"), line.get("connector"), line.get("printer")

    @staticmethod
    def _line(line, event, said):
        kept = {name: line[name] for name in ("group", "connector", "printer", "boot", "seq", "connector_time")
                if isinstance(line.get(name), (int, str))}
        return {"time": line.get("time"), "component": "connector", "event": event, **kept, **said, "reduced": True}

    def _asked_of_a_prusa(self, line, said):
        """The line for PrusaLink's answer to anything but the question about its printer: an upload, a
        refusal, the storage; None for any other. A refused question asked again and again is one
        line while its answer stays the same."""
        path, status = said.get("path"), said.get("status")
        path = path if isinstance(path, str) else ""
        method = said.get("method") if said.get("method") in ("GET", "PUT", "DELETE", "POST", "HEAD") else "GET"
        refused = not (isinstance(status, int) and 200 <= status < 400)
        file = path.rpartition("/")[2] if "/files/" in path else ""
        facts = {"method": method, "path": path[:len(path) - len(file)] + "[file]" if file else path
                 if re.fullmatch(r"(?:/(?:[a-z_]{1,20}|v1|[0-9]{1,9}))+", path) else _HIDDEN,
                 "prusalink_status": status if isinstance(status, int) else None}
        if refused:
            facts["said"] = _said_by_prusalink(said.get("body"), file)
        upload = said.get("upload")
        if isinstance(upload, dict):
            broke = upload.get("broke")
            facts.update({name: upload[name] for name in ("bytes", "bytes_sent", "took_ms")
                          if isinstance(upload.get(name), NUMBERS)},
                         broke=_without_hosts(text(broke, _file_names(file))) if isinstance(broke, str) else None)
            return self._line(line, "prusalink_upload", facts)
        if refused:
            key, asked = self._key(line), (method, path, status, facts["said"])
            with self._lock:
                again = method == "GET" and self._refused.get(key) == asked
                self._refused.pop(key, None)
                self._refused[key] = asked
                while len(self._refused) > self.HELD:
                    self._refused.popitem(last=False)
            return None if again else self._line(line, "prusalink_refused", facts)
        body = said.get("body")
        if path == self.PRUSALINK_STORAGE and isinstance(body, dict) and isinstance(body.get("storage_list"), list):
            return self._line(line, "prusalink_storage", {"storage": [
                {name: one[name] for name in ("type", "available", "read_only", "free_space", "total_space")
                 if isinstance(one.get(name), NUMBERS)
                 or name == "type" and isinstance(one.get(name), str) and _WORD.fullmatch(one[name])}
                for one in body["storage_list"][:5] if isinstance(one, dict)]})
        return None

    def _of_a_bambu(self, said):
        now = {}
        for name, form in self.FIELDS.items():
            value = said.get(name)
            if isinstance(value, NUMBERS) or (isinstance(value, str) and form is not None and form.fullmatch(value)):
                now[name] = value
        if isinstance(said.get("hms"), list):
            now["fault_codes"] = [{key: one[key] for key in ("attr", "code") if isinstance(one.get(key), int)}
                                  for one in said["hms"][:20] if isinstance(one, dict)]
        types = self._filament_types(said)
        if types is not None:
            now["filament_types"] = types
        return now

    @staticmethod
    def _of_a_prusa(said):
        """Of PrusaLink's answer about its printer: the HTTP status, the printer's state (null
        when the answer names none), and whether there is a job and how far it is."""
        body = said.get("body") if isinstance(said.get("body"), dict) else {}
        printer, job = (body.get(name) if isinstance(body.get(name), dict) else {} for name in ("printer", "job"))
        state, percent = printer.get("state"), job.get("progress")
        return {"prusalink_status": said["status"] if isinstance(said.get("status"), int) else None,
                "prusalink_state": state if isinstance(state, str) and _WORD.fullmatch(state) else None,
                "prusalink_job": bool(job),
                "percent": int(percent) if isinstance(percent, (int, float)) else None}

    @staticmethod
    def _filament_types(said):
        """The type of filament in each slot, in the message's order, or None when it names no
        slot."""
        ams = said.get("ams")
        units = ams.get("ams") if isinstance(ams, dict) else None
        slots = [slot for unit in units if isinstance(unit, dict) and isinstance(unit.get("tray"), list)
                 for slot in unit["tray"]] if isinstance(units, list) else []
        for name in ("vir_slot", "vt_tray"):
            more = said.get(name)
            slots += more if isinstance(more, list) else [more] if isinstance(more, dict) else []
        types = [slot["tray_type"] for slot in slots if isinstance(slot, dict)
                 and isinstance(slot.get("tray_type"), str) and _FILAMENT_TYPE.fullmatch(slot["tray_type"])]
        return types if slots else None
