// The calls: each gets its own seams and its own set of the page's objects (opening.js), runs its tool
// and is answered once. Calls run side by side and share nothing but the tools, the geometry pool and
// the table of settings.
import { badInput } from '../src/sentences/tool-sentences.js';
import { inputFault } from './inputs.js';
import { createTables, openCall } from './opening.js';
import { createPictures } from './pictures/index.js';
import { ToolRefusal, errorOf } from './refusal.js';
import { callClock } from './seams/clock.js';
import { createTransport } from './seams/transport.js';

// The minutes that `timeZone` is behind UTC at the moment `ms`, as Date's getTimezoneOffset counts.
export function offsetAt(timeZone, ms) {
  const parts = Object.fromEntries(new Intl.DateTimeFormat('en-US', {
    timeZone, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', second: 'numeric',
  }).formatToParts(ms).map(({ type, value }) => [type, Number(value)]));
  const local = Date.UTC(parts.year, parts.month - 1, parts.day, parts.hour, parts.minute, parts.second);
  return Math.round((Math.floor(ms / 1000) * 1000 - local) / 60_000);
}

// createCalls({tools, pool, send, clock, log, random}):
//   send(head, bodies)   sends the front server a message (messages.js)
//   log(line)            a line of the log, an object with `event`
// Gives take(head, bodies), which takes each message of the front server's.
export function createCalls({ tools, pool, send, clock, log = () => {}, random = Math.random }) {
  const byName = new Map(tools.map((tool) => [tool.name, tool]));
  const calls = new Map();
  const tableOf = createTables();

  function start(head, bodies) {
    const { call: id, input = {}, plate = null } = head;
    const own = callClock(clock);
    const lease = pool.lease(head.user.id);
    const waiting = new Map();
    let asked = 0;
    let over = false;
    const end = () => {
      over = true;
      calls.delete(id);
      own.stop();
      lease.release();
    };
    // A question of the front server. Once the call is over nothing more is asked, and what waited
    // for an answer waits for good, with nobody waiting for it.
    const ask = (message, body) => new Promise((resolve) => {
      if (over) return;
      asked += 1;
      waiting.set(asked, resolve);
      send({ call: id, request: asked, ...message }, body ? [body] : []);
    });
    calls.set(id, {
      end,
      answer({ request, status, headers = {} }, [body = new Uint8Array(0)]) {
        const resolve = waiting.get(request);
        waiting.delete(request);
        resolve?.({ status, headers, body });
      },
    });

    const user = { id: head.user.id, name: head.user.name, timeZone: head.user.time_zone ?? 'UTC', configurations: head.user.configurations };
    const now = clock.now();

    async function run() {
      const tool = byName.get(head.tool);
      const fault = inputFault(tool.inputSchema, input);
      if (fault) throw new ToolRefusal(badInput(fault.where, fault.why));
      const offsetMin = offsetAt(user.timeZone, now);
      const opened = await openCall({
        user, document: plate, plate: tool.needsPlate === 'new' || (Boolean(tool.needsPlate) && plate !== null),
        transport: createTransport({ ask: ({ body, ...request }) => ask({ kind: 'request', ...request }, body) }),
        askPart: (sha256, units) => ask({ kind: 'part', sha256, units }),
        port: lease.port, clock: own, offsetMin, tableOf, log, random,
      });
      const inThread = (module, name, args) => lease.run(module, name, args);
      const given = await tool.run({
        input, files: (head.files ?? []).map((file, n) => ({ ...file, bytes: bodies[n] })), user, wizard: opened.wizard,
        pictures: createPictures({ wizard: opened.wizard, inThread }),
        now, offsetMin, offsetAt: (ms) => offsetAt(user.timeZone, ms), inThread,
        log: (line) => log({ ...line, call: id, user_key: user.id }),
      });
      return { given, changed: await opened.changed() };
    }

    run().then(({ given: { structured, pictures = [], wait = null }, changed }) => {
      // what a tool made of a part too heavy is not to be trusted, and its plate is not kept
      if (lease.tooHeavy()) throw new ToolRefusal(lease.tooHeavy());
      if (over) return;
      send({
        kind: 'done', call: id, structured,
        pictures: pictures.map((p) => (p.format ? { format: p.format } : { mime_type: p.mimeType })),
        ...(changed ? { plate: { document: changed.document, new_parts: changed.newParts.map(({ sha256, units }) => ({ sha256, units })) } } : {}),
        ...(wait ? { wait } : {}),
      }, [...pictures.map((p) => p.data), ...(changed ? changed.newParts.map((p) => p.bytes) : [])]);
    }).catch((error) => {
      if (over) return;
      const refusal = lease.tooHeavy() ? new ToolRefusal(lease.tooHeavy()) : error;
      const refused = refusal instanceof ToolRefusal;
      if (!refused) log({ event: 'claude_engine', what: 'fault', call: id, tool: head.tool, exception_message: `${error.name}: ${error.message}`, trace: error.stack });
      send({
        kind: 'done', call: id, structured: null, pictures: [],
        error: refused ? errorOf(refusal) : { code: 'claude.unexpected', detail: `${error.name}: ${error.message}` },
      });
    }).finally(end);
  }

  return {
    take(head, bodies) {
      if (head.kind === 'call') start(head, bodies);
      else if (head.kind === 'answer') calls.get(head.call)?.answer(head, bodies);
      else if (head.kind === 'end') calls.get(head.call)?.end();
    },
  };
}
