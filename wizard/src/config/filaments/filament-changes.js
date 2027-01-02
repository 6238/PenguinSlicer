// What a change of a configuration's filaments saves, as configuration.save takes it ({apply, line,
// item, itemName, onItem}, src/config/saving.js): a rename, a removal, and adding filaments of
// PenguinSlicer's catalog. filament-sections.js and add-filament.js draw them, and the plate engine's
// tools save the same.
//
//   renameSave(filament, name)        the filament `filament` under the name typed
//   renameReady(filament, name, configuration)
//                                     whether a rename may be saved: another name, which nothing refuses
//   removalSave(filament)             off for the only filament (filament-model.js's onlyFilament)
//   additionSave(aliases, configuration, newId)
//                                     the catalog filaments chosen, by alias, each a new filament with one
//                                     profile: {save, ids, messages}, `ids` the new filaments' in the order
//                                     added, `messages` what was added in the history's words. Each has its
//                                     two ids made once, so that Save again adds the same filaments
import { LINE_SENTENCE } from '../../sentences/config-sentences.js';
import { addFilaments, filamentOf, removeFilament, renameFilament } from '../differences.js';
import { newFilaments } from './catalog-search.js';
import { nameProblem, removeLine, renameLine, shownName } from './filament-model.js';

export function renameSave(filament, name) {
  const wanted = name.trim();
  return {
    apply: (differences, at) => renameFilament(differences, at.configuration, filament.id, wanted),
    // the old name as the read the save applies to has it (another user's rename at Save again)
    line: (at) => renameLine(filamentOf(at.configuration, filament.id) ?? filament, wanted),
    item: (c) => filamentOf(c, filament.id), itemName: shownName(filament), onItem: false,
  };
}

export const renameDirty = (filament, name) => name.trim() !== filament.name;
export const renameReady = (filament, name, configuration) => renameDirty(filament, name) && nameProblem(name, configuration, filament.id) === null;

export const removalSave = (filament) => ({
  apply: (differences, at) => removeFilament(differences, at.configuration, filament.id),
  line: removeLine(filament),
  item: (c) => filamentOf(c, filament.id), itemName: shownName(filament), onItem: false,
});

export function additionSave(aliases, configuration, newId) {
  const sorted = [...aliases].sort((a, b) => (a < b ? -1 : (a > b ? 1 : 0)));
  const ids = sorted.flatMap(() => [newId(), newId()]);
  const made = (merged) => { const next = [...ids]; return newFilaments(sorted, merged, () => next.shift()); };
  const first = made(configuration);
  return {
    save: {
      apply: (differences, at) => addFilaments(differences, made(at.configuration).map((m) => m.filament)),
      line: first[0].line,
      item: null, itemName: first[0].filament.name, onItem: true,
    },
    ids: first.map((m) => m.filament.id),
    messages: first.map((m) => LINE_SENTENCE(m.line)),
  };
}
