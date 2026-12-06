// The Parts step inside Onshape's panel (wizard/README-details.md, "The Parts step"; the design's
// "A row while a part arrives"): the arriving row shown the moment a pick is heard, held in memory
// only and never stored, counted as arriving so that the Preview step waits for it; on the part,
// the row becomes the part's or merges into a part already listed, raising its quantity and
// flashing it; on a refusal the row goes and the notification shows. Driven through the browser
// half's createOnshapePanel against the fake front server, as the page joins the two.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { readPanelContext } from '../../onshape/src/onshape-context.js';
import { createOnshapePanel } from '../../onshape/src/onshape-panel.js';

import { createApi } from '../src/api.js';
import { createGeometryClient } from '../src/geometry-client.js';
import { createParts, sha256Hex } from '../src/parts.js';
import { badAnswer } from '../src/sentences.js';
import { createStore } from '../src/state.js';
import { createStorage } from '../src/storage.js';
import { FakeClock, settle } from './fakes/clock.js';
import { FakeFrontServer, example, steps } from './fakes/front_server.js';
import { FakeLocks, FakeRecords, FakeTab } from './fakes/storage.js';
import { InThreadWorker } from './fakes/worker.js';

const ME = example('wizard-front/me.json');
const ANSWER = JSON.parse(readFileSync(new URL('../../contracts/examples/onshape-front/selection-answer-part-studio.json', import.meta.url), 'utf8'));
const SEARCH = '?in=onshape&documentId=5f0c2a9e1b7d4c3a8e6f0001&workspaceId=5f0c2a9e1b7d4c3a8e6f0002&elementId=5f0c2a9e1b7d4c3a8e6f0003';

function fakePanel() {
  return {
    notices: [],
    notify(notice) { this.notices.push(notice); },
    dropNotice() {},
    tell: { confirm: async () => false },
  };
}

async function openPage() {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  const records = new FakeRecords();
  const store = createStore();
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const storage = createStorage({ openRecords: () => records.open(), locks: new FakeLocks().forTab('A'), tab: new FakeTab(), clock, newId: () => 'plate-1', report: () => {} });
  const { plate, group } = await storage.begin({ user: ME.user.id, groups: ME.groups });
  store.set({ user: ME.user, groups: ME.groups, group, plateId: plate.plate_id, step: 'parts', configuration: example('configuration-default.json') });
  const geometry = createGeometryClient(new InThreadWorker().port, { report: () => {} });
  const panel = fakePanel();
  const parts = createParts({ api, storage, geometry, store, panel, report: () => {} });
  await parts.resume();
  let handler = null;
  const onshape = createOnshapePanel({
    context: readPanelContext({ search: SEARCH, ancestorOrigins: ['https://cad.onshape.com'] }),
    post: () => {}, listen: (h) => { handler = h; }, api, clock, lines: { add() {} }, hash: sha256Hex, badAnswer,
  });
  // as main.js joins them
  onshape.subscribe((event) => {
    if (event.type === 'heard') parts.pickHeard(event.pick);
    else if (event.type === 'part') parts.pickEnded(event.pick, event.partSet);
    else {
      parts.pickEnded(event.pick);
      if (event.type === 'refused') panel.notify({ kind: 'error', what: event.report.message, todo: event.report.remedy, key: `pick:${event.pick}` });
    }
  });
  onshape.enterParts();
  const click = () => handler({ data: ANSWER, origin: 'https://cad.onshape.com', fromParent: true });
  return { clock, server, store, storage, records, parts, panel, onshape, click };
}

const rowsOf = (parts) => parts.rows().map((r) => ({ name: r.name, quantity: r.quantity, arriving: r.arriving, pick: r.pick ?? null }));

test('the arriving row is shown the moment a pick is heard, counted as arriving, and never stored', async () => {
  const page = await openPage();
  page.server.script('POST', '/api/onshape/parts', steps.hold());
  page.click();
  await settle();
  assert.deepEqual(rowsOf(page.parts), [{ name: '', quantity: 1, arriving: true, pick: 1 }]);
  assert.deepEqual(page.store.get().plate.arriving, 1);
  assert.deepEqual(page.storage.plate().parts, []);
  let idle = false;
  page.parts.idle().then(() => { idle = true; });
  await settle();
  assert.equal(idle, false, 'the Preview step waits for it');
  page.server.made('POST', '/api/onshape/parts')[0].held.release();
  await settle();
  await page.parts.idle();
  assert.deepEqual(rowsOf(page.parts), [{ name: 'Shooter Hood Rib', quantity: 1, arriving: false, pick: null }]);
  assert.equal(page.storage.plate().parts.length, 1);
  assert.equal(page.storage.plate().parts[0].units, 'in');
  assert.deepEqual(page.server.made('POST', '/api/parts').map((r) => r.path), ['/api/parts?units=in'], 'uploaded as any part');
});

test('a second click on the same part merges into its row, raising its quantity and flashing it', async () => {
  const page = await openPage();
  page.click();
  await page.parts.idle();
  page.click();
  await settle();
  await page.parts.idle();
  const [row] = page.parts.rows();
  assert.equal(page.parts.rows().length, 1);
  assert.equal(row.quantity, 2);
  assert.equal(row.flashes, 1);
});

test('a refusal removes the row and shows its notification, the report\'s sentences as they are', async () => {
  const page = await openPage();
  const report = example('onshape-front/pick-not-a-solid.json');
  page.server.script('POST', '/api/onshape/parts', steps.report(report, { status: 422 }));
  page.click();
  await settle();
  await page.parts.idle();
  assert.deepEqual(page.parts.rows(), []);
  assert.deepEqual(page.panel.notices, [{ kind: 'error', what: report.message, todo: report.remedy, key: 'pick:1' }]);
  assert.equal(page.store.get().plate.arriving, 0);
});

test('Remove all parts while a pick is arriving takes its row, and the part that comes adds nothing', async () => {
  const page = await openPage();
  page.server.script('POST', '/api/onshape/parts', steps.hold());
  page.click();
  await settle();
  await page.parts.newPlate();
  page.server.made('POST', '/api/onshape/parts')[0].held.release();
  await settle();
  await page.parts.idle();
  assert.deepEqual(page.parts.rows(), []);
});
