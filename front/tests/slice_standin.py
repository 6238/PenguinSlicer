"""The stand-in for the slice service: its HTTP interface as
contracts/slice-http-interface.md fixes it, served on the loopback address at a port the
system chooses, with every event in the order a test puts it.

Nothing happens by itself. A slice job moves only when the test calls `report`; the
15-second repeat of a quiet stream happens when the test calls `repeat`; a stream closes
early when the test calls `close_streams`. The stand-in records every request it receives
(`requests`) and announces each change on `changes`, so a test waits for a state by being
told, never by looking again after a pause.

Its own sentences (for the refusals the contract gives no example of) are the stand-in's,
not the slice service's; where the contract has an example, the answer is the example.
"""

import gzip
import json
import secrets
import socket
import struct
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, Response, request
from werkzeug.exceptions import HTTPException, NotFound

from front_fakes import Announcer, FakeClock, LoopbackServer

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"
TO_BE_BUILT = EXAMPLES / "to-be-built"
#: The flows of a nozzle (contracts/plate-configuration.md, `nozzle_flow`).
NOZZLE_FLOWS = ("standard", "high_flow")

#: The slice service's limits (contracts/plate-configuration.md, "Limits"): a part of at most
#: 7.5 MB of 1,048,576 bytes, a plate configuration of at most 1 MB.
MAX_PART_BYTES = 7_864_320
MAX_PLATE_CONFIGURATION_BYTES = 1_048_576
#: One slice job running and four waiting; the fifth is told busy.
PLACES = 5
#: How long a stopping slice service waits for its lines to be gathered, from its last line
#: `slice_service_stopped` (contracts/slice-http-interface.md, "Gathered before it exits").
GATHER_BOUND_S = 10
#: The service's words (contracts/error-report.md, "The service's words").
SERVICE_MESSAGE = "Something went wrong inside PenguinSlicer."
SERVICE_REMEDY = "Tell PenguinSlicer developers what you were doing when it happened."
FINAL_STATES = ("done", "failed", "cancelled")
ID_CHARACTERS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_")
INCH_MM = 25.4


def example(name):
    return json.loads((EXAMPLES / name).read_text())


def _is_id(value):
    return isinstance(value, str) and 1 <= len(value) <= 64 and set(value) <= ID_CHARACTERS


def _utc(moment, milliseconds=False):
    stamp = datetime.fromtimestamp(moment, timezone.utc)
    if milliseconds:
        return stamp.strftime("%Y-%m-%dT%H:%M:%S.") + f"{stamp.microsecond // 1000:03d}Z"
    return stamp.strftime("%Y-%m-%dT%H:%M:%SZ")


class Refusal(Exception):
    def __init__(self, status, report):
        super().__init__(report["code"])
        self.status = status
        self.report = report


def _report(code, message, remedy, detail, retryable=False, stage="checking", **extra):
    return dict({"code": code, "message": message, "where": {"stage": stage},
                 "remedy": remedy, "retryable": retryable, "detail": detail}, **extra)


def _service(code, own, evidence, retryable=False, stage="checking"):
    """A failure of the service: the service's words, and the slice service's own sentence
    first in the detail, then the evidence (contracts/error-report.md)."""
    return _report(code, SERVICE_MESSAGE, SERVICE_REMEDY, f"{own}\n{evidence}",
                   retryable=retryable, stage=stage)


def _unknown(job):
    # A failure of the service: answered to the front server only, which reaches a page with
    # codes of its own.
    return Refusal(404, _service("slice.unknown_job",
                                 "The slicer does not know this slice; it may have expired.",
                                 f"no slice job {job} for this user key", stage="fetching"))


@dataclass
class RecordedRequest:
    method: str
    path: str
    query: str
    headers: dict
    body: bytes

    @property
    def user_key(self):
        return self.headers.get("x-penguin-user-key")


