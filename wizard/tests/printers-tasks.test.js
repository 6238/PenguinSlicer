// A printer connector's screen and the two tasks of the Printers section, apart from their drawing
// (several printers' details, "The Printers section" and "The tasks' words"): a connector's
// rename and removal; Add a printer connector with its refusals and a pairing whose answer was
// lost; Add a printer with its addition id, every result's sentence, the resend while no result
// comes until 10 minutes after the press, and the fields kept in the tab's memory only. The Node
// fake front server on the fake clock.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { ADDITION_RESEND_FOR_S, createAddPrinterTask } from '../src/config/printers/add-printer-task.js';
import { createConnectorForm } from '../src/config/printers/connector-form.js';
import { ADDITION_ID_RE } from '../src/config/printers/ids.js';
import { createPairTask } from '../src/config/printers/pair-task.js';
import { createConfigurationView } from '../src/config/view.js';
import { createStore } from '../src/state.js';
import { FakeClock, settle } from './fakes/clock.js';
import { FakeFrontServer, choosingExample, errorReport, printersExample, steps } from './fakes/front_server.js';
import { LIST, byName, connectorNamed, stateOf } from './printers-fixtures.js';

const SHOP = connectorNamed('Shop');

function setUp(list = LIST) {
  const clock = new FakeClock(Date.parse('2026-12-17T20:00:00Z'));
  const server = new FakeFrontServer();
  const store = createStore();
  store.set(stateOf(clock, list));
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  let refreshed = 0;
  const printersList = { refresh() { refreshed += 1; } };
  return { clock, server, store, api, printersList, refreshed: () => refreshed };
}

// ---- a printer connector's screen

test('a printer connector\'s rename: one PATCH of its name, the green line, a taken name refused before sending', async () => {
  const { server, store, api, printersList } = setUp();
  const form = createConnectorForm({ api, store, connectorId: SHOP.id, printersList });
  assert.deepEqual(form.model().printers.map((p) => p.name), ['Garage P2S', 'Shop H2S']);
  form.setName('alex\'s HOUSE');
  assert.equal(form.model().nameProblem, 'Another printer connector of this Onshape group is named alex\'s HOUSE.');
  assert.equal(form.valid(), false);
  form.setName(' Workshop ');
  server.script('PATCH', /connectors\/d/, steps.answer(200, { connector: SHOP.id, name: 'Workshop', revision: 5 }));
  assert.deepEqual(await form.save(), { ok: true, lines: ['Renamed the printer connector Shop to Workshop.'] });
  const [patch] = server.made('PATCH', `/api/printer/connectors/${SHOP.id}`);
  assert.deepEqual(JSON.parse(patch.body), { name: 'Workshop' });
  assert.equal(patch.headers['x-penguinslicer-wizard'], '1');
  assert.equal(form.dirty(), false);
});

test('a printer connector\'s rename refused: taken by another user meanwhile, and the connector gone', async () => {
  const one = setUp();
  const form = createConnectorForm({ api: one.api, store: one.store, connectorId: SHOP.id });
  one.server.refusePrinters('PATCH', /connectors\/d/, 'printer-connector-name-taken.json');
  form.setName('Garage');
  assert.equal((await form.save()).ok, false);
  const example = printersExample('printer-connector-name-taken.json');
  assert.equal(form.model().nameProblem, `${example.message} ${example.remedy}`);

  const two = setUp();
  const gone = createConnectorForm({ api: two.api, store: two.store, connectorId: SHOP.id });
  two.server.refusePrinters('PATCH', /connectors\/d/, 'printer-connector-unknown.json');
  gone.setName('Garage');
  assert.deepEqual(await gone.save(), { ok: false, lines: [], gone: true });
  assert.equal(gone.model().gone, true);
});

test('Remove this printer connector: DELETE naming its pairing', async () => {
  const { server, store, api } = setUp();
  const form = createConnectorForm({ api, store, connectorId: SHOP.id });
  assert.deepEqual(await form.remove(), { ok: true });
  assert.deepEqual(server.made('DELETE', /connectors\/d/).map((r) => r.path), [`/api/printer/connectors/${SHOP.id}?pairing=2026-11-28T18%3A12%3A30Z`]);
  assert.equal(form.model().gone, true);
});

// ---- Add a printer connector

