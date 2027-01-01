// The printers list (src/printer.js, createPrintersList; several printers' details, "The printer
// choice at the Send step"; contracts/wizard-front-server.md, "Old and new, for several
// printers"): GET /api/printers asked at the printer's status's rhythm, with the sliced plate on the
// Send step; a printer kept until two answers lack it, dropped at once when listed under `removed`
// or refused printer_was_removed; a list kept through one answer of a front server of before, and
// GET /api/printer read as the one printer against a front server of before. And the printer's
// status following the list: the chosen printer shown, nothing asked of GET /api/printer.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { PRINTER_POLL_S, ROW_SLOW_S } from '../src/page-constants.js';
import { chosenOf, createPrinterStatus, createPrintersList, keepPrinters, printersListOf, withoutAddresses } from '../src/printer.js';
import { createStore } from '../src/state.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer, choosingExample, errorReport, printerExample, printersExample, steps } from './fakes/front_server.js';

const LIST = choosingExample('wizard-front/printers-every-configuration.json');
const OF_ONE = printersExample('printers.json');
const ME = choosingExample('wizard-front/me.json');
const GROUP = ME.groups[0].id;
const ONLY_ME = ME.configurations[0].id;
const byName = (list) => [...list].sort((a, b) => (a.name < b.name ? -1 : 1));
const ids = (list) => list.map((p) => p.id);

function setUp({ server = new FakeFrontServer(), slice = () => null, withStatus = false } = {}) {
  const clock = new FakeClock();
  const store = createStore();
  store.set({ group: GROUP });
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const status = withStatus ? createPrinterStatus({ api, clock, store, plateSlice: slice }) : null;
  const list = createPrintersList({ api, clock, store, pollS: PRINTER_POLL_S, plateSlice: slice });
  return { clock, server, store, api, list, status };
}

const asked = (server, path = '/api/printers') => server.made('GET', path).length;

// ---- keepPrinters, the page's rules for a deploy

const P = (id, name) => ({ id, name });

test('a printer an answer lacks is kept once, and dropped when a second answer in a row lacks it', () => {
  const shown = [P('p1', 'B'), P('p2', 'A')];
  const first = keepPrinters({ shown, answer: { printers: [P('p1', 'B')], removed: [] } });
  assert.deepEqual(ids(first.printers), ['p2', 'p1']);
  assert.deepEqual(first.lacking, { p2: 1 });
  const second = keepPrinters({ shown: first.printers, lacking: first.lacking, answer: { printers: [P('p1', 'B')], removed: [] } });
  assert.deepEqual(ids(second.printers), ['p1']);
  assert.deepEqual(second.lacking, {});
});

test('a printer back in the next answer is counted afresh', () => {
  const first = keepPrinters({ shown: [P('p2', 'A')], answer: { printers: [], removed: [] } });
  const back = keepPrinters({ shown: first.printers, lacking: first.lacking, answer: { printers: [P('p2', 'A')], removed: [] } });
  assert.deepEqual(back.lacking, {});
  const again = keepPrinters({ shown: back.printers, lacking: back.lacking, answer: { printers: [], removed: [] } });
  assert.deepEqual(ids(again.printers), ['p2']);
});

test('a printer listed under removed, or dropped by the page, goes at once, even when an answer still lists it', () => {
  const shown = [P('p1', 'A'), P('p2', 'B'), P('p3', 'C')];
  const kept = keepPrinters({
    shown, dropped: new Set(['p3']),
    answer: { printers: [P('p2', 'B'), P('p3', 'C')], removed: [{ printer: 'p1', name: 'A', by: { name: 'Sam Rivera', you: false } }, { printer: 'p2', name: 'B', by: null }] },
  });
  assert.deepEqual(ids(kept.printers), []);
});

test('the printers are by name after case folding, then by id', () => {
  const kept = keepPrinters({ shown: [P('p9', 'alpha')], answer: { printers: [P('p2', 'Beta'), P('p1', 'Alpha')], removed: [] } });
  assert.deepEqual(ids(kept.printers), ['p1', 'p9', 'p2']);
});

// ---- asking

test('the list over every configuration is asked once started, kept in the store as given, and asked again every PRINTER_POLL_S', async () => {
  const { clock, server, store, list } = setUp();
  list.start();
  await clock.advance(0);
  assert.deepEqual(server.made('GET', '/api/printers').map((r) => r.path), ['/api/printers?configurations=all']);
  const printers = store.get().printers;
  assert.deepEqual(printers.printers, byName(LIST.printers));
  assert.deepEqual([printers.connectors, printers.additions, printers.removed], [LIST.connectors, LIST.additions, LIST.removed]);
  assert.deepEqual([printers.before, printers.slice, printers.answeredAt], [false, null, clock.now()]);
  await clock.advance(PRINTER_POLL_S * 1000 - 1);
  assert.equal(asked(server), 1);
  await clock.advance(1);
  assert.equal(asked(server), 2);
  assert.equal(printersListOf(store), list);
});

