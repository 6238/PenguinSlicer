"""Run Orca Slicer's command line on an STL or a plate 3MF and read back what it wrote.

The one module that runs Orca and reads the files Orca writes (the seam for upstream
changes): its command line, its return codes (one table, ORCA_RETURN_CODES), what it says
through --pipe while slicing (ORCA_STAGES), the reasons it gives in result.json, and the
sliced file's entries (the G-code header, slice_info.config, plate_1.json). The Orca
version is pinned in scripts/install-orca.sh alone.

Orca is found at the path in the environment variable PENGUIN_SLICE_ORCA when it is set,
otherwise at slice/tools/orca/orca-slicer (installed by scripts/install-orca.sh); there is
no PATH lookup. The binary is looked for when a slice starts, not at import, so the fast
tests run without Orca.

How Orca is run (run_process): in a session of its own, so it and every child it starts
form one process group; with stdout and stderr read as they arrive into a bounded tail,
never held whole; with its progress read from a FIFO given to --pipe; on Linux with
PR_SET_PDEATHSIG, so Orca dies with the thread that started it even when this process is
killed outright. A stop (a cancel, or the timeout) sends SIGTERM to the group, waits
`grace_s` for Orca to go, then sends SIGKILL; whatever is left of the group is killed once
Orca has exited, and Orca is reaped only after that, so the group id cannot be reused
under us. A stop counts only when Orca was still running at the moment it was to be
signalled (waitid with WNOHANG and WNOWAIT): one asked after Orca ended by itself is never
sent and never reported. Of two stops, the first asked is the one reported (Stop keeps it).

The memory watchdog (run_process's `memory_ceiling_kb`): while Orca runs, a thread samples
Orca's whole process group every MEMORY_SAMPLE_S (MEMORY_READER, from /proc), reading each
process's current resident memory and the kernel's high-water mark of it (VmHWM), so a
spike between two samples is seen at the next one; it also samples at every progress
message Orca sends, so the last sample follows Orca's "All done, Success", after the
sliced file is written. When the group's peak passes the ceiling it stops Orca as a cancel
does, with the reason "memory"; the slice then fails with slice.out_of_memory and the
measured peak in its detail. That, and a rise in the kernel's out-of-memory kill count, are
the only grounds on which a slice is reported out of memory after a kill (besides Orca's
own bad_alloc). The peak reported anywhere (OrcaExit.peak_kb) is the watchdog's: the
processes of Orca's group alone. The kernel's ru_maxrss at exit is not used, because it
also counts the slice service's own memory at the moment it started Orca (it survives
fork and exec). A spike after the last sample (Orca ending by itself between two samples
with no progress message after it) is not seen.

Orca's debug log (ORCA_LOG, at --debug ORCA_LOG_LEVEL) is read in one place, _log_lines,
for orca_log_warnings and orca_log_conflicts. The warnings Orca reported while slicing (for
example "floating regions") are all in that log, and result.json holds at most one of them.
On a good slice plate_warnings gives every one in the sliced file's summary. When a slice
fails with Orca's general reason only, the log does not say which warning, if any, made it
fail, so they follow the general sentence labelled as warnings that may be unrelated. When
Orca refuses a plate because two instances' paths would meet (-101), the log alone names
the pair, and the sentence names it (_too_close).

A stop is reported only when it is what ended Orca. A run that was sent only SIGTERM but
ended on another signal (someone else's SIGKILL, a crash), or that was already ending when
the stop was asked (orca_dying: a zombie, exiting, writing a core file, or a fatal signal
pending), is reported by how it really ended; the stop is kept in OrcaExit.overtaken and
named only in the detail.

How a run ends is decided in one place, settle(): a complete sliced file (_result says
what complete means) is never discarded by a stop the slice service decides on itself. If
Orca exited 0, or was stopped for a timeout or by the watchdog, and its sliced file is
complete, the slice succeeds; a stop is then recorded in SliceResult.stop_note, and a peak
over the ceiling in SliceResult.memory_note. A cancel (a replacement, a shutdown, a
requested cancel) that ended Orca discards the file. Only then does a stop count, and only then
Orca's own failure.
"""
import collections
import ctypes
import itertools
import json
import os
import re
import selectors
import signal
import struct
import subprocess
import sys
import threading
import time
import zipfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path

from .limits import MAX_PEAK_MB_ENV, PLATE_SLICE_TIMEOUT_S, max_peak_mb
from .plate import TOO_CLOSE_SUPPORTS_REMEDY

PKG = Path(__file__).resolve().parent      # the penguin_slice package directory
SLICE_ROOT = PKG.parents[1]                # the slice/ project directory (src layout)
ORCA_ENV = "PENGUIN_SLICE_ORCA"
DEFAULT_ORCA_BIN = SLICE_ROOT / "tools" / "orca" / "orca-slicer"
PROFILE_DIR = PKG / "profiles"
SAMPLE_STL = PKG / "sample_part.stl"
DEFAULT_TIMEOUT_S = 120
STOP_GRACE_S = 5.0            # SIGTERM to SIGKILL
TIMER = threading.Timer       # the timeout's timer; the fast suite replaces it
CLOCK = time.monotonic        # run_process's clock for Orca's wall time; the fast suite replaces it
MEMORY_SAMPLE_S = 0.25        # the memory watchdog's cadence (it waits on Orca's exit, not a sleep)
MEMORY_STOP_REASON = "stopped at the memory ceiling"     # SliceError.reason of a watchdog stop
ARCHIVE_SUFFIX = ".gcode.3mf"
GCODE_ENTRY = "Metadata/plate_1.gcode"
SLICE_INFO_ENTRY = "Metadata/slice_info.config"
PLATE_JSON_ENTRY = "Metadata/plate_1.json"
PLATE_ENTRIES = (GCODE_ENTRY, PLATE_JSON_ENTRY)     # the entries a plate's sliced file must have
# The stops the slice service decides on itself: one that ends Orca after it wrote a
# complete sliced file does not discard the file. A cancel does.
KEEPING_STOPS = ("timeout", "memory")
RESULT_JSON = "result.json"
PROGRESS_FIFO = "orca-progress.fifo"
# Orca's debug log, in the slice's folder. Level 3 (info) is the lowest at which Orca logs
# the warnings it reports while slicing (cli_status_callback, pinned Orca); a small plate's
# log is about 12 kB.
ORCA_LOG = "orca.log"
ORCA_LOG_LEVEL = "3"
# Orca's debug log line for a warning it reported while slicing, as the pinned Orca writes
# it: "cli_status_callback: percent=-1, warning_step=7, message=It seems object X has
# floating regions. ..., message_type=2, flag=32". tests_orca pins this format.
LOG_WARNING_RE = re.compile(r"cli_status_callback: percent=-?\d+, warning_step=\d+, message=(.*), "
                            r"message_type=-?\d+, flag=-?\d+\s*$")
# Orca's debug log line naming the two instances whose paths meet, when it refuses a plate
# with return code -101, as the pinned Orca writes it: "gcode path conflicts found between
# Elevator_Block_Top #2 and Elevator_Block_Top #1" (instance labels, plate.instance_labels,
# have no space but the one before "#"). tests_orca pins this format.
LOG_CONFLICT_RE = re.compile(r"gcode path conflicts found between (\S+ #\d+) and (\S+ #\d+)\s*$")
MAX_LOG_CONFLICTS = 5               # pairs kept from it for a failure's detail
# Orca's debug log line for settings it refuses before slicing (return code -51), as the
# pinned Orca writes it: "got error when validate: Layer height cannot exceed nozzle
# diameter." result.json then holds only the general "There are some incorrect slicing
# parameters in the 3mf. ...". tests_orca pins this format.
LOG_VALIDATE_RE = re.compile(r"got error when validate: (.+?)\s*$")
MAX_LOG_BYTES = 64 * 1024 * 1024    # the debug log read, at most
MAX_LOG_WARNINGS = 5                # warnings kept from it for a failure's sentence
# Warnings a sliced file's summary keeps: two for each instance the plate may hold
# (limits.MAX_INSTANCES), so no summary grows with what a caller sends.
MAX_PLATE_WARNINGS = 300
MAX_WARNING_CHARS = 300             # each cut to this
DETAIL_LINES = 20
TAIL_LINES = 200              # lines of Orca's output kept in memory while it runs
MAX_LINE_BYTES = 4096         # a longer line is cut; the rest of it is dropped
GCODE_HEAD_BYTES = 4096       # enough for Orca's header block
BINARY_HEADER_BYTES = 84      # 80-byte comment plus a uint32 triangle count
BINARY_TRIANGLE_BYTES = 50    # 12 floats plus a uint16 attribute word
PLATE_ARCHIVE = "plate" + ARCHIVE_SUFFIX

SLICE_FAILED_MESSAGE = "The slicer could not slice this plate."
UNSTARTABLE_MESSAGE = "The slicer could not be started."
TIMEOUT_MESSAGE = "The slicer took too long on this plate."
KILLED_MESSAGE = "Something on the server stopped the slicer before it finished."
CRASHED_MESSAGE = "The slicer crashed while slicing this plate."
# slice.out_of_memory: what the user can change is the plate; the memory, the ceiling and the
# peak are the inside of the service, and the detail already holds them (the watchdog's
# reading and the ceiling, the kernel's oom_kill count, or Orca's own words).
OUT_OF_MEMORY_MESSAGE = "This plate is too large to slice."
NO_LAYERS_MESSAGE = ("The slicer found no layers to print: a part's surface may have holes, or a part may be "
                     "too thin to slice.")
PRINT_EMPTY_MESSAGE = ("The slicer found nothing it can print with these settings: a part may be thinner than "
                       "the nozzle can print.")
