// The placement check: the slice service's three rules, run on the shared set of plates
// (contracts/plate-configuration.md, "Shared plates for the placement checks"), which both
// components' tests run and on which both must give exactly the expected answer.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

import { checkPlate, expectedAnswer, footprint, instanceLabels, plateOf, supportsOn } from '../../src/geometry/placement.js';
import { raftLift } from '../../src/bed-adhesion.js';
import { convexHull } from '../../src/geometry/hull.js';
import { CONTRACT_PARTS, PLACEMENT_PLATES, REAL_PARTS, fileBuffer, geometryOf, readContractPart } from './helpers.js';
import { containsPoint, distance, simplified } from '../../src/geometry/outline.js';
import { readBinaryStl } from '../../src/geometry/stl.js';
import { box, prism, regularPolygon } from './shapes.js';

// The H2S of the default set of profiles, which every shared plate is over but those that name
// their printer: the P1S, which keeps its plate's front left corner clear.
const H2S = { min: [0, 0], max: [340, 320], height: 340 };
const P1S = { min: [0, 0], max: [256, 256], height: 250, keep_clear: [[0, 0], [18, 0], [18, 28], [0, 28]] };
const PRINTERS = { 'Bambu Lab P1S 0.4 nozzle': P1S };

function partsByHash() {
  const out = {};
  for (const file of readdirSync(CONTRACT_PARTS).filter((f) => f.endsWith('.stl'))) {
    const sha = createHash('sha256').update(readFileSync(join(CONTRACT_PARTS, file))).digest('hex');
    out[sha] = geometryOf(readContractPart(file));
  }
  return out;
}

const plates = readdirSync(PLACEMENT_PLATES).filter((f) => f.endsWith('.json')).sort();
const byHash = partsByHash();

test('the shared set has its thirty-one plates', () => {
  assert.equal(plates.length, 31);
});

test('an instance only too near the corner crosses no edge; one that crosses an edge as well names it', () => {
  const parts = { block: geometryOf(box(20, 20, 10)) };
  const at = (x, y) => checkPlate({ parts: { block: { name: 'Block' } }, instances: [{ ref: 'block', orientation: '+z', angle: 0, x, y }] }, parts, plateOf(P1S, false));
  assert.deepEqual(at(20, 20), [{ rule: 'off_plate', instances: [0], edges: [], reach: {}, size: [20, 20] }]);
  assert.deepEqual(at(12, 20), [{ rule: 'off_plate', instances: [0], edges: ['left'], reach: { left: 1 }, size: [20, 20] }]);
  assert.deepEqual(at(31, 13), []);        // exactly 3 mm to its right
});

for (const file of plates) {
  test(`shared plate ${file}: the expected answer exactly`, () => {
    const { plate_configuration: pc, expected } = JSON.parse(readFileSync(join(PLACEMENT_PLATES, file), 'utf8'));
    const parts = Object.fromEntries(Object.entries(pc.parts).map(([key, part]) => [key, byHash[part.sha256]]));
    for (const [key, p] of Object.entries(parts)) assert.ok(p, `no part file for ${key}`);
    const lift = raftLift((name) => pc.overrides[name], 0.6);        // the H2S's 0.6 mm nozzle
    const printer = pc.printer ? PRINTERS[pc.printer] : H2S;
    // the parts with settings of their own, each over the plate's
    const own = Object.entries(pc.parts).filter(([, part]) => part.overrides).map(([ref, part]) => {
      const overrides = { ...pc.overrides, ...part.overrides };
      return [ref, { supports: supportsOn({ overrides }, '0'), lift: raftLift((name) => overrides[name], 0.6) }];
    });
    const plate = plateOf({ ...printer, height: printer.height - lift }, supportsOn(pc, '0'), lift > 0, own.length ? Object.fromEntries(own) : null, lift);
    const problems = checkPlate(pc, parts, plate);
    assert.deepEqual(expectedAnswer(problems, instanceLabels(pc)), expected);
  });
}

test('supports are on when the changes say so, else when the profile does', () => {
  assert.equal(supportsOn({ overrides: { enable_support: '1' } }, '0'), true);
  assert.equal(supportsOn({ overrides: { enable_support: '0' } }, '1'), false);
  assert.equal(supportsOn({ overrides: {} }, '1'), true);
  assert.equal(supportsOn({}, '0'), false);
  assert.equal(plateOf(H2S, true).spacing, 12);
  assert.equal(plateOf(H2S, false).spacing, 5);
  assert.equal(plateOf(H2S, true, true).spacing, 12);        // supports ask for more than a raft
});

