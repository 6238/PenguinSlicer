// Signing in inside Onshape's panel (wizard/README-details.md, "Inside Onshape's panel";
// contracts/wizard-front-server.md, "Inside Onshape's panel"): a request answered
// front.not_signed_in shows Connect in place of the step and waits; Connect makes the trip by
// Connect; once it ends signed in the step comes back and the refused requests are made again; a
// blocked window and a failed trip show their sentences with Connect; the loop guard fires after a
// trip, and on a load the Connect page sent here.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { WINDOW_BLOCKED } from '../../onshape/src/onshape-sentences.js';
import { WATCH_MS, createConnectTrip } from '../../onshape/src/open/connect-trip.js';
import { createApi } from '../src/api.js';
import { panelHeaders } from '../src/panel-headers.js';
import { createPanelGroup } from '../src/panel-group.js';
import { createPanelSignIn, panelHome, whoIsSignedInBy } from '../src/panel-home.js';
import { createUserGuard } from '../src/panel-user-guard.js';
import { readPanelContext } from '../../onshape/src/onshape-context.js';
import { FakeClock, settle } from './fakes/clock.js';
import { FakeFrontServer, errorReport, example, steps } from './fakes/front_server.js';
import { FakeKeep } from './fakes/storage.js';

const OWN = 'https://penguinslicer.popcornpenguins.com';
const PANEL_USER = '5f0c2a9e1b7d4c3a8e6f1234';
const ME = example('wizard-front/me.json');
const OTHER_ME = { ...ME, user: { id: 'aaaaaaaaaaaaaaaaaaaaaaaa', name: 'Someone' } };

function page({ cameFromConnect = false, opens = true, keep = new FakeKeep() } = {}) {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  const context = readPanelContext({ search: `?in=onshape&userId=${PANEL_USER}`, ancestorOrigins: [] });
  const lines = [];
  const record = (kind, fields) => lines.push({ kind, ...fields });
  const guard = createUserGuard({ keep, clock, panelUser: PANEL_USER, record });
  const group = createPanelGroup({ keep, clock, company: null, record });
  let api = null;
  const whoIsSignedIn = () => whoIsSignedInBy(api)();
  const small = { closed: false };
  let hearMessage = null;
  const opened = [];
  const connectTrip = createConnectTrip({
    open: (address) => { opened.push(address); return opens ? small : null; },
    listen: (h) => { hearMessage = h; },
    clock, whoIsSignedIn, record, pageId: 'p', origin: OWN,
  });
  const shown = [];
  let cleared = 0;
  const signIn = createPanelSignIn({
    connectTrip, guard, whoIsSignedIn, cameFromConnect,
    show: (spec) => shown.push(spec), clear: () => { cleared += 1; },
  });
  api = createApi({ transport: server.transport, clock, version: 'v', signIn, extraHeaders: panelHeaders({ context, pageId: 'p', guard, group }) });
  const say = (data) => hearMessage({ data, origin: OWN, source: small });
  return { clock, server, api, signIn, shown, cleared: () => cleared, opened, small, say, lines, guard, keep };
}

test('a refusal shows Connect in place of the step with the report\'s sentences, and the request waits', async () => {
  const p = page();
  const report = errorReport('front.not_signed_in');
  p.server.script('GET', '/api/configuration', steps.report(report));
  let answered = false;
  p.api.get('/api/configuration').then(() => { answered = true; });
  await settle();
  assert.equal(p.shown.length, 1);
  assert.deepEqual([p.shown[0].what, p.shown[0].todo, p.shown[0].label, p.shown[0].kind], [report.message, report.remedy, 'Connect', 'info']);
  await p.clock.advance(60_000);
  assert.equal(answered, false);
  assert.equal(p.opened.length, 0, 'nothing opens without the user\'s press');
});

test('Connect makes the trip; signed in, the step comes back and every refused request is made again', async () => {
  const p = page();
  p.server.script('GET', '/api/configuration', steps.report(errorReport('front.not_signed_in')));
  p.server.script('GET', '/api/settings-table', steps.report(errorReport('front.not_signed_in')));
  const first = p.api.get('/api/configuration');
  const second = p.api.get('/api/settings-table');
  await settle();
  assert.equal(p.shown.length, 1, 'one Connect for both');
  p.shown[0].press();
  assert.equal(p.opened.length, 1);
  p.say({ penguinslicer: 'signed_in' });
  assert.equal((await first).ok, true);
  assert.equal((await second).ok, true);
  assert.equal(p.cleared(), 1);
  const asked = p.server.made('GET', '/api/me');
  assert.equal(asked.length, 1);
  assert.equal(asked[0].headers['x-penguinslicer-onshape-user'], undefined, 'the question after a trip names no panel user');
});

