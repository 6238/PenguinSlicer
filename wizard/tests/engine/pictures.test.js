// The pictures Claude is given (engine/pictures/) show what the lists beside them say, and each is a
// PNG within its size. The pictures are made by the calls' own objects in the pool's threads, and read
// back here from their bytes.
import { after, test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { inflateSync } from 'node:zlib';

import { writeNumber } from '../../engine/pictures/digits.js';
import { drawPlate } from '../../engine/pictures/drawing.js';
import { MOST_BYTES } from '../../engine/pictures/index.js';
import { readRealPart } from '../geometry/helpers.js';
import { addBox, createBench, tool } from './bench.js';

const sliced = (name) => readFileSync(new URL(`../sliced/${name}.gcode.3mf`, import.meta.url));

// A PNG of the engine's as {width, height, at(x, y) -> [r, g, b]}.
function readPng(data) {
  const bytes = Buffer.from(data);
  assert.equal(bytes.toString('latin1', 1, 4), 'PNG');
  const chunks = {};
  for (let at = 8; at < bytes.length;) {
    const length = bytes.readUInt32BE(at);
    chunks[bytes.toString('latin1', at + 4, at + 8)] = bytes.subarray(at + 8, at + 8 + length);
    at += length + 12;
  }
  const [width, height] = [chunks.IHDR.readUInt32BE(0), chunks.IHDR.readUInt32BE(4)];
  const rows = inflateSync(chunks.IDAT);
  const table = Array.from({ length: chunks.PLTE.length / 3 }, (_, n) => [...chunks.PLTE.subarray(n * 3, n * 3 + 3)]);
  return { width, height, at: (x, y) => table[rows[y * (width + 1) + 1 + x]] };
}

// Where `number` is written in the picture, as the middles of its boxes: a white number on a dark box.
function placesOf(picture, number) {
  const blank = { width: 60, height: 40, pixels: new Uint8ClampedArray(60 * 40 * 4) };
  const { left, top, wide, high } = writeNumber(blank, number, [30, 20]);
  const light = ([r, g, b]) => r + g + b > 600;
  const ink = [];
  for (let y = 0; y < high; y += 1) for (let x = 0; x < wide; x += 1) ink.push(blank.pixels[((top + y) * 60 + left + x) * 4] === 255);
  const found = [];
  const lit = Array.from({ length: picture.height }, (_, y) => Array.from({ length: picture.width }, (_x, x) => light(picture.at(x, y))));
  for (let y = 0; y + high <= picture.height; y += 1) {
    for (let x = 0; x + wide <= picture.width; x += 1) {
      if (ink.every((on, n) => lit[y + Math.floor(n / wide)][x + (n % wide)] === on)) found.push([x + wide / 2, y + high / 2]);
    }
  }
  return found;
}
const red = ([r, g, b]) => r > 2 * g && r > 2 * b;
const near = (colour, [r, g, b], by = 24) => Math.abs(((colour >> 16) & 255) - r) <= by && Math.abs(((colour >> 8) & 255) - g) <= by && Math.abs((colour & 255) - b) <= by;
function count(picture, is) {
  let n = 0;
  for (let y = 0; y < picture.height; y += 1) for (let x = 0; x < picture.width; x += 1) n += is(picture.at(x, y)) ? 1 : 0;
  return n;
}

const bench = createBench([
  tool('plate', async ({ input, wizard, pictures }) => {
    await addBox(wizard, 'wide', [60, 40, 10]);
    await addBox(wizard, 'small', [30, 30, 10]);
    const ids = wizard.layout.model().instances.map((i) => i.id);
    wizard.layout.place([{ id: ids[0], x: 80, y: 70 }, { id: ids[1], x: 250, y: 240 }]);
    wizard.layout.endDrag(ids);
    await wizard.settled();
    const { printer, instances } = wizard.layout.model();
    return { structured: { min: printer.min, max: printer.max }, pictures: [await pictures.plate({ printer, instances, from: input.from, problems: input.problem ? [ids[1]] : [] })] };
  }, { needsPlate: 'new' }),
  tool('faces', async ({ wizard, pictures }) => {
    const key = await addBox(wizard, 'wide', [60, 40, 10]);
    const faces = await wizard.layout.patches(wizard.layout.model().instances[0].id);
    return { structured: { faces: faces.length }, pictures: [await pictures.faces({ part: key, faces, share: 4 })] };
  }, { needsPlate: 'new' }),
  tool('layer', async ({ input, pictures }) => ({ structured: {}, pictures: [await pictures.layer({ slicedFile: sliced(input.file), layer: input.layer })] }), { needsPlate: 'new' }),
], { threads: 2 });
after(() => bench.close());

async function pictureOf(name, input = {}) {
  const done = await bench.call(name, { input });
  assert.equal(done.error, undefined, JSON.stringify(done.error));
  const [{ data, mime_type: type }] = done.pictures;
  assert.equal(type, 'image/png');
  assert.ok(data.byteLength <= MOST_BYTES, `${data.byteLength} bytes`);
  return { ...done.structured, picture: readPng(data), bytes: data.byteLength };
}

test('the plate from above has each instance\'s number where the list says it lies, x to the right and y to the back', async () => {
  const { picture, min, max } = await pictureOf('plate', { from: 'above', problem: true });
  // the build plate lies inside an edge of 28 pixels, its front at the bottom
  const scale = (picture.width - 56) / (max[0] - min[0]);
  const at = ([x, y]) => [28 + (x - min[0]) * scale, picture.height - 28 - (y - min[1]) * scale];
  for (const [number, place] of [[1, [80, 70]], [2, [250, 240]]]) {
    const found = placesOf(picture, number);
    assert.equal(found.length, 1);
    const [x, y] = at(place);
    assert.ok(Math.hypot(found[0][0] - x, found[0][1] - y) < 3, `${number} is at ${found[0]}, not at ${[x, y]}`);
  }
  // the instance with a problem is red over its 30 by 30 mm, and nothing else is
  const size = count(picture, red) / scale ** 2;
  assert.ok(size > 800 && size < 905, `${size} square mm are red`);
});

test('the plate from the front, the right and above has every number too', async () => {
  const { picture } = await pictureOf('plate', { from: 'angle' });
  const [[x1, y1]] = placesOf(picture, 1);
  const [[x2, y2]] = placesOf(picture, 2);
  assert.ok(y2 < y1, 'what lies further back is higher');
  assert.ok(x2 > x1, 'what lies further right is further right');
  assert.equal(count(picture, red), 0);
});

test('each face of the list has its number once, over the two views', async () => {
  const { picture, faces, bytes } = await pictureOf('faces');
  assert.equal(faces, 6);
  for (let number = 1; number <= faces; number += 1) assert.equal(placesOf(picture, number).length, 1, `face ${number}`);
  assert.ok(bytes <= MOST_BYTES / 4);
});

test('a layer shows its own lines in the colours of the layer preview', async () => {
  const { picture } = await pictureOf('layer', { file: 'pair-supports', layer: 40 });
  const of = (colour) => count(picture, (c) => near(colour, c)) / (picture.width * picture.height);
  assert.ok(of(0x2b5c9e) > 0.01, 'walls');
  assert.ok(of(0xe0912f) > 0.01, 'infill');
  assert.ok(of(0x9a8fb8) > 0.0005, 'supports');
  const first = (await pictureOf('layer', { file: 'spacer-1-prusa', layer: 1 })).picture;
  assert.ok(count(first, (c) => near(0x2f9e7a, c)) > 1000, 'the bottom surface');
});

test('a layer past the last is refused with the number of the last', async () => {
  const done = await bench.call('layer', { input: { file: 'spacer-1', layer: 14 } });
  assert.equal(done.error.code, 'claude.bad_input');
  assert.match(done.error.message, /13/);
});

test('a plate full of detailed parts stays within a size it is given', () => {
  const { positions } = readRealPart('outer-clamp.stl');
  const instances = Array.from({ length: 12 }, (_, n) => ({
    number: n + 1, ref: 'a', rotation: [1, 0, 0, 0], angle: n * 17, x: 40 + (n % 4) * 80, y: 50 + Math.floor(n / 4) * 100, colour: 0xb4bf96 + n * 0x030507, problem: false,
  }));
  const how = { printer: { min: [0, 0], max: [340, 320] }, instances, meshes: { a: new Float32Array(positions) }, from: 'angle' };
  const large = drawPlate({ ...how, most: MOST_BYTES });
  assert.ok(large.byteLength <= MOST_BYTES);
  assert.ok(placesOf(readPng(large), 12).length === 1);
  assert.ok(drawPlate({ ...how, most: 12_000 }).byteLength <= 12_000);
});

test('a number keeps within the picture, whatever its place', () => {
  const picture = { width: 50, height: 30, pixels: new Uint8ClampedArray(50 * 30 * 4) };
  const { left, top, wide, high } = writeNumber(picture, 127, [49, -5]);
  assert.ok(left >= 0 && top === 0 && left + wide === 50 && high < 30);
});
