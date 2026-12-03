#!/usr/bin/env python3
"""Slice nested parts with the pinned Orca, the placement check left out: the measurement
behind feedback item 14 (the spacing rule measured on true outlines seen from above).

Standard library, numpy, shapely and the slice service's package; the slice service's code
is not changed. Each plate is written by plate_3mf.write_plate_3mf and sliced by
slicer.slice_plate, as scripts/measure_plate.py does, so the placement check (plate.py)
never sees it. Run with the slice service's environment, one Orca at a time:

    flock /var/tmp/penguin-locks/real-orca.lock slice/.venv/bin/python \
        slice/trials/nesting/measure_nesting.py --plate l-stair --gap 5 --supports off \
        --work /var/tmp/fb-measure-nesting --out /var/tmp/fb-measure-nesting/results.jsonl
    flock /var/tmp/penguin-locks/real-orca.lock slice/.venv/bin/python \
        slice/trials/nesting/measure_nesting.py --plate all --out results.jsonl    # every run of RUNS
    slice/.venv/bin/python slice/trials/nesting/measure_nesting.py --plate all --dry  # the plates' figures only
    slice/.venv/bin/python slice/trials/nesting/measure_nesting.py --list
    slice/.venv/bin/python slice/trials/nesting/measure_nesting.py --probe-real

Each run keeps its plate, STLs, Orca's debug log and sliced file in --work
(<plate>-<gap>-<supports>/); --reanalyse recomputes the G-code figures from them.

The synthetic parts are built in plate coordinates (one STL per instance, upright, its
footprint's centre placed where the STL already has it), so the true outlines and the gaps
are exact. For every plate the script reports the least distance between the instances'
true outlines seen from above (their shadows on the plate: the union of every triangle
projected down), whether their convex hulls overlap, Orca's outcome, its warnings and the
pairs its log says meet, and, from the sliced G-code, the least distance between two
instances' extrusion centre lines on one layer and the least distance from one instance's
supports to another's shadow.
"""
import argparse
import json
import math
import re
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import MultiLineString, Polygon
from shapely.geometry.polygon import orient

from penguin_slice.mesh import orientation_footprints, read_binary_stl
from penguin_slice.plate import instance_labels, instance_matrix, turn_of
from penguin_slice.plate_3mf import write_plate_3mf
from penguin_slice.print_config import validate_overrides, write_process_with_overrides
from penguin_slice.slicer import (DEFAULT_PROFILES, SliceError, SliceProfiles, orca_log_conflicts,
                                  orca_log_warnings, plate_object_names, slice_plate)

# The real parts, the slice service's own copy of contracts/examples/parts/real/ (the same bytes).
REAL_PARTS = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "frc-parts"
# The orientation each real part is printed in (slice/tests/frc_parts.py).
REAL_ORIENTATION = {"clamp-plate-inner": "-x", "elevator-block-bottom-inner": "-z", "elevator-block-carriage": "+y",
                    "elevator-block-top": "+y", "elevator-top-inner": "+y", "inner-spacer": "+x",
                    "outer-clamp": "-x", "pulley-v3": "+x"}
SUPPORTS_ON = {"enable_support": "1", "support_type": "tree(auto)"}
SUPPORTS_OFF = {"enable_support": "0"}
ORIGIN = (100.0, 100.0)
CIRCLE_SEGMENTS = 128

# The L: 60 x 40 mm, arms 15 mm wide, its corner at the origin.
L_OUTLINE = [(0, 0), (60, 0), (60, 15), (15, 15), (15, 40), (0, 40)]


# ---------------------------------------------------------------- meshes

