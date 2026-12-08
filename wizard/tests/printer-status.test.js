// The printer-status icon and the printer details, in the parts that need no drawing
// (wizard/README-details.md, "By phase", phase 5 item 3; "The printer, from phase 5", "The
// printer-status icon"): asking GET /api/printer when the page opens, every PRINTER_POLL_S after
// and at once when asked to; what the icon says for every `state` of the contract; and what the
// details say for each, with the lines of a print no longer followed and of an old connector. The
// fake front server is the Node fake with its printer's model, on the fake clock. The drawing,
// the opening on rest and the pinning by a click are in tests_browser/test_printer_icon.py.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { createApi } from '../src/api.js';
import { PAIRED_POLL_FOR_S, PAIRED_POLL_S, PRINTER_POLL_S, DETAILS_OPEN_MS, DETAILS_CLOSE_MS, NEWS_WINDOW_H } from '../src/page-constants.js';
import { createPrinterStatus, pollSecondsOf } from '../src/printer.js';
import { PRINTER_STATES, detailsOf, iconOf, isPrinter, timeOfDay } from '../src/printer-model.js';
import { createStore } from '../src/state.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer, errorReport, example, steps } from './fakes/front_server.js';

const file = (name) => example(`wizard-front/${name}`);
const printerOf = (name) => file(name).printer;
const UTC = 0;            // the details' times read in UTC, so that the test is the same anywhere

function setUp() {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  const store = createStore();
  store.set({ group: 'g' });
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const status = createPrinterStatus({ api, clock, store });
  return { clock, server, store, api, status };
}

const asks = (server) => server.made('GET', '/api/printer').length;

// ---- asking

test('a status request the loop guard refuses is not asked again at once, and refresh resolves', async () => {
  // a refused request resolves at once as stopped: asking again on it froze the tab in an
  // endless loop of microtasks (review of Sun 2026-12-06)
  const clock = new FakeClock();
  const store = createStore();
  store.set({ group: 'g' });
  let asked = 0;
  const api = { get: async () => { asked += 1; if (asked > 50) throw new Error('asked in a loop'); return { ok: false, stopped: true, guarded: true }; } };
  const status = createPrinterStatus({ api, clock, store });
  status.start();
  await status.refresh();
  for (let i = 0; i < 20; i += 1) await Promise.resolve();
  assert.equal(asked, 1);
});

test('the figures of the printer\'s status are the details file\'s', () => {
  assert.equal(PRINTER_POLL_S, 10);
  assert.deepEqual([DETAILS_OPEN_MS, DETAILS_CLOSE_MS], [150, 300]);
  assert.equal(NEWS_WINDOW_H, 12);
});

test('the page asks for the printer\'s status when it opens and every PRINTER_POLL_S after each answer', async () => {
  const { clock, server, store, status } = setUp();
  server.setPrinter(file('printer-free.json'));
  assert.equal(store.get().printerStatus, null);
  status.start();
  await clock.advance(0);
  assert.equal(asks(server), 1);
  assert.equal(store.get().printerStatus.offered, true);
  assert.deepEqual(store.get().printerStatus.printer, printerOf('printer-free.json'));
  assert.equal(store.get().printerStatus.answeredAt, clock.now());
  await clock.advance(PRINTER_POLL_S * 1000 - 1);
  assert.equal(asks(server), 1);
  await clock.advance(1);
  assert.equal(asks(server), 2);
  server.setPrinter(file('printer-printing-yours.json'));
  await clock.advance(PRINTER_POLL_S * 1000);
  assert.equal(asks(server), 3);
  assert.equal(store.get().printerStatus.printer.state, 'printing');
});

test('the seconds between two asks are the page tag\'s when the front server wrote one, else PRINTER_POLL_S', async () => {
  assert.equal(pollSecondsOf('0.25'), 0.25);
  assert.equal(pollSecondsOf('3'), 3);
  for (const content of [null, '', '0', '0.0', '-1', 'soon', '1e3', ' 2']) {
    assert.equal(pollSecondsOf(content), PRINTER_POLL_S, String(content));
  }
  const { clock, server, store, api } = setUp();
  server.setPrinter(file('printer-free.json'));
  const status = createPrinterStatus({ api, clock, store, pollS: 0.25 });
  status.start();
  await clock.advance(0);
  assert.equal(asks(server), 1);
  await clock.advance(249);
  assert.equal(asks(server), 1);
  await clock.advance(1);
  assert.equal(asks(server), 2);
});

test('the next ask waits for the answer: a held answer is never asked over', async () => {
  const { clock, server, status } = setUp();
  server.script('GET', '/api/printer', steps.hold());
  status.start();
  // within the attempt's 15 s, after which the module that makes every request tries again
  await clock.advance(PRINTER_POLL_S * 1000 + 1);
  assert.equal(asks(server), 1);
  server.made('GET', '/api/printer')[0].held.release();
  await clock.advance(0);
  await clock.advance(PRINTER_POLL_S * 1000);
  assert.equal(asks(server), 2);
});

