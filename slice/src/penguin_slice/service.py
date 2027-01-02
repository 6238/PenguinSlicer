"""The slice service's core: a part in, checked and kept; a plate configuration in, a sliced
file out.

The HTTP interface (web.py) is the slice service's one interface; this module is the code
it, and the tests, call.

**A part on arrival** (check_part, upload_part): the part's bytes, in its units, are read and
examined once, when it is uploaded by itself, before any plate names it (mesh.py: binary,
finite, not too detailed, not too small, a surface that encloses something), scaled to
millimetres by its units first, and tested against the largest printer of the profile
catalog (largest_plate). A part that passes is kept in the part store (part_store.py) with
what the checks found. An upload carries no part name, so its sentences say "This part".

**A plate configuration** (contracts/plate-configuration.md, "The form built in phase
2", with "The nozzle's flow and the filament's changes") is checked by read_plate_configuration in a fixed order, refused at the first failure,
before anything reaches Orca:

1. the fields of the plate configuration, every part and every instance, and no field that
   is not listed (BAD_CONFIGURATION_MESSAGE): `plate_id` and `submission_id`, each part's
   `sha256` and `units`, each instance's one of `orientation` and `rotation`;
2. at most MAX_INSTANCES instances, using at most MAX_PARTS different parts;
3. the profiles and the overrides (print_config.py), the plate's and then each part's own
   (settings_table.validate_part_overrides);
4. every instance's `ref` names a part of the plate configuration, and every part it names
   is in the part store under the request's user key, its hash and its units, else one
   refusal lists every missing part (`missing_parts`); each part then fits the chosen
   printer in some orientation, on its own raft when it has one;
5. the placement against the chosen printer's plate (plate.check_placement), each instance
   turned by its orientation or its rotation.

The memory model's estimate (limits.estimate_peak_mb) refuses nothing: it goes into the
log. Memory is guarded while Orca runs, by the watchdog at limits.max_peak_mb().

A part that passes with a finding that does not stop the slice (holes in its surface, a
surface facing inwards, a size that looks like inches) carries a warning: on its upload's
record without a name, and naming the part in the answer to a plate configuration and in
the sliced file's summary (part_warnings).

slice_plate_configuration then slices a checked plate configuration in a scratch directory
inside the output directory, renames the sliced file (contracts/sliced-file.md) to
`<out>/<delivered name>`, and removes the scratch directory whatever happens. Scratch
directories are named after the process that made them, so clean_stale_scratch can remove
those of a process that died.
"""
import functools
import hashlib
import json
import math
import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import limits, profile_check
from . import plate as placement_rules
from .mesh import (MeshError, health_warnings, orientation_footprints, read_binary_stl, read_mesh, read_triangles,
                   turned_footprint)
from .part_store import UNITS
from .plate import (MARGIN_MM, ORIENTATIONS, TOO_CLOSE_RAFT_REMEDY, TOO_CLOSE_SUPPORTS_REMEDY, Shadows, _cos_sin,
                    check_placement, instance_labels, pair_plate, plate_from_printer, quaternion_matrix, turn_matrix, turn_of)
from .scratch import clean_stale_scratch, make_scratch
from .shadow import Triangles, edge_table, near, outline, placed, unplaced
from .plate_3mf import delivered_file_name
from .plate_configuration import CheckedPart, PlateConfiguration, form_only_problem, run_plate_configuration
from .print_config import (ProfileError, check_build_plate, choose_profiles, load_catalog, plate_needs,
                           printer_profile, raft_lift_mm, supports_on, validate_overrides)
from .settings_table import validate_part_overrides
from .slicer import DEFAULT_PROFILES, SliceError

# The plate configuration's fields, as contracts/plate-configuration.md lists them in "Fields
# in phase 2", "A part in phase 2" and "An instance in phase 2". tests/test_contracts.py
# compares these with the document's tables.
PLATE_CONFIGURATION_FIELDS = ("plate_id", "submission_id", "parts", "instances", "printer", "nozzle_flow", "build_plate",
                              "filament", "process", "overrides", "filament_overrides", "local_time")
PART_FIELDS = ("name", "sha256", "units", "overrides")
INSTANCE_FIELDS = ("ref", "orientation", "rotation", "angle", "x", "y")
# The sliced file's summary, as contracts/sliced-file.md lists it, but for `printer_file` after
# `file`, which only a printer whose catalog entry has it gets; `build_plate` is left out for a
# printer with no choice of build plates.
SUMMARY_FIELDS = ("file", "instances", "print_time_s", "filament_m", "filament_g", "layer_count", "warnings",
                  "part_warnings", "material", "nozzle_diameter_mm", "nozzle_flow", "printer_model", "build_plate",
                  "filament_id", "filament_profile")

