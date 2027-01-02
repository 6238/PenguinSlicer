// The import from Bambu Studio or Orca Slicer step by step, apart from its drawing (the design of Fri
// 2027-01-01): the files read, what each preset is based on found in PenguinSlicer's catalog, and one save
// of everything chosen. slicer-import.js draws it, and the plate engine's import_slicer_files takes the
// same steps.
//
//   readSlicerFiles({files, api, table, models})
//       files as a file input gives them ({name, size, arrayBuffer()}); table() the table of settings;
//       models() modelsFor()'s. Resolves to {presets, table, found: {rows, refused, faults}}, or
//       {presets, table, fault: report} when a request failed
//   modelsFor(state, configuration)   the printer models by which a printer is chosen where a preset
//                                     fits several: [] while the configuration has none of its own
//   importSave({rows, choices, configuration, newId, table})
//       {save, into, messages}: `save` as configuration.save takes it, `into` the id of the filament to
//       open after it (the first one added, else the first a profile went under), `messages` all that is
//       added in the history's words. `choices` are import-plan.js's startingChoices, as changed
//   importReady(rows, choices, configuration)   whether something is chosen and nothing refuses it
//   refusedWords(refusal), layersWords(row), labelsWords(labels), rowLines(row)
//       what a row says: [{text, amber?}]
import { changeName } from '../../panel/advanced-rules.js';
import { cleanTyped } from '../../panel/typed-names.js';
import { LINE_SENTENCE } from '../../sentences/config-sentences.js';
import {
  IMPORT_AND_MORE, IMPORT_LAYERS, IMPORT_LAYERS_NEAREST, IMPORT_NOT_TAKEN, IMPORT_REFUSED_FILAMENT_ALONE, IMPORT_REFUSED_NOT_A_PRESET,
  IMPORT_REFUSED_PARENT, IMPORT_REFUSED_PRINTER, IMPORT_REFUSED_PRINT_ALONE, IMPORT_SAVE_REFUSED, IMPORT_SAVE_REFUSED_TODO, IMPORT_TAKEN,
  IMPORT_USED,
} from '../../sentences/import-sentences.js';
import { groupScopeOf } from '../filaments/catalog-search.js';
import { entryOf, layersWord } from '../profile-changes.js';
import { addedBy, applied, choiceProblems, newIds, rowRefused } from './import-plan.js';
import { findPresets } from './import-reading.js';
import { readPresetFiles } from './preset-files.js';
import { parsePreset } from './preset-text.js';

const LABELS_SHOWN = 30;

export function modelsFor(state, configuration) {
  const scope = groupScopeOf(state, configuration);
  return scope.builtIn ? [] : scope.models.map((m) => m.model);
}

export async function readSlicerFiles({ files, api, table, models }) {
  const { texts, faults } = await readPresetFiles(files);
  const presets = texts.map(({ file, text }) => ({ ...parsePreset(text), file }));
  // (the table and the models as they are once the files are read)
  const at = table();
  const got = await findPresets({ presets, api, table: at, models: models() });
  return got.fault ? { presets, table: at, fault: got.fault } : { presets, table: at, found: { ...got, faults } };
}

export const refusedWords = ({ why, parent, kind }) => ({
  printer: IMPORT_REFUSED_PRINTER,
  parent: IMPORT_REFUSED_PARENT(cleanTyped(parent)),
  no_parent: kind === 'filament' ? IMPORT_REFUSED_FILAMENT_ALONE : IMPORT_REFUSED_PRINT_ALONE,
  not_a_preset: IMPORT_REFUSED_NOT_A_PRESET,
}[why]);

const figure = (mm) => String(Number(mm.toFixed(3)));
export const layersWords = (row) => (Math.abs(row.height - row.layersHeight) < 1e-6
  ? { text: IMPORT_LAYERS(layersWord(row.layers), figure(row.layersHeight)) }
  : { text: IMPORT_LAYERS_NEAREST(layersWord(row.layers), figure(row.layersHeight), figure(row.height)), amber: true });

export function labelsWords(labels) {
  const shown = labels.slice(0, LABELS_SHOWN).map(cleanTyped).join(', ');
  return labels.length > LABELS_SHOWN ? IMPORT_AND_MORE(shown, labels.length - LABELS_SHOWN) : shown;
}

export const rowLines = (row) => [
  ...(row.kind === 'print' ? [layersWords(row)] : []),
  { text: IMPORT_TAKEN(row.taken) },
  ...(row.used ? [{ text: IMPORT_USED(row.used, cleanTyped(row.parent)), amber: true }] : []),
  ...row.notTaken.map(({ why, labels }) => ({ text: IMPORT_NOT_TAKEN[why](labelsWords(labels), row.material), amber: true })),
];

export const anyTicked = (rows, choices) => rows.some((r) => choices.get(r.id).ticked);

export function importReady(rows, choices, configuration) {
  if (!anyTicked(rows, choices)) return false;
  const { names, limit } = choiceProblems(rows, choices, configuration);
  return names.size === 0 && limit === null;
}

export function importSave({ rows, choices, configuration, newId, table }) {
  const ids = newIds(rows, newId);
  const addedTo = (merged) => addedBy({ rows, choices, configuration: merged, ids });
  const first = addedTo(configuration);
  let sent = null;
  return {
    into: first.filaments[0]?.id ?? first.profiles[0].filamentId,
    messages: first.lines.map((l) => LINE_SENTENCE(l)),
    save: {
      apply: (differences, at) => { sent = applied(differences, at.configuration, addedTo(at.configuration)); return sent; },
      line: first.lines[0],
      item: null, itemName: first.lines[0].name, onItem: true,
      refused: (report) => {
        const [row, ...others] = rowRefused(report.where?.path, sent, rows, ids);
        if (!row) return null;
        // the setting the check's own sentence names, in the preset whose change it is
        const named = (r) => Object.keys(r.overrides).find((n) => new RegExp(`\\b${n}\\b`).test(report.detail ?? ''));
        const at = [row, ...others].find(named) ?? row;
        const setting = named(at);
        return { what: IMPORT_SAVE_REFUSED(cleanTyped(at.source), setting ? changeName(entryOf(table(), setting).entry, table()) : null), todo: IMPORT_SAVE_REFUSED_TODO };
      },
    },
  };
}
