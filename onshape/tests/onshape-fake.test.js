// The fake Onshape's page (contracts/onshape-front-server.md, "The fake Onshape"): its answers are
// the examples' shapes, it refuses a message without the three ids, it answers only after
// applicationInit and an open request, and it opens the panel's address as Onshape does.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { COMPANY, ELEMENTS, PICKS, USER, createFakeOnshape, panelAddress } from '../fake/fake-onshape.js';

const EXAMPLES = new URL('../../contracts/examples/onshape-front/', import.meta.url);
const example = (name) => JSON.parse(readFileSync(new URL(name, EXAMPLES), 'utf8'));
const IDS = { documentId: '5f0c2a9e1b7d4c3a8e6f0001', workspaceId: '5f0c2a9e1b7d4c3a8e6f0002', elementId: ELEMENTS.partstudio };

function armed(messageId = 'penguinslicer-1') {
  const fake = createFakeOnshape();
  fake.receive({ messageName: 'applicationInit', ...IDS });
  fake.receive({ messageName: 'requestSelection', messageId, ...IDS });
  return fake;
}

test('a click on a part in a Part Studio answers the shape of the Part Studio\'s example', () => {
  assert.deepEqual(armed().answer('part'), example('selection-answer-part-studio.json'));
});

test('a click on a part in an Assembly answers the shape of the Assembly\'s example, its occurrence path with it', () => {
  assert.deepEqual(armed('penguinslicer-2').answer('assembly-part'), example('selection-answer-assembly.json'));
});

test('a pending answer is the pending example, and leaves the request open', () => {
  const fake = armed();
  assert.deepEqual(fake.answer('pending'), example('selection-answer-pending.json'));
  assert.equal(fake.openRequest(), 'penguinslicer-1');
});

test('a message without one of the three ids is refused, saying which', () => {
  const fake = createFakeOnshape();
  assert.deepEqual(fake.receive({ messageName: 'applicationInit', documentId: IDS.documentId, elementId: IDS.elementId }), { refused: 'applicationInit without workspaceId' });
  assert.deepEqual(fake.receive({ messageName: 'applicationInit', ...IDS, workspaceId: '' }), { refused: 'applicationInit without workspaceId' });
  assert.deepEqual(fake.receive({ messageName: 'applicationInit', ...IDS, workspaceId: '{$workspaceId}' }), {}, 'the unfilled text is accepted');
  assert.deepEqual(fake.receive('text'), { refused: 'not an object' });
});

test('nothing is answered before applicationInit, nor without an open request; an answer closes it, stopRequest too', () => {
  const fake = createFakeOnshape();
  fake.receive({ messageName: 'requestSelection', messageId: 'penguinslicer-1', ...IDS });
  assert.equal(fake.answer('part'), null);
  const open = armed();
  assert.ok(open.answer('part'));
  assert.equal(open.answer('part'), null, 'answered once until asked again');
  const stopped = armed();
  stopped.receive({ messageName: 'stopRequest', messageId: 'penguinslicer-1', ...IDS });
  assert.equal(stopped.answer('part'), null);
});

test('a second request while one is open cancels the open one, in the shape seen on Sun 2026-12-06', () => {
  const fake = armed('penguinslicer-1');
  assert.deepEqual(fake.receive({ messageName: 'requestSelection', messageId: 'penguinslicer-2', ...IDS }), { answers: [example('selection-answer-cancelled.json')] });
  assert.equal(fake.openRequest(), 'penguinslicer-2');
});

test('a click is the shape seen on Sun 2026-12-06: BODY, the selectionId and the workspace\'s microversion', () => {
  assert.deepEqual(armed().answer('part').selections, [{ selectionType: 'BODY', selectionId: 'JHD', workspaceMicroversionId: '5f0c2a9e1b7d4c3a8e6f00a1' }]);
  const assembly = armed().answer('assembly-part').selections[0];
  assert.deepEqual(Object.keys(assembly), ['selectionType', 'selectionId', 'workspaceMicroversionId', 'occurrencePath']);
  const changed = armed().answer('part-changed').selections[0];
  assert.equal(changed.selectionId, 'JHD');
  assert.notEqual(changed.workspaceMicroversionId, assembly.workspaceMicroversionId, 'a changed part names another microversion');
});

