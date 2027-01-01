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
import { joinPicks } from '../src/panel-picks.js';
import { badAnswer } from '../src/sentences.js';
import { createStore } from '../src/state.js';
import { createStorage } from '../src/storage.js';
import { FakeClock, settle } from './fakes/clock.js';
import { FakeFrontServer, errorReport, example, steps } from './fakes/front_server.js';
import { FakeLocks, FakeRecords, FakeTab } from './fakes/storage.js';
import { InThreadWorker } from './fakes/worker.js';

const ME = example('wizard-front/me.json');
const ANSWER = JSON.parse(readFileSync(new URL('../../contracts/examples/onshape-front/selection-answer-part-studio.json', import.meta.url), 'utf8'));
const SEARCH = '?in=onshape&documentId=5f0c2a9e1b7d4c3a8e6f0001&workspaceId=5f0c2a9e1b7d4c3a8e6f0002&elementId=5f0c2a9e1b7d4c3a8e6f0003';

function fakePanel() {
  return {
    notices: [],
    // as the panel's: a notification with the key of one shown replaces it
    notify(notice) { this.notices = [...this.notices.filter((n) => n.key !== notice.key), notice]; },
    dropNotice() {},
    tell: { confirm: async () => false },
  };
}

// A page in the panel; `records` the browser's storage of a page opened before it, for a reload.
async function openPage({ records = new FakeRecords(), tab = new FakeTab() } = {}) {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  const store = createStore();
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const storage = createStorage({ openRecords: () => records.open(), locks: new FakeLocks().forTab('A'), tab, clock, newId: () => 'plate-1', report: () => {} });
  const { plate, group } = await storage.begin({ user: ME.user.id, configurations: ME.groups });
  store.set({ user: ME.user, groups: ME.groups, group, plateId: plate.plate_id, step: 'parts', configuration: example('configuration-default.json') });
  const geometry = createGeometryClient(new InThreadWorker().port, { report: () => {} });
  const panel = fakePanel();
  const parts = createParts({ api, storage, geometry, store, panel, report: () => {} });
  await parts.resume();
  let handler = null;
  const lines = [];
  const onshape = createOnshapePanel({
    context: readPanelContext({ search: SEARCH, ancestorOrigins: ['https://cad.onshape.com'] }),
    post: () => {}, listen: (h) => { handler = h; }, api, clock, lines: { add(kind, fields) { lines.push({ kind, ...fields }); } }, hash: sha256Hex, badAnswer,
    repeat: (click) => parts.repeatClick(click),
  });
  // as main.js joins them
  joinPicks({ onshapePanel: onshape, parts, panel });
  onshape.enterParts();
  const click = (data = ANSWER) => handler({ data, origin: 'https://cad.onshape.com', fromParent: true });
  return { clock, server, store, storage, records, tab, parts, panel, onshape, click, lines };
}

// the notifications, each its action's label; the key (the refusal's code and the click's memory)
// is the panel's own business
const noticesOf = (panel) => panel.notices.map(({ action, key, ...n }) => ({ ...n, action: action?.label }));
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

test('a second click that says the same raises its part\'s quantity and flashes its row, with no request', async () => {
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
  assert.equal(page.server.made('POST', '/api/onshape/parts').length, 1, 'no request and no call to Onshape');
  assert.equal(page.storage.plate().parts[0].quantity, 2);
  assert.deepEqual(page.lines.filter((l) => l.kind === 'pick_repeat'), [{ kind: 'pick_repeat', pick_number: 2 }]);
});

test('a click that differs, its microversion only, is a new click: exported, and merged into the row by its bytes', async () => {
  const page = await openPage();
  page.click();
  await page.parts.idle();
  const changed = { ...ANSWER, selections: [{ ...ANSWER.selections[0], workspaceMicroversionId: '5f0c2a9e1b7d4c3a8e6f00a2' }] };
  page.click(changed);
  await settle();
  await page.parts.idle();
  assert.equal(page.server.made('POST', '/api/onshape/parts').length, 2);
  assert.equal(page.parts.rows().length, 1);
  assert.equal(page.parts.rows()[0].quantity, 2);
  // both clicks are remembered now: either again costs nothing
  page.click(changed);
  page.click();
  await settle();
  await page.parts.idle();
  assert.equal(page.server.made('POST', '/api/onshape/parts').length, 2);
  assert.equal(page.parts.rows()[0].quantity, 4);
});

test('the memory is kept with the stored plate: after a reload the same click costs nothing', async () => {
  const first = await openPage();
  first.click();
  await first.parts.idle();
  assert.equal(first.storage.plate().parts[0].clicks.length, 1);
  const again = await openPage({ records: first.records, tab: first.tab });
  await again.parts.idle();
  assert.equal(again.parts.rows().length, 1);
  again.click();
  await settle();
  await again.parts.idle();
  assert.equal(again.server.made('POST', '/api/onshape/parts').length, 0);
  assert.equal(again.parts.rows()[0].quantity, 2);
});

