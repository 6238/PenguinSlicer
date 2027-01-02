"""One tool call of Claude's, from its arguments to its result
(docs/specs/2027-01-01-claude-prints-design-details.md, "The tools", "Claude plates", "Engine
messages").

A tool runs in the plate engine (claude_engine.py). What is done here is what the engine cannot do:
find the person's plate and uploads, make the engine's requests for the person (acting.py), keep
the plate the tool changed, wait for a slice or a print to move on, and make the addresses, whose
secrets only the front server makes.

A refusal is an ordinary result with `isError`. Every call writes one `claude_tool_call` line.
"""

import base64
import json
import secrets
import threading
import traceback
from dataclasses import dataclass, field
from datetime import datetime
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from mcp.shared.exceptions import MCPError

from . import acting, claude_connecting, claude_following
from .buckets import BucketUnavailable
from .claude_engine import EngineStopped, TookTooLong
from .claude_files import MAX_BYTES, NoUpload
from .claude_plates import NoPlate, PlateMoved
from .errors import claude_report, error_report, frames_of
from .identity import GROUP_HEADER
from .log import WITHHELD
from .records import UnreadableRecord

#: The most tool calls in hand at once (*proposed*; the front server has 100 threads), and the
#: most of them one person's.
IN_HAND, IN_HAND_OF_ONE = 30, 6
#: The longest a call is held for a slice or a print to move on, and how often its state is asked.
HOLD_S, ASK_EVERY_S = 45, 2
#: How often a call is made again on a plate that was changed meanwhile.
AGAIN = 3
#: The tools whose effect reaches a printer or a configuration, which are never run twice.
REAL = frozenset({
    "start_print", "answer_printer_warning", "stop_print", "stop_following_print",
    "save_filament", "save_profile", "import_slicer_files", "delete_from_configuration",
    "put_back_configuration", "add_printer_connector", "change_printers", "remove_printer"})
#: The inputs no line holds.
SECRET_INPUTS = frozenset({"pairing_code"})

IF_REFUSED = (
    "If your workspace may not reach this address, the answer has the status 403 and says that no "
    "rule or network setting allows this host. The person can then add {host} to the websites you "
    "may reach, in Claude's settings under Capabilities. On a Team or Enterprise plan an owner of "
    "the organization does it. Afterwards, send the file again in this conversation.")


class Refusal(Exception):
    """The call is refused with an error report; `beside` is what the result holds beside it."""

    def __init__(self, report, beside=None):
        super().__init__(report["code"])
        self.report = report
        self.beside = beside or {}


@dataclass
class Call:
    """A tool call in hand."""
    sign_in: object                          # claude_users.SignIn
    tool: str
    arguments: dict
    began: float
<<<<<<< HEAD
    #: Whose it is (claude_users.Found); None while the Claude sign-in is connected to nobody,
    #: when only the tool that connects it runs.
    found: object = None
=======
    #: Whether whoever asked has closed the connection.
    gone: object = lambda: False
>>>>>>> claude/words
    #: The files that came with the call, and its definition.
    files: list = field(default_factory=list)
    definition: dict = field(default_factory=dict)
    #: The configuration the engine's last request was for.
    group: str | None = None
    #: What the line says beside the rest.
    line: dict = field(default_factory=dict)

    @property
    def user(self):
        return self.found.user


def client_error(report, **more):
    """An error report as Claude is given it: without its `detail`, which is for the log."""
    return {**{name: value for name, value in report.items() if name != "detail"}, **more}


def result_of(structured, pictures=(), failed=False):
    """A tool's result: the JSON, the same as text, and the pictures."""
    return {"resultType": "complete", "structuredContent": structured, "isError": failed,
            "content": [{"type": "text", "text": json.dumps(structured, ensure_ascii=False)},
                        *({"type": "image", "mimeType": kind,
                           "data": base64.b64encode(data).decode()} for kind, data in pictures)]}


