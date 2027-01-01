// The build plate a slice is for (docs/specs/2027-01-01-build-plate-design.md): which ones the
// Settings step offers, the one chosen, and the sentence when the one chosen is not offered any more.
//
//   offeredBuildPlates   the words of the build plates the printer takes and the filament supports
//   buildPlateField      the Build plate menu's rows and the one chosen, or null for no menu
//   chooseBuildPlate     what a pick on the menu writes into the store
//   buildPlateOf         the build plate the plate is sliced for, or null where there is no choice
//   otherPrinterLine     the Send step's sentence for a printer the build plate chosen does not go on
//   createBuildPlate     the store's `plate.buildPlate` kept in step with the browser's storage
//
// A build plate is its word between the components ("hot_plate"); BUILD_PLATE_NAMES gives its name. The
// table of settings' row of a printer type and nozzle lists the words it takes (`build_plates`); a
// row without the list (a Prusa's, or a slice service's of before) has no menu, and no build plate is
// sent for it. Each catalog filament profile of the entries states its two temperatures for a build
// plate; 0 is how Orca writes that the filament does not go on it.
import { configurationComing } from './configurations.js';
import { catalogRowOf, contextOf, targetLabel } from './plate-target.js';
import { BUILD_PLATE_NAMES } from './sentences/profile-words-sentences.js';
import {
  BUILD_PLATE_NOT_FOR_FILAMENT, BUILD_PLATE_NOT_ON_PRINTER, CHOOSE_A_BUILD_PLATE, IS_CHOSEN,
} from './sentences/settings-sentences.js';

export const TEXTURED_PEI = 'textured_plate';
const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const list = (v) => (Array.isArray(v) ? v : []);
const number = (v) => {
  const text = Array.isArray(v) ? v[0] : v;
  return text === null || text === undefined || text === '' || !Number.isFinite(Number(text)) ? null : Number(text);
};

// The words a printer type and nozzle takes, in the menu's order, or null when its row lists none.
function takenBy(catalogPrinters, type) {
  const row = catalogRowOf(catalogPrinters, type);
  return row && Array.isArray(row.build_plates) ? Object.keys(BUILD_PLATE_NAMES).filter((word) => row.build_plates.includes(word)) : null;
}

// Whether a filament goes on a build plate: neither of its temperatures is 0, and both are stated.
// Textured PEI needs no statement, as in the slice service (build_plates.py `supported`).
function goesOn(word, stated, overrides) {
  const pair = [`${word}_temp_initial_layer`, `${word}_temp`]
    .map((name, i) => number(Object.hasOwn(overrides, name) ? overrides[name] : list(stated[word])[i]));
  return !pair.includes(0) && (word === TEXTURED_PEI || !pair.includes(null));
}

// offeredBuildPlates({catalogPrinters, entries, type, filament, overrides}): the words offered for
// a printer type and nozzle and a catalog filament (its Orca name, or null with `alias` for the one that fits),
// with the profile's and the plate's filament changes; null for no choice.
export function offeredBuildPlates({ catalogPrinters, entries, type, filament = null, alias = null, overrides = {} }) {
  const taken = type ? takenBy(catalogPrinters, type) : null;
  if (!taken) return null;
  const profiles = list(entries && entries.filaments).filter((f) => filament !== null || f.alias === alias).flatMap((f) => list(f.profiles));
  const profile = profiles.find((p) => (filament !== null ? p.name === filament
    : list(p.fits).some((fit) => fit.printer === type.printer && fit.nozzle_flow === type.nozzle_flow)));
  return profile && isObject(profile.build_plates) ? taken.filter((word) => goesOn(word, profile.build_plates, overrides)) : taken;
}

function plateProfile({ configuration, plate }) {
  const filaments = list(configuration && configuration.filaments);
  const filament = (plate.filamentId ? filaments.find((f) => f.id === plate.filamentId) : null) ?? filaments.find((f) => f.name === plate.filament);
  const profiles = list(filament && filament.profiles);
  return (plate.profileId ? profiles.find((p) => p.id === plate.profileId) : null) ?? profiles.find((p) => p.name === plate.profile) ?? null;
}

