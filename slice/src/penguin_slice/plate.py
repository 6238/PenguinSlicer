"""The plate: orientations, instance placement and the rules a placement must pass.

Each orientation is named by the part axis that ends up pointing up. The matrices are
row-major rotations applied to the part's vertices (v' = M v).

This is the authority on placement: the slice service checks every plate configuration here before
slicing. The wizard, which checks placement while the user drags, keeps its own twin of
this geometry; the two are held in agreement by the shared set of plates in
contracts/examples/placement/ (scripts/make_placement_parts.py and
contracts/scripts/make_nesting_plates.py write it), which tests/test_placement_plates.py and
the wizard's tests both run.

The margin rule measures each instance's footprint (the convex hull of the turned part seen
from above); the spacing rule measures shadows (the true outline seen from above,
shadow.py), with the footprints' distance as a first bound: a shadow lies inside its
footprint, so two footprints the spacing apart hold shadows at least as far apart.
"""
import math
import re

import numpy as np
import shapely
from shapely.geometry import Polygon

# The least distance between two shadows, with supports off and on (slice/README-details.md,
# "Spacing"): measured with the pinned Orca on pairs of the Popcorn Penguins' real parts side by
# side, every pair tried sliced 1 mm apart with supports off, and with supports on Orca refused
# pairs up to 8 mm apart (their supports' paths meet, return code -101) and sliced every pair at
# 8.5 mm; measured again on nested parts (docs/orchestration/phase-2-feedback/records/
# measure-nesting.md), where 12 mm kept every support clear and 8.5 mm did not.
SPACING_MM = 5.0
SPACING_SUPPORTS_MM = 12.0
MARGIN_MM = 3.0         # every footprint stays this far inside the printable area
EPS_MM = 1e-6

ORIENTATIONS = ('+z', '-z', '+x', '-x', '+y', '-y')

ORIENTATION_MATRICES = {
    '+z': ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    '-z': ((1, 0, 0), (0, -1, 0), (0, 0, -1)),
    '+x': ((0, 0, -1), (0, 1, 0), (1, 0, 0)),
    '-x': ((0, 0, 1), (0, 1, 0), (-1, 0, 0)),
    '+y': ((1, 0, 0), (0, 0, -1), (0, 1, 0)),
    '-y': ((1, 0, 0), (0, 0, 1), (0, -1, 0)),
}

PART_NAME_MAX_CHARS = 40
_NOT_NAME_CHAR = re.compile(r'[^A-Za-z0-9_-]')

OFF_PLATE_MESSAGE = "{label} is not fully on the plate."
TOO_TALL_MESSAGE = "{label} is taller than the printer can print ({height:g} mm)."
TOO_CLOSE_MESSAGE = "{label} and {label2} are closer than {spacing:g} mm."
TOO_CLOSE_SUPPORTS_MESSAGE = ("{label} and {label2} are closer than {spacing:g} mm, the room supports need between "
                              "instances.")
# The remedies for two instances too close together, whether the placement check or Orca
# found them (errors.CODES, slicer.orca_failure).
TOO_CLOSE_REMEDY = ("Spread the instances out (or press Arrange), or move some instances to a new plate, "
                    "and slice again.")
TOO_CLOSE_SUPPORTS_REMEDY = ("Spread the instances out (or press Arrange), turn supports off, or move some instances "
                             "to a new plate, and slice again.")


def _cos_sin(angle):
    """cos and sin of `angle` degrees, exact on multiples of 90."""
    if angle % 90 == 0:
        return {0: (1, 0), 1: (0, 1), 2: (-1, 0), 3: (0, -1)}[int(angle // 90) % 4]
    radians = math.radians(angle)
    return math.cos(radians), math.sin(radians)


def quaternion_matrix(rotation):
    """The row-major matrix of a rotation [w, x, y, z] (contracts/plate-configuration.md, "An
    instance in phase 2"), the quaternion divided by its length first."""
    length = math.sqrt(sum(v * v for v in rotation))
    w, x, y, z = (v / length for v in rotation)
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)),
            (2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)),
            (2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)))


def turn_of(instance):
    """An instance's turn out of its part's coordinates: its orientation's name, or its
    rotation as a tuple. A part's footprints are kept under this key."""
    return instance['orientation'] if 'orientation' in instance else tuple(instance['rotation'])


def turn_matrix(turn):
    """The matrix M of a turn (turn_of): an orientation's, or a rotation's."""
    return ORIENTATION_MATRICES[turn] if isinstance(turn, str) else quaternion_matrix(turn)


