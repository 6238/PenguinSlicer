// A call opens the plate with the page's own code (engine/opening.js, engine/calls.js): what a plate
// keeps between calls, what a look leaves alone and what a refusal leaves as it was. The wizard's own
// suite holds what its objects do.
import { after, test } from 'node:test';
import assert from 'node:assert/strict';

import { offsetAt } from '../../engine/calls.js';
import { ToolRefusal } from '../../engine/refusal.js';
import { FakeClock } from '../fakes/clock.js';
import { errorReport, steps } from '../fakes/front_server.js';
import { ALEX, addBox, createBench, sha, tool } from './bench.js';

const HOUR = 3_600_000;

const TOOLS = [
  tool('make', async ({ wizard }) => {
    await addBox(wizard, 'hook');
    await addBox(wizard, 'plug', [30, 30, 10]);
    const { instances } = wizard.layout.model();
    return { structured: { numbers: instances.map((i) => wizard.numbers.of(i.id)) } };
  }, { needsPlate: 'new' }),
  tool('look', async ({ wizard }) => ({
    structured: {
      parts: wizard.parts.rows().map((r) => r.name), profile: wizard.store.get().plate.profile, step: wizard.store.get().step,
      instances: wizard.layout.model().instances.map((i) => ({ number: wizard.numbers.of(i.id), part: i.part, x: i.x, y: i.y })),
    },
  })),
  tool('quantity', async ({ input, wizard }) => {
    wizard.parts.setQuantity(wizard.parts.rows()[0].key, input.quantity);
    return { structured: {} };
  }),
  tool('move', async ({ input, wizard }) => {
    const id = wizard.numbers.id(input.number);
    wizard.layout.place([{ id, x: input.x, y: input.y }]);
    wizard.layout.endDrag([id]);
    return { structured: {} };
  }),
  tool('move_then_refuse', async ({ wizard }) => {
    wizard.layout.place([{ id: wizard.numbers.id(1), x: 20, y: 20 }]);
    throw new ToolRefusal({ code: 'front.slice_unknown', message: 'It is not there.', remedy: 'Slice again.', detail: 'for the log alone' }, { fix: { tool: 'slice_plate', arguments: { plate: 'a' } } });
  }),
  tool('fault', async () => { throw new TypeError('not foreseen'); }),
  tool('slice', async ({ wizard }) => {
    wizard.store.set({ step: 'preview' });
    await wizard.comeBack();
    return { structured: {} };
  }),
  tool('without', async ({ wizard, offsetMin }) => ({ structured: { layout: wizard.layout, printers: wizard.printersList !== null, offsetMin } }), { needsPlate: false }),
  tool('held', () => new Promise(() => {}), { needsPlate: false }),
  tool('strict', async () => ({ structured: {} }), { needsPlate: false, inputSchema: { type: 'object', properties: { percent: { type: 'integer', maximum: 100 } }, required: ['percent'], additionalProperties: false } }),
];

const benches = [];
after(() => Promise.all(benches.map((b) => b.close())));
function benchOf(options) {
  const bench = createBench(TOOLS, options);
  benches.push(bench);
  return bench;
}
async function made(options) {
  const bench = benchOf(options);
  const done = await bench.call('make', { plate: 'a' });
  assert.equal(done.error, undefined, JSON.stringify(done.error));
  return { bench, done };
}

test('a plate begun in one call is there whole in the next, and a look at it changes nothing', async () => {
  const { bench, done } = await made();
  assert.deepEqual(done.structured.numbers, [1, 2]);
  const kept = bench.plate(ALEX, 'a');
  assert.deepEqual(kept.document.numbers, { given: [1, 2], next: 3 });
  assert.equal(kept.parts.size, 2);
  const look = await bench.call('look', { plate: 'a' });
  assert.deepEqual(look.structured.parts, ['hook', 'plug']);
  assert.deepEqual(look.structured.instances.map((i) => i.number), [1, 2]);
  assert.ok(look.structured.profile);
  assert.equal(look.plate, undefined);
});

test('a plate opens at any age', async () => {
  const { bench } = await made();
  await bench.clock.advance(90 * 24 * HOUR);
  const look = await bench.call('look', { plate: 'a' });
  assert.deepEqual(look.structured.parts, ['hook', 'plug']);
});

test('an instance keeps its number, and a number given once is not given again', async () => {
  const { bench } = await made();
  const numbers = async () => (await bench.call('look', { plate: 'a' })).structured.instances.map((i) => i.number).sort();
  await bench.call('quantity', { plate: 'a', input: { quantity: 2 } });
  assert.deepEqual(await numbers(), [1, 2, 3]);
  await bench.call('quantity', { plate: 'a', input: { quantity: 1 } });
  const left = await numbers();
  assert.equal(left.length, 2);
  await bench.call('quantity', { plate: 'a', input: { quantity: 2 } });
  assert.deepEqual(await numbers(), [...left, 4]);
  await bench.call('move', { plate: 'a', input: { number: 4, x: 200, y: 210 } });
  const { instances } = (await bench.call('look', { plate: 'a' })).structured;
  assert.deepEqual([200, 210], (({ x, y }) => [x, y])(instances.find((i) => i.number === 4)));
});