// What the plate as it stands is offered: null for no choice, undefined while the configuration is
// not worked out for the printer type and nozzle yet.
function offeredNow(state, changes) {
  const type = state.plate.sliceFor;
  const { catalogPrinters } = contextOf(state);
  if (!type || catalogPrinters.length === 0) return undefined;
  if (!takenBy(catalogPrinters, type)) return null;
  const at = state.configurationFor;
  const profile = plateProfile(state);
  if (configurationComing(state) || !at || at.printer !== type.printer || at.nozzle_flow !== type.nozzle_flow || !profile || !profile.filament) return undefined;
  return offeredBuildPlates({
    catalogPrinters, type, entries: state.catalogEntries, filament: profile.filament, overrides: { ...profile.filament_overrides, ...changes },
  });
}

// The build plate the plate is sliced for, or null where the printer type and nozzle give no choice.
export function buildPlateOf(state) {
  const type = state.plate.sliceFor;
  return type && takenBy(contextOf(state).catalogPrinters, type) ? state.plate.buildPlate ?? TEXTURED_PEI : null;
}

// The Build plate field: {rows, chosen, line}, or null with no menu. `line` says which build plate went
// and what is chosen in its place.
export function buildPlateField(state) {
  const chosen = buildPlateOf(state);
  if (chosen === null) return null;
  const offered = state.plate.buildPlates ?? [];
  const words = offered.includes(chosen) ? offered : [chosen, ...offered];
  const { buildPlateReplaced: replaced } = state.plate;
  return { rows: words.map((word) => ({ key: word, label: BUILD_PLATE_NAMES[word] })), chosen, line: replaced ? replacedWords(replaced) : null };
}
const replacedWords = (r) => `${r.why} ${IS_CHOSEN(BUILD_PLATE_NAMES[r.now])}`;

export const chooseBuildPlate = (state, word) => (buildPlateField(state)?.rows.some((r) => r.key === word)
  ? { plate: { buildPlate: word, buildPlatePicked: word, buildPlateReplaced: null } } : null);

// Why a build plate is not offered: the printer does not take it, or the filament does not go on it.
function whyNot(word, { taken, printer, filament }) {
  return taken.includes(word) ? BUILD_PLATE_NOT_FOR_FILAMENT(filament, BUILD_PLATE_NAMES[word]) : BUILD_PLATE_NOT_ON_PRINTER(printer, BUILD_PLATE_NAMES[word]);
}

// otherPrinterLine(state, {type, name, alias, changes}): the Send step's sentence when the build
// plate chosen does not go with the printer type and nozzle `type` of `name`, or null.
export function otherPrinterLine(state, { type, name, alias, changes = {} }) {
  const word = buildPlateOf(state);
  const { catalogPrinters } = contextOf(state);
  const taken = takenBy(catalogPrinters, type);
  if (word === null || !taken) return null;
  const offered = offeredBuildPlates({ catalogPrinters, type, alias, entries: state.catalogEntries, overrides: changes });
  return offered.includes(word) ? null : `${whyNot(word, { taken, printer: name, filament: state.plate.filament })} ${CHOOSE_A_BUILD_PLATE}`;
}

// What the browser remembers a user's pick by: the printer, or a printer type's model.
const printerKey = (state) => {
  const { target } = state.plate;
  if (!target) return null;
  return target.printer ? `printer/${target.printer}` : `model/${target.printer_type.printer.replace(/ [\d.]+ nozzle$/, '')}`;
};

