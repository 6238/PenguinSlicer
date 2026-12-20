// The page opening, and every later read of the configuration (wizard/README-details.md, "The
// current group", "The configuration and the table of settings", "What the browser keeps"; from
// stage 1 of the plan before other Onshape groups, the configuration's new form):
//   1. GET /api/settings-table?format=2 and GET /api/me, at once: the table acts for no group, and
//      the Layout step's plate, the plate summary and the change details are drawn from it;
//   2. the tab's plate from the browser's storage, for the user /api/me names (the storage module
//      stores `owner` from the start and clears every plate for a different user) and its current
//      group: the tab's own plate's group while the user has it, otherwise the stored current
//      group, otherwise the first of the user's groups;
//   3. GET /api/configuration?shape=new, with X-PenguinSlicer-Group naming that group: the built-in
//      default merged with the Onshape group's differences; the header names its `name`, which is
//      always the Onshape group's;
//   4. POST /api/catalog/entries for the printer type and nozzle the page slices for (the built-in
//      default's, configuration.js DEFAULT_TARGET) and every catalog filament the configuration
//      names: each profile's filament profile and Orca print settings, and the profile values.
//      The configuration the store holds is the merged one worked out from them
//      (configuration.js, resolveConfiguration), and the plate's filament and profile are kept
//      by their ids, then by name, or replaced by the first and said in a notification when gone.
// The configuration is read again at every move between steps, when the page becomes visible
// again, when the Filament or Profile menu opens (at most once every `menuGapMs`, 1 s) and from the
// reload glyph, every read coalesced with one in flight. A read whose revision and built-in
// default's version equal the held ones changes nothing; another reads the catalog entries again.
// The table of settings is read again only when it lacks the printer type and nozzle.
//
// Older answers, during a deploy's overlap (contracts/wizard-front-server.md, "Older answers"): an
// answer in the format 1 form from a front server older than the page, or from one older than a
// front server the page has heard, is retried quietly; an answer in the new form from a front
// server older than one the page has heard is ignored, so a filament a newer release adds never
// comes and goes. While the page holds no configuration, an ignored answer is retried quietly too.
//
// Every failure on the way is an error report shown as a notification: the report of the
// component that wrote it, or the wizard's own wizard.bad_answer for an answer the page cannot
// use. A quiet failure is retried by the module that makes every request, and is no failure here.
//
// From then on the stored plate follows the store: a change of step, filament or profile is
// written at once, the filament and profile with the configuration's ids beside their names.
//
// From stage 2 (unit 2W3, several printers) the printer type and nozzle are the plate's own: the
// store's `plate.sliceFor`, which plate-target.js keeps from the plate's target and nozzle chosen
// (the built-in default's, DEFAULT_TARGET, until it has one). The catalog entries are asked for it
// and held in the store (`catalogEntries`, whose fits the Settings step reads for every printer
// type); a change of it reads the entries again when they lack its row of layers, and works the
// configuration out for it, the store's `printer` (the plate's size) following. A plate whose
// filament then fits no longer moves to the first that fits, as a removed filament does, saying
// so, but never on the Send step (the wider profile catalog's "A stored plate").
import {
  DEFAULT_TARGET, catalogPrinter, configurationNewProblem, entriesProblem, entriesRequest, firstChoice, isFormat1Answer,
  meProblem, resolveConfiguration, settleChoice, settingsTableProblem, tableView, takesWaiting, waitsForSlice,
} from './configuration.js';
import { chooseByUser } from './home.js';
import { createPlateTarget } from './plate-target.js';
import { isNewer } from './reloading.js';
import { retryWaitS } from './retry.js';
import { realClock } from './seams/clock.js';
import { CANNOT_BE_PRINTED_ON, CONFIG_FILAMENT_GONE, CONFIG_NOW_USES, CONFIG_PROFILE_GONE, badAnswer } from './sentences.js';

