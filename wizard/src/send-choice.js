// The printer choice at the Send step, in its pure parts (several printers' details, "The printer
// choice at the Send step"; other Bambu Lab models' design, "Refusals and warnings at Send"), as
// plain data that sending.js puts together and panel/send-step.js draws, so that every case is
// tested without a browser. Each function takes what it reads as arguments and keeps nothing: the
// printers (printer objects of GET /api/printers), the catalog's printers (`catalog.printers` of the
// table of settings in format 2), the nozzle chosen, and the plate's facts the page holds.
//
//   choiceEntries, entryKey, rowOf  the printer choice's entries and the words of each row
//   nozzleLinesOf                   "Nozzle chosen: …" and the fitted nozzle under the menu
//   fittedMatches, typeOf           a fitted nozzle against the one chosen; an entry's printer type
//   changeOutcome                   what a change to another entry does (the four outcomes)
//   nozzleLineOf                    the nozzle's line in its three cases
//   freeLineOf                      the free-printer line
//   LINE_ORDER, orderedLines        the order of the step's lines, as one table
//   plateClearOf                    the plate-clear line's first words, naming the printer connector
//   signedWarningOf, guideOf        the signed-commands warning and its guide page's section
//   noPrinterLines                  the lines of no supported printer
//   targetGoneLine                  a plate's target removed, and what is chosen in its place
import { choiceStateOf, isConnected, sliceKey, supported } from './printer-choice.js';
import { forPlateOf, stateOf } from './printer-model.js';
import { DIAMETER_TOLERANCE_MM, nozzlesOf, printerTypeAndNozzle } from './printer-type.js';
import { nozzleWords, sizeWords } from './plate-target.js';
import * as S from './sentences/send-sentences.js';
import * as W from './sentences/settings-sentences.js';

const foldedName = (name) => String(name ?? '').normalize('NFKC').toLowerCase();
const byName = (a, b) => {
  const x = foldedName(a.name);
  const y = foldedName(b.name);
  if (x !== y) return x < y ? -1 : 1;
  return a.id < b.id ? -1 : (a.id > b.id ? 1 : 0);
};
const rowsOf = (catalog) => (Array.isArray(catalog) ? catalog.filter((r) => r && typeof r === 'object') : []);
const catalogRow = (catalog, type) => rowsOf(catalog).find((r) => r.name === type.printer && r.nozzle_flow === type.nozzle_flow) ?? null;
const near = (a, b) => Number.isFinite(a) && Number.isFinite(b) && Math.abs(a - b) <= DIAMETER_TOLERANCE_MM + 1e-9;
const flowOf = (n) => (near(n.diameter_mm, 0.2) ? 'standard' : n.flow);

// The supported printers by name, then the configuration's printer types for download the catalog
// offers, in the configuration's order: {printer} or {type: {printer, nozzle_flow}, model, nozzle}.
export function choiceEntries({ printers = [], downloadPrinters = [], catalog = [] } = {}) {
  const usable = (Array.isArray(printers) ? printers : []).filter((p) => supported(p, catalog)).sort(byName);
  const types = [];
  for (const d of Array.isArray(downloadPrinters) ? downloadPrinters : []) {
    const row = d && catalogRow(catalog, d);
    if (!row || row.offered === false) continue;
    types.push({ type: { printer: d.printer, nozzle_flow: d.nozzle_flow }, model: row.model, nozzle: { diameter_mm: row.nozzle_diameter_mm, flow: row.nozzle_flow } });
  }
  return [...usable.map((printer) => ({ printer })), ...types];
}

// An entry's key: `p:<printer id>`, or `d:<printer>|<nozzle_flow>` for a printer type for download.
export const entryKey = (entry) => (entry.printer ? `p:${entry.printer.id}` : `d:${sliceKey(entry.type)}`);

// The name an entry goes by in a sentence: the printer's name, or the model of a printer type.
export const entryName = (entry) => (entry.printer ? entry.printer.name : entry.model);
const entryModel = (entry) => (entry.printer ? entry.printer.model : entry.model);

// typeOf(entry, nozzle, catalog): the printer type and nozzle the entry slices for with the nozzle
// chosen, {printer, nozzle_flow}, or {reason} (printer-type.js's).
export function typeOf(entry, nozzle, catalog) {
  return printerTypeAndNozzle(catalog, entryModel(entry), nozzle);
}

