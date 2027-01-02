// The printer's last ending and its news (wizard/README-details.md, "The last print's ending";
// the design of Mon 2026-12-07; contracts/wizard-front-server.md, "The last print's ending and
// the printer's state"), as plain data that the icon, the printer details and the Send
// step draw, so that every case is tested without a browser.
//
// The front server holds neither news nor "seen": this module decides news, on the page's clock.
// The end is placed at the moment the answer arrived less `ended_age_s`, and `ended_after` the
// same distance before it as the front server's two times are apart, so that a wrong clock in the
// browser changes nothing. The time is exact when the two are at most EXACT_WITHIN_S apart, a span
// when further, a bound when `ended_after` is null; only an exact time can be news.
import { EXACT_WITHIN_S, NEWS_WINDOW_MS } from './page-constants.js';
import { moment } from './outage-model.js';
import * as T from './printer-sentences.js';
import { acting, named, throughClaude } from './with-claude.js';

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const isText = (v) => typeof v === 'string' && v.trim() !== '';
const isTime = (v) => typeof v === 'string' && Number.isFinite(Date.parse(v));
const isCount = (v) => typeof v === 'number' && Number.isFinite(v) && v >= 0;
const nullOr = (v, check) => v === null || v === undefined || check(v);

// The three endings that can be news; `stopped_following` and `given_up` never are.
export const NEWS_ENDINGS = new Set(['done', 'failed', 'stopped']);
// The states of a print going: no ending is news while one is.
const PRINT_GOING = new Set(['sending', 'starting', 'preparing', 'heating', 'printing', 'waiting_for_person']);

// faultLine(fault): the printer's own sentence for a fault, quoted and marked as the printer's with
// its code, or the code alone when the relay's table holds no sentence for it; null for a fault the
// page cannot read. The relay's text, set as text.
export function faultLine(fault) {
  if (!isObject(fault) || typeof fault.code !== 'string' || !fault.code) return null;
  return typeof fault.message === 'string' && fault.message.trim() ? T.PRINTER_SAYS(fault.message, fault.code) : T.PRINTER_REPORTS(fault.code);
}
// hintLine(fault): PenguinSlicer's own hint beside a fault the page can read, marked as ours; null
// when there is none.
export function hintLine(fault) {
  if (faultLine(fault) === null || typeof fault.hint !== 'string' || !fault.hint.trim()) return null;
  return T.OUR_HINT(fault.hint);
}

// lastEndingOf(printer): the printer object's `last_ending` when it is one the page can read, else
// null. `undefined` (no key: a front server of before) and a malformed one are both null: neither
// greys the icon, and neither shows a line.
export function lastEndingOf(printer) {
  const e = isObject(printer) ? printer.last_ending : null;
  if (!isObject(e) || typeof e.ended !== 'string') return null;
  const sender = (v) => isObject(v) && typeof v.name === 'string';
  const ok = nullOr(e.id, isText) && nullOr(e.sender, sender) && nullOr(e.description, (v) => typeof v === 'string')
    && nullOr(e.stopped_by, isObject) && nullOr(e.printer_fault, isObject)
    && nullOr(e.layer, isCount) && nullOr(e.total_layers, isCount)
    && nullOr(e.ended_at, isTime) && nullOr(e.ended_after, isTime) && nullOr(e.ended_age_s, isCount);
  // a print PenguinSlicer sent names its sender
  if (!ok || (e.from_penguinslicer === true && !sender(e.sender))) return null;
  return e;
}

// whenOf(ending, {answeredAt}): {kind, end, after}: kind 'exact', 'span', 'bound', or 'unknown'
// for the printer's word alone (`ended_at` null); `end` and `after` on the page's clock.
export function whenOf(e, { answeredAt }) {
  if (!e || !isTime(e.ended_at) || !isCount(e.ended_age_s)) return { kind: 'unknown', end: null, after: null };
  const end = answeredAt - e.ended_age_s * 1000;
  if (!isTime(e.ended_after)) return { kind: 'bound', end, after: null };
  const apart = Math.max(0, Date.parse(e.ended_at) - Date.parse(e.ended_after));
  return { kind: apart <= EXACT_WITHIN_S * 1000 ? 'exact' : 'span', end, after: end - apart };
}

