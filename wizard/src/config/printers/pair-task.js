// The task Add a printer connector, apart from its drawing (several printers' details, "The tasks'
// words"): the code and a name, POST /api/printer/connectors. A refusal's sentences are printer
// delivery's, shown as they are; a taken or invalid name stands under the name field.
//
// The code is sent as typed, trimmed: the relay reads it (pairing.js says how). A pairing whose
// answer was lost is sent again by the module that makes every request; when that resend meets
// the wrong-code answer (the printer connector collected its token meanwhile, so the code is no
// longer offered), the page reads the printers list once and counts the pairing done when the
// Onshape group now has a printer connector of that name paired by this user.
//
// createPairTask({api, store, printersList}):
//   model()       {code, name, busy, nameProblem, message, canPair}
//   setCode(text), setName(text), typed()  (typed: whether anything is typed, for leaving)
//   pair()        resolves to {ok, name}, refused to {ok: false, report}
import { sentenceOf } from '../../pairing.js';
import * as P from '../../sentences/printers-sentences.js';
import { connectorNamesTaken, foldedName, nameProblem } from './printers-model.js';

const PATH = '/api/printer/connectors';
const WRONG_CODE = 'delivery.pairing_code_unknown';
const NAME_CODES = new Set(['delivery.connector_name_taken', 'delivery.name_invalid']);
const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

export function createPairTask({ api, store, printersList = null }) {
  const listeners = new Set();
  const tell = () => { for (const listener of [...listeners]) listener(); };
  let code = '';
  let name = '';
  let busy = false;
  let message = null;           // a refusal's sentence, under the fields
  let nameRefusal = null;

  function nameText() {
    if (nameRefusal && nameRefusal.name === name.trim()) return nameRefusal.text;
    if (!name.trim()) return null;
    return nameProblem(name, connectorNamesTaken(store.get().printers), P.CONNECTOR_NAME_TAKEN);
  }
  const canPair = () => !busy && /[A-Za-z0-9]/.test(code) && Boolean(name.trim()) && !nameText();

  // After a lost answer: whether the configuration shown now has a connector of this name paired by you.
  async function pairedMeanwhile(wanted) {
    const answer = await api.get('/api/printers');
    if (!answer.ok || !isObject(answer.body) || !Array.isArray(answer.body.connectors)) return false;
    return answer.body.connectors.some((c) => foldedName(c.name) === foldedName(wanted) && isObject(c.paired) && isObject(c.paired.by) && c.paired.by.you === true);
  }

  async function pair() {
    if (!canPair()) return { ok: false };
    busy = true;
    message = null;
    nameRefusal = null;
    tell();
    const wanted = name.trim();
    let attempts = 0;
    try {
      const answer = await api.post(PATH, { json: { code: code.trim(), name: wanted }, onAttempt: () => { attempts += 1; } });
      if (answer.ok) {
        // 201 {"connector": <its id>}: the name is the one sent
        code = '';
        name = '';
        return { ok: true, name: wanted };
      }
      const report = answer.report;
      if (answer.stopped || !report) return { ok: false };
      if (report.code === WRONG_CODE && attempts > 1 && await pairedMeanwhile(wanted)) {
        code = '';
        name = '';
        return { ok: true, name: wanted };
      }
      if (NAME_CODES.has(report.code)) nameRefusal = { text: sentenceOf(report), name: wanted };
      else message = sentenceOf(report);
      return { ok: false, report };
    } finally {
      busy = false;
      if (printersList) printersList.refresh();
      tell();
    }
  }

  return {
    model: () => ({ code, name, busy, nameProblem: nameText(), message, canPair: canPair() }),
    setCode(text) { code = String(text ?? ''); message = null; tell(); },
    setName(text) { name = String(text ?? ''); tell(); },
    typed: () => Boolean(code.trim() || name.trim()),
    pair,
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
  };
}
