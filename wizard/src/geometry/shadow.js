// An instance's shadow and the distance between two shadows: the spacing rule as
// contracts/plate-configuration.md, "The spacing rule: shadows", defines it. A shadow is the union
// of all the part's triangles, placed by the instance's transform and projected straight down;
// the distance between two instances is the least distance between their shadows, 0 when they
// touch or overlap.
//
// Nothing here builds the union itself. Two facts make it unneeded:
//   - The boundary of the union lies on the triangles' projected edges, and an edge that two
//     triangles of non-zero projected area lie on opposite sides of has every point of its
//     inside within the union's inside, so it is no part of the boundary. The edges left (the
//     shadow's *edges* below) hold the whole boundary, and every point of them is in the shadow.
//     So two shadows that do not meet are exactly the least distance between their edges apart.
//   - Two shadows can meet with no edge of one meeting an edge of the other only when a whole
//     connected run of one's edges lies inside the other. One point of each run (its *marks*),
//     tested inside the other's triangles, finds that.
//
// What is worked out, and when, so that a check during a drag compares only what is near:
//   - once for each part: its corners with repeats joined, and each edge with its triangles;
//   - once for each part and lie: the edges, the marks and the triangles seen from above, about
//     the footprint's centre, with a grid of the triangles for the test of a point;
//   - once for each part, lie and angle (the angles last used kept): the edges turned, with a
//     grid of them in squares of the spacing.
// A pair of instances is measured only when their footprints, which hold their shadows, are
// within the spacing (placement.js); then each edge of one is compared only with the edges of the
// other in the squares within the spacing of it.

import { cosSin } from './outline.js';

// The angles kept for one part and lie: a turn by the handle meets a new angle at each degree.
const ANGLES_KEPT = 16;
// The most squares along a side of the grid of a lie's triangles.
const TRIANGLE_GRID_MAX = 256;

// ---- once for each part

// The part's corners with each repeat joined (equal only when every coordinate is), each
// triangle's three corners by number, and each edge (two corner numbers, the lower first) with
// the third corner of every triangle that has it.
function topologyOf(positions) {
  const triangles = Math.floor(positions.length / 9);
  const n = triangles * 3;
  let size = 1;
  while (size < n * 2) size *= 2;
  const table = new Int32Array(size).fill(-1);
  const corners = new Float64Array(n * 3);
  const ids = new Int32Array(n);
  const f64 = new Float64Array(1);
  const bits = new Uint32Array(f64.buffer);
  let count = 0;
  for (let i = 0; i < n; i++) {
    const x = positions[i * 3], y = positions[i * 3 + 1], z = positions[i * 3 + 2];
    let h = 2166136261;
    f64[0] = x; h = Math.imul(h ^ bits[0], 16777619); h = Math.imul(h ^ bits[1], 16777619);
    f64[0] = y; h = Math.imul(h ^ bits[0], 16777619); h = Math.imul(h ^ bits[1], 16777619);
    f64[0] = z; h = Math.imul(h ^ bits[0], 16777619); h = Math.imul(h ^ bits[1], 16777619);
    let slot = (h >>> 0) & (size - 1);
    for (;;) {
      const k = table[slot];
      if (k < 0) {
        table[slot] = count;
        corners[count * 3] = x; corners[count * 3 + 1] = y; corners[count * 3 + 2] = z;
        ids[i] = count;
        count += 1;
        break;
      }
      if (corners[k * 3] === x && corners[k * 3 + 1] === y && corners[k * 3 + 2] === z) { ids[i] = k; break; }
      slot = (slot + 1) & (size - 1);
    }
  }
  // Each edge of each triangle, grouped by its two corners.
  const groupOf = new Map();
  const occurrenceGroup = new Int32Array(n).fill(-1);
  const lo = [];
  const hi = [];
  let closed = true;
  const forward = [];
  for (let t = 0; t < triangles; t++) {
    for (let e = 0; e < 3; e++) {
      const a = ids[t * 3 + e], b = ids[t * 3 + ((e + 1) % 3)];
      if (a === b) continue;
      const l = a < b ? a : b, u = a < b ? b : a;
      const key = l * count + u;
      let g = groupOf.get(key);
      if (g === undefined) {
        g = lo.length;
        groupOf.set(key, g);
        lo.push(l); hi.push(u); forward.push(0);
      }
      occurrenceGroup[t * 3 + e] = g;
      forward[g] += a < b ? 1 : -1;
    }
  }
  const groups = lo.length;
  const start = new Int32Array(groups + 1);
  for (let i = 0; i < n; i++) if (occurrenceGroup[i] >= 0) start[occurrenceGroup[i] + 1] += 1;
  for (let g = 0; g < groups; g++) start[g + 1] += start[g];
  const third = new Int32Array(start[groups]);
  const fill = start.slice(0, groups);
  for (let t = 0; t < triangles; t++) {
    for (let e = 0; e < 3; e++) {
      const g = occurrenceGroup[t * 3 + e];
      if (g < 0) continue;
      third[fill[g]++] = ids[t * 3 + ((e + 2) % 3)];
    }
  }
  // Closed and wound one way: every edge in exactly two triangles, once each way round.
  for (let g = 0; g < groups && closed; g++) {
    if (start[g + 1] - start[g] !== 2 || forward[g] !== 0) closed = false;
  }
  return {
    count, corners, ids, triangles, closed, groups,
    lo: Int32Array.from(lo), hi: Int32Array.from(hi), start, third,
  };
}

