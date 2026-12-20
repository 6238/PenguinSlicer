// What the page takes from the configuration and the table of settings (src/configuration.js;
// wizard/README-details.md, "The configuration and the table of settings" and "The current
// group"): the first filament and its first profile, a stored choice kept when its names are
// still there and replaced by the first when they are gone, the printer's plate from the
// table's catalog, and the shapes the page needs before it uses an answer.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import {
  DEFAULT_TARGET, catalogPrinter, configurationNewProblem, configurationProblem, entriesProblem, entriesRequest, firstChoice,
  isFormat1Answer, meProblem, resolveConfiguration, settleChoice, settingsTableProblem, sortedByName, tableView,
} from '../src/configuration.js';
import { builtInDefaultAnswer, catalogEntriesFor, example } from './fakes/front_server.js';

const DEFAULT = example('configuration-default.json');
const HAND = example('configuration-hand-written.json');
const TABLE = example('settings-table.json');

// A configuration of the format 1 form names no ids: the choice carries null for both.
const NO_IDS = { filamentId: null, profileId: null };

test('a new plate starts with the first filament and its first profile', () => {
  assert.deepEqual(firstChoice(DEFAULT), { filament: 'PETG', profile: 'Structural', ...NO_IDS });
  assert.deepEqual(firstChoice(HAND), { filament: 'Black PETG', profile: 'Structural', ...NO_IDS });
});

test('a choice whose names are still in the configuration is kept, compared exactly', () => {
  assert.deepEqual(settleChoice(DEFAULT, { filament: 'PLA', profile: 'Standard' }), { filament: 'PLA', profile: 'Standard', ...NO_IDS, gone: null });
  assert.deepEqual(settleChoice(DEFAULT, { filament: 'PETG', profile: 'Draft' }), { filament: 'PETG', profile: 'Draft', ...NO_IDS, gone: null });
});

test('no choice yet is the first filament and its first profile, and nothing is gone', () => {
  assert.deepEqual(settleChoice(DEFAULT, null), { filament: 'PETG', profile: 'Structural', ...NO_IDS, gone: null });
  assert.deepEqual(settleChoice(DEFAULT, { filament: null, profile: null }), { filament: 'PETG', profile: 'Structural', ...NO_IDS, gone: null });
});

test('a filament gone from the configuration gives the first filament and its first profile, and says which', () => {
  assert.deepEqual(settleChoice(DEFAULT, { filament: 'PETG-CF', profile: 'Stiff bracket' }),
    { filament: 'PETG', profile: 'Structural', ...NO_IDS, gone: { filament: 'PETG-CF' } });
  // compared exactly: case counts
  assert.deepEqual(settleChoice(DEFAULT, { filament: 'petg', profile: 'Standard' }).gone, { filament: 'petg' });
});

test('a profile gone from its filament gives the filament\'s first profile, and says which', () => {
  assert.deepEqual(settleChoice(DEFAULT, { filament: 'PLA', profile: 'Structural' }),
    { filament: 'PLA', profile: 'Standard', ...NO_IDS, gone: { profile: 'Structural', filament: 'PLA' } });
  assert.deepEqual(settleChoice(HAND, { filament: 'Orange PETG', profile: 'Draft' }),
    { filament: 'Orange PETG', profile: 'Structural', ...NO_IDS, gone: { profile: 'Draft', filament: 'Orange PETG' } });
});

test('the plate\'s size and height come from the catalog entry the configuration names', () => {
  const printer = catalogPrinter(TABLE, DEFAULT.printer);
  assert.equal(printer.name, 'Bambu Lab H2S 0.6 nozzle');
  assert.ok(Array.isArray(printer.printable_area));
  assert.equal(typeof printer.printable_height, 'number');
  assert.equal(catalogPrinter(TABLE, 'Bambu Lab X9 0.4 nozzle'), null);
  assert.equal(catalogPrinter(null, DEFAULT.printer), null);
});

