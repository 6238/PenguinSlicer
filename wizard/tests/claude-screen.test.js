// The Claude screen of the configuration area (docs/specs/2027-01-01-claude-prints-design.md,
// "Connecting", "Seeing and ending Claude connections"): the address with Copy, a connection code with
// its time, gone once it connected Claude or its time is over, the list of Claude connections with End,
// one that ended by itself, and no item at all for a user who is not let in. The screen runs in the
// fake host on the fake front server, whose answers are the contract's examples, at Pacific time in
// January (480 minutes behind UTC).
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { FOLLOW_MS } from '../src/config/claude/claude-model.js';
import { createClaudeSections } from '../src/config/claude/claude-section.js';
import { createSectionRegistry } from '../src/config/sections.js';
import { createStore } from '../src/state.js';
import { FakeClock, settle } from './fakes/clock.js';
import { FakeConfigHost } from './fakes/config-host.js';
import { installDocument } from './fakes/dom.js';
import { FakeFrontServer, VERSION, errorReport, example, steps } from './fakes/front_server.js';

const PT = 480;
// 11:00 am on Sat Jan 2, a quarter of an hour before the example's code is no longer good
const NOW = Date.parse('2027-01-02T19:00:00Z');
const NONE = example('wizard-front/claude-none.json');
const TWO = example('wizard-front/claude.json');
const SHOWN = example('wizard-front/claude-code-shown.json');
const CODE = example('wizard-front/claude-code.json');
const [CLAUDE_CODE_CONNECTION, ENDED_CONNECTION] = TWO.connections;

function find(node, test, out = []) {
  if (test(node)) out.push(node);
  for (const child of node.children ?? []) find(child, test, out);
  return out;
}
// Every text on the screen that is not in something hidden.
function texts(node, out = []) {
  if (node.hidden) return out;
  if (node.textContent) out.push(node.textContent);
  for (const child of node.children ?? []) texts(child, out);
  return out;
}

class Host extends FakeConfigHost {
  constructor() {
    super();
    this.element = globalThis.document.createElement('section');
  }
}

async function open({ list = NONE, answers = null, claude = true } = {}) {
  const { doc: page } = installDocument();
  const clock = new FakeClock(NOW);
  const server = new FakeFrontServer();
  const t = { clock, server, list };
  const asList = () => steps.answer(200, t.list);
  // the list as it is at each request
  server.unscripted = (method, path) => (method === 'GET' && path === '/api/claude' ? asList() : steps.report(errorReport('front.no_such_request')));
  for (const [method, path, ...list_] of answers ?? []) server.script(method, path, ...list_);
  const store = createStore();
  store.set({ claude });
  const api = createApi({ transport: server.transport, clock, version: VERSION, currentGroup: () => 'a-configuration', random: () => 0.5 });
  const copied = [];
  const doc = { execCommand: (what) => { copied.push([what, page.selectedField?.value]); return true; } };
  const registry = createSectionRegistry();
  registry.registerEach(createClaudeSections({ api, store, clock, doc, offsetMin: PT, timeZone: () => 'America/Los_Angeles' }));
  const host = new Host();
  Object.assign(t, { host, registry, copied, texts: () => texts(host.element) });
  t.button = (text) => find(host.element, (n) => n.tagName === 'BUTTON' && n.textContent === text)[0];
  t.copies = () => find(host.element, (n) => n.tagName === 'BUTTON' && n.textContent === 'Copy');
  t.row = (id) => find(host.element, (n) => n.dataset && n.dataset.connection === id)[0];
  t.press = async (node) => { for (const listener of node.listeners.get('click') ?? []) listener({ stopPropagation() {} }); await settle(); };
  t.symbols = () => find(host.element, (n) => n.className === 'cfg-claude-symbols').map((n) => n.textContent);
  t.draw = async () => { host.draw(registry.section('claude'), 'connections'); await settle(); };
  if (claude) await t.draw();
  return t;
}
const created = (method, path, body, status = 201) => [method, path, steps.answer(status, body)];
const ofCode = created('POST', '/api/claude/code', CODE);

