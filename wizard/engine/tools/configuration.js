// The configuration tools of the plate engine: filaments, profiles, printers and printer connectors of
// a configuration, what the configuration area of the page does. Every save is worked out by the same
// modules as the page's (download-types.js, filament-changes.js, profile-saves.js, import-steps.js,
// put-back.js, profile-from-plate.js) and written by saving.js, on the revision read in the same call.
// A change another person saved first is refused with who and when, and nothing is merged.
import { addProfile, filamentOf, newItemId, profileOf } from '../../src/config/differences.js';
import { addChoices, downloadAddition, downloadRemoval, downloadRows, entryOf as downloadEntryOf } from '../../src/config/download-types.js';
import { addLimit, groupScopeOf, newFilaments, searchView } from '../../src/config/filaments/catalog-search.js';
import { additionSave, removalSave, renameDirty, renameSave } from '../../src/config/filaments/filament-changes.js';
import { nameProblem as filamentNameProblem, onlyFilament } from '../../src/config/filaments/filament-model.js';
import { HISTORY_PATH, historyView } from '../../src/config/history/history-model.js';
import { isConflict, putBackFailure, putBackFields, readEntry, sendSave } from '../../src/config/history/put-back.js';
import { createConnectorForm } from '../../src/config/printers/connector-form.js';
import { saveId } from '../../src/config/printers/ids.js';
import { createPairTask } from '../../src/config/printers/pair-task.js';
import { NOZZLES_MAX, nameProblem as printerNameProblem, printerNamesTaken, sameNozzle } from '../../src/config/printers/printers-model.js';
import { FLOWS, entryOf as settingOf, followsNozzle, isPerVariant, lostSettings, splitValues } from '../../src/config/profile-changes.js';
import {
  addLine, cleanTyped, createProfileValues, draftDirty, draftOf, nameProblem as profileNameProblem, purposeProblem,
} from '../../src/config/profiles/profile-model.js';
import { editSave, profileRemoval, removalOff } from '../../src/config/profiles/profile-saves.js';
import { makeSaveId, savedWhen } from '../../src/config/saving.js';
import { PROFILES_MAX, choiceProblems, settleTargets, startingChoices } from '../../src/config/slicer-import/import-plan.js';
import { importReady, importSave, modelsFor, readSlicerFiles, refusedWords, rowLines } from '../../src/config/slicer-import/import-steps.js';
import { createConfigurationView } from '../../src/config/view.js';
import { changeName } from '../../src/panel/advanced-rules.js';
import { nameKey } from '../../src/panel/typed-names.js';
import { targetFor } from '../../src/printer-choice.js';
import { nozzlesOf } from '../../src/printer-type.js';
import { withChanges } from '../../src/profile-from-plate.js';
import { LINE_SENTENCE } from '../../src/sentences/config-sentences.js';
import { FILAMENTS_ONLY } from '../../src/sentences/filaments-sentences.js';
import { IMPORT_FILE_FAULTS, IMPORT_PROFILES_AT_MOST } from '../../src/sentences/import-sentences.js';
import {
  ALREADY_THERE, CHANGED_NOT_READ, CONNECTOR_WAITING, FILES_CHANGED_NOTHING, NOTHING_TO_CHANGE, SAVED_MEANWHILE, SAVED_MEANWHILE_UNKNOWN, SAVE_CONFLICT_REMEDY,
  refusedInput,
} from '../../src/sentences/print-tool-sentences.js';
import { PRINTER_NAME_TAKEN } from '../../src/sentences/printers-sentences.js';
import { ambiguousName, badInput, noSuchName } from '../../src/sentences/tool-sentences.js';
import {
  FILAMENT_SCHEMA, PROFILE_SCHEMA, answered, configurationOf, filamentFacts, inputOf, isoOf, named, orNull, outputOf, profileFacts,
  readFilaments, readPrinters, refuse, savingFor, settingsTableOf, typeAndNozzleOf,
} from '../profile-facts.js';
import { findNamed } from '../words.js';

const OFFERED_PATH = '/api/catalog/offered';
const SHOWN_MAX = 50;
const ENTRIES_AT_ONCE = 20;
const FOUND_ROWS_MAX = 60;
const list = (v) => (Array.isArray(v) ? v : []);
const ok = (text) => ({ kind: 'ok', text });
const note = (text) => ({ kind: 'note', text });
const caution = (text) => ({ kind: 'caution', text });
const check = (problem) => { if (problem) refuse(refusedInput(problem)); };
const filesOn = () => process.env.PENGUIN_CLAUDE_FILES === 'on';

// The one of `names` that the input has.
function oneOf(input, names) {
  const given = names.filter((n) => input[n] !== undefined);
  if (given.length !== 1) refuse(badInput(names.join(' or '), names.length > 1 ? 'is needed, and only one of them' : 'is needed'));
  return given[0];
}

// ---- reading

// What the page's modules for a configuration's screens work on: the configuration area's own view.
function viewOf(call, { id, name }, table, printers) {
  const state = {
    user: { id: call.user.id, name: call.user.name }, group: id, groups: call.user.configurations, configurations: call.user.configurations,
    settingsTable: table, printers,
  };
  return createConfigurationView({ store: { get: () => state, subscribe: () => () => {} }, api: call.wizard.api, configuration: id, name: () => name });
}

// The configuration `given` names, as a screen of the configuration area has it.
async function open(call, given) {
  const { id, name } = configurationOf(call, given);
  const [got, table, printers] = await Promise.all([savingFor(call).read(id), settingsTableOf(call), readPrinters(call)]);
  if (!got.ok) refuse(got.report);
  return { id, name, read: got.read, configuration: got.read.configuration, table, printers, view: viewOf(call, { id, name }, table, printers) };
}

