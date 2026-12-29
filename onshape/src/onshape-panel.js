// The exchange with Onshape's page and the picks (contracts/onshape-front-server.md, "The browser
// half and the wizard"; the design's "The exchange with Onshape's page"). It reaches the window
// only through `post` and `listen`, the network only through `api` and the time only through
// `clock`, so that a test puts every event in an exact order.
//
// What Onshape's page says is read as little as possible: a pick is one entry of the
// `selections` of a REQUESTED_SELECTION answer, kept whole and sent to the front server, whose
// reader finds the part in it. The shapes this module relies on, each SEEN in PenguinCAM's CNC
// panel in production (static/source_onshape.js) unless marked; "SEEN Sun 2026-12-06" is the
// owner's first use of PenguinSlicer's own panel in real Onshape:
//   - applicationInit with the three ids, sent once at the start                         SEEN
//   - requestSelection with a messageId, filterType simple, requiredSelectionCount 1   SEEN (for FACE)
//   - entityTypeSpecifier ['BODY'] for a whole part                       SEEN Sun 2026-12-06 (a click
//     in a Part Studio and in an Assembly answered)
//   - stopRequest {messageId} when the Parts step is left                SEEN Sun 2026-12-06 (answered)
//   - a stop answered by two messages: REQUESTED_SELECTION with status.statusCode STOPPED and
//     no selections, then STOPPED_REQUEST with status SUCCESS and stoppedRequestId: no pick,
//     and nothing asked again                                              SEEN Sun 2026-12-06
//   - the answer's messageName REQUESTED_SELECTION, its list `selections`, and
//     status.statusCode PENDING with `selections` empty while nothing is picked
//                                                                SEEN (the CNC panel; Sun 2026-12-06)
//   - a click's entry {selectionType: 'BODY', selectionId: <the part's id>,
//     workspaceMicroversionId}, and in an Assembly occurrencePath, the instance ids from the top
//     level down to the part (an id may hold a slash)                       SEEN Sun 2026-12-06
//   - SUCCESS and the answer's messageId, the request's own                SEEN Sun 2026-12-06
//   - CANCELLED: {messageName: REQUESTED_SELECTION, messageId, status: {statusCode: CANCELLED}},
//     no selections and none of the three ids, for a request a newer one replaced, the page's own
//     or one an earlier page in the same panel left open                     SEEN Sun 2026-12-06
//   - a second requestSelection while one is open cancels the open one        BELIEVED (the order
//     of the lines that day); so the page keeps one request open at most, reads an ended answer
//     only for its open request, and asks again after one that brought no click only on the retry
//     policy's waits, so that no answer of Onshape's page can make it send in a tight loop
//   - every message carrying documentId, workspaceId and elementId as they arrived, the
//     unfilled text included (Onshape's page refuses an empty workspace id)                SEEN
//   - workspaceMicroversionId changes whenever the part changes                BELIEVED (the design
//     of Sun 2026-12-06, "What is believed still"): a repeat click relies on it
// Every message heard and sent is a line, so that a calibration run can correct this from the log.
import { isOnshapeOrigin } from './open/open-context.js';
import { messageText } from './open/open-lines.js';
import { timeFrom } from './open/again-at-page.js';
import { CLICK_AFTER, NOT_ANSWERED } from './open/open-sentences.js';

export const PICK_PATH = '/api/onshape/parts';
// One attempt of a pick, from sending until the answer's headers arrive: longer than the 90
// seconds within which the front server answers every request of a pick (the part, the refusal,
// or onshape.still_reading, after which the api sends it again and the repeat joins the read).
export const PICK_ATTEMPT_TIMEOUT_S = 120;
// A pick still being made this long after it was sent: its row says it is still waiting for
// Onshape, whether or not an attempt failed.
export const PICK_WAITING_S = 5;
// The most ended picks kept for Try again.
const KEPT_FOR_AGAIN = 20;
// Onshape asked PenguinSlicer to wait: shown as the report says it, never as no answer.
const ASKED_TO_WAIT = 'onshape.asked_too_often';
const MESSAGE_ID_CHARS = 64;
const STATUS_CHARS = 40;
const SELECTION_ANSWER = 'REQUESTED_SELECTION';
// The statuses of a selection answer that bring no pick and ask Onshape's page nothing again:
// nothing picked yet, and the answer to a stop.
const NO_PICK = new Set(['PENDING', 'STOPPED']);
// The status of an answer that brings the user's click. Any other status but NO_PICK's ends the
// request without a click (CANCELLED, SEEN Sun 2026-12-06 when a newer request replaced it; any
// status not yet seen): the request is asked again only on the retry policy's waits.
const CLICKED = 'SUCCESS';

