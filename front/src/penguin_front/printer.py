"""The page's printer requests, from phase 5 (README-details.md, "Running the relay, from
phase 5"; contracts/wizard-front-server.md, "The printer, from phase 5";
contracts/relay-caller.md, "The calls for a page's requests").

Each request is answered by its call of the relay, with an `Asker(user_key, user_name,
group)` made from the cookie and the checked current group; the relay never sees the cookie.
The relay's `Answer` goes to the page as it is: its status, its body as JSON and its headers
(`Retry-After`), with what the front server adds to every answer, and the `error` line when
the body is an error report. Two exceptions become the front server's own reports:
`UnknownDelivery` is `404` `front.delivery_unknown` and `StoreUnavailable` `503`
`front.state_bucket_unreachable`; any other is `500` `front.unexpected` with its trace in the
log. The front server applies no limit of its own to these requests: the relay counts the
page's limits for the user. A body that is not a JSON object, or a `code` or `slice` that is
missing or not a string, is `400` `front.bad_request` before the relay is called.

A send is checked by the front server before the relay sees it (`_sliced_file_to_send`): the
slice job's sliced file must be the signed-in user's, submitted under the current group
(`404` `front.slice_unknown` otherwise, the three cases alike in status and body), finished
and stored (`409` `front.sliced_file_not_ready`) and not past its keeping (`410`
`front.sliced_file_expired`). The slice service is never asked: a slice job with no record
of a stored, expired, failed or lost sliced file is `409` while its `submitted` record or its
following says it is the user's, and `404` otherwise, so a send never answers
`front.slice_unreachable` or another code its table does not list. Unless the sliced file's `slice_use` is `live` (a repeat of the
user's own send, for which nothing is written) it is then stored afresh, which restarts R2's
three days; and the relay is handed its id, name, size, SHA-256 and one-line description.

The requests are offered only when the front server has a relay (`relay_package`); without
one they are `404` `front.no_such_request`, as before phase 5.
"""

import hashlib
import json
import re

from flask import Response

from . import asking, sliced, streams
from .answers import json_body
from .buckets import BucketUnavailable, ConditionFailed, NotFound
from .context import context
from .description import from_summary
from .errors import FrontError, PassedReport
from .identity import acts_for_group, current_group, signed_in
from .records import UnreadableRecord, read_record, write_record

_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
#: The most of an id from the browser a detail or a line holds.
_ID_CHARS = 64
#: The states of a slice job's record that `asking.reckon` answers from the state bucket
#: alone, never asking the slice service. A `failed` one would be refused the same `409`
#: without it (`asking._stored_or_refused`); it is listed so that the tuple names every such
#: state, and reckon is handed the record the send read so that it never reads another.
_ANSWERED_BY_THE_RECORD = ("stored", "expired", "failed", "lost")


def register(app):
    if app.extensions["penguin_front"]["relay"] is None:
        return
    app.add_url_rule("/api/printer", "printer_status", status, methods=["GET"])
    app.add_url_rule("/api/printer/pairing", "printer_pair", pair, methods=["POST"])
    app.add_url_rule("/api/printer/pairing", "printer_unpair", unpair, methods=["DELETE"])
    app.add_url_rule("/api/printer/deliveries", "printer_send", send, methods=["POST"])
    app.add_url_rule("/api/printer/deliveries/<delivery>", "printer_delivery", delivery,
                     methods=["GET"])
    app.add_url_rule("/api/printer/deliveries/<delivery>/events", "printer_delivery_events",
                     events, methods=["GET"])
    app.add_url_rule("/api/printer/deliveries/<delivery>/cancel", "printer_cancel", cancel,
                     methods=["POST"])
    app.add_url_rule("/api/printer/deliveries/<delivery>/stop-following",
                     "printer_stop_following", stop_following, methods=["POST"])
    app.add_url_rule("/api/printer/mine", "printer_mine", mine, methods=["GET"])
    app.add_url_rule("/api/printer/print-stop", "printer_print_stop", print_stop,
                     methods=["POST"])


# Asking the relay.