// The least time between two reads of the configuration made because a menu opened.
export const MENU_READ_GAP_MS = 1000;
// The Settings step's Filament and Profile menus, whose opening reads the configuration.
const MENUS = new Set(['p-filament', 'p-profile']);
const CONFIGURATION_PATH = '/api/configuration?shape=new';
const TABLE_PATH = '/api/settings-table?format=2';
const ENTRIES_PATH = '/api/catalog/entries';
const VERSION_HEADER = 'X-PenguinSlicer-Version';
// A version of the version's form older than any, so that isNewer tells a version of that form.
const OLDEST = '19700101T000000Z-0';

// An answer, or the wizard's own report when its body is not of the shape the page needs.
function usable(answer, path, problem) {
  if (!answer.ok) return answer;
  const fault = problem(answer.body);
  if (fault === null) return answer;
  return { ok: false, status: answer.status, report: { ...badAnswer(path, answer.status, JSON.stringify(answer.body)), detail: `${path}: ${fault}` } };
}

// The front server's version of an answer, or null.
const versionOf = (answer) => (typeof answer.header === 'function' ? answer.header(VERSION_HEADER) : null);

// The page's own version, from its <meta>, as the page's entry point reads it.
function pageVersion() {
  const meta = globalThis.document?.querySelector?.('meta[name="penguinslicer-version"]');
  return meta ? meta.content : '';
}

// endOpening(opening, {report, mark}): how the page's entry point ends the opening. An opening
// that resolves marks the document opened (mark('true')); one that throws, a fault of the page's
// own code, is reported as `page_failed` and marks the document failed (mark('failed')), so the
// rejection is never left unhandled and the page's tests stop waiting. Resolves to the outcome,
// {opened: false} on a throw.
export async function endOpening(opening, { report, mark }) {
  try {
    const outcome = await opening;
    mark('true');
    return outcome;
  } catch (err) {
    const name = err && err.name ? err.name : 'Error';
    const message = err && err.message ? err.message : String(err);
    report('page_failed', { detail: `opening the page: ${name}: ${message}` });
    mark('failed');
    return { opened: false };
  }
}

