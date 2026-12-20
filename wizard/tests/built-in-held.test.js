// The page's copy of the built-in default's values for filament settings the page does not offer
// (src/config/built-in-held.js), held equal to the contract's example of the built-in default
// against the real table's filament settings (contracts/examples/settings-at-bounds.json names every
// one), as the slice service's own copy is held (slice/tests/test_default_profile_values.py); and
// the mark it spares: such a setting at a held value is never lost, at any other value it is.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { BUILT_IN_DEFAULT_VERSION, BUILT_IN_HELD } from '../src/config/built-in-held.js';
import { heldByBuiltIn, settingMarks } from '../src/config/profile-changes.js';
import { example } from './fakes/front_server.js';

const values = (v) => (v !== null && typeof v === 'object' ? Object.values(v) : [v]);

test('the copy equals the built-in default\'s values of the filament settings outside the real table', () => {
  const def = example('configuration-default-2.json');
  const offered = new Set(example('settings-at-bounds.json').filament_settings.map((e) => e.name));
  const expected = {};
  for (const filament of def.filaments) {
    for (const profile of filament.profiles) {
      for (const [name, value] of Object.entries(profile.filament_overrides ?? {})) {
        if (offered.has(name)) continue;
        expected[name] = [...new Set([...(expected[name] ?? []), ...values(value)])].sort();
      }
    }
  }
  const copy = Object.fromEntries(Object.entries(BUILT_IN_HELD).map(([n, v]) => [n, [...v].sort()]));
  assert.deepEqual(copy, expected);
  assert.equal(Object.keys(copy).length, 14);
  assert.equal(BUILT_IN_DEFAULT_VERSION, def.default_version);
});

test('a setting outside the table at a value the built-in default holds is not lost; at another value, or another name, it is', () => {
  const table = example('settings-table-2.json');
  assert.equal(heldByBuiltIn('filament_id', 'PMPE20'), true);
  assert.equal(heldByBuiltIn('filament_id', { standard: 'PMPE20', high_flow: 'PMPE20' }), true, 'each flow\'s value held');
  assert.equal(heldByBuiltIn('filament_id', { standard: 'PMPE20', high_flow: 'GFL99' }), false);
  assert.equal(heldByBuiltIn('filament_id', 'GFL99'), false);
  assert.equal(heldByBuiltIn('filament_id', {}), false);
  assert.equal(heldByBuiltIn('pressure_advance', '0.02'), false);
  assert.equal(heldByBuiltIn('toString', 'x'), false, 'no name of an object\'s own');
  assert.deepEqual(settingMarks({ filament_id: 'PMPE20', counter_coef_2: '0.0058', filament_vendor: 'Acme', pressure_advance: '0.02' }, table),
    { filament_vendor: 'lost', pressure_advance: 'lost' });
});
