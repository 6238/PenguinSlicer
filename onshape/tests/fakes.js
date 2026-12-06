// The fakes of the browser half's tests: the clock a test moves (the wizard's clock seam's shape,
// wizard/src/seams/clock.js), the module that makes requests (the wizard's api's shape, its
// `request`, `get` and `post` resolving to {ok, status, body, header} or {ok: false, report}), and
// the window's message seam. Each lets a test put events in an exact order.

export async function settle() {
  for (let i = 0; i < 10; i += 1) await new Promise((resolve) => setImmediate(resolve));
}

export class FakeClock {
  constructor(start = 1_000_000) {
    this.t = start;
    this.timers = new Map();
    this.seq = 0;
  }

  now() { return this.t; }

  after(ms, fn) {
    this.seq += 1;
    this.timers.set(this.seq, { at: this.t + Math.max(0, ms), fn, seq: this.seq });
    return this.seq;
  }

  cancel(handle) { this.timers.delete(handle); }

  async advance(ms) {
    const end = this.t + ms;
    await settle();
    for (;;) {
      let next = null;
      for (const timer of this.timers.values()) {
        if (timer.at <= end && (!next || timer.at < next.at || (timer.at === next.at && timer.seq < next.seq))) next = timer;
      }
      if (!next) break;
      this.timers.delete(next.seq);
      this.t = next.at;
      next.fn();
      await settle();
    }
    this.t = end;
    await settle();
  }
}

// The module that makes requests: each request is recorded and answered by the next step the
// test scripted for its path, else by `fallback`. A step is an answer object, or 'hold' (the
// test releases it with `release(answer)`).
export class FakeApi {
  constructor() {
    this.requests = [];
    this.scripts = new Map();
    this.fallback = new Map();
    this.held = [];
  }

  script(path, ...answers) {
    if (!this.scripts.has(path)) this.scripts.set(path, []);
    this.scripts.get(path).push(...answers);
    return this;
  }

  request(method, path, options = {}) {
    const record = { method, path, options, json: options.json };
    this.requests.push(record);
    if (options.onAttempt) options.onAttempt();
    const queue = this.scripts.get(path);
    const step = queue && queue.length ? queue.shift() : (this.fallback.get(path) ?? { ok: true, status: 204, body: null });
    if (step === 'hold') {
      return new Promise((resolve) => this.held.push({ record, resolve }));
    }
    return Promise.resolve(typeof step === 'function' ? step(record) : step);
  }

  get(path, options) { return this.request('GET', path, options); }
  post(path, options) { return this.request('POST', path, options); }

  made(path) { return this.requests.filter((r) => r.path === path); }
}

// An answer with headers, as the wizard's api gives a success.
export function answer(status, body, headers = {}) {
  const lower = Object.fromEntries(Object.entries(headers).map(([k, v]) => [k.toLowerCase(), v]));
  return { ok: true, status, body, header: (name) => lower[name.toLowerCase()] ?? null };
}

// The lines of the page, as `createLines` keeps them, for a test of a module that writes lines.
export function recordingLines() {
  const lines = [];
  return { lines, add(kind, fields = {}) { lines.push({ kind, ...fields }); }, flush() {}, of: (kind) => lines.filter((l) => l.kind === kind) };
}

// The window's message seam: `post(message, targetOrigin)` records each message sent; `hear`
// plays a message event to the handler `listen` was given.
export function fakeWindow() {
  const sent = [];
  let handler = null;
  return {
    sent,
    post: (message, targetOrigin) => sent.push({ message: structuredClone(message), targetOrigin }),
    listen: (h) => { handler = h; },
    hear: (data, { origin = 'https://cad.onshape.com', fromParent = true } = {}) => handler({ data, origin, fromParent }),
    names: () => sent.map((s) => s.message.messageName),
  };
}