def instance_matrix(turn, angle, offset, x, y):
    """The instance's 3x4 [M | t]: M = Rz(angle) R, t = (x, y, 0) - Rz(angle) offset, so that
    p_plate = M p_part + t puts the footprint's centre at (x, y) and its lowest point at z 0.
    `turn` is an orientation's name or a rotation (turn_of), R its matrix."""
    c, s = _cos_sin(angle)
    rz = ((c, -s, 0), (s, c, 0), (0, 0, 1))
    r_o = turn_matrix(turn)
    m = [[sum(rz[i][k] * r_o[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    moved = [sum(rz[i][k] * offset[k] for k in range(3)) for i in range(3)]
    t = (x - moved[0], y - moved[1], -moved[2])
    return [m[i] + [t[i]] for i in range(3)]


def plate_from_printer(printer, supports=False):
    """The plate the checks use, from an Orca printer profile; its spacing is
    SPACING_SUPPORTS_MM when the plate is sliced with supports, else SPACING_MM."""
    corners = [tuple(float(v) for v in corner.lower().split('x')) for corner in printer['printable_area']]
    xs, ys = [c[0] for c in corners], [c[1] for c in corners]
    return {'min': [min(xs), min(ys)], 'max': [max(xs), max(ys)],
            'height': float(printer['printable_height']), 'margin': MARGIN_MM,
            'spacing': SPACING_SUPPORTS_MM if supports else SPACING_MM, 'supports': bool(supports),
            'printer': printer.get('name')}


def instance_hull(instance, footprint):
    """The footprint's hull turned by the instance's angle and moved to its (x, y)."""
    c, s = _cos_sin(instance['angle'])
    return [[c * px - s * py + instance['x'], s * px + c * py + instance['y']] for px, py in footprint['hull']]


def sanitize_part_name(name):
    """The part name in the file-name character set: letters, digits, - and _; every other
    character becomes _, at most 40 characters, `part` when nothing is left."""
    return _NOT_NAME_CHAR.sub('_', name)[:PART_NAME_MAX_CHARS] or 'part'


def instance_labels(names):
    """`<sanitized name> #<n>` per instance, n counting each sanitized name in list order."""
    counts, labels = {}, []
    for name in names:
        clean = sanitize_part_name(name)
        counts[clean] = counts.get(clean, 0) + 1
        labels.append(f'{clean} #{counts[clean]}')
    return labels


class Shadows:
    """Some instances' shadows on the plate, in plate millimetres, as the spacing rule
    measures them (shadow.py). `outline(i)` gives segments (k, 2, 2) of instance i's
    outline that hold its shadow's boundary wherever another instance may come within the
    spacing, each lying in the shadow; it is made each time it is asked for, so that 150
    outlines of a detailed part are never held at once. `anchors(i)` gives a point (r, 2)
    of each separate piece of i's outline. `holds(asked)`, for asked = {i: [j, ...]}, gives
    the pairs (i, j) for which an anchor of j lies inside i's shadow."""

    def __init__(self, outline, anchors, holds):
        self.outline = outline
        self.anchors = anchors
        self.holds = holds


def hull_shadows(hulls):
    """The `shadows` of check_placement for parts whose shadow is their footprint's hull (a
    convex part, or a test's footprint with no mesh behind it): each outline the hull's
    sides, its anchor its first corner."""
    def shadows(regions):
        def outline(i):
            points = np.asarray(hulls[i], dtype=np.float64)
            return np.stack([points, np.roll(points, -1, axis=0)], axis=1)

        def holds(asked):
            return {(i, j) for i, others in asked.items() for j in others
                    if Polygon(hulls[i]).intersects(shapely.Point(hulls[j][0]))}
        return Shadows(outline, lambda i: np.asarray(hulls[i][:1], dtype=np.float64), holds)
    return shadows


def _deep_inside(hull, points, depth):
    """Whether any of `points` (n, 2) lies inside the counterclockwise convex `hull` more
    than `depth` from each of its sides."""
    corners = np.asarray(hull, dtype=np.float64)
    following = np.roll(corners, -1, axis=0)
    side = following - corners
    length = np.hypot(side[:, 0], side[:, 1])
    keep = length > 0
    corners, side, length = corners[keep], side[keep], length[keep]
    if len(points) == 0 or len(corners) < 3:
        return False
    across = (side[None, :, 0] * (points[:, None, 1] - corners[None, :, 1])
              - side[None, :, 1] * (points[:, None, 0] - corners[None, :, 0])) / length[None, :]
    return bool((across > depth).all(axis=1).any())


# A pair's outlines are compared directly up to this many pairs of segments, through a
# spatial index beyond it, asked about INDEX_BATCH segments at a time.
DIRECT_SEGMENT_PAIRS = 20_000
INDEX_BATCH = 256


def _segment_distances(a, b):
    """The least distance between any segment of `a` (n, 2, 2) and any of `b` (m, 2, 2),
    every pair compared: 0 when two cross or touch, else the least of the four distances
    from an end of one to the other."""
    p, q = a[:, None, 0], a[:, None, 1]
    r, s = b[None, :, 0], b[None, :, 1]

    def side(o, u, v):
        return (u[..., 0] - o[..., 0]) * (v[..., 1] - o[..., 1]) - (u[..., 1] - o[..., 1]) * (v[..., 0] - o[..., 0])

    def to_segment(x, u, v):
        d = v - u
        length2 = (d * d).sum(-1)
        t = np.clip(((x - u) * d).sum(-1) / np.where(length2 > 0, length2, 1.0), 0.0, 1.0)
        return np.hypot(*np.moveaxis(u + t[..., None] * d - x, -1, 0))

    crossing = (side(p, q, r) * side(p, q, s) < 0) & (side(r, s, p) * side(r, s, q) < 0)
    least = np.minimum(np.minimum(to_segment(p, r, s), to_segment(q, r, s)),
                       np.minimum(to_segment(r, p, q), to_segment(s, p, q)))
    return float(np.where(crossing, 0.0, least).min())


class _Outline:
    """An outline's segments (k, 2, 2) with each one's bounding box, its own, and its spatial
    index made when first asked for."""

    def __init__(self, segments):
        self.segments = np.asarray(segments, dtype=np.float64).reshape(-1, 2, 2)
        self.low = np.minimum(self.segments[:, 0], self.segments[:, 1])
        self.high = np.maximum(self.segments[:, 0], self.segments[:, 1])
        if len(self.segments):
            self.box = (self.low.min(axis=0), self.high.max(axis=0))
        self._index = None

    def within_box(self, low, high):
        """Whether each segment meets the box from `low` to `high`."""
        return (self.high >= low).all(axis=1) & (self.low <= high).all(axis=1)

    def index(self):
        if self._index is None:
            self._index = shapely.STRtree(shapely.linestrings(self.segments))
        return self._index


def _outlines_within(a, b, limit, direct_pairs=DIRECT_SEGMENT_PAIRS):
    """Whether a segment of `a` and one of `b` (_Outline, or segments (k, 2, 2)) are at most
    `limit` apart: every pair compared up to `direct_pairs` pairs, beyond that through `a`'s
    spatial index."""
    a = a if isinstance(a, _Outline) else _Outline(a)
    b = b if isinstance(b, _Outline) else _Outline(b)
    if len(a.segments) == 0 or len(b.segments) == 0:
        return False
    keep_b = b.within_box(a.box[0] - limit, a.box[1] + limit)
    if not keep_b.any():
        return False
    near_b = b.segments[keep_b]
    low, high = b.low[keep_b].min(axis=0) - limit, b.high[keep_b].max(axis=0) + limit
    keep_a = a.within_box(low, high)
    if not keep_a.any():
        return False
    if int(keep_a.sum()) * len(near_b) <= direct_pairs:
        return _segment_distances(a.segments[keep_a], near_b) <= limit
    tree = a.index()
    # In batches, so that outlines that cross stop at the first batch rather than listing
    # every pair of segments that meet.
    for start in range(0, len(near_b), INDEX_BATCH):
        lines = shapely.linestrings(near_b[start:start + INDEX_BATCH])
        if tree.query(lines, predicate='dwithin', distance=limit).shape[1]:
            return True
    return False


def _cells(segments, limit):
    """The squares of a grid of side limit / sqrt(2) that hold an end of one of the
    segments: two outlines with an end in one square are at most `limit` apart, the square's
    diagonal (a sure answer found without measuring)."""
    points = segments.reshape(-1, 2)
    side = limit / math.sqrt(2)
    if len(points) == 0 or side < 1 or not (np.abs(points) < 1e6).all():   # far off any plate: no squares
        return set()
    cell = np.floor(points / side).astype(np.int64)           # each within 1e6 of 0: the key below is one-to-one
    return set(np.unique(cell[:, 0] * 4_000_000 + cell[:, 1]).tolist())


def _near_pairs(polygons, limit):
    """Every pair (i, j), i < j, of footprints at most `limit` apart, in order, and whether
    the two meet."""
    if len(polygons) < 2:
        return []
    first, second = shapely.STRtree(polygons).query(polygons, predicate='dwithin', distance=limit)
    keep = first < second
    first, second = first[keep], second[keep]
    order = np.lexsort((second, first))
    first, second = first[order], second[order]
    meet = shapely.intersects(np.asarray(polygons, dtype=object)[first], np.asarray(polygons, dtype=object)[second])
    return list(zip(first.tolist(), second.tolist(), meet.tolist()))


def _box(polygon, limit):
    minx, miny, maxx, maxy = polygon.bounds
    return (minx - limit, miny - limit, maxx + limit, maxy + limit)


def check_placement(instances, parts, plate, shadows=None):
    """The placement's problems: every off_plate, then every too_tall, then every too_close
    pair (i, j), i < j. Each is {'rule', 'instances', 'message'}; an empty list passes.

    Two instances are too close when their footprints come within the spacing and their
    shadows do too: their outlines do, or (only possible when their footprints meet) a piece
    of one's outline lies inside the other's shadow, the two outlines then being apart.

    `shadows(regions)` gives the Shadows of the instances `regions` names, {i: boxes}, the
    boxes ((minx, miny, maxx, maxy)) being where the instances it is tested against come
    within the spacing, so only its outline inside them is needed. Without it every
    instance's shadow is its footprint's hull (hull_shadows)."""
    labels = instance_labels([parts[instance['ref']]['name'] for instance in instances])
    footprints = [parts[instance['ref']]['footprints'][turn_of(instance)] for instance in instances]
    hulls = [instance_hull(instance, footprint) for instance, footprint in zip(instances, footprints)]
    lo = [plate['min'][i] + plate['margin'] - EPS_MM for i in (0, 1)]
    hi = [plate['max'][i] - plate['margin'] + EPS_MM for i in (0, 1)]
    problems = []
    for i, hull in enumerate(hulls):
        if any(not lo[k] <= point[k] <= hi[k] for point in hull for k in (0, 1)):
            problems.append({'rule': 'off_plate', 'instances': [i],
                             'message': OFF_PLATE_MESSAGE.format(label=labels[i])})
    for i, footprint in enumerate(footprints):
        if footprint['height'] > plate['height'] + EPS_MM:
            problems.append({'rule': 'too_tall', 'instances': [i],
                             'message': TOO_TALL_MESSAGE.format(label=labels[i], height=plate['height'])})
    polygons = [Polygon(hull) for hull in hulls]
    limit = plate['spacing'] - EPS_MM
    pairs = _near_pairs(polygons, limit)
    regions = {}
    for i, j, _ in pairs:
        regions.setdefault(i, []).append(_box(polygons[j], limit))
        regions.setdefault(j, []).append(_box(polygons[i], limit))
    found = (shadows or hull_shadows(hulls))(regions)
    close = _close_pairs(pairs, found, hulls, limit)
    too_close = TOO_CLOSE_SUPPORTS_MESSAGE if plate.get('supports') else TOO_CLOSE_MESSAGE
    for i, j, _ in pairs:
        if (i, j) in close:
            problems.append({'rule': 'too_close', 'instances': [i, j],
                             'message': too_close.format(label=labels[i], label2=labels[j],
                                                         spacing=plate['spacing'])})
    return problems


def _close_pairs(pairs, found, hulls, limit):
    """The pairs (i, j) of `pairs` whose shadows (Shadows `found`) are at most `limit`
    apart. First by their outlines: an end of each in one square of _cells, else measured.
    Then, for the pairs whose footprints meet and whose outlines stay apart, whether a piece
    of one lies inside the other, asked of `found.holds` all at once. Such a piece lies
    more than `limit` inside the other's shadow, so inside its footprint (`hulls`) too: only
    an anchor that does is asked about."""
    cells = {i: _cells(found.outline(i), limit) for i in {k for pair in pairs for k in pair[:2]}}
    close, asked = set(), {}
    current = (None, None)          # the first instance's outline, kept while its pairs are measured
    for i, j, meet in pairs:
        if not cells[i].isdisjoint(cells[j]):
            close.add((i, j))
            continue
        if current[0] != i:
            current = (i, _Outline(found.outline(i)))
        if _outlines_within(current[1], _Outline(found.outline(j)), limit):
            close.add((i, j))
        elif meet:
            for inner, outer in ((j, i), (i, j)):
                # 0.01 mm of slack for the footprint's points, kept to 0.001 mm.
                if _deep_inside(hulls[outer], found.anchors(inner), limit - 0.01):
                    asked.setdefault(outer, []).append(inner)
    if asked:
        close.update((min(i, j), max(i, j)) for i, j in found.holds(asked))
    return close
