// The configuration tools (engine/tools/configuration.js): that each writes what the page's own screen
// writes, once however often it is asked, and refuses in the screen's words with nothing written. What a
// save, an import or a put back is made of is held by the page's own tests.
import { after, test } from 'node:test';
import assert from 'node:assert/strict';

import { tools } from '../../engine/tools/configuration.js';
import { choosingExample, example, printersExample, steps } from '../fakes/front_server.js';
import { ALEX, addBox, createBench, tool } from './bench.js';

const [ONLY_ME, POPCORN] = ALEX.configurations;
const SHOP_H2S = 'p2179899153f1b1a3';
const SHOP_CONNECTOR = 'd3f8a61c09b27e450';
const encoded = (value) => new TextEncoder().encode(JSON.stringify(value));

const PLATE = [
  tool('make', async ({ wizard, input }) => {
    const part = await addBox(wizard, 'hook');
    for (const [name, value] of Object.entries(input.changes)) wizard.settings.set(name, value);
    return { structured: { part } };
  }, { needsPlate: 'new' }),
];

const benches = [];
after(() => Promise.all(benches.map((b) => b.close())));

// A configuration kept by the front server, and `ask`, which gives a tool's answer. Its time is a few
// minutes after the fake's first saves.
function setUp({ differences = null } = {}) {
  const bench = createBench([...tools, ...PLATE]);
  benches.push(bench);
  const front = bench.front(ALEX);
  const kept = front.keepConfiguration(differences);
  const ask = async (name, input, how = {}) => {
    const done = await bench.call(name, { input: { configuration: POPCORN.name, ...input }, ...how });
    assert.equal(done.error?.code === 'claude.unexpected', false, done.error?.detail);
    return done.error ?? done.structured;
  };
  const filament = (name) => kept.answer().configuration.filaments.find((f) => f.name === name);
  return { bench, front, kept, ask, filament, saves: () => front.made('PUT', '/api/configuration').length };
}
const texts = (answer) => answer.lines.map((l) => l.text);
const bodyOf = (request) => JSON.parse(String(request.body));

test('a filament is added under its catalog name or its own, and asked for again is there already', async () => {
  const { ask, filament, saves, kept } = setUp();
  const added = await ask('save_filament', { catalog_id: 'Generic PLA' });
  assert.deepEqual([added.filament.name, added.filament.material, added.filament.fits], ['Generic PLA', 'PLA', true]);
  assert.deepEqual(added.filament.profiles.map((p) => [p.name, p.layers]), [['Standard', 'medium']]);
  assert.equal(added.entry, kept.entries.at(-1).entry);
  assert.deepEqual(texts(added), ['Added the filament Generic PLA, with the profile Standard.']);
  const named = await ask('save_filament', { catalog_id: 'Generic PETG', name: 'Black PETG' });
  assert.equal(filament('Black PETG').id, named.filament.id);

  for (const again of [{ catalog_id: 'Generic PLA' }, { catalog_id: 'Generic PETG', name: 'black petg' }]) assert.equal((await ask('save_filament', again)).entry, null);
  assert.equal(saves(), 2);
});

test('a filament is renamed, and a name the screen refuses is refused in its words', async () => {
  const { ask, filament, saves } = setUp();
  const renamed = await ask('save_filament', { filament: 'PETG', name: 'Workshop PETG' });
  assert.equal(renamed.filament.id, filament('Workshop PETG').id);
  assert.equal((await ask('save_filament', { filament: renamed.filament.id, name: 'Workshop PETG' })).entry, null);

  const taken = await ask('save_filament', { filament: 'PLA', name: 'workshop petg' });
  assert.equal(taken.code, 'claude.bad_input');
  assert.match(taken.message, /workshop petg/i);
  const unknown = await ask('save_filament', { filament: 'ABS', name: 'x' });
  assert.deepEqual([unknown.code, unknown.found.map((f) => f.name).sort()], ['claude.no_such_name', ['G-Flex PETG', 'PLA', 'Workshop PETG']]);
  assert.equal((await ask('save_filament', { filament: 'PLA', catalog_id: 'Generic PLA', name: 'x' })).code, 'claude.bad_input');
  assert.equal(saves(), 1);
});

