// The task Add a printer, apart from its drawing (several printers' details, "The Printers
// section": the addition's fields, its id, its results). The fields (a name, and the
// values of the kind of printer chosen: ../../printer-kind.js) live in this module's memory only,
// never in the browser's storage, until the result `applied` or the tab closes.
//
// The kind of printer is chosen only where the front server says of the printer connector whether it
// can add a Prusa. A Prusa's model is chosen beside it and never for the user. While Prusa is chosen and
// the printer connector cannot add that model, or no Prusa at all, `lacks` says why in place of the
// fields, with the Onshape group's printer connectors that can; the fields come once this one can.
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
//   model()   {gone, connector, kinds, kind, prusa, keys, lacks, fields, busy, waiting, problems, message,
//             canAdd}: `kinds` whether the kind is chosen here, `prusa` the model of Prusa chosen last, or
//             null, `keys` the fields of the kind,
//             `lacks` null or {text, link, others: [{id, name}]}, `problems` a sentence for each field
//   set(key, text), typed()
//   setKind(kind)     'bambu' or 'prusa'; what was typed and the model chosen are kept
//   setPrusa(model)   a model of Prusa; anything else is none
//   setConnector(id)  another printer connector, what was typed kept
//   add()     resolves when the request is answered; the result comes later (onDone)
//   onDone(listener)  told {lines} once the printer is added
//   ended()   resolves once the last addition has its result: to null when it is added or dropped,
//             to its refusal, {what, todo}, otherwise
//   drop()    the fields go
import { sentenceOf } from '../../pairing.js';
import { retryWaitS } from '../../retry.js';
import { supported } from '../../printer-choice.js';
import { nozzlesOf } from '../../printer-type.js';
import { FIRST_PRUSA, PRUSA_MODELS, VALUE_KEYS, addsPrusa, asSent, hasRaspberryPi, lacksPrusa } from '../../printer-kind.js';
import { groupName } from '../../pairing.js';
import * as P from '../../sentences/printers-sentences.js';
import { isOnlyMe } from '../view.js';
import { additionId } from './ids.js';
import { byName, catalogPrintersOf, firstPrintsLine, nameProblem, nozzleWords, printerNamesTaken, twoConnectorLines, unsupportedLine } from './printers-model.js';

export const ADDITION_RESEND_FOR_S = 600;
export const FIELDS = ['name', 'serial', 'address', 'access_code', 'username', 'password'];
export const SERIAL_RE = /^[A-Za-z0-9]{8,32}$/;
const PATH = '/api/printer/printers';
const FIELD_CODES = {
  'delivery.printer_name_taken': 'name', 'delivery.name_invalid': 'name', 'delivery.serial_invalid': 'serial',
  'delivery.address_invalid': 'address', 'delivery.access_code_invalid': 'access_code',
  'delivery.username_invalid': 'username', 'delivery.password_invalid': 'password',
};
const RESULT_LINES = {
  bambu: {
    rejected: P.ADD_REJECTED, address_silent: P.ADD_ADDRESS_SILENT,
    address_other_serial: P.ADD_OTHER_SERIAL, not_accepting: P.ADD_NOT_ACCEPTING,
  },
  prusa: {
    rejected: P.ADD_PRUSA_REJECTED, address_silent: P.ADD_PRUSA_SILENT, not_prusalink: P.ADD_NOT_PRUSALINK,
    other_model: P.ADD_OTHER_MODEL, printer_not_told: P.ADD_PRINTER_NOT_TOLD, prusalink_too_old: P.ADD_PRUSALINK_TOO_OLD,
  },
};
// (a Prusa with its own PrusaLink)
const BUILT_IN_LINES = { rejected: P.ADD_BUILT_IN_REJECTED, address_silent: P.ADD_BUILT_IN_SILENT, printer_not_told: P.ADD_BUILT_IN_NOT_TOLD };
const linesOf = ({ kind, model }, result) => (kind === 'prusa' && !hasRaspberryPi(model) && BUILT_IN_LINES[result]) || RESULT_LINES[kind][result];
const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const isText = (v) => typeof v === 'string' && v !== '';

