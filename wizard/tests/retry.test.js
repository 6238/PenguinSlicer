// Retrying, on the fake clock, with the fake front server dropping, holding or refusing answers
// (wizard/README-details.md, "Retrying"): quiet for 20 seconds, then the panel line in amber
// counting down to the next attempt, with Try now and Stop while that wait is longer than 15 s,
// then after 300 seconds (or Stop) the line in red with Try again.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { RETRY_FIRST_WAIT_S, RETRY_MAX_WAIT_S, RETRY_RATIO } from '../src/page-constants.js';
import { retryFirstWaitOf, retryWaitS, isQuietRetry, setRetryFirstWaitS, spendsOnshapeCall, windowOpensAt } from '../src/retry.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer, choosingExample, errorReport, example, steps } from './fakes/front_server.js';

const S = 1000;

function setUp({ random = () => 0.5, extraHeaders = null } = {}) {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  const api = createApi({ transport: server.transport, clock, version: 'v-page', currentGroup: () => 'g', random, extraHeaders });
  const lines = [];
  api.board.subscribe((state) => lines.push(state));
  return { clock, server, api, lines };
}

// The moments, in seconds since the clock started, at which `path` was asked for, to the
// millisecond (the waits are not whole seconds).
function moments(server, clock, method, path) {
  return server.made(method, path).map((r) => Math.round(r.atS * 1000) / 1000);
}

// The attempts of a request that fails every time, with no spread: a wait 1.414 times the one
// before it, from 1 s to 60 s, the last shortened to land at 300 s.
const ATTEMPTS = [0, 1, 2.414, 4.413, 7.241, 11.238, 16.891, 24.883, 36.185, 52.166, 74.763, 106.714, 151.894, 211.894, 271.894, 300];
const slow = (seconds, long = false) => ({ kind: 'slow', seconds, long });

function recordMoments(server, clock) {
  const receive = server.receive.bind(server);
  server.receive = (request) => {
    const promise = receive(request);
    server.requests[server.requests.length - 1].atS = (clock.elapsed) / S;
    return promise;
  };
}

function dropAll(server, method, path, count) {
  server.script(method, path, ...Array.from({ length: count }, () => steps.drop()));
}

test('the waits grow by 1.414 from 1 s to a ceiling of 60 s, each within its spread of a tenth', () => {
  // the policy's own list: 1, 1.4, 2, 2.8, 4, 5.7, 8, 11, 16, 23, 32, 45 seconds, then 60
  assert.equal(RETRY_RATIO, 1.414);
  assert.equal(RETRY_MAX_WAIT_S, 60);
  const policy = [1, 1.4, 2, 2.8, 4, 5.7, 8, 11, 16, 23, 32, 45, 60, 60, 60];
  policy.forEach((expected, i) => {
    const wait = retryWaitS(i, () => 0.5);
    assert.ok(Math.abs(wait - expected) <= expected * 0.03, `wait ${i}: ${wait}, the policy's ${expected}`);
    assert.ok(Math.abs(wait - Math.min(1.414 ** i, 60)) < 1e-6, `wait ${i}: ${wait}`);
  });
  assert.deepEqual([0, 4, 20].map((i) => retryWaitS(i, () => 0)), [0.9, 3.597826, 54]);
  assert.deepEqual([0, 4, 20].map((i) => retryWaitS(i, () => 1)), [1.1, 4.397343, 66]);
});

test('a first wait the page is given replaces the second, the waits growing from it to 60 s', () => {
  // The page's tag `penguinslicer-retry-first-wait-s`, written by the front server only when its
  // PENGUIN_RETRY_FIRST_WAIT_S is given (a joined run that waits on no real time).
  assert.equal(RETRY_FIRST_WAIT_S, 1);
  assert.equal(retryFirstWaitOf('0.05'), 0.05);
  assert.equal(retryFirstWaitOf('2'), 2);
  for (const content of [null, '', 'soon', '0', '-1', '1e3', ' 1']) {
    assert.equal(retryFirstWaitOf(content), RETRY_FIRST_WAIT_S, String(content));
  }
  setRetryFirstWaitS(0.05);
  try {
    assert.deepEqual([0, 1, 2, 30].map((i) => retryWaitS(i, () => 0.5)), [0.05, 0.0707, 0.09997, 60]);
  } finally {
    setRetryFirstWaitS(RETRY_FIRST_WAIT_S);
  }
  assert.equal(retryWaitS(0, () => 0.5), 1);
});

test('a request that fails once and succeeds on the attempt at 1 s shows nothing', async () => {
  const { clock, server, api, lines } = setUp();
  recordMoments(server, clock);
  server.script('GET', '/api/me', steps.drop());
  const result = api.get('/api/me');
  await clock.advance(1 * S);
  assert.equal((await result).ok, true);
  assert.deepEqual(moments(server, clock, 'GET', '/api/me'), [0, 1]);
  assert.deepEqual(lines.filter((l) => l.kind !== 'none'), []);
});

test('attempts fall at 1, 2.4, 4.4, 7.2 … 212, 272 s and a last one at 300 s, and none after', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  dropAll(server, 'GET', '/api/me', 100);
  api.get('/api/me');
  await clock.advance(600 * S);
  assert.deepEqual(moments(server, clock, 'GET', '/api/me'), ATTEMPTS);
});

test('from the attempt at 272 s the line counts down to the last attempt at 300 s, and Try now makes it', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  dropAll(server, 'GET', '/api/me', 100);
  api.get('/api/me');
  await clock.advanceTo(280 * S);
  assert.deepEqual(api.board.state(), slow(20, true));
  await clock.advanceTo(299 * S);
  assert.deepEqual(api.board.state(), slow(1, true));
  api.board.tryNow();
  await clock.advance(0);
  assert.deepEqual(moments(server, clock, 'GET', '/api/me').slice(-2), [271.894, 299]);
});

test('Try now at 280 s makes an attempt at once, and the line then counts down to 300 s', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  dropAll(server, 'GET', '/api/me', 100);
  api.get('/api/me');
  await clock.advanceTo(280 * S);
  api.board.tryNow();
  await clock.advance(0);
  assert.deepEqual(moments(server, clock, 'GET', '/api/me').slice(-2), [271.894, 280]);
  assert.deepEqual(api.board.state(), slow(20, true));
  await clock.advanceTo(300 * S);
  assert.deepEqual(moments(server, clock, 'GET', '/api/me').slice(-1), [300]);
  assert.deepEqual(api.board.state(), { kind: 'unreachable' });
});

