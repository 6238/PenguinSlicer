"""Run the tests of this folder in random order, quietly: `run.py [<seed>]`."""

import random
import subprocess
import sys
import unittest
from pathlib import Path

from programs import Hung

HERE = Path(__file__).parent


def each(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from each(item)
        else:
            yield item


class Result(unittest.TextTestResult):
    """The first program that hangs ends the run: whatever holds one holds the rest, each to its
    guard, and the run would tell its one fault after a quarter of an hour."""

    def ended_by(self, kind):
        if issubclass(kind, (Hung, subprocess.TimeoutExpired)):
            self.stream.writeln("\na program hung: the tests after it were not run")
            self.stop()

    def addError(self, test, err):
        super().addError(test, err)
        self.ended_by(err[0])

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.ended_by(err[0])


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else random.randrange(10**6)
    # By name first: the order the files are found in is the system's.
    tests = sorted(each(unittest.defaultTestLoader.discover(str(HERE), top_level_dir=str(HERE))),
                   key=lambda test: test.id())
    random.Random(seed).shuffle(tests)
    ended = unittest.TextTestRunner(verbosity=1, durations=3, resultclass=Result).run(unittest.TestSuite(tests))
    if not ended.wasSuccessful():
        sys.exit(f"the order: tests/run.py {seed}")


if __name__ == "__main__":
    main()
