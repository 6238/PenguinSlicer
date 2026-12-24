"""The process beside a run that finds a test that is stuck, without timing it.

Started by the plugin slow_and_stuck with pytest's process id and two limits; reads the name of
each test as it starts, and an empty line at its end, from its standard input and ends with it. Standard library only, Linux's
/proc.

Once a second it adds up, over every thread of pytest's process and of every process under it, the
time it ran and the time it waited for a processor. What is left of the second is *idle*: nothing
in the test could have used a processor, so a faster or a quieter machine would have changed
nothing. A second in which a thread is runnable, or in the kernel's uninterruptible wait, at the
look has no idle time.

- IDLE_S of idle time in one test: it waits for something that can no longer come. The few short
  real waits a test may have are idle time too, and are far below it. A test that is only slow,
  on a machine however busy, has none: its work runs or waits for its turn.
- PROCESSOR_S of processor time in one test: an endless loop. A clock of some kind is all that can
  tell one from a long test; this is the processor's, which a busy machine does not use up.

It then prints what every process waits in and sends pytest's process SIGUSR1, at which the plugin
fails the test where its main thread stands. A test still stuck after as much again is ended by
SIGABRT, whose stacks faulthandler prints."""

import os
import signal
import sys
import threading
import time

LOOK_S = 1.0
_TICKS = os.sysconf("SC_CLK_TCK")


def _stat(path):
    """(state, parent, processor seconds) of a process or a thread, or None when it is gone."""
    try:
        with open(f"{path}/stat") as file:
            fields = file.read().rsplit(")", 1)[1].split()
    except (OSError, IndexError):
        return None
    return fields[0], int(fields[1]), (int(fields[11]) + int(fields[12])) / _TICKS


def tree(root, without):
    """`root` and every process under it, but `without` (this one)."""
    children = {}
    for name in os.listdir("/proc"):
        if name.isdigit() and int(name) != without:
            found = _stat(f"/proc/{name}")
            if found is not None and found[0] != "Z":
                children.setdefault(found[1], []).append(int(name))
    found, todo = [], [root]
    while todo:
        pid = todo.pop()
        found.append(pid)
        todo.extend(children.get(pid, ()))
    return found


def look(pids):
    """({thread: (seconds it ran, seconds it waited for a processor)}, whether one is runnable or
    in an uninterruptible wait now)."""
    demand, busy = {}, False
    for pid in pids:
        try:
            threads = os.listdir(f"/proc/{pid}/task")
        except OSError:
            continue
        for tid in threads:
            path = f"/proc/{pid}/task/{tid}"
            found = _stat(path)
            if found is None:
                continue
            busy = busy or found[0] in "RD"
            try:
                with open(f"{path}/schedstat") as file:
                    ran, waited = file.read().split()[:2]
            except (OSError, ValueError):
                continue
            demand[tid] = (int(ran) / 1e9, int(waited) / 1e9)
    return demand, busy


class Watch:
    """What the looks say of one test. `seen(demand, busy, took)` gives why it is stuck, or None."""

    def __init__(self, idle_s, processor_s):
        self.idle_s, self.processor_s = idle_s, processor_s
        self.last = None
        self.next_test()

    def next_test(self):
        self.idle, self.ran = 0.0, 0.0

    def seen(self, demand, busy, took):
        last, self.last = self.last, demand
        if last is None:
            return None
        nothing = (0.0, 0.0)
        ran = sum(max(0.0, now[0] - last.get(tid, nothing)[0]) for tid, now in demand.items())
        waited = sum(max(0.0, now[1] - last.get(tid, nothing)[1]) for tid, now in demand.items())
        self.ran += ran
        if not busy:
            self.idle += max(0.0, took - ran - waited)
        if self.idle >= self.idle_s:
            return (f"for {self.idle:.0f} s nothing in it ran or waited for a processor: it waits for "
                    "something that can no longer come")
        if self.ran >= self.processor_s:
            return f"it has used {self.ran:.0f} s of processor time: an endless loop"
        return None


def _waits(pids):
    for pid in pids:
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as file:
                command = file.read().replace(b"\0", b" ").decode("utf-8", "replace")[:160]
            states = [f"{(_stat(f'/proc/{pid}/task/{tid}') or '?')[0]}" for tid in os.listdir(f"/proc/{pid}/task")]
        except OSError:
            continue
        yield f"  process {pid}, its threads {''.join(sorted(states))}: {command}"


def main(root, idle_s, processor_s):
    test, watch, ended = ["(before the first test)"], Watch(idle_s, processor_s), threading.Event()
    told = [False]

    def names():
        for line in sys.stdin:
            test[0] = line.rstrip("\n")
            watch.next_test()
            told[0] = False
        ended.set()                         # pytest's process is gone, or has ended its run

    threading.Thread(target=names, daemon=True).start()
    before = time.monotonic()
    while not ended.wait(LOOK_S):
        pids = tree(root, os.getpid())
        demand, busy = look(pids)
        now = time.monotonic()
        why = watch.seen(demand, busy, now - before)
        before = now
        if not test[0]:
            watch.next_test()               # between two tests
        elif why is not None:
            print(f"\nSTUCK: {test[0]}: {why}.", *_waits(pids), sep="\n", file=sys.stderr, flush=True)
            os.kill(root, signal.SIGABRT if told[0] else signal.SIGUSR1)
            if told[0]:
                return
            told[0] = True
            watch.next_test()               # as much again before it is ended the hard way


if __name__ == "__main__":
    main(int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]))
