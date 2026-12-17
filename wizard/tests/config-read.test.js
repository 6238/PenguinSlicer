// The configuration's reads after the opening (src/opening.js; the editing design's details,
// "The configuration button and the area" and "Storage, and the move during a deploy"): a read at
// every move between steps, on becoming visible and on opening the Filament or Profile menu (at
// most once a second), coalesced with one in flight; a read whose revision and built-in default's
// version equal the held ones changing nothing, another followed by the catalog entries' read; and
// the older answers of a deploy's overlap, retried quietly or ignored, so that a filament a newer
// release adds never comes and goes. The pages run on the fake front server and the fake clock.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { MENU_READ_GAP_MS, openWizard } from '../src/opening.js';
import { createStore } from '../src/state.js';
import { createStorage } from '../src/storage.js';
import { FakeClock, settle } from './fakes/clock.js';
import { BEFORE_VERSION, FakeFrontServer, VERSION, builtInDefaultAnswer, example, steps } from './fakes/front_server.js';
import { FakeLocks, FakeRecords, FakeTab } from './fakes/storage.js';

const NEWER = '20261218T120000Z-0000001';
const ME = example('wizard-front/me.json');

// The document's two seams the reads listen to: its visibility and the events of its menus.
class FakeDocument extends EventTarget {
  constructor() { super(); this.visibilityState = 'visible'; }
  show(state) { this.visibilityState = state; this.dispatchEvent(new Event('visibilitychange')); }
  touch(id, type = 'pointerdown') { const event = new Event(type); Object.defineProperty(event, 'target', { value: { id } }); this.dispatchEvent(event); }
}

async function openPage({ server = new FakeFrontServer(), version = VERSION, clock = new FakeClock() } = {}) {
  const store = createStore();
  const notices = [];
  const panel = { notify: (n) => notices.push(n), onReloadConfiguration(listener) { this.reload = listener; } };
  const api = createApi({ transport: server.transport, clock, version, currentGroup: () => store.get().group, random: () => 0.5 });
  const storage = createStorage({ openRecords: () => new FakeRecords().open(), locks: new FakeLocks().forTab('A'), tab: new FakeTab(), clock, newId: () => 'plate-1', report: () => {} });
  const doc = new FakeDocument();
  const opened = await openWizard({ api, store, panel, storage, clock, random: () => 0.5, version, doc });
  return { server, clock, store, notices, panel, doc, opened, reads: () => server.made('GET', '/api/configuration').length, entries: () => server.made('POST', '/api/catalog/entries').length };
}

// A shape=new answer of the built-in default, with a filament added and a revision.
function withExtra(revision = 'r-extra') {
  const body = builtInDefaultAnswer(ME.groups[0].name);
  body.configuration.filaments.push({ id: 'x7m2k9qa', name: 'Teal PLA', catalog_filament: 'Generic PLA', profiles: [{ id: 'q2w8e4rt', name: 'Standard', purpose: 'everyday parts', layers: 'medium', overrides: {}, filament_overrides: {} }] });
  return { ...body, revision };
}

test('a read whose revision and built-in default\'s version equal the held ones changes nothing: no entries read, the store untouched', async () => {
  const page = await openPage();
  const held = page.store.get().configuration;
  let told = 0;
  page.store.subscribe(() => { told += 1; });
  await page.panel.reload();
  assert.deepEqual([page.reads(), page.entries()], [2, 1]);
  assert.equal(page.store.get().configuration, held);
  assert.equal(told, 0);
});

test('a read of another built-in default\'s version reads the entries again and takes the new configuration', async () => {
  const page = await openPage();
  const body = builtInDefaultAnswer(ME.groups[0].name);
  page.server.script('GET', '/api/configuration', steps.answer(200, { ...body, default_version: '2026-12-20.2' }));
  await page.panel.reload();
  assert.equal(page.entries(), 2);
  assert.notEqual(page.store.get().configuration, null);
});

test('every move between steps reads the configuration; moves while a read is in flight join it', async () => {
  const page = await openPage();
  assert.equal(page.reads(), 1);
  page.store.set({ step: 'settings' });
  await settle();
  assert.equal(page.reads(), 2);
  page.server.script('GET', '/api/configuration', steps.hold());
  page.store.set({ step: 'layout' });
  page.store.set({ step: 'preview' });
  await settle();
  assert.equal(page.reads(), 3);
  page.server.made('GET', '/api/configuration')[2].held.release();
  await settle();
  assert.equal(page.reads(), 3);
});

test('becoming visible reads the configuration; becoming hidden does not', async () => {
  const page = await openPage();
  page.doc.show('hidden');
  await settle();
  assert.equal(page.reads(), 1);
  page.doc.show('visible');
  await settle();
  assert.equal(page.reads(), 2);
});

test('opening the Filament or Profile menu reads the configuration at most once a second; other controls read nothing', async () => {
  const page = await openPage();
  await page.clock.advance(MENU_READ_GAP_MS);
  page.doc.touch('p-filament');
  await settle();
  assert.equal(page.reads(), 2);
  page.doc.touch('p-profile', 'focusin');
  await page.clock.advance(MENU_READ_GAP_MS - 1);
  page.doc.touch('p-profile');
  await settle();
  assert.equal(page.reads(), 2, 'within the second');
  await page.clock.advance(1);
  page.doc.touch('p-profile', 'focusin');
  await settle();
  assert.equal(page.reads(), 3);
  await page.clock.advance(MENU_READ_GAP_MS);
  page.doc.touch('ov-walls');
  await settle();
  assert.equal(page.reads(), 3);
});

