// The current group for a user in several groups (src/groups.js; wizard/README-details.md, "A user
// in several groups, outside Onshape"): changing it, a request refused for a group the user no
// longer belongs to, and the opening that finds the group it was working in gone. The pages run on
// the fake front server, the fake clock and the fakes of the browser's storage and locks; a reload
// is the page opened again on the same tab.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { GROUP_NOTICE, createGroups } from '../src/groups.js';
import { openWizard } from '../src/opening.js';
import { createStore } from '../src/state.js';
import { createStorage } from '../src/storage.js';
import { NOW_USES } from '../src/sentences.js';
import { FakeClock, settle } from './fakes/clock.js';
import { FakeFrontServer, errorReport, example, steps } from './fakes/front_server.js';
import { FakeLocks, FakeRecords, FakeTab } from './fakes/storage.js';

const ME = example('wizard-front/me.json');
const [FIRST, SECOND] = ME.groups;
const REFUSED = errorReport('front.group_not_allowed', { message: `You are no longer in ${SECOND.name}.` });

function browser() {
  let n = 0;
  return { records: new FakeRecords(), locks: new FakeLocks(), clock: new FakeClock(), server: new FakeFrontServer(), newId: () => `plate-${(n += 1)}` };
}

function fakePanel() {
  return { notices: [], notify(n) { this.notices.push(n); }, onReloadConfiguration() {} };
}

// One page of the browser in the tab `name`, opened, with the current group's module joined to its
// requests as the page's entry module joins it.
async function openPage(b, name, { tab = new FakeTab(), offered = true } = {}) {
  const store = createStore();
  const panel = fakePanel();
  const page = { name, tab, store, panel, reloads: 0, cleared: 0 };
  page.api = createApi({
    transport: b.server.transport, clock: b.clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5,
    groupRefused: { refused: (report) => page.groups.refused(report) },
  });
  page.storage = createStorage({ openRecords: () => b.records.open(), locks: b.locks.forTab(name), tab, clock: b.clock, newId: b.newId, report: () => {} });
  page.groups = createGroups({
    api: page.api, store, storage: page.storage, tab, offered,
    reload: () => { page.reloads += 1; }, clearWork: async () => { page.cleared += 1; }, notify: (n) => panel.notify(n),
  });
  page.opened = await openWizard({ api: page.api, store, panel, storage: page.storage, groupChoice: page.groups });
  return page;
}

// The tab opened again after its own reload, as the browser does: its locks let go, the tab kept.
async function reopen(b, page) {
  b.locks.closeTab(page.name);
  return openPage(b, page.name, { tab: page.tab });
}

test('the group details are offered to a user in several groups, and only where the page\'s home offers them', async () => {
  const b = browser();
  assert.equal((await openPage(b, 'A')).groups.offered(), true);
  assert.equal((await openPage(b, 'B', { offered: false })).groups.offered(), false, 'inside Onshape the group follows the document');
  b.server.script('GET', '/api/me', steps.answer(200, { ...ME, groups: [FIRST] }));
  assert.equal((await openPage(b, 'C')).groups.offered(), false, 'one group: the name is plain text');
});

test('changing the group clears the plate, stores the choice and opens the page again in the new group', async () => {
  const b = browser();
  const page = await openPage(b, 'A');
  await page.storage.update({ parts: [{ sha256: 'a'.repeat(64), units: 'mm', name: 'Bracket', quantity: 1, record: null, saved: true }] });
  const before = page.store.get().plateId;
  assert.equal(await page.groups.change(SECOND.id), true);
  assert.equal(page.cleared, 1, 'the work going on in the page is stopped first');
  assert.equal(page.reloads, 1);
  assert.equal(b.records.map.get('currentGroup'), SECOND.id);
  assert.equal(b.records.map.has(`plates/${before}`), false, 'the old plate is dropped');
  const again = await reopen(b, page);
  assert.equal(again.store.get().group, SECOND.id);
  assert.notEqual(again.store.get().plateId, before);
  assert.equal(again.storage.plate().parts.length, 0);
  assert.deepEqual(again.panel.notices, [], 'a change the user made says nothing afterwards');
  const configuration = b.server.made('GET', '/api/configuration').at(-1);
  assert.equal(configuration.headers['x-penguinslicer-group'], SECOND.id, 'the new group\'s configuration');
  // a new tab starts in the chosen group
  assert.equal((await openPage(b, 'B')).store.get().group, SECOND.id);
});

test('changing to the current group, or to one the user does not have, does nothing', async () => {
  const b = browser();
  const page = await openPage(b, 'A');
  assert.equal(await page.groups.change(FIRST.id), false);
  assert.equal(await page.groups.change('not-a-group'), false);
  assert.equal(page.reloads, 0);
  assert.equal(page.cleared, 0);
});

test('work to lose is parts on the plate, parts still arriving, or a slice job', async () => {
  const b = browser();
  const page = await openPage(b, 'A');
  assert.equal(page.groups.hasWork(), false);
  page.store.set({ plate: { arriving: 1 } });
  assert.equal(page.groups.hasWork(), true);
  page.store.set({ plate: { arriving: 0, parts: 2 } });
  assert.equal(page.groups.hasWork(), true);
  page.store.set({ plate: { parts: 0 } });
  await page.storage.update({ slice: { id: 's1', submission_id: 'x', fingerprint: 'f', submitted_ms: 0 } });
  assert.equal(page.groups.hasWork(), true);
});

