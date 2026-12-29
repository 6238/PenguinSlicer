// Picks (contracts/onshape-front-server.md, "POST /api/onshape/parts"): sent to the front server
// in the order heard, whole, with the 120 second attempt; the hash compared, a
// difference sending once more; the part set of one part made from the answer; each pick heard,
// then ended exactly once, with its lines.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';

import { readPanelContext } from '../src/onshape-context.js';
import { PICK_ATTEMPT_TIMEOUT_S, PICK_PATH, clickOf, createOnshapePanel } from '../src/onshape-panel.js';
import { FakeApi, FakeClock, answer, fakeWindow, recordingLines, settle } from './fakes.js';

const EXAMPLES = new URL('../../contracts/examples/onshape-front/', import.meta.url);
const example = (name) => JSON.parse(readFileSync(new URL(name, EXAMPLES), 'utf8'));
const PART_STUDIO = example('selection-answer-part-studio.json');
const ASSEMBLY = example('selection-answer-assembly.json');
const SEARCH = '?in=onshape&documentId=5f0c2a9e1b7d4c3a8e6f0001&workspaceId=5f0c2a9e1b7d4c3a8e6f0002&elementId=5f0c2a9e1b7d4c3a8e6f0003&server=https%3A%2F%2Fcad.onshape.com';
const hex = async (bytes) => createHash('sha256').update(new Uint8Array(bytes)).digest('hex');
const STL = new Uint8Array([1, 2, 3, 4]).buffer;
// a click on another part of the same Part Studio
const OTHER_PICK = { ...PART_STUDIO.selections[0], selectionId: 'JKD' };

function stlAnswer(bytes = STL, { name = 'Shooter%20Hood%20Rib', units = 'in', sha256 } = {}) {
  return async () => answer(200, bytes, {
    'X-PenguinSlicer-Part-Name': name, 'X-PenguinSlicer-Part-Units': units,
    'X-PenguinSlicer-Part-Sha256': sha256 ?? await hex(bytes),
  });
}

function make({ search = SEARCH, repeat } = {}) {
  const context = readPanelContext({ search, ancestorOrigins: ['https://cad.onshape.com'] });
  const win = fakeWindow();
  const lines = recordingLines();
  const api = new FakeApi();
  const clock = new FakeClock();
  const panel = createOnshapePanel({ context, post: win.post, listen: win.listen, api, clock, lines, hash: hex, repeat });
  const told = [];
  panel.subscribe((e) => told.push(e));
  panel.start();
  panel.enterParts();
  return { panel, win, lines, api, clock, told, context };
}

test('a pick is sent whole with the panel context, its number and its message id, with a 120 second attempt', async () => {
  const { win, api, context } = make();
  api.script(PICK_PATH, stlAnswer());
  win.hear(PART_STUDIO);
  await settle();
  const [request] = api.made(PICK_PATH);
  assert.equal(request.method, 'POST');
  assert.deepEqual(request.json, { context: context.request, pick: PART_STUDIO.selections[0], pick_number: 1, message_id: 'penguinslicer-1' });
  assert.equal(request.options.expect, 'bytes');
  assert.equal(request.options.timeoutS, PICK_ATTEMPT_TIMEOUT_S);
  assert.equal(PICK_ATTEMPT_TIMEOUT_S, 120, 'longer than the 90 s within which the front server answers');
});

test('the answer becomes a part set of one part: the name decoded, the units, the bytes unchanged', async () => {
  const { win, api, told } = make();
  api.script(PICK_PATH, stlAnswer(STL, { name: 'Gusset%20%C3%A9%2F2', units: 'mm' }));
  win.hear(PART_STUDIO);
  await settle();
  assert.deepEqual(told.map((e) => e.type), ['heard', 'part']);
  assert.equal(told[0].pick, 1);
  assert.deepEqual(told[1].partSet, { format: 1, source: 'onshape', parts: [{ name: 'Gusset é/2', quantity: 1, units: 'mm', stl_bytes: STL }] });
});

