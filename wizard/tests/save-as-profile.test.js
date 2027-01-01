// Save as profile (src/panel/save-as-profile.js; profiles an Onshape group makes for itself, "Save as
// profile", and its details' "What a save writes" and "On 409 front.configuration_changed"): what a
// save writes into the differences, each shown by merging them over the built-in default with the
// fake's merge, for a new profile and for Replace, on a built-in default filament and on an added
// one, with and without filament changes, every typed value kept, the starting profile's Layers, a
// changed layer height left out, and a value kept for each flow written under the nozzle chosen's
// flow with the other flow's kept; a taken name; then the dialog's saving through the fake front
// server: saved with the plate moved to the saved profile and the message, another user's save
// first with Save again (the taken name and the replaced profile gone among its cases), Leave
// without saving, and a refusal as a failure of the service.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { profileOf } from '../src/config/differences.js';
import { NameTaken, createProfileSaver, dialogLines, nameTaken, saveApply } from '../src/panel/save-as-profile.js';
import { createStore } from '../src/state.js';
import { FakeClock, settle } from './fakes/clock.js';
import { merged } from './fakes/configuration-merge.js';
import { FakeFrontServer, VERSION, example } from './fakes/front_server.js';

const DEF = example('configuration-default-2.json');
const ME = example('wizard-front/me.json');
const GROUP = ME.groups[0].id;
const TABLE = example('settings-table-2.json');
const read = (differences = null) => ({ configuration: merged(DEF, differences), differences, revision: differences ? 'r1' : null, name: ME.groups[0].name });
const ORANGE = {
  format: 2,
  filaments: { added: [{ id: 'k3v9q2ma', name: 'Orange PETG', catalog_filament: 'Generic PETG', profiles: [
    { id: 'r8t2w5nc', name: 'Structural', purpose: 'strong', layers: 'medium', overrides: { wall_loops: '4' }, filament_overrides: { nozzle_temperature: { standard: '235' } } },
  ] }] },
};
const apply = (spec, from = read()) => saveApply({ table: TABLE, flow: 'high_flow', newId: 'n3wprof1', ...spec })(from.differences ? structuredClone(from.differences) : { format: 2 }, from);
const after = (differences) => merged(DEF, differences);

test('a new profile on a built-in default filament takes the starting profile\'s Layers and changes, the plate\'s on top', () => {
  const start = profileOf(read().configuration, 'dpetg', 'dpetgstruct');
  const d = apply({ choice: 'new', filamentId: 'dpetg', profileId: 'dpetgstruct', name: 'Low fan', purpose: 'less fan',
    changes: { wall_loops: '5', layer_height: '0.2', fan_max_speed: '30', nozzle_temperature: '250' } });
  const made = profileOf(after(d), 'dpetg', 'n3wprof1');
  assert.deepEqual(made, {
    id: 'n3wprof1', name: 'Low fan', purpose: 'less fan', layers: start.layers,
    overrides: { ...start.overrides, wall_loops: '5' },
    filament_overrides: { ...start.filament_overrides, fan_max_speed: '30', nozzle_temperature: { high_flow: '250' } },
  });
  assert.equal('layer_height' in made.overrides, false, 'a setting that follows the nozzle is never saved');
  // the built-in default's own profile is untouched
  assert.deepEqual(profileOf(after(d), 'dpetg', 'dpetgstruct'), start);
});

test('a new profile on an added filament goes into its own profiles; the other flow\'s value is kept', () => {
  const from = read(ORANGE);
  const d = apply({ choice: 'new', filamentId: 'k3v9q2ma', profileId: 'r8t2w5nc', name: 'Warm', purpose: 'warmer', changes: { nozzle_temperature: '250' } }, from);
  assert.deepEqual(d.filaments.added[0].profiles.map((p) => p.id), ['r8t2w5nc', 'n3wprof1']);
  assert.deepEqual(d.filaments.added[0].profiles[1].filament_overrides, { nozzle_temperature: { standard: '235', high_flow: '250' } });
  assert.deepEqual(d.filaments.added[0].profiles[1].overrides, { wall_loops: '4' });
});

