// The front server's half of the plate engine, for the engine's tests: it takes the engine's messages
// as bytes, plays the calls' requests on the fake front server, keeps the plates and answers. The tools
// are the test's own, so that a test says what a call does.
import { createHash } from 'node:crypto';

import { createCalls } from '../../engine/calls.js';
import { createGeometryPool } from '../../engine/geometry-pool.js';
import { createDecoder, encode } from '../../engine/messages.js';
import { FakeClock } from '../fakes/clock.js';
import { FakeFrontServer, choosingExample } from '../fakes/front_server.js';
import { boxFile } from '../fakes/stl.js';

export const ME = choosingExample('wizard-front/me.json');
export const ALEX = { id: ME.user.id, name: ME.user.name, time_zone: 'America/Los_Angeles', configurations: ME.configurations };
export const SAM = { id: '5f0c2a9e1b7d4c3a8e6f5678', name: 'Sam Rivera', time_zone: 'Europe/Paris', configurations: ME.configurations };

export const sha = (bytes) => createHash('sha256').update(new Uint8Array(bytes)).digest('hex');

// A file as the page's Parts step takes one.
export const fileOf = (name, bytes) => ({ name, size: bytes.byteLength, arrayBuffer: async () => bytes });

// Adds a box under `name` to the call's plate and waits until it lies on it.
export async function addBox(wizard, name, size = [20, 10, 5]) {
  const bytes = boxFile(name, size);
  wizard.parts.setUnits('mm');
  await wizard.parts.addFiles([fileOf(`${name}.stl`, bytes)]);
  await wizard.settled();
  return `${sha(bytes)}.mm`;
}

export const tool = (name, run, more = {}) => ({
  name, title: name, description: name, readOnly: false, destructive: false, idempotent: false, needsPlate: true,
  inputSchema: { type: 'object', properties: { plate: { type: 'string' } }, additionalProperties: true }, outputSchema: { type: 'object' }, run, ...more,
});

// createBench(tools, {threads}): call(name, {user, plate, input, files}) resolves to the call's `done`,
// with `id`. `plates` holds each plate's {document, parts} by user and name, kept when a call changed it.
// front(user) is the fake front server of a user, made at its first request.
export function createBench(tools, { threads = 2, poolClock } = {}) {
  const clock = new FakeClock();
  const lines = [];
  const pool = createGeometryPool({ threads, log: (line) => lines.push(line), ...(poolClock ? { clock: poolClock } : {}) });
  const fronts = new Map();
  const plates = new Map();
  const open = new Map();
  const toEngine = createDecoder((head, bodies) => calls.take(head, bodies));
  const say = (head, bodies) => { for (const piece of encode(head, bodies)) toEngine.push(piece); };
  const fromEngine = createDecoder((head, bodies) => { heard(head, bodies); });
  const calls = createCalls({
    tools, pool, clock, log: (line) => lines.push(line), random: () => 0.5,
    send: (head, bodies) => { for (const piece of encode(head, bodies)) fromEngine.push(piece); },
  });
  const front = (user) => {
    if (!fronts.has(user.id)) fronts.set(user.id, new FakeFrontServer());
    return fronts.get(user.id);
  };
  const keyOf = (user, plate) => `${user.id}/${plate}`;
  const bench = {
    clock, lines, pool, plates, front, messages: [], refusedParts: new Map(),
    plate: (user, name) => plates.get(keyOf(user, name)) ?? null,
    begin(name, { user = ALEX, plate = null, input = {}, files = [] } = {}) {
      const id = `c${open.size + 1}`;
      const kept = plate ? plates.get(keyOf(user, plate)) : null;
      const done = new Promise((resolve) => { open.set(id, { user, plate, resolve }); });
      say({
        kind: 'call', call: id, tool: name, input, user, ...(kept ? { plate: kept.document } : {}),
        ...(files.length ? { files: files.map((f) => ({ name: f.name, sha256: sha(f.bytes) })) } : {}),
      }, files.map((f) => f.bytes));
      return { id, done, end: () => say({ kind: 'end', call: id }) };
    },
    call: (name, how) => bench.begin(name, how).done,
    close: () => pool.close(),
  };

  async function heard(head, bodies) {
    bench.messages.push(head);
    const { user, plate, resolve } = open.get(head.call);
    const answer = (status, headers, body) => say({ kind: 'answer', call: head.call, request: head.request, status, headers }, [body]);
    if (head.kind === 'request') {
      const body = bodies[0] && (head.headers['Content-Type'] === 'application/json' ? new TextDecoder().decode(bodies[0]) : bodies[0].buffer);
      const given = await front(user).transport.send({ method: head.method, path: head.path, headers: head.headers, body });
      answer(given.status, { 'X-PenguinSlicer-Version': given.header('x-penguinslicer-version') }, await given.bytes());
    } else if (head.kind === 'part') {
      const refusal = bench.refusedParts.get(head.sha256);
      if (refusal) { answer(503, {}, new TextEncoder().encode(JSON.stringify(refusal))); return; }
      answer(200, {}, plates.get(keyOf(user, plate)).parts.get(`${head.sha256}.${head.units}`));
    } else {
      const pictures = bodies.slice(0, head.pictures.length);
      if (head.plate) {
        const key = keyOf(user, plate ?? head.plate.document.stored.plate_id);
        const parts = new Map(plates.get(key)?.parts);
        head.plate.new_parts.forEach((part, n) => parts.set(`${part.sha256}.${part.units}`, bodies[pictures.length + n]));
        plates.set(key, { document: head.plate.document, parts });
      }
      resolve({ ...head, pictures: head.pictures.map((p, n) => ({ ...p, data: pictures[n] })) });
    }
  }
  return bench;
}
