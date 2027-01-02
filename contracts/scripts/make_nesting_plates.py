#!/usr/bin/env python3
"""Write the shared plates of nested parts for the two placement checks, and their parts;
check every shared plate against the spacing rule measured on shadows.

contracts/plate-configuration.md, "Shared plates for the placement checks", fixes the set
and "The spacing rule: shadows" the rule. This script writes, beside the plates the slice
service's script writes (slice/scripts/make_placement_parts.py):

- three parts in contracts/examples/parts/: corner.stl (an L, 60 by 60 mm with arms 10 mm
  wide, 10 mm tall), ring.stl (80 by 70 mm with a hole of 60 by 50 mm, 10 mm tall) and
  ledge.stl (40 by 30 by 30 mm: a block 20 mm wide with a shelf at the top that overhangs
  it by 20 mm on one side);
- eight plates in contracts/examples/placement/: nested-pass.json, nested-fail.json,
  nested-supports-pass.json, nested-supports-fail.json, ring-pass.json, ring-fail.json,
  overhang-pass.json and overhang-fail.json.

The distances are computed here with geometry of this script's own, straight from the
contract's definition (the least distance over pairs of projected triangles), never with a
component's code. Standard library only, so any Python 3 runs it:

    python3 contracts/scripts/make_nesting_plates.py           # write the files
    python3 contracts/scripts/make_nesting_plates.py --check   # compare, and check every plate

`--check` fails when a file this script writes differs from its output, or when any plate of
contracts/examples/placement/ (the slice service's twenty-three included) has an `expected` that
the shadow rule does not give, or decides a spacing less than 0.01 mm - 1e-6 mm from its
figure. Deterministic: the checked-in files equal the output byte for byte.
"""
import hashlib
import json
import math
import struct
import sys
import uuid
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
PARTS = REPO / "contracts" / "examples" / "parts"
PLACEMENT = REPO / "contracts" / "examples" / "placement"

PLATE_MIN, PLATE_MAX, PLATE_HEIGHT = (0.0, 0.0), (340.0, 320.0), 340.0
MARGIN_MM, SPACING_MM, SPACING_RAFT_MM, SPACING_SUPPORTS_MM = 3.0, 5.0, 8.0, 12.0
STEP_MM = 0.01
PLACES = 6
SOLVED_TO_MM = 1e-6

ORIENTATION_MATRICES = {
    "+z": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "-z": ((1, 0, 0), (0, -1, 0), (0, 0, -1)),
    "+x": ((0, 0, -1), (0, 1, 0), (1, 0, 0)),
    "-x": ((0, 0, 1), (0, 1, 0), (-1, 0, 0)),
    "+y": ((1, 0, 0), (0, 0, -1), (0, 1, 0)),
    "-y": ((1, 0, 0), (0, 0, 1), (0, -1, 0)),
}


# ---- the parts: prisms of a plane region, wound outwards ------------------------------

def _prism(loops, caps, depth):
    """The closed surface of a plane region swept `depth` along its normal. `loops` are the
    region's boundaries with the region on their left (the outside counterclockwise, a hole
    clockwise), `caps` its triangles, counterclockwise. Points are (a, b, c) with c the sweep."""
    triangles = []
    for a, b, c in caps:
        triangles.append(((*a, depth), (*b, depth), (*c, depth)))
        triangles.append(((*a, 0.0), (*c, 0.0), (*b, 0.0)))
    for loop in loops:
        for i, a in enumerate(loop):
            b = loop[(i + 1) % len(loop)]
            triangles.append(((*a, 0.0), (*b, 0.0), (*b, depth)))
            triangles.append(((*a, 0.0), (*b, depth), (*a, depth)))
    return triangles


def _signed_volume(triangles):
    return sum(a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
               + a[2] * (b[0] * c[1] - b[1] * c[0]) for a, b, c in triangles) / 6


