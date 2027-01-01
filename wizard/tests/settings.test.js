// The Settings step's behaviour and advanced settings', without a browser window (src/settings.js;
// wizard/README-details.md, "The Settings step", "Advanced settings", "The profile's value of a
// setting"): the Filament and Profile menus, the quick changes and their values, a value off a
// menu's list, the one shared set of changes, each setting's value read from what is typed and
// refused when it does not fit, the change details' lines, and the changes kept in the browser's
// storage. The pages run on the contract's example table of settings and configurations, and on
// the fakes of the browser's storage and locks.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import {
  QUICK, createSettings, formatValue, profileValues, quickMenu, readInput, sameValue, sectionsOf,
} from '../src/settings.js';
import { DEFAULT_TARGET, resolveConfiguration } from '../src/configuration.js';
import { plateConfiguration } from '../src/plate-configuration.js';
import * as sentences from '../src/sentences.js';
import { createStore } from '../src/state.js';
import { createStorage } from '../src/storage.js';
import { FakeClock, settle } from './fakes/clock.js';
import { example } from './fakes/front_server.js';
import { FakeLocks, FakeRecords, FakeTab } from './fakes/storage.js';

const TABLE = example('settings-table.json');
const DEFAULT = example('configuration-default.json');
const HAND = example('configuration-hand-written.json');
const ME = example('wizard-front/me.json');
// The built-in default with every profile's supports left at its process's own value, off.
const SUPPORTS_OFF = structuredClone(DEFAULT);
for (const f of SUPPORTS_OFF.filaments) for (const p of f.profiles) delete p.overrides?.enable_support;
const entry = (name) => TABLE.settings.find((s) => s.name === name);

function browser() {
  let n = 0;
  return { records: new FakeRecords(), locks: new FakeLocks(), clock: new FakeClock(), tab: new FakeTab(), newId: () => `plate-${(n += 1)}` };
}

// One page: the storage begun, the store holding what the opening puts there, the settings module
// taking up the stored plate's changes.
async function openPage(b = browser(), { configuration = DEFAULT, table = TABLE, filament, profile } = {}) {
  const store = createStore();
  const reports = [];
  const storage = createStorage({ openRecords: () => b.records.open(), locks: b.locks.forTab('A'), tab: b.tab, clock: b.clock, newId: b.newId, report: (what, f) => reports.push({ what, ...f }) });
  const settings = createSettings({ store, storage });
  const { plate, group } = await storage.begin({ user: ME.user.id, configurations: ME.groups });
  const stored = plate.settings;
  const f = filament ?? stored.filament ?? configuration.filaments[0].name;
  const fil = configuration.filaments.find((x) => x.name === f) ?? configuration.filaments[0];
  const p = profile ?? (fil.profiles.some((x) => x.name === stored.profile) ? stored.profile : fil.profiles[0].name);
  store.set({ user: ME.user, groups: ME.groups, group, plateId: plate.plate_id, step: plate.step, plate: { filament: stored.filament, profile: stored.profile } });
  store.set({ configuration, settingsTable: table, plate: { filament: fil.name, filamentFull: fil.name, profile: p } });
  await settings.resume();
  await storage.written();
  return { b, store, storage, settings, reports };
}

const stored = (page) => page.storage.plate().settings;

// ---- the Filament and Profile menus

test('the Filament menu offers each filament with its colour, the Profile menu the chosen filament\'s profiles with their purposes', async () => {
  const page = await openPage(undefined, { configuration: HAND });
  assert.deepEqual(page.settings.filaments(), [
    { name: 'Black PETG', colour: '#202020' }, { name: 'Orange PETG', colour: '#e8742a' }, { name: 'PETG-CF', colour: '#5a5a5a' }]);
  assert.deepEqual(page.settings.profiles(), [
    { name: 'Structural', purpose: 'strong brackets and plates' }, { name: 'Draft', purpose: 'fit checks and test prints' }]);
});

test('picking a filament picks its first profile and clears every change', async () => {
  const page = await openPage(undefined, { configuration: HAND });
  page.settings.setQuick('walls', '6');
  assert.equal(page.settings.changes().length, 1);
  page.settings.chooseFilament('PETG-CF');
  assert.equal(page.store.get().plate.filament, 'PETG-CF');
  assert.equal(page.store.get().plate.profile, 'Stiff bracket');
  assert.deepEqual(page.settings.changes(), []);
  await page.storage.written();
  assert.deepEqual(stored(page).changes, {});
  assert.equal(stored(page).filament, 'PETG-CF');
});

test('picking another profile clears every change; picking the same one keeps them', async () => {
  const page = await openPage();
  page.settings.setQuick('walls', '3');
  page.settings.chooseProfile('Structural');
  assert.equal(page.settings.changes().length, 1);
  page.settings.chooseProfile('Draft');
  assert.equal(page.store.get().plate.profile, 'Draft');
  assert.deepEqual(page.settings.changes(), []);
});

test('a profile the configuration read again no longer has clears the changes, which are a departure from it', async () => {
  const page = await openPage(undefined, { configuration: HAND, filament: 'Black PETG', profile: 'Draft' });
  page.settings.setQuick('walls', '6');
  page.store.set({ plate: { profile: 'Structural' } });      // as the opening does when Draft is gone
  assert.deepEqual(page.settings.changes(), []);
  await page.storage.written();
  assert.deepEqual(stored(page).changes, {});
});

// The configuration's new form, worked out for the printer type and nozzle (configuration.js):
// each filament and profile has an id, which the plate keeps beside the names.
const RESOLVED = resolveConfiguration(example('wizard-front/configuration-new.json'),
  example('slice-http/catalog-entries.json'), DEFAULT_TARGET);

