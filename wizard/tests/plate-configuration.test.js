// The plate configuration the page makes (src/plate-configuration.js; wizard/README-details.md,
// "Submitting a plate"; contracts/plate-configuration.md, "The nozzle's flow and the filament's changes"): built from the stored
// plate, the Settings step's changes and the Layout step's instances, exactly in the contract's
// phase 2 form, checked against the contract's example and the twenty-one shared plates.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

import { MAX_PLATE_CONFIGURATION_BYTES } from '../src/page-constants.js';
import { bodyBytes, fingerprint, laidOut, localTime, plateConfiguration } from '../src/plate-configuration.js';
import { MAX_INSTANCES } from '../src/geometry/constants.js';
import { ORIENTATION_MATRICES, matrixOfQuaternion } from '../src/geometry/turn.js';
import { EXAMPLES, example } from './fakes/front_server.js';

const BRACKET = 'f41155dd67adfc26a035de3b56c4997cae15252645388c8f583a1c74ec85f893';
const SPACER = 'fb78e3c785af625f95c6c8d63c60354f5bcea552bc5bdf670a0f006ab8608f0d';
const PLATE_ID = '3f0c8f2e-6a1b-4d5e-9c27-8b14d0e6a5f1';
const SUBMISSION = 'b71e2a94-0d3c-4f8a-a6e5-2c9d17f04b38';

// The unit quaternion [w, x, y, z] of a rotation matrix (one of the six orientations).
function quaternionOf(m) {
  const w = Math.sqrt(Math.max(0, 1 + m[0][0] + m[1][1] + m[2][2])) / 2;
  if (w > 1e-6) return [w, (m[2][1] - m[1][2]) / (4 * w), (m[0][2] - m[2][0]) / (4 * w), (m[1][0] - m[0][1]) / (4 * w)];
  const x = Math.sqrt(Math.max(0, 1 + m[0][0] - m[1][1] - m[2][2])) / 2;
  if (x > 1e-6) return [(m[2][1] - m[1][2]) / (4 * x), x, (m[0][1] + m[1][0]) / (4 * x), (m[0][2] + m[2][0]) / (4 * x)];
  const y = Math.sqrt(Math.max(0, 1 - m[0][0] + m[1][1] - m[2][2])) / 2;
  return [(m[0][2] - m[2][0]) / (4 * y), (m[0][1] + m[1][0]) / (4 * y), y, (m[1][2] + m[2][1]) / (4 * y)];
}

// The stored plate's form of a plate configuration's instances and parts (layout.js keeps an
// instance as {part, lay, angle, x, y}; storage.js a part as {sha256, units, name, quantity}).
function storedFrom(config) {
  const keyOf = (ref) => `${config.parts[ref].sha256}.${config.parts[ref].units}`;
  const parts = Object.values(config.parts).map((p) => ({ sha256: p.sha256, units: p.units, name: p.name, quantity: 1, record: null, saved: true }));
  const instances = config.instances.map((i) => ({
    part: keyOf(i.ref),
    lay: i.rotation ?? quaternionOf(ORIENTATION_MATRICES[i.orientation]),
    angle: i.angle, x: i.x, y: i.y,
  }));
  return { plate_id: config.plate_id, parts, instances };
}

function configurationWith(profile) {
  return { format: 1, printer: profile.printer, upload_units: 'mm', filaments: [{ name: 'PLA', colour: '#e0e0e0', profiles: [{ name: 'Standard', purpose: 'everyday parts', ...profile }] }] };
}

const EXAMPLE = example('plate-configuration-phase-2.json');
const EXAMPLE_CONFIGURATION = configurationWith({
  printer: EXAMPLE.printer, nozzle_flow: EXAMPLE.nozzle_flow, filament: EXAMPLE.filament, process: EXAMPLE.process,
  overrides: { sparse_infill_density: '20%', wall_loops: '3' }, filament_overrides: EXAMPLE.filament_overrides,
});
const EXAMPLE_PLATE = {
  ...storedFrom(EXAMPLE),
  settings: { filament: 'PLA', profile: 'Standard', changes: { enable_support: '0', brim_type: 'auto_brim' } },
};
const AT = new Date(2026, 9, 9, 14, 32, 5).getTime();        // the browser's local time

