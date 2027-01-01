// A Prusa on the page (contracts/wizard-front-server.md, "Prusa printers"; the design of Prusa
// printers): the kind chosen at Add a printer, what stands in place of the fields for each word of
// `adds` and how the fields come by themselves, each result and refusal of an addition; the printer's
// screen with its three values and their change; the case each outage reads as; and that no sentence
// shown for a Prusa names a thing of a Bambu Lab printer. A front server or a page of before is a
// Bambu Lab printer throughout.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { createPrintersSection } from '../src/config/printers/section.js';
import { createAddPrinterTask } from '../src/config/printers/add-printer-task.js';
import { createPrinterForm } from '../src/config/printers/printer-form.js';
import { removeConnectorQuestion } from '../src/config/printers/printers-model.js';
import { lineOf } from '../src/connection-change.js';
import { CASES, caseView, sendLines } from '../src/outage-model.js';
import { withAdds } from '../src/printer.js';
import { addsPrusa } from '../src/printer-kind.js';
import { detailsOf, iconOf } from '../src/printer-model.js';
import { currentCard, printCard } from '../src/printing.js';
import { createStore } from '../src/state.js';
import { FakeClock, settle } from './fakes/clock.js';
import { FakeConfigHost } from './fakes/config-host.js';
import { installDocument } from './fakes/dom.js';
import { FakeFrontServer, example, printersExample, steps } from './fakes/front_server.js';
import { CATALOG, PT, stateOf } from './printers-fixtures.js';

const LIST = example('wizard-front/printers-prusa.json');
const VALUES = example('wizard-front/printer-values-prusa.json');
const ADD = example('wizard-front/printer-add-request-prusa.json');
const [BENCH] = LIST.printers;
const MK4S = { ...BENCH, id: 'p7d4f1b0e5a28c396', name: 'Shop MK4S', serial_end: '9A1C', model: 'Prusa MK4S', stated_model: 'Prusa MK4', nozzle: { diameter_mm: 0.4, flow: null } };
const SHOP = LIST.connectors.find((c) => c.name === 'Shop');
const HOUSE = LIST.connectors.find((c) => c.name === "Alex's house");
const AT = Date.parse('2026-12-29T17:30:00Z');
const RESTART = '/docs/run-the-printer-connector#restart-it';
const RUN = '/docs/run-the-printer-connector#start-it';
const BAMBU_WORDS = /LAN Only|Developer Mode|access code|Bambu|WLAN|8883/i;

// The list with some fields of its printer connector Shop changed.
const shopIs = (fields, list = LIST) => ({ ...list, additions: [], connectors: list.connectors.map((c) => (c.id === SHOP.id ? { ...c, ...fields } : c)) });

function setUp(list = LIST) {
  const clock = new FakeClock(AT);
  const server = new FakeFrontServer();
  const store = createStore();
  store.set({
    ...stateOf(clock, list),
    settingsTable: { catalog: { printers: [...CATALOG, { name: 'Prusa MK3S+ 0.4 nozzle', model: 'Prusa MK3S+', nozzle_diameter_mm: 0.4, nozzle_flow: 'standard', offered: true }] } },
  });
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const answered = (next) => store.set({ printers: { ...next, answeredAt: clock.now() } });
  return { clock, server, store, api, answered };
}
function adding(context, { model = 'Prusa MK3S+' } = {}) {
  const task = createAddPrinterTask({ ...context, connectorId: SHOP.id });
  task.setKind('prusa');
  task.setPrusa(model);
  return task;
}
function fill(task) {
  task.set('name', BENCH.name);
  for (const [key, text] of Object.entries(ADD.values)) task.set(key, text);
}

// ---- Add a printer

