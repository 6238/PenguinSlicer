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
from above), to the plate's edges and to the area the printer keeps clear; the spacing rule
measures shadows (the true outline seen from above,
shadow.py), with the footprints' distance as a first bound: a shadow lies inside its
footprint, so two footprints the spacing apart hold shadows at least as far apart.
"""
import math
import re

import numpy as np
import shapely
from shapely.geometry import Polygon

from .printable_area import keep_clear_area

# The least distance between two shadows, with supports off and with supports on (slice/README-details.md,
# "Spacing"): measured with the pinned Orca on pairs of the Popcorn Penguins' real parts side by
# side, every pair tried sliced 1 mm apart with supports off, and with supports on Orca refused
# pairs up to 8 mm apart (their supports' paths meet, return code -101) and sliced every pair at
# 8.5 mm; measured again on nested parts (docs/orchestration/phase-2-feedback/records/
# measure-nesting.md), where 12 mm kept every support clear and 8.5 mm did not.
SPACING_MM = 5.0
SPACING_SUPPORTS_MM = 12.0
# With a raft and supports off: a raft reaches past its instance, and with the pinned Orca two
# rafts were refused at 5 mm, and at 6 mm on a 0.2 mm nozzle, and sliced at 7 and 8 mm on
# 0.2, 0.4 and 0.6 mm nozzles.
SPACING_RAFT_MM = 8.0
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
KEEP_CLEAR_MESSAGE = ("{label} is too close to the plate's front left corner, which must stay empty on this "
                      "printer.")
KEEP_CLEAR_REMEDY = "Move the instance away from that corner, or press Arrange, and slice again."
TOO_TALL_MESSAGE = "{label} is taller than the printer can print ({height:g} mm)."
TOO_TALL_RAFT_MESSAGE = "{label} is taller than the printer can print on a raft ({height:g} mm)."
TOO_CLOSE_MESSAGE = "{label} and {label2} are closer than {spacing:g} mm."
TOO_CLOSE_SUPPORTS_MESSAGE = ("{label} and {label2} are closer than {spacing:g} mm, the room supports need between "
                              "instances.")
TOO_CLOSE_RAFT_MESSAGE = ("{label} and {label2} are closer than {spacing:g} mm, the room rafts need between "
                          "instances.")
# The remedies for two instances too close together, whether the placement check or Orca
# found them (errors.CODES, slicer.orca_failure).
TOO_CLOSE_REMEDY = ("Spread the instances out (or press Arrange), or remove some and print them later; then "
                    "slice again.")
TOO_CLOSE_SUPPORTS_REMEDY = ("Spread the instances out (or press Arrange), turn supports off, or remove some and "
                             "print them later; then slice again.")
TOO_CLOSE_RAFT_REMEDY = ("Spread the instances out (or press Arrange), choose another Bed adhesion than Raft, or "
                         "remove some and print them later; then slice again.")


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


def plate_from_printer(printer, supports=False, raft_lift=0.0):
    """The plate the checks use, from an Orca printer profile; its spacing is
    SPACING_SUPPORTS_MM when the plate is sliced with supports, SPACING_RAFT_MM with a raft
    alone, else SPACING_MM. `raft_lift` is how far the plate's raft lifts each instance off the
    plate (print_config.raft_lift_mm), 0 with no raft: a part may be that much less tall.
    `keep_clear`, only where the printer has one, is the area no instance may come near."""
    corners = [tuple(float(v) for v in corner.lower().split('x')) for corner in printer['printable_area']]
    xs, ys = [c[0] for c in corners], [c[1] for c in corners]
    raft = raft_lift > 0
    keep_clear = keep_clear_area(printer)
    return {'min': [min(xs), min(ys)], 'max': [max(xs), max(ys)],
            'height': round(float(printer['printable_height']) - raft_lift, 6), 'margin': MARGIN_MM,
            'spacing': SPACING_SUPPORTS_MM if supports else SPACING_RAFT_MM if raft else SPACING_MM,
            'supports': bool(supports), 'raft': raft, 'printer': printer.get('name'),
            **({'keep_clear': keep_clear} if keep_clear else {})}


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
    of each separate piece of i's outline. `holds(asked, work)`, for asked = {i: points
    (n, 2)}, gives {i: a boolean array (n,)}: which of the points lie in i's shadow, the
    pairs of a point and a triangle it measures taken from `work` (_Work). `sizes(i)` gives
    (segments, anchors): what asking for i's outline and for its anchors costs, the whole
    outline looked at before it is cut; without it, the lengths of what they give."""

    def __init__(self, outline, anchors, holds, sizes=None):
        self.outline = outline
        self.anchors = anchors
        self.holds = holds
        self.sizes = sizes or (lambda i: (len(outline(i)), len(anchors(i))))


