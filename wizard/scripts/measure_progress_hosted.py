"""Whether progress reaches the page unheld when hosted (wizard/README-details.md, "How the trials and
measurements are run"; the guide's "Whether progress reaches the page unheld when hosted"). A
measurement run by hand against the hosted address, never by a suite.

It signs in as the page does, with the browser's sign-in cookie, uploads one small part, submits a
plate of one instance of it with the current group's first profile, and then follows that slice
job two ways at once, as the page can: by its progress stream (`GET /api/slices/<slice>/events`)
and by asking (`GET /api/slices/<slice>`) every `--poll-s` seconds. Asking is one short request
each time, which no host holds back; so a report that asking sees well before the stream brings it
was held on the way. It prints, for each report, when each way first saw it (seconds from the
submission, on this machine's own steady clock, so no two clocks are compared), and a verdict:

    unheld   the stream brought every report no later than `--held-after-s` after asking saw it
    held     some report came by the stream later than that, or never came by it

and exits 0 for unheld, 1 for held, 2 when the run could not be made. A slice of one small part is
quick: if the slice service reports few stages, run it again with `--part` naming a larger part.

The cookie is the value of the browser's `__Host-penguinslicer` cookie after signing in at the hosted
address (Chrome: the developer tools' Application tab, Cookies). It is a secret: it is read from the
environment variable PENGUINSLICER_COOKIE and never printed or written anywhere.

    PENGUINSLICER_COOKIE=… python3 wizard/scripts/measure_progress_hosted.py \\
        --base https://penguinslicer.popcornpenguins.com

Standard library only.
"""
import argparse
import http.client
import json
import os
import sys
import threading
import time
import urllib.parse
import uuid
from pathlib import Path

COOKIE_VARIABLE = "PENGUINSLICER_COOKIE"
FINAL = {"done", "failed", "cancelled"}
PART = Path(__file__).resolve().parents[2] / "contracts" / "examples" / "parts" / "spacer.stl"
PAGE_VERSION = "measure-progress-hosted"


class Front:
    """The front server at `base`, asked as the page asks: its cookie, its version, its group and,
    on a changing request, the wizard's mark."""

    def __init__(self, base, cookie, timeout_s):
        parts = urllib.parse.urlsplit(base)
        self.https = parts.scheme == "https"
        self.host = parts.netloc
        self.cookie = cookie
        # The front server names its cookie `__Host-penguinslicer` when hosted (https), and
        # `penguinslicer` on one machine (contracts/wizard-front-server.md, "Signed in").
        self.cookie_name = "__Host-penguinslicer" if self.https else "penguinslicer"
        self.timeout_s = timeout_s
        self.group = None

    def connection(self, timeout_s=None):
        kind = http.client.HTTPSConnection if self.https else http.client.HTTPConnection
        return kind(self.host, timeout=timeout_s or self.timeout_s)

    def headers(self, method, extra=None):
        headers = {"Cookie": f"{self.cookie_name}={self.cookie}",
                   "X-PenguinSlicer-Page": PAGE_VERSION}
        if self.group:
            headers["X-PenguinSlicer-Group"] = self.group
        if method != "GET":
            headers["X-PenguinSlicer-Wizard"] = "1"
        headers.update(extra or {})
        return headers

    def ask(self, method, path, body=None, content_type=None):
        """(status, the answer's JSON or None)."""
        connection = self.connection()
        try:
            extra = {"Content-Type": content_type} if content_type else {}
            connection.request(method, path, body=body, headers=self.headers(method, extra))
            answer = connection.getresponse()
            raw = answer.read()
            try:
                return answer.status, json.loads(raw) if raw else None
            except ValueError:
                return answer.status, None
        finally:
            connection.close()