// ---- once for each part and lie

// A grid over [x0, y0] with `nx` by `ny` squares `cell` across, listing for each square the
// items whose boxes (boxOf(i) -> [x0, y0, x1, y1]) touch it.
function gridOf(items, boxOf, x0, y0, cell, nx, ny) {
  const counts = new Int32Array(nx * ny + 1);
  const span = (i) => {
    const [bx0, by0, bx1, by1] = boxOf(i);
    return [
      Math.max(0, Math.min(nx - 1, Math.floor((bx0 - x0) / cell))), Math.max(0, Math.min(ny - 1, Math.floor((by0 - y0) / cell))),
      Math.max(0, Math.min(nx - 1, Math.floor((bx1 - x0) / cell))), Math.max(0, Math.min(ny - 1, Math.floor((by1 - y0) / cell))),
    ];
  };
  const spans = new Int32Array(items * 4);
  for (let i = 0; i < items; i++) {
    const s = span(i);
    spans.set(s, i * 4);
    for (let cy = s[1]; cy <= s[3]; cy++) for (let cx = s[0]; cx <= s[2]; cx++) counts[cy * nx + cx + 1] += 1;
  }
  for (let c = 0; c < nx * ny; c++) counts[c + 1] += counts[c];
  const list = new Int32Array(counts[nx * ny]);
  const fill = counts.slice(0, nx * ny);
  for (let i = 0; i < items; i++) {
    for (let cy = spans[i * 4 + 1]; cy <= spans[i * 4 + 3]; cy++) {
      for (let cx = spans[i * 4]; cx <= spans[i * 4 + 2]; cx++) list[fill[cy * nx + cx]++] = i;
    }
  }
  return { x0, y0, cell, nx, ny, start: counts, list };
}

