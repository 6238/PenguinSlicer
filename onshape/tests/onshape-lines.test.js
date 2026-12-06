// The page's lines (contracts/onshape-front-server.md, "POST /api/onshape/lines"): numbered from
// 1, timed from the page's start, batched to 50 lines and 64 kB at most every 2 seconds on the
// fake clock, each batch sent once whatever its answer, a repeated message counted.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createLines } from '../src/onshape-lines.js';
import { BATCH_BYTES, HELD_MAX, LINES_PATH, everySecondsOf } from '../src/open/open-lines.js';
import { FakeApi, FakeClock, settle } from './fakes.js';

const sent = (api) => api.made(LINES_PATH).map((r) => r.options.json);

function make(more = {}) {
  const api = new FakeApi();
  const clock = new FakeClock();
  const lines = createLines({ api, clock, pageId: 'page', everyS: 2, ...more });
  return { api, clock, lines };
}

test('a line is numbered from 1 and timed in milliseconds from the page\'s start; the first is sent at once', async () => {
  const { api, clock, lines } = make();
  await clock.advance(41);
  lines.add('opened', { home: 'wizard' });
  await settle();
  assert.deepEqual(sent(api), [{ dropped: 0, lines: [{ seq: 1, at_ms: 41, kind: 'opened', home: 'wizard' }] }]);
  const options = api.made(LINES_PATH)[0].options;
  assert.equal(options.once, true, 'sent once, never retried');
  assert.equal(options.keepalive, true, 'outlives a page being left');
});

test('lines are batched at most every 2 seconds on the clock', async () => {
  const { api, clock, lines } = make();
  lines.add('width', { width_px: 1 });
  await settle();
  lines.add('width', { width_px: 2 });
  lines.add('width', { width_px: 3 });
  await clock.advance(1999);
  assert.equal(sent(api).length, 1);
  await clock.advance(1);
  assert.equal(sent(api).length, 2);
  assert.deepEqual(sent(api)[1].lines.map((l) => l.seq), [2, 3]);
});

test('a page\'s tag shortens the interval; an unreadable or absent tag leaves 2 seconds', () => {
  assert.equal(everySecondsOf('0.05'), 0.05);
  assert.equal(everySecondsOf(null), 2);
  assert.equal(everySecondsOf('0'), 2);
  assert.equal(everySecondsOf('soon'), 2);
});

test('a batch holds at most 50 lines; the rest go 2 seconds later', async () => {
  const { api, clock, lines } = make();
  lines.add('width', { width_px: 0 });
  await settle();
  for (let i = 1; i <= 60; i += 1) lines.add('width', { width_px: i });
  await clock.advance(2000);
  assert.equal(sent(api)[1].lines.length, 50);
  await clock.advance(2000);
  assert.equal(sent(api)[2].lines.length, 10);
});

test('a batch holds at most 65,536 bytes, and a line that alone would pass has its message cut further', async () => {
  const { api, clock, lines } = make();
  lines.add('width', { width_px: 0 });
  await settle();
  const big = 'x'.repeat(16_384);
  for (let i = 0; i < 6; i += 1) lines.add('message_sent', { target_origin: '*', message: big, cut: false });
  await clock.advance(2000);
  for (const body of sent(api)) assert.ok(new TextEncoder().encode(JSON.stringify(body)).length <= BATCH_BYTES);
  assert.equal(sent(api)[1].lines.length, 3);
  const huge = make();
  huge.lines.add('message_sent', { target_origin: '*', message: 'é'.repeat(40_000), cut: false });
  await settle();
  const [one] = sent(huge.api);
  assert.ok(new TextEncoder().encode(JSON.stringify(one)).length <= BATCH_BYTES);
  assert.equal(one.lines[0].cut, true);
});

test('each batch is sent once, whatever the answer', async () => {
  const { api, clock, lines } = make();
  api.script(LINES_PATH, { ok: false, dropped: true });
  lines.add('width', { width_px: 1 });
  await clock.advance(10_000);
  assert.equal(sent(api).length, 1);
});

test('more than 200 lines unsent: the newest are dropped and counted in the next batch', async () => {
  const { api, clock, lines } = make();
  api.script(LINES_PATH, 'hold');
  lines.add('width', { width_px: 0 });
  await settle();
  for (let i = 1; i <= HELD_MAX + 5; i += 1) lines.add('width', { width_px: i });
  api.held[0].resolve({ ok: true, status: 204, body: null });
  await clock.advance(2000);
  const second = sent(api)[1];
  assert.equal(second.dropped, 5);
  assert.equal(second.lines[0].seq, 2);
  await clock.advance(2000 * 10);
  assert.equal(sent(api).slice(2).every((b) => b.dropped === 0), true, 'counted once');
});

test('a message heard again and again just after itself is counted, not sent: the run\'s last carries the count', async () => {
  const { api, clock, lines } = make();
  lines.add('width', { width_px: 0 });
  await settle();
  const heard = (message) => lines.add('message_heard', { origin: 'https://cad.onshape.com', accepted: true, message, cut: false });
  heard('A');
  heard('A');
  heard('A');
  heard('A');
  heard('B');
  await clock.advance(2000);
  const kinds = sent(api)[1].lines.map((l) => [l.message, l.repeats]);
  assert.deepEqual(kinds, [['A', 0], ['A', 2], ['B', 0]]);
  assert.deepEqual(sent(api)[1].lines.map((l) => l.seq), [2, 3, 4], 'numbered as written');
});

test('a run still going when a batch is sent is written then', async () => {
  const { api, clock, lines } = make();
  lines.add('width', { width_px: 0 });
  await settle();
  for (let i = 0; i < 3; i += 1) lines.add('message_heard', { origin: 'o', accepted: true, message: 'A', cut: false });
  await clock.advance(2000);
  assert.deepEqual(sent(api)[1].lines.map((l) => l.repeats), [0, 1]);
});

test('flush sends what is held at once, ignoring the interval', async () => {
  const { api, lines } = make();
  lines.add('width', { width_px: 0 });
  await settle();
  lines.add('width', { width_px: 1 });
  lines.flush();
  await settle();
  assert.equal(sent(api).length, 2);
});
