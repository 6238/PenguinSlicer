// The plate's target and the nozzle chosen (several printers' details, "Which printer a plate
// starts on (the wizard)"): what the parts are laid out and sliced for. The rule itself, the nozzle
// chosen by default and `supported` are printer-choice.js's and the mapping to a printer type and
// nozzle printer-type.js's; this module keeps a plate's target in step with them:
//
//   targetLabel, nozzleWords      the words the summary and the menus show
//   sliceForOf                    a target and nozzle to the pair {printer, nozzle_flow} sliced for
//   targetHolds, settleTarget     whether a plate keeps its target, and where it falls when not
//   goneSentence                  the Layout step's sentence when the target went
//   filamentFits                  whether a catalog filament fits a printer type and nozzle
//   createPlateTarget             the store's plate target kept in step with the browser's storage
//
// A target is {printer: <id>, name, model} (the name it last showed and its model, so that a stored
// plate knows what it is sliced for before the printers list is read) or {printer_type: {printer,
// nozzle_flow}}, a printer type for download or, with no supported printer, any printer type
// PenguinSlicer slices for (the built-in default's among them). The nozzle chosen is
// {diameter_mm, flow}.
import { configurationComing, configurationOf } from './configurations.js';
import { defaultNozzle, supported, targetFor } from './printer-choice.js';
import { DIAMETER_TOLERANCE_MM, nozzlesOf, printerTypeAndNozzle } from './printer-type.js';
import { FLOW_WORDS, TARGET_GONE_LAID_OUT, TARGET_REMOVED_LAID_OUT } from './sentences/settings-sentences.js';

const list = (v) => (Array.isArray(v) ? v.filter((x) => x && typeof x === 'object') : []);
const sameDiameter = (a, b) => Number.isFinite(a) && Number.isFinite(b) && Math.abs(a - b) <= DIAMETER_TOLERANCE_MM + 1e-9;

// The catalog's row of a printer type and nozzle, {printer, nozzle_flow}, or null.
export const catalogRowOf = (catalogPrinters, type) => (type
  ? list(catalogPrinters).find((p) => p.name === type.printer && p.nozzle_flow === type.nozzle_flow) ?? null
  : null);

// A nozzle's flow as it is sliced: standard for a 0.2 mm nozzle and for one whose flow is not known.
export const flowOf = (nozzle) => (sameDiameter(nozzle.diameter_mm, 0.2) || nozzle.flow == null ? 'standard' : nozzle.flow);
export const sameNozzle = (a, b) => Boolean(a && b) && sameDiameter(a.diameter_mm, b.diameter_mm) && flowOf(a) === flowOf(b);
export const sizeWords = (diameter) => String(Number(Number(diameter).toFixed(2)));
// "0.6 mm High Flow", "0.4 mm standard", "0.2 mm standard".
export const nozzleWords = (nozzle) => `${sizeWords(nozzle.diameter_mm)} mm ${FLOW_WORDS[flowOf(nozzle)]}`;

const listed = (target, printers) => (target && target.printer ? list(printers).find((p) => p.id === target.printer) ?? null : null);

// The target's model, Orca's form ("Bambu Lab H2S"), or null.
export function modelOf(target, { printers = [], catalogPrinters = [] } = {}) {
  if (!target) return null;
  if (target.printer_type) return catalogRowOf(catalogPrinters, target.printer_type)?.model ?? null;
  return listed(target, printers)?.model ?? target.model ?? null;
}

// The target's name as the summary and the menus show it: a printer's name, or the printer type's
// model ("Bambu Lab X1 Carbon").
export function targetLabel(target, { printers = [], catalogPrinters = [] } = {}) {
  if (!target) return '';
  if (target.printer_type) return catalogRowOf(catalogPrinters, target.printer_type)?.model ?? target.printer_type.printer;
  return listed(target, printers)?.name ?? target.name ?? '';
}

// sliceForOf(target, nozzle, {printers, catalogPrinters}): the printer type and nozzle the parts
// are sliced for, {printer, nozzle_flow}, or {reason} (printer-type.js's reasons).
export function sliceForOf(target, nozzle, ctx = {}) {
  return printerTypeAndNozzle(ctx.catalogPrinters ?? [], modelOf(target, ctx), nozzle);
}