def prism(polygon, z0, z1):
    """A closed prism of a shapely polygon (holes allowed) from z0 to z1: vertices, faces."""
    polygon = orient(polygon, 1.0)                     # exterior counterclockwise, holes clockwise
    vertices, faces = [], []

    def add(point):
        vertices.append(point)
        return len(vertices) - 1

    for tri in shapely.get_parts(shapely.constrained_delaunay_triangles(polygon)):
        pts = list(tri.exterior.coords)[:3]
        area = (pts[1][0] - pts[0][0]) * (pts[2][1] - pts[0][1]) - (pts[2][0] - pts[0][0]) * (pts[1][1] - pts[0][1])
        if abs(area) < 1e-12:
            continue
        if area < 0:
            pts = pts[::-1]
        top = [add((x, y, z1)) for x, y in pts]
        faces.append(top)
        bottom = [add((x, y, z0)) for x, y in pts]
        faces.append(bottom[::-1])
    for ring in [polygon.exterior, *polygon.interiors]:
        coords = list(ring.coords)
        for (ax, ay), (bx, by) in zip(coords, coords[1:]):
            a0, b0, b1, a1 = add((ax, ay, z0)), add((bx, by, z0)), add((bx, by, z1)), add((ax, ay, z1))
            faces += [[a0, b0, b1], [a0, b1, a1]]
    return np.asarray(vertices, dtype=np.float64), np.asarray(faces, dtype=np.int64)


def join(*meshes):
    vertices, faces, at = [], [], 0
    for v, f in meshes:
        vertices.append(v)
        faces.append(f + at)
        at += len(v)
    return np.concatenate(vertices), np.concatenate(faces)


def mesh_stl(vertices, faces, label=b"measure_nesting"):
    tris = np.asarray(vertices, dtype=np.float64)[faces]
    normals = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    record = np.dtype([("normal", "<f4", 3), ("v", "<f4", (3, 3)), ("attr", "<u2")])
    body = np.zeros(len(tris), dtype=record)
    body["normal"] = normals
    body["v"] = tris
    return label.ljust(80, b"\0") + np.uint32(len(tris)).tobytes() + body.tobytes()


def moved(polygon, dx, dy, turn=0.0):
    """`polygon` turned by `turn` degrees about the origin, then moved by ORIGIN + (dx, dy)."""
    return affinity.translate(affinity.rotate(polygon, turn, origin=(0, 0)), ORIGIN[0] + dx, ORIGIN[1] + dy)


def l_block(dx, dy, turn=0.0):
    """The L prism, 10 mm high."""
    return prism(moved(Polygon(L_OUTLINE), dx, dy, turn), 0.0, 10.0)


def l_table(dx, dy, turn=0.0):
    """An L-shaped table: the L as a 5 mm slab 25 to 30 mm up, on a stem the L less 5 mm all
    round (arms 5 mm wide), so the slab overhangs 5 mm everywhere and needs supports. Its
    shadow is the L."""
    outline = moved(Polygon(L_OUTLINE), dx, dy, turn)
    stem = outline.buffer(-5.0, join_style="mitre")
    return join(prism(stem, 0.0, 25.5), prism(outline, 25.0, 30.0))


def disk(radius):
    return Polygon([(radius * math.cos(2 * math.pi * k / CIRCLE_SEGMENTS),
                     radius * math.sin(2 * math.pi * k / CIRCLE_SEGMENTS)) for k in range(CIRCLE_SEGMENTS)])


# ---------------------------------------------------------------- plates
# Each plate builder takes the gap (mm) and returns a list of instances:
#   ("mesh", name, (vertices, faces))                  a synthetic part in plate coordinates
#   ("real", ref, orientation, angle, x, y)            a real part, placed as the slice service places it

def plate_l_stair(gap, count=3, table=False):
    """L's nested into one another in a row, all the same way round, each `gap` from the last
    (the owner's "series of L's"): the next L's corner sits in the last one's hollow."""
    step = 15.0 + gap
    build = l_table if table else l_block
    return [("mesh", "L", build(step * k, step * k)) for k in range(count)]


def plate_l_interlock(gap, table=False):
    """Two L's, the second turned 180 degrees into the first's hollow, `gap` between them."""
    build = l_table if table else l_block
    return [("mesh", "L", build(0, 0)), ("mesh", "L", build(75.0 + gap, 55.0, 180.0))]


def plate_ring(gap, inner_height=10.0):
    """A ring 100 mm across, 20 mm wide, 10 mm high, with a disk in its hole `gap` clear all round."""
    ring = moved(disk(50.0).difference(disk(30.0)), 50, 50)
    inner = moved(disk(30.0 - gap), 50, 50)
    return [("mesh", "Ring", prism(ring, 0.0, 10.0)), ("mesh", "Disk", prism(inner, 0.0, inner_height))]


