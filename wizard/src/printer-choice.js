// The printer choice's pure functions (several printers' details, "Which printer a plate starts
// on" and "The printer choice at the Send step"), shared by the plate's target, the printer choice
// on the Settings and Send steps, the printer-status icon and the printer details. Each takes the
// printers list (printer objects of GET /api/printers) and the catalog's printers
// (`catalog.printers` of the table of settings in format 2) as arguments and keeps nothing.
//
//   supported(printer, catalogPrinters)   whether a printer is on the main screens
//   CHOICE_STATES, choiceStateOf(printer) the row of the printer choice a printer object reads as
//   isConnected(printer)                  `state` neither offline, unreachable nor not heard from
//   targetFor({...})                      a new plate's target, by the rule
//   defaultNozzle(target, {...})          the nozzle chosen whenever the target is set
//   sliceKey({printer, nozzle_flow})      the key of a printer type and nozzle in a plate's slices
import { nozzlesOf, printerTypeAndNozzle, sameDiameter } from './printer-type.js';
import { kindOf } from './printer-kind.js';
import { stateOf } from './printer-model.js';

// The printer object's `model_standing` values (other Bambu Lab models' details, "The printer
// object"); only the first two are supported.
export const MODEL_STANDINGS = new Set(['seen', 'believed', 'slicing_only', 'two_nozzles', 'not_in_catalog', 'model_not_known']);
const SUPPORTED_STANDINGS = new Set(['seen', 'believed']);

// supported(printer, catalogPrinters): `model_standing` seen or believed, and `model` a printer
// type the catalog holds and offers at least one nozzle for. The fitted nozzle never matters.
export function supported(printer, catalogPrinters) {
  if (!printer || typeof printer !== 'object') return false;
  return SUPPORTED_STANDINGS.has(printer.model_standing) && nozzlesOf(catalogPrinters, printer.model).length > 0;
}

// Every `state` a printer object can hold (printer-model.js's PRINTER_STATES, a front server of
// before's `heating` and `failed` among them), to the row it reads as in the printer choice:
//   free           Free
//   printing       Printing, with the built word of the state (Send off)
//   not_connected  Not connected (Send off)
//   waiting        the grey dot and "…", "Waiting to hear from <name>." (Send off; counted neither
//                  free nor connected)
//   not_understood the grey dot and "?" (Send off)
//   null           no_printer, which never reaches the list
// A printer whose `nozzle` is null reads `nozzle_not_known` before any of these (Send off; the
// icon counts it as not free).
export const CHOICE_STATES = Object.freeze({
  free: 'free', failed: 'free',
  sending: 'printing', starting: 'printing', preparing: 'printing', heating: 'printing', printing: 'printing',
  waiting_for_person: 'printing',
  offline: 'not_connected', unreachable: 'not_connected',
  not_heard_from: 'waiting',
  not_understood: 'not_understood',
  no_printer: null,
});

export function choiceStateOf(printer) {
  if (!Object.hasOwn(CHOICE_STATES, printer.state)) throw new Error(`a printer state the printer choice does not name: ${printer.state}`);
  const row = CHOICE_STATES[stateOf(printer)];
  if (row !== null && printer.nozzle == null) return 'nozzle_not_known';
  return row;
}

const NOT_CONNECTED = new Set(['offline', 'unreachable', 'not_heard_from', 'no_printer']);
export const isConnected = (printer) => !NOT_CONNECTED.has(printer.state);

// Names compared after case folding, then by id so that the order never depends on the list's.
const folded = (name) => String(name ?? '').normalize('NFKC').toLowerCase();
const byName = (a, b) => {
  const x = folded(a.name);
  const y = folded(b.name);
  if (x !== y) return x < y ? -1 : 1;
  return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
};

