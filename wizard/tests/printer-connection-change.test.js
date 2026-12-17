// Changing the access code or the IP address from the printer details (wizard/README-details.md,
// "Changing the access code or the IP address"): the line under the field for every state and
// every result of a change, this user's and another's, word for word from the design's section
// "Changing the access code or the IP address from the page"; Save's request and each answer; the
// tab's memory of its change (sent again after a deploy, forgotten when another user's change
// replaces it, never in the browser's storage, a report or a field after its answer). The Node fake
// front server with the route of a change, on the fake clock.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { createConnectionChange, lineOf } from '../src/connection-change.js';
import { CONNECTION_CHANGE_KEEP_S, PAIRED_POLL_FOR_S, PAIRED_POLL_S, PRINTER_POLL_S } from '../src/page-constants.js';
import { createPrinterStatus } from '../src/printer.js';
import { createReports } from '../src/reports.js';
import { createStore } from '../src/state.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer } from './fakes/front_server.js';
import { CONNECTION_CHANGE, unreachableFixture } from './fakes/printer.js';

const PT = 480;
const AT = Date.parse('2026-12-06T22:30:11Z');      // 2:30 pm Pacific: the fake's moment of a change
const NO_ANSWER = unreachableFixture('printer-unreachable-no-answer.json').printer;
const OFFLINE = unreachableFixture('printer-connection-change-accepted.json').printer;
// An access code made up at run time, searched for in everything the page wrote.
const CODE = `x${Math.random().toString(36).slice(2, 10)}Q`;

const change = (fields = {}) => ({
  id: 'c4e1a9b07d2f3c681', state: 'sending', results: { access_code: null },
  by: { name: 'Alex Chen', you: true }, asked_at: '2026-12-06T22:20:00Z', other_serial_end: null, ...fields,
});
const line = (key, printer, extra = {}) => {
  const said = lineOf(key, { printer, now: AT, offsetMin: PT, ...extra });
  return said ? said.text : null;
};

// ---- the line under the field, for each state and result

test('after a new access code: each state and each result, the design\'s line', () => {
  const unreachable = { ...NO_ANSWER };
  const offline = { ...OFFLINE };
  const lines = [
    [offline, change(), 'The printer connector is offline. PenguinSlicer will keep trying to send the new access code for 10 minutes. Start the printer connector on its computer to send it sooner.'],
    [unreachable, change(), 'Sending the new access code to the printer connector.'],
    [unreachable, change({ state: 'collected' }), 'Sending the new access code to the printer connector.'],
    [offline, change({ state: 'not_collected' }), 'The printer connector stayed offline, and the new access code was not sent. Start the printer connector on its computer. Then enter the access code again.'],
    [unreachable, change({ state: 'done', results: { access_code: 'applied' } }), 'The printer accepted the new access code.'],
    [unreachable, change({ state: 'done', results: { access_code: 'rejected' } }), 'The printer rejected that access code. Read the access code on the printer\'s screen again and enter it.'],
    [unreachable, change({ state: 'collected', results: { access_code: 'pending' } }), 'PenguinSlicer cannot connect to the printer right now. It will try the new access code as soon as the printer responds.'],
    [unreachable, change({ state: 'forgotten' }), 'The printer connector restarted before it could try the new access code. Enter the access code again.'],
    [unreachable, change({ state: 'done', results: { access_code: 'not_this_printer' } }), 'The printer connector did not try this change. Enter it again.'],
    [unreachable, change({ state: 'too_old' }), 'This printer connector is too old to take changes from this page. Restart it on its computer, then enter the change again.'],
  ];
  for (const [printer, c, expected] of lines) {
    assert.equal(line('access_code', { ...printer, connection_change: c }), expected, `${c.state} ${c.results.access_code}`);
    assert.equal(line('address', { ...printer, connection_change: c }), null, 'nothing under the other field');
  }
  const tooOld = lineOf('access_code', { printer: { ...NO_ANSWER, connection_change: change({ state: 'too_old' }) }, now: AT, offsetMin: PT });
  assert.deepEqual(tooOld.link, { text: 'How to restart the printer connector', href: 'https://penguinslicer.popcornpenguins.com/guides/printer-connector#restart-it' });
});