const cut = (value, max) => (typeof value === 'string' ? Array.from(value).slice(0, max).join('') : undefined);
const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

// The place in Onshape the panel context names: the workspace, version or microversion and its id.
function placeOf(request) {
  if (request.workspace_or_version && request.workspace_or_version_id) return [request.workspace_or_version, request.workspace_or_version_id];
  if (request.workspace_id) return ['w', request.workspace_id];
  if (request.version_id) return ['v', request.version_id];
  return [null, null];
}

// A click's memory, as text: what the click said of the part (the document, the workspace or
// version, the element, the configuration, the pick's selectionId, its occurrencePath and its
// workspaceMicroversionId). Two clicks that say the same have the same memory; any difference,
// the microversion's included, is a new click. Null when the pick lacks a selectionId or a
// microversion, so that such a click is always exported.
export function clickOf(context, pick) {
  if (!isObject(pick) || typeof pick.selectionId !== 'string' || typeof pick.workspaceMicroversionId !== 'string') return null;
  const request = context.request ?? {};
  const path = Array.isArray(pick.occurrencePath) ? pick.occurrencePath : null;
  return JSON.stringify([
    request.document_id ?? null, ...placeOf(request), request.element_id ?? null, request.configuration ?? null,
    pick.selectionId, path, pick.workspaceMicroversionId,
  ]);
}

// The refusal of a pick whose tries are spent, Onshape not answering: the Onshape integration's
// sentences, naming the part when the front server's report did; its code and detail kept.
function notAnswered(report, waitS, nowMs) {
  if (report?.code === ASKED_TO_WAIT) return waitS > 0 ? { ...report, remedy: CLICK_AFTER(timeFrom(nowMs + waitS * 1000, nowMs)) } : report;
  const name = isObject(report?.where) && typeof report.where.part === 'string' ? report.where.part : null;
  return { code: report?.code, ...NOT_ANSWERED(name), retryable: true, detail: `three tries spent: ${report?.detail ?? ''}` };
}

// The wizard's own report for an answer it cannot use (wizard.bad_answer), in its sentences; the
// wizard hands its own maker in, and this stands in where it does not.
function plainBadAnswer(detail) {
  return {
    code: 'wizard.bad_answer', message: 'Something went wrong inside PenguinSlicer.',
    remedy: 'Tell PenguinSlicer developers what you were doing when it happened.', retryable: false, detail,
  };
}

