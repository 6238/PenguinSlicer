// The configuration the configuration area shows (src/config/area.js, view.js;
// docs/plans/2027-01-01-printer-choice-plan.md, "The configuration screen"): which it opens on, the
// menu of them, and that its sections read and write the one shown whichever is in use. The real
// sections put together as the page does (wiring.js), on Node with the fake document and the fake
// front server.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { createConfiguration } from '../src/config/wiring.js';
import { createStore } from '../src/state.js';
import { FakeClock, settle } from './fakes/clock.js';
import { installDocument } from './fakes/dom.js';
import { FakeFrontServer, builtInDefaultAnswer, catalogEntriesFor, choosingExample, settingsTable2, steps } from './fakes/front_server.js';

const ME = choosingExample('wizard-front/me.json');
const EVERY = choosingExample('wizard-front/printers-every-configuration.json');
const [ONLY_ME, OWN, OTHER] = ME.configurations.map((c) => c.id);
const GROUP_HEADER = 'x-penguinslicer-group';

const textOf = (node) => [node.textContent, ...(node.children ?? []).map(textOf)].filter(Boolean).join(' ');
function findAll(node, holds, out = []) {
  if (holds(node)) out.push(node);
  for (const child of node.children ?? []) findAll(child, holds, out);
  return out;
}

function setUp({ state = {}, script = () => {} } = {}) {
  const { doc } = installDocument();
  const root = doc.createElement('div');
  const clock = new FakeClock(Date.parse('2026-12-17T20:00:00Z'));
  const server = new FakeFrontServer();
  script(server);
  const store = createStore();
  const entries = catalogEntriesFor({ printers: [], filaments: ['Generic PETG', 'Generic PLA'] });
  store.set({
    user: ME.user, groups: ME.groups, configurations: ME.configurations, group: OWN, configName: '6238 (Popcorn Penguins)',
    printers: { ...EVERY, answeredAt: clock.now() }, settingsTable: settingsTable2(), catalogEntries: entries, ...state,
  });
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const reloads = [];
  const saved = [];
  const panel = { notify() {}, dropNotice() {}, reloadConfiguration: (how) => reloads.push(how ?? null) };
  const { area } = createConfiguration({
    root, api, store, clock, storage: null, panel, printersList: { refresh() {} }, doc, saveFile: (href, name) => saved.push({ href, name }), pageLine() {},
  });
  const body = root.querySelector('#cfg-body');
  const band = root.querySelector('#cfg-band');
  const caption = root.querySelector('#config').querySelector('.cfg-cap');
  const button = (label) => findAll(body, (n) => n.tagName === 'BUTTON' && n.textContent === label)[0];
  return {
    area, store, server, reloads, saved, button, entries,
    gear: root.querySelector('#config-open'),
    caption: () => textOf(caption),
    menu: () => findAll(band, (n) => n.dataset?.configuration),
    openMenu: () => findAll(caption, (n) => n.id === 'cfg-conf-btn')[0].click(),
    // another configuration chosen in the menu
    async choose(id) {
      findAll(caption, (n) => n.id === 'cfg-conf-btn')[0].click();
      findAll(band, (n) => n.dataset?.configuration === id)[0].click();
      await settle();
    },
    section: (label) => findAll(root.querySelector('#cfg-nav'), (n) => n.tagName === 'BUTTON' && n.textContent === label)[0].click(),
    press: (label) => button(label).click(),
    inputs: () => findAll(body, (n) => n.tagName === 'INPUT'),
    type(i, value) {
      const input = findAll(body, (n) => n.tagName === 'INPUT')[i];
      input.value = value;
      for (const listener of input.listeners.get('input')) listener({});
    },
    text: () => textOf(body),
    answerAsked: async (id) => { button(findAll(body, (n) => n.dataset?.ask === id)[0].textContent).click(); await settle(); },
    asked: (method, path) => server.made(method, path).map((r) => r.headers[GROUP_HEADER]),
  };
}

// ---- what it opens on

test('what it opens on: the configuration in use, and Only me for a user with no printer in any', async () => {
  const none = { ...EVERY, printers: [], connectors: [], additions: [], removed: [] };
  for (const [what, state, opens] of [
    ['in use', {}, OWN],
    ['the printers not read yet', { printers: null }, OWN],
    ['no printer', { printers: none }, ONLY_ME],
    ['no printer, a front server of before', { printers: none, configurations: undefined }, OWN],
  ]) {
    const page = setUp({ state });
    page.gear.click();
    await settle();
    assert.deepEqual(page.asked('GET', /^\/api\/configuration\?/), [opens], what);
    assert.equal(page.gear.classList.contains('on'), true);
  }
});

test('what it opens on: the one named, and another named while it is open', async () => {
  const page = setUp();
  page.area.open('printers', 'list', { configuration: OTHER });
  await settle();
  assert.equal(page.caption(), 'Configuration FRC 1678');
  page.area.open('printers', null, { configuration: ONLY_ME });
  await settle();
  assert.equal(page.caption(), 'Configuration Only me');
  page.area.open('history');
  await settle();
  assert.equal(page.caption(), 'Configuration Only me', 'the one shown stays when none is named');
});

