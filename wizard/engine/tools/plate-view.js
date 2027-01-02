// The plate as the plate tools show it to Claude, and the lines the page would show, taken from the
// page's own modules of the call (`call.wizard`). Shared by plate.js, settings.js and slice.js.
//
//   plateAnswer(call, more, {lines, picture, share})
//                          a tool's whole answer: the plate view with `more` over it, `lines` before the
//                          view's own, and the picture 'above', 'angle' or null
//   plateView(call)        {view, lines, model}
//   sliceOf(call)          the plate's kept slice as the front server has it, or null:
//                          {id, submittedMs, current, state, progress, report}, `state` the progress
//                          report's, 'expired', 'lost', or null when the front server did not say
//   heldBy(call)           {step, text, line} of the first step that keeps the plate from being sliced, or null
//   partIdOf(wizard, key), partKeyOf(wizard, id)
//                          a part's id for Claude and its key on the page, either way. Ids live as long
//                          as the plate; the short id is the start of the part's SHA-256 and its units
//   lineOf(message, at)    a message of the page, {kind, what, todo, actions}, as a line
//   withinSize(structured) the answer cut to what an answer may hold, `more` saying how many went
import { BUILD_PLATE_NAMES } from '../../src/sentences/profile-words-sentences.js';
import { buildPlateField, buildPlateOf } from '../../src/build-plate.js';
import { MARGIN_MM } from '../../src/geometry/constants.js';
import { spacingOf } from '../../src/geometry/placement.js';
import { instanceTurn } from '../../src/geometry/turn.js';
import { AUTO_ORIENT } from '../../src/layout-sentences.js';
import { downOf, printerOf, raftLiftFor, supportsFor } from '../../src/layout.js';
import { changeName } from '../../src/panel/advanced-rules.js';
import { fingerprint, laidOut, plateConfiguration } from '../../src/plate-configuration.js';
import { contextOf, modelOf, targetLabel } from '../../src/plate-target.js';
import { STEP_FIRST } from '../../src/sentences.js';
import { checkBody, checkLine, filamentField, replacedLine } from '../../src/settings-choice.js';
import { EXPIRED_CODE } from '../../src/slicing.js';
import { whyNotLeave } from '../../src/why-not-leave.js';
import { fixOf } from '../fixes.js';
import { orNull } from '../profile-facts.js';

export const ANSWER_MAX = 29_000;
const STEP_NAMES = { parts: 'Parts', settings: 'Settings', layout: 'Layout', preview: 'Preview' };
const LINE_KINDS = { error: 'problem', warn: 'caution', ok: 'ok', info: 'note' };
const SAME_FACE = 1 - 1e-6;
const SHORT = 8;

export const up = (mm) => Math.ceil(mm * 10 - 1e-3) / 10;
const down = (mm) => Math.floor(mm * 10 + 1e-3) / 10;
const near = (mm) => Math.round(mm * 100) / 100;
export const wholeAngle = (deg) => ((Math.round(deg) % 360) + 360) % 360;
const numberIn = (text) => {
  const n = Number(String(text ?? '').replace(/%$/, ''));
  return text === undefined || text === null || text === '' || !Number.isFinite(n) ? null : n;
};

// ---- names
const shortOf = (key) => `${key.slice(0, SHORT)}.${key.split('.')[1]}`;
export function partIdOf(wizard, key) {
  const short = shortOf(key);
  return wizard.parts.rows().filter((r) => shortOf(r.key) === short).length > 1 ? key : short;
}
export const partKeyOf = (wizard, id) => wizard.parts.rows().find((r) => r.key === id || partIdOf(wizard, r.key) === id)?.key ?? null;

// ---- lines
export function lineOf({ kind, what, todo = '', actions = [], instances = [] }, { plate, numbers = null, printer } = {}) {
  const fix = actions.map((a) => fixOf(a.id ?? a.label, { plate, printer, instances: numbers ? instances.map((id) => numbers.of(id)) : [] })).find(Boolean);
  if (fix?.place) return { kind: LINE_KINDS[kind] ?? 'note', text: `${what} ${fix.place}` };   // a person's to do, on the page
  return { kind: LINE_KINDS[kind] ?? 'note', text: fix ? what : [what, todo].filter(Boolean).join(' '), ...(fix ? { fix } : {}) };
}