@dataclass
class Job:
    job: str
    user_key: str
    plate_id: str
    submission_id: str
    progress: dict
    ended_at: str | None = None
    file: bytes | None = None
    summary: dict | None = None
    part_warnings: list = field(default_factory=list)
    #: What the open streams have been sent since they opened: ("report" | "repeat", report)
    #: or ("close", None).
    emissions: list = field(default_factory=list)
    streams: int = 0
    #: A test's fault for the sliced file: cut the connection after this many bytes.
    cut_after: int | None = None
    #: False: send the sliced file without a Content-Length, so only a count gives its size.
    send_length: bool = True

    @property
    def ended(self):
        return self.progress.get("state") in FINAL_STATES

    def entry(self):
        return {"job": self.job, "user_key": self.user_key, "plate_id": self.plate_id,
                "submission_id": self.submission_id, "progress": self.progress,
                "file_on_disk": self.file is not None and self.progress.get("state") == "done",
                "ended_at": self.ended_at}


class SliceStandIn:
    def __init__(self, clock=None):
        self.clock = clock or FakeClock()
        self.changes = Announcer()
        self.requests = []
        self.refusals = 0
        self.next_job_ids = []
        self.expected_s = 75
        #: True: a slice job with nothing ahead starts before its `202` is made, which then
        #: carries its latest report, `running`, as the real slice service's often does.
        self.starts_at_once = False
        self.log_capacity = 10_000
        self.log_page = 1_000
        self.settings_table = (EXAMPLES / "settings-table.json").read_bytes()
        # The wider catalog and profiles (contracts/slice-http-interface.md, "To be built: the
        # wider catalog and profiles"), answered from the examples under to-be-built/.
        self.settings_table_2 = (TO_BE_BUILT / "settings-table-2.json").read_bytes()
        #: True: a slice service of before the wider catalog, which offers none of its routes
        #: (`404 slice.bad_request`) and serves format 1 of the table whatever `format` says.
        self.before = False
        #: Aliases `GET /filament-values` answers `404 slice.unknown_filament`.
        self.unknown_filaments = set()
        #: How `POST /profiles/check` answers: "yes" (no problem), "refused" (the example's
        #: problems) or "unreachable" (the connection cut with no answer).
        self.profiles_check = "yes"
        self._lock = threading.RLock()
        self._stop_lock = threading.Lock()
        self._next_answers = []
        self._generation = 0
        self._reset_process()
        self.app = self._make_app()
        self._server = LoopbackServer(self.app)

    # The process.

    def _reset_process(self):
        self.process = "p" + secrets.token_hex(4)
        self.jobs = {}
        self.parts = {}
        self._log_lines = []
        self._log_count = 0
        self.stopping = False
        #: The stop's wait for its lines to be gathered (contracts/slice-http-interface.md,
        #: "Gathered before it exits"): waiting from `slice_service_stopped` until a
        #: `GET /log` whose `after` reaches the last line, or `GATHER_BOUND_S` on the clock.
        self.waiting_for_receipt = False
        #: The highest `after` the log was asked with (the receipt's figure).
        self.received = 0
        #: True once the process has exited and stopped listening.
        self.exited = False
        #: How the process ended: "receipt", "bound" or "second_stop".
        self.exit_reason = None
        self._wait_ended = threading.Event()

    def restart(self):
        """A restarted slice service process: it knows none of the earlier one's slice jobs,
        parts or log lines, and its log numbering begins again at 1."""
        with self._lock:
            self._wait_ended.set()
            self._reset_process()
            self._generation += 1
        self.clock.wake()
        self.changes.announce()

    # Asked to stop, as at a deploy.

    def ask_to_stop(self):
        """A stop, as Railway's at a deploy: the first makes the process stopping (new
        submissions answered `slice.stopping`); a second while it stops ends it at once,
        waiting for no receipt."""
        with self._lock:
            if self.exited:
                return
            if not self.stopping:
                self.stopping = True
                self.log_line("slice_service_stopping", stop=1, waiting_ended=[],
                              drained=False)
                return
            self.log_line("slice_service_stopping", stop=2)
            self.log_line("slice_service_stopped", how="second_stop", files_lost=[])
        self._exit("second_stop")

    def drained(self):
        """Its sliced files collected and nothing waiting or running: it writes its last
        line, `slice_service_stopped`, and waits for its lines to be gathered, at most
        `GATHER_BOUND_S` seconds on the clock."""
        with self._lock:
            assert self.stopping and not self.waiting_for_receipt and not self.exited
            self.log_line("slice_service_stopped", how="drained", files_lost=[])
            self.waiting_for_receipt = True
            ended = self._wait_ended
        threading.Thread(target=self._wait_for_receipt, args=(ended,), daemon=True,
                         name="standin-receipt").start()

    def _wait_for_receipt(self, ended):
        if self.clock.sleep(GATHER_BOUND_S, ended):
            return
        with self._lock:
            if ended.is_set():
                return
            self.log_line("slice_service_lines_not_gathered", last_line=self._log_count,
                          received=self.received)
        self._exit("bound")

    def _exit(self, reason):
        """The process exits: it stops listening, so every connection is refused."""
        with self._lock:
            if self._wait_ended.is_set() and self.exit_reason is not None:
                return
            self.exit_reason = reason
            self.waiting_for_receipt = False
            self._wait_ended.set()
        self.clock.wake()
        self.stop()
        with self._lock:
            self.exited = True
        self.changes.announce()

    def start(self):
        return self._server.start()

    @property
    def url(self):
        return self._server.url

    def stop(self):
        with self._lock:
            self._generation += 1
            # A stop's wait for its receipt ends with the server (no thread left asleep).
            self._wait_ended.set()
        self.clock.wake()
        self.changes.announce()
        with self._stop_lock:
            self._server.stop()

    def unreachable(self):
        """Stop listening: every connection is refused until `reachable`."""
        self.stop()

    def reachable(self):
        self.start()

    # The test's controls.

    def answer_next(self, method, path, status, body):
        """The next request of `method` and `path` is answered so, once."""
        with self._lock:
            self._next_answers.append((method, path, status, body))

    def add_job(self, job, user_key, plate_id, submission_id, progress, *, file=None,
                summary=None, ended_at=None):
        with self._lock:
            self.jobs[job] = Job(job, user_key, plate_id, submission_id, dict(progress),
                                 ended_at=ended_at, file=file,
                                 summary=summary if summary is not None
                                 else example("sliced-file.json"))
        self.changes.announce()
        return self.jobs[job]

    def report(self, job, progress):
        """The slice job's next progress report, sent to every open stream; a final one
        notes when the slice job ended and closes the streams."""
        with self._lock:
            record = self.jobs[job]
            record.progress = dict(progress)
            if record.ended and record.ended_at is None:
                record.ended_at = _utc(self.clock.now())
            record.emissions.append(("report", record.progress))
        self.changes.announce()

    def repeat(self, job):
        """The 15-second repeat of a quiet stream of a slice service of phase 2: the latest
        report, sent again."""
        with self._lock:
            record = self.jobs[job]
            record.emissions.append(("repeat", record.progress))
        self.changes.announce()

    def keep_alive(self, job):
        """The 15-second comment line of a quiet stream, from phase 3 (`: keep-alive`)."""
        with self._lock:
            self.jobs[job].emissions.append(("keep_alive", None))
        self.changes.announce()

    def close_streams(self, job):
        """Close every open stream of the slice job before its final report."""
        with self._lock:
            self.jobs[job].emissions.append(("close", None))
        self.changes.announce()

    def cut_file(self, job, after):
        with self._lock:
            self.jobs[job].cut_after = after

    def open_streams(self, job):
        with self._lock:
            return self.jobs[job].streams

    def cancels(self):
        return [r.path.split("/")[2] for r in self.requests
                if r.method == "DELETE" and r.path.count("/") == 2]

    def log_line(self, event, **fields):
        with self._lock:
            self._log_count += 1
            line = {"n": self._log_count,
                    "time": fields.pop("time", None) or _utc(self.clock.now(), True),
                    "component": "slice", "event": event, **fields}
            self._log_lines.append(line)
            del self._log_lines[:-self.log_capacity]
        self.changes.announce()
        return line

    # The application.

    def _make_app(self):
        app = Flask("slice_standin", static_folder=None)
        app.url_map.strict_slashes = False
        standin = self

        @app.before_request
        def record():
            body = request.get_data(cache=True) if request.content_length is None or \
                request.content_length <= MAX_PLATE_CONFIGURATION_BYTES * 8 else b""
            with standin._lock:
                standin.requests.append(RecordedRequest(
                    request.method, request.path, request.query_string.decode(),
                    {k.lower(): v for k, v in request.headers.items()}, body))
                for n, (method, path, status, answer) in enumerate(standin._next_answers):
                    if method == request.method and path == request.path:
                        del standin._next_answers[n]
                        standin.changes.announce()
                        return Response(json.dumps(answer), status,
                                        mimetype="application/json")
            standin.changes.announce()
            return None

        @app.after_request
        def no_store(response):
            response.headers["Cache-Control"] = "no-store"
            return response

        @app.errorhandler(Refusal)
        def refused(refusal):
            return Response(json.dumps(refusal.report), refusal.status,
                            mimetype="application/json")

        @app.errorhandler(HTTPException)
        def not_offered(exc):
            what = "a path the interface does not offer" if exc.code == 404 \
                else "a method this path does not take"
            return Response(json.dumps(_service(
                "slice.bad_request", "The slicer was sent a request it does not take.",
                f"{request.method} {request.path}: {what}")), exc.code,
                mimetype="application/json")

        def user_key():
            key = request.headers.get("X-Penguin-User-Key", "")
            if not key:
                # As contracts/examples/slice-http/no-user-key.json holds it.
                raise Refusal(400, _service(
                    "slice.no_user_key", "The slicer was not told whose request this is.",
                    f"{request.method} {request.path} without X-Penguin-User-Key"))
            return key

        def own_job(job):
            key = user_key()
            with standin._lock:
                record = standin.jobs.get(job)
                if record is None:
                    raise _unknown(job)
                if record.user_key != key:
                    standin.refusals += 1
                    raise _unknown(job)
                return record

        app.add_url_rule("/parts", "parts", lambda: standin._upload(user_key()),
                         methods=["POST"])
        app.add_url_rule("/slices", "submit", lambda: standin._submit(user_key()),
                         methods=["POST"])
        app.add_url_rule("/slices", "list", standin._list, methods=["GET"])
        app.add_url_rule("/slices/<job>", "latest", lambda job: own_job(job).progress,
                         methods=["GET"])
        app.add_url_rule("/slices/<job>", "cancel",
                         lambda job: standin._cancel(own_job(job)), methods=["DELETE"])
        app.add_url_rule("/slices/<job>/events", "events",
                         lambda job: standin._events(own_job(job)), methods=["GET"])
        app.add_url_rule("/slices/<job>/file", "file",
                         lambda job: standin._file(own_job(job)), methods=["GET"])
        app.add_url_rule("/slices/<job>/summary", "summary",
                         lambda job: standin._summary(own_job(job)), methods=["GET"])
        app.add_url_rule("/slices/<job>/file", "delete_file",
                         lambda job: standin._delete_file(own_job(job)), methods=["DELETE"])
        app.add_url_rule("/settings-table", "settings_table", standin._settings_table,
                         methods=["GET"])
        app.add_url_rule("/log", "log", standin._log, methods=["GET"])
        app.add_url_rule("/catalog/entries", "catalog_entries", standin._catalog_entries,
                         methods=["POST"])
        app.add_url_rule("/catalog/offered", "catalog_offered", standin._catalog_offered,
                         methods=["GET"])
        app.add_url_rule("/filament-values", "filament_values", standin._filament_values,
                         methods=["GET"])
        app.add_url_rule("/profiles/check", "profiles_check", standin._profiles_check,
                         methods=["POST"])
        return app

    # Parts.

    def _upload(self, key):
        units = request.args.get("units")
        if units not in ("mm", "in"):
            # A failure of the service: the page always sends the units.
            raise Refusal(400, _service(
                "slice.bad_units", "The slicer was not told the part's units.",
                f"units {units!r}"))
        length = request.content_length
        if length is None:
            raise Refusal(400, _service(
                "slice.bad_request", "The slicer was sent a part without its size.",
                "upload without Content-Length"))
        if length > MAX_PART_BYTES:
            raise Refusal(413, example("error-report-part-over-size.json")
                          | {"detail": f"upload Content-Length {length:,} bytes, "
                                       f"cap {MAX_PART_BYTES:,}"})
        body = request.get_data()
        record = _measure(body, units)
        with self._lock:
            self.parts.setdefault(key, {})[(record["sha256"], units)] = record
        return record, 201

    # Slice jobs.

    def _submit(self, key):
        # The real slice service reads the body as JSON first, in this order: a multipart
        # form (whatever its size, 400), then a body over the cap (413), then one that is not
        # JSON (400, nesting too deep for the parser included), each refused before the
        # repeat and the stopping answer (slice/src/penguin_slice/web.py, `submit`).
        if request.mimetype.startswith("multipart/"):
            raise _bad_plate("a multipart form, not a JSON body")
        length = request.content_length or 0
        if length > MAX_PLATE_CONFIGURATION_BYTES:
            own = example("error-report-plate-configuration-over-size.json")
            raise Refusal(413, own | {"detail": own["detail"].split("\n", 1)[0] + "\n"
                                      f"plate configuration Content-Length {length:,} bytes, "
                                      f"cap {MAX_PLATE_CONFIGURATION_BYTES:,}"})
        body = request.get_data()
        try:
            json.loads(body)
        except (ValueError, RecursionError) as exc:
            raise _bad_plate(f"not JSON: {exc}") from None
        with self._lock:
            # A remembered submission is answered before any check, and the stopping answer
            # comes before the plate's form is read, as the real slice service does.
            submission_id = _submission_id(body)
            for record in self.jobs.values():
                if record.user_key == key and record.submission_id == submission_id:
                    return self._accepted(record), 202
            if self.stopping:
                raise Refusal(503, example("slice-http/stopping.json"))
        plate = _plate_configuration(body)
        with self._lock:
            held = self.parts.get(key, {})
            # Only the parts an instance names are read (the plate configuration's contract).
            named = {i.get("ref") for i in plate.get("instances") or [] if isinstance(i, dict)}
            missing = [{"key": k, "sha256": p["sha256"], "units": p["units"]}
                       for k, p in plate["parts"].items()
                       if k in named and (p.get("sha256"), p.get("units")) not in held]
            if missing:
                raise Refusal(422, _parts_missing(missing))
            live = [r for r in self.jobs.values() if not r.ended]
            replaced = [r for r in live if r.user_key == key and r.plate_id == plate["plate_id"]]
            if len(live) - len(replaced) >= PLACES:
                raise Refusal(503, _report(
                    "slice.busy", "The slicer is busy with other plates.",
                    "Slice again in a few minutes.", "one slice running and four waiting",
                    retryable=True, stage="queued"))
            for record in replaced:
                record.progress = dict(record.progress, state="cancelled",
                                       sequence=record.progress.get("sequence", 0) + 1,
                                       cancel_reason="replaced")
                record.ended_at = _utc(self.clock.now())
                record.emissions.append(("report", record.progress))
            job = self.next_job_ids.pop(0) if self.next_job_ids else "j" + secrets.token_hex(8)
            ahead = len(live) - len(replaced)
            record = Job(job, key, plate["plate_id"], plate["submission_id"], {
                "job": job, "state": "queued", "stage": "queued",
                "stage_label": "Waiting for the slicer", "elapsed_s": 0,
                "expected_s": self.expected_s, "sequence": 1, "ahead": ahead})
            if self.starts_at_once and ahead == 0:
                # Nothing ahead: the slice starts before the answer is made, and the answer
                # carries the latest report, as the real slice service's does.
                record.progress = {"job": job, "state": "running", "stage": "building_plate",
                                   "stage_label": "Building the plate", "elapsed_s": 0.012,
                                   "expected_s": self.expected_s, "sequence": 2}
            self.jobs[job] = record
        self.changes.announce()
        return self._accepted(record), 202

    @staticmethod
    def _accepted(record):
        return {"job": record.job, "plate_id": record.plate_id,
                "submission_id": record.submission_id, "progress": record.progress,
                "part_warnings": record.part_warnings}

    def _list(self):
        with self._lock:
            return {"slices": [record.entry() for record in self.jobs.values()]}

    def _cancel(self, record):
        with self._lock:
            if record.ended:
                return {"job": record.job, "cancel": "finished", "progress": record.progress}
            record.progress = dict(record.progress, state="cancelled",
                                   sequence=record.progress.get("sequence", 0) + 1,
                                   cancel_reason="requested")
            record.ended_at = _utc(self.clock.now())
            record.emissions.append(("report", record.progress))
        self.changes.announce()
        return {"job": record.job, "cancel": "cancelled", "progress": record.progress}

    def _events(self, record):
        with self._lock:
            start = len(record.emissions)
            first = record.progress
            generation = self._generation
            record.streams += 1
        self.changes.announce()

        def event(report):
            return f"id: {report['sequence']}\nevent: progress\ndata: {json.dumps(report)}\n\n"

        def stream():
            try:
                yield event(first)
                if first.get("state") in FINAL_STATES:
                    return
                seen = start
                while True:
                    with self.changes._cond:
                        self.changes._cond.wait_for(
                            lambda: len(record.emissions) > seen
                            or self._generation != generation)
                        if self._generation != generation:
                            return
                        kind, report = record.emissions[seen]
                        seen += 1
                    if kind == "close":
                        return
                    if kind == "keep_alive":
                        yield ": keep-alive\n\n"
                        continue
                    yield event(report)
                    if kind == "report" and report.get("state") in FINAL_STATES:
                        return
            finally:
                with self._lock:
                    record.streams -= 1
                self.changes.announce()

        return Response(stream(), 200, mimetype="text/event-stream")

    # The sliced file.

    def _not_ready(self, record):
        state = record.progress.get("state")
        if state == "failed":
            raise Refusal(409, record.progress.get("error") or _report(
                "slice.orca_failed", "The slice failed.", "Slice again.", "failed"))
        if state == "cancelled":
            raise Refusal(409, _service("slice.cancelled", "This slice was stopped.",
                                        "cancelled"))
        if state != "done":
            raise Refusal(409, _service("slice.not_ready", "This slice has not finished.",
                                        f"state {state}"))
        if record.file is None:
            raise Refusal(410, _service("slice.file_gone", "This sliced file is gone.",
                                        "deleted"))

    def _file(self, record):
        self._not_ready(record)
        body, cut = record.file, record.cut_after

        def pieces():
            if cut is None:
                yield body
                return
            yield body[:cut]
            raise ConnectionAbortedError("the stand-in cut the sliced file on purpose")

        headers = {"Content-Disposition": f'attachment; filename="{record.summary["file"]}"'}
        if record.send_length:
            headers["Content-Length"] = str(len(body))
        return Response(pieces(), 200, headers=headers, mimetype="application/octet-stream")

    def _summary(self, record):
        self._not_ready(record)
        return Response(json.dumps(record.summary), 200, mimetype="application/json")

    def _delete_file(self, record):
        state = record.progress.get("state")
        if state not in FINAL_STATES:
            raise Refusal(409, _service("slice.not_ready", "This slice has not finished.",
                                        f"state {state}"))
        with self._lock:
            record.file = None
        self.changes.announce()
        return {"job": record.job, "file": "deleted"}

    # The table of settings and the log.

    def _settings_table(self):
        # A slice service of before reads no `format` and serves format 1 whatever it says.
        wanted = None if self.before else request.args.get("format")
        if wanted not in (None, "1", "2"):
            raise Refusal(400, _service(
                "slice.bad_request", "The slicer was asked for a table of settings in a "
                "format it does not have.", f"GET /settings-table with format {wanted[:40]!r}"))
        return _compressed(self.settings_table_2 if wanted == "2" else self.settings_table)

    # The wider catalog and profiles: each a route a slice service of before does not offer.

    def _offered(self):
        if self.before:
            raise NotFound()

    def _catalog_entries(self):
        self._offered()
        body = _json_object(request.get_data())
        if body is None or not isinstance(body.get("printers"), list) \
                or not isinstance(body.get("filaments"), list):
            raise Refusal(400, _service(
                "slice.bad_request", "The slicer was asked for catalog entries in a form it "
                "does not read.", "POST /catalog/entries without printers and filaments"))
        return _compressed((TO_BE_BUILT / "slice-http" / "catalog-entries.json").read_bytes())

    def _catalog_offered(self):
        self._offered()
        return _compressed((TO_BE_BUILT / "slice-http" / "catalog-offered.json").read_bytes())

    def _filament_values(self):
        self._offered()
        asked = {name: request.args.get(name) for name in ("alias", "printer", "nozzle_flow")}
        if not all(asked.values()) or asked["nozzle_flow"] not in NOZZLE_FLOWS:
            raise Refusal(400, _service(
                "slice.bad_request", "The slicer was asked for a filament's values without "
                "the filament, the printer or the nozzle.", f"GET /filament-values with {asked}"))
        if asked["alias"] in self.unknown_filaments:
            raise Refusal(404, example("to-be-built/slice-http/unknown-filament.json"))
        return _compressed((TO_BE_BUILT / "slice-http" / "filament-values.json").read_bytes())

    def _profiles_check(self):
        self._offered()
        if self.profiles_check == "unreachable":
            # The connection cut before any answer, as a slice service that went away: the
            # caller's transport fails (its `SliceUnreachable`). The response made after the
            # cut is never sent.
            request.environ["werkzeug.socket"].shutdown(socket.SHUT_RDWR)
            return Response(b"", 200)
        body = _json_object(request.get_data())
        if body is None or not isinstance(body.get("printers"), list) \
                or not isinstance(body.get("profiles"), list):
            raise Refusal(400, _service(
                "slice.bad_request", "The slicer was asked to check profiles in a form it "
                "does not read.", "POST /profiles/check without printers and profiles"))
        if self.profiles_check == "refused":
            return _compressed((TO_BE_BUILT / "slice-http" / "profiles-check.json")
                               .read_bytes())
        return Response(json.dumps({"problems": []}), 200, mimetype="application/json")

    def _log(self):
        # As the slice service's route: left out it is 0; any run of ASCII digits is taken,
        # leading zeros dropped, and one of more than 18 digits is past every line.
        after = request.args.get("after", "0")
        if not after.isascii() or not after.isdigit():
            raise Refusal(400, _service(
                "slice.bad_request",
                "The slicer was asked for its log after a line that is not a whole number.",
                f"GET /log with after {after[:40]!r}"))
        digits = after.lstrip("0") or "0"
        after = int(digits) if len(digits) <= 18 else 10 ** 18 - 1
        with self._lock:
            self.received = max(self.received, after)
            lines = [line for line in self._log_lines if line["n"] > after]
            oldest = self._log_lines[0]["n"] if self._log_lines else self._log_count + 1
            dropped = max(0, oldest - after - 1)
            page = lines[:self.log_page]
            answer = {"process": self.process, "lines": page, "dropped": dropped,
                      "more": len(lines) > len(page), "stopping": self.stopping}
            receipt = self.waiting_for_receipt and after >= self._log_count
        response = Response(json.dumps(answer), 200, mimetype="application/json")
        if receipt:
            # The receipt: every line it wrote is held by the front server. It exits as soon
            # as this answer has been written.
            response.call_on_close(lambda: threading.Thread(
                target=self._exit, args=("receipt",), daemon=True,
                name="standin-exit").start())
        self.changes.announce()
        return response