// createBuildPlate({store, storage, notify}) keeps, in the store's `plate`:
//   buildPlate          the build plate chosen; null on a new plate until its printer is known
//   buildPlateFor       the printer it was chosen for (printerKey)
//   buildPlates         the words offered
//   buildPlateReplaced  {lost, why, now, at}: one that went and what is chosen in its place, until the
//                       next pick, another printer, filament or profile, or the lost one being offered again
//   buildPlatePicked    the user's pick, remembered for the printer and put back to null
// A plate whose printer changes takes the build plate remembered for the new one, else Textured PEI; at
// the Send step and the Preview step the plate keeps the one it was laid out and sliced with. One that is not offered gives way to
// Textured PEI, else to the first offered; away from the Settings step `notify` says so too.
export function createBuildPlate({ store, storage, notify = () => {} }) {
  let plateId = null;
  let busy = false;
  let remembered = {};

  function step() {
    const state = store.get();
    if (busy || !state.plateId) return;
    busy = true;
    try {
      const { plate } = state;
      const key = printerKey(state);
      let { buildPlate: word = null, buildPlateFor: chosenFor = null, buildPlateReplaced: replaced = null } = plate;
      if (state.plateId !== plateId) {
        plateId = state.plateId;
        word = storage.buildPlate();
        chosenFor = word === null ? null : key;
        replaced = null;
      }
      if (word !== null && !Object.hasOwn(BUILD_PLATE_NAMES, word)) word = TEXTURED_PEI;
      if (plate.buildPlatePicked && key) {
        remembered = { ...remembered, [key]: plate.buildPlatePicked };
        storage.setBuildPlates(remembered);
      }
      const offered = offeredNow(state, storage.plate().settings.changes);
      const sliced = state.step === 'send' || state.step === 'preview';
      let opening = false;
      if (chosenFor !== key && key !== null && (word !== null && sliced ? true : offered !== undefined)) {
        opening = word === null;
        const before = word;
        if (word === null || !sliced) word = remembered[key] ?? TEXTURED_PEI;
        replaced = before !== null && offered && offered.includes(word) && !offered.includes(before) ? gone(state, before, word) : null;
        chosenFor = key;
      }
      if (offered && state.step !== 'send') {
        const at = JSON.stringify([key, plate.filament, plate.profile]);
        if (replaced && (replaced.at !== at || offered.includes(replaced.lost))) replaced = null;
        if (word !== null && offered.length && !offered.includes(word)) {
          const now = offered.includes(TEXTURED_PEI) ? TEXTURED_PEI : offered[0];
          replaced = gone(state, word, now);
          word = now;
        }
      }
      if (replaced && replaced !== plate.buildPlateReplaced && !opening && state.step !== 'settings') {
        notify({ kind: 'warn', what: replaced.why, todo: IS_CHOSEN(BUILD_PLATE_NAMES[replaced.now]), key: 'build-plate' });
      }
      if (word !== null && word !== storage.buildPlate()) storage.update({ build_plate: word });
      const next = { buildPlate: word, buildPlateFor: chosenFor, buildPlates: offered === undefined ? plate.buildPlates ?? null : offered, buildPlateReplaced: replaced, buildPlatePicked: null };
      const patch = Object.fromEntries(Object.entries(next).filter(([name, v]) => JSON.stringify(v) !== JSON.stringify(plate[name] ?? null)));
      if (Object.keys(patch).length) store.set({ plate: patch });
    } finally {
      busy = false;
    }
  }

  function gone(state, lost, now) {
    const ctx = contextOf(state);
    const why = whyNot(lost, { taken: takenBy(ctx.catalogPrinters, state.plate.sliceFor), printer: targetLabel(state.plate.target, ctx), filament: state.plate.filament });
    return { lost, why, now, at: JSON.stringify([printerKey(state), state.plate.filament, state.plate.profile]) };
  }

  const READ = ['plateId', 'step', 'plate', 'settingsTable', 'catalogEntries', 'configuration', 'configurationFor', 'configurationOf', 'group', 'printers'];
  store.subscribe((state, before) => { if (READ.some((name) => state[name] !== before[name])) step(); });
  return {
    // Takes the build plates remembered for each printer, then the plate's own.
    async start() {
      remembered = await storage.buildPlates();
      step();
    },
  };
}
