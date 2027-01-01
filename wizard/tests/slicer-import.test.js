// The section Import from Bambu Studio or Orca Slicer drawn in a host (src/config/slicer-import/
// slicer-import.js), with the fake host and a fake document, and what Add saves (import-plan.js): the
// presets found as rows with their boxes, names and filaments, the ones that cannot be added with the
// reason, one save of everything ticked, a refusal naming the preset and its setting, and the page's
// line. What a preset's values become is slicer-import-values.test.js.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { startingChoices } from '../src/config/slicer-import/import-plan.js';
import { createSlicerImportSection } from '../src/config/slicer-import/slicer-import.js';
import { checkSection, filamentSectionId } from '../src/config/sections.js';
import { createStore } from '../src/state.js';
import { FakeConfigHost } from './fakes/config-host.js';
import { installDocument } from './fakes/dom.js';

const read = (path) => readFileSync(new URL(`../../${path}`, import.meta.url), 'utf8');
const example = (path) => JSON.parse(read(`contracts/examples/${path}.json`));
const NEW = example('wizard-front/configuration-new');
const TABLE = { ...JSON.parse(read('slice/src/penguin_slice/settings/table.json')), catalog: example('settings-table-2').catalog };
const PROCESS = example('slicer-import/process-preset');
const FILAMENT = example('slicer-import/filament-preset');
const REFUSED_LINE = ['Printer', { name: 'Shop printer', printer_settings_id: 'Shop printer', inherits: 'Bambu Lab H2S 0.4 nozzle' }];

class Host extends FakeConfigHost {
  draw(...args) {
    this.element = globalThis.document.createElement('section');
    return super.draw(...args);
  }
}

function find(node, holds, out = []) {
  if (holds(node)) out.push(node);
  for (const child of node.children ?? []) find(child, holds, out);
  return out;
}
const texts = (node) => find(node, (n) => n.textContent && !(n.children ?? []).length).map((n) => n.textContent);
const fire = (node, type) => { for (const listener of node.listeners.get(type) ?? []) listener({ target: node }); };
const until = async (holds) => { while (!holds()) await new Promise((resolve) => { setImmediate(resolve); }); };

function setUp({ configuration = NEW, api = {} } = {}) {
  installDocument();
  const store = createStore();
  store.set({ printers: example('wizard-front/printers'), settingsTable: TABLE });
  const saves = [];
  const lines = [];
  const state = { read: structuredClone(configuration) };
  let n = 0;
  const section = createSlicerImportSection({
    store, newId: () => `new${n++}`, pageLine: (what, fields) => lines.push({ what, ...fields }),
    api: {
      post: async (path, { json }) => ({ ok: true, body: example(`slicer-import/entries-by-${json.printers.length ? 'printer' : 'name'}`) }),
      get: async () => ({ ok: true, body: example('slicer-import/filament-values') }),
      ...api,
    },
  });
  const host = new Host({ context: { store, configuration: { current: () => state.read, save: async (spec) => { saves.push(spec); return true; } } } });
  const screen = host.draw(section);
  const pick = (...presets) => {
    const [input] = find(host.element, (e) => e.tagName === 'INPUT' && e.type === 'file');
    input.files = presets.map(([name, preset]) => new File([typeof preset === 'string' ? preset : JSON.stringify(preset)], `${name}.json`));
    fire(input, 'change');
  };
  const choose = async (...presets) => {
    pick(...presets);
    await until(() => !texts(host.element).includes('Reading the presets…'));
  };
  const rowsOf = () => find(host.element, (e) => e.tagName === 'LI' && e.dataset.preset).map((li) => ({
    li, name: li.dataset.preset, words: texts(li),
    box: find(li, (e) => e.type === 'checkbox')[0], field: find(li, (e) => e.type === 'text')[0], target: find(li, (e) => e.tagName === 'SELECT')[0],
  }));
  return { section, host, screen, pick, choose, saves, lines, state, rows: rowsOf };
}
const both = [['Workshop', FILAMENT], ['Strong', PROCESS]];

