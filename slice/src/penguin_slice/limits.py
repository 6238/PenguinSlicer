"""Limits of the slice service that concern parts, plates and slicing, and the sentences that
refuse them. Imports only os and re.

One source for every cap the plate configuration reader, the mesh reader and the plate
slice enforce, and for the sentence a user sees when one is reached; each sentence that
names a number is formatted from the cap, so the two cannot differ. The caps were set from
slices measured on an aarch64 Linux machine (slice/README-details.md, "Plate limits").
"""
import os
import re

# One part: 7.5 MB (7.5 x 1,024 x 1,024 bytes), and the most triangles a binary STL (84 bytes,
# then 50 a triangle) holds within it, 7,864,284 bytes, so the two limits meet (the owner's
# feedback on the phase 2 review, item 20). The triangle cap bounds the time to read and check
# a part, not Orca's memory; that time was measured at 150,000 triangles.
MAX_PART_BYTES = 7_864_320
MAX_PART_TRIANGLES = (MAX_PART_BYTES - 84) // 50     # 157,284

# One plate, one plate configuration. Hex shaft spacers in a grid (slice/README-details.md, "Plate
# limits"): 100 peaked at 488 to 513 MB, 150 at 643 to 649 MB, 196 at 815 to 829 MB. Larger
# parts cost more an instance (a real 19 mm pulley of 4,608 triangles about 20 MB, so 150 of
# them pass 2.5 GB); the memory watchdog, not this count, is what protects the machine.
MAX_INSTANCES = 150
# Distinct parts the instances use. Not a measured limit: it bounds the parts one plate makes
# the service hold (instances of one part share one uploaded part, each uploaded by itself
# within MAX_PART_BYTES). There is no cap on the triangles of the
# whole plate: none was measured to refuse a plate the watchdog would have stopped without
# also refusing plates that slice, so the watchdog alone decides.
MAX_PARTS = 25
# The whole plate configuration, all its settings in it, now that it carries no files: the
# guide's figure, chosen without a measurement. It bounds what one submission makes the
# slice service read.
MAX_PLATE_CONFIGURATION_BYTES = 1_048_576
# The time limit: the default of the setting PENGUIN_SLICE_TIME_LIMIT_S (time_limit_s), the
# longest one Orca may run on a plate. The sample part keeps slicer.DEFAULT_TIMEOUT_S.
PLATE_SLICE_TIMEOUT_S = 240
# One sliced file: the guide's figure, the third guard after a good slice. It bounds what each
# preview, download and print moves, well inside the 100 MB Cloudflare allows one request.
# The largest measured is 14.1 MB (slice/README-details.md, "Plate limits").
MAX_SLICED_FILE_BYTES = 50 * 1024 * 1024         # 52,428,800 bytes

# The memory model: a rough estimate of Orca's peak resident memory for a plate, in MB,
#   (BASE + PER_INSTANCE * instances + PER_CM3 * part volume on the plate in cm3) * (SUPPORTS if supports on)
# where a part's volume is its mesh's when the mesh is watertight, else its bounding box's
# (mesh.analyse). Fitted as the upper envelope of the plates in slice/README-details.md, "Plate
# limits", it is wrong both ways on other plates (a 100 mm solid cube: 1,158 MB estimated,
# 269 MB measured; 25 hubs of 20,000 triangles: 792 MB estimated, 842 MB measured), so it
# refuses nothing: it is logged with each slice job and feeds nothing else.
# Refitting it (scripts/measure_plate.py --fit) belongs with the choice of hosting.
MEMORY_BASE_MB = 170.0
MEMORY_PER_INSTANCE_MB = 3.0
MEMORY_PER_CM3_MB = 0.985
MEMORY_SUPPORTS_FACTOR = 1.4
# The memory ceiling: a setting (environment variable), 2,000 MB by default. The slice
# service's memory watchdog (slicer.run_process) stops an Orca whose processes pass it. The
# Popcorn Penguins' real plates set it (slice/README-details.md, "The Popcorn Penguins' real parts", where each figure is
# given with its plate): the mechanical mentor's target plates peak at up to 1,415 MB with
# supports on, a full plate of one block at up to 1,410 MB with supports off, all over the
# old 900 MB. Orca can pass the ceiling by one watchdog interval's rise before it is stopped
# (slice/README-details.md, "Sizing the host").
MAX_PEAK_MB_ENV = "PENGUIN_SLICE_MAX_PEAK_MB"
DEFAULT_MAX_PEAK_MB = 2000
_PEAK_MB_RE = re.compile(r"[0-9]{1,6}")           # plain ASCII digits only: no "²", no "٣"

