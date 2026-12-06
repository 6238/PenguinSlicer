// The two small scripts against the contract's markup (contracts/onshape-front-server.md, "The
// Connect page", "The small window's last page"): every element and tag they read is in the
// markup the contract fixes, and each does what the contract says on a fake of the page's
// document and window. The browser tests run them in Chromium on the fake front server's pages.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';

import { WATCH_MS } from '../src/open/connect-trip.js';
import { addressAfter, startConnectPage } from '../src/open/connect-page.js';
import { CLOSE_MS, endWindow } from '../src/open/window-end-page.js';
import { WINDOW_BLOCKED } from '../src/open/open-sentences.js';
import { FakeClock, settle } from './fakes.js';

const CONTRACT = readFileSync(new URL('../../contracts/onshape-front-server.md', import.meta.url), 'utf8');
const [CONNECT_MARKUP, WINDOW_END_MARKUP] = [...CONTRACT.matchAll(/```html\n([\s\S]*?)```/g)].map((m) => m[1]);
const PAGE_ID = '0b8e4c1a-6d2f-4a3b-9c7e-1f2a3b4c5d6e';
const OWN = 'https://penguinslicer.popcornpenguins.com';

test('the contract\'s markup holds every element and tag the scripts read', () => {
  for (const piece of ['id="connect-message" hidden', 'id="connect-remedy" hidden', '<button id="connect" type="button">Connect</button>',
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

function connectPage({ opens = true, meta = {}, search = '?in=onshape&documentId=5f0c2a9e1b7d4c3a8e6f0001&after=old' } = {}) {
  const ids = { connect: new Node(), 'connect-message': new Node(), 'connect-remedy': new Node() };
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
    hasStorageAccess: async () => false,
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
    localStorage: { setItem() {}, removeItem() {} },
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
  const page = startConnectPage({ doc, win, clock, fetch });
  const hear = (data) => win.fire('message', { data, origin: OWN, source: small });
  return { page, doc, win, ids, opened, replaced, small, requests, answers, clock, hear, posted };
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
  assert.equal(batch.json.lines[0].storage_access, false);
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

function windowEnd(outcome, reportText) {
  const sent = [];
  let closed = false;
  const doc = {
    body: { getAttribute: (name) => (name === 'data-outcome' ? outcome : null) },
    getElementById: (id) => (id === 'window-end-report' && reportText !== undefined ? { textContent: reportText } : null),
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

test('a failed ending carries the report the page holds, its < written escaped', () => {
  const report = { code: 'front.sign_in_failed', message: 'a <b>', remedy: 'r', retryable: false, detail: 'd' };
  const end = windowEnd('sign_in_failed', JSON.stringify(report).replaceAll('<', '\\u003c'));
  assert.deepEqual(end.sent, [[{ penguinslicer: 'sign_in_failed', report }, OWN]]);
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
