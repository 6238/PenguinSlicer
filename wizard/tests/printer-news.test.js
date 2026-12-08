// News and "seen" (the design of Mon 2026-12-07, "News"; wizard/README-details.md, "The last
// print's ending"): when the last ending is news, on the page's clock and the news window as a
// setting; when a user has seen it, in one tab and across the tabs of one browser through the
// browser's storage (the fake storage of tests/fakes/storage.js), with the storage refused or
// cleared; and that seeing an ending takes away its badge and nothing else. The surfaces' text is
// tests/printer-last-ending.test.js's.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { badgeOf, newsOf } from '../src/last-ending.js';
import { NEWS_WINDOW_MS } from '../src/page-constants.js';
import { detailsOf, iconOf } from '../src/printer-model.js';
import { createSeenEndings, watchSeen } from '../src/seen-endings.js';
import { sendView } from '../src/sending.js';
import { createStorage } from '../src/storage.js';
import { createStore } from '../src/state.js';
import { FakeClock } from './fakes/clock.js';
import { FakeLocks, FakeRecords, FakeTab } from './fakes/storage.js';

const HERE = dirname(fileURLToPath(import.meta.url));
const fixture = (name) => JSON.parse(readFileSync(join(HERE, 'fakes', 'last-ending', name), 'utf8')).printer;
const NEWS = fixture('printer-free-news-failed.json');
const ENDING = NEWS.last_ending;
const ID = ENDING.id;
const SHOWN = { id: ID, ended: 'failed' };
const ANSWERED = Date.parse(ENDING.ended_at) + ENDING.ended_age_s * 1000;
const END = ANSWERED - ENDING.ended_age_s * 1000;
const badge = (printer, options = {}) => badgeOf(printer, { now: ANSWERED, answeredAt: ANSWERED, ...options });

test('news ends at 12 hours', () => {
  assert.equal(NEWS_WINDOW_MS, 12 * 3_600_000);
  assert.ok(badge(NEWS, { now: END + NEWS_WINDOW_MS - 1 }));
  assert.equal(badge(NEWS, { now: END + NEWS_WINDOW_MS }), null);
  // the window is a setting: a test sets it, and every surface follows the one figure
  assert.ok(badge(NEWS, { now: END + 999, newsWindowMs: 1000 }));
  assert.equal(badge(NEWS, { now: END + 1000, newsWindowMs: 1000 }), null);
  const at = { now: END + 1000, answeredAt: ANSWERED, newsWindowMs: 1000 };
  assert.equal(detailsOf(NEWS, at).shown, null);
  assert.equal(sendView({ offered: true, printer: NEWS, answeredAt: ANSWERED }, { ...at, filament: 'PETG' }).clearLine.lead, undefined);
});

test('a span or a bound is never news', () => {
  for (const name of ['printer-free-span.json', 'printer-free-bound.json', 'printer-free-printer-word.json', 'printer-free-not-followed.json']) {
    const p = fixture(name);
    const at = p.last_ending.ended_at ? Date.parse(p.last_ending.ended_at) + p.last_ending.ended_age_s * 1000 : ANSWERED;
    assert.equal(badgeOf(p, { now: at, answeredAt: at }), null, name);
    assert.equal(newsOf(p, { now: at, answeredAt: at }).news, false, name);
  }
});

test('a newer print ends news', () => {
  // a print going: no badge, whatever the last ending
  const going = { ...NEWS, state: 'printing', current: { sender: { name: 'Sam Rivera', you: false }, percent: 3 } };
  assert.equal(badge(going), null);
  // its own ending, a new id, is news even after the one before was seen
  const next = { ...NEWS, last_ending: { ...ENDING, id: 'j00000002', ended: 'done', printer_fault: null } };
  const seen = (id) => id === ID;
  assert.equal(badge(NEWS, { seen }), null);
  assert.equal(badge(next, { seen }).kind, 'done');
});

