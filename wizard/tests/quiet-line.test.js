// The quiet line under Profile (src/settings-choice.js; the profiles design's details, "The table of
// layers"): the Orca print settings the profile's Layers takes on the printer type and nozzle, in
// each form (each word, Thin as Medium, Thick as Medium), and the same name written into the plate
// configuration's `process` (src/plate-configuration.js over the configuration worked out by
// configuration.js).
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { resolveConfiguration } from '../src/configuration.js';
import { plateConfiguration } from '../src/plate-configuration.js';
import { quietLine } from '../src/settings-choice.js';

const H2S_02 = { printer: 'Bambu Lab H2S 0.2 nozzle', nozzle_flow: 'standard' };
const H2S_06 = { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' };
const CATALOG = [
  { name: 'Bambu Lab H2S 0.2 nozzle', nozzle_flow: 'standard', model: 'Bambu Lab H2S', nozzle_diameter_mm: 0.2, offered: true },
  { name: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow', model: 'Bambu Lab H2S', nozzle_diameter_mm: 0.6, offered: true },
];
const ENTRIES = {
  filaments: [{ alias: 'Generic PETG', profiles: [{ name: 'Generic PETG @BBL H2S', fits: [H2S_02, H2S_06] }] }],
  layers: {
    'Bambu Lab H2S 0.2 nozzle': { thin: '0.10mm Standard @BBL H2S 0.2 nozzle', medium: '0.10mm Standard @BBL H2S 0.2 nozzle', thick: '0.12mm Balanced Quality @BBL H2S 0.2 nozzle', thin_as_medium: true, thick_as_medium: false },
    'Bambu Lab H2S 0.6 nozzle': { thin: '0.18mm Balanced Quality @BBL H2S 0.6 nozzle', medium: '0.24mm Balanced Quality @BBL H2S 0.6 nozzle', thick: '0.30mm Standard @BBL H2S 0.6 nozzle', thin_as_medium: false, thick_as_medium: false },
  },
  process_values: {},
  lost: { printers: [], filaments: [] },
};
const ANSWER = {
  configuration: {
    format: 2, upload_units: 'mm', download_printers: [],
    filaments: [{
      id: 'dpetg', name: 'PETG', catalog_filament: 'Generic PETG',
      profiles: [
        { id: 'a', name: 'Pulley', layers: 'thin', overrides: {}, filament_overrides: {} },
        { id: 'b', name: 'Structural', layers: 'medium', overrides: {}, filament_overrides: {} },
        { id: 'c', name: 'Draft', layers: 'thick', overrides: {}, filament_overrides: {} },
      ],
    }],
  },
};

function state(sliceFor, profile, entries = ENTRIES) {
  return {
    configuration: resolveConfiguration(ANSWER, entries, sliceFor),
    catalogEntries: entries,
    settingsTable: { settings: [], catalog: { printers: CATALOG } },
    plate: { filament: 'PETG', profile, sliceFor },
  };
}

test('each word names the Orca print settings its row gives, with the profile\'s changes', () => {
  assert.equal(quietLine(state(H2S_06, 'Pulley')), "Print settings: Orca's 0.18mm Balanced Quality @BBL H2S 0.6 nozzle, with Pulley's changes.");
  assert.equal(quietLine(state(H2S_06, 'Structural')), "Print settings: Orca's 0.24mm Balanced Quality @BBL H2S 0.6 nozzle, with Structural's changes.");
  assert.equal(quietLine(state(H2S_06, 'Draft')), "Print settings: Orca's 0.30mm Standard @BBL H2S 0.6 nozzle, with Draft's changes.");
});

test('a word the row gives as Medium says so, for Thin and for Thick', () => {
  assert.equal(quietLine(state(H2S_02, 'Pulley')),
    "Print settings: Orca's 0.10mm Standard @BBL H2S 0.2 nozzle, with Pulley's changes. Orca has nothing thinner for a 0.2 mm nozzle, so Thin prints as Medium here.");
  const thick = structuredClone(ENTRIES);
  thick.layers['Bambu Lab H2S 0.2 nozzle'] = { ...thick.layers['Bambu Lab H2S 0.2 nozzle'], thin_as_medium: false, thick: '0.10mm Standard @BBL H2S 0.2 nozzle', thick_as_medium: true };
  assert.equal(quietLine(state(H2S_02, 'Draft', thick)),
    "Print settings: Orca's 0.10mm Standard @BBL H2S 0.2 nozzle, with Draft's changes. Orca has nothing thicker for a 0.2 mm nozzle, so Thick prints as Medium here.");
  assert.equal(quietLine(state(H2S_02, 'Structural')), "Print settings: Orca's 0.10mm Standard @BBL H2S 0.2 nozzle, with Structural's changes.");
});

test('no line where the row gives the profile no Orca print settings', () => {
  const none = structuredClone(ENTRIES);
  delete none.layers['Bambu Lab H2S 0.6 nozzle'];
  assert.equal(quietLine(state(H2S_06, 'Structural', none)), null);
});

test('the plate configuration slices with the Orca print settings the line names, for the printer type and nozzle', () => {
  for (const [sliceFor, profile, process] of [[H2S_06, 'Pulley', '0.18mm Balanced Quality @BBL H2S 0.6 nozzle'], [H2S_02, 'Pulley', '0.10mm Standard @BBL H2S 0.2 nozzle'], [H2S_02, 'Draft', '0.12mm Balanced Quality @BBL H2S 0.2 nozzle']]) {
    const { configuration } = state(sliceFor, profile);
    const made = plateConfiguration({
      plate: { parts: [], instances: [], settings: { filament: 'PETG', profile, config_filament_id: 'dpetg', config_profile_id: { Pulley: 'a', Structural: 'b', Draft: 'c' }[profile] } },
      configuration, plateId: 'plate-1', submissionId: 's', now: 0,
    }).configuration;
    assert.equal(made.process, process);
    assert.equal(made.printer, sliceFor.printer);
    assert.equal(made.nozzle_flow, sliceFor.nozzle_flow);
  }
});