test('the contract\'s examples have the shapes the page needs', () => {
  assert.equal(meProblem(example('wizard-front/me.json')), null);
  assert.equal(configurationProblem({ configuration: DEFAULT, source: 'default', name: 'PenguinSlicer default', revision: null }), null);
  assert.equal(settingsTableProblem(TABLE), null);
});

test('an answer to /api/me the page cannot use is named', () => {
  assert.match(meProblem(null), /not an object/);
  assert.match(meProblem({ user: { name: 'A' }, groups: [{ id: 'g', name: 'G' }] }), /user\.id/);
  assert.match(meProblem({ user: { id: 'u', name: 'A' }, groups: [] }), /groups/);
  assert.match(meProblem({ user: { id: 'u', name: 'A' }, groups: [{ id: 7, name: 'G' }] }), /groups\[0\]/);
});

test('an answer to /api/configuration the page cannot use is named', () => {
  const good = { configuration: DEFAULT, source: 'default', name: 'PenguinSlicer default', revision: null };
  assert.match(configurationProblem({ ...good, name: 3 }), /name/);
  assert.match(configurationProblem({ ...good, configuration: { ...DEFAULT, filaments: [] } }), /filaments/);
  assert.match(configurationProblem({ ...good, configuration: { ...DEFAULT, filaments: [{ name: 'X', colour: '#000000', profiles: [] }] } }), /profiles/);
  assert.match(configurationProblem({ ...good, configuration: { ...DEFAULT, printer: null } }), /printer/);
});

test('an answer to /api/settings-table the page cannot use is named', () => {
  assert.match(settingsTableProblem({ ...TABLE, catalog: {} }), /catalog\.printers/);
  assert.match(settingsTableProblem({ ...TABLE, settings: 'x' }), /settings/);
  assert.match(settingsTableProblem([]), /not an object/);
});

// ---- the configuration's new form (stage 1 of the plan before other Onshape groups)

