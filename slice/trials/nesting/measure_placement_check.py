#!/usr/bin/env python3
"""Time the check of a plate configuration (POST /slices, no Orca run): the placement check
on shadows (contracts/plate-configuration.md, "The spacing rule: shadows") on the heaviest
plates the repository has and on made-up worst cases (slice/README-details.md, "The cost
of the spacing rule").

Each run makes a new slice service in a folder of --work (a stand-in executor that never
runs a slice job), uploads the plate's parts through POST /parts (not timed), then times
POST /slices once. The answer's status and code are printed with the time, and the
process's resident peak (VmHWM) after the run, so one plate a process gives its own peak:

    uv run --project slice python slice/trials/nesting/measure_placement_check.py --list
    uv run --project slice python slice/trials/nesting/measure_placement_check.py --plate dense-corners --repeat 3

It lives with the measurement of nested parts rather than under slice/scripts/, since it
reads the real parts' plates from slice/tests/frc_parts.py and the bricked layout from
measure_nesting.py beside it.

The made-up parts are dense corners: an L 30 mm square with arms 6 mm wide, 10 mm tall, its
outline cut into 39,321 points so that it has exactly 157,284 triangles (limits.MAX_PART_TRIANGLES),
every one of them on the outline, the worst a part of that many triangles can do to an
outline. 150 of them nest in diagonal chains, every shadow 5.01 mm from its neighbours'
while their footprints overlap, so every neighbouring pair is measured in full.

The hostile plates put a part of 39,321 separate tiny tetrahedra (dust, 157,284 triangles)
in the hole of a ring of 156,000 triangles, so that tens of thousands of anchors lie deep
inside the ring's footprint; the fan ring adds long thin overlapping triangles that bring
hundreds of millions of pairs of segments within reach of the dust. They show the work
bound of the check (plate.WORK_PAIRS): the plates under it are accepted, those over it are
refused by their footprints, and none takes much longer than the bound's measuring. The
dust alone, 150 instances each laid by a rotation of its own, shows the bound on the
outlines the check makes (plate.OUTLINE_SEGMENTS). The lattices, up to 150 instances of a
part of three clouds of dust at the corners of a triangle 150 mm across, every footprint
overlapping every other while no outlines come near, show the bound on the outlines it
places and the anchors it gathers for its pairs (plate.PLACING_WORK).
"""
import argparse
import hashlib
import json
import math
import shutil
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

SLICE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SLICE / "tests"))
sys.path.insert(0, str(SLICE / "scripts"))
sys.path.insert(0, str(SLICE / "trials" / "nesting"))

import frc_parts  # noqa: E402
from measure_plate import mesh_stl  # noqa: E402
from penguin_slice import limits  # noqa: E402
from penguin_slice.errors import error_report  # noqa: E402
from penguin_slice.jobs import JobPool  # noqa: E402
from penguin_slice.mesh import read_binary_stl, turned_footprint  # noqa: E402
from penguin_slice.plate import quaternion_matrix  # noqa: E402
from penguin_slice.web import create_app, slice_worker  # noqa: E402

USER_KEY = "measure-placement-check"
CORNER_MM, ARM_MM, HEIGHT_MM = 24.0, 5.0, 10.0
GAP_MM = 5.01
PLATE = (0.0, 0.0, 340.0, 320.0)
MARGIN_MM = 3.0


