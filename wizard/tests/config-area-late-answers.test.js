// The configuration area when an answer arrives after the user has done something else
// (src/config/area.js): what the user did last stays, and nothing typed is lost. On Node, with the
// fake document (tests/fakes/dom.js), each answer given by the test.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createConfigArea } from '../src/config/area.js';
import { createSectionRegistry } from '../src/config/sections.js';
import { TRY_AGAIN } from '../src/sentences.js';
import { createStore } from '../src/state.js';
import { installDocument } from './fakes/dom.js';
import { builtInDefaultAnswer } from './fakes/front_server.js';

const OK = { ok: true, status: 200, body: { revision: 'r2' } };
const REFUSED = { ok: false, status: 500, report: { code: 'front.internal', message: 'It was not saved.', remedy: 'Save it again.', retryable: true } };
const settled = () => new Promise((resolve) => { setImmediate(resolve); });

const textOf = (node) => [node.textContent, ...(node.children ?? []).map(textOf)].filter(Boolean).join(' ');
function find(node, holds) {
  if (holds(node)) return node;
  for (const child of node.children ?? []) { const got = find(child, holds); if (got) return got; }
  return null;
}

// Two sections of one form each, `typed` holding what was typed in each; `puts` holds each save
// not yet answered.
async function setUp({ read = null, then = undefined } = {}) {
  const { doc } = installDocument();
  const root = doc.createElement('div');
  const store = createStore();
  store.set({ group: 'g-1' });
  const answer = { ok: true, status: 200, body: { ...builtInDefaultAnswer('6238 (Popcorn Penguins)'), revision: 'r1' } };
  const reads = [];
  const puts = [];
  const api = {
    get: () => (read ? new Promise((resolve) => { reads.push(resolve); }) : Promise.resolve(answer)),
    put: (path, { json }) => new Promise((resolve) => { puts.push({ json, answer: resolve }); }),
  };
  const drawn = [];
  const registry = createSectionRegistry();
  const section = (id) => {
    const draw = (host) => {
      let typed = '';
      const field = doc.createElement('input');
      field.type = (text) => { typed = text; field.textContent = text; host.changed(); };
      host.body().append(field);
      drawn.push(id);
      host.form({
        name: id, dirty: () => typed !== '', valid: () => true, revert() { typed = ''; },
        save: () => host.context.configuration.save({ apply: (d) => d, line: { what: 'section', how: 'changed', name: id }, then }),
      });
    };
    registry.register({ id, label: id, first: 'item', screens: { item: draw } });
  };
  section('printers');
  section('history');
  // a screen with a save of its own (History's), through configuration.hold
  let own = null;
  registry.register({ id: 'own', label: 'own', first: 'item', screens: { item: (host) => {
    own = { host, open: true };
    return { close() { own.open = false; } };
  } } });
  const area = createConfigArea({ root, registry, store, api, clock: { now: () => 0 }, storage: null, panel: null, extend: {} });
  const body = () => root.querySelector('#cfg-body');
  const page = {
    area, store, answer, reads, puts, drawn, root, body, own: () => own,
    field: () => find(body(), (n) => n.tagName === 'INPUT'),
    press: (id) => find(body(), (n) => n.id === id).click(),
    button: (label) => find(body(), (n) => n.tagName === 'BUTTON' && n.textContent === label),
    choose: (id) => root.querySelector('#cfg-nav').children.find((c) => c.dataset.section === id).click(),
    at: () => store.get().configScreen?.section,
    text: () => textOf(body()),
  };
  const opening = area.open();
  if (!read) await opening;
  return page;
}

