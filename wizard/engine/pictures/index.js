// The pictures a tool may give Claude (`call.pictures`), each {data: Uint8Array, mimeType} of at most
// MOST_BYTES, which the pictures of one answer share: `share` is how many they are, 1 when left out.
//
//   plate({printer, instances, from, problems, share})
//       the plate from above, x to the right and y to the back, a line every 50 mm with its figure, or
//       with `from` 'angle' from the front, the right and above. `printer` and `instances` are the
//       layout model's own (wizard.layout.model()), and each instance has its number on it. `problems`
//       is what is drawn red: the layout model's problems, or a list of instance ids
//   faces({part, faces, share})
//       the part, `part` its key ("<sha256>.<units>"), as it was modelled and from two sides, each face
//       with its number. `faces` is the list that wizard.layout.patches(id) or wizard.geometry.faces(key)
//       gives; a face's number is its place in it, from 1, or its own `number` when it has one
//   layer({slicedFile, layer, share})
//       one layer from above, counted from 1. `slicedFile` is the sliced file's bytes. A layer past the
//       last is refused, claude.bad_input naming the last
import { partColour } from '../../src/part-picture.js';
import { printerOf } from '../../src/layout.js';

export const MOST_BYTES = 70_000;
const DRAWING = new URL('./drawing.js', import.meta.url);

const viewOf = (bytes) => (bytes instanceof ArrayBuffer ? new Uint8Array(bytes) : bytes);

// createPictures({wizard, inThread}): `wizard` the call's objects (engine/opening.js).
export function createPictures({ wizard, inThread }) {
  const most = (share) => Math.floor(MOST_BYTES / share);
  const png = async (name, args) => ({ data: await inThread(DRAWING, name, args), mimeType: 'image/png' });
  const meshOf = (key) => {
    const mesh = wizard.geometry.mesh(key);
    if (!mesh) throw new Error(`no part was read under the key ${key}`);
    return mesh;
  };
  return {
    plate({ printer, instances, from = 'above', problems = [], share = 1 }) {
      const marked = new Set([...problems].flatMap((p) => (typeof p === 'object' ? p.instances : [p])));
      const order = wizard.parts.rows().map((row) => row.key);
      return png('drawPlate', {
        printer: { min: printer.min, max: printer.max, height: printer.height, keep_clear: printer.keep_clear ?? null },
        instances: instances.map((i) => ({
          number: wizard.numbers.of(i.id), ref: i.part, rotation: i.lay, angle: i.angle, x: i.x, y: i.y,
          colour: partColour(Math.max(0, order.indexOf(i.part))), problem: marked.has(i.id),
        })),
        meshes: Object.fromEntries([...new Set(instances.map((i) => i.part))].map((key) => [key, meshOf(key).positions])),
        from, most: most(share),
      });
    },
    faces({ part, faces, share = 1 }) {
      const { positions, min, max } = meshOf(part);
      return png('drawFaces', { positions, min, max, faces: faces.map(({ number, normal, outline }, n) => ({ number: number ?? n + 1, normal, outline })), most: most(share) });
    },
    layer({ slicedFile, layer, share = 1 }) {
      const { min, max } = printerOf(wizard.store.get());
      return png('drawLayer', { slicedFile: viewOf(slicedFile), layer, printer: { min, max }, most: most(share) });
    },
  };
}
