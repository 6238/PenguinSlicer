// One selection request at a time, and no tight loop of them (the fix after the second use in
// real Onshape, Sun 2026-12-06). A page reloaded for a new version opened in a panel where the
// page before it had left its request open; Onshape's page, given the new page's first request,
// cancelled the old one and posted CANCELLED for it into the panel, and the page answered every
// CANCELLED with a new request at once, which cancelled its own request before it: about 60
// requests a second for nearly two hours. These tests replay that against the page's code with
// the fake Onshape's page, which cancels the open request when a second arrives.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { readPanelContext } from '../src/onshape-context.js';
import { createOnshapePanel } from '../src/onshape-panel.js';
import { createFakeOnshape } from '../fake/fake-onshape.js';
import { retryWaitS, windowOpensAt } from '../../wizard/src/retry.js';
import { RETRY_WINDOW_ATTEMPTS, RETRY_WINDOW_S } from '../../wizard/src/page-constants.js';
import { FakeApi, FakeClock, fakeWindow, recordingLines, settle } from './fakes.js';

const IDS = { documentId: '5f0c2a9e1b7d4c3a8e6f0001', workspaceId: '5f0c2a9e1b7d4c3a8e6f0002', elementId: '5f0c2a9e1b7d4c3a8e6f0003' };
const SEARCH = `?in=onshape&${new URLSearchParams(IDS)}`;
// the page's retry policy as main.js hands it in, its spread fixed at none
const RETRY = { waitS: (index) => retryWaitS(index, () => 0.5), opensAt: windowOpensAt };

// The panel wired to the fake Onshape's page: every message the page posts reaches the fake, and
// the fake's answers (and, like real Onshape, a PENDING answer to each new request) are delivered
// back later, as postMessage does. `cancelEvery` makes the fake cancel each request as it opens it,
// as if another panel kept asking.
function wired({ oldOpen = null, cancelEvery = false, retry = RETRY } = {}) {
  const context = readPanelContext({ search: SEARCH, ancestorOrigins: ['https://cad.onshape.com'] });
  const win = fakeWindow();
  const lines = recordingLines();
  const clock = new FakeClock();
  const onshape = createFakeOnshape();
  const queue = [];
  const asked = [];               // the moments of the requests sent
  if (oldOpen) {
    // the page before this one, in the same panel, left its request open
    onshape.receive({ messageName: 'applicationInit', ...IDS });
    onshape.receive({ messageName: 'requestSelection', messageId: oldOpen, ...IDS });
  }
  const post = (message, origin) => {
    win.post(message, origin);
    const { answers = [] } = onshape.receive(message);
    queue.push(...answers);
    if (message.messageName === 'requestSelection') {
      asked.push(clock.now());
      queue.push(onshape.answer('pending'));
      if (cancelEvery) queue.push({ messageName: 'REQUESTED_SELECTION', messageId: message.messageId, status: { statusCode: 'CANCELLED' } });
    }
  };
  const panel = createOnshapePanel({ context, post, listen: win.listen, api: new FakeApi(), clock, lines, hash: async () => 'x', retry });
  // delivers what Onshape's page posted; a loop that never ends is cut off at a bound, and shows
  // as a count of requests far above the test's
  const pump = async () => {
    for (let i = 0; i < 2_000 && queue.length; i += 1) { win.hear(queue.shift()); await settle(); }
  };
  const requests = () => win.sent.filter((s) => s.message.messageName === 'requestSelection').map((s) => s.message.messageId);
  return { panel, win, lines, clock, onshape, pump, requests, asked };
}

test('the seen sequence replayed: an old request cancelled at the first request starts no loop', async () => {
  const { panel, clock, pump, requests, lines } = wired({ oldOpen: 'penguinslicer-2' });
  panel.start();
  panel.enterParts();
  await pump();
  for (let s = 0; s < 60; s += 1) { await clock.advance(1000); await pump(); }
  assert.deepEqual(requests(), ['penguinslicer-1'], 'one request, still open');
  assert.deepEqual(lines.of('pick_heard').map((l) => [l.message_id, l.status]), [
    ['penguinslicer-2', 'CANCELLED'], ['penguinslicer-1', 'PENDING'],
  ]);
});