PART_KEY_RE = re.compile(r'^[A-Za-z0-9_-]{1,64}\Z')        # \Z: no trailing newline, unlike $
ID_RE = PART_KEY_RE                                          # a plate_id or a submission_id: the same form
SHA256_RE = re.compile(r'^[0-9a-f]{64}\Z')
ROTATION_TOLERANCE = 1e-6       # a rotation's length may differ from 1 by this much
# A part's name, and a profile's: generous for any real name (Onshape's and Orca's run to
# tens of characters), so no sentence, detail or log line grows with what a caller sends.
MAX_PART_NAME_CHARS = 200
MAX_PROFILE_NAME_CHARS = 200
PROFILE_FIELDS = ("printer", "filament", "process")
# The placement problems a refusal's detail lists, at most: 100 instances on one spot are
# 4,950 pairs too close, and no detail or log line grows with what a caller sends.
MAX_LISTED_PROBLEMS = 20
# An upload carries no part name: its sentences name "this part" (capitalised where it
# starts one), as contracts/wizard-front-server.md's part record does.
UPLOAD_NAME = "this part"
UPLOAD_SOURCE = "upload"
# The remedy of every code POST /parts can answer that the user can act on. A part refused on
# arrival was never added, so its remedy is about adding it on the Parts step (slice/README.md,
# "When things go wrong": export the part again, simplify it, check its units), never about a
# slice; and its report carries no action. errors.CODES keeps the slice's remedies for the same
# codes; a failure of the service keeps the service's words (errors.SERVICE_CODES).
UPLOAD_REMEDIES = {
    "slice.part_too_detailed": "Export the part again at a coarser resolution, or simplify it, and add it again.",
    "slice.part_unreadable": "Export the part again as an STL and add it again.",
    "slice.part_not_binary": "Export the part again as a binary STL and add it again.",
    "slice.part_too_small": "Check the part's units and size, and add it again.",
    "slice.part_no_volume": "Make the part a closed solid in CAD, export it again and add it again.",
    "slice.part_too_large": "Check the part's units, or split the part in CAD so each piece fits, and add the pieces.",
}
UPLOAD_PROFILE_UNREADABLE_MESSAGE = "The slicer could not read its printer settings, so it could not check this part."

# The sentences of a refused plate configuration. The limits' sentences come from limits.py.
BAD_CONFIGURATION_MESSAGE = "This plate configuration could not be read: {problem}."
PART_NOT_LISTED_MESSAGE = "An instance on the plate names a part this plate configuration does not include."
PARTS_MISSING_MESSAGE = "{count} of this plate's parts must be sent again."
PART_MISSING_MESSAGE = "One of this plate's parts must be sent again."
PARTS_MISSING_REMEDY = "Add the parts again and slice again."
OUTPUT_UNWRITABLE_MESSAGE = "The slicer could not save the sliced file."
PROFILE_UNREADABLE_MESSAGE = "The slicer could not read its settings for this printer."
PLACEMENT_CODES = {"off_plate": "slice.placement_off_plate", "too_tall": "slice.placement_too_tall",
                   "too_close": "slice.placement_too_close"}


class PlateConfigurationRefused(Exception):
    """A plate configuration refused before slicing. `message` is one sentence for the
    user, `details` the evidence for the log, `rule` the placement rule (off_plate,
    too_tall, too_close) when the placement failed, `where` the part and instance when
    known (or the parts missing from the part store), `error_code` the error report's code."""

    def __init__(self, message, details="", rule=None, where=None, error_code="slice.bad_plate_configuration",
                 remedy=None):
        super().__init__(message)
        self.message = message
        self.details = details
        self.rule = rule
        self.where = where or {}
        self.error_code = error_code
        self.remedy = remedy            # when set, replaces the code's remedy (errors.CODES)


@dataclass
class SlicedFile:
    path: Path
    summary: dict
    peak_rss_kb: int | None = None
    wall_s: float | None = None
    cpu_s: float | None = None          # slicer.SliceResult.cpu_s: Orca's processor time
    memory_note: str | None = None      # slicer.SliceResult.memory_note: the peak passed the ceiling
    stop_note: str | None = None        # slicer.SliceResult.stop_note: a stop reached Orca after the file was complete


