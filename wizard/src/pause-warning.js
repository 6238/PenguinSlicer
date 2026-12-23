// A printer's warning answered from the print card (the contract's "Answering a warning"): what the
// card shows of the status's `current.pause_warning` (warningParts), and the page's part of an answer
// (createPauseWarning). Which warnings may be answered, and every rule of the picture, is the relay's:
// the page offers what `answers` lists and sends what the user pressed.
//
// The picture comes through one injected call, camera.js's `takePicture(printerId)`. A warning that
// needs one keeps its buttons off until a picture taken with light is shown; without one, the card
// sends the user to the printer's screen.
import { timeWithSeconds } from './time-words.js';
import { PAIRING_RATE_LIMIT_FALLBACK_S } from './page-constants.js';
import { isPrinter } from './printer-model.js';
import * as T from './pause-warning-sentences.js';
import { CAMERA_DAMAGED, CAMERA_LIGHT_OFF, CAMERA_LOOK, CAMERA_TAKEN, CAMERA_TAKE_NEW, CAMERA_TAKING } from './sentences/camera-sentences.js';

export const WARNING_ANSWER = '/api/printer/warning-answer';
// How long a refusal stands on the card once the warning it was about is no longer there.
export const GONE_NOTE_MS = 20_000;
const LIVE = new Set(['asked', 'given', 'sent']);

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const words = (v) => (typeof v === 'string' && v ? v : null);
const sentence = (kind, report) => ({ kind, what: report.message, todo: words(report.remedy) });
// "Try again" is the name of the button beside it that answers the printer
const pictureError = (report) => sentence('error', { ...report, remedy: /^Try again\b/.test(report.remedy ?? '') ? T.TAKE_ANOTHER : report.remedy });

function readWarning(current) {
  const w = isObject(current) ? current.pause_warning : null;
  return isObject(w) && words(w.id) && words(current.print) && Array.isArray(w.answers) ? w : null;
}

// warningParts(current, state, {offsetMin}): the card's part for a pause warning, or null when there is
// none and nothing to say. `state` the page's own (createPauseWarning), `offsetMin` the
// minutes behind UTC the time of a picture is written in (the browser's own when null).
//   lines     the sentences above the buttons
//   todo      what to do, in place of the printer details' own words while the buttons stand;
//             null: the card's own `at_the_printer` stands
//   also      a sentence before `at_the_printer`: why there are no buttons
//   note      {kind, what, todo}: a refusal, or what became of the answer
//   picture   {label, disabled, shown: {id, url, taken, dark, look}} or null: `dark` the line of a light that is off
//   buttons   [{answer, label, disabled, question}]
export function warningParts(current, state, { offsetMin = null }) {
  const w = readWarning(current);
  const refusal = state.refusal && state.refusal.print === (isObject(current) ? current.print : null) ? state.refusal : null;
  const note = refusal ? { kind: refusal.kind, what: refusal.what, todo: refusal.todo } : null;
  if (!w) return note ? { lines: [], todo: null, also: null, note, picture: null, buttons: [], print: current.print, warning: null } : null;
  const risk = words(w.risk) ?? '';
  const answer = isObject(w.answer) ? w.answer : null;
  const going = answer && LIVE.has(answer.state);
  const needs = w.picture === 'needed';
  const offered = ['try_again', 'ignore'].filter((a) => w.answers.includes(a));
  const open = offered.length > 0;
  const mine = state.picture && state.picture.warning === w.id ? state.picture : null;
  const shown = mine && mine.url ? mine : null;
  const dark = Boolean(shown && shown.light === 'off');
  const busy = state.busy === w.id;
  const lines = [];
  if (w.again === true && !going) lines.push(T.SAME_AGAIN);
  if (going) {
    const label = T.ANSWER[answer.answer] ?? T.IGNORE;
    const by = isObject(answer.by) ? answer.by : {};
    lines.push(by.you === true || !words(by.name) ? T.ANSWERING_YOU(label) : T.ANSWERING(by.name, label));
  }
  let said = note;
  if (!said && mine && mine.error) said = needs ? { ...mine.error, todo: [mine.error.todo, T.BED_AT_THE_PRINTER].filter(Boolean).join(' ') } : mine.error;
  if (!said && needs && dark) said = { kind: 'warn', what: CAMERA_LIGHT_OFF, todo: `${T.TAKE_ANOTHER} ${T.BED_AT_THE_PRINTER}` };
  if (!said && answer && isObject(answer.error) && words(answer.error.message)) said = sentence('warn', answer.error);
  const question = (a) => {
    if (needs) return T.BED_QUESTION[a](risk).trim();
    return a === 'ignore' ? T.IGNORE_QUESTION(risk).trim() : null;
  };
  return {
    print: current.print,
    warning: w.id,
    lines,
    todo: open ? words(w.todo) : null,
    also: !open && !answer && w.set === 'bed' && w.picture === null ? words(w.todo) : null,
    note: said,
    picture: open && (needs || w.picture === 'offered') ? {
      label: mine && mine.busy ? CAMERA_TAKING : mine ? CAMERA_TAKE_NEW : T.TAKE_PICTURE,
      disabled: Boolean(mine && mine.busy) || busy,
      shown: shown ? { id: shown.id, url: shown.url, taken: CAMERA_TAKEN(timeWithSeconds(shown.takenAt, offsetMin ?? undefined)), dark: dark && !needs ? CAMERA_LIGHT_OFF : null, look: CAMERA_LOOK } : null,
    } : null,
    buttons: open ? offered.map((a) => ({
      answer: a,
      label: T.ANSWER[a],
      disabled: busy || state.limited || (needs && (!shown || dark || mine.busy)),
      question: question(a),
    })) : [],
  };
}

