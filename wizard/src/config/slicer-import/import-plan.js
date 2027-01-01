// What the user chose of the presets found, and the one save that adds it (the design of Fri
// 2027-01-01, "Adding"). Pure functions over the rows of import-reading.js, the configuration shown
// and the choices, a Map of a row's id to {ticked, name, target}: target, a process preset's only,
// is where its profile goes, 'row:<id>' for a filament of this import or 'filament:<id>' for one the
// configuration has.
//
//   startingChoices(rows, configuration)   the choices the screen opens with
//   settleTargets(rows, choices, configuration)
//                                          moves the profile of a row whose filament is no longer
//                                          ticked to the first filament left
//   targetsOf(rows, choices, configuration)
//                                          the filaments a profile can go under, [value, name]
//   choiceProblems(rows, choices, configuration)
//                                          {names: Map of row id to a sentence, limit}: limit the
//                                          sentence of a count passed or a filament gone, or null
//   newIds(rows, newId)                    the ids of what the rows would add, made once for a press
//   addedBy({rows, choices, configuration, ids})
//                                          {filaments: [whole], profiles: [{filamentId, profile}],
//                                          lines}: lines the history's lines, a filament's first
//   applied(differences, configuration, added)
//                                          the differences with all of it added
//   rowRefused(path, differences, rows, ids)
//                                          the rows whose filament or profile the front server's path
//                                          names, the profile's own first
import { cleanTyped, nameKey } from '../../panel/typed-names.js';
import { ADD_FILAMENT_AT_MOST, ADD_FILAMENT_PROFILE_NAME } from '../../sentences/filaments-sentences.js';
import { IMPORT_PROFILES_AT_MOST, IMPORT_PURPOSE, IMPORT_TARGET_GONE } from '../../sentences/import-sentences.js';
import { addFilaments, addProfile, filamentOf } from '../differences.js';
import { uniqueName } from '../filaments/catalog-search.js';
import { FILAMENTS_MAX, nameProblem as filamentNameProblem, shownName, sortedFilaments } from '../filaments/filament-model.js';
import { PURPOSE_MAX, addLine, nameProblem as profileNameProblem } from '../profiles/profile-model.js';

export const PROFILES_MAX = 20;
const LAYERS_OF_A_FILAMENT = 'medium';
const rowTarget = (row) => `row:${row.id}`;
const heldTarget = (filament) => `filament:${filament.id}`;

// The part of a preset's name before the printer it is for ("My PETG @BBL X1C" is "My PETG").
const shortName = (row) => {
  const name = cleanTyped(row.source).trim();
  return name.split(' @')[0].trim() || name || cleanTyped(row.parent).split(' @')[0].trim();
};

const tickedFilaments = (rows, choices) => rows.filter((r) => r.kind === 'filament' && choices.get(r.id).ticked);
const tickedPrints = (rows, choices, target) => rows.filter((r) => r.kind === 'print' && choices.get(r.id).ticked && choices.get(r.id).target === target);

export function targetsOf(rows, choices, configuration) {
  return [
    ...tickedFilaments(rows, choices).map((r) => [rowTarget(r), choices.get(r.id).name.trim() || r.source]),
    ...sortedFilaments(configuration).map((f) => [heldTarget(f), shownName(f)]),
  ];
}

const heldOf = (target, configuration) => (target.startsWith('filament:') ? filamentOf(configuration, target.slice('filament:'.length)) : null);

export function startingChoices(rows, configuration) {
  const choices = new Map();
  const names = configuration.filaments.map((f) => f.name);
  // the same filament for several printers is one filament here: the one for the user's printers is ticked
  const filaments = rows.filter((r) => r.kind === 'filament');
  const first = new Map();
  for (const row of [...filaments.filter((r) => r.yours), ...filaments]) if (!first.has(nameKey(shortName(row)))) first.set(nameKey(shortName(row)), row);
  let room = FILAMENTS_MAX - configuration.filaments.length;
  for (const row of filaments) {
    const ticked = first.get(nameKey(shortName(row))) === row && room > 0;
    if (ticked) room -= 1;
    const name = uniqueName(shortName(row), names);
    names.push(name);
    choices.set(row.id, { ticked, name });
  }
  const [firstTarget] = targetsOf(rows, choices, configuration)[0];
  const profiles = new Map();      // a target's profile names, those of this import among them
  for (const row of rows.filter((r) => r.kind === 'print')) {
    const beside = tickedFilaments(rows, choices).find((r) => r.file === row.file);
    const target = beside ? rowTarget(beside) : firstTarget;
    if (!profiles.has(target)) profiles.set(target, (heldOf(target, configuration)?.profiles ?? []).map((p) => p.name));
    const own = profiles.get(target);
    const ticked = own.length < PROFILES_MAX;
    const name = uniqueName(shortName(row), own);
    own.push(name);
    choices.set(row.id, { ticked, name, target });
  }
  return choices;
}

export function settleTargets(rows, choices, configuration) {
  const targets = targetsOf(rows, choices, configuration).map(([value]) => value);
  for (const row of rows) {
    const choice = choices.get(row.id);
    if (row.kind === 'print' && !targets.includes(choice.target)) [choice.target] = targets;
  }
}

