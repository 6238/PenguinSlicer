// A profile's screen and Add a profile drawn in a host (src/config/profiles/profile-screens.js, in
// the interface of src/config/sections.js), with a fake host that moves between screens as the area
// does and a fake document: the title and its line naming the filament, Name, What it is for,
// Layers, What it changes with Drop this setting, the example line, the one form with Save, Revert
// and Remove this profile; Edit advanced settings moving to the profile's advanced settings without
// the question; Add a profile with Start from; and a profile's row's line on the filament's section.
// The rules are profiles-model.test.js's; a profile's advanced settings, whose rows need a real
// document, and the area's frame drawing all of this are tests_browser/test_config_profiles.py's.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { createFilamentSections } from '../src/config/filaments/filament-sections.js';
import { createProfileScreens } from '../src/config/profiles/profile-screens.js';
import { FILAMENT_SCREENS, filamentSectionId } from '../src/config/sections.js';
import { createStore } from '../src/state.js';
import { FakeConfigHost } from './fakes/config-host.js';
import { installDocument } from './fakes/dom.js';

const example = (path) => JSON.parse(readFileSync(new URL(`../../contracts/examples/${path}`, import.meta.url), 'utf8'));
const NEW = example('wizard-front/configuration-new.json');
const TABLE = example('settings-table-2.json');
const ENTRIES = example('slice-http/catalog-entries.json');

function texts(node, out = []) {
  if (node.textContent) out.push(node.textContent);
  for (const child of node.children ?? []) texts(child, out);
  return out;
}
function find(node, test, out = []) {
  if (test(node)) out.push(node);
  for (const child of node.children ?? []) find(child, test, out);
  return out;
}
const byId = (node, id) => find(node, (n) => n.id === id)[0];
const control = (node, text) => find(node, (n) => n.tagName === 'BUTTON' && n.textContent === text)[0];
const fire = (node, type) => { for (const listener of node.listeners.get(type) ?? []) listener({ target: node }); };
const press = (node) => fire(node, 'click');
const typeInto = (node, value) => { node.value = value; fire(node, 'input'); };
const pick = (node, value) => { node.value = value; fire(node, 'change'); };

// The fake host with each screen in a body of its own, and open() drawing the screen opened as the
// area does (the screen left is closed first); `openedDirty` records whether the form reported
// changes not saved when a screen was opened, which the area's guard would ask about.
class Host extends FakeConfigHost {
  constructor(context, sections) {
    super({ context });
    this.sections = sections;
    this.element = globalThis.document.createElement('section');
    this.openedDirty = [];
  }

  draw(...args) {
    this.element = globalThis.document.createElement('section');
    return super.draw(...args);
  }

  open(section, screen, params = {}) {
    this.openedDirty.push(Boolean(this.formSpec && this.formSpec.dirty()));
    super.open(section, screen, params);
    // the advanced settings' rows need a real document: only recorded here
    if (screen === FILAMENT_SCREENS.profileAdvanced) return;
    const s = this.sections(section);
    if (s) { this.formSpec = null; this.draw(s, screen ?? s.first, params); }
  }
}

function setUp({ read = NEW, printers = null, entries = ENTRIES, api = null } = {}) {
  installDocument();
  const store = createStore();
  store.set({ settingsTable: TABLE, catalogEntries: entries, printers: printers ? { printers, connectors: [], additions: [], removed: [] } : null });
  const saves = [];
  const configuration = { current: () => read, save: async (spec) => { saves.push(spec); return true; } };
  const screens = createProfileScreens({ store, api });
  const provider = createFilamentSections({ store, profileScreens: screens });
  const sectionOf = (sectionId) => provider.sections(read).find((s) => s.id === sectionId);
  const host = new Host({ store, configuration }, sectionOf);
  const drawProfile = (filament, profile) => host.draw(sectionOf(filamentSectionId(filament)), FILAMENT_SCREENS.profile, { filament, profile });
  return { store, saves, screens, host, sectionOf, read, drawProfile };
}

test('the factory gives a profile\'s screen, Add a profile and a profile\'s advanced settings', () => {
  const { screens } = setUp();
  assert.deepEqual(Object.keys(screens).sort(), ['add_profile', 'profile', 'profile_advanced']);
});