CANCELLED_MESSAGE = "The slice was cancelled."
SCRATCH_UNWRITABLE_MESSAGE = "The slicer could not write its working files."
NO_OUTPUT_MESSAGE = "The slicer finished without writing the sliced file."
UNREADABLE_MESSAGE = "The sliced file the slicer wrote is damaged."
NO_GCODE_MESSAGE = "The sliced file the slicer wrote has no G-code in it."
EMPTY_LAYERS_MESSAGE = ("{instance} has nothing to print between {low} and {high} mm high, so the layers above "
                        "would start in mid-air.")
EMPTY_LAYERS_NO_INSTANCE_MESSAGE = ("A part has nothing to print between {low} and {high} mm high, so the layers "
                                "above would start in mid-air.")
# Orca's -51: settings it refuses before it slices. plate_configuration names the settings the
# plate changes; Orca's own reason ("Layer height cannot exceed nozzle diameter.") stays in the
# detail and the log, since Orca's words reach a user on the two failures about a gap only.
SETTINGS_REFUSED_MESSAGE = "The slicer cannot use these print settings together on this printer."

# Orca's return codes for a plate it refused, observed with the pinned Orca and
# --arrange 0: return code -> (error code, sentence). The only table of them. A part
# entirely off the plate is not among them: Orca leaves it out silently, which
# plate_3mf.py's name guard catches. -100 is Orca's general slicing failure: its sentence
# is chosen from Orca's reason (orca_failure), this entry is the fallback.
ORCA_RETURN_CODES = {
    -101: ("slice.orca_too_close", "Two instances are too close together: the slicer found that their paths would "
                                   "meet."),
    -52: ("slice.crosses_edge", "A part crosses the edge of the plate."),
    -51: ("slice.bad_overrides", SETTINGS_REFUSED_MESSAGE),
    -100: ("slice.orca_failed", SLICE_FAILED_MESSAGE),
    -50: ("slice.nothing_on_plate", "No part is fully on the plate."),
}
# -101's sentence when the debug log names the pair, and the clause added when supports are
# on (their supports are what met in every refusal measured: slice/README-details.md, "Spacing").
TOO_CLOSE_PAIR_MESSAGE = "{first} and {second} are too close together: the slicer found that their paths would meet."
TOO_CLOSE_SUPPORTS_CLAUSE = ", most likely their supports, which need more room between instances."
# Orca's reasons, as its result.json and log word them (pinned Orca).
EMPTY_LAYER_RE = re.compile(r"empty layer between (-?\d+(?:\.\d+)?) and (-?\d+(?:\.\d+)?)")
OBJECT_RE = re.compile(r"^Object: (.+)$", re.M)
# The longest sentence of Orca's an error report quotes (contracts/error-report.md, orca_sentence).
ORCA_SENTENCE_MAX_CHARS = 300
# Words in Orca's output that mean an allocation failed (std::bad_alloc under RLIMIT_AS).
OUT_OF_MEMORY_RE = re.compile(r"bad_alloc|out of memory|Cannot allocate memory", re.I)
# Orca's own reasons on stdout for a plate with nothing to slice (return code -100, its
# result.json holding only the general error_string): reason -> (error code, sentence).
ORCA_OUTPUT_REASONS = (
    (re.compile(r"^No layers were detected\..*$", re.M), "slice.no_layers", NO_LAYERS_MESSAGE),
    (re.compile(r"^The print is empty\..*$", re.M), "slice.print_empty", PRINT_EMPTY_MESSAGE),
)
# Exit statuses of a program the shell or the loader could not start: 126 not executable,
# 127 not found or a shared library that cannot be loaded.
UNSTARTABLE_EXITS = (126, 127)
# Signals that mean Orca itself failed.
CRASH_SIGNALS = {signal.SIGSEGV, signal.SIGABRT, signal.SIGBUS, signal.SIGFPE, signal.SIGILL, signal.SIGTRAP,
                 signal.SIGSYS}
# What Orca says through --pipe while it slices, observed with the pinned Orca: its
# message -> the slice service's stage. A message not listed keeps the current stage.
ORCA_STAGES = {
    "Start to load files": "loading",
    "Loading files finished": "loading",
    "Prepare slicing": "preparing",
    "Slicing begins": "slicing_mesh",
    "Slicing mesh": "slicing_mesh",
    "Generating walls": "generating_walls",
    "Generating infill regions": "generating_infill",
    "Generating infill toolpath": "generating_infill",
    "Checking support necessity": "generating_supports",
    "Generating support": "generating_supports",
    "Generating supports": "generating_supports",
    "Detect overhangs for auto-lift": "optimizing_toolpath",
    "Optimizing toolpath": "optimizing_toolpath",
    "Generating G-code": "generating_gcode",
    "Slicing finished": "exporting",
    "Generate thumbnails": "exporting",
    "Exporting 3mf": "exporting",
    "All done, Success": "exporting",
}
# Reading a damaged zip entry can fail in any of these ways.
_ZIP_READ_ERRORS = (zipfile.BadZipFile, zlib.error, EOFError, OSError, NotImplementedError)
# Orca gets only these variables from the caller's environment; anything else
# (tokens, client secrets) stays out of the subprocess. HOME is Orca's own, in the
# scratch folder. The wrapper tools/orca/orca-slicer sets APPDIR and LD_LIBRARY_PATH itself.
ENV_ALLOWLIST = ("PATH", "TMPDIR", "LANG", "USER", "LOGNAME")
_PR_SET_PDEATHSIG = 1
_PR_SET_NO_NEW_PRIVS = 38
_PR_CAP_AMBIENT, _PR_CAP_AMBIENT_CLEAR_ALL = 47, 4
# capset(2) with no capability in any set, made before any fork: the child set-up may not
# allocate. Version 3 takes two 32-bit words per set (effective, permitted, inheritable).
_LINUX_CAPABILITY_VERSION_3 = 0x20080522
_CAP_HEADER = (ctypes.c_uint32 * 2)(_LINUX_CAPABILITY_VERSION_3, 0)
_CAP_NONE = (ctypes.c_uint32 * 6)()

# Orca as a Unix user of its own (slice/README-details.md, "Orca as a Unix user of its own").
# PENGUIN_SLICE_ORCA_USER names it; unset, Orca runs as the slice service's own user (one
# machine). Set, the slice service starts Orca as that user and group with no other groups
# and the umask ORCA_UMASK, shares with that group only what the one slice needs (its
# output folder, read and written; its input files, read; the folders above them, passed
# through), and once Orca is gone runs ORCA_SWEEP as that user: every process left of that
# user is killed when no other Orca runs, and everything in the output folder is made the
# group's to read, write and remove, whatever Orca did to its modes. Starting Orca as another
# user and stopping it need CAP_SETUID, CAP_SETGID and CAP_KILL, which the slice container's
# start command gives the slice service (slice/container/as-the-service.sh).
ORCA_USER_ENV = "PENGUIN_SLICE_ORCA_USER"
ORCA_UMASK = 0o007            # what Orca writes, its group may read, write and remove
NEEDED_CAPABILITIES = {"CAP_KILL": 5, "CAP_SETGID": 6, "CAP_SETUID": 7}
ORCA_SWEEP = ("/bin/sh", "-c", 'if [ "$1" = kill ]; then kill -s KILL -- -1 2>/dev/null; fi; '
              'exec chmod -R g+rwX -- "$2"', "orca-sweep")
ORCA_SWEEP_TIMEOUT_S = 60     # a hang guard: a chmod of one slice's folder takes milliseconds
BAD_ORCA_USER_MESSAGE = ("The setting {env} is {value}, {problem}; set it to the Unix user Orca runs as, or unset it "
                         "to run Orca as the slice service's own user.")


@dataclass(frozen=True)
class OrcaUser:
    """The Unix user Orca runs as: its name, uid and primary group's gid."""
    name: str
    uid: int
    gid: int


def orca_user(environ=None):
    """The OrcaUser PENGUIN_SLICE_ORCA_USER names, or None when it is unset or empty.
    Raises limits.SettingError (naming the setting) for a user this machine does not know."""
    import pwd
    from .limits import SettingError
    raw = (os.environ if environ is None else environ).get(ORCA_USER_ENV, "")
    if raw == "":
        return None
    try:
        entry = pwd.getpwnam(raw)
    except (KeyError, ValueError):
        raise SettingError(BAD_ORCA_USER_MESSAGE.format(env=ORCA_USER_ENV, value=repr(raw[:40]),
                                                        problem="a user this machine does not know")) from None
    return OrcaUser(entry.pw_name, entry.pw_uid, entry.pw_gid)


def effective_capabilities(status_path="/proc/self/status"):
    """The capabilities this process holds now, as a bit mask (CapEff); 0 when unreadable."""
    try:
        with open(status_path, "rb") as fh:
            match = re.search(rb"^CapEff:\s*([0-9a-fA-F]+)$", fh.read(), re.M)
    except OSError:
        return 0
    return int(match.group(1), 16) if match else 0


def check_orca_user(user, capabilities=None, uid=None, groups=None):
    """Refuse (limits.SettingError, naming the setting) an Orca user the slice service cannot
    run Orca as: its own user, one whose group it is not a member of (it would not read what
    Orca writes), or any while it lacks CAP_SETUID, CAP_SETGID or CAP_KILL (it could neither
    start Orca as that user nor stop it). None for no Orca user: nothing to check."""
    from .limits import SettingError
    if user is None:
        return
    capabilities = effective_capabilities() if capabilities is None else capabilities
    uid = os.getuid() if uid is None else uid
    groups = set(os.getgroups()) | {os.getgid()} if groups is None else set(groups)
    missing = [name for name, bit in NEEDED_CAPABILITIES.items() if not capabilities & (1 << bit)]
    problem = None
    if user.uid == uid:
        problem = "the slice service's own user"
    elif user.gid not in groups:
        problem = f"a user whose group (gid {user.gid}) the slice service is not a member of"
    elif missing:
        problem = f"but the slice service lacks {', '.join(missing)} to run Orca as another user"
    if problem:
        raise SettingError(BAD_ORCA_USER_MESSAGE.format(env=ORCA_USER_ENV, value=repr(user.name), problem=problem))


