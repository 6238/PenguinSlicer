// The page's entry point: it reads the page's version from its <meta>, which the front server
// fills in, joins the seams to the module that makes every request, the storage module, the
// worker, the panel, the Parts step, the Layout step, the Settings step and the Preview step's
// submitting, following and failures, marks the document as started, and
// opens the wizard (opening.js): who the user is, the tab's plate, the configuration and the table
// of settings, then the stored plate's changes (settings.js) and parts (parts.js), after which it marks the
// document as opened, or as failed with a page_failed report when the opening throws (endOpening). The running wizard is this module's export, so the browser tests reach it
// by importing this module, never through a global.
import { createApi } from './api.js';
import { browserEnvironment, randomId, softwareDrawing } from './environment.js';
import { createGeometryClient } from './geometry-client.js';
import { createHoldMeter } from './hold-meter.js';
import { createLayout, printerOf } from './layout.js';
import { catalogPrinter } from './configuration.js';
import { createLayerPreview } from './panel/layer-preview.js';
import { createLayoutStep } from './panel/layout-step.js';
import { createSendStep } from './panel/send-step.js';
import { createResult } from './result.js';
import { saveLink } from './seams/download.js';
import { startPreviewWorker, warmPreviewWorker } from './seams/preview-worker.js';
import { createLayoutView } from './panel/layout-view.js';
import { realFrames } from './seams/frames.js';
import { endOpening, openWizard } from './opening.js';
import { createPanel } from './panel/panel.js';
import { createPartsStep } from './panel/parts-step.js';
import { createPrinterIcon } from './panel/printer-icon.js';
import { createSeenEndings, watchSeen } from './seen-endings.js';
import { sendLead } from './last-ending.js';
import { createPrinterStatus, createPrintersList, pollSecondsOf } from './printer.js';
import { createConfigArea } from './config/area.js';
import { createSectionRegistry } from './config/sections.js';
import { createPrintersSection } from './config/printers/section.js';
import { registerStage3Sections } from './config/stage-3.js';
import { createPairing } from './pairing.js';
import { createConnectionChange } from './connection-change.js';
import { createPrintCard } from './panel/print-card.js';
import { createCamera } from './camera.js';
import { createPictureDecoder } from './picture-decoding.js';
import { createCameraView } from './panel/camera-view.js';
import { createPrinting } from './printing.js';
import { createSending } from './sending.js';
import { createPreviewStep } from './panel/preview-step.js';
import { createSlicing } from './slicing.js';
import { createSettingsStep } from './panel/settings-step.js';
import { createParts, sha256Hex } from './parts.js';
import { createSettings } from './settings.js';
import { createReports, watchUncaught } from './reports.js';
import { createScreenHelp } from './help/screen-help-overlay.js';
import { SCREEN_HELP_TEXTS } from './help/screen-help-texts.js';
import { createReloader } from './reloading.js';
import { retryFirstWaitOf, retryWaitS, setRetryFirstWaitS, windowOpensAt } from './retry.js';
import { realClock, steadyClock } from './seams/clock.js';
import { goTo, pageAddress, reloadPage, reloadWhenBroughtBack } from './seams/location.js';
import { createSignInTrip, quietMoments } from './signing-in.js';
import { createSignOut } from './signing-out.js';
import { createGroups } from './groups.js';
import { tabHome } from './home.js';
import { createGroupDetails } from './panel/group-details.js';
import { createSignOutLink, signInFailedMessage } from './panel/signing.js';
import { webLocks } from './seams/locks.js';
import { browserKeep, openIndexedDb, sessionTab } from './seams/browser-storage.js';
import { panelHome, createPanelSignIn, whoIsSignedInBy } from './panel-home.js';
import { panelHeaders } from './panel-headers.js';
import { createPanelGroup } from './panel-group.js';
import { joinPicks } from './panel-picks.js';
import { createUserGuard } from './panel-user-guard.js';
import { LOOP_STOPPED, RELOAD, TRY_AGAIN, badAnswer } from './sentences.js';
import { ceilingsOf, createLoopGuard } from './loop-guard.js';
import { message } from './panel/telling.js';
// The Onshape integration's browser half (onshape/src/, taken into the page by the wizard's build):
// the panel context, the page's lines, the exchange with Onshape's page and its sentences, and the
// trip by Connect with the small pieces of the panel's pages it shares.
import { readPanelContext } from '../../onshape/src/onshape-context.js';
import { createLines, everySecondsOf } from '../../onshape/src/onshape-lines.js';
import { createOnshapePanel } from '../../onshape/src/onshape-panel.js';
import { ARRIVING, CLICK_A_PART, NO_DOCUMENT, WAITING } from '../../onshape/src/onshape-sentences.js';
import { PICKS_AT_ONCE } from './page-constants.js';
import { WINDOW_FEATURES, WINDOW_NAME, createConnectTrip } from '../../onshape/src/open/connect-trip.js';
import { createWidthLine, faultText, openedFields, pageIdOf } from '../../onshape/src/open/open-page.js';
import { fetchTransport } from './seams/transport.js';
import { geometryWorker } from './seams/worker.js';
import { createStore } from './state.js';
import { createStorage } from './storage.js';

