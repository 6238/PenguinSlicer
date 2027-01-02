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
slice job's sliced file must be the signed-in user's, whichever of their configurations it was
submitted under (`404` `front.slice_unknown` otherwise, another user's and one not known alike
in status and body), finished
and stored (`409` `front.sliced_file_not_ready`) and not past its keeping (`410`
`front.sliced_file_expired`). The slice service is never asked: a slice job with no record
of a stored, expired, failed or lost sliced file is `409` while its `submitted` record or its
following says it is the user's, and `404` otherwise, so a send never answers
`front.slice_unreachable` or another code its table does not list. Unless the sliced file's `slice_use` is `live` (a repeat of the
user's own send, for which nothing is written) it is then stored afresh, which restarts R2's
three days; the configuration it is sent in is kept in its record when it was submitted under
another (`_note_sent_under`); and the relay is handed its id, name, size, SHA-256, one-line description and
what the plate needs (`plate_needs`, from the summary kept with the sliced file's details),
with the filament source the page named, checked to be of one of its two forms first.
`GET /api/printer?slice=<id>` hands the relay what that plate needs, found as a send finds
it but never refusing the status, writing nothing and storing nothing afresh.

The requests are offered only when the front server has a relay (`relay_package`); without
one they are `404` `front.no_such_request`, as before phase 5.

The front server offers `GET /api/printers` and the six writes and the fetch of a printer's
three values of several printers, checks each body and id before the relay is called (`400`
`front.bad_request`), passes a send's `printer` on, keeps `GET /api/printer` for pages of
before, and answers `POST` and `DELETE /api/printer/pairing` `404` `front.no_such_request`.
An addition's and a connection change's typed values, and the three values fetched, are held for the rest of their request (`hold`), so that no line of the log
and nothing sent to Sentry carries them, a failure's trace included.
"""

import hashlib
import json
import math
import re

from flask import Response, g, request
from penguin_delivery_relay import PRUSA_MODELS

from . import asking, sliced, streams
from .acting import acting_now, via_now
from .answers import json_body
from .buckets import BucketUnavailable, ConditionFailed, NotFound
from .context import context
from .description import from_summary
from .errors import FrontError, PassedReport
from .identity import acts_for_group, current_group, group_not_allowed, signed_in
from .last_printer import note_sent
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
    # Also without a relay: Claude's sign-in holds its codes and tokens (claude_signin.py).
    app.teardown_request(_release_held)
    if app.extensions["penguin_front"]["relay"] is None:
        return
    app.add_url_rule("/api/printer", "printer_status", status, methods=["GET"])
    # The pairing of one printer, retired with several printers: refused like every printer
    # request, then `404`.
    app.add_url_rule("/api/printer/pairing", "printer_pair", retired, methods=["POST"])
    app.add_url_rule("/api/printer/pairing", "printer_unpair", retired, methods=["DELETE"])
    _register_several(app)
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
    app.add_url_rule("/api/printer/warning-answer", "printer_warning_answer", warning_answer,
                     methods=["POST"])
    app.add_url_rule("/api/printer/connection-change", "printer_connection_change",
                     connection_change, methods=["POST"])


def _register_several(app):
    """The routes of several printers (contracts/wizard-front-server.md, "To be built: several
    printers and other Bambu Lab models")."""
    app.add_url_rule("/api/printers", "printers_list", printers_list, methods=["GET"])
    app.add_url_rule("/api/printer/connectors", "printer_connector_pair", connector_pair,
                     methods=["POST"])
    app.add_url_rule("/api/printer/connectors/<connector>", "printer_connector_rename",
                     connector_rename, methods=["PATCH"])
    app.add_url_rule("/api/printer/connectors/<connector>", "printer_connector_remove",
                     connector_remove, methods=["DELETE"])
    app.add_url_rule("/api/printer/printers", "printer_add", printer_add, methods=["POST"])
    app.add_url_rule("/api/printer/printers/<printer>", "printer_update", printer_update,
                     methods=["PATCH"])
    app.add_url_rule("/api/printer/printers/<printer>", "printer_remove", printer_remove,
                     methods=["DELETE"])
    app.add_url_rule("/api/printer/printers/<printer>/values", "printer_values",
                     printer_values, methods=["GET"])
    app.add_url_rule("/api/printer/printers/<printer>/pictures", "printer_ask_picture",
                     ask_picture, methods=["POST"])
    app.add_url_rule("/api/printer/printers/<printer>/pictures/<picture>", "printer_picture",
                     camera_picture, methods=["GET"])


# Values the request holds: never in a line, never in Sentry.

def hold(values):
    """Hold `values` (a callable giving texts) in this request's thread for the rest of the
    request: no line the log writes (`log.withholding`) and nothing Sentry is sent
    (`sentry.holding`) carries any of them, the error line and a failure's trace included.
    Released when the request ends (`_release_held`)."""
    from . import log as log_module
    from . import sentry

    held = g.setdefault("penguin_held", [])
    for holder in (log_module.withholding(values), sentry.holding(values)):
        holder.__enter__()
        held.append(holder)


def _release_held(_exc=None):
    for holder in reversed(g.pop("penguin_held", [])):
        holder.__exit__(None, None, None)


# Asking the relay.

def asker():
    """The relay's `Asker` for this request: the cookie's user and the checked group."""
    identity = signed_in()
    group = current_group(identity)
    return context()["relay_package"].Asker(user_key=identity.user_id,
                                            user_name=identity.user_name, group=group,
                                            **via_now())


def _every_configuration():
    """The relay's keyword for a request with `configurations=all`: the ids of every
    configuration the cookie gives the user, in the order of `/api/me`; nothing without it."""
    if request.args.get("configurations") != "all":
        return {}
    return {"configurations": [cid for cid, _name in signed_in().configurations]}


def call(name, who, /, *arguments, delivery_id=None, **keywords):
    """The relay's call `name` for `who`, its two exceptions turned into the front
    server's reports."""
    ctx = context()
    package = ctx["relay_package"]
    try:
        return getattr(ctx["relay"], name)(who, *arguments, **keywords)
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
#: material and the nozzle, the filament profile's id and short name (absent from a sliced
#: file of before they were written, which the relay then compares by material alone), and
#: the printer type sliced for (`printer_model`, which the relay compares with the printer's
#: model), and the build plate (`build_plate`, None meaning Textured PEI).
NEEDS_FIELDS = ("material", "nozzle_diameter_mm", "nozzle_flow", "filament_id",
                "filament_profile", "printer_model", "build_plate")
#: The most characters of a material, of a filament profile's id and of its name, and of the
#: printer type sliced for, the relay is given.
MATERIAL_CHARS, FILAMENT_ID_CHARS, FILAMENT_PROFILE_CHARS = 16, 16, 64
PRINTER_MODEL_CHARS = BUILD_PLATE_CHARS = 64
#: The flows a plate may need.
FLOWS = ("standard", "high_flow")


def _readable(field, value):
    if field == "material":
        return isinstance(value, str) and len(value) <= MATERIAL_CHARS
    if field == "filament_id":
        return isinstance(value, str) and len(value) <= FILAMENT_ID_CHARS
    if field == "filament_profile":
        return isinstance(value, str) and len(value) <= FILAMENT_PROFILE_CHARS
    if field == "printer_model":
        return isinstance(value, str) and len(value) <= PRINTER_MODEL_CHARS
    if field == "build_plate":
        return isinstance(value, str) and len(value) <= BUILD_PLATE_CHARS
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
    found among the asker's own sliced files as a send finds it, finished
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
    if record is None or record.get("state") != "stored":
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
    """`GET /api/printer/mine`, and with `configurations=all` over every configuration of the
    user."""
    return answered(call("mine", asker(), **_every_configuration()))


@acts_for_group
def print_stop():
    """`POST /api/printer/print-stop`: the print the page names (`current.print`, a delivery
    job's id or a watch's id, opaque here) to the relay's `stop_print`, which any user of the
    group may ask."""
    who = asker()
    print_id = _object_with("print")
    return answered(call("stop_print", who, print_id, delivery_id=print_id))


#: What a user may answer a warning with.
WARNING_ANSWERS = ("try_again", "ignore")


@acts_for_group
def warning_answer():
    """`POST /api/printer/warning-answer`: the user's answer to the warning a paused print waits
    on, to the relay's `answer_warning`, which any user of the group may ask. The relay holds
    every rule of which warning; here only the body's form is held."""
    who = asker()
    body = _body_with("print")
    if not isinstance(body.get("warning"), str):
        raise FrontError("front.bad_request", "the body's 'warning' is missing or not a string")
    if body.get("answer") not in WARNING_ANSWERS:
        raise FrontError("front.bad_request",
                         "the body's 'answer' is neither 'try_again' nor 'ignore'")
    if body["answer"] == "ignore" and acting_now() is not None:
        # Going on in spite of a warning is a person's to choose (the Claude design, "A printer's
        # warning is passed over only by a person"), so no fault of a tool can send it.
        raise FrontError("front.no_such_request", "ignore is not asked for a person")
    return answered(call("answer_warning", who, body["print"], body["warning"], body["answer"]))


#: The connection values a change may hold, by the printer's kind, and the longest of each the
#: front server reads: of a username and a password more than the relay takes, so that the relay
#: says which of the two is too long.
CONNECTION_VALUES = {"bambu": ("access_code", "address"),
                     "prusa": ("address", "username", "password")}
CONNECTION_VALUE_CHARS = 256
LOGIN_CHARS = 1024
#: A connection change's id, and the most seconds since the user pressed Save a change sent
#: again may name.
_CHANGE_ID = re.compile(r"c[0-9a-f]{16}")
ENTERED_AGE_MAX_S = 600


def _short_values(values):
    """`400` for one of the typed `values` that is no string or is too long, by its name only."""
    for name, value in values.items():
        most = LOGIN_CHARS if name in ("username", "password") else CONNECTION_VALUE_CHARS
        if not (isinstance(value, str) and len(value) <= most):
            raise FrontError("front.bad_request",
                             f"the body's value {name!r} is not a string of at most {most} "
                             "characters")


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
            not any(set(values) <= set(names) for names in CONNECTION_VALUES.values()):
        raise FrontError("front.bad_request",
                         "the body's 'values' is not an object holding one or more of the "
                         "connection values of one kind of printer, and nothing else")
    _short_values(values)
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
    """`POST /api/printer/connection-change`: one or more new connection values for a printer
    of the group, to the relay's `connection_change`, which any user of the group may ask. A
    body of another shape is `400` and never reaches the relay, and so is a value that the
    printer's kind does not have, which only the relay can tell; no line the front server
    writes holds any part of `values`."""
    who = asker()
    printer, values, change, age = _connection_change_body()
    hold(lambda: values.values())
    try:
        return answered(call("connection_change", who, printer, values, change, age))
    except ValueError:
        kind = context()["relay"].kind_of((who.group, printer))
        if set(values) <= set(CONNECTION_VALUES[kind]):
            raise
        raise FrontError("front.bad_request", "the body's 'values' holds a connection value "
                         f"that a printer of the kind {kind} does not have") from None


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
    named = {}
    if "printer" in body:
        # Several printers: the printer the send goes to. Left out (a page of before), the
        # relay sends to the Onshape group's only printer or refuses.
        if not (isinstance(body["printer"], str) and PRINTER_ID.fullmatch(body["printer"])):
            raise FrontError("front.bad_request",
                             "the body's 'printer' is not p and sixteen hexadecimal digits")
        named["printer"] = body["printer"]
    answer = call("send", who, _sliced_file_to_send(who, body["slice"]), print_from, **named)
    if answer.status < 300 and named:
        note_sent(context(), who.user_key, named["printer"])
    return answered(answer)


# The send's own checks.

def _sliced_file_to_send(who, job):
    ctx = context()
    bucket, log = ctx["state_bucket"], ctx["log"]

    def unknown(why):
        # Another user's and one not known answer alike: the detail names only what was asked;
        # the `refused` line says which it was.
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
    _note_sent_under(ctx, who, record)
    description = record.get("description") or from_summary(record.get("summary"))
    log.write("sliced_file_sent", user_key=who.user_key, group=who.group, slice=job,
              repeat=use.live, stored_afresh=not use.live, size_bytes=record["size_bytes"])
    needs = plate_needs(record.get("summary"), log, user_key=who.user_key, group=who.group,
                        slice=job)
    return ctx["relay_package"].SlicedFile(
        slice=job, user_key=who.user_key, file=record["file"],
        size_bytes=record["size_bytes"], sha256=sha256, description=description, needs=needs)


#: Tries of a conditional write of a sliced file's record that something else changed meanwhile.
_WRITE_TRIES = 5


def _note_sent_under(ctx, who, record):
    """Keep in the sliced file's record (`sent_under`) the configuration it is being sent in,
    when that is not the one it was submitted under, before the relay is asked: the file is
    then kept while a delivery job there uses it (`keeping.py`). A send whose configuration
    is not written never reaches the relay."""
    name = sliced.record_name(who.user_key, record["slice"])
    try:
        for _try in range(_WRITE_TRIES):
            if who.group in (record.get("group"), *(record.get("sent_under") or ())):
                return
            record, marker = read_record(ctx["state_bucket"], name, sliced.KIND, ctx["log"])
            if record.get("state") != "stored":
                raise FrontError("front.sliced_file_expired",
                                 f"slice {record['slice']}: its sliced file is no longer kept")
            sent_under = list(record.get("sent_under") or ())
            if who.group in sent_under:
                return
            try:
                write_record(ctx["state_bucket"], name, sliced.KIND,
                             dict(record, sent_under=[*sent_under, who.group]),
                             if_marker=marker)
                return
            except ConditionFailed:
                continue
        why = "it changed at every try"
    except (BucketUnavailable, NotFound, UnreadableRecord) as exc:
        why = f"{type(exc).__name__}: {exc}"
    raise FrontError("front.state_bucket_unreachable",
                     f"slice {record['slice']}: the configuration it is sent in was not written "
                     f"in its record: {why}")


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


# Several printers (contracts/wizard-front-server.md, "To be built: several printers and other
# Bambu Lab models", "The writes and the fetch"): any body of another shape, a field not
# listed, or an id not of its form is `400` `front.bad_request`, answered without calling the
# relay. No detail holds any part of a value the page sent: each names the fault only.

CONNECTOR_ID = re.compile(r"d[0-9a-f]{16}")
PRINTER_ID = re.compile(r"p[0-9a-f]{16}")
ADDITION_ID = re.compile(r"c[0-9a-f]{16}")
SAVE_ID = re.compile(r"[a-z0-9]{20}")
#: An addition's three values, by the printer's kind.
ADDITION_VALUES = {"bambu": ("serial", "address", "access_code"),
                   "prusa": ("address", "username", "password")}
#: The most nozzles each list of a printer's form holds.
NOZZLES_MAX = 8
#: The most characters of a removal's `pairing` (a time, `paired.at`) the front server reads.
PAIRING_CHARS = 64


@acts_for_group
def retired():
    """`POST` and `DELETE /api/printer/pairing`, retired with several printers: refused as
    every printer request is (no cookie `401`, a group the cookie does not list `403`), then
    `404` for the page of before that sent it."""
    asker()
    raise FrontError("front.no_such_request",
                     f"{request.method} /api/printer/pairing was retired with several "
                     "printers; a page of before reloads for the new version")


def _id(value, form, what):
    if not (isinstance(value, str) and form.fullmatch(value)):
        raise FrontError("front.bad_request", f"the {what} is not of its form")
    return value


def _fields(body, required, optional=()):
    """`body`, a JSON object holding every field of `required`, any of `optional`, and nothing
    else, or `400`."""
    if not isinstance(body, dict):
        raise FrontError("front.bad_request", "the body is not a JSON object")
    missing = [name for name in required if name not in body]
    if missing:
        raise FrontError("front.bad_request", f"the body lacks {', '.join(missing)}")
    others = sorted(set(body) - set(required) - set(optional))
    if others:
        raise FrontError("front.bad_request",
                         f"the body holds fields not listed: {', '.join(o[:40] for o in others)}")
    return body


def _text(body, name):
    if not isinstance(body[name], str):
        raise FrontError("front.bad_request", f"the body's {name!r} is not a string")
    return body[name]


def _no_body():
    if request.get_data(cache=True):
        raise FrontError("front.bad_request", f"{request.method} takes no body")


def _nozzles(body, name):
    """A list of at most `NOZZLES_MAX` nozzles, each exactly `{"diameter_mm", "flow"}`, or
    None when the body names none."""
    if name not in body:
        return None
    nozzles = body[name]
    if not isinstance(nozzles, list) or len(nozzles) > NOZZLES_MAX:
        raise FrontError("front.bad_request",
                         f"the body's {name!r} is not a list of at most {NOZZLES_MAX} nozzles")
    for nozzle in nozzles:
        if not (isinstance(nozzle, dict) and nozzle.keys() == {"diameter_mm", "flow"}
                and isinstance(nozzle["diameter_mm"], (int, float))
                and not isinstance(nozzle["diameter_mm"], bool)
                and math.isfinite(nozzle["diameter_mm"]) and nozzle["flow"] in FLOWS):
            raise FrontError("front.bad_request",
                             f"a nozzle of the body's {name!r} is not {{\"diameter_mm\": "
                             "<number>, \"flow\": \"standard\" or \"high_flow\"}")
    return nozzles


@acts_for_group
def printers_list():
    """`GET /api/printers`, and with `slice` each printer's verdict on that sliced plate; with
    `configurations=all`, over every configuration of the user."""
    who = asker()
    job = request.args.get("slice")
    plate = None if job is None else _plate_for_status(who, job)
    return answered(call("printers", who, plate, **_every_configuration()))


@acts_for_group
def connector_pair():
    """`POST /api/printer/connectors`: `{"code", "name"}`, the code as the page typed it (the
    relay normalises it); the code is never written in a line."""
    who = asker()
    body = _fields(json_body(), ("code", "name"))
    return answered(call("pair_connector", who, _text(body, "code"), _text(body, "name")))


@acts_for_group
def connector_rename(connector):
    """`PATCH /api/printer/connectors/<id>`: `{"name"?, "configuration"?}`, at least one. Another
    configuration of the user's moves the printer connector there with its printers; the one it
    is in changes nothing of where it is."""
    who = asker()
    _id(connector, CONNECTOR_ID, "printer connector's id")
    body = _fields(json_body(), (), ("name", "configuration"))
    name = _text(body, "name") if "name" in body else None
    if "configuration" in body:
        identity, to = signed_in(), _text(body, "configuration")
        to_name = identity.group_name(to)
        if to_name is None:
            raise group_not_allowed(identity, "a move to a configuration that is none of the "
                                    "user's", configuration=to[:_ID_CHARS])
        if to != who.group:
            return answered(call("move_connector", who, connector, to, name,
                                 from_name=identity.group_name(who.group), to_name=to_name))
    if name is None:
        raise FrontError("front.bad_request", "the body names neither a name nor another "
                                              "configuration")
    return answered(call("rename_connector", who, connector, name))


@acts_for_group
def connector_remove(connector):
    """`DELETE /api/printer/connectors/<id>?pairing=<paired.at>`, no body."""
    who = asker()
    _id(connector, CONNECTOR_ID, "printer connector's id")
    pairings = request.args.getlist("pairing")
    if len(pairings) != 1 or not 0 < len(pairings[0]) <= PAIRING_CHARS \
            or not pairings[0].isprintable():
        raise FrontError("front.bad_request",
                         "the query does not name one pairing of 1 to "
                         f"{PAIRING_CHARS} printable characters")
    _no_body()
    return answered(call("remove_connector", who, connector, pairings[0]))


@acts_for_group
def printer_add():
    """`POST /api/printer/printers`: `{"connector", "name", "kind"?, "model"?, "values",
    "addition"}`, `values` the three of the kind (`ADDITION_VALUES`), which is `bambu` when left
    out, `model` of a Prusa alone, one of the relay's (a page of before names none). The
    three values are held for the rest of the request (`hold`), so that no line and nothing
    sent to Sentry carries them."""
    who = asker()
    body = _fields(json_body(), ("connector", "name", "values", "addition"), ("kind", "model"))
    kind = body.get("kind", "bambu")
    if not (isinstance(kind, str) and kind in ADDITION_VALUES):
        raise FrontError("front.bad_request", "the body's 'kind' is no kind of printer")
    if "model" in body and not (kind == "prusa" and body["model"] in PRUSA_MODELS):
        raise FrontError("front.bad_request", "the body's 'model' is no model of that kind to choose")
    values, names = body["values"], ADDITION_VALUES[kind]
    if not (isinstance(values, dict) and values.keys() == set(names)):
        raise FrontError("front.bad_request",
                         f"the body's 'values' is not an object of exactly {', '.join(names)}")
    hold(lambda: [v for v in values.values() if isinstance(v, str)])
    _short_values(values)
    connector = _id(body["connector"], CONNECTOR_ID, "body's 'connector'")
    addition = _id(body["addition"], ADDITION_ID, "body's 'addition'")
    return answered(call("add_printer", who, connector, _text(body, "name"), dict(values),
                         addition, kind=kind, **({"model": body["model"]} if "model" in body else {})))


@acts_for_group
def printer_update(printer):
    """`PATCH /api/printer/printers/<id>`: `{"save", "name"?, "nozzles_added"?,
    "nozzles_removed"?}`."""
    who = asker()
    _id(printer, PRINTER_ID, "printer's id")
    body = _fields(json_body(), ("save",), ("name", "nozzles_added", "nozzles_removed"))
    save = _id(body["save"], SAVE_ID, "body's 'save'")
    name = _text(body, "name") if "name" in body else None
    return answered(call("update_printer", who, printer, save, name=name,
                         nozzles_added=_nozzles(body, "nozzles_added"),
                         nozzles_removed=_nozzles(body, "nozzles_removed")))


@acts_for_group
def printer_remove(printer):
    """`DELETE /api/printer/printers/<id>`, no body."""
    who = asker()
    _id(printer, PRINTER_ID, "printer's id")
    _no_body()
    return answered(call("remove_printer", who, printer))


@acts_for_group
def printer_values(printer):
    """`GET /api/printer/printers/<id>/values`: the three values of the printer's kind for its
    screen, from the relay, never retried. Held from the relay's answer
    to the request's end (`hold`), so that no line and nothing sent to Sentry carries them;
    the answer carries `Cache-Control: no-store`, as every answer of the front server does."""
    who = asker()
    _id(printer, PRINTER_ID, "printer's id")
    answer = call("printer_values", who, printer)
    if answer.status < 300 and isinstance(answer.body, dict):
        hold(lambda: [answer.body.get(name) for names in ADDITION_VALUES.values()
                       for name in names])
    return answered(answer)


#: A camera picture's id.
PICTURE_ID = re.compile(r"i[0-9a-f]{16}")


@acts_for_group
def ask_picture(printer):
    """`POST /api/printer/printers/<id>/pictures`: ask for one picture from the printer's
    camera."""
    who = asker()
    _id(printer, PRINTER_ID, "printer's id")
    _no_body()
    return answered(call("ask_picture", who, printer))


@acts_for_group
def camera_picture(printer, picture):
    """`GET /api/printer/printers/<id>/pictures/<picture>`: the picture, held by the relay while
    it is being taken. It passes through this answer only: no line and nothing sent to Sentry
    holds an answer's body. A `HEAD` is refused: it would count as this user having been given
    the picture, and use it up, with none in the answer."""
    if request.method != "GET":
        raise FrontError("front.no_such_request", f"a camera picture is not offered to {request.method}")
    who = asker()
    _id(printer, PRINTER_ID, "printer's id")
    _id(picture, PICTURE_ID, "picture's id")
    return answered(call("picture", who, printer, picture))
