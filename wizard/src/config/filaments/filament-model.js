// The pure words and rules of a filament's section (the editing design's "A filament's section";
// the wider profile catalog's "Lost and no longer offered"), drawn by filament-sections.js.
//
//   shownName(filament)                  its name as every list shows it, with the built-in default's
//                                        " (PenguinSlicer)" where two of one name both show
//   sortedFilaments(configuration)       its filaments by name after case folding (every list of
//                                        filaments is alphabetical, contracts/configuration.md)
//   profileRowLine(profile)              a profile's row: what it is for · its Layers
//   nameProblem(name, configuration, id) the refusal of a name typed for the filament `id`, or null:
//                                        1 to 40 characters, none other of the same nameKey
//                                        (typed-names.js; the screen drops invisible characters first)
//   catalogLine(filament, entries, highFlow)
//                                        {kind: 'amber' | 'muted', text} of the catalog filament it is
//                                        on, from the catalog entries' answer (opening.js), or null;
//                                        highFlow the Set of Orca's printer profiles on which this
//                                        Onshape group has a High Flow nozzle (catalog-search.js
//                                        groupScope's, else the built-in default's)
//   removeQuestion(filament, group)      Remove this filament's question
//   onlyFilament(configuration)          whether Remove this filament is off
//   renameLine(filament, name), removeLine(filament)
//                                        the history's line of each save (config-sentences.js says it)
import { nameKey, nameLength } from '../../panel/typed-names.js';
import { filamentLost } from '../../plate-target.js';
import { YOUR_GROUP } from '../../printer-sentences.js';
import {
  FILAMENTS_HIGH_FLOW_STANDARD, FILAMENTS_LOST, FILAMENTS_NAME_LENGTH, FILAMENTS_NAME_TAKEN, FILAMENTS_NO_LONGER_OFFERED,
  FILAMENTS_PROFILE_LINE, FILAMENTS_REMOVE_ASK,
} from '../../sentences/filaments-sentences.js';
import { layersWord } from '../profile-changes.js';

export const NAME_MAX = 40;
export const FILAMENTS_MAX = 20;

const list = (v) => (Array.isArray(v) ? v.filter((x) => x && typeof x === 'object') : []);
// Unicode case folding as near as the browser gives it (the front server sorts by Python's casefold)
export const folded = (name) => String(name ?? '').toUpperCase().toLowerCase();

export const shownName = (filament) => `${filament.name}${typeof filament.display_suffix === 'string' ? filament.display_suffix : ''}`;

export function sortedFilaments(configuration) {
  return list(configuration && configuration.filaments).slice().sort((a, b) => {
    const [x, y] = [folded(shownName(a)), folded(shownName(b))];
    if (x !== y) return x < y ? -1 : 1;
    return shownName(a) < shownName(b) ? -1 : (shownName(a) > shownName(b) ? 1 : 0);
  });
}

export const profileRowLine = (profile) => FILAMENTS_PROFILE_LINE(profile.purpose, layersWord(profile.layers));

export function nameProblem(name, configuration, filamentId) {
  const typed = String(name ?? '').trim();
  if (!typed || nameLength(typed) > NAME_MAX) return FILAMENTS_NAME_LENGTH;
  const taken = list(configuration && configuration.filaments).some((f) => f.id !== filamentId && nameKey(f.name) === nameKey(typed));
  return taken ? FILAMENTS_NAME_TAKEN(typed) : null;
}

export function catalogLine(filament, entries, highFlow) {
  const alias = filament.catalog_filament;
  if (filamentLost(entries, alias)) return { kind: 'amber', text: FILAMENTS_LOST };
  const entry = entries ? list(entries.filaments).find((f) => f.alias === alias) : undefined;
  if (filament.no_longer_offered === true || (entry && entry.offered === false)) return { kind: 'muted', text: FILAMENTS_NO_LONGER_OFFERED };
  // the answer gives the fits on every printer type and nozzle of the catalog, whatever was asked:
  // only a High Flow nozzle this Onshape group has counts
  const ours = highFlow instanceof Set ? highFlow : new Set();
  const standardOnHighFlow = entry && list(entry.profiles).some((p) => list(p.fits).some((fit) => fit.no_high_flow_form === true
    && fit.nozzle_flow === 'high_flow' && ours.has(fit.printer)));
  return standardOnHighFlow ? { kind: 'muted', text: FILAMENTS_HIGH_FLOW_STANDARD } : null;
}

export const removeQuestion = (filament, group, { onlyMe = false } = {}) => FILAMENTS_REMOVE_ASK(shownName(filament), list(filament.profiles).map((p) => p.name), onlyMe ? null : group || YOUR_GROUP);

export const onlyFilament = (configuration) => list(configuration && configuration.filaments).length <= 1;

export const renameLine = (filament, name) => ({ what: 'filament', how: 'renamed', name, old_name: filament.name });
export const removeLine = (filament) => ({ what: 'filament', how: 'removed', name: filament.name });
