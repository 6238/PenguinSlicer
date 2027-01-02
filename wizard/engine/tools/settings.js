// The settings tools of the plate engine: the filaments and profiles there are, Orca's settings by word
// or group, and the choices and changes of a plate, what the page's Settings step and its advanced
// settings do, through the page's own modules of the call (`call.wizard`).
import { buildPlateField, chooseBuildPlate, offeredBuildPlates } from '../../src/build-plate.js';
import { filamentValuesPath } from '../../src/panel/advanced-rules.js';
import { contextOf, filamentLost, nozzleWords } from '../../src/plate-target.js';
import { targetFor } from '../../src/printer-choice.js';
import { choiceEntries, entryKey } from '../../src/printer-rows.js';
import { nozzlesOf, printerTypeAndNozzle } from '../../src/printer-type.js';
import { chooseNozzle, chooseTarget, filamentField, nozzleField, printerField } from '../../src/settings-choice.js';
import {
  CHANGES_CLEARED, NOTHING_ASKED, NOT_A_FILAMENT_SETTING, NOT_IN_USE_YET, NOZZLES_ARE, NOZZLE_ONCE_FITTED, NOZZLE_ON_IT_NOW, NOT_A_PRINT_SETTING, NO_ONE_PART, NO_PART_SETTINGS, NO_SUCH_SETTING, PART_SETTINGS_CLEARED,
} from '../../src/sentences/plate-tool-sentences.js';
import { BUILD_PLATE_NAMES } from '../../src/sentences/profile-words-sentences.js';
import { BUILD_PLATE_NOT_FOR_FILAMENT, BUILD_PLATE_NOT_ON_PRINTER, CANNOT_BE_PRINTED_ON, CAN_NO_LONGER_BE_SLICED } from '../../src/sentences/settings-sentences.js';
import { ambiguousName, badInput, noSuchName } from '../../src/sentences/tool-sentences.js';
import { QUICK } from '../../src/settings.js';
import {
  FILAMENT_SCHEMA, configurationOf, filamentFacts, inputOf, materialOf, named, orNull, outputOf, readFilaments, readPrinters, refuse, settingsTableOf, typeAndNozzleOf,
} from '../profile-facts.js';
import { findFilament, findNamed, findPrinter } from '../words.js';
import { partNamed, PLATE } from './plate.js';
import { PLATE_VIEW, labelOf, partChangesOf, partIdOf, plateAnswer, withinSize } from './plate-view.js';

const SETTINGS_MAX = 30;
const ADHESION = { auto: 'auto_brim', brim: 'outer_only', raft: 'raft', off: 'no_brim' };
const nameOfQuick = Object.fromEntries(QUICK.map((q) => [q.id, q.name]));
const lower = (v) => String(v ?? '').toLowerCase();
const matchedOnly = (found) => Object.fromEntries(Object.entries(found).filter(([, v]) => v));
const wantedNozzle = (list, { diameter_mm: size, flow }) => list.filter((n) => Math.abs(n.diameter_mm - size) < 1e-6 && (flow === undefined || (n.flow ?? 'standard') === flow));

