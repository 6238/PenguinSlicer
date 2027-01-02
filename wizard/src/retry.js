// Retrying (wizard/README-details.md, "Retrying"; the one policy of
// docs/specs/2026-12-06-phase-4-after-first-use-design.md, "Retrying: one policy"): which answers
// are retried quietly, the waits between attempts, the requests that spend a call to Onshape, the
// window that keeps any sequence from being fast for long, and the board that knows every request
// still failing and tells the panel line what to show. The page retries so that a request falling
// in the gap of a deploy is repeated and the user sees a pause, not an error.
import {
  RETRY_FIRST_WAIT_S, RETRY_LONG_WAIT_S, RETRY_MAX_WAIT_S, RETRY_QUIET_S, RETRY_RATIO, RETRY_SPREAD, RETRY_TOTAL_S,
  RETRY_WINDOW_ATTEMPTS, RETRY_WINDOW_S,
} from './page-constants.js';

const QUIET_CODES = new Set([
  'front.slice_unreachable', 'front.state_bucket_unreachable', 'front.too_many_requests', 'front.unexpected',
  // phase 4: a renewal of Onshape's tokens to try again with the cookie as it then stands, and
  // Onshape not answering or asking to wait while a part is picked (never onshape.took_too_long,
  // which a retry would pay for twice)
  'front.sign_in_renewing', 'onshape.unreachable', 'onshape.asked_too_often',
  // a pick still being read: sent again, the repeat joining the read under way
  'onshape.still_reading',
]);

// The refusals a front server older than the page gives, during a deploy's overlap, to what only
// the page's own release takes (the review of the whole of stage 1, finding 4): the catalog's
// entries, a route it lacks, and a submit carrying the configuration's ids, which it passes
// unchanged to the slice service of now, deployed first, which refuses them. From choosing a
// printer: any request naming a configuration the cookie of before does not hold (Only me among
// them), a printer connector moved to another configuration, and a send naming the printer's
// configuration for a sliced file made under another. Each is retried quietly until the page's own
// front server answers; from a front server as new as the page, each is its caller's to show.
const OLDER_REFUSALS = new Map([
  ['POST /api/catalog/entries', 'front.no_such_request'],
  ['POST /api/slices', 'slice.bad_plate_configuration'],
  ['POST /api/printer/deliveries', 'front.slice_unknown'],
]);
const CONNECTOR_CHANGE = /^PATCH \/api\/printer\/connectors\/[^/]+$/;

export function isOlderServersRefusal(method, path, report) {
  if (report.code === 'front.group_not_allowed') return true;
  const request = `${method} ${path.split('?')[0]}`;
  if (report.code === 'front.bad_request' && CONNECTOR_CHANGE.test(request)) return true;
  return OLDER_REFUSALS.get(request) === report.code;
}

// Whether an error report is one the page retries by itself, quietly (the contract's list).
// front.onshape_unreachable is a quiet retry on an /api/ request only.
export function isQuietRetry(report, path) {
  if (report.code === 'front.onshape_unreachable') return path.startsWith('/api/');
  // (the eleventh connection code within an hour: a wait of up to an hour is the user's to know of)
  if (report.code === 'front.too_many_requests' && path === '/api/claude/code') return false;
  return QUIET_CODES.has(report.code);
}

// A request that spends a call to Onshape is tried at most ONSHAPE_TRIES times: every attempt the
// front server received counts (an answered failure of any code, or no answer within the attempt's
// time after it was sent), since the call may have been spent before it failed; but for these
// codes, which the front server answers before any call.
// onshape.still_reading is no try of its own: its repeat joins the one read of the pick, whose
// calls are made once however many requests carry it.
export const SPENDS_NO_CALL = new Set(['front.too_many_requests', 'onshape.still_reading']);

// Onshape asked PenguinSlicer to wait, with a Retry-After: the request waits that long, whatever its
// length, with nothing sent and nothing that wakes it sooner, since a call before then is not made.
export const ASKED_TO_WAIT = 'onshape.asked_too_often';