def _is_number(value):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:       # an integer too large for a float, such as 10**400
        return False


def _short(value):
    try:
        return repr(value)[:120]
    except RecursionError:
        return "a value nested too deeply"


def _rotation_problem(i, rotation):
    if not (isinstance(rotation, list) and len(rotation) == 4 and all(_is_number(v) for v in rotation)):
        return f"instance {i} has a rotation that is not a list of 4 finite numbers (got {_short(rotation)})"
    length = math.sqrt(sum(float(v) * float(v) for v in rotation))
    if abs(length - 1) > ROTATION_TOLERANCE:
        return f"instance {i} has a rotation of length {length:.9g}, not a unit quaternion (within " \
               f"{ROTATION_TOLERANCE:g} of 1)"
    return None


def _instance_problem(i, instance):
    if not isinstance(instance, dict):
        return f"instance {i} is not an object"
    unknown = sorted(set(instance) - set(INSTANCE_FIELDS))
    if unknown:
        return f"instance {i} has fields this plate configuration format does not have: " \
               f"{', '.join(map(str, unknown))[:120]}"
    ref = instance.get("ref")
    if not (isinstance(ref, str) and PART_KEY_RE.fullmatch(ref)):
        return f"instance {i} has no valid ref (got {_short(ref)})"
    if ("orientation" in instance) == ("rotation" in instance):
        return f"instance {i} has {'both' if 'orientation' in instance else 'neither'} an orientation and a rotation, " \
               f"not exactly one"
    if "rotation" in instance:
        problem = _rotation_problem(i, instance["rotation"])
        if problem:
            return problem
    elif instance["orientation"] not in ORIENTATIONS:
        return f"instance {i} has an orientation that is not one of {', '.join(ORIENTATIONS)} " \
               f"(got {_short(instance.get('orientation'))})"
    angle = instance.get("angle")
    if not (isinstance(angle, int) and not isinstance(angle, bool) and 0 <= angle <= 359):
        return f"instance {i} has an angle that is not a whole number from 0 to 359 (got {_short(angle)})"
    for axis in ("x", "y"):
        if not _is_number(instance.get(axis)):
            return f"instance {i} has a position {axis} that is not a finite number " \
                   f"(got {_short(instance.get(axis))})"
    return None


def _part_problem(key, part):
    if not (isinstance(key, str) and PART_KEY_RE.fullmatch(key)):
        return f"part key {_short(key)} is not 1 to 64 letters, digits, - or _"
    if not isinstance(part, dict):
        return f"part {key!r} is not an object"
    unknown = sorted(set(part) - set(PART_FIELDS))
    if unknown:
        return f"part {key!r} has fields this plate configuration format does not have: " \
               f"{', '.join(map(str, unknown))[:120]}"
    if not (isinstance(part.get("name"), str) and part["name"] != ""):
        return f"part {key!r} has no name (got {_short(part.get('name'))})"
    if len(part["name"]) > MAX_PART_NAME_CHARS:
        return f"part {key!r} has a name of {len(part['name']):,} characters, longer than the " \
               f"{MAX_PART_NAME_CHARS} a part name may have"
    if not (isinstance(part.get("sha256"), str) and SHA256_RE.fullmatch(part["sha256"])):
        return f"part {key!r} has no sha256 of 64 lowercase hexadecimal characters (got {_short(part.get('sha256'))})"
    if part.get("units") not in UNITS:
        return f"part {key!r} has units that are not \"mm\" or \"in\" (got {_short(part.get('units'))})"
    return None


def _refuse_fields(data):
    """Step 1: what is wrong with the fields, in words a user can act on, or None."""
    if not isinstance(data, dict):
        return "it is not a JSON object"
    unknown = sorted(set(data) - set(PLATE_CONFIGURATION_FIELDS))
    if unknown:
        return f"it has fields this plate configuration format does not have: {', '.join(map(str, unknown))[:120]}"
    problem = form_only_problem(data)
    if problem:
        return problem
    for name in ("plate_id", "submission_id"):
        value = data.get(name)
        if not (isinstance(value, str) and ID_RE.fullmatch(value)):
            return f"its {name} is not 1 to 64 letters, digits, - or _ (got {_short(value)})"
    for name in PROFILE_FIELDS:
        value = data.get(name)
        if isinstance(value, str) and len(value) > MAX_PROFILE_NAME_CHARS:
            return f"its {name} is a name of {len(value):,} characters, longer than the {MAX_PROFILE_NAME_CHARS} " \
                   f"a profile name may have"
    instances, parts = data.get("instances"), data.get("parts")
    if not isinstance(instances, list) or not instances:
        return "it has no instances"
    for i, instance in enumerate(instances):
        problem = _instance_problem(i, instance)
        if problem:
            return problem
    if not isinstance(parts, dict):
        return "its parts are not an object"
    for key, part in parts.items():
        problem = _part_problem(key, part)
        if problem:
            return problem
    return None


