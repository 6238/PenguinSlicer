// The Settings step's behaviour and advanced settings' (wizard/README-details.md, "The Settings step",
// "Advanced settings", "The profile's value of a setting"), apart from their drawing
// (panel/settings-step.js): the Filament and Profile menus, the four quick changes, and the one
// shared set of changes that they and advanced settings edit.
//
// A change is the user's value of a setting that differs from the profile's value, kept as Orca's
// `name` and its value written as Orca writes it, a string, so that it goes into the plate
// configuration's `overrides` as it is; a change put back to the profile's value is no change. The
// profile's value is the configuration profile's own override of the setting when it has one, and
// otherwise the table of settings' `process_values` for the profile's `process`. Changing the
// filament or the profile clears every change, since a change is a departure from one profile.
//
// The changes are part of the user's work: kept in the stored plate's `settings.changes`, in the
// order they were made, and written at once, with `settings.raft_sets` beside them, the names of
// those whose value Raft gives, which follow the nozzle and the profile. Whether advanced settings
// is open is kept as the stored plate's `advanced`, so a refresh on the Settings step reopens it. The store holds the change
// details' lines (`plate.changes`), from which the plate summary draws its pill, and `advanced`.
//
// From stage 3 before other Onshape groups (unit 3W2) the table's `filament_settings` are settings
// too, the Filament tab's, in the same one map of changes (Orca's option names are one namespace):
// a filament setting's profile value is the profile's filament change for the nozzle's flow (the
// configuration worked out for the flow holds it), else the value GET /api/filament-values gave for
// the plate's catalog filament, Orca's printer profile and flow (`setFilamentValues`, which advanced
// settings calls with what it read); "nil", someone else's value, is taken where the entry allows it.
// The plate configuration takes the plate's filament changes apart from its others (splitChanges).
//
// A part may have changes of its own, in the same form, kept with the part in the stored plate
// (`changes`, and `raft_sets` beside them) and read from there at every use: a value of the part's
// takes the place of the plate's for that part. One equal to the plate's is kept as it was given, so
// that the plate's may change under it. Only a setting the table marks `for_one_part` can be a part's.
// They go whenever the plate's own changes go (clear). `part` is the part's key, `<sha256>.<units>`.
import { RAFT, RAFT_GAP, RAFT_LAYERS, TREE_TIP, adhesionOf, hasRaft, tipNeeded } from './bed-adhesion.js';
import {
  ADVANCED_NIL_LABELS, CHANGES_BOX_TITLE, IN_ADVANCED_SETTINGS, PROFILE_CLEARS, SETTING_UNIT_WORDS, settingRefused,
} from './sentences.js';

// The quick changes, each written into the changes as Orca writes it. Infill's and Walls' values
// are the owner's (phase 2 review, item 6), a departure from the mockup's QUICK; Supports' are the
// mockup's. Supports On also writes support_type tree(auto). Bed adhesion stands where the mockup
// has Brim: its entry Raft is no value of brim_type, but a raft (bed-adhesion.js); `also` names
// the other setting it is about.
export const QUICK = [
  { id: 'infill', label: 'Infill', name: 'sparse_infill_density',
    entries: ['10', '15', '20', '30', '40', '50', '90', '100'].map((n) => ({ value: `${n}%`, text: `${n} %` })) },
  { id: 'walls', label: 'Walls', name: 'wall_loops',
    entries: ['2', '3', '4', '5', '6'].map((n) => ({ value: n, text: n })) },
  { id: 'supports', label: 'Supports', name: 'enable_support',
    entries: [{ value: '0', text: 'Off' }, { value: '1', text: 'On (tree, auto)' }] },
  { id: 'adhesion', label: 'Bed adhesion', name: 'brim_type', also: 'raft_layers',
    entries: [{ value: 'auto_brim', text: 'Auto' }, { value: 'outer_only', text: 'Brim' }, { value: RAFT, text: 'Raft' }, { value: 'no_brim', text: 'Off' }] },
];
const ADHESION = QUICK.find((q) => q.id === 'adhesion');
// The quick change a setting belongs to, or null.
export const quickFor = (name) => QUICK.find((q) => q.name === name || q.also === name) ?? null;
// What Raft sets beside its layers, unless the user or the profile did.
const RAFT_SETS = [RAFT_GAP, TREE_TIP];
const SUPPORTS_ON = { name: 'support_type', value: 'tree(auto)' };

const NOT_FOR_ONE_PART = 'cannot be set for one part: it applies to everything printed together';
const NOT_FOR_ONE_PART_TODO = 'Set it for all the parts.';
const partKeyOf = (part) => `${part.sha256}.${part.units}`;

