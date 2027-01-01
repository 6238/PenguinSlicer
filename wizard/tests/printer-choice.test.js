// The printer choice's pure functions (src/printer-choice.js; several printers' details, "Which
// printer a plate starts on" and "The printer choice at the Send step"): `supported` by a row for
// every standing, the states' mapping failing on any state the contract names that it does not,
// the plate's target rule, `defaultNozzle` and the key of a printer type and nozzle, by table.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import {
  BUILT_IN_TARGET, CHOICE_STATES, MODEL_STANDINGS, choiceStateOf, defaultNozzle, isConnected,
  sliceKey, supported, targetFor,
} from '../src/printer-choice.js';
import { PRINTER_STATES } from '../src/printer-model.js';

const row = (model, d, flow, offered = true) => ({ name: `${model} ${d} nozzle`, nozzle_flow: flow, model, nozzle_diameter_mm: d, offered });
const CATALOG = [
  row('Bambu Lab H2S', 0.4, 'standard'), row('Bambu Lab H2S', 0.4, 'high_flow'),
  row('Bambu Lab H2S', 0.6, 'standard'), row('Bambu Lab H2S', 0.6, 'high_flow'),
  row('Bambu Lab P1S', 0.4, 'standard'), row('Bambu Lab P1S', 0.6, 'standard'),
  row('Bambu Lab A1', 0.4, 'standard'),
  row('Bambu Lab X1 Carbon', 0.4, 'standard'), row('Bambu Lab X1 Carbon', 0.8, 'standard', false),
];
const STD4 = { diameter_mm: 0.4, flow: 'standard' };
const HF6 = { diameter_mm: 0.6, flow: 'high_flow' };

function printer(id, name, more = {}) {
  return { id, name, state: 'free', model: 'Bambu Lab H2S', model_standing: 'seen', nozzle: STD4, nozzles: [STD4], ...more };
}

// ---- supported ------------------------------------------------------------------------------

test('every standing other Bambu Lab models name has a row, and only seen and believed are supported', () => {
  assert.deepEqual([...MODEL_STANDINGS].sort(),
    ['believed', 'model_not_known', 'not_in_catalog', 'seen', 'slicing_only', 'two_nozzles']);
  const rows = {
    seen: true, believed: true, slicing_only: false, two_nozzles: false, not_in_catalog: false, model_not_known: false,
  };
  assert.deepEqual(Object.keys(rows).sort(), [...MODEL_STANDINGS].sort());
  for (const [standing, expected] of Object.entries(rows)) {
    assert.equal(supported(printer('p1', 'A', { model_standing: standing }), CATALOG), expected, standing);
  }
});

test('a supported standing needs a model the catalog offers a nozzle for; the fitted nozzle never matters', () => {
  assert.equal(supported(printer('p1', 'A', { model: 'Bambu Lab H2D' }), CATALOG), false);
  assert.equal(supported(printer('p1', 'A', { model: null }), CATALOG), false);
  assert.equal(supported(printer('p1', 'A', { model: 'Bambu Lab A1', nozzle: HF6 }), CATALOG), true);
  assert.equal(supported(printer('p1', 'A', { nozzle: null }), CATALOG), true);
  assert.equal(supported(printer('p1', 'A', { model_standing: undefined }), CATALOG), false);
  assert.equal(supported(null, CATALOG), false);
});

// ---- the states -----------------------------------------------------------------------------

test('the mapping names every state the printer object can hold, and nothing else', () => {
  assert.deepEqual(Object.keys(CHOICE_STATES).sort(), [...PRINTER_STATES].sort());
});

const STATE_ROWS = {
  free: 'free', sending: 'printing', starting: 'printing', preparing: 'printing', printing: 'printing',
  waiting_for_person: 'printing', heating: 'printing', failed: 'free', offline: 'not_connected',
  unreachable: 'not_connected', not_heard_from: 'waiting', not_understood: 'not_understood', no_printer: null,
};
test('each state maps to its row of the printer choice; a nozzle not known comes first', () => {
  assert.deepEqual(Object.keys(STATE_ROWS).sort(), [...PRINTER_STATES].sort());
  for (const [state, expected] of Object.entries(STATE_ROWS)) {
    assert.equal(choiceStateOf(printer('p1', 'A', { state })), expected, state);
    if (expected !== null) assert.equal(choiceStateOf(printer('p1', 'A', { state, nozzle: null })), 'nozzle_not_known', state);
  }
  assert.throws(() => choiceStateOf(printer('p1', 'A', { state: 'made_up' })), /made_up/);
});

test('connected is a state neither offline, unreachable nor not heard from', () => {
  for (const state of PRINTER_STATES) {
    assert.equal(isConnected({ state }), !['offline', 'unreachable', 'not_heard_from', 'no_printer'].includes(state), state);
  }
});

// ---- the plate's target ---------------------------------------------------------------------