test('Replace on a built-in default profile writes only what the plate changed and keeps every other setting', () => {
  // the profile holds a flow limit of 12, set on an A1 (the catalog's 8); an H2S plate changing only
  // the fan, its catalog's flow limit 12, keeps the profile's 12
  const held = { format: 2, filaments: { changed: [{ id: 'dpetg', profiles: { changed: [{ id: 'dpetgstruct', filament_overrides: { filament_max_volumetric_speed: '12' } }] } }] } };
  const from = read(held);
  const d = apply({ choice: 'replace', filamentId: 'dpetg', profileId: 'dpetgstruct', changes: { fan_max_speed: '40', wall_loops: '3' } }, from);
  const now = profileOf(after(d), 'dpetg', 'dpetgstruct');
  assert.equal(now.filament_overrides.filament_max_volumetric_speed, '12');
  assert.equal(now.filament_overrides.fan_max_speed, '40');
  assert.equal(now.overrides.wall_loops, '3');
  assert.equal(now.name, 'Structural');
  assert.equal(now.id, 'dpetgstruct');
});

test('Replace on an added profile writes the flow\'s value beside the other flow\'s, and a value typed equal to Orca\'s is kept', () => {
  const from = read(ORANGE);
  const d = apply({ choice: 'replace', filamentId: 'k3v9q2ma', profileId: 'r8t2w5nc', flow: 'standard', changes: { nozzle_temperature: '255', fan_max_speed: '90' } }, from);
  const p = d.filaments.added[0].profiles[0];
  assert.deepEqual(p.filament_overrides, { nozzle_temperature: { standard: '255' }, fan_max_speed: '90' });
  assert.deepEqual(p.overrides, { wall_loops: '4' });
});

test('a taken name is refused by case-folded comparison, in the read the save applies to', () => {
  const petg = read().configuration.filaments.find((f) => f.id === 'dpetg');
  assert.equal(nameTaken(petg, 'draft'), true);
  assert.equal(nameTaken(petg, ' Draft '), true);
  assert.equal(nameTaken(petg, 'Dr\u200Baft'), true, 'an invisible character makes no other name');
  assert.equal(nameTaken(petg, '\uFF24raft'), true, 'nor a compatibility form');
  assert.equal(nameTaken(petg, 'Low fan'), false);
  assert.throws(() => apply({ choice: 'new', filamentId: 'dpetg', profileId: 'dpetgstruct', name: 'DRAFT', purpose: 'x', changes: {} }), NameTaken);
});

test('Replace of a profile removed meanwhile becomes a new profile with the old name', () => {
  const gone = { format: 2, filaments: { changed: [{ id: 'dpetg', profiles: { removed: ['dpetgpulley'] } }] } };
  const d = apply({ choice: 'replace', filamentId: 'dpetg', profileId: 'dpetgpulley', profileName: 'Pulley', start: profileOf(read().configuration, 'dpetg', 'dpetgpulley'), changes: { wall_loops: '3' } }, read(gone));
  const made = profileOf(after(d), 'dpetg', 'n3wprof1');
  assert.equal(made.name, 'Pulley');
  assert.equal(made.layers, 'thin');
  assert.equal(made.overrides.wall_loops, '3');
});

test('the dialog\'s lines: the flow line while a setting kept for each flow is changed, the nozzle line while layer height is', () => {
  assert.deepEqual(dialogLines({ wall_loops: '5' }, TABLE, 'high_flow'), []);
  assert.deepEqual(dialogLines({ nozzle_temperature: '250', layer_height: '0.2' }, TABLE, 'high_flow'),
    ['Filament settings are saved for a High Flow nozzle.', 'Layer height and line widths are not saved. They follow the nozzle and the layers.']);
  assert.deepEqual(dialogLines({ nozzle_temperature: '250' }, TABLE, 'standard'), ['Filament settings are saved for a standard nozzle.']);
  assert.deepEqual(dialogLines({ fan_max_speed: '50' }, TABLE, 'standard'), [], 'a filament setting kept once');
});

