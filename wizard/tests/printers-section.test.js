// The Printers section drawn in a host (src/config/printers/section.js, in the interface of
// src/config/sections.js): its five screens drawn with the fake host and a fake document, each
// sentence in its place and each control reaching its form or task. What each says is tested in
// printers-section-model.test.js and the forms' tests; this file shows the screens draw it and
// move between each other as the area's rules say: a back button naming Printers on every item
// and task, one form for each item with Remove at the foot's right, a task's own button, the list
// told what happened after a pairing, an addition and a removal, and a front server of before.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { createPrintersSection, LINKS } from '../src/config/printers/section.js';
import { checkSection } from '../src/config/sections.js';
import { createStore } from '../src/state.js';
import { FakeClock, settle } from './fakes/clock.js';
import { FakeConfigHost } from './fakes/config-host.js';
import { installDocument } from './fakes/dom.js';
import { FakeFrontServer, choosingExample, errorReport, printersExample, steps } from './fakes/front_server.js';
import { GROUP, LIST, PT, byName, connectorNamed, stateOf } from './printers-fixtures.js';

// The fake host, its body a fake document's element so that a screen can draw in it.
class Host extends FakeConfigHost {
  constructor(context) {
    super({ context });
    this.element = globalThis.document.createElement('section');
  }
}

// Every text under a node, in order, and the buttons and links among them.
function texts(node, out = []) {
  if (node.textContent) out.push(node.textContent);
  for (const child of node.children ?? []) texts(child, out);
  return out;
}
function find(node, test, out = []) {
  if (test(node)) out.push(node);
  for (const child of node.children ?? []) find(child, test, out);
  return out;
}
const control = (node, text) => find(node, (n) => (n.tagName === 'BUTTON' || n.tagName === 'A') && n.textContent === text)[0];
const press = (node) => { for (const listener of node.listeners.get('click') ?? []) listener({}); };
const typeInto = (node, value) => { node.value = value; for (const listener of node.listeners.get('input') ?? []) listener({}); };
const inputs = (node) => find(node, (n) => n.tagName === 'INPUT');

function setUp(list = LIST) {
  installDocument();
  const clock = new FakeClock(Date.parse('2026-12-17T20:00:00Z'));
  const server = new FakeFrontServer();
  const store = createStore();
  store.set(stateOf(clock, list));
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const section = createPrintersSection({ api, store, clock, offsetMin: PT });
  const host = new Host();
  return { clock, server, store, api, section, host };
}

// Remove at the foot's right opens the confirmation the form gives, worked out at the press.
const pressRemove = (host) => host.confirm(host.formSpec.remove.confirm);

test('the section has the interface\'s shape, its five screens, none of them the area\'s add_download', () => {
  const { section } = setUp();
  assert.doesNotThrow(() => checkSection(section));
  assert.deepEqual(Object.keys(section.screens), ['list', 'printer', 'connector', 'pair', 'add']);
});

// The first screen's texts in order, a heading marked with #.
const outline = (host) => host.element.children.flatMap((n) => (n.tagName === 'H3' ? [`# ${n.textContent}`] : texts(n).filter((t) => t !== '›')));
const onlyShop = (printers) => ({ ...LIST, connectors: [connectorNamed('Shop')], printers });
const P2S_LINE = 'PenguinSlicer cannot send to a Bambu Lab P2S yet. To slice for it, add a Bambu Lab P2S under For download.';