test('a request cancelled every time it opens is asked again on the retry policy\'s growing waits, at most 12 in any 60 s', async () => {
  const { panel, clock, pump, requests, asked } = wired({ cancelEvery: true });
  panel.start();
  panel.enterParts();
  await pump();
  assert.equal(requests().length, 1, 'nothing is asked again at once');
  for (let s = 0; s < 600; s += 1) {             // 150 s of nothing but cancellations
    await clock.advance(250);
    await pump();
  }
  const at = asked;
  // the waits grow by about 1.414 from 1 s: 1, 1.4, 2, 2.8 …
  const gaps = at.slice(1, 6).map((t, i) => (t - at[i]) / 1000);
  assert.ok(gaps[0] >= 1 && gaps[0] < 1.5, `first wait ${gaps[0]}`);
  for (let i = 1; i < gaps.length; i += 1) assert.ok(gaps[i] > gaps[i - 1] * 1.2, `waits grow: ${gaps}`);
  // in any 60 s, at most RETRY_WINDOW_ATTEMPTS requests
  for (const t of at) {
    const inWindow = at.filter((u) => u > t - RETRY_WINDOW_S * 1000 && u <= t).length;
    assert.ok(inWindow <= RETRY_WINDOW_ATTEMPTS, `${inWindow} in 60 s`);
  }
  assert.ok(at.length > 5 && at.length <= 2 * RETRY_WINDOW_ATTEMPTS + 1, `${at.length} requests`);
});

test('an ended answer for a request that is not the open one asks nothing again, whatever its status', async () => {
  const { panel, win, pump, clock, requests } = wired();
  panel.start();
  panel.enterParts();
  await pump();
  for (const statusCode of ['CANCELLED', 'SUCCESS', 'FAILED', 'STOPPED']) {
    win.hear({ messageName: 'REQUESTED_SELECTION', messageId: 'penguinslicer-99', ...IDS, selections: [], status: { statusCode } });
  }
  await clock.advance(120_000);
  await pump();
  assert.deepEqual(requests(), ['penguinslicer-1']);
});

test('starting twice is harmless: entering the Parts step again while a request is open asks nothing more', async () => {
  const { panel, pump, requests } = wired();
  panel.start();
  panel.enterParts();
  panel.enterParts();
  await pump();
  assert.deepEqual(requests(), ['penguinslicer-1']);
});

test('a click answered, the next request goes at once; leaving the step while a retry waits cancels it', async () => {
  const { panel, win, pump, clock, requests, onshape } = wired();
  panel.start();
  panel.enterParts();
  await pump();
  win.hear(onshape.answer('part'));
  await pump();
  assert.deepEqual(requests(), ['penguinslicer-1', 'penguinslicer-2'], 'a click is followed by a request at once');
  win.hear({ messageName: 'REQUESTED_SELECTION', messageId: 'penguinslicer-2', status: { statusCode: 'CANCELLED' } });
  panel.leaveParts();
  await clock.advance(120_000);
  await pump();
  assert.deepEqual(requests(), ['penguinslicer-1', 'penguinslicer-2']);
});

test('without the retry policy handed in, an ended request is asked again only when the Parts step is entered again', async () => {
  const { panel, win, pump, clock, requests } = wired({ retry: null });
  panel.start();
  panel.enterParts();
  await pump();
  win.hear({ messageName: 'REQUESTED_SELECTION', messageId: 'penguinslicer-1', status: { statusCode: 'CANCELLED' } });
  await clock.advance(120_000);
  assert.deepEqual(requests(), ['penguinslicer-1']);
  panel.leaveParts();
  panel.enterParts();
  assert.deepEqual(requests(), ['penguinslicer-1', 'penguinslicer-2']);
});

test('a page left with its request open stops the request, so that the next page in the panel does not inherit it', async () => {
  const { panel, win, pump, onshape } = wired();
  panel.start();
  panel.enterParts();
  await pump();
  panel.pageLeft();
  assert.deepEqual(win.sent.at(-1).message, { messageName: 'stopRequest', messageId: 'penguinslicer-1', ...IDS });
  assert.equal(onshape.openRequest(), null);
});
