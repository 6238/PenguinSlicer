// The camera view (wizard/README-details.md, "The camera view"): the button Show the camera, and
// once pressed one picture of the printer with when it was taken, Take a new picture and Close the
// camera. One view for each place that shows it (the printer details, the Send step). Nothing is
// asked until the button is pressed; the picture goes when the view is closed, when its printer
// changes and when its place goes.
import { hasCamera } from '../camera.js';
import { hoursMinutes } from '../printer-model.js';
import {
  CAMERA_CLOSE, CAMERA_LIGHT_OFF, CAMERA_LOOK, CAMERA_PICTURE_OF, CAMERA_SHOW, CAMERA_TAKEN, CAMERA_TAKEN_AGO, CAMERA_TAKE_NEW, CAMERA_TAKING,
} from '../sentences/camera-sentences.js';
import { TRY_AGAIN } from '../sentences.js';
import { timeWithSeconds } from '../time-words.js';
import { el, message } from './telling.js';

const MINUTE_MS = 60_000;

// The line of when a picture was taken: from a minute old, how old it is.
export function takenLine(takenAt, now, offsetMin) {
  const time = timeWithSeconds(takenAt, offsetMin);
  const minutes = Math.floor((now - takenAt) / MINUTE_MS);
  return minutes >= 1 ? CAMERA_TAKEN_AGO(time, hoursMinutes(minutes)) : CAMERA_TAKEN(time);
}

// createCameraView({takePicture, clock, offsetMin, changed}): `takePicture` is camera.js's;
// `changed()` is called when the view's height may have changed.
//   node            the view's element, kept for good: its place appends it
//   show(printer)   the printer it is of (a printer object), or null: hidden when it has no camera
//   close()         back to its button, the picture gone, an ask on its way dropped
export function createCameraView({ takePicture, clock, offsetMin, changed = () => {} }) {
  const node = el('div', 'camera-view');
  node.hidden = true;
  let printer = null;
  let state = { kind: 'closed' };      // closed, taking, shown {picture} or failed {report}
  let ask = null;                      // the AbortController of the ask on its way
  let ageTimer = null;

  const button = (label, className, onClick) => {
    const b = el('button', className, label);
    b.type = 'button';
    b.addEventListener('click', () => onClick());
    return b;
  };
  const showButton = button(CAMERA_SHOW, 'btn small camera-show', () => take());
  const body = el('div', 'camera-body');
  body.hidden = true;
  // the frame keeps a picture's shape while one is taken, so that nothing below it moves
  const frame = el('div', 'camera-frame');
  const failed = el('div', 'camera-failed');
  const said = el('div', 'camera-said');
  for (const live of [failed, said]) live.setAttribute('aria-live', 'polite');
  const again = button(CAMERA_TAKE_NEW, 'btn small camera-again', () => take());
  const closeButton = button(CAMERA_CLOSE, 'btn small camera-close', () => { close(); showButton.focus({ preventScroll: true }); });
  const acts = el('div', 'camera-acts');
  acts.append(again, closeButton);
  body.append(frame, failed, said, acts);
  node.append(showButton, body);

  const stopAge = () => { if (ageTimer !== null) { clock.cancel(ageTimer); ageTimer = null; } };

  // The lines under the picture, drawn again at each whole minute of its age.
  function drawSaid() {
    stopAge();
    if (state.kind !== 'shown') { said.replaceChildren(); return; }
    const { takenAt, light } = state.picture;
    const now = clock.now();
    said.replaceChildren(
      el('div', 'camera-taken', takenLine(takenAt, now, offsetMin)),
      ...(light === 'off' ? [el('div', 'camera-dark', CAMERA_LIGHT_OFF)] : []),
      el('div', null, CAMERA_LOOK),
    );
    ageTimer = clock.after(MINUTE_MS - (Math.max(0, now - takenAt) % MINUTE_MS), () => { ageTimer = null; drawSaid(); });
  }

  function draw() {
    const { kind } = state;
    showButton.hidden = kind !== 'closed';
    body.hidden = kind === 'closed';
    frame.hidden = kind !== 'taking' && kind !== 'shown';
    if (kind === 'shown') {
      const img = el('img');
      img.alt = CAMERA_PICTURE_OF(printer.name);
      img.src = state.picture.url;
      frame.replaceChildren(img);
    } else frame.replaceChildren(...(kind === 'taking' ? [el('div', 'camera-taking', CAMERA_TAKING)] : []));
    failed.replaceChildren(...(kind === 'failed' ? [message({ kind: 'warn', what: state.report.message, todo: state.report.remedy })] : []));
    again.disabled = kind === 'taking';
    again.textContent = kind === 'failed' ? TRY_AGAIN : CAMERA_TAKE_NEW;
    drawSaid();
    changed();
  }

  async function take() {
    if (!printer || state.kind === 'taking') return;
    const fromButton = state.kind === 'closed';
    const mine = new AbortController();
    ask = mine;
    state = { kind: 'taking' };
    draw();
    if (fromButton) closeButton.focus({ preventScroll: true });     // the button pressed is gone
    const got = await takePicture(printer.id, { signal: mine.signal });
    if (ask !== mine) return;                // closed, or another printer, meanwhile
    ask = null;
    state = got.ok ? { kind: 'shown', picture: got } : { kind: 'failed', report: got.report };
    draw();
  }

  function close() {
    if (ask) { const mine = ask; ask = null; mine.abort(); }
    if (state.kind === 'closed') return;
    state = { kind: 'closed' };
    draw();
  }

  return {
    node,
    close,
    show(next) {
      const of = hasCamera(next) ? next : null;
      // a camera the printer object stops naming (the printer connector went offline) keeps the
      // picture shown: it is of the same printer, and says when it was taken
      const same = printer && next && next.id === printer.id;
      if (!same) { close(); printer = of; } else if (of) printer = of;
      node.hidden = !of && (!same || state.kind === 'closed');
    },
  };
}
