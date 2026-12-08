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
three days; and the relay is handed its id, name, size, SHA-256, one-line description and
what the plate needs (`plate_needs`, from the summary kept with the sliced file's details),
with the filament source the page named, checked to be of one of its two forms first.
`GET /api/printer?slice=<id>` hands the relay what that plate needs, found as a send finds
it but never refusing the status, writing nothing and storing nothing afresh.

The requests are offered only when the front server has a relay (`relay_package`); without
one they are `404` `front.no_such_request`, as before phase 5.
"""

import hashlib
import json
import math
import re

from flask import Response, request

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
    app.add_url_rule("/api/printer/connection-change", "printer_connection_change",
                     connection_change, methods=["POST"])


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
    """The request's `field`, a string in a body that is a JSON object, or `400`."""
    return _body_with(field)[field]


def _body_with(field):
    """The request's body, a JSON object whose `field` is a string, or `400`."""
    body = json_body()
    if not isinstance(body, dict):
        raise FrontError("front.bad_request", "the body is not a JSON object")
    if not isinstance(body.get(field), str):
        raise FrontError("front.bad_request", f"the body's {field!r} is missing or not a "
                                              "string")
    return body


def _is_integer(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _print_from(body):
    """The send's filament source (contracts/wizard-front-server.md, "The send names its
    filament source"): None when the body names none, else a place of exactly one of the two
    forms, `{"kind": "external"}` or `{"kind": "ams", "unit": <int>, "slot": <int>}`; any
    other, `null` included, is `400` before the relay is called, so that the relay stores only
    those two. Whether the unit and the slot exist is the relay's to judge."""
    if "print_from" not in body:
        return None
    place = body["print_from"]
    if isinstance(place, dict):
        if place.keys() == {"kind"} and place["kind"] == "external":
            return {"kind": "external"}
        if place.keys() == {"kind", "unit", "slot"} and place["kind"] == "ams" and \
                _is_integer(place["unit"]) and _is_integer(place["slot"]):
            return {"kind": "ams", "unit": place["unit"], "slot": place["slot"]}
    raise FrontError("front.bad_request", "the body's 'print_from' is neither "
                                          '{"kind": "external"} nor {"kind": "ams", "unit": '
                                          '<integer>, "slot": <integer>}')


# What the plate needs (contracts/relay-caller.md, `send`; contracts/sliced-file.md).

#: The fields of a sliced file's summary that say what the plate needs: the three of the
#: material and the nozzle, and the filament profile's id and short name (absent from a sliced
#: file of before they were written, which the relay then compares by material alone).
NEEDS_FIELDS = ("material", "nozzle_diameter_mm", "nozzle_flow", "filament_id",
                "filament_profile")
#: The most characters of a material, of a filament profile's id and of its name the relay is
#: given.
MATERIAL_CHARS, FILAMENT_ID_CHARS, FILAMENT_PROFILE_CHARS = 16, 16, 64
#: The flows a plate may need.
FLOWS = ("standard", "high_flow")


def _readable(field, value):
    if field == "material":
        return isinstance(value, str) and len(value) <= MATERIAL_CHARS
    if field == "filament_id":
        return isinstance(value, str) and len(value) <= FILAMENT_ID_CHARS
    if field == "filament_profile":
        return isinstance(value, str) and len(value) <= FILAMENT_PROFILE_CHARS
    if field == "nozzle_diameter_mm":
        return isinstance(value, (int, float)) and not isinstance(value, bool) and \
            math.isfinite(value) and value > 0
    return isinstance(value, str) and value in FLOWS


def plate_needs(summary, log, **where):
    """The relay's `PlateNeeds` from a sliced file's summary, or None when the summary holds
    none of its fields (a sliced file of before they were written). A field missing or
    `null` is None; one of the wrong type is None too, with a line `plate_needs_unreadable`
    naming the field, never a failure: the sliced file is still good."""
    if not isinstance(summary, dict) or not any(f in summary for f in NEEDS_FIELDS):
        return None
    read = {}
    for field in NEEDS_FIELDS:
        value = summary.get(field)
        if value is not None and not _readable(field, value):
            log.write("plate_needs_unreadable", field=field,
                      why=f"a {type(value).__name__} not of the contract's form", **where)
            value = None
        read[field] = value
    return context()["relay_package"].PlateNeeds(**read)


def _plate_for_status(who, job):
    """What the slice job's sliced plate needs, for the printer's status asked with `slice`:
    found among the asker's sliced files of the current group as a send finds it, finished
    and within its keeping. None, the status then answered as without `slice`, for any slice
    job that cannot be sent; never a refusal of the status, and nothing written or stored
    afresh. A plate whose summary says nothing of its needs is three Nones, so that the relay
    still gives its verdict."""
    ctx = context()
    bucket, log = ctx["state_bucket"], ctx["log"]
    if not _ID.fullmatch(job):
        return None
    try:
        record = sliced.read(bucket, who.user_key, job, log)
    except BucketUnavailable as exc:
        log.write("plate_needs_unread", user_key=who.user_key, group=who.group, slice=job,
                  why=str(exc))
        return None
    if record is None or record.get("state") != "stored" or \
            record.get("group") not in (None, who.group):
        return None
    use = ctx["keeping"].use(record)
    if sliced.due(record, ctx["clock"].now(), use):
        return None
    return plate_needs(record.get("summary"), log, user_key=who.user_key, group=who.group,
                       slice=job) or ctx["relay_package"].PlateNeeds(
        material=None, nozzle_diameter_mm=None, nozzle_flow=None)


# The requests.

@acts_for_group
def status():
    """`GET /api/printer`, and with `slice` the printer's status for that sliced plate."""
    who = asker()
    job = request.args.get("slice")
    plate = None if job is None else _plate_for_status(who, job)
    if plate is None:
        return answered(call("printer", who))
    return answered(call("printer", who, plate))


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


#: The connection values a change may hold, and the longest of each the front server reads.
CONNECTION_VALUES = ("access_code", "address")
CONNECTION_VALUE_CHARS = 256
#: A connection change's id, and the most seconds since the user pressed Save a change sent
#: again may name.
_CHANGE_ID = re.compile(r"c[0-9a-f]{16}")
ENTERED_AGE_MAX_S = 600


def _connection_change_body():
    """The body of `POST /api/printer/connection-change` as the relay's call takes it:
    `(printer, values, change, entered_age_s)`, or `400` `front.bad_request`. No detail holds
    any part of `values`: each names the fault only."""
    body = json_body()
    if not isinstance(body, dict):
        raise FrontError("front.bad_request", "the body is not a JSON object")
    if not isinstance(body.get("printer"), str):
        raise FrontError("front.bad_request", "the body's 'printer' is missing or not a string")
    values = body.get("values")
    if not isinstance(values, dict) or not values or \
            not set(values) <= set(CONNECTION_VALUES):
        raise FrontError("front.bad_request",
                         "the body's 'values' is not an object holding 'access_code', "
                         "'address' or both, and nothing else")
    for name in CONNECTION_VALUES:
        if name in values and not (isinstance(values[name], str)
                                   and len(values[name]) <= CONNECTION_VALUE_CHARS):
            raise FrontError("front.bad_request",
                             f"the body's value {name!r} is not a string of at most "
                             f"{CONNECTION_VALUE_CHARS} characters")
    change, age = body.get("id"), body.get("entered_age_s")
    if "id" in body:
        if not (isinstance(change, str) and _CHANGE_ID.fullmatch(change)):
            raise FrontError("front.bad_request",
                             "the body's 'id' is not c and sixteen hexadecimal digits")
        if not (_is_integer(age) and 0 <= age <= ENTERED_AGE_MAX_S):
            raise FrontError("front.bad_request",
                             "the body's 'entered_age_s' is missing beside 'id' or not a whole "
                             f"number from 0 to {ENTERED_AGE_MAX_S}")
        return body["printer"], dict(values), change, age
    if "entered_age_s" in body:
        raise FrontError("front.bad_request", "the body names 'entered_age_s' without 'id'")
    return body["printer"], dict(values), None, 0


@acts_for_group
def connection_change():
    """`POST /api/printer/connection-change`: a new access code, IP address or both for the
    group's paired printer, to the relay's `connection_change`, which any user of the group
    may ask. A body of another shape is `400` and never reaches the relay; no line the front
    server writes holds any part of `values`."""
    who = asker()
    printer, values, change, age = _connection_change_body()
    return answered(call("connection_change", who, printer, values, change, age))


@acts_for_group
def events(delivery):
    """`GET /api/printer/deliveries/<delivery>/events`: the delivery job's progress stream
    (`streams.delivery_stream`)."""
    return streams.delivery_stream(asker(), delivery, call)


@acts_for_group
def send():
    """`POST /api/printer/deliveries`: the front server's checks, then the relay's `send`,
    with the filament source the page named (None: the external spool)."""
    who = asker()
    body = _body_with("slice")
    print_from = _print_from(body)
    return answered(call("send", who, _sliced_file_to_send(who, body["slice"]),
                         print_from))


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
    needs = plate_needs(record.get("summary"), log, user_key=who.user_key, group=who.group,
                        slice=job)
    return ctx["relay_package"].SlicedFile(
        slice=job, user_key=who.user_key, file=record["file"],
        size_bytes=record["size_bytes"], sha256=sha256, description=description, needs=needs)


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
