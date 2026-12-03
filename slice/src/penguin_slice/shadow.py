"""An instance's shadow, which the spacing rule measures (contracts/plate-configuration.md,
"The spacing rule: shadows"; slice/README-details.md, "Shadows").

The shadow is the union of every triangle of the placed part projected straight down onto
the plate. It is never built as a polygon: the union of a part's 157,284 triangles takes
GEOS seconds. The rule needs only two things of it, and both come from the mesh's edges:

- its outline: every projected edge that may bound it. An edge shared by exactly two
  triangles whose third corners project to opposite sides of it, each by more than FLAT_MM2
  of doubled area, has its two triangles on both sides, so it lies inside the shadow and is
  left out. (Two such triangles cover an edge whatever further triangles use it, so leaving
  out an edge of three or more whose first two lie so would give the same shadow; keeping
  it only costs a segment, and such edges are rare.) Every other edge is kept (an open edge, an edge of three triangles or more, an
  edge of a triangle seen edge on, an edge where the surface folds over seen from above), so
  the shadow's boundary lies on the kept edges and every kept edge lies in the shadow. Two
  shadows that do not overlap are then exactly as far apart as their outlines.
- one anchor for each separate piece of the outline (its edges joined at shared corners):
  when two outlines stay apart, two shadows overlap only if a whole piece of one lies inside
  the other, which an anchor of that piece shows, asked of the other's triangles
  (Triangles).

A part's edges are paired once (EdgeTable); each turn of the part then costs a projection
and a few comparisons per edge. plate.check_placement decides the rule from these.
"""
from dataclasses import dataclass

import numpy as np
import shapely

from .mesh import _component_roots, _unique_rows

# Doubled projected area, in mm², at or under which a triangle counts as seen edge on: all
# its edges are kept (keeping an edge is always safe; leaving one out needs both triangles
# clearly on its two sides).
FLAT_MM2 = 1e-9
NEAR_BOXES = 8          # near(): past this many boxes, one box round them all


@dataclass
class EdgeTable:
    """A mesh's edges, each once: its two corners (`lo` < `hi`), how many triangles use it,
    and for the first two of them the triangle's normal (the cross product of two of its
    sides, its length twice the triangle's area) signed so that, turned by a matrix M, its
    z (M's third row dotted with it) is the doubled area seen from above with which the
    triangle's third corner lies to the left of the edge running lo -> hi (`side1`,
    `side2`; `side2` is `side1` for an edge of one triangle). A turn preserves cross
    products, so the doubled area seen from above is the turned normal's z."""
    lo: np.ndarray
    hi: np.ndarray
    uses: np.ndarray
    side1: np.ndarray
    side2: np.ndarray


def edge_table(mesh):
    """The EdgeTable of a mesh (mesh.Mesh)."""
    faces = mesh.faces
    corners = mesh.vertices[faces]
    normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    a = faces.reshape(-1)
    b = faces[:, [1, 2, 0]].reshape(-1)
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    # Seen from the edge running lo -> hi, the third corner lies on the side the triangle's
    # signed area gives when the triangle runs a -> b, the other side when it runs b -> a.
    sign = np.where(a < b, 1.0, -1.0)
    face = np.repeat(np.arange(len(faces)), 3)
    order = np.argsort(lo.astype(np.int64) * len(mesh.vertices) + hi, kind="stable")
    lo, hi, sign, face = lo[order], hi[order], sign[order], face[order]
    first = np.ones(len(lo), dtype=bool)
    first[1:] = (lo[1:] != lo[:-1]) | (hi[1:] != hi[:-1])
    starts = np.flatnonzero(first)
    uses = np.diff(np.append(starts, len(lo)))
    second = np.where(uses >= 2, starts + 1, starts)
    return EdgeTable(lo[starts], hi[starts], uses, normal[face[starts]] * sign[starts, None],
                     normal[face[second]] * sign[second, None])


