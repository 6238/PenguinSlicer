// The tools that read more of a configuration (engine/tools/configuration.js): the catalog searched as the
// page searches it, and the History. What each list says is held by the page's own tests.
import { after, test } from 'node:test';
import assert from 'node:assert/strict';

import { tools } from '../../engine/tools/configuration.js';
import { ALEX, createBench } from './bench.js';

const POPCORN = ALEX.configurations[1];
const benches = [];
after(() => Promise.all(benches.map((b) => b.close())));

// A configuration kept by the front server, and `ask`, which gives a tool's answer.
function setUp() {
  const bench = createBench(tools);
  benches.push(bench);
  const front = bench.front(ALEX);
  const kept = front.keepConfiguration({ format: 2 });
  const ask = async (name, input) => {
    const done = await bench.call(name, { input: { configuration: POPCORN.name, ...input } });
    assert.equal(done.error?.code === 'claude.unexpected', false, done.error?.detail);
    return done.error ?? done.structured;
  };
  return { kept, ask };
}

test('the History gives 20 at a time with who and when, and one entry by its id', async () => {
  const { ask, kept } = setUp();
  const first = kept.entries[0].entry;
  for (let n = 0; n < 23; n += 1) kept.addEntry({ entry: `printers${String(n).padStart(12, '0')}`, at: `2026-12-15T10:${10 + n}:00Z`, by: { name: 'Sam Rivera' }, kind: 'printers', lines: [] });
  const page = await ask('see_configuration_history', {});
  assert.deepEqual([page.entries.length, page.more], [20, 4]);
  const all = [...page.entries, ...(await ask('see_configuration_history', { before: page.entries.at(-1).entry })).entries];
  assert.equal(new Set(all.map((e) => e.entry)).size, 24);
  assert.deepEqual(all.find((e) => e.entry === 'printers000000000000'), { entry: 'printers000000000000', at: '2026-12-15T02:10:00-08:00', by: 'Sam Rivera', lines: [] });
  const one = await ask('see_configuration_history', { entry: first });
  assert.deepEqual([one.entries.map((e) => e.entry), one.more], [[first], undefined]);
  assert.equal((await ask('see_configuration_history', { entry: 'gone' })).code, 'claude.no_such_name');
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
