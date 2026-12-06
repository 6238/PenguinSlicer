// The loop guard inside Onshape's panel (contracts/wizard-front-server.md, "Inside Onshape's
// panel", "The loop guard"): straight after a trip by Connect ends signed in as another user than
// the panel context's, the page stops sending that user, keeps the finding thirty days under the
// two ids, uses it on later loads and clears it when another user signs in; each is a line.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { USER_GUARD, USER_GUARD_DAYS, createUserGuard } from '../src/panel-user-guard.js';
import { FakeClock } from './fakes/clock.js';
import { FakeKeep } from './fakes/storage.js';

const PANEL_USER = '5f0c2a9e1b7d4c3a8e6f1234';
const OTHER = 'aaaaaaaaaaaaaaaaaaaaaaaa';
const DAY = 24 * 3600 * 1000;

function load(keep, clock, panelUser = PANEL_USER) {
  const lines = [];
  const guard = createUserGuard({ keep, clock, panelUser, record: (kind, fields) => lines.push({ kind, ...fields }) });
  return { guard, lines };
}

test('without a finding the panel\'s user is sent; without a panel user nothing is', () => {
  const keep = new FakeKeep();
  const clock = new FakeClock();
  assert.equal(load(keep, clock).guard.headerUser(), PANEL_USER);
  assert.equal(load(keep, clock, null).guard.headerUser(), null);
});

test('it fires once when the signed-in user is not the panel\'s, letter case set aside, and stops the header', () => {
  const keep = new FakeKeep();
  const clock = new FakeClock();
  const { guard, lines } = load(keep, clock);
  assert.equal(guard.afterConnect(PANEL_USER.toUpperCase()), false, 'the same user, another case');
  assert.equal(guard.afterConnect(OTHER), true);
  assert.equal(guard.headerUser(), null);
  assert.deepEqual(lines, [{
    kind: 'user_guard', state: 'fired',
    panel_user: { length: 24, classes: ['digit', 'lower'], unfilled: false },
    user: { length: 24, classes: ['lower'], unfilled: false },
  }]);
  assert.equal(guard.afterConnect(OTHER), false, 'fired once');
  assert.equal(lines.length, 1);
});

test('the finding is kept thirty days for the pair, and a later load uses it, once a load', async () => {
  const keep = new FakeKeep();
  const clock = new FakeClock();
  load(keep, clock).guard.afterConnect(OTHER);
  assert.deepEqual(Object.keys(keep.get(USER_GUARD)), [PANEL_USER]);
  await clock.advance(USER_GUARD_DAYS * DAY - 1);
  const later = load(keep, clock);
  assert.equal(later.guard.headerUser(), null);
  assert.equal(later.guard.headerUser(), null);
  assert.deepEqual(later.lines.map((l) => l.state), ['used']);
  assert.equal(later.guard.signedInAs(), OTHER);
  await clock.advance(1);
  assert.equal(load(keep, clock).guard.headerUser(), PANEL_USER, 'thirty days on, it is gone');
  assert.equal(load(keep, clock, OTHER).guard.headerUser(), OTHER, 'another panel user has no finding');
});

test('a load whose signed-in user is another than the finding\'s clears it and sends the header again', () => {
  const keep = new FakeKeep();
  const clock = new FakeClock();
  load(keep, clock).guard.afterConnect(OTHER);
  const later = load(keep, clock);
  later.guard.headerUser();
  later.guard.seen('bbbbbbbbbbbbbbbbbbbbbbbb');
  assert.deepEqual(later.lines.map((l) => l.state), ['used', 'cleared']);
  assert.equal(later.guard.headerUser(), PANEL_USER);
  assert.equal(keep.get(USER_GUARD), null);
  const same = load(keep, clock);
  same.guard.afterConnect(OTHER);
  same.guard.seen(OTHER);
  assert.deepEqual(same.lines.map((l) => l.state), ['fired'], 'the finding\'s own user keeps it');
});
