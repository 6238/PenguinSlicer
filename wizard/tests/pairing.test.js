// Pairing and unpairing, in the parts that need no drawing (wizard/README-details.md, "By phase",
// phase 5 item 4; "Pairing a printer"): the pairing form's request and each answer of
// POST /api/printer/pairing, the recovery after a lost answer, the wait of a rate limit on the
// fake clock, and Unpair this printer with DELETE /api/printer/pairing, off during a print
// PenguinSlicer follows, and its refusal. The fake front server is the Node fake with its
// printer's model. The form, the link and the confirmation drawn are in
// tests_browser/test_pairing.py.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { PAIRED_POLL_FOR_S, PAIRED_POLL_S, PRINTER_POLL_S } from '../src/page-constants.js';
import { createPairing, unpairModel } from '../src/pairing.js';
import { createPrinterStatus } from '../src/printer.js';
import * as T from '../src/printer-sentences.js';
import { createStore } from '../src/state.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer, errorReport, example, printerExample, steps } from './fakes/front_server.js';

const file = printerExample;
const GROUP = '61a9c0d2e4b7f80012345678';
const GROUP_NAME = '6238 (Popcorn Penguins)';
const PAIRING = '/api/printer/pairing';

// (the built pairing of one printer, against a front server of stage 1, whose pairing routes it
// calls; a front server of now has retired them and the Printers section pairs)
async function setUp({ printer = file('printer-no-printer.json') } = {}) {
  const clock = new FakeClock();
  const server = new FakeFrontServer({ printersBefore: true });
  server.setPrinter(printer);
  const store = createStore();
  store.set({ group: GROUP, groups: file('me.json').groups });
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const notices = [];
  const panel = { notify: (n) => notices.push(n), dropNotice: () => {} };
  const status = createPrinterStatus({ api, clock, store });
  const pairing = createPairing({ api, clock, store, panel, printerStatus: status });
  status.start();
  await clock.advance(0);
  return { clock, server, store, api, notices, status, pairing };
}

const asks = (server) => server.made('GET', '/api/printer').length;
const sentence = (report) => `${report.message} ${report.remedy}`;

test('the sentences of pairing are the guide\'s', () => {
  assert.equal(T.PAIRING_CODE, 'Pairing code');
  assert.equal(T.PAIR, 'Pair');
  assert.equal(T.PAIRED('Shop H2S', GROUP_NAME), 'Paired with Shop H2S. Everyone in 6238 (Popcorn Penguins) can now send to it.');
  assert.equal(T.UNPAIR_LINK, 'Unpair this printer');
  assert.equal(T.UNPAIR_QUESTION('Shop H2S', GROUP_NAME), 'Unpair Shop H2S? Nobody in 6238 (Popcorn Penguins) can send to it until it is paired again.');
  assert.deepEqual([T.UNPAIR, T.KEEP], ['Unpair', 'Keep']);
  assert.equal(T.UNPAIR_WHILE_PRINTING('Shop H2S'), 'Shop H2S is printing; unpair it when the print has ended.');
  for (const s of [T.PAIRED('Shop H2S', GROUP_NAME), T.UNPAIR_QUESTION('Shop H2S', GROUP_NAME)]) assert.doesNotMatch(s, /student|mentor|team/i);
});

test('Pair sends the code as typed, in small letters or with a space, and the answer 201 pairs: the printer on the icon at once, a notification, the status asked', async () => {
  for (const typed of ['b6mq dn77', 'B6MQ-DN77', 'b6mqdn77']) {
    const { clock, server, store, notices, pairing } = await setUp();
    const before = asks(server);
    const outcome = await pairing.pair(typed);
    assert.deepEqual(outcome, { ok: true });
    const [request] = server.made('POST', PAIRING);
    assert.deepEqual(JSON.parse(request.body), { code: typed });
    assert.equal(request.headers['x-penguinslicer-wizard'], '1');
    assert.equal(request.headers['x-penguinslicer-group'], GROUP);
    assert.deepEqual(store.get().printerStatus.printer, file('printer-paired.json').printer);
    assert.deepEqual(notices, [{ kind: 'ok', what: T.PAIRED('Shop H2S', GROUP_NAME), key: 'paired' }]);
    await clock.advance(0);
    assert.equal(asks(server), before + 1, 'asked at once after the pairing');
    assert.equal(pairing.model().error, null);
  }
});

