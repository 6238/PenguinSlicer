// Opening a plate for one call: the page's own objects, made with its own createX functions as
// src/main.js makes them, on seams that hold this call's person and this call's plate and nothing
// else. Nothing made here outlives the call.
//
// What a tool is given as `call.wizard`:
//   api, store           the page's requests and its one state
//   storage, parts, layout, settings, slicing, result, sending
//                        the page's objects for the plate; null for a call without one
//   plateTarget          {of(), choose({target, nozzle, preselected, group})}: the printer or printer
//                        type the plate is for. choose() writes them as the Settings step does and
//                        resolves once the configuration is worked out for them; null without a plate
//   printing, printersList, printerStatus, camera
//                        camera.takePicture(printerId) gives, as `url`, {format, data}: the printer's
//                        own picture, which a tool hands on in `pictures` as it is (calls.js)
//   configuration        {saving, reload(options), takeWaiting()}: createConfigSaving's reading and
//                        saving, and the configuration in use read again, {ownSave: true} after a save
//   numbers              {of(id), id(number)}: an instance's number, which a plate keeps for good,
//                        and the layout's own id of it, which holds for this call only
//   geometry             the page's geometry client; null without a plate
//   files                the design files added, [{sha256, parts, asks_for}], kept with the plate; a
//                        tool changes the list in place
//   notices              what the page would have told the user meanwhile, [{kind, what, todo, key}]:
//                        what parts, layout and slicing refuse comes this way, in order
//   settled()            resolves once the parts have arrived, the instances follow them and are
//                        checked, and the configuration is worked out
//   comeBack()           asks for the plate's slice job and the user's print, and resolves when they are
//                        known. Until it is asked, or the store's `step` moves to 'preview', slicing
//                        knows nothing, so that a look at a plate never submits a slice again
import { createHash, randomUUID } from 'node:crypto';
import { isDeepStrictEqual } from 'node:util';

import { createApi } from '../src/api.js';
import { createCamera } from '../src/camera.js';
import { catalogPrinter } from '../src/configuration.js';
import { createConfigSaving } from '../src/config/saving.js';
import { createGeometryClient } from '../src/geometry-client.js';
import { createLayout } from '../src/layout.js';
import { createLoopGuard } from '../src/loop-guard.js';
import { openWizard } from '../src/opening.js';
import { createParts } from '../src/parts.js';
import { bytesOf } from '../src/picture-decoding.js';
import { createPrinterStatus, createPrintersList } from '../src/printer.js';
import { createPrinting } from '../src/printing.js';
import { createResult } from '../src/result.js';
import { createSending } from '../src/sending.js';
import { createSettings } from '../src/settings.js';
import { createSlicing } from '../src/slicing.js';
import { createStore } from '../src/state.js';
import { createStorage } from '../src/storage.js';
import { ToolRefusal } from './refusal.js';
import { callStorage } from './seams/storage.js';

const TABLE_PATH = '/api/settings-table?format=2';
const ME_PATH = '/api/me';
// What a plate cannot be worked with lacking.
const NEEDED = [ME_PATH, TABLE_PATH, '/api/configuration?shape=new', '/api/catalog/entries'];
// A call is shorter than any interval at which an open page asks again.
const NEVER_AGAIN_S = 3600;

function freeze(value) {
  if (value !== null && typeof value === 'object' && !Object.isFrozen(value)) {
    Object.freeze(value);
    Object.values(value).forEach(freeze);
  }
  return value;
}

// createTables(): the table of settings as last read, shared by every call whose answer held the same
// bytes, and never by person. It is asked for at each call, since a new slice service brings a new one.
export function createTables() {
  let held = { hash: null, table: null };
  return function tableOf(bytes) {
    const hash = createHash('sha256').update(new Uint8Array(bytes)).digest('hex');
    if (held.hash !== hash) held = { hash, table: freeze(JSON.parse(new TextDecoder().decode(bytes))) };
    return held.table;
  };
}

