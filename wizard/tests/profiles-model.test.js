// A profile's screen's rules (src/config/profiles/profile-model.js, unit 3W3), pure: the draft and
// whether it changed, the name's and the purpose's refusals, what one Save writes and the line it
// tells, What it changes with the marks of a lost or refused setting and Drop this setting, a
// built-in default profile's settings beyond the table under "Also set by", the example line with
// and without a printer, Remove this profile's question, Add a profile's entry, the line of a
// profile's row, and the values a profile's advanced settings show and change. The drawing is
// profiles-screens.test.js's; Chromium's is tests_browser/test_config_profiles.py.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import {
  addLine, changeList, changeOf, cleanTyped, createProfileValues, draftDirty, draftOf, exampleLine, exampleTarget, nameProblem,
  newProfileEntry, purposeProblem, removeLine, removeQuestion, rowLostLine, saveLine,
} from '../src/config/profiles/profile-model.js';
import { changeProfile, profileOf } from '../src/config/differences.js';
import { merged as mergedConfiguration } from './fakes/configuration-merge.js';

const example = (path) => JSON.parse(readFileSync(new URL(`../../contracts/examples/${path}`, import.meta.url), 'utf8'));
const NEW = example('wizard-front/configuration-new.json');
const TABLE = example('settings-table-2.json');
const CATALOG = TABLE.catalog.printers;
const C = NEW.configuration;
const petg = C.filaments.find((f) => f.id === 'dpetg');
const structural = petg.profiles.find((p) => p.id === 'dpetgstruct');
const lowFan = petg.profiles.find((p) => p.id === 'm4x7b2qe');
const orange = C.filaments.find((f) => f.id === 'k3v9q2ma');
const orangeStructural = orange.profiles[0];
const gflex = C.filaments.find((f) => f.id === 'dgflex');

test('a draft is the profile\'s name, purpose, Layers and its changes as one map; it is dirty once any of them or a drop differs', () => {
  const draft = draftOf(orangeStructural);
  assert.deepEqual(draft, {
    name: 'Structural', purpose: orangeStructural.purpose, layers: 'medium',
    values: { wall_loops: '4', sparse_infill_density: '40%', sparse_infill_pattern: 'gyroid', nozzle_temperature: { high_flow: '250' } },
    drop: [],
  });
  assert.equal(draftDirty(draft, orangeStructural), false);
  for (const change of [
    (d) => { d.name = 'Strong'; }, (d) => { d.purpose = 'Other'; }, (d) => { d.layers = 'thin'; },
    (d) => { d.values.wall_loops = '5'; }, (d) => { d.values.nozzle_temperature = { high_flow: '250', standard: '240' }; },
    (d) => { d.drop = ['wall_loops']; },
  ]) {
    const d = draftOf(orangeStructural);
    change(d);
    assert.equal(draftDirty(d, orangeStructural), true);
  }
  const spaced = draftOf(orangeStructural);
  spaced.name = ' Structural ';
  assert.equal(draftDirty(spaced, orangeStructural), false, 'names compared trimmed');
  // keys in another order are the same changes
  const reordered = draftOf(orangeStructural);
  reordered.values = Object.fromEntries(Object.entries(reordered.values).reverse());
  assert.equal(draftDirty(reordered, orangeStructural), false);
});

test('typed text loses its control characters and the invisible ones (format, line and paragraph separators)', () => {
  assert.equal(cleanTyped('Low\u0007 fan\n'), 'Low fan');
  assert.equal(cleanTyped('Lo\u200Bw\u200D fan\u2028\u202E\uFEFF'), 'Low fan');
});

test('a profile\'s name that reads alike another\'s through a compatibility form is taken; a look-alike letter of another script is not caught', () => {
  assert.equal(nameProblem('\uFF4C\uFF4F\uFF57 fan', petg, 'dpetgstruct'), 'Black PETG already has a profile named \uFF4C\uFF4F\uFF57 fan. Choose another name.');
  assert.equal(nameProblem('L\u043Ew fan', petg, 'dpetgstruct'), null, 'a Cyrillic o: left as it is');
});