test('a Retry-After that reaches past 300 s leaves no attempt to count down to: the red line and Try again', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  server.script('GET', '/api/me', steps.report(errorReport('front.too_many_requests'), { retryAfter: 400 }));
  const result = api.get('/api/me');
  await clock.advanceTo(19.9 * S);
  assert.deepEqual(api.board.state(), { kind: 'none' });
  await clock.advanceTo(30 * S);
  assert.deepEqual(api.board.state(), { kind: 'unreachable' });
  assert.equal(server.made('GET', '/api/me').length, 1);
  api.board.tryAgain();
  assert.equal((await result).ok, true);
  assert.deepEqual(moments(server, clock, 'GET', '/api/me'), [0, 30]);
});

test('Try now never wakes a request past its 300 s: only Try again does', async () => {
  const { clock, server, api } = setUp();
  dropAll(server, 'GET', '/api/me', 100);
  api.get('/api/me');
  await clock.advanceTo(400 * S);
  const before = server.made('GET', '/api/me').length;
  api.board.tryNow();
  await clock.advance(0);
  assert.equal(server.made('GET', '/api/me').length, before);
  assert.deepEqual(api.board.state(), { kind: 'unreachable' });
});

test('Try again while the attempt at 300 s is still being made sends the request again when that attempt fails', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  server.script('GET', '/api/me', ...Array.from({ length: 15 }, () => steps.drop()), steps.hold());
  const result = api.get('/api/me');
  await clock.advanceTo(305 * S);
  assert.equal(server.made('GET', '/api/me').length, 16);
  assert.deepEqual(api.board.state(), { kind: 'unreachable' });
  api.board.tryAgain();
  await clock.advanceTo(315 * S);              // the attempt at 300 s times out at 315 s
  assert.equal((await result).ok, true);
  assert.deepEqual(moments(server, clock, 'GET', '/api/me').slice(-2), [300, 315]);
});

test('Try again pressed while a request is still within its 300 s leaves that request\'s count alone', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  dropAll(server, 'GET', '/api/me', 100);
  api.get('/api/me');
  await clock.advanceTo(100 * S);
  api.board.tryAgain();
  await clock.advanceTo(400 * S);
  assert.equal(server.made('GET', '/api/me').length, 16);
  assert.equal(moments(server, clock, 'GET', '/api/me').at(-1), 300);
  assert.deepEqual(api.board.state(), { kind: 'unreachable' });
});

test('with the spread, the waits stay within a tenth of 1, 1.4, 2 … 60 s', async () => {
  let n = 0;
  const { clock, server, api } = setUp({ random: () => [0, 1][(n += 1) % 2] });
  recordMoments(server, clock);
  dropAll(server, 'GET', '/api/me', 100);
  api.get('/api/me');
  await clock.advance(600 * S);
  const at = moments(server, clock, 'GET', '/api/me');
  // the last attempt is at 300 s itself, its wait shortened to reach it
  assert.equal(at[at.length - 1], 300);
  const waits = at.slice(1, -1).map((t, i) => t - at[i]);
  const plain = (i) => Math.min(1.414 ** i, 60);
  assert.ok(waits.length >= 13);
  // the moments are to the millisecond: a wait is within its tenth and that rounding
  waits.forEach((w, i) => assert.ok(Math.abs(w - plain(i)) <= plain(i) * 0.1 + 0.002, `wait ${i}: ${w}`));
  assert.ok(waits.some((w, i) => w !== plain(i)), 'the spread changed no wait');
  assert.ok(at[at.length - 1] <= 300);
});

test('at 19.9 s the line is empty; at 20 s it is amber, counting down to the attempt at 24.9 s', async () => {
  const { clock, server, api } = setUp();
  dropAll(server, 'GET', '/api/me', 100);
  api.get('/api/me');
  await clock.advanceTo(19.9 * S);
  assert.deepEqual(api.board.state(), { kind: 'none' });
  await clock.advanceTo(20 * S);
  assert.deepEqual(api.board.state(), slow(5));
  for (let s = 21; s <= 24; s += 1) {
    await clock.advanceTo(s * S);
    assert.deepEqual(api.board.state(), slow(25 - s), `at ${s} s`);
  }
  await clock.advanceTo(25 * S);
  assert.deepEqual(api.board.state(), slow(12));
});

test('the countdown is told to the line each second as the clock moves', async () => {
  const { clock, server, api, lines } = setUp();
  dropAll(server, 'GET', '/api/me', 100);
  api.get('/api/me');
  await clock.advanceTo(24 * S);
  assert.deepEqual(lines.filter((l) => l.kind === 'slow').map((l) => l.seconds), [5, 4, 3, 2, 1]);
});

test('the line offers Try now and Stop only while the wait before the next attempt is longer than 15 s', async () => {
  const { clock, server, api } = setUp();
  dropAll(server, 'GET', '/api/me', 100);
  api.get('/api/me');
  // the wait from 24.9 s to 36.2 s is 11.3 s; from 36.2 s to 52.2 s it is 16 s
  await clock.advanceTo(30 * S);
  assert.deepEqual(api.board.state(), slow(7));
  await clock.advanceTo(37 * S);
  assert.deepEqual(api.board.state(), slow(16, true));
  await clock.advanceTo(51 * S);
  assert.deepEqual(api.board.state(), slow(2, true), 'the links stay while the countdown passes under 15');
});

test('at 300 s the line is red; Try again attempts at once and starts the 300 s afresh', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  dropAll(server, 'GET', '/api/me', 100);
  const result = api.get('/api/me');
  await clock.advanceTo(299.9 * S);
  assert.equal(api.board.state().kind, 'slow');
  await clock.advanceTo(300 * S);
  assert.deepEqual(api.board.state(), { kind: 'unreachable' });
  await clock.advanceTo(400 * S);
  assert.equal(server.made('GET', '/api/me').length, 16);

  api.board.tryAgain();
  await clock.advance(0);
  assert.deepEqual(moments(server, clock, 'GET', '/api/me').slice(16), [400]);
  assert.deepEqual(api.board.state(), { kind: 'none' });
  await clock.advanceTo(419.9 * S);
  assert.deepEqual(api.board.state(), { kind: 'none' });
  await clock.advanceTo(420 * S);
  assert.equal(api.board.state().kind, 'slow');

  server.scripts = [];
  await clock.advanceTo(431 * S);
  assert.equal((await result).ok, true);
  assert.deepEqual(api.board.state(), { kind: 'none' });
});

test('Try now attempts at once and does not restart the count', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  dropAll(server, 'GET', '/api/me', 100);
  api.get('/api/me');
  await clock.advanceTo(22 * S);
  api.board.tryNow();
  await clock.advance(0);
  assert.deepEqual(moments(server, clock, 'GET', '/api/me'), [...ATTEMPTS.slice(0, 7), 22]);
  // the count still runs from the first failure, and the next wait follows on: 11.3 s
  assert.deepEqual(api.board.state(), slow(12));
  await clock.advanceTo(34 * S);
  assert.deepEqual(moments(server, clock, 'GET', '/api/me').slice(-1), [33.302]);
  await clock.advanceTo(300 * S);
  assert.equal(api.board.state().kind, 'unreachable');
});