def _min_width(hull):
    """The convex hull's least width over every direction, and its diameter, by rotating
    calipers: for each side, the corner farthest from it, found by moving on from the last
    side's (the distance rises and then falls round a convex polygon), gives the width across
    that side and the pairs of corners the diameter is among. Time and memory grow with the
    corners, not with their pairs, so a hull of 19,660 corners costs no more than a few
    hundred kilobytes."""
    points = np.asarray(hull, dtype=np.float64).reshape(-1, 2)
    if len(points) < 3:
        return 0.0, float(np.ptp(points, axis=0).max()) if len(points) else 0.0
    points = points[np.any(points != np.roll(points, 1, axis=0), axis=1)]      # no corner twice in a row
    n = len(points)
    if n < 3:
        return 0.0, float(np.hypot(*(points[0] - points[-1])))
    xs, ys = points[:, 0].tolist(), points[:, 1].tolist()

    def across(i, k, j):            # twice the area of corners i, k, j: the height of j over side i-k times its length
        return abs((xs[k] - xs[i]) * (ys[j] - ys[i]) - (ys[k] - ys[i]) * (xs[j] - xs[i]))

    def far(i, j):
        return (xs[i] - xs[j]) ** 2 + (ys[i] - ys[j]) ** 2

    best, longest, j = math.inf, 0.0, 1
    for i in range(n):
        k = (i + 1) % n
        length = math.hypot(xs[k] - xs[i], ys[k] - ys[i])
        steps = 0
        while steps < n and across(i, k, (j + 1) % n) >= across(i, k, j):
            j = (j + 1) % n
            steps += 1
            longest = max(longest, far(i, j), far(k, j))
        longest = max(longest, far(i, j), far(k, j))
        best = min(best, across(i, k, j) / length)      # no side of no length: no corner twice in a row
    return best, math.sqrt(longest)


def _fits_somewhere(footprints, plate):
    """Whether the part could stand on the plate in some orientation at some angle: a
    necessary test (its least width fits the plate's short side, its diameter the diagonal,
    its height the printable height), so a part it refuses can truly fit nowhere."""
    width = plate["max"][0] - plate["min"][0] - 2 * plate["margin"]
    depth = plate["max"][1] - plate["min"][1] - 2 * plate["margin"]
    for footprint in footprints.values():
        least, diameter = _min_width(footprint["hull"])
        if (footprint["height"] <= plate["height"] + 1e-6 and least <= min(width, depth) + 1e-6
                and diameter <= math.hypot(width, depth) + 1e-6):
            return True
    return False


def _g(value):
    return f"{value:.4g}" if abs(value) < 1e6 else f"{value:.3g}"


def _size(health):
    return dict(zip("xyz", (_g(v) for v in health["size_mm"])))


def _plate_dims(plate):
    return {"px": round(plate["max"][0] - plate["min"][0], 1), "py": round(plate["max"][1] - plate["min"][1], 1),
            "pz": round(plate["height"], 1)}


def _server_profiles(fn):
    """fn(), with a profile file of the server's own that is missing or not a profile turned
    into slice.profile_unreadable."""
    try:
        return fn()
    except ProfileError:
        raise
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ProfileError(PROFILE_UNREADABLE_MESSAGE, f"{type(exc).__name__}: {exc}"[:500],
                           error_code="slice.profile_unreadable") from None


@functools.lru_cache(maxsize=1)
def _largest_plate():
    catalog = load_catalog()
    paths = [DEFAULT_PROFILES.printer] + [catalog.profile_path("printer", name) for name in catalog.printer_names()]
    plates = [plate_from_printer(json.loads(Path(path).read_text(encoding="utf-8"))) for path in paths]
    width = max(p["max"][0] - p["min"][0] for p in plates)
    depth = max(p["max"][1] - p["min"][1] for p in plates)
    return {"min": [0.0, 0.0], "max": [width, depth], "height": max(p["height"] for p in plates),
            "margin": MARGIN_MM, "printer": "the largest printer of the profile catalog"}


