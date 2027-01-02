// Add a filament's search of the catalog filaments, as pure functions (the wider profile catalog's
// "In the configuration area"; its details' "What a user sees": the filtering is a pure function of
// the offered answer, the Onshape group's models and the filters). Drawn by add-filament.js.
//
//   groupScope({printers, downloadPrinters, catalogPrinters})
//       {models: [{model, printers: [names]}], builtIn, highFlow}: the printer types of the Onshape
//       group's supported printers (with their names) and of its printer types for download that
//       the catalog holds, or, with neither, the built-in default's (builtIn true); highFlow the
//       names of Orca's printer profiles on which the Onshape group has a High Flow nozzle
//   groupScopeOf(state, configuration)  the same over the store's state and the merged configuration
//   searchView(offered, {query, brand, material, printer}, scope, configuration, catalogPrinters)
//       {count, brands, materials, printers, rows: [{alias, sub, lines: [{text, amber}]}], empty}:
//       printer is 'yours', 'all' or a model; the menus as [value, words]; rows sorted by alias
//   uniqueName(alias, taken)            a new filament's name: the alias cut to 40 characters, else
//                                       with the next number free (" 2", " 3"), as the conversion
//                                       names a split filament
//   newFilaments(aliases, configuration, newId)
//                                       [{filament, line}]: each a whole filament with one profile,
//                                       Standard, its Layers Medium and no changes, and its history line
//   addLimit(configuration, ticked)     {on, reason}: whether Add is on with `ticked` boxes ticked
import { supported, BUILT_IN_TARGET } from '../../printer-choice.js';
import { printerTypeAndNozzle } from '../../printer-type.js';
import {
  ADD_FILAMENT_ALL_BRANDS, ADD_FILAMENT_ALL_MATERIALS, ADD_FILAMENT_ALL_PRINTERS, ADD_FILAMENT_AT_MOST, ADD_FILAMENT_COUNT_ALL,
  ADD_FILAMENT_COUNT_MODEL, ADD_FILAMENT_COUNT_YOURS, ADD_FILAMENT_IN_USE, ADD_FILAMENT_NO_MATCH, ADD_FILAMENT_NOT_FOR,
  ADD_FILAMENT_NOT_FOR_MODEL, ADD_FILAMENT_NOT_FOR_YOURS, ADD_FILAMENT_PROFILE_NAME, ADD_FILAMENT_PROFILE_PURPOSE, ADD_FILAMENT_SHOWN,
  ADD_FILAMENT_YOUR_PRINTERS, FILAMENTS_HIGH_FLOW_STANDARD,
} from '../../sentences/filaments-sentences.js';
import { newFilament } from '../differences.js';
import { modelOfPrinter } from '../download-types.js';
import { FILAMENTS_MAX, NAME_MAX, folded, shownName } from './filament-model.js';

const PURPOSE_MAX = 120;
const list = (v) => (Array.isArray(v) ? v.filter((x) => x !== null && x !== undefined) : []);
const byWords = (a, b) => (a < b ? -1 : (a > b ? 1 : 0));

export function groupScope({ printers = [], downloadPrinters = [], catalogPrinters = [] } = {}) {
  const models = [];
  const highFlow = new Set();
  const modelEntry = (model) => {
    let entry = models.find((m) => m.model === model);
    if (!entry) { entry = { model, printers: [] }; models.push(entry); }
    return entry;
  };
  for (const printer of list(printers)) {
    if (!supported(printer, catalogPrinters)) continue;
    modelEntry(printer.model).printers.push(printer.name);
    const nozzles = list(printer.nozzles).length ? list(printer.nozzles) : list([printer.nozzle]);
    for (const nozzle of nozzles) {
      if (nozzle.flow !== 'high_flow') continue;
      const found = printerTypeAndNozzle(catalogPrinters, printer.model, nozzle);
      if (found.printer) highFlow.add(found.printer);
    }
  }
  const held = (entry) => list(catalogPrinters).some((p) => p.name === entry.printer && p.nozzle_flow === entry.nozzle_flow);
  for (const entry of list(downloadPrinters).filter(held)) {
    modelEntry(modelOfPrinter(entry.printer, catalogPrinters));
    if (entry.nozzle_flow === 'high_flow') highFlow.add(entry.printer);
  }
  if (models.length) return { models, builtIn: false, highFlow };
  const target = BUILT_IN_TARGET.printer_type;
  return {
    models: [{ model: modelOfPrinter(target.printer, catalogPrinters), printers: [] }],
    builtIn: true,
    highFlow: new Set(target.nozzle_flow === 'high_flow' ? [target.printer] : []),
  };
}

// groupScope over the page's store state (its printers list and table of settings) and the merged
// configuration (its printer types for download).
export function groupScopeOf(state, configuration) {
  const catalogPrinters = state && state.settingsTable && state.settingsTable.catalog ? list(state.settingsTable.catalog.printers) : [];
  const printers = state && state.printers ? list(state.printers.printers) : [];
  const downloadPrinters = configuration ? list(configuration.download_printers) : [];
  return groupScope({ printers, downloadPrinters, catalogPrinters });
}