def _compressed(body):
    """`body`, JSON bytes, as the slice service answers its tables: compressed when the request
    accepts it."""
    if "gzip" in request.headers.get("Accept-Encoding", ""):
        return Response(gzip.compress(body), 200, headers={"Content-Encoding": "gzip"},
                        mimetype="application/json")
    return Response(body, 200, mimetype="application/json")


def _json_object(raw):
    """The JSON object the bytes `raw` hold, or None."""
    try:
        value = json.loads(raw)
    except (ValueError, RecursionError):
        return None
    return value if isinstance(value, dict) else None


def _measure(body, units):
    """The part's record, measured as the slice service measures a binary STL; a body that
    is not one is refused as unreadable."""
    import hashlib

    count = struct.unpack_from("<I", body, 80)[0] if len(body) >= 84 else -1
    if count < 1 or len(body) != 84 + 50 * count:
        raise Refusal(422, _report("slice.part_unreadable", "This part could not be read.",
                                   "Export the part again as a binary STL and add it again.",
                                   f"{len(body)} bytes"))
    scale = INCH_MM if units == "in" else 1.0
    low, high, volume = [float("inf")] * 3, [float("-inf")] * 3, 0.0
    for n in range(count):
        values = struct.unpack_from("<12f", body, 84 + 50 * n)
        a, b, c = values[3:6], values[6:9], values[9:12]
        for vertex in (a, b, c):
            for axis in range(3):
                low[axis] = min(low[axis], vertex[axis])
                high[axis] = max(high[axis], vertex[axis])
        volume += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                   + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6
    return {"sha256": hashlib.sha256(body).hexdigest(), "units": units,
            "measurements": {"triangles": count,
                             "size_mm": [round((high[i] - low[i]) * scale, 3) for i in range(3)],
                             "volume_mm3": round(abs(volume) * scale ** 3, 3)},
            "warnings": []}


