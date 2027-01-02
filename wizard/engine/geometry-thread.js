// A thread of the geometry pool (geometry-pool.js). It answers the geometry worker's messages
// (src/geometry/messages.js), and runs a function of one of the engine's modules when asked.
//
// Parts stay read between calls, by their SHA-256 and units and never by person: reading one again and
// finding its faces and its best lay is most of the work of opening a plate. Those of the call in hand
// always stay; of the others the last KEPT_PARTS, up to KEPT_TRIANGLES in all.
import './seams/no-network.js';
import { parentPort } from 'node:worker_threads';

import { createGeometry } from '../src/geometry/messages.js';

const KEPT_PARTS = 200;
const KEPT_TRIANGLES = 1_000_000;

const geometry = createGeometry();
const kept = new Map();        // key -> what reading it answered; the longest unused first
const ofCall = new Set();

function makeRoom() {
  let triangles = 0;
  for (const read of kept.values()) triangles += read.triangles;
  for (const [key, read] of kept) {
    if (kept.size <= KEPT_PARTS && triangles <= KEPT_TRIANGLES) return;
    if (ofCall.has(key)) continue;
    kept.delete(key);
    triangles -= read.triangles;
    geometry.handle({ op: 'forget', key });
  }
}

const ops = {
  read(message) {
    const { key } = message;
    ofCall.add(key);
    let result = kept.get(key);
    if (!result) {
      const { reply } = geometry.handle(message);
      if (!reply.ok) return { reply };
      ({ result } = reply);
    }
    kept.delete(key);
    kept.set(key, result);
    makeRoom();
    return { reply: { id: message.id, ok: true, result } };
  },
  // a part taken off one plate may be on another
  forget: (message) => ({ reply: { id: message.id, ok: true, result: {} } }),
  // the next call begins
  begin() { ofCall.clear(); return null; },
  async run(message) {
    try {
      const module = await import(message.module);
      return { reply: { id: message.id, ok: true, result: await module[message.name](message.args) } };
    } catch (error) {
      return { reply: { id: message.id, ok: false, report: error.report ?? null, fix: error.fix ?? null, error: `${error.name}: ${error.message}`, stack: error.stack } };
    }
  },
};

parentPort.on('message', async (message) => {
  const answer = Object.hasOwn(ops, message.op) ? await ops[message.op](message) : geometry.handle(message);
  if (answer) parentPort.postMessage(answer.reply, answer.transfer ?? []);
});