const modelsOf = (row, catalogPrinters) => new Set(list(row.profiles).flatMap((p) => list(p.fits)).map((name) => modelOfPrinter(name, catalogPrinters)));
const menu = (all, words) => [['', words], ...[...new Set(all.filter((v) => typeof v === 'string' && v))].sort(byWords).map((v) => [v, v])];

export function searchView(offered, filters, scope, configuration, catalogPrinters) {
  const rows = list(offered && offered.filaments).filter((r) => typeof r.alias === 'string');
  const yours = scope.models.map((m) => m.model);
  const chosen = filters.printer === 'all' ? null : (filters.printer === 'yours' || !filters.printer ? yours : [filters.printer]);
  const fitting = rows.filter((r) => {
    if (!chosen) return true;
    const fits = modelsOf(r, catalogPrinters);
    return chosen.some((m) => fits.has(m));
  });
  const words = String(filters.query ?? '').toLowerCase().split(/\s+/).filter(Boolean);
  const shown = fitting.filter((r) => {
    if (filters.brand && r.vendor !== filters.brand) return false;
    if (filters.material && r.material !== filters.material) return false;
    const hay = `${r.alias} ${r.vendor ?? ''} ${r.material ?? ''}`.toLowerCase();
    return words.every((w) => hay.includes(w));
  }).sort((a, b) => byWords(a.alias, b.alias));

  let count;
  if (!chosen) count = ADD_FILAMENT_COUNT_ALL(fitting.length);
  else if (filters.printer === 'yours' || !filters.printer) count = scope.builtIn ? ADD_FILAMENT_COUNT_MODEL(fitting.length, yours[0]) : ADD_FILAMENT_COUNT_YOURS(fitting.length);
  else count = ADD_FILAMENT_COUNT_MODEL(fitting.length, filters.printer);
  if (shown.length < fitting.length) count = `${count} ${ADD_FILAMENT_SHOWN(shown.length)}`;

  const filaments = list(configuration && configuration.filaments);
  const lineRows = shown.map((r) => {
    const out = [];
    const inUse = filaments.filter((f) => f.catalog_filament === r.alias).map(shownName);
    if (inUse.length) out.push({ text: ADD_FILAMENT_IN_USE(inUse), amber: false });
    const fits = modelsOf(r, catalogPrinters);
    const notFor = scope.models.filter((m) => !fits.has(m.model));
    if (notFor.length === scope.models.length) {
      if (!chosen) out.push({ text: ADD_FILAMENT_NOT_FOR_YOURS, amber: true });
    } else {
      for (const m of notFor) out.push({ text: m.printers.length ? ADD_FILAMENT_NOT_FOR(m.printers) : ADD_FILAMENT_NOT_FOR_MODEL(m.model), amber: true });
    }
    const standardOnHighFlow = list(r.profiles).some((p) => list(p.no_high_flow_form).some((name) => scope.highFlow.has(name) && list(p.fits).includes(name)));
    if (standardOnHighFlow) out.push({ text: FILAMENTS_HIGH_FLOW_STANDARD, amber: false });
    return { alias: r.alias, sub: [r.vendor, r.material].filter(Boolean).join(' · '), lines: out };
  });

  return {
    count,
    brands: menu(rows.map((r) => r.vendor), ADD_FILAMENT_ALL_BRANDS),
    materials: menu(rows.map((r) => r.material), ADD_FILAMENT_ALL_MATERIALS),
    printers: [['yours', ADD_FILAMENT_YOUR_PRINTERS], ...(scope.builtIn ? [] : yours.map((m) => [m, m])), ['all', ADD_FILAMENT_ALL_PRINTERS]],
    rows: lineRows,
    empty: lineRows.length ? null : ADD_FILAMENT_NO_MATCH,
  };
}

export function uniqueName(alias, taken) {
  const names = new Set(list(taken).map(folded));
  const base = String(alias).slice(0, NAME_MAX);
  if (!names.has(folded(base))) return base;
  for (let n = 2; ; n += 1) {
    const suffix = ` ${n}`;
    const name = `${String(alias).slice(0, NAME_MAX - suffix.length)}${suffix}`;
    if (!names.has(folded(name))) return name;
  }
}

export function newFilaments(aliases, configuration, newId) {
  const taken = list(configuration && configuration.filaments).map((f) => f.name);
  return list(aliases).map((alias) => {
    const name = uniqueName(alias, taken);
    taken.push(name);
    const filament = newFilament({
      id: newId(), name, catalogFilament: alias,
      profile: { id: newId(), name: ADD_FILAMENT_PROFILE_NAME, purpose: ADD_FILAMENT_PROFILE_PURPOSE(alias).slice(0, PURPOSE_MAX), layers: 'medium' },
    });
    return { filament, line: { what: 'filament', how: 'added', name, profiles: [ADD_FILAMENT_PROFILE_NAME] } };
  });
}

export function addLimit(configuration, ticked) {
  const held = list(configuration && configuration.filaments).length;
  if (held + ticked > FILAMENTS_MAX || held >= FILAMENTS_MAX) return { on: false, reason: ADD_FILAMENT_AT_MOST };
  return { on: ticked > 0, reason: null };
}