test('on the Send step with a sliced plate the list is asked for it, and at once when the slice changes', async () => {
  let slice = null;
  const { clock, server, store, list } = setUp({ slice: () => slice });
  list.start();
  await clock.advance(0);
  slice = '5e2b8c19';
  store.set({ step: 'send' });
  await clock.advance(0);
  assert.deepEqual(server.made('GET', /^\/api\/printers/).map((r) => r.path), ['/api/printers?configurations=all', '/api/printers?configurations=all&slice=5e2b8c19']);
  assert.equal(store.get().printers.slice, '5e2b8c19');
});

test('refresh asks at once and resolves once its answer is shown', async () => {
  const { clock, server, store, list } = setUp();
  list.start();
  await clock.advance(0);
  const got = await list.refresh();
  assert.equal(asked(server), 2);
  assert.equal(got, store.get().printers);
});

test('a refusal other than of a front server of before keeps the list shown, and the asking goes on', async () => {
  const server = new FakeFrontServer();
  const { clock, store, list } = setUp({ server });
  list.start();
  await clock.advance(0);
  const shown = store.get().printers;
  server.script('GET', '/api/printers', steps.report(errorReport('front.not_signed_in')));
  await clock.advance(PRINTER_POLL_S * 1000);
  assert.equal(store.get().printers, shown);
  await clock.advance(PRINTER_POLL_S * 1000);
  assert.equal(asked(server), 3);
});

test('a printer dropped for printer_was_removed leaves the list at once and is not shown again', async () => {
  const { clock, store, list } = setUp();
  list.start();
  await clock.advance(0);
  const id = LIST.printers[1].id;
  list.dropped(id);
  assert.ok(!ids(store.get().printers.printers).includes(id));
  await clock.advance(PRINTER_POLL_S * 1000);
  assert.ok(!ids(store.get().printers.printers).includes(id));
});

test('a printer of another configuration chosen asks nothing and forgets nothing', async () => {
  const { clock, server, store, list } = setUp();
  list.start();
  await clock.advance(0);
  const shown = store.get().printers;
  store.set({ group: ONLY_ME });
  await clock.advance(0);
  assert.equal(store.get().printers, shown);
  assert.equal(asked(server), 1);
});

test('start resolves at the first answer, or once the first ask has been failing for long', async () => {
  for (const answered of [true, false]) {
    const server = new FakeFrontServer();
    if (!answered) server.script('GET', '/api/printers', ...Array.from({ length: 30 }, () => steps.drop()));
    const { clock, list } = setUp({ server });
    let heard = false;
    list.start().then(() => { heard = true; });
    await clock.advance(1000);
    assert.equal(heard, answered);
    await clock.advance(ROW_SLOW_S * 1000);
    assert.equal(heard, true);
  }
});

// ---- old and new together

test('a list of a front server of before choosing a printer speaks for the configuration asked alone, and the one then in use is asked at once', async () => {
  const server = new FakeFrontServer();
  const { clock, store, list } = setUp({ server });
  list.start();
  await clock.advance(0);
  const mine = LIST.printers.filter((p) => p.configuration === ONLY_ME).map((p) => p.id);
  server.serveAsChoosingBefore();
  await clock.advance(PRINTER_POLL_S * 1000 * 3);
  const shown = store.get().printers.printers;
  assert.deepEqual(ids(shown.filter((p) => p.configuration === ONLY_ME)), mine, 'another configuration\'s are kept');
  assert.deepEqual(ids(shown.filter((p) => p.configuration === GROUP)).sort(), ids(OF_ONE.printers).sort());
  const before = asked(server);
  store.set({ group: ONLY_ME });
  await clock.advance(0);
  assert.equal(asked(server), before + 1);
  assert.equal(server.made('GET', '/api/printers').at(-1).headers['x-penguinslicer-group'], ONLY_ME);
});

test('against a front server of before the list is GET /api/printer\'s one printer, and GET /api/printers is not asked again', async () => {
  const server = new FakeFrontServer({ printersBefore: true });
  const one = printerExample('printer-free.json');
  server.setPrinter(one);
  const { clock, store, list, status } = setUp({ server, withStatus: true });
  status.start();
  list.start();
  await clock.advance(0);
  assert.equal(list.before(), true);
  assert.equal(asked(server, '/api/printer'), 1);
  assert.deepEqual(store.get().printers.printers, [withoutAddresses(one.printer)]);
  assert.equal(store.get().printers.before, true);
  await clock.advance(PRINTER_POLL_S * 1000 * 3);
  assert.equal(asked(server), 1);
  assert.equal(asked(server, '/api/printer'), 4);
});

