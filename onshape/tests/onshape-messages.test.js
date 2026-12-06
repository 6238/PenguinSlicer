// The exchange with Onshape's page (contracts/onshape-front-server.md, "The browser half and the
// wizard"; the design's "The exchange with Onshape's page"): applicationInit on start,
// requestSelection for one solid body on the Parts step and after every answer, stopRequest on
// leaving, a pending answer no pick, the three ids on every message, and every message heard a
// line, accepted only from the embedding window at an Onshape host.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { readPanelContext } from '../src/onshape-context.js';
import { createOnshapePanel } from '../src/onshape-panel.js';
import { FakeApi, FakeClock, fakeWindow, recordingLines, settle } from './fakes.js';

const EXAMPLES = new URL('../../contracts/examples/onshape-front/', import.meta.url);
const example = (name) => JSON.parse(readFileSync(new URL(name, EXAMPLES), 'utf8'));
const PART_STUDIO = example('selection-answer-part-studio.json');
const PENDING = example('selection-answer-pending.json');
const IDS = { documentId: '5f0c2a9e1b7d4c3a8e6f0001', workspaceId: '5f0c2a9e1b7d4c3a8e6f0002', elementId: '5f0c2a9e1b7d4c3a8e6f0003' };
const ONSHAPE = 'https://cad.onshape.com';

function make({ search = `?in=onshape&${new URLSearchParams(IDS)}`, ancestorOrigins = [ONSHAPE] } = {}) {
  const context = readPanelContext({ search, ancestorOrigins });
  const win = fakeWindow();
  const lines = recordingLines();
  const api = new FakeApi();
  api.script('/api/onshape/parts', 'hold');
  const panel = createOnshapePanel({ context, post: win.post, listen: win.listen, api, clock: new FakeClock(), lines, hash: async () => 'x' });
  return { panel, win, lines, api, context };
}

test('start sends applicationInit with the three ids to the target origin, and writes the line', () => {
  const { panel, win, lines } = make();
  panel.start();
  assert.deepEqual(win.sent, [{ message: { messageName: 'applicationInit', ...IDS }, targetOrigin: ONSHAPE }]);
  assert.deepEqual(lines.of('message_sent'), [{ kind: 'message_sent', target_origin: ONSHAPE, message: JSON.stringify({ messageName: 'applicationInit', ...IDS }), cut: false }]);
});

test('the three ids travel as they arrived, unfilled text included, and messages go to any origin when none passes', () => {
  const { panel, win } = make({ search: `?in=onshape&documentId=${IDS.documentId}&workspaceId=%7B%24workspaceId%7D&elementId=${IDS.elementId}`, ancestorOrigins: [] });
  panel.start();
  assert.deepEqual(win.sent[0], { message: { messageName: 'applicationInit', documentId: IDS.documentId, workspaceId: '{$workspaceId}', elementId: IDS.elementId }, targetOrigin: '*' });
});

test('the Parts step asks for one solid body, numbering its requests, and asks again at once after a click', async () => {
  const { panel, win } = make();
  panel.start();
  panel.enterParts();
  assert.deepEqual(win.sent[1].message, {
    messageName: 'requestSelection', messageId: 'penguinslicer-1', filterType: 'simple', entityTypeSpecifier: ['BODY'],
    bodyTypeSpecifier: ['SOLID'], requiredSelectionCount: 1, ...IDS,
  });
  win.hear(PART_STUDIO);
  await settle();
  assert.equal(win.sent[2].message.messageName, 'requestSelection');
  assert.equal(win.sent[2].message.messageId, 'penguinslicer-2');
  win.hear({ ...PART_STUDIO, messageId: 'penguinslicer-2', selections: [] });
  assert.equal(win.sent.length, 3, 'an answer with no click asks nothing again at once (onshape-selection-loop.test.js)');
});

test('a pending answer is no pick and leaves the request open', async () => {
  const { panel, win } = make();
  const told = [];
  panel.subscribe((e) => told.push(e));
  panel.enterParts();
  win.hear(PENDING);
  await settle();
  assert.deepEqual(told, []);
  assert.deepEqual(win.names(), ['requestSelection']);
  assert.equal(panel.pending(), 0);
});