test('a part with no raft keeps the whole height on a plate whose own raft takes some, and says its limit', () => {
  const parts = { post: geometryOf(box(10, 10, 339.5)) };
  const at = (ref) => ({ ref, orientation: '+z', angle: 0, x: ref === 'post' ? 100 : 200, y: 160 });
  const pc = { parts: { post: { name: 'Post' }, other: { name: 'Other' } }, instances: [at('post'), at('other')] };
  const plate = plateOf({ ...H2S, height: 338 }, false, true, { post: { supports: false, lift: 0 } }, 2);
  assert.deepEqual(checkPlate(pc, { ...parts, other: parts.post }, plate),
    [{ rule: 'too_tall', instances: [1], height: 339.5, limit: 338, raft: true }]);
});

test('instances are named as the slice service names them', () => {
  const pc = {
    parts: { a: { name: 'L Bracket' }, b: { name: 'L-Bracket' }, c: { name: '' } },
    instances: [{ ref: 'a' }, { ref: 'b' }, { ref: 'a' }, { ref: 'c' }],
  };
  assert.deepEqual(instanceLabels(pc), ['L_Bracket #1', 'L-Bracket #1', 'L_Bracket #2', 'part #1']);
});

test('a name outside the Basic Multilingual Plane is reduced one character at a time, as the slice service does', () => {
  // The slice service replaces each code point once: 'Bracket 🐧' is 'Bracket__', and 50
  // penguins are 40 underscores, the most a name keeps.
  const pc = {
    parts: { a: { name: 'Bracket 🐧' }, b: { name: '🐧'.repeat(50) }, c: { name: '🐧'.repeat(30) } },
    instances: [{ ref: 'a' }, { ref: 'b' }, { ref: 'c' }, { ref: 'a' }],
  };
  assert.deepEqual(instanceLabels(pc), [
    'Bracket__ #1', `${'_'.repeat(40)} #1`, `${'_'.repeat(30)} #1`, 'Bracket__ #2',
  ]);
});

test('the height rule is judged to a hundredth: exactly the printable height passes, a hundredth over is too tall', () => {
  const at = (height) => checkPlate(
    {
      parts: { post: { name: 'Post' } },
      instances: [{ ref: 'post', orientation: '+z', angle: 0, x: 170, y: 160 }],
    },
    { post: geometryOf(box(10, 10, height)) }, plateOf(H2S, false),
  );
  assert.deepEqual(at(340), []);
  const problems = at(340.01);
  assert.deepEqual(problems.map((p) => [p.rule, p.instances]), [['too_tall', [0]]]);
  assert.ok(Math.abs(problems[0].height - 340.01) < 1e-9);
});

test('the problems come in the slice service\'s order: every edge, then every height, then every pair', () => {
  const parts = { post: geometryOf(box(10, 10, 341)) };
  const pc = {
    parts: { post: { name: 'Post' } },
    instances: [
      { ref: 'post', orientation: '+z', angle: 0, x: 100, y: 100 },
      { ref: 'post', orientation: '+z', angle: 0, x: 104, y: 100 },
      { ref: 'post', orientation: '+x', angle: 0, x: 1, y: 300 },
    ],
  };
  const problems = checkPlate(pc, parts, plateOf(H2S, false));
  assert.deepEqual(problems.map((p) => [p.rule, p.instances]), [
    ['off_plate', [2]], ['too_tall', [0]], ['too_tall', [1]], ['too_close', [0, 1]],
  ]);
  assert.deepEqual(expectedAnswer(problems, instanceLabels(pc)), { code: 'slice.placement_off_plate', instance: 'Post #3' });
});

test('a problem carries what the Layout step\'s messages need: the edges crossed, the distance, the size', () => {
  const parts = { block: geometryOf(box(40, 20, 10)) };
  const pc = {
    parts: { block: { name: 'Block' } },
    instances: [
      { ref: 'block', orientation: '+z', angle: 0, x: 10, y: 160 },
      { ref: 'block', orientation: '+z', angle: 0, x: 200, y: 160 },
      { ref: 'block', orientation: '+z', angle: 0, x: 243.5, y: 160 },
    ],
  };
  const problems = checkPlate(pc, parts, plateOf(H2S, false));
  const off = problems.find((p) => p.rule === 'off_plate');
  assert.deepEqual(off.edges, ['left']);
  const close = problems.find((p) => p.rule === 'too_close');
  assert.ok(Math.abs(close.distance - 3.5) < 1e-9);
  assert.equal(close.need, 5);
  assert.deepEqual(off.reach, { left: 13 });
  assert.deepEqual(off.size.map((v) => +v.toFixed(6)), [40, 20]);
});

