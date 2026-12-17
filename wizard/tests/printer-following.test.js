// Following a delivery job (wizard/README-details.md, "By phase", phase 5 item 2; "Progress
// streams", "The printer, from phase 5"): followJob on a delivery job's stream, the first report
// of every opened stream and every asked answer taken as current whatever its sequence, asking
// every POLL_S on front.too_many_streams, and a 429 delivery.rate_limited to the page's own
// polling (the printer's status, the user's own delivery jobs, a delivery job's report) asked
// again after its Retry-After with nothing shown and no panel line. The fake front server is the
// Node fake with its printer's model, on the fake clock.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { followJob } from '../src/following.js';
import { POLL_S, RETRY_QUIET_S, RETRY_TOTAL_S } from '../src/page-constants.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer, events, example, steps } from './fakes/front_server.js';

const ID = 'j5b20e7c4';
const PATH = `/api/printer/deliveries/${ID}`;
const EVENTS = `${PATH}/events`;
const PRINTING = example('wizard-front/printer-delivery-printing.json').progress;
const at = (sequence, fields = {}) => ({ ...PRINTING, sequence, ...fields });

// (a front server of stage 1, whose pairing routes one test here calls)
function setUp() {
  const clock = new FakeClock();
  const server = new FakeFrontServer({ printersBefore: true });
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => 'g', random: () => 0.5 });
  const lines = [];
  api.board.subscribe((state) => lines.push(state.kind));
  const got = [];
  const refused = [];
  const follow = (mode) => followJob({
    api, clock, path: PATH, mode, random: () => 0.5, firstIsCurrent: true,
    onReport: (r) => got.push(r), onRefused: (r) => refused.push(r),
  });
  return { clock, server, api, lines, got, refused, follow };
}

test('a delivery job is followed on its stream, report by report, to its final report', async () => {
  const { clock, server, got, refused, follow } = setUp();
  server.setDelivery(ID, at(57));
  follow();
  await clock.advance(0);
  server.feedDelivery(ID, at(58, { percent: 39 }));
  server.feedDelivery(ID, { ...example('wizard-front/printer-delivery-done.json').progress, job: ID, sequence: 141 });
  await clock.advance(0);
  assert.deepEqual(got.map((r) => r.sequence), [57, 58, 141]);
  assert.deepEqual(refused, []);
  assert.equal(server.made('GET', EVENTS).length, 1);
});

test('after a restart the reopened stream\'s first report is taken as current, though its sequence is lower', async () => {
  const { clock, server, got, follow } = setUp();
  server.setDelivery(ID, at(57));
  follow();
  await clock.advance(0);
  server.restart({ sequence: 40 });
  await clock.advance(0);
  assert.equal(server.made('GET', EVENTS).length, 2, 'reopened at once');
  assert.equal(got.at(-1).sequence, 40);
  assert.equal(got.at(-1).percent, undefined, 'the figures left out until the next report');
  // within the stream, sequences rise again from the current one
  server.feedDelivery(ID, at(41));
  await clock.advance(0);
  assert.deepEqual(got.map((r) => r.sequence), [57, 40, 41]);
});

test('within one stream a report not above the last is ignored, the first one excepted', async () => {
  const { clock, server, got, follow } = setUp();
  const first = steps.stream([events.version(), events.progress(at(57))]);
  const second = steps.stream([events.version(), events.progress(at(12)), events.progress(at(12)), events.progress(at(11)), events.progress(at(13))]);
  server.script('GET', EVENTS, first, second);
  follow();
  await clock.advance(0);
  first.feed.send(events.progress(at(56)));
  await clock.advance(0);
  first.feed.end();
  await clock.advance(0);
  assert.deepEqual(got.map((r) => r.sequence), [57, 12, 13]);
});

test('a reopened stream whose first report is the one the page holds delivers nothing again, and is reopened after the waits', async () => {
  const { clock, server, got, follow } = setUp();
  const first = steps.stream([events.version(), events.progress(at(57))]);
  const same = steps.stream([events.version(), events.progress(at(57))], { end: true });
  server.script('GET', EVENTS, first, same);
  follow();
  await clock.advance(0);
  first.feed.end();
  await clock.advance(0);
  assert.deepEqual(got.map((r) => r.sequence), [57]);
  assert.equal(server.made('GET', EVENTS).length, 2);
  await clock.advance(999);
  assert.equal(server.made('GET', EVENTS).length, 2, 'not reopened before the first wait');
  await clock.advance(1);
  assert.equal(server.made('GET', EVENTS).length, 3);
});

test('a fifth stream refused front.too_many_streams is followed by asking every POLL_S, each answer taken as current', async () => {
  const { clock, server, got, refused, lines, follow } = setUp();
  server.setDelivery(ID, at(57));
  server.refuse('events', 'front.too_many_streams');
  const following = follow();
  await clock.advance(0);
  assert.equal(following.mode(), 'ask');
  assert.equal(server.made('GET', PATH).length, 1);
  await clock.advance(POLL_S * 1000 - 1);
  assert.equal(server.made('GET', PATH).length, 1);
  await clock.advance(1);
  assert.equal(server.made('GET', PATH).length, 2);
  server.restart({ sequence: 40 });
  await clock.advance(POLL_S * 1000);
  assert.deepEqual(got.map((r) => r.sequence), [57, 40]);
  assert.deepEqual(refused, []);
  assert.deepEqual(lines.filter((k) => k !== 'none'), []);
});

