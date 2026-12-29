// The Settings step's Filament, Printer and Nozzle menus as rows, and what a choice on them writes
// into the store's plate (several printers' details, "Which printer a plate starts on (the
// wizard)", "The Settings step's menus"; the wider profile catalog's details, "What a user sees").
// Pure functions of the store's state; panel/settings-step.js draws them with the wizard's own menu
// of rows (panel/pick-menu.js). A row is {key, label, state?, stateCls?, line?, title?, disabled?}
// or {heading}.
//
// Also the page's two lines of the wider catalog: `catalog_lost_shown` (what the catalog entries
// answer lists as lost) and `printer_type_none` (a supported printer whose fitted nozzle
// PenguinSlicer cannot slice for).
import { choiceStateOf, defaultNozzle, isConnected, supported } from './printer-choice.js';
import { stateOf } from './printer-model.js';
import { nozzlesOf, printerTypeAndNozzle, sameDiameter } from './printer-type.js';
import {
  catalogRowOf, contextOf, filamentFits, filamentLost, flowOf, modelOf, nozzleWords, printerTargetOf, sameNozzle, sizeWords, sliceForOf,
  targetLabel,
} from './plate-target.js';
import {
  CANNOT_BE_PRINTED_ON, CAN_NO_LONGER_BE_SLICED, FOR_DOWNLOAD_HEADING, FOR_DOWNLOAD_NONE_SUPPORTED, FOR_DOWNLOAD_NO_PRINTER,
  NOT_FOR_THIS_PRINTER, NOZZLE_LAST_REPORTED, NOZZLE_NOT_REPORTED, NOZZLE_ON_NOW, NO_FILAMENT_FITS, ORCA_LINE, PRINTER_FIELD,
  PROFILE_NOT_ALLOWED, THICK_AS_MEDIUM, THIN_AS_MEDIUM,
  PRINTER_HAS_NOZZLE, PRINTER_ROW_FREE, PRINTER_ROW_NOT_CONNECTED, PRINTER_ROW_NOT_FOR, PRINTER_ROW_NOT_HEARD,
  PRINTER_ROW_NOT_UNDERSTOOD, PRINTER_ROW_NOZZLE_NOT_KNOWN, PRINTER_ROW_PREPARING, PRINTER_ROW_PRINTING, PRINTER_ROW_PRINTING_BY,
  PRINTER_ROW_SENDING, PRINTER_ROW_WAITING_FOR_PERSON, PRINTER_ROW_YOU, PRINTER_TYPE_FIELD,
} from './sentences/settings-sentences.js';