const meta = document.querySelector('meta[name="penguinslicer-version"]');
const version = meta ? meta.content : '';
// The first wait of retrying, from the page's tag when the front server wrote one (its setting
// PENGUIN_RETRY_FIRST_WAIT_S, for a joined run that waits on no real time).
const retryMeta = document.querySelector('meta[name="penguinslicer-retry-first-wait-s"]');
setRetryFirstWaitS(retryFirstWaitOf(retryMeta ? retryMeta.content : null));

reloadWhenBroughtBack(window);

const store = createStore();
const metaOf = (name) => {
  const tag = document.querySelector(`meta[name="${name}"]`);
  return tag ? tag.content : null;
};
// The page's home: in a browser tab (home.js), or inside Onshape's panel (phase 4) when the page
// opens with in=onshape (panel-home.js). It says how the trip to Onshape is made, whether there is
// a Sign out link, and how the current group is chosen.
const pageQuery = new URLSearchParams(location.search);
const inOnshape = pageQuery.get('in') === 'onshape';
// The site's bar is a browser tab's alone: Onshape's panel has Onshape around it.
document.getElementById('site-bar').hidden = inOnshape;
// The panel, once made below: the failed trip's message, or Connect, is drawn in it.
let panel = null;
// The module that makes every request, once made below; the panel's pieces made before it reach it
// through this.
let api = null;
const lazyApi = { get: (path, options) => api.get(path, options), post: (path, options) => api.post(path, options) };

// The loop guard (loop-guard.js) at the page's three primitives that send: the requests, the
// messages to Onshape's page and the page's lines. A trip is reported once for its kind, past the
// guard, and the panel shows in place of the step that PenguinSlicer stopped something that was
// repeating, with Reload.
let reportTrip = () => {};
const loopGuard = createLoopGuard({
  clock: steadyClock,
  ceilings: ceilingsOf(document.querySelector('meta[name="penguinslicer-loop-guard-times"]')?.content ?? null),
  onTrip: (trip) => {
    reportTrip(trip);
    if (panel) {
      panel.showInPlace(message({
        kind: 'error', what: LOOP_STOPPED.what, todo: LOOP_STOPPED.todo,
        actions: [{ label: RELOAD, primary: true, onClick: () => reloadPage() }],
      }));
    }
  },
});

