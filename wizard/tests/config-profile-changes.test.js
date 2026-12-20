// Reading a profile's changes (src/config/profile-changes.js, unit 3A), by table: the Layers words,
// the one map of a profile's changes and back by the table's kinds, one flow's value and a flow set
// or taken away, a per-flow value in words, and the marks of a saved setting the table lacks or
// whose value its entry refuses. Over the table of settings in format 2 the fake front server
// answers (today's settings with the format 2 example's filament settings).
import { test } from 'node:test';
import assert from 'node:assert/strict';

import {
  entryOf, followsNozzle, isPerVariant, layersWord, lostSettings, settingMarks, splitValues, valueForFlow, valueWords, valuesOf,
  withFlowValue,
} from '../src/config/profile-changes.js';
import { settingsTable2 } from './fakes/front_server.js';

const TABLE = settingsTable2();
const TEMPERATURE = entryOf(TABLE, 'nozzle_temperature').entry;

test('a profile\'s Layers in words, and nothing for a word the configuration does not use', () => {
  assert.deepEqual(['thin', 'medium', 'thick', 'fine', undefined].map(layersWord), ['Thin', 'Medium', 'Thick', null, null]);
});

test('the table says each setting\'s kind, whether it keeps a value for each flow and whether it follows the nozzle', () => {
  assert.equal(entryOf(TABLE, 'wall_loops').kind, 'print');
  assert.equal(entryOf(TABLE, 'nozzle_temperature').kind, 'filament');
  assert.equal(entryOf(TABLE, 'retired_setting'), null);
  assert.deepEqual([isPerVariant(TABLE, 'nozzle_temperature'), isPerVariant(TABLE, 'filament_diameter'), isPerVariant(TABLE, 'wall_loops')], [true, false, false]);
  assert.deepEqual([followsNozzle(TABLE, 'layer_height'), followsNozzle(TABLE, 'wall_loops')], [true, false]);
});

test('a profile\'s changes as one map, and back: by the table\'s kind, a lost name where it was held, the nozzle\'s settings left out', () => {
  const profile = { overrides: { wall_loops: '4', old_speed: '50' }, filament_overrides: { nozzle_temperature: { high_flow: '250' }, old_fan: '40' } };
  const values = valuesOf(profile);
  assert.deepEqual(values, { wall_loops: '4', old_speed: '50', nozzle_temperature: { high_flow: '250' }, old_fan: '40' });
  assert.deepEqual(splitValues({ ...values, layer_height: '0.2', filament_diameter: '1.75' }, TABLE, profile), {
    overrides: { wall_loops: '4', old_speed: '50' },
    filament_overrides: { nozzle_temperature: { high_flow: '250' }, old_fan: '40', filament_diameter: '1.75' },
  });
  assert.deepEqual(valuesOf({}), {});
});

test('one flow\'s value, and a flow set or taken away', () => {
  assert.equal(valueForFlow('245', 'standard'), '245', 'a plain value is every flow\'s');
  assert.equal(valueForFlow({ high_flow: '250' }, 'standard'), null);
  assert.equal(valueForFlow({ high_flow: '250' }, 'high_flow'), '250');
  assert.deepEqual(withFlowValue({ high_flow: '250' }, 'standard', '240'), { standard: '240', high_flow: '250' });
  assert.deepEqual(withFlowValue({ standard: '240', high_flow: '250' }, 'high_flow', null), { standard: '240' });
  assert.equal(withFlowValue({ standard: '240' }, 'standard', null), null);
  assert.deepEqual(withFlowValue(undefined, 'high_flow', '255'), { high_flow: '255' });
});

test('a value in words, a per-flow one flow by flow in the spec\'s words', () => {
  assert.equal(valueWords(TEMPERATURE, { standard: '230', high_flow: '245' }), '230 °C on a standard nozzle, 245 °C on a High Flow nozzle');
  assert.equal(valueWords(TEMPERATURE, { high_flow: '245' }), '245 °C on a High Flow nozzle');
  assert.equal(valueWords(TEMPERATURE, '230'), '230 °C');
});

test('a saved setting the table lacks is lost, one its entry refuses (any flow) is refused, and nil only where allowed', () => {
  const nil = TABLE.settings.find((s) => s.nil_allowed === true);
  const values = { wall_loops: '4', old_speed: '50', nozzle_temperature: { standard: '240', high_flow: '2400' }, filament_diameter: '1.75' };
  if (nil) values[nil.name] = 'nil';
  assert.deepEqual(settingMarks(values, TABLE), { old_speed: 'lost', nozzle_temperature: 'refused' });
  assert.deepEqual(settingMarks({ wall_loops: 'nil' }, TABLE), { wall_loops: 'refused' });
  assert.deepEqual(lostSettings({ overrides: { old_speed: '50', wall_loops: '4' }, filament_overrides: { nozzle_temperature: '9999' } }, TABLE), ['old_speed', 'nozzle_temperature']);
});