test('the lists with two printer connectors: the printers of both, each naming its own, then the printer connectors', () => {
  const { section, host } = setUp();
  host.draw(section, 'list');
  assert.equal(host.titleText, 'Printers');
  assert.deepEqual(outline(host), [
    '# Printers',
    'Shop P1S', 'Bambu Lab P1S · Printing 61%, Sam Rivera · 1 nozzle', 'Printer connector: Alex\'s house',
    'Garage P2S', P2S_LINE, 'Printer connector: Shop',
    'Shop H2S', 'Bambu Lab H2S · Free · 2 nozzles', 'Printer connector: Shop',
    'Add a printer to Alex\'s house', 'Add a printer to Shop',
    '# Printer connectors',
    'Alex\'s house', 'Online', 'Shop', 'Online',
    'Add a printer connector',
  ]);
  const rows = find(host.element, (n) => n.tagName === 'BUTTON' && /cfg-open/.test(n.className));
  press(rows[2]);
  assert.deepEqual(host.opened.at(-1), { section: 'printers', screen: 'printer', params: { id: byName('Shop H2S').id } });
  press(rows[4]);
  assert.deepEqual(host.opened.at(-1), { section: 'printers', screen: 'connector', params: { id: connectorNamed('Shop').id } });
  press(control(host.element, 'Add a printer to Shop'));
  assert.deepEqual(host.opened.at(-1), { section: 'printers', screen: 'add', params: { connector: connectorNamed('Shop').id } });
  press(control(host.element, 'Add a printer connector'));
  assert.deepEqual(host.opened.at(-1), { section: 'printers', screen: 'pair', params: {} });
});

test('the lists with one printer connector: no printer names it, with printers and with none', () => {
  const { section, host, store } = setUp(onlyShop([byName('Shop H2S')]));
  host.draw(section, 'list');
  const connectors = ['# Printer connectors', 'Shop', 'Online', 'Add a printer connector'];
  assert.deepEqual(outline(host), ['# Printers', 'Shop H2S', 'Bambu Lab H2S · Free · 2 nozzles', 'Add a printer to Shop', ...connectors]);
  store.set({ printers: onlyShop([]) });
  assert.deepEqual(outline(host), ['# Printers', 'Add a printer to Shop', ...connectors]);
});

test('the lists with no printer connector, before the first answer, and against a front server of before', () => {
  const { section, host, store } = setUp({ ...LIST, connectors: [], printers: [] });
  host.draw(section, 'list');
  assert.deepEqual(outline(host), [
    '# Printers',
    'No printer connector is paired yet.',
    '# Printer connectors',
    'A printer connector is the program that links PenguinSlicer to the printers on its network. Pair one, then add its printers.',
    'Add a printer connector',
  ]);
  store.set({ printers: null });
  assert.deepEqual(outline(host), ['Reading the printers…']);
  store.set({ printers: { ...LIST, before: true } });
  assert.deepEqual(outline(host), ['PenguinSlicer is being updated. Open this screen again in a minute.']);
});

test('the list tells what happened, in green', () => {
  const { section, host } = setUp();
  host.draw(section, 'list', { told: ['The printer connector Garage is paired. Add its printers next.'] });
  assert.deepEqual(host.told, [{ kind: 'ok', text: 'The printer connector Garage is paired. Add its printers next.' }]);
});

test('a printer\'s screen: its title and line, Asking then the three values, its fields, its nozzles, one form with Remove', async () => {
  const { section, host, server } = setUp();
  server.script('GET', /\/values$/, steps.hold());
  host.draw(section, 'printer', { id: byName('Shop H2S').id });
  assert.equal(host.titleText, 'Shop H2S');
  assert.equal(host.line, 'Printer on Shop · Bambu Lab H2S · Free · Serial number ending 0001');
  assert.equal(host.backLabel, 'Printers');
  assert.ok(texts(host.element).includes('Asking Shop…'));
  const held = await server.arrived(1);
  held.held.release(steps.answer(200, printersExample('printer-values.json')));
  await settle();
  assert.equal(host.line, 'Printer on Shop · Bambu Lab H2S · Free');
  const all = texts(host.element);
  for (const expected of ['0938FE000000001', '192.0.2.41', '12345678', 'Only Shop keeps it.', 'Nozzles for this printer', '0.6 mm High Flow', 'On Shop H2S now', '0.4 mm standard', 'Add a nozzle']) {
    assert.ok(all.includes(expected), expected);
  }
  assert.equal(host.formSpec.remove.label, 'Remove this printer');
  // Change opens the field with its note while typing
  press(find(host.element, (n) => n.tagName === 'BUTTON' && n.textContent === 'Change')[0]);
  assert.ok(texts(host.element).includes('PenguinSlicer passes it to Shop and does not keep it.'));
  assert.ok(control(host.element, 'Do not change'));
  // the name typed makes the form dirty; Remove asks its question
  typeInto(inputs(host.element)[0], 'Lab H2S');
  assert.equal(host.formSpec.dirty(), true);
  assert.equal(host.formSpec.name, 'Shop H2S', 'the question on leaving names it');
  pressRemove(host);
  assert.equal(host.confirmation.question, 'Remove Shop H2S? Nobody in 6238 (Popcorn Penguins) can send to it until it is added again.');
  await host.answer(true);
  await settle();
  assert.deepEqual(host.opened.at(-1), { section: 'printers', screen: 'list', params: { told: ['Removed the printer Shop H2S.'] } });
});

