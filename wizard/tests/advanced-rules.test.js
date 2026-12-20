// Advanced settings' rules of the Filament tab and the Settings step, without a window
// (src/panel/advanced-rules.js; profiles an Onshape group makes for itself, details' "What a user
// sees: the wizard"): a filament value for the nozzle chosen's flow from GET /api/filament-values,
// the request's address, the temperature note for a changed value only at and past each bound, a
// figure typed past the table's greatest value refused as typed, the "Also set by" list, the
// Settings step's line for a profile that sets a filament setting for the other flow only (one
// variant included), and the tabs' counts.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import {
  alsoSetBy, answerValue, filamentValuesPath, flowOnlyLines, settingsFlowLines, tabCounts, temperatureNote, typedRefusal, variantFlow,
} from '../src/panel/advanced-rules.js';
import { example } from './fakes/front_server.js';

const VALUES = example('slice-http/filament-values.json');
const TABLE = example('settings-table-2.json');
const entry = (name) => [...TABLE.settings, ...TABLE.filament_settings].find((s) => s.name === name);
const TEMPERATURE = { name: 'nozzle_temperature', kind: 'number', label: 'Other layers', full_label: 'Nozzle temperature', unit: '℃', per_variant: true, number_form: 'integer', min: 0, max: 350 };

test('Orca\'s variants map to a flow by their flow word alone', () => {
  assert.equal(variantFlow('Direct Drive Standard'), 'standard');
  assert.equal(variantFlow('Bowden Standard'), 'standard');
  assert.equal(variantFlow('Direct Drive High Flow'), 'high_flow');
  assert.equal(variantFlow('Bowden High Flow'), 'high_flow');
  assert.equal(variantFlow('Something else'), null);
});

test('a filament value is the flow\'s own of a list, the one value of a plain setting, the only one of one variant', () => {
  const answer = { ...VALUES, values: { ...VALUES.values, filament_flow_ratio: ['0.98', '0.95'] } };
  assert.equal(answerValue(answer, 'filament_flow_ratio', 'standard'), '0.98');
  assert.equal(answerValue(answer, 'filament_flow_ratio', 'high_flow'), '0.95');
  assert.equal(answerValue(answer, 'fan_max_speed', 'high_flow'), '90');
  // an A1's filament profile lists one variant: its value serves the nozzle's flow whatever it is
  const one = { ...VALUES, variants: ['Direct Drive Standard'], values: { nozzle_temperature: ['240'] } };
  assert.equal(answerValue(one, 'nozzle_temperature', 'high_flow'), '240');
  assert.equal(answerValue(answer, 'no_such_setting', 'standard'), null);
  assert.equal(answerValue(null, 'fan_max_speed', 'standard'), null);
});

