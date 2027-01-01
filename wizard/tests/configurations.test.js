// The user's configurations as every menu reads them (src/configurations.js): from the front
// server of now and of before, one configuration's part of the list over every one, and the
// headings in the front server's order.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { byConfiguration, configurationName, configurationsOf, printersOf, severalConfigurations } from '../src/configurations.js';
import { example } from './fakes/front_server.js';

const ONLY_ME = { id: '5f0c2a9e1b7d4c3a8e6f1234', name: 'Only me' };
const GROUP = { id: '61a9c0d2e4b7f80012345678', name: '6238 (Popcorn Penguins)' };

test('the configurations of the answer, or the Onshape groups of a front server of before', () => {
  const me = { user: {}, groups: [GROUP], configurations: [ONLY_ME, GROUP] };
  assert.deepEqual(configurationsOf(me), [ONLY_ME, GROUP]);
  assert.deepEqual(configurationsOf({ user: {}, groups: [GROUP] }), [GROUP]);
  assert.equal(configurationName([ONLY_ME, GROUP], GROUP.id), GROUP.name);
  assert.equal(configurationName([ONLY_ME], GROUP.id), null);
  assert.equal(severalConfigurations([ONLY_ME]), false);
  assert.equal(severalConfigurations([ONLY_ME, GROUP]), true);
});

test('one configuration\'s printers out of the list over every one; a list that names none is of the one asked', () => {
  const before = example('wizard-front/printers.json');
  assert.deepEqual(printersOf(before, GROUP.id, GROUP.id), before);
  assert.deepEqual(printersOf(before, ONLY_ME.id, GROUP.id).printers, []);
  const all = { ...before, connectors: before.connectors.map((c, i) => ({ ...c, configuration: i ? GROUP.id : ONLY_ME.id })) };
  assert.deepEqual(printersOf(all, ONLY_ME.id).connectors.map((c) => c.id), [before.connectors[0].id]);
  assert.equal(printersOf(null, GROUP.id), null);
});

test('the headings keep the configurations\' order and leave out an empty one', () => {
  const printers = [{ id: 'a', configuration: GROUP.id }, { id: 'b', configuration: ONLY_ME.id }, { id: 'c', configuration: GROUP.id }];
  const other = { id: '6202bb11c0ffee0098765432', name: 'FRC 1678' };
  assert.deepEqual(byConfiguration([ONLY_ME, other, GROUP], printers).map((h) => [h.name, h.items.map((p) => p.id)]),
    [['Only me', ['b']], ['6238 (Popcorn Penguins)', ['a', 'c']]]);
});
