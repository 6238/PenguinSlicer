// The camera view's behaviour (src/panel/camera-view.js) on the fake document: nothing asked until
// pressed, what each state shows, the picture's age, and the picture gone when the view closes, its
// printer changes or its place goes. How it looks is tests_browser/test_camera_view.py's.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { FakeClock, settle } from './fakes/clock.js';
import { installDocument } from './fakes/dom.js';
import * as S from '../src/sentences.js';

installDocument();
const { createCameraView } = await import('../src/panel/camera-view.js');
const { takenLine } = await import('../src/camera.js');

const CAMERA = { can_ask: true, why: null };
const H2S = { id: 'p1', name: 'Shop H2S', camera: CAMERA };
const GARAGE = { id: 'p2', name: 'Garage H2S', camera: CAMERA };
const REPORT = { message: 'Shop H2S is not sharing its camera.', remedy: 'Turn it on.' };

const all = (node) => [node, ...(node.children ?? []).flatMap(all)];
const shown = (node) => (node.hidden ? [] : [node, ...(node.children ?? []).flatMap(shown)]);
const textOf = (node) => shown(node).map((n) => n.textContent).filter(Boolean);
const press = (view, label) => { const b = shown(view.node).find((n) => n.tagName === 'BUTTON' && n.textContent === label); assert.ok(b, label); b.click(); };

function setUp() {
  const clock = new FakeClock();
  const asks = [];
  const view = createCameraView({
    clock, offsetMin: 0,
    takePicture: (id, { signal }) => new Promise((resolve) => { asks.push({ id, signal, give: async (got) => { resolve(got); await settle(); } }); }),
  });
  const picture = (more = {}) => ({ ok: true, id: 'i1', url: 'data:image/jpeg;base64,A', takenAt: clock.now(), light: 'as_it_was', ...more });
  return { clock, asks, view, picture };
}

test('the button alone until it is pressed, and none for a printer with no camera', () => {
  const { view, asks } = setUp();
  assert.equal(view.node.hidden, true);
  view.show(H2S);
  assert.deepEqual(textOf(view.node), [S.CAMERA_SHOW]);
  assert.equal(asks.length, 0);
  for (const none of [{ ...H2S, camera: null }, { id: 'p1', name: 'x' }, null]) {
    view.show(none);
    assert.equal(view.node.hidden, true);
  }
});

test('a press takes a picture; it is shown with when it was taken and how old it grows', async () => {
  const { view, asks, clock, picture } = setUp();
  view.show(H2S);
  press(view, S.CAMERA_SHOW);
  assert.deepEqual(textOf(view.node), [S.CAMERA_TAKING, S.CAMERA_TAKE_NEW, S.CAMERA_CLOSE]);
  press(view, S.CAMERA_TAKE_NEW);          // off while one is taken
  assert.deepEqual(asks.map((a) => a.id), ['p1']);
  await asks[0].give(picture({ takenAt: clock.now() - 2000 }));
  const img = all(view.node).find((n) => n.tagName === 'IMG');
  assert.deepEqual([img.src, img.alt], ['data:image/jpeg;base64,A', 'Camera picture of Shop H2S']);
  assert.deepEqual(textOf(view.node), ['Taken at 7:59:58 pm', S.CAMERA_TAKE_NEW, S.CAMERA_CLOSE]);
  await clock.advance(58_000);
  assert.ok(textOf(view.node).includes('Taken at 7:59:58 pm, 1 min ago'));
  await clock.advance(60_000);
  assert.ok(textOf(view.node).includes('Taken at 7:59:58 pm, 2 min ago'));
});

test('a light that stayed off is said, and only then', async () => {
  for (const [light, said] of [['off', true], ['turned_on', false], ['as_it_was', false], [null, false]]) {
    const { view, asks, picture } = setUp();
    view.show(H2S);
    press(view, S.CAMERA_SHOW);
    await asks[0].give(picture({ light }));
    assert.equal(textOf(view.node).includes(S.CAMERA_LIGHT_OFF), said, String(light));
  }
});

test('a new picture takes the old one away at once, and a failure shows its report with Try again', async () => {
  const { view, asks, picture, clock } = setUp();
  view.show(H2S);
  press(view, S.CAMERA_SHOW);
  await asks[0].give(picture());
  press(view, S.CAMERA_TAKE_NEW);
  assert.ok(!all(view.node).some((n) => n.tagName === 'IMG'));
  await asks[1].give({ ok: false, report: REPORT });
  assert.deepEqual(textOf(view.node), [REPORT.message, REPORT.remedy, S.TRY_AGAIN, S.CAMERA_CLOSE]);
  assert.equal(clock.pending, 0);          // no age counted with no picture
  press(view, S.TRY_AGAIN);
  await asks[2].give(picture());
  assert.ok(all(view.node).some((n) => n.tagName === 'IMG'));
});

test('closed, given another printer or taken away: the picture goes, and an ask on its way is dropped', async () => {
  const ways = [
    ['Close the camera', (view) => press(view, S.CAMERA_CLOSE)],
    ['its place closes', (view) => view.close()],
    ['another printer', (view) => view.show(GARAGE)],
    ['its place goes', (view) => view.show(null)],
  ];
  for (const [what, way] of ways) {
    const { view, asks, picture, clock } = setUp();
    view.show(H2S);
    press(view, S.CAMERA_SHOW);
    way(view);
    assert.equal(asks[0].signal.aborted, true, what);
    await asks[0].give(picture());
    assert.ok(!all(view.node).some((n) => n.tagName === 'IMG'), what);
    view.show(H2S);
    press(view, S.CAMERA_SHOW);
    await asks[1].give(picture());
    assert.ok(all(view.node).some((n) => n.tagName === 'IMG'), what);
    way(view);
    assert.ok(!all(view.node).some((n) => n.tagName === 'IMG'), what);
    assert.equal(clock.pending, 0, what);
  }
});

test('a printer that stops naming its camera keeps the picture shown until it is closed', async () => {
  const { view, asks, picture } = setUp();
  view.show(H2S);
  press(view, S.CAMERA_SHOW);
  await asks[0].give(picture());
  view.show({ ...H2S, camera: null });
  assert.equal(view.node.hidden, false);
  assert.ok(all(view.node).some((n) => n.tagName === 'IMG'));
  view.close();
  view.show({ ...H2S, camera: null });
  assert.equal(view.node.hidden, true);
});

test('when a picture was taken is told to the second, in the browser\'s own time', () => {
  const at = Date.UTC(2026, 11, 23, 0, 12, 7);
  assert.equal(takenLine(at, at + 59_999, 480), 'Taken at 4:12:07 pm');
  assert.equal(takenLine(at, at + 65 * 60_000, 480), 'Taken at 4:12:07 pm, 1 h 5 min ago');
});
