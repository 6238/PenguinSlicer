// Reloading for a new version waits while a form of the configuration area has changes not saved
// (src/reloading.js; the editing design's "The configuration area": "The page never reloads itself
// while a form has changes not saved"). The area keeps `configDirty` in the store; neither moment
// (a move between steps, RELOAD_IDLE_S without input) reloads while it is true, and once the form is
// saved or left the idle moment is counted again from then.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { RELOAD_IDLE_S } from '../src/page-constants.js';
import { createReloader } from '../src/reloading.js';
import { createStore } from '../src/state.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer } from './fakes/front_server.js';

const OWN = '20261127T221405Z-ab12cd3';
const NEWER = '20261128T090000Z-ef45ab6';

function page() {
  const clock = new FakeClock();
  const server = new FakeFrontServer({ version: NEWER });
  const store = createStore();
  const api = createApi({ transport: server.transport, clock, version: OWN, random: () => 0.5 });
  const reloads = [];
  createReloader({
    api, clock, store, version: OWN, onInput: () => {},
    beforeReload: async () => true, reload: () => { reloads.push(clock.elapsed); },
  });
  return { clock, store, api, reloads };
}

test('no idle reload while a form has changes not saved; once it has none, one RELOAD_IDLE_S later', async () => {
  const p = page();
  p.store.set({ configOpen: true, configDirty: true });
  await p.api.get('/api/me');
  await p.clock.advance(RELOAD_IDLE_S * 1000 * 3);
  assert.deepEqual(p.reloads, []);
  p.store.set({ configDirty: false });
  await p.clock.advance(RELOAD_IDLE_S * 1000 - 1);
  assert.deepEqual(p.reloads, []);
  await p.clock.advance(1);
  assert.deepEqual(p.reloads, [RELOAD_IDLE_S * 1000 * 4]);
});

test('no reload at a move between steps while a form has changes not saved', async () => {
  const p = page();
  await p.api.get('/api/me');
  p.store.set({ configDirty: true });
  p.store.set({ step: 'settings' });
  await p.clock.advance(1);
  assert.deepEqual(p.reloads, []);
});

test('the area open with nothing changed does not hold the reload', async () => {
  const p = page();
  p.store.set({ configOpen: true, configDirty: false });
  await p.api.get('/api/me');
  await p.clock.advance(RELOAD_IDLE_S * 1000);
  assert.deepEqual(p.reloads, [RELOAD_IDLE_S * 1000]);
});