test('Add a printer connector: Pair off until a code and a free name, then one POST of both', async () => {
  const { server, store, api } = setUp();
  const task = createPairTask({ api, store });
  assert.equal(task.model().canPair, false);
  task.setCode(' 7K2-9QX ');
  task.setName('Shop');
  assert.equal(task.model().nameProblem, 'Another printer connector of this Onshape group is named Shop.');
  assert.equal(task.model().canPair, false);
  task.setName(' Garage ');
  assert.equal(task.model().canPair, true);
  const paired = await task.pair();
  assert.deepEqual(paired, { ok: true, name: 'Garage' });
  assert.deepEqual(JSON.parse(server.made('POST', '/api/printer/connectors')[0].body), { code: '7K2-9QX', name: 'Garage' });
  assert.equal(task.typed(), false, 'what was typed goes once paired');
});

test('added to the configuration shown: the printer connector, a printer on it, each named so', async () => {
  const { server, store, api, clock } = setUp();
  const me = choosingExample('wizard-front/me.json');
  store.set({ user: me.user, configurations: me.configurations });
  const onlyMe = createConfigurationView({ store, api, configuration: me.user.id });
  const task = createPairTask({ api: onlyMe.api, store: onlyMe.store });
  task.setCode('7K2-9QX');
  task.setName('Shop');
  assert.equal(task.model().nameProblem, null, 'the name is taken in the configuration in use alone');
  await task.pair();
  assert.equal(server.made('POST', '/api/printer/connectors')[0].headers['x-penguinslicer-group'], me.user.id);

  store.set({ printers: { ...choosingExample('wizard-front/printers-every-configuration.json'), answeredAt: clock.now() } });
  const house = onlyMe.store.get().printers.connectors[0];
  const added = createAddPrinterTask({ api: onlyMe.api, store: onlyMe.store, clock, connectorId: house.id });
  for (const [key, value] of Object.entries({ name: 'Bench H2S', serial: '0938FE000000099', address: '192.0.2.77', access_code: '87654321' })) added.set(key, value);
  const told = [];
  added.onDone(({ lines }) => told.push(...lines));
  added.add();
  await settle();
  const [request] = server.made('POST', '/api/printer/printers');
  assert.equal(request.headers['x-penguinslicer-group'], me.user.id);
  const { printers } = store.get();
  store.set({ printers: { ...printers, additions: [{
    id: JSON.parse(request.body).addition, printer: printersExample('printer-add-accepted.json').printer, connector: house.id, configuration: me.user.id,
    name: 'Bench H2S', state: 'added', result: 'applied', existing: null, by: { name: 'Alex Chen', you: true }, asked_at: '2026-12-17T20:00:00Z',
  }] } });
  assert.deepEqual(told, ['Bench H2S is added. Only you can send to it.']);
});

test('Add a printer connector refused: a wrong code under the fields, the code kept', async () => {
  const { server, store, api } = setUp();
  const task = createPairTask({ api, store });
  server.script('POST', '/api/printer/connectors', steps.report(errorReport('delivery.pairing_code_unknown'), { status: 404 }));
  task.setCode('ABC123');
  task.setName('Garage');
  assert.equal((await task.pair()).ok, false);
  assert.equal(task.model().message, 'The fake front server\'s sentence of what happened for delivery.pairing_code_unknown. The fake front server\'s sentence of what to do for delivery.pairing_code_unknown.');
  assert.equal(task.model().code, 'ABC123');
  server.refusePrinters('POST', '/api/printer/connectors', 'printer-too-many-connectors.json');
  assert.equal((await task.pair()).ok, false);
  assert.match(task.model().message, /20 printer connectors/);
});

test('a pairing whose answer was lost: the resend meets the wrong code, and the list shows it paired by this user', async () => {
  const { server, store, api, clock } = setUp();
  const task = createPairTask({ api, store });
  const list = { ...LIST, connectors: [...LIST.connectors, { ...SHOP, id: 'd0000000000000001', name: 'Garage', paired: { by: { name: 'Alex Chen', you: true }, at: '2026-12-17T20:00:00Z' } }] };
  server.script('POST', '/api/printer/connectors', steps.drop(), steps.report(errorReport('delivery.pairing_code_unknown'), { status: 404 }));
  server.script('GET', '/api/printers', steps.answer(200, list));
  task.setCode('ABC123');
  task.setName('Garage');
  const pairing = task.pair();
  await clock.advance(5_000);
  assert.deepEqual(await pairing, { ok: true, name: 'Garage' });
});

// ---- Add a printer

