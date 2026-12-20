// A profile's screen's rules (profiles an Onshape group makes for itself, "A profile's screen and its
// advanced settings"; its details' "A profile's screen", "A profile's advanced settings" and "Add a
// profile"), pure functions for unit 3W3's screens (profile-screens.js, profile-advanced.js) and the
// line of a profile's row (unit 3W1's filament-sections.js). Over a profile entry of the merged
// configuration (the configuration area's read) and the table of settings in format 2.
//
//   draftOf(profile)              the form's draft {name, purpose, layers, values, drop}: `values` the
//                                 profile's overrides and filament_overrides as one map (a per-flow
//                                 value as {standard, high_flow}), `drop` the names marked by Drop
//                                 this setting
//   draftDirty(draft, profile)    whether the form has changes not saved
//   cleanTyped(text)              typed text without control or invisible characters (typed-names.js)
//   nameProblem(name, filament, profileId), purposeProblem(purpose)
//                                 the sentence refusing a name or a purpose, or null
//   changeOf(draft, profile, table)
//                                 what one Save writes, for differences.js's changeProfile: the name,
//                                 purpose and Layers, and the two maps only when the changes moved
//   saveLine(draft, profile, filament)
//                                 the history's line a Save tells (the first that applies), or null
//   addLine(name, filament), removeLine(profile, filament)
//   changeList(draft, profile, table)
//                                 What it changes: {listed: [text], marks: [{name, kind, dropped,
//                                 text}], also: [{name, value}]}
//   rowLostLine(profile, table)   the amber line of a profile's row, or null
//   exampleTarget({printers, catalogPrinters}), exampleLine(target, profile, process)
//                                 the quiet example
//   removeQuestion(filament, profile)
//                                 Remove this profile's question, or null for the only profile
//   newProfileEntry({id, name, purpose, from})
//                                 Add a profile's entry, starting from a profile of the filament
//   createProfileValues({draft, table, base})
//                                 the values a profile's advanced settings show and change
//                                 (setting-rows.js's source), base(name, flow) being Orca's value
//
// A built-in default profile (its id of the built-in default's form) may hold settings the table
// does not offer (G-Flex PETG's filament id and vendor): PenguinSlicer ships them and the slice
// service's suite holds them, so they are listed under "Also set by", never marked lost. A profile the
// Onshape group added from one (Add a profile, Save as profile) holds them at the built-in default's
// values, which are not lost either (profile-changes.js heldByBuiltIn, the slice service's rule).
import { ADVANCED_NAME_TAKEN, ADVANCED_SETTING_LOST, ADVANCED_VALUE_REFUSED } from '../../sentences/advanced-sentences.js';
import {
  PROFILES_DROPPED, PROFILES_EXAMPLE, PROFILES_NAME_LENGTH, PROFILES_ON_DEFAULT, PROFILES_ON_PRINTER, PROFILES_PURPOSE_LENGTH,
  PROFILES_REMOVE_QUESTION, PROFILES_SETTING_LOST, PROFILES_VALUE_REFUSED,
} from '../../sentences/profiles-sentences.js';
import { DEFAULT_TARGET, sortedByName } from '../../configuration.js';
import { changeName, settingName } from '../../panel/advanced-rules.js';
import { cleanTyped, nameKey, nameLength } from '../../panel/typed-names.js';
import { nozzleWords } from '../../plate-target.js';
import { supported } from '../../printer-choice.js';
import { printerTypeAndNozzle } from '../../printer-type.js';
import { readSetting } from '../../settings.js';
import { isBuiltInId } from '../differences.js';
import { FLOWS, entryOf, followsNozzle, isPerVariant, settingMarks, splitValues, valueForFlow, valueWords, valuesOf, withFlowValue } from '../profile-changes.js';

export const NAME_MAX = 40;
export const PURPOSE_MAX = 120;
export const LAYERS = Object.freeze(['thin', 'medium', 'thick']);

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const list = (v) => (Array.isArray(v) ? v : []);

export { cleanTyped };

export function draftOf(profile) {
  return {
    name: profile.name,
    purpose: profile.purpose ?? '',
    layers: profile.layers,
    values: structuredClone(valuesOf(profile)),
    drop: [],
  };
}

