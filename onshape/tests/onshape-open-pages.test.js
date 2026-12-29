// The two small scripts against the contract's markup (contracts/onshape-front-server.md, "The
// Connect page", "The small window's last page"): every element and tag they read is in the
// markup the contract fixes, and each does what the contract says on a fake of the page's
// document and window. The browser tests run them in Chromium on the fake front server's pages.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';

import { WATCH_MS } from '../src/open/connect-trip.js';
import { addressAfter, startConnectPage } from '../src/open/connect-page.js';
import { showAgainAt } from '../src/open/again-at-page.js';
import { createOpenApi } from '../src/open/open-request.js';
import { CLOSE_MS, endWindow } from '../src/open/window-end-page.js';
import { GRANTED_KEY, RELOADED_KEY, RELOADED_S } from '../src/open/connect-access.js';
import { ACCESS_REFUSED, ASK_FOR_ACCESS, NOT_SIGNED_IN_HERE, WINDOW_BLOCKED } from '../src/open/open-sentences.js';
import { FakeClock, settle } from './fakes.js';

const CONTRACT = readFileSync(new URL('../../contracts/onshape-front-server.md', import.meta.url), 'utf8');
const [CONNECT_MARKUP, WINDOW_END_MARKUP] = [...CONTRACT.matchAll(/```html\n([\s\S]*?)```/g)].map((m) => m[1]);
const PAGE_ID = '0b8e4c1a-6d2f-4a3b-9c7e-1f2a3b4c5d6e';
const OWN = 'https://penguinslicer.popcornpenguins.com';

test('the contract\'s markup holds every element and tag the scripts read', () => {
  for (const piece of ['id="connect-message" hidden', 'id="connect-remedy" hidden', '<button id="connect" type="button">Connect</button>', '<a id="connect-tab" href="/app" target="_blank" rel="noopener" hidden>',
    '<meta name="penguinslicer-page-id"', '<meta name="penguinslicer-version"', 'src="/open/connect.js"', 'href="/open/open.css"']) {
    assert.ok(CONNECT_MARKUP.includes(piece), piece);
  }
  for (const piece of ['data-outcome="<signed_in or sign_in_failed>"', 'id="window-end-report"', 'src="/open/window-end.js"']) {
    assert.ok(WINDOW_END_MARKUP.includes(piece), piece);
  }
});