class Calls:
    def __init__(self, app, ctx):
        self._app = app
        self._ctx = ctx
        self._clock = ctx["clock"]
        self._log = ctx["log"]
        #: Set when the front server is asked to stop: what waits is answered as it is.
        self.stopping = threading.Event()
        self._lock = threading.Lock()
        self._in_hand = {}

    # Taking a call.

    def take(self, call, work):
        """Run `work(call)` and give its result, counted among the calls in hand; every failure a
        result. The protocol's own errors pass through."""
        outcome, more = "ok", {}
        counted = call.sign_in.connection if call.found is None else call.user
        try:
            self._count(counted)
            try:
                result = work(call)
                if result.get("isError"):
                    outcome, more = "refused", {"code": result["structuredContent"]["error"]["code"]}
                elif result["resultType"] == "task":
                    outcome = "task"
            finally:
                self._uncount(counted)
        except Exception as exc:
            report, beside = self._report(call, exc), getattr(exc, "beside", {})
            if report is None:               # the protocol's own error
                self._write(call, "refused", code=exc.code)
                raise
            outcome, more = "refused", {"code": report["code"]}
            shown = {}
            if report["code"] == "claude.unexpected":
                incident = secrets.token_hex(6)
                outcome, shown = "failed", {"incident": incident}
                more.update(incident=incident, detail=report["detail"],
                            trace="".join(traceback.format_exception(exc)), **frames_of(exc))
            result = result_of({**beside, "error": client_error(report, **shown)}, failed=True)
        self._write(call, outcome, **more)
        return result

    def _report(self, call, exc):
        """The error report of a failure, or None for an error of the protocol's own."""
        if isinstance(exc, Refusal):
            return exc.report
        if isinstance(exc, NoPlate):
            return claude_report("claude.not_found", f"no such plate of this person: {exc}"[:200])
        if isinstance(exc, NoUpload):
            return exc.report()
        if isinstance(exc, (BucketUnavailable, UnreadableRecord)):
            return error_report("front.state_bucket_unreachable", str(exc))
        if isinstance(exc, TookTooLong):
            return claude_report("claude.took_too_long", "the call was ended after its time")
        if isinstance(exc, EngineStopped):
            return claude_report("claude.engine_stopped", "the engine's process ended",
                                 "start_print" if call.tool == "start_print" else None)
        if isinstance(exc, MCPError):
            return None
        return claude_report("claude.unexpected", f"{type(exc).__name__}: {exc}")

    def _count(self, user):
        with self._lock:
            mine = self._in_hand.get(user, 0)
            if sum(self._in_hand.values()) >= IN_HAND or mine >= IN_HAND_OF_ONE:
                raise _Busy(claude_report("claude.busy", f"{mine} calls of this person in hand"))
            self._in_hand[user] = mine + 1

    def _uncount(self, user):
        with self._lock:
            self._in_hand[user] -= 1
            if not self._in_hand[user]:
                del self._in_hand[user]

    def _write(self, call, outcome, **more):
        identity = None if call.found is None else call.found.acting.identity
        # Of the tool that takes a connection code nothing is written: a code put in another
        # input, or under another name, is a code all the same.
        given = {"code": WITHHELD} if call.tool == claude_connecting.TOOL else call.arguments
        inputs = {name: WITHHELD if name in SECRET_INPUTS else value
                  for name, value in given.items()}
        self._log.write("claude_tool_call", tool=call.tool,
                        connection=call.sign_in.connection, client=call.sign_in.client,
                        user_key=identity and identity.user_id,
                        user_name=identity and identity.user_name, group=call.group,
                        plate=given.get("plate"),
                        ms=round((self._clock.now() - call.began) * 1000), outcome=outcome,
                        inputs=inputs, **call.line, **more)

    # Running a tool.

    def run(self, call):
        """The result of a call whose files are in hand."""
        if call.tool == "make_upload_address":
            return self._upload_address(call)
        if call.tool == "see_plate" and "plate" not in call.arguments:
            return self._plates(call)
        self._take_uploads(call)
        done = self._on_the_plate(call, call.arguments)
        if done.wait is not None:
            if done.wait["for"] == "print" and call.line.get("as_task"):
                return self._follow(call, done)
            done = self._hold(call, done)
        return self.finished(call, done)

    def _take_uploads(self, call):
        takes = call.definition.get("inputSchema", {}).get("properties", {})
        named = [call.arguments["upload"]] if "upload" in takes and "upload" in call.arguments \
            else call.arguments.get("uploads", []) if "uploads" in takes else []
        for upload in named if isinstance(named, list) else ():
            call.files.append(self._ctx["claude_files"].taken(call.user, upload))

    def _on_the_plate(self, call, arguments):
        """Run the tool once on the person's plate as it is, and keep what it changed; again on the
        newer plate when it was changed meanwhile."""
        plates, plate = self._ctx["claude_plates"], None
        if call.definition.get("needsPlate") and isinstance(arguments.get("plate"), str):
            plate = arguments["plate"]
        for again in range(AGAIN + 1):
            opened = None if plate is None else plates.open(call.user, plate)
            sliced = []
            done = self._ctx["claude_engine"].call(
                call.tool, arguments, self._user(call), files=call.files,
                plate=None if opened is None else opened.document,
                ask=lambda *asked: self._ask(call, sliced, *asked),
                part=lambda sha256, units: self._part(call, plate, sha256, units))
            if done.error is not None or done.plate is None:
                return done
            document, new_parts = done.plate
            kept = document["stored"]["plate_id"]
            try:
                plates.save(call.user, kept, document, new_parts, opened)
                return done
            except PlateMoved:
                if call.tool in REAL:
                    return done              # its effect is there; only the plate's note of it is not
                if (sliced and call.tool != "see_slice") or again == AGAIN:
                    break
        raise Refusal(claude_report("claude.plate_changed", f"plate {kept} was changed by another "
                                    f"call, {again + 1} time(s)"), self._newer(call, kept))

    def _newer(self, call, plate):
        """The plate as another call left it, as `see_plate` shows it."""
        opened = self._ctx["claude_plates"].open(call.user, plate)
        done = self._ctx["claude_engine"].call(
            "see_plate", {"plate": plate, "picture": "none"}, self._user(call),
            plate=opened.document, ask=lambda *asked: self._ask(call, [], *asked),
            part=lambda sha256, units: self._part(call, plate, sha256, units))
        return done.structured or {}

    def _user(self, call):
        identity = call.found.acting.identity
        return {"id": call.user, "name": identity.user_name, "time_zone": call.found.time_zone,
                "configurations": [{"id": cid, "name": name}
                                   for cid, name in identity.configurations]}

    def _ask(self, call, sliced, method, path, headers, body):
        """One request of the engine's, made for the person through the front server's own rules."""
        group = next((value for name, value in headers.items()
                      if name.lower() == GROUP_HEADER.lower()), None)
        call.group = group or call.group
        if method == "POST" and path.partition("?")[0] == "/api/slices":
            sliced.append(path)
        return acting.ask(self._app, call.found.acting, method, path, headers, body)

    def _part(self, call, plate, sha256, units):
        try:
            return 200, {}, self._ctx["claude_plates"].part(call.user, plate, sha256, units)
        except (NoPlate, BucketUnavailable) as exc:
            code = "front.unexpected" if isinstance(exc, NoPlate) else \
                "front.state_bucket_unreachable"
            report = error_report(code, f"a part of plate {plate}: {exc}")
            return 503, {}, json.dumps(report).encode()

    # Waiting.

    def _hold(self, call, done):
        """Wait until the slice or the print has moved on from what `done` says, and give the
        tool's answer then; as it is when the time is over, the caller is gone or the front server
        stops."""
        wait, until = done.wait, call.began + HOLD_S
        seen = claude_following.seen_of(done.structured)
        while (left := until - self._clock.now()) > 0:
            if self._clock.sleep(min(ASK_EVERY_S, left), self.stopping) or call.gone():
                break
            if wait["for"] == "print":
                done = self._on_the_plate(call, {**call.arguments, "until": "now"})
                if done.error is not None or claude_following.is_news(seen, done.structured):
                    return done
            elif self._slice_moved(call, wait):
                break
        if wait["for"] == "print" or call.gone():
            return done
        return self._on_the_plate(call, call.arguments)

    def _slice_moved(self, call, wait):
        status, _headers, body = acting.ask(
            self._app, call.found.acting, "GET", f"/api/slices/{wait['id']}",
            {GROUP_HEADER: call.group})
        return status != 200 or json.loads(body)["progress"]["state"] != wait["seen"]

    def _follow(self, call, done):
        seen = claude_following.seen_of(done.structured)
        following, record = self._ctx["claude_followings"].begin(call.user, done.wait["id"], seen)
        call.line.update(following=following, **self._named(done.structured))
        return {"resultType": "task", **claude_following.task(
            following, record, self._clock.now(), claude_following.state_line(done.structured))}

    def following(self, call, following):
        """`tasks/get`: the following as a task, the print read once more while there was no
        news."""
        followings = self._ctx["claude_followings"]
        record = followings.find(call.user, following)
        if record is None:
            return None
        message = None
        if "answer" not in record and "cancelled" not in record:
            done = self._on_the_plate(call, {"print": record["print"], "until": "now"})
            if done.error is not None and done.error.get("retryable"):
                pass                         # something did not answer: no word of the print
            elif done.error is not None \
                    or claude_following.is_news(record["seen"], done.structured):
                record = followings.answer(call.user, following, self.finished(call, done))
            else:
                message = claude_following.state_line(done.structured)
        call.line["following"] = following
        return None if record is None else {
            "resultType": "complete",
            **claude_following.task(following, record, self._clock.now(), message)}

    # Results.

    def finished(self, call, done):
        if done.error is not None:
            return self._refused(call, done.error)
        structured = dict(done.structured)
        call.line.update(self._named(structured))
        if call.arguments.get("download") and structured.get("state") == "done" \
                and isinstance(structured.get("slice"), str):
            address, _until = self._ctx["claude_files"].make_download(
                call.user, structured["slice"], call.group)
            structured["download_address"] = address
        return result_of(structured, [self._picture(*picture) for picture in done.pictures])

    def _refused(self, call, error):
        if error["code"] == "claude.unexpected":
            raise RuntimeError(f"the engine: {error.get('detail')}")
        return result_of({"error": client_error(error)}, failed=True)

    def _picture(self, head, data):
        """(its type, its bytes): a picture straight from a printer's camera is made a still."""
        if "format" not in head:
            return head["mime_type"], data
        from .camera_still import still_of
        return "image/jpeg", still_of(data, head["format"])

    @staticmethod
    def _named(structured):
        """The ids of a result that its line holds."""
        printer = structured.get("printer")
        named = {"slice": structured.get("slice"), "delivery": structured.get("print"),
                 "printer": printer.get("id") if isinstance(printer, dict) else printer}
        return {name: value for name, value in named.items() if isinstance(value, str)}

    def _local(self, call, moment):
        try:
            zone = ZoneInfo(call.found.time_zone)
        except (KeyError, ValueError, OSError):
            zone = ZoneInfo("UTC")
        return datetime.fromtimestamp(moment, zone).isoformat(timespec="seconds")

    def _upload_address(self, call):
        name = call.arguments.get("file_name")
        if not isinstance(name, str) or not 0 < len(name) <= 255:
            raise MCPError(-32602, "file_name is the name of the file you will send.")
        files = self._ctx["claude_files"]
        upload, address, until = files.make(call.user, name)
        host = urlsplit(self._ctx["settings"].base_url).hostname
        return result_of({
            "lines": [], "upload": upload, "address": address, "method": "PUT",
            "good_until": self._local(call, until), "max_bytes": MAX_BYTES,
            "if_refused": IF_REFUSED.format(host=host)})

    def _plates(self, call):
        """`see_plate` with no plate: the person's plates, the one last used first."""
        return result_of({"lines": [], "plates": [
            {"plate": opened.plate, "last_used": self._local(call, opened.last_used_at),
             "parts": [part.get("name") for part in opened.document["stored"].get("parts", [])]}
            for opened in self._ctx["claude_plates"].listing(call.user)]})


class _Busy(Refusal):
    """Too many calls in hand."""