// Whether a fitted nozzle is the one chosen: the same size and flow (a 0.2 mm nozzle is
// standard), or the same size alone when the printer does not report its flow.
export function fittedMatches(fitted, chosen) {
  if (!fitted || !chosen || !near(fitted.diameter_mm, chosen.diameter_mm)) return false;
  if (fitted.flow == null) return true;
  return flowOf(fitted) === flowOf(chosen);
}

// A fitted nozzle in words: its size alone when the printer does not report its flow.
const fittedWords = (n) => (n.flow == null && !near(n.diameter_mm, 0.2) ? `${sizeWords(n.diameter_mm)} mm` : nozzleWords(n));
const floorOrNull = (v) => (typeof v === 'number' && Number.isFinite(v) ? Math.floor(v) : null);

// The state's words and colour of a supported printer's row (several printers' details' states),
// in the Settings step's words.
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
      const sender = c.from_penguinslicer && c.sender ? (c.sender.you ? W.PRINTER_ROW_YOU : c.sender.name) : null;
      return [sender ? W.PRINTER_ROW_PRINTING_BY(words, sender) : words, 'blue'];
    }
    default: return [null, null];
  }
}

// rowOf(entry, {nozzle, catalog, compare, filament, filamentFits}): a row of the printer choice,
// {key, label, state, stateClass, line, disabled, title}. A printer's row: its state, and under it
// its fitted nozzle while it is connected and has reported one ("Has a … nozzle, not the …
// chosen." on the Send step, `compare`). A printer the plate's filament does not fit
// (`filamentFits(type)` gives {fits: false, sentence}) is greyed: "Not for <filament>", the
// catalog's sentence as its line. A printer type for download reads its model alone.
export function rowOf(entry, { nozzle = null, catalog = [], compare = false, filament = null, filamentFits = null } = {}) {
  const base = { key: entryKey(entry), label: entryName(entry), state: null, stateClass: null, line: null, disabled: false, title: null };
  if (!entry.printer) return base;
  const p = entry.printer;
  const type = typeOf(entry, nozzle, catalog);
  const fit = filamentFits && type.printer ? filamentFits(type) : null;
  if (fit && fit.fits === false) return { ...base, state: W.PRINTER_ROW_NOT_FOR(filament ?? ''), stateClass: 'muted', line: fit.sentence ?? null, disabled: true, title: fit.sentence ?? null };
  const [state, stateClass] = stateWords(p);
  let line = null;
  if (isConnected(p) && p.nozzle) {
    const fitted = fittedWords(p.nozzle);
    line = compare && nozzle && !fittedMatches(p.nozzle, nozzle) ? S.ROW_HAS_NOT_CHOSEN(fitted, nozzleWords(nozzle)) : W.PRINTER_HAS_NOZZLE(fitted);
  }
  return { ...base, state, stateClass, line };
}

// nozzleLinesOf(entry, nozzle): the lines under the menu, [{text, amber}]: the nozzle chosen; for a
// connected printer its fitted nozzle now (amber when it differs) or "not reported yet"; for one
// not connected the nozzle it last reported, never "now".
export function nozzleLinesOf(entry, nozzle) {
  const lines = [{ text: S.NOZZLE_CHOSEN(nozzleWords(nozzle)), amber: false }];
  const p = entry.printer;
  if (!p) return lines;
  if (isConnected(p)) {
    if (p.nozzle) lines.push({ text: S.SEND_ON_NOW(p.name, fittedWords(p.nozzle)), amber: !fittedMatches(p.nozzle, nozzle) });
    else lines.push({ text: S.SEND_ON_NOW_NOT_REPORTED(p.name), amber: false });
  } else if (p.nozzle) lines.push({ text: S.SEND_LAST_REPORTED_BY(p.name, fittedWords(p.nozzle)), amber: false });
  return lines;
}

// The plate's width and depth on a printer type, from its usable area.
function sizeOf(row) {
  const area = row && Array.isArray(row.usable_area ?? row.printable_area) ? (row.usable_area ?? row.printable_area) : [];
  const xs = area.map((v) => v[0]);
  const ys = area.map((v) => v[1]);
  return xs.length ? [Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)] : [0, 0];
}