test('Stop ends the retries of everything waiting: the red line with Try again at once, as after 300 s', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  dropAll(server, 'GET', '/api/me', 100);
  dropAll(server, 'GET', '/api/configuration', 100);
  const me = api.get('/api/me');
  await clock.advanceTo(10 * S);
  api.get('/api/configuration');
  await clock.advanceTo(40 * S);
  assert.deepEqual(api.board.state(), slow(13, true));
  const made = server.requests.length;
  api.board.stopWaiting();
  await clock.advance(0);
  assert.deepEqual(api.board.state(), { kind: 'unreachable' });
  // nothing more is sent, by the waits or by another request's answer
  await api.get('/api/settings-table');
  await clock.advanceTo(600 * S);
  assert.equal(server.requests.length, made + 1);
  assert.deepEqual(api.board.state(), { kind: 'unreachable' });
  // Try again sends each again at once, its count afresh
  server.scripts = [];
  api.board.tryAgain();
  assert.equal((await me).ok, true);
  assert.deepEqual(moments(server, clock, 'GET', '/api/me').slice(-1), [600]);
  assert.deepEqual(moments(server, clock, 'GET', '/api/configuration').slice(-1), [600]);
  assert.deepEqual(api.board.state(), { kind: 'none' });
});

test('Stop pressed while another request\'s attempt is being made stops that one when its attempt fails', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  dropAll(server, 'GET', '/api/me', 100);
  api.get('/api/me');
  await clock.advanceTo(39 * S);
  server.script('GET', '/api/configuration', steps.drop(), steps.hold());
  api.get('/api/configuration');
  await clock.advanceTo(40.5 * S);                  // failed at 39 s; its attempt at 40 s is held
  assert.deepEqual(moments(server, clock, 'GET', '/api/configuration'), [39, 40]);
  api.board.stopWaiting();
  await clock.advanceTo(55 * S);                    // the held attempt times out at 55 s
  await clock.advanceTo(200 * S);
  assert.deepEqual(moments(server, clock, 'GET', '/api/configuration'), [39, 40]);
  assert.deepEqual(api.board.state(), { kind: 'unreachable' });
});

test('Retry-After: 7 holds the next attempt for 7 s', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  server.script('POST', '/api/parts', steps.report(errorReport('front.too_many_requests'), { retryAfter: 7 }));
  const result = api.post('/api/parts', { bytes: new Uint8Array(4), upload: true });
  await clock.advanceTo(6.9 * S);
  assert.equal(server.made('POST', '/api/parts').length, 1);
  await clock.advanceTo(7 * S);
  assert.equal((await result).ok, true);
  assert.deepEqual(moments(server, clock, 'POST', '/api/parts'), [0, 7]);
});

for (const code of ['front.slice_unreachable', 'front.state_bucket_unreachable', 'front.onshape_unreachable', 'front.too_many_requests', 'front.unexpected']) {
  test(`${code} is retried quietly`, async () => {
    const { clock, server, api } = setUp();
    server.script('GET', '/api/configuration', steps.report(errorReport(code)));
    const result = api.get('/api/configuration');
    await clock.advance(1 * S);
    assert.equal((await result).ok, true);
    assert.equal(server.requests.length, 2);
  });
}

test('an answer without the front server\'s version is retried quietly', async () => {
  const { clock, server, api } = setUp();
  server.script('GET', '/api/me', steps.noVersion(502), steps.noVersion(200, '{"user": {}}'));
  const result = api.get('/api/me');
  await clock.advance(3 * S);
  assert.equal((await result).ok, true);
  assert.equal(server.requests.length, 3);
});

for (const [name, report, status] of [
  ['slice.busy', errorReport('slice.busy', { retryable: true }), 503],
  ['a refusal of printer delivery', errorReport('delivery.printer_busy', { retryable: true }), 409],
  ['a code the page does not know', errorReport('front.something_new', { retryable: true }), 503],
  ['slice.stopping, which has a rule of its own', errorReport('slice.stopping', { retryable: true }), 503],
]) {
  test(`${name} is given to the caller at once and not retried`, async () => {
    const { clock, server, api } = setUp();
    server.script('POST', '/api/slices', steps.report(report, { status }));
    const result = await api.post('/api/slices', { json: {} });
    assert.deepEqual(result, { ok: false, status, report });
    await clock.advance(600 * S);
    assert.equal(server.requests.length, 1);
    assert.equal(api.board.state().kind, 'none');
  });
}

test('an attempt with no answer in 15 s counts as failed, and an upload\'s in 60 s', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  server.script('GET', '/api/me', steps.hold());
  server.script('POST', '/api/parts', steps.hold());
  const me = api.get('/api/me');
  const part = api.post('/api/parts', { bytes: new Uint8Array(4), upload: true });
  await clock.advanceTo(14.9 * S);
  assert.equal(server.requests.length, 2);
  await clock.advanceTo(16 * S);
  assert.equal((await me).ok, true);
  assert.deepEqual(moments(server, clock, 'GET', '/api/me'), [0, 16]);
  await clock.advanceTo(59.9 * S);
  assert.equal(server.made('POST', '/api/parts').length, 1);
  await clock.advanceTo(61 * S);
  assert.equal((await part).ok, true);
  assert.deepEqual(moments(server, clock, 'POST', '/api/parts'), [0, 61]);
});

test('the 15 s of an attempt cover its body: a body that stalls after the headers counts as failed', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  server.script('GET', '/api/me', steps.stallBody());
  const result = api.get('/api/me');
  await clock.advanceTo(15.9 * S);
  assert.deepEqual(moments(server, clock, 'GET', '/api/me'), [0]);
  await clock.advanceTo(16 * S);
  assert.deepEqual(moments(server, clock, 'GET', '/api/me'), [0, 16]);
  assert.equal((await result).ok, true);
});

test('an upload\'s 60 s cover its body too', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  server.script('POST', '/api/parts', steps.stallBody(201));
  const result = api.post('/api/parts', { bytes: new Uint8Array(4), upload: true });
  await clock.advanceTo(60.9 * S);
  assert.equal(server.made('POST', '/api/parts').length, 1);
  await clock.advanceTo(61 * S);
  assert.equal((await result).ok, true);
  assert.deepEqual(moments(server, clock, 'POST', '/api/parts'), [0, 61]);
});