// The shadow of the part laid by the matrix `m`, about `centre` (the footprint's centre, as
// placement.js works it out): `edges` [x0, y0, x1, y1, ...], `marks` [x, y, ...], `triangles`
// [x0, y0, x1, y1, x2, y2, ...] seen from above with their grid, and the box of it all.
function layShadow(topology, m, centre) {
  const { count, corners, ids, triangles, closed, groups, lo, hi, start, third } = topology;
  const px = new Float64Array(count), py = new Float64Array(count);
  for (let i = 0; i < count; i++) {
    const x = corners[i * 3], y = corners[i * 3 + 1], z = corners[i * 3 + 2];
    px[i] = m[0][0] * x + m[0][1] * y + m[0][2] * z - centre[0];
    py[i] = m[1][0] * x + m[1][1] * y + m[1][2] * z - centre[1];
  }
  // The triangles seen from above that cover it. A closed part wound one way is covered by those
  // facing up alone (or those facing down alone): every line straight down through it leaves it
  // through a face of each. Any other part needs every triangle that is not seen end on.
  const cover = [];
  for (let t = 0; t < triangles; t++) {
    const a = ids[t * 3], b = ids[t * 3 + 1], c = ids[t * 3 + 2];
    const cross = (px[b] - px[a]) * (py[c] - py[a]) - (py[b] - py[a]) * (px[c] - px[a]);
    if (closed ? cross > 0 : cross !== 0) cover.push(t);
  }
  // each wound counterclockwise, for the clipping below
  const tri = new Float64Array(cover.length * 6);
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (let i = 0; i < count; i++) {
    if (px[i] < x0) x0 = px[i]; if (px[i] > x1) x1 = px[i];
    if (py[i] < y0) y0 = py[i]; if (py[i] > y1) y1 = py[i];
  }
  cover.forEach((t, k) => {
    const a = ids[t * 3], b = ids[t * 3 + 1], c = ids[t * 3 + 2];
    const cross = (px[b] - px[a]) * (py[c] - py[a]) - (py[b] - py[a]) * (px[c] - px[a]);
    const order = cross > 0 ? [a, b, c] : [a, c, b];
    order.forEach((v, n) => { tri[k * 6 + n * 2] = px[v]; tri[k * 6 + n * 2 + 1] = py[v]; });
  });
  const side = Math.max(1, Math.min(TRIANGLE_GRID_MAX, Math.ceil(Math.sqrt(cover.length))));
  const cell = Math.max(x1 - x0, y1 - y0, 1e-9) / side;
  const nx = Math.max(1, Math.ceil((x1 - x0) / cell) || 1), ny = Math.max(1, Math.ceil((y1 - y0) / cell) || 1);
  const triangleGrid = gridOf(cover.length, (k) => {
    const o = k * 6;
    return [Math.min(tri[o], tri[o + 2], tri[o + 4]), Math.min(tri[o + 1], tri[o + 3], tri[o + 5]),
      Math.max(tri[o], tri[o + 2], tri[o + 4]), Math.max(tri[o + 1], tri[o + 3], tri[o + 5])];
  }, x0, y0, cell, nx, ny);
  const covering = { tri, grid: triangleGrid, stamp: new Int32Array(cover.length), round: 0 };

  // The edges: each projected edge but those with triangles on both of its sides, and then but
  // those whose other side the shadow covers all along (an edge of the top face round a pocket,
  // the lower edge of a wall): what is left is the outline, with no more than a few edges inside
  // it, so that the distances compare few edges.
  const kept = [];
  const seen = new Set();
  const sides = new Map();
  for (let g = 0; g < groups; g++) {
    const a = lo[g], b = hi[g];
    const ex = px[b] - px[a], ey = py[b] - py[a];
    if (ex === 0 && ey === 0) continue;
    let left = false, right = false;
    for (let k = start[g]; k < start[g + 1]; k++) {
      const c = third[k];
      const cross = ex * (py[c] - py[a]) - ey * (px[c] - px[a]);
      if (cross > 0) left = true;
      else if (cross < 0) right = true;
    }
    if (left && right) continue;
    // An edge only one triangle has (a part not closed, or a corner in the middle of another
    // triangle's edge) has triangles on one side at most; an edge of a triangle seen edge on has
    // none. Edges seen end on are points of other edges, but for a triangle seen end on from
    // every side, taken below.
    // Edges one above another seen as one (the rings of a wall straight up): kept once, and
    // whether a side of the edge is covered asked once for all of them, from the edge's ends in
    // one order (the other order's side is the opposite one).
    const ka = `${px[a]},${py[a]}`, kb = `${px[b]},${py[b]}`;
    const forward = ka < kb;
    const key = forward ? `${ka},${kb}` : `${kb},${ka}`;
    if (seen.has(key)) continue;
    const covers = (side) => {
      let known = sides.get(key);
      if (!known) { known = new Map(); sides.set(key, known); }
      const s = forward ? side : -side;
      if (!known.has(s)) {
        const [p, q] = forward ? [a, b] : [b, a];
        known.set(s, sideCovered(covering, px[p], py[p], px[q], py[q], s));
      }
      return known.get(s);
    };
    const inside = (left || covers(-1)) && (right || covers(1));
    if (inside) continue;
    seen.add(key);
    kept.push(g);
  }
  const edges = new Float64Array(kept.length * 4);
  const parent = new Int32Array(count).map((_, i) => i);
  const root = (i) => { while (parent[i] !== i) { parent[i] = parent[parent[i]]; i = parent[i]; } return i; };
  kept.forEach((g, k) => {
    const a = lo[g], b = hi[g];
    edges[k * 4] = px[a]; edges[k * 4 + 1] = py[a]; edges[k * 4 + 2] = px[b]; edges[k * 4 + 3] = py[b];
    const ra = root(a), rb = root(b);
    if (ra !== rb) parent[ra] = rb;
  });
  // One mark for each connected run of edges, at a corner of it.
  const markOf = new Map();
  for (const g of kept) {
    const r = root(lo[g]);
    if (!markOf.has(r)) markOf.set(r, lo[g]);
  }
  // A triangle seen end on from every side: a single point of the shadow, its own run.
  const pointsAlone = [];
  for (let t = 0; t < triangles; t++) {
    const a = ids[t * 3], b = ids[t * 3 + 1], c = ids[t * 3 + 2];
    if (px[a] === px[b] && px[b] === px[c] && py[a] === py[b] && py[b] === py[c]) pointsAlone.push(a);
  }
  const markCorners = [...markOf.values(), ...pointsAlone];
  const marks = new Float64Array(markCorners.length * 2);
  markCorners.forEach((c, k) => { marks[k * 2] = px[c]; marks[k * 2 + 1] = py[c]; });
  return { edges, marks, triangles: tri, triangleGrid, box: [x0, y0, x1, y1], turned: new Map() };
}

