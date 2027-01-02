// What Save as profile saves (profiles an Onshape group makes for itself, details' "What a save
// writes"), as plain data: panel/save-as-profile.js reads and saves for the dialog, and the plate
// engine's save_profile uses the same.
//
// A save edits the differences of the configuration as read, by id, through the shared edits of
// src/config/differences.js:
//   - a new profile: a fresh id, the name and what it is for as typed (trimmed), the starting
//     profile's Layers, its changes with the plate's on top;
//   - Replace: the plate's changes written over the profile, every other setting and flow it holds
//     left as it was.
// A setting that follows the nozzle (layer height, line widths) is never written. A filament setting
// kept for each flow is written under the nozzle chosen's flow, the other flow's value kept. Every
// typed value is kept as typed, one equal to Orca's included.
//
//   saveApply({choice, filamentId, profileId, profileName, start, name, purpose, changes, table,
//              flow, newId})        the function a save applies to (differences, read); throws
//                                   NameTaken for a name the filament holds in that read, and
//                                   differences.js's ItemGone for a filament no longer there
//   nameTaken(filament, name)       whether the filament holds a profile of that name, case folded
//   dialogLines(changes, table, flow)  the dialog's two lines, while they apply
//   withChanges(profile, changes, table, flow)  {overrides, filament_overrides}
import { ItemGone, addProfile, changeProfile, filamentOf, profileOf } from './config/differences.js';
import { followsNozzle, isPerVariant, withFlowValue } from './config/profile-changes.js';
import { cleanTyped, nameKey } from './panel/typed-names.js';
import { ADVANCED_NOT_SAVED_FOLLOWS_NOZZLE, ADVANCED_SAVED_FOR_FLOW } from './sentences.js';
import { splitChanges } from './settings.js';

export class NameTaken extends Error {}

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const list = (v) => (Array.isArray(v) ? v : []);
// A name as the screens compare names (typed-names.js): its invisible characters dropped, then by
// its compatibility form after case folding.
export function nameTaken(filament, name) {
  const wanted = nameKey(cleanTyped(name));
  return Boolean(filament) && list(filament.profiles).some((p) => nameKey(p.name) === wanted);
}

export function dialogLines(changes, table, flow) {
  const names = Object.keys(isObject(changes) ? changes : {});
  const lines = [];
  if (names.some((n) => isPerVariant(table, n))) lines.push(ADVANCED_SAVED_FOR_FLOW(flow));
  if (names.some((n) => followsNozzle(table, n))) lines.push(ADVANCED_NOT_SAVED_FOLLOWS_NOZZLE);
  return lines;
}

// The profile's two maps with the plate's changes over them: settings that follow the nozzle left
// out, a filament setting kept for each flow set for `flow` beside the other flow's value.
export function withChanges(profile, changes, table, flow) {
  const own = splitChanges(changes, table);
  const overrides = { ...(isObject(profile && profile.overrides) ? profile.overrides : {}) };
  for (const [name, value] of Object.entries(own.overrides)) if (!followsNozzle(table, name)) overrides[name] = value;
  const filament = { ...(isObject(profile && profile.filament_overrides) ? profile.filament_overrides : {}) };
  for (const [name, value] of Object.entries(own.filament_overrides)) {
    filament[name] = isPerVariant(table, name) ? withFlowValue(filament[name], flow, value) : value;
  }
  return { overrides, filament_overrides: filament };
}

export function saveApply({ choice, filamentId, profileId, profileName = null, start = null, name, purpose, changes, table, flow, newId }) {
  return (differences, read) => {
    const configuration = read.configuration;
    const filament = filamentOf(configuration, filamentId);
    if (!filament) throw new ItemGone(`the filament ${filamentId} is no longer in the configuration`);
    const base = profileOf(configuration, filamentId, profileId) ?? start;
    if (choice === 'replace' && profileOf(configuration, filamentId, profileId)) {
      return changeProfile(differences, configuration, filamentId, profileId, withChanges(base, changes, table, flow));
    }
    // a new profile, or Replace of a profile removed meanwhile, which becomes a new one of its name
    const newName = choice === 'replace' ? profileName : String(name).trim();
    if (nameTaken(filament, newName)) throw new NameTaken(newName);
    const entry = {
      id: newId, name: newName, purpose: choice === 'replace' ? (base && base.purpose) || newName : String(purpose).trim(),
      layers: (base && base.layers) || 'medium', ...withChanges(base, changes, table, flow),
    };
    return addProfile(differences, configuration, filamentId, entry);
  };
}