test('a sliced file whose bytes stall after the headers counts as failed at 15 s', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  server.script('GET', '/api/slices/3f9a1c2b/file', steps.stallBody(),
    { kind: 'answer', status: 200, body: 'G1 X0', headers: { 'Content-Type': 'application/octet-stream' } });
  const result = api.get('/api/slices/3f9a1c2b/file', { expect: 'bytes' });
  await clock.advanceTo(15.9 * S);
  assert.deepEqual(moments(server, clock, 'GET', '/api/slices/3f9a1c2b/file'), [0]);
  await clock.advanceTo(16 * S);
  assert.deepEqual(moments(server, clock, 'GET', '/api/slices/3f9a1c2b/file'), [0, 16]);
  assert.equal((await result).ok, true);
});

test('a large sliced file that keeps arriving is read to its end, however long it takes', async () => {
  const { clock, server, api } = setUp();
  const chunks = Array.from({ length: 12 }, (_, i) => `G1 X${i}\n`);
  const body = steps.trickle(200, chunks);
  server.script('GET', '/api/slices/3f9a1c2b/file', body);
  const result = api.get('/api/slices/3f9a1c2b/file', { expect: 'bytes' });
  for (let i = 0; i < chunks.length; i += 1) {   // a part every 14 s: 168 s for the whole body
    await clock.advance(14 * S);
    body.trickle.next();
  }
  await clock.advance(0);
  const answer = await result;
  assert.equal(answer.ok, true);
  assert.equal(new TextDecoder().decode(answer.body), chunks.join(''));
  assert.equal(server.requests.length, 1);
  assert.deepEqual(api.board.state(), { kind: 'none' });
});

test('a body that stops arriving counts as failed 15 s after its last bytes, not after its first', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  const body = steps.trickle(200, ['G1 X0\n', 'G1 X1\n']);
  server.script('GET', '/api/slices/3f9a1c2b/file', body,
    { kind: 'answer', status: 200, body: 'G1 X0', headers: { 'Content-Type': 'application/octet-stream' } });
  const result = api.get('/api/slices/3f9a1c2b/file', { expect: 'bytes' });
  await clock.advanceTo(10 * S);
  body.trickle.next();                             // bytes at 10 s, then nothing more
  await clock.advanceTo(24.9 * S);
  assert.deepEqual(moments(server, clock, 'GET', '/api/slices/3f9a1c2b/file'), [0]);
  await clock.advanceTo(26 * S);
  assert.deepEqual(moments(server, clock, 'GET', '/api/slices/3f9a1c2b/file'), [0, 26]);
  assert.equal((await result).ok, true);
});

test('the attempt\'s 15 s start afresh when the headers arrive: late headers, then a late first part, are one attempt', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  const body = steps.trickle(200, ['G1 X0\n', 'G1 X1\n']);
  server.script('GET', '/api/slices/3f9a1c2b/file', steps.hold());
  const result = api.get('/api/slices/3f9a1c2b/file', { expect: 'bytes' });
  const record = await server.arrived(1);
  await clock.advanceTo(10 * S);
  record.held.release(body);                       // the headers at 10 s: 5 s left of the first 15
  await clock.advanceTo(22 * S);
  body.trickle.next();                             // the first bytes 12 s after the headers
  await clock.advanceTo(23 * S);
  body.trickle.next();
  await clock.advance(0);
  const answer = await result;
  assert.equal(answer.ok, true);
  assert.equal(new TextDecoder().decode(answer.body), 'G1 X0\nG1 X1\n');
  assert.deepEqual(moments(server, clock, 'GET', '/api/slices/3f9a1c2b/file'), [0]);
});

test('a JSON body that keeps arriving is read to its end too', async () => {
  const { clock, server, api } = setUp();
  const text = JSON.stringify(example('wizard-front/me.json'));
  const body = steps.trickle(200, [text.slice(0, 10), text.slice(10)], 'application/json');
  server.script('GET', '/api/me', body);
  const result = api.get('/api/me');
  await clock.advance(14 * S);
  body.trickle.next();
  await clock.advance(14 * S);
  body.trickle.next();
  await clock.advance(0);
  assert.deepEqual(await result, { ok: true, status: 200, body: example('wizard-front/me.json') });
  assert.equal(server.requests.length, 1);
});

test('a body cut off partway, as by a restart, is a quiet retry and not the wizard\'s bad answer', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  server.script('GET', '/api/me', steps.cutBody(), steps.cutBody(500));
  const result = api.get('/api/me');
  await clock.advanceTo(3 * S);
  assert.deepEqual(await result, { ok: true, status: 200, body: choosingExample('wizard-front/me.json') });
  assert.deepEqual(moments(server, clock, 'GET', '/api/me'), [0, 1, 2.414]);
});

test('a sliced file whose bytes are cut off partway is retried quietly', async () => {
  const { clock, server, api } = setUp();
  server.script('GET', '/api/slices/3f9a1c2b/file', steps.cutBody(),
    { kind: 'answer', status: 200, body: 'G1 X0', headers: { 'Content-Type': 'application/octet-stream' } });
  const result = api.get('/api/slices/3f9a1c2b/file', { expect: 'bytes' });
  await clock.advance(1 * S);
  assert.equal(new TextDecoder().decode((await result).body), 'G1 X0');
  assert.equal(server.requests.length, 2);
});

test('a Retry-After given as an HTTP date holds the next attempt until that moment', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  const at = new Date(clock.now() + 9 * S).toUTCString();
  server.script('GET', '/api/me', steps.report(errorReport('front.too_many_requests'), { retryAfter: at }));
  const result = api.get('/api/me');
  await clock.advanceTo(8.9 * S);
  assert.equal(server.made('GET', '/api/me').length, 1);
  await clock.advanceTo(9 * S);
  assert.equal((await result).ok, true);
  assert.deepEqual(moments(server, clock, 'GET', '/api/me'), [0, 9]);
});

test('a Retry-After that cannot be read is ignored, and the plain wait holds', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  server.script('GET', '/api/me', steps.report(errorReport('front.too_many_requests'), { retryAfter: 'soon' }));
  const result = api.get('/api/me');
  await clock.advance(1 * S);
  assert.equal((await result).ok, true);
  assert.deepEqual(moments(server, clock, 'GET', '/api/me'), [0, 1]);
});

test('while the attempt is being made the line says the browser is retrying now', async () => {
  const { clock, server, api } = setUp();
  server.script('GET', '/api/me', ...Array.from({ length: 7 }, () => steps.drop()), steps.hold());
  api.get('/api/me');
  await clock.advanceTo(31 * S);                    // the attempt at 24.9 s is held
  assert.deepEqual(api.board.state(), slow(0));
});