test('picks are sent one at a time, in the order heard', async () => {
  const { win, api, told, panel } = make();
  api.script(PICK_PATH, 'hold', 'hold');
  win.hear({ ...PART_STUDIO, selections: [PART_STUDIO.selections[0], ASSEMBLY.selections[0]] });
  await settle();
  assert.equal(api.made(PICK_PATH).length, 1, 'the second waits for the first');
  assert.deepEqual(told.map((e) => [e.type, e.pick]), [['heard', 1], ['heard', 2]]);
  assert.equal(panel.pending(), 2);
  api.held[0].resolve(await stlAnswer()());
  await settle();
  assert.equal(api.made(PICK_PATH).length, 2);
  assert.equal(api.made(PICK_PATH)[1].json.pick_number, 2);
  assert.equal(panel.pending(), 1);
  let idle = false;
  panel.idle().then(() => { idle = true; });
  await settle();
  assert.equal(idle, false);
  api.held[1].resolve(await stlAnswer()());
  await settle();
  assert.equal(idle, true);
  assert.equal(panel.pending(), 0);
});

test('a hash that differs sends the pick once more; a second difference is the wizard\'s bad answer', async () => {
  const { win, api, told, lines } = make();
  api.script(PICK_PATH, stlAnswer(STL, { sha256: '0'.repeat(64) }), stlAnswer());
  win.hear(PART_STUDIO);
  await settle();
  assert.equal(api.made(PICK_PATH).length, 2);
  assert.equal(told.at(-1).type, 'part');
  assert.equal(lines.of('pick_sent').length, 2, 'each attempt is a line');

  const again = make();
  again.api.script(PICK_PATH, stlAnswer(STL, { sha256: '0'.repeat(64) }), stlAnswer(STL, { sha256: '1'.repeat(64) }));
  again.win.hear(PART_STUDIO);
  await settle();
  const ended = again.told.at(-1);
  assert.equal(ended.type, 'refused');
  assert.equal(ended.report.code, 'wizard.bad_answer');
  assert.deepEqual(again.lines.of('pick_ended').map((l) => [l.outcome, l.code]), [['refused', 'wizard.bad_answer']]);
});

test('an answer without a usable name or units is the wizard\'s bad answer', async () => {
  for (const headers of [{ units: 'cm' }, { name: '%E0%A4%A' }, { name: '' }]) {
    const { win, api, told } = make();
    api.script(PICK_PATH, stlAnswer(STL, headers));
    win.hear(PART_STUDIO);
    await settle();
    assert.equal(told.at(-1).report.code, 'wizard.bad_answer', JSON.stringify(headers));
  }
});

test('a refusal is passed on as it is, and the next pick goes on', async () => {
  const { win, api, told, lines } = make();
  const report = example('pick-took-too-long.json');
  api.script(PICK_PATH, { ok: false, status: 504, report }, stlAnswer());
  win.hear({ ...PART_STUDIO, selections: [PART_STUDIO.selections[0], OTHER_PICK] });
  await settle();
  assert.deepEqual(told.filter((e) => e.type !== 'heard').map((e) => e.type), ['refused', 'part']);
  assert.deepEqual(told.find((e) => e.type === 'refused').report, report);
  assert.equal(api.made(PICK_PATH).length, 2, 'took_too_long is never sent again by the page');
  assert.deepEqual(lines.of('pick_ended').map((l) => [l.pick_number, l.outcome, l.code]), [[1, 'refused', 'onshape.took_too_long'], [2, 'part', undefined]]);
});

test('pick_ended carries the time from heard to ended, on the clock', async () => {
  const { win, api, lines, clock } = make();
  api.script(PICK_PATH, 'hold');
  win.hear(PART_STUDIO);
  await settle();
  await clock.advance(1359);
  api.held[0].resolve(await stlAnswer()());
  await settle();
  assert.equal(lines.of('pick_ended')[0].ms, 1359);
  assert.deepEqual(lines.of('pick_sent').map(({ kind, ...l }) => l), [{ pick_number: 1 }]);
});

