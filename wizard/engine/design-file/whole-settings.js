// The settings of a whole 3MF of Bambu Studio or Orca Slicer (Metadata/project_settings.config), read
// by the import's own rules. Believed: no such file has been looked at.
//
//   readWholeSettings({text, table, api, printer})
//       resolves to {printer, nozzle_mm, filaments, settings, filament_settings, notTaken}, or null for a
//       text that is no such file. `printer` is the plate's printer type and nozzle
//       {printer, nozzle_flow}, or null: what the file holds is compared with Orca's own settings for the
//       file's printer type and nozzle when the catalog has it, else for the plate's. settings
//       [{name, label, value}] are the ones that differ. The printer's own settings are not the file's
//       to give, and are not named. Rejects with the front server's error report as `report`
import { changeName, filamentValuesPath } from '../../src/panel/advanced-rules.js';
import { OUTSIDE_NAMES } from '../../src/config/slicer-import/outside-names.js';
import { currentSettings } from '../../src/config/slicer-import/preset-names.js';
import { presetValues } from '../../src/config/slicer-import/preset-text.js';
import { filamentChanges, printChanges } from '../../src/config/slicer-import/preset-values.js';
import { WHY } from './object-settings.js';

const LISTED_MAX = 16;
const textOf = (list) => list.map((v) => v.trim().slice(0, 200));

async function answered(asking) {
  const answer = await asking;
  if (!answer.ok) throw Object.assign(new Error(answer.report.message), { report: answer.report });
  return answer.body;
}

export async function readWholeSettings({ text, table, api, printer = null }) {
  let parsed;
  try { parsed = JSON.parse(text.replace(/^\ufeff/, '')); } catch { return null; }
  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return null;
  const values = currentSettings(presetValues(parsed));
  const first = (name) => textOf(values.get(name) ?? [''])[0];
  const nozzle = Number(first('nozzle_diameter'));
  const nozzleMm = Number.isFinite(nozzle) && nozzle > 0 ? nozzle : null;
  const model = first('printer_model');
  const materials = textOf(values.get('filament_type') ?? []);
  const names = textOf(values.get('filament_settings_id') ?? []);
  const filaments = Array.from({ length: Math.min(LISTED_MAX, Math.max(names.length, materials.length)) }, (_, n) => ({ name: names[n] || null, material: materials[n] || null }));
  const out = { printer: model || first('printer_settings_id') || null, nozzle_mm: nozzleMm, filaments, settings: [], filament_settings: [], notTaken: [] };

  const rows = table.catalog?.printers ?? [];
  const named = (name) => rows.find((p) => p.name === name);
  const own = named(first('printer_settings_id')) ?? named(`${model} ${nozzleMm} nozzle`);
  const type = own ? { printer: own.name, nozzle_flow: own.nozzle_flow } : printer;
  if (!type) return out;
  // one filament's values can be compared; several filaments' stand in one list, and a plate has one filament
  const alias = names.length <= 1 && names[0] ? names[0].split(' @')[0].slice(0, 120) : null;
  const entries = await answered(api.post('/api/catalog/entries', { json: { printers: [type], filaments: alias ? [alias] : [] } }));

  const entry = new Map([...table.settings, ...table.filament_settings].map((e) => [e.name, e]));
  const held = new Set([...table.settings.map((e) => e.name), ...OUTSIDE_NAMES, 'print_extruder_variant']);
  const ofFilament = new Set([...table.filament_settings.map((e) => e.name), 'filament_extruder_variant', 'filament_type']);
  const only = (wanted) => new Map([...values].filter(([name]) => wanted.has(name)));
  const notTaken = new Map();
  const leave = (list) => { for (const { why, labels } of list) notTaken.set(why, new Set([...(notTaken.get(why) ?? []), ...labels])); };
  const list = (overrides, value = (v) => v) => Object.entries(overrides).map(([name, v]) => ({ name, label: changeName(entry.get(name), table), value: value(v) }));

  if (entries.layers[type.printer]) {
    const read = printChanges({ preset: { parent: '', values: only(held) }, table, entries, printer: type.printer, parentValues: null, parentHeight: null });
    out.settings = [...(values.has('layer_height') ? list({ layer_height: String(read.height) }) : []), ...list(read.overrides)];
    leave(read.notTaken);
  }
  const filament = entries.filaments.find((f) => f.alias === alias);
  if (filament) {
    const answer = await answered(api.get(filamentValuesPath({ alias, printer: type.printer, nozzle_flow: type.nozzle_flow })));
    const read = filamentChanges({ preset: { parent: '', values: only(ofFilament) }, table, answer, material: filament.material });
    out.filament_settings = list(read.overrides, (v) => (typeof v === 'string' ? v : v[type.nozzle_flow] ?? v.standard ?? v.high_flow));
    leave(read.notTaken);
  }
  out.notTaken = WHY.filter((why) => notTaken.has(why)).map((why) => ({ why, labels: [...notTaken.get(why)] }));
  return out;
}