test('a row learns its request is slow at 4 s and not at 3.9 s', async () => {
  const { clock, server, api } = setUp();
  dropAll(server, 'POST', '/api/parts', 3);
  let slow = 0;
  api.post('/api/parts', { bytes: new Uint8Array(4), upload: true, onSlow: () => { slow += 1; } });
  await clock.advanceTo(3.9 * S);
  assert.equal(slow, 0);
  await clock.advanceTo(4 * S);
  assert.equal(slow, 1);
  await clock.advanceTo(10 * S);
  assert.equal(slow, 1);
});

test('a request answered before 4 s never tells its row it is slow', async () => {
  const { clock, server, api } = setUp();
  server.script('POST', '/api/parts', steps.drop());
  let slow = 0;
  const result = api.post('/api/parts', { bytes: new Uint8Array(4), upload: true, onSlow: () => { slow += 1; } });
  await clock.advanceTo(10 * S);
  assert.equal((await result).ok, true);
  assert.equal(slow, 0);
});

test('after 300 s the request is kept, not dropped, and Try again sends it again', async () => {
  const { clock, server, api } = setUp();
  dropAll(server, 'POST', '/api/parts', 16);
  let settled = false;
  const result = api.post('/api/parts', { bytes: new Uint8Array(4), upload: true });
  result.then(() => { settled = true; });
  await clock.advanceTo(900 * S);
  assert.equal(settled, false);
  assert.equal(api.pending(), 1);
  api.board.tryAgain();
  assert.equal((await result).ok, true);
});

test('the line goes the moment any request of the page is answered', async () => {
  const { clock, server, api, lines } = setUp();
  dropAll(server, 'GET', '/api/configuration', 100);
  api.get('/api/configuration');
  await clock.advanceTo(25 * S);
  assert.equal(api.board.state().kind, 'slow');
  const before = lines.length;
  let atAnswer = null;
  server.script('GET', '/api/me', steps.hold());
  const n = server.requests.length + 1;
  const me = api.get('/api/me');
  const record = await server.arrived(n);
  api.board.subscribe((state) => { if (atAnswer === null) atAnswer = state; });
  record.held.release();
  await me;
  assert.deepEqual(atAnswer, { kind: 'none' });
  assert.deepEqual(lines[before], { kind: 'none' });
});

test('a request still failing after another is answered brings the line back at its next failure', async () => {
  const { clock, server, api } = setUp();
  dropAll(server, 'GET', '/api/configuration', 100);
  api.get('/api/configuration');
  await clock.advanceTo(25 * S);
  await api.get('/api/me');
  await clock.advance(0);
  // /api/configuration was sent again at once, failed again, and its count still runs from 0 s
  assert.equal(api.board.state().kind, 'slow');
});

test('an answer to another request sends a waiting request again at once', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  server.script('GET', '/api/configuration', ...Array.from({ length: 7 }, () => steps.drop()));
  const configuration = api.get('/api/configuration');
  await clock.advanceTo(20 * S);
  await api.get('/api/me');
  await clock.advance(0);
  assert.equal((await configuration).ok, true);
  assert.deepEqual(moments(server, clock, 'GET', '/api/configuration'), [...ATTEMPTS.slice(0, 7), 20]);
});

test('another request\'s answer wakes a waiting request once in its life, and never after', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  dropAll(server, 'GET', '/api/configuration', 100);
  api.get('/api/configuration');
  await clock.advanceTo(20 * S);
  for (let s = 20; s <= 30; s += 1) {
    await clock.advanceTo(s * S);
    await api.get('/api/me');
  }
  await clock.advanceTo(32 * S);
  // woken at 20 s, then only its own waits: 20 + 11.3 = 31.3
  assert.deepEqual(moments(server, clock, 'GET', '/api/configuration'), [...ATTEMPTS.slice(0, 7), 20, 31.302]);
  // a wake used, the line no longer goes at another's answer
  assert.equal(api.board.state().kind, 'slow');
  // nor after Try again, which starts its count afresh but not its life
  await clock.advanceTo(400 * S);
  api.board.tryAgain();
  await clock.advanceTo(400.5 * S);
  const before = server.made('GET', '/api/configuration').length;
  await api.get('/api/me');
  await clock.advance(0);
  assert.equal(server.made('GET', '/api/configuration').length, before);
});

test('a request stopped at 300 s is not woken by another request\'s answer, and the red line stays', async () => {
  const { clock, server, api } = setUp();
  dropAll(server, 'GET', '/api/configuration', 100);
  api.get('/api/configuration');
  await clock.advanceTo(310 * S);
  const before = server.made('GET', '/api/configuration').length;
  await api.get('/api/me');
  await clock.advanceTo(400 * S);
  assert.equal(server.made('GET', '/api/configuration').length, before);
  assert.deepEqual(api.board.state(), { kind: 'unreachable' });
});

test('the line shows the countdown of the request that failed earliest', async () => {
  const { clock, server, api } = setUp();
  dropAll(server, 'GET', '/api/me', 100);
  dropAll(server, 'GET', '/api/configuration', 100);
  api.get('/api/me');
  await clock.advanceTo(10 * S);
  api.get('/api/configuration');
  await clock.advanceTo(20 * S);
  // /api/me failed at 0 and next tries at 24.9; /api/configuration failed at 10 and tries at 26.9
  assert.deepEqual(api.board.state(), slow(5));
  await clock.advanceTo(300 * S);
  assert.deepEqual(api.board.state(), { kind: 'unreachable' });
});

// ---- Rule 8: no sequence is fast for long, whatever else happens on the page

// The most attempts a list of moments (in seconds) holds in any 60 s.
function mostInAMinute(at) {
  let most = 0;
  for (let i = 0; i < at.length; i += 1) most = Math.max(most, at.filter((t) => t >= at[i] && t < at[i] + 60).length);
  return most;
}

test('a failing request makes at most 12 attempts in any 60 s, with others answered every second and Try now and Try again pressed every second', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  server.script('GET', '/api/configuration', ...Array.from({ length: 2000 }, () => steps.report(errorReport('front.unexpected'))));
  api.get('/api/configuration');
  const everySecond = () => {
    api.post('/api/onshape/lines', { json: { lines: [] }, once: true });
    api.board.tryNow();
    api.board.tryAgain();
    clock.after(1 * S, everySecond);
  };
  clock.after(1 * S, everySecond);
  await clock.advance(1200 * S);
  const at = moments(server, clock, 'GET', '/api/configuration');
  assert.ok(at.length > 12);
  assert.ok(mostInAMinute(at) <= 12, `${mostInAMinute(at)} attempts in one minute`);
});

