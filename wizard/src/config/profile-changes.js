// Reading a profile's changes (profiles an Onshape group makes for itself, details' "What a user
// sees: the wizard": a profile's screen keeps `values`, the profile's `overrides` and
// `filament_overrides` as one map, a `per_variant` value as {standard, high_flow}). Pure functions
// shared by the screens of stage 3 (unit 3A; used by 3W2's advanced settings and Save as profile,
// 3W3's profile screen and 3W1's rows), over a profile entry of the merged configuration (the
// configuration area's read, not the store's configuration, which is worked out for one flow) and
// the table of settings in format 2 (`settings` and `filament_settings`, contracts/settings-table.md).
//
//   layersWord(layers)                  "Thin", "Medium" or "Thick", or null for another word
//   entryOf(table, name)                {entry, kind: 'print' | 'filament'} or null: a setting the
//                                       table does not hold is lost to PenguinSlicer
//   isPerVariant(table, name)           whether a filament setting keeps one value for each flow
//   followsNozzle(table, name)          whether a setting follows the nozzle and the layers, never
//                                       held in a profile's overrides
//   valuesOf(profile)                   the one map of its changes: overrides, then filament_overrides
//   splitValues(values, table, profile) back into {overrides, filament_overrides}: by the table's
//                                       kind, a name the table lacks where the profile held it (a
//                                       print setting otherwise), a setting that follows the nozzle
//                                       left out
//   valueForFlow(value, flow)           one flow's value: a plain value is every flow's; null when
//                                       the value gives none for that flow
//   withFlowValue(value, flow, v)       a per-flow value with `flow` set to v (null takes it away);
//                                       null when no flow is left
//   valueWords(entry, value)            a value as the screens say it, a per-flow one flow by flow
//                                       ("230 °C on a standard nozzle, 245 °C on a High Flow nozzle")
//   heldByBuiltIn(name, value)          whether a setting the table lacks holds (each flow's) value a
//                                       profile of the built-in default holds for it (built-in-held.js):
//                                       a setting that came with PenguinSlicer, never lost
//   settingMarks(values, table)         {name: 'lost' | 'refused'}: each saved setting the table
//                                       lacks, but at a value the built-in default holds, or whose value
//                                       (each flow's) its entry refuses
//   lostSettings(profile, table)        the names marked 'lost' or 'refused' in its changes, in
//                                       order: a plate whose profile holds one is refused before it
//                                       is submitted (unit 3W2)
import { BUILT_IN_HELD } from './built-in-held.js';
import { formatValue, readInput } from '../settings.js';
import { LAYERS_WORDS, ON_HIGH_FLOW_NOZZLE, ON_STANDARD_NOZZLE } from '../sentences/profile-words-sentences.js';

export const FLOWS = Object.freeze(['standard', 'high_flow']);
const FLOW_WORDS = { standard: ON_STANDARD_NOZZLE, high_flow: ON_HIGH_FLOW_NOZZLE };
const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const list = (v) => (Array.isArray(v) ? v : []);

export const layersWord = (layers) => (Object.hasOwn(LAYERS_WORDS, layers) ? LAYERS_WORDS[layers] : null);

export function entryOf(table, name) {
  const print = list(table && table.settings).find((s) => s.name === name);
  if (print) return { entry: print, kind: 'print' };
  const filament = list(table && table.filament_settings).find((s) => s.name === name);
  return filament ? { entry: filament, kind: 'filament' } : null;
}

export function isPerVariant(table, name) {
  const found = entryOf(table, name);
  return Boolean(found && found.kind === 'filament' && found.entry.per_variant === true);
}

export function followsNozzle(table, name) {
  const found = entryOf(table, name);
  return Boolean(found && found.entry.follows_nozzle === true);
}

export function valuesOf(profile) {
  return {
    ...(profile && isObject(profile.overrides) ? profile.overrides : {}),
    ...(profile && isObject(profile.filament_overrides) ? profile.filament_overrides : {}),
  };
}

export function splitValues(values, table, profile = null) {
  const overrides = {};
  const filamentOverrides = {};
  const heldAsFilament = (name) => Boolean(profile && isObject(profile.filament_overrides) && name in profile.filament_overrides);
  for (const [name, value] of Object.entries(values)) {
    if (followsNozzle(table, name)) continue;
    const found = entryOf(table, name);
    const filament = found ? found.kind === 'filament' : heldAsFilament(name);
    (filament ? filamentOverrides : overrides)[name] = value;
  }
  return { overrides, filament_overrides: filamentOverrides };
}

export function valueForFlow(value, flow) {
  if (isObject(value)) return typeof value[flow] === 'string' ? value[flow] : null;
  return typeof value === 'string' ? value : null;
}

export function withFlowValue(value, flow, v) {
  const flows = isObject(value) ? { ...value } : {};
  if (v === null || v === undefined) delete flows[flow];
  else flows[flow] = v;
  const out = {};
  for (const f of FLOWS) if (typeof flows[f] === 'string') out[f] = flows[f];
  return Object.keys(out).length ? out : null;
}

export function valueWords(entry, value) {
  if (!isObject(value)) return formatValue(entry, value);
  return FLOWS.filter((f) => typeof value[f] === 'string').map((f) => FLOW_WORDS[f](formatValue(entry, value[f]))).join(', ');
}

export function heldByBuiltIn(name, value) {
  const held = Object.hasOwn(BUILT_IN_HELD, name) ? BUILT_IN_HELD[name] : null;
  if (!held) return false;
  const each = isObject(value) ? FLOWS.filter((f) => f in value).map((f) => value[f]) : [value];
  return each.length > 0 && each.every((v) => typeof v === 'string' && held.includes(v));
}

export function settingMarks(values, table) {
  const marks = {};
  for (const [name, value] of Object.entries(values)) {
    const found = entryOf(table, name);
    if (!found) {
      if (!heldByBuiltIn(name, value)) marks[name] = 'lost';
      continue;
    }
    const each = isObject(value) ? FLOWS.filter((f) => f in value).map((f) => value[f]) : [value];
    // ("nil", someone else's value, where the entry allows it: contracts/settings-table.md)
    const accepted = (v) => typeof v === 'string' && ((found.entry.nil_allowed === true && v === 'nil') || readInput(found.entry, v, null).ok);
    if (!each.every(accepted)) marks[name] = 'refused';
  }
  return marks;
}

export function lostSettings(profile, table) {
  return Object.keys(settingMarks(valuesOf(profile), table));
}