test('the gear closes the area it opened', async () => {
  const page = setUp();
  page.gear.click();
  await settle();
  page.gear.click();
  assert.equal(page.area.isOpen(), false);
  assert.equal(page.gear.classList.contains('on'), false);
  assert.equal(page.gear.getAttribute('aria-label'), 'Configuration');
});

// ---- another one shown

test('another one shown: its printers and its settings, the configuration in use as it was', async () => {
  const page = setUp();
  await page.area.open();
  assert.match(page.text(), /Shop H2S/);
  assert.doesNotMatch(page.text(), /Home P1S/);
  page.openMenu();
  assert.deepEqual(page.menu().map((n) => [n.textContent, n.getAttribute('aria-current')]), [['Only me', null], ['6238 (Popcorn Penguins)', 'true'], ['FRC 1678', null]]);
  page.openMenu();
  await page.choose(ONLY_ME);
  assert.equal(page.caption(), 'Configuration Only me');
  assert.deepEqual(page.menu(), [], 'the menu closes');
  assert.match(page.text(), /Home P1S/);
  assert.doesNotMatch(page.text(), /Shop H2S/);
  assert.equal(page.store.get().group, OWN);
  page.section('History');
  await settle();
  assert.deepEqual(page.asked('GET', '/api/configuration/history'), [ONLY_ME]);
});

test('another one shown: a save goes to it, and the page reads its own again only for the one in use', async () => {
  const page = setUp({ script: (server) => server.script('PUT', '/api/configuration', steps.answer(200, { revision: 'r1' }), steps.answer(200, { revision: 'r1' })) });
  await page.area.open(null, null, { configuration: OTHER });
  page.section('PETG');
  page.type(0, 'Black PETG');
  page.press('Save');
  await settle();
  assert.deepEqual(page.asked('PUT', '/api/configuration'), [OTHER]);
  assert.deepEqual(page.reloads, []);
  await page.choose(OWN);
  page.section('PETG');
  page.type(0, 'Black PETG');
  page.press('Save');
  await settle();
  assert.deepEqual(page.asked('PUT', '/api/configuration'), [OTHER, OWN]);
  assert.deepEqual(page.reloads, [{ ownSave: true }]);
});

test('another one shown: a filament the configuration in use lacks', async () => {
  const withCF = (name) => {
    const answer = builtInDefaultAnswer(name);
    const [first] = answer.configuration.filaments;
    answer.configuration.filaments.push({ ...first, id: 'fcarbon', name: 'Carbon', catalog_filament: 'Generic PETG-CF' });
    return answer;
  };
  const page = setUp({ script: (server) => server.script('GET', /^\/api\/configuration\?/, steps.answer(200, withCF('FRC 1678'))) });
  // (the page's own entries say nothing good of a filament its configuration does not hold)
  page.store.set({ catalogEntries: { ...page.entries, lost: { printers: [], filaments: ['Generic PETG-CF'] } } });
  await page.area.open(null, null, { configuration: OTHER });
  await settle();
  const [asked] = page.server.made('POST', '/api/catalog/entries');
  assert.ok(JSON.parse(asked.body).filaments.includes('Generic PETG-CF'));
  page.section('Carbon');
  assert.doesNotMatch(page.text(), /can no longer slice with this filament/);
  // the configuration in use asks nothing of its own: the page's entries are its
  await page.choose(OWN);
  assert.equal(page.server.made('POST', '/api/catalog/entries').length, 1);
});

// ---- changes not saved, and the page's own changes meanwhile

test('changes not saved are asked about before another configuration is shown', async () => {
  const page = setUp();
  await page.area.open();
  page.section('PETG');
  page.type(0, 'Black PETG');
  await page.choose(OTHER);
  assert.match(page.text(), /PETG has changes that are not saved\./);
  await page.answerAsked('keep');
  assert.equal(page.caption(), 'Configuration 6238 (Popcorn Penguins)');
  assert.equal(page.inputs()[0].value, 'Black PETG');
  await page.choose(OTHER);
  await page.answerAsked('leave');
  assert.equal(page.caption(), 'Configuration FRC 1678');
  assert.equal(page.inputs()[0].value, 'PETG');
});

test('the printer changes meanwhile: the area stays on what it shows, its form as it was', async () => {
  const page = setUp();
  await page.area.open();
  page.section('PETG');
  page.type(0, 'Black PETG');
  page.store.set({ group: ONLY_ME, configName: 'Only me', catalogEntries: null });
  await settle();
  assert.equal(page.area.isOpen(), true);
  assert.equal(page.caption(), 'Configuration 6238 (Popcorn Penguins)');
  assert.equal(page.inputs()[0].value, 'Black PETG');
  page.press('Save');
  await settle();
  assert.deepEqual(page.asked('PUT', '/api/configuration'), [OWN]);
});

// ---- one configuration

test('a user with one configuration sees its name as plain text, with no menu', async () => {
  const page = setUp({ state: { configurations: [ME.configurations[0]], groups: [], group: ONLY_ME, configName: 'Only me' } });
  await page.area.open();
  assert.equal(page.caption(), 'Configuration · Only me');
});

test('the History\'s file link names the configuration shown', async () => {
  const page = setUp();
  await page.area.open('history', null, { configuration: OTHER });
  await settle();
  page.press('Download');
  assert.match(page.saved[0].href, new RegExp(`[?&]group=${OTHER}$`));
});