def _give_group(path, gid, add_mode):
    """Make `path`, when this process owns it, the group `gid`'s and add `add_mode` to its mode."""
    info = os.lstat(path)
    if info.st_uid != os.getuid():
        return
    if info.st_gid != gid:
        os.chown(path, -1, gid)
    os.chmod(path, (info.st_mode & 0o7777) | add_mode)


def share_with_orca(output_dir, inputs, user):
    """Let `user`'s group into one slice and nothing else: `output_dir` read, written and
    passed through, its new entries the group's (set-group-ID); each input file read; and
    every folder above them that this process owns passed through (not listed). Folders
    and files this process does not own are left as they are."""
    output_dir = Path(output_dir)
    _give_group(output_dir, user.gid, 0o2770)
    for path in inputs:
        path = Path(path).resolve()
        if path.is_file():
            _give_group(path, user.gid, 0o040)
    for path in {output_dir, *(Path(p).resolve() for p in inputs)}:
        for folder in itertools.takewhile(lambda f: f.stat().st_uid == os.getuid(), path.parents):
            _give_group(folder, user.gid, 0o010)


_ORCAS = {"running": 0}           # Orcas of this process running as an Orca user, under _ORCAS_LOCK
_ORCAS_LOCK = threading.Lock()


def sweep_after_orca(output_dir, user, kill_left=True, run=subprocess.run):
    """Once an Orca run as `user` is gone: as that user, kill every process of it left
    (`kill_left`: only when no other Orca runs) and make everything in `output_dir` its
    group's to read, write and remove. Returns the sweep's exit status, or None when it
    could not run; never raises, since a slice's outcome is already decided."""
    try:
        done = run([*ORCA_SWEEP, "kill" if kill_left else "keep", str(output_dir)], stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=ORCA_SWEEP_TIMEOUT_S,
                   **_as_user(user))
    except (OSError, subprocess.SubprocessError):
        return None
    return done.returncode


def _as_user(user):
    """Popen's arguments that start a process as `user`: its uid and gid, no other groups,
    ORCA_UMASK, and a child set-up that drops every capability it could inherit."""
    return {"user": user.uid, "group": user.gid, "extra_groups": [], "umask": ORCA_UMASK,
            "preexec_fn": _child_setup if _LIBC is not None else None}


def orca_bin():
    """The Orca wrapper this process uses: PENGUIN_SLICE_ORCA, else slice/tools/orca."""
    configured = os.environ.get(ORCA_ENV)
    return Path(configured) if configured else DEFAULT_ORCA_BIN


def _require_binary():
    path = orca_bin()
    if not path.is_file():
        raise RuntimeError(f"Orca Slicer is missing at {path}; run `make install`")
    return path


class SliceError(Exception):
    """A slice that produced no usable archive.

    `message` is one sentence fit for the user; `details` is the evidence for the
    server log (Orca's code and reason, the last lines it printed); `code` is Orca's exit
    code (slice_stl) or its return code (slice_plate), "timeout", or None when Orca did
    not report one. `error_code` is the error report's code; `where` the part, instance and
    height, when known. `reason` is Orca's own reason, for the log; `peak_rss_kb` and
    `wall_s` describe the Orca run, when there was one. `remedy`, when set, replaces the
    code's remedy, and `no_action` drops its action (a plate of one instance cannot lose one)."""

    def __init__(self, message, details="", code=None, error_code="slice.orca_failed", where=None, reason="",
                 run=None):
        super().__init__(message)
        self.message = message
        self.details = details
        self.code = code
        self.error_code = error_code
        self.where = where or {}
        self.reason = reason
        self.peak_rss_kb = run.peak_kb if run else None
        self.wall_s = run.wall_s if run else None
        self.cpu_s = run.cpu_s if run else None
        self.remedy = None
        self.no_action = False
        self.orca_sentence = None       # Orca's own sentence, kept for the two failures about a gap
        # How Orca ended, for the failed line beside orca_reason: its exit code, or the name of
        # the signal it ended on; both None when Orca did not run.
        returncode = run.returncode if run else None
        self.exit_code = returncode if returncode is not None and returncode >= 0 else None
        self.signal = _signal_name(-returncode) if returncode is not None and returncode < 0 else None


class SliceCancelled(Exception):
    """The slice was cancelled and Orca is gone."""

    error_code = "slice.cancelled"

    def __init__(self, details=""):
        super().__init__(CANCELLED_MESSAGE)
        self.message = CANCELLED_MESSAGE
        self.details = details
        self.where = {}


@dataclass
class SliceResult:
    output_path: Path
    print_time_s: float | None
    filament_m: float | None
    filament_g: float | None
    layer_count: int | None
    warnings: list = field(default_factory=list)
    peak_rss_kb: int | None = None
    wall_s: float | None = None
    cpu_s: float | None = None          # Orca's processor time, user and system
    memory_note: str | None = None      # set when Orca's peak passed the ceiling and it finished first
    stop_note: str | None = None        # set when a stop reached Orca after its sliced file was complete
    # What the plate needs of the printer (print_config.plate_needs), read from the profiles Orca
    # was given while they are still there; set by plate_configuration.run_plate_configuration.
    plate_needs: dict | None = None

    def summary(self):
        return {"print_time_s": self.print_time_s, "filament_m": self.filament_m,
                "filament_g": self.filament_g, "layer_count": self.layer_count,
                "warnings": list(self.warnings)}


@dataclass(frozen=True)
class SliceProfiles:
    printer: Path
    filament: Path
    process: Path


DEFAULT_PROFILES = SliceProfiles(PROFILE_DIR / "printer.json", PROFILE_DIR / "filament.json",
                                 PROFILE_DIR / "process.json")


class Stop:
    """A request to stop a running Orca: set() by a cancel, the timer or the watchdog, read
    by run_process. The first reason set is kept: a later set() wakes the listeners again
    but never changes what is reported."""

    def __init__(self):
        self._lock = threading.Lock()
        self._listeners = []
        self.reason = None

    def set(self, reason="cancel"):
        with self._lock:
            if self.reason is None:
                self.reason = reason
            listeners = list(self._listeners)
        for listener in listeners:
            listener()

    def is_set(self):
        return self.reason is not None

    def listen(self, listener):
        with self._lock:
            self._listeners.append(listener)
            already = self.reason is not None
        if already:
            listener()


class MemoryReading:
    """The memory watchdog's last reading of Orca's process group, handed to the slice job
    for its progress line: `last` is (resident kB, peak kB so far), or None before the first
    reading and when no watchdog runs (no ceiling). Written by the watchdog's thread alone and
    read without a lock: one attribute, replaced whole, so a reader sees a reading at most one
    sample old."""

    __slots__ = ("last",)

    def __init__(self):
        self.last = None


@dataclass
class OrcaExit:
    """How an Orca run ended. `returncode` is Popen's (negative: the signal); `stopped` is
    "cancel", "timeout" or "memory" (the watchdog) when the slice service stopped it;
    `escalated` when SIGTERM was not enough; `output` the tail of what it printed;
    `peak_rss_kb` the kernel's ru_maxrss of Orca at exit; `memory_peak_kb` the highest peak
    of Orca's process group the watchdog read (the sum of its processes' high-water marks),
    and `memory_ceiling_kb` its ceiling, when it ran. `overtaken` is the reason of a stop
    that was asked and sent but is not what ended Orca (then `stopped` is None), with
    `overtaken_dying` when Orca was already ending as it was asked."""
    returncode: int
    output: str
    stopped: str | None = None
    escalated: bool = False
    peak_rss_kb: int | None = None      # the kernel's ru_maxrss: also counts this process at the fork; not reported
    wall_s: float | None = None
    cpu_s: float | None = None          # Orca's processor time, user and system, from wait4
    oom_kills: int | None = None
    memory_peak_kb: int | None = None
    memory_ceiling_kb: int | None = None
    overtaken: str | None = None
    overtaken_dying: bool = False

    @property
    def peak_kb(self):
        """The peak memory reported for this run: the watchdog's highest reading of Orca's
        process group alone; None when the watchdog did not run or read nothing."""
        return self.memory_peak_kb

    def over_ceiling(self):
        return self.memory_ceiling_kb is not None and (self.peak_kb or 0) > self.memory_ceiling_kb


def build_command(stl_path, output_dir):
    # Orca runs with cwd=output_dir, so every path handed to it must be
    # absolute: a relative one would be read against the wrong directory.
    stl_path = Path(stl_path).resolve()
    output_dir = Path(output_dir).resolve()
    archive_name = stl_path.stem + ARCHIVE_SUFFIX
    return [
        str(orca_bin()),
        "--debug", ORCA_LOG_LEVEL, "--logfile", str(output_dir / ORCA_LOG),
        "--datadir", str(output_dir / "datadir"),
        "--load-settings", f"{PROFILE_DIR / 'printer.json'};{PROFILE_DIR / 'process.json'}",
        "--load-filaments", str(PROFILE_DIR / "filament.json"),
        "--arrange", "1",
        "--slice", "0",
        "--pipe", str(output_dir / PROGRESS_FIFO),
        "--export-3mf", archive_name,
        "--outputdir", str(output_dir),
        str(stl_path),
    ]


def build_plate_command(model_3mf, profiles, output_dir):
    """The plate's command: placement is the 3MF's, so Orca must neither arrange nor orient
    (leaving --arrange out arranges). Paths absolute, as in build_command."""
    model_3mf = Path(model_3mf).resolve()
    output_dir = Path(output_dir).resolve()
    return [
        str(orca_bin()),
        "--debug", ORCA_LOG_LEVEL, "--logfile", str(output_dir / ORCA_LOG),
        "--datadir", str(output_dir / "datadir"),
        "--load-settings", f"{Path(profiles.printer).resolve()};{Path(profiles.process).resolve()}",
        "--load-filaments", str(Path(profiles.filament).resolve()),
        "--arrange", "0",
        "--orient", "0",
        "--slice", "0",
        "--pipe", str(output_dir / PROGRESS_FIFO),
        "--export-3mf", PLATE_ARCHIVE,
        "--outputdir", str(output_dir),
        str(model_3mf),
    ]


