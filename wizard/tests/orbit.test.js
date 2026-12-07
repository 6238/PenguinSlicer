// Turning a 3D view about what the user looks at (src/orbit.js; wizard/README-details.md, "The
// orbit centre"): the centre keeps its place on the screen when it is picked and through a turn,
// the polar limits hold, and the picks against boxes and the plate.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import {
  MIN_DEPTH_MM, alongView, chooseOrbitCentre, orbitAbout, orbitAboutWhatIsSeen, rayHitsBox, rayHitsBoxesOrPlate, rayHitsPlate,
} from '../src/orbit.js';

const sub = (a, b) => a.map((v, i) => v - b[i]);
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unit = (a) => { const l = Math.hypot(...a); return a.map((v) => v / l); };

// Where `point` is on the screen of a camera that looks at its target with +z up, as three.js's
// lookAt places it: the tangents of its angles right and up from the view's axis.
function onScreen({ position, target }, point) {
  const f = unit(sub(target, position)), r = unit(cross(f, [0, 0, 1])), u = cross(r, f);
  const d = sub(point, position);
  return [dot(d, r) / dot(d, f), dot(d, u) / dot(d, f)];
}
function close(a, b, eps = 1e-9) {
  assert.equal(a.length, b.length);
  a.forEach((v, i) => assert.ok(Math.abs(v - b[i]) < eps, `${JSON.stringify(a)} is not ${JSON.stringify(b)}`));
}
const polar = ({ position, target }) => { const o = sub(position, target); return Math.acos(o[2] / Math.hypot(...o)); };

const CAMERA = { position: [170, -250, 300], target: [170, 160, 20] };
// a point of a part well off the view's axis, to the right and below the centre of the screen
const CENTRE = [230, 120, 15];

test('moving the target along the view to the centre\'s depth moves nothing on the screen', () => {
  const t = alongView(CAMERA, CENTRE);
  const moved = { position: CAMERA.position, target: t };
  for (const p of [CENTRE, [0, 0, 0], [340, 320, 50], [100, 200, 3]]) close(onScreen(moved, p), onScreen(CAMERA, p));
  // at the centre's depth
  const f = unit(sub(CAMERA.target, CAMERA.position));
  assert.ok(Math.abs(dot(sub(t, CAMERA.position), f) - dot(sub(CENTRE, CAMERA.position), f)) < 1e-9);
});

test('a centre behind the camera or nearer than its least depth is not used', () => {
  assert.equal(alongView(CAMERA, [170, -400, 400]), null);
  assert.equal(alongView({ position: [0, 0, 100], target: [0, 0, 0] }, [5, 0, 100 - MIN_DEPTH_MM / 2]), null);
});

test('the centre keeps its place on the screen through every step of a turn, while the rest of the plate moves', () => {
  const start = { position: CAMERA.position, target: alongView(CAMERA, CENTRE) };
  const seen = onScreen(start, CENTRE);
  let camera = start;
  for (const [yaw, pitch] of [[0.1, 0], [0, 0.05], [-0.3, -0.2], [1.2, 0.1], [0.02, -0.4]]) {
    camera = orbitAbout(camera, CENTRE, yaw, pitch, { maxPolar: Math.PI * 0.49 });
    close(onScreen(camera, CENTRE), seen);
  }
  const corner = [0, 0, 0];
  assert.ok(Math.hypot(...sub(onScreen(camera, corner), onScreen(start, corner))) > 0.1, 'the view turned');
  // the camera keeps its distance from the centre and from its target
  assert.ok(Math.abs(Math.hypot(...sub(camera.position, CENTRE)) - Math.hypot(...sub(start.position, CENTRE))) < 1e-9);
  assert.ok(Math.abs(Math.hypot(...sub(camera.position, camera.target)) - Math.hypot(...sub(start.position, start.target))) < 1e-9);
});

test('a yaw turns the camera about the vertical through the centre, counter-clockwise seen from above', () => {
  const camera = { position: [10, 0, 50], target: [0, 0, 0] };
  const next = orbitAbout(camera, [0, 0, 0], Math.PI / 2, 0);
  close(next.position, [0, 10, 50]);
  close(next.target, [0, 0, 0]);
});

test('a pitch toward the horizon stops at the view\'s greatest polar angle, and the centre still keeps its place', () => {
  const start = { position: CAMERA.position, target: alongView(CAMERA, CENTRE) };
  const max = Math.PI * 0.49;
  const next = orbitAbout(start, CENTRE, 0, 3, { maxPolar: max });
  assert.ok(Math.abs(polar(next) - max) < 1e-9);
  close(onScreen(next, CENTRE), onScreen(start, CENTRE));
  const top = orbitAbout(start, CENTRE, 0, -3, { maxPolar: max });
  assert.ok(polar(top) > 0 && polar(top) < 1e-5, 'up to straight above, never past it');
});

