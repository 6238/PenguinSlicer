// The loop guard (loop-guard.js; wizard/README-details.md, "The loop guard"): a runaway caller
// of each primitive is stopped at the ceiling and the trip told once; honest use at its
// realistic rates never trips; and the module that makes requests refuses a tripped path unsent,
// but for the guard's own report.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { createLoopGuard } from '../src/loop-guard.js';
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

test('honest use at realistic rates never trips, for ten minutes', async () => {
  const { clock, trips, guard } = guarded();
  // the joined suite's printer poll every 50 ms, a slice asked every 2 s, the lines every 2 s and
  // a few lines with each, a click with its messages every second
  for (let ms = 0; ms < 600_000; ms += 50) {
    guard.allow('request', 'GET /api/printer');
    if (ms % 2000 === 0) {
      guard.allow('request', 'GET /api/slices/x');
      guard.allow('request', 'POST /api/onshape/lines');
      for (let i = 0; i < 20; i += 1) guard.allow('line', 'message_heard');
    }
    if (ms % 1000 === 0) { guard.allow('message', 'requestSelection'); guard.allow('message', 'stopRequest'); }
    await clock.advance(50);
  }
  assert.deepEqual(trips, []);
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