// The table's row of the examples' printer type and nozzle, with the build plates it takes.
const tableFor = ({ printer, nozzle_flow: flow }, more = { build_plates: ['textured_plate', 'hot_plate'] }) => ({
  ...JSON.parse(readFileSync(new URL('../../slice/src/penguin_slice/settings/table.json', import.meta.url), 'utf8')), catalog: { printers: [{ name: printer, nozzle_flow: flow, ...more }] },
});

// The page's keys renamed to the example's, so that the two can be compared whole.
function renamed(config, names) {
  const parts = {};
  for (const [key, part] of Object.entries(config.parts)) parts[names[key]] = part;
  return { ...config, parts, instances: config.instances.map((i) => ({ ...i, ref: names[i.ref] })) };
}

test('the page makes the contract\'s phase 2 example from the same plate, field for field', () => {
  const { configuration, problem } = plateConfiguration({
    plate: { ...EXAMPLE_PLATE, build_plate: EXAMPLE.build_plate }, configuration: EXAMPLE_CONFIGURATION, plateId: PLATE_ID, submissionId: SUBMISSION, now: AT, table: tableFor(EXAMPLE),
  });
  assert.equal(problem, null);
  assert.deepEqual(Object.keys(configuration.parts), ['p1', 'p2']);
  assert.deepEqual(renamed(configuration, { p1: 'bracket', p2: 'spacer' }), EXAMPLE);
  // the fields in the contract's order, as the example has them
  assert.deepEqual(Object.keys(configuration), Object.keys(EXAMPLE));
});

test('only the parts an instance names are sent, keyed p1, p2… in the plate\'s order', () => {
  const plate = { ...EXAMPLE_PLATE, parts: [{ sha256: 'a'.repeat(64), units: 'in', name: 'Unplaced' }, ...EXAMPLE_PLATE.parts], instances: EXAMPLE_PLATE.instances.filter((i) => i.part.startsWith(SPACER)) };
  const { configuration } = plateConfiguration({ plate, configuration: EXAMPLE_CONFIGURATION, plateId: PLATE_ID, submissionId: SUBMISSION, now: AT });
  assert.deepEqual(configuration.parts, { p1: { name: 'Spacer', sha256: SPACER, units: 'mm' } });
  assert.deepEqual(configuration.instances.map((i) => i.ref), ['p1']);
});

test('an angle kept outside whole degrees from 0 to 359 is sent as one, since the contract takes no other', () => {
  const angles = [360, -90, 45.6, 719.4];
  const plate = { ...EXAMPLE_PLATE, instances: angles.map((angle) => ({ ...EXAMPLE_PLATE.instances[0], angle })) };
  const { configuration } = plateConfiguration({ plate, configuration: EXAMPLE_CONFIGURATION, plateId: PLATE_ID, submissionId: SUBMISSION, now: AT });
  assert.deepEqual(configuration.instances.map((i) => i.angle), [0, 270, 46, 359]);
});

test('an instance whose part is no longer on the plate is left out', () => {
  const plate = { ...EXAMPLE_PLATE, parts: EXAMPLE_PLATE.parts.filter((p) => p.sha256 === BRACKET) };
  const { configuration } = plateConfiguration({ plate, configuration: EXAMPLE_CONFIGURATION, plateId: PLATE_ID, submissionId: SUBMISSION, now: AT });
  assert.equal(configuration.instances.length, 3);
  assert.deepEqual(Object.keys(configuration.parts), ['p1']);
});

test('the overrides are the profile\'s own, with the user\'s changes on top', () => {
  const plate = { ...EXAMPLE_PLATE, settings: { ...EXAMPLE_PLATE.settings, changes: { wall_loops: '5', layer_height: '0.16' } } };
  const { configuration } = plateConfiguration({ plate, configuration: EXAMPLE_CONFIGURATION, plateId: PLATE_ID, submissionId: SUBMISSION, now: AT });
  assert.deepEqual(configuration.overrides, { sparse_infill_density: '20%', wall_loops: '5', layer_height: '0.16' });
});

