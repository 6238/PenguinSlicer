// A filament's section drawn in a host (src/config/filaments/filament-sections.js, in the interface
// of src/config/sections.js), with the fake host and a fake document: one section for each filament,
// alphabetically under "Filaments"; its screen lists the profiles' rows, Add a profile, then This
// filament with Name and From PenguinSlicer's catalog and the catalog filament's line; its one form
// renames by one save through the area's configuration, refusing what the front server would refuse;
// Remove this filament asks in place of the foot and is off for the only filament. The words are
// tested in filaments-model.test.js; the area's frame drawing this in Chromium is
// tests_browser/test_config_filaments.py.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { createFilamentSections } from '../src/config/filaments/filament-sections.js';
import { checkSection, FILAMENT_SCREENS, filamentSectionId } from '../src/config/sections.js';
import { createStore } from '../src/state.js';
import { FakeConfigHost } from './fakes/config-host.js';
import { installDocument } from './fakes/dom.js';
import { builtInDefaultAnswer } from './fakes/front_server.js';

const example = (path) => JSON.parse(readFileSync(new URL(`../../contracts/examples/${path}`, import.meta.url), 'utf8'));
const NEW = example('wizard-front/configuration-new.json');

class Host extends FakeConfigHost {
  constructor(context) {
    super({ context });
    this.element = globalThis.document.createElement('section');
  }

  // each screen in a body of its own, as the area gives it
  draw(...args) {
    this.element = globalThis.document.createElement('section');
    return super.draw(...args);
  }
}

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
const control = (node, text) => find(node, (n) => n.tagName === 'BUTTON' && (n.textContent === text || texts(n)[0] === text))[0];
const press = (node) => { for (const listener of node.listeners.get('click') ?? []) listener({}); };
const typeInto = (node, value) => { node.value = value; for (const listener of node.listeners.get('input') ?? []) listener({}); };
const nameInput = (host) => find(host.element, (n) => n.tagName === 'INPUT')[0];

function setUp({ read = NEW, entries = null, profileScreens = {} } = {}) {
  installDocument();
  const store = createStore();
  store.set({ catalogEntries: entries });
  const saves = [];
  const configuration = { current: () => read, save: async (spec) => { saves.push(spec); return true; } };
  const provider = createFilamentSections({ store, profileScreens });
  const host = new Host({ store, configuration });
  const sectionOf = (id) => provider.sections(read).find((s) => s.id === filamentSectionId(id));
  return { store, saves, provider, host, sectionOf, read };
}

test('one section for each filament, alphabetically, the first under the heading Filaments, with 3W3\'s screens among its own', () => {
  const profile = () => {};
  const { provider } = setUp({ profileScreens: { [FILAMENT_SCREENS.profile]: profile } });
  assert.equal(provider.id, 'filaments');
  assert.deepEqual(provider.sections(null), []);
  const sections = provider.sections(NEW);
  for (const section of sections) assert.doesNotThrow(() => checkSection(section));
  assert.deepEqual(sections.map((s) => [s.id, s.label, s.heading ?? null]), [
    ['filament_dpetg', 'Black PETG', 'Filaments'], ['filament_dgflex', 'G-Flex PETG', null], ['filament_k3v9q2ma', 'Orange PETG', null],
  ]);
  assert.equal(sections[0].first, FILAMENT_SCREENS.section);
  assert.equal(sections[0].screens[FILAMENT_SCREENS.profile], profile);
});

test('the section\'s screen: the profiles\' rows, Add a profile, then This filament with its catalog filament', () => {
  const { host, sectionOf } = setUp();
  host.draw(sectionOf('dpetg'));
  const all = texts(host.element);
  for (const expected of [
    'Profiles', 'Structural', 'bearing blocks, brackets and other parts that carry load · Thick', 'Add a profile',
    'This filament', 'Name', 'From PenguinSlicer\'s catalog', 'Generic PETG',
  ]) assert.ok(all.includes(expected), expected);
  assert.equal(nameInput(host).value, 'Black PETG');
  assert.equal(host.backLabel, null, 'a section has no way back');
  press(control(host.element, 'Structural'));
  assert.deepEqual(host.opened.at(-1), { section: 'filament_dpetg', screen: 'profile', params: { filament: 'dpetg', profile: 'dpetgstruct' } });
  press(control(host.element, 'Add a profile'));
  assert.deepEqual(host.opened.at(-1), { section: 'filament_dpetg', screen: 'add_profile', params: { filament: 'dpetg' } });
});