// The values as one text, keys sorted at every depth, so that two maps of the same changes compare equal.
function canonical(values) {
  const sorted = (v) => (isObject(v) ? Object.fromEntries(Object.keys(v).sort().map((k) => [k, sorted(v[k])])) : v);
  return JSON.stringify(sorted(values ?? {}));
}
const valuesMoved = (draft, profile) => canonical(draft.values) !== canonical(valuesOf(profile));

export function draftDirty(draft, profile) {
  return draft.name.trim() !== profile.name || draft.purpose.trim() !== (profile.purpose ?? '') || draft.layers !== profile.layers
    || draft.drop.length > 0 || valuesMoved(draft, profile);
}

export function nameProblem(name, filament, profileId) {
  const wanted = String(name ?? '').trim();
  if (!wanted || nameLength(wanted) > NAME_MAX) return PROFILES_NAME_LENGTH;
  const taken = list(filament && filament.profiles).some((p) => p.id !== profileId && nameKey(p.name) === nameKey(wanted));
  return taken ? ADVANCED_NAME_TAKEN(filament.name, wanted) : null;
}

export function purposeProblem(purpose) {
  const wanted = String(purpose ?? '').trim();
  return !wanted || nameLength(wanted) > PURPOSE_MAX ? PROFILES_PURPOSE_LENGTH : null;
}

// The draft's values less the names dropped.
function keptValues(draft) {
  const out = structuredClone(draft.values);
  for (const name of draft.drop) delete out[name];
  return out;
}

export function changeOf(draft, profile, table) {
  const change = { name: draft.name.trim(), purpose: draft.purpose.trim(), layers: draft.layers };
  if (draft.drop.length || valuesMoved(draft, profile)) Object.assign(change, splitValues(keptValues(draft), table, profile));
  return change;
}

export function saveLine(draft, profile, filament) {
  const name = draft.name.trim();
  if (name !== profile.name) return { what: 'profile', how: 'renamed', name, old_name: profile.name, filament: filament.name };
  if (draft.purpose.trim() !== (profile.purpose ?? '')) return { what: 'profile_purpose', name, filament: filament.name };
  if (draft.layers !== profile.layers) return { what: 'profile_layers', name, filament: filament.name, value: draft.layers };
  if (draft.drop.length || valuesMoved(draft, profile)) return { what: 'profile_settings', name, filament: filament.name };
  return null;
}

export const addLine = (name, filament) => ({ what: 'profile', how: 'added', name, filament: filament.name });
export const removeLine = (profile, filament) => ({ what: 'profile', how: 'removed', name: profile.name, filament: filament.name });

// Each saved setting the table lacks or whose value it refuses, {name: kind}, less a built-in default
// profile's settings beyond the table (its "Also set by").
function marksOf(values, profile, table) {
  // (nothing is marked before the table is read)
  if (!table) return {};
  const marks = settingMarks(values, table);
  if (isBuiltInId(profile.id)) for (const name of Object.keys(marks)) if (marks[name] === 'lost') delete marks[name];
  return marks;
}
const heldAsFilament = (profile, name) => isObject(profile.filament_overrides) && name in profile.filament_overrides;

export function changeList(draft, profile, table) {
  const marked = marksOf(draft.values, profile, table);
  const listed = [];
  const marks = [];
  const also = [];
  for (const [name, value] of Object.entries(draft.values)) {
    const found = entryOf(table, name);
    if (!found && !table) { listed.push(`${name} ${valueWords(null, value)}`); continue; }
    if (!found) {
      if (marked[name]) {
        const dropped = draft.drop.includes(name);
        marks.push({ name, kind: 'lost', dropped, text: dropped ? PROFILES_DROPPED(name) : PROFILES_SETTING_LOST(name, valueWords(null, value), heldAsFilament(profile, name)) });
      } else {
        also.push({ name, value: valueWords(null, value) });
      }
      continue;
    }
    // (told apart from every other setting of the table: five read "Fan speed" alone)
    const label = changeName(found.entry, table);
    if (marked[name]) {
      const dropped = draft.drop.includes(name);
      marks.push({ name, kind: 'refused', dropped, text: dropped ? PROFILES_DROPPED(label) : PROFILES_VALUE_REFUSED(label, valueWords(found.entry, value)) });
      continue;
    }
    listed.push(`${label} ${valueWords(found.entry, value)}`);
  }
  return { listed, marks, also };
}