test('picking a filament or a profile keeps the configuration\'s ids beside the names, in the store and the stored plate', async () => {
  const page = await openPage(undefined, { configuration: RESOLVED });
  page.settings.chooseFilament('Orange PETG');
  await page.storage.written();
  assert.deepEqual([page.store.get().plate.filamentId, page.store.get().plate.profileId], ['k3v9q2ma', 'r8t2w5nc']);
  assert.deepEqual([stored(page).filament, stored(page).profile, stored(page).config_filament_id, stored(page).config_profile_id],
    ['Orange PETG', 'Structural', 'k3v9q2ma', 'r8t2w5nc']);
  page.settings.chooseFilament('Black PETG');
  page.settings.chooseProfile('Mount');
  await page.storage.written();
  assert.deepEqual([stored(page).config_filament_id, stored(page).config_profile_id], ['dpetg', 'dpetgmount']);
  assert.deepEqual([page.store.get().plate.filamentId, page.store.get().plate.profileId], ['dpetg', 'dpetgmount']);
});

test('a filament or profile renamed in the configuration read again is the same one: the changes stay', async () => {
  const page = await openPage(undefined, { configuration: RESOLVED, filament: 'Black PETG', profile: 'Mount' });
  page.store.set({ plate: { filamentId: 'dpetg', profileId: 'dpetgmount' } });
  page.settings.setQuick('walls', '6');
  page.store.set({ plate: { filament: 'Dark PETG', filamentFull: 'Dark PETG', profile: 'Camera mount' } });   // the same ids
  await settle();
  assert.deepEqual(page.settings.changes(), [{ name: 'wall_loops', value: '6' }]);
  page.store.set({ plate: { filament: 'Dark PETG', profile: 'Pulley', profileId: 'dpetgpulley' } });       // another profile
  await settle();
  assert.deepEqual(page.settings.changes(), []);
});

test('ids that arrive for the names the plate already had are no move: a plate stored before the ids keeps its changes', async () => {
  const page = await openPage(undefined, { configuration: RESOLVED, filament: 'Black PETG', profile: 'Mount' });
  page.settings.setQuick('walls', '6');
  page.store.set({ plate: { filamentId: 'dpetg', profileId: 'dpetgmount' } });
  await settle();
  assert.deepEqual(page.settings.changes(), [{ name: 'wall_loops', value: '6' }]);
});

test('the caution counts the changes, singular and plural, and says nothing without one', async () => {
  const page = await openPage();
  assert.equal(page.settings.caution(), null);
  page.settings.setQuick('walls', '3');
  assert.equal(page.settings.caution(), 'Changing the filament or the profile clears your change.');
  page.settings.setQuick('adhesion', 'no_brim');
  assert.equal(page.settings.caution(),'Changing the filament or the profile clears your 2 changes.');
  page.settings.resetAll();
  assert.equal(page.settings.caution(), null);
});

// ---- the profile's value

test('the profile\'s value is the configuration profile\'s override when it has one, and otherwise the process value', async () => {
  const page = await openPage(undefined, { profile: 'Structural' });
  assert.equal(page.settings.profileValue('wall_loops'), '6');
  assert.equal(page.settings.profileValue('sparse_infill_density'), '40%');
  assert.equal(page.settings.profileValue('layer_height'), '0.24');
  const values = profileValues(TABLE, DEFAULT.filaments[0].profiles.find((p) => p.name === 'Draft'));
  assert.equal(values.layer_height, '0.3');
  assert.equal(values.outer_wall_speed, '500');
});

// ---- the quick changes

test('the quick changes\' menus offer the owner\'s values, each written as Orca writes it', () => {
  const words = Object.fromEntries(QUICK.map((q) => [q.id, q.entries.map((e) => [e.text, e.value])]));
  assert.deepEqual(QUICK.map((q) => [q.id, q.label, q.name]), [
    ['infill', 'Infill', 'sparse_infill_density'], ['walls', 'Walls', 'wall_loops'],
    ['supports', 'Supports', 'enable_support'], ['adhesion', 'Bed adhesion', 'brim_type']]);
  assert.deepEqual(words.infill, [['10 %', '10%'], ['15 %', '15%'], ['20 %', '20%'], ['30 %', '30%'], ['40 %', '40%'],
    ['50 %', '50%'], ['90 %', '90%'], ['100 %', '100%']]);
  assert.deepEqual(words.walls, [['2', '2'], ['3', '3'], ['4', '4'], ['5', '5'], ['6', '6']]);
  assert.deepEqual(words.supports, [['Off', '0'], ['On (tree, auto)', '1']]);
  assert.deepEqual(words.adhesion, [['Auto', 'auto_brim'], ['Brim', 'outer_only'], ['Raft', 'raft'], ['Off', 'no_brim']]);
});

test('a menu shows the profile\'s value with no change, and the user\'s change once there is one', async () => {
  const page = await openPage(undefined, { profile: 'Structural' });
  const chosen = () => Object.fromEntries(page.settings.quick().map((q) => [q.id, q.chosen]));
  // every profile of the built-in default turns supports on, so Supports starts at On
  assert.deepEqual(chosen(), { infill: '40%', walls: '6', supports: '1', adhesion: 'auto_brim' });
  page.settings.setQuick('infill', '50%');
  assert.equal(chosen().infill, '50%');
  assert.deepEqual(page.settings.changes(), [{ name: 'sparse_infill_density', value: '50%' }]);
  assert.equal(page.settings.quick().find((q) => q.id === 'infill').changed, true);
});

test('a quick change\'s tooltip names its setting in advanced settings, never "advanced mode"', async () => {
  const page = await openPage();
  const titles = Object.fromEntries(page.settings.quick().map((q) => [q.id, q.title]));
  assert.equal(titles.infill, `${entry('sparse_infill_density').label} in advanced settings`);
  for (const title of Object.values(titles)) assert.match(title, / in advanced settings$/);
  assert.equal(sentences.OPEN_AT('Wall loops'), 'Open advanced settings at Wall loops');
  assert.equal(sentences.ADVANCED_SETTINGS, 'Advanced settings');
  for (const value of Object.values(sentences)) {
    let text = value;
    if (typeof value === 'function') {
      try { text = value('x', 1); } catch { continue; }          // a function these samples do not suit
    }
    if (typeof text === 'string') assert.doesNotMatch(text, /advanced mode/i);
  }
});