// Inside Onshape's panel: the panel context read and checked from the page's address, the page id
// the front server wrote into the page (one of the page's own when none), the page's lines sent in
// batches, the loop guard on the user, the group that follows the document, and the trip by Connect.
let onshape = null;
let home;
let signIn;
if (inOnshape) {
  const context = readPanelContext({
    search: location.search, ancestorOrigins: location.ancestorOrigins ? Array.from(location.ancestorOrigins) : [],
    extraOrigin: metaOf('penguinslicer-onshape-extra-origin'),
  });
  const pageId = pageIdOf(metaOf('penguinslicer-page-id'), () => randomId());
  const allLines = createLines({ api: lazyApi, clock: steadyClock, pageId, everyS: everySecondsOf(metaOf('penguinslicer-panel-lines-s')), startedAt: 0 });
  // every line queued passes the loop guard, by its kind
  const lines = { ...allLines, add: (kind, fields) => { if (loopGuard.allow('line', kind)) allLines.add(kind, fields); } };
  const record = (kind, fields) => lines.add(kind, fields);
  const guard = createUserGuard({ keep: browserKeep, clock: realClock, panelUser: context.headers.user, record });
  const group = createPanelGroup({
    keep: browserKeep, clock: realClock, company: context.headers.company,
    expectedUser: () => guard.signedInAs() ?? context.headers.user, record,
  });
  let seenUser = null;
  const whoIsSignedIn = () => whoIsSignedInBy(lazyApi)();
  const connectTrip = createConnectTrip({
    open: (address) => window.open(address, WINDOW_NAME, WINDOW_FEATURES),
    listen: (handler) => window.addEventListener('message', (event) => handler({ data: event.data, origin: event.origin, source: event.source })),
    clock: realClock, whoIsSignedIn, record, pageId, origin: location.origin,
  });
  home = panelHome({ group, seenMe: () => seenUser });
  signIn = createPanelSignIn({
    connectTrip, guard, whoIsSignedIn, cameFromConnect: pageQuery.has('after'),
    show: ({ kind, what, todo, label, press }) => panel.showInPlace(message({ kind, what, todo, actions: [{ label, primary: true, onClick: press }] }), { centred: true }),
    clear: () => panel.clearInPlace(),
  });
  onshape = {
    context, pageId, lines, guard, group, record,
    extraHeaders: panelHeaders({ context, pageId, guard, group }),
    // each /api/me the page reads: the user it names, for the group's memory and the loop guard
    seen(me) {
      if (!me || !me.user || typeof me.user.id !== 'string') return;
      seenUser = me.user.id;
      guard.seen(me.user.id);
    },
  };
} else {
  home = tabHome({ go: (address) => goTo(address) });
  // A request answered front.not_signed_in sends the page on the sign-in trip, once a tab; refused
  // again after the trip, the page shows the failed trip's message in place of the step, and the
  // printer-status icon a grey dot and "…", since the page cannot ask.
  signIn = createSignInTrip({
    tab: sessionTab, clock: realClock, here: () => pageAddress(), trip: home.trip,
    whenQuiet: quietMoments(window, document),
    onFailed: (report, again) => {
      panel.showInPlace(signInFailedMessage(report, again));
      // not yet answered, the icon already shows the grey dot and "…"
      const status = store.get().printerStatus;
      if (status) store.set({ printerStatus: { ...status, printer: null, answeredAt: realClock.now() } });
    },
  });
}
// A request answered front.group_not_allowed makes the page take the first of the user's groups.
let groupChoice = null;
api = createApi({
  transport: fetchTransport, clock: realClock, version, currentGroup: () => store.get().group, signIn,
  groupRefused: { refused: (report) => groupChoice.refused(report) },
  extraHeaders: onshape ? onshape.extraHeaders : null,
  guard: loopGuard,
});
panel = createPanel(document.getElementById('wizard'), { api, clock: realClock, store });
const reports = createReports({
  // inside Onshape's panel the page id is the reports' `page`, so that they join the page's story
  api, clock: realClock, page: onshape ? onshape.pageId : randomId(), environment: browserEnvironment(),
  step: () => (store.get().advanced ? 'advanced' : store.get().step),
});
// Every error the page's code did not catch and every rejected promise nobody handled.
watchUncaught(window, reports);
reportTrip = (trip) => {
  reports.failure('loop_guard_tripped', {
    detail: `${trip.primitive} ${trip.kind}: ${trip.count} in ${trip.window_s} s; ${trip.stack}`,
  }).catch(() => {});
};
const reportDrawing = (summary) => { reports.drawing(summary).catch(() => {}); };
const storage = createStorage({
  openRecords: () => openIndexedDb(), locks: webLocks(), tab: sessionTab, clock: realClock, newId: () => randomId(),
  report: (what, fields) => reports.failure(what, fields),
});
const geometry = createGeometryClient(geometryWorker(), { report: (what, fields) => reports.failure(what, fields) });
// the layer preview's worker, its code fetched now, while this release's files are served
warmPreviewWorker();
// every heartbeat that measures a hold runs on the steady clock, which the wall clock's steps miss
const holdMeter = createHoldMeter(steadyClock);