test('a profile\'s screen: its name, then "Profile of" its filament; Name, What it is for, Layers and What it changes', () => {
  const { host, drawProfile } = setUp();
  drawProfile('dpetg', 'm4x7b2qe');
  assert.equal(host.titleText, 'Low fan');
  assert.equal(host.line, 'Profile of Black PETG');
  assert.equal(host.backLabel, 'Black PETG');
  assert.equal(byId(host.element, 'cfg-profile-name').value, 'Low fan');
  assert.equal(byId(host.element, 'cfg-profile-purpose').value, NEW.configuration.filaments[0].profiles[3].purpose);
  assert.equal(byId(host.element, 'cfg-profile-layers').value, 'thick');
  const all = texts(host.element);
  for (const expected of ['Name', 'What it is for', 'Layers', 'What it changes', 'Enable support On', 'Fan speed 50 %', 'Edit advanced settings']) assert.ok(all.includes(expected), expected);
  host.pressBack();
  assert.deepEqual(host.opened.at(-1), { section: 'filament_dpetg', screen: 'filament', params: {} });
});

test('two profiles of one name are told apart by the line naming each one\'s filament', () => {
  const { host, drawProfile } = setUp();
  drawProfile('dpetg', 'dpetgstruct');
  assert.deepEqual([host.titleText, host.line], ['Structural', 'Profile of Black PETG']);
  drawProfile('k3v9q2ma', 'r8t2w5nc');
  assert.deepEqual([host.titleText, host.line], ['Structural', 'Profile of Orange PETG']);
});

test('nothing yet: Orca\'s print settings and the catalog filament\'s values as they are', () => {
  const read = structuredClone(NEW);
  const p = read.configuration.filaments[2].profiles[0];
  p.overrides = {};
  p.filament_overrides = {};
  const { host, drawProfile } = setUp({ read });
  drawProfile('k3v9q2ma', 'r8t2w5nc');
  assert.ok(texts(host.element).includes('Nothing yet: Orca\'s print settings and Generic PETG\'s values as they are.'));
});

test('a setting PenguinSlicer no longer has: Drop this setting marks it for the Save, Keep it takes the mark back', () => {
  const { host, drawProfile } = setUp();
  drawProfile('k3v9q2ma', 'r8t2w5nc');
  const form = host.formSpec;
  assert.ok(texts(host.element).includes('sparse_infill_pattern gyroid: a setting PenguinSlicer no longer has.'));
  press(control(host.element, 'Drop this setting'));
  assert.ok(texts(host.element).includes('sparse_infill_pattern is dropped when you save.'));
  assert.equal(form.dirty(), true);
  assert.ok(host.changes > 0);
  press(control(host.element, 'Keep it'));
  assert.ok(texts(host.element).includes('sparse_infill_pattern gyroid: a setting PenguinSlicer no longer has.'));
  assert.equal(form.dirty(), false);
});

test('a profile of a lost or no longer offered catalog filament says so, following the catalog entries the page reads', () => {
  const LOST = 'PenguinSlicer can no longer slice with this filament. Add another filament and remove this one.';
  const { host, drawProfile, store } = setUp();
  const screen = drawProfile('dpetg', 'dpetgstruct');
  assert.ok(!texts(host.element).includes(LOST));
  store.set({ catalogEntries: { ...ENTRIES, lost: { printers: [], filaments: ['Generic PETG'] } } });
  assert.ok(texts(host.element).includes(LOST));
  store.set({ catalogEntries: { ...ENTRIES, filaments: [{ alias: 'Generic PETG', offered: false, profiles: [] }] } });
  assert.ok(texts(host.element).includes('No longer offered. It still slices.'));
  screen.close();
});

test('a built-in default profile\'s settings beyond the table read under Also set by', () => {
  const { host, drawProfile } = setUp();
  drawProfile('dgflex', 'dgflexstd');
  const all = texts(host.element);
  assert.ok(all.includes('Also set by Standard'));
  assert.ok(all.some((t) => t.includes('filament_id PMPE20')));
  assert.ok(!all.some((t) => t.includes('no longer has')));
});

test('Name and What it is for: refusals under the fields with Save off, control characters taken out, Revert', () => {
  const { host, drawProfile } = setUp();
  drawProfile('dpetg', 'm4x7b2qe');
  const form = host.formSpec;
  assert.equal(form.name, 'Low fan of Black PETG');
  const name = byId(host.element, 'cfg-profile-name');
  typeInto(name, 'structural');
  assert.equal(form.dirty(), true);
  assert.equal(form.valid(), false);
  assert.ok(texts(host.element).includes('Black PETG already has a profile named structural. Choose another name.'));
  typeInto(name, 'Quiet\u0007');
  assert.equal(name.value, 'Quiet');
  assert.equal(form.valid(), true);
  typeInto(byId(host.element, 'cfg-profile-purpose'), '  ');
  assert.equal(form.valid(), false);
  assert.ok(texts(host.element).includes('What it is for has 1 to 120 characters.'));
  host.pressRevert();
  assert.equal(byId(host.element, 'cfg-profile-name').value, 'Low fan');
  assert.equal(form.dirty(), false);
});

