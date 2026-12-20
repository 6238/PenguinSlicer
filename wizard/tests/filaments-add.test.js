// The section Add a filament drawn in a host (src/config/filaments/add-filament.js), with the fake
// host and a fake document: the line under its title, the offered catalog filaments read when the
// search opens and dropped when it closes, the count line, the search box and the three menus
// filtering as the user types, the rows with their boxes, Add one save of every ticked row that opens
// the first new filament's section with every added filament's line, Add off past 20 filaments, and
// the question when leaving once a box is ticked or a word typed. What the rows and the count say is
// filaments-search.test.js.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { createAddFilamentSection } from '../src/config/filaments/add-filament.js';
import { createFilamentSections } from '../src/config/filaments/filament-sections.js';
import { checkSection, filamentSectionId } from '../src/config/sections.js';
import { createStore } from '../src/state.js';
import { FakeConfigHost } from './fakes/config-host.js';
import { installDocument } from './fakes/dom.js';

const example = (path) => JSON.parse(readFileSync(new URL(`../../contracts/examples/${path}`, import.meta.url), 'utf8'));
const OFFERED = example('slice-http/catalog-offered.json');
const NEW = example('wizard-front/configuration-new.json');
const PRINTERS = example('wizard-front/printers.json');
const TABLE = example('settings-table-2.json');