test('a profile with no overrides and no change sends empty overrides; the built-in default\'s sends its own', () => {
  const plate = { ...EXAMPLE_PLATE, settings: { filament: 'PETG', profile: 'Structural', changes: {} } };
  const builtIn = example('configuration-default.json');
  const sent = plateConfiguration({ plate, configuration: builtIn, plateId: PLATE_ID, submissionId: SUBMISSION, now: AT });
  assert.deepEqual(sent.configuration.overrides, builtIn.filaments[0].profiles[0].overrides);
  assert.equal(sent.configuration.overrides.enable_support, '1');
  delete builtIn.filaments[0].profiles[0].overrides;
  const { configuration } = plateConfiguration({ plate, configuration: builtIn, plateId: PLATE_ID, submissionId: SUBMISSION, now: AT });
  assert.deepEqual(configuration.overrides, {});
  assert.equal(configuration.printer, 'Bambu Lab H2S 0.6 nozzle');
  assert.equal(configuration.filament, 'Generic PETG @BBL H2S');
  assert.equal(configuration.process, '0.24mm Balanced Quality @BBL H2S 0.6 nozzle');
});

test('a plate whose filament or profile the configuration does not hold makes no plate configuration', () => {
  for (const settings of [{ filament: 'Nylon', profile: 'Standard', changes: {} }, { filament: 'PLA', profile: 'Fast', changes: {} }, { filament: null, profile: null, changes: {} }]) {
    const { configuration, problem } = plateConfiguration({ plate: { ...EXAMPLE_PLATE, settings }, configuration: EXAMPLE_CONFIGURATION, plateId: PLATE_ID, submissionId: SUBMISSION, now: AT });
    assert.equal(configuration, null);
    assert.match(problem, /profile/);
  }
  assert.match(plateConfiguration({ plate: EXAMPLE_PLATE, configuration: null, plateId: PLATE_ID, submissionId: SUBMISSION, now: AT }).problem, /configuration/);
});

test('the local time is the browser\'s clock as YYYYMMDD-HHMM', () => {
  assert.equal(localTime(new Date(2026, 0, 2, 3, 4, 59).getTime()), '20260102-0304');
  assert.equal(localTime(AT), '20261009-1432');
  // the clock of a user seven hours behind UTC, whatever this machine's is
  assert.equal(localTime(Date.UTC(2026, 0, 1, 6, 30), 420), '20251231-2330');
});

test('a part\'s name over 200 characters is cut to 200, as the contract allows', () => {
  const plate = { ...EXAMPLE_PLATE, parts: EXAMPLE_PLATE.parts.map((p) => ({ ...p, name: 'x'.repeat(250) })) };
  const { configuration } = plateConfiguration({ plate, configuration: EXAMPLE_CONFIGURATION, plateId: PLATE_ID, submissionId: SUBMISSION, now: AT });
  assert.equal(configuration.parts.p1.name.length, 200);
});

test('the fingerprint is the same plate\'s whatever its two ids and its time, and changes with the plate', () => {
  const make = (plate, submissionId = SUBMISSION, now = AT) => plateConfiguration({ plate, configuration: EXAMPLE_CONFIGURATION, plateId: PLATE_ID, submissionId, now }).configuration;
  const base = fingerprint(make(EXAMPLE_PLATE));
  assert.equal(typeof base, 'string');
  assert.equal(fingerprint(make(EXAMPLE_PLATE, 'another', AT + 3_600_000)), base);
  const moved = { ...EXAMPLE_PLATE, instances: EXAMPLE_PLATE.instances.map((i, n) => (n === 0 ? { ...i, x: i.x + 0.1 } : i)) };
  assert.notEqual(fingerprint(make(moved)), base);
  const turned = { ...EXAMPLE_PLATE, instances: EXAMPLE_PLATE.instances.map((i, n) => (n === 0 ? { ...i, angle: 1 } : i)) };
  assert.notEqual(fingerprint(make(turned)), base);
  const changed = { ...EXAMPLE_PLATE, settings: { ...EXAMPLE_PLATE.settings, changes: { enable_support: '1', support_type: 'tree(auto)', brim_type: 'auto_brim' } } };
  assert.notEqual(fingerprint(make(changed)), base);
});

// ---- the configuration's new form (stage 1 of the plan before other Onshape groups): a profile
// worked out for the printer type and nozzle (configuration.js, resolveConfiguration) carries its
// ids, the nozzle's flow and its filament changes written for the flow.

