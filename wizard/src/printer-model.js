// What the printer-status icon and the printer details show (wizard/README-details.md, "The
// printer-status icon"), from the printer object of GET /api/printer
// (contracts/wizard-front-server.md, "The printer object"), as plain data the panel draws
// (panel/printer-icon.js), so that every state is tested without a browser. Every field of the
// printer object is present, null where it does not apply; a time is counted on the page's clock
// from the moment the answer arrived.
import { caseView, followedNotice, headingLine, heardOf } from './outage-model.js';
import * as O from './outage-sentences.js';
import { LAST_PRINT_NOTE_H } from './page-constants.js';
import * as T from './printer-sentences.js';

// The contract's states: its twelve, and `heating`, which only a front server of before
// `preparing` sends and the page shows as `preparing`.
export const PRINTER_STATES = new Set([
  'no_printer', 'not_heard_from', 'offline', 'sending', 'starting', 'preparing', 'printing',
  'waiting_for_person', 'unreachable', 'not_understood', 'failed', 'free', 'heating',
]);
// A front server of before `preparing` says `heating` where the new one says `preparing`.
export const stateOf = (printer) => (printer.state === 'heating' ? 'preparing' : printer.state);

// Where "How to pair a printer" and "How to update it" lead: the page on how to pair a printer,
// docs/guides/how-to-pair-a-printer.md, which nothing serves, read on GitHub; the second at its
// section on bringing the printer connector up to date (wizard/README-details.md).
export const PAIRING_GUIDE = 'https://github.com/6238/PenguinSlicer/blob/main/docs/guides/how-to-pair-a-printer.md';
export const UPDATE_GUIDE = `${PAIRING_GUIDE}#bringing-the-printer-connector-up-to-date`;

// Whether a body of GET /api/printer holds a printer the page can show: a state of the contract,
// and every field the icon and the details read of the type the contract gives it (null or left
// out where the contract allows null). Anything else is the grey dot, never a throw or "NaN".
export function isPrinter(printer) {
  if (!isObject(printer) || !PRINTER_STATES.has(printer.state)) return false;
  if (printer.state === 'no_printer') return true;
  return typeof printer.name === 'string'
    && optional(printer.silent_for_s, isNumber)
    && optional(printer.current, isCurrent)
    && optional(printer.last_print, isLastPrint)
    && optional(printer.connector, isObject);
}

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const isNumber = (v) => typeof v === 'number' && Number.isFinite(v);
const isString = (v) => typeof v === 'string';
const optional = (v, check) => v === null || v === undefined || check(v);
const isSender = (v) => isObject(v) && isString(v.name);
const isTime = (v) => isString(v) && Number.isFinite(Date.parse(v));

function isCurrent(c) {
  return isObject(c)
    && optional(c.sender, isSender)
    && optional(c.description, isString)
    && ['percent', 'sent_percent', 'layer', 'total_layers', 'remaining_min', 'stale_age_s'].every((f) => optional(c[f], isNumber))
    // the share sent is 0 to 100 (contracts/wizard-front-server.md): never "Sending 150%"
    && optional(c.sent_percent, (v) => v >= 0 && v <= 100)
    && optional(c.at_the_printer, isString)
    // the stages seen and the fault (PR-9): a list of names, and an object; what the page cannot
    // read of the fault is left unsaid (faultLine), never a throw
    && optional(c.printer_stages_seen, Array.isArray)
    && optional(c.printer_fault, isObject);
}

function isLastPrint(p) {
  return isObject(p) && isSender(p.sender) && isString(p.ended) && isTime(p.ended_at)
    && optional(p.layer, isNumber) && optional(p.total_layers, isNumber);
}

// The printer's nozzle, its filament sources and the verdict on a plate (PR-13, PR-14: the
// contract's "The printer object: the nozzle, the filament sources and the verdict on a plate").
// isPrinter does not read them: each is checked apart, and one the page cannot read is taken as
// null, so that a malformed one never greys the icon. The rules are the relay's; the page shows
// them and decides nothing.

// A place: {"kind": "external"} or {"kind": "ams", "unit", "slot"}, the unit and slot whole
// numbers from 0. placeKey gives one text for a place, to compare two and to name a radio button.
const isWhole = (v) => Number.isInteger(v) && v >= 0;
export function isPlace(p) {
  if (!isObject(p)) return false;
  if (p.kind === 'external') return Object.keys(p).length === 1;
  return p.kind === 'ams' && isWhole(p.unit) && isWhole(p.slot) && Object.keys(p).length === 3;
}
export function placeKey(p) {
  return p.kind === 'external' ? 'external' : `ams:${p.unit}:${p.slot}`;
}
// The only colours that reach a style: #RRGGBB.
export const COLOUR = /^#[0-9A-Fa-f]{6}$/;
const textOrNull = (v) => v === null || isString(v);

