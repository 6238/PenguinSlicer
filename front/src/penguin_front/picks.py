"""`POST /api/onshape/parts`: one pick turned into one part, from phase 4 (README-details.md,
"A pick into a part"; contracts/onshape-front-server.md, `POST /api/onshape/parts` and "The
refusals").

The page sends the pick (one entry of Onshape's `REQUESTED_SELECTION` answer, whole) with
the panel context. The front server resolves it to one part of one Part Studio and exports
that part's binary STL in the document's units, with the user's own tokens, renewed as
token_renewal.py says; it answers the bytes, with the part's name, units and SHA-256 in
headers. Its calls, each through the client's `ask` and so each counted in its
`onshape_call` line, with every answer but an STL's bytes kept in `onshape_answer`:

| Step | Call | Kept in memory |
|---|---|---|
| `kind` | the document's list of elements, for this one element | as long as the front server runs |
| `parts` | a Part Studio's list of parts | `KEPT_S` |
| `definition` | an Assembly's definition | `KEPT_S` |
| `bom` | an Assembly's bill of materials, top level, when its definition answered `5xx` | `KEPT_S` |
| `sub_definition` | the definition of the sub-assembly a row of the bill of materials names | `KEPT_S` |
| `units` | the document's units | `KEPT_S` |
| `export`, `download` | the part's STL, and each redirect followed | never |

A `5xx` from Onshape to any call is a failure of that call, made once in the request: the
page's three tries are the page's. But for the definition, whose `5xx` takes the second
route (`by_bill_of_materials`), every failure of which is `onshape.pick_unreadable` naming
its step in the line's `second_route` (SEEN Sun 2026-12-06: one very large assembly's
definition answered `500` every time while its bill of materials answered).

What is kept is kept for the user who asked (*proposed*: a second user of the same document
asks again, so that no answer reaches a user Onshape did not give it to), at most
`KEPT_ENTRIES` of each kind. A part not in a kept list makes the front server ask for that
list again, once. All the calls of one pick together have `PICK_BOUND_S`; past it the
answer is `onshape.took_too_long`. A user may send `PICKS_PER_MINUTE`.

Every pick that passed the checks of its form ends with one `pick` line, whatever its end.
"""

import hashlib
import json
import threading
from urllib.parse import quote, urljoin, urlsplit

import httpx
from flask import Response, current_app, g, request

from . import onshape, pick_reading, retrying, sentry
from .context import context
from .errors import FrontError
from .identity import acts_for_group, current_group, signed_in
from .onshape import OnshapeUnreachable
from .panel_rules import is_onshape_host, is_onshape_id, is_onshape_origin, origin_of, \
    request_page_id
from .pick_reading import ASSEMBLY, PART_STUDIO, SOLID, Unusable
from .ratelimit import RateLimit
from .token_renewal import RenewalUnreachable, UserCalls

PATH = "/api/onshape/parts"
#: The most bytes of a request's body.
MAX_PICK_REQUEST_BYTES = 65_536
#: All the calls of one pick together (`PICK_BOUND_S` of the contract).
PICK_BOUND_S = 60
#: The most of the 60 seconds one call that answers JSON may take (*proposed*), and one hop
#: of the export (*proposed*): a call of its own longer than its share is Onshape not
#: answering (`onshape.unreachable`); one cut by what is left of the 60 seconds is
#: `onshape.took_too_long`.
CALL_TIMEOUT_S = 10
EXPORT_TIMEOUT_S = 45
#: The second route's own waits for one call: the bill of materials was seen to give no
#: answer in 10 s once and 1.3 s the next time (Sun 2026-12-06), so it waits 60 s, and a
#: sub-assembly's definition 30 s.
BOM_TIMEOUT_S = 60
SUB_DEFINITION_TIMEOUT_S = 30
#: All the calls of a pick that took the second route together, from the pick's start: the
#: policy's bound on a request to an outside service, room for the bill of materials'
#: `retrying.BOM_TRIES` tries.
SECOND_ROUTE_BOUND_S = 300
#: A pick's request answers within this, under Cloudflare's 100 s on a request that has sent
#: no byte (past which it answers 524): the part, the refusal, or `onshape.still_reading`.
PICK_ANSWER_WITHIN_S = 90
#: A read that ended while no request waited is kept this long for the page's repeat, and at
#: most this many reads are held.
READ_KEPT_S = 600
READS_KEPT = 1024
#: Picks a user may send in any minute.
PICKS_PER_MINUTE = 30
#: The largest STL read: 7.5 MB, the wizard's largest part.
MAX_STL_BYTES = 7_864_320
#: The most redirects of an export followed.
MAX_REDIRECTS = 3
#: How long a list of parts, a definition and the units are kept.
KEPT_S = 600
#: The most entries of each kind kept, the oldest dropped first.
KEPT_ENTRIES = 256
#: The tables kept as long as the front server runs (within `KEPT_ENTRIES`): an element's
#: kind, and that an assembly's definition answered `5xx` at a microversion or a version,
#: which does not change (`definition_fails`); without either it is kept `KEPT_S`
#: (`definition_fails_recent`).
KEPT_WHILE_RUNNING = ("kind", "definition_fails")
#: How long a pick waits, at most, for another pick's call of the same answer: a hang guard,
#: longer than any pick.
SHARED_WAIT_S = 330
#: The most bytes of answers kept of each kind, the oldest dropped first (*proposed*: 32 MiB,
#: four of the largest answers read, `onshape.MAX_JSON_BYTES`).
KEPT_BYTES = 32 * 1024 * 1024
#: The `Accept` value of the export and of every hop (BELIEVED: PenguinCAM's prototype).
EXPORT_ACCEPT = "application/vnd.onshape.v1+octet-stream"
#: The tolerances as Onshape takes them (BELIEVED: the prototype; the OpenAPI description
#: names the parameters): chord in metres (0.05 mm), angle in radians (7.5 degrees).
CHORD_TOLERANCE = "0.00005"
ANGLE_TOLERANCE = "0.1309"
#: The export's units as Onshape names them (BELIEVED: the prototype).
EXPORT_UNITS = {"in": "inch", "mm": "millimeter"}
#: The longest name a part is given, and the most of a pick a line holds.
MAX_NAME = 200
PICK_LINE_CHARS = 16_384
MAX_MESSAGE_ID = 64
#: The fields of the panel context the request may carry, each with its check.
CONTEXT_IDS = ("document_id", "workspace_id", "version_id", "workspace_or_version_id",
               "element_id", "company_id", "user_id")