test('a printer\'s screen: no answer with Try again, and Save telling the history\'s lines', async () => {
  const { section, host, server } = setUp();
  server.script('GET', /\/values$/, steps.answer(504, printersExample('printer-values-no-answer.json')));
  host.draw(section, 'printer', { id: byName('Shop H2S').id });
  await settle();
  assert.ok(texts(host.element).includes('Shop did not answer.'));
  press(control(host.element, 'Try again'));
  await settle();
  assert.equal(server.made('GET', /\/values$/).length, 2);
  server.script('PATCH', /printers\/p/, steps.answer(200, { printer: byName('Shop H2S').id, name: 'Lab H2S', revision: 6, nozzles: byName('Shop H2S').nozzles }));
  typeInto(inputs(host.element)[0], 'Lab H2S');
  assert.equal(await host.pressSave(), true);
  assert.deepEqual(host.told.at(-1), { kind: 'ok', text: 'Renamed the printer Shop H2S to Lab H2S.' });
});

test('a printer\'s screen whose printer connector needs a restart says who restarts it and where, with Try again', async () => {
  const { section, host, server } = setUp();
  server.script('GET', /\/values$/, steps.answer(409, printersExample('printer-values-needs-restart.json')));
  host.draw(section, 'printer', { id: byName('Shop H2S').id });
  await settle();
  assert.ok(texts(host.element).includes("Shop needs a restart to take PenguinSlicer's update. Restart it on its computer, then try again."));
  assert.ok(control(host.element, 'Try again'));
});

test('a printer removed by another user while its screen is open: back to the list, saying so', () => {
  const { section, host, store } = setUp();
  host.draw(section, 'printer', { id: byName('Shop H2S').id });
  store.set({ printers: { ...LIST, printers: LIST.printers.filter((p) => p.name !== 'Shop H2S') } });
  assert.deepEqual(host.opened.at(-1), { section: 'printers', screen: 'list', params: { told: ['This printer is no longer in the configuration.'] } });
});

test('a printer connector\'s screen: its lines, its printers, the guide link, its rename and its removal\'s question', async () => {
  const { section, host } = setUp();
  host.draw(section, 'connector', { id: connectorNamed('Shop').id });
  assert.equal(host.titleText, 'Shop');
  assert.equal(host.line, 'Printer connector · Online');
  const all = texts(host.element);
  for (const expected of ['Runs on a Windows computer · Paired by Alex Chen on Nov 28', 'Garage P2S, Shop H2S', 'Moving this printer connector to another computer']) assert.ok(all.includes(expected), expected);
  assert.equal(control(host.element, 'Moving this printer connector to another computer').href, LINKS.moving);
  pressRemove(host);
  assert.equal(host.confirmation.question, 'Remove the printer connector Shop and its 2 printers? If it will not run again, delete it from that computer. Its files hold their access codes.');
  assert.equal(host.formSpec.remove.label, 'Remove this printer connector');
});

// ---- moving a printer connector to another of the user's configurations

const ME = choosingExample('wizard-front/me.json');
const OTHER = ME.configurations[2].id;
const SHOP = connectorNamed('Shop');
const menuOf = (host) => find(host.element, (n) => n.tagName === 'SELECT')[0];
const choose = (host, id) => { menuOf(host).value = id; for (const listener of menuOf(host).listeners.get('change')) listener({}); };
const lineOf = (host) => texts(find(host.element, (n) => n.className === 'msg info')[0] ?? { children: [] }).join('');
function setUpMove({ printers } = {}) {
  const page = setUp(printers ? { ...LIST, printers } : LIST);
  page.store.set({ user: ME.user, groups: ME.configurations, configurations: ME.configurations });
  page.host.draw(page.section, 'connector', { id: SHOP.id });
  page.patches = () => page.server.made('PATCH', /connectors\/d/).map((r) => JSON.parse(r.body));
  return page;
}