const folded = (name) => String(name ?? '').toUpperCase().toLowerCase();
const byName = (a, b) => (folded(a.name) < folded(b.name) ? -1 : folded(a.name) > folded(b.name) ? 1 : (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
const known = (v) => typeof v === 'number' && Number.isFinite(v);

// The key of a nozzle on the Nozzle menu: "0.6|high_flow".
export const nozzleKey = (nozzle) => (nozzle ? `${Number(nozzle.diameter_mm)}|${flowOf(nozzle)}` : '');
const printerKey = (p) => `p:${p.id}`;
const downloadKey = (d) => `d:${d.printer}|${d.nozzle_flow}`;

// The plate's filament as the configuration holds it, or null.
function plateFilament(state) {
  const { configuration, plate } = state;
  if (!configuration || !Array.isArray(configuration.filaments)) return null;
  return (plate.filamentId ? configuration.filaments.find((f) => f.id === plate.filamentId) : null)
    ?? configuration.filaments.find((f) => f.name === plate.filament) ?? null;
}

// A printer's state as its row says it, {state, stateCls}.
function rowState(p) {
  const row = choiceStateOf(p);
  if (row === 'nozzle_not_known') return { state: PRINTER_ROW_NOZZLE_NOT_KNOWN, stateCls: 'muted' };
  if (row === 'free') return { state: PRINTER_ROW_FREE, stateCls: 'green' };
  if (row === 'not_connected') return { state: PRINTER_ROW_NOT_CONNECTED, stateCls: 'muted' };
  if (row === 'waiting') return { state: PRINTER_ROW_NOT_HEARD, stateCls: 'muted' };
  if (row === 'not_understood') return { state: PRINTER_ROW_NOT_UNDERSTOOD, stateCls: 'muted' };
  const c = p.current ?? {};
  const s = stateOf(p);
  if (s === 'waiting_for_person') return { state: PRINTER_ROW_WAITING_FOR_PERSON, stateCls: 'amber' };
  if (s === 'sending') return { state: PRINTER_ROW_SENDING(known(c.sent_percent) ? Math.floor(c.sent_percent) : null), stateCls: 'blue' };
  if (s === 'preparing') return { state: PRINTER_ROW_PREPARING, stateCls: 'blue' };
  const printing = PRINTER_ROW_PRINTING(known(c.percent) ? Math.floor(c.percent) : null);
  const sender = c.from_penguinslicer && c.sender ? (c.sender.you ? PRINTER_ROW_YOU : c.sender.name) : null;
  return { state: sender ? PRINTER_ROW_PRINTING_BY(printing, sender) : printing, stateCls: 'blue' };
}

// A row greyed for the plate's filament when its catalog filament does not fit the row's printer
// type and nozzle; null when it fits (or the page cannot yet tell).
function notFor(state, target, ctx) {
  const filament = plateFilament(state);
  if (!filament || !state.catalogEntries) return null;
  const nozzle = defaultNozzle(target, ctx);
  const pair = nozzle ? sliceForOf(target, nozzle, ctx) : null;
  if (!pair || 'reason' in pair || filamentFits(state.catalogEntries, filament.catalog_filament, pair)) return null;
  return {
    state: PRINTER_ROW_NOT_FOR(filament.name), stateCls: 'muted', disabled: true,
    line: CANNOT_BE_PRINTED_ON(filament.catalog_filament, modelOf(target, ctx)),
  };
}

function printerRow(state, p, ctx) {
  const greyed = notFor(state, printerTargetOf(p), ctx);
  if (greyed) return { key: printerKey(p), label: p.name, ...greyed };
  const r = { key: printerKey(p), label: p.name, ...rowState(p) };
  if (isConnected(p) && p.nozzle) r.line = PRINTER_HAS_NOZZLE(nozzleWords(p.nozzle));
  return r;
}

// The models PenguinSlicer slices for, by name: those the catalog offers a nozzle for.
function slicedModels(catalogPrinters) {
  return [...new Set(catalogPrinters.map((r) => r.model).filter((m) => typeof m === 'string' && nozzlesOf(catalogPrinters, m).length))].sort();
}

// The Printer field: {kind: 'plain', label, text} (before the printers list, or one supported
// printer and nothing for download), {kind: 'types', label, rows, chosen, line} (no supported
// printer: Printer type, every printer type PenguinSlicer slices for) or {kind: 'menu', label,
// rows, chosen} (the printers by name, then under For download each printer type by its model).
export function printerField(state) {
  const ctx = contextOf(state);
  const { target } = state.plate;
  if (!ctx.known) return { kind: 'plain', label: PRINTER_FIELD, text: targetLabel(target, ctx) };
  const usable = ctx.printers.filter((p) => supported(p, ctx.catalogPrinters)).sort(byName);
  const downloads = ctx.downloadPrinters.filter((d) => {
    const r = catalogRowOf(ctx.catalogPrinters, d);
    return r && r.offered !== false;
  });
  if (!usable.length) {
    return {
      kind: 'types', label: PRINTER_TYPE_FIELD,
      rows: slicedModels(ctx.catalogPrinters).map((m) => ({ key: m, label: m })),
      chosen: modelOf(target, ctx),
      line: ctx.printers.length ? FOR_DOWNLOAD_NONE_SUPPORTED : FOR_DOWNLOAD_NO_PRINTER,
    };
  }
  if (usable.length === 1 && !downloads.length) return { kind: 'plain', label: PRINTER_FIELD, text: usable[0].name };
  const rows = usable.map((p) => printerRow(state, p, ctx));
  if (downloads.length) {
    rows.push({ heading: FOR_DOWNLOAD_HEADING });
    for (const d of downloads) {
      const t = { printer_type: { printer: d.printer, nozzle_flow: d.nozzle_flow } };
      rows.push({ key: downloadKey(d), label: catalogRowOf(ctx.catalogPrinters, d).model, ...(notFor(state, t, ctx) ?? {}) });
    }
  }
  // a printer type for download is one entry for each model: the target's entry is its model's
  const entry = target?.printer_type ? downloads.find((d) => catalogRowOf(ctx.catalogPrinters, d)?.model === modelOf(target, ctx)) : null;
  const chosen = target?.printer ? `p:${target.printer}` : entry ? downloadKey(entry) : null;
  return { kind: 'menu', label: PRINTER_FIELD, rows, chosen };
}

// What choosing a row of the Printer field writes into the store's plate: {target, nozzle,
// nozzlePreselected: true, targetGone: null}, the nozzle chosen by default for the new target,
// preselected again (it follows that printer's report until the user picks one); on Printer type, the nozzle
// chosen kept when the printer type offers it, else its first. Null for a key nothing lists.
export function chooseTarget(state, key) {
  const ctx = contextOf(state);
  let target = null;
  if (key.startsWith('p:')) {
    const p = ctx.printers.find((x) => x.id === key.slice(2) && supported(x, ctx.catalogPrinters));
    if (p) target = printerTargetOf(p);
  } else if (key.startsWith('d:')) {
    const d = ctx.downloadPrinters.find((x) => downloadKey(x) === key);
    if (d) target = { printer_type: { printer: d.printer, nozzle_flow: d.nozzle_flow } };
  } else if (nozzlesOf(ctx.catalogPrinters, key).length) {
    const offered = nozzlesOf(ctx.catalogPrinters, key);
    const nozzle = offered.find((n) => sameNozzle(n, state.plate.nozzle)) ?? offered[0];
    const pair = printerTypeAndNozzle(ctx.catalogPrinters, key, nozzle);
    return { target: { printer_type: { printer: pair.printer, nozzle_flow: pair.nozzle_flow } }, nozzle, targetGone: null };
  }
  if (!target) return null;
  return { target, nozzle: defaultNozzle(target, ctx), nozzlePreselected: true, targetGone: null };
}

// The Nozzle field: {rows, chosen, line}. For a printer, its nozzles in list order and the fitted
// one at the end when not among them, each the catalog holds for its printer type; the fitted one
// marked "on <name> now" (green) or "last reported by <name>" (grey, not connected), only the first
// of its size when the printer does not report its flow; `line` when the printer has not reported
// a nozzle. For a printer type, or a printer with no nozzles listed, the catalog's sizes and flows.
export function nozzleField(state) {
  const ctx = contextOf(state);
  const { target, nozzle } = state.plate;
  const model = modelOf(target, ctx);
  const held = (n) => !('reason' in printerTypeAndNozzle(ctx.catalogPrinters, model, n));
  const p = target?.printer ? ctx.printers.find((x) => x.id === target.printer) ?? null : null;
  let list = p && Array.isArray(p.nozzles) && p.nozzles.length ? p.nozzles.filter(held) : nozzlesOf(ctx.catalogPrinters, model);
  const fitted = p && p.nozzle && held(p.nozzle) ? p.nozzle : null;
  // (a fitted nozzle that does not report its flow is one of its size)
  const isFitted = (n) => (fitted.flow == null ? sameDiameter(n.diameter_mm, fitted.diameter_mm) : sameNozzle(n, fitted));
  if (fitted && !list.some(isFitted)) list = [...list, { diameter_mm: fitted.diameter_mm, flow: flowOf(fitted) }];
  const markAt = fitted ? list.findIndex(isFitted) : -1;
  const rows = list.map((n, i) => {
    const r = { key: nozzleKey(n), label: nozzleWords(n) };
    if (i === markAt) Object.assign(r, isConnected(p) ? { state: NOZZLE_ON_NOW(p.name), stateCls: 'green' } : { state: NOZZLE_LAST_REPORTED(p.name), stateCls: 'muted' });
    return r;
  });
  return { rows, chosen: nozzleKey(nozzle), line: p && !p.nozzle ? NOZZLE_NOT_REPORTED(p.name) : null };
}

// What choosing a row of the Nozzle field writes: {nozzle, nozzlePreselected: false}, the user's
// pick, which no report of the printer's changes; or null for a key it does not list.
export function chooseNozzle(state, key) {
  const row = nozzleField(state).rows.find((r) => r.key === key);
  if (!row) return null;
  const [d, flow] = key.split('|');
  return { nozzle: { diameter_mm: Number(d), flow }, nozzlePreselected: false };
}

// The Filament field: {rows, chosen, noneFits}. A lost filament greyed, "Can no longer be sliced";
// one that does not fit the printer type and nozzle sliced for greyed, "Not for this printer", its
// tooltip naming the catalog filament; `noneFits` the sentence when no filament fits.
export function filamentField(state) {
  const ctx = contextOf(state);
  const { configuration, catalogEntries: entries, plate } = state;
  const filaments = configuration && Array.isArray(configuration.filaments) ? configuration.filaments : [];
  const sliceFor = plate.sliceFor;
  const model = sliceFor ? catalogRowOf(ctx.catalogPrinters, sliceFor)?.model ?? null : null;
  let fitting = 0;
  const rows = filaments.map((f) => {
    const r = { key: f.name, label: f.name };
    if (filamentLost(entries, f.catalog_filament)) return { ...r, disabled: true, state: CAN_NO_LONGER_BE_SLICED, stateCls: 'muted' };
    if (entries && sliceFor && model && !filamentFits(entries, f.catalog_filament, sliceFor)) {
      return { ...r, disabled: true, line: NOT_FOR_THIS_PRINTER, title: CANNOT_BE_PRINTED_ON(f.catalog_filament, model) };
    }
    fitting += 1;
    return r;
  });
  const chosen = plateFilament(state)?.name ?? plate.filament ?? null;
  const noneFits = filaments.length && entries && sliceFor && model && fitting === 0 ? NO_FILAMENT_FITS(targetLabel(plate.target, ctx)) : null;
  return { rows, chosen, noneFits };
}

// The plate's profile as the configuration holds it (worked out for the printer type and nozzle),
// or null.
function plateProfile(state) {
  const filament = plateFilament(state);
  if (!filament) return null;
  const { plate } = state;
  return (plate.profileId ? filament.profiles.find((p) => p.id === plate.profileId) : null)
    ?? filament.profiles.find((p) => p.name === plate.profile) ?? null;
}

// The quiet line under Profile: the Orca print settings the profile's Layers takes for the printer
// type and nozzle, and, where the row gives that word as Medium's, that Orca has nothing thinner
// (or thicker) for the nozzle's size. Null while the profile has no Orca print settings.
export function quietLine(state) {
  const profile = plateProfile(state);
  if (!profile || !profile.process) return null;
  const sliceFor = state.plate.sliceFor ?? { printer: profile.printer, nozzle_flow: profile.nozzle_flow };
  const row = state.catalogEntries && state.catalogEntries.layers ? state.catalogEntries.layers[profile.printer ?? sliceFor.printer] : null;
  const size = sizeWords(catalogRowOf(contextOf(state).catalogPrinters, sliceFor)?.nozzle_diameter_mm ?? state.plate.nozzle?.diameter_mm ?? 0);
  const parts = [ORCA_LINE(profile.process, profile.name)];
  if (row && profile.layers === 'thin' && row.thin_as_medium) parts.push(THIN_AS_MEDIUM(size));
  if (row && profile.layers === 'thick' && row.thick_as_medium) parts.push(THICK_AS_MEDIUM(size));
  return parts.join(' ');
}

// The body of POST /api/profiles/check for the plate (contracts/wizard-front-server.md): its
// printer type and nozzle, the configuration's ids of its filament and profile and its changes,
// those the table names a filament setting as the plate's filament changes. Null while the page
// cannot ask: no printer type and nozzle, or a profile the configuration names no id for.
export function checkBody(state, changes) {
  const filament = plateFilament(state);
  const profile = plateProfile(state);
  const sliceFor = state.plate.sliceFor;
  if (!filament || !profile || !filament.id || !profile.id || !sliceFor) return null;
  const table = state.settingsTable;
  const filamentNames = new Set(table && Array.isArray(table.filament_settings) ? table.filament_settings.map((s) => s.name) : []);
  const plateOverrides = {};
  const plateFilamentOverrides = {};
  for (const [name, value] of Object.entries(changes ?? {})) (filamentNames.has(name) ? plateFilamentOverrides : plateOverrides)[name] = value;
  return {
    printer: sliceFor.printer, nozzle_flow: sliceFor.nozzle_flow, config_filament_id: filament.id, config_profile_id: profile.id,
    plate_overrides: plateOverrides, plate_filament_overrides: plateFilamentOverrides,
  };
}

// The amber line for the check's answer ({problems}), or null: the first problem past a limit of
// the printer type and nozzle, in the table's label and unit ("Structural sets Outer wall
// acceleration to 20000 mm/s². A Bambu Lab A1 takes at most 12000 mm/s². Choose another nozzle or
// profile."). A problem of no printer (a value out of the table's bounds) is the slice's own check's
// to refuse.
export function checkLine(state, answer) {
  const problems = answer && Array.isArray(answer.problems) ? answer.problems : [];
  const problem = problems.find((p) => p && typeof p.printer === 'string' && typeof p.setting === 'string');
  if (!problem) return null;
  const table = state.settingsTable;
  const entries = [...(table && Array.isArray(table.settings) ? table.settings : []), ...(table && Array.isArray(table.filament_settings) ? table.filament_settings : [])];
  const entry = entries.find((s) => s.name === problem.setting);
  const ctx = contextOf(state);
  const model = list(ctx.catalogPrinters).find((r) => r.name === problem.printer)?.model ?? problem.printer;
  const profile = plateProfile(state);
  return PROFILE_NOT_ALLOWED(profile ? profile.name : state.plate.profile, entry ? entry.label : problem.setting, problem.value, entry && entry.unit ? entry.unit : '', model, problem.limit);
}
const list = (v) => (Array.isArray(v) ? v : []);

// The page's line catalog_lost_shown's fields, or null when the entries answer lists nothing lost.
export function lostLine(state) {
  const lost = state.catalogEntries && state.catalogEntries.lost;
  const printers = lost && Array.isArray(lost.printers) ? lost.printers : [];
  const filaments = lost && Array.isArray(lost.filaments) ? lost.filaments : [];
  return printers.length || filaments.length ? { lost: { printers, filaments } } : null;
}

// The page's lines printer_type_none's fields: one for each supported printer whose fitted nozzle
// gives no printer type and nozzle.
export function typeNoneLines(state) {
  const ctx = contextOf(state);
  return ctx.printers.filter((p) => supported(p, ctx.catalogPrinters) && p.nozzle).flatMap((p) => {
    const pair = printerTypeAndNozzle(ctx.catalogPrinters, p.model, p.nozzle);
    return 'reason' in pair ? [{ printer: p.id, model: p.model, diameter_mm: p.nozzle.diameter_mm, flow: p.nozzle.flow ?? null, reason: pair.reason }] : [];
  });
}
