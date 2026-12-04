// The shared values of every setting at its bounds (contracts/examples/settings-at-bounds.json,
// written by contracts/scripts/make_settings_bounds.py from the slice service's real table of
// settings): what a user types or picks in advanced settings is taken, in Orca's form, exactly
// when the slice service accepts it. The slice service's suite holds its check of the overrides to
// the same tries (slice/tests/test_settings_at_bounds.py), so the two checks agree on every setting
// of the real table, where the rest of this suite reads the contract's example table of nine.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { readInput } from '../src/settings.js';
import { example } from './fakes/front_server.js';

const SHARED = example('settings-at-bounds.json');
const ENTRIES = new Map(SHARED.settings.map((s) => [s.name, s]));

test('every setting of the real table at its bounds is taken exactly when the slice service accepts it', () => {
  assert.equal(ENTRIES.size, 334);
  const disagree = [];
  for (const t of SHARED.tries) {
    const read = readInput(ENTRIES.get(t.name), t.text, null);
    const taken = read.ok ? read.value : null;
    if (taken !== t.value) disagree.push({ ...t, taken });
  }
  assert.deepEqual(disagree, [], `${disagree.length} of ${SHARED.tries.length} disagree`);
});
