"""The adapter from the slice service's exceptions to an error report
(contracts/error-report.md).

Each exception the slice service raises carries its error code (`error_code`), its own
sentence (`message`), the evidence for the log (`details`) and, when known, the part,
instance or height (`where`). The adapter adds the `remedy`, the `action`, `retryable` and
the stage from CODES, and, on the two failures about a gap (ORCA_SENTENCE_CODES), Orca's own
sentence. The remedies of CODES are a slice's; an upload (POST /parts) answers with
service.UPLOAD_REMEDIES instead, and no action. Orca's return codes and their error codes are
in slicer.ORCA_RETURN_CODES, the one table of them.

Every code is of one of the contract's two kinds. A failure the user can act on keeps its own
sentence and remedy. A failure of the service (SERVICE_CODES, and slice.part_missing without
`missing_parts`) shows a user the service's words, the same for all of them, and no action;
its own sentence leads its `detail`, which keeps the evidence after it, so the log alone tells
the failures apart.
"""
import traceback

from .jobs import GENERIC_FAILURE, SERVICE_MESSAGE, SERVICE_REMEDY, JobFailure, QueueFull, Stopping, exception_text
from .mesh import MeshError
from .plate import TOO_CLOSE_REMEDY
from .print_config import ProfileError
from .profile_check import FilamentOverrideError, UnknownFilament
from .service import PlateConfigurationRefused
from .settings_table import OverrideError, TableUnreadable
from .slicer import UNSTARTABLE_MESSAGE, SliceCancelled, SliceError

# The queue's refusal had no sentence of its own; this is the original route's.
BUSY_MESSAGE = "The slicer is busy with other plates."
# A submission while the slice service stops (contracts/examples/slice-http/stopping.json).
STOPPING_MESSAGE = "The slicer is restarting."
REEXPORT_REMEDY = "Export the part again and send a new slice."

# The failures of the service (contracts/error-report.md, "Every code and its kind"). Their
# remedy in CODES is the service's, which _report gives them all.
SERVICE_CODES = (
    "slice.no_user_key", "slice.bad_plate_configuration", "slice.profile_unreadable", "slice.bad_units",
    "slice.scratch_unwritable", "slice.orca_missing", "slice.orca_unstartable", "slice.cancelled",
    "slice.orca_crashed", "slice.orca_killed", "slice.no_output", "slice.unreadable_output", "slice.no_gcode",
    "slice.output_unwritable", "slice.unknown_job", "slice.not_ready", "slice.file_gone", "slice.bad_request",
    "slice.unexpected",
)

