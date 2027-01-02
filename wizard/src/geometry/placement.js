// The placement check: the slice service's three rules (contracts/plate-configuration.md,
// "Checks", step 5), with the footprint and its centre exactly as "Coordinates" defines them, so
// that a plate the wizard shows green is one the slice service accepts. The two checks are kept
// in agreement by the shared plates of contracts/examples/placement/. The margin and the height
// are judged on each instance's footprint, the spacing on its shadow ("The spacing rule:
// shadows"; shadow.js).
import { EPS_MM, MARGIN_MM, SPACING_MM, SPACING_RAFT_MM, SPACING_SUPPORTS_MM } from './constants.js';
import { bounds, convexHull2d, cosSin, distance, simplified, turnedOutline } from './outline.js';
import { shadowDistance, shadowOf } from './shadow.js';
import { instanceMatrix } from './turn.js';

export const CODES = {
  off_plate: 'slice.placement_off_plate',
  too_tall: 'slice.placement_too_tall',
  too_close: 'slice.placement_too_close',
};

// Supports are on when the plate's changes set enable_support to "1", or, with no change, when
// the process profile's value (`profileValue`) is "1".
export function supportsOn(plateConfiguration, profileValue) {
  const overrides = plateConfiguration.overrides || {};
  const value = 'enable_support' in overrides ? overrides.enable_support : profileValue;
  return value === '1';
}

// The plate the rules are judged on: the printable area's corners `min` and `max` and its
// `height`, from the printer's profile (less what a raft lifts the instances), with the margin
// and the spacing the supports or a raft ask for. `keep_clear`, only for a printer that has one,
// holds the corners of the area of the plate the printer keeps clear. `by_part` ({ref: {supports,
// lift}}) names the parts with settings of their own: whether each has supports, and how many
// millimetres its raft lifts it (0 without one); `lift` is then what the plate's own raft lifts
// the others, already off `height`.
export const spacingOf = (supports, raft) => (supports ? SPACING_SUPPORTS_MM : raft ? SPACING_RAFT_MM : SPACING_MM);
export function plateOf({ min, max, height, keep_clear }, supports, raft = false, by_part = null, lift = 0) {
  const plate = { min, max, height, margin: MARGIN_MM, spacing: spacingOf(supports, raft), supports, raft };
  if (by_part) {
    plate.by_part = Object.fromEntries(Object.entries(by_part).map(([ref, own]) => [ref, {
      spacing: spacingOf(own.supports, own.lift > 0),
      // to a millionth, so that the sums of a lift are not a hair off the plate's own figure
      height: Math.round((height + lift - own.lift) * 1e6) / 1e6, raft: own.lift > 0,
    }]));
  }
  return keep_clear ? { ...plate, keep_clear: convexHull2d(keep_clear) } : plate;
}

// What the plate allows the instances of the part `ref`: {spacing, height, raft}, the part's own where
// it has settings of its own. Between two instances the larger spacing holds.
const allowed = (plate, ref) => (plate.by_part && Object.hasOwn(plate.by_part, ref) ? plate.by_part[ref] : plate);
// The largest spacing any instance of the plate configuration asks for.
export const widestSpacing = (plateConfiguration, plate) => (plate.by_part && plateConfiguration.instances.length
  ? Math.max(...plateConfiguration.instances.map((i) => allowed(plate, i.ref).spacing)) : plate.spacing);

// Whether the footprint `fp` (turnedFootprint) with its centre at (x, y) stays the margin, and
// `more` millimetres beyond it, from the area the printer keeps clear.
export function clearOfCorner(fp, x, y, plate, more = -EPS_MM) {
  if (!plate.keep_clear) return true;
  const away = plate.margin + more;
  const [cx0, cy0, cx1, cy1] = bounds(plate.keep_clear);
  const [bx0, by0, bx1, by1] = fp.bounds;
  if (bx0 + x - cx1 >= away || by0 + y - cy1 >= away || cx0 - bx1 - x >= away || cy0 - by1 - y >= away) return true;
  return distance(fp.hull.map(([px, py]) => [px + x, py + y]), plate.keep_clear) >= away;
}

