// The configuration area's seams for stage 3 (src/config/area.js, src/config/sections.js; unit 3A):
// sections made from the configuration (one for each filament) listed at their provider's place
// between Printers, Add a filament and History; a section no longer listed opening the first in its
// place; and a profile's advanced settings putting its own groups in the list's place (host.groups),
// the band's second row then holding the way back and the menu of those groups. On Node, with the
// fake document (tests/fakes/dom.js); the browser suite draws the same in Chromium.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createConfigArea, kindParts } from '../src/config/area.js';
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
  const api = { forConfiguration() { return this; }, get: async () => ({ ok: true, status: 200, body: reads.answer }) };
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
        [FILAMENT_SCREENS.profile]: (h, params) => h.title('Structural', 'Profile of PETG', params.named ? { names: ['PETG'] } : undefined),
      },
    })) : []),
  });
  registry.register({ id: STAGE_3_SECTIONS.addFilament, label: 'Add a filament', add: true, first: 'search', screens: { search: () => {} } });
  registry.register({ id: STAGE_3_SECTIONS.history, label: 'History', apart: true, first: 'entries', screens: { entries: () => {} } });
  const area = createConfigArea({ root, registry, store, api, clock: { now: () => 0 }, storage: null, panel: null, extend: {} });
  const $ = (selector) => root.querySelector(selector);
  return { area, reads, chosen, $, registry, store };
}

// The area tells the store which screen it draws (the documentation's details, "Which help text"),
// so the help overlay picks that screen's help text.
test('the area keeps configScreen in the store: the screen it draws, and null once closed', async () => {
  const { area, store, $ } = setUp();
  assert.equal(store.get().configScreen, null);
  await area.open(filamentSectionId('dpetg'), FILAMENT_SCREENS.profile, { profile: 'Structural' });
  assert.deepEqual(store.get().configScreen, { section: 'filament_dpetg', screen: 'profile' });
  $('#cfg-nav').children.find((c) => c.dataset.section === 'history').click();
  assert.deepEqual(store.get().configScreen, { section: 'history', screen: 'entries' });
  area.close();
  assert.equal(store.get().configScreen, null);
});

test('before the configuration is read, configScreen names the first section\'s screen it opens on', async () => {
  const { area, store } = setUp();
  const opening = area.open();
  assert.deepEqual(store.get().configScreen, { section: 'printers', screen: 'list' });
  await opening;
  assert.deepEqual(store.get().configScreen, { section: 'printers', screen: 'list' });
});

test('a section chosen before the configuration is read stays when the answer comes, and is drawn from it', async () => {
  const { area, store, $ } = setUp();
  const opening = area.open();
  $('#cfg-nav').children.find((c) => c.dataset.section === 'history').click();
  await opening;
  assert.deepEqual(store.get().configScreen, { section: 'history', screen: 'entries' });
  const on = $('#cfg-nav').children.filter((c) => c.getAttribute('aria-current'));
  assert.deepEqual(on.map((c) => c.dataset.section), ['history']);
  assert.ok($('#cfg-nav').children.some((c) => c.dataset.section === filamentSectionId('dpetg')), 'the list follows the answer');
});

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

// A screen with changes not saved whose back button keeps the form (a profile's advanced settings,
// unit 3J): the back calls its open with {kept: true} and asks nothing; a plain back asks.
function setUpKeeping() {
  const { doc } = installDocument();
  const root = doc.createElement('div');
  const store = createStore();
  store.set({ group: 'g-1' });
  const api = { forConfiguration() { return this; }, get: async () => ({ ok: true, status: 200, body: answerOf() }) };
  const backs = [];
  const registry = createSectionRegistry();
  const form = { dirty: () => true, valid: () => true, save: async () => true, revert() {} };
  const screen = (keep) => (h) => {
    h.title('Advanced settings', 'Profile Structural of PETG');
    h.form(form);
    h.back('Structural', (how) => backs.push(how ?? null), keep ? { keep: true } : undefined);
  };
  registry.register({ id: 'printers', label: 'Printers', first: 'keeping', screens: { keeping: screen(true), plain: screen(false) } });
  const area = createConfigArea({ root, registry, store, api, clock: { now: () => 0 }, storage: null, panel: null, extend: {} });
  return { area, backs, root };
}