# The time model for the expected_s of a progress report: seconds for Orca on a plate, the
# same shape as the memory model, fitted by hand to the same plates (within a factor of
# about two of each; the bunny slices slower per cm3 than the smooth organic body).
TIME_BASE_S = 1.0
TIME_PER_INSTANCE_S = 0.35
TIME_PER_CM3_S = 0.008
TIME_SUPPORTS_FACTOR = 1.3

# The slice service's places and its time limit, settings of the slice service read at start
# (slice/README-details.md, "Settings"): how many Orcas run at once, how many slice jobs may
# wait behind them, and the longest one Orca may run. Each is refused at start, naming it,
# when it is not a whole number in its range written in the digits 0 to 9.
TIME_LIMIT_ENV = "PENGUIN_SLICE_TIME_LIMIT_S"
MAX_RUNNING_ENV = "PENGUIN_SLICE_MAX_RUNNING"
MAX_WAITING_ENV = "PENGUIN_SLICE_MAX_WAITING"
DEFAULT_MAX_RUNNING = 1           # Orcas at once: memory decides (slice/README.md, "Run one slice at a time")
DEFAULT_MAX_WAITING = 4           # the owner's figure, Wed 2026-12-02
# (least, most) of each: the time limit 1 s to a day; 1 to 16 Orcas; 0 to 100 waiting.
TIME_LIMIT_RANGE = (1, 86_400)
MAX_RUNNING_RANGE = (1, 16)
MAX_WAITING_RANGE = (0, 100)
# The stop's own bound (slice/README-details.md, "Asked to stop", step 6): unset, a stop waits
# for the running slice job to end and its file to be collected, then for its lines to be
# gathered, as on one machine; set, it waits that many seconds at most for the drain and then
# stops as at a second stop, and does not wait for its lines. At Railway it is set below the
# service's draining time, so that the slice service ends by itself, saying what it lost,
# before Railway kills it, and never holds a deploy.
STOP_BOUND_ENV = "PENGUIN_SLICE_STOP_S"
STOP_BOUND_RANGE = (1, 86_400)
# The start-up slice (slice/README-details.md, "The start-up slice"): "1", empty or unset, `serve`
# slices one built-in plate before its health check answers healthy; "0", it answers healthy at
# once (the suites that start the service without Orca).
START_SLICE_ENV = "PENGUIN_SLICE_START_SLICE"
START_SLICE_VALUES = {"": True, "1": True, "0": False}
# The slice service's version (slice/README-details.md, "Settings"), from its environment.
VERSION_ENV = "PENGUIN_VERSION"

# The stop rule for scripts/measure_plate.py: a measurement is stopped when Orca passes it.
# Above the hosted ceiling's starting figure of 6,000 MB by more than the largest rise
# measured between two of the watchdog's readings (502 MB), so a plate that reaches the
# hosted ceiling is measured whole (*proposed*).
MEASURE_STOP_MB = 7 * 1024
# The longest one measured slice may run: far past the time limit, since the measurement is
# what sets the time limit (*proposed*).
MEASURE_MAX_SECONDS = 1800
# A slice that passes this share of the memory ceiling or of the time limit, without being
# stopped by it, writes a line marked as a warning (*proposed*: 80 percent).
NEAR_LIMIT_SHARE = 0.8



