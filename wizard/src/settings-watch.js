// What the Settings step keeps watching beyond its menus (unit 2W3):
//   - the check on the Settings step (the profiles design's details, "The check on the Settings
//     step"): whenever the step shows a new printer type and nozzle, profile or changes, the
//     profile's changes with the plate's on top go to POST /api/profiles/check for that one printer
//     type and nozzle; a change past the printer's limit is one amber line, and Next is off
//     (`settingsHeld` in the store, which the panel reads) until another printer, nozzle or profile
//     is chosen. A check that fails (the slice service unreachable) leaves Next on: the slice's own
//     check is the backstop. An answer overtaken by a newer choice is never shown;
//   - "None of this Onshape group's filaments fits …", which holds Next as well;
//   - the page's lines of the wider catalog: catalog_lost_shown once a page load and Onshape group
//     when the catalog entries answer lists anything lost, printer_type_none once a printer, nozzle
//     and reason (settings-choice.js gives their fields).
// `api` and `report` may be left out (a page whose entry point gives neither): then nothing is
// asked and no line written.
import { checkBody, checkLine, filamentField, lostLine, typeNoneLines } from './settings-choice.js';

export const CHECK_PATH = '/api/profiles/check';

// createSettingsWatch({store, api, changes, withPartChanges, report}): `changes()` gives the plate's
// changes as a map of setting name to value, `withPartChanges()` such a map for each part with
// settings of its own (settings.js). Each is asked about, and the first refused is the line.
export function createSettingsWatch({ store, api = null, changes = () => ({}), withPartChanges = () => [], report = null }) {
  let askedKey = null;     // the choice last asked about, as the body's JSON
  let shown = null;        // {key, line}: the answer's line for that choice
  const lostFor = new Set();
  const typeNone = new Set();

  function held(state) {
    const line = shown && shown.key === askedKey ? shown.line : null;
    return line ?? filamentField(state).noneFits ?? null;
  }

  function ask(state) {
    if (!api || state.step !== 'settings') return;
    const bodies = [changes(), ...withPartChanges()].map((each) => checkBody(state, each)).filter(Boolean);
    const key = bodies.length ? JSON.stringify(bodies) : null;
    if (key === askedKey) return;
    askedKey = key;
    if (!bodies.length) return;
    Promise.all(bodies.map((body) => api.post(CHECK_PATH, { json: body }))).then((answers) => {
      if (askedKey !== key) return;
      const refused = answers.map((answer) => (answer && answer.ok ? checkLine(store.get(), answer.body) : null));
      shown = { key, line: refused.find(Boolean) ?? null };
      update();
    }, () => {});
  }

  function lines(state) {
    if (typeof report !== 'function') return;
    const lost = lostLine(state);
    const group = state.group ?? '';
    if (lost && !lostFor.has(group)) { lostFor.add(group); report('catalog_lost_shown', lost); }
    for (const fields of typeNoneLines(state)) {
      const key = JSON.stringify([fields.printer, fields.diameter_mm, fields.flow, fields.reason]);
      if (!typeNone.has(key)) { typeNone.add(key); report('printer_type_none', fields); }
    }
  }

  let busy = false;
  function update() {
    if (busy) return;
    busy = true;
    try {
      const state = store.get();
      ask(state);
      const now = held(store.get());
      if (store.get().settingsHeld !== now) store.set({ settingsHeld: now });
      lines(store.get());
    } finally {
      busy = false;
    }
  }

  store.subscribe((state, before) => {
    if (state.step !== before.step || state.plate !== before.plate || state.configuration !== before.configuration
      || state.catalogEntries !== before.catalogEntries || state.settingsTable !== before.settingsTable
      || state.printers !== before.printers || state.group !== before.group) update();
  });
  update();

  return {
    // the amber line of a refused change for the choice shown, or null
    line: () => (shown && shown.key === askedKey ? shown.line : null),
    update,
  };
}
