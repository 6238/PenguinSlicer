// Reading a design file into parts, places and what it asks for (wizard/engine/design-file/): the file
// 3D Builds wrote, and made files of the forms other programs may write, which are believed.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { readDesignFile } from '../../engine/design-file/index.js';
import { instanceMatrix, instanceTurn, layFor } from '../../src/geometry/turn.js';
import { readBinaryStl } from '../../src/geometry/stl.js';
import { boxFile } from '../fakes/stl.js';
import { designFile, example, tableOfSettings } from './design-files.js';

const table = tableOfSettings();
const H2S = { printer: 'Bambu Lab H2S 0.4 nozzle', nozzle_flow: 'standard' };
const read = (name, more = {}) => readDesignFile({ bytes: designFile(name), name }, { table, api: null, printer: H2S, ...more });
const near = (found, wanted, within = 0.05) => found.forEach((v, k) => assert.ok(Math.abs(v - wanted[k]) <= within, `${found} is not ${wanted}`));
const sizeOf = (part) => { const { min, max } = readBinaryStl(part.stl_bytes, part.units); return max.map((v, k) => v - min[k]); };
const said = (asks) => Object.fromEntries(asks.settings.map((s) => [s.name, s.value]));

// The box each instance stands in from the middle of the layout, worked out as the plate configuration
// says an instance stands: {min, max} in x and y, and its height.
function standing({ parts, places }) {
  return places.map(({ part, down, angle, x, y }) => {
    const { positions } = readBinaryStl(parts[part].stl_bytes, 'mm');
    const turn = instanceTurn(layFor(down), 0);
    const m = instanceMatrix(turn);
    const [cos, sin] = [Math.cos(((angle + turn.angle) * Math.PI) / 180), Math.sin(((angle + turn.angle) * Math.PI) / 180)];
    const turned = [];
    for (let n = 0; n < positions.length; n += 3) turned.push(m.map((row) => row[0] * positions[n] + row[1] * positions[n + 1] + row[2] * positions[n + 2]));
    const range = (list, k) => [Math.min(...list.map((p) => p[k])), Math.max(...list.map((p) => p[k]))];
    const middle = [0, 1].map((k) => range(turned, k).reduce((a, b) => a + b) / 2);
    const placed = turned.map((p) => { const [a, b] = [p[0] - middle[0], p[1] - middle[1]]; return [cos * a - sin * b + x, sin * a + cos * b + y, p[2]]; });
    return [...[0, 1].flatMap((k) => range(placed, k)), range(placed, 2)[1] - range(placed, 2)[0]];
  });
}

test('the file of 3D Builds: three parts with their sizes, places, colors and what each asks for', async () => {
  const { parts, places, notAdded, asksFor } = await read('nightstand-phone-bracket.3mf');
  assert.deepEqual(parts.map((p) => [p.name, p.quantity, p.units]), [['Bracket', 1, 'mm'], ['Thumbscrew', 1, 'mm'], ['Pad', 1, 'mm']]);
  near(sizeOf(parts[0]), [92, 57.845, 82.5]);
  near(sizeOf(parts[1]), [25.2, 25.2, 45]);
  near(sizeOf(parts[2]), [19, 19, 5]);
  // the middle of the layout is the middle of the box around the parts, and nothing was turned
  assert.ok(places.every((p) => p.angle === 0 && p.down.join() === '0,0,-1'));
  const boxes = standing({ parts, places });
  near([Math.min(...boxes.map((b) => b[0])) + Math.max(...boxes.map((b) => b[1])), Math.min(...boxes.map((b) => b[2])) + Math.max(...boxes.map((b) => b[3]))], [0, 0], 1e-3);
  near([boxes[1][0] - boxes[0][1], boxes[2][0] - boxes[1][1]], [6, 6]);      // they stand 6 mm apart
  assert.deepEqual(asksFor.parts.map((p) => [p.part, p.colour, said(p), p.not_said.map((n) => n.name)]), [
    [0, '#c96f4a', { wall_loops: '5', sparse_infill_density: '25%', enable_support: '1', layer_height: '0.2' }, ['sparse_infill_pattern']],
    [1, '#efe3cf', { wall_loops: '5', sparse_infill_density: '100%', sparse_infill_pattern: 'rectilinear', layer_height: '0.2' }, ['enable_support']],
    [2, '#efe3cf', { wall_loops: '4', sparse_infill_density: '100%', sparse_infill_pattern: 'rectilinear', layer_height: '0.2' }, ['enable_support']],
  ]);
  assert.deepEqual([notAdded, asksFor.not_taken, asksFor.printer, asksFor.nozzle_mm, asksFor.filaments, asksFor.settings], [[], [], null, null, [], []]);
});

