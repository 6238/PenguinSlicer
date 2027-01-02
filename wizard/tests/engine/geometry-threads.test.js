// The geometry pool (engine/geometry-pool.js), with its real threads: the page's own geometry client
// on a thread of it, a question too heavy ended by the clock the test moves, and the other calls
// answered meanwhile.
import { after, test } from 'node:test';
import assert from 'node:assert/strict';

import { createGeometryPool } from '../../engine/geometry-pool.js';
import { ToolRefusal } from '../../engine/refusal.js';
import { createGeometryClient } from '../../src/geometry-client.js';
import { FakeClock } from '../fakes/clock.js';
import { boxFile } from '../fakes/stl.js';

const HEAVY = new URL('./heavy.js', import.meta.url);

const open = [];
function poolOf(options = {}) {
  const clock = new FakeClock();
  const lines = [];
  const pool = createGeometryPool({ clock, log: (line) => lines.push(line), ...options });
  open.push(pool);
  return { pool, clock, lines };
}
after(() => Promise.all(open.map((pool) => pool.close())));

// What a test shares with a thread: begun() resolves once the thread is at work.
function shared() {
  const buffer = new SharedArrayBuffer(8);
  const told = new Int32Array(buffer);
  return {
    buffer,
    async begun() { const { value } = Atomics.waitAsync(told, 0, 0); await value; },
    go() { Atomics.store(told, 1, 1); Atomics.notify(told, 1); },
  };
}

test('the page\'s geometry client is answered by a thread', async () => {
  const { pool } = poolOf({ threads: 1 });
  const lease = pool.lease();
  const geometry = createGeometryClient(lease.port);
  const [read, faces] = await Promise.all([geometry.read('a.mm', boxFile(), 'mm'), geometry.faces('a.mm')]);
  assert.equal(read.result.triangles, 12);
  assert.ok(faces.result.patches.length >= 6);
  lease.release();
});

test('a part read by one call is not read again for the next', async () => {
  const { pool } = poolOf({ threads: 1 });
  const first = pool.lease();
  const one = createGeometryClient(first.port);
  await one.read('a.mm', boxFile(), 'mm');
  await one.faces('a.mm');
  await one.forget('a.mm');
  first.release();
  const second = pool.lease();
  const two = createGeometryClient(second.port);
  assert.equal((await two.read('a.mm', boxFile(), 'mm')).result.triangles, 12);
  assert.equal((await two.faces('a.mm')).result.computed, false);
  second.release();
});

test('a question past its time ends its thread and refuses its call, and the next call gets a new one', async () => {
  const { pool, clock, lines } = poolOf({ threads: 1, limitMs: 40_000 });
  const slow = shared();
  const heavy = pool.lease();
  const geometry = createGeometryClient(heavy.port);
  const ended = assert.rejects(heavy.run(HEAVY, 'forEver', slow.buffer), (error) => error instanceof ToolRefusal && error.report.code === 'claude.part_too_heavy');
  const behind = geometry.faces('a.mm');
  await slow.begun();
  await clock.advance(39_999);
  assert.equal(heavy.tooHeavy(), null);
  await clock.advance(1);
  await ended;
  assert.equal((await behind).error.code, 'claude.part_too_heavy');
  assert.equal((await geometry.orient('a.mm')).error.code, 'claude.part_too_heavy');
  assert.equal(heavy.tooHeavy().code, 'claude.part_too_heavy');
  assert.deepEqual(lines, [{ event: 'claude_engine', what: 'thread_ended', why: 'time', op: 'run', ms: 40_000 }]);
  heavy.release();
  const next = pool.lease();
  assert.equal(await next.run(HEAVY, 'double', 4), 8);
  next.release();
});

test('one person\'s heavy part holds nobody else\'s call', async () => {
  const { pool } = poolOf({ threads: 2 });
  const slow = shared();
  const heavy = pool.lease();
  const working = heavy.run(HEAVY, 'held', slow.buffer);
  await slow.begun();
  const other = pool.lease();
  assert.equal(await other.run(HEAVY, 'double', 3), 6);
  other.release();
  slow.go();
  assert.equal(await working, 'done');
  heavy.release();
});

test('a call waits for a thread while all are taken, and its wait is not counted', async () => {
  const { pool, clock } = poolOf({ threads: 1, limitMs: 40_000 });
  const slow = shared();
  const first = pool.lease();
  const working = first.run(HEAVY, 'held', slow.buffer);
  await slow.begun();
  const second = pool.lease();
  const waits = second.run(HEAVY, 'double', 5);
  await clock.advance(39_000);
  // the first call is given up while its question is in hand: the thread is the next call's only
  // once that question is answered
  first.release();
  slow.go();
  await working;
  await clock.advance(39_000);
  assert.equal(await waits, 10);
  assert.equal(second.tooHeavy(), null);
  second.release();
});

test('one person holds two threads at most, and the others\' calls pass their third', async () => {
  const { pool } = poolOf({ threads: 4 });
  const [first, second, third, another] = ['person-a', 'person-a', 'person-a', 'person-b'].map((person) => pool.lease(person));
  await Promise.all([first.run(HEAVY, 'double', 1), second.run(HEAVY, 'double', 2)]);
  let answered = false;
  const waits = third.run(HEAVY, 'double', 3).then((n) => { answered = true; return n; });
  assert.equal(await another.run(HEAVY, 'double', 4), 8);
  another.release();                                // a thread more is free, and still not for the third
  const next = pool.lease('person-b');
  assert.equal(await next.run(HEAVY, 'double', 5), 10);
  assert.equal(answered, false);
  first.release();
  assert.equal(await waits, 6);
  for (const lease of [second, third, next]) lease.release();
});

test('a question that fills its thread\'s memory is too heavy, and ends no other call', async () => {
  const { pool, lines } = poolOf({ threads: 1, memoryMb: 32 });
  const heavy = pool.lease();
  await assert.rejects(heavy.run(HEAVY, 'fills', null), (error) => error.report?.code === 'claude.part_too_heavy');
  assert.equal(lines[0].why, 'ERR_WORKER_OUT_OF_MEMORY');
  heavy.release();
  const next = pool.lease();
  assert.equal(await next.run(HEAVY, 'double', 1), 2);
  next.release();
});

test('a refusal thrown in a thread is thrown in the call, and a fault is no refusal', async () => {
  const { pool } = poolOf({ threads: 1 });
  const lease = pool.lease();
  await assert.rejects(lease.run(HEAVY, 'refuses', null), (error) => error instanceof ToolRefusal
    && error.report.code === 'claude.design_empty' && error.fix.tool === 'see_plate');
  await assert.rejects(lease.run(HEAVY, 'faults', null), (error) => !(error instanceof ToolRefusal) && /TypeError: not foreseen/.test(error.message));
  assert.equal(lease.tooHeavy(), null);
  lease.release();
});
