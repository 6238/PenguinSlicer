// A configuration, its filaments and its profiles as a tool gives them, worked out by the code that
// fills the page's Settings step (src/configuration.js, src/settings.js). Shared by see_printers,
// see_filaments, save_filament and save_profile, so that a profile reads the same wherever it is seen.
//
//   settingsTableOf(call)        the table of settings: the one the page's store holds, else read
//   configurationOf(call, given) {id, name, matched} of the configuration named by id or by name
//   readPrinters(call, {slice, again})
//                                the printers list over every configuration, with `answeredAt`: the one
//                                this call was opened with, read again for a slice or with `again`
//   typeAndNozzleOf(printer, catalogPrinters)
//                                {nozzle, type}: the nozzle a printer is worked out for, the one fitted,
//                                else the first listed; `type` its {printer, nozzle_flow}, or null
//   readFilaments(call, {configuration, read, table, type})
//                                {read, entries, table, resolved, type}: the configuration worked out
//                                for a printer type and nozzle; `read` when it was read already
//   filamentFacts(filament, at)  {id, name, material, fits, profiles}; `at` is readFilaments' answer
//   profileFacts(profile, at)    one profile of it
//   isoOf(ms, offsetMin)         a time with the person's offset
//   refuse(report, more), named(kind, found)
//                                throw the refusal of a request, and of a name that fits none or several
import { createConfigSaving } from '../src/config/saving.js';
import { entryOf, valueWords } from '../src/config/profile-changes.js';
import { DEFAULT_TARGET, entriesProblem, entriesRequest, resolveConfiguration, settingsTableProblem, tableView } from '../src/configuration.js';
import { configurationOf as configurationNamed } from '../src/configurations.js';
import { changeName } from '../src/panel/advanced-rules.js';
import { filamentFits } from '../src/plate-target.js';
import { defaultNozzle } from '../src/printer-choice.js';
import { isPrintersList, withAdds } from '../src/printer.js';
import { printerTypeAndNozzle } from '../src/printer-type.js';
import { adhesionOf } from '../src/bed-adhesion.js';
import { badAnswer } from '../src/sentences.js';
import { ambiguousName, noSuchName } from '../src/sentences/tool-sentences.js';
import { QUICK, formatValue, profileValues, quickMenu } from '../src/settings.js';
import { ToolRefusal } from './refusal.js';
import { findNamed } from './words.js';

const TABLE_PATH = '/api/settings-table?format=2';
const ENTRIES_PATH = '/api/catalog/entries';
export const PRINTERS_PATH = '/api/printers?configurations=all';
const FOUND_MAX = 50;
const ADHESION = QUICK.find((q) => q.id === 'adhesion');

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

export function refuse(report, more) { throw new ToolRefusal(report, more); }

export function named(kind, given, found) {
  if (found.item) return found.item;
  const choices = found.choices.slice(0, FOUND_MAX);
  return refuse(found.code === 'claude.ambiguous_name' ? ambiguousName(kind, given, choices) : noSuchName(kind, given, choices));
}

export function isoOf(ms, offsetMin) {
  if (!Number.isFinite(ms)) return null;
  const two = (n) => String(Math.floor(n)).padStart(2, '0');
  const ahead = -offsetMin;
  const local = new Date(ms - offsetMin * 60_000).toISOString().slice(0, 19);
  return `${local}${ahead < 0 ? '-' : '+'}${two(Math.abs(ahead) / 60)}:${two(Math.abs(ahead) % 60)}`;
}

// A request's answer, or its refusal thrown. `problem(body)` says what is wrong with an answer.
export async function answered(asking, path, problem = () => null) {
  const answer = await asking;
  if (!answer.ok) return refuse(answer.report ?? badAnswer(path, 0, ''));
  const fault = problem(answer.body);
  return fault === null ? answer.body : refuse({ ...badAnswer(path, answer.status, ''), detail: `${path}: ${fault}` });
}

export async function settingsTableOf(call) {
  const held = call.wizard.store?.get().settingsTable;
  return held ?? answered(call.wizard.api.get(TABLE_PATH), TABLE_PATH, settingsTableProblem);
}

export const configurationOf = (call, given) => named('configuration', given, findNamed(given, call.user.configurations));

export async function readPrinters(call, { slice = null, again = false } = {}) {
  const held = call.wizard.store?.get().printers;
  if (held && !held.before && !slice && !again) return held;
  const path = slice ? `${PRINTERS_PATH}&slice=${encodeURIComponent(slice)}` : PRINTERS_PATH;
  const body = await answered(call.wizard.api.get(path), PRINTERS_PATH, (b) => (isPrintersList(b) ? null : 'not the four lists'));
  const first = call.wizard.store?.get().group ?? call.user.configurations[0]?.id;
  const own = (list) => list.map((item) => ({ ...item, configuration: configurationNamed(item, first) }));
  const connectors = own(body.connectors);
  return {
    printers: withAdds(own(body.printers), connectors), connectors, additions: own(body.additions), removed: own(body.removed),
    answeredAt: call.now, slice, before: false,
  };
}

export function typeAndNozzleOf(printer, catalogPrinters) {
  const nozzle = defaultNozzle({ printer: printer.id }, { printers: [printer], catalogPrinters });
  const type = nozzle ? printerTypeAndNozzle(catalogPrinters, printer.model, nozzle) : { reason: 'nozzle_not_in_catalog' };
  return { nozzle, type: type.reason ? null : type };
}

