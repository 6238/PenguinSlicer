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
//   - SUCCESS and the answer's messageId                     BELIEVED (the prototype's made-up messages)
//   - every message carrying documentId, workspaceId and elementId as they arrived, the
//     unfilled text included (Onshape's page refuses an empty workspace id)                SEEN
//   - workspaceMicroversionId changes whenever the part changes                BELIEVED (the design
//     of Sun 2026-12-06, "What is believed still"): a repeat click relies on it
// Every message heard and sent is a line, so that a calibration run can correct this from the log.
import { isOnshapeOrigin } from './open/open-context.js';
import { messageText } from './open/open-lines.js';
import { NOT_ANSWERED } from './open/open-sentences.js';

export const PICK_PATH = '/api/onshape/parts';
// One attempt of a pick, from sending until the answer's headers arrive: longer than the front
// server's own bound of 60 seconds on a pick's calls, so that the page never gives up a pick the
// front server is still making.
export const PICK_ATTEMPT_TIMEOUT_S = 90;
const MESSAGE_ID_CHARS = 64;
const STATUS_CHARS = 40;
const SELECTION_ANSWER = 'REQUESTED_SELECTION';
// The statuses of a selection answer that bring no pick and ask Onshape's page nothing again:
// nothing picked yet, and the answer to a stop.
const NO_PICK = new Set(['PENDING', 'STOPPED']);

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
function notAnswered(report) {
  const name = isObject(report?.where) && typeof report.where.part === 'string' ? report.where.part : null;
  return { code: report?.code, ...NOT_ANSWERED(name), retryable: true, detail: `three tries spent: ${report?.detail ?? ''}` };
}

// The wizard's own report for an answer it cannot use (wizard.bad_answer), in its sentences; the
// wizard hands its own maker in, and this stands in where it does not.
function plainBadAnswer(detail) {
  return {
    code: 'wizard.bad_answer', message: 'Something went wrong inside PenguinSlicer.',
    remedy: 'Tell the PenguinSlicer team what you were doing when it happened.', retryable: false, detail,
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
export function createOnshapePanel({ context, post, listen, api, clock, lines, hash, badAnswer = null, repeat = null }) {
  const listeners = new Set();
  const queue = [];               // picks heard and not yet sent: {number, pick, messageId, heardAt}
  const open = new Map();         // number: the pick, until it ends
  let requests = 0;               // the selection requests made, for their message ids
  let openRequest = null;         // the message id of the request Onshape's page holds open
  let active = false;
  let picks = 0;
  let sending = false;
  let left = false;
  let idleWaiters = [];

  const tell = (event) => { for (const listener of [...listeners]) listener(event); };
  const report = (detail, status, text) => (badAnswer ? { ...badAnswer(PICK_PATH, status, text), detail } : plainBadAnswer(detail));

  function send(message) {
    const whole = { ...message, ...context.messageIds };
    post(whole, context.target.origin);
    lines.add('message_sent', { target_origin: context.target.origin, ...messageText(whole) });
  }

  function requestSelection() {
    if (!active || !context.usable) return;
    requests += 1;
    openRequest = `penguinslicer-${requests}`;
    send({
      messageName: 'requestSelection', messageId: openRequest, filterType: 'simple',
      entityTypeSpecifier: ['BODY'], bodyTypeSpecifier: ['SOLID'], requiredSelectionCount: 1,
    });
  }

  function end(number, event, line) {
    const entry = open.get(number);
    if (!entry) return;
    open.delete(number);
    lines.add('pick_ended', { pick_number: number, ...line, ms: Math.max(0, Math.round(clock.now() - entry.heardAt)) });
    tell({ ...event, pick: number });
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
        const refusal = answer.triesSpent ? notAnswered(answer.report) : answer.report;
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

  // Sends the picks heard one at a time, in the order heard.
  async function drain() {
    if (sending) return;
    sending = true;
    try {
      while (queue.length && !left) await make(queue.shift());
    } finally {
      sending = false;
    }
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
    openRequest = null;
    for (const pick of selections) {
      if (!isObject(pick)) continue;
      picks += 1;
      const click = clickOf(context, pick);
      // a click that says what an earlier one said: the wizard raised its part, nothing is sent
      if (click !== null && repeat && repeat(click)) {
        lines.add('pick_repeat', { pick_number: picks });
        tell({ type: 'repeat', pick: picks });
        continue;
      }
      const entry = { number: picks, pick, click, messageId: typeof data.messageId === 'string' ? cut(data.messageId, MESSAGE_ID_CHARS) : undefined, heardAt: clock.now() };
      open.set(entry.number, entry);
      queue.push(entry);
      tell({ type: 'heard', pick: entry.number });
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
      if (openRequest) send({ messageName: 'stopRequest', messageId: openRequest });
      openRequest = null;
    },
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
    pending: () => open.size,
    idle: () => (open.size === 0 ? Promise.resolve() : new Promise((resolve) => idleWaiters.push(resolve))),
    // The page is being left (hidden for good or unloaded): every pick not yet ended ends as
    // stopped, and nothing more is sent.
    pageLeft() {
      left = true;
      queue.length = 0;
      for (const number of [...open.keys()]) end(number, { type: 'stopped' }, { outcome: 'stopped' });
    },
  };
}
