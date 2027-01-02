// Arrange: every instance placed in a compact pile about the plate's middle, at the spacing the
// settings ask for, never turned (wizard/README-details.md, "Arrange and the placement check").
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { arrangePlate, settleInstance } from '../../src/geometry/arrange.js';
import { checkPlate, placedOutlines, plateOf, pointsOf } from '../../src/geometry/placement.js';
import { bounds } from '../../src/geometry/outline.js';
import { convexHull } from '../../src/geometry/hull.js';
import { box, cylinder, prism } from './shapes.js';
import { geometryOf, readMadePart } from './helpers.js';

const H2S = { min: [0, 0], max: [340, 320], height: 340 };
const plain = (supports = false) => plateOf(H2S, supports);

function plateOfMany(ref, count, extra = {}) {
  return {
    parts: { [ref]: { name: ref } },
    instances: Array.from({ length: count }, () => ({ ref, orientation: '+z', angle: 0, x: 0, y: 0, ...extra })),
  };
}

function pileBounds(pc, points, placedFlags) {
  const outlines = placedOutlines({ ...pc, instances: pc.instances.filter((_, i) => placedFlags[i]) }, points);
  const all = outlines.flatMap((o) => o.hull);
  return bounds(all);
}

// A printer that keeps the front left corner of its plate clear.
const P1S = { min: [0, 0], max: [256, 256], height: 250, keep_clear: [[0, 0], [18, 0], [18, 28], [0, 28]] };

for (const supports of [false, true]) {
  test(`a full plate leaves the corner a printer keeps clear empty, supports ${supports ? 'on' : 'off'}`, () => {
    const parts = { block: geometryOf(box(20, 20, 10)), slab: geometryOf(box(60, 45, 10)) };
    const pc = { parts: { block: { name: 'Block' }, slab: { name: 'Slab' } }, instances: [...plateOfMany('slab', 9).instances, ...plateOfMany('block', 80).instances] };
    const result = arrangePlate(pc, pointsOf(parts), plateOf(P1S, supports));
    const on = result.plateConfiguration.instances.filter((_, i) => result.placed[i]);
    assert.ok(on.length >= 20 && on.length < 89, `placed ${on.length}`);
    assert.deepEqual(checkPlate({ ...pc, instances: on }, parts, plateOf(P1S, supports)), []);
    // and the corner costs no more than the room it takes: without it, hardly more fit
    const whole = arrangePlate(pc, pointsOf(parts), plateOf({ ...P1S, keep_clear: undefined }, supports));
    assert.ok(whole.placed.filter(Boolean).length - on.length <= 3, `${whole.placed.filter(Boolean).length} against ${on.length}`);
  });
}

test('an instance that clears the corner only against the far edge is put there, as near the middle as it clears', () => {
  // 228 mm wide and the whole depth: clear only with its left side past 21 mm
  const parts = { slab: geometryOf(box(228, 245, 5)) };
  const result = arrangePlate(plateOfMany('slab', 1), pointsOf(parts), plateOf(P1S, false));
  assert.deepEqual(result.placed, [true]);
  assert.deepEqual(checkPlate(result.plateConfiguration, parts, plateOf(P1S, false)), []);
  const [{ x }] = result.plateConfiguration.instances;
  assert.ok(x - 114 >= 21 && x - 114 < 22, `its left side is at ${x - 114}`);
});

test('one instance goes to the plate\'s middle', () => {
  const points = { block: convexHull(box(40, 20, 10).positions).points };
  const result = arrangePlate(plateOfMany('block', 1), points, plain());
  assert.deepEqual(result.placed, [true]);
  const [x0, y0, x1, y1] = pileBounds(result.plateConfiguration, points, result.placed);
  assert.ok(Math.abs((x0 + x1) / 2 - 170) < 1e-6 && Math.abs((y0 + y1) / 2 - 160) < 1e-6);
});

