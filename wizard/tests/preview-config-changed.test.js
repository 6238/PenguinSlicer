// The line of a configuration changed after the slice on the Preview step's result (the editing
// design's "A plate that is open when the configuration changes"; unit 3W5's ask, built by 3J):
// result.js's changed() drawn after the result's figures, as the Send step draws it, and drawn again
// when the store's configurationWaiting changes. On the fake document.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createPreviewStep } from '../src/panel/preview-step.js';
import { createStore } from '../src/state.js';
import { CONFIG_CHANGED_AFTER_SLICE } from '../src/sentences.js';
import { SLICE_AGAIN } from '../src/slicing-sentences.js';
import { FakeClock } from './fakes/clock.js';
import { installDocument } from './fakes/dom.js';

function previewPage() {
  const { section } = installDocument();
  const store = createStore();
  store.set({ step: 'send' });
  const taken = [];
  const slicing = { model: () => ({ kind: 'done', slice: 's1', actions: [] }), subscribe: () => {}, sliceAgain: () => {} };
  const result = {
    preview: () => ({ stats: [{ value: '36 min', label: 'print time' }], line: null, warnings: [] }),
    file: async () => ({ ok: true, bytes: new Uint8Array(4) }),
    ghost: () => null,
    changed: () => (store.get().configurationWaiting ? { text: CONFIG_CHANGED_AFTER_SLICE, action: SLICE_AGAIN, run: () => taken.push('taken') } : null),
  };
  createPreviewStep(section, { slicing, store, clock: new FakeClock(), result });
  return { store, stats: section.querySelector('#preview-stats'), taken };
}

const lineOf = (stats) => stats.children.find((c) => c.className === 'grey-line config-changed') ?? null;

test('the Preview step\'s result ends with the changed configuration\'s line and Slice again while a configuration waits', () => {
  const p = previewPage();
  assert.equal(lineOf(p.stats), null, 'nothing waits: no line');
  p.store.set({ configurationWaiting: { revision: 'r2', default_version: '2026-12-14.1' } });
  const line = lineOf(p.stats);
  assert.ok(line, 'a configuration waiting draws the line at once');
  assert.equal(p.stats.children.at(-1), line, 'after the figures');
  assert.equal(line.textContent, `${CONFIG_CHANGED_AFTER_SLICE} `);
  const again = line.children[0];
  assert.equal(again.textContent, SLICE_AGAIN);
  again.click();
  assert.deepEqual(p.taken, ['taken']);
  p.store.set({ configurationWaiting: null });
  assert.equal(lineOf(p.stats), null, 'taken: the line goes');
});