test('a model of Prusa chosen: its fields, and the addition the contract gives, a password sent as typed', async () => {
  const context = setUp(shopIs({}));
  const task = adding(context, { model: ADD.model });
  assert.deepEqual([task.model().kinds, task.model().lacks, task.model().keys], [true, null, ['name', 'address', 'username', 'password']]);
  fill(task);
  task.set('username', ' maker ');
  const typed = ' two words ';
  task.set('password', typed);
  assert.equal(task.model().canAdd, false, 'the example\'s name is taken');
  task.set('name', ADD.name);
  await task.add();
  const sent = JSON.parse(context.server.made('POST', '/api/printer/printers')[0].body);
  assert.deepEqual({ ...sent, addition: ADD.addition }, { ...ADD, values: { ...ADD.values, password: typed } });
});

test('an MK3S+ is sent without a model, as a front server of before takes it', async () => {
  const context = setUp(shopIs({ adds: { prusa: 'yes' } }));
  const task = adding(context);
  fill(task);
  task.set('name', 'Third MK3S+');
  await task.add();
  const sent = JSON.parse(context.server.made('POST', '/api/printer/printers')[0].body);
  assert.deepEqual([sent.kind, 'model' in sent], ['prusa', false]);
});

test('a printer connector that knows the MK3S+ alone: said of the model chosen, and the MK3S+ still added', () => {
  const task = adding(setUp(shopIs({ adds: { prusa: 'yes', prusa_models: 'restart' } })), { model: 'Prusa CORE One L' });
  assert.equal(task.model().lacks.text, 'Shop cannot add a Prusa CORE One L yet. Restart it on its computer: it then brings itself up to date.');
  task.setPrusa('Prusa MK3S+');
  assert.equal(task.model().lacks, null);
  assert.equal(adding(setUp(shopIs({ adds: { prusa: 'yes' } })), { model: 'Prusa XL' }).model().lacks.text.slice(0, 32), 'Shop cannot add a Prusa XL yet. ', 'a front server of before');
});

test('Prusa with no model chosen: the fields, and Add printer off until one is; both kept while the maker is changed', () => {
  const task = adding(setUp(shopIs({})), { model: null });
  fill(task);
  task.set('name', 'Third');
  const { prusa, keys, lacks, canAdd } = task.model();
  assert.deepEqual([prusa, keys, lacks, canAdd], [null, ['name', 'address', 'username', 'password'], null, false]);
  task.setPrusa('Prusa XL');
  assert.equal(task.model().canAdd, true);
  task.setKind('bambu');
  assert.equal(task.model().canAdd, false, 'a Bambu Lab printer\'s other fields are empty');
  task.setKind('prusa');
  assert.deepEqual([task.model().prusa, task.model().fields.password, task.model().canAdd], ['Prusa XL', ADD.values.password, true]);
  task.setPrusa('');
  assert.deepEqual([task.model().prusa, task.model().canAdd], [null, false], 'back on Choose a model');
});

test('no model chosen: a printer connector that can add no Prusa is said at once, one that can add some when the model is', () => {
  const lacks = (adds, house = {}) => {
    const list = shopIs({ adds, connector_os: 'Windows' });
    return adding(setUp({ ...list, connectors: list.connectors.map((c) => (c.id === HOUSE.id ? { ...c, adds: house } : c)) }), { model: null }).model().lacks;
  };
  const none = { prusa: 'restart', prusa_models: 'restart' };
  assert.equal(lacks(none).text, 'Shop cannot add a Prusa printer yet. Restart it on its computer: it then brings itself up to date.');
  assert.equal(lacks({ prusa: 'yes', prusa_models: 'restart' }), null);
  // "can add it" is said of a printer connector that can add every model
  assert.deepEqual(lacks(none, { prusa: 'yes', prusa_models: 'yes' }).others.map((c) => c.name), [HOUSE.name]);
  assert.deepEqual(lacks(none, { prusa: 'yes', prusa_models: 'restart' }).others, []);
});

test('a front server of before names no kind: the field is not offered, and an addition carries none', async () => {
  const context = setUp(shopIs({ adds: undefined }));
  const task = createAddPrinterTask({ ...context, connectorId: SHOP.id });
  assert.equal(task.model().kinds, false);
  for (const [key, text] of Object.entries({ name: 'Third', serial: '0938FE000000099', address: '192.0.2.77', access_code: '87654321' })) task.set(key, text);
  await task.add();
  assert.ok(!('kind' in JSON.parse(context.server.made('POST', '/api/printer/printers')[0].body)));
});

