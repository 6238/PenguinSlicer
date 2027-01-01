// The module that makes every request of the page's (wizard/README-details.md, "Every request:
// headers, answers and retrying"), so that each rule of the contract's "Rules for every
// request" is written once:
// - X-PenguinSlicer-Page, the page's own version, on every request;
// - X-PenguinSlicer-Group, the current group, on every request that acts for a group;
// - X-PenguinSlicer-Wizard: 1, the wizard's mark, on every POST, PUT and DELETE;
// - every answer's X-PenguinSlicer-Version told to whoever listens (reloading for a new version);
// - retrying, quietly and then on the panel line, through the retry board (retry.js).
// The page never reads the cookie; the browser attaches it. It reaches the network only through
// the transport seam and the time only through the clock seam.
import { ATTEMPT_TIMEOUT_S, ONSHAPE_TRIES, RETRY_TOTAL_S, ROW_SLOW_S, UPLOAD_ATTEMPT_TIMEOUT_S } from './page-constants.js';
import {
  ASKED_TO_WAIT, SPENDS_NO_CALL, createRetryBoard, isOlderServersRefusal, isQuietRetry, retryWaitS, spendsOnshapeCall, windowOpensAt,
} from './retry.js';
import { isNewer } from './reloading.js';
import { badAnswer } from './sentences.js';

// The refusal that sends the page on the sign-in trip (signing-in.js).
const NOT_SIGNED_IN = 'front.not_signed_in';
// The refusal of a configuration, which makes the page read the user's again (groups.js).
const GROUP_NOT_ALLOWED = 'front.group_not_allowed';
// The requests that act for no group (the contract's "Group: none"; the catalog's two
// pass-throughs are "none" in its table of the requests of stage 1).
const NO_GROUP = new Set(['/api/me', '/api/settings-table', '/api/signout', '/api/catalog/entries', '/api/catalog/offered', '/api/configurations']);
// The requests that change something carry the wizard's mark; PATCH from several printers (a
// printer's form, a printer connector's rename).
const CHANGING = new Set(['POST', 'PUT', 'PATCH', 'DELETE']);
// The page's own polling of the printer (phase 5): a 429 delivery.rate_limited to one of these is
// asked again once its Retry-After has passed, shown nowhere, never counted toward RETRY_TOTAL_S and
// never bringing up the panel line (the contract's table of the printer's codes). The same code to
// any other request is its caller's to show.
const RATE_LIMITED = 'delivery.rate_limited';
const POLLED = /^\/api\/printer(\/mine|\/deliveries\/[^/]+)?$/;
// The wait for a Retry-After that is missing or cannot be read (the contract always sends one).
const RATE_LIMITED_FALLBACK_S = 1;

export function isRateLimitedPoll(method, path, report) {
  return method === 'GET' && report.code === RATE_LIMITED && POLLED.test(path.split('?')[0]);
}

function isErrorReport(body) {
  return body !== null && typeof body === 'object' && typeof body.code === 'string'
    && typeof body.message === 'string' && typeof body.remedy === 'string';
}

// The seconds a Retry-After asks for: whole seconds, or an HTTP date reckoned on the page's own
// clock from the moment the answer arrived; 0 when it is missing, past or cannot be read.
export function retryAfterS(value, nowMs) {
  if (value === null || value === undefined) return 0;
  const trimmed = String(value).trim();
  if (/^\d+(\.\d+)?$/.test(trimmed)) return Number(trimmed);
  const at = Date.parse(trimmed);
  return Number.isFinite(at) ? Math.max(0, (at - nowMs) / 1000) : 0;
}