def _tail(text, n=DETAIL_LINES):
    return "\n".join(text.splitlines()[-n:])


def orca_env(output_dir, shared=False):
    """Orca's environment: the allowlist, plus a private HOME and private XDG directories
    under output_dir (short names: Wayland's socket path must stay under 108 bytes). When
    Orca runs as a user of its own (`shared`), those folders are its group's to write
    (output_dir's group, set-group-ID), and its TMPDIR is a folder of its own there too,
    since it can write nowhere else."""
    output_dir = Path(output_dir)
    home = output_dir / "home"
    config_home = output_dir / "xdg-config"
    runtime_dir = output_dir / "xdg-runtime"
    tmp_dir = output_dir / "tmp"
    folders = (home, config_home, runtime_dir, tmp_dir) if shared else (home, config_home, runtime_dir)
    for directory in folders:
        directory.mkdir(exist_ok=True)
        if shared:
            os.chmod(directory, 0o2770)
    if not shared:
        os.chmod(runtime_dir, 0o700)
    env = {name: os.environ[name] for name in ENV_ALLOWLIST if name in os.environ}
    env.update({"HOME": str(home), "XDG_CONFIG_HOME": str(config_home), "XDG_RUNTIME_DIR": str(runtime_dir),
                "LC_ALL": "C"})
    if shared:
        env["TMPDIR"] = str(tmp_dir)
    return env


def _child_setup():  # pragma: no cover  (runs in the forked child, which coverage does not see)
    """Runs in the child between fork and exec, after Popen has switched it to Orca's user
    when there is one (Linux): die with the parent thread (set after the switch, which would
    clear it); clear the ambient capabilities, so the program it execs holds none of the
    slice service's, and empty its inheritable set, which the switch of user leaves as the
    slice service's (seen on Railway, Sat 2026-12-05: CapInh 0xe0 in Orca until this); and
    never gain a privilege by exec. tests/test_orca_runner.py's
    test_orca_does_not_outlive_a_service_that_is_killed fails without the first; the slice
    container's checks show the others (slice/container/check-container.sh)."""
    _LIBC.prctl(_PR_SET_PDEATHSIG, signal.SIGKILL, 0, 0, 0)
    _LIBC.prctl(_PR_CAP_AMBIENT, _PR_CAP_AMBIENT_CLEAR_ALL, 0, 0, 0)
    _LIBC.capset(_CAP_HEADER, _CAP_NONE)
    _LIBC.prctl(_PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0)


_LIBC = ctypes.CDLL(None, use_errno=True) if sys.platform.startswith("linux") else None


def _oom_kills():
    """The kernel's count of out-of-memory kills in this cgroup, or None when unknown."""
    try:
        text = Path("/sys/fs/cgroup/memory.events").read_text()
    except OSError:
        return None
    match = re.search(r"^oom_kill (\d+)$", text, re.M)
    return int(match.group(1)) if match else None


_STATUS_KB_RE = re.compile(rb"^(VmRSS|VmHWM):\s+(\d+) kB$", re.M)


def group_memory_kb(pgid, proc="/proc"):
    """(resident kB, high-water kB) of process group `pgid`: each summed over the group's
    processes from `proc`/<pid>/status (VmRSS, and VmHWM, the kernel's peak of VmRSS since
    the process started), the group found from `proc`/<pid>/stat. None when there is no
    such table. A process that exits while the table is read is skipped: any error reading
    its entry means it is gone."""
    try:
        entries = os.listdir(proc)
    except OSError:
        return None
    rss = hwm = 0
    for name in entries:
        if not name.isdigit():
            continue
        try:
            with open(os.path.join(proc, name, "stat"), "rb") as fh:
                fields = fh.read().rsplit(b")", 1)[-1].split()
            if int(fields[2]) != pgid:              # after the name: state, ppid, pgrp, ...
                continue
            with open(os.path.join(proc, name, "status"), "rb") as fh:
                values = dict(_STATUS_KB_RE.findall(fh.read()))
        except (OSError, ValueError, IndexError):
            continue
        rss += int(values.get(b"VmRSS", 0))
        hwm += int(values.get(b"VmHWM", values.get(b"VmRSS", 0)))
    return rss, hwm


MEMORY_READER = group_memory_kb   # the watchdog's reader; the fast suite injects one


def service_memory_kb(pid=None, proc="/proc"):
    """The resident memory (VmRSS, kB) the slice service process `pid` (this one by default)
    and its Orcas hold together: its own, and that of every process in the process group of
    each of its children (each Orca leads a group of its own, with whatever it started).
    None when `proc` cannot be read. A process that exits while the table is read is
    skipped."""
    pid = os.getpid() if pid is None else pid
    try:
        entries = [name for name in os.listdir(proc) if name.isdigit()]
    except OSError:
        return None
    table = {}
    for name in entries:
        try:
            with open(os.path.join(proc, name, "stat"), "rb") as fh:
                fields = fh.read().rsplit(b")", 1)[-1].split()
            with open(os.path.join(proc, name, "status"), "rb") as fh:
                values = dict(_STATUS_KB_RE.findall(fh.read()))
            table[int(name)] = (int(fields[1]), int(fields[2]), int(values.get(b"VmRSS", 0)))
        except (OSError, ValueError, IndexError):
            continue
    groups = {child for child, (ppid, _pgid, _rss) in table.items() if ppid == pid}
    return sum(rss for other, (_ppid, pgid, rss) in table.items() if other == pid or pgid in groups)

_PF_EXITING = 0x4                 # the kernel's task flag for a process in exit (stat field 9)
# Signals whose default action does not end a process.
_HARMLESS_BY_DEFAULT = {signal.SIGCHLD, signal.SIGCONT, signal.SIGURG, signal.SIGWINCH, signal.SIGSTOP,
                        signal.SIGTSTP, signal.SIGTTIN, signal.SIGTTOU}
_STATUS_FIELD_RE = re.compile(rb"^(\w+):\s*(\S+)", re.M)


def orca_dying(pid, proc="/proc"):
    """Whether process `pid` is already ending: a zombie, in exit (PF_EXITING), writing a
    core file, or with a signal pending that will end it (SIGKILL, or one it neither
    handles, ignores nor blocks and whose default action ends a process; the kernel turns
    such a signal into a pending SIGKILL at once). Read from `proc`/<pid>/status, then
    `proc`/<pid>/stat; False when either cannot be read."""
    try:
        with open(os.path.join(proc, str(pid), "status"), "rb") as fh:
            status = dict(_STATUS_FIELD_RE.findall(fh.read()))
        with open(os.path.join(proc, str(pid), "stat"), "rb") as fh:
            fields = fh.read().rsplit(b")", 1)[-1].split()
        state, flags = fields[0], int(fields[6])          # after the name: state, ppid, ..., flags
        pending = int(status[b"SigPnd"], 16) | int(status[b"ShdPnd"], 16)
        handled = int(status[b"SigBlk"], 16) | int(status[b"SigIgn"], 16) | int(status[b"SigCgt"], 16)
    except (OSError, ValueError, IndexError, KeyError):
        return False
    if state in (b"Z", b"X", b"x") or flags & _PF_EXITING or status.get(b"CoreDumping") == b"1":
        return True
    if pending & (1 << (signal.SIGKILL - 1)):
        return True
    fatal = pending & ~handled
    return any(fatal & (1 << (number - 1)) and number not in _HARMLESS_BY_DEFAULT for number in range(1, 65))


DYING_PROBE = orca_dying          # the stop's probe of Orca's state; tests inject one


class _LineReader:
    """Splits a byte stream into lines, cutting any line at MAX_LINE_BYTES."""

    def __init__(self, on_line):
        self._buffer = b""
        self._dropping = False
        self._on_line = on_line

    def feed(self, chunk):
        data = self._buffer + chunk
        lines = data.split(b"\n")
        self._buffer = lines.pop()
        for line in lines:
            if self._dropping:
                self._dropping = False
                continue
            self._emit(line)
        if len(self._buffer) > MAX_LINE_BYTES:
            if not self._dropping:
                self._emit(self._buffer[:MAX_LINE_BYTES] + b" [line cut]")
            self._dropping = True
            self._buffer = b""

    def close(self):
        if self._buffer and not self._dropping:
            self._emit(self._buffer)
        self._buffer = b""

    def _emit(self, line):
        self._on_line(line.decode("utf-8", errors="replace").rstrip("\r"))


def _pump(streams, wake_fd):
    """Read every stream in `streams` ({fd: _LineReader}) until each reaches its end, or
    until `wake_fd` is readable (Orca and its group are gone); then read what is left
    without blocking. One thread; never holds more than the readers keep."""
    selector = selectors.DefaultSelector()
    for fd in streams:
        selector.register(fd, selectors.EVENT_READ)
    selector.register(wake_fd, selectors.EVENT_READ)
    open_fds = set(streams)
    try:
        while open_fds:
            for key, _events in selector.select():
                if key.fd == wake_fd:
                    for fd in list(open_fds):
                        _drain(fd, streams[fd])
                    return
                chunk = os.read(key.fd, 65536)
                if chunk:
                    streams[key.fd].feed(chunk)
                else:
                    selector.unregister(key.fd)
                    open_fds.discard(key.fd)
    finally:
        selector.close()
        for reader in streams.values():
            reader.close()


def _drain(fd, reader):
    os.set_blocking(fd, False)
    try:
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                return
            reader.feed(chunk)
    except BlockingIOError:
        return