test('moving a printer connector: the field Configuration for a user with several, and who can send once another is chosen', () => {
  const { host, store } = setUpMove();
  const fields = find(host.element, (n) => n.tagName === 'LABEL').map((n) => n.textContent);
  assert.deepEqual(fields, ['Name', 'Configuration', 'Its printers']);
  assert.deepEqual(menuOf(host).children.map((o) => [o.value, o.textContent]), ME.configurations.map((c) => [c.id, c.name]));
  assert.equal(menuOf(host).value, GROUP);
  assert.equal(lineOf(host), '');
  assert.equal(host.formSpec.dirty(), false);
  choose(host, OTHER);
  assert.equal(lineOf(host), 'Everyone in FRC 1678 can send to Garage P2S and Shop H2S. They use the filaments and profiles of FRC 1678.');
  assert.equal(host.formSpec.dirty(), true);
  choose(host, ME.user.id);
  assert.equal(lineOf(host), 'Only you can send to Garage P2S and Shop H2S.');
  host.pressRevert();
  assert.deepEqual([menuOf(host).value, lineOf(host), host.formSpec.dirty()], [GROUP, '', false]);

  store.set({ printers: { ...LIST, printers: LIST.printers.filter((p) => p.name === 'Shop H2S'), answeredAt: 0 } });
  choose(host, OTHER);
  assert.equal(lineOf(host), 'Everyone in FRC 1678 can send to Shop H2S. It uses the filaments and profiles of FRC 1678.');
  store.set({ printers: { ...LIST, printers: [], answeredAt: 0 } });
  assert.equal(lineOf(host), '', 'nobody gains a printer');

  const one = setUp();
  one.store.set({ configurations: [ME.configurations[1]] });
  one.host.draw(one.section, 'connector', { id: SHOP.id });
  assert.equal(menuOf(one.host), undefined);
});

test('moving a printer connector: one request with what changed, then the list of the configuration shown', async () => {
  const moved = setUpMove();
  choose(moved.host, OTHER);
  assert.equal(await moved.host.pressSave(), true);
  assert.deepEqual(moved.patches(), [{ configuration: OTHER }]);

  const both = setUpMove();
  typeInto(inputs(both.host.element)[0], 'Workshop');
  choose(both.host, OTHER);
  const saving = both.host.pressSave();
  // the list without it may come before the answer
  both.store.set({ printers: { ...LIST, connectors: [], printers: [], answeredAt: 0 } });
  assert.deepEqual(both.host.opened, []);
  assert.equal(await saving, true);
  assert.deepEqual(both.patches(), [{ name: 'Workshop', configuration: OTHER }]);
  assert.deepEqual(both.host.opened, [{ section: 'printers', screen: 'list', params: { told: ['Renamed the printer connector Shop to Workshop.', 'Moved the printer connector Workshop to FRC 1678.'] } }]);
});

test('moving a printer connector: each refusal shown, what was chosen kept', async () => {
  for (const [code, status, message, remedy] of [
    ['front.group_not_allowed', 403, 'PenguinSlicer could not use that Onshape group.', 'Choose another.'],
    ['delivery.connector_name_taken', 409, 'The configuration already has a printer connector named Shop.', 'Choose another name.'],
    ['delivery.printer_name_taken', 409, 'The configuration already has a printer named Shop H2S.', 'Choose another name.'],
    ['delivery.too_many_connectors', 409, 'There are 20 printer connectors.', 'Remove one.'],
  ]) {
    const { host, server, patches } = setUpMove();
    server.script('PATCH', /connectors\/d/, steps.report({ ...errorReport('delivery.connector_name_taken'), code, message, remedy, retryable: false }, { status }));
    choose(host, OTHER);
    assert.equal(await host.pressSave(), false);
    assert.equal(patches().length, 1);
    assert.ok(texts(host.element).includes(`${message} ${remedy}`), code);
    assert.equal(menuOf(host).value, OTHER);
    assert.equal(host.refusals[0].what, message);
    assert.deepEqual(host.opened, []);
  }
  const { host, server } = setUpMove();
  server.refusePrinters('PATCH', /connectors\/d/, 'printer-connector-unknown.json');
  choose(host, OTHER);
  await host.pressSave();
  assert.deepEqual(host.opened.at(-1).params.told, ['This printer connector is no longer in the configuration.']);
});