const usableOf = (printers, catalogPrinters) => list(printers).filter((p) => supported(p, catalogPrinters));
const downloadModels = (downloadPrinters, catalogPrinters) => list(downloadPrinters)
  .map((d) => catalogRowOf(catalogPrinters, d)).filter((row) => row && row.offered !== false).map((row) => row.model);

// Whether a plate keeps its target: a printer still listed and supported; a printer type offered by
// the catalog that is for download in the plate's configuration, `group`, or, while the user has no
// supported printer anywhere, any printer type PenguinSlicer slices for. `lost`: the user no longer
// has the plate's configuration, and a printer type of it goes with it.
export function targetHolds(target, { printers = [], downloadPrinters = [], catalogPrinters = [], group, lost = false } = {}) {
  if (!target) return false;
  const usable = usableOf(printers, catalogPrinters);
  if (target.printer) return usable.some((p) => p.id === target.printer);
  if (!target.printer_type || lost) return false;
  const row = catalogRowOf(catalogPrinters, target.printer_type);
  if (!row || row.offered === false || nozzlesOf(catalogPrinters, row.model).length === 0) return false;
  const own = list(downloadPrinters).filter((d) => configurationOf(d, group) === group);
  return usable.length === 0 || downloadModels(own, catalogPrinters).includes(row.model);
}

// A printer target as stored: its id, with the name and model it shows now.
export const printerTargetOf = (printer) => ({ printer: printer.id, name: printer.name, model: printer.model ?? null });

function fullTarget(target, printers) {
  if (!target || target.printer_type) return target;
  const p = listed(target, printers);
  return p ? printerTargetOf(p) : target;
}

// settleTarget({stored: {target, nozzle, preselected}, configurations, group, lost, printers,
// downloadPrinters, catalogPrinters, lastPrinters, removed}) is {target, nozzle, preselected, group,
// gone}, `group` the id of the configuration the target is of (a printer's own; a printer type's is
// the plate's, `group`, while it holds): the stored target while it holds,
// with its nozzle chosen while the target offers it and the nozzle was not preselected; a
// preselected nozzle (`preselected` true: set by the nozzle chosen by default and not picked by the
// user since) is the target's nozzle chosen by default as the printers list stands now, so that it
// follows the target printer's report of its fitted nozzle as it arrives or changes; a nozzle the
// target does not offer gives way to the nozzle chosen by default. Otherwise the rule's target and
// its nozzle chosen by default, and `gone`, {name, by} (by null when nobody is named), when a stored
// printer went or a stored printer type is no longer offered. Every nozzle chosen by default comes
// back `preselected` true.
export function settleTarget({
  stored = {}, configurations = [], group = null, lost = false, printers = [], downloadPrinters = [], catalogPrinters = [], lastPrinters = [], removed = [],
} = {}) {
  const ctx = { printers, catalogPrinters };
  if (targetHolds(stored.target, { printers, downloadPrinters, catalogPrinters, group, lost })) {
    const target = fullTarget(stored.target, printers);
    const own = target.printer ? configurationOf(listed(target, printers), group) : group;
    const keep = stored.preselected !== true && stored.nozzle && !('reason' in sliceForOf(target, stored.nozzle, ctx));
    return keep
      ? { target, nozzle: stored.nozzle, preselected: false, group: own, gone: null }
      : { target, nozzle: defaultNozzle(target, ctx), preselected: true, group: own, gone: null };
  }
  const chosen = targetFor({ configurations, printers, downloadPrinters, lastPrinters, catalogPrinters });
  const target = fullTarget(chosen.target, printers);
  return {
    target, nozzle: defaultNozzle(target, ctx), preselected: true, group: chosen.group ?? group, gone: goneOf(stored.target, { removed, catalogPrinters, lost }),
  };
}

