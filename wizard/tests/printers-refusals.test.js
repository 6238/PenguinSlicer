// A refusal of the Printers section that arrives after the user has left the screen: each save,
// addition and removal of the section makes its own request, and each one refused is said where
// the user is, in another section or with the area closed, with its form kept as it was left. The
// real section in the real area (src/config/area.js), on Node with the fake document, each request
// answered by the test. No access code or serial number typed is in anything said.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createConfigArea } from '../src/config/area.js';
import { createPrintersSection } from '../src/config/printers/section.js';
import { createSectionRegistry } from '../src/config/sections.js';
import { createStore } from '../src/state.js';
import { FakeClock } from './fakes/clock.js';
import { installDocument } from './fakes/dom.js';
import { builtInDefaultAnswer, printersExample } from './fakes/front_server.js';
import { LIST, PT, byName, connectorNamed, stateOf } from './printers-fixtures.js';

const CODE = '87654321';
const SERIAL = '0938FE000000099';
const REPORT = { code: 'delivery.made_up', message: 'It was refused.', remedy: 'Do it again.', retryable: false };
const REFUSED = { ok: false, status: 409, report: REPORT };
const SHOP = connectorNamed('Shop');
const H2S = byName('Shop H2S');
const settled = () => new Promise((resolve) => { setImmediate(resolve); });

const textOf = (node) => [node.textContent, ...(node.children ?? []).map(textOf)].filter(Boolean).join(' ');
const findAll = (node, holds, out = []) => {
  if (holds(node)) out.push(node);
  for (const child of node.children ?? []) findAll(child, holds, out);
  return out;
};

async function setUp() {
  const { doc } = installDocument();
  const root = doc.createElement('div');
  const clock = new FakeClock(Date.parse('2026-12-17T20:00:00Z'));
  const store = createStore();
  store.set(stateOf(clock));
  const requests = [];
  const held = (method) => (path, { json } = {}) => new Promise((resolve) => { requests.push({ method, path, json, answer: resolve }); });
  const api = {
    forConfiguration() { return this; },
    get: async (path) => (path.startsWith('/api/configuration')
      ? { ok: true, status: 200, body: { ...builtInDefaultAnswer('6238 (Popcorn Penguins)'), revision: 'r1' } }
      : { ok: true, status: 200, body: printersExample('printer-values.json') }),
    post: held('POST'),
    request: (method, path, options) => held(method)(path, options),
  };
  const notices = [];
  const panel = { notify: (n) => notices.push(n), dropNotice() {}, reloadConfiguration() {} };
  const registry = createSectionRegistry();
  registry.register(createPrintersSection({ api, store, clock, offsetMin: PT }));
  registry.register({ id: 'elsewhere', label: 'Elsewhere', first: 'item', screens: { item() {} } });
  const area = createConfigArea({ root, registry, store, api, clock, storage: null, panel, extend: {} });
  const body = root.querySelector('#cfg-body');
  const button = (label) => findAll(body, (n) => n.tagName === 'BUTTON' && n.textContent === label)[0];
  const page = {
    area, store, clock, requests, notices, button,
    all: (holds) => findAll(body, holds),
    confirm: () => page.all((n) => n.dataset?.confirm === 'yes')[0].click(),
    press: (label) => button(label).click(),
    inputs: () => findAll(body, (n) => n.tagName === 'INPUT'),
    type(i, value) {
      const input = page.inputs()[i];
      input.value = value;
      for (const listener of input.listeners.get('input')) listener({});
    },
    choose: (id) => root.querySelector('#cfg-nav').children.find((c) => c.dataset.section === id).click(),
    text: () => textOf(body),
    // the printers list as it comes next, with `change` to it
    list: (change) => store.set({ printers: { ...LIST, answeredAt: clock.now(), ...change } }),
  };
  await area.open();
  return page;
}