def largest_plate():
    """The plate a part is tested against on arrival: the widest, deepest and tallest of the
    default printer and every printer of the profile catalog, so the fit test stays a
    necessary one (a part it refuses fits no printer)."""
    return _server_profiles(_largest_plate)


def _capitalised(text):
    return text[:1].upper() + text[1:]


def check_part(data, units):
    """The checks on a part when it arrives: its analysis for the part store
    ({footprints, health, triangles}), or a MeshError (ProfileError when the server's own
    printer profiles cannot be read). The part is read in its units, scaled to millimetres
    first; its sentences say "This part" and its report's `where` names nothing, since an
    upload carries no name. Its refusals carry UPLOAD_REMEDIES' remedy and no action."""
    try:
        plate = largest_plate()
    except ProfileError as exc:
        exc.message = UPLOAD_PROFILE_UNREADABLE_MESSAGE      # a failure of the service: its detail's first line
        raise
    try:
        mesh = read_binary_stl(data, UPLOAD_NAME, source=UPLOAD_SOURCE, scale=UNITS[units])
        footprints = orientation_footprints(mesh)
        if not _fits_somewhere(footprints, plate):
            raise MeshError(limits.PART_TOO_LARGE_ANY_PRINTER_MESSAGE.format(name=UPLOAD_NAME, **_size(mesh.health),
                                                                             **_plate_dims(plate)),
                            f"{UPLOAD_SOURCE}: {mesh.health['size_mm']} mm in {units}, against {plate['printer']} "
                            f"({plate['max'][0]} x {plate['max'][1]} x {plate['height']} mm)",
                            "slice.part_too_large")
    except MeshError as exc:
        exc.message, exc.where = _capitalised(exc.message), {}
        exc.remedy, exc.no_action = UPLOAD_REMEDIES[exc.error_code], True
        raise
    return {"footprints": footprints, "health": mesh.health, "triangles": mesh.triangles}


def part_record(entry):
    """The part's record (contracts/slice-http-interface.md, "POST /parts"): its hash, units,
    measurements and warnings, without `where`, since an upload carries no part name."""
    health = entry.analysis["health"]
    warnings = [{"code": w["code"], "message": _capitalised(w["message"]), "detail": w["detail"]}
                for w in health_warnings(health, UPLOAD_NAME, entry.units)]
    return {"sha256": entry.sha256, "units": entry.units,
            "measurements": {"triangles": entry.analysis["triangles"], "size_mm": list(health["size_mm"]),
                             "volume_mm3": health["volume_mm3"] if health["watertight"] else None},
            "warnings": warnings}


def upload_part(store, user_key, units, data):
    """Check one uploaded part and keep it in the part store: (its record, its StoredPart,
    whether it was new). The same bytes again under the same user key and units answer the
    same record and count as a use. Raises MeshError, ProfileError, or OSError when the part
    store cannot be written."""
    sha256 = hashlib.sha256(data).hexdigest()
    entry = store.get(user_key, sha256, units)
    if entry is not None:
        store.touch([entry])
        return part_record(entry), entry, False
    analysis = check_part(data, units)
    entry, new = store.put(user_key, units, sha256, data, analysis)     # not new when another upload was first
    return part_record(entry), entry, new


def _listed(problems):
    """The placement problems' sentences for a refusal's detail: at most MAX_LISTED_PROBLEMS."""
    listed = "; ".join(p["message"] for p in problems[:MAX_LISTED_PROBLEMS])
    if len(problems) > MAX_LISTED_PROBLEMS:
        listed += f"; and {len(problems) - MAX_LISTED_PROBLEMS:,} more"
    return listed


def parts_missing(missing):
    """The one refusal of a plate configuration whose parts the part store does not hold:
    `missing` is [{key, sha256, units}] in the order of the plate configuration's parts."""
    message = PART_MISSING_MESSAGE if len(missing) == 1 else PARTS_MISSING_MESSAGE.format(count=len(missing))
    detail = "missing from the part store: " + ", ".join(f"{m['sha256']} ({m['units']})" for m in missing)
    return PlateConfigurationRefused(message, detail, where={"missing_parts": [dict(m) for m in missing]},
                                     error_code="slice.part_missing", remedy=PARTS_MISSING_REMEDY)


