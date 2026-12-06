// What a page in Onshape's panel tells of itself when it opens (the line `opened`,
// contracts/onshape-front-server.md, "POST /api/onshape/lines"), and the small pieces each page of
// the panel shares: its page id, a fault's text, and the steady clock of the small scripts.

const ORIGIN_CHARS = 100;
const FAULT_CHARS = 300;
// A page id: a version 4 UUID in lowercase, as the front server makes it.
export const PAGE_ID = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
const STORAGE_PROBE = 'penguinslicer.storage_probe';

const cut = (value, max) => Array.from(String(value)).slice(0, max).join('');

// The page id the front server wrote into the page; a page that finds none in its form makes one
// of its own and goes on.
export function pageIdOf(content, makeOne) {
  return typeof content === 'string' && PAGE_ID.test(content) ? content : makeOne();
}

// An error's name and message, cut to 300 characters, for the line `script_fault`.
export function faultText(error) {
  const name = error && error.name ? error.name : 'Error';
  const message = error && error.message !== undefined ? error.message : String(error);
  return cut(`${name}: ${message}`, FAULT_CHARS);
}

// Whether the browser gave the page its storage: kept, refused, or unknown when it has none.
export function storageState(win) {
  let storage;
  try { storage = win.localStorage; } catch { return 'refused'; }
  if (!storage) return 'unknown';
  try {
    storage.setItem(STORAGE_PROBE, '1');
    storage.removeItem(STORAGE_PROBE);
    return 'kept';
  } catch {
    return 'refused';
  }
}

// The fields of the line `opened`: the panel context's fields, the page's width, whether it is
// framed, the embedding page's origin, the origin chosen for messages and why, and the storage.
export async function openedFields({ win, doc, context, home }) {
  const ancestors = win.location && win.location.ancestorOrigins ? Array.from(win.location.ancestorOrigins) : [];
  let framed = false;
  try { framed = win.parent !== win; } catch { framed = true; }
  let storageAccess = null;
  if (doc && typeof doc.hasStorageAccess === 'function') {
    try { storageAccess = Boolean(await doc.hasStorageAccess()); } catch { storageAccess = null; }
  }
  return {
    home,
    context_fields: context.fields.slice(0, 12),
    width_px: Math.round((doc && doc.documentElement && doc.documentElement.clientWidth) || win.innerWidth || 0),
    framed,
    ancestor_origin: ancestors.length ? cut(ancestors[0], ORIGIN_CHARS) : null,
    target: context.target.how,
    target_origin: cut(context.target.origin, ORIGIN_CHARS),
    storage: storageState(win),
    storage_access: storageAccess,
  };
}

// The small scripts' clock: the browser's steady clock and its timers (the clock seam's shape).
export const steadyClock = {
  now: () => performance.now(),
  after: (ms, fn) => setTimeout(fn, ms),
  cancel: (handle) => clearTimeout(handle),
};

// The line `width`: the page's width when it changes, at most once in WIDTH_LINE_S seconds; a
// change within that time is told at its end, as the width then is.
export const WIDTH_LINE_S = 5;

// createWidthLine({clock, readWidth, record}) gives resized(), called at each resize of the page.
export function createWidthLine({ clock, readWidth, record }) {
  let last = readWidth();
  let toldAt = -Infinity;
  let timer = null;
  const tell = () => {
    timer = null;
    const now = readWidth();
    if (now === last) return;
    last = now;
    toldAt = clock.now();
    record('width', { width_px: now });
  };
  return {
    resized() {
      if (timer !== null) return;
      const wait = toldAt + WIDTH_LINE_S * 1000 - clock.now();
      if (wait <= 0) tell();
      else timer = clock.after(wait, tell);
    },
  };
}
