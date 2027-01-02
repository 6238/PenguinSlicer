// The print tools (engine/tools/printers.js, engine/tools/printing.js): that they say of a printer what
// the page says, that they never act on another print or another sliced file than the one named, and that
// what PenguinSlicer does not know is null. What the Send step, the print card and the relay do is held
// by their own tests.
import { after, test } from 'node:test';
import assert from 'node:assert/strict';

import { inputFault } from '../../engine/inputs.js';
import { placeFacts } from '../../engine/printer-facts.js';
import { tools as printing } from '../../engine/tools/printing.js';
import { tools as printersTools } from '../../engine/tools/printers.js';
import { catalogPrinter } from '../../src/configuration.js';
import { checkPlate, plateOf } from '../../src/geometry/placement.js';
import { builtInDefaultAnswer, choosingExample, example, printersExample, settingsTable2, steps } from '../fakes/front_server.js';
import { TELL_PERSON_PAUSE, TELL_PERSON_WARNING } from '../../src/sentences/print-tool-sentences.js';
import { ALEX, addBox, createBench, tool } from './bench.js';

const [ONLY_ME, POPCORN] = ALEX.configurations;
const HOME = 'p5e0c3a9d17b84f62';
const GARAGE = 'p9a4d7e2c05b1f836';
const SHOP = 'p2179899153f1b1a3';
const SLICE = '3f9a1c2b';
const GOING = 'j5b20e7c4';
const HIGH_FLOW = { diameter_mm: 0.6, flow: 'high_flow' };

const SOURCE = { kind: 'ams', unit: 0, slot: 1 };
const sourceOf = (place, more = {}) => ({ place, material: 'PETG', colour: '#161616', name: null, profile: null, identified: true, loaded: false, empty: false, choosable: true, reason: null, ...more });
const SOURCES = [sourceOf(SOURCE), sourceOf({ kind: 'external' }, { material: 'PLA', identified: false })];
const verdict = (more = {}) => ({ print_from: SOURCE, send_allowed: true, refusal: null, warnings: [], ...more });

const PLATE = [
  tool('make', async ({ wizard }) => {
    await addBox(wizard, 'hook');
    await wizard.plateTarget.choose({ target: { printer: SHOP, name: 'Shop H2S', model: 'Bambu Lab H2S' }, nozzle: HIGH_FLOW, group: POPCORN.id });
    wizard.store.set({ step: 'preview' });
    await wizard.comeBack();
    await new Promise((resolve) => {
      const look = () => { if (wizard.slicing.model().kind === 'done') resolve(); };
      wizard.slicing.subscribe(look);
      look();
    });
    return { structured: {} };
  }, { needsPlate: 'new' }),
  tool('change', async ({ wizard }) => { wizard.settings.set('wall_loops', '7'); return { structured: {} }; }),
];

const benches = [];
after(() => Promise.all(benches.map((b) => b.close())));

// The printers of both configurations, which a test changes in `printers`, by id; the Shop H2S reports two
// filament sources. Each look at the list gives `for_plate` only when it is asked with a slice.
function setUp() {
  const bench = createBench([...printersTools, ...printing, ...PLATE]);
  benches.push(bench);
  const front = bench.front(ALEX);
  const list = structuredClone(choosingExample('wizard-front/printers-every-configuration.json'));
  const printers = Object.fromEntries(list.printers.map((p) => [p.id, p]));
  Object.assign(printers[SHOP], { filament_sources: SOURCES, for_plate: verdict() });
  front.setPrinter({ printer: printers[SHOP] });
  const own = front.unscripted.bind(front);
  front.unscripted = (method, path, body, headers) => {
    if (method !== 'GET' || !path.startsWith('/api/printers?')) return own(method, path, body, headers);
    const sliced = path.includes('slice=');
    return steps.answer(200, { ...list, printers: Object.values(printers).map((p) => ({ ...p, for_plate: sliced ? p.for_plate : null })) });
  };
  const ask = async (name, input, how = {}) => {
    const done = await bench.call(name, { input, ...how });
    assert.notEqual(done.error?.code, 'claude.unexpected', done.error?.detail);
    const schema = [...printersTools, ...printing].find((t) => t.name === name)?.outputSchema;
    if (schema && done.structured) assert.equal(inputFault(schema, done.structured), null, name);
    return done.error ?? done.structured;
  };
  return {
    bench, front, printers, ask,
    async sliced() { await ask('make', {}, { plate: 'a' }); },
    onPlate: (name, input = {}) => ask(name, { plate: 'a', ...input }, { plate: 'a' }),
    sends: () => front.made('POST', '/api/printer/deliveries').map((r) => JSON.parse(String(r.body))),
  };
}
const texts = (answer) => answer.lines.map((l) => l.text);
const waiting = () => structuredClone(example('wizard-front/printer-warning-bed.json').printer);
const ending = (file) => structuredClone(example(`wizard-front/${file}`).printer.last_ending);