test('refresh asks at once, and once only while an ask is under way', async () => {
  const { clock, server, status } = setUp();
  status.start();
  await clock.advance(3000);
  status.refresh();
  await clock.advance(0);
  assert.equal(asks(server), 2);
  // the next regular ask counts from the refreshed answer
  await clock.advance(PRINTER_POLL_S * 1000 - 1);
  assert.equal(asks(server), 2);
  await clock.advance(1);
  assert.equal(asks(server), 3);
  server.script('GET', '/api/printer', steps.hold());
  status.refresh();
  await clock.advance(0);
  status.refresh();
  status.refresh();
  await clock.advance(0);
  assert.equal(asks(server), 4);
  server.made('GET', '/api/printer')[3].held.release();
  await clock.advance(0);
  assert.equal(asks(server), 5, 'asked again once the held answer arrived');
});

test('refresh resolves once the answer asked for is shown, also when it waited for an ask under way', async () => {
  const { clock, server, store, status } = setUp();
  server.setPrinter(file('printer-free.json'));
  status.start();
  await clock.advance(0);
  server.setPrinter(file('printer-printing-yours.json'));
  const shown = await status.refresh();
  assert.equal(shown.printer.state, 'printing');
  assert.equal(store.get().printerStatus, shown);
  // an ask under way: the refresh is the ask after it, which sees what came after the press
  server.script('GET', '/api/printer', steps.hold());
  status.refresh();
  await clock.advance(0);
  let told = null;
  status.refresh().then((s) => { told = s; });
  server.setPrinter(file('printer-paired.json'));
  server.made('GET', '/api/printer')[2].held.release();
  await clock.advance(0);
  await clock.advance(0);
  assert.equal(asks(server), 4);
  assert.equal(told.printer.state, 'not_heard_from');
});

test('refresh before the page has opened, or against a front server of phase 2, resolves with what is shown', async () => {
  const { clock, server, store, status } = setUp();
  assert.equal(await status.refresh(), null);
  server.script('GET', '/api/printer', steps.report(errorReport('front.no_such_request')));
  status.start();
  await clock.advance(0);
  assert.equal((await status.refresh()).offered, false);
  assert.equal(asks(server), 1);
  assert.equal(store.get().printerStatus.offered, false);
});

test('show puts the printer of a pairing\'s or an unpairing\'s answer on the icon at once', async () => {
  const { clock, server, store, status } = setUp();
  status.start();
  await clock.advance(0);
  const unpairedAt = clock.now();
  assert.equal(store.get().printerStatus.printer.state, 'no_printer');
  await clock.advance(3000);
  status.show(printerOf('printer-paired.json'));
  assert.deepEqual(store.get().printerStatus, { offered: true, printer: printerOf('printer-paired.json'), answeredAt: clock.now(), unpairedAt });
  status.show({ state: 'asleep' });
  assert.equal(store.get().printerStatus.printer.state, 'not_heard_from', 'a printer the page cannot show changes nothing');
  assert.equal(asks(server), 1);
});

test('the moment the page last saw no printer paired is kept from answer to answer, renewed by each such answer, and forgotten with the group', async () => {
  const { clock, server, store, status } = setUp();
  server.setPrinter(file('printer-free.json'));
  status.start();
  await clock.advance(0);
  assert.equal('unpairedAt' in store.get().printerStatus, false, 'none while the page has seen none');
  await clock.advance(5000);
  status.show(printerOf('printer-unpaired.json'));
  const first = clock.now();
  assert.equal(store.get().printerStatus.unpairedAt, first);
  server.setPrinter(file('printer-paired.json'));
  await clock.advance(10_000);
  assert.equal(store.get().printerStatus.printer.state, 'not_heard_from');
  assert.equal(store.get().printerStatus.unpairedAt, first, 'kept by the answers after it');
  server.setPrinter(file('printer-no-printer.json'));
  await clock.advance(1000);
  await status.refresh();
  assert.equal(store.get().printerStatus.unpairedAt, clock.now(), 'renewed');
  store.set({ group: 'h' });
  assert.equal('unpairedAt' in store.get().printerStatus, false, 'another group\'s printer');
});

test('a change of the current group forgets the printer shown and asks at once', async () => {
  const { clock, server, store, status } = setUp();
  server.setPrinter(file('printer-free.json'));
  status.start();
  await clock.advance(0);
  server.script('GET', '/api/printer', steps.hold());
  store.set({ group: 'h' });
  await clock.advance(0);
  assert.equal(asks(server), 2);
  assert.equal(store.get().printerStatus.printer, null);
  assert.equal(server.made('GET', '/api/printer')[1].headers['x-penguinslicer-group'], 'h');
});

test('a change of the current group while an ask is under way stops that ask and asks for the new group at once', async () => {
  const { clock, server, store, status } = setUp();
  server.setPrinter(file('printer-free.json'));
  server.script('GET', '/api/printer', steps.hold(), steps.hold());
  status.start();
  await clock.advance(0);
  assert.equal(asks(server), 1);
  store.set({ group: 'h' });
  await clock.advance(0);
  assert.equal(asks(server), 2, 'asked at once, not after the held answer');
  assert.equal(server.made('GET', '/api/printer')[1].headers['x-penguinslicer-group'], 'h');
  assert.equal(store.get().printerStatus.printer, null);
  server.made('GET', '/api/printer')[1].held.release();
  await clock.advance(0);
  assert.deepEqual(store.get().printerStatus.printer, printerOf('printer-free.json'));
});