// openWizard({api, store, panel, storage, choose, groupChoice, clock, random, version, doc,
// menuGapMs}) resolves to {opened, selfReload}: opened false when /api/me could not be used (its
// report is shown, and nothing is asked or stored for a group); selfReload true when this load is
// the page's own reload for a new version, which says nothing. `choose` is the page's home's way of
// choosing the current group (home.js); `groupChoice` the current group's module (groups.js), whose
// notice of a group the user left is shown on opening. `clock` and `random` time the quiet retries
// of an older answer; `version` is the page's own version (from its <meta> unless given); `doc` the
// document whose visibility and menus start a read (none in a test that gives none).
//
// From stage 3 (the editing design's "A plate that is open"; unit 3A's seam, whose two rules unit
// 3W5 fills in configuration.js, `waiting` here only so a test can give its own): a newer
// configuration read while waitsForSlice(state) says so is held back, the store's
// `configurationWaiting` saying it waits, until takesWaiting(state, before) says a change of the
// store takes it or takeWaiting() is called (Slice again); a read asked after the user's own save,
// reloadConfiguration({ownSave: true}), takes the newer configuration at once. The outcome carries
// takeWaiting().
export async function openWizard({
  api, store, panel, storage, choose = chooseByUser, groupChoice = null,
  clock = realClock, random = Math.random, version = pageVersion(), doc = globalThis.document ?? null, menuGapMs = MENU_READ_GAP_MS,
  waiting = { waitsForSlice, takesWaiting },
}) {
  const tell = (report, key) => panel.notify({ kind: 'error', what: report.message, todo: report.remedy, key });
  // The printer type and nozzle the plate is sliced for now, and the one the store's configuration
  // was worked out for.
  const targetNow = () => {
    const s = store.get().plate.sliceFor;
    return s && typeof s.printer === 'string' ? s : DEFAULT_TARGET;
  };
  const sameTarget = (a, b) => Boolean(a && b) && a.printer === b.printer && a.nozzle_flow === b.nozzle_flow;
  let resolvedFor = null;

  // What the page holds of the reads: the table and the catalog entries as answered, and of the
  // configuration taken, its Onshape group, revision and built-in default's version, and the
  // answer itself.
  let table = null;
  let entries = null;
  let held = null;
  let heldBody = null;
  // The newest front server's version heard on any answer.
  let newest = null;
  const hear = (v) => { if (typeof v === 'string' && isNewer(v, newest ?? OLDEST)) newest = v; };
  if (typeof api.onVersion === 'function') api.onVersion(hear);

  // The store's table and printer, from the table and the catalog entries held.
  const tablePatch = () => {
    const target = resolvedFor ?? targetNow();
    return { settingsTable: tableView(table, entries), printer: catalogPrinter(table, target.printer, target.nozzle_flow) };
  };

  async function readTable() {
    const answer = usable(await api.get(TABLE_PATH), TABLE_PATH, settingsTableProblem);
    if (!answer.ok) { tell(answer.report, 'settings-table'); return false; }
    table = answer.body;
    store.set(tablePatch());
    return true;
  }

  // Whether an answer comes from a front server older than `than` (a version), by the answer's
  // own header; never when either is not of the version's form.
  const olderThan = (answer, than) => {
    const v = versionOf(answer);
    return typeof v === 'string' && typeof than === 'string' && isNewer(than, v);
  };

  // The quiet retries of an older answer, with the one retry policy's waits.
  let retryTimer = null;
  let retries = 0;
  function retryQuietly() {
    if (retryTimer !== null) return;
    retryTimer = clock.after(retryWaitS(retries, random) * 1000, () => { retryTimer = null; reloadConfiguration(); });
    retries += 1;
  }

  // A newer configuration held back (stage 3), and the user's own saves asked and served: a read
  // started after an own save takes what it reads at once.
  let waitingBody = null;
  let ownSaves = 0;
  let ownServed = 0;

  // One read of the configuration, then of the catalog entries when the configuration changed.
  // Resolves true when the page holds a configuration read now or before. `own` is the count of the
  // user's own saves this read was started after, or null when none waits to be served.
  async function readConfiguration(own = null) {
    const raw = await api.get(CONFIGURATION_PATH);
    if (!raw.ok) { tell(raw.report, 'configuration'); return false; }
    hear(versionOf(raw));
    if (isFormat1Answer(raw.body) && (olderThan(raw, version) || olderThan(raw, newest))) {
      retryQuietly();
      return held !== null;
    }
    if (olderThan(raw, newest)) {
      if (held === null) retryQuietly();
      return held !== null;
    }
    const answer = usable(raw, CONFIGURATION_PATH, configurationNewProblem);
    if (!answer.ok) { tell(answer.report, 'configuration'); return false; }
    retries = 0;
    const body = answer.body;
    const { group } = store.get();
    if (held && held.group === group && held.revision === body.revision && held.defaultVersion === body.default_version) {
      if (own !== null) ownServed = Math.max(ownServed, own);
      // the configuration held again: one waiting is no longer newer
      if (waitingBody) { waitingBody = null; store.set({ configurationWaiting: null }); }
      if (store.get().configName !== body.name) store.set({ configName: body.name });
      return true;
    }
    if (held && held.group === group && own === null && waiting.waitsForSlice(store.get())) {
      const mark = { revision: body.revision, default_version: body.default_version };
      waitingBody = body;
      const was = store.get().configurationWaiting;
      if (!was || was.revision !== mark.revision || was.default_version !== mark.default_version) store.set({ configurationWaiting: mark });
      return true;
    }
    if (!(await adopt(body))) return false;
    if (own !== null) ownServed = Math.max(ownServed, own);
    return true;
  }

  // A configuration read taken: the catalog entries read for it, then worked out and taken into the
  // store; any configuration waiting is superseded.
  async function adopt(body) {
    const { group, plate } = store.get();
    const target = targetNow();
    const found = usable(await api.post(ENTRIES_PATH, { json: entriesRequest(body.configuration, target) }), ENTRIES_PATH, entriesProblem);
    if (!found.ok) { tell(found.report, 'catalog-entries'); return false; }
    entries = found.body;
    held = { group, revision: body.revision, defaultVersion: body.default_version };
    heldBody = body;
    if (waitingBody === body || store.get().configurationWaiting) { waitingBody = null; store.set({ configurationWaiting: null }); }
    take(target, plate);
    return true;
  }

  // The configuration waiting taken now (Slice again, or a change of the store takesWaiting names);
  // resolves true once taken, false when none waits or it could not be.
  let taking = null;
  function takeWaiting() {
    if (!waitingBody) return Promise.resolve(false);
    if (taking) return taking;
    taking = (async () => {
      await reading;
      const body = waitingBody;
      return body ? adopt(body) : false;
    })().finally(() => { taking = null; });
    return taking;
  }

  // The held configuration worked out for `target` and taken into the store, with the plate's
  // filament and profile settled against it.
  function take(target, plate = store.get().plate) {
    resolvedFor = target;
    const configuration = resolveConfiguration(heldBody, entries, target);
    let choice = settleChoice(configuration, { filament: plate.filament, profile: plate.profile, filamentId: plate.filamentId, profileId: plate.profileId });
    let unfit = null;
    if (!choice.gone && store.get().step !== 'send') {
      const filament = configuration.filaments.find((f) => f.name === choice.filament);
      const first = firstChoice(configuration);
      const fits = (f) => Boolean(f && f.profiles.some((p) => p.filament));
      if (filament && !fits(filament) && first.filament !== choice.filament && fits(configuration.filaments.find((f) => f.name === first.filament))) {
        unfit = filament.catalog_filament;
        choice = { ...first, gone: null };
      }
    }
    store.set({
      configuration, configName: heldBody.name, catalogEntries: entries, ...tablePatch(), configurationFor: target,
      plate: { filament: choice.filament, filamentFull: choice.filament, profile: choice.profile, filamentId: choice.filamentId, profileId: choice.profileId },
    });
    if (choice.gone) {
      const what = choice.gone.filament !== undefined && choice.gone.profile === undefined
        ? CONFIG_FILAMENT_GONE(choice.gone.filament)
        : CONFIG_PROFILE_GONE(choice.gone.profile, choice.gone.filament);
      panel.notify({ kind: 'warn', what, todo: CONFIG_NOW_USES(choice.filament, choice.profile), key: 'configuration-choice' });
    }
    if (unfit !== null) {
      const model = catalogPrinter(table, target.printer, target.nozzle_flow)?.model ?? target.printer;
      panel.notify({ kind: 'warn', what: CANNOT_BE_PRINTED_ON(unfit, model), todo: CONFIG_NOW_USES(choice.filament, choice.profile), key: 'configuration-choice' });
    }
  }

  // A new printer type and nozzle for the plate: the entries read again when they lack its row of
  // layers, then the configuration worked out for it.
  async function retarget() {
    const target = targetNow();
    if (!heldBody || sameTarget(target, resolvedFor)) return;
    if (!entries || !entries.layers || !entries.layers[target.printer]) {
      const found = usable(await api.post(ENTRIES_PATH, { json: entriesRequest(heldBody.configuration, target) }), ENTRIES_PATH, entriesProblem);
      if (!found.ok) { tell(found.report, 'catalog-entries'); return; }
      // moved again while the entries were read: the newer move reads its own
      if (!sameTarget(targetNow(), target)) { await retarget(); return; }
      entries = found.body;
    }
    take(target);
    if (table && !catalogPrinter(table, target.printer, target.nozzle_flow)) await readTable();
  }
  let retargeting = Promise.resolve();

  let reading = null;
  let lastReadAt = null;
  // reloadConfiguration({ownSave}): one read, coalesced with one in flight; after the user's own save
  // ({ownSave: true}) a read in flight is followed by one started after the save, which takes it.
  function reloadConfiguration(options = {}) {
    if (options && options.ownSave === true) ownSaves += 1;
    if (reading) return options && options.ownSave === true ? reading.then(() => reloadConfiguration()) : reading;
    lastReadAt = clock.now();
    const own = ownSaves > ownServed ? ownSaves : null;
    reading = (async () => {
      if (!(await readConfiguration(own))) return;
      const target = resolvedFor ?? targetNow();
      if (table && !catalogPrinter(table, target.printer, target.nozzle_flow)) await readTable();
    })().finally(() => { reading = null; });
    return reading;
  }
  // A menu opening reads the configuration at most once every menuGapMs.
  function menuOpened() {
    if (lastReadAt !== null && clock.now() - lastReadAt < menuGapMs) return;
    reloadConfiguration();
  }

  const tableRead = readTable();
  const me = usable(await api.get('/api/me'), '/api/me', meProblem);
  if (!me.ok) {
    tell(me.report, 'me');
    await tableRead;
    return { opened: false };
  }
  const { user, groups } = me.body;
  const { plate, group, selfReload = false, lost = null } = await storage.begin({ user: user.id, groups, choose });
  store.set({
    user, groups, group, plateId: plate.plate_id, step: plate.step,
    // the stored instances are not checked yet: the Layout step waits for their check (layout.js)
    layoutChecking: plate.instances.length > 0,
    plate: {
      parts: plate.parts.length, instances: plate.instances.length,
      filament: plate.settings.filament, filamentFull: plate.settings.filament, profile: plate.settings.profile,
      filamentId: plate.settings.config_filament_id ?? null, profileId: plate.settings.config_profile_id ?? null,
    },
  });

  // The stored plate follows the store from here on; a move between steps reads the configuration.
  store.subscribe((state, before) => {
    const patch = {};
    if (state.step !== before.step) patch.step = state.step;
    const now = state.plate;
    const was = before.plate;
    if (now.filament !== was.filament || now.profile !== was.profile || now.filamentId !== was.filamentId || now.profileId !== was.profileId) {
      patch.settings = {
        ...storage.plate().settings, filament: now.filament, profile: now.profile,
        config_filament_id: now.filamentId ?? null, config_profile_id: now.profileId ?? null,
      };
    }
    if (Object.keys(patch).length) storage.update(patch);
    if (state.step !== before.step) reloadConfiguration();
    // a configuration waiting, taken when the rule says this change takes it (stage 3)
    if (waitingBody && waiting.takesWaiting(state, before)) takeWaiting();
    // a new printer type and nozzle for the plate, after any read in flight
    if (!sameTarget(state.plate.sliceFor, before.plate.sliceFor) && (state.plate.sliceFor || before.plate.sliceFor)) {
      retargeting = retargeting.catch(() => {}).then(() => reading).then(retarget);
    }
  });
  // the plate's target and nozzle chosen, kept in step with the stored plate and the rule
  createPlateTarget({ store, storage });
  panel.onReloadConfiguration(reloadConfiguration);
  if (doc && typeof doc.addEventListener === 'function') {
    doc.addEventListener('visibilitychange', () => { if (doc.visibilityState === 'visible') reloadConfiguration(); });
    const onMenu = (event) => { if (event && event.target && MENUS.has(event.target.id)) menuOpened(); };
    doc.addEventListener('pointerdown', onMenu, true);
    doc.addEventListener('focusin', onMenu, true);
  }

  // A group the user no longer belongs to (groups.js): after the page opened again in the first
  // group, or found on opening that the group it was working in is gone, it says so.
  const notice = groupChoice ? (groupChoice.takeNotice() ?? await groupChoice.lostOnOpening(lost, group)) : null;
  if (notice) panel.notify({ kind: 'warn', what: notice.what, todo: notice.todo, key: 'group' });

  await reloadConfiguration();
  await tableRead;
  // the plate's own printer type and nozzle, known once the table is read, worked out before the
  // stored instances are taken up on that plate
  await retargeting;
  // workedOut() resolves once every change of the printer type and nozzle asked so far is worked
  // out (or could not be): the Preview step waits for it before it reads the plate (main.js), so a
  // plate is never sliced with the configuration of the printer type before
  async function workedOut() {
    let seen;
    do {
      seen = retargeting;
      await seen.catch(() => {});
      await reading;
    } while (seen !== retargeting);
  }
  return { opened: true, selfReload, workedOut, takeWaiting };
}