// The printer type and nozzle a configuration's filaments and profiles are given for: its first
// printer's as new parts start, else its first printer type for download, else the built-in default's.
function typeOf(at, configuration) {
  const catalogPrinters = at.table.catalog.printers;
  const printers = at.printers.printers.filter((p) => p.configuration === at.id);
  const { target } = targetFor({
    configurations: [{ id: at.id }], printers, catalogPrinters, downloadPrinters: list(configuration.download_printers).map((d) => ({ ...d, configuration: at.id })),
  });
  return target.printer_type ?? typeAndNozzleOf(printers.find((p) => p.id === target.printer), catalogPrinters).type;
}
const workedOut = (call, at, read = at.read) => readFilaments(call, { configuration: at.id, read, table: at.table, type: typeOf(at, read.configuration) });

const filamentIn = (id) => (worked) => filamentFacts(worked.resolved.filaments.find((f) => f.id === id), worked);
const profileIn = (filament, id) => (worked) => profileFacts(worked.resolved.filaments.find((f) => f.id === filament).profiles.find((p) => p.id === id), worked);

// ---- saving

function savedMeanwhile(call, read, code) {
  const saved = read?.differences?.saved;
  const at = Date.parse(saved?.at);
  const message = saved?.by?.name && Number.isFinite(at) ? SAVED_MEANWHILE(saved.by.name, savedWhen(at, call.now, call.offsetMin)) : SAVED_MEANWHILE_UNKNOWN;
  return refuse({ code, message, remedy: SAVE_CONFLICT_REMEDY, retryable: false });
}

// One save on the read of this call: {entry, message}, `entry` its id, which is the History entry's.
async function save(call, at, spec) {
  const entry = makeSaveId();
  // (the page shows a refusal's words alone, and a tool gives its code too)
  let report = null;
  const api = {
    ...call.wizard.api,
    async put(...args) { const answer = await call.wizard.api.put(...args); report = answer.report ?? null; return answer; },
  };
  const outcome = await savingFor(call, { api, newSaveId: () => entry }).save({ group: at.id, read: at.read, ...spec });
  if (outcome.kind === 'saved') return { entry, message: outcome.message };
  if (outcome.kind === 'conflict') return savedMeanwhile(call, outcome.read, report.code);
  return refuse({ ...report, message: outcome.what, remedy: outcome.todo });
}

// What was saved, as the configuration has it now; null when it could not be read again, since the
// save is made all the same.
async function after(call, at, pick) {
  const got = await savingFor(call).read(at.id);
  if (!got.ok) return null;
  try { return pick(await workedOut(call, at, got.read)); } catch { return null; }
}
const savedLines = (message, shown) => [ok(message), ...(shown ? [] : [caution(CHANGED_NOT_READ)])];

const filamentNamed = (at, given) => named('filament', given, findNamed(given, at.configuration.filaments));
const offeredOf = (call) => answered(call.wizard.api.get(OFFERED_PATH), OFFERED_PATH, (b) => (Array.isArray(b?.filaments) ? null : 'filaments is not a list'));

// ---- the filaments

async function searchCatalog(call) {
  const { input } = call;
  const [at, offered] = await Promise.all([open(call, input.configuration), offeredOf(call)]);
  const catalogPrinters = at.table.catalog.printers;
  const among = (kind, given, all) => (given === undefined ? '' : named(kind, given, findNamed(given, [...new Set(all.filter(Boolean))].sort().map((name) => ({ name })))).name);
  let model = 'yours';
  if (input.printer !== undefined) {
    const mine = at.printers.printers.filter((p) => p.configuration === at.id);
    const models = [...new Set(catalogPrinters.map((p) => p.model))].map((name) => ({ name, model: name }));
    ({ model } = named('printer', input.printer, findNamed(input.printer, [...mine, ...models])));
  }
  const filters = {
    query: input.words ?? '', printer: model,
    brand: among('brand', input.brand, offered.filaments.map((f) => f.vendor)), material: among('material', input.material, offered.filaments.map((f) => f.material)),
  };
  const look = (printer) => searchView(offered, { ...filters, printer }, groupScopeOf(at.view.store.get(), at.configuration), at.configuration, catalogPrinters);
  const fitting = look(model);
  const elsewhere = fitting.rows.length === 0 && input.printer === undefined;
  const view = elsewhere ? look('all') : fitting;
  const shown = view.rows.slice(0, SHOWN_MAX);
  return {
    structured: {
      filaments: shown.map((row) => {
        const own = offered.filaments.find((f) => f.alias === row.alias);
        return { catalog_id: row.alias, name: row.alias, brand: own.vendor ?? null, material: own.material ?? null, fits: !elsewhere, notes: row.lines.map((l) => l.text) };
      }),
      ...(view.rows.length > shown.length ? { more: view.rows.length - shown.length } : {}),
      lines: view.empty ? [note(view.empty)] : [],
    },
  };
}

// An addition under a name of its own: the page's own save, its filament named so.
function namedAs(spec, id, name) {
  return {
    ...spec, itemName: name, line: { ...spec.line, name },
    apply: (differences, at) => {
      const next = spec.apply(differences, at);
      return { ...next, filaments: { ...next.filaments, added: next.filaments.added.map((f) => (f.id === id ? { ...f, name } : f)) } };
    },
  };
}