// ---- see_printers

test('a print sent through Claude says so, where the relay writes it', async () => {
  const { ask, printers } = setUp();
  const { state, current } = structuredClone(example('wizard-front/printer-printing-claude.json').printer);
  Object.assign(printers[SHOP], { state, current });
  const [p] = (await ask('see_printers', { printer: SHOP })).printers;
  assert.deepEqual([p.current.sent_by, p.current.via], [current.sender.name, 'claude']);
});

test('a printer is given with what it can print, its state and its filaments, and what nothing tells is null', async () => {
  const { ask } = setUp();
  const answer = await ask('see_printers', { printer: 'H2S' });
  assert.deepEqual(answer.matched.printer, { given: 'H2S', id: SHOP, name: 'Shop H2S', by: 'model' });
  const [p] = answer.printers;
  assert.deepEqual([p.id, p.configuration, p.printable_mm, p.margin_mm, p.keep_clear_mm], [SHOP, POPCORN.id, { x: 334, y: 314, z: 340 }, 3, null]);
  assert.deepEqual([p.state, p.state_words, p.heard_at], ['free', 'Free', answer.read_at]);
  assert.deepEqual(p.nozzle_fitted, { ...HIGH_FLOW, material: null });
  assert.deepEqual(p.filament_sources.map((s) => [s.source, s.words, s.material, s.remaining_percent]), [['ams.0.1', 'AMS 1, slot 2', 'PETG', null], ['external', 'External spool', 'PLA', null]]);
  assert.deepEqual([p.build_plate_fitted, p.max_temp_c, p.enclosed, p.surface_error_mm, p.min_sliding_gap_mm], [null, { nozzle: null, bed: null, chamber: null }, null, null, null]);
  const petg = p.filaments.find((f) => f.name === 'PETG');
  assert.equal(petg.fits, true);
  assert.equal(typeof petg.profiles.find((x) => x.name === 'Structural').layer_height_mm, 'number');
  assert.deepEqual(answer.limits, { filaments_per_plate: 1, parts: 25, instances: 150, file_bytes: 7864320 });
});

test('several printers are given without their profiles, and what each prints now is named', async () => {
  const { ask } = setUp();
  const answer = await ask('see_printers', {});
  assert.deepEqual(answer.printers.map((p) => p.name).sort(), ['Garage P2S', 'Home P1S', 'Shop H2S']);
  assert.ok(answer.printers.every((p) => p.filaments.every((f) => f.profiles === undefined)));
  assert.equal(answer.more.tool, 'see_printers');
  const home = answer.printers.find((p) => p.id === HOME);
  assert.deepEqual([home.current.print, home.current.yours, home.current.layer], [GOING, true, 122]);
  // the fake's catalog holds no P1S: nothing is made up for it
  assert.equal(home.printable_mm, null);
  assert.deepEqual((await ask('see_printers', { configuration: ONLY_ME.name })).printers.map((p) => p.id), [HOME]);
});

