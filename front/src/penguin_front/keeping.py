"""The second half of the sliced file's rule, from phase 5 (README-details.md, "Two hours, the
sweep, and the backstop" and "Running the relay, from phase 5"; contracts/relay-caller.md,
"What the front server asks of the relay for itself").

A sliced file is kept until two hours after its slice ended or two hours after its last print
ended, whichever is later, and never while a delivery job that uses it has not ended. Where
the front server reckons a sliced file's expiry for itself (the details, the send's own
check, the sweep, a request that refuses a due file), it asks the relay first:
`relay.slice_use(<the record's group>, slice)`, through `Keeping.use(record)`, which gives a
`Use`:

- `live`: a delivery job of that group that uses the slice job has not ended; the sliced
  file is never due, and its details' `expires_at` is `null`;
- `last_ended_at`: when the latest delivery job that used it ended (seconds since the
  epoch), from which its two hours also count;
- `known`: False when the relay's store did not answer (`StoreUnavailable`), which counts as
  "not due": the file is kept and served, and its details name no moment (`expires_at`
  `null`), since the front server cannot know one. A `slice_use_failed` line says so.

Without a relay (before phase 5's relay is joined) every use is `NO_USE`: two hours after the
slice ended is the whole rule, as in phase 2. The relay's own `sliced_files.expiry` never
asks: it is given the use as arguments (`relaying.SlicedFiles`).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Use:
    """What the relay says of a sliced file's prints."""

    live: bool = False
    last_ended_at: float | None = None
    known: bool = True

    @property
    def kept(self):
        """Whether the sliced file is kept whatever the two hours say."""
        return self.live or not self.known


NO_USE = Use()


class Keeping:
    """The relay's answer about a sliced file's prints, for the front server's own
    reckoning. `relay` is None until the relay is joined."""

    def __init__(self, relay, relay_package, log):
        self._relay = relay
        self._unavailable = getattr(relay_package, "StoreUnavailable", None)
        self._log = log

    def use(self, record):
        """The `Use` of a sliced file's record; never raises for the relay's store."""
        group = record.get("group")
        if self._relay is None or not isinstance(group, str):
            return NO_USE
        try:
            got = self._relay.slice_use(group, record["slice"])
        except self._unavailable as exc:
            self._log.write("slice_use_failed", group=group, slice=record["slice"],
                            why=f"{type(exc).__name__}: {exc}")
            return Use(known=False)
        return Use(live=bool(got.live), last_ended_at=got.last_ended_at)