def hull_shadows(hulls):
    """The `shadows` of check_placement for parts whose shadow is their footprint's hull (a
    convex part, or a test's footprint with no mesh behind it): each outline the hull's
    sides, its anchor its first corner."""
    def shadows(regions):
        def outline(i):
            points = np.asarray(hulls[i], dtype=np.float64)
            return np.stack([points, np.roll(points, -1, axis=0)], axis=1)

        def holds(asked, work):
            work.take(sum(len(points) for points in asked.values()))
            return {i: shapely.intersects(Polygon(hulls[i]), shapely.points(points))
                    for i, points in asked.items()}
        return Shadows(outline, lambda i: np.asarray(hulls[i][:1], dtype=np.float64), holds,
                       lambda i: (len(hulls[i]), 1))
    return shadows


def _deep_inside(hull, points, depth):
    """Which of `points` (n, 2) lie inside the convex `hull` more than `depth` (>= 0) from
    each of its sides: a boolean array (n,). The hull moved in by `depth` with mitred
    corners is exactly where they do (a convex polygon's), so a point costs a look-up in
    it, not one sum per side of a hull of thousands of corners."""
    points = np.asarray(points, dtype=np.float64).reshape(-1, 2)
    footprint = Polygon(hull)
    inset = footprint.buffer(-depth, join_style="mitre") if footprint.area > 0 else footprint
    if len(points) == 0 or inset.is_empty or inset.area <= 0:
        return np.zeros(len(points), dtype=bool)
    shapely.prepare(inset)
    return shapely.contains_xy(inset, points[:, 0], points[:, 1])


# A pair's outlines are compared directly up to this many pairs of segments, through a
# spatial index beyond it, asked about INDEX_BATCH segments at a time.
DIRECT_SEGMENT_PAIRS = 20_000
INDEX_BATCH = 64

# The most pairs one check measures, of a segment and a segment whose boxes come within the
# spacing, or of a point and a triangle whose box holds it (slice/README-details.md, "The
# cost of the spacing rule"): about 2 s of measuring. The heaviest plates the repository has
# use at most 297,648; a hostile plate of long overlapping triangles nested a few millimetres
# from tens of thousands of tiny pieces would use hundreds of millions. Past it, every pair
# not yet found apart is decided by its footprints (too close, since every pair measured has
# footprints within the spacing).
WORK_PAIRS = 10_000_000

# The most segments of outline one check makes, over every part and turn it projects
# (slice/README-details.md, "The work bound"): what bounds the time and memory of making the
# outlines, about 3 s and 200 MB at most. The heaviest plate made up for the worst case makes
# 5,898,150 (150 dense corners each laid by a rotation of its own); one of 150 parts of
# separate specks, each laid by a rotation of its own, would make 17.7 million. Past it, the
# `shadows` of check_placement raises _OutOfWork and every near pair is decided by its
# footprints.
OUTLINE_SEGMENTS = 8_000_000

# The most segments of outline one check places and anchors it gathers (slice/README-details.md,
# "The work bound"): an instance's outline placed once for its squares, then once more for
# each pair it is measured in, the whole outline looked at each time however little of it is
# near; each instance's anchors gathered once, then one for each square they hold once for
# each partner whose shadow they are asked about. This grows with the pairs times the
# outlines, which neither bound above counts: 150 instances of a part of three dense clouds
# far apart, their footprints all overlapping, would place outlines for minutes and hold
# gigabytes of anchors while measuring almost nothing. Past it, every pair not yet found apart
# is decided by its footprints.
PLACING_WORK = 40_000_000


class _OutOfWork(Exception):
    """The check has measured WORK_PAIRS pairs, made OUTLINE_SEGMENTS segments of outline, or
    placed PLACING_WORK segments and anchors."""


class _Work:
    """What is left of a check's WORK_PAIRS (or of another bound given)."""

    def __init__(self, pairs=None):
        self.left = WORK_PAIRS if pairs is None else pairs

    def take(self, pairs):
        """Count `pairs` measured; _OutOfWork if that is more than is left."""
        self.left -= int(pairs)
        if self.left < 0:
            raise _OutOfWork()


