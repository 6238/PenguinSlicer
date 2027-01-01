// A configuration the user no longer has (src/groups.js; wizard/README-details.md, "A configuration
// the user no longer has"): a request refused for the configuration in use while the page is open,
// and the opening that finds a plate of a configuration the user no longer has. The pages run on the
// fake front server, the fake clock and the fakes of the browser's storage and locks.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { createGroups } from '../src/groups.js';
import { openWizard } from '../src/opening.js';
import { createPrintersList } from '../src/printer.js';
import { createStore } from '../src/state.js';
import { createStorage } from '../src/storage.js';
import { FakeClock, settle } from './fakes/clock.js';
import { FakeFrontServer, choosingExample, errorReport, steps } from './fakes/front_server.js';
import { FakeLocks, FakeRecords, FakeTab } from './fakes/storage.js';

const ME = choosingExample('wizard-front/me.json');
const EXAMPLE = choosingExample('wizard-front/printers-every-configuration.json');
const [ONLY_ME, POPCORN] = ME.configurations;
const SHOP = EXAMPLE.printers.find((p) => p.name === 'Shop H2S');
const HOME = { ...SHOP, id: 'p00000000000000aa', name: 'Home H2S', configuration: ONLY_ME.id };
const PRINTERS = { ...EXAMPLE, printers: [HOME, SHOP] };
const REFUSED = errorReport('front.group_not_allowed', { message: `You are no longer in ${POPCORN.name}.` });
// the front server's answers once the user has left the Onshape group of the configuration in use
const left = {
  me: { ...ME, groups: [ME.groups[1]], configurations: ME.configurations.filter((c) => c.id !== POPCORN.id) },
  printers: { ...PRINTERS, printers: [HOME], connectors: PRINTERS.connectors.filter((c) => c.configuration !== POPCORN.id) },
};

function browser() {
  let n = 0;
  const server = new FakeFrontServer();
  server.script('GET', '/api/printers', steps.answer(200, PRINTERS));
  return { records: new FakeRecords(), locks: new FakeLocks(), clock: new FakeClock(), server, newId: () => `plate-${(n += 1)}` };
}

// One page of the browser in the tab `name`, opened, joined as the page's entry module joins it.
async function openPage(b, name, { tab = new FakeTab() } = {}) {
  const store = createStore();
  const notices = [];
  let groups = null;
  const api = createApi({
    transport: b.server.transport, clock: b.clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5,
    groupRefused: { refused: (group) => groups.refused(group) },
  });
  const storage = createStorage({ openRecords: () => b.records.open(), locks: b.locks.forTab(name), tab, clock: b.clock, newId: b.newId, report: () => {} });
  const printersList = createPrintersList({ api, clock: b.clock, store });
  groups = createGroups({ api, store, printersList });
  const opened = await openWizard({
    api, store, storage, printersList, clock: b.clock, panel: { notify: (n) => notices.push(n), onReloadConfiguration() {} },
  });
  return { tab, store, notices, api, storage, opened };
}

const headerOf = (request) => request.headers['x-penguinslicer-group'];
const PART = { sha256: 'a'.repeat(64), units: 'mm', name: 'Bracket', quantity: 1, record: null, saved: true };

test('refused while open keeps the parts: the configurations and the list read again, another printer in the place of the one gone', async () => {
  const b = browser();
  const page = await openPage(b, 'A');
  assert.deepEqual([page.store.get().group, page.store.get().plate.target.printer], [POPCORN.id, SHOP.id]);
  await page.storage.update({ parts: [PART] });
  const plateId = page.store.get().plateId;
  b.server.script('GET', '/api/me', steps.answer(200, left.me));
  b.server.script('GET', '/api/printers', steps.answer(200, left.printers));
  b.server.script('GET', '/api/configuration', steps.report(REFUSED), steps.report(REFUSED));
  const refused = [page.api.get('/api/configuration', { group: POPCORN.id }), page.api.get('/api/configuration')];
  const [named, unnamed] = await Promise.all(refused);
  await page.opened.workedOut();
  await settle();
  assert.equal(named.report.code, 'front.group_not_allowed', 'given back to the caller that named it, which drops it');
  assert.equal(unnamed.ok, true, 'made again for the configuration now in use');
  assert.equal(b.server.made('GET', '/api/me').length, 2, 'read once, however many are refused');
  const state = page.store.get();
  assert.deepEqual([state.group, state.plate.target.printer], [ONLY_ME.id, HOME.id]);
  assert.deepEqual(state.plate.targetGone, { name: 'Shop H2S', by: null });
  assert.deepEqual([state.plateId, page.storage.plate().parts, page.storage.plate().group], [plateId, [PART], ONLY_ME.id]);
  assert.equal(state.configurationOf, ONLY_ME.id);
  assert.deepEqual(page.notices, []);
});

test('the configuration still listed: nothing moves, and the refusal is given to whoever asked', async () => {
  const b = browser();
  const page = await openPage(b, 'A');
  b.server.script('POST', '/api/slices', steps.report(REFUSED));
  const answer = await page.api.post('/api/slices', { json: {} });
  assert.equal(answer.report.message, REFUSED.message);
  assert.equal(page.store.get().group, POPCORN.id);
});

test('opening on a plate of a configuration the user no longer has: its parts stay, and its target goes as a printer that is gone', async () => {
  const b = browser();
  const tab = new FakeTab();
  const first = await openPage(b, 'A', { tab });
  await first.storage.update({ parts: [PART] });
  const { plateId } = first.store.get();
  b.locks.closeTab('A');
  b.server.script('GET', '/api/me', steps.answer(200, left.me));
  b.server.script('GET', '/api/printers', steps.answer(200, left.printers));
  const asked = b.server.requests.length;
  const page = await openPage(b, 'A', { tab });
  const state = page.store.get();
  assert.deepEqual([state.plateId, state.group, state.plate.target.printer], [plateId, ONLY_ME.id, HOME.id]);
  assert.deepEqual(state.plate.targetGone, { name: 'Shop H2S', by: null });
  assert.deepEqual(page.storage.plate().parts, [PART]);
  assert.ok(!b.server.requests.slice(asked).some((r) => headerOf(r) === POPCORN.id), 'nothing is asked for the configuration gone');
});