test('the section: an action after Add a filament, one button until files are chosen', () => {
  const { section, host } = setUp();
  assert.doesNotThrow(() => checkSection(section));
  assert.deepEqual([section.id, section.label, section.add], ['slicer_import', 'Import from Bambu Studio or Orca Slicer', true]);
  assert.equal(host.line, 'Your own filament and process presets, for 6238 (Popcorn Penguins)');
  assert.deepEqual(texts(host.element), ['Choose files']);
  assert.deepEqual([host.formSpec.dirty(), host.formSpec.valid()], [false, false]);
});

test('each preset is a row with its box, name and what is not taken; a process preset goes under the filament beside it', async () => {
  const { host, choose, rows } = setUp();
  await choose(...both, REFUSED_LINE, ['notes', 'x']);
  const [filament, print] = rows();
  assert.deepEqual([filament.box.checked, filament.field.value, filament.target], [true, 'Workshop PETG', undefined]);
  for (const words of ['Workshop PETG @BBL H2S', 'Based on Generic PETG @BBL H2S', '4 changed settings taken.', 'Not taken, because PenguinSlicer does not accept custom G-code: Start G-code.']) {
    assert.ok(filament.words.includes(words), words);
  }
  assert.deepEqual([print.box.checked, print.field.value], [true, 'Strong bracket']);
  assert.ok(print.words.includes('Medium layers, 0.2 mm, the nearest to the preset\'s 0.21 mm.'));
  assert.ok(print.words.includes('Not taken, because PenguinSlicer sets these from the nozzle and the layers: Outer wall (Line width).'));
  assert.deepEqual(print.target.children.map((o) => o.textContent), ['Workshop PETG', ...NEW.configuration.filaments.map((f) => f.name).sort()]);
  const refused = find(host.element, (e) => e.className.includes('cfg-import-refused')).map(texts);
  assert.deepEqual(refused, [
    ['Shop printer', 'A printer preset. Add printers in the Printers section.'], ['notes.json', 'Not a preset of Bambu Studio or Orca Slicer.'],
  ]);
  assert.deepEqual([host.formSpec.dirty(), host.formSpec.valid(), host.formSpec.button], [true, true, 'Add']);
});

test('a row of a preset in Bambu Studio\'s naming says the preset it is based on, and the filament of PenguinSlicer used', async () => {
  const { choose, rows } = setUp();
  await choose(['a', { ...FILAMENT, inherits: 'Generic PETG @BBL H2S 0.4 nozzle' }], ['b', PROCESS]);
  assert.deepEqual(rows()[0].words.slice(1, 4), [
    'Based on Generic PETG @BBL H2S 0.4 nozzle', '4 changed settings taken.',
    'The other settings come from PenguinSlicer\'s filament Generic PETG @BBL H2S. They can differ from those of Generic PETG @BBL H2S 0.4 nozzle.',
  ]);
  assert.ok(rows()[1].words.includes('Not taken, because PenguinSlicer runs no post-processing scripts: Post-processing scripts.'));
});

test('a row names at most 30 settings of one reason, and says how many more', async () => {
  const { choose, rows } = setUp();
  const many = (n) => ({ ...PROCESS, enable_height_slowdown: '0', ...Object.fromEntries(Array.from({ length: n }, (_, i) => [`made_up_${i}`, '1'])) });
  await choose(['a', many(29)], ['b', many(31)]);
  const last = (row) => row.words.find((w) => w.includes('has no such setting'));
  assert.ok(last(rows()[0]).endsWith(', Made up 28.'), last(rows()[0]));
  assert.ok(last(rows()[1]).endsWith(', Made up 28, and 2 more.'), last(rows()[1]));
});

