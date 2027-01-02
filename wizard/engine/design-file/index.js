// A design file Claude sent, read into parts for the plate: a 3MF, or one part as a binary STL. The
// file comes from outside. Nothing in it runs, its archive and each part are held to the page's
// limits, its shapes are written out anew, and only settings the table of settings has are taken.
//
//   readDesignFile({bytes, name, units, quantity}, {table, api, printer})
//       resolves to {parts, places, notAdded, asksFor, program}, or rejects with ToolRefusal. units and quantity
//       are an STL's alone. table is the table of settings in format 2, api the page's, printer the
//       plate's printer type and nozzle {printer, nozzle_flow} or null.
//         parts     [{name, quantity, stl_bytes, units}], as a part set holds them
//         places    [{part, down, angle, x, y}], an entry for each instance: `part` the index in parts,
//                   `down` the direction in the part's own coordinates that points down, `angle` whole
//                   degrees about the vertical after the shortest turn that puts `down` down, x and y
//                   the middle of its footprint from the middle of the file's layout, as the plate
//                   configuration counts it; null when the file gives no place
//         notAdded  [{name, why}], why a sentence
//         asksFor   null for an STL; for a 3MF {parts: [{part, colour, settings, not_said}], printer,
//                   nozzle_mm, filaments, settings, filament_settings, not_taken: [{part?, why, labels}]},
//                   `part` the index in parts again
//         program   what a 3MF says wrote it, or null
import { ArchiveFault, MAX_UNPACKED_BYTES, entriesOf, isZip, unpacked } from '../../src/archive.js';
import { MAX_INSTANCES, MAX_PARTS, MAX_PART_BYTES, MAX_PART_TRIANGLES } from '../../src/geometry/constants.js';
import { GeometryError } from '../../src/geometry/errors.js';
import { readBinaryStl } from '../../src/geometry/stl.js';
import { cleanTyped } from '../../src/panel/typed-names.js';
import { DESIGN_CUTS_AWAY, DESIGN_NO_SHAPE, DESIGN_NOT_TO_PRINT } from '../../src/sentences/design-sentences.js';
import { designEmpty, designTooLarge, designUnreadable, unitsNeeded } from '../../src/sentences/tool-sentences.js';
import { partOverSize, tooManyInstances, tooManyParts } from '../../src/sentences.js';
import { ToolRefusal } from '../refusal.js';
import { ModelFault, ROOT_MODEL, eachTriangle, paintOf, readModel, trianglesOf } from './model-file.js';
import { asksOfPart, cutsAway, isNoShape, readObjectSettings, slotsOf } from './object-settings.js';
import { lieOf, moved, turnAndShape } from './transforms.js';
import { readWholeSettings } from './whole-settings.js';
import { XmlFault } from './xml-reader.js';

const MODEL_SETTINGS = 'Metadata/model_settings.config';
const LAYER_RANGES = 'Metadata/layer_config_ranges.xml';
const WHOLE_SETTINGS = 'Metadata/project_settings.config';
const NAME_MAX = 200;
const NOTHING_SAID = { name: '', settings: new Map(), pieces: [] };
const NO_PLACE = null;
// Where a model file says what wrote it: before its shapes.
const HEAD_CHARS = 10_000;

const stlBytes = (triangles) => 84 + 50 * triangles;
const partName = (name, otherwise) => cleanTyped(name ?? '').trim().slice(0, NAME_MAX).trim() || otherwise;

export async function readDesignFile({ bytes, name, units, quantity }, { table, api, printer = null }) {
  const file = partName(name, 'The file');
  try {
    return isZip(bytes) ? await read3mf(bytes, { table, api, printer }, file) : readStl(bytes, { file, units, quantity });
  } catch (error) {
    if (error instanceof ArchiveFault && error.fault === 'too_large') throw new ToolRefusal(designTooLarge(file, 'the archive holds more than is unpacked'));
    if (error instanceof ArchiveFault || error instanceof XmlFault || error instanceof ModelFault || error instanceof GeometryError) {
      throw new ToolRefusal(designUnreadable(file, error.message));
    }
    if (error.report && !(error instanceof ToolRefusal)) throw new ToolRefusal(error.report);
    throw error;
  }
}

function readStl(bytes, { file, units, quantity = 1 }) {
  if (bytes.length > MAX_PART_BYTES) throw new ToolRefusal(designTooLarge(file, `${bytes.length} bytes`));
  // the file's own bytes are the part's, and they are read here only to refuse what is none
  const own = bytes.slice().buffer;
  readBinaryStl(own, units ?? 'mm');
  if (units === undefined) throw new ToolRefusal(unitsNeeded(file));
  return { parts: [{ name: partName(file.replace(/\.stl$/i, ''), 'part'), quantity, stl_bytes: own, units }], places: NO_PLACE, notAdded: [], asksFor: null, program: null };
}