test('a profile takes settings by name, each held to the table as the screen holds it', async () => {
  const { ask, filament, saves } = setUp();
  const changed = await ask('save_profile', { filament: 'PETG', profile: 'Mount', layers: 'thick', settings: { wall_loops: 6 }, filament_settings: { nozzle_temperature: 245 }, flow: 'high_flow' });
  const own = filament('PETG').profiles.find((p) => p.name === 'Mount');
  assert.deepEqual([own.layers, own.overrides.wall_loops, own.filament_overrides.nozzle_temperature], ['thick', '6', { high_flow: '245' }]);
  assert.deepEqual([changed.profile.walls, changed.profile.layers], [6, 'thick']);
  assert.ok(changed.profile.changed_settings.some((c) => c.name === 'nozzle_temperature' && c.value.includes('245')));

  const back = await ask('save_profile', { filament: 'PETG', profile: 'Mount', settings: { wall_loops: null }, filament_settings: { nozzle_temperature: null } });
  assert.ok(back.entry);
  assert.equal(filament('PETG').profiles.find((p) => p.name === 'Mount').overrides?.wall_loops, undefined);

  for (const [input, where] of [
    [{ settings: { nozzle_temperature: 245 } }, /settings\.nozzle_temperature/], [{ filament_settings: { wall_loops: 2 } }, /filament_settings\.wall_loops/], [{ settings: { made_up: 1 } }, /settings\.made_up/],
  ]) assert.match((await ask('save_profile', { filament: 'PETG', profile: 'Mount', ...input })).message, where);
  assert.ok((await ask('save_profile', { filament: 'PETG', profile: 'Mount', settings: { wall_loops: 'many' } })).code);
  assert.equal(saves(), 2);
});

test('a new profile is one save, starts from the filament\'s first, and asked for again is there already', async () => {
  const { ask, filament, saves } = setUp();
  const input = { filament: 'PETG', name: 'Bracket', purpose: 'Brackets that carry weight', settings: { wall_loops: 7 } };
  const made = await ask('save_profile', input);
  const [first] = filament('PETG').profiles;
  const own = filament('PETG').profiles.find((p) => p.name === 'Bracket');
  assert.deepEqual(own, { id: made.profile.id, name: 'Bracket', purpose: 'Brackets that carry weight', layers: first.layers, overrides: { ...first.overrides, wall_loops: '7' }, filament_overrides: first.filament_overrides });
  assert.deepEqual(texts(made), ['Added the profile Bracket of PETG.']);
  assert.equal((await ask('save_profile', input)).entry, null);
  // the same name for another profile is the screen's refusal
  assert.equal((await ask('save_profile', { ...input, settings: { wall_loops: 2 } })).code, 'claude.bad_input');
  assert.equal(saves(), 1);
});

test('a plate\'s changes are saved as a profile, without the settings of single parts, which are named', async () => {
  const { bench, ask, filament } = setUp();
  const { part } = (await bench.call('make', { plate: 'a', input: { changes: { wall_loops: '8' } } })).structured;
  bench.plate(ALEX, 'a').document.stored.parts[0].changes = { wall_loops: '3' };
  const made = await ask('save_profile', { filament: 'PETG', name: 'From the plate', from_plate: 'a' }, { plate: 'a' });
  assert.equal(filament('PETG').profiles.find((p) => p.name === 'From the plate').overrides.wall_loops, '8');
  assert.equal(made.not_taken.length, 1);
  assert.equal(made.not_taken[0].part, part);
  assert.equal(made.not_taken[0].labels.length, 1);
  assert.equal((await ask('save_profile', { filament: 'PETG', name: 'Other', from_plate: 'gone' })).code, 'claude.bad_input');
});