test('Save writes the profile by one save of the configuration, by id, with its line and the conflict\'s item', async () => {
  const { host, drawProfile, saves, read } = setUp();
  drawProfile('dpetg', 'dpetgstruct');
  pick(byId(host.element, 'cfg-profile-layers'), 'medium');
  typeInto(byId(host.element, 'cfg-profile-purpose'), 'Strong parts');
  assert.equal(await host.pressSave(), true);
  const [spec] = saves;
  assert.deepEqual(spec.line(read), { what: 'profile_purpose', name: 'Structural', filament: 'Black PETG' });
  assert.equal(spec.itemName, 'Structural of Black PETG');
  assert.equal(spec.onItem, true);
  assert.equal(spec.item(read.configuration).id, 'dpetgstruct');
  const differences = spec.apply(structuredClone(read.differences), read);
  const changed = differences.filaments.changed.find((c) => c.id === 'dpetg').profiles.changed.find((c) => c.id === 'dpetgstruct');
  assert.equal(changed.purpose, 'Strong parts');
  assert.equal(changed.layers, 'medium');
});

test('Layers changed: the example line follows them', () => {
  const { host, drawProfile } = setUp();
  drawProfile('dpetg', 'dpetgmount');
  const line = (all) => all.find((t) => t.startsWith('For example'));
  assert.equal(line(texts(host.element)), 'For example, on a Bambu Lab H2S with a 0.6 mm High Flow nozzle, Mount prints with Orca\'s 0.24mm Balanced Quality @BBL H2S 0.6 nozzle and these changes.');
  pick(byId(host.element, 'cfg-profile-layers'), 'thin');
  assert.equal(line(texts(host.element)), 'For example, on a Bambu Lab H2S with a 0.6 mm High Flow nozzle, Mount prints with Orca\'s 0.18mm Balanced Quality @BBL H2S 0.6 nozzle and these changes.');
});

test('the example on the Onshape group\'s first printer asks the catalog entries for its printer type and nozzle when the page holds none', async () => {
  const printers = [{ id: 'p1', name: 'Shop H2S', model: 'Bambu Lab H2S', nozzle: { diameter_mm: 0.4, flow: 'standard' }, nozzles: [{ diameter_mm: 0.4, flow: 'standard' }], model_standing: 'seen' }];
  const row = { thin: '0.16mm Standard @BBL H2S', medium: '0.20mm Standard @BBL H2S', thick: '0.24mm Standard @BBL H2S', thin_as_medium: false, thick_as_medium: false };
  const asked = [];
  let answer;
  const api = { post: (path, options) => { asked.push([path, options]); return new Promise((resolve) => { answer = resolve; }); } };
  const entries = { ...ENTRIES, layers: { 'Bambu Lab H2S 0.6 nozzle': ENTRIES.layers['Bambu Lab H2S 0.6 nozzle'] } };
  const { host, drawProfile } = setUp({ printers, entries, api });
  drawProfile('dpetg', 'dpetgmount');
  assert.ok(!texts(host.element).some((t) => t.startsWith('For example')), 'no line until the Orca print settings are known');
  assert.deepEqual(asked, [['/api/catalog/entries', { json: { printers: [{ printer: 'Bambu Lab H2S 0.4 nozzle', nozzle_flow: 'standard' }], filaments: ['Generic PETG'] }, single: true }]]);
  answer({ ok: true, body: { ...ENTRIES, layers: { 'Bambu Lab H2S 0.4 nozzle': row } } });
  await new Promise((resolve) => setImmediate(resolve));
  assert.ok(texts(host.element).includes('For example, on Shop H2S with a 0.4 mm standard nozzle, Mount prints with Orca\'s 0.20mm Standard @BBL H2S and these changes.'));
  // asked once for the page's life
  drawProfile('dpetg', 'dpetgstruct');
  assert.equal(asked.length, 1);
});

test('Remove this profile: off for the filament\'s only profile; else it asks, removes by one save and goes to the filament', async () => {
  const { host, drawProfile, saves, read } = setUp();
  drawProfile('k3v9q2ma', 'r8t2w5nc');
  assert.deepEqual([host.formSpec.remove.label, host.formSpec.remove.off], ['Remove this profile', 'Orange PETG needs at least one profile.']);
  drawProfile('dpetg', 'm4x7b2qe');
  const ask = host.formSpec.remove.confirm;
  assert.equal(host.formSpec.remove.off, null);
  assert.equal(ask.question, 'Remove Low fan from Black PETG? Parts set to print with it change to Structural, the first profile of Black PETG.');
  assert.equal(ask.yes, 'Remove');
  assert.equal(await ask.onYes(), true);
  const [spec] = saves;
  assert.deepEqual(spec.line, { what: 'profile', how: 'removed', name: 'Low fan', filament: 'Black PETG' });
  assert.deepEqual(spec.then, { section: 'filament_dpetg', screen: null });
  const differences = spec.apply(structuredClone(read.differences), read);
  assert.ok(!JSON.stringify(differences).includes('m4x7b2qe'));
});

