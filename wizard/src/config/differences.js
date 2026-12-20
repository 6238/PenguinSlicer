// Edits of an Onshape group's differences by id (contracts/configuration.md, "Format 2, an Onshape
// group's differences"; the editing design's details, "Reading and saving": the page edits the
// differences it read, by id, applying the user's one change, and never computes differences from a
// built-in default, which no route returns). Shared by every screen of stage 3 that saves a
// filament or a profile (units 3W1, 3W2 and 3W3; written by unit 3A), each through
// host.context.configuration.save({apply: (differences, read) => …}) (src/config/saving.js), so
// that Save again applies the same one change to the newer read.
//
// Every function is pure: it returns new differences and never changes those it is given.
// `configuration` is the merged configuration of the read the edit applies to (read.configuration),
// which says what the Onshape group sees now: the built-in default's items with the differences
// over them. An item is found in the differences first (an added filament, or a profile added under
// a filament), else it is the built-in default's (or one it dropped, kept for this Onshape group),
// edited through `changed` at the grain of a field: `name`, `purpose`, `layers`, and in `overrides`
// and `filament_overrides` only the settings that differ from what the group sees now, a setting
// taken away written as null (a per-flow value flow by flow), so that every field the user did not
// touch keeps following the built-in default.
//
//   isBuiltInId(id)                           whether an id has the built-in default's form
//   newItemId(bytes?)                         an id for an item the page adds: 8 of [a-z0-9]
//   filamentOf(configuration, filamentId)     the merged filament, or undefined
//   profileOf(configuration, filamentId, profileId)
//   newFilament({id, name, catalogFilament, profile: {id, name, purpose, layers}})
//                                             a whole filament with its one profile, for Add a filament
//   addFilaments(differences, filaments)      those whole filaments added
//   renameFilament(differences, configuration, filamentId, name)
//   removeFilament(differences, configuration, filamentId)
//   addProfile(differences, configuration, filamentId, profile)
//                                             a whole profile entry (id, name, purpose, layers and its
//                                             maps) added under the filament, after its others
//   changeProfile(differences, configuration, filamentId, profileId, change)
//                                             change: any of name, purpose, layers, and overrides and
//                                             filament_overrides each as the whole map the profile is
//                                             to hold (src/config/profile-changes.js splitValues)
//   removeProfile(differences, configuration, filamentId, profileId)
// Each edit of an item the configuration no longer holds throws ItemGone.

const ID_ALPHABET = 'abcdefghijklmnopqrstuvwxyz0123456789';
const MAPS = ['overrides', 'filament_overrides'];
const FIELDS = ['name', 'purpose', 'layers'];

export class ItemGone extends Error {}

export const isBuiltInId = (id) => typeof id === 'string' && id.startsWith('d') && id.length !== 8;

export function newItemId(bytes = (n) => globalThis.crypto.getRandomValues(new Uint8Array(n))) {
  return Array.from(bytes(8), (b) => ID_ALPHABET[b % ID_ALPHABET.length]).join('');
}

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const list = (v) => (Array.isArray(v) ? v : []);

export function filamentOf(configuration, filamentId) {
  return list(configuration && configuration.filaments).find((f) => f.id === filamentId);
}

export function profileOf(configuration, filamentId, profileId) {
  const filament = filamentOf(configuration, filamentId);
  return filament ? list(filament.profiles).find((p) => p.id === profileId) : undefined;
}

export function newFilament({ id, name, catalogFilament, profile }) {
  return {
    id, name, catalog_filament: catalogFilament,
    profiles: [{ id: profile.id, name: profile.name, purpose: profile.purpose, layers: profile.layers ?? 'medium' }],
  };
}

// ---- the parts of the differences an edit works in, made where missing and tidied after

function copyOf(differences) {
  const d = structuredClone(differences ?? { format: 2 });
  if (!isObject(d.filaments)) d.filaments = {};
  return d;
}

function tidy(d) {
  const f = d.filaments;
  for (const changed of list(f.changed)) {
    const p = changed.profiles;
    if (isObject(p)) {
      p.changed = list(p.changed).filter((c) => Object.keys(c).some((k) => k !== 'id'));
      for (const key of ['added', 'removed', 'changed']) if (!list(p[key]).length) delete p[key];
      if (!Object.keys(p).length) delete changed.profiles;
    }
  }
  if (Array.isArray(f.changed)) f.changed = f.changed.filter((c) => Object.keys(c).some((k) => k !== 'id'));
  for (const key of ['added', 'removed', 'changed']) if (Array.isArray(f[key]) && !f[key].length) delete f[key];
  if (!Object.keys(f).length) delete d.filaments;
  return d;
}

const addedFilament = (d, filamentId) => list(d.filaments.added).find((f) => f.id === filamentId);

function changedFilament(d, filamentId) {
  d.filaments.changed = list(d.filaments.changed);
  let entry = d.filaments.changed.find((c) => c.id === filamentId);
  if (!entry) { entry = { id: filamentId }; d.filaments.changed.push(entry); }
  return entry;
}

function profilesChange(entry) {
  if (!isObject(entry.profiles)) entry.profiles = {};
  return entry.profiles;
}

