// The Layout step's behaviour (wizard/README-details.md, "The Layout step"), apart from its
// drawing (panel/layout-step.js, panel/layout-view.js): the plate's instances, the selection,
// moving and turning, laying an instance on a face, auto-orient, Arrange, the placement check
// and every message of the step. Every heavy job is a question to the worker
// (geometry/messages.js), so each has a "not yet" state; the answers are taken in the order the
// changes were made.
//
// An instance here is {id, part, lay, angle, x, y}: `part` is the key of its part's row
// ("<sha256>.<units>", the key the worker read it under), `lay` how it lies (a unit quaternion
// [w, x, y, z] out of the part's own coordinates), `angle` the degrees it is then turned about
// the vertical (a fraction only during a turn; whole when the turn ends) and `x`, `y` the centre
// of its footprint on the plate, in millimetres: the plate configuration's transform,
// p_plate = Rz(angle) M p_part + t (contracts/plate-configuration.md, "An instance in phase 2").
// The plate's instances are kept in the stored plate's `instances`, in that form.
//
// The instances follow the Parts step's quantities: they join the plate when the user is on the
// Layout step, at once, and otherwise the next time that step is shown. A new part's instances lie
// their best way (auto-orient) and say nothing; the first instances of a plate are arranged, and
// those that join a plate already laid out each take the free spot nearest the others' middle.
import { raftLift } from './bed-adhesion.js';
import { BESIDE_GAP_MM, MARGIN_MM, MAX_INSTANCES, SPACING_RAFT_MM, SPACING_SUPPORTS_MM } from './geometry/constants.js';
import { turnedOutline } from './geometry/outline.js';
import { instanceLabels, spacingOf, supportsOn } from './geometry/placement.js';
import { instanceTurn, layOnFace, rotateVector } from './geometry/turn.js';
import * as W from './layout-sentences.js';
import { contextOf, goneSentence, targetLabel } from './plate-target.js';
import { LAYOUT_SIZES } from './sentences/settings-sentences.js';
import { GO_BACK_TO, LAID_OUT_FOR } from './sentences/send-sentences.js';

const DOWN = [0, 0, -1];
const SAME_FACE = 1 - 1e-6;
const MODELLED = [1, 0, 0, 0];
// A move of an instance's footprint centre by less than this is a turn in place, not a move.
const IN_PLACE_MM = 0.01;

const finite = (v) => typeof v === 'number' && Number.isFinite(v);
const wholeAngle = (deg) => ((Math.round(deg) % 360) + 360) % 360;
const isQuaternion = (q) => Array.isArray(q) && q.length === 4 && q.every(finite) && Math.abs(Math.hypot(...q) - 1) < 1e-6;

// The direction, in the part's own coordinates, that points down when the part lies by `lay`.
export function downOf(lay) {
  const [w, x, y, z] = lay;
  return rotateVector([w, -x, -y, -z], DOWN);
}
const sameFace = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2] > SAME_FACE;

// An instance's orientation on the plate, in degrees: the turn about the vertical between how it
// lies and the same face put down straight from the part as modelled, plus its angle. Shift
// snaps this to multiples of 45 degrees.
export function plateAngle(instance) {
  const d = downOf(instance.lay);
  // the lay that puts the same face down straight from the part as modelled
  const straight = layOnFace(MODELLED, d);
  // r = lay * straight^-1, a turn about the vertical only
  const [aw, ax, ay, az] = instance.lay;
  const [bw, bx, by, bz] = [straight[0], -straight[1], -straight[2], -straight[3]];
  const rw = aw * bw - ax * bx - ay * by - az * bz;
  const rz = aw * bz + ax * by - ay * bx + az * bw;
  return (2 * Math.atan2(rz, rw) * 180) / Math.PI + instance.angle;
}

// What the stored plate keeps of an instance, and whether a stored one can be used.
const stored = ({ part, lay, angle, x, y }) => ({ part, lay, angle, x, y });
function usableStored(i) {
  return i && typeof i.part === 'string' && isQuaternion(i.lay) && Number.isInteger(i.angle) && i.angle >= 0 && i.angle < 360 && finite(i.x) && finite(i.y);
}

// Whether supports are on, as the plate configuration's contract decides it: the user's change
// of enable_support, else the chosen profile's own override, else the table's value for the
// profile's process (wizard/README-details.md, "The profile's value of a setting").
export function supportsFor(state, changes = {}) {
  return supportsOn({ overrides: {} }, settingFor(state, changes)('enable_support'));
}
// The same of any setting: a function giving a setting's value by its name.
function settingFor(state, changes) {
  const filament = state.configuration?.filaments?.find((f) => f.name === state.plate.filament);
  const profile = filament?.profiles?.find((p) => p.name === state.plate.profile);
  const own = profile?.overrides ?? {};
  const process = state.settingsTable?.process_values?.[profile?.process] ?? {};
  return (name) => (Object.hasOwn(changes, name) ? changes[name] : Object.hasOwn(own, name) ? own[name] : process[name]);
}

// How far the plate's raft lifts each instance on the printer type and nozzle `entry` (the
// table's catalog entry), in mm; 0 with no raft. The nozzle's diameter is the entry's, or, in a
// table of format 1, the one its name gives ("Bambu Lab H2S 0.6 nozzle").
export function raftLiftFor(state, changes, entry) {
  const diameter = entry?.nozzle_diameter_mm ?? Number(/ ([0-9.]+) nozzle$/.exec(entry?.name ?? '')?.[1] ?? 0);
  return raftLift(settingFor(state, changes), diameter);
}
// A printer's plate as a raft leaves it: a part may be that much less tall.
const overRaft = (p, lift) => (p && lift > 0 ? { ...p, height: Math.round((p.height - lift) * 1e6) / 1e6 } : p);

// The printable area of the configuration's printer, from the table of settings' catalog entry:
// {min, max, height, name}, and keep_clear (the corners of the area the printer keeps clear)
// where it has one, or null before both are read.
export function printerOf(state) {
  const p = state.printer;
  if (!p || !Array.isArray(p.printable_area) || !finite(p.printable_height)) return null;
  const xs = p.printable_area.map((c) => c[0]);
  const ys = p.printable_area.map((c) => c[1]);
  return { min: [Math.min(...xs), Math.min(...ys)], max: [Math.max(...xs), Math.max(...ys)], height: p.printable_height, name: state.configuration?.printer ?? p.name, ...(p.keep_clear ? { keep_clear: p.keep_clear } : {}) };
}

