// The boundary between stage 2 and stage 3 before other Onshape groups, in the browser's storage
// (the plan's "Stage boundaries", stage 3; unit 3A): what the page of stage 2 wrote
// (tests/fakes/before/stage-2-storage.json, recorded at the end of stage 2) is read whole by the page
// of stage 3, and what the page of stage 3 writes doing the same keeps every key in the form the
// page of stage 2 wrote it, so a tab of either stage reads the other's work during a deploy: no key
// changes form in stage 3. A unit of stage 3 that must add to the stored plate adds a field, never
// changes one, and this test says so.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { createSeenEndings } from '../src/seen-endings.js';
import { createStorage } from '../src/storage.js';
import { FakeClock } from './fakes/clock.js';
import { ENDING, GROUPS, NOZZLE, PART, SLICE_KEY, TARGET, USER, playPage } from './fakes/stage-boundary-actions.js';
import { FakeLocks, FakeRecords, FakeTab } from './fakes/storage.js';

const BEFORE = JSON.parse(readFileSync(join(dirname(fileURLToPath(import.meta.url)), 'fakes', 'before', 'stage-2-storage.json'), 'utf8'));

function storageOn(records, tab, clock = new FakeClock()) {
  return createStorage({ openRecords: () => records.open(), locks: new FakeLocks().forTab('A'), tab, clock, newId: () => 'plate-1', report: () => {} });
}

// A value's form: the kind of each value, an object's by each of its keys, a list's by its first item.
function formOf(value) {
  if (value === null) return 'null';
  if (Array.isArray(value)) return value.length ? [formOf(value[0])] : [];
  if (typeof value === 'object') return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, formOf(v)]));
  return typeof value;
}

// Each place where `after` does not keep the form of `before`: a key missing, or a kind changed.
function formChanges(before, after, at = '') {
  if (typeof before !== 'object' || before === null || Array.isArray(before) !== Array.isArray(after)) {
    return JSON.stringify(before) === JSON.stringify(after) ? [] : [`${at || 'the value'}: ${JSON.stringify(before)} became ${JSON.stringify(after)}`];
  }
  if (Array.isArray(before)) return before.length && after.length ? formChanges(before[0], after[0], `${at}[0]`) : [];
  return Object.keys(before).flatMap((k) => (k in after ? formChanges(before[k], after[k], `${at}.${k}`) : [`${at}.${k}: missing`]));
}

test('the page of stage 3 reads whole what the page of stage 2 wrote', async () => {
  const records = new FakeRecords();
  for (const [key, value] of Object.entries(BEFORE.records)) records.map.set(key, structuredClone(value));
  const clock = new FakeClock();
  const storage = storageOn(records, new FakeTab(BEFORE.tab), clock);
  const { plate } = await storage.begin({ user: USER, configurations: GROUPS });
  assert.equal(plate.plate_id, 'plate-1');
  assert.deepEqual(plate.parts, [PART]);
  assert.equal(plate.step, 'send');
  assert.deepEqual(plate.settings, BEFORE.records['plates/plate-1'].settings);
  // written before the mark of a preselected nozzle was kept: read as a nozzle kept as it is
  assert.deepEqual(storage.plateTarget(), { group: GROUPS[0].id, target: TARGET, nozzle: NOZZLE, nozzle_preselected: false, slices: { [SLICE_KEY]: 's-0001' } });
  assert.equal(await storage.lastPrinter(GROUPS[0].id), TARGET.printer);
  assert.equal(await storage.choice('uploadUnits'), 'in');
  const seen = createSeenEndings({ storage, clock, line: () => {}, where: () => ({ group: GROUPS[0].id, printer: TARGET.printer }) });
  await seen.refresh();
  assert.equal(seen.isSeen(ENDING.id), true);
});

test('the page of stage 3 doing the same writes the same keys, each in the form the page of stage 2 wrote it', async () => {
  const records = new FakeRecords();
  const tab = new FakeTab();
  const clock = new FakeClock();
  await playPage(storageOn(records, tab, clock), clock);
  const now = Object.fromEntries(records.map);
  // since choosing a printer the page writes neither: the configuration in use is the printer's, and
  // the last printer is the front server's record
  const written = Object.entries(BEFORE.records).filter(([key]) => key !== 'currentGroup' && !key.startsWith('lastPrinter/'));
  assert.deepEqual(Object.keys(now).sort(), written.map(([key]) => key).sort());
  for (const [key, value] of written) {
    assert.deepEqual(formChanges(formOf(value), formOf(now[key])), [], key);
  }
  assert.deepEqual(tab.entries, BEFORE.tab);
});

test('a change of form is found: a field missing, or of another kind', () => {
  assert.deepEqual(formChanges(formOf({ a: '1', b: { c: 1 } }), formOf({ a: '1', b: { c: 1 }, d: true })), []);
  assert.deepEqual(formChanges(formOf({ a: '1', b: { c: 1 } }), formOf({ a: 1, b: {} })), ['.a: "string" became "number"', '.b.c: missing']);
});