const NEW = example('wizard-front/configuration-new.json');
const UNUSABLE = example('wizard-front/configuration-unusable.json');
const TABLE_2 = example('settings-table-2.json');
const ENTRIES = example('slice-http/catalog-entries.json');
const H2S_06 = { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' };

test('the page slices for the built-in default\'s printer type and nozzle, the H2S with its 0.6 mm High Flow nozzle', () => {
  assert.deepEqual(DEFAULT_TARGET, H2S_06);
});

test('the format 2 examples have the shapes the page needs; a format 1 answer is told apart', () => {
  assert.equal(configurationNewProblem(NEW), null);
  assert.equal(configurationNewProblem(UNUSABLE), null);
  assert.equal(entriesProblem(ENTRIES), null);
  assert.equal(settingsTableProblem(TABLE_2), null, 'format 2 has no process_values');
  assert.equal(isFormat1Answer({ configuration: DEFAULT, source: 'default', name: 'PenguinSlicer default', revision: null }), true);
  assert.equal(isFormat1Answer(NEW), false);
});

test('an answer to the shape=new read the page cannot use is named', () => {
  const profile = NEW.configuration.filaments[0].profiles[0];
  const withFilament = (edit) => {
    const body = structuredClone(NEW);
    edit(body.configuration.filaments[0], body);
    return configurationNewProblem(body);
  };
  assert.match(configurationNewProblem(null), /not an object/);
  assert.match(configurationNewProblem({ ...NEW, name: 7 }), /name/);
  assert.match(configurationNewProblem({ ...NEW, revision: 7 }), /revision/);
  assert.match(configurationNewProblem({ ...NEW, default_version: null }), /default_version/);
  assert.match(configurationNewProblem({ ...NEW, configuration: { ...NEW.configuration, filaments: [] } }), /filaments/);
  assert.match(withFilament((f) => { delete f.id; }), /filaments\[0\]\.id/);
  assert.match(withFilament((f) => { f.catalog_filament = ''; }), /catalog_filament/);
  assert.match(withFilament((f) => { f.profiles = []; }), /profiles/);
  assert.match(withFilament((f) => { f.profiles[0] = { ...profile, layers: 'fine' }; }), /layers/);
  assert.match(withFilament((f) => { f.profiles[0] = { ...profile, id: 3 }; }), /profiles\[0\]\.id/);
  assert.match(withFilament((f) => { f.profiles[0] = { ...profile, overrides: [] }; }), /overrides/);
  assert.match(withFilament((f) => { f.profiles[0] = { ...profile, filament_overrides: 'x' }; }), /filament_overrides/);
});

test('an answer of the catalog entries the page cannot use is named', () => {
  assert.match(entriesProblem([]), /not an object/);
  assert.match(entriesProblem({ ...ENTRIES, filaments: {} }), /filaments/);
  assert.match(entriesProblem({ ...ENTRIES, layers: [] }), /layers/);
  assert.match(entriesProblem({ ...ENTRIES, process_values: null }), /process_values/);
});

test('the catalog entries are asked for the printer type and nozzle and every catalog filament the configuration names, once each', () => {
  const merged = resolveConfiguration(NEW, ENTRIES, H2S_06);
  assert.deepEqual(entriesRequest(NEW.configuration, H2S_06), { printers: [H2S_06], filaments: ['Generic PETG'] });
  assert.equal(merged.filaments.length, 3);
  const two = structuredClone(NEW.configuration);
  two.filaments[2].catalog_filament = 'Generic PLA';
  assert.deepEqual(entriesRequest(two, H2S_06).filaments, ['Generic PETG', 'Generic PLA']);
});

test('each profile is worked out for the printer type and nozzle: its filament profile from the fits, its Orca print settings from the row of layers', () => {
  const resolved = resolveConfiguration(NEW, ENTRIES, H2S_06);
  assert.equal(resolved.printer, 'Bambu Lab H2S 0.6 nozzle');
  assert.equal(resolved.nozzle_flow, 'high_flow');
  assert.equal(resolved.upload_units, 'in');
  const black = resolved.filaments.find((f) => f.id === 'dpetg');
  assert.equal(black.name, 'Black PETG');
  const [structural, pulley, mount] = black.profiles;
  assert.deepEqual(
    { id: structural.id, printer: structural.printer, nozzle_flow: structural.nozzle_flow, filament: structural.filament, process: structural.process },
    { id: 'dpetgstruct', printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow', filament: 'Generic PETG @BBL H2S', process: '0.30mm Standard @BBL H2S 0.6 nozzle' },
    'Structural is Thick here');
  assert.equal(pulley.process, '0.18mm Balanced Quality @BBL H2S 0.6 nozzle', 'Thin');
  assert.equal(mount.process, '0.24mm Balanced Quality @BBL H2S 0.6 nozzle', 'Medium');
  assert.deepEqual(structural.overrides, NEW.configuration.filaments[0].profiles[0].overrides);
  assert.deepEqual(structural.purpose, 'bearing blocks, brackets and other parts that carry load');
  assert.equal(structural.layers, 'thick');
});

test('a word the row writes "as Medium" slices with the set the row names for it', () => {
  const thin = structuredClone(NEW);
  thin.configuration.filaments[0].profiles[0].layers = 'thin';
  const resolved = resolveConfiguration(thin, ENTRIES, { printer: 'Bambu Lab H2S 0.2 nozzle', nozzle_flow: 'standard' });
  assert.equal(resolved.filaments.find((f) => f.id === 'dpetg').profiles[0].process, '0.10mm Standard @BBL H2S 0.2 nozzle');
});

test('a filament with no filament profile for the nozzle, or a printer type with no row, gives null where the name would be', () => {
  const lost = structuredClone(NEW);
  lost.configuration.filaments[0].catalog_filament = 'Northwind PETG Matte';
  const resolved = resolveConfiguration(lost, ENTRIES, H2S_06);
  assert.equal(resolved.filaments.find((f) => f.id === 'dpetg').profiles[0].filament, null);
  const noRow = resolveConfiguration(NEW, ENTRIES, { printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' });
  const profile = noRow.filaments.find((f) => f.id === 'dpetg').profiles[0];
  assert.deepEqual([profile.filament, profile.process], ['Generic PETG @BBL X1C', null]);
});

test('a row lacking a word gives no Orca print settings for a profile of that word, never another word\'s', () => {
  // Every row of the real table holds three sets today; a row that lacks one must leave the
  // profile without Orca print settings (refused at the submit), not slice it as Medium.
  const entries = structuredClone(ENTRIES);
  delete entries.layers[H2S_06.printer].thin;
  const resolved = resolveConfiguration(NEW, entries, H2S_06);
  const [structural, pulley] = resolved.filaments.find((f) => f.id === 'dpetg').profiles;
  assert.equal(pulley.layers, 'thin');
  assert.equal(pulley.process, null);
  assert.equal(structural.process, '0.30mm Standard @BBL H2S 0.6 nozzle');
});

test('a fit with no High Flow form of its own counts only when no other filament profile fits', () => {
  const entries = structuredClone(ENTRIES);
  entries.filaments[0].profiles.unshift({ name: 'Generic PETG @BBL H2S 0.6 nozzle', fits: [{ ...H2S_06, no_high_flow_form: true }] });
  const resolved = resolveConfiguration(NEW, entries, H2S_06);
  assert.equal(resolved.filaments[0].profiles[0].filament, 'Generic PETG @BBL H2S');
  entries.filaments[0].profiles.splice(1, 1);
  assert.equal(resolveConfiguration(NEW, entries, H2S_06).filaments[0].profiles[0].filament, 'Generic PETG @BBL H2S 0.6 nozzle');
});

test('a profile\'s filament changes are written for the nozzle\'s flow: a value for each flow gives the flow\'s, a flow left out keeps the catalog filament\'s', () => {
  const resolved = resolveConfiguration(NEW, ENTRIES, H2S_06);
  const gflex = resolved.filaments.find((f) => f.id === 'dgflex').profiles[0].filament_overrides;
  assert.equal(gflex.nozzle_temperature, '245');
  assert.equal(gflex.filament_wipe, '1');
  assert.equal(gflex.filament_id, 'PMPE20');
  assert.equal(gflex.fan_min_speed, '10');
  const standard = resolveConfiguration(NEW, ENTRIES, { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'standard' });
  assert.equal(standard.filaments.find((f) => f.id === 'dgflex').profiles[0].filament_overrides.filament_wipe, 'nil');
  const orange = standard.filaments.find((f) => f.id === 'k3v9q2ma').profiles[0].filament_overrides;
  assert.deepEqual(orange, {}, 'only a high_flow value: the standard nozzle keeps the catalog filament\'s');
});

test('a profile\'s filament changes are also kept for both flows, as merged, for the line about a change for one flow only', () => {
  const standard = resolveConfiguration(NEW, ENTRIES, { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'standard' });
  const [answerOrange] = NEW.configuration.filaments.find((f) => f.id === 'k3v9q2ma').profiles;
  const orange = standard.filaments.find((f) => f.id === 'k3v9q2ma').profiles[0];
  assert.deepEqual(orange.filament_overrides_flows, answerOrange.filament_overrides);
  assert.notEqual(orange.filament_overrides_flows, answerOrange.filament_overrides, 'a copy, never the answer itself');
  const body = structuredClone(NEW);
  delete body.configuration.filaments.find((f) => f.id === 'k3v9q2ma').profiles[0].filament_overrides;
  const none = resolveConfiguration(body, ENTRIES, H2S_06).filaments.find((f) => f.id === 'k3v9q2ma').profiles[0];
  assert.deepEqual(none.filament_overrides_flows, {});
});

test('filaments are listed by name after case folding, whatever order the answer gives', () => {
  const body = structuredClone(NEW);
  const [a, b, c] = body.configuration.filaments;
  a.name = 'zinc PETG';
  b.name = 'Árbol';
  c.name = 'apple';
  body.configuration.filaments = [a, b, c];
  const names = resolveConfiguration(body, ENTRIES, H2S_06).filaments.map((f) => f.name);
  assert.deepEqual(names, ['apple', 'zinc PETG', 'Árbol']);
  assert.deepEqual(sortedByName([{ name: 'b' }, { name: 'B' }, { name: 'a' }, { name: 'STRASSE' }, { name: 'straße' }]).map((f) => f.name),
    ['a', 'B', 'b', 'STRASSE', 'straße']);
});

test('a filament marked no longer offered keeps its mark', () => {
  const body = structuredClone(NEW);
  body.configuration.filaments[1].no_longer_offered = true;
  const gflex = resolveConfiguration(body, ENTRIES, H2S_06).filaments.find((f) => f.id === 'dgflex');
  assert.equal(gflex.no_longer_offered, true);
});

test('the printer types for download are kept, none when the configuration names none (unit 2W3)', () => {
  const body = structuredClone(NEW);
  delete body.configuration.download_printers;
  assert.deepEqual(resolveConfiguration(body, ENTRIES, H2S_06).download_printers, []);
  body.configuration.download_printers = [{ printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' }];
  assert.deepEqual(resolveConfiguration(body, ENTRIES, H2S_06).download_printers, [{ printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' }]);
});

test('the table the page uses takes the profile values from the catalog entries, over a table of format 1\'s', () => {
  const view = tableView(TABLE_2, ENTRIES);
  assert.deepEqual(view.settings, TABLE_2.settings);
  assert.deepEqual(view.process_values, ENTRIES.process_values);
  assert.deepEqual(tableView(TABLE_2, null).process_values, {});
  const over = tableView(TABLE, ENTRIES);
  assert.equal(over.process_values['0.24mm Balanced Quality @BBL H2S 0.6 nozzle'].sparse_infill_density, '15%');
  assert.ok(Object.keys(over.process_values).length >= Object.keys(TABLE.process_values).length);
  assert.equal(tableView(null, ENTRIES), null);
});

test('the plate\'s size comes from the format 2 table\'s entry of the printer type and nozzle, its usable area as the printable area', () => {
  const printer = catalogPrinter(TABLE_2, 'Bambu Lab H2S 0.4 nozzle', 'high_flow');
  assert.equal(printer.nozzle_flow, 'high_flow');
  assert.deepEqual(printer.printable_area, [[0, 0], [340, 0], [340, 320], [0, 320]]);
  assert.equal(printer.printable_height, 340);
  assert.equal(catalogPrinter(TABLE_2, 'Bambu Lab H2S 0.6 nozzle', 'standard'), null, 'the example lists only the High Flow nozzle');
  assert.equal(catalogPrinter(TABLE, 'Bambu Lab H2S 0.6 nozzle', 'high_flow').name, 'Bambu Lab H2S 0.6 nozzle', 'format 1 names no flow');
});

test('a stored choice is found by its ids first, so a rename keeps it, then by its names for a plate stored before the ids', () => {
  const resolved = resolveConfiguration(NEW, ENTRIES, H2S_06);
  assert.deepEqual(settleChoice(resolved, { filament: 'PETG', profile: 'Old name', filamentId: 'dpetg', profileId: 'dpetgmount' }),
    { filament: 'Black PETG', profile: 'Mount', filamentId: 'dpetg', profileId: 'dpetgmount', gone: null });
  assert.deepEqual(settleChoice(resolved, { filament: 'Orange PETG', profile: 'Structural' }),
    { filament: 'Orange PETG', profile: 'Structural', filamentId: 'k3v9q2ma', profileId: 'r8t2w5nc', gone: null });
  assert.deepEqual(settleChoice(resolved, { filament: 'Black PETG', profile: 'Draft', filamentId: 'dpetg', profileId: 'dpetgdraft' }),
    { filament: 'Black PETG', profile: 'Structural', filamentId: 'dpetg', profileId: 'dpetgstruct', gone: { profile: 'Draft', filament: 'Black PETG' } });
  assert.deepEqual(settleChoice(resolved, { filament: 'PLA', profile: 'Standard', filamentId: 'dpla', profileId: 'dplastd' }).gone, { filament: 'PLA' });
});

test('a removed filament falls to the first filament that fits the printer type and nozzle', () => {
  const lost = structuredClone(NEW);
  lost.configuration.filaments[0].catalog_filament = 'Northwind PETG Matte';
  const resolved = resolveConfiguration(lost, ENTRIES, H2S_06);
  assert.equal(resolved.filaments[0].id, 'dpetg', 'Black PETG sorts first');
  assert.deepEqual(firstChoice(resolved), { filament: 'G-Flex PETG', profile: 'Standard', filamentId: 'dgflex', profileId: 'dgflexstd' });
  assert.deepEqual(settleChoice(resolved, { filament: 'PLA', profile: 'Standard', filamentId: 'dpla', profileId: 'dplastd' }).filament, 'G-Flex PETG');
});

// The filaments are listed by name, but a new plate starts where it started before the list was
// sorted: the built-in default's PETG and its Structural profile, found by their ids so a rename
// by the Onshape group keeps the start.
const newDefault = () => builtInDefaultAnswer('6238 (Popcorn Penguins)');
const resolvedOver = (answer) => resolveConfiguration(answer, catalogEntriesFor(entriesRequest(answer.configuration, H2S_06)), H2S_06);

test('a new plate starts on the built-in default\'s PETG and Structural by their ids, whatever the order by name', () => {
  const builtIn = resolvedOver(newDefault());
  assert.equal(builtIn.filaments[0].name, 'G-Flex PETG', 'G-Flex PETG sorts first');
  assert.deepEqual(firstChoice(builtIn), { filament: 'PETG', profile: 'Structural', filamentId: 'dpetg', profileId: 'dpetgstruct' });
  assert.deepEqual(settleChoice(builtIn, null), { filament: 'PETG', profile: 'Structural', filamentId: 'dpetg', profileId: 'dpetgstruct', gone: null });
  const renamed = resolveConfiguration(NEW, ENTRIES, H2S_06);
  assert.deepEqual(firstChoice(renamed), { filament: 'Black PETG', profile: 'Structural', filamentId: 'dpetg', profileId: 'dpetgstruct' }, 'renamed: still the start');
});

test('with Structural removed the start is PETG\'s first profile; with PETG removed or not fitting, the first filament by name that fits', () => {
  const noStructural = newDefault();
  const petg = noStructural.configuration.filaments.find((f) => f.id === 'dpetg');
  petg.profiles = petg.profiles.filter((p) => p.id !== 'dpetgstruct');
  assert.deepEqual(firstChoice(resolvedOver(noStructural)),
    { filament: 'PETG', profile: petg.profiles[0].name, filamentId: 'dpetg', profileId: petg.profiles[0].id });
  const noPetg = newDefault();
  noPetg.configuration.filaments = noPetg.configuration.filaments.filter((f) => f.id !== 'dpetg');
  assert.deepEqual(firstChoice(resolvedOver(noPetg)),
    { filament: 'G-Flex PETG', profile: 'Standard', filamentId: 'dgflex', profileId: 'dgflexstd' });
  const unfit = newDefault();
  unfit.configuration.filaments.find((f) => f.id === 'dpetg').catalog_filament = 'Northwind PETG Matte';
  assert.equal(firstChoice(resolvedOver(unfit)).filamentId, 'dgflex');
});