// How far beside an edge its side is looked at: a gap in the shadow narrower than this along an
// edge is not seen, which moves no distance by more than this.
const SIDE_MM = 1e-5;

// Whether the shadow's triangles (`covering`) cover the strip along the edge from (ax, ay) to
// (bx, by) on its right (`s` 1) or its left (`s` -1), all along it: the edge moved SIDE_MM that
// way is clipped to each triangle near it, and the pieces must join from end to end.
function sideCovered(covering, ax, ay, bx, by, s) {
  const { tri, grid: g } = covering;
  const len = Math.hypot(bx - ax, by - ay);
  const nx = (s * (by - ay)) / len, ny = (-s * (bx - ax)) / len;
  const sx = ax + nx * SIDE_MM, sy = ay + ny * SIDE_MM, dx = bx - ax, dy = by - ay;
  const c0 = Math.max(0, Math.floor((Math.min(sx, sx + dx) - g.x0) / g.cell)), c1 = Math.min(g.nx - 1, Math.floor((Math.max(sx, sx + dx) - g.x0) / g.cell));
  const r0 = Math.max(0, Math.floor((Math.min(sy, sy + dy) - g.y0) / g.cell)), r1 = Math.min(g.ny - 1, Math.floor((Math.max(sy, sy + dy) - g.y0) / g.cell));
  if (c0 > c1 || r0 > r1) return false;
  covering.round += 1;
  if (covering.round > 0x3fffffff) { covering.round = 1; covering.stamp.fill(0); }
  const round = covering.round;
  const pieces = [];
  for (let r = r0; r <= r1; r++) {
    for (let c = c0; c <= c1; c++) {
      const cellIndex = r * g.nx + c;
      for (let k = g.start[cellIndex]; k < g.start[cellIndex + 1]; k++) {
        const t = g.list[k];
        if (covering.stamp[t] === round) continue;
        covering.stamp[t] = round;
        // the part of the moved edge inside triangle t, wound counterclockwise: inside every
        // one of its edges' left half-planes
        let t0 = 0, t1 = 1;
        const o = t * 6;
        for (let e = 0; e < 3 && t0 <= t1; e++) {
          const px = tri[o + e * 2], py = tri[o + e * 2 + 1];
          const qx = tri[o + ((e + 1) % 3) * 2], qy = tri[o + ((e + 1) % 3) * 2 + 1];
          // f(t) = cross(q - p, point(t) - p), at least 0 inside
          const f0 = (qx - px) * (sy - py) - (qy - py) * (sx - px);
          const df = (qx - px) * dy - (qy - py) * dx;
          if (df === 0) { if (f0 < 0) t1 = -1; continue; }
          const tz = -f0 / df;
          if (df > 0) { if (tz > t0) t0 = tz; } else if (tz < t1) t1 = tz;
        }
        if (t0 <= t1) pieces.push([t0, t1]);
      }
    }
  }
  pieces.sort((p, q) => p[0] - q[0]);
  let reach = 0;
  for (const [p0, p1] of pieces) {
    // two triangles meeting on a line give pieces that meet to a rounding
    if (p0 > reach + 1e-12) return false;
    if (p1 > reach) reach = p1;
    if (reach >= 1) return true;
  }
  return false;
}

// ---- once for each part, lie and angle

