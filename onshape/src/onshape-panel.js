// The exchange with Onshape's page and the picks (contracts/onshape-front-server.md, "The browser
// half and the wizard"; the design's "The exchange with Onshape's page"). It reaches the window
// only through `post` and `listen`, the network only through `api` and the time only through
// `clock`, so that a test puts every event in an exact order.
//
// What Onshape's page says is read as little as possible: a pick is one entry of the
// `selections` of a REQUESTED_SELECTION answer, kept whole and sent to the front server, whose
// reader finds the part in it. The shapes this module relies on, each SEEN in PenguinCAM's CNC
// panel in production (static/source_onshape.js) unless marked:
//   - applicationInit with the three ids, sent once at the start                         SEEN
//   - requestSelection with a messageId, filterType simple, requiredSelectionCount 1   SEEN (for FACE)
//   - entityTypeSpecifier ['BODY'] for a whole part                    BELIEVED (the print prototype,
//     print/static/print_onshape.js; Onshape's documentation lists BODY)
//   - stopRequest {messageId} when the Parts step is left            BELIEVED (the print prototype)
//   - the answer's messageName REQUESTED_SELECTION, its list `selections`, and
//     status.statusCode PENDING while nothing is picked                                    SEEN
//   - SUCCESS and the answer's messageId                     BELIEVED (the prototype's made-up messages)
//   - every message carrying documentId, workspaceId and elementId as they arrived, the
//     unfilled text included (Onshape's page refuses an empty workspace id)                SEEN
// Every message heard and sent is a line, so that a calibration run can correct this from the log.
import { isOnshapeOrigin } from './open/open-context.js';
import { messageText } from './open/open-lines.js';

export const PICK_PATH = '/api/onshape/parts';
// One attempt of a pick, from sending until the answer's headers arrive: longer than the front
// server's own bound of 60 seconds on a pick's calls, so that the page never gives up a pick the
// front server is still making.
export const PICK_ATTEMPT_TIMEOUT_S = 90;
const MESSAGE_ID_CHARS = 64;
const STATUS_CHARS = 40;
const SELECTION_ANSWER = 'REQUESTED_SELECTION';
const PENDING = 'PENDING';

const cut = (value, max) => (typeof value === 'string' ? Array.from(value).slice(0, max).join('') : undefined);
const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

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
export function createOnshapePanel({ context, post, listen, api, clock, lines, hash, badAnswer = null }) {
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
      });
      if (left || !open.has(entry.number)) return;
      if (answer.stopped || answer.dropped) { end(entry.number, { type: 'stopped' }, { outcome: 'stopped' }); return; }
      if (!answer.ok) {
        end(entry.number, { type: 'refused', report: answer.report }, { outcome: 'refused', code: cut(answer.report?.code, MESSAGE_ID_CHARS) });
        return;
      }
      const outcome = await read(answer);
      if (left || !open.has(entry.number)) return;
      if (outcome.partSet) { end(entry.number, { type: 'part', partSet: outcome.partSet }, { outcome: 'part' }); return; }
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
    // off the Parts step a stray answer is no pick; a pending one leaves the request open
    if (!active || status === PENDING) return;
    openRequest = null;
    for (const pick of selections) {
      if (!isObject(pick)) continue;
      picks += 1;
      const entry = { number: picks, pick, messageId: typeof data.messageId === 'string' ? cut(data.messageId, MESSAGE_ID_CHARS) : undefined, heardAt: clock.now() };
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