test('the window of 12 attempts in 60 s', () => {
  const at = (seconds) => seconds * S;
  assert.equal(windowOpensAt([], at(5)), at(5));
  const eleven = Array.from({ length: 11 }, (_, i) => at(i));
  assert.equal(windowOpensAt(eleven, at(11)), at(11));
  const twelve = [...eleven, at(11)];
  assert.equal(windowOpensAt(twelve, at(12)), at(60), 'the oldest of the twelve leaves the window at 60 s');
  assert.equal(windowOpensAt(twelve, at(70)), at(70));
});

// The record of the loop of Sun 2026-12-06 (docs/orchestration/phase-4/records/retry-audit.md):
// a pick answered onshape.unreachable while the page's lines are answered every 2 s was sent again
// about every 2 s for as long as the panel was open.
test('a pick failing with onshape.unreachable while the page\'s lines are answered every 2 s is not sent again every 2 s', async () => {
  const { clock, server, api } = setUp();
  server.script('POST', '/api/onshape/parts', ...Array.from({ length: 500 }, () => steps.report(errorReport('onshape.unreachable'), { status: 503 })));
  const pick = api.post('/api/onshape/parts', { json: {}, expect: 'bytes', timeoutS: 90 });
  // the page's lines, as open-lines.js sends them every 2 s
  const sendLines = () => { api.post('/api/onshape/lines', { json: { lines: [] }, once: true, keepalive: true }); clock.after(2 * S, sendLines); };
  clock.after(2 * S, sendLines);
  await clock.advance(120 * S);
  const attempts = server.made('POST', '/api/onshape/parts').length;
  assert.ok(attempts <= 3, `${attempts} attempts in 120 s`);
  const answer = await pick;
  assert.equal(answer.ok, false);
  assert.equal(answer.report.code, 'onshape.unreachable');
});

test('a failing pick, with other requests answered every second, makes at most three attempts in all', async () => {
  const { clock, server, api } = setUp();
  recordMoments(server, clock);
  server.script('POST', '/api/onshape/parts', ...Array.from({ length: 500 }, () => steps.report(errorReport('onshape.unreachable'), { status: 503 })));
  api.post('/api/onshape/parts', { json: {}, expect: 'bytes', timeoutS: 90 });
  const everySecond = () => { api.post('/api/onshape/lines', { json: { lines: [] }, once: true }); clock.after(1 * S, everySecond); };
  clock.after(1 * S, everySecond);
  await clock.advance(1200 * S);
  const at = moments(server, clock, 'POST', '/api/onshape/parts');
  assert.ok(at.length <= 3, `${at.length} attempts`);
  assert.ok(mostInAMinute(at) <= 12);
});

for (const retryAfter of [1, undefined]) {
  test(`the paused printer poll answered delivery.rate_limited with Retry-After ${retryAfter} keeps to 12 asks in any 60 s`, async () => {
    const { clock, server, api } = setUp();
    recordMoments(server, clock);
    server.script('GET', '/api/printer', ...Array.from({ length: 400 }, () => steps.report(errorReport('delivery.rate_limited'), { status: 429, retryAfter })));
    api.get('/api/printer');
    await clock.advance(300 * S);
    const at = moments(server, clock, 'GET', '/api/printer');
    assert.ok(at.length >= 12, `${at.length} asks`);
    assert.ok(mostInAMinute(at) <= 12, `${mostInAMinute(at)} in a minute`);
    assert.deepEqual(api.board.state(), { kind: 'none' });
  });
}

// ---- Rule 5: a request that spends a call to Onshape is tried at most three times

test('which requests spend a call to Onshape: a pick, and /api/me from the panel', () => {
  assert.equal(spendsOnshapeCall('POST', '/api/onshape/parts', {}), true);
  // the panel's /api/me may have the front server renew the tokens at Onshape's token address
  assert.equal(spendsOnshapeCall('GET', '/api/me', { 'X-PenguinSlicer-In': 'onshape' }), true);
  assert.equal(spendsOnshapeCall('GET', '/api/me?x=1', { 'X-PenguinSlicer-In': 'onshape' }), true);
  assert.equal(spendsOnshapeCall('GET', '/api/configuration', { 'X-PenguinSlicer-In': 'onshape' }), false);
  assert.equal(spendsOnshapeCall('GET', '/api/me', {}), false);
  assert.equal(spendsOnshapeCall('POST', '/api/onshape/lines', {}), false);
});

for (const [code, status] of [['onshape.unreachable', 503], ['onshape.asked_too_often', 429], ['front.onshape_unreachable', 503], ['front.sign_in_renewing', 503]]) {
  test(`a pick answered ${code} three times fails with that answer, and is not sent a fourth time`, async () => {
    const { clock, server, api } = setUp();
    const report = errorReport(code);
    server.script('POST', '/api/onshape/parts', ...Array.from({ length: 10 }, () => steps.report(report, { status })));
    const answer = api.post('/api/onshape/parts', { json: {}, expect: 'bytes' });
    await clock.advance(600 * S);
    assert.deepEqual(await answer, { ok: false, status, report, triesSpent: true });
    assert.equal(server.made('POST', '/api/onshape/parts').length, 3);
    assert.deepEqual(api.board.state(), { kind: 'none' });
    assert.equal(api.pending(), 0);
  });
}

test('a pick answered onshape.still_reading is sent again quietly, never counted among its three tries', async () => {
  const { clock, server, api } = setUp();
  const reading = errorReport('onshape.still_reading', { retryable: true });
  server.script('POST', '/api/onshape/parts', ...Array.from({ length: 5 }, () => steps.report(reading, { status: 503, retryAfter: 1 })),
    steps.answer(200, {}));
  const answer = api.post('/api/onshape/parts', { json: {}, expect: 'bytes' });
  await clock.advance(120 * S);
  assert.equal((await answer).ok, true);
  assert.equal(server.made('POST', '/api/onshape/parts').length, 6);
});

test('a pick\'s attempts with no answer do not count toward its three tries', async () => {
  const { clock, server, api } = setUp();
  server.script('POST', '/api/onshape/parts', steps.drop(), steps.drop(), steps.report(errorReport('onshape.unreachable'), { status: 503 }),
    steps.report(errorReport('onshape.unreachable'), { status: 503 }));
  const answer = api.post('/api/onshape/parts', { json: {}, expect: 'bytes' });
  await clock.advance(60 * S);
  assert.equal((await answer).ok, true);
  assert.equal(server.made('POST', '/api/onshape/parts').length, 5);
});

test('a tab\'s /api/me answered front.onshape_unreachable goes on past three tries', async () => {
  const plain = setUp();
  plain.server.script('GET', '/api/me', ...Array.from({ length: 10 }, () => steps.report(errorReport('front.onshape_unreachable'))));
  const unnamed = plain.api.get('/api/me');
  await plain.clock.advance(120 * S);
  assert.equal((await unnamed).ok, true);
  assert.equal(plain.server.made('GET', '/api/me').length, 11);
});