test('the name\'s refusals: empty or past 40 characters, and a name another profile of the filament holds (case folded)', () => {
  assert.equal(nameProblem('  ', petg, 'dpetgstruct'), 'A name has 1 to 40 characters.');
  assert.equal(nameProblem('x'.repeat(41), petg, 'dpetgstruct'), 'A name has 1 to 40 characters.');
  assert.equal(nameProblem('x'.repeat(40), petg, 'dpetgstruct'), null);
  assert.equal(nameProblem('low FAN', petg, 'dpetgstruct'), 'Black PETG already has a profile named low FAN. Choose another name.');
  assert.equal(nameProblem('Structural', petg, 'dpetgstruct'), null, 'its own name');
  assert.equal(nameProblem('Structural', petg, null), 'Black PETG already has a profile named Structural. Choose another name.');
  // another filament's profile of the same name is no refusal
  assert.equal(nameProblem('Structural', orange, 'r8t2w5nc'), null);
  assert.equal(purposeProblem(''), 'What it is for has 1 to 120 characters.');
  assert.equal(purposeProblem('x'.repeat(121)), 'What it is for has 1 to 120 characters.');
  assert.equal(purposeProblem('Strong parts'), null);
});

test('one Save writes the name, purpose, Layers and the changes by kind, leaving out what follows the nozzle and what is dropped', () => {
  const draft = draftOf(orangeStructural);
  draft.name = ' Strong ';
  draft.layers = 'thick';
  draft.values.layer_height = '0.3';
  draft.values.fan_max_speed = '40';
  draft.drop = ['sparse_infill_pattern'];
  assert.deepEqual(changeOf(draft, orangeStructural, TABLE), {
    name: 'Strong', purpose: orangeStructural.purpose, layers: 'thick',
    overrides: { wall_loops: '4', sparse_infill_density: '40%' },
    filament_overrides: { nozzle_temperature: { high_flow: '250' }, fan_max_speed: '40' },
  });
  // the changes untouched are not written, so a built-in default profile keeps following them
  const plain = draftOf(structural);
  plain.purpose = 'Strong parts';
  assert.deepEqual(changeOf(plain, structural, TABLE), { name: 'Structural', purpose: 'Strong parts', layers: 'thick' });
  // a lost name stays with the kind the profile held it under
  const held = { ...lowFan, filament_overrides: { ...lowFan.filament_overrides, pressure_advance: '0.02' } };
  const keep = draftOf(held);
  keep.values.wall_loops = '6';
  assert.deepEqual(changeOf(keep, held, TABLE).filament_overrides, { fan_max_speed: '50', pressure_advance: '0.02' });
});

test('a built-in default profile\'s change is written as its differences only (through differences.js)', () => {
  const draft = draftOf(structural);
  draft.values.wall_loops = '7';
  const differences = changeProfile({ format: 2 }, C, 'dpetg', 'dpetgstruct', changeOf(draft, structural, TABLE));
  assert.deepEqual(differences.filaments.changed, [{ id: 'dpetg', profiles: { changed: [{ id: 'dpetgstruct', overrides: { wall_loops: '7' } }] } }]);
  const merged = mergedConfiguration(example('configuration-default-2.json'), differences);
  assert.equal(profileOf(merged, 'dpetg', 'dpetgstruct').overrides.wall_loops, '7');
});

test('the line a Save tells: a rename first, then what it is for, the Layers, the settings', () => {
  const draft = draftOf(lowFan);
  assert.equal(saveLine(draft, lowFan, petg), null);
  draft.values.wall_loops = '3';
  assert.deepEqual(saveLine(draft, lowFan, petg), { what: 'profile_settings', name: 'Low fan', filament: 'Black PETG' });
  draft.drop = [];
  draft.layers = 'thin';
  assert.deepEqual(saveLine(draft, lowFan, petg), { what: 'profile_layers', name: 'Low fan', filament: 'Black PETG', value: 'thin' });
  draft.purpose = 'Other';
  assert.deepEqual(saveLine(draft, lowFan, petg), { what: 'profile_purpose', name: 'Low fan', filament: 'Black PETG' });
  draft.name = 'Quiet';
  assert.deepEqual(saveLine(draft, lowFan, petg), { what: 'profile', how: 'renamed', name: 'Quiet', old_name: 'Low fan', filament: 'Black PETG' });
  assert.deepEqual(addLine('Quiet', petg), { what: 'profile', how: 'added', name: 'Quiet', filament: 'Black PETG' });
  assert.deepEqual(removeLine(lowFan, petg), { what: 'profile', how: 'removed', name: 'Low fan', filament: 'Black PETG' });
});

