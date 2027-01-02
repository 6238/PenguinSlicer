// The Printers section's pure functions (several printers' details, "The Printers section"): what
// each row, title line and note says, worked out from the printers list as GET /api/printers gave
// it (the state's `printers`) and the catalog's printers (`catalog.printers` of the table of
// settings in format 2). No function keeps anything, and none ever sees a printer's whole serial
// number, IP address or access code: the list holds none (only `serial_end`), and the three values
// of a printer's screen stay in that screen's form (printer-form.js).
import { moment, dateText } from '../../outage-model.js';
import { choiceStateOf, supported } from '../../printer-choice.js';
import { kindOf } from '../../printer-kind.js';
import { iconOf } from '../../printer-model.js';
import { nozzlesOf, printerTypeAndNozzle, DIAMETER_TOLERANCE_MM } from '../../printer-type.js';
import { YOU } from '../../printer-sentences.js';
import * as P from '../../sentences/printers-sentences.js';
import { named, throughClaude } from '../../with-claude.js';

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const isText = (v) => typeof v === 'string' && v.length > 0;

export const NAME_MAX = 40;
export const NOZZLES_MAX = 8;

// The catalog's printers of the table in the state, or none.
export function catalogPrintersOf(state) {
  const table = state && state.settingsTable;
  return table && isObject(table.catalog) && Array.isArray(table.catalog.printers) ? table.catalog.printers : [];
}

// ---- names
// Names compared as the relay compares them: trimmed, then by Unicode case folding.
export const foldedName = (name) => String(name ?? '').trim().normalize('NFKC').toLowerCase();
export const byName = (a, b) => {
  const x = foldedName(a.name);
  const y = foldedName(b.name);
  if (x !== y) return x < y ? -1 : 1;
  return String(a.id) < String(b.id) ? -1 : String(a.id) > String(b.id) ? 1 : 0;
};

// nameProblem(text, taken, takenSentence): the sentence under a name field, or null when the name
// may be sent: the relay's rules (1 to 40 characters after trimming, no control, format or
// direction character, not the name of another of `taken`).
export function nameProblem(text, taken, takenSentence) {
  const name = String(text ?? '').trim();
  if (!name) return P.NAME_EMPTY;
  if ([...name].length > NAME_MAX) return P.NAME_TOO_LONG;
  if (/[\p{Cc}\p{Cf}\p{Zl}\p{Zp}]/u.test(name)) return P.NAME_CHARACTER;
  if (taken.some((other) => foldedName(other) === foldedName(name))) return takenSentence(name);
  return null;
}

// The names a printer may not take: every other printer of the Onshape group, added or being
// added (`except` its own id).
export function printerNamesTaken(list, except = null) {
  if (!list) return [];
  const added = (list.printers ?? []).filter((p) => p.id !== except).map((p) => p.name);
  const adding = (list.additions ?? []).filter((a) => a.state === 'adding' && a.printer !== except).map((a) => a.name);
  return [...added, ...adding];
}

export function connectorNamesTaken(list, except = null) {
  return list ? (list.connectors ?? []).filter((c) => c.id !== except).map((c) => c.name) : [];
}

// ---- nozzles
const sameDiameter = (a, b) => Math.abs(a - b) <= DIAMETER_TOLERANCE_MM + 1e-9;
const flowOf = (nozzle) => (sameDiameter(nozzle.diameter_mm, 0.2) || nozzle.flow == null ? 'standard' : nozzle.flow);

// "0.4 mm standard", "0.6 mm High Flow"; "0.4 mm" for a fitted nozzle that does not report its flow.
export function nozzleWords(nozzle, { flowKnown = true } = {}) {
  const size = P.PRINTERS_SIZE_MENU(Number(nozzle.diameter_mm));
  if (!flowKnown) return size;
  return `${size} ${P.PRINTERS_FLOW_WORDS[flowOf(nozzle)]}`;
}