def _segment_distances(a, b):
    """The least distance between any segment of `a` (n, 2, 2) and any of `b` (m, 2, 2),
    every pair compared: 0 when two cross or touch, else the least of the four distances
    from an end of one to the other."""
    return float(_paired_distances(a[:, None], b[None, :]).min())


def _paired_distances(a, b):
    """The distances between segments `a` (..., 2, 2) and `b` (..., 2, 2), the two
    broadcast together: 0 where two cross or touch."""
    p, q = a[..., 0, :], a[..., 1, :]
    r, s = b[..., 0, :], b[..., 1, :]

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
    return np.where(crossing, 0.0, least)


class _Outline:
    """An outline's segments (k, 2, 2) with each one's bounding box, its own, and its spatial
    index made when first asked for."""

    def __init__(self, segments):
        self.segments = np.asarray(segments, dtype=np.float64).reshape(-1, 2, 2)
        self.low = np.minimum(self.segments[:, 0], self.segments[:, 1])
        self.high = np.maximum(self.segments[:, 0], self.segments[:, 1])
        # Each column on its own, contiguous: the box tests below cost a few passes, not a
        # reduction along short rows.
        self._columns = (np.ascontiguousarray(self.low[:, 0]), np.ascontiguousarray(self.low[:, 1]),
                         np.ascontiguousarray(self.high[:, 0]), np.ascontiguousarray(self.high[:, 1]))
        if len(self.segments):
            minx, miny, maxx, maxy = self._columns
            self.box = (np.array([minx.min(), miny.min()]), np.array([maxx.max(), maxy.max()]))
        self._index = None

    def within_box(self, low, high):
        """Whether each segment meets the box from `low` to `high`."""
        minx, miny, maxx, maxy = self._columns
        return (maxx >= low[0]) & (maxy >= low[1]) & (minx <= high[0]) & (miny <= high[1])

    def index(self):
        """A spatial index of the segments' bounding boxes."""
        if self._index is None:
            self._index = shapely.STRtree(shapely.box(self.low[:, 0], self.low[:, 1], self.high[:, 0],
                                                      self.high[:, 1]))
        return self._index


def _outlines_within(a, b, limit, direct_pairs=DIRECT_SEGMENT_PAIRS, work=None):
    """Whether a segment of `a` and one of `b` (_Outline, or segments (k, 2, 2)) are at most
    `limit` apart: every pair compared up to `direct_pairs` pairs, beyond that the pairs
    whose boxes come within `limit`, found through `a`'s spatial index. Each pair measured
    is taken from `work` (_Work)."""
    work = work or _Work()
    a = a if isinstance(a, _Outline) else _Outline(a)
    b = b if isinstance(b, _Outline) else _Outline(b)
    if len(a.segments) == 0 or len(b.segments) == 0:
        return False
    keep_b = b.within_box(a.box[0] - limit, a.box[1] + limit)
    if not keep_b.any():
        return False
    near_b, near_low, near_high = b.segments[keep_b], b.low[keep_b], b.high[keep_b]
    minx, miny, maxx, maxy = (column[keep_b] for column in b._columns)
    low, high = np.array([minx.min(), miny.min()]) - limit, np.array([maxx.max(), maxy.max()]) + limit
    keep_a = a.within_box(low, high)
    if not keep_a.any():
        return False
    if int(keep_a.sum()) * len(near_b) <= direct_pairs:
        work.take(int(keep_a.sum()) * len(near_b))
        return _segment_distances(a.segments[keep_a], near_b) <= limit
    tree = a.index()
    # In batches, so that outlines that cross stop at the first batch, and a batch's pairs
    # are counted before they are measured.
    for start in range(0, len(near_b), INDEX_BATCH):
        end = start + INDEX_BATCH
        boxes = shapely.box(near_low[start:end, 0] - limit, near_low[start:end, 1] - limit,
                            near_high[start:end, 0] + limit, near_high[start:end, 1] + limit)
        mine, theirs = tree.query(boxes)
        work.take(len(mine))
        if len(mine) and (_paired_distances(near_b[start:end][mine], a.segments[theirs]) <= limit).any():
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


def pair_plate(a, b):
    """Of two instances' plates (each its part's own), the one whose spacing holds between them:
    the larger."""
    return a if a['spacing'] >= b['spacing'] else b