#: The bill of materials' query: its top level only (BELIEVED: the OpenAPI description's
#: `indented` and `multiLevel`; the answer seen Sun 2026-12-06 was `type` `topLevel`).
BOM_QUERY = (("indented", "true"), ("multiLevel", "false"))

NAME_HEADER = "X-PenguinSlicer-Part-Name"


class _DefinitionUnanswered(Exception):
    """Onshape answered the assembly's definition `5xx`: the second route is taken."""

    def __init__(self, status):
        super().__init__(status)
        self.status = status
UNITS_HEADER = "X-PenguinSlicer-Part-Units"
SHA_HEADER = "X-PenguinSlicer-Part-Sha256"


class _Fetch:
    """One fetch of a kept answer under way: its end, its answer or its failure, and how many
    picks wait on it."""

    def __init__(self):
        self.done = threading.Event()
        self.value = None
        self.error = None
        self.waiters = 0


class Memory:
    """What the front server keeps of Onshape's answers about elements, in its memory only:
    `kind` for as long as it runs, the rest for `KEPT_S`; of each kind at most
    `KEPT_ENTRIES` entries and `KEPT_BYTES` of answers (each entry counted by the bytes of
    the answer it was read from), the oldest dropped first. Every `put` drops the entries
    past their time, so an answer nobody reads again does not stay."""

    def __init__(self, clock):
        self._clock = clock
        self._tables = {}
        self._bytes = {}
        self._lock = threading.Lock()
        self._fetching = {}
        self._changed = threading.Condition()

    def _expired(self, table, at, now):
        return table not in KEPT_WHILE_RUNNING and now - at >= KEPT_S

    def shared(self, table, key, fetch):
        """(the value kept for `key`, whether it was kept): when none is, `fetch()` makes it
        (and puts it); while one thread fetches a key, another asking for the same key waits
        for it and then reads what it kept, so that picks at once never spend the same call
        to Onshape twice. A fetch that fails leaves nothing kept, and the next to ask
        fetches."""
        while True:
            with self._changed:
                fetching = self._fetching.get((table, key))
                if fetching is None:
                    mine = self._fetching[(table, key)] = _Fetch()
                else:
                    fetching.waiters += 1
                    self._changed.notify_all()
            if fetching is not None:
                # bounded by the calls' own time-outs; this is a hang guard only
                fetching.done.wait(SHARED_WAIT_S)
                if not fetching.done.is_set():
                    continue
                # the fetcher's failure is its waiters' too, and its answer theirs, whether or not
                # it was kept: the tries of one answer are made once for picks at once
                if fetching.error is not None:
                    raise fetching.error
                return fetching.value, True
            try:
                found = self.get(table, key)
                if found is not None:
                    mine.value = found
                    return found, True
                mine.value = fetch()
                return mine.value, False
            except BaseException as exc:
                mine.error = exc
                raise
            finally:
                with self._changed:
                    self._fetching.pop((table, key))
                mine.done.set()

    def waiting(self, table, key, count, timeout_s):
        """Whether `count` picks came to wait on the fetch of `key` within `timeout_s` (for the
        tests, which wait on this event rather than a duration)."""
        with self._changed:
            return self._changed.wait_for(
                lambda: (f := self._fetching.get((table, key))) is not None
                and f.waiters >= count, timeout_s)

    def _drop(self, table, key):
        _value, _at, size = self._tables[table].pop(key)
        self._bytes[table] -= size

    def get(self, table, key):
        with self._lock:
            found = self._tables.get(table, {}).get(key)
            if found is None:
                return None
            value, at, _size = found
            if self._expired(table, at, self._clock.now()):
                self._drop(table, key)
                return None
            return value

    def put(self, table, key, value, size=0):
        """Keep `value`, read from an answer of `size` bytes; one larger than `KEPT_BYTES`
        alone is not kept."""
        now = self._clock.now()
        with self._lock:
            entries = self._tables.setdefault(table, {})
            self._bytes.setdefault(table, 0)
            if key in entries:
                self._drop(table, key)
            for old in [k for k, (_v, at, _s) in entries.items()
                        if self._expired(table, at, now)]:
                self._drop(table, old)
            if size > KEPT_BYTES:
                return
            entries[key] = (value, now, size)
            self._bytes[table] += size
            while len(entries) > KEPT_ENTRIES or self._bytes[table] > KEPT_BYTES:
                self._drop(table, next(iter(entries)))

    def held(self, table):
        """(how many entries, how many bytes) of `table` are kept (for the tests)."""
        with self._lock:
            return len(self._tables.get(table, {})), self._bytes.get(table, 0)


