"""The test build and the harness of printer delivery's tests (delivery/tests/harness/): the two
real ends of the wire agree. test_program.py plays the wire's lines itself, and so cannot show
that the harness says the same ones."""

import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path

WIRE = Path(__file__).resolve().parents[2] / "tests" / "harness" / "wire.py"


def harness_wire():
    """The harness's end alone: its other modules need what this suite does not install."""
    spec = importlib.util.spec_from_file_location("harness_wire", WIRE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class HarnessWire(unittest.TestCase):
    @unittest.skipIf(sys.platform == "win32", "the harness starts its processes as Unix does")
    def test_open_tick_and_close(self):
        wire = harness_wire()
        test_build = Path(os.environ["PENGUIN_TEST_PROGRAMS"]) / "connector-test-build"
        with tempfile.TemporaryDirectory() as home:
            self.assertEqual(wire.open_tick_and_close(wire.program(str(test_build)), home), "rust")


if __name__ == "__main__":
    unittest.main()
