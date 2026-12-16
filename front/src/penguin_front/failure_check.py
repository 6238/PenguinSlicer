"""The failure check: each background work late or failing, every minute, and the joints
report's `failing` (the Sentry design's details, "The failure check"). Registered on the
application by `app.create_app`; it adds its loop to `ctx["loops"]` and its call at the
drain's end to `ctx["at_drain_end"]` from `register`, never by editing `app.py` or
`server.py`.

Every `FAILURE_CHECK_S` the front server at work reads moments it already holds, the same the
joints report reads, and judges each work of `LIMITS_S`:

| Work | Late after | Failing when |
|---|---|---|
| `sweep` | 1,500 s since its last finish | its last run ended `failed` (`sweep_failed`) |
| `log_file` | 180 s since the log bucket's last answered write | its last write refused |
| `slice_log` | 60 s since the gathering last read the slice service's log, while no `slice_log_unavailable` stands (a silent slice service is that one error, not two) | not judged here |
| `relay` | 60 s since the relay's last finished tick (`last_tick_at`) | not judged here: a tick that keeps failing finishes none, and so is late |

Before a work's first finish its lateness counts from the check's own first run, which is the
start of this front server's background work. A work with nothing to judge it by is not
judged: a log with no bucket, no relay, or a relay that tells no tick.

A work newly in the list writes `background_work_late` or `background_work_failing` (`work`,
`since`, `limit_s`), once while it stays there (a change of reason writes the new one);
leaving the list writes `background_work_recovered`. `since` is the work's last good moment
when late, the failed run's or write's moment when failing. A stood-down front server runs no
check and reports nothing failing.

At the drain's end the newest front server's record is marked stopped
(`newest.Newest.mark_stopped`), so the next front server to claim can tell a stop from a
death.
"""

from .context import EXTENSION
from .every import Every
from .joints import moment

#: How often the check runs.
FAILURE_CHECK_S = 60
#: Each work, and the seconds after which it is late.
LIMITS_S = {"sweep": 1500, "log_file": 180, "slice_log": 60, "relay": 60}
#: The line of each reason, and of a work leaving the list.
LINES = {"late": "background_work_late", "failing": "background_work_failing",
         None: "background_work_recovered"}


class FailureCheck:
    def __init__(self, ctx, every_s=FAILURE_CHECK_S):
        self._ctx = ctx
        self._clock = ctx["clock"]
        self._log = ctx["log"]
        #: The moment of the first run: the start of the background work.
        self._began = None
        #: Each work in the list now: (reason, since).
        self._current = {}
        self.loop = Every(self._clock, every_s, self.run, self._log, "failure_check")

    def _stood_down(self):
        return bool(getattr(self._ctx.get("newest"), "stood_down", False))

    def run(self):
        """One check: a line for each work that entered the list, changed reason, or left."""
        if self._stood_down():
            return
        if self._began is None:
            self._began = self._clock.now()
        judged = self.judge()
        for work in LIMITS_S:
            was, now = self._current.get(work), judged.get(work)
            if (was and was[0]) == (now and now[0]):
                continue
            reason, since = now if now is not None else (None, was[1])
            self._log.write(LINES[reason], work=work, since=moment(since),
                            limit_s=LIMITS_S[work])
        self._current = judged

    def failing(self):
        """The joints report's `failing`: each work late or failing now, judged from memory
        alone; empty before the first run and while stood down."""
        if self._began is None or self._stood_down():
            return []
        return [{"work": work, "reason": reason, "since": moment(since)}
                for work, (reason, since) in self.judge().items()]

    def judge(self):
        """{work: (reason, since)} for each work late or failing now, in `LIMITS_S`'s order."""
        now, began, ctx = self._clock.now(), self._began, self._ctx
        found = {}

        def late(work, last):
            since = began if last is None else last
            if now - since > LIMITS_S[work]:
                found[work] = ("late", since)

        sweeper = ctx.get("sweeper")
        outcome = getattr(sweeper, "last_outcome", None)
        if outcome is not None and outcome[0] == "failed":
            found["sweep"] = ("failing", outcome[1])
        elif sweeper is not None:
            late("sweep", outcome[1] if outcome is not None else None)
        bucket = getattr(ctx["log"], "bucket", None)
        if bucket is not None:
            last = getattr(bucket, "last_write", None)
            if last is not None and not last[0]:
                found["log_file"] = ("failing", last[1])
            else:
                late("log_file", getattr(bucket, "last_answered_write", None))
        gatherer = ctx.get("gatherer")
        # The gathering's own word that the slice service is silent (its `slice_log_unavailable`
        # standing), read from it: that is the error then, not a late gathering too.
        if gatherer is not None and not getattr(gatherer, "_unavailable", False):
            late("slice_log", getattr(gatherer, "last_gathered", None))
        relay = ctx.get("relay")
        if relay is not None and hasattr(relay, "last_tick_at"):
            late("relay", relay.last_tick_at)
        return {work: found[work] for work in LIMITS_S if work in found}


def register(app):
    ctx = app.extensions[EXTENSION]
    check = FailureCheck(ctx)
    ctx["failure_check"] = check
    ctx["loops"].append(check.loop)
    ctx["at_drain_end"].append(ctx["newest"].mark_stopped)
