// What a change of a filament's profiles saves, as configuration.save takes it ({apply, line, item,
// itemName, onItem}, src/config/saving.js): an edited profile, a new one, and removing one.
// profile-screens.js draws them, and the plate engine's tools save the same. The rules of a draft are
// profile-model.js's.
//
//   profileReady(draft, filament, profileId)   whether nothing refuses the name and what it is for
//                                              (`profileId` null for a new profile)
//   editSave({draft, filament, profile, table})
//                                              the draft (profile-model.js's draftOf) over the profile
//   profileRemoval({filament, profile})        off for the only profile (`removalOff`)
//   removalOff(filament)                       why no profile of it can be removed, or null
//   newProfileSave({filament, id, name, purpose, from})
//                                              a new profile starting from the profile `from` (an id)
//   nameOfProfile(filament, profile)           how a message names it: "Structural of PETG"
import { PROFILES_ONLY } from '../../sentences/profiles-sentences.js';
import { addProfile, changeProfile, filamentOf, profileOf, removeProfile } from '../differences.js';
import { shownName } from '../filaments/filament-model.js';
import { addLine, changeOf, nameProblem, newProfileEntry, purposeProblem, removeLine, saveLine } from './profile-model.js';

const list = (v) => (Array.isArray(v) ? v : []);

export const nameOfProfile = (filament, profile) => `${profile.name} of ${filament.name}`;

export const profileReady = (draft, filament, profileId) => nameProblem(draft.name, filament, profileId) === null && purposeProblem(draft.purpose) === null;

export function editSave({ draft, filament, profile, table }) {
  const change = changeOf(draft, profile, table);
  const [fid, pid] = [filament.id, profile.id];
  return {
    apply: (differences, at) => changeProfile(differences, at.configuration, fid, pid, change),
    // the line as the read the save applies to has the profile (another user's change at Save again)
    line: (at) => saveLine(draft, profileOf(at.configuration, fid, pid) ?? profile, filamentOf(at.configuration, fid) ?? filament)
      ?? saveLine(draft, profile, filament),
    item: (c) => profileOf(c, fid, pid), itemName: nameOfProfile(filament, profile), onItem: true,
  };
}

export const removalOff = (filament) => (list(filament.profiles).length <= 1 ? PROFILES_ONLY(filament.name) : null);

export function profileRemoval({ filament, profile }) {
  const [fid, pid] = [filament.id, profile.id];
  return {
    apply: (differences, at) => removeProfile(differences, at.configuration, fid, pid),
    line: removeLine(profile, filament),
    item: (c) => profileOf(c, fid, pid), itemName: nameOfProfile(filament, profile), onItem: true,
  };
}

export function newProfileSave({ filament, id, name, purpose, from }) {
  const fid = filament.id;
  const wanted = { name: name.trim(), purpose: purpose.trim() };
  return {
    apply: (differences, now) => {
      const f = filamentOf(now.configuration, fid);
      const base = profileOf(now.configuration, fid, from) ?? list(f && f.profiles)[0] ?? {};
      return addProfile(differences, now.configuration, fid, newProfileEntry({ id, ...wanted, from: base }));
    },
    line: addLine(wanted.name, filament),
    item: (c) => filamentOf(c, fid), itemName: shownName(filament), onItem: false,
  };
}