def plate_overhang(overhang, base_gap=5.0):
    """Two blocks 30 x 30 mm `base_gap` apart at the plate, each with a slab at its top that
    overhangs `overhang` towards the other: A's slab 20 to 25 mm up, B's 30 to 35 mm up, so
    their shadows are base_gap - 2 * overhang apart (overlapping when that is below zero)
    and the parts never touch."""
    a_base = Polygon([(0, 0), (30, 0), (30, 30), (0, 30)])
    a_slab = Polygon([(0, 0), (30 + overhang, 0), (30 + overhang, 30), (0, 30)])
    b0 = 30 + base_gap
    b_base = Polygon([(b0, 0), (b0 + 30, 0), (b0 + 30, 30), (b0, 30)])
    b_slab = Polygon([(b0 - overhang, 0), (b0 + 30, 0), (b0 + 30, 30), (b0 - overhang, 30)])
    a = join(prism(moved(a_base, 0, 0), 0.0, 20.5), prism(moved(a_slab, 0, 0), 20.0, 25.0))
    b = join(prism(moved(b_base, 0, 0), 0.0, 30.5), prism(moved(b_slab, 0, 0), 30.0, 35.0))
    return [("mesh", "Ledge", a), ("mesh", "Ledge", b)]


PLATES = {
    "l-stair": lambda g: plate_l_stair(g),
    "l-interlock": lambda g: plate_l_interlock(g),
    "l-table-stair": lambda g: plate_l_stair(g, table=True),
    "l-table-interlock": lambda g: plate_l_interlock(g, table=True),
    "ring": lambda g: plate_ring(g),
    "ring-tall-disk": lambda g: plate_ring(g, inner_height=40.0),
    # --gap is the overhang here; the base gap is the number in the name.
    "overhang-5": lambda o: plate_overhang(o, 5.0),
    "overhang-12": lambda o: plate_overhang(o, 12.0),
    "overhang-14.5": lambda o: plate_overhang(o, 14.5),
    "overhang-18": lambda o: plate_overhang(o, 18.0),
    "overhang-28.5": lambda o: plate_overhang(o, 28.5),
    "overhang-32": lambda o: plate_overhang(o, 32.0),
}


# ---------------------------------------------------------------- shadows

def mesh_shadow(vertices, faces):
    """The union of every triangle of the mesh projected onto the plate."""
    tris = vertices[faces][:, :, :2]
    area = np.abs((tris[:, 1, 0] - tris[:, 0, 0]) * (tris[:, 2, 1] - tris[:, 0, 1])
                  - (tris[:, 2, 0] - tris[:, 0, 0]) * (tris[:, 1, 1] - tris[:, 0, 1]))
    tris = tris[area > 1e-9]
    polygons = shapely.polygons(np.concatenate([tris, tris[:, :1]], axis=1))
    return shapely.union_all(shapely.make_valid(polygons)).buffer(0)


def placed_vertices(mesh, footprint, instance):
    m = np.asarray(instance_matrix(turn_of(instance), instance["angle"], footprint["offset"],
                                   instance["x"], instance["y"]), dtype=np.float64)
    return mesh.vertices @ m[:, :3].T + m[:, 3]


# ---------------------------------------------------------------- G-code

OBJECT_START = re.compile(r"^; printing object (.+) id:\d+ copy \d+$")
OBJECT_STOP = re.compile(r"^; stop printing object (.+) id:\d+ copy \d+$")
WORD = re.compile(r"([XYEIJ])(-?[\d.]+)")


def arc_points(x, y, move, clockwise):
    cx, cy = x + float(move.get("I", 0)), y + float(move.get("J", 0))
    ex, ey = float(move.get("X", x)), float(move.get("Y", y))
    start, end = math.atan2(y - cy, x - cx), math.atan2(ey - cy, ex - cx)
    sweep = (start - end) % (2 * math.pi) if clockwise else (end - start) % (2 * math.pi)
    sweep = sweep or 2 * math.pi
    radius = math.hypot(x - cx, y - cy)
    step = -1 if clockwise else 1
    n = 16
    return [(cx + radius * math.cos(start + step * sweep * k / n), cy + radius * math.sin(start + step * sweep * k / n))
            for k in range(1, n + 1)]