test('a fault of the reading itself ends the reading with what to do, and is raised as the page\'s error', async (t) => {
  const { host, choose, lines } = setUp();
  const raised = [];
  globalThis.reportError = (error) => raised.push(error.message);
  t.after(() => { delete globalThis.reportError; });
  t.mock.method(globalThis.TextDecoder.prototype, 'decode', () => { throw new TypeError('no such decoder'); });
  await choose(...both);
  t.mock.restoreAll();
  assert.ok(texts(host.element).includes('PenguinSlicer could not read these files.'));
  assert.ok(texts(host.element).includes('Choose other files'));
  assert.deepEqual([raised, lines, host.formSpec.valid()], [['no such decoder'], [], false]);
  await choose(...both);
  assert.equal(host.formSpec.valid(), true, 'the next choice is read');
});

test('files chosen while others are read take their place, whichever are read first', async () => {
  const held = [];
  const { choose, pick, rows, lines } = setUp({
    api: { get: () => new Promise((resolve) => { held.push(() => resolve({ ok: true, body: example('slicer-import/filament-values') })); }) },
  });
  pick(['Workshop', FILAMENT]);
  await until(() => held.length === 1);
  await choose(['Strong', PROCESS]);
  assert.deepEqual(rows().map((r) => r.name), ['Strong bracket']);
  held[0]();
  for (let n = 0; n < 5; n += 1) await new Promise((resolve) => { setImmediate(resolve); });
  assert.deepEqual([rows().map((r) => r.name), lines.length], [['Strong bracket'], 1]);
});

test('Add is one save: the filament with its process preset\'s profile, which carries the filament\'s changes', async () => {
  const { host, choose, saves, state, rows } = setUp();
  await choose(...both);
  rows()[0].field.value = 'Shop PETG';
  fire(rows()[0].field, 'input');
  await host.formSpec.save();
  const [spec] = saves;
  const once = spec.apply(structuredClone(state.read.differences), state.read);
  assert.deepEqual(spec.apply(structuredClone(state.read.differences), state.read), once, 'Save again applies the same, with the same ids');
  const filament = once.filaments.added.at(-1);
  const [asked] = example('slicer-import/profiles-check-request').profiles;
  assert.deepEqual([filament.name, filament.catalog_filament, filament.profiles.length], ['Shop PETG', 'Generic PETG', 1]);
  const { id: _id, ...profile } = filament.profiles[0];
  assert.deepEqual(profile, {
    name: 'Strong bracket', purpose: 'Imported, based on 0.20mm High Quality @BBL H2S', layers: 'medium', overrides: asked.overrides, filament_overrides: asked.filament_overrides,
  });
  assert.deepEqual(spec.line, { what: 'filament', how: 'added', name: 'Shop PETG', profiles: ['Strong bracket'] });
  assert.deepEqual(spec.then, { section: filamentSectionId(filament.id), screen: null, params: { added: ['Added the filament Shop PETG, with the profile Strong bracket.'] } });
});

test('a filament with no process preset gets the profile Add a filament gives, with its changes', async () => {
  const { host, choose, saves, state, rows } = setUp();
  await choose(...both);
  const [, print] = rows();
  print.box.checked = false;
  fire(print.box, 'change');
  await host.formSpec.save();
  const { profiles } = saves[0].apply(structuredClone(state.read.differences), state.read).filaments.added.at(-1);
  assert.deepEqual(profiles.map((p) => [p.name, p.layers, p.overrides, p.filament_overrides.fan_max_speed]), [['Standard', 'medium', undefined, '60']]);
});

test('a profile goes under a filament the configuration has: with the changes all its profiles share, and there when its own is left out', async () => {
  const { host, choose, saves, state, rows } = setUp();
  await choose(...both);
  const [filament, print] = rows();
  filament.box.checked = false;
  fire(filament.box, 'change');
  const names = print.target.children.map((o) => o.textContent);
  assert.ok(!names.includes('Workshop PETG'));
  assert.equal(print.target.value, print.target.children[0].value, 'the first filament left');
  const gflex = state.read.configuration.filaments.find((f) => f.name === 'G-Flex PETG');
  print.target.value = `filament:${gflex.id}`;
  fire(print.target, 'change');
  await host.formSpec.save();
  const next = saves[0].apply(structuredClone(state.read.differences), state.read);
  const added = next.filaments.changed.find((f) => f.id === gflex.id).profiles.added.at(-1);
  assert.equal(added.name, 'Strong bracket');
  assert.deepEqual(added.filament_overrides, gflex.profiles[0].filament_overrides, 'it stays G-Flex PETG');
  assert.deepEqual(saves[0].line, { what: 'profile', how: 'added', name: 'Strong bracket', filament: 'G-Flex PETG' });
});