test('150 spacers all fit, and the plate passes the placement check', () => {
  const parts = { spacer: geometryOf(readMadePart('hex-spacer.stl')) };
  const result = arrangePlate(plateOfMany('spacer', 150), pointsOf(parts), plain());
  assert.equal(result.placed.filter(Boolean).length, 150);
  assert.deepEqual(checkPlate(result.plateConfiguration, parts, plain()), []);
});

test('with supports on the instances are spaced 12 mm, and the plate passes', () => {
  const parts = { block: geometryOf(box(30, 30, 10)) };
  const result = arrangePlate(plateOfMany('block', 20), pointsOf(parts), plain(true));
  assert.equal(result.placed.filter(Boolean).length, 20);
  assert.deepEqual(checkPlate(result.plateConfiguration, parts, plain(true)), []);
  // At 5 mm they would be too close for supports: the check with 12 mm is the one that passed.
});

test('with one part\'s own supports every instance is packed at its 12 mm, and that part off the plate at 5 mm', () => {
  const parts = { block: geometryOf(box(30, 30, 10)), held: geometryOf(box(20, 20, 10)) };
  const plate = plateOf(H2S, false, false, { held: { supports: true, lift: 0 } });
  const mixed = { parts: { block: { name: 'Block' }, held: { name: 'Held' } }, instances: [...plateOfMany('block', 12).instances, ...plateOfMany('held', 2).instances] };
  const result = arrangePlate(mixed, pointsOf(parts), plate);
  assert.ok(result.placed.every(Boolean));
  assert.deepEqual(checkPlate(result.plateConfiguration, parts, plate), []);
  assert.deepEqual(checkPlate(result.plateConfiguration, parts, plain(true)), []);
  const alone = plateOfMany('block', 12);
  assert.deepEqual(arrangePlate(alone, pointsOf(parts), plate), arrangePlate(alone, pointsOf(parts), plain()));
});

test('an instance laid down is moved for the spacing its own part asks for, and for no other', () => {
  const parts = { block: geometryOf(box(30, 30, 10)), held: geometryOf(box(20, 20, 10)) };
  const plate = plateOf(H2S, false, false, { held: { supports: true, lift: 0 } });
  const at = (ref, x) => ({ ref, orientation: '+z', angle: 0, x, y: 160 });
  // 6 mm between the two blocks, then 8 mm to the held part
  const pc = { parts: { block: { name: 'Block' }, held: { name: 'Held' } }, instances: [at('block', 100), at('block', 136), at('held', 169)] };
  assert.equal(settleInstance(pc, parts, plate, 0).how, 'fits');
  const { how, instance } = settleInstance(pc, parts, plate, 2);
  assert.equal(how, 'moved');
  assert.deepEqual(checkPlate({ ...pc, instances: [...pc.instances.slice(0, 2), instance] }, parts, plate), []);
});

test('the pile sits about the plate\'s middle', () => {
  const points = { block: convexHull(box(30, 20, 10).positions).points };
  const result = arrangePlate(plateOfMany('block', 12), points, plain());
  const [x0, y0, x1, y1] = pileBounds(result.plateConfiguration, points, result.placed);
  assert.ok(Math.abs((x0 + x1) / 2 - 170) < 1e-6);
  assert.ok(Math.abs((y0 + y1) / 2 - 160) < 1e-6);
});

test('Arrange never turns an instance: a 37 degree instance is still at 37 degrees', () => {
  const parts = { rib: geometryOf(prism([[0, 0], [120, 0], [120, 15], [0, 30]], 0, 8)) };
  const pc = plateOfMany('rib', 6, { angle: 37 });
  pc.instances[2] = { ref: 'rib', rotation: [0.9238795325, 0.3826834324, 0, 0], angle: 200, x: 5, y: 5 };
  const result = arrangePlate(pc, pointsOf(parts), plain());
  result.plateConfiguration.instances.forEach((instance, i) => {
    const { x, y, ...turn } = instance;
    const { x: _x, y: _y, ...before } = pc.instances[i];
    assert.deepEqual(turn, before);
  });
  assert.deepEqual(checkPlate(result.plateConfiguration, parts, plain()), []);
});