def dense_corner(points=None, stretch=1.0):
    """A dense corner's STL: the L's outline in `points` points (4 x points triangles), fanned
    from inside the corner square; `stretch` (near 1) makes parts of different bytes."""
    points = points or limits.MAX_PART_TRIANGLES // 4
    size = CORNER_MM * stretch
    corners = [(0, 0), (size, 0), (size, ARM_MM), (ARM_MM, ARM_MM), (ARM_MM, size), (0, size)]
    lengths = [math.dist(corners[i], corners[(i + 1) % 6]) for i in range(6)]
    counts = [int(points * length / sum(lengths)) for length in lengths]
    counts[0] += points - sum(counts)
    outline = []
    for i, count in enumerate(counts):
        (x0, y0), (x1, y1) = corners[i], corners[(i + 1) % 6]
        t = np.arange(count) / count
        outline.append(np.stack([x0 + (x1 - x0) * t, y0 + (y1 - y0) * t], axis=1))
    outline = np.concatenate(outline)
    n = len(outline)
    centre = n * 2
    vertices = np.vstack([np.hstack([outline, np.zeros((n, 1))]), np.hstack([outline, np.full((n, 1), HEIGHT_MM)]),
                          [[ARM_MM / 2, ARM_MM / 2, 0.0], [ARM_MM / 2, ARM_MM / 2, HEIGHT_MM]]])
    i = np.arange(n)
    j = (i + 1) % n
    faces = np.concatenate([np.stack([np.full(n, centre), j, i], axis=1),
                            np.stack([np.full(n, centre + 1), n + i, n + j], axis=1),
                            np.stack([i, j, n + j], axis=1), np.stack([i, n + j, n + i], axis=1)])
    return mesh_stl(vertices, faces, label=b"measure_placement_check dense corner")


def nested_places(count):
    """`count` places (x, y) of corners in nested chains, every corner GAP_MM from its
    neighbours' outlines (footprints overlapping along a chain), inside the plate's margins."""
    step = ARM_MM + GAP_MM
    shape = Polygon([(0, 0), (CORNER_MM, 0), (CORNER_MM, ARM_MM), (ARM_MM, ARM_MM), (ARM_MM, CORNER_MM),
                     (0, CORNER_MM)])

    def clear(shift):
        moved = Polygon([(x + shift[0], y + shift[1]) for x, y in shape.exterior.coords])
        chain = [Polygon([(x + k * step, y + k * step) for x, y in shape.exterior.coords]) for k in range(-8, 9)]
        return min(moved.distance(c) for c in chain) >= GAP_MM - 1e-9

    across = next(s for s in np.arange(step, 3 * CORNER_MM, 0.01) if clear((s, 0.0)))
    half = CORNER_MM / 2
    low_x, low_y = PLATE[0] + MARGIN_MM + 0.5, PLATE[1] + MARGIN_MM + 0.5
    high_x, high_y = PLATE[2] - MARGIN_MM - CORNER_MM - 0.5, PLATE[3] - MARGIN_MM - CORNER_MM - 0.5
    places = []
    for a in range(-40, 40):
        for k in range(0, 40):
            x, y = low_x + a * across + k * step, low_y + k * step
            if low_x <= x <= high_x and low_y <= y <= high_y:
                places.append((round(x + half, 6), round(y + half, 6)))
    places.sort(key=lambda p: (p[1], p[0]))
    if len(places) < count:
        raise SystemExit(f"only {len(places)} nested places fit the plate, not {count}")
    return places[:count]


def _part(name, data):
    return {"name": name, "sha256": hashlib.sha256(data).hexdigest(), "units": "mm"}


def _configuration(parts, instances, supports=False):
    return {"plate_id": "measure-plate", "submission_id": "measure-submission", "parts": parts,
            "instances": instances, "overrides": {"enable_support": "1" if supports else "0"}}


def dense_plate(kind):
    corner = dense_corner()
    places = nested_places(limits.MAX_INSTANCES)
    if kind == "dense-corners-25-parts":
        files = {f"corner{k}": dense_corner(stretch=1.0 + 1e-6 * k) for k in range(25)}
        parts = {ref: _part(f"Corner {k}", data) for k, (ref, data) in enumerate(files.items())}
        instances = [{"ref": f"corner{k % 25}", "orientation": "+z", "angle": 0, "x": x, "y": y}
                     for k, (x, y) in enumerate(places)]
        return list(files.values()), _configuration(parts, instances)
    parts = {"corner": _part("Corner", corner)}
    if kind == "dense-corners":
        instances = [{"ref": "corner", "orientation": "+z", "angle": 0, "x": x, "y": y} for x, y in places]
    elif kind == "dense-corners-150-turns":
        # Each instance laid by its own rotation about the vertical, undone by its angle: 150
        # turns of the part to project, the same shapes in the same places on the plate (the
        # footprint's centre of each turn moved back to where the unturned one's would be).
        mesh = read_binary_stl(corner, "Corner")
        centre = np.asarray(turned_footprint(mesh, quaternion_matrix([1.0, 0.0, 0.0, 0.0]))["offset"][:2])
        instances = []
        for k, (x, y) in enumerate(places):
            half = math.radians(k) / 2
            rotation = [math.cos(half), 0.0, 0.0, math.sin(half)]
            turned = np.asarray(turned_footprint(mesh, quaternion_matrix(rotation))["offset"][:2])
            c, s = math.cos(math.radians(-k)), math.sin(math.radians(-k))
            back = np.array([c * turned[0] - s * turned[1], s * turned[0] + c * turned[1]])
            instances.append({"ref": "corner", "rotation": rotation, "angle": (360 - k) % 360,
                              "x": round(x - centre[0] + back[0], 6), "y": round(y - centre[1] + back[1], 6)})
    else:                                               # dense-corners-piled: 150 on one spot
        instances = [{"ref": "corner", "orientation": "+z", "angle": 0, "x": 170.0, "y": 160.0}] * 150
    return [corner], _configuration(parts, instances)


