"""The start-up slice (slice/README-details.md, "The start-up slice"): before a slice service
process answers its health check as healthy, it slices one small built-in plate the way a
slice job is sliced, so that a release whose slice service cannot slice never becomes healthy
and the host keeps the previous release.

On Thu 2026-12-17 a release whose slice service started, answered its health check and passed
the deploy check crashed on the first real slice: in the slice container Orca runs as its own
user, and could not reach files the new code had put under /tmp. Nothing before the first
user's slice had sliced anything.

The plate is the smallest that still exercises what a slice job does: the sample part
(slicer.SAMPLE_STL), one instance, on the built-in default's printer type and nozzle (the
H2S's 0.6 mm High Flow nozzle), with the built-in default's first filament (Generic PETG) and
the Orca print settings its Layers (Medium) choose there, the profiles assembled from the
profile catalog as a plate configuration's are, and no changes. It goes through a slice job's
own code: uploaded into a part store and read as a plate configuration
(service.upload_part, service.read_plate_configuration), held in a slice job's own folder of
the work folder (service.make_scratch) and sliced by the pool's worker (web.slice_worker), so
Orca is run as it is run for a job, as its own user in the slice container, with every file it
reads in the job's scratch folder. Its time is bounded at START_SLICE_TIME_LIMIT_S.

It runs on one of the pool's places for an Orca (jobs.JobPool.run_beside), so it never runs
beside a user's slice more Orcas than the limit allows, and it is no slice job: no listing, no
progress stream, nothing left in the work folder once it ends (its two folders are removed
whatever happened; a process killed outright leaves them to the next process's
clean_stale_scratch, as any slice job's folder), nothing in the sliced-files store. The pool's
stop and shutdown stop it (its `stop_signal`), and serve's stop then waits for Orca to go as
for a slice job.

Its health answers (contracts/slice-http-interface.md, "GET /health"): 200 `{"version": ...}`
once it has succeeded (or at once when it is off, PENGUIN_SLICE_START_SLICE 0); before, 503
`{"version", "state": "starting", "reason"}`; after a failure, 503 with `state` "failed" and
the reason naming the error code and Orca's words, for as long as the process lives; after a
stop, 503 with `state` "stopped". Its lines: `slice_service_start_slice` (`outcome` "ok" with
its figures, or "stopped"; none when it is off) and, at a failure, the one line `slice_service_start_failed`
with `what` "start_slice", the error code and Orca's reason, which the Sentry sender sends as
the failure at start.
"""
import json
import shutil
import threading
import time

from . import web
from .errors import error_report, report_for_code
from .part_store import PartStore
from .service import make_scratch, read_plate_configuration, upload_part
from .slicer import SAMPLE_STL, SCRATCH_UNWRITABLE_MESSAGE, SliceCancelled, Stop

# The longest the start-up slice may take (*proposed*): the sample part slices in about a
# second with the pinned Orca; the bound only ends a hang, well inside the host's time for a
# new slice service to become healthy (deploy/settings.toml, health_timeout_s).
START_SLICE_TIME_LIMIT_S = 60
USER_KEY = "start-slice"                     # the part store's key for the sample part; no user's
PLATE_ID = SUBMISSION_ID = "start-slice"
STORE_LABEL, JOB_LABEL = "start-parts-", "start-"      # make_scratch's labels of its two folders
STORE_BYTES = 64 * 1024 * 1024
# The plate: the built-in default's printer type and nozzle, its first filament (PETG, the
# catalog filament Generic PETG) and the Orca print settings its Layers (Medium) choose there,
# as stage 1 works them out (container/smoke_slice.py slices the same plate).
PLATE = {"printer": "Bambu Lab H2S 0.6 nozzle", "nozzle_flow": "high_flow", "filament": "Generic PETG @BBL H2S",
         "process": "0.24mm Balanced Quality @BBL H2S 0.6 nozzle"}
REASON_CHARS = 500                           # the health answer's reason, at most
LINE_TEXT_CHARS = 2000                       # the failure line's reason and detail, at most
STARTING_REASON = "the start-up slice has not ended yet"
FAILED_REASON = "the start-up slice failed with {code}: {reason}"
STOPPED_REASON = "the slice service was asked to stop before its start-up slice ended"
MONOTONIC = time.monotonic


def plate_configuration(sha256):
    """The built-in plate as a plate configuration naming the sample part by its hash."""
    return {"plate_id": PLATE_ID, "submission_id": SUBMISSION_ID,
            "parts": {"sample": {"name": "Sample", "sha256": sha256, "units": "mm"}},
            "instances": [{"ref": "sample", "orientation": "+z", "angle": 0, "x": 150.0, "y": 150.0}], **PLATE}


def _flat(text, most):
    """`text` on one line, its lines joined by " | ", cut at `most` characters."""
    return " | ".join(line.strip() for line in str(text).splitlines() if line.strip())[:most]