test('a wrong browser clock changes nothing', () => {
  // the page's clock a year ahead: the end is placed from the age, so the same badge and words
  const ahead = ANSWERED + 365 * 24 * 3_600_000;
  const a = iconOf(NEWS, { now: ANSWERED, answeredAt: ANSWERED, offsetMin: 480 });
  const b = iconOf(NEWS, { now: ahead, answeredAt: ahead, offsetMin: 480 });
  assert.deepEqual(a, b);
  assert.equal(b.badge.kind, 'failed');
});

// ---- seen

// One browser: one storage of records, one clock; each tab its storage module begun for one user,
// its seen endings, and the store the watch reads.
function browser() {
  return { records: new FakeRecords(), locks: new FakeLocks(), clock: new FakeClock(ANSWERED) };
}
async function tab(b, { user = 'u1', lines = [], where = { group: 'g1', printer: 'p2179899153f1b1a3' } } = {}) {
  let n = 0;
  const storage = createStorage({
    openRecords: () => b.records.open(), locks: b.locks.forTab(`t${Math.random()}`), tab: new FakeTab(), clock: b.clock,
    newId: () => { n += 1; return `plate-${n}-${Math.random()}`; }, report: () => {},
  });
  await storage.begin({ user, groups: [{ id: 'g1', name: 'Group' }] });
  const seen = createSeenEndings({
    storage, clock: b.clock, line: (what, fields) => lines.push({ what, ...fields }), where: () => where,
  });
  return { storage, seen, lines };
}
const settle = async () => { for (let i = 0; i < 20; i += 1) await Promise.resolve(); };

// A page: a fake document target, a store with its step, what the screen shows, and visibility.
function page(seen) {
  const listeners = {};
  const target = { addEventListener: (type, fn) => { listeners[type] = fn; } };
  const store = createStore();
  store.set({ step: 'parts' });
  const screen = { shown: null, visible: true };
  watchSeen({ seen, store, target, onScreen: () => screen.shown, visible: () => screen.visible });
  return { store, screen, click: () => listeners.click({}), key: () => listeners.keydown({}) };
}

test('seen only when visible and acted on', async () => {
  const b = browser();
  const t = await tab(b);
  const p = page(t.seen);
  // an action with nothing on the screen sees nothing
  p.click();
  await settle();
  assert.equal(t.seen.isSeen(ID), false);
  // on the screen while the page is hidden: nothing
  p.screen.shown = SHOWN;
  p.screen.visible = false;
  p.key();
  await settle();
  assert.equal(t.seen.isSeen(ID), false);
  // on the screen, visible, and nothing done: nothing
  p.screen.visible = true;
  await settle();
  assert.equal(t.seen.isSeen(ID), false);
  // then a key: seen
  p.key();
  await settle();
  assert.equal(t.seen.isSeen(ID), true);
  assert.deepEqual(t.lines, [{ what: 'last_ending_seen', ending_id: ID, ended: 'failed' }]);
});

test('seen only when visible and acted on: a step change sees what the step left showed, and a click', async () => {
  const b = browser();
  const t = await tab(b);
  const p = page(t.seen);
  p.screen.shown = SHOWN;
  p.store.set({ step: 'send' });          // the Send step tells it now
  await settle();
  assert.equal(t.seen.isSeen(ID), false, 'arriving on the step is not seeing it');
  p.screen.shown = null;                   // the next step shows nothing of it
  p.store.set({ step: 'preview' });
  await settle();
  assert.equal(t.seen.isSeen(ID), true, 'leaving the step that showed it is');
  // a click, on another ending
  const other = { id: 'e5d0c7a1b29f4e36', ended: 'done' };
  p.screen.shown = other;
  p.click();
  await settle();
  assert.equal(t.seen.isSeen(other.id), true);
  // each line once
  p.click();
  await settle();
  assert.equal(t.lines.filter((l) => l.what === 'last_ending_seen').length, 2);
});