test('against a front server of before the one printer carries no IP address anywhere', async () => {
  for (const name of ['printer-followed.json', 'printer-unreachable-no-answer.json', 'printer-free.json']) {
    const server = new FakeFrontServer({ printersBefore: true });
    server.setPrinter(printerExample(name));
    const { clock, store, list, status } = setUp({ server, withStatus: true });
    status.start();
    list.start();
    await clock.advance(0);
    const [one] = store.get().printers.printers;
    assert.equal(store.get().printers.before, true, name);
    const text = JSON.stringify(one);
    assert.ok(!/\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b/.test(text), `${name}: ${text}`);
    assert.ok(!('address' in one), name);
    assert.equal(one.name, printerExample(name).printer.name, name);
  }
});

test('against a front server of before with no printer paired the list is empty', async () => {
  const server = new FakeFrontServer({ printersBefore: true });
  server.setPrinter(printerExample('printer-no-printer.json'));
  const { clock, store, list, status } = setUp({ server, withStatus: true });
  status.start();
  list.start();
  await clock.advance(0);
  assert.deepEqual(store.get().printers.printers, []);
});

test('a list once heard is kept through one answer of a front server of before, and the second in a row reads the front server as one of before', async () => {
  const server = new FakeFrontServer();
  const { clock, store, list } = setUp({ server });
  list.start();
  await clock.advance(0);
  const shown = store.get().printers;
  server.script('GET', '/api/printers', steps.report(errorReport('front.no_such_request')), steps.report(errorReport('front.no_such_request')));
  await clock.advance(PRINTER_POLL_S * 1000);
  assert.equal(store.get().printers, shown);
  assert.equal(list.before(), false);
  await clock.advance(PRINTER_POLL_S * 1000);
  assert.equal(list.before(), true);
  assert.equal(store.get().printers.before, true);
});

test('one answer of before between two of now keeps the list and counts afresh', async () => {
  const server = new FakeFrontServer();
  const { clock, list } = setUp({ server });
  list.start();
  await clock.advance(0);
  server.script('GET', '/api/printers', steps.report(errorReport('front.no_such_request')), steps.answer(200, LIST), steps.report(errorReport('front.no_such_request')));
  await clock.advance(PRINTER_POLL_S * 1000 * 3);
  assert.equal(list.before(), false);
});

// ---- the printer's status following the list

test('following the list, the printer\'s status shows the chosen printer and asks nothing of GET /api/printer', async () => {
  const { clock, server, store, list, status } = setUp({ withStatus: true });
  status.start();
  list.start();
  await clock.advance(0);
  assert.equal(asked(server, '/api/printer'), 0);
  // the first supported printer by name: Home P1S (Garage P2S is only sliced for)
  assert.equal(store.get().printerStatus.printer.name, 'Home P1S');
  assert.equal(store.get().printerStatus.answeredAt, store.get().printers.answeredAt);
  const h2s = LIST.printers.find((p) => p.name === 'Shop H2S');
  store.set({ plate: { target: { printer: h2s.id, name: h2s.name, model: h2s.model } } });
  assert.equal(store.get().printerStatus.printer.id, h2s.id);
  await clock.advance(PRINTER_POLL_S * 1000 * 2);
  assert.equal(asked(server, '/api/printer'), 0);
});

test('following the list, refresh asks the list and resolves with the printer\'s status', async () => {
  const { clock, server, store, list, status } = setUp({ withStatus: true });
  status.start();
  list.start();
  await clock.advance(0);
  const got = await status.refresh();
  assert.equal(asked(server), 2);
  assert.equal(got, store.get().printerStatus);
});

test('following the list with no supported printer, the printer\'s status shows no printer', async () => {
  const server = new FakeFrontServer();
  const p2s = LIST.printers.find((p) => p.model_standing === 'slicing_only');
  server.script('GET', '/api/printers', steps.answer(200, { ...LIST, printers: [p2s] }));
  const { clock, store, list, status } = setUp({ server, withStatus: true });
  status.start();
  list.start();
  await clock.advance(0);
  assert.equal(store.get().printerStatus.printer.state, 'no_printer');
});

test('chosenOf: the plate\'s target printer when listed and supported, else the first supported by name', () => {
  const printers = { printers: OF_ONE.printers };
  const h2s = OF_ONE.printers.find((p) => p.name === 'Shop H2S');
  const p1s = OF_ONE.printers.find((p) => p.name === 'Shop P1S');
  const p2s = OF_ONE.printers.find((p) => p.name === 'Garage P2S');
  const on = (id) => ({ plate: { target: id ? { printer: id } : { printer_type: { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' } } } });
  assert.equal(chosenOf(printers, on(null)).id, h2s.id);
  assert.equal(chosenOf(printers, on(p1s.id)).id, p1s.id);
  assert.equal(chosenOf(printers, on(p2s.id)).id, h2s.id);
  assert.equal(chosenOf(printers, on('p0000000000000000')).id, h2s.id);
  assert.equal(chosenOf({ printers: [p2s] }, on(null)), null);
  // with the table of settings read, a model the catalog offers no nozzle for is not supported
  assert.equal(chosenOf(printers, { ...on(null), settingsTable: { catalog: { printers: [] } } }), null);
});