test('the small scripts import nothing outside their folder', () => {
  const folder = new URL('../src/open/', import.meta.url);
  for (const name of readdirSync(folder).filter((n) => n.endsWith('.js'))) {
    const text = readFileSync(new URL(name, folder), 'utf8');
    for (const [, spec] of text.matchAll(/^\s*(?:import|export)\b[^'";]*?from\s*'([^']+)'/gm)) {
      assert.match(spec, /^\.\/[\w-]+\.js$/, `${name} imports ${spec}`);
    }
  }
});

// ---- a fake of the Connect page's document and window

class Node {
  constructor() { this.hidden = false; this.textContent = ''; this.listeners = {}; this.attributes = {}; }
  addEventListener(type, fn) { (this.listeners[type] ??= []).push(fn); }
  fire(type, event = {}) { for (const fn of this.listeners[type] ?? []) fn(event); }
  getAttribute(name) { return this.attributes[name] ?? null; }
}

const memory = (kept) => ({ getItem: (k) => kept[k] ?? null, setItem(k, v) { kept[k] = v; }, removeItem(k) { delete kept[k]; } });
const NOW = 1_766_500_000_000;

// `ask`: the browser has the Storage Access API and withholds the panel's cookies; each call takes the
// next of `ask`, true for access given and false for refused. `kept` and `tab`: what is stored.
function connectPage({ ask = null, kept = {}, tab = {}, opens = true, meta = {}, search = '?in=onshape&documentId=5f0c2a9e1b7d4c3a8e6f0001&after=old' } = {}) {
  const ids = { connect: new Node(), 'connect-message': new Node(), 'connect-remedy': new Node(), 'connect-tab': new Node() };
  ids['connect-tab'].hidden = true;
  ids['connect-message'].hidden = true;
  ids['connect-remedy'].hidden = true;
  const metas = { 'penguinslicer-page-id': PAGE_ID, 'penguinslicer-version': '20261206T015410Z-1a2b3c4', ...meta };
  const doc = Object.assign(new Node(), {
    visibilityState: 'visible',
    documentElement: { clientWidth: 320 },
    getElementById: (id) => ids[id] ?? null,
    querySelector: (selector) => {
      const name = /meta\[name="([^"]+)"\]/.exec(selector)?.[1];
      if (!name || metas[name] === undefined) return null;
      const tag = new Node();
      tag.attributes.content = metas[name];
      return tag;
    },
    hasStorageAccess: async () => ask === null,
    ...(ask ? { requestStorageAccess: async () => { if (!ask.shift()) throw new DOMException('no', 'NotAllowedError'); } } : {}),
  });
  const opened = [];
  const replaced = [];
  const small = { closed: false };
  const win = Object.assign(new Node(), {
    location: {
      search, pathname: '/', origin: OWN,
      ancestorOrigins: ['https://cad.onshape.com'], replace: (a) => replaced.push(a),
    },
    innerWidth: 320,
    crypto: { randomUUID: () => 'made-by-the-page' },
    localStorage: memory(kept),
    sessionStorage: memory(tab),
    open: (...args) => { opened.push({ args, fetchesBefore: requests.length }); return opens ? small : null; },
  });
  const posted = [];
  win.parent = { postMessage: (data, origin) => posted.push({ data, origin }) };
  const requests = [];
  const answers = [];
  const fetch = async (path, init) => {
    requests.push({ path, init, json: init.body ? JSON.parse(init.body) : null });
    const next = path === '/api/me' && answers.length ? answers.shift() : { status: path === '/api/me' ? 401 : 204, body: path === '/api/me' ? { code: 'front.not_signed_in', message: 'm', remedy: 'r', retryable: false, detail: 'd' } : null };
    return { ok: next.status < 300, status: next.status, json: async () => next.body };
  };
  const clock = new FakeClock();
  const page = startConnectPage({ doc, win, clock, now: () => NOW, fetch });
  const hear = (data) => win.fire('message', { data, origin: OWN, source: small });
  return { page, doc, win, ids, opened, replaced, small, requests, answers, clock, hear, posted, kept, tab };
}

const lineKinds = (requests) => requests.filter((r) => r.path === '/api/onshape/lines').flatMap((r) => r.json.lines.map((l) => [l.kind, l.state ?? l.home]));

test('the Connect page sends its opened line with home connect, with the panel\'s two headers and the mark', async () => {
  const { requests } = connectPage();
  await settle();
  const [batch] = requests.filter((r) => r.path === '/api/onshape/lines');
  assert.equal(batch.json.lines[0].kind, 'opened');
  assert.equal(batch.json.lines[0].home, 'connect');
  assert.equal(batch.json.lines[0].width_px, 320);
  assert.equal(batch.json.lines[0].framed, true);
  assert.equal(batch.json.lines[0].storage_access, true);
  assert.deepEqual(
    Object.fromEntries(Object.entries(batch.init.headers).filter(([k]) => k !== 'Content-Type')),
    { 'X-PenguinSlicer-Page': '20261206T015410Z-1a2b3c4', 'X-PenguinSlicer-In': 'onshape', 'X-PenguinSlicer-Page-Id': PAGE_ID, 'X-PenguinSlicer-Wizard': '1' },
  );
});

test('the Connect page sends Onshape\'s page applicationInit at its start, as the wizard does, and a message_sent line', async () => {
  // PenguinCAM's panel sends it on every load, signed in or not (SEEN in production).
  const { page, posted, requests } = connectPage();
  await settle();
  page.lines.flush();
  await settle();
  assert.deepEqual(posted, [{ data: { messageName: 'applicationInit', documentId: '5f0c2a9e1b7d4c3a8e6f0001' }, origin: 'https://cad.onshape.com' }]);
  const kept = requests.filter((r) => r.path === '/api/onshape/lines').flatMap((r) => r.json.lines);
  assert.deepEqual(kept.map((l) => l.kind), ['opened', 'message_sent']);
  const sent = kept[1];
  assert.equal(sent.target_origin, 'https://cad.onshape.com');
  assert.deepEqual(JSON.parse(sent.message), posted[0].data);
});

test('Connect opens the small window, named and sized, in the click and before any request of its own', async () => {
  const { ids, opened, requests } = connectPage();
  const before = requests.length;
  ids.connect.fire('click');
  assert.equal(opened.length, 1);
  assert.deepEqual(opened[0].args, [`/signin?window=1&page=${PAGE_ID}&return=%2F`, 'penguinslicer_signin', 'width=520,height=720']);
  assert.equal(opened[0].fetchesBefore, before);
});

test('a blocked window shows the two sentences and leaves Connect in place', async () => {
  const { ids, clock, requests } = connectPage({ opens: false });
  ids.connect.fire('click');
  await clock.advance(5000);
  assert.equal(ids['connect-message'].textContent, WINDOW_BLOCKED.message);
  assert.equal(ids['connect-remedy'].textContent, WINDOW_BLOCKED.remedy);
  assert.equal(ids['connect-message'].hidden, false);
  assert.deepEqual(lineKinds(requests).filter(([k]) => k === 'signin_window'), [['signin_window', 'pressed'], ['signin_window', 'blocked']]);
});

test('signed in, the page loads its own address again with after=<page id>, replacing an after there', async () => {
  const { ids, answers, hear, replaced } = connectPage();
  answers.push({ status: 200, body: { user: { id: '5f0c2a9e1b7d4c3a8e6f1234', name: 'A' }, groups: [] } });
  ids.connect.fire('click');
  hear({ penguinslicer: 'signed_in' });
  await settle();
  assert.deepEqual(replaced, [`/?in=onshape&documentId=5f0c2a9e1b7d4c3a8e6f0001&after=${PAGE_ID}`]);
  assert.equal(addressAfter({ search: '', pathname: '/' }, 'p'), '/?after=p');
});

test('a failed trip shows the report\'s message and remedy once the window has closed', async () => {
  const { ids, hear, small, clock } = connectPage();
  ids.connect.fire('click');
  hear({ penguinslicer: 'sign_in_failed', report: { code: 'front.sign_in_refused', message: 'You refused.', remedy: 'Press Connect again.', retryable: false, detail: 'd' } });
  await settle();
  assert.equal(ids['connect-message'].hidden, true);
  small.closed = true;
  await clock.advance(WATCH_MS);
  assert.equal(ids['connect-message'].textContent, 'You refused.');
  assert.equal(ids['connect-remedy'].textContent, 'Press Connect again.');
});

// ---- a browser that keeps the sign-in from the panel (Safari, Firefox, Brave)

const ME = { status: 200, body: { user: { id: '5f0c2a9e1b7d4c3a8e6f1234', name: 'A' }, groups: [] } };
const HERE = `/?in=onshape&documentId=5f0c2a9e1b7d4c3a8e6f0001&after=${PAGE_ID}`;
const shown = (ids) => [ids['connect-message'].textContent, ids['connect-remedy'].textContent, !ids['connect-tab'].hidden];

async function throughTheTrip(p) {
  await settle();
  p.ids.connect.fire('click');
  p.hear({ penguinslicer: 'signed_in' });
  await settle();
  p.small.closed = true;
  await p.clock.advance(WATCH_MS);
}

test('kept signed out after the trip, the next press asks the browser, and once given the page goes on and remembers it', async () => {
  const p = connectPage({ ask: [false, true] });
  await throughTheTrip(p);
  assert.match(p.opened[0].args[0], /&press=1&/);
  assert.deepEqual(shown(p.ids), [ASK_FOR_ACCESS.message, ASK_FOR_ACCESS.remedy, true]);
  p.answers.push(ME);
  p.ids.connect.fire('click');
  await settle();
  assert.equal(p.opened.length, 1, 'the press that asks opens no window');
  assert.deepEqual(p.replaced, [HERE]);
  assert.equal(p.kept[GRANTED_KEY], '1');
  assert.equal(p.tab[RELOADED_KEY], `access:${NOW}`);
  const asked = p.requests.filter((r) => r.path === '/api/onshape/lines').flatMap((r) => r.json.lines).filter((l) => l.kind === 'storage_access');
  assert.deepEqual(asked.map((l) => [l.when, l.outcome]), [['start', 'refused'], ['press', 'signed_in']]);
});

test('refused by the browser, the page says so and offers a tab of its own, and Connect makes the trip again', async () => {
  const p = connectPage({ ask: [false, false] });
  await throughTheTrip(p);
  p.ids.connect.fire('click');
  await settle();
  assert.deepEqual(shown(p.ids), [ACCESS_REFUSED.message, ACCESS_REFUSED.remedy, true]);
  assert.deepEqual(p.replaced, []);
  p.ids.connect.fire('click');
  assert.equal(p.opened.length, 2);
});

test('a browser with no way to ask shows the same words and the tab', async () => {
  const p = connectPage();
  await throughTheTrip(p);
  assert.deepEqual(shown(p.ids), [ACCESS_REFUSED.message, ACCESS_REFUSED.remedy, true]);
});

test('a later panel whose browser gives access unasked goes on by itself, with no press', async () => {
  const p = connectPage({ ask: [true] });
  p.answers.push(ME);
  await settle();
  assert.deepEqual([p.replaced, p.opened], [[HERE], []]);
});

test('a later panel whose browser wants a press goes on at one press, with no window', async () => {
  const p = connectPage({ ask: [false, true], kept: { [GRANTED_KEY]: '1' } });
  await settle();
  p.answers.push(ME);
  p.ids.connect.fire('click');
  await settle();
  assert.deepEqual([p.replaced, p.opened], [[HERE], []]);
});

test('access remembered and since taken back, or the sign-in run out: the next press makes the trip', async () => {
  for (const ask of [[false, false], [false, true]]) {
    const p = connectPage({ ask, kept: { [GRANTED_KEY]: '1' } });
    await settle();
    p.ids.connect.fire('click');
    await settle();
    assert.deepEqual(shown(p.ids), [NOT_SIGNED_IN_HERE.message, NOT_SIGNED_IN_HERE.remedy, false]);
    p.ids.connect.fire('click');
    assert.equal(p.opened.length, 1);
  }
});

test('a page that signed in and landed on Connect again never loads itself again unasked', async () => {
  const again = connectPage({ ask: [true, true], tab: { [RELOADED_KEY]: `access:${NOW - 500}` } });
  again.answers.push(ME);
  await settle();
  assert.deepEqual(again.replaced, []);
  assert.deepEqual(shown(again.ids), [ACCESS_REFUSED.message, ACCESS_REFUSED.remedy, true]);
  const afterTrip = connectPage({ ask: [true], tab: { [RELOADED_KEY]: `trip:${NOW - 500}` } });
  await settle();
  assert.deepEqual([afterTrip.replaced, shown(afterTrip.ids)[0]], [[], ASK_FOR_ACCESS.message]);
  // Onshape opening the panel afresh, just after: its own address, with no `after`
  const afresh = connectPage({ ask: [true], search: '?in=onshape', tab: { [RELOADED_KEY]: `access:${NOW - 500}` } });
  afresh.answers.push(ME);
  await settle();
  assert.equal(afresh.replaced.length, 1);
  const longAgo = connectPage({ ask: [true], tab: { [RELOADED_KEY]: `access:${NOW - RELOADED_S * 1000}` } });
  longAgo.answers.push(ME);
  await settle();
  assert.equal(longAgo.replaced.length, 1);
});

test('with no storage to note it in, the page goes on unasked from Onshape\'s address and not from its own', async () => {
  for (const [search, loads] of [['?in=onshape', 1], ['?in=onshape&after=old', 0]]) {
    const p = connectPage({ ask: [true], search, tab: Object.freeze({}) });
    p.answers.push(ME);
    await settle();
    assert.equal(p.replaced.length, loads, search);
  }
});

test('a fault of the script is a script_fault line', async () => {
  const { win, requests, clock } = connectPage();
  await settle();
  win.fire('error', { error: new TypeError('boom') });
  await clock.advance(5000);
  const fault = requests.flatMap((r) => (r.json ? r.json.lines : [])).find((l) => l.kind === 'script_fault');
  assert.deepEqual([fault.where, fault.detail], ['connect', 'TypeError: boom']);
});

test('a page with no page id of the front server\'s makes one of its own and goes on', async () => {
  const { page } = connectPage({ meta: { 'penguinslicer-page-id': 'not-an-id' } });
  assert.equal(page.pageId, 'made-by-the-page');
});

// ---- the small window's last page

function windowEnd(outcome, reportText, button = null) {
  const sent = [];
  let closed = false;
  const doc = {
    body: { getAttribute: (name) => (name === 'data-outcome' ? outcome : null) },
    getElementById: (id) => (id === 'window-end-report' && reportText !== undefined ? { textContent: reportText } : id === 'window-end-continue' ? button : null),
  };
  const win = { location: { origin: OWN }, opener: { postMessage: (m, o) => sent.push([m, o]) }, close: () => { closed = true; } };
  const clock = new FakeClock();
  return { message: endWindow({ doc, win, clock }), sent, clock, closed: () => closed };
}

test('the last page tells its opener signed_in, addressed to its own origin only, and closes 300 ms later', async () => {
  const end = windowEnd('signed_in');
  assert.deepEqual(end.sent, [[{ penguinslicer: 'signed_in' }, OWN]]);
  await end.clock.advance(CLOSE_MS - 1);
  assert.equal(end.closed(), false);
  await end.clock.advance(1);
  assert.equal(end.closed(), true);
});

test('a last page with Continue tells its opener at once and closes at the press, not before', async () => {
  const button = new Node();
  const end = windowEnd('signed_in', undefined, button);
  assert.deepEqual(end.sent, [[{ penguinslicer: 'signed_in' }, OWN]]);
  await end.clock.advance(CLOSE_MS * 10);
  assert.equal(end.closed(), false);
  button.fire('click');
  assert.equal(end.closed(), true);
});

test('a failed ending carries the report the page holds, its < written escaped', () => {
  const report = { code: 'front.sign_in_failed', message: 'a <b>', remedy: 'r', retryable: false, detail: 'd' };
  const end = windowEnd('sign_in_failed', JSON.stringify(report).replaceAll('<', '\\u003c'));
  assert.deepEqual(end.sent, [[{ penguinslicer: 'sign_in_failed', report }, OWN]]);
});

test('a sign-in Onshape asked to wait with names the time from which it works again', async () => {
  const now = new Date(2026, 11, 29, 14, 30).getTime();
  const line = (waitS) => ({ getAttribute: (name) => (name === 'data-wait-s' ? waitS : null), textContent: 'Sign in again in 75 minutes.' });
  const shown = (waitS) => showAgainAt({ doc: { getElementById: (id) => (id === 'again-at' ? line(waitS) : null) }, now });
  assert.equal(shown('4470'), 'Sign in again after 3:45 pm.');
  assert.equal(shown('86400'), 'Sign in again after Wed 2:30 pm.');
  assert.equal(shown('864000'), 'Sign in again after Jan 8, 2:30 pm.');
  assert.equal(showAgainAt({ doc: { getElementById: () => null }, now }), null);

  const report = { code: 'onshape.asked_too_often', message: 'm', remedy: 'r', retryable: true, detail: 'd' };
  for (const opened of [true, false]) {
    const sent = [];
    let closed = false;
    const clock = new FakeClock();
    const doc = {
      body: { getAttribute: () => 'sign_in_failed' },
      getElementById: (id) => (id === 'window-end-report' ? { textContent: JSON.stringify(report) } : id === 'again-at' ? line('600') : null),
    };
    endWindow({ doc, win: { location: { origin: OWN }, opener: opened ? { postMessage: (m) => sent.push(m) } : null, close: () => { closed = true; } }, clock });
    await clock.advance(CLOSE_MS);
    // cut off from the panel, the window stays: it is the only page that says how long to wait
    assert.equal(closed, opened);
    if (opened) assert.match(sent[0].report.remedy, /^Sign in again after /);
  }
});

test('asked who is signed in while Onshape has asked to wait, the front server\'s answer carries the time', async () => {
  const body = { code: 'onshape.asked_too_often', message: 'Onshape asked PenguinSlicer to wait.', remedy: 'Wait a moment, then try again.' };
  const api = createOpenApi({ version: 'v', pageId: 'p', fetch: async () => ({ ok: false, status: 429, headers: { get: () => '600' }, json: async () => body }) });
  const answer = await api.whoIsSignedIn();
  assert.equal(answer.outcome, 'no_answer');
  assert.match(answer.report.remedy, /^Sign in again after /);
});

test('a window with no opener sends nothing and still closes', async () => {
  const sent = [];
  let closed = false;
  const clock = new FakeClock();
  endWindow({ doc: { body: { getAttribute: () => 'signed_in' }, getElementById: () => null }, win: { location: { origin: OWN }, opener: null, close: () => { closed = true; } }, clock });
  await clock.advance(CLOSE_MS);
  assert.deepEqual(sent, []);
  assert.equal(closed, true);
});

test('the Connect page\'s lines hold the names of the panel context\'s fields, never a value of the address', async () => {
  const { requests, clock } = connectPage({ search: '?in=onshape&documentId=5f0c2a9e1b7d4c3a8e6f0001&code=SECRETCODE&state=SECRETSTATE' });
  await settle();
  await clock.advance(5000);
  const text = JSON.stringify(requests.filter((r) => r.json).map((r) => r.json));
  assert.equal(text.includes('SECRET'), false);
});