test('a back button that keeps the form opens its way back with {kept: true} and asks nothing, a plain one asks', async () => {
  const { area, backs, root } = setUpKeeping();
  // the column's first child is the place of the question (area.js)
  const askPlace = () => root.querySelector('#cfg-body').children[0].children[0];
  const leave = () => askPlace().children[0].children[1].children.find((b) => b.dataset.ask === 'leave').click();
  await area.open('printers', 'keeping');
  root.querySelector('#cfg-head').children[0].click();
  assert.deepEqual(backs, [{ kept: true }]);
  assert.equal(askPlace().children.length, 0, 'no question about changes not saved');
  await area.open('printers', 'plain');
  leave();
  backs.length = 0;
  root.querySelector('#cfg-head').children[0].click();
  assert.deepEqual(backs, [], 'the plain back waits for the answer');
  assert.equal(askPlace().children.length, 1);
  leave();
  assert.deepEqual(backs, [null]);
});

test('a screen\'s own move (a profile\'s row, Add a profile) with a change typed asks before leaving, and keeps the screen until the answer', async () => {
  const { doc } = installDocument();
  const root = doc.createElement('div');
  const store = createStore();
  store.set({ group: 'g-1' });
  const api = { forConfiguration() { return this; }, get: async () => ({ ok: true, status: 200, body: answerOf() }) };
  const registry = createSectionRegistry();
  const opened = [];
  let row = null;
  const form = { name: 'PETG', dirty: () => true, valid: () => true, save: async () => true, revert() {} };
  registry.register({
    id: 'printers', label: 'Printers', first: 'filament', screens: {
      filament: (h) => {
        h.title('PETG');
        h.form(form);
        row = doc.createElement('button');
        row.addEventListener('click', () => h.open('printers', 'profile'));
        h.body().append(row);
      },
      profile: (h) => { opened.push('profile'); h.title('Structural'); },
    },
  });
  const area = createConfigArea({ root, registry, store, api, clock: { now: () => 0 }, storage: null, panel: null, extend: {} });
  const askPlace = () => root.querySelector('#cfg-body').children[0].children[0];
  await area.open('printers', 'filament');
  const drawn = row;
  drawn.click();
  assert.deepEqual(opened, [], 'the move waits for the answer');
  assert.equal(askPlace().children.length, 1, 'the leaving question');
  assert.equal(askPlace().children[0].children[0].textContent, 'PETG has changes that are not saved.');
  assert.equal(row, drawn, 'the screen is kept, not drawn again');
  askPlace().children[0].children[1].children.find((b) => b.dataset.ask === 'leave').click();
  assert.deepEqual(opened, ['profile']);
});

test('after a save refused for another user\'s save, the list of sections shows the newer read at once', async () => {
  const { doc } = installDocument();
  const root = doc.createElement('div');
  const store = createStore();
  store.set({ group: 'g-1' });
  const first = answerOf();
  const pla = first.configuration.filaments.find((f) => f.id === 'dpla');
  const newer = { ...answerOf([...first.configuration.filaments, { ...structuredClone(pla), id: 'zz9new01', name: 'Zinc PLA' }]), revision: 'r2' };
  let answer = first;
  const api = {
    forConfiguration() { return this; },
    get: async () => ({ ok: true, status: 200, body: answer }),
    put: async () => { answer = newer; return { ok: false, status: 409, report: { code: 'front.configuration_changed', message: 'm', remedy: 'r', retryable: false, detail: 'd' } }; },
  };
  const registry = createSectionRegistry();
  let host = null;
  registry.registerEach({
    id: STAGE_3_SECTIONS.filaments,
    sections: (read) => (read ? read.configuration.filaments.map((f) => ({ id: filamentSectionId(f.id), label: f.name, first: 'section', screens: { section: (h) => { host = h; } } })) : []),
  });
  const area = createConfigArea({ root, registry, store, api, clock: { now: () => 0 }, storage: null, panel: null, extend: {} });
  const nav = () => root.querySelector('#cfg-nav').children.map((c) => c.dataset.section);
  await area.open(filamentSectionId('dpetg'));
  assert.equal(nav().includes('filament_zz9new01'), false);
  const saved = await host.context.configuration.save({ apply: (d) => d, line: { what: 'filament', how: 'renamed', name: 'A', old_name: 'B' } });
  assert.equal(saved, false);
  assert.ok(nav().includes('filament_zz9new01'), JSON.stringify(nav()));
});

