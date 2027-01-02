// Arrange (wizard/README.md, "Arranging the plate"): every instance's convex outline seen from
// above, as it lies and as it is turned, grown by the spacing, placed on the plate; never turned.
// Two packers run and the better result is kept: fewer instances left beside the plate wins,
// the smaller pile breaking a tie.
//   - The shelf packer takes the instances largest first and puts each at the first free spot
//     scanning from the plate's front-left corner, then slides the group to the plate's middle.
//   - The pile packer takes them largest first and tries every free spot on a PILE_GRID_MM grid,
//     scored by how small and square the pile stays and how near the plate's middle it is,
//     refines the best at PILE_REFINE_MM, and centres the pile.
// Whether a spot is free is read from a map of the plate in squares ARRANGE_CELL_MM across, each
// marked when an outline grown by half the spacing (and a little slack) touches it. Two outlines
// whose grown shapes share no square are at least the spacing apart, so a plate Arrange makes
// always passes the placement check; it may leave up to about a millimetre more than the spacing.
// On a printer that keeps an area of its plate clear, a spot within the margin of that area is
// not free, and the finished pile moves to the plate's middle only as far as that stays so.
// Where parts have settings of their own, the spacing is the largest any part on the plate asks for.
import { ARRANGE_CELL_MM, ARRANGE_SLACK_MM, BESIDE_GAP_MM, PILE_GRID_MM, PILE_REFINE_MM } from './constants.js';
import { area as outlineArea, bounds, grown } from './outline.js';
import { checkPlate, clearOfCorner, pointsOf, turnedFootprint, widestSpacing } from './placement.js';

// The rows of the map's squares that the convex `outline` (in squares, about its centre at a
// spot on a corner of the squares) touches: [row, first column, last column], relative to the spot.
function spans(outline) {
  const [, y0, , y1] = bounds(outline);
  const out = [];
  const n = outline.length;
  for (let row = Math.floor(y0); row < Math.ceil(y1); row++) {
    const lo = Math.max(row, y0), hi = Math.min(row + 1, y1);
    let x0 = Infinity, x1 = -Infinity;
    for (let i = 0; i < n; i++) {
      const a = outline[i], b = outline[(i + 1) % n];
      if (a[1] >= lo && a[1] <= hi) { x0 = Math.min(x0, a[0]); x1 = Math.max(x1, a[0]); }
      for (const y of [lo, hi]) {
        if ((a[1] - y) * (b[1] - y) <= 0 && a[1] !== b[1]) {
          const x = a[0] + ((y - a[1]) / (b[1] - a[1])) * (b[0] - a[0]);
          x0 = Math.min(x0, x); x1 = Math.max(x1, x);
        }
      }
    }
    if (x0 <= x1) out.push([row, Math.floor(x0), Math.floor(x1)]);
  }
  return out;
}

// The plate's map: which squares are taken, with each row's running count for quick tests.
class PlateMap {
  constructor(width, depth) {
    this.w = width;
    this.h = depth;
    this.taken = new Uint8Array(width * depth);
    this.sums = new Int32Array((width + 1) * depth);
  }

  free(mask, i, j) {
    const { w, h, sums } = this;
    for (const [row, c0, c1] of mask) {
      const r = row + j;
      if (r < 0 || r >= h) continue;
      const a = Math.max(0, c0 + i), b = Math.min(w - 1, c1 + i);
      if (a > b) continue;
      if (sums[r * (w + 1) + b + 1] - sums[r * (w + 1) + a] > 0) return false;
    }
    return true;
  }

  take(mask, i, j) {
    const { w, h, taken, sums } = this;
    for (const [row, c0, c1] of mask) {
      const r = row + j;
      if (r < 0 || r >= h) continue;
      const a = Math.max(0, c0 + i), b = Math.min(w - 1, c1 + i);
      for (let c = a; c <= b; c++) taken[r * w + c] = 1;
      let s = 0;
      for (let c = 0; c < w; c++) { sums[r * (w + 1) + c] = s; s += taken[r * w + c]; }
      sums[r * (w + 1) + w] = s;
    }
  }
}

// Below, every length is in squares of the map, ARRANGE_CELL_MM across.
const K = 1 / ARRANGE_CELL_MM;
const GRID = Math.round(PILE_GRID_MM * K);
const REFINE = Math.round(PILE_REFINE_MM * K);