def _progress_line(line, on_progress):
    """One line from --pipe: Orca's JSON progress message, to on_progress(stage, fraction,
    message). Anything that is not such a message is ignored."""
    try:
        data = json.loads(line)
    except ValueError:
        return
    if not isinstance(data, dict) or not isinstance(data.get("message"), str):
        return
    percent = data.get("total_percent")
    fraction = None
    if isinstance(percent, (int, float)) and not isinstance(percent, bool) and 0 <= percent <= 100:
        fraction = percent / 100
    on_progress(ORCA_STAGES.get(data["message"]), fraction, data["message"])


def run_process(cmd, *, cwd, env, timeout_s, stop=None, on_progress=None, grace_s=None,
                timer=None, progress_fifo=None, clock=None, memory_ceiling_kb=None,
                memory_reader=None, sample_s=None, user=None, memory_reading=None):
    """Run Orca and wait for it and its whole process group to be gone. Returns OrcaExit.

    `stop` (a Stop) ends the run early; `timer(timeout_s, fn)` (threading.Timer by
    default; tests inject one) sets it with reason "timeout". `progress_fifo` is a FIFO
    (os.mkfifo) whose path is given to --pipe: it is read while Orca runs, each message
    passed to `on_progress`, and removed afterwards. Once Orca has started, `on_progress`
    gets the stage "slicing" before any message of Orca's. With `memory_ceiling_kb`, the
    watchdog samples `memory_reader(pgid)` (MEMORY_READER by default) at once, then every
    `sample_s` (MEMORY_SAMPLE_S) until Orca exits, and at every progress message of Orca's
    while Orca runs, and sets `stop` with reason "memory"
    when a sample's peak (the higher of its resident and high-water figures) passes the
    ceiling. A stop is sent only when Orca is still running once it has been asked, and is
    reported in `stopped` only when it is what ended Orca: when Orca was already ending
    (DYING_PROBE, read just before the SIGTERM) or, sent only SIGTERM, ended on another
    signal, the reason goes into `overtaken` instead. With `user` (an OrcaUser), Orca is
    started as that user (_as_user). Raises OSError when Orca cannot be started, as that
    user too.

    Each of the watchdog's readings is also kept, as (resident kB, peak kB so far), in
    `memory_reading` (a MemoryReading): by default the one `on_progress` carries as its
    `memory`, which is how the pool's JobContext hands the slice job's own holder through the
    callers to here, for its progress line. `clock` is CLOCK by default."""
    stop = stop or Stop()
    clock = clock or CLOCK
    memory_reading = memory_reading if memory_reading is not None else getattr(on_progress, "memory", None)
    on_progress = on_progress or (lambda stage, fraction, message: None)
    tail = collections.deque(maxlen=TAIL_LINES)
    streams = {}
    fifo_fds = []
    memory = {"peak_kb": None}
    reaping = threading.Lock()        # held to reap Orca, so no sample reads a pid that is reaped
    exited = threading.Event()
    proc = None

    def sample():
        """One reading of Orca's group, while it runs (the watchdog's thread only): the peak
        kept, the stop asked at the ceiling. True once it has asked the stop, None once Orca
        has exited (nothing read: its pid may be reaped), else False."""
        with reaping:
            if exited.is_set():
                return None
            reading = (memory_reader or MEMORY_READER)(proc.pid)
        if reading is None:
            return False
        peak = max(reading)                  # (resident, high-water)
        memory["peak_kb"] = max(memory["peak_kb"] or 0, peak)
        if memory_reading is not None:
            memory_reading.last = (reading[0], memory["peak_kb"])
        if peak > memory_ceiling_kb:
            stop.set("memory")
            return True
        return False

    poke = threading.Event()          # wakes the watchdog for a sample now

    def progress(stage, fraction, message):
        on_progress(stage, fraction, message)
        poke.set()                           # a sample at every message: one follows "All done, Success"

    if progress_fifo is not None:
        # Open both ends ourselves: the read end so Orca's open never blocks, a write end so
        # the read end sees no end of file before Orca has opened it.
        read_fd = os.open(progress_fifo, os.O_RDONLY | os.O_NONBLOCK)
        fifo_fds = [read_fd, os.open(progress_fifo, os.O_WRONLY | os.O_NONBLOCK)]
        os.set_blocking(read_fd, True)
        streams[read_fd] = _LineReader(lambda line: _progress_line(line, progress))
    oom_before = _oom_kills()
    started = clock()
    try:
        as_user = _as_user(user) if user is not None else {"preexec_fn": _child_setup if _LIBC is not None else None}
        proc = subprocess.Popen(cmd, env=env, cwd=str(cwd), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, start_new_session=True, **as_user)
    except BaseException:
        for fd in fifo_fds:
            os.close(fd)
        if progress_fifo is not None:
            Path(progress_fifo).unlink(missing_ok=True)
        raise
    streams[proc.stdout.fileno()] = _LineReader(tail.append)
    # Before the pump starts, so no message of Orca's can be overtaken by it.
    on_progress("slicing", None, "Slicing the plate")
    wake_r, wake_w = os.pipe()
    wake = threading.Event()

    def note_exit():
        try:
            _wait_for_exit(proc.pid)
        finally:            # set even if the wait fails, so the watchdog and the stop can never wait for ever
            exited.set()
            wake.set()
            poke.set()

    def watch_memory():
        # The one thread that samples: every `interval`, and at once when poked (a progress
        # message). A poke during a sample is kept for the next wait, never lost.
        interval = MEMORY_SAMPLE_S if sample_s is None else sample_s
        while True:
            poke.clear()
            if sample() is not False:        # the stop asked, or Orca gone (its exit pokes)
                return
            poke.wait(interval)

    pump = threading.Thread(target=_pump, args=(streams, wake_r), name="orca-output", daemon=True)
    waiter = threading.Thread(target=note_exit, name="orca-wait", daemon=True)
    watchdog = threading.Thread(target=watch_memory, name="orca-memory", daemon=True) \
        if memory_ceiling_kb is not None else None
    # Made before the pump starts, so every message of Orca's is read with the deadline in place.
    deadline = (timer or TIMER)(timeout_s, lambda: stop.set("timeout"))
    deadline.daemon = True
    pump.start()
    waiter.start()
    if watchdog:
        watchdog.start()
    stop.listen(wake.set)
    deadline.start()
    escalated = dying = False
    try:
        wake.wait()
        # A stop counts only if Orca is still running now that it has been asked: one asked
        # as Orca ends by itself (before the waiter thread has noted the exit) is not sent.
        stopped = stop.reason if stop.is_set() and not exited.is_set() and _still_running(proc.pid) else None
        if stopped:
            dying = DYING_PROBE(proc.pid)            # already ending: the stop will not be what ends it
            _signal_group(proc.pid, signal.SIGTERM)
            if not exited.wait(STOP_GRACE_S if grace_s is None else grace_s):
                escalated = True
                _signal_group(proc.pid, signal.SIGKILL)
                exited.wait()
    finally:
        deadline.cancel()
        _signal_group(proc.pid, signal.SIGKILL)       # anything Orca left behind
        # Reap only once the waiter has noted the exit: reaping first would fail its wait. This
        # matters when the wait above ends by an exception (an interrupt): Orca is killed here.
        exited.wait()
        with reaping:
            _pid, status, usage = os.wait4(proc.pid, 0)
        proc.returncode = os.waitstatus_to_exitcode(status)
        waiter.join()
        if watchdog:
            watchdog.join()
        os.write(wake_w, b"x")
        pump.join()
        proc.stdout.close()
        for fd in fifo_fds + [wake_r, wake_w]:
            os.close(fd)
        if progress_fifo is not None:
            Path(progress_fifo).unlink(missing_ok=True)
    oom_after = _oom_kills()
    oom = oom_after - oom_before if oom_before is not None and oom_after is not None else None
    overtaken = None
    if stopped and (dying or (not escalated and proc.returncode < 0 and -proc.returncode != signal.SIGTERM)):
        # Sent only SIGTERM, Orca ended on another signal; or it was ending already: the stop
        # did not end it, so how it ended is what is reported. (The wrapper execs Orca, so
        # the return code is Orca's own.)
        overtaken, stopped = stopped, None
    return OrcaExit(returncode=proc.returncode, output="\n".join(tail), stopped=stopped, escalated=escalated,
                    peak_rss_kb=usage.ru_maxrss // (1024 if sys.platform == "darwin" else 1),
                    wall_s=round(clock() - started, 3), cpu_s=round(usage.ru_utime + usage.ru_stime, 3),
                    oom_kills=oom, memory_peak_kb=memory["peak_kb"],
                    memory_ceiling_kb=memory_ceiling_kb, overtaken=overtaken, overtaken_dying=dying)


def _wait_for_exit(pid):
    """Block until child `pid` has exited, without reaping it: the group id stays ours."""
    os.waitid(os.P_PID, pid, os.WEXITED | os.WNOWAIT)


def _still_running(pid):
    """Whether child `pid` has not exited yet; it is not reaped either way (WNOWAIT)."""
    return os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is None


def _signal_group(pgid, sig):
    try:
        os.killpg(pgid, sig)
    except (ProcessLookupError, PermissionError):
        pass


