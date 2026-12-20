// The seam of an open plate when the configuration changes (src/opening.js, unit 3A; the editing
// design's "A plate that is open"), with the two rules given by the test, as unit 3W5 will write them
// in configuration.js: a newer configuration held back while the rule says it waits, the store's
// `configurationWaiting` naming it; taken by takeWaiting() (Slice again) or by a change of the store
// the rule names; a read after the user's own save taking it at once, even when that read follows
// one already in flight; and the rules as landed (configuration.js) keeping stage 2's behaviour:
// every newer configuration taken at once. On the fake front server and the fake clock.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { takesWaiting, waitsForSlice } from '../src/configuration.js';
import { openWizard } from '../src/opening.js';
import { createStore } from '../src/state.js';
import { createStorage } from '../src/storage.js';
import { FakeClock, settle } from './fakes/clock.js';
import { FakeFrontServer, VERSION, builtInDefaultAnswer, example, steps } from './fakes/front_server.js';
import { FakeLocks, FakeRecords, FakeTab } from './fakes/storage.js';

const ME = example('wizard-front/me.json');

function newer(revision) {
  const body = builtInDefaultAnswer(ME.groups[0].name);
  body.configuration.filaments.push({ id: 'x7m2k9qa', name: 'Teal PLA', catalog_filament: 'Generic PLA', profiles: [{ id: 'q2w8e4rt', name: 'Standard', purpose: 'everyday parts', layers: 'medium', overrides: {}, filament_overrides: {} }] });
  return { ...body, revision };
}
const names = (store) => store.get().configuration.filaments.map((f) => f.name);

async function openPage({ waiting } = {}) {
  const server = new FakeFrontServer();
  const clock = new FakeClock();
  const store = createStore();
  const panel = { notify: () => {}, onReloadConfiguration(listener) { this.reload = listener; } };
  const api = createApi({ transport: server.transport, clock, version: VERSION, currentGroup: () => store.get().group, random: () => 0.5 });
  const storage = createStorage({ openRecords: () => new FakeRecords().open(), locks: new FakeLocks().forTab('A'), tab: new FakeTab(), clock, newId: () => 'plate-1', report: () => {} });
  const opened = await openWizard({ api, store, panel, storage, clock, random: () => 0.5, version: VERSION, doc: null, ...(waiting ? { waiting } : {}) });
  return { server, store, panel, opened };
}

// The rules 3W5 is to write, played by the test: wait while `sliced`, take on a move to the Parts step.
const rules = { waitsForSlice: (state) => state.sliced === true, takesWaiting: (state, before) => state.step !== before.step && state.step === 'parts' };

test('as landed, the rules wait for nothing: a newer configuration is taken at once, as on the page of stage 2', async () => {
  assert.equal(waitsForSlice({ sliced: true }), false);
  assert.equal(takesWaiting({ step: 'parts' }, { step: 'send' }), false);
  const page = await openPage();
  page.store.set({ sliced: true });
  page.server.script('GET', '/api/configuration', steps.answer(200, newer('r2')));
  await page.panel.reload();
  assert.ok(names(page.store).includes('Teal PLA'));
  assert.equal(page.store.get().configurationWaiting, null);
});

test('a newer configuration waits while the rule says so, and Slice again (takeWaiting) takes it', async () => {
  const page = await openPage({ waiting: rules });
  page.store.set({ sliced: true });
  page.server.script('GET', '/api/configuration', steps.answer(200, newer('r2')), steps.answer(200, newer('r2')));
  await page.panel.reload();
  assert.equal(names(page.store).includes('Teal PLA'), false);
  assert.deepEqual(page.store.get().configurationWaiting, { revision: 'r2', default_version: newer('r2').default_version });
  let told = 0;
  page.store.subscribe(() => { told += 1; });
  await page.panel.reload();
  assert.equal(told, 0, 'the same newer configuration read again changes nothing');
  assert.equal(await page.opened.takeWaiting(), true);
  assert.ok(names(page.store).includes('Teal PLA'));
  assert.equal(page.store.get().configurationWaiting, null);
  assert.equal(await page.opened.takeWaiting(), false, 'nothing waits any more');
});

test('a change of the store the rule names takes the configuration waiting', async () => {
  const page = await openPage({ waiting: rules });
  page.store.set({ sliced: true, step: 'send' });
  await settle();
  // (the move's own read finds the same newer configuration)
  page.server.script('GET', '/api/configuration', steps.answer(200, newer('r2')), steps.answer(200, newer('r2')));
  await page.panel.reload();
  assert.equal(names(page.store).includes('Teal PLA'), false);
  page.store.set({ step: 'parts' });
  await settle();
  assert.ok(names(page.store).includes('Teal PLA'));
  assert.equal(page.store.get().configurationWaiting, null);
});

test('the user\'s own save is taken at once, even behind a read already in flight', async () => {
  const page = await openPage({ waiting: rules });
  page.store.set({ sliced: true });
  page.server.script('GET', '/api/configuration', steps.hold(), steps.answer(200, newer('r3')));
  const first = page.panel.reload();
  await settle();
  const own = page.panel.reload({ ownSave: true });
  page.server.made('GET', '/api/configuration').at(-1).held.release(steps.answer(200, newer('r2')));
  await first;
  assert.deepEqual(page.store.get().configurationWaiting, { revision: 'r2', default_version: newer('r2').default_version }, 'the read begun before the save waits');
  await own;
  assert.equal(page.store.get().configurationWaiting, null);
  assert.ok(names(page.store).includes('Teal PLA'));
});

test('the configuration held read again clears one waiting', async () => {
  const page = await openPage({ waiting: rules });
  page.store.set({ sliced: true });
  page.server.script('GET', '/api/configuration', steps.answer(200, newer('r2')));
  await page.panel.reload();
  assert.notEqual(page.store.get().configurationWaiting, null);
  await page.panel.reload();
  assert.equal(page.store.get().configurationWaiting, null);
});
