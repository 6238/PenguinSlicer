// The plate tools of the plate engine: a plate begun and seen, the parts of a design file added, parts
// changed, their faces seen, and the instances placed. Each does what the page's Parts step or Layout
// step does, through the page's own modules of the call (`call.wizard`).
import { createHash } from 'node:crypto';

import { MAX_PART_BYTES } from '../../src/geometry/constants.js';
import { offeredBuildPlates } from '../../src/build-plate.js';
import { OUTSIDE_NAMES, outsideLabel } from '../../src/config/slicer-import/outside-names.js';
import { changeName } from '../../src/panel/advanced-rules.js';
import { contextOf } from '../../src/plate-target.js';
import { choiceEntries } from '../../src/printer-rows.js';
import { DESIGN_NOT_TAKEN } from '../../src/sentences/design-sentences.js';
import { IMPORT_NOT_TAKEN } from '../../src/sentences/import-sentences.js';
import { ADDED_ALREADY, DESIGN_ASKS, NOT_ADDED, noSuchFace, noSuchInstance } from '../../src/sentences/plate-tool-sentences.js';
import { BUILD_PLATE_NAMES } from '../../src/sentences/profile-words-sentences.js';
import { badInput } from '../../src/sentences/tool-sentences.js';
import { readInThread } from '../design-file/in-thread.js';
import { inputOf, named, orNull, outputOf, refuse } from '../profile-facts.js';
import { findNamed } from '../words.js';
import { PLATE_VIEW, faceDown, facesOf, partIdOf, partKeyOf, plateAnswer, roundedNormal, up, wholeAngle, withinSize } from './plate-view.js';

const DOWN = [0, 0, -1];
const SEEN_FACES_MAX = 4;
const shaOf = (bytes) => createHash('sha256').update(new Uint8Array(bytes)).digest('hex');
const keyOf = (bytes, units) => `${shaOf(bytes)}.${units}`;
const rowOf = ({ parts }, key) => parts.rows().find((r) => r.key === key) ?? null;
const filesOn = () => process.env.PENGUIN_CLAUDE_FILES === 'on';

// The part `given` names, by its id or its name.
export function partNamed(wizard, given) {
  return partKeyOf(wizard, given) ?? named('part', given, findNamed(given, wizard.parts.rows().map((r) => ({ id: partIdOf(wizard, r.key), name: r.name, key: r.key })))).key;
}

// ---- a plate begun and seen
async function makePlate(call) {
  const answer = await plateAnswer(call, {}, { picture: null });
  const state = call.wizard.store.get();
  const ctx = contextOf(state);
  const offered = offeredBuildPlates({ catalogPrinters: ctx.catalogPrinters, type: state.plate.sliceFor, alias: state.configuration.filaments.find((f) => f.id === state.plate.filamentId)?.catalog_filament, entries: state.catalogEntries, overrides: {} });
  const choices = {
    printers: choiceEntries(ctx).map((e) => (e.printer
      ? { id: e.printer.id, name: e.printer.name, type: e.printer.model ?? null, configuration: e.configuration }
      : { id: null, name: null, type: e.model, configuration: e.configuration })),
    filaments: state.configuration.filaments.map((f) => ({ id: f.id, name: f.name, profiles: f.profiles.map((p) => ({ id: p.id, name: p.name })) })),
    build_plates: (offered ?? []).map((word) => ({ word, name: BUILD_PLATE_NAMES[word] })),
  };
  return { structured: withinSize({ ...answer.structured, choices }) };
}

// (the list of plates is the front server's, which keeps them: it answers a call that names none)
const seePlate = async (call) => (call.wizard.storage
  ? plateAnswer(call, {}, { picture: call.input.picture ?? 'above' })
  : { structured: { plates: [], lines: [] } });