test('a pick already heard still ends after the Parts step is left', async () => {
  const { win, api, panel, told } = make();
  api.script(PICK_PATH, 'hold');
  win.hear(PART_STUDIO);
  await settle();
  panel.leaveParts();
  api.held[0].resolve(await stlAnswer()());
  await settle();
  assert.equal(told.at(-1).type, 'part');
});

test('the page left before the answer: each pick not ended ends as stopped', async () => {
  const { win, api, panel, told, lines } = make();
  api.script(PICK_PATH, 'hold');
  win.hear({ ...PART_STUDIO, selections: [PART_STUDIO.selections[0], OTHER_PICK] });
  await settle();
  panel.pageLeft();
  assert.deepEqual(told.filter((e) => e.type === 'stopped').map((e) => e.pick), [1, 2]);
  assert.deepEqual(lines.of('pick_ended').map((l) => l.outcome), ['stopped', 'stopped']);
  api.held[0].resolve(await stlAnswer()());
  await settle();
  assert.equal(told.filter((e) => e.type === 'part').length, 0, 'ended once');
  assert.equal(api.made(PICK_PATH).length, 1, 'nothing more is sent');
});

test('a request the module stops ends the pick as stopped', async () => {
  const { win, api, told } = make();
  api.script(PICK_PATH, { ok: false, stopped: true });
  win.hear(PART_STUDIO);
  await settle();
  assert.equal(told.at(-1).type, 'stopped');
});

// ---- after the first use in Onshape (docs/specs/2026-12-06-phase-4-after-first-use-design.md)

// A row that is waiting says so: the pick's request is retried, and the row is told at its first
// failure, the pick's three tries passing in about 2.4 s.
test('a pick whose request is being retried is told as waiting, at its first failure', async () => {
  const { win, api, told } = make();
  let release = null;
  api.script(PICK_PATH, (record) => { record.options.onSlow(); return new Promise((resolve) => { release = resolve; }); });
  win.hear(PART_STUDIO);
  await settle();
  assert.equal(api.made(PICK_PATH)[0].options.slowAfterS, 0);
  assert.deepEqual(told.map((e) => [e.type, e.pick]), [['heard', 1], ['waiting', 1]]);
  release(await stlAnswer()());
  await settle();
  assert.equal(told.at(-1).type, 'part');
});

// A pick whose tries are spent (the wizard's api: three answers of Onshape not answering) ends as
// refused, in the Onshape integration's sentences, naming the part when its name is known.
for (const [what, report, sentence] of [
  ['named', example('pick-unreachable.json'), 'Onshape did not answer about Shooter Hood Rib, so it was not added.'],
  ['unnamed', { ...example('pick-unreachable.json'), where: undefined }, 'Onshape did not answer about the part you clicked, so it was not added.'],
]) {
  test(`a pick whose tries are spent ends refused in the Onshape integration's sentences, ${what}`, async () => {
    const { win, api, told, lines } = make();
    api.script(PICK_PATH, { ok: false, status: 503, report, triesSpent: true });
    win.hear(PART_STUDIO);
    await settle();
    const refused = told.find((e) => e.type === 'refused');
    assert.equal(refused.report.message, sentence);
    assert.equal(refused.report.remedy, 'Click the part again later.');
    assert.equal(refused.report.code, report.code);
    assert.equal(refused.report.detail, `three tries spent: ${report.detail}`);
    assert.deepEqual(lines.of('pick_ended').map((l) => [l.outcome, l.code]), [['refused', report.code]]);
    assert.equal(api.made(PICK_PATH).length, 1, 'the module sends it no more');
  });
}