# code -> (stage, retryable, action, remedy). Every code the slice service can produce;
# slice/README-details.md lists the same codes in this order, and tests/test_errors.py produces
# each on purpose and states what its report must say.
CODES = {
    "slice.no_user_key": ("checking", False, None, SERVICE_REMEDY),
    "slice.bad_plate_configuration": ("checking", False, None, SERVICE_REMEDY),
    "slice.too_many_instances": ("checking", False, "lower_quantities",
                                 "Lower some quantities and print the rest later."),
    "slice.too_many_parts": ("checking", False, None,
                             "Use fewer different parts and print the rest later."),
    "slice.unknown_printer": ("checking", False, None,
                              "Choose a printer from the list, and slice again."),
    "slice.profiles_not_offered": ("checking", False, "choose_profiles",
                                   "Choose a filament and print settings from the lists and slice again."),
    "slice.bad_overrides": ("checking", False, "choose_profiles",
                            "Change that setting to a value it takes, or back to the profile's, and slice again."),
    "slice.bad_filament_overrides": ("checking", False, "choose_profiles",
                                     "Change that setting to a value it takes, or back to the profile's, and slice "
                                     "again."),
    "slice.unknown_filament": ("checking", False, None, "Choose a filament from the list."),
    "slice.setting_past_printer_limit": ("checking", False, "choose_profiles",
                                         "Change that setting, or choose another printer."),
    "slice.profile_unreadable": ("checking", False, None, SERVICE_REMEDY),
    # With missing_parts (service.parts_missing, its own remedy) the user can act on it; without,
    # an instance names a part its plate configuration does not list: a failure of the service.
    "slice.part_missing": ("checking", False, "refresh_parts", SERVICE_REMEDY),
    "slice.bad_units": ("checking", False, None, SERVICE_REMEDY),
    "slice.part_unreadable": ("checking", False, "refresh_parts", REEXPORT_REMEDY),
    "slice.part_not_binary": ("checking", False, None,
                              "Export the part again as a binary STL and send a new slice."),
    "slice.part_too_detailed": ("checking", False, None,
                                "Export the part again at a coarser resolution, or simplify it, and slice again."),
    "slice.part_too_small": ("checking", False, None,
                             "Check the part's units and size, then slice again."),
    "slice.part_no_volume": ("checking", False, None,
                             "Make the part a closed solid in CAD, export it again and send a new slice."),
    "slice.part_too_large": ("checking", False, None,
                             "Check the part's units, or split the part in CAD so each piece fits, "
                             "and slice again."),
    "slice.placement_off_plate": ("checking", False, "arrange",
                                  "Move the instance fully onto the plate, or press Arrange, and slice again."),
    "slice.placement_too_tall": ("checking", False, "choose_orientation",
                                 "Lay the part on another face so it is lower, and slice again."),
    "slice.placement_too_close": ("checking", False, "arrange", TOO_CLOSE_REMEDY),
    "slice.busy": ("queued", True, None,
                   "Wait a minute and slice again."),
    "slice.stopping": ("queued", True, None,
                       "Your plate will be sliced as soon as the slicer is back."),
    "slice.scratch_unwritable": ("building", True, None, SERVICE_REMEDY),
    "slice.orca_missing": ("slicing", False, None, SERVICE_REMEDY),
    "slice.orca_unstartable": ("slicing", False, None, SERVICE_REMEDY),
    "slice.timeout": ("slicing", True, "lower_quantities",
                      "Try again, or slice fewer instances at once."),
    "slice.cancelled": ("slicing", True, None, SERVICE_REMEDY),
    "slice.out_of_memory": ("slicing", False, "lower_quantities",
                            "Remove some instances or the largest part and print them later."),
    "slice.orca_crashed": ("slicing", False, None, SERVICE_REMEDY),
    "slice.orca_killed": ("slicing", True, None, SERVICE_REMEDY),
    "slice.orca_too_close": ("slicing", False, "arrange", TOO_CLOSE_REMEDY),
    "slice.crosses_edge": ("slicing", False, "arrange",
                           "Move the instance fully onto the plate, or press Arrange, and slice again."),
    "slice.empty_layers": ("slicing", False, "enable_supports",
                           "Turn Supports on, or repair the part in CAD so it has no gap, and slice again."),
    "slice.empty_layers_with_supports": ("slicing", False, None,
                                         "Repair the part in CAD so it has no gap or loose surfaces, export it "
                                         "again and slice again."),
    "slice.no_layers": ("slicing", False, None,
                        "Repair the part in CAD so it is a closed solid, check its size and thickness, export it "
                        "again and slice again."),
    "slice.print_empty": ("slicing", False, None,
                          "Check the part's size and units, make thin features thicker than the nozzle, and slice "
                          "again."),
    "slice.nothing_on_plate": ("slicing", False, "arrange",
                               "Move the instances onto the plate, or press Arrange, and slice again."),
    "slice.orca_failed": ("slicing", False, None,
                          "Try another orientation or other print settings, and slice again."),
    "slice.rests_on_an_edge": ("slicing", False, "choose_orientation",
                               "Lay the part on one of its own flat faces, or turn Supports on and set Bed adhesion "
                               "to Raft, and slice again."),
    "slice.no_output": ("slicing", True, None, SERVICE_REMEDY),
    "slice.unreadable_output": ("slicing", True, None, SERVICE_REMEDY),
    "slice.no_gcode": ("slicing", True, None, SERVICE_REMEDY),
    "slice.left_off_plate": ("slicing", False, "arrange",
                             "Move every instance fully onto the plate, or press Arrange, and slice again."),
    "slice.output_unwritable": ("saving", False, None, SERVICE_REMEDY),
    "slice.output_too_large": ("saving", False, None,
                               "Remove some instances, print them later, and slice again."),
    "slice.unknown_job": ("fetching", False, None, SERVICE_REMEDY),
    "slice.not_ready": ("fetching", True, None, SERVICE_REMEDY),
    "slice.file_gone": ("fetching", False, None, SERVICE_REMEDY),
    "slice.bad_request": ("fetching", False, None, SERVICE_REMEDY),
    "slice.unexpected": ("slicing", False, None, SERVICE_REMEDY),
}