test('choosing the profile\'s own value on a menu removes the change', async () => {
  const page = await openPage(undefined, { profile: 'Structural' });
  page.settings.setQuick('walls', '4');
  page.settings.setQuick('walls', '6');
  assert.deepEqual(page.settings.changes(), []);
});

test('Supports On writes enable_support and support_type tree(auto), whatever the profile\'s type; Off writes nothing for support_type', async () => {
  const table = structuredClone(TABLE);
  for (const v of Object.values(table.process_values)) v.support_type = 'normal(auto)';
  const page = await openPage(undefined, { configuration: SUPPORTS_OFF, table });
  page.settings.setQuick('supports', '1');
  assert.deepEqual(page.settings.changes(), [{ name: 'enable_support', value: '1' }, { name: 'support_type', value: 'tree(auto)' }]);
  page.settings.setQuick('supports', '0');
  assert.deepEqual(page.settings.changes(), [{ name: 'support_type', value: 'tree(auto)' }]);
  // with the profile's own tree(auto), On is one change
  const plain = await openPage(undefined, { configuration: SUPPORTS_OFF });
  plain.settings.setQuick('supports', '1');
  assert.deepEqual(plain.settings.changes(), [{ name: 'enable_support', value: '1' }]);
});

test('a quick change takes only a value its menu offers', async () => {
  const page = await openPage();
  page.settings.setQuick('walls', '7');
  page.settings.setQuick('adhesion', 'everywhere');
  page.settings.setQuick('infill', '-5%');
  page.settings.setQuick('nothing', '1');
  assert.deepEqual(page.settings.changes(), []);
  // a value off the list that the menu shows as its top entry is one it offers
  page.settings.set('wall_loops', '7');
  page.settings.setQuick('walls', '3');
  page.settings.set('wall_loops', '7');
  page.settings.setQuick('walls', '7');
  assert.deepEqual(page.settings.changes(), [{ name: 'wall_loops', value: '7' }]);
});

test('Supports shows On when enable_support is "1", whatever support_type is', async () => {
  const page = await openPage(undefined, { configuration: SUPPORTS_OFF });
  assert.equal(page.settings.set('enable_support', '1').ok, true);
  assert.equal(page.settings.set('support_type', 'normal(manual)').ok, true);
  assert.equal(page.settings.quick().find((q) => q.id === 'supports').chosen, '1');
});

// ---- Bed adhesion: a brim or a raft (wizard/README-details.md, "Bed adhesion")

const adhesion = (page) => page.settings.quick().find((q) => q.id === 'adhesion');
const changesOf = (page) => Object.fromEntries(page.settings.changes().map((c) => [c.name, c.value]));
// "Bed adhesion: Raft (profile Auto)", as the changes box and the summary write a line
const said = (page) => page.store.get().plate.changes.map((l) => `${l.section} › ${l.label}: ${l.value} (profile ${l.profile})`);
// The built-in default with its first profile's overrides changed, and the example table with
// the settings a tree support's tip is judged by.
function withOverrides(overrides) {
  const configuration = structuredClone(DEFAULT);
  Object.assign(configuration.filaments[0].profiles[0].overrides, overrides);
  return { configuration, profile: configuration.filaments[0].profiles[0].name };
}
function tableWithTip(tip, line) {
  const table = structuredClone(TABLE);
  for (const name of ['tree_support_tip_diameter', 'support_line_width']) {
    table.settings.push({ name, kind: 'number', label: name, section: 'Support', group: 'Advanced', explanation: '', unit: 'mm', per_variant: false, number_form: 'decimal', min: 0 });
  }
  for (const v of Object.values(table.process_values)) Object.assign(v, { tree_support_tip_diameter: tip, support_line_width: line });
  return table;
}

test('Raft writes three layers and the gap a support has, takes a brim\'s change back, and every other entry takes back what Raft wrote', async () => {
  const page = await openPage();
  page.settings.setQuick('adhesion', 'no_brim');
  page.settings.setQuick('adhesion', 'raft');
  assert.deepEqual(changesOf(page), { raft_layers: '3', raft_contact_distance: '0.24' });     // the profile's gap over a support
  assert.deepEqual([adhesion(page).chosen, adhesion(page).changed, adhesion(page).title], ['raft', true, 'Raft layers in advanced settings']);
  assert.deepEqual(said(page), ['Support › Bed adhesion: Raft (profile Auto)', 'Support › Raft contact Z distance: 0.24 mm (profile 0.1 mm)']);
  for (const [entry, changes] of [['outer_only', { brim_type: 'outer_only' }], ['no_brim', { brim_type: 'no_brim' }], ['auto_brim', {}]]) {
    page.settings.setQuick('adhesion', 'raft');
    page.settings.setQuick('adhesion', entry);
    assert.deepEqual(changesOf(page), changes, entry);
    assert.equal(adhesion(page).chosen, entry);
  }
  assert.equal(adhesion(page).changed, false);
});

test('Raft widens a tree support\'s tip that is narrower than a line of support, which Orca refuses, and takes that back', async () => {
  const page = await openPage(undefined, { table: tableWithTip('0.8', '0.82') });
  page.settings.setQuick('adhesion', 'raft');
  assert.deepEqual(changesOf(page), { raft_layers: '3', raft_contact_distance: '0.24', tree_support_tip_diameter: '0.82' });
  page.settings.setQuick('adhesion', 'auto_brim');
  assert.deepEqual(changesOf(page), {});
  const wide = await openPage(undefined, { table: tableWithTip('0.8', '0.62') });
  wide.settings.setQuick('adhesion', 'raft');
  assert.deepEqual(changesOf(wide), { raft_layers: '3', raft_contact_distance: '0.24' });
});