test('the code is sent trimmed, and Pair does nothing with a field that holds no letter or digit', async () => {
  const { server, pairing } = await setUp();
  assert.equal(pairing.canPair(''), false);
  assert.equal(pairing.canPair(' - '), false);
  assert.equal(pairing.canPair('b6'), true);
  assert.deepEqual(await pairing.pair('  '), { ok: false });
  assert.equal(server.made('POST', PAIRING).length, 0);
  await pairing.pair('  b6mq dn77 ');
  assert.deepEqual(JSON.parse(server.made('POST', PAIRING)[0].body), { code: 'b6mq dn77' });
});

test('a wrong code is printer delivery\'s sentence in red under the field, at once, and no status is asked for it', async () => {
  const { clock, server, pairing, notices } = await setUp();
  const before = asks(server);
  const outcome = await pairing.pair('ZZZZ-ZZZZ');
  assert.equal(outcome.ok, false);
  const m = pairing.model();
  assert.equal(m.error, sentence(file('printer-pairing-code-unknown.json')));
  assert.equal(m.error, 'No printer connector is showing that code right now. Check the code and try again in a moment.');
  assert.equal(m.off, false, 'the field stays on for the next try');
  assert.deepEqual(notices, []);
  await clock.advance(0);
  assert.equal(asks(server), before);
  // typing again takes the sentence away
  pairing.typed();
  assert.equal(pairing.model().error, null);
});

test('a lost answer followed by the wrong-code answer to the resend shows the success when the group now has a printer', async () => {
  const { clock, server, store, notices, pairing } = await setUp();
  // the first attempt reaches the relay, which pairs, and its answer is lost; the resend meets the
  // code already collected (the fake's connector took its token), so it is the wrong-code answer
  server.script('POST', PAIRING, steps.drop(), steps.report(file('printer-pairing-code-unknown.json'), { status: 404 }));
  server.setPrinter(file('printer-free.json'));
  const outcome = pairing.pair('b6mq dn77');
  await clock.advance(5000);
  assert.deepEqual(await outcome, { ok: true });
  assert.equal(server.made('POST', PAIRING).length, 2);
  assert.equal(pairing.model().error, null);
  assert.deepEqual(notices.map((n) => n.what), [T.PAIRED('Shop H2S', GROUP_NAME)]);
  assert.equal(store.get().printerStatus.printer.state, 'free');
});

test('a lost answer followed by the wrong-code answer shows the wrong code when the group still has no printer', async () => {
  const { clock, server, notices, pairing } = await setUp();
  server.script('POST', PAIRING, steps.drop(), steps.report(file('printer-pairing-code-unknown.json'), { status: 404 }));
  const outcome = pairing.pair('b6mq dn77');
  await clock.advance(5000);
  assert.equal((await outcome).ok, false);
  assert.equal(pairing.model().error, sentence(file('printer-pairing-code-unknown.json')));
  assert.deepEqual(notices, []);
});

test('a resend answered 201 by the relay\'s own rule for the same code is the success, once', async () => {
  const { clock, server, notices, pairing } = await setUp();
  server.script('POST', PAIRING, steps.drop());
  const outcome = pairing.pair('B6MQ-DN77');
  await clock.advance(5000);
  assert.deepEqual(await outcome, { ok: true });
  assert.equal(notices.length, 1);
});

test('the group already has a printer: the sentence in red under the field, and the status asked, which shows it', async () => {
  const { clock, server, store, pairing } = await setUp();
  server.refuse('pair', 'delivery.already_paired');
  server.setPrinter(file('printer-free.json'));
  const before = asks(server);
  await pairing.pair('b6mq dn77');
  assert.equal(pairing.model().error, 'This Onshape group already has a printer paired, Shop H2S. Unpair Shop H2S in the printer details first, then type the new code.');
  await clock.advance(0);
  assert.equal(asks(server), before + 1);
  assert.equal(store.get().printerStatus.printer.state, 'free');
});