// Whether one attempt of the request can spend a call to Onshape: a pick (POST /api/onshape/parts)
// and GET /api/me from Onshape's panel (X-PenguinSlicer-In: onshape), for which the front server may
// renew the tokens at Onshape's token address. `headers` are the attempt's own.
export function spendsOnshapeCall(method, path, headers) {
  const route = path.split('?')[0];
  if (method === 'POST' && route === '/api/onshape/parts') return true;
  return method === 'GET' && route === '/api/me'
    && Boolean(headers && headers['X-PenguinSlicer-In'] === 'onshape');
}

// The first wait: RETRY_FIRST_WAIT_S, unless the page's tag `penguinslicer-retry-first-wait-s`
// gives another, which the front server writes only when its PENGUIN_RETRY_FIRST_WAIT_S is given
// (a joined run that waits on no real time). main.js sets it once, at start.
let firstWaitS = RETRY_FIRST_WAIT_S;

// The tag's seconds; RETRY_FIRST_WAIT_S when there is none or it is not a number above zero.
export function retryFirstWaitOf(content) {
  const seconds = typeof content === 'string' && /^\d+(\.\d+)?$/.test(content) ? Number(content) : NaN;
  return seconds > 0 ? seconds : RETRY_FIRST_WAIT_S;
}

export function setRetryFirstWaitS(seconds) {
  firstWaitS = seconds;
}

// The wait after the attempt numbered `index` (from 0) failed, in seconds: each the one before it
// times RETRY_RATIO, from the first, up to RETRY_MAX_WAIT_S (1, 1.4, 2, 2.8, 4, 5.7, 8, 11, 16,
// 23, 32, 45, then 60), each spread by up to a tenth either way so that many pages do not retry
// in step.
export function retryWaitS(index, random) {
  const plain = Math.min(firstWaitS * RETRY_RATIO ** index, RETRY_MAX_WAIT_S);
  return Math.round(plain * (1 + RETRY_SPREAD * (2 * random() - 1)) * 1e6) / 1e6;
}

// The moment (the clock's milliseconds) from which one more attempt keeps a request within
// RETRY_WINDOW_ATTEMPTS attempts in any RETRY_WINDOW_S: `now` when it already is. `times` are the
// moments of the request's attempts so far, oldest first.
export function windowOpensAt(times, now) {
  const recent = times.filter((t) => t > now - RETRY_WINDOW_S * 1000);
  if (recent.length < RETRY_WINDOW_ATTEMPTS) return now;
  return recent[recent.length - RETRY_WINDOW_ATTEMPTS] + RETRY_WINDOW_S * 1000;
}

const same = (a, b) => a.kind === b.kind && a.seconds === b.seconds && a.long === b.long && a.at === b.at;

// Whether the board says that PenguinSlicer's server is slow or cannot be reached.
export const serverLost = (state) => state.kind === 'slow' || state.kind === 'unreachable';