def feature_class(feature):
    """Orca's feature names in three classes: supports, the brim, and the part itself."""
    if feature.startswith("Support"):
        return "support"
    return "brim" if feature == "Brim" else "part"


def extrusions(gcode):
    """[{object: {"all": [segments], "support": [segments], <class>: [segments]}} per layer]:
    every extruding move printed inside an object's block, as ((x0, y0), (x1, y1))
    segments, also by feature_class."""
    layers = []
    x = y = None
    for layer_text in gcode.split("; CHANGE_LAYER")[1:]:
        layer, current, feature = {}, None, ""
        for line in layer_text.splitlines():
            if line.startswith("; FEATURE:"):
                feature = line.split(":", 1)[1].strip()
            elif start := OBJECT_START.match(line):
                current = start.group(1)
            elif OBJECT_STOP.match(line):
                current = None
            elif line.startswith(("G0 ", "G1 ", "G2 ", "G3 ")):
                move = dict(WORD.findall(line.split(";")[0]))
                if "X" not in move and "Y" not in move and "I" not in move:
                    continue
                if line.startswith(("G2 ", "G3 ")) and x is not None and ("I" in move or "J" in move):
                    points = arc_points(x, y, move, line.startswith("G2 "))
                else:
                    points = [(float(move.get("X", x if x is not None else 0.0)),
                               float(move.get("Y", y if y is not None else 0.0)))]
                if current and x is not None and float(move.get("E", 0)) > 0:
                    path = [(x, y)] + points
                    entry = layer.setdefault(current, {"all": [], "support": [], "brim": [], "part": []})
                    segments = list(zip(path, path[1:]))
                    entry["all"] += segments
                    entry[feature_class(feature)] += segments
                x, y = points[-1]
        layers.append(layer)
    return layers


def lines(segments):
    return MultiLineString([s for s in segments if s[0] != s[1]]) if segments else None


def path_figures(gcode, shadows):
    """The least distance between two instances' extrusion centre lines on one layer (and
    the layer), and the least distance from each instance's supports to another instance's
    shadow, over the whole print."""
    layers = extrusions(gcode)
    names = sorted(shadows)
    nearest = (math.inf, None, None)
    above_first = (math.inf, None, None)
    by_classes = {}                      # "support-part" etc. -> least distance, any layer
    supports = {name: [] for name in names}
    for index, layer in enumerate(layers):
        geoms = {name: {kind: lines(entry[kind]) for kind in ("all", "support", "brim", "part")}
                 for name, entry in layer.items()}
        for name, entry in layer.items():
            supports.setdefault(name, []).extend(entry["support"])
        present = [n for n in names if n in geoms and geoms[n]["all"] is not None]
        for i, a in enumerate(present):
            for b in present[i + 1:]:
                d = geoms[a]["all"].distance(geoms[b]["all"])
                if d < nearest[0]:
                    nearest = (d, index + 1, (a, b))
                if index > 0 and d < above_first[0]:
                    above_first = (d, index + 1, (a, b))
                for ka in ("support", "brim", "part"):
                    for kb in ("support", "brim", "part"):
                        ga, gb = geoms[a][ka], geoms[b][kb]
                        if ga is None or gb is None:
                            continue
                        key = "-".join(sorted((ka, kb)))
                        by_classes[key] = min(by_classes.get(key, math.inf), ga.distance(gb))
    support_to_other = {}
    for name in names:
        segs = lines(supports.get(name, []))
        if segs is None:
            continue
        others = [shadows[o] for o in names if o != name]
        support_to_other[name] = round(min(segs.distance(s) for s in others), 2) if others else None
    return {"least_path_distance_mm": round(nearest[0], 2) if nearest[1] else None, "at_layer": nearest[1],
            "between": nearest[2],
            "least_path_distance_above_first_layer_mm": round(above_first[0], 2) if above_first[1] else None,
            "above_first_at_layer": above_first[1],
            "least_path_distance_by_features_mm": {k: round(v, 2) for k, v in sorted(by_classes.items())},
            "support_to_other_shadow_mm": support_to_other, "layers": len(layers)}


