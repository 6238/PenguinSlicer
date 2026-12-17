"""Slice the sample part with the real Orca, as the slice service runs it, and say how it went.

The slice container's image runs it while it is built (as root, before Orca has a user of
its own) and its checks run it again as the slice service, with Orca as its own user
(slice/container/check-container.sh). It shows what only the real Orca in the image can: that
Orca starts and slices on this machine's architecture with the image's libraries and, run
as its own user, with only its scratch folder to write in.

Two slices, one JSON line each:

  smoke_slice        the sample part alone, with the built-in default's profiles, which are
                     the image's own files.
  smoke_slice_plate  the sample part as a plate of the profile catalog's printer type and
                     nozzle (the H2S's 0.6 mm High Flow nozzle with Generic PETG), read and
                     sliced by the slice service's own code for a plate configuration
                     (service.read_plate_configuration, service.slice_plate_configuration), so
                     Orca is given the catalog's assembled printer and filament profiles as a
                     slice job gives them. On Thu 2026-12-17 a release handed Orca those files
                     from a folder in /tmp, which Orca's own user cannot reach in the slice
                     container: every slice crashed there while the build machine, one user,
                     sliced (slice/README-details.md, "The slice container's checks").

Exit status 0 when both sliced files were made, 1 otherwise.

    python slice/container/smoke_slice.py [--work <folder>]
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

from penguin_slice.errors import error_report
from penguin_slice.part_store import PartStore
from penguin_slice.service import read_plate_configuration, slice_plate_configuration, upload_part
from penguin_slice.slicer import SAMPLE_STL, SliceError, orca_user, slice_stl
from penguin_slice.start_slice import PLATE

TIME_LIMIT_S = 120     # a hang guard: the sample part slices in a second or two
STORE_BYTES = 64 * 1024 * 1024
USER_KEY = "smoke-slice"
# The plate (PLATE) is the start-up slice's, which every slice service process slices before it
# answers healthy (slice/README-details.md, "The start-up slice"): a printer type and nozzle of the
# catalog, so its printer and filament profiles are assembled, with a filament and Orca print
# settings that fit it. This check slices it again by hand, beside the checks only it can make.


def sample_part(folder, line):
    try:
        result = slice_stl(SAMPLE_STL, Path(folder) / "out", timeout_s=TIME_LIMIT_S)
    except SliceError as exc:
        return {**line, "ok": False, "error_code": exc.error_code, "detail": exc.details[-2000:]}
    return {**line, "ok": True, "layers": result.layer_count, "peak_kb": result.peak_rss_kb,
            "seconds": result.wall_s, "cpu_s": result.cpu_s}


def catalog_plate(folder, line):
    folder = Path(folder)
    line = {**line, "printer": PLATE["printer"], "nozzle_flow": PLATE["nozzle_flow"]}
    try:
        store = PartStore(folder / "store", STORE_BYTES)
        record = upload_part(store, USER_KEY, "mm", SAMPLE_STL.read_bytes())[0]
        data = {"plate_id": "smoke-slice", "submission_id": "smoke-slice",
                "parts": {"sample": {"name": "Sample", "sha256": record["sha256"], "units": "mm"}},
                "instances": [{"ref": "sample", "orientation": "+z", "angle": 0, "x": 150.0, "y": 150.0}], **PLATE}
        configuration = read_plate_configuration(data, lambda digest, units: store.get(USER_KEY, digest, units))
        configuration.time_limit_s = TIME_LIMIT_S
        sliced = slice_plate_configuration(configuration, folder / "out")
    except Exception as exc:     # every failure is a line of its own, as the slice service would report it
        report = error_report(exc)
        return {**line, "ok": False, "error_code": report["code"], "detail": str(report.get("detail", ""))[-2000:]}
    return {**line, "ok": True, "layers": sliced.summary["layer_count"], "peak_kb": sliced.peak_rss_kb,
            "seconds": sliced.wall_s, "cpu_s": sliced.cpu_s}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--work", help="the folder its files go in (a new folder of it for each slice)")
    args = parser.parse_args(argv)
    user = orca_user()
    lines = []
    for event, run in (("smoke_slice", sample_part), ("smoke_slice_plate", catalog_plate)):
        with tempfile.TemporaryDirectory(prefix="smoke-slice-", dir=args.work) as folder:
            lines.append(run(folder, {"event": event, "orca_user": user.name if user else None}))
        print(json.dumps(lines[-1]), flush=True)
    return 0 if all(line["ok"] for line in lines) else 1


if __name__ == "__main__":
    sys.exit(main())