def _checked_part(key, part, entry, plate):
    """Step 4 for one part found in the part store: its CheckedPart, or slice.part_too_large
    when it fits the plate's own printer in no orientation."""
    name, health = part["name"], entry.analysis["health"]
    footprints = dict(entry.analysis["footprints"])
    if not _fits_somewhere(footprints, plate):
        message = limits.PART_TOO_LARGE_RAFT_MESSAGE if plate["raft"] else limits.PART_TOO_LARGE_MESSAGE
        raise MeshError(message.format(name=name, **_size(health), **_plate_dims(plate)),
                        f"part {key!r} ({entry.sha256}, {entry.units}): {health['size_mm']} mm on printer "
                        f"{plate.get('printer')!r}", "slice.part_too_large", {"part": name})
    return CheckedPart(name=name, stl_path=entry.path, footprints=footprints, triangles=entry.analysis["triangles"],
                       health=health, warnings=health_warnings(health, name, entry.units), scale=UNITS[entry.units],
                       sha256=entry.sha256, units=entry.units)


class _PartMeshes:
    """The meshes of one plate configuration's parts, each read from the part store at most
    once while the plate is checked, in its units (mesh.read_mesh: the part passed every
    check on a part when it arrived). A file gone from the part store meanwhile makes the
    part missing."""

    def __init__(self, entries):
        self._entries = entries
        self._meshes = {}

    def __call__(self, ref):
        if ref not in self._meshes:
            self._meshes[ref] = read_mesh(self._read(ref), self._entries[ref].scale)
        return self._meshes[ref]

    def drop(self, ref):
        """Forget a part's mesh, to free its memory."""
        self._meshes.pop(ref, None)

    def triangles(self, ref):
        """The part's triangles (mesh.read_triangles), read again, not kept."""
        return read_triangles(self._read(ref), self._entries[ref].scale)

    def _read(self, ref):
        part = self._entries[ref]
        try:
            return part.stl_path.read_bytes()
        except OSError:
            raise parts_missing([{"key": ref, "sha256": part.sha256, "units": part.units}]) from None


def _place_rotations(instances, entries, meshes):
    """The footprint of each rotation an instance turns its part by, added to that part's
    footprints under the rotation (plate.turn_of)."""
    for instance in instances:
        if "rotation" not in instance:
            continue
        ref, turn = instance["ref"], tuple(instance["rotation"])
        part = entries[ref]
        if turn not in part.footprints:
            part.footprints[turn] = turned_footprint(meshes(ref), quaternion_matrix(turn))


def _shadows(instances, entries, meshes, regions):
    """The Shadows of the instances `regions` names (plate.check_placement's `shadows`).

    Each part's edges are paired once and each of its turns projected once, its outline and
    anchors kept for the turn about the footprint's centre, in single precision (to a few
    hundred-thousandths of a millimetre); each part's mesh is then dropped. Past
    plate.OUTLINE_SEGMENTS segments made in all, no more outline is made: plate._OutOfWork.
    An instance's outline is placed when asked for, and only its part near the instances it
    is tested against is handed out. `holds` reads a part's triangles again and projects
    each turn it is asked about once."""
    by_part = {}
    for i in regions:
        instance = instances[i]
        by_part.setdefault(instance["ref"], {}).setdefault(turn_of(instance), []).append(i)
    turned, made = {}, 0
    for ref, turns in by_part.items():
        mesh = meshes(ref)
        table = edge_table(mesh)
        for turn in turns:
            segments, anchors = outline(mesh, table, turn_matrix(turn))
            made += len(segments)
            if made > placement_rules.OUTLINE_SEGMENTS:
                meshes.drop(ref)
                raise placement_rules._OutOfWork()
            centre = np.asarray(entries[ref].footprints[turn]["offset"][:2], dtype=np.float64)
            turned[ref, turn] = ((segments - centre).astype(np.float32), (anchors - centre).astype(np.float32))
        del table
        meshes.drop(ref)

    def move(i):
        instance = instances[i]
        return _cos_sin(instance["angle"]), (0.0, 0.0), instance["x"], instance["y"]

    def outline_of(i):
        segments, _ = turned[instances[i]["ref"], turn_of(instances[i])]
        return near(placed(segments.astype(np.float64), *move(i)), regions[i])

    def anchors_of(i):
        return placed(turned[instances[i]["ref"], turn_of(instances[i])][1].astype(np.float64), *move(i))

    def holds(asked, work):
        answers, by_turn = {}, {}
        for i in asked:
            by_turn.setdefault((instances[i]["ref"], turn_of(instances[i])), []).append(i)
        for (ref, turn), indices in by_turn.items():
            triangles = Triangles(meshes.triangles(ref), turn_matrix(turn), entries[ref].footprints[turn]["offset"])
            answers.update((i, triangles.hold(unplaced(asked[i], *move(i)), work)) for i in indices)
        return answers

    def sizes(i):
        segments, anchors = turned[instances[i]["ref"], turn_of(instances[i])]
        return len(segments), len(anchors)
    return Shadows(outline_of, anchors_of, holds, sizes)


