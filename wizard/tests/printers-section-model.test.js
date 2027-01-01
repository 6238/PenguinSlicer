// The Printers section's words, worked out from the printers list (several printers' details, "The
// Printers section"): the rows of printer connectors and printers, a printer that is not supported
// with its line, one printer on two printer connectors, a printer's line under its title (its
// connector online and offline), the fitted nozzle's lines and marks, the names' rules, and the
// two removal questions. Tested by table over made-up printers on the contract's example.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import {
  connectorAboutLine, connectorRows, connectorStatus, fittedOf, firstPrintsLine, flowsFor, nameProblem,
  nozzleWords, printerNamesTaken, printerTitleLine, removeConnectorQuestion, removePrinterQuestion,
  sameNozzle, sizesFor, stateWord, twoConnectorLines, unsupportedLine,
} from '../src/config/printers/printers-model.js';
import * as P from '../src/sentences/printers-sentences.js';
import { CATALOG, LIST, PT } from './printers-fixtures.js';

const ANSWERED = Date.parse('2026-12-17T20:00:00Z');       // 12:00 pm Pacific
const timing = { now: ANSWERED, answeredAt: ANSWERED, offsetMin: PT };
const byId = (id) => LIST.printers.find((p) => p.id === id);
const SHOP_H2S = byId('p2179899153f1b1a3');
const SHOP_P1S = byId('p5e0c3a9d17b84f62');
const GARAGE_P2S = byId('p9a4d7e2c05b1f836');
const SHOP = LIST.connectors.find((c) => c.name === 'Shop');
const HOUSE = LIST.connectors.find((c) => c.name === 'Alex\'s house');

test('the rows: each printer connector by name with its printers by name, their model, state and count of nozzles, and the printer connector when there are several', () => {
  const rows = connectorRows(LIST, CATALOG, timing);
  const onShop = { text: 'Printer connector: Shop', amber: false };
  assert.deepEqual(rows.map((r) => [r.name, r.status]), [['Alex\'s house', 'Online'], ['Shop', 'Online']]);
  assert.deepEqual(rows[0].printers.map((p) => [p.name, p.lines]), [
    ['Shop P1S', [{ text: 'Bambu Lab P1S · Printing 61%, Sam Rivera · 1 nozzle', amber: false }, { text: 'Printer connector: Alex\'s house', amber: false }]],
  ]);
  assert.deepEqual(rows[1].printers.map((p) => [p.name, p.supported, p.lines]), [
    ['Garage P2S', false, [{ text: 'PenguinSlicer cannot send to a Bambu Lab P2S yet. To slice for it, add a Bambu Lab P2S under For download.', amber: true }, onShop]],
    ['Shop H2S', true, [{ text: 'Bambu Lab H2S · Free · 2 nozzles', amber: false }, onShop]],
  ]);
});

test('a printer connector\'s status: online, offline since a time, a lower bound, not heard from, pairing', () => {
  const at = (fields) => connectorStatus({ ...SHOP, ...fields }, timing);
  assert.equal(at({}), 'Online');
  assert.equal(at({ state: 'offline', silent_for_s: 2880, silent_at_least: false }), 'Offline since 11:12 am');
  assert.equal(at({ state: 'offline', silent_for_s: 2880, silent_at_least: true }), 'Offline since at least 11:12 am');
  assert.equal(at({ state: 'offline', silent_for_s: null }), 'Offline');
  assert.equal(at({ state: 'not_heard_from' }), 'Not heard from since it was paired');
  assert.equal(at({ state: 'pairing' }), 'Pairing');
});

test('the state word of a printer: the icon\'s word, who sent a print, nozzle not known, you', () => {
  assert.equal(stateWord(SHOP_H2S, timing), 'Free');
  assert.equal(stateWord(SHOP_P1S, timing), 'Printing 61%, Sam Rivera');
  assert.equal(stateWord({ ...SHOP_P1S, current: { ...SHOP_P1S.current, sender: { name: 'Alex Chen', you: true } } }, timing), 'Printing 61%, you');
  // a print seen at the printer, with no delivery job: nobody named
  assert.equal(stateWord({ ...SHOP_P1S, current: { ...SHOP_P1S.current, from_penguinslicer: false, sender: null } }, timing), 'Printing 61%');
  assert.equal(stateWord({ ...SHOP_H2S, nozzle: null }, timing), 'Nozzle not known');
  assert.equal(stateWord({ ...SHOP_H2S, state: 'offline' }, timing), 'Not connected');
});