def asker():
    """The relay's `Asker` for this request: the cookie's user and the checked group."""
    identity = signed_in()
    group = current_group(identity)
    return context()["relay_package"].Asker(user_key=identity.user_id,
                                            user_name=identity.user_name, group=group)


def call(name, who, *arguments, delivery_id=None):
    """The relay's call `name` for `who`, its two exceptions turned into the front
    server's reports."""
    ctx = context()
    package = ctx["relay_package"]
    try:
        return getattr(ctx["relay"], name)(who, *arguments)
    except package.UnknownDelivery:
        # A delivery job is its group's: one of another group and one not known are alike.
        raise FrontError("front.delivery_unknown",
                         f"no delivery job {str(delivery_id)[:_ID_CHARS]} in group "
                         f"{who.group}") from None
    except package.StoreUnavailable as exc:
        raise FrontError("front.state_bucket_unreachable",
                         f"the relay's {name}: {type(exc).__name__}: {exc}") from None


def answered(answer):
    """The page's answer for the relay's `Answer`, as it is."""
    body = json.dumps(answer.body)
    headers = dict(answer.headers or {})
    report = answer.body
    if answer.status >= 400 and isinstance(report, dict) and isinstance(report.get("code"),
                                                                        str):
        raise PassedReport(answer.status, body, report, headers=headers)
    return Response(body, answer.status, mimetype="application/json", headers=headers)


def _object_with(field):
    """The request's body, a JSON object whose `field` is a string, or `400`."""
    body = json_body()
    if not isinstance(body, dict):
        raise FrontError("front.bad_request", "the body is not a JSON object")
    if not isinstance(body.get(field), str):
        raise FrontError("front.bad_request", f"the body's {field!r} is missing or not a "
                                              "string")
    return body[field]


# The requests.

@acts_for_group
def status():
    """`GET /api/printer`."""
    return answered(call("printer", asker()))


@acts_for_group
def pair():
    """`POST /api/printer/pairing`: the code as the page typed it; the relay normalises it.
    The code is never written in a line."""
    who = asker()
    code = _object_with("code")
    return answered(call("pair", who, code))


@acts_for_group
def unpair():
    """`DELETE /api/printer/pairing`."""
    return answered(call("unpair", asker()))


@acts_for_group
def delivery(delivery):  # noqa: F811 - the contract's name for the path's part
    """`GET /api/printer/deliveries/<delivery>`."""
    return answered(call("delivery", asker(), delivery, delivery_id=delivery))


@acts_for_group
def cancel(delivery):
    """`POST /api/printer/deliveries/<delivery>/cancel`."""
    return answered(call("cancel", asker(), delivery, delivery_id=delivery))


@acts_for_group
def stop_following(delivery):
    """`POST /api/printer/deliveries/<delivery>/stop-following`."""
    return answered(call("stop_following", asker(), delivery, delivery_id=delivery))


@acts_for_group
def mine():
    """`GET /api/printer/mine`."""
    return answered(call("mine", asker()))


@acts_for_group
def print_stop():
    """`POST /api/printer/print-stop`: the print the page names (`current.print`, a delivery
    job's id or a watch's id, opaque here) to the relay's `stop_print`, which any user of the
    group may ask."""
    who = asker()
    print_id = _object_with("print")
    return answered(call("stop_print", who, print_id, delivery_id=print_id))


@acts_for_group
def events(delivery):
    """`GET /api/printer/deliveries/<delivery>/events`: the delivery job's progress stream
    (`streams.delivery_stream`)."""
    return streams.delivery_stream(asker(), delivery, call)


@acts_for_group
def send():
    """`POST /api/printer/deliveries`: the front server's checks, then the relay's `send`."""
    who = asker()
    job = _object_with("slice")
    return answered(call("send", who, _sliced_file_to_send(who, job)))


# The send's own checks.