// ---- a design file added
// What a file asks for, with the plate's value beside each, as add_parts and choose_settings say it.
const notTakenText = ({ why, labels }) => {
  const words = DESIGN_NOT_TAKEN[why] ?? IMPORT_NOT_TAKEN[why];
  return why === 'material' ? words(labels[0], labels[1] ?? '') : words(labels.join(', '));
};
export function asksForView(wizard, asks) {
  if (!asks) return null;
  const { settings } = wizard;
  const withPlate = (s) => ({ ...s, plate_value: settings.value(s.name) ?? null });
  const part = (key) => partIdOf(wizard, key);
  return {
    ...asks,
    parts: asks.parts.map((p) => ({ part: part(p.part), colour: p.colour, settings: p.settings.map(withPlate), not_said: p.not_said.map(withPlate) })),
    not_taken: asks.not_taken.map((n) => ({ ...(n.part === undefined ? {} : { part: part(n.part) }), why: notTakenText(n), labels: n.labels })),
  };
}
const asksAnything = (asks) => Boolean(asks) && (asks.parts.some((p) => p.settings.length) || asks.settings.length > 0 || asks.filament_settings.length > 0);

const NAMES_TOLD = 100;
// The line of a design file read, with no name of a part or a file in it and no value: what it held, the
// program that says it wrote it, and the settings it asked for that were not taken, as far as
// PenguinSlicer knows their names, with how many others there were.
function readLine(read, placed, table) {
  const entries = [...table.settings, ...table.filament_settings];
  const names = new Map([...OUTSIDE_NAMES.map((name) => [outsideLabel(name), name]), ...entries.map((e) => [changeName(e, table), e.name])]);
  const labels = [...new Set((read.asksFor?.not_taken ?? []).flatMap((n) => n.labels))];
  const known = labels.filter((label) => names.has(label)).map((label) => names.get(label));
  return {
    event: 'claude_design_read', kind: read.asksFor ? '3mf' : 'stl', parts: read.parts.length, not_added: read.notAdded.length,
    placed, program: read.program, settings_not_taken: known.slice(0, NAMES_TOLD), settings_not_known: labels.length - known.length,
  };
}

// The instances put where the file has them. Their faces are laid first, all of a part together where
// the file lays them alike, and then each is turned and placed.
async function placeAs(call, places, keys) {
  const { layout, settled } = call.wizard;
  const waiting = new Map(keys.map((key) => [key, layout.model().instances.filter((i) => i.part === key)]));
  const put = places.map((place) => ({ place, instance: waiting.get(keys[place.part])?.shift() })).filter((p) => p.instance);
  for (const key of new Set(put.map((p) => p.instance.part))) {
    const own = put.filter((p) => p.instance.part === key);
    const alike = own.every((p) => p.place.down.every((v, n) => Math.abs(v - own[0].place.down[n]) < 1e-9));
    for (const { place, instance } of alike ? own.slice(0, 1) : own) {
      await layout.layOnNormal(instance.id, DOWN, { only: !alike });
      await layout.layOnNormal(instance.id, place.down, { only: !alike });
    }
  }
  const { min, max } = layout.model().printer;
  const now = new Map(layout.model().instances.map((i) => [i.id, i]));
  layout.place(put.map(({ place, instance: { id } }) => ({
    id, x: (min[0] + max[0]) / 2 + place.x, y: (min[1] + max[1]) / 2 + place.y,
    angle: wholeAngle(place.angle - (layout.plateAngle(id) - now.get(id).angle)),
  })));
  await layout.endDrag();
  await settled();
}