test('a 429 delivery.rate_limited to asking a delivery job\'s report is asked again after its Retry-After, shown nowhere', async () => {
  const { clock, server, got, refused, lines, api, follow } = setUp();
  server.setDelivery(ID, at(57));
  server.refuse('events', 'front.too_many_streams');
  server.refuse('delivery', 'delivery.rate_limited', { retryAfter: 45 });
  follow();
  await clock.advance(0);
  assert.equal(server.made('GET', PATH).length, 1);
  await clock.advance(45_000 - 1);
  assert.equal(server.made('GET', PATH).length, 1, 'not before the Retry-After');
  assert.equal(api.board.state().kind, 'none', 'no panel line past the 20 s of a failing request');
  await clock.advance(1);
  assert.equal(server.made('GET', PATH).length, 2);
  assert.deepEqual(got.map((r) => r.sequence), [57]);
  assert.deepEqual(refused, []);
  assert.deepEqual(lines.filter((k) => k !== 'none'), []);
});

for (const [kind, path] of [['status', '/api/printer'], ['mine', '/api/printer/mine'], ['delivery', PATH]]) {
  test(`a 429 delivery.rate_limited to ${path} waits for its Retry-After quietly, never counted toward the 300 s`, async () => {
    const { clock, server, api, lines } = setUp();
    server.setDelivery(ID, at(57));
    // seven refusals in a row, each asking for a minute: 420 s in all, past the 300 s of retrying
    for (let i = 0; i < 7; i += 1) server.refuse(kind, 'delivery.rate_limited', { retryAfter: 60 });
    let answer = null;
    api.get(path).then((a) => { answer = a; });
    await clock.advance(0);
    for (let i = 1; i <= 7; i += 1) {
      await clock.advance(60_000);
      assert.equal(server.made('GET', path).length, i + 1);
      assert.equal(api.board.state().kind, 'none');
    }
    assert.equal(answer.ok, true);
    assert.equal(answer.status, 200);
    assert.deepEqual(lines.filter((k) => k !== 'none'), []);
    assert.equal(api.pending(), 0);
  });
}

test('a Retry-After that cannot be read waits a second', async () => {
  const { clock, server, api } = setUp();
  server.script('GET', '/api/printer', steps.report(example('wizard-front/printer-rate-limited.json'), { status: 429, retryAfter: 'soon' }));
  api.get('/api/printer');
  await clock.advance(999);
  assert.equal(server.made('GET', '/api/printer').length, 1);
  await clock.advance(1);
  assert.equal(server.made('GET', '/api/printer').length, 2);
});

test('the same code to a send, a pairing, a cancel, a stop-following or an unpairing is the caller\'s, at once', async () => {
  const { clock, server, api } = setUp();
  server.setDelivery(ID, at(57));
  for (const [kind, method, path] of [['send', 'POST', '/api/printer/deliveries'], ['pair', 'POST', '/api/printer/pairing'],
    ['cancel', 'POST', `${PATH}/cancel`], ['stop_following', 'POST', `${PATH}/stop-following`], ['unpair', 'DELETE', '/api/printer/pairing']]) {
    server.refuse(kind, 'delivery.rate_limited', { retryAfter: 41 });
    const answer = api.request(method, path, { json: kind === 'pair' ? { code: 'b6mq dn77' } : { slice: '5e2b8c19' } });
    await clock.advance(0);
    const got = await answer;
    assert.equal(got.ok, false, kind);
    assert.equal(got.status, 429, kind);
    assert.equal(got.report.code, 'delivery.rate_limited', kind);
    assert.equal(server.made(method, path).length, 1, kind);
  }
});

test('a rate-limited poll stopped by its caller ends at once', async () => {
  const { clock, server, api } = setUp();
  server.refuse('status', 'delivery.rate_limited', { retryAfter: 60 });
  const controller = new AbortController();
  const answer = api.get('/api/printer', { signal: controller.signal });
  await clock.advance(1000);
  controller.abort();
  assert.deepEqual(await answer, { ok: false, stopped: true });
  await clock.advance(60_000);
  assert.equal(server.made('GET', '/api/printer').length, 1);
});

test('a rate-limited poll is an answer of the front server: a request waiting to retry is sent again at once, as for any answer', async () => {
  const { clock, server, api } = setUp();
  // the attempts at 0, 1, 2.4, 4.4, 7.2, 11.2 and 16.9 s fail; the next would be at 24.9 s
  server.script('GET', '/api/me', ...Array.from({ length: 7 }, () => steps.drop()));
  api.get('/api/me');
  await clock.advance(RETRY_QUIET_S * 1000);
  assert.equal(api.board.state().kind, 'slow');
  const before = server.made('GET', '/api/me').length;
  server.refuse('status', 'delivery.rate_limited', { retryAfter: 12 });
  api.get('/api/printer');
  await clock.advance(0);
  assert.equal(server.made('GET', '/api/me').length, before + 1);
  assert.equal(api.board.state().kind, 'none');
  assert.ok(RETRY_TOTAL_S > RETRY_QUIET_S);
});