def register(app):
    ctx = app.extensions["penguin_front"]
    ctx["picks"] = RateLimit(ctx["clock"], PICKS_PER_MINUTE)
    ctx["onshape_memory"] = Memory(ctx["clock"])
    ctx["pick_reads"] = Reads(ctx["clock"])
    # the wait between two tries of the bill of materials (a test passes it on its clock)
    ctx["onshape_pause"] = lambda seconds: ctx["clock"].sleep(seconds)
    app.add_url_rule(PATH, "onshape_parts", pick_route, methods=["POST"])


def _bad(why):
    raise FrontError("front.bad_request", f"POST {PATH}: {why}")


def checked_form(body, extra_origin):
    """The request's fields as checked (contracts/onshape-front-server.md, "The panel
    context" and the request's table), or `front.bad_request`."""
    if not isinstance(body, dict):
        _bad("the body is not a JSON object")
    for field in ("context", "pick", "pick_number"):
        if field not in body:
            _bad(f"the body has no {field}")
    given, pick, number = body["context"], body["pick"], body["pick_number"]
    if not isinstance(given, dict):
        _bad("context is not an object")
    if not isinstance(pick, dict):
        _bad("pick is not an object")
    if not isinstance(number, int) or isinstance(number, bool) or number < 1:
        _bad("pick_number is not a whole number from 1")
    message_id = body.get("message_id")
    if message_id is not None and not isinstance(message_id, str):
        _bad("message_id is not text")
    context_ = {}
    for field in CONTEXT_IDS:
        if field in given:
            if not is_onshape_id(given[field]):
                _bad(f"context.{field} is not 24 hexadecimal characters")
            context_[field] = given[field]
    if "workspace_or_version" in given:
        if given["workspace_or_version"] not in ("w", "v"):
            _bad("context.workspace_or_version is neither w nor v")
        context_["workspace_or_version"] = given["workspace_or_version"]
    if "configuration" in given:
        if not isinstance(given["configuration"], str) or not given["configuration"]:
            _bad("context.configuration is not text of 1 to 2,000 characters")
        context_["configuration"] = given["configuration"][:pick_reading.MAX_CONFIGURATION]
    if "configuration_unfilled" in given:
        if given["configuration_unfilled"] is not True:
            _bad("context.configuration_unfilled is not true")
        context_["configuration_unfilled"] = True
    if "server" in given:
        if not is_onshape_origin(given["server"], extra_origin):
            _bad("context.server does not pass the rule for an Onshape host")
        context_["server"] = given["server"]
    where = place_of(context_)
    if "document_id" not in context_ or "element_id" not in context_ or where is None:
        _bad("the panel context is not usable: it needs a document, an element and a "
             "workspace or version")
    return {"context": context_, "pick": pick, "pick_number": number,
            "message_id": None if message_id is None else message_id[:MAX_MESSAGE_ID]}


def may_follow(url, api_url):
    """Whether a redirect of the export is followed to `url`: only to `https`, or to
    Onshape's interface's own origin as the front server's setting names it (the fake
    Onshape's, on one machine, which is plain HTTP)."""
    return urlsplit(url).scheme == "https" or origin_of(url) == origin_of(api_url)


def takeable(url):
    """Whether a redirect's address can be followed at all: one the HTTP client reads, with
    no control character, no backslash and no user part (`someone@host`), each of which
    readers disagree about, so that the host the token rule judges is the host asked."""
    if any(ord(c) < 0x21 or ord(c) == 0x7f for c in url) or "\\" in url:
        return False
    try:
        parsed = httpx.URL(url)
        parts = urlsplit(url)
        parts.port  # noqa: B018 - raises ValueError for a port out of range
    except (httpx.InvalidURL, ValueError):
        return False
    return not parsed.userinfo and "@" not in parts.netloc and bool(parts.hostname)


def token_may_go(url, api_url):
    """Whether the user's token goes with a hop to `url`: only to an `https` host under
    `onshape.com`, or to Onshape's interface's own origin as the setting names it. Any other
    host is asked without it (SEEN Sun 2026-12-06: the export's redirect pointed to
    `cad-usw2.onshape.com/modelexport`, which took the token; BELIEVED: a host elsewhere,
    such as a store of files, would not want it)."""
    parts = urlsplit(url)
    return (parts.scheme == "https" and is_onshape_host(parts.hostname)) \
        or origin_of(url) == origin_of(api_url)


def place_of(context_):
    """(`w` or `v`, its id): `workspace_or_version` with `workspace_or_version_id` when
    both are present; else `workspace_id`, as a workspace; else `version_id`, as a version;
    else None."""
    if "workspace_or_version" in context_ and "workspace_or_version_id" in context_:
        return context_["workspace_or_version"], context_["workspace_or_version_id"]
    if "workspace_id" in context_:
        return "w", context_["workspace_id"]
    if "version_id" in context_:
        return "v", context_["version_id"]
    return None


class _Read:
    """One pick being read, however many requests carry it: its end, and then its answer (the
    bytes and headers) or its failure; the identity its renewal made, if any; whether a request
    took its end."""

    def __init__(self, started):
        self.done = threading.Event()
        self.started = started
        self.answer = None
        self.error = None
        self.renewed = None
        self.taken = False