async function addParts(call) {
  const { input, wizard } = call;
  const { parts, files, layout, storage } = wizard;
  const [file] = call.files;
  if (!file) refuse(badInput('upload', 'is needed'));
  const name = input.name ?? file.name;
  const before = files.find((f) => f.sha256 === file.sha256);
  if (before) {
    return plateAnswer(call, { added: [], not_added: [], asks_for: asksForView(wizard, before.asks_for) }, { lines: [{ kind: 'note', text: ADDED_ALREADY(name) }] });
  }
  const read = await readInThread(call, { bytes: file.bytes, name, units: input.units, quantity: input.quantity });
  const of3mf = read.asksFor !== null;
  if (of3mf && input.units !== undefined) refuse(badInput('units', 'is only for an STL, since a 3MF says its own'));
  for (const one of ['name', 'quantity']) {
    if (of3mf && input[one] !== undefined && read.parts.length !== 1) refuse(badInput(one, 'is only for a file with one part'));
  }
  const given = read.parts.map((p) => ({ ...p, ...(of3mf && input.name !== undefined ? { name: input.name } : {}), ...(of3mf && input.quantity !== undefined ? { quantity: input.quantity } : {}) }));
  const keys = given.map((p) => keyOf(p.stl_bytes, p.units));
  const wasEmpty = parts.rows().length === 0;
  await parts.addPartSet({ format: 1, source: 'file', parts: given });
  await wizard.settled();

  const refusals = new Map(wizard.notices.filter((n) => n.kind === 'error').map((n) => [n.key, n]));
  const added = [];
  const notAdded = read.notAdded.map(({ name: part, why }) => ({ name: part, why }));
  keys.forEach((key, n) => {
    const row = rowOf(wizard, key);
    const { name: part, quantity } = given[n];
    if (row) {
      added.push({
        part: partIdOf(wizard, key), name: row.name, quantity, triangles: row.record?.measurements.triangles ?? null, cautions: row.warnings.map((w) => w.message),
        size_mm: row.record ? { x: up(row.record.measurements.size_mm[0]), y: up(row.record.measurements.size_mm[1]), z: up(row.record.measurements.size_mm[2]) } : null,
      });
      return;
    }
    const said = refusals.get(`part:${key}`) ?? [...refusals.values()].find((r) => r.what.startsWith(part)) ?? [...refusals.values()][0];
    notAdded.push({ name: part, why: said ? [said.what, said.todo].filter(Boolean).join(' ') : '' });
  });
  const there = keys.filter((key) => rowOf(wizard, key));
  const placed = Boolean(wasEmpty && read.places && there.length && layout.model().printer);
  if (placed) await placeAs(call, read.places, keys);
  call.log(readLine(read, placed, wizard.store.get().settingsTable));

  const asks = read.asksFor && {
    ...read.asksFor,
    parts: read.asksFor.parts.filter((p) => there.includes(keys[p.part])).map((p) => ({ ...p, part: keys[p.part] })),
    not_taken: read.asksFor.not_taken.filter((n) => n.part === undefined || there.includes(keys[n.part])).map((n) => (n.part === undefined ? n : { ...n, part: keys[n.part] })),
  };
  if (there.length) files.push({ sha256: file.sha256, parts: [...new Set(there)], asks_for: asks });
  const lines = read.notAdded.map((n) => ({ kind: 'caution', text: NOT_ADDED(n.name, n.why) }));
  if (asksAnything(asks)) lines.push({ kind: 'note', text: DESIGN_ASKS(name), fix: { tool: 'choose_settings', arguments: { plate: storage.plate().plate_id, as_designed: 'all' } } });
  return plateAnswer(call, { added, not_added: notAdded, asks_for: asksForView(wizard, asks) }, { lines });
}

// ---- parts changed
// A file is forgotten with the last part it brought, and what it asked for with the part it was about.
function forget(files, key) {
  for (let n = files.length - 1; n >= 0; n -= 1) {
    const file = files[n];
    file.parts = file.parts.filter((k) => k !== key);
    if (file.asks_for) {
      file.asks_for.parts = file.asks_for.parts.filter((p) => p.part !== key);
      file.asks_for.not_taken = file.asks_for.not_taken.filter((p) => p.part !== key);
    }
    if (!file.parts.length) files.splice(n, 1);
  }
}

// The same file read in other units is another part to the page: it is added so, and the one before goes.
async function otherUnits({ parts, storage, files, settled }, key, units) {
  const row = parts.rows().find((r) => r.key === key);
  const bytes = await storage.partBytes(row.sha256, row.units);
  await parts.addPartSet({ format: 1, source: 'file', parts: [{ name: row.name, quantity: row.quantity, units, stl_bytes: bytes }] });
  await settled();
  const now = `${row.sha256}.${units}`;
  if (!parts.rows().some((r) => r.key === now)) return key;
  await parts.remove(key);
  for (const file of files) {
    file.parts = [...new Set(file.parts.map((k) => (k === key ? now : k)))];
    for (const p of [...(file.asks_for?.parts ?? []), ...(file.asks_for?.not_taken ?? [])]) if (p.part === key) p.part = now;
  }
  return now;
}

