// The presets of an import found in PenguinSlicer's catalog (the design of Fri 2027-01-01, "Finding
// what a preset is based on"): each either a row the user can add or a refusal with its reason.
//
//   findPresets({presets, api, table, models})
//       resolves to {rows, refused} or, when a request failed, {fault: report}. presets as
//       parsePreset gives them; table the table of settings in format 2; models the printer models
//       of the configuration shown, by which the printer is chosen where a preset fits several.
//       rows, in the order of the files:
//         {id, kind: 'print', file, source, parent, printer, layers, height, layersHeight, overrides, taken, notTaken}
//         {id, kind: 'filament', file, source, parent, used, alias, material, overrides, taken, notTaken, yours}
//       source being the preset's own name (its file's when it has none, `file` of the preset), yours
//       whether its parent fits one of `models`, and used the catalog's filament profile taken in
//       place of a parent that Bambu Studio names and the catalog does not, null for any other.
//       refused: [{kind, source, why, parent}], why one of REFUSED
//
// The requests are the two the page already makes: POST /api/catalog/entries (the parents by name,
// then the rows of layers of the printers chosen) and GET /api/filament-values, one for each
// filament profile a preset is based on. A complete preset needs Orca's defaults too, which the table
// of settings of a slice service of before does not hold: the page reads the table again then.
import { filamentValuesPath } from '../../panel/advanced-rules.js';
import { IMPORT_TRY_AGAIN, IMPORT_TRY_AGAIN_TODO } from '../../sentences/import-sentences.js';
import { filamentChanges, printChanges } from './preset-values.js';

export const REFUSED = Object.freeze(['printer', 'parent', 'no_parent', 'not_a_preset']);
const ENTRIES_PATH = '/api/catalog/entries';
const OFFERED_PATH = '/api/catalog/offered';
const TABLE_PATH = '/api/settings-table?format=2';
// the slice service's bounds of one request (contracts/slice-http-interface.md)
const NAMES_AT_ONCE = 100;
const PRINTERS_AT_ONCE = 100;
const NAME_MAX = 120;
const VALUES_AT_ONCE = 4;

class Failed extends Error {
  constructor(report) { super(report.message); this.report = report; }
}

const unique = (names) => [...new Set(names)].filter((n) => n && n.length <= NAME_MAX);
const pieces = (list, size) => Array.from({ length: Math.ceil(list.length / size) }, (_, n) => list.slice(n * size, (n + 1) * size));
const aliasOf = (parent) => parent.split(' @')[0];
const tryAgain = () => new Failed({ message: IMPORT_TRY_AGAIN, remedy: IMPORT_TRY_AGAIN_TODO });

// The printer models by the short names Bambu Studio puts in its filament presets' names, which end
// "@BBL X1C" or "@BBL H2S 0.2 nozzle"; with no nozzle named they are for the 0.4 mm one among others.
const BAMBU_MODELS = new Map([
  ['X1C', 'Bambu Lab X1 Carbon'], ['X1', 'Bambu Lab X1'], ['X1E', 'Bambu Lab X1E'], ['P1S', 'Bambu Lab P1S'], ['P1P', 'Bambu Lab P1P'],
  ['P2S', 'Bambu Lab P2S'], ['A1', 'Bambu Lab A1'], ['A1M', 'Bambu Lab A1 mini'], ['H2S', 'Bambu Lab H2S'],
]);
const BAMBU_PRINTER = /^ @BBL (\S+)(?: (\d\.\d) nozzle)?$/;

// The one filament profile of a catalog filament that fits the printer a parent's name names, or null
// when none or more than one does.
function inPlaceOf(parent, filament) {
  const [, model, nozzle = '0.4'] = BAMBU_PRINTER.exec(parent.slice(filament.alias.length)) ?? [];
  const printer = BAMBU_MODELS.has(model) ? `${BAMBU_MODELS.get(model)} ${nozzle} nozzle` : null;
  const fitting = filament.profiles.filter((p) => p.fits.some((f) => f.printer === printer));
  return fitting.length === 1 ? fitting[0] : null;
}