// ---- the filaments and profiles there are
async function seeFilaments(call) {
  const { input, user } = call;
  if (input.printer !== undefined && input.configuration !== undefined) refuse(badInput('printer or configuration', 'is taken, and only one of them'));
  const [table, list] = await Promise.all([settingsTableOf(call), readPrinters(call)]);
  const catalogPrinters = table.catalog.printers;
  const found = input.printer === undefined ? null : findPrinter(input.printer, list.printers, { configurations: user.configurations });
  const configuration = input.configuration === undefined ? null : configurationOf(call, input.configuration).id;
  let printer = found ? named('printer', input.printer, found) : null;
  let group = printer?.configuration ?? configuration;
  let type = null;
  if (!printer) {
    const configurations = user.configurations.filter((c) => configuration === null || c.id === configuration);
    const start = targetFor({ configurations, printers: list.printers.filter((p) => configurations.some((c) => c.id === p.configuration)), catalogPrinters });
    group = group ?? start.group;
    printer = list.printers.find((p) => p.id === start.target.printer) ?? null;
    type = start.target.printer_type ?? null;
  }
  const model = printer?.model ?? catalogPrinters.find((p) => p.name === type?.printer)?.model;
  if (input.nozzle) {
    const [nozzle] = wantedNozzle(nozzlesOf(catalogPrinters, model), input.nozzle);
    if (!nozzle) refuse(badInput('nozzle', `is not one that a ${model} takes`));
    type = printerTypeAndNozzle(catalogPrinters, model, nozzle);
  } else if (printer) ({ type } = typeAndNozzleOf(printer, catalogPrinters));
  const at = await readFilaments(call, { configuration: group, table, type });

  let filaments = at.resolved.filaments;
  const matched = { printer: found?.matched };
  if (input.filament !== undefined) {
    const one = findFilament(input.filament, filaments.map((f) => ({ id: f.id, name: f.name, material: materialOf(f, at.entries) })));
    filaments = filaments.filter((f) => f.id === named('filament', input.filament, one).id);
    matched.filament = one.matched;
  }
  if (input.profile !== undefined) {
    const among = filaments.flatMap((f) => f.profiles.map((p) => ({ id: p.id, name: p.name, filament: f.name })));
    const { id } = named('profile', input.profile, findNamed(input.profile, among));
    filaments = filaments.map((f) => ({ ...f, profiles: f.profiles.filter((p) => p.id === id) })).filter((f) => f.profiles.length);
  }
  return {
    structured: withinSize({
      configuration: group, printer: printer?.id ?? null, printer_type: model ?? null,
      filaments: filaments.map((f) => {
        const { fits, profiles, ...facts } = filamentFacts(f, at);
        const lost = filamentLost(at.entries, f.catalog_filament);
        return {
          ...facts, fits: fits && !lost, ...(lost ? { why_not: `${CAN_NO_LONGER_BE_SLICED}.` } : fits ? {} : { why_not: CANNOT_BE_PRINTED_ON(f.catalog_filament, model) }),
          profiles: profiles.map(({ changed_settings: changed, ...p }) => (input.profile === undefined ? p : { ...p, changed_settings: changed })),
        };
      }),
      ...(Object.values(matched).some(Boolean) ? { matched: matchedOnly(matched) } : {}),
      lines: [],
    }),
  };
}

// ---- Orca's settings
// The filament's own values, which a change of a filament setting is told from (the Filament tab's read).
async function readFilamentValues({ api, settings }) {
  const key = settings.filamentKey();
  if (!key) return;
  const [, alias, printer, flow] = JSON.parse(key);
  const answer = await api.get(filamentValuesPath({ alias, printer, nozzle_flow: flow }));
  if (answer.ok) settings.setFilamentValues(key, answer.body);
}
const isFilaments = (table, name) => table.filament_settings.some((s) => s.name === name);
const mayBeAParts = (table, entry) => entry.for_one_part === true && !isFilaments(table, entry.name);

