// The check on the Settings step (src/settings-watch.js; the profiles design's details, "The check
// on the Settings step"): the profile's changes, the plate's on top, sent for the printer type and
// nozzle whenever they or the profile change on the Settings step; a refused change's amber line
// holding Next until another printer, nozzle or profile is chosen; a slice service that does not
// answer leaving Next on; an answer overtaken by a newer choice never shown. Also "None of this
// Onshape group's filaments fits …" holding Next, and the page's lines catalog_lost_shown (once a
// page load and Onshape group) and printer_type_none (once a printer, nozzle and reason).
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createSettingsWatch } from '../src/settings-watch.js';
import { createStore } from '../src/state.js';
import { settle } from './fakes/clock.js';

const A1 = { printer: 'Bambu Lab A1 0.4 nozzle', nozzle_flow: 'standard' };
const H2S = { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' };
const CATALOG = [
  { name: 'Bambu Lab A1 0.4 nozzle', nozzle_flow: 'standard', model: 'Bambu Lab A1', nozzle_diameter_mm: 0.4, offered: true },
  { name: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow', model: 'Bambu Lab H2S', nozzle_diameter_mm: 0.6, offered: true },
];
const TABLE = {
  settings: [{ name: 'outer_wall_acceleration', label: 'Outer wall acceleration', unit: 'mm/s²', section: 'Speed', group: 'Acceleration' }],
  filament_settings: [{ name: 'nozzle_temperature', label: 'Nozzle temperature', unit: '°C' }],
  catalog: { printers: CATALOG },
};
const ENTRIES = {
  filaments: [{ alias: 'Generic PETG', profiles: [{ name: 'Generic PETG @BBL', fits: [A1, H2S] }] }],
  layers: {}, process_values: {}, lost: { printers: [], filaments: [] },
};
const profile = (id, name, printer) => ({ id, name, layers: 'medium', printer: printer.printer, nozzle_flow: printer.nozzle_flow, filament: 'x', process: 'y' });
const configuration = (printer) => ({
  download_printers: [],
  filaments: [{ id: 'dpetg', name: 'PETG', catalog_filament: 'Generic PETG', profiles: [profile('dpetgstruct', 'Structural', printer), profile('dpetgmount', 'Mount', printer)] }],
});
const REFUSED = {
  problems: [{
    path: 'x', printer: 'Bambu Lab A1 0.4 nozzle', nozzle_flow: 'standard', setting: 'outer_wall_acceleration', value: '20000', limit: '12000',
    report: { code: 'slice.setting_past_printer_limit' },
  }],
};
const LINE = 'Structural sets Outer wall acceleration to 20000 mm/s². A Bambu Lab A1 takes at most 12000 mm/s². Choose another nozzle or profile.';

function fakeApi() {
  const calls = [];
  return {
    calls,
    post(path, { json }) {
      return new Promise((resolve) => { calls.push({ path, json, resolve }); });
    },
  };
}

function page({ changes = { outer_wall_acceleration: '20000', nozzle_temperature: '250' }, api = fakeApi(), sliceFor = A1, step = 'settings' } = {}) {
  const store = createStore();
  const lines = [];
  store.set({
    step, group: 'g1', settingsTable: TABLE, catalogEntries: ENTRIES, configuration: configuration(sliceFor),
    plate: { filament: 'PETG', profile: 'Structural', filamentId: 'dpetg', profileId: 'dpetgstruct', sliceFor, target: { printer: 'p1', name: 'Shop A1' }, changes: [] },
  });
  const watch = createSettingsWatch({ store, api, changes: () => changes, report: (what, fields) => lines.push([what, fields]) });
  return { store, api, watch, lines };
}

test('the profile\'s changes are sent for the printer type and nozzle, the plate\'s filament changes apart', async () => {
  const p = page();
  assert.equal(p.api.calls.length, 1);
  assert.equal(p.api.calls[0].path, '/api/profiles/check');
  assert.deepEqual(p.api.calls[0].json, {
    printer: 'Bambu Lab A1 0.4 nozzle', nozzle_flow: 'standard', config_filament_id: 'dpetg', config_profile_id: 'dpetgstruct',
    plate_overrides: { outer_wall_acceleration: '20000' }, plate_filament_overrides: { nozzle_temperature: '250' },
  });
});

test('a refused change shows its amber line and holds Next; another nozzle that passes clears both', async () => {
  const p = page();
  p.api.calls[0].resolve({ ok: true, status: 200, body: REFUSED });
  await settle();
  assert.equal(p.watch.line(), LINE);
  assert.equal(p.store.get().settingsHeld, LINE);
  p.store.set({ configuration: configuration(H2S), plate: { sliceFor: H2S } });
  assert.equal(p.api.calls.length, 2);
  assert.equal(p.watch.line(), null, 'the line goes with the choice it was about');
  p.api.calls[1].resolve({ ok: true, status: 200, body: { problems: [] } });
  await settle();
  assert.equal(p.store.get().settingsHeld, null);
});

test('another profile asks again; an answer overtaken by it is never shown', async () => {
  const p = page();
  p.store.set({ plate: { profile: 'Mount', profileId: 'dpetgmount' } });
  assert.equal(p.api.calls.length, 2);
  p.api.calls[0].resolve({ ok: true, status: 200, body: REFUSED });
  await settle();
  assert.equal(p.watch.line(), null);
  p.api.calls[1].resolve({ ok: true, status: 200, body: { problems: [] } });
  await settle();
  assert.equal(p.store.get().settingsHeld, null);
});

test('a slice service that does not answer leaves Next on', async () => {
  const p = page();
  p.api.calls[0].resolve({ ok: false, status: 503, report: { code: 'front.slice_unreachable', message: 'm', remedy: 'r' } });
  await settle();
  assert.equal(p.watch.line(), null);
  assert.equal(p.store.get().settingsHeld, null);
});

test('nothing is asked off the Settings step, nor again for the same choice; showing the step asks', async () => {
  const p = page({ step: 'layout' });
  assert.equal(p.api.calls.length, 0);
  p.store.set({ step: 'settings' });
  assert.equal(p.api.calls.length, 1);
  p.store.set({ advanced: true });
  assert.equal(p.api.calls.length, 1);
});

test('with no api the step asks nothing and holds nothing for a change', () => {
  const store = createStore();
  store.set({ step: 'settings', settingsTable: TABLE, catalogEntries: ENTRIES, configuration: configuration(A1), plate: { filament: 'PETG', profile: 'Structural', filamentId: 'dpetg', profileId: 'dpetgstruct', sliceFor: A1 } });
  const watch = createSettingsWatch({ store, changes: () => ({}) });
  assert.equal(watch.line(), null);
  assert.equal(store.get().settingsHeld, null);
});

test('no filament that fits holds Next with its sentence', () => {
  const p = page({ changes: {} });
  p.store.set({ catalogEntries: { ...ENTRIES, filaments: [{ alias: 'Generic PETG', profiles: [{ name: 'g', fits: [H2S] }] }] } });
  assert.equal(p.store.get().settingsHeld, "None of the filaments in this configuration fits Shop A1. Add one with Add a filament in the configuration.");
});

test('catalog_lost_shown is written once a page load and Onshape group; printer_type_none once a printer, nozzle and reason', () => {
  const p = page({ changes: {} });
  const lost = { ...ENTRIES, lost: { printers: [], filaments: ['Old CF'] } };
  p.store.set({ catalogEntries: lost });
  p.store.set({ catalogEntries: { ...lost } });
  const a1hf = { id: 'p7', name: 'Shop A1', state: 'free', model: 'Bambu Lab A1', model_standing: 'seen', nozzle: { diameter_mm: 0.4, flow: 'high_flow' }, nozzles: [] };
  p.store.set({ printers: { printers: [a1hf], connectors: [], additions: [], removed: [], answeredAt: 0 } });
  p.store.set({ printers: { printers: [a1hf], connectors: [], additions: [], removed: [], answeredAt: 1 } });
  assert.deepEqual(p.lines, [
    ['catalog_lost_shown', { lost: { printers: [], filaments: ['Old CF'] } }],
    ['printer_type_none', { printer: 'p7', model: 'Bambu Lab A1', diameter_mm: 0.4, flow: 'high_flow', reason: 'nozzle_not_in_catalog' }],
  ]);
  p.store.set({ group: 'g2', catalogEntries: { ...lost } });
  assert.equal(p.lines.filter(([what]) => what === 'catalog_lost_shown').length, 2);
});