const parts = createParts({ api, storage, geometry, store, panel, report: (what, fields) => reports.failure(what, fields) });
// The current group (phase 3): the group details for a user in several groups, changing the group,
// and a group the user no longer belongs to; and Sign out, where the home has it.
groupChoice = createGroups({
  api, store, storage, tab: sessionTab, reload: () => reloadPage(), clearWork: () => parts.newPlate(),
  offered: home.offersGroups, notify: (n) => panel.notify(n),
});
const groupDetails = createGroupDetails(document.getElementById('wizard'), {
  store, groups: groupChoice, confirm: (anchor, spec) => panel.tell.confirm(anchor, spec), notSaved: () => configArea.notSaved(),
});
const signOut = createSignOut({ api, storage, go: (address) => goTo(address), notify: (n) => panel.notify(n), signIn });
createSignOutLink(document.getElementById('wizard'), { signOut, present: home.signOut });
const partsStep = createPartsStep(document.querySelector('section.step[data-step="parts"]'), {
  parts, geometry, panel, window,
  onshape: onshape ? { prompt: CLICK_A_PART, arriving: ARRIVING, waiting: WAITING, noDocument: onshape.context.usable ? null : NO_DOCUMENT } : null,
});
const layout = createLayout({ geometry, storage, store, parts, panel });
const layoutStep = createLayoutStep(document.querySelector('section.step[data-step="layout"]'), {
  layout, parts, geometry, frames: realFrames, store, reportDrawing,
  createView: (container, options) => createLayoutView(container, {
    ...options, software: softwareDrawing(), clock: steadyClock, report: (what, fields) => reports.failure(what, fields),
  }),
});
const settings = createSettings({ store, storage });
// the Settings step asks the slice service's check of the profile's changes for the plate's printer
// type and nozzle (POST /api/profiles/check), and writes the page lines catalog_lost_shown and
// printer_type_none (several printers)
// (stage 3: advanced settings' Filament tab and Save as profile, unit 3W2's, save the configuration
// with the clock and the storage, and read it again as the user's own save)
const settingsStep = createSettingsStep({
  root: document.getElementById('wizard'), settings, store, window, api,
  report: (what, fields) => { reports.pageLine(what, fields).catch(() => {}); },
  clock: realClock, storage, reloadConfiguration: (options) => panel.reloadConfiguration(options),
});
// the plate's changes as a map, as the Settings step's check sends them
const changesMap = () => Object.fromEntries(settings.changes().map((c) => [c.name, c.value]));
// the changes may turn supports or a raft on or off: the Layout step's spacing and printable
// height follow, and nothing moves
settings.subscribe(() => layout.settingsChanged());