test('What it changes: each offered change in the table\'s words, a per-flow one flow by flow; nothing yet', () => {
  const { listed, marks, also } = changeList(draftOf(orangeStructural), orangeStructural, TABLE);
  assert.deepEqual(listed, ['Wall loops 4', 'Sparse infill density 40 %', 'Other layers 250 °C on a High Flow nozzle']);
  assert.deepEqual(marks, [{ name: 'sparse_infill_pattern', kind: 'lost', dropped: false, text: 'sparse_infill_pattern gyroid: a setting PenguinSlicer no longer has.' }]);
  assert.deepEqual(also, []);
  const none = changeList({ ...draftOf(orangeStructural), values: {} }, orangeStructural, TABLE);
  assert.deepEqual(none.listed, []);
});

test('a lost or refused setting is marked with Drop this setting; dropped, it says so with Keep it', () => {
  const held = { ...lowFan, filament_overrides: { fan_max_speed: '500', pressure_advance: '0.02' } };
  const draft = draftOf(held);
  let { listed, marks } = changeList(draft, held, TABLE);
  assert.deepEqual(listed, ['Enable support On']);
  assert.deepEqual(marks.map((m) => [m.name, m.kind, m.text]), [
    ['fan_max_speed', 'refused', 'Fan speed 500 %: a value PenguinSlicer no longer takes.'],
    ['pressure_advance', 'lost', 'pressure_advance 0.02 (filament): a setting PenguinSlicer no longer has.'],
  ]);
  draft.drop = ['pressure_advance'];
  ({ marks } = changeList(draft, held, TABLE));
  assert.deepEqual(marks.find((m) => m.name === 'pressure_advance'), { name: 'pressure_advance', kind: 'lost', dropped: true, text: 'pressure_advance is dropped when you save.' });
});

test('a built-in default profile\'s settings beyond the table are listed under Also set by, never marked', () => {
  const { marks, also, listed } = changeList(draftOf(gflex.profiles[0]), gflex.profiles[0], TABLE);
  assert.ok(also.some((a) => a.name === 'filament_id' && a.value === 'PMPE20'));
  assert.ok(also.some((a) => a.name === 'nozzle_temperature_range_high'));
  assert.equal(marks.filter((m) => m.kind === 'lost').length, 0);
  assert.ok(listed.includes('Other layers 230 °C on a standard nozzle, 245 °C on a High Flow nozzle'));
});

test('a profile added from G-Flex PETG\'s Standard holds the built-in default\'s settings beyond the table: under Also set by, no mark, no Drop', () => {
  // the real table: the sample one lacks 15 of G-Flex PETG's filament settings the real one offers
  const real = JSON.parse(readFileSync(new URL('../../slice/src/penguin_slice/settings/table.json', import.meta.url), 'utf8'));
  const added = newProfileEntry({ id: 'k7thin01', name: 'Thin walls', purpose: 'Thin walls', from: gflex.profiles[0] });
  const { marks, also } = changeList(draftOf(added), added, real);
  assert.deepEqual(marks, []);
  assert.ok(also.some((a) => a.name === 'filament_id' && a.value === 'PMPE20'));
  assert.equal(also.length, 14);
  assert.equal(rowLostLine(added, real), null);
});

