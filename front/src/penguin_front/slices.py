"""`POST /api/slices`: submitting a plate configuration (README-details.md, "Submitting a
plate configuration"; contracts/wizard-front-server.md, "`POST /api/slices`").

- It needs a signed-in user and acts for the current group, which is noted beside the slice
  job: in its record in the state bucket (state `submitted`), and in the following's memory.
  A record that cannot be written is no error for the page.
- A body over `MAX_PLATE_CONFIGURATION_BYTES` is refused `413` before it is read, with the
  slice service's report for that limit; a body without `Content-Length` is read no further
  than one byte past the limit.
- Each user may submit `SUBMISSIONS_PER_MINUTE` plate configurations in any minute; past
  that, `429` `front.too_many_requests` with `Retry-After`. A refused submission does not
  count.
- The body passes to the slice service's `POST /slices` unchanged, with the cookie's user
  key; the slice service judges its form. Its `202` becomes the contract's answer
  (`{"slice": {"id", "plate_id", "submission_id", "progress"}}`), and the slice job is
  followed. The plate's one-line description (`description.describe_bytes`, from phase 5)
  is written into the slice job's record and given to its following, which keeps it in the
  stored record; a plate configuration the front server cannot describe has none. Every refusal of the slice service, `slice.part_missing`, `slice.busy` and the
  stopping answer `slice.stopping` among them, reaches the page unchanged: the front server
  holds no submission back for later.
- A repeat is recognised by the slice service, by the user key and `submission_id`, and
  answered with the first attempt's slice job, which is followed once.
- **The accepted line** (the Sentry design's details, "Errors from the slicer"): a following
  this submission starts (not a repeat's) is handed the plate's printer, filament, process and
  overrides (`plate_profile`, read from the body already in hand), and its own thread writes
  one `slice_accepted` line (`job`, `profile_name`, `profiles_matching`, `override_count`,
  `plate_id`, `submission_id`, `user_name`), the profile found by `accepted_profile` from the
  group's configuration, read there and never on the submit request.
"""

import json
import re

from flask import request

from . import sliced
from .buckets import BucketUnavailable, NotFound
from .configuration import DEFAULT_BYTES, parse
from .context import context
from .description import describe_bytes
from .errors import SERVICE_MESSAGE, SERVICE_REMEDY, FrontError
from .identity import acts_for_group, current_group, signed_in
from .parts import passed
from .slice_client import SliceUnreachable, json_object, refusal, user_key_header

#: The largest plate configuration, in bytes (the plate configuration's contract,
#: *proposed* there).
MAX_PLATE_CONFIGURATION_BYTES = 1_048_576
#: Submissions one user may make in any minute (*proposed*).
SUBMISSIONS_PER_MINUTE = 30
_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")


def register(app):
    app.add_url_rule("/api/slices", "submit_slice", submit, methods=["POST"])


def over_size(evidence):
    """The slice service's own report for a plate configuration over the limit, exactly as
    contracts/examples/error-report-plate-configuration-over-size.json holds it for a
    `Content-Length` of 1,048,577 bytes: a failure of the service (the page's plates always
    fit), so the service's words, and in the detail the slice service's own sentence, then
    the `evidence`."""
    return {
        "code": "slice.bad_plate_configuration",
        "message": SERVICE_MESSAGE,
        "where": {"stage": "checking"},
        "remedy": SERVICE_REMEDY,
        "retryable": False,
        "detail": "This plate configuration could not be read: it is larger than "
                  f"{MAX_PLATE_CONFIGURATION_BYTES:,} bytes.\n{evidence}",
    }