test('three corners nested by hand pass 5.5 mm apart, and the third moved to 4 mm from the second names that pair', () => {
  // The Layout step's drag of three L-shaped corners, each one's outer corner in the last
  // one's hollow (the owner's phase 2 review, item 14): their convex outlines overlap, their
  // shadows are 5.5 mm apart. The slice service's suite answers the same places alike
  // (slice/tests/test_placement_plates.py, test_three_corners_nested_by_hand_...), beside the
  // shared plates nested-pass and nested-fail of two corners.
  const corner = geometryOf(readContractPart('corner.stl'));
  const at = (points) => ({
    parts: { p1: { name: 'corner' } },
    instances: points.map(([x, y]) => ({ ref: 'p1', orientation: '+z', angle: 0, x, y })),
  });
  const plate = plateOf(H2S, false);
  const nested = at([[100, 100], [115.5, 115.5], [131, 131]]);
  assert.deepEqual(checkPlate(nested, { p1: corner }, plate), []);

  const third = at([[100, 100], [115.5, 115.5], [129.5, 129.5]]);
  const problems = checkPlate(third, { p1: corner }, plate);
  assert.deepEqual(problems.map((p) => [p.rule, p.instances]), [['too_close', [1, 2]]]);
  assert.ok(Math.abs(problems[0].distance - 4) < 1e-6, problems[0].distance);
  assert.deepEqual(expectedAnswer(problems, instanceLabels(third)),
    { code: 'slice.placement_too_close', instance: 'corner #2', other_instance: 'corner #3' });
});

test('each of the four edges of the margin is reached on purpose: on the line passes, a hundredth over fails, naming that edge', () => {
  // A 40 x 20 block on the H2S (340 x 320, a margin of 3): its centre may go from x 23 to 317
  // and from y 13 to 307.
  const parts = { block: geometryOf(box(40, 20, 10)) };
  const at = (x, y) => checkPlate(
    { parts: { block: { name: 'Block' } }, instances: [{ ref: 'block', orientation: '+z', angle: 0, x, y }] },
    parts, plateOf(H2S, false),
  );
  const cases = [
    ['left', [23, 160], [22.99, 160]],
    ['right', [317, 160], [317.01, 160]],
    ['front', [170, 13], [170, 12.99]],
    ['back', [170, 307], [170, 307.01]],
  ];
  for (const [edge, inside, over] of cases) {
    assert.deepEqual(at(...inside), [], `${edge}: on the line`);
    const problems = at(...over);
    assert.deepEqual(problems.map((p) => [p.rule, p.edges]), [['off_plate', [edge]]], `${edge}: over`);
  }
  // Over two edges at once, both are named.
  assert.deepEqual(at(317.01, 307.01)[0].edges, ['right', 'back']);
  assert.deepEqual(at(22.99, 12.99)[0].edges, ['left', 'front']);
});

test('two instances too close front to back are found, in either order and either a little left or right of the other', () => {
  // Two 40 x 20 blocks one behind the other, their facing edges 4.99 mm apart (the spacing is 5),
  // then 5 mm apart.
  const parts = { block: geometryOf(box(40, 20, 10)) };
  const pair = (first, second) => checkPlate(
    {
      parts: { block: { name: 'Block' } },
      instances: [first, second].map(([x, y]) => ({ ref: 'block', orientation: '+z', angle: 0, x, y })),
    },
    parts, plateOf(H2S, false),
  );
  for (const [front, back] of [[100, 101], [101, 100], [100, 100]]) {
    for (const reversed of [false, true]) {
      const near = [[front, 100], [back, 124.99]];
      const problems = pair(...(reversed ? near.reverse() : near));
      assert.deepEqual(problems.map((p) => [p.rule, p.instances]), [['too_close', [0, 1]]], `x ${front}/${back}, reversed ${reversed}`);
      assert.ok(Math.abs(problems[0].distance - 4.99) < 1e-6);
      const apart = [[front, 100], [back, 125]];
      assert.deepEqual(pair(...(reversed ? apart.reverse() : apart)), [], `x ${front}/${back}, reversed ${reversed}, 5 mm`);
    }
  }
});

