// The messages between the front server and the plate engine (engine/messages.js): what one side
// writes the other reads, however the pipe splits it, and the bytes on the wire are those of
// contracts/plate-engine.md.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createDecoder, encode } from '../../engine/messages.js';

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
