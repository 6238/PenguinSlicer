"""Files that Claude sends, and the sliced file it fetches
(docs/specs/2027-01-01-claude-prints-design-details.md, "Uploads" and "The file exchange").

- An **upload** is one file of one person's: its record `claude/uploads/<upload>.json` and, once
  they arrived, its bytes `claude/uploads/<upload>`. Its **address**, `/claude/files/<secret>`, takes
  one `PUT`. The record of an address is found by the SHA-256 of its secret, so nothing that is
  kept, and no line, holds an address.
- By the first route Claude asks `make_upload_address` for an address and names the upload in a later
  tool call. By the second, the file exchange, a tool call names the file itself: it is answered with
  an address and a state, and the same call comes again with the state once the file was sent.
- The address looks at nothing in a file. The tool that takes the upload does, for its person alone.
- `GET /claude/files/<secret>` gives a sliced file, for the address `see_slice` was asked for.
"""

import base64
import hashlib
import json
import secrets

from flask import g, request

from . import asking
from .buckets import BucketUnavailable, ConditionFailed, NotFound
from .context import context
from .cookie import Identity
from .errors import FrontError, PassedReport, claude_report
from .parts import MAX_PART_BYTES
from .records import UnreadableRecord, read_record, write_record

UPLOADS = "claude/uploads/"
ADDRESSES = "claude/addresses/"
#: The start of an address on the front server's own host; the rest is its secret.
PATH = "/claude/files/"
#: The largest file, which is the page's largest body.
MAX_BYTES = MAX_PART_BYTES
#: How long an address takes its file, and how long the upload is kept after it was asked for.
GOOD_S, KEPT_S = 30 * 60, 3600
#: The same for a tool call with several files, which are sent one after another.
GOOD_SEVERAL_S, KEPT_SEVERAL_S = 75 * 60, 2 * 3600
#: How long the address of a sliced file is good.
DOWNLOAD_S = 20 * 60
_ID_CHARACTERS = "abcdefghijklmnopqrstuvwxyz0123456789"
#: The statuses of the address's refusals, by the case of `claude.no_upload`.
STATUSES = {None: 404, "already_sent": 409, "address_ended": 410, "too_large": 413}


class NoUpload(Exception):
    """The upload cannot be had; `case` is the one of `claude.no_upload`, or None."""

    def __init__(self, detail, case=None):
        super().__init__(detail)
        self.case = case

    def report(self):
        return claude_report("claude.no_upload", str(self), self.case)


class BadState(Exception):
    """A second tool call whose state is not ours, is past its time, was used, or belongs to
    another call."""


def new_id(start):
    return start + "".join(secrets.choice(_ID_CHARACTERS) for _ in range(16))


def _address_name(secret):
    return f"{ADDRESSES}{hashlib.sha256(secret.encode()).hexdigest()}.json"


def digest_of(value):
    """A digest of a JSON value that two equal values share, however their members are ordered and
    their numbers spelled."""
    def plain(v):
        if isinstance(v, dict):
            return {name: plain(one) for name, one in v.items()}
        if isinstance(v, list):
            return [plain(one) for one in v]
        return int(v) if isinstance(v, float) and v.is_integer() else v

    return hashlib.sha256(json.dumps(plain(value), sort_keys=True).encode()).hexdigest()