test('a blocked window shows its two sentences with Connect', async () => {
  const p = page({ opens: false });
  p.server.script('GET', '/api/configuration', steps.report(errorReport('front.not_signed_in')));
  p.api.get('/api/configuration');
  await settle();
  p.shown[0].press();
  await settle();
  assert.deepEqual([p.shown[1].what, p.shown[1].todo, p.shown[1].label], [WINDOW_BLOCKED.message, WINDOW_BLOCKED.remedy, 'Connect']);
});

test('a failed trip shows the window\'s report with Connect, once the window has closed', async () => {
  const p = page();
  p.server.script('GET', '/api/configuration', steps.report(errorReport('front.not_signed_in')));
  p.server.script('GET', '/api/me', steps.report(errorReport('front.not_signed_in')), steps.report(errorReport('front.not_signed_in')));
  p.api.get('/api/configuration');
  await settle();
  p.shown[0].press();
  const refused = errorReport('front.sign_in_refused');
  p.say({ penguinslicer: 'sign_in_failed', report: refused });
  await settle();
  p.small.closed = true;
  await p.clock.advance(WATCH_MS);
  assert.deepEqual([p.shown.at(-1).what, p.shown.at(-1).kind], [refused.message, 'error']);
});

test('a trip that signs in another user than the panel\'s fires the loop guard: the header is dropped and the request goes on', async () => {
  const p = page();
  p.server.script('GET', '/api/configuration', steps.report(errorReport('front.not_signed_in')));
  p.server.script('GET', '/api/me', steps.answer(200, OTHER_ME));
  const request = p.api.get('/api/configuration');
  await settle();
  assert.equal(p.server.made('GET', '/api/configuration')[0].headers['x-penguinslicer-onshape-user'], PANEL_USER);
  p.shown[0].press();
  p.say({ penguinslicer: 'signed_in' });
  assert.equal((await request).ok, true);
  assert.equal(p.server.made('GET', '/api/configuration')[1].headers['x-penguinslicer-onshape-user'], undefined);
  assert.deepEqual(p.lines.filter((l) => l.kind === 'user_guard').map((l) => l.state), ['fired']);
});

test('a load the Connect page sent here checks the loop guard at its first refusal, without showing Connect', async () => {
  const p = page({ cameFromConnect: true });
  p.server.script('GET', '/api/me', steps.report(errorReport('front.not_signed_in')), steps.answer(200, OTHER_ME));
  const me = await p.api.get('/api/me');
  assert.equal(me.ok, true);
  assert.deepEqual(p.shown, []);
  const asked = p.server.made('GET', '/api/me').map((r) => r.headers['x-penguinslicer-onshape-user']);
  assert.deepEqual(asked, [PANEL_USER, undefined, undefined]);
});

test('the same user after the Connect page: no guard, Connect is shown', async () => {
  const p = page({ cameFromConnect: true });
  p.server.script('GET', '/api/configuration', steps.report(errorReport('front.not_signed_in')));
  p.server.script('GET', '/api/me', steps.answer(200, { ...ME, user: { id: PANEL_USER, name: 'A' } }));
  p.api.get('/api/configuration');
  await settle();
  assert.equal(p.shown.length, 1);
  assert.deepEqual(p.lines.filter((l) => l.kind === 'user_guard'), []);
});

test('the panel\'s home has no Sign out, offers no group, and chooses the group by the document', () => {
  const keep = new FakeKeep();
  const group = createPanelGroup({ keep, clock: new FakeClock(), company: ME.groups[1].id, record: () => {} });
  const home = panelHome({ group, seenMe: () => ME.user.id });
  assert.equal(home.signOut, false);
  assert.equal(home.offersGroups, false);
  assert.equal(home.chooseGroup({ own: null, stored: null, groups: ME.groups }), ME.groups[1].id);
});