def _bad_plate(why):
    return Refusal(400, _service(
        "slice.bad_plate_configuration", "This plate configuration could not be read.", why))


def _plate_configuration(body):
    refused = _bad_plate

    try:
        plate = json.loads(body)
    except ValueError as exc:
        raise refused(f"not JSON: {exc}") from None
    if not isinstance(plate, dict):
        raise refused("not a JSON object")
    for name in ("plate_id", "submission_id"):
        if not _is_id(plate.get(name)):
            raise refused(f"{name} missing or of a bad form")
    if not isinstance(plate.get("parts"), dict):
        raise refused("parts is not an object")
    return plate


def _submission_id(body):
    """The `submission_id` of a body, when it is a JSON object holding one as text; else None."""
    try:
        plate = json.loads(body)
    except ValueError:
        return None
    value = plate.get("submission_id") if isinstance(plate, dict) else None
    return value if isinstance(value, str) else None


def _parts_missing(missing):
    report = example("error-report-parts-missing.json")
    report["message"] = "One of this plate's parts must be sent again." if len(missing) == 1 \
        else f"{len(missing)} of this plate's parts must be sent again."
    report["where"]["missing_parts"] = missing
    report["detail"] = "missing from the part store: " + ", ".join(
        f"{m['sha256']} ({m['units']})" for m in missing)
    return report
