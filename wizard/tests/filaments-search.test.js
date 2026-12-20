// Add a filament's search as pure functions (src/config/filaments/catalog-search.js; the wider
// profile catalog's "In the configuration area" and its details' "What a user sees"): the Onshape
// group's printer types (its supported printers' and its printer types for download, else the
// built-in default's), the count line in each form, every word matching in any order and case, the
// Brand, Material and Printer menus, each row's lines, the new filaments Add makes with names that
// never meet another filament's, and when Add is off. The screen is filaments-add.test.js.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { addLimit, groupScope, newFilaments, searchView, uniqueName } from '../src/config/filaments/catalog-search.js';
import { LINE_SENTENCE } from '../src/sentences/config-sentences.js';

const example = (path) => JSON.parse(readFileSync(new URL(`../../contracts/examples/${path}`, import.meta.url), 'utf8'));
const OFFERED = example('slice-http/catalog-offered.json');
const CATALOG = example('settings-table-2.json').catalog.printers;
const PRINTERS = example('wizard-front/printers.json').printers;
const NEW = example('wizard-front/configuration-new.json').configuration;

// The example's group: Shop H2S (supported, its 0.6 mm High Flow nozzle), Shop P1S and Garage P2S
// (not supported: outside the example's catalog), and a Bambu Lab X1 Carbon for download.
const SCOPE = groupScope({ printers: PRINTERS, downloadPrinters: NEW.download_printers, catalogPrinters: CATALOG });
const FILTERS = { query: '', brand: '', material: '', printer: 'yours' };
const view = (filters = {}, { scope = SCOPE, configuration = NEW } = {}) => searchView(OFFERED, { ...FILTERS, ...filters }, scope, configuration, CATALOG);
const row = (v, alias) => v.rows.find((r) => r.alias === alias);
const lines = (v, alias) => row(v, alias).lines.map((l) => (l.amber ? `amber: ${l.text}` : l.text));

test('the Onshape group\'s printer types: its supported printers by name, then its printer types for download', () => {
  assert.deepEqual(SCOPE.models, [
    { model: 'Bambu Lab H2S', printers: ['Shop H2S'] },
    { model: 'Bambu Lab X1 Carbon', printers: [] },
  ]);
  assert.equal(SCOPE.builtIn, false);
  assert.deepEqual([...SCOPE.highFlow], ['Bambu Lab H2S 0.6 nozzle']);
  // a lost printer type for download is no printer type of the group's
  const lost = groupScope({ printers: [], downloadPrinters: [{ printer: 'Bambu Lab H2C 0.4 nozzle', nozzle_flow: 'standard' }], catalogPrinters: CATALOG });
  assert.equal(lost.builtIn, true);
});

test('with no printer and none for download, Your printers is the built-in default\'s printer type', () => {
  const none = groupScope({ printers: [], downloadPrinters: [], catalogPrinters: CATALOG });
  assert.deepEqual(none, { models: [{ model: 'Bambu Lab H2S', printers: [] }], builtIn: true, highFlow: new Set(['Bambu Lab H2S 0.6 nozzle']) });
  const v = view({}, { scope: none });
  assert.equal(v.count, '3 filaments fit a Bambu Lab H2S.');
  assert.deepEqual(v.printers, [['yours', 'Your printers'], ['all', 'All printers']]);
});

test('the count line in each form, with what a filter hides', () => {
  assert.equal(view().count, '3 filaments fit your printers.');
  assert.equal(view({ printer: 'all' }).count, '4 filaments.');
  assert.equal(view({ printer: 'Bambu Lab X1 Carbon' }).count, '1 filament fits a Bambu Lab X1 Carbon.');
  assert.equal(view({ query: 'pla' }).count, '3 filaments fit your printers. 1 shown.');
  assert.equal(view({ printer: 'all', material: 'PLA' }).count, '4 filaments. 2 shown.');
});

test('every word of the search matches the name, brand or material, in any order and case; rows by name', () => {
  assert.deepEqual(view({ query: 'petg bambu' }).rows.map((r) => r.alias), ['Bambu PETG HF']);
  assert.deepEqual(view({ query: 'PETG' }).rows.map((r) => r.alias), ['Bambu PETG HF', 'Generic PETG']);
  assert.deepEqual(view({ query: '  generic   pla ' }).rows.map((r) => r.alias), ['Generic PLA']);
  assert.deepEqual(view({ printer: 'all', query: 'polymaker' }).rows.map((r) => r.alias), ['Polymaker PolyLite PLA']);
  assert.deepEqual(view({ query: 'nylon' }).rows, []);
  assert.equal(view({ query: 'nylon' }).empty, 'No filament matches. Change the search or the menus.');
  assert.equal(view().empty, null);
});

test('the three menus: every brand and material of the catalog, then the printer types of the Onshape group', () => {
  const v = view();
  assert.deepEqual(v.brands, [['', 'All brands'], ['Bambu Lab', 'Bambu Lab'], ['Generic', 'Generic'], ['Polymaker', 'Polymaker']]);
  assert.deepEqual(v.materials, [['', 'All materials'], ['PETG', 'PETG'], ['PLA', 'PLA']]);
  assert.deepEqual(v.printers, [['yours', 'Your printers'], ['Bambu Lab H2S', 'Bambu Lab H2S'], ['Bambu Lab X1 Carbon', 'Bambu Lab X1 Carbon'], ['all', 'All printers']]);
  assert.deepEqual(view({ brand: 'Generic' }).rows.map((r) => r.alias), ['Generic PETG', 'Generic PLA']);
  assert.deepEqual(view({ brand: 'Generic', material: 'PLA' }).rows.map((r) => r.alias), ['Generic PLA']);
});