test('an answer for the group that was current when it was asked, arriving after a change of group, is never shown, and the new group is asked at once', async () => {
  const { clock, server, store, api } = setUp();
  server.setPrinter(file('printer-free.json'));
  // the group changes after the answer has come and before the page has read it
  let flip = true;
  const late = { ...api, get: async (path, options) => {
    const answer = await api.get(path, options);
    if (flip) { flip = false; store.set({ group: 'h' }); }
    return answer;
  } };
  const status = createPrinterStatus({ api: late, clock, store });
  server.script('GET', '/api/printer', steps.answer(200, file('printer-free.json')), steps.hold());
  status.start();
  await clock.advance(0);
  assert.equal(store.get().printerStatus.printer, null, 'group g\'s printer is not shown for group h');
  assert.equal(asks(server), 2, 'group h asked at once');
  assert.equal(server.made('GET', '/api/printer')[1].headers['x-penguinslicer-group'], 'h');
});

test('a front server without the printer\'s requests (phase 2) hides the icon and is not asked again', async () => {
  const { clock, server, store, status } = setUp();
  server.script('GET', '/api/printer', steps.report(errorReport('front.no_such_request')));
  status.start();
  await clock.advance(PRINTER_POLL_S * 5000);
  assert.equal(asks(server), 1);
  assert.deepEqual(store.get().printerStatus, { offered: false, printer: null, answeredAt: clock.start });
});

test('a refusal, or an answer that holds no printer the page can show, shows the state as not known yet, and the asking goes on', async () => {
  const { clock, server, store, status } = setUp();
  server.script('GET', '/api/printer',
    steps.report(errorReport('front.not_signed_in')),
    steps.answer(200, { printer: { state: 'asleep' } }),
    steps.answer(200, { nothing: true }));
  status.start();
  for (let i = 0; i < 3; i += 1) {
    await clock.advance(i ? PRINTER_POLL_S * 1000 : 0);
    assert.equal(store.get().printerStatus.offered, true);
    assert.equal(store.get().printerStatus.printer, null, `answer ${i + 1}`);
  }
  await clock.advance(PRINTER_POLL_S * 1000);
  assert.equal(store.get().printerStatus.printer.state, 'no_printer');
});

test('quickly() asks every PAIRED_POLL_S while the state is not_heard_from, for PAIRED_POLL_FOR_S at most, and does nothing before the page opens', async () => {
  const { clock, server, status } = setUp();
  server.setPrinter(file('printer-paired.json'));
  status.quickly();
  await clock.advance(PAIRED_POLL_FOR_S * 1000);
  assert.equal(asks(server), 0, 'nothing before start');
  status.start();
  await clock.advance(3000);
  assert.equal(asks(server), 1);
  // a regular ask is waiting: quickly() brings it to a second from now
  status.quickly();
  await clock.advance(PAIRED_POLL_S * 1000);
  assert.equal(asks(server), 2);
  await clock.advance((PAIRED_POLL_FOR_S - 1) * 1000);
  assert.equal(asks(server), 1 + PAIRED_POLL_FOR_S);
  await clock.advance(PRINTER_POLL_S * 1000 - 1);
  assert.equal(asks(server), 1 + PAIRED_POLL_FOR_S, 'back to every PRINTER_POLL_S');
  await clock.advance(1);
  assert.equal(asks(server), 2 + PAIRED_POLL_FOR_S);
});

test('after quickly() a page whose own interval is under PAIRED_POLL_S keeps asking at its own interval, never slower', async () => {
  const { clock, server, store, api } = setUp();
  server.setPrinter(file('printer-paired.json'));
  const status = createPrinterStatus({ api, clock, store, pollS: 0.25 });
  status.start();
  await clock.advance(0);
  assert.equal(asks(server), 1);
  status.quickly();
  await clock.advance(250);
  assert.equal(asks(server), 2);
  await clock.advance(PAIRED_POLL_S * 1000);
  assert.equal(asks(server), 2 + PAIRED_POLL_S * 4);
});

test('a 429 to the status keeps what the page showed, and is asked again after its Retry-After', async () => {
  const { clock, server, store, status } = setUp();
  server.setPrinter(file('printer-free.json'));
  status.start();
  await clock.advance(0);
  const shown = store.get().printerStatus;
  server.refuse('status', 'delivery.rate_limited', { retryAfter: 12 });
  await clock.advance(PRINTER_POLL_S * 1000);
  assert.equal(store.get().printerStatus, shown);
  await clock.advance(12_000);
  assert.equal(asks(server), 3);
  assert.notEqual(store.get().printerStatus, shown);
});

// ---- the icon

const STATE_ICON = {
  free: ['idle', 'Free'],
  sending: ['sending', 'Sending'],
  starting: ['printing', 'Printing 61%'],
  preparing: ['printing', 'Preparing'],
  // a front server of before `preparing`: shown as `preparing`
  heating: ['printing', 'Preparing'],
  printing: ['printing', 'Printing 61%'],
  waiting_for_person: ['waiting', 'Waiting'],
  // a front server of before the last ending: read as free, never Failed
  failed: ['idle', 'Free'],
  offline: ['offline', 'Not connected'],
  unreachable: ['offline', 'Not connected'],
  not_understood: ['unknown', '?'],
  no_printer: ['none', 'No printer'],
  not_heard_from: ['pending', '…'],
};