test('the catalog filament\'s line follows the catalog entries the page reads, until the screen is left', () => {
  const lost = { filaments: [], lost: { printers: [], filaments: ['Generic PETG'] } };
  const { host, sectionOf, store } = setUp();
  const screen = host.draw(sectionOf('dpetg'));
  const LOST = 'PenguinSlicer can no longer slice with this filament. Add another filament and remove this one.';
  assert.ok(!texts(host.element).includes(LOST));
  store.set({ catalogEntries: lost });
  assert.ok(texts(host.element).includes(LOST));
  screen.close();
  store.set({ catalogEntries: null });
  assert.ok(texts(host.element).includes(LOST), 'a screen left draws nothing more');
});

test('Name: Save is on once it differs, off with the reason under the field, and Revert puts it back', () => {
  const { host, sectionOf } = setUp();
  host.draw(sectionOf('dpetg'));
  const form = host.formSpec;
  assert.equal(form.name, 'Black PETG');
  assert.equal(form.dirty(), false);
  typeInto(nameInput(host), 'Orange PETG');
  assert.equal(form.dirty(), true);
  assert.equal(form.valid(), false);
  assert.ok(texts(host.element).includes('Another filament is already named Orange PETG.'));
  typeInto(nameInput(host), '');
  assert.ok(texts(host.element).includes('A name has 1 to 40 characters.'));
  typeInto(nameInput(host), ' Navy PETG ');
  assert.equal(form.valid(), true);
  assert.ok(host.changes > 0, 'the foot is drawn again');
  host.pressRevert();
  assert.equal(nameInput(host).value, 'Black PETG');
  assert.equal(form.dirty(), false);
});

test('Save renames by one save of the configuration, by id, the history\'s line and the conflict\'s item given', async () => {
  const { host, sectionOf, saves, read } = setUp();
  host.draw(sectionOf('dpetg'));
  typeInto(nameInput(host), ' Navy PETG ');
  assert.equal(await host.pressSave(), true);
  const [spec] = saves;
  assert.deepEqual(spec.line(read), { what: 'filament', how: 'renamed', name: 'Navy PETG', old_name: 'Black PETG' });
  // at Save again, the old name as the newer read has it (another user renamed it Orange PETG)
  const newer = structuredClone(read);
  newer.configuration.filaments.find((f) => f.id === 'dpetg').name = 'Orange PETG';
  assert.deepEqual(spec.line(newer), { what: 'filament', how: 'renamed', name: 'Navy PETG', old_name: 'Orange PETG' });
  assert.equal(spec.itemName, 'Black PETG');
  assert.equal(spec.onItem, false);
  assert.equal(spec.item(read.configuration).id, 'dpetg');
  const differences = spec.apply(structuredClone(read.differences), read);
  assert.equal(differences.filaments.changed.find((c) => c.id === 'dpetg').name, 'Navy PETG');
  // an added filament is renamed in place
  host.draw(sectionOf('k3v9q2ma'));
  typeInto(nameInput(host), 'Amber PETG');
  await host.pressSave();
  assert.equal(saves[1].apply(structuredClone(read.differences), read).filaments.added.find((f) => f.id === 'k3v9q2ma').name, 'Amber PETG');
});

test('Remove this filament asks naming its profiles, removes by one save and opens the next filament', async () => {
  const { host, sectionOf, saves, read } = setUp();
  host.draw(sectionOf('dgflex'));
  const remove = host.formSpec.remove;
  assert.equal(remove.label, 'Remove this filament');
  assert.equal(remove.off, null);
  const ask = remove.confirm;
  assert.equal(ask.question, `Remove G-Flex PETG and its profile Standard? Everyone in ${read.name} loses them.`);
  assert.equal(ask.yes, 'Remove');
  assert.equal(await ask.onYes(), true);
  const [spec] = saves;
  assert.deepEqual(spec.line, { what: 'filament', how: 'removed', name: 'G-Flex PETG' });
  assert.deepEqual(spec.then, { section: 'filament_dpetg', screen: null });
  assert.ok(spec.apply(structuredClone(read.differences), read).filaments.removed.includes('dgflex'));
});

test('the only filament cannot be removed, with its reason', () => {
  const one = builtInDefaultAnswer('6238 (Popcorn Penguins)');
  one.configuration.filaments = one.configuration.filaments.filter((f) => f.id === 'dpla');
  const { host, sectionOf } = setUp({ read: one });
  host.draw(sectionOf('dpla'));
  assert.equal(host.formSpec.remove.off, 'The configuration needs at least one filament.');
});
