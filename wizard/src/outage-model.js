// What the page shows of a printer that PenguinSlicer cannot connect to (wizard/README-details.md,
// "A printer that cannot be connected to"), from the printer object's fields of
// contracts/wizard-front-server.md, "A printer that cannot be connected to", as plain
// data that the printer details, the icon and the Send step draw, so that every case and every
// value present or absent is tested without a browser. Every sentence is outage-sentences.js's.
//
// A sentence uses only values that exist (the design's rule 8): a sentence whose value is missing
// is left out, and a case whose first sentence needs a value that is missing (which the contract's
// relay never sends, but a front server of before or a damaged answer might) is shown with
// not_known's first sentence and its own steps. An age (`*_age_s`) is counted from the moment the
// answer arrived; a time (`lost_at`, `paired.at`, `asked_at`) is the front server's.
import * as O from './outage-sentences.js';
import { timeOfDay } from './time-words.js';

// The nine cases (the design's table), in its order.
export const CASES = [
  'connector_offline', 'access_code_rejected', 'connected_no_status', 'connector_computer_moved', 'other_device',
  'blocked_on_computer', 'printer_not_accepting', 'no_answer', 'not_known',
];
// The tenth, of several printers: the printer's connector synced without the ability
// `several_printers` (a printer connector started before PenguinSlicer's update). The relay sends
// it with the state offline while the printer connector itself is online.
export const NEEDS_RESTART = 'connector_needs_restart';
// The cases in which the connector searches: the search's line is shown only in these.
const SEARCHING = new Set(['no_answer', 'other_device', 'printer_not_accepting', 'connector_computer_moved']);
// The cases that send the user to the computer running the printer connector.
const TO_THE_COMPUTER = new Set(['connector_offline', 'connector_computer_moved', 'blocked_on_computer', 'connector_needs_restart']);
// The guide page the steps link to, "The printer connector: starting it, restarting it and checking
// that it is running", at its two places (the contract's "The guide page the steps link to").
export const CONNECTOR_GUIDE = 'https://penguinslicer.popcornpenguins.com/guides/printer-connector';
export const CHECK_AND_START_LINK = { text: O.HOW_TO_CHECK_AND_START, href: `${CONNECTOR_GUIDE}#check-that-it-is-running` };
export const RESTART_LINK = { text: O.HOW_TO_RESTART, href: `${CONNECTOR_GUIDE}#restart-it` };
// The guide's section "After the update: getting your printer back", for connector_needs_restart.
export const AFTER_UPDATE_LINK = { text: O.HOW_TO_RESTART, href: `${CONNECTOR_GUIDE}#after-the-update-getting-your-printer-back` };
// A followed printer's notice is shown for 24 hours.
export const FOLLOWED_NOTICE_S = 24 * 3600;

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const isText = (v) => typeof v === 'string' && v.trim() !== '';
const isCount = (v) => typeof v === 'number' && Number.isFinite(v) && v >= 0;
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

// An IP address as the page shows it: the word `public` as "a public IP address"; null for none.
export function addressText(address) {
  if (!isText(address)) return null;
  return address === 'public' ? O.PUBLIC_ADDRESS : address;
}

// A moment in the browser's time zone, US form: {t, at}. `t` is "2:15 pm" on the day of `now`,
// "Sat 2:15 pm" within six days of it, else "Nov 28, 2:15 pm"; `at` is the same with the design's
// preposition, "at 2:15 pm" on the day of `now` and "on Sat 2:15 pm" on another.
export function moment(ms, { now, offsetMin }) {
  const off = (at) => offsetMin ?? new Date(at).getTimezoneOffset();
  const local = new Date(ms - off(ms) * 60_000);
  const today = new Date(now - off(now) * 60_000);
  const clock = timeOfDay(ms, off(ms));
  const dayOf = (d) => Math.floor(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()) / 86_400_000);
  const apart = Math.abs(dayOf(local) - dayOf(today));
  if (apart === 0) return { t: clock, at: `at ${clock}` };
  const t = apart <= 6 ? `${DAYS[local.getUTCDay()]} ${clock}` : `${MONTHS[local.getUTCMonth()]} ${local.getUTCDate()}, ${clock}`;
  return { t, at: `on ${t}` };
}