// The opening, then the stored plate's changes and parts taken up: advanced settings again when it
// was open, the parts' rows, and an upload again for each part whose upload had not been
// answered; then the stored layout, which joins the parts on the Layout step.
// Inside Onshape's panel each /api/me the opening reads is seen first by the panel's pieces.
const openingApi = onshape ? {
  ...api,
  get: async (path, options) => {
    const answer = await api.get(path, options);
    if (path === '/api/me' && answer.ok) onshape.seen(answer.body);
    return answer;
  },
} : api;
const opened = openWizard({ api: openingApi, store, panel, storage, choose: home.chooseGroup, groupChoice }).then(async (outcome) => {
  if (outcome.opened) {
    await settings.resume();
    await parts.resume();
    layout.resume();
  }
  return outcome;
});
// The Preview step: submitting and following a plate, and every slice failure; the plate is
// read as it stands once the page has opened, the parts still arriving have arrived (or been
// refused), its instances have followed the parts (a tab click from the Parts step goes past the
// Layout step) and the Layout step's work is done.
// Coming back: once opened on a stored plate, the page asks about its slice job and opens where the
// user will want to be, saying nothing after its own reload for a new version or its own sign-in trip.
// From phase 5 coming back tries the printer's row first: the user's own delivery job of the plate's
// slice job, through printing.js (made below, before coming back can run).
let printing = null;
const slicing = createSlicing({
  api, clock: realClock, storage, store, settings, layout, panel, newId: () => randomId(),
  report: (what, fields) => reports.failure(what, fields),
  // (and once the configuration is worked out for the plate's printer type and nozzle)
  ready: () => opened.then(() => parts.idle()).then(() => layout.catchUp()).then(() => layout.idle())
    .then(() => opened).then((outcome) => (outcome.workedOut ? outcome.workedOut() : null)),
  back: () => opened.then((outcome) => (outcome.opened ? { quiet: Boolean(outcome.selfReload) || signIn.cameBack() } : null)),
  printer: { find: (slice) => printing.find(slice), resume: (found, how) => printing.resume(found, how) },
});
// The result around the layer preview, and the Send step with Download as its one button.
// (stage 3, unit 3W5: Slice again takes the configuration waiting, through the opening's takeWaiting)
const takeWaiting = () => opened.then((outcome) => (outcome.opened && outcome.takeWaiting ? outcome.takeWaiting() : false));
const result = createResult({ api, slicing, store, panel, geometry, save: saveLink, takeWaiting });
const previewStep = createPreviewStep(document.querySelector('section.step[data-step="preview"]'), {
  slicing, store, clock: realClock, result, frames: realFrames, reportDrawing,
  createView: (container, options) => createLayerPreview(container, {
    ...options, frames: realFrames, clock: steadyClock, startWorker: startPreviewWorker, software: softwareDrawing(),
    printer: printerOf(store.get()) ?? undefined,
    report: (what, fields) => reports.failure(what, fields),
  }),
});
// The printer (phase 5): its status asked once the page has opened for the current group, and
// every PRINTER_POLL_S after; the printer-status icon and its details drawn from it.
// Pairing and unpairing in the printer details, and Send with the printer on the Send step.
// After Send: the user's own delivery job followed on the print card, Cancel sending and Stop
// following, the last-print note, and the returning page's delivery job.
const pollMeta = document.querySelector('meta[name="penguinslicer-printer-poll-s"]');
// on the Send step with a sliced plate, the status is asked for that plate (PR-13)
const plateSlice = () => {
  if (store.get().step !== 'send') return null;
  const m = slicing.model();
  return m.kind === 'done' ? m.slice : null;
};
const printerStatus = createPrinterStatus({
  api, clock: realClock, store, pollS: pollSecondsOf(pollMeta ? pollMeta.content : null), plateSlice,
});
// Several printers (stage 2): the printers list (GET /api/printers, kept in the store as `printers`),
// started where the printer's status is; and the configuration area behind the gear, which lists the
// registered sections, Printers first. Each is a module its unit fills (printer.js's
// createPrintersList, config/area.js, config/printers/section.js); until then none asks or draws
// anything.
const printersList = createPrintersList({
  api, clock: realClock, store, pollS: pollSecondsOf(pollMeta ? pollMeta.content : null), plateSlice,
});
const configSections = createSectionRegistry();
// the Printers section asks the list again after each of its writes
configSections.register(createPrintersSection({ api, store, clock: realClock, printersList }));
// Stage 3: under "Filaments" a section for each filament with its profiles' screens, Add a filament,
// then History (config/stage-3.js), each module its unit's to fill, all given the same modules
registerStage3Sections({
  registry: configSections,
  deps: {
    api, store, clock: realClock, storage, panel, printersList, doc: document, saveFile: saveLink,
    pageLine: (what, fields) => reports.pageLine(what, fields),
    reloadConfiguration: (options) => panel.reloadConfiguration(options),
  },
});
const configArea = createConfigArea({
  root: document.getElementById('wizard'), registry: configSections, store, api, clock: realClock, storage, panel,
});
// The help icon and the help overlay: the help text for the screen the user is on, its two lines
// through the reports on their own budget and family.
createScreenHelp({ doc: document, store, reports, texts: SCREEN_HELP_TEXTS, inOnshape });
// One camera picture of a printer when the user asks for it: a view of its own in the printer details
// and on the Send step.
const camera = createCamera({
  api, clock: realClock, decoder: createPictureDecoder({ clock: realClock }),
  notShown: (fields) => { reports.pageLine('camera_picture_not_shown', fields).catch(() => {}); },
});
const cameraView = (options = {}) => createCameraView({ takePicture: camera.takePicture, clock: realClock, ...options });
printing = createPrinting({
  api, clock: realClock, store, slicing, printerStatus, panel, takePicture: camera.takePicture,
});
const pairing = createPairing({ api, clock: realClock, store, panel, printerStatus });
const confirm = (anchor, spec) => panel.tell.confirm(anchor, spec);
// Changing the access code or the IP address in the printer details, kept in this tab's memory
// only; and the page's line when it first shows a case of a printer that cannot be connected to.
const connectionChange = createConnectionChange({ api, clock: realClock, store, printerStatus });
const caseShown = (name) => reports.caseShown(name);
// The last ending's badge and "seen" (the design of Mon 2026-12-07): kept in the browser's storage
// for the current group and the paired printer, read again at each answer of the printer's status
// so that an ending seen in another tab loses its badge here too.
const seen = createSeenEndings({
  storage, clock: realClock,
  line: (what, fields) => { reports.endingLine(what, fields).catch(() => {}); },
  where: () => {
    const status = store.get().printerStatus;
    const p = status && status.printer;
    return { group: store.get().group ?? null, printer: p ? (typeof p.id === 'string' ? p.id : p.name ?? null) : null };
  },
});
store.subscribe((state, before) => { if (before && state.printerStatus !== before.printerStatus) seen.refresh(); });
const printerIcon = createPrinterIcon(document.getElementById('wizard'), {
  store, clock: realClock, closeChangeDetails: () => panel.closeChangeDetails(), pairing, confirm, printing,
  connectionChange, caseShown, seen, cameraView,
  // "How to pair a printer" opens the configuration area on Add a printer connector
  openConfig: (section, screen) => configArea.open(section, screen),
});
opened.then((outcome) => { if (outcome.opened) { printerStatus.start(); printersList.start(); printing.start(); } });
// The page's line when the user picks a filament source other than the preselected one.
const sending = createSending({
  api, clock: realClock, store, slicing, printerStatus, printing,
  sourceChosen: (line) => reports.sourceChosen(line).catch(() => {}),
  // several printers: the user's last printer kept, the check of a change of printer type with the
  // plate's changes, the fit of the instances as laid out on the other printer type's plate, and
  // the page line printer_chosen
  storage, changes: changesMap,
  fitCheck: (type) => {
    const entry = catalogPrinter(store.get().settingsTable, type.printer, type.nozzle_flow);
    return entry ? layout.fitOn(entry) : Promise.resolve(null);
  },
  printerChosen: (line) => reports.pageLine('printer_chosen', line),
});
const sendStep = createSendStep(document.querySelector('section.step[data-step="send"]'), {
  slicing, result, store, root: document.getElementById('wizard'), sending,
  openPrinterDetails: () => printerIcon.open(), caseShown, camera: cameraView(),
  cardHasPicture: () => { const { outcome } = printing.model(); return Boolean(outcome && outcome.picture); },
  // (stage 3: the line "The configuration changed after these parts were sliced." with Slice again
  // comes from result.changed(), which takes the configuration waiting)
});
const printCard = createPrintCard(document.getElementById('wizard'), { printing, store, confirm });
// An ending is seen when the user acts while its sentence is on the screen: the open printer
// details, the Send step, or the last-print note of the user's own print.
watchSeen({
  seen, store, target: document, visible: () => document.visibilityState === 'visible',
  onScreen: () => printerIcon.endingShown()
    ?? (store.get().step === 'send' ? sendStep.endingShown() : null)
    ?? (printing.model().noteShown ? ownEndingShown() : null),
});
function ownEndingShown() {
  const status = store.get().printerStatus;
  if (!status || !status.printer) return null;
  const lead = sendLead(status.printer, { now: realClock.now(), answeredAt: status.answeredAt, unpairedAt: status.unpairedAt ?? null, cardTells: (delivery) => printing.cardTells(delivery) });
  return lead && lead.sentence === null ? lead.shown : null;
}
// a change to the plate makes a sliced plate unsliced, until it is the sliced plate again; a
// sliced file is offered only beside the plate it was made of, worked out at each use
// (slicing.js, model)
for (const source of [layout, settings, parts, store]) source.subscribe(() => slicing.plateChanged());