test('a pick given up because Onshape asked to wait says so, with the time when it gave one', async () => {
  const { win, api, told } = make();
  const report = example('pick-asked-too-often.json');
  api.script(PICK_PATH, { ok: false, status: 429, report, triesSpent: true, retryAfterS: 600 }, { ok: false, status: 429, report, triesSpent: true });
  win.hear(PART_STUDIO);
  await settle();
  win.hear(ASSEMBLY);
  await settle();
  const refused = told.filter((e) => e.type === 'refused').map((e) => e.report);
  assert.equal(refused[0].message, 'Onshape asked PenguinSlicer to wait.');
  assert.match(refused[0].remedy, /^Click the part again after (?:[A-Z][a-z]{2} )?\d{1,2}:\d\d [ap]m\.$/);
  assert.equal(refused[1].remedy, report.remedy);
});

// A repeat click that costs nothing: the click's memory, matched on the document, the workspace or
// version, the element, the configuration, the selectionId, the occurrencePath and the
// workspaceMicroversionId.
const SEEN_PICK = { selectionType: 'BODY', selectionId: 'J2H', workspaceMicroversionId: '5f0c2a9e1b7d4c3a8e6f00a1' };
const SEEN_ANSWER = { ...PART_STUDIO, selections: [SEEN_PICK] };

test('a click\'s memory is the panel context\'s place and the pick\'s three ids', () => {
  const context = readPanelContext({ search: `${SEARCH}&configuration=List_abc%3DOne`, ancestorOrigins: [] });
  assert.deepEqual(JSON.parse(clickOf(context, { ...SEEN_PICK, occurrencePath: ['M1', 'M2/3'], partId: 'ignored' })), [
    '5f0c2a9e1b7d4c3a8e6f0001', 'w', '5f0c2a9e1b7d4c3a8e6f0002', '5f0c2a9e1b7d4c3a8e6f0003', 'List_abc=One',
    'J2H', ['M1', 'M2/3'], '5f0c2a9e1b7d4c3a8e6f00a1']);
  assert.equal(JSON.parse(clickOf(context, SEEN_PICK))[6], null, 'a Part Studio\'s click has no path');
  // without a selectionId or a microversion a click has no memory: it is always exported
  assert.equal(clickOf(context, { selectionType: 'BODY', selectionId: 'J2H' }), null);
  assert.equal(clickOf(context, { selectionType: 'BODY', workspaceMicroversionId: 'x' }), null);
  assert.equal(clickOf(context, { ...SEEN_PICK, selectionId: 7 }), null);
});

test('a click the memory knows raises the part with no request, writes pick_repeat and is told as repeat', async () => {
  const asked = [];
  const { win, api, told, lines, panel } = make({ repeat: (click) => { asked.push(click); return true; } });
  win.hear(SEEN_ANSWER);
  await settle();
  assert.equal(api.made(PICK_PATH).length, 0);
  assert.deepEqual(asked.map((c) => JSON.parse(c)[5]), ['J2H']);
  assert.deepEqual(told, [{ type: 'repeat', pick: 1 }]);
  assert.deepEqual(lines.of('pick_repeat').map(({ kind, ...l }) => l), [{ pick_number: 1 }]);
  assert.equal(panel.pending(), 0);
  assert.equal(win.names().filter((n) => n === 'requestSelection').length, 2, 'Onshape\'s page is asked again');
});

test('a click the memory does not know is sent, and its part is told with the click\'s memory', async () => {
  const { win, api, told } = make({ repeat: () => false });
  api.script(PICK_PATH, stlAnswer());
  win.hear(SEEN_ANSWER);
  await settle();
  assert.equal(api.made(PICK_PATH).length, 1);
  const part = told.find((e) => e.type === 'part');
  assert.equal(JSON.parse(part.click)[7], SEEN_PICK.workspaceMicroversionId);
});

test('a click with no memory is sent without asking the memory, and its part carries none', async () => {
  let asked = 0;
  const { win, api, told } = make({ repeat: () => { asked += 1; return true; } });
  api.script(PICK_PATH, stlAnswer());
  win.hear({ ...PART_STUDIO, selections: [{ selectionType: 'BODY', selectionId: 'J2H' }] });   // no microversion
  await settle();
  assert.equal(asked, 0);
  assert.equal(api.made(PICK_PATH).length, 1);
  assert.equal(told.find((e) => e.type === 'part').click, null);
});