async function answered(asking) {
  const answer = await asking;
  if (!answer.ok) throw new Failed(answer.report);
  return answer.body;
}

async function namedEntries(api, processNames, aliases) {
  const names = pieces(unique(processNames), NAMES_AT_ONCE);
  const filaments = pieces(unique(aliases), NAMES_AT_ONCE);
  const found = { processes: new Map(), values: new Map(), filaments: new Map() };
  for (let n = 0; n < Math.max(names.length, filaments.length); n += 1) {
    const asked = names[n] ?? [];
    const body = await answered(api.post(ENTRIES_PATH, { json: { printers: [], filaments: filaments[n] ?? [], ...(asked.length ? { process_names: asked } : {}) } }));
    const held = new Map((body.named_processes ?? []).map((p) => [p.name, p]));
    // a name in neither list was not looked up: a front server of before this page, during a deploy
    if (asked.some((name) => !held.has(name) && !(body.lost.processes ?? []).includes(name))) {
      throw tryAgain();
    }
    for (const [name, process] of held) { found.processes.set(name, process); found.values.set(name, body.process_values[name]); }
    for (const filament of body.filaments) found.filaments.set(filament.alias, filament);
  }
  return found;
}

// The printer a process preset is for, of those it may be for: one it names itself, else one of the
// user's models, else one with a 0.4 mm nozzle, else the first by name.
function printerFor(may, preset, catalogPrinters, models) {
  const own = may.filter((p) => preset.printers.includes(p));
  const list = (own.length ? own : may).slice().sort();
  const row = (name) => catalogPrinters.find((p) => p.name === name) ?? {};
  return list.find((p) => models.includes(row(p).model)) ?? list.find((p) => row(p).nozzle_diameter_mm === 0.4) ?? list[0];
}

// The one offered catalog filament a complete filament preset names by its vendor and type: the
// only one of both, or the one named with exactly these two.
function clearFilament(preset, offered) {
  const vendor = (preset.values.get('filament_vendor')?.[0] ?? '').trim();
  const type = (preset.values.get('filament_type')?.[0] ?? '').trim();
  if (!vendor || !type) return null;
  const same = (a, b) => String(a).toLowerCase() === b.toLowerCase();
  const alike = offered.filter((f) => same(f.vendor, vendor) && same(f.material, type));
  return alike.length === 1 ? alike[0] : (alike.find((f) => same(f.alias, `${vendor} ${type}`)) ?? null);
}