// Reloading for a new version: at a move between steps, or after RELOAD_IDLE_S without input, once
// no request is pending; the reload is noted as the page's own first.
const reloader = createReloader({
  api, clock: realClock, store, version,
  onInput: (listener) => {
    for (const type of ['pointermove', 'pointerdown', 'keydown', 'wheel', 'scroll']) {
      window.addEventListener(type, listener, { capture: true, passive: true });
    }
  },
  beforeReload: () => storage.markSelfReload(),
  reload: () => reloadPage(),
});

// Inside Onshape's panel (phase 4): the exchange with Onshape's page and the picks. applicationInit
// at once; the selection asked for while the Parts step is shown, once the page has opened; each
// pick's row shown the moment it is heard, the part added as any part when it comes, a refusal
// shown as a notification; the page's lines sent when it is hidden or left.
let onshapePanel = null;
if (onshape) {
  const { context, lines, record } = onshape;
  onshapePanel = createOnshapePanel({
    context, api, clock: realClock, lines, hash: sha256Hex, badAnswer,
    // every message to Onshape's page passes the loop guard, by its name
    post: (data, targetOrigin) => {
      if (loopGuard.allow('message', String(data?.messageName))) window.parent.postMessage(data, targetOrigin);
    },
    listen: (handler) => window.addEventListener('message', (event) => handler({ data: event.data, origin: event.origin, fromParent: event.source === window.parent })),
    // a click that says what an earlier one said raises its part, and nothing is sent
    repeat: (click) => parts.repeatClick(click),
    // a selection request that ended with no click is asked again on the one retry policy's waits
    retry: { waitS: (index) => retryWaitS(index, Math.random), opensAt: windowOpensAt },
    atOnce: PICKS_AT_ONCE,
  });
  joinPicks({ onshapePanel, parts, panel, tryAgainLabel: TRY_AGAIN });
  onshapePanel.start();
  // The sign-in checked at opening: Onshape's page is asked for a click only once the opening's
  // GET /api/me has answered 200 (the front server renews the tokens then when their hour is near
  // its end); refused, Connect is shown in place of the step and nothing is asked.
  opened.then((outcome) => {
    if (!outcome.opened) return;
    const follow = (step) => { if (step === 'parts') onshapePanel.enterParts(); else onshapePanel.leaveParts(); };
    follow(store.get().step);
    store.subscribe((state, before) => { if (state.step !== before.step) follow(state.step); });
  });
  // the page opened: what it was given, as the browser shows it
  openedFields({ win: window, doc: document, context, home: 'wizard' })
    .then((fields) => record('opened', fields))
    .catch((error) => record('script_fault', { where: 'browser_half', detail: faultText(error) }));
  // a fault the page's code did not catch is a line too, beside its report about itself
  window.addEventListener('error', (event) => record('script_fault', { where: 'browser_half', detail: faultText(event.error ?? { name: 'Error', message: event.message }) }));
  window.addEventListener('unhandledrejection', (event) => record('script_fault', { where: 'browser_half', detail: faultText(event.reason) }));
  // the page's width, when it changes, at most once in 5 seconds
  const widthLine = createWidthLine({ clock: realClock, readWidth: () => document.documentElement.clientWidth, record });
  window.addEventListener('resize', () => widthLine.resized());
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') lines.flush(); });
  window.addEventListener('pagehide', () => { onshapePanel.pageLeft(); lines.flush(); });
}

const opening = endOpening(opened, {
  report: (what, fields) => reports.failure(what, fields),
  mark: (how) => { document.documentElement.dataset.opened = how; },
});

export const wizard = { version, home, signIn, onshape, onshapePanel, groupChoice, groupDetails, signOut, store, api, panel, storage, reports, geometry, holdMeter, parts, partsStep, layout, layoutStep, settings, settingsStep, slicing, result, previewStep, sendStep, printerStatus, printersList, configSections, configArea, pairing, printerIcon, sending, printing, printCard, opening, reloader };

document.documentElement.dataset.version = version;
document.documentElement.dataset.started = 'true';