test('each word of adds but yes: its text and link in place of the fields', () => {
  const rows = [
    ['restart', 'Windows', 'Shop cannot add a Prusa printer yet. Restart it on its computer: it then brings itself up to date.', RESTART],
    ['not_out', 'macOS', 'Shop cannot add a Prusa printer yet. The printer connector for a Mac that can add one is not out yet, so a restart does not help. Look here again later.', null],
    ['not_out', 'Linux', 'Shop cannot add a Prusa printer yet. The printer connector for a Linux computer that can add one is not out yet, so a restart does not help. Look here again later.', null],
    ['other_program', 'Windows', 'Shop cannot add a Prusa printer. Download the printer connector again and run it in place of this one.', RUN],
    ['not_known', null, 'Shop cannot add a Prusa printer yet. Restart it on its computer. If this line is still here after that, the printer connector that can add one is not out yet for that computer.', null],
    ['a word of later', 'Windows', 'Shop cannot add a Prusa printer yet. Restart it on its computer. If this line is still here after that, the printer connector that can add one is not out yet for that computer.', null],
  ];
  for (const [word, os, text, href] of rows) {
    const task = adding(setUp(shopIs({ adds: { prusa: word }, connector_os: os })));
    fill(task);
    const { lacks, canAdd } = task.model();
    assert.deepEqual([lacks.text, lacks.link?.href ?? null, lacks.others], [text, href, []], word);
    assert.equal(canAdd, false, word);
  }
});

test('the ability comes while the form is open: the fields come by themselves, what was typed kept', () => {
  const context = setUp(shopIs({ adds: { prusa: 'restart' } }));
  const task = adding(context);
  task.set('name', 'Third MK3S+');
  context.answered(shopIs({ adds: { prusa: 'yes' } }));
  assert.deepEqual([task.model().lacks, task.model().fields.name], [null, 'Third MK3S+']);
});