def _closed(triangles):
    """Every edge is used once in each direction: a closed surface of consistent winding."""
    edges = {}
    for t in triangles:
        for i in range(3):
            edge = (t[i], t[(i + 1) % 3])
            edges[edge] = edges.get(edge, 0) + 1
    return all(count == 1 and edges.get((b, a)) == 1 for (a, b), count in edges.items())


def corner_triangles():
    """An L seen from above: arms 60 mm long and 10 mm wide, 10 mm tall."""
    v = [(0.0, 0.0), (60.0, 0.0), (60.0, 10.0), (10.0, 10.0), (10.0, 60.0), (0.0, 60.0)]
    caps = [(v[3], v[4], v[5]), (v[3], v[5], v[0]), (v[3], v[0], v[1]), (v[3], v[1], v[2])]
    return _prism([v], caps, 10.0)


def ring_triangles():
    """A frame 80 by 70 mm around a hole of 60 by 50 mm, 10 mm tall."""
    outer = [(0.0, 0.0), (80.0, 0.0), (80.0, 70.0), (0.0, 70.0)]
    hole = [(10.0, 10.0), (10.0, 60.0), (70.0, 60.0), (70.0, 10.0)]
    (o0, o1, o2, o3), (h0, h3, h2, h1) = outer, hole
    caps = [(o0, o1, h1), (o0, h1, h0), (o1, o2, h2), (o1, h2, h1),
            (o2, o3, h3), (o2, h3, h2), (o3, o0, h0), (o3, h0, h3)]
    return _prism([outer, hole], caps, 10.0)


def ledge_triangles():
    """Seen from the side (x, z): a block 20 mm wide and 30 mm tall with a shelf from z 20 to
    30 that overhangs it by 20 mm towards +x; 30 mm deep along y."""
    v = [(0.0, 0.0), (20.0, 0.0), (20.0, 20.0), (40.0, 20.0), (40.0, 30.0), (0.0, 30.0)]
    caps = [(v[2], v[3], v[4]), (v[2], v[4], v[5]), (v[2], v[5], v[0]), (v[2], v[0], v[1])]
    swept = _prism([v], caps, 30.0)
    # (x, z, y) to (x, y, z) mirrors the sweep, so the winding is turned back.
    return [((a[0], a[2], a[1]), (c[0], c[2], c[1]), (b[0], b[2], b[1])) for a, b, c in swept]


PART_FILES = {
    "corner.stl": ("corner 60x60x10 mm, arms 10 mm wide", corner_triangles),
    "ring.stl": ("ring 80x70x10 mm, hole 60x50 mm", ring_triangles),
    "ledge.stl": ("ledge 40x30x30 mm, shelf overhanging 20 mm", ledge_triangles),
}


def _normal(a, b, c):
    u = [b[i] - a[i] for i in range(3)]
    w = [c[i] - a[i] for i in range(3)]
    n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
    length = math.sqrt(sum(x * x for x in n))
    return tuple(x / length for x in n)


def part_bytes(name):
    label, make = PART_FILES[name]
    triangles = make()
    assert _closed(triangles), name
    assert _signed_volume(triangles) > 0, name
    header = f"PenguinSlicer placement part {label}".encode()
    body = [header.ljust(80, b"\0")[:80], struct.pack("<I", len(triangles))]
    for a, b, c in triangles:
        body.append(struct.pack("<12fH", *_normal(a, b, c), *a, *b, *c, 0))
    return b"".join(body)


# ---- an instance's shadow, from the contract's Coordinates ----------------------------

def rotation_matrix(rotation):
    length = math.sqrt(sum(v * v for v in rotation))
    w, x, y, z = (v / length for v in rotation)
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)),
            (2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)),
            (2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)))


def stl_triangles(data):
    count = struct.unpack("<I", data[80:84])[0]
    out = []
    for i in range(count):
        c = struct.unpack("<12fH", data[84 + 50 * i: 134 + 50 * i])[3:12]
        out.append((c[0:3], c[3:6], c[6:9]))
    return out