async function searchSettings(call) {
  const { input, wizard } = call;
  const table = await settingsTableOf(call);
  const { settings, parts } = wizard;
  if (settings) { await wizard.settled(); await readFilamentValues(wizard); }
  const all = [
    ...(input.of === 'filament' ? [] : table.settings.map((entry) => ({ entry, of: 'print' }))),
    ...(input.of === 'print' ? [] : table.filament_settings.map((entry) => ({ entry, of: 'filament' }))),
  ];
  const words = lower(input.words).split(/\s+/).filter(Boolean);
  const names = input.names ? new Set(input.names) : null;
  const near = ({ entry }) => lower(`${entry.name.replaceAll('_', ' ')} ${entry.name} ${entry.label} ${entry.full_label ?? ''}`);
  const far = ({ entry }) => `${lower(`${entry.section} ${entry.group} ${entry.explanation}`)} ${near({ entry })}`;
  const found = all.filter((s) => (!names || names.has(s.entry.name))
    && (!input.group || [s.entry.group, s.entry.section].some((g) => lower(g) === lower(input.group)))
    && words.every((w) => far(s).includes(w)));
  // those whose own name or label has the words come first, each in the table's order
  const first = (s) => words.every((w) => near(s).includes(w));
  const ordered = [...found.filter(first), ...found.filter((s) => !first(s))];
  const shown = ordered.slice(0, SETTINGS_MAX);
  return {
    structured: withinSize({
      settings: shown.map(({ entry, of }) => {
        const own = settings ? parts.rows().flatMap((r) => partChangesOf(settings, r.key).filter((c) => c.name === entry.name).map((c) => ({ part: partIdOf(wizard, r.key), value: c.value }))) : [];
        return {
          name: entry.name, label: entry.full_label ?? entry.label, of, section: entry.section, group: entry.group, explanation: entry.explanation, unit: entry.unit || null,
          limits: entry.kind === 'number' ? { min: entry.min ?? null, max: entry.max ?? null, ...(entry.min_exclusive ? { above_min: true } : {}) } : null,
          choices: entry.choices?.map(({ value, label }) => ({ value, label })) ?? null,
          value: settings?.value(entry.name) ?? null, profile_value: settings?.profileValue(entry.name) ?? null,
          for_one_part: mayBeAParts(table, entry), ...(own.length ? { part_values: own } : {}),
        };
      }),
      ...(ordered.length > shown.length ? { more: { settings: ordered.length - shown.length } } : {}),
      lines: [...(names ?? [])].filter((name) => !all.some((s) => s.entry.name === name)).map((name) => ({ kind: 'caution', text: NO_SUCH_SETTING(name) })),
    }),
  };
}

// ---- a plate's choices and changes
// A value as the table writes it: yes and no as 1 and 0, and a choice by its label as well.
function written(entry, value) {
  if (typeof value === 'boolean') return value ? '1' : '0';
  const text = String(value);
  return entry?.choices?.find((c) => c.value === text)?.value ?? entry?.choices?.find((c) => lower(c.label) === lower(text))?.value ?? text;
}