function linesOf(call, model, plate) {
  const { wizard } = call;
  const state = wizard.store.get();
  const at = { plate, numbers: wizard.numbers, printer: state.plate.laidOutFor?.from.target?.printer };
  const tooMany = wizard.parts.instanceProblem();
  const said = [replacedLine(state), wizard.store.get().plate.buildPlateReplaced ? buildPlateField(state)?.line : null];
  const lines = [
    ...wizard.notices.map((n) => lineOf(n, at)),
    ...(tooMany ? [{ kind: 'problem', text: tooMany.message, fix: fixOf('parts', at) }] : []),
    ...said.filter(Boolean).map((text) => ({ kind: 'caution', text })),
    ...model.notes.map((n) => lineOf(n, at)),
    ...model.problems.map((p) => lineOf({ ...p, actions: p.action ? [p.action] : [] }, at)),
    ...(state.settingsHeld ? [{ kind: 'problem', text: state.settingsHeld, fix: fixOf('settings', at) }] : []),
  ];
  return lines.filter((line, n) => lines.findIndex((l) => l.text === line.text) === n);
}

// ---- what holds the plate back
const changesOf = (settings) => Object.fromEntries(settings.changes().map((c) => [c.name, c.value]));
export const partChangesOf = (settings, key) => settings.partChanges?.(key) ?? [];

// The Settings step's word that the parts cannot be sliced for the printer, as settings-watch.js
// keeps it in the page: the front server's check of the profile and the changes. A part's own settings
// are checked over the plate's. A check that fails holds nothing.
async function settingsHeld({ wizard: { api, store, settings, parts } }) {
  const state = store.get();
  const none = filamentField(state).noneFits;
  if (none) return none;
  const changes = changesOf(settings);
  const own = parts.rows().map((r) => Object.fromEntries(partChangesOf(settings, r.key).map((c) => [c.name, c.value]))).filter((c) => Object.keys(c).length);
  const bodies = new Map([changes, ...own.map((c) => ({ ...changes, ...c }))].map((c) => checkBody(state, c)).filter(Boolean).map((b) => [JSON.stringify(b), b]));
  const answers = await Promise.all([...bodies.values()].map((json) => api.post('/api/profiles/check', { json })));
  return answers.map((a) => (a.ok ? checkLine(state, a.body) : null)).find(Boolean) ?? null;
}

export async function heldBy(call) {
  const { store } = call.wizard;
  const line = await settingsHeld(call);
  if ((store.get().settingsHeld ?? null) !== line) store.set({ settingsHeld: line });
  for (const step of ['parts', 'settings', 'layout']) {
    const why = whyNotLeave(step, store.get());
    if (why) return { step, text: STEP_FIRST(STEP_NAMES[step], why) };
  }
  return null;
}

// ---- the slice
function stands({ now, wizard: { storage, store } }, kept) {
  const plate = storage.plate();
  if (!plate.parts.length || !laidOut(plate)) return false;
  const { configuration, settingsTable: table } = store.get();
  const built = plateConfiguration({ plate, configuration, plateId: plate.plate_id, submissionId: 'probe', now, table });
  return Boolean(built.configuration) && fingerprint(built.configuration) === kept.fingerprint;
}

export async function sliceOf(call) {
  const kept = call.wizard.storage.plate().slice;
  if (!kept || typeof kept.id !== 'string') return null;
  const answer = await call.wizard.api.get(`/api/slices/${encodeURIComponent(kept.id)}`);
  const progress = answer.ok ? answer.body?.progress ?? null : null;
  const report = answer.ok ? progress?.error ?? null : answer.report;
  let state = progress?.state ?? null;
  if (report?.code === EXPIRED_CODE) state = 'expired';
  else if (report?.code === 'front.slice_unknown' || state === 'cancelled') state = 'lost';
  return { id: kept.id, submittedMs: kept.submitted_ms, current: stands(call, kept), state, progress, report };
}

// ---- problems, with their amounts
// The placement check is asked once more as the Layout step asks it, since its messages hold the
// amounts only as words.
async function checked({ wizard: { geometry, store, settings, parts } }, model) {
  if (!model.printer || model.checking || !model.instances.length) return { problems: [], bounds: [] };
  const state = store.get();
  const changes = changesOf(settings);
  const keys = [...new Set(model.instances.map((i) => i.part))];
  const ref = (key) => `p${keys.indexOf(key) + 1}`;
  const { name: _name, ...printer } = model.printer;
  const answer = await geometry.check({
    plateConfiguration: {
      parts: Object.fromEntries(keys.map((key) => [ref(key), { name: parts.rows().find((r) => r.key === key)?.name ?? 'part', sha256: key.split('.')[0], units: key.split('.')[1] }])),
      instances: model.instances.map((i) => ({ ref: ref(i.part), ...instanceTurn(i.lay, wholeAngle(i.angle)), x: i.x, y: i.y })),
      overrides: { enable_support: supportsFor(state, changes) ? '1' : '0' },
    },
    geometry: Object.fromEntries(keys.map((key) => [ref(key), key])),
    printer, supports: supportsFor(state, changes), raft: raftLiftFor(state, changes, state.printer) > 0,
  });
  return answer.ok ? answer.result : { problems: [], bounds: [] };
}

