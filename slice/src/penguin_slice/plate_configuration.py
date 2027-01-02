"""One checked plate configuration (the instances, the parts they use, the profiles) and
its slice job's work on it: the plate 3MF, the Orca run and the name guard.

service.py builds a PlateConfiguration once the plate configuration has passed every check
and calls run_plate_configuration in the slice job's own scratch directory.
"""
import json
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from . import filament_build, limits, settings_table
from .build_plates import BUILD_PLATES
from .catalog import CatalogError, process_values
from .mesh import contact_area_mm2, first_layer_section, read_binary_stl
from .plate import turn_matrix, turn_of
from .plate_3mf import check_plate_names, write_plate_3mf
from .print_config import NOZZLE_FLOWS, build_plate_of, plate_needs, printer_profile, write_process_with_overrides
from .slicer import SCRATCH_UNWRITABLE_MESSAGE, SliceError, SliceProfiles, plate_object_names, say_supports_meet, slice_plate

MODEL_FILE = "plate.3mf"
PROCESS_FILE = "process.json"
PRINTER_FILE = "printer.json"
SLICE_DIR = "slice"

# The plate configuration's fields of "The nozzle's flow and the filament's changes"
# (contracts/plate-configuration.md), checked here by their form (form_only_problem):
# `nozzle_flow`, a companion of `printer`, and `filament_overrides`, an object of strings.
# `nozzle_flow` chooses the printer type and nozzle (print_config.choose_profiles, which the
# service calls with it); `filament_overrides`, checked against the table's filament settings
# (profile_check.plate_filament_overrides), are written into the slice job's own filament
# profile (filament_build) in run_plate_configuration.
NOZZLE_FLOW_WORDS = ("standard", "high_flow")


def _short(value):
    try:
        return repr(value)[:120]
    except RecursionError:
        return "a value nested too deeply"


def form_only_problem(data):
    """What is wrong with the form of `nozzle_flow`, `build_plate` and `filament_overrides` in the plate
    configuration `data` (a dict), in words a user can act on, or None."""
    if "nozzle_flow" in data:
        flow = data["nozzle_flow"]
        if not (isinstance(flow, str) and flow in NOZZLE_FLOW_WORDS):
            return f'its nozzle_flow is not "standard" or "high_flow" (got {_short(flow)})'
        if data.get("printer") is None:
            return "its nozzle_flow is given without a printer"
    if "build_plate" in data:
        word = data["build_plate"]
        if not (isinstance(word, str) and word in BUILD_PLATES):
            return f"its build_plate is not one of {', '.join(BUILD_PLATES)} (got {_short(word)})"
        if data.get("printer") is None:
            return "its build_plate is given without a printer"
    if "filament_overrides" in data:
        overrides = data["filament_overrides"]
        if not isinstance(overrides, dict):
            return f"its filament_overrides are not an object (got {_short(overrides)})"
        for name, value in overrides.items():
            if not isinstance(name, str):
                return f"its filament_overrides have a name that is not text (got {_short(name)})"
            if not isinstance(value, str):
                shown = name[:120] if name.isprintable() else _short(name)
                return f"its filament_overrides give {shown} a value that is not text (got {_short(value)})"
    return None


@dataclass
class CheckedPart:
    """One part of a plate configuration, as it passed the checks (service._checked_part).
    `stl_path` is its file in the part store, and once the slice job is accepted the slice
    job's own hold on it; `footprints` are under each turn its instances use
    (plate.turn_of); `scale` turns its units into millimetres."""
    name: str
    stl_path: Path
    footprints: dict
    triangles: int
    health: dict = field(default_factory=dict)       # mesh.analyse
    warnings: list = field(default_factory=list)     # mesh.part_warnings
    scale: float = 1.0
    sha256: str | None = None
    units: str = "mm"
    overrides: dict = field(default_factory=dict)    # the part's own settings, over the plate's
    supports_on: bool | None = None                  # with its own settings; None: as the plate
    raft_lift_mm: float | None = None                # with its own settings; None: as the plate