def size_words(size):
    """A size of a file as a user reads it (contracts/README.md, "Sizes a user reads"): bytes
    under 1,024; else kilobytes of 1,024 bytes, then megabytes of 1,048,576 bytes, in tenths
    rounded up, with the decimal only when it is not 0 ("7.5 MB", "50 MB", "1,023.9 kB")."""
    if size < 1024:
        return "1 byte" if size == 1 else f"{size:,} bytes"
    tenths, unit = (10 * size + 1023) // 1024, "kB"
    if tenths >= 10_240:
        tenths, unit = (10 * size + 1_048_575) // 1_048_576, "MB"
    whole, tenth = divmod(tenths, 10)
    return f"{whole:,}.{tenth} {unit}" if tenth else f"{whole:,} {unit}"


# The sentences, one per limit. {name} is filled in by the caller. A limit of size is stated by
# size_words, never in bytes.
TOO_DETAILED_MESSAGE = ("{name} is too detailed to print here "
                        f"(over {MAX_PART_TRIANGLES:,} triangles).")
# An upload whose Content-Length is over the byte cap, refused before its body is read.
TOO_DETAILED_BYTES_MESSAGE = f"This part is too detailed to print here: it is larger than {size_words(MAX_PART_BYTES)}."
# The two limits say "printed together", as the wizard's do (the owner's phase 2 review, item 2).
TOO_MANY_INSTANCES_MESSAGE = ("This plate has {count:,} instances; up to "
                              f"{MAX_INSTANCES} can be printed together.")
TOO_MANY_PARTS_MESSAGE = ("This plate uses {count:,} different parts; up to "
                          f"{MAX_PARTS} can be printed together.")
OUTPUT_TOO_LARGE_MESSAGE = ("The sliced file of this plate is larger than the "
                            f"{size_words(MAX_SLICED_FILE_BYTES)} a sliced file may be.")
TOO_SMALL_MESSAGE ="{name} is too small to print ({x} x {y} x {z} mm)."
TOO_THIN_MESSAGE = "{name} is flat: it is {thickness} mm thick, too thin to print."
MIN_PART_EXTENT_MM = 0.1                          # a part must be more than this in every direction
NO_SURFACE_MESSAGE = "{name} has no surface: every triangle in its file is a line or a point."
LOOSE_TRIANGLES_MESSAGE = "{name} is loose triangles that enclose nothing, so there is nothing to print."
ENCLOSES_NOTHING_MESSAGE = ("{name} is a surface folded onto itself that encloses nothing, so there is nothing "
                            "to print.")
PART_TOO_LARGE_MESSAGE = ("{name} is {x} x {y} x {z} mm, larger than the printer can print in any orientation "
                          "({px} x {py} x {pz} mm).")
# The same on a plate with a raft, which takes its own height off what the printer can print.
PART_TOO_LARGE_RAFT_MESSAGE = ("{name} is {x} x {y} x {z} mm, larger than the printer can print on a raft in any "
                               "orientation ({px} x {py} x {pz} mm).")
# The same on arrival, when no plate has named a printer: tested against the largest printer.
PART_TOO_LARGE_ANY_PRINTER_MESSAGE = ("{name} is {x} x {y} x {z} mm, larger than any printer here can print in any "
                                      "orientation (the largest prints {px} x {py} x {pz} mm).")