export async function findPresets({ presets, api, table: held, models }) {
  let table = held;
  const catalogPrinters = table.catalog.printers;
  const modelOf = (name) => (catalogPrinters.find((p) => p.name === name) ?? {}).model;
  const refusals = new Map();
  const refuse = (preset, why) => refusals.set(preset, { kind: preset.kind, source: preset.name || preset.file, why, parent: preset.parent ?? '' });
  try {
    for (const p of presets) if (p.kind === null) refuse(p, 'not_a_preset'); else if (p.kind === 'printer') refuse(p, 'printer');
    const prints = presets.filter((p) => p.kind === 'print');
    const filaments = presets.filter((p) => p.kind === 'filament');

    const noDefaults = () => !table.settings.some((entry) => entry.default !== undefined);
    if ([...prints, ...filaments].some((p) => !p.parent) && noDefaults()) {
      table = await answered(api.get(TABLE_PATH));
      if (noDefaults()) throw tryAgain();
    }

    // the catalog filaments of complete filament presets, whose profiles the offered list names
    const aliases = new Map(filaments.filter((p) => p.parent).map((p) => [p, aliasOf(p.parent)]));
    const complete = filaments.filter((p) => !p.parent);
    if (complete.length) {
      const offered = (await answered(api.get(OFFERED_PATH))).filaments;
      for (const preset of complete) {
        const clear = clearFilament(preset, offered);
        if (clear) aliases.set(preset, clear.alias); else refuse(preset, 'no_parent');
      }
    }
    const found = await namedEntries(api, prints.map((p) => p.parent), [...aliases.values()]);

    const printers = new Map();
    for (const preset of prints) {
      const process = found.processes.get(preset.parent);
      if (preset.parent && !process) { refuse(preset, 'parent'); continue; }
      const may = process ? process.fits.map((f) => f.printer) : catalogPrinters.map((p) => p.name).filter((name) => preset.printers.includes(name));
      if (!may.length) { refuse(preset, 'no_parent'); continue; }
      printers.set(preset, printerFor([...new Set(may)], preset, catalogPrinters, models));
    }
    const entries = { layers: {}, processes: [], process_values: {} };
    for (const names of pieces(unique([...printers.values()]), PRINTERS_AT_ONCE)) {
      const flowOf = (name) => (catalogPrinters.find((p) => p.name === name) ?? { nozzle_flow: 'standard' }).nozzle_flow;
      const body = await answered(api.post(ENTRIES_PATH, { json: { printers: names.map((printer) => ({ printer, nozzle_flow: flowOf(printer) })), filaments: [] } }));
      Object.assign(entries.layers, body.layers);
      Object.assign(entries.process_values, body.process_values);
      entries.processes.push(...body.processes);
    }

    // the filament profile each filament preset is based on, and its values, asked once each
    const based = new Map();
    for (const [preset, alias] of aliases) {
      const filament = found.filaments.get(alias);
      const own = (profile) => profile.fits.some((f) => preset.printers.includes(f.printer));
      const yours = (profile) => profile.fits.some((f) => models.includes(modelOf(f.printer)));
      const list = filament ? filament.profiles : [];
      const profile = preset.parent ? (list.find((p) => p.name === preset.parent) ?? (filament && inPlaceOf(preset.parent, filament))) : (list.find(own) ?? list.find(yours) ?? list[0]);
      if (profile) based.set(preset, { filament, profile }); else refuse(preset, 'parent');
    }
    const answers = new Map();
    const waiting = unique([...based.values()].map((b) => b.profile.name));
    await Promise.all(Array.from({ length: VALUES_AT_ONCE }, async () => {
      for (let name = waiting.shift(); name !== undefined; name = waiting.shift()) {
        const { filament, profile } = [...based.values()].find((b) => b.profile.name === name);
        // a printer type and nozzle may fit two profiles of one filament: the answer names which it is of
        for (const fit of [...profile.fits.filter((f) => !f.no_high_flow_form), ...profile.fits.filter((f) => f.no_high_flow_form)]) {
          const body = await answered(api.get(filamentValuesPath({ alias: filament.alias, printer: fit.printer, nozzle_flow: fit.nozzle_flow })));
          if (body.filament_profile === name) { answers.set(name, body); break; }
        }
      }
    }));

    const rows = [];
    const refused = [];
    for (const preset of presets) {
      const row = { id: `i${rows.length}`, kind: preset.kind, file: preset.file, source: preset.name || preset.file, parent: preset.parent };
      if (printers.has(preset)) {
        const printer = printers.get(preset);
        const process = found.processes.get(preset.parent);
        rows.push({
          ...row, printer,
          ...printChanges({ preset, table, entries, printer, parentValues: process ? found.values.get(process.name) : null, parentHeight: process ? process.layer_height : null }),
        });
      } else if (based.has(preset) && answers.has(based.get(preset).profile.name)) {
        const { filament, profile } = based.get(preset);
        rows.push({
          ...row, parent: preset.parent || profile.name, used: preset.parent && preset.parent !== profile.name ? profile.name : null,
          alias: filament.alias, material: filament.material, yours: profile.fits.some((f) => models.includes(modelOf(f.printer))),
          ...filamentChanges({ preset, table, answer: answers.get(profile.name), material: filament.material }),
        });
      } else {
        if (!refusals.has(preset)) refuse(preset, 'parent');
        refused.push(refusals.get(preset));
      }
    }
    return { rows, refused };
  } catch (error) {
    if (error instanceof Failed) return { fault: error.report };
    throw error;
  }
}
