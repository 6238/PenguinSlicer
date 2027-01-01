// Changing the access code or the IP address from the page (wizard/README-details.md, "Changing
// the access code or the IP address"; contracts/wizard-front-server.md, "A printer that cannot
// be connected to", POST /api/printer/connection-change and "What the tab does"), apart
// from its drawing (panel/printer-icon.js): Save's request and each of its answers, the tab's
// memory of the change it sent, and the line under each field.
//
// The tab keeps the value it sent and the change's id in this module's memory only, never in the
// browser's storage, until the change's first result or CONNECTION_CHANGE_KEEP_S after the user
// pressed Save, whichever is first; then it forgets the value. Meanwhile:
// - two answers of GET /api/printer in a row without a `connection_change` (a front server of
//   before, or a relay that restarted in a deploy): the change is sent again, once, unasked, with
//   its id and the seconds since Save, and the value forgotten;
// - an answer, or the 202 to a change sent again, holding another change: another user's change
//   replaced this one; the value is forgotten at once and nothing is sent.
// An IP address is not a secret: the one the user entered is kept for the line under its field,
// which names it ("PenguinSlicer could not find a printer at 192.168.1.57."). The access code is
// never put in a line, a report or a field after its answer.
import { CONNECTION_CHANGE_KEEP_S, PAIRING_RATE_LIMIT_FALLBACK_S } from './page-constants.js';
import { RESTART_LINK, addressText, moment } from './outage-model.js';
import * as U from './outage-prusa-sentences.js';
import * as O from './outage-sentences.js';
import { kindOf } from './printer-kind.js';

const PATH = '/api/printer/connection-change';
export const KEYS = ['access_code', 'address'];
// Every value a change may hold, a Prusa's among them (its fields are on the printer's screen in the
// Printers section only: config/printers/printer-form.js).
const VALUES = [...KEYS, 'username', 'password'];
// A result after which the connector will not try the value again by itself.
const FINAL = new Set(['applied', 'rejected', 'address_silent', 'address_other_serial', 'not_prusalink', 'not_this_printer']);
const ENDED = new Set(['done', 'not_collected', 'forgotten', 'too_old']);
// The route's refusals whose sentences fit a change sent again unasked.
const RESEND_REFUSALS = new Set(['delivery.rate_limited', 'delivery.printer_unknown', 'delivery.connection_change_unavailable']);

const VALUE_WORDS = { ...O.VALUE_WORDS, ...U.PRUSA_VALUE_WORDS };

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const changeOf = (printer) => (isObject(printer) && isObject(printer.connection_change) && typeof printer.connection_change.id === 'string' ? printer.connection_change : null);
// The values a change holds, by the keys of its results.
const keysOf = (change) => (isObject(change.results) ? VALUES.filter((k) => k in change.results) : []);

// Whether a change has left `sending` and `collected` for good: what the quicker asking waits for.
export const changeSettled = (id) => (printer) => {
  const change = changeOf(printer);
  if (!change || change.id !== id) return true;
  if (ENDED.has(change.state)) return true;
  return keysOf(change).length > 0 && keysOf(change).every((k) => FINAL.has(change.results[k]) || change.results[k] === 'pending');
};

// lineOf(key, {printer, mine, refusal, now, offsetMin}): the line under the field of `key`:
// {text, link, error}, or null. `mine` is this tab's change ({id, key, address, replacedBy});
// `refusal` the error report of this tab's last Save of `key`.
export function lineOf(key, { printer, mine = null, refusal = null, now, offsetMin }) {
  if (refusal) {
    const text = [refusal.message, refusal.remedy].filter(Boolean).join(' ');
    return { text, link: refusal.code === 'delivery.connection_change_unavailable' ? RESTART_LINK : null, error: true };
  }
  const change = changeOf(printer);
  if (!change) return null;
  const at = (iso) => (Number.isFinite(Date.parse(iso)) ? moment(Date.parse(iso), { now, offsetMin }).at : null);
  const byName = isObject(change.by) && typeof change.by.name === 'string' ? change.by.name : null;
  // another user's change that replaced this tab's before it was sent, until its first result
  if (mine && mine.key === key && mine.replacedBy === change.id && !keysOf(change).some((k) => FINAL.has(change.results[k]))) {
    const noun = VALUE_WORDS[keysOf(change)[0] ?? key];
    return byName && at(change.asked_at) ? { text: O.AFTER_YOURS(byName, noun, at(change.asked_at)), link: null, error: false } : null;
  }
  if (!keysOf(change).includes(key)) return null;
  const yours = mine && mine.id === change.id;
  const you = yours || (isObject(change.by) && change.by.you === true);
  // the IP address this tab entered, when this is its change; never known of another's
  const entered = yours && key === 'address' ? mine.address : null;
  const said = stateLine(key, change, printer, entered, you);
  if (!said) return null;
  if (you || !byName || !at(change.asked_at)) return { ...said, error: false };
  return { text: `${O.ENTERED_BY(byName, VALUE_WORDS[key], at(change.asked_at))} ${said.text}`, link: said.link, error: false };
}