// What one attempt gave: {answer: result} when the front server answered for good, or
// {retry: true, retryAfterS} when the attempt counts as failed and is made again.
// The attempt's time runs from sending until the headers arrive; then, while the body is read,
// the attempt fails only when no bytes arrive for that same time. So a body that stalls fails
// quietly, and a large one (a sliced file of up to 50 MB) arriving slowly is read to its end.
// A progress stream (expect 'stream') is handed over once its headers arrive: the attempt's time
// covers only those, and its caller's signal goes on ending it while the caller reads it.
async function attemptOnce({ transport, clock, method, path, headers, body, timeoutS, expect, tellVersion, stop, keepalive = false, pageVersion = null }) {
  const controller = new AbortController();
  const stopIt = () => controller.abort();
  if (stop) stop.addEventListener('abort', stopIt, { once: true });
  let handedOver = false;
  let timer = null;
  let timedOut = false;
  const arm = () => {
    if (timer !== null) clock.cancel(timer);
    timer = clock.after(timeoutS * 1000, () => { timedOut = true; controller.abort(); });
  };
  arm();
  try {
    let answer;
    try {
      answer = await transport.send({ method, path, headers, body, signal: controller.signal, ...(keepalive ? { keepalive } : {}) });
    } catch {
      // no answer: the connection failed, or the attempt's time ran out after it was sent (the
      // front server may have received it: `reached`, for the three tries of rule 5)
      return { retry: true, reached: timedOut };
    }
    const version = answer.header('X-PenguinSlicer-Version');
    if (!version) return { retry: true };           // not the front server's answer (the gap of a deploy)
    tellVersion(version);
    const success = answer.status >= 200 && answer.status < 300;
    if (success && expect === 'stream') {
      handedOver = true;
      return { answer: { ok: true, status: answer.status, stream: { chunks: (onChunk) => answer.chunks(onChunk) } } };
    }
    // While the body is read, each arrival of bytes gives the attempt its time afresh: a body
    // that stalls is aborted by the timer and, like one cut off partway by a restart, makes the
    // attempt fail quietly.
    let content = null;
    let text = '';
    if (answer.status !== 204) {
      arm();
      try {
        if (success && expect === 'bytes') content = await answer.bytes(arm);
        else text = await answer.text(arm);
      } catch {
        return { retry: true, reached: true };      // the body stalled or was cut off
      }
      if (!(success && expect === 'bytes')) {
        try {
          content = JSON.parse(text);
        } catch {
          return { answer: { ok: false, status: answer.status, report: badAnswer(path, answer.status, text) } };
        }
      }
    }
    // a success's own headers stay readable (a part from Onshape names itself in them, phase 4)
    if (success) {
      const done = { ok: true, status: answer.status, body: content };
      Object.defineProperty(done, 'header', { value: (name) => answer.header(name), enumerable: false });
      return { answer: done };
    }
    if (!isErrorReport(content)) {
      return { answer: { ok: false, status: answer.status, report: badAnswer(path, answer.status, text) } };
    }
    // a refusal by a front server older than the page of what only the page's own release takes,
    // during a deploy's overlap: retried quietly until the page's own front server answers
    if (isQuietRetry(content, path) || (isOlderServersRefusal(method, path, content) && isNewer(pageVersion, version))) {
      return { retry: true, reached: true, retryAfterS: retryAfterS(answer.header('Retry-After'), clock.now()), status: answer.status, report: content };
    }
    if (isRateLimitedPoll(method, path, content)) {
      const wait = retryAfterS(answer.header('Retry-After'), clock.now());
      return { pause: true, retryAfterS: wait > 0 ? wait : RATE_LIMITED_FALLBACK_S };
    }
    // a refusal that names a wait (printer delivery's limits) carries it, for the caller that
    // keeps its control off for that long
    const after = answer.header('Retry-After');
    if (after !== null && after !== undefined) {
      return { answer: { ok: false, status: answer.status, report: content, retryAfterS: retryAfterS(after, clock.now()) } };
    }
    return { answer: { ok: false, status: answer.status, report: content } };
  } finally {
    if (timer !== null) clock.cancel(timer);
    if (stop && !handedOver) stop.removeEventListener('abort', stopIt);
  }
}