// Two nozzles are one when their diameters agree within printer delivery's tolerance and their
// flows agree (a 0.2 mm nozzle and one with no flow read as standard).
export const sameNozzle = (a, b) => sameDiameter(a.diameter_mm, b.diameter_mm) && flowOf(a) === flowOf(b);

// The menus of a new nozzle's row: the sizes the catalog offers for the printer type, and the flows
// it offers at a size (Standard alone at 0.2 mm and on a model without High Flow).
export function sizesFor(catalogPrinters, model) {
  const sizes = [];
  for (const n of nozzlesOf(catalogPrinters, model)) if (!sizes.some((s) => sameDiameter(s, n.diameter_mm))) sizes.push(n.diameter_mm);
  return sizes;
}
export function flowsFor(catalogPrinters, model, diameter) {
  return nozzlesOf(catalogPrinters, model).filter((n) => sameDiameter(n.diameter_mm, diameter)).map((n) => n.flow);
}

// The fitted nozzle's line above a printer's nozzles, and the mark of the row that matches it:
// {line: {text, amber} | null, matches(nozzle), mark}. `connected` whether the printer is
// connected now.
export function fittedOf(printer, { catalogPrinters, connector, connected }) {
  const fitted = isObject(printer.nozzle) && Number.isFinite(printer.nozzle.diameter_mm) ? printer.nozzle : null;
  const name = printer.name;
  if (!fitted) return { line: { text: P.FITTED_NOT_REPORTED(name, connector), amber: false }, matches: () => false, mark: null };
  const flowKnown = fitted.flow != null || sameDiameter(fitted.diameter_mm, 0.2);
  const words = nozzleWords(fitted, { flowKnown });
  // a row agrees with a fitted nozzle that does not report its flow on the size alone
  const matches = (n) => (flowKnown ? sameNozzle(n, fitted) : sameDiameter(n.diameter_mm, fitted.diameter_mm));
  const mark = (connected ? P.ON_NOW(name) : P.LAST_REPORTED_BY(name)) + (flowKnown ? '' : P.NO_FLOW_REPORTED);
  const fit = printerTypeAndNozzle(catalogPrinters, printer.model, fitted);
  let line = null;
  if (fit.reason === 'nozzle_not_in_catalog') line = { text: P.CANNOT_SLICE_NOZZLE(printer.model, words), amber: true };
  else if (fit.reason === 'printer_type_and_nozzle_not_offered') line = { text: P.DOES_NOT_SLICE_NOZZLE(printer.model, words), amber: true };
  else if (!(printer.nozzles ?? []).some(matches)) {
    line = { text: connected ? P.FITTED_NOT_LISTED(name, words) : P.FITTED_LAST_NOT_LISTED(name, words), amber: true };
  }
  return { line, matches, mark };
}

const lowerFirst = (s) => s.charAt(0).toLowerCase() + s.slice(1);

// ---- the words of a printer and of a printer connector
const NOT_CONNECTED_STATES = new Set(['offline', 'unreachable', 'not_heard_from', 'no_printer']);
export const isConnected = (printer) => !NOT_CONNECTED_STATES.has(printer.state);

// The state word of a printer's row and title line: the icon's word ("Free", "Printing 61%",
// "Not connected"), "Nozzle not known" before any nozzle report, and who sent a print PenguinSlicer
// follows after its word ("Printing 61%, Sam Rivera"); a print seen at the printer names nobody.
export function stateWord(printer, { now = 0, answeredAt = now, offsetMin } = {}) {
  let row = null;
  try { row = choiceStateOf(printer); } catch { row = null; }
  if (row === 'nozzle_not_known') return P.NOZZLE_NOT_KNOWN_WORD;
  const word = iconOf(printer, { now, answeredAt, offsetMin }).text;
  const sender = isObject(printer.current) && isObject(printer.current.sender) ? printer.current.sender : null;
  if (row === 'printing' && sender && isText(sender.name)) return P.STATE_BY(word, named(sender.you === true ? YOU : sender.name, sender));
  return word;
}