function isSource(s) {
  // (`profile` absent from a front server of before it, read as null)
  return isObject(s) && isPlace(s.place) && textOrNull(s.material) && textOrNull(s.colour) && textOrNull(s.name)
    && (s.profile === undefined || textOrNull(s.profile))
    && ['identified', 'loaded', 'empty', 'choosable'].every((f) => typeof s[f] === 'boolean')
    && textOrNull(s.reason);
}

// filamentSourcesOf(printer): the printer's filament sources, each with its `key` and a colour
// that is #RRGGBB or null, or null when the printer reports none or the list is not one the page
// can read.
export function filamentSourcesOf(printer) {
  const list = isObject(printer) ? printer.filament_sources : null;
  if (!Array.isArray(list) || !list.length || !list.every(isSource)) return null;
  return list.map((s) => ({ ...s, key: placeKey(s.place), profile: s.profile ?? null, colour: s.colour !== null && COLOUR.test(s.colour) ? s.colour : null }));
}

const isReport = (r) => isObject(r) && isString(r.code) && isString(r.message) && isString(r.remedy);
const isWarning = (w) => isObject(w) && isPlace(w.place) && isString(w.message);

// forPlateOf(printer): the relay's verdict on the plate asked with, {print_from, send_allowed,
// refusal, warnings}, or null when there is none or it is not one the page can read (a refusal
// that is not an error report, or `send_allowed` that disagrees with it, among them).
export function forPlateOf(printer) {
  const v = isObject(printer) ? printer.for_plate : null;
  if (!isObject(v) || typeof v.send_allowed !== 'boolean') return null;
  if (!(v.print_from === null || isPlace(v.print_from))) return null;
  if (!(v.refusal === null || isReport(v.refusal)) || v.send_allowed !== (v.refusal === null)) return null;
  if (!Array.isArray(v.warnings) || !v.warnings.every(isWarning)) return null;
  return v;
}

// stopFollowingOf(printer): the delivery job whose Stop following the printer details offer, or
// null. Every user of the group is given its id (`current.delivery`, null only for a print not sent
// from PenguinSlicer: PR-10), and the link is offered once the print has gone quiet
// (`current.stale`), past the moment the relay allowed its start: a plate still on its way
// (`sending`) has Cancel sending instead (wizard/README-details.md, "A print that has gone quiet").
export function stopFollowingOf(printer) {
  if (!isPrinter(printer) || !printer.current) return null;
  const c = printer.current;
  if (printer.state === 'sending' || c.stale !== true) return null;
  return typeof c.delivery === 'string' && c.delivery ? c.delivery : null;
}

// A time of day as anyone reads a clock ("11:25 am"), at `offsetMin` minutes behind UTC (the
// browser's own, `Date.getTimezoneOffset()`, unless a test gives one).
export function timeOfDay(ms, offsetMin = new Date(ms).getTimezoneOffset()) {
  const d = new Date(ms - offsetMin * 60_000);
  const h = d.getUTCHours();
  return `${h % 12 || 12}:${String(d.getUTCMinutes()).padStart(2, '0')} ${h >= 12 ? 'pm' : 'am'}`;
}

// A length of time in minutes, as the mockup writes one ("33 min", "1 h 35 min").
export function hoursMinutes(minutes) {
  const m = Math.max(0, Math.round(minutes));
  return m >= 60 ? `${Math.floor(m / 60)} h ${m % 60} min` : `${m} min`;
}

const known = (value) => value !== null && value !== undefined;

// faultLine(fault): the printer's own sentence for a fault (`printer_fault` of the contract), quoted
// and marked as the printer's with its code, or the code alone when the relay's table holds no
// sentence for it; null for a fault the page cannot read. The relay's text, set as text.
export function faultLine(fault) {
  if (!isObject(fault) || typeof fault.code !== 'string' || !fault.code) return null;
  return typeof fault.message === 'string' && fault.message.trim() ? T.PRINTER_SAYS(fault.message, fault.code) : T.PRINTER_REPORTS(fault.code);
}
// hintLine(fault): PenguinSlicer's own hint beside a fault the page can read (`printer_fault.hint`),
// marked as ours; null when there is none. The relay's text, set as text.
export function hintLine(fault) {
  if (faultLine(fault) === null || typeof fault.hint !== 'string' || !fault.hint.trim()) return null;
  return T.OUR_HINT(fault.hint);
}
// The amber line of a wait in the details: the printer's sentence, our hint, then what to do at the
// printer.
const sentence = (s) => (/[.!?]$/.test(s) ? s : `${s}.`);
function waitLine(c) {
  const parts = [faultLine(c.printer_fault), hintLine(c.printer_fault), typeof c.at_the_printer === 'string' && c.at_the_printer ? c.at_the_printer : null].filter(Boolean);
  return parts.length ? parts.map(sentence).join(' ') : null;
}