RING_OUT_MM, RING_IN_MM, DUST_HALF_MM = 14.0, 10.0, 3.0


def ring(fan=False, segments=2000):
    """A ring 28 mm across with a hole 20 mm across, 5 mm tall, its outer wall slightly
    conical and cut into bands so that it has 156,000 triangles (rows 36; 35 with `fan`). With
    `fan`, its top and bottom each also carry a fan of 2,000 long thin triangles, each from a
    corner of the hole to two corners of the outer edge a sixth of the way round, which reach
    0.3 mm into the hole and overlap one another: the outlines' pairs of segments then come
    within a few millimetres of the dust by the hundred million."""
    rows = 35 if fan else 36
    t = np.linspace(0, 2 * np.pi, segments, endpoint=False)
    s, h = segments, 5.0
    zs = np.linspace(0, h, rows + 1)
    outer = np.concatenate([np.stack([(RING_OUT_MM + z / h) * np.cos(t), (RING_OUT_MM + z / h) * np.sin(t),
                                      np.full_like(t, z)], 1) for z in zs])
    inner = np.concatenate([np.stack([RING_IN_MM * np.cos(t), RING_IN_MM * np.sin(t), np.full_like(t, z)], 1)
                            for z in (0.0, h)])
    i = np.arange(s)
    j = (i + 1) % s
    faces = []
    for k in range(rows):
        faces += [np.stack([i + k * s, j + k * s, j + (k + 1) * s], 1), np.stack([i + k * s, j + (k + 1) * s,
                                                                                 i + (k + 1) * s], 1)]
    ib, it, ibj, itj = i + (rows + 1) * s, i + (rows + 2) * s, j + (rows + 1) * s, j + (rows + 2) * s
    ot, otj = i + rows * s, j + rows * s
    faces += [np.stack([ib, itj, ibj], 1), np.stack([ib, it, itj], 1), np.stack([ot, otj, itj], 1),
              np.stack([ot, itj, it], 1), np.stack([i, ibj, j], 1), np.stack([i, ib, ibj], 1)]
    if fan:
        o1, o2 = (i + s // 6) % s, (i + s // 6 + 1) % s
        faces += [np.stack([it, ot[o1], ot[o2]], 1), np.stack([ib, o2, o1], 1)]
    return mesh_stl(np.concatenate([outer, inner]), np.concatenate(faces), label=b"measure_placement_check ring")


def dust(count=39_321, size=0.03):
    """A part of `count` separate tetrahedra 0.03 mm across and 0.5 mm tall on a grid 6 mm
    square (4 x count triangles, 157,284 at the default): every one a separate piece of the
    outline, so every one has its own anchor."""
    side = int(np.ceil(np.sqrt(count)))
    xs = np.linspace(-DUST_HALF_MM, DUST_HALF_MM, side)
    centres = np.array([(x, y) for x in xs for y in xs][:count])
    base = np.array([[0, 0, 0], [size, 0, 0], [0, size, 0], [0, 0, 0.5]], dtype=float)
    vertices = (base[None] + np.concatenate([centres, np.zeros((count, 1))], axis=1)[:, None]).reshape(-1, 3)
    faces = (np.array([[0, 2, 1], [0, 1, 3], [1, 2, 3], [0, 3, 2]])[None] + 4 * np.arange(count)[:, None, None])
    return mesh_stl(vertices, faces.reshape(-1, 3), label=b"measure_placement_check dust")


def ring_plate(pairs, fan=False):
    """Rings, each with the dust in its hole, the dust 5.76 mm or more from the ring (5.46 mm
    from the fan's triangles): `pairs` of them, up to the 72 that fit the plate."""
    ring_stl, dust_stl = ring(fan), dust()
    step = 2 * (RING_OUT_MM + 1) + 5.5
    places = [(x, y) for y in np.arange(PLATE[1] + MARGIN_MM + RING_OUT_MM + 1.5, PLATE[3] - MARGIN_MM - 15.5, step)
              for x in np.arange(PLATE[0] + MARGIN_MM + RING_OUT_MM + 1.5, PLATE[2] - MARGIN_MM - 15.5, step)]
    instances = []
    for x, y in places[:pairs]:
        instances += [{"ref": "ring", "orientation": "+z", "angle": 0, "x": float(x), "y": float(y)},
                      {"ref": "dust", "orientation": "+z", "angle": 0, "x": float(x), "y": float(y)}]
    parts = {"ring": _part("Ring", ring_stl), "dust": _part("Dust", dust_stl)}
    return [ring_stl, dust_stl], _configuration(parts, instances)


def dust_plate(turns):
    """150 instances of the dust 10 mm apart, their footprints overlapping: laid flat, or
    each by a rotation of its own about the vertical (2.3 degrees more each), so that the
    check makes 150 outlines of 117,963 segments, past its bound on the outlines it makes."""
    data = dust()
    instances = []
    for k in range(limits.MAX_INSTANCES):
        place = {"angle": 0, "x": 60.0 + (k % 15) * 10.0, "y": 60.0 + (k // 15) * 10.0}
        if turns:
            half = math.radians(k * 2.3) / 2
            instances.append({"ref": "dust", "rotation": [math.cos(half), 0.0, 0.0, math.sin(half)], **place})
        else:
            instances.append({"ref": "dust", "orientation": "+z", **place})
    return [data], _configuration({"dust": _part("Dust", data)}, instances)


def lattice(count=39_321, cloud=1.0, size=0.03, reach=150.0):
    """A part of `count` separate tetrahedra 0.03 mm across in three clouds 1 mm square at
    the corners of a triangle 150 mm across (4 x count triangles, 157,284 at the default):
    a footprint nearly as large as the plate allows, an outline of tens of thousands of
    segments, and almost nothing of it near anything."""
    per = count // 3
    side = int(np.ceil(np.sqrt(per)))
    xs = np.linspace(0, cloud, side)
    grid = np.array([(x, y) for x in xs for y in xs][:per])
    centres = np.concatenate([grid, grid + (reach, 0.0), grid + (0.0, reach)])
    centres = np.concatenate([centres, grid[:count - len(centres)]])
    base = np.array([[0, 0, 0], [size, 0, 0], [0, size, 0], [0, 0, 0.5]], dtype=float)
    vertices = (base[None] + np.concatenate([centres, np.zeros((len(centres), 1))], axis=1)[:, None]).reshape(-1, 3)
    faces = (np.array([[0, 2, 1], [0, 1, 3], [1, 2, 3], [0, 3, 2]])[None] + 4 * np.arange(len(centres))[:, None, None])
    return mesh_stl(vertices, faces.reshape(-1, 3), label=b"measure_placement_check lattice")


def lattice_plate(count):
    """`count` instances of the lattice on a grid 7 mm square, 10 to a row: every footprint
    overlaps every other while the clouds stay 5.97 mm apart, so no two outlines share a
    square and almost no pair of segments comes within the spacing, yet every pair is near
    and each places a whole outline (the bound on the outlines placed, plate.PLACING_WORK)."""
    data = lattice()
    instances = [{"ref": "lattice", "orientation": "+z", "angle": 0,
                  "x": 90.0 + (k % 10) * 7.0, "y": 90.0 + (k // 10) * 7.0} for k in range(count)]
    return [data], _configuration({"lattice": _part("Lattice", data)}, instances)


def frc_plate(name, supports):
    configuration = frc_parts.plate_configuration(frc_parts.PLATES[name])
    configuration["overrides"] = {"enable_support": "1" if supports else "0"}
    return frc_parts.files_for(configuration), configuration


def brick_plate(gap, supports):
    """Two Elevator Block Tops nested like bricks, their shadows `gap` apart
    (slice/trials/nesting/measure_nesting.py)."""
    import measure_nesting
    first, second = measure_nesting.plate_real_brick("elevator-block-top", gap)
    instances = [frc_parts.instance(ref, x, y, angle) for _, ref, _, angle, x, y in (first, second)]
    configuration = frc_parts.plate_configuration(instances)
    configuration["overrides"] = {"enable_support": "1" if supports else "0"}
    return frc_parts.files_for(configuration), configuration


PLATES = {
    **{f"frc-{name}-{'on' if s else 'off'}": (lambda n=name, s=s: frc_plate(n, s))
       for name in ("mixed", "four-each-a", "four-each-b", "full-elevator-block-bottom-inner",
                    "full-clamps-and-spacers", "full-pulleys")
       for s in (False, True) if not (s and name.startswith("full"))},
    "frc-full-elevator-block-bottom-inner-spaced-on": lambda: frc_plate("full-elevator-block-bottom-inner-spaced",
                                                                        True),
    "frc-tops-bricked-12.01-on": lambda: brick_plate(12.01, True),
    "frc-tops-bricked-5.01-off": lambda: brick_plate(5.01, False),
    **{kind: (lambda k=kind: dense_plate(k)) for kind in ("dense-corners", "dense-corners-150-turns",
                                                           "dense-corners-25-parts", "dense-corners-piled")},
    "rings-and-dust-1": lambda: ring_plate(1),
    "rings-and-dust-13": lambda: ring_plate(13),
    "rings-and-dust-72": lambda: ring_plate(72),
    "fan-ring-and-dust-1": lambda: ring_plate(1, fan=True),
    "fan-rings-and-dust-72": lambda: ring_plate(72, fan=True),
    "dust-150-flat": lambda: dust_plate(False),
    "dust-150-turns": lambda: dust_plate(True),
    **{f"lattice-{count}": (lambda c=count: lattice_plate(c)) for count in (4, 20, 40, 60, 150)},
}


def _peak_kb():
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmHWM:"):
            return int(line.split()[1])
    return None


def measure(name, work):
    files, configuration = PLATES[name]()
    folder = Path(tempfile.mkdtemp(prefix=f"{name}-", dir=work))
    try:
        pool = JobPool(slice_worker, executor=type("Held", (), {"submit": lambda self, *a: None})(),
                       error_report=error_report)
        client = create_app(folder, pool, start_sweeper=False).test_client()
        headers = {"X-Penguin-User-Key": USER_KEY}
        for data in files:
            answer = client.post("/parts?units=mm", data=data, headers=headers,
                                 content_type="application/octet-stream",
                                 environ_overrides={"CONTENT_LENGTH": str(len(data))})
            assert answer.status_code == 201, answer.get_json()
        body = json.dumps(configuration)
        started = time.perf_counter()
        answer = client.post("/slices", data=body, headers=headers, content_type="application/json")
        seconds = time.perf_counter() - started
        report = answer.get_json() or {}
        return {"plate": name, "instances": len(configuration["instances"]),
                "parts": len(configuration["parts"]), "status": answer.status_code, "code": report.get("code"),
                "seconds": round(seconds, 3), "peak_mb": round(_peak_kb() / 1024, 1)}
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--plate", choices=sorted(PLATES), action="append")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--work", default=tempfile.gettempdir())
    args = parser.parse_args(argv)
    if args.list or not args.plate:
        print("\n".join(sorted(PLATES)))
        return 0
    Path(args.work).mkdir(parents=True, exist_ok=True)
    for name in args.plate:
        for _ in range(args.repeat):
            print(json.dumps(measure(name, args.work)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
