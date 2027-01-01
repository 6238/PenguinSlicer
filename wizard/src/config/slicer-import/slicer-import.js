// The section Import from Bambu Studio or Orca Slicer (the design of Fri 2027-01-01): the user's own
// filament and process presets, read from the files either program exports and added to the
// configuration shown as filaments and profiles.
//
// createSlicerImportSection(deps) gives the section {id: STAGE_3_SECTIONS.slicerImport, add: true,
// first: SLICER_IMPORT_SCREENS.presets, screens}. deps as filament-sections.js says; it takes api,
// store (the table of settings, the printers), pageLine and, for tests, newId and doc.
//
// The files are read in the page and sent nowhere (preset-files.js, preset-text.js); what each preset
// is based on is looked up in PenguinSlicer's catalog (import-reading.js); each preset that can be
// added is a row with a box, a name and, for a process preset, the filament its profile goes under,
// and says which of its changed settings are not taken and why; the ones that cannot are listed with
// the reason. Its form is a task's with the one button Add, one save of everything ticked
// (import-plan.js), after which the first filament added is opened and says all that was added. Each
// choice of files writes one page line, slicer_presets_read, with counts and names of settings only.
import { el, message } from '../../panel/telling.js';
import { cleanTyped } from '../../panel/typed-names.js';
import { YOUR_GROUP } from '../../printer-sentences.js';
import { LINE_SENTENCE } from '../../sentences/config-sentences.js';
import {
  IMPORT_ADD, IMPORT_AND_MORE, IMPORT_BASED_ON, IMPORT_CHOOSE, IMPORT_CHOOSE_OTHERS, IMPORT_FILAMENTS, IMPORT_FILE_FAULTS, IMPORT_LABEL,
  IMPORT_LAYERS, IMPORT_LAYERS_NEAREST, IMPORT_LEAVE, IMPORT_LINE, IMPORT_NAME, IMPORT_NOT_READ, IMPORT_NOT_READ_TODO, IMPORT_NOT_TAKEN,
  IMPORT_PROFILES, IMPORT_READING, IMPORT_REFUSED_FILAMENT_ALONE, IMPORT_REFUSED_HEADING, IMPORT_REFUSED_NOT_A_PRESET, IMPORT_REFUSED_PARENT,
  IMPORT_REFUSED_PRINTER, IMPORT_REFUSED_PRINT_ALONE, IMPORT_SAVE_REFUSED, IMPORT_SAVE_REFUSED_TODO, IMPORT_TAKE, IMPORT_TAKEN, IMPORT_TARGET,
  IMPORT_USED,
} from '../../sentences/import-sentences.js';
import { changeName } from '../../panel/advanced-rules.js';
import { newItemId } from '../differences.js';
import { groupScopeOf } from '../filaments/catalog-search.js';
import { NAME_MAX } from '../filaments/filament-model.js';
import { entryOf, layersWord } from '../profile-changes.js';
import { SLICER_IMPORT_SCREENS, STAGE_3_SECTIONS, filamentSectionId } from '../sections.js';
import { addedBy, applied, choiceProblems, newIds, rowRefused, settleTargets, startingChoices, targetsOf } from './import-plan.js';
import { findPresets } from './import-reading.js';
import { OUTSIDE_NAMES } from './outside-names.js';
import { ACCEPT, fileKindOf, programOf, readPresetFiles } from './preset-files.js';
import { parsePreset } from './preset-text.js';

const NAMES_TOLD = 100;
const LABELS_SHOWN = 30;

const counts = (words) => words.reduce((out, word) => ({ ...out, [word]: (out[word] ?? 0) + 1 }), {});
const KIND_WORDS = { print: 'process', filament: 'filament', printer: 'printer' };

