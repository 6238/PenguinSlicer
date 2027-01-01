// Several printers' keys in the browser's storage (src/storage.js; several printers' details,
// "Which printer a plate starts on"): the stored plate's `target`, `nozzle` and `slices`, kept
// through a refresh, and `lastPrinter/<group>`, cleared with every other record for a different
// user; and the state's printers list (src/state.js), null until the first answer.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createStorage, lastPrinterKey } from '../src/storage.js';
import { EMPTY_PRINTERS, createStore } from '../src/state.js';
import { FakeClock } from './fakes/clock.js';
import { FakeLocks, FakeRecords, FakeTab } from './fakes/storage.js';

const USER = '5f0c2a9e1b7d4c3a8e6f1234';
const GROUPS = [{ id: '61a9c0d2e4b7f80012345678', name: '6238 (Popcorn Penguins)' }];
const TARGET = { printer: 'p2179899153f1b1a3', name: 'Shop H2S' };
const NOZZLE = { diameter_mm: 0.6, flow: 'high_flow' };

async function open(records, { tab = new FakeTab(), user = USER, locks = new FakeLocks().forTab('A') } = {}) {
  let n = 0;
  const storage = createStorage({
    openRecords: () => records.open(), locks, tab, clock: new FakeClock(), newId: () => { n += 1; return `plate-${n}`; },
    report: () => {},
  });
  const begun = await storage.begin({ user, configurations: GROUPS });
  return { storage, tab, ...begun };
}

test('a plate has no target, nozzle or slices until set, and the empty plate holds none of the keys', async () => {
  const { storage, plate } = await open(new FakeRecords());
  assert.deepEqual(storage.plateTarget(), { group: GROUPS[0].id, target: null, nozzle: null, nozzle_preselected: false, slices: {} });
  for (const key of ['target', 'nozzle', 'slices']) assert.equal(key in plate, false);
});

test('the target, the nozzle chosen and the slices per printer type and nozzle are written at once and kept through a refresh', async () => {
  const records = new FakeRecords();
  const tab = new FakeTab();
  const locks = new FakeLocks();
  const first = await open(records, { tab, locks: locks.forTab('A') });
  assert.equal(await first.storage.setPlateTarget({ target: TARGET, nozzle: NOZZLE, nozzle_preselected: true, group: 'g2' }), true);
  await first.storage.setPlateSlice('Bambu Lab H2S 0.6 nozzle|high_flow', 's1');
  await first.storage.setPlateSlice('Bambu Lab H2S 0.4 nozzle|standard', 's2');
  await first.storage.setPlateSlice('Bambu Lab H2S 0.4 nozzle|standard', null);
  // the user's choice on the Nozzle menu: the nozzle alone, the target kept
  await first.storage.setPlateTarget({ nozzle: { diameter_mm: 0.4, flow: 'standard' }, nozzle_preselected: false });
  locks.closeTab('A');
  const again = await open(records, { tab, locks: locks.forTab('A') });
  assert.deepEqual(again.storage.plateTarget(), {
    group: 'g2', target: TARGET, nozzle: { diameter_mm: 0.4, flow: 'standard' }, nozzle_preselected: false, slices: { 'Bambu Lab H2S 0.6 nozzle|high_flow': 's1' },
  });
});

test('a stored plate whose target is no object is one the page cannot read, and is dropped', async () => {
  const records = new FakeRecords();
  const tab = new FakeTab();
  const locks = new FakeLocks();
  const first = await open(records, { tab, locks: locks.forTab('A') });
  await first.storage.update({ target: 'p1' });
  locks.closeTab('A');
  const again = await open(records, { tab, locks: locks.forTab('A') });
  assert.equal(again.plate.target, undefined);
  assert.deepEqual(again.plate.parts, []);
});

test('lastPrinter/<group>, a page of before\'s, is read for its configuration and cleared for a different user', async () => {
  const records = new FakeRecords();
  const { storage } = await open(records);
  assert.equal(await storage.lastPrinter(GROUPS[0].id), null);
  records.map.set(lastPrinterKey(GROUPS[0].id), 'p2179899153f1b1a3');
  assert.equal(await storage.lastPrinter(GROUPS[0].id), 'p2179899153f1b1a3');
  assert.equal(await storage.lastPrinter('6202bb11c0ffee0098765432'), null);
  assert.equal(lastPrinterKey('g1'), 'lastPrinter/g1');
  const other = await open(records, { user: '0000aaaa1111bbbb2222cccc', locks: new FakeLocks().forTab('B') });
  assert.equal(await other.storage.lastPrinter(GROUPS[0].id), null);
  assert.equal(records.map.has(lastPrinterKey(GROUPS[0].id)), false);
});

test('the state\'s printers list is null until the first answer', () => {
  const store = createStore();
  assert.equal(store.get().printers, null);
  store.set({ printers: { ...EMPTY_PRINTERS, answeredAt: 5 } });
  assert.deepEqual(store.get().printers, { printers: [], connectors: [], additions: [], removed: [], answeredAt: 5, slice: null, before: false });
});