PART_UNREADABLE_MESSAGE = "The file for {name} could not be read as a part."
PART_EMPTY_MESSAGE = "The file for {name} is empty."
PART_NOT_STL_MESSAGE = "The file for {name} is not an STL file."
PART_ASCII_MESSAGE = "The file for {name} is a text STL; the slicer needs a binary STL."
PART_NO_TRIANGLES_MESSAGE = "The file for {name} has no triangles in it."
PART_CUT_OFF_MESSAGE = "The file for {name} is cut off before its end."
PART_EXTRA_DATA_MESSAGE = "The file for {name} has extra data after its last triangle."
NOT_FINITE_MESSAGE = "The file for {name} has coordinates that are not numbers."
BAD_SETTING_MESSAGE = ("The setting {env} is {value}, which is not a whole number of megabytes from 1 to "
                       "999999 written in the digits 0 to 9; set it so, or unset it for the default of "
                       f"{DEFAULT_MAX_PEAK_MB} MB.")


class SettingError(ValueError):
    """A setting of the slice service's that it refuses at start; the message names it."""


def max_peak_mb(environ=None):
    """The memory ceiling in MB: DEFAULT_MAX_PEAK_MB when PENGUIN_SLICE_MAX_PEAK_MB is unset
    or empty, else its value, which must be 1 to 6 plain ASCII digits and not 0. Raises
    SettingError (naming the setting) for anything else."""
    raw = (os.environ if environ is None else environ).get(MAX_PEAK_MB_ENV, "")
    if raw == "":
        return DEFAULT_MAX_PEAK_MB
    if not _PEAK_MB_RE.fullmatch(raw) or int(raw) == 0:
        raise SettingError(BAD_SETTING_MESSAGE.format(env=MAX_PEAK_MB_ENV, value=repr(raw[:40])))
    return int(raw)


BAD_WHOLE_SETTING_MESSAGE = ("The setting {env} is {value}, which is not a whole number of {unit} from {least} to "
                             "{most} written in the digits 0 to 9; set it so, or unset it for the default of "
                             "{default}.")


def _whole_setting(environ, env, default, least, most, unit):
    """A whole-number setting: `default` when unset or empty, else its value, which must be
    plain ASCII digits from `least` to `most`. Raises SettingError naming it otherwise."""
    raw = (os.environ if environ is None else environ).get(env, "")
    if raw == "":
        return default
    if not re.fullmatch(r"[0-9]{1,12}", raw) or not least <= int(raw) <= most:
        raise SettingError(BAD_WHOLE_SETTING_MESSAGE.format(env=env, value=repr(raw[:40]), unit=unit, least=least,
                                                            most=f"{most:,}", default=default))
    return int(raw)


def time_limit_s(environ=None):
    """The time limit in seconds: PENGUIN_SLICE_TIME_LIMIT_S, PLATE_SLICE_TIMEOUT_S (240) by default."""
    return _whole_setting(environ, TIME_LIMIT_ENV, PLATE_SLICE_TIMEOUT_S, *TIME_LIMIT_RANGE, "seconds")


def max_running(environ=None):
    """How many Orcas run at once: PENGUIN_SLICE_MAX_RUNNING, DEFAULT_MAX_RUNNING (1) by default."""
    return _whole_setting(environ, MAX_RUNNING_ENV, DEFAULT_MAX_RUNNING, *MAX_RUNNING_RANGE, "slices")


def max_waiting(environ=None):
    """How many slice jobs may wait: PENGUIN_SLICE_MAX_WAITING, DEFAULT_MAX_WAITING (4) by default."""
    return _whole_setting(environ, MAX_WAITING_ENV, DEFAULT_MAX_WAITING, *MAX_WAITING_RANGE, "slice jobs")


def stop_bound_s(environ=None):
    """The stop's own bound in seconds: PENGUIN_SLICE_STOP_S, or None (no bound) when unset."""
    if (os.environ if environ is None else environ).get(STOP_BOUND_ENV, "") == "":
        return None
    return _whole_setting(environ, STOP_BOUND_ENV, "no bound", *STOP_BOUND_RANGE, "seconds")


