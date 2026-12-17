// The printers list's seam (src/printer.js, createPrintersList): landed by the contracts unit,
// started by main.js where the printer's status is started, and asking nothing until 2W4 fills it,
// so that the page behaves as before.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createPrintersList } from '../src/printer.js';
import { createStore } from '../src/state.js';

test('the stub asks nothing and leaves the store\'s printers list null', () => {
  const store = createStore();
  const asked = [];
  const api = { get: async (path) => { asked.push(path); return { ok: false }; } };
  const list = createPrintersList({ api, clock: { now: () => 0 }, store, pollS: 10, plateSlice: () => null });
  list.start();
  list.refresh();
  list.stop();
  assert.deepEqual(asked, []);
  assert.equal(store.get().printers, null);
});