test('Raft keeps a gap the user or the profile set', async () => {
  const typed = await openPage();
  typed.settings.set('raft_contact_distance', '0.3');
  typed.settings.setQuick('adhesion', 'raft');
  assert.deepEqual(changesOf(typed), { raft_contact_distance: '0.3', raft_layers: '3' });
  const page = await openPage(undefined, withOverrides({ raft_contact_distance: '0.25' }));
  page.settings.setQuick('adhesion', 'raft');
  assert.deepEqual(changesOf(page), { raft_layers: '3' });
});

test('a profile that carries a raft shows Raft with no change, another entry takes the raft away, and Raft gives the profile\'s own back', async () => {
  const page = await openPage(undefined, withOverrides({ raft_layers: '5' }));
  assert.deepEqual([adhesion(page).chosen, adhesion(page).changed, page.settings.changes()], ['raft', false, []]);
  page.settings.setQuick('adhesion', 'auto_brim');
  assert.deepEqual(changesOf(page), { raft_layers: '0' });
  assert.deepEqual(said(page), ['Support › Bed adhesion: Auto (profile Raft)']);
  page.settings.setQuick('adhesion', 'no_brim');
  assert.deepEqual(changesOf(page), { raft_layers: '0', brim_type: 'no_brim' });
  assert.deepEqual(said(page), ['Support › Raft layers: 0 layers (profile 5 layers)', 'Others › Bed adhesion: Off (profile Raft)']);
  page.settings.setQuick('adhesion', 'raft');
  assert.deepEqual(changesOf(page), {});
});

test('a raft and a brim set in advanced settings show as Raft, which Orca prints, each line in advanced settings\' words', async () => {
  const page = await openPage();
  page.settings.set('raft_layers', '6');
  page.settings.set('brim_type', 'outer_only');
  assert.equal(adhesion(page).chosen, 'raft');
  assert.deepEqual(said(page), ['Support › Raft layers: 6 layers (profile 0 layers)', 'Others › Brim type: Outer brim only (profile Auto)']);
  page.settings.setQuick('adhesion', 'raft');                // chosen already: nothing is written
  assert.deepEqual(changesOf(page), { raft_layers: '6', brim_type: 'outer_only' });
});

// The plate's nozzle changed as the page does it: the same profile worked out for the other nozzle,
// whose Orca print settings hold other values (the contract's shared example, which the slice
// service's real-Orca suite slices).
const NOZZLES = example('raft-after-a-change-of-nozzle.json');
const nozzleTable = tableWithTip('0.8', '0.62');
for (const n of [NOZZLES.before, NOZZLES.after]) nozzleTable.process_values[n.process] = { ...nozzleTable.process_values[Object.keys(TABLE.process_values)[0]], ...n.process_values };
function forNozzle(nozzle, own = {}) {
  const configuration = structuredClone(DEFAULT);
  for (const f of configuration.filaments) {
    for (const p of f.profiles) { p.printer = nozzle.printer; p.process = nozzle.process; Object.assign(p.overrides, own); }
  }
  return configuration;
}
async function changeNozzle(page, nozzle, own) {
  page.store.set({ configuration: forNozzle(nozzle, own) });
  await settle();
  await page.storage.written();
}
const onNozzle = (nozzle, b) => openPage(b, { configuration: forNozzle(nozzle), table: nozzleTable });

test('what Raft set follows a change of nozzle in both directions, in the changes, their lines and the plate configuration', async () => {
  const page = await onNozzle(NOZZLES.before);
  page.settings.setQuick('adhesion', 'raft');
  assert.deepEqual(changesOf(page), NOZZLES.before.raft_changes);
  let heard = null;                    // what the Layout step's check reads when it is told
  page.settings.subscribe(() => { heard = stored(page).changes; });
  await changeNozzle(page, NOZZLES.after);
  assert.deepEqual([changesOf(page), heard], [NOZZLES.after.raft_changes, NOZZLES.after.raft_changes]);
  assert.equal(said(page).length, 3);
  const { filament, profile } = page.store.get().plate;
  const plate = { ...page.storage.plate(), settings: { ...stored(page), filament, profile } };
  const sent = plateConfiguration({ plate, configuration: page.store.get().configuration, plateId: 'p', submissionId: 's', now: 0 }).configuration;
  for (const [name, v] of Object.entries(NOZZLES.after.raft_changes)) assert.equal(sent.overrides[name], v, name);
  await changeNozzle(page, NOZZLES.before);
  assert.deepEqual(changesOf(page), NOZZLES.before.raft_changes);
  await changeNozzle(page, NOZZLES.after);
  page.settings.setQuick('adhesion', 'auto_brim');
  assert.deepEqual(changesOf(page), {});
  await page.storage.written();
  assert.equal('raft_sets' in stored(page), false);
});

test('what Raft set follows the profile\'s own values, and the user\'s change of the values it is read from', async () => {
  const page = await onNozzle(NOZZLES.before);
  page.settings.setQuick('adhesion', 'raft');
  await changeNozzle(page, NOZZLES.before, { support_top_z_distance: '0.3' });       // the profile saved anew
  assert.equal(changesOf(page).raft_contact_distance, '0.3');
  page.settings.set('support_top_z_distance', '0.16');
  assert.equal(changesOf(page).raft_contact_distance, '0.16');
  await changeNozzle(page, NOZZLES.before, { raft_contact_distance: '0.22' });       // the profile now sets the gap
  assert.equal(page.settings.value('raft_contact_distance'), '0.22');
  await changeNozzle(page, NOZZLES.before, { raft_layers: '4' });
  page.settings.setQuick('adhesion', 'auto_brim');
  await changeNozzle(page, NOZZLES.before);
  assert.deepEqual(changesOf(page), { support_top_z_distance: '0.16' });
  // another profile clears every change, and Raft chosen there reads that profile's values
  page.settings.setQuick('adhesion', 'raft');
  page.settings.chooseProfile('Draft');
  assert.deepEqual(changesOf(page), {});
  page.settings.setQuick('adhesion', 'raft');
  assert.equal(page.settings.value('raft_contact_distance'), page.settings.value('support_top_z_distance'));
});