function printerIn(state, current = {}) {
  const base = printerOf('printer-printing-yours.json');
  return { ...base, state, current: { ...base.current, percent: 61.7, ...current } };
}

test('the contract\'s twelve states and an older front server\'s heating, each with its icon', () => {
  assert.deepEqual([...PRINTER_STATES].sort(), Object.keys(STATE_ICON).sort());
  for (const [state, [key, text]] of Object.entries(STATE_ICON)) {
    const icon = iconOf(state === 'no_printer' ? printerOf('printer-no-printer.json') : printerIn(state));
    assert.deepEqual([icon.key, icon.text], [key, text], state);
    assert.equal(typeof icon.sentence, 'string');
  }
});

test('the icon says a printing percent when it is known, rounded down, and Printing alone when it is not', () => {
  assert.equal(iconOf(printerIn('printing', { percent: 99.9 })).text, 'Printing 99%');
  assert.equal(iconOf(printerIn('printing', { percent: 0 })).text, 'Printing 0%');
  assert.equal(iconOf(printerIn('printing', { percent: null })).text, 'Printing');
});

test('the icon with no answer yet, or a status not known, is the grey dot and "…"', () => {
  assert.deepEqual([iconOf(null).key, iconOf(null).text], ['pending', '…']);
});

test('the screen reader hears one sentence, naming the printer', () => {
  assert.equal(iconOf(printerOf('printer-free.json')).sentence, 'Shop H2S is free');
  assert.equal(iconOf(printerOf('printer-no-printer.json')).sentence, 'No printer is paired');
  // the wait is never joined to a stage's name: the fault is in the details, in the printer's words
  assert.equal(iconOf(printerOf('printer-waiting-for-person.json')).sentence, 'Shop H2S is waiting for a person');
  assert.equal(iconOf(printerOf('printer-gone-quiet.json')).sentence, 'PenguinSlicer is not connected to Shop H2S. The printer connector is offline.');
});

// ---- the details

const ANSWERED = Date.parse('2026-11-28T19:00:00Z');
const details = (printer, { now = ANSWERED, answeredAt = ANSWERED } = {}) => detailsOf(printer, { now, answeredAt, offsetMin: UTC });
const text = (d) => d.rows.map((r) => r.note ?? r.late ?? (r.grid ? r.grid.map(([k, v]) => `${k}: ${v}`).join(' | ') : r.bar !== undefined ? `bar ${r.bar}` : '')).filter(Boolean);

test('times of day are read as a clock is, in the browser\'s time zone', () => {
  assert.equal(timeOfDay(Date.parse('2026-11-28T11:25:00Z'), 0), '11:25 am');
  assert.equal(timeOfDay(Date.parse('2026-11-28T00:05:00Z'), 0), '12:05 am');
  assert.equal(timeOfDay(Date.parse('2026-11-28T12:00:00Z'), 0), '12:00 pm');
  assert.equal(timeOfDay(Date.parse('2026-11-28T19:25:00Z'), 480), '11:25 am');
});

test('no printer paired: the note and the link to how to pair a printer', () => {
  const d = details(printerOf('printer-no-printer.json'));
  assert.equal(d.title, 'No printer');
  assert.deepEqual(text(d), ['PenguinSlicer needs to be paired with a printer.']);
  assert.equal(d.rows[0].link.text, 'How to pair a printer');
  assert.equal(d.rows[0].link.href, `${PAGE_ON_GITHUB}`);
});

// The page "How to pair a printer" (docs/guides/how-to-pair-a-printer.md), read on GitHub since
// nothing serves it, with its section on bringing the printer connector up to date.
const PAGE_ON_GITHUB = 'https://github.com/6238/PenguinSlicer/blob/main/docs/guides/how-to-pair-a-printer.md';

test('the two links lead to the page on how to pair a printer, which exists with the section the second names', () => {
  const page = readFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'docs', 'guides', 'how-to-pair-a-printer.md'), 'utf8');
  assert.match(page, /^# How to pair a printer$/m);
  assert.match(page, /^## Bringing the printer connector up to date$/m);
  const old = details({ ...printerOf('printer-free.json'), connector: { version: '1.0.3', outdated: true } });
  assert.equal(old.rows.at(-1).link.href, `${PAGE_ON_GITHUB}#bringing-the-printer-connector-up-to-date`);
});

test('free, from a front server of before the last ending: nothing printing, and no line of the last print', () => {
  // (the last ending's lines come from `last_ending` only: tests/printer-last-ending.test.js)
  const d = details(printerOf('printer-free.json'));
  assert.equal(d.title, 'Shop H2S');
  assert.deepEqual(text(d), ['Nothing is printing.']);
});

test('free with no last print, or one that did not finish, says only that nothing is printing', () => {
  const free = printerOf('printer-free.json');
  assert.deepEqual(text(details({ ...free, last_print: null })), ['Nothing is printing.']);
  assert.deepEqual(text(details({ ...free, last_print: { ...free.last_print, ended: 'cancelled' } })), ['Nothing is printing.']);
});