// createPauseWarning({api, clock, printerStatus, printer, tell, takePicture}): `printer()` the
// status's printer object or null, `tell()` says that what the card shows may have changed.
//   state             what warningParts reads
//   answer(kind, about)  POST /api/printer/warning-answer for the warning shown; the 202's printer
//                     shown at once. `about` is {warning, picture}, the ids the user's press was about:
//                     when the card has moved on to another since, nothing is sent
//   takePicture()     a picture of the printer the card is about, for the warning shown
//   pictureGone(id)   the picture shown can no longer be seen: its buttons go off
//   clear()           forgets all of it (a change of group)
export function createPauseWarning({ api, clock, printerStatus, printer, tell, takePicture }) {
  if (typeof takePicture !== 'function') throw new TypeError('createPauseWarning needs camera.js\'s takePicture');
  const state = { busy: null, limited: false, refusal: null, picture: null };
  let timer = null;

  function quiet() {
    if (timer !== null) clock.cancel(timer);
    timer = null;
    state.refusal = null;
    state.limited = false;
  }
  const warning = () => {
    const p = printer();
    const w = p ? readWarning(p.current) : null;
    return w ? { p, w, print: p.current.print } : null;
  };
  // The refusal stands until the next press, or for `ms` (a rate limit's wait, or the look at a card
  // whose warning has gone).
  function refuse(kind, report, print, ms = null) {
    state.refusal = { ...sentence(kind, report), print };
    if (ms === null) return;
    timer = clock.after(ms, () => { timer = null; state.refusal = null; state.limited = false; tell(); });
  }

  return {
    state,
    clear() { quiet(); state.busy = null; state.picture = null; },
    async takePicture() {
      const at = warning();
      if (!at || (state.picture && state.picture.busy && state.picture.warning === at.w.id)) return { ok: false };
      const mine = { warning: at.w.id, busy: true, id: null, url: null, takenAt: null, light: null, error: null };
      state.picture = mine;
      quiet();
      tell();
      const got = await takePicture(at.p.id);
      if (state.picture !== mine) return { ok: false };
      mine.busy = false;
      if (got && got.ok) Object.assign(mine, { id: got.id, url: got.url, takenAt: got.takenAt, light: got.light });
      else if (got && got.report) mine.error = pictureError(got.report);
      tell();
      return { ok: Boolean(got && got.ok) };
    },
    pictureGone(id) {
      if (!state.picture || state.picture.id === null || state.picture.id !== id) return;
      state.picture = { warning: state.picture.warning, busy: false, id: null, url: null, takenAt: null, light: null, error: pictureError(CAMERA_DAMAGED) };
      tell();
    },
    async answer(kind, about) {
      const at = warning();
      if (at && about.warning !== at.w.id) return { ok: false };
      if (!at || state.busy !== null || state.limited || !at.w.answers.includes(kind)) return { ok: false };
      const body = { print: at.print, warning: at.w.id, answer: kind };
      if (at.w.picture === 'needed') {
        const mine = state.picture;
        if (!mine || mine.warning !== at.w.id || !mine.id || mine.id !== about.picture || mine.light === 'off') return { ok: false };
        body.picture = mine.id;
        body.bed_checked = true;
      }
      quiet();
      state.busy = at.w.id;
      tell();
      const answer = await api.post(WARNING_ANSWER, { json: body });
      if (state.busy === at.w.id) state.busy = null;
      if (answer.ok) {
        if (answer.body && isPrinter(answer.body.printer)) printerStatus.show(answer.body.printer);
        else printerStatus.refresh();
        tell();
        return { ok: true };
      }
      if (answer.stopped) { tell(); return { ok: false }; }
      const { report } = answer;
      if (report.code === 'delivery.warning_gone') {
        refuse('warn', report, at.print, GONE_NOTE_MS);
        printerStatus.refresh();
      } else if (report.code === 'delivery.warning_needs_picture') {
        state.picture = null;
        refuse('warn', report, at.print);
      } else if (report.code === 'delivery.rate_limited') {
        state.limited = true;
        refuse('error', report, at.print, (answer.retryAfterS > 0 ? answer.retryAfterS : PAIRING_RATE_LIMIT_FALLBACK_S) * 1000);
      } else refuse('error', report, at.print);
      tell();
      return { ok: false };
    },
  };
}