// iconOf(printer, {now, answeredAt, offsetMin}): {key, text, sentence}: the mockup's class
// (`s-<key>`), the word on the icon and the one sentence a screen reader hears. `printer` null: no
// answer yet, or none the page can show (a sign-in that could not be made among them): the grey
// dot and "…". The clock's figures only read the case's first sentence of a printer that cannot be
// connected to.
export function iconOf(printer, { now = 0, answeredAt = now, offsetMin } = {}) {
  if (!isPrinter(printer)) return { key: 'pending', text: T.ICON.pending, sentence: T.HEARD.unknown() };
  const { name, current } = printer;
  const state = stateOf(printer);
  const percent = current && known(current.percent) ? Math.floor(current.percent) : null;
  const sent = current && known(current.sent_percent) ? Math.floor(current.sent_percent) : null;
  switch (state) {
    case 'free': return { key: 'idle', text: T.ICON.idle, sentence: T.HEARD.free(name) };
    case 'sending':
      return { key: 'sending', text: sent === null ? T.ICON.sending : `${T.ICON.sending} ${sent}%`, sentence: T.HEARD.sending(name) };
    case 'preparing': return { key: 'printing', text: T.ICON.preparing, sentence: T.HEARD.preparing(name) };
    case 'starting':
    case 'printing':
      return { key: 'printing', text: percent === null ? T.ICON.printing : `${T.ICON.printing} ${percent}%`, sentence: T.HEARD.printing(name) };
    case 'waiting_for_person':
      return { key: 'waiting', text: T.ICON.waiting, sentence: T.HEARD.waiting(name) };
    case 'failed': return { key: 'failed', text: T.ICON.failed, sentence: T.HEARD.failed(name) };
    // "Not connected" in all nine cases of a printer that cannot be connected to, and a screen
    // reader hears the case's first sentence after it (outage-model.js)
    case 'offline':
    case 'unreachable':
      return { key: 'offline', text: O.NOT_CONNECTED, sentence: heardOf(printer, caseView(printer, { now, answeredAt, offsetMin })) };
    case 'not_understood': return { key: 'unknown', text: T.ICON.unknown, sentence: T.HEARD.notUnderstood(name) };
    case 'no_printer': return { key: 'none', text: T.ICON.none, sentence: T.HEARD.noPrinter() };
    default: return { key: 'pending', text: T.ICON.pending, sentence: T.HEARD.notHeardFrom(name) };
  }
}