// The line of a change's state and its result for one value, the design's tables; a sentence that
// needs a value that is not known (the IP address another tab entered) left out.
function stateLine(key, change, printer, entered, you) {
  const result = change.results[key];
  const noun = VALUE_WORDS[key];
  const names = O.namesOf(printer);
  const using = addressText(printer.address);
  const line = (...parts) => {
    const text = parts.filter(Boolean).join(' ');
    return text ? { text, link: null } : null;
  };
  const enteredText = addressText(entered);
  if (key === 'access_code') {
    if (result === 'applied') return line(O.ACCEPTED(names));
    if (result === 'rejected') return line(you ? O.REJECTED_THAT(names) : O.THE_PRINTER_REJECTED_IT);
    if (result === 'pending') return line(O.PENDING(names));
  } else if (key !== 'address') {
    if (result === 'applied') return line(U.PRUSA_ACCEPTED(names.printer, noun));
    if (result === 'rejected') return line(you ? U.PRUSA_REJECTED : U.PRUSALINK_REJECTED_IT);
    if (result === 'pending') return line(U.PRUSA_PENDING(names.printer, noun));
  } else {
    if (result === 'applied') return using ? line(O.CONNECTED_AT(using, names)) : null;
    if (result === 'address_silent') {
      return enteredText ? line(O.NOT_FOUND_AT(enteredText), using && O.STILL_USING(using), O.READ_IP_AGAIN)
        : line(using && O.PENGUINSLICER_STILL_USING(using), O.READ_IP_AGAIN);
    }
    if (result === 'pending' && kindOf(printer) === 'prusa') return line(U.PRUSA_PENDING(names.printer, noun));
    if (result === 'rejected' && kindOf(printer) === 'prusa') return line(you ? U.PRUSA_REJECTED : U.PRUSALINK_REJECTED_IT);
    if (result === 'not_prusalink') {
      return line(enteredText && U.NOT_PRUSALINK_AT(enteredText), using && (enteredText ? O.STILL_USING(using) : O.PENGUINSLICER_STILL_USING(using)), O.READ_IP_AGAIN);
    }
    if (result === 'address_other_serial') {
      const other = typeof change.other_serial_end === 'string' && change.other_serial_end ? change.other_serial_end : null;
      const end = typeof printer.serial_end === 'string' && printer.serial_end ? printer.serial_end : null;
      return line(enteredText && other && O.OTHER_SERIAL_AT(enteredText, other), using && O.PENGUINSLICER_STILL_USING(using), end ? O.READ_IP_OF(end) : O.READ_IP_AGAIN);
    }
  }
  if (result === 'not_this_printer') return line(O.DID_NOT_TRY);
  switch (change.state) {
    case 'sending': return line(printer.state === 'offline' ? O.CONNECTOR_OFFLINE_KEEPS_TRYING(noun, names) : O.SENDING(noun, names));
    case 'collected': return line(O.SENDING(noun, names));
    case 'not_collected': return line(O.STAYED_OFFLINE(noun, names));
    // the design's line names the access code; for an IP address the change was not tried either
    case 'forgotten':
      if (kindOf(printer) === 'prusa') return line(U.PRUSA_RESTARTED_FIRST(names.connector, noun));
      return line(key === 'access_code' ? O.RESTARTED_FIRST(names) : O.DID_NOT_TRY);
    case 'too_old': return { text: O.TOO_OLD(names), link: RESTART_LINK };
    default: return null;
  }
}