// The connector's status word: "Online", "Offline since 9:12 am" (from its silence, on the page's
// clock), "Offline", "Not heard from since it was paired", "Pairing".
export function connectorStatus(connector, { now = 0, answeredAt = now, offsetMin } = {}) {
  switch (connector.state) {
    case 'online': return P.CONNECTOR_ONLINE;
    case 'not_heard_from': return P.CONNECTOR_NOT_HEARD;
    case 'pairing': return P.CONNECTOR_PAIRING;
    default: {
      if (!Number.isFinite(connector.silent_for_s)) return P.CONNECTOR_OFFLINE;
      const t = moment(answeredAt - connector.silent_for_s * 1000, { now, offsetMin }).t;
      return connector.silent_at_least === true ? P.CONNECTOR_OFFLINE_SINCE_AT_LEAST(t) : P.CONNECTOR_OFFLINE_SINCE(t);
    }
  }
}

// The line of a printer that is not supported, in place of its model, state and count of nozzles,
// or null for a supported printer.
export function unsupportedLine(printer, catalogPrinters) {
  if (supported(printer, catalogPrinters)) return null;
  const model = isText(printer.model) ? printer.model : null;
  switch (printer.model_standing) {
    case 'two_nozzles': return P.TWO_NOZZLES;
    case 'slicing_only': return model ? P.SLICING_ONLY(model) : P.MODEL_NOT_TOLD(printer.name);
    case 'not_in_catalog': return model ? P.CANNOT_SLICE_FOR(model) : P.MODEL_NOT_TOLD(printer.name);
    case 'seen':
    case 'believed':
      if (!model) return P.MODEL_NOT_TOLD(printer.name);
      return catalogPrinters.some((p) => p && p.model === model) ? P.DOES_NOT_SLICE_FOR(model) : P.CANNOT_SLICE_FOR(model);
    default: return P.MODEL_NOT_TOLD(printer.name);
  }
}

// The first-prints line of a believed model, or null.
export const firstPrintsLine = (printer) => (printer.model_standing === 'believed' && isText(printer.model) ? P.FIRST_PRINTS : null);

// The amber lines of one printer that may be on two printer connectors: one for each other printer
// of the Onshape group of the same model and serial number's end, both known.
export function twoConnectorLines(printer, printers) {
  if (!isText(printer.model) || !isText(printer.serial_end)) return [];
  return printers
    .filter((q) => q.id !== printer.id && q.model === printer.model && q.serial_end === printer.serial_end)
    .map((q) => {
      const [first, second] = [printer, q].sort(byName);
      return P.TWO_CONNECTORS(first.name, second.name, printer.model, printer.serial_end);
    });
}

// The rows of the Printers section: each printer connector by name, with its printers by name, which
// name it when there are several.
// [{id, name, status, online, printers: [{id, name, supported, lines: [{text, amber}]}]}]
export function connectorRows(list, catalogPrinters, timing = {}) {
  const printers = list.printers ?? [];
  const connectors = [...(list.connectors ?? [])].sort(byName);
  return connectors.map((c) => ({
    id: c.id,
    name: c.name,
    status: connectorStatus(c, timing),
    online: c.state === 'online',
    printers: printers.filter((p) => isObject(p.printer_connector) && p.printer_connector.id === c.id).sort(byName).map((p) => {
      const notSupported = unsupportedLine(p, catalogPrinters);
      const lines = notSupported
        ? [{ text: notSupported, amber: true }]
        : [{ text: P.PRINTER_ROW_LINE(p.model, stateWord(p, timing), P.NOZZLE_COUNT((p.nozzles ?? []).length)), amber: false }];
      if (connectors.length > 1) lines.push({ text: P.PRINTER_ROW_CONNECTOR(c.name), amber: false });
      for (const text of twoConnectorLines(p, printers)) lines.push({ text, amber: true });
      return { id: p.id, name: p.name, supported: !notSupported, lines };
    }),
  }));
}