function createChoosing(call) {
  const { input, wizard } = call;
  const { store, settings, plateTarget, parts, files, settled } = wizard;
  const out = { matched: {}, taken: [], refused: [], not_tried: [], replaced: [] };
  const table = () => store.get().settingsTable;
  const nameFault = (kind, given, found) => (found.code === 'claude.ambiguous_name' ? ambiguousName : noSuchName)(kind, given, found.choices);
  const refusedAs = (name, value, why, more = {}) => { out.refused.push({ ...more, name, value, why }); return false; };
  const notNamed = (kind, given, found) => { const report = nameFault(kind, given, found); return refusedAs(kind, given, report.message, { found: report.found }); };
  const took = (name, more = {}) => out.taken.push({ ...more, name, label: labelOf(wizard, name) });

  // What `change` takes away of the plate's changes and of the parts' own settings is named.
  const held = () => [
    ...settings.changes().map((c) => ({ part: null, ...c })),
    ...parts.rows().flatMap((r) => partChangesOf(settings, r.key).map((c) => ({ part: r.key, ...c }))),
  ];
  async function keepingTrack(change) {
    const before = held();
    await change();
    await settled();
    const after = held();
    for (const c of before) {
      if (!after.some((a) => a.part === c.part && a.name === c.name)) out.replaced.push({ ...(c.part ? { part: c.part } : {}), name: c.name, label: labelOf(wizard, c.name), value: c.value });
    }
  }

  async function printer() {
    const state = store.get();
    const entries = choiceEntries(contextOf(state));
    let key;
    if (input.printer !== undefined) {
      const found = findPrinter(input.printer, contextOf(state).printers, { configurations: call.user.configurations });
      if (!found.item) return notNamed('printer', input.printer, found);
      const { id, name } = found.item;
      out.matched.printer = found.matched;
      if (state.plate.target?.printer === id) return true;
      key = `p:${id}`;
      if (!entries.some((e) => entryKey(e) === key)) return refusedAs('printer', input.printer, NOT_IN_USE_YET(name));
    } else {
      const field = printerField(state);
      const types = field.kind === 'types' ? field.rows.map((r) => ({ name: r.label, model: r.label, key: r.key }))
        : entries.filter((e) => e.type).map((e) => ({ name: e.model, model: e.model, key: entryKey(e) }));
      const found = findPrinter(input.printer_type, types, {});
      if (!found.item) return notNamed('printer', input.printer_type, found);
      ({ key } = found.item);
      out.matched.printer_type = found.matched;
    }
    const { group, plate } = chooseTarget(state, key);
    await keepingTrack(() => plateTarget.choose({ target: plate.target, nozzle: plate.nozzle, preselected: plate.nozzlePreselected === true, group }));
    return true;
  }

  // What is on the printer can be changed: which nozzle is on it now, and, for one that its model takes,
  // that it can be chosen once it is fitted.
  function onThePrinter(rows) {
    const { catalogPrinters, printers } = contextOf(store.get());
    const printer = printers.find((p) => p.id === store.get().plate.target?.printer);
    if (!printer) return [];
    const now = rows.find((r) => r.stateCls === 'green');
    const [taken] = wantedNozzle(nozzlesOf(catalogPrinters, printer.model), input.nozzle);
    return [now && NOZZLE_ON_IT_NOW(printer.name, now.label), taken && NOZZLE_ONCE_FITTED(nozzleWords(taken), printer.name)].filter(Boolean);
  }

  async function nozzle() {
    const { rows, chosen } = nozzleField(store.get());
    const keys = rows.map((r) => { const [size, flow] = r.key.split('|'); return { diameter_mm: Number(size), flow, key: r.key }; });
    const fitting = wantedNozzle(keys, input.nozzle);
    const one = fitting.find((n) => n.key === chosen) ?? fitting[0];
    if (!one) return refusedAs('nozzle', input.nozzle, [NOZZLES_ARE(rows.map((r) => r.label).join(', ')), ...onThePrinter(rows)].join(' '));
    await keepingTrack(async () => store.set(chooseNozzle(store.get(), one.key)));
    return true;
  }

  async function filament() {
    const state = store.get();
    const items = state.configuration.filaments.map((f) => ({ id: f.id, name: f.name, material: materialOf(f, state.catalogEntries) }));
    const found = findFilament(input.filament, items);
    if (!found.item) return notNamed('filament', input.filament, found);
    out.matched.filament = found.matched;
    const row = filamentField(state).rows.find((r) => r.key === found.item.name);
    if (row?.disabled) return refusedAs('filament', input.filament, row.title ?? `${row.state}.`);
    await keepingTrack(async () => settings.chooseFilament(found.item.name));
    return true;
  }

  async function profile() {
    const state = store.get();
    const own = state.configuration.filaments.find((f) => f.name === state.plate.filament)?.profiles ?? [];
    const found = findNamed(input.profile, own.map(({ id, name }) => ({ id, name })));
    if (!found.item) return notNamed('profile', input.profile, found);
    out.matched.profile = found.matched;
    await keepingTrack(async () => settings.chooseProfile(found.item.name));
    return true;
  }

  async function buildPlate() {
    const state = store.get();
    const word = Object.keys(BUILD_PLATE_NAMES).find((w) => w === input.build_plate || lower(BUILD_PLATE_NAMES[w]) === lower(input.build_plate));
    const offered = buildPlateField(state)?.rows.map((r) => ({ id: r.key, name: r.label })) ?? [];
    if (!word) return notNamed('build_plate', input.build_plate, findNamed(input.build_plate, offered));
    if (!(state.plate.buildPlates ?? []).includes(word)) {
      const { catalogPrinters } = contextOf(state);
      const taken = offeredBuildPlates({ catalogPrinters, type: state.plate.sliceFor, entries: null }) ?? [];
      const printerName = state.plate.target?.name ?? catalogPrinters.find((p) => p.name === state.plate.sliceFor?.printer)?.model;
      return refusedAs('build_plate', input.build_plate, taken.includes(word) ? BUILD_PLATE_NOT_FOR_FILAMENT(state.plate.filament, BUILD_PLATE_NAMES[word]) : BUILD_PLATE_NOT_ON_PRINTER(printerName, BUILD_PLATE_NAMES[word]));
    }
    store.set(chooseBuildPlate(state, word));
    await settled();
    return true;
  }

  // One value for the plate (`part` null) or for one part, in the page's own reading of it.
  function set(part, name, value, { filamentsToo = false } = {}) {
    const more = part ? { part } : {};
    const entry = settings.entry(name);
    if (!entry) return refusedAs(name, value, NO_SUCH_SETTING(name), more);
    const ofFilament = settings.kindOf(name) === 'filament';
    if (ofFilament !== filamentsToo) return refusedAs(name, value, ofFilament ? NOT_A_PRINT_SETTING(labelOf(wizard, name)) : NOT_A_FILAMENT_SETTING(labelOf(wizard, name)), more);
    if (part && !settings.setPartChange) return refusedAs(name, value, NO_PART_SETTINGS, more);
    if (part && !mayBeAParts(table(), entry)) return refusedAs(name, value, NO_ONE_PART(labelOf(wizard, name)), more);
    const text = written(entry, value);
    const read = part ? settings.setPartChange(part, name, text) : settings.set(name, text);
    if (read && read.ok === false) return refusedAs(name, value, read.report.message, more);
    out.taken.push({ ...more, name, label: labelOf(wizard, name), value: (part ? settings.partValue(part, name) : settings.value(name)) ?? text });
    return true;
  }

  // Supports and Bed adhesion are the page's menus, which set more than one setting; the infill and the
  // walls are their settings, so that a value the menu does not list is taken too.
  function quick(part, given) {
    if (given.infill !== undefined) set(part, nameOfQuick.infill, `${given.infill}%`);
    if (given.walls !== undefined) set(part, nameOfQuick.walls, given.walls);
    for (const [id, value] of [['supports', given.supports === undefined ? undefined : given.supports ? '1' : '0'], ['adhesion', ADHESION[given.adhesion]]]) {
      if (value === undefined) continue;
      const name = nameOfQuick[id];
      const entry = settings.entry(name);
      if (!entry) { refusedAs(name, given[id], NO_SUCH_SETTING(name), part ? { part } : {}); continue; }
      if (part && !settings.setPartQuick) { refusedAs(name, given[id], NO_PART_SETTINGS, { part }); continue; }
      if (part && !mayBeAParts(table(), entry)) { refusedAs(name, given[id], NO_ONE_PART(labelOf(wizard, name)), { part }); continue; }
      if (part) settings.setPartQuick(part, id, value); else settings.setQuick(id, value);
      took(name, { ...(part ? { part } : {}), value: id === 'adhesion' ? given.adhesion : value });
    }
  }

  function resetPlate(names) {
    if (names === 'all') {
      settings.resetAll();
      if (settings.resetPart) for (const { key } of parts.rows()) settings.resetPart(key, 'all');
      return;
    }
    for (const name of names) { if (settings.entry(name)) settings.reset(name); else refusedAs(name, null, NO_SUCH_SETTING(name)); }
  }

  const resetOf = (reset) => (reset === 'all' || Array.isArray(reset) ? reset : [reset]);
  const given = ['infill', 'walls', 'supports', 'adhesion'];
  async function changes() {
    if (input.reset !== undefined) await keepingTrack(async () => resetPlate(resetOf(input.reset)));
    if (input.filament_settings || input.as_designed !== undefined) await readFilamentValues(wizard);
    quick(null, input);
    for (const [name, value] of Object.entries(input.settings ?? {})) set(null, name, value);
    for (const [name, value] of Object.entries(input.filament_settings ?? {})) set(null, name, value, { filamentsToo: true });
    asDesigned();
    for (const { key, one } of (input.for_parts ?? []).map((p) => ({ key: partNamed(wizard, p.part), one: p }))) {
      if (one.reset !== undefined && settings.resetPart) await keepingTrack(async () => settings.resetPart(key, resetOf(one.reset)));
      quick(key, one);
      for (const [name, value] of Object.entries(one.settings ?? {})) set(key, name, value);
    }
  }

  // What the design files ask for, taken: of every part, with what a file asks for the whole plate, or
  // of the parts named.
  function asDesigned() {
    const { as_designed: wanted } = input;
    if (wanted === undefined) return;
    const asks = files.map((f) => f.asks_for).filter(Boolean);
    if (wanted === 'all') {
      for (const a of asks) {
        for (const s of a.settings) set(null, s.name, s.value);
        for (const s of a.filament_settings) set(null, s.name, s.value, { filamentsToo: true });
      }
    }
    const keys = wanted === 'all' ? [...new Set(asks.flatMap((a) => a.parts.map((p) => p.part)))]   : [wanted].flat().map((p) => partNamed(wizard, p));
    for (const key of keys) {
      const asked = asks.flatMap((a) => a.parts).filter((p) => p.part === key).flatMap((p) => p.settings);
      if (!asked.length && wanted !== 'all') refusedAs('as_designed', null, NOTHING_ASKED(parts.rows().find((r) => r.key === key).name), { part: key });
      for (const s of asked) set(key, s.name, s.value);
    }
  }

  const notTried = (names) => {
    for (const name of names) if (input[name] !== undefined) out.not_tried.push({ name, value: input[name] });
  };
  const CHANGES = [...given, 'settings', 'filament_settings', 'reset', 'as_designed', 'for_parts'];

  async function run() {
    // names of parts are matched first: one that fits none refuses the whole call and changes nothing
    for (const p of [...(input.for_parts ?? []).map((f) => f.part), ...(input.as_designed === undefined || input.as_designed === 'all' ? [] : [input.as_designed].flat())]) partNamed(wizard, p);
    await settled();
    if ((input.printer !== undefined || input.printer_type !== undefined) && !await printer()) {
      notTried(['nozzle', 'filament', 'profile', 'build_plate', ...CHANGES]);
      return;
    }
    if (input.nozzle !== undefined) await nozzle();
    let stands = true;
    if (input.filament !== undefined && !await filament()) { notTried(['profile', ...CHANGES]); stands = false; }
    if (stands && input.profile !== undefined && !await profile()) { notTried(CHANGES); stands = false; }
    if (input.build_plate !== undefined) await buildPlate();
    if (stands) await changes();
    await settled();
  }
  return { run, out };
}

