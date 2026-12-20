// The configuration area's seams for stage 3 (src/config/area.js, src/config/sections.js; unit 3A):
// sections made from the configuration (one for each filament) listed at their provider's place
// between Printers, Add a filament and History; a section no longer listed opening the first in its
// place; and a profile's advanced settings putting its own groups in the list's place (host.groups),
// the band's second row then holding the way back and the menu of those groups. On Node, with the
// fake document (tests/fakes/dom.js); the browser suite draws the same in Chromium.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createConfigArea } from '../src/config/area.js';
import {
  FILAMENT_SCREENS, STAGE_3_SECTIONS, createSectionRegistry, filamentIdOf, filamentSectionId,
} from '../src/config/sections.js';
import { createStore } from '../src/state.js';
import { AREA_GROUPS, AREA_GROUPS_NAMED, AREA_SECTIONS } from '../src/sentences/config-sentences.js';
import { installDocument } from './fakes/dom.js';
import { builtInDefaultAnswer } from './fakes/front_server.js';

const answerOf = (filaments) => {
  const answer = builtInDefaultAnswer('6238 (Popcorn Penguins)');
  return { ...answer, configuration: { ...answer.configuration, filaments: filaments ?? answer.configuration.filaments } };
};

function setUp({ answer = answerOf() } = {}) {
  const { doc } = installDocument();
  const root = doc.createElement('div');
  const store = createStore();
  store.set({ group: 'g-1' });
  const reads = { answer };
  const api = { get: async () => ({ ok: true, status: 200, body: reads.answer }) };
  const chosen = [];
  const registry = createSectionRegistry();
  registry.register({ id: 'printers', label: 'Printers', first: 'list', screens: { list: (h) => h.title('Printers') } });
  registry.registerEach({
    id: STAGE_3_SECTIONS.filaments,
    sections: (read) => (read ? read.configuration.filaments.map((f, i) => ({
      id: filamentSectionId(f.id), label: f.name, ...(i === 0 ? { heading: 'Filaments' } : {}), first: FILAMENT_SCREENS.section,
      screens: {
        [FILAMENT_SCREENS.section]: (h) => { h.body().append(doc.createElement('p')); },
        [FILAMENT_SCREENS.profileAdvanced]: (h, params) => {
          h.back(params.profile, () => h.open(filamentSectionId(f.id), FILAMENT_SCREENS.profile));
          const draw = (current) => h.groups({
            label: AREA_GROUPS,
            items: [{ heading: 'Print settings' }, { id: 'print:Quality', label: 'Quality', count: 2 }, { id: 'print:Strength', label: 'Strength' }],
            current,
            choose: (id) => { chosen.push(id); draw(id); },
          });
          draw('print:Quality');
        },
        [FILAMENT_SCREENS.profile]: (h) => h.title('Structural', 'Profile of PETG'),
      },
    })) : []),
  });
  registry.register({ id: STAGE_3_SECTIONS.addFilament, label: 'Add a filament', add: true, first: 'search', screens: { search: () => {} } });
  registry.register({ id: STAGE_3_SECTIONS.history, label: 'History', apart: true, first: 'entries', screens: { entries: () => {} } });
  const area = createConfigArea({ root, registry, store, api, clock: { now: () => 0 }, storage: null, panel: null, extend: {} });
  const $ = (selector) => root.querySelector(selector);
  return { area, reads, chosen, $, registry };
}

// What a list of sections shows: each heading and line, and each button by its section or group.
const shown = (into) => into.children.map((c) => {
  if (c.className.endsWith('-lab')) return `[${c.textContent}]`;
  if (c.className.endsWith('-sep')) return '---';
  return c.dataset.section ?? `group ${c.dataset.group}${c.className.includes(' on') ? ' (on)' : ''}`;
});

test('the filaments\' sections stand at their provider\'s place, under their heading, between Printers and Add a filament', async () => {
  const { area, $ } = setUp();
  await area.open();
  assert.deepEqual(shown($('#cfg-nav')), [
    'printers', '[Filaments]', 'filament_dgflex', 'filament_dpetg', 'filament_dpla', 'add_filament', '---', 'history',
  ]);
  assert.equal($('#cfg-nav').getAttribute('aria-label'), AREA_SECTIONS);
});

test('a filament\'s section is opened by its id, and one no longer listed opens the first section in its place', async () => {
  const { area, $, reads } = setUp();
  await area.open(filamentSectionId('dpetg'));
  assert.equal($('#cfg-nav').children.find((c) => c.dataset.section === 'filament_dpetg').getAttribute('aria-current'), 'page');
  reads.answer = answerOf(answerOf().configuration.filaments.filter((f) => f.id !== 'dpla'));
  area.close();
  await area.open(filamentSectionId('dpla'));
  assert.equal($('#cfg-nav').children.find((c) => c.dataset.section === 'printers').getAttribute('aria-current'), 'page');
  assert.equal(shown($('#cfg-nav')).includes('filament_dpla'), false);
});

test('a profile\'s advanced settings put their groups in the list\'s place and the band\'s menu, and leaving puts the sections back', async () => {
  const { area, $, chosen } = setUp();
  await area.open(filamentSectionId('dpetg'), FILAMENT_SCREENS.profileAdvanced, { profile: 'Structural' });
  assert.deepEqual(shown($('#cfg-nav')), ['[Print settings]', 'group print:Quality (on)', 'group print:Strength']);
  assert.equal($('#cfg-nav').getAttribute('aria-label'), AREA_GROUPS);
  const line = $('#cfg-line').children;
  assert.equal(line[0].className, 'cfg-b cfg-back');
  assert.equal(line[1].getAttribute('aria-label'), AREA_GROUPS_NAMED('Quality'));
  line[1].click();
  assert.equal($('#cfg-menu').hidden, false, 'the band\'s menu opens on its button below 480 px');
  assert.deepEqual(shown($('#cfg-menu')), ['[Print settings]', 'group print:Quality (on)', 'group print:Strength']);
  $('#cfg-menu').children[2].click();
  assert.deepEqual(chosen, ['print:Strength']);
  assert.equal($('#cfg-menu').hidden, true);
  assert.deepEqual(shown($('#cfg-nav')), ['[Print settings]', 'group print:Quality', 'group print:Strength (on)']);
  assert.equal($('#cfg-nav').children[1].children[1].textContent, '2', 'a group\'s count beside its name');
  line[0].click();
  assert.equal(shown($('#cfg-nav'))[0], 'printers');
  assert.equal($('#cfg-nav').getAttribute('aria-label'), AREA_SECTIONS);
});

test('a filament\'s section id holds its configuration id, and back', () => {
  assert.equal(filamentSectionId('k3v9q2ma'), 'filament_k3v9q2ma');
  assert.equal(filamentIdOf('filament_k3v9q2ma'), 'k3v9q2ma');
  assert.equal(filamentIdOf('printers'), null);
});

test('the registry refuses a provider of no id or no sections, one of a taken id, and two sections of one id', () => {
  const registry = createSectionRegistry();
  registry.register({ id: 'printers', label: 'Printers', first: 'list', screens: { list: () => {} } });
  assert.throws(() => registry.registerEach({ sections: () => [] }), /id/);
  assert.throws(() => registry.registerEach({ id: 'filaments' }), /sections/);
  assert.throws(() => registry.registerEach({ id: 'printers', sections: () => [] }), /registered already/);
  registry.registerEach({ id: 'filaments', sections: () => [{ id: 'printers', label: 'P', first: 'a', screens: { a: () => {} } }] });
  assert.throws(() => registry.sections(null), /two sections of the id printers/);
});