test('drawn: the maker first, a Prusa\'s model under it, the fields of the kind alone, and another printer connector that can add it', () => {
  installDocument();
  const context = setUp(shopIs({}));
  const section = createPrintersSection({ ...context, offsetMin: PT });
  class Host extends FakeConfigHost {
    constructor() { super({ context }); this.element = globalThis.document.createElement('section'); }
  }
  const host = new Host();
  const under = (node, test, out = []) => {
    if (test(node)) out.push(node);
    for (const child of node.children ?? []) under(child, test, out);
    return out;
  };
  const labels = () => under(host.element, (n) => !n.hidden && n.children?.[0]?.tagName === 'LABEL').map((n) => n.children[0].textContent);
  const said = () => under(host.element, (n) => Boolean(n.textContent)).map((n) => n.textContent).join('\n');
  host.draw(section, 'add', { connector: HOUSE.id });
  assert.deepEqual(labels(), ['Kind of printer', 'Name', 'Serial number', 'IP address', 'Access code']);
  const [kind, model] = under(host.element, (n) => n.tagName === 'SELECT');
  const choose = (menu, value) => { menu.value = value; for (const listener of menu.listeners.get('change')) listener({}); };
  assert.deepEqual(kind.children.map((o) => o.textContent), ['Bambu Lab', 'Prusa']);
  assert.deepEqual(model.children.map((o) => o.textContent), ['Choose a model', 'MK3S+', 'MK3.5', 'MK4', 'MK4S', 'MINI+', 'XL', 'CORE One', 'CORE One L']);
  assert.equal(model.children.find((o) => o.selected).textContent, 'Choose a model');
  choose(kind, 'prusa');
  assert.deepEqual(labels(), ['Kind of printer', 'Model']);
  assert.match(said(), /Alex's house cannot add a Prusa printer yet\. The printer connector for a Mac/);
  assert.match(said(), /Shop can add it\./);
  const [other] = under(host.element, (n) => n.tagName === 'BUTTON' && n.textContent === 'Add it to Shop');
  for (const listener of other.listeners.get('click')) listener({});
  assert.deepEqual(labels(), ['Kind of printer', 'Model', 'Name', 'IP address', 'Username', 'Password']);
  assert.equal(host.line, 'A new printer on Shop');
  choose(model, 'Prusa CORE One L');
  choose(kind, 'bambu');
  assert.ok(!labels().includes('Model'));
  choose(kind, 'prusa');
  assert.equal(model.value, 'Prusa CORE One L');
  assert.doesNotMatch(said().replace('Bambu Lab', ''), BAMBU_WORDS);
});

test('each result of an addition: the contract\'s two sentences, the fields kept', async () => {
  const rows = {
    rejected: ['PrusaLink rejected the username or the password.', 'Type the ones that open the PrusaLink page of the printer, then press Add printer again.'],
    address_silent: ['Nothing answered at that IP address within 15 seconds.', 'Check the IP address on the printer\'s screen, and that the printer and its Raspberry Pi are on.'],
    not_prusalink: ['What answered at that IP address is not PrusaLink.', 'Check the IP address on the printer\'s screen.'],
    other_model: ['The printer at that IP address is not a Prusa MK3S+.', 'Choose the right one under Model.'],
    printer_not_told: ['PrusaLink answered, but it has not reached its printer.', 'Check that the printer is on and that its cable to the Raspberry Pi is in place, then press Add printer again.'],
    prusalink_too_old: ['This PrusaLink is too old for PenguinSlicer.', 'Update PrusaLink to version 0.7 or later, then press Add printer again.'],
    already_added: ['The printer connector Shop already has this printer, as Bench MK3S+.'],
  };
  for (const [result, lines] of Object.entries(rows)) {
    const context = setUp(shopIs({}));
    const task = adding(context);
    fill(task);
    task.set('name', 'Third MK3S+');
    await task.add();
    const { addition } = JSON.parse(context.server.made('POST', '/api/printer/printers')[0].body);
    context.answered({ ...shopIs({}), additions: [{ ...LIST.additions[0], id: addition, result, existing: BENCH.id }] });
    assert.deepEqual(task.model().message, { kind: 'error', lines }, result);
    assert.equal(task.model().fields.password, ADD.values.password, result);
  }
});

test('a printer with its own PrusaLink: where its screen shows the login, and no Raspberry Pi', async () => {
  const rows = {
    rejected: ['PrusaLink rejected the username or the password.', 'Type the ones the printer\'s screen shows under Settings, Network, PrusaLink, then press Add printer again.'],
    address_silent: ['Nothing answered at that IP address within 15 seconds.', 'Check the IP address on the printer\'s screen, that the printer is on, and that PrusaLink is enabled there under Settings, Network, PrusaLink.'],
    printer_not_told: ['PrusaLink answered, but it did not say which printer it is.', 'Check that the printer has finished starting, then press Add printer again.'],
  };
  for (const [result, lines] of Object.entries(rows)) {
    const context = setUp(shopIs({}));
    const task = adding(context, { model: 'Prusa MK4S' });
    fill(task);
    task.set('name', 'Shop MK4S');
    await task.add();
    const { addition } = JSON.parse(context.server.made('POST', '/api/printer/printers')[0].body);
    context.answered({ ...shopIs({}), additions: [{ ...LIST.additions[0], id: addition, result }] });
    assert.deepEqual(task.model().message.lines, lines, result);
  }
  for (const outageCase of ['access_code_rejected', 'no_answer', 'connected_no_status']) {
    assert.doesNotMatch(JSON.stringify(view(out(outageCase, { model: MK4S.model }))), /Raspberry/, outageCase);
  }
});

test('another model than the chosen one, as the printer says: a line after adding and on its screen; its flow is not told', async () => {
  const catalog = ['standard', 'high_flow'].map((flow) => ({ name: 'Prusa MK4S 0.4 nozzle', model: 'Prusa MK4S', nozzle_diameter_mm: 0.4, nozzle_flow: flow, offered: true }));
  const context = setUp(shopIs({}));
  context.store.set({ settingsTable: { catalog: { printers: catalog } } });
  const task = adding(context, { model: 'Prusa MK4S' });
  const told = [];
  task.onDone(({ lines }) => told.push(...lines));
  fill(task);
  task.set('name', 'Shop MK4S');
  await task.add();
  const { printer } = printersExample('printer-add-accepted.json');
  context.answered({ ...shopIs({}), printers: [BENCH, { ...MK4S, id: printer }] });
  assert.deepEqual(told.slice(1), [
    'Watch the printer\'s own screen during the first prints.', 'The printer says that it is a Prusa MK4.',
    'PrusaLink does not say whether its nozzle is High Flow. If it is, choose Shop MK4S here and add that nozzle.',
  ]);
  const form = createPrinterForm({ ...context, printerId: printer, offsetMin: PT });
  assert.ok(form.model().notes.some((n) => n.text === 'The printer says that it is a Prusa MK4.'));
});

test('added: the lines, with no word of other nozzles, since the printer type has one', async () => {
  const context = setUp(shopIs({}));
  const task = adding(context);
  const told = [];
  task.onDone(({ lines }) => told.push(...lines));
  fill(task);
  task.set('name', 'Third MK3S+');
  await task.add();
  const { printer } = printersExample('printer-add-accepted.json');
  context.answered({ ...shopIs({}), printers: [BENCH, { ...BENCH, id: printer, name: 'Third MK3S+', serial_end: '9A1C' }] });
  assert.deepEqual(told, ['Third MK3S+ is added. Everyone in 6238 (Popcorn Penguins) can now send to it.', 'Watch the printer\'s own screen during the first prints.']);
  assert.equal(task.holdsValues(), false);
});

test('each refusal of the request: under its field, or the message', async () => {
  for (const [name, status, field] of [
    ['printer-username-invalid.json', 422, 'username'], ['printer-password-invalid.json', 422, 'password'], ['printer-add-connector-lacks-kind.json', 409, null],
  ]) {
    const report = example(`wizard-front/${name}`);
    const context = setUp(shopIs({}));
    context.server.script('POST', '/api/printer/printers', steps.report(report, { status }));
    const task = adding(context);
    fill(task);
    task.set('name', 'Third MK3S+');
    await task.add();
    if (field) assert.equal(task.model().problems[field], `${report.message} ${report.remedy}`);
    else assert.deepEqual(task.model().message.lines, [report.message, report.remedy]);
  }
});

// ---- the printer's screen

async function screen(context) {
  const form = createPrinterForm({ ...context, printerId: BENCH.id, offsetMin: PT });
  await settle();
  return form;
}

test('its screen: the IP address, username and password shown, the serial number\'s end in the title\'s line, no nozzle to add', async () => {
  const context = setUp();
  context.server.script('GET', /\/values$/, steps.answer(200, VALUES));
  const m = (await screen(context)).model();
  assert.deepEqual(Object.entries(m.fields).map(([key, f]) => [key, f.shown]), Object.entries(VALUES));
  assert.equal(m.line, 'Printer on Shop · Prusa MK3S+ · Free · Serial number ending 7F2K');
  assert.deepEqual([m.nozzles.rows.map((r) => r.words), m.nozzles.canAdd], [['0.4 mm standard'], false]);
});

test('a new username and password: one change of both; refused, said once, and both kept', async () => {
  const context = setUp();
  context.server.script('GET', /\/values$/, steps.answer(200, VALUES));
  const change = { id: 'c4e1a9b07d2f3c681', state: 'sending', results: { username: null, password: null }, by: { name: 'Alex Chen', you: true }, asked_at: '2026-12-29T17:30:00Z' };
  context.server.script('POST', '/api/printer/connection-change', steps.answer(202, { printer: { ...BENCH, connection_change: change } }));
  const form = await screen(context);
  const asked = example('wizard-front/printer-connection-change-request-prusa.json');
  for (const [key, text] of Object.entries(asked.values)) { form.openField(key); form.type(key, text); }
  assert.equal((await form.save()).ok, true);
  assert.deepEqual(JSON.parse(context.server.made('POST', '/api/printer/connection-change')[0].body), asked);
  const refused = { ...change, state: 'done', results: Object.fromEntries(['username', 'password'].map((key) => [key, 'rejected'])) };
  context.answered({ ...LIST, printers: [{ ...BENCH, connection_change: refused }] });
  const { fields } = form.model();
  assert.deepEqual([fields.username.typed, fields.password.typed], [asked.values.username, asked.values.password]);
  assert.equal(fields.username.line, null);
  assert.equal(fields.password.line.text, 'PrusaLink rejected the username or the password. Type the ones that open the PrusaLink page of the printer.');
});

test('its printer connector cannot use a Prusa: said in place of the values, which are asked for once it can', async () => {
  const context = setUp(shopIs({ adds: { prusa: 'restart' } }));
  context.server.script('GET', /\/values$/, steps.report(example('wizard-front/printer-send-connector-lacks-kind.json'), { status: 409 }), steps.answer(200, VALUES));
  const form = await screen(context);
  assert.deepEqual(form.model().values.lacks, {
    text: 'Shop cannot use a Prusa printer yet. Restart it on its computer: it then brings itself up to date.',
    link: { text: 'How to restart the printer connector', href: RESTART },
  });
  context.answered(shopIs({ adds: { prusa: 'yes' } }));
  await settle();
  assert.equal(form.model().fields.username.shown, VALUES.username);
});

test('the line of a change, for each result and end', () => {
  const line = (key, result, state = 'done', you = true) => lineOf(key, {
    printer: { ...BENCH, connection_change: { id: 'c1', state, results: { [key]: result }, by: { name: 'Sam Rivera', you }, asked_at: '2026-12-29T17:20:00Z' } },
    mine: { id: you ? 'c1' : 'c0', key, address: '192.0.2.61' }, now: AT, offsetMin: PT,
  }).text;
  assert.equal(line('username', 'applied'), 'Bench MK3S+ accepted the new username.');
  assert.equal(line('password', 'pending'), 'PenguinSlicer cannot connect to Bench MK3S+ right now. It will try the new password as soon as PrusaLink answers.');
  assert.equal(line('password', 'rejected', 'done', false), 'Sam Rivera entered a new password at 9:20 am. PrusaLink rejected it.');
  assert.equal(line('password', null, 'forgotten'), 'Shop restarted before it could try the new password. Enter the password again.');
  assert.equal(line('address', 'not_prusalink'), 'What answered at 192.0.2.61 is not PrusaLink. Read the IP address on the printer\'s screen again and enter it.');
  assert.equal(line('address', 'rejected'), 'PrusaLink rejected the username or the password. Type the ones that open the PrusaLink page of the printer.');
  assert.equal(line('address', 'rejected', 'done', false), 'Sam Rivera entered a new IP address at 9:20 am. PrusaLink rejected it.');
  assert.equal(line('address', 'pending'), 'PenguinSlicer cannot connect to Bench MK3S+ right now. It will try the new IP address as soon as PrusaLink answers.');
});

test('removing a printer connector names what its files hold, by the kinds of its printers', () => {
  const held = (printers) => removeConnectorQuestion(SHOP, printers).question.split('Its files hold their ')[1];
  assert.deepEqual([held([BENCH]), held([{ ...BENCH, kind: undefined }]), held([BENCH, { ...BENCH, kind: 'bambu' }])], ['passwords.', 'access codes.', 'access codes and passwords.']);
});

// ---- a Prusa that cannot be connected to

const out = (name, fields = {}, connectors = LIST.connectors) => withAdds([{
  ...BENCH, state: name === 'connector_lacks_kind' ? 'offline' : 'unreachable', outage: { case: name, lost_at: '2026-12-29T17:15:00Z' }, ...fields,
}], connectors)[0];
const view = (printer) => caseView(printer, { now: AT, offsetMin: PT });

test('PrusaLink answers and the printer does not: its sentence, and what to check', () => {
  const v = view(out('prusalink_without_printer'));
  assert.deepEqual([v.case, v.first, v.steps.map((s) => s.text)], [
    'prusalink_without_printer', 'PrusaLink answers, but the printer does not.', ['Check that the printer is on and that its cable to the Raspberry Pi is in place.'],
  ]);
});

test('what is at the IP address of a Prusa: said as far as it was seen', () => {
  const first = (name, seen) => view(out(name, { outage: { case: name, lost_at: '2026-12-29T17:15:00Z', ...seen } })).first;
  const port = (word, reason) => first('printer_not_accepting', { ports: { status_port: word, file_port: 'not_read' }, last_reason: reason });
  const silent = 'PrusaLink did not answer at the IP address of Bench MK3S+.';
  assert.equal(port('open', 'other'), 'What answers at the IP address of Bench MK3S+ is not PrusaLink.');
  assert.deepEqual([port('refused', 'refused'), port('silent', 'timeout'), port('open', 'timeout'), first('printer_not_accepting', {})], [silent, silent, silent, silent]);
  assert.equal(first('other_device', { device: 'printer' }), 'A different printer is at the IP address of Bench MK3S+.');
  assert.equal(first('other_device', { device: 'other' }), 'The device at the IP address of Bench MK3S+ has a different hardware address than before.');
});

test('a printer connector put back to a program that cannot use a Prusa: Not connected, with the text of its word, on the details and the Send step', () => {
  for (const [word, os, text, href] of [
    ['restart', 'Windows', 'Shop cannot use a Prusa printer yet. Restart it on its computer: it then brings itself up to date.', RESTART],
    ['not_out', 'macOS', 'Shop cannot use a Prusa printer yet. The printer connector for a Mac that can use one is not out yet, so a restart does not help. Look here again later.', undefined],
    ['other_program', 'Windows', 'Shop cannot use a Prusa printer. Download the printer connector again and run it in place of this one.', RUN],
    ['not_known', null, 'Shop cannot use a Prusa printer yet. Restart it on its computer. If this line is still here after that, the printer connector that can use one is not out yet for that computer.', undefined],
  ]) {
    const printer = out('connector_lacks_kind', { connector_os: os }, shopIs({ adds: { prusa: word } }).connectors);
    assert.equal(iconOf(printer, { now: AT }).text, 'Not connected');
    const { rows } = detailsOf(printer, { now: AT, offsetMin: PT });
    assert.deepEqual([rows[0].note, rows[0].link?.href], [text, href], word);
    assert.ok(!rows.some((r) => r.heading || r.steps), word);
    const lines = sendLines(view(printer), { now: AT, offsetMin: PT });
    assert.equal(lines.what, text.slice(0, text.indexOf('.') + 1));
  }
});

test('the track of its print has no Preparing, for the sender and for another user', () => {
  const steps = [['Sending', 'done'], ['Starting', 'done'], ['Printing', 'now'], ['Done', '']];
  const printing = { ...BENCH, state: 'printing', current: { percent: 12, printer_stages_seen: ['printing'], started_at_printer: true } };
  const report = { state: 'running', stage: 'printing', percent: 12, printer_stages_seen: ['printing'] };
  const job = { id: 'j1', report, arrivedAt: AT, sentAt: AT, busy: null, refusal: null };
  for (const card of [currentCard(printing, { answeredAt: AT, offsetMin: PT }), printCard(job, { printer: printing, offsetMin: PT })]) {
    assert.deepEqual(card.track.map((s) => [s.label, s.state]), steps);
  }
});

test('no case of a Prusa names a thing of a Bambu Lab printer, and each says what happened and what to do', () => {
  for (const name of [...CASES, 'connector_needs_restart', 'prusalink_without_printer']) {
    const v = view(out(name, { state: name === 'connector_offline' || name === 'connector_needs_restart' ? 'offline' : 'unreachable', silent_for_s: 300 }));
    const text = [v.first, ...v.paragraphs, v.computer, ...v.steps.map((s) => s.text), v.works, ...v.trouble].join(' ');
    assert.equal(v.case, name);
    assert.doesNotMatch(text, BAMBU_WORDS, name);
    assert.ok(v.first && v.steps.length, name);
  }
  assert.equal(addsPrusa({}), null);
});