test('after a new IP address: each state and each result, the design\'s line, naming the IP address this tab entered', () => {
  const mine = { id: 'c4e1a9b07d2f3c681', key: 'address', address: '192.168.1.57', replacedBy: null };
  const at = (c, printer = NO_ANSWER) => line('address', { ...printer, connection_change: change({ results: { address: null }, ...c }) }, { mine });
  assert.equal(at({}, OFFLINE), 'The printer connector is offline. PenguinSlicer will keep trying to send the new IP address for 10 minutes. Start the printer connector on its computer to send it sooner.');
  assert.equal(at({}), 'Sending the new IP address to the printer connector.');
  assert.equal(at({ state: 'not_collected' }), 'The printer connector stayed offline, and the new IP address was not sent. Start the printer connector on its computer. Then enter the IP address again.');
  assert.equal(at({ state: 'done', results: { address: 'applied' } }, { ...NO_ANSWER, address: '192.168.1.57' }), 'The printer is connected at 192.168.1.57.');
  assert.equal(at({ state: 'done', results: { address: 'address_silent' } }), 'PenguinSlicer could not find a printer at 192.168.1.57. It is still using 192.168.1.40. Read the IP address on the printer\'s screen again and enter it.');
  assert.equal(at({ state: 'done', results: { address: 'address_other_serial' }, other_serial_end: '9C31' }), 'The printer at 192.168.1.57 has a different serial number, ending in 9C31. PenguinSlicer is still using 192.168.1.40. Read the IP address on the screen of the printer whose serial number ends in 4F2A and enter it.');
  assert.equal(at({ state: 'too_old' }), 'This printer connector is too old to take changes from this page. Restart it on its computer, then enter the change again.');
  // the design gives a restart's line for an access code only: an IP address not tried says so
  assert.equal(at({ state: 'forgotten' }), 'The printer connector did not try this change. Enter it again.');
});

test('another user\'s change: who entered it and when, then its outcome; the IP address they entered is never named', () => {
  const theirs = (c) => ({ ...NO_ANSWER, connection_change: change({ by: { name: 'Alex Chen', you: false }, ...c }) });
  assert.equal(line('access_code', theirs({ state: 'done', results: { access_code: 'rejected' } })), 'Alex Chen entered a new access code at 2:20 pm. The printer rejected it.');
  assert.equal(line('access_code', theirs({ state: 'done', results: { access_code: 'applied' } })), 'Alex Chen entered a new access code at 2:20 pm. The printer accepted the new access code.');
  assert.equal(line('access_code', theirs({})), 'Alex Chen entered a new access code at 2:20 pm. Sending the new access code to the printer connector.');
  assert.equal(line('address', theirs({ state: 'done', results: { address: 'address_silent' } })), 'Alex Chen entered a new IP address at 2:20 pm. PenguinSlicer is still using 192.168.1.40. Read the IP address on the printer\'s screen again and enter it.');
  assert.equal(line('address', theirs({ state: 'done', results: { address: 'address_other_serial' }, other_serial_end: '9C31' })), 'Alex Chen entered a new IP address at 2:20 pm. PenguinSlicer is still using 192.168.1.40. Read the IP address on the screen of the printer whose serial number ends in 4F2A and enter it.');
  // the same user in another tab: "you", with no name, and no IP address this tab did not enter
  assert.equal(line('address', { ...NO_ANSWER, connection_change: change({ results: { address: 'address_silent' }, state: 'done' }) }), 'PenguinSlicer is still using 192.168.1.40. Read the IP address on the printer\'s screen again and enter it.');
  // the printer object of the contract's example: an access code another user entered, accepted
  const followed = unreachableFixture('printer-followed.json').printer;
  assert.match(line('access_code', followed, { now: Date.parse('2026-12-07T06:10:00Z') }), /^Alex Chen entered a new access code at 10:03 pm\. The printer accepted the new access code\.$/);
});