test('a printer that cannot be reached comes with the wizard\'s steps and the time it was last heard from', async () => {
  const { ask, printers, bench } = setUp();
  const { state, silent_for_s, silent_at_least, outage } = example('wizard-front/printer-offline-outage.json').printer;
  Object.assign(printers[SHOP], { state, silent_for_s, silent_at_least, outage });
  const answer = await ask('see_printers', { printer: SHOP });
  assert.equal(answer.printers[0].state, 'offline');
  assert.equal(Date.parse(answer.printers[0].heard_at), Math.floor(bench.clock.now() / 1000) * 1000 - 720_000);
  assert.ok(answer.lines.length > 1);
  assert.equal(answer.lines[0].kind, 'problem');
});

test('an answer that would be too long is cut, and says where the rest is', async () => {
  const { ask, front } = setUp();
  const own = builtInDefaultAnswer(POPCORN.name);
  const [petg] = own.configuration.filaments.filter((f) => f.name === 'PETG');
  const many = (n) => Array.from({ length: n }, (_, i) => ({ ...petg, id: `many${i}`, name: `PETG ${i}` }));
  for (const [n, named] of [[60, { printer: SHOP }], [600, {}]]) {
    front.configurationBodies[POPCORN.id] = { ...own, configuration: { ...own.configuration, filaments: many(n) } };
    const answer = await ask('see_printers', named);
    assert.ok(JSON.stringify(answer).length < 30_000);
    assert.equal(answer.more.tool, 'see_filaments');
    assert.equal(answer.printers.length, n === 60 ? 1 : 3);
  }
});

// A box of the size given, its middle at (x, y).
function boxAt([w, d, h], x, y) {
  const points = [];
  for (const px of [0, w]) for (const py of [0, d]) for (const pz of [0, h]) points.push(px, py, pz);
  return [{ parts: { p: { name: 'box' } }, instances: [{ ref: 'p', orientation: '+z', angle: 0, x, y }] }, { p: { points, positions: points } }];
}

test('on every printer type a part of the printable size passes the layout check, and one a little larger does not', () => {
  const table = settingsTable2();
  let corners = 0;
  for (const { name, nozzle_flow } of table.catalog.printers) {
    const row = catalogPrinter(table, name, nozzle_flow);
    const facts = placeFacts(row);
    const plate = plateOf({ ...facts.area_mm, height: row.printable_height, keep_clear: row.keep_clear }, false);
    const passes = (size, x, y) => checkPlate(...boxAt(size, x, y), plate).length === 0;
    const { min: [x0, y0], max: [x1, y1] } = facts.area_mm;
    // laid against the far corner from the front left, where the kept-clear corner is
    const fits = ({ x, y }, z, more = 0) => passes([x + more, y + more, z], x1 - 3 - x / 2, y1 - 3 - y / 2);
    const { x, y, z } = facts.printable_mm;
    for (const size of facts.printable_beside_mm ?? [{ x, y }]) {
      assert.ok(fits(size, z), `${name} ${size.x} x ${size.y}`);
      assert.ok(!fits(size, z + 0.1), `${name} too tall`);
      assert.ok(!fits(size, z, 0.1), `${name} too wide`);
    }
    if (!facts.keep_clear_mm) continue;
    corners += 1;
    assert.ok(!passes([x, y, z], (x0 + x1) / 2, (y0 + y1) / 2), `${name} covers its kept-clear corner`);
  }
  assert.ok(corners > 0);
  const p1s = placeFacts({ printable_area: [[0, 0], [256, 0], [256, 256], [0, 256]], printable_height: 256, keep_clear: [[0, 0], [18, 0], [18, 28], [0, 28]] });
  assert.deepEqual([p1s.keep_clear_mm, p1s.printable_beside_mm], [{ min: [0, 0], max: [21, 31] }, [{ x: 250, y: 222 }, { x: 232, y: 250 }]]);
});

// ---- see_print_choices and start_print

