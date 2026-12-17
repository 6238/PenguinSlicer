// The configuration worked out for the plate's target (src/opening.js with src/plate-target.js;
// several printers' details, "Which printer a plate starts on (the wizard)"; the wider profile
// catalog's details, "What a user sees"): the store holds the catalog entries; a change of the
// printer type and nozzle sliced for reads the catalog entries again when they lack its row of
// layers and works the configuration out for it, the plate's size following; and a plate whose
// filament no longer fits moves to the first that fits, saying so, but never on the Send step.
// The pages run on the fake front server and the fake clock.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { openWizard } from '../src/opening.js';
import { createStore } from '../src/state.js';
import { createStorage } from '../src/storage.js';
import { FakeClock, settle } from './fakes/clock.js';
import { FakeFrontServer, VERSION, catalogEntriesFor, steps } from './fakes/front_server.js';
import { FakeLocks, FakeRecords, FakeTab } from './fakes/storage.js';

const H2S_06 = { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' };
const X1C = { printer_type: { printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' } };
const STD4 = { diameter_mm: 0.4, flow: 'standard' };

async function openPage({ server = new FakeFrontServer() } = {}) {
  const clock = new FakeClock();
  const store = createStore();
  const notices = [];
  const panel = { notify: (n) => notices.push(n), onReloadConfiguration(listener) { this.reload = listener; } };
  const api = createApi({ transport: server.transport, clock, version: VERSION, currentGroup: () => store.get().group, random: () => 0.5 });
  const storage = createStorage({ openRecords: () => new FakeRecords().open(), locks: new FakeLocks().forTab('A'), tab: new FakeTab(), clock, newId: () => 'plate-1', report: () => {} });
  const opened = await openWizard({ api, store, panel, storage, clock, random: () => 0.5, version: VERSION, doc: null });
  const asked = () => server.made('POST', '/api/catalog/entries').map((r) => JSON.parse(String(r.body)).printers);
  return { server, store, notices, storage, opened, asked };
}

test('the page opens on the built-in default\'s printer type and nozzle, the catalog entries held in the store', async () => {
  const page = await openPage();
  const state = page.store.get();
  assert.deepEqual(state.plate.sliceFor, H2S_06);
  assert.deepEqual(page.asked(), [[H2S_06]]);
  assert.equal(state.configuration.printer, H2S_06.printer);
  assert.ok(Array.isArray(state.catalogEntries.filaments));
});

test('another printer type and nozzle reads the entries for it and works the configuration and the plate\'s size out for it', async () => {
  const page = await openPage();
  page.store.set({ plate: { target: X1C, nozzle: STD4 } });
  await settle();
  const state = page.store.get();
  assert.deepEqual(state.plate.sliceFor, { printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' });
  assert.deepEqual(page.asked().at(-1), [{ printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' }]);
  assert.equal(state.configuration.printer, 'Bambu Lab X1 Carbon 0.4 nozzle');
  assert.equal(state.configuration.filaments[0].profiles[0].nozzle_flow, 'standard');
  assert.deepEqual(state.printer.printable_area[2], [256, 256]);
});

test('while the entries for a new printer type are read, the configuration is said to be for the one before, and workedOut waits for them', async () => {
  const page = await openPage();
  assert.deepEqual(page.store.get().configurationFor, H2S_06);
  page.server.script('POST', '/api/catalog/entries', steps.hold());
  page.store.set({ plate: { target: X1C, nozzle: STD4 } });
  await settle();
  assert.deepEqual(page.store.get().configurationFor, H2S_06);
  let done = false;
  page.opened.workedOut().then(() => { done = true; });
  await settle();
  assert.equal(done, false);
  page.server.made('POST', '/api/catalog/entries').at(-1).held.release();
  await settle();
  assert.equal(done, true);
  assert.deepEqual(page.store.get().configurationFor, { printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' });
});

test('a printer type and nozzle whose row of layers the held entries carry is worked out without another read', async () => {
  const server = new FakeFrontServer();
  const both = catalogEntriesFor({ printers: [H2S_06], filaments: ['Generic PETG', 'Generic PLA'] });
  both.layers['Bambu Lab H2S 0.4 nozzle'] = { thin: 'a', medium: 'b', thick: 'c', thin_as_medium: false, thick_as_medium: false };
  server.script('POST', '/api/catalog/entries', steps.answer(200, both));
  const page = await openPage({ server });
  page.store.set({ plate: { target: { printer_type: { printer: 'Bambu Lab H2S 0.4 nozzle', nozzle_flow: 'standard' } }, nozzle: STD4 } });
  await settle();
  assert.equal(page.asked().length, 1);
  assert.equal(page.store.get().configuration.printer, 'Bambu Lab H2S 0.4 nozzle');
  assert.equal(page.store.get().configuration.filaments[0].profiles[0].process, 'b');
});

const X1C_REQUEST = { printers: [{ printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' }], filaments: ['Generic PETG', 'Generic PLA'] };

// The entries for an X1 Carbon on which PLA fits and PETG does not.
function plaOnly(request) {
  const entries = catalogEntriesFor(request);
  for (const f of entries.filaments) {
    if (f.alias === 'Generic PLA') f.profiles[0].fits.push({ printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' });
  }
  entries.layers['Bambu Lab X1 Carbon 0.4 nozzle'] = { thin: 'p', medium: 'p', thick: 'p', thin_as_medium: true, thick_as_medium: true };
  return entries;
}

test('a plate whose filament does not fit the new printer type moves to the first that fits, and says why', async () => {
  const page = await openPage();
  page.server.script('POST', '/api/catalog/entries', steps.answer(200, plaOnly(X1C_REQUEST)));
  page.store.set({ step: 'settings', plate: { target: X1C, nozzle: STD4 } });
  await settle();
  const { plate } = page.store.get();
  assert.equal(plate.filament, 'PLA');
  const told = page.notices.at(-1);
  assert.equal(told.what, 'Generic PETG cannot be printed on a Bambu Lab X1 Carbon.');
  assert.equal(told.todo, 'The parts now use PLA · Standard.');
});

test('on the Send step the filament never moves', async () => {
  const page = await openPage();
  page.server.script('POST', '/api/catalog/entries', steps.answer(200, plaOnly(X1C_REQUEST)));
  const before = page.store.get().plate.filament;
  page.store.set({ step: 'send', plate: { target: X1C, nozzle: STD4 } });
  await settle();
  assert.equal(page.store.get().plate.filament, before);
});