def _normalised(instance):
    """An instance's fields, its rotation divided by its length (contracts/plate-configuration.md)."""
    kept = {key: instance[key] for key in INSTANCE_FIELDS if key in instance}
    if "rotation" in kept:
        length = math.sqrt(sum(float(v) * float(v) for v in kept["rotation"]))
        kept["rotation"] = [float(v) / length for v in kept["rotation"]]
    return kept


def read_plate_configuration(data, find, environ=None):
    """The PlateConfiguration for a plate configuration's JSON value in its phase 2 form.
    `find(sha256, units)` is the part store's entry under the request's user key, or None.
    Raises PlateConfigurationRefused, MeshError, ProfileError, OverrideError or
    profile_check.FilamentOverrideError."""
    problem = _refuse_fields(data)
    if problem:
        raise PlateConfigurationRefused(BAD_CONFIGURATION_MESSAGE.format(problem=problem), problem)
    instances = data["instances"]
    if len(instances) > limits.MAX_INSTANCES:
        raise PlateConfigurationRefused(limits.TOO_MANY_INSTANCES_MESSAGE.format(count=len(instances)),
                                        f"{len(instances)} instances, cap {limits.MAX_INSTANCES}",
                                        error_code="slice.too_many_instances")
    used = list(dict.fromkeys(instance["ref"] for instance in instances))
    if len(used) > limits.MAX_PARTS:
        raise PlateConfigurationRefused(limits.TOO_MANY_PARTS_MESSAGE.format(count=len(used)),
                                        f"{len(used)} different parts, cap {limits.MAX_PARTS}",
                                        error_code="slice.too_many_parts")
    instances = [_normalised(c) for c in instances]
    filament, process = data.get("filament"), data.get("process")
    overrides = validate_overrides(data.get("overrides"))
    part_overrides = {key: validate_part_overrides(part.get("overrides"), part["name"])
                      for key, part in data["parts"].items()}
    filament_overrides = profile_check.plate_filament_overrides(data.get("filament_overrides"))

    def choose():
        profiles = choose_profiles(data.get("printer"), filament, process, nozzle_flow=data.get("nozzle_flow"),
                                   build_plate=data.get("build_plate"))
        check_build_plate(profiles, filament_overrides)
        printer = printer_profile(profiles)

        def under(values):
            supports, lift = supports_on(profiles, values), raft_lift_mm(profiles, values, printer)
            return supports, lift, plate_from_printer(printer, supports, lift)
        return profiles, under(overrides), {key: under({**overrides, **own}) for key, own in part_overrides.items()
                                            if own and key in used}
    # Supports, raft lift and plate: the plate configuration's, and those of each part with settings of its own.
    profiles, (supports, raft_lift, plate), by_part = _server_profiles(choose)
    parts = data["parts"]
    for i, c in enumerate(instances):
        if c["ref"] not in parts:
            raise PlateConfigurationRefused(PART_NOT_LISTED_MESSAGE,
                                            f"instance {i} names part {c['ref']!r}, which parts does not list",
                                            error_code="slice.part_missing")
    found, missing = {}, []
    for key, part in parts.items():
        if key in used:
            found[key] = find(part["sha256"], part["units"])
            if found[key] is None:
                missing.append({"key": key, "sha256": part["sha256"], "units": part["units"]})
    if missing:
        raise parts_missing(missing)
    own_plate = {ref: by_part[ref][2] if ref in by_part else plate for ref in used}
    entries = {ref: _checked_part(ref, parts[ref], found[ref], own_plate[ref]) for ref in used}
    for ref, (part_supports, part_lift, _plate) in by_part.items():
        entries[ref].overrides = part_overrides[ref]
        entries[ref].supports_on, entries[ref].raft_lift_mm = part_supports, part_lift
    meshes = _PartMeshes(entries)
    _place_rotations(instances, entries, meshes)
    volumes = [entries[c["ref"]].health["volume_mm3"] for c in instances]
    placing = {ref: {"name": e.name, "footprints": e.footprints, "plate": own_plate[ref]} for ref, e in entries.items()}
    problems = check_placement(instances, placing, plate,
                               shadows=lambda regions: _shadows(instances, entries, meshes, regions))
    del meshes
    labels = instance_labels([placing[c["ref"]]["name"] for c in instances])
    if problems:
        first = problems[0]
        index = first["instances"][0]
        where = {"part": placing[instances[index]["ref"]]["name"], "instance": labels[index]}
        remedy = first.get("remedy")
        if first["rule"] == "too_close":
            where["other_instance"] = labels[first["instances"][1]]
            between = pair_plate(*(own_plate[instances[i]["ref"]] for i in first["instances"]))
            remedy = (TOO_CLOSE_SUPPORTS_REMEDY if between["supports"] else
                      TOO_CLOSE_RAFT_REMEDY if between["raft"] else None)
        raise PlateConfigurationRefused(first["message"], _listed(problems), rule=first["rule"], where=where,
                                        error_code=PLACEMENT_CODES[first["rule"]], remedy=remedy)
    any_supports = any(by_part[ref][0] if ref in by_part else supports for ref in used)
    return PlateConfiguration(instances=instances, parts=entries, profiles=profiles, overrides=overrides,
                              filament=filament, process=process, printer=data.get("printer"), labels=labels,
                              supports_on=supports, raft_lift_mm=raft_lift,
                              estimated_peak_mb=limits.estimate_peak_mb(volumes, any_supports),
                              memory_ceiling_mb=limits.max_peak_mb(environ),
                              time_limit_s=limits.time_limit_s(environ),
                              expected_s=limits.estimate_seconds(volumes, any_supports),
                              delivered_name=delivered_file_name([e.name for e in entries.values()],
                                                                 data.get("local_time")),
                              plate_id=data["plate_id"], submission_id=data["submission_id"],
                              stored={ref: found[ref] for ref in used}, filament_overrides=filament_overrides)