// The page line of one choice of files: counts, the kinds of file, the program and its version, and
// the names of the settings not taken that are the table's or outside-names.js's, with how many others
// there were; nothing else of a file.
export function readLine({ files, faults, presets, rows, refused, table }) {
  const kinds = files.map((f) => fileKindOf(f.name) ?? 'other');
  const known = new Set([...table.settings.map((e) => e.name), ...table.filament_settings.map((e) => e.name), ...OUTSIDE_NAMES]);
  const names = [...new Set(rows.flatMap((r) => r.notTaken.flatMap((n) => n.names)))];
  const told = names.filter((n) => known.has(n));
  return {
    file_kinds: counts(kinds),
    file_faults: counts(faults.map((f) => f.fault)),
    program: programOf(kinds),
    program_version: presets.map((p) => p.version).find(Boolean) ?? null,
    presets: counts(presets.map((p) => KIND_WORDS[p.kind] ?? 'other')),
    offered: counts(rows.map((r) => KIND_WORDS[r.kind])),
    refused: counts(refused.map((r) => r.why)),
    not_taken: told.slice(0, NAMES_TOLD),
    not_taken_unknown: names.length - told.length,
  };
}

const refusedWords = ({ why, parent, kind }) => ({
  printer: IMPORT_REFUSED_PRINTER,
  parent: IMPORT_REFUSED_PARENT(cleanTyped(parent)),
  no_parent: kind === 'filament' ? IMPORT_REFUSED_FILAMENT_ALONE : IMPORT_REFUSED_PRINT_ALONE,
  not_a_preset: IMPORT_REFUSED_NOT_A_PRESET,
}[why]);

const figure = (mm) => String(Number(mm.toFixed(3)));
const layersWords = (row) => (Math.abs(row.height - row.layersHeight) < 1e-6
  ? { text: IMPORT_LAYERS(layersWord(row.layers), figure(row.layersHeight)) }
  : { text: IMPORT_LAYERS_NEAREST(layersWord(row.layers), figure(row.layersHeight), figure(row.height)), amber: true });

function labelsWords(labels) {
  const shown = labels.slice(0, LABELS_SHOWN).map(cleanTyped).join(', ');
  return labels.length > LABELS_SHOWN ? IMPORT_AND_MORE(shown, labels.length - LABELS_SHOWN) : shown;
}

function field(label, control) {
  const f = el('div', 'cfg-fld');
  const words = el('label', null, label);
  words.append(control);
  f.append(words);
  return f;
}

function textOf(name, sub, lines) {
  const text = el('span', 'cfg-r-text');
  text.append(el('span', 'cfg-r-name', name));
  if (sub) text.append(el('span', 'cfg-r-sub', sub));
  for (const line of lines) text.append(el('span', `cfg-r-line${line.amber ? ' amber' : ''}`, line.text));
  return text;
}

