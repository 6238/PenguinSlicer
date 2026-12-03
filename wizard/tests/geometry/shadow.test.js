// The spacing rule on shadows (contracts/plate-configuration.md, "The spacing rule: shadows"):
// two instances are too close when the least distance between their shadows, the union of their
// triangles seen from above, is under the spacing. Parts nested by hand pass; the message names
// the pair and the distance between shadows.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { arrangePlate } from '../../src/geometry/arrange.js';
import { distance } from '../../src/geometry/outline.js';
import { checkPlate, expectedAnswer, footprint, instanceLabels, placedOutlines, plateOf, pointsOf } from '../../src/geometry/placement.js';
import { instanceMatrix } from '../../src/geometry/turn.js';
import { geometryOf, readRealPart } from './helpers.js';
import { box, lPrism, meshOf, moved, union } from './shapes.js';

const H2S = { min: [0, 0], max: [340, 320], height: 340 };

const corner = lPrism(60, 60, 10, 10);
// A T seen from the side: a 10 by 10 stem 20 tall under a 30 by 10 slab 5 thick, overhanging the
// stem by 10 mm on each side along x. Two boxes that touch: not one closed surface.
const table = union(box(10, 10, 20), moved(box(30, 10, 5), [-10, 0, 20]));

const one = (ref, x, y, extra = {}) => ({ ref, orientation: '+z', angle: 0, x, y, ...extra });

// ---- the exact definition, worked out the slow way: every pair of triangles

function placedTriangles(mesh, instance) {
  const m = instanceMatrix(instance);
  const { centre } = footprint(geometryOf(mesh).points, m);
  const t = (instance.angle * Math.PI) / 180;
  const c = Math.cos(t), s = Math.sin(t);
  const p = mesh.positions;
  const out = [];
  for (let i = 0; i < p.length; i += 9) {
    const tri = [];
    for (let v = 0; v < 3; v++) {
      const [x, y, z] = [p[i + v * 3], p[i + v * 3 + 1], p[i + v * 3 + 2]];
      const lx = m[0][0] * x + m[0][1] * y + m[0][2] * z - centre[0];
      const ly = m[1][0] * x + m[1][1] * y + m[1][2] * z - centre[1];
      tri.push([c * lx - s * ly + instance.x, s * lx + c * ly + instance.y]);
    }
    out.push(tri);
  }
  return out;
}

const orient = (a, b, p) => (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]);

function pointSegment(p, a, b) {
  const ex = b[0] - a[0], ey = b[1] - a[1];
  const len2 = ex * ex + ey * ey;
  const t = len2 > 0 ? Math.max(0, Math.min(1, ((p[0] - a[0]) * ex + (p[1] - a[1]) * ey) / len2)) : 0;
  return Math.hypot(a[0] + t * ex - p[0], a[1] + t * ey - p[1]);
}

function inside(p, [a, b, c]) {
  const w = orient(a, b, c);
  if (w === 0) return false;
  const k = Math.sign(w);
  return k * orient(a, b, p) >= 0 && k * orient(b, c, p) >= 0 && k * orient(c, a, p) >= 0;
}

function figureDistance(P, Q) {
  if (P.some((p) => inside(p, Q)) || Q.some((q) => inside(q, P))) return 0;
  let best = Infinity;
  for (let i = 0; i < 3; i++) {
    const a = P[i], b = P[(i + 1) % 3];
    for (let j = 0; j < 3; j++) {
      const c = Q[j], d = Q[(j + 1) % 3];
      const d1 = orient(c, d, a), d2 = orient(c, d, b), d3 = orient(a, b, c), d4 = orient(a, b, d);
      if (d1 * d2 < 0 && d3 * d4 < 0) return 0;
      best = Math.min(best, pointSegment(a, c, d), pointSegment(b, c, d), pointSegment(c, a, b), pointSegment(d, a, b));
    }
  }
  return best;
}

function exactDistance(meshA, a, meshB, b) {
  const P = placedTriangles(meshA, a), Q = placedTriangles(meshB, b);
  let best = Infinity;
  for (const p of P) for (const q of Q) best = Math.min(best, figureDistance(p, q));
  return best;
}

// ---- the owner's case: a row of L's nested into one another

test('a row of L-shaped parts nested into one another, each more than the spacing from the next, passes', () => {
  // Each corner moved 15.01 mm along both x and y from the last: its outer corner in the last
  // one's hollow, 5.01 mm from it, the footprints overlapping.
  const parts = { corner: geometryOf(corner) };
  const instances = Array.from({ length: 6 }, (_, k) => one('corner', 60 + 15.01 * k, 60 + 15.01 * k));
  const pc = { parts: { corner: { name: 'Corner' } }, instances };
  const placed = placedOutlines(pc, pointsOf(parts));
  assert.equal(distance(placed[0].hull, placed[1].hull), 0, 'the footprints overlap');
  assert.deepEqual(checkPlate(pc, parts, plateOf(H2S, false)), []);
});