// A deploy's overlap of choosing a printer: a front server of before refuses a configuration its
// cookie does not hold, a printer connector moved and a send for a printer of another
// configuration than the sliced file's. Each waits for the page's own front server.
test('an older server\'s refusals', async () => {
  for (const [method, path, code, older] of [
    ['GET', '/api/printers?configurations=all', 'front.group_not_allowed', true],
    ['POST', '/api/parts', 'front.group_not_allowed', true],
    ['PATCH', '/api/printer/connectors/c1', 'front.bad_request', true],
    ['POST', '/api/printer/deliveries', 'front.slice_unknown', true],
    ['PATCH', '/api/printer/printers/p1', 'front.bad_request', false],
    ['DELETE', '/api/printer/connectors/c1', 'front.bad_request', false],
    ['GET', '/api/slices/s1', 'front.slice_unknown', false],
  ]) {
    for (const before of [true, false]) {
      const clock = new FakeClock();
      const server = new FakeFrontServer({ before });
      const api = createApi({ transport: server.transport, clock, version: '20991231T000000Z-1', currentGroup: () => 'g', random: () => 0.5 });
      // the answer's version is the page's own once the front server of before is gone
      if (!before) server.version = '20991231T000000Z-1';
      server.script(method, path.split('?')[0], steps.report(errorReport(code)), steps.answer(200, { done: true }));
      const sent = api.request(method, path, method === 'GET' ? {} : { json: {} });
      await clock.advance(1000);
      const answer = await sent;
      const label = `${method} ${path} ${code}, from ${before ? 'a front server of before' : 'the page\'s own'}`;
      if (older && before) assert.deepEqual(answer, { ok: true, status: 200, body: { done: true } }, label);
      else assert.equal(answer.report.code, code, label);
    }
  }
});

// Every answered failure of a request that spends a call counts toward its three tries, since
// the front server may have spent the call before failing; and so does an attempt that timed out
// after it was sent. Only a connection that never reached the front server (the gap of a deploy)
// and front.too_many_requests (the front server's own limit, refused before any call) do not.
for (const [label, step] of [
  ['front.unexpected', () => steps.report(errorReport('front.unexpected'), { status: 500 })],
  ['front.slice_unreachable', () => steps.report(errorReport('front.slice_unreachable'), { status: 503 })],
  ['no answer within its time', () => steps.hold()],
  ['a body that stalls', () => steps.stallBody(200)],
]) {
  test(`a pick met by ${label} is sent three times, then fails as tries spent`, async () => {
    const { clock, server, api } = setUp();
    recordMoments(server, clock);
    server.script('POST', '/api/onshape/parts', ...Array.from({ length: 30 }, step));
    const answer = api.post('/api/onshape/parts', { json: {}, expect: 'bytes', timeoutS: 90 });
    await clock.advance(1200 * S);
    const result = await answer;
    assert.equal(result.triesSpent, true);
    assert.equal(result.ok, false);
    assert.equal(typeof result.report.code, 'string');
    assert.equal(server.made('POST', '/api/onshape/parts').length, 3);
    assert.deepEqual(api.board.state(), { kind: 'none' });
  });
}

test('a pick\'s attempts refused front.too_many_requests or answered by no front server do not count', async () => {
  const { clock, server, api } = setUp();
  server.script('POST', '/api/onshape/parts',
    steps.report(errorReport('front.too_many_requests'), { status: 429 }), steps.noVersion(),
    steps.report(errorReport('front.too_many_requests'), { status: 429 }), steps.noVersion(), steps.drop(),
    steps.report(errorReport('front.unexpected'), { status: 500 }), steps.report(errorReport('front.unexpected'), { status: 500 }));
  const answer = api.post('/api/onshape/parts', { json: {}, expect: 'bytes' });
  await clock.advance(120 * S);
  assert.equal((await answer).ok, true);
  assert.equal(server.made('POST', '/api/onshape/parts').length, 8);
});

test('the panel\'s /api/me without a company, answered front.onshape_unreachable, is sent three times', async () => {
  const { clock, server, api } = setUp({ extraHeaders: () => ({ 'X-PenguinSlicer-In': 'onshape', 'X-PenguinSlicer-Page-Id': 'p1' }) });
  server.script('GET', '/api/me', ...Array.from({ length: 30 }, () => steps.report(errorReport('front.onshape_unreachable'))));
  const me = api.get('/api/me');
  await clock.advance(300 * S);
  assert.equal((await me).triesSpent, true);
  assert.equal(server.made('GET', '/api/me').length, 3);
});

// A request its caller no longer wants (a part removed, or Remove all parts, while its upload is
// retried): stopped by its `signal`, at once, wherever it stands, and the panel line forgets it.
test('a request stopped while it waits between attempts ends at once as stopped, and the line goes', async () => {
  const { clock, server, api } = setUp();
  dropAll(server, 'POST', '/api/parts', 100);
  const controller = new AbortController();
  const result = api.post('/api/parts', { bytes: new Uint8Array(4), upload: true, signal: controller.signal });
  await clock.advanceTo(25 * S);
  assert.equal(api.board.state().kind, 'slow');
  const made = server.made('POST', '/api/parts').length;
  controller.abort();
  assert.deepEqual(await result, { ok: false, stopped: true });
  assert.deepEqual(api.board.state(), { kind: 'none' });
  assert.equal(api.pending(), 0);
  assert.equal(api.waiting(), 0);
  await clock.advanceTo(400 * S);
  assert.equal(server.made('POST', '/api/parts').length, made);
});

test('a request stopped while its attempt is being made aborts the attempt and is not sent again', async () => {
  const { clock, server, api } = setUp();
  server.script('POST', '/api/parts', steps.hold());
  const controller = new AbortController();
  const result = api.post('/api/parts', { bytes: new Uint8Array(4), upload: true, signal: controller.signal });
  await server.arrived(1);
  controller.abort();
  assert.deepEqual(await result, { ok: false, stopped: true });
  await clock.advanceTo(100 * S);
  assert.equal(server.made('POST', '/api/parts').length, 1);
  assert.deepEqual(api.board.state(), { kind: 'none' });
});

test('a request stopped after 300 s, while it waits for Try again, ends as stopped and the red line goes', async () => {
  const { clock, server, api } = setUp();
  dropAll(server, 'POST', '/api/parts', 100);
  const controller = new AbortController();
  const result = api.post('/api/parts', { bytes: new Uint8Array(4), upload: true, signal: controller.signal });
  await clock.advanceTo(310 * S);
  assert.deepEqual(api.board.state(), { kind: 'unreachable' });
  controller.abort();
  assert.deepEqual(await result, { ok: false, stopped: true });
  assert.deepEqual(api.board.state(), { kind: 'none' });
});