class Reads:
    """The picks being read, by (user, page id, message id, pick number): a request of a pick
    already being read joins it, and a read that ended while no request waited is kept for the
    next repeat, at most `READ_KEPT_S` and `READS_KEPT` of them, until one takes it."""

    def __init__(self, clock):
        self._clock = clock
        self._reads = {}
        self._lock = threading.Lock()

    def join_or_start(self, key, start):
        """(the read of `key`, whether this call started it): `start(read)` begins a new one."""
        now = self._clock.now()
        with self._lock:
            for old in [k for k, r in self._reads.items()
                        if r.taken or (r.done.is_set() and now - r.started >= READ_KEPT_S)]:
                del self._reads[old]
            read = self._reads.get(key)
            if read is not None:
                return read, False
            read = self._reads[key] = _Read(now)
            while len(self._reads) > READS_KEPT:
                del self._reads[next(iter(self._reads))]
        start(read)
        return read, True


@acts_for_group
def pick_route():
    """A pick's request: it starts the pick's read, or joins the read of the same pick under
    way, and answers within `PICK_ANSWER_WITHIN_S`: the part, the refusal, or, the read going
    on, `onshape.still_reading`, after which the page sends the same pick again."""
    ctx = context()
    identity = signed_in()
    group = current_group(identity)
    from .answers import body_up_to, json_body
    raw = body_up_to(MAX_PICK_REQUEST_BYTES, f"POST {PATH}")
    form = checked_form(json_body(raw), ctx["settings"].onshape_extra_origin)
    page_id = request_page_id(request.headers)
    app = current_app._get_current_object()
    key = (identity.user_id, page_id, form["message_id"], form["pick_number"])

    def start(read):
        pick = Pick(ctx, identity, group, form, page_id)
        threading.Thread(target=_read_pick, args=(app, pick, identity, read), daemon=True,
                         name="pick-read").start()

    read, _started = ctx["pick_reads"].join_or_start(key, start)
    finished = read.done.is_set() or ctx["clock"].sleep(PICK_ANSWER_WITHIN_S, read.done)
    if read.renewed is not None:
        # the answer sets the cookie with the new pair (identity.extend_cookie)
        g.penguin_identity = read.renewed
        g.penguin_extend = read.renewed
    if not finished:
        raise FrontError("onshape.still_reading",
                         f"pick {form['pick_number']}: still being read after "
                         f"{PICK_ANSWER_WITHIN_S} s; the page sends it again to wait for it",
                         headers={"Retry-After": "1"})
    read.taken = True
    if read.error is not None:
        raise read.error
    data, headers = read.answer
    response = Response(data, 200, content_type="application/octet-stream")
    response.headers.update(headers)
    return response


def _read_pick(app, pick, identity, read):
    """The read of one pick, in a thread of its own, ending its line whatever its end. The
    user's Onshape tokens, as handed in and as renewed, are held in hand for the Sentry gate,
    which knows a request's own tokens only inside it."""
    def tokens():
        held = []
        for who in (identity, pick.calls.identity):
            values = getattr(who, "tokens", None)
            if isinstance(values, dict):
                held.extend(values.values())
        return held

    with app.app_context(), sentry.holding(tokens):
        # What the request knew of whose work this is, for the lines written here.
        g.penguin_identity, g.penguin_group = identity, pick.group
        try:
            response = pick.make()
            read.answer = (response.get_data(), {name: response.headers[name] for name in
                                                 (NAME_HEADER, UNITS_HEADER, SHA_HEADER)})
            pick.end("part")
        except FrontError as exc:
            read.error = exc
            pick.end(exc.code)
        except Exception as exc:  # noqa: BLE001 - raised again in the request that takes it
            read.error = exc
            pick.end("front.unexpected")
        finally:
            if pick.calls.identity is not identity:
                read.renewed = pick.calls.identity
            read.done.set()
            pick.ctx["clock"].wake()