def _run_orca(cmd, output_dir, archive, timeout_s, stop=None, on_progress=None, memory_ceiling_mb=None,
              inputs=()):
    """Run Orca in output_dir with its private environment, under the memory watchdog with
    `memory_ceiling_mb` (limits.max_peak_mb() when None); its OrcaExit, for settle() to
    judge. Whatever an earlier run left in output_dir that settle() reads (the sliced file
    `archive` and its temporary name, result.json, the debug log) is removed first, so a
    run stopped before Orca writes anything is never handed an old file. A `stop` already
    set by a cancel (a replacement, a shutdown, a requested cancel) that came before Orca raises
    SliceCancelled and Orca is never started (a timeout or a watchdog stop is set only by
    the run itself, once Orca runs). With an Orca user (orca_user()), Orca runs as that
    user, given output_dir and `inputs` (the files it reads) and nothing more
    (share_with_orca), and sweep_after_orca follows the run. Raises RuntimeError when the
    binary is missing, SliceError when the scratch folder cannot be written or Orca cannot
    start (slice.orca_unstartable, also when it cannot be started as its user)."""
    if stop is not None and stop.is_set() and stop.reason not in KEEPING_STOPS:
        raise SliceCancelled(f"stopped by the slice service ({stop.reason}) before Orca was started")
    _require_binary()
    user = orca_user()
    output_dir = Path(output_dir)
    fifo = output_dir / PROGRESS_FIFO
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        for stale in (archive, archive.with_name(archive.name + ".tmp"), output_dir / RESULT_JSON,
                      output_dir / ORCA_LOG):
            stale.unlink(missing_ok=True)
        if user is not None:
            share_with_orca(output_dir, inputs, user)
        env = orca_env(output_dir, shared=user is not None)
        os.mkfifo(fifo, 0o600)
        if user is not None:
            os.chmod(fifo, 0o660)                 # Orca, of the group, writes its progress into it
    except OSError as exc:
        raise SliceError(SCRATCH_UNWRITABLE_MESSAGE, f"{type(exc).__name__}: {exc}",
                         error_code="slice.scratch_unwritable") from None
    ceiling_mb = max_peak_mb() if memory_ceiling_mb is None else memory_ceiling_mb
    if user is not None:
        with _ORCAS_LOCK:
            _ORCAS["running"] += 1
    try:
        run = run_process(cmd, cwd=output_dir, env=env, timeout_s=timeout_s, stop=stop, on_progress=on_progress,
                          progress_fifo=fifo, memory_ceiling_kb=ceiling_mb * 1024, user=user)
    except OSError as exc:
        # The wrapper is missing, not executable, or not this architecture; or it cannot be
        # started as Orca's user (the slice service lacks the capabilities to switch).
        raise SliceError(UNSTARTABLE_MESSAGE, f"{type(exc).__name__}: {exc}"
                         + (f" (starting Orca as the user {user.name})" if user is not None else ""),
                         error_code="slice.orca_unstartable") from None
    finally:
        if user is not None:
            with _ORCAS_LOCK:                     # no Orca starts while the processes left are killed
                _ORCAS["running"] -= 1
                alone = _ORCAS["running"] == 0
                if alone:
                    sweep_after_orca(output_dir, user, kill_left=True)
            if not alone:
                sweep_after_orca(output_dir, user, kill_left=False)
    return run


def settle(run, archive, output_dir, supports_on=None, entries=(GCODE_ENTRY,)):
    """How an Orca run ended, decided here and nowhere else: the SliceResult, or the
    exception for its error report. In this order:

    1. A complete sliced file is never discarded by a stop the slice service decides on:
       when Orca exited 0, or was stopped for a timeout or by the watchdog (KEEPING_STOPS),
       and `archive` is complete (_result, with `entries`), the slice succeeds. A stop
       that reached Orca is recorded in stop_note, a peak over the ceiling in memory_note.
    2. A stop the slice service sent and that ended Orca (run.stopped, the first reason
       asked): "memory" is slice.out_of_memory, "timeout" slice.timeout, any other (a
       replacement, a shutdown, a requested cancel) SliceCancelled, even with a complete file.
    3. Orca's own ending: its failure's error report, or the sliced file's own fault. A stop
       that was asked but did not end Orca (run.overtaken) is named in the detail."""
    if run.returncode == 0 or run.stopped in KEEPING_STOPS:
        try:
            return _result(archive, output_dir, run, entries)
        except SliceError:
            if not run.stopped:
                raise
    if run.stopped:
        raise _stop_error(run)
    exc = _exit_error(run, output_dir, supports_on)
    if run.overtaken:
        first, _, rest = exc.details.partition("\n")
        exc.details = "\n".join(part for part in (first, _overtaken_text(run), rest) if part)
    raise exc


def _overtaken_text(run):
    if run.overtaken_dying:
        return f"it was already ending when the slice service asked it to stop ({run.overtaken})"
    return f"the slice service had asked it to stop ({run.overtaken}) and sent SIGTERM, which is not what ended it"


def _ceiling_text(run):
    return f"the ceiling of {run.memory_ceiling_kb:,} kB ({MAX_PEAK_MB_ENV}={run.memory_ceiling_kb // 1024})"


def _peak_text(run):
    """The peak and where it was read: the watchdog's reading of Orca's processes alone."""
    return f"a peak of {run.peak_kb:,} kB (the watchdog's high-water reading of Orca's processes)"


def _stop_error(run):
    """The exception for a stop the slice service sent to a running Orca."""
    if run.stopped == "memory":
        return SliceError(OUT_OF_MEMORY_MESSAGE,
                          f"{_stop_detail(run)}: Orca's processes reached {_peak_text(run)}, over "
                          f"{_ceiling_text(run)}\n" + _tail(run.output, DETAIL_LINES - 1),
                          error_code="slice.out_of_memory", reason=MEMORY_STOP_REASON, run=run)
    if run.stopped == "timeout":
        return SliceError(TIMEOUT_MESSAGE, _stop_detail(run) + "\n" + _tail(run.output, DETAIL_LINES - 1),
                          code="timeout", error_code="slice.timeout", run=run)
    return SliceCancelled(_stop_detail(run))          # a replacement, a shutdown, a requested cancel


def _stop_detail(run):
    how = "SIGTERM, then SIGKILL after the grace time" if run.escalated else "SIGTERM"
    return f"stopped by the slice service ({run.stopped}) with {how} after {run.wall_s} s"


def _signal_name(number):
    try:
        return signal.Signals(number).name
    except ValueError:
        return "unknown signal"


def _failure_details(exit_code, output, reasons=()):
    # The exit code leads, then Orca's own reasons when it gave them, then the last lines of
    # output: the code is always visible and the reasons are never cut.
    lead = [f"exit code {exit_code}"] + [f"orca {name}: {text}" for name, text in reasons if text]
    return "\n".join(lead + [_tail(output, max(DETAIL_LINES - len(lead), 5))])


def _out_of_memory(run, reason=""):
    return OUT_OF_MEMORY_RE.search(run.output) or OUT_OF_MEMORY_RE.search(reason)


def _signal_failure(run):
    """The SliceError for an Orca that ended on a signal the slice service did not send."""
    number = -run.returncode
    name = _signal_name(number)
    evidence = f"ended by signal {number} ({name}), not sent by the slice service"
    if run.oom_kills:
        evidence += f"; the kernel's oom_kill count rose by {run.oom_kills}"
    elif run.oom_kills == 0:
        evidence += "; the kernel's oom_kill count did not change"
    else:
        evidence += "; the kernel's oom_kill count could not be read"
    detail = evidence + "\n" + _tail(run.output, DETAIL_LINES - 1)
    if run.oom_kills or _out_of_memory(run):
        # Only the kernel's own count, or Orca's own words, say a kill was for memory; a
        # SIGKILL with neither came from someone else (slice.orca_killed below).
        return SliceError(OUT_OF_MEMORY_MESSAGE, detail, error_code="slice.out_of_memory", run=run)
    if number in CRASH_SIGNALS:
        return SliceError(CRASHED_MESSAGE, detail, error_code="slice.orca_crashed", run=run)
    return SliceError(KILLED_MESSAGE, detail, error_code="slice.orca_killed", run=run)


def _exit_status_signal(run):
    """A wrapper that does not exec turns a signal into exit status 128 + N; that N, or None."""
    number = run.returncode - 128
    if 0 < number < 65 and "run found error, return" not in run.output:
        return number
    return None


def _complete_text(entries):
    return (f"it opens, its directory is intact, it has {' and '.join(entries)}, and every entry reads back with "
            f"its checksum")


def _result(archive, output_dir, run, entries=(GCODE_ENTRY,)):
    """The SliceResult of a complete sliced file, else the SliceError of its fault. Complete
    means, for a normal success and after a stop alike: the file is there under its final
    name (Orca writes `<name>.tmp` and renames it once written); it opens as a zip, which
    needs the end-of-central-directory record and the central directory, the last bytes a
    zip writer writes, so a file cut anywhere fails; the G-code header reads; every entry
    in `entries` is listed; and every entry listed decompresses and matches its CRC-32."""
    if not archive.is_file():
        raise SliceError(NO_OUTPUT_MESSAGE, _tail(run.output), error_code="slice.no_output", run=run)
    summary = read_summary(archive, output_dir)
    verify_archive(archive, entries)
    note = stop_note = None
    if run.over_ceiling():
        how = ("the watchdog stopped Orca only after it had written the complete sliced file" if run.stopped == "memory"
               else "Orca finished before the watchdog stopped it")
        note = f"Orca's processes reached {_peak_text(run)}, over {_ceiling_text(run)}, and {how}: the sliced file " \
               f"is delivered"
    if run.stopped:
        stop_note = (f"{_stop_detail(run)}, after Orca had written the complete sliced file ({_complete_text(entries)}):"
                     f" the sliced file is delivered")
        if not (Path(output_dir) / RESULT_JSON).is_file():
            stop_note += "; Orca had not written result.json, so its warnings are only those its debug log held by then"
    return SliceResult(output_path=archive, peak_rss_kb=run.peak_kb, wall_s=run.wall_s, cpu_s=run.cpu_s,
                       memory_note=note, stop_note=stop_note, **summary)


def _exit_error(run, output_dir, supports_on=None):
    """The SliceError for a run that failed by itself (a signal, or a non-zero exit;
    supports_on: whether the plate was sliced with supports, None for unknown)."""
    if run.returncode < 0:
        return _signal_failure(run)
    if run.returncode in UNSTARTABLE_EXITS and not read_result_json(output_dir):
        return SliceError(UNSTARTABLE_MESSAGE, f"exit code {run.returncode}: Orca did not start (the wrapper or the "
                                               f"loader failed)\n" + _tail(run.output, DETAIL_LINES - 1),
                          error_code="slice.orca_unstartable", reason=_tail(run.output, 1), run=run)
    if not read_result_json(output_dir) and _exit_status_signal(run) is not None:
        return _signal_failure(OrcaExit(-_exit_status_signal(run), run.output, peak_rss_kb=run.peak_rss_kb,
                                        wall_s=run.wall_s, cpu_s=run.cpu_s, oom_kills=run.oom_kills,
                                        memory_peak_kb=run.memory_peak_kb))
    return orca_failure(run, output_dir, supports_on)


