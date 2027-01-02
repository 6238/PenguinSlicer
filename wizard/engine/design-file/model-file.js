// The shapes of a 3MF: its objects, how they are made of each other, and what its build places.
//
//   readModel(files)   files resolves a model file's name inside the archive to its text, or null.
//                      Resolves to {scale, items}: `scale` millimetres to the file's unit;
//                      items [{object, transform, printable}] in the file's order; an object
//                      {key, id, order, name, colour, vertices, triangles, pieces, painted}, `order`
//                      its place among the objects the build names, from 1, `pieces` what it is made of
//                      [{object, transform, id}], `painted` the kinds of paint on its triangles
//   trianglesOf(object, leaveOut)
//                      how many triangles the object has with its pieces but those leaveOut(piece) names
//   eachTriangle(object, leaveOut, take)
//                      calls take(a, b, c) with the corners of each, in the object's own coordinates
//   paintOf(object)    the kinds of paint on its triangles and its pieces'
// A file that names what it does not hold, an object that holds itself and one nested past NESTED_MAX
// are refused as a whole with ModelFault.
import { AS_IS, after, moved, readTransform } from './transforms.js';
import { readXml } from './xml-reader.js';

export const ROOT_MODEL = '3D/3dmodel.model';
export const NESTED_MAX = 8;
export class ModelFault extends Error {}

const MILLIMETRES = { micron: 0.001, millimeter: 1, centimeter: 10, inch: 25.4, foot: 304.8, meter: 1000 };
const PAINT = { paint_color: 'paint_color', mmu_segmentation: 'paint_color', paint_supports: 'paint_supports', custom_supports: 'paint_supports', paint_seam: 'paint_seam', custom_seam: 'paint_seam' };
const COLOUR = /^#[0-9a-f]{6}(?:[0-9a-f]{2})?$/i;

const number = (text) => {
  const value = text === undefined || text.trim() === '' ? NaN : Number(text);
  if (!Number.isFinite(value) || Math.abs(value) > 1e6) throw new ModelFault('a coordinate that is no number');
  return value;
};
const pathOf = (text) => text.replace(/^\/+/, '');
const transformOf = (text) => {
  const read = readTransform(text);
  if (!read) throw new ModelFault('a transform of another form');
  return read;
};

function readFile(text, path) {
  const file = { unit: 'millimeter', objects: new Map(), items: [], colours: new Map() };
  let object = null;
  let base = null;
  readXml(text, {
    open(name, attribute) {
      if (name === 'vertex' && object) object.vertices.push(number(attribute('x')), number(attribute('y')), number(attribute('z')));
      else if (name === 'triangle' && object) {
        for (const corner of ['v1', 'v2', 'v3']) {
          const at = Number(attribute(corner));
          if (!Number.isInteger(at) || at < 0) throw new ModelFault('a triangle of no corner');
          object.triangles.push(at);
        }
        for (const [paint, kind] of Object.entries(PAINT)) if (attribute(paint)) object.painted.add(kind);
      } else if (name === 'model') file.unit = attribute('unit') ?? 'millimeter';
      else if (name === 'basematerials') { base = []; file.colours.set(attribute('id'), base); }
      else if (name === 'base' && base) base.push(attribute('displaycolor') ?? '');
      else if (name === 'object') {
        object = {
          key: `${path}#${attribute('id')}`, id: attribute('id'), order: null, name: attribute('name') ?? '', vertices: [], triangles: [], pieces: [], painted: new Set(),
          pid: attribute('pid'), pindex: Number(attribute('pindex') ?? 0), colour: null,
        };
        if (object.id === undefined || file.objects.has(object.id)) throw new ModelFault('an object with no number of its own');
        file.objects.set(object.id, object);
      } else if (name === 'component' && object) {
        object.pieces.push({ id: attribute('objectid'), path: attribute('path'), transform: transformOf(attribute('transform')) });
      } else if (name === 'item') {
        file.items.push({ id: attribute('objectid'), path: attribute('path'), transform: transformOf(attribute('transform')), printable: !['0', 'false'].includes(attribute('printable')) });
      }
    },
    close(name) {
      if (name === 'basematerials') base = null;
      if (name !== 'object' || !object) return;
      const corners = object.vertices.length / 3;
      if (object.triangles.some((at) => at >= corners)) throw new ModelFault('a triangle of no corner');
      object = null;
    },
  });
  for (const held of file.objects.values()) {
    const colour = file.colours.get(held.pid)?.[held.pindex];
    if (colour !== undefined && COLOUR.test(colour)) held.colour = colour;
  }
  return file;
}