async function saveFilament(call) {
  const { input } = call;
  const which = oneOf(input, ['catalog_id', 'filament']);
  const at = await open(call, input.configuration);
  const name = input.name === undefined ? null : cleanTyped(input.name).trim();
  const unchanged = async (id, line) => ({ structured: { filament: filamentIn(id)(await workedOut(call, at)), entry: null, lines: [note(line)] } });
  const saved = async (id, called, { entry, message }) => {
    const shown = await after(call, at, filamentIn(id));
    return { structured: { filament: shown ?? { id, name: called }, entry, lines: savedLines(message, shown) } };
  };

  if (which === 'filament') {
    const filament = filamentNamed(at, input.filament);
    if (name === null) refuse(badInput('name', 'is needed to rename a filament'));
    check(filamentNameProblem(name, at.configuration, filament.id));
    if (!renameDirty(filament, name)) return unchanged(filament.id, NOTHING_TO_CHANGE);
    return saved(filament.id, name, await save(call, at, renameSave(filament, name)));
  }

  const offered = await offeredOf(call);
  const { name: alias } = named('catalog_filament', input.catalog_id, findNamed(input.catalog_id, offered.filaments.map((f) => ({ id: f.alias, name: f.alias }))));
  // asked for a second time: it is there under the name it would be given
  const wanted = name ?? newFilaments([alias], { filaments: [] }, newItemId)[0].filament.name;
  const there = at.configuration.filaments.find((f) => f.catalog_filament === alias && nameKey(f.name) === nameKey(wanted));
  if (there) return unchanged(there.id, ALREADY_THERE(there.name));
  if (name !== null) check(filamentNameProblem(name, at.configuration, null));
  check(addLimit(at.configuration, 1).reason);
  const { save: spec, ids: [id] } = additionSave([alias], at.configuration, newItemId);
  return saved(id, name ?? spec.itemName, await save(call, at, name === null ? spec : namedAs(spec, id, name)));
}

// ---- the profiles

// The settings given, put into the draft as a profile's advanced settings put what is typed. A filament
// setting kept for each nozzle flow is written for `flow`, or for both without one.
function setValues(draft, { settings = {}, filament_settings: filamentSettings = {}, flow }, table) {
  const values = createProfileValues({ draft, table, base: () => undefined });
  for (const [where, given, kind, words] of [['settings', settings, 'print', 'a print setting'], ['filament_settings', filamentSettings, 'filament', 'a filament setting']]) {
    for (const [name, value] of Object.entries(given)) {
      if (settingOf(table, name)?.kind !== kind) refuse(badInput(`${where}.${name}`, `is not ${words} that PenguinSlicer has`));
      if (followsNozzle(table, name)) refuse(badInput(`${where}.${name}`, 'cannot be kept in a profile, because it follows the nozzle'));
      if (value === null) { values.reset(name); continue; }
      for (const f of isPerVariant(table, name) ? (flow ? [flow] : FLOWS) : [undefined]) {
        const read = values.set(name, String(value), f);
        if (!read.ok) refuse(read.report);
      }
    }
  }
}

// The plate's changes put into the draft, as Save as profile does. Gives the settings of single parts,
// which no profile holds: [{part, labels}].
function takePlate(call, draft, table, flow, start) {
  const { settings, storage } = call.wizard;
  const changes = Object.fromEntries(settings.changes().map((c) => [c.name, c.value]));
  const taken = withChanges(splitValues(draft.values, table, start), changes, table, flow);
  draft.values = { ...taken.overrides, ...taken.filament_overrides };
  const labelOf = (name) => { const found = settingOf(table, name); return found ? changeName(found.entry, table) : name; };
  return list(storage.plate().parts).filter((p) => p.changes && Object.keys(p.changes).length).map((p) => ({ part: `${p.sha256}.${p.units}`, labels: Object.keys(p.changes).map(labelOf) }));
}

async function saveProfile(call) {
  const { input } = call;
  const at = await open(call, input.configuration);
  const { table } = at;
  const filament = filamentNamed(at, input.filament);
  const name = input.name === undefined ? null : cleanTyped(input.name).trim();
  if (input.profile === undefined && name === null) refuse(badInput('name', 'is needed for a new profile'));
  const plate = input.from_plate === undefined ? null : call.wizard.store.get().plate;
  if (plate && !call.wizard.settings) refuse(badInput('from_plate', 'must be the id of a plate that is there'));

  // a new one starts from the plate's own profile, where its changes are saved, else from the filament's first
  const held = input.profile === undefined ? null : named('profile', input.profile, findNamed(input.profile, filament.profiles));
  const start = held ?? (plate && profileOf(at.configuration, filament.id, plate.profileId)) ?? filament.profiles[0];
  const draft = draftOf(start);
  if (!held) draft.purpose = name;
  if (name !== null) draft.name = name;
  if (input.purpose !== undefined) draft.purpose = cleanTyped(input.purpose).trim();
  if (input.layers !== undefined) draft.layers = input.layers;
  const notTaken = plate ? takePlate(call, draft, table, input.flow ?? plate.nozzle?.flow ?? 'standard', start) : null;
  if (input.lost_settings === 'drop') draft.drop = lostSettings(start, table);
  setValues(draft, input, table);

  // the same new profile asked for a second time is there already
  const same = held ? null : filament.profiles.find((p) => nameKey(p.name) === nameKey(name));
  const profile = held ?? (same && !draftDirty({ ...draft, name: same.name }, same) ? same : null);
  const more = notTaken ? { not_taken: notTaken } : {};
  check(profileNameProblem(draft.name, filament, profile?.id ?? null));
  check(purposeProblem(draft.purpose));
  if (profile && (profile === same || !draftDirty(draft, profile))) {
    return { structured: { profile: profileIn(filament.id, profile.id)(await workedOut(call, at)), entry: null, ...more, lines: [note(NOTHING_TO_CHANGE)] } };
  }
  if (!profile && filament.profiles.length >= PROFILES_MAX) check(IMPORT_PROFILES_AT_MOST(filament.name));
  const id = profile?.id ?? newItemId();
  const { entry, message } = await save(call, at, profile ? editSave({ draft, filament, profile, table }) : addition({ draft, filament, id, table, start }));
  const shown = await after(call, at, profileIn(filament.id, id));
  return { structured: { profile: shown ?? { id, name: draft.name }, entry, ...more, lines: savedLines(message, shown) } };
}