// The honest time form of `when`, in the browser's time zone, US form (outage-model.js's moment):
// with its preposition for a sentence ("at 3:12 pm", "on Sat 3:12 pm", "between Sat 6:30 pm and
// 9:00 am", "before 9:00 am"), or bare for the grey line ("3:12 pm", "Sat 3:12 pm", and the same
// span and bound).
export function whenWords(when, { now, offsetMin, bare = false }) {
  const m = (ms) => moment(ms, { now, offsetMin });
  if (when.kind === 'exact') return bare ? m(when.end).t : m(when.end).at;
  if (when.kind === 'span') return `between ${m(when.after).t} and ${m(when.end).t}`;
  if (when.kind === 'bound') return `before ${m(when.end).t}`;
  return null;
}

// The moment from which the news window is counted for the sender's card and note: `ended_after`
// of a span, else the end.
export const windowFrom = (when) => (when.kind === 'span' ? when.after : when.end);

// newsOf(printer, {now, answeredAt, newsWindowMs, unpairedAt}): {ending, when, inWindow, news}, or
// null with no last ending the page can show. `inWindow`: an exact time less than the news window
// ago, of an ending that can be news. `news`: inWindow and no print going. An ending that ended at
// or before the moment the page last saw no printer paired belongs to an earlier pairing: null.
export function newsOf(printer, { now, answeredAt = now, newsWindowMs = NEWS_WINDOW_MS, unpairedAt = null } = {}) {
  const ending = lastEndingOf(printer);
  if (!ending || !isObject(printer) || printer.state === 'no_printer') return null;
  const when = whenOf(ending, { answeredAt });
  if (when.end !== null && Number.isFinite(unpairedAt) && when.end <= unpairedAt) return null;
  const inWindow = NEWS_ENDINGS.has(ending.ended) && when.kind === 'exact' && now - when.end < newsWindowMs;
  const going = Boolean(printer.current) || PRINT_GOING.has(printer.state);
  return { ending, when, inWindow, news: inWindow && !going };
}

// Whose print it was, as a sentence says it.
const printOf = (sender, description = null) => (throughClaude(sender) ? T.PRINT_WITH_CLAUDE : T.PRINT_OF)(sender.name, sender.you === true, description);

// The ending's sentence ("Alex Chen's print failed at 3:12 pm."), for an ending with a time; with
// `plate`, the printer details' form, which adds the plate and, for a failure, the layer. Null for
// an ending that is not done, failed or stopped, or without a time.
export function endingSentence(e, when, { now, offsetMin, plate = false }) {
  const w = whenWords(when, { now, offsetMin });
  if (!w || !NEWS_ENDINGS.has(e.ended)) return null;
  const by = isObject(e.stopped_by) ? e.stopped_by : null;
  const stopKind = !by ? 'stoppedBySomeone'
    : by.kind === 'printer' ? 'stoppedOnScreen'
      : by.kind === 'user' && by.you === true && !throughClaude(by) ? 'stoppedByYou'
        : by.kind === 'user' && (by.you === true || isText(by.name)) ? 'stoppedBy' : 'stoppedBySomeone';
  const stopper = stopKind === 'stoppedBy' ? acting(by.you === true ? T.YOU_FIRST : by.name, by) : null;
  if (e.from_penguinslicer !== true) {
    const S = T.ENDING_AT_PRINTER;
    if (e.ended === 'failed') return S.failed(w);
    if (e.ended === 'done') return S.done(w);
    return stopKind === 'stoppedBy' ? S.stoppedBy(stopper, w) : S[stopKind](w);
  }
  const print = printOf(e.sender, plate && isText(e.description) ? e.description : null);
  if (e.ended === 'failed') return plate ? T.ENDING.failed(print, w, e.layer, e.total_layers) : T.ENDING.failed(print, w);
  if (e.ended === 'done') return T.ENDING.done(print, w);
  return stopKind === 'stoppedBy' ? T.ENDING.stoppedBy(stopper, print, w) : T.ENDING[stopKind](print, w);
}

// Whose print, for the grey line: "Alex Chen", "you", or "started on the printer's screen".
function whoOf(e) {
  if (e.from_penguinslicer !== true) return T.STARTED_ON_SCREEN;
  return named(e.sender.you === true ? T.YOU : e.sender.name, e.sender);
}

// What failed, for a failure: the printer's sentence for its fault (or that it gave no reason), and
// PenguinSlicer's note under it when there is one. Each line a row of `style`.
function failedRows(e, style) {
  if (e.ended !== 'failed') return [];
  const rows = [{ [style]: faultLine(e.printer_fault) ?? T.NO_REASON }];
  const hint = hintLine(e.printer_fault);
  if (hint) rows.push({ note: hint });
  return rows;
}

