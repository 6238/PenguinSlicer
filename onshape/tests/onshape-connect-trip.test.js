// The trip by Connect (contracts/wizard-front-server.md, "Inside Onshape's panel";
// contracts/onshape-front-server.md, "The Connect page"): the small window opened before any
// request; a blocked window; the window's message, heard only from the front server's own address
// and the window opened; the window seen closed; the check at 180 seconds that declares no failure
// while the window is open; each step a line.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { CHECK_OPEN_S, WATCH_MS, createConnectTrip, signInAddress } from '../src/open/connect-trip.js';
import { FakeClock, recordingLines, settle } from './fakes.js';

const PAGE_ID = '0b8e4c1a-6d2f-4a3b-9c7e-1f2a3b4c5d6e';
const OWN = 'https://penguinslicer.popcornpenguins.com';
const FAILED = { code: 'front.sign_in_refused', message: 'refused', remedy: 'again', retryable: false, detail: 'd' };
const NOT_SIGNED_IN = { code: 'front.not_signed_in', message: 'not', remedy: 'connect', retryable: false, detail: 'd' };

function make({ blocked = false, answers = [], restricted = false } = {}) {
  const clock = new FakeClock();
  const lines = recordingLines();
  const events = [];
  const asked = [];
  const window = { closed: false };
  let handler = null;
  const order = [];
  const trip = createConnectTrip({
    open: (address) => { order.push(['open', address]); return blocked ? null : window; },
    listen: (h) => { handler = h; },
    clock,
    whoIsSignedIn: async () => { order.push(['ask']); asked.push(clock.now()); return answers.length ? answers.shift() : { outcome: 'not_signed_in', report: NOT_SIGNED_IN }; },
    record: (kind, fields) => lines.add(kind, fields),
    pageId: PAGE_ID,
    origin: OWN,
    restricted: () => restricted,
  });
  trip.subscribe((e) => events.push(e));
  const hear = (data, { origin = OWN, source = window } = {}) => handler({ data, origin, source });
  return { trip, clock, lines, events, window, hear, order, asked };
}

const states = (lines) => lines.of('signin_window').map((l) => l.state);

test('press opens the small window at the sign-in address before anything else', () => {
  const { trip, order, lines } = make();
  trip.press();
  assert.deepEqual(order, [['open', `/signin?window=1&page=${PAGE_ID}&return=%2F`]]);
  assert.equal(signInAddress(PAGE_ID), `/signin?window=1&page=${PAGE_ID}&return=%2F`);
  assert.deepEqual(states(lines), ['pressed', 'opened']);
  assert.deepEqual(lines.of('signin_window').map((l) => l.ms), [0, 0]);
});

test('a browser that gives no window is the blocked window: told, recorded, nothing asked', async () => {
  const { trip, events, lines, asked } = make({ blocked: true });
  trip.press();
  await settle();
  assert.deepEqual(events, [{ outcome: 'blocked' }]);
  assert.deepEqual(states(lines), ['pressed', 'blocked']);
  assert.deepEqual(asked, []);
});

test('the window\'s message signed_in: the page asks who is signed in, and the trip ends signed in', async () => {
  const me = { user: { id: 'u' } };
  const { trip, events, lines, hear, clock } = make({ answers: [{ outcome: 'signed_in', me }] });
  trip.press();
  await clock.advance(5750);
  hear({ penguinslicer: 'signed_in' });
  await settle();
  assert.deepEqual(events, [{ outcome: 'signed_in', me }]);
  assert.deepEqual(lines.of('signin_window').at(-1), { kind: 'signin_window', state: 'message', ms: 5750, outcome: 'signed_in' });
  assert.deepEqual(lines.of('signin_check').map(({ kind, ...l }) => l), [{ after: 'message', outcome: 'signed_in', ms: 5750 }]);
});

test('a message from another origin or another window is not heard', async () => {
  const { trip, events, hear, asked } = make();
  trip.press();
  hear({ penguinslicer: 'signed_in' }, { origin: 'https://cad.onshape.com' });
  hear({ penguinslicer: 'signed_in' }, { source: {} });
  hear('signed_in');
  await settle();
  assert.deepEqual(asked, []);
  assert.deepEqual(events, []);
});

test('a failed trip shows the report the window sent, once the window is seen closed', async () => {
  const { trip, events, lines, hear, clock, window } = make();
  trip.press();
  await clock.advance(1000);
  hear({ penguinslicer: 'sign_in_failed', report: FAILED });
  await settle();
  assert.deepEqual(events, [], 'nothing shown while the window is open');
  assert.equal(lines.of('signin_window').at(-1).code, 'front.sign_in_refused');
  window.closed = true;
  await clock.advance(WATCH_MS);
  assert.deepEqual(events, [{ outcome: 'failed', report: FAILED }]);
  assert.deepEqual(states(lines), ['pressed', 'opened', 'message', 'closed']);
  assert.deepEqual(lines.of('signin_check').map((l) => [l.after, l.outcome]), [['message', 'not_signed_in'], ['closed', 'not_signed_in']]);
});