class Host extends FakeConfigHost {
  constructor(context) {
    super({ context });
    this.element = globalThis.document.createElement('section');
  }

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
const fire = (node, type) => { for (const listener of node.listeners.get(type) ?? []) listener({ target: node }); };
const typeInto = (node, value) => { node.value = value; fire(node, 'input'); };
const choose = (node, value) => { node.value = value; fire(node, 'change'); };
const search = (host) => find(host.element, (n) => n.tagName === 'INPUT' && n.type === 'search')[0];
const menus = (host) => find(host.element, (n) => n.tagName === 'SELECT');
const names = (host) => find(host.element, (n) => n.className === 'cfg-r-name').map((n) => n.textContent);
const count = (host) => find(host.element, (n) => n.className === 'cfg-count')[0].textContent;
const box = (host, alias) => {
  const row = find(host.element, (n) => n.className === 'cfg-result' && texts(n).includes(alias))[0];
  return find(row, (n) => n.tagName === 'INPUT')[0];
};
const tick = (host, alias, on = true) => { const b = box(host, alias); b.checked = on; fire(b, 'change'); };
const settle = () => new Promise((resolve) => setImmediate(resolve));

function setUp({ read = NEW, answer = { ok: true, status: 200, body: OFFERED } } = {}) {
  installDocument();
  const store = createStore();
  store.set({ printers: PRINTERS, settingsTable: TABLE });
  const asked = [];
  const api = { get: async (path) => { asked.push(path); return answer; } };
  const saves = [];
  const state = { read };
  const configuration = { current: () => state.read, save: async (spec) => { saves.push(spec); return true; } };
  let n = 0;
  const section = createAddFilamentSection({ api, store, newId: () => `${'abcdefgh'[n % 8]}${String(n++).padStart(7, '0')}` });
  const host = new Host({ store, configuration });
  return { store, asked, saves, section, host, state };
}

test('the section: Add a filament, an action in blue, on its search, the line naming the Onshape group', async () => {
  const { section, host, asked } = setUp();
  assert.doesNotThrow(() => checkSection(section));
  assert.deepEqual([section.id, section.label, section.add, section.first], ['add_filament', 'Add a filament', true, 'search']);
  host.draw(section);
  assert.equal(host.titleText, null, 'a section has no title of its own');
  assert.equal(host.line, 'Filaments from PenguinSlicer\'s catalog, for 6238 (Popcorn Penguins)');
  assert.equal(host.backLabel, null);
  assert.ok(texts(host.element).includes('Reading PenguinSlicer\'s catalog…'));
  await settle();
  assert.deepEqual(asked, ['/api/catalog/offered']);
  assert.equal(count(host), '3 filaments fit your printers.');
  assert.deepEqual(names(host), ['Bambu PETG HF', 'Generic PETG', 'Generic PLA']);
  assert.ok(texts(host.element).includes('In use as Black PETG, G-Flex PETG and Orange PETG'));
  assert.equal(search(host).placeholder, 'Search by name, brand or material');
});

test('the search box and the menus filter as the user types, keeping what is ticked', async () => {
  const { section, host } = setUp();
  host.draw(section);
  await settle();
  tick(host, 'Generic PLA');
  typeInto(search(host), 'petg bambu');
  assert.deepEqual(names(host), ['Bambu PETG HF']);
  assert.equal(count(host), '3 filaments fit your printers. 1 shown.');
  typeInto(search(host), '');
  const [brand, material, printer] = menus(host);
  choose(printer, 'all');
  assert.equal(count(host), '4 filaments.');
  choose(material, 'PLA');
  assert.deepEqual(names(host), ['Generic PLA', 'Polymaker PolyLite PLA']);
  choose(brand, 'Polymaker');
  assert.deepEqual(names(host), ['Polymaker PolyLite PLA']);
  choose(brand, 'Bambu Lab');
  assert.ok(texts(host.element).includes('No filament matches. Change the search or the menus.'));
  choose(brand, '');
  assert.equal(box(host, 'Generic PLA').checked, true, 'a ticked box stays ticked');
});

test('Add is off until a box is ticked; leaving asks once a box is ticked or a word typed', async () => {
  const { section, host } = setUp();
  host.draw(section);
  await settle();
  const form = host.formSpec;
  assert.deepEqual([form.task, form.button, form.leave], ['Add a filament', 'Add', 'Leave Add a filament? What you ticked is not kept.']);
  assert.equal(form.valid(), false);
  assert.equal(form.dirty(), false);
  typeInto(search(host), 'pla');
  assert.equal(form.dirty(), true, 'a word typed');
  assert.equal(form.valid(), false);
  typeInto(search(host), '  ');
  assert.equal(form.dirty(), false);
  tick(host, 'Generic PLA');
  assert.equal(form.dirty(), true);
  assert.equal(form.valid(), true);
  assert.ok(host.changes > 0, 'the foot is drawn again');
  tick(host, 'Generic PLA', false);
  assert.equal(form.valid(), false);
  tick(host, 'Generic PLA');
  form.revert();
  assert.equal(form.dirty(), false);
  assert.equal(box(host, 'Generic PLA').checked, false);
});

test('Add saves every ticked row once and opens the first new filament\'s section with each one\'s line', async () => {
  const { section, host, saves, state, store } = setUp();
  host.draw(section);
  await settle();
  tick(host, 'Generic PLA');
  tick(host, 'Generic PETG');
  assert.equal(await host.formSpec.save(), true);
  assert.equal(saves.length, 1);
  const [spec] = saves;
  const read = state.read;
  const once = spec.apply(structuredClone(read.differences), read);
  const again = spec.apply(structuredClone(read.differences), read);
  assert.deepEqual(once, again, 'Save again applies the same filaments, the same ids');
  const added = once.filaments.added.slice(-2);
  assert.deepEqual(added.map((f) => [f.name, f.catalog_filament, f.profiles.map((p) => [p.name, p.layers])]), [
    ['Generic PETG', 'Generic PETG', [['Standard', 'medium']]], ['Generic PLA', 'Generic PLA', [['Standard', 'medium']]],
  ]);
  assert.deepEqual(spec.line, { what: 'filament', how: 'added', name: 'Generic PETG', profiles: ['Standard'] });
  assert.deepEqual([spec.then.section, spec.then.screen], [filamentSectionId(added[0].id), null]);
  // the first new filament's section, drawn from the configuration read after the save, tells
  // every filament added
  state.read = { ...read, configuration: { ...read.configuration, filaments: [...read.configuration.filaments, ...added] } };
  const filaments = createFilamentSections({ store });
  const opened = filaments.sections(state.read).find((s) => s.id === spec.then.section);
  host.draw(opened, opened.first, spec.then.params);
  assert.deepEqual(host.told.at(-1), { kind: 'ok', text: 'Added the filament Generic PETG, with the profile Standard. Added the filament Generic PLA, with the profile Standard.' });
  host.draw(opened, opened.first, spec.then.params);
  assert.equal(host.told.length, 1, 'told once, not again when the screen is drawn again');
});

test('past 20 filaments Add is off, its reason as the button\'s tooltip', async () => {
  const full = structuredClone(NEW);
  full.configuration.filaments = Array.from({ length: 19 }, (_, i) => ({ id: `f${i}`, name: `F${i}`, catalog_filament: 'Generic PETG', profiles: [] }));
  const { section, host } = setUp({ read: full });
  host.draw(section);
  await settle();
  const REASON = 'The configuration holds at most 20 filaments.';
  tick(host, 'Generic PLA');
  assert.equal(host.formSpec.valid(), true);
  tick(host, 'Generic PETG');
  assert.equal(host.formSpec.valid(), false);
  assert.equal(host.formSpec.buttonOff(), REASON);
  assert.ok(!texts(host.element).includes(REASON), 'the tooltip only, as the spec and the mockup say');
});

test('after another user\'s save brings the configuration near 20, Add is off against the newer read, with its reason', async () => {
  const many = (n) => {
    const read = structuredClone(NEW);
    read.configuration.filaments = Array.from({ length: n }, (_, i) => ({ id: `f${i}`, name: `F${i}`, catalog_filament: 'Generic PETG', profiles: [] }));
    return read;
  };
  const { section, host, state } = setUp({ read: many(18) });
  host.draw(section);
  await settle();
  tick(host, 'Generic PLA');
  tick(host, 'Generic PETG');
  assert.equal(host.formSpec.valid(), true);
  // the area takes the newer read at a conflict (area.js), then asks the form again
  state.read = many(19);
  assert.equal(host.formSpec.valid(), false);
  assert.equal(host.formSpec.buttonOff(), 'The configuration holds at most 20 filaments.');
});

test('the offered catalog filaments failing: the request\'s own words, and Add stays off', async () => {
  const report = { code: 'front.slice_unreachable', message: 'PenguinSlicer cannot reach its slicing service right now.', remedy: 'Try again in a minute.' };
  const { section, host } = setUp({ answer: { ok: false, status: 503, report } });
  host.draw(section);
  await settle();
  const all = texts(host.element);
  assert.ok(all.includes(report.message) && all.includes(report.remedy));
  assert.equal(host.formSpec.valid(), false);
});

test('the offered catalog filaments are dropped when the search closes, and read again when it opens', async () => {
  const { section, host, asked } = setUp();
  const screen = host.draw(section);
  await settle();
  screen.close();
  assert.equal(names(host).length, 3);
  host.draw(section);
  await settle();
  assert.deepEqual(asked, ['/api/catalog/offered', '/api/catalog/offered']);
});

test('an answer arriving after the search closed draws nothing', async () => {
  const { section, host, asked } = setUp();
  const screen = host.draw(section);
  screen.close();
  await settle();
  assert.equal(asked.length, 1);
  assert.deepEqual(names(host), [], 'nothing drawn after the close');
});