test('a stored plate opened with another nozzle has what Raft set worked out for it, and what the user set as it was', async () => {
  const b = browser();
  const page = await onNozzle(NOZZLES.before, b);
  page.settings.setQuick('adhesion', 'raft');
  await page.storage.written();
  b.locks.closeTab('A');
  const back = await onNozzle(NOZZLES.after, b);
  assert.deepEqual(changesOf(back), NOZZLES.after.raft_changes);
  assert.deepEqual(stored(back).changes, NOZZLES.after.raft_changes);
  back.settings.set('tree_support_tip_diameter', '1.2');
  await back.storage.written();
  b.locks.closeTab('A');
  const again = await onNozzle(NOZZLES.before, b);
  assert.deepEqual(changesOf(again), { ...NOZZLES.before.raft_changes, tree_support_tip_diameter: '1.2' });
});

test('a value the user set or put back under a raft stays theirs through a change of nozzle and past another entry', async () => {
  const page = await onNozzle(NOZZLES.before);
  page.settings.setQuick('adhesion', 'raft');
  page.settings.set('raft_contact_distance', '0.1');            // the profile's value: no change, and still the user's
  assert.deepEqual(changesOf(page), { raft_layers: '3' });
  await changeNozzle(page, NOZZLES.after);
  assert.deepEqual(changesOf(page), { raft_layers: '3', tree_support_tip_diameter: '0.82' });
  page.settings.set('raft_contact_distance', '0.3');
  page.settings.setQuick('adhesion', 'no_brim');
  assert.deepEqual(changesOf(page), { raft_contact_distance: '0.3', brim_type: 'no_brim' });
  page.settings.reset('raft_contact_distance');
  page.settings.setQuick('adhesion', 'raft');
  page.settings.reset('raft_layers');                           // the raft gone by its own setting: what it set goes with it
  assert.deepEqual(changesOf(page), {});
});

// ---- a quick change whose value is not on its menu (the guide's recommendation)

test('a profile\'s value off the list is one more entry at the top of the menu, written as advanced settings writes it, and chosen', () => {
  const infill = QUICK.find((q) => q.id === 'infill');
  const menu = quickMenu(infill, entry('sparse_infill_density'), '35%', '35%');
  assert.deepEqual(menu.entries[0], { value: '35%', text: '35 %' });
  assert.equal(menu.entries.length, 9);
  assert.equal(menu.chosen, '35%');
  const adhesion = QUICK.find((q) => q.id === 'adhesion');
  const ears = quickMenu(adhesion,entry('brim_type'), 'brim_ears', 'brim_ears');
  assert.deepEqual(ears.entries[0], { value: 'brim_ears', text: 'Mouse ear' });
});

test('the profile\'s entry off the list stays while it is the profile\'s value, when another value is chosen', async () => {
  const page = await openPage(undefined, { configuration: HAND, filament: 'PETG-CF' });   // Stiff bracket: 35 % infill
  const infill = () => page.settings.quick().find((q) => q.id === 'infill');
  const listed = ['10 %', '15 %', '20 %', '30 %', '40 %', '50 %', '90 %', '100 %'];
  assert.deepEqual(infill().entries.map((e) => e.text), ['35 %', ...listed]);
  assert.equal(infill().chosen, '35%');
  page.settings.setQuick('infill', '50%');
  assert.deepEqual(infill().entries.map((e) => e.text), ['35 %', ...listed]);
  assert.equal(infill().chosen, '50%');
  page.settings.setQuick('infill', '35%');
  assert.deepEqual(page.settings.changes(), []);
});

test('a change set in advanced settings off the list is the menu\'s top entry while it lasts; picking a listed value replaces it', async () => {
  const page = await openPage();
  assert.equal(page.settings.set('wall_loops', '7').ok, true);
  const walls = () => page.settings.quick().find((q) => q.id === 'walls');
  assert.deepEqual(walls().entries.map((e) => e.text), ['7', '2', '3', '4', '5', '6']);
  assert.equal(walls().chosen, '7');
  page.settings.setQuick('walls', '3');
  assert.deepEqual(walls().entries.map((e) => e.text), ['2', '3', '4', '5', '6']);
});

test('with both the profile\'s value and the change off the list, the profile\'s entry comes first', () => {
  const infill = QUICK.find((q) => q.id === 'infill');
  const menu = quickMenu(infill, entry('sparse_infill_density'), '35%', '70%');
  assert.deepEqual(menu.entries.map((e) => e.text), ['35 %', '70 %', '10 %', '15 %', '20 %', '30 %', '40 %', '50 %', '90 %', '100 %']);
  assert.equal(menu.chosen, '70%');
});

test('a value written another way than the list\'s is the list\'s entry, not one more ("40.0%" is "40 %")', () => {
  const infill = QUICK.find((q) => q.id === 'infill');
  const menu = quickMenu(infill, entry('sparse_infill_density'), '40.0%', '40.0%');
  assert.equal(menu.entries.length, 8);
  assert.equal(menu.chosen, '40%');
});

// ---- each setting's value, as typed

test('a value is formatted as advanced settings shows it: a number with Orca\'s unit, a choice by its label', () => {
  assert.equal(formatValue(entry('layer_height'), '0.24'), '0.24 mm');
  assert.equal(formatValue(entry('sparse_infill_density'), '40%'), '40 %');
  assert.equal(formatValue(entry('initial_layer_line_width'), '0.62'), '0.62 mm');
  assert.equal(formatValue(entry('initial_layer_line_width'), '120%'), '120 %');
  assert.equal(formatValue(entry('wall_loops'), '3'), '3');
  assert.equal(formatValue(entry('sparse_infill_pattern'), 'gyroid'), 'Gyroid');
  assert.equal(formatValue(entry('enable_support'), '1'), 'On');
  assert.equal(formatValue({ name: 'x', kind: 'text', max_length: 5 }, 'abc'), 'abc');
});

