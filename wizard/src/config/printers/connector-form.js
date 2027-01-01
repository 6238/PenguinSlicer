// A printer connector's screen, apart from its drawing (several printers' details, "The Printers
// section"): one form, its name and the configuration it is in, saved by one
// PATCH /api/printer/connectors/<id> with what changed (last write wins), and
// Remove this printer connector, DELETE /api/printer/connectors/<id>?pairing=<paired.at>.
// Another configuration moves it there with its printers
// (docs/plans/2027-01-01-printer-choice-plan.md, "The configuration screen").
//
// createConnectorForm({api, store, connectorId, printersList}):
//   model()  {gone, connector, printers, draftName, nameProblem, configuration, configurations,
//            movingLine, busy, formError}; `configuration` is the id chosen, `configurations` the
//            choices, [] for a user with one; `movingLine` says who can send to its printers after
//            the save, null until another configuration is chosen
//   setName(text), setConfiguration(id), dirty(), valid(), revert()
//   save()   resolves to {ok, lines, gone, moved}: moved once it is in another configuration
//   remove() resolves to {ok, report}
//   close(), subscribe(listener)
import { configurationName, severalConfigurations } from '../../configurations.js';
import { sentenceOf } from '../../pairing.js';
import * as P from '../../sentences/printers-sentences.js';
import { isOnlyMe } from '../view.js';
import { byName, connectorNamesTaken, nameProblem } from './printers-model.js';

const NAME_CODES = new Set(['delivery.connector_name_taken', 'delivery.name_invalid']);
const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

export function createConnectorForm({ api, store, connectorId, printersList = null }) {
  const listeners = new Set();
  const tell = () => { for (const listener of [...listeners]) listener(); };
  const listNow = () => store.get().printers;
  const recordNow = () => (listNow()?.connectors ?? []).find((c) => c.id === connectorId) ?? null;
  const printersNow = () => (listNow()?.printers ?? []).filter((p) => p.printer_connector?.id === connectorId).sort(byName);

  const first = recordNow();
  const home = store.get().group;       // the configuration it is in, the one shown
  let configuration = home;
  let baseName = first ? first.name : '';
  let draftName = baseName;
  let gone = !first;
  let moved = false;
  let busy = false;
  let formError = null;
  let nameRefusal = null;

  const renamed = () => draftName.trim() !== baseName;
  const moving = () => configuration !== home;
  const dirty = () => !gone && !moved && (renamed() || moving());
  function nameText() {
    if (nameRefusal && nameRefusal.name === draftName.trim() && nameRefusal.configuration === configuration) return nameRefusal.text;
    if (!renamed()) return null;
    return nameProblem(draftName, connectorNamesTaken(listNow(), connectorId), P.CONNECTOR_NAME_TAKEN);
  }
  const valid = () => !nameText();

  function movingLine() {
    const names = printersNow().map((p) => p.name);
    if (!moving() || !names.length) return null;
    const state = store.get();
    return isOnlyMe(state, configuration) ? P.MOVE_TO_ONLY_ME(names) : P.MOVE_TO_GROUP(configurationName(state.configurations, configuration), names);
  }

  async function save() {
    if (busy || !dirty() || !valid()) return { ok: false, lines: [] };
    busy = true;
    formError = null;
    nameRefusal = null;
    tell();
    const name = draftName.trim();
    const wanted = configuration;
    try {
      const json = { ...(renamed() ? { name } : {}), ...(moving() ? { configuration } : {}) };
      const answer = await api.request('PATCH', `/api/printer/connectors/${connectorId}`, { json });
      if (!answer.ok) {
        const report = answer.report;
        if (report && report.code === 'delivery.connector_unknown') { gone = true; return { ok: false, lines: [], gone: true }; }
        if (report && NAME_CODES.has(report.code)) nameRefusal = { text: sentenceOf(report), name, configuration: wanted };
        else if (report) formError = sentenceOf(report);
        return { ok: false, lines: [], report };
      }
      const kept = isObject(answer.body) && typeof answer.body.name === 'string' ? answer.body.name : name;
      const lines = kept !== baseName ? [P.RENAMED_CONNECTOR(baseName, kept)] : [];
      baseName = kept;
      draftName = kept;
      if (wanted === home) return { ok: true, lines };
      moved = true;
      lines.push(P.MOVED_CONNECTOR(kept, configurationName(store.get().configurations, wanted)));
      return { ok: true, lines, moved };
    } finally {
      busy = false;
      if (printersList) printersList.refresh();
      if (!moved) tell();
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
    if (!record) {
      // (a list with the move in it, heard before the move's own answer)
      if (moved || (busy && moving())) return;
      gone = true;
      tell();
      return;
    }
    if (!renamed() && !busy) { baseName = record.name; draftName = record.name; }
    tell();
  });

  return {
    model() {
      const record = recordNow() ?? (busy && moving() ? first : null);
      if (gone || !record) return { gone: true };
      const { configurations } = store.get();
      return {
        gone: false, connector: record, printers: printersNow(), draftName, nameProblem: nameText(),
        configuration, configurations: severalConfigurations(configurations) ? configurations : [], movingLine: movingLine(), busy, formError,
      };
    },
    setName(text) { draftName = String(text ?? ''); tell(); },
    setConfiguration(id) { configuration = id; formError = null; tell(); },
    dirty,
    valid,
    revert() { draftName = baseName; configuration = home; nameRefusal = null; formError = null; tell(); },
    save,
    remove,
    close() { unsubscribe(); },
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
  };
}