function turnedShadow(shadow, angle, cell) {
  const key = `${angle}|${cell}`;
  let t = shadow.turned.get(key);
  if (t) {
    // the most recently used last, so that the oldest goes first
    shadow.turned.delete(key);
    shadow.turned.set(key, t);
    return t;
  }
  const [c, s] = cosSin(angle);
  const src = shadow.edges;
  const edges = new Float64Array(src.length);
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (let i = 0; i < src.length; i += 2) {
    const x = c * src[i] - s * src[i + 1], y = s * src[i] + c * src[i + 1];
    edges[i] = x; edges[i + 1] = y;
    if (x < x0) x0 = x; if (x > x1) x1 = x;
    if (y < y0) y0 = y; if (y > y1) y1 = y;
  }
  const n = edges.length / 4;
  const nx = Math.max(1, Math.ceil((x1 - x0) / cell) || 1), ny = Math.max(1, Math.ceil((y1 - y0) / cell) || 1);
  const grid = gridOf(n, (k) => {
    const o = k * 4;
    return [Math.min(edges[o], edges[o + 2]), Math.min(edges[o + 1], edges[o + 3]), Math.max(edges[o], edges[o + 2]), Math.max(edges[o + 1], edges[o + 3])];
  }, x0, y0, cell, nx, ny);
  t = { angle, edges, grid, box: [x0, y0, x1, y1], stamp: new Int32Array(n), round: 0, shadow };
  shadow.turned.set(key, t);
  if (shadow.turned.size > ANGLES_KEPT) shadow.turned.delete(shadow.turned.keys().next().value);
  return t;
}

// The shadow of the part whose triangles are `positions`, laid by the matrix `m` (its lie's key
// `turn`), about the footprint's `centre`, turned by `angle` degrees, with its edges in a grid of
// squares `cell` across. Worked out once and kept in `cache` under the positions themselves, so
// that a part forgotten takes its shadows with it.
export function shadowOf(positions, turn, m, centre, angle, cell, cache) {
  let byPart = cache.get(positions);
  if (!byPart || !byPart.topology) {
    byPart = { topology: topologyOf(positions), lays: new Map() };
    cache.set(positions, byPart);
  }
  let lay = byPart.lays.get(turn);
  if (!lay) {
    lay = layShadow(byPart.topology, m, centre);
    byPart.lays.set(turn, lay);
  }
  return turnedShadow(lay, angle, cell);
}

// ---- distances

function pointSegment2(px, py, ax, ay, bx, by) {
  const ex = bx - ax, ey = by - ay;
  const len2 = ex * ex + ey * ey;
  let t = len2 > 0 ? ((px - ax) * ex + (py - ay) * ey) / len2 : 0;
  t = t < 0 ? 0 : t > 1 ? 1 : t;
  const dx = ax + t * ex - px, dy = ay + t * ey - py;
  return dx * dx + dy * dy;
}

// The squared least distance between the segments ab and cd: 0 when they cross.
export function segmentDistance2(ax, ay, bx, by, cx, cy, dx, dy) {
  const d1 = (dx - cx) * (ay - cy) - (dy - cy) * (ax - cx);
  const d2 = (dx - cx) * (by - cy) - (dy - cy) * (bx - cx);
  const d3 = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
  const d4 = (bx - ax) * (dy - ay) - (by - ay) * (dx - ax);
  if (((d1 > 0 && d2 < 0) || (d1 < 0 && d2 > 0)) && ((d3 > 0 && d4 < 0) || (d3 < 0 && d4 > 0))) return 0;
  return Math.min(
    pointSegment2(ax, ay, cx, cy, dx, dy), pointSegment2(bx, by, cx, cy, dx, dy),
    pointSegment2(cx, cy, ax, ay, bx, by), pointSegment2(dx, dy, ax, ay, bx, by),
  );
}