// changeOutcome({entry, nozzle, catalog, slicedKey, checkLine, fit}): what choosing `entry` does,
// the nozzle chosen staying, {kind, outcome, line, lines?} (outcome: the page line's word):
//   same      the entry slices for the printer type and nozzle of the sliced file (`slicedKey`):
//             that file is sent (same_slice), or downloaded for a printer type (download_only)
//   no_nozzle the catalog holds no such nozzle for its printer type: Change settings
//   settings  the slice service's check refuses the profile's changes there (`checkLine`, the
//             Settings step's sentence of the refusal, settings-choice.js's): Change settings
//   layout    some instances do not fit as laid out (`fit`: {outside, total}): Lay out for
//   slice     every instance fits (or no fit was worked out): Slice for
export function changeOutcome({ entry, nozzle, catalog = [], slicedKey = null, checkLine = null, fit = null }) {
  const name = entryName(entry);
  const model = entryModel(entry);
  const type = typeOf(entry, nozzle, catalog);
  if (type.reason) {
    const noHighFlow = nozzle && flowOf(nozzle) === 'high_flow' && !nozzlesOf(catalog, model).some((n) => n.flow === 'high_flow');
    return { kind: 'no_nozzle', outcome: 'change_settings', line: noHighFlow ? S.NO_HIGH_FLOW(model, name) : S.NO_SUCH_NOZZLE(model, nozzleWords(nozzle), name) };
  }
  if (sliceKey(type) === slicedKey) return { kind: 'same', outcome: entry.printer ? 'same_slice' : 'download_only', line: null };
  if (checkLine) return { kind: 'settings', outcome: 'change_settings', line: null, lines: [checkLine] };
  if (fit && fit.outside > 0) {
    const [width, depth] = sizeOf(catalogRow(catalog, type));
    return { kind: 'layout', outcome: 'lay_out', line: S.DO_NOT_FIT(fit.outside, fit.total, name, width, depth) };
  }
  return { kind: 'slice', outcome: 'slice_again', line: entry.printer ? S.SLICED_AGAIN(name, model) : S.SLICED_AGAIN_TYPE(model) };
}

// nozzleLineOf(printer, nozzle, catalog): the nozzle's line of a connected printer whose printer
// type and nozzle chosen have a sliced file, or null: `not_reported` (Send off until it reports),
// `mismatch` (Send off until the nozzle chosen is fitted; `instead`, Slice for the fitted nozzle,
// when the catalog holds it for the printer type), or `flow_unknown` (a grey line, Send on).
export function nozzleLineOf(p, nozzle, catalog) {
  if (!p || !isConnected(p)) return null;
  const chosen = nozzleWords(nozzle);
  if (!p.nozzle) return { kind: 'not_reported', what: S.NOZZLE_NOT_REPORTED_CHECK(p.name), todo: S.NOZZLE_NOT_REPORTED_TODO, sendOff: true, instead: null };
  if (!fittedMatches(p.nozzle, nozzle)) {
    const fitted = { diameter_mm: p.nozzle.diameter_mm, flow: p.nozzle.flow ?? 'standard' };
    const held = !('reason' in printerTypeAndNozzle(catalog, p.model, fitted));
    return {
      kind: 'mismatch', what: S.FIT_THE_NOZZLE(p.name, fittedWords(p.nozzle), chosen), todo: null, sendOff: true,
      instead: held ? { nozzle: fitted, label: S.SLICE_INSTEAD(nozzleWords(fitted)) } : null,
    };
  }
  if (p.nozzle.flow == null) return { kind: 'flow_unknown', grey: S.FLOW_NOT_REPORTED(p.name, chosen), sendOff: false };
  return null;
}

// Whether a printer takes the plate as it is: its printer type and nozzle chosen are the sliced
// file's, its fitted nozzle is the one chosen, the relay's verdict refuses nothing, and the plate's
// filament fits it.
function takesAsIs(p, { nozzle, catalog, slicedKey, filamentFits }) {
  const type = typeOf({ printer: p }, nozzle, catalog);
  if (type.reason || sliceKey(type) !== slicedKey || !fittedMatches(p.nozzle, nozzle)) return false;
  const verdict = forPlateOf(p);
  if (verdict && verdict.refusal) return false;
  const fit = filamentFits ? filamentFits(type) : null;
  return !(fit && fit.fits === false);
}

