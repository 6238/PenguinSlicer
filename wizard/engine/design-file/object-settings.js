// What a 3MF says of each object: its name, its pieces and the settings it asks for, as Bambu Studio
// and Orca Slicer write them and as 3D Builds does.
//
//   readObjectSettings(modelSettings, layerRanges)
//       {objects, plates}: objects a Map of an object's id to {name, settings, pieces}, `settings` a Map
//       of name to text and pieces [{id, kind, settings}]; `ranges` a Map of an object's place among the objects,
//       from 1, to [{from, to, settings}]; `plates` the instances on each build plate of the file, as counts
//   asksOfPart({said, ranges, height, painted, slotsDiffer, table})
//       {settings: [{name, label, value}], notSaid: [{name, label}], notTaken: [{why, labels}]}
// Each text may be null, for a file that does not hold it.
import { changeName } from '../../src/panel/advanced-rules.js';
import { changesNothing, isRecord, outsideLabel, outsideReason } from '../../src/config/slicer-import/outside-names.js';
import { currentSettings } from '../../src/config/slicer-import/preset-names.js';
import { NOT_TAKEN } from '../../src/config/slicer-import/preset-values.js';
import { DESIGN_PAINTED_FILAMENTS, DESIGN_PIECES, DESIGN_SLOT } from '../../src/sentences/design-sentences.js';
import { readSetting } from '../../src/settings.js';
import { readXml } from './xml-reader.js';

// The five things 3D Builds can say of an object.
export const SAID_BY_3D_BUILDS = ['wall_loops', 'sparse_infill_density', 'sparse_infill_pattern', 'enable_support', 'layer_height'];
export const WHY = Object.freeze([...NOT_TAKEN, 'whole_plate', 'one_filament', 'ranges', 'shape']);
const NEGATIVE = 'negative_part';
// what these files keep beside the settings of an object or a piece
const NOT_SETTINGS = /^(?:name|module|matrix|part_type|volume_type|source_.*|text_info.*|svg.*)$/;
const FILAMENT_SLOT = 'extruder';
const ON_TOP_MM = 1e-3;

export function readObjectSettings(modelSettings, layerRanges) {
  const objects = new Map();
  const ranges = new Map();
  const plates = [];
  if (modelSettings !== null) {
    let object = null;
    let piece = null;
    let plate = null;
    readXml(modelSettings, {
      open(name, attribute) {
        if (name === 'plate') plates.push(plate = { instances: 0 });
        else if (name === 'model_instance' && plate) plate.instances += 1;
        else if (name === 'object') objects.set(attribute('id'), object = { name: '', settings: new Map(), pieces: [] });
        else if (name === 'part' && object) object.pieces.push(piece = { id: attribute('id'), kind: attribute('subtype') ?? 'normal_part', settings: new Map() });
        else if (name === 'metadata' && object) {
          const key = attribute('key');
          const value = attribute('value');
          if (key === undefined || value === undefined) return;
          if (key === 'name' && !piece) object.name = value;
          if (!NOT_SETTINGS.test(key)) (piece ?? object).settings.set(key, value);
        }
      },
      close(name) { if (name === 'object') object = null; if (name === 'part') piece = null; if (name === 'plate') plate = null; },
    });
  }
  if (layerRanges !== null) {
    let range = null;
    let key = null;
    let list = null;
    readXml(layerRanges, {
      open(name, attribute) {
        if (name === 'object') ranges.set(Number(attribute('id')), list = []);
        else if (name === 'range' && list) list.push(range = { from: Number(attribute('min_z')), to: Number(attribute('max_z')), settings: new Map() });
        else if (name === 'option') key = attribute('opt_key');
      },
      close(name, text) {
        if (name === 'option' && range && key !== undefined) range.settings.set(key, text.trim());
        if (name === 'range') range = null;
        if (name === 'object') list = null;
      },
    });
  }
  return { objects, ranges, plates };
}