test('a number is read in its form: a whole number, a decimal, a percentage with or without its sign, either where both are allowed', () => {
  assert.deepEqual(readInput(entry('wall_loops'), ' 5 '), { ok: true, value: '5' });
  assert.deepEqual(readInput(entry('layer_height'), '0.2'), { ok: true, value: '0.2' });
  assert.deepEqual(readInput(entry('sparse_infill_density'), '35'), { ok: true, value: '35%' });
  assert.deepEqual(readInput(entry('sparse_infill_density'), '35%'), { ok: true, value: '35%' });
  assert.deepEqual(readInput(entry('initial_layer_line_width'), '0.7'), { ok: true, value: '0.7' });
  assert.deepEqual(readInput(entry('initial_layer_line_width'), '110%'), { ok: true, value: '110%' });
});

test('a value exactly at the least or the greatest value is accepted', () => {
  assert.deepEqual(readInput(entry('wall_loops'), '0'), { ok: true, value: '0' });
  assert.deepEqual(readInput(entry('wall_loops'), '1000'), { ok: true, value: '1000' });
  assert.deepEqual(readInput(entry('sparse_infill_density'), '0'), { ok: true, value: '0%' });
  assert.deepEqual(readInput(entry('sparse_infill_density'), '100'), { ok: true, value: '100%' });
  assert.deepEqual(readInput(entry('layer_height'), '0'), { ok: true, value: '0' });
});

test('an accepted number is written the shortest way by its digits, never rounded to another number', () => {
  const read = (name, text) => readInput(entry(name), text).value;
  assert.equal(read('layer_height', '0.20'), '0.2');
  assert.equal(read('layer_height', '05'), '5');
  assert.equal(read('layer_height', '00.50'), '0.5');
  assert.equal(read('layer_height', '100.0'), '100');
  assert.equal(read('layer_height', '0'), '0');
  assert.equal(read('layer_height', '0.000'), '0');
  assert.equal(read('wall_loops', '-0'), '0');
  assert.equal(read('initial_layer_line_width', '-0.0%'), '0%');
  assert.equal(readInput({ name: 'x', label: 'X', kind: 'number', number_form: 'decimal' }, '-07.10').value, '-7.1');
  assert.equal(read('sparse_infill_density', '040.0'), '40%');
  assert.equal(read('layer_height', '12345678901234567890'), '12345678901234567890');
  assert.equal(read('layer_height', '0.10000000000000000001'), '0.10000000000000000001');
});

test('a number of exactly 40 characters is read; one of 41 is refused', () => {
  const forty = `0.${'1'.repeat(38)}`;
  assert.equal(forty.length, 40);
  assert.equal(readInput(entry('layer_height'), forty).ok, true);
  assert.equal(readInput(entry('layer_height'), `${forty}1`).ok, false);
});

test('a value that does not fit is refused where it is typed, with the wizard\'s own sentences and the value kept', () => {
  const cases = [
    [entry('wall_loops'), '2.5', 'Wall loops must be a whole number.'],
    [entry('wall_loops'), '1001', 'Wall loops must be between 0 and 1000.'],
    [entry('wall_loops'), '-1', 'Wall loops must be between 0 and 1000.'],
    [entry('layer_height'), '-0.1', 'Layer height must be at least 0 mm.'],
    [entry('layer_height'), 'abc', 'Layer height must be a number.'],
    [entry('layer_height'), '', 'Layer height must be a number.'],
    [entry('layer_height'), '١٢', 'Layer height must be a number.'],
    [entry('layer_height'), '1e3', 'Layer height must be a number.'],
    [entry('sparse_infill_density'), '101', 'Sparse infill density must be between 0 and 100 %.'],
    [{ name: 't', kind: 'number', label: 'Height', number_form: 'decimal', unit: 'mm', min: 0.08, max: 0.42 }, '0.9', 'Height must be between 0.08 and 0.42 mm.'],
    [entry('initial_layer_line_width'), '10%%', 'First layer must be a number or a percentage.'],
    [{ name: 't', kind: 'number', label: 'Big', number_form: 'decimal', max: 9 }, '10', 'Big must be at most 9.'],
    [entry('wall_loops'), '9'.repeat(41), 'Wall loops must be a whole number.'],
    // past the slice service's 40 characters, on a decimal setting that has no greatest value:
    // refused for its length alone
    [entry('layer_height'), `0.${'1'.repeat(39)}`, 'Layer height must be a number.'],
    [{ name: 't', kind: 'number', label: 'Count', number_form: 'integer' }, '3000000000', 'Count must be a whole number.'],
  ];
  for (const [setting, text, message] of cases) {
    const read = readInput(setting, text);
    assert.equal(read.ok, false, `${setting.name} ${text}`);
    assert.equal(read.report.code, 'wizard.setting_refused');
    assert.equal(read.report.message, message, text);
    assert.equal(read.report.retryable, false);
  }
  const page = { formatted: formatValue(entry('wall_loops'), '3') };
  assert.equal(readInput(entry('wall_loops'), 'x', '3').report.remedy, `Kept ${page.formatted}.`);
});

test('a text is refused past its greatest length or with a control character', () => {
  const text = { name: 'filename_format', kind: 'text', label: 'Name', max_length: 4 };
  assert.deepEqual(readInput(text, 'abcd'), { ok: true, value: 'abcd' });
  assert.equal(readInput(text, 'abcde').report.message, 'Name can be at most 4 characters long.');
  assert.equal(readInput(text, 'a\nb').report.message, 'Name cannot hold a line break or other control character.');
});

test('a text holding a lone surrogate is refused; a whole pair is text', () => {
  const text = { name: 'filename_format', kind: 'text', label: 'Name', max_length: 8 };
  for (const bad of ['a\ud800b', 'a\udc00', '\ud83d']) {
    const read = readInput(text, bad);
    assert.equal(read.ok, false, JSON.stringify(bad));
    assert.equal(read.report.code, 'wizard.setting_refused');
    assert.equal(read.report.message, 'Name cannot hold a character that is not valid text.');
  }
  assert.deepEqual(readInput(text, 'a🐧'), { ok: true, value: 'a🐧' });
});