// freeLineOf(chosen, printers, {nozzle, catalog, slicedKey, filamentFits}): the free-printer line,
// {printer, what, label}, when the chosen printer is not free and another of `printers` (the
// supported ones) is free and takes the plate as it is, the first such by name; else null.
export function freeLineOf(chosen, printers, context) {
  if (!chosen || stateOf(chosen) === 'free') return null;
  const other = [...printers].sort(byName).find((p) => p.id !== chosen.id && choiceStateOf(p) === 'free' && takesAsIs(p, context));
  return other ? { printer: other.id, what: S.FREE_LINE(other.name), label: S.CHOOSE(other.name) } : null;
}

// The order of the Send step's lines (several printers' details, "The order of lines"): the
// nozzle's line, a refusal (the relay's verdict on the plate), the chosen printer's state line, the
// change line, the free-printer line, the signed-commands warning, the plate-clear line (only while
// Send is on) and the nozzle's grey line.
export const LINE_ORDER = Object.freeze(['nozzle', 'refusal', 'state', 'change', 'free', 'warning', 'clear', 'grey']);
export const orderedLines = (lines) => LINE_ORDER.filter((k) => lines[k]).map((k) => lines[k]);

// The plate-clear line's first words: "Check that the plate of <printer> is clear", the printer
// connector named after the printer when the list has more than one. "plate" names the printer's
// own plate here.
export const plateClearOf = (p, connectors) => `Check that the plate of ${p.name}${connectors > 1 && p.printer_connector ? ` (printer connector ${p.printer_connector.name})` : ''} is clear`;

// The guide page's section for a model's family (the guide page "Getting a Bambu Lab printer
// ready", docs/guides/bambu-lab-printer-ready.md), or its list of models for one no family holds.
const GUIDE = '/guides/bambu-lab-printer-ready';
const FAMILIES = [
  [/^Bambu Lab H2/, 'the-h2-family-the-bambu-lab-h2s'],
  [/^Bambu Lab X1/, 'the-x1-family-the-bambu-lab-x1-carbon-x1-and-x1e'],
  [/^Bambu Lab P1/, 'the-p1-family-the-bambu-lab-p1p-and-p1s'],
  [/^Bambu Lab A1/, 'the-a1-family-the-bambu-lab-a1-and-a1-mini'],
  [/^Bambu Lab P2S/, 'the-bambu-lab-p2s'],
];
export function guideOf(model) {
  const family = typeof model === 'string' ? FAMILIES.find(([re]) => re.test(model)) : null;
  return `${GUIDE}#${family ? family[1] : 'which-models-penguinslicer-sends-to'}`;
}

// signedWarningOf(printer): the amber warning that the printer may not take commands from
// PenguinSlicer ({what, todo, link}), from its `printer_warnings`, or null. Send stays on.
export function signedWarningOf(p) {
  const w = (Array.isArray(p && p.printer_warnings) ? p.printer_warnings : [])
    .find((x) => x && x.code === 'delivery.signed_commands_possible' && typeof x.message === 'string');
  return w ? { what: w.message, todo: typeof w.remedy === 'string' ? w.remedy : null, link: { text: S.HOW_TO_CHECK, href: guideOf(p.model) } } : null;
}

// noPrinterLines(printers): the two lines under "Sliced file cannot be sent directly to printer."
// with no supported printer: the Onshape group has none, or none it has is supported.
export const noPrinterLines = (printers) => (Array.isArray(printers) && printers.length
  ? [S.CANNOT_SEND_YET, S.EACH_LINE_SAYS]
  : [S.NO_PRINTER_YET, S.NO_PRINTER_TO_ADD]);

// targetGoneLine(gone, next): the plate's target went (the store's `plate.targetGone`, {name, by},
// plate-target.js's): who removed it and what is chosen in its place, or, with nobody named, that it
// is no longer listed.
export const targetGoneLine = (gone, next) => (gone.by ? S.REMOVED_CHOSEN(gone.by, gone.name, next) : S.GONE_CHOSEN(gone.name, next));