// A new profile with its values, as one save.
function addition({ draft, filament, id, table, start }) {
  const values = Object.fromEntries(Object.entries(draft.values).filter(([name]) => !draft.drop.includes(name)));
  const made = { id, name: draft.name, purpose: draft.purpose, layers: draft.layers, ...splitValues(values, table, start) };
  return {
    apply: (differences, now) => addProfile(differences, now.configuration, filament.id, made),
    line: addLine(draft.name, filament), item: (c) => filamentOf(c, filament.id), itemName: filament.name, onItem: false,
  };
}

// ---- the import

// A file of the call, as the page's file input gives one.
const asFile = ({ name, bytes }) => ({ name, size: bytes.byteLength, arrayBuffer: async () => bytes.slice().buffer });
const keysInOrder = (values) => JSON.stringify(Object.entries(values ?? {}).sort());
const alike = (a, b) => keysInOrder(a) === keysInOrder(b);

// Whether what `row` would add is there already, as the same import left it: its name without the
// number that a name already taken gets, with the same changes.
function isThere(row, { name }, configuration) {
  const names = [nameKey(name), nameKey(name.replace(/ \d+$/, ''))];
  const has = (item) => names.includes(nameKey(item.name));
  return row.kind === 'filament'
    ? configuration.filaments.some((f) => f.catalog_filament === row.alias && has(f) && f.profiles.some((p) => alike(p.filament_overrides, row.overrides)))
    : configuration.filaments.some((f) => f.profiles.some((p) => has(p) && p.layers === row.layers && alike(p.overrides, row.overrides)));
}

async function importFiles(call) {
  const { input } = call;
  oneOf(input, filesOn() ? ['uploads', 'files'] : ['uploads']);
  const at = await open(call, input.configuration);
  const got = await readSlicerFiles({
    files: call.files.map(asFile), api: at.view.api, table: () => at.table, models: () => modelsFor(at.view.store.get(), at.configuration),
  });
  if (got.fault) refuse(got.fault);
  const { rows, refused, faults } = got.found;
  const choices = startingChoices(rows, at.configuration);
  const kindOf = (row) => (row.kind === 'print' ? 'profile' : row.kind ?? 'file');
  const about = (row) => ({ key: row.id, kind: kindOf(row), name: choices.get(row.id).name });

  if (input.take === undefined) {
    const all = [
      ...rows.map((r) => ({ ...about(r), notes: rowLines(r).map((l) => l.text) })),
      ...faults.map((f) => ({ key: null, kind: 'file', name: f.file, cannot: IMPORT_FILE_FAULTS[f.fault] })),
      ...refused.map((r) => ({ key: null, kind: kindOf(r), name: cleanTyped(r.source), cannot: refusedWords(r) })),
    ];
    const found = all.slice(0, FOUND_ROWS_MAX);
    return { structured: { found, ...(all.length > found.length ? { more: all.length - found.length } : {}), lines: rows.length ? [note(FILES_CHANGED_NOTHING)] : [] } };
  }

  const keys = rows.map((r) => ({ id: r.id, name: choices.get(r.id).name }));
  const wanted = new Set(input.take.map((key) => (keys.some((k) => k.id === key) ? key : refuse(noSuchName('key', key, keys)))));
  const there = rows.filter((r) => wanted.has(r.id) && isThere(r, choices.get(r.id), at.configuration));
  const lines = there.map((r) => note(ALREADY_THERE(choices.get(r.id).name.replace(/ \d+$/, ''))));
  const adding = rows.filter((r) => wanted.has(r.id) && !there.includes(r));
  for (const row of rows) choices.get(row.id).ticked = adding.includes(row);
  if (!adding.length) return { structured: { added: [], entry: null, lines: lines.length ? lines : [note(NOTHING_TO_CHANGE)] } };
  settleTargets(rows, choices, at.configuration);
  if (!importReady(rows, choices, at.configuration)) {
    const { names, limit } = choiceProblems(rows, choices, at.configuration);
    check(limit ?? [...names.values()][0]);
  }
  const { save: spec, messages } = importSave({ rows, choices, configuration: at.configuration, newId: newItemId, table: () => got.table });
  const { entry } = await save(call, at, spec);
  return { structured: { added: adding.map(about), entry, lines: [...messages.map(ok), ...lines] } };
}

// ---- taking away, and the History