// createLayout({geometry, storage, store, parts, panel}):
//   geometry  the worker's client (geometry-client.js)
//   storage   the storage module, holding the tab's plate and its instances
//   store     the panel's store: the step, the configuration, the table, `layoutProblem`
//   parts     the Parts step's behaviour (parts.js): rows() and subscribe()
//   panel     {notify}: a question the worker could not answer is its error report, shown as a
//             notification (wizard.layout_failed, reported once by the worker's client when the
//             worker failed as a whole)
export function createLayout({ geometry, storage, store, parts, panel }) {
  let instances = [];
  let selected = [];
  let nextId = 1;
  const info = new Map();          // part key -> {best: {lay, normal}, patches, height}
  let checked = { problems: [], bounds: [], heights: [], shapes: [], fits: new Map(), at: -1 };
  // `slice`: the Preview step's line above the usual message, that the plate was not sliced
  let notes = { lay: null, arrange: null, slice: null };
  const parked = new Set();        // ids of the instances the wizard put beside the plate
  let version = 0;                 // moves on with every change of the instances
  let drops = 0;                   // moves on with every removal of instances (dropInstances)
  let checking = null;             // the check in flight
  let unchecked = null;            // the error report of a failure before the instances were first checked
  let queue = Promise.resolve();
  const work = new Set();
  const listeners = new Set();
  let loaded = false;
  // Which of the user's moves was each instance's last: an answer asked for before it leaves the
  // instance where the user put it.
  let moves = 0;
  const movedAt = new Map();
  const movedSince = (id, since) => (movedAt.get(id) ?? 0) > since;
  const keepMoved = (since, next) => next.map((i) => {
    const mine = movedSince(i.id, since) ? byId(i.id) : null;
    return mine ? { ...i, x: mine.x, y: mine.y, angle: mine.angle } : i;
  });

  const on = () => store.get().step === 'layout';
  const rows = () => parts.rows().filter((r) => !r.arriving);
  const rowOf = (key) => rows().find((r) => r.key === key) || null;
  const byId = (id) => instances.find((i) => i.id === id) || null;
  const changesNow = () => storage.plate().settings?.changes || {};
  const liftOn = (entry) => raftLiftFor(store.get(), changesNow(), entry);
  const raft = () => liftOn(store.get().printer) > 0;
  const printer = () => overRaft(printerOf(store.get()), liftOn(store.get().printer));
  const supports = () => supportsFor(store.get(), changesNow());
  const spacingNow = () => spacingOf(supports(), raft());

  function failed(err) {
    // a change overtaken by a part's removal stops quietly: the removal, next in turn, forgets
    // the part and checks the plate again
    if (err && err.superseded) return;
    const report = err && err.report;
    if (!report) throw err;
    panel.notify({ kind: 'error', what: report.message, todo: report.remedy, key: `layout:${report.code}` });
    // instances that could not be checked at all end their wait in the failure's words, which
    // hold Next: never a wait for ever, and never a plate said to fit that was not checked
    if (loaded && instances.length && checked.at < 0) { unchecked = report; publish(); }
  }
  function track(promise) {
    const handled = promise.catch(failed);
    work.add(handled);
    handled.finally(() => work.delete(handled)).catch(() => {});
    return handled;
  }
  // Runs `body` after every change asked for before it, so that the worker's answers are taken in
  // the order the changes were made.
  function inTurn(body) {
    const run = queue.then(async () => {
      changed();
      try { return await body(); } finally { changed(); }
    });
    queue = run.catch(() => {});
    return track(run);
  }

  // The model is worked out once for each change: every change moves `revision` on (a tell, a
  // check asked for or answered, a change run in turn), and model() answers from the last one
  // worked out until it does. During a drag at 150 instances it is asked several times a frame.
  let revision = 0;
  let cached = null;
  const changed = () => { revision += 1; };
  // A listener that throws stops neither the others nor the change that told them: its fault is
  // raised as the page's error event (reportError), which the page's reports about itself hear.
  const raise = (err) => (globalThis.reportError ? globalThis.reportError(err) : queueMicrotask(() => { throw err; }));
  function tell() {
    changed();
    for (const l of listeners) {
      try { l(); } catch (err) { raise(err); }
    }
  }

  // ---- the plate configuration the worker is asked about
  // The message names `by_part` only the parts with settings of their own: whether each has
  // supports, and how far its raft lifts it on the printer type and nozzle `entry`; `lift` is then
  // the plate's own raft's, already off the printer's height.
  function byPart(refs, entry) {
    const own = new Map(storage.plate().parts.filter((part) => part.changes).map((part) => [`${part.sha256}.${part.units}`, part.changes]));
    const named = [...refs].filter(([key]) => own.has(key)).map(([key, ref]) => {
      const changes = { ...changesNow(), ...own.get(key) };
      return [ref, { supports: supportsFor(store.get(), changes), lift: raftLiftFor(store.get(), changes, entry) }];
    });
    return named.length ? { by_part: Object.fromEntries(named), lift: liftOn(entry) } : {};
  }
  function plateMessage(list = instances, p = printer(), entry = store.get().printer) {
    const keys = [...new Set(list.map((i) => i.part))];
    const refs = new Map(keys.map((k, n) => [k, `p${n + 1}`]));
    const partsField = {};
    const geometryField = {};
    for (const key of keys) {
      const row = rowOf(key);
      partsField[refs.get(key)] = { name: row ? row.name : 'part', sha256: key.split('.')[0], units: key.split('.')[1] };
      geometryField[refs.get(key)] = key;
    }
    return {
      plateConfiguration: {
        parts: partsField,
        instances: list.map((i) => ({ ref: refs.get(i.part), ...instanceTurn(i.lay, wholeAngle(i.angle)), x: i.x, y: i.y })),
        overrides: { enable_support: supports() ? '1' : '0' },
      },
      geometry: geometryField,
      printer: p ? { min: p.min, max: p.max, height: p.height, ...(p.keep_clear ? { keep_clear: p.keep_clear } : {}) } : null,
      supports: supports(),
      raft: raft(),
      ...byPart(refs, entry),
    };
  }

  // The plate configuration for a question to the worker. A part removed on the Parts step is
  // forgotten by the worker at once and by the layout in turn (forgetRemoved), so a change still
  // running when the part goes would ask about a part the worker no longer holds: it stops here
  // instead, before asking, and the removal that follows it in turn tidies the plate.
  const superseded = () => Object.assign(new Error('a part was removed while the layout changed'), { superseded: true });
  const listedKeys = () => new Set(parts.rows().map((r) => r.key));
  function askAbout(list = instances) {
    const listed = listedKeys();
    if (list.some((i) => !listed.has(i.part))) throw superseded();
    return plateMessage(list);
  }

  // The instance moved and turned as the worker's answer says. The answer carries the contract's
  // fields, whose `angle` may hold a quarter turn the lay was made of (an orientation followed by
  // whole degrees), so only the change from the angle sent is taken.
  function fromAnswer(instance, answer, sent) {
    return { ...instance, angle: wholeAngle(instance.angle + (answer.angle - sent.angle)), x: answer.x, y: answer.y };
  }
  // The angle a `fit` answer asks for, in the instance's own terms.
  const fitAngle = (instance, fit, sent) => wholeAngle(instance.angle + (fit.angle - sent.angle));

  // The names the messages use: the part's own name and a number counted as the slice service
  // counts its instances.
  function labels(list = instances) {
    const message = plateMessage(list);
    const counted = instanceLabels(message.plateConfiguration);
    return list.map((i, n) => `${rowOf(i.part)?.name ?? 'part'} #${counted[n].split(' #').pop()}`);
  }

  // `about`: the part keys the question is about, by default those of the plate's instances. A
  // question about a part removed while it was asked fails in the worker, which forgets the part
  // at once: that is the removal overtaking the change, not a failure.
  async function ask(question, about = null) {
    const answer = await question;
    if (!answer.ok) {
      const listed = listedKeys();
      const keys = about ?? instances.map((i) => i.part);
      if (keys.some((k) => !listed.has(k))) throw superseded();
      throw Object.assign(new Error(answer.error.detail), { report: answer.error });
    }
    return answer.result;
  }

  // ---- the part's best way and its patches, found once for each part
  async function partInfo(key) {
    if (!info.has(key)) {
      if (!listedKeys().has(key)) throw superseded();
      const orient = await ask(geometry.orient(key), [key]);
      if (!listedKeys().has(key)) throw superseded();
      info.set(key, { best: { lay: orient.lay, normal: orient.normal }, patches: null });
    }
    return info.get(key);
  }

  async function patchesOf(key) {
    const known = await partInfo(key);
    if (!known.patches) {
      if (!listedKeys().has(key)) throw superseded();
      known.patches = (await ask(geometry.faces(key), [key])).patches;
    }
    return known.patches;
  }

  // Takes the instances of `goneIds` off the plate. The last check's answer is kept for the
  // instances left, its indices moved to theirs, and its problems about a removed instance
  // dropped, so that the model is never worked out from a check older than the instance list:
  // the problems of the instances left stay shown until the check asked after this answers.
  function dropInstances(goneIds) {
    if (!goneIds.size) return;
    const kept = [];
    instances.forEach((i, n) => { if (!goneIds.has(i.id)) kept.push(n); });
    const to = new Map(kept.map((old, n) => [old, n]));
    const pick = (list) => (list && list.length ? kept.map((old) => list[old]) : list);
    checked = {
      ...checked,
      problems: checked.problems
        .filter((q) => q.instances.every((n) => to.has(n)))
        .map((q) => ({ ...q, instances: q.instances.map((n) => to.get(n)) })),
      bounds: pick(checked.bounds),
      heights: pick(checked.heights),
      shapes: pick(checked.shapes),
      fits: new Map([...checked.fits].filter(([n]) => to.has(n)).map(([n, fit]) => [to.get(n), fit])),
    };
    instances = kept.map((n) => instances[n]);
    for (const id of goneIds) { parked.delete(id); movedAt.delete(id); }
    selected = selected.filter((id) => !goneIds.has(id));
    // a check in flight answers about the list before: it is not taken (runCheck) but asked again
    drops += 1;
    version += 1;
    changed();
  }

  // ---- the placement check, after every change; during a drag, the latest positions only
  function recheck() {
    changed();
    version += 1;
    if (!checking) checking = track(runCheck().finally(() => { checking = null; }));
    return checking;
  }

  // The printer type or a setting changed: the instances are checked again, which tells the step at
  // its end; an empty plate has nothing to check, but its size and spacing are shown all the same.
  function recheckOrTell() {
    if (instances.length) recheck();
    else tell();
  }

  // An answer about an instance list from before a removal names instances by their old numbers:
  // it is never taken, and the check is asked again about the instances left.
  const outdated = (cut) => drops !== cut;
  // An answer about a plate that is no longer the plate is never taken, whatever the order: one
  // naming a part removed since (its instances forgotten in turn, after this) stops here, and the
  // removal checks the plate again; one asked before a new plate was begun is asked again.
  function stale(plateId) {
    if (instances.some((i) => !listedKeys().has(i.part))) throw superseded();
    return store.get().plateId !== plateId;
  }
  async function runCheck() {
    for (;;) {
      const at = version;
      const cut = drops;
      const plateId = store.get().plateId;
      const message = askAbout();
      const angles = instances.map((i) => wholeAngle(i.angle));
      if (!message.printer || instances.length === 0) {
        checked = { problems: [], bounds: [], heights: [], shapes: [], fits: new Map(), at };
      } else {
        const answer = await ask(geometry.check(message));
        if (outdated(cut) || stale(plateId)) continue;
        // each outline as the instance lies at its own angle 0: the answer's is at the contract's
        // angle 0, which differs from the instance's by any quarter turn the lay was made of
        const shapes = answer.shapes.map((s, n) => turnedOutline(s, message.plateConfiguration.instances[n].angle - angles[n]));
        const result = { ...answer, shapes };
        // what each instance that fits nowhere on the plate as it is turned would need: whether
        // some turn fits it. One too long for the plate never fits at its own angle; on a printer
        // that keeps a corner clear the worker says whether another does
        const fits = new Map();
        for (const problem of result.problems) {
          if (problem.rule !== 'off_plate') continue;
          const i = problem.instances[0];
          if (!tooLong(problem.size, message.printer) && !message.printer.keep_clear) continue;
          const fit = await ask(geometry.fit(message, i));
          if (fit.fits && fit.angle === message.plateConfiguration.instances[i].angle) continue;
          fits.set(i, { turns: fit.fits });
        }
        if (outdated(cut) || stale(plateId)) continue;
        checked = { ...result, fits, at };
      }
      unchecked = null;
      if (version === at) break;
    }
    publish();
  }

  const frameOf = (p) => [p.max[0] - p.min[0] - 2 * MARGIN_MM, p.max[1] - p.min[1] - 2 * MARGIN_MM];
  function tooLong(size, p) {
    const [w, d] = frameOf(p);
    return size[0] > w + 1e-6 || size[1] > d + 1e-6;
  }
  // Wholly to the right of the plate, where the wizard puts an instance it finds no spot for.
  const rightOfPlate = (n) => Boolean(checked.bounds[n] && printer() && checked.bounds[n][0] > printer().max[0]);
  // Wholly off the plate, past any of its edges: no part of the footprint's box over it.
  const whollyOffPlate = (n) => {
    const b = checked.bounds[n], p = printer();
    return Boolean(b && p && (b[0] > p.max[0] || b[2] < p.min[0] || b[1] > p.max[1] || b[3] < p.min[1]));
  };
  // Beside the plate: put there by the wizard (Arrange, a lay-down, a part joining the plate, or
  // a page opened again) and not moved by the user since. One the user drags there is across
  // the plate's right edge, like one dragged off any other edge.
  const besideIndex = (n) => Boolean(instances[n] && parked.has(instances[n].id) && rightOfPlate(n));
  // Marks those of `list` the worker left beside the plate (`left(instance, k)`), and unmarks
  // the others.
  function markParked(list, left) {
    list.forEach((instance, k) => { if (left(instance, k)) parked.add(instance.id); else parked.delete(instance.id); });
  }
  const besideId = (id) => besideIndex(instances.findIndex((i) => i.id === id));

  // A note about instances beside the plate (Arrange's, a lay-down's) counts and names only
  // those of its `waiting` still waiting there: one the user has moved since is the user's and
  // has its own message. The note goes when none still waits. Other notes are shown as written.
  function shownNote(key) {
    const note = notes[key];
    if (!note || !note.waiting) return note;
    const still = note.waiting.filter(besideId);
    if (!still.length) { notes[key] = null; return null; }
    const { waiting, say, ...rest } = note;
    return { ...rest, ...say(still), instances: still };
  }

  // ---- the messages, from the check and the notes
  function problemMessages() {
    const p = printer();
    const list = labels();
    const out = [];
    if (!p || checked.at < 0) return out;
    const covered = new Set(shownNotes().flatMap((note) => (note.beside ? note.instances : [])));
    for (const problem of checked.problems) {
      const [n] = problem.instances;
      const instance = instances[n];
      if (!instance) continue;
      const units = instance.part.split('.')[1];
      if (problem.rule === 'off_plate') {
        const turns = Boolean(checked.fits.get(n)?.turns);
        if (tooLong(problem.size, p) || checked.fits.has(n)) {
          const [w, d] = frameOf(p);
          const way = problem.size[0] > w + 1e-6 ? 'x' : 'y';
          const words = !tooLong(problem.size, p) ? W.OVER_CORNER(list[n], turns) : W.TOO_LONG(list[n], way, way === 'x' ? problem.size[0] : problem.size[1], units, way === 'x' ? w : d, !besideIndex(n), turns);
          out.push({ kind: 'error', ...words, instances: [instance.id], action: turns ? { label: W.TURN_TO_FIT, run: () => turnToFit([instance.id]) } : null });
        } else if (besideIndex(n)) {
          if (covered.has(instance.id)) continue;
          out.push({ kind: 'error', ...W.WAITS_BESIDE(list[n]), instances: [instance.id], action: { label: W.ARRANGE, run: () => arrange() } });
        } else {
          const words = problem.edges.length ? W.OFF_PLATE(list[n], problem.edges) : W.NEAR_CORNER(list[n]);
          out.push({ kind: 'error', ...words, instances: [instance.id], action: { label: W.ARRANGE, run: () => arrange() } });
        }
      } else if (problem.rule === 'too_tall') {
        out.push({ kind: 'error', ...W.TOO_TALL(list[n], problem.height, units, problem.limit, problem.raft), instances: [instance.id], action: { label: W.AUTO_ORIENT, run: (how) => autoOrient([instance.id], how) } });
      }
    }
    const close = checked.problems.filter((q) => q.rule === 'too_close'
      && !besideIndex(q.instances[0]) && !besideIndex(q.instances[1]));
    if (close.length === 1) {
      const [a, b] = close[0].instances;
      out.push({ kind: 'error', ...W.TOO_CLOSE_TWO(list[a], list[b], close[0].distance, close[0].need, ...roomOf(close[0].need)), instances: [instances[a].id, instances[b].id], action: { label: W.ARRANGE, run: () => arrange() } });
    } else if (close.length > 1) {
      const ids = [...new Set(close.flatMap((q) => q.instances))].sort((x, y) => x - y).map((n) => instances[n].id);
      const need = Math.max(...close.map((q) => q.need));
      out.push({ kind: 'error', ...W.TOO_CLOSE_MANY(ids.length, need, ...roomOf(need)), instances: ids, action: { label: W.ARRANGE, run: () => arrange() } });
    }
    return out;
  }

  // What asks for a distance between instances: [supports, a raft].
  const roomOf = (need) => [need === SPACING_SUPPORTS_MM, need === SPACING_RAFT_MM];

  function besideCount() {
    return instances.filter((_, n) => besideIndex(n)).length;
  }

  // Everything the step draws, from one state.
  function model() {
    // before the stored plate is taken up the model follows the store's word that it waits
    if (!loaded) return workOut();
    if (cached && cached.revision === revision) return cached.value;
    const value = workOut();
    cached = { revision, value };
    return value;
  }

  // The plate's target gone before a slice (several printers): grey, under the view, until the
  // target is chosen again or another plate is begun (plate-target.js clears `targetGone`).
  function targetNote() {
    const { plate } = store.get();
    if (!plate.targetGone) return null;
    const ctx = contextOf(store.get());
    return { kind: 'info', what: goneSentence(plate.targetGone, targetLabel(plate.target, ctx)), actions: [], instances: [] };
  }

  // Laid out for a printer chosen on the Send step (several printers' details, "Lay out for"): the
  // line with Go back to the printer before, which restores it, its configuration and its nozzle
  // chosen (the centre
  // move then puts every instance back where it was measured from the plate's centre). The Send
  // step keeps `laidOutFor` in the store's plate until a sliced file is made for the plate.
  function laidOutNote() {
    const { laidOutFor } = store.get().plate;
    if (!laidOutFor) return null;
    const back = () => store.set({ group: laidOutFor.from.group, plate: { target: laidOutFor.from.target, nozzle: laidOutFor.from.nozzle, nozzlePreselected: laidOutFor.from.nozzlePreselected === true, buildPlate: laidOutFor.from.buildPlate, buildPlateFor: laidOutFor.from.buildPlateFor, laidOutFor: null, targetGone: null } });
    return { kind: 'info', what: LAID_OUT_FOR(laidOutFor.name), actions: [{ label: GO_BACK_TO(laidOutFor.fromName), run: back }], instances: [] };
  }

  function shownNotes() {
    return [targetNote(), laidOutNote(), notes.slice, shownNote('lay'), shownNote('arrange')].filter(Boolean);
  }

  // Whether the plate's instances wait for their first check: the stored plate's, from the
  // opening (which says so in the store, before the instances are taken up) until a check of
  // them answers, or fails (`unchecked`). Meanwhile the step says nothing about them but that it
  // is checking, and holds Next.
  const waiting = () => (loaded ? instances.length > 0 && checked.at < 0 && !unchecked : Boolean(store.get().layoutChecking));

  function workOut() {
    if (waiting()) {
      return {
        ready: false, checking: true,
        instances: instances.map((i, n) => ({ ...i, label: '', beside: false, bounds: null, height: null, shape: null })),
        selected: selected.slice(), marked: new Set(),
        status: { ok: false, checking: true, first: W.CHECKING },
        notes: [], problems: [], selection: { text: '' }, link: null,
        figures: printer() ? workFigures() : '', printer: printer(), holds: null,
      };
    }
    if (unchecked) {
      return {
        ...workChecked(), checking: false,
        status: { ok: false, first: unchecked.message, more: unchecked.remedy ?? '' },
        holds: unchecked.message,
      };
    }
    return workChecked();
  }

  function workFigures() {
    const p = printer();
    // the sizes only: the printer and the nozzle are in the summary (several printers)
    return LAYOUT_SIZES(p.max[0] - p.min[0], p.max[1] - p.min[1], p.height, spacingNow());
  }

  function workChecked() {
    const p = printer();
    const problems = problemMessages();
    const beside = besideCount();
    const noted = shownNotes();
    // An instance beside the plate that only a note accounts for still holds Next.
    const holdsByNote = beside > 0 && problems.every((m) => !m.instances.some(besideId));
    const lines = problems.length + (holdsByNote && noted.some((n) => n.beside) ? 1 : 0);
    let status;
    if (problems.length) {
      status = { ok: false, first: problems[0].what, more: lines > 1 ? W.MORE(lines - 1) : W.FIX };
    } else if (holdsByNote) {
      status = { ok: false, first: W.DO_NOT_FIT(beside), more: W.FIX };
    } else if (instances.length) {
      status = { ok: true, first: W.ALL_FIT(instances.length, labels()[0]) };
    } else {
      status = { ok: true, first: W.NO_INSTANCES };
    }
    const marked = new Set(problems.flatMap((m) => m.instances));
    for (let n = 0; n < instances.length; n++) if (besideIndex(n)) marked.add(instances[n].id);
    const names = labels();
    return {
      ready: Boolean(p) && loaded,
      checking: false,
      instances: instances.map((i, n) => ({ ...i, label: names[n], beside: Boolean(besideIndex(n)), bounds: checked.bounds[n] || null, height: checked.heights[n] ?? null, shape: checked.shapes[n] || null })),
      selected: selected.slice(),
      marked,
      status,
      notes: noted,
      problems,
      selection: selectionLine(),
      link: selectionLink(),
      figures: p ? workFigures() : '',
      printer: p,
      holds: problems.length ? problems[0].what : (holdsByNote ? W.DO_NOT_FIT(beside) : null),
    };
  }

  function selectionLine() {
    const list = labels();
    const sel = selected.map(byId).filter(Boolean);
    if (sel.length === 0) {
      // Beside the plate is where the wizard put an instance; one the user dragged wholly off
      // the plate is on it no longer and is counted in neither (its own message names it).
      const beside = besideCount();
      const off = instances.filter((_, n) => !besideIndex(n) && whollyOffPlate(n)).length;
      return { text: W.ON_PLATE(instances.length - beside - off, beside) };
    }
    if (sel.length === 1) {
      const n = instances.indexOf(sel[0]);
      const b = checked.bounds[n];
      const h = checked.heights[n];
      const units = sel[0].part.split('.')[1];
      return { strong: list[n], text: b && h !== undefined ? W.FOOTPRINT([b[2] - b[0], b[3] - b[1]], h, units) : '' };
    }
    return { strong: W.TOGETHER(sel.length), text: W.TOGETHER_REST };
  }

  // "Put back as modelled" when laid differently from the model; "Lay it the best way" when it
  // lies as modelled and that is not its best way; nothing when it lies as modelled and that is
  // its best way. Only for instances of one part. Like a lay on a face, it changes every instance
  // of the part, or with `{only: true}` (Alt held) the selected ones alone; `tip` says so when
  // the part has instances outside the selection.
  function selectionLink() {
    const sel = selected.map(byId).filter(Boolean);
    if (!sel.length || sel.some((i) => i.part !== sel[0].part)) return null;
    const best = info.get(sel[0].part)?.best;
    const modelled = sel.every((i) => sameFace(downOf(i.lay), DOWN));
    const ids = sel.map((i) => i.id);
    const tip = instances.some((i) => i.part === sel[0].part && !ids.includes(i.id)) ? W.LINK_TIP : '';
    if (!modelled) return { label: W.PUT_BACK, tip, run: (how) => layAs(ids, () => DOWN, how) };
    if (best && !sameFace(best.normal, DOWN)) return { label: W.LAY_BEST, tip, run: (how) => layAs(ids, (i) => info.get(i.part).best.normal, how) };
    return null;
  }

  function publish() {
    changed();
    const m = model();
    // What holds Next is the plate's as it is now, on whatever step the user is: a plate left
    // with no instance holds nothing, never a message about instances that are gone.
    store.set({ layoutProblem: m.holds, layoutChecking: m.checking });
    tell();
  }

  function persist() {
    return storage.update({ instances: instances.map(stored) });
  }

  // ---- the instances follow the parts
  function newInstance(key, best) {
    return { id: nextId++, part: key, lay: best.lay.slice(), angle: 0, x: 0, y: 0 };
  }

  // How an arriving instance of a part lies (the orchestrator's ruling on item 30): on the face
  // every instance of the part already on the plate has down, when they all agree, laid there
  // from the part's best way as a lay on a face lays it; otherwise, or with no instance yet, the
  // part's best way. A part removed and added again has no instance left, so it arrives fresh.
  function arrivingLay(key, best) {
    const existing = instances.filter((i) => i.part === key);
    if (!existing.length) return best.lay;
    const down = downOf(existing[0].lay);
    if (!existing.every((i) => sameFace(downOf(i.lay), down))) return best.lay;
    return sameFace(downOf(best.lay), down) ? best.lay : layOnFace(best.lay, down);
  }

  async function join() {
    const present = rows();
    const keys = new Set(present.map((r) => r.key));
    // the instances of a part no longer listed, and those past a lowered quantity, the last first
    const goneIds = new Set(instances.filter((i) => !keys.has(i.part)).map((i) => i.id));
    for (const row of present) {
      const have = instances.filter((i) => i.part === row.key);
      const want = Math.min(row.quantity, MAX_INSTANCES);
      for (let k = have.length - 1; k >= want; k--) goneIds.add(have[k].id);
    }
    const changed = goneIds.size > 0;
    dropInstances(goneIds);
    const fresh = [];
    for (const row of present) {
      const have = instances.filter((i) => i.part === row.key).length;
      const want = Math.min(row.quantity, MAX_INSTANCES);
      // every part on the plate has its best way known, those of a page opened again included,
      // whose stored instances already make up the quantity: Auto-orient, Arrange's offer and
      // the selection's link read it
      if (want === 0) continue;
      const { best } = await partInfo(row.key);
      const lay = arrivingLay(row.key, best);
      for (let k = have; k < want; k++) fresh.push(newInstance(row.key, { lay }));
    }
    selected = selected.filter((id) => byId(id));
    if (fresh.length === 0) {
      if (changed) await persist();
      // a page opened again has its stored instances checked before it says they fit
      if (changed || checked.at < 0) await recheck();
      return;
    }
    const laidOut = instances.length > 0;
    // a part that arrives too long for the plate as it lies is turned to fit before it is first
    // arranged; one turn for each part, all its instances lying alike
    const turnFor = new Map();
    for (const instance of fresh) {
      if (!turnFor.has(instance.part)) {
        const message = askAbout([instance]);
        const sent = message.plateConfiguration.instances[0];
        turnFor.set(instance.part, message.printer ? fitAngle(instance, await ask(geometry.fit(message, 0)), sent) : 0);
      }
      instance.angle = turnFor.get(instance.part);
    }
    if (!laidOut) {
      instances = fresh;
      await arrangeAll();
    } else {
      await recheck();
      const middle = middleOfPlaced();
      for (const instance of fresh) {
        instances.push({ ...instance, x: middle[0], y: middle[1] });
        const last = instances.length - 1;
        const message = askAbout();
        const since = moves;
        const outcome = await ask(geometry.settle(message, last));
        if (movedSince(instances[last].id, since)) continue;
        instances[last] = fromAnswer(instances[last], outcome.instance, message.plateConfiguration.instances[last]);
        markParked([instances[last]], () => outcome.how === 'beside');
      }
      await recheck();
    }
    await persist();
    // told again once stored: the Preview step reads the stored instances to know whether the
    // plate is still the sliced plate
    tell();
  }

  function middleOfPlaced() {
    const p = printer();
    const boxes = checked.bounds.filter((b, n) => b && !rightOfPlate(n));
    if (!boxes.length) return p ? [(p.min[0] + p.max[0]) / 2, (p.min[1] + p.max[1]) / 2] : [170, 160];
    const x0 = Math.min(...boxes.map((b) => b[0])), x1 = Math.max(...boxes.map((b) => b[2]));
    const y0 = Math.min(...boxes.map((b) => b[1])), y1 = Math.max(...boxes.map((b) => b[3]));
    return [(x0 + x1) / 2, (y0 + y1) / 2];
  }

  // ---- Arrange and what offers it
  // `since`: the user's last move when Arrange was asked for. An instance moved after it stays
  // where the user put it, the others take the places Arrange found, and the placement check says
  // what is then wrong.
  async function arrangeAll({ since = moves } = {}) {
    if (!printer() || instances.length === 0) return null;
    const message = askAbout();
    const result = await ask(geometry.arrange(message));
    const own = instances.map((i) => movedSince(i.id, since));
    instances = instances.map((i, n) => (own[n] ? i : fromAnswer(i, result.plateConfiguration.instances[n], message.plateConfiguration.instances[n])));
    markParked(instances, (i, n) => (own[n] ? parked.has(i.id) : !result.placed[n]));
    await recheck();
    // Those left beside the plate, less any too long for it as it is turned, which have their
    // own message: Arrange's message counts the others.
    const left = result.placed.map((ok, n) => (ok || own[n] ? -1 : n)).filter((n) => n >= 0);
    const long = left.filter((n) => checked.fits.has(n));
    const waiting = left.length - long.length;
    const placed = result.placed.filter((ok, n) => ok && !own[n]).length;
    if (waiting > 0) {
      const offer = await bestWayOffer(waiting);
      // the offer is worked out once, as Arrange left the plate; the count follows those still waiting
      notes.arrange = {
        kind: 'error', beside: true,
        todo: offer ? W.ARRANGE_PARTIAL_OFFER(offer.changed, offer.parked === 0) : W.ARRANGE_PARTIAL_TODO,
        actions: [
          ...(offer ? [{ label: W.LAY_THEM_BEST(offer.parked === 0, waiting - offer.parked), run: () => layAllBestWay() }] : []),
          { label: W.BACK_TO_PARTS, run: () => store.set({ step: 'parts' }) },
        ],
        waiting: left.filter((n) => !checked.fits.has(n)).map((n) => instances[n].id),
        say: (still) => ({ what: W.ARRANGE_PARTIAL(placed, still.length) }),
      };
    } else {
      notes.arrange = null;
    }
    // `all`: every instance stands where Arrange put it, so its green note is true
    return { placed, parked: waiting, all: !instances.some((i) => movedSince(i.id, since)) };
  }

  // Whether laying every instance that does not lie its best way the best way (turned to fit
  // if need be) would leave fewer beside the plate: {changed, parked}, or null.
  async function bestWayOffer(parked) {
    const notBest = instances.filter((i) => !sameFace(downOf(i.lay), info.get(i.part).best.normal));
    if (!notBest.length) return null;
    const trial = await bestLaid(instances, new Set(notBest.map((i) => i.id)));
    const result = await ask(geometry.arrange(askAbout(trial)));
    const left = result.placed.filter((ok) => !ok).length;
    return left < parked ? { changed: notBest.length, parked: left } : null;
  }

  // The instances with those in `ids` laid their best way, keeping their turn about the
  // vertical, then turned to fit the plate when that leaves them too long for it.
  async function bestLaid(list, ids) {
    const out = list.map((i) => (ids.has(i.id) ? { ...i, lay: layOnFace(i.lay, info.get(i.part).best.normal) } : { ...i }));
    for (let n = 0; n < out.length; n++) {
      if (!ids.has(out[n].id)) continue;
      const message = askAbout(out);
      out[n].angle = fitAngle(out[n], await ask(geometry.fit(message, n)), message.plateConfiguration.instances[n]);
    }
    return out;
  }

  // ---- laying instances another way, and what follows
  // The other instances of the parts of `list`: those a lay or Auto-orient of `list` carries to
  // (the owner's review, item 30: every instance of a part has the same face down).
  function othersOfParts(list) {
    const keys = new Set(list.map((i) => i.part));
    const own = new Set(list.map((i) => i.id));
    return instances.filter((i) => keys.has(i.part) && !own.has(i.id));
  }

  // Lays each of `ids` with the face `normalOf(instance)` (in its part's coordinates) down,
  // keeping its turn about the vertical, then finds each a free spot if it needs one. Unless
  // `only` (Alt held), every other instance of the same parts is laid on the same face, where it
  // stands and keeping its own turn, and is not moved: the placement check that follows marks
  // any then too close or off the plate. Laying down never moves another instance.
  function layAs(ids, normalOf, { only = false } = {}) {
    const since = moves;
    return inTurn(async () => {
      const list = ids.map(byId).filter(Boolean);
      const changed = [];
      const faceOf = new Map();
      for (const instance of list) {
        const normal = normalOf(instance);
        if (!faceOf.has(instance.part)) faceOf.set(instance.part, normal);
        if (sameFace(downOf(instance.lay), normal)) continue;
        instance.lay = layOnFace(instance.lay, normal);
        changed.push(instance);
      }
      const carried = [];
      if (!only) {
        for (const other of othersOfParts(list)) {
          const normal = faceOf.get(other.part);
          if (sameFace(downOf(other.lay), normal)) continue;
          other.lay = layOnFace(other.lay, normal);
          carried.push(other);
        }
      }
      if (!changed.length && !carried.length) { notes.lay = null; publish(); return; }
      await afterLay(changed, carried, since);
    });
  }

  // The instances a lay carried to that wait beside the plate are laid the new way and wait there
  // still: turned to fit the plate when they are now too long for it as they are turned, and
  // kept wholly to its right, so that the next Arrange places them lying the new way. Nothing is
  // put on the plate by itself.
  async function keepWaiting(carried) {
    const waiting = carried.filter((i) => parked.has(i.id));
    for (const instance of waiting) {
      const n = instances.indexOf(instance);
      const message = askAbout();
      instance.angle = fitAngle(instance, await ask(geometry.fit(message, n)), message.plateConfiguration.instances[n]);
    }
    await besideStill(waiting);
  }
  // Those of `list` waiting beside the plate that their new lay has brought across its right
  // edge are moved right until they are wholly beside it again. Asked of the worker apart from
  // the placement check, which is not told: a check run now would see them across the edge for a
  // moment, and the messages that count the instances waiting would let them go.
  async function besideStill(list) {
    const p = printer();
    const waiting = list.filter((i) => parked.has(i.id));
    if (!waiting.length || !p) return;
    const { bounds } = await ask(geometry.check(askAbout()));
    for (const instance of waiting) {
      const b = bounds[instances.indexOf(instance)];
      if (b && b[0] <= p.max[0]) instance.x += p.max[0] + BESIDE_GAP_MM - b[0];
    }
  }

  async function afterLay(changed, carried, since) {
    await keepWaiting(carried);
    const outcomes = [];
    for (const instance of changed) {
      const n = instances.indexOf(instance);
      const message = askAbout();
      const outcome = await ask(geometry.settle(message, n));
      if (movedSince(instance.id, since)) { outcomes.push('moved_by_user'); continue; }
      instances[n] = fromAnswer(instance, outcome.instance, message.plateConfiguration.instances[n]);
      markParked([instances[n]], () => outcome.how === 'beside');
      outcomes.push(outcome.how);
    }
    const label = changed.length ? labels()[instances.findIndex((i) => i.id === changed[0].id)] : null;
    const parked = outcomes.filter((h) => h === 'beside').length;
    const moved = outcomes.filter((h) => h === 'moved' || h === 'turned').length;
    if (parked) {
      const nameOf = (id) => labels()[instances.findIndex((i) => i.id === id)];
      notes.lay = {
        kind: 'warn', beside: true, actions: [],
        waiting: changed.filter((_, k) => outcomes[k] === 'beside').map((i) => i.id),
        say: (still) => ({ what: still.length === 1 ? W.BESIDE_ONE(nameOf(still[0])) : W.BESIDE_MANY(still.length), todo: W.BESIDE_TODO(still.length) }),
      };
    } else if (moved) {
      notes.lay = { kind: 'ok', what: changed.length === 1 ? W.MOVED_ONE(label) : W.MOVED_MANY(moved), actions: [], instances: changed.map((i) => i.id) };
    } else {
      notes.lay = null;
    }
    await persist();
    await recheck();
  }

  // Auto-orient: the selected instances and every other instance of their parts (only the
  // selected ones with `only`, Alt held), or every instance when none is selected, laid their
  // best way; one then too long for the plate is turned to fit. Only with nothing selected, or
  // with Alt held, and the plate then breaking a rule other than the height, is it arranged
  // again, saying so; with a selection and no Alt nothing moves by itself, whether or not other
  // instances changed, and the check marks any instance then too close or off the plate.
  function autoOrient(ids = selected, { only = false } = {}) {
    const since = moves;
    return inTurn(async () => {
      const asked = (ids.length ? ids : instances.map((i) => i.id)).map(byId).filter(Boolean);
      const chosen = new Set(asked.map((i) => i.id));
      if (!only) for (const other of othersOfParts(asked)) chosen.add(other.id);
      const changing = new Set(instances.filter((i) => chosen.has(i.id) && !sameFace(downOf(i.lay), info.get(i.part).best.normal)).map((i) => i.id));
      if (!changing.size) { notes.lay = null; publish(); return; }
      // a lay that carries (a selection, no Alt) arranges nothing (the owner's fourth answer)
      const carries = ids.length > 0 && !only;
      instances = keepMoved(since, await bestLaid(instances, changing));
      if (carries) await besideStill(instances.filter((i) => changing.has(i.id)));
      await recheck();
      const crowded = !carries && checked.problems.some((p) => p.rule !== 'too_tall');
      notes.lay = null;
      if (crowded) {
        const result = await arrangeAll({ since });
        if (result?.all) notes.lay = { kind: 'ok', what: W.ARRANGED_AGAIN, actions: [], instances: [] };
      }
      await persist();
      await recheck();
    });
  }

  function arrange() {
    const since = moves;
    return inTurn(async () => {
      const result = await arrangeAll({ since });
      if (!result) return;
      notes.lay = result.parked === 0 && result.all ? { kind: 'ok', what: W.ARRANGED(result.placed), actions: [], instances: [] } : null;
      await persist();
      publish();
    });
  }

  // Turn it to fit: each instance turned as on arrival, then the plate arranged again.
  function turnToFit(ids) {
    const since = moves;
    return inTurn(async () => {
      const list = ids.map(byId).filter(Boolean);
      for (const instance of list) {
        const n = instances.indexOf(instance);
        const message = askAbout();
        instance.angle = fitAngle(instance, await ask(geometry.fit(message, n)), message.plateConfiguration.instances[n]);
      }
      const result = await arrangeAll({ since });
      const label = labels()[instances.findIndex((i) => i.id === list[0].id)];
      notes.lay = result && result.parked === 0 && result.all
        ? { kind: 'ok', what: W.TURNED_AND_ARRANGED(list.length === 1 ? label : W.INSTANCES(list.length), result.placed), actions: [], instances: [] } : null;
      await persist();
      publish();
    });
  }

  // "Lay them the best way: all fit": done afresh on the plate as it is now.
  function layAllBestWay() {
    const since = moves;
    return inTurn(async () => {
      const notBest = new Set(instances.filter((i) => !sameFace(downOf(i.lay), info.get(i.part).best.normal)).map((i) => i.id));
      instances = keepMoved(since, await bestLaid(instances, notBest));
      const result = await arrangeAll({ since });
      if (result) notes.lay = !result.all ? null : { kind: 'ok', what: W.LAID_BEST_AND_ARRANGED(notBest.size, result.placed, result.parked === 0), actions: [], instances: [] };
      await persist();
      publish();
    });
  }

  // ---- the selection
  function select(id, how = 'only') {
    if (how === 'none') selected = [];
    else if (how === 'all') selected = instances.map((i) => i.id);
    else if (how === 'toggle') selected = selected.includes(id) ? selected.filter((s) => s !== id) : [...selected, id];
    else if (how === 'set') selected = id.filter((s) => byId(s));
    else selected = byId(id) ? [id] : [];
    tell();
  }

  // ---- moving and turning, live during a drag; the end of a drag keeps it and checks it
  // `list` is [{id, x, y}]: where each instance's footprint centre is now.
  function place(list) {
    moves += 1;
    for (const m of list) {
      const instance = byId(m.id);
      // the view sends only numbers; a move that is not one is not taken
      if (!instance || !finite(m.x) || !finite(m.y) || (m.angle !== undefined && !finite(m.angle))) continue;
      // the user has moved it: no longer the wizard's to account for. A turn in place (its
      // footprint's centre within 0.01 mm of where it was) is not a move: Arrange's or a
      // lay-down's message still counts it while it stays wholly beside the plate
      if (Math.hypot(m.x - instance.x, m.y - instance.y) >= IN_PLACE_MM) parked.delete(instance.id);
      movedAt.set(m.id, moves);
      instance.x = m.x;
      instance.y = m.y;
      if (m.angle !== undefined) instance.angle = m.angle;
    }
    // a green note of what the wizard did ("Arranged 16 instances.") goes at the user's first move
    // or turn: from then on the plate is the user's, and the note would stand beside a problem
    // the user may be making
    if (notes.lay && notes.lay.kind === 'ok') notes.lay = null;
    recheck();
    tell();
  }

  // The end of a drag: each angle kept to a whole degree, the form the plate configuration
  // takes, the placement check run on that kept angle, and the instances stored.
  function endDrag() {
    return inTurn(async () => {
      for (const instance of instances) instance.angle = wholeAngle(instance.angle);
      await persist();
      await recheck();
    });
  }

  // A lay-down on a patch or a flat face: `normal` in the part's own coordinates. Every instance
  // of the part is laid on that face, or with `{only: true}` (Alt held) the instance alone.
  function layOnNormal(id, normal, how) {
    selected = [id];
    return layAs([id], () => normal, how);
  }

  // ---- the step entered and left
  store.subscribe((state, before) => {
    // Before the stored plate's instances are taken up (resume) there is nothing to join: the
    // opening sets the stored step before resume runs, and a join then would check an empty
    // plate, a check that would stand for the stored instances once they came. Resume joins them
    // itself when the page opens on the Layout step.
    if (state.step === 'layout' && before.step !== 'layout' && loaded) track(inTurn(join));
    if (before.step === 'layout' && state.step !== 'layout') {
      // a message about a move, and "Arranged 16 instances.", goes when the user leaves the step,
      // and so does the Preview step's line that the plate was not sliced
      notes.lay = null;
      notes.slice = null;
      tell();
    }
    // another printer type or nozzle: every instance keeps where it was measured from the plate's
    // centre, and the plate is drawn and checked again (several printers)
    const from = printerOf(before);
    const to = printerOf(state);
    if (loaded && from && to && instances.length) {
      const dx = (to.min[0] + to.max[0]) / 2 - (from.min[0] + from.max[0]) / 2;
      const dy = (to.min[1] + to.max[1]) / 2 - (from.min[1] + from.max[1]) / 2;
      if (dx !== 0 || dy !== 0) track(inTurn(() => centreMove(dx, dy)));
    }
    if (state.plate.filament !== before.plate.filament || state.plate.profile !== before.plate.profile
      || state.configuration !== before.configuration || state.settingsTable !== before.settingsTable || state.printer !== before.printer) {
      recheckOrTell();
    }
    if (state.plate.targetGone !== before.plate.targetGone || state.plate.target !== before.plate.target
      || state.plate.laidOutFor !== before.plate.laidOutFor) tell();
  });
  // The Send step's fit (several printers' details, "Fit"): the plate's instances, each moved by
  // the difference of the two plates' centres, checked by the placement check against another
  // printer type's plate (`entry`, the table's catalog entry); {outside, total}, `outside` the
  // instances any broken rule names. Nothing moves and nothing is stored.
  async function fitOn(entry) {
    const from = printer();
    const to = overRaft(printerOf({ printer: entry }), liftOn(entry));
    const total = instances.length;
    if (!from || !to || !total) return { outside: 0, total };
    const dx = (to.min[0] + to.max[0]) / 2 - (from.min[0] + from.max[0]) / 2;
    const dy = (to.min[1] + to.max[1]) / 2 - (from.min[1] + from.max[1]) / 2;
    const moved = instances.map((i) => ({ ...i, x: i.x + dx, y: i.y + dy }));
    const listed = listedKeys();
    if (moved.some((i) => !listed.has(i.part))) throw superseded();
    const answer = await ask(geometry.check(plateMessage(moved, to, entry)));
    return { outside: new Set(answer.problems.flatMap((q) => q.instances)).size, total };
  }
  async function centreMove(dx, dy) {
    instances = instances.map((i) => ({ ...i, x: i.x + dx, y: i.y + dy }));
    version += 1;
    publish();
    await persist();
    await recheck();
  }
  // A part taken off the Parts step (removed, or every part by Remove all parts) is forgotten whatever
  // step the user is on: its instances, their turn, lie and place, in memory and in the stored
  // plate, so that the same part added again arrives as one never seen before. A part still
  // listed, arriving or not, keeps its instances. It runs in turn, as every other change of the
  // instances does: a join still placing new instances finishes first, and then the removed
  // part's instances, those it just placed included, are forgotten.
  async function forgetRemoved() {
    const listed = new Set(parts.rows().map((r) => r.key));
    for (const key of [...info.keys()]) if (!listed.has(key)) info.delete(key);
    const gone = instances.filter((i) => !listed.has(i.part));
    if (!gone.length) return;
    dropInstances(new Set(gone.map((i) => i.id)));
    // published, so that what holds Next is that of the instances left from the first telling
    publish();
    await persist();
    await recheck();
  }
  parts.subscribe(() => {
    if (!loaded) return;
    track(inTurn(forgetRemoved));
    if (on()) track(inTurn(join));
  });

  return {
    model,
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
    // Takes up the stored plate's instances when the page opens, before the parts have arrived;
    // they are matched to the parts when the Layout step is shown.
    resume() {
      const kept = (storage.plate().instances || []).filter(usableStored);
      instances = kept.map((i) => ({ id: nextId++, ...stored(i) }));
      // the stored plate keeps no mark of who put an instance where it is: one found wholly to
      // the right of the plate is taken to be waiting beside it
      for (const instance of instances) parked.add(instance.id);
      loaded = true;
      // Nothing was checked before this (no check is asked before `loaded`), so the stored
      // instances are unchecked: the step says it is checking and holds Next until their check
      // answers. They are told to the view at once, drawn while the check runs. On the Layout
      // step they are joined to the parts, which checks them; on another step the instances of
      // a part gone while the page was closed are forgotten and the rest checked, so the wait
      // ends there too.
      publish();
      track(inTurn(on() ? join : async () => { await forgetRemoved(); if (checked.at < 0) await recheck(); }));
    },
    // The instances made to follow the parts' quantities from whatever step the user is on, as
    // showing the step does: the Preview step asks it before it reads the plate, so that a tab
    // click from the Parts step past the Layout step slices the plate as its quantities stand.
    // Resolves once they are joined and stored.
    catchUp() { return loaded ? track(inTurn(join)) : Promise.resolve(); },
    // The settings changed (supports or a raft on or off): the spacing and the printable height
    // follow, and nothing moves.
    settingsChanged() { recheckOrTell(); },
    fitOn,
    // The Preview step did not slice the plate (Turn on Supports and slice again found it too close
    // together): its line, grey, above the step's usual messages until the user leaves the step.
    notSliced(text) { notes.slice = { kind: 'info', what: text, actions: [], instances: [] }; tell(); },
    select,
    selectAll: () => select(null, 'all'),
    clearSelection: () => select(null, 'none'),
    place,
    endDrag,
    layOnNormal,
    autoOrient: (ids, how) => autoOrient(ids ?? selected, how),
    arrange,
    turnToFit,
    layAllBestWay,
    patches: (id) => {
      const i = byId(id);
      return i ? patchesOf(i.part).catch((err) => { if (err.superseded) return []; throw err; }) : Promise.resolve([]);
    },
    plateAngle: (id) => { const i = byId(id); return i ? plateAngle(i) : 0; },
    // The last check's answer, with its amounts: {problems, bounds}, in the order of the model's
    // instances, as geometry/placement.js gives them (the plate engine's, which says them as figures).
    checked: () => ({ problems: checked.problems, bounds: checked.bounds }),
    // Resolves once nothing is being joined, checked, laid or arranged: for the tests, an event.
    async idle() { while (work.size) await Promise.allSettled([...work]); },
  };
}