def reanalyse(results, work_root, out):
    """Recompute the G-code figures of every sliced row of `results` from the sliced file
    its run left in `work_root`, without running Orca; write the rows to `out`."""
    with open(out, "w", encoding="utf-8") as fh:
        for line in Path(results).read_text().splitlines():
            row = json.loads(line)
            if row["outcome"] == "sliced":
                work = Path(work_root) / f"{row['plate']}-{row['gap']:g}-{row['supports']}"
                _instances, _parts, shadows, _hulls = build_plate(PLATES[row["plate"]](row["gap"]), work)
                with zipfile.ZipFile(work / "slice" / "plate.gcode.3mf") as zf:
                    row.update(path_figures(zf.read("Metadata/plate_1.gcode").decode(), shadows))
            fh.write(json.dumps(row) + "\n")
            print(json.dumps(row), flush=True)


# ---------------------------------------------------------------- one plate

def build_plate(spec, work):
    """Write each instance's STL into `work`; (instances, parts, shadows by label)."""
    instances, parts, names = [], {}, []
    for n, item in enumerate(spec):
        if item[0] == "mesh":
            _kind, name, (vertices, faces) = item
            ref = f"p{n}"
            path = work / f"{ref}.stl"
            path.write_bytes(mesh_stl(vertices, faces))
            mesh = read_binary_stl(path.read_bytes(), name)
            footprints = orientation_footprints(mesh)
            low, high = mesh.vertices.min(axis=0), mesh.vertices.max(axis=0)
            instance = {"ref": ref, "orientation": "+z", "angle": 0,
                        "x": float((low[0] + high[0]) / 2), "y": float((low[1] + high[1]) / 2)}
        else:
            _kind, real, orientation, angle, x, y = item
            ref, name, path = f"p{n}", real.replace("-", "_").title(), REAL_PARTS / f"{real}.stl"
            mesh = read_binary_stl(path.read_bytes(), name)
            footprints = orientation_footprints(mesh)
            instance = {"ref": ref, "orientation": orientation, "angle": angle, "x": float(x), "y": float(y)}
        parts[ref] = {"name": name, "stl_path": path, "footprints": footprints, "mesh": mesh}
        instances.append(instance)
        names.append(name)
    labels = instance_labels(names)
    shadows, hulls = {}, {}
    for label, instance in zip(labels, instances):
        part = parts[instance["ref"]]
        points = placed_vertices(part["mesh"], part["footprints"][turn_of(instance)], instance)
        shadows[label] = mesh_shadow(points, part["mesh"].faces)
        hulls[label] = shapely.MultiPoint(points[:, :2]).convex_hull
    return instances, parts, shadows, hulls


def pair_figures(shadows, hulls):
    """The least gap between two shadows and between two hulls (0 when they overlap) and the
    largest overlap of two shadows and of two hulls (mm2)."""
    names = sorted(shadows)
    figures = {"shadow_gap_mm": math.inf, "shadow_overlap_mm2": 0.0, "hull_gap_mm": math.inf, "hull_overlap_mm2": 0.0}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            for kind, shapes in (("shadow", shadows), ("hull", hulls)):
                figures[f"{kind}_gap_mm"] = min(figures[f"{kind}_gap_mm"], shapes[a].distance(shapes[b]))
                figures[f"{kind}_overlap_mm2"] = max(figures[f"{kind}_overlap_mm2"],
                                                     shapes[a].intersection(shapes[b]).area)
    return {k: round(v, 3 if k.endswith("mm") else 1) for k, v in figures.items()}