test('Add a printer connector: its two steps, Pair off until typed, paired back to the list with its line', async () => {
  const { section, host } = setUp();
  host.draw(section, 'pair');
  assert.equal(host.titleText, 'Add a printer connector');
  assert.equal(host.line, 'A new printer connector for 6238 (Popcorn Penguins)');
  const all = texts(host.element);
  assert.ok(all.includes('On a computer on the same network as the printer, run the printer connector. '));
  assert.ok(all.includes('Type the code the printer connector shows.'));
  assert.equal(control(host.element, 'How to run it').href, LINKS.run);
  // the task's one button is the foot's
  assert.deepEqual([host.formSpec.task, host.formSpec.button], ['Add a printer connector', 'Pair']);
  assert.equal(host.formSpec.valid(), false);
  const [code, name] = inputs(host.element);
  typeInto(code, '7K2 9QX');
  assert.equal(host.formSpec.dirty(), true, 'leaving asks once something is typed');
  typeInto(name, 'Garage');
  assert.equal(host.formSpec.valid(), true);
  assert.equal(await host.pressSave(), true);
  assert.deepEqual(host.opened.at(-1), { section: 'printers', screen: 'list', params: { told: ['The printer connector Garage is paired. Add its printers next.'] } });
});

test('Add a printer: the sentence on the two modes and its links, the four fields, connecting, then added back to the list', async () => {
  const { section, host, store, clock, server } = setUp();
  const shop = connectorNamed('Shop');
  host.draw(section, 'add', { connector: shop.id });
  assert.equal(host.titleText, 'Add a printer');
  assert.equal(host.line, 'A new printer on Shop');
  assert.ok(texts(host.element).includes('PenguinSlicer reaches a printer only when LAN Only Mode and Developer Mode are both on. '));
  assert.equal(control(host.element, 'What this changes on the printer').href, LINKS.whatChanges);
  assert.equal(control(host.element, 'Where to find these on the printer\'s screen').href, LINKS.whereToFind);
  assert.deepEqual([host.formSpec.task, host.formSpec.button, host.formSpec.valid()], ['Add a printer', 'Add printer', false]);
  const [name, serial, address, code] = inputs(host.element);
  typeInto(name, 'Bench H2S');
  typeInto(serial, '0938FE000000099');
  typeInto(address, '192.0.2.77');
  typeInto(code, '87654321');
  assert.equal(host.formSpec.valid(), true);
  const saving = host.pressSave();
  await settle();
  assert.ok(texts(host.element).includes(' Shop is connecting to the printer.'));
  assert.deepEqual([host.formSpec.saving, host.formSpec.valid()], ['Adding…', false]);
  const id = JSON.parse(server.made('POST', '/api/printer/printers')[0].body).addition;
  const printerId = printersExample('printer-add-accepted.json').printer;
  store.set({ printers: { ...LIST, additions: [{ id, printer: printerId, connector: shop.id, name: 'Bench H2S', state: 'added', result: 'applied', existing: null, by: { name: 'Alex Chen', you: true }, asked_at: '2026-12-17T20:00:00Z' }], answeredAt: clock.now() } });
  assert.deepEqual(host.opened.at(-1), { section: 'printers', screen: 'list', params: { told: ['Bench H2S is added. Everyone in 6238 (Popcorn Penguins) can now send to it.'] } });
  assert.equal(await saving, false);
});

test('Add a printer for a printer connector no longer listed goes back to the list', () => {
  const { section, host } = setUp();
  host.draw(section, 'add', { connector: 'd0000000000000000' });
  assert.deepEqual(host.opened.at(-1), { section: 'printers', screen: 'list', params: { told: ['This printer connector is no longer in the configuration.'] } });
});