def _sliced_file_to_send(who, job):
    ctx = context()
    bucket, log = ctx["state_bucket"], ctx["log"]

    def unknown(why):
        # The three cases (another user's, another group's, not known) answer alike: the
        # detail names only what was asked; the `refused` line says which it was.
        log.write("refused", reason="slice_unknown", why=why, user_key=who.user_key,
                  group=who.group, slice=job[:_ID_CHARS], method="POST",
                  path="/api/printer/deliveries")
        return FrontError("front.slice_unknown",
                          f"no sliced file of slice {job[:_ID_CHARS]!r} for this user in "
                          f"group {who.group}")

    if not _ID.fullmatch(job):
        raise unknown("an id of another form")
    try:
        record = sliced.read(bucket, who.user_key, job, log)
    except BucketUnavailable as exc:
        raise FrontError("front.state_bucket_unreachable", str(exc)) from None
    submitted_under = record.get("group") if record is not None else \
        ctx["follower"].group_of(who.user_key, job)[1]
    if submitted_under is not None and submitted_under != who.group:
        raise unknown("a slice job of this user submitted under another group")
    state = record.get("state") if record is not None else None
    if state not in _ANSWERED_BY_THE_RECORD:
        # No sliced file stored, since every stored one has its record: decided here, never
        # by asking the slice service, so a send answers only its table's codes.
        if record is not None or ctx["follower"].whose(job) == who.user_key:
            raise FrontError("front.sliced_file_not_ready",
                             f"slice {job}: not finished, no sliced file stored")
        raise unknown("no record of a sliced file of this id for this user, and not followed")
    try:
        reckoned = asking.reckon(job, record)
    except FrontError as exc:
        if exc.code == "front.slice_unknown":
            raise unknown("no slice job of this id for this user") from None
        raise
    if reckoned.expired:
        raise FrontError("front.sliced_file_expired", reckoned.report["error"]["detail"])
    record = asking._stored_or_refused(reckoned)
    use = reckoned.use
    name = sliced.file_name(who.user_key, job)
    if not use.live:
        # Not a repeat of a live send: stored afresh, so that R2's three days count from now.
        try:
            bucket.copy_onto_itself(name)
        except NotFound:
            asking._expire(ctx, who.user_key, record, ctx["clock"].now(), "gone", use)
            raise FrontError("front.sliced_file_expired",
                             sliced.expired_detail(record, use)) from None
        except BucketUnavailable as exc:
            raise FrontError("front.state_bucket_unreachable", str(exc)) from None
    sha256 = record.get("sha256") or _sha256_once(ctx, who, record, use)
    description = record.get("description") or from_summary(record.get("summary"))
    log.write("sliced_file_sent", user_key=who.user_key, group=who.group, slice=job,
              repeat=use.live, stored_afresh=not use.live, size_bytes=record["size_bytes"])
    return ctx["relay_package"].SlicedFile(
        slice=job, user_key=who.user_key, file=record["file"],
        size_bytes=record["size_bytes"], sha256=sha256, description=description)


def _sha256_once(ctx, who, record, use):
    """The SHA-256 of a sliced file stored before phase 5, whose record holds none: read
    from the state bucket in pieces, then kept in its record (only if the record is still the
    one read, so that a record the sweep turned `expired` meanwhile is never turned back)."""
    bucket, log = ctx["state_bucket"], ctx["log"]
    job = record["slice"]
    digest = hashlib.sha256()
    try:
        with bucket.open(sliced.file_name(who.user_key, job)) as stored:
            for piece in stored.chunks():
                digest.update(piece)
    except NotFound:
        asking._expire(ctx, who.user_key, record, ctx["clock"].now(), "gone", use)
        raise FrontError("front.sliced_file_expired",
                         sliced.expired_detail(record, use)) from None
    except BucketUnavailable as exc:
        raise FrontError("front.state_bucket_unreachable", str(exc)) from None
    sha256 = digest.hexdigest()
    name = sliced.record_name(who.user_key, job)
    try:
        current, marker = read_record(bucket, name, sliced.KIND, log)
        if current.get("state") == "stored" and not current.get("sha256"):
            write_record(bucket, name, sliced.KIND, dict(current, sha256=sha256),
                         if_marker=marker)
    except (BucketUnavailable, ConditionFailed, NotFound, UnreadableRecord) as exc:
        log.write("sliced_sha256_unwritten", user_key=who.user_key, group=who.group,
                  slice=job, why=f"{type(exc).__name__}: {exc}")
    return sha256
