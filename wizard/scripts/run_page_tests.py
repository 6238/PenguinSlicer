"""Runs Node's test runner with no limit of time on a test: `run_page_tests.py <node> <argument>…`.

A page test's result never depends on how fast the machine is. A test that waits for something that
can no longer come, or loops for ever, is found by the watch of the other suites
(test_support/stuck_watch.py): by the time in which nothing could run, or by the processor time used.
This script then says which test files were running and ends the run."""

import subprocess
import sys
import time
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2] / "test_support"))
import stuck_watch  # noqa: E402  (its folder is put on the path above)

IDLE_S = 60
#: Of every test file's processes together. A whole run uses about 130 s of processor time.
PROCESSOR_S = 1800
LOOK_S = 1.0


def main(command, idle_s=IDLE_S, processor_s=PROCESSOR_S, look_s=LOOK_S):
    run = subprocess.Popen(command)
    watch, before = stuck_watch.Watch(idle_s, processor_s), time.monotonic()
    try:
        while True:
            try:
                return run.wait(look_s)
            except subprocess.TimeoutExpired:       # still going: look at it
                pass
            pids = stuck_watch.tree(run.pid, None)
            demand, busy = stuck_watch.look(pids)
            now = time.monotonic()
            why = watch.seen(demand, busy, now - before)
            before = now
            if why is not None:
                print(f"\nSTUCK: the page's tests: {why}. Still running:", *stuck_watch._waits(pids), sep="\n",
                      file=sys.stderr, flush=True)
                return 1
    finally:
        for pid in reversed(stuck_watch.tree(run.pid, None)) if run.poll() is None else ():
            subprocess.run(["kill", "-KILL", str(pid)], stderr=subprocess.DEVNULL)
        run.wait()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
