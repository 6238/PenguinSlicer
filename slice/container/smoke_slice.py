"""Slice the sample part with the real Orca, as the slice service runs it, and say how it went.

The slice container's image runs it while it is built (as root, before Orca has a user of
its own) and its checks run it again as the slice service, with Orca as its own user
(slice/container/check-container.sh). It shows what only the real Orca in the image can: that
Orca starts and slices on this machine's architecture with the image's libraries and, run
as its own user, with only its scratch folder to write in. Exit status 0 when the sliced
file was made, 1 otherwise; one JSON line either way.

    python slice/container/smoke_slice.py [--work <folder>]
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

from penguin_slice.slicer import SAMPLE_STL, SliceError, orca_user, slice_stl

TIME_LIMIT_S = 120     # a hang guard: the sample part slices in a second or two


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--work", help="the folder its files go in (a new folder of it)")
    args = parser.parse_args(argv)
    user = orca_user()
    with tempfile.TemporaryDirectory(prefix="smoke-slice-", dir=args.work) as folder:
        line = {"event": "smoke_slice", "orca_user": user.name if user else None}
        try:
            result = slice_stl(SAMPLE_STL, Path(folder) / "out", timeout_s=TIME_LIMIT_S)
        except SliceError as exc:
            print(json.dumps({**line, "ok": False, "error_code": exc.error_code, "detail": exc.details[-2000:]}))
            return 1
        print(json.dumps({**line, "ok": True, "layers": result.layer_count, "peak_kb": result.peak_rss_kb,
                          "seconds": result.wall_s, "cpu_s": result.cpu_s}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