// Each case: what the user does up to the press, the request it makes, and what is as it was left.
const addPrinter = (page) => {
  page.area.open('printers', 'add', { connector: SHOP.id });
  ['Bench H2S', SERIAL, '192.0.2.77', CODE].forEach((value, i) => page.type(i, value));
  page.press('Add printer');
};
const openValue = (page, i, value) => {
  page.area.open('printers', 'printer', { id: H2S.id });
  page.all((n) => n.tagName === 'BUTTON' && n.textContent === 'Change')[i].click();
  page.type(1, value);
  page.press('Save');
};
const CASES = {
  "a printer's name": {
    act(page) { page.area.open('printers', 'printer', { id: H2S.id }); page.type(0, 'Lab H2S'); page.press('Save'); },
    method: 'PATCH', values: ['Lab H2S'], name: 'Shop H2S',
  },
  "a printer's nozzles": {
    act(page) { page.area.open('printers', 'printer', { id: H2S.id }); page.press('Add a nozzle'); page.press('Save'); },
    method: 'PATCH', values: ['Shop H2S'], name: 'Shop H2S',
    asLeft: (page) => assert.equal(page.button('Add a nozzle'), undefined, 'the new row is still there'),
  },
  'an access code': { act: (page) => openValue(page, 0, CODE), method: 'POST', values: ['Shop H2S', CODE], name: 'Shop H2S' },
  'an IP address': { act: (page) => openValue(page, 1, '192.0.2.88'), method: 'POST', values: ['Shop H2S', '192.0.2.88'], name: 'Shop H2S' },
  "a printer's removal": {
    act(page) { page.area.open('printers', 'printer', { id: H2S.id }); page.press('Remove this printer'); page.confirm(); },
    method: 'DELETE', values: ['Shop H2S'], name: 'Shop H2S',
  },
  "a printer connector's name": {
    act(page) { page.area.open('printers', 'connector', { id: SHOP.id }); page.type(0, 'Lab'); page.press('Save'); },
    method: 'PATCH', values: ['Lab'], name: 'Shop',
  },
  "a printer connector's removal": {
    act(page) { page.area.open('printers', 'connector', { id: SHOP.id }); page.press('Remove this printer connector'); page.confirm(); },
    method: 'DELETE', values: ['Shop'], name: 'Shop',
  },
  'a pairing': {
    act(page) { page.area.open('printers', 'pair'); page.type(0, '7K29QX'); page.type(1, 'Garage 2'); page.press('Pair'); },
    method: 'POST', values: ['7K29QX', 'Garage 2'], name: 'Add a printer connector',
  },
  'an addition': { act: addPrinter, method: 'POST', values: ['Bench H2S', SERIAL, '192.0.2.77', CODE], name: 'Add a printer' },
};

async function pressed({ act }) {
  const page = await setUp();
  act(page);
  return page;
}

function isAsLeft(page, { values, asLeft = () => {} }) {
  assert.deepEqual(page.inputs().map((i) => i.value), values);
  asLeft(page);
  assert.match(page.text(), /It was refused\. Do it again\./);
}
const saysNoSecret = (page) => {
  const said = JSON.stringify(page.notices) + page.text() + JSON.stringify(page.store.get());
  for (const secret of [CODE, SERIAL]) assert.ok(!said.includes(secret));
};

for (const [what, spec] of Object.entries(CASES)) {
  test(`${what} refused after the user went to another section: said there, the screen as it was left`, async () => {
    const page = await pressed(spec);
    page.choose('elsewhere');
    assert.equal(page.requests.length, 1);
    assert.equal(page.requests[0].method, spec.method);
    page.requests[0].answer(REFUSED);
    await settled();
    assert.equal(page.store.get().configScreen.section, 'elsewhere');
    assert.match(page.text(), /It was refused\./);
    saysNoSecret(page);
    page.choose('printers');
    isAsLeft(page, spec);
  });

  test(`${what} refused after Close: the panel says so, with a way back to the screen as it was left`, async () => {
    const page = await pressed(spec);
    page.area.close();
    assert.equal(page.area.isOpen(), false);
    page.requests[0].answer(REFUSED);
    await settled();
    assert.equal(page.notices.length, 1);
    const [{ what: said, todo, action }] = page.notices;
    assert.deepEqual([said, todo, action.label], [`${spec.name}: It was refused.`, 'Do it again.', `Back to ${spec.name}`]);
    saysNoSecret(page);
    action.onClick();
    isAsLeft(page, spec);
  });
}

