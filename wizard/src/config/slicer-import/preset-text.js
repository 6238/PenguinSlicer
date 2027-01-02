// One preset of Bambu Studio or Orca Slicer, read from its JSON (the design of Fri 2027-01-01,
// "Reading a preset"). The text comes from outside: every name of it is a key of a Map, never of an
// object, so a setting named __proto__ or constructor does nothing.
//
//   parsePreset(text)   {kind, name, parent, version, printers, values}: kind 'print' (a process
//                       preset), 'filament' or 'printer', or null for a text that is no preset;
//                       parent the name of the preset it is based on, '' for a complete one;
//                       printers its compatible printers; version its program's, '' when it has none
//                       of the form of one; values a Map of each setting's name to its list of values,
//                       every value as text
//   presetValues(object)  that Map alone, of a JSON object already read
const KIND_BY_ID = [['printer_settings_id', 'printer'], ['filament_settings_id', 'filament'], ['print_settings_id', 'print']];
const KIND_BY_TYPE = { process: 'print', filament: 'filament', machine: 'printer', machine_model: 'printer' };
const VERSION = /^\d{1,3}(?:\.\d{1,3}){1,3}$/;

const isScalar = (v) => typeof v === 'string' || typeof v === 'number' || typeof v === 'boolean';
const asText = (v) => (typeof v === 'boolean' ? (v ? '1' : '0') : String(v));

// The values of a preset's JSON object, or of a 3MF's whole settings, which have the same form.
export function presetValues(parsed) {
  const values = new Map();
  for (const [name, value] of Object.entries(parsed)) {
    const list = Array.isArray(value) ? value : [value];
    if (list.length && list.every(isScalar)) values.set(name, list.map(asText));
  }
  return values;
}

export function parsePreset(text) {
  let parsed;
  try { parsed = JSON.parse(text.replace(/^\ufeff/, '')); } catch { return { kind: null }; }
  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return { kind: null };
  const values = presetValues(parsed);
  const one = (name) => (values.get(name)?.[0] ?? '').trim();
  const byId = KIND_BY_ID.find(([name]) => values.has(name));
  const byType = Object.hasOwn(KIND_BY_TYPE, one('type')) ? KIND_BY_TYPE[one('type')] : null;
  const kind = byId ? byId[1] : byType;
  if (!kind) return { kind: null };
  return {
    kind,
    name: one('name') || one('print_settings_id') || one('filament_settings_id'),
    parent: one('inherits'),
    version: VERSION.test(one('version')) ? one('version') : '',
    printers: (values.get('compatible_printers') ?? []).map((p) => p.trim()).filter(Boolean),
    values,
  };
}