function goneOf(target, { removed, catalogPrinters, lost = false }) {
  if (!target) return null;
  if (target.printer) {
    const entry = list(removed).find((r) => r.printer === target.printer);
    const by = entry && entry.by ? (entry.by.you ? 'You' : entry.by.name ?? null) : null;
    return { name: (entry && entry.name) || target.name || '', by };
  }
  const row = target.printer_type ? catalogRowOf(catalogPrinters, target.printer_type) : null;
  if (row && row.offered !== false && !lost) return null;
  return { name: row ? row.model : target.printer_type?.printer ?? '', by: null };
}

// The Layout step's sentence when the plate's target went before a slice.
export const goneSentence = (gone, next) => (gone.by ? TARGET_REMOVED_LAID_OUT(gone.by, gone.name, next) : TARGET_GONE_LAID_OUT(gone.name, next));

// Whether the catalog entries answer says a catalog filament fits a printer type and nozzle.
export function filamentFits(entries, alias, sliceFor) {
  if (!entries || !sliceFor || !sliceFor.printer) return false;
  const filament = list(entries.filaments).find((f) => f.alias === alias);
  return Boolean(filament) && list(filament.profiles)
    .some((p) => list(p.fits).some((fit) => fit.printer === sliceFor.printer && fit.nozzle_flow === sliceFor.nozzle_flow));
}

// Whether the entries answer lists a catalog filament as lost.
export const filamentLost = (entries, alias) => Boolean(entries && entries.lost && Array.isArray(entries.lost.filaments) && entries.lost.filaments.includes(alias));

const json = (v) => JSON.stringify(v ?? null);

// What the rule reads from the store. The printers and the types for download are those of every
// configuration the user has, each type for download with its `configuration`; until GET
// /api/configurations has answered, and against a front server of before, the configuration held
// gives its own alone.
export function contextOf(state) {
  const table = state.settingsTable;
  const configurations = list(state.configurations);
  const has = (item) => configurations.length === 0 || configurations.some((c) => c.id === configurationOf(item, state.group));
  const held = state.configuration ? list(state.configuration.download_printers).map((d) => ({ ...d, configuration: state.configurationOf ?? state.group })) : [];
  return {
    configurations,
    group: state.group ?? null,
    lastPrinters: state.lastPrinters ?? [],
    printers: state.printers ? list(state.printers.printers).filter(has) : [],
    known: Boolean(state.printers),
    removed: state.printers ? list(state.printers.removed) : [],
    downloadPrinters: (state.downloadPrinters ? list(state.downloadPrinters) : held).filter(has),
    downloadsKnown: Boolean(state.downloadPrinters || (state.configuration && !configurationComing(state))),
    catalogPrinters: table && table.catalog ? list(table.catalog.printers) : [],
  };
}