test('a printer that is not supported: its line by standing, the model as the printer names it', () => {
  const line = (fields) => unsupportedLine({ ...SHOP_H2S, ...fields }, CATALOG);
  assert.equal(line({}), null);
  assert.equal(line({ model_standing: 'believed', model: 'Bambu Lab P1S' }), null);
  assert.equal(line({ model_standing: 'model_not_known', model: null }), 'Shop H2S has not told PenguinSlicer which Bambu Lab model it is.');
  assert.equal(line({ model_standing: 'two_nozzles', model: 'Bambu Lab H2D' }), 'PenguinSlicer cannot slice for or send to a printer with two nozzles yet.');
  assert.equal(line({ model_standing: 'not_in_catalog', model: 'Bambu Lab H2C' }), 'PenguinSlicer cannot slice for a Bambu Lab H2C.');
  assert.equal(line({ model_standing: 'slicing_only', model: 'Bambu Lab P2S' }), 'PenguinSlicer cannot send to a Bambu Lab P2S yet. To slice for it, add a Bambu Lab P2S under For download.');
  // a believed model with no offered nozzle, and one the catalog does not hold
  assert.equal(line({ model_standing: 'believed', model: 'Bambu Lab P1P' }), 'PenguinSlicer does not slice for a Bambu Lab P1P yet.');
  assert.equal(line({ model_standing: 'believed', model: 'Bambu Lab X9' }), 'PenguinSlicer cannot slice for a Bambu Lab X9.');
  assert.equal(firstPrintsLine(SHOP_P1S), 'Watch the printer\'s own screen during the first prints.');
  assert.equal(firstPrintsLine(SHOP_H2S), null);
});

test('one printer that may be on two printer connectors: the amber line under both, only when model and serial end are known and equal', () => {
  const twin = { ...SHOP_P1S, id: 'p1111111111111111', name: 'Bench P1S', serial_end: '3A9F' };
  const printers = [...LIST.printers, twin];
  const line = 'Bench P1S and Shop P1S are both Bambu Lab P1S printers with serial numbers ending 3A9F. If they are one printer, remove one of them.';
  assert.deepEqual(twoConnectorLines(SHOP_P1S, printers), [line]);
  assert.deepEqual(twoConnectorLines(twin, printers), [line]);
  assert.deepEqual(twoConnectorLines(SHOP_H2S, printers), []);
  const cases = [
    [{ model: null }, { model: null }],
    [{ serial_end: null }, { serial_end: null }],
    [{ model: 'Bambu Lab P1S' }, { model: 'Bambu Lab X1 Carbon' }],
    [{ serial_end: '3A9F' }, { serial_end: '3A9E' }],
  ];
  for (const [a, b] of cases) assert.deepEqual(twoConnectorLines({ ...SHOP_P1S, ...a }, [{ ...SHOP_P1S, ...a }, { ...twin, ...b }]), [], JSON.stringify([a, b]));
  const rows = connectorRows({ ...LIST, printers }, CATALOG, timing);
  assert.deepEqual(rows[0].printers.map((p) => p.lines.at(-1)), [{ text: line, amber: true }, { text: line, amber: true }]);
});

test('a printer\'s line under its title: its connector online and offline, the serial number\'s end until the three values show', () => {
  assert.equal(printerTitleLine(SHOP_H2S, SHOP, { catalogPrinters: CATALOG, ...timing }), 'Printer on Shop · Bambu Lab H2S · Free · Serial number ending 0001');
  assert.equal(printerTitleLine(SHOP_H2S, SHOP, { valuesShown: true, catalogPrinters: CATALOG, ...timing }), 'Printer on Shop · Bambu Lab H2S · Free');
  const away = { ...HOUSE, state: 'offline', silent_for_s: 2880, silent_at_least: false };
  assert.equal(printerTitleLine({ ...SHOP_P1S, state: 'offline', current: null }, away, { catalogPrinters: CATALOG, ...timing }), 'Printer on Alex\'s house (offline since 11:12 am) · Bambu Lab P1S · Not connected · Serial number ending 3A9F');
  // a printer that is not supported has no state word
  assert.equal(printerTitleLine(GARAGE_P2S, SHOP, { catalogPrinters: CATALOG, ...timing }), 'Printer on Shop · Bambu Lab P2S · Serial number ending 7C1E');
});