test('too many wrong codes: the field and Pair off for the Retry-After seconds, with the sentence; then on again', async () => {
  const { clock, server, pairing } = await setUp();
  server.refuse('pair', 'delivery.rate_limited', { retryAfter: 41 });
  await pairing.pair('ZZZZ-ZZZZ');
  let m = pairing.model();
  assert.equal(m.off, true);
  assert.equal(m.error, 'Too many wrong codes. Wait a minute, then try again.');
  assert.deepEqual(await pairing.pair('b6mq dn77'), { ok: false }, 'Pair does nothing while off');
  assert.equal(server.made('POST', PAIRING).length, 1);
  pairing.typed();
  assert.equal(pairing.model().error, 'Too many wrong codes. Wait a minute, then try again.', 'typing does not take it away');
  let told = 0;
  pairing.subscribe(() => { told += 1; });
  await clock.advance(41_000 - 1);
  assert.equal(pairing.model().off, true);
  await clock.advance(1);
  m = pairing.model();
  assert.equal(m.off, false);
  assert.equal(m.error, null);
  assert.ok(told >= 1, 'the form is told the wait ended');
});

test('a rate limit without a readable Retry-After waits a minute', async () => {
  const { clock, server, pairing } = await setUp();
  server.script('POST', PAIRING, steps.report(file('printer-pairing-rate-limited.json'), { status: 429 }));
  await pairing.pair('ZZZZ-ZZZZ');
  await clock.advance(59_999);
  assert.equal(pairing.model().off, true);
  await clock.advance(1);
  assert.equal(pairing.model().off, false);
});

test('any other refusal of a pairing is shown under the field in its own sentences', async () => {
  const { server, pairing } = await setUp();
  const report = errorReport('front.bad_request');
  server.script('POST', PAIRING, steps.report(report));
  await pairing.pair('b6mq dn77');
  assert.equal(pairing.model().error, sentence(report));
});

test('while a pairing is under way the form is busy and a second press sends nothing', async () => {
  const { clock, server, pairing } = await setUp();
  server.script('POST', PAIRING, steps.hold());
  const first = pairing.pair('b6mq dn77');
  await clock.advance(0);
  assert.equal(pairing.model().busy, true);
  assert.equal(pairing.model().off, true);
  assert.deepEqual(await pairing.pair('b6mq dn77'), { ok: false });
  server.made('POST', PAIRING)[0].held.release();
  assert.deepEqual(await first, { ok: true });
  assert.equal(pairing.model().busy, false);
  assert.equal(server.made('POST', PAIRING).length, 1);
});

test('a 201 whose printer the page cannot read names the printer the status then shows, never "No printer"', async () => {
  const { server, notices, store, pairing } = await setUp();
  server.script('POST', PAIRING, steps.answer(201, { printer: { name: 7 } }));
  server.setPrinter(file('printer-paired.json'));
  assert.deepEqual(await pairing.pair('b6mq dn77'), { ok: true });
  assert.equal(notices.length, 1);
  assert.equal(notices[0].what, `Paired with Shop H2S. Everyone in ${GROUP_NAME} can now send to it.`);
  assert.equal(store.get().printerStatus.printer.name, 'Shop H2S');
  assert.equal(pairing.model().error, null);
});

test('a 201 whose printer the page cannot read, with no printer in the status after it, is the answer the page cannot read', async () => {
  const { server, notices, pairing } = await setUp();
  server.script('POST', PAIRING, steps.answer(201, { nothing: true }));
  assert.deepEqual(await pairing.pair('b6mq dn77'), { ok: false });
  assert.deepEqual(notices, []);
  assert.equal(pairing.model().error, 'Something went wrong inside PenguinSlicer. Tell PenguinSlicer developers what you were doing when it happened.');
});

test('a pairing whose success rests on the status, the group changed while the status was asked, takes nothing of it: no notification', async () => {
  const OTHER = '6202bb11c0ffee0098765432';
  const cases = [
    ['an unreadable 201', (server) => server.script('POST', PAIRING, steps.answer(201, { printer: { name: 7 } }))],
    ['a lost answer', (server) => server.script('POST', PAIRING, steps.drop(), steps.report(file('printer-pairing-code-unknown.json'), { status: 404 }))],
  ];
  for (const [name, script] of cases) {
    const { clock, server, store, notices, pairing } = await setUp();
    script(server);
    server.setPrinter(file('printer-paired.json'));
    server.script('GET', '/api/printer', steps.hold());
    const outcome = pairing.pair('b6mq dn77');
    await clock.advance(5000);
    // the change of group stops the status asked for the old group and asks the new group's,
    // whose answer is the paired printer of the fake
    store.set({ group: OTHER });
    await clock.advance(0);
    assert.deepEqual(await outcome, { ok: false }, name);
    assert.deepEqual(notices, [], `${name}: no notification about the other group's printer`);
    assert.equal(pairing.model().error, null, name);
  }
});