// The archive's entries by name, each unpacked when asked for, all of them held to one limit together.
function archiveOf(bytes) {
  const entries = new Map(entriesOf(bytes).map((e) => [e.name.replace(/^\/+/, '').toLowerCase(), e]));
  let left = MAX_UNPACKED_BYTES;
  return async (name) => {
    const entry = entries.get(name.toLowerCase());
    if (!entry) return null;
    const whole = await unpacked(bytes, entry, left);
    left -= whole.length;
    return new TextDecoder().decode(whole);
  };
}

// A part's header. Two equal shapes that the file tells apart are numbered in it, so that they stay two parts.
const headerOf = (n) => new TextEncoder().encode(n > 1 ? `PenguinSlicer ${n}` : 'PenguinSlicer');

// An object's shape with a change of shape worked in, as a binary STL whose lowest corner is the
// origin: {bytes, corners, from}, `from` where that corner was and `corners` the numbers written.
function shapeOf(object, leaveOut, shape, scale, count) {
  const transform = { m: shape.map((row) => row.map((v) => v * scale)), t: [0, 0, 0] };
  const mirrored = shape[0][0] * (shape[1][1] * shape[2][2] - shape[1][2] * shape[2][1]) - shape[0][1] * (shape[1][0] * shape[2][2] - shape[1][2] * shape[2][0]) + shape[0][2] * (shape[1][0] * shape[2][1] - shape[1][1] * shape[2][0]) < 0;
  const read = new Float64Array(count * 9);
  const from = [Infinity, Infinity, Infinity];
  let at = 0;
  const take = (corner) => {
    for (let k = 0; k < 3; k += 1) {
      read[at] = corner[k];
      at += 1;
      if (corner[k] < from[k]) from[k] = corner[k];
    }
  };
  eachTriangle(object, leaveOut, (a, b, c) => { take(a); take(mirrored ? c : b); take(mirrored ? b : c); }, transform);
  const bytes = new ArrayBuffer(stlBytes(count));
  const view = new DataView(bytes);
  new Uint8Array(bytes, 0, 80).set(headerOf(1));
  view.setUint32(80, count, true);
  const corners = new Float32Array(read.length);
  for (let n = 0; n < corners.length; n += 1) {
    corners[n] = read[n] - from[n % 3];
    view.setFloat32(84 + 50 * Math.floor(n / 9) + 12 + 4 * (n % 9), corners[n], true);
  }
  return { bytes, corners, from };
}

const boxOf = (corners, m) => {
  const box = { min: [Infinity, Infinity, Infinity], max: [-Infinity, -Infinity, -Infinity] };
  for (let n = 0; n < corners.length; n += 3) {
    for (let k = 0; k < 3; k += 1) {
      const v = m[k][0] * corners[n] + m[k][1] * corners[n + 1] + m[k][2] * corners[n + 2];
      if (v < box.min[k]) box.min[k] = v;
      if (v > box.max[k]) box.max[k] = v;
    }
  }
  return box;
};
const middleOf = ({ min, max }) => [(min[0] + max[0]) / 2, (min[1] + max[1]) / 2];
const sameBytes = (a, b) => a.byteLength === b.byteLength && Buffer.compare(Buffer.from(a, 84), Buffer.from(b, 84)) === 0;

// The middle of the build plate the file was laid out for, when its settings give one.
function middleOfFile(text) {
  if (text === null) return null;
  let area;
  try { area = JSON.parse(text)?.printable_area; } catch { return null; }
  if (!Array.isArray(area) || area.length < 3) return null;
  const points = area.map((p) => String(p).split('x').map(Number));
  if (!points.every((p) => p.length === 2 && p.every(Number.isFinite))) return null;
  const [xs, ys] = [points.map((p) => p[0]), points.map((p) => p[1])];
  return [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...ys) + Math.max(...ys)) / 2];
}