test('a printer connector\'s lines: its Onshape group and status, its computer and who paired it', () => {
  assert.equal(connectorAboutLine(SHOP, { offsetMin: PT }), 'Runs on a Windows computer · Paired by Alex Chen on Nov 28');
  assert.equal(connectorAboutLine({ ...HOUSE, connector_os: null }, { offsetMin: PT }), 'Paired by Sam Rivera on Dec 16');
  assert.equal(connectorAboutLine({ ...HOUSE, connector_os: null, paired: null }, { offsetMin: PT }), null);
});

test('the nozzles\' words, their sameness and the menus from the catalog', () => {
  assert.equal(nozzleWords({ diameter_mm: 0.6, flow: 'high_flow' }), '0.6 mm High Flow');
  assert.equal(nozzleWords({ diameter_mm: 0.4, flow: 'standard' }), '0.4 mm standard');
  assert.equal(nozzleWords({ diameter_mm: 0.2, flow: 'high_flow' }), '0.2 mm standard');
  assert.equal(nozzleWords({ diameter_mm: 0.4, flow: null }, { flowKnown: false }), '0.4 mm');
  assert.ok(sameNozzle({ diameter_mm: 0.4, flow: 'standard' }, { diameter_mm: 0.405, flow: 'standard' }));
  assert.ok(!sameNozzle({ diameter_mm: 0.4, flow: 'standard' }, { diameter_mm: 0.4, flow: 'high_flow' }));
  assert.deepEqual(sizesFor(CATALOG, 'Bambu Lab H2S'), [0.2, 0.4, 0.6, 0.8]);
  assert.deepEqual(flowsFor(CATALOG, 'Bambu Lab H2S', 0.2), ['standard']);
  assert.deepEqual(flowsFor(CATALOG, 'Bambu Lab H2S', 0.6), ['standard', 'high_flow']);
  assert.deepEqual(flowsFor(CATALOG, 'Bambu Lab P1S', 0.4), ['standard']);
  assert.deepEqual(sizesFor(CATALOG, 'Bambu Lab P1P'), []);
});

test('the fitted nozzle: its line above the rows and the mark of the row that matches, connected or not', () => {
  const of = (fields, connected = true) => fittedOf({ ...SHOP_H2S, ...fields }, { catalogPrinters: CATALOG, connector: 'Shop', connected });
  const listed = of({});
  assert.equal(listed.line, null);
  assert.equal(listed.mark, 'On Shop H2S now');
  assert.ok(listed.matches({ diameter_mm: 0.6, flow: 'high_flow' }));
  assert.equal(of({}, false).mark, 'Last reported by Shop H2S');
  assert.deepEqual(of({ nozzle: null }).line, { text: 'Shop H2S has not reported the nozzle fitted now. PenguinSlicer reads it when Shop reaches the printer.', amber: false });
  assert.deepEqual(of({ nozzle: { diameter_mm: 0.8, flow: 'high_flow' } }).line, { text: 'Shop H2S reports a 0.8 mm High Flow nozzle fitted now. It is not in this list.', amber: true });
  assert.deepEqual(of({ nozzle: { diameter_mm: 0.8, flow: 'high_flow' } }, false).line, { text: 'Shop H2S last reported a 0.8 mm High Flow nozzle. It is not in this list.', amber: true });
  assert.deepEqual(of({ nozzle: { diameter_mm: 0.8, flow: 'standard' } }).line, { text: 'PenguinSlicer cannot slice for a Bambu Lab H2S with a 0.8 mm standard nozzle.', amber: true });
  const p1p = fittedOf({ ...SHOP_H2S, model: 'Bambu Lab P1P', nozzle: { diameter_mm: 0.4, flow: 'standard' } }, { catalogPrinters: CATALOG, connector: 'Shop', connected: true });
  assert.deepEqual(p1p.line, { text: 'PenguinSlicer does not slice for a Bambu Lab P1P with a 0.4 mm standard nozzle yet.', amber: true });
  // a fitted nozzle with no flow agrees with a row of its size, and its mark says so
  const noFlow = of({ nozzle: { diameter_mm: 0.4, flow: null } });
  assert.equal(noFlow.line, null);
  assert.ok(noFlow.matches({ diameter_mm: 0.4, flow: 'standard' }));
  assert.equal(noFlow.mark, 'On Shop H2S now. It does not report the flow.');
});