def orca_failure(run, output_dir, supports_on=None):
    """The SliceError for a non-zero exit, its sentence chosen from Orca's own reason."""
    code = orca_return_code(output_dir, run.returncode)
    error_string = orca_error_string(output_dir)
    warnings = _warnings(read_result_json(output_dir))
    said = [(m.group(0).strip(), error_code, message) for pattern, error_code, message in ORCA_OUTPUT_REASONS
            for m in [pattern.search(run.output)] if m]
    reason = "\n".join([text for text, _c, _m in said] + [error_string] + warnings).strip()
    details = _failure_details(run.returncode, run.output,
                               [("said", text) for text, _c, _m in said] + [("error_string", error_string)]
                               + [("warning_message", w) for w in warnings])
    if _out_of_memory(run, reason):
        return SliceError(OUT_OF_MEMORY_MESSAGE, details, code, error_code="slice.out_of_memory", reason=reason,
                          run=run)
    empty = next((m for m in map(EMPTY_LAYER_RE.search, warnings) if m), None)
    if empty:
        names = [m.group(1).strip() for w in warnings for m in [OBJECT_RE.search(w)] if m]
        instance = names[0] if names else None
        low, high = empty.group(1), empty.group(2)
        where = {"height_mm": float(low)}
        if instance:
            where["instance"] = instance
        message = (EMPTY_LAYERS_MESSAGE.format(instance=instance, low=low, high=high) if instance
                   else EMPTY_LAYERS_NO_INSTANCE_MESSAGE.format(low=low, high=high))
        error_code = "slice.empty_layers_with_supports" if supports_on else "slice.empty_layers"
        # The debug log's warnings join Orca's reason for the log (orca_reason), as for its
        # general failure below; the sentence and the detail stay as they are.
        reason = "\n".join([reason] + orca_log_warnings(output_dir)).strip()
        error = SliceError(message, details, code, error_code=error_code, where=where, reason=reason, run=run)
        error.orca_sentence = _gap_sentence(empty)
        return error
    if said:
        _text, error_code, message = said[0]
        return SliceError(message, details, code, error_code=error_code, reason=reason, run=run)
    error_code, message = ORCA_RETURN_CODES.get(code, ("slice.orca_failed", SLICE_FAILED_MESSAGE))
    if error_code == "slice.bad_overrides":
        # Orca's own reason for refusing the settings is in its debug log only.
        validate = orca_log_validate_error(output_dir)
        if validate:
            first, _, rest = details.partition("\n")
            details = "\n".join([first, f"orca validate error: {validate}", rest])
            reason = "\n".join([reason, validate]).strip()
    if error_code == "slice.orca_too_close":
        return _too_close(SliceError(message, details, code, error_code=error_code, reason=reason, run=run),
                          output_dir, supports_on)
    if error_code == "slice.orca_failed":
        # Orca's general failure: the warnings it reported while slicing are in its debug log
        # only. They go to the detail, never to the sentence: Orca's words reach a user on the
        # two failures about a gap alone (contracts/error-report.md, Rules), and the debug log
        # cannot tell which warning, if any, made the slice fail.
        logged = orca_log_warnings(output_dir)
        if logged:
            first, _, rest = details.partition("\n")
            details = "\n".join([first] + [f"orca debug log warning: {w}" for w in logged] + [rest])
            reason = "\n".join([reason] + logged).strip()
    return SliceError(message, details, code, error_code=error_code, reason=reason, run=run)


def _gap_sentence(match):
    """Orca's own sentence about the gap, for the error report's orca_sentence: the line of
    its warning that EMPTY_LAYER_RE `match`ed, exactly as Orca wrote it but for the spaces
    around it; None when that line is over ORCA_SENTENCE_MAX_CHARS, since a cut quotation
    would no longer be Orca's words."""
    text = match.string
    end = text.find("\n", match.end())
    line = text[text.rfind("\n", 0, match.start()) + 1:end if end >= 0 else len(text)].strip()
    return line if len(line) <= ORCA_SENTENCE_MAX_CHARS else None


def _too_close(error, output_dir, supports_on):
    """Orca's -101 made true and useful: the pair its debug log names (the first in natural
    order, the others in the detail), the supports named as the likely cause when they are
    on, and a remedy that includes turning them off."""
    pairs = orca_log_conflicts(output_dir)
    if pairs:
        first, second = pairs[0]
        error.message = TOO_CLOSE_PAIR_MESSAGE.format(first=first, second=second)
        error.where = {"instance": first, "other_instance": second}
        head, _, rest = error.details.partition("\n")
        error.details = "\n".join([head] + [f"orca debug log: paths meet between {a} and {b}" for a, b in pairs]
                                  + [rest])
    say_supports_meet(error, supports_on)
    return error


def say_supports_meet(error, supports_on):
    """Name the supports as the likely cause in Orca's -101, or take that back: the plate's
    setting says it here, a part's own in plate_configuration._fit_to_plate."""
    bare = error.message.removesuffix(TOO_CLOSE_SUPPORTS_CLAUSE).removesuffix(".")
    error.message = bare + (TOO_CLOSE_SUPPORTS_CLAUSE if supports_on else ".")
    error.remedy = TOO_CLOSE_SUPPORTS_REMEDY if supports_on else None


_DIGITS_RE = re.compile(r"([0-9]+)")


def _natural(text):
    """A sort key that reads runs of the digits 0 to 9 as numbers, "Block #2" before
    "Block #10", without converting them (a run of any length compares by its length without
    leading zeros, then by its digits), and breaks ties on the text itself ("007" before
    "07" before "7"): the order of a set of texts never depends on the order they were found
    in, and no text makes it fail."""
    pieces = []
    for piece in _DIGITS_RE.split(text):
        if _DIGITS_RE.fullmatch(piece):
            value = piece.lstrip("0") or "0"
            pieces.append((0, len(value), value))
        else:
            pieces.append((1, 0, piece))
    return pieces, text


def _log_lines(output_dir):
    """The lines of Orca's debug log in `output_dir`, decoded (bytes that are not UTF-8
    replaced), each read as at most MAX_LINE_BYTES, at most MAX_LOG_BYTES in all; none when
    the log is missing or unreadable."""
    try:
        with open(Path(output_dir) / ORCA_LOG, "rb") as fh:
            read = 0
            while read < MAX_LOG_BYTES:
                raw = fh.readline(MAX_LINE_BYTES)
                if not raw:
                    return
                read += len(raw)
                yield raw.decode("utf-8", errors="replace")
    except OSError:
        return


def _warning_text(text):
    """One warning as a summary or a sentence keeps it, from result.json or the debug log
    alike: stripped and cut to MAX_WARNING_CHARS."""
    return text.strip()[:MAX_WARNING_CHARS]


def _first_in_order(items, limit, key=_natural):
    """The first `limit` of `items` (an iterable, read to its end) in the order of `key`,
    each once; it holds at most 2 x MAX_PLATE_WARNINGS of them at a time, so what it keeps
    is bounded however many there are, and the same whatever order they come in."""
    found = set()
    for item in items:
        found.add(item)
        if len(found) > 2 * MAX_PLATE_WARNINGS:
            found = set(sorted(found, key=key)[:max(limit, MAX_PLATE_WARNINGS)])
    return sorted(found, key=key)[:limit]


def orca_log_warnings(output_dir, limit=None):
    """The warnings Orca reported while slicing, read from its debug log in `output_dir`
    (LOG_WARNING_RE, _log_lines), each once (_warning_text), sorted (_natural: Orca's threads
    log them in an order that changes from run to run), the first `limit` of that order
    (MAX_LOG_WARNINGS by default) over the whole log read, whatever order Orca logged them
    in. [] when the log is missing, unreadable or holds none: then nothing is said that the
    log does not say."""
    texts = (_warning_text(match.group(1)) for match in map(LOG_WARNING_RE.search, _log_lines(output_dir)) if match)
    return _first_in_order((text for text in texts if text), MAX_LOG_WARNINGS if limit is None else limit)


def _pair_key(pair):
    return _natural(pair[0]), _natural(pair[1])


def orca_log_conflicts(output_dir):
    """The pairs of instances whose paths Orca found would meet (LOG_CONFLICT_RE), each pair
    in natural order and once, the first MAX_LOG_CONFLICTS pairs in natural order; [] when
    the log names none."""
    pairs = (tuple(sorted(match.groups(), key=_natural))
             for match in map(LOG_CONFLICT_RE.search, _log_lines(output_dir)) if match)
    return _first_in_order(pairs, MAX_LOG_CONFLICTS, key=_pair_key)


def orca_log_validate_error(output_dir):
    """Orca's own reason for refusing the settings before it slices (return code -51), from
    the first LOG_VALIDATE_RE line of its debug log, cut to MAX_WARNING_CHARS; None when the
    log holds none. For the detail and the log only."""
    match = next((m for m in map(LOG_VALIDATE_RE.search, _log_lines(output_dir)) if m), None)
    return _warning_text(match.group(1)) if match else None


def plate_warnings(output_dir):
    """The warnings of a sliced plate: result.json's (which the pinned Orca fills with one
    warning of the plate, a different one from run to run) and every one in the debug log,
    each once, both through _warning_text, sorted (_natural), the first MAX_PLATE_WARNINGS of
    that order."""
    found = {_warning_text(w) for w in _warnings(read_result_json(output_dir))}
    return _first_in_order(found | set(orca_log_warnings(output_dir, MAX_PLATE_WARNINGS)), MAX_PLATE_WARNINGS)