@dataclass
class PlateConfiguration:
    """`profiles` are the chosen catalog (or default) files; `overrides` are Orca process
    keys from print_config.validate_overrides; `filament` and `process` are the names;
    `labels` the instances' names; `estimated_peak_mb` and `expected_s` the memory and time
    models' estimates (limits.py)."""
    instances: list[dict]
    parts: dict[str, CheckedPart]
    profiles: SliceProfiles
    overrides: dict[str, str]
    filament: str | None
    process: str | None
    delivered_name: str
    printer: str | None = None
    labels: list = field(default_factory=list)
    supports_on: bool = False
    raft_lift_mm: float = 0.0           # how far the plate's raft lifts each instance; 0: no raft
    estimated_peak_mb: int | None = None
    expected_s: float | None = None
    memory_ceiling_mb: int | None = None  # the watchdog's ceiling; None: limits.max_peak_mb()
    time_limit_s: int | None = None       # the longest Orca may run; None: limits.PLATE_SLICE_TIMEOUT_S
    work_dir: Path | None = None        # the HTTP interface's folder for this slice job's files
    plate_id: str | None = None
    submission_id: str | None = None
    stored: dict = field(default_factory=dict)     # ref -> its part_store.StoredPart
    # The checked filament changes (profile_check.plate_filament_overrides), written over the
    # filament profile into the slice job's own file; empty: Orca reads the catalog's file.
    filament_overrides: dict = field(default_factory=dict)

    def triangles(self):
        return sum(self.parts[instance['ref']].triangles for instance in self.instances)

    def supports_of(self, ref):
        """Whether the part's instances are sliced with supports: by its own settings, else the plate's."""
        own = self.parts[ref].supports_on
        return self.supports_on if own is None else own

    def raft_lift_of(self, ref):
        """How far a raft lifts the part's instances: by its own settings, else the plate's."""
        own = self.parts[ref].raft_lift_mm
        return self.raft_lift_mm if own is None else own

    def part_named(self, label):
        """The ref of the part the instance `label` is of, or None."""
        return next((instance['ref'] for name, instance in zip(self.labels, self.instances) if name == label), None)

    def part_warnings(self):
        """Every part's warnings, in the order the instances first use the parts."""
        return [warning for part in self.parts.values() for warning in part.warnings]

    def describe(self):
        """The plate configuration for the server log: profiles, overrides, parts and instances,
        and the slice job's start figures (contracts/slice-http-interface.md, "Fields the Sentry
        sender reads"): `parts_bytes`, the sum of the parts' bytes in the part store;
        `printer_profile` and `nozzle_flow`, the printer profile's name (the catalog's, else the
        profile file's own) and its nozzle flow; `build_plate`, the build plate's word;
        `override_count` and `part_override_count`, the plate's overrides and the parts' own;
        and `supports`, whether any instance has them."""
        supports = any(self.supports_of(ref) for ref in self.parts)
        profile_name, nozzle_flow, build_plate = self._printer_figures()
        sizes = [self.stored[ref].size for ref in self.parts if ref in self.stored]
        return {
            "plate_id": self.plate_id, "submission_id": self.submission_id,
            "printer": self.printer, "filament": self.filament, "process": self.process,
            "overrides": dict(self.overrides), "supports_on": self.supports_on,
            "parts_bytes": sum(sizes) if sizes else None, "printer_profile": profile_name,
            "nozzle_flow": nozzle_flow, "build_plate": build_plate, "override_count": len(self.overrides),
            "part_override_count": sum(len(p.overrides) for p in self.parts.values()), "supports": supports,
            "estimated_peak_mb": self.estimated_peak_mb, "memory_ceiling_mb": self.memory_ceiling_mb,
            "time_limit_s": self.time_limit_s, "expected_s": self.expected_s,
            "part_count": len(self.parts), "instance_count": len(self.instances),
            "parts": {ref: {"name": p.name, "sha256": p.sha256, "units": p.units, "triangles": p.triangles,
                            "bytes": self.stored[ref].size if ref in self.stored else None,
                            **{k: p.health.get(k) for k in (
                "size_mm", "volume_mm3", "volume_basis", "watertight", "shells", "open_edges")},
                "warnings": [w["code"] for w in p.warnings],
                **({"overrides": dict(p.overrides)} if p.overrides else {})} for ref, p in self.parts.items()},
            "instances": [{"name": label, **instance} for label, instance in zip(self.labels, self.instances)],
        }

    def _printer_figures(self):
        """(printer profile name, nozzle flow, build plate) from the chosen printer profile; each None when
        it cannot be read, never a failure: they are figures for the log."""
        try:
            profile = printer_profile(self.profiles)
        except (OSError, ValueError, TypeError):
            return self.printer, None, None
        name = self.printer or (profile.get("name") if isinstance(profile.get("name"), str) else None)
        flow = profile.get("nozzle_volume_type")
        flow = flow[0] if isinstance(flow, list) and flow else flow
        return name, NOZZLE_FLOWS.get(flow) if isinstance(flow, str) else None, build_plate_of(profile)


