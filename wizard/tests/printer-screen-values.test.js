// A printer's screen, apart from its drawing (several printers' details, "The Printers section",
// "The three values fetched for a printer's screen" and "A printer's form"): the three values
// fetched as the screen opens, in their four cases with Try again, kept in the form's memory only
// (never in the browser's storage, a report, a line or the page's state) and dropped when the
// screen closes or the Onshape group changes; one Save as one PATCH with only what changed and the
// press's save identifier, then one connection change; the first part saved and the second
// refused; the nozzles' rows. The Node fake front server on the fake clock.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { createPrinterForm } from '../src/config/printers/printer-form.js';
import { SAVE_ID_RE } from '../src/config/printers/ids.js';
import { createStore } from '../src/state.js';
import { FakeClock, settle } from './fakes/clock.js';
import { FakeFrontServer, errorReport, printersExample, steps } from './fakes/front_server.js';
import { CATALOG, GROUP, LIST, PT } from './printers-fixtures.js';
const SHOP_H2S = LIST.printers.find((p) => p.name === 'Shop H2S');
// Three values made up at run time, searched for in everything the page kept or sent.
const made = () => Math.random().toString(36).slice(2, 10).toUpperCase();
const VALUES = { serial: `0938${made()}`, address: `192.0.2.${10 + Math.floor(Math.random() * 200)}`, access_code: made() };

async function setUp({ values = steps.answer(200, VALUES), list = LIST } = {}) {
  const clock = new FakeClock(Date.parse('2026-12-17T20:00:00Z'));
  const server = new FakeFrontServer();
  if (values) server.script('GET', /\/values$/, values);
  const store = createStore();
  store.set({ group: GROUP, printers: { ...list, answeredAt: clock.now() }, settingsTable: { catalog: { printers: CATALOG } } });
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  let refreshed = 0;
  const printersList = { refresh() { refreshed += 1; } };
  const form = createPrinterForm({ api, store, clock, printerId: SHOP_H2S.id, printersList, offsetMin: PT });
  await settle();
  return { clock, server, store, api, form, refreshed: () => refreshed };
}

// The PATCH's answer, the name and nozzles the server kept.
const updated = (name, nozzles = SHOP_H2S.nozzles) => steps.answer(200, { printer: SHOP_H2S.id, name, revision: 6, nozzles });

// Every place the page could keep or send a value: its state and every request body but the
// connection change's own (which carries the typed value by design).
function leaks(store, server) {
  const kept = JSON.stringify(store.get());
  const sent = server.requests.filter((r) => r.path !== '/api/printer/connection-change').map((r) => r.body ?? '').join('\n');
  return Object.values(VALUES).filter((v) => kept.includes(v) || sent.includes(v));
}

// ---- the three values

test('the three values are asked as the screen opens and shown whole; the title\'s line drops the serial number\'s end', async () => {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  server.script('GET', /\/values$/, steps.hold());
  const store = createStore();
  store.set({ group: GROUP, printers: { ...LIST, answeredAt: clock.now() }, settingsTable: { catalog: { printers: CATALOG } } });
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const form = createPrinterForm({ api, store, clock, printerId: SHOP_H2S.id, offsetMin: PT });
  const asked = await server.arrived(1);
  assert.equal(asked.path, `/api/printer/printers/${SHOP_H2S.id}/values`);
  assert.equal(form.model().values.state, 'asking');
  assert.match(form.model().line, /Serial number ending 0001$/);
  asked.held.release(steps.answer(200, VALUES));
  await settle();
  const m = form.model();
  assert.deepEqual(m.values, { state: 'shown', serial: VALUES.serial });
  assert.equal(m.fields.address.shown, VALUES.address);
  assert.equal(m.fields.access_code.shown, VALUES.access_code);
  assert.equal(m.line, 'Printer on Shop · Bambu Lab H2S · Free');
  assert.deepEqual(leaks(store, server), []);
});