test('a change another person saved first is refused with who and when, and nothing is merged', async () => {
  const { ask, front, kept } = setUp();
  const put = front.transport.send;
  front.transport.send = (request) => {
    if (request.method === 'PUT') { front.transport.send = put; front.saveFirst({ differences: { format: 2 }, by: 'Sam Rivera' }); }
    return put(request);
  };
  const refused = await ask('save_filament', { filament: 'PLA', name: 'Blue PLA' });
  assert.equal(refused.code, 'front.configuration_changed');
  assert.match(refused.message, /^Sam Rivera saved a change at .*, so this one is not saved\.$/);
  assert.deepEqual(kept.differences.filaments, undefined);

  const before = await ask('save_filament', { filament: 'PLA', name: 'Blue PLA' });
  front.transport.send = (request) => {
    if (request.method === 'PUT') { front.transport.send = put; front.saveFirst({ differences: { format: 2 }, by: 'Sam Rivera' }); }
    return put(request);
  };
  const putBack = await ask('put_back_configuration', { entry: kept.entries[0].entry });
  assert.ok(before.entry);
  assert.match(putBack.message ?? '', /^Sam Rivera saved a change at /);
});

test('what is deleted is gone for everyone and named, and the last one of its kind stays', async () => {
  const { ask, filament, kept, saves } = setUp({ differences: { format: 2, download_printers: [{ printer: 'Bambu Lab H2S 0.4 nozzle', nozzle_flow: 'standard' }] } });
  const several = await ask('delete_from_configuration', { profile: 'Standard' });
  assert.equal(several.code, 'claude.ambiguous_name');
  assert.deepEqual(several.found.map((f) => f.filament).sort(), ['G-Flex PETG', 'PLA']);

  const profile = await ask('delete_from_configuration', { profile: 'Draft' });
  assert.deepEqual([profile.removed, filament('PETG').profiles.some((p) => p.name === 'Draft')], [{ kind: 'profile', id: 'dpetgdraft', name: 'Draft', filament: 'PETG' }, false]);
  assert.equal((await ask('delete_from_configuration', { profile: 'dplastd' })).code, 'claude.bad_input');

  assert.equal((await ask('delete_from_configuration', { printer_type: 'Bambu Lab H2S' })).entry, kept.entries.at(-1).entry);
  assert.deepEqual(kept.answer().configuration.download_printers ?? [], []);
  await ask('delete_from_configuration', { filament: 'PLA' });
  await ask('delete_from_configuration', { filament: 'G-Flex PETG' });
  assert.equal((await ask('delete_from_configuration', { filament: 'PETG' })).message, 'The configuration needs at least one filament.');
  assert.equal(saves(), 4);
});

test('the History gives 20 at a time with who, when and through what, and an entry is put back once', async () => {
  const { ask, kept, filament, saves } = setUp({ differences: { format: 2 } });
  const first = kept.entries[0].entry;
  await ask('save_filament', { filament: 'PLA', name: 'Blue PLA' });
  kept.entries.at(-1).via = 'claude';
  for (let n = 0; n < 22; n += 1) kept.addEntry({ entry: `printers${String(n).padStart(12, '0')}`, at: `2026-12-15T10:${10 + n}:00Z`, by: { name: 'Sam Rivera' }, kind: 'printers', lines: [] });
  const page = await ask('see_configuration_history', {});
  assert.deepEqual([page.entries.length, page.more, page.entries[0].via, page.entries[1].via], [20, 4, 'claude', null]);
  assert.match(page.entries[0].at, /^2026-12-16T\d\d:\d\d:00-08:00$/);
  const older = await ask('see_configuration_history', { before: page.entries.at(-1).entry });
  assert.deepEqual([older.entries.length, older.more], [4, undefined]);
  assert.equal((await ask('see_configuration_history', { entry: first })).entries[0].can_put_back, true);
  assert.equal((await ask('see_configuration_history', { entry: 'gone' })).code, 'claude.no_such_name');

  const put = await ask('put_back_configuration', { entry: first });
  assert.ok(filament('PLA'));
  assert.equal(put.entry, kept.revision && [...kept.saves.keys()].at(-1));
  assert.equal((await ask('put_back_configuration', { entry: first })).entry, null);
  assert.equal(saves(), 2);
});