async function changeParts(call) {
  const { input: { changes, remove_all: all }, wizard } = call;
  const { parts, files } = wizard;
  if (Boolean(changes) === (all === true)) refuse(badInput('changes or remove_all', 'is needed, and only one of them'));
  const wanted = all ? parts.rows().map((r) => ({ key: r.key, remove: true })) : changes.map((c) => ({ ...c, key: partNamed(wizard, c.part) }));
  if (new Set(wanted.map((w) => w.key)).size !== wanted.length) refuse(badInput('changes', 'names a part twice'));
  for (const { key, quantity, units, remove } of wanted) {
    if (remove) {
      await parts.remove(key);
      forget(files, key);
      continue;
    }
    const now = units !== undefined && units !== rowOf(wizard, key).units ? await otherUnits(wizard, key, units) : key;
    if (quantity !== undefined) parts.setQuantity(now, quantity);
  }
  return plateAnswer(call);
}

// ---- faces
async function seeFaces(call) {
  const { input, wizard } = call;
  await wizard.settled();
  const keys = [...new Set(input.parts.map((p) => partNamed(wizard, p)))];
  const seen = await Promise.all(keys.map(async (key) => {
    const instance = wizard.layout.model().instances.find((i) => i.part === key);
    return { key, instance, faces: instance ? await facesOf(call, instance) : [] };
  }));
  const pictures = [];
  for (const { key, faces } of seen) pictures.push(await call.pictures.faces({ part: key, faces: faces.map(({ face }) => face), share: keys.length }));
  return {
    structured: withinSize({
      plate: wizard.storage.plate().plate_id,
      parts: seen.map(({ key, instance, faces }) => {
        const down = instance ? faceDown(faces, instance.lay) : null;
        return {
          part: partIdOf(wizard, key), name: rowOf(wizard, key).name,
          faces: faces.map(({ number, face }) => ({
            face: number, area_mm2: Math.round(face.area), direction: roundedNormal(face.normal), height_mm: face.height === undefined ? null : up(face.height),
            stable: face.stable ?? null, is_down: number === down,
          })),
        };
      }),
      lines: [],
    }),
    pictures,
  };
}

// ---- instances placed
const NEEDS_ONES = new Set(['move', 'turn', 'lay_on_face']);

function onesOf({ wizard }, step, where) {
  const { layout, numbers } = wizard;
  const all = layout.model().instances;
  if (step.instances && step.part !== undefined) refuse(badInput(where, 'names instances or a part, not both'));
  if (step.part !== undefined) { const key = partNamed(wizard, step.part); return all.filter((i) => i.part === key); }
  if (!step.instances) return NEEDS_ONES.has(step.do) ? refuse(badInput(where, 'says neither which instances nor which part')) : all;
  return step.instances.map((number) => all.find((i) => i.id === numbers.id(number)) ?? refuse(noSuchInstance(number)));
}

// A lay of every instance of a part is carried by the page from one to the rest; one of some is theirs alone.
async function lay({ layout }, ones, normal) {
  for (const key of new Set(ones.map((i) => i.part))) {
    const own = ones.filter((i) => i.part === key);
    const whole = own.length === layout.model().instances.filter((i) => i.part === key).length;
    for (const { id } of whole ? own.slice(0, 1) : own) await layout.layOnNormal(id, normal, { only: !whole });
  }
}

