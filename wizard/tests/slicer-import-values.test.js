// What a preset of Bambu Studio or Orca Slicer becomes (src/config/slicer-import/: preset-text.js,
// preset-names.js, preset-values.js, import-reading.js), against the real table of settings and the
// slice service's real answers for a made-up filament and process preset
// (contracts/examples/slicer-import/). The slice service's own suite
// (slice/tests/test_slicer_import_examples.py) holds those answers to its catalog, and passes the
// request these presets give through its check of profiles. The settings read from the stored table
// are the ones the page is served, whole (slice/tests/test_settings_table_formats.py).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { findPresets } from '../src/config/slicer-import/import-reading.js';
import { currentSettings } from '../src/config/slicer-import/preset-names.js';
import { parsePreset } from '../src/config/slicer-import/preset-text.js';

const read = (path) => readFileSync(new URL(`../../${path}`, import.meta.url), 'utf8');
const example = (name) => JSON.parse(read(`contracts/examples/slicer-import/${name}.json`));
const PRINTER = 'Bambu Lab H2S 0.4 nozzle';
const TABLE = {
  ...JSON.parse(read('slice/src/penguin_slice/settings/table.json')),
  catalog: { printers: [{ name: PRINTER, nozzle_flow: 'standard', model: 'Bambu Lab H2S', nozzle_diameter_mm: 0.4 }] },
};
const PROCESS = example('process-preset');
const FILAMENT = example('filament-preset');
const OFFERED = [
  { alias: 'Generic PETG', vendor: 'Generic', material: 'PETG' }, { alias: 'Generic PETG HF', vendor: 'Generic', material: 'PETG' },
  { alias: 'Bambu PLA Basic', vendor: 'Bambu Lab', material: 'PLA' }, { alias: 'Bambu PLA Matte', vendor: 'Bambu Lab', material: 'PLA' },
];

// The page's two requests answered from the examples; `asked` keeps each. A process name the example
// does not hold is lost, as the slice service answers.
function fakeApi({ named = example('entries-by-name'), values = example('filament-values') } = {}) {
  const asked = [];
  const byName = ({ process_names: names = [] }) => {
    const lost = named.lost.processes && names.filter((n) => !named.named_processes.some((p) => p.name === n));
    return { ...named, lost: { ...named.lost, processes: lost } };
  };
  return {
    asked,
    post: async (path, { json }) => { asked.push(json); return { ok: true, body: json.printers.length ? example('entries-by-printer') : byName(json) }; },
    get: async (path) => { asked.push(path); return { ok: true, body: path.endsWith('/offered') ? { filaments: OFFERED } : values }; },
  };
}
const find = (presets, { api = fakeApi(), models = ['Bambu Lab H2S'], table = TABLE } = {}) => findPresets({
  presets: presets.map((p) => parsePreset(typeof p === 'string' ? p : JSON.stringify(p))), api, table, models,
});
const rowOf = async (preset, options) => {
  const { rows, refused } = await find([preset], options);
  assert.deepEqual(refused, []);
  return rows[0];
};
const notTaken = (row) => Object.fromEntries(row.notTaken.map((n) => [n.why, n.names]));
const changed = (preset, more, drop = []) => Object.fromEntries(Object.entries({ ...preset, ...more }).filter(([k]) => !drop.includes(k)));

test('the two made-up presets give exactly the changes the slice service\'s check is shown', async () => {
  const { rows: [filament, print], refused } = await find([FILAMENT, PROCESS]);
  const [profile] = example('profiles-check-request').profiles;
  assert.deepEqual(print.overrides, profile.overrides);
  assert.deepEqual(filament.overrides, profile.filament_overrides);
  assert.equal(filament.alias, profile.alias);
  assert.deepEqual(refused, []);
});

test('a process preset carries its parent\'s own differences from the Layers\' print settings, and the nearest Layers', async () => {
  const row = await rowOf(PROCESS);
  // the parent, High Quality, prints its outer walls slower than Standard, which the preset does not say
  assert.equal(PROCESS.outer_wall_speed, undefined);
  assert.equal(row.overrides.outer_wall_speed, '60');
  assert.deepEqual([row.layers, row.height, row.layersHeight, row.printer], ['medium', 0.21, 0.2, PRINTER]);
  assert.equal(row.taken, 3, 'what the preset itself changes: the walls, the density and the infill\'s speed');
  assert.deepEqual((await rowOf(changed(PROCESS, { layer_height: '0.17' }))).layers, 'thin');
  assert.deepEqual((await rowOf(changed(PROCESS, { layer_height: '0.3' }))).layers, 'thick');
});