test('not connected, and no answer with Try again, which sends a new request; the page never asks again by itself', async () => {
  const offline = await setUp({ values: steps.answer(409, printersExample('printer-connector-offline.json')) });
  assert.equal(offline.form.model().values.state, 'not_connected');

  // a printer connector of before the update, which the relay answers for at once
  const old = await setUp({ values: steps.answer(409, printersExample('printer-values-needs-restart.json')) });
  assert.equal(old.form.model().values.state, 'needs_restart');
  await old.clock.advance(600_000);
  assert.equal(old.server.made('GET', /\/values$/).length, 1, 'never retried');

  const silent = await setUp({ values: steps.answer(504, printersExample('printer-values-no-answer.json')) });
  assert.equal(silent.form.model().values.state, 'no_answer');
  await silent.clock.advance(600_000);
  assert.equal(silent.server.made('GET', /\/values$/).length, 1, 'never retried');
  silent.form.tryAgain();
  await settle();
  assert.equal(silent.server.made('GET', /\/values$/).length, 2);
  assert.equal(silent.form.model().values.state, 'shown');

  // the front server stopped while the request waited: no answer, read as no answer
  const cut = await setUp({ values: steps.drop() });
  assert.equal(cut.form.model().values.state, 'no_answer');
  await cut.clock.advance(600_000);
  assert.equal(cut.server.made('GET', /\/values$/).length, 1);
});

test('the values go when the screen closes and when the Onshape group changes, and were never kept elsewhere', async () => {
  const one = await setUp();
  assert.ok(one.form.holdsValues());
  one.form.drop();
  assert.equal(one.form.holdsValues(), false);

  const two = await setUp();
  two.form.openField('access_code');
  two.form.type('access_code', VALUES.access_code);
  two.store.set({ group: 'another0000000000000000' });
  assert.equal(two.form.holdsValues(), false);
  assert.equal(two.form.model().gone, true);
  assert.deepEqual(leaks(two.store, two.server), []);
});

// ---- Save

test('one Save: one PATCH with only what changed and the press\'s save identifier, then the green lines', async () => {
  const { form, server, refreshed } = await setUp();
  assert.equal(form.dirty(), false);
  form.setName('Garage H2S');
  assert.equal(form.valid(), false, 'a printer being added holds that name');
  form.setName(' Lab H2S ');
  form.removeNozzle(1);
  form.addNozzle();
  assert.equal(form.dirty(), true);
  server.script('PATCH', /printers\/p/, updated('Lab H2S', [{ diameter_mm: 0.6, flow: 'high_flow' }, { diameter_mm: 0.2, flow: 'standard' }]));
  const result = await form.save();
  const [patch] = server.made('PATCH', `/api/printer/printers/${SHOP_H2S.id}`);
  assert.equal(patch.headers['x-penguinslicer-wizard'], '1');
  const body = JSON.parse(patch.body);
  assert.match(body.save, SAVE_ID_RE);
  assert.deepEqual({ ...body, save: null }, {
    save: null, name: 'Lab H2S',
    nozzles_added: [{ diameter_mm: 0.2, flow: 'standard' }],
    nozzles_removed: [{ diameter_mm: 0.4, flow: 'standard' }],
  });
  assert.deepEqual(result, { ok: true, lines: [
    'Renamed the printer Shop H2S to Lab H2S.',
    'Removed the 0.4 mm standard nozzle from Lab H2S.',
    'Added a 0.2 mm standard nozzle to Lab H2S.',
  ] });
  assert.equal(server.made('POST', '/api/printer/connection-change').length, 0, 'no change typed, none sent');
  assert.ok(refreshed() > 0, 'the printers list asked again');
  // the answer's list of nozzles is the form's now
  assert.equal(form.dirty(), false);
});

test('a PATCH whose answer was lost is sent again with the same save identifier', async () => {
  const { form, server, clock } = await setUp();
  server.script('PATCH', /printers\/p/, steps.drop(), updated('Lab H2S'));
  form.setName('Lab H2S');
  const saving = form.save();
  await clock.advance(5_000);
  assert.equal((await saving).ok, true);
  const patches = server.made('PATCH', /printers\/p/);
  assert.equal(patches.length, 2);
  assert.equal(patches[0].body, patches[1].body);
  // the next press makes a new identifier
  form.setName('Bench H2S');
  await form.save();
  assert.notEqual(JSON.parse(server.made('PATCH', /printers\/p/).at(-1).body).save, JSON.parse(patches[0].body).save);
});

