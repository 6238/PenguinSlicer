// The plate engine: a program the front server starts, which runs the page's own code for Claude's
// tools. It speaks the messages of messages.js over its standard input and output; each line of its
// standard error is a line of the log, one JSON object. It ends when its standard input does.
import './seams/no-network.js';
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

import { realClock } from '../src/seams/clock.js';
import { createCalls } from './calls.js';
import { createGeometryPool } from './geometry-pool.js';
import { createDecoder, encode } from './messages.js';
import { loadTools } from './tools/index.js';

// Which code runs: the start of the SHA-256 over every file of the engine and of the page.
function codeId() {
  const hash = createHash('sha256');
  for (const folder of ['./', '../src/']) {
    const root = new URL(folder, import.meta.url);
    const files = readdirSync(fileURLToPath(root), { recursive: true }).filter((name) => name.endsWith('.js')).sort();
    for (const name of files) hash.update(name).update(readFileSync(new URL(name, root)));
  }
  return hash.digest('hex').slice(0, 12);
}

const log = (line) => { process.stderr.write(`${JSON.stringify(line)}\n`); };
const send = (head, bodies) => { for (const piece of encode(head, bodies)) process.stdout.write(piece); };

// The page's code leaves promises behind when a call is over, and a fault in one call ends no other.
for (const event of ['unhandledRejection', 'uncaughtException']) {
  process.on(event, (error) => log({ event: 'claude_engine', what: 'fault', exception_message: String(error), trace: error?.stack ?? null }));
}

const tools = await loadTools();
const pool = createGeometryPool({
  log,
  // the pool's own code cannot run: the front server starts the engine again, with its waits
  broken(error) { log({ event: 'claude_engine', what: 'fault', exception_message: String(error), trace: error.stack }); process.exit(1); },
});
const calls = createCalls({ tools, pool, send, clock: realClock, log });
const decoder = createDecoder((head, bodies) => calls.take(head, bodies));
process.stdin.on('data', (chunk) => decoder.push(chunk));
process.stdin.on('end', () => process.exit(0));
// (the front server is gone: there is nobody to answer)
process.stdout.on('error', () => process.exit(0));

send({
  kind: 'ready', code: codeId(),
  tools: tools.map(({ name, title, description, readOnly, destructive, idempotent, inputSchema, outputSchema, needsPlate }) => ({
    name, title, description, readOnly, destructive, idempotent, inputSchema, outputSchema, needsPlate,
  })),
});
