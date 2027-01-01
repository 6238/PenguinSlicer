// The build plate (src/build-plate.js; docs/specs/2027-01-01-build-plate-design.md): the ones offered,
// the one chosen and kept for each printer, one that goes and what the Settings step says of it, the
// summary's and the Send step's words.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { buildPlateField, buildPlateOf, chooseBuildPlate, createBuildPlate, offeredBuildPlates, otherPrinterLine } from '../src/build-plate.js';
import { nozzleLinesOf } from '../src/send-choice.js';
import { summaryModel } from '../src/panel/summary.js';
import { createStore } from '../src/state.js';

const row = (model, buildPlates) => ({ name: `${model} 0.4 nozzle`, nozzle_flow: 'standard', model, nozzle_diameter_mm: 0.4, offered: true, ...(buildPlates ? { build_plates: buildPlates } : {}) });
const ALL = ['textured_plate', 'hot_plate', 'eng_plate', 'cool_plate', 'textured_cool_plate', 'supertack_plate'];
const H2S_TAKES = ['textured_plate', 'hot_plate', 'eng_plate', 'supertack_plate'];
const CATALOG = [row('Bambu Lab H2S', H2S_TAKES), row('Bambu Lab P1P', ALL), row('Prusa MK4S')];
const type = (model) => ({ printer: `${model} 0.4 nozzle`, nozzle_flow: 'standard' });
const [H2S, P1P, PRUSA] = ['Bambu Lab H2S', 'Bambu Lab P1P', 'Prusa MK4S'].map(type);
const TYPES = { h2s: H2S, p1p: P1P, prusa: PRUSA };
// as the slice service gives Orca's: PETG not on Cool, PLA not on Engineering, ABS not on Cool SuperTack
const PLATES = {
  PETG: { textured_plate: [70, 70], hot_plate: [70, 70], eng_plate: [70, 70], cool_plate: [0, 0], supertack_plate: [70, 70] },
  PLA: { textured_plate: [55, 55], hot_plate: [55, 55], eng_plate: [0, 0], cool_plate: [35, 35], supertack_plate: [45, 45] },
  ABS: { textured_plate: [90, 90], hot_plate: [90, 90], eng_plate: [90, 90], cool_plate: [0, 0], supertack_plate: [0, 0] },
};
const ENTRIES = { filaments: Object.entries(PLATES).map(([alias, plates]) => ({ alias, profiles: [{ name: `${alias} @BBL`, fits: [H2S, P1P, PRUSA], build_plates: plates }] })) };
const configurationFor = (filamentOverrides = {}) => ({
  filaments: Object.keys(PLATES).map((name) => ({ id: name, name, catalog_filament: name, profiles: [{ id: `${name}1`, name: 'Structural', filament: `${name} @BBL`, filament_overrides: filamentOverrides }] })),
});

const offered = (t, filament, overrides) => offeredBuildPlates({ catalogPrinters: CATALOG, entries: ENTRIES, type: t, filament: `${filament} @BBL`, overrides });

test('the build plates offered are those the printer takes and the filament has temperatures for', () => {
  assert.deepEqual(offered(H2S, 'PETG'), H2S_TAKES);
  assert.deepEqual(offered(P1P, 'PLA'), ['textured_plate', 'hot_plate', 'cool_plate', 'supertack_plate']);
  assert.deepEqual(offered(P1P, 'PETG'), H2S_TAKES);
  assert.deepEqual(offered(P1P, 'ABS'), ['textured_plate', 'hot_plate', 'eng_plate']);
  // no list: a Prusa, or a slice service of before
  assert.equal(offered(PRUSA, 'PLA'), null);
});

test('the filament changes of the profile and the plate count: a 0 takes a build plate away, both temperatures bring one', () => {
  assert.deepEqual(offered(P1P, 'ABS', { eng_plate_temp: '0', cool_plate_temp: '35', cool_plate_temp_initial_layer: '35' }), ['textured_plate', 'hot_plate', 'cool_plate']);
  assert.deepEqual(offered(P1P, 'ABS', { textured_cool_plate_temp: '40' }), ['textured_plate', 'hot_plate', 'eng_plate']);
  assert.deepEqual(offered(P1P, 'ABS', { textured_plate_temp_initial_layer: '0' }), ['hot_plate', 'eng_plate']);
});