// createPlateTarget({store, storage}) keeps the store's `plate.target`, `plate.nozzle`,
// `plate.sliceFor` and `plate.targetGone`, and with them its `group`, in step with the tab's stored
// plate and the rule:
//   - when the tab's plate is taken up (a page opening, or a new plate), its stored target and
//     nozzle;
//   - once the printers list, the types for download and the table are read: a target that no longer
//     holds falls back by the rule (with `targetGone` when it went), a plate with none takes the
//     rule's, both written to the stored plate; before the printers list, a plate with none shows the
//     rule's target over no printers in the configuration in use, written nowhere;
//   - `group`, the configuration in use, is the target's: the target printer's own, or the one a
//     printer type is for download in. It changes in one change of the store with the target and is
//     written to the stored plate with it. A configuration the user no longer has gives way at once;
//   - a target or nozzle the user chooses (written into the store by a step, with `group`) is
//     written to the stored plate;
//   - `plate.nozzlePreselected` (the stored plate's `nozzle_preselected`) is true while the nozzle
//     chosen is the one chosen by default and the user has not picked one since; such a nozzle
//     follows the target printer's fitted nozzle at each read of the printers list, as it would
//     have been had the report come first (settleTarget). A step that writes a nozzle the user
//     picked writes `nozzlePreselected: false` with it; one that changes the target to a printer
//     the Settings step lists writes `true`;
//   - `sliceFor`, the printer type and nozzle sliced for, null until the table is read or when the
//     target gives none.
export function createPlateTarget({ store, storage }) {
  let plateId = null;
  let written = null;
  let busy = false;
  // whether the plate's own configuration is one the user no longer has, until the rule has run
  let lost = false;
  // the target (and nozzle) shown before the printers list by the rule over no printers, written
  // nowhere: never taken as the plate's own once the list is known (unit 2J2)
  let provisional = null;

  function step() {
    if (busy) return;
    const state = store.get();
    if (!state.plateId) return;
    busy = true;
    try {
      const patch = {};
      const ctx = contextOf(state);
      const has = (id) => ctx.configurations.length === 0 || ctx.configurations.some((c) => c.id === id);
      let { group } = ctx;
      let { target, nozzle } = state.plate;
      let preselected = state.plate.nozzlePreselected === true;
      let gone = state.plate.targetGone ?? null;
      if (state.plateId !== plateId) {
        plateId = state.plateId;
        const stored = storage.plateTarget();
        target = stored.target;
        nozzle = stored.nozzle;
        // a plate stored before the mark was kept has none: its nozzle is kept, as it was then
        preselected = stored.nozzle_preselected === true;
        written = json({ target, nozzle, preselected, group: stored.group ?? group });
        lost = stored.group != null && !has(stored.group);
        gone = null;
        provisional = null;
      }
      if (!has(group)) lost = true;
      if (ctx.catalogPrinters.length) {
        // a printer type, the plate's or the rule's, is settled once those for download are known
        const typed = Boolean(target && target.printer_type && provisional !== json({ target, nozzle })) || usableOf(ctx.printers, ctx.catalogPrinters).length === 0;
        if (ctx.known && (ctx.downloadsKnown || !typed)) {
          const shownOnly = provisional !== null && provisional === json({ target, nozzle });
          provisional = null;
          const stored = shownOnly ? { target: null, nozzle: null } : { target, nozzle, preselected };
          const settled = settleTarget({ ...ctx, stored, lost });
          lost = false;
          if (settled.gone) gone = settled.gone;
          ({ target, nozzle, preselected, group } = settled);
          if (json({ target, nozzle, preselected, group }) !== written) {
            written = json({ target, nozzle, preselected, group });
            storage.setPlateTarget({ target, nozzle, nozzle_preselected: preselected, group });
          }
        } else if (!target) {
          const downloadPrinters = ctx.downloadPrinters.filter((d) => d.configuration === group);
          ({ target } = targetFor({ downloadPrinters, catalogPrinters: ctx.catalogPrinters }));
          nozzle = defaultNozzle(target, ctx);
          preselected = true;
          provisional = json({ target, nozzle });
        }
      }
      if (!has(group)) group = ctx.configurations[0].id;
      const pair = target && nozzle ? sliceForOf(target, nozzle, ctx) : null;
      const sliceFor = pair && !('reason' in pair) ? pair : null;
      if (json(target) !== json(state.plate.target)) patch.target = target ?? null;
      if (json(nozzle) !== json(state.plate.nozzle)) patch.nozzle = nozzle ?? null;
      if (preselected !== state.plate.nozzlePreselected) patch.nozzlePreselected = preselected;
      if (json(sliceFor) !== json(state.plate.sliceFor)) patch.sliceFor = sliceFor;
      if (json(gone) !== json(state.plate.targetGone)) patch.targetGone = gone;
      if (group !== ctx.group) store.set({ group, plate: patch });
      else if (Object.keys(patch).length) store.set({ plate: patch });
    } finally {
      busy = false;
    }
  }

  store.subscribe((state, before) => {
    if (state.plateId !== before.plateId || state.group !== before.group || state.printers !== before.printers
      || state.configurations !== before.configurations || state.downloadPrinters !== before.downloadPrinters
      || state.configuration !== before.configuration || state.settingsTable !== before.settingsTable
      || json(state.plate.target) !== json(before.plate.target) || json(state.plate.nozzle) !== json(before.plate.nozzle)
      || state.plate.nozzlePreselected !== before.plate.nozzlePreselected) step();
  });
  step();
  return { step };
}