export const savingFor = (call, more = {}) => createConfigSaving({
  api: call.wizard.api, clock: { now: () => call.now }, offsetMin: call.offsetMin, ...more,
});

export async function readFilaments(call, { configuration, read = null, table = null, type = null }) {
  const held = table ?? await settingsTableOf(call);
  let at = read;
  if (!at) {
    const got = await savingFor(call).read(configuration);
    if (!got.ok) refuse(got.report);
    at = got.read;
  }
  const target = type ?? DEFAULT_TARGET;
  const entries = await answered(call.wizard.api.post(ENTRIES_PATH, { json: entriesRequest(at.configuration, target) }), ENTRIES_PATH, entriesProblem);
  return { read: at, entries, table: tableView(held, entries), resolved: resolveConfiguration(at, entries, target), type: target };
}

const number = (v) => {
  const n = typeof v === 'string' && v.trim() !== '' ? Number(v.trim().replace(/%$/, '')) : NaN;
  return Number.isFinite(n) ? n : null;
};
// A line width may be a percentage, of the nozzle's diameter as Orca reads it.
function lineWidth(value, nozzleMm) {
  const n = number(value);
  if (n === null || n <= 0) return null;
  if (!String(value).trim().endsWith('%')) return n;
  return Number.isFinite(nozzleMm) ? Math.round(n * nozzleMm * 10) / 1000 : null;
}

export function profileFacts(profile, { table, type }) {
  const values = profile.process ? profileValues(table, profile) : {};
  const value = (name) => values[name];
  const row = table.catalog.printers.find((p) => p.name === type.printer);
  const brim = entryOf(table, ADHESION.name)?.entry ?? null;
  const adhesion = adhesionOf(value);
  const menu = quickMenu(ADHESION, brim, adhesion, adhesion);
  const pattern = values.sparse_infill_pattern;
  const changes = { ...(isObject(profile.overrides) ? profile.overrides : {}), ...(isObject(profile.filament_overrides_flows) ? profile.filament_overrides_flows : {}) };
  return {
    id: profile.id, name: profile.name, purpose: profile.purpose ?? null, layers: profile.layers,
    layer_height_mm: number(values.layer_height),
    line_width_mm: {
      outer_wall: lineWidth(values.outer_wall_line_width, row?.nozzle_diameter_mm), inner_wall: lineWidth(values.inner_wall_line_width, row?.nozzle_diameter_mm),
    },
    walls: number(values.wall_loops),
    infill_percent: number(values.sparse_infill_density),
    infill_pattern: pattern === undefined ? null : formatValue(entryOf(table, 'sparse_infill_pattern')?.entry ?? null, pattern),
    supports: values.enable_support === undefined ? null : values.enable_support === '1',
    adhesion: menu.chosen === null ? null : menu.entries.find((e) => e.value === menu.chosen).text,
    changed_settings: Object.entries(changes).map(([name, v]) => {
      const entry = entryOf(table, name)?.entry ?? null;
      return { name, label: entry ? changeName(entry, table) : name, value: valueWords(entry, v) };
    }),
  };
}

export const materialOf = (filament, entries) => entries.filaments.find((f) => f.alias === filament.catalog_filament)?.material ?? null;

export const filamentFacts = (filament, at) => ({
  id: filament.id, name: filament.name, material: materialOf(filament, at.entries),
  fits: Boolean(filamentFits(at.entries, filament.catalog_filament, at.type)),
  profiles: filament.profiles.map((p) => profileFacts(p, at)),
});

// ---- the parts of an output's schema that several tools share
const text = { type: 'string' };
export const orNull = (type, description) => ({ type: [type, 'null'], ...(description ? { description } : {}) });
const NOT_KNOWN = 'null means not known to PenguinSlicer.';
export const PROFILE_SCHEMA = {
  type: 'object',
  properties: {
    id: text, name: text, purpose: orNull('string'), layers: { type: 'string', enum: ['thin', 'medium', 'thick'] },
    layer_height_mm: orNull('number', `For the nozzle it is worked out for. ${NOT_KNOWN}`),
    line_width_mm: { type: 'object', properties: { outer_wall: orNull('number'), inner_wall: orNull('number') } },
    walls: orNull('number'), infill_percent: orNull('number'), infill_pattern: orNull('string'), supports: orNull('boolean'), adhesion: orNull('string'),
    changed_settings: { type: 'array', items: { type: 'object', properties: { name: text, label: text, value: text } } },
  },
};
export const FILAMENT_SCHEMA = {
  type: 'object',
  properties: {
    id: text, name: text, material: orNull('string'),
    fits: { type: 'boolean', description: 'Whether the filament can be used on the printer and nozzle it is worked out for.' },
    profiles: { type: 'array', items: PROFILE_SCHEMA },
  },
  required: ['id', 'name'],
};
export const LINES_SCHEMA = {
  type: 'array',
  items: {
    type: 'object',
    properties: {
      kind: { type: 'string', enum: ['ok', 'note', 'caution', 'problem'] }, text,
      fix: { type: 'object', properties: { tool: text, arguments: { type: 'object' } } },
    },
    required: ['kind', 'text'],
  },
};
export const inputOf = (properties, required = []) => ({
  $schema: 'https://json-schema.org/draft/2020-12/schema', type: 'object', properties, required, additionalProperties: false,
});
export const outputOf = (properties, required = []) => ({
  $schema: 'https://json-schema.org/draft/2020-12/schema', type: 'object', properties: { ...properties, lines: LINES_SCHEMA }, required,
});