class ClaudeFiles:
    def __init__(self, *, bucket, clock, log, base_url):
        self._bucket = bucket
        self._clock = clock
        self._log = log
        self._base_url = base_url

    def line(self, what, **fields):
        self._log.write("claude_file", what=what, **fields)

    def _read(self, name, kind):
        """The record under `name` and its marker, or (None, None)."""
        try:
            return read_record(self._bucket, name, kind, self._log)
        except (NotFound, UnreadableRecord):
            return None, None

    # Making addresses.

    def _make_address(self, record, kept_until):
        secret = secrets.token_urlsafe(32)
        write_record(self._bucket, _address_name(secret), "claude_address",
                     {**record, "kept_until": kept_until}, if_absent=True)
        return f"{self._base_url}{PATH}{secret}"

    def make(self, user, name, *, route="address", good_s=GOOD_S, kept_s=KEPT_S, **expected):
        """An upload of the person's and its address: (the upload's id, the address, until when the
        address is good). `expected` is the `size` and `digest` a tool call announced."""
        now = int(self._clock.now())
        upload = new_id("up_")
        write_record(self._bucket, f"{UPLOADS}{upload}.json", "claude_upload", {
            "user": user, "name": name, "route": route, "made_at": now,
            "good_until": now + good_s, "kept_until": now + kept_s, **expected}, if_absent=True)
        address = self._make_address({"upload": upload}, now + kept_s)
        self.line("address_made", upload=upload, route=route, user_key=user)
        return upload, address, now + good_s

    def make_download(self, user, slice, configuration):
        """An address the person's sliced file can be fetched from, and until when it is good."""
        until = int(self._clock.now()) + DOWNLOAD_S
        return self._make_address({"download": {
            "user": user, "slice": slice, "configuration": configuration}}, until), until

    # The address.

    def arrive(self, secret, read, length):
        """Take the bytes sent to an address: `read(n)` gives at most n of them, `length` is what
        their sender said, or None. Gives (how many, their SHA-256)."""
        address, _marker = self._read(_address_name(secret), "claude_address")
        upload = (address or {}).get("upload")
        record = upload and self._read(f"{UPLOADS}{upload}.json", "claude_upload")[0]
        if not record:
            self.line("refused", upload=None, why="no_such_address")
            raise NoUpload("no upload address of this secret")
        try:
            if self._clock.now() >= record["good_until"]:
                raise NoUpload(f"upload {upload}: its address ended", "address_ended")
            data = b"" if length is not None and length > MAX_BYTES else read(MAX_BYTES + 1)
            if max(length or 0, len(data)) > MAX_BYTES:
                raise NoUpload(f"upload {upload}: {max(length or 0, len(data)):,} bytes, cap "
                               f"{MAX_BYTES:,}", "too_large")
            try:
                self._bucket.put(f"{UPLOADS}{upload}", data, if_absent=True)
            except ConditionFailed:
                raise NoUpload(f"upload {upload}: a file was sent before",
                               "already_sent") from None
        except NoUpload as exc:
            self.line("refused", upload=upload, route=record["route"], why=exc.case,
                      bytes=length, user_key=record["user"])
            raise
        self.line("arrived", upload=upload, route=record["route"], bytes=len(data),
                  ms=round((self._clock.now() - record["made_at"]) * 1000),
                  user_key=record["user"])
        return len(data), hashlib.sha256(data).hexdigest()

    def download(self, secret):
        """What the address of a sliced file names: {user, slice, configuration}."""
        address, _marker = self._read(_address_name(secret), "claude_address")
        found = (address or {}).get("download")
        if found is None:
            raise NoUpload("no sliced file's address of this secret")
        if self._clock.now() >= address["kept_until"]:
            raise NoUpload(f"slice {found['slice']}: its address ended", "address_ended")
        return found

    # Taking an upload into a tool call.

    def taken(self, user, upload):
        """The person's upload as (its name, its SHA-256, its bytes), or `NoUpload`. It stays, and
        may be taken again until it is no longer kept."""
        record = None
        if isinstance(upload, str) and upload.isascii() and upload.replace("_", "").isalnum():
            record, _marker = self._read(f"{UPLOADS}{upload}.json", "claude_upload")
        if record is None or record["user"] != user \
                or self._clock.now() >= record["kept_until"]:
            raise NoUpload("no upload of this id and person is kept")
        try:
            data = self._bucket.get(f"{UPLOADS}{upload}")[0]
        except NotFound:
            raise NoUpload(f"upload {upload}: nothing was sent to its address") from None
        digest = hashlib.sha256(data).digest()
        if record.get("size") not in (None, len(data)) or record.get("digest") not in (
                None, base64.urlsafe_b64encode(digest).decode().rstrip("=")):
            self.line("refused", upload=upload, route=record["route"], why="not_as_announced",
                      bytes=len(data), user_key=user)
            raise NoUpload(f"upload {upload}: another size or SHA-256 than announced",
                           "not_as_announced")
        return record["name"], digest.hex(), data

    # The file exchange.

    def announce(self, user, tool, arguments, files):
        """Answer a tool call that names `files`, `[{id, name, size, digest}]`: an address for each
        and the state the same call comes again with. Gives (the state, `[(id, address)]`)."""
        several = len(files) > 1
        good_s, kept_s = (GOOD_SEVERAL_S, KEPT_SEVERAL_S) if several else (GOOD_S, KEPT_S)
        for file in files:
            if file["size"] > MAX_BYTES:
                self.line("refused", upload=None, route="with_call", why="too_large",
                          bytes=file["size"], user_key=user)
                raise NoUpload(f"a file of {file['size']:,} bytes announced, cap {MAX_BYTES:,}",
                               "too_large")
        made = [self.make(user, file["name"], route="with_call", good_s=good_s, kept_s=kept_s,
                          size=file["size"], digest=file["digest"]) for file in files]
        state = secrets.token_urlsafe(32)
        write_record(self._bucket, _address_name(state), "claude_address", {
            "call": {"user": user, "tool": tool, "arguments": digest_of(arguments),
                     "uploads": [upload for upload, _address, _until in made], "used": False},
            "kept_until": int(self._clock.now()) + kept_s}, if_absent=True)
        return state, [(file["id"], address)
                       for file, (_upload, address, _until) in zip(files, made)]

    def finish(self, user, tool, arguments, state):
        """The files of a tool call that came again with its `state`, as `taken` gives them, the
        state used from now on. `BadState` before anything of the files is looked at; `NoUpload`,
        and the state still good, when a file did not arrive as announced."""
        name = _address_name(state)
        record, marker = self._read(name, "claude_address")
        call = (record or {}).get("call")
        if call is None or call["used"] or self._clock.now() >= record["kept_until"] \
                or (call["user"], call["tool"], call["arguments"]) \
                != (user, tool, digest_of(arguments)):
            raise BadState()
        files = [self.taken(user, upload) for upload in call["uploads"]]
        record["call"]["used"] = True
        try:
            write_record(self._bucket, name, "claude_address", record, if_marker=marker)
        except ConditionFailed:
            raise BadState() from None       # the same call came twice at once
        return files


