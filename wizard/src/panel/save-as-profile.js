// Save as profile (unit 3W2; profiles an Onshape group makes for itself, "Save as profile", and its
// details' "What a save writes" and "On 409 front.configuration_changed"): the dialog's saving
// apart from its drawing (advanced-settings.js draws it). What a save writes, and the dialog's lines,
// are profile-from-plate.js's (`saveApply`, `nameTaken`, `dialogLines`, `NameTaken`).
//
// A save edits the differences of the configuration as read when the dialog opened, by id, through
// the configuration area's saving (src/config/saving.js). A save is never refused for a
// printer's or a nozzle's limit: the front server asks the slice service's check with no printer.
//
// When another user saved first (a 409), the saving reads again and says who, and Save again
// applies the same save to the newer read: a name now taken says so, and a replaced profile that is
// gone becomes a new profile of its old name.
//
//   createProfileSaver({api, clock, store, settings, reloadConfiguration, newId})
//     start()     opens the dialog: reads the configuration, and gives what it shows: {filament,
//                 profile, layers, lines}
//     ready()     resolves once that read is answered
//     taken(name) whether the plate's filament already has a profile of that name
//     save({choice, name, purpose})   one press of Save, resolving to an outcome:
//                 {kind: 'saved', what}, {kind: 'taken', what}, {kind: 'conflict', what, todo, again},
//                 {kind: 'failed', what, todo, details}
//     again()     Save again after a conflict, resolving to an outcome (null with none)
//     leave()     Leave without saving: the conflict dropped, nothing written
// After a save the configuration is read again as the user's own save, then the plate uses the
// saved profile with no changes left.
import { ItemGone, filamentOf, newItemId, profileOf } from '../config/differences.js';
import { layersWord } from '../config/profile-changes.js';
import { createConfigSaving } from '../config/saving.js';
import { isOnlyMe } from '../config/view.js';
import { NameTaken, dialogLines, nameTaken, saveApply } from '../profile-from-plate.js';
import {
  ADVANCED_CHANGES_KEPT, ADVANCED_CONFLICT_OTHER_TODO, ADVANCED_CONFLICT_SAME_TODO, ADVANCED_NAME_TAKEN, ADVANCED_SAVED_NEW, ADVANCED_SAVED_REPLACED,
} from '../sentences.js';
import { SERVICE_WORDS } from '../service-words.js';

export { NameTaken, dialogLines, nameTaken, saveApply };

const list = (v) => (Array.isArray(v) ? v : []);