function addTask(context) {
  const task = createAddPrinterTask({ api: context.api, store: context.store, clock: context.clock, connectorId: SHOP.id, printersList: context.printersList, random: () => 0.5 });
  const done = [];
  task.onDone((d) => done.push(d));
  return { task, done };
}
function fill(task, fields = {}) {
  const all = { name: 'Bench H2S', serial: '0938FE000000099', address: '192.0.2.77', access_code: '87654321', ...fields };
  for (const [k, v] of Object.entries(all)) task.set(k, v);
}
// The printers list with this addition in `additions` (and its printer in `printers` once added).
function listWith(clock, addition, printer = null) {
  return { ...LIST, additions: [addition], printers: printer ? [...LIST.printers, printer] : LIST.printers, answeredAt: clock.now() };
}

test('Add a printer: off until every field is good, the addition id made at the press, the values trimmed', async () => {
  const context = setUp();
  const { task } = addTask(context);
  fill(task, { serial: '0938-FE' });
  assert.equal(task.model().problems.serial, 'A serial number has 8 to 32 letters and digits.');
  assert.equal(task.model().canAdd, false);
  fill(task, { name: 'garage h2s' });
  assert.equal(task.model().problems.name, 'Another printer of this Onshape group is named garage h2s.');
  fill(task, { address: ' 192.0.2.77 ' });
  assert.equal(task.model().canAdd, true);
  await task.add();
  const body = JSON.parse(context.server.made('POST', '/api/printer/printers')[0].body);
  assert.match(body.addition, ADDITION_ID_RE);
  assert.deepEqual({ ...body, addition: null }, {
    connector: SHOP.id, name: 'Bench H2S', addition: null,
    values: { serial: '0938FE000000099', address: '192.0.2.77', access_code: '87654321' },
  });
  assert.equal(task.model().waiting, true);
  assert.equal(task.model().canAdd, false, 'one addition at a time');
});

test('the result applied: the success lines, the fields gone', async () => {
  const context = setUp();
  const { task, done } = addTask(context);
  fill(task);
  await task.add();
  const id = JSON.parse(context.server.made('POST', '/api/printer/printers')[0].body).addition;
  const printerId = printersExample('printer-add-accepted.json').printer;
  const added = { ...byName('Shop H2S'), id: printerId, name: 'Bench H2S', serial_end: '0099', nozzle: { diameter_mm: 0.4, flow: 'standard' } };
  context.store.set({ printers: listWith(context.clock, { id, printer: printerId, connector: SHOP.id, name: 'Bench H2S', state: 'added', result: 'applied', existing: null, by: { name: 'Alex Chen', you: true }, asked_at: '2026-12-17T20:00:00Z' }, added) });
  assert.deepEqual(done.map((d) => d.lines), [[
    'Bench H2S is added. Everyone in 6238 (Popcorn Penguins) can now send to it.',
    'It reports a 0.4 mm standard nozzle, now in its list of nozzles. Add its other nozzles on its screen.',
  ]]);
  assert.equal(task.holdsValues(), false);
});

test('the result applied for a believed model and for a printer not supported', async () => {
  for (const [fields, expected] of [
    [{ model: 'Bambu Lab P1S', model_standing: 'believed' }, ['Bench H2S is added. Everyone in 6238 (Popcorn Penguins) can now send to it.', 'Watch the printer\'s own screen during the first prints.', 'It reports a 0.6 mm High Flow nozzle, now in its list of nozzles. Add its other nozzles on its screen.']],
    [{ model: 'Bambu Lab H2D', model_standing: 'two_nozzles' }, ['Bench H2S is added. PenguinSlicer cannot slice for or send to a printer with two nozzles yet.']],
  ]) {
    const context = setUp();
    const { task, done } = addTask(context);
    fill(task);
    await task.add();
    const printerId = printersExample('printer-add-accepted.json').printer;
    const added = { ...byName('Shop H2S'), id: printerId, name: 'Bench H2S', serial_end: '0099', ...fields };
    context.store.set({ printers: { ...LIST, additions: [], printers: [...LIST.printers, added], answeredAt: context.clock.now() } });
    assert.deepEqual(done[0].lines, expected);
  }
});