test('the window closed with no message: the page asks, and a 401 shows its own report', async () => {
  const { trip, events, clock, window } = make();
  trip.press();
  window.closed = true;
  await clock.advance(WATCH_MS);
  assert.deepEqual(events, [{ outcome: 'failed', report: NOT_SIGNED_IN }]);
});

test('the window closed and the sign-in holds: signed in, though no message came', async () => {
  const me = { user: { id: 'u' } };
  const { trip, events, clock, window } = make({ answers: [{ outcome: 'signed_in', me }] });
  trip.press();
  window.closed = true;
  await clock.advance(WATCH_MS);
  assert.deepEqual(events, [{ outcome: 'signed_in', me }]);
});

test('after 180 seconds open the page asks once, declares no failure, and goes on watching', async () => {
  const me = { user: { id: 'u' } };
  const { trip, events, lines, clock, window, asked } = make({ answers: [{ outcome: 'not_signed_in', report: NOT_SIGNED_IN }, { outcome: 'signed_in', me }] });
  trip.press();
  await clock.advance(CHECK_OPEN_S * 1000);
  assert.equal(asked.length, 1);
  assert.deepEqual(events, []);
  assert.equal(states(lines).at(-1), 'still_open_180');
  await clock.advance(600_000);
  assert.equal(asked.length, 1, 'asked once');
  window.closed = true;
  await clock.advance(WATCH_MS);
  assert.deepEqual(events, [{ outcome: 'signed_in', me }]);
  assert.equal(CHECK_OPEN_S, 180);
});

test('signed in at the 180 second check: the trip ends signed in with the window still open', async () => {
  const me = { user: { id: 'u' } };
  const { trip, events, clock } = make({ answers: [{ outcome: 'signed_in', me }] });
  trip.press();
  await clock.advance(CHECK_OPEN_S * 1000);
  assert.deepEqual(events, [{ outcome: 'signed_in', me }]);
});

test('no answer when the window closed is a failure the page can name', async () => {
  const { trip, events, clock, window, lines } = make({ answers: [{ outcome: 'no_answer' }] });
  trip.press();
  window.closed = true;
  await clock.advance(WATCH_MS);
  assert.equal(events[0].outcome, 'failed');
  assert.equal(events[0].report.message, 'PenguinSlicer did not answer.');
  assert.equal(lines.of('signin_check')[0].outcome, 'no_answer');
});

test('a trip ends once: later messages and closings change nothing; a second press starts afresh', async () => {
  const me = { user: { id: 'u' } };
  const { trip, events, clock, window, hear } = make({ answers: [{ outcome: 'signed_in', me }] });
  trip.press();
  hear({ penguinslicer: 'signed_in' });
  await settle();
  window.closed = true;
  hear({ penguinslicer: 'sign_in_failed', report: FAILED });
  await clock.advance(WATCH_MS * 4);
  assert.equal(events.length, 1);
  assert.equal(clock.timers.size, 0, 'nothing left watching');
  window.closed = false;
  trip.press();
  window.closed = true;
  await clock.advance(WATCH_MS);
  assert.equal(events.length, 2);
});

test('no code, token or report detail of a trip reaches a line: only the report\'s code', async () => {
  const { trip, lines, hear, clock, window } = make();
  trip.press();
  hear({ penguinslicer: 'sign_in_failed', report: { ...FAILED, detail: 'code=SECRETCODE state=SECRETSTATE token=SECRETTOKEN' } });
  await settle();
  window.closed = true;
  await clock.advance(WATCH_MS);
  const text = JSON.stringify(lines.lines);
  for (const secret of ['SECRETCODE', 'SECRETSTATE', 'SECRETTOKEN']) assert.equal(text.includes(secret), false, secret);
});

test('the window said signed in and the panel is not: the browser withheld the cookie', async () => {
  const { trip, events, hear, clock, window } = make();
  trip.press();
  hear({ penguinslicer: 'signed_in' });
  await settle();
  window.closed = true;
  await clock.advance(WATCH_MS);
  assert.deepEqual(events, [{ outcome: 'failed', report: NOT_SIGNED_IN, withheld: true }]);
});

test('in a browser that keeps the panel\'s cookies from it, the window asks for a press, and a trip with no message counts as withheld', async () => {
  const { trip, order, events, clock, window } = make({ restricted: true });
  trip.press();
  assert.deepEqual(order[0], ['open', `/signin?window=1&page=${PAGE_ID}&press=1&return=%2F`]);
  window.closed = true;
  await clock.advance(WATCH_MS);
  assert.equal(events[0].withheld, true);
});