// The layout's ids of this call and the plate's numbers for the same instances. An instance new to
// the plate gets the next number the first time it is asked for or the plate is written.
function createNumbers(layout, { given, next }) {
  const ids = layout.model().instances.map((i) => i.id);
  const numbers = new Map();
  let following = next;
  // (an instance this release cannot read was left out by the page: which, nobody can say, so all
  // are new)
  if (ids.length === given.length) ids.forEach((id, n) => numbers.set(id, given[n]));
  const of = (id) => {
    if (!numbers.has(id)) { numbers.set(id, following); following += 1; }
    return numbers.get(id);
  };
  return {
    of,
    id(number) {
      const found = layout.model().instances.find((i) => of(i.id) === number);
      return found ? found.id : null;
    },
    document: () => ({ given: layout.model().instances.map((i) => of(i.id)), next: following }),
  };
}

// The plate's document as it is compared and kept: where a page's user stood in the panel means
// nothing here.
const plain = (stored) => JSON.parse(JSON.stringify({ ...stored, step: 'layout', advanced: false }));
const sameBut = (a, b) => isDeepStrictEqual({ ...a, stored: { ...a.stored, last_used_ms: 0 } }, { ...b, stored: { ...b.stored, last_used_ms: 0 } });

// openCall({user, document, plate, transport, askPart, port, clock, offsetMin, tableOf, log, random}):
//   user       {id, …} of the call
//   document   the plate's document, {stored, numbers, files}, or null
//   plate      whether the call works with a plate: an empty one is begun when `document` is null
//   transport  seams/transport.js's
//   askPart    resolves to {status, body} for a part of the plate
//   port       a thread of the geometry pool, in the worker seam's form
//   tableOf    createTables()
// Resolves to {wizard, changed()}: changed() resolves to {document, newParts} when the plate differs in
// more than its time last used, else to null. Throws ToolRefusal when a request it cannot do without
// was refused.
export async function openCall({ user, document = null, plate = false, transport, askPart, port, clock, offsetMin, tableOf, log = () => {}, random = Math.random }) {
  const notices = [];
  const report = (what, { detail = '' } = {}) => log({ event: 'claude_engine', what: 'page_report', report: what, detail });
  let reload = () => Promise.resolve();
  const store = createStore();
  const panel = {
    notify: (notice) => { notices.push(notice); },
    dropNotice: (key) => { for (let i = notices.length - 1; i >= 0; i -= 1) if (notices[i].key === key) notices.splice(i, 1); },
    goTo: (step) => store.set({ step }),
    onReloadConfiguration: (listener) => { reload = listener; },
  };

  const refusals = new Map();
  const asked = createApi({
    transport, clock, version: '', currentGroup: () => store.get().group, random,
    guard: createLoopGuard({ clock, onTrip: (trip) => log({ event: 'loop_guard_tripped', ...trip }) }),
  });
  async function get(path, options) {
    if (path !== TABLE_PATH) return noted(path, await asked.get(path, options));
    const answer = await asked.get(path, { ...options, expect: 'bytes' });
    return noted(path, answer.ok ? { ...answer, header: answer.header, body: tableOf(answer.body) } : answer);
  }
  function noted(path, answer) {
    if (answer.report) refusals.set(path, answer.report);
    return answer;
  }
  const api = { ...asked, get, post: async (path, options) => noted(path, await asked.post(path, options)) };

  const seams = callStorage({ user: user.id, plate: document?.stored ?? null, askPart });
  const kept = createStorage({ openRecords: seams.openRecords, locks: seams.locks, tab: seams.tab, clock, newId: () => randomUUID(), report });
  // the Layout step is the one on which the instances follow the parts
  const storage = {
    ...kept,
    async begin(who) {
      const begun = await kept.begin(who);
      await kept.update({ step: 'layout', advanced: false });
      return { ...begun, plate: kept.plate() };
    },
  };
  const geometry = createGeometryClient(port, { report });
  const parts = createParts({ api, storage, geometry, store, panel, report });
  const printersList = createPrintersList({ api, clock, store, pollS: NEVER_AGAIN_S });
  const layout = createLayout({ geometry, storage, store, parts, panel });
  const settings = createSettings({ store, storage });
  settings.subscribe(() => layout.settingsChanged());

  const outcome = await openWizard({ api, store, panel, storage, printersList, clock, random, version: '', doc: null });
  const missing = NEEDED.find((path) => refusals.has(path)) ?? null;
  const usable = store.get().configuration && store.get().settingsTable;
  if (!outcome.opened || (plate && !usable)) {
    if (missing) throw new ToolRefusal(refusals.get(missing));
    throw new Error(`the plate could not be opened: ${notices.map((n) => n.what).join(' ')}`);
  }
  if (document && store.get().plateId !== document.stored.plate_id) throw new Error('the stored plate is of a form this release does not read');
  await settings.resume();
  await parts.resume();
  if (seams.fault()) throw new ToolRefusal(seams.fault());
  layout.resume();
  const numbers = createNumbers(layout, document?.numbers ?? { given: [], next: 1 });
  const files = structuredClone(document?.files ?? []);

  async function settled() {
    await parts.idle();
    await outcome.workedOut();
    await layout.catchUp();
    await layout.idle();
    await outcome.workedOut();
    await layout.idle();
  }

  // Coming back to the plate's slice job and the user's print waits until it is asked for.
  let begin;
  const begun = new Promise((resolve) => { begin = resolve; });
  store.subscribe((state, before) => { if (state.step === 'preview' && before.step !== 'preview') comeBack(); });
  let printing = null;
  const slicing = createSlicing({
    api, clock, storage, store, settings, layout, panel, newId: () => randomUUID(), report, random,
    ready: settled, back: () => begun, offsetMin,
    printer: { find: (slice) => printing.find(slice), resume: (found, how) => printing.resume(found, how) },
  });
  for (const source of [layout, settings, parts, store]) source.subscribe(() => slicing.plateChanged());
  const printerStatus = createPrinterStatus({ api, clock, store, pollS: NEVER_AGAIN_S });
  const camera = createCamera({
    api, clock, decoder: { showable: async ({ format, data }) => ({ url: { format, data: bytesOf(data) } }) },
    configurationFor: (id) => store.get().printers?.printers.find((p) => p.id === id)?.configuration,
  });
  printing = createPrinting({ api, clock, store, slicing, printerStatus, panel, offsetMin, random, takePicture: camera.takePicture });
  let coming = null;
  function comeBack() {
    coming = coming ?? (async () => {
      printerStatus.start();
      begin(plate ? { quiet: true } : null);
      await printing.start();
    })();
    return coming;
  }

  const sending = createSending({
    api, clock, store, slicing, printerStatus, printing, offsetMin,
    changes: () => Object.fromEntries(settings.changes().map((c) => [c.name, c.value])),
    withPartChanges: () => settings.withPartChanges(),
    fitCheck: (type) => {
      const entry = catalogPrinter(store.get().settingsTable, type.printer, type.nozzle_flow);
      return entry ? layout.fitOn(entry) : Promise.resolve(null);
    },
  });
  const result = createResult({ api, slicing, store, panel, geometry, save: () => {}, takeWaiting: outcome.takeWaiting });
  const plateTarget = {
    of: () => store.get().plate.target ?? null,
    async choose({ target, nozzle, preselected = false, group }) {
      store.set({ ...(group ? { group } : {}), plate: { target, nozzle, nozzlePreselected: preselected, targetGone: null } });
      await settled();
    },
  };

  const wizard = {
    api, store, printing, printersList, printerStatus, camera, notices, comeBack,
    configuration: {
      saving: createConfigSaving({ api, clock, offsetMin }),
      reload: (options) => reload(options), takeWaiting: outcome.takeWaiting,
    },
    ...Object.fromEntries(Object.entries({ storage, parts, layout, settings, plateTarget, slicing, result, sending, numbers, files, settled, geometry })
      .map(([name, object]) => [name, plate ? object : null])),
  };

  const first = document && { stored: plain(document.stored), numbers: document.numbers, files: document.files ?? [] };
  return {
    wizard,
    async changed() {
      if (!plate) return null;
      await settled();
      await storage.written();
      if (seams.fault()) throw new ToolRefusal(seams.fault());
      const id = storage.plate().plate_id;
      const now = { stored: plain(seams.stored(id)), numbers: numbers.document(), files: JSON.parse(JSON.stringify(files)) };
      if (first && sameBut(first, now)) return null;
      return { document: now, newParts: seams.newParts(id) };
    },
  };
}
