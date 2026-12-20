// One form at a time in the configuration area (src/config/form.js; the editing design's "The
// configuration area", rules 5 and 6 and "Leaving a form with changes not saved"; its details'
// "One form at a time"): the foot of an item's form (Save grey until something changed, "Changes not
// saved" beside it, "Saving…" while it sends, Remove at the right), a task's one button, the foot
// after another user saved first, and the question at the top of the form on every way off it.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { footOf, questionOf } from '../src/config/form.js';

const form = (more = {}) => ({ dirty: () => false, valid: () => true, save: async () => true, revert: () => {}, ...more });

test('no form, no foot', () => {
  assert.equal(footOf({ form: null }), null);
});

test('an item\'s foot: Save grey and the note hidden until something changed', () => {
  assert.deepEqual(footOf({ form: form() }), { kind: 'form', save: { label: 'Save', on: false }, revert: { label: 'Revert', on: true }, note: null, remove: null });
  assert.deepEqual(footOf({ form: form({ dirty: () => true }) }).save, { label: 'Save', on: true });
  assert.equal(footOf({ form: form({ dirty: () => true }) }).note, 'Changes not saved');
});

test('Save stays grey while a field shows a reason, and reads "Saving…" while it sends', () => {
  assert.equal(footOf({ form: form({ dirty: () => true, valid: () => false }) }).save.on, false);
  const busy = footOf({ form: form({ dirty: () => true }), busy: true });
  assert.deepEqual([busy.save, busy.revert.on], [{ label: 'Saving…', on: false }, false]);
});

test('Remove this … at the right, off with its reason as the tooltip', () => {
  assert.deepEqual(footOf({ form: form({ remove: { label: 'Remove this filament', off: 'The configuration needs at least one filament.' } }) }).remove,
    { label: 'Remove this filament', on: false, title: 'The configuration needs at least one filament.' });
  assert.deepEqual(footOf({ form: form({ remove: { label: 'Remove this profile' } }) }).remove, { label: 'Remove this profile', on: true, title: null });
});

test('a task has one button at its foot, on while what was chosen is valid', () => {
  assert.deepEqual(footOf({ form: form({ task: 'Add a printer type for download', button: 'Add' }) }), { kind: 'task', button: { label: 'Add', on: true } });
  assert.deepEqual(footOf({ form: form({ task: 'Add a printer type for download', button: 'Add', valid: () => false }) }).button, { label: 'Add', on: false });
  assert.deepEqual(footOf({ form: form({ task: 'Add a printer type for download', button: 'Add' }), busy: true }).button, { label: 'Saving…', on: false });
});

test('a task\'s button off carries the task\'s reason as its tooltip (Add a filament past 20 filaments)', () => {
  const REASON = 'The configuration holds at most 20 filaments.';
  const task = (valid) => form({ task: 'Add a filament', button: 'Add', valid: () => valid, buttonOff: () => REASON });
  assert.deepEqual(footOf({ form: task(false) }).button, { label: 'Add', on: false, title: REASON });
  assert.deepEqual(footOf({ form: task(true) }).button, { label: 'Add', on: true });
  assert.deepEqual(footOf({ form: form({ task: 'Add a filament', button: 'Add', valid: () => false, buttonOff: () => null }) }).button, { label: 'Add', on: false });
});

test('after another user saved first, the foot holds Save again and Revert, or nothing once the item is gone', () => {
  assert.deepEqual(footOf({ form: form({ dirty: () => true }), outcome: { kind: 'conflict', again: true } }), { kind: 'again', buttons: [{ id: 'again', label: 'Save again', primary: true }, { id: 'revert', label: 'Revert', primary: false }] });
  assert.deepEqual(footOf({ form: form(), outcome: { kind: 'conflict', again: false } }), { kind: 'again', buttons: [] });
});

test('a conflict held (the change no longer fits the newer read) keeps the form\'s own foot', () => {
  const task = form({ task: 'Add a filament', button: 'Add', valid: () => false });
  assert.deepEqual(footOf({ form: task, outcome: { kind: 'conflict', again: false, held: true } }), { kind: 'task', button: { label: 'Add', on: false } });
});

test('leaving an item with changes not saved asks, naming it, with Save, Leave without saving and Keep editing', () => {
  assert.deepEqual(questionOf(form({ name: 'Structural of PETG' }), 'Structural'), {
    text: 'Structural of PETG has changes that are not saved.',
    actions: [{ id: 'save', label: 'Save', primary: true, on: true }, { id: 'leave', label: 'Leave without saving', primary: false, on: true }, { id: 'keep', label: 'Keep editing', primary: false, on: true }],
  });
  assert.equal(questionOf(form(), 'Shop H2S').text, 'Shop H2S has changes that are not saved.', 'a form without its own name is named by its title');
  assert.equal(questionOf(form({ valid: () => false }), 'Shop H2S').actions[0].on, false, 'Save is off while a field shows a reason');
});

test('leaving a task once something was typed asks whether to drop it, with Leave and Keep going', () => {
  assert.deepEqual(questionOf(form({ task: 'Add a printer' }), 'Add a printer'), {
    text: 'Leave Add a printer? What you typed is not kept.',
    actions: [{ id: 'leave', label: 'Leave', primary: true, on: true }, { id: 'keep', label: 'Keep going', primary: false, on: true }],
  });
  assert.equal(questionOf(form({ task: 'Add a filament', leave: 'Leave Add a filament? What you ticked is not kept.' }), 'Add a filament').text,
    'Leave Add a filament? What you ticked is not kept.');
});