test('each changed setting not taken is named with why, and a record is never told as a loss', async () => {
  const row = await rowOf(PROCESS);
  assert.deepEqual(row.notTaken, [
    { why: 'script', names: ['post_process'], labels: ['Post-processing scripts'] },
    { why: 'nozzle', names: ['outer_wall_line_width'], labels: ['Outer wall (Line width)'] },
    { why: 'high_flow', names: ['inner_wall_speed'], labels: ['Inner wall (Other layers speed)'] },
    { why: 'unknown', names: ['enable_height_slowdown'], labels: ['Slow down by height'] },
  ]);
  assert.ok(!('layer_height' in row.overrides) && !('outer_wall_line_width' in row.overrides));
  assert.deepEqual(notTaken(await rowOf(changed(PROCESS, { post_process: ['; nothing\n'] }))).script ?? [], [], 'a script of comments only is no loss');
  const bad = await rowOf(changed(PROCESS, { wall_loops: 'many', tree_support_wall_count: '-1' }));
  assert.deepEqual(notTaken(bad).value, ['wall_loops', 'tree_support_wall_count']);
  assert.ok(!('wall_loops' in bad.overrides));
  assert.ok(!JSON.stringify(row).includes('made/up') && !JSON.stringify(row).includes('made-up note'), 'no value of a setting not taken, no note');
});

test('a process preset\'s value for a High Flow nozzle is told whatever the standard one is, by its variant or else by its place', async () => {
  const speeds = (values, more, drop) => rowOf(changed(PROCESS, { inner_wall_speed: values, ...more }, drop));
  const alone = await speeds(['nil', '250']);
  assert.equal(alone.overrides.inner_wall_speed, example('entries-by-name').process_values[PROCESS.inherits].inner_wall_speed, 'nil is the parent\'s value');
  assert.deepEqual([alone.taken, notTaken(alone).high_flow], [2, ['inner_wall_speed']]);
  const placed = await speeds(['310', '250'], {}, ['print_extruder_variant']);
  assert.deepEqual([placed.overrides.inner_wall_speed, notTaken(placed).high_flow], ['310', ['inner_wall_speed']]);
  const turned = await speeds(['250', '310'], { print_extruder_variant: ['Direct Drive High Flow', 'Direct Drive Standard'] });
  assert.deepEqual([turned.overrides.inner_wall_speed, notTaken(turned).high_flow], ['310', ['inner_wall_speed']]);
  for (const same of [['300', '300'], ['300', 'nil'], ['300']]) assert.equal(notTaken(await speeds(same)).high_flow, undefined);
});

test('the names of a preset with very many are never searched through for each one', async (t) => {
  // the longest list searched, counted, since a time would depend on the machine
  const { includes } = Array.prototype;
  let longest = 0;
  Array.prototype.includes = function counted(...args) {
    longest = Math.max(longest, this.length);
    return includes.apply(this, args);
  };
  t.after(() => { Array.prototype.includes = includes; });
  const row = await rowOf({ ...PROCESS, ...Object.fromEntries(Array.from({ length: 2000 }, (_, n) => [`made_up_${n}`, '1'])) });
  assert.equal(notTaken(row).unknown.length, 2001);
  assert.ok(longest < 1000, `a list of ${longest} was searched`);
});