// Whether the point (x, y), on the plate, is in the shadow `t` of an instance at (ix, iy): in or
// on one of its triangles.
function inShadow(t, ix, iy, x, y) {
  // back to the lie's own frame, before the angle
  const [c, s] = cosSin(t.angle);
  const rx = x - ix, ry = y - iy;
  const lx = c * rx + s * ry, ly = -s * rx + c * ry;
  const { triangles: tri, triangleGrid: g, box } = t.shadow;
  const tol = 1e-9;
  if (lx < box[0] - tol || lx > box[2] + tol || ly < box[1] - tol || ly > box[3] + tol) return false;
  const cx = Math.max(0, Math.min(g.nx - 1, Math.floor((lx - g.x0) / g.cell)));
  const cy = Math.max(0, Math.min(g.ny - 1, Math.floor((ly - g.y0) / g.cell)));
  const cellIndex = cy * g.nx + cx;
  for (let k = g.start[cellIndex]; k < g.start[cellIndex + 1]; k++) {
    const o = g.list[k] * 6;
    const ax = tri[o], ay = tri[o + 1], bx = tri[o + 2], by = tri[o + 3], qx = tri[o + 4], qy = tri[o + 5];
    const w = (bx - ax) * (qy - ay) - (by - ay) * (qx - ax);
    const sign = w > 0 ? 1 : -1;
    const scale = Math.abs(w) * 1e-12;
    const e0 = sign * ((bx - ax) * (ly - ay) - (by - ay) * (lx - ax));
    const e1 = sign * ((qx - bx) * (ly - by) - (qy - by) * (lx - bx));
    const e2 = sign * ((ax - qx) * (ly - qy) - (ay - qy) * (lx - qx));
    if (e0 >= -scale && e1 >= -scale && e2 >= -scale) return true;
  }
  return false;
}

// The least distance between the shadow `a` of an instance at (ax, ay) and the shadow `b` of one
// at (bx, by), when it is less than `need`; otherwise a number not less than `need`.
export function shadowDistance(a, ax, ay, b, bx, by, need) {
  // the edges of the one with fewer, against the grid of the other's
  let p = a, px = ax, py = ay, q = b, qx = bx, qy = by;
  if (p.edges.length > q.edges.length) { p = b; px = bx; py = by; q = a; qx = ax; qy = ay; }
  const ox = px - qx, oy = py - qy; // p's edges in q's frame
  const g = q.grid;
  const [qx0, qy0, qx1, qy1] = q.box;
  let best2 = need * need;
  const e = p.edges;
  const f = q.edges;
  for (let i = 0; i < e.length; i += 4) {
    const sx = e[i] + ox, sy = e[i + 1] + oy, tx = e[i + 2] + ox, ty = e[i + 3] + oy;
    const reach = Math.sqrt(best2);
    const lx = Math.min(sx, tx) - reach, hx = Math.max(sx, tx) + reach;
    const ly = Math.min(sy, ty) - reach, hy = Math.max(sy, ty) + reach;
    if (hx < qx0 || lx > qx1 || hy < qy0 || ly > qy1) continue;
    // each of q's edges compared once with this edge, though it lies in several squares
    q.round += 1;
    if (q.round > 0x3fffffff) { q.round = 1; q.stamp.fill(0); }
    const round = q.round;
    const c0 = Math.max(0, Math.floor((lx - g.x0) / g.cell)), c1 = Math.min(g.nx - 1, Math.floor((hx - g.x0) / g.cell));
    const r0 = Math.max(0, Math.floor((ly - g.y0) / g.cell)), r1 = Math.min(g.ny - 1, Math.floor((hy - g.y0) / g.cell));
    for (let r = r0; r <= r1; r++) {
      for (let c = c0; c <= c1; c++) {
        const cellIndex = r * g.nx + c;
        for (let k = g.start[cellIndex]; k < g.start[cellIndex + 1]; k++) {
          const j = g.list[k];
          if (q.stamp[j] === round) continue;
          q.stamp[j] = round;
          const o = j * 4;
          const d2 = segmentDistance2(sx, sy, tx, ty, f[o], f[o + 1], f[o + 2], f[o + 3]);
          if (d2 < best2) {
            best2 = d2;
            if (d2 === 0) return 0;
          }
        }
      }
    }
  }
  // One shadow wholly inside the other, no edge meeting an edge: a mark of one inside the other.
  for (const [s, sx, sy, o, oxp, oyp] of [[a, ax, ay, b, bx, by], [b, bx, by, a, ax, ay]]) {
    const [c, sn] = cosSin(s.angle);
    const m = s.shadow.marks;
    const [ox0, oy0, ox1, oy1] = o.box;
    for (let i = 0; i < m.length; i += 2) {
      const x = c * m[i] - sn * m[i + 1] + sx, y = sn * m[i] + c * m[i + 1] + sy;
      if (x < ox0 + oxp - 1e-9 || x > ox1 + oxp + 1e-9 || y < oy0 + oyp - 1e-9 || y > oy1 + oyp + 1e-9) continue;
      if (inShadow(o, oxp, oyp, x, y)) return 0;
    }
  }
  return best2 < need * need ? Math.sqrt(best2) : need;
}