ONE_INSTANCE_MEMORY_REMEDY = "Split the part in CAD into smaller pieces, or simplify it, and slice again."
ONE_INSTANCE_TIMEOUT_REMEDY = "Try again; if it is too slow again, simplify the part or split it in CAD."
PART_REASONS = ("slice.no_layers", "slice.print_empty")
REST_AREA_MM2 = 0.01          # an instance whose faces on the plate add up to less rests on no face
FIRST_LAYER_MM, FIRST_LINE_MM = 0.3, 0.62        # the default process's first layer: height, line width
# A warning of Orca's debug log, as slicer.orca_failure puts it into SliceError.details. The
# lazy match is whole for every label: a label (plate.instance_labels) has no space before its " #n".
LOGGED_OBJECT_RE = re.compile(r"orca debug log warning: It seems object (.+?) has ")
REST_MESSAGE = ("{label} touches the plate only along an edge or at a point, so the slicer can give it no first "
                "layer.")
# Such an instance slices only with supports and a raft both: the remedy names what is missing,
# in the Settings step's words.
REST_REMEDY = ("Lay the part on one of its own flat faces, or turn Supports on and set Bed adhesion to Raft, and "
               "slice again.")
REST_REMEDY_SUPPORTS = "Lay the part on one of its own flat faces, or set Bed adhesion to Raft, and slice again."
REST_REMEDY_RAFT = "Lay the part on one of its own flat faces, or turn Supports on, and slice again."
# Orca's -51, settings it refuses before slicing (slicer.SETTINGS_REFUSED_MESSAGE first).
CHANGED_SETTINGS_NAMED = 5    # settings the sentence names, at most (*proposed*)
SETTINGS_CHANGED_MESSAGE = "This plate changes {settings} from the profile."
SETTING_BACK_REMEDY = "Put that setting back to the profile's value, and slice again."
SETTINGS_BACK_REMEDY = "Put one of those settings back to the profile's value, and slice again."
SETTINGS_OTHER_REMEDY = "Choose other print settings, and slice again."


def _fit_to_plate(exc, configuration):
    """What Orca's failure can say about this plate that Orca did not: on a plate of one
    instance, out of memory, a sliced file too large or a timeout cannot be helped by
    removing instances; with one
    part, Orca's reason for an empty print is that part's."""
    if len(configuration.instances) == 1:
        if exc.error_code in ("slice.out_of_memory", "slice.output_too_large"):
            exc.remedy, exc.no_action = ONE_INSTANCE_MEMORY_REMEDY, True
        elif exc.error_code == "slice.timeout":
            exc.remedy, exc.no_action = ONE_INSTANCE_TIMEOUT_REMEDY, True
    if exc.error_code in PART_REASONS and len(configuration.parts) == 1:
        exc.where = dict(exc.where, part=next(iter(configuration.parts.values())).name)
    if any(part.overrides for part in configuration.parts.values()):
        _by_the_parts_own_supports(exc, configuration)
    if exc.error_code == "slice.orca_failed" and exc.code == -100:
        _explain_an_edge(exc, configuration)
    if exc.error_code == "slice.empty_layers":
        _explain_an_edge_on_a_raft(exc, configuration)
    if exc.error_code == "slice.bad_overrides":
        _name_the_changed_settings(exc, configuration)


def _by_the_parts_own_supports(exc, configuration):
    """slicer.py reads whether the plate has supports from its process profile; where a part
    has settings of its own, the instances the failure names decide (every instance when it
    names none): a gap above a part with supports is not helped by turning them on, and two
    instances' paths may be their supports' though the plate has none."""
    named = [configuration.part_named(exc.where.get(key)) for key in ("instance", "other_instance")]
    refs = [ref for ref in named if ref is not None] or list(configuration.parts)
    supports = any(configuration.supports_of(ref) for ref in refs)
    if exc.error_code in ("slice.empty_layers", "slice.empty_layers_with_supports"):
        exc.error_code = "slice.empty_layers_with_supports" if supports else "slice.empty_layers"
    elif exc.error_code == "slice.orca_too_close":
        say_supports_meet(exc, supports)