test('a format 1 answer from a front server older than the page is retried quietly, and the newer answer is taken', async () => {
  const server = new FakeFrontServer();
  server.script('GET', '/api/configuration', steps.answer(200, { configuration: example('configuration-default.json'), source: 'default', name: 'N', revision: null }, { 'X-PenguinSlicer-Version': BEFORE_VERSION }));
  // the version header of a scripted answer is the fake's own: answer that one as a front server of before
  const before = server.version;
  server.version = BEFORE_VERSION;
  const opening = openPage({ server });
  await settle();
  server.version = before;
  const page = await opening;
  assert.deepEqual(page.notices, []);
  assert.equal(page.store.get().configuration, null);
  await page.clock.advance(1000);
  await settle();
  assert.equal(page.reads(), 2);
  assert.deepEqual(page.notices, []);
  assert.equal(page.store.get().configuration.filaments[0].name, 'G-Flex PETG');
});

test('the catalog entries refused by a front server of before after the read of the newer one are retried quietly: no notification, and the configuration taken', async () => {
  // A deploy's overlap: the configuration's read reaches the page's own front server, the
  // entries' read the one of before, which lacks the route (the review of stage 1, finding 4).
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  server.script('POST', '/api/catalog/entries', steps.hold());
  const opening = openPage({ server, clock });
  await server.arrived(4);
  await settle();
  server.serveAsBefore(true);
  server.made('POST', '/api/catalog/entries')[0].held.release();
  await settle();
  assert.equal(server.made('POST', '/api/catalog/entries').length, 1);
  server.serveAsBefore(false);
  await clock.advance(1000);
  const page = await opening;
  assert.equal(page.entries(), 2);
  assert.deepEqual(page.notices, []);
  assert.deepEqual([page.store.get().plate.filament, page.store.get().plate.profile], ['PETG', 'Structural']);
});

test('a page against a front server of before, which ignores shape=new and answers format 1, retries quietly until the newer front server answers', async () => {
  const server = new FakeFrontServer({ before: true });
  const page = await openPage({ server });
  for (let i = 0; i < 3; i += 1) {
    await page.clock.advance(60_000);
    await settle();
  }
  const quiet = page.reads();
  assert.ok(quiet > 3, `the first read and the quiet retries of three minutes, ${quiet}`);
  assert.equal(page.store.get().configuration, null);
  assert.equal(page.entries(), 0, 'no catalog entries asked of a front server of before');
  assert.deepEqual(page.notices, []);
  server.serveAsBefore(false);
  await page.clock.advance(60_000);
  await settle();
  assert.equal(page.reads(), quiet + 1);
  assert.equal(page.entries(), 1);
  assert.deepEqual([page.store.get().plate.filament, page.store.get().plate.profile], ['PETG', 'Structural']);
  assert.deepEqual(page.notices, []);
});

test('an answer from a front server older than one the page has heard is ignored: a filament the newer release adds never comes and goes', async () => {
  const server = new FakeFrontServer({ version: NEWER });
  server.script('GET', '/api/configuration', steps.answer(200, withExtra()));
  const page = await openPage({ server });
  assert.ok(page.store.get().configuration.filaments.some((f) => f.name === 'Teal PLA'));
  page.store.set({ plate: { filament: 'Teal PLA', filamentFull: 'Teal PLA', profile: 'Standard', filamentId: 'x7m2k9qa', profileId: 'q2w8e4rt' } });
  for (let i = 0; i < 4; i += 1) {
    server.version = i % 2 === 0 ? VERSION : NEWER;              // the two front servers of a deploy, in turn
    if (i % 2 === 1) server.script('GET', '/api/configuration', steps.answer(200, withExtra()));
    await page.panel.reload();
    assert.equal(page.store.get().plate.filament, 'Teal PLA', `read ${i + 1}`);
    assert.ok(page.store.get().configuration.filaments.some((f) => f.name === 'Teal PLA'), `read ${i + 1}`);
  }
  assert.deepEqual(page.notices, []);
  assert.equal(page.entries(), 1);
});

test('a page that holds no configuration retries an ignored older answer quietly', async () => {
  const server = new FakeFrontServer({ version: NEWER });     // /api/me and the table from the newer front server
  server.script('GET', '/api/configuration', steps.hold());
  const store = createStore();
  const clock = new FakeClock();
  const api = createApi({ transport: server.transport, clock, version: VERSION, currentGroup: () => store.get().group, random: () => 0.5 });
  const storage = createStorage({ openRecords: () => new FakeRecords().open(), locks: new FakeLocks().forTab('A'), tab: new FakeTab(), clock, newId: () => 'plate-1', report: () => {} });
  const panel = { notify: () => {}, onReloadConfiguration() {} };
  const opening = openWizard({ api, store, panel, storage, clock, random: () => 0.5, version: VERSION, doc: null });
  await settle();
  server.version = VERSION;                                    // the configuration from the older one
  server.made('GET', '/api/configuration')[0].held.release();
  await opening;
  assert.equal(store.get().configuration, null);
  assert.equal(server.made('POST', '/api/catalog/entries').length, 0);
  server.version = NEWER;
  await clock.advance(1000);
  await settle();
  assert.equal(store.get().configuration.filaments[0].name, 'G-Flex PETG');
});
