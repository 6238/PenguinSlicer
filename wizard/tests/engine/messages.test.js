// The messages between the front server and the plate engine (engine/messages.js): what one side
// writes the other reads, however the pipe splits it, and the bytes on the wire are those of
// contracts/plate-engine.md. The engine's side of the contract's example messages
// (contracts/examples/plate-engine/) is held here too: each message of the front server's reaches a tool
// whole, and each one the engine sends has the fields of the example of its kind. The front server's side
// is held to the same files in front/tests/test_claude_engine_process.py.
import { after, test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { createCalls } from '../../engine/calls.js';
import { createGeometryPool } from '../../engine/geometry-pool.js';
import { createDecoder, encode } from '../../engine/messages.js';
import { ToolRefusal } from '../../engine/refusal.js';
import { FakeClock } from '../fakes/clock.js';
import { FakeFrontServer } from '../fakes/front_server.js';
import { addBox, createBench, tool } from './bench.js';

const joined = (pieces) => Buffer.concat(pieces.map((p) => Buffer.from(p.buffer ?? p, p.byteOffset ?? 0, p.byteLength)));

test('a message is its length, its head and the bytes the head lists', () => {
  const wire = joined(encode({ kind: 'answer', call: 'c1' }, [new Uint8Array([1, 2]), new Uint8Array([3]).buffer]));
  const head = '{"kind":"answer","call":"c1","bytes":[2,1]}';
  assert.deepEqual([...wire], [0, 0, 0, head.length, ...Buffer.from(head), 1, 2, 3]);
});

test('a message with no bytes lists none', () => {
  assert.equal(joined(encode({ kind: 'end', call: 'c1' })).subarray(4).toString(), '{"kind":"end","call":"c1"}');
});

for (const size of [1, 3, 7, 1000]) {
  test(`messages split into pieces of ${size} are read whole, in order`, () => {
    const sent = [
      [{ kind: 'call', call: 'c1', input: { words: 'très épais, 5 µm' } }, [new Uint8Array([9, 8, 7]), new Uint8Array(0)]],
      [{ kind: 'end', call: 'c1' }, []],
      [{ kind: 'answer', call: 'c2' }, [new Uint8Array(40).fill(5)]],
    ];
    const wire = joined(sent.flatMap(([head, bodies]) => encode(head, bodies)));
    const got = [];
    const decoder = createDecoder((head, bodies) => got.push([head, bodies]));
    for (let at = 0; at < wire.length; at += size) decoder.push(wire.subarray(at, at + size));
    assert.deepEqual(got, sent);
  });
}

test('the bytes read are not the pipe\'s own buffer, which is used again', () => {
  const wire = joined(encode({ kind: 'answer', call: 'c1' }, [new Uint8Array([1, 2, 3])]));
  let body = null;
  createDecoder((head, bodies) => { [body] = bodies; }).push(wire);
  wire.fill(0);
  assert.deepEqual([...body], [1, 2, 3]);
});

// ---- the contract's examples
const read = (name) => JSON.parse(readFileSync(new URL(`../../../contracts/examples/plate-engine/${name}`, import.meta.url)));
const bytesOf = (text) => new Uint8Array(Buffer.from(text, 'base64'));
const EXAMPLES = read('messages.json').map((one) => ({ ...one, bodies: one.bodies.map(bytesOf) }));
const example = (what) => EXAMPLES.find((one) => one.what === what);
const fields = (value) => Object.keys(value).sort();

function readAll(...pieces) {
  const got = [];
  const decoder = createDecoder((head, bodies) => got.push({ head, bodies }));
  for (const piece of pieces) decoder.push(piece);
  return got;
}

test('the bytes of the example are read as what it says, and written so that they read the same', () => {
  const { wire, head, bodies } = read('wire.json');
  const said = { head, bodies: bodies.map(bytesOf) };
  assert.deepEqual(readAll(bytesOf(wire)), [said]);
  assert.deepEqual(readAll(...encode(said.head, said.bodies)), [said]);
});

test('a call of the example reaches its tool with its person and files', async () => {
  const pool = createGeometryPool({ threads: 1 });
  after(() => pool.close());
  const ran = [];
  let heard;
  const front = new FakeFrontServer();
  const calls = createCalls({
    pool, clock: new FakeClock(), async send(head, bodies) {
      if (head.kind === 'done') { heard(head); return; }
      const given = await front.transport.send({ method: head.method, path: head.path, headers: head.headers, body: bodies[0] && new TextDecoder().decode(bodies[0]) });
      calls.take({ kind: 'answer', call: head.call, request: head.request, status: given.status, headers: { 'X-PenguinSlicer-Version': given.header('x-penguinslicer-version') } }, [new Uint8Array(await given.bytes())]);
    },
    tools: ['slice_plate', 'add_parts'].map((name) => tool(name, async ({ input, user, files }) => {
      ran.push({ name, input, user, files });
      return { structured: { lines: [] } };
    }, { needsPlate: false })),
  });
  for (const what of ['a call on a plate', 'a call with a file']) {
    const { head, bodies } = example(what);
    const answered = new Promise((resolve) => { heard = resolve; });
    // (the example's plate is cut short, and no plate can be opened from it)
    calls.take({ ...head, plate: null }, bodies);
    assert.equal((await answered).call, head.call);
    const { name, input, user, files } = ran.at(-1);
    assert.deepEqual([name, input], [head.tool, head.input]);
    assert.deepEqual(user, { id: head.user.id, name: head.user.name, timeZone: head.user.time_zone, configurations: head.user.configurations });
    assert.deepEqual(files, (head.files ?? []).map((file, n) => ({ ...file, bytes: bodies[n] })));
  }
});

test('each message the engine sends has the fields of its example', async () => {
  const bench = createBench([
    tool('make', async ({ wizard }) => {
      await addBox(wizard, 'hook');
      await wizard.api.post('/api/profiles/check', { body: {} });
      return { structured: { lines: [], state: 'running' }, pictures: [{ mimeType: 'image/png', data: new Uint8Array(2) }], wait: { for: 'slice', id: 'j1', seen: 'running' } };
    }, { needsPlate: 'new' }),
    tool('look', async ({ wizard }) => { await wizard.settled(); return { structured: {}, pictures: [{ format: 'h264', data: new Uint8Array(1) }] }; }),
    tool('refuse', async () => { throw new ToolRefusal({ ...example('a refusal with what there is to choose from').head.error }); }),
    tool('fail', async () => { throw new TypeError('parts is not iterable'); }),
  ], { threads: 1 });
  after(() => bench.close());
  const made = await bench.call('make');
  await bench.call('look', { plate: made.plate.document.stored.plate_id });
  await bench.call('refuse');
  await bench.call('fail');
  const sent = (match) => bench.messages.find(match);
  const compare = (what, message, ...inside) => {
    const { head } = example(what);
    assert.deepEqual(fields(message), fields(head), what);
    for (const take of inside) assert.deepEqual(fields(take(message)), fields(take(head)), what);
  };
  compare('a request of the wizard\'s with a body', sent((m) => m.kind === 'request' && m.method === 'POST'));
  compare('a request with no body', sent((m) => m.kind === 'request' && m.method === 'GET'));
  compare('a part of the plate asked for', sent((m) => m.kind === 'part'));
  compare('a result with a picture, a changed plate with a new part, and something to wait for', sent((m) => m.wait),
    (m) => m.plate, (m) => m.plate.document, (m) => m.plate.new_parts[0], (m) => m.pictures[0], (m) => m.wait);
  compare('a result with a printer\'s own camera picture', sent((m) => m.pictures?.[0]?.format), (m) => m.pictures[0]);
  compare('a refusal with what there is to choose from', sent((m) => m.error?.found), (m) => m.error);
  compare('a fault of the engine\'s own', sent((m) => m.error?.code === 'claude.unexpected'), (m) => m.error);
});