test('a refusal says its report without the detail, and leaves the plate as it was', async () => {
  const { bench } = await made();
  const before = bench.plate(ALEX, 'a').document;
  const done = await bench.call('move_then_refuse', { plate: 'a' });
  assert.deepEqual(done.error, { code: 'front.slice_unknown', message: 'It is not there.', remedy: 'Slice again.', fix: { tool: 'slice_plate', arguments: { plate: 'a' } } });
  assert.equal(done.structured, null);
  assert.equal(done.plate, undefined);
  assert.deepEqual(bench.plate(ALEX, 'a').document, before);
});

test('a fault of the engine\'s own is told with its detail and logged with its trace', async () => {
  const bench = benchOf();
  const done = await bench.call('fault', {});
  assert.deepEqual(done.error, { code: 'claude.unexpected', detail: 'TypeError: not foreseen' });
  const line = bench.lines.find((l) => l.what === 'fault');
  assert.match(line.trace, /opening\.test\.js/);
});

test('a part whose bytes cannot be had refuses the call, and the plate keeps the part', async () => {
  const { bench } = await made();
  const [{ sha256 }] = bench.plate(ALEX, 'a').document.stored.parts;
  bench.refusedParts.set(sha256, errorReport('front.state_bucket_unreachable'));
  const done = await bench.call('look', { plate: 'a' });
  assert.equal(done.error.code, 'front.state_bucket_unreachable');
  assert.equal(done.plate, undefined);
});

test('a refused request that a plate cannot do without is the call\'s refusal', async () => {
  const { bench } = await made();
  bench.front(ALEX).script('GET', '/api/me', steps.report(errorReport('front.not_signed_in')));
  const done = await bench.call('look', { plate: 'a' });
  assert.equal(done.error.code, 'front.not_signed_in');
});

test('a slice is submitted only by a call that asks for it, and its job is kept with the plate', async () => {
  const { bench } = await made();
  const front = bench.front(ALEX);
  await bench.call('slice', { plate: 'a' });
  assert.equal(front.made('POST', '/api/slices').length, 1);
  assert.ok(bench.plate(ALEX, 'a').document.stored.slice);
  await bench.call('look', { plate: 'a' });
  assert.equal(front.made('POST', '/api/slices').length, 1);
});

test('a tool that needs no plate has none, and is told the user\'s minutes behind UTC', async () => {
  const bench = benchOf();
  const done = await bench.call('without', {});
  assert.deepEqual(done.structured, { layout: null, printers: true, offsetMin: 480 });
  assert.equal(done.plate, undefined);
});

test('the minutes behind UTC follow summer time and zones of half an hour', () => {
  assert.equal(offsetAt('America/Los_Angeles', Date.UTC(2027, 6, 1)), 420);
  assert.equal(offsetAt('Asia/Kolkata', Date.UTC(2027, 0, 1)), -330);
  assert.equal(offsetAt('UTC', 1), 0);
});

test('an input that does not fit the tool is refused by name, before the tool runs', async () => {
  const bench = benchOf();
  for (const [input, where] of [[{}, 'percent'], [{ percent: 140 }, 'percent'], [{ percent: 1.5 }, 'percent'], [{ percent: 5, colour: 'red' }, 'colour']]) {
    const done = await bench.call('strict', { input });
    assert.equal(done.error.code, 'claude.bad_input');
    assert.match(done.error.message, new RegExp(where));
  }
  assert.equal(bench.messages.filter((m) => m.kind === 'request').length, 0);
});

test('a call given up says nothing more, and gives its thread back', async () => {
  const bench = benchOf({ threads: 1 });
  const held = bench.begin('held', {});
  held.end();
  const done = await bench.call('make', { plate: 'b' });
  assert.equal(done.error, undefined);
  assert.equal(bench.messages.filter((m) => m.call === held.id && m.kind === 'done').length, 0);
});

test('a part too heavy refuses the call in the time a question has', async () => {
  const poolClock = new FakeClock();
  const shared = new SharedArrayBuffer(8);
  const bench = createBench([tool('heavy', async ({ inThread }) => ({ structured: await inThread(new URL('./heavy.js', import.meta.url), 'forEver', shared) }), { needsPlate: false })], { threads: 1, poolClock });
  benches.push(bench);
  const call = bench.call('heavy', {});
  await Atomics.waitAsync(new Int32Array(shared), 0, 0).value;
  await poolClock.advance(40_000);
  assert.equal((await call).error.code, 'claude.part_too_heavy');
});

test('a file given with a call reaches the tool whole', async () => {
  const bytes = new TextEncoder().encode('a design');
  const bench = createBench([tool('take', async ({ files }) => ({ structured: { files: files.map((f) => [f.name, f.sha256, new TextDecoder().decode(f.bytes)]) } }), { needsPlate: false })]);
  benches.push(bench);
  const done = await bench.call('take', { files: [{ name: 'a.3mf', bytes }] });
  assert.deepEqual(done.structured.files, [['a.3mf', sha(bytes), 'a design']]);
});