function drawPresets(host, { newId, ...page }) {
  const { configuration, api = page.api, store = page.store } = host.context;
  const read = () => configuration.current();
  const shown = () => read().configuration;
  const groupWords = (read() && read().name) || YOUR_GROUP;
  host.title(null, IMPORT_LINE(groupWords), { names: [groupWords] });
  const body = host.body();
  const doc = page.doc ?? body.ownerDocument;

  let open = true;
  let reading = 0;              // the choice of files last made, so that an earlier one's answer is dropped
  let found = null;             // {rows, refused, faults} of the files chosen
  let choices = new Map();
  let drawn = new Map();        // a row's id to its {bad, target}, for what changes without drawing again

  const input = doc.createElement('input');
  input.type = 'file';
  input.multiple = true;
  input.accept = ACCEPT;
  input.hidden = true;
  input.id = 'cfg-import-input';
  const opener = el('button', 'cfg-b', IMPORT_CHOOSE);
  opener.type = 'button';
  opener.id = 'cfg-import-open';
  opener.addEventListener('click', () => { input.value = ''; input.click(); });
  const top = el('div', 'cfg-import-top');
  top.append(input, opener);
  const place = el('div', 'cfg-import');
  body.append(top, place);

  const problems = () => choiceProblems(found.rows, choices, shown());

  // what follows a name or a tick: the refusals under the names, the filaments a profile can go under
  function settle() {
    settleTargets(found.rows, choices, shown());
    const { names } = problems();
    for (const row of found.rows) {
      const { bad, target } = drawn.get(row.id);
      bad.textContent = names.get(row.id) ?? '';
      if (!target) continue;
      target.replaceChildren(...targetsOf(found.rows, choices, shown()).map(([value, words]) => {
        const option = el('option', null, words);
        option.value = value;
        option.selected = value === choices.get(row.id).target;
        return option;
      }));
      target.value = choices.get(row.id).target;
    }
    host.changed();
  }

  function drawRow(row) {
    const choice = choices.get(row.id);
    const li = el('li', 'cfg-result');
    li.dataset.preset = row.source;
    const label = el('label');
    const box = el('input');
    box.type = 'checkbox';
    box.checked = choice.ticked;
    box.setAttribute('aria-label', IMPORT_TAKE(cleanTyped(row.source)));
    const own = el('div', 'cfg-import-own');
    own.hidden = !choice.ticked;
    box.addEventListener('change', () => { choice.ticked = box.checked; own.hidden = !box.checked; settle(); });
    label.append(box, textOf(cleanTyped(row.source), row.parent ? IMPORT_BASED_ON(cleanTyped(row.parent)) : null, [
      ...(row.kind === 'print' ? [layersWords(row)] : []),
      { text: IMPORT_TAKEN(row.taken) },
      ...(row.used ? [{ text: IMPORT_USED(row.used, cleanTyped(row.parent)), amber: true }] : []),
      ...row.notTaken.map(({ why, labels }) => ({ text: IMPORT_NOT_TAKEN[why](labelsWords(labels), row.material), amber: true })),
    ]));
    const name = el('input', 'cfg-in');
    name.type = 'text';
    name.maxLength = NAME_MAX;
    name.autocomplete = 'off';
    name.value = choice.name;
    name.addEventListener('input', () => { choice.name = cleanTyped(name.value); settle(); });
    const bad = el('div', 'cfg-bad');
    const nameField = field(IMPORT_NAME, name);
    nameField.append(bad);
    own.append(nameField);
    let target = null;
    if (row.kind === 'print') {
      target = el('select', 'cfg-in');
      target.addEventListener('change', () => { choice.target = target.value; settle(); });
      own.append(field(IMPORT_TARGET, target));
    }
    drawn.set(row.id, { bad, target });
    li.append(label, own);
    return li;
  }

  function section(heading, items) {
    if (!items.length) return [];
    const list = el('ul', 'cfg-results');
    list.append(...items);
    return [el('div', 'cfg-grp', heading), list];
  }

  function draw() {
    drawn = new Map();
    const refusal = (name, words) => {
      const li = el('li', 'cfg-result cfg-import-refused');
      li.append(textOf(cleanTyped(name), null, [{ text: words, amber: true }]));
      return li;
    };
    place.replaceChildren(
      ...section(IMPORT_FILAMENTS, found.rows.filter((r) => r.kind === 'filament').map(drawRow)),
      ...section(IMPORT_PROFILES, found.rows.filter((r) => r.kind === 'print').map(drawRow)),
      ...section(IMPORT_REFUSED_HEADING, [
        ...found.faults.map((f) => refusal(f.file, IMPORT_FILE_FAULTS[f.fault])),
        ...found.refused.map((r) => refusal(r.source, refusedWords(r))),
      ]),
    );
    opener.textContent = IMPORT_CHOOSE_OTHERS;
    settle();
  }

  async function take(files) {
    reading += 1;
    const mine = reading;
    found = null;
    place.replaceChildren(el('p', 'cfg-note', IMPORT_READING));
    host.changed();
    const { texts, faults } = await readPresetFiles(files);
    const presets = texts.map(({ file, text }) => ({ ...parsePreset(text), file }));
    const { settingsTable: table } = store.get();
    const got = await findPresets({ presets, api, table, models: modelsOf() });
    if (!open || mine !== reading) return;
    if (got.fault) {
      place.replaceChildren(message({ kind: 'error', what: got.fault.message, todo: got.fault.remedy }));
      return;
    }
    found = { ...got, faults };
    choices = startingChoices(found.rows, shown());
    draw();
    page.pageLine?.('slicer_presets_read', readLine({ files, presets, table, ...found }));
  }

  // a fault nobody foresaw: the reading ends with what to do, and the page's reports about itself hear it
  function failed(error, mine) {
    globalThis.reportError(error);
    if (!open || mine !== reading) return;
    found = null;
    place.replaceChildren(message({ kind: 'error', what: IMPORT_NOT_READ, todo: IMPORT_NOT_READ_TODO }));
    opener.textContent = IMPORT_CHOOSE_OTHERS;
    host.changed();
  }

  function modelsOf() {
    const scope = groupScopeOf(store.get(), shown());
    return scope.builtIn ? [] : scope.models.map((m) => m.model);
  }

  input.addEventListener('change', () => {
    const files = [...(input.files ?? [])];
    if (!files.length) return;
    const taking = take(files);
    const mine = reading;
    taking.catch((error) => failed(error, mine));
  });

  const ticked = () => Boolean(found) && found.rows.some((r) => choices.get(r.id).ticked);

  host.form({
    task: IMPORT_LABEL,
    button: IMPORT_ADD,
    leave: IMPORT_LEAVE,
    dirty: ticked,
    valid: () => {
      if (!ticked()) return false;
      const { names, limit } = problems();
      return names.size === 0 && limit === null;
    },
    buttonOff: () => (ticked() ? problems().limit : null),
    revert: () => { if (!found) return; choices = startingChoices(found.rows, shown()); draw(); },
    save: () => {
      const { rows } = found;
      const ids = newIds(rows, newId);
      const addedTo = (merged) => addedBy({ rows, choices, configuration: merged, ids });
      const first = addedTo(shown());
      const into = first.filaments[0]?.id ?? first.profiles[0].filamentId;
      let sent = null;
      return configuration.save({
        apply: (differences, at) => { sent = applied(differences, at.configuration, addedTo(at.configuration)); return sent; },
        line: first.lines[0],
        item: null, itemName: first.lines[0].name, onItem: true,
        refused: (report) => {
          const [row, ...others] = rowRefused(report.where?.path, sent, rows, ids);
          if (!row) return null;
          // the setting the check's own sentence names, in the preset whose change it is
          const named = (r) => Object.keys(r.overrides).find((n) => new RegExp(`\\b${n}\\b`).test(report.detail ?? ''));
          const at = [row, ...others].find(named) ?? row;
          const { settingsTable: table } = store.get();
          const setting = named(at);
          return { what: IMPORT_SAVE_REFUSED(cleanTyped(at.source), setting ? changeName(entryOf(table, setting).entry, table) : null), todo: IMPORT_SAVE_REFUSED_TODO };
        },
        then: { section: filamentSectionId(into), screen: null, params: { added: first.lines.map((l) => LINE_SENTENCE(l)) } },
      });
    },
  });

  return { close() { open = false; found = null; } };
}

export function createSlicerImportSection(deps = {}) {
  const used = { api: deps.api, store: deps.store, pageLine: deps.pageLine, doc: deps.doc, newId: deps.newId ?? (() => newItemId()) };
  return {
    id: STAGE_3_SECTIONS.slicerImport,
    label: IMPORT_LABEL,
    add: true,
    first: SLICER_IMPORT_SCREENS.presets,
    screens: { [SLICER_IMPORT_SCREENS.presets]: (host) => drawPresets(host, used) },
  };
}