// The plate as it is packed: one spacing for every instance, the largest any of them asks for.
const packed = (plateConfiguration, plate) => ({ ...plate, spacing: widestSpacing(plateConfiguration, plate) });

function prepare(plateConfiguration, pointsByPart, plate) {
  const cache = new WeakMap();
  const r = (plate.spacing + ARRANGE_SLACK_MM) / 2;
  const masks = new Map();
  const items = plateConfiguration.instances.map((instance, index) => {
    const fp = turnedFootprint(instance, pointsByPart, cache);
    let mask = masks.get(fp);
    if (!mask) { mask = spans(grown(fp.coarse, r).map(([x, y]) => [x * K, y * K])); masks.set(fp, mask); }
    return { index, fp, mask, bounds: fp.bounds.map((v) => v * K), area: outlineArea(fp.hull) };
  });
  // Largest first, the plate's order breaking a tie.
  return items.sort((a, b) => b.area - a.area || a.index - b.index);
}

// The area the outlines' bounds may use: the printable area less the margin, `w` by `h`
// squares. A spot (i, j) puts an outline's centre at (x0 + i, y0 + j) squares.
function frame(plate) {
  const x0 = plate.min[0] + plate.margin, y0 = plate.min[1] + plate.margin;
  const x1 = plate.max[0] - plate.margin, y1 = plate.max[1] - plate.margin;
  const width = (x1 - x0) * K, depth = (y1 - y0) * K;
  return { x0, y0, width, depth, w: Math.ceil(width), h: Math.ceil(depth), plate };
}

// Whether the item's outline at the spot (i, j) is free of every other one and clear of the area
// the printer keeps clear.
const freeAt = (map, item, i, j, f) => map.free(item.mask, i, j)
  && clearOfCorner(item.fp, f.x0 + i / K, f.y0 + j / K, f.plate, ARRANGE_SLACK_MM);

// The spots of a scan from `start` to `last`, PILE_GRID_MM apart; on a printer that keeps an
// area clear `last` is one of them, since a large part's only clear spots lie against the edge
// away from that area.
function steps(start, last, f) {
  const out = [];
  for (let v = start; v <= last; v += GRID) out.push(v);
  if (f.plate.keep_clear && out.length && out[out.length - 1] < last) out.push(last);
  return out;
}

// The spots at which the item's outline stays inside the frame.
function range(item, f) {
  const [bx0, by0, bx1, by1] = item.bounds;
  return { i0: Math.ceil(-bx0), i1: Math.floor(f.width - bx1), j0: Math.ceil(-by0), j1: Math.floor(f.depth - by1) };
}

function boxOf(item, i, j) {
  const [bx0, by0, bx1, by1] = item.bounds;
  return [bx0 + i, by0 + j, bx1 + i, by1 + j];
}

const union = (a, b) => (a ? [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])] : b);

function shelf(items, f) {
  const map = new PlateMap(f.w, f.h);
  const spots = new Map();
  let pile = null;
  for (const item of items) {
    const { i0, i1, j0, j1 } = range(item, f);
    let found = null;
    const across = steps(i0, i1, f);
    for (const j of steps(j0, j1, f)) {
      const i = across.find((v) => freeAt(map, item, v, j, f));
      if (i !== undefined) { found = [i, j]; break; }
    }
    if (!found) continue;
    // Slide it towards the front-left corner a square at a time while the spot stays free.
    let [i, j] = found;
    for (let moved = true; moved;) {
      moved = false;
      while (j - 1 >= j0 && freeAt(map, item, i, j - 1, f)) { j -= 1; moved = true; }
      while (i - 1 >= i0 && freeAt(map, item, i - 1, j, f)) { i -= 1; moved = true; }
    }
    map.take(item.mask, i, j);
    spots.set(item.index, [i, j]);
    pile = union(pile, boxOf(item, i, j));
  }
  return { spots, pile };
}

function pileScore(box, f) {
  const w = box[2] - box[0], h = box[3] - box[1];
  const dx = (box[0] + box[2]) / 2 - f.width / 2, dy = (box[1] + box[3]) / 2 - f.depth / 2;
  return w * h + 0.5 * (w - h) * (w - h) + 0.25 * (dx * dx + dy * dy);
}