test('the first part saved and the second refused (422), then rejected: the field keeps what was typed, a second Save sends only the change', async () => {
  const { form, server, store, clock } = await setUp();
  server.script('POST', '/api/printer/connection-change', steps.report({
    code: 'delivery.access_code_invalid', message: 'An access code has 8 characters.', remedy: 'Read it on the printer\'s screen again.', retryable: false, detail: 'x',
  }, { status: 422 }));
  server.script('PATCH', /printers\/p/, updated('Lab H2S'));
  form.setName('Lab H2S');
  form.openField('access_code');
  form.type('access_code', VALUES.access_code);
  const first = await form.save();
  assert.equal(first.ok, false);
  assert.deepEqual(first.lines, ['Renamed the printer Shop H2S to Lab H2S.'], 'the name stays saved');
  const m = form.model();
  assert.equal(m.fields.access_code.typed, VALUES.access_code, 'the field keeps what was typed');
  assert.equal(m.fields.access_code.line.text, 'An access code has 8 characters. Read it on the printer\'s screen again.');
  assert.equal(form.dirty(), true, 'Changes not saved, Save on for that field');

  // the second Save: only the connection change, accepted, then rejected by the printer
  const change = { id: 'c4e1a9b07d2f3c681', state: 'sending', results: { access_code: null }, by: { name: 'Alex Chen', you: true }, asked_at: '2026-12-17T20:00:00Z', other_serial_end: null };
  const renamed = { ...SHOP_H2S, name: 'Lab H2S', connection_change: change };
  server.script('POST', '/api/printer/connection-change', steps.answer(202, { printer: renamed }));
  const second = await form.save();
  assert.equal(second.ok, true);
  assert.equal(server.made('PATCH', /printers\/p/).length, 1, 'the name is not sent twice');
  const sent = JSON.parse(server.made('POST', '/api/printer/connection-change').at(-1).body);
  assert.deepEqual(sent, { printer: SHOP_H2S.id, values: { access_code: VALUES.access_code } });
  assert.equal(form.dirty(), false, 'clean while it waits');
  const list = (c) => ({ ...LIST, printers: LIST.printers.map((p) => (p.id === SHOP_H2S.id ? { ...renamed, connection_change: c } : p)), answeredAt: clock.now() });
  store.set({ printers: list(change) });
  assert.equal(form.model().fields.access_code.line.text, 'Sending the new access code to Shop.');
  store.set({ printers: list({ ...change, state: 'done', results: { access_code: 'rejected' } }) });
  const after = form.model();
  assert.equal(after.fields.access_code.line.text, 'Lab H2S rejected that access code. Read the access code on the printer\'s screen again and enter it.');
  assert.equal(after.fields.access_code.typed, VALUES.access_code, 'stays dirty');
  assert.equal(form.dirty(), true);
  assert.deepEqual(leaks(store, server), []);
});

test('an IP address applied: the sentence names the one typed, from the form\'s memory', async () => {
  const { form, server, store, clock } = await setUp();
  const change = { id: 'c4e1a9b07d2f3c681', state: 'sending', results: { address: null }, by: { name: 'Alex Chen', you: true }, asked_at: '2026-12-17T20:00:00Z', other_serial_end: null };
  server.script('POST', '/api/printer/connection-change', steps.answer(202, { printer: { ...SHOP_H2S, connection_change: change } }));
  form.openField('address');
  form.type('address', ' 192.0.2.250 ');
  assert.equal((await form.save()).ok, true);
  const list = (c) => ({ ...LIST, printers: LIST.printers.map((p) => (p.id === SHOP_H2S.id ? { ...SHOP_H2S, connection_change: c } : p)), answeredAt: clock.now() });
  store.set({ printers: list({ ...change, state: 'done', results: { address: 'applied' } }) });
  assert.equal(form.model().fields.address.line.text, 'Shop H2S is connected at 192.0.2.250.');
  assert.equal(form.model().fields.address.typed, null);
});