// The built-in default's target: the H2S with the 0.6 mm High Flow nozzle.
export const BUILT_IN_TARGET = Object.freeze({ printer_type: Object.freeze({ printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' }) });
const BUILT_IN_NOZZLE = Object.freeze({ diameter_mm: 0.6, flow: 'high_flow' });

const catalogRow = (catalogPrinters, type) => (Array.isArray(catalogPrinters)
  ? catalogPrinters.find((p) => p && p.name === type.printer && p.nozzle_flow === type.nozzle_flow) ?? null
  : null);
const printerTarget = (p) => ({ printer: p.id, name: p.name });

// targetFor({configurations, printers, downloadPrinters, lastPrinters, catalogPrinters}): where new
// parts start, {target, group}, `group` the id of the target's configuration. The first that holds,
// every printer that is not supported skipped at every step: (1) the first of `lastPrinters` (the
// printer of the user's last accepted send; from a browser's own records of before, one for each
// configuration) still listed; (2) the first connected printer, in the configurations' order and by
// name; (3) the first printer, in the same order; (4) the first printer type for download the
// catalog offers, in the configurations' order and each one's own; (5) BUILT_IN_TARGET, in the
// first configuration. The target is {printer: <id>, name} or {printer_type: {printer, nozzle_flow}}.
export function targetFor({ configurations = [], printers = [], downloadPrinters = [], lastPrinters = [], catalogPrinters = [] } = {}) {
  const place = (item) => { const at = configurations.findIndex((c) => c.id === item.configuration); return at === -1 ? configurations.length : at; };
  const inOrder = (a, b) => place(a) - place(b);
  const starts = (target, group) => ({ target, group: group ?? configurations[0]?.id ?? null });
  const usable = (Array.isArray(printers) ? printers : []).filter((p) => supported(p, catalogPrinters))
    .sort((a, b) => inOrder(a, b) || byName(a, b));
  const last = lastPrinters.map((id) => usable.find((p) => p.id === id)).find(Boolean);
  const printer = last ?? usable.find((p) => isConnected(p)) ?? usable[0];
  if (printer) return starts(printerTarget(printer), printer.configuration);
  const download = (Array.isArray(downloadPrinters) ? [...downloadPrinters] : []).filter(Boolean).sort(inOrder).find((type) => {
    const row = catalogRow(catalogPrinters, type);
    return row && row.offered !== false;
  });
  if (download) return starts({ printer_type: { printer: download.printer, nozzle_flow: download.nozzle_flow } }, download.configuration);
  return starts(BUILT_IN_TARGET);
}

const asStandard = (nozzle) => ({ diameter_mm: nozzle.diameter_mm, flow: nozzle.flow ?? 'standard' });
const held = (catalogPrinters, model, nozzle) => nozzle && !('reason' in printerTypeAndNozzle(catalogPrinters, model, nozzle));

// fittedAmong(printer, nozzles): the fitted nozzle, a flow not reported read as standard. A Prusa's
// PrusaLink never tells the flow: its fitted nozzle is the one of its size among `nozzles`, standard first.
export function fittedAmong(printer, nozzles) {
  const { diameter_mm, flow } = printer.nozzle;
  if (flow != null || kindOf(printer) !== 'prusa') return asStandard(printer.nozzle);
  const sized = nozzles.filter((n) => sameDiameter(n.diameter_mm, diameter_mm)).map(asStandard);
  return sized.find((n) => n.flow === 'standard') ?? sized[0] ?? asStandard(printer.nozzle);
}

// defaultNozzle(target, {printers, catalogPrinters}): the nozzle chosen, {diameter_mm, flow}, set
// whenever the target is. For a printer: its fitted nozzle when the catalog holds it for its
// printer type (`fittedAmong`), connected or not; else the first of its `nozzles`
// the catalog holds; else the first of the catalog's nozzles for its printer type. For a printer
// type for download, its entry's nozzle; for the built-in default, 0.6 mm High Flow. Null for a
// target printer no longer listed.
export function defaultNozzle(target, { printers = [], catalogPrinters = [] } = {}) {
  if (target && target.printer_type) {
    if (target.printer_type.printer === BUILT_IN_TARGET.printer_type.printer
      && target.printer_type.nozzle_flow === BUILT_IN_TARGET.printer_type.nozzle_flow) return { ...BUILT_IN_NOZZLE };
    const row = catalogRow(catalogPrinters, target.printer_type);
    return row ? { diameter_mm: row.nozzle_diameter_mm, flow: row.nozzle_flow } : null;
  }
  const p = (Array.isArray(printers) ? printers : []).find((x) => x && x.id === target?.printer);
  if (!p) return null;
  const nozzles = (Array.isArray(p.nozzles) ? p.nozzles : []).filter((n) => held(catalogPrinters, p.model, n));
  if (p.nozzle && held(catalogPrinters, p.model, p.nozzle)) return fittedAmong(p, nozzles);
  const [listed] = nozzles;
  if (listed) return asStandard(listed);
  return nozzlesOf(catalogPrinters, p.model)[0] ?? null;
}

// The key of a printer type and nozzle, as the stored plate's `slices` keys its slice ids.
export const sliceKey = ({ printer, nozzle_flow }) => `${printer}|${nozzle_flow}`;