function mustHold(configuration, filamentId, profileId) {
  const filament = filamentOf(configuration, filamentId);
  if (!filament) throw new ItemGone(`the filament ${filamentId} is no longer in the configuration`);
  if (profileId === undefined) return { filament, profile: undefined };
  const profile = list(filament.profiles).find((p) => p.id === profileId);
  if (!profile) throw new ItemGone(`the profile ${profileId} of ${filamentId} is no longer in the configuration`);
  return { filament, profile };
}

// ---- filaments

export function addFilaments(differences, filaments) {
  const d = copyOf(differences);
  d.filaments.added = [...list(d.filaments.added), ...structuredClone(filaments)];
  return tidy(d);
}

export function renameFilament(differences, configuration, filamentId, name) {
  mustHold(configuration, filamentId);
  const d = copyOf(differences);
  const added = addedFilament(d, filamentId);
  if (added) added.name = name;
  else changedFilament(d, filamentId).name = name;
  return tidy(d);
}

export function removeFilament(differences, configuration, filamentId) {
  mustHold(configuration, filamentId);
  const d = copyOf(differences);
  if (addedFilament(d, filamentId)) {
    d.filaments.added = d.filaments.added.filter((f) => f.id !== filamentId);
  } else {
    d.filaments.removed = [...new Set([...list(d.filaments.removed), filamentId])];
    d.filaments.changed = list(d.filaments.changed).filter((c) => c.id !== filamentId);
  }
  return tidy(d);
}

// ---- profiles

// Where a profile's own entry lives in the differences: {entry} for one the group added (under an
// added filament, or added under the built-in default's filament), or {changed} for the built-in
// default's, its entry of `changed` (made when missing).
function profilePlace(d, filamentId, profileId, make) {
  const added = addedFilament(d, filamentId);
  if (added) return { entry: list(added.profiles).find((p) => p.id === profileId) };
  const filamentEntry = list(d.filaments.changed).find((c) => c.id === filamentId);
  const own = filamentEntry && isObject(filamentEntry.profiles) ? list(filamentEntry.profiles.added).find((p) => p.id === profileId) : undefined;
  if (own) return { entry: own };
  if (!make) return {};
  const pc = profilesChange(changedFilament(d, filamentId));
  pc.changed = list(pc.changed);
  let changed = pc.changed.find((c) => c.id === profileId);
  if (!changed) { changed = { id: profileId }; pc.changed.push(changed); }
  return { changed };
}

export function addProfile(differences, configuration, filamentId, profile) {
  mustHold(configuration, filamentId);
  const d = copyOf(differences);
  const entry = structuredClone(profile);
  for (const key of MAPS) if (isObject(entry[key]) && !Object.keys(entry[key]).length) delete entry[key];
  const added = addedFilament(d, filamentId);
  if (added) added.profiles = [...list(added.profiles), entry];
  else {
    const pc = profilesChange(changedFilament(d, filamentId));
    pc.added = [...list(pc.added), entry];
  }
  return tidy(d);
}

// The change of one map at the grain the merge applies it: each setting whose wanted value differs
// from the value seen now, a setting taken away as null, a per-flow value with null for each flow
// taken away; `before` the entry's own changes of the map so far, kept for the settings untouched.
function mapChange(before, seen, wanted) {
  const out = { ...(isObject(before) ? before : {}) };
  const names = new Set([...Object.keys(seen), ...Object.keys(wanted)]);
  for (const name of names) {
    if (same(seen[name], wanted[name])) continue;
    if (!(name in wanted)) { out[name] = null; continue; }
    const value = wanted[name];
    if (isObject(value)) {
      const flows = { ...value };
      if (isObject(seen[name])) for (const flow of Object.keys(seen[name])) if (!(flow in value)) flows[flow] = null;
      out[name] = flows;
    } else {
      out[name] = value;
    }
  }
  return out;
}

export function changeProfile(differences, configuration, filamentId, profileId, change) {
  const { profile } = mustHold(configuration, filamentId, profileId);
  const d = copyOf(differences);
  const place = profilePlace(d, filamentId, profileId, true);
  if (place.entry) {
    for (const key of FIELDS) if (key in change) place.entry[key] = change[key];
    for (const key of MAPS) {
      if (!(key in change)) continue;
      if (isObject(change[key]) && Object.keys(change[key]).length) place.entry[key] = structuredClone(change[key]);
      else delete place.entry[key];
    }
    return tidy(d);
  }
  const entry = place.changed;
  for (const key of FIELDS) if (key in change && change[key] !== profile[key]) entry[key] = change[key];
  for (const key of MAPS) {
    if (!(key in change)) continue;
    const next = mapChange(entry[key], isObject(profile[key]) ? profile[key] : {}, isObject(change[key]) ? change[key] : {});
    if (Object.keys(next).length) entry[key] = next;
    else delete entry[key];
  }
  return tidy(d);
}

export function removeProfile(differences, configuration, filamentId, profileId) {
  mustHold(configuration, filamentId, profileId);
  const d = copyOf(differences);
  const added = addedFilament(d, filamentId);
  if (added) {
    added.profiles = list(added.profiles).filter((p) => p.id !== profileId);
    return tidy(d);
  }
  const pc = profilesChange(changedFilament(d, filamentId));
  if (list(pc.added).some((p) => p.id === profileId)) {
    pc.added = pc.added.filter((p) => p.id !== profileId);
  } else {
    pc.removed = [...new Set([...list(pc.removed), profileId])];
    pc.changed = list(pc.changed).filter((c) => c.id !== profileId);
  }
  return tidy(d);
}