test('a process preset starts under the filament its own file brings, else the first of the import', () => {
  const row = (id, kind, file) => ({ id, kind, file, source: id, parent: 'p' });
  const rows = [row('fa', 'filament', 'a.zip'), row('fb', 'filament', 'b.zip'), row('pb', 'print', 'b.zip'), row('pc', 'print', 'c.json')];
  const choices = startingChoices(rows, NEW.configuration);
  assert.deepEqual([choices.get('pb').target, choices.get('pc').target], ['row:fb', 'row:fa']);
});

test('names: one already used is numbered, one made equal is refused under its field, and markup stays text', async () => {
  const { host, choose, rows } = setUp();
  await choose(['a', { ...FILAMENT, name: 'Black PETG' }], ['b', { ...PROCESS, name: '<img src=x>\u0000' }], ['c', PROCESS], ['d', PROCESS]);
  const [filament, odd, one, two] = rows();
  assert.equal(filament.field.value, 'Black PETG 2');
  assert.equal(odd.field.value, '<img src=x>');
  assert.deepEqual([one.field.value, two.field.value], ['Strong bracket', 'Strong bracket 2']);
  two.field.value = 'Strong bracket';
  fire(two.field, 'input');
  assert.equal(host.formSpec.valid(), false);
  assert.equal(texts(two.li).filter((t) => t.includes('already')).length, 1);
  two.box.checked = false;
  fire(two.box, 'change');
  assert.equal(host.formSpec.valid(), true, 'a name left out is in nobody\'s way');
});

test('the same filament for several printers is ticked once, one for a printer of the configuration before the others', () => {
  const row = (id, source, yours) => ({ id, kind: 'filament', file: 'a.zip', source, parent: 'p', yours });
  const rows = [row('a', 'Shop PETG @BBL A1', false), row('b', 'Shop PETG @BBL H2S', true), row('c', 'shop petg @BBL X1C', true), row('d', 'Other', false)];
  const choices = startingChoices(rows, { filaments: [] });
  assert.deepEqual(rows.map((r) => choices.get(r.id).ticked), [false, true, false, true]);
});

test('past 20 filaments Add is off with its reason', async () => {
  const full = structuredClone(NEW);
  full.configuration.filaments = Array.from({ length: 19 }, (_, i) => ({ id: `f${i}`, name: `F${i}`, catalog_filament: 'Generic PETG', profiles: [{ id: `p${i}`, name: 'Standard', layers: 'medium' }] }));
  const { host, choose, rows } = setUp({ configuration: full });
  await choose(['a', FILAMENT], ['b', { ...FILAMENT, name: 'Workshop PETG @BBL H2S 0.6 nozzle' }], ['c', { ...FILAMENT, name: 'Other' }]);
  assert.deepEqual(rows().map((r) => r.box.checked), [true, false, false], 'there is room for one');
  rows()[2].box.checked = true;
  fire(rows()[2].box, 'change');
  assert.deepEqual([host.formSpec.valid(), host.formSpec.buttonOff()], [false, 'The configuration holds at most 20 filaments.']);
});