test('the user\'s own print: who sent it with "(you)", percent done, time left and expected finish', () => {
  const d = details(printerOf('printer-printing-yours.json'));
  assert.deepEqual(text(d), ['Sent by: Alex Chen (you) | Done: 38% | Time left: 33 min | Expected finish: 7:33 pm']);
});

test('a print started at the printer: the line that says so, then the same figures', () => {
  const d = details(printerOf('printer-busy-at-the-printer.json'));
  assert.deepEqual(text(d), ['Started at the printer, not from PenguinSlicer.', 'Done: 12% | Time left: 1 h 35 min | Expected finish: 8:35 pm']);
});

test('the contract\'s example of a print being prepared: Preparing on the icon, its figures in the details, 0 included', () => {
  const p = printerOf('printer-preparing-yours.json');
  assert.deepEqual([iconOf(p).key, iconOf(p).text], ['printing', 'Preparing']);
  assert.match(text(details(p))[0], /^Sent by: Alex Chen \(you\) \| Done: preparing \| Time left: 18 min \| Expected finish: /);
});

test('preparing, and an older front server\'s heating: "preparing" for the percent done, the time left given', () => {
  for (const state of ['preparing', 'heating']) {
    const d = details(printerIn(state, { percent: 0, remaining_min: 60 }));
    assert.deepEqual(text(d), ['Sent by: Alex Chen (you) | Done: preparing | Time left: 1 h 0 min | Expected finish: 8:00 pm'], state);
  }
});

test('sending: the plate\'s description and who sent it, with the share sent and its bar once the upload has begun', () => {
  const sending = printerIn('sending', { percent: null, sent_percent: null, layer: null, total_layers: null, remaining_min: null });
  assert.deepEqual(text(details(sending)), ['Sending: 8 instances of Gusset Plate | Sent by: Alex Chen (you)']);
  assert.deepEqual(text(details(printerOf('printer-sending.json'))),
    ['Sending: 4 instances of L Bracket | Sent by: Sam Rivera | Done: sending 40%', 'bar 0.4']);
  // the share is the upload's, never the printer's percent, which is null while sending
  assert.deepEqual(text(details(printerIn('sending', { percent: 70, sent_percent: 0, remaining_min: null }))),
    ['Sending: 8 instances of Gusset Plate | Sent by: Alex Chen (you) | Done: sending 0%', 'bar 0']);
});

test('the icon says the share sent while a plate is on its way, Sending alone before the upload begins', () => {
  assert.equal(iconOf(printerOf('printer-sending.json')).text, 'Sending 40%');
  assert.equal(iconOf(printerIn('sending', { sent_percent: 0 })).text, 'Sending 0%');
  assert.equal(iconOf(printerIn('sending', { sent_percent: 100 })).text, 'Sending 100%');
  assert.equal(iconOf(printerIn('sending', { sent_percent: null })).text, 'Sending');
  assert.equal(iconOf(printerIn('starting', { sent_percent: 40, percent: null })).text, 'Printing');
});

test('a share sent that is not a number is an answer the page cannot show', () => {
  assert.equal(isPrinter(printerIn('sending', { sent_percent: '40' })), false);
  assert.equal(isPrinter(printerIn('sending', { sent_percent: null })), true);
});

test('a share sent outside 0 to 100 is an answer the page cannot show, never "Sending 150%"', () => {
  assert.equal(isPrinter(printerIn('sending', { sent_percent: 150 })), false);
  assert.equal(isPrinter(printerIn('sending', { sent_percent: -1 })), false);
  assert.equal(iconOf(printerIn('sending', { sent_percent: 150 })).text, '…');
  assert.equal(isPrinter(printerIn('sending', { sent_percent: 0 })), true);
  assert.equal(isPrinter(printerIn('sending', { sent_percent: 100 })), true);
});

test('waiting for a person: who sent it, percent done, and in amber the printer\'s own sentence with its code, then what to do at the printer; never the wait joined to a stage', () => {
  const p = printerOf('printer-waiting-for-person.json');
  const fault = { code: '0500-8061', message: 'No print plate detected. Please make sure it is placed correctly.', kind: 'print_error' };
  const there = 'Fix the error showing on the printer\'s screen, then resume the print from the printer\'s screen.';
  const d = details({ ...p, current: { ...p.current, waiting_label: undefined, printer_fault: fault, at_the_printer: there } });
  // The plate was missed while heating: no figure of this print is known yet.
  assert.deepEqual(text(d), ['Sent by: Sam Rivera', `The printer says: "${fault.message}" (0500-8061). ${there}`]);
  const later = details({ ...p, current: { ...p.current, percent: 54, printer_fault: fault, at_the_printer: there } });
  assert.equal(text(later)[0], 'Sent by: Sam Rivera | Done: 54%');
  assert.ok(d.rows.some((r) => r.late));
  const codeAlone = details({ ...p, current: { ...p.current, printer_fault: { ...fault, message: null }, at_the_printer: null } });
  assert.equal(codeAlone.rows.at(-1).late, 'The printer reports 0500-8061 and gives no description of it.');
  // the contract's example of a fault with PenguinSlicer's hint: the hint after the printer's
  // sentence, marked as ours
  const hinted = printerOf('printer-waiting-with-hint.json');
  assert.equal(isPrinter(hinted), true);
  const h = hinted.current.printer_fault;
  assert.equal(details(hinted).rows.at(-1).late,
    `The printer says: "${h.message}" (0500-8086). PenguinSlicer's note: ${h.hint} ${hinted.current.at_the_printer}`);
});