async function deleteFrom(call) {
  const { input } = call;
  const which = oneOf(input, ['filament', 'profile', 'printer_type']);
  const at = await open(call, input.configuration);
  const gone = (removed, { entry, message }) => ({ structured: { removed: { kind: which, ...removed }, entry, lines: [ok(message)] } });

  if (which === 'filament') {
    const filament = filamentNamed(at, input.filament);
    check(onlyFilament(at.configuration) ? FILAMENTS_ONLY : null);
    return gone({ id: filament.id, name: filament.name }, await save(call, at, removalSave(filament)));
  }
  if (which === 'printer_type') {
    const catalogPrinters = at.table.catalog.printers;
    const row = named('printer_type', input.printer_type, findNamed(input.printer_type, downloadRows(at.configuration.download_printers, catalogPrinters).map((r) => ({ ...r, name: r.model }))));
    return gone({ id: null, name: row.text }, await save(call, at, downloadRemoval(row, catalogPrinters)));
  }
  const all = at.configuration.filaments.flatMap((filament) => filament.profiles.map((profile) => ({ id: profile.id, name: profile.name, filament, profile })));
  const found = findNamed(input.profile, all);
  // (two filaments may each have a Standard: each is told with its filament)
  if (found.code === 'claude.ambiguous_name') refuse(ambiguousName('profile', input.profile, found.choices.map((c) => ({ ...c, filament: all.find((p) => p.id === c.id).filament.name }))));
  const { filament, profile } = named('profile', input.profile, found);
  check(removalOff(filament));
  return gone({ id: profile.id, name: profile.name, filament: filament.name }, await save(call, at, profileRemoval({ filament, profile })));
}

async function seeHistory(call) {
  const { input } = call;
  const { id } = configurationOf(call, input.configuration);
  const body = await answered(call.wizard.api.get(HISTORY_PATH, { group: id }), HISTORY_PATH, (b) => (Array.isArray(b?.entries) ? null : 'entries is not a list'));
  const all = historyView(body, { groupId: id, nowMs: call.now, offsetMin: call.offsetMin }).entries;
  const placeOf = (given) => {
    const n = all.findIndex((e) => e.entry === given);
    return n === -1 ? refuse(noSuchName('history_entry', given, all.slice(0, ENTRIES_AT_ONCE).map((e) => ({ id: e.entry, name: e.head })))) : n;
  };
  const from = input.entry !== undefined ? placeOf(input.entry) : (input.before !== undefined ? placeOf(input.before) + 1 : 0);
  const shown = all.slice(from, from + (input.entry !== undefined ? 1 : ENTRIES_AT_ONCE));
  const left = input.entry !== undefined ? 0 : all.length - from - shown.length;
  return {
    structured: {
      entries: shown.map((e) => {
        const at = Date.parse(e.at);
        // (an entry of PenguinSlicer's own carries a date alone)
        const time = /^\d{4}-\d\d-\d\d$/.test(e.at) ? e.at : isoOf(at, call.offsetAt ? call.offsetAt(at) : call.offsetMin);
        return { entry: e.entry, at: time, by: e.by, via: body.entries.find((own) => own.entry === e.entry).via ?? null, lines: e.lines, can_put_back: e.putBack };
      }),
      ...(left > 0 ? { more: left } : {}),
      lines: [],
    },
  };
}

async function putBack(call) {
  const { input } = call;
  const { id, name } = configurationOf(call, input.configuration);
  const saving = savingFor(call);
  const got = await saving.read(id);
  if (!got.ok) refuse(got.report);
  const entry = await readEntry({ api: call.wizard.api, entry: input.entry, group: id, read: got.read });
  if (!entry.ok) refuse(entry.report);
  // (who saved it last, and when, is no part of what it holds)
  const held = ({ saved, ...differences }) => JSON.stringify(differences);
  if (held(got.read.differences ?? { format: 2 }) === held(entry.differences)) return { structured: { entry: null, put_back: input.entry, lines: [note(NOTHING_TO_CHANGE)] } };
  const saved = makeSaveId();
  const answer = await sendSave({ api: call.wizard.api, group: id, read: got.read, fields: putBackFields(input.entry, entry.differences), newSaveId: () => saved });
  if (!answer.ok && isConflict(answer)) {
    const newer = await saving.read(id);
    savedMeanwhile(call, newer.ok ? newer.read : null, answer.report.code);
  }
  if (!answer.ok) {
    const { what, todo } = putBackFailure(answer.report);
    refuse({ ...answer.report, message: what, remedy: todo });
  }
  const at = entry.differences.saved?.at;
  return { structured: { entry: saved, put_back: input.entry, lines: [ok(LINE_SENTENCE({ what: 'put_back', how: 'changed', name, ...(at ? { value: at } : {}) }, call.offsetMin))] } };
}

// ---- the printers and the printer connectors

const connectorFacts = ({ id, name, configuration, state }) => ({ id, name, configuration, state });

async function addConnector(call) {
  const { input } = call;
  const home = configurationOf(call, input.configuration);
  const [table, printers] = await Promise.all([settingsTableOf(call), readPrinters(call)]);
  const own = { ...printers, connectors: printers.connectors.filter((c) => c.configuration === home.id) };
  const view = viewOf(call, home, table, own);
  const task = createPairTask({ api: view.api, store: view.store });
  task.setCode(input.pairing_code);
  task.setName(cleanTyped(input.name));
  check(task.model().nameProblem);
  if (!task.model().canPair) refuse(badInput(input.name.trim() ? 'pairing_code' : 'name', 'is empty'));
  const paired = await task.pair();
  if (!paired.ok) refuse(paired.report);
  const now = (await readPrinters(call, { again: true })).connectors.find((c) => c.configuration === home.id && nameKey(c.name) === nameKey(paired.name));
  const took = Boolean(now) && now.state !== 'pairing';
  return {
    structured: {
      printer_connector: now ? connectorFacts(now) : { id: null, name: paired.name, configuration: home.id, state: 'pairing' }, took_token: took,
      lines: took ? [] : [note(CONNECTOR_WAITING(paired.name))],
    },
  };
}

const plainNozzle = ({ diameter_mm, flow }) => ({ diameter_mm, flow: flow ?? 'standard' });