test('the line under a title sets the names it is given apart, as the mockup\'s kindLine does', async () => {
  assert.deepEqual(kindParts('Profile of PETG', ['PETG']), [{ text: 'Profile of ', name: false }, { text: 'PETG', name: true }]);
  assert.deepEqual(kindParts('Profile Structural of Structural PETG', ['Structural', 'Structural PETG']),
    [{ text: 'Profile ', name: false }, { text: 'Structural', name: true }, { text: ' of ', name: false }, { text: 'Structural PETG', name: true }], 'each after the one before');
  assert.deepEqual(kindParts('Profile of PETG', ['PLA']), [{ text: 'Profile of PETG', name: false }], 'a name not found stays text');
  assert.deepEqual(kindParts('Profile of PETG'), [{ text: 'Profile of PETG', name: false }]);
  const { area, $ } = setUp();
  await area.open(filamentSectionId('dpetg'), FILAMENT_SCREENS.profile);
  const kind = $('#cfg-body').children[0].children[2];
  assert.equal(kind.children.length, 1, 'a line given no names is one text');
  assert.equal(kind.children[0].textContent, 'Profile of PETG');
  area.close();
  await area.open(filamentSectionId('dpetg'), FILAMENT_SCREENS.profile, { named: true });
  const named = $('#cfg-body').children[0].children[2];
  assert.deepEqual(named.children.map((c) => [c.tagName ?? 'text', c.textContent]), [['text', 'Profile of '], ['B', 'PETG']]);
});

test('configuration.reload() reads the configuration again, drawing nothing, and the next save is based on it', async () => {
  const { doc } = installDocument();
  const root = doc.createElement('div');
  const store = createStore();
  store.set({ group: 'g-1' });
  let answer = { ...answerOf(), revision: 'r1' };
  const puts = [];
  const api = {
    forConfiguration() { return this; },
    get: async () => ({ ok: true, status: 200, body: answer }),
    put: async (path, { json }) => { puts.push(json.based_on); return { ok: true, status: 200, body: { revision: 'r3' } }; },
  };
  let host = null;
  let draws = 0;
  const registry = createSectionRegistry();
  registry.register({ id: 'printers', label: 'Printers', first: 'list', screens: { list: (h) => { host = h; draws += 1; } } });
  const area = createConfigArea({ root, registry, store, api, clock: { now: () => 0 }, storage: null, panel: null, extend: {} });
  await area.open();
  answer = { ...answerOf(), revision: 'r2' };
  const got = await host.context.configuration.reload();
  assert.equal(got.ok, true);
  assert.equal(host.context.configuration.current().revision, 'r2');
  assert.equal(draws, 1, 'the screen is not drawn again');
  await host.context.configuration.save({ apply: (d) => d, line: { what: 'section', how: 'changed', name: 'Printers' } });
  assert.deepEqual(puts, ['r2']);
});

test('a conflict whose newer read leaves the form refused offers no Save again: the task\'s own button, off', async () => {
  const { doc } = installDocument();
  const root = doc.createElement('div');
  const store = createStore();
  store.set({ group: 'g-1' });
  let answer = { ...answerOf(), revision: 'r1' };
  const api = {
    forConfiguration() { return this; },
    get: async () => ({ ok: true, status: 200, body: answer }),
    put: async () => {
      answer = { ...answerOf(), revision: 'r2', differences: { format: 2, saved: { save: 'x'.repeat(20), by: { name: 'Sam Rivera' }, at: '2026-12-16T22:50:00Z' } } };
      return { ok: false, status: 409, report: { code: 'front.configuration_changed', message: 'm', remedy: 'r' } };
    },
  };
  let host = null;
  const registry = createSectionRegistry();
  registry.register({
    id: 'printers', label: 'Printers', first: 'task', screens: {
      task: (h) => {
        host = h;
        h.title(null, 'Filaments from the catalog');
        h.form({
          task: 'Add a filament', button: 'Add', dirty: () => true,
          // as Add a filament: within 20 filaments on the read as it is now
          valid: () => h.context.configuration.current().revision === 'r1',
          buttonOff: () => 'The configuration holds at most 20 filaments.',
          revert() {},
          save: () => h.context.configuration.save({ apply: (d) => d, line: { what: 'section', how: 'changed', name: 'Filaments' } }),
        });
      },
    },
  });
  const area = createConfigArea({ root, registry, store, api, clock: { now: () => Date.parse('2026-12-16T23:00:00Z') }, storage: null, panel: null, extend: {} });
  await area.open();
  const column = root.querySelector('#cfg-body').children[0];
  const footRow = () => column.children[5].children[0];
  footRow().children[0].click();
  for (let i = 0; i < 5; i += 1) await new Promise((resolve) => setImmediate(resolve));
  assert.equal(host.context.configuration.current().revision, 'r2');
  const buttons = footRow().children;
  assert.deepEqual(buttons.map((b) => [b.id, b.textContent, b.disabled, b.title]), [['cfg-task-button', 'Add', true, 'The configuration holds at most 20 filaments.']],
    'no Save again, no Revert: the task\'s button, off, its reason as its tooltip');
  const said = column.children[4].children[0];
  assert.ok(said, 'the conflict is still said');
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