const cornerOf = (printer) => {
  if (!printer?.keep_clear?.length) return null;
  const xs = printer.keep_clear.map((c) => c[0]);
  const ys = printer.keep_clear.map((c) => c[1]);
  return {
    min: [Math.max(printer.min[0], Math.min(...xs) - MARGIN_MM), Math.max(printer.min[1], Math.min(...ys) - MARGIN_MM)],
    max: [Math.min(printer.max[0], Math.max(...xs) + MARGIN_MM), Math.min(printer.max[1], Math.max(...ys) + MARGIN_MM)],
  };
};

function problemsOf({ wizard: { numbers } }, model, { problems, bounds }, { between, raft }) {
  const p = model.printer;
  const corner = cornerOf(p);
  const said = (ids, tall = false) => [...model.problems, ...model.notes]
    .find((m) => ids.every((id) => m.instances.includes(id)) && (m.action?.label === AUTO_ORIENT) === tall)?.what ?? '';
  const out = [];
  const add = (kind, ids, more = {}) => out.push({ kind, instances: ids.map((id) => numbers.of(id)), ...more, line: said(ids, kind === 'too_tall') });
  model.instances.forEach((i, n) => {
    const size = bounds[n] && [bounds[n][2] - bounds[n][0], bounds[n][3] - bounds[n][1]];
    if (!i.beside) return;
    const over = size ? Math.max(size[0] - (p.max[0] - p.min[0] - 2 * MARGIN_MM), size[1] - (p.max[1] - p.min[1] - 2 * MARGIN_MM)) : 0;
    add('waits_beside', [i.id], over > 1e-6 ? { over_mm: up(over) } : {});
  });
  for (const problem of problems) {
    const on = problem.instances.map((n) => model.instances[n]);
    const ids = on.map((i) => i.id);
    if (problem.rule === 'too_tall') add('too_tall', ids, { over_mm: up(problem.height - p.height), ...(raft > 0 ? { raft_mm: near(raft) } : {}) });
    else if (on.some((i) => i.beside)) continue;
    else if (problem.rule === 'too_close') add('too_close', ids, { apart_mm: down(problem.distance), needed_mm: problem.need ?? between });
    else {
      const [x0, y0, x1, y1] = bounds[problem.instances[0]];
      const reach = { left: p.min[0] + MARGIN_MM - x0, right: x1 - (p.max[0] - MARGIN_MM), front: p.min[1] + MARGIN_MM - y0, back: y1 - (p.max[1] - MARGIN_MM) };
      const past = Object.entries(reach).filter(([, mm]) => mm > 1e-6);
      for (const [side, mm] of past) add('off_plate', ids, { over_mm: up(mm), side });
      if (!past.length) add('off_plate', ids, { ...(corner ? { over_mm: up(Math.max(0, Math.min(corner.max[0] - x0, corner.max[1] - y0))) } : {}), side: 'kept_clear_corner' });
    }
  }
  return out;
}

// ---- the view
// The faces of a part, numbered as the picture numbers them: {number, face, down}.
export async function facesOf({ wizard: { layout } }, instance) {
  const faces = await layout.patches(instance.id);
  return faces.map((face, n) => ({ number: n + 1, face }));
}
export function faceDown(faces, lay) {
  const d = downOf(lay);
  return faces.find(({ face: { normal: [x, y, z] } }) => x * d[0] + y * d[1] + z * d[2] > SAME_FACE * Math.hypot(x, y, z))?.number ?? null;
}

function sizeOf(instance) {
  if (!instance.bounds || instance.height === null) return null;
  const [x0, y0, x1, y1] = instance.bounds;
  return { x: up(x1 - x0), y: up(y1 - y0), z: up(instance.height) };
}