function pileOf(items, f) {
  const map = new PlateMap(f.w, f.h);
  const spots = new Map();
  let pile = null;
  const midI = Math.round(f.width / 2), midJ = Math.round(f.depth / 2);
  for (const item of items) {
    const { i0, i1, j0, j1 } = range(item, f);
    if (i0 > i1 || j0 > j1) continue;
    let best = null;
    const consider = (i, j) => {
      if (i < i0 || i > i1 || j < j0 || j > j1 || !freeAt(map, item, i, j, f)) return;
      const s = pileScore(union(pile, boxOf(item, i, j)), f);
      if (!best || s < best[2]) best = [i, j, s];
    };
    const scan = (a0, a1, b0, b1) => {
      const across = steps(Math.ceil(a0 / GRID) * GRID, a1, f);
      for (const j of steps(Math.ceil(b0 / GRID) * GRID, b1, f)) for (const i of across) consider(i, j);
    };
    if (!pile) {
      consider(Math.min(i1, Math.max(i0, midI)), Math.min(j1, Math.max(j0, midJ)));
      // (only the area a printer keeps clear can take the middle from the first one)
      if (!best) scan(i0, i1, j0, j1);
    } else {
      // Every grid spot near the pile first; the whole plate only when none of those is free.
      const [bx0, by0, bx1, by1] = item.bounds;
      const window = [pile[0] - bx1 - GRID, pile[1] - by1 - GRID, pile[2] - bx0 + GRID, pile[3] - by0 + GRID];
      scan(Math.max(i0, window[0]), Math.min(i1, window[2]), Math.max(j0, window[1]), Math.min(j1, window[3]));
      if (!best) scan(i0, i1, j0, j1);
    }
    if (!best) continue;
    const [bi, bj] = best;
    for (let dj = -(GRID - REFINE); dj <= GRID - REFINE; dj += REFINE) {
      for (let di = -(GRID - REFINE); di <= GRID - REFINE; di += REFINE) consider(bi + di, bj + dj);
    }
    const [i, j] = best;
    map.take(item.mask, i, j);
    spots.set(item.index, [i, j]);
    pile = union(pile, boxOf(item, i, j));
  }
  return { spots, pile };
}

// ---- One instance, the others where they stand (the Layout step: a lay-down that no longer
// fits, a part that joins a plate already laid out).

// The turns the wizard tries on an instance it has just laid down itself and that is then too
// long for the plate: a quarter, an eighth, three eighths of a turn, the first that fits
// (wizard/README.md, "Arrange").
export const FIT_TURNS = [90, 45, 135];

const turned = (instance, add) => ({ ...instance, angle: (((instance.angle + add) % 360) + 360) % 360 });

// Whether the instance's footprint, as it is turned, fits inside the printable area less the
// margin at some place: its width and depth no larger than the frame's, and, against one of the
// frame's corners, clear of the area the printer keeps clear. (That area reaches into a corner of
// the plate, so a footprint that clears it anywhere clears it against the corner farthest off.)
function fitsFrame(instance, pointsByPart, plate, cache) {
  const fp = turnedFootprint(instance, pointsByPart, cache);
  const [x0, y0, x1, y1] = fp.bounds;
  const f = frame(plate);
  if (x1 - x0 > f.width / K + 1e-9 || y1 - y0 > f.depth / K + 1e-9) return false;
  return [f.x0 - x0, f.x0 + f.width / K - x1].some((x) => [f.y0 - y0, f.y0 + f.depth / K - y1]
    .some((y) => clearOfCorner(fp, x, y, plate)));
}

// {fits: true, angle} with the instance's own angle when it fits the plate as it is turned, or
// the angle of the first of FIT_TURNS that makes it fit; {fits: false, angle} with its own
// angle when none does.
export function turnToFit(instance, pointsByPart, plate, cache = new WeakMap()) {
  if (fitsFrame(instance, pointsByPart, plate, cache)) return { fits: true, angle: instance.angle };
  for (const add of FIT_TURNS) {
    const t = turned(instance, add);
    if (fitsFrame(t, pointsByPart, plate, cache)) return { fits: true, angle: t.angle };
  }
  return { fits: false, angle: instance.angle };
}

// The map of the plate with every instance but `skip` marked where it stands, as Arrange marks
// them: grown by half the spacing and the slack, so that a spot free on it is at least the
// spacing from each of them.
function standingMap(plateConfiguration, pointsByPart, plate, skip, cache) {
  const f = frame(plate);
  const map = new PlateMap(f.w, f.h);
  const r = (plate.spacing + ARRANGE_SLACK_MM) / 2;
  plateConfiguration.instances.forEach((instance, index) => {
    if (index === skip) return;
    const fp = turnedFootprint(instance, pointsByPart, cache);
    const absolute = grown(fp.coarse, r).map(([x, y]) => [(x + instance.x - f.x0) * K, (y + instance.y - f.y0) * K]);
    map.take(spans(absolute), 0, 0);
  });
  return { f, map };
}