test('a group of no known name is named "your Onshape group" in the notification', async () => {
  const { store, notices, pairing } = await setUp();
  store.set({ groups: [] });
  await pairing.pair('b6mq dn77');
  assert.equal(notices[0].what, 'Paired with Shop H2S. Everyone in your Onshape group can now send to it.');
});

// ---- unpairing

test('Unpair sends DELETE with the mark; 200 leaves No printer on the icon at once, and the status is asked', async () => {
  const { clock, server, store, pairing } = await setUp({ printer: file('printer-free.json') });
  const before = asks(server);
  assert.deepEqual(await pairing.unpair(), { ok: true });
  const [request] = server.made('DELETE', PAIRING);
  assert.equal(request.headers['x-penguinslicer-wizard'], '1');
  assert.equal(request.headers['x-penguinslicer-group'], GROUP);
  assert.equal(store.get().printerStatus.printer.state, 'no_printer');
  await clock.advance(0);
  assert.equal(asks(server), before + 1);
});

test('Unpair is off, with its line, while a print PenguinSlicer follows is going on, and on otherwise', () => {
  const printing = file('printer-printing-yours.json').printer;
  assert.deepEqual(unpairModel(printing, null), { off: true, line: 'Shop H2S is printing; unpair it when the print has ended.', refused: null });
  const waiting = file('printer-waiting-for-person.json').printer;
  assert.equal(unpairModel(waiting, null).off, true);
  const quiet = file('printer-gone-quiet.json').printer;
  assert.equal(unpairModel(quiet, null).off, true, 'a followed print gone quiet is still followed');
  const atPrinter = file('printer-busy-at-the-printer.json').printer;
  assert.deepEqual(unpairModel(atPrinter, null), { off: false, line: null, refused: null }, 'a print started at the printer is not PenguinSlicer\'s');
  for (const name of ['printer-free.json', 'printer-failed.json', 'printer-offline-at-least.json', 'printer-paired.json', 'printer-not-followed.json']) {
    assert.deepEqual(unpairModel(file(name).printer, null), { off: false, line: null, refused: null }, name);
  }
});

test('an unpairing refused during a print shows its sentence under the link, which stays off, and the status is asked', async () => {
  const { clock, server, pairing } = await setUp({ printer: file('printer-free.json') });
  server.refuse('unpair', 'delivery.unpair_while_printing');
  server.setPrinter(file('printer-printing-yours.json'));
  const before = asks(server);
  assert.equal((await pairing.unpair()).ok, false);
  const refused = file('printer-unpair-while-printing.json');
  const m = unpairModel(file('printer-free.json').printer, pairing.model().unpairRefused);
  assert.deepEqual(m, { off: true, line: null, refused: sentence(refused) });
  await clock.advance(0);
  assert.equal(asks(server), before + 1);
  // the refusal stays until the details close
  pairing.detailsClosed();
  assert.equal(pairing.model().unpairRefused, null);
});

test('an unpairing refused by a rate limit, or by any other code, shows its sentence under the link', async () => {
  const { clock, server, pairing } = await setUp({ printer: file('printer-free.json') });
  server.refuse('unpair', 'delivery.rate_limited', { retryAfter: 20 });
  await pairing.unpair();
  assert.equal(pairing.model().unpairRefused.code, 'delivery.rate_limited');
  await clock.advance(20_000);
  pairing.detailsClosed();
  server.script('DELETE', PAIRING, steps.report(errorReport('delivery.something_new'), { status: 409 }));
  await pairing.unpair();
  assert.equal(pairing.model().unpairRefused.code, 'delivery.something_new');
});