test('a view already beyond the polar limit is neither pushed further nor pulled back with a jump', () => {
  const edgeOn = { position: [0, -100, 10], target: [0, 0, 10] };
  const max = Math.PI * 0.49;
  close(orbitAbout(edgeOn, [0, 0, 10], 0, 0.2, { maxPolar: max }).position, edgeOn.position);
  const back = orbitAbout(edgeOn, [0, 0, 10], 0, -0.01, { maxPolar: max });
  assert.ok(Math.abs(polar(back) - (Math.PI / 2 - 0.01)) < 1e-9);
});

test('a pitch from straight above turns about the camera\'s own horizontal axis', () => {
  const above = { position: [0, 0, 100], target: [0, 0, 0] };
  const next = orbitAbout(above, [0, 0, 0], 0, 0.3);
  assert.ok(Math.abs(polar(next) - 0.3) < 1e-9);
});

test('the orbit centre is the surface under the pointer, else at the view\'s centre, else the contents\' centre', () => {
  const surfaces = new Map([['0.5,0.5', [1, 1, 1]], ['0,0', [2, 2, 2]]]);
  const pickAt = (ndc) => surfaces.get(ndc.join()) ?? null;
  assert.deepEqual(chooseOrbitCentre(pickAt, [0.5, 0.5], () => [3, 3, 3]), [1, 1, 1]);
  assert.deepEqual(chooseOrbitCentre(pickAt, [0.9, -0.9], () => [3, 3, 3]), [2, 2, 2]);
  surfaces.delete('0,0');
  assert.deepEqual(chooseOrbitCentre(pickAt, [0.9, -0.9], () => [3, 3, 3]), [3, 3, 3]);
  assert.equal(chooseOrbitCentre(pickAt, [0.9, -0.9], () => null), null);
});

test('a ray meets a box where it enters it, from inside at once, and misses one beside it', () => {
  const box = [0, 0, 0, 10, 10, 10];
  assert.equal(rayHitsBox([5, 5, 30], [0, 0, -1], box), 20);
  assert.equal(rayHitsBox([5, 5, 5], [0, 0, -1], box), 0);
  assert.equal(rayHitsBox([15, 5, 30], [0, 0, -1], box), null);
  assert.equal(rayHitsBox([5, 5, 30], [0, 0, 1], box), null);
  const d = unit([1, 1, -1]);
  assert.ok(Math.abs(rayHitsBox([-5, -5, 15], d, box) - Math.hypot(5, 5, 5)) < 1e-9);
});

test('the plate is met from above within its rectangle only', () => {
  const plate = { min: [0, 0], max: [340, 320] };
  close(rayHitsPlate([100, 100, 50], unit([1, 0, -1]), plate), [150, 100, 0]);
  assert.equal(rayHitsPlate([100, 100, 50], unit([-3, 0, -1]), plate), null);
  assert.equal(rayHitsPlate([100, 100, -5], [0, 0, 1], plate), null);
  assert.equal(rayHitsPlate([100, 100, 50], [1, 0, 0], plate), null);
});

test('the sliced model is met at its nearest box, cut at the layer shown, else the plate', () => {
  const plate = { min: [0, 0], max: [340, 320] };
  const boxes = new Float32Array([0, 0, 0, 10, 10, 40, 0, 0, 0, 10, 10, 20]);
  close(rayHitsBoxesOrPlate([5, 5, 100], [0, 0, -1], boxes, plate), [5, 5, 40]);
  close(rayHitsBoxesOrPlate([5, 5, 100], [0, 0, -1], boxes, plate, 12), [5, 5, 12]);
  close(rayHitsBoxesOrPlate([50, 5, 100], [0, 0, -1], boxes, plate), [50, 5, 0]);
  assert.equal(rayHitsBoxesOrPlate([500, 5, 100], [0, 0, -1], boxes, plate), null);
  assert.equal(rayHitsBoxesOrPlate([500, 5, 100], [0, 0, -1], new Float32Array(0), null), null);
});

// A stand-in for three.js's OrbitControls with only what orbitAboutWhatIsSeen touches; that the
// real controls call these is shown in Chromium (tests_browser/test_layer_preview.py).
function vector([x, y, z]) {
  return { x, y, z, toArray() { return [this.x, this.y, this.z]; }, set(a, b, c) { this.x = a; this.y = b; this.z = c; return this; } };
}
function fakeControls(camera) {
  const listeners = new Map();
  const controls = {
    object: { position: vector(camera.position) },
    target: vector(camera.target),
    minPolarAngle: 0,
    maxPolarAngle: Math.PI * 0.49,
    _pointers: [],
    updates: 0,
    _handleMouseDownRotate() {},
    _handleTouchStartRotate() {},
    _rotateLeft() { throw new Error('the controls\' own turn about the target'); },
    _rotateUp() { throw new Error('the controls\' own turn about the target'); },
    update() { this.updates += 1; return true; },
    addEventListener(name, fn) { listeners.set(name, fn); },
    emit(name) { listeners.get(name)?.(); },
  };
  return controls;
}
const ELEMENT = { getBoundingClientRect: () => ({ left: 10, top: 20, width: 200, height: 100 }) };
const stateOf = (c) => ({ position: c.object.position.toArray(), target: c.target.toArray() });