def measure(plate, gap, supports, work_root, dry=False):
    work = Path(work_root) / f"{plate}-{gap:g}-{supports}"
    work.mkdir(parents=True, exist_ok=True)
    spec = PLATES[plate](gap)
    instances, parts, shadows, hulls = build_plate(spec, work)
    row = {"plate": plate, "gap": gap, "supports": supports, "instances": len(instances),
           **pair_figures(shadows, hulls)}
    if dry:
        return row
    names = write_plate_3mf(work / "plate.3mf", instances,
                            {ref: {k: v for k, v in p.items() if k != "mesh"} for ref, p in parts.items()})
    process = write_process_with_overrides(DEFAULT_PROFILES.process,
                                           validate_overrides(SUPPORTS_ON if supports == "on" else SUPPORTS_OFF),
                                           work / "process.json")
    profiles = SliceProfiles(DEFAULT_PROFILES.printer, DEFAULT_PROFILES.filament, process)
    out = work / "slice"
    started = time.monotonic()
    try:
        result = slice_plate(work / "plate.3mf", profiles, out)
        row["seconds"] = round(time.monotonic() - started, 1)
        found = sorted(plate_object_names(result.output_path))
        row.update(outcome="sliced" if found == sorted(names) else f"objects differ: {found}",
                   peak_mb=round((result.peak_rss_kb or 0) / 1024), layers=result.layer_count,
                   warnings=list(result.warnings))
        with zipfile.ZipFile(result.output_path) as zf:
            gcode = zf.read("Metadata/plate_1.gcode").decode()
        row.update(path_figures(gcode, shadows))
    except SliceError as exc:
        row["seconds"] = round(time.monotonic() - started, 1)
        row.update(outcome="refused", error_code=exc.error_code, orca_code=exc.code, message=exc.message,
                   conflicts=[list(p) for p in orca_log_conflicts(out)], warnings=orca_log_warnings(out))
    return row


# ---------------------------------------------------------------- real parts

def probe_real():
    """Each real part's shadow against its convex hull in its printed orientation: the parts
    whose hull is much larger than their shadow are the ones that might nest."""
    for path in sorted(REAL_PARTS.glob("*.stl")):
        ref = path.stem
        mesh = read_binary_stl(path.read_bytes(), ref)
        footprints = orientation_footprints(mesh)
        instance = {"ref": ref, "orientation": REAL_ORIENTATION[ref], "angle": 0, "x": 0.0, "y": 0.0}
        points = placed_vertices(mesh, footprints[instance["orientation"]], instance)
        shadow = mesh_shadow(points, mesh.faces)
        hull = shadow.convex_hull
        filled = Polygon(shadow.exterior) if shadow.geom_type == "Polygon" else shadow
        print(json.dumps({"part": ref, "orientation": instance["orientation"], "shadow_mm2": round(shadow.area),
                          "filled_mm2": round(filled.area), "hull_mm2": round(hull.area),
                          "bounds": [round(v, 1) for v in shadow.bounds],
                          "holes": [round(Polygon(r).area) for r in getattr(shadow, "interiors", [])]}))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--plate", choices=sorted(PLATES) + ["all"], help="a plate, or all: every one of RUNS")
    group.add_argument("--list", action="store_true")
    group.add_argument("--probe-real", action="store_true")
    group.add_argument("--reanalyse", metavar="RESULTS", help="recompute the G-code figures of a results file "
                                                               "from the sliced files in --work into --out")
    parser.add_argument("--gap", type=float, default=5.0)
    parser.add_argument("--supports", choices=("on", "off"), default="off")
    parser.add_argument("--work", default="/var/tmp/fb-measure-nesting")
    parser.add_argument("--out")
    parser.add_argument("--dry", action="store_true", help="the plate's figures only, no slice")
    args = parser.parse_args(argv)
    if args.list:
        print("\n".join(sorted(PLATES) + sorted(REAL_PLATES)))
        return 0
    if args.probe_real:
        probe_real()
        return 0
    if args.reanalyse:
        reanalyse(args.reanalyse, args.work, args.out)
        return 0
    runs = RUNS if args.plate == "all" else [(args.plate, args.gap, args.supports)]
    for plate, gap, supports in runs:
        row = measure(plate, float(gap), supports, args.work, args.dry)
        print(json.dumps(row), flush=True)
        if args.out:
            with open(args.out, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row) + "\n")
    return 0