export function choiceProblems(rows, choices, configuration) {
  const names = new Map();
  const taken = { filaments: configuration.filaments.slice() };
  for (const row of tickedFilaments(rows, choices)) {
    const { name } = choices.get(row.id);
    const problem = filamentNameProblem(name, taken, null);
    if (problem) names.set(row.id, problem);
    taken.filaments.push({ id: row.id, name });
  }
  let limit = taken.filaments.length > FILAMENTS_MAX && tickedFilaments(rows, choices).length ? ADD_FILAMENT_AT_MOST : null;
  const targets = targetsOf(rows, choices, configuration);
  const gone = rows.find((r) => r.kind === 'print' && choices.get(r.id).ticked && !targets.some(([value]) => value === choices.get(r.id).target));
  if (gone) limit = limit ?? IMPORT_TARGET_GONE(choices.get(gone.id).name);
  for (const [target, filamentName] of targets) {
    const prints = tickedPrints(rows, choices, target);
    const held = heldOf(target, configuration);
    const filament = { name: filamentName, profiles: held ? held.profiles.slice() : [] };
    for (const row of prints) {
      const { name } = choices.get(row.id);
      const problem = profileNameProblem(name, filament, null);
      if (problem) names.set(row.id, problem);
      filament.profiles.push({ id: row.id, name });
    }
    if (prints.length && filament.profiles.length > PROFILES_MAX) limit = limit ?? IMPORT_PROFILES_AT_MOST(filamentName);
  }
  return { names, limit };
}

export const newIds = (rows, newId) => new Map(rows.map((r) => [r.id, { filament: newId(), profile: newId() }]));

const purposeOf = (row) => cleanTyped(IMPORT_PURPOSE(row.parent)).slice(0, PURPOSE_MAX);

// The filament changes every profile of a filament has alike: they are what makes it that filament
// (G-Flex PETG is Generic PETG with its own), so a profile added under it has them too.
function sharedChanges(filament) {
  const [one, ...others] = filament.profiles.map((p) => p.filament_overrides ?? {});
  return Object.fromEntries(Object.entries(one).filter(([name, value]) => others.every((o) => JSON.stringify(o[name]) === JSON.stringify(value))));
}

const profileOf = (row, name, id, filamentOverrides) => ({
  id, name, purpose: purposeOf(row), layers: row.layers ?? LAYERS_OF_A_FILAMENT,
  overrides: row.kind === 'print' ? { ...row.overrides } : {}, filament_overrides: structuredClone(filamentOverrides),
});
const withoutEmptyMaps = (profile) => Object.fromEntries(Object.entries(profile).filter(([, v]) => typeof v === 'string' || Object.keys(v).length));

export function addedBy({ rows, choices, configuration, ids }) {
  const nameOf = (row) => choices.get(row.id).name.trim();
  const filaments = tickedFilaments(rows, choices).map((row) => {
    const prints = tickedPrints(rows, choices, rowTarget(row));
    const profiles = prints.length
      ? prints.map((p) => profileOf(p, nameOf(p), ids.get(p.id).profile, row.overrides))
      : [profileOf(row, ADD_FILAMENT_PROFILE_NAME, ids.get(row.id).profile, row.overrides)];
    return { id: ids.get(row.id).filament, name: nameOf(row), catalog_filament: row.alias, profiles: profiles.map(withoutEmptyMaps) };
  });
  const profiles = [];
  const lines = filaments.map((f) => ({ what: 'filament', how: 'added', name: f.name, profiles: f.profiles.map((p) => p.name) }));
  for (const filament of sortedFilaments(configuration)) {
    for (const row of tickedPrints(rows, choices, heldTarget(filament))) {
      const name = nameOf(row);
      profiles.push({ filamentId: filament.id, profile: profileOf(row, name, ids.get(row.id).profile, sharedChanges(filament)) });
      lines.push(addLine(name, filament));
    }
  }
  return { filaments, profiles, lines };
}

export function applied(differences, configuration, added) {
  let next = added.filaments.length ? addFilaments(differences, added.filaments) : differences;
  for (const { filamentId, profile } of added.profiles) next = addProfile(next, configuration, filamentId, profile);
  return next;
}

export function rowRefused(path, differences, rows, ids) {
  const at = /^filaments\.(added|changed)\[(\d+)\](?:\.profiles(?:\.added)?\[(\d+)\])?/.exec(path ?? '');
  const filament = at ? differences.filaments?.[at[1]]?.[Number(at[2])] : null;
  if (!filament) return [];
  const profiles = Array.isArray(filament.profiles) ? filament.profiles : (filament.profiles?.added ?? []);
  const profile = at[3] === undefined ? null : profiles[Number(at[3])];
  return [
    ...rows.filter((r) => profile && ids.get(r.id).profile === profile.id),
    ...rows.filter((r) => r.kind === 'filament' && ids.get(r.id).filament === filament.id),
  ].filter((row, n, all) => all.indexOf(row) === n);
}