export function createProfileSaver({ api, clock, store, settings, reloadConfiguration, newId = newItemId }) {
  const saving = createConfigSaving({ api, clock });
  let reading = null;     // the read of the configuration the dialog opened on
  let pending = null;     // after a conflict: the save to apply again, and the newer read

  const state = () => store.get();
  const plateFilament = () => {
    const { configuration, plate } = state();
    return configuration ? list(configuration.filaments).find((f) => f.id === plate.filamentId) ?? list(configuration.filaments).find((f) => f.name === plate.filament) : null;
  };
  const plateProfile = () => {
    const filament = plateFilament();
    const { plate } = state();
    return filament ? list(filament.profiles).find((p) => p.id === plate.profileId) ?? list(filament.profiles).find((p) => p.name === plate.profile) : null;
  };
  const flowOf = () => state().plate.sliceFor?.nozzle_flow ?? plateProfile()?.nozzle_flow ?? 'high_flow';
  const changesNow = () => Object.fromEntries(settings.changes().map((c) => [c.name, c.value]));

  function start() {
    pending = null;
    reading = saving.read(state().group);
    const profile = plateProfile();
    return {
      filament: plateFilament()?.name ?? state().plate.filament,
      profile: profile?.name ?? state().plate.profile,
      layers: layersWord(profile?.layers) ?? layersWord('medium'),
      lines: dialogLines(changesNow(), state().settingsTable, flowOf()),
    };
  }

  const failed = (report, details = null) => ({ kind: 'failed', what: report.message, todo: report.remedy, details });

  // One save of `spec` on `read`, the read the user worked from (or the newer one at Save again).
  async function attempt(spec, read) {
    const { choice } = spec;
    const filamentName = filamentOf(read.configuration, spec.filamentId)?.name ?? spec.filamentName;
    const apply = saveApply({ ...spec, table: state().settingsTable });
    const item = choice === 'replace'
      ? (configuration) => profileOf(configuration, spec.filamentId, spec.profileId)
      : (configuration) => filamentOf(configuration, spec.filamentId);
    let outcome;
    try {
      outcome = await saving.save({
        group: state().group, read, apply, item,
        itemName: choice === 'replace' ? spec.profileName : filamentName,
        line: choice === 'replace'
          ? { what: 'profile_settings', how: 'changed', name: spec.profileName, filament: filamentName }
          : { what: 'profile', how: 'added', name: spec.name.trim(), filament: filamentName },
      });
    } catch (error) {
      if (error instanceof NameTaken) return { kind: 'taken', what: ADVANCED_NAME_TAKEN(filamentName, error.message) };
      if (error instanceof ItemGone) return { kind: 'failed', what: SERVICE_WORDS.message, todo: SERVICE_WORDS.remedy, details: error.message };
      throw error;
    }
    if (outcome.kind === 'saved') {
      pending = null;
      reading = null;
      const replaced = choice === 'replace' && Boolean(profileOf(read.configuration, spec.filamentId, spec.profileId));
      const saved = replaced
        ? { profileId: spec.profileId, name: spec.profileName }
        : { profileId: spec.newId, name: choice === 'replace' ? spec.profileName : spec.name.trim() };
      await reloadConfiguration({ ownSave: true });
      settings.useProfile({ filamentId: spec.filamentId, ...saved });
      return { kind: 'saved', what: replaced ? ADVANCED_SAVED_REPLACED(saved.name) : ADVANCED_SAVED_NEW(saved.name, filamentName, isOnlyMe(state()) ? null : read.name) };
    }
    if (outcome.kind === 'conflict') {
      const newer = outcome.read;
      const filamentThere = Boolean(filamentOf(newer.configuration, spec.filamentId));
      // Replace of a profile removed meanwhile can still be saved, as a new profile of its name
      const again = filamentThere && (outcome.again || (choice === 'replace' && outcome.conflict === 'removed'));
      pending = again ? { spec, read: newer } : null;
      const todo = !again ? ADVANCED_CHANGES_KEPT : (outcome.conflict === 'same' ? ADVANCED_CONFLICT_SAME_TODO : ADVANCED_CONFLICT_OTHER_TODO);
      return { kind: 'conflict', what: outcome.what, todo, again };
    }
    return { kind: 'failed', what: outcome.what, todo: outcome.todo, details: outcome.details ?? null };
  }

  async function save({ choice, name = '', purpose = '' }) {
    if (!reading) reading = saving.read(state().group);
    const answer = await reading;
    if (!answer.ok) { reading = null; return failed(answer.report); }
    const profile = plateProfile();
    const filament = plateFilament();
    const spec = {
      choice, name: String(name), purpose: String(purpose), changes: changesNow(), flow: flowOf(), newId: newId(),
      filamentId: filament?.id ?? state().plate.filamentId, filamentName: filament?.name ?? state().plate.filament,
      profileId: profile?.id ?? state().plate.profileId, profileName: profile?.name ?? state().plate.profile,
      start: profileOf(answer.read.configuration, filament?.id, profile?.id) ?? null,
    };
    return attempt(spec, answer.read);
  }

  async function again() {
    if (!pending) return null;
    const { spec, read } = pending;
    pending = null;
    return attempt(spec, read);
  }

  return {
    start,
    ready: () => reading ?? Promise.resolve(null),
    taken: (name) => nameTaken(plateFilament(), name),
    save,
    again,
    leave() { pending = null; },
  };
}