test('a stored plate without the memory still opens, and a click on its part is exported', async () => {
  const first = await openPage();
  first.click();
  await first.parts.idle();
  const { clicks, ...older } = first.storage.plate().parts[0];
  await first.storage.update({ parts: [older] });
  const again = await openPage({ records: first.records, tab: first.tab });
  await again.parts.idle();
  assert.deepEqual(rowsOf(again.parts), [{ name: 'Shooter Hood Rib', quantity: 1, arriving: false, pick: null }]);
  again.click();
  await settle();
  await again.parts.idle();
  assert.equal(again.server.made('POST', '/api/onshape/parts').length, 1);
  assert.equal(again.parts.rows()[0].quantity, 2);
});

test('a part removed takes its memory with it: the same click is exported again', async () => {
  const page = await openPage();
  page.click();
  await page.parts.idle();
  await page.parts.remove(page.parts.rows()[0].key);
  page.click();
  await settle();
  await page.parts.idle();
  assert.equal(page.server.made('POST', '/api/onshape/parts').length, 2);
  assert.equal(page.parts.rows()[0].quantity, 1);
});

test('an arriving row whose request is retried says so, and becomes its part when it comes', async () => {
  const page = await openPage();
  page.server.script('POST', '/api/onshape/parts', steps.report(errorReport('onshape.unreachable'), { status: 503 }));
  page.click();
  await page.clock.advance(0);
  assert.equal(page.parts.rows()[0].slow, true, 'the retry\'s words on the row');
  await page.clock.advance(1000);
  await page.parts.idle();
  assert.deepEqual(rowsOf(page.parts), [{ name: 'Shooter Hood Rib', quantity: 1, arriving: false, pick: null }]);
});

test('a pick whose three tries are spent removes its row and names the part in the Onshape integration\'s sentences', async () => {
  const page = await openPage();
  const report = example('onshape-front/pick-unreachable.json');
  page.server.script('POST', '/api/onshape/parts', ...Array.from({ length: 5 }, () => steps.report(report, { status: 503 })));
  page.click();
  await page.clock.advance(10_000);
  await page.parts.idle();
  assert.deepEqual(page.parts.rows(), []);
  assert.equal(page.server.made('POST', '/api/onshape/parts').length, 3);
  const what = 'Onshape did not answer about Shooter Hood Rib, so it was not added.';
  assert.deepEqual(noticesOf(page.panel), [{
    kind: 'error', what, todo: 'Click the part again later.', action: 'Try again',
  }]);
});

// a refusal that may be tried again and names no part (took_too_long before a name was found)
const TOO_LONG = errorReport('onshape.took_too_long', { retryable: true });

test('the same refusal of the same click again replaces its red line, and Try again sends the click again', async () => {
  const page = await openPage();
  page.server.script('POST', '/api/onshape/parts', steps.report(TOO_LONG, { status: 504 }), steps.report(TOO_LONG, { status: 504 }), steps.hold());
  page.click();
  await settle();
  await page.parts.idle();
  page.click();
  await settle();
  await page.parts.idle();
  assert.equal(page.panel.notices.length, 1, 'one red line for the same failure');
  page.panel.notices[0].action.onClick();
  await settle();
  assert.equal(page.server.made('POST', '/api/onshape/parts').length, 3);
  assert.deepEqual(rowsOf(page.parts), [{ name: '', quantity: 1, arriving: true, pick: 3 }]);
});

test('two parts refused with the same code and no part named each keep their own red line and Try again', async () => {
  const page = await openPage();
  page.server.script('POST', '/api/onshape/parts', steps.report(TOO_LONG, { status: 504 }), steps.report(TOO_LONG, { status: 504 }), steps.hold());
  page.click();
  await settle();
  await page.parts.idle();
  page.click({ ...ANSWER, selections: [{ ...ANSWER.selections[0], selectionId: 'JKD' }] });
  await settle();
  await page.parts.idle();
  assert.equal(page.panel.notices.length, 2);
  page.panel.notices[0].action.onClick();
  await settle();
  const sentAgain = page.server.made('POST', '/api/onshape/parts')[2];
  assert.equal(JSON.parse(sentAgain.body).pick.selectionId, ANSWER.selections[0].selectionId, 'the first part, not the last');
});

test('a refusal that cannot be tried again offers no Try again', async () => {
  const page = await openPage();
  for (const name of ['pick-path-not-followed.json', 'pick-not-a-solid.json']) {
    const report = example(`onshape-front/${name}`);
    page.server.script('POST', '/api/onshape/parts', steps.report(report, { status: 422 }));
    page.click();
    await settle();
    await page.parts.idle();
    assert.equal(page.panel.notices.at(-1).action, undefined, name);
  }
});

test('a refusal removes the row and shows its notification, the report\'s sentences as they are', async () => {
  const page = await openPage();
  const report = example('onshape-front/pick-not-a-solid.json');
  page.server.script('POST', '/api/onshape/parts', steps.report(report, { status: 422 }));
  page.click();
  await settle();
  await page.parts.idle();
  assert.deepEqual(page.parts.rows(), []);
  assert.deepEqual(noticesOf(page.panel), [{ kind: 'error', what: report.message, todo: report.remedy, action: undefined }]);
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
