// The camera's picture on the print card (the contract's "A camera picture"): offered whenever the
// print waits for a person, whatever the reason, and on the card of a print that failed, for whoever
// is not next to the printer. It is the user's to judge: nothing else on the card depends on whether
// there is one, how old or dark it is, or that it failed.
//
// A picture is of one print. It stays on that print's card, with its time, through every change of
// the pause, an answer and the end, until the user closes it or a new one has come.
import { hasCamera, takenLine } from './camera.js';
import * as T from './pause-warning-sentences.js';
import { CAMERA_CLOSE, CAMERA_DAMAGED, CAMERA_LIGHT_OFF, CAMERA_TAKE_NEW, CAMERA_TAKING } from './sentences/camera-sentences.js';

// "Try again" is the name of the button beside it that answers the printer
const errorOf = ({ message, remedy }) => ({ kind: 'error', what: message, todo: /^Try again\b/.test(remedy ?? '') ? T.TAKE_ANOTHER : remedy || null });

// pictureParts(state, {print, printer, waits, now, offsetMin}): the card's part for the picture, or
// null. `print` the card's print, `printer` its printer object, `waits` whether the card is one that
// offers a picture (a wait for a person, a failed print).
//   of        {print, printer}: what a press of the button is about
//   take      {label, disabled}
//   close     the label of the button that puts it away, or null with nothing to put away
//   shown     {id, url, taken, dark} or null: `taken` the line of its time, `dark` that of a light that is off
//   error     {kind, what, todo} or null: why the last press brought none
export function pictureParts(state, { print, printer, waits, now, offsetMin }) {
  if (!print || !printer) return null;
  const mine = state.picture && state.picture.print === print && state.picture.printer === printer.id ? state.picture : null;
  if (!mine && !(waits && hasCamera(printer))) return null;
  const { busy = false, shown = null, error = null } = mine ?? {};
  return {
    of: { print, printer: printer.id },
    take: { label: busy ? CAMERA_TAKING : mine ? CAMERA_TAKE_NEW : T.TAKE_PICTURE, disabled: busy },
    close: shown || error ? CAMERA_CLOSE : null,
    shown: shown ? { id: shown.id, url: shown.url, taken: takenLine(shown.takenAt, now, offsetMin ?? undefined), dark: shown.light === 'off' ? CAMERA_LIGHT_OFF : null } : null,
    error,
  };
}

// createPrintPicture({takePicture, tell}): `takePicture` camera.js's, `tell()` says that what the card
// shows may have changed.
//   state     what pictureParts reads
//   take(of)  a picture for the print and printer named; the one shown stands until it has come
//   gone(id)  the picture shown can no longer be seen: it goes, and the card says so
//   close()   the picture put away, or what is said of one that failed
//   clear()   the same with nothing told (a change of group)
export function createPrintPicture({ takePicture, tell }) {
  if (typeof takePicture !== 'function') throw new TypeError('createPrintPicture needs camera.js\'s takePicture');
  const state = { picture: null };
  return {
    state,
    async take({ print, printer }) {
      const before = state.picture && state.picture.print === print && state.picture.printer === printer ? state.picture : null;
      if (before && before.busy) return { ok: false };
      const mine = { print, printer, busy: true, shown: before ? before.shown : null, error: null };
      state.picture = mine;
      tell();
      const got = await takePicture(printer);
      if (state.picture !== mine) return { ok: false };
      mine.busy = false;
      if (got.ok) mine.shown = { id: got.id, url: got.url, takenAt: got.takenAt, light: got.light };
      else if (got.report) mine.error = errorOf(got.report);
      tell();
      return { ok: got.ok };
    },
    gone(id) {
      const p = state.picture;
      if (!p || !p.shown || p.shown.id !== id) return;
      p.shown = null;
      p.error = errorOf(CAMERA_DAMAGED);
      tell();
    },
    close() {
      state.picture = null;
      tell();
    },
    clear() { state.picture = null; },
  };
}
