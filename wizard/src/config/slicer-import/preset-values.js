// What a preset changes, worked out against PenguinSlicer's catalog (the design of Fri 2027-01-01,
// "The values of a profile" and "What is not taken"). Pure functions over a parsed preset
// (preset-text.js), the table of settings in format 2 and the slice service's answers.
//
//   printChanges({preset, table, parentValues, parentHeight, entries, printer})
//       {layers, height, layersHeight, overrides, taken, notTaken}: a process preset as a profile.
//       The preset's whole values (its own over its parent's; for a complete preset over Orca's
//       defaults) are compared with the Orca print settings its Layers picks for `printer`, and the
//       ones that differ are the overrides. `layers` is the one of thin, medium and thick nearest to
//       its layer height, `height` and `layersHeight` the two in millimetres. parentValues and
//       parentHeight null for a complete preset
//   filamentChanges({preset, table, answer, material})
//       {overrides, taken, notTaken}: a filament preset's changes of the catalog filament's profile
//       it is based on, `answer` being GET /api/filament-values for that profile and `material` the
//       catalog filament's
// `taken` counts the settings the preset itself changes that are kept. `notTaken` is [{why, names,
// labels}], why one of NOT_TAKEN, in that order; names are the settings', labels what a user reads.
import { changeName } from '../../panel/advanced-rules.js';
import { answerValue, readSetting, sameValue, variantFlow } from '../../settings.js';
import { changesNothing, isRecord, outsideLabel, outsideReason } from './outside-names.js';
import { currentSettings } from './preset-names.js';

export const NOT_TAKEN = Object.freeze(['gcode', 'script', 'nozzle', 'high_flow', 'value', 'material', 'unknown']);
const LAYERS = ['medium', 'thin', 'thick'];
// A preset holding this many of its parent's own values holds every setting, not only its changes.
const WHOLE_AT = 20;
const WIDTH = /_line_width$|^line_width$/;

// The words older presets use for a nozzle's flow.
const flowOf = (variant) => (/big traffic$/i.test(variant) ? 'high_flow' : (/normal$/i.test(variant) ? 'standard' : variantFlow(variant)));

function collector(table) {
  const byWhy = new Map();
  return {
    add(why, name, label) {
      if (!byWhy.has(why)) byWhy.set(why, new Map());
      if (!byWhy.get(why).has(name)) byWhy.get(why).set(name, label);
    },
    setting(why, entry) {
      const label = changeName(entry, table);
      this.add(why, entry.name, WIDTH.test(entry.name) && !/width/i.test(label) ? `${label} line width` : label);
    },
    list: () => NOT_TAKEN.filter((why) => byWhy.has(why)).map((why) => ({ why, names: [...byWhy.get(why).keys()], labels: [...byWhy.get(why).values()] })),
  };
}

// The preset's names outside `entries` (the table's settings of its own kind).
function outside({ values, entries, table, whole, material, notTaken }) {
  const held = new Set(entries.map((e) => e.name));
  const other = new Map([...table.settings, ...table.filament_settings].map((e) => [e.name, e]));
  for (const [name, list] of values) {
    if (held.has(name) || isRecord(name)) continue;
    if (name === 'filament_type') {
      if (material && list[0] && list[0].toUpperCase() !== material.toUpperCase()) notTaken.add('material', name, list[0]);
      continue;
    }
    if (list.every((v) => v.trim() === '' || v === 'nil')) continue;
    const why = outsideReason(name);
    if ((whole || why !== 'unknown') && changesNothing(name, list)) continue;
    notTaken.add(why, name, other.has(name) ? changeName(other.get(name), table) : outsideLabel(name));
  }
}

function nearestLayers(height, row, heights) {
  let best = null;
  for (const layers of LAYERS) {
    const own = heights.get(row[layers]);
    if (own === undefined) continue;
    const off = Math.abs(own - height);
    if (!best || off < best.off - 1e-6) best = { layers, off, height: own };
  }
  return best;
}

const wholeOf = (entries, values, same) => entries.filter((e) => values.has(e.name) && same(e)).length >= WHOLE_AT;

