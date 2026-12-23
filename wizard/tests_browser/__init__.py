"""The browser tests and the tools that draw the same pages. test_support/, which every suite's tests
share, is on the path here, for the tools that are run without pytest."""
import sys
from pathlib import Path

_SHARED = str(Path(__file__).resolve().parents[2] / "test_support")
if _SHARED not in sys.path:
    sys.path.append(_SHARED)
