// The Filament tab's values (src/panel/advanced-settings.js, createFilamentValues): asked once for each
// catalog filament, printer profile and flow, in one attempt that is never retried; the answer handed to
// the settings and kept for the page's life; a failure the tab's state until the next opening asks
// again.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createFilamentValues } from '../src/panel/advanced-settings.js';
import { settle } from './fakes/clock.js';
import { example } from './fakes/front_server.js';

const VALUES = example('slice-http/filament-values.json');
const KEY_A = JSON.stringify(['2.4.2', 'Generic PETG', 'Bambu Lab H2S 0.6 nozzle', 'high_flow']);
const KEY_B = JSON.stringify(['2.4.2', 'Generic PLA', 'Bambu Lab H2S 0.6 nozzle', 'high_flow']);

function page(answers) {
  const asked = [];
  const given = [];
  let key = KEY_A;
  const api = { get: (path, options) => { asked.push({ path, options }); return Promise.resolve(answers.shift()); } };
  const settings = { filamentKey: () => key, setFilamentValues: (k, body) => given.push(k) };
  let changes = 0;
  const values = createFilamentValues({ api, settings, onChange: () => { changes += 1; } });
  return { values, asked, given, moveTo: (k) => { key = k; }, changes: () => changes };
}

test('asked once a key in one attempt, the answer handed to the settings and kept', async () => {
  const p = page([{ ok: true, status: 200, body: VALUES }, { ok: true, status: 200, body: VALUES }]);
  assert.equal(p.values.need().status, 'asking');
  assert.deepEqual(p.asked[0].options, { single: true });
  assert.equal(p.asked[0].path, '/api/filament-values?alias=Generic%20PETG&printer=Bambu%20Lab%20H2S%200.6%20nozzle&nozzle_flow=high_flow');
  await settle();
  assert.equal(p.changes(), 1);
  assert.equal(p.values.need().status, 'ok');
  assert.deepEqual(p.given, [KEY_A]);
  p.moveTo(KEY_B);
  p.values.need();
  await settle();
  assert.equal(p.values.need().status, 'ok', 'the tab draws again once told, and hands the answer on');
  p.moveTo(KEY_A);
  assert.equal(p.values.need().status, 'ok');
  assert.equal(p.asked.length, 2, 'the first key\'s answer is kept, not asked again');
  assert.deepEqual(p.given, [KEY_A, KEY_B, KEY_A]);
});

test('a failure is shown until the next opening, which asks again', async () => {
  const p = page([{ ok: false, status: 503, report: { code: 'front.slice_unreachable' } }, { ok: true, status: 200, body: VALUES }]);
  p.values.need();
  await settle();
  assert.equal(p.values.need().status, 'failed');
  assert.equal(p.asked.length, 1);
  p.values.opening();
  p.values.need();
  await settle();
  assert.equal(p.values.need().status, 'ok');
  assert.equal(p.asked.length, 2);
});