// `<name> #<n>`, the part's name reduced as the slice service reduces it: each character (each
// code point, so an emoji is one, not its two UTF-16 halves) outside A-Z, a-z, 0-9, _ and -
// becomes _, then the first 40 are kept.
export function instanceLabels(plateConfiguration) {
  const counts = new Map();
  return plateConfiguration.instances.map((instance) => {
    const clean = plateConfiguration.parts[instance.ref].name.replace(/[^A-Za-z0-9_-]/gu, '_').slice(0, 40) || 'part';
    const n = (counts.get(clean) || 0) + 1;
    counts.set(clean, n);
    return `${clean} #${n}`;
  });
}

// The footprint of the part whose hull corners are `points`, turned by the matrix `m`: the
// convex hull of the turned corners seen from above, about the centre of their bounding box in x
// and y; `minZ` its lowest point and `height` its height.
export function footprint(points, m) {
  const n = points.length / 3;
  const flat = new Array(n);
  let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = -Infinity, y1 = -Infinity, z1 = -Infinity;
  for (let i = 0; i < n; i++) {
    const px = points[i * 3], py = points[i * 3 + 1], pz = points[i * 3 + 2];
    const x = m[0][0] * px + m[0][1] * py + m[0][2] * pz;
    const y = m[1][0] * px + m[1][1] * py + m[1][2] * pz;
    const z = m[2][0] * px + m[2][1] * py + m[2][2] * pz;
    flat[i] = [x, y];
    if (x < x0) x0 = x; if (x > x1) x1 = x;
    if (y < y0) y0 = y; if (y > y1) y1 = y;
    if (z < z0) z0 = z; if (z > z1) z1 = z;
  }
  const centre = [(x0 + x1) / 2, (y0 + y1) / 2];
  const hull = convexHull2d(flat).map(([x, y]) => [x - centre[0], y - centre[1]]);
  return { hull, centre, minZ: z0, height: z1 - z0 };
}

// An instance's footprint as it lies and as it is turned, about its centre: `hull`, `coarse`
// (at most 32 corners, holding `hull`), `height` and `bounds`. Footprints are worked out once
// for each part and turn. The cache is keyed by the part's hull corners themselves, never by
// the plate configuration's part key, which means nothing beyond one plate configuration: a
// part key that comes to point at another part (read again in other units, or a key used
// again) finds no footprint of the part it pointed at before, and a part forgotten takes its
// footprints with it.
export function turnedFootprint(instance, pointsByPart, cache = new WeakMap()) {
  const points = pointsByPart[instance.ref];
  let byTurn = cache.get(points);
  if (!byTurn) {
    byTurn = new Map();
    cache.set(points, byTurn);
  }
  const turn = instance.rotation ? `r${instance.rotation.join(',')}` : `o${instance.orientation}`;
  const key = `${turn}|${instance.angle}`;
  let fp = byTurn.get(key);
  if (!fp) {
    const m = instanceMatrix(instance);
    const base = footprint(points, m);
    const hull = turnedOutline(base.hull, instance.angle);
    fp = { hull, coarse: simplified(hull), height: base.height, bounds: bounds(hull), turn, matrix: m, centre: base.centre };
    byTurn.set(key, fp);
  }
  return fp;
}

// The points of each part of `parts` ({ref: {points, positions}}): its hull's corners alone,
// what the footprints are made from.
export const pointsOf = (parts) => Object.fromEntries(Object.entries(parts).map(([ref, part]) => [ref, part.points]));

// Each instance's outline on the plate, turned by its angle and moved to its place, with its
// height.
export function placedOutlines(plateConfiguration, pointsByPart, cache = new WeakMap()) {
  return plateConfiguration.instances.map((instance) => {
    const fp = turnedFootprint(instance, pointsByPart, cache);
    const move = ([x, y]) => [x + instance.x, y + instance.y];
    const [bx0, by0, bx1, by1] = fp.bounds;
    return {
      hull: fp.hull.map(move), coarse: fp.coarse.map(move), height: fp.height,
      bounds: [bx0 + instance.x, by0 + instance.y, bx1 + instance.x, by1 + instance.y],
    };
  });
}