const changed = (results, state = 'done') => ({
  printers: LIST.printers.map((p) => (p.id === H2S.id ? { ...p, connection_change: {
    id: 'c4e1a9b07d2f3c681', state, results, by: { name: 'Alex Chen', you: true }, asked_at: '2026-12-17T20:00:00Z', other_serial_end: null,
  } } : p)),
});
async function codeTaken() {
  const page = await pressed(CASES['an access code']);
  const sending = changed({ access_code: null }, 'sending');
  page.requests[0].answer({ ok: true, status: 202, body: { printer: sending.printers.find((p) => p.id === H2S.id) } });
  await settled();
  return page;
}

test('an access code taken, then rejected by the printer after Close: said, with what was typed kept', async () => {
  const page = await codeTaken();
  page.area.close();
  page.list(changed({ access_code: 'rejected' }));
  await settled();
  assert.equal(page.notices.length, 1);
  assert.match(page.notices[0].what, /^Shop H2S rejected that access code\./);
  saysNoSecret(page);
  page.notices[0].action.onClick();
  assert.deepEqual(page.inputs().map((i) => i.value), ['Shop H2S', CODE]);
});

test('an access code applied after Close: nothing is said and nothing is kept', async () => {
  const page = await codeTaken();
  page.area.close();
  assert.equal(page.store.get().configDirty, true);
  page.list(changed({ access_code: 'applied' }));
  await settled();
  assert.deepEqual(page.notices, []);
  assert.equal(page.store.get().configDirty, false);
});

test('a name refused after an access code was rejected says the name\'s refusal alone', async () => {
  const page = await codeTaken();
  page.list(changed({ access_code: 'rejected' }));
  await settled();
  page.press('Do not change');
  page.type(0, 'Lab H2S');
  page.press('Save');
  page.choose('elsewhere');
  page.requests[1].answer({ ok: true, status: 200, body: { name: 'Lab H2S', nozzles: H2S.nozzles } });
  await settled();
  assert.doesNotMatch(page.text(), /rejected/);
});

test('an addition the printer connector could not make: the user who left hears of it, and the four fields are kept', async () => {
  const page = await setUp();
  addPrinter(page);
  page.requests[0].answer({ ok: true, status: 202, body: printersExample('printer-add-accepted.json') });
  await settled();
  assert.ok(page.button('Adding…').disabled);
  page.area.close();
  assert.equal(page.area.isOpen(), false, 'an addition on its way holds nobody');
  const { addition } = page.requests[0].json;
  page.list({ additions: [{ id: addition, printer: null, connector: SHOP.id, name: 'Bench H2S', state: 'ended', result: 'rejected', existing: null }] });
  await settled();
  assert.deepEqual([page.notices[0].what, page.notices[0].todo], ['Add a printer: The printer rejected the access code.', 'Check the access code on the printer\'s screen, then press Add printer again.']);
  saysNoSecret(page);
  await page.area.open();
  assert.deepEqual(page.inputs().map((i) => i.value), ['Bench H2S', SERIAL, '192.0.2.77', CODE]);
  assert.equal(page.button('Add printer').disabled, false);
});

test('a printer removed by another user before the save: said where the user is, with nothing to go back to', async () => {
  const page = await pressed(CASES["a printer's name"]);
  page.area.close();
  page.requests[0].answer({ ok: false, status: 404, report: { ...REPORT, code: 'delivery.printer_unknown' } });
  await settled();
  assert.equal(page.notices.length, 1);
  assert.match(page.notices[0].what, /This printer is no longer in this Onshape group\./);
  assert.equal(page.notices[0].action, undefined);
  assert.equal(page.store.get().configDirty, false);
});
