// The plate tools and the settings tools (engine/tools/plate.js, settings.js, plate-view.js): that each
// comes to what the page's own objects come to, in the page's words. What a step of the page does is
// held by the page's tests, and what a design file holds by design-file.test.js.
import { after, test } from 'node:test';
import assert from 'node:assert/strict';

import { tools as plateTools } from '../../engine/tools/plate.js';
import { tools as settingsTools } from '../../engine/tools/settings.js';
import { withinSize } from '../../engine/tools/plate-view.js';
import { designFile } from './design-files.js';
import { choosingExample, steps } from '../fakes/front_server.js';
import { ALEX, addBox, tool } from './bench.js';
import { SHOP_H2S, boxOf, plateBench } from './plate-bench.js';

// What the page's own objects say of the plate, and a change made as the page makes it.
const PAGE = [
  tool('page', async ({ wizard }) => {
    await wizard.settled();
    const { problems, notes, instances } = wizard.layout.model();
    const { target, filament, profile } = wizard.store.get().plate;
    return { structured: { said: [...problems, ...notes].map((m) => m.what), instances, changes: wizard.settings.changes(), target, filament, profile, held: wizard.store.get().layoutProblem ?? null } };
  }),
  tool('page_arranges', async ({ wizard }) => { await wizard.settled(); await wizard.layout.arrange(); return { structured: {} }; }),
  tool('two_hooks', async ({ wizard }) => { await addBox(wizard, 'hook', [20, 10, 5]); await addBox(wizard, 'hook', [30, 10, 5]); return { structured: {} }; }),
];

const benches = [];
after(() => Promise.all(benches.map((b) => b.close())));
async function setUp(how) {
  const made = plateBench([...plateTools, ...settingsTools, ...PAGE], how);
  benches.push(made.bench);
  return { ...made, begun: await made.make() };
}
const addBoxes = (on, ...sizes) => sizes.reduce((before, [name, size, more]) => before.then(() => on.ask('add_parts', { units: 'mm', ...more }, { files: [boxOf(name, size)] })), Promise.resolve());
const BRACKET = { files: [{ name: 'bracket.3mf', bytes: designFile('nightstand-phone-bracket.3mf') }] };
const names = (list) => list.map((one) => one.name);
const placed = (answer) => answer.instances.map((i) => [i.x, i.y, i.angle]);

test('a new plate is for the printer used last, with what there is to choose from', async () => {
  const { begun } = await setUp();
  assert.deepEqual([begun.printer.id, begun.nozzle, begun.build_plate.word, begun.filament.id, begun.profile.id], [SHOP_H2S, { diameter_mm: 0.6, flow: 'high_flow' }, 'textured_plate', 'dpetg', 'dpetgstruct']);
  assert.deepEqual([begun.printer.area_mm, begun.printer.height_mm], [{ min: [0, 0], max: [340, 320] }, 340]);
  assert.deepEqual([begun.parts, begun.next.slice, begun.slice], [[], { ready: false, why: 'Parts first: add a part.' }, null]);
  assert.ok(begun.choices.printers.some((p) => p.id === SHOP_H2S) && begun.choices.build_plates.some((p) => p.name === 'Textured PEI'));
  assert.deepEqual(names(begun.choices.filaments.find((f) => f.id === 'dpetg').profiles), ['Structural', 'Pulley', 'Mount', 'Draft']);
});

test('a nozzle that is not on the printer can be chosen and stays; one not in its list can be once it is fitted', async () => {
  const { ask, front } = await setUp();
  const list = structuredClone(choosingExample('wizard-front/printers-every-configuration.json'));
  const shop = list.printers.find((p) => p.id === SHOP_H2S);
  const own = front.unscripted;
  front.unscripted = (method, path, ...rest) => (method === 'GET' && path.startsWith('/api/printers?') ? steps.answer(200, list) : own(method, path, ...rest));
  const chosen = (flow) => ask('choose_settings', { nozzle: { diameter_mm: 0.4, flow } });
  const listed = await chosen('standard');
  assert.deepEqual([listed.refused, listed.nozzle], [[], { diameter_mm: 0.4, flow: 'standard' }]);
  const not = await chosen('high_flow');
  assert.equal(not.refused[0].why, 'The nozzles to choose from are 0.6 mm High Flow, 0.4 mm standard. The 0.6 mm High Flow nozzle is on Shop H2S now. Once a 0.4 mm High Flow nozzle is on Shop H2S, it can be chosen too.');
  // the person fits it: the nozzle chosen before stays until Claude chooses the other one
  shop.nozzle = { diameter_mm: 0.4, flow: 'high_flow' };
  assert.deepEqual((await ask('see_plate')).nozzle, { diameter_mm: 0.4, flow: 'standard' });
  const fitted = await chosen('high_flow');
  assert.deepEqual([fitted.refused, fitted.nozzle], [[], { diameter_mm: 0.4, flow: 'high_flow' }]);
});