def placed_triangles(data, instance):
    """The instance's triangles on the plate: p_plate = Rz(angle) M p_part + t."""
    m = rotation_matrix(instance["rotation"]) if "rotation" in instance else \
        ORIENTATION_MATRICES[instance["orientation"]]
    turned = [tuple(tuple(sum(m[r][k] * v[k] for k in range(3)) for r in range(3)) for v in t)
              for t in stl_triangles(data)]
    points = [v for t in turned for v in t]
    cx = (min(p[0] for p in points) + max(p[0] for p in points)) / 2
    cy = (min(p[1] for p in points) + max(p[1] for p in points)) / 2
    low = min(p[2] for p in points)
    c, s = math.cos(math.radians(instance["angle"])), math.sin(math.radians(instance["angle"]))
    x, y = instance["x"], instance["y"]
    return [tuple((c * (p[0] - cx) - s * (p[1] - cy) + x, s * (p[0] - cx) + c * (p[1] - cy) + y, p[2] - low)
                  for p in t) for t in turned]


def shadow(triangles):
    """The projected triangles: each the closed hull of its three points on the plate (a
    triangle, a segment or a point)."""
    return [tuple((p[0], p[1]) for p in t) for t in triangles]


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _point_segment(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length2))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def _inside(p, tri):
    """p strictly inside a triangle of non-zero area."""
    d = [_cross(tri[i], tri[(i + 1) % 3], p) for i in range(3)]
    return all(x > 0 for x in d) or all(x < 0 for x in d)


def _proper_cross(a, b, c, d):
    return _cross(a, b, c) * _cross(a, b, d) < 0 and _cross(c, d, a) * _cross(c, d, b) < 0


def triangle_distance(t, u):
    """The least distance between two projected triangles, 0 when they meet."""
    edges_t = [(t[i], t[(i + 1) % 3]) for i in range(3)]
    edges_u = [(u[i], u[(i + 1) % 3]) for i in range(3)]
    if any(_inside(p, u) for p in t) or any(_inside(p, t) for p in u) or \
            any(_proper_cross(a, b, c, d) for a, b in edges_t for c, d in edges_u):
        return 0.0
    return min(min(_point_segment(p, a, b) for p in t for a, b in edges_u),
               min(_point_segment(p, a, b) for p in u for a, b in edges_t))


def _box(tris):
    xs = [p[0] for t in tris for p in t]
    ys = [p[1] for t in tris for p in t]
    return min(xs), min(ys), max(xs), max(ys)


def shadow_distance(first, second):
    """The contract's distance between two instances: the least distance over every pair of a
    projected triangle of one and a projected triangle of the other, 0 when they overlap."""
    best = math.inf
    boxes = [(_box([u]), u) for u in second]
    for t in first:
        bx = _box([t])
        for (ux0, uy0, ux1, uy1), u in boxes:
            gap = math.hypot(max(0.0, ux0 - bx[2], bx[0] - ux1), max(0.0, uy0 - bx[3], bx[1] - uy1))
            if gap >= best:
                continue
            best = min(best, triangle_distance(t, u))
            if best == 0.0:
                return 0.0
    return best


def convex_hull(points):
    points = sorted(set(points))
    lower, upper = [], []
    for p in points:
        while len(lower) >= 2 and _cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(points):
        while len(upper) >= 2 and _cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def hulls_overlap(first, second):
    """Whether the two footprints (convex hulls) share more than a boundary point."""
    a = convex_hull([p for t in first for p in t])
    b = convex_hull([p for t in second for p in t])
    for poly in (a, b):
        for i in range(len(poly)):
            p, q = poly[i], poly[(i + 1) % len(poly)]
            nx, ny = q[1] - p[1], p[0] - q[0]
            pa = [nx * v[0] + ny * v[1] for v in a]
            pb = [nx * v[0] + ny * v[1] for v in b]
            if max(pa) <= min(pb) or max(pb) <= min(pa):
                return False
    return True