// The line under a printer's title: "Printer on Shop · Bambu Lab H2S · Free · Serial number ending
// 7Q2X", " (offline since 9:12 am)" after the connector while it is offline, the state word only
// for a supported printer, and the serial number's end only until the three values show.
export function printerTitleLine(printer, connector, { valuesShown = false, catalogPrinters = [], ...timing } = {}) {
  let first = P.PRINTER_ON(connector?.name ?? printer.printer_connector?.name ?? '');
  if (connector && connector.state !== 'online') first += P.CONNECTOR_AWAY(lowerFirst(connectorStatus(connector, timing)));
  const parts = [first];
  if (isText(printer.model)) parts.push(printer.model);
  if (supported(printer, catalogPrinters)) parts.push(stateWord(printer, timing));
  // (a Prusa's values never hold the whole serial number)
  if ((!valuesShown || kindOf(printer) === 'prusa') && isText(printer.serial_end)) parts.push(P.SERIAL_ENDING_PART(printer.serial_end));
  return parts.join(P.PRINTERS_JOIN);
}

// The line under a printer connector's title, and the one below it.
export function connectorTitleLine(connector, timing = {}) {
  return P.CONNECTOR_TITLE_LINE(connectorStatus(connector, timing));
}
export function connectorAboutLine(connector, { offsetMin } = {}) {
  const parts = [];
  if (P.RUNS_ON[connector.connector_os]) parts.push(P.RUNS_ON[connector.connector_os]);
  const by = isObject(connector.paired) && isObject(connector.paired.by) ? connector.paired.by : null;
  const at = isObject(connector.paired) ? Date.parse(connector.paired.at) : NaN;
  if (by && isText(by.name) && Number.isFinite(at)) parts.push(P.PAIRED_BY_ON(by.name, dateText(at, offsetMin)));
  return parts.length ? parts.join(P.PRINTERS_JOIN) : null;
}

// ---- removals
const followedSender = (printer) => {
  const c = printer.current;
  if (!isObject(c)) return undefined;                           // nothing printing
  return isObject(c.sender) && isText(c.sender.name) ? c.sender : null;
};
const keepsGoing = (sender) => {
  if (!sender) return P.THE_PRINT_KEEPS_GOING;
  return (throughClaude(sender) ? P.PRINT_WITH_CLAUDE_KEEPS_GOING : P.PRINT_KEEPS_GOING)(sender.name);
};
const keepsGoingOn = (sender, printer) => {
  if (!sender) return P.CONNECTOR_THE_PRINT_KEEPS_GOING(printer);
  return (throughClaude(sender) ? P.CONNECTOR_PRINT_WITH_CLAUDE_KEEPS_GOING : P.CONNECTOR_PRINT_KEEPS_GOING)(sender.name, printer);
};

// The question of removing a printer: {question, line}; `onshapeGroup` null for Only me.
export function removePrinterQuestion(printer, onshapeGroup) {
  const sender = followedSender(printer);
  if (sender === undefined) return { question: P.REMOVE_PRINTER_QUESTION(printer.name, onshapeGroup), line: null };
  return { question: P.REMOVE_PRINTING_QUESTION(printer.name), line: keepsGoing(sender) };
}

// The question of removing a printer connector with its printers: {question, line}.
export function removeConnectorQuestion(connector, printers) {
  const kinds = new Set(printers.map(kindOf));
  const secrets = P.REMOVE_CONNECTOR_SECRETS[kinds.size > 1 ? 'both' : [...kinds][0]];
  const question = printers.length ? P.REMOVE_CONNECTOR_QUESTION(connector.name, P.PRINTER_COUNT(printers.length), secrets) : P.REMOVE_CONNECTOR_ALONE(connector.name);
  const lines = [...printers].sort(byName).flatMap((p) => {
    const sender = followedSender(p);
    if (sender === undefined) return [];
    return [keepsGoingOn(sender, p.name)];
  });
  return { question, line: lines.length ? lines.join(' ') : null };
}
