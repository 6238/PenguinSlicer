// A printer's warning answered from the print card (the contract's "Answering a warning"): what the
// card shows of the status's `current.pause_warning` (warningParts), and the page's part of an answer
// (createPauseWarning). Which warnings may be answered is the relay's:
// the page offers what `answers` lists and sends what the user pressed.
// A camera picture beside it is print-picture.js's, and no button, question or note here depends on one.
import { PAIRING_RATE_LIMIT_FALLBACK_S } from './page-constants.js';
import { isPrinter } from './printer-model.js';
import * as T from './pause-warning-sentences.js';
import { YOU_FIRST } from './printer-sentences.js';
import { acting, throughClaude } from './with-claude.js';

export const WARNING_ANSWER = '/api/printer/warning-answer';
// How long a refusal stands on the card once the warning it was about is no longer there.
export const GONE_NOTE_MS = 20_000;
const LIVE = new Set(['asked', 'given', 'sent']);

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const words = (v) => (typeof v === 'string' && v ? v : null);
const sentence = (kind, report) => ({ kind, what: report.message, todo: words(report.remedy) });

function readWarning(current) {
  const w = isObject(current) ? current.pause_warning : null;
  return isObject(w) && words(w.id) && words(current.print) && Array.isArray(w.answers) ? w : null;
}

// warningParts(current, state): the card's part for a pause warning, or null when there is
// none and nothing to say. `state` the page's own (createPauseWarning).
//   lines     the sentences above the buttons
//   todo      what to do, in place of the printer details' own words while the buttons stand;
//             null: the card's own `at_the_printer` stands
//   note      {kind, what, todo}: a refusal, or what became of the answer
//   buttons   [{answer, label, disabled, question}]
export function warningParts(current, state) {
  const w = readWarning(current);
  const refusal = state.refusal && state.refusal.print === (isObject(current) ? current.print : null) ? state.refusal : null;
  const note = refusal ? { kind: refusal.kind, what: refusal.what, todo: refusal.todo } : null;
  if (!w) return note ? { lines: [], todo: null, note, buttons: [], print: current.print, warning: null } : null;
  const risk = words(w.risk) ?? '';
  const answer = isObject(w.answer) ? w.answer : null;
  const going = answer && LIVE.has(answer.state);
  const offered = ['try_again', 'ignore'].filter((a) => w.answers.includes(a));
  const open = offered.length > 0;
  const busy = state.busy === w.id;
  const lines = [];
  if (w.again === true && !going) lines.push(T.SAME_AGAIN);
  if (going) {
    const label = T.ANSWER[answer.answer] ?? T.IGNORE;
    const by = isObject(answer.by) ? answer.by : {};
    const you = by.you === true || !words(by.name);
    lines.push(you && !throughClaude(by) ? T.ANSWERING_YOU(label) : T.ANSWERING(acting(you ? YOU_FIRST : by.name, by), label));
  }
  let said = note;
  if (!said && answer && isObject(answer.error) && words(answer.error.message)) said = sentence('warn', answer.error);
  const question = (a) => {
    if (w.set === 'bed') return T.BED_QUESTION[a](risk).trim();
    return a === 'ignore' ? T.IGNORE_QUESTION(risk).trim() : null;
  };
  return {
    print: current.print,
    warning: w.id,
    lines,
    todo: open ? words(w.todo) : null,
    note: said,
    buttons: open ? offered.map((a) => ({
      answer: a,
      label: T.ANSWER[a],
      disabled: busy || state.limited,
      question: question(a),
    })) : [],
  };
}

// createPauseWarning({api, clock, printerStatus, printer, tell}): `printer()` the
// printer object of the card shown or null, whose configuration the answer names, `tell()` says that what the card shows may have changed.
//   state             what warningParts reads
//   answer(kind, about)  POST /api/printer/warning-answer for the warning shown; the 202's printer
//                     shown at once. `about` is {warning}, the id the user's press was about:
//                     when the card has moved on to another since, nothing is sent
export function createPauseWarning({ api, clock, printerStatus, printer, tell }) {
  const state = { busy: null, limited: false, refusal: null };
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
    async answer(kind, about) {
      const at = warning();
      if (at && about.warning !== at.w.id) return { ok: false };
      if (!at || state.busy !== null || state.limited || !at.w.answers.includes(kind)) return { ok: false };
      const body = { print: at.print, warning: at.w.id, answer: kind };
      quiet();
      state.busy = at.w.id;
      tell();
      const answer = await api.post(WARNING_ANSWER, { json: body, group: at.p.configuration });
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
      } else if (report.code === 'delivery.rate_limited') {
        state.limited = true;
        refuse('error', report, at.print, (answer.retryAfterS > 0 ? answer.retryAfterS : PAIRING_RATE_LIMIT_FALLBACK_S) * 1000);
      } else refuse('error', report, at.print);
      tell();
      return { ok: false };
    },
  };
}
