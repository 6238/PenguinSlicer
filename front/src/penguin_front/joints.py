"""The front server's report of its own joints, `GET /health/joints` (README-details.md,
"The report of the joints"; contracts/wizard-front-server.md): what the check after each
deploy asks, so that the check reads no bucket and needs no credential (the orchestrator's
ruling of Sat 2026-12-05).

No sign-in, no group, no mark, no origin and no host is checked, as for `GET /health`; it
reads only what this process holds in memory and calls nothing, so it costs nothing. It is a
route of its own beside `/health`, whose answer gates Railway's traffic and must never turn
into a failure because a joint is broken: this route always answers `200` with the report,
and leaves the verdict to the reader.

The report holds versions, moments and yes or no only, never a name, an address, a count of
users or anything of a user's. Every moment is the front server's own clock (UTC, RFC 3339 to
the millisecond), `now` among them, so a reader compares no two clocks:

- `version`, `now`, `started_at` (this process's start);
- `reduced`: what this front server runs without, in its reduced form
  (`settings.Settings.reductions`): `sign_in` (signing in with Onshape not set up),
  `buckets` (the buckets on the container's own disk); empty when it runs whole;
- `background_work`: whether this front server is the one doing the background work
  (`newest.working`);
- `state_bucket` and `log_bucket`: `last_write_ok` (the last write's outcome: the bucket
  answered it), `last_write_at`, `last_answered_write_at` (the last write the bucket
  answered); each null before the first write;
- `slice_service`: `version` and `heard_at`, the slice service's version as the newest line
  of its log read over the private network says, and when it was read;
- `slice_log_gathered_at`: when the slice service's log was last read;
- `log_file_written_at`: when this process last wrote a file of the log (the log bucket's
  last answered write; the log bucket is written by nothing else of the front server);
- `failing`: each background work the failure check finds late or failing now, as
  `{"work", "reason", "since"}` (failure_check.py), empty when all is well, before the
  check's first run and on a front server stood down. The report still answers `200`.
"""

from datetime import datetime, timezone

from flask import Blueprint, current_app

from .context import EXTENSION

JOINTS_PATH = "/health/joints"

routes = Blueprint("joints", __name__)


def moment(seconds):
    """A moment of the front server's clock as RFC 3339 UTC to the millisecond, or None."""
    if seconds is None:
        return None
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat(
        timespec="milliseconds").replace("+00:00", "Z")


def _bucket(bucket):
    last = getattr(bucket, "last_write", None)
    return {"last_write_ok": None if last is None else bool(last[0]),
            "last_write_at": None if last is None else moment(last[1]),
            "last_answered_write_at": moment(getattr(bucket, "last_answered_write", None))}


def _working(newest):
    if newest is None:
        return True                              # no record of the newest kept: it works
    working = getattr(newest, "working", None)
    if working is not None:
        return bool(working)
    return not getattr(newest, "stood_down", False)


def report(ctx):
    gatherer = ctx.get("gatherer")
    heard = getattr(gatherer, "slice_heard", None)
    log_bucket = _bucket(getattr(ctx["log"], "bucket", None))
    return {
        "version": ctx["version"],
        # The reduced form (settings.reductions): what this front server runs without.
        "reduced": list(ctx["settings"].reductions),
        "now": moment(ctx["clock"].now()),
        "started_at": moment(ctx.get("started_at")),
        "background_work": _working(ctx.get("newest")),
        "state_bucket": _bucket(ctx["state_bucket"]),
        "log_bucket": log_bucket,
        "slice_service": {"version": None if heard is None else heard[0],
                          "heard_at": None if heard is None else moment(heard[1])},
        "slice_log_gathered_at": moment(getattr(gatherer, "last_gathered", None)),
        "log_file_written_at": log_bucket["last_answered_write_at"],
        "failing": ctx["failure_check"].failing() if ctx.get("failure_check") else [],
    }


@routes.get(JOINTS_PATH)
def joints():
    return report(current_app.extensions[EXTENSION])


def register(app):
    app.register_blueprint(routes)
