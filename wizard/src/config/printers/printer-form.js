// A printer's screen, apart from its drawing (several printers' details, "The Printers section": a
// printer's form, the list of nozzles, the three values fetched for a printer's screen, the second
// part's sentences). One form: the name, the access code and IP address changed in their own
// fields, and the nozzles, all saved by one Save: one PATCH /api/printer/printers/<id> with only
// what changed, carrying the press's save identifier, then, when one was typed, one connection
// change (POST /api/printer/connection-change) under the same press.
//
// The printer's values (the whole serial number, the IP address and the access code, or a Prusa's IP
// address, username and password) are fetched
// once each time the screen opens, with GET /api/printer/printers/<id>/values, never again after
// its own Save, and never retried but by Try again. They live in this module's memory only, never
// in the browser's storage, a report or a line, and go when the screen closes (drop()) or the
// Onshape group changes. A typed access code or IP address stays here only until the change's
// first result, or CONNECTION_CHANGE_KEEP_S after Save.
//
// createPrinterForm({api, store, clock, printerId, printersList, offsetMin, fill}):
//   model()        everything the screen draws (below)
//   setName(text), openField(key), closeField(key), type(key, text)
//   addNozzle(), setNozzle(i, {diameter_mm, flow}), removeNozzle(i)
//   dirty(), valid()
//   save()         resolves to {ok, lines, gone, report}: lines the history's lines of what was
//                  written, report a refusal's
//   changeEnded()  resolves once the last connection change has its first result or is forgotten: to
//                  its refusal, {what, todo}, when a field took back what was typed, else to null
//   revert()
//   tryAgain()     the three values asked again
//   remove()       resolves to {ok, report}
//   drop()         the screen closed: the values and anything typed go
//   subscribe(listener)
import { lineOf } from '../../connection-change.js';
import { DID_NOT_TRY } from '../../outage-sentences.js';
import { CONNECTION_CHANGE_KEEP_S } from '../../page-constants.js';
import { sentenceOf } from '../../pairing.js';
import * as P from '../../sentences/printers-sentences.js';
import { saveId } from './ids.js';
import {
  NOZZLES_MAX, catalogPrintersOf, fittedOf, firstPrintsLine, flowsFor, isConnected, nameProblem, nozzleWords,
  printerNamesTaken, printerTitleLine, sameNozzle, sizesFor, twoConnectorLines, unsupportedLine,
} from './printers-model.js';
import { supported } from '../../printer-choice.js';
import { VALUE_KEYS, addsPrusa, asSent, kindOf, lacksPrusa } from '../../printer-kind.js';
import { nozzlesOf } from '../../printer-type.js';

// The values that can be changed, in the order of their fields, and those the fetch answers.
export const KEYS = { bambu: ['access_code', 'address'], prusa: VALUE_KEYS.prusa };
// The fetch's one attempt waits past the relay's own wait for the printer connector's answer
// (RelaySettings.values_wait_s, 15 s), so that its 504 arrives rather than the page's timeout.
export const VALUES_ATTEMPT_S = 30;
const CHANGE_PATH = '/api/printer/connection-change';
const GONE_CODES = new Set(['delivery.printer_unknown', 'delivery.printer_was_removed']);
const NAME_CODES = new Set(['delivery.printer_name_taken', 'delivery.name_invalid']);
// A change's result or state after which the field keeps what was typed (the table's "Stays
// dirty"); `applied` and `pending` leave it clean.
const STAYS_DIRTY_RESULTS = new Set(['rejected', 'address_silent', 'address_other_serial', 'not_prusalink', 'not_this_printer']);
const STAYS_DIRTY_STATES = new Set(['not_collected', 'forgotten', 'too_old']);

// The refusals of the fetch that are states of the printer connector.
const WHY_NO_VALUES = {
  'delivery.connector_offline': 'not_connected', 'delivery.connector_needs_restart': 'needs_restart', 'delivery.connector_lacks_kind': 'lacks_kind',
};

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const plainNozzle = (n) => ({ diameter_mm: n.diameter_mm, flow: n.flow });
const valuesPath = (id) => `/api/printer/printers/${id}/values`;
const NO_VALUES = { serial: null, address: null, access_code: null, username: null, password: null };