def _unwritable(exc):
    return SliceError(OUTPUT_UNWRITABLE_MESSAGE, f"{type(exc).__name__}: {exc}", error_code="slice.output_unwritable")


def slice_plate_configuration(configuration, out_dir, *, stop=None, on_progress=None):
    """Slice a checked PlateConfiguration (read_plate_configuration) and return its
    SlicedFile: the sliced file at `<out_dir>/<delivered name>` and its summary. The HTTP
    interface's worker calls it. `stop` reaches the plate write (plate_3mf.write_plate_3mf)
    and the Orca run (slicer.run_process), `on_progress` the Orca run. Raises SliceError,
    SliceCancelled, or RuntimeError when Orca is not installed; errors.error_report turns
    any of them into an error report."""
    out_dir = Path(out_dir).resolve()
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        clean_stale_scratch(out_dir)          # left by a process that died mid-slice
        scratch = make_scratch(out_dir)
    except OSError as exc:
        raise _unwritable(exc) from None
    final = out_dir / configuration.delivered_name
    try:
        result = run_plate_configuration(configuration, scratch, stop=stop, on_progress=on_progress)
        try:
            # The scratch folder is inside out_dir, so this is a rename on one file system:
            # it replaces a file of the same name and fails on a folder of that name, so
            # `final` is always the sliced file itself. A sliced file Orca's own user wrote
            # is first copied into one of this process's own, which no later Orca can alter.
            source = Path(result.output_path)
            if source.stat().st_uid != os.getuid():
                own = scratch / f"{source.name}.own"
                shutil.copyfile(source, own)
                source = own
            os.replace(source, final)
        except OSError as exc:
            raise _unwritable(exc) from None
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    printer_file = (load_catalog().printer(configuration.printer) or {}).get("printer_file")
    summary = {"file": configuration.delivered_name, **({"printer_file": printer_file} if printer_file else {}),
               "instances": len(configuration.instances), **result.summary(),
               "part_warnings": configuration.part_warnings(),
               **(result.plate_needs if result.plate_needs is not None else plate_needs(configuration.profiles))}
    return SlicedFile(path=final, summary=summary, peak_rss_kb=result.peak_rss_kb, wall_s=result.wall_s,
                      cpu_s=result.cpu_s,
                      memory_note=result.memory_note, stop_note=result.stop_note)