def outline(mesh, table, matrix):
    """(segments, anchors) of the mesh turned by the 3 x 3 `matrix` (v' = M v) and seen from
    above, in the turned part's own x and y: `segments` (k, 2, 2) the kept edges, each once
    and none of zero length, `anchors` (r, 2) one corner of each separate piece of them."""
    matrix = np.asarray(matrix, dtype=np.float64)
    side1, side2 = table.side1 @ matrix[2], table.side2 @ matrix[2]
    inside = ((table.uses == 2) & (side1 * side2 < 0)
              & (np.abs(side1) > FLAT_MM2) & (np.abs(side2) > FLAT_MM2))
    lo, hi = table.lo[~inside], table.hi[~inside]
    marked = np.zeros(len(mesh.vertices), dtype=bool)
    marked[lo] = marked[hi] = True
    renumbered = np.cumsum(marked) - 1                  # the corners the kept edges use, in order
    lo, hi = renumbered[lo], renumbered[hi]
    xy = mesh.vertices[marked] @ matrix[:2].T
    # Corners that fall on one point seen from above (the two ends of an upright edge) are
    # one point; an edge between two such is a point and is left out, and edges that fall on
    # one segment (a wall's top and bottom edges) are kept once.
    points, point_of = _unique_rows(xy)
    a, b = point_of[lo], point_of[hi]
    a, b = np.minimum(a, b), np.maximum(a, b)
    keys = np.unique(a[a != b].astype(np.int64) * len(points) + b[a != b])
    # Each piece's anchor is its rightmost corner: a corner on the edge of the piece's
    # footprint, which another instance's shadow seldom reaches far inside.
    roots = _component_roots(np.stack([lo, hi], axis=1), len(xy))
    order = np.lexsort((xy[:, 1], xy[:, 0], roots))
    last = np.ones(len(order), dtype=bool)
    last[:-1] = roots[order][1:] != roots[order][:-1]
    anchors = xy[order[last]]
    return np.stack([points[keys // len(points)], points[keys % len(points)]], axis=1), anchors


def placed(points, angle_cos_sin, offset, x, y):
    """Points (..., 2) of the turned part moved onto the plate as an instance is
    (plate.instance_matrix): turned by the angle about the footprint's centre `offset`,
    that centre at (x, y)."""
    c, s = angle_cos_sin
    u, v = points[..., 0] - offset[0], points[..., 1] - offset[1]
    return np.stack([c * u - s * v + x, s * u + c * v + y], axis=-1)


def unplaced(points, angle_cos_sin, offset, x, y):
    """placed's inverse: points (..., 2) on the plate back in the turned part's own x and y."""
    c, s = angle_cos_sin
    u, v = points[..., 0] - x, points[..., 1] - y
    return np.stack([c * u + s * v + offset[0], -s * u + c * v + offset[1]], axis=-1)


def near(segments, boxes):
    """The segments whose bounding box meets one of `boxes` ((minx, miny, maxx, maxy) each);
    past NEAR_BOXES boxes, the one box round them all, which keeps more and costs less."""
    x0, y0, x1, y1 = segments[:, 0, 0], segments[:, 0, 1], segments[:, 1, 0], segments[:, 1, 1]
    lowx, highx = np.minimum(x0, x1), np.maximum(x0, x1)
    lowy, highy = np.minimum(y0, y1), np.maximum(y0, y1)
    if len(boxes) > NEAR_BOXES:
        boxes = [(min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes),
                  max(b[3] for b in boxes))]
    keep = np.zeros(len(segments), dtype=bool)
    for minx, miny, maxx, maxy in boxes:
        keep |= (highx >= minx) & (lowx <= maxx) & (highy >= miny) & (lowy <= maxy)
    return segments[keep]


HOLD_BATCH = 8          # Triangles.hold asks the index about this many points at a time
DIRECT_POINTS = 8       # up to this many points, Triangles.hold looks at every box, with no index


class Triangles:
    """A turned part's triangles seen from above, in its own x and y less `centre`, for
    asking whether a point lies in its shadow: a point costs the triangles whose bounding
    box holds it, found by looking at every box for a few points and through a spatial
    index of the boxes, made when first needed, for more. `triangles` (m, 3, 3) are the
    part's (mesh.read_triangles). Triangles seen edge on are left out: they hold no point
    but their edges, which the outline holds and the rule measures first."""

    def __init__(self, triangles, matrix, centre=(0.0, 0.0)):
        m = np.asarray(matrix, dtype=np.float64)[:2]
        a, b, c = ((triangles[:, k] @ m.T) - np.asarray(centre[:2], dtype=np.float64) for k in range(3))
        keep = np.abs(_cross(a, b, c)) > FLAT_MM2
        self.a, self.b, self.c = a[keep], b[keep], c[keep]
        self.low = np.minimum(np.minimum(self.a, self.b), self.c)
        self.high = np.maximum(np.maximum(self.a, self.b), self.c)
        self._index = None

    def _boxes_holding(self, points, direct):
        """(mine, theirs): each pair of an index into `points` and a triangle whose box
        holds that point, found by looking at every box when `direct`, else by the index."""
        if direct:
            found = [np.flatnonzero((self.low <= point).all(axis=1) & (point <= self.high).all(axis=1))
                     for point in points]
            return (np.repeat(np.arange(len(points)), [len(f) for f in found]),
                    np.concatenate(found) if found else np.zeros(0, dtype=np.int64))
        if self._index is None:
            self._index = shapely.STRtree(shapely.box(self.low[:, 0], self.low[:, 1], self.high[:, 0],
                                                      self.high[:, 1]))
        return self._index.query(shapely.points(points))

    def hold(self, points, work=None):
        """Which of `points` (n, 2) lie in one of the triangles, its edges included: a
        boolean array (n,). Asked HOLD_BATCH points at a time, so that a point under many
        layers of triangles never lists them all for many points at once; each batch's pairs
        of a point and a triangle whose box holds it are taken from `work` (plate._Work)
        before they are measured."""
        points = np.asarray(points, dtype=np.float64).reshape(-1, 2)
        held = np.zeros(len(points), dtype=bool)
        if len(self.a) == 0 or len(points) == 0:
            return held
        direct = len(points) <= DIRECT_POINTS
        batch = len(points) if direct else HOLD_BATCH
        for start in range(0, len(points), batch):
            mine, theirs = self._boxes_holding(points[start:start + batch], direct)
            if work is not None:
                work.take(len(mine))
            p, a, b, c = points[start + mine], self.a[theirs], self.b[theirs], self.c[theirs]
            d1, d2, d3 = _cross(a, b, p), _cross(b, c, p), _cross(c, a, p)
            tol = 1e-12
            inside = ((d1 >= -tol) & (d2 >= -tol) & (d3 >= -tol)) | ((d1 <= tol) & (d2 <= tol) & (d3 <= tol))
            held[start + mine[inside]] = True
        return held


def _cross(a, b, p):
    """The doubled signed area of (a, b, p) for arrays of a and b and one or more p."""
    p = np.asarray(p)
    return (b[..., 0] - a[..., 0]) * (p[..., 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (p[..., 0] - a[..., 0])