test('the choices for a printer are the Send step\'s: its sources, the one preselected and its lines', async () => {
  const { sliced, onPlate, printers, bench } = setUp();
  await sliced();
  const before = JSON.stringify(bench.plate(ALEX, 'a').document);
  const answer = await onPlate('see_print_choices');
  assert.deepEqual([answer.can_print, answer.refusal, answer.changes_needed, answer.current, answer.slice], [true, null, null, true, SLICE]);
  assert.deepEqual(answer.build_plate, { id: 'textured_plate', name: 'Textured PEI' });
  assert.deepEqual(answer.sources.map((s) => [s.source, s.preselected, s.fits]), [['ams.0.1', true, true], ['external', false, true]]);
  assert.ok(texts(answer).some((t) => t.startsWith('Check that the plate of Shop H2S') && t.endsWith('Send starts the print at once.')), texts(answer).join('\n'));

  // what the relay warns of is said, and a source that it warns of does not fit
  printers[SHOP].for_plate = verdict({ warnings: [{ place: SOURCE, message: 'AMS 1, slot 2 holds PLA.' }] });
  const warned = await onPlate('see_print_choices', { printer: 'Shop H2S' });
  assert.equal(warned.sources[0].fits, false);
  assert.ok(texts(warned).includes('AMS 1, slot 2 holds PLA.'));
  assert.equal(JSON.stringify(bench.plate(ALEX, 'a').document), before);
});

test('what keeps a printer from printing is said in the Send step\'s words, and nothing is sent', async () => {
  const { sliced, onPlate, printers, front, sends } = setUp();
  await sliced();
  const start = (input = {}) => onPlate('start_print', { slice: SLICE, printer: SHOP, ...input });

  // another printer type: what has to change first, with the plate left as it is
  Object.assign(printers[GARAGE], { model: 'Bambu Lab X1 Carbon', model_standing: 'believed' });
  const other = await onPlate('see_print_choices', { printer: 'Garage P2S' });
  assert.equal(other.can_print, false);
  assert.equal(other.changes_needed.what, other.refusal.message);
  assert.deepEqual(other.lines.find((l) => l.fix).fix, { tool: 'choose_settings', arguments: { plate: 'a', printer: GARAGE } });
  assert.deepEqual((await start({ printer: GARAGE })).fix, { tool: 'choose_settings', arguments: { plate: 'a', printer: GARAGE } });

  // the relay's own refusal of the plate, whole
  const refusal = { code: 'delivery.nozzle_mismatch', message: 'Shop H2S has another nozzle.', remedy: 'Change the nozzle.', retryable: false };
  printers[SHOP].for_plate = verdict({ print_from: null, send_allowed: false, refusal });
  assert.equal((await start()).code, 'delivery.nozzle_mismatch');

  // a printer that is printing
  Object.assign(printers[SHOP], { state: 'printing', current: { ...printers[HOME].current, sender: { name: 'Sam Rivera', you: false } }, for_plate: null });
  const busy = await onPlate('see_print_choices');
  assert.deepEqual([busy.can_print, busy.refusal.code], [false, 'claude.cannot_print_now']);
  assert.match(busy.refusal.message, /Shop H2S/);
  assert.equal((await start()).code, 'claude.cannot_print_now');
  assert.equal(sends().length, 0);
  assert.equal(front.made('POST', '/api/printer/deliveries').length, 0);
});

test('a print is started with the source preselected, and with the one named', async () => {
  const { sliced, onPlate, sends } = setUp();
  await sliced();
  const answer = await onPlate('start_print', { slice: SLICE, printer: 'Shop H2S' });
  assert.deepEqual([answer.state, answer.printer, answer.source.words, answer.build_plate.name], ['sending', { id: SHOP, name: 'Shop H2S' }, 'AMS 1, slot 2', 'Textured PEI']);
  assert.match(answer.print, /^j/);
  assert.deepEqual(sends(), [{ slice: SLICE, print_from: SOURCE, printer: SHOP }]);

  const second = setUp();
  await second.sliced();
  await second.onPlate('start_print', { slice: SLICE, printer: SHOP, source: 'external spool' });
  assert.deepEqual(second.sends(), [{ slice: SLICE, print_from: { kind: 'external' }, printer: SHOP }]);
});