test('the filament values are asked for the catalog filament, Orca\'s printer profile and the flow', () => {
  assert.equal(filamentValuesPath({ alias: 'Generic PETG', printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' }),
    '/api/filament-values?alias=Generic%20PETG&printer=Bambu%20Lab%20H2S%200.6%20nozzle&nozzle_flow=high_flow');
});

test('the temperature note shows for a changed value outside the range, at neither bound, never for Orca\'s own value', () => {
  const note = (value, { changed = true, overrides = {}, answer = VALUES } = {}) => temperatureNote({
    entry: TEMPERATURE, value, changed, profileOverrides: overrides, answer, alias: 'Generic PETG',
  });
  assert.equal(note('280'), '280 °C is outside the 220 to 270 °C that Generic PETG recommends.');
  assert.equal(note('210'), '210 °C is outside the 220 to 270 °C that Generic PETG recommends.');
  assert.equal(note('270'), null);
  assert.equal(note('220'), null);
  assert.equal(note('280', { changed: false }), null, 'a value the profile does not change and the user did not change');
  // the profile's own range stands over the catalog filament's (G-Flex PETG holds 240)
  assert.equal(note('245', { changed: false, overrides: { nozzle_temperature: '245', nozzle_temperature_range_high: '240' } }),
    '245 °C is outside the 220 to 240 °C that Generic PETG recommends.');
  // a bound of 0 or one missing: no note
  assert.equal(note('280', { overrides: { nozzle_temperature_range_high: '0' } }), null);
  assert.equal(note('280', { answer: { ...VALUES, values: { nozzle_temperature_range_low: '220' } } }), null);
  // only the two nozzle temperatures have a note
  assert.equal(temperatureNote({ entry: entry('fan_max_speed'), value: '999', changed: true, profileOverrides: {}, answer: VALUES, alias: 'Generic PETG' }), null);
});

test('a figure typed past the greatest value is refused as typed, and nothing else is refused here', () => {
  assert.equal(typedRefusal(TEMPERATURE, '2400'), 'Nozzle temperature must be at most 350, not 2400.');
  assert.equal(typedRefusal(TEMPERATURE, ' 351 '), 'Nozzle temperature must be at most 350, not 351.');
  assert.equal(typedRefusal(TEMPERATURE, '350'), null);
  assert.equal(typedRefusal(TEMPERATURE, 'hot'), null, 'a value that is not a figure keeps the page\'s own refusal');
  assert.equal(typedRefusal(entry('filament_wipe'), '2'), null);
  assert.equal(typedRefusal({ ...TEMPERATURE, max: undefined }, '9999'), null);
});

test('"Also set by" lists the filament settings a profile sets that the Filament tab does not offer, in its order', () => {
  const profile = { filament_overrides: { nozzle_temperature: '245', filament_id: 'PMPE20', filament_vendor: 'Polymaker', fan_max_speed: '60' } };
  assert.deepEqual(alsoSetBy(profile, TABLE), [{ name: 'filament_id', value: 'PMPE20' }, { name: 'filament_vendor', value: 'Polymaker' }]);
  assert.deepEqual(alsoSetBy({ filament_overrides: { fan_max_speed: '60' } }, TABLE), []);
  assert.deepEqual(alsoSetBy(null, TABLE), []);
});

test('the Settings step\'s line for a filament setting the profile sets for the other flow only', () => {
  const lines = (flows, flow) => flowOnlyLines({
    profile: { name: 'Warm', filament_overrides_flows: flows }, table: { ...TABLE, filament_settings: [TEMPERATURE, ...TABLE.filament_settings.filter((s) => s.name !== TEMPERATURE.name)] },
    flow, nozzle: '0.6 mm standard', alias: 'Generic PETG',
  });
  assert.deepEqual(lines({ nozzle_temperature: { high_flow: '250' } }, 'standard'),
    ['Warm sets the nozzle temperature for a High Flow nozzle only. On a 0.6 mm standard nozzle it prints Generic PETG\'s.']);
  assert.deepEqual(lines({ nozzle_temperature: { high_flow: '250' } }, 'high_flow'), [], 'the nozzle is of the flow the profile sets');
  assert.deepEqual(lines({ nozzle_temperature: { standard: '230', high_flow: '250' } }, 'standard'), [], 'both flows set');
  assert.deepEqual(lines({ fan_max_speed: '50' }, 'standard'), [], 'a setting kept once');
  assert.deepEqual(lines({}, 'standard'), []);
  // a printer type whose filament profile holds one value (an A1's, standard nozzles only) prints the
  // profile's value for its own flow: none here, so the line says so on its 0.4 mm nozzle too
  assert.deepEqual(flowOnlyLines({
    profile: { name: 'Warm', filament_overrides_flows: { nozzle_temperature: { high_flow: '250' } } }, table: { ...TABLE, filament_settings: [TEMPERATURE] },
    flow: 'standard', nozzle: '0.4 mm standard', alias: 'Generic PETG',
  }), ['Warm sets the nozzle temperature for a High Flow nozzle only. On a 0.4 mm standard nozzle it prints Generic PETG\'s.']);
  // a configuration that gives no profile's values for each flow draws no line
  assert.deepEqual(flowOnlyLines({ profile: { name: 'Warm' }, table: TABLE, flow: 'standard', nozzle: '0.6 mm standard', alias: 'Generic PETG' }), []);
});

test('the Settings step\'s lines read the plate\'s profile and its catalog filament, the nozzle chosen in words', () => {
  const state = (sliceFor) => ({
    settingsTable: { ...TABLE, catalog: { printers: [
      { name: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'standard', model: 'Bambu Lab H2S', nozzle_diameter_mm: 0.6 },
      { name: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow', model: 'Bambu Lab H2S', nozzle_diameter_mm: 0.6 },
    ] } },
    configuration: { filaments: [{ id: 'k3v9q2ma', name: 'Orange PETG', catalog_filament: 'Generic PETG', profiles: [
      { id: 'r8t2w5nc', name: 'Structural', printer: sliceFor.printer, nozzle_flow: sliceFor.nozzle_flow, filament_overrides_flows: { nozzle_temperature: { high_flow: '250' } } },
    ] }] },
    plate: { filament: 'Orange PETG', profile: 'Structural', filamentId: 'k3v9q2ma', profileId: 'r8t2w5nc', sliceFor },
  });
  assert.deepEqual(settingsFlowLines(state({ printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'standard' })),
    ['Structural sets the other layers for a High Flow nozzle only. On a 0.6 mm standard nozzle it prints Generic PETG\'s.']);
  assert.deepEqual(settingsFlowLines(state({ printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' })), []);
});

test('the tabs count the changes of each kind', () => {
  assert.deepEqual(tabCounts({ wall_loops: '6', nozzle_temperature: '250', fan_max_speed: '50', gone_setting: '1' }, TABLE), { print: 1, filament: 2 });
  assert.deepEqual(tabCounts({}, TABLE), { print: 0, filament: 0 });
});