// endingRows(printer, {now, answeredAt, offsetMin, newsWindowMs, unpairedAt}): {rows, shown}: the
// printer details' lines of the last ending, under "Nothing is printing." or a case's text, and the
// ending whose sentence they show while it is in the news window ({id, ended}, for "seen"), else
// null. Rows: {ending} (its sentence, in ink), {amber} (what failed), {note} (grey). In the window
// (seen or not), the sentence with the plate, what failed, and "Check the plate before the next
// print."; past it, or a span or a bound, one grey line with what failed under it in grey; the
// printer's word alone, its grey sentence; a print no longer followed, its line, until the next
// print.
export function endingRows(printer, options) {
  const { now, offsetMin } = options;
  const n = newsOf(printer, options);
  if (!n || printer.current) return { rows: [], shown: null };
  const { ending: e, when } = n;
  if (e.ended === 'stopped_following' || e.ended === 'given_up') {
    if (e.from_penguinslicer !== true) return { rows: [], shown: null };
    const print = printOf(e.sender);
    if (e.ended === 'given_up') return { rows: [{ note: T.GAVE_UP(print) }], shown: null };
    const w = when.end !== null ? moment(when.end, { now, offsetMin }).at : null;
    return { rows: w ? [{ note: T.STOPPED_FOLLOWING(print, w) }] : [], shown: null };
  }
  if (!NEWS_ENDINGS.has(e.ended)) return { rows: [], shown: null };
  if (when.kind === 'unknown') {
    if (e.ended === 'done') return { rows: [], shown: null };
    return { rows: [{ note: e.ended === 'failed' ? T.PRINTER_WORD_FAILED : T.PRINTER_WORD_STOPPED }, ...failedRows(e, 'note')], shown: null };
  }
  if (n.inWindow) {
    return {
      rows: [{ ending: endingSentence(e, when, { now, offsetMin, plate: true }) }, ...failedRows(e, 'amber'), { note: T.CHECK_PLATE }],
      shown: isText(e.id) ? { id: e.id, ended: e.ended } : null,
    };
  }
  const line = T.LAST_PRINT_ENDED[e.ended](whenWords(when, { now, offsetMin, bare: true }), whoOf(e));
  return { rows: [{ note: line }, ...failedRows(e, 'note')], shown: null };
}

// noticeOf(printer): the printer notice's three sentences, {first, says, todo}, with `hint` when
// the relay gives one, or null. Only while the printer is free (the contract gives it then only).
export function noticeOf(printer) {
  const n = isObject(printer) && printer.state === 'free' && !printer.current ? printer.printer_notice : null;
  const says = faultLine(n);
  if (!says) return null;
  return { first: T.NOTICE_FIRST, says, hint: hintLine(n), todo: T.NOTICE_TODO };
}

// badgeOf(printer, {now, answeredAt, newsWindowMs, unpairedAt, seen}): the badge on the icon's
// glyph, {kind, id, ended, sentence}, while the last ending is news and this user has not seen it
// (`seen(id)`), or null. kind: 'failed' (red "!"), 'done' (green tick), 'stopped' (grey square).
// `sentence` is the ending's short sentence, which a screen reader hears after the icon's.
export function badgeOf(printer, { now, answeredAt = now, offsetMin, newsWindowMs = NEWS_WINDOW_MS, unpairedAt = null, seen = () => false } = {}) {
  const n = newsOf(printer, { now, answeredAt, newsWindowMs, unpairedAt });
  if (!n || !n.news || !isText(n.ending.id) || seen(n.ending.id)) return null;
  return {
    kind: n.ending.ended, id: n.ending.id, ended: n.ending.ended,
    sentence: endingSentence(n.ending, n.when, { now, offsetMin }),
  };
}

// sendLead(printer, options): the ending's sentence that leads the Send step's plate-clear line, and
// the ending it shows ({sentence, shown}), while the last ending is in the news window and no print
// is going; else null. The user's own print has no sentence here (`sentence` null) only while the
// step's card of the last print tells the same ending (`cardTells(delivery)`, printing.js's); with
// no such card (a print no longer followed, then seen to end; the page's own print not yet read)
// the sentence leads the line, so that the step always tells the ending it reports as shown.
export function sendLead(printer, options) {
  const n = newsOf(printer, options);
  if (!n || !n.news) return null;
  const e = n.ending;
  const shown = isText(e.id) ? { id: e.id, ended: e.ended } : null;
  const cardTells = typeof options.cardTells === 'function' ? options.cardTells : () => false;
  if (e.from_penguinslicer === true && e.sender.you === true && isText(e.delivery) && cardTells(e.delivery)) return { sentence: null, shown };
  return { sentence: endingSentence(e, n.when, options), shown };
}