test('in a nested row, a pair under the spacing is named, with the distance between their shadows', () => {
  const parts = { corner: geometryOf(corner) };
  const instances = Array.from({ length: 6 }, (_, k) => one('corner', 60 + 15.01 * k, 60 + 15.01 * k));
  // the fourth moved 0.02 mm back along both axes: 4.99 mm from the third, 5.03 from the fifth
  instances[3] = one('corner', 60 + 15.01 * 3 - 0.02, 60 + 15.01 * 3 - 0.02);
  const pc = { parts: { corner: { name: 'Corner' } }, instances };
  const problems = checkPlate(pc, parts, plateOf(H2S, false));
  assert.deepEqual(problems.map((p) => [p.rule, p.instances]), [['too_close', [2, 3]]]);
  assert.ok(Math.abs(problems[0].distance - 4.99) < 1e-9, `${problems[0].distance}`);
  assert.deepEqual(expectedAnswer(problems, instanceLabels(pc)), {
    code: 'slice.placement_too_close', instance: 'Corner #3', other_instance: 'Corner #4',
  });
});

test('with supports on, nested parts need 12 mm between shadows', () => {
  const parts = { corner: geometryOf(corner) };
  const pair = (gap) => ({
    parts: { corner: { name: 'Corner' } },
    instances: [one('corner', 100, 100), one('corner', 100 + 10 + gap, 100 + 10 + gap)],
  });
  assert.deepEqual(checkPlate(pair(12.01), parts, plateOf(H2S, true)), []);
  const problems = checkPlate(pair(11.99), parts, plateOf(H2S, true));
  assert.deepEqual(problems.map((p) => p.rule), ['too_close']);
  assert.ok(Math.abs(problems[0].distance - 11.99) < 1e-9);
});

// ---- one shadow inside another, with no edge near an edge

test('a part standing on the middle of a larger one is too close at 0, whichever comes first', () => {
  const parts = { big: geometryOf(box(100, 100, 5)), small: geometryOf(box(10, 10, 30)) };
  const names = { big: { name: 'Big' }, small: { name: 'Small' } };
  for (const instances of [[one('big', 150, 150), one('small', 150, 150)], [one('small', 150, 150), one('big', 150, 150)]]) {
    const problems = checkPlate({ parts: names, instances }, parts, plateOf(H2S, false));
    assert.deepEqual(problems.map((p) => [p.rule, p.instances, p.distance]), [['too_close', [0, 1], 0]]);
  }
});

test('a part in the hole of a frame passes when it clears the hole by the spacing, and is too close in the frame\'s solid', () => {
  // A frame 80 by 80 round a hole 60 by 60 (four boxes), a 20 by 20 block in it.
  const frame = union(box(80, 10, 10), moved(box(80, 10, 10), [0, 70, 0]), moved(box(10, 60, 10), [0, 10, 0]), moved(box(10, 60, 10), [70, 10, 0]));
  const parts = { frame: geometryOf(frame), block: geometryOf(box(20, 20, 10)) };
  const names = { frame: { name: 'Frame' }, block: { name: 'Block' } };
  const at = (x) => checkPlate({ parts: names, instances: [one('frame', 150, 150), one('block', x, 150)] }, parts, plateOf(H2S, false));
  // the hole runs from x 120 to 180: the block's left edge 5.01 mm inside it
  assert.deepEqual(at(120 + 5.01 + 10), []);
  const near = at(120 + 4.99 + 10);
  assert.ok(Math.abs(near[0].distance - 4.99) < 1e-9);
  // wholly within the frame's left side, no edge meeting an edge: 0
  const solid = checkPlate({
    parts: { frame: names.frame, pin: { name: 'Pin' } },
    instances: [one('frame', 150, 150), one('pin', 115, 150)],
  }, { frame: parts.frame, pin: geometryOf(box(4, 4, 30)) }, plateOf(H2S, false));
  assert.deepEqual(solid.map((p) => p.distance), [0]);
});

// ---- the whole part, at every height

test('an overhang counts as far as it reaches, though its first layer is far apart', () => {
  // Two tables side by side along x: stems 25.01 mm apart, slabs 5.01 mm apart, then 4.99.
  const parts = { table: geometryOf(table) };
  const names = { table: { name: 'Table' } };
  const pair = (gap) => checkPlate({ parts: names, instances: [one('table', 100, 100), one('table', 100 + 30 + gap, 100)] }, parts, plateOf(H2S, false));
  assert.deepEqual(pair(5.01), []);
  const problems = pair(4.99);
  assert.deepEqual(problems.map((p) => p.rule), ['too_close']);
  assert.ok(Math.abs(problems[0].distance - 4.99) < 1e-9);
});

// ---- a part that is not one closed surface