test('names and values of older versions are read as today\'s', async () => {
  const now = currentSettings(new Map(Object.entries({
    enable_wipe_tower: ['1'], sparse_infill_anchor: ['400%'], ensure_vertical_shell_thickness: ['1'], sparse_infill_pattern: ['zig-zag'],
    wall_infill_order: ['inner wall/outer wall/infill'], top_one_wall_type: ['all top'], prime_tower_rib_wall: ['1'],
    support_type: ['tree'], infill_extruder: ['1'],
  })));
  assert.deepEqual(Object.fromEntries(now), {
    enable_prime_tower: ['1'], infill_anchor: ['400%'], ensure_vertical_shell_thickness: ['ensure_all'], sparse_infill_pattern: ['rectilinear'],
    wall_sequence: ['inner wall/outer wall'], only_one_wall_top: ['1'], wipe_tower_wall_type: ['rib'],
    support_type: ['tree(manual)'], sparse_infill_filament_id: ['0'],
  });
  for (const both of [[['cooling', ['0']], ['slow_down_for_layer_cooling', ['1']]], [['slow_down_for_layer_cooling', ['1']], ['cooling', ['0']]]]) {
    assert.deepEqual(currentSettings(new Map(both)).get('slow_down_for_layer_cooling'), ['1'], 'the name of today wins, in either order');
  }
  assert.equal((await rowOf(changed(PROCESS, { ensure_vertical_shell_thickness: '0' }))).overrides.ensure_vertical_shell_thickness, 'ensure_moderate');
});

test('a filament preset\'s values by nozzle flow: its own list, nil as the parent\'s, and the first flow alone without a list', async () => {
  const row = await rowOf(FILAMENT);
  assert.deepEqual(row.overrides.filament_flow_ratio, { standard: '0.97' }, 'nil keeps the parent\'s value');
  assert.deepEqual(row.overrides.filament_wipe, { standard: 'nil', high_flow: 'nil' }, 'nil is a value where the table allows it');
  assert.deepEqual(notTaken(row), { gcode: ['filament_start_gcode'] });
  const older = await rowOf(changed(FILAMENT, { nozzle_temperature: ['245'] }, ['filament_extruder_variant']));
  assert.deepEqual(older.overrides.nozzle_temperature, { standard: '245' }, 'as the slicer reads a preset with no list');
  const turned = await rowOf(changed(FILAMENT, { filament_extruder_variant: ['Direct Drive Big Traffic', 'Direct Drive Normal'] }));
  assert.deepEqual(turned.overrides.nozzle_temperature, { standard: '250', high_flow: '245' });
});

test('a filament for a printer with no High Flow values of its own gives both nozzle flows the one value', async () => {
  const both = example('filament-values');
  const values = { ...both, variants: [both.variants[0]], values: Object.fromEntries(Object.entries(both.values).map(([k, v]) => [k, Array.isArray(v) ? [v[0]] : v])) };
  const row = await rowOf(changed(FILAMENT, { nozzle_temperature: ['245'] }, ['filament_extruder_variant']), { api: fakeApi({ values }) });
  assert.deepEqual(row.overrides.nozzle_temperature, { standard: '245', high_flow: '245' });
});

test('a type other than the catalog filament\'s is told, never taken', async () => {
  const row = await rowOf(changed(FILAMENT, { filament_type: ['PCTG'] }));
  assert.deepEqual(row.notTaken.find((n) => n.why === 'material'), { why: 'material', names: ['filament_type'], labels: ['PCTG'] });
  assert.ok(!('material' in notTaken(await rowOf(changed(FILAMENT, { filament_type: ['PETG'] })))));
});

test('a preset holding every setting tells only what differs: its parent\'s values and defaults are no loss', async () => {
  const parent = example('entries-by-name').process_values[PROCESS.inherits];
  const whole = { ...parent, inherits: PROCESS.inherits, name: 'Whole', print_settings_id: 'Whole', wall_loops: '5', raft_expansion: '1.5', internal_bridge_support_thickness: '0.8' };
  const row = await rowOf(whole);
  assert.deepEqual([row.taken, row.notTaken], [1, []]);
  assert.deepEqual(notTaken(await rowOf({ ...whole, raft_expansion: '3' })), { unknown: ['raft_expansion'] });
});