test('each row: brand and material, In use as, the printers it does not fit, Not for your printers', () => {
  const v = view();
  assert.deepEqual(row(v, 'Generic PETG').sub, 'Generic · PETG');
  assert.deepEqual(lines(v, 'Generic PETG'), ['In use as Black PETG, G-Flex PETG and Orange PETG']);
  assert.deepEqual(lines(v, 'Bambu PETG HF'), ['amber: Not for a Bambu Lab X1 Carbon.']);
  const all = view({ printer: 'all' });
  assert.deepEqual(lines(all, 'Polymaker PolyLite PLA'), ['amber: Not for your printers.']);
  // a printer type of real printers is named by its printers
  const a1 = groupScope({
    printers: [{ name: 'Garage A1', model: 'Bambu Lab A1', model_standing: 'seen', nozzles: [{ diameter_mm: 0.4, flow: 'standard' }] },
      ...PRINTERS.filter((p) => p.name === 'Shop H2S')],
    downloadPrinters: [], catalogPrinters: CATALOG,
  });
  assert.deepEqual(lines(view({}, { scope: a1 }), 'Generic PLA'), ['amber: Not for Garage A1.']);
  assert.deepEqual(lines(view({}, { scope: a1 }), 'Bambu PETG HF'), []);
});

test('a row with no High Flow form, on a High Flow nozzle of the Onshape group, reads its standard values', () => {
  const catalog = [...CATALOG, { name: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'high_flow', model: 'Bambu Lab X1 Carbon', nozzle_diameter_mm: 0.4, offered: true }];
  const scope = groupScope({ printers: [], downloadPrinters: [{ printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'high_flow' }], catalogPrinters: catalog });
  const v = searchView(OFFERED, { ...FILTERS, printer: 'all' }, scope, NEW, catalog);
  assert.ok(lines(v, 'Generic PETG').includes('Standard nozzle values on a High Flow nozzle.'));
  assert.ok(!lines(view(), 'Generic PETG').includes('Standard nozzle values on a High Flow nozzle.'), 'the group\'s X1 Carbon has a standard nozzle');
});

test('a new name never meets another filament\'s: the next number free, cut to 40 characters', () => {
  assert.equal(uniqueName('Generic PLA', ['PETG']), 'Generic PLA');
  assert.equal(uniqueName('Generic PETG', ['generic petg']), 'Generic PETG 2');
  assert.equal(uniqueName('Generic PETG', ['Generic PETG', 'Generic PETG 2']), 'Generic PETG 3');
  const long = 'A'.repeat(60);
  assert.equal(uniqueName(long, []), 'A'.repeat(40));
  assert.equal(uniqueName(long, ['A'.repeat(40)]), `${'A'.repeat(38)} 2`);
});

test('Add makes each ticked catalog filament a filament with one profile, Standard, Medium, no changes', () => {
  const ids = ['aaaaaaaa', 'bbbbbbbb', 'cccccccc', 'dddddddd'];
  const made = newFilaments(['Generic PETG', 'Generic PLA'], NEW, () => ids.shift());
  assert.deepEqual(made.map((m) => m.filament), [
    { id: 'aaaaaaaa', name: 'Generic PETG', catalog_filament: 'Generic PETG', profiles: [{ id: 'bbbbbbbb', name: 'Standard', purpose: 'Generic PETG as Orca ships it', layers: 'medium' }] },
    { id: 'cccccccc', name: 'Generic PLA', catalog_filament: 'Generic PLA', profiles: [{ id: 'dddddddd', name: 'Standard', purpose: 'Generic PLA as Orca ships it', layers: 'medium' }] },
  ]);
  assert.deepEqual(made.map((m) => LINE_SENTENCE(m.line)), [
    'Added the filament Generic PETG, with the profile Standard.', 'Added the filament Generic PLA, with the profile Standard.',
  ]);
  // two of one catalog filament in one Add, beside a filament of that name
  const twice = newFilaments(['Generic PETG'], { filaments: [{ id: 'x', name: 'Generic PETG' }] }, () => 'eeeeeeee');
  assert.equal(twice[0].filament.name, 'Generic PETG 2');
});

test('Add is off with nothing ticked, and past 20 filaments with its reason', () => {
  const of = (n) => ({ filaments: Array.from({ length: n }, (_, i) => ({ id: `f${i}`, name: `F${i}` })) });
  assert.deepEqual(addLimit(of(3), 0), { on: false, reason: null });
  assert.deepEqual(addLimit(of(3), 2), { on: true, reason: null });
  assert.deepEqual(addLimit(of(18), 2), { on: true, reason: null });
  assert.deepEqual(addLimit(of(18), 3), { on: false, reason: 'The configuration holds at most 20 filaments.' });
  assert.deepEqual(addLimit(of(20), 0), { on: false, reason: 'The configuration holds at most 20 filaments.' });
});