@acts_for_group
def submit():
    ctx = context()
    identity = signed_in()
    group = current_group(identity)
    limit = MAX_PLATE_CONFIGURATION_BYTES
    length = request.content_length
    if length is not None and length > limit:
        raise passed(413, over_size(f"plate configuration Content-Length {length:,} bytes, "
                                    f"cap {limit:,}"))
    wait = ctx["submissions"].take(identity.user_id)
    if wait is not None:
        raise FrontError("front.too_many_requests",
                         f"more than {ctx['submissions_per_minute']} plate configurations "
                         "submitted in a minute", headers={"Retry-After": str(wait)})
    body = request.stream.read(limit + 1) if length is None else request.get_data()
    if len(body) > limit:
        raise passed(413, over_size(f"a plate configuration of more than {limit:,} bytes, "
                                    "sent without Content-Length"))
    try:
        # Safe twice: a repeated submission is answered with the first attempt's slice job.
        raw = ctx["slice"].send("POST", "/slices", again=True, content=body, headers={
            **user_key_header(identity.user_id), "Content-Type": "application/json"})
    except SliceUnreachable as exc:
        raise FrontError("front.slice_unreachable", str(exc)) from None
    if raw.status != 202:
        raise refusal(raw, "POST /slices")
    accepted = _accepted(raw.body)
    job = accepted["job"]
    description = describe_bytes(body)
    why = sliced.note_submitted(ctx["state_bucket"], identity.user_id, job, group,
                                ctx["clock"].now(), description=description)
    if why is not None:
        ctx["log"].write("slice_record_unwritten", user_key=identity.user_id, group=group,
                         slice=job, why=why)
    follower = ctx["follower"]
    plate = plate_profile(body)
    bucket = ctx["state_bucket"]
    started = follower.follow(identity.user_id, job, group, description=description, accepted={
        "fields": {"job": job, "override_count": len(plate["overrides"]) if plate else 0,
                   "plate_id": accepted.get("plate_id"),
                   "submission_id": accepted.get("submission_id"),
                   "user_name": identity.user_name},
        "profile": lambda: accepted_profile(bucket, group, plate)})
    progress = follower.as_pages_see(identity.user_id, job, accepted["progress"])
    ctx["log"].write("slice_submitted", user_key=identity.user_id, group=group, slice=job,
                     plate_id=accepted.get("plate_id"),
                     submission_id=accepted.get("submission_id"), state=progress.get("state"),
                     repeat=not started)
    return {"slice": {"id": job, "plate_id": accepted.get("plate_id"),
                      "submission_id": accepted.get("submission_id"),
                      "progress": progress}}, 202


def _accepted(body):
    """The slice service's `202`, checked for what the front server reads of it."""
    accepted = json_object(body)
    if accepted is None or not isinstance(accepted.get("job"), str) \
            or not _ID.fullmatch(accepted["job"]) \
            or not isinstance(accepted.get("progress"), dict):
        raise RuntimeError(f"POST /slices: the slice service's 202 is not a slice job: "
                           f"{body[:200]!r}")
    return accepted


def plate_profile(body):
    """What of a plate configuration (bytes) names the profile it was made from: its
    `printer`, `filament` and `process` (each a string, else None) and its `overrides` (an
    object, else none); None for bytes that are not a JSON object."""
    try:
        plate = json.loads(body)
    except (ValueError, RecursionError):
        return None
    if not isinstance(plate, dict):
        return None

    def text(name):
        return plate[name] if isinstance(plate.get(name), str) else None

    overrides = plate.get("overrides")
    return {"printer": text("printer"), "filament": text("filament"),
            "process": text("process"),
            "overrides": overrides if isinstance(overrides, dict) else {}}


def accepted_profile(bucket, group, plate):
    """(the profile's name, how many profiles match) for the accepted line, read on the
    following's thread (the Sentry design's details, "Errors from the slicer"). Among the
    group's profiles (its saved configuration, or the built-in default where it has none or one
    it cannot use, as the page was given) whose printer, filament and process are the plate's,
    those whose every override the plate holds with the same value; of these, the ones with the
    most overrides. One: its filament's name and its own (`PETG Structural`), and 1. None, or a
    tie: None and the count (0, or 2 or more). A plate that cannot be read: (None, 0); a
    configuration that cannot be read (the state bucket not answering): (None, None)."""
    if plate is None:
        return None, 0
    try:
        with bucket.open(f"config/{group}.json") as stored:
            document, broken = parse(stored.read())
    except NotFound:
        document, broken = None, True
    except BucketUnavailable:
        return None, None
    if broken is not None:
        document = json.loads(DEFAULT_BYTES)
    matching = []
    for filament in document["filaments"]:
        for profile in filament["profiles"]:
            overrides = profile.get("overrides", {})
            if all(profile[key] == plate[key] for key in ("printer", "filament", "process")) \
                    and all(plate["overrides"].get(name) == value
                            for name, value in overrides.items()):
                matching.append((len(overrides), f"{filament['name']} {profile['name']}"))
    if not matching:
        return None, 0
    most = max(count for count, _name in matching)
    best = [name for count, name in matching if count == most]
    return (best[0], 1) if len(best) == 1 else (None, len(best))