test('the item Claude is there under a thin line for a user who is let in, and not at all for another', async () => {
  const t = await open();
  assert.deepEqual(t.registry.sections().map(({ id, label, apart }) => ({ id, label, apart })), [{ id: 'claude', label: 'Claude', apart: true }]);
  assert.deepEqual((await open({ claude: false })).registry.sections(), []);
});

test('the address for Claude stands with Copy, which copies it and says so; the requests act for no configuration', async () => {
  const t = await open();
  const address = find(t.host.element, (n) => n.tagName === 'INPUT')[0];
  assert.equal(address.value, NONE.address);
  await t.press(t.button('Copy'));
  assert.deepEqual(t.copied, [['copy', NONE.address]]);
  assert.ok(t.button('Copied'));
  assert.ok(t.texts().includes('None yet.'));
  assert.equal(t.server.made('GET', '/api/claude')[0].headers['x-penguinslicer-group'], undefined);
});

test('Add to Claude opens Claude\'s own page in a new tab, with the name and the address filled in', async () => {
  const t = await open();
  const [add] = find(t.host.element, (n) => n.tagName === 'A' && n.textContent === 'Add to Claude');
  const at = new URL(add.href);
  assert.equal(at.origin + at.pathname, 'https://claude.ai/customize/connectors');
  assert.deepEqual(Object.fromEntries(at.searchParams), { modal: 'add-custom-connector', connectorName: 'PenguinSlicer', connectorUrl: NONE.address });
  assert.deepEqual([add.target, add.rel], ['_blank', 'noopener']);
});

test('the code\'s Copy takes the sentence to give Claude', async () => {
  const t = await open({ answers: [ofCode] });
  await t.press(t.button('Show a connection code'));
  await t.press(t.copies()[1]);
  assert.deepEqual(t.copied, [['copy', 'connect to PenguinSlicer, code 7K3M-9QXT']]);
  assert.equal(t.copies().length, 1);                       // it says Copied, the address\'s does not
  // another code is another sentence, and is not copied yet
  t.server.script(...created('POST', '/api/claude/code', { ...CODE, code: 'QX7KM2PD' }));
  await t.press(t.button('Show a connection code'));
  assert.equal(t.copies().length, 2);
});

test('a sign-in connected again after End is a new connection, though its id is the one of before', async () => {
  const t = await open({ list: TWO, answers: [ofCode] });
  await t.press(t.button('Show a connection code'));
  t.list = { ...TWO, connections: [{ ...CLAUDE_CODE_CONNECTION, made_at: '2027-01-02T19:01:00Z' }] };
  await t.clock.advance(FOLLOW_MS);
  assert.deepEqual(t.symbols(), []);
  assert.deepEqual(t.host.told, [{ kind: 'ok', text: 'Claude is connected.' }]);
});

test('Show a connection code shows the code with its time, and asks the list every two seconds until Claude is connected', async () => {
  const t = await open({ answers: [ofCode] });
  await t.press(t.button('Show a connection code'));
  assert.deepEqual(JSON.parse(String(t.server.made('POST', '/api/claude/code')[0].body)), { time_zone: 'America/Los_Angeles' });
  assert.deepEqual(t.symbols(), ['7K3M-9QXT']);
  assert.ok(t.texts().includes('Good until 11:15 am, for one connection.'));
  t.list = SHOWN;
  await t.clock.advance(FOLLOW_MS);
  assert.equal(t.server.made('GET', '/api/claude').length, 2);
  assert.deepEqual(t.symbols(), ['7K3M-9QXT']);
  t.list = { ...NONE, connections: [CLAUDE_CODE_CONNECTION] };
  await t.clock.advance(FOLLOW_MS);
  assert.deepEqual(t.symbols(), []);
  assert.deepEqual(t.host.told, [{ kind: 'ok', text: 'Claude is connected.' }]);
  assert.ok(t.row(CLAUDE_CODE_CONNECTION.id));
  // nothing is asked any more
  assert.equal(t.clock.pending, 0);
});

test('a connection that was there before leaves the code on the screen', async () => {
  const t = await open({ list: TWO, answers: [ofCode] });
  await t.press(t.button('Show a connection code'));
  await t.clock.advance(FOLLOW_MS);
  assert.deepEqual(t.symbols(), ['7K3M-9QXT']);
  assert.deepEqual(t.host.told, []);
});