test('no print starts from a source that nobody chose, from another slice, or from a plate changed since', async () => {
  const { sliced, onPlate, printers, sends } = setUp();
  await sliced();
  const start = (input = {}) => onPlate('start_print', { slice: SLICE, printer: SHOP, ...input });
  printers[SHOP].for_plate = verdict({ print_from: null });
  const unchosen = await start();
  assert.deepEqual([unchosen.code, unchosen.found.map((s) => s.source)], ['claude.choose_source', ['ams.0.1', 'external']]);
  const choices = await onPlate('see_print_choices');
  assert.equal(choices.can_print, true);
  assert.ok(texts(choices).includes(unchosen.message));
  assert.equal((await start({ source: 'AMS 3, slot 1' })).code, 'claude.no_such_name');

  const old = await start({ slice: '00000000' });
  assert.deepEqual([old.code, old.fix], ['claude.slice_not_current', { tool: 'see_slice', arguments: { plate: 'a' } }]);
  await onPlate('change');
  const changed = await start({ source: 'external' });
  assert.deepEqual([changed.code, changed.fix.tool], ['claude.slice_not_current', 'slice_plate']);
  const held = await onPlate('see_print_choices');
  assert.deepEqual([held.can_print, held.current, held.refusal.message], [false, false, changed.message]);
  assert.match(changed.message, /the plate is not sliced yet\.$/);
  assert.equal(sends().length, 0);
});

test('a plate sliced for another nozzle than the one fitted is held with both ways open, and sent as it is after the swap', async () => {
  const { sliced, onPlate, printers, sends, front } = setUp();
  printers[SHOP].nozzle = { diameter_mm: 0.4, flow: 'standard' };
  await sliced();
  const held = await onPlate('see_print_choices');
  const fix = { tool: 'choose_settings', arguments: { plate: 'a', nozzle: { diameter_mm: 0.4, flow: 'standard' } } };
  assert.deepEqual([held.can_print, held.refusal.message], [false, 'Shop H2S has a 0.4 mm standard nozzle. Fit the 0.6 mm High Flow nozzle.']);
  assert.deepEqual(held.lines.find((l) => l.fix).fix, fix);
  const refused = await onPlate('start_print', { slice: SLICE, printer: SHOP });
  assert.deepEqual([refused.remedy, refused.fix], ['Look again once the 0.6 mm High Flow nozzle is on the printer. Or slice the parts for the 0.4 mm standard nozzle, which is on the printer now.', fix]);
  assert.deepEqual(sends(), []);

  printers[SHOP].nozzle = HIGH_FLOW;
  assert.equal((await onPlate('see_print_choices')).can_print, true);
  assert.equal((await onPlate('start_print', { slice: SLICE, printer: SHOP })).state, 'sending');
  assert.equal(sends().length, 1);
  assert.equal(front.made('POST', '/api/slices').length, 1);
});

test('filament that is changed shows at the next look, and with none that fits both ways stay open', async () => {
  const { sliced, onPlate, printers } = setUp();
  await sliced();
  const PLA = 'The printer reports this spool as PLA.';
  const warnings = SOURCES.map(({ place }) => ({ place, message: PLA }));
  Object.assign(printers[SHOP], { filament_sources: SOURCES.map((s) => ({ ...s, material: 'PLA' })), for_plate: verdict({ print_from: null, warnings }) });
  const none = await onPlate('start_print', { slice: SLICE, printer: SHOP });
  assert.deepEqual([none.code, none.message], ['claude.choose_source', 'Shop H2S reports PETG in none of its filament sources.']);
  assert.match(none.remedy, /^Load PETG and look again, or choose a filament that is loaded and slice the parts for it\. /);
  assert.ok(texts(await onPlate('see_print_choices')).includes(`${none.message} ${none.remedy}`));

  Object.assign(printers[SHOP], { filament_sources: SOURCES, for_plate: verdict() });
  const loaded = await onPlate('see_print_choices');
  assert.deepEqual(loaded.sources.map((s) => [s.material, s.preselected]), [['PETG', true], ['PLA', false]]);
});