def check_placement(instances, parts, plate, shadows=None):
    """The placement's problems: every off_plate, then every too_tall, then every too_close
    pair (i, j), i < j. Each is {'rule', 'instances', 'message'}; an empty list passes. An
    instance inside the margin of the area the printer keeps clear is off_plate too, with a
    `remedy` of its own.

    A part with settings of its own carries a `plate` of its own in `parts`, which says how
    tall its instances may be and how much room they need; between two instances the larger
    spacing holds (pair_plate). Every other part's is `plate`.

    Two instances are too close when their footprints come within the spacing and their
    shadows do too: their outlines do, or (only possible when their footprints meet) a piece
    of one's outline lies inside the other's shadow, the two outlines then being apart.

    `shadows(regions)` gives the Shadows of the instances `regions` names, {i: boxes}, the
    boxes ((minx, miny, maxx, maxy)) being where the instances it is tested against come
    within the spacing, so only its outline inside them is needed; it raises _OutOfWork past
    OUTLINE_SEGMENTS, and every pair in `regions` is then too close. Without it every
    instance's shadow is its footprint's hull (hull_shadows)."""
    labels = instance_labels([parts[instance['ref']]['name'] for instance in instances])
    footprints = [parts[instance['ref']]['footprints'][turn_of(instance)] for instance in instances]
    hulls = [instance_hull(instance, footprint) for instance, footprint in zip(instances, footprints)]
    lo = [plate['min'][i] + plate['margin'] - EPS_MM for i in (0, 1)]
    hi = [plate['max'][i] - plate['margin'] + EPS_MM for i in (0, 1)]
    problems = []
    polygons = [Polygon(hull) for hull in hulls]
    keep_clear = Polygon(plate['keep_clear']) if plate.get('keep_clear') else None
    for i, hull in enumerate(hulls):
        if any(not lo[k] <= point[k] <= hi[k] for point in hull for k in (0, 1)):
            problems.append({'rule': 'off_plate', 'instances': [i],
                             'message': OFF_PLATE_MESSAGE.format(label=labels[i])})
        elif keep_clear is not None and polygons[i].distance(keep_clear) < plate['margin'] - EPS_MM:
            problems.append({'rule': 'off_plate', 'instances': [i], 'remedy': KEEP_CLEAR_REMEDY,
                             'message': KEEP_CLEAR_MESSAGE.format(label=labels[i])})
    own = [parts[instance['ref']].get('plate', plate) for instance in instances]
    for i, footprint in enumerate(footprints):
        if footprint['height'] > own[i]['height'] + EPS_MM:
            too_tall = TOO_TALL_RAFT_MESSAGE if own[i].get('raft') else TOO_TALL_MESSAGE
            problems.append({'rule': 'too_tall', 'instances': [i],
                             'message': too_tall.format(label=labels[i], height=own[i]['height'])})
    widest = max((p['spacing'] for p in own), default=plate['spacing']) - EPS_MM
    pairs, by_limit = [], {}            # by_limit: the pairs of each spacing, measured apart below
    for i, j, meet in _near_pairs(polygons, widest):
        limit = pair_plate(own[i], own[j])['spacing'] - EPS_MM
        if limit == widest or meet or polygons[i].distance(polygons[j]) <= limit:
            pairs.append((i, j, meet))
            by_limit.setdefault(limit, []).append((i, j, meet))
    regions = {}
    for i, j, _ in pairs:
        limit = pair_plate(own[i], own[j])['spacing'] - EPS_MM
        regions.setdefault(i, []).append(_box(polygons[j], limit))
        regions.setdefault(j, []).append(_box(polygons[i], limit))
    try:
        found = (shadows or hull_shadows(hulls))(regions)
    except _OutOfWork:          # past OUTLINE_SEGMENTS: every near pair is close, as its footprints are
        found = None
    close, work, placing = set(), _Work(), _Work(PLACING_WORK)
    for limit, near in by_limit.items():
        close |= {(i, j) for i, j, _ in near} if found is None else _close_pairs(near, found, hulls, limit, work,
                                                                                  placing)
    for i, j, _ in pairs:
        if (i, j) in close:
            between = pair_plate(own[i], own[j])
            too_close = (TOO_CLOSE_SUPPORTS_MESSAGE if between.get('supports') else
                         TOO_CLOSE_RAFT_MESSAGE if between.get('raft') else TOO_CLOSE_MESSAGE)
            problems.append({'rule': 'too_close', 'instances': [i, j],
                             'message': too_close.format(label=labels[i], label2=labels[j],
                                                         spacing=between['spacing'])})
    return problems