// A date alone, "Dec 5", in the browser's time zone.
export function dateText(ms, offsetMin) {
  const local = new Date(ms - (offsetMin ?? new Date(ms).getTimezoneOffset()) * 60_000);
  return `${MONTHS[local.getUTCMonth()]} ${local.getUTCDate()}`;
}

// The heading's second line: the serial number's last 4 characters and the IP address in use, each
// left out when it does not exist; null when neither does.
export function headingLine(printer) {
  if (!isObject(printer)) return null;
  const parts = [];
  if (isText(printer.serial_end)) parts.push(O.SERIAL_ENDING(printer.serial_end));
  const address = addressText(printer.address);
  if (address) parts.push(printer.address === 'public' ? address : O.IP_ADDRESS(address));
  return parts.length ? parts.join(O.HEADING_JOIN) : null;
}

// The printer's outage as the page reads it: the case, and the outage's keys, or null in a state
// that is not offline or unreachable. A front server of before sends no `outage`: offline is then
// connector_offline (the relay's whenever the state is offline) and unreachable is not_known, with
// no time. The one exception is connector_needs_restart, which the relay sends with offline while
// the printer connector itself is online.
export function outageOf(printer) {
  if (!isObject(printer) || (printer.state !== 'offline' && printer.state !== 'unreachable')) return null;
  const o = isObject(printer.outage) ? printer.outage : {};
  if (o.case === NEEDS_RESTART) return { ...o, case: NEEDS_RESTART };
  let kind = printer.state === 'offline' ? 'connector_offline' : o.case;
  if (printer.state === 'unreachable' && (!CASES.includes(kind) || kind === 'connector_offline')) kind = 'not_known';
  return { ...o, case: kind };
}

// The last-connected sentence, {sentence, form, at}: `form` is 'last' ("…was last connected at…"),
// 'paired' or 'at_least'; null when no time of the last connection is known.
function lastConnected(o, when, names) {
  const ms = isText(o.lost_at) ? Date.parse(o.lost_at) : NaN;
  if (!Number.isFinite(ms)) return null;
  const m = when(ms);
  if (o.lost_at_least === true) return { sentence: O.DISCONNECTED_AT_LEAST(m.t, names), form: 'at_least', m };
  if (o.last_message_from === 'pair') return { sentence: O.NOT_CONNECTED_SINCE_PAIRED(m.at, names), form: 'paired', m };
  return { sentence: O.LAST_CONNECTED(m.at, names), form: 'last', m };
}

// The line about the computer: its system, and who paired the printer and when; each sentence left
// out when its value does not exist; null when neither does.
export function computerLine(printer, offsetMin) {
  const parts = [];
  const runs = O.RUNS_ON[printer.connector_os];
  if (runs) parts.push(runs);
  const p = printer.paired;
  if (isObject(p) && isObject(p.by) && isText(p.by.name) && Number.isFinite(Date.parse(p.at))) {
    parts.push(O.PAIRED_BY(p.by.name, dateText(Date.parse(p.at), offsetMin)));
  }
  return parts.length ? parts.join(' ') : null;
}

const step = (text, link = null) => ({ text, link });