class Seen:
    """When each way first saw each report: {sequence: {"state", "stage", "stream", "asking"}}."""

    def __init__(self, clock, started):
        self.clock = clock
        self.started = started
        self.reports = {}
        self.lock = threading.Lock()
        self.final = threading.Event()
        self.stream_final = threading.Event()

    def saw(self, way, report):
        sequence = report.get("sequence")
        if not isinstance(sequence, int):
            return
        with self.lock:
            entry = self.reports.setdefault(sequence, {"state": report.get("state"), "stage": report.get("stage"),
                                                       "stream": None, "asking": None})
            if entry[way] is None:
                entry[way] = self.clock() - self.started
        if report.get("state") in FINAL:
            self.final.set()
            if way == "stream":
                self.stream_final.set()


def follow_stream(front, slice_id, seen, stop, limit_s):
    """Reads the progress stream, reopening it when it closes before a final report."""
    while not stop.is_set() and not seen.stream_final.is_set():
        connection = front.connection(timeout_s=limit_s)
        try:
            connection.request("GET", f"/api/slices/{slice_id}/events", headers=front.headers("GET"))
            answer = connection.getresponse()
            if answer.status != 200:
                answer.read()
                time.sleep(1)
                continue
            event, data = None, []
            while not stop.is_set():
                line = answer.readline()            # through the response, so a chunked body is decoded
                if not line:
                    break
                line = line.decode("utf-8").rstrip("\r\n")
                if line.startswith("event:"):
                    event = line[6:].strip()
                elif line.startswith("data:"):
                    data.append(line[5:].strip())
                elif line == "":
                    if event == "progress" and data:
                        try:
                            seen.saw("stream", json.loads("\n".join(data)))
                        except ValueError:
                            pass
                    event, data = None, []
                    if seen.stream_final.is_set():
                        return
        except (OSError, http.client.HTTPException):
            time.sleep(1)
        finally:
            connection.close()


def follow_asking(front, slice_id, seen, stop, poll_s):
    while not stop.is_set():
        try:
            status, body = front.ask("GET", f"/api/slices/{slice_id}")
            if status == 200 and body and isinstance(body.get("progress"), dict):
                seen.saw("asking", body["progress"])
        except (OSError, http.client.HTTPException):
            pass
        if seen.final.is_set() and seen.stream_final.is_set():
            return
        stop.wait(poll_s)


def verdict(reports, held_after_s):
    """('unheld' or 'held', [the lines of the table])."""
    lines = [f"{'sequence':>8}  {'state':<9} {'stage':<26} {'asking':>8} {'stream':>8} {'stream later by':>15}"]
    held = False
    for sequence in sorted(reports):
        r = reports[sequence]
        asking = "-" if r["asking"] is None else f"{r['asking']:.2f}"
        stream = "never" if r["stream"] is None else f"{r['stream']:.2f}"
        later = ""
        if r["asking"] is not None:
            if r["stream"] is None:
                held = True
                later = "never came"
            else:
                lag = r["stream"] - r["asking"]
                later = f"{lag:.2f}" if lag > 0 else ""
                if lag > held_after_s:
                    held = True
        lines.append(f"{sequence:>8}  {str(r['state']):<9} {str(r['stage'] or ''):<26} {asking:>8} {stream:>8} {later:>15}")
    return ("held" if held else "unheld"), lines


def first_profile(configuration):
    for filament in configuration.get("filaments") or []:
        for profile in filament.get("profiles") or []:
            return profile
    return None