test('What it changes names each setting so that a person tells it from every other, with no unit a person cannot read', async () => {
  const { changeName } = await import('../src/panel/advanced-rules.js');
  const real = JSON.parse(readFileSync(new URL('../../slice/src/penguin_slice/settings/table.json', import.meta.url), 'utf8'));
  const all = [...real.settings, ...real.filament_settings];
  const names = all.map((e) => changeName(e, real));
  assert.equal(new Set(names).size, all.length, 'no two settings of the real table share a name');
  const byName = (n) => all.find((e) => e.name === n);
  assert.equal(changeName(byName('fan_min_speed'), real), 'Fan speed (min fan speed threshold)');
  assert.equal(changeName(byName('fan_max_speed'), real), 'Fan speed (max fan speed threshold)');
  assert.equal(changeName(byName('initial_layer_speed'), real), 'First layer (First layer speed)');
  assert.equal(changeName(byName('nozzle_temperature'), real), 'Nozzle temperature', 'its full label, read alone');
  assert.equal(changeName(byName('wall_loops'), real), byName('wall_loops').label);
  const { listed } = changeList(draftOf(gflex.profiles[0]), gflex.profiles[0], real);
  assert.equal(new Set(listed.map((l) => l.replace(/ [^ ]+( %| °C)?$/, ''))).size, listed.length, JSON.stringify(listed));
  assert.ok(listed.includes('Fan speed (min fan speed threshold) 50 %') || listed.some((l) => l.startsWith('Fan speed (')), JSON.stringify(listed));
  assert.ok(listed.includes('Price 24.99 per kg'), JSON.stringify(listed));
});

test('the profile row\'s line names the first setting the profile holds that PenguinSlicer no longer has or takes', () => {
  assert.equal(rowLostLine(orangeStructural, TABLE), 'Structural holds sparse_infill_pattern, a setting PenguinSlicer no longer has.');
  const refused = { ...lowFan, overrides: {}, filament_overrides: { fan_max_speed: '500' } };
  assert.equal(rowLostLine(refused, TABLE), 'Low fan sets Fan speed to 500 %, a value PenguinSlicer no longer takes.');
  assert.equal(rowLostLine({ ...lowFan, overrides: {}, filament_overrides: {} }, TABLE), null);
  // (G-Flex PETG's Standard and Structural hold settings this sample table lacks)
  assert.equal(rowLostLine(gflex.profiles[0], TABLE), null, 'a built-in default profile is never marked for what the table lacks');
  assert.equal(rowLostLine(structural, TABLE), null);
});

