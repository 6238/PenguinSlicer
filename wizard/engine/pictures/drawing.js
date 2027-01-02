// The pictures Claude is given, drawn in a thread of the geometry pool (index.js asks for them): the
// plate, a part's faces and one layer of a sliced file. Each is a PNG of at most `most` bytes, made
// smaller until it is.
import { drawTriangles, newSheet, parallel, pixelsOf, placeOf } from '../../src/geometry/picture.js';
import { GROUP_COLOURS, parseGcode, readZipEntry } from '../../src/preview/gcode.js';
import { placeInstances } from '../../src/preview/ghost.js';
import { badInput } from '../../src/sentences/tool-sentences.js';
import { ToolRefusal } from '../refusal.js';
import { writeNumber } from './digits.js';
import { pngOf } from './png.js';

const LARGEST_PX = 900;
const SMALLER = 0.8;
const ABOVE = [0, 0, 1];
// from the front, the right and above, as the small picture on a part's row
const ANGLE = [0.55, -0.7, 0.6];
const BED = 0xe3e7ec, LINE = 0xc2cad3, EDGE = 0x7c8894, KEPT_CLEAR = 0xb9c0c8, PROBLEM = 0xd2382f, SCALE_INK = 0x5a6672;
const PART = 0xb9c2cc;
const FACES = [0x2b6fc2, 0xe0812f, 0x2f9e5a, 0xb04fb0, 0xc9a21a, 0x23a0b0, 0xd0506a, 0x7a62c8, 0x6f8f2a, 0x9a6a3a];
const GRID_MM = 50;
// how far apart the lines are on a picture that shows `mm` of the plate
const gridFor = (mm) => (mm > 120 ? GRID_MM : mm > 25 ? 10 : 5);
const GCODE = 'Metadata/plate_1.gcode';

// A PNG of at most `most` bytes: `draw(px)` gives the picture at most px pixels wide and high.
function within(most, draw) {
  for (let px = LARGEST_PX; ; px = Math.floor(px * SMALLER)) {
    const data = pngOf(draw(px));
    if (data.byteLength <= most) return data;
  }
}

const quad = (a, b, c, d) => [...a, ...b, ...c, ...a, ...c, ...d];
const rect = (x0, y0, x1, y1, z) => quad([x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]);

// A sheet for `box` seen along `view`, its longer side `px` pixels, and its camera.
function sheetFor(box, view, px, margin) {
  const square = newSheet(1, 1);
  const unit = parallel(square, { view, box });
  const corners = Array.from({ length: 8 }, (_, k) => placeOf(unit, [0, 1, 2].map((n) => ((k >> n) & 1 ? box.max[n] : box.min[n]))));
  const wide = Math.max(...corners.map((c) => c[0])) - Math.min(...corners.map((c) => c[0]));
  const high = Math.max(...corners.map((c) => c[1])) - Math.min(...corners.map((c) => c[1]));
  const inner = px - 2 * margin;
  const longest = Math.max(wide, high);
  const sheet = newSheet(Math.max(1, Math.round((wide / longest) * inner)) + 2 * margin, Math.max(1, Math.round((high / longest) * inner)) + 2 * margin);
  return { sheet, camera: parallel(sheet, { view, box, margin }) };
}