test('the controls\' turn begins with one pick at the pointer and turns about it, the centre still on the screen', () => {
  const controls = fakeControls(CAMERA);
  const asked = [];
  orbitAboutWhatIsSeen(controls, ELEMENT, (ndc) => { asked.push(ndc); return CENTRE; });
  const before = stateOf(controls);
  controls._handleMouseDownRotate({ clientX: 160, clientY: 45 });
  assert.deepEqual(asked, [[0.5, 0.5]]);
  // nothing on the screen moved at the press
  for (const p of [CENTRE, [0, 0, 0]]) close(onScreen(stateOf(controls), p), onScreen(before, p));
  const seen = onScreen(stateOf(controls), CENTRE);
  for (let i = 0; i < 5; i++) {
    controls._rotateLeft(0.07);
    controls._rotateUp(-0.03);
    controls.update();
    close(onScreen(stateOf(controls), CENTRE), seen);
  }
  assert.equal(asked.length, 1, 'picked once, at the start, never on a frame');
  assert.equal(controls.updates, 5);
});

test('the controls\' turns keep their own direction: a turn left is clockwise seen from above, a turn up lowers the polar angle', () => {
  // three.js's OrbitControls take `_rotateLeft(angle)` as theta -= angle and `_rotateUp(angle)`
  // as phi -= angle; the turn about the orbit centre goes the same way, so a drag turns the view
  // as it did before the centre was picked.
  const controls = fakeControls(CAMERA);
  orbitAboutWhatIsSeen(controls, ELEMENT, () => CENTRE);
  controls._handleMouseDownRotate({ clientX: 160, clientY: 45 });
  const start = stateOf(controls);
  controls._rotateLeft(0.4);
  controls.update();
  close(stateOf(controls).position, orbitAbout(start, CENTRE, -0.4, 0).position);
  const before = polar(stateOf(controls));
  controls._rotateUp(0.1);
  controls.update();
  assert.ok(Math.abs(polar(stateOf(controls)) - (before - 0.1)) < 1e-9);
});

test('when a turn ends its centre is forgotten: a turn with no press of its own (the keys) turns about the target', () => {
  const controls = fakeControls(CAMERA);
  orbitAboutWhatIsSeen(controls, ELEMENT, () => CENTRE);
  controls._handleMouseDownRotate({ clientX: 160, clientY: 45 });
  controls._rotateLeft(0.3); controls.update();
  controls.emit('end');
  const target = controls.target.toArray();
  controls._rotateLeft(0.3); controls.update();
  close(controls.target.toArray(), target);
});

test('a turn with nothing picked turns about the target, and a pan or zoom is left to the controls', () => {
  const controls = fakeControls(CAMERA);
  orbitAboutWhatIsSeen(controls, ELEMENT, () => null);
  controls._handleMouseDownRotate({ clientX: 110, clientY: 70 });
  close(controls.target.toArray(), CAMERA.target);
  const seen = onScreen(CAMERA, CAMERA.target);
  controls._rotateLeft(0.4);
  controls.update();
  close(onScreen(stateOf(controls), CAMERA.target), seen);
  close(controls.target.toArray(), CAMERA.target);
  // an update with no turn (a pan or a zoom) moves nothing here
  const now = stateOf(controls);
  controls.update();
  close(stateOf(controls).position, now.position);
});

test('after zooms, pans and turns the next turn\'s centre is picked afresh, and the target sits at its depth', () => {
  const controls = fakeControls(CAMERA);
  let surface = CENTRE;
  orbitAboutWhatIsSeen(controls, ELEMENT, () => surface);
  controls._handleMouseDownRotate({ clientX: 160, clientY: 45 });
  controls._rotateLeft(0.5); controls.update();
  controls.emit('end');
  // a zoom toward a point far below and a pan sideways, as the Layout view's wheel and the controls do
  const p = controls.object.position, t = controls.target, toward = [100, 100, 0], s = 0.3;
  p.set(...p.toArray().map((v, i) => toward[i] + (v - toward[i]) * s));
  t.set(...t.toArray().map((v, i) => toward[i] + (v - toward[i]) * s));
  p.set(p.x + 40, p.y, p.z); t.set(t.x + 40, t.y, t.z);
  surface = [150, 90, 2];
  const before = stateOf(controls);
  controls._handleMouseDownRotate({ clientX: 60, clientY: 90 });
  const f = unit(sub(before.target, before.position));
  const depth = (q) => dot(sub(q, before.position), f);
  assert.ok(Math.abs(depth(controls.target.toArray()) - depth(surface)) < 1e-9);
  const seen = onScreen(stateOf(controls), surface);
  controls._rotateUp(0.2); controls.update();
  close(onScreen(stateOf(controls), surface), seen);
});