const STEPS = {
  async move({ layout }, ones, step, where) {
    if (step.x === undefined && step.y === undefined) refuse(badInput(where, 'needs x or y'));
    if (ones.length > 1 && !step.relative) refuse(badInput(where, 'moves several instances, which needs relative'));
    layout.place(ones.map(({ id, x, y }) => ({ id, x: step.relative ? x + (step.x ?? 0) : step.x ?? x, y: step.relative ? y + (step.y ?? 0) : step.y ?? y })));
    await layout.endDrag();
  },
  async turn({ layout }, ones, step, where) {
    if (step.angle === undefined) refuse(badInput(where, 'needs angle'));
    layout.place(ones.map(({ id, x, y, angle }) => ({ id, x, y, angle: wholeAngle(angle + (step.relative ? step.angle : step.angle - layout.plateAngle(id))) })));
    await layout.endDrag();
  },
  async lay_on_face(wizard, ones, step, where, call) {
    if (step.face === undefined) refuse(badInput(where, 'needs face'));
    if (new Set(ones.map((i) => i.part)).size !== 1) refuse(badInput(where, 'is for the instances of one part'));
    const faces = await facesOf(call, ones[0]);
    const face = faces.find((f) => f.number === step.face) ?? refuse(noSuchFace(rowOf(wizard, ones[0].part).name, step.face, faces.length));
    await lay(wizard, ones, face.face.normal);
  },
  lay_best: ({ layout }, ones, step) => layout.autoOrient(step.instances || step.part !== undefined ? ones.map((i) => i.id) : [], { only: Boolean(step.instances) }),
  as_modelled: (wizard, ones) => lay(wizard, ones, DOWN),
  turn_to_fit: ({ layout }, ones) => layout.turnToFit(ones.map((i) => i.id)),
  arrange: ({ layout }) => layout.arrange(),
};

async function arrangePlate(call) {
  const { input: { steps }, wizard } = call;
  await wizard.settled();
  for (const [n, step] of steps.entries()) {
    const where = `steps ${n + 1}`;
    const ones = onesOf(call, step, where);
    if (ones.length) await STEPS[step.do](wizard, ones, step, where, call);
    await wizard.layout.idle();
  }
  return plateAnswer(call);
}

// ---- the tools
const text = (description) => ({ type: 'string', ...(description ? { description } : {}) });
export const PLATE = text('The id of a plate, from make_plate or see_plate. A plate is kept until 7 days after it was last used.');
const PART = text('The id of a part on the plate, or its name. The id lives as long as the part is on the plate.');
const VIEW = ['plate', 'parts', 'instances', 'problems', 'next', 'lines'];
const ADDED = {
  type: 'array', items: {
    type: 'object', properties: {
      part: text(), name: text(), quantity: { type: 'integer' }, triangles: orNull('integer'), cautions: { type: 'array', items: text() },
      size_mm: { type: ['object', 'null'], properties: { x: { type: 'number' }, y: { type: 'number' }, z: { type: 'number' } } },
    },
  },
};
const ASKED = { type: 'array', items: { type: 'object', properties: { name: text(), label: text(), value: text(), plate_value: orNull('string') } } };
export const ASKS_FOR = {
  type: ['object', 'null'], description: 'What a 3MF asks for. None of it is in use until choose_settings is given as_designed. null for an STL.',
  properties: {
    parts: { type: 'array', items: { type: 'object', properties: { part: text(), colour: orNull('string'), settings: ASKED, not_said: ASKED } } },
    printer: orNull('string'), nozzle_mm: orNull('number'), filaments: { type: 'array', items: { type: 'object' } }, settings: ASKED, filament_settings: ASKED,
    not_taken: { type: 'array', items: { type: 'object', properties: { part: text(), why: text(), labels: { type: 'array', items: text() } } } },
  },
};
const FILE = {
  type: 'object', description: 'The design file itself, a 3MF or a binary STL of at most 7,864,320 bytes.',
  properties: {
    id: text(), name: text(), mimeType: text(), size: { type: 'integer' },
    digest: { type: 'object', properties: { algorithm: text(), value: text() }, required: ['algorithm', 'value'] },
  },
  required: ['id', 'mimeType', 'size', 'digest'], 'x-mcp-file': { accept: ['model/3mf', 'model/stl'], maxSize: MAX_PART_BYTES },
};