export async function readModel(textOf) {
  const files = new Map();
  const fileOf = async (path) => {
    if (!files.has(path)) {
      const text = await textOf(path);
      if (text === null) throw new ModelFault('a model file that is not there');
      files.set(path, readFile(text, path));
    }
    return files.get(path);
  };
  const objectOf = async ({ id, path }, from) => {
    const held = (await fileOf(path === undefined ? from : pathOf(path))).objects.get(id);
    if (!held) throw new ModelFault('an object that is not there');
    return held;
  };
  const root = await fileOf(ROOT_MODEL);
  if (!Object.hasOwn(MILLIMETRES, root.unit)) throw new ModelFault('a unit that is not known');

  // every object the build reaches, its pieces found, and how deep it goes
  const depths = new Map();
  async function join(object, above) {
    if (above.includes(object)) throw new ModelFault('an object that holds itself');
    if (above.length > NESTED_MAX) throw new ModelFault('objects too deep in each other');
    if (depths.has(object)) {
      if (above.length + depths.get(object) > NESTED_MAX) throw new ModelFault('objects too deep in each other');
      return depths.get(object);
    }
    const from = object.key.slice(0, object.key.lastIndexOf('#'));
    let depth = 0;
    for (const piece of object.pieces) {
      piece.object = await objectOf(piece, from);
      depth = Math.max(depth, 1 + await join(piece.object, [...above, object]));
    }
    depths.set(object, depth);
    return depth;
  }
  const items = [];
  let order = 0;
  for (const item of root.items) {
    const object = await objectOf(item, ROOT_MODEL);
    await join(object, []);
    if (object.order === null) object.order = order += 1;
    items.push({ object, transform: item.transform, printable: item.printable });
  }
  return { scale: MILLIMETRES[root.unit], items };
}

export function paintOf(object, seen = new Set()) {
  seen.add(object);
  for (const piece of object.pieces) if (!seen.has(piece.object)) paintOf(piece.object, seen);
  return new Set([...seen].flatMap((o) => [...o.painted]));
}

const none = () => false;
export function trianglesOf(object, leaveOut = none, counted = new Map()) {
  if (!counted.has(object)) {
    counted.set(object, object.triangles.length / 3
      + object.pieces.filter((p) => !leaveOut(p)).reduce((sum, p) => sum + trianglesOf(p.object, none, counted), 0));
  }
  return counted.get(object);
}

export function eachTriangle(object, leaveOut, take, transform = AS_IS, counted = new Map()) {
  const { vertices, triangles } = object;
  const corner = (at) => moved(transform, [vertices[at * 3], vertices[at * 3 + 1], vertices[at * 3 + 2]]);
  for (let n = 0; n < triangles.length; n += 3) take(corner(triangles[n]), corner(triangles[n + 1]), corner(triangles[n + 2]));
  // the pieces left out are the object's own, which the settings name; a piece's pieces all belong to it
  // and one with no triangle is not looked into, however many times it is there
  for (const piece of object.pieces) if (!leaveOut(piece) && trianglesOf(piece.object, none, counted) > 0) eachTriangle(piece.object, none, take, after(transform, piece.transform), counted);
}