// The free spot nearest `target` ([x, y], the centre of the footprint in millimetres) for
// instance `index`, every other instance standing where it is: {x, y}, or null when none is
// free. Spots are tried on a PILE_GRID_MM grid nearest first, then refined a square at a time
// towards the target.
export function placeNear(plateConfiguration, pointsByPart, given, index, target, cache = new WeakMap()) {
  const plate = packed(plateConfiguration, given);
  const { f, map } = standingMap(plateConfiguration, pointsByPart, plate, index, cache);
  const instance = plateConfiguration.instances[index];
  const fp = turnedFootprint(instance, pointsByPart, cache);
  const mask = spans(grown(fp.coarse, (plate.spacing + ARRANGE_SLACK_MM) / 2).map(([x, y]) => [x * K, y * K]));
  const item = { fp, mask, bounds: fp.bounds.map((v) => v * K) };
  const { i0, i1, j0, j1 } = range(item, f);
  if (i0 > i1 || j0 > j1) return null;
  const ti = (target[0] - f.x0) * K, tj = (target[1] - f.y0) * K;
  const near = (i, j) => (i - ti) * (i - ti) + (j - tj) * (j - tj);
  const clampI = (i) => Math.min(i1, Math.max(i0, i));
  const clampJ = (j) => Math.min(j1, Math.max(j0, j));
  const spots = [[clampI(Math.round(ti)), clampJ(Math.round(tj))]];
  const across = steps(Math.ceil(i0 / GRID) * GRID, i1, f);
  for (const j of steps(Math.ceil(j0 / GRID) * GRID, j1, f)) for (const i of across) spots.push([i, j]);
  spots.sort((a, b) => near(a[0], a[1]) - near(b[0], b[1]));
  const found = spots.find(([i, j]) => freeAt(map, item, i, j, f));
  if (!found) return null;
  let best = found;
  for (let dj = -GRID; dj <= GRID; dj++) {
    for (let di = -GRID; di <= GRID; di++) {
      const i = found[0] + di, j = found[1] + dj;
      if (i < i0 || i > i1 || j < j0 || j > j1) continue;
      if (near(i, j) < near(best[0], best[1]) && freeAt(map, item, i, j, f)) best = [i, j];
    }
  }
  return { x: round3(f.x0 + best[0] / K), y: round3(f.y0 + best[1] / K) };
}

// Where an instance waits beside the plate: to its right, clear of it, under every instance
// already waiting there, at least the spacing from each.
function besideSpot(plateConfiguration, pointsByPart, plate, index, instance, cache) {
  let y = plate.min[1];
  plateConfiguration.instances.forEach((other, k) => {
    if (k === index) return;
    const [bx0, , , by1] = turnedFootprint(other, pointsByPart, cache).bounds;
    if (other.x + bx0 > plate.max[0]) y = Math.max(y, other.y + by1 + plate.spacing + ARRANGE_SLACK_MM);
  });
  const [bx0, by0] = turnedFootprint(instance, pointsByPart, cache).bounds;
  return { x: round3(plate.max[0] + BESIDE_GAP_MM - bx0), y: round3(y - by0) };
}