// The five things a profile line of the page shows, as they are on the plate.
function profileOn({ store, settings }) {
  const { configuration, plate } = store.get();
  const filament = configuration?.filaments.find((f) => f.id === plate.filamentId) ?? configuration?.filaments.find((f) => f.name === plate.filament);
  const profile = filament?.profiles.find((p) => p.id === plate.profileId) ?? filament?.profiles.find((p) => p.name === plate.profile);
  if (!profile) return { filament: filament ? { id: filament.id, name: filament.name } : null, profile: null };
  const adhesion = settings.quick().find((q) => q.id === 'adhesion');
  return {
    filament: { id: filament.id, name: filament.name },
    profile: {
      id: profile.id, name: profile.name, layers: profile.layers, infill: numberIn(settings.value('sparse_infill_density')), walls: numberIn(settings.value('wall_loops')),
      supports: settings.value('enable_support') === undefined ? null : settings.value('enable_support') === '1',
      adhesion: adhesion.entries.find((e) => e.value === adhesion.chosen)?.text ?? null,
    },
  };
}

export const labelOf = (wizard, name) => {
  const entry = wizard.settings.entry(name);
  return entry ? changeName(entry, wizard.store.get().settingsTable) : name;
};

export async function plateView(call) {
  const { wizard } = call;
  const { store, settings, parts, layout, numbers, storage } = wizard;
  await wizard.settled();
  const held = await heldBy(call);
  const slice = await sliceOf(call);
  const state = store.get();
  const ctx = contextOf(state);
  const model = layout.model();
  const changes = changesOf(settings);
  const raft = raftLiftFor(state, changes, state.printer);
  const between = spacingOf(supportsFor(state, changes), raft > 0);
  const area = printerOf(state);
  const plate = storage.plate().plate_id;
  const { target, nozzle } = state.plate;
  const word = buildPlateOf(state);
  const check = await checked(call, model);
  const problems = problemsOf(call, model, check, { between, raft });
  const first = [...new Map(model.instances.map((i) => [i.part, i])).values()];
  const faces = new Map(await Promise.all(first.map(async (i) => [i.part, await facesOf(call, i)])));
  const sliceReady = held === null;
  const printReady = sliceReady && slice?.state === 'done' && slice.current;
  const view = {
    plate,
    printer: target ? {
      id: target.printer ?? null, name: target.printer ? targetLabel(target, ctx) : null, type: modelOf(target, ctx), configuration: state.group ?? null,
      area_mm: area ? { min: area.min, max: area.max } : null, height_mm: area?.height ?? null,
    } : null,
    nozzle: nozzle ? { diameter_mm: nozzle.diameter_mm, flow: nozzle.flow ?? 'standard' } : null,
    build_plate: word ? { word, name: BUILD_PLATE_NAMES[word] } : null,
    ...profileOn(wizard),
    changed_settings: settings.changes().map(({ name, value }) => ({ name, label: labelOf(wizard, name), value, profile_value: settings.profileValue(name) ?? null, of: settings.kindOf(name) ?? 'print' })),
    parts: parts.rows().map((r) => ({
      part: partIdOf(wizard, r.key), name: r.name, quantity: r.quantity, units: r.units,
      size_mm: r.record ? Object.fromEntries(['x', 'y', 'z'].map((axis, n) => [axis, up(r.record.measurements.size_mm[n])])) : null,
      triangles: r.record?.measurements.triangles ?? null, cautions: r.warnings.map((w) => w.message),
      own_settings: partChangesOf(settings, r.key).map(({ name, value }) => ({ name, label: labelOf(wizard, name), value, plate_value: settings.value(name) ?? null })),
    })),
    instances: model.instances.map((i) => ({
      instance: numbers.of(i.id), part: partIdOf(wizard, i.part), x: near(i.x), y: near(i.y), angle: wholeAngle(layout.plateAngle(i.id)),
      face: faceDown(faces.get(i.part), i.lay), size_mm: sizeOf(i), problems: [...new Set(problems.filter((p) => p.instances.includes(numbers.of(i.id))).map((p) => p.kind))],
    })),
    room: { edge_mm: MARGIN_MM, between_mm: between, height_mm: model.printer?.height ?? null, keep_clear_mm: cornerOf(model.printer) },
    problems,
    next: {
      slice: { ready: sliceReady, ...(held ? { why: held.text } : {}) },
      print: { ready: Boolean(printReady), ...(printReady ? {} : { why: held?.text ?? STEP_FIRST(STEP_NAMES.preview, whyNotLeave('preview', { ...state, sliced: false })) }) },
    },
    slice: slice ? { slice: slice.id, state: slice.state, current: slice.current } : null,
  };
  return { view, lines: linesOf(call, model, plate), model };
}