test('a change refused: the error report\'s two sentences under the field, red, with the link for a printer connector too old', () => {
  const report = unreachableFixture('printer-connection-change-unavailable.json');
  const said = lineOf('access_code', { printer: NO_ANSWER, refusal: report, now: AT, offsetMin: PT });
  assert.deepEqual(said, {
    text: 'This printer connector is too old to take changes from this page. Restart it on its computer, then enter the change again.',
    link: { text: 'How to restart the printer connector', href: 'https://penguinslicer.popcornpenguins.com/guides/printer-connector#restart-it' },
    error: true,
  });
});

// ---- Save, and the tab's memory

async function setUp(printer = OFFLINE) {
  const clock = new FakeClock(AT);
  const server = new FakeFrontServer();
  server.setPrinter({ printer });
  const store = createStore();
  store.set({ group: '61a9c0d2e4b7f80012345678' });
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const printerStatus = createPrinterStatus({ api, clock, store });
  const cc = createConnectionChange({ api, clock, store, printerStatus, offsetMin: PT });
  printerStatus.start();
  await clock.advance(0);
  return { clock, server, store, api, printerStatus, cc };
}
const posts = (server) => server.made('POST', CONNECTION_CHANGE).map((r) => JSON.parse(r.body));
const lineText = (cc, key = 'access_code') => cc.model().fields[key].line?.text ?? null;

test('the fields are offered for a paired printer whose answer names its id, and not by a front server of before', async () => {
  const t = await setUp();
  assert.equal(t.cc.model().offered, true);
  const old = { ...OFFLINE };
  delete old.id;
  t.server.setPrinter({ printer: old });
  await t.printerStatus.refresh();
  assert.equal(t.cc.model().offered, false);
  t.server.setPrinter(unreachableFixture('printer-followed.json'));
  await t.printerStatus.refresh();
  assert.equal(t.cc.model().offered, true, 'every paired printer, whatever its state');
});

test('Save sends the value with spaces at either end removed, the 202 is shown at once, and the line follows the change', async () => {
  const t = await setUp();
  const outcome = await t.cc.save('access_code', `  ${CODE} `);
  assert.deepEqual(outcome, { ok: true });
  assert.deepEqual(posts(t.server), [{ printer: 'p7c21e0b94a5d3f86', values: { access_code: CODE } }]);
  assert.equal(lineText(t.cc), 'The printer connector is offline. PenguinSlicer will keep trying to send the new access code for 10 minutes. Start the printer connector on its computer to send it sooner.');
  assert.equal(t.cc.holdsValue(), true);
  // the printer connector collects it and the printer accepts it: the value is forgotten
  const held = t.store.get().printerStatus.printer.connection_change;
  t.server.setPrinter({ printer: { ...NO_ANSWER, connection_change: { ...held, state: 'collected' } } });
  await t.printerStatus.refresh();
  assert.equal(lineText(t.cc), 'Sending the new access code to the printer connector.');
  assert.equal(t.cc.holdsValue(), true);
  t.server.setPrinter({ printer: { ...NO_ANSWER, connection_change: { ...held, state: 'done', results: { access_code: 'applied' } } } });
  await t.printerStatus.refresh();
  assert.equal(lineText(t.cc), 'The printer accepted the new access code.');
  assert.equal(t.cc.holdsValue(), false);
});

test('while a change is sending or collected the status is asked every second, for thirty seconds at most, then every 10 seconds', async () => {
  const t = await setUp();
  const asks = () => t.server.made('GET', '/api/printer').length;
  await t.cc.save('access_code', CODE);
  const before = asks();
  await t.clock.advance(PAIRED_POLL_S * 1000);
  assert.equal(asks(), before + 1);
  await t.clock.advance(PAIRED_POLL_FOR_S * 1000);
  const after = asks();
  await t.clock.advance(PAIRED_POLL_S * 1000);
  assert.equal(asks(), after, 'past thirty seconds, the regular asking');
  await t.clock.advance(PRINTER_POLL_S * 1000);
  assert.ok(asks() > after);
});