test('what cannot be taken: a printer preset, a parent the catalog lacks, a text that is no preset', async () => {
  const { rows, refused } = await find([
    { name: 'My printer', printer_settings_id: 'My printer', inherits: PRINTER },
    { name: 'For two nozzles', print_settings_id: 'x', inherits: '0.20mm Standard @BBL H2D' },
    { name: 'Odd', filament_settings_id: ['x'], inherits: 'Made Up PETG @BBL H2S' },
    { name: 'Long', print_settings_id: 'x', inherits: 'x'.repeat(500) },
    '[1, 2]', 'not JSON', '{"name": "renovate"}',
  ], { api: fakeApi({ named: { ...example('entries-by-name'), filaments: [] } }) });
  assert.deepEqual(rows, []);
  assert.deepEqual(refused.map((r) => [r.why, r.parent.slice(0, 24)]), [
    ['printer', PRINTER], ['parent', '0.20mm Standard @BBL H2D'], ['parent', 'Made Up PETG @BBL H2S'], ['parent', 'x'.repeat(24)],
    ['not_a_preset', ''], ['not_a_preset', ''], ['not_a_preset', ''],
  ]);
});

test('a complete preset is taken where its printer, or its vendor and type, name one of the catalog\'s', async () => {
  const print = await rowOf(changed(PROCESS, { compatible_printers: [PRINTER] }, ['inherits']));
  assert.deepEqual([print.printer, print.parent, print.overrides.wall_loops], [PRINTER, '', '5']);
  const alone = (more) => changed(FILAMENT, { compatible_printers: [PRINTER], ...more }, ['inherits']);
  const filament = await rowOf(alone({ filament_vendor: ['generic'], filament_type: ['PETG'] }));
  assert.deepEqual([filament.alias, filament.parent], ['Generic PETG', 'Generic PETG @BBL H2S']);
  for (const more of [{ filament_vendor: ['Bambu Lab'], filament_type: ['PLA'] }, { filament_vendor: ['Made Up'], filament_type: ['PETG'] }, {}]) {
    assert.deepEqual((await find([alone(more)])).refused.map((r) => r.why), ['no_parent']);
  }
  assert.deepEqual((await find([changed(PROCESS, { compatible_printers: ['Made Up 0.4 nozzle'] }, ['inherits'])])).refused.map((r) => r.why), ['no_parent']);
});

const ALONE = { filament_vendor: ['generic'], filament_type: ['PETG'], compatible_printers: [PRINTER] };

test('a setting a complete preset leaves out has Orca\'s default, not the catalog filament\'s value nor the Layers\'', async () => {
  const defaults = Object.fromEntries([...TABLE.settings, ...TABLE.filament_settings].map((e) => [e.name, e.default]));
  const print = await rowOf(changed(PROCESS, { compatible_printers: [PRINTER] }, ['inherits']));
  assert.equal(print.overrides.travel_speed, defaults.travel_speed);
  const filament = await rowOf(changed(FILAMENT, { ...ALONE, filament_extruder_variant: ['Direct Drive Standard'] }, ['inherits']));
  assert.equal(filament.overrides.overhang_fan_speed, defaults.overhang_fan_speed);
  assert.deepEqual(filament.overrides.during_print_exhaust_fan_speed, { standard: defaults.during_print_exhaust_fan_speed }, 'for the nozzle flows the preset is for');
  const both = await rowOf(changed(FILAMENT, ALONE, ['inherits']));
  const { during_print_exhaust_fan_speed: fan } = defaults;
  assert.deepEqual(both.overrides.during_print_exhaust_fan_speed, { standard: fan, high_flow: fan });
  assert.equal(both.taken, 4,'what the preset itself holds is counted');
});

test('with a table of before, without the defaults, a complete preset waits for the table of now and the others are read', async () => {
  const without = (list) => list.map(({ default: _default, ...entry }) => entry);
  const before = { ...TABLE, settings: without(TABLE.settings), filament_settings: without(TABLE.filament_settings) };
  const complete = changed(FILAMENT, ALONE, ['inherits']);
  const answering = (table) => {
    const api = fakeApi();
    return { ...api, get: async (path) => (path.startsWith('/api/settings-table') ? { ok: true, body: table } : api.get(path)) };
  };
  assert.deepEqual((await rowOf(complete, { table: before, api: answering(TABLE) })).overrides, (await rowOf(complete)).overrides);
  assert.equal((await find([complete], { table: before, api: answering(before) })).fault.message, 'PenguinSlicer could not look up these presets.');
  assert.deepEqual((await rowOf(PROCESS, { table: before, api: answering(before) })).overrides, (await rowOf(PROCESS)).overrides);
});