// caseView(printer, {now, answeredAt, offsetMin}): what the printer details show for the case,
// {case, first, paragraphs, computer, steps, works, open, trouble}, or null when the printer is not
// offline or unreachable. `first` is the case's first sentence (the icon's and the Send step's);
// `paragraphs` are the text under the heading (the first sentence and the last-connected sentence,
// then what follows them); `steps` are "What to do", each {text, link}; `works` how the user knows
// it worked; `open` the field open from the start ('access_code' or null); `trouble` the lines of
// "Troubleshooting details", each shown only when its value exists.
export function caseView(printer, { now, answeredAt = now, offsetMin } = {}) {
  const o = outageOf(printer);
  if (!o) return null;
  const ago = (s) => answeredAt - s * 1000;
  const when = (ms) => moment(ms, { now, offsetMin });
  const names = O.namesOf(printer);
  const last = lastConnected(o, when, names);
  const address = addressText(printer.address);
  const serialEnd = isText(printer.serial_end) ? printer.serial_end : null;
  const lc = last ? [last.sentence] : [];
  const view = { case: o.case, first: null, paragraphs: [], computer: null, steps: [], works: O.WITHIN_2_MINUTES, open: null, trouble: [] };
  const unknownFirst = () => { view.first = O.CANNOT_CONNECT(names); view.paragraphs.push([O.CANNOT_CONNECT(names), ...lc].join(' ')); };
  // A step compares the printer's screen with the IP address in use: never with "a public IP
  // address", whose steps take the form without an IP address.
  const stepAddress = printer.address === 'public' ? null : address;
  const noAnswerSteps = () => (stepAddress ? O.NO_ANSWER_STEPS(stepAddress) : O.NO_ANSWER_STEPS('').filter((_, i) => i !== 2)).map((s) => step(s));
  switch (o.case) {
    case 'connector_offline': {
      view.first = O.OFFLINE_FIRST(names);
      const silent = isCount(printer.silent_for_s) ? printer.silent_for_s + Math.max(0, (now - answeredAt) / 1000) : null;
      let heard = null;
      if (silent !== null) {
        heard = printer.silent_at_least === true ? O.OFFLINE_HEARD_FOR_AT_LEAST(Math.floor(silent / 60)) : O.OFFLINE_HEARD_AT(when(now - silent * 1000).at);
      }
      view.paragraphs.push([view.first, heard].filter(Boolean).join(' '), O.OFFLINE_WHAT_IT_IS);
      view.steps = [step(O.OFFLINE_STEPS[0]), step(O.OFFLINE_STEPS[1], CHECK_AND_START_LINK)];
      view.works = O.WITHIN_1_MINUTE;
      break;
    }
    case 'connector_needs_restart':
      view.first = O.NEEDS_RESTART_FIRST(names);
      view.paragraphs.push(view.first, O.NEEDS_RESTART_UNTIL(names));
      view.steps = [step(O.NEEDS_RESTART_STEP(names), AFTER_UPDATE_LINK)];
      view.works = O.WITHIN_1_MINUTE;
      break;
    case 'access_code_rejected':
      view.first = O.REJECTED_FIRST(names);
      view.paragraphs.push([view.first, ...lc].join(' '));
      view.steps = O.REJECTED_STEPS.map((s) => step(s));
      view.works = O.REJECTED_WORKS;
      view.open = 'access_code';
      break;
    case 'connected_no_status':
      view.first = O.NO_STATUS_FIRST;
      view.paragraphs.push([O.NO_STATUS_FIRST, ...lc].join(' '));
      view.steps = O.NO_STATUS_STEPS.map((s) => step(s));
      break;
    case 'connector_computer_moved': {
      const c = isObject(o.computer) ? o.computer : {};
      const then = addressText(c.address_then);
      const nowAddress = addressText(c.address_now);
      if (then && nowAddress && then !== nowAddress && c.same_network === false && last && last.form === 'last') {
        view.first = O.MOVED_FIRST;
        view.paragraphs.push([O.MOVED_FIRST, O.MOVED_WAS(then, last.m.at), O.MOVED_NOW(nowAddress)].join(' '));
      } else if (last && last.form === 'last') {
        view.first = O.MOVED_ROUTER(last.m.t);
        view.paragraphs.push(view.first);
      } else unknownFirst();
      view.steps = (address ? O.MOVED_STEPS : O.MOVED_STEPS.slice(0, 2)).map((s) => step(s));
      break;
    }
    case 'other_device':
      if (address && isText(o.other_serial_end) && serialEnd) {
        view.first = O.OTHER_PRINTER_FIRST(address);
        const tail = last && last.form === 'last' ? [O.THAT_PRINTER_LAST_CONNECTED(last.m.at)] : lc;
        view.paragraphs.push([view.first, O.OTHER_PRINTER_SERIAL(o.other_serial_end), O.OTHER_PRINTER_PAIRED(serialEnd), ...tail].join(' '));
        view.steps = O.OTHER_PRINTER_STEPS(serialEnd).map((s) => step(s));
        view.works = O.OTHER_PRINTER_WORKS;
      } else if (address) {
        view.first = O.OTHER_DEVICE_FIRST(address);
        const tail = last && last.form === 'last' ? [O.LAST_CONNECTED_THERE(last.m.at)] : lc;
        view.paragraphs.push([view.first, ...tail].join(' '));
        view.steps = stepAddress ? O.OTHER_DEVICE_STEPS(stepAddress).map((s) => step(s)) : noAnswerSteps();
      } else {
        unknownFirst();
        view.steps = noAnswerSteps();
      }
      break;
    case 'blocked_on_computer':
      view.first = O.BLOCKED_FIRST;
      view.paragraphs.push([O.BLOCKED_FIRST, ...lc].join(' '));
      view.steps = [step(O.BLOCKED_STEPS[0]), step(O.BLOCKED_STEPS[1], RESTART_LINK)];
      view.works = O.WITHIN_1_MINUTE;
      break;
    case 'printer_not_accepting':
      if (address) {
        view.first = o.device === 'printer' ? O.NOT_ACCEPTING_PRINTER(address) : O.NOT_ACCEPTING_DEVICE(address);
        view.paragraphs.push([view.first, ...lc].join(' '));
        view.steps = O.NOT_ACCEPTING_STEPS(stepAddress ?? '').filter((_, i) => stepAddress || i !== 3).map((s) => step(s));
      } else {
        unknownFirst();
        view.steps = noAnswerSteps();
      }
      break;
    case 'no_answer':
      if (address) {
        view.first = O.CANNOT_CONNECT(names);
        view.paragraphs.push([view.first, O.NOTHING_RESPONDS(address), ...lc].join(' '));
      } else unknownFirst();
      if (isCount(o.rejected_age_s)) view.paragraphs.push(O.REJECTED_EARLIER(when(ago(o.rejected_age_s)).at));
      view.steps = noAnswerSteps();
      break;
    default:
      unknownFirst();
      view.steps = noAnswerSteps();
  }
  if (TO_THE_COMPUTER.has(o.case)) view.computer = computerLine(printer, offsetMin);
  view.trouble = troubleLines(printer, o, { last, when, ago, address });
  if (isObject(printer.printer_connector)) listed(view, names);
  return view;
}

