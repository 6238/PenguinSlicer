"""The early warning `store-retrying` (the Sentry design's details, "Early warnings"): the state
bucket tried again at least `STORE_RETRIES` times in one run (one following's storing of a
sliced file) or in any `STORE_RETRY_WINDOW_S` across runs, said once while it stands with one
`early_warning` line (`warning`, `subject` `state_bucket`, `share`, `limit`, `count`, `run`:
the slice job whose storing reached it, or None when the minute did). The following counts
the retries of its steps that the state bucket refused (following.py), never those of the
slice service, whose silence is its own error."""

import threading
from collections import Counter, deque

#: The retries of the state bucket in one run, or in one window, that warn.
STORE_RETRIES = 5
STORE_RETRY_WINDOW_S = 60


class StoreRetries:
    def __init__(self, clock, log):
        self._clock = clock
        self._log = log
        self._lock = threading.Lock()
        self._recent = deque()
        self._by_run = Counter()
        self._runs_warned = set()
        self._standing = False

    def note(self, run):
        """One retry of the state bucket by the storing of `run`."""
        now = self._clock.now()
        with self._lock:
            self._recent.append(now)
            while self._recent and self._recent[0] <= now - STORE_RETRY_WINDOW_S:
                self._recent.popleft()
            self._by_run[run] += 1
            in_window, in_run = len(self._recent), self._by_run[run]
            window_high = in_window >= STORE_RETRIES
            run_high = in_run >= STORE_RETRIES and run not in self._runs_warned
            say = (window_high or run_high) and not self._standing
            if run_high:
                self._runs_warned.add(run)
            self._standing = window_high or (self._standing and run_high)
            if say:
                self._standing = True
        if say:
            count = in_run if run_high else in_window
            self._log.write("early_warning", warning="store-retrying", subject="state_bucket",
                            share=round(count / STORE_RETRIES, 3), limit=STORE_RETRIES,
                            count=count, run=run if run_high else None)

    def ended(self, run):
        """The storing of `run` is over: its count is forgotten."""
        with self._lock:
            self._by_run.pop(run, None)
            self._runs_warned.discard(run)