// The plate's problems, in the slice service's order: every instance across the margin, then
// every instance too tall, then every pair too close (i < j). Each is {rule, instances} with
// its amounts in millimetres: for off_plate the `edges` crossed, `reach`, how far past the margin
// inside each of them, by the edge's name, and the footprint's `size` (x, y) (no edge: it is only
// too near the area the printer keeps clear); for too_tall its `height` and the `limit` for it, with
// `raft` whether a raft is off that; for too_close the `distance` and the `need`ed one. An empty
// list passes.
// `parts` gives each part key its hull's corners (`points`), from which the footprints are
// made, and its triangles (`positions`), from which the shadows are: the margin and the height
// are judged on the footprint, the spacing between shadows (shadow.js).
export function checkPlate(plateConfiguration, parts, plate, cache = new WeakMap()) {
  const pointsByPart = pointsOf(parts);
  const placed = placedOutlines(plateConfiguration, pointsByPart, cache);
  const lo = [plate.min[0] + plate.margin - EPS_MM, plate.min[1] + plate.margin - EPS_MM];
  const hi = [plate.max[0] - plate.margin + EPS_MM, plate.max[1] - plate.margin + EPS_MM];
  const problems = [];
  placed.forEach((p, i) => {
    const [x0, y0, x1, y1] = p.bounds;
    const reach = {};
    if (x0 < lo[0]) reach.left = plate.min[0] + plate.margin - x0;
    if (x1 > hi[0]) reach.right = x1 - (plate.max[0] - plate.margin);
    if (y0 < lo[1]) reach.front = plate.min[1] + plate.margin - y0;
    if (y1 > hi[1]) reach.back = y1 - (plate.max[1] - plate.margin);
    const edges = Object.keys(reach);
    const instance = plateConfiguration.instances[i];
    const clear = clearOfCorner(turnedFootprint(instance, pointsByPart, cache), instance.x, instance.y, plate);
    if (edges.length || !clear) problems.push({ rule: 'off_plate', instances: [i], edges, reach, size: [x1 - x0, y1 - y0] });
  });
  placed.forEach((p, i) => {
    const { height: limit, raft } = allowed(plate, plateConfiguration.instances[i].ref);
    if (p.height > limit + EPS_MM) problems.push({ rule: 'too_tall', instances: [i], height: p.height, limit, raft });
  });
  const spacings = plateConfiguration.instances.map((i) => allowed(plate, i.ref).spacing);
  const widest = widestSpacing(plateConfiguration, plate);
  // Each instance's shadow, worked out when a pair first needs it.
  const shadows = new Array(placed.length);
  const shadowAt = (i) => {
    if (!shadows[i]) {
      const instance = plateConfiguration.instances[i];
      const fp = turnedFootprint(instance, pointsByPart, cache);
      shadows[i] = shadowOf(parts[instance.ref].positions, fp.turn, fp.matrix, fp.centre, instance.angle, widest, cache);
    }
    return shadows[i];
  };
  // Sorted by their left edge, so that each instance is compared only with those that start
  // within the widest spacing of its right edge.
  const order = placed.map((_, i) => i).sort((a, b) => placed[a].bounds[0] - placed[b].bounds[0]);
  const pairs = [];
  for (let k = 0; k < order.length; k++) {
    const i = order[k];
    const a = placed[i];
    for (let l = k + 1; l < order.length; l++) {
      const j = order[l];
      const b = placed[j];
      if (b.bounds[0] - a.bounds[2] >= widest - EPS_MM) break;
      const spacing = Math.max(spacings[i], spacings[j]);
      const need = spacing - EPS_MM;
      if (b.bounds[0] - a.bounds[2] >= need) continue;
      if (b.bounds[1] - a.bounds[3] >= need || a.bounds[1] - b.bounds[3] >= need) continue;
      // A footprint holds its shadow, and a coarse outline its footprint: far enough apart
      // either way is far enough. Only footprints nearer than the spacing have their shadows
      // measured.
      if (distance(a.coarse, b.coarse) >= need) continue;
      if (distance(a.hull, b.hull) >= need) continue;
      const ia = plateConfiguration.instances[i], ib = plateConfiguration.instances[j];
      const d = shadowDistance(shadowAt(i), ia.x, ia.y, shadowAt(j), ib.x, ib.y, need);
      if (d < need) pairs.push({ rule: 'too_close', instances: i < j ? [i, j] : [j, i], distance: d, need: spacing });
    }
  }
  pairs.sort((p, q) => p.instances[0] - q.instances[0] || p.instances[1] - q.instances[1]);
  return problems.concat(pairs);
}

// The shared plates' form of the answer: {accepted: true}, or the first problem's code with the
// instances its report's `where` names.
export function expectedAnswer(problems, labels) {
  if (problems.length === 0) return { accepted: true };
  const [first] = problems;
  const answer = { code: CODES[first.rule], instance: labels[first.instances[0]] };
  if (first.rule === 'too_close') answer.other_instance = labels[first.instances[1]];
  return answer;
}

export { cosSin };