// The forms of a number, as the slice service checks them: ASCII digits only.
const DECIMAL = '-?[0-9]+(?:\\.[0-9]+)?';
const FORMS = {
  integer: new RegExp('^-?[0-9]+$'),
  decimal: new RegExp(`^${DECIMAL}$`),
  percent: new RegExp(`^${DECIMAL}%$`),
  decimal_or_percent: new RegExp(`^${DECIMAL}%?$`),
};
const FORM_WORDS = {
  integer: 'a whole number', decimal: 'a number', percent: 'a percentage such as 40%',
  decimal_or_percent: 'a number or a percentage',
};
const MAX_NUMBER_CHARS = 40;                 // the slice service's: no number Orca writes is longer
const INT_RANGE = [-(2 ** 31), 2 ** 31 - 1]; // Orca holds a whole-number setting in a C++ int
const CONTROL = /[\u0000-\u001f\u007f]/;
const LONE_SURROGATE = /[\ud800-\udbff](?![\udc00-\udfff])|(?<![\ud800-\udbff])[\udc00-\udfff]/;

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

// The unit shown after a plain number: Orca's unit, less its " or %" where the setting takes either.
// Orca writes degrees Celsius as one character, ℃; the page writes °C, as the specs do.
function plainUnit(entry) {
  const unit = (entry.unit ?? '').replace(/\u2103/g, '°C');
  const either = /^(.*) or %$/.exec(unit);
  const plain = either ? either[1] : unit;
  // (Orca's "money/kg", the price's, read as "per kg")
  return Object.hasOwn(SETTING_UNIT_WORDS, plain) ? SETTING_UNIT_WORDS[plain] : plain;
}

// A value as advanced settings, the changes box and the change details show it: a number with Orca's
// unit after it ("0.24 mm", "40 %"), a choice by Orca's label for it ("Gyroid"), a text as it is.
export function formatValue(entry, value) {
  if (value === undefined || value === null) return '';
  const v = String(value);
  if (!entry) return v;
  if (v === NIL && entry.nil_allowed === true) return ADVANCED_NIL_LABELS[entry.nil_label] ?? v;
  if (entry.kind === 'choice') {
    const choice = (entry.choices ?? []).find((c) => c.value === v);
    return choice ? choice.label : v;
  }
  if (entry.kind === 'number') {
    if (v.endsWith('%')) return `${v.slice(0, -1)} %`;
    const unit = plainUnit(entry);
    return unit ? `${v} ${unit}` : v;
  }
  return v;
}

// A number written the shortest way by its own digits: "0.20" is "0.2", "05" is "5", "-0" is "0".
// Only zeros that change nothing go, so a figure of more digits than a double holds keeps them all.
function shortest(figure) {
  const [, sign, whole, fraction = ''] = /^(-?)([0-9]+)(?:\.([0-9]+))?$/.exec(figure);
  const w = whole.replace(/^0+(?=[0-9])/, '');
  const f = fraction.replace(/0+$/, '');
  const text = `${w}${f ? `.${f}` : ''}`;
  return text === '0' ? '0' : `${sign}${text}`;
}

const bound = (entry, n) => (entry.number_form === 'percent' ? `${n} %` : (plainUnit(entry) ? `${n} ${plainUnit(entry)}` : String(n)));

// readInput(entry, text, current) reads what the user typed or picked for a setting:
// {ok: true, value} with the value written as Orca writes it, or {ok: false, report} with the
// wizard's own error report, wizard.setting_refused, when it does not fit the setting's entry as
// the slice service would refuse it. A percentage typed without its sign gets it. `current` is the
// value the setting keeps, for the report's remedy.
export function readInput(entry, text, current) {
  const kept = current === undefined || current === null ? null : formatValue(entry, current);
  const refuse = (why, detail) => ({ ok: false, report: settingRefused(entry.label, why, kept, `${entry.name}: ${detail}`) });
  const raw = String(text ?? '');
  if (entry.kind === 'choice') {
    const values = (entry.choices ?? []).map((c) => c.value);
    return values.includes(raw) ? { ok: true, value: raw } : refuse('cannot be that value: choose one of the values Orca offers for it', `${JSON.stringify(raw.slice(0, 120))} is not a choice`);
  }
  if (entry.kind === 'text') {
    // counted by code points, as the slice service's Python counts a string, a lone surrogate as one
    const length = [...raw].length;
    if (length > entry.max_length) return refuse(`can be at most ${entry.max_length} characters long`, `${length} characters, max_length ${entry.max_length}`);
    if (CONTROL.test(raw)) return refuse('cannot hold a line break or other control character', 'a control character');
    if (LONE_SURROGATE.test(raw)) return refuse('cannot hold a character that is not valid text', 'a lone surrogate');
    return { ok: true, value: raw };
  }
  const form = entry.number_form;
  let t = raw.trim();
  if (form === 'percent' && new RegExp(`^${DECIMAL}$`).test(t)) t = `${t}%`;
  const notForm = () => refuse(`must be ${FORM_WORDS[form]}`, `${JSON.stringify(t.slice(0, 120))} is not of the form ${form}`);
  if (t.length > MAX_NUMBER_CHARS || !FORMS[form] || !FORMS[form].test(t)) return notForm();
  const percent = t.endsWith('%');
  const figure = percent ? t.slice(0, -1) : t;
  if (form === 'integer' && (Number(figure) < INT_RANGE[0] || Number(figure) > INT_RANGE[1])) return notForm();
  const n = Number(figure);
  if (entry.min_exclusive === true && 'min' in entry && n <= entry.min) {
    return refuse(`must be more than ${bound(entry, entry.min)}`, `${t} not above the exclusive min ${entry.min}`);
  }
  const below = 'min' in entry && n < entry.min;
  const above = 'max' in entry && n > entry.max;
  if (below || above) {
    const detail = `${t} outside ${entry.min ?? '-'}..${entry.max ?? '-'}`;
    // the unit once, after the second figure, as the mockup has it ("between 0.08 and 0.42 mm")
    if ('min' in entry && 'max' in entry) return refuse(`must be between ${entry.min} and ${bound(entry, entry.max)}`, detail);
    return below ? refuse(`must be at least ${bound(entry, entry.min)}`, detail) : refuse(`must be at most ${bound(entry, entry.max)}`, detail);
  }
  return { ok: true, value: `${shortest(figure)}${percent ? '%' : ''}` };
}