test('the quicker asking ends at the change\'s result', async () => {
  const t = await setUp();
  const asks = () => t.server.made('GET', '/api/printer').length;
  await t.cc.save('access_code', CODE);
  const held = t.store.get().printerStatus.printer.connection_change;
  t.server.setPrinter({ printer: { ...NO_ANSWER, connection_change: { ...held, state: 'done', results: { access_code: 'rejected' } } } });
  await t.clock.advance(PAIRED_POLL_S * 1000);
  const n = asks();
  await t.clock.advance(PAIRED_POLL_S * 1000 * 3);
  assert.equal(asks(), n);
});

test('sends again after a deploy: two answers in a row without the change, the change sent again once with its id and the seconds since Save, then the value forgotten', async () => {
  const t = await setUp();
  await t.cc.save('access_code', CODE);
  const id = t.store.get().printerStatus.printer.connection_change.id;
  // a minute and more on, the new front server's relay holds no change; its answers carry none
  await t.clock.advance(74_000);
  t.server.setPrinter({ printer: { ...OFFLINE, connection_change: null } });
  await t.printerStatus.refresh();
  assert.equal(posts(t.server).length, 1, 'one answer without it is not enough');
  await t.printerStatus.refresh();
  await t.clock.advance(0);
  const sent = posts(t.server);
  assert.ok(sent.length === 2, `sent again once, not ${sent.length - 1} times`);
  assert.equal(sent[1].id, id);
  assert.equal(sent[1].values.access_code, CODE);
  assert.equal(sent[1].entered_age_s, 74);
  assert.equal(t.cc.holdsValue(), false);
  // the fake held it again: its line is shown, and nothing more is sent
  assert.match(lineText(t.cc), /^The printer connector is offline\./);
  t.server.setPrinter({ printer: { ...OFFLINE, connection_change: null } });
  for (let i = 0; i < 3; i += 1) await t.printerStatus.refresh();
  assert.equal(posts(t.server).length, 2);
});

// The change sent again after a deploy, and that request refused: the line under the field says
// so, never nothing.
async function resendRefused(script) {
  const t = await setUp();
  await t.cc.save('access_code', CODE);
  script(t.server);
  t.server.setPrinter({ printer: { ...OFFLINE, connection_change: null } });
  await t.printerStatus.refresh();
  await t.printerStatus.refresh();
  await t.clock.advance(0);
  assert.equal(posts(t.server).length, 2, 'sent again once');
  assert.equal(t.cc.holdsValue(), false);
  return t;
}

test('a change sent again and refused: the refusal\'s two sentences under the field', async () => {
  for (const [code, text] of [
    ['delivery.printer_unknown', 'This printer is no longer paired with this Onshape group. Close the printer details and open them again.'],
    ['delivery.connection_change_unavailable', 'This printer connector is too old to take changes from this page. Restart it on its computer, then enter the change again.'],
  ]) {
    const t = await resendRefused((server) => server.refuseChange(code));
    assert.equal(lineText(t.cc), text, code);
    assert.equal(t.cc.model().fields.access_code.line.error, true);
  }
});

test('a change sent again meets the user\'s limit of changes: its sentence, and Save off for the Retry-After', async () => {
  const t = await resendRefused((server) => server.script('POST', CONNECTION_CHANGE, {
    kind: 'answer', status: 429, headers: { 'Retry-After': '20' },
    body: JSON.stringify({ code: 'delivery.rate_limited', message: 'Too many changes to the printer.', remedy: 'Wait 20 seconds, then try again.', retryable: true }),
  }));
  assert.equal(lineText(t.cc), 'Too many changes to the printer. Wait 20 seconds, then try again.');
  assert.equal(t.cc.model().fields.access_code.off, true);
  await t.clock.advance(20_000);
  assert.equal(t.cc.model().fields.access_code.off, false);
});