test('past 20 profiles of one filament Add is off with its reason', async () => {
  const full = structuredClone(NEW);
  const [held] = full.configuration.filaments.sort((a, b) => a.name.localeCompare(b.name));
  held.profiles = Array.from({ length: 19 }, (_, i) => ({ id: `p${i}`, name: `P${i}`, layers: 'medium' }));
  const { host, choose, rows } = setUp({ configuration: full });
  await choose(['a', PROCESS], ['b', PROCESS]);
  assert.deepEqual(rows().map((r) => r.box.checked), [true, false]);
  rows()[1].box.checked = true;
  fire(rows()[1].box, 'change');
  assert.deepEqual([host.formSpec.valid(), host.formSpec.buttonOff()], [false, `${held.name} holds at most 20 profiles.`]);
});

test('a filament another user removed meanwhile turns Add off, saying so', async () => {
  const { host, choose, state, rows } = setUp();
  await choose(['a', PROCESS]);
  const [value] = [rows()[0].target.value.slice('filament:'.length)];
  state.read.configuration.filaments = state.read.configuration.filaments.filter((f) => f.id !== value);
  assert.equal(host.formSpec.valid(), false);
  assert.equal(host.formSpec.buttonOff(), 'Another user removed the filament of Strong bracket. Choose another.');
});

test('a save refused names the preset and its setting, for a filament\'s own change the filament', async () => {
  const { host, choose, saves, state } = setUp();
  await choose(...both);
  await host.formSpec.save();
  const [spec] = saves;
  const next = spec.apply(structuredClone(state.read.differences), state.read);
  const path = `filaments.added[${next.filaments.added.length - 1}].profiles[0]`;
  const refused = (detail, where = { path }) => spec.refused({ detail, where })?.what;
  assert.equal(refused('slice.bad_overrides, wall_loops: 5 is above'), 'PenguinSlicer does not accept the setting Wall loops of Strong bracket, so nothing was added.');
  assert.equal(refused('slice.bad_filament_overrides, fan_max_speed: 60'), 'PenguinSlicer does not accept the setting Fan speed (max fan speed threshold) of Workshop PETG @BBL H2S, so nothing was added.');
  assert.equal(refused('of no setting'), 'PenguinSlicer does not accept Strong bracket, so nothing was added.');
  assert.equal(refused('x', { path: 'download_printers[0]' }), undefined, 'the service\'s own words for anything else');
});

test('one line for each choice of files, with counts and names of settings PenguinSlicer knows, and nothing else of them', async () => {
  const { choose, lines } = setUp();
  await choose(...both, REFUSED_LINE, ['d', { ...PROCESS, 'A name of Someone': '1', own_setting: '3' }]);
  assert.deepEqual(lines, [{
    what: 'slicer_presets_read', file_kinds: { json: 4 }, file_faults: {}, program: null, program_version: '2.4.0.5',
    presets: { filament: 1, process: 2, printer: 1 }, offered: { filament: 1, process: 2 }, refused: { printer: 1 },
    not_taken: ['filament_start_gcode', 'post_process', 'outer_wall_line_width', 'inner_wall_speed', 'enable_height_slowdown'], not_taken_unknown: 2,
  }]);
});

test('a request refused shows its words; files chosen again take the place of the first; nothing is drawn once closed', async () => {
  const report = { message: 'PenguinSlicer cannot reach its slicing service right now.', remedy: 'Try again in a minute.' };
  const down = setUp({ api: { post: async () => ({ ok: false, report }) } });
  await down.choose(...both);
  assert.ok(texts(down.host.element).includes(report.message));
  assert.deepEqual([down.host.formSpec.valid(), down.lines], [false, []]);

  let values = 0;
  const { host, screen, pick, choose, rows, lines } = setUp({ api: { get: async () => { values += 1; return { ok: true, body: example('slicer-import/filament-values') }; } } });
  await choose(...both);
  await choose(['Strong', PROCESS]);
  assert.deepEqual(rows().map((r) => r.name), ['Strong bracket']);
  assert.ok(texts(host.element).includes('Choose other files'));
  pick(...both);
  screen.close();
  await until(() => values === 2);       // the last request of the reading
  await new Promise((resolve) => { setImmediate(resolve); });
  assert.deepEqual([rows(), lines.length], [[], 2]);
});