// The build plate with a line every `grid` mm, and the area the printer keeps clear.
function drawBed(sheet, camera, { min, max, keep_clear: keepClear }, grid = GRID_MM) {
  const lay = (positions, colour) => drawTriangles(sheet, camera, positions, { colour, flat: true });
  const half = 0.75 / camera.scale;      // a line of a pixel and a half
  const up = 0.05;                       // what is drawn on the build plate lies over it
  lay(rect(min[0], min[1], max[0], max[1], 0), BED);
  if (keepClear?.length >= 3) for (let k = 2; k < keepClear.length; k += 1) lay([keepClear[0], keepClear[k - 1], keepClear[k]].flatMap(([x, y]) => [x, y, up]), KEPT_CLEAR);
  for (let x = Math.ceil(min[0] / grid) * grid; x <= max[0]; x += grid) lay(rect(x - half, min[1], x + half, max[1], 2 * up), LINE);
  for (let y = Math.ceil(min[1] / grid) * grid; y <= max[1]; y += grid) lay(rect(min[0], y - half, max[0], y + half, 2 * up), LINE);
  for (const [x0, y0, x1, y1] of [[min[0], min[1], max[0], min[1]], [min[0], max[1], max[0], max[1]], [min[0], min[1], min[0], max[1]], [max[0], min[1], max[0], max[1]]]) {
    lay(rect(x0 - 2 * half, y0 - 2 * half, x1 + 2 * half, y1 + 2 * half, 3 * up), EDGE);
  }
}

// The millimetres of the lines, along the front and the left edge: the numbers `x` and `y` are given in.
function writeScale(picture, camera, { min, max }, grid = GRID_MM) {
  const write = (number, at) => writeNumber(picture, number, at, { size: 1, ink: SCALE_INK, box: null });
  for (let x = Math.ceil(min[0] / grid) * grid; x <= max[0]; x += grid) { const [px, py] = placeOf(camera, [x, min[1], 0]); write(x, [px, py + 9]); }
  for (let y = Math.ceil(min[1] / grid) * grid; y <= max[1]; y += grid) { const [px, py] = placeOf(camera, [min[0], y, 0]); write(y, [px - 13, py]); }
}

// drawPlate({printer, instances, meshes, from, most}): `printer` {min, max, height, keep_clear?},
// `instances` [{number, ref, rotation, angle, x, y, colour, problem}] in the plate configuration's
// terms, `meshes` each part's corners by `ref`.
export function drawPlate({ printer, instances, meshes, from, most }) {
  const placed = instances.map((instance) => placeInstances({ instances: [instance], meshes }));
  const box = { min: [...printer.min, 0], max: [...printer.max, 1] };
  for (const { bounds } of placed) {
    for (let k = 0; k < 3; k += 1) { box.min[k] = Math.min(box.min[k], bounds[k]); box.max[k] = Math.max(box.max[k], bounds[k + 3]); }
  }
  return within(most, (px) => {
    const { sheet, camera } = sheetFor(box, from === 'angle' ? ANGLE : ABOVE, px, 28);
    drawBed(sheet, camera, printer);
    placed.forEach(({ corners }, n) => drawTriangles(sheet, camera, corners, { colour: instances[n].problem ? PROBLEM : instances[n].colour }));
    const picture = pixelsOf(sheet);
    writeScale(picture, camera, printer);
    placed.forEach(({ bounds: b }, n) => writeNumber(picture, instances[n].number, placeOf(camera, [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, b[5]]), { box: instances[n].problem ? 0x8f1d16 : 0x202830 }));
    return picture;
  });
}