# The two failures about a gap with nothing under it: the only codes whose report carries
# Orca's own sentence (orca_sentence, contracts/error-report.md), and only when Orca wrote one
# (slicer.SliceError.orca_sentence). No other code ever carries words of Orca's for a user.
ORCA_SENTENCE_CODES = ("slice.empty_layers", "slice.empty_layers_with_supports")

# The slice service's own exceptions: each carries message, details, error_code and where.
_OWN = (PlateConfigurationRefused, MeshError, ProfileError, OverrideError, TableUnreadable, SliceError, SliceCancelled,
        FilamentOverrideError, UnknownFilament)


# The most frames frames_of keeps: the innermost, where the failure happened.
FRAMES_KEPT = 50


def frames_of(exc):
    """An exception's fields for a log line (contracts/slice-http-interface.md, "Fields the
    Sentry sender reads"): its class's name, its message, and its traceback's frames, oldest
    first, each {"file", "line", "function"}, at most the innermost FRAMES_KEPT. A file is
    named from its package's folder on (penguin_slice/errors.py), or by its name alone, never
    by the machine's path to it."""
    frames = traceback.extract_tb(exc.__traceback__)[-FRAMES_KEPT:]
    return {"exception_class": type(exc).__name__, "exception_message": str(exc),
            "frames": [{"file": _short_file(frame.filename), "line": frame.lineno or 0, "function": frame.name}
                       for frame in frames]}


def _short_file(path):
    """`path` from the folder after the last `site-packages` or `src` on, or its name."""
    parts = path.replace("\\", "/").split("/")
    for marker in ("site-packages", "src"):
        if marker in parts[:-1]:
            at = len(parts) - 1 - parts[::-1].index(marker)
            return "/".join(parts[at + 1:])
    return parts[-1]


def report_for_code(code, message, detail="", where=None, remedy=None):
    """The error report for `code` with its sentence and evidence (the HTTP interface's own),
    and its own remedy when the code's is for another failure (an upload's, for one)."""
    return _report(code, message, detail, where, remedy)


def of_the_service(code, where=None):
    """Whether a report of `code` (about `where`) is a failure of the service."""
    if code == "slice.part_missing":
        return not (where or {}).get("missing_parts")
    return code in SERVICE_CODES


def _report(code, message, detail="", where=None, remedy=None, no_action=False):
    stage, retryable, action, default_remedy = CODES[code]
    if of_the_service(code, where):
        # The user reads the service's words; the slice service's own sentence leads the
        # detail, before the evidence, for whoever reads the log.
        detail = f"{message}\n{detail}" if detail else message
        message, remedy, no_action = SERVICE_MESSAGE, SERVICE_REMEDY, True
    report = {"code": code, "message": message, "where": dict(where or {}, stage=stage),
              "remedy": remedy or default_remedy, "retryable": retryable, "detail": detail}
    if action and not no_action:
        report["action"] = action
    return report


def error_report(exc):
    """The error report for an exception the slice service raised. A SliceError may carry
    its own remedy and drop the code's action (plate_configuration.run_plate_configuration
    sets them)."""
    if isinstance(exc, SliceError):
        detail = f"orca code {exc.code}\n{exc.details}" if exc.code is not None else exc.details
        report = _report(exc.error_code, exc.message, detail, exc.where, exc.remedy, exc.no_action)
        if exc.error_code in ORCA_SENTENCE_CODES and exc.orca_sentence:
            report["orca_sentence"] = exc.orca_sentence
        return report
    if isinstance(exc, _OWN):
        return _report(exc.error_code, exc.message, exc.details, getattr(exc, "where", None),
                       getattr(exc, "remedy", None), getattr(exc, "no_action", False))
    if isinstance(exc, QueueFull):
        return _report("slice.busy", BUSY_MESSAGE, "the job queue is full")
    if isinstance(exc, Stopping):
        return _report("slice.stopping", STOPPING_MESSAGE, exc.detail)
    if isinstance(exc, JobFailure) and exc.__cause__ is not None:
        return error_report(exc.__cause__)
    if isinstance(exc, JobFailure):
        return _report("slice.unexpected", GENERIC_FAILURE, f"JobFailure: {exc.message}\n{exc.details}")
    if isinstance(exc, RuntimeError) and str(exc).startswith("Orca Slicer is missing at "):
        return _report("slice.orca_missing", UNSTARTABLE_MESSAGE, str(exc))
    return _report("slice.unexpected", GENERIC_FAILURE, exception_text(exc))
