// Seen endings (wizard/README-details.md, "The last print's ending", "Seen"; the design of Mon
// 2026-12-07, "News"): which of the printer's last endings this user has seen in this browser, so
// that seeing one takes its badge away, and nothing else.
//
// A user has seen an ending when its sentence is on the screen while the page is visible and the
// user then does something on the page: a click, a key, a step change; opening the printer details
// counts (watchSeen). The record `seen_endings` of the browser's storage (storage.js) keeps, for
// the news window, each ending whose badge this browser drew and each it saw, by the ending's id,
// the current group and the printer, so every tab of the browser drops the badge: each tab reads
// the record again at each answer of the printer's status (refresh). The storage module already
// keeps the record for one user only (a different user's sign-in clears it). Nothing is stored on
// a server: another browser, or this one after its storage was cleared, shows the badge until the
// window ends. With the storage refused, seen holds for this tab only, in its memory.
//
// The page's lines (reports.js's endingLine): last_ending_badge_shown when this browser first draws
// an ending's badge, last_ending_seen when the user has seen it.
import { NEWS_WINDOW_MS } from './page-constants.js';

export const SEEN_ENDINGS_FORMAT = 1;

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const isMs = (v) => typeof v === 'number' && Number.isFinite(v);
const textOrNull = (v) => v === null || typeof v === 'string';

// createSeenEndings({storage, clock, line, newsWindowMs, where}):
//   storage   storage.js's ({seenEndings(), setSeenEndings(value)}), or null: memory only
//   line(what, {ending_id, ended})   reports.js's endingLine
//   where()   {group, printer}: the current group and the paired printer (its id, else its name)
//   isSeen(id)             whether this user has seen the ending `id` here, for the current printer
//   badgeDrawn({id, ended}) the icon drew the ending's badge
//   acted(shown)           the user did something while `shown` ({id, ended}) was on the screen
//   refresh()              reads the record again (another tab may have seen an ending)
//   subscribe(listener)    told when an ending becomes seen
export function createSeenEndings({ storage = null, clock, line = () => {}, newsWindowMs = NEWS_WINDOW_MS, where = () => ({ group: null, printer: null }) }) {
  const entries = new Map();   // key -> {id, group, printer, badge_ms, seen_ms}
  let loaded = false;
  const listeners = new Set();
  const tell = () => { for (const listener of [...listeners]) listener(); };
  const keyOf = (id, group, printer) => JSON.stringify([group ?? null, printer ?? null, id]);
  const here = (id) => { const w = where() || {}; return { id, group: w.group ?? null, printer: w.printer ?? null }; };
  const latestOf = (e) => Math.max(isMs(e.badge_ms) ? e.badge_ms : -Infinity, isMs(e.seen_ms) ? e.seen_ms : -Infinity);
  const earliest = (a, b) => (isMs(a) && isMs(b) ? Math.min(a, b) : isMs(a) ? a : isMs(b) ? b : null);

  // Merges entries read from the storage into memory; true when an ending became seen.
  function merge(list) {
    let newlySeen = false;
    for (const e of list) {
      if (!isObject(e) || typeof e.id !== 'string' || !textOrNull(e.group) || !textOrNull(e.printer)) continue;
      const key = keyOf(e.id, e.group, e.printer);
      const had = entries.get(key);
      const next = {
        id: e.id, group: e.group, printer: e.printer,
        badge_ms: earliest(had && had.badge_ms, e.badge_ms), seen_ms: earliest(had && had.seen_ms, e.seen_ms),
      };
      if (next.seen_ms !== null && !(had && had.seen_ms !== null)) newlySeen = true;
      entries.set(key, next);
    }
    return newlySeen;
  }
  // Drops what is older than the news window: its ending can no longer be news.
  function prune() {
    const now = clock.now();
    for (const [key, e] of entries) if (now - latestOf(e) >= newsWindowMs) entries.delete(key);
  }
  async function read() {
    const value = storage ? await storage.seenEndings() : null;
    return isObject(value) && value.format === SEEN_ENDINGS_FORMAT && Array.isArray(value.entries) ? merge(value.entries) : false;
  }
  // Reads the record, merges it, and writes it back with this tab's entries, so that no tab's
  // entry is lost to another's write.
  async function write() {
    if (!storage) return;
    await read();
    prune();
    await storage.setSeenEndings({ format: SEEN_ENDINGS_FORMAT, entries: [...entries.values()] });
  }

  const entryOf = (id) => { const h = here(id); return entries.get(keyOf(h.id, h.group, h.printer)) ?? null; };
  function put(id, field) {
    const h = here(id);
    const key = keyOf(h.id, h.group, h.printer);
    entries.set(key, { badge_ms: null, seen_ms: null, ...(entries.get(key) ?? h), [field]: clock.now() });
  }

  const isSeen = (id) => {
    const e = entryOf(id);
    return Boolean(e && e.seen_ms !== null);
  };
  return {
    isSeen,
    async badgeDrawn(ending) {
      if (!ending || typeof ending.id !== 'string') return;
      await read().catch(() => false);
      const e = entryOf(ending.id);
      if (e && (e.badge_ms !== null || e.seen_ms !== null)) return;
      put(ending.id, 'badge_ms');
      line('last_ending_badge_shown', { ending_id: ending.id, ended: ending.ended });
      await write().catch(() => {});
    },
    async acted(shown) {
      if (!shown || typeof shown.id !== 'string' || isSeen(shown.id)) return;
      put(shown.id, 'seen_ms');
      line('last_ending_seen', { ending_id: shown.id, ended: shown.ended });
      tell();
      await write().catch(() => {});
    },
    async refresh() {
      const newlySeen = await read().catch(() => false);
      const first = !loaded;
      loaded = true;
      if (newlySeen || first) tell();
    },
    // Whether the record has been read once (or there is no storage to read): until then no badge
    // is drawn, so that a reloaded page never flashes the badge of an ending already seen.
    known: () => loaded || !storage,
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
  };
}

// watchSeen({seen, onScreen, store, target, visible}): an ending is seen when the user acts while
// its sentence is on the screen and the page is visible: a click or a key anywhere on the page
// (`target`, the document, in the capture phase, before what the action does), or a step change,
// which sees what the step left showed. `onScreen()` is the ending whose sentence the screen shows
// now ({id, ended}), or null; opening the printer details is told by the icon itself.
export function watchSeen({ seen, onScreen, store, target, visible = () => true }) {
  let lastShown = onScreen();
  const act = (shown) => { if (shown && visible()) seen.acted(shown); };
  for (const type of ['click', 'keydown']) target.addEventListener(type, () => act(onScreen()), true);
  store.subscribe((state, before) => {
    if (before && state.step !== before.step) act(lastShown);
    lastShown = onScreen();
  });
}