// After instance `index` was laid down another way: {how, instance}, its new place and angle.
//   'fits'    it breaks no rule of the margin or the spacing where it stands: unchanged
//   'moved'   it was moved to the nearest free spot
//   'turned'  it was moved to the nearest free spot, turned by one of FIT_TURNS to fit there
//   'beside'  no spot is free: it waits beside the plate, turned to fit the plate first when it
//             is too long for it as it lay, so that Arrange can place it
// Every other instance stays where it is: laying down never moves another instance. Whether it
// fits is the placement check's answer, the spacing between shadows; a spot found for it is
// found as Arrange finds one, on footprints. `parts` is as checkPlate takes it.
export function settleInstance(plateConfiguration, parts, plate, index, cache = new WeakMap()) {
  const pointsByPart = pointsOf(parts);
  const instance = plateConfiguration.instances[index];
  const placing = checkPlate(plateConfiguration, parts, plate, cache)
    .filter((p) => p.rule !== 'too_tall' && p.instances.includes(index));
  if (placing.length === 0) return { how: 'fits', instance: { ...instance } };
  for (const add of [0, ...FIT_TURNS]) {
    const t = turned(instance, add);
    const pc = { ...plateConfiguration, instances: plateConfiguration.instances.map((o, k) => (k === index ? t : o)) };
    const spot = placeNear(pc, pointsByPart, plate, index, [instance.x, instance.y], cache);
    if (spot) return { how: add ? 'turned' : 'moved', instance: { ...t, ...spot } };
  }
  const fit = turnToFit(instance, pointsByPart, plate, cache);
  const waiting = { ...instance, angle: fit.angle };
  return { how: 'beside', instance: { ...waiting, ...besideSpot(plateConfiguration, pointsByPart, packed(plateConfiguration, plate), index, waiting, cache) } };
}

const pileArea = (pile) => (pile ? ((pile[2] - pile[0]) * (pile[3] - pile[1])) / (K * K) : 0);
const round3 = (v) => Math.round(v * 1000) / 1000;

// How far the whole pile moves, in millimetres, to stand about the plate's middle. Where that
// would bring an instance near the area the printer keeps clear: the move, of those that take
// each way a whole number of CENTRING_PARTS of it, that leaves the pile nearest the middle with
// every instance clear. No move at all is one of them, and each instance's spot is clear.
const CENTRING_PARTS = 16;
function centring({ spots, pile }, items, f) {
  const whole = [(f.width - pile[0] - pile[2]) / (2 * K), (f.depth - pile[1] - pile[3]) / (2 * K)];
  const on = items.filter((item) => spots.has(item.index));
  const clear = ([dx, dy]) => on.every((item) => {
    const [i, j] = spots.get(item.index);
    return clearOfCorner(item.fp, f.x0 + i / K + dx, f.y0 + j / K + dy, f.plate, ARRANGE_SLACK_MM / 2);
  });
  if (clear(whole)) return whole;
  const moves = [];
  for (let a = 0; a <= CENTRING_PARTS; a++) {
    for (let b = 0; b <= CENTRING_PARTS; b++) {
      moves.push([(whole[0] * a) / CENTRING_PARTS, (whole[1] * b) / CENTRING_PARTS]);
    }
  }
  const short = ([dx, dy]) => (whole[0] - dx) ** 2 + (whole[1] - dy) ** 2;
  return moves.sort((p, q) => short(p) - short(q)).find(clear);
}

// The plate configuration with every instance's `x` and `y` set by Arrange, nothing else of it
// changed. `placed[i]` says whether instance i is on the plate; one that is not waits beside
// the plate, to its right. `packer` names the packer whose result was kept, `tried` both.
export function arrangePlate(plateConfiguration, pointsByPart, given) {
  const plate = packed(plateConfiguration, given);
  const items = prepare(plateConfiguration, pointsByPart, plate);
  const f = frame(plate);
  const results = [['shelf', shelf(items, f)], ['pile', pileOf(items, f)]].map(([packer, r]) => ({
    packer, ...r, placed: r.spots.size, area: pileArea(r.pile),
  }));
  const [kept] = results.slice().sort((a, b) => b.placed - a.placed || a.area - b.area);
  const [dx, dy] = kept.pile ? centring(kept, items, f) : [0, 0];
  const instances = plateConfiguration.instances.map((instance) => ({ ...instance }));
  const placed = instances.map(() => false);
  let besideY = plate.min[1];
  for (const item of items.slice().sort((a, b) => a.index - b.index)) {
    const spot = kept.spots.get(item.index);
    const instance = instances[item.index];
    if (spot) {
      instance.x = round3(f.x0 + spot[0] / K + dx);
      instance.y = round3(f.y0 + spot[1] / K + dy);
      placed[item.index] = true;
    } else {
      const [bx0, by0, , by1] = item.fp.bounds;
      instance.x = round3(plate.max[0] + BESIDE_GAP_MM - bx0);
      instance.y = round3(besideY - by0);
      besideY += by1 - by0 + plate.spacing;
    }
  }
  return {
    plateConfiguration: { ...plateConfiguration, instances }, placed, packer: kept.packer,
    tried: results.map(({ packer, placed: count, area }) => ({ packer, placed: count, area })),
  };
}