def slice_stl(stl_path, output_dir, timeout_s=DEFAULT_TIMEOUT_S, stop=None, on_progress=None):
    """Slice `stl_path` into `output_dir/<stem>.gcode.3mf` and return a SliceResult."""
    stl_path = Path(stl_path).resolve()
    output_dir = Path(output_dir).resolve()
    archive = output_dir / (stl_path.stem + ARCHIVE_SUFFIX)
    run = _run_orca(build_command(stl_path, output_dir), output_dir, archive, timeout_s, stop, on_progress,
                    inputs=(stl_path,))
    return settle(run, archive, output_dir)


def read_result_json(output_dir):
    """Orca's result.json in `output_dir` as a dict; {} when it is missing, unreadable or
    not a JSON object (Orca on macOS writes none)."""
    try:
        data = json.loads((Path(output_dir) / RESULT_JSON).read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def orca_return_code(output_dir, exit_code):
    """Orca's own return code: result.json's return_code, else the exit status read as a
    negative byte (exit 155 is -101), else None."""
    code = read_result_json(output_dir).get("return_code")
    if isinstance(code, int) and not isinstance(code, bool) and code != 0:
        return code
    if exit_code > 127:
        return exit_code - 256
    return None


def orca_error_string(output_dir):
    """Orca's own words for a failure, from result.json's error_string; "" when none."""
    text = read_result_json(output_dir).get("error_string")
    return text.strip() if isinstance(text, str) else ""


def process_supports_on(process_path):
    """Whether a process profile slices with supports: its enable_support is "1"."""
    try:
        with open(process_path, encoding="utf-8") as fh:
            return str(json.load(fh).get("enable_support", "0")) == "1"
    except (OSError, ValueError, AttributeError):
        return None


def slice_plate(model_3mf, profiles, output_dir, timeout_s=PLATE_SLICE_TIMEOUT_S, stop=None, on_progress=None,
                memory_ceiling_mb=None):
    """Slice a plate 3MF (plate_3mf.py) into `output_dir/plate.gcode.3mf` with the
    placement as written, Orca stopped at `memory_ceiling_mb` (limits.max_peak_mb() when
    None); return a SliceResult."""
    output_dir = Path(output_dir).resolve()
    archive = output_dir / PLATE_ARCHIVE
    run = _run_orca(build_plate_command(model_3mf, profiles, output_dir), output_dir, archive, timeout_s, stop,
                    on_progress, memory_ceiling_mb,
                    inputs=(model_3mf, profiles.printer, profiles.filament, profiles.process))
    return settle(run, archive, output_dir, process_supports_on(profiles.process), entries=PLATE_ENTRIES)


def _float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _unreadable(archive_path, problem):
    return SliceError(UNREADABLE_MESSAGE, f"{Path(archive_path).name}: {problem}", error_code="slice.unreadable_output")


def _warnings(result):
    """Orca's warnings from result.json's sliced_plates, whatever shape the file has: a
    shape this code does not expect gives no warnings, never a failure."""
    plates = result.get("sliced_plates")
    if not isinstance(plates, list):
        return []
    texts = (plate.get("warning_message") for plate in plates if isinstance(plate, dict))
    return [text.strip() for text in texts if isinstance(text, str) and text.strip()]


def read_summary(archive_path, output_dir):
    """Read print time, filament and layer count from the archive and result.json."""
    archive_path = Path(archive_path)
    try:
        zf = zipfile.ZipFile(archive_path)
    except _ZIP_READ_ERRORS as exc:
        # NotImplementedError among them: a damaged directory entry asking for a zip version
        # zipfile does not know. Damage, worth retrying, never a bug of the slice service's.
        raise SliceError(UNREADABLE_MESSAGE, f"{archive_path.name} is not a zip archive ({exc!r})",
                         error_code="slice.unreadable_output") from None
    with zf:
        names = zf.namelist()
        if GCODE_ENTRY not in names:
            raise SliceError(NO_GCODE_MESSAGE, "archive entries:\n" + "\n".join(names), error_code="slice.no_gcode")
        try:
            # A real plate's G-code runs to hundreds of megabytes; the header we
            # want is the first few lines, so decompress only that much of it.
            with zf.open(GCODE_ENTRY) as fh:
                gcode_head = fh.read(GCODE_HEAD_BYTES).decode("utf-8", errors="replace")
            info = zf.read(SLICE_INFO_ENTRY).decode("utf-8", errors="replace") if SLICE_INFO_ENTRY in names else ""
        except _ZIP_READ_ERRORS as exc:
            raise _unreadable(archive_path, repr(exc)) from None

    def meta(key):
        m = re.search(r'<metadata key="%s" value="([^"]*)"' % re.escape(key), info)
        return _float(m.group(1)) if m else None

    used_m = None
    m = re.search(r'<filament [^>]*used_m="([^"]*)"', info)
    if m:
        used_m = _float(m.group(1))
    layers = None
    m = re.search(r"^; total layer number: (\d+)", gcode_head, re.M)
    if m:
        layers = int(m.group(1))

    return {"print_time_s": meta("prediction"), "filament_g": meta("weight"),
            "filament_m": used_m, "layer_count": layers, "warnings": plate_warnings(output_dir)}


def verify_archive(archive, entries=()):
    """Read every entry once, checking each against its CRC-32, so a sliced file cut short
    or damaged anywhere is refused before it is delivered (slice.unreadable_output); and
    refuse one that lacks any of `entries`."""
    try:
        with zipfile.ZipFile(archive) as zf:
            names = set(zf.namelist())
            bad = zf.testzip()
    except _ZIP_READ_ERRORS as exc:
        raise _unreadable(archive, repr(exc)) from None
    missing = [entry for entry in entries if entry not in names]
    if missing:
        raise _unreadable(archive, f"the sliced file has no entry {', '.join(missing)}")
    if bad is not None:
        raise _unreadable(archive, f"entry {bad} fails its checksum")


def plate_object_names(archive):
    """The object names Orca sliced onto plate 1, from the archive's Metadata/plate_1.json.
    Raises SliceError (slice.unreadable_output) when that entry cannot be read or its
    bbox_objects is not a list of objects."""
    try:
        with zipfile.ZipFile(archive) as zf:
            plate = json.loads(zf.read(PLATE_JSON_ENTRY).decode("utf-8"))
    except (KeyError, ValueError, RecursionError, *_ZIP_READ_ERRORS) as exc:
        raise SliceError(UNREADABLE_MESSAGE, f"{PLATE_JSON_ENTRY}: {exc!r}"[:300],
                         error_code="slice.unreadable_output") from None
    objects = plate.get("bbox_objects") if isinstance(plate, dict) else None
    if not isinstance(objects, list) or not all(isinstance(obj, dict) for obj in objects):
        raise SliceError(UNREADABLE_MESSAGE, f"{PLATE_JSON_ENTRY}: bbox_objects is not a list of objects: "
                                             f"{objects!r}"[:300], error_code="slice.unreadable_output")
    return [str(obj.get("name") or "") for obj in objects]


def _binary_triangle_count(data):
    """Triangle count if `data` is a binary STL, else None.

    A binary STL is exactly an 84-byte header plus 50 bytes per triangle. The
    leading word is not a reliable test: binary files written by some tools
    begin with "solid" too, so only the length decides.
    """
    if len(data) < BINARY_HEADER_BYTES:
        return None
    count = struct.unpack("<I", data[80:84])[0]
    if len(data) != BINARY_HEADER_BYTES + BINARY_TRIANGLE_BYTES * count:
        return None
    return count


def stl_bounds(data):
    """Return (min_corner, max_corner, triangle_count) of a binary or ASCII STL."""
    count = _binary_triangle_count(data)
    vertices = []
    if count is not None:
        for i in range(count):
            start = BINARY_HEADER_BYTES + i * BINARY_TRIANGLE_BYTES
            rec = struct.unpack("<12fH", data[start: start + BINARY_TRIANGLE_BYTES])
            vertices.extend((rec[3:6], rec[6:9], rec[9:12]))
    else:
        text = data.decode("utf-8", errors="replace")
        for m in re.finditer(r"vertex\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)", text):
            vertices.append(tuple(float(v) for v in m.groups()))
        count = len(vertices) // 3
    if not vertices:
        raise ValueError("STL has no triangles")
    lo = tuple(min(v[i] for v in vertices) for i in range(3))
    hi = tuple(max(v[i] for v in vertices) for i in range(3))
    return lo, hi, count


def _load_profile(name):
    with open(PROFILE_DIR / name, encoding="utf-8") as fh:
        return json.load(fh)


def default_printer_profile():
    """The default printer profile (profiles/printer.json), the sample part's printer."""
    return _load_profile("printer.json")


def _bed_size(printer):
    corners = []
    for corner in printer.get("printable_area", []):
        x, y = corner.lower().split("x")
        corners.append((float(x), float(y)))
    if not corners:
        return {"x": None, "y": None}
    return {"x": max(c[0] for c in corners) - min(c[0] for c in corners),
            "y": max(c[1] for c in corners) - min(c[1] for c in corners)}


def part_info(stl_path=SAMPLE_STL):
    """Names and numbers for the sample part before slicing."""
    stl_path = Path(stl_path)
    lo, hi, count = stl_bounds(stl_path.read_bytes())
    printer = _load_profile("printer.json")
    filament = _load_profile("filament.json")
    process = _load_profile("process.json")
    return {
        "part": {"name": stl_path.stem, "file": stl_path.name,
                 "size_mm": {"x": round(hi[0] - lo[0], 3), "y": round(hi[1] - lo[1], 3), "z": round(hi[2] - lo[2], 3)},
                 "triangles": count},
        "printer": {"name": printer.get("name"), "bed_mm": _bed_size(printer),
                    "height_mm": _float(printer.get("printable_height"))},
        "filament": {"name": filament.get("name")},
        "process": {"name": process.get("name"), "layer_height_mm": _float(process.get("layer_height"))},
    }