test('a filament preset of Bambu Studio\'s own naming is taken on the one catalog filament of that name and printer, and says both', async () => {
  const values = { ...example('filament-values'), filament_profile: 'Generic PETG' };
  const named = (inherits, options) => find([changed(FILAMENT, { inherits })], options);
  const carbon = (await named('Generic PETG @BBL X1C', { api: fakeApi({ values }) })).rows[0];
  assert.deepEqual([carbon.parent, carbon.alias, carbon.used], ['Generic PETG @BBL X1C', 'Generic PETG', 'Generic PETG']);
  const h2s = (await named('Generic PETG @BBL H2S 0.4 nozzle')).rows[0];
  assert.deepEqual([h2s.parent, h2s.used], ['Generic PETG @BBL H2S 0.4 nozzle', 'Generic PETG @BBL H2S']);
  assert.equal((await rowOf(FILAMENT)).used, null, 'a parent of the catalog\'s own name needs no word');
  // a printer PenguinSlicer does not have, no printer, a name only alike, a nozzle that does not exist
  for (const parent of ['Generic PETG @BBL H2C 0.4 nozzle', 'Generic PETG @base', 'Generic PETG Basic @BBL X1C', 'Generic PETG @BBL X1C 0.3 nozzle',
    'Generic PETG @BBL constructor', 'Generic PETG - Copy']) {
    assert.deepEqual((await named(parent)).refused.map((r) => [r.why, r.parent]), [['parent', parent]], parent);
  }
  const by = example('entries-by-name');
  const [petg] = by.filaments;
  const twice = { ...petg, profiles: [...petg.profiles, { ...petg.profiles.find((p) => p.name === 'Generic PETG'), name: 'Generic PETG @again' }] };
  assert.deepEqual((await named('Generic PETG @BBL X1C', { api: fakeApi({ named: { ...by, filaments: [twice] } }) })).refused.map((r) => r.why), ['parent'], 'never one of two');
});

test('a name such as __proto__ does nothing, as a setting, a parent or a preset\'s own', async () => {
  const text = JSON.stringify(PROCESS).replace('{', '{"__proto__": {"wall_loops": "9"}, "constructor": "x", "toString": ["1"], ');
  const row = await rowOf(text);
  assert.deepEqual(row.overrides, (await rowOf(PROCESS)).overrides);
  // a name of these whose value is a list of texts is a setting like any other, told as one not taken
  const own = parsePreset('{"print_settings_id": "x", "__proto__": ["1"]}');
  assert.deepEqual(own.values.get('__proto__'), ['1']);
  assert.ok(notTaken(await rowOf(JSON.stringify(PROCESS).replace('{', '{"__proto__": ["1"], '))).unknown.includes('__proto__'));
  assert.equal({}.wall_loops, undefined);
  const { refused } = await find([{ name: '__proto__', print_settings_id: 'x', inherits: '__proto__' }]);
  assert.deepEqual(refused.map((r) => [r.source, r.why]), [['__proto__', 'parent']]);
});

test('a request that fails gives its own report; a front server of before, which looks no name up, says to try again', async () => {
  const report = { message: 'PenguinSlicer cannot reach its slicing service right now.', remedy: 'Try again in a minute.' };
  const down = { ...fakeApi(), post: async () => ({ ok: false, report }) };
  assert.deepEqual(await find([PROCESS], { api: down }), { fault: report });
  const { named_processes: _named, ...before } = example('entries-by-name');
  const older = fakeApi({ named: { ...before, lost: { printers: [], filaments: [] } } });
  assert.equal((await find([PROCESS], { api: older })).fault.message, 'PenguinSlicer could not look up these presets.');
});

test('what is asked: each parent once, and nothing of the file but the names of parents', async () => {
  const api = fakeApi();
  await find([PROCESS, PROCESS, FILAMENT, FILAMENT], { api });
  assert.deepEqual(api.asked, [
    { printers: [], filaments: ['Generic PETG'], process_names: [PROCESS.inherits] },
    { printers: [{ printer: PRINTER, nozzle_flow: 'standard' }], filaments: [] },
    '/api/filament-values?alias=Generic%20PETG&printer=Bambu%20Lab%20H2S%200.4%20nozzle&nozzle_flow=standard',
  ]);
});
