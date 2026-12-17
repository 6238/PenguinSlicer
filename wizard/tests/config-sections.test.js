// The configuration area's section interface (src/config/sections.js): the registry, the check of
// a section's shape, the Printers section registered, and the fake host standing for the frame's
// host with every method the interface names.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { HOST_METHODS, checkSection, createSectionRegistry } from '../src/config/sections.js';
import { createPrintersSection } from '../src/config/printers/section.js';
import { createConfigArea } from '../src/config/area.js';
import { FAKE_HOST_METHODS, FakeConfigHost } from './fakes/config-host.js';

const section = (more = {}) => ({ id: 'made_up', label: 'Made up', first: 'one', screens: { one: () => {} }, ...more });

test('a section is checked: its id, its label, its screens and the screen it opens on', () => {
  assert.doesNotThrow(() => checkSection(section()));
  assert.throws(() => checkSection(null), /object/);
  assert.throws(() => checkSection(section({ id: 'Made-Up' })), /id/);
  assert.throws(() => checkSection(section({ label: ' ' })), /label/);
  assert.throws(() => checkSection(section({ screens: null })), /screens/);
  assert.throws(() => checkSection(section({ screens: { one: 'x' } })), /not a function/);
  assert.throws(() => checkSection(section({ first: 'two' })), /opens on no screen/);
});

test('the registry keeps the sections in the order registered and refuses a second of one id', () => {
  const registry = createSectionRegistry();
  registry.register(createPrintersSection({}));
  registry.register(section());
  assert.deepEqual(registry.sections().map((s) => s.id), ['printers', 'made_up']);
  assert.equal(registry.section('printers').label, 'Printers');
  assert.equal(registry.section('nothing'), null);
  assert.throws(() => registry.register(section()), /registered already/);
});

test('the Printers section draws its first screen in a host', () => {
  const host = new FakeConfigHost();
  const printers = createPrintersSection({});
  host.draw(printers);
  assert.equal(host.titleText, 'Printers');
});

test('the fake host has every method the interface names, and plays the foot and the confirmation', async () => {
  assert.deepEqual(FAKE_HOST_METHODS, HOST_METHODS);
  const host = new FakeConfigHost();
  let saved = 0;
  let dirty = false;
  let reverted = 0;
  let removed = 0;
  const screen = section({
    screens: {
      one: (h) => {
        h.title('One', 'Its line');
        h.back('Printers', () => h.open('printers', 'list'));
        h.form({ dirty: () => dirty, valid: () => true, save: async () => { saved += 1; return true; }, revert: () => { reverted += 1; } });
        h.confirm({ question: 'Remove it?', line: null, yes: 'Remove', no: 'Keep', onYes: () => { removed += 1; } });
      },
    },
  });
  host.draw(screen);
  assert.equal(await host.pressSave(), false, 'Save stays grey until the form is dirty');
  dirty = true;
  assert.equal(await host.pressSave(), true);
  host.pressRevert();
  host.pressBack();
  host.answer(true);
  assert.deepEqual([saved, reverted, removed], [1, 1, 1]);
  assert.deepEqual(host.opened, [{ section: 'printers', screen: 'list', params: {} }]);
  assert.equal(host.line, 'Its line');
});

test('the area is a stub until 2W1 builds it: never open', () => {
  const area = createConfigArea({});
  area.open('printers');
  assert.equal(area.isOpen(), false);
});