export const cutsAway = (said) => said.pieces.some((p) => p.kind === NEGATIVE);
// Whether a piece of an object is none of its shape: a modifier, or where supports go.
export const isNoShape = (said, piece) => said.pieces.some((p) => p.id === piece.id && Object.hasOwn(DESIGN_PIECES, p.kind));

const slotIn = (settings) => Number(settings.get(FILAMENT_SLOT) ?? 0);
export const slotsOf = (said, ranges = []) => [...new Set([said, ...said.pieces, ...ranges].map((s) => slotIn(s.settings)).filter((n) => Number.isInteger(n) && n > 0))].sort((a, b) => a - b);

export function asksOfPart({ said, ranges = [], height, painted = new Set(), slotsDiffer, table }) {
  const notTaken = new Map();
  const leave = (why, label) => { if (!notTaken.has(why)) notTaken.set(why, new Set()); notTaken.get(why).add(label); };
  const print = new Map(table.settings.map((e) => [e.name, e]));
  const filament = new Map(table.filament_settings.map((e) => [e.name, e]));
  const labelOf = (name) => (print.has(name) ? changeName(print.get(name), table) : filament.has(name) ? changeName(filament.get(name), table) : outsideLabel(name));
  const settingNames = (settings) => [...currentSettings(new Map([...settings].filter(([name]) => name !== FILAMENT_SLOT).map(([name, v]) => [name, [v]]))).keys()].filter((name) => !isRecord(name));

  const asked = new Map(said.settings);
  const shapes = said.pieces.filter((p) => !Object.hasOwn(DESIGN_PIECES, p.kind));
  if (shapes.length === 1) for (const [name, value] of shapes[0].settings) asked.set(name, value);
  else for (const piece of shapes) for (const name of settingNames(piece.settings)) leave('shape', labelOf(name));
  for (const piece of said.pieces) if (Object.hasOwn(DESIGN_PIECES, piece.kind)) leave('shape', DESIGN_PIECES[piece.kind]);

  const [whole] = ranges;
  if (ranges.length === 1 && Math.abs(whole.from) < ON_TOP_MM && whole.to >= height - ON_TOP_MM) for (const [name, value] of whole.settings) asked.set(name, value);
  else for (const range of ranges) for (const name of settingNames(range.settings)) leave('ranges', labelOf(name));

  asked.delete(FILAMENT_SLOT);
  const settings = [];
  for (const [name, [value]] of currentSettings(new Map([...asked].map(([n, v]) => [n, [v]])))) {
    if (isRecord(name)) continue;
    const entry = print.get(name);
    if (!entry) {
      if (filament.has(name)) leave('whole_plate', labelOf(name));
      else if (!changesNothing(name, [value])) leave(outsideReason(name), labelOf(name));
      continue;
    }
    const read = readSetting(entry, value);
    if (!read.ok) leave('value', labelOf(name));
    else if (entry.for_one_part !== true) leave('whole_plate', labelOf(name));
    else settings.push({ name, label: labelOf(name), value: read.value });
  }
  if (slotsDiffer) for (const slot of slotsOf(said, ranges)) leave('one_filament', DESIGN_SLOT(slot));
  for (const kind of painted) if (kind === 'paint_color') leave('one_filament', DESIGN_PAINTED_FILAMENTS); else leave('shape', DESIGN_PIECES[kind]);

  const place = (s) => (SAID_BY_3D_BUILDS.indexOf(s.name) + 1) || SAID_BY_3D_BUILDS.length + 1;
  settings.sort((a, b) => place(a) - place(b));
  const taken = new Set(settings.map((s) => s.name));
  return {
    settings,
    notSaid: SAID_BY_3D_BUILDS.filter((name) => print.has(name) && !taken.has(name)).map((name) => ({ name, label: labelOf(name) })),
    notTaken: WHY.filter((why) => notTaken.has(why)).map((why) => ({ why, labels: [...notTaken.get(why)] })),
  };
}
