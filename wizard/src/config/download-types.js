// The printer types for download of a configuration, as plain data (the wider profile catalog's
// details, "Add a printer type for download" and "Words"): the rows under For download, the task's
// menus, and what adding and removing one saves. for-download.js draws them, and the
// plate engine's search of the catalog reads the models here. A printer type for download is an entry {printer, nozzle_flow} of the
// configuration's `download_printers`: the Orca printer profile's name (the model and the nozzle's
// size) and the flow of the nozzle a new plate starts with; at most one for each printer type. The
// catalog's rows are `catalog.printers` of the table of settings in format 2 (printer-type.js reads
// them the same way).
import { nozzlesOf, printerTypeAndNozzle } from '../printer-type.js';
import { DOWNLOAD_LOST, DOWNLOAD_NO_LONGER_OFFERED, DOWNLOAD_TAKEN, PRINTER_TYPE_AND_NOZZLE } from '../sentences/config-sentences.js';

const PREFERRED_DIAMETER_MM = 0.4;
const FLOW_ORDER = ['standard', 'high_flow'];

export const rowsOf = (printers) => (Array.isArray(printers) ? printers.filter((p) => p && typeof p === 'object') : []);
const entriesOf = (list) => (Array.isArray(list) ? list.filter((e) => e && typeof e === 'object') : []);
const nozzleOfName = (printer) => {
  const found = typeof printer === 'string' ? printer.match(/^(.*?)\s+(\d+(?:\.\d+)?) nozzle$/) : null;
  return found ? { model: found[1], diameter_mm: Number(found[2]) } : { model: String(printer ?? ''), diameter_mm: null };
};

// The model an Orca printer profile names: the catalog's, else its name before the nozzle's size.
export function modelOfPrinter(printer, catalogPrinters) {
  const row = rowsOf(catalogPrinters).find((p) => p.name === printer);
  return row && typeof row.model === 'string' ? row.model : nozzleOfName(printer).model;
}

// The rows under "For download": {model, printer, nozzle_flow, text, note}, the note null, or
// {kind: 'muted', text} for a printer type no longer offered, {kind: 'amber', text} for one the
// catalog lost.
export function downloadRows(downloadPrinters, catalogPrinters) {
  return entriesOf(downloadPrinters).map(({ printer, nozzle_flow }) => {
    const row = rowsOf(catalogPrinters).find((p) => p.name === printer && p.nozzle_flow === nozzle_flow);
    const named = nozzleOfName(printer);
    const model = row ? row.model : modelOfPrinter(printer, catalogPrinters);
    const diameter = row ? row.nozzle_diameter_mm : named.diameter_mm;
    const text = diameter === null ? model : PRINTER_TYPE_AND_NOZZLE(model, diameter, nozzle_flow);
    let note = null;
    if (!row) note = { kind: 'amber', text: DOWNLOAD_LOST };
    else if (row.offered === false) note = { kind: 'muted', text: DOWNLOAD_NO_LONGER_OFFERED };
    return { model, printer, nozzle_flow, text, note };
  });
}

// The printer types PenguinSlicer offers, by name: each with an offered nozzle.
export function offeredModels(catalogPrinters) {
  const models = new Set(rowsOf(catalogPrinters).map((p) => p.model).filter((m) => typeof m === 'string' && m));
  return [...models].filter((m) => nozzlesOf(catalogPrinters, m).length > 0).sort((a, b) => a.localeCompare(b));
}

const modelsThere = (downloadPrinters, catalogPrinters) => new Set(entriesOf(downloadPrinters).map((e) => modelOfPrinter(e.printer, catalogPrinters)));

// Whether For download holds every printer type the catalog offers.
export function allAdded(downloadPrinters, catalogPrinters) {
  const there = modelsThere(downloadPrinters, catalogPrinters);
  return offeredModels(catalogPrinters).every((m) => there.has(m));
}

// The task's menus for a choice {model?, diameter_mm?, flow?}: the offered models, the model (the
// first not yet there when none is chosen), its sizes, the size (0.4 mm when it has one), the
// flows when the size has both (null hides Flow), the flow, the refusal of a printer type already
// there, and the entry Add saves (null while refused).
export function addChoices(catalogPrinters, downloadPrinters, choice = {}) {
  const models = offeredModels(catalogPrinters);
  const there = modelsThere(downloadPrinters, catalogPrinters);
  const model = models.includes(choice.model) ? choice.model : (models.find((m) => !there.has(m)) ?? models[0] ?? null);
  const nozzles = nozzlesOf(catalogPrinters, model);
  const sizes = [...new Set(nozzles.map((n) => n.diameter_mm))];
  const diameter_mm = sizes.includes(choice.diameter_mm) ? choice.diameter_mm : (sizes.includes(PREFERRED_DIAMETER_MM) ? PREFERRED_DIAMETER_MM : sizes[0] ?? null);
  const ofSize = FLOW_ORDER.filter((f) => nozzles.some((n) => n.diameter_mm === diameter_mm && n.flow === f));
  const flow = ofSize.includes(choice.flow) ? choice.flow : ofSize[0] ?? null;
  const refusal = model !== null && there.has(model) ? DOWNLOAD_TAKEN(model) : null;
  const found = model === null || diameter_mm === null ? null : printerTypeAndNozzle(catalogPrinters, model, { diameter_mm, flow });
  const entry = refusal === null && found && found.printer ? { printer: found.printer, nozzle_flow: found.nozzle_flow } : null;
  return { models, model, sizes, diameter_mm, flows: ofSize.length > 1 ? ofSize : null, flow, refusal, entry };
}

// The differences with `entry` under For download, in place of any entry of its printer type.
export function withAdded(differences, entry, catalogPrinters) {
  const model = modelOfPrinter(entry.printer, catalogPrinters);
  const kept = entriesOf(differences.download_printers).filter((e) => modelOfPrinter(e.printer, catalogPrinters) !== model);
  return { ...differences, download_printers: [...kept, { printer: entry.printer, nozzle_flow: entry.nozzle_flow }] };
}

// The differences without the entry of the printer type `model`.
export function withRemoved(differences, model, catalogPrinters) {
  return { ...differences, download_printers: entriesOf(differences.download_printers).filter((e) => modelOfPrinter(e.printer, catalogPrinters) !== model) };
}

// The entry of the printer type `model` in a merged configuration, or undefined.
export function entryOf(configuration, model, catalogPrinters) {
  return entriesOf(configuration && configuration.download_printers).find((e) => modelOfPrinter(e.printer, catalogPrinters) === model);
}

// What adding the entry and removing a row save, as configuration.save takes it.
export function downloadAddition(entry, catalogPrinters) {
  const model = modelOfPrinter(entry.printer, catalogPrinters);
  return {
    apply: (differences) => withAdded(differences, entry, catalogPrinters),
    line: { what: 'download_printer', how: 'added', name: model, printer: entry.printer, nozzle_flow: entry.nozzle_flow },
    item: null, itemName: model, onItem: true,
  };
}
export function downloadRemoval(row, catalogPrinters) {
  return {
    apply: (differences) => withRemoved(differences, row.model, catalogPrinters),
    line: { what: 'download_printer', how: 'removed', name: row.model, printer: row.printer, nozzle_flow: row.nozzle_flow },
    item: (configuration) => entryOf(configuration, row.model, catalogPrinters), itemName: row.model, onItem: false,
  };
}