test('a stop of the open request is answered by the two messages seen: STOPPED, then STOPPED_REQUEST', () => {
  const fake = armed();
  const { answers } = fake.receive({ messageName: 'stopRequest', messageId: 'penguinslicer-1', ...IDS });
  assert.deepEqual(answers, [
    { messageName: 'REQUESTED_SELECTION', messageId: 'penguinslicer-1', ...IDS, selections: [], status: { statusCode: 'STOPPED' } },
    { messageName: 'STOPPED_REQUEST', messageId: 'penguinslicer-1', ...IDS, stoppedRequestId: 'penguinslicer-1', status: { statusCode: 'SUCCESS' } },
  ]);
  assert.equal(fake.openRequest(), null);
  assert.deepEqual(fake.receive({ messageName: 'stopRequest', messageId: 'penguinslicer-9', ...IDS }), {}, 'a stop of no open request is not answered');
});

test('the seen shapes of instance ids have their picks: an instance a pattern made, and an id with a slash and a plus', () => {
  const copy = armed().answer('assembly-pattern-copy');
  assert.equal(copy.elementId, ELEMENTS.assembly);
  assert.deepEqual(copy.selections[0].occurrencePath, ['MSubAssembly1Instance00', 'IGussetCopy00000001']);
  const [first, last] = armed().answer('assembly-slash-id').selections[0].occurrencePath;
  assert.ok(first.startsWith('M/') && first.includes('+') && last.startsWith('I'));
});

test('every believed name of the part id and of an occurrence path has its pick, and one has none', () => {
  const fake = () => armed();
  assert.equal(fake().answer('part-id-partId').selections[0].partId, 'JHD');
  assert.equal(fake().answer('part-id-bodyId').selections[0].bodyId, 'JHD');
  assert.equal(fake().answer('part-id-entityId').selections[0].entityId, 'JHD');
  assert.equal(fake().answer('part-id-bodyId').selections[0].selectionId, undefined);
  assert.deepEqual(fake().answer('path-occurrence.path').selections[0].occurrence, { path: ['MSubAssembly1Instance00', 'MGussetInstance0000002'] });
  assert.deepEqual(fake().answer('path-path').selections[0].path, ['MSubAssembly1Instance00', 'MGussetInstance0000002']);
  const none = fake().answer('no-part-id').selections[0];
  for (const name of ['partId', 'bodyId', 'selectionId', 'entityId']) assert.equal(none[name], undefined, name);
  assert.deepEqual(Object.keys(PICKS).sort(), ['assembly-part', 'assembly-pattern-copy', 'assembly-slash-id', 'no-part-id', 'part', 'part-changed', 'part-id-bodyId', 'part-id-entityId', 'part-id-partId', 'path-occurrence.path', 'path-path']);
});

test('the panel\'s address carries the user and the company, the examples\' unless named (SEEN Sun 2026-12-06)', () => {
  const q = Object.fromEntries(new URL(panelAddress('http://127.0.0.1:5000/?in=onshape', { origin: 'http://127.0.0.1:6000' })).searchParams);
  assert.equal(q.companyId, COMPANY);
  assert.equal(q.userId, USER);
  const without = Object.fromEntries(new URL(panelAddress('http://127.0.0.1:5000/?in=onshape', { origin: 'http://127.0.0.1:6000', company: null, user: null })).searchParams);
  assert.equal(without.companyId, undefined);
  assert.equal(without.userId, undefined);
});

test('the panel\'s address carries Onshape\'s parameters, server the fake\'s own origin, and keeps the page\'s own query', () => {
  const address = new URL(panelAddress('http://127.0.0.1:5000/?in=onshape', { kind: 'assembly', origin: 'http://127.0.0.1:6000', user: 'u1', company: 'c1' }));
  const q = Object.fromEntries(address.searchParams);
  assert.deepEqual(q, {
    in: 'onshape', documentId: IDS.documentId, workspaceId: IDS.workspaceId, versionId: '{$versionId}', workspaceOrVersion: 'w',
    workspaceOrVersionId: IDS.workspaceId, elementId: ELEMENTS.assembly, configuration: '{$configuration}', server: 'http://127.0.0.1:6000',
    companyId: 'c1', userId: 'u1',
  });
});