for (const then of [undefined, { section: 'printers' }]) {
  test(`a save answered after the user moved to another section leaves them there with what they typed; its message waits (${then ? 'with' : 'without'} a screen to go to)`, async () => {
    const page = await setUp({ then });
    page.field().type('PETG');
    page.press('cfg-save');
    page.choose('history');
    page.field().type('typed meanwhile');
    page.puts[0].answer(OK);
    await settled();
    assert.equal(page.at(), 'history');
    assert.equal(page.field().textContent, 'typed meanwhile');
    assert.equal(find(page.body(), (n) => n.className === 'msg ok'), null);
    page.field().type('');
    page.choose('printers');
    assert.equal(page.at(), 'printers');
    assert.ok(find(page.body(), (n) => n.className === 'msg ok'), 'the green message');
    assert.equal(page.field().textContent, '', 'the saved form is drawn afresh');
  });
}

test('a save refused after the user moved to another section says so there, and the form comes back as it was left', async () => {
  const page = await setUp();
  page.field().type('PETG');
  page.press('cfg-save');
  page.choose('history');
  page.puts[0].answer(REFUSED);
  await settled();
  assert.equal(page.at(), 'history');
  assert.match(page.text(), /It was not saved\./);
  assert.equal(page.store.get().configDirty, true);
  page.choose('printers');
  assert.equal(page.field().textContent, 'PETG');
  assert.match(page.text(), /It was not saved\. Save it again\./);
});

test('closing the area goes back to a form whose save was refused, and asks', async () => {
  const page = await setUp();
  page.field().type('PETG');
  page.press('cfg-save');
  page.choose('history');
  page.puts[0].answer(REFUSED);
  await settled();
  page.area.close();
  assert.equal(page.area.isOpen(), true);
  assert.equal(page.at(), 'printers');
  assert.match(page.text(), /printers has changes that are not saved\./);
  find(page.body(), (n) => n.dataset?.ask === 'leave').click();
  assert.equal(page.area.isOpen(), false);
});

test('a second save waits for the first and is based on what it left', async () => {
  const page = await setUp();
  page.field().type('PETG');
  page.press('cfg-save');
  page.choose('history');
  page.field().type('more');
  page.press('cfg-save');
  await settled();
  assert.equal(page.puts.length, 1);
  page.answer.body = { ...page.answer.body, revision: 'r2' };
  page.puts[0].answer(OK);
  await settled();
  assert.deepEqual(page.puts.map((p) => p.json.based_on), ['r1', 'r2']);
});

test('a screen left during a save of its own lives until the answer, and its message waits in its section', async () => {
  const page = await setUp();
  page.choose('own');
  const own = page.own();
  let answer;
  own.host.context.configuration.hold(async () => {
    await new Promise((resolve) => { answer = resolve; });
    own.host.tell({ kind: 'ok', text: 'Put back.' });
    return false;
  });
  page.choose('history');
  assert.equal(own.open, true);
  answer();
  await settled();
  assert.equal(page.at(), 'history');
  assert.doesNotMatch(page.text(), /Put back\./);
  page.choose('own');
  assert.match(page.text(), /Put back\./);
});

test('the menu of sections open when the configuration arrives stays open', async () => {
  const page = await setUp({ read: 'held' });
  find(page.root.querySelector('#cfg-line'), (n) => n.id === 'cfg-menu-btn').click();
  assert.equal(page.root.querySelector('#cfg-menu').hidden, false);
  page.reads[0](page.answer);
  await settled();
  assert.deepEqual(page.drawn, ['printers']);
  assert.equal(page.root.querySelector('#cfg-menu').hidden, false);
});

test('after a read that failed, every section says so with Try again, which reads again and draws the section chosen', async () => {
  const page = await setUp({ read: 'held' });
  page.reads[0]({ ok: false, status: 503, report: { code: 'front.unavailable', message: 'It could not be read.', remedy: 'Wait a minute.', retryable: true } });
  await settled();
  page.choose('history');
  assert.match(page.text(), /It could not be read\. Wait a minute\./);
  page.button(TRY_AGAIN).click();
  page.button(TRY_AGAIN).click();
  assert.equal(page.reads.length, 2, 'one read for a press made twice');
  page.reads[1](page.answer);
  await settled();
  assert.deepEqual(page.drawn, ['history']);
  assert.doesNotMatch(page.text(), /could not be read/);
});