// detailsOf(printer, {now, answeredAt, offsetMin}): {title, sub, rows, case, trouble, open}, the
// printer details under the printer's name and the heading's second line (`sub`). Each row is one
// of {note, link?} (a grey line, with a link after it), {late} (the amber line of what to do at
// the printer), {grid: [[label, value], …]} (the figures), {bar} (the share sent,
// `current.sent_percent`, 0 to 1), {heading} ("What to do") and {steps: [{text, link}]} (its
// numbered list). In the states offline and unreachable with no print followed, `case` is the case
// shown, `trouble` the grey "Troubleshooting details" ({title, lines}, null with no line) drawn
// under the two fields of a change, and `open` the field open from the start (outage-model.js).
// `unpairedAt`: the moment the page last saw the group with no printer paired (printer.js); a
// `last_print` that ended before it belongs to an earlier pairing and is left out.
export function detailsOf(printer, { now, answeredAt = now, offsetMin, unpairedAt = null } = {}) {
  if (!isPrinter(printer)) return { title: null, rows: [{ note: T.STATUS_NOT_KNOWN }] };
  const time = (ms) => timeOfDay(ms, offsetMin ?? new Date(ms).getTimezoneOffset());
  const { state, name, current, connector } = printer;
  const earlier = (p) => p && isNumber(unpairedAt) && Date.parse(p.ended_at) <= unpairedAt;
  const last = earlier(printer.last_print) ? null : printer.last_print;
  if (state === 'no_printer') {
    return { title: T.NO_PRINTER_TITLE, rows: [{ note: T.NEEDS_PAIRING, link: { text: T.HOW_TO_PAIR, href: PAIRING_GUIDE } }] };
  }
  const rows = [];
  let view = null;
  // a printer followed to a new IP address, in any state, for 24 hours
  const followed = followedNotice(printer, { now, answeredAt, offsetMin });
  if (followed) rows.push({ note: followed });
  if (current) rows.push(...printRows(printer, { time, answeredAt }));
  else if (state === 'free') {
    rows.push({ note: T.NOTHING_PRINTING });
    if (last && (last.ended === 'done' || last.ended === 'stopped') && now - Date.parse(last.ended_at) < LAST_PRINT_NOTE_H * 3_600_000) {
      const line = last.ended === 'done' ? T.LAST_FINISHED : T.LAST_STOPPED;
      rows.push({ note: line(time(Date.parse(last.ended_at)), last.sender.you ? T.YOU : last.sender.name) });
    }
  } else if (state === 'failed') {
    if (last && last.ended === 'failed') {
      rows.push({ grid: [[T.LABEL.sentBy, T.WHO(last.sender.name, last.sender.you)],
        [T.LABEL.stopped, T.STOPPED_AT(time(Date.parse(last.ended_at)), last.layer, last.total_layers)]] });
    } else rows.push({ note: T.FAILED_AT_PRINTER });
  } else if (state === 'offline' || state === 'unreachable') {
    // the case's text: what was observed, when the printer was last connected, what to do
    view = caseView(printer, { now, answeredAt, offsetMin });
    for (const p of view.paragraphs) rows.push({ note: p });
    if (view.computer) rows.push({ note: view.computer });
    rows.push({ heading: O.WHAT_TO_DO }, { steps: view.steps }, { note: view.works });
  } else if (state === 'not_understood') rows.push({ note: T.NOT_UNDERSTOOD(name) });
  if (state === 'not_heard_from') {
    rows.push({ note: printer.pairing === 'awaiting_connector' ? T.NOT_FINISHED_PAIRING : T.WAITING_TO_HEAR(name) });
  }
  // under any row: a print no longer followed, until the next print; and an old connector
  if (!current && last && (last.ended === 'stopped_following' || last.ended === 'given_up')) {
    const whose = T.WHOSE(last.sender.name, last.sender.you);
    rows.push({ note: last.ended === 'given_up' ? T.GAVE_UP(whose) : T.STOPPED_FOLLOWING(whose, time(Date.parse(last.ended_at))) });
  }
  if (connector && connector.outdated) rows.push({ note: T.OUTDATED(name), link: { text: T.HOW_TO_UPDATE, href: UPDATE_GUIDE } });
  return {
    title: name, sub: headingLine(printer), rows, case: view ? view.case : null,
    trouble: view && view.trouble.length ? { title: O.TROUBLESHOOTING, lines: view.trouble } : null,
    open: view ? view.open : null,
  };
}

// The rows of the print going on now: sending, preparing or printing, waiting for a person, or a
// print gone quiet (its last figures and when the last news came), whatever the printer's state.
function printRows(printer, { time, answeredAt }) {
  const { current: c } = printer;
  const state = stateOf(printer);
  const rows = [];
  // the figures are as of the last fresh word: the answer, or the last news of a print gone quiet
  const asOf = c.stale && known(c.stale_age_s) ? answeredAt - c.stale_age_s * 1000 : answeredAt;
  const who = c.sender ? T.WHO(c.sender.name, c.sender.you) : null;
  const left = known(c.remaining_min) ? [[T.LABEL.timeLeft, hoursMinutes(c.remaining_min)], [T.LABEL.finish, time(asOf + c.remaining_min * 60_000)]] : [];
  const percent = known(c.percent) ? Math.floor(c.percent) : null;
  if (!c.from_penguinslicer) rows.push({ note: T.STARTED_AT_PRINTER });
  const grid = [];
  if (state === 'sending') {
    // the share of the file uploaded (`sent_percent`), never the printer's own percent
    const sent = known(c.sent_percent) ? Math.floor(c.sent_percent) : null;
    if (c.description) grid.push([T.LABEL.sending, c.description]);
    if (who) grid.push([T.LABEL.sentBy, who]);
    if (sent !== null) grid.push([T.LABEL.done, T.DONE_SENDING(sent)]);
    grid.push(...left);
    rows.push({ grid });
    if (sent !== null) rows.push({ bar: sent / 100 });
    return rows;
  }
  if (who) grid.push([T.LABEL.sentBy, who]);
  if (state === 'preparing') grid.push([T.LABEL.done, T.DONE_PREPARING]);
  else if (percent !== null) grid.push([T.LABEL.done, `${percent}%`]);
  if (state !== 'waiting_for_person') grid.push(...left);
  if (grid.length) rows.push({ grid });
  const wait = state === 'waiting_for_person' ? waitLine(c) : null;
  if (wait) rows.push({ late: wait });
  if (c.stale) rows.push({ note: T.NO_NEWS_SINCE(time(asOf)) });
  return rows;
}
