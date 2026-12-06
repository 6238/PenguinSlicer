// The page's lines (contracts/onshape-front-server.md, "POST /api/onshape/lines"): what happens
// in the page in Onshape's panel, gathered and sent in batches to the front server, which writes
// one log line for each line it keeps, so that a fault met there is understood from the log
// alone. It lives in the folder of the small scripts so that the Connect page's script can use
// it; the wizard takes it through onshape-lines.js. It reaches the network only through the `api`
// handed in and the time only through the `clock`.

export const LINES_PATH = '/api/onshape/lines';
// A batch: at most this many lines and bytes of JSON, at most every PANEL_LINES_S seconds.
export const BATCH_LINES = 50;
export const BATCH_BYTES = 65_536;
export const PANEL_LINES_S = 2;
// The lines held unsent at most; past it the newest are dropped and counted.
export const HELD_MAX = 200;
// A message in a line: its JSON text, its first MESSAGE_CHARS characters.
export const MESSAGE_CHARS = 16_384;

const encoder = new TextEncoder();
const bytesOf = (value) => encoder.encode(JSON.stringify(value)).length;

// The seconds between batches from the page's tag `penguinslicer-panel-lines-s`, which the
// front server writes only when its setting PENGUIN_PANEL_LINES_S is given (a run on one
// machine); PANEL_LINES_S when there is none or it is not a number above zero.
export function everySecondsOf(content) {
  const seconds = typeof content === 'string' && /^\d+(\.\d+)?$/.test(content) ? Number(content) : NaN;
  return seconds > 0 ? seconds : PANEL_LINES_S;
}

// A value as JSON text for a line, its first `max` characters: {message, cut}.
export function messageText(value, max = MESSAGE_CHARS) {
  let text;
  try {
    text = typeof value === 'string' ? value : JSON.stringify(value);
  } catch {
    text = String(value);
  }
  if (text === undefined) text = String(value);
  const chars = Array.from(text);
  return chars.length > max ? { message: chars.slice(0, max).join(''), cut: true } : { message: text, cut: false };
}

// A line that alone would pass the batch's size: its message cut further, by halves, until it fits.
function fitted(line) {
  let fitting = line;
  while (bytesOf({ dropped: 0, lines: [fitting] }) > BATCH_BYTES && typeof fitting.message === 'string' && fitting.message.length) {
    const chars = Array.from(fitting.message);
    fitting = { ...fitting, message: chars.slice(0, Math.floor(chars.length / 2)).join(''), cut: true };
  }
  return fitting;
}

// createLines({api, clock, pageId, everyS, startedAt}) gives {add(kind, fields), flush()}.
//   api       the module that makes requests: post(path, {json, once, keepalive})
//   clock     the clock seam: now(), after(ms, fn), cancel(handle)
//   pageId    the page id, carried by the api's headers on each batch (kept here for the record)
//   everyS    seconds between batches (everySecondsOf the page's tag)
//   startedAt the page's start on the clock; by default the moment the lines are made
// add(kind, fields): a line, numbered from 1 in this page, timed from its start. A message_heard
//   equal to the one heard just before it is counted, not written; the run's last is written
//   with `repeats`, how many came before it unsent, when the run ends or a batch goes.
// flush(): sends what is held now, ignoring the interval (the page hidden or left).
export function createLines({ api, clock, pageId = null, everyS = PANEL_LINES_S, startedAt = null }) {
  const start = startedAt ?? clock.now();
  const everyMs = everyS * 1000;
  let seq = 0;
  let held = [];
  let dropped = 0;
  let timer = null;
  let soon = false;
  let lastSentAt = -Infinity;
  // the run of equal messages heard: its key, how many came after its first written line, and
  // the last of them, unwritten
  let run = null;

  function write(kind, fields, atMs) {
    if (held.length >= HELD_MAX) { dropped += 1; return; }
    seq += 1;
    held.push(fitted({ seq, at_ms: atMs, kind, ...fields }));
  }

  function closeRun() {
    if (run && run.count > 0) {
      write('message_heard', { ...run.last.fields, repeats: run.count - 1 }, run.last.atMs);
      run.count = 0;
    }
  }

  function sendBatch() {
    if (timer !== null) clock.cancel(timer);
    timer = null;
    soon = false;
    closeRun();
    if (!held.length && !dropped) return;
    const lines = [];
    let size = bytesOf({ dropped, lines: [] });
    while (held.length && lines.length < BATCH_LINES) {
      const extra = bytesOf(held[0]) + (lines.length ? 1 : 0);
      if (lines.length && size + extra > BATCH_BYTES) break;
      lines.push(held.shift());
      size += extra;
    }
    const body = { dropped, lines };
    dropped = 0;
    lastSentAt = clock.now();
    if (lines.length) {
      Promise.resolve(api.post(LINES_PATH, { json: body, once: true, keepalive: true })).catch(() => {});
    }
    schedule();
  }

  function schedule() {
    if (timer !== null || soon || (!held.length && !(run && run.count))) return;
    const wait = lastSentAt + everyMs - clock.now();
    if (wait <= 0) {
      // the first line, or the first after a quiet spell, goes at once, with what else is added
      // in the same turn
      soon = true;
      queueMicrotask(() => { if (soon) sendBatch(); });
    } else {
      timer = clock.after(wait, sendBatch);
    }
  }

  return {
    pageId,
    add(kind, fields = {}) {
      const atMs = Math.max(0, Math.round(clock.now() - start));
      if (kind === 'message_heard') {
        const key = JSON.stringify([fields.origin, fields.accepted, fields.why_not, fields.message]);
        if (run && run.key === key) {
          run.count += 1;
          run.last = { fields, atMs };
          schedule();
          return;
        }
        closeRun();
        run = { key, count: 0, last: null };
        write(kind, { ...fields, repeats: 0 }, atMs);
      } else {
        closeRun();
        run = null;
        write(kind, fields, atMs);
      }
      schedule();
    },
    flush() {
      if (timer !== null) clock.cancel(timer);
      timer = null;
      soon = false;
      do sendBatch(); while (held.length);
    },
  };
}