test('a text\'s length is counted in characters as the slice service counts them, a character outside the basic plane as one', () => {
  const text = { name: 'filename_format', kind: 'text', label: 'Name', max_length: 2 };
  assert.deepEqual(readInput(text, '🐧🐧'), { ok: true, value: '🐧🐧' });
  const read = readInput(text, '🐧🐧a');
  assert.equal(read.report.message, 'Name can be at most 2 characters long.');
  assert.match(read.report.detail, /^filename_format: 3 characters, max_length 2$/);
});

test('a choice is one of its values only', () => {
  assert.deepEqual(readInput(entry('brim_type'), 'brim_ears'), { ok: true, value: 'brim_ears' });
  assert.equal(readInput(entry('brim_type'), 'everywhere').ok, false);
});

test('numbers are compared as numbers: "0.30" is the profile\'s "0.3", and a percentage is never a plain number', () => {
  assert.equal(sameValue(entry('layer_height'), '0.30', '0.3'), true);
  assert.equal(sameValue(entry('initial_layer_line_width'), '62%', '0.62'), false);
  assert.equal(sameValue(entry('brim_type'), 'auto_brim', 'auto_brim'), true);
  // the same figure, once a percentage and once a plain number, is two values
  assert.equal(sameValue(entry('initial_layer_line_width'), '50%', '50'), false);
  assert.equal(sameValue(entry('initial_layer_line_width'), '50', '50%'), false);
});

test('a plain number typed over a profile\'s percentage of the same figure is a change', async () => {
  const table = structuredClone(TABLE);
  for (const v of Object.values(table.process_values)) v.initial_layer_line_width = '50%';
  const page = await openPage(undefined, { table });
  assert.equal(page.settings.set('initial_layer_line_width', '50').ok, true);
  assert.deepEqual(page.settings.changes(), [{ name: 'initial_layer_line_width', value: '50' }]);
  assert.equal(page.settings.set('initial_layer_line_width', '50%').ok, true);
  assert.deepEqual(page.settings.changes(), []);
});

test('a setting set to the profile\'s value is no change; one refused leaves the changes as they were', async () => {
  const page = await openPage();
  assert.equal(page.settings.set('layer_height', '0.20').ok, true);
  assert.deepEqual(page.settings.changes(), [{ name: 'layer_height', value: '0.2' }]);
  assert.equal(page.settings.set('layer_height', '-3').ok, false);
  assert.deepEqual(page.settings.changes(), [{ name: 'layer_height', value: '0.2' }]);
  assert.equal(page.settings.set('layer_height', '0.240').ok, true);
  assert.deepEqual(page.settings.changes(), []);
});

test('a setting the table does not hold is refused, and never becomes a change', async () => {
  const page = await openPage();
  const read = page.settings.set('post_process', 'rm -rf /');
  assert.equal(read.ok, false);
  assert.deepEqual(page.settings.changes(), []);
});

test('reset puts one setting back, Reset all every setting', async () => {
  const page = await openPage();
  page.settings.set('layer_height', '0.2');
  page.settings.set('wall_loops', '5');
  page.settings.reset('layer_height');
  assert.deepEqual(page.settings.changes(), [{ name: 'wall_loops', value: '5' }]);
  page.settings.set('layer_height', '0.2');
  page.settings.resetAll();
  assert.deepEqual(page.settings.changes(), []);
  await page.storage.written();
  assert.deepEqual(stored(page).changes, {});
});

// ---- advanced settings' sections, from the table

test('the sections and setting groups are the table\'s, in its order', () => {
  const sections = sectionsOf(TABLE);
  assert.deepEqual(sections.map((s) => s.section), ['Quality', 'Strength', 'Speed', 'Support', 'Others']);
  assert.deepEqual(sections[1].groups.map((g) => [g.group, g.settings.map((s) => s.name)]), [
    ['Walls', ['wall_loops']], ['Sparse infill', ['sparse_infill_density', 'sparse_infill_pattern']]]);
  assert.deepEqual(sectionsOf(null), []);
});

test('the changed counts are by section and by setting group', async () => {
  const page = await openPage();
  page.settings.set('sparse_infill_pattern', 'cubic');
  page.settings.set('wall_loops', '5');
  page.settings.set('layer_height', '0.2');
  assert.equal(page.settings.changedIn((s) => s.section === 'Strength'), 2);
  assert.equal(page.settings.changedIn((s) => s.section === 'Strength' && s.group === 'Walls'), 1);
  assert.equal(page.settings.changedIn((s) => s.section === 'Speed'), 0);
});

// ---- the change details, the changes box and the plate summary

test('each change has its line, a setting with a quick change in the quick change\'s words', async () => {
  const page = await openPage();
  page.settings.setQuick('adhesion', 'no_brim');
  page.settings.set('layer_height', '0.2');
  page.settings.set('sparse_infill_pattern', 'cubic');
  page.settings.setQuick('supports', '0');
  assert.deepEqual(page.store.get().plate.changes, [
    { name: 'brim_type', section: 'Others', label: 'Bed adhesion', value: 'Off', profile: 'Auto' },
    { name: 'layer_height', section: 'Quality', label: 'Layer height', value: '0.2 mm', profile: '0.24 mm' },
    { name: 'sparse_infill_pattern', section: 'Strength', label: 'Sparse infill pattern', value: 'Cubic', profile: 'Gyroid' },
    { name: 'enable_support', section: 'Support', label: 'Supports', value: 'Off', profile: 'On (tree, auto)' },
  ]);
  assert.equal(page.settings.boxTitle(), '4 settings changed from Structural');
  page.settings.resetAll();
  page.settings.set('wall_loops', '5');
  assert.equal(page.settings.boxTitle(), '1 setting changed from Structural');
});

// ---- kept in the browser's storage

