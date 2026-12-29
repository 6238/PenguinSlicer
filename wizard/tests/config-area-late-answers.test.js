// The configuration area when an answer arrives after the user has done something else
// (src/config/area.js): what the user did last stays, and nothing typed is lost. On Node, with the
// fake document (tests/fakes/dom.js), each answer given by the test.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createConfigArea } from '../src/config/area.js';
import { createSectionRegistry } from '../src/config/sections.js';
import { createGroupDetails } from '../src/panel/group-details.js';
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
  const notices = [];
  const reloads = [];
  const panel = {
    notify: (n) => { notices.push(n); },
    dropNotice: (key) => { const at = notices.findIndex((n) => n.key === key); if (at >= 0) notices.splice(at, 1); },
    reloadConfiguration: (how) => { reloads.push(how ?? null); },
  };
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
  const area = createConfigArea({ root, registry, store, api, clock: { now: () => 0 }, storage: null, panel, extend: {} });
  const body = () => root.querySelector('#cfg-body');
  const page = {
    area, store, answer, reads, puts, drawn, root, notices, reloads, body, own: () => own,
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

// ---- the area closed while a save is being answered

const closedWhileSaving = async () => {
  const page = await setUp();
  page.field().type('PETG');
  page.press('cfg-save');
  page.area.close();
  return page;
};

test('Close during a save closes the area at once; saved, nothing is said and the page takes the configuration', async () => {
  const page = await closedWhileSaving();
  assert.equal(page.area.isOpen(), false);
  assert.equal(page.store.get().configDirty, true, 'a reload for a new version waits');
  page.puts[0].answer(OK);
  await settled();
  assert.deepEqual(page.notices, []);
  assert.deepEqual(page.reloads.at(-1), { ownSave: true });
  assert.equal(page.store.get().configDirty, false);
  await page.area.open();
  assert.equal(page.field().textContent, '', 'the area opens afresh');
});

test('a save refused after Close is told outside the area, with a way back to the form as it was left', async () => {
  const page = await closedWhileSaving();
  page.puts[0].answer(REFUSED);
  await settled();
  assert.equal(page.area.isOpen(), false);
  const [{ key, action, ...said }] = page.notices;
  assert.deepEqual(said, { kind: 'error', what: 'printers: It was not saved.', todo: 'Your change is not saved. Save it again.' });
  assert.equal(page.store.get().configDirty, true);
  assert.equal(action.label, 'Back to printers');
  action.onClick();
  assert.equal(page.area.isOpen(), true);
  assert.equal(page.field().textContent, 'PETG');
  assert.match(page.text(), /It was not saved\. Save it again\./);
  assert.deepEqual(page.notices, []);
  page.press('cfg-save');
  assert.equal(page.puts.length, 2);
});

test('a conflict after Close is told without the buttons it names, and Save again stands in the form', async () => {
  const page = await closedWhileSaving();
  page.puts[0].answer({ ok: false, status: 409, report: { code: 'front.configuration_changed', message: 'Changed.', remedy: 'Read it.' } });
  await settled();
  assert.equal(page.notices[0].kind, 'warn');
  assert.equal(page.notices[0].todo, 'Your change is not saved.');
  await page.area.open();
  assert.equal(page.field().textContent, 'PETG');
  assert.ok(page.button('Save again'));
});

test('the area opened again before the answer shows the form being saved, and its refusal there', async () => {
  const page = await closedWhileSaving();
  await page.area.open();
  assert.equal(page.field().textContent, 'PETG');
  page.puts[0].answer(REFUSED);
  await settled();
  assert.match(page.text(), /It was not saved\. Save it again\./);
  assert.deepEqual(page.notices, []);
});

test('two forms refused after Close are both told and both kept', async () => {
  const page = await setUp();
  page.field().type('PETG');
  page.press('cfg-save');
  page.choose('history');
  page.field().type('more');
  page.press('cfg-save');
  page.area.close();
  page.puts[0].answer(REFUSED);
  await settled();
  page.puts[1].answer(REFUSED);
  await settled();
  assert.deepEqual(page.notices.map((n) => n.action.label), ['Back to printers', 'Back to history']);
  page.notices[0].action.onClick();
  assert.equal(page.field().textContent, 'PETG');
  page.press('cfg-revert');
  page.field().type('');
  page.choose('history');
  assert.equal(page.field().textContent, 'more');
});

test('a refusal belongs to the Onshape group it was made for', async () => {
  const page = await setUp();
  page.field().type('PETG');
  page.press('cfg-save');
  page.store.set({ group: 'g-2' });
  assert.equal(page.area.isOpen(), false);
  page.puts[0].answer(REFUSED);
  await settled();
  assert.equal(page.notices[0].what, '6238 (Popcorn Penguins): printers: It was not saved.');
  assert.equal(page.notices[0].action, undefined);
  assert.equal(page.area.notSaved(), null);
  await page.area.open();
  assert.equal(page.field().textContent, '', 'the other Onshape group has a form of its own');
  page.area.close();
  page.store.set({ group: 'g-1' });
  await page.area.open();
  assert.equal(page.field().textContent, 'PETG');
});

test('a change of Onshape group, which opens the page again, names a form kept beyond the closing', async (t) => {
  globalThis.window = { addEventListener() {}, removeEventListener() {} };
  t.after(() => { delete globalThis.window; });
  const page = await closedWhileSaving();
  page.puts[0].answer(REFUSED);
  await settled();
  page.store.set({ groups: [{ id: 'g-1', name: 'One' }, { id: 'g-2', name: 'Two' }] });
  const asked = [];
  const changed = [];
  createGroupDetails(page.root, {
    store: page.store, notSaved: () => page.area.notSaved(),
    groups: { offered: () => true, hasWork: () => false, change: async (id) => { changed.push(id); return true; } },
    confirm: async (_, spec) => { asked.push(spec.question); return false; },
  });
  page.root.querySelector('#group-name').click();
  find(page.root.querySelector('#group-pop'), (n) => n.tagName === 'BUTTON' && n.getAttribute('aria-checked') === 'false').click();
  await settled();
  assert.deepEqual(asked, ['printers has changes that are not saved. Change to Two? Your parts, layout and settings are cleared.']);
  assert.deepEqual(changed, []);
});

test('a screen\'s own save refused after Close is told in its words', async () => {
  const page = await setUp();
  page.choose('own');
  let answer;
  page.own().host.context.configuration.hold(() => new Promise((resolve) => { answer = resolve; }));
  page.area.close();
  assert.equal(page.own().open, true);
  answer({ what: 'It was not put back.', todo: 'Try later.' });
  await settled();
  assert.equal(page.notices[0].what, 'own: It was not put back.');
  assert.equal(page.own().open, true);
});