test('Edit advanced settings opens the profile\'s advanced settings with no question, the form\'s changes kept', () => {
  const { host, drawProfile } = setUp();
  drawProfile('dpetg', 'm4x7b2qe');
  typeInto(byId(host.element, 'cfg-profile-name'), 'Quiet');
  press(control(host.element, 'Edit advanced settings'));
  assert.deepEqual(host.opened.at(-1), { section: 'filament_dpetg', screen: 'profile_advanced', params: { filament: 'dpetg', profile: 'm4x7b2qe' } });
  assert.deepEqual(host.openedDirty, [false], 'the guard sees no changes on the way to the advanced settings');
  assert.equal(host.formSpec.dirty(), true, 'and the foot still says so after');
  // a move to anywhere else asks
  host.pressBack();
  assert.deepEqual(host.openedDirty, [false, true]);
});

test('a profile no longer in the configuration draws nothing', () => {
  const { host, drawProfile } = setUp();
  assert.equal(drawProfile('dpetg', 'zzzzzzzz'), null);
  assert.equal(host.formSpec, null);
});

test('Add a profile: Name, What it is for and Start from, a task whose one button adds the profile and opens it', async () => {
  const { host, sectionOf, saves, read } = setUp();
  host.draw(sectionOf('filament_dpetg'), FILAMENT_SCREENS.addProfile, { filament: 'dpetg' });
  assert.equal(host.titleText, 'Add a profile');
  assert.equal(host.line, 'A new profile of Black PETG');
  assert.equal(host.backLabel, 'Black PETG');
  const form = host.formSpec;
  assert.deepEqual([form.task, form.button], ['Add a profile', 'Add profile']);
  const from = byId(host.element, 'cfg-add-profile-from');
  assert.deepEqual(from.children.map((o) => [o.value, o.textContent]), [['dpetgstruct', 'Structural'], ['dpetgpulley', 'Pulley'], ['dpetgmount', 'Mount'], ['m4x7b2qe', 'Low fan']]);
  assert.ok(texts(host.element).includes('The new profile starts with the layers and changes of Structural. Change them on its screen.'));
  assert.equal(form.dirty(), false);
  assert.equal(form.valid(), false);
  typeInto(byId(host.element, 'cfg-add-profile-name'), 'Low Fan');
  assert.equal(form.dirty(), true);
  assert.ok(texts(host.element).includes('Black PETG already has a profile named Low Fan. Choose another name.'));
  typeInto(byId(host.element, 'cfg-add-profile-name'), 'Quiet');
  assert.equal(form.valid(), false, 'What it is for is needed');
  typeInto(byId(host.element, 'cfg-add-profile-purpose'), 'Less noise');
  pick(from, 'dpetgpulley');
  assert.ok(texts(host.element).includes('The new profile starts with the layers and changes of Pulley. Change them on its screen.'));
  assert.equal(form.valid(), true);
  assert.equal(await host.pressSave(), true);
  const [spec] = saves;
  assert.deepEqual(spec.line, { what: 'profile', how: 'added', name: 'Quiet', filament: 'Black PETG' });
  const first = spec.apply(structuredClone(read.differences), read);
  const again = spec.apply(structuredClone(read.differences), read);
  const added = first.filaments.changed.find((c) => c.id === 'dpetg').profiles.added.at(-1);
  assert.equal(added.name, 'Quiet');
  assert.equal(added.layers, 'thin');
  assert.equal(added.overrides.wall_sequence, 'inner-outer-inner wall');
  assert.match(added.id, /^[a-z0-9]{8}$/);
  assert.equal(again.filaments.changed.find((c) => c.id === 'dpetg').profiles.added.at(-1).id, added.id, 'Save again adds the same profile');
  assert.deepEqual(spec.then, { section: 'filament_dpetg', screen: 'profile', params: { filament: 'dpetg', profile: added.id } });
});

test('a profile\'s row on its filament\'s section says when it holds a setting PenguinSlicer no longer has', () => {
  const { host, sectionOf } = setUp();
  host.draw(sectionOf('filament_k3v9q2ma'));
  assert.ok(texts(host.element).includes('Structural holds sparse_infill_pattern, a setting PenguinSlicer no longer has.'));
  host.draw(sectionOf('filament_dgflex'));
  assert.ok(!texts(host.element).some((t) => t.includes('no longer has')));
});