// The page with the plate's target on a printer, and its storage in memory.
async function page({ printer = 'h2s', stored = null, remembered = {}, step = 'settings', filament = 'PETG' } = {}) {
  const store = createStore();
  const saved = { plate: { settings: { changes: {} }, ...(stored === 'before' ? {} : { build_plate: stored }) }, remembered };
  const notices = [];
  const storage = {
    plate: () => saved.plate,
    buildPlate: () => (saved.plate.build_plate === undefined ? 'textured_plate' : saved.plate.build_plate),
    update: (patch) => { Object.assign(saved.plate, patch); },
    buildPlates: async () => saved.remembered,
    setBuildPlates: (v) => { saved.remembered = v; },
  };
  const on = (id) => ({ target: { printer: id, name: id.toUpperCase(), model: TYPES[id].printer }, sliceFor: TYPES[id] });
  const go = (id) => store.set({ plate: on(id), configurationFor: TYPES[id] });
  store.set({
    step, plateId: 'a', group: 'g', configurationOf: 'g', configurations: [{ id: 'g', name: 'G' }], catalogEntries: ENTRIES, configuration: configurationFor(),
    configurationFor: TYPES[printer], settingsTable: { catalog: { printers: CATALOG } },
    plate: { filament, filamentId: filament, profile: 'Structural', profileId: `${filament}1`, nozzle: { diameter_mm: 0.4, flow: 'standard' }, ...on(printer) },
  });
  await createBuildPlate({ store, storage, notify: (m) => notices.push(m) }).start();
  return {
    store, saved, notices, go,
    word: () => buildPlateOf(store.get()),
    line: () => buildPlateField(store.get()).line,
    pick: (word) => store.set(chooseBuildPlate(store.get(), word)),
    filament: (name) => store.set({ plate: { filament: name, filamentId: name, profileId: `${name}1` } }),
  };
}

test('a new plate starts on Textured PEI, and a plate stored before build plates stays on it', async () => {
  const fresh = await page();
  assert.equal(fresh.word(), 'textured_plate');
  assert.equal(fresh.saved.plate.build_plate, 'textured_plate');
  const older = await page({ stored: 'before', remembered: { 'printer/h2s': 'hot_plate' } });
  assert.equal(older.word(), 'textured_plate');
  const own = await page({ stored: 'eng_plate', remembered: { 'printer/h2s': 'hot_plate' } });
  assert.equal(own.word(), 'eng_plate');
  assert.deepEqual(buildPlateField(own.store.get()).rows.map((r) => r.label), ['Textured PEI', 'Smooth PEI or High Temp', 'Engineering', 'Cool SuperTack']);
});

test('the last pick of each printer comes back with the printer, and on a new plate', async () => {
  const p = await page();
  p.pick('hot_plate');
  assert.deepEqual([p.word(), p.saved.plate.build_plate], ['hot_plate', 'hot_plate']);
  p.go('p1p');
  assert.equal(p.word(), 'textured_plate');
  p.pick('eng_plate');
  p.go('h2s');
  assert.equal(p.word(), 'hot_plate');
  assert.equal(p.line(), null);
  assert.deepEqual(p.saved.remembered, { 'printer/h2s': 'hot_plate', 'printer/p1p': 'eng_plate' });
  p.saved.plate = { settings: { changes: {} }, build_plate: null };
  p.store.set({ plateId: 'b' });
  assert.equal(p.word(), 'hot_plate');
});

test('a filament that does not go on the build plate chosen: Textured PEI, said until the next change, and not remembered', async () => {
  const p = await page({ printer: 'p1p', filament: 'PLA' });
  p.pick('cool_plate');
  p.filament('PETG');
  assert.equal(p.word(), 'textured_plate');
  assert.equal(p.line(), 'PETG cannot be printed on the Cool build plate. Textured PEI is chosen.');
  assert.deepEqual(p.saved.remembered, { 'printer/p1p': 'cool_plate' });
  assert.deepEqual(p.notices, []);                 // the Settings step says it
  p.pick('hot_plate');
  assert.equal(p.line(), null);
  p.filament('ABS');
  assert.equal(p.word(), 'hot_plate');
});

test('a printer that does not take the build plate chosen says so, as does one remembered that the filament lost', async () => {
  const p = await page({ printer: 'p1p', filament: 'PLA', remembered: { 'printer/h2s': 'supertack_plate' } });
  p.pick('cool_plate');
  p.go('h2s');
  assert.equal(p.word(), 'supertack_plate');
  assert.equal(p.line(), 'H2S does not take the Cool build plate. Cool SuperTack is chosen.');
  p.go('p1p');
  p.pick('hot_plate');
  p.filament('ABS');
  p.go('h2s');
  assert.equal(p.word(), 'textured_plate');
  assert.equal(p.line(), 'ABS cannot be printed on the Cool SuperTack build plate. Textured PEI is chosen.');
});