def _close_pairs(pairs, found, hulls, limit, work, placing=None):
    """The pairs (i, j) of `pairs` whose shadows (Shadows `found`) are at most `limit`
    apart. First by their outlines: an end of each in one square of _cells, else measured.
    Then, for the pairs whose footprints meet and whose outlines stay apart, whether a piece
    of one lies inside the other (_contained). The pairs measured are taken from `work`
    (_Work), and each outline placed and anchor gathered from `placing` (a _Work of
    PLACING_WORK by default), before it is asked for; when either runs out, every pair not
    yet found apart is close, as its footprints are."""
    placing = placing or _Work(PLACING_WORK)

    def outline(k):
        placing.take(found.sizes(k)[0])
        return found.outline(k)
    close, apart, passed = set(), [], set()
    current = (None, None)          # the first instance's outline, kept while its pairs are measured
    try:
        cells = {i: _cells(outline(i), limit) for i in sorted({k for pair in pairs for k in pair[:2]})}
        for i, j, meet in pairs:
            if not cells[i].isdisjoint(cells[j]):
                close.add((i, j))
                continue
            if current[0] != i:
                current = (i, _Outline(outline(i)))
            if _outlines_within(current[1], _Outline(outline(j)), limit, work=work):
                close.add((i, j))
            elif meet:
                apart.append((i, j))
            else:
                passed.add((i, j))
        close.update(_contained(apart, found, hulls, limit, work, placing))
        passed.update(set(apart) - close)
    except _OutOfWork:
        close.update((i, j) for i, j, _ in pairs if (i, j) not in passed)
    return close


def _one_a_square(points, side):
    """(kept, standing): one of `points` (n, 2) for each square of side `side` that holds
    some, and for each point the index in `kept` of the one that stands for its square. Far
    off any plate, or with no side, every point stands for itself."""
    if side > 0 and len(points) and (np.abs(points) < 1e6).all():
        _, first, inverse = np.unique(np.floor(points / side).astype(np.int64), axis=0,
                                      return_index=True, return_inverse=True)
        return points[first], inverse.reshape(-1)
    return points, np.arange(len(points))


def _contained(apart, found, hulls, limit, work, placing=None):
    """The pairs (i, j) of `apart`, whose outlines are more than `limit` apart, in which a
    piece of one lies inside the other's shadow, asked of `found.holds` all at once.

    The questions are bounded by the footprints' area, not by the parts' triangles. An anchor of j
    that lies in i's shadow lies more than `limit` from i's outline; one that does not lies
    more than `limit` from the shadow, so the two are more than 2 x limit apart. So two
    anchors closer than 2 x limit share their answer, whichever instances they belong to,
    and of the anchors in one square of side limit / 2 (its diagonal 0.71 x limit, well
    within it) only one stands for them all: each instance's anchors are gathered once and
    cut to one a square, then each outer's partners' squares are cut again. And one that
    lies in the shadow lies more than `limit` inside it, so inside i's footprint (`hulls`)
    too: only one that does is asked about, and only the owners of those are kept. Each
    anchor gathered and each square handed to a partner is taken from `placing` (_Work)."""
    placing = placing or _Work(PLACING_WORK)
    side = limit / 2
    squares, partners = {}, {}
    for i, j in apart:
        partners.setdefault(i, []).append(j)
        partners.setdefault(j, []).append(i)
    asked, owners = {}, {}
    for outer in sorted(partners):
        groups = []
        for inner in partners[outer]:
            if inner not in squares:
                placing.take(found.sizes(inner)[1])
                points = np.asarray(found.anchors(inner), dtype=np.float64).reshape(-1, 2)
                squares[inner] = _one_a_square(points, side)[0]
            placing.take(len(squares[inner]))
            groups.append(squares[inner])
        points, standing = _one_a_square(np.concatenate(groups), side)
        # 0.01 mm of slack for the footprint's points, kept to 0.001 mm.
        deep = _deep_inside(hulls[outer], points, limit - 0.01)
        if deep.any():
            where = np.cumsum(deep) - 1             # each deep point's place among those asked
            keep = deep[standing]
            inners = np.repeat(partners[outer], [len(group) for group in groups])
            asked[outer] = points[deep]
            owners[outer] = (where[standing[keep]], inners[keep])
    answers = found.holds(asked, work) if asked else {}
    close = set()
    for outer, (where, inners) in owners.items():
        held = np.asarray(answers[outer], dtype=bool)[where]
        for inner in np.unique(inners[held]).tolist():
            close.add((min(outer, inner), max(outer, inner)))
    return close