const H2S_HF6 = { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' };
const X1_STD4 = { printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' };
const P1S_STD4 = { printer: 'Bambu Lab P1S 0.4 nozzle', nozzle_flow: 'standard' };
const NOT_SUPPORTED = printer('p0', 'aaa first by name', { model_standing: 'slicing_only' });

const TARGET_ROWS = [
  ['the last printer sent to, still there', {
    printers: [NOT_SUPPORTED, printer('p1', 'Bench'), printer('p2', 'Shop')], lastPrinter: 'p2',
  }, { printer: 'p2', name: 'Shop' }],
  ['the last printer sent to, connected or not', {
    printers: [printer('p1', 'Bench'), printer('p2', 'Shop', { state: 'offline' })], lastPrinter: 'p2',
  }, { printer: 'p2', name: 'Shop' }],
  ['the last printer gone: the first connected by name, folded', {
    printers: [printer('p1', 'bench', { state: 'offline' }), printer('p2', 'Shop'), printer('p3', 'Attic', { state: 'not_heard_from' }), printer('p4', 'Garage')], lastPrinter: 'p9',
  }, { printer: 'p4', name: 'Garage' }],
  ['the last printer no longer supported is skipped', {
    printers: [printer('p1', 'Bench'), printer('p2', 'Shop', { model_standing: 'model_not_known' })], lastPrinter: 'p2',
  }, { printer: 'p1', name: 'Bench' }],
  ['a supported printer whose nozzle is null is kept', {
    printers: [NOT_SUPPORTED, printer('p1', 'Bench', { nozzle: null })], lastPrinter: null,
  }, { printer: 'p1', name: 'Bench' }],
  ['none connected: the first by name', {
    printers: [printer('p2', 'Shop', { state: 'offline' }), printer('p1', 'Bench', { state: 'unreachable' })], lastPrinter: null,
  }, { printer: 'p1', name: 'Bench' }],
  ['no supported printer: the first printer type for download the catalog offers', {
    printers: [NOT_SUPPORTED], downloadPrinters: [{ printer: 'Bambu Lab X1 Carbon 0.8 nozzle', nozzle_flow: 'standard' }, X1_STD4, P1S_STD4],
  }, { printer_type: X1_STD4 }],
  ['nothing at all: the built-in default\'s, the H2S with the 0.6 mm High Flow nozzle', {
    printers: [], downloadPrinters: [],
  }, { printer_type: H2S_HF6 }],
];

for (const [name, { lastPrinter, ...input }, expected] of TARGET_ROWS) {
  test(`the plate's target: ${name}`, () => {
    assert.deepEqual(targetFor({ catalogPrinters: CATALOG, downloadPrinters: [], lastPrinters: lastPrinter ? [lastPrinter] : [], ...input }).target, expected);
  });
}

test('the built-in default is the H2S with the 0.6 mm High Flow nozzle', () => {
  assert.deepEqual(BUILT_IN_TARGET, { printer_type: H2S_HF6 });
});

// ---- the nozzle chosen ----------------------------------------------------------------------

const NOZZLE_ROWS = [
  ['a printer: its fitted nozzle, the catalog holding it', printer('p1', 'A', { nozzle: HF6, nozzles: [STD4] }), HF6],
  ['not connected: its fitted nozzle still', printer('p1', 'A', { state: 'offline', nozzle: HF6, nozzles: [STD4] }), HF6],
  ['a fitted nozzle with no flow reads as standard', printer('p1', 'A', { nozzle: { diameter_mm: 0.6, flow: null }, nozzles: [STD4] }), { diameter_mm: 0.6, flow: 'standard' }],
  ['a Bambu Lab printer with no flow: standard, whatever its list has first', printer('p1', 'A', { nozzle: { diameter_mm: 0.6, flow: null }, nozzles: [HF6, STD4] }), { diameter_mm: 0.6, flow: 'standard' }],
  ['a Prusa, whose flow is never told: the listed one of its size', printer('p1', 'A', { kind: 'prusa', nozzle: { diameter_mm: 0.6, flow: null }, nozzles: [STD4, HF6] }), HF6],
  ['a Prusa with both flows of its size listed: standard', printer('p1', 'A', { kind: 'prusa', nozzle: { diameter_mm: 0.4, flow: null }, nozzles: [{ diameter_mm: 0.4, flow: 'high_flow' }, STD4] }), STD4],
  ['a fitted nozzle the catalog lacks: the first of its list it holds', printer('p1', 'A', { model: 'Bambu Lab A1', nozzle: HF6, nozzles: [HF6, STD4] }), STD4],
  ['no fitted nozzle: the first of its list', printer('p1', 'A', { nozzle: null, nozzles: [HF6, STD4] }), HF6],
  ['an empty list: the first of the catalog\'s', printer('p1', 'A', { model: 'Bambu Lab P1S', nozzle: null, nozzles: [] }), STD4],
];
for (const [name, p, expected] of NOZZLE_ROWS) {
  test(`defaultNozzle: ${name}`, () => {
    assert.deepEqual(defaultNozzle({ printer: p.id, name: p.name }, { printers: [p], catalogPrinters: CATALOG }), expected);
  });
}

test('defaultNozzle: a printer type for download gives its entry\'s nozzle, the built-in default 0.6 mm High Flow', () => {
  assert.deepEqual(defaultNozzle({ printer_type: X1_STD4 }, { printers: [], catalogPrinters: CATALOG }), STD4);
  assert.deepEqual(defaultNozzle(BUILT_IN_TARGET, { printers: [], catalogPrinters: [] }), HF6);
  // a target printer no longer listed: null, the rule then picks the next target
  assert.equal(defaultNozzle({ printer: 'p9', name: 'Gone' }, { printers: [], catalogPrinters: CATALOG }), null);
});

test('the key of a printer type and nozzle', () => {
  assert.equal(sliceKey(H2S_HF6), 'Bambu Lab H2S 0.6 nozzle|high_flow');
});