# ---- the plates ------------------------------------------------------------------------

def _ids(name):
    def make(kind):
        return str(uuid.uuid5(uuid.NAMESPACE_URL, f"https://github.com/6238/PenguinSlicer/contracts/examples/"
                                                  f"placement/{name}#{kind}"))
    return {"plate_id": make("plate"), "submission_id": make("submission")}


def _plate(name, description, parts, instances, supports, expected):
    configuration = {**_ids(name), "parts": parts, "instances": instances,
                     "overrides": {"enable_support": "1" if supports else "0"}}
    return name, {"description": description, "plate_configuration": configuration, "expected": expected}


def _instance(ref, x, y, angle=0):
    return {"ref": ref, "orientation": "+z", "angle": angle, "x": round(x, PLACES), "y": round(y, PLACES)}


def make_plates(files):
    """[(file name, plate, the gap it tries, whether the footprints must overlap)]."""
    sha = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}

    def part(name, file):
        return {"name": name, "sha256": sha[file], "units": "mm"}

    plates = []
    # Two corners, the second moved diagonally into the first's hollow by s: its arms lie
    # s - 10 mm from the first's, and its corner inside the first's footprint (x + y < 70).
    for rule, figure, supports in (("nested", SPACING_MM, False), ("nested-supports", SPACING_SUPPORTS_MM, True)):
        for verdict, gap in (("pass", figure + STEP_MM), ("fail", figure - STEP_MM)):
            s = 10.0 + gap
            plates.append((*_plate(
                f"{rule}-{verdict}.json",
                f"Two L-shaped corners nested one in the other's hollow, their footprints overlapping and their "
                f"shadows {gap:.2f} mm apart, supports {'on' if supports else 'off'}",
                {"corner": part("Corner", "corner.stl")},
                [_instance("corner", 100.0, 120.0), _instance("corner", 100.0 + s, 120.0 + s)], supports,
                {"accepted": True} if verdict == "pass" else
                {"code": "slice.placement_too_close", "instance": "Corner #1", "other_instance": "Corner #2"}),
                gap, True))
    # A spacer (40 by 30 mm) in the ring's hole (60 by 50 mm): the gap at its left, 20 mm less
    # the gap at its right, 10 mm above and below.
    for verdict, gap in (("pass", SPACING_MM + STEP_MM), ("fail", SPACING_MM - STEP_MM)):
        ring_x, ring_y = 170.0, 160.0
        spacer_x = ring_x - 40.0 + 10.0 + gap + 20.0
        plates.append((*_plate(
            f"ring-{verdict}.json",
            f"A spacer inside a ring's hole, {gap:.2f} mm from the hole's nearest side, supports off",
            {"ring": part("Ring", "ring.stl"), "spacer": part("Spacer", "spacer.stl")},
            [_instance("ring", ring_x, ring_y), _instance("spacer", spacer_x, ring_y)], False,
            {"accepted": True} if verdict == "pass" else
            {"code": "slice.placement_too_close", "instance": "Ring #1", "other_instance": "Spacer #1"}),
            gap, True))
    # Two ledges whose shelves overhang towards each other: the second turned 180 degrees.
    # Their shadows are 40 by 30 mm and lie `gap` apart; their first layers lie 40 mm further.
    for verdict, gap in (("pass", SPACING_MM + STEP_MM), ("fail", SPACING_MM - STEP_MM)):
        plates.append((*_plate(
            f"overhang-{verdict}.json",
            f"Two ledges whose shelves overhang towards each other, their shadows {gap:.2f} mm apart and their "
            f"first layers {gap + 40.0:.2f} mm apart, supports off",
            {"ledge": part("Ledge", "ledge.stl")},
            [_instance("ledge", 150.0, 160.0), _instance("ledge", 150.0 + 40.0 + gap, 160.0, 180)], False,
            {"accepted": True} if verdict == "pass" else
            {"code": "slice.placement_too_close", "instance": "Ledge #1", "other_instance": "Ledge #2"}),
            gap, False))
    return plates