test('failed, from a front server of before the last ending, is read as free: Free on the icon, nothing printing in the details', () => {
  const failed = printerOf('printer-failed.json');
  assert.deepEqual([iconOf(failed).key, iconOf(failed).text, iconOf(failed).sentence], ['idle', 'Free', 'Shop H2S is free']);
  assert.deepEqual(text(details(failed)), ['Nothing is printing.']);
  assert.deepEqual(text(details({ ...failed, last_print: null })), ['Nothing is printing.']);
});

test('a print gone quiet: its last figures, its finish counted from the last news, and when that came, also once the icon says Not connected', () => {
  const quiet = printerOf('printer-gone-quiet.json');
  assert.equal(iconOf(quiet).text, 'Not connected');
  const d = details(quiet);
  // the last news 154 s before the answer at 7:00 pm, 21 minutes left then
  assert.deepEqual(text(d), ['Sent by: Alex Chen (you) | Done: 61% | Time left: 21 min | Expected finish: 7:18 pm', 'No news since 6:57 pm.']);
});

// A front server of before the outage's fields: offline is the case connector_offline, its time
// from `silent_for_s`, and unreachable is not_known with no time (the design's texts are tested
// whole in printer-cases.test.js).
const WHAT_IT_IS = 'The printer connector is the program that links PenguinSlicer to the printer. PenguinSlicer cannot tell whether the printer is on until the printer connector is online again.';
const WITHIN_1 = 'When it works, the printer\'s status appears here within 1 minute.';
// The printer object of a front server of before: without the fields of a printer that cannot
// be connected to, which the contract's examples now carry.
const NEW_FIELDS = ['id', 'serial_end', 'address', 'address_source', 'connector_os', 'paired', 'outage', 'followed', 'connection_change'];
const ofBefore = (p) => Object.fromEntries(Object.entries(p).filter(([k]) => !NEW_FIELDS.includes(k)));

test('a printer object with fields it does not know: a page of before reads the fields it knows and ignores the rest', () => {
  // A page of before met a front server of now: the fields it knew are unchanged in meaning,
  // and a field it does not know changes nothing it shows.
  for (const name of ['printer-free.json', 'printer-printing-yours.json', 'printer-offline-at-least.json']) {
    const now = printerOf(name);
    assert.ok(NEW_FIELDS.every((k) => k in now), name);
    const unknown = { ...ofBefore(now), a_field_of_later: { anything: 1 } };
    assert.deepEqual(iconOf(unknown), iconOf(ofBefore(now)), name);
    assert.deepEqual(text(details(unknown)), text(details(ofBefore(now))), name);
  }
});

// The last ending (the design of Mon 2026-12-07): its copies of the contract's examples not yet
// built, in tests/fakes/last-ending/.
const lastEndingFixture = (name) => JSON.parse(readFileSync(join(dirname(fileURLToPath(import.meta.url)), 'fakes', 'last-ending', name), 'utf8'));

test('a front server of before the last ending: failed read as free, no last_ending, no badge', () => {
  // a page of now and a front server of before: `failed`, `last_print` as before, neither new field
  const failed = printerOf('printer-failed.json');
  assert.ok(!('last_ending' in failed) && !('printer_notice' in failed));
  const icon = iconOf(failed, { now: Date.parse(failed.last_print.ended_at) + 60_000 });
  assert.deepEqual([icon.key, icon.text, icon.badge], ['idle', 'Free', null]);
  assert.deepEqual(text(details(failed)), ['Nothing is printing.']);
  // and a page of before reading the new fields of a front server of now ignores them: the icon of
  // the states it knows and the lines it drew are those of an answer without them
  const news = lastEndingFixture('printer-free-news-failed.json').printer;
  const withoutNew = { ...news };
  delete withoutNew.last_ending;
  delete withoutNew.printer_notice;
  assert.equal(iconOf(withoutNew).text, iconOf(news).text);
});

test('an answer without last_ending between two with one', async () => {
  // two front servers during a deploy, one of before: the badge does not flicker; two answers in a
  // row without the key end it
  const { clock, server, store, status } = setUp();
  const news = lastEndingFixture('printer-free-news-failed.json');
  const before = JSON.parse(JSON.stringify(news));
  delete before.printer.last_ending;
  delete before.printer.printer_notice;
  server.setPrinter(news);
  status.start();
  await clock.advance(0);
  const badgeNow = () => {
    const s = store.get().printerStatus;
    return iconOf(s.printer, { now: clock.now(), answeredAt: s.answeredAt }).badge;
  };
  assert.equal(badgeNow().kind, 'failed');
  server.setPrinter(before);
  await clock.advance(PRINTER_POLL_S * 1000);
  assert.equal(badgeNow().kind, 'failed', 'kept through one answer without the key');
  // its age counted on from the answer it came in, so the end stays where it was
  assert.equal(store.get().printerStatus.printer.last_ending.ended_age_s, news.printer.last_ending.ended_age_s + PRINTER_POLL_S);
  server.setPrinter(news);
  await clock.advance(PRINTER_POLL_S * 1000);
  server.setPrinter(before);
  await clock.advance(PRINTER_POLL_S * 1000);
  assert.equal(badgeNow().kind, 'failed');
  await clock.advance(PRINTER_POLL_S * 1000);
  assert.equal(badgeNow(), null, 'two answers in a row without it');
  assert.ok(!('last_ending' in store.get().printerStatus.printer));
});