test('an unpairing refused by a rate limit keeps the link off for the Retry-After seconds, the details closed or the group changed, then lets it go', async () => {
  const { clock, server, store, pairing } = await setUp({ printer: file('printer-free.json') });
  server.refuse('unpair', 'delivery.rate_limited', { retryAfter: 20 });
  await pairing.unpair();
  pairing.detailsClosed();
  store.set({ group: '6202bb11c0ffee0098765432' });
  assert.equal(pairing.model().unpairRefused.code, 'delivery.rate_limited', 'the wait outlives the details and the group');
  assert.equal(unpairModel(file('printer-free.json').printer, pairing.model().unpairRefused).off, true);
  assert.deepEqual(await pairing.unpair(), { ok: false }, 'Unpair does nothing during the wait');
  assert.equal(server.made('DELETE', PAIRING).length, 1);
  await clock.advance(20_000 - 1);
  assert.ok(pairing.model().unpairRefused);
  await clock.advance(1);
  assert.equal(pairing.model().unpairRefused, null);
  assert.deepEqual(await pairing.unpair(), { ok: true });
});

test('while an unpairing is under way a second press sends nothing', async () => {
  const { clock, server, pairing } = await setUp({ printer: file('printer-free.json') });
  server.script('DELETE', PAIRING, steps.hold());
  const first = pairing.unpair();
  await clock.advance(0);
  assert.equal(pairing.model().unpairBusy, true);
  assert.deepEqual(await pairing.unpair(), { ok: false });
  server.made('DELETE', PAIRING)[0].held.release();
  assert.deepEqual(await first, { ok: true });
  assert.equal(server.made('DELETE', PAIRING).length, 1);
});

test('a change of the current group forgets the form\'s sentence and the unpairing\'s refusal', async () => {
  const { store, server, pairing } = await setUp();
  await pairing.pair('ZZZZ-ZZZZ');
  server.refuse('unpair', 'delivery.unpair_while_printing');
  await pairing.unpair();
  store.set({ group: '6202bb11c0ffee0098765432' });
  assert.equal(pairing.model().error, null);
  assert.equal(pairing.model().unpairRefused, null);
});

test('a pairing or an unpairing answered after a change of the current group takes nothing of the answer: no notification, nothing shown, the new group\'s status asked', async () => {
  const OTHER = '6202bb11c0ffee0098765432';
  for (const [method, act, printer] of [['POST', (p) => p.pair('b6mq dn77'), file('printer-no-printer.json')], ['DELETE', (p) => p.unpair(), file('printer-free.json')]]) {
    const { clock, server, store, notices, status, pairing } = await setUp({ printer });
    server.script(method, PAIRING, steps.hold());
    const outcome = act(pairing);
    await clock.advance(0);
    store.set({ group: OTHER });
    const shown = [];
    const realShow = status.show;
    status.show = (p) => { shown.push(p); return realShow(p); };
    const before = asks(server);
    server.made(method, PAIRING)[0].held.release();
    assert.deepEqual(await outcome, { ok: false }, method);
    assert.deepEqual(notices, [], method);
    assert.deepEqual(shown, [], `${method}: the other group's printer is never put on the icon`);
    await clock.advance(0);
    assert.ok(asks(server) > before, `${method}: the current group's status is asked`);
    assert.equal(pairing.model().error, null);
    assert.equal(pairing.model().unpairRefused, null);
  }
  // a rate limit answered after the change is the user's, and its wait is kept
  const { clock, server, store, pairing } = await setUp();
  server.script('POST', PAIRING, steps.hold());
  const outcome = pairing.pair('ZZZZ-ZZZZ');
  await clock.advance(0);
  store.set({ group: OTHER });
  server.refuse('pair', 'delivery.rate_limited', { retryAfter: 30 });
  server.made('POST', PAIRING)[0].held.release();
  assert.deepEqual(await outcome, { ok: false });
  assert.equal(pairing.model().off, true, 'the wait is kept');
  // the sentence names the wait its Retry-After gives, as the relay writes it
  assert.equal(pairing.model().error, 'Too many wrong codes. Wait 30 seconds, then try again.');
  await clock.advance(30_000);
  assert.equal(pairing.model().off, false);
});

