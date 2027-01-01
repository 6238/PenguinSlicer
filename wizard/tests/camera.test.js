// One camera picture asked for (src/camera.js) against the fake front server: the ask and the fetch,
// a picture still being taken, an id that is gone, when the picture was taken by the page's own
// clock, and what is told when there is none.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { createCamera, hasCamera } from '../src/camera.js';
import * as S from '../src/sentences.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer, example, printersExample, steps } from './fakes/front_server.js';

const PRINTER = 'p2179899153f1b1a3';
const ASK = `/api/printer/printers/${PRINTER}/pictures`;
const PICTURE = printersExample('printer-picture.json');
const FETCH = `${ASK}/${PICTURE.picture}`;
const UNKNOWN = steps.answer(404, printersExample('printer-picture-unknown.json'));

function setUp({ showable = async () => ({ url: 'data:image/jpeg;base64,DRAWN' }) } = {}) {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => example('wizard-front/me.json').groups[0].id, random: () => 0.5 });
  const lines = [];
  const asked = [];
  const camera = createCamera({ api, clock, decoder: { showable: (p) => { asked.push(p); return showable(p); } }, notShown: (l) => lines.push(l), configurationFor: () => 'home' });
  const made = () => server.requests.map((r) => `${r.method} ${r.path}`);
  return { clock, server, camera, lines, asked, made };
}

test('a picture is asked for, fetched and given with its id, its address and when it was taken', async () => {
  const { clock, server, camera, asked, made } = setUp();
  assert.deepEqual(await camera.takePicture(PRINTER), {
    ok: true, id: PICTURE.picture, url: 'data:image/jpeg;base64,DRAWN', takenAt: clock.now() - PICTURE.age_s * 1000, light: PICTURE.light,
  });
  assert.deepEqual(asked, [{ format: PICTURE.format, data: PICTURE.data }]);
  assert.deepEqual(made(), [`POST ${ASK}`, `GET ${FETCH}`]);
  // in the printer's own configuration, whichever is in use
  assert.deepEqual(server.requests.map((r) => r.headers['x-penguinslicer-group']), ['home', 'home']);
});

test('a picture still being taken is asked for again at once', async () => {
  const { clock, server, camera, made } = setUp();
  const taking = steps.answer(202, printersExample('printer-picture-taking.json'));
  server.script('GET', FETCH, taking, taking);
  assert.equal((await camera.takePicture(PRINTER)).ok, true);
  assert.equal(made().filter((m) => m === `GET ${FETCH}`).length, 3);
  assert.equal(clock.elapsed, 0);
});

test('an id that is gone is asked for anew by itself, once', async () => {
  const { server, camera, made } = setUp();
  server.script('GET', FETCH, UNKNOWN);
  assert.equal((await camera.takePicture(PRINTER)).ok, true);
  assert.equal(made().filter((m) => m === `POST ${ASK}`).length, 2);
  server.script('GET', FETCH, UNKNOWN, UNKNOWN);
  assert.deepEqual(await camera.takePicture(PRINTER), { ok: false, report: printersExample('printer-picture-unknown.json') });
  assert.equal(made().filter((m) => m === `POST ${ASK}`).length, 4);
});

test('a refusal is given as its error report, at the ask and at the fetch', async () => {
  const { server, camera, lines } = setUp();
  server.refusePrinters('POST', ASK, 'printer-camera-off.json');
  assert.deepEqual(await camera.takePicture(PRINTER), { ok: false, report: printersExample('printer-camera-off.json') });
  server.refusePrinters('GET', FETCH, 'printer-picture-failed.json');
  assert.deepEqual(await camera.takePicture(PRINTER), { ok: false, report: printersExample('printer-picture-failed.json') });
  assert.deepEqual(lines, []);
});

test('a picture that arrived and cannot be shown is said plainly, and told to the log by its id', async () => {
  for (const [reason, report] of [['browser', S.CAMERA_NOT_THIS_BROWSER], ['format', S.CAMERA_NOT_THIS_FORMAT], ['damaged', S.CAMERA_DAMAGED]]) {
    const { camera, lines } = setUp({ showable: async () => ({ reason }) });
    assert.deepEqual(await camera.takePicture(PRINTER), { ok: false, report });
    assert.deepEqual(lines, [{ printer: PRINTER, picture: PICTURE.picture, reason }]);
  }
});

test('an ask that is dropped asks no more', async () => {
  const { server, camera, made } = setUp();
  const controller = new AbortController();
  controller.abort();
  assert.deepEqual(await camera.takePicture(PRINTER, { signal: controller.signal }), { ok: false, report: S.CAMERA_NOT_FETCHED });
  assert.deepEqual(made(), []);
  assert.equal(server.requests.length, 0);
});

test('a printer has a camera when its printer object names one; one of a front server of before names none', () => {
  assert.equal(hasCamera({ id: PRINTER, camera: { can_ask: true, why: null } }), true);
  assert.equal(hasCamera({ id: PRINTER, camera: { can_ask: false, why: 'camera_off' } }), true);
  for (const none of [{ id: PRINTER, camera: null }, { id: PRINTER }, { camera: { can_ask: true } }, null]) assert.equal(hasCamera(none), false);
});