test('a start asked for again while the print goes on gives the same print and sends nothing', async () => {
  const { sliced, onPlate, sends, front, printers } = setUp();
  await sliced();
  const first = await onPlate('start_print', { slice: SLICE, printer: SHOP });
  const delivery = { ...structuredClone(example('wizard-front/printer-send-accepted.json').delivery), slice: SLICE, configuration: POPCORN.id, printer: SHOP };
  front.setMine({ live: delivery, last_print: null });
  Object.assign(printers[SHOP], { state: 'sending', current: { ...printers[HOME].current, delivery: delivery.id, print: delivery.id } });
  // (the example's Home P1S prints a delivery job of the same id)
  Object.assign(printers[HOME], { state: 'free', current: null });
  const again = await onPlate('start_print', { slice: SLICE, printer: SHOP });
  assert.match(first.print, /^j/);
  assert.equal(again.print, first.print);
  assert.equal(sends().length, 1);
});

test('a print on its way to one printer, asked for on another, is told with the printer it is on its way to', async () => {
  const { sliced, onPlate, sends, front, printers } = setUp();
  await sliced();
  const delivery = { ...structuredClone(example('wizard-front/printer-send-accepted.json').delivery), slice: SLICE, configuration: POPCORN.id, printer: GARAGE };
  front.setMine({ live: delivery, last_print: null });
  for (const one of [GARAGE, HOME]) Object.assign(printers[one], { state: 'free', current: null });     // no printer shows it yet
  const done = await onPlate('start_print', { slice: SLICE, printer: SHOP });
  assert.deepEqual([done.print, done.printer], [delivery.id, { id: GARAGE, name: printers[GARAGE].name }]);
  assert.match(done.lines[0].text, new RegExp(printers[GARAGE].name));
  assert.equal(sends().length, 0);
});

test('a send that the relay refuses is refused with the relay\'s report', async () => {
  const { sliced, onPlate, front } = setUp();
  await sliced();
  front.script('POST', '/api/printer/deliveries', steps.answer(409, printersExample('printer-send-storage-card-missing.json')));
  const refused = await onPlate('start_print', { slice: SLICE, printer: SHOP });
  assert.equal(refused.code, printersExample('printer-send-storage-card-missing.json').code);
});

// ---- see_print

test('a print that is going is told with its layer, the time it ends and what to wait for', async () => {
  const { ask, bench, front } = setUp();
  front.setDelivery(GOING, example('wizard-front/printer-delivery-printing.json').progress);
  const done = await bench.call('see_print', { input: { printer: 'Home P1S', until: 'news' } });
  const p = done.structured;
  assert.deepEqual([p.print, p.state, p.stage, p.layer, p.total_layers, p.remaining_min, p.needs_person, p.ending], [GOING, 'printing', 'Printing', 122, 200, 21, false, null]);
  assert.equal(Date.parse(p.expected_finish) - Date.parse(p.heard_at), 21 * 60_000);
  assert.deepEqual(done.wait, { for: 'print', id: GOING, seen: { needs_person: false, warning: null } });
  assert.equal((await bench.call('see_print', { input: { print: GOING } })).wait, undefined);
  assert.equal((await ask('see_print', { print: GOING, printer: HOME })).code, 'claude.bad_input');
  assert.equal((await ask('see_print', { print: 'j00000000' })).code, 'front.delivery_unknown');
});

test('a warning is given with its risk, its answers and the question before each', async () => {
  const { ask, printers } = setUp();
  const { state, current } = waiting();
  Object.assign(printers[SHOP], { state, current: { ...current, delivery: null, from_penguinslicer: false, sender: null, print: 'w0123456789abcdef' } });
  const p = await ask('see_print', { printer: SHOP });
  assert.equal(p.print, `printer.${SHOP}.w0123456789abcdef`);
  assert.deepEqual([p.needs_person, p.expected_finish], [true, null]);
  assert.deepEqual([p.warning.id, p.warning.risk, p.warning.what_to_do, p.warning.same_again], [current.pause_warning.id, current.pause_warning.risk, current.pause_warning.todo, false]);
  assert.match(p.warning.printer_words, /No print plate detected/);
  assert.deepEqual(p.warning.answers.map((a) => [a.answer, a.by]), [['try_again', 'claude'], ['ignore', 'person']]);
  // Claude is told to tell the person, first of all, here and where it looks at the printers
  for (const lines of [p.lines, (await ask('see_printers', { printer: SHOP })).lines]) assert.equal(lines[0].text, TELL_PERSON_WARNING);
  assert.ok(p.warning.answers.every((a) => a.question.startsWith('Is the build plate in place and clear?')));
});