test('seen in one tab clears the badge in the others', async () => {
  const b = browser();
  const one = await tab(b);
  const two = await tab(b);
  let told = 0;
  two.seen.subscribe(() => { told += 1; });
  await one.seen.badgeDrawn(SHOWN);
  await one.seen.acted(SHOWN);
  assert.equal(two.seen.isSeen(ID), false, 'until the other tab reads the record again');
  // (until it has read the record once, a tab draws no badge: a reload never flashes one seen)
  assert.equal(two.seen.known(), false);
  await two.seen.refresh();
  assert.equal(two.seen.known(), true);
  assert.equal(two.seen.isSeen(ID), true);
  assert.equal(told, 1);
  assert.equal(badge(NEWS, { seen: two.seen.isSeen }), null);
  // the badge line once in this browser: the second tab, drawing the badge, sends none
  await two.seen.badgeDrawn(SHOWN);
  assert.deepEqual([...one.lines, ...two.lines].map((l) => l.what), ['last_ending_badge_shown', 'last_ending_seen']);
});

test('seen for this user and printer only, and for the news window', async () => {
  const b = browser();
  const one = await tab(b);
  await one.seen.acted(SHOWN);
  // the same id under another printer, or another group, is not seen
  const elsewhere = await tab(b, { where: { group: 'g1', printer: 'p0000000000000000' } });
  await elsewhere.seen.refresh();
  assert.equal(elsewhere.seen.isSeen(ID), false);
  const otherGroup = await tab(b, { where: { group: 'g2', printer: 'p2179899153f1b1a3' } });
  await otherGroup.seen.refresh();
  assert.equal(otherGroup.seen.isSeen(ID), false);
  // another user signing in on this browser clears the record
  await tab(b, { user: 'u2' });
  assert.equal(b.records.value('seen_endings'), undefined);
  // what is older than the news window is dropped at the next write
  const again = await tab(b);
  await again.seen.acted(SHOWN);
  await b.clock.advance(NEWS_WINDOW_MS);
  await again.seen.acted({ id: 'j00000002', ended: 'done' });
  assert.deepEqual(b.records.value('seen_endings').entries.map((e) => e.id), ['j00000002']);
});

test('storage refused: seen in this tab only', async () => {
  const b = browser();
  b.records.unavailable = true;
  const one = await tab(b);
  const two = await tab(b);
  await one.seen.acted(SHOWN);
  await two.seen.refresh();
  assert.equal(one.seen.isSeen(ID), true);
  assert.equal(two.seen.isSeen(ID), false);
  // a write the browser refuses keeps it in the tab too
  const c = browser();
  const three = await tab(c);
  c.records.refuse('seen_endings');
  await three.seen.acted(SHOWN);
  assert.equal(three.seen.isSeen(ID), true);
});

test('storage cleared, or a second browser: the badge until the window ends', async () => {
  const b = browser();
  const one = await tab(b);
  await one.seen.acted(SHOWN);
  b.records.clearAll();
  const fresh = await tab(b);
  await fresh.seen.refresh();
  assert.equal(fresh.seen.isSeen(ID), false);
  assert.equal(badge(NEWS, { seen: fresh.seen.isSeen }).kind, 'failed');
  // the tab that saw it keeps it in its memory
  assert.equal(one.seen.isSeen(ID), true);
  const other = await tab(browser());
  assert.equal(badge(NEWS, { seen: other.seen.isSeen }).kind, 'failed');
});

test('seen keeps the Send step and the details', () => {
  const seen = (id) => id === ID;
  const at = { now: ANSWERED, answeredAt: ANSWERED, offsetMin: 480 };
  assert.equal(iconOf(NEWS, { ...at, seen }).badge, null);
  // the details and the Send step keep naming the ending for the rest of the window
  assert.ok(detailsOf(NEWS, at).rows.some((r) => r.ending === 'Alex Chen\'s print of 8 instances of Gusset Plate failed at 3:12 pm, at layer 51 of 74.'));
  assert.equal(sendView({ offered: true, printer: NEWS, answeredAt: ANSWERED }, { ...at, filament: 'PETG' }).clearLine.lead, 'Alex Chen\'s print failed at 3:12 pm.');
});