test('a temperature set to 0 takes the build plate away, Textured PEI too, and the line goes when it is back', async () => {
  const p = await page();
  const change = (changes) => { p.saved.plate.settings.changes = changes; p.store.set({ plate: { changes: Object.entries(changes) } }); };
  change({ textured_plate_temp: '0' });
  assert.equal(p.word(), 'hot_plate');
  assert.equal(p.line(), 'PETG cannot be printed on the Textured PEI build plate. Smooth PEI or High Temp is chosen.');
  change({});
  assert.equal(p.line(), null);
});

test('away from the Settings step a build plate that goes is a notification', async () => {
  const p = await page({ stored: 'supertack_plate', step: 'layout' });
  p.filament('ABS');
  assert.deepEqual(p.notices, [{ kind: 'warn', what: 'ABS cannot be printed on the Cool SuperTack build plate.', todo: 'Textured PEI is chosen.', key: 'build-plate' }]);
});

test('on the Send step another printer keeps the build plate sliced for, and Go back brings the one before', async () => {
  const p = await page({ stored: 'hot_plate', step: 'send', remembered: { 'printer/p1p': 'eng_plate' } });
  const { buildPlate, buildPlateFor } = p.store.get().plate;
  p.go('p1p');
  assert.equal(p.word(), 'hot_plate');
  p.store.set({ step: 'layout' });
  assert.equal(p.word(), 'hot_plate');
  p.store.set({ plate: { target: { printer: 'h2s', name: 'H2S' }, sliceFor: H2S, buildPlate, buildPlateFor }, configurationFor: H2S });
  assert.equal(p.word(), 'hot_plate');
});

test('a printer with no list has no menu and names no build plate, and the one before comes back after it', async () => {
  const p = await page();
  p.pick('eng_plate');
  p.go('prusa');
  assert.equal(buildPlateField(p.store.get()), null);
  assert.equal(p.word(), null);
  p.go('h2s');
  assert.equal(p.word(), 'eng_plate');
});

test('the build plate waits until the configuration is worked out for the new printer type and nozzle', async () => {
  const p = await page({ filament: 'PLA', printer: 'p1p' });
  p.pick('cool_plate');
  p.store.set({ plate: { target: { printer: 'h2s', name: 'H2S' }, sliceFor: H2S } });
  assert.equal(p.saved.plate.build_plate, 'cool_plate');
  p.store.set({ configurationFor: H2S });
  assert.equal(p.saved.plate.build_plate, 'textured_plate');
});

test('the Send step says when the build plate sliced for does not go with another printer or its filament', async () => {
  const p = await page({ printer: 'p1p', filament: 'PLA', stored: 'cool_plate' });
  const line = (t, alias) => otherPrinterLine(p.store.get(), { type: t, name: 'Garage H2S', alias });
  assert.equal(line(H2S, 'PLA'), 'Garage H2S does not take the Cool build plate. Choose a build plate on the Settings step.');
  assert.equal(line(P1P, 'PETG'), 'PLA cannot be printed on the Cool build plate. Choose a build plate on the Settings step.');
  assert.equal(line(P1P, 'PLA'), null);
  assert.equal(line(PRUSA, 'PLA'), null);
});

test('the summary and the Send step name the build plate beside the nozzle, and none where there is no choice', () => {
  const nozzle = { diameter_mm: 0.4, flow: 'standard' };
  const plate = { parts: 1, instances: 1, changes: [], target: { printer: 'h2s', name: 'H2S' }, nozzle };
  assert.equal(summaryModel(plate, { buildPlate: 'textured_plate' }).third, 'H2S · 0.4 mm standard nozzle · Textured PEI');
  assert.equal(summaryModel(plate, { buildPlate: null }).third, 'H2S · 0.4 mm standard nozzle');
  const entry = { type: {}, model: 'Bambu Lab H2S' };
  assert.deepEqual(nozzleLinesOf(entry, nozzle, 'hot_plate').map((l) => l.text), ['Nozzle chosen: 0.4 mm standard', 'Build plate chosen: Smooth PEI or High Temp']);
  assert.equal(nozzleLinesOf(entry, nozzle).length, 1);
});