test('every other result: its sentences, the fields kept, and Add printer again makes a new addition id', async () => {
  const results = {
    rejected: ['The printer rejected the access code.', 'Check the access code on the printer\'s screen, then press Add printer again.'],
    address_silent: ['Nothing answered at that IP address within 15 seconds.', 'Check the IP address on the printer\'s screen, and that the printer is on.'],
    address_other_serial: ['The printer at that IP address has another serial number.', 'Check the serial number and the IP address on the printer\'s screen.'],
    already_added: ['The printer connector Shop already has this printer, as Shop H2S.'],
    not_accepting: ['The printer answered, but the printer connector could not connect to it.', 'Check that LAN Only Mode and Developer Mode are on.'],
    not_added: ['The printer connector Shop did not finish adding Bench H2S within 10 minutes.', 'Press Add printer again.'],
    removed: ['Sam Rivera removed Bench H2S before it was added.', 'Add it again to send to it.'],
  };
  for (const [result, lines] of Object.entries(results)) {
    const context = setUp();
    const { task } = addTask(context);
    fill(task);
    await task.add();
    const id = JSON.parse(context.server.made('POST', '/api/printer/printers')[0].body).addition;
    const printerId = printersExample('printer-add-accepted.json').printer;
    const list = listWith(context.clock, {
      id, printer: printerId, connector: SHOP.id, name: 'Bench H2S', state: 'ended', result,
      existing: result === 'already_added' ? byName('Shop H2S').id : null, by: { name: 'Alex Chen', you: true }, asked_at: '2026-12-17T20:00:00Z',
    });
    if (result === 'removed') list.removed = [{ printer: printerId, name: 'Bench H2S', by: { name: 'Sam Rivera', you: false } }];
    context.store.set({ printers: list });
    assert.deepEqual(task.model().message, { kind: 'error', lines }, result);
    assert.equal(task.model().fields.access_code, '87654321', 'the fields stay');
    assert.equal(task.model().canAdd, true);
    await task.add();
    const again = JSON.parse(context.server.made('POST', '/api/printer/printers')[1].body);
    assert.notEqual(again.addition, id, 'a new addition id');
    assert.deepEqual(again.values, { serial: '0938FE000000099', address: '192.0.2.77', access_code: '87654321' });
  }
});

test('the refusals of the request: a field\'s under it, the others as the message; nothing holds a value', async () => {
  const cases = [
    ['printer-serial-invalid.json', 'serial'], ['printer-name-taken.json', 'name'],
    ['printer-connector-offline.json', null], ['printer-too-many-printers.json', null],
  ];
  for (const [file, field] of cases) {
    const context = setUp();
    const { task } = addTask(context);
    context.server.refusePrinters('POST', '/api/printer/printers', file);
    fill(task);
    await task.add();
    const report = printersExample(file);
    const m = task.model();
    if (field) assert.equal(m.problems[field], `${report.message} ${report.remedy}`, file);
    else assert.deepEqual(m.message, { kind: 'error', lines: [report.message, report.remedy] }, file);
    assert.equal(m.waiting, false);
    assert.ok(!JSON.stringify(m.message ?? '').includes('87654321'));
  }
});

test('no result yet: sent again with the same id and values when two lists in a row lack it, by the retry waits, until 10 minutes after the press', async () => {
  const context = setUp();
  const { task } = addTask(context);
  fill(task);
  await task.add();
  const posts = () => context.server.made('POST', '/api/printer/printers');
  const first = posts()[0].body;
  const empty = () => context.store.set({ printers: { ...LIST, additions: [], answeredAt: context.clock.now() } });
  empty();
  await settle();
  assert.equal(posts().length, 1, 'one list without it is not enough');
  empty();
  await settle();
  assert.equal(posts().length, 2);
  assert.equal(posts()[1].body, first, 'the same addition, the same values');
  empty();
  empty();
  await settle();
  assert.equal(posts().length, 2, 'the next waits for the retry policy\'s wait');
  await context.clock.advance(2_000);
  empty();
  empty();
  await settle();
  assert.equal(posts().length, 3);
  await context.clock.advance(ADDITION_RESEND_FOR_S * 1000);
  empty();
  empty();
  await settle();
  assert.equal(posts().length, 3, 'never past 10 minutes after the press');
});

test('the fields go when the Onshape group changes, and the task never writes them to the page\'s state', async () => {
  const context = setUp();
  const { task } = addTask(context);
  fill(task);
  assert.ok(!JSON.stringify(context.store.get()).includes('87654321'));
  context.store.set({ group: 'another0000000000000000' });
  assert.equal(task.holdsValues(), false);
  assert.equal(task.model().gone, true);
});