test('a print that ended tells how, when, who stopped it and through what', async () => {
  const { ask, printers, front, bench } = setUp();
  const last = ending('printer-free-stopped-from-page.json');
  last.stopped_by.via = 'claude';
  front.setDelivery(last.delivery, { ...example('wizard-front/printer-delivery-stopped-by-user.json').progress, job: last.delivery });
  printers[SHOP].last_ending = last;
  const done = await bench.call('see_print', { input: { print: last.delivery, until: 'news' } });
  const { ending: how, state } = done.structured;
  assert.deepEqual([state, how.how, how.by, how.via, how.last_layer, Date.parse(how.at)], ['stopped', 'stopped', 'Sam Rivera', 'claude', 51, Date.parse(last.ended_at)]);
  assert.equal(done.wait, undefined);

  // a later print took its place on the printer: the delivery job's own report still tells it
  printers[SHOP].last_ending = null;
  const later = await ask('see_print', { print: last.delivery });
  assert.deepEqual([later.ending.how, later.ending.by, later.ending.last_layer], ['stopped', 'Sam Rivera', 78]);
});

// ---- what is done to a print

test('a stop cancels a print that has not started, stops one that has, and never another one', async () => {
  const { ask, printers, front } = setUp();
  const posts = () => front.requests.filter((r) => r.method === 'POST' && r.path.startsWith('/api/printer/')).map((r) => r.path);
  const other = await ask('stop_print', { printer: HOME, print: 'j00000000' });
  assert.deepEqual([other.code, other.fix], ['claude.print_not_there', { tool: 'see_print', arguments: { printer: HOME } }]);
  assert.deepEqual(posts(), []);

  front.setDelivery(GOING, example('wizard-front/printer-delivery-printing.json').progress);
  front.setPrinter({ printer: printers[HOME] });
  assert.equal((await ask('stop_print', { printer: HOME, print: GOING })).outcome, 'asked');
  assert.deepEqual(posts(), ['/api/printer/print-stop']);
  assert.equal(front.made('POST', '/api/printer/print-stop')[0].headers['x-penguinslicer-group'], ONLY_ME.id);

  printers[HOME].state = 'sending';
  front.setDelivery(GOING, { ...example('wizard-front/printer-send-accepted.json').delivery.progress, job: GOING });
  assert.equal((await ask('stop_print', { printer: HOME, print: GOING })).outcome, 'stopped');
  assert.equal(posts().at(-1), `/api/printer/deliveries/${GOING}/cancel`);

  Object.assign(printers[HOME], { state: 'free', current: null, last_ending: { ...ending('printer-free-news-finished-yours.json'), delivery: GOING, id: GOING } });
  const made = posts().length;
  assert.equal((await ask('stop_print', { printer: HOME, print: GOING })).outcome, 'already_ended');
  assert.equal(posts().length, made);
});

test('a print that starts while it is being cancelled is stopped at the printer', async () => {
  const { ask, printers, front } = setUp();
  printers[HOME].state = 'sending';
  front.setDelivery(GOING, example('wizard-front/printer-delivery-printing.json').progress);
  front.setPrinter({ printer: { ...printers[HOME], state: 'printing' } });
  assert.equal((await ask('stop_print', { printer: HOME, print: GOING })).outcome, 'asked');
  assert.equal(front.made('POST', '/api/printer/print-stop').length, 1);
});

