// Parts fetched several at a time (the fixes after the second use in real Onshape, Sun
// 2026-12-06): up to `atOnce` picks sent at once, the further ones queued; the parts told in the
// order of the clicks whatever order their answers come in; a click on a part still being
// fetched raising that row with no second request; a row told it is waiting for Onshape while
// its pick is made; and Try again sending a refused pick again.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';

import { readPanelContext } from '../src/onshape-context.js';
import { PICK_PATH, PICK_WAITING_S, createOnshapePanel } from '../src/onshape-panel.js';
import { FakeApi, FakeClock, answer, fakeWindow, recordingLines, settle } from './fakes.js';

const EXAMPLES = new URL('../../contracts/examples/onshape-front/', import.meta.url);
const PART_STUDIO = JSON.parse(readFileSync(new URL('selection-answer-part-studio.json', EXAMPLES), 'utf8'));
const SEARCH = '?in=onshape&documentId=5f0c2a9e1b7d4c3a8e6f0001&workspaceId=5f0c2a9e1b7d4c3a8e6f0002&elementId=5f0c2a9e1b7d4c3a8e6f0003&server=https%3A%2F%2Fcad.onshape.com';
const hex = async (bytes) => createHash('sha256').update(new Uint8Array(bytes)).digest('hex');
const pick = (id) => ({ ...PART_STUDIO.selections[0], selectionId: id });

async function stl(name) {
  const bytes = new TextEncoder().encode(name).buffer;
  return answer(200, bytes, { 'X-PenguinSlicer-Part-Name': name, 'X-PenguinSlicer-Part-Units': 'mm', 'X-PenguinSlicer-Part-Sha256': await hex(bytes) });
}

function make(atOnce = 3) {
  const context = readPanelContext({ search: SEARCH, ancestorOrigins: ['https://cad.onshape.com'] });
  const win = fakeWindow();
  const api = new FakeApi();
  const clock = new FakeClock();
  const lines = recordingLines();
  api.fallback.set(PICK_PATH, 'hold');
  const panel = createOnshapePanel({ context, post: win.post, listen: win.listen, api, clock, lines, hash: hex, atOnce });
  const told = [];
  panel.subscribe((e) => told.push(e));
  panel.start();
  panel.enterParts();
  const click = (...ids) => win.hear({ ...PART_STUDIO, messageId: win.sent.at(-1).message.messageId, selections: ids.map(pick) });
  return { panel, win, api, clock, lines, told, click };
}

test('up to three picks are sent at once, and a fourth waits for one of them to end', async () => {
  const { api, click } = make();
  click('J1'); click('J2'); click('J3'); click('J4');
  await settle();
  assert.equal(api.held.length, 3);
  api.held[1].resolve(await stl('two'));
  await settle();
  assert.equal(api.made(PICK_PATH).length, 4);
  assert.deepEqual(api.made(PICK_PATH).map((r) => r.json.pick.selectionId), ['J1', 'J2', 'J3', 'J4']);
});

test('the parts are told in the order of the clicks, whatever order their answers come in', async () => {
  const { api, click, told } = make();
  click('J1'); click('J2'); click('J3');
  await settle();
  api.held[2].resolve(await stl('three'));
  api.held[1].resolve({ ok: false, status: 422, report: { code: 'onshape.not_a_solid', message: 'm', remedy: 'r', retryable: false } });
  await settle();
  assert.deepEqual(told.filter((e) => e.type !== 'heard').map((e) => [e.type, e.pick]), [['refused', 2]], 'a refusal at once; part 3 waits for pick 1');
  api.held[0].resolve(await stl('one'));
  await settle();
  assert.deepEqual(told.filter((e) => e.type === 'part').map((e) => e.partSet.parts[0].name), ['one', 'three']);
});

test('a click on a part still being fetched raises that row and sends nothing more', async () => {
  const { api, click, told, lines } = make();
  click('J1');
  await settle();
  click('J1');
  await settle();
  assert.equal(api.made(PICK_PATH).length, 1);
  assert.deepEqual(told.filter((e) => e.type === 'repeat_arriving').map((e) => e.pick), [1]);
  assert.deepEqual(lines.of('pick_repeat').map(({ kind, ...l }) => l), [{ pick_number: 2, of_pick: 1 }]);
});

test('a pick still being made after a few seconds tells its row it is waiting for Onshape', async () => {
  const { click, clock, told } = make();
  click('J1');
  await settle();
  await clock.advance(PICK_WAITING_S * 1000 - 1);
  assert.equal(told.filter((e) => e.type === 'waiting').length, 0);
  await clock.advance(1);
  assert.deepEqual(told.filter((e) => e.type === 'waiting').map((e) => e.pick), [1]);
});

test('Try again sends a refused pick again as a new pick; a pick not refused has none', async () => {
  const { api, click, told, panel } = make();
  click('J1');
  await settle();
  api.held[0].resolve({ ok: false, status: 503, report: { code: 'onshape.unreachable', message: 'm', remedy: 'r', retryable: true }, triesSpent: true });
  await settle();
  const again = panel.tryAgain(1);
  assert.equal(again, 2);
  await settle();
  assert.deepEqual(api.made(PICK_PATH).map((r) => [r.json.pick.selectionId, r.json.pick_number]), [['J1', 1], ['J1', 2]]);
  assert.ok(told.some((e) => e.type === 'heard' && e.pick === 2));
  assert.equal(panel.tryAgain(1), null, 'once');
  assert.equal(panel.tryAgain(2), null, 'still being made');
});
