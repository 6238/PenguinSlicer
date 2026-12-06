// The group inside Onshape's panel (contracts/wizard-front-server.md, "Inside Onshape's panel",
// "The group follows the document"; the design's "The group"): the company when the user is in
// it, else the group a tab would open in, chosen before the stored plate is taken up; the
// 24-hour memory that the user is not in that company; the line group_chosen.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { NOT_IN_COMPANY, NOT_IN_COMPANY_H, createPanelGroup } from '../src/panel-group.js';
import { createStorage } from '../src/storage.js';
import { FakeClock } from './fakes/clock.js';
import { example } from './fakes/front_server.js';
import { FakeKeep, FakeLocks, FakeRecords, FakeTab } from './fakes/storage.js';

const ME = example('wizard-front/me.json');
const [FIRST, SECOND] = ME.groups;
const USER = ME.user.id;
const H = 3600 * 1000;

function make({ keep = new FakeKeep(), clock = new FakeClock(), company = SECOND.id, expected = USER } = {}) {
  const lines = [];
  const group = createPanelGroup({ keep, clock, company, expectedUser: () => expected, record: (kind, fields) => lines.push({ kind, ...fields }) });
  return { group, lines, keep, clock };
}

test('the company among the user\'s groups is the current group, whatever a tab would choose', () => {
  const { group, lines } = make();
  assert.equal(group.companyHeader(), SECOND.id);
  assert.equal(group.choose({ own: FIRST.id, stored: FIRST.id, groups: ME.groups, user: USER }), SECOND.id);
  assert.deepEqual(lines, [{ kind: 'group_chosen', how: 'company' }]);
});

test('a company the user is not in: the group a tab would open in, and remembered for 24 hours', async () => {
  const { group, lines, keep, clock } = make({ company: '0123456789abcdef01234567' });
  assert.equal(group.companyHeader(), '0123456789abcdef01234567');
  assert.equal(group.choose({ own: null, stored: SECOND.id, groups: ME.groups, user: USER }), SECOND.id);
  assert.equal(group.choose({ own: FIRST.id, stored: SECOND.id, groups: ME.groups, user: USER }), FIRST.id, 'the tab\'s own plate first');
  assert.deepEqual(lines, [{ kind: 'group_chosen', how: 'not_in_company' }], 'one line a load');

  const next = make({ keep, clock, company: '0123456789abcdef01234567' });
  assert.equal(next.group.companyHeader(), null, 'not named again for 24 hours');
  next.group.choose({ own: null, stored: null, groups: ME.groups, user: USER });
  assert.deepEqual(next.lines, [{ kind: 'group_chosen', how: 'remembered' }]);
  await clock.advance(NOT_IN_COMPANY_H * H);
  assert.equal(make({ keep, clock, company: '0123456789abcdef01234567' }).group.companyHeader(), '0123456789abcdef01234567');
});

test('the memory is the user\'s: another user, or another company, is named again', () => {
  const keep = new FakeKeep();
  const clock = new FakeClock();
  const first = make({ keep, clock, company: '0123456789abcdef01234567' }).group;
  first.companyHeader();
  first.choose({ own: null, stored: null, groups: ME.groups, user: USER });
  assert.equal(make({ keep, clock, company: '0123456789abcdef01234567', expected: 'cccccccccccccccccccccccc' }).group.companyHeader(), '0123456789abcdef01234567');
  assert.equal(make({ keep, clock, company: SECOND.id }).group.companyHeader(), SECOND.id);
  assert.ok(keep.get(NOT_IN_COMPANY));
});

test('no company in the panel context: the group a tab would open in, never remembered', () => {
  const { group, lines, keep } = make({ company: null });
  assert.equal(group.companyHeader(), null);
  assert.equal(group.choose({ own: null, stored: null, groups: ME.groups, user: USER }), FIRST.id);
  assert.deepEqual(lines, [{ kind: 'group_chosen', how: 'no_company' }]);
  assert.equal(keep.get(NOT_IN_COMPANY), null);
});

test('chosen before the stored plate is taken up: a plate of another group is not shown', async () => {
  const records = new FakeRecords();
  const locks = new FakeLocks();
  const clock = new FakeClock();
  let n = 0;
  const open = (tab) => createStorage({ openRecords: () => records.open(), locks: locks.forTab(tab), tab: new FakeTab(), clock, newId: () => `plate-${(n += 1)}`, report: () => {} });
  const inTab = open('A');
  await inTab.begin({ user: USER, groups: ME.groups });
  await inTab.update({ step: 'layout' });
  locks.closeTab('A');
  const { group } = make();
  const begun = await open('B').begin({ user: USER, groups: ME.groups, choose: (seen) => group.choose(seen) });
  assert.equal(begun.group, SECOND.id);
  assert.notEqual(begun.plate.plate_id, 'plate-1', 'the first group\'s plate stays where it is');
});