test('a design file lies as it was designed, is added once, and nothing it asks for is in use until asked', async () => {
  const { ask, plate } = await setUp();
  const added = await ask('add_parts', {}, BRACKET);
  assert.deepEqual([names(added.added), added.not_added, added.pictures.length], [['Bracket', 'Thumbscrew', 'Pad'], [], 1]);
  // the three stand 6 mm apart in the file, side by side, in the middle of the build plate
  const edges = added.instances.map((i) => [i.x - i.size_mm.x / 2, i.x + i.size_mm.x / 2]);
  assert.ok([edges[1][0] - edges[0][1], edges[2][0] - edges[1][1]].every((gap) => Math.abs(gap - 6) < 0.2), JSON.stringify(edges));
  assert.ok(Math.abs(edges[0][0] + edges[2][1] - 340) < 0.3);
  const fix = { tool: 'choose_settings', arguments: { plate: plate(), as_designed: 'all' } };
  assert.deepEqual(added.lines.find((l) => l.fix?.tool === 'choose_settings')?.fix, fix);
  assert.deepEqual(added.asks_for.parts[0].settings.find((s) => s.name === 'wall_loops'), { name: 'wall_loops', label: 'Wall loops', value: '5', plate_value: '6' });
  assert.ok(added.parts.every((p) => p.own_settings.length === 0) && added.changed_settings.length === 0);

  const again = await ask('add_parts', {}, BRACKET);
  assert.deepEqual([again.added, again.instances.length, again.asks_for], [[], 3, added.asks_for]);

  const designed = await ask('choose_settings', { as_designed: 'all' });
  const asked = added.asks_for.parts.flatMap((p) => p.settings.map((s) => [p.part, s.name, s.value]));
  assert.deepEqual(designed.taken.map((t) => [t.part, t.name, t.value]), asked);
  assert.deepEqual([designed.refused, designed.parts.flatMap((p) => p.own_settings.map((s) => [p.part, s.name, s.value]))], [[], asked]);

  // a part taken away takes what was asked for it along, and the file counts as added until its last part goes
  const less = await ask('change_parts', { changes: [{ part: 'Bracket', remove: true }] });
  assert.deepEqual(names(less.parts), ['Thumbscrew', 'Pad']);
  assert.deepEqual((await ask('add_parts', {}, BRACKET)).asks_for.parts.map((p) => p.part), less.parts.map((p) => p.part));
  assert.deepEqual((await ask('change_parts', { remove_all: true })).parts, []);
  assert.equal((await ask('add_parts', {}, BRACKET)).added.length, 3);
});

test('a design file added beside other parts takes free places', async () => {
  const on = await setUp();
  await addBoxes(on, ['block', [60, 60, 10]]);
  const before = placed(await on.ask('see_plate', { picture: 'none' }));
  const added = await on.ask('add_parts', {}, BRACKET);
  assert.deepEqual(placed(added).slice(0, 1), before);
  assert.deepEqual([added.problems, added.next.slice], [[], { ready: true }]);
});

test('an STL needs its units, takes a name and a quantity, and is read again in others', async () => {
  const on = await setUp();
  const file = { files: [boxOf('hook', [1, 2, 3])] };
  assert.equal((await on.ask('add_parts', {}, file)).error.code, 'claude.units_needed');
  const added = await on.ask('add_parts', { units: 'mm', name: 'Coat hook', quantity: 3 }, file);
  assert.deepEqual([added.added[0].name, added.added[0].quantity, added.instances.length, added.asks_for], ['Coat hook', 3, 3, null]);
  const inches = await on.ask('change_parts', { changes: [{ part: 'coat hook', units: 'in', quantity: 2 }] });
  assert.deepEqual([inches.parts.map((p) => [p.name, p.units, p.quantity]), Object.values(inches.instances[0].size_mm).sort()], [[['Coat hook', 'in', 2]], [25.4, 50.8, 76.2]]);
  assert.deepEqual((await on.ask('add_parts', { units: 'mm' }, file)).added, []);           // the same file still
  assert.equal((await on.ask('change_parts', { changes: [{ part: 'hinge', remove: true }] })).error.code, 'claude.no_such_name');
  assert.equal((await on.ask('change_parts', {})).error.code, 'claude.bad_input');
});

