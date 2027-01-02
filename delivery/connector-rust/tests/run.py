"""Run the modules' own tests, then the tests of this folder in random order, quietly: `run.py [<seed>]`.

No test passes or fails by how long it took. One over SLOW_S passes and is named at the end. One that is
stuck is ended by test_support/stuck_watch.py, which counts the time in which nothing in it could run, and
not the time that a busy computer takes: on Linux, since it reads /proc. On Mac and Windows only the build
workflow's own limit ends one. The log then holds what it takes to find it: the order, printed first, and
where every thread stood once the test had run for LONG_S, which ends nothing."""

import faulthandler
import os
import random
import signal
import subprocess
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).parent
WATCH = HERE.parents[2] / "test_support"
SLOW_S = 5.0
#: Seconds in which nothing in a test could run, and of processor time: then it is stuck.
IDLE_S, PROCESSOR_S = 60, 900
LONG_S = 60
MODULES = ["cargo", "test", "-q", "--locked", "--offline", "--features", "test-build", "--lib"]


class Stuck(AssertionError):
    pass


class Watch:
    def __init__(self):
        self.process, self.test = None, ""
        if not Path("/proc/self/schedstat").exists():
            return
        # What a run leaves behind when it is cut off or stuck would run on for ever.
        signal.signal(signal.SIGTERM, lambda *_: (self.end_all(), sys.exit(143)))
        signal.signal(signal.SIGUSR1, self.stuck)
        self.process = subprocess.Popen(
            [sys.executable, "-I", "-S", str(WATCH / "stuck_watch.py"), str(os.getpid()), str(IDLE_S),
             str(PROCESSOR_S)], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True,
            start_new_session=True)

    def tell(self, test):
        """The test that begins, `""` at its end."""
        self.test = test
        if self.process is not None:
            self.process.stdin.write(test + "\n")
            self.process.stdin.flush()
        elif test:
            faulthandler.dump_traceback_later(LONG_S)
        else:
            faulthandler.cancel_dump_traceback_later()

    def end_all(self):
        sys.path.insert(0, str(WATCH))
        from stuck_watch import tree
        for pid in tree(os.getpid(), self.process.pid)[1:]:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

    def stuck(self, *_):
        faulthandler.dump_traceback()  # of every thread: what is waited for may stand in another
        self.end_all()
        raise Stuck(f"{self.test} is stuck: the line that begins STUCK says how that was decided")


def each(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from each(item)
        else:
            yield item


class Result(unittest.TextTestResult):
    watch, slow = None, []

    def startTest(self, test):
        super().startTest(test)
        self.began = time.monotonic()
        self.watch.tell(test.id())

    def stopTest(self, test):
        self.watch.tell("")
        took = time.monotonic() - self.began
        if took > SLOW_S:
            self.slow.append((took, test.id()))
        super().stopTest(test)


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else random.randrange(10**6)
    # By name first: the order the files are found in is the system's.
    tests = sorted(each(unittest.defaultTestLoader.discover(str(HERE), top_level_dir=str(HERE))),
                   key=lambda test: test.id())
    random.Random(seed).shuffle(tests)
    print(f"the order: tests/run.py {seed}", flush=True)
    watch = Result.watch = Watch()
    watch.tell("the modules' own tests")
    if subprocess.run(MODULES, cwd=HERE.parent).returncode:
        sys.exit("the modules' own tests failed")
    watch.tell("")
    ended = unittest.TextTestRunner(verbosity=1, resultclass=Result).run(unittest.TestSuite(tests))
    for took, test in sorted(Result.slow, reverse=True):
        print(f"SLOW: {test} took {took:.1f} s, over the target of {SLOW_S:g} s. That fails nothing.")
    if not ended.wasSuccessful():
        sys.exit(1)


if __name__ == "__main__":
    main()