test('offline with no print followed, from a front server of before: when PenguinSlicer last heard from the printer connector', () => {
  const offline = { ...ofBefore(printerOf('printer-gone-quiet.json')), current: null, silent_for_s: 420 };
  const said = ['The printer connector is offline. PenguinSlicer last heard from it at 6:53 pm.', WHAT_IT_IS, WITHIN_1];
  assert.deepEqual(text(details(offline)), said);
  assert.deepEqual(text(details(offline, { now: ANSWERED + 60_000 })), said);
});

test('offline since before a restart: "at least"', () => {
  assert.deepEqual(text(details(ofBefore(printerOf('printer-offline-at-least.json')))),
    ['The printer connector is offline. PenguinSlicer has not heard from it for at least 3 minutes.', WHAT_IT_IS, WITHIN_1]);
});

test('the connector out of the printer\'s reach, and a state not understood, with no print followed', () => {
  const free = printerOf('printer-free.json');
  assert.deepEqual(text(details({ ...free, state: 'unreachable', last_print: null })),
    ['PenguinSlicer cannot connect to the printer.', 'When it works, the printer\'s status appears here within 2 minutes.']);
  assert.deepEqual(text(details({ ...free, state: 'not_understood', last_print: null })),
    ['PenguinSlicer does not recognise the status Shop H2S is reporting, so you cannot send yet. Look at the printer\'s screen.']);
});

test('not heard from yet, and just after a code was typed', () => {
  const paired = printerOf('printer-paired.json');
  assert.deepEqual(text(details(paired)), ['Pairing is not finished. The printer connector has not connected yet. Check that it is still running.']);
  assert.deepEqual(text(details({ ...paired, pairing: 'complete' })), ['Waiting to hear from Shop H2S.']);
});

test('after a restart a followed print with no figures yet keeps its rows, under the line that the printer is not heard from yet', () => {
  const printing = printerOf('printer-printing-yours.json');
  const restarted = { ...printing, state: 'not_heard_from', last_print: null, current: { ...printing.current, percent: null, layer: null, total_layers: null, remaining_min: null } };
  assert.deepEqual(text(details(restarted)), ['Sent by: Alex Chen (you)', 'Waiting to hear from Shop H2S.']);
});


test('an old connector: the line and the link, under any row', () => {
  const free = printerOf('printer-free.json');
  const d = details({ ...free, connector: { version: '1.0.3', outdated: true } });
  const last = d.rows.at(-1);
  assert.equal(last.note, 'The printer connector for Shop H2S is out of date.');
  assert.equal(last.link.text, 'How to update it');
  assert.equal(d.rows.length, 2);
});

test('an old connector\'s line comes under a print\'s rows too, and under every state but no printer', () => {
  const outdated = { version: '1.0.3', outdated: true };
  const line = 'The printer connector for Shop H2S is out of date.';
  for (const name of ['printer-printing-yours.json', 'printer-busy-at-the-printer.json', 'printer-waiting-for-person.json',
    'printer-gone-quiet.json', 'printer-failed.json', 'printer-not-followed.json', 'printer-offline-at-least.json']) {
    const d = details({ ...printerOf(name), connector: outdated });
    assert.equal(d.rows.at(-1).note, line, name);
    assert.equal(d.rows.at(-1).link.text, 'How to update it', name);
  }
});

test('every printer of the contract\'s example files is one the page can show', () => {
  for (const name of ['printer-no-printer.json', 'printer-free.json', 'printer-printing-yours.json', 'printer-busy-at-the-printer.json',
    'printer-waiting-for-person.json', 'printer-gone-quiet.json', 'printer-offline-at-least.json', 'printer-failed.json',
    'printer-not-followed.json', 'printer-paired.json', 'printer-unpaired.json', 'printer-already-paired.json']) {
    const body = file(name);
    if (!body.printer) continue;
    assert.equal(isPrinter(body.printer), true, name);
  }
});