# The route.

def register(app):
    app.add_url_rule(f"{PATH}<secret>", "claude_file", claude_file, methods=["GET", "PUT"])


def claude_file(secret):
    ctx = context()
    files = ctx["claude_files"]
    try:
        if request.method == "PUT":
            size, digest = files.arrive(secret, request.stream.read, request.content_length)
            return {"stored": True, "bytes": size, "sha256": digest}, 201
        found = files.download(secret)
    except NoUpload as exc:
        report = exc.report()
        raise PassedReport(STATUSES[exc.case], json.dumps(report).encode(), report) from None
    except BucketUnavailable as exc:
        raise FrontError("front.state_bucket_unreachable", str(exc)) from None
    # The sliced file as the page's own request for it is answered, for the person the address
    # was made for.
    g.penguin_identity = Identity(found["user"], found["user"],
                                  ((found["configuration"], ""),), None, int(ctx["clock"].now()))
    request.environ["HTTP_X_PENGUINSLICER_GROUP"] = found["configuration"]
    request.query_string = b"as=printer"     # the file the page's Download gives
    return asking.file(found["slice"])


def over_size(length):
    """The refusal of a body too large for the web server to read (`server.large_body_refusal`)."""
    return claude_report("claude.no_upload", f"Content-Length {length:,} bytes, cap "
                         f"{MAX_BYTES:,}", "too_large")