test('the catalog is searched as the page searches it: what fits the printers first, and nothing named loosely', async () => {
  const { ask } = setUp();
  const names = (answer) => answer.filaments.map((f) => [f.catalog_id, f.fits]);
  assert.deepEqual(names(await ask('search_filament_catalog', { material: 'PETG' })), [['Bambu PETG HF', true], ['Generic PETG', true]]);
  assert.deepEqual(names(await ask('search_filament_catalog', { words: 'polylite' })), [['Polymaker PolyLite PLA', false]]);
  assert.deepEqual(names(await ask('search_filament_catalog', { words: 'polylite', printer: 'Shop H2S' })), []);
  assert.deepEqual(names(await ask('search_filament_catalog', { words: 'polylite', printer: 'Bambu Lab A1' })), [['Polymaker PolyLite PLA', true]]);
  assert.equal((await ask('search_filament_catalog', { brand: 'Poly' })).code, 'claude.no_such_name');
});

test('slicer files are told with a key each and change nothing until some are taken, and are taken once', async () => {
  const { ask, front, kept, saves } = setUp();
  const own = front.unscripted.bind(front);
  front.unscripted = (method, path, body, headers) => {
    const asked = method === 'POST' && path === '/api/catalog/entries' ? JSON.parse(String(body)) : null;
    if (asked && (!asked.printers.length || !asked.filaments.length)) return steps.answer(200, example(`slicer-import/entries-by-${asked.printers.length ? 'printer' : 'name'}.json`));
    if (method === 'GET' && path.startsWith('/api/filament-values')) return steps.answer(200, example('slicer-import/filament-values.json'));
    return own(method, path, body, headers);
  };
  const files = [
    { name: 'Strong bracket.json', bytes: encoded(example('slicer-import/process-preset.json')) }, { name: 'Workshop PETG.json', bytes: encoded(example('slicer-import/filament-preset.json')) },
    { name: 'notes.txt', bytes: encoded('x') },
  ];
  const uploads = ['u1', 'u2', 'u3'];
  const { found } = await ask('import_slicer_files', { uploads }, { files });
  const keys = found.filter((f) => f.key);
  assert.deepEqual(keys.map((f) => [f.kind, f.name]), [['profile', 'Strong bracket'], ['filament', 'Workshop PETG']]);
  assert.deepEqual(found.filter((f) => f.cannot).map((f) => f.name), ['notes.txt']);
  assert.equal(saves(), 0);

  const take = keys.map((f) => f.key);
  const added = await ask('import_slicer_files', { uploads, take }, { files });
  assert.equal(added.added.length, 2);
  assert.equal(added.entry, kept.entries.at(-1).entry);
  const again = await ask('import_slicer_files', { uploads, take }, { files });
  assert.deepEqual([again.added, again.entry], [[], null]);
  assert.equal((await ask('import_slicer_files', { uploads, take: ['none'] }, { files })).code, 'claude.no_such_name');
  assert.equal(saves(), 1);
});