test('a part not closed counts every triangle, a fin seen edge on as the line it makes', () => {
  // A 10 mm cube with a fin: one triangle standing straight up along y = 5, reaching 10 mm
  // beyond the cube's right side. Seen from above the fin is a line.
  const fin = union(box(10, 10, 10), meshOf([[[10, 5, 0], [20, 5, 0], [10, 5, 10]]]));
  const parts = { fin: geometryOf(fin) };
  const names = { fin: { name: 'Fin' } };
  // the second turned half round, fin to fin along y = 5 of each: the fins' tips `gap` apart
  const pair = (gap) => checkPlate({
    parts: names, instances: [one('fin', 100, 100), one('fin', 100 + 20 + gap, 100, { angle: 180 })],
  }, parts, plateOf(H2S, false));
  assert.deepEqual(pair(5.01), []);
  const problems = pair(4.99);
  assert.ok(Math.abs(problems[0].distance - 4.99) < 1e-9, `${problems[0]?.distance}`);
  // An open box (no lid): its shadow is still the whole square.
  const open = meshOf(Array.from({ length: box(20, 20, 10).positions.length / 9 }, (_, t) => {
    const p = box(20, 20, 10).positions;
    return [0, 1, 2].map((v) => [p[t * 9 + v * 3], p[t * 9 + v * 3 + 1], p[t * 9 + v * 3 + 2]]);
  }).filter((tri) => !tri.every(([, , z]) => z === 10)));
  const lid = checkPlate({
    parts: { open: { name: 'Open' }, pin: { name: 'Pin' } },
    instances: [one('open', 150, 150), one('pin', 150, 150)],
  }, { open: geometryOf(open), pin: geometryOf(box(2, 2, 2)) }, plateOf(H2S, false));
  assert.deepEqual(lid.map((p) => p.distance), [0]);
});

// ---- the definition, everywhere

// A fixed sequence of numbers in [0, 1), the same on every run.
function numbers(seed) {
  let s = seed >>> 0;
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 2 ** 32;
  };
}

test('the distance named is the exact least distance between the shadows, for parts closed and not, laid every way, at any angle', () => {
  const next = numbers(6238);
  const meshes = { corner, table, block: box(30, 12, 8) };
  const parts = Object.fromEntries(Object.entries(meshes).map(([k, m]) => [k, geometryOf(m)]));
  const names = Object.fromEntries(Object.keys(meshes).map((k) => [k, { name: k }]));
  const refs = Object.keys(meshes);
  const lies = [{ orientation: '+z' }, { orientation: '-z' }, { orientation: '+x' }, { orientation: '-y' }, { rotation: [0.9, 0.3, -0.2, 0.25] }];
  // a spacing wide enough that most pairs are measured
  const plate = { ...plateOf(H2S, false), spacing: 40 };
  let measured = 0;
  for (let k = 0; k < 150; k++) {
    const make = (x, y) => {
      const ref = refs[Math.floor(next() * refs.length)];
      const lie = lies[Math.floor(next() * lies.length)];
      const rotation = lie.rotation ? { rotation: lie.rotation.map((v) => v / Math.hypot(...lie.rotation)) } : lie;
      return { ref, ...rotation, angle: Math.floor(next() * 360), x, y };
    };
    const a = make(170, 160);
    const b = make(170 + (next() - 0.5) * 120, 160 + (next() - 0.5) * 120);
    const exact = exactDistance(meshes[a.ref], a, meshes[b.ref], b);
    const problems = checkPlate({ parts: names, instances: [a, b] }, parts, plate).filter((p) => p.rule === 'too_close');
    if (exact < 40 - 1e-6) {
      assert.equal(problems.length, 1, `trial ${k}: ${exact} mm apart, not found`);
      assert.ok(Math.abs(problems[0].distance - exact) < 1e-6, `trial ${k}: ${problems[0].distance} against ${exact}`);
      measured += 1;
    } else if (exact > 40 + 1e-6) {
      assert.equal(problems.length, 0, `trial ${k}: ${exact} mm apart, found too close`);
    }
  }
  assert.ok(measured > 50, `only ${measured} pairs within the spacing`);
});

// ---- Arrange is unchanged: it packs footprints, and what it makes passes

test('a plate Arrange made of L-shaped parts passes the check: it keeps footprints apart, which hold the shadows', () => {
  const parts = { corner: geometryOf(corner), real: geometryOf(readRealPart('elevator-block-top.stl')) };
  const pc = {
    parts: { corner: { name: 'Corner' }, real: { name: 'Block' } },
    instances: [...Array.from({ length: 12 }, () => one('corner', 0, 0)), ...Array.from({ length: 3 }, () => one('real', 0, 0))],
  };
  for (const supports of [false, true]) {
    const result = arrangePlate(pc, pointsOf(parts), plateOf(H2S, supports));
    const onPlate = { ...result.plateConfiguration, instances: result.plateConfiguration.instances.filter((_, i) => result.placed[i]) };
    assert.ok(onPlate.instances.length >= 10);
    assert.deepEqual(checkPlate(onPlate, parts, plateOf(H2S, supports)), []);
  }
});