const SUBMIT = example('wizard-front/slice-submit.json');
const RESOLVED = {
  printer: SUBMIT.printer, nozzle_flow: SUBMIT.nozzle_flow, upload_units: 'mm',
  filaments: [{
    id: 'k3v9q2ma', name: 'Orange PETG', catalog_filament: 'Bambu PLA Basic',
    profiles: [{
      id: 'r8t2w5nc', name: 'Structural', purpose: 'strong brackets and plates', layers: 'medium',
      printer: SUBMIT.printer, nozzle_flow: SUBMIT.nozzle_flow, filament: SUBMIT.filament, process: SUBMIT.process,
      overrides: { sparse_infill_density: '20%', wall_loops: '3' }, filament_overrides: SUBMIT.filament_overrides,
    }],
  }],
};
const SUBMIT_PLATE = {
  ...storedFrom(SUBMIT),
  settings: { filament: 'Orange PETG', profile: 'Structural', config_filament_id: 'k3v9q2ma', config_profile_id: 'r8t2w5nc', changes: { enable_support: '0', brim_type: 'auto_brim' } },
};

test('a profile of the new form makes the contract\'s submit example: the flow, the filament changes and the configuration\'s ids, in its order', () => {
  const { configuration, problem } = plateConfiguration({
    plate: { ...SUBMIT_PLATE, build_plate: SUBMIT.build_plate }, configuration: RESOLVED, plateId: SUBMIT.plate_id, submissionId: SUBMIT.submission_id, now: AT, table: tableFor(SUBMIT),
  });
  assert.equal(problem, null);
  assert.deepEqual(renamed(configuration, { p1: 'bracket', p2: 'spacer' }), SUBMIT);
  assert.deepEqual(Object.keys(configuration), Object.keys(SUBMIT));
});

test('the build plate is sent only when it is another than Textured PEI and the printer type and nozzle lists it, so an older slice keeps its fingerprint', () => {
  const make = (buildPlate, table) => plateConfiguration({
    plate: { ...SUBMIT_PLATE, ...(buildPlate ? { build_plate: buildPlate } : {}) }, configuration: RESOLVED, plateId: SUBMIT.plate_id, submissionId: SUBMIT.submission_id, now: AT, table,
  }).configuration;
  const before = fingerprint(make(undefined, null));
  assert.equal(fingerprint(make('textured_plate', tableFor(SUBMIT))), before);
  assert.equal(fingerprint(make('hot_plate', tableFor(SUBMIT, {}))), before);           // a slice service of before, or a Prusa
  assert.equal(fingerprint(make('cool_plate', tableFor(SUBMIT))), before);              // not among those the printer takes
  assert.notEqual(fingerprint(make('hot_plate', tableFor(SUBMIT))), before);
});

test('the profile is found by the stored ids first, so a renamed one is still the plate\'s', () => {
  const renamedProfile = structuredClone(RESOLVED);
  renamedProfile.filaments[0].name = 'Bright orange';
  renamedProfile.filaments[0].profiles[0].name = 'Strong';
  const { configuration } = plateConfiguration({ plate: SUBMIT_PLATE, configuration: renamedProfile, plateId: PLATE_ID, submissionId: SUBMISSION, now: AT });
  assert.deepEqual([configuration.config_filament_id, configuration.config_profile_id], ['k3v9q2ma', 'r8t2w5nc']);
});

test('no filament changes, no field; a profile the catalog cannot slice for makes no plate configuration', () => {
  const plain = structuredClone(RESOLVED);
  plain.filaments[0].profiles[0].filament_overrides = {};
  const { configuration } = plateConfiguration({ plate: SUBMIT_PLATE, configuration: plain, plateId: PLATE_ID, submissionId: SUBMISSION, now: AT });
  assert.equal('filament_overrides' in configuration, false);
  for (const field of ['filament', 'process']) {
    const lost = structuredClone(RESOLVED);
    lost.filaments[0].profiles[0][field] = null;
    const made = plateConfiguration({ plate: SUBMIT_PLATE, configuration: lost, plateId: PLATE_ID, submissionId: SUBMISSION, now: AT });
    assert.equal(made.configuration, null, field);
    assert.match(made.problem, /Bambu Lab H2S 0\.4 nozzle/, field);
  }
});

test('the fingerprint leaves out the configuration\'s ids, which name the profile and not what is sliced', () => {
  const made = plateConfiguration({ plate: SUBMIT_PLATE, configuration: RESOLVED, plateId: PLATE_ID, submissionId: SUBMISSION, now: AT }).configuration;
  assert.equal(fingerprint({ ...made, config_filament_id: 'other', config_profile_id: 'other' }), fingerprint(made));
  assert.notEqual(fingerprint({ ...made, filament_overrides: { fan_max_speed: '70' } }), fingerprint(made));
  assert.notEqual(fingerprint({ ...made, nozzle_flow: 'high_flow' }), fingerprint(made));
});