def _process_values(configuration):
    """The slice job's process profile as a dict; {} when it cannot be read."""
    try:
        process = json.loads(Path(configuration.profiles.process).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        process = {}
    return process if isinstance(process, dict) else {}


def _same_value(profile_value, value):
    """Whether an override says what the profile says: the same text, or the same number
    written otherwise ("0.240" and "0.24")."""
    if profile_value == value:
        return True
    try:
        return float(str(profile_value)) == float(str(value))
    except ValueError:
        return False


def _name_the_changed_settings(exc, configuration):
    """Orca's -51, settings it refuses before slicing: the sentence names, by Orca's labels
    (the table of settings), the settings this plate changes from its process profile, the
    first CHANGED_SETTINGS_NAMED of them in the order of `overrides`, then those each part
    changes from the plate's, naming the part, and the remedy puts one back; with none changed, the remedy is to choose other settings."""
    process = _process_values(configuration)
    table = settings_table.load()               # read already: the overrides were checked against it
    # What Orca slices with when nothing replaces it (Orca's default for a setting the
    # profile file leaves out), as the catalog worked it out at start; the profile file for
    # the rest (the default set's process, which the catalog does not hold).
    try:
        worked_out = process_values().get(process.get("name"), {})
    except (CatalogError, settings_table.TableUnreadable):
        worked_out = {}
    process = {**process, **worked_out}
    changed = [table.entries.get(name, {"label": name})["label"]
               for name, value in configuration.overrides.items() if not _same_value(process.get(name), value)]
    process.update(configuration.overrides)
    changed += [f"{table.entries.get(name, {'label': name})['label']} for {part.name}"
                for part in configuration.parts.values()
                for name, value in part.overrides.items() if not _same_value(process.get(name), value)]
    if not changed:
        exc.remedy = SETTINGS_OTHER_REMEDY
        return
    named = changed[:CHANGED_SETTINGS_NAMED]
    if len(changed) > CHANGED_SETTINGS_NAMED:
        listed = f"{', '.join(named)} and {len(changed) - CHANGED_SETTINGS_NAMED} more"
    elif len(named) > 1:
        listed = f"{', '.join(named[:-1])} and {named[-1]}"
    else:
        listed = named[0]
    exc.message = f"{exc.message} " + SETTINGS_CHANGED_MESSAGE.format(settings=listed)
    exc.remedy = SETTINGS_BACK_REMEDY if len(changed) > 1 else SETTING_BACK_REMEDY


def _first_layer(configuration, part):
    """The first layer's height and line width, in mm, from the slice job's process profile
    with its overrides and the part's own; the default process's (FIRST_LAYER_MM, FIRST_LINE_MM) for a value
    that is missing or not a length in millimetres (Orca's 0 for "automatic", a percentage)."""
    values = {**_process_values(configuration), **configuration.overrides, **part.overrides}

    def length(key, default):
        try:
            value = float(str(values.get(key, default)))
        except ValueError:
            return default
        return value if 0 < value < 10 else default
    return length("initial_layer_print_height", FIRST_LAYER_MM), length("initial_layer_line_width", FIRST_LINE_MM)


def resting_on_no_face(configuration):
    """The labels of the instances that rest on no face of their own, in the order of the
    instances: their faces on the plate add up to less than REST_AREA_MM2
    (mesh.contact_area_mm2), and their section at the middle of the first layer
    (mesh.first_layer_section) is nowhere as wide as one line of the first layer. A ball or
    a lying tube touches the plate at a point or along a line too, but is millimetres across
    there and prints."""
    meshes, resting, labels = {}, {}, []
    for label, instance in zip(configuration.labels, configuration.instances):
        part = configuration.parts[instance['ref']]
        if instance['ref'] not in meshes:
            meshes[instance['ref']] = read_binary_stl(part.stl_path.read_bytes(), part.name, scale=part.scale)
        turn = (instance['ref'], turn_of(instance))
        if turn not in resting:
            mesh, matrix = meshes[instance['ref']], turn_matrix(turn[1])
            height, line = _first_layer(configuration, part)
            resting[turn] = (contact_area_mm2(mesh, matrix) < REST_AREA_MM2
                             and first_layer_section(mesh, matrix, height / 2).buffer(-line / 2).is_empty)
        if resting[turn]:
            labels.append(label)
    return labels


def _logged_objects(details):
    """The instances Orca's debug log warned of, as SliceError.details carries its warnings."""
    return {m.group(1) for line in details.splitlines() for m in [LOGGED_OBJECT_RE.match(line)] if m}


def _explain_an_edge(exc, configuration):
    """Orca's general failure, when an instance rests on no face of its own: the pinned Orca
    then finds its first layer empty ("One object has an empty first layer and can't be
    printed", a reason it writes to no file) and refuses the plate, with supports off and on;
    with supports and a raft it slices. A part that cannot be read again, or a debug log that
    warns of other instances only, leaves Orca's general failure as it is: the service never
    names an instance the evidence does not point to."""
    try:
        labels = resting_on_no_face(configuration)
    except Exception:          # noqa: BLE001 - the explanation is a help, never a new failure
        return
    logged = _logged_objects(exc.details)
    if not labels or (logged and not logged & set(labels)):
        return
    supports = configuration.supports_of(configuration.part_named(labels[0]))
    _say_it_rests_on_an_edge(exc, labels, REST_REMEDY_SUPPORTS if supports else REST_REMEDY)


def _say_it_rests_on_an_edge(exc, labels, remedy):
    exc.error_code = "slice.rests_on_an_edge"
    exc.message = REST_MESSAGE.format(label=labels[0])
    exc.where = dict(exc.where, instance=labels[0])
    exc.remedy = remedy
    exc.details = f"resting on no face of its own: {', '.join(labels)}\n{exc.details}"


def _explain_an_edge_on_a_raft(exc, configuration):
    """With a raft and supports off the same instance fails otherwise: Orca prints the raft,
    finds nothing in the instance's own first layers and says "empty layer between 1.2 and
    1.78", heights that count the raft. When the gap it names starts no higher than the raft
    lifts the instance, and that instance rests on no face of its own, there is no gap in the
    part to repair: the report says what the same instance's does without a raft."""
    ref = configuration.part_named(exc.where.get("instance"))
    if ref is None or not configuration.raft_lift_of(ref):
        return
    try:
        labels = resting_on_no_face(configuration)
    except Exception:          # noqa: BLE001 - the explanation is a help, never a new failure
        return
    if exc.where.get("instance") not in labels or exc.where["height_mm"] > configuration.raft_lift_of(ref) + 0.01:
        return
    del exc.where["height_mm"]         # a height that counts the raft, not one of the part's
    exc.orca_sentence = None
    named = exc.where["instance"]
    _say_it_rests_on_an_edge(exc, [named] + [label for label in labels if label != named], REST_REMEDY_RAFT)


def run_plate_configuration(configuration, scratch, stop=None, on_progress=None):
    """Write the plate's 3MF and the slice job's own profiles into `scratch` (the printer
    profile copied, the filament profile copied or built with the filament changes, the
    process with the overrides merged), slice and check that Orca sliced every instance.
    Returns the SliceResult; raises SliceError or SliceCancelled.

    Every file Orca reads is in `scratch`, the one place the slice service shares with Orca's
    own user in the slice container (slicer.share_with_orca); the catalog's assembled files
    sit in a folder of the slice service's own, which that user cannot reach."""
    scratch = Path(scratch)
    report = on_progress or (lambda stage, fraction, message: None)
    report("building_plate", None, "Building the plate")
    model = scratch / MODEL_FILE
    parts = {ref: {'name': part.name, 'stl_path': part.stl_path, 'footprints': part.footprints, 'scale': part.scale,
                   'overrides': part.overrides}
             for ref, part in configuration.parts.items()}
    try:
        names = write_plate_3mf(model, configuration.instances, parts, stop=stop)
        process = write_process_with_overrides(configuration.profiles.process, configuration.overrides,
                                               scratch / PROCESS_FILE)
        printer = Path(shutil.copyfile(configuration.profiles.printer, scratch / PRINTER_FILE))
        if configuration.filament_overrides:
            filament = filament_build.write_filament(configuration.profiles.filament,
                                                     configuration.filament_overrides, scratch)
        else:
            filament = Path(shutil.copyfile(configuration.profiles.filament, scratch / filament_build.FILAMENT_FILE))
        profiles = SliceProfiles(printer, filament, process)
    except OSError as exc:
        # A full disk, or a scratch folder that cannot be written.
        raise SliceError(SCRATCH_UNWRITABLE_MESSAGE, f"{type(exc).__name__}: {exc}",
                         error_code="slice.scratch_unwritable") from None
    try:
        result = slice_plate(model, profiles, scratch / SLICE_DIR, stop=stop, on_progress=on_progress,
                             memory_ceiling_mb=configuration.memory_ceiling_mb,
                             timeout_s=configuration.time_limit_s or limits.PLATE_SLICE_TIMEOUT_S)
    except SliceError as exc:
        _fit_to_plate(exc, configuration)
        raise
    report("reading_result", None, "Reading the sliced file")
    check_plate_names(names, plate_object_names(result.output_path))
    try:
        _check_size(result.output_path)
    except SliceError as exc:
        _fit_to_plate(exc, configuration)
        raise
    result.plate_needs = plate_needs(profiles)         # read while the slice job's own files are there
    return result


def _check_size(path):
    """The third guard after a good slice: a sliced file is at most limits.MAX_SLICED_FILE_BYTES."""
    size, cap = Path(path).stat().st_size, limits.MAX_SLICED_FILE_BYTES
    if size > cap:
        raise SliceError(limits.OUTPUT_TOO_LARGE_MESSAGE,
                         f"{Path(path).name}: {size:,} bytes, over the limit of {cap:,} bytes",
                         error_code="slice.output_too_large")