export function createPrinterForm({ api, store, clock, printerId, printersList = null, offsetMin, fill }) {
  const listeners = new Set();
  const tell = () => { for (const listener of [...listeners]) listener(); };
  const listNow = () => store.get().printers;
  const recordNow = () => (listNow()?.printers ?? []).find((p) => p.id === printerId) ?? null;
  const connectorOf = (record) => (listNow()?.connectors ?? []).find((c) => record && c.id === record.printer_connector?.id) ?? null;

  const kind = kindOf(recordNow());
  const keys = KEYS[kind];
  const nothingTyped = () => Object.fromEntries(keys.map((k) => [k, null]));
  let base = null;                 // {name, nozzles} as last written or read
  let draft = null;                // {name, nozzles: [{diameter_mm, flow, was}], and each of `keys`}
  let gone = false;
  let busy = false;
  let formError = null;            // a refusal of the PATCH that names no field
  let nameRefusal = null;          // a refusal of the PATCH about the name: {text, name}
  let values = { ...NO_VALUES, state: 'asking' };
  let fetchSeq = 0;
  // this tab's connection change: {id, key, keys, address, savedAt, missing, resent}; the values
  // typed and sent, kept until the first result (`pending`), and each field's refusal
  let mine = null;
  let pending = {};
  let keepTimer = null;
  let changeEnded = Promise.resolve(null);
  let endChange = () => {};      // resolves `changeEnded`
  const refusals = nothingTyped();
  let group = store.get().group;

  function rebase(record) {
    base = { name: record.name, nozzles: (record.nozzles ?? []).map(plainNozzle) };
    draft = {
      name: record.name,
      nozzles: base.nozzles.map((n) => ({ ...n, was: true })),
      ...Object.fromEntries(keys.map((k) => [k, draft ? draft[k] : null])),
    };
  }

  const nameDirty = () => draft.name.trim() !== base.name;
  const nozzlesDirty = () => draft.nozzles.length !== base.nozzles.length
    || draft.nozzles.some((n, i) => !sameNozzle(n, base.nozzles[i]));
  const typed = (key) => draft[key] !== null && asSent(key, draft[key]) !== '';
  const dirty = () => Boolean(draft) && !gone && (nameDirty() || nozzlesDirty() || keys.some(typed));

  function nameText() {
    if (!draft) return null;
    if (nameRefusal && nameRefusal.name === draft.name.trim()) return nameRefusal.text;
    if (!nameDirty()) return null;
    return nameProblem(draft.name, printerNamesTaken(listNow(), printerId), P.PRINTER_NAME_TAKEN);
  }

  // A new row that repeats a nozzle the list holds above it.
  function rowProblem(i) {
    const row = draft.nozzles[i];
    if (row.was) return null;
    const taken = draft.nozzles.some((other, j) => j !== i && (other.was || j < i) && sameNozzle(other, row));
    return taken ? P.NOZZLE_TAKEN(draft.name.trim() || base.name, nozzleWords(row)) : null;
  }

  const valid = () => Boolean(draft) && !nameText() && draft.nozzles.length > 0 && draft.nozzles.every((_, i) => !rowProblem(i));

  async function fetchValues() {
    fetchSeq += 1;
    const seq = fetchSeq;
    values = { ...NO_VALUES, state: 'asking' };
    tell();
    const answer = await api.get(valuesPath(printerId), { single: true, timeoutS: VALUES_ATTEMPT_S });
    if (seq !== fetchSeq) return;
    const code = !answer.ok && answer.report ? answer.report.code : null;
    if (answer.ok && isObject(answer.body) && VALUE_KEYS[kind].every((k) => typeof answer.body[k] === 'string')) {
      values = { ...NO_VALUES, state: 'shown' };
      for (const k of VALUE_KEYS[kind]) values[k] = answer.body[k];
    } else if (WHY_NO_VALUES[code]) {
      values = { ...NO_VALUES, state: WHY_NO_VALUES[code] };
    } else {
      // no answer within the wait, a front server stopped while it waited, any other failure
      if (GONE_CODES.has(code)) gone = true;
      values = { ...NO_VALUES, state: 'no_answer' };
    }
    tell();
  }

  // ---- the connection change: this tab's memory of the values it sent
  function forgetPending() {
    pending = {};
    endChange(null);
    if (keepTimer !== null) { clock.cancel(keepTimer); keepTimer = null; }
  }

  const changeOf = (record) => (record && isObject(record.connection_change) ? record.connection_change : null);

  // the line under the field of `key`; the IP address in the second part's sentences is the one
  // fetched, never one from the server
  const lineFor = (key, record) => lineOf(key, { printer: { ...record, address: values.address }, mine, refusal: refusals[key], now: clock.now(), offsetMin });

  // Each new printers list, read against this tab's change while it holds what was typed.
  function answered(record) {
    if (!mine || !Object.keys(pending).length) return;
    const change = changeOf(record);
    if (change && change.id !== mine.id) {
      // another user's change replaced this one before it was sent: the field keeps what was typed
      mine.replacedBy = change.id;
      restore(Object.keys(pending), record);
      return;
    }
    if (!change) {
      mine.missing += 1;
      if (mine.missing >= 2 && !mine.resent) resend();
      return;
    }
    mine.missing = 0;
    const results = isObject(change.results) ? change.results : {};
    const keep = [];
    for (const key of Object.keys(pending)) {
      const result = results[key];
      if (result === 'applied') {
        if (key === 'address') values = { ...values, address: pending.address };
        delete pending[key];
      } else if (STAYS_DIRTY_RESULTS.has(result) || STAYS_DIRTY_STATES.has(change.state)) {
        keep.push(key);
      } else if (result === 'pending' || change.state === 'done') {
        delete pending[key];
      }
    }
    if (keep.length) restore(keep, record);
    if (!Object.keys(pending).length) forgetPending();
  }

  // The fields of `keys` take back what was typed, with the result's sentence under them.
  function restore(keys, record) {
    const line = lineFor(keys[0], record);
    endChange({ what: line ? line.text : DID_NOT_TRY, todo: null });
    for (const key of keys) {
      if (draft && draft[key] === null) draft[key] = pending[key];
      delete pending[key];
    }
    if (!Object.keys(pending).length) forgetPending();
  }

  async function resend() {
    mine.resent = true;
    const json = {
      printer: printerId, values: { ...pending }, id: mine.id,
      entered_age_s: Math.min(CONNECTION_CHANGE_KEEP_S, Math.max(0, Math.floor((clock.now() - mine.savedAt) / 1000))),
    };
    const answer = await api.post(CHANGE_PATH, { json });
    if (!answer.ok && answer.report) {
      for (const key of Object.keys(json.values)) refusals[key] = answer.report;
      restore(Object.keys(json.values), recordNow());
    }
    tell();
  }

  async function sendChange(record) {
    const sent = {};
    for (const key of keys) if (typed(key)) sent[key] = asSent(key, draft[key]);
    const answer = await api.post(CHANGE_PATH, { json: { printer: printerId, values: sent } });
    if (answer.ok) {
      const change = changeOf(isObject(answer.body) ? answer.body.printer : null);
      forgetPending();
      mine = {
        id: change ? change.id : null, key: Object.keys(sent)[0], keys: Object.keys(sent),
        address: sent.address ?? null, savedAt: clock.now(), missing: 0, resent: false, replacedBy: null,
      };
      pending = { ...sent };
      changeEnded = new Promise((resolve) => { endChange = resolve; });
      keepTimer = clock.after(CONNECTION_CHANGE_KEEP_S * 1000, () => { keepTimer = null; forgetPending(); tell(); });
      for (const key of Object.keys(sent)) { draft[key] = null; refusals[key] = null; }
      if (change && change.id && record) answered({ ...record, connection_change: change });
      return { ok: true };
    }
    if (answer.report && GONE_CODES.has(answer.report.code)) { gone = true; return { ok: false, gone: true }; }
    if (answer.report) for (const key of Object.keys(sent)) refusals[key] = answer.report;
    return { ok: false, report: answer.report };
  }

  async function save() {
    if (busy || !dirty() || !valid()) return { ok: false, lines: [] };
    const record = recordNow();
    busy = true;
    formError = null;
    nameRefusal = null;
    if (!Object.keys(pending).length) changeEnded = Promise.resolve(null);
    tell();
    const lines = [];
    try {
      if (nameDirty() || nozzlesDirty()) {
        const json = { save: saveId(fill) };
        const name = draft.name.trim();
        if (nameDirty()) json.name = name;
        const added = draft.nozzles.filter((n) => !base.nozzles.some((b) => sameNozzle(b, n))).map(plainNozzle);
        const removed = base.nozzles.filter((b) => !draft.nozzles.some((n) => sameNozzle(b, n))).map(plainNozzle);
        if (added.length) json.nozzles_added = added;
        if (removed.length) json.nozzles_removed = removed;
        const answer = await api.request('PATCH', `/api/printer/printers/${printerId}`, { json });
        if (!answer.ok) {
          const report = answer.report;
          if (report && GONE_CODES.has(report.code)) { gone = true; return { ok: false, lines, gone: true }; }
          if (report && NAME_CODES.has(report.code)) nameRefusal = { text: sentenceOf(report), name };
          else if (report) formError = sentenceOf(report);
          return { ok: false, lines, report };
        }
        const before = base.name;
        const now = isObject(answer.body) && typeof answer.body.name === 'string' ? answer.body.name : name;
        if (json.name && now !== before) lines.push(P.RENAMED_PRINTER(before, now));
        for (const n of removed) lines.push(P.REMOVED_NOZZLE(nozzleWords(n), now));
        for (const n of added) lines.push(P.ADDED_NOZZLE(nozzleWords(n), now));
        const nozzles = isObject(answer.body) && Array.isArray(answer.body.nozzles) ? answer.body.nozzles.map(plainNozzle) : draft.nozzles.map(plainNozzle);
        rebase({ name: now, nozzles });
      }
      if (keys.some(typed)) {
        const sent = await sendChange(record);
        if (sent.gone) return { ok: false, lines, gone: true };
        if (!sent.ok) return { ok: false, lines, report: sent.report };
      }
      return { ok: true, lines };
    } finally {
      busy = false;
      if (printersList) printersList.refresh();
      tell();
    }
  }

  function revert() {
    const record = recordNow();
    if (record) rebase(record);
    Object.assign(draft, nothingTyped());
    formError = null;
    nameRefusal = null;
    tell();
  }

  async function remove() {
    const answer = await api.request('DELETE', `/api/printer/printers/${printerId}`);
    if (printersList) printersList.refresh();
    if (answer.ok) { gone = true; drop(); return { ok: true }; }
    return { ok: false, report: answer.report ?? null };
  }

  function drop() {
    fetchSeq += 1;
    values = { ...NO_VALUES, state: 'asking' };
    forgetPending();
    mine = null;
    if (draft) Object.assign(draft, nothingTyped());
    tell();
  }

  // ---- what the screen draws
  function model() {
    const record = recordNow();
    if (!record || gone || !draft) return { gone: true };
    const state = store.get();
    const catalogPrinters = catalogPrintersOf(state);
    const connector = connectorOf(record);
    const connectorName = connector?.name ?? record.printer_connector?.name ?? '';
    const timing = { now: clock.now(), answeredAt: listNow()?.answeredAt ?? clock.now(), offsetMin };
    const isSupported = supported(record, catalogPrinters);
    const notes = [];
    const firstPrints = firstPrintsLine(record);
    if (firstPrints) notes.push({ text: firstPrints, amber: false });
    const notSupported = unsupportedLine(record, catalogPrinters);
    if (notSupported) notes.push({ text: notSupported, amber: true });
    if (record.stated_model) notes.push({ text: P.STATED_MODEL(record.stated_model), amber: true });
    for (const text of twoConnectorLines(record, listNow()?.printers ?? [])) notes.push({ text, amber: true });
    const fields = {};
    for (const key of keys) {
      const line = lineFor(key, record);
      const open = draft[key] !== null;
      fields[key] = {
        open,
        typed: open ? draft[key] : null,
        shown: values.state === 'shown' ? values[key] : null,
        note: open ? P.PASSES_IT(connectorName) : P.ONLY_KEEPS(connectorName),
        line,
      };
    }
    // PrusaLink refuses the username and the password together: said once, under the last of the two
    if (fields.username?.line && fields.username.line.text === fields.password.line?.text) fields.username.line = null;
    const fitted = fittedOf(record, { catalogPrinters, connector: connectorName, connected: isConnected(record) });
    let marked = false;
    const rows = draft.nozzles.map((n, i) => {
      const mark = n.was && !marked && fitted.matches(n) ? fitted.mark : null;
      if (mark) marked = true;
      return {
        isNew: !n.was, words: nozzleWords(n), diameter_mm: n.diameter_mm, flow: n.flow, mark,
        removeOff: draft.nozzles.length === 1, problem: rowProblem(i),
        sizes: sizesFor(catalogPrinters, record.model), flows: flowsFor(catalogPrinters, record.model, n.diameter_mm),
      };
    });
    return {
      gone: false,
      kind,
      name: record.name,
      connectorName,
      title: record.name,
      line: printerTitleLine(record, connector, { valuesShown: values.state === 'shown', catalogPrinters, ...timing }),
      notes,
      draftName: draft.name,
      nameProblem: nameText(),
      values: {
        state: values.state, serial: values.state === 'shown' ? values.serial : null,
        ...(values.state === 'lacks_kind' ? { lacks: lacksPrusa(P.CANNOT_USE_PRUSA, connector ?? { name: connectorName }, addsPrusa(connector, record.model), record.model) } : {}),
      },
      fields,
      nozzles: isSupported ? {
        line: fitted.line,
        rows,
        // (a printer type with one nozzle has no other to add)
        canAdd: !draft.nozzles.some((n) => !n.was) && draft.nozzles.length < NOZZLES_MAX && nozzlesOf(catalogPrinters, record.model).length > 1,
      } : null,
      busy,
      formError,
      dirty: dirty(),
      valid: valid(),
    };
  }

  // ---- the nozzles' rows
  function addNozzle() {
    const record = recordNow();
    if (!record || draft.nozzles.some((n) => !n.was)) return;
    const catalogPrinters = catalogPrintersOf(store.get());
    const offered = [];
    for (const d of sizesFor(catalogPrinters, record.model)) for (const flow of flowsFor(catalogPrinters, record.model, d)) offered.push({ diameter_mm: d, flow });
    const free = offered.find((n) => !draft.nozzles.some((k) => sameNozzle(k, n))) ?? offered[0];
    if (!free) return;
    draft.nozzles.push({ ...free, was: false });
    tell();
  }

  function setNozzle(i, { diameter_mm, flow }) {
    const row = draft.nozzles[i];
    if (!row || row.was) return;
    const catalogPrinters = catalogPrintersOf(store.get());
    const model = recordNow()?.model;
    const d = Number.isFinite(diameter_mm) ? diameter_mm : row.diameter_mm;
    const flows = flowsFor(catalogPrinters, model, d);
    const f = flow && flows.includes(flow) ? flow : (flows.includes(row.flow) ? row.flow : flows[0] ?? 'standard');
    draft.nozzles[i] = { diameter_mm: d, flow: f, was: false };
    tell();
  }

  function removeNozzle(i) {
    if (draft.nozzles.length <= 1 || !draft.nozzles[i]) return;
    draft.nozzles.splice(i, 1);
    tell();
  }

  // ---- start
  const first = recordNow();
  if (first) rebase(first);
  else gone = true;
  if (!gone) fetchValues();

  const unsubscribe = store.subscribe((state, before) => {
    if (before && state.group !== before.group) {
      group = state.group;
      gone = true;
      drop();
      return;
    }
    if (before && state.printers === before.printers) return;
    const record = recordNow();
    if (!record) {
      // dropped from the list: listed under `removed`, or not there (kept until two answers lack it
      // by the printers list's own rule)
      gone = true;
      drop();
      return;
    }
    if (!dirty() && !busy) rebase(record);
    // the printer connector can use the printer now: its values are asked for by themselves
    if (values.state === 'lacks_kind' && addsPrusa(connectorOf(record)) === 'yes') fetchValues();
    answered(record);
    tell();
  });

  return {
    model,
    setName(text) { draft.name = String(text ?? ''); tell(); },
    openField(key) { if (keys.includes(key)) { draft[key] = ''; refusals[key] = null; tell(); } },
    closeField(key) { if (keys.includes(key)) { draft[key] = null; refusals[key] = null; tell(); } },
    type(key, text) { if (keys.includes(key) && draft[key] !== null) { draft[key] = String(text ?? ''); tell(); } },
    addNozzle,
    setNozzle,
    removeNozzle,
    dirty,
    valid,
    save,
    changeEnded: () => changeEnded,
    revert,
    tryAgain: () => fetchValues(),
    remove,
    drop,
    close() { drop(); unsubscribe(); },
    // Whether the form holds any of the three values or a typed value, for the tests of its
    // memory: never the values themselves.
    holdsValues: () => Object.keys(NO_VALUES).some((k) => values[k] !== null)
      || Object.keys(pending).length > 0 || Boolean(draft && keys.some((k) => draft[k])),
    get group() { return group; },
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
  };
}