test('the example line: the first supported printer by name with its fitted nozzle, or the built-in default\'s', () => {
  const printer = (name, model, nozzle, standing = 'seen') => ({ id: name, name, model, nozzle, nozzles: [nozzle], model_standing: standing });
  const h2s = printer('Shop H2S', 'Bambu Lab H2S', { diameter_mm: 0.6, flow: 'high_flow' });
  const other = printer('Garage P2S', 'Bambu Lab P2S', { diameter_mm: 0.4, flow: 'standard' }, 'slicing_only');
  const target = exampleTarget({ printers: [h2s, other], catalogPrinters: CATALOG });
  assert.deepEqual(target, { on: 'on Shop H2S with a 0.6 mm High Flow nozzle', printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' });
  assert.equal(exampleLine(target, 'Structural', '0.24mm Balanced Quality @BBL H2S 0.6 nozzle'),
    'For example, on Shop H2S with a 0.6 mm High Flow nozzle, Structural prints with Orca\'s 0.24mm Balanced Quality @BBL H2S 0.6 nozzle and these changes.');
  assert.equal(exampleLine(target, 'Structural', null), null, 'no line until the Orca print settings are known');
  const none = exampleTarget({ printers: [other], catalogPrinters: CATALOG });
  assert.deepEqual(none, { on: 'on a Bambu Lab H2S with a 0.6 mm High Flow nozzle', printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' });
  // two supported printers: the first by name; one with no fitted nozzle takes its list's first
  const a = { ...printer('Alpha', 'Bambu Lab H2S', null), nozzles: [{ diameter_mm: 0.4, flow: 'standard' }] };
  assert.equal(exampleTarget({ printers: [h2s, a], catalogPrinters: CATALOG }).on, 'on Alpha with a 0.4 mm standard nozzle');
});

test('Remove this profile asks naming the first other profile; off for the only profile', () => {
  assert.equal(removeQuestion(petg, lowFan), 'Remove Low fan from Black PETG? Parts set to print with it change to Structural, the first profile of Black PETG.');
  assert.equal(removeQuestion(petg, structural), 'Remove Structural from Black PETG? Parts set to print with it change to Pulley, the first profile of Black PETG.');
  assert.equal(removeQuestion(orange, orangeStructural), null);
});

test('Add a profile\'s entry takes the starting profile\'s Layers and changes', () => {
  assert.deepEqual(newProfileEntry({ id: 'n1n2n3n4', name: 'Quiet', purpose: 'Less noise', from: gflex.profiles[0] }), {
    id: 'n1n2n3n4', name: 'Quiet', purpose: 'Less noise', layers: 'medium',
    overrides: gflex.profiles[0].overrides, filament_overrides: gflex.profiles[0].filament_overrides,
  });
  const entry = newProfileEntry({ id: 'n1n2n3n4', name: 'Q', purpose: 'P', from: { id: 'x', layers: 'thin' } });
  assert.deepEqual(entry, { id: 'n1n2n3n4', name: 'Q', purpose: 'P', layers: 'thin', overrides: {}, filament_overrides: {} });
});

test('a profile\'s advanced settings show the draft\'s value or Orca\'s, two fields for a per-flow setting, layer height read-only', () => {
  const draft = draftOf(orangeStructural);
  const orca = { wall_loops: '2', nozzle_temperature: { standard: '255', high_flow: '260' }, layer_height: '0.24', fan_max_speed: '90' };
  const base = (name, flow) => { const v = orca[name]; return v && typeof v === 'object' ? v[flow] : v; };
  const values = createProfileValues({ draft, table: TABLE, base });
  const entry = (name) => [...TABLE.settings, ...TABLE.filament_settings].find((s) => s.name === name);
  assert.deepEqual(values.flows(entry('nozzle_temperature')), ['standard', 'high_flow']);
  assert.equal(values.flows(entry('fan_max_speed')), null);
  assert.equal(values.readOnly(entry('layer_height')), true);
  assert.equal(values.readOnly(entry('wall_loops')), false);
  assert.equal(values.value('wall_loops'), '4');
  assert.equal(values.value('fan_max_speed'), '90');
  assert.equal(values.value('nozzle_temperature', 'high_flow'), '250');
  assert.equal(values.value('nozzle_temperature', 'standard'), '255');
  assert.equal(values.isChanged('nozzle_temperature'), true);
  assert.equal(values.isChanged('nozzle_temperature', 'standard'), false);
  assert.equal(values.isChanged('nozzle_temperature', 'high_flow'), true);
  assert.equal(values.base('nozzle_temperature', 'standard'), '255');

  // a typed value is kept, even one equal to Orca's; a refused one changes nothing
  assert.deepEqual(values.set('fan_max_speed', '90'), { ok: true, value: '90' });
  assert.equal(draft.values.fan_max_speed, '90');
  assert.equal(values.set('fan_max_speed', '900').ok, false);
  assert.equal(draft.values.fan_max_speed, '90');
  assert.equal(values.set('nozzle_temperature', '240', 'standard').ok, true);
  assert.deepEqual(draft.values.nozzle_temperature, { standard: '240', high_flow: '250' });
  // an emptied field takes that flow's value away; the last one taken away takes the setting away
  assert.equal(values.set('nozzle_temperature', ' ', 'high_flow').ok, true);
  assert.deepEqual(draft.values.nozzle_temperature, { standard: '240' });
  values.set('nozzle_temperature', '', 'standard');
  assert.equal('nozzle_temperature' in draft.values, false);
  // a per-flow value held as one plain value is each flow's
  draft.values.filament_flow_ratio = '0.9';
  assert.equal(values.value('filament_flow_ratio', 'standard'), '0.9');
  values.set('filament_flow_ratio', '0.95', 'high_flow');
  assert.deepEqual(draft.values.filament_flow_ratio, { standard: '0.9', high_flow: '0.95' });
  values.reset('wall_loops');
  assert.equal('wall_loops' in draft.values, false);
  assert.equal(values.value('wall_loops'), '2');
  assert.equal(values.set('no_such_setting', '1').ok, false);
});