async function chooseSettings(call) {
  const { input, wizard } = call;
  if (input.printer !== undefined && input.printer_type !== undefined) refuse(badInput('printer or printer_type', 'is taken, and only one of them'));
  const choosing = createChoosing(call);
  await choosing.run();
  const { matched, taken, refused, not_tried: notTried, replaced } = choosing.out;
  const forClaude = (list) => list.map((one) => (one.part ? { ...one, part: partIdOf(wizard, one.part) } : one));
  const lines = [];
  for (const key of new Set(replaced.map((r) => r.part ?? null))) {
    const labels = replaced.filter((r) => (r.part ?? null) === key).map((r) => r.label).join(', ');
    lines.push({ kind: 'note', text: key ? PART_SETTINGS_CLEARED(wizard.parts.rows().find((r) => r.key === key)?.name ?? 'The part', labels) : CHANGES_CLEARED(labels) });
  }
  for (const r of refused) lines.push({ kind: 'problem', text: r.why });
  return plateAnswer(call, {
    ...(Object.keys(matched).length ? { matched } : {}), taken: forClaude(taken), refused: forClaude(refused), not_tried: notTried, replaced: forClaude(replaced),
  }, { lines, picture: null });
}

// ---- the tools
const text = (description) => ({ type: 'string', ...(description ? { description } : {}) });
const NOZZLE = {
  type: 'object', additionalProperties: false, required: ['diameter_mm'], description: 'A nozzle by its diameter and, where the printer has both, its flow.',
  properties: { diameter_mm: { type: 'number' }, flow: { type: 'string', enum: ['standard', 'high_flow'] } },
};
const VALUES = (description) => ({ type: 'object', description, additionalProperties: { type: ['string', 'number', 'boolean'] } });
const QUICK_INPUTS = {
  infill: { type: 'number', minimum: 0, maximum: 100, description: 'Infill in percent.' },
  walls: { type: 'integer', minimum: 0, maximum: 1000, description: 'The number of walls.' },
  supports: { type: 'boolean', description: 'Supports on or off.' },
  adhesion: { type: 'string', enum: Object.keys(ADHESION), description: 'Bed adhesion.' },
};
const RESET = (description) => ({ type: ['string', 'array'], items: text(), description });
const MATCHED_ONE = { type: 'object', properties: { given: text(), id: orNull('string'), name: text(), by: text() } };
const MATCHED = { type: 'object', description: 'What each name given was taken to be.', properties: { printer: MATCHED_ONE, printer_type: MATCHED_ONE, filament: MATCHED_ONE, profile: MATCHED_ONE } };
const ANY = { description: 'As it was given.' };