// A printer of a printers list (one that carries `printer_connector`, several printers): the
// printer details draw no field to change the access code or the IP address and no Unpair this
// printer; those are on the printer's screen in the configuration's Printers section. Every step
// and sentence that points below is read as pointing there, and no field opens.
function listed(view, names) {
  view.paragraphs = view.paragraphs.map((p) => O.listedText(p, names));
  view.steps = view.steps.map((s) => ({ ...s, text: O.listedText(s.text, names) }));
  if (view.works === O.REJECTED_WORKS) view.works = O.REJECTED_WORKS_LISTED(names);
  if (view.works === O.OTHER_PRINTER_WORKS) view.works = O.OTHER_PRINTER_WORKS_LISTED(names);
  view.open = null;
}

// The lines of "Troubleshooting details", in the design's order, each only when its value exists.
function troubleLines(printer, o, { last, when, ago, address }) {
  const lines = [];
  const tries = [];
  if (isCount(o.tries) && last) tries.push(O.TRIES_SINCE(last.m.t, o.tries));
  const reason = o.last_reason === 'timeout' ? O.REASON.timeout(isCount(o.last_try_took_s) && o.last_try_took_s > 0 ? o.last_try_took_s : 5)
    : typeof O.REASON[o.last_reason] === 'string' ? O.REASON[o.last_reason] : null;
  if (isCount(o.last_try_age_s) && reason) tries.push(O.LAST_TRY(when(ago(o.last_try_age_s)).at, reason));
  if (tries.length) lines.push(tries.join(' '));
  if (isObject(o.ports)) {
    const ports = [['8883', o.ports.status_port], ['990', o.ports.file_port]]
      .filter(([, said]) => O.PORT_SAID[said]).map(([port, said]) => O.PORT(port, O.PORT_SAID[said]));
    if (ports.length) lines.push(ports.join(' '));
  }
  if (o.ping === 'silent') lines.push(O.PING_SILENT);
  else if (o.ping === 'answered' && isCount(o.ping_ms)) lines.push(O.PING_ANSWERED(Math.round(o.ping_ms)));
  if (address && O.DEVICE_SAID[o.device]) lines.push(O.DEVICE_AT(address, O.DEVICE_SAID[o.device]));
  const c = isObject(o.computer) ? o.computer : null;
  const nowAddress = c ? addressText(c.address_now) : null;
  if (nowAddress) {
    lines.push(c.same_network === true && c.same_router !== false && last && last.form === 'last'
      ? O.COMPUTER_SAME(nowAddress, last.m.t) : O.COMPUTER_ONLY(nowAddress));
  }
  const s = o.search;
  if (SEARCHING.has(o.case) && isObject(s) && isCount(s.addresses) && s.addresses > 0 && isCount(s.age_s)) {
    lines.push([O.SEARCHED(s.addresses, when(ago(s.age_s)).at), s.found === false ? O.NOT_FOUND : null].filter(Boolean).join(' '));
  }
  const known = knownByLine(printer, { when, ago });
  if (known) lines.push(known);
  return lines;
}

