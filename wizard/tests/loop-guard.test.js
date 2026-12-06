// The loop guard (loop-guard.js; wizard/README-details.md, "The loop guard"): a runaway caller
// of each primitive is stopped at the ceiling and the trip told once; honest use at its
// realistic rates never trips; and the module that makes requests refuses a tripped path unsent,
// but for the guard's own report.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { ceilingsOf, createLoopGuard } from '../src/loop-guard.js';
import { LOOP_GUARD_CEILINGS, LOOP_GUARD_WINDOW_S } from '../src/page-constants.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer, steps } from './fakes/front_server.js';

function guarded() {
  const clock = new FakeClock();
  const trips = [];
  const guard = createLoopGuard({ clock, onTrip: (trip) => trips.push(trip) });
  return { clock, trips, guard };
}

for (const primitive of ['request', 'message', 'line']) {
  test(`a runaway ${primitive} is stopped at its ceiling and the trip told once, other kinds untouched`, () => {
    const { trips, guard } = guarded();
    let sent = 0;
    for (let i = 0; i < 10 * LOOP_GUARD_CEILINGS[primitive]; i += 1) if (guard.allow(primitive, 'runaway')) sent += 1;
    assert.equal(sent, LOOP_GUARD_CEILINGS[primitive]);
    assert.equal(trips.length, 1);
    assert.deepEqual({ ...trips[0], stack: typeof trips[0].stack }, {
      primitive, kind: 'runaway', count: LOOP_GUARD_CEILINGS[primitive] + 1, window_s: LOOP_GUARD_WINDOW_S, stack: 'string',
    });
    assert.ok(guard.allow(primitive, 'another kind'));
    assert.deepEqual(guard.tripped(), [{ primitive, kind: 'runaway' }]);
  });
}

test('the ceilings are a few times the honest peak of about 60 a minute', () => {
  assert.deepEqual(LOOP_GUARD_CEILINGS, { request: 300, message: 60, line: 300 });
});

test('honest use at its peak rates never trips, for ten minutes', async () => {
  const { clock, trips, guard } = guarded();
  // the printer's status every second (after a pairing), a slice asked every 2 s, the lines
  // posted every 2 s with a few of each kind, a click every 2 s with its two messages
  for (let ms = 0; ms < 600_000; ms += 1000) {
    guard.allow('request', 'GET /api/printer');
    if (ms % 2000 === 0) {
      guard.allow('request', 'GET /api/slices/x');
      guard.allow('request', 'POST /api/onshape/lines');
      for (let i = 0; i < 4; i += 1) guard.allow('line', 'message_heard');
      guard.allow('message', 'requestSelection');
      guard.allow('message', 'stopRequest');
    }
    await clock.advance(1000);
  }
  assert.deepEqual(trips, []);
});

test('a joined run raises the ceilings by the page\'s tag, and a tag of another form leaves them', () => {
  assert.deepEqual(ceilingsOf('20'), { request: 6000, message: 1200, line: 6000 });
  for (const content of [null, '', '0', '1001', '2.5', 'x']) assert.deepEqual(ceilingsOf(content), LOOP_GUARD_CEILINGS);
});

test('the module that makes requests refuses a tripped path unsent, and the guard\'s own report passes', async () => {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  const guard = createLoopGuard({ clock, onTrip: () => {}, ceilings: { request: 2 } });
  const api = createApi({ transport: server.transport, clock, version: 'v', random: () => 0.5, guard });
  server.script('POST', '/api/reports/failure', ...Array.from({ length: 4 }, () => steps.answer(200, {})));
  for (let i = 0; i < 2; i += 1) assert.equal((await api.post('/api/reports/failure', { json: {}, once: true })).ok, true);
  assert.deepEqual(await api.post('/api/reports/failure', { json: {}, once: true }), { ok: false, stopped: true, guarded: true });
  assert.equal(server.made('POST', '/api/reports/failure').length, 2);
  assert.equal((await api.post('/api/reports/failure', { json: {}, once: true, unguarded: true })).ok, true);
});
