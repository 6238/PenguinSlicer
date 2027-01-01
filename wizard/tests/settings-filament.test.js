// The plate's filament changes beside its other changes, without a window (src/settings.js; profiles an
// Onshape group makes for itself, details' "What a user sees: the wizard"): the table's
// filament_settings as settings of the Filament tab, a filament setting's profile value (the
// profile's filament change for the nozzle's flow, else the filament values' answer for that flow,
// heard for the plate's catalog filament, printer type and flow only), "nil" taken where the entry
// allows it, the change details' line of a filament setting, the counts by kind, the plate's changes
// split into its print and filament changes, a stored change of neither kind dropped, and the plate
// moved to a saved profile with no changes left.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createSettings, formatValue, readSetting, splitChanges } from '../src/settings.js';
import { createStore } from '../src/state.js';
import { createStorage } from '../src/storage.js';
import { FakeClock } from './fakes/clock.js';
import { example } from './fakes/front_server.js';
import { FakeLocks, FakeRecords, FakeTab } from './fakes/storage.js';

const TABLE = example('settings-table-2.json');
const VALUES = example('slice-http/filament-values.json');
const ME = example('wizard-front/me.json');
const H2S = { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' };
const KEY = JSON.stringify([TABLE.orca_version, 'Generic PETG', H2S.printer, H2S.nozzle_flow]);

// A configuration worked out for the H2S's 0.6 mm High Flow nozzle (configuration.js's
// resolveConfiguration's form): Structural sets the fan, Warm the nozzle temperature for this flow.
const profile = (id, name, extra = {}) => ({
  id, name, purpose: 'p', layers: 'medium', printer: H2S.printer, nozzle_flow: H2S.nozzle_flow, filament: 'Generic PETG @BBL H2S', process: 'x', overrides: {}, filament_overrides: {}, ...extra,
});
const CONFIGURATION = {
  printer: H2S.printer, nozzle_flow: H2S.nozzle_flow, download_printers: [],
  filaments: [{ id: 'dpetg', name: 'PETG', catalog_filament: 'Generic PETG', profiles: [
    profile('dpetgstruct', 'Structural', { filament_overrides: { fan_max_speed: '50' } }),
    profile('k1warm01', 'Warm', { filament_overrides: { nozzle_temperature: '260' } }),
  ] }],
};

async function openPage({ stored = null } = {}) {
  const store = createStore();
  const records = new FakeRecords();
  let n = 0;
  const storage = createStorage({ openRecords: () => records.open(), locks: new FakeLocks().forTab('A'), tab: new FakeTab(), clock: new FakeClock(), newId: () => `plate-${(n += 1)}`, report: () => {} });
  const settings = createSettings({ store, storage });
  const { plate, group } = await storage.begin({ user: ME.user.id, configurations: ME.groups });
  if (stored) storage.update({ settings: { ...plate.settings, changes: stored } });
  store.set({ user: ME.user, groups: ME.groups, group, plateId: plate.plate_id, step: 'settings' });
  store.set({ configuration: CONFIGURATION, settingsTable: TABLE, plate: { filament: 'PETG', filamentFull: 'PETG', profile: 'Structural', filamentId: 'dpetg', profileId: 'dpetgstruct', sliceFor: H2S } });
  await settings.resume();
  await storage.written();
  return { store, storage, settings };
}

test('a filament setting is a setting of the Filament tab, in its sections and setting groups', async () => {
  const { settings } = await openPage();
  assert.equal(settings.entry('nozzle_temperature').label, 'Other layers');
  assert.equal(settings.kindOf('nozzle_temperature'), 'filament');
  assert.equal(settings.kindOf('wall_loops'), 'print');
  assert.equal(settings.kindOf('no_such_setting'), null);
  assert.deepEqual(settings.sections('filament').map((s) => [s.section, s.groups.map((g) => g.group)]),
    [['Filament', ['Basic information', 'Print temperature']], ['Cooling', ['Part cooling fan']], ['Setting Overrides', ['Retraction']]]);
  assert.deepEqual(settings.sections().map((s) => s.section), ['Quality', 'Strength', 'Support']);
});

test('a filament setting\'s profile value is the profile\'s change for the flow, else the answer\'s for the plate\'s key only', async () => {
  const { settings } = await openPage();
  assert.equal(settings.filamentKey(), KEY);
  assert.equal(settings.profileValue('fan_max_speed'), '50', 'Structural\'s own filament change');
  assert.equal(settings.profileValue('nozzle_temperature'), undefined, 'no answer heard yet');
  settings.setFilamentValues(JSON.stringify(['2.4.2', 'Generic PLA', H2S.printer, H2S.nozzle_flow]), VALUES);
  assert.equal(settings.profileValue('nozzle_temperature'), undefined, 'an answer for another catalog filament is not this plate\'s');
  settings.setFilamentValues(KEY, { ...VALUES, values: { ...VALUES.values, nozzle_temperature: ['240', '255'] } });
  assert.equal(settings.profileValue('nozzle_temperature'), '255', 'the High Flow variant\'s');
  assert.equal(settings.profileValue('fan_max_speed'), '50');
  assert.equal(settings.value('filament_diameter'), '1.75');
});

test('a filament change equal to the profile\'s value is no change, and "nil" is taken only where the entry allows it', async () => {
  const { settings } = await openPage();
  settings.setFilamentValues(KEY, VALUES);
  assert.deepEqual(settings.set('nozzle_temperature', '255'), { ok: true, value: '255' });
  assert.deepEqual(settings.changes(), []);
  assert.equal(settings.set('nozzle_temperature', '250').ok, true);
  assert.equal(settings.set('filament_wipe', 'nil').ok, true);
  assert.equal(settings.set('fan_max_speed', 'nil').ok, false);
  assert.deepEqual(settings.changes(), [{ name: 'nozzle_temperature', value: '250' }, { name: 'filament_wipe', value: 'nil' }]);
  assert.deepEqual(readSetting(TABLE.filament_settings[4], 'nil', null), { ok: true, value: 'nil' });
  assert.equal(readSetting(TABLE.filament_settings[4], 'NIL', null).ok, false);
});

test('the change details\' line of a filament setting is marked as one, by its full name, with Orca\'s unit as °C', async () => {
  const { store, settings } = await openPage();
  settings.setFilamentValues(KEY, VALUES);
  settings.set('nozzle_temperature', '250');
  settings.set('wall_loops', '6');
  await Promise.resolve();
  assert.deepEqual(store.get().plate.changes, [
    { name: 'nozzle_temperature', section: 'Filament', label: 'Other layers', value: '250 °C', profile: '255 °C', filament: true },
    { name: 'wall_loops', section: 'Strength', label: 'Walls', value: '6', profile: '' },
  ]);
  // the real table's unit, ℃, reads as °C
  assert.equal(formatValue({ kind: 'number', number_form: 'integer', unit: '℃' }, '240'), '240 °C');
});

test('the counts tell each tab\'s changes apart, and the changes split into print and filament changes', async () => {
  const { settings } = await openPage();
  settings.setFilamentValues(KEY, VALUES);
  settings.set('nozzle_temperature', '250');
  settings.set('fan_max_speed', '70');
  settings.set('wall_loops', '6');
  assert.equal(settings.changedIn((e, kind) => kind === 'filament'), 2);
  assert.equal(settings.changedIn((e, kind) => kind === 'print' && e.section === 'Strength'), 1);
  assert.deepEqual(settings.split(), { overrides: { wall_loops: '6' }, filament_overrides: { nozzle_temperature: '250', fan_max_speed: '70' } });
  assert.deepEqual(splitChanges({ wall_loops: '6', fan_max_speed: '70' }, null), { overrides: { wall_loops: '6', fan_max_speed: '70' }, filament_overrides: {} },
    'with no table of format 2 every change is a print change, as before');
});

test('a stored change of neither kind is dropped on opening; a stored filament change is kept', async () => {
  const { storage, settings } = await openPage({ stored: { nozzle_temperature: '250', pressure_advance_gone: '0.02', wall_loops: '6' } });
  assert.deepEqual(settings.changes(), [{ name: 'nozzle_temperature', value: '250' }, { name: 'wall_loops', value: '6' }]);
  await storage.written();
  assert.deepEqual(storage.plate().settings.changes, { nozzle_temperature: '250', wall_loops: '6' });
});

test('the plate moves to a saved profile by its id with no changes left, even before the configuration holds it', async () => {
  const { store, storage, settings } = await openPage();
  settings.set('wall_loops', '6');
  settings.useProfile({ filamentId: 'dpetg', profileId: 'k1warm01', name: 'Warm' });
  assert.deepEqual(settings.changes(), []);
  assert.equal(store.get().plate.profile, 'Warm');
  assert.equal(store.get().plate.profileId, 'k1warm01');
  settings.set('wall_loops', '5');
  settings.useProfile({ filamentId: 'dpetg', profileId: 'n3wprof1', name: 'Low fan' });
  assert.equal(store.get().plate.profileId, 'n3wprof1');
  assert.deepEqual(settings.changes(), []);
  await storage.written();
  assert.equal(storage.plate().settings.config_profile_id, 'n3wprof1');
  assert.equal(storage.plate().settings.profile, 'Low fan');
  assert.deepEqual(storage.plate().settings.changes, {});
  // the same profile again (Replace): the changes go, the profile stays
  settings.set('wall_loops', '5');
  settings.useProfile({ filamentId: 'dpetg', profileId: 'n3wprof1', name: 'Low fan' });
  assert.deepEqual(settings.changes(), []);
});