test('two round parts too close are found in every direction, between the coarse outline\'s corners too', () => {
  // Two discs of radius 20 with 64 sides, more than the coarse outline's 32 corners. Each is
  // set beside the other along one of its corners, so that the facing corners are 4.99 mm
  // apart, then 5 mm. The odd directions fall midway between two corners of the coarse outline,
  // where an outline that dropped hull corners would cut inside the disc.
  const parts = { disc: geometryOf(prism(regularPolygon(64, 20), 0, 5)) };
  const pair = (t, gap) => checkPlate(
    {
      parts: { disc: { name: 'Disc' } },
      instances: [[100, 100], [100 + (40 + gap) * Math.cos(t), 100 + (40 + gap) * Math.sin(t)]]
        .map(([x, y]) => ({ ref: 'disc', orientation: '+z', angle: 0, x, y })),
    },
    parts, plateOf(H2S, false),
  );
  for (let k = 0; k < 8; k++) {
    const t = (2 * Math.PI * k) / 64;
    const near = pair(t, 4.99);
    assert.deepEqual(near.map((p) => p.rule), ['too_close'], `direction ${k}, 4.99 mm`);
    assert.ok(Math.abs(near[0].distance - 4.99) < 1e-6, `direction ${k}: ${near[0].distance}`);
    assert.deepEqual(pair(t, 5), [], `direction ${k}, 5 mm`);
  }
});

test('the coarse outline holds every corner of the footprint it stands for', () => {
  for (const sides of [33, 64, 200]) {
    for (const phase of [0, 0.01, 0.3]) {
      const hull = regularPolygon(sides, 20, phase);
      const coarse = simplified(hull);
      assert.ok(coarse.length <= 32, `${sides} sides: ${coarse.length} corners`);
      for (const [x, y] of hull) assert.ok(containsPoint(coarse, x, y, 1e-9), `${sides} sides, phase ${phase}: (${x}, ${y}) outside`);
    }
  }
  // An outline of 32 corners or fewer is its own coarse outline.
  const small = regularPolygon(32, 20);
  assert.deepEqual(simplified(small), small);
});

test('a footprint is the turned part\'s outline seen from above, centred on its bounding box', () => {
  const points = convexHull(box(40, 20, 10).positions).points;
  const fp = footprint(points, [[1, 0, 0], [0, 1, 0], [0, 0, 1]]);
  assert.deepEqual(fp.centre, [20, 10]);
  assert.equal(fp.height, 10);
  assert.equal(fp.hull.length, 4);
});

test('an outline with a corner doubled to within rounding still holds an outline inside it', () => {
  // A coarse outline can carry two corners a billionth of a millimetre apart; the edge between
  // them points any way at all, and taken as a separating axis it set a small outline wholly
  // inside the large one 20 mm away from it.
  const large = [[0, 0], [100, 0], [100, 60], [100 - 1e-9, 60 - 1e-9], [0, 60]];
  const small = [[40, 20], [55, 20], [55, 40], [40, 40]];
  assert.equal(distance(large, small), 0);
  assert.equal(distance(small, large), 0);
  // Apart, the distance is still the gap between them.
  assert.equal(distance(large, small.map(([x, y]) => [x + 70, y])), 10);
});

test('an instance laid in the middle of a larger one is too close, though their coarse outlines double corners', () => {
  // Found walking the wizard with the real Orca: a pulley placed over the middle of an elevator
  // block passed the page's check, and the slice service refused it as too close.
  const real = (file) => geometryOf(readBinaryStl(fileBuffer(join(REAL_PARTS, file)), 'mm'));
  const parts = { b: real('elevator-block-bottom-inner.stl'), p: real('pulley-v3.stl') };
  const pc = {
    parts: { b: { name: 'elevator-block-bottom-inner' }, p: { name: 'pulley-v3' } },
    instances: [
      { ref: 'b', orientation: '-z', angle: 0, x: 164.463, y: 158.113 },
      { ref: 'p', orientation: '+x', angle: 0, x: 210.463, y: 184.113 },
      { ref: 'p', orientation: '+x', angle: 0, x: 170.0005, y: 160.0005 },
    ],
  };
  const problems = checkPlate(pc, parts, plateOf(H2S, false));
  assert.deepEqual(problems.map((p) => [p.rule, p.instances]), [['too_close', [0, 2]]]);
  assert.equal(problems[0].distance, 0);
});

test('a plate of 150 instances is checked in one pass', () => {
  const parts = { block: geometryOf(box(10, 10, 10)) };
  const instances = [];
  for (let i = 0; i < 150; i++) instances.push({ ref: 'block', orientation: '+z', angle: 0, x: 10 + (i % 15) * 21, y: 10 + Math.floor(i / 15) * 21 });
  const pc = { parts: { block: { name: 'Block' } }, instances };
  assert.deepEqual(checkPlate(pc, parts, plateOf(H2S, false)), []);
});
