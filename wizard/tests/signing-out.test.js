// Sign out (src/signing-out.js; wizard/README-details.md, "Sign-out"): POST /api/signout with the
// wizard's mark, every write of the browser's storage done, then the signed-out page; a refusal
// shown, with nothing left; one sign-out at a time. On the fake front server, which checks the mark.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { SIGNED_OUT_PAGE, createSignOut } from '../src/signing-out.js';
import { createSignInTrip } from '../src/signing-in.js';
import { FakeClock, settle } from './fakes/clock.js';
import { FakeFrontServer, errorReport, steps } from './fakes/front_server.js';

function page() {
  const server = new FakeFrontServer();
  const clock = new FakeClock();
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => 'g', random: () => 0.5 });
  const went = [];
  const notices = [];
  let writesDone = null;
  const storage = { written: () => new Promise((resolve) => { writesDone = resolve; }) };
  const signOut = createSignOut({ api, storage, go: (a) => went.push(a), notify: (n) => notices.push(n) });
  return { server, signOut, went, notices, finishWrites: () => writesDone && writesDone() };
}

test('Sign out ends the sign-in with the mark and no group, waits for the storage, then goes to the signed-out page', async () => {
  const p = page();
  const done = p.signOut();
  await settle();
  const [request] = p.server.made('POST', '/api/signout');
  assert.equal(request.headers['x-penguinslicer-wizard'], '1');
  assert.equal(request.headers['x-penguinslicer-group'], undefined, 'it acts for no group');
  assert.deepEqual(p.went, [], 'not before every write asked so far is done');
  p.finishWrites();
  assert.equal(await done, true);
  assert.deepEqual(p.went, [SIGNED_OUT_PAGE]);
  assert.equal(SIGNED_OUT_PAGE, '/signed-out');
});

test('a refused sign-out is shown, the page stays, and Sign out can be pressed again', async () => {
  const p = page();
  const refusal = errorReport('front.bad_request');
  p.server.script('POST', '/api/signout', steps.report(refusal));
  assert.equal(await p.signOut(), false);
  assert.deepEqual(p.went, []);
  assert.deepEqual(p.notices.map((n) => [n.kind, n.what, n.todo]), [['error', refusal.message, refusal.remedy]]);
  const again = p.signOut();
  await settle();
  p.finishWrites();
  assert.equal(await again, true);
  assert.deepEqual(p.went, [SIGNED_OUT_PAGE]);
});

function withSignIn() {
  const server = new FakeFrontServer();
  const clock = new FakeClock();
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => 'g', random: () => 0.5 });
  const kept = new Map();
  const trips = [];
  const signIn = createSignInTrip({
    tab: { get: (k) => kept.get(k) || '', set: (k, v) => kept.set(k, v) }, clock,
    here: () => '/', trip: (path) => trips.push(path),
  });
  const went = [];
  const signOut = createSignOut({ api, storage: { written: async () => {} }, go: (a) => went.push(a),
    notify: () => {}, signIn });
  return { server, signIn, signOut, trips, went };
}

test('a request answered not signed in while the page signs out makes no trip', async () => {
  // Found by the joined suite: the printer's status, asked as the cookie was removed, was
  // answered front.not_signed_in, and its trip cut the leaving short and signed the user back in.
  const p = withSignIn();
  p.server.script('POST', '/api/signout', steps.hold());
  const done = p.signOut();
  await settle();
  assert.equal(p.signIn.refused(errorReport('front.not_signed_in')), true, 'the request waits for nothing');
  assert.deepEqual(p.trips, []);
  p.server.made('POST', '/api/signout')[0].held.release();
  assert.equal(await done, true);
  assert.deepEqual(p.trips, []);
  assert.deepEqual(p.went, [SIGNED_OUT_PAGE]);
});

test('after a refused sign-out the page stays, and a later not signed in makes the trip', async () => {
  const p = withSignIn();
  p.server.script('POST', '/api/signout', steps.report(errorReport('front.bad_request')));
  assert.equal(await p.signOut(), false);
  assert.equal(p.signIn.refused(errorReport('front.not_signed_in')), true);
  assert.deepEqual(p.trips, ['/']);
});

test('a second press while the first is under way sends nothing more', async () => {
  const p = page();
  p.server.script('POST', '/api/signout', steps.hold());
  p.signOut();
  assert.equal(await p.signOut(), false);
  await settle();
  assert.equal(p.server.made('POST', '/api/signout').length, 1);
});
