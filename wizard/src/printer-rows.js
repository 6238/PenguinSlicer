// The Printer menu of the Settings and Send steps, one and the same (wizard/README-details.md, "The
// Printer menu"), as plain data: its entries over every configuration of the user's, and the rows
// panel/pick-menu.js draws. With several configurations each one's name stands over its printers,
// followed by the printer types for download added to it; with one, the printers by name and then
// For download. No printer is greyed for the filament chosen, which follows the printer.
import { byConfiguration, configurationOf, severalConfigurations } from './configurations.js';
import { nozzleWords, sizeWords } from './plate-target.js';
import { choiceStateOf, isConnected, sliceKey, supported } from './printer-choice.js';
import { stateOf } from './printer-model.js';
import { DIAMETER_TOLERANCE_MM } from './printer-type.js';
import * as W from './sentences/settings-sentences.js';
import { named } from './with-claude.js';

const folded = (name) => String(name ?? '').normalize('NFKC').toLowerCase();
export const byName = (a, b) => {
  const x = folded(a.name);
  const y = folded(b.name);
  if (x !== y) return x < y ? -1 : 1;
  return a.id < b.id ? -1 : (a.id > b.id ? 1 : 0);
};
export const near = (a, b) => Number.isFinite(a) && Number.isFinite(b) && Math.abs(a - b) <= DIAMETER_TOLERANCE_MM + 1e-9;
const floorOrNull = (v) => (typeof v === 'number' && Number.isFinite(v) ? Math.floor(v) : null);

// A fitted nozzle in words: its size alone when the printer does not report its flow.
export const fittedWords = (n) => (n.flow == null && !near(n.diameter_mm, 0.2) ? `${sizeWords(n.diameter_mm)} mm` : nozzleWords(n));

// choiceEntries({printers, downloadPrinters, catalogPrinters, group}): the supported printers by
// name, then the printer types for download the catalog offers, in their configuration's order:
// {printer, configuration} or {type: {printer, nozzle_flow}, model, nozzle, configuration}. An item
// that names no configuration is of the one in use, `group`.
export function choiceEntries({ printers = [], downloadPrinters = [], catalogPrinters = [], group = null } = {}) {
  const catalog = Array.isArray(catalogPrinters) ? catalogPrinters.filter((r) => r && typeof r === 'object') : [];
  const usable = (Array.isArray(printers) ? printers : []).filter((p) => supported(p, catalog)).sort(byName)
    .map((printer) => ({ printer, configuration: configurationOf(printer, group) }));
  const types = (Array.isArray(downloadPrinters) ? downloadPrinters : []).flatMap((d) => {
    const row = d && catalog.find((r) => r.name === d.printer && r.nozzle_flow === d.nozzle_flow);
    if (!row || row.offered === false) return [];
    return [{
      type: { printer: d.printer, nozzle_flow: d.nozzle_flow }, model: row.model,
      nozzle: { diameter_mm: row.nozzle_diameter_mm, flow: row.nozzle_flow }, configuration: configurationOf(d, group),
    }];
  });
  return [...usable, ...types];
}

// An entry's key: `p:<printer id>`, or `d:<configuration>|<printer>|<nozzle_flow>` for a printer type
// for download, which two configurations may both have.
export const entryKey = (entry) => (entry.printer ? `p:${entry.printer.id}` : `d:${entry.configuration}|${sliceKey(entry.type)}`);

// The name an entry goes by in a sentence: the printer's name, or the model of a printer type.
export const entryName = (entry) => (entry.printer ? entry.printer.name : entry.model);

// The entry of a plate's target in the configuration `group`, or null. A printer type for download is
// one entry for each model: the target's is its model's, whichever nozzle is chosen.
export function entryOf(entries, target, model, group) {
  if (!target) return null;
  if (target.printer) return entries.find((e) => e.printer && e.printer.id === target.printer) ?? null;
  return entries.find((e) => e.type && e.model === model && e.configuration === group) ?? null;
}

// The plate's target of an entry: a printer's, or a printer type's.
export const targetOfEntry = (entry) => (entry.printer
  ? { printer: entry.printer.id, name: entry.printer.name, model: entry.printer.model ?? null }
  : { printer_type: { ...entry.type } });

// A supported printer's state in words with its colour.
function stateWords(p) {
  switch (choiceStateOf(p)) {
    case 'free': return [W.PRINTER_ROW_FREE, 'green'];
    case 'nozzle_not_known': return [W.PRINTER_ROW_NOZZLE_NOT_KNOWN, 'muted'];
    case 'not_connected': return [W.PRINTER_ROW_NOT_CONNECTED, 'muted'];
    case 'waiting': return [W.PRINTER_ROW_NOT_HEARD, 'muted'];
    case 'not_understood': return [W.PRINTER_ROW_NOT_UNDERSTOOD, 'muted'];
    case 'printing': {
      const state = stateOf(p);
      const c = p.current ?? {};
      if (state === 'waiting_for_person') return [W.PRINTER_ROW_WAITING_FOR_PERSON, 'amber'];
      if (state === 'preparing') return [W.PRINTER_ROW_PREPARING, 'blue'];
      const words = state === 'sending' ? W.PRINTER_ROW_SENDING(floorOrNull(c.sent_percent)) : W.PRINTER_ROW_PRINTING(floorOrNull(c.percent));
      const sender = c.from_penguinslicer && c.sender ? named(c.sender.you ? W.PRINTER_ROW_YOU : c.sender.name, c.sender) : null;
      return [sender ? W.PRINTER_ROW_PRINTING_BY(words, sender) : words, 'blue'];
    }
    default: return [null, null];
  }
}

// rowOf(entry): a printer's row, {key, label, line, closed}: under its name its state and, while it is
// connected, the nozzle it reports, "Free · 0.4 mm standard nozzle"; `closed`, {state, stateCls}, is
// what the Send step's closed menu shows after the name. A printer type for download reads its model
// alone.
export function rowOf(entry) {
  const row = { key: entryKey(entry), label: entryName(entry) };
  if (!entry.printer) return row;
  const p = entry.printer;
  const [state, stateCls] = stateWords(p);
  if (state === null) return row;
  const line = isConnected(p) && p.nozzle ? W.PRINTER_ROW_STATE_AND_NOZZLE(state, fittedWords(p.nozzle)) : state;
  return { ...row, line, closed: { state, stateCls } };
}

// printerMenuRows(entries, configurations): the rows of the menu, {heading} among them.
export function printerMenuRows(entries, configurations) {
  if (severalConfigurations(configurations)) {
    return byConfiguration(configurations, entries).flatMap(({ name, items }) => [
      { heading: name }, ...items.map((e) => (e.type ? { ...rowOf(e), line: W.FOR_DOWNLOAD_HEADING } : rowOf(e))),
    ]);
  }
  const printers = entries.filter((e) => e.printer);
  const types = entries.filter((e) => e.type);
  return [...printers.map(rowOf), ...(printers.length && types.length ? [{ heading: W.FOR_DOWNLOAD_HEADING }] : []), ...types.map(rowOf)];
}