class _Context:
    """What the pool's worker is given (as jobs.JobContext): the stop, and a progress that goes
    only to `on_progress` (a test's), since the start-up slice sends no report."""

    def __init__(self, stop, on_progress):
        self.stop = stop
        self.progress = on_progress or (lambda stage, fraction=None, message=None: None)


class StartSlice:
    """The start-up slice of one slice service process, and the health answer it decides.
    `pending` False: no start-up slice (made outside serve, or the setting off), healthy at once."""

    def __init__(self, version=None, pending=True):
        self.version = version
        self.pending = pending
        self.stop_signal = Stop()
        self._lock = threading.Lock()
        if pending:
            self._answer = self._not_healthy("starting", STARTING_REASON)
        else:
            self._answer = (200, json.dumps({"version": version}))

    def health(self):
        """(status, JSON body) of GET /health: read without a lock, so it answers at once."""
        return self._answer

    def _not_healthy(self, state, reason):
        return 503, json.dumps({"version": self.version, "state": state, "reason": reason})

    def _failed(self, code, reason):
        self._answer = self._not_healthy("failed", FAILED_REASON.format(code=code, reason=_flat(reason, REASON_CHARS)))

    def run(self, work_dir, log, on_progress=None, environ=None):
        """Slice the built-in plate in the work folder `work_dir`, writing its line through `log`:
        "ok" (healthy from then on), "failed" or "stopped" (not healthy for good)."""
        began = MONOTONIC()
        folders = []
        try:
            outcome = self._slice(work_dir, folders, on_progress, environ)
        except SliceCancelled:
            outcome = None
        except Exception as exc:                 # noqa: BLE001 - every failure is the start-up slice's
            outcome = exc
        finally:
            for folder in folders:
                shutil.rmtree(folder, ignore_errors=True)
        seconds = round(MONOTONIC() - began, 3)
        if outcome is None:
            self._answer = self._not_healthy("stopped", STOPPED_REASON)
            log({"event": "slice_service_start_slice", "outcome": "stopped", "start_slice_s": seconds})
            return "stopped"
        if isinstance(outcome, BaseException):
            self._fail(outcome, log, seconds)
            return "failed"
        self._answer = (200, json.dumps({"version": self.version}))
        log({"event": "slice_service_start_slice", "outcome": "ok", "start_slice_s": seconds,
             **{key: outcome.get(key) for key in ("orca_wall_s", "orca_cpu_s", "peak_rss_kb", "sliced_bytes")}})
        return "ok"

    def _slice(self, work_dir, folders, on_progress, environ):
        """The slice job's own steps for the built-in plate; the worker's result. Raises what a
        slice job's steps raise; an OSError of the folders is the scratch folder's failure."""
        if self.stop_signal.is_set():
            raise SliceCancelled("asked to stop before the start-up slice began")
        try:
            store_dir = make_scratch(work_dir, STORE_LABEL)
            folders.append(store_dir)
            store = PartStore(store_dir, STORE_BYTES)
            record = upload_part(store, USER_KEY, "mm", SAMPLE_STL.read_bytes())[0]
            configuration = read_plate_configuration(plate_configuration(record["sha256"]),
                                                     lambda sha256, units: store.get(USER_KEY, sha256, units),
                                                     environ=environ)
            job_dir = make_scratch(work_dir, JOB_LABEL)
            folders.append(job_dir)
            entries = list(configuration.stored.values())
            held = store.hold(entries, job_dir / web.JOB_PARTS)
            for part in configuration.parts.values():
                part.stl_path = held[(part.sha256, part.units)]
            configuration.work_dir = job_dir
            configuration.time_limit_s = START_SLICE_TIME_LIMIT_S
        except OSError as exc:
            raise _ScratchUnwritable(exc) from None
        return web.slice_worker(PLATE_ID, configuration, _Context(self.stop_signal, on_progress))

    def _fail(self, exc, log, seconds):
        if isinstance(exc, _ScratchUnwritable):
            report = report_for_code("slice.scratch_unwritable", SCRATCH_UNWRITABLE_MESSAGE, exc.text)
        else:
            report = error_report(exc)
        reason = getattr(exc, "reason", "") or report["detail"]
        self._failed(report["code"], reason)
        line = {"event": "slice_service_start_failed", "what": "start_slice", "error_code": report["code"],
                "error_detail": str(report["detail"])[-LINE_TEXT_CHARS:], "orca_reason": str(reason)[-LINE_TEXT_CHARS:],
                "start_slice_s": seconds}
        for key in ("exit_code", "signal"):
            if getattr(exc, key, None) is not None:
                line[key] = getattr(exc, key)
        log(line)


class _ScratchUnwritable(Exception):
    def __init__(self, exc):
        super().__init__(str(exc))
        self.text = f"{type(exc).__name__}: {exc}"
