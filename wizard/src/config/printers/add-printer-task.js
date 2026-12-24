// The task Add a printer, apart from its drawing (several printers' details, "The Printers
// section": the addition's fields, its id, its results). The four fields (name, serial number, IP
// address, access code) live in this module's memory only, never in the browser's storage, until
// the result `applied` or the tab closes.
//
// At the press the page makes the addition id and sends it with the first request and every
// repeat, so a lost answer, a lost request or a repeat reaches the same addition. A result other
// than `applied` ends the addition but keeps the fields: Add printer again makes a new addition id
// and sends the same values. While an addition has no result, the tab sends it again (same id,
// same values) when two printers lists in a row lack it, by the one retry policy's waits, until
// ADDITION_RESEND_FOR_S after the press; a first answer that did not arrive is sent again by the
// module that makes every request. The result reaches the page in the printers list's `additions`.
//
// createAddPrinterTask({api, store, clock, connectorId, printersList, fill, random}):
//   model()   {gone, connector, fields, busy, waiting, problems: {name, serial}, message, canAdd}
//   set(key, text), typed()
//   add()     resolves when the request is answered; the result comes later (onDone)
//   onDone(listener)  told {lines} once the printer is added
//   ended()   resolves once the last addition has its result: to null when it is added or dropped,
//             to its refusal, {what, todo}, otherwise
//   drop()    the fields go
import { sentenceOf } from '../../pairing.js';
import { retryWaitS } from '../../retry.js';
import { supported } from '../../printer-choice.js';
import { groupName } from '../../pairing.js';
import * as P from '../../sentences/printers-sentences.js';
import { additionId } from './ids.js';
import { catalogPrintersOf, firstPrintsLine, nameProblem, nozzleWords, printerNamesTaken, twoConnectorLines, unsupportedLine } from './printers-model.js';

export const ADDITION_RESEND_FOR_S = 600;
export const FIELDS = ['name', 'serial', 'address', 'access_code'];
export const SERIAL_RE = /^[A-Za-z0-9]{8,32}$/;
const PATH = '/api/printer/printers';
const FIELD_CODES = {
  'delivery.printer_name_taken': 'name', 'delivery.name_invalid': 'name', 'delivery.serial_invalid': 'serial',
  'delivery.address_invalid': 'address', 'delivery.access_code_invalid': 'access_code',
};
const RESULT_LINES = {
  rejected: P.ADD_REJECTED, address_silent: P.ADD_ADDRESS_SILENT,
  address_other_serial: P.ADD_OTHER_SERIAL, not_accepting: P.ADD_NOT_ACCEPTING,
};
const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