test('what does not fit waits beside the plate, and what fits passes the check', () => {
  const parts = { slab: geometryOf(box(100, 100, 5)) };
  const points = pointsOf(parts);
  const result = arrangePlate(plateOfMany('slab', 12), points, plain());
  const placed = result.placed.filter(Boolean).length;
  assert.ok(placed >= 6 && placed < 12, `placed ${placed}`);
  const onPlate = { ...result.plateConfiguration, instances: result.plateConfiguration.instances.filter((_, i) => result.placed[i]) };
  assert.deepEqual(checkPlate(onPlate, parts, plain()), []);
  // Those left wait to the right of the plate, clear of it.
  result.plateConfiguration.instances.forEach((instance, i) => {
    if (!result.placed[i]) assert.ok(instance.x - 50 > 340, `instance ${i} at x ${instance.x}`);
  });
  // They wait in a column, each at least the spacing from the next: off the plate, never too close.
  for (const supports of [false, true]) {
    const r = arrangePlate(plateOfMany('slab', 12), points, plain(supports));
    const waiting = { ...r.plateConfiguration, instances: r.plateConfiguration.instances.filter((_, i) => !r.placed[i]) };
    assert.ok(waiting.instances.length >= 2);
    const rules = checkPlate(waiting, parts, plain(supports)).map((p) => p.rule);
    assert.deepEqual([...new Set(rules)], ['off_plate'], `supports ${supports}`);
  }
});

test('an instance too long for the plate as it is turned is left beside it', () => {
  const points = { rib: convexHull(box(353, 10, 10).positions).points, block: convexHull(box(20, 20, 20).positions).points };
  const pc = {
    parts: { rib: { name: 'Rib' }, block: { name: 'Block' } },
    instances: [{ ref: 'rib', orientation: '+z', angle: 0, x: 0, y: 0 }, { ref: 'block', orientation: '+z', angle: 0, x: 0, y: 0 }],
  };
  const result = arrangePlate(pc, points, plain());
  assert.deepEqual(result.placed, [false, true]);
});

test('largest first: a mix of parts packs every instance, the large ones and the small', () => {
  const parts = {
    disc: geometryOf(cylinder(64, 40, 6)),
    block: geometryOf(box(60, 25, 10)),
    pin: geometryOf(box(8, 8, 30)),
  };
  const points = pointsOf(parts);
  const instances = [];
  for (let i = 0; i < 4; i++) instances.push({ ref: 'disc', orientation: '+z', angle: 0, x: 0, y: 0 });
  for (let i = 0; i < 10; i++) instances.push({ ref: 'block', orientation: '+z', angle: 45, x: 0, y: 0 });
  for (let i = 0; i < 40; i++) instances.push({ ref: 'pin', orientation: '+z', angle: 0, x: 0, y: 0 });
  const pc = { parts: { disc: { name: 'Disc' }, block: { name: 'Block' }, pin: { name: 'Pin' } }, instances };
  const result = arrangePlate(pc, points, plain());
  assert.equal(result.placed.filter(Boolean).length, 54);
  assert.deepEqual(checkPlate(result.plateConfiguration, parts, plain()), []);
});

test('the two packers both run and the better is kept', () => {
  const points = { block: convexHull(box(30, 20, 10).positions).points };
  const result = arrangePlate(plateOfMany('block', 30), points, plain());
  assert.ok(['shelf', 'pile'].includes(result.packer));
  assert.equal(result.tried.length, 2);
  const kept = result.tried.find((t) => t.packer === result.packer);
  for (const other of result.tried) {
    assert.ok(kept.placed > other.placed || (kept.placed === other.placed && kept.area <= other.area));
  }
});