// createOnshapePanel({context, post, listen, api, clock, lines, hash, badAnswer}):
//   context   readPanelContext's answer
//   post(message, targetOrigin), listen(handler)  the window's seam; handler({data, origin, fromParent})
//   api       the module that makes every request (the wizard's): post(path, {json, expect, timeoutS, onAttempt})
//   clock     the clock seam
//   lines     the page's lines: add(kind, fields)
//   hash(bytes)  the SHA-256 of the bytes as 64 lowercase hexadecimal characters
//   badAnswer(path, status, text)  the wizard's report for an answer it cannot use (optional)
//   repeat(click)  the wizard's memory of clicks (optional): given a click's memory (clickOf), true
//                  when it raised the part that click brought before, so that nothing is sent
//   retry     the page's retry policy (optional): {waitS(index), opensAt(times, now)}, the wizard's
//             retryWaitS and windowOpensAt; without it a request that ended with no click is asked
//             again only when the Parts step is entered again
//   atOnce    how many picks are sent at once (the wizard's PICKS_AT_ONCE; 1 when not given). The
//             parts they bring are told in the order the picks were heard, whatever order their
//             answers come in, so that the list stays in the order of the clicks
export function createOnshapePanel({ context, post, listen, api, clock, lines, hash, badAnswer = null, repeat = null, retry = null, atOnce = 1 }) {
  const listeners = new Set();
  const queue = [];               // picks heard and not yet sent: {number, pick, messageId, heardAt}
  const open = new Map();         // number: the pick, until it ends
  const held = new Map();         // number: a part's event made, waiting for the picks heard before it
  const ended = new Map();        // number: an ended pick refused, for Try again (the newest KEPT_FOR_AGAIN)
  let inFlight = 0;               // picks being sent now
  let requests = 0;               // the selection requests made, for their message ids
  let openRequest = null;         // the message id of the request Onshape's page holds open
  let failures = 0;               // requests in a row that ended with no click
  const askedAgainAt = [];        // the moments of the requests made again after one ended so
  let againTimer = null;          // the wait before asking again, while it runs
  let active = false;
  let picks = 0;
  let left = false;
  let idleWaiters = [];

  const tell = (event) => { for (const listener of [...listeners]) listener(event); };
  const report = (detail, status, text) => (badAnswer ? { ...badAnswer(PICK_PATH, status, text), detail } : plainBadAnswer(detail));

  function send(message) {
    const whole = { ...message, ...context.messageIds };
    post(whole, context.target.origin);
    lines.add('message_sent', { target_origin: context.target.origin, ...messageText(whole) });
  }

  // One request open at most: none is sent while one is open or a wait to ask again runs.
  function requestSelection() {
    if (!active || !context.usable || openRequest !== null || againTimer !== null) return;
    requests += 1;
    openRequest = `penguinslicer-${requests}`;
    send({
      messageName: 'requestSelection', messageId: openRequest, filterType: 'simple',
      entityTypeSpecifier: ['BODY'], bodyTypeSpecifier: ['SOLID'], requiredSelectionCount: 1,
    });
  }

  function stopOpen() {
    if (openRequest) send({ messageName: 'stopRequest', messageId: openRequest });
    openRequest = null;
  }

  function cancelAgain() {
    if (againTimer !== null) clock.cancel(againTimer);
    againTimer = null;
  }

  // The open request ended with no click: asked again after the retry policy's next wait, and
  // never sooner than its window allows (at most so many attempts in any minute).
  function askAgainLater() {
    if (!retry || !active) return;
    const waitMs = Math.round(retry.waitS(failures) * 1000);
    failures += 1;
    const at = Math.max(clock.now() + waitMs, retry.opensAt(askedAgainAt, clock.now() + waitMs));
    againTimer = clock.after(at - clock.now(), () => {
      againTimer = null;
      askedAgainAt.push(clock.now());
      if (askedAgainAt.length > 64) askedAgainAt.shift();
      requestSelection();
    });
  }

  // A pick's end: a refusal or a stop is told at once; a part is held until every pick heard
  // before it has ended, so that the parts join the list in the order of the clicks.
  function end(number, event, line) {
    const entry = open.get(number);
    if (!entry || entry.done) return;
    entry.done = { event, line };
    if (event.type !== 'part') finish(number);
    for (const [n, e] of [...open]) {
      if (!e.done) break;
      finish(n);
    }
  }

  function finish(number, override = null) {
    const entry = open.get(number);
    if (!entry) return;
    const { event, line } = override ?? entry.done;
    open.delete(number);
    lines.add('pick_ended', { pick_number: number, ...line, ms: Math.max(0, Math.round(clock.now() - entry.heardAt)) });
    if (event.type === 'refused') {
      ended.set(number, entry);
      if (ended.size > KEPT_FOR_AGAIN) ended.delete(ended.keys().next().value);
    }
    // a refusal carries its click's memory, by which the wizard keys its red line
    tell({ ...event, pick: number, ...(event.type === 'refused' ? { click: entry.click ?? null } : {}) });
    if (open.size === 0) {
      const waiters = idleWaiters;
      idleWaiters = [];
      for (const resolve of waiters) resolve();
    }
  }

  // One attempt's answer read into a part set, or a report: {partSet} or {report}, or {again}
  // when the bytes' hash is not the header's.
  async function read(answer) {
    const bytes = answer.body;
    const header = (name) => (answer.header ? answer.header(name) : null);
    const units = header('X-PenguinSlicer-Part-Units');
    const encoded = header('X-PenguinSlicer-Part-Name');
    const claimed = header('X-PenguinSlicer-Part-Sha256');
    let name = null;
    try { name = encoded ? decodeURIComponent(encoded) : null; } catch { name = null; }
    if (!(bytes instanceof ArrayBuffer)) return { report: report(`${PICK_PATH}: the answer has no bytes`, answer.status, '') };
    if (!name) return { report: report(`${PICK_PATH}: X-PenguinSlicer-Part-Name is missing or not percent-encoded: ${JSON.stringify(encoded)}`, answer.status, '') };
    if (units !== 'in' && units !== 'mm') return { report: report(`${PICK_PATH}: X-PenguinSlicer-Part-Units is ${JSON.stringify(units)}, neither in nor mm`, answer.status, '') };
    const made = await hash(bytes);
    if (made !== claimed) return { again: true, made, claimed };
    return { partSet: { format: 1, source: 'onshape', parts: [{ name, quantity: 1, units, stl_bytes: bytes }] } };
  }

  async function make(entry) {
    // still being made after PICK_WAITING_S: its row says it is waiting for Onshape
    const waiting = clock.after(PICK_WAITING_S * 1000, () => {
      if (!left && open.has(entry.number) && !open.get(entry.number).done) tell({ type: 'waiting', pick: entry.number });
    });
    try {
      await makeOnce(entry);
    } finally {
      clock.cancel(waiting);
    }
  }

  async function makeOnce(entry) {
    const body = { context: context.request, pick: entry.pick, pick_number: entry.number };
    if (entry.messageId !== undefined) body.message_id = entry.messageId;
    let mismatch = null;
    for (let tries = 0; tries < 2; tries += 1) {
      const answer = await api.post(PICK_PATH, {
        json: body, expect: 'bytes', timeoutS: PICK_ATTEMPT_TIMEOUT_S,
        onAttempt: () => { if (!left) lines.add('pick_sent', { pick_number: entry.number }); },
        // its row says it is waiting from the first failure: a pick's tries pass in seconds
        slowAfterS: 0,
        onSlow: () => { if (!left && open.has(entry.number)) tell({ type: 'waiting', pick: entry.number }); },
      });
      if (left || !open.has(entry.number)) return;
      if (answer.stopped || answer.dropped) { end(entry.number, { type: 'stopped' }, { outcome: 'stopped' }); return; }
      if (!answer.ok) {
        const refusal = answer.triesSpent ? notAnswered(answer.report, answer.retryAfterS, Date.now()) : answer.report;
        end(entry.number, { type: 'refused', report: refusal }, { outcome: 'refused', code: cut(answer.report?.code, MESSAGE_ID_CHARS) });
        return;
      }
      const outcome = await read(answer);
      if (left || !open.has(entry.number)) return;
      if (outcome.partSet) { end(entry.number, { type: 'part', partSet: outcome.partSet, click: entry.click }, { outcome: 'part' }); return; }
      if (outcome.report) {
        end(entry.number, { type: 'refused', report: outcome.report }, { outcome: 'refused', code: outcome.report.code });
        return;
      }
      mismatch = outcome;
    }
    const bad = report(`${PICK_PATH}: the bytes' SHA-256 was ${mismatch.made}, the header said ${mismatch.claimed}, twice`, 200, '');
    end(entry.number, { type: 'refused', report: bad }, { outcome: 'refused', code: bad.code });
  }

  // Sends the picks heard, at most `atOnce` at a time, in the order heard.
  function drain() {
    while (queue.length && !left && inFlight < atOnce) {
      inFlight += 1;
      make(queue.shift()).finally(() => { inFlight -= 1; drain(); });
    }
  }

  function queued(pick, click, messageId) {
    picks += 1;
    const entry = { number: picks, pick, click, messageId, heardAt: clock.now() };
    open.set(entry.number, entry);
    queue.push(entry);
    tell({ type: 'heard', pick: entry.number });
    return entry;
  }

  function heard({ data, origin, fromParent }) {
    let whyNot = null;
    if (!fromParent) whyNot = 'not_parent';
    else if (!isOnshapeOrigin(origin, context.extraOrigin)) whyNot = 'origin';
    else if (!isObject(data)) whyNot = 'not_an_object';
    lines.add('message_heard', {
      origin: cut(String(origin), 100), accepted: whyNot === null, ...(whyNot ? { why_not: whyNot } : {}), ...messageText(data),
    });
    if (whyNot || data.messageName !== SELECTION_ANSWER) return;
    const selections = Array.isArray(data.selections) ? data.selections : [];
    const status = isObject(data.status) ? data.status.statusCode : undefined;
    lines.add('pick_heard', {
      ...(typeof data.messageId === 'string' ? { message_id: cut(data.messageId, MESSAGE_ID_CHARS) } : {}),
      ...(typeof status === 'string' ? { status: cut(status, STATUS_CHARS) } : {}),
      picks: selections.length,
    });
    // off the Parts step a stray answer is no pick; a pending one leaves the request open, and the
    // answer to a stop brings nothing (the request it answers is no longer the open one)
    if (!active || NO_PICK.has(status)) return;
    // an answer that ends the open request (one with no messageId is taken for the open one); an
    // ended answer for any other request asks nothing again
    const ownsRequest = openRequest !== null && (typeof data.messageId !== 'string' || data.messageId === openRequest);
    const clicked = status === CLICKED && selections.some(isObject);
    if (!clicked) {
      if (ownsRequest) { openRequest = null; askAgainLater(); }
      return;
    }
    if (ownsRequest) { openRequest = null; failures = 0; }
    for (const pick of selections) {
      if (!isObject(pick)) continue;
      const click = clickOf(context, pick);
      // a click that says what a click still being fetched said: that pick's row is raised, and
      // nothing more is sent
      const fetching = click === null ? null : [...open.values()].find((e) => e.click === click && !(e.done && e.done.event.type !== 'part'));
      if (fetching) {
        picks += 1;
        lines.add('pick_repeat', { pick_number: picks, of_pick: fetching.number });
        tell({ type: 'repeat_arriving', pick: fetching.number });
        continue;
      }
      // a click that says what an earlier one said: the wizard raised its part, nothing is sent
      if (click !== null && repeat && repeat(click)) {
        picks += 1;
        lines.add('pick_repeat', { pick_number: picks });
        tell({ type: 'repeat', pick: picks });
        continue;
      }
      queued(pick, click, typeof data.messageId === 'string' ? cut(data.messageId, MESSAGE_ID_CHARS) : undefined);
    }
    requestSelection();
    drain();
  }

  listen(heard);

  return {
    start() { send({ messageName: 'applicationInit' }); },
    enterParts() {
      if (active) return;
      active = true;
      requestSelection();
    },
    leaveParts() {
      if (!active) return;
      active = false;
      cancelAgain();
      stopOpen();
    },
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
    pending: () => open.size,
    // Try again on a refused pick's notification: the same click sent again as a new pick (its
    // row arriving again); null when that pick is not one kept for it.
    tryAgain(number) {
      const entry = ended.get(number);
      if (!entry || left) return null;
      ended.delete(number);
      const again = queued(entry.pick, entry.click, entry.messageId);
      drain();
      return again.number;
    },
    idle: () => (open.size === 0 ? Promise.resolve() : new Promise((resolve) => idleWaiters.push(resolve))),
    // The page is being left (hidden for good or unloaded): every pick not yet ended ends as
    // stopped, and nothing more is sent.
    // Its open request is stopped, so that Onshape's page does not hold it for the next page in the
    // same panel (a reload for a new version), which would be told it was cancelled.
    pageLeft() {
      left = true;
      active = false;
      cancelAgain();
      stopOpen();
      queue.length = 0;
      for (const number of [...open.keys()]) finish(number, { event: { type: 'stopped' }, line: { outcome: 'stopped' } });
    },
  };
}
