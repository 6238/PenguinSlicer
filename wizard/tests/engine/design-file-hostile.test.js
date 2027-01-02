// Design files that are damaged or made to harm: each is refused with its report, or the part is left
// out with its reason, and none is read past the limits (wizard/engine/design-file/).
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { readDesignFile } from '../../engine/design-file/index.js';
import { boxFile, filler } from '../fakes/stl.js';
import { zipOf } from '../fakes/zip-file.js';
import { designFile, tableOfSettings } from './design-files.js';

const table = tableOfSettings();
const readBytes = (bytes, name = 'design.3mf', more = {}) => readDesignFile({ bytes, name, ...more }, { table, api: null, printer: null });
const read = (name) => readBytes(designFile(name), name);
const code = (wanted) => (error) => { assert.equal(error.report?.code, wanted, error.stack); return true; };
const MODEL = '3D/3dmodel.model';
const SQUARE = '<mesh><vertices><vertex x="0" y="0" z="0"/><vertex x="9" y="0" z="0"/><vertex x="0" y="9" z="0"/><vertex x="0" y="0" z="9"/></vertices>'
  + '<triangles><triangle v1="0" v2="2" v3="1"/><triangle v1="0" v2="1" v3="3"/><triangle v1="0" v2="3" v3="2"/><triangle v1="1" v2="2" v3="3"/></triangles></mesh>';
const modelOf = (objects, items) => zipOf([{ name: MODEL, text: `<model><resources>${objects}</resources><build>${items}</build></model>` }]);

for (const [file, wanted] of [
  ['hostile-document-type.3mf', 'claude.design_unreadable'],
  ['hostile-holds-itself.3mf', 'claude.design_unreadable'],
  ['hostile-nested-too-deep.3mf', 'claude.design_unreadable'],
  ['hostile-entry-outside.3mf', 'claude.design_unreadable'],
  ['hostile-corner-not-there.3mf', 'claude.design_unreadable'],
  ['hostile-not-a-number.3mf', 'claude.design_unreadable'],
  ['hostile-not-closed.3mf', 'claude.design_unreadable'],
  ['hostile-unpacks-too-large.3mf', 'claude.design_too_large'],
  ['hostile-too-many-entries.3mf', 'claude.design_too_large'],
  ['no-model.3mf', 'claude.design_unreadable'],
  ['nothing-to-print.3mf', 'claude.design_empty'],
]) test(`${file} is refused`, () => assert.rejects(read(file), code(wanted)));

test('an archive cut short, a locked one and a file that is neither form are refused', async () => {
  const whole = designFile('copies.3mf');
  await assert.rejects(readBytes(whole.slice(0, whole.length - 30)), code('claude.design_unreadable'));
  await assert.rejects(readBytes(zipOf([{ name: MODEL, text: '<model/>', flags: 1 }])), code('claude.design_unreadable'));
  await assert.rejects(readBytes(new TextEncoder().encode('solid made up\nfacet normal 0 0 1\n'), 'a.stl', { units: 'mm' }), code('claude.design_unreadable'));
  await assert.rejects(readBytes(new Uint8Array(0)), code('claude.design_unreadable'));
  await assert.rejects(readBytes(new Uint8Array(filler(7_864_321)), 'a.stl', { units: 'mm' }), code('claude.design_too_large'));
});

test('a file as large as its archive says nothing of is refused by what it unpacks to, over all its entries', async () => {
  const half = ' '.repeat(17 * 1024 * 1024);
  const bytes = zipOf([{ name: MODEL, text: `<model>${half}</model>` }, { name: 'Metadata/model_settings.config', text: `<config>${half}</config>` }]);
  await assert.rejects(readBytes(bytes), code('claude.design_too_large'));
});

test('a part of a hundred million copies of a shape is not added and never built', async () => {
  const { parts, notAdded } = await read('hostile-many-copies.3mf');
  assert.equal(parts.length, 0);
  assert.match(notAdded[0].why, /^Part 1 is .* PenguinSlicer takes parts up to 7\.5 MB, so it was not added\.$/);
});

test('a hundred million copies of nothing are not looked into', async () => {
  const { parts } = await read('hostile-many-empty-copies.3mf');
  assert.deepEqual(parts.map((p) => p.stl_bytes.byteLength), [84 + 50 * 8]);
});

test('parts past the limit are named and not built, and so is a quantity past it', async () => {
  const sizes = Array.from({ length: 40 }, (_, n) => `<item objectid="1" transform="${n + 1} 0 0 0 1 0 0 0 1 0 0 0"/>`).join('');
  const many = await readBytes(modelOf(`<object id="1" name="Strip">${SQUARE}</object>`, sizes));
  assert.deepEqual([many.parts.length, many.notAdded], [25, [{ name: 'Strip', why: 'Up to 25 different parts can be printed together, so Strip was not added.' }]]);
  const copies = await readBytes(modelOf(`<object id="1" name="Strip">${SQUARE}</object>`, '<item objectid="1"/>'.repeat(5000)));
  assert.deepEqual([copies.parts[0].quantity, copies.places, copies.notAdded.length], [150, null, 1]);
});

test('a name from the file is cleaned, and names a part setting nothing of the code reads', async () => {
  const settings = '<config><object id="1"><metadata key="name" value="&lt;b&gt;A&#x202e;B&#10;"/><metadata key="__proto__" value="1"/><metadata key="constructor" value="1"/></object></config>';
  const bytes = zipOf([{ name: MODEL, text: `<model><resources><object id="1">${SQUARE}</object></resources><build><item objectid="1"/></build></model>` }, { name: 'Metadata/model_settings.config', text: settings }]);
  const { parts, asksFor } = await readBytes(bytes);
  assert.equal(parts[0].name, '<b>AB');
  assert.deepEqual([asksFor.parts[0].settings, asksFor.not_taken[0].why], [[], 'unknown']);
});

test('a transform that flattens the part leaves it no shape', async () => {
  const { notAdded } = await readBytes(modelOf(`<object id="1" name="Flat">${SQUARE}</object>`, '<item objectid="1" transform="1 0 0 0 1 0 0 0 0 0 0 0"/>'));
  assert.deepEqual(notAdded, [{ name: 'Flat', why: 'The file gives it no solid shape.' }]);
});

test('an STL that says more triangles than it holds is refused', async () => {
  const bytes = new Uint8Array(boxFile()).slice(0, 300);
  await assert.rejects(readBytes(bytes, 'a.stl', { units: 'mm' }), code('claude.design_unreadable'));
});
