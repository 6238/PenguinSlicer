// The page opening (src/opening.js; wizard/README-details.md, "The configuration in use", "The
// configuration and the table of settings" and "What the browser keeps"): GET /api/me, then the
// tab's plate from the browser's storage, then GET /api/configuration?shape=new for the current
// group and the catalog entries for it, with GET /api/settings-table?format=2 asked beside them;
// the header's name; the reload glyph; every failure the page meets on the way, each an error
// report shown as a notification. The pages here run on the fake front server, the fake clock and
// the fakes of the browser's storage and locks. The configuration's later reads (step moves,
// visibility, the menus, older answers) are tests/config-read.test.js's.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { DEFAULT_TARGET, catalogPrinter, entriesRequest, resolveConfiguration, tableView } from '../src/configuration.js';
import { endOpening, openWizard } from '../src/opening.js';
import { createReports } from '../src/reports.js';
import { createStore } from '../src/state.js';
import { createStorage } from '../src/storage.js';
import * as sentences from '../src/sentences.js';
import { FakeClock, settle } from './fakes/clock.js';
import {
  FakeFrontServer, builtInDefaultAnswer, catalogEntriesFor, choosingExample, errorReport, example, settingsTable2, steps,
} from './fakes/front_server.js';
import * as choosing from './fakes/choosing-page.js';
import { FakeLocks, FakeRecords, FakeTab } from './fakes/storage.js';

const ME = choosingExample('wizard-front/me.json');
const NEW = example('wizard-front/configuration-new.json');
const FIRST_GROUP = ME.configurations[0].id;
const GROUP_NAME = ME.configurations[0].name;
const TABLE_2 = settingsTable2();

// A shape=new answer: the built-in default with no differences, edited by `edit` and given
// `revision`, so that a read of it is a change.
function newAnswer(edit = () => {}, revision = null) {
  const body = builtInDefaultAnswer(GROUP_NAME);
  edit(body.configuration);
  return steps.answer(200, { ...body, revision });
}
// The configuration the page holds for an answer: worked out for the printer type and nozzle from
// the fake's catalog entries for it.
const resolved = (body) => resolveConfiguration(body, catalogEntriesFor(entriesRequest(body.configuration, DEFAULT_TARGET)), DEFAULT_TARGET);

// One browser: a storage, its locks, a clock and a front server shared by its pages.
function browser() {
  let n = 0;
  return { records: new FakeRecords(), locks: new FakeLocks(), clock: new FakeClock(), server: new FakeFrontServer(), newId: () => `plate-${(n += 1)}` };
}

// A stand-in for the panel: what the opening asks of it (notify, onReloadConfiguration).
function fakePanel() {
  return {
    notices: [],
    reload: null,
    notify(notice) { this.notices.push(notice); },
    onReloadConfiguration(listener) { this.reload = listener; },
  };
}