async function changePrinter(call, { id, name: given, nozzles }) {
  const [table, printers] = await Promise.all([settingsTableOf(call), readPrinters(call)]);
  const printer = named('printer', id, findNamed(id, printers.printers));
  const beside = (items) => items.filter((p) => p.configuration === printer.configuration);
  const name = given === undefined ? printer.name : cleanTyped(given).trim();
  const had = list(printer.nozzles);
  const json = {};
  if (name !== printer.name) {
    check(printerNameProblem(name, printerNamesTaken({ printers: beside(printers.printers), additions: beside(printers.additions) }, printer.id), PRINTER_NAME_TAKEN));
    json.name = name;
  }
  if (nozzles !== undefined) {
    const known = [...nozzlesOf(table.catalog.printers, printer.model), ...had];
    const wrong = nozzles.find((n) => !known.some((o) => sameNozzle(o, n)));
    if (wrong) refuse(badInput('printer.nozzles', `holds a nozzle that PenguinSlicer does not slice for on a ${printer.model}`));
    const without = (one, other) => one.filter((n) => !other.some((o) => sameNozzle(o, n))).map(plainNozzle);
    const [added, removed] = [without(nozzles, had), without(had, nozzles)];
    if (added.length) json.nozzles_added = added;
    if (removed.length) json.nozzles_removed = removed;
  }
  const facts = (p) => ({ id: printer.id, name: p.name, configuration: printer.configuration, nozzles: list(p.nozzles).map(plainNozzle) });
  if (!Object.keys(json).length) return { structured: { printer: facts(printer), lines: [note(NOTHING_TO_CHANGE)] } };
  const path = `/api/printer/printers/${encodeURIComponent(printer.id)}`;
  const body = await answered(call.wizard.api.request('PATCH', path, { json: { save: saveId(), ...json }, group: printer.configuration }), path);
  return { structured: { printer: facts({ name: body.name ?? name, nozzles: body.nozzles ?? nozzles ?? had }), lines: [] } };
}

// A printer connector's screen, in the configuration it is in.
async function connectorForm(call, given) {
  const [table, printers] = await Promise.all([settingsTableOf(call), readPrinters(call)]);
  const connector = named('printer_connector', given, findNamed(given, printers.connectors));
  const home = call.user.configurations.find((c) => c.id === connector.configuration) ?? { id: connector.configuration, name: null };
  const view = viewOf(call, home, table, { ...printers, connectors: printers.connectors.filter((c) => c.configuration === home.id) });
  return { connector, form: createConnectorForm({ api: view.api, store: view.store, connectorId: connector.id }) };
}

async function changeConnector(call, { id, name, configuration }) {
  const { connector, form } = await connectorForm(call, id);
  const to = configuration === undefined ? connector.configuration : configurationOf(call, configuration).id;
  if (name !== undefined) form.setName(cleanTyped(name));
  form.setConfiguration(to);
  check(form.model().nameProblem);
  if (!form.dirty()) return { structured: { printer_connector: connectorFacts(connector), lines: [note(NOTHING_TO_CHANGE)] } };
  const saved = await form.save();
  // (the form closes itself on a printer connector that is gone, and says nothing)
  if (!saved.ok) refuse(saved.report ?? noSuchName('printer_connector', connector.name, []));
  return {
    structured: {
      printer_connector: connectorFacts({ ...connector, name: name === undefined ? connector.name : cleanTyped(name).trim(), configuration: to }), lines: saved.lines.map(ok),
    },
  };
}

async function addDownloadType(call, { configuration, printer_type: given, nozzle }) {
  const at = await open(call, configuration);
  const catalogPrinters = at.table.catalog.printers;
  const { models } = addChoices(catalogPrinters, []);
  const model = named('printer_type', given, findNamed(given, models.map((name) => ({ name })))).name;
  if (nozzle && !nozzlesOf(catalogPrinters, model).some((n) => sameNozzle(n, nozzle))) refuse(badInput('download_type.nozzle', `is not one that PenguinSlicer slices for on a ${model}`));
  const nozzleOf = (entry) => {
    const row = catalogPrinters.find((p) => p.name === entry.printer && p.nozzle_flow === entry.nozzle_flow);
    return { diameter_mm: row?.nozzle_diameter_mm ?? null, flow: entry.nozzle_flow };
  };
  const facts = (entry) => ({ configuration: at.id, printer_type: model, nozzle: nozzleOf(entry) });
  const held = downloadEntryOf(at.configuration, model, catalogPrinters);
  if (held && (!nozzle || sameNozzle(nozzleOf(held), nozzle))) return { structured: { download_type: facts(held), entry: null, lines: [note(ALREADY_THERE(model))] } };
  const choice = addChoices(catalogPrinters, at.configuration.download_printers, { model, diameter_mm: nozzle?.diameter_mm, flow: nozzle?.flow });
  check(choice.refusal);
  const { entry, message } = await save(call, at, downloadAddition(choice.entry, catalogPrinters));
  return { structured: { download_type: facts(choice.entry), entry, lines: [ok(message)] } };
}

const CHANGES = { printer: changePrinter, printer_connector: changeConnector, download_type: addDownloadType };
const changePrinters = async (call) => { const which = oneOf(call.input, Object.keys(CHANGES)); return CHANGES[which](call, call.input[which]); };

async function removePrinter(call) {
  const { input } = call;
  if (oneOf(input, ['printer', 'printer_connector']) === 'printer_connector') {
    const { connector, form } = await connectorForm(call, input.printer_connector);
    const removed = await form.remove();
    if (!removed.ok) refuse(removed.report);
    return { structured: { removed: { kind: 'printer_connector', id: connector.id, name: connector.name }, lines: [] } };
  }
  const printer = named('printer', input.printer, findNamed(input.printer, (await readPrinters(call)).printers));
  const path = `/api/printer/printers/${encodeURIComponent(printer.id)}`;
  await answered(call.wizard.api.request('DELETE', path, { group: printer.configuration }), path);
  return { structured: { removed: { kind: 'printer', id: printer.id, name: printer.name }, lines: [] } };
}