// "How the IP address is known", from `address_source`; null when it cannot be said.
function knownByLine(printer, { when, ago }) {
  const a = printer.address_source;
  if (!isObject(a) || !addressText(printer.address)) return null;
  if (a.found_by === 'typed' || a.found_by === 'discovered') return O.KNOWN_BY[a.found_by]();
  if (!isCount(a.age_s)) return null;
  const at = when(ago(a.age_s)).at;
  if (a.found_by === 'searched') return O.KNOWN_BY.searched(at);
  if (a.found_by === 'entered' && isObject(a.by) && isText(a.by.name)) return O.KNOWN_BY.entered(a.by.name, at);
  return null;
}

// The followed printer's notice, in any state, for 24 hours after the connector followed the
// printer to a new IP address; null otherwise.
export function followedNotice(printer, { now, answeredAt = now, offsetMin } = {}) {
  const f = isObject(printer) ? printer.followed : null;
  if (!isObject(f) || !isCount(f.age_s)) return null;
  const from = addressText(f.from);
  const to = addressText(f.to);
  if (!from || !to) return null;
  const age = f.age_s + Math.max(0, (now - answeredAt) / 1000);
  if (age >= FOLLOWED_NOTICE_S) return null;
  return O.FOLLOWED(from, to, moment(answeredAt - f.age_s * 1000, { now, offsetMin }).at);
}

// The icon's sentence for a screen reader in the states offline and unreachable.
export function heardOf(printer, view) {
  return [O.HEARD_NOT_CONNECTED(printer.name), view && view.first].filter(Boolean).join(' ');
}

// The Send step's four lines (the design's "The Send step"): {what, todo, open, kept}; `kept` the
// sliced plate's moment of deletion in words, or only "You can download the file now." when the
// page does not know it.
export function sendLines(view, { expiresAt = null, now, offsetMin } = {}) {
  const kept = Number.isFinite(expiresAt) ? `${O.KEPT_UNTIL(moment(expiresAt, { now, offsetMin }).t)} ${O.DOWNLOAD_NOW}` : O.DOWNLOAD_NOW;
  return {
    what: view.first,
    todo: view.case === 'connector_offline' ? O.SEND_OFF_CONNECTOR
      : view.case === 'connector_needs_restart' ? O.SEND_OFF_RESTART : O.SEND_OFF,
    open: O.OPEN_DETAILS,
    kept,
  };
}