export function rowLostLine(profile, table) {
  const values = valuesOf(profile);
  const marked = marksOf(values, profile, table);
  const name = Object.keys(values).find((n) => marked[n]);
  if (!name) return null;
  const found = entryOf(table, name);
  if (!found) return ADVANCED_SETTING_LOST(profile.name, name);
  return ADVANCED_VALUE_REFUSED(profile.name, settingName(found.entry), valueWords(found.entry, values[name]));
}

// The printer the example is drawn on: the first supported printer by name, its fitted nozzle (else
// the first of its list that the catalog holds), as {on, printer, nozzle_flow}; else the built-in
// default's printer type and nozzle.
export function exampleTarget({ printers = [], catalogPrinters = [] } = {}) {
  for (const printer of sortedByName(list(printers).filter((p) => p && supported(p, catalogPrinters)))) {
    const nozzles = [printer.nozzle, ...list(printer.nozzles)].filter(isObject);
    for (const nozzle of nozzles) {
      const pair = printerTypeAndNozzle(catalogPrinters, printer.model, nozzle);
      if (!('reason' in pair)) return { on: PROFILES_ON_PRINTER(printer.name, nozzleWords(nozzle)), ...pair };
    }
  }
  return { on: PROFILES_ON_DEFAULT, printer: DEFAULT_TARGET.printer, nozzle_flow: DEFAULT_TARGET.nozzle_flow };
}

export const exampleLine = (target, profile, process) => (process ? PROFILES_EXAMPLE(target.on, profile, process) : null);

export function removeQuestion(filament, profile) {
  const other = list(filament.profiles).find((p) => p.id !== profile.id);
  return other ? PROFILES_REMOVE_QUESTION(profile.name, filament.name, other.name) : null;
}

export function newProfileEntry({ id, name, purpose, from }) {
  return {
    id, name, purpose, layers: from.layers ?? 'medium',
    overrides: isObject(from.overrides) ? structuredClone(from.overrides) : {},
    filament_overrides: isObject(from.filament_overrides) ? structuredClone(from.filament_overrides) : {},
  };
}

// The values a profile's advanced settings show and change, in the draft's `values`: a value the
// profile holds, else Orca's; a typed value kept as typed, even one equal to Orca's (Save as profile's
// rule); a setting kept for each flow shown as two fields, an emptied field taking that flow away;
// the settings that follow the nozzle shown read-only.
export function createProfileValues({ draft, table, base }) {
  const entry = (name) => entryOf(table, name)?.entry ?? null;
  const flowsOf = (name, value) => {
    if (isObject(value)) return value;
    // a per-flow setting held as one plain value is each flow's
    return typeof value === 'string' ? Object.fromEntries(FLOWS.map((f) => [f, value])) : {};
  };
  return {
    base,
    flows: (setting) => (isPerVariant(table, setting.name) ? [...FLOWS] : null),
    readOnly: (setting) => followsNozzle(table, setting.name),
    value(name, flow) {
      const v = draft.values[name];
      if (flow) return valueForFlow(v, flow) ?? base(name, flow) ?? undefined;
      return typeof v === 'string' ? v : base(name, undefined) ?? undefined;
    },
    isChanged(name, flow) {
      if (!(name in draft.values)) return false;
      return flow ? valueForFlow(draft.values[name], flow) !== null : true;
    },
    set(name, text, flow) {
      const e = entry(name);
      // (no row is drawn for a setting the table does not hold)
      if (!e) return { ok: false, report: null };
      if (flow && String(text ?? '').trim() === '') {
        const next = withFlowValue(flowsOf(name, draft.values[name]), flow, null);
        if (next) draft.values[name] = next; else delete draft.values[name];
        return { ok: true, value: null };
      }
      const read = readSetting(e, text, this.value(name, flow));
      if (!read.ok) return read;
      if (flow) draft.values[name] = withFlowValue(flowsOf(name, draft.values[name]), flow, read.value);
      else draft.values[name] = read.value;
      return read;
    },
    reset(name) { delete draft.values[name]; },
  };
}