// createApi({transport, clock, version, currentGroup, random, signIn}):
//   signIn (signing-in.js): told an answer front.not_signed_in, `refused(report)`, which is true
//     when the page leaves on the sign-in trip (the request then never resolves), and every other
//     answer of the front server, `answered()`. Not told on a report about the page (`once`).
//   groupRefused (groups.js): asked at an answer front.group_not_allowed to a request made for the
//     configuration in use, `refused(group)`, which resolves true once another is in use: the
//     request is then made again for it, or, when it named its own configuration, given the refusal.
//   request(method, path, options) resolves to {ok: true, status, body} or
//     {ok: false, status, report}, the report an error report shown as it is. It retries every
//     quiet failure until it is answered, never giving up: after RETRY_TOTAL_S it waits for Try
//     again (or for another request's answer). Options: json (a body sent as JSON), bytes (a
//     body sent as it is), upload (the longer attempt time), expect ('json' or 'bytes'),
//     onSlow (called once, ROW_SLOW_S after the first failure), once (the page's reports about
//     itself: one attempt, and {ok: false, dropped: true} on any failure), single (one attempt
//     whose answer, a success or a refusal, is given as it is, and {ok: false, dropped: true}
//     when none came: the fetch of a printer's three values, never retried), signal (an
//     AbortSignal: its caller no longer wants the request, as when a part is removed while its
//     upload is retried; the attempt being made is aborted, no other is made, the request leaves
//     the panel line and resolves to {ok: false, stopped: true}), failingSince (a moment, in
//     the clock's milliseconds: the request counts as failing since then before its first
//     attempt, as a progress stream that has been silent too long does, so that the panel line
//     follows from that moment), onAttempt (told before each attempt, so that a caller knows a
//     request was sent again after an answer was lost: a pairing and a send, phase 5), group (a
//     configuration's id sent as X-PenguinSlicer-Group in place of the one in use, by a caller that
//     drops or shows a refusal of it itself). A refusal
//     whose answer has a Retry-After header carries its seconds as `retryAfterS`. With expect 'stream' (a progress stream) a success resolves
//     once its headers arrive to {ok: true, status, stream}, stream.chunks(onChunk) reading its
//     body piece by piece until it ends, and `signal` ending it.
//   From phase 4, inside Onshape's panel: extraHeaders(method, path, options), when given, adds
//     the headers of a page in Onshape's panel to every request (panel-headers.js), reading the
//     request's options (withoutOnshapeUser); the option timeoutS sets one attempt's time (a pick
//     from Onshape, 90 s); keepalive asks the browser to finish the request after the page is left
//     (the page's lines); trip: false makes a front.not_signed_in an answer like any other, for the
//     question of who is signed in after a trip by Connect. signIn.refused(report) may answer a
//     promise: the request then waits for it and is made again (a trip by Connect that ended
//     signed in), counted afresh. A success's own headers are read with its `header(name)`.
//   get, post, put: request with that method.
//   link(path): a plain link's address, naming the current group in its query.
//   forConfiguration(configuration): request, get, post, put and link acting for the configuration
//     whose id `configuration()` gives, in place of the current group.
//   pending(): the requests sent and not yet answered.
//   waiting(): of those, the ones waiting between attempts or for Try again.
//   onVersion(listener): told every answer's X-PenguinSlicer-Version.
//   heard(version): a version heard otherwise, as a progress stream's `version` event, told the same way.
//   onSettled(listener): told each time the last pending request ends.
//   board: the retry board, for the panel line.
//   guard: the loop guard (loop-guard.js), when given: a request whose method and path are past
//     its ceiling resolves at once to {ok: false, stopped: true, guarded: true}, nothing sent;
//     the option unguarded (the guard's own report) passes it.
export function createApi({ transport, clock, version, currentGroup = () => null, random = Math.random, signIn = null, groupRefused = null, extraHeaders = null, guard = null }) {
  const board = createRetryBoard(clock);
  const versionListeners = new Set();
  const settledListeners = new Set();
  let pending = 0;
  let waiting = 0;

  function headersFor(method, path, options) {
    const headers = { 'X-PenguinSlicer-Page': version };
    const group = options.group !== undefined ? options.group : currentGroup();
    if (group && !NO_GROUP.has(path.split('?')[0])) headers['X-PenguinSlicer-Group'] = group;
    if (CHANGING.has(method)) headers['X-PenguinSlicer-Wizard'] = '1';
    if (options.json !== undefined) headers['Content-Type'] = 'application/json';
    else if (options.bytes !== undefined) headers['Content-Type'] = 'application/octet-stream';
    if (extraHeaders) Object.assign(headers, extraHeaders(method, path, options));
    return headers;
  }

  // Resolves after `ms` on the clock, or at once when `signal` aborts.
  function pauseFor(ms, signal) {
    return new Promise((resolve) => {
      let timer = null;
      const done = () => {
        if (timer !== null) clock.cancel(timer);
        if (signal) signal.removeEventListener('abort', done);
        resolve();
      };
      timer = clock.after(ms, () => { timer = null; done(); });
      if (signal) signal.addEventListener('abort', done, { once: true });
    });
  }

  async function request(method, path, options = {}) {
    const { json, bytes, upload = false, expect = 'json', onSlow = null, slowAfterS = ROW_SLOW_S, once = false, single = false, signal = null, failingSince = null, onAttempt = null, timeoutS = null, keepalive = false, trip = true } = options;
    // Whether the attempt just made could spend a call to Onshape (rule 5), from its own headers.
    let spends = false;
    // The configuration the attempt just made acted for, or null.
    let sentFor = null;
    const attempt = () => {
      if (onAttempt) onAttempt();
      const headers = headersFor(method, path, options);
      sentFor = headers['X-PenguinSlicer-Group'] ?? null;
      spends = spendsOnshapeCall(method, path, headers);
      return attemptOnce({
        transport, clock, method, path, headers,
        body: json !== undefined ? JSON.stringify(json) : bytes,
        timeoutS: timeoutS ?? (upload ? UPLOAD_ATTEMPT_TIMEOUT_S : ATTEMPT_TIMEOUT_S),
        expect,
        tellVersion: (v) => { for (const listener of versionListeners) listener(v); },
        stop: signal,
        keepalive,
        pageVersion: version,
      });
    };
    const STOPPED = { ok: false, stopped: true };
    if (signal && signal.aborted) return STOPPED;
    // The loop guard (loop-guard.js): a path called past its ceiling is refused here, unsent;
    // `unguarded` is the guard's own report, which it cannot block.
    if (guard && !options.unguarded && !guard.allow('request', `${method} ${path.split('?')[0]}`)) {
      return { ok: false, stopped: true, guarded: true };
    }

    pending += 1;
    let entry = null;
    // A stop wakes the request wherever it waits; the loop then sees the signal and ends.
    const stopped = () => board.stop(entry);
    if (signal) signal.addEventListener('abort', stopped, { once: true });
    try {
      if (once || single) {
        const outcome = await attempt();
        if (outcome.answer) board.answered();
        if (single) return outcome.answer ?? { ok: false, dropped: true };
        return outcome.answer && outcome.answer.ok ? outcome.answer : { ok: false, dropped: true };
      }
      let index = 0;
      let slowTimer = null;
      // The request's life on the board: whether another request's answer has woken it (once).
      const life = { woken: false };
      // The moments of its attempts, for the window of RETRY_WINDOW_ATTEMPTS in RETRY_WINDOW_S.
      let attempts = [];
      // Its attempts the front server received, while it spends calls to Onshape (rule 5), and
      // the last error report among them.
      let notAnswered = 0;
      let lastReport = null;
      if (failingSince !== null) entry = board.failed(null, failingSince, life);
      // Waits for Try again, its retries ended at RETRY_TOTAL_S or by Stop; then counted afresh.
      const parkIt = async (byUser) => {
        await board.park(entry, byUser);
        entry = null;
        index = 0;
      };
      // Waits on the board until `at`; 'stop' when Stop ended the wait.
      const waitOnBoard = async (at) => {
        waiting += 1;
        try {
          return await board.waitUntil(entry, at);
        } finally {
          waiting -= 1;
        }
      };
      try {
        for (;;) {
          if (signal && signal.aborted) { board.stop(entry); return STOPPED; }
          // No sequence is fast for long: whatever woke it, an attempt waits while the request
          // has made RETRY_WINDOW_ATTEMPTS in the last RETRY_WINDOW_S.
          const opens = windowOpensAt(attempts, clock.now());
          if (opens > clock.now()) {
            if (!entry) { await pauseFor(opens - clock.now(), signal); continue; }
            if (await waitOnBoard(opens) === 'stop' && !(signal && signal.aborted)) await parkIt(true);
            continue;
          }
          attempts.push(clock.now());
          if (entry) board.attempting(entry);
          const outcome = await attempt();
          if (signal && signal.aborted) { board.stop(entry); return STOPPED; }
          if (outcome.pause) {
            // the front server answered, asking the page's polling to wait: nothing is shown,
            // the request leaves the board, and it is asked again after the wait; its window of
            // attempts is kept, so a short Retry-After never makes it fast for long (rule 8)
            board.done(entry);
            entry = null;
            index = 0;
            board.answered();
            if (signIn) signIn.answered();
            await pauseFor(outcome.retryAfterS * 1000, signal);
            continue;
          }
          if (outcome.answer) {
            board.done(entry);
            board.answered();
            const refusal = outcome.answer.ok ? null : outcome.answer.report;
            if (signIn && trip && refusal && refusal.code === NOT_SIGNED_IN) {
              // the page leaves on the sign-in trip, or shows the failed trip's message: the
              // request waits for nothing, and nothing is shown where it was made. Inside
              // Onshape's panel the trip by Connect answers a promise: once it ends signed in
              // the request is made again, as one that had never failed.
              const verdict = signIn.refused(refusal);
              if (verdict && typeof verdict.then === 'function') {
                await verdict;
                entry = null;
                index = 0;
                attempts = [];
                continue;
              }
              if (verdict) return new Promise(() => {});
            } else if (signIn) {
              signIn.answered();
            }
            // the configuration in use refused: when the user no longer has it, another comes into
            // use (groups.js). A request that named none of its own is then made for that one, as
            // one that had never failed; one that named it goes back to its caller, which drops it
            if (groupRefused && refusal && refusal.code === GROUP_NOT_ALLOWED && sentFor) {
              const moved = sentFor !== currentGroup() || await groupRefused.refused(sentFor);
              if (signal && signal.aborted) return STOPPED;
              if (moved && options.group === undefined && currentGroup() !== sentFor) {
                entry = null;
                index = 0;
                attempts = [];
                continue;
              }
            }
            return outcome.answer;
          }
          // A request that spends a call to Onshape fails at its ONSHAPE_TRIES-th attempt the
          // front server received (SPENDS_NO_CALL aside): the caller tells the user to click
          // again later. A connection that never reached the front server is not counted.
          if (spends && outcome.reached && !(outcome.report && SPENDS_NO_CALL.has(outcome.report.code))) {
            notAnswered += 1;
            if (outcome.report) lastReport = outcome.report;
            if (notAnswered >= ONSHAPE_TRIES) {
              board.done(entry);
              entry = null;
              const report = lastReport ?? badAnswer(path, 0, `no answer within ${timeoutS ?? (upload ? UPLOAD_ATTEMPT_TIMEOUT_S : ATTEMPT_TIMEOUT_S)} s`);
              return { ok: false, status: outcome.status ?? 0, report, triesSpent: true, ...(outcome.retryAfterS > 0 ? { retryAfterS: outcome.retryAfterS } : {}) };
            }
          }
          const now = clock.now();
          if (!entry && onSlow && slowTimer === null) slowTimer = clock.after(slowAfterS * 1000, onSlow);
          entry = board.failed(entry, null, life);
          if (outcome.report && outcome.report.code === ASKED_TO_WAIT && outcome.retryAfterS > 0) {
            waiting += 1;
            try { await board.waitForOnshape(entry, now + outcome.retryAfterS * 1000); } finally { waiting -= 1; }
            entry = null;
            index = 0;
            continue;
          }
          if (entry.stopAsked) { await parkIt(true); continue; }
          // The next attempt: after the wait, but never later than the end of the 300 s, so
          // that the line always counts down to an attempt that will be made; and never before
          // a Retry-After. One that a Retry-After pushes past the 300 s is not made by itself.
          const deadline = entry.firstFailedAt + RETRY_TOTAL_S * 1000;
          const at = Math.max(Math.min(now + retryWaitS(index, random) * 1000, deadline), now + (outcome.retryAfterS ?? 0) * 1000);
          index += 1;
          if (now >= deadline || at > deadline) {
            waiting += 1;
            try { await parkIt(false); } finally { waiting -= 1; }
          } else if (await waitOnBoard(at) === 'stop' && !(signal && signal.aborted)) {
            waiting += 1;
            try { await parkIt(true); } finally { waiting -= 1; }
          }
        }
      } finally {
        if (slowTimer !== null) clock.cancel(slowTimer);
      }
    } finally {
      pending -= 1;
      if (signal) signal.removeEventListener('abort', stopped);
      if (pending === 0) for (const listener of [...settledListeners]) listener();
    }
  }

  const linkFor = (path, group) => (group ? `${path}${path.includes('?') ? '&' : '?'}group=${encodeURIComponent(group)}` : path);

  return {
    request,
    get: (path, options) => request('GET', path, options),
    post: (path, options) => request('POST', path, options),
    put: (path, options) => request('PUT', path, options),
    link: (path) => linkFor(path, currentGroup()),
    // The same requests and links, each acting for the configuration `configuration` gives at the
    // moment of the request, whichever is in use: a printer's own, or the one the configuration
    // area shows. A call's own option `group` still wins.
    forConfiguration(configuration) {
      const named = (options = {}) => ({ group: configuration(), ...options });
      return {
        request: (method, path, options) => request(method, path, named(options)),
        get: (path, options) => request('GET', path, named(options)),
        post: (path, options) => request('POST', path, named(options)),
        put: (path, options) => request('PUT', path, named(options)),
        link: (path) => linkFor(path, configuration()),
      };
    },
    pending: () => pending,
    waiting: () => waiting,
    onVersion(listener) { versionListeners.add(listener); return () => versionListeners.delete(listener); },
    heard(v) { for (const listener of versionListeners) listener(v); },
    // onSettled(listener): told each time the last pending request ends (reloading waits for it).
    onSettled(listener) { settledListeners.add(listener); return () => settledListeners.delete(listener); },
    board,
  };
}