test('instances are moved, turned and laid by their numbers, and what does not fit is said with its amount, as the page says it', async () => {
  const on = await setUp();
  await addBoxes(on, ['block', [60, 40, 10], { quantity: 2 }], ['post', [10, 10, 100]]);
  const steps = (...list) => on.ask('arrange_plate', { steps: list });
  const moved = await steps({ do: 'move', instances: [1], x: 25, y: 100 }, { do: 'turn', instances: [2], angle: 90 }, { do: 'move', instances: [2, 3], x: 0, y: 5, relative: true });
  assert.deepEqual([moved.instances[0].x, moved.instances[0].y, moved.instances[1].angle, moved.instances[1].size_mm], [25, 100, 90, { x: 40, y: 60, z: 10 }]);
  assert.deepEqual(moved.problems.find((p) => p.kind === 'off_plate'), { kind: 'off_plate', instances: [1], over_mm: 8, side: 'left', line: moved.problems.find((p) => p.kind === 'off_plate').line });
  const page = await on.ask('page');
  assert.ok(moved.problems.length > 0 && moved.problems.every((p) => page.said.includes(p.line)), JSON.stringify(moved.problems));
  assert.ok(moved.lines.some((l) => l.kind === 'problem' && l.fix?.tool === 'arrange_plate'));
  assert.equal(moved.next.slice.ready, false);

  const close = await steps({ do: 'move', instances: [1], x: 100, y: 100 }, { do: 'move', instances: [2], x: 155.06, y: 100 });
  assert.deepEqual(close.problems.filter((p) => p.instances.join() === '1,2').map((p) => [p.kind, p.apart_mm, p.needed_mm]), [['too_close', 5, 12]]);

  const faces = (await on.ask('see_faces', { parts: ['post'] })).parts[0].faces;
  const side = faces.find((f) => f.area_mm2 === 1000);
  const laid = await steps({ do: 'lay_on_face', part: 'post', face: side.face }, { do: 'arrange' });
  assert.deepEqual([laid.instances[2].face, laid.instances[2].size_mm.z, laid.problems], [side.face, 10, []]);
  assert.equal((await steps({ do: 'as_modelled', part: 'post' })).instances[2].size_mm.z, 100);

  for (const [step, code] of [[{ do: 'move', instances: [1, 2], x: 5 }, 'claude.bad_input'], [{ do: 'turn', instances: [9], angle: 5 }, 'claude.bad_input'], [{ do: 'lay_on_face', part: 'post', face: 99 }, 'claude.bad_input'], [{ do: 'move', x: 5 }, 'claude.bad_input']]) {
    assert.equal((await steps(step)).error?.code, code, JSON.stringify(step));
  }
});

test('arranging comes to the places that the page finds', async () => {
  const [tools, page] = [await setUp(), await setUp()];
  for (const on of [tools, page]) await addBoxes(on, ['block', [60, 40, 10], { quantity: 4 }]);
  await page.ask('page_arranges');
  assert.deepEqual(placed(await tools.ask('arrange_plate', { steps: [{ do: 'arrange' }] })), placed(await page.ask('see_plate')));
});

test('a part too tall says by how much, and the pictures are drawn of it', async () => {
  const on = await setUp({ drawn: true });
  await addBoxes(on, ['mast', [20, 20, 350.5]]);
  const stood = await on.ask('arrange_plate', { steps: [{ do: 'as_modelled' }] });
  assert.deepEqual(stood.problems.map((p) => [p.kind, p.instances, p.over_mm]), [['too_tall', [1], 10.5]]);
  const faces = await on.ask('see_faces', { parts: ['mast'] });
  for (const { pictures } of [stood, faces]) assert.equal(String.fromCharCode(...pictures[0].data.slice(1, 4)), 'PNG');
  assert.ok(stood.problems[0].line && stood.instances[0].problems.includes('too_tall'));
});

