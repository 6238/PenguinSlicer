// The shared values of every filament setting at its bounds (contracts/examples/settings-at-bounds.json,
// `filament_tries`, written by contracts/scripts/make_settings_bounds.py from the slice service's real
// table): what a user types or picks on the Filament tab is taken, in Orca's form, exactly when the
// slice service accepts it, "nil" where the entry allows someone else's value; and a least value of
// its own refused itself where the entry says so (`min_exclusive`).
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { readSetting } from '../src/settings.js';
import { example } from './fakes/front_server.js';

const SHARED = example('settings-at-bounds.json');
const ENTRIES = new Map(SHARED.filament_settings.map((s) => [s.name, s]));

test('every filament setting of the real table at its bounds is taken exactly when the slice service accepts it', () => {
  assert.equal(ENTRIES.size, 101);
  const disagree = [];
  for (const t of SHARED.filament_tries) {
    const read = readSetting(ENTRIES.get(t.name), t.text, null);
    const taken = read.ok ? read.value : null;
    if (taken !== t.value) disagree.push({ ...t, taken });
  }
  assert.deepEqual(disagree, [], `${disagree.length} of ${SHARED.filament_tries.length} disagree`);
});

test('a least value the entry calls exclusive is refused itself, and anything above it taken', () => {
  const diameter = { name: 'filament_diameter', kind: 'number', label: 'Diameter', unit: 'mm', number_form: 'decimal', min: 0, min_exclusive: true };
  const refused = readSetting(diameter, '0', null);
  assert.equal(refused.ok, false);
  assert.equal(refused.report.message, 'Diameter must be more than 0 mm.');
  assert.deepEqual(readSetting(diameter, '0.1', null), { ok: true, value: '0.1' });
});
