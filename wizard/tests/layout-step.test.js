// The Layout step's kept height (wizard/README-details.md, "What is on the step": the view never
// moves on the page), built on a fake document with a fake view: the step's height only grows while
// the user is on it, but a change of the view's own height (the panel made narrower or wider) has
// it measured afresh, so a panel narrowed after being wide keeps no empty room of the wide view.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createLayoutStep } from '../src/panel/layout-step.js';
import { createStore } from '../src/state.js';
import { installDocument } from './fakes/dom.js';

function layoutPage() {
  const { section } = installDocument();
  const store = createStore();
  store.set({ step: 'parts' });
  const watched = [];
  const layout = {
    model: () => ({ status: { ok: true, first: '' }, instances: [], selected: [], selection: { strong: null, text: '' }, link: null, notes: [], problems: [], figures: '' }),
    subscribe: () => {}, arrange: () => {}, autoOrient: () => {}, select: () => {},
  };
  const createView = () => ({
    beginUse() {}, endUse: () => null, resize() {}, sync() {}, zoomToInstances() {}, viewPlate() {}, topView() {},
  });
  createLayoutStep(section, {
    layout, parts: { rows: () => [], subscribe: () => () => {} }, geometry: {}, store, createView,
    frames: { now: () => 0, next: () => 1, cancel: () => {} },
    observeSize: (element, onChange) => watched.push({ element, onChange }),
  });
  const view = section.querySelector('#layout-view');
  const [watch] = watched;
  assert.equal(watch.element, view, 'the step watches the view\'s size');
  return { section, store, view, resized: (h) => { view.offsetHeight = h; watch.onChange(); } };
}

test('the step keeps its tallest height while the user is on it, until the view itself changes height', () => {
  const p = layoutPage();
  p.view.offsetHeight = 1728;
  p.section.offsetHeight = 2000;                          // a wide panel: a tall view
  p.store.set({ step: 'layout' });
  p.resized(1728);                                         // the observer's first call, at the size it found
  assert.equal(p.section.style.minHeight, '2000px');
  p.section.offsetHeight = 1900;                           // a message went: the step keeps its height
  p.resized(1728);
  assert.equal(p.section.style.minHeight, '2000px', 'the same view height frees nothing');
  p.section.offsetHeight = 900;                            // the panel narrowed: the view and the step shorter
  p.resized(641);
  assert.equal(p.section.style.minHeight, '900px', 'the kept height is the narrow step\'s, not the wide one\'s');
});

test('a change of the view\'s height while another step shows keeps nothing for the Layout step', () => {
  const p = layoutPage();
  p.section.offsetHeight = 0;
  p.resized(0);                                            // the step hidden
  assert.equal(p.section.style.minHeight ?? '', '');
  p.resized(400);
  assert.equal(p.section.style.minHeight ?? '', '');
});