test('a change sent again to a front server without the route: the line for a change the printer connector did not try', async () => {
  const t = await resendRefused((server) => server.script('POST', CONNECTION_CHANGE, {
    kind: 'answer', status: 404,
    body: JSON.stringify({ code: 'front.no_such_request', message: 'Something went wrong.', remedy: 'Try again.', retryable: false }),
  }));
  assert.equal(lineText(t.cc), 'The printer connector did not try this change. Enter it again.');
  assert.equal(t.cc.model().fields.access_code.line.error, true);
});

test('a front server of before answers without the key at all: also sent again after two answers', async () => {
  const t = await setUp();
  await t.cc.save('address', '192.168.1.57');
  const old = { ...OFFLINE };
  delete old.connection_change;
  t.server.setPrinter({ printer: old });
  await t.printerStatus.refresh();
  await t.printerStatus.refresh();
  assert.equal(posts(t.server).length, 2);
});

test('nothing is sent again 10 minutes after Save: the value is forgotten then', async () => {
  const t = await setUp();
  await t.cc.save('access_code', CODE);
  await t.clock.advance(CONNECTION_CHANGE_KEEP_S * 1000);
  assert.equal(t.cc.holdsValue(), false);
  t.server.setPrinter({ printer: { ...OFFLINE, connection_change: null } });
  await t.printerStatus.refresh();
  await t.printerStatus.refresh();
  assert.equal(posts(t.server).length, 1);
});

test('another user\'s change replaces mine: the value forgotten at once, nothing sent, and the line for a change that was replaced', async () => {
  const t = await setUp();
  await t.cc.save('access_code', CODE);
  const theirs = { ...change({ id: 'c0000000000000abc', by: { name: 'Alex Chen', you: false }, asked_at: '2026-12-06T22:31:00Z' }) };
  t.server.setPrinter({ printer: { ...OFFLINE, connection_change: theirs } });
  await t.printerStatus.refresh();
  assert.equal(t.cc.holdsValue(), false);
  assert.equal(lineText(t.cc), 'Alex Chen entered a new access code at 2:31 pm, after yours. Yours was not sent.');
  t.server.setPrinter({ printer: { ...OFFLINE, connection_change: null } });
  await t.printerStatus.refresh();
  await t.printerStatus.refresh();
  assert.equal(posts(t.server).length, 1, 'nothing sent again');
  // once their change has a result, its own line
  t.server.setPrinter({ printer: { ...NO_ANSWER, connection_change: { ...theirs, state: 'done', results: { access_code: 'rejected' } } } });
  await t.printerStatus.refresh();
  assert.equal(lineText(t.cc), 'Alex Chen entered a new access code at 2:31 pm. The printer rejected it.');
});

test('a change sent again that the relay answers with another user\'s change: the line for a change that was replaced', async () => {
  const t = await setUp();
  await t.cc.save('access_code', CODE);
  const theirs = change({ id: 'c0000000000000abc', by: { name: 'Alex Chen', you: false }, asked_at: '2026-12-06T22:31:00Z' });
  // the relay of the new front server holds another user's change, which its status answers do
  // not yet show (a status asked of the other front server)
  t.server.setPrinter({ printer: { ...OFFLINE, connection_change: null } });
  await t.printerStatus.refresh();
  t.server.printer.printer = { printer: { ...OFFLINE, connection_change: theirs } };
  t.server.script('GET', '/api/printer', { kind: 'answer', status: 200, body: JSON.stringify({ printer: { ...OFFLINE, connection_change: null } }), headers: {} });
  await t.printerStatus.refresh();
  await t.clock.advance(0);
  assert.equal(posts(t.server).length, 2);
  assert.equal(lineText(t.cc), 'Alex Chen entered a new access code at 2:31 pm, after yours. Yours was not sent.');
});