test('a printer connector is added to the configuration named, with its pairing said as it stands', async () => {
  const { ask, front } = setUp();
  const list = choosingExample('wizard-front/printers-every-configuration.json');
  const waiting = { ...list.connectors[0], id: 'd81c4e0a7b2f9d366', name: 'Workshop', state: 'pairing', configuration: POPCORN.id };
  const own = front.unscripted.bind(front);
  front.unscripted = (method, path, ...rest) => (method === 'GET' && path.startsWith('/api/printers?configurations=all')
    ? steps.answer(200, { ...list, connectors: front.made('POST', '/api/printer/connectors').length ? [...list.connectors, waiting] : list.connectors }) : own(method, path, ...rest));
  const added = await ask('add_printer_connector', { name: 'Workshop', pairing_code: 'ABCD-1234' });
  assert.deepEqual([added.printer_connector.id, added.took_token], [waiting.id, false]);
  const [request] = front.made('POST', '/api/printer/connectors');
  assert.deepEqual([request.headers['x-penguinslicer-group'] ?? request.headers['X-PenguinSlicer-Group'], bodyOf(request)], [POPCORN.id, { code: 'ABCD-1234', name: 'Workshop' }]);

  front.script('POST', '/api/printer/connectors', steps.answer(404, printersExample('printer-pairing-code-unknown.json')));
  const wrong = await ask('add_printer_connector', { name: 'Garage', pairing_code: 'ABCD-1235' });
  assert.equal(wrong.code, printersExample('printer-pairing-code-unknown.json').code);
  assert.equal((await ask('add_printer_connector', { name: 'Shop', pairing_code: 'ABCD-1235' })).code, 'claude.bad_input');
  assert.equal(front.made('POST', '/api/printer/connectors').length, 2);
});

test('a printer, a printer connector and a printer type for download are changed as their screens change them', async () => {
  const { bench, front, kept } = setUp();
  const change = async (input) => { const done = await bench.call('change_printers', { input }); return done.error ?? done.structured; };
  const printer = `/api/printer/printers/${SHOP_H2S}`;
  await change({ printer: { id: 'Shop H2S', name: 'Big H2S', nozzles: [{ diameter_mm: 0.6, flow: 'high_flow' }, { diameter_mm: 0.4, flow: 'high_flow' }] } });
  const { save, ...sent } = bodyOf(front.made('PATCH', printer)[0]);
  assert.match(save, /^[a-z0-9]{20}$/);
  assert.deepEqual(sent, { name: 'Big H2S', nozzles_added: [{ diameter_mm: 0.4, flow: 'high_flow' }], nozzles_removed: [{ diameter_mm: 0.4, flow: 'standard' }] });
  for (const wrong of [{ name: 'Garage P2S' }, { nozzles: [{ diameter_mm: 0.3, flow: 'standard' }] }]) assert.equal((await change({ printer: { id: SHOP_H2S, ...wrong } })).code, 'claude.bad_input');
  assert.equal(front.made('PATCH', printer).length, 1);

  const moved = await change({ printer_connector: { id: 'Shop', configuration: 'Only me' } });
  assert.equal(moved.printer_connector.configuration, ONLY_ME.id);
  assert.deepEqual(bodyOf(front.made('PATCH', `/api/printer/connectors/${SHOP_CONNECTOR}`)[0]), { configuration: ONLY_ME.id });

  const type = { configuration: POPCORN.id, printer_type: 'Bambu Lab A1' };
  assert.deepEqual((await change({ download_type: type })).download_type.nozzle, { diameter_mm: 0.4, flow: 'standard' });
  assert.equal((await change({ download_type: type })).entry, null);
  assert.deepEqual(kept.answer().configuration.download_printers, [{ printer: 'Bambu Lab A1 0.4 nozzle', nozzle_flow: 'standard' }]);
  assert.equal((await change({ download_type: type, printer: { id: 'Shop H2S' } })).code, 'claude.bad_input');
});

test('a printer and a printer connector are removed from the configuration they are in', async () => {
  const { bench, front } = setUp();
  const remove = async (input) => (await bench.call('remove_printer', { input })).structured.removed;
  assert.equal((await remove({ printer: 'Home P1S' })).kind, 'printer');
  assert.equal((await remove({ printer_connector: 'Shop' })).id, SHOP_CONNECTOR);
  const groups = front.requests.filter((r) => r.method === 'DELETE').map((r) => r.headers['x-penguinslicer-group'] ?? r.headers['X-PenguinSlicer-Group']);
  assert.deepEqual(groups, [ONLY_ME.id, POPCORN.id]);
});