test('a request whose signal is already stopped is never sent', async () => {
  const { server, api } = setUp();
  const controller = new AbortController();
  controller.abort();
  assert.deepEqual(await api.post('/api/parts', { bytes: new Uint8Array(4), upload: true, signal: controller.signal }), { ok: false, stopped: true });
  assert.equal(server.made('POST', '/api/parts').length, 0);
});

test('stopping one request leaves the line to another that still fails', async () => {
  const { clock, server, api } = setUp();
  dropAll(server, 'POST', '/api/parts', 100);
  dropAll(server, 'GET', '/api/configuration', 100);
  const controller = new AbortController();
  api.post('/api/parts', { bytes: new Uint8Array(4), upload: true, signal: controller.signal });
  api.get('/api/configuration');
  await clock.advanceTo(25 * S);
  controller.abort();
  await clock.advance(0);
  assert.equal(api.board.state().kind, 'slow');
});

test('which answers are quiet retries', () => {
  assert.equal(isQuietRetry({ code: 'front.unexpected' }, '/api/me'), true);
  assert.equal(isQuietRetry({ code: 'front.onshape_unreachable' }, '/api/me'), true);
  assert.equal(isQuietRetry({ code: 'front.onshape_unreachable' }, '/signin'), false);
  assert.equal(isQuietRetry({ code: 'slice.busy' }, '/api/slices'), false);
  assert.equal(isQuietRetry({ code: 'front.too_many_requests' }, '/api/claude/code'), false);
  assert.equal(isQuietRetry({ code: 'front.too_many_streams' }, '/api/slices/x/events'), false);
});

// ---- phase 4, inside Onshape's panel (contracts/onshape-front-server.md, "The refusals")

for (const code of ['front.sign_in_renewing', 'onshape.unreachable', 'onshape.asked_too_often']) {
  test(`${code} is a quiet retry`, async () => {
    assert.equal(isQuietRetry(errorReport(code), '/api/onshape/parts'), true);
    const { clock, server, api } = setUp();
    server.script('POST', '/api/onshape/parts', steps.report(errorReport(code), { status: code === 'onshape.asked_too_often' ? 429 : 503 }));
    const answer = api.post('/api/onshape/parts', { json: {}, expect: 'bytes' });
    await clock.advance(1 * S);
    assert.equal(server.made('POST', '/api/onshape/parts').length, 2);
    assert.equal((await answer).ok, true);
  });
}

const askedToWait = (retryAfter) => steps.report(errorReport('onshape.asked_too_often'), { status: 429, retryAfter });

test('Onshape asking to wait a short time is counted down from the start, and asked again then', async () => {
  const { clock, server, api } = setUp();
  server.script('POST', '/api/onshape/parts', askedToWait(12));
  const answer = api.post('/api/onshape/parts', { json: {}, expect: 'bytes' });
  await clock.advance(0);
  assert.equal(api.board.state().seconds, 12);
  await clock.advance(11.9 * S);
  assert.deepEqual([api.board.state().kind, api.board.state().seconds], ['onshape_wait', 1]);
  assert.equal(server.made('POST', '/api/onshape/parts').length, 1);
  await clock.advance(0.1 * S);
  assert.equal(server.made('POST', '/api/onshape/parts').length, 2);
  assert.equal((await answer).ok, true);
  assert.deepEqual(api.board.state(), { kind: 'none' });
});

test('a long wait is waited whole, whatever else is answered or pressed, and then asked again', async () => {
  const { clock, server, api } = setUp();
  server.script('POST', '/api/onshape/parts', askedToWait(7200));
  const states = [];
  api.board.subscribe((state) => states.push(state));
  const answer = api.post('/api/onshape/parts', { json: {}, expect: 'bytes' });
  await clock.advance(0);
  assert.deepEqual(states, [{ kind: 'onshape_wait', seconds: null, at: clock.now() + 7200 * S }]);
  await api.get('/api/configuration');
  api.board.tryNow();
  api.board.stopWaiting();
  await clock.advance(7199 * S);
  assert.equal(server.made('POST', '/api/onshape/parts').length, 1);
  assert.equal(states.length, 61, 'once for the wait, then each of its last seconds');
  await clock.advance(1 * S);
  assert.equal((await answer).ok, true);
});

test('a server that is slow is told before a wait Onshape asked for', async () => {
  const { clock, server, api } = setUp();
  server.script('POST', '/api/onshape/parts', askedToWait(7200));
  api.post('/api/onshape/parts', { json: {}, expect: 'bytes' });
  dropAll(server, 'GET', '/api/configuration', 9);
  api.get('/api/configuration');
  await clock.advance(21 * S);
  assert.equal(api.board.state().kind, 'slow');
});

test('Onshape asking to wait at each of the three tries is the answer, with its wait', async () => {
  const { clock, server, api } = setUp();
  server.script('POST', '/api/onshape/parts', askedToWait(400), askedToWait(400), askedToWait(600));
  const answer = api.post('/api/onshape/parts', { json: {}, expect: 'bytes' });
  await clock.advance(800 * S);
  assert.deepEqual([(await answer).triesSpent, (await answer).retryAfterS], [true, 600]);
});

for (const code of ['onshape.took_too_long', 'onshape.export_failed', 'onshape.not_a_solid', 'onshape.standard_content', 'onshape.pick_unreadable',
  'onshape.part_too_detailed', 'onshape.document_not_readable', 'onshape.allowance_spent']) {
  test(`${code} is answered and not sent again by the page`, async () => {
    const { clock, server, api } = setUp();
    const report = example(`onshape-front/pick-${code.slice('onshape.'.length).replace(/^pick_/, '').replaceAll('_', '-')}.json`);
    server.script('POST', '/api/onshape/parts', steps.report(report, { status: 422 }));
    const answer = await api.post('/api/onshape/parts', { json: {}, expect: 'bytes' });
    await clock.advance(400 * S);
    assert.equal(server.made('POST', '/api/onshape/parts').length, 1);
    assert.deepEqual(answer.report, report);
  });
}

test('a pick\'s attempt has 90 seconds, set by its caller, and an attempt past it is a quiet retry', async () => {
  const { clock, server, api } = setUp();
  server.script('POST', '/api/onshape/parts', steps.hold());
  api.post('/api/onshape/parts', { json: {}, expect: 'bytes', timeoutS: 90 });
  await clock.advance(89.9 * S);
  assert.equal(server.made('POST', '/api/onshape/parts').length, 1);
  await clock.advance(0.1 * S);
  await clock.advance(1.1 * S);
  assert.equal(server.made('POST', '/api/onshape/parts').length, 2);
});
