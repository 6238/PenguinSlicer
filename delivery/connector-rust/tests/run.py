"""Run the tests of this folder in random order, quietly: `run.py [<seed>]`."""

import random
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).parent


def each(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from each(item)
        else:
            yield item


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else random.randrange(10**6)
    # By name first: the order the files are found in is the system's.
    tests = sorted(each(unittest.defaultTestLoader.discover(str(HERE), top_level_dir=str(HERE))),
                   key=lambda test: test.id())
    random.Random(seed).shuffle(tests)
    ended = unittest.TextTestRunner(verbosity=1, durations=3).run(unittest.TestSuite(tests))
    if not ended.wasSuccessful():
        sys.exit(f"the order: tests/run.py {seed}")


if __name__ == "__main__":
    main()