test('a code goes when its time is over, and the screen says that it is no longer good', async () => {
  const t = await open({ answers: [ofCode] });
  await t.press(t.button('Show a connection code'));
  await t.clock.advance(15 * 60_000 + FOLLOW_MS);
  assert.deepEqual(t.symbols(), []);
  assert.ok(t.texts().includes('The connection code is no longer good.'));
  assert.equal(t.clock.pending, 0);
});

test('a code shown before the screen was opened is said with its time, and the screen follows it', async () => {
  const t = await open({ list: SHOWN });
  assert.ok(t.texts().includes('The connection code shown before is good until 11:15 am. A new one ends it.'));
  t.list = { ...NONE, connections: [CLAUDE_CODE_CONNECTION] };
  await t.clock.advance(FOLLOW_MS);
  assert.deepEqual(t.host.told, [{ kind: 'ok', text: 'Claude is connected.' }]);
});

test('leaving the screen ends its asking', async () => {
  const t = await open({ list: SHOWN });
  t.host.screen.close();
  assert.equal(t.clock.pending, 0);
});

test('too many codes within an hour is said at once, in the front server\'s words', async () => {
  const report = { ...errorReport('front.too_many_requests'), message: 'You asked for 10 connection codes within an hour.', remedy: 'Ask for another one later.' };
  const t = await open({ answers: [['POST', '/api/claude/code', steps.answer(429, report, { 'Retry-After': '1800' })]] });
  await t.press(t.button('Show a connection code'));
  assert.ok(t.texts().includes(report.message), t.texts().join('|'));
  assert.ok(t.texts().includes(report.remedy));
  assert.equal(t.button('Show a connection code').disabled, false);
});

test('each connection says who it was made for, when, and about when it was last used', async () => {
  const t = await open({ list: TWO });
  assert.deepEqual(texts(t.row(CLAUDE_CODE_CONNECTION.id)), ['Claude Code', 'Made 8:02 am', 'Last used about 10:40 am', 'End']);
});

test('one that ended by itself says when, why and what to do, and has no End', async () => {
  const t = await open({ list: TWO });
  assert.deepEqual(texts(t.row(ENDED_CONNECTION.id)), [
    'Claude', 'Made Wed Dec 30, 12:15 pm',
    'PenguinSlicer ended it Thu Dec 31, 10:31 pm, because Claude\'s sign-in was used a second time. Somebody else may have a copy of it.',
    'Connect Claude again to go on.',
  ]);
});

test('End asks in place, Cancel keeps the connection, and End takes it off the list', async () => {
  const id = CLAUDE_CODE_CONNECTION.id;
  const t = await open({ list: TWO, answers: [['DELETE', `/api/claude/connections/${id}`, steps.answer(204)]] });
  const act = (name) => find(t.row(id), (n) => n.dataset && n.dataset.act === name)[0];
  await t.press(act('end'));
  assert.ok(t.texts().includes('End the connection of Claude Code made 8:02 am?'));
  assert.ok(t.texts().includes('A print that is going goes on.'));
  await t.press(act('no'));
  assert.equal(t.server.made('DELETE', /./).length, 0);
  await t.press(act('end'));
  await t.press(act('yes'));
  assert.equal(t.row(id), undefined);
  assert.deepEqual(t.host.told, [{ kind: 'ok', text: 'Ended the connection of Claude Code.' }]);
});

test('an end refused keeps the connection on the list and says why', async () => {
  const id = CLAUDE_CODE_CONNECTION.id;
  const t = await open({ list: TWO, answers: [['DELETE', `/api/claude/connections/${id}`, steps.report(errorReport('front.bad_request'))]] });
  const act = (name) => find(t.row(id), (n) => n.dataset && n.dataset.act === name)[0];
  await t.press(act('end'));
  await t.press(act('yes'));
  assert.ok(t.row(id));
  assert.ok(t.texts().includes(errorReport('front.bad_request').message));
});

test('a list that cannot be read is said in the report\'s words, in place of the screen', async () => {
  const t = await open({ answers: [['GET', '/api/claude', steps.report(errorReport('front.bad_request'))]] });
  assert.ok(t.texts().includes(errorReport('front.bad_request').message));
  assert.ok(!t.texts().includes('Show a connection code'));
});
