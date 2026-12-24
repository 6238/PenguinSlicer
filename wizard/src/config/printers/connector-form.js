// A printer connector's screen, apart from its drawing (several printers' details, "The Printers
// section"): one form, its name, saved by PATCH /api/printer/connectors/<id> (last write wins), and
// Remove this printer connector, DELETE /api/printer/connectors/<id>?pairing=<paired.at>.
//
// createConnectorForm({api, store, connectorId, printersList}):
//   model()  {gone, connector, printers, draftName, nameProblem, busy, formError}
//   setName(text), dirty(), valid(), revert()
//   save()   resolves to {ok, lines, gone}
//   remove() resolves to {ok, report}
//   close(), subscribe(listener)
import { sentenceOf } from '../../pairing.js';
import * as P from '../../sentences/printers-sentences.js';
import { byName, connectorNamesTaken, nameProblem } from './printers-model.js';

const NAME_CODES = new Set(['delivery.connector_name_taken', 'delivery.name_invalid']);
const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

export function createConnectorForm({ api, store, connectorId, printersList = null }) {
  const listeners = new Set();
  const tell = () => { for (const listener of [...listeners]) listener(); };
  const listNow = () => store.get().printers;
  const recordNow = () => (listNow()?.connectors ?? []).find((c) => c.id === connectorId) ?? null;

  const first = recordNow();
  let baseName = first ? first.name : '';
  let draftName = baseName;
  let gone = !first;
  let busy = false;
  let formError = null;
  let nameRefusal = null;

  const dirty = () => !gone && draftName.trim() !== baseName;
  function nameText() {
    if (nameRefusal && nameRefusal.name === draftName.trim()) return nameRefusal.text;
    if (!dirty()) return null;
    return nameProblem(draftName, connectorNamesTaken(listNow(), connectorId), P.CONNECTOR_NAME_TAKEN);
  }
  const valid = () => !nameText();

  async function save() {
    if (busy || !dirty() || !valid()) return { ok: false, lines: [] };
    busy = true;
    formError = null;
    nameRefusal = null;
    tell();
    const name = draftName.trim();
    try {
      const answer = await api.request('PATCH', `/api/printer/connectors/${connectorId}`, { json: { name } });
      if (!answer.ok) {
        const report = answer.report;
        if (report && report.code === 'delivery.connector_unknown') { gone = true; return { ok: false, lines: [], gone: true }; }
        if (report && NAME_CODES.has(report.code)) nameRefusal = { text: sentenceOf(report), name };
        else if (report) formError = sentenceOf(report);
        return { ok: false, lines: [], report };
      }
      const kept = isObject(answer.body) && typeof answer.body.name === 'string' ? answer.body.name : name;
      const lines = kept !== baseName ? [P.RENAMED_CONNECTOR(baseName, kept)] : [];
      baseName = kept;
      draftName = kept;
      return { ok: true, lines };
    } finally {
      busy = false;
      if (printersList) printersList.refresh();
      tell();
    }
  }

  async function remove() {
    const record = recordNow();
    const pairing = record && isObject(record.paired) && typeof record.paired.at === 'string' ? record.paired.at : '';
    const answer = await api.request('DELETE', `/api/printer/connectors/${connectorId}?pairing=${encodeURIComponent(pairing)}`);
    if (printersList) printersList.refresh();
    if (answer.ok) { gone = true; tell(); return { ok: true }; }
    return { ok: false, report: answer.report ?? null };
  }

  const unsubscribe = store.subscribe((state, before) => {
    if (before && state.group !== before.group) { gone = true; tell(); return; }
    if (before && state.printers === before.printers) return;
    const record = recordNow();
    if (!record) { gone = true; tell(); return; }
    if (!dirty() && !busy) { baseName = record.name; draftName = record.name; }
    tell();
  });

  return {
    model() {
      const record = recordNow();
      if (gone || !record) return { gone: true };
      const printers = (listNow()?.printers ?? []).filter((p) => p.printer_connector?.id === connectorId).sort(byName);
      return { gone: false, connector: record, printers, draftName, nameProblem: nameText(), busy, formError };
    },
    setName(text) { draftName = String(text ?? ''); tell(); },
    dirty,
    valid,
    revert() { draftName = baseName; nameRefusal = null; formError = null; tell(); },
    save,
    remove,
    close() { unsubscribe(); },
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
  };
}