test('an unpairing\'s rate limit answered after a change of the current group keeps its wait: Unpair sends nothing until the Retry-After ends', async () => {
  const OTHER = '6202bb11c0ffee0098765432';
  const { clock, server, store, pairing } = await setUp({ printer: file('printer-free.json') });
  server.script('DELETE', PAIRING, steps.hold());
  const outcome = pairing.unpair();
  await clock.advance(0);
  store.set({ group: OTHER });
  server.refuse('unpair', 'delivery.rate_limited', { retryAfter: 30 });
  server.made('DELETE', PAIRING)[0].held.release();
  assert.deepEqual(await outcome, { ok: false });
  assert.equal(pairing.model().unpairRefused?.code, 'delivery.rate_limited', 'the wait is kept');
  assert.equal(unpairModel(file('printer-free.json').printer, pairing.model().unpairRefused).off, true);
  assert.deepEqual(await pairing.unpair(), { ok: false }, 'Unpair does nothing during the wait');
  assert.equal(server.made('DELETE', PAIRING).length, 1);
  await clock.advance(30_000 - 1);
  assert.ok(pairing.model().unpairRefused);
  await clock.advance(1);
  assert.equal(pairing.model().unpairRefused, null);
});

test('a change of the current group keeps a rate limit\'s wait and its sentence: the wait is the user\'s', async () => {
  const { clock, store, server, pairing } = await setUp();
  server.refuse('pair', 'delivery.rate_limited', { retryAfter: 41 });
  await pairing.pair('ZZZZ-ZZZZ');
  const waitSentence = 'Too many wrong codes. Wait a minute, then try again.';
  assert.equal(pairing.model().error, waitSentence);
  store.set({ group: '6202bb11c0ffee0098765432' });
  assert.equal(pairing.model().off, true, 'the wait stays');
  assert.equal(pairing.model().error, waitSentence, 'its sentence stays');
  await clock.advance(41_000);
  assert.equal(pairing.model().off, false);
  assert.equal(pairing.model().error, null);
});

// ---- asking every second after a pairing (contracts/wizard-front-server.md, "Asking every second
// after a pairing"; T4.8)

const SECOND = PAIRED_POLL_S * 1000;
const REGULAR = PRINTER_POLL_S * 1000;
const OTHER_GROUP = '6202bb11c0ffee0098765432';

// The status is asked every PRINTER_POLL_S from the moment `from` (an answer just shown): none
// within it, one at its end.
async function asksAtTheRegularPace(clock, server) {
  const n = asks(server);
  await clock.advance(SECOND);
  assert.equal(asks(server), n, 'not asked a second later');
  await clock.advance(REGULAR - SECOND - 1);
  assert.equal(asks(server), n);
  await clock.advance(1);
  assert.equal(asks(server), n + 1, 'asked after PRINTER_POLL_S');
}

test('after a right code the page asks every second until the state is no longer not_heard_from, then every ten', async () => {
  assert.equal(PAIRED_POLL_S, 1);
  assert.equal(PAIRED_POLL_FOR_S, 30);
  const { clock, server, store, pairing } = await setUp();
  assert.deepEqual(await pairing.pair('b6mq dn77'), { ok: true });
  await clock.advance(0);
  const n = asks(server);
  for (let i = 1; i <= 3; i += 1) {
    await clock.advance(SECOND);
    assert.equal(asks(server), n + i, `second ${i}`);
    assert.equal(store.get().printerStatus.printer.state, 'not_heard_from');
  }
  server.setPrinter(file('printer-free.json'));
  await clock.advance(SECOND);
  assert.equal(store.get().printerStatus.printer.state, 'free');
  await asksAtTheRegularPace(clock, server);
});

test('it stops after thirty seconds with the grey dot still showing', async () => {
  const { clock, server, store, pairing } = await setUp();
  await pairing.pair('b6mq dn77');
  await clock.advance(0);
  const n = asks(server);
  await clock.advance(PAIRED_POLL_FOR_S * 1000);
  assert.equal(asks(server), n + PAIRED_POLL_FOR_S, 'one a second for thirty seconds');
  assert.equal(store.get().printerStatus.printer.state, 'not_heard_from', 'the grey dot and "…"');
  await asksAtTheRegularPace(clock, server);
  await asksAtTheRegularPace(clock, server);
});