test('leaving the Parts step sends stopRequest for the open request; a pick heard off the step is none', async () => {
  const { panel, win } = make();
  const told = [];
  panel.subscribe((e) => told.push(e));
  panel.enterParts();
  panel.leaveParts();
  assert.deepEqual(win.sent[1].message, { messageName: 'stopRequest', messageId: 'penguinslicer-1', ...IDS });
  win.hear(PART_STUDIO);
  await settle();
  assert.deepEqual(told, []);
  assert.deepEqual(win.names(), ['requestSelection', 'stopRequest']);
  panel.enterParts();
  assert.equal(win.sent[2].message.messageId, 'penguinslicer-2', 'coming back asks again');
});

// SEEN Sun 2026-12-06: a stop is answered by two messages, a REQUESTED_SELECTION with status
// STOPPED and no selections, then a STOPPED_REQUEST with status SUCCESS and stoppedRequestId.
test('the two answers to a stop are no pick and ask nothing again, on the Parts step or off it', async () => {
  const { panel, win, lines } = make();
  const told = [];
  panel.subscribe((e) => told.push(e));
  panel.enterParts();
  panel.leaveParts();
  panel.enterParts();                                         // back on the step before the answers come
  const stopped = { messageName: 'REQUESTED_SELECTION', messageId: 'penguinslicer-1', ...IDS, selections: [], status: { statusCode: 'STOPPED' } };
  const done = { messageName: 'STOPPED_REQUEST', messageId: 'penguinslicer-1', stoppedRequestId: 'penguinslicer-1', ...IDS, status: { statusCode: 'SUCCESS' } };
  win.hear(stopped);
  win.hear(done);
  await settle();
  assert.deepEqual(told, []);
  assert.deepEqual(win.names(), ['requestSelection', 'stopRequest', 'requestSelection'], 'the open request stays open');
  assert.deepEqual(lines.of('pick_heard').map((l) => [l.status, l.picks]), [['STOPPED', 0]]);
  assert.equal(lines.of('message_heard').length, 2);
});

test('without a usable context the Parts step asks Onshape for nothing', () => {
  const { panel, win } = make({ search: '?in=onshape' });
  panel.start();
  panel.enterParts();
  panel.leaveParts();
  assert.deepEqual(win.names(), ['applicationInit']);
});

test('every message heard is a line; only one from the embedding window at an Onshape host is accepted', async () => {
  const { panel, win, lines } = make();
  const told = [];
  panel.subscribe((e) => told.push(e));
  panel.enterParts();
  win.hear(PART_STUDIO, { fromParent: false });
  win.hear(PART_STUDIO, { origin: 'https://example.com' });
  win.hear('just text');
  win.hear({ messageName: 'SELECTION', selections: [] });
  await settle();
  const heard = lines.of('message_heard').map((l) => [l.accepted, l.why_not, l.origin]);
  assert.deepEqual(heard, [
    [false, 'not_parent', ONSHAPE], [false, 'origin', 'https://example.com'], [false, 'not_an_object', ONSHAPE], [true, undefined, ONSHAPE],
  ]);
  assert.equal(lines.of('message_heard')[3].message, JSON.stringify({ messageName: 'SELECTION', selections: [] }));
  assert.deepEqual(told, [], 'none of them a pick');
  assert.deepEqual(lines.of('pick_heard'), []);
});

test('an accepted selection answer is a pick_heard line with its id, status and count', async () => {
  const { panel, win, lines } = make();
  panel.enterParts();
  win.hear(PENDING);
  win.hear(PART_STUDIO);
  await settle();
  assert.deepEqual(lines.of('pick_heard').map(({ kind, ...l }) => l), [
    { message_id: 'penguinslicer-1', status: 'PENDING', picks: 0 },
    { message_id: 'penguinslicer-1', status: 'SUCCESS', picks: 1 },
  ]);
});

test('a message longer than 16,384 characters is cut in its line and marked', () => {
  const { win, lines } = make();
  win.hear({ messageName: 'SELECTION', filler: 'x'.repeat(20_000) });
  const [line] = lines.of('message_heard');
  assert.equal(line.message.length, 16_384);
  assert.equal(line.cut, true);
});
