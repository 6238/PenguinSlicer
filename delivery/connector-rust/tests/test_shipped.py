"""scripts/shipped.py, which scripts/build.sh runs on the file that users get: it finds each part
of the test build in a program that holds it, so a file it passes holds none."""

import os
import sys
import unittest
from pathlib import Path

from programs import EXE

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import shipped  # noqa: E402  (found through the path above)


class Shipped(unittest.TestCase):
    def test_each_part_of_the_test_build_is_found(self):
        programs = Path(os.environ["PENGUIN_TEST_PROGRAMS"])
        connector = (programs / ("penguinslicer-connector" + EXE)).read_bytes()
        whole = (programs / ("connector-test-build" + EXE)).read_bytes()
        wire, limits = shipped.TEST_ONLY.values()
        self.assertIn(limits, shipped.wrong(connector))
        self.assertIn(wire, shipped.wrong(whole))
        for text in shipped.TEST_ONLY:
            connector = connector.replace(text, b"")
        self.assertEqual(shipped.wrong(connector), [])


if __name__ == "__main__":
    unittest.main()
