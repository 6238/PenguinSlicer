// Which printer type and nozzle the parts are sliced for (src/printer-type.js; the wider profile
// catalog's details, "Which printer type and nozzle the parts are sliced for"): the two pure
// functions over the catalog's printers of the table of settings in format 2, row by row.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { DIAMETER_TOLERANCE_MM, nozzlesOf, printerTypeAndNozzle } from '../src/printer-type.js';

const HERE = dirname(fileURLToPath(import.meta.url));
const TABLE = JSON.parse(readFileSync(join(HERE, '..', '..', 'contracts', 'examples', 'to-be-built', 'settings-table-2.json'), 'utf8'));

const row = (model, d, flow, offered = true) => ({
  name: `${model} ${d} nozzle`, nozzle_flow: flow, model, nozzle_diameter_mm: d, offered,
});
// A made-up catalog: the H2S with every size and both flows (0.2 standard only), the A1 with
// standard only, a P1S whose 0.8 mm High Flow the offered list no longer offers.
const PRINTERS = [
  row('Bambu Lab H2S', 0.6, 'high_flow'), row('Bambu Lab H2S', 0.4, 'standard'),
  row('Bambu Lab H2S', 0.2, 'standard'), row('Bambu Lab H2S', 0.6, 'standard'),
  row('Bambu Lab H2S', 0.4, 'high_flow'), row('Bambu Lab H2S', 0.8, 'standard'),
  row('Bambu Lab H2S', 0.8, 'high_flow'),
  row('Bambu Lab A1', 0.4, 'standard'), row('Bambu Lab A1', 0.6, 'standard'),
  row('Bambu Lab P1S', 0.8, 'high_flow', false), row('Bambu Lab P1S', 0.4, 'standard'),
  row('Bambu Lab X2D', 0.4, 'standard', false),
];

test('the tolerance on a diameter is printer delivery\'s, 0.01 mm', () => {
  assert.equal(DIAMETER_TOLERANCE_MM, 0.01);
});

const ROWS = [
  // [model, nozzle, expected]
  [null, { diameter_mm: 0.4, flow: 'standard' }, { reason: 'model_not_known' }],
  ['Bambu Lab H2D', { diameter_mm: 0.4, flow: 'standard' }, { reason: 'model_not_in_catalog' }],
  ['Bambu Lab H2S', { diameter_mm: 0.6, flow: 'high_flow' }, { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' }],
  ['Bambu Lab H2S', { diameter_mm: 0.6, flow: 'standard' }, { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'standard' }],
  // a flow not reported reads as standard
  ['Bambu Lab H2S', { diameter_mm: 0.4, flow: null }, { printer: 'Bambu Lab H2S 0.4 nozzle', nozzle_flow: 'standard' }],
  // a 0.2 mm nozzle is standard whatever its flow says
  ['Bambu Lab H2S', { diameter_mm: 0.2, flow: 'high_flow' }, { printer: 'Bambu Lab H2S 0.2 nozzle', nozzle_flow: 'standard' }],
  // within 0.01 mm
  ['Bambu Lab H2S', { diameter_mm: 0.405, flow: 'standard' }, { printer: 'Bambu Lab H2S 0.4 nozzle', nozzle_flow: 'standard' }],
  ['Bambu Lab H2S', { diameter_mm: 0.42, flow: 'standard' }, { reason: 'nozzle_not_in_catalog' }],
  // an A1 reporting High Flow
  ['Bambu Lab A1', { diameter_mm: 0.4, flow: 'high_flow' }, { reason: 'nozzle_not_in_catalog' }],
  ['Bambu Lab P1S', { diameter_mm: 0.8, flow: 'high_flow' }, { reason: 'printer_type_and_nozzle_not_offered' }],
  ['Bambu Lab H2S', null, { reason: 'nozzle_not_in_catalog' }],
];

for (const [model, nozzle, expected] of ROWS) {
  test(`printerTypeAndNozzle(${model}, ${JSON.stringify(nozzle)})`, () => {
    assert.deepEqual(printerTypeAndNozzle(PRINTERS, model, nozzle), expected);
  });
}

test('nozzlesOf gives the offered nozzles in the order 0.2, 0.4, 0.6, 0.8 mm, standard before High Flow', () => {
  assert.deepEqual(nozzlesOf(PRINTERS, 'Bambu Lab H2S'), [
    { diameter_mm: 0.2, flow: 'standard' },
    { diameter_mm: 0.4, flow: 'standard' }, { diameter_mm: 0.4, flow: 'high_flow' },
    { diameter_mm: 0.6, flow: 'standard' }, { diameter_mm: 0.6, flow: 'high_flow' },
    { diameter_mm: 0.8, flow: 'standard' }, { diameter_mm: 0.8, flow: 'high_flow' },
  ]);
  assert.deepEqual(nozzlesOf(PRINTERS, 'Bambu Lab A1'), [{ diameter_mm: 0.4, flow: 'standard' }, { diameter_mm: 0.6, flow: 'standard' }]);
  assert.deepEqual(nozzlesOf(PRINTERS, 'Bambu Lab P1S'), [{ diameter_mm: 0.4, flow: 'standard' }]);
  // a model with nothing offered, or none in the catalog: not a printer type PenguinSlicer slices for
  assert.deepEqual(nozzlesOf(PRINTERS, 'Bambu Lab X2D'), []);
  assert.deepEqual(nozzlesOf(PRINTERS, 'Bambu Lab H2D'), []);
  assert.deepEqual(nozzlesOf(PRINTERS, null), []);
  assert.deepEqual(nozzlesOf(null, 'Bambu Lab H2S'), []);
});

test('the format 2 table\'s catalog example reads through both functions', () => {
  const printers = TABLE.catalog.printers;
  assert.deepEqual(printerTypeAndNozzle(printers, 'Bambu Lab H2S', { diameter_mm: 0.6, flow: 'high_flow' }),
    { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' });
  assert.deepEqual(nozzlesOf(printers, 'Bambu Lab H2S'), [
    { diameter_mm: 0.4, flow: 'standard' }, { diameter_mm: 0.4, flow: 'high_flow' }, { diameter_mm: 0.6, flow: 'high_flow' },
  ]);
});