def start_slice(environ=None):
    """Whether `serve` slices its start-up plate before it answers healthy: PENGUIN_SLICE_START_SLICE
    1, empty or unset (the default, as in the slice container), or 0. Raises SettingError naming
    it for anything else."""
    raw = (os.environ if environ is None else environ).get(START_SLICE_ENV, "")
    if raw not in START_SLICE_VALUES:
        raise SettingError(f"The setting {START_SLICE_ENV} is {raw[:40]!r}, which is neither 1 (slice a plate at "
                           f"start, the default) nor 0 (do not); set it so, or unset it for the default.")
    return START_SLICE_VALUES[raw]


def release_version(environ=None):
    """The slice service's version: PENGUIN_VERSION (the slice container's start command sets
    it from the version file the image's build wrote, `<build moment>-<commit>`), or None when
    unset or empty, as on one machine. Carried by GET /health and the lines
    `slice_service_started` and `slice_service_load`; never refused, since it is only reported."""
    return (os.environ if environ is None else environ).get(VERSION_ENV) or None


# Sentry's settings (contracts/sentry-events.md, "Settings"). The DSN is a secret: never quoted.
SENTRY_DSN_ENV = "PENGUIN_SENTRY_DSN"
SENTRY_REQUIRED_ENV = "PENGUIN_SENTRY_REQUIRED"
SENTRY_LOG_FLUSH_ENV = "PENGUIN_SENTRY_LOG_FLUSH_S"
SENTRY_PROGRESS_ENV = "PENGUIN_SLICE_SENTRY_PROGRESS_S"
DEFAULT_SENTRY_LOG_FLUSH_S = 5.0
SENTRY_LOG_FLUSH_MOST_S = 60
DEFAULT_SENTRY_PROGRESS_S = 5
SENTRY_PROGRESS_RANGE = (1, 3600)
# The DSN's two forms: hosted (https, no port) and on loopback (http, a port), for a test's
# receiver. The key is 32 lowercase hexadecimal digits, the project a number.
_DSN_HOSTED = re.compile(r"https://[0-9a-f]{32}@([A-Za-z0-9.-]+)/[0-9]{1,20}")
_DSN_LOOPBACK = re.compile(r"http://[0-9a-f]{32}@(127(?:\.[0-9]{1,3}){3}|localhost|\[::1\])"
                           r":([0-9]{1,5})/[0-9]{1,20}")


class SentrySettings:
    """Sentry's settings as read at start: `dsn` (None: nothing is sent), `dsn_refused` (a
    DSN of neither form was given with the requirement off: nothing is sent, and the sender
    says so once), `required`, `log_flush_s` and `progress_s`."""

    __slots__ = ("dsn", "dsn_refused", "required", "log_flush_s", "progress_s")

    def __init__(self, dsn, dsn_refused, required, log_flush_s, progress_s):
        self.dsn, self.dsn_refused, self.required = dsn, dsn_refused, required
        self.log_flush_s, self.progress_s = log_flush_s, progress_s

    def __repr__(self):
        return (f"SentrySettings(dsn={'given' if self.dsn else None}, "
                f"dsn_refused={self.dsn_refused}, required={self.required}, "
                f"log_flush_s={self.log_flush_s}, progress_s={self.progress_s})")


def dsn_form(value):
    """`hosted`, `loopback` or None: which of the DSN's forms `value` takes."""
    hosted = _DSN_HOSTED.fullmatch(value)
    if hosted:
        host = hosted.group(1).lower()
        loopback = host == "localhost" or host.endswith(".localhost") \
            or re.fullmatch(r"127(\.[0-9]{1,3}){3}", host)
        return None if loopback else "hosted"
    found = _DSN_LOOPBACK.fullmatch(value)
    if found and 1 <= int(found.group(2)) <= 65535:
        return "loopback"
    return None


