// Advanced settings' rules for the Filament tab and the Settings step's line of a flow (unit 3W2;
// profiles an Onshape group makes for itself, "Advanced settings", and its details' "What a user
// sees: the wizard"), pure functions apart from their drawing (settings-step.js and
// advanced-settings.js). Unit 3W3's profile screen reuses the same rules for a profile's advanced
// settings.
//
//   variantFlow(variant), answerValue(answer, name, flow)
//                           a filament value for one flow from GET /api/filament-values' answer
//                           (settings.js's, re-exported here)
//   filamentValuesPath({alias, printer, nozzle_flow})
//                           the request's address
//   temperatureNote({entry, value, changed, profileOverrides, answer, alias})
//                           the note under a nozzle temperature the user or the profile changed,
//                           outside the profile's range (G-Flex PETG's 240) or else the catalog
//                           filament's; null otherwise, or when a bound is 0 or missing
//   typedRefusal(entry, text)
//                           a figure typed past the entry's greatest value, said as typed ("Nozzle
//                           temperature must be at most 350, not 2400."); null for anything else,
//                           which the page's own refusal (settings.js's readInput) says
//   alsoSetBy(profile, table)
//                           the filament settings a (built-in default) profile sets that the
//                           Filament tab does not offer: [{name, value}], in the profile's order
//   flowOnlyLines({profile, table, flow, nozzle, alias})
//                           the Settings step's grey lines: one for each setting kept for each flow
//                           that the profile sets for the other flow only; the profile's values for
//                           each flow are its `filament_overrides_flows` (the configuration as merged,
//                           before it is worked out for one flow), none without it
//   settingsFlowLines(state)
//                           those lines for the store's state, the nozzle chosen in words
//   tabCounts(changes, table)
//                           {print, filament}: how many of the changes each tab holds
//   settingName(entry)      a setting's whole name for a sentence: its full_label, else its label
import { catalogRowOf, contextOf, sizeWords } from '../plate-target.js';
import { answerValue, variantFlow } from '../settings.js';
import {
  ADVANCED_AT_MOST, ADVANCED_PROFILE_FLOW_ONLY, ADVANCED_TEMPERATURE_OUTSIDE, FLOW_WORDS,
} from '../sentences.js';

export { answerValue, variantFlow };

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const list = (v) => (Array.isArray(v) ? v : []);

// The two settings the temperature note is drawn under, and the two that bound it.
export const TEMPERATURE_NOTED = Object.freeze(['nozzle_temperature', 'nozzle_temperature_initial_layer']);
const RANGE = ['nozzle_temperature_range_low', 'nozzle_temperature_range_high'];
const FIGURE = /^-?[0-9]+(?:\.[0-9]+)?$/;

export const settingName = (entry) => (entry && (entry.full_label || entry.label)) || '';

export function filamentValuesPath({ alias, printer, nozzle_flow: flow }) {
  const q = (v) => encodeURIComponent(String(v));
  return `/api/filament-values?alias=${q(alias)}&printer=${q(printer)}&nozzle_flow=${q(flow)}`;
}

export function temperatureNote({ entry, value, changed, profileOverrides, answer, alias }) {
  if (!entry || !TEMPERATURE_NOTED.includes(entry.name)) return null;
  const own = isObject(profileOverrides) ? profileOverrides : {};
  if (!changed && typeof own[entry.name] !== 'string') return null;
  if (typeof value !== 'string' || !FIGURE.test(value)) return null;
  // each bound the profile's own where it holds one (only a plain value: the two are never per flow)
  const bound = (name) => {
    const v = typeof own[name] === 'string' ? own[name] : answerValue(answer, name, null);
    return typeof v === 'string' && FIGURE.test(v) && Number(v) !== 0 ? v : null;
  };
  const [low, high] = RANGE.map(bound);
  if (low === null || high === null) return null;
  const n = Number(value);
  return n < Number(low) || n > Number(high) ? ADVANCED_TEMPERATURE_OUTSIDE(value, low, high, alias) : null;
}

export function typedRefusal(entry, text) {
  if (!entry || entry.kind !== 'number' || typeof entry.max !== 'number') return null;
  const t = String(text ?? '').trim().replace(/%$/, '');
  if (!FIGURE.test(t) || Number(t) <= entry.max) return null;
  return ADVANCED_AT_MOST(settingName(entry), entry.max, t);
}

export function alsoSetBy(profile, table) {
  const offered = new Set([...list(table && table.filament_settings), ...list(table && table.settings)].map((s) => s.name));
  const own = profile && isObject(profile.filament_overrides) ? profile.filament_overrides : {};
  return Object.entries(own).filter(([name, value]) => !offered.has(name) && typeof value === 'string').map(([name, value]) => ({ name, value }));
}

export function flowOnlyLines({ profile, table, flow, nozzle, alias }) {
  const flows = profile && isObject(profile.filament_overrides_flows) ? profile.filament_overrides_flows : null;
  if (!flows || (flow !== 'standard' && flow !== 'high_flow')) return [];
  const other = flow === 'standard' ? 'high_flow' : 'standard';
  const out = [];
  for (const entry of list(table && table.filament_settings)) {
    if (entry.per_variant !== true) continue;
    const value = flows[entry.name];
    if (!isObject(value) || typeof value[other] !== 'string' || typeof value[flow] === 'string') continue;
    out.push(ADVANCED_PROFILE_FLOW_ONLY(profile.name, settingName(entry).toLowerCase(), other, nozzle, alias));
  }
  return out;
}

// The Settings step's lines of a flow for the store's state: the plate's profile in the configuration
// worked out for its printer type and nozzle, its catalog filament, and the nozzle chosen in words
// ("0.6 mm standard").
export function settingsFlowLines(state) {
  const { configuration, plate } = state;
  const filament = configuration ? list(configuration.filaments).find((f) => f.id === plate.filamentId) ?? list(configuration.filaments).find((f) => f.name === plate.filament) : null;
  const profile = filament ? list(filament.profiles).find((p) => p.id === plate.profileId) ?? list(filament.profiles).find((p) => p.name === plate.profile) : null;
  const sliceFor = plate.sliceFor ?? (profile ? { printer: profile.printer, nozzle_flow: profile.nozzle_flow } : null);
  if (!profile || !sliceFor) return [];
  const diameter = catalogRowOf(contextOf(state).catalogPrinters, sliceFor)?.nozzle_diameter_mm ?? plate.nozzle?.diameter_mm ?? null;
  if (diameter === null) return [];
  const nozzle = `${sizeWords(diameter)} mm ${FLOW_WORDS[sliceFor.nozzle_flow] ?? sliceFor.nozzle_flow}`;
  return flowOnlyLines({ profile, table: state.settingsTable, flow: sliceFor.nozzle_flow, nozzle, alias: filament.catalog_filament });
}

export function tabCounts(changes, table) {
  const print = new Set(list(table && table.settings).map((s) => s.name));
  const filament = new Set(list(table && table.filament_settings).map((s) => s.name));
  const names = Object.keys(isObject(changes) ? changes : {});
  return { print: names.filter((n) => print.has(n)).length, filament: names.filter((n) => filament.has(n) && !print.has(n)).length };
}