// One page of that browser, in the tab `name` (a refresh reuses the tab), opened.
async function openPage(b, name, { tab = new FakeTab() } = {}) {
  const store = createStore();
  const api = createApi({ transport: b.server.transport, clock: b.clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const reports = createReports({ api, clock: b.clock, page: `page-${name}`, step: () => store.get().step, environment: { browser: 'Chrome', browser_version: '131.0', software_3d: () => true } });
  const storage = createStorage({
    openRecords: () => b.records.open(), locks: b.locks.forTab(name), tab, clock: b.clock, newId: b.newId,
    report: (what, fields) => reports.failure(what, fields),
  });
  const panel = fakePanel();
  const opening = openWizard({ api, store, panel, storage, clock: b.clock });
  return { name, tab, store, api, storage, panel, opening, opened: await opening };
}

const apiRequests = (server) => server.requests.filter((r) => r.path.startsWith('/api/') && !r.path.startsWith('/api/reports/')).map((r) => `${r.method} ${r.path}`);

test('the page asks who the user is and the table of settings at once, then the configuration for the first of the user\'s groups', async () => {
  const b = browser();
  b.server.script('GET', '/api/me', steps.hold());
  const store = createStore();
  const api = createApi({ transport: b.server.transport, clock: b.clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const storage = createStorage({ openRecords: () => b.records.open(), locks: b.locks.forTab('A'), tab: new FakeTab(), clock: b.clock, newId: b.newId, report: () => {} });
  const opening = openWizard({ api, store, panel: fakePanel(), storage, clock: b.clock });
  await settle();
  assert.deepEqual(apiRequests(b.server), ['GET /api/settings-table?format=2', 'GET /api/me']);
  b.server.requests[1].held.release();
  assert.equal((await opening).opened, true);
  assert.deepEqual(apiRequests(b.server), ['GET /api/settings-table?format=2', 'GET /api/me', 'GET /api/configurations', 'GET /api/configuration?shape=new', 'POST /api/catalog/entries']);
  const [table, me, , configuration, entries] = b.server.requests;
  assert.equal(me.headers['x-penguinslicer-group'], undefined);
  assert.equal(table.headers['x-penguinslicer-group'], undefined);
  assert.equal(configuration.headers['x-penguinslicer-group'], FIRST_GROUP);
  assert.deepEqual(JSON.parse(entries.body), { printers: [DEFAULT_TARGET], filaments: ['Generic PETG', 'Generic PLA'] });
});

test('the opened page holds the user, the current group, the configuration worked out for the printer type and nozzle, its name and the plate from the table', async () => {
  const b = browser();
  const a = await openPage(b, 'A');
  const state = a.store.get();
  const body = builtInDefaultAnswer(GROUP_NAME);
  const entries = catalogEntriesFor(entriesRequest(body.configuration, DEFAULT_TARGET));
  assert.deepEqual(state.user, ME.user);
  assert.deepEqual(state.groups, ME.groups);
  assert.equal(state.group, FIRST_GROUP);
  assert.equal(state.configName, GROUP_NAME, 'always the Onshape group\'s name, never "PenguinSlicer default"');
  assert.deepEqual(state.configuration, resolved(body));
  assert.deepEqual(state.settingsTable, tableView(TABLE_2, entries));
  assert.deepEqual(state.printer, catalogPrinter(TABLE_2, DEFAULT_TARGET.printer, DEFAULT_TARGET.nozzle_flow));
  assert.equal(state.printer.printable_height, 340);
  assert.equal(state.plateId, a.storage.plate().plate_id);
  assert.equal(state.step, 'parts');
  assert.deepEqual(a.panel.notices, []);
});

test('a new plate starts on the built-in default\'s PETG and Structural, though G-Flex PETG is first by name, shown in the plate summary and written to the stored plate with their ids', async () => {
  const b = browser();
  const a = await openPage(b, 'A');
  assert.equal(a.store.get().configuration.filaments[0].name, 'G-Flex PETG');
  assert.equal(a.store.get().plate.filament, 'PETG');
  assert.equal(a.store.get().plate.filamentFull, 'PETG');
  assert.equal(a.store.get().plate.profile, 'Structural');
  await a.storage.written();
  assert.deepEqual(b.records.value(`plates/${a.store.get().plateId}`).settings,
    { filament: 'PETG', profile: 'Structural', config_filament_id: 'dpetg', config_profile_id: 'dpetgstruct', changes: {} });
});

test('the header names the Onshape group\'s configuration by the name the front server gives', async () => {
  const b = browser();
  b.server.script('GET', '/api/configuration', steps.answer(200, NEW));
  const a = await openPage(b, 'A');
  assert.equal(a.store.get().configName, '6238 (Popcorn Penguins)');
  assert.equal(a.store.get().plate.filament, 'Black PETG');
  assert.equal(a.store.get().plate.profile, 'Structural');
});

test('a refreshed tab reopens its plate on its stored step, with its filament and profile', async () => {
  const b = browser();
  const a = await openPage(b, 'A');
  a.store.set({ step: 'layout', plate: { filament: 'PLA', filamentFull: 'PLA', profile: 'Standard', filamentId: 'dpla', profileId: 'dplastd' } });
  await a.storage.written();
  b.locks.closeTab('A');
  const again = await openPage(b, 'A', { tab: a.tab });
  assert.equal(again.store.get().plateId, a.store.get().plateId);
  assert.equal(again.store.get().step, 'layout');
  assert.equal(again.store.get().plate.filament, 'PLA');
  assert.deepEqual(again.panel.notices, []);
});

test('two tabs open at once have two plates; a closed tab\'s plate is taken up by the next tab', async () => {
  const b = browser();
  const a = await openPage(b, 'A');
  const c = await openPage(b, 'B');
  assert.notEqual(a.store.get().plateId, c.store.get().plateId);
  b.locks.closeTab('A');
  const d = await openPage(b, 'D');
  assert.equal(d.store.get().plateId, a.store.get().plateId);
});

test('a stored filament gone from the configuration since the plate was used is replaced on opening, and a notification says which', async () => {
  const b = browser();
  b.server.script('GET', '/api/configuration', steps.answer(200, NEW));
  const a = await openPage(b, 'A');
  a.store.set({ plate: { filament: 'Orange PETG', filamentFull: 'Orange PETG', profile: 'Structural', filamentId: 'k3v9q2ma', profileId: 'r8t2w5nc' } });
  await a.storage.written();
  b.locks.closeTab('A');
  const again = await openPage(b, 'A', { tab: a.tab });          // the built-in default now: no Orange PETG
  assert.equal(again.store.get().plate.filament, 'PETG');
  assert.equal(again.store.get().plate.profile, 'Structural');
  assert.deepEqual(again.panel.notices.map(({ kind, what, todo }) => ({ kind, what, todo })), [
    { kind: 'warn', what: 'Orange PETG is no longer in the configuration.', todo: 'The parts now use PETG · Structural.' },
  ]);
});

// ---- the reload glyph

test('the reload glyph reads the configuration again; with the choice still there nothing is said', async () => {
  const b = browser();
  const a = await openPage(b, 'A');
  b.server.script('GET', '/api/configuration', steps.answer(200, { ...builtInDefaultAnswer('6238 (Popcorn Penguins), renamed'), revision: 'r-2' }));
  await a.panel.reload();
  assert.equal(a.store.get().configName, '6238 (Popcorn Penguins), renamed');
  assert.equal(b.server.made('GET', '/api/configuration').length, 2);
  assert.equal(b.server.made('GET', '/api/configuration')[1].headers['x-penguinslicer-group'], FIRST_GROUP);
  assert.equal(b.server.made('POST', '/api/catalog/entries').length, 2, 'a new revision: the entries read again');
  assert.deepEqual(a.panel.notices, []);
});

test('the reload glyph with the chosen filament gone picks the first filament and its first profile, and says which', async () => {
  const b = browser();
  b.server.script('GET', '/api/configuration', steps.answer(200, NEW));
  const a = await openPage(b, 'A');
  a.store.set({ plate: { filament: 'Orange PETG', filamentFull: 'Orange PETG', profile: 'Structural', filamentId: 'k3v9q2ma', profileId: 'r8t2w5nc' } });
  await a.panel.reload();                                       // the built-in default: no Orange PETG
  assert.equal(a.store.get().plate.filament, 'PETG');
  assert.equal(a.store.get().plate.profile, 'Structural');
  assert.deepEqual(a.panel.notices.map((n) => [n.kind, n.what, n.todo]),
    [['warn', 'Orange PETG is no longer in the configuration.', 'The parts now use PETG · Structural.']]);
  await a.storage.written();
  const settings = b.records.value(`plates/${a.store.get().plateId}`).settings;
  assert.deepEqual([settings.filament, settings.config_filament_id, settings.config_profile_id], ['PETG', 'dpetg', 'dpetgstruct']);
});

test('the reload glyph with the chosen profile gone from its filament picks the filament\'s first profile, and says which', async () => {
  const b = browser();
  const a = await openPage(b, 'A');
  a.store.set({ plate: { filament: 'PETG', filamentFull: 'PETG', profile: 'Draft', filamentId: 'dpetg', profileId: 'dpetgdraft' } });
  b.server.script('GET', '/api/configuration', newAnswer((c) => {
    const petg = c.filaments.find((f) => f.id === 'dpetg');
    petg.profiles = petg.profiles.filter((p) => p.id !== 'dpetgdraft');
  }, 'r-3'));
  await a.panel.reload();
  assert.equal(a.store.get().plate.profile, 'Structural');
  assert.deepEqual(a.panel.notices.map((n) => [n.kind, n.what, n.todo]),
    [['warn', 'Draft is no longer offered for PETG.', 'The parts now use PETG · Structural.']]);
});

test('a filament and profile renamed since are found by their ids: the plate keeps them, and nothing is said', async () => {
  const b = browser();
  const a = await openPage(b, 'A');
  a.store.set({ plate: { filament: 'PETG', filamentFull: 'PETG', profile: 'Draft', filamentId: 'dpetg', profileId: 'dpetgdraft' } });
  b.server.script('GET', '/api/configuration', newAnswer((c) => {
    const petg = c.filaments.find((f) => f.id === 'dpetg');
    petg.name = 'Black PETG';
    petg.profiles.find((p) => p.id === 'dpetgdraft').name = 'Quick';
  }, 'r-4'));
  await a.panel.reload();
  assert.deepEqual([a.store.get().plate.filament, a.store.get().plate.profile], ['Black PETG', 'Quick']);
  assert.deepEqual(a.panel.notices, []);
  await a.storage.written();
  const settings = b.records.value(`plates/${a.store.get().plateId}`).settings;
  assert.deepEqual([settings.filament, settings.profile, settings.config_profile_id], ['Black PETG', 'Quick', 'dpetgdraft']);
});

test('a table of settings that lacks the printer type and nozzle is asked for again after the configuration\'s read; one that holds it is not', async () => {
  const b = browser();
  const lacking = structuredClone(TABLE_2);
  lacking.catalog.printers = lacking.catalog.printers.filter((p) => !(p.name === DEFAULT_TARGET.printer && p.nozzle_flow === DEFAULT_TARGET.nozzle_flow));
  b.server.script('GET', '/api/settings-table', steps.answer(200, lacking));
  const a = await openPage(b, 'A');
  assert.equal(b.server.made('GET', '/api/settings-table').length, 2);
  assert.equal(a.store.get().printer.printable_height, 340);
  await a.panel.reload();
  assert.equal(b.server.made('GET', '/api/settings-table').length, 2);
});

test('the reload glyph pressed again while the configuration is being read asks once', async () => {
  const b = browser();
  const a = await openPage(b, 'A');
  b.server.script('GET', '/api/configuration', steps.hold());
  const first = a.panel.reload();
  const second = a.panel.reload();
  await settle();
  assert.equal(b.server.made('GET', '/api/configuration').length, 2);
  b.server.made('GET', '/api/configuration')[1].held.release();
  await Promise.all([first, second]);
  assert.equal(b.server.made('GET', '/api/configuration').length, 2);
});

test('a reload whose answer is refused shows the report\'s sentences and keeps the configuration the page has', async () => {
  const b = browser();
  const a = await openPage(b, 'A');
  b.server.script('GET', '/api/configuration', steps.report(errorReport('front.group_not_allowed')));
  await a.panel.reload();
  assert.equal(a.store.get().configName, GROUP_NAME);
  assert.deepEqual(a.panel.notices.map((n) => [n.kind, n.what, n.todo]), [['error',
    "The fake front server's sentence of what happened for front.group_not_allowed.",
    "The fake front server's sentence of what to do for front.group_not_allowed."]]);
});

// ---- retrying and failing on the way in

test('a quiet failure of /api/me is retried and the page opens once it is answered', async () => {
  const b = browser();
  b.server.script('GET', '/api/me', steps.report(errorReport('front.unexpected')), steps.drop());
  const store = createStore();
  const api = createApi({ transport: b.server.transport, clock: b.clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const storage = createStorage({ openRecords: () => b.records.open(), locks: b.locks.forTab('A'), tab: new FakeTab(), clock: b.clock, newId: b.newId, report: () => {} });
  const opening = openWizard({ api, store, panel: fakePanel(), storage, clock: b.clock });
  await b.clock.advance(1000);
  await b.clock.advance(2000);
  assert.equal((await opening).opened, true);
  assert.equal(b.server.made('GET', '/api/me').length, 3);
  assert.equal(store.get().configName, GROUP_NAME);
});

test('the table of settings answered 503 front.slice_unreachable is retried quietly', async () => {
  const b = browser();
  b.server.script('GET', '/api/settings-table', steps.report(errorReport('front.slice_unreachable')));
  const store = createStore();
  const api = createApi({ transport: b.server.transport, clock: b.clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const storage = createStorage({ openRecords: () => b.records.open(), locks: b.locks.forTab('A'), tab: new FakeTab(), clock: b.clock, newId: b.newId, report: () => {} });
  const panel = fakePanel();
  const opening = openWizard({ api, store, panel, storage, clock: b.clock });
  await b.clock.advance(1000);
  assert.equal((await opening).opened, true);
  assert.deepEqual(store.get().settingsTable.settings, TABLE_2.settings);
  assert.deepEqual(panel.notices, []);
});

test('/api/me refused with a report shows its sentences, and the page asks nothing for a group', async () => {
  const b = browser();
  b.server.script('GET', '/api/me', steps.report(errorReport('front.not_signed_in')));
  const a = await openPage(b, 'A');
  assert.equal(a.opened.opened, false);
  assert.deepEqual(a.panel.notices.map((n) => [n.kind, n.what, n.todo]), [['error',
    "The fake front server's sentence of what happened for front.not_signed_in.",
    "The fake front server's sentence of what to do for front.not_signed_in."]]);
  assert.equal(b.server.made('GET', '/api/configuration').length, 0);
  assert.deepEqual(b.records.keys(), []);                       // nothing stored for nobody
});

test('an answer to /api/me the page cannot use is the wizard\'s own report, shown and not retried', async () => {
  const b = browser();
  b.server.script('GET', '/api/me', steps.answer(200, { user: { name: 'No id' }, groups: [] }));
  const a = await openPage(b, 'A');
  assert.equal(a.opened.opened, false);
  assert.equal(a.panel.notices.length, 1);
  assert.equal(a.panel.notices[0].what, 'Something went wrong inside PenguinSlicer.');
  assert.equal(a.panel.notices[0].todo, 'Tell PenguinSlicer developers what you were doing when it happened.');
  assert.equal(b.server.made('GET', '/api/me').length, 1);
});

test('a configuration the page cannot use is the wizard\'s own report, shown', async () => {
  const b = browser();
  const body = builtInDefaultAnswer('N');
  body.configuration.filaments = [];
  b.server.script('GET', '/api/configuration', steps.answer(200, body));
  const a = await openPage(b, 'A');
  assert.equal(a.opened.opened, true);
  assert.equal(a.store.get().configName, null);
  assert.equal(a.store.get().configuration, null);
  assert.deepEqual(a.panel.notices.map((n) => n.what), ['Something went wrong inside PenguinSlicer.']);
  assert.equal(b.server.made('POST', '/api/catalog/entries').length, 0);
});

test('a format 1 answer from a front server as new as the page is no answer the page can use: the wizard\'s own report, shown', async () => {
  const b = browser();
  b.server.script('GET', '/api/configuration', steps.answer(200, { configuration: example('configuration-default.json'), source: 'default', name: 'N', revision: null }));
  const a = await openPage(b, 'A');
  assert.equal(a.store.get().configuration, null);
  assert.deepEqual(a.panel.notices.map((n) => n.what), ['Something went wrong inside PenguinSlicer.']);
});

test('catalog entries refused or of a shape the page cannot use are shown; the configuration is not taken', async () => {
  for (const step of [steps.report(errorReport('front.bad_request')), steps.answer(200, { filaments: 'x' })]) {
    const b = browser();
    b.server.script('POST', '/api/catalog/entries', step);
    const a = await openPage(b, 'A');
    assert.equal(a.store.get().configuration, null);
    assert.equal(a.panel.notices.length, 1);
    assert.equal(a.panel.notices[0].kind, 'error');
  }
});

test('a table of settings refused with a report shows its sentences; the configuration is still read', async () => {
  const b = browser();
  b.server.script('GET', '/api/settings-table', steps.report(errorReport('front.bad_request')));
  const a = await openPage(b, 'A');
  assert.equal(a.store.get().configName, GROUP_NAME);
  assert.equal(a.store.get().settingsTable, null);
  assert.equal(a.store.get().printer, null);
  assert.deepEqual(a.panel.notices.map((n) => n.what), ["The fake front server's sentence of what happened for front.bad_request."]);
});

// ---- the stored plate follows the page

test('a change of step is written to the stored plate at once', async () => {
  const b = browser();
  const a = await openPage(b, 'A');
  a.store.set({ step: 'settings' });
  await a.storage.written();
  assert.equal(b.records.value(`plates/${a.store.get().plateId}`).step, 'settings');
});

test('a different user at /api/me clears every stored plate before anything is shown', async () => {
  const b = browser();
  const a = await openPage(b, 'A');
  await a.storage.addPart({ sha256: 'aa', units: 'mm', name: 'Bracket' }, new ArrayBuffer(84));
  b.locks.closeTab('A');
  b.server.script('GET', '/api/me', steps.answer(200, { user: { id: 'someone-else', name: 'Sam Lee' }, groups: [{ id: 'someone-else', name: 'Sam Lee' }] }));
  const c = await openPage(b, 'C', { tab: a.tab });
  assert.notEqual(c.store.get().plateId, a.store.get().plateId);
  assert.equal(b.records.value('owner'), 'someone-else');
  assert.deepEqual(b.records.keys(), ['owner', `plates/${c.store.get().plateId}`]);
  assert.equal(c.store.get().group, 'someone-else');
});

test('a cleared storage sends one storage_cleared report through the front server', async () => {
  const b = browser();
  const a = await openPage(b, 'A');
  b.records.clearAll();
  b.locks.closeTab('A');
  await openPage(b, 'A', { tab: a.tab });
  const reports = b.server.made('POST', '/api/reports/failure').map((r) => JSON.parse(r.body));
  assert.deepEqual(reports.map((r) => [r.what, r.page, r.step]), [['storage_cleared', 'page-A', 'parts']]);
});

test('an opening that ends marks the page opened; one that throws is reported as page_failed and marks the page failed', async () => {
  const marks = [];
  const reports = [];
  const report = (what, fields) => reports.push({ what, ...fields });
  const ended = await endOpening(Promise.resolve({ opened: true }), { report, mark: (m) => marks.push(m) });
  assert.deepEqual(ended, { opened: true });
  assert.deepEqual(marks, ['true']);
  assert.deepEqual(reports, []);
  const failed = await endOpening(Promise.reject(new TypeError('stored.parts.filter is not a function')), { report, mark: (m) => marks.push(m) });
  assert.deepEqual(failed, { opened: false });
  assert.deepEqual(marks, ['true', 'failed']);
  assert.deepEqual(reports, [{ what: 'page_failed', detail: 'opening the page: TypeError: stored.parts.filter is not a function' }]);
});

test('the sentences of a choice gone are the wizard\'s own', () => {
  assert.equal(sentences.CONFIG_FILAMENT_GONE('PETG-CF'), 'PETG-CF is no longer in the configuration.');
  assert.equal(sentences.CONFIG_PROFILE_GONE('Fine', 'PETG'), 'Fine is no longer offered for PETG.');
  // "plate" is not the user's word for the user's work (contracts/error-report.md, Rules)
  assert.equal(sentences.CONFIG_NOW_USES('PETG', 'Standard'), 'The parts now use PETG · Standard.');
  assert.equal(sentences.PART_NOT_SAVED, 'This part could not be saved in this browser, so a refresh will lose it.');
});

// ---- where a page opens, among several configurations (tests/fakes/choosing-page.js)

test('the last printer in another configuration: new parts start on it, and only its configuration is read', async () => {
  const b = choosing.browser();
  const page = await choosing.openPage(b);
  assert.deepEqual(choosing.chosen(page), ['Shop H2S', choosing.POPCORN.id, 'PETG', 'Structural']);
  assert.deepEqual(b.server.made('GET', '/api/configuration').map((r) => r.headers['x-penguinslicer-group']), [choosing.POPCORN.id]);
  assert.deepEqual(page.store.get().downloadPrinters.map((d) => d.configuration), [choosing.POPCORN.id]);
  assert.equal(page.store.get().configurations.length, 3);
});

test('a plate of any configuration is the one a new tab takes up, on its own printer', async () => {
  const b = choosing.browser();
  const first = await choosing.openPage(b);
  await first.storage.addPart({ sha256: 'aa', units: 'mm', name: 'Bracket' }, new ArrayBuffer(84));
  first.store.set(choosing.choosing(choosing.HOME));
  await first.opened.workedOut();
  await first.storage.written();
  b.locks.closeTab('A');
  const later = await choosing.openPage(b, { name: 'B' });
  assert.equal(later.store.get().plateId, first.store.get().plateId);
  assert.deepEqual(choosing.chosen(later).slice(0, 2), ['Home H2S', choosing.ONLY_ME.id]);
});

test('the list does not come: the page opens without it, and a last printer in another configuration is taken when it does', async () => {
  const b = choosing.browser();
  b.server.script('GET', '/api/printers',...Array.from({ length: 12 }, () => steps.drop()));
  const page = await choosing.openPage(b, { wait: false });
  let opened = null;
  page.opening.then((o) => { opened = o; });
  for (let i = 0; i < 60 && !opened; i += 1) { b.clock.advance(1000); await settle(); }
  assert.equal(opened?.opened, true);
  assert.equal(page.store.get().group, choosing.ONLY_ME.id);
  assert.ok(page.store.get().configuration);
  for (let i = 0; i < 600 && page.store.get().group !== choosing.POPCORN.id; i += 1) { b.clock.advance(1000); await settle(); }
  await opened.workedOut();
  assert.deepEqual(choosing.chosen(page).slice(0, 2), ['Shop H2S', choosing.POPCORN.id]);
  assert.equal(page.store.get().configurationOf, choosing.POPCORN.id);
});

test('a front server of before: the groups are the configurations, the list is the one configuration\'s, and the page opens', async () => {
  const b = choosing.browser();
  b.server.serveAsChoosingBefore();
  const page = await choosing.openPage(b);
  assert.deepEqual(page.store.get().configurations, ME.groups);
  assert.equal(page.store.get().group, ME.groups[0].id);
  assert.ok(page.store.get().printers.printers.every((p) => p.configuration === ME.groups[0].id));
  assert.ok(page.store.get().configuration);
});