def real_shadow(ref, angle):
    """The real part's shadow in its printed orientation, turned by `angle`, its footprint's
    centre at (0, 0): where the slice service puts it for an instance at x = y = 0."""
    mesh = read_binary_stl((REAL_PARTS / f"{ref}.stl").read_bytes(), ref)
    footprints = orientation_footprints(mesh)
    instance = {"ref": ref, "orientation": REAL_ORIENTATION[ref], "angle": angle, "x": 0.0, "y": 0.0}
    return mesh_shadow(placed_vertices(mesh, footprints[instance["orientation"]], instance), mesh.faces)


# The three blocks seen from above are T's: a bar across the whole 88.9 mm and a tongue
# 47.4 mm wide (--probe-real; the pockets beside the tongue are 19 to 20.5 mm wide). Two of
# one block nest like bricks: the second turned 180 degrees, its tongue in the first one's
# pocket beside the first one's tongue. `tongue_reach` is how far (mm) the second's centre
# sits above the first's when the tongue's tip meets the first one's bar.
BRICK_TONGUE_WIDTH = 47.4
BRICK_TONGUE_REACH = {"elevator-block-bottom-inner": 31.8, "elevator-block-top": 26.1,
                      "elevator-block-carriage": 25.4}
BRICK_AT = (150.0, 130.0)


def plate_real_brick(ref, gap):
    """Two of the block `ref` nested like bricks, their shadows `gap` apart: the second slid
    from inside the first along the diagonal until the gap between shadows is `gap`
    (bisection to 0.001 mm); its convex hull overlaps the first's."""
    first, second = real_shadow(ref, 0), real_shadow(ref, 180)
    x0, y0 = BRICK_TONGUE_WIDTH, BRICK_TONGUE_REACH[ref]

    def distance(t):
        return first.distance(affinity.translate(second, x0 + t, y0 + t))

    low, high = -10.0, 40.0
    while high - low > 0.001:
        mid = (low + high) / 2
        low, high = (mid, high) if distance(mid) < gap else (low, mid)
    t = high
    orientation = REAL_ORIENTATION[ref]
    return [("real", ref, orientation, 0, BRICK_AT[0], BRICK_AT[1]),
            ("real", ref, orientation, 180, BRICK_AT[0] + x0 + t, BRICK_AT[1] + y0 + t)]


REAL_PLATES = {
    "top-brick": lambda g: plate_real_brick("elevator-block-top", g),
    "bottom-inner-brick": lambda g: plate_real_brick("elevator-block-bottom-inner", g),
    "carriage-brick": lambda g: plate_real_brick("elevator-block-carriage", g),
}
PLATES.update(REAL_PLATES)

# The measurement as run for the record (plate, gap or overhang, supports), in order.
RUNS = [
    *(("l-stair", g, "off") for g in (5, 3, 2, 1, 0.5)),
    *(("l-interlock", g, "off") for g in (5, 3, 2, 1, 0.5)),
    *(("l-table-stair", g, "on") for g in (12, 8.5, 5, 3, 1)),
    *(("l-table-interlock", g, "on") for g in (12, 8.5, 5, 3, 1)),
    ("l-table-stair", 5, "off"), ("l-table-stair", 1, "off"),
    *(("ring", g, "off") for g in (5, 3, 2, 1, 0.5)),
    ("ring", 5, "on"), ("ring-tall-disk", 5, "off"), ("ring-tall-disk", 5, "on"),
    *(("overhang-5", o, "off") for o in (1.5, 2.5, 4)),
    *(("overhang-5", o, "on") for o in (1.5, 2.5, 4)),
    *(("overhang-12", o, "on") for o in (1.75, 3, 6, 8)),
    # Ledges whose supported overhangs face each other, shadows 8.5 and 12 mm apart.
    ("overhang-14.5", 3, "on"), ("overhang-18", 3, "on"), ("overhang-28.5", 10, "on"), ("overhang-32", 10, "on"),
    *((p, g, "off") for p in ("top-brick", "bottom-inner-brick", "carriage-brick") for g in (5, 1)),
    *((p, g, "on") for p in ("top-brick", "bottom-inner-brick", "carriage-brick") for g in (12, 8.5, 5)),
]

if __name__ == "__main__":
    sys.exit(main())