// The list that takes the most room loses its last quarter until the answer fits.
export function withinSize(structured, limit = ANSWER_MAX) {
  const out = { ...structured };
  const more = { ...(typeof structured.more === 'object' ? structured.more : {}) };
  const length = (v) => JSON.stringify(v).length;
  while (length({ ...out, ...(Object.keys(more).length ? { more } : {}) }) > limit) {
    const [name] = Object.entries(out).filter(([, v]) => Array.isArray(v) && v.length > 1).sort((a, b) => length(b[1]) - length(a[1]))[0] ?? [];
    if (!name) break;
    const keep = Math.floor(out[name].length * 0.75);
    more[name] = (more[name] ?? 0) + out[name].length - keep;
    out[name] = out[name].slice(0, keep);
  }
  return Object.keys(more).length ? { ...out, more } : out;
}

export async function plateAnswer(call, more = {}, { lines = [], picture = 'above', share = 1 } = {}) {
  const { view, lines: own, model } = await plateView(call);
  const structured = withinSize({ ...more, ...view, lines: [...lines, ...own] });
  if (!picture || picture === 'none' || !model.printer) return { structured };
  const shown = await call.pictures.plate({ printer: model.printer, instances: model.instances, from: picture, problems: [...model.problems, ...model.instances.filter((i) => i.beside).map((i) => i.id)], share });
  return { structured, pictures: [shown] };
}

// The direction a face looks, in the design's own coordinates.
export const roundedNormal = (normal) => normal.map((v) => Math.round(v * 1000) / 1000 + 0);

// ---- the schema of the plate view
const text = { type: 'string' };
const number = { type: 'number' };
const list = (properties) => ({ type: 'array', items: { type: 'object', properties } });
const ready = { type: 'object', properties: { ready: { type: 'boolean' }, why: text } };
const sizeMm = (description) => ({ type: ['object', 'null'], description, properties: { x: number, y: number, z: number } });
const corners = (description) => ({ type: ['object', 'null'], description, properties: { min: { type: 'array', items: number }, max: { type: 'array', items: number } } });
export const PLATE_VIEW = {
  plate: text,
  printer: { type: ['object', 'null'], description: 'id and name are null when the parts are laid out for a printer type only.', properties: { id: orNull('string'), name: orNull('string'), type: orNull('string'), configuration: orNull('string'), area_mm: corners('The corners of the build plate, [x, y].'), height_mm: orNull('number') } },
  nozzle: { type: ['object', 'null'], properties: { diameter_mm: number, flow: text } },
  build_plate: { type: ['object', 'null'], description: 'null for a printer with no such choice.', properties: { word: text, name: text } },
  filament: { type: ['object', 'null'], properties: { id: text, name: text } },
  profile: { type: ['object', 'null'], description: 'The profile, with infill in percent, walls, supports and bed adhesion as they are on this plate.', properties: { id: text, name: text, layers: text, infill: orNull('number'), walls: orNull('number'), supports: orNull('boolean'), adhesion: orNull('string') } },
  changed_settings: list({ name: text, label: text, value: text, profile_value: orNull('string'), of: { type: 'string', enum: ['print', 'filament'] } }),
  parts: list({ part: text, name: text, quantity: { type: 'integer' }, units: text, size_mm: sizeMm('As designed.'), triangles: orNull('integer'), cautions: { type: 'array', items: text }, own_settings: list({ name: text, label: text, value: text, plate_value: orNull('string') }) }),
  instances: {
    ...list({ instance: { type: 'integer' }, part: text, x: number, y: number, angle: { type: 'integer' }, face: orNull('integer', 'The number of the face it lies on, as see_faces numbers them; null for none of them.'), size_mm: sizeMm('As it lies.'), problems: { type: 'array', items: text } }),
    description: 'x (to the right) and y (to the back) are the middle of the footprint in millimetres, in the coordinates of area_mm. angle is in whole degrees, anticlockwise from above.',
  },
  room: { type: 'object', description: 'What is kept free: at the edges, between instances, above, and the corner the printer needs.', properties: { edge_mm: number, between_mm: number, height_mm: orNull('number'), keep_clear_mm: corners('null for a printer with no such corner.') } },
  problems: list({ kind: { type: 'string', enum: ['off_plate', 'waits_beside', 'too_tall', 'too_close'] }, instances: { type: 'array', items: { type: 'integer' } }, over_mm: number, side: text, apart_mm: number, needed_mm: number, raft_mm: number, line: text }),
  next: { type: 'object', description: 'Whether the plate can be sliced, and whether it can be printed.', properties: { slice: ready, print: ready } },
  slice: { type: ['object', 'null'], description: 'The last slice; current says whether it is of the plate as it is now.', properties: { slice: text, state: orNull('string'), current: { type: 'boolean' } } },
  more: { type: 'object', description: 'How many entries of each list were left out because the answer was too long.' },
};