export const tools = [
  {
    name: 'make_plate', title: 'Begin a new plate', readOnly: false, destructive: false, idempotent: false, needsPlate: 'new',
    description: 'Begins an empty plate, the set of parts that are printed together, and gives its id, which the other plate tools take. It is laid out for the printer used last, with the first filament and profile of its configuration; choose_settings changes those. Gives the plate and the printers, filaments with their profiles, and build plates there are to choose from. A plate is kept until 7 days after it was last used, and each user keeps the 20 used last. It is not shown in PenguinSlicer itself.',
    inputSchema: inputOf({}), run: makePlate,
    outputSchema: outputOf({
      ...PLATE_VIEW,
      choices: {
        type: 'object', properties: {
          printers: { type: 'array', items: { type: 'object', properties: { id: orNull('string', 'null for a printer type only, whose parts can be sliced and downloaded and not sent.'), name: orNull('string'), type: orNull('string'), configuration: orNull('string') } } },
          filaments: { type: 'array', items: { type: 'object', properties: { id: text(), name: text(), profiles: { type: 'array', items: { type: 'object', properties: { id: text(), name: text() } } } } } },
          build_plates: { type: 'array', items: { type: 'object', properties: { word: text(), name: text() } } },
        },
      },
    }, ['plate', 'choices', 'lines']),
  },
  {
    name: 'see_plate', title: 'See a plate', readOnly: true, destructive: false, idempotent: true, needsPlate: true,
    description: 'Shows a plate as it is: the printer, filament, profile and changed settings, each part, where each instance lies, what does not fit and by how much, and whether it can be sliced and printed. With it comes a picture, from above or at an angle, in which each instance has its number. Without plate it lists the plates of this person, the last used first.',
    inputSchema: inputOf({ plate: PLATE, picture: { type: 'string', enum: ['above', 'angle', 'none'], default: 'above', description: 'Where the picture looks from.' } }),
    outputSchema: outputOf({ ...PLATE_VIEW, plates: { type: 'array', description: 'Only without plate.', items: { type: 'object', properties: { plate: text(), last_used: text(), parts: { type: 'array', items: text() } } } } }),
    run: seePlate,
  },
  {
    name: 'make_upload_address', title: 'Make an address to send a file to', readOnly: false, destructive: false, idempotent: false, needsPlate: false,
    description: 'Gives an address that takes one file, and the id of the upload, which add_parts and import_slicer_files take. Send the file\'s bytes as the body of one PUT request, as curl -T does, within 30 minutes. At most 7,864,320 bytes. The upload is kept for an hour. if_refused says what to do when the address cannot be reached from where the file is.',
    inputSchema: inputOf({ file_name: text('The name of the file, with its ending, such as bracket.3mf.') }, ['file_name']),
    outputSchema: outputOf({ upload: text(), address: text(), method: text(), good_until: text(), max_bytes: { type: 'integer' }, if_refused: text() }),
    // (the front server makes the address and answers this itself: the call never comes here)
    run: async () => ({ structured: { lines: [] } }),
  },
  {
    name: 'add_parts', title: 'Add the parts of a design file', readOnly: false, destructive: true, idempotent: true, needsPlate: true,
    description: `Adds the parts of a design file to a plate: every part of a 3MF, with its name, quantity and place, or the one part of a binary STL. An STL does not say its units, so units is needed for it. ${filesOn() ? 'The file is given as file, at most 7,864,320 bytes, or sent first to an address of make_upload_address, whose id is given as upload.' : 'The file is sent first to an address of make_upload_address, whose id is given as upload.'} The places in the file are used when the plate was empty; otherwise free places are found. What the file asks for, such as infill, is given in asks_for and is not in use until choose_settings is given as_designed. The same file added twice adds nothing the second time. A plate takes 25 different parts and 150 instances.`,
    inputSchema: inputOf({
      plate: PLATE, upload: text('The id of an upload, from make_upload_address.'), ...(filesOn() ? { file: FILE } : {}),
      units: { type: 'string', enum: ['mm', 'in'], description: 'The units of an STL. A 3MF says its own.' },
      name: text('The name of the part, for a file with one part. Without it, the name in the file or of the file.'),
      quantity: { type: 'integer', minimum: 1, maximum: 150, description: 'How many to print, for a file with one part.' },
    }, filesOn() ? ['plate'] : ['plate', 'upload']),
    outputSchema: outputOf({ added: ADDED, not_added: { type: 'array', items: { type: 'object', properties: { name: text(), why: text() } } }, asks_for: ASKS_FOR, ...PLATE_VIEW }, ['added', 'not_added', ...VIEW]),
    run: addParts,
  },
  {
    name: 'change_parts', title: 'Change the parts of a plate', readOnly: false, destructive: false, idempotent: true, needsPlate: true,
    description: 'Changes how many of a part are printed or the units its file is read in, or removes parts from a plate. New instances are put on free places; the others stay where they are. Reading a part in other units changes its size 25.4 times and lays it anew.',
    inputSchema: inputOf({
      plate: PLATE,
      changes: {
        type: 'array', minItems: 1, maxItems: 25,
        items: { type: 'object', properties: { part: PART, quantity: { type: 'integer', minimum: 1, maximum: 150 }, units: { type: 'string', enum: ['mm', 'in'] }, remove: { type: 'boolean' } }, required: ['part'], additionalProperties: false },
      },
      remove_all: { type: 'boolean', description: 'true removes every part.' },
    }, ['plate']),
    outputSchema: outputOf(PLATE_VIEW, VIEW), run: changeParts,
  },
  {
    name: 'see_faces', title: 'See the faces a part can lie on', readOnly: true, destructive: false, idempotent: true, needsPlate: true,
    description: 'Shows the flat faces that parts of a plate can be laid on, with a picture of each part in which every face has its number. For each face: its area, the direction it looks in the design\'s own coordinates, how tall the part stands on it, whether it stands safely, and whether it is the one facing down now. lay_on_face of arrange_plate takes the number.',
    inputSchema: inputOf({ plate: PLATE, parts: { type: 'array', items: PART, minItems: 1, maxItems: SEEN_FACES_MAX } }, ['plate', 'parts']),
    outputSchema: outputOf({
      plate: text(), more: PLATE_VIEW.more,
      parts: {
        type: 'array', items: {
          type: 'object', properties: {
            part: text(), name: text(),
            faces: { type: 'array', items: { type: 'object', properties: { face: { type: 'integer' }, area_mm2: { type: 'number' }, direction: { type: 'array', items: { type: 'number' } }, height_mm: orNull('number'), stable: orNull('boolean', 'null is not known.'), is_down: { type: 'boolean' } } } },
          },
        },
      },
    }, ['plate', 'parts', 'lines']),
    run: seeFaces,
  },
  {
    name: 'arrange_plate', title: 'Place the instances on a plate', readOnly: false, destructive: false, idempotent: false, needsPlate: true,
    description: 'Places, turns and lays the instances of a plate, one step after the other, and gives the plate and a picture afterwards. move sets x and y, the middle of the footprint in millimetres in the plate\'s coordinates; turn sets angle, in whole degrees anticlockwise from above; with relative both add to what there is, and moving several instances needs it. lay_on_face lays a part on the face with that number in see_faces. lay_best lays parts the best way for printing. as_modelled lays them as the design has them. turn_to_fit turns instances too long for the plate and arranges. arrange finds a place for every instance. A step names instances by their numbers, or a part for all of its instances; lay_best, as_modelled and turn_to_fit take every instance when it names neither.',
    inputSchema: inputOf({
      plate: PLATE,
      steps: {
        type: 'array', minItems: 1, maxItems: 150,
        items: {
          type: 'object', additionalProperties: false, required: ['do'],
          properties: {
            do: { type: 'string', enum: Object.keys(STEPS) }, instances: { type: 'array', items: { type: 'integer', minimum: 1 }, minItems: 1, maxItems: 150, uniqueItems: true }, part: PART,
            face: { type: 'integer', minimum: 1 }, x: { type: 'number', minimum: -2000, maximum: 2000 }, y: { type: 'number', minimum: -2000, maximum: 2000 }, angle: { type: 'integer', minimum: -360, maximum: 360 }, relative: { type: 'boolean' },
          },
        },
      },
    }, ['plate', 'steps']),
    outputSchema: outputOf(PLATE_VIEW, VIEW), run: arrangePlate,
  },
];