// The board of failing requests. Each request that fails is an entry, from its first failure
// until it is answered; the panel line follows the entry that failed earliest:
//   {kind: 'none'}                 nothing, up to RETRY_QUIET_S after its first failure
//   {kind: 'slow', seconds, long}  amber, counting down to its next attempt (0 while one is made);
//                                  `long` while the wait before that attempt is longer than
//                                  RETRY_LONG_WAIT_S, when the line offers Try now and Stop
//   {kind: 'unreachable'}          red, from RETRY_TOTAL_S, or from Stop, with Try again; and from
//                                  RETRY_QUIET_S when a Retry-After leaves no attempt within
//                                  RETRY_TOTAL_S
//   {kind: 'onshape_wait', seconds, at}  amber, from the first failure, when only requests that
//                                  Onshape asked to wait are left: `seconds` counts down within
//                                  RETRY_MAX_WAIT_S of the next attempt, null before; `at` its moment
// The last attempt is at RETRY_TOTAL_S itself (api.js shortens the last wait), so the amber
// line always counts down to an attempt that will be made.
// When some request of the page's is answered, a request waiting to retry is sent at once, a
// single time in that request's life (its `life`, which outlives its entries); a request stopped
// at RETRY_TOTAL_S or by Stop is not woken. The line goes at that answer when nothing is left on
// it but what the answer woke and attempts being made.
export function createRetryBoard(clock) {
  const entries = new Set();
  const listeners = new Set();
  let hidden = false;
  let shownState = { kind: 'none' };
  let timer = null;

  function earliest() {
    let first = null;
    for (const entry of entries) {
      if (entry.onshapeWait) continue;
      if (!first || entry.firstFailedAt < first.firstFailedAt) first = entry;
    }
    return first;
  }

  // The request Onshape asked to wait whose attempt comes first, or null.
  function nextFromOnshape() {
    let first = null;
    for (const entry of entries) if (entry.onshapeWait && (!first || entry.nextAttemptAt < first.nextAttemptAt)) first = entry;
    return first;
  }

  function onshapeWait() {
    const entry = nextFromOnshape();
    if (!entry) return { kind: 'none' };
    const seconds = Math.max(0, Math.ceil((entry.nextAttemptAt - clock.now()) / 1000));
    return { kind: 'onshape_wait', seconds: seconds <= RETRY_MAX_WAIT_S ? seconds : null, at: entry.nextAttemptAt };
  }

  function state() {
    const shown = serverState();
    return shown.kind === 'none' ? onshapeWait() : shown;
  }

  function serverState() {
    const entry = earliest();
    if (!entry || hidden) return { kind: 'none' };
    const elapsed = clock.now() - entry.firstFailedAt;
    if (elapsed >= RETRY_TOTAL_S * 1000) return { kind: 'unreachable' };
    if (entry.parked && entry.stoppedByUser) return { kind: 'unreachable' };
    if (elapsed < RETRY_QUIET_S * 1000) return { kind: 'none' };
    // parked before its 300 s (a Retry-After past them): no attempt is left to count down to
    if (entry.parked) return { kind: 'unreachable' };
    if (entry.nextAttemptAt === null) return { kind: 'slow', seconds: 0, long: false };
    const seconds = Math.max(0, Math.ceil((entry.nextAttemptAt - clock.now()) / 1000));
    return { kind: 'slow', seconds, long: entry.waitS > RETRY_LONG_WAIT_S };
  }

  // The next moment the shown state can change by the clock alone.
  function nextChange() {
    const now = clock.now();
    const moments = [];
    const waiting = nextFromOnshape();
    if (waiting) {
      const seconds = Math.ceil((waiting.nextAttemptAt - now) / 1000);
      moments.push(waiting.nextAttemptAt - Math.min(seconds - 1, RETRY_MAX_WAIT_S) * 1000);
    }
    const entry = earliest();
    if (entry && !hidden) moments.push(...serverMoments(entry, now));
    const later = moments.filter((m) => m > now);
    return later.length ? Math.min(...later) : null;
  }

  function serverMoments(entry, now) {
    const moments = [entry.firstFailedAt + RETRY_QUIET_S * 1000, entry.firstFailedAt + RETRY_TOTAL_S * 1000];
    if (entry.nextAttemptAt !== null && entry.nextAttemptAt > now) {
      const seconds = Math.ceil((entry.nextAttemptAt - now) / 1000);
      moments.push(entry.nextAttemptAt - (seconds - 1) * 1000);
    }
    return moments;
  }

  function changed() {
    if (timer !== null) { clock.cancel(timer); timer = null; }
    const now = state();
    if (!same(now, shownState)) {
      shownState = now;
      for (const listener of listeners) listener(now);
    }
    const at = nextChange();
    if (at !== null) timer = clock.after(at - clock.now(), changed);
  }

  function wake(entry, how = 'attempt') {
    if (entry.timer !== null) { clock.cancel(entry.timer); entry.timer = null; }
    const resume = entry.resume;
    entry.resume = null;
    if (resume) resume(how);
  }

  return {
    state,
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },

    // A request's attempt failed: its entry, made at its first failure, or at `since` (a moment in
    // the clock's milliseconds) for a request that counts as failing from then. `life` is the
    // request's own, which remembers whether another request's answer has woken it.
    failed(entry, since = null, life = { woken: false }) {
      hidden = false;
      const made = entry ?? {
        firstFailedAt: since ?? clock.now(), nextAttemptAt: null, waitS: 0, timer: null, resume: null,
        parked: false, again: false, stopAsked: false, stoppedByUser: false, life,
      };
      entries.add(made);
      changed();
      return made;
    },

    // An attempt of the entry's request is being made.
    attempting(entry) {
      entry.nextAttemptAt = null;
      changed();
    },

    // Resolves at `at` with 'attempt', or sooner: 'attempt' on Try now or another request's
    // answer, 'stop' on Stop. `waitS` is the whole wait, for the line's links.
    waitUntil(entry, at, waitS = (at - clock.now()) / 1000) {
      entry.nextAttemptAt = at;
      entry.waitS = waitS;
      entry.parked = false;
      return new Promise((resolve) => {
        entry.resume = (how) => resolve(how);
        entry.timer = clock.after(at - clock.now(), () => { entry.timer = null; wake(entry); });
        changed();
      });
    },

    // Onshape asked the request to wait until `at`: resolves then, or when its caller stops it;
    // neither Try now, Stop nor another request's answer ends it. The request leaves the board
    // with it, and is counted afresh.
    waitForOnshape(entry, at) {
      entry.nextAttemptAt = at;
      entry.onshapeWait = true;
      return new Promise((resolve) => {
        entry.resume = () => { entries.delete(entry); resolve(); changed(); };
        entry.timer = clock.after(at - clock.now(), () => { entry.timer = null; wake(entry); });
        changed();
      });
    },

    // No attempt is left within RETRY_TOTAL_S, or Stop ended its retries: resolves on Try again,
    // and the request starts its count afresh. `byUser` for Stop, which shows the red line at once.
    park(entry, byUser = false) {
      entry.nextAttemptAt = null;
      entry.stopAsked = false;
      if (entry.again) {                         // Try again was pressed during the last attempt
        entry.again = false;
        entries.delete(entry);
        changed();
        return Promise.resolve('again');
      }
      entry.parked = true;
      entry.stoppedByUser = byUser;
      if (byUser) hidden = false;
      return new Promise((resolve) => {
        entry.resume = () => { entries.delete(entry); resolve('again'); };
        changed();
      });
    },

    // The entry's request was answered.
    done(entry) {
      if (entry) { wake(entry); entries.delete(entry); changed(); }
    },

    // The entry's request was stopped by its caller: it wakes, leaves the board, and the line
    // follows the requests still failing.
    stop(entry) {
      if (!entry) return;
      wake(entry, 'stop');
      entries.delete(entry);
      changed();
    },

    // Any request of the page's was answered: each request waiting to retry that no answer has
    // woken yet is sent at once, once in its life.
    answered() {
      let left = false;
      for (const entry of [...entries]) {
        if (entry.onshapeWait) continue;
        if (entry.parked) { left = true; continue; }
        if (entry.resume === null) continue;                    // its attempt is being made
        if (entry.life.woken) { left = true; continue; }
        entry.life.woken = true;
        wake(entry);
      }
      if (!left) hidden = true;
      changed();
    },

    // Try now: the next attempt of every waiting request, at once; the counts go on.
    tryNow() {
      for (const entry of [...entries]) if (!entry.parked && !entry.onshapeWait) wake(entry);
      changed();
    },

    // Stop: the retries of everything waiting end, as at RETRY_TOTAL_S, until Try again. A
    // request whose attempt is being made stops when that attempt fails.
    stopWaiting() {
      for (const entry of [...entries]) {
        if (entry.parked || entry.onshapeWait) continue;
        entry.stopAsked = true;
        if (entry.resume) wake(entry, 'stop');
      }
      changed();
    },

    // Try again: an attempt at once of every request past its RETRY_TOTAL_S or stopped, each
    // starting its count afresh. One whose last attempt is still being made when Try again is
    // pressed is sent again as soon as that attempt fails.
    tryAgain() {
      const now = clock.now();
      for (const entry of [...entries]) {
        if (entry.parked) wake(entry);
        else if (now - entry.firstFailedAt >= RETRY_TOTAL_S * 1000 || entry.stopAsked) entry.again = true;
      }
      changed();
    },
  };
}