// ---- what Claude is told of them

const text = (description) => ({ type: 'string', ...(description ? { description } : {}) });
const CONFIGURATION = text('A configuration, by its id or its whole name, from see_printers.');
const BY_ID_OR_NAME = text('By its id or its whole name.');
const ENTRY = orNull('string', 'The entry of the configuration\'s History that holds this change; null when nothing changed.');
const VALUES = { type: 'object', additionalProperties: { type: ['string', 'number', 'null'] } };
const NOZZLE = {
  type: 'object', properties: { diameter_mm: { type: 'number' }, flow: { type: 'string', enum: ['standard', 'high_flow'] } }, required: ['diameter_mm', 'flow'], additionalProperties: false,
};
const NOZZLE_OUT = { type: 'object', properties: { diameter_mm: orNull('number'), flow: text() } };
const REMOVED = { type: 'object', properties: { kind: text(), id: orNull('string'), name: text(), filament: text() }, required: ['kind', 'name'] };
const CONNECTOR = {
  type: 'object',
  properties: { id: orNull('string'), name: text(), configuration: text(), state: text('pairing until the printer connector has taken its pairing, then online, offline or not_heard_from.') },
};
const IMPORTED = {
  type: 'array',
  items: { type: 'object', properties: { key: orNull('string'), kind: text(), name: text(), cannot: text('Why it cannot be added.'), notes: { type: 'array', items: text() } } },
};
const look = { readOnly: true, destructive: false, idempotent: true, needsPlate: false };
const change = { readOnly: false, destructive: true, idempotent: true, needsPlate: false };
const inner = (properties, required) => ({ type: 'object', properties, required, additionalProperties: false });