def run(arguments, cookie, out=print, clock=time.monotonic):
    front = Front(arguments.base, cookie, arguments.timeout_s)
    status, me = front.ask("GET", "/api/me")
    if status != 200 or not me or not me.get("groups"):
        out(f"GET /api/me answered {status}: {me.get('code') if isinstance(me, dict) else me}. Is the cookie current?")
        return 2
    ids = [g["id"] for g in me["groups"]]
    front.group = arguments.group or ids[0]
    if front.group not in ids:
        out("The group given is not one of the signed-in user's.")
        return 2
    status, answer = front.ask("GET", "/api/configuration")
    profile = first_profile(answer.get("configuration", {})) if status == 200 and answer else None
    if profile is None:
        out(f"GET /api/configuration answered {status} with no profile to slice with.")
        return 2
    part = Path(arguments.part).read_bytes()
    status, record = front.ask("POST", "/api/parts?units=mm", body=part, content_type="application/octet-stream")
    if status != 201 or not record:
        out(f"POST /api/parts answered {status}: {record.get('code') if isinstance(record, dict) else record}")
        return 2
    plate = {
        "plate_id": str(uuid.uuid4()), "submission_id": str(uuid.uuid4()),
        "parts": {"p1": {"name": Path(arguments.part).stem, "sha256": record["sha256"], "units": "mm"}},
        "instances": [{"ref": "p1", "orientation": "+z", "angle": 0, "x": 100.0, "y": 100.0}],
        "printer": profile["printer"], "filament": profile["filament"], "process": profile["process"],
        "overrides": profile.get("overrides", {}), "local_time": time.strftime("%Y%m%d-%H%M"),
    }
    started = clock()
    status, accepted = front.ask("POST", "/api/slices", body=json.dumps(plate).encode("utf-8"), content_type="application/json")
    if status != 202 or not accepted or "slice" not in accepted:
        out(f"POST /api/slices answered {status}: {accepted.get('code') if isinstance(accepted, dict) else accepted}")
        return 2
    slice_id = accepted["slice"]["id"]
    seen = Seen(clock, started)
    stop = threading.Event()
    ways = [threading.Thread(target=follow_stream, args=(front, slice_id, seen, stop, arguments.limit_s), daemon=True),
            threading.Thread(target=follow_asking, args=(front, slice_id, seen, stop, arguments.poll_s), daemon=True)]
    for way in ways:
        way.start()
    # the run's end: the stream's final report, or the limit; asking goes on a moment after the
    # stream's final report only to have seen it too
    seen.stream_final.wait(arguments.limit_s)
    seen.final.wait(arguments.poll_s * 4)
    stop.set()
    for way in ways:
        way.join(arguments.timeout_s)
    out(f"Slice job {slice_id}, followed by its stream and by asking every {arguments.poll_s} s; seconds from the submission:")
    result, lines = verdict(seen.reports, arguments.held_after_s)
    for line in lines:
        out(line)
    if not seen.stream_final.is_set():
        out(f"The stream brought no final report within {arguments.limit_s} s.")
        result = "held"
    out(f"Verdict: {result} (a report counts as held when the stream brings it more than {arguments.held_after_s} s after asking saw it).")
    return 0 if result == "unheld" else 1


def parse(argv):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--base", required=True, help="the front server's address, e.g. https://penguinslicer.popcornpenguins.com")
    parser.add_argument("--group", help="the group to slice for (default: the first of the user's groups)")
    parser.add_argument("--part", default=str(PART), help="a binary STL in millimetres (default: contracts/examples/parts/spacer.stl)")
    parser.add_argument("--poll-s", type=float, default=0.25, help="seconds between two askings")
    parser.add_argument("--held-after-s", type=float, default=1.0, help="a stream later than asking by more than this is held")
    parser.add_argument("--limit-s", type=float, default=600.0, help="the longest the run follows the slice job")
    parser.add_argument("--timeout-s", type=float, default=30.0, help="the longest one request may take")
    return parser.parse_args(argv)


def main(argv=None):
    arguments = parse(sys.argv[1:] if argv is None else argv)
    cookie = os.environ.get(COOKIE_VARIABLE, "")
    if not cookie:
        print(f"{COOKIE_VARIABLE} is not set: it must hold the value of the browser's penguinslicer cookie "
              "after signing in at the address measured.", file=sys.stderr)
        return 2
    return run(arguments, cookie)


if __name__ == "__main__":
    sys.exit(main())