class Pick:
    """One pick being made into a part, and what its line will hold."""

    def __init__(self, ctx, identity, group, form, page_id):
        self.ctx = ctx
        self.identity = identity
        self.group = group
        self.form = form
        self.page_id = page_id
        self.started = ctx["clock"].now()
        self.deadline = self.started + PICK_BOUND_S
        self.calls = UserCalls(ctx, identity, page_id=page_id, pick_number=form["pick_number"])
        self.name = None
        self.kept = []
        self.line = {"element_kind": None, "read": {"part_id_from": None, "path_from": None},
                     "part": None, "units": None, "units_why": None, "second_route": None}
        self.definition_status = None
        context_ = form["context"]
        self.document_id = context_["document_id"]
        self.wvm, self.wvm_id = place_of(context_)
        self.element_id = context_["element_id"]
        self.configuration = context_.get("configuration")

    # The line.

    def end(self, outcome):
        pick_text = json.dumps(self.form["pick"], separators=(",", ":"))
        line = {**({"page_id": self.page_id} if self.page_id else {}),
                "user_key": self.identity.user_id, "group": self.group,
                "pick_number": self.form["pick_number"], "message_id": self.form["message_id"],
                "context": self.form["context"], "pick": pick_text[:PICK_LINE_CHARS],
                "pick_cut": len(pick_text) > PICK_LINE_CHARS, "outcome": outcome,
                **self.line,
                "configuration_unfilled": self.form["context"].get("configuration_unfilled",
                                                                   False),
                "calls": self.calls.calls, "kept": self.kept,
                "ms": round((self.ctx["clock"].now() - self.started) * 1000)}
        self.ctx["log"].write("pick", **line)

    def refuse(self, code, why, headers=None):
        raise FrontError(code, f"pick {self.form['pick_number']}: {why}", name=self.name,
                         headers=headers)

    # Making the part.

    def make(self):
        user = self.identity.user_id
        wait = self.ctx["picks"].take(user)
        if wait is not None:
            raise FrontError("front.too_many_requests",
                             f"more than {PICKS_PER_MINUTE} picks in a minute from this user",
                             headers={"Retry-After": str(wait)})
        if self.identity.tokens is None or self.ctx["onshape"] is None:
            why = ("the development identity holds no tokens" if self.identity.tokens is None
                   else "signing in with Onshape is not set up on this front server")
            self.refuse("onshape.export_failed", f"no call was made: {why}")
        part_id, part_from, path, path_from = pick_reading.read_pick(self.form["pick"])
        self.line["read"] = {"part_id_from": part_from, "path_from": path_from}
        if part_id is None:
            keys = ", ".join(sorted(str(k) for k in self.form["pick"])) or "none"
            self.refuse("onshape.pick_unreadable",
                        f"no row of the reader's table finds a part id in the pick; its keys "
                        f"are {keys}. A fault to fix: correct the table from the pick's line.")
        kind = self.element_kind()
        if kind == PART_STUDIO:
            source = self.in_part_studio(part_id)
        elif kind == ASSEMBLY:
            if path is None:
                keys = ", ".join(sorted(str(k) for k in self.form["pick"]))
                self.refuse("onshape.pick_unreadable",
                            f"no row of the reader's table finds an occurrence path in a pick "
                            f"in an Assembly; its keys are {keys}. A fault to fix: correct the "
                            "table from the pick's line.")
            source = self.in_assembly(path)
        else:
            self.refuse("onshape.pick_unreadable",
                        f"element {self.element_id} is a {kind!r}, neither a Part Studio nor "
                        "an Assembly")
        units = self.units()
        data = self.export(source, units)
        return self.answer(data, units)

    def _key(self, *rest):
        return (self.identity.user_id, self.document_id, self.wvm, self.wvm_id) + rest

    def json_call(self, step, path, query=None):
        """One call that answers JSON, through the user's calls: (its JSON, the bytes of the
        answer), or the refusal its answer makes. A `5xx` to the definition is
        `_DefinitionUnanswered`, which takes the second route."""
        answer = self.ask(step, path, query=query, timeout_s=CALL_TIMEOUT_S)
        if step == "definition" and answer.status >= 500:
            raise _DefinitionUnanswered(answer.status)
        self.refuse_status(step, answer)
        if answer.too_large:
            self.refuse("onshape.pick_unreadable",
                        f"the {step} call answered more than {onshape.MAX_JSON_BYTES:,} "
                        "bytes; reading stopped")
        body = answer.json()
        if body is None:
            self.refuse("onshape.pick_unreadable",
                        f"the {step} call answered {answer.status} with no JSON")
        return body, len(answer.body)

    def ask(self, step, target, *, timeout_s, **kwargs):
        """A call within the pick's 60 seconds."""
        left = self.deadline - self.ctx["clock"].now()
        if left <= 0:  # pragma: no cover - the check after each call meets it first
            self.too_long(f"before the {step} call")
        try:
            answer = self.calls.ask(target, step=step, timeout_s=min(left, timeout_s),
                                    keep_answer=True, **kwargs)
        except OnshapeUnreachable as exc:
            if exc.bad_location:
                self.refuse("onshape.export_failed",
                            f"the {step} call was redirected to an address that cannot be "
                            "followed")
            if exc.timed_out and left <= timeout_s:
                self.too_long(f"in the {step} call, which timed out")
            self.refuse("onshape.unreachable", f"the {step} call: {exc}")
        except RenewalUnreachable as exc:
            self.refuse("onshape.unreachable", f"the renewal of the tokens: {exc}")
        if self.ctx["clock"].now() >= self.deadline:
            self.too_long(f"in the {step} call")
        return answer

    def too_long(self, where):
        self.refuse("onshape.took_too_long",
                    f"its calls passed {PICK_BOUND_S} s together, {where}")

    def refuse_status(self, step, answer, hop=None, label=None):
        """The refusal of an answer that is not a success (contracts/onshape-front-server.md,
        "The refusals"); `label` names the call in the detail, else "the <step> call"."""
        status = answer.status
        if 200 <= status < 300:
            return
        at = f" at hop {hop}" if hop is not None else ""
        why = f"the {label or step + ' call'} answered {status}{at}"
        if status == 402:
            self.refuse("onshape.allowance_spent", why)
        if status == 429:
            given = answer.headers.get("Retry-After", "")
            wait = given if given.isdigit() and 1 <= int(given) <= 300 else "5"
            self.refuse("onshape.asked_too_often", f"{why} with Retry-After {given or 'none'}",
                        headers={"Retry-After": wait})
        if status >= 500:
            self.refuse("onshape.unreachable", why)
        if status == 403 or (status == 404 and step in ("kind", "parts", "definition")):
            self.refuse("onshape.document_not_readable", why)
        self.refuse("onshape.export_failed", why)

    def element_kind(self):
        key = self._key(self.element_id)
        memory = self.ctx["onshape_memory"]

        def fetch():
            body, _size = self.json_call(
                "kind", f"/documents/d/{self.document_id}/{self.wvm}/{self.wvm_id}/elements",
                {"elementId": self.element_id})
            try:
                found = pick_reading.element_kind(body, self.element_id)
            except Unusable as exc:
                self.refuse("onshape.pick_unreadable", str(exc))
            if found is None:
                self.refuse("onshape.pick_unreadable",
                            f"the list of elements does not name element {self.element_id}")
            memory.put("kind", key, found)
            return found

        kind, kept = memory.shared("kind", key, fetch)
        if kept:
            self.kept.append("kind")
        self.line["element_kind"] = kind[:40]
        return kind

    def _kept_or_asked(self, table, key, step, path, query):
        """(the answer, whether it came from memory); one call for picks asking at once."""
        memory = self.ctx["onshape_memory"]

        def fetch():
            if step == "definition":
                self._definition_known_failing()
            body, size = self.json_call(step, path, query)
            memory.put(table, key, body, size)
            return body

        return memory.shared(table, key, fetch)

    # An assembly's definition that answered `5xx`, remembered: for the element at the
    # click's workspace microversion (or the version the panel is at) as long as the front
    # server runs, else for `KEPT_S`.

    def _definition_fails_key(self):
        microversion = self.form["pick"].get("workspaceMicroversionId")
        if self.wvm == "w" and not (isinstance(microversion, str) and microversion):
            return "definition_fails_recent", self._key(self.element_id, self.configuration)
        return "definition_fails", self._key(self.element_id, self.configuration,
                                             microversion if self.wvm == "w" else None)

    def _definition_known_failing(self):
        """Raises `_DefinitionUnanswered` when the definition is remembered failing."""
        table, key = self._definition_fails_key()
        status = self.ctx["onshape_memory"].get(table, key)
        if status is not None:
            self.kept.append("definition_fails")
            raise _DefinitionUnanswered(status)

    def _remember_definition_fails(self, status):
        if "definition_fails" not in self.kept:
            table, key = self._definition_fails_key()
            self.ctx["onshape_memory"].put(table, key, status)

    def _found_in(self, table, key, path, query, read):
        """(the answer, what `read` found in it): a kept answer in which `read` finds nothing
        is asked for again, once. An answer of a shape `read` cannot use is
        `onshape.pick_unreadable`."""
        body, kept = self._kept_or_asked(table, key, table, path, query)
        try:
            found = read(body)
            if found is None and kept:
                self.ctx["onshape_memory"].put(table, key, None)
                body, kept = self._kept_or_asked(table, key, table, path, query)
                found = read(body)
        except Unusable as exc:
            self.refuse("onshape.pick_unreadable", str(exc))
        if kept:
            self.kept.append(table)
        return body, found

    def _configured(self, query, configuration):
        return {**query, **({"configuration": configuration} if configuration else {})}

    def in_part_studio(self, part_id):
        key = self._key(self.element_id, self.configuration)
        path = f"/parts/d/{self.document_id}/{self.wvm}/{self.wvm_id}/e/{self.element_id}"
        query = self._configured({}, self.configuration)
        _body, part = self._found_in("parts", key, path, query,
                                     lambda body: pick_reading.part_in_studio(body, part_id))
        if part is None:
            self.refuse("onshape.pick_unreadable",
                        f"part {part_id} is not in the Part Studio's list of parts. A fault "
                        "to fix if Onshape lists it: compare the pick's line with the list.")
        self.name = part["name"][:MAX_NAME]
        if part["body_type"] != SOLID:
            self.refuse("onshape.not_a_solid",
                        f"part {part_id} has bodyType {str(part['body_type'])[:40]}")
        return {"part_id": part_id, "document_id": self.document_id, "wvm": self.wvm,
                "wvm_id": self.wvm_id, "element_id": self.element_id,
                "link_document_id": None, "configuration": self.configuration,
                "configuration_kind": "panel" if self.configuration else "none"}

    def in_assembly(self, path):
        key = self._key(self.element_id, self.configuration)
        api = f"/assemblies/d/{self.document_id}/{self.wvm}/{self.wvm_id}/e/{self.element_id}"
        query = self._configured({}, self.configuration)
        try:
            definition, instance = self._found_in("definition", key, api, query,
                                                  lambda body: pick_reading.walk(body, path))
        except _DefinitionUnanswered as exc:
            self._remember_definition_fails(exc.status)
            return self.by_bill_of_materials(path, exc.status)
        if instance is None or not isinstance(instance.get("partId"), str):
            self.path_not_followed(definition, path, "the assembly's definition")
        return self.of_instance(definition, instance, path,
                                (self.document_id, self.wvm, self.wvm_id))

    def path_not_followed(self, definition, path, where):
        """The refusal of a path the definition does not lead to a part along: clicking again
        cannot help, so its own code; the line's `walk` says where the walk stopped."""
        trace = pick_reading.walk_trace(definition, path)
        self.line["walk"] = trace
        self.refuse("onshape.path_not_followed",
                    f"the occurrence path {' > '.join(path)} names no instance of a part in "
                    f"{where}; the walk stopped after {trace['matched']} of {len(path)} ids")

    def of_instance(self, definition, instance, path, home):
        """The source of the part of `instance`, found in `definition` by `path`; `home` is
        the place of the document the definition was read at."""
        part_id = instance["partId"]
        self.name = pick_reading.instance_name(instance, part_id)[:MAX_NAME]
        if instance.get("isStandardContent") is True:
            self.refuse("onshape.standard_content",
                        f"instance {path[-1]} has isStandardContent true")
        body_type = pick_reading.body_type_in_definition(definition, instance)
        if body_type is not None and body_type != SOLID:
            self.refuse("onshape.not_a_solid",
                        f"instance {path[-1]}'s part has bodyType {str(body_type)[:40]}")
        try:
            source = pick_reading.instance_source(instance, *home)
        except Unusable as exc:
            self.refuse("onshape.pick_unreadable", str(exc))
        if source["document_id"].lower() != self.document_id.lower():
            # A part of another document than the open one is reached through it, as the
            # linked parts of the definition are.
            source["link_document_id"] = self.document_id
        return {**source, "configuration_kind": "instance" if source["configuration"]
                else "none"}

    # The second route: the bill of materials, when the definition answers `5xx`.

    def by_bill_of_materials(self, path, status):
        """The source of the part `path` names, found through the assembly's bill of
        materials, top level (`bom`), and for a sub-assembly its own definition
        (`sub_definition`). Every failure of either step is `onshape.pick_unreadable` naming
        the step; the pick's time bound and the sign-in are as for any call."""
        route = self.line["second_route"] = {"definition_status": status, "row": None,
                                             "failed_step": None, "bom_tries": 0}
        self.definition_status = status
        self.deadline = self.started + SECOND_ROUTE_BOUND_S
        api = f"/assemblies/d/{self.document_id}/{self.wvm}/{self.wvm_id}/e/{self.element_id}"
        query = self._configured(dict(BOM_QUERY), self.configuration)
        _bom, row = self._route_found("bom", self._key(self.element_id, self.configuration),
                                      api + "/bom", query,
                                      lambda body: pick_reading.bom_row(body, path[0]))
        if row is None:
            self.route_failed("bom", f"no row stands for instance {path[0]}")
        route["row"] = row["kind"]
        if row["kind"] == "part":
            self.name = row["name"][:MAX_NAME]
        if row["standard_content"]:
            self.refuse("onshape.standard_content",
                        f"the row of instance {path[0]} has isStandardContent true")
        if row["kind"] == "part":
            if len(path) != 1:
                self.route_failed("bom", f"the row of instance {path[0]} is a part, and the "
                                         "path goes on below it")
            source = {"part_id": row["part_id"], "element_id": row["element_id"],
                      "configuration": row["configuration"], **self._place_of_row(row)}
            return {**source, "configuration_kind": "instance" if source["configuration"]
                    else "none"}
        if len(path) == 1:
            self.route_failed("bom", f"the row of instance {path[0]} is a sub-assembly, not "
                                     "a part")
        place = self._place_of_row(row)
        sub_api = (f"/assemblies/d/{place['document_id']}/{place['wvm']}/{place['wvm_id']}"
                   f"/e/{row['element_id']}")
        sub_query = self._configured({}, row["configuration"])
        if place["link_document_id"]:
            sub_query["linkDocumentId"] = place["link_document_id"]
        sub_key = (self.identity.user_id, place["document_id"], place["wvm"], place["wvm_id"],
                   row["element_id"], row["configuration"], place["link_document_id"])
        definition, instance = self._route_found(
            "sub_definition", sub_key, sub_api, sub_query,
            lambda body: pick_reading.walk(body, path[1:]))
        if instance is None or not isinstance(instance.get("partId"), str):
            self.line["second_route"]["failed_step"] = "sub_definition"
            self.path_not_followed(definition, path[1:], "the sub-assembly's definition")
        try:
            return self.of_instance(definition, instance, path,
                                    (place["document_id"], place["wvm"], place["wvm_id"]))
        except FrontError as exc:
            if exc.code != "onshape.pick_unreadable":
                raise
            self.route_failed("sub_definition", exc.report["detail"].split(": ", 1)[-1])

    def _place_of_row(self, row):
        """Where a row's source is read: the open document's place when the row is of it,
        else the row's own, reached through the open document."""
        if row["document_id"].lower() == self.document_id.lower():
            return {"document_id": self.document_id, "wvm": self.wvm, "wvm_id": self.wvm_id,
                    "link_document_id": None}
        return {"document_id": row["document_id"], "wvm": row["wvm"],
                "wvm_id": row["wvm_id"], "link_document_id": self.document_id}

    def route_failed(self, step, why):
        self.line["second_route"]["failed_step"] = step
        self.refuse("onshape.pick_unreadable",
                    f"the definition answered {self.definition_status}, and the second route "
                    f"failed at its {step} step: {why}")

    def _route_found(self, step, key, path, query, read):
        """`_found_in` for a step of the second route, kept in the table named by the step:
        a kept answer in which `read` finds nothing is asked for again, once; any failure is
        `route_failed`."""
        memory = self.ctx["onshape_memory"]

        def asked():
            body, size = self._route_call(step, path, query)
            memory.put(step, key, body, size)
            return body

        def found_in(body):
            try:
                return read(body)
            except Unusable as exc:
                self.route_failed(step, str(exc))

        body, kept = memory.shared(step, key, asked)
        found = found_in(body)
        if found is None and kept:
            memory.put(step, key, None)
            body, kept = memory.shared(step, key, asked)
            found = found_in(body)
        if kept:
            self.kept.append(step)
        return body, found

    def _route_call(self, step, path, query):
        """(the JSON, its bytes) of one call of the second route. The bill of materials is
        tried `retrying.BOM_TRIES` times on the policy's waits while it gives no answer or
        answers `5xx`, within the route's bound; its tries spent are `onshape.took_too_long`,
        which the page does not try again. A sub-assembly's definition that gives no answer
        is `onshape.unreachable`, which the page tries again (the bill of materials kept).
        Any other failure is `route_failed`."""
        tries = retrying.BOM_TRIES if step == "bom" else 1
        timeout_s = BOM_TIMEOUT_S if step == "bom" else SUB_DEFINITION_TIMEOUT_S
        waits = retrying.Waits()
        for attempt in range(1, tries + 1):
            if step == "bom":
                self.line["second_route"]["bom_tries"] = attempt
            try:
                answer = self.ask(step, path, query=query, timeout_s=timeout_s)
                why = None if answer.status < 500 else f"it answered {answer.status}"
            except FrontError as exc:
                if exc.code == "onshape.took_too_long":
                    self.line["second_route"]["failed_step"] = step
                    raise
                if exc.code not in ("onshape.unreachable", "onshape.export_failed"):
                    raise
                why = "no answer from Onshape"
            if why is None:
                break
            if attempt == tries:
                self.line["second_route"]["failed_step"] = step
                if step == "bom":
                    self.refuse("onshape.took_too_long",
                                f"the definition answered {self.definition_status}, and the "
                                f"bill of materials gave no usable answer in {tries} tries, "
                                f"each waiting {BOM_TIMEOUT_S} s: {why}")
                if why == "no answer from Onshape":
                    self.refuse("onshape.unreachable",
                                f"the definition answered {self.definition_status}, and the "
                                f"second route's {step} call gave no answer in "
                                f"{timeout_s} s")
                self.route_failed(step, why)
            wait = waits.take()
            if self.ctx["clock"].now() + wait >= self.deadline:
                self.line["second_route"]["failed_step"] = step
                self.too_long(f"waiting to try the {step} call again")
            self.ctx["onshape_pause"](wait)
        if not 200 <= answer.status < 300:
            self.route_failed(step, f"it answered {answer.status}")
        body = None if answer.too_large else answer.json()
        if body is None:
            self.route_failed(step, f"it answered {answer.status} with no JSON it could read "
                                    "whole")
        return body, len(answer.body)

    def units(self):
        """The document's units; any failure but `402` gives millimetres, with the reason."""
        key = self._key()
        memory = self.ctx["onshape_memory"]

        def fetch():
            try:
                answer = self.ask("units", f"/documents/d/{self.document_id}/{self.wvm}/"
                                           f"{self.wvm_id}/unitinfo", timeout_s=CALL_TIMEOUT_S)
            except FrontError as exc:
                if exc.code != "onshape.unreachable":
                    raise
                answer = None
            if answer is not None and answer.status == 402:
                self.refuse_status("units", answer)
            if answer is None or not 200 <= answer.status < 300:
                return "mm", "failed"
            found = pick_reading.units_of(answer.json())
            memory.put("units", key, found)
            return found

        # shared with picks at once, a failed read's millimetres included
        (units, why), kept = memory.shared("units", key, fetch)
        if kept:
            self.kept.append("units")
        self.line["units"], self.line["units_why"] = units, why
        return units

    def export(self, source, units):
        part = {"name": self.name, "part_id": source["part_id"],
                "document_id": source["document_id"], "wvm": source["wvm"],
                "wvm_id": source["wvm_id"], "element_id": source["element_id"],
                "link_document_id": source["link_document_id"],
                "configuration": source["configuration_kind"]}
        self.line["part"] = part
        path = (f"/parts/d/{source['document_id']}/{source['wvm']}/{source['wvm_id']}/e/"
                f"{source['element_id']}/partid/{quote(source['part_id'], safe='')}/stl")
        query = {"mode": "binary", "units": EXPORT_UNITS[units],
                 "chordTolerance": CHORD_TOLERANCE, "angleTolerance": ANGLE_TOLERANCE}
        query = self._configured(query, source["configuration"])
        if source["link_document_id"]:
            query["linkDocumentId"] = source["link_document_id"]
        url = self.ctx["onshape"].api_url + path
        answer = self.ask("export", path, query=query, hop=0, accept=EXPORT_ACCEPT,
                          timeout_s=EXPORT_TIMEOUT_S, max_bytes=MAX_STL_BYTES)
        hop = 0
        while 300 <= answer.status < 400:
            location = answer.location()
            if not location:
                self.refuse("onshape.export_failed",
                            f"the export of part {source['part_id']} answered "
                            f"{answer.status} at hop {hop} with no address")
            if hop >= MAX_REDIRECTS:
                self.refuse("onshape.export_failed",
                            f"the export of part {source['part_id']} was redirected more "
                            f"than {MAX_REDIRECTS} times")
            hop += 1
            url = urljoin(url, location)
            api_url = self.ctx["onshape"].api_url
            if not takeable(url):
                self.refuse("onshape.export_failed",
                            f"the export of part {source['part_id']} was redirected at hop "
                            f"{hop} to an address that cannot be followed")
            if not may_follow(url, api_url):
                self.refuse("onshape.export_failed",
                            f"the export of part {source['part_id']} was redirected at hop "
                            f"{hop} to an address that is not https")
            answer = self.ask("download", url, hop=hop, accept=EXPORT_ACCEPT,
                              authorised=token_may_go(url, api_url),
                              timeout_s=EXPORT_TIMEOUT_S, max_bytes=MAX_STL_BYTES)
        step = "export" if hop == 0 else "download"
        if answer.status == 401:
            self.refuse("onshape.export_failed",
                        f"the {step} of part {source['part_id']} answered 401 at hop {hop}")
        self.refuse_status(step, answer, hop, label=f"{step} of part {source['part_id']}")
        if answer.too_large:
            self.refuse("onshape.part_too_detailed",
                        f"the export of part {source['part_id']} passed {MAX_STL_BYTES:,} "
                        f"bytes at hop {hop}; reading stopped")
        triangles = pick_reading.stl_triangles(answer.body)
        if triangles is None:
            self.refuse("onshape.export_failed",
                        f"the export of part {source['part_id']} gave {len(answer.body):,} "
                        "bytes that are not a binary STL")
        self.line["triangles"] = triangles
        return answer.body

    def answer(self, data, units):
        digest = hashlib.sha256(data).hexdigest()
        self.line.update(bytes=len(data), sha256=digest,
                         sha256_after_header=hashlib.sha256(
                             data[pick_reading.STL_HEADER:]).hexdigest())
        response = Response(data, 200, content_type="application/octet-stream")
        response.headers[NAME_HEADER] = quote(self.name, safe="")
        response.headers[UNITS_HEADER] = units
        response.headers[SHA_HEADER] = digest
        return response
