// The files of an import from Bambu Studio or Orca Slicer (src/config/slicer-import/preset-files.js):
// each of the six kinds read, a bundle's list of contents and its other files passed over, and a file
// that is broken, truncated, locked, too large or none of the kinds given its own fault while the
// others are read.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { ACCEPT, MAX_ENTRIES, MAX_PRESET_BYTES, MAX_UNPACKED_BYTES, programOf, readPresetFiles } from '../src/config/slicer-import/preset-files.js';
import { zipOf } from './fakes/zip-file.js';

const file = (name, bytes) => new File([bytes], name);
const one = { name: 'filament/Made up.json', text: '{"name": "Made up"}' };
const faultsOf = async (...files) => (await readPresetFiles(files)).faults.map((f) => f.fault);

test('each kind of file is read, in the order given; an archive\'s JSON alone, without its list of contents', async () => {
  const bundle = zipOf([
    { name: 'bundle_structure.json', text: '{"bundle_id": "0000_made_up"}' },
    one,
    { name: '../process\\Stored.json', text: '{"name": "Stored"}', stored: true },
    { name: '__MACOSX/filament/._Made up.json', text: 'x' },
    { name: 'printer/cover.png', text: 'x' },
  ]);
  for (const kind of ['zip', 'bbscfg', 'bbsflmt', 'orca_printer', 'ORCA_FILAMENT']) {
    const read = await readPresetFiles([file(`mine.${kind}`, bundle)]);
    assert.deepEqual(read, { texts: [{ file: `mine.${kind}`, text: one.text }, { file: `mine.${kind}`, text: '{"name": "Stored"}' }], faults: [] }, kind);
  }
  const { texts } = await readPresetFiles([file('b.json', '{}'), file('a.zip', zipOf([one]))]);
  assert.deepEqual(texts.map((t) => t.file), ['b.json', 'a.zip']);
  assert.equal(ACCEPT, '.json,.zip,.bbscfg,.bbsflmt,.orca_printer,.orca_filament');
});

test('a file is read by what it holds, whichever of the endings it has', async () => {
  const { texts, faults } = await readPresetFiles([file('a.orca_filament', '\ufeff\n {"name": "Made up"}'), file('b.json', zipOf([one]))]);
  assert.deepEqual(faults, []);
  assert.deepEqual(texts.map((t) => JSON.parse(t.text.trim()).name), ['Made up', 'Made up']);
  assert.deepEqual(await faultsOf(file('x.bbsflmt', `{${' '.repeat(MAX_PRESET_BYTES)}}`)), ['too_large']);
});

test('a file that cannot be read has its fault, and the others are still read', async () => {
  const good = zipOf([one]);
  const read = await readPresetFiles([file('a.zip', good.subarray(0, good.length - 30)), file('b.zip', good), file('notes.txt', 'x')]);
  assert.deepEqual(read.faults, [{ file: 'a.zip', fault: 'damaged' }, { file: 'notes.txt', fault: 'kind' }]);
  assert.deepEqual(read.texts.map((t) => t.file), ['b.zip']);

  assert.deepEqual(await faultsOf(file('x.zip', 'not an archive')), ['damaged']);
  assert.deepEqual(await faultsOf(file('x.zip', '')), ['damaged']);
  assert.deepEqual(await faultsOf(file('x.zip', zipOf([{ ...one, crc: 1 }]))), ['damaged']);
  assert.deepEqual(await faultsOf(file('x.zip', zipOf([{ ...one, method: 12 }]))), ['damaged']);
  assert.deepEqual(await faultsOf(file('x.zip', zipOf([{ ...one, stored: true, method: 8 }]))), ['damaged']);
  assert.deepEqual(await faultsOf(file('x.zip', zipOf([{ ...one, flags: 1 }]))), ['locked']);
  assert.deepEqual(await faultsOf(file('x.zip', zipOf([{ name: 'cover.png', text: 'x' }]))), ['empty']);
  assert.deepEqual(await faultsOf({ name: 'x.json', size: 1, arrayBuffer: async () => { throw new Error('gone'); } }), ['unreadable']);
});

test('an archive cut or changed at any byte is refused or read, and never fails otherwise', async () => {
  const good = zipOf([one, { name: 'b.json', text: '{"name": "b"}', stored: true }]);
  for (let at = 0; at < good.length; at += 1) {
    const changed = Buffer.from(good);
    changed[at] ^= 0xff;
    for (const bytes of [changed, good.subarray(0, at)]) {
      const { texts, faults } = await readPresetFiles([file('x.zip', bytes)]);
      assert.ok(texts.length + faults.length >= 1);
    }
  }
});

test('the limits: the entries, one preset\'s size, and the bytes unpacked over all the files', async () => {
  const many = Array.from({ length: MAX_ENTRIES + 1 }, (_, n) => ({ name: `${n}.json`, text: '', stored: true }));
  assert.deepEqual(await faultsOf(file('x.zip', zipOf(many))), ['too_large']);
  // a small archive that unpacks to more than one preset may hold, and one that holds as much unpacked
  for (const stored of [false, true]) {
    assert.deepEqual(await faultsOf(file('x.zip', zipOf([{ name: 'a.json', text: ' '.repeat(MAX_PRESET_BYTES + 1), stored }]))), ['too_large']);
  }
  assert.deepEqual(await faultsOf(file('x.json', ' '.repeat(MAX_PRESET_BYTES + 1))), ['too_large']);
  const full = { text: ' '.repeat(MAX_PRESET_BYTES) };
  const half = zipOf(Array.from({ length: MAX_UNPACKED_BYTES / MAX_PRESET_BYTES / 2 }, (_, n) => ({ ...full, name: `${n}.json` })));
  const read = await readPresetFiles([file('a.zip', half), file('b.zip', half), file('c.json', '{}')]);
  assert.equal(read.texts.length, 32);
  assert.deepEqual(read.faults, [{ file: 'c.json', fault: 'too_large' }]);
});

test('the program is told by the kinds only one of them writes', () => {
  assert.equal(programOf(['bbsflmt', 'json']), 'bambu_studio');
  assert.equal(programOf(['orca_printer']), 'orca_slicer');
  assert.equal(programOf(['zip', 'json']), null);
  assert.equal(programOf(['bbscfg', 'orca_filament']), null);
});