// ---- saving through the fake front server

function page({ changes = { wall_loops: '5', nozzle_temperature: '250' }, profileId = 'dpetgstruct' } = {}) {
  const clock = new FakeClock();
  const server = new FakeFrontServer({ keepsConfiguration: true });
  const store = createStore();
  const api = createApi({ transport: server.transport, clock, version: VERSION, currentGroup: () => store.get().group, random: () => 0.5 });
  const resolved = { filaments: [{ id: 'dpetg', name: 'PETG', catalog_filament: 'Generic PETG', profiles: DEF.filaments[0].profiles.map((p) => ({ id: p.id, name: p.name, layers: p.layers, nozzle_flow: 'high_flow' })) }] };
  store.set({ group: GROUP, settingsTable: TABLE, configuration: resolved,
    plate: { filament: 'PETG', profile: 'Structural', filamentId: 'dpetg', profileId, sliceFor: { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' } } });
  const used = [];
  const reloads = [];
  let current = { ...changes };
  const settings = {
    changes: () => Object.entries(current).map(([name, value]) => ({ name, value })),
    useProfile: (choice) => { used.push(choice); current = {}; },
  };
  let n = 0;
  const saver = createProfileSaver({ api, clock, store, settings, reloadConfiguration: (o) => { reloads.push(o); return Promise.resolve(); }, newId: () => `n3wprof${(n += 1)}` });
  return { server, store, saver, used, reloads };
}

test('a new profile is saved: the plate uses it with no changes, the configuration is read as the user\'s own save, and the panel says so', async () => {
  const p = page();
  assert.deepEqual(p.saver.start(), { filament: 'PETG', profile: 'Structural', layers: 'Medium', lines: ['Filament settings are saved for a High Flow nozzle.'] });
  const outcome = await p.saver.save({ choice: 'new', name: ' Low fan ', purpose: 'less fan' });
  assert.deepEqual(outcome, { kind: 'saved', what: 'Saved Low fan for PETG. Everyone in 6238 (Popcorn Penguins) can now choose it.' });
  assert.deepEqual(p.reloads, [{ ownSave: true }]);
  assert.deepEqual(p.used, [{ filamentId: 'dpetg', profileId: 'n3wprof1', name: 'Low fan' }]);
  const kept = p.server.kept.answer();
  assert.deepEqual(profileOf(kept.configuration, 'dpetg', 'n3wprof1').filament_overrides, { nozzle_temperature: { high_flow: '250' } });
});

test('a new profile of Only me is saved with no word of everyone', async () => {
  const p = page();
  p.store.set({ user: ME.user, group: ME.user.id });
  const outcome = await p.saver.save({ choice: 'new', name: 'Low fan', purpose: 'less fan' });
  assert.deepEqual(outcome, { kind: 'saved', what: 'Saved Low fan for PETG.' });
});

test('Replace is saved: the plate keeps the profile with no changes, and the panel names it', async () => {
  const p = page();
  const outcome = await p.saver.save({ choice: 'replace' });
  assert.deepEqual(outcome, { kind: 'saved', what: 'Saved the new settings of Structural.' });
  assert.deepEqual(p.used, [{ filamentId: 'dpetg', profileId: 'dpetgstruct', name: 'Structural' }]);
  assert.equal(profileOf(p.server.kept.answer().configuration, 'dpetg', 'dpetgstruct').overrides.wall_loops, '5');
});

test('a taken name is said as typed and nothing is written', async () => {
  const p = page();
  assert.equal(p.saver.taken('mount'), true);
  const outcome = await p.saver.save({ choice: 'new', name: 'Mount', purpose: 'x' });
  assert.deepEqual(outcome, { kind: 'taken', what: 'PETG already has a profile named Mount. Choose another name.' });
  assert.equal(p.server.kept.revision, null);
  assert.deepEqual(p.used, []);
});

// The dialog opened (it reads the configuration then), and another user's save after that.
async function openedThenSaved(p, differences) {
  p.saver.start();
  await p.saver.ready();
  p.server.saveFirst({ differences, by: 'Sam Rivera' });
}

test('another user saved first: their save is named, Save again adds the profile to theirs', async () => {
  const p = page();
  await openedThenSaved(p, { format: 2 });
  const first = await p.saver.save({ choice: 'new', name: 'Low fan', purpose: 'less fan' });
  assert.equal(first.kind, 'conflict');
  assert.match(first.what, /^Sam Rivera saved a change at .+, after you opened this screen\.$/);
  assert.equal(first.todo, 'Save again to add your change to theirs, or leave without saving.');
  assert.equal(first.again, true);
  const second = await p.saver.again();
  assert.equal(second.kind, 'saved');
  assert.ok(profileOf(p.server.kept.answer().configuration, 'dpetg', 'n3wprof1'));
});

test('Save again with the name now taken by the other user\'s save shows the taken-name line', async () => {
  const p = page();
  await openedThenSaved(p, { format: 2, filaments: { changed: [{ id: 'dpetg', profiles: { added: [{ id: 'abcdefgh', name: 'Low fan', purpose: 'theirs', layers: 'medium' }] } }] } });
  const first = await p.saver.save({ choice: 'new', name: 'Low fan', purpose: 'mine' });
  assert.equal(first.kind, 'conflict');
  assert.equal(first.todo, 'Save again to replace their change with yours, or leave without saving.', 'their change was to PETG itself');
  assert.deepEqual(await p.saver.again(), { kind: 'taken', what: 'PETG already has a profile named Low fan. Choose another name.' });
});

test('Save again of Replace after the profile was removed makes a new profile of the old name', async () => {
  const p = page({ profileId: 'dpetgpulley' });
  await openedThenSaved(p, { format: 2, filaments: { changed: [{ id: 'dpetg', profiles: { removed: ['dpetgpulley'] } }] } });
  const first = await p.saver.save({ choice: 'replace' });
  assert.equal(first.kind, 'conflict');
  assert.equal(first.again, true, 'Save again is offered: it saves a new profile');
  const second = await p.saver.again();
  assert.equal(second.kind, 'saved');
  const made = profileOf(p.server.kept.answer().configuration, 'dpetg', 'n3wprof1');
  assert.equal(made.name, 'Pulley');
  assert.deepEqual(p.used, [{ filamentId: 'dpetg', profileId: 'n3wprof1', name: 'Pulley' }]);
});

test('Leave without saving drops the conflict: nothing is written and Save again has nothing to save', async () => {
  const p = page();
  await openedThenSaved(p, { format: 2 });
  const revision = p.server.kept.revision;
  await p.saver.save({ choice: 'new', name: 'Low fan', purpose: 'less fan' });
  p.saver.leave();
  assert.equal(await p.saver.again(), null);
  assert.equal(p.server.kept.revision, revision);
  assert.deepEqual(p.used, []);
});

test('the filament removed meanwhile: nothing can be saved, the changes stay', async () => {
  const p = page();
  await openedThenSaved(p, { format: 2, filaments: { removed: ['dpetg'] } });
  const first = await p.saver.save({ choice: 'new', name: 'Low fan', purpose: 'less fan' });
  assert.equal(first.kind, 'conflict');
  assert.equal(first.again, false);
  assert.match(first.what, /^Sam Rivera removed PETG at .+, after you opened this screen\.$/);
  assert.equal(first.todo, 'Your changes stay in advanced settings.');
});

test('a save the front server refuses is a failure of the service, its detail kept for Details', async () => {
  const p = page();
  p.server.refuseConfiguration('PUT', '/api/configuration', 'configuration-invalid.json');
  const outcome = await p.saver.save({ choice: 'new', name: 'Low fan', purpose: 'less fan' });
  assert.equal(outcome.kind, 'failed');
  assert.equal(outcome.what, 'Something went wrong inside PenguinSlicer.');
  assert.equal(outcome.todo, 'Tell PenguinSlicer developers what you were doing when it happened.');
  assert.ok(outcome.details);
  assert.deepEqual(p.used, []);
  await settle();
});
