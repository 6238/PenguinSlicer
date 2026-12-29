// One form at a time in the configuration area (the editing design's "The configuration area",
// rules 5 and 6 and "Leaving a form with changes not saved"; its details' "One form at a time",
// *proposed* `configForm`). A screen gives the area's host its one form (src/config/sections.js,
// `form`): {dirty, valid, save, revert}, and optionally
//   name    what the question when leaving names ("Structural of PETG"); the screen's title if none
//   task    the task's name ("Add a printer"): a task's foot is its one button, and leaving it once
//           something was typed asks whether to drop it
//   button  a task's one button ("Add", "Pair", "Add printer")
//   saving  what that button reads while its work is being answered ("Adding…"); "Saving…" if none
//   buttonOff  () => the reason the task's button is off, its tooltip ("The configuration holds at
//           most 20 filaments."), or null
//   leave   a task's own question when leaving, in place of the usual one (Add a filament's)
//   remove  {label, off?}: "Remove this …" at the right of the foot, off with `off` as its tooltip;
//           pressing it opens the confirmation the screen gives with `confirm`
// These two pure functions say what the foot and the question hold; the area draws them.
import {
  FORM_CHANGES_NOT_SAVED, FORM_REVERT, FORM_SAVE, FORM_SAVING, KEEP_EDITING, KEEP_GOING, LEAVE, LEAVE_FORM,
  LEAVE_TASK, LEAVE_WITHOUT_SAVING, SAVE_AGAIN,
} from '../sentences/config-sentences.js';

// The foot: null with no form; after another user saved first {kind: 'again', buttons}; a task's
// {kind: 'task', button}; an item's {kind: 'form', save, revert, note, remove}. A conflict `held`
// (the change no longer fits the newer read, area.js) keeps the form's own foot.
export function footOf({ form, busy = false, outcome = null }) {
  if (!form) return null;
  if (outcome && outcome.kind === 'conflict' && !outcome.held) {
    return {
      kind: 'again',
      buttons: outcome.again ? [{ id: 'again', label: SAVE_AGAIN, primary: true }, { id: 'revert', label: FORM_REVERT, primary: false }] : [],
    };
  }
  const valid = form.valid();
  if (form.task && form.button) {
    const on = valid && !busy;
    const title = !on && !busy && typeof form.buttonOff === 'function' ? form.buttonOff() : null;
    return { kind: 'task', button: { label: busy ? form.saving ?? FORM_SAVING : form.button, on, ...(title ? { title } : {}) } };
  }
  const dirty = form.dirty();
  const remove = form.remove ? { label: form.remove.label, on: !form.remove.off, title: form.remove.off ?? null } : null;
  return {
    kind: 'form',
    save: { label: busy ? FORM_SAVING : FORM_SAVE, on: dirty && valid && !busy },
    revert: { label: FORM_REVERT, on: !busy },
    note: dirty ? FORM_CHANGES_NOT_SAVED : null,
    remove,
  };
}

// The amber question at the top of the form when the user leaves it with changes not saved.
export function questionOf(form, title) {
  if (form.task) {
    return {
      text: form.leave ?? LEAVE_TASK(form.task),
      actions: [{ id: 'leave', label: LEAVE, primary: true, on: true }, { id: 'keep', label: KEEP_GOING, primary: false, on: true }],
    };
  }
  return {
    text: LEAVE_FORM(form.name ?? title),
    actions: [
      { id: 'save', label: FORM_SAVE, primary: true, on: form.valid() },
      { id: 'leave', label: LEAVE_WITHOUT_SAVING, primary: false, on: true },
      { id: 'keep', label: KEEP_EDITING, primary: false, on: true },
    ],
  };
}