test('the same file gives the same bytes', async () => {
  const [a, b] = [await read('transforms.3mf'), await read('transforms.3mf')];
  assert.deepEqual(a, b);
});

test('a turn is kept as the face down and the angle, and a change of size or a mirroring is worked into the shape', async () => {
  const design = await read('transforms.3mf');
  const wedge = [[0, 0, 0], [30, 0, 0], [0, 10, 0], [0, 0, 5], [30, 0, 5], [0, 10, 5]].map((p) => [p[0] + 100, p[1] + 50, p[2] + 7]);
  const [c, s] = [Math.cos(Math.PI / 6), Math.sin(Math.PI / 6)];
  const pair = [...wedge, ...wedge.map(([x, y, z]) => [x + 40, y, z])];
  const wanted = [
    wedge, wedge.map(([x, y, z]) => [c * x - s * y + 200, s * x + c * y, z]), wedge.map(([x, y, z]) => [x, -z + 100, y]),
    wedge.map(([x, y, z]) => [2 * x, 2 * y + 150, 2 * z]), wedge.map(([x, y, z]) => [-x + 300, y + 200, z]), pair.map(([x, y, z]) => [-y + 400, x, z]),
  ].map((points) => [0, 1, 2].flatMap((k) => [Math.min(...points.map((p) => p[k])), Math.max(...points.map((p) => p[k]))]));
  const [midX, midY] = [0, 2].map((k) => (Math.min(...wanted.map((w) => w[k])) + Math.max(...wanted.map((w) => w[k + 1]))) / 2);
  const found = standing(design);
  assert.equal(found.length, wanted.length);
  found.forEach((box, n) => near(box, [wanted[n][0] - midX, wanted[n][1] - midX, wanted[n][2] - midY, wanted[n][3] - midY, wanted[n][5] - wanted[n][4]], 1e-3));
  assert.deepEqual(design.parts.map((p) => [p.name, p.quantity]), [['Wedge', 3], ['Wedge', 1], ['Wedge', 1], ['Pair', 1]]);
  near(sizeOf(design.parts[1]), [60, 20, 10], 1e-3);
  assert.deepEqual(design.places.map((p) => p.angle), [0, 30, 0, 0, 0, 90]);
  // mirrored: the faces still look outwards, so the shape holds a volume and not the lack of one
  const volume = ({ positions: p }) => { let v = 0; for (let n = 0; n < p.length; n += 9) v += (p[n] * (p[n + 4] * p[n + 8] - p[n + 5] * p[n + 7]) - p[n + 1] * (p[n + 3] * p[n + 8] - p[n + 5] * p[n + 6]) + p[n + 2] * (p[n + 3] * p[n + 7] - p[n + 4] * p[n + 6])) / 6; return v; };
  near([volume(readBinaryStl(design.parts[2].stl_bytes, 'mm'))], [750], 0.01);
});

test('one object placed three times is one part of three; the same shape under another name is its own part', async () => {
  const { parts, notAdded } = await read('copies.3mf');
  assert.deepEqual(parts.map((p) => [p.name, p.quantity]), [['Hook', 3], ['Left hook', 1]]);
  assert.notDeepEqual(new Uint8Array(parts[0].stl_bytes), new Uint8Array(parts[1].stl_bytes));
  assert.deepEqual(notAdded, [
    { name: 'Spare', why: 'The file says that it is not to be printed.' }, { name: 'Empty', why: 'The file gives it no solid shape.' },
  ]);
});

test('pieces in model files of their own, in inches', async () => {
  const { parts } = await read('pieces-in-their-own-files.3mf');
  assert.deepEqual(parts.map((p) => [p.name, p.units]), [['Case', 'mm']]);
  near(sizeOf(parts[0]), [76.2, 25.4, 12.7], 1e-3);
});