def _texts():
    files = {name: part_bytes(name) for name in PART_FILES}
    data = dict(files)
    data["spacer.stl"] = (PARTS / "spacer.stl").read_bytes()
    by_sha = {hashlib.sha256(d).hexdigest(): d for d in data.values()}
    texts = {}
    for name, plate, gap, overlapping in make_plates(data):
        configuration = plate["plate_configuration"]
        placed = [placed_triangles(by_sha[configuration["parts"][i["ref"]]["sha256"]], i)
                  for i in configuration["instances"]]
        measured = shadow_distance(shadow(placed[0]), shadow(placed[1]))
        assert abs(measured - gap) < SOLVED_TO_MM, (name, measured, gap)
        assert hulls_overlap(shadow(placed[0]), shadow(placed[1])) == overlapping, name
        texts[PLACEMENT / name] = json.dumps(plate, indent=2) + "\n"
    return files, texts


def _spacing(overrides):
    """The spacing an instance sliced with `overrides` asks for; between two the larger holds."""
    supports, raft = overrides.get("enable_support") == "1", int(overrides.get("raft_layers", "0")) > 0
    return SPACING_SUPPORTS_MM if supports else SPACING_RAFT_MM if raft else SPACING_MM


def check_every_plate():
    """Every plate of the folder gives its `expected` under the shadow rule, its deciding
    spacing at least STEP_MM - 1e-6 from the figure. Returns the problems found."""
    by_sha = {hashlib.sha256(p.read_bytes()).hexdigest(): p.read_bytes() for p in PARTS.glob("*.stl")}
    problems = []
    for path in sorted(PLACEMENT.glob("*.json")):
        plate = json.loads(path.read_text())
        configuration, expected = plate["plate_configuration"], plate["expected"]
        if expected.get("code", "slice.placement_too_close") != "slice.placement_too_close":
            continue
        figure = max(_spacing({**configuration.get("overrides", {}), **part.get("overrides", {})})
                     for part in configuration["parts"].values())
        shadows = [shadow(placed_triangles(by_sha[configuration["parts"][i["ref"]]["sha256"]], i))
                   for i in configuration["instances"]]
        names = []
        counts = {}
        for i in configuration["instances"]:
            label = configuration["parts"][i["ref"]]["name"]
            counts[label] = counts.get(label, 0) + 1
            names.append(f"{label} #{counts[label]}")
        closest = None
        for a in range(len(shadows)):
            for b in range(a + 1, len(shadows)):
                d = shadow_distance(shadows[a], shadows[b])
                if abs(d - figure) < STEP_MM - SOLVED_TO_MM:
                    problems.append(f"{path.name}: {names[a]} and {names[b]} are {d:.6f} mm apart, within "
                                    f"{STEP_MM} mm of {figure:g}")
                if d < figure and closest is None:
                    closest = (names[a], names[b])
        got = {"accepted": True} if closest is None else \
            {"code": "slice.placement_too_close", "instance": closest[0], "other_instance": closest[1]}
        if got != expected:
            problems.append(f"{path.name}: expected {expected}, the shadow rule gives {got}")
    return problems


def main(argv):
    files, texts = _texts()
    if "--check" in argv:
        problems = [f"{PARTS / n} differs from the script's output" for n, d in files.items()
                    if not (PARTS / n).exists() or (PARTS / n).read_bytes() != d]
        problems += [f"{p} differs from the script's output" for p, t in texts.items()
                     if not p.exists() or p.read_text() != t]
        problems += check_every_plate()
        for problem in problems:
            print(problem)
        print("ok" if not problems else f"{len(problems)} problems")
        return 1 if problems else 0
    for name, data in files.items():
        (PARTS / name).write_bytes(data)
        print(f"wrote {PARTS / name}")
    for path, text in texts.items():
        path.write_text(text)
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
