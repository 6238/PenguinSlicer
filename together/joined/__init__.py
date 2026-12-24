"""The joined suite's fixtures: the two servers started from their start commands, and the
page that drives the front server over HTTP as the wizard does. The browser tests of a later
batch drive the same two servers through a browser instead of `Page`."""

import sys
from pathlib import Path

# What every suite's tests share, for a tool that uses this package without pytest.
_SHARED = str(Path(__file__).resolve().parents[2] / "test_support")
if _SHARED not in sys.path:
    sys.path.append(_SHARED)