test('a request refused for a group the user left: the first group from /api/me afresh, an empty plate, and the two sentences after the reload', async () => {
  const b = browser();
  b.records.map.set('currentGroup', SECOND.id);
  const page = await openPage(b, 'A');
  assert.equal(page.store.get().group, SECOND.id);
  // the user has left SECOND: the cookie no longer lists it, and /api/me no longer names it
  b.server.script('GET', '/api/configuration', steps.report(REFUSED), steps.report(REFUSED));
  b.server.script('GET', '/api/me', steps.answer(200, { ...ME, groups: [FIRST] }));
  let answered = false;
  page.api.get('/api/configuration').then(() => { answered = true; });
  page.api.get('/api/configuration').then(() => { answered = true; });
  await settle();
  await page.storage.written();
  await settle();
  assert.equal(answered, false, 'the refused requests wait for nothing: the page opens again');
  assert.equal(page.reloads, 1, 'once, however many are refused');
  assert.equal(b.server.made('GET', '/api/me').length, 2, 'the groups read afresh');
  assert.equal(b.records.map.get('currentGroup'), FIRST.id);
  const again = await reopen(b, page);
  assert.equal(again.store.get().group, FIRST.id);
  assert.equal(again.storage.plate().parts.length, 0);
  assert.deepEqual(again.panel.notices.map((n) => [n.kind, n.what, n.todo]),
    [['warn', REFUSED.message, NOW_USES(FIRST.name)]]);
  assert.equal(again.tab.get(GROUP_NOTICE), '', 'said once');
  assert.deepEqual((await reopen(b, again)).panel.notices, []);
});

test('the first group refused as well: the refusal is shown, and the page does not open again', async () => {
  const b = browser();
  const page = await openPage(b, 'A');
  b.server.script('POST', '/api/slices', steps.report(REFUSED));
  page.api.post('/api/slices', { json: {} });
  await settle();
  await settle();
  assert.equal(page.reloads, 0);
  assert.deepEqual(page.panel.notices.map((n) => [n.kind, n.what]), [['error', REFUSED.message]]);
});

test('a request that names its own group reads the refusal itself', async () => {
  const b = browser();
  const page = await openPage(b, 'A');
  b.server.script('GET', '/api/configuration', steps.report(REFUSED));
  const answer = await page.api.get('/api/configuration', { group: 'gone' });
  assert.equal(answer.report.code, 'front.group_not_allowed');
  assert.equal(b.server.made('GET', '/api/configuration').at(-1).headers['x-penguinslicer-group'], 'gone');
  assert.equal(page.reloads, 0);
});

test('opening on a plate whose group the user has left: the front server is asked, and its refusal said with the group opened in', async () => {
  const b = browser();
  const tab = new FakeTab();
  const first = await openPage(b, 'A', { tab });
  await first.groups.change(SECOND.id);
  const lostPlate = (await reopen(b, first)).store.get().plateId;
  // a new sign-in: the user is no longer in SECOND
  b.server.script('GET', '/api/me', steps.answer(200, { ...ME, groups: [FIRST] }));
  b.server.script('GET', '/api/configuration', steps.report(REFUSED));
  b.locks.closeTab('A');
  const page = await openPage(b, 'A', { tab });
  const probe = b.server.made('GET', '/api/configuration').at(-2);
  assert.equal(probe.headers['x-penguinslicer-group'], SECOND.id, 'the group lost, asked about once');
  assert.equal(page.store.get().group, FIRST.id);
  assert.deepEqual(page.panel.notices.map((n) => [n.kind, n.what, n.todo]), [['warn', REFUSED.message, NOW_USES(FIRST.name)]]);
  assert.equal(b.records.map.has(`plates/${lostPlate}`), false, 'its plate dropped, as at any change of group');
  assert.equal(b.records.map.get('currentGroup'), FIRST.id);
  assert.equal(page.reloads, 0);
});

test('the group a page opens in is the home\'s to choose: a tab\'s own plate of another group is then not taken up', async () => {
  // phase 4's home chooses by the document open in Onshape; a chooser here stands in for it
  const b = browser();
  const tab = new FakeTab();
  const first = await openPage(b, 'A', { tab });
  const ownPlate = first.store.get().plateId;
  b.locks.closeTab('A');
  const store = createStore();
  const api = createApi({ transport: b.server.transport, clock: b.clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const storage = createStorage({ openRecords: () => b.records.open(), locks: b.locks.forTab('A'), tab, clock: b.clock, newId: b.newId, report: () => {} });
  const seen = [];
  const choose = (s) => { seen.push(s); return SECOND.id; };
  await openWizard({ api, store, panel: fakePanel(), storage, choose });
  assert.deepEqual(seen.at(-1), { own: FIRST.id, stored: null, groups: ME.groups });
  assert.equal(store.get().group, SECOND.id);
  assert.notEqual(store.get().plateId, ownPlate);
  assert.equal(b.records.map.has(`plates/${ownPlate}`), true, 'the other group\'s plate is kept for its group');
});

test('opening with a stored choice the user no longer has, but answered: nothing is said', async () => {
  const b = browser();
  b.records.map.set('currentGroup', 'gone');
  const page = await openPage(b, 'A');
  assert.equal(page.store.get().group, FIRST.id);
  assert.deepEqual(page.panel.notices, []);
  assert.equal(b.records.map.get('currentGroup'), FIRST.id, 'stored afresh, so the next tab does not ask again');
  b.server.requests.length = 0;
  await openPage(b, 'B');
  assert.deepEqual(b.server.made('GET', '/api/configuration').map((r) => r.headers['x-penguinslicer-group']), [FIRST.id]);
});