def sentry_settings(environ=None):
    """Sentry's settings. Raises SettingError naming the setting: PENGUIN_SENTRY_REQUIRED
    other than 1, 0 or unset; with it 1, PENGUIN_SENTRY_DSN absent or not of the hosted form;
    PENGUIN_SENTRY_LOG_FLUSH_S not seconds above 0 and at most 60; and
    PENGUIN_SLICE_SENTRY_PROGRESS_S not a whole number from 1 to 3,600."""
    env = os.environ if environ is None else environ
    required = env.get(SENTRY_REQUIRED_ENV, "")
    if required not in ("", "0", "1"):
        raise SettingError(f"The setting {SENTRY_REQUIRED_ENV} is {required[:40]!r}, which is neither 1 (a DSN "
                           "is required) nor 0; set it so, or unset it for not required.")
    dsn = env.get(SENTRY_DSN_ENV) or None
    form = None if dsn is None else dsn_form(dsn)
    if required == "1" and form != "hosted":
        given = "not given" if dsn is None else f"a value of {len(dsn)} characters not of the form " \
            "https://<32 hexadecimal digits>@<host that is not loopback>/<project number>"
        raise SettingError(f"The setting {SENTRY_DSN_ENV} is {given}, and {SENTRY_REQUIRED_ENV} is 1; "
                           "give the project's DSN, or set the requirement to 0.")
    raw = env.get(SENTRY_LOG_FLUSH_ENV, "")
    flush = DEFAULT_SENTRY_LOG_FLUSH_S
    if raw != "":
        if not re.fullmatch(r"[0-9]{1,6}(\.[0-9]{1,3})?", raw) \
                or not 0 < float(raw) <= SENTRY_LOG_FLUSH_MOST_S:
            raise SettingError(f"The setting {SENTRY_LOG_FLUSH_ENV} is {raw[:40]!r}, which is not a number of "
                               f"seconds above 0 and at most {SENTRY_LOG_FLUSH_MOST_S} written in the digits 0 "
                               f"to 9; set it so, or unset it for the default of {DEFAULT_SENTRY_LOG_FLUSH_S}.")
        flush = float(raw)
    progress = _whole_setting(environ, SENTRY_PROGRESS_ENV, DEFAULT_SENTRY_PROGRESS_S,
                              *SENTRY_PROGRESS_RANGE, "seconds")
    return SentrySettings(dsn if form else None, dsn is not None and form is None,
                          required == "1", flush, progress)


def near_limit(peak_kb, ceiling_mb, orca_s, time_limit):
    """The limits a slice came near without reaching (NEAR_LIMIT_SHARE of each): a list of
    ("memory", value, limit) and ("time", value, limit), the value over the share and not over
    the limit itself, since a slice over a limit is reported by the limit's own error."""
    near = []
    if peak_kb is not None and ceiling_mb:
        ceiling_kb = ceiling_mb * 1024
        if NEAR_LIMIT_SHARE * ceiling_kb < peak_kb <= ceiling_kb:
            near.append(("memory", peak_kb, ceiling_kb))
    if orca_s is not None and time_limit:
        if NEAR_LIMIT_SHARE * time_limit < orca_s <= time_limit:
            near.append(("time", orca_s, time_limit))
    return near


def estimate_peak_mb(instance_volumes_mm3, supports_on):
    """The memory model's rough estimate for a plate whose instances have these volumes (for
    the log only)."""
    mb = MEMORY_BASE_MB + MEMORY_PER_INSTANCE_MB * len(instance_volumes_mm3) + \
        MEMORY_PER_CM3_MB * sum(instance_volumes_mm3) / 1000
    return round(mb * (MEMORY_SUPPORTS_FACTOR if supports_on else 1.0))


def estimate_seconds(instance_volumes_mm3, supports_on):
    """The time model's expected seconds of Orca for a plate."""
    s = TIME_BASE_S + TIME_PER_INSTANCE_S * len(instance_volumes_mm3) + \
        TIME_PER_CM3_S * sum(instance_volumes_mm3) / 1000
    return round(s * (TIME_SUPPORTS_FACTOR if supports_on else 1.0), 1)