export function printChanges({ preset, table, parentValues, parentHeight, entries, printer }) {
  const values = currentSettings(preset.values);
  const notTaken = collector(table);
  const flows = (values.get('print_extruder_variant') ?? []).map(flowOf);
  const standard = (list) => list[Math.max(0, flows.indexOf('standard'))] ?? list[0];
  // without a list of its flows a preset's values go by their place, as in the slicer: the standard nozzle's first
  const highFlowAt = flows.length ? flows.indexOf('high_flow') : 1;

  const row = entries.layers[printer];
  const heights = new Map(entries.processes.map((p) => [p.name, p.layer_height]));
  const ownHeight = values.has('layer_height') ? Number(standard(values.get('layer_height'))) : NaN;
  const height = Number.isFinite(ownHeight) && ownHeight > 0 ? ownHeight : (parentHeight ?? heights.get(row.medium));
  const chosen = nearestLayers(height, row, heights);
  const base = entries.process_values[row[chosen.layers]];

  const parentOf = (entry) => (parentValues ? parentValues[entry.name] : (entry.default ?? base[entry.name]));
  const whole = !parentValues || wholeOf(table.settings, values, (e) => sameValue(e, standard(values.get(e.name)), parentOf(e)));
  const overrides = {};
  let taken = 0;
  for (const entry of table.settings) {
    const { name } = entry;
    const parent = parentOf(entry);
    const own = values.get(name);
    let value = parent;
    if (own) {
      const inherited = standard(own) === 'nil';
      const read = inherited ? { ok: true, value: parent } : readSetting(entry, standard(own));
      if (read.ok) value = read.value;
      else if (!sameValue(entry, standard(own), parent)) notTaken.setting('value', entry);
      const fast = own.length > 1 ? own[highFlowAt] : undefined;
      if (read.ok && fast !== undefined && fast !== 'nil' && !sameValue(entry, fast, value)
        // a preset holding every setting holds its parent's own High Flow values too
        && (inherited || !(whole && parentValues && sameValue(entry, value, parent)))) notTaken.setting('high_flow', entry);
    }
    const changed = own !== undefined && value !== undefined && !sameValue(entry, value, parent);
    if (entry.follows_nozzle === true) {
      if (changed && name !== 'layer_height') notTaken.setting('nozzle', entry);
      continue;
    }
    if (changed) taken += 1;
    if (value !== undefined && base[name] !== undefined && !sameValue(entry, value, base[name])) overrides[name] = value;
  }
  outside({ values, entries: table.settings, table, whole, material: null, notTaken });
  return { layers: chosen.layers, height, layersHeight: chosen.height, overrides, taken, notTaken: notTaken.list() };
}

export function filamentChanges({ preset, table, answer, material }) {
  const values = currentSettings(preset.values);
  const notTaken = collector(table);
  const complete = !preset.parent;
  const presetFlows = (values.get('filament_extruder_variant') ?? []).map(flowOf);
  const parentFlows = (answer.variants ?? []).map(variantFlow);
  const first = parentFlows.find(Boolean) ?? 'standard';
  const parentAt = (name, flow) => answerValue(answer, name, flow) ?? answerValue(answer, name, first);
  const whole = complete || wholeOf(table.filament_settings, values, (e) => sameValue(e, values.get(e.name)[0], parentAt(e.name, first)));

  // the value the preset gives a setting for each flow, {flow: value}; a flow it gives none is left out
  const flowsHeld = ['standard', 'high_flow'].filter((flow) => presetFlows.includes(flow));
  function given(entry) {
    const own = values.get(entry.name);
    if (!own) {
      if (!complete || entry.default === undefined || entry.nil_allowed === true) return {};
      const flows = entry.per_variant && flowsHeld.length ? flowsHeld : [first];
      return Object.fromEntries(flows.map((flow) => [flow, entry.default]));
    }
    if (!entry.per_variant) return { [first]: own[0] };
    const out = {};
    for (const flow of ['standard', 'high_flow']) {
      const at = presetFlows.indexOf(flow);
      if (at >= 0 && own[at] !== undefined) out[flow] = own[at];
      else if (entry.nil_allowed === true && own.length === 1 && parentFlows.includes(flow)) [out[flow]] = own;
    }
    // without a list of its flows a preset changes the first of its parent's alone, as in the slicer
    return Object.keys(out).length ? out : { [first]: own[0] };
  }

  const overrides = {};
  let taken = 0;
  for (const entry of table.filament_settings) {
    const { name } = entry;
    const changed = {};
    for (const [flow, text] of Object.entries(given(entry))) {
      if (text === 'nil' && entry.nil_allowed !== true) continue;
      const read = readSetting(entry, text);
      const parent = parentAt(name, flow);
      if (!read.ok) { if (!sameValue(entry, text, parent)) notTaken.setting('value', entry); continue; }
      if (!sameValue(entry, read.value, parent)) changed[flow] = read.value;
    }
    const flows = Object.keys(changed);
    if (!flows.length) continue;
    if (values.has(name)) taken += 1;
    if (!entry.per_variant) overrides[name] = changed[flows[0]];
    // a parent with no form of its own for a High Flow nozzle has one value, which both nozzles use
    else if (!parentFlows.includes('high_flow') && !('high_flow' in changed)) overrides[name] = { standard: changed[first], high_flow: changed[first] };
    else overrides[name] = changed;
  }
  outside({ values, entries: table.filament_settings, table, whole, material, notTaken });
  return { overrides, taken, notTaken: notTaken.list() };
}