async function read3mf(bytes, { table, api, printer }, file) {
  const textOf = archiveOf(bytes);
  let program = null;
  const model = await readModel(async (path) => {
    if (!/\.model$/i.test(path)) throw new ModelFault(`no model file named ${ROOT_MODEL}`);
    const text = await textOf(path);
    if (path === ROOT_MODEL) program = /<metadata name="Application"[^<>]{0,80}>([^<]{1,60})</.exec(text?.slice(0, HEAD_CHARS))?.[1] ?? null;
    return text;
  });
  const said = readObjectSettings(await textOf(MODEL_SETTINGS), await textOf(LAYER_RANGES));
  const wholeText = await textOf(WHOLE_SETTINGS);

  const ofObject = (object) => said.objects.get(object.id) ?? NOTHING_SAID;
  const placed = model.items.filter((i) => i.printable).map((i) => i.object);
  const slots = new Set([...new Set(placed)].flatMap((o) => slotsOf(ofObject(o), said.ranges.get(o.order))));

  const parts = [];
  const asked = [];
  const held = new Map();            // an object and its change of shape -> {index, from}: its index in parts and where its corner was, or null when it was not added
  const notAdded = new Map();
  const places = [];
  let instances = 0;
  const box = { min: [Infinity, Infinity], max: [-Infinity, -Infinity] };
  for (const { object, transform, printable } of model.items) {
    const about = ofObject(object);
    const name = partName(about.name || object.name, `Part ${object.order}`);
    const not = (why) => { if (!notAdded.has(`${name}\n${why}`)) notAdded.set(`${name}\n${why}`, { name, why }); return null; };
    if (!printable) { not(DESIGN_NOT_TO_PRINT); continue; }
    const form = turnAndShape(transform);
    const key = `${object.key} ${JSON.stringify(form?.shape)}`;
    if (!held.has(key)) held.set(key, addPart(object, about, name, form, not));
    if (held.get(key) === null) continue;
    const { index, from } = held.get(key);
    const part = parts[index];
    part.quantity += 1;
    instances += 1;
    if (instances > MAX_INSTANCES) continue;
    const at = moved({ m: form.turn, t: transform.t.map((v) => v * model.scale) }, from);
    const { down, lay, about: turned, angle } = lieOf(form.turn);
    // the middle of the footprint is that of the part as it lies before it is turned about the vertical
    const [mx, my] = middleOf(boxOf(part.shape.corners, lay));
    const [x, y] = moved({ m: turned, t: at }, [mx, my, 0]);
    places.push({ part: index, down, angle, x, y });
    const stands = boxOf(part.shape.corners, form.turn);
    for (const k of [0, 1]) {
      box.min[k] = Math.min(box.min[k], stands.min[k] + at[k]);
      box.max[k] = Math.max(box.max[k], stands.max[k] + at[k]);
    }
  }

  function addPart(object, about, name, form, not) {
    if (cutsAway(about)) return not(DESIGN_CUTS_AWAY);
    const leaveOut = (piece) => isNoShape(about, piece);
    const count = trianglesOf(object, leaveOut);
    if (count === 0 || !form) return not(DESIGN_NO_SHAPE);
    if (count > MAX_PART_TRIANGLES) return not(partOverSize(name, stlBytes(count), MAX_PART_BYTES).message);
    const shape = shapeOf(object, leaveOut, form.shape, model.scale, count);
    const asks = asksOfPart({
      said: about, ranges: said.ranges.get(object.order), height: heightOf(shape, form), painted: paintOf(object), slotsDiffer: slots.size > 1, table,
    });
    // the same shape again is the same part, unless the file asks for something else of it or calls it otherwise
    const alike = parts.filter((p) => sameBytes(p.shape.bytes, shape.bytes));
    const same = alike.find((p) => p.name === name && JSON.stringify(asked[parts.indexOf(p)].asks) === JSON.stringify(asks));
    if (same) return { index: parts.indexOf(same), from: shape.from };
    if (parts.length >= MAX_PARTS) return not(tooManyParts(name, MAX_PARTS).message);
    if (alike.length) new Uint8Array(shape.bytes, 0, 80).set(headerOf(alike.length + 1));
    parts.push({ name, quantity: 0, shape });
    asked.push({ colour: object.colour, asks });
    return { index: parts.length - 1, from: shape.from };
  }

  for (const part of parts) {
    if (part.quantity > MAX_INSTANCES) notAdded.set(part, { name: part.name, why: tooManyInstances(part.quantity, MAX_INSTANCES).message });
    part.quantity = Math.min(part.quantity, MAX_INSTANCES);
  }
  if (!parts.length && !notAdded.size) throw new ToolRefusal(designEmpty(file));
  const whole = wholeText === null ? null : await readWholeSettings({ text: wholeText, table, api, printer });
  const middle = middleOfFile(wholeText) ?? middleOf(box);
  // a build plate after the first lies beside it in the file's coordinates, where no place of ours is
  const onOthers = said.plates.slice(1).some((plate) => plate.instances > 0);
  return {
    parts: parts.map(({ name, quantity, shape }) => ({ name, quantity, stl_bytes: shape.bytes, units: 'mm' })),
    places: onOthers || instances > MAX_INSTANCES || !places.length ? NO_PLACE : places.map((p) => ({ ...p, x: p.x - middle[0], y: p.y - middle[1] })),
    notAdded: [...notAdded.values()],
    program,
    asksFor: {
      parts: asked.map(({ colour, asks }, part) => ({ part, colour, settings: asks.settings, not_said: asks.notSaid })),
      printer: whole?.printer ?? null,
      nozzle_mm: whole?.nozzle_mm ?? null,
      filaments: whole?.filaments ?? [],
      settings: whole?.settings ?? [],
      filament_settings: whole?.filament_settings ?? [],
      not_taken: [...asked.flatMap(({ asks }, part) => asks.notTaken.map((n) => ({ part, ...n }))), ...(whole?.notTaken ?? [])],
    },
  };
}

const heightOf = (shape, form) => { const { min, max } = boxOf(shape.corners, form.turn); return max[2] - min[2]; };
