"""Pad a sliced file the stand-in Orca wrote to an exact size, for the joined suite's tests of
the limit on a sliced file: `python -I -S pad_sliced.py <file.gcode.3mf> <size in bytes>`.

The padding is one more member of the archive, stored uncompressed, so the file stays a valid
archive with everything the stand-in wrote in it. A member's cost beyond its data is fixed by
its name, so an empty member measures it and the real one is sized to land exactly."""

import sys
import zipfile
from pathlib import Path

NAME = "Metadata/joined-suite-padding.bin"


def with_member(source, target, data_bytes):
    target.write_bytes(source)
    with zipfile.ZipFile(target, "a") as archive:
        archive.writestr(zipfile.ZipInfo(NAME, (2026, 1, 1, 0, 0, 0)), b"\0" * data_bytes,
                         compress_type=zipfile.ZIP_STORED)
    return target.stat().st_size


def main(argv):
    path, size = Path(argv[1]), int(argv[2])
    original = path.read_bytes()
    overhead = with_member(original, path, 0) - len(original)
    data_bytes = size - len(original) - overhead
    if data_bytes < 0:
        raise SystemExit(f"{path} is {len(original)} bytes, more than {size} less a member")
    written = with_member(original, path, data_bytes)
    if written != size:
        raise SystemExit(f"padded {path} to {written} bytes, not {size}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