test('a warning is answered once for the print and the pause named, and a pause that is over is refused', async () => {
  const { ask, printers, front } = setUp();
  const { state, current } = waiting();
  Object.assign(printers[SHOP], { state, current });
  front.setPrinter({ printer: printers[SHOP] });
  const input = { printer: SHOP, print: current.print, warning: current.pause_warning.id, answer: 'try_again' };
  const answered = await ask('answer_printer_warning', input);
  assert.equal(answered.outcome, 'asked');
  assert.match(texts(answered)[0], /Try again/);
  const [sent] = front.made('POST', '/api/printer/warning-answer');
  assert.deepEqual(JSON.parse(String(sent.body)), { print: current.print, warning: current.pause_warning.id, answer: 'try_again' });
  assert.equal(sent.headers['x-penguinslicer-group'], POPCORN.id);

  assert.equal((await ask('answer_printer_warning', { ...input, warning: 'q0000000000000000' })).code, 'delivery.warning_gone');
  assert.equal((await ask('answer_printer_warning', { ...input, print: GOING })).code, 'claude.print_not_there');
  assert.equal(front.made('POST', '/api/printer/warning-answer').length, 2);
});

test('no answer of Claude passes over a warning: it is refused before anything is asked', async () => {
  const { ask, printers, front } = setUp();
  const { state, current } = waiting();
  Object.assign(printers[SHOP], { state, current });
  const input = { printer: SHOP, print: current.print, warning: current.pause_warning.id, answer: 'ignore' };
  const refused = await ask('answer_printer_warning', input);
  assert.deepEqual([refused.code, refused.message], ['claude.person_answers_warning', "Only a person can choose Ignore and continue, in PenguinSlicer or on the printer's screen."]);
  // a print that looks as if it is failing offers no check again
  current.pause_warning.answers = ['ignore'];
  assert.equal((await ask('answer_printer_warning', { ...input, answer: 'try_again' })).code, 'claude.person_answers_warning');
  assert.equal((await ask('answer_printer_warning', { ...input, answer: 'go_on' })).code, 'claude.bad_input');
  assert.equal(front.made('POST', '/api/printer/warning-answer').length, 0);
});

test('a pause that is no warning sends the person to the printer all the same', async () => {
  const { ask, printers } = setUp();
  const { state, current } = waiting();
  Object.assign(printers[SHOP], { state, current: { ...current, pause_warning: null } });
  const p = await ask('see_print', { printer: SHOP });
  assert.deepEqual([p.needs_person, p.warning, p.lines[0].text], [true, null, TELL_PERSON_PAUSE]);
});

test('following is given up only for a print that PenguinSlicer sent and no longer hears from', async () => {
  const { ask, front, printers } = setUp();
  assert.equal((await ask('stop_following_print', { print: `printer.${SHOP}.w0123456789abcdef` })).code, 'claude.print_not_followed');
  const report = example('wizard-front/printer-delivery-printing.json').progress;
  front.setDelivery(GOING, report);
  assert.equal((await ask('stop_following_print', { print: GOING })).code, 'delivery.still_reporting');
  front.setDelivery(GOING, { ...report, stale: true, stale_age_s: 700 });
  assert.equal((await ask('stop_following_print', { print: GOING })).state, 'stopped_following');
  printers[HOME].current = null;
  front.setDelivery(GOING, example('wizard-front/printer-delivery-done.json').progress);
  assert.equal((await ask('stop_following_print', { print: GOING })).state, 'done');
});

test('a camera picture is handed on as the printer gave it, and a printer without one is refused by the relay', async () => {
  const { bench, front, ask } = setUp();
  const done = await bench.call('take_camera_picture', { input: { printer: 'Shop H2S' } });
  const taken = example('wizard-front/printer-picture.json');
  assert.deepEqual([done.structured.light, done.pictures.length, done.pictures[0].format], ['turned_on', 1, 'h264']);
  assert.equal(Buffer.from(done.pictures[0].data).toString('base64'), taken.data);
  front.refusePrinters('POST', /pictures$/, 'printer-camera-none.json');
  assert.equal((await ask('take_camera_picture', { printer: GARAGE })).code, printersExample('printer-camera-none.json').code);
});