test('what is not taken is named with its reason, and a part with a piece that cuts away is not added', async () => {
  const { parts, notAdded, asksFor } = await read('colors.3mf');
  assert.deepEqual(parts.map((p) => p.name), ['Base', 'Lid', 'Sign', 'Painted']);
  assert.deepEqual(notAdded, [{ name: 'Plug', why: 'It has a piece that cuts away from it, which PenguinSlicer cannot make.' }]);
  near(sizeOf(parts[2]), [25, 9, 4], 1e-3);                                  // without its modifier
  assert.deepEqual(asksFor.parts.map(said), [{ wall_loops: '4', sparse_infill_density: '40%' }, {}, {}, {}]);
  assert.deepEqual(asksFor.not_taken, [
    { part: 0, why: 'value', labels: ['Layer height'] },
    { part: 0, why: 'unknown', labels: ['Wall loop color'] },
    { part: 0, why: 'whole_plate', labels: ['Travel (Travel speed)', 'Nozzle temperature'] },
    { part: 0, why: 'one_filament', labels: ['Filament 1'] },
    { part: 1, why: 'one_filament', labels: ['Filament 2'] },
    { part: 1, why: 'ranges', labels: ['Layer height', 'Wall loops'] },
    { part: 2, why: 'one_filament', labels: ['Filament 1', 'Filament 3'] },
    { part: 2, why: 'shape', labels: ['Modifier'] },
    { part: 3, why: 'one_filament', labels: ['Colors painted on the part'] },
  ]);
});

test('with a table that says nothing of one part, no part setting is taken', async () => {
  const before = { ...table, settings: table.settings.map(({ for_one_part: _, ...entry }) => entry) };
  const { asksFor } = await read('nightstand-phone-bracket.3mf', { table: before });
  assert.deepEqual(asksFor.parts.map((p) => p.settings), [[], [], []]);
  assert.equal(asksFor.not_taken[0].why, 'whole_plate');
});

test('parts on a second build plate: the file gives no places', async () => {
  const { parts, places } = await read('two-plates.3mf');
  assert.deepEqual([parts.length, places], [2, null]);
});

// The answers of the slice service's catalog, as the import's tests have them.
function catalog(asked) {
  return {
    post: async (path, { json }) => {
      asked.push(json);
      return { ok: true, body: { ...example('slicer-import/entries-by-printer'), filaments: example('slicer-import/entries-by-name').filaments.filter((f) => json.filaments.includes(f.alias)) } };
    },
    get: async (path) => { asked.push(path); return { ok: true, body: example('slicer-import/filament-values') }; },
  };
}

test('the settings of a whole file are compared with Orca\'s own for its printer, and its middle is its build plate\'s', async () => {
  const asked = [];
  const { asksFor, places } = await read('whole-settings.3mf', { api: catalog(asked), printer: null });
  assert.deepEqual([asksFor.printer, asksFor.nozzle_mm, asksFor.filaments], ['Bambu Lab H2S', 0.4, [{ name: 'Generic PETG @BBL H2S', material: 'PETG' }]]);
  assert.deepEqual(asked, [{ printers: [H2S], filaments: ['Generic PETG'] }, '/api/filament-values?alias=Generic%20PETG&printer=Bambu%20Lab%20H2S%200.4%20nozzle&nozzle_flow=standard']);
  const of = (list) => Object.fromEntries(list.map((s) => [s.name, s.value]));
  assert.deepEqual([of(asksFor.settings).layer_height, of(asksFor.settings).wall_loops, of(asksFor.settings).sparse_infill_pattern], ['0.2', '6', 'rectilinear']);
  assert.equal(of(asksFor.filament_settings).fan_max_speed, '60');
  assert.deepEqual(asksFor.not_taken.filter((n) => n.part === undefined), [{ why: 'gcode', labels: ['Start G-code'] }, { why: 'script', labels: ['Post-processing scripts'] }]);
  near([places[0].x, places[0].y], [15 - 170, 5 - 160], 1e-6);
});

test('two filaments in one file are named, and neither\'s settings are taken', async () => {
  const { asksFor } = await read('two-filaments.3mf', { api: catalog([]) });
  assert.deepEqual([asksFor.filaments.map((f) => f.material), asksFor.filament_settings], [['PETG', 'PLA'], []]);
});

test('the front server\'s refusal of the catalog is the tool\'s', async () => {
  const report = { code: 'front.made_up', message: 'Made up.', remedy: 'Try again.', retryable: true };
  await assert.rejects(read('whole-settings.3mf', { api: { post: async () => ({ ok: false, report }) } }), { name: 'ToolRefusal', report });
});

test('an STL is one part with the units given and its own bytes, and is refused without units', async () => {
  const bytes = new Uint8Array(boxFile('a box'));
  const design = await readDesignFile({ bytes, name: 'Spacer.STL', units: 'in', quantity: 4 }, { table, api: null });
  assert.deepEqual(design, { parts: [{ name: 'Spacer', quantity: 4, stl_bytes: bytes.buffer, units: 'in' }], places: null, notAdded: [], asksFor: null, program: null });
  await assert.rejects(readDesignFile({ bytes, name: 'Spacer.STL' }, { table, api: null }), (e) => e.report.code === 'claude.units_needed');
});