// drawFaces({positions, min, max, faces, most}): the part as modelled, seen from the front, right and
// above and, beside it, from the back, left and below, each face in a colour of its own with its number
// in the view it is turned to. `faces` [{number, normal, outline}].
export function drawFaces({ positions, min, max, faces, most }) {
  const size = Math.hypot(...[0, 1, 2].map((k) => max[k] - min[k]));
  const views = [ANGLE, ANGLE.map((v) => -v)];
  const turned = (face, view) => face.normal.reduce((sum, v, k) => sum + v * view[k], 0);
  const draw = (view, px) => {
    const { sheet, camera } = sheetFor({ min, max }, view, px, 16);
    drawTriangles(sheet, camera, positions, { colour: PART });
    const shown = faces.map((face, n) => ({ ...face, colour: FACES[n % FACES.length] })).filter((face) => face.outline.length >= 3 && (turned(face, view) > 0 || (view === views[0] && turned(face, view) === 0)));
    for (const { outline, normal, colour } of shown) {
      // just off the part, whose own surface lies in the same plane
      const lifted = outline.map((p) => p.map((v, k) => v + normal[k] * size * 0.002));
      for (let k = 2; k < lifted.length; k += 1) drawTriangles(sheet, camera, [...lifted[0], ...lifted[k - 1], ...lifted[k]], { colour, flat: true, cover: 0.6 });
    }
    const picture = pixelsOf(sheet);
    for (const { outline, number } of shown) writeNumber(picture, number, placeOf(camera, [0, 1, 2].map((k) => outline.reduce((sum, p) => sum + p[k], 0) / outline.length)));
    return picture;
  };
  return within(most, (px) => {
    const [left, right] = views.map((view) => draw(view, Math.floor(px / 2)));
    const width = left.width + right.width, height = Math.max(left.height, right.height);
    const pixels = new Uint8ClampedArray(width * height * 4);
    for (const [picture, from] of [[left, 0], [right, left.width]]) {
      for (let y = 0; y < picture.height; y += 1) pixels.set(picture.pixels.subarray(y * picture.width * 4, (y + 1) * picture.width * 4), (y * width + from) * 4);
    }
    return { width, height, pixels };
  });
}

// drawLayer({slicedFile, layer, printer, most}): what the printer lays down in layer `layer`, counted
// from 1, seen from above: walls blue, infill orange, top and bottom surfaces green, supports, brim and
// raft grey, as the layer preview has them.
export async function drawLayer({ slicedFile, layer, printer, most }) {
  const read = parseGcode(await readZipEntry(slicedFile, GCODE));
  if (layer > read.layers) throw new ToolRefusal(badInput('layer', `must be at most ${read.layers}, the last layer`));
  const from = read.layerStart[layer - 1], to = read.layerStart[layer];
  const lines = GROUP_COLOURS.map(() => []);
  const box = { min: [Infinity, Infinity, 0], max: [-Infinity, -Infinity, 1] };
  for (let s = from; s < to; s += 1) {
    const x0 = read.x0[s], y0 = read.y0[s], x1 = read.x1[s], y1 = read.y1[s], half = read.width[s] / 2;
    const long = Math.hypot(x1 - x0, y1 - y0) || 1;
    const ux = (x1 - x0) / long, uy = (y1 - y0) / long;
    // a line's ends reach a little past its points, so that a bend is closed; each group lies over the
    // one after it, so that where two meet one of them is seen
    const e = half * 0.5, z = 0.9 - 0.1 * read.group[s];
    lines[read.group[s]].push(...quad(
      [x0 - ux * e + uy * half, y0 - uy * e - ux * half, z], [x1 + ux * e + uy * half, y1 + uy * e - ux * half, z],
      [x1 + ux * e - uy * half, y1 + uy * e + ux * half, z], [x0 - ux * e - uy * half, y0 - uy * e + ux * half, z],
    ));
    box.min = [Math.min(box.min[0], x0 - half, x1 - half), Math.min(box.min[1], y0 - half, y1 - half), 0];
    box.max = [Math.max(box.max[0], x0 + half, x1 + half), Math.max(box.max[1], y0 + half, y1 + half), 1];
  }
  if (from === to) { box.min = [...printer.min, 0]; box.max = [...printer.max, 1]; }
  const grid = gridFor(Math.max(box.max[0] - box.min[0], box.max[1] - box.min[1]));
  return within(most, (px) => {
    const { sheet, camera } = sheetFor(box, ABOVE, px, 28);
    drawBed(sheet, camera, printer, grid);
    lines.forEach((positions, group) => drawTriangles(sheet, camera, positions, { colour: GROUP_COLOURS[group], flat: true }));
    const picture = pixelsOf(sheet);
    writeScale(picture, camera, { min: [Math.max(printer.min[0], box.min[0]), Math.max(printer.min[1], box.min[1])], max: [Math.min(printer.max[0], box.max[0]), Math.min(printer.max[1], box.max[1])] }, grid);
    return picture;
  });
}