// "nil", someone else's value (contracts/settings-table.md, `nil_allowed`), exactly as written.
export const NIL = 'nil';

// readSetting(entry, text, current): readInput, with "nil" taken where the entry allows someone
// else's value (the slice service takes "nil" there and refuses "NIL").
export function readSetting(entry, text, current) {
  if (entry && entry.nil_allowed === true && String(text ?? '') === NIL) return { ok: true, value: NIL };
  return readInput(entry, text, current);
}

// The plate's changes taken apart for the plate configuration: those the table names under
// `filament_settings` are its filament changes, every other one a change of a setting, as before
// the table had filament settings (a table of format 1, or none).
export function splitChanges(changes, table) {
  const filament = new Set(table && Array.isArray(table.filament_settings) ? table.filament_settings.map((s) => s.name) : []);
  const overrides = {};
  const filamentOverrides = {};
  for (const [name, value] of Object.entries(isObject(changes) ? changes : {})) (filament.has(name) ? filamentOverrides : overrides)[name] = value;
  return { overrides, filament_overrides: filamentOverrides };
}

// One flow's value of a setting in GET /api/filament-values' answer: a value kept for each variant is
// a list in the order of `variants`, each variant named with its flow word ("Direct Drive High
// Flow"); a filament profile of one variant (an A1's) gives its one value to any flow. Null when the
// answer holds none.
export function variantFlow(variant) {
  if (/high flow/i.test(String(variant))) return 'high_flow';
  if (/standard/i.test(String(variant))) return 'standard';
  return null;
}
export function answerValue(answer, name, flow) {
  const values = answer && isObject(answer.values) ? answer.values : null;
  if (!values || !Object.hasOwn(values, name)) return null;
  const value = values[name];
  if (!Array.isArray(value)) return typeof value === 'string' ? value : null;
  if (value.length === 1) return typeof value[0] === 'string' ? value[0] : null;
  const variants = Array.isArray(answer.variants) ? answer.variants : [];
  const at = variants.findIndex((v) => variantFlow(v) === flow);
  return at >= 0 && typeof value[at] === 'string' ? value[at] : null;
}

// Whether two values of a setting are the same value: numbers compared as numbers, a percentage
// never the same as a plain number; anything else compared exactly.
export function sameValue(entry, a, b) {
  if (a === undefined || a === null || b === undefined || b === null) return a === b;
  if (entry && entry.kind === 'number') {
    const pa = String(a).endsWith('%');
    const pb = String(b).endsWith('%');
    if (pa !== pb) return false;
    const fa = Number(pa ? String(a).slice(0, -1) : a);
    const fb = Number(pb ? String(b).slice(0, -1) : b);
    if (Number.isFinite(fa) && Number.isFinite(fb)) return fa === fb;
  }
  return String(a) === String(b);
}

// What a quick change's menu offers and shows: its entries, and the one chosen, the value the
// plate will be sliced with. A value off the list, the profile's or the user's, is one more entry
// at the top of the menu, written as advanced settings writes it; the profile's stays while it is the
// profile's value (the guide's recommendation for "A quick change whose value is not on its menu").
export function quickMenu(quick, entry, profileValue, value) {
  const listed = (v) => quick.entries.find((e) => sameValue(entry, e.value, v));
  const extra = [];
  for (const v of [profileValue, value]) {
    if (v === undefined || v === null || listed(v) || extra.some((e) => sameValue(entry, e.value, v))) continue;
    extra.push({ value: v, text: formatValue(entry, v) });
  }
  const on = value === undefined || value === null ? null : (listed(value) ?? extra.find((e) => sameValue(entry, e.value, value)));
  return { entries: [...extra, ...quick.entries], chosen: on ? on.value : null };
}

// Every setting's value in a configuration profile: the table's process values for its process,
// with the profile's own overrides over them.
export function profileValues(table, profile) {
  const processValues = table && isObject(table.process_values) && profile ? table.process_values[profile.process] : null;
  return { ...(isObject(processValues) ? processValues : {}), ...(profile && isObject(profile.overrides) ? profile.overrides : {}) };
}