// createConnectionChange({api, clock, store, printerStatus, offsetMin}):
//   model()          {offered, fields: {access_code: {line, busy, off}, address: {…}}}: whether the
//                    printer details offer the two fields (a paired printer with an `id`), and for
//                    each the line under it, a Save under way, and Save off for a rate limit's wait
//   save(key, text)  resolves to {ok}: true once the change is accepted (the field is then
//                    emptied), false with the field keeping what was typed
//   subscribe(listener)
export function createConnectionChange({ api, clock, store, printerStatus, offsetMin }) {
  const listeners = new Set();
  let mine = null;              // {id, key, value, address, savedAt, printer, missing, resent, replacedBy}
  let busy = null;              // the key whose Save waits for its answer
  const refusals = { access_code: null, address: null };
  let offUntil = null;
  let offTimer = null;
  let keepTimer = null;

  const tell = () => { for (const listener of [...listeners]) listener(); };
  const printerNow = () => {
    const status = store.get().printerStatus;
    return status && status.printer ? status.printer : null;
  };
  // The value goes; the id, the key and an entered IP address stay for the line under the field.
  function forget() {
    if (mine) mine.value = null;
    if (keepTimer !== null) { clock.cancel(keepTimer); keepTimer = null; }
  }

  async function post(key, value, { again = false } = {}) {
    const printer = printerNow();
    const json = { printer: mine && again ? mine.printer : printer.id, values: { [key]: value } };
    if (again) {
      json.id = mine.id;
      json.entered_age_s = Math.min(CONNECTION_CHANGE_KEEP_S, Math.max(0, Math.floor((clock.now() - mine.savedAt) / 1000)));
    }
    return api.post(PATH, { json, group: printer.configuration });
  }

  // The printer of a 202: shown at once, and asked about every second while the change is on its way.
  function accepted(printer) {
    printerStatus.show(printer);
    const change = changeOf(printer);
    if (change) printerStatus.quickly(changeSettled(change.id));
  }

  async function save(key, text) {
    const printer = printerNow();
    const value = typeof text === 'string' ? text.trim() : '';
    if (!KEYS.includes(key) || !value || busy || !printer || typeof printer.id !== 'string') return { ok: false };
    if (offUntil !== null && clock.now() < offUntil) return { ok: false };
    busy = key;
    refusals[key] = null;
    forget();
    mine = null;
    tell();
    let answer;
    try {
      answer = await post(key, value);
    } finally {
      busy = null;
    }
    if (answer.ok) {
      const body = answer.body && isObject(answer.body.printer) ? answer.body.printer : null;
      const change = changeOf(body);
      if (change) {
        mine = {
          id: change.id, key, value, address: key === 'address' ? value : null, savedAt: clock.now(),
          printer: printer.id, missing: 0, resent: false, replacedBy: null,
        };
        keepTimer = clock.after(CONNECTION_CHANGE_KEEP_S * 1000, () => { keepTimer = null; forget(); tell(); });
        accepted(body);
      }
      tell();
      return { ok: true };
    }
    if (answer.report) refused(key, answer.report, answer.retryAfterS);
    tell();
    return { ok: false };
  }

  // A refusal of a change of `key`: its two sentences under the field.
  function refused(key, report, retryAfterS) {
    refusals[key] = report;
    if (report.code === 'delivery.rate_limited') {
      const s = retryAfterS > 0 ? retryAfterS : PAIRING_RATE_LIMIT_FALLBACK_S;
      offUntil = clock.now() + s * 1000;
      if (offTimer !== null) clock.cancel(offTimer);
      offTimer = clock.after(s * 1000, () => { offTimer = null; offUntil = null; refusals[key] = null; tell(); });
    }
    // the printer was unpaired, or paired again, in another tab: the details show the group as it is
    if (report.code === 'delivery.printer_unknown') printerStatus.refresh();
  }

  // Each answer of GET /api/printer, read against this tab's change while it holds its value.
  async function answered(printer) {
    if (!mine) return;
    if (!printer || printer.id !== mine.printer) { forget(); mine = null; tell(); return; }
    if (mine.value === null) { tell(); return; }
    const change = changeOf(printer);
    if (change && change.id !== mine.id) {
      // another user's change replaced this one before it was sent
      forget();
      mine.replacedBy = change.id;
      tell();
      return;
    }
    if (change) {
      mine.missing = 0;
      const result = isObject(change.results) ? change.results[mine.key] : null;
      if (result || ENDED.has(change.state)) forget();
      tell();
      return;
    }
    mine.missing += 1;
    if (mine.missing < 2 || mine.resent) return;
    // the relay lost the change (a deploy): sent again, once, then the value forgotten
    mine.resent = true;
    const { key, value } = mine;
    const answer = await post(key, value, { again: true });
    forget();
    if (answer.ok && answer.body && isObject(answer.body.printer)) {
      const change2 = changeOf(answer.body.printer);
      if (mine && change2 && change2.id !== mine.id) mine.replacedBy = change2.id;
      accepted(answer.body.printer);
    } else if (!answer.ok) {
      // refused or failed: the route's own refusal says why; any other answer (a front server
      // without the route, no answer at all) leaves a change the printer connector never had
      const report = answer.report && RESEND_REFUSALS.has(answer.report.code) ? answer.report : { code: null, message: O.DID_NOT_TRY };
      refused(key, report, answer.retryAfterS);
    }
    tell();
  }

  store.subscribe((state, before) => {
    if (before && state.printerStatus === before.printerStatus && state.group === before.group) return;
    if (before && state.group !== before.group) {
      forget();
      mine = null;
      refusals.access_code = null;
      refusals.address = null;
      tell();
      return;
    }
    answered(state.printerStatus ? state.printerStatus.printer : null);
    tell();
  });

  return {
    model() {
      const printer = printerNow();
      const offered = Boolean(printer && printer.state !== 'no_printer' && typeof printer.id === 'string' && printer.id);
      const now = clock.now();
      const off = offUntil !== null && now < offUntil;
      const fields = {};
      for (const key of KEYS) {
        fields[key] = {
          line: offered ? lineOf(key, { printer, mine, refusal: refusals[key], now, offsetMin }) : null,
          busy: busy === key,
          off,
        };
      }
      return { offered, fields };
    },
    save,
    // Whether this tab holds a value it entered, for the tests of the tab's memory: never the value.
    holdsValue: () => Boolean(mine && mine.value !== null),
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
  };
}