test('a name: empty, too long, a control, format or direction character, taken by another printer or one being added', () => {
  const taken = printerNamesTaken(LIST, SHOP_H2S.id);
  assert.ok(taken.includes('Garage H2S'), 'a printer being added holds its name');
  assert.ok(!taken.includes('Bench A1'), 'a record being removed holds none');
  assert.ok(!taken.includes('Shop H2S'), 'its own name is free');
  const problem = (name) => nameProblem(name, taken, P.PRINTER_NAME_TAKEN);
  assert.equal(problem('  '), 'A name cannot be empty.');
  assert.equal(problem('x'.repeat(41)), 'A name has 1 to 40 characters.');
  assert.equal(problem(` ${'x'.repeat(40)} `), null);
  for (const c of ['\u0007', '‎', '‮', ' ']) assert.equal(problem(`Shop${c}H2S`), 'A name cannot hold that character.', JSON.stringify(c));
  assert.equal(problem(' shop p1s '), 'The configuration already has a printer named shop p1s.');
  assert.equal(problem('GARAGE H2S'), 'The configuration already has a printer named GARAGE H2S.');
  assert.equal(problem('Shop H2S'), null);
});

test('removing a printer: free, a print PenguinSlicer follows, a print seen at the printer', () => {
  assert.deepEqual(removePrinterQuestion(SHOP_H2S, '6238 (Popcorn Penguins)'), {
    question: 'Remove Shop H2S? Nobody in 6238 (Popcorn Penguins) can send to it until it is added again.', line: null,
  });
  assert.equal(removePrinterQuestion(SHOP_H2S, null).question, 'Remove Shop H2S? You cannot send to it until it is added again.', 'in Only me');
  assert.deepEqual(removePrinterQuestion(SHOP_P1S, '6238 (Popcorn Penguins)'), {
    question: 'Remove Shop P1S?', line: 'Sam Rivera\'s print on it keeps printing, but PenguinSlicer stops following it.',
  });
  assert.deepEqual(removePrinterQuestion({ ...SHOP_P1S, current: { ...SHOP_P1S.current, sender: null } }, 'x'), {
    question: 'Remove Shop P1S?', line: 'The print on it keeps printing, but PenguinSlicer stops following it.',
  });
});

test('removing a printer connector: its printers counted, each print going named, none', () => {
  const house = LIST.printers.filter((p) => p.printer_connector.id === HOUSE.id);
  assert.deepEqual(removeConnectorQuestion(HOUSE, house), {
    question: 'Remove the printer connector Alex\'s house and its 1 printer? If it will not run again, delete it from that computer. Its files hold their access codes.',
    line: 'Sam Rivera\'s print on Shop P1S keeps printing, but PenguinSlicer stops following it.',
  });
  const shop = LIST.printers.filter((p) => p.printer_connector.id === SHOP.id);
  assert.equal(removeConnectorQuestion(SHOP, shop).question, 'Remove the printer connector Shop and its 2 printers? If it will not run again, delete it from that computer. Its files hold their access codes.');
  assert.equal(removeConnectorQuestion(SHOP, shop).line, null);
  assert.deepEqual(removeConnectorQuestion(SHOP, [{ ...SHOP_P1S, current: { ...SHOP_P1S.current, sender: null } }]).line, 'The print on Shop P1S keeps printing, but PenguinSlicer stops following it.');
  assert.equal(removeConnectorQuestion(SHOP, []).question, 'Remove the printer connector Shop? If it will not run again, delete it from that computer.');
});