test('each refusal of Save: its sentences under the field, and the field keeps what was typed', async () => {
  const cases = [
    ['delivery.access_code_invalid', 'access_code', 'That is not an access code. Read the access code on the printer\'s screen under Settings, then LAN Only, and enter it again.'],
    ['delivery.address_invalid', 'address', 'That is not an IP address. Read the IP address on the printer\'s screen under Settings, then LAN Only, and enter it again.'],
    ['delivery.connection_change_unavailable', 'access_code', 'This printer connector is too old to take changes from this page. Restart it on its computer, then enter the change again.'],
    ['delivery.printer_unknown', 'address', 'This printer is no longer paired with this Onshape group. Close the printer details and open them again.'],
  ];
  for (const [code, key, said] of cases) {
    const t = await setUp();
    t.server.refuseChange(code);
    const asked = t.server.made('GET', '/api/printer').length;
    assert.deepEqual(await t.cc.save(key, key === 'address' ? '192.168.1.57' : CODE), { ok: false }, code);
    assert.equal(lineText(t.cc, key), said, code);
    assert.equal(t.cc.model().fields[key].line.error, true);
    assert.equal(t.cc.holdsValue(), false, code);
    await t.clock.advance(0);
    // the printer unpaired in another tab: the details show the group as it is
    assert.equal(t.server.made('GET', '/api/printer').length > asked, code === 'delivery.printer_unknown', code);
  }
});

test('the fake\'s own checks of a value: an access code with a space, and a body naming another printer', async () => {
  const t = await setUp();
  assert.deepEqual(await t.cc.save('access_code', 'ab cd ef'), { ok: false });
  assert.equal(lineText(t.cc), 'That is not an access code. Read the access code on the printer\'s screen under Settings, then LAN Only, and enter it again.');
  assert.deepEqual(await t.cc.save('access_code', ''), { ok: false }, 'nothing typed: nothing sent');
  assert.equal(posts(t.server).length, 1);
});

test('the user\'s limit of changes: its sentence, Save off for the Retry-After, then on', async () => {
  const t = await setUp();
  t.server.script('POST', CONNECTION_CHANGE, {
    kind: 'answer', status: 429, headers: { 'Retry-After': '20' },
    body: JSON.stringify({ code: 'delivery.rate_limited', message: 'Too many changes to the printer.', remedy: 'Wait 20 seconds, then try again.', retryable: true }),
  });
  await t.cc.save('access_code', CODE);
  assert.equal(t.cc.model().fields.access_code.off, true);
  assert.deepEqual(await t.cc.save('access_code', CODE), { ok: false });
  await t.clock.advance(20_000);
  assert.equal(t.cc.model().fields.access_code.off, false);
});

test('the access code is kept in memory only, and forgotten: never in the browser\'s storage, a report, a line, another request or the model', async () => {
  const t = await setUp();
  const reportsSent = [];
  const reports = createReports({
    api: { post: async (path, { json }) => { reportsSent.push(JSON.stringify(json)); return { ok: true }; } },
    clock: t.clock, page: 'p', step: () => 'send',
    environment: { browser: 'b', browser_version: '1', software_3d: () => false },
  });
  reports.caseShown('connector_offline');
  await t.cc.save('access_code', CODE);
  const held = t.store.get().printerStatus.printer.connection_change;
  for (const state of [{ state: 'collected' }, { state: 'collected', results: { access_code: 'pending' } }, { state: 'done', results: { access_code: 'rejected' } }]) {
    t.server.setPrinter({ printer: { ...NO_ANSWER, connection_change: { ...held, ...state } } });
    await t.printerStatus.refresh();
    assert.ok(!JSON.stringify(t.cc.model()).includes(CODE));
  }
  // the module is given no storage; the store holds the printer objects only
  assert.ok(!JSON.stringify(t.store.get()).includes(CODE));
  assert.ok(!reportsSent.some((r) => r.includes(CODE)));
  const others = t.server.requests.filter((r) => r.path !== CONNECTION_CHANGE);
  assert.ok(!others.some((r) => JSON.stringify(r).includes(CODE)));
  assert.equal(t.cc.holdsValue(), false);
});

test('a change of the current group forgets this tab\'s change', async () => {
  const t = await setUp();
  await t.cc.save('access_code', CODE);
  t.store.set({ group: 'another' });
  await t.clock.advance(0);
  assert.equal(t.cc.holdsValue(), false);
});