test('the changes survive a reload, in the order they were made, and advanced settings reopens when it was open', async () => {
  const b = browser();
  const first = await openPage(b);
  first.store.set({ step: 'settings' });
  await first.storage.update({ step: 'settings' });           // as the opening writes the step
  first.settings.set('wall_loops', '5');
  first.settings.set('layer_height', '0.2');
  first.settings.openAdvanced();
  await first.storage.written();
  assert.equal(first.storage.plate().advanced, true);
  b.locks.closeTab('A');
  const again = await openPage(b);
  assert.deepEqual(again.settings.changes(), [{ name: 'wall_loops', value: '5' }, { name: 'layer_height', value: '0.2' }]);
  assert.equal(again.store.get().advanced, true);
  again.settings.closeAdvanced();
  await again.storage.written();
  assert.equal(again.storage.plate().advanced, false);
});

test('advanced settings do not reopen on a step other than Settings', async () => {
  const b = browser();
  const first = await openPage(b);
  first.store.set({ step: 'settings' });
  first.settings.openAdvanced();
  await first.storage.written();
  await first.storage.update({ step: 'layout' });
  b.locks.closeTab('A');
  const again = await openPage(b);
  assert.equal(again.store.get().advanced, false);
});

test('a stored change the table no longer holds, or whose value no longer fits, is dropped when the page opens', async () => {
  const b = browser();
  const first = await openPage(b);
  first.settings.set('wall_loops', '5');
  await first.storage.update({ settings: { ...first.storage.plate().settings, changes: { wall_loops: '5', gone_setting: '1', layer_height: '-4', brim_type: 'auto_brim' } } });
  b.locks.closeTab('A');
  const again = await openPage(b);
  assert.deepEqual(again.settings.changes(), [{ name: 'wall_loops', value: '5' }]);
  await again.storage.written();
  assert.deepEqual(again.storage.plate().settings.changes, { wall_loops: '5' });
});

test('a stored change that fits but is not written as Orca writes it is written so, or dropped when that is the profile\'s value', async () => {
  const b = browser();
  const first = await openPage(b);
  const profileInfill = first.settings.profileValue('sparse_infill_density');
  assert.match(profileInfill, /^[0-9]+%$/);
  assert.notEqual(profileInfill, '35%');
  await first.storage.update({ settings: { ...first.storage.plate().settings, changes: { sparse_infill_density: ' 35 ', layer_height: '0.20', wall_loops: '05', brim_type: 'no_brim' } } });
  b.locks.closeTab('A');
  const again = await openPage(b);
  assert.deepEqual(again.settings.changes(), [
    { name: 'sparse_infill_density', value: '35%' }, { name: 'layer_height', value: '0.2' },
    { name: 'wall_loops', value: '5' }, { name: 'brim_type', value: 'no_brim' }]);
  await again.storage.written();
  assert.deepEqual(again.storage.plate().settings.changes, { sparse_infill_density: '35%', layer_height: '0.2', wall_loops: '5', brim_type: 'no_brim' });
  // a percentage stored without its sign whose figure is the profile's: the profile's value, no change
  await again.storage.update({ settings: { ...again.storage.plate().settings, changes: { sparse_infill_density: profileInfill.slice(0, -1) } } });
  b.locks.closeTab('A');
  const third = await openPage(b);
  assert.deepEqual(third.settings.changes(), []);
});

test('stored changes wait for the table: none is dropped while the table has not arrived', async () => {
  const b = browser();
  const first = await openPage(b);
  first.settings.set('wall_loops', '5');
  await first.storage.written();
  b.locks.closeTab('A');
  const again = await openPage(b, { table: null });
  assert.deepEqual(again.settings.changes(), [{ name: 'wall_loops', value: '5' }]);
  again.store.set({ settingsTable: TABLE });
  await settle();
  assert.deepEqual(again.settings.changes(), [{ name: 'wall_loops', value: '5' }]);
});

test('Remove all parts keeps the changes', async () => {
  const page = await openPage();
  page.settings.set('wall_loops', '5');
  const plate = await page.storage.newPlate({ keepSettings: true });
  page.store.set({ plateId: plate.plate_id });
  assert.deepEqual(page.settings.changes(), [{ name: 'wall_loops', value: '5' }]);
  assert.deepEqual(plate.settings.changes, { wall_loops: '5' });
});

test('every listener hears each change of the settings', async () => {
  const page = await openPage();
  let heard = 0;
  page.settings.subscribe(() => { heard += 1; });
  page.settings.set('wall_loops', '5');
  page.settings.reset('wall_loops');
  assert.equal(heard, 2);
});

// ---- from advanced settings to the plate configuration

test('settings changed in advanced settings reach the plate configuration in Orca\'s form', async () => {
  // contracts/plate-configuration.md: an override is a string as Orca writes it, a percentage
  // with its sign. The slice service's own suite holds that it takes these forms
  // (slice/tests/test_plate_configuration.py); this holds that the page sends them.
  const page = await openPage();
  page.settings.chooseFilament('PLA');                // the stored plate names its profile
  await page.storage.written();
  const before = plateConfiguration({ plate: page.storage.plate(), configuration: DEFAULT, plateId: 'p', submissionId: 's', now: 0 }).configuration.overrides;
  const pla = DEFAULT.filaments.find((f) => f.name === 'PLA').profiles[0];
  const profile = profileValues(TABLE, pla).sparse_infill_pattern;
  const chosen = entry('sparse_infill_pattern').choices.map((c) => c.value).find((v) => v !== profile);
  // A number typed as a user types it, a percentage without its sign, and a choice picked.
  assert.equal(page.settings.set('layer_height', '0.20').ok, true);
  assert.equal(page.settings.set('sparse_infill_density', '35').ok, true);
  assert.equal(page.settings.set('sparse_infill_pattern', chosen).ok, true);
  await page.storage.written();
  const { configuration } = plateConfiguration({ plate: page.storage.plate(), configuration: DEFAULT, plateId: 'p', submissionId: 's', now: 0 });
  assert.deepEqual(configuration.overrides, { ...before, layer_height: '0.2', sparse_infill_density: '35%', sparse_infill_pattern: chosen });
});