export const tools = [
  {
    name: 'see_filaments', title: 'See filaments and profiles', readOnly: true, destructive: false, idempotent: true, needsPlate: false,
    description: 'Lists the filaments of a printer\'s configuration and their profiles: the material, whether the filament can be used on the printer and nozzle, what each profile is for, and its layer height, line width, walls, infill, supports and bed adhesion, worked out for the nozzle. Without printer and configuration it takes the printer a new plate would be laid out for; without nozzle, the one fitted. Give nozzle to compare the profiles for another one before the person changes it. With profile, the settings that the profile sets itself are listed too. The ids are those choose_settings takes; they stay until the filament or profile is removed.',
    inputSchema: inputOf({
      printer: text('A printer\'s id or name, or its model such as H2S.'), configuration: text('A configuration\'s id or name.'), nozzle: NOZZLE,
      filament: text('A filament\'s id or name, or a material such as PETG.'), profile: text('A profile\'s id or name.'),
    }),
    outputSchema: outputOf({ configuration: text(), printer: orNull('string'), printer_type: orNull('string'), filaments: { type: 'array', items: { ...FILAMENT_SCHEMA, properties: { ...FILAMENT_SCHEMA.properties, why_not: text() } } }, matched: MATCHED, more: PLATE_VIEW.more }, ['filaments', 'lines']),
    run: seeFilaments,
  },
  {
    name: 'search_settings', title: 'Find settings', readOnly: true, destructive: false, idempotent: true, needsPlate: true,
    description: 'Finds Orca Slicer\'s print settings and filament settings by words, by group or by name, at most 30 at once. For each: what it does, its unit, limits and choices, and whether one part can have its own value. With plate, also its value on that plate, the profile\'s value, and the value of each part that has its own. choose_settings takes the names and values. When there are more than 30, more words or a group narrow the list.',
    inputSchema: inputOf({
      plate: PLATE, words: text('Words that the setting\'s name, group or explanation has, all of them.'), group: text('A group or section, by its whole name, such as Walls.'),
      names: { type: 'array', items: text(), minItems: 1, maxItems: 30, description: 'Settings by their names, such as wall_loops.' }, of: { type: 'string', enum: ['print', 'filament'] },
    }),
    outputSchema: outputOf({
      settings: {
        type: 'array', items: {
          type: 'object', properties: {
            name: text(), label: text(), of: text(), section: text(), group: text(), explanation: text(), unit: orNull('string'),
            limits: { type: ['object', 'null'], properties: { min: orNull('number'), max: orNull('number'), above_min: { type: 'boolean', description: 'true: min itself is not allowed.' } } },
            choices: { type: ['array', 'null'], items: { type: 'object', properties: { value: text(), label: text() } } }, value: orNull('string'), profile_value: orNull('string'),
            for_one_part: { type: 'boolean' }, part_values: { type: 'array', items: { type: 'object', properties: { part: text(), value: text() } } },
          },
        },
      },
      more: PLATE_VIEW.more,
    }, ['settings', 'lines']),
    run: searchSettings,
  },
  {
    name: 'choose_settings', title: 'Choose the printer, filament and settings', readOnly: false, destructive: false, idempotent: true, needsPlate: true,
    description: 'Sets what a plate is printed on and with, in this order: printer or printer type, nozzle, filament, profile, build plate, then the changes: reset, infill, walls, supports, bed adhesion, settings, filament_settings, as_designed and for_parts. Only what is given changes. Each value is taken or refused by itself: refused says why, and not_tried holds what depended on a refused one. Another filament or profile clears the changes and the parts\' own settings, which replaced names. as_designed takes the settings that the design files ask for, of all parts or of those named. for_parts gives a part settings of its own, which hold for all its instances over those of the plate; search_settings says which settings allow it.',
    inputSchema: inputOf({
      plate: PLATE, printer: text('A printer\'s id or name, or its model such as H2S.'), printer_type: text('A printer model that no printer stands for, whose parts are only sliced and downloaded.'),
      nozzle: NOZZLE, build_plate: text('The word or the name of a build plate, from make_plate.'), filament: text('A filament\'s id or name, or a material such as PETG.'), profile: text('A profile\'s id or name.'),
      ...QUICK_INPUTS, settings: VALUES('Print settings by name, with their values, such as {"wall_loops": 5}.'), filament_settings: VALUES('Filament settings by name, with their values.'),
      reset: RESET('all puts every setting back to the profile\'s value, those of the parts too; a list of names, those settings of the plate.'),
      as_designed: RESET('all, or a list of parts by id or name.'),
      for_parts: {
        type: 'array', minItems: 1, maxItems: 25,
        items: { type: 'object', additionalProperties: false, required: ['part'], properties: { part: text('A part\'s id or name.'), ...QUICK_INPUTS, settings: VALUES('Print settings by name, with their values.'), reset: RESET('all, or a list of names: the part has the plate\'s values again.') } },
      },
    }, ['plate']),
    outputSchema: outputOf({
      matched: MATCHED,
      taken: { type: 'array', items: { type: 'object', properties: { part: text(), name: text(), label: text(), value: text() } } },
      refused: { type: 'array', items: { type: 'object', properties: { part: text(), name: text(), value: ANY, why: text(), found: { type: 'array', description: 'What there is to choose from.', items: { type: 'object' } } } } },
      not_tried: { type: 'array', items: { type: 'object', properties: { name: text(), value: ANY } } },
      replaced: { type: 'array', description: 'The changes that are gone.', items: { type: 'object', properties: { part: text(), name: text(), label: text(), value: text() } } },
      ...PLATE_VIEW,
    }, ['taken', 'refused', 'not_tried', 'plate', 'next', 'lines']),
    run: chooseSettings,
  },
];