export function createAddPrinterTask({ api, store, clock, connectorId: openedOn, printersList = null, fill, random = Math.random }) {
  const listeners = new Set();
  const doneListeners = new Set();
  const tell = () => { for (const listener of [...listeners]) listener(); };
  const listNow = () => store.get().printers;
  let connectorId = openedOn;
  let kind = 'bambu';
  let prusa = null;              // the model of Prusa chosen last
  const connectorNow = () => (listNow()?.connectors ?? []).find((c) => c.id === connectorId) ?? null;

  const fields = Object.fromEntries(FIELDS.map((k) => [k, '']));
  const fieldRefusals = Object.fromEntries(FIELDS.map((k) => [k, null]));
  let busy = false;              // the request under way
  let addition = null;           // {id, printer, kind, name, values, pressedAt, missing, resends, nextAt}
  let message = null;            // {lines: [..], kind}
  let ended = Promise.resolve(null);
  let end = () => {};            // resolves `ended`
  let gone = !connectorNow();

  const trimmed = (key) => asSent(key, fields[key]);
  const keysNow = () => ['name', ...VALUE_KEYS[kind]];
  // While no model is chosen: nothing of a printer connector that can add some Prusa, and of the others
  // only those that can add every one, so that "can add it" is true whatever is chosen next.
  function lacks() {
    const connector = connectorNow();
    if (kind !== 'prusa' || !connector) return null;
    const adds = (c) => (model) => addsPrusa(c, model) === 'yes';
    const models = prusa ? [prusa] : PRUSA_MODELS;
    if (models.some(adds(connector))) return null;
    const word = addsPrusa(connector, models[0]) ?? 'not_known';
    const others = (listNow()?.connectors ?? []).filter((c) => c.id !== connectorId && models.every(adds(c))).sort(byName);
    return { ...lacksPrusa(P.CANNOT_ADD_PRUSA, connector, word, prusa), others: others.map((c) => ({ id: c.id, name: c.name })) };
  }
  function problems() {
    const name = fieldRefusals.name && fieldRefusals.name.value === trimmed('name') ? fieldRefusals.name.text
      : (trimmed('name') ? nameProblem(fields.name, printerNamesTaken(listNow()), P.PRINTER_NAME_TAKEN) : null);
    const out = { name };
    for (const key of VALUE_KEYS[kind]) {
      out[key] = fieldRefusals[key] && fieldRefusals[key].value === trimmed(key) ? fieldRefusals[key].text : null;
      if (key === 'serial' && !out.serial && trimmed('serial') && !SERIAL_RE.test(trimmed('serial'))) out.serial = P.SERIAL_RULE;
    }
    return out;
  }
  const canAdd = () => !gone && !busy && !addition && (kind === 'bambu' || prusa !== null) && !lacks() && keysNow().every((k) => trimmed(k))
    && Object.values(problems()).every((p) => !p);

  // (a Bambu Lab printer's addition names no kind, and the first Prusa's no model, as a front server of
  // before knows them)
  const body = () => ({
    connector: connectorId, name: addition.name, ...(addition.kind === 'bambu' ? {} : { kind: addition.kind }),
    ...(addition.kind === 'prusa' && addition.model !== FIRST_PRUSA ? { model: addition.model } : {}),
    values: { ...addition.values }, addition: addition.id,
  });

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
    const values = Object.fromEntries(VALUE_KEYS[kind].map((k) => [k, trimmed(k)]));
    addition = { id: additionId(fill), printer: null, kind, model: prusa, name: trimmed('name'), values, pressedAt: clock.now(), missing: 0, resends: 0, nextAt: 0 };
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
      lines.push(notSupported ? P.ADDED_NOT_SUPPORTED(done.name, notSupported) : P.PRINTER_ADDED(done.name, isOnlyMe(store.get()) ? null : groupName(store.get())));
      if (printer) {
        const first = firstPrintsLine(printer);
        if (first) lines.push(first);
        if (isText(printer.stated_model)) lines.push(P.STATED_MODEL(printer.stated_model));
        // (a printer type with one nozzle has no other to add; a Prusa's report has no flow)
        if (done.kind === 'prusa' && nozzlesOf(catalogPrintersOf(store.get()), printer.model).some((n) => n.flow === 'high_flow')) {
          lines.push(P.FLOW_NOT_TOLD(done.name));
        } else if (supported(printer, catalogPrintersOf(store.get())) && nozzlesOf(catalogPrintersOf(store.get()), printer.model).length > 1
          && isObject(printer.nozzle) && Number.isFinite(printer.nozzle.diameter_mm)) {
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
    } else if (linesOf(done, result)) {
      message = { kind: 'error', lines: [...linesOf(done, result)] };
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
        gone: gone || !connector, connector, kinds: addsPrusa(connector) !== null || kind === 'prusa', kind, prusa, keys: keysNow(), lacks: lacks(), fields: { ...fields }, busy, waiting: Boolean(addition),
        problems: problems(), message, canAdd: canAdd(),
      };
    },
    set(key, text) { if (FIELDS.includes(key)) { fields[key] = String(text ?? ''); tell(); } },
    setKind(next) {
      if (addition || busy || !Object.hasOwn(VALUE_KEYS, next)) return;
      kind = next;
      message = null;
      tell();
    },
    setPrusa(next) {
      if (addition || busy) return;
      prusa = PRUSA_MODELS.includes(next) ? next : null;
      message = null;
      tell();
    },
    setConnector(id) { if (!addition && !busy) { connectorId = id; message = null; tell(); } },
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
