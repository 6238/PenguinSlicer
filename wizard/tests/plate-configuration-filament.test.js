// The plate's filament changes and the refusal before submitting (src/plate-configuration.js,
// src/slicing.js; profiles an Onshape group makes for itself, "When things fail", and its details'
// "Before submitting"; contracts/plate-configuration.md, `filament_overrides`): the plate's changes the
// table names filament settings go into `filament_overrides` over the profile's, the others into
// `overrides`; `filament_overrides` is left out while empty; a profile holding a saved setting the
// table lacks, or a value its entry refuses, is not submitted, with the page's own report; a built-in
// default profile's filament settings the page does not offer (G-Flex PETG's) are not refused.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { plateConfiguration, profileRefusal } from '../src/plate-configuration.js';
import { example } from './fakes/front_server.js';
import { openPage } from './fakes/preview-page.js';

const TABLE = example('settings-table-2.json');
// the slice service's real table, which holds every setting the built-in default's profiles change
const REAL_TABLE = JSON.parse(readFileSync(new URL('../../slice/src/penguin_slice/settings/table.json', import.meta.url), 'utf8'));
const SHA = 'f41155dd67adfc26a035de3b56c4997cae15252645388c8f583a1c74ec85f893';
const PROFILE = {
  id: 'k1warm01', name: 'Warm', printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow', filament: 'Generic PETG @BBL H2S', process: 'x',
  overrides: { wall_loops: '6' }, filament_overrides: { fan_max_speed: '50' },
};
const configuration = (profile = PROFILE) => ({ filaments: [{ id: 'dpetg', name: 'PETG', profiles: [profile] }] });
const plate = (changes) => ({
  parts: [{ sha256: SHA, units: 'mm', name: 'Bracket', quantity: 1 }],
  instances: [{ part: `${SHA}.mm`, lay: [1, 0, 0, 0], angle: 0, x: 80, y: 80 }],
  settings: { filament: 'PETG', profile: 'Warm', config_filament_id: 'dpetg', config_profile_id: 'k1warm01', changes },
});
const build = (changes, { profile, table = TABLE } = {}) => plateConfiguration({ plate: plate(changes), configuration: configuration(profile), plateId: 'p', submissionId: 's', now: 0, table });

test('the plate\'s filament changes go into filament_overrides over the profile\'s, its other changes into overrides', () => {
  const built = build({ nozzle_temperature: '250', fan_max_speed: '70', sparse_infill_density: '30%' });
  assert.equal(built.problem, null);
  assert.deepEqual(built.configuration.overrides, { wall_loops: '6', sparse_infill_density: '30%' });
  assert.deepEqual(built.configuration.filament_overrides, { fan_max_speed: '70', nozzle_temperature: '250' });
});

test('filament_overrides is left out while neither the profile nor the plate changes a filament setting', () => {
  const built = build({ wall_loops: '5' }, { profile: { ...PROFILE, filament_overrides: {} } });
  assert.equal('filament_overrides' in built.configuration, false);
  assert.deepEqual(built.configuration.overrides, { wall_loops: '5' });
  // with no table of format 2 (a front server of before) every change is an override, as before
  const before = build({ fan_max_speed: '70' }, { profile: { ...PROFILE, filament_overrides: {} }, table: null });
  assert.deepEqual(before.configuration.overrides, { wall_loops: '6', fan_max_speed: '70' });
});

test('a profile holding a setting the table lacks is not submitted, with the design\'s two sentences', () => {
  const built = build({}, { profile: { ...PROFILE, filament_overrides: { pressure_advance: '0.02' } } });
  assert.equal(built.configuration, null);
  assert.deepEqual(built.report, {
    code: 'wizard.plate_not_ready',
    message: 'Warm holds pressure_advance, a setting PenguinSlicer no longer has.',
    remedy: 'Choose another profile, or drop the setting on Warm\'s screen in the configuration.',
    retryable: false,
    detail: 'profile k1warm01 holds settings the table of settings refuses: pressure_advance (lost)',
  });
  assert.equal(built.problem, built.report.detail);
});

test('a profile holding a value its entry now refuses is not submitted either, the value named', () => {
  const refusal = profileRefusal({ ...PROFILE, overrides: { wall_loops: '1001' } }, TABLE);
  assert.equal(refusal.message, 'Warm sets Wall loops to 1001, a value PenguinSlicer no longer takes.');
  assert.equal(refusal.detail, 'profile k1warm01 holds settings the table of settings refuses: wall_loops (refused)');
  assert.equal(profileRefusal(PROFILE, TABLE), null);
  assert.equal(profileRefusal({ ...PROFILE, overrides: { wall_loops: '1001' } }, null), null, 'no table, no refusal: the slice service\'s check is the backstop');
});

test('a built-in default profile\'s filament settings the page does not offer are not refused; an added profile\'s are', () => {
  const gflex = { ...PROFILE, id: 'dgflexstd', name: 'Standard', filament_overrides: { nozzle_temperature: '245', filament_id: 'PMPE20', filament_vendor: 'Polymaker' } };
  assert.equal(profileRefusal(gflex, TABLE), null);
  assert.equal(profileRefusal({ ...gflex, id: 'k1warm01', name: 'Warm' }, TABLE).code, 'wizard.plate_not_ready');
  assert.equal(profileRefusal({ ...gflex, overrides: { gone_print_setting: '1' } }, TABLE).code, 'wizard.plate_not_ready',
    'a print setting the table lacks is lost even on a built-in default profile');
});

test('the Preview step does not submit a refused plate and shows the refusal; a filament change is submitted as one', async () => {
  const page = await openPage({ changes: { fan_max_speed: '70' } });
  const conf = structuredClone(page.store.get().configuration);
  const structural = conf.filaments.find((f) => f.name === 'PETG').profiles.find((p) => p.name === 'Structural');
  page.store.set({ settingsTable: REAL_TABLE });
  await page.enter();
  assert.equal(page.submissions().length, 1);
  assert.deepEqual(page.submissions()[0].filament_overrides, { fan_max_speed: '70' });
  assert.equal('fan_max_speed' in page.submissions()[0].overrides, false);
  // the profile now holds a setting the table lacks
  await page.leave();
  structural.overrides = { ...structural.overrides, a_setting_gone: '0.02' };
  page.store.set({ configuration: conf });
  await page.enter();
  assert.equal(page.submissions().length, 1, 'nothing more submitted');
  assert.equal(page.view().kind, 'failed');
  assert.equal(page.view().report.code, 'wizard.plate_not_ready');
  assert.equal(page.view().what, 'Structural holds a_setting_gone, a setting PenguinSlicer no longer has.');
  assert.equal(page.view().todo, 'Choose another profile, or drop the setting on Structural\'s screen in the configuration.');
  assert.deepEqual(page.view().actions.map((a) => a.id), ['settings'], 'Back to Settings, where another profile is chosen');
});
