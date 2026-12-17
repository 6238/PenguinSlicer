// For download in the Printers section and the task Add a printer type for download
// (src/config/for-download.js; the wider profile catalog's design, "In the configuration area", and
// details, "Add a printer type for download" and "Words"; several printers' details, "The Printers
// section"): each row the model and the nozzle a new plate starts with, its no-longer-offered and
// lost lines, Model with Nozzle and Flow from nozzlesOf, one entry for each printer type, the task
// off once every offered printer type is there, and each change made on the differences by model.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import {
  addChoices, allAdded, downloadRows, entryOf, modelOfPrinter, offeredModels, withAdded, withRemoved,
} from '../src/config/for-download.js';
import { settingsTable2 } from './fakes/front_server.js';

const CATALOG = settingsTable2().catalog.printers;
const X1 = { printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' };
const H2S_HF = { printer: 'Bambu Lab H2S 0.4 nozzle', nozzle_flow: 'high_flow' };

test('a row reads the model and its nozzle; a printer type no longer offered and one lost say so', () => {
  const catalog = [...CATALOG.filter((p) => p.model !== 'Bambu Lab A1'), { ...CATALOG.find((p) => p.model === 'Bambu Lab A1'), offered: false }];
  const rows = downloadRows([X1, H2S_HF, { printer: 'Bambu Lab A1 0.4 nozzle', nozzle_flow: 'standard' }, { printer: 'Bambu Lab P1P 0.2 nozzle', nozzle_flow: 'standard' }], catalog);
  assert.deepEqual(rows.map((r) => [r.model, r.text, r.note]), [
    ['Bambu Lab X1 Carbon', 'Bambu Lab X1 Carbon, 0.4 mm standard nozzle', null],
    ['Bambu Lab H2S', 'Bambu Lab H2S, 0.4 mm High Flow nozzle', null],
    ['Bambu Lab A1', 'Bambu Lab A1, 0.4 mm standard nozzle', { kind: 'muted', text: 'No longer offered. It still slices.' }],
    ['Bambu Lab P1P', 'Bambu Lab P1P, 0.2 mm standard nozzle', { kind: 'amber', text: 'PenguinSlicer can no longer slice for this printer type. Remove it and add another.' }],
  ]);
});

test('a printer profile\'s model is the catalog\'s, or its name before the nozzle when the catalog lost it', () => {
  assert.equal(modelOfPrinter('Bambu Lab X1 Carbon 0.4 nozzle', CATALOG), 'Bambu Lab X1 Carbon');
  assert.equal(modelOfPrinter('Bambu Lab P1P 0.2 nozzle', CATALOG), 'Bambu Lab P1P');
});

test('the offered printer types, by name; Add a printer type for download is off once each is there', () => {
  assert.deepEqual(offeredModels(CATALOG), ['Bambu Lab A1', 'Bambu Lab H2S', 'Bambu Lab X1 Carbon']);
  assert.equal(allAdded([X1, H2S_HF], CATALOG), false);
  assert.equal(allAdded([X1, H2S_HF, { printer: 'Bambu Lab A1 0.4 nozzle', nozzle_flow: 'standard' }], CATALOG), true);
});

test('the task starts on the first printer type not yet there, its 0.4 mm standard nozzle', () => {
  const c = addChoices(CATALOG, [{ printer: 'Bambu Lab A1 0.4 nozzle', nozzle_flow: 'standard' }], {});
  assert.equal(c.model, 'Bambu Lab H2S');
  assert.deepEqual([c.sizes, c.diameter_mm, c.flows, c.flow], [[0.4, 0.6], 0.4, ['standard', 'high_flow'], 'standard']);
  assert.deepEqual(c.entry, { printer: 'Bambu Lab H2S 0.4 nozzle', nozzle_flow: 'standard' });
  assert.equal(c.refusal, null);
});

test('Flow is shown only where the nozzle has both flows; a size with one flow takes it', () => {
  const hf = addChoices(CATALOG, [], { model: 'Bambu Lab H2S', diameter_mm: 0.6, flow: 'standard' });
  assert.deepEqual([hf.flows, hf.flow, hf.entry], [null, 'high_flow', { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' }]);
  const one = addChoices(CATALOG, [], { model: 'Bambu Lab X1 Carbon' });
  assert.deepEqual([one.sizes, one.flows, one.entry], [[0.4], null, X1]);
});

test('a printer type already there, whatever its nozzle, is refused, and Add is off', () => {
  const c = addChoices(CATALOG, [H2S_HF], { model: 'Bambu Lab H2S', diameter_mm: 0.6 });
  assert.equal(c.refusal, 'Bambu Lab H2S is already under For download.');
  assert.equal(c.entry, null);
});

test('adding and removing change only the differences\' list of printer types for download, one entry for each printer type', () => {
  const differences = { format: 2, upload_units: 'in', download_printers: [H2S_HF] };
  assert.deepEqual(withAdded(differences, X1, CATALOG), { format: 2, upload_units: 'in', download_printers: [H2S_HF, X1] });
  assert.deepEqual(withAdded({ format: 2 }, X1, CATALOG), { format: 2, download_printers: [X1] });
  // a Save again after another user added the same printer type keeps one entry for it, the user's
  assert.deepEqual(withAdded({ format: 2, download_printers: [{ printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'high_flow' }] }, X1, CATALOG).download_printers, [X1]);
  assert.deepEqual(withRemoved(differences, 'Bambu Lab H2S', CATALOG), { format: 2, upload_units: 'in', download_printers: [] });
  assert.deepEqual(differences.download_printers, [H2S_HF], 'the differences given are never changed');
});

test('a printer type\'s entry in a merged configuration, for the message when another user saved first', () => {
  assert.deepEqual(entryOf({ download_printers: [X1] }, 'Bambu Lab X1 Carbon', CATALOG), X1);
  assert.equal(entryOf({ download_printers: [X1] }, 'Bambu Lab H2S', CATALOG), undefined);
  assert.equal(entryOf({}, 'Bambu Lab H2S', CATALOG), undefined);
});