// The table's sections, each with its setting groups, each with its settings, in the table's order:
// of its `settings` (the Print settings tab), or of the array `key` names (`filament_settings`).
export function sectionsOf(table, key = 'settings') {
  if (!table || !Array.isArray(table[key])) return [];
  const sections = new Map();
  for (const entry of table[key]) {
    if (!sections.has(entry.section)) sections.set(entry.section, { section: entry.section, groups: new Map() });
    const groups = sections.get(entry.section).groups;
    if (!groups.has(entry.group)) groups.set(entry.group, { group: entry.group, settings: [] });
    groups.get(entry.group).settings.push(entry);
  }
  return [...sections.values()].map((s) => ({ section: s.section, groups: [...s.groups.values()] }));
}

// The stored plate's record of a choice: the names, and the configuration's ids beside them
// (null where the configuration names none).
function storedChoice(filament, profile) {
  return { filament: filament.name, profile: profile.name, config_filament_id: filament.id ?? null, config_profile_id: profile.id ?? null };
}

const known = (id) => typeof id === 'string' && id.length > 0;

// Whether the plate's filament or profile moved to another one: by the configuration's ids where
// both sides have them, so that a rename is no move; by name otherwise, so that ids arriving for
// the names a plate stored before the ids already had are no move either.
function movedChoice(now, was) {
  const filamentMoved = known(now.filamentId) && known(was.filamentId) ? now.filamentId !== was.filamentId : now.filament !== was.filament;
  const profileMoved = known(now.profileId) && known(was.profileId) ? now.profileId !== was.profileId : now.profile !== was.profile;
  return filamentMoved || profileMoved;
}