test('a change of group ends it', async () => {
  const { clock, server, store, pairing } = await setUp();
  await pairing.pair('b6mq dn77');
  await clock.advance(SECOND);
  const n = asks(server);
  store.set({ group: OTHER_GROUP });
  await clock.advance(0);
  assert.equal(asks(server), n + 1, 'the new group asked at once');
  await asksAtTheRegularPace(clock, server);
  // back to the group that paired: its printer is still not heard from, and asked every ten
  store.set({ group: GROUP });
  await clock.advance(0);
  assert.equal(store.get().printerStatus.printer.state, 'not_heard_from');
  await asksAtTheRegularPace(clock, server);
});

test('the lost-answer recovery starts it too', async () => {
  const cases = [
    ['the wrong-code answer to the resend', (server) => server.script('POST', PAIRING, steps.drop(), steps.report(file('printer-pairing-code-unknown.json'), { status: 404 }))],
    ['a 201 whose printer the page cannot read', (server) => server.script('POST', PAIRING, steps.answer(201, { printer: { state: 'asleep' } }))],
  ];
  for (const [name, plan] of cases) {
    const { clock, server, store, notices, pairing } = await setUp();
    plan(server);
    server.setPrinter(file('printer-paired.json'));
    const outcome = pairing.pair('b6mq dn77');
    await clock.advance(5000);
    assert.deepEqual(await outcome, { ok: true }, name);
    assert.equal(notices.length, 1, name);
    const n = asks(server);
    await clock.advance(SECOND);
    assert.equal(asks(server), n + 1, `${name}: asked a second later`);
    await clock.advance(SECOND);
    assert.equal(asks(server), n + 2, name);
    server.setPrinter(file('printer-free.json'));
    await clock.advance(SECOND);
    assert.equal(store.get().printerStatus.printer.state, 'free', name);
    await asksAtTheRegularPace(clock, server);
  }
});

test('an unpairing and a refused code never start it', async () => {
  // an unpairing, after which the status still reads not_heard_from (another tab paired again)
  {
    const { clock, server, pairing } = await setUp({ printer: file('printer-paired.json') });
    assert.deepEqual(await pairing.unpair(), { ok: true });
    server.setPrinter(file('printer-paired.json'));
    await clock.advance(0);
    await asksAtTheRegularPace(clock, server);
  }
  // a wrong code and a rate limit, while the status reads not_heard_from
  for (const refuse of [null, (server) => server.refuse('pair', 'delivery.rate_limited', { retryAfter: 41 })]) {
    const { clock, server, pairing } = await setUp({ printer: file('printer-paired.json') });
    if (refuse) refuse(server);
    assert.deepEqual(await pairing.pair('ZZZZ-ZZZZ'), { ok: false });
    assert.notEqual(pairing.model().error, null);
    await clock.advance(0);
    await asksAtTheRegularPace(clock, server);
  }
  // the group already has a printer
  {
    const { clock, server, pairing } = await setUp({ printer: file('printer-paired.json') });
    server.refuse('pair', 'delivery.already_paired');
    assert.deepEqual(await pairing.pair('b6mq dn77'), { ok: false });
    await clock.advance(0);
    await asksAtTheRegularPace(clock, server);
  }
});

test('a 429 while asking quickly is waited out with nothing shown', async () => {
  const { clock, server, store, notices, pairing } = await setUp();
  await pairing.pair('b6mq dn77');
  await clock.advance(SECOND);
  const n = asks(server);
  const shown = store.get().printerStatus;
  server.refuse('status', 'delivery.rate_limited', { retryAfter: 5 });
  await clock.advance(SECOND);
  assert.equal(asks(server), n + 1, 'asked, and refused');
  await clock.advance(5000 - 1);
  assert.equal(asks(server), n + 1, 'its Retry-After waited out');
  assert.equal(store.get().printerStatus, shown, 'nothing shown');
  assert.equal(pairing.model().error, null);
  assert.equal(notices.length, 1, 'only the pairing\'s notification');
  await clock.advance(1);
  assert.equal(asks(server), n + 2, 'asked again after it');
  assert.equal(store.get().printerStatus.printer.state, 'not_heard_from');
  await clock.advance(SECOND);
  assert.equal(asks(server), n + 3, 'and every second still');
});