test('the printer, filament, profile and changes are chosen by name, and the page has them', async () => {
  const on = await setUp();
  await addBoxes(on, ['block', [60, 40, 10]]);
  const chosen = await on.ask('choose_settings', { filament: 'petg', profile: 'mount', infill: 55, walls: 7, supports: false, adhesion: 'brim', settings: { sparse_infill_pattern: 'Cubic' }, build_plate: 'Engineering' });
  assert.deepEqual([chosen.refused, chosen.not_tried], [[], []]);
  assert.deepEqual([chosen.profile.name, chosen.profile.infill, chosen.profile.walls, chosen.profile.supports, chosen.build_plate.word], ['Mount', 55, 7, false, 'eng_plate']);
  assert.deepEqual(chosen.matched.filament, { given: 'petg', id: 'dpetg', name: 'PETG', by: 'name' });
  const page = await on.ask('page');
  assert.deepEqual([page.filament, page.profile, page.changes.find((c) => c.name === 'sparse_infill_pattern')?.value], ['PETG', 'Mount', 'cubic']);

  const other = await on.ask('choose_settings', { filament: 'G-Flex PETG' });
  assert.ok(['sparse_infill_density', 'wall_loops'].every((name) => names(other.replaced).includes(name)), JSON.stringify(other.replaced));
  assert.deepEqual([other.filament.id, other.changed_settings], ['dgflex', []]);
  const reset = await on.ask('choose_settings', { walls: 9, reset: 'all' });
  assert.deepEqual(names(reset.changed_settings), ['wall_loops']);
});

test('a value that is refused is named with the reason, and none that depends on it is taken', async () => {
  const on = await setUp();
  await addBoxes(on, ['block', [60, 40, 10]]);
  const before = await on.ask('page');
  const filament = await on.ask('choose_settings', { filament: 'ABS', profile: 'Mount', walls: 9, settings: { layer_height: 0.2 } });
  assert.deepEqual([names(filament.refused), names(filament.not_tried)], [['filament'], ['profile', 'walls', 'settings']]);
  const printer = await on.ask('choose_settings', { printer: 'Voron', nozzle: { diameter_mm: 0.4 }, filament: 'PLA', infill: 5 });
  assert.deepEqual([names(printer.refused), names(printer.not_tried)], [['printer'], ['nozzle', 'filament', 'infill']]);
  const profile = await on.ask('choose_settings', { profile: 'Nothing', supports: false });
  assert.deepEqual([names(profile.refused), names(profile.not_tried)], [['profile'], ['supports']]);
  assert.deepEqual(await on.ask('page'), before);

  const values = await on.ask('choose_settings', { settings: { wall_loops: 'many', no_such_thing: 1, sparse_infill_density: '35%' } });
  assert.deepEqual([names(values.refused), values.taken.map((t) => [t.name, t.value])], [['wall_loops', 'no_such_thing'], [['sparse_infill_density', '35%']]]);
  assert.ok(values.refused.every((r) => r.why));
});

test('a part has settings of its own beside those of the plate, but for one that Orca has for the whole plate', async () => {
  const on = await setUp();
  await addBoxes(on, ['block', [60, 40, 10]], ['post', [10, 10, 100]]);
  const own = await on.ask('choose_settings', { walls: 4, for_parts: [{ part: 'post', walls: 8, settings: { travel_speed: 90 } }] });
  const wallsOf = (answer) => answer.parts.map((p) => p.own_settings.map((s) => [s.name, s.value, s.plate_value]));
  assert.deepEqual(wallsOf(own), [[], [['wall_loops', '8', '4']]]);
  assert.deepEqual(own.refused.map((r) => [r.part, r.name]), [[own.parts[1].part, 'travel_speed']]);
  const [found] = (await on.ask('search_settings', { names: ['wall_loops'] })).settings;
  assert.deepEqual([found.value, found.profile_value, found.part_values], ['4', '6', [{ part: own.parts[1].part, value: '8' }]]);
  assert.deepEqual(wallsOf(await on.ask('choose_settings', { for_parts: [{ part: 'post', reset: ['wall_loops'] }] })), [[], []]);
  const nothing = await on.ask('choose_settings', { as_designed: ['post'] });
  assert.match(nothing.refused[0].why, /post/);
});

test('the supports and the raft of one part count in the amounts of the plate\'s problems', async () => {
  const on = await setUp();
  await addBoxes(on, ['block', [20, 20, 10]], ['mast', [20, 20, 339.5]]);
  await on.ask('choose_settings', { supports: false });
  const moved = { steps: [{ do: 'as_modelled' }, { do: 'turn', instances: [1], angle: 0 }, { do: 'turn', instances: [2], angle: 0 }, { do: 'move', instances: [1], x: 100, y: 100 }, { do: 'move', instances: [2], x: 126, y: 100 }] };
  assert.deepEqual((await on.ask('arrange_plate', moved)).problems, [], '6 mm apart is enough with neither');
  const own = await on.ask('choose_settings', { for_parts: [{ part: 'block', supports: true }, { part: 'mast', adhesion: 'raft' }] });
  assert.deepEqual(own.refused, []);
  const [tall, close] = ['too_tall', 'too_close'].map((kind) => own.problems.find((p) => p.kind === kind));
  assert.deepEqual([close.instances, close.apart_mm, close.needed_mm], [[1, 2], 6, 12]);
  assert.ok(tall.raft_mm > 0.5 && Math.abs(tall.over_mm - (tall.raft_mm - 0.5)) <= 0.11, JSON.stringify(tall));
  assert.deepEqual((await on.ask('choose_settings', { reset: 'all', supports: false })).problems, []);
});