export function createAddPrinterTask({ api, store, clock, connectorId, printersList = null, fill, random = Math.random }) {
  const listeners = new Set();
  const doneListeners = new Set();
  const tell = () => { for (const listener of [...listeners]) listener(); };
  const listNow = () => store.get().printers;
  const connectorNow = () => (listNow()?.connectors ?? []).find((c) => c.id === connectorId) ?? null;

  const fields = { name: '', serial: '', address: '', access_code: '' };
  const fieldRefusals = { name: null, serial: null, address: null, access_code: null };
  let busy = false;              // the request under way
  let addition = null;           // {id, printer, name, values, pressedAt, missing, resends, nextAt}
  let message = null;            // {lines: [..], kind}
  let ended = Promise.resolve(null);
  let end = () => {};            // resolves `ended`
  let gone = !connectorNow();

  const trimmed = (key) => fields[key].trim();
  function problems() {
    const name = fieldRefusals.name && fieldRefusals.name.value === trimmed('name') ? fieldRefusals.name.text
      : (trimmed('name') ? nameProblem(fields.name, printerNamesTaken(listNow()), P.PRINTER_NAME_TAKEN) : null);
    const serial = fieldRefusals.serial && fieldRefusals.serial.value === trimmed('serial') ? fieldRefusals.serial.text
      : (trimmed('serial') && !SERIAL_RE.test(trimmed('serial')) ? P.SERIAL_RULE : null);
    const out = { name, serial };
    for (const key of ['address', 'access_code']) out[key] = fieldRefusals[key] && fieldRefusals[key].value === trimmed(key) ? fieldRefusals[key].text : null;
    return out;
  }
  const canAdd = () => !gone && !busy && !addition && FIELDS.every((k) => trimmed(k))
    && Object.values(problems()).every((p) => !p);

  const body = () => ({ connector: connectorId, name: addition.name, values: { ...addition.values }, addition: addition.id });

  async function send() {
    busy = true;
    tell();
    try {
      return await api.post(PATH, { json: body() });
    } finally {
      busy = false;
    }
  }

  async function add() {
    if (!canAdd()) return;
    const values = { serial: trimmed('serial'), address: trimmed('address'), access_code: trimmed('access_code') };
    addition = { id: additionId(fill), printer: null, name: trimmed('name'), values, pressedAt: clock.now(), missing: 0, resends: 0, nextAt: 0 };
    message = null;
    ended = new Promise((resolve) => { end = resolve; });
    for (const key of FIELDS) fieldRefusals[key] = null;
    const answer = await send();
    if (!addition) { tell(); return; }
    if (answer.ok && isObject(answer.body)) {
      addition.printer = typeof answer.body.printer === 'string' ? answer.body.printer : null;
      if (typeof answer.body.result === 'string') finish(answer.body.result, null);
    } else if (!answer.ok && answer.report) {
      refused(answer.report);
    }
    if (printersList) printersList.refresh();
    tell();
  }

  function refused(report) {
    const key = FIELD_CODES[report.code];
    if (key) fieldRefusals[key] = { text: sentenceOf(report), value: addition.values[key] ?? addition.name };
    else message = { kind: 'error', lines: [report.message, report.remedy].filter(Boolean) };
    addition = null;
    end({ what: report.message, todo: report.remedy });
  }

  function finish(result, record) {
    const done = addition;
    addition = null;
    const connector = connectorNow()?.name ?? '';
    if (result === 'applied') {
      const list = listNow();
      const printer = (list?.printers ?? []).find((p) => p.id === done.printer) ?? null;
      const lines = [];
      const notSupported = printer ? unsupportedLine(printer, catalogPrintersOf(store.get())) : null;
      lines.push(notSupported ? P.ADDED_NOT_SUPPORTED(done.name, notSupported) : P.PRINTER_ADDED(done.name, groupName(store.get())));
      if (printer) {
        const first = firstPrintsLine(printer);
        if (first) lines.push(first);
        if (supported(printer, catalogPrintersOf(store.get())) && isObject(printer.nozzle) && Number.isFinite(printer.nozzle.diameter_mm)) {
          lines.push(P.REPORTS_NOZZLE(nozzleWords(printer.nozzle)));
        }
        lines.push(...twoConnectorLines(printer, list.printers));
      }
      for (const key of FIELDS) fields[key] = '';
      for (const listener of [...doneListeners]) listener({ lines, printer: done.printer });
      end(null);
      return;
    }
    if (result === 'already_added') {
      const existing = (listNow()?.printers ?? []).find((p) => record && p.id === record.existing);
      message = { kind: 'error', lines: [existing ? P.ADD_ALREADY_ADDED(connector, existing.name) : P.ADD_ALREADY_ADDED_UNNAMED(connector)] };
    } else if (result === 'not_added') {
      message = { kind: 'error', lines: [P.ADD_NOT_ADDED(connector, done.name), P.ADD_PRESS_AGAIN] };
    } else if (result === 'removed') {
      const removal = (listNow()?.removed ?? []).find((r) => r.printer === done.printer);
      const who = removal && isObject(removal.by) && typeof removal.by.name === 'string' ? removal.by.name : null;
      message = { kind: 'error', lines: who ? [P.ADD_REMOVED(who, done.name), P.ADD_IT_AGAIN] : [P.ADD_IT_AGAIN] };
    } else if (RESULT_LINES[result]) {
      message = { kind: 'error', lines: [...RESULT_LINES[result]] };
    } else {
      message = null;
    }
    end(message ? { what: message.lines[0], todo: message.lines[1] ?? null } : null);
  }

  // Each new printers list, read for this tab's addition.
  async function heard(list) {
    if (!addition || busy) return;
    const record = (list.additions ?? []).find((a) => a.id === addition.id) ?? null;
    if (record) {
      addition.missing = 0;
      if (!addition.printer && typeof record.printer === 'string') addition.printer = record.printer;
      if (typeof record.result === 'string') { finish(record.result, record); tell(); }
      return;
    }
    if (addition.printer && (list.printers ?? []).some((p) => p.id === addition.printer)) {
      finish('applied', null);
      tell();
      return;
    }
    addition.missing += 1;
    const now = clock.now();
    if (addition.missing < 2 || now - addition.pressedAt >= ADDITION_RESEND_FOR_S * 1000 || now < addition.nextAt) return;
    addition.missing = 0;
    addition.nextAt = now + retryWaitS(addition.resends, random) * 1000;
    addition.resends += 1;
    const answer = await send();
    if (!addition) return;
    if (!answer.ok && answer.report) refused(answer.report);
    else if (answer.ok && isObject(answer.body) && typeof answer.body.result === 'string') finish(answer.body.result, null);
    tell();
  }

  const unsubscribe = store.subscribe((state, before) => {
    if (before && state.group !== before.group) { drop(); gone = true; tell(); return; }
    if (before && state.printers === before.printers) return;
    if (!connectorNow()) gone = true;
    if (state.printers) heard(state.printers);
    tell();
  });

  function drop() {
    for (const key of FIELDS) fields[key] = '';
    addition = null;
    end(null);
  }

  return {
    model() {
      const connector = connectorNow();
      return {
        gone: gone || !connector, connector, fields: { ...fields }, busy, waiting: Boolean(addition),
        problems: problems(), message, canAdd: canAdd(),
      };
    },
    set(key, text) { if (FIELDS.includes(key)) { fields[key] = String(text ?? ''); tell(); } },
    typed: () => FIELDS.some((k) => trimmed(k)),
    add,
    ended: () => ended,
    onDone(listener) { doneListeners.add(listener); return () => doneListeners.delete(listener); },
    drop() { drop(); tell(); },
    close() { drop(); unsubscribe(); },
    // Whether the task holds any typed value, for the tests of its memory.
    holdsValues: () => FIELDS.some((k) => fields[k]) || Boolean(addition),
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
  };
}