// A stored quantity over MAX_INSTANCES (a stored plate the Parts step never held, such as one
// written by hand or by an earlier release) is laid out at MAX_INSTANCES, as the Layout step joins
// it: the plate is then laid out, not changed for ever.
test('a quantity over the instance limit is laid out once it has as many instances as the limit', () => {
  const part = { sha256: 'a'.repeat(64), units: 'mm', quantity: MAX_INSTANCES + 50 };
  const instances = (n) => Array.from({ length: n }, () => ({ part: `${part.sha256}.mm` }));
  assert.equal(laidOut({ parts: [part], instances: instances(MAX_INSTANCES) }), true);
  assert.equal(laidOut({ parts: [part], instances: instances(MAX_INSTANCES - 1) }), false);
  assert.equal(laidOut({ parts: [{ ...part, quantity: 2 }], instances: instances(1) }), false);
  assert.equal(laidOut({ parts: [{ ...part, quantity: 2 }], instances: instances(2) }), true);
});

test('the body\'s size is counted in bytes of UTF-8, against the 1 MB of one submission', () => {
  const { configuration } = plateConfiguration({ plate: EXAMPLE_PLATE, configuration: EXAMPLE_CONFIGURATION, plateId: PLATE_ID, submissionId: SUBMISSION, now: AT });
  assert.equal(bodyBytes(configuration), new TextEncoder().encode(JSON.stringify(configuration)).length);
  const named = { ...configuration, parts: { p1: { ...configuration.parts.p1, name: 'é'.repeat(10) } } };
  assert.equal(bodyBytes(named), new TextEncoder().encode(JSON.stringify(named)).length);
  assert.equal(MAX_PLATE_CONFIGURATION_BYTES, 1_048_576);
});

// The thirty-one shared plates: each plate's instances, kept in the stored plate's form, come back
// from the page as the plate gives them: the same orientation or rotation, angle and position.
const PLACEMENT = join(EXAMPLES, 'placement');
const SHARED = readdirSync(PLACEMENT).filter((f) => f.endsWith('.json'));

test('there are thirty-one shared plates', () => {
  assert.equal(SHARED.length, 31);
});

for (const name of SHARED) {
  test(`the page gives back the instances of the shared plate ${name}`, () => {
    const plate = JSON.parse(readFileSync(join(PLACEMENT, name), 'utf8')).plate_configuration;
    // A profile of the default set's three Orca profiles with no overrides of its own, so that
    // the plate's overrides are sent as they are.
    const stored = { ...storedFrom(plate), settings: { filament: 'PLA', profile: 'Standard', changes: plate.overrides } };
    const plain = configurationWith({ printer: 'Bambu Lab H2S 0.6 nozzle', filament: 'Generic PETG @BBL H2S', process: '0.24mm Balanced Quality @BBL H2S 0.6 nozzle' });
    const { configuration } = plateConfiguration({ plate: stored, configuration: plain, plateId: plate.plate_id, submissionId: plate.submission_id, now: AT });
    assert.equal(configuration.instances.length, plate.instances.length);
    configuration.instances.forEach((mine, n) => {
      const theirs = plate.instances[n];
      assert.equal(configuration.parts[mine.ref].sha256, plate.parts[theirs.ref].sha256);
      assert.equal(configuration.parts[mine.ref].name, plate.parts[theirs.ref].name);
      assert.equal(mine.x, theirs.x);
      assert.equal(mine.y, theirs.y);
      assert.equal(mine.angle, theirs.angle);
      if (theirs.orientation) {
        assert.equal(mine.orientation, theirs.orientation);
        assert.equal(mine.rotation, undefined);
      } else {
        const a = matrixOfQuaternion(mine.rotation);
        const b = matrixOfQuaternion(theirs.rotation);
        for (let i = 0; i < 3; i += 1) for (let j = 0; j < 3; j += 1) assert.ok(Math.abs(a[i][j] - b[i][j]) < 1e-8);
        assert.ok(Math.abs(Math.hypot(...mine.rotation) - 1) <= 1e-6);
      }
    });
    assert.deepEqual(configuration.overrides, plate.overrides);
  });
}
