// The geometry pool: the threads on which geometry, drawing and the reading of files run, so that
// one heavy part holds nobody else's call.
//
// A call has one thread to itself from its first question until the call is over, since the thread
// holds the parts it read. A question that takes longer than LIMIT_MS of its thread, or more than
// MEMORY_MB, ends the thread, which is made again: the question and every later one of that call are
// answered claude.part_too_heavy, and lease.tooHeavy() says so. The time a call waits for a thread is
// not counted.
import { Worker } from 'node:worker_threads';

import { realClock } from '../src/seams/clock.js';
import { partTooHeavy } from '../src/sentences/tool-sentences.js';
import { ToolRefusal } from './refusal.js';

export const THREADS = 4;
export const LIMIT_MS = 40_000;
export const MEMORY_MB = 1024;

// createGeometryPool({threads, limitMs, memoryMb, clock, log, broken}):
//   log(line)      told {event, what: 'thread_ended', ms, op, why} of each thread ended
//   broken(error)  a thread failed while it worked for nobody, so its code cannot run
//   lease()        a call's use of the pool:
//     port                      the worker seam's form (src/seams/worker.js), for createGeometryClient
//     run(module, name, args)   runs a module's function in the thread; resolves to what it gives
//     tooHeavy()                the claude.part_too_heavy report once a question was too heavy, or null
//     release()                 the call is over: the thread goes to the next call, once the question
//                               in hand is answered
//   close()        ends every thread; resolves once they are gone
export function createGeometryPool({ threads = THREADS, limitMs = LIMIT_MS, memoryMb = MEMORY_MB, clock = realClock, log = () => {}, broken = (error) => { throw error; } } = {}) {
  const idle = [];
  const waiting = [];            // the leases waiting for a thread, in order
  const all = new Set();

  function start() {
    const thread = {
      worker: new Worker(new URL('./geometry-thread.js', import.meta.url), { resourceLimits: { maxOldGenerationSizeMb: memoryMb } }),
      keys: new Set(),           // the parts it was asked to read, for choosing among idle threads
      lease: null,
    };
    thread.worker.on('message', (reply) => thread.lease?.answered(reply));
    thread.worker.on('error', (error) => {
      const { lease } = thread;
      all.delete(thread);
      if (!lease) { broken(error); return; }
      lease.died(error);
    });
    all.add(thread);
    free(thread);
  }

  function free(thread) {
    thread.lease = null;
    const next = waiting.shift();
    if (next) next.given(thread);
    else idle.push(thread);
  }

  function takeThread(lease, key) {
    const at = Math.max(0, idle.findIndex((thread) => thread.keys.has(key)));
    const [thread] = idle.splice(at, 1);
    if (thread) lease.given(thread);
    else waiting.push(lease);
  }

  function lease() {
    let thread = null;
    let asked = false;           // whether a thread was asked for
    let over = false;
    let now = null;              // the question in hand: {message, settle, fail, timer, since}
    const queue = [];
    let heavy = null;            // the report, once a question was too heavy
    let failure = null;          // the error, once the thread failed otherwise
    let next = 0;
    let onReply = () => {};
    let onFailure = () => {};

    const refused = (question) => (heavy ? question.settle({ id: question.message.id, ok: false, error: heavy, report: heavy }) : question.fail(failure));

    function pump() {
      if (now || !thread) return;
      now = queue.shift() ?? null;
      if (!now) {
        if (over) { const was = thread; thread = null; free(was); }
        return;
      }
      if (now.message.op === 'read') thread.keys.add(now.message.key);
      now.since = clock.now();
      now.timer = clock.after(limitMs, () => end(partTooHeavy(`${now.message.op}: more than ${limitMs / 1000} s`), 'time'));
      thread.worker.postMessage(now.message);
    }

    // The thread is gone: another is started in its place, and the call gets no more of it.
    function end(report, why) {
      const was = thread;
      const question = now;
      clock.cancel(question?.timer);
      thread = null;
      now = null;
      heavy = report;
      all.delete(was);
      was.lease = null;
      was.worker.terminate();
      if (question) log({ event: 'claude_engine', what: 'thread_ended', why, op: question.message.op, ms: clock.now() - question.since });
      start();
      for (const left of [question, ...queue.splice(0)]) if (left) refused(left);
    }

    function ask(question) {
      if (heavy || failure || over) { queueMicrotask(() => refused(question)); return; }
      queue.push(question);
      if (!asked) { asked = true; takeThread(mine, question.message.key); }
      pump();
    }

    const mine = {
      given(one) {
        thread = one;
        one.lease = mine;
        one.worker.postMessage({ op: 'begin' });
        pump();
      },
      answered(reply) {
        const question = now;
        clock.cancel(question.timer);
        now = null;
        question.settle(reply);
        pump();
      },
      died(error) {
        failure = error;
        end(error.code === 'ERR_WORKER_OUT_OF_MEMORY' ? partTooHeavy(`more than ${memoryMb} MB`) : null, error.code ?? error.name);
      },
      port: {
        post: (message) => ask({ message, settle: (reply) => onReply(reply), fail: (error) => onFailure(error) }),
        listen(reply, fail) { onReply = reply; onFailure = fail; },
      },
      run: (module, name, args) => new Promise((resolve, reject) => {
        next += 1;
        ask({
          message: { op: 'run', id: next, module: String(module), name, args },
          settle(reply) {
            if (reply.ok) { resolve(reply.result); return; }
            if (reply.report) { reject(new ToolRefusal(reply.report, { fix: reply.fix ?? null })); return; }
            const error = new Error(reply.error);
            error.stack = reply.stack;
            reject(error);
          },
          fail: reject,
        });
      }),
      tooHeavy: () => heavy,
      release() {
        if (over) return;
        over = true;
        const at = waiting.indexOf(mine);
        if (at >= 0) waiting.splice(at, 1);
        queue.length = 0;
        pump();
      },
    };
    return { port: mine.port, run: mine.run, tooHeavy: mine.tooHeavy, release: mine.release };
  }

  for (let i = 0; i < threads; i += 1) start();
  return {
    lease,
    async close() { await Promise.all([...all].map(({ worker }) => worker.terminate())); },
  };
}