test('an answer outside the contract that the page cannot show is the grey dot and the line that the state is not known yet, never a throw or NaN', () => {
  const failed = printerOf('printer-failed.json');
  const printing = printerOf('printer-printing-yours.json');
  const free = printerOf('printer-free.json');
  const offline = printerOf('printer-offline-at-least.json');
  const outside = {
    'last_print without its sender': { ...failed, last_print: { ...failed.last_print, sender: null } },
    'last_print not an object': { ...free, last_print: 'yesterday' },
    'last_print with no time it ended': { ...free, last_print: { ...free.last_print, ended_at: 'soon' } },
    'remaining_min not a number': { ...printing, current: { ...printing.current, remaining_min: 'soon' } },
    'percent not a number': { ...printing, current: { ...printing.current, percent: '38' } },
    'current not an object': { ...printing, current: 7 },
    'a sender without a name': { ...printing, current: { ...printing.current, sender: { you: true } } },
    'silent_for_s not a number': { ...offline, silent_for_s: 'long' },
    'connector not an object': { ...free, connector: 'old' },
  };
  for (const [what, printer] of Object.entries(outside)) {
    assert.equal(isPrinter(printer), false, what);
    assert.deepEqual([iconOf(printer).key, iconOf(printer).text], ['pending', '…'], what);
    assert.deepEqual(text(details(printer)), ['Waiting to hear from the printer.'], what);
  }
});

test('the screen reader hears that PenguinSlicer is not connected, and the case\'s first sentence', () => {
  assert.equal(iconOf(printerOf('printer-offline-at-least.json')).sentence, 'PenguinSlicer is not connected to Shop H2S. The printer connector is offline.');
  assert.equal(iconOf({ ...printerOf('printer-free.json'), state: 'unreachable' }).sentence, 'PenguinSlicer is not connected to Shop H2S. PenguinSlicer cannot connect to the printer.');
});

test('no answer yet, or a status not known: the line that the state is not known yet', () => {
  assert.deepEqual(text(details(null)), ['Waiting to hear from the printer.']);
});

test('a hostile name or description is kept as text, never markup', () => {
  const printing = printerOf('printer-printing-yours.json');
  const hostile = { ...printing, name: '<img src=x onerror=alert(1)>', current: { ...printing.current, sender: { name: '<b>x</b>', you: false } } };
  const d = details(hostile);
  assert.equal(d.title, '<img src=x onerror=alert(1)>');
  assert.equal(d.rows[0].grid[0][1], '<b>x</b>');
});

// ---- the nozzle, the filament sources and the verdict on a plate
//
// The contract's two examples of the printer asked with a sliced plate.
const EXAMPLE_DIR = join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'contracts', 'examples', 'wizard-front');
const PLATE = {
  for_plate: JSON.parse(readFileSync(join(EXAMPLE_DIR, 'printer-free-for-plate.json'), 'utf8')),
  nozzle_refused: JSON.parse(readFileSync(join(EXAMPLE_DIR, 'printer-free-for-plate-nozzle-refused.json'), 'utf8')),
};

test('the status is asked with the plate\'s slice job only on the Send step with a sliced plate, and at once when that plate arrives there', async () => {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  server.setPrinter(PLATE.for_plate);
  const store = createStore();
  store.set({ group: 'g', step: 'preview' });
  let sliced = null;
  const plateSlice = () => (store.get().step === 'send' ? sliced : null);
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const status = createPrinterStatus({ api, clock, store, plateSlice });
  const paths = () => server.made('GET', '/api/printer').map((r) => r.path);
  status.start();
  await clock.advance(0);
  assert.deepEqual(paths(), ['/api/printer']);
  assert.equal(store.get().printerStatus.printer.for_plate, null, 'asked without a plate: no verdict');
  assert.equal('slice' in store.get().printerStatus, false);
  // a sliced plate on the Preview step asks nothing
  sliced = '5e2b8c19';
  store.set({ sliced: true });
  await clock.advance(0);
  assert.equal(paths().length, 1);
  // the Send step with it: asked at once, for that plate, and the answer says which
  store.set({ step: 'send' });
  await clock.advance(0);
  assert.deepEqual(paths(), ['/api/printer', '/api/printer?slice=5e2b8c19']);
  assert.equal(store.get().printerStatus.slice, '5e2b8c19');
  assert.deepEqual(store.get().printerStatus.printer.for_plate, PLATE.for_plate.printer.for_plate);
  // and every PRINTER_POLL_S after, still for that plate; a change of the store asks nothing more
  store.set({ expired: false });
  await clock.advance(PRINTER_POLL_S * 1000);
  assert.deepEqual(paths().slice(2), ['/api/printer?slice=5e2b8c19']);
  // back on the Preview step: the regular asking, without a plate
  store.set({ step: 'preview' });
  await clock.advance(PRINTER_POLL_S * 1000);
  assert.equal(paths().at(-1), '/api/printer');
  assert.equal('slice' in store.get().printerStatus, false);
});

test('a malformed nozzle, list of filament sources or verdict leaves the icon and the details as they were', () => {
  const free = printerOf('printer-free.json');
  for (const bad of [
    { nozzle: 'big' }, { nozzle: { diameter_mm: 'x' } }, { filament_sources: 'all' }, { filament_sources: [{ place: 1 }] },
    { for_plate: 7 }, { for_plate: { send_allowed: false, refusal: null } },
  ]) {
    const printer = { ...free, ...bad };
    assert.equal(isPrinter(printer), true, JSON.stringify(bad));
    assert.deepEqual(iconOf(printer), iconOf(free));
    assert.deepEqual(details(printer), details(free));
  }
  assert.equal(isPrinter(PLATE.for_plate.printer), true);
  assert.equal(isPrinter(PLATE.nozzle_refused.printer), true);
});
