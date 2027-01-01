// Unit 3W1's sentences (a filament's section, This filament, Remove this filament, Add a filament's
// search, the lost and no-longer-offered marks), part of the page's text table (../sentences.js
// re-exports every export here, with `export *`, which drops a name two files export: every key is
// prefixed FILAMENTS_ or ADD_FILAMENT_). Each sentence is held to the wording rules by
// tests/sentences-rules.test.js; its words are the specs' where they quote one (editing an Onshape
// group's configuration, "A filament's section"; the wider profile catalog, "In the configuration
// area", "Lost and no longer offered" and its details' "Words"). A sentence marked (the build's) is
// not quoted by a spec.

// a list of names in words: "A", "A and B", "A, B and C"
export const FILAMENTS_LISTED = (names) => {
  const all = Array.isArray(names) ? names : [names];
  return all.length <= 1 ? all.join('') : `${all.slice(0, -1).join(', ')} and ${all[all.length - 1]}`;
};

// ---- a filament's section
export const FILAMENTS_HEADING = 'Filaments';
export const FILAMENTS_PROFILES = 'Profiles';
export const FILAMENTS_ADD_PROFILE = 'Add a profile';
export const FILAMENTS_THIS = 'This filament';
export const FILAMENTS_NAME = 'Name';
export const FILAMENTS_FROM_CATALOG = 'From PenguinSlicer\'s catalog';
// a profile's row: what it is for, then its Layers ("Strong parts: 6 walls, 40% infill · Medium")
export const FILAMENTS_PROFILE_LINE = (purpose, layers) => (layers ? `${purpose} · ${layers}` : String(purpose));
export const FILAMENTS_NAME_LENGTH = 'A name has 1 to 40 characters.';
export const FILAMENTS_NAME_TAKEN = (name) => `Another filament is already named ${name}.`;
export const FILAMENTS_REMOVE = 'Remove this filament';
export const FILAMENTS_REMOVE_YES = 'Remove';
// (`group` null for the user's own configuration, Only me: the question alone)
export const FILAMENTS_REMOVE_ASK = (name, profiles, group) => {
  const all = Array.isArray(profiles) ? profiles : [profiles];
  return `Remove ${name} and its ${all.length === 1 ? 'profile' : 'profiles'} ${FILAMENTS_LISTED(all)}?${group === null ? '' : ` Everyone in ${group} loses them.`}`;
};
export const FILAMENTS_ONLY = 'The configuration needs at least one filament.';

// ---- the lines of the catalog filament a filament is on
export const FILAMENTS_HIGH_FLOW_STANDARD = 'Standard nozzle values on a High Flow nozzle.';
export const FILAMENTS_NO_LONGER_OFFERED = 'No longer offered. It still slices.';
export const FILAMENTS_LOST = 'PenguinSlicer can no longer slice with this filament. Add another filament and remove this one.';

// ---- Add a filament
export const ADD_FILAMENT_LABEL = 'Add a filament';
export const ADD_FILAMENT_LINE = (group) => `Filaments from PenguinSlicer's catalog, for ${group}`;
// (the build's: while the offered catalog filaments are read)
export const ADD_FILAMENT_READING = 'Reading PenguinSlicer\'s catalog…';
// the count line: a single filament reads in the singular (the build's), the specs quoting the plural
const filaments = (n) => `${n} ${n === 1 ? 'filament' : 'filaments'}`;
const fit = (n) => (n === 1 ? 'fits' : 'fit');
export const ADD_FILAMENT_COUNT_YOURS = (n) => `${filaments(n)} ${fit(n)} your printers.`;
export const ADD_FILAMENT_COUNT_MODEL = (n, model) => `${filaments(n)} ${fit(n)} a ${model}.`;
export const ADD_FILAMENT_COUNT_ALL = (n) => `${filaments(n)}.`;
export const ADD_FILAMENT_SHOWN = (n) => `${n} shown.`;
export const ADD_FILAMENT_SEARCH = 'Search by name, brand or material';
export const ADD_FILAMENT_BRAND = 'Brand';
export const ADD_FILAMENT_ALL_BRANDS = 'All brands';
export const ADD_FILAMENT_MATERIAL = 'Material';
export const ADD_FILAMENT_ALL_MATERIALS = 'All materials';
export const ADD_FILAMENT_PRINTER = 'Printer';
export const ADD_FILAMENT_YOUR_PRINTERS = 'Your printers';
export const ADD_FILAMENT_ALL_PRINTERS = 'All printers';
export const ADD_FILAMENT_IN_USE = (names) => `In use as ${FILAMENTS_LISTED(names)}`;
export const ADD_FILAMENT_NOT_FOR = (names) => `Not for ${FILAMENTS_LISTED(names)}.`;
export const ADD_FILAMENT_NOT_FOR_MODEL = (model) => `Not for a ${model}.`;
export const ADD_FILAMENT_NOT_FOR_YOURS = 'Not for your printers.';
export const ADD_FILAMENT_NO_MATCH = 'No filament matches. Change the search or the menus.';
export const ADD_FILAMENT_ADD = 'Add';
export const ADD_FILAMENT_AT_MOST = 'The configuration holds at most 20 filaments.';
// each new filament's one profile
export const ADD_FILAMENT_PROFILE_NAME = 'Standard';
export const ADD_FILAMENT_PROFILE_PURPOSE = (alias) => `${alias} as Orca ships it`;
