"""One part's own settings with the real Orca (contracts/plate-configuration.md, "The settings of
one part"): on one plate, each part is sliced with its own.

Protects: what no fake shows, that Orca reads the settings the slice service writes for one
object and gives them to that object alone: its infill, its supports and its raft."""
import io
import re
import zipfile

import numpy as np

from helpers import box_stl, mesh_stl, phase_2
from penguin_slice.mesh import read_binary_stl
from test_orca import through_the_http_interface


def table_stl():
    """A 30 x 30 x 8 mm block on a 12 x 12 x 10 mm foot: with supports on, its edges are held up."""
    foot, block = (read_binary_stl(box_stl(*size, origin=origin), "x") for size, origin in
                   (((12, 12, 10.5), (9, 9, 0)), ((30, 30, 8), (0, 0, 10))))
    return mesh_stl(np.vstack([foot.vertices, block.vertices]), np.vstack([foot.faces, block.faces + len(foot.vertices)]))


TABLE = table_stl()
OBJECT_START = re.compile(r"; printing object (.+) id:\d+ copy \d+")


def drawn(work, own, overrides):
    """The plate of a Left and a Right part of one shape, `own` the Left's settings:
    {"Left #1" and "Right #1": {"features": {kind: extruding moves}, "first": its own first height}}."""
    at = [{"ref": ref, "orientation": "+z", "angle": 0, "x": x, "y": 160.0} for ref, x in (("l", 100.0), ("r", 220.0))]
    plate = phase_2({"l": ("Left", TABLE), "r": ("Right", TABLE)}, at, overrides=overrides)
    plate["parts"]["l"]["overrides"] = own
    _stages, report, data, _summary = through_the_http_interface(work, plate, [TABLE])
    assert report["state"] == "done", report
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        gcode = zf.read("Metadata/plate_1.gcode").decode()
    found = {name: {"features": {}, "first": None} for name in ("Left #1", "Right #1")}
    now = kind = height = None
    for line in gcode.splitlines():
        start = OBJECT_START.fullmatch(line)
        if start:
            now, kind = found[start.group(1)], None       # its first line of a kind names the kind
        elif line.startswith("; stop printing object ") and " copy " in line:
            now = None
        elif line.startswith("; FEATURE: "):
            kind = line.removeprefix("; FEATURE: ")
        elif line.startswith("; Z_HEIGHT: "):
            height = float(line.removeprefix("; Z_HEIGHT: "))
        elif now is not None and kind and re.match(r"G[123] .*E\.?\d", line):
            now["features"][kind] = now["features"].get(kind, 0) + 1
            if now["first"] is None and not kind.startswith("Support"):
                now["first"] = height
    print({name: (part["first"], part["features"]) for name, part in found.items()})
    return found["Left #1"], found["Right #1"]


def test_each_part_is_sliced_with_its_own_infill_and_supports(tmp_path):
    left, right = drawn(tmp_path, {"sparse_infill_density": "60%", "enable_support": "1"},
                        {"enable_support": "0", "sparse_infill_density": "15%"})
    assert left["features"]["Sparse infill"] > 2 * right["features"]["Sparse infill"] > 0
    assert left["features"]["Support"] > 0 and "Support" not in right["features"]


def test_only_the_part_with_a_raft_stands_on_one(tmp_path):
    left, right = drawn(tmp_path, {"raft_layers": "3"}, {"enable_support": "0", "raft_layers": "0"})
    assert left["first"] > right["first"] + 1 and "Support" not in right["features"]