test('refusals of the PATCH: a taken name under the name, a removed printer closes the form', async () => {
  const taken = await setUp();
  taken.server.refusePrinters('PATCH', /printers\/p/, 'printer-name-taken.json');
  taken.form.setName('Bench H2S');
  assert.equal((await taken.form.save()).ok, false);
  assert.equal(taken.form.model().nameProblem, 'Another printer of this Onshape group is named Garage H2S. Choose another name.');

  const removed = await setUp();
  removed.server.refusePrinters('PATCH', /printers\/p/, 'printer-was-removed.json');
  removed.form.setName('Bench H2S');
  assert.deepEqual(await removed.form.save(), { ok: false, lines: [], gone: true });
  assert.equal(removed.form.model().gone, true);
});

test('the nozzles: a new row with free menus from the catalog, a repeated nozzle refused, Remove off on the last', async () => {
  const { form } = await setUp();
  form.addNozzle();
  let rows = form.model().nozzles.rows;
  assert.deepEqual(rows.map((r) => [r.words, r.isNew, r.mark]), [
    ['0.6 mm High Flow', false, 'On Shop H2S now'], ['0.4 mm standard', false, null], ['0.2 mm standard', true, null],
  ]);
  assert.deepEqual(rows[2].sizes, [0.2, 0.4, 0.6, 0.8]);
  assert.deepEqual(rows[2].flows, ['standard']);
  assert.equal(form.model().nozzles.canAdd, false, 'one new row at a time');
  form.setNozzle(2, { diameter_mm: 0.6, flow: 'high_flow' });
  assert.equal(form.model().nozzles.rows[2].problem, 'Shop H2S already has a 0.6 mm High Flow nozzle.');
  assert.equal(form.valid(), false);
  form.setNozzle(2, { diameter_mm: 0.8 });
  assert.deepEqual([form.model().nozzles.rows[2].words, form.valid()], ['0.8 mm High Flow', true], 'a flow the size has not falls to one it has');
  form.removeNozzle(2);
  form.removeNozzle(1);
  rows = form.model().nozzles.rows;
  assert.deepEqual(rows.map((r) => r.removeOff), [true]);
  form.removeNozzle(0);
  assert.equal(form.model().nozzles.rows.length, 1, 'a printer has at least one nozzle');
});

test('Remove this printer: one DELETE, and the screen is gone', async () => {
  const { form, server } = await setUp();
  assert.deepEqual(await form.remove(), { ok: true });
  assert.equal(server.made('DELETE', `/api/printer/printers/${SHOP_H2S.id}`).length, 1);
  assert.equal(form.model().gone, true);
  assert.equal(form.holdsValues(), false);
});

test('a printer that is not supported has no nozzles\' part; a printer missing from the list is gone', async () => {
  const unsupported = { ...LIST, printers: LIST.printers.map((p) => (p.id === SHOP_H2S.id ? { ...p, model_standing: 'two_nozzles', model: 'Bambu Lab H2D' } : p)) };
  const { form, store } = await setUp({ list: unsupported });
  assert.equal(form.model().nozzles, null);
  assert.deepEqual(form.model().notes, [{ text: 'PenguinSlicer cannot slice for or send to a printer with two nozzles yet.', amber: true }]);
  store.set({ printers: { ...LIST, printers: LIST.printers.filter((p) => p.id !== SHOP_H2S.id) } });
  assert.equal(form.model().gone, true);
});

test('another user\'s error report of any other kind shows as the form\'s message', async () => {
  const { form, server } = await setUp();
  server.script('PATCH', /printers\/p/, steps.report(errorReport('delivery.rate_limited'), { status: 429, retryAfter: 30 }));
  form.setName('Bench H2S');
  assert.equal((await form.save()).ok, false);
  assert.equal(form.model().formError, 'The fake front server\'s sentence of what happened for delivery.rate_limited. The fake front server\'s sentence of what to do for delivery.rate_limited.');
});