export const tools = [
  {
    name: 'search_filament_catalog', title: 'Search the filament catalog', ...look,
    description: 'Searches the filaments PenguinSlicer knows, any of which save_filament adds to a configuration. Without a printer it gives those that fit the configuration\'s own printers; when none of those has the words, it gives the filaments for other printers, with fits false. At most 50 are given, and more says how many were left out.',
    inputSchema: inputOf({
      configuration: CONFIGURATION, words: text('Words in the name, the brand or the material.'), brand: text('One brand, by its whole name.'),
      material: text('One material, by its whole name, such as PETG.'), printer: text('A printer of the configuration, by its id or name, or a printer model, by its whole name.'),
    }, ['configuration']),
    outputSchema: outputOf({
      filaments: {
        type: 'array',
        items: { type: 'object', properties: { catalog_id: text(), name: text(), brand: orNull('string'), material: orNull('string'), fits: { type: 'boolean' }, notes: { type: 'array', items: text() } } },
      },
      more: { type: 'integer' },
    }, ['filaments']),
    run: searchCatalog,
  },
  {
    name: 'see_configuration_history', title: 'See a configuration\'s History', ...look,
    description: 'Gives who changed a configuration, when, through what and what changed, newest first, 20 at a time; before, an entry\'s id, gives the ones older than it. An entry with can_put_back true can be given to put_back_configuration.',
    inputSchema: inputOf({ configuration: CONFIGURATION, entry: text('Only this entry, by its id.'), before: text('The entries older than this one, by its id.') }, ['configuration']),
    outputSchema: outputOf({
      entries: {
        type: 'array',
        items: {
          type: 'object',
          properties: {
            entry: text(), at: orNull('string', 'A time with its zone, or a date alone.'), by: text(),
            via: orNull('string', 'claude for a change made through Claude; null for one made on PenguinSlicer\'s own screens.'), lines: { type: 'array', items: text() }, can_put_back: { type: 'boolean' },
          },
        },
      },
      more: { type: 'integer' },
    }, ['entries']),
    run: seeHistory,
  },
  {
    name: 'save_filament', title: 'Add or rename a filament', ...change,
    description: 'Adds a filament of the catalog to a configuration (catalog_id from search_filament_catalog, and name for another name than the catalog\'s), or renames one that is there (filament and name). A filament that is added has one profile, Standard. Everyone who uses the configuration gets the change, and its History keeps it.',
    inputSchema: inputOf({
      configuration: CONFIGURATION, catalog_id: text('The filament of the catalog to add.'), filament: text('The filament of the configuration to rename, by its id or its whole name.'), name: text('At most 40 characters.'),
    }, ['configuration']),
    outputSchema: outputOf({ filament: FILAMENT_SCHEMA, entry: ENTRY }, ['filament', 'entry']),
    run: saveFilament,
  },
  {
    name: 'save_profile', title: 'Add or change a profile', ...change, needsPlate: true,
    description: 'Changes a profile of a filament (profile), or adds one (name without profile), which starts from the filament\'s first profile. What is left out stays as it is. settings and filament_settings go by the names search_settings gives; null takes a change away, so that the setting follows the filament and the layers again. from_plate takes the changes made on a plate; the settings of single parts cannot be kept in a profile, and not_taken names them. Everyone who uses the configuration gets the change, and its History keeps it.',
    inputSchema: inputOf({
      configuration: CONFIGURATION, filament: BY_ID_OR_NAME, profile: text('The profile to change, by its id or its whole name.'), name: text('At most 40 characters.'),
      purpose: text('What the profile is for, at most 120 characters.'), layers: { type: 'string', enum: ['thin', 'medium', 'thick'] }, settings: VALUES, filament_settings: VALUES,
      flow: { type: 'string', enum: ['standard', 'high_flow'], description: 'The nozzle flow that filament settings kept for each flow are for; both when left out.' },
      lost_settings: { type: 'string', enum: ['keep', 'drop'], description: 'What becomes of changes to settings that PenguinSlicer no longer has; kept when left out.' },
      from_plate: text('The plate whose changes are saved, by its id.'),
    }, ['configuration', 'filament']),
    outputSchema: outputOf({
      profile: PROFILE_SCHEMA, entry: ENTRY, not_taken: { type: 'array', items: { type: 'object', properties: { part: text(), labels: { type: 'array', items: text() } } } },
    }, ['profile', 'entry']),
    run: saveProfile,
  },
  {
    name: 'import_slicer_files', title: 'Import filaments and profiles', ...change,
    description: 'Takes filaments and profiles from files exported by Bambu Studio or Orca Slicer: .json, .zip, .bbscfg, .bbsflmt, .orca_printer and .orca_filament. Without take it changes nothing and gives what the files hold, each with a key. With the same files and take, the keys to add, it adds those to the configuration.',
    inputSchema: inputOf({
      configuration: CONFIGURATION, uploads: { type: 'array', items: text(), minItems: 1, description: 'The ids of files sent to addresses of make_upload_address.' },
      ...(filesOn() ? { files: { type: 'array', items: { type: 'object' }, minItems: 1, 'x-mcp-file': true } } : {}),
      take: { type: 'array', items: text(), description: 'The keys of what to add.' },
    }, ['configuration']),
    outputSchema: outputOf({ found: IMPORTED, added: IMPORTED, more: { type: 'integer' }, entry: ENTRY }),
    run: importFiles,
  },
  {
    name: 'delete_from_configuration', title: 'Delete from a configuration', ...change,
    description: 'Removes one filament with its profiles, one profile, or one printer type for download from a configuration, for everyone who uses it. Its History keeps what was there, and put_back_configuration brings an earlier state back.',
    inputSchema: inputOf({ configuration: CONFIGURATION, filament: BY_ID_OR_NAME, profile: BY_ID_OR_NAME, printer_type: text('The printer model, by its whole name.') }, ['configuration']),
    outputSchema: outputOf({ removed: REMOVED, entry: ENTRY }, ['removed', 'entry']),
    run: deleteFrom,
  },
  {
    name: 'put_back_configuration', title: 'Put a configuration back', ...change,
    description: 'Puts the filaments, profiles and printer types for download of a configuration back as they were after an earlier change, an entry of see_configuration_history. Changes made since are undone; the History keeps them, so they can be put back too. Printers and printer connectors are not touched.',
    inputSchema: inputOf({ configuration: CONFIGURATION, entry: text('The entry, by its id.') }, ['configuration', 'entry']),
    outputSchema: outputOf({ entry: ENTRY, put_back: text('The entry it was put back to.') }, ['entry', 'put_back']),
    run: putBack,
  },
  {
    name: 'add_printer_connector', title: 'Add a printer connector', ...change, idempotent: false,
    description: 'Adds a printer connector to a configuration with the pairing code that the printer connector shows when it starts. The printer connector then takes its pairing by itself within some seconds, and see_printers shows when it has. Its printers are added on PenguinSlicer\'s own screens, where their access codes are typed.',
    inputSchema: inputOf({ configuration: CONFIGURATION, name: text('What to call it, at most 40 characters.'), pairing_code: text('The code as the printer connector shows it.') }, ['configuration', 'name', 'pairing_code']),
    outputSchema: outputOf({ printer_connector: CONNECTOR, took_token: { type: 'boolean', description: 'Whether the printer connector has taken its pairing yet.' } }, ['printer_connector', 'took_token']),
    run: addConnector,
  },
  {
    name: 'change_printers', title: 'Change printers', ...change,
    description: 'Changes one thing: a printer\'s name or its whole list of nozzles (printer); a printer connector\'s name, or the configuration it is in, to which its printers go with it (printer_connector); or adds a printer type for download, for slicing without a printer (download_type).',
    inputSchema: inputOf({
      printer: inner({ id: BY_ID_OR_NAME, name: text('At most 40 characters.'), nozzles: { type: 'array', items: NOZZLE, minItems: 1, maxItems: NOZZLES_MAX } }, ['id']),
      printer_connector: inner({ id: BY_ID_OR_NAME, name: text('At most 40 characters.'), configuration: CONFIGURATION }, ['id']),
      download_type: inner({ configuration: CONFIGURATION, printer_type: text('The printer model, by its whole name.'), nozzle: NOZZLE }, ['configuration', 'printer_type']),
    }),
    outputSchema: outputOf({
      printer: { type: 'object', properties: { id: text(), name: text(), configuration: text(), nozzles: { type: 'array', items: NOZZLE_OUT } } }, printer_connector: CONNECTOR,
      download_type: { type: 'object', properties: { configuration: text(), printer_type: text(), nozzle: NOZZLE_OUT } }, entry: ENTRY,
    }),
    run: changePrinters,
  },
  {
    name: 'remove_printer', title: 'Remove a printer', ...change,
    description: 'Removes a printer, or a printer connector with all its printers, from its configuration, for everyone who uses it. To have a printer back it is added again on PenguinSlicer\'s own screens, with its access code.',
    inputSchema: inputOf({ printer: BY_ID_OR_NAME, printer_connector: BY_ID_OR_NAME }),
    outputSchema: outputOf({ removed: REMOVED }, ['removed']),
    run: removePrinter,
  },
];
