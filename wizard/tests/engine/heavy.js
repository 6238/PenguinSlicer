// What the tests of the geometry pool run in its threads (engine/geometry-pool.js).
import { ToolRefusal } from '../../engine/refusal.js';

export const double = (n) => 2 * n;

// Works for ever, as a part too heavy for the pool does, until its thread is ended.
export function forEver(shared) {
  const told = new Int32Array(shared);
  Atomics.store(told, 0, 1);
  Atomics.notify(told, 0);
  for (;;) Atomics.add(told, 1, 1);
}

// Says it has begun, then waits for the test.
export function held(shared) {
  const told = new Int32Array(shared);
  Atomics.store(told, 0, 1);
  Atomics.notify(told, 0);
  Atomics.wait(told, 1, 0);
  return 'done';
}

export function fills() {
  const all = [];
  for (;;) all.push(Array.from({ length: 1000 }, (_, i) => ({ i })));
}

export function refuses() {
  throw new ToolRefusal({ code: 'claude.design_empty', message: 'There are no parts in it.', remedy: 'Choose another file.' }, { fix: { tool: 'see_plate', arguments: {} } });
}

export function faults() { throw new TypeError('not foreseen'); }

// What a thread could reach the network with.
export const reaches = () => ['fetch', 'WebSocket', 'EventSource'].filter((name) => name in globalThis);