test('settings are found by words, by group and by name, those named so first', async () => {
  const { ask, bench } = await setUp();
  const found = await ask('search_settings', { words: 'infill density' });
  assert.equal(found.settings[0].name, 'sparse_infill_density');
  assert.deepEqual([found.settings[0].value, found.settings[0].limits], ['40%', { min: 0, max: 100 }]);
  assert.ok((await ask('search_settings', { of: 'filament' })).settings.every((s) => s.of === 'filament' && !s.for_one_part));
  const alone = await bench.call('search_settings', { input: { names: ['wall_loops', 'nothing'] } });
  assert.deepEqual([alone.structured.settings.map((s) => [s.name, s.value]), alone.structured.lines.length], [[['wall_loops', null]], 1]);
});

test('the filaments of a printer named by its model, and one profile with what it sets', async () => {
  const { bench } = await setUp();
  const ask = async (input) => { const done = await bench.call('see_filaments', { input, user: ALEX }); return done.error ?? done.structured; };
  const all = await ask({ printer: 'h2s' });
  assert.deepEqual([all.printer, all.matched.printer.by, names(all.filaments)], [SHOP_H2S, 'model', ['G-Flex PETG', 'PETG', 'PLA']]);
  const one = await ask({ printer: 'h2s', filament: 'PETG', profile: 'Draft' });
  assert.deepEqual([one.filaments.length, names(one.filaments[0].profiles), one.filaments[0].profiles[0].walls], [1, ['Draft'], 2]);
  assert.ok(Array.isArray(one.filaments[0].profiles[0].changed_settings) && !('changed_settings' in all.filaments[0].profiles[0]));
  assert.equal((await ask({ printer: 'Voron' })).code, 'claude.no_such_name');
});

test('an answer too long loses the end of its longest list, and says how many went', () => {
  const cut = withinSize({ plate: 'p', instances: Array.from({ length: 100 }, (_, n) => ({ n, text: 'x'.repeat(50) })), lines: [] }, 2000);
  assert.ok(JSON.stringify(cut).length <= 2000);
  assert.equal(cut.instances.length + cut.more.instances, 100);
});

test('an instance in the corner that the printer keeps clear is said to be there, and by how much', async () => {
  const on = await setUp();
  await addBoxes(on, ['block', [20, 20, 10]]);
  const own = await on.ask('choose_settings', { printer_type: 'X1 Carbon' });
  assert.deepEqual(own.room.keep_clear_mm, { min: [0, 0], max: [21, 31] }, JSON.stringify([own.refused, own.printer]));
  const there = await on.ask('arrange_plate', { steps: [{ do: 'move', instances: [1], x: 26, y: 30 }] });
  assert.deepEqual(there.problems.map(({ line: _line, ...p }) => p), [{ kind: 'off_plate', instances: [1], over_mm: 5, side: 'kept_clear_corner' }]);
  assert.ok(there.problems[0].line);
});

test('the log has one line of a design file read, with no name in it and no value', async () => {
  const { bench, ask } = await setUp();
  await ask('add_parts', {}, BRACKET);
  await ask('add_parts', {}, { files: [{ name: 'signs.3mf', bytes: designFile('colors.3mf') }] });
  const read = bench.lines.filter((l) => l.event === 'claude_design_read').map(({ call, ...line }) => line);
  assert.deepEqual(read[0], { event: 'claude_design_read', kind: '3mf', parts: 3, not_added: 0, placed: true, program: null, settings_not_taken: [], settings_not_known: 0, user_key: ALEX.id });
  assert.deepEqual(read[1], {
    event: 'claude_design_read', kind: '3mf', parts: 4, not_added: 1, placed: false, program: 'BambuStudio-02.05.00.66',
    settings_not_taken: ['layer_height', 'travel_speed', 'nozzle_temperature', 'wall_loops'], settings_not_known: 6, user_key: ALEX.id,
  });
});