// createSettings({store, storage}):
//   store    the panel's store: the configuration, the table, the chosen filament and profile
//   storage  the storage module, holding the tab's plate
export function createSettings({ store, storage }) {
  let changes = {};              // name: value, in the order made
  let raftSets = [];             // the settings whose value Raft gives, of RAFT_SETS (followRaft)
  let resumed = false;
  let pending = false;
  let answered = null;           // the parts' own changes as last told, as JSON
  const listeners = new Set();
  let byName = { table: null, map: new Map(), kinds: new Map() };
  let filamentAnswer = null;     // {key, body}: GET /api/filament-values' answer and what it was asked for

  const table = () => store.get().settingsTable;
  function index() {
    const t = table();
    if (byName.table !== t) {
      const map = new Map();
      const kinds = new Map();
      for (const [key, kind] of [['filament_settings', 'filament'], ['settings', 'print']]) {
        for (const s of (t && Array.isArray(t[key]) ? t[key] : [])) { map.set(s.name, s); kinds.set(s.name, kind); }
      }
      byName = { table: t, map, kinds };
    }
    return byName;
  }
  const entryOf = (name) => index().map.get(name) ?? null;
  // 'print' for a setting of the Print settings tab, 'filament' for one of the Filament tab, or null
  const kindOf = (name) => index().kinds.get(name) ?? null;
  // The chosen filament and profile of the configuration: by the plate's ids first, then by name.
  function chosenFilament() {
    const { configuration, plate } = store.get();
    if (!configuration) return null;
    return (known(plate.filamentId) ? configuration.filaments.find((f) => f.id === plate.filamentId) : null)
      ?? configuration.filaments.find((f) => f.name === plate.filament) ?? null;
  }
  function configProfile() {
    const filament = chosenFilament();
    if (!filament) return null;
    const { plate } = store.get();
    return (known(plate.profileId) ? filament.profiles.find((p) => p.id === plate.profileId) : null)
      ?? filament.profiles.find((p) => p.name === plate.profile) ?? null;
  }
  // What the plate's filament values are asked for: the table's Orca version, the catalog filament,
  // Orca's printer profile and the flow, as one key; null while the configuration does not say.
  function filamentKey() {
    const filament = chosenFilament();
    const profile = configProfile();
    if (!filament || !profile || !filament.catalog_filament || !profile.printer || !profile.nozzle_flow) return null;
    const t = table();
    return JSON.stringify([t && t.orca_version ? t.orca_version : null, filament.catalog_filament, profile.printer, profile.nozzle_flow]);
  }
  function profileValue(name) {
    const profile = configProfile();
    if (kindOf(name) !== 'filament') return profileValues(table(), profile)[name];
    const own = profile && isObject(profile.filament_overrides) ? profile.filament_overrides[name] : undefined;
    if (typeof own === 'string') return own;
    if (!filamentAnswer || filamentAnswer.key !== filamentKey()) return undefined;
    return answerValue(filamentAnswer.body, name, profile.nozzle_flow) ?? undefined;
  }
  const value = (name) => (Object.hasOwn(changes, name) ? changes[name] : profileValue(name));
  // The profile's value and the plate's of a quick change: of its setting, or for Bed adhesion a
  // raft or the kind of brim.
  const quickNow = (quick, from) => (quick === ADHESION ? adhesionOf(from) : from(quick.name));
  const quickOf = (name) => QUICK.find((q) => q.name === name) ?? null;

  // A value in a quick change's words where it has them ("Off" for no_brim), else advanced settings'.
  function words(name, v) {
    const quick = quickOf(name);
    const entry = entryOf(name);
    const listed = quick ? quick.entries.find((e) => sameValue(entry, e.value, v)) : null;
    return listed ? listed.text : formatValue(entry, v);
  }

  // Bed adhesion's line, in the menu's words, stands on the one change that made it what it is:
  // the raft's layers when the menu's Raft is on, or when only they changed (a profile's raft
  // taken away); else the brim's. A raft of another number of layers, and a brim changed under a
  // raft, are said in advanced settings' words, since the menu's would hide them.
  function isAdhesionLine(name) {
    if (name !== ADHESION.name && name !== ADHESION.also) return false;
    if (adhesionOf(value) === RAFT) return name === ADHESION.also && adhesionOf(profileValue) !== RAFT && changes[name] === RAFT_LAYERS;
    return name === ADHESION.name || !Object.hasOwn(changes, ADHESION.name);
  }

  // The change details' lines: "Quality › Layer height: 0.2 mm (profile 0.24 mm)", a setting with
  // a quick change named in its words ("Others › Bed adhesion: Off (profile Auto)").
  // A filament setting's line is named by its whole name where the table gives one ("Nozzle
  // temperature", where the row says "Other layers" under Print temperature) and marked `filament`,
  // so that the changes box ends it with " (filament)".
  function lines() {
    return Object.keys(changes).map((name) => {
      const entry = entryOf(name);
      if (isAdhesionLine(name)) {
        const said = (from) => words(ADHESION.name, adhesionOf(from));
        return { name, section: entry ? entry.section : '', label: ADHESION.label, value: said(value), profile: said(profileValue) };
      }
      const quick = name === ADHESION.name ? null : quickOf(name);       // a brim changed under a raft
      const said = (v) => (quick ? words(name, v) : formatValue(entry, v));
      const filament = kindOf(name) === 'filament';
      return {
        name,
        section: entry ? entry.section : '',
        label: quick ? quick.label : (entry ? (filament && entry.full_label) || entry.label : name),
        value: said(changes[name]),
        profile: said(profileValue(name)),
        ...(filament ? { filament: true } : {}),
      };
    });
  }

  // ---- the parts' own changes, in the stored plate's parts
  const storedParts = () => (store.get().plateId ? storage.plate()?.parts ?? [] : []);
  const textsOf = (stored) => Object.fromEntries(Object.entries(isObject(stored) ? stored : {}).filter(([, v]) => typeof v === 'string'));
  // A part's own changes and which of them its raft gives: {changes, sets}, empty for a part with none.
  function ownOf(part) {
    const stored = storedParts().find((p) => partKeyOf(p) === part);
    return { changes: textsOf(stored?.changes), sets: RAFT_SETS.filter((name) => Array.isArray(stored?.raft_sets) && stored.raft_sets.includes(name)) };
  }
  const partsOwn = () => storedParts().filter((p) => p.changes).map((p) => [partKeyOf(p), p.changes, p.raft_sets ?? []]);
  const partValue = (part, name) => { const own = ownOf(part).changes; return Object.hasOwn(own, name) ? own[name] : value(name); };
  const forOnePart = (name) => kindOf(name) === 'print' && entryOf(name).for_one_part === true;
  // The stored parts with `work({changes, sets}, part)` done on each that `which` accepts; a part left
  // without changes of its own is stored as one that never had any. Written only when something moved.
  function writeParts(work, which = (p) => isObject(p.changes)) {
    const parts = storedParts();
    const next = parts.map((p) => {
      if (!which(p)) return p;
      const own = ownOf(partKeyOf(p));
      work(own, p);
      const { changes: _c, raft_sets: _r, ...rest } = p;
      return Object.keys(own.changes).length ? { ...rest, changes: own.changes, ...(own.sets.length ? { raft_sets: own.sets } : {}) } : rest;
    });
    if (JSON.stringify(next) === JSON.stringify(parts)) return false;
    storage.update({ parts: next });
    return true;
  }
  const clearParts = () => writeParts((own) => { own.changes = {}; own.sets = []; });

  let published = '[]';
  function tell() { for (const listener of listeners) listener(); }
  function publish() {
    const now = lines();
    published = JSON.stringify(now);
    answered = JSON.stringify(partsOwn());
    store.set({ plate: { changes: now } });
    tell();
  }
  // A store change heard while the store tells its listeners is published after they are told, so
  // that no listener is handed an older state after a newer one; and only when the lines differ
  // from those last published.
  function publishSoon() {
    if (pending) return;
    pending = true;
    queueMicrotask(() => {
      pending = false;
      if (JSON.stringify(lines()) !== published || (answered !== null && JSON.stringify(partsOwn()) !== answered)) publish();
    });
  }
  // Writes the changes into the stored plate, with the chosen filament and profile when given.
  function write(chosen = {}) {
    if (!store.get().plateId) return;
    const { raft_sets: _was, ...settings } = storage.plate().settings;
    storage.update({ settings: { ...settings, ...chosen, changes: { ...changes }, ...(raftSets.length ? { raft_sets: [...raftSets] } : {}) } });
  }
  function commit() { followRaft(); write(); writeParts(followPartRaft); publish(); }
  function clear() { changes = {}; raftSets = []; clearParts(); }

  function setChange(name, v) {
    if (sameValue(entryOf(name), v, profileValue(name))) delete changes[name];
    else changes[name] = v;
  }

  // The values Raft gives (`raftSets`) worked out again from the profile, the nozzle and the other
  // changes as they stand: the gap under the part as wide as the one over a support, and a tree
  // support's tip wide enough for Orca to take the raft. A value the profile sets itself stays the
  // profile's. With the plate's raft gone, by whichever way, its values go too. Waits for what
  // the values are read from.
  function followRaft() {
    const profile = configProfile();
    if (!raftSets.length || !table() || !profile || !profile.process) return;
    const on = Object.hasOwn(changes, ADHESION.also) && hasRaft(value);
    const needed = raftNeeds(value, profileValue, raftSets);
    for (const name of raftSets) {
      if (on && entryOf(name) && typeof needed[name] === 'string' && !profilesOwn(name)) setChange(name, needed[name]);
      else delete changes[name];
    }
    if (!on) raftSets = [];
  }
  // What a raft needs where the values are `value`, those it gives itself (`sets`) left at what
  // they are without it (`base`).
  function raftNeeds(value, base, sets) {
    const without = (name) => (sets.includes(name) ? base(name) : value(name));
    return { [RAFT_GAP]: without('support_top_z_distance'), [TREE_TIP]: tipNeeded(without) };
  }
  const profilesOwn = (name) => { const own = configProfile()?.overrides; return isObject(own) && Object.hasOwn(own, name); };

  // The same of a part's own raft, over the plate's values: a value the profile sets, or the user
  // set for the plate, stays as it is, and one the plate has already is not written again.
  function followPartRaft(own) {
    const profile = configProfile();
    if (!own.sets.length || !table() || !profile || !profile.process) return;
    const at = (name) => (Object.hasOwn(own.changes, name) ? own.changes[name] : value(name));
    const on = Object.hasOwn(own.changes, ADHESION.also) && hasRaft(at);
    const needed = raftNeeds(at, value, own.sets);
    const given = (name) => profilesOwn(name) || (Object.hasOwn(changes, name) && !raftSets.includes(name));
    for (const name of own.sets) {
      delete own.changes[name];
      if (on && forOnePart(name) && typeof needed[name] === 'string' && !given(name)
        && !sameValue(entryOf(name), needed[name], value(name))) own.changes[name] = needed[name];
    }
    if (!on) own.sets = [];
  }
  // Bed adhesion of one part. The raft's layers are written either way, so that what was chosen for
  // the part holds whatever is chosen for the plate.
  function setPartAdhesion(own, v) {
    if (v === RAFT) {
      delete own.changes[ADHESION.name];
      own.changes[ADHESION.also] = hasRaft(value) ? value(ADHESION.also) : RAFT_LAYERS;
      own.sets = RAFT_SETS.filter((name) => own.sets.includes(name) || !Object.hasOwn(own.changes, name));
      return;
    }
    own.changes[ADHESION.also] = '0';
    own.changes[ADHESION.name] = v;
  }
  // A value the user set, or put back, is the user's from then on: Raft gives it no more.
  const usersOwn = (name) => { raftSets = raftSets.filter((n) => n !== name); };

  // Bed adhesion set to an entry of its menu. Raft writes RAFT_LAYERS layers (or takes up the
  // profile's own raft) and gives the values a raft needs (followRaft) but those the user set. A
  // brim Orca would not draw is no change then. Any other entry takes back what Raft set.
  function setAdhesion(v) {
    if (v === adhesionOf(value)) return;
    const profileHasRaft = adhesionOf(profileValue) === RAFT;
    if (v === RAFT) {
      delete changes[ADHESION.name];
      if (profileHasRaft) { delete changes[ADHESION.also]; return; }
      changes[ADHESION.also] = RAFT_LAYERS;
      raftSets = RAFT_SETS.filter((name) => !Object.hasOwn(changes, name));
      followRaft();
      return;
    }
    for (const name of raftSets) delete changes[name];
    raftSets = [];
    if (profileHasRaft) changes[ADHESION.also] = '0';
    else delete changes[ADHESION.also];
    setChange(ADHESION.name, v);
  }

  // Drops each change the table no longer holds, whose value no longer fits, or that is the
  // profile's value: what the slice service would refuse, or no change at all. A value that fits
  // but is not written as the wizard writes it (" 40 " or "40" for a percentage, which the slice
  // service refuses without its sign) is written so, in its place. What Raft set follows the nozzle
  // and the profile (followRaft). Waits for the table and the configuration's profile.
  function settle() {
    if (!resumed || !table() || !configProfile()) return false;
    const before = JSON.stringify([changes, raftSets]);
    for (const [name, v] of Object.entries(changes)) {
      const entry = entryOf(name);
      const read = entry ? readSetting(entry, v) : { ok: false };
      if (!read.ok || sameValue(entry, read.value, profileValue(name))) {
        delete changes[name];
      } else if (read.value !== v) {
        changes[name] = read.value;
      }
    }
    followRaft();
    const altered = JSON.stringify([changes, raftSets]) !== before;
    if (altered) write();
    const partsAltered = writeParts((own) => {
      for (const [name, v] of Object.entries(own.changes)) {
        const read = forOnePart(name) ? readSetting(entryOf(name), v) : { ok: false };
        if (read.ok) own.changes[name] = read.value;
        else delete own.changes[name];
      }
      followPartRaft(own);
    });
    return altered || partsAltered;
  }

  const storedChanges = () => {
    const plate = store.get().plateId ? storage.plate() : null;
    return plate && isObject(plate.settings) && isObject(plate.settings.changes) ? plate.settings.changes : {};
  };

  store.subscribe((state, before) => {
    const now = state.plate;
    const was = before.plate;
    const moved = movedChoice(now, was);
    // the filament or the profile changed from one the plate had: every change goes
    if (moved && was.filament !== null && state.plateId
        && (Object.keys(changes).length || Object.keys(storedChanges()).length || partsOwn().length)) {
      clear();
      write();
      publishSoon();
    }
    if (moved || state.settingsTable !== before.settingsTable || state.configuration !== before.configuration) {
      settle();
      publishSoon();
    }
    if (state.advanced !== before.advanced && state.plateId) storage.update({ advanced: state.advanced });
    // advanced settings belong to the Settings step
    if (state.advanced && state.step !== 'settings') queueMicrotask(() => { if (store.get().advanced && store.get().step !== 'settings') store.set({ advanced: false }); });
  });

  return {
    QUICK,
    entry: entryOf,
    value,
    profileValue,
    isChanged: (name) => Object.hasOwn(changes, name),
    // The changes, in the order made: [{name, value}].
    changes: () => Object.entries(changes).map(([name, v]) => ({ name, value: v })),
    // The changes taken apart into those of settings and those of filament settings.
    split: () => splitChanges(changes, table()),
    // The number of changes among the table's settings that `test(entry, kind)` accepts, `kind`
    // 'print' or 'filament'.
    changedIn: (test) => Object.keys(changes).filter((name) => { const e = entryOf(name); return e && test(e, kindOf(name)); }).length,
    kindOf,
    // The Print settings tab's sections ('print', the default) or the Filament tab's ('filament').
    sections: (kind = 'print') => sectionsOf(table(), kind === 'filament' ? 'filament_settings' : 'settings'),
    // The key of the filament values the plate's Filament tab needs, and their answer when read: a
    // change that equals the profile's value read in it is then no change.
    filamentKey,
    setFilamentValues(key, body) {
      filamentAnswer = { key, body };
      if (key === filamentKey()) { settle(); publish(); }
    },
    // The plate moved to a saved profile, by its id (Save as profile): the configuration may not
    // hold it yet, since the save is read again after it; every change goes, as at any choice.
    useProfile({ filamentId, profileId, name }) {
      const { plate } = store.get();
      clear();
      write({ filament: plate.filament, profile: name, config_filament_id: filamentId ?? null, config_profile_id: profileId ?? null });
      store.set({ plate: { profile: name, filamentId: filamentId ?? null, profileId: profileId ?? null, changes: [] } });
      publish();
    },

    // The Filament menu: each filament's name and colour; the Profile menu: the chosen filament's
    // profiles, each with its purpose.
    filaments: () => (store.get().configuration ? store.get().configuration.filaments.map((f) => ({ name: f.name, colour: f.colour })) : []),
    profiles: () => (chosenFilament() ? chosenFilament().profiles.map((p) => ({ name: p.name, purpose: p.purpose })) : []),
    chooseFilament(name) {
      const { configuration, plate } = store.get();
      const filament = configuration && configuration.filaments.find((f) => f.name === name);
      if (!filament || name === plate.filament) return;
      const profile = filament.profiles[0];
      clear();
      write(storedChoice(filament, profile));
      store.set({ plate: { filament: filament.name, filamentFull: filament.name, profile: profile.name, filamentId: filament.id ?? null, profileId: profile.id ?? null, changes: [] } });
      tell();
    },
    chooseProfile(name) {
      const filament = chosenFilament();
      const profile = filament ? filament.profiles.find((p) => p.name === name) : null;
      if (!profile || name === store.get().plate.profile) return;
      clear();
      write(storedChoice(filament, profile));
      store.set({ plate: { profile: name, filamentId: filament.id ?? null, profileId: profile.id ?? null, changes: [] } });
      tell();
    },

    // The caution under the Profile menu, or null with no change.
    caution: () => (Object.keys(changes).length ? PROFILE_CLEARS(Object.keys(changes).length) : null),
    // The changes box's heading.
    boxTitle: () => CHANGES_BOX_TITLE(Object.keys(changes).length, store.get().plate.profile),

    // The quick changes as their menus show them: [{id, label, name, entries, chosen, changed, title}].
    quick: () => QUICK.map((q) => {
      const menu = quickMenu(q, entryOf(q.name), quickNow(q, profileValue), quickNow(q, value));
      const entry = entryOf(menu.chosen === RAFT ? q.also : q.name);
      return { id: q.id, label: q.label, name: q.name, entries: menu.entries, chosen: menu.chosen,
        changed: Object.hasOwn(changes, q.name) || Object.hasOwn(changes, q.also), title: IN_ADVANCED_SETTINGS(entry ? entry.label : q.label) };
    }),
    // A quick change's menu set to `v`, one of the entries the menu offers (anything else is
    // ignored): the profile's own value removes the change. Supports On also writes support_type
    // tree(auto); Off writes nothing for support_type. Bed adhesion is setAdhesion's.
    setQuick(id, v) {
      const quick = QUICK.find((q) => q.id === id);
      if (!quick) return;
      const menu = quickMenu(quick, entryOf(quick.name), quickNow(quick, profileValue), quickNow(quick, value));
      if (!menu.entries.some((e) => e.value === v)) return;
      if (quick === ADHESION) setAdhesion(v);
      else setChange(quick.name, v);
      if (quick.id === 'supports' && v === '1') setChange(SUPPORTS_ON.name, SUPPORTS_ON.value);
      commit();
    },
    // A setting set in advanced settings from what was typed or picked: {ok} or {ok: false, report}.
    set(name, text) {
      const entry = entryOf(name);
      if (!entry) return { ok: false, report: settingRefused(name, 'is not a setting PenguinSlicer can change', null, `${name} is not in the table of settings`) };
      const read = readSetting(entry, text, value(name));
      if (read.ok) {
        if (!sameValue(entry, read.value, value(name))) usersOwn(name);
        setChange(name, read.value);
        commit();
      }
      return read;
    },
    reset(name) { usersOwn(name); delete changes[name]; commit(); },
    resetAll() { clear(); commit(); },

    // ---- one part's own settings
    // The value a part is sliced with: its own, else the plate's.
    partValue,
    // A part's own changes, in the order made: [{name, value}].
    partChanges: (part) => Object.entries(ownOf(part).changes).map(([name, v]) => ({ name, value: v })),
    // A quick change of one part, as setQuick: {ok}, false for a value its menu would not offer, a
    // setting one part cannot have or a part the plate has not.
    setPartQuick(part, id, v) {
      const quick = QUICK.find((q) => q.id === id);
      const names = quick ? [quick.name, quick.also].filter(Boolean) : [];
      if (!quick || !names.every(forOnePart) || !storedParts().some((p) => partKeyOf(p) === part)) return { ok: false };
      const menu = quickMenu(quick, entryOf(quick.name), quickNow(quick, value), quickNow(quick, (name) => partValue(part, name)));
      if (!menu.entries.some((e) => e.value === v)) return { ok: false };
      writeParts((own) => {
        if (quick === ADHESION) setPartAdhesion(own, v);
        else own.changes[quick.name] = v;
        if (quick.id === 'supports' && v === '1' && forOnePart(SUPPORTS_ON.name)) own.changes[SUPPORTS_ON.name] = SUPPORTS_ON.value;
      }, (p) => partKeyOf(p) === part);
      commit();
      return { ok: true };
    },
    // A setting of one part, as set(): {ok} or {ok: false, report}.
    setPartChange(part, name, text) {
      const entry = entryOf(name);
      if (!entry) return { ok: false, report: settingRefused(name, 'is not a setting PenguinSlicer can change', null, `${name} is not in the table of settings`) };
      if (!forOnePart(name)) {
        const report = settingRefused(entry.full_label || entry.label, NOT_FOR_ONE_PART, null, `${name} is not for_one_part in the table of settings`);
        return { ok: false, report: { ...report, remedy: NOT_FOR_ONE_PART_TODO } };
      }
      const read = readSetting(entry, text, partValue(part, name));
      if (read.ok) {
        writeParts((own) => {
          own.sets = own.sets.filter((n) => n !== name);
          own.changes[name] = read.value;
        }, (p) => partKeyOf(p) === part);
        commit();
      }
      return read;
    },
    // A part's settings put back to the plate's: those of `names`, or all of them.
    resetPart(part, names = null) {
      writeParts((own) => {
        for (const name of names ?? Object.keys(own.changes)) {
          delete own.changes[name];
          own.sets = own.sets.filter((n) => n !== name);
        }
      }, (p) => partKeyOf(p) === part);
      commit();
    },
    // For each part with changes of its own, the plate's changes with the part's on top, as a map of
    // setting name to value, each different one once: what the slice service's check of a printer's
    // limits (POST /api/profiles/check) is asked about beside the plate's changes.
    withPartChanges: () => [...new Map(partsOwn().map(([part]) => {
      const all = { ...changes, ...ownOf(part).changes };
      return [JSON.stringify(all), all];
    })).values()],

    openAdvanced() { store.set({ advanced: true }); },
    closeAdvanced() { store.set({ advanced: false }); },

    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },

    // Takes up the stored plate's changes when the page opens, and advanced settings when it was open
    // on the Settings step.
    async resume() {
      const stored = storedChanges();
      changes = {};
      for (const [name, v] of Object.entries(stored)) if (typeof v === 'string') changes[name] = v;
      const sets = storage.plate().settings?.raft_sets;
      raftSets = RAFT_SETS.filter((name) => Array.isArray(sets) && sets.includes(name));
      resumed = true;
      settle();
      publish();
      const plate = storage.plate();
      if (plate.advanced === true && store.get().step === 'settings') store.set({ advanced: true });
      else if (plate.advanced === true) storage.update({ advanced: false });
    },
  };
}
