// The Layout step's behaviour without a browser window (src/layout.js; wizard/README-details.md,
// "The Layout step"): instances following the Parts step's quantities, laid their best way and
// arranged; the placement check and every problem's message and button; laying an instance on a
// face, auto-orient, Arrange and its offer; the four moments the wizard turns an instance; the
// supports' spacing; the messages that go when the user leaves the step; the stored layout taken
// up again. The pages run on the fake front server, the fake clock, the fakes of the browser's
// storage and locks, and the real worker's code in the test's own thread, on real parts and parts
// made in the tests.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import { createApi } from '../src/api.js';
import { createGeometryClient } from '../src/geometry-client.js';
import { createLayout, downOf, plateAngle, printerOf, raftLiftFor, supportsFor } from '../src/layout.js';
import * as W from '../src/layout-sentences.js';
import { createParts } from '../src/parts.js';
import { createStore } from '../src/state.js';
import { createStorage } from '../src/storage.js';
import { FakeClock, settle } from './fakes/clock.js';
import { FakeFrontServer, example, steps } from './fakes/front_server.js';
import { stlFile } from './fakes/stl.js';
import { FakeLocks, FakeRecords, FakeTab } from './fakes/storage.js';
import { InThreadWorker } from './fakes/worker.js';
import { box, cylinder, rotationX, turned } from './geometry/shapes.js';
import { CONTRACT_PARTS, REAL_PARTS } from './geometry/helpers.js';
import { createSweep, gripOf, pivotOf, placedShape, relFor, turnedAbout } from '../src/turning.js';
import { layOnFace } from '../src/geometry/turn.js';

const ME = example('wizard-front/me.json');
const TABLE = example('settings-table.json');

// A configuration with every profile's enable_support override taken away.
function supportsOff(configuration) {
  for (const f of configuration.filaments) for (const p of f.profiles) delete p.overrides?.enable_support;
  return configuration;
}

function fakePanel() {
  return {
    notices: [],
    notify(notice) { this.notices = this.notices.filter((n) => n.key !== notice.key).concat([notice]); },
    dropNotice(key) { this.notices = this.notices.filter((n) => n.key !== key); },
  };
}

function browser() {
  let n = 0;
  return { records: new FakeRecords(), locks: new FakeLocks(), clock: new FakeClock(), server: new FakeFrontServer(), tab: new FakeTab(), newId: () => `plate-${(n += 1)}` };
}

// As in the page, the modules are made before the opening sets the store, the stored step with it,
// and the stored plate's parts and instances are taken up after the rest of the opening, which
// `opening` stands for (in the page, the stored plate's changes read from the browser's storage).
async function openPage(b = browser(), { profile = 'Structural', opening = null } = {}) {
  const store = createStore();
  const api = createApi({ transport: b.server.transport, clock: b.clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const report = () => Promise.resolve(true);
  const storage = createStorage({ openRecords: () => b.records.open(), locks: b.locks.forTab('A'), tab: b.tab, clock: b.clock, newId: b.newId, report });
  const worker = new InThreadWorker();
  const geometry = createGeometryClient(worker.port, { report });
  const panel = fakePanel();
  const parts = createParts({ api, storage, geometry, store, panel, report });
  const layout = createLayout({ geometry, storage, store, parts, panel });
  const { plate, group } = await storage.begin({ user: ME.user.id, configurations: ME.groups });
  // The built-in default with supports left at the process's own value, off, so the spacing is
  // 5 mm; the default's own supports-on is the test of supportsFor below.
  const configuration = { ...supportsOff(example('configuration-default.json')), upload_units: 'mm' };
  store.set({
    user: ME.user, groups: ME.groups, group, plateId: plate.plate_id, step: plate.step, configuration, settingsTable: TABLE,
    printer: TABLE.catalog.printers[0], plate: { filament: 'PETG', profile },
    // as the opening says: the stored plate's instances are not checked yet
    layoutChecking: plate.instances.length > 0,
  });
  if (opening) await opening({ worker, layout, store, storage });
  await parts.resume();
  layout.resume();
  return { b, store, api, storage, geometry, worker, panel, parts, layout };
}

const file = (name, bytes) => ({ name, size: bytes.byteLength, arrayBuffer: async () => bytes });
const contractPart = (name) => {
  const bytes = readFileSync(join(CONTRACT_PARTS, name));
  return bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
};
const boxPart = (header, size) => stlFile(box(...size), header);
// A rod 20 mm across and 200 mm long, modelled lying along y: it lies best standing on an end,
// since on its side it touches the plate along a line only.
const lyingRod = () => stlFile(turned(cylinder(64, 10, 200), rotationX(90)), 'rod');

async function addParts(page, files) {
  await page.parts.addFiles(files.map(([name, bytes]) => file(name, bytes)));
  await page.parts.idle();
}

async function enterLayout(page) {
  page.store.set({ step: 'layout' });
  await settleAll(page);
}

async function settleAll(page) {
  for (let k = 0; k < 5; k++) {
    await settle();
    await page.parts.idle();
    await page.layout.idle();
  }
}

const statusOf = (page) => page.layout.model().status;
const problemWhats = (page) => page.layout.model().problems.map((p) => p.what);
const ids = (page) => page.layout.model().instances.map((i) => i.id);
const inst = (page, n) => page.layout.model().instances[n];

async function moveTo(page, id, x, y) {
  page.layout.place([{ id, x, y }]);
  await page.layout.endDrag();
  await settleAll(page);
}

// ---- the plate's figures and its rules

test('the printer\'s plate comes from the table\'s catalog entry of the configuration\'s printer', () => {
  const state = { printer: TABLE.catalog.printers[0], configuration: { printer: 'Bambu Lab H2S 0.6 nozzle' } };
  assert.deepEqual(printerOf(state), { min: [0, 0], max: [340, 320], height: 340, name: 'Bambu Lab H2S 0.6 nozzle' });
  assert.equal(printerOf({ printer: null }), null);
});

test('supports are on by the user\'s change, else the profile\'s own override, else the table\'s value for its process', () => {
  // every profile of the built-in default turns supports on by its own override
  const builtIn = example('configuration-default.json');
  for (const f of builtIn.filaments) {
    for (const p of f.profiles) {
      assert.equal(supportsFor({ configuration: builtIn, settingsTable: TABLE, plate: { filament: f.name, profile: p.name } }), true);
    }
  }
  const configuration = supportsOff(example('configuration-default.json'));
  configuration.filaments[0].profiles[1].overrides.enable_support = '1';
  const state = { configuration, settingsTable: TABLE, plate: { filament: 'PETG', profile: 'Structural' } };
  assert.equal(supportsFor(state), false);
  assert.equal(supportsFor(state, { enable_support: '1' }), true);
  // only '1' is on, as the slice service and the worker's check read it
  for (const other of ['', 'true', '2', 1]) assert.equal(supportsFor(state, { enable_support: other }), false);
  assert.equal(supportsFor({ ...state, plate: { filament: 'PETG', profile: 'Pulley' } }), true);
  assert.equal(supportsFor({ ...state, plate: { filament: 'PETG', profile: 'Pulley' } }, { enable_support: '0' }), false);
  const table = structuredClone(TABLE);
  table.process_values['0.24mm Balanced Quality @BBL H2S 0.6 nozzle'].enable_support = '1';
  assert.equal(supportsFor({ ...state, settingsTable: table }), true);
});

test('an instance\'s orientation on the plate is its angle and any turn about the vertical in how it lies', () => {
  assert.equal(plateAngle({ lay: [1, 0, 0, 0], angle: 37 }), 37);
  const c = Math.cos(Math.PI / 8), s = Math.sin(Math.PI / 8);
  assert.ok(Math.abs(plateAngle({ lay: [c, 0, 0, s], angle: 10 }) - 55) < 1e-9);
  // laid on its +x side: still square to the plate
  assert.ok(Math.abs(plateAngle({ lay: [Math.SQRT1_2, 0, -Math.SQRT1_2, 0], angle: 0 })) < 1e-9);
  assert.deepEqual(downOf([1, 0, 0, 0]).map((v) => Math.round(v)), [0, 0, -1]);
});

// ---- instances follow the parts

test('a part\'s instances join the plate when the Layout step is shown, lying their best way, arranged, and nothing is said', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 3);
  assert.equal(page.layout.model().instances.length, 0, 'not before the step is shown');
  await enterLayout(page);
  const m = page.layout.model();
  assert.equal(m.instances.length, 3);
  assert.deepEqual(m.instances.map((i) => i.label), ['Spacer #1', 'Spacer #2', 'Spacer #3']);
  assert.deepEqual(m.status, { ok: true, first: '✓ All 3 instances fit the plate.' });
  assert.deepEqual(m.notes, []);
  assert.deepEqual(m.problems, []);
  assert.deepEqual(m.selection, { text: '3 instances on the plate.' });
  assert.equal(m.figures, '340 × 320 mm, up to 340 mm tall, 5 mm apart');
  assert.equal(page.store.get().layoutProblem, null);
  // the pile about the plate's middle
  const xs = m.instances.map((i) => i.x), ys = m.instances.map((i) => i.y);
  assert.ok(Math.abs((Math.min(...xs) + Math.max(...xs)) / 2 - 170) < 25 && Math.abs((Math.min(...ys) + Math.max(...ys)) / 2 - 160) < 25);
  // and kept in the stored plate
  assert.equal(page.storage.plate().instances.length, 3);
});

test('one instance: the status line names it', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  await enterLayout(page);
  assert.equal(statusOf(page).first, '✓ Spacer #1 fits the plate.');
});

test('a raised quantity adds instances near the others, which stay where they are; a lowered one takes the last away', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  const before = page.layout.model().instances.map(({ id, x, y }) => ({ id, x, y }));
  page.store.set({ step: 'parts' });
  page.parts.setQuantity(page.parts.rows()[0].key, 4);
  await enterLayout(page);
  const after = page.layout.model().instances;
  assert.equal(after.length, 4);
  assert.deepEqual(after.slice(0, 2).map(({ id, x, y }) => ({ id, x, y })), before);
  assert.deepEqual(page.layout.model().problems, []);
  page.store.set({ step: 'parts' });
  page.parts.setQuantity(page.parts.rows()[0].key, 1);
  await enterLayout(page);
  assert.deepEqual(ids(page), [before[0].id]);
});

test('catching up from another step makes the instances follow the quantities, and the listeners are told once they are stored', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  page.store.set({ step: 'parts' });
  page.parts.setQuantity(page.parts.rows()[0].key, 3);
  await settleAll(page);
  assert.equal(page.storage.plate().instances.length, 2, 'off the Layout step, nothing is joined by itself');
  const told = [];
  page.layout.subscribe(() => told.push(page.storage.plate().instances.length));
  await page.layout.catchUp();
  assert.equal(page.storage.plate().instances.length, 3);
  assert.equal(page.layout.model().instances.length, 3);
  assert.equal(told.at(-1), 3, 'the last telling comes after the instances are stored');
  assert.equal(page.store.get().step, 'parts');
  page.parts.setQuantity(page.parts.rows()[0].key, 1);
  await page.layout.catchUp();
  assert.equal(page.storage.plate().instances.length, 1);
  assert.equal(told.at(-1), 1);
});

test('with the server unreachable past 300 s of retrying, the Layout step works throughout and the layout and settings are kept', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  const settings = { filament: 'PETG', profile: 'Structural', changes: { wall_loops: '4' } };
  await page.storage.update({ settings });
  await enterLayout(page);
  // from here no request is answered: a second part's upload retries until the page gives up
  page.b.server.script('POST', '/api/parts', ...Array.from({ length: 40 }, () => steps.drop()));
  await page.parts.addFiles([file('Far.stl', boxPart('far', [20, 10, 5]))]);
  const [first] = ids(page);
  // the upload is never answered, so only the Layout step's own work is waited on
  const layoutSettled = async () => { for (let k = 0; k < 5; k++) { await settle(); await page.layout.idle(); } };
  for (const at of [10, 150, 290]) {
    await page.b.clock.advance(at === 10 ? 10_000 : 140_000);
    page.layout.place([{ id: first, x: 60 + at / 10, y: 60 }]);      // dragged, checked and stored meanwhile
    await page.layout.endDrag();
    await layoutSettled();
    assert.equal(statusOf(page).ok, true, `at ${at} s`);
  }
  await page.b.clock.advance(30_000);                       // past 300 s: the page has stopped retrying
  await layoutSettled();
  assert.equal(page.api.board.state().kind, 'unreachable');
  const kept = page.storage.plate();
  assert.equal(kept.instances.length, 2);
  assert.equal(kept.instances.find((i) => Math.abs(i.x - 89) < 1e-6 && Math.abs(i.y - 60) < 1e-6) !== undefined, true);
  assert.deepEqual(kept.settings, settings);
  assert.equal(page.parts.rows().find((r) => r.name === 'Far').arriving, true);
  // and the step still works: Arrange lays the plate out again, kept in the stored plate
  await page.layout.arrange();
  await layoutSettled();
  assert.equal(statusOf(page).ok, true);
  assert.notEqual(page.storage.plate().instances[0].x, 89);
});

test('a part that arrives while the user is on the Layout step joins the plate at once', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  await enterLayout(page);
  await addParts(page, [['Bracket.stl', contractPart('bracket.stl')]]);
  await settleAll(page);
  assert.deepEqual(page.layout.model().instances.map((i) => i.label), ['Spacer #1', 'Bracket #1']);
  assert.deepEqual(page.layout.model().problems, []);
});

// The final review, round 1: a part removed while the join still places new instances is forgotten
// in turn, after the join; the join's instance is never another's, and nothing of the removed part
// is stored.
for (const removed of ['Bracket.stl', 'Spacer.stl']) {
  test(`a part removed (${removed}) while the Layout step's join waits on a new instance's place leaves the others whole`, async () => {
    const page = await openPage();
    await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
    await enterLayout(page);
    page.store.set({ step: 'parts' });
    await addParts(page, [['Bracket.stl', contractPart('bracket.stl')]]);
    page.parts.setQuantity(page.parts.rows()[0].key, 3);
    await settleAll(page);
    page.worker.hold('settle');
    page.store.set({ step: 'layout' });
    // the join has asked where its first new instance goes, and waits
    for (let k = 0; k < 50 && !page.worker.posted.some((p) => p.message.op === 'settle'); k++) await settle();
    assert.ok(page.worker.posted.some((p) => p.message.op === 'settle'), 'the join asked for a place');
    page.store.set({ step: 'parts' });
    await page.parts.remove(page.parts.rows().find((r) => r.name === removed.replace('.stl', '')).key);
    page.worker.release();
    await settleAll(page);
    assert.deepEqual(page.panel.notices, [], 'no failure is shown');
    const kept = removed === 'Bracket.stl' ? 'Spacer' : 'Bracket';
    const labels = page.layout.model().instances.map((i) => i.label);
    assert.ok(labels.every((l) => l.startsWith(`${kept} #`)), labels.join(', '));
    const key = page.parts.rows()[0].key;
    assert.ok(page.storage.plate().instances.every((i) => i.part === key), 'nothing of the removed part is stored');
    assert.ok(page.layout.model().instances.every((i) => i.part === key));
    // on the step again the plate holds exactly the kept part's quantity, every place a number
    await enterLayout(page);
    const want = removed === 'Bracket.stl' ? 3 : 1;
    assert.equal(page.layout.model().instances.length, want);
    assert.ok(page.layout.model().instances.every((i) => Number.isFinite(i.x) && Number.isFinite(i.y)));
    assert.equal(page.storage.plate().instances.length, want);
  });
}

test('a removed part\'s instances leave the plate', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')], ['Bracket.stl', contractPart('bracket.stl')]]);
  await enterLayout(page);
  page.store.set({ step: 'parts' });
  await page.parts.remove(page.parts.rows()[0].key);
  await enterLayout(page);
  assert.deepEqual(page.layout.model().instances.map((i) => i.label), ['Bracket #1']);
});

// The final review, round 2: the Layout view reads the model at every telling, on any step. A part
// removed while two instances are too close is told before the plate is checked again, so the
// model is never worked out from a check older than the instance list.
for (const removed of ['Bracket', 'Spacer']) {
  test(`removing one of two too-close parts (${removed}) on the Parts step leaves the model, the stored plate and what holds Next those of the part left`, async () => {
    const page = await openPage();
    await addParts(page, [['Spacer.stl', contractPart('spacer.stl')], ['Bracket.stl', contractPart('bracket.stl')]]);
    await enterLayout(page);
    const [a, b] = page.layout.model().instances;
    await moveTo(page, b.id, a.x, a.y);
    assert.equal(page.layout.model().problems.length, 1, 'the two are too close');
    assert.ok(page.store.get().layoutProblem);
    const seen = [];
    page.layout.subscribe(() => { seen.push(page.layout.model().instances.length); });
    page.store.set({ step: 'parts' });
    await settleAll(page);
    await page.parts.remove(page.parts.rows().find((r) => r.name === removed).key);
    await settleAll(page);
    const kept = removed === 'Bracket' ? 'Spacer' : 'Bracket';
    assert.deepEqual(page.layout.model().instances.map((i) => i.label), [`${kept} #1`]);
    assert.deepEqual(page.layout.model().problems, []);
    assert.equal(page.layout.model().status.ok, true);
    assert.equal(page.storage.plate().instances.length, 1);
    assert.equal(page.store.get().layoutProblem, null);
    assert.ok(seen.includes(1), 'the listener saw the instance list without the removed part');
    assert.deepEqual(page.panel.notices, []);
  });
}

// The final review, round 3: a check still in flight when a part is removed answers about the old
// instance list; it is never taken, and the model told between the removal and the next check's
// answer is the last check kept for the instances left (dropInstances).
test('a check in flight when a part is removed is not taken: at every telling the model names only the instances left, with their own marks and bounds', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')], ['Bracket.stl', contractPart('bracket.stl')], ['Box.stl', boxPart('box', [20, 20, 10])]]);
  await enterLayout(page);
  const [a, b, c] = page.layout.model().instances;
  await moveTo(page, a.id, 60, 60);
  await moveTo(page, b.id, 60, 60);
  await moveTo(page, c.id, 250, 250);
  assert.deepEqual(problemWhats(page).length, 1, 'the Spacer and the Bracket are too close');
  const boxBounds = inst(page, 2).bounds;
  page.store.set({ step: 'parts' });
  await settleAll(page);
  // a check asked (the settings changed), its answer worked out at once and delivered late
  page.worker.hold('check', { workedOut: true });
  page.layout.settingsChanged();
  for (let k = 0; k < 50 && !page.worker.posted.some((p) => p.message.op === 'check' && page.worker.holding?.length); k++) await settle();
  assert.equal(page.worker.holding.length, 1, 'the check is in flight');
  const seen = [];
  const look = () => {
    const m = page.layout.model();
    seen.push({ labels: m.instances.map((i) => i.label), problems: m.problems.map((p) => p.what), marked: [...m.marked], bounds: m.instances.map((i) => i.bounds), held: page.store.get().layoutProblem });
  };
  page.layout.subscribe(look);
  const releasePuts = page.b.records.holdPuts();
  const removing = page.parts.remove(page.parts.rows().find((r) => r.name === 'Spacer').key);
  for (let k = 0; k < 50 && page.layout.model().instances.length !== 2; k++) await settle();
  assert.equal(page.layout.model().instances.length, 2, 'the Spacer\'s instance is off the plate');
  look();
  page.worker.release();
  for (let k = 0; k < 10; k++) await settle();
  look();
  releasePuts();
  await removing;
  await settleAll(page);
  look();
  for (const s of seen) {
    assert.deepEqual(s.labels, ['Bracket #1', 'Box #1']);
    assert.deepEqual(s.problems, [], JSON.stringify(s));
    assert.deepEqual(s.marked, []);
    assert.equal(s.held, null);
    assert.deepEqual(s.bounds[1], boxBounds, 'the Box keeps its own bounds');
  }
  assert.deepEqual(page.panel.notices, []);
});

test('removing the first of three instances, the second and third too close, keeps their problem, marks and bounds at the first telling', async () => {
  const page = await openPage();
  await addParts(page, [['Box.stl', boxPart('box', [20, 20, 10])], ['Spacer.stl', contractPart('spacer.stl')], ['Bracket.stl', contractPart('bracket.stl')]]);
  await enterLayout(page);
  const [a, b, c] = page.layout.model().instances;
  await moveTo(page, a.id, 250, 250);
  await moveTo(page, b.id, 60, 60);
  await moveTo(page, c.id, 60, 60);
  const before = page.layout.model();
  assert.equal(before.problems.length, 1);
  const kept = before.instances.slice(1).map((i) => ({ bounds: i.bounds, height: i.height, shape: i.shape }));
  const what = before.problems[0].what;
  page.store.set({ step: 'parts' });
  await settleAll(page);
  page.worker.hold('check');
  let first = null;
  page.layout.subscribe(() => {
    if (first) return;
    const m = page.layout.model();
    first = { labels: m.instances.map((i) => i.label), problems: m.problems.map((p) => [p.what, p.instances]), marked: [...m.marked].sort(), figures: m.instances.map((i) => ({ bounds: i.bounds, height: i.height, shape: i.shape })) };
  });
  await page.parts.remove(page.parts.rows().find((r) => r.name === 'Box').key);
  for (let k = 0; k < 50 && !first; k++) await settle();
  assert.ok(first, 'told of the removal');
  assert.deepEqual(first.labels, ['Spacer #1', 'Bracket #1']);
  assert.deepEqual(first.problems, [[what, [b.id, c.id]]]);
  assert.deepEqual(first.marked, [b.id, c.id].sort());
  assert.deepEqual(first.figures, kept);
  page.worker.release();
  await settleAll(page);
  assert.equal(page.layout.model().problems.length, 1);
});

test('removing a part before an instance too long for the plate keeps its Turn it to fit at the first telling', async () => {
  const page = await openPage();
  await addParts(page, [['Box.stl', boxPart('box', [20, 20, 7])], ['Rib.stl', boxPart('rib', [353, 10, 10])]]);
  await enterLayout(page);
  page.layout.place([{ id: inst(page, 1).id, x: 170, y: 160, angle: 0 }]);
  await page.layout.endDrag();
  await settleAll(page);
  const [problem] = page.layout.model().problems;
  assert.equal(problem.action.label, 'Turn it to fit');
  page.store.set({ step: 'parts' });
  await settleAll(page);
  page.worker.hold('check');
  let first = null;
  page.layout.subscribe(() => {
    if (first) return;
    first = page.layout.model().problems.map((p) => [p.what, p.todo, p.action?.label ?? null]);
  });
  await page.parts.remove(page.parts.rows().find((r) => r.name === 'Box').key);
  for (let k = 0; k < 50 && !first; k++) await settle();
  assert.deepEqual(first, [[problem.what, problem.todo, 'Turn it to fit']]);
  page.worker.release();
  await settleAll(page);
});

test('a listener that throws stops neither the other listeners nor the removal\'s storing and check', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')], ['Bracket.stl', contractPart('bracket.stl')]]);
  await enterLayout(page);
  const [a, b] = page.layout.model().instances;
  await moveTo(page, b.id, a.x, a.y);
  page.store.set({ step: 'parts' });
  await settleAll(page);
  // the browser's reportError, which raises the page's error event that its reports about itself hear
  const thrown = [];
  globalThis.reportError = (err) => thrown.push(err);
  try {
    page.layout.subscribe(() => { throw new Error('a listener failed'); });
    let later = 0;
    page.layout.subscribe(() => { later += 1; });
    await page.parts.remove(page.parts.rows().find((r) => r.name === 'Bracket').key);
    await settleAll(page);
    assert.ok(later > 0, 'the later listener was told');
    assert.equal(page.storage.plate().instances.length, 1);
    assert.equal(page.store.get().layoutProblem, null);
    assert.ok(thrown.length > 0 && thrown.every((e) => e.message === 'a listener failed'), 'the listener\'s fault is still raised');
  } finally {
    delete globalThis.reportError;
  }
});

// ---- what the plate remembers of an instance's turn and lie when the parts change
// (feedback item 12): a part removed, or every part by Remove all parts, is forgotten; a part kept is not.

const placed = (page) => page.layout.model().instances.map(({ part, lay, angle, x, y }) => ({ part, lay, angle, x, y }));

// The instances a part never seen before arrives as: the same file on a page of its own.
async function freshLayout(files) {
  const page = await openPage();
  await addParts(page, files);
  await enterLayout(page);
  return placed(page);
}

// Turns the first instance 30 degrees in place and lays it on another face, as the rotation
// handle and a face's patch do, and leaves the step.
async function turnAndLayFirst(page) {
  const [first] = page.layout.model().instances;
  page.layout.place([{ id: first.id, x: first.x, y: first.y, angle: first.angle + 30 }]);
  await page.layout.endDrag();
  await settleAll(page);
  await page.layout.layOnNormal(first.id, [1, 0, 0]);
  await settleAll(page);
  page.store.set({ step: 'parts' });
  await settleAll(page);
}

test('Remove all parts forgets every instance\'s turn: the same file added again arrives as a part never seen before', async () => {
  const files = [['Bracket.stl', contractPart('bracket.stl')]];
  const fresh = await freshLayout(files);
  const page = await openPage();
  await addParts(page, files);
  await enterLayout(page);
  await turnAndLayFirst(page);
  assert.notDeepEqual(placed(page), fresh, 'the instance was turned');
  await page.parts.newPlate();
  await addParts(page, files);
  await enterLayout(page);
  assert.deepEqual(placed(page), fresh);
  assert.deepEqual(page.storage.plate().instances, fresh.map(({ part, lay, angle, x, y }) => ({ part, lay, angle, x, y })));
});

test('a part removed on the Parts step and added again arrives fresh, the Layout step not shown in between', async () => {
  const files = [['Bracket.stl', contractPart('bracket.stl')]];
  const fresh = await freshLayout(files);
  const page = await openPage();
  await addParts(page, files);
  await enterLayout(page);
  await turnAndLayFirst(page);
  await page.parts.remove(page.parts.rows()[0].key);
  await settleAll(page);
  assert.deepEqual(page.storage.plate().instances, [], 'the stored plate forgets it at once');
  await addParts(page, files);
  await enterLayout(page);
  assert.deepEqual(placed(page), fresh);
});

test('a part removed and added again on a page opened in between arrives fresh', async () => {
  const files = [['Bracket.stl', contractPart('bracket.stl')]];
  const fresh = await freshLayout(files);
  const b = browser();
  const page = await openPage(b);
  await addParts(page, files);
  await enterLayout(page);
  await turnAndLayFirst(page);
  await page.parts.remove(page.parts.rows()[0].key);
  await addParts(page, files);
  await settleAll(page);
  await page.storage.written();
  b.locks.closeTab('A');
  const again = await openPage(b);
  await again.parts.idle();
  again.store.set({ step: 'layout' });
  await settleAll(again);
  assert.deepEqual(placed(again), fresh);
});

test('a changed quantity keeps the existing instances\' turn, lie and place', async () => {
  const page = await openPage();
  await addParts(page, [['Bracket.stl', contractPart('bracket.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  await turnAndLayFirst(page);
  const before = placed(page);
  page.parts.setQuantity(page.parts.rows()[0].key, 3);
  await enterLayout(page);
  assert.deepEqual(placed(page).slice(0, 2), before);
  page.store.set({ step: 'parts' });
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  assert.deepEqual(placed(page), before);
});

test('a different part added keeps the existing instances\' turn, lie and place', async () => {
  const page = await openPage();
  await addParts(page, [['Bracket.stl', contractPart('bracket.stl')]]);
  await enterLayout(page);
  await turnAndLayFirst(page);
  const before = placed(page);
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  await enterLayout(page);
  assert.deepEqual(placed(page).slice(0, 1), before);
  assert.equal(placed(page).length, 2);
});

// ---- the rotation handle turns the part itself (feedback item 11), as the view drives it:
// the pivot, the sweep and the handle's place from turning.js, each turn a drag of place() then
// endDrag(), as the view's pointer makes it

const realPart = (name) => {
  const bytes = readFileSync(join(REAL_PARTS, name));
  return bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
};
const selection = (page) => page.layout.model().instances.filter((i) => page.layout.model().selected.includes(i.id));
const GAP = 4;

// One drag of the handle: the pointer from its angle round the pivot at the press, through
// `deg` degrees in `steps` moves. Returns the handle where it was at the release.
async function turnByHandle(page, deg, steps = 6) {
  const sel = selection(page);
  const grip = gripOf(sel, page.rel, GAP);
  const a0 = Math.atan2(grip.end[1] - grip.pivot[1], grip.end[0] - grip.pivot[0]);
  const sweep = createSweep(a0);
  const start = sel.map(({ id, x, y, angle }) => ({ id, x, y, angle }));
  for (let k = 1; k <= steps; k++) {
    sweep.to(a0 + (deg * k * Math.PI) / (180 * steps));
    page.layout.place(turnedAbout(start, grip.pivot, sweep.degrees()));
  }
  await settleAll(page);
  const atRelease = gripOf(selection(page), page.rel, GAP);
  await page.layout.endDrag();
  await settleAll(page);
  return { atPress: grip, atRelease };
}

async function realPlate(quantity = 1) {
  const page = await openPage();
  await addParts(page, [['Elevator Block Carriage.stl', realPart('elevator-block-carriage.stl')]]);
  if (quantity > 1) page.parts.setQuantity(page.parts.rows()[0].key, quantity);
  await enterLayout(page);
  page.layout.selectAll();
  page.rel = relFor(Math.PI / 2, selection(page)[0].angle);
  return page;
}
const where = (page) => selection(page).map(({ x, y, angle }) => ({ x, y, angle }));
const near = (a, b, eps = 1e-9) => Math.abs(a - b) < eps;

test('the handle\'s turn: ten turns of 9 degrees end as one of 90 degrees, in place and angle, on a real part of no symmetry', async () => {
  const small = await realPlate();
  const large = await realPlate();
  const before = where(small);
  for (let k = 0; k < 10; k++) await turnByHandle(small, 9);
  await turnByHandle(large, 90);
  assert.deepEqual(where(small), where(large));
  // turned in place: its centre, a point of the part, has not moved
  assert.deepEqual(where(small).map(({ x, y }) => ({ x, y })), before.map(({ x, y }) => ({ x, y })));
  assert.equal(where(small)[0].angle, (before[0].angle + 90) % 360);
});

test('the handle\'s turn: the part turns through the angle the pointer sweeps round the pivot, the pivot does not move, and the handle stays where the pointer left it', async () => {
  const page = await realPlate();
  const part = selection(page)[0];
  assert.ok(part.shape && part.shape.length >= 3, 'the outline is known');
  for (const deg of [37, -12, 200]) {
    const angle0 = selection(page)[0].angle;
    const { atPress, atRelease } = await turnByHandle(page, deg);
    assert.equal(selection(page)[0].angle, ((angle0 + deg) % 360 + 360) % 360);
    assert.deepEqual(atRelease.pivot, atPress.pivot);
    // the handle at the release: on the pointer's line from the pivot, at the same distance as
    // at the press, the part's reach that way being the same
    const a = Math.atan2(atRelease.end[1] - atRelease.pivot[1], atRelease.end[0] - atRelease.pivot[0]);
    const a0 = Math.atan2(atPress.end[1] - atPress.pivot[1], atPress.end[0] - atPress.pivot[0]);
    const swept = ((a - a0) * 180) / Math.PI;
    assert.ok(near(((swept - deg) % 360 + 540) % 360 - 180, 0, 1e-6), `${swept} against ${deg}`);
    assert.ok(near(atRelease.reach, atPress.reach, 1e-6), `${atRelease.reach} against ${atPress.reach}`);
    // and after the release (the angle kept, the check run on it) it is where it was at release
    const after = gripOf(selection(page), page.rel, GAP);
    assert.ok(near(after.end[0], atRelease.end[0], 1e-9) && near(after.end[1], atRelease.end[1], 1e-9), JSON.stringify([after, atRelease]));
  }
});

test('the selection\'s outline turns with the part and is the same at the release as during the turn', async () => {
  const page = await realPlate();
  const [part] = selection(page);
  const start = [{ id: part.id, x: part.x, y: part.y, angle: part.angle }];
  page.layout.place(turnedAbout(start, pivotOf(start), 33));
  await settleAll(page);
  const during = placedShape(selection(page)[0]);
  await page.layout.endDrag();
  await settleAll(page);
  const after = placedShape(selection(page)[0]);
  assert.equal(after.length, during.length);
  after.forEach(([x, y], k) => assert.ok(near(x, during[k][0], 1e-9) && near(y, during[k][1], 1e-9)));
  // and it is the part's own outline turned: every corner the same distance from the centre
  const r = (o) => o.map(([x, y]) => Math.hypot(x - part.x, y - part.y));
  r(after).forEach((d, k) => assert.ok(near(d, r(placedShape(part))[k], 1e-9)));
});

test('the selection\'s outline lies on the footprint for an instance laid on any face, at any turn: the lay\'s own quarter turn is taken out', async () => {
  // a lay on +z or -z carries a quarter turn about the vertical; were the check's outline not
  // turned back by it, the outline and the handle would be drawn a quarter turn off the part
  const page = await realPlate();
  const [{ id }] = selection(page);
  const normals = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];
  for (const normal of normals) {
    await page.layout.layOnNormal(id, normal);
    await settleAll(page);
    for (const deg of [0, 37, 90]) {
      const [part] = selection(page);
      const start = [{ id, x: part.x, y: part.y, angle: part.angle }];
      page.layout.place(turnedAbout(start, pivotOf(start), deg));
      await page.layout.endDrag();
      await settleAll(page);
      const [now] = selection(page);
      const outline = placedShape(now);
      const xs = outline.map(([x]) => x), ys = outline.map(([, y]) => y);
      const box = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
      // the outline is the check's coarse one, 32 sides drawn round the hull: it holds the
      // footprint and reaches past it by well under a millimetre on this part (a quarter turn
      // off would be 5 to 13 mm)
      const out = [now.bounds[0] - box[0], now.bounds[1] - box[1], box[2] - now.bounds[2], box[3] - now.bounds[3]];
      out.forEach((d) => assert.ok(d > -0.05 && d < 1,
        `laid on ${normal}, turned ${deg}: outline's box ${box} against the footprint's ${now.bounds}`));
    }
  }
});

test('several instances turn about their group\'s one steady centre: ten turns of 9 degrees end as one of 90', async () => {
  const small = await realPlate(3);
  const large = await realPlate(3);
  assert.equal(selection(small).length, 3);
  // the middle of the instances' centres, worked out here, not by the code under test
  const start = selection(small);
  const centre = [start.reduce((s, i) => s + i.x, 0) / start.length, start.reduce((s, i) => s + i.y, 0) / start.length];
  for (let k = 0; k < 10; k++) {
    const { atPress, atRelease } = await turnByHandle(small, 9);
    assert.ok(near(atPress.pivot[0], centre[0], 1e-9) && near(atPress.pivot[1], centre[1], 1e-9));
    assert.ok(near(atRelease.pivot[0], centre[0], 1e-9) && near(atRelease.pivot[1], centre[1], 1e-9));
  }
  await turnByHandle(large, 90);
  const a = where(small), b = where(large);
  a.forEach((p, n) => {
    assert.equal(p.angle, b[n].angle);
    assert.ok(near(p.x, b[n].x, 1e-9) && near(p.y, b[n].y, 1e-9), JSON.stringify([p, b[n]]));
  });
});

test('the sweep follows the pointer round more than a whole turn, in whole degrees, and Shift snaps to 45', () => {
  const sweep = createSweep(3);
  for (let k = 1; k <= 40; k++) sweep.to(3 + (k * 400 * Math.PI) / (180 * 40));
  assert.equal(sweep.degrees(), 400);
  assert.equal(sweep.degrees(true, 10), 395);
  const back = createSweep(-3);
  back.to(-3 - (12.4 * Math.PI) / 180);
  assert.equal(back.degrees(), -12);
});

test('the stored layout is taken up when the page opens again, every instance where it was', async () => {
  const b = browser();
  const page = await openPage(b);
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  await moveTo(page, ids(page)[1], 250, 250);
  const kept = page.layout.model().instances.map(({ lay, angle, x, y }) => ({ lay, angle, x, y }));
  await page.storage.written();
  b.locks.closeTab('A');                       // the refresh: the browser lets the tab's lock go
  const again = await openPage(b);
  again.store.set({ step: 'layout' });
  await settleAll(again);
  assert.deepEqual(again.layout.model().instances.map(({ lay, angle, x, y }) => ({ lay, angle, x, y })), kept);
});

test('a page opened again on the Layout step checks the stored instances and tells its listeners: a plate that breaks a rule holds Next', async () => {
  const b = browser();
  const page = await openPage(b);
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  const [a, c] = page.layout.model().instances;
  await moveTo(page, c.id, a.x, a.y + 23);       // 3 mm apart: too close
  const held = page.store.get().layoutProblem;
  assert.ok(held);
  // the opening sets the stored step before the stored plate's parts and instances are taken up
  await page.storage.update({ step: 'layout' });
  await page.storage.written();
  b.locks.closeTab('A');
  // the opening takes its time: whatever the Layout step does on being entered has run by the
  // time the stored plate is taken up
  const again = await openPage(b, { opening: settle });
  assert.equal(again.store.get().step, 'layout');
  let told = 0;
  again.layout.subscribe(() => { told += 1; });
  await settleAll(again);
  const m = again.layout.model();
  assert.equal(m.instances.length, 2);
  assert.ok(m.instances.every((i) => i.bounds), 'every stored instance checked');
  assert.equal(m.status.ok, false);
  assert.deepEqual(m.problems.map((p) => p.what), [held]);
  assert.equal(again.store.get().layoutProblem, held);
  assert.ok(told > 0, 'the view and the step are told once the stored plate is checked');
});

// ---- the page opened again on the Layout step: the wait for the stored plate's check, and a
// check's answer about a plate that is no longer the plate

// Two spacers 3 mm apart, too close, stored with `step` as the step; the page closed.
async function storedTooClose(b, step = 'layout') {
  const page = await openPage(b);
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  const [a, c] = page.layout.model().instances;
  await moveTo(page, c.id, a.x, a.y + 23);
  const held = page.store.get().layoutProblem;
  assert.ok(held);
  await page.storage.update({ step });
  await page.storage.written();
  b.locks.closeTab('A');
  return held;
}

// The page opened again on the Layout step with the worker's answers to `check` held.
async function reopenedHeld(b) {
  // worked out when asked, as the real worker does, and delivered when released
  return openPage(b, { opening: async ({ worker }) => { worker.hold('check', { workedOut: true }); await settle(); } });
}

test('nothing joins, checks or tells before the stored plate is taken up, though the opening sets the Layout step first', async () => {
  const b = browser();
  await storedTooClose(b);
  let toldEarly = null;
  const again = await openPage(b, {
    opening: async ({ layout, store, worker }) => {
      let told = 0;
      layout.subscribe(() => { told += 1; });
      await settle();
      assert.equal(store.get().step, 'layout');
      toldEarly = { told, asked: worker.posted.length };
    },
  });
  assert.deepEqual(toldEarly, { told: 0, asked: 0 });
  await settleAll(again);
  assert.ok(again.layout.model().instances.every((i) => i.bounds));
});

test('while the stored plate\'s check is waited for, the Layout step says it is checking and holds Next; the answer settles it', async () => {
  const b = browser();
  const held = await storedTooClose(b);
  const again = await reopenedHeld(b);
  await settle();
  const m = again.layout.model();
  assert.equal(m.instances.length, 2);
  assert.deepEqual(m.status, { ok: false, checking: true, first: W.CHECKING });
  assert.equal(m.selection.text, '');
  assert.deepEqual(m.problems, []);
  assert.equal(again.store.get().layoutChecking, true);
  assert.equal(again.store.get().layoutProblem, null);
  again.worker.release();
  await settleAll(again);
  assert.equal(again.store.get().layoutChecking, false);
  assert.equal(again.store.get().layoutProblem, held);
  assert.equal(again.layout.model().status.first, held);
});

test('the wait ends on a page opened again on another step: the stored plate is checked there too', async () => {
  const b = browser();
  const held = await storedTooClose(b, 'parts');
  const page = await openPage(b);
  assert.equal(page.store.get().step, 'parts');
  await settleAll(page);
  assert.equal(page.store.get().layoutChecking, false);
  assert.equal(page.store.get().layoutProblem, held);
});

test('an empty stored plate is never waited for', async () => {
  const b = browser();
  const page = await openPage(b);
  await page.storage.update({ step: 'layout' });
  await page.storage.written();
  b.locks.closeTab('A');
  const again = await reopenedHeld(b);
  await settle();
  assert.equal(again.store.get().layoutChecking, false);
  assert.equal(again.layout.model().status.checking, undefined);
  assert.equal(again.layout.model().status.first, W.NO_INSTANCES);
  again.worker.release();
});

test('a stored plate whose every instance waits beside the plate ends its wait with them held', async () => {
  const b = browser();
  const page = await openPage(b);
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  const [a, c] = page.layout.model().instances;
  await moveTo(page, a.id, 400, 100);
  await moveTo(page, c.id, 400, 200);
  await page.storage.update({ step: 'layout' });
  await page.storage.written();
  b.locks.closeTab('A');
  const again = await reopenedHeld(b);
  await settle();
  assert.equal(again.store.get().layoutChecking, true);
  again.worker.release();
  await settleAll(again);
  assert.equal(again.store.get().layoutChecking, false);
  assert.equal(again.layout.model().status.ok, false);
  assert.ok(again.store.get().layoutProblem);
});

test('a stored part that can no longer be read ends the wait: its instances go and the rest are checked', async () => {
  const b = browser();
  const page = await openPage(b);
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')], ['Bracket.stl', contractPart('bracket.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  const bracket = page.parts.rows()[1].key;
  await page.storage.update({ step: 'layout' });
  await page.storage.written();
  b.locks.closeTab('A');
  // the bracket's bytes spoiled in the browser's storage
  const key = [...b.records.map.keys()].find((k) => k.endsWith(`/${bracket}`));
  b.records.map.set(key, new Uint8Array(84).buffer);
  const again = await openPage(b);
  await settleAll(again);
  assert.equal(again.store.get().layoutChecking, false);
  assert.deepEqual(again.parts.rows().map((r) => r.name), ['Spacer']);
  const m = again.layout.model();
  assert.equal(m.instances.length, 2);
  assert.ok(m.instances.every((i) => i.bounds));
  assert.equal(m.status.ok, true);
});

test('a worker that fails while the stored plate is waited for ends the wait in its message, which holds Next', async () => {
  const b = browser();
  await storedTooClose(b);
  const again = await reopenedHeld(b);
  await settle();
  again.worker.fail(new Error('gone'));
  await settleAll(again);
  assert.equal(again.store.get().layoutChecking, false);
  assert.equal(again.store.get().layoutProblem, 'Something went wrong inside PenguinSlicer.');
  assert.equal(again.layout.model().status.ok, false);
});

test('a check answered after Remove all on a page opened again is never published: no message about parts that are gone', async () => {
  const b = browser();
  await storedTooClose(b);
  const again = await reopenedHeld(b);
  await settle();
  again.store.set({ step: 'parts' });
  await again.parts.newPlate();
  // every problem the store holds from here on, for however short a time
  const seen = [];
  again.store.subscribe((state) => { if (state.layoutProblem) seen.push(state.layoutProblem); });
  again.worker.release();
  await settleAll(again);
  assert.deepEqual(seen, [], 'the old plate\'s answer is never published');
  assert.equal(again.store.get().layoutProblem, null);
  assert.equal(again.store.get().layoutChecking, false);
  await addParts(again, [['Bracket.stl', contractPart('bracket.stl')]]);
  await settleAll(again);
  assert.equal(again.store.get().layoutProblem, null);
});

test('a check answered after Remove all is never published: the Layout step left during its check', async () => {
  const page = await openPage();
  await addParts(page, [['Rib.stl', boxPart('rib', [10, 10, 353])]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  const [a] = page.layout.model().instances;
  page.worker.hold('check', { workedOut: true });
  page.layout.layOnNormal(a.id, [0, 0, -1]);     // both stood up, too tall: the lay's check held
  await settle();
  assert.equal(page.worker.holding.length, 1);
  page.store.set({ step: 'parts' });
  await page.parts.newPlate();
  const seen = [];
  page.store.subscribe((state) => { if (state.layoutProblem) seen.push(state.layoutProblem); });
  page.worker.release();
  await settleAll(page);
  assert.deepEqual(seen, [], 'the old plate\'s answer is never published');
  assert.equal(page.store.get().layoutProblem, null);
  await addParts(page, [['Bracket.stl', contractPart('bracket.stl')]]);
  await settleAll(page);
  assert.equal(page.store.get().layoutProblem, null);
});

test('removing on the Parts step the last part of a plate that broke a rule clears the Layout step\'s problem', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  const [a, c] = page.layout.model().instances;
  await moveTo(page, c.id, a.x, a.y + 23);
  assert.ok(page.store.get().layoutProblem);
  page.store.set({ step: 'parts' });
  await page.parts.remove(page.parts.rows()[0].key);
  await settleAll(page);
  assert.equal(page.store.get().layoutProblem, null);
});

// The page opened again: the stored instances make up every part's quantity, so no instance
// joins, yet Auto-orient, Arrange's offer and its button need each part's best way.
async function reopened(b, page) {
  await page.storage.written();
  b.locks.closeTab('A');                       // the refresh: the browser lets the tab's lock go
  const again = await openPage(b);
  again.store.set({ step: 'layout' });
  await settleAll(again);
  return again;
}

test('Auto-orient works on a page opened again, on instances no part has joined since', async () => {
  const b = browser();
  const page = await openPage(b);
  await addParts(page, [['Slab.stl', boxPart('slab', [10, 250, 200])]]);
  await enterLayout(page);
  page.layout.selectAll();
  await page.layout.model().link.run();        // Put back as modelled: standing on its 10 mm side
  await settleAll(page);
  const again = await reopened(b, page);
  assert.ok(Math.abs(downOf(again.layout.model().instances[0].lay)[2]) > 0.999, 'still as modelled');
  await again.layout.autoOrient();
  await settleAll(again);
  assert.ok(Math.abs(downOf(again.layout.model().instances[0].lay)[0]) > 0.999, 'laid flat, its best way');
  assert.deepEqual(again.panel.notices, []);
});

test('Arrange\'s offer and "Lay them the best way" work on a page opened again', async () => {
  const b = browser();
  const page = await openPage(b);
  await addParts(page, [['Rod.stl', lyingRod()]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 18);
  await enterLayout(page);
  page.layout.selectAll();
  await page.layout.model().link.run();        // Put back as modelled: lying on their sides
  await settleAll(page);
  const again = await reopened(b, page);
  await again.layout.arrange();
  await settleAll(again);
  const [note] = again.layout.model().notes;
  assert.deepEqual(note.actions.map((a) => a.label), ['Lay them the best way: all fit', 'Back to Parts']);
  await note.actions[0].run();
  await settleAll(again);
  assert.deepEqual(again.layout.model().notes.map((n) => n.what), ['Laid 18 instances the best way and arranged again: every instance now fits.']);
  assert.deepEqual(again.panel.notices, []);
});

test('a stored instance the page cannot use is dropped, and the part\'s quantity is made up with a new one', async () => {
  const b = browser();
  const page = await openPage(b);
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  const stored = page.storage.plate().instances;
  await page.storage.update({ instances: [stored[0], { ...stored[1], lay: [2, 0, 0, 0] }, { part: 'gone.mm', lay: [1, 0, 0, 0], angle: 0, x: 0, y: 0 }] });
  await page.storage.written();
  b.locks.closeTab('A');
  const again = await openPage(b);
  again.store.set({ step: 'parts' });
  again.store.set({ step: 'layout' });
  await settleAll(again);
  const m = again.layout.model();
  assert.equal(m.instances.length, 2);
  assert.deepEqual([m.instances[0].x, m.instances[0].y], [stored[0].x, stored[0].y]);
});

// ---- the placement rules and their messages

test('two instances too close: the pair named, the distance, the spacing, and Arrange as its button; Next held', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  const [a, b] = page.layout.model().instances;
  await moveTo(page, b.id, a.x, a.y + 33);     // the spacer is 30 mm deep: 3 mm apart
  const [problem] = page.layout.model().problems;
  assert.equal(problem.what, 'Spacer #1 and Spacer #2 are 3 mm apart; instances need 5 mm between them with supports off.');
  assert.equal(problem.todo, 'Drag one away, or press Arrange.');
  assert.equal(problem.action.label, 'Arrange');
  assert.deepEqual(problem.instances, [a.id, b.id]);
  assert.equal(statusOf(page).ok, false);
  assert.equal(statusOf(page).first, problem.what);
  assert.equal(statusOf(page).more, 'Fix ↓');
  assert.equal(page.store.get().layoutProblem, problem.what);
  assert.ok(page.layout.model().marked.has(a.id) && page.layout.model().marked.has(b.id));
  await problem.action.run();
  await settleAll(page);
  assert.deepEqual(page.layout.model().problems, []);
  assert.deepEqual(page.layout.model().notes.map((n) => [n.kind, n.what]), [['ok', 'Arranged 2 instances.']]);
  assert.equal(page.store.get().layoutProblem, null);
});

test('many instances too close: one message for all of them, each marked', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 3);
  await enterLayout(page);
  const all = page.layout.model().instances;
  page.layout.place(all.map((i, n) => ({ id: i.id, x: 100, y: 60 + 32 * n })));
  await page.layout.endDrag();
  await settleAll(page);
  const problems = page.layout.model().problems;
  assert.deepEqual(problems.map((p) => p.what), ['3 instances are closer than 5 mm with supports off.']);
  assert.equal(problems[0].todo, 'Press Arrange, or drag them apart.');
  assert.deepEqual(problems[0].instances, all.map((i) => i.id));
});

test('an instance across the plate\'s edge names the edge it crosses', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  await enterLayout(page);
  const [a] = page.layout.model().instances;
  await moveTo(page, a.id, 10, 160);
  assert.deepEqual(problemWhats(page), ['Spacer #1 is not fully on the plate: it crosses the left edge.']);
  assert.equal(page.layout.model().problems[0].todo, 'Drag it inward, or press Arrange.');
  await moveTo(page, a.id, 335, 318);
  assert.deepEqual(problemWhats(page), ['Spacer #1 is not fully on the plate: it crosses the right and back edges.']);
});

test('an instance the user drags wholly off the plate\'s right edge crosses that edge; it does not wait beside the plate', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  await enterLayout(page);
  const [a] = page.layout.model().instances;
  await moveTo(page, a.id, 420, 160);
  assert.deepEqual(problemWhats(page), ['Spacer #1 is not fully on the plate: it crosses the right edge.']);
  assert.equal(page.layout.model().problems[0].todo, 'Drag it inward, or press Arrange.');
  assert.equal(inst(page, 0).beside, false);
  assert.equal(statusOf(page).first, problemWhats(page)[0]);
});

test('the selection line counts an instance the user dragged wholly off the plate neither on the plate nor beside it', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  const [a] = page.layout.model().instances;
  page.layout.clearSelection();
  assert.deepEqual(page.layout.model().selection, { text: '2 instances on the plate.' });
  // partly across any edge of the 340 by 320 mm plate it is still on the plate
  for (const [x, y] of [[10, 160], [330, 160], [170, 10], [170, 310]]) {
    await moveTo(page, a.id, x, y);
    page.layout.clearSelection();
    const m = page.layout.model();
    const b = m.instances.find((i) => i.id === a.id).bounds;
    assert.ok(b[0] < 0 || b[2] > 340 || b[1] < 0 || b[3] > 320, `at (${x}, ${y}) it crosses an edge`);
    assert.deepEqual(m.selection, { text: '2 instances on the plate.' }, `at (${x}, ${y})`);
  }
  // wholly off any edge of the 340 by 320 mm plate it is on it no longer
  for (const [x, y] of [[420, 160], [-100, 160], [170, -100], [170, 450]]) {
    await moveTo(page, a.id, x, y);
    page.layout.clearSelection();
    assert.deepEqual(page.layout.model().selection, { text: '1 instance on the plate.' }, `at (${x}, ${y})`);
  }
});

test('an instance the user drags wholly off the right edge while Arrange\'s message is shown has its own message, which Arrange\'s does not count', async () => {
  const page = await openPage();
  await addParts(page, [['Slab.stl', boxPart('slab', [10, 250, 200])]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);                     // flat, 200 by 250: one placed, one beside the plate
  const [note] = page.layout.model().notes;
  assert.equal(note.what, 'Arrange placed 1 of 2 instances; 1 instance does not fit and waits beside the plate.');
  const placed = page.layout.model().instances.find((i) => !i.beside);
  const waiting = page.layout.model().instances.find((i) => i.beside);
  await moveTo(page, placed.id, 700, 160);     // wholly to the right of the 340 mm plate
  const m = page.layout.model();
  assert.deepEqual(m.notes.map((n) => n.what), [note.what]);
  assert.deepEqual(m.problems.map((p) => [p.what, p.instances]), [[`${placed.label} is not fully on the plate: it crosses the right edge.`, [placed.id]]]);
  assert.equal(m.instances.find((i) => i.id === placed.id).beside, false);
  assert.equal(m.instances.find((i) => i.id === waiting.id).beside, true);
  assert.equal(m.status.first, m.problems[0].what);
  assert.equal(m.status.more, '+1 more ↓');
  // dragged up against the one waiting beside the plate, 2 mm to its right: too close, but the pair is
  // not told so, since the one waiting is accounted for by Arrange's message
  const w = m.instances.find((i) => i.id === waiting.id);
  await moveTo(page, placed.id, w.bounds[2] + 2 + (placed.bounds[2] - placed.bounds[0]) / 2, 160);
  assert.deepEqual(problemWhats(page), [`${placed.label} is not fully on the plate: it crosses the right edge.`]);
  // the one waiting, once the user drags it, is the user's too
  await moveTo(page, waiting.id, w.x + 600, 160);
  assert.deepEqual(problemWhats(page).sort(), [placed.label, w.label].map((l) => `${l} is not fully on the plate: it crosses the right edge.`).sort());
  assert.equal(page.layout.model().instances.every((i) => !i.beside), true);
});

test('Arrange\'s message counts only the instances still waiting beside the plate: one of two waiting, dragged away, leaves it counting one', async () => {
  const page = await openPage();
  await addParts(page, [['Slab.stl', boxPart('slab', [10, 250, 200])]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 3);
  await enterLayout(page);                     // flat, 200 by 250: one placed, two beside the plate
  const [note] = page.layout.model().notes;
  assert.equal(note.what, 'Arrange placed 1 of 3 instances; 2 instances do not fit and wait beside the plate.');
  const waiting = page.layout.model().instances.filter((i) => i.beside);
  assert.equal(waiting.length, 2);
  await moveTo(page, waiting[0].id, waiting[0].x + 600, waiting[0].y);
  const m = page.layout.model();
  assert.deepEqual(m.notes.map((n) => [n.what, n.instances]), [['Arrange placed 1 of 2 instances; 1 instance does not fit and waits beside the plate.', [waiting[1].id]]]);
  assert.deepEqual(m.problems.map((p) => p.instances), [[waiting[0].id]]);
  assert.match(m.problems[0].what, /is not fully on the plate: it crosses the right/);
  assert.equal(m.status.more, '+1 more ↓');
  page.layout.clearSelection();
  // the one dragged wholly off the plate is on it no longer, nor beside it
  assert.deepEqual(page.layout.model().selection, { text: '1 instance on the plate, 1 beside it.' });
  // the last one waiting, dragged too: the message goes
  await moveTo(page, waiting[1].id, waiting[1].x + 600, waiting[1].y + 300);
  assert.deepEqual(page.layout.model().notes, []);
});

test('a part joining a full plate waits beside it and has its own message with Arrange', async () => {
  const page = await openPage();
  await addParts(page, [['Slab.stl', boxPart('slab', [10, 250, 200])]]);
  await enterLayout(page);                     // one slab, flat, 200 by 250: the plate is full
  assert.deepEqual(page.layout.model().problems, []);
  page.store.set({ step: 'parts' });
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  const m = page.layout.model();
  assert.deepEqual(m.notes, []);
  assert.equal(m.instances[1].beside, true);
  assert.deepEqual(m.problems.map((p) => [p.what, p.action.label, p.instances]), [['Slab #2 waits beside the plate: no spot on the plate is free for it.', 'Arrange', [m.instances[1].id]]]);
  assert.equal(m.status.first, 'Slab #2 waits beside the plate: no spot on the plate is free for it.');
});

test('an instance joining the plate is put among the instances on it, not among those the user dragged off it', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  const [a, b] = page.layout.model().instances;
  await moveTo(page, a.id, 100, 100);
  await moveTo(page, b.id, 900, 100);          // the user's, wholly to the right of the plate
  page.store.set({ step: 'parts' });
  page.parts.setQuantity(page.parts.rows()[0].key, 3);
  await enterLayout(page);
  const joined = inst(page, 2);
  assert.equal(joined.beside, false);
  assert.ok(Math.hypot(joined.x - 100, joined.y - 100) < 60, `joined at ${joined.x}, ${joined.y}, near the one on the plate`);
});

test('a turn in place with the rotation handle does not move an instance waiting beside the plate: it still waits there', async () => {
  const page = await openPage();
  await addParts(page, [['Slab.stl', boxPart('slab', [10, 250, 200])]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  const waiting = page.layout.model().instances.find((i) => i.beside);
  // half a turn: the same footprint, still wholly to the right of the plate
  page.layout.place([{ id: waiting.id, x: waiting.x, y: waiting.y, angle: waiting.angle + 180 }]);
  await page.layout.endDrag();
  await settleAll(page);
  const m = page.layout.model();
  assert.equal(m.instances.find((i) => i.id === waiting.id).beside, true);
  assert.deepEqual(m.problems, []);
  assert.deepEqual(m.notes.map((n) => n.what), ['Arrange placed 1 of 2 instances; 1 instance does not fit and waits beside the plate.']);
});

test('a lay-down\'s message about an instance beside the plate goes once the user drags that instance', async () => {
  const page = await openPage();
  await addParts(page, [['Slab.stl', boxPart('slab', [10, 250, 200])]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  page.layout.selectAll();
  await page.layout.model().link.run();
  await settleAll(page);
  const [a, b] = page.layout.model().instances;
  page.layout.place([{ id: a.id, x: 170, y: 160 }, { id: b.id, x: 240, y: 160 }]);
  await page.layout.endDrag();
  await settleAll(page);
  await page.layout.layOnNormal(b.id, [-1, 0, 0], { only: true });
  await settleAll(page);
  assert.equal(page.layout.model().notes[0].what, 'Slab #2 no longer fits on the plate and waits beside it.');
  const w = inst(page, 1);
  await moveTo(page, w.id, w.x + 600, w.y);
  assert.deepEqual(page.layout.model().notes, []);
  assert.match(problemWhats(page)[0], /^Slab #2 is not fully on the plate: it crosses the right/);
});

test('the status line counts the other problems: "+1 more ↓"', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 3);
  await enterLayout(page);
  const [a, b, c] = page.layout.model().instances;
  page.layout.place([{ id: a.id, x: 10, y: 160 }, { id: b.id, x: 200, y: 100 }, { id: c.id, x: 200, y: 133 }]);
  await page.layout.endDrag();
  await settleAll(page);
  assert.equal(page.layout.model().problems.length, 2);
  assert.equal(statusOf(page).more, '+1 more ↓');
  assert.equal(statusOf(page).first, 'Spacer #1 is not fully on the plate: it crosses the left edge.');
});

test('too tall: the height in both units for an inch part, the printer\'s limit, and Auto-orient as its button', async () => {
  const page = await openPage();
  await addParts(page, [['Post.stl', contractPart('post-341.stl')]]);
  await enterLayout(page);
  // it arrives lying down, its best way; put back as modelled it stands 341 mm
  page.layout.select(ids(page)[0]);
  const link = page.layout.model().link;
  assert.equal(link.label, 'Put back as modelled');
  await link.run();
  await settleAll(page);
  const [problem] = page.layout.model().problems;
  assert.equal(problem.what, 'Post #1 stands 341 mm tall; the printer prints up to 340 mm.');
  assert.equal(problem.todo, 'Lay it down another way, or press Auto-orient.');
  assert.equal(problem.action.label, 'Auto-orient');
  assert.equal(page.layout.model().link.label, 'Lay it the best way');
  await problem.action.run();
  await settleAll(page);
  assert.deepEqual(page.layout.model().problems, []);
  assert.equal(page.layout.model().link.label, 'Put back as modelled');
});

test('an inch part\'s figure against the printer\'s is in millimetres with its inches in brackets', () => {
  assert.equal(W.TOO_TALL('Shooter Hood Rib #1', 352.68, 'in', 340).what, 'Shooter Hood Rib #1 stands 352.7 mm (13.885 in) tall; the printer prints up to 340 mm.');
  assert.equal(W.TOO_LONG('Shooter Hood Rib #1', 'x', 352.68, 'in', 334, false, true).what,
    'Shooter Hood Rib #1 is 352.7 mm (13.885 in) from left to right as it is turned; the plate takes 334 mm.');
});

test('a part that arrives too long for the plate as it lies is turned to fit before it is first arranged; squared again, Turn it to fit turns it and arranges', async () => {
  const page = await openPage();
  await addParts(page, [['Rib.stl', boxPart('rib', [353, 10, 10])]]);
  await enterLayout(page);
  assert.equal(inst(page, 0).angle, 45);
  assert.deepEqual(page.layout.model().problems, []);
  // the user squares it with the rotation handle
  page.layout.place([{ id: inst(page, 0).id, x: 170, y: 160, angle: 0 }]);
  await page.layout.endDrag();
  await settleAll(page);
  const [problem] = page.layout.model().problems;
  assert.equal(problem.what, 'Rib #1 is not fully on the plate: it is 353 mm from left to right as it is turned; the plate takes 334 mm.');
  assert.equal(problem.todo, 'Press Turn it to fit to turn it and arrange the plate again.');
  assert.equal(problem.action.label, 'Turn it to fit');
  await problem.action.run();
  await settleAll(page);
  assert.equal(inst(page, 0).angle, 45);
  assert.deepEqual(page.layout.model().problems, []);
  assert.deepEqual(page.layout.model().notes.map((n) => n.what), ['Turned Rib #1 and arranged 1 instance.']);
});

test('a part that fits the plate at no turn: the same first sentence, then "Lay it down another way.", no button', async () => {
  const page = await openPage();
  await addParts(page, [['Beam.stl', boxPart('beam', [460, 12, 12])]]);
  await enterLayout(page);
  const [problem] = page.layout.model().problems;
  assert.equal(problem.what, 'Beam #1 is 460 mm from left to right as it is turned; the plate takes 334 mm.');
  assert.equal(problem.todo, 'Lay it down another way.');
  assert.equal(problem.action, null);
});

// ---- Arrange

test('Arrange keeps a 37 degree instance at 37 degrees and says how many it arranged', async () => {
  const page = await openPage();
  await addParts(page, [['Bracket.stl', contractPart('bracket.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 3);
  await enterLayout(page);
  const [a] = page.layout.model().instances;
  page.layout.place([{ id: a.id, x: a.x, y: a.y, angle: 37.4 }]);
  await page.layout.endDrag();
  await settleAll(page);
  assert.equal(inst(page, 0).angle, 37, 'a turn is kept to a whole degree when the drag ends');
  const lay = inst(page, 0).lay;
  await page.layout.arrange();
  await settleAll(page);
  assert.equal(inst(page, 0).angle, 37);
  assert.deepEqual(inst(page, 0).lay, lay);
  assert.deepEqual(page.layout.model().notes.map((n) => n.what), ['Arranged 3 instances.']);
  assert.deepEqual(page.layout.model().problems, []);
});

// The final review, round 1: a green note of what the wizard did goes at the user's first move or
// turn, from the first movement, so it never stands beside a problem the user has made since.
for (const how of ['moved', 'turned']) {
  test(`the green note "Arranged 3 instances." goes once the user has ${how} an instance`, async () => {
    const page = await openPage();
    await addParts(page, [['Bracket.stl', contractPart('bracket.stl')]]);
    page.parts.setQuantity(page.parts.rows()[0].key, 3);
    await enterLayout(page);
    await page.layout.arrange();
    await settleAll(page);
    assert.deepEqual(page.layout.model().notes.map((n) => n.what), ['Arranged 3 instances.']);
    const [a, b] = page.layout.model().instances;
    // during the drag, before it ends
    if (how === 'moved') page.layout.place([{ id: a.id, x: b.x, y: b.y }]);
    else page.layout.place([{ id: a.id, x: a.x, y: a.y, angle: a.angle + 10 }]);
    assert.deepEqual(page.layout.model().notes, []);
    await page.layout.endDrag();
    await settleAll(page);
    assert.deepEqual(page.layout.model().notes, []);
    if (how === 'moved') assert.equal(page.layout.model().problems.length, 1);
  });
}

test('Arrange that cannot fit everything says so, and offers to lay them the best way when that would fit all', async () => {
  const page = await openPage();
  await addParts(page, [['Rod.stl', lyingRod()]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 18);
  await enterLayout(page);
  // they arrive standing on an end, their best way, and all fit
  assert.deepEqual(page.layout.model().problems, []);
  assert.equal(page.layout.model().holds, null);
  page.layout.selectAll();
  await page.layout.model().link.run();      // Put back as modelled: lying on their sides
  await settleAll(page);
  await page.layout.arrange();
  await settleAll(page);
  const m = page.layout.model();
  const [note] = m.notes;
  assert.equal(note.kind, 'error');
  assert.match(note.what, /^Arrange placed (\d+) of 18 instances; (\d+) instances do not fit and wait beside the plate\.$/);
  assert.equal(note.todo, 'Arrange keeps how each instance lies. With 18 instances laid the best way, everything would fit. Or lower some quantities and print the rest later.');
  assert.deepEqual(note.actions.map((a) => a.label), ['Lay them the best way: all fit', 'Back to Parts']);
  assert.equal(m.status.ok, false);
  assert.match(m.status.first, /^\d+ instances do not fit on the plate\.$/);
  assert.equal(page.store.get().layoutProblem, m.status.first);
  // the instances Arrange left beside the plate have no message of their own
  assert.deepEqual(m.problems, []);
  page.layout.clearSelection();
  assert.match(page.layout.model().selection.text, /^\d+ instances on the plate, \d+ beside it\.$/);
  await note.actions[0].run();
  await settleAll(page);
  assert.deepEqual(page.layout.model().problems, []);
  assert.deepEqual(page.layout.model().notes.map((n) => n.what), ['Laid 18 instances the best way and arranged again: every instance now fits.']);
  assert.equal(page.store.get().layoutProblem, null);
});

// ---- laying an instance down

test('a lay-down that still fits says nothing; one that no longer fits is moved to the nearest free spot, and says so in green', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  const [a, b] = page.layout.model().instances;
  // stand the first on its 30 mm by 10 mm side, alone in the plate's corner: it fits
  await moveTo(page, a.id, 40, 40);
  await page.layout.layOnNormal(a.id, [1, 0, 0], { only: true });
  await settleAll(page);
  assert.deepEqual(page.layout.model().notes, []);
  assert.deepEqual([inst(page, 0).x, inst(page, 0).y], [40, 40]);
  // the second, 2 mm from the first's new footprint once stood on its side: it is moved
  await moveTo(page, b.id, 40 + 5 + 2 + 20, 40);
  await page.layout.layOnNormal(b.id, [0, -1, 0], { only: true });
  await settleAll(page);
  const note = page.layout.model().notes[0];
  assert.equal(note.kind, 'ok');
  assert.equal(note.what, 'Spacer #2 no longer fitted where it stood, so it was moved to the nearest free spot.');
  assert.deepEqual(page.layout.model().problems, []);
  assert.deepEqual([inst(page, 0).x, inst(page, 0).y], [40, 40], 'laying down never moves another instance');
});

test('a lay-down with no free spot waits beside the plate, in amber, the others where they were', async () => {
  const page = await openPage();
  await addParts(page, [['Slab.stl', boxPart('slab', [10, 250, 200])]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  // they arrive lying flat (200 by 250); stand them on the 10 mm side, as modelled, side by side
  page.layout.selectAll();
  await page.layout.model().link.run();
  await settleAll(page);
  const [a, b] = page.layout.model().instances;
  page.layout.place([{ id: a.id, x: 170, y: 160 }, { id: b.id, x: 240, y: 160 }]);
  await page.layout.endDrag();
  await settleAll(page);
  assert.deepEqual(page.layout.model().problems, []);
  const before = [inst(page, 0).x, inst(page, 0).y];
  await page.layout.layOnNormal(b.id, [-1, 0, 0], { only: true });   // flat: 200 by 250, no room either side of the first
  await settleAll(page);
  const note = page.layout.model().notes[0];
  assert.equal(note.kind, 'warn');
  assert.equal(note.what, 'Slab #2 no longer fits on the plate and waits beside it.');
  assert.equal(note.todo, 'No spot on the plate is free for it lying this way. The other instances stay where you put them; press Arrange to make room.');
  assert.deepEqual([inst(page, 0).x, inst(page, 0).y], before);
  assert.equal(inst(page, 1).beside, true);
  assert.deepEqual(page.layout.model().problems, []);
  assert.equal(page.layout.model().status.first, '1 instance does not fit on the plate.');
});

test('an instance beside the plate that no message accounts for, on a page opened again, has its own message with Arrange, and holds Next', async () => {
  const b = browser();
  const page = await openPage(b);
  await addParts(page, [['Slab.stl', boxPart('slab', [10, 250, 200])]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  page.layout.selectAll();
  await page.layout.model().link.run();
  await settleAll(page);
  const [a, c] = page.layout.model().instances;
  page.layout.place([{ id: a.id, x: 170, y: 160 }, { id: c.id, x: 240, y: 160 }]);
  await page.layout.endDrag();
  await settleAll(page);
  await page.layout.layOnNormal(c.id, [-1, 0, 0], { only: true });
  await settleAll(page);
  assert.equal(inst(page, 1).beside, true);
  // the lay-down's message is not kept: opened again, nothing else accounts for the instance
  const again = await reopened(b, page);
  assert.deepEqual(again.layout.model().notes, []);
  const [problem] = again.layout.model().problems;
  assert.equal(problem.what, 'Slab #2 waits beside the plate: no spot on the plate is free for it.');
  assert.equal(problem.todo, 'Press Arrange to make room, or lower some quantities and print the rest later.');
  assert.equal(problem.action.label, 'Arrange');
  assert.deepEqual(problem.instances, [ids(again)[1]]);
  assert.equal(statusOf(again).ok, false);
  assert.equal(statusOf(again).first, problem.what);
  assert.equal(again.store.get().layoutProblem, problem.what);
});

test('Arrange that cannot fit everything with every instance already lying its best way offers no lay-down', async () => {
  const page = await openPage();
  await addParts(page, [['Slab.stl', boxPart('slab', [10, 250, 200])]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);                     // they arrive flat, 200 by 250: one fits
  const [note] = page.layout.model().notes;
  assert.equal(note.what, 'Arrange placed 1 of 2 instances; 1 instance does not fit and waits beside the plate.');
  assert.equal(note.todo, 'Lower some quantities and print the rest later, or turn or lay instances another way to make room.');
  assert.deepEqual(note.actions.map((x) => x.label), ['Back to Parts']);
  await note.actions[0].run();
  assert.equal(page.store.get().step, 'parts');
});

test('several instances laid down at once: those moved are counted in green, those beside in amber', async () => {
  const page = await openPage();
  await addParts(page, [['Rod.stl', lyingRod()]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);                     // standing on an end, 20 by 20
  const [a, c] = page.layout.model().instances;
  page.layout.place([{ id: a.id, x: 100, y: 160 }, { id: c.id, x: 100, y: 190 }]);   // 10 mm apart
  await page.layout.endDrag();
  await settleAll(page);
  page.layout.selectAll();
  await page.layout.model().link.run();        // Put back as modelled: lying along y, 200 long, on top of each other
  await settleAll(page);
  const [moved] = page.layout.model().notes;
  assert.equal(moved.kind, 'ok');
  assert.match(moved.what, /^[12] instances? no longer fitted where they stood and moved to the nearest free spots\.$/);
  assert.deepEqual(page.layout.model().problems, []);
  page.parts.setQuantity(page.parts.rows()[0].key, 18);
  page.store.set({ step: 'parts' });
  await enterLayout(page);
  page.layout.selectAll();
  await page.layout.autoOrient();              // all standing again
  await settleAll(page);
  page.layout.selectAll();
  await page.layout.model().link.run();        // 18 lying on their sides: not all find a spot
  await settleAll(page);
  const [beside] = page.layout.model().notes;
  assert.equal(beside.kind, 'warn');
  assert.match(beside.what, /^(\d+) instances no longer fit on the plate and wait beside it\.$/);
  assert.equal(beside.todo, 'No spot on the plate is free for them lying this way. The other instances stay where you put them; press Arrange to make room.');
});

test('an empty plate says how to fill it', async () => {
  const page = await openPage();
  await enterLayout(page);
  assert.deepEqual(statusOf(page), { ok: true, first: 'No instances yet: add parts on the Parts step.' });
  assert.equal(page.layout.model().holds, null);
});

test('Auto-orient that leaves an instance across an edge, with nothing too close, arranges the plate again', async () => {
  const page = await openPage();
  await addParts(page, [['Slab.stl', boxPart('slab', [10, 250, 200])]]);
  await enterLayout(page);
  page.layout.select(ids(page)[0]);
  await page.layout.model().link.run();        // as modelled: 10 by 250 on the plate
  await settleAll(page);
  await moveTo(page, ids(page)[0], 320, 160);  // by the right edge, still on the plate
  page.layout.clearSelection();
  assert.deepEqual(page.layout.model().problems, []);
  await page.layout.autoOrient();              // flat, 200 wide about x = 320: across the right edge
  await settleAll(page);
  assert.deepEqual(page.layout.model().notes.map((n) => n.what), ['Arranged the plate again to make room.']);
  assert.deepEqual(page.layout.model().problems, []);
});

test('the messages about moves go when the user leaves the step; a problem stays', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  await page.layout.arrange();
  await settleAll(page);
  assert.equal(page.layout.model().notes.length, 1);
  const [a, b] = page.layout.model().instances;
  await moveTo(page, b.id, a.x, a.y + 32);
  page.store.set({ step: 'settings' });
  await settleAll(page);
  assert.deepEqual(page.layout.model().notes, []);
  assert.equal(page.layout.model().problems.length, 1);
  assert.ok(page.store.get().layoutProblem);
});

test('Auto-orient lays every instance its best way when none is selected, and arranges the plate again when it must', async () => {
  const page = await openPage();
  await addParts(page, [['Slab.stl', boxPart('slab', [10, 250, 200])]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  page.layout.selectAll();
  await page.layout.model().link.run();
  await settleAll(page);
  const [a, b] = page.layout.model().instances;
  page.layout.place([{ id: a.id, x: 170, y: 160 }, { id: b.id, x: 240, y: 160 }]);
  await page.layout.endDrag();
  page.layout.clearSelection();
  await settleAll(page);
  await page.layout.autoOrient();
  await settleAll(page);
  const m = page.layout.model();
  assert.ok(m.instances.every((i) => Math.abs(downOf(i.lay)[0]) > 0.999), 'both lie flat on a large face');
  assert.deepEqual(m.notes.map((n) => n.what), ['Arranged the plate again to make room.', 'Arrange placed 1 of 2 instances; 1 instance does not fit and waits beside the plate.']);
});

test('an instance Auto-orient lays down that is then too long for the plate is turned to fit', async () => {
  const page = await openPage();
  await addParts(page, [['Rib.stl', boxPart('rib', [353, 10, 10])]]);
  await enterLayout(page);
  page.layout.select(ids(page)[0]);
  // stood on an end (too tall: 353 mm), square to the plate
  await page.layout.layOnNormal(ids(page)[0], [-1, 0, 0]);
  await settleAll(page);
  page.layout.place([{ id: ids(page)[0], x: 170, y: 160, angle: 0 }]);
  await page.layout.endDrag();
  await settleAll(page);
  assert.equal(page.layout.model().problems[0].action.label, 'Auto-orient');
  await page.layout.model().problems[0].action.run();
  await settleAll(page);
  assert.equal(Math.round(page.layout.plateAngle(ids(page)[0])) % 90 !== 0, true, 'turned off the square');
  assert.deepEqual(page.layout.model().problems, []);
});

// ---- supports and the spacing

// ---- another printer type or nozzle (unit 2W3; several printers' details, "Which printer a plate
// starts on (the wizard)")

const SMALL = { name: 'Bambu Lab X1 Carbon 0.4 nozzle', printable_area: [[0, 0], [256, 0], [256, 256], [0, 256]], printable_height: 250 };

test('another printer type keeps every instance where it was measured from the plate\'s centre, stored so, and the figures follow', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  const before = page.layout.model().instances.map(({ x, y }) => [x, y]);
  page.store.set({ printer: SMALL });
  await settleAll(page);
  const after = page.layout.model().instances.map(({ x, y }) => [x, y]);
  assert.deepEqual(after, before.map(([x, y]) => [x - 42, y - 32]));
  assert.deepEqual(page.storage.plate().instances.map(({ x, y }) => [x, y]), after);
  assert.equal(page.layout.model().figures, '256 × 256 mm, up to 250 mm tall, 5 mm apart');
});

// The same printer as the table gives it, with the corner of its plate it keeps clear.
const CORNER = { ...SMALL, keep_clear: [[0, 0], [18, 0], [18, 28], [0, 28]] };

test('an instance near the corner the printer keeps clear is named with Arrange as its button, which takes it off', async () => {
  const page = await openPage();
  page.store.set({ printer: CORNER });
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  await enterLayout(page);
  await moveTo(page, inst(page, 0).id, 30, 25);
  const [problem] = page.layout.model().problems;
  assert.equal(problem.what, 'Spacer #1 is too close to the plate\'s front left corner, which must stay empty on this printer.');
  assert.equal(problem.todo, 'Drag it away, or press Arrange.');
  assert.equal(problem.action.label, 'Arrange');
  await problem.action.run();
  await settleAll(page);
  assert.deepEqual(page.layout.model().problems, []);
});

test('a part that reaches the corner wherever it lies is turned on arrival; turned back, Turn it to fit turns it', async () => {
  const page = await openPage();
  page.store.set({ printer: CORNER });
  await addParts(page, [['Lid.stl', boxPart('lid', [240, 225, 5])]]);
  await enterLayout(page);
  assert.equal(inst(page, 0).angle, 90);
  assert.deepEqual(page.layout.model().problems, []);
  page.layout.place([{ id: inst(page, 0).id, x: 128, y: 128, angle: 0 }]);
  await page.layout.endDrag();
  await settleAll(page);
  const [problem] = page.layout.model().problems;
  assert.equal(problem.what, 'Lid #1 does not fit as it is turned: the plate\'s front left corner must stay empty on this printer.');
  assert.equal(problem.todo, 'Press Turn it to fit to turn it and arrange the plate again.');
  assert.equal(problem.action.label, 'Turn it to fit');
  await problem.action.run();
  await settleAll(page);
  assert.equal(inst(page, 0).angle, 90);
  assert.deepEqual(page.layout.model().problems, []);
});

test('a part no turn keeps off the corner says to lay it another way, with no button, and Arrange does not count it', async () => {
  const page = await openPage();
  page.store.set({ printer: CORNER });
  await addParts(page, [['Lid.stl', boxPart('lid', [245, 245, 5])]]);
  await enterLayout(page);
  const { problems } = page.layout.model();
  assert.deepEqual(problems.map(({ todo, action }) => [todo, action]), [['Lay it down another way.', null]]);
});

// What a listener of the layout last read, as the Layout step draws: only when it is told.
function lastTold(page) {
  const told = { figures: null };
  page.layout.subscribe(() => { told.figures = page.layout.model().figures; });
  return told;
}

test('on an empty plate, a printer type whose size arrives while the step is shown is told to the step', async () => {
  const page = await openPage();
  await enterLayout(page);
  const told = lastTold(page);
  page.store.set({ printer: SMALL });
  await settleAll(page);
  assert.equal(told.figures, '256 × 256 mm, up to 250 mm tall, 5 mm apart');
});

test('on an empty plate, a setting that changes the spacing is told to the step', async () => {
  const page = await openPage();
  await enterLayout(page);
  const told = lastTold(page);
  const plate = page.storage.plate();
  await page.storage.update({ settings: { ...plate.settings, changes: { enable_support: '1' } } });
  page.layout.settingsChanged();
  await settleAll(page);
  assert.equal(told.figures, '340 × 320 mm, up to 340 mm tall, 12 mm apart');
});

// Holds the worker's next answer to `question` until let go: {asked, letGo()}.
function heldAnswer(page, question) {
  const real = page.geometry[question];
  const held = {};
  held.asked = new Promise((asked) => {
    page.geometry[question] = async (...args) => {
      page.geometry[question] = real;
      asked();
      await new Promise((go) => { held.letGo = go; });
      return real.apply(page.geometry, args);
    };
  });
  return held;
}

const DROPPED = { x: 170, y: 160 };
for (const [what, question, change] of [
  ['Arrange', 'arrange', (page) => page.layout.arrange()],
  ['Auto-orient', 'fit', (page) => page.layout.autoOrient()],
  ['a lay-down', 'settle', (page, id) => page.layout.layOnNormal(id, [1, 0, 0], { only: true })],
]) {
  test(`an instance dragged while ${what} is worked out stays where the user dropped it`, async () => {
    const page = await openPage();
    await addParts(page, [['rod.stl', lyingRod()]]);
    page.parts.setQuantity(page.parts.rows()[0].key, 2);
    await enterLayout(page);
    const [a] = page.layout.model().instances;
    if (question === 'fit') await page.layout.layOnNormal(a.id, [1, 0, 0]);
    await settleAll(page);
    const held = heldAnswer(page, question);
    const working = change(page, a.id);
    await held.asked;
    page.layout.place([{ id: a.id, ...DROPPED }]);
    const dropped = page.layout.endDrag();
    held.letGo();
    await Promise.all([working, dropped]);
    await settleAll(page);
    const now = page.layout.model().instances.find((i) => i.id === a.id);
    assert.deepEqual({ x: now.x, y: now.y }, DROPPED);
    assert.deepEqual(page.layout.model().notes.filter((n) => n.kind === 'ok'), []);
    const kept = page.storage.plate().instances[0];
    assert.deepEqual({ x: kept.x, y: kept.y }, DROPPED);
  });
}

test('the instances not dragged take the places Arrange found, and one then too close to the dragged one is named', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  const [a, b] = page.layout.model().instances;
  const place = { x: b.x, y: b.y };
  await moveTo(page, b.id, 60, 60);
  await moveTo(page, a.id, 60, 200);
  const held = heldAnswer(page, 'arrange');
  const working = page.layout.arrange();
  await held.asked;
  page.layout.place([{ id: a.id, ...place }]);
  const dropped = page.layout.endDrag();
  held.letGo();
  await Promise.all([working, dropped]);
  await settleAll(page);
  const [first, second] = page.layout.model().instances;
  assert.deepEqual({ x: first.x, y: first.y }, place);
  assert.notDeepEqual({ x: second.x, y: second.y }, { x: 60, y: 60 }, 'the other took its place');
  assert.equal(page.layout.model().problems.length, 1, 'the check says what is wrong');
  assert.equal(page.layout.model().problems[0].instances.length, 2);
});

test('the fit on another printer type checks each instance moved by the difference of the two centres, and moves none', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 3);
  await enterLayout(page);
  const where = page.layout.model().instances.map(({ x, y }) => [x, y]);
  // all three fit the small plate once moved by the centres' difference (42, 32)
  assert.deepEqual(await page.layout.fitOn(SMALL), { outside: 0, total: 3 });
  // one moved to the H2S plate's right edge lies past the small plate's once moved
  await moveTo(page, page.layout.model().instances[0].id, 320, 160);
  assert.deepEqual(await page.layout.fitOn(SMALL), { outside: 1, total: 3 });
  // the plate's own instances never move for it
  assert.deepEqual(page.layout.model().instances.slice(1).map(({ x, y }) => [x, y]), where.slice(1));
  assert.equal(page.layout.model().figures.startsWith('340 × 320 mm'), true);
});

test('laid out for a printer chosen on the Send step: the line with Go back, which restores the printer before', async () => {
  const page = await openPage();
  await enterLayout(page);
  const shop = { printer: 'p1000000000000001', name: 'Shop H2S', model: 'Bambu Lab H2S' };
  const hf6 = { diameter_mm: 0.6, flow: 'high_flow' };
  page.store.set({ plate: {
    target: { printer: 'p1000000000000003', name: 'Alex X1C', model: 'Bambu Lab X1 Carbon' }, nozzle: { diameter_mm: 0.4, flow: 'standard' },
    laidOutFor: { name: 'Alex X1C', fromName: 'Shop H2S', from: { target: shop, nozzle: hf6 } },
  } });
  await settleAll(page);
  const [note] = page.layout.model().notes;
  assert.deepEqual([note.kind, note.what, note.actions.map((a) => a.label)],
    ['info', 'Laid out for Alex X1C, chosen on the Send step.', ['Go back to Shop H2S']]);
  note.actions[0].run();
  await settleAll(page);
  const { plate } = page.store.get();
  assert.deepEqual([plate.target, plate.nozzle, plate.laidOutFor], [shop, hf6, null]);
  assert.deepEqual(page.layout.model().notes, []);
});

test('the fit on another printer type with no instance is every instance fitting', async () => {
  const page = await openPage();
  await enterLayout(page);
  assert.deepEqual(await page.layout.fitOn(SMALL), { outside: 0, total: 0 });
});

test('the plate\'s target gone before a slice is said under the view, naming who removed it, until the target is chosen again', async () => {
  const page = await openPage();
  await enterLayout(page);
  page.store.set({ plate: { target: { printer: 'p1', name: 'Shop H2S' }, targetGone: { name: 'Garage H2S', by: 'Sam Rivera' } } });
  await settleAll(page);
  assert.deepEqual(page.layout.model().notes.map((n) => [n.kind, n.what]),
    [['info', 'Sam Rivera removed Garage H2S. The parts are now laid out for Shop H2S.']]);
  page.store.set({ plate: { targetGone: null } });
  await settleAll(page);
  assert.deepEqual(page.layout.model().notes, []);
});

test('turning supports on after arranging moves nothing: the instances now too close get the usual message', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  const [a, b] = page.layout.model().instances;
  await moveTo(page, b.id, a.x, a.y + 37);     // 7 mm apart
  assert.deepEqual(page.layout.model().problems, []);
  const where = page.layout.model().instances.map(({ x, y }) => [x, y]);
  const plate = page.storage.plate();
  await page.storage.update({ settings: { ...plate.settings, changes: { enable_support: '1' } } });
  page.layout.settingsChanged();
  await settleAll(page);
  assert.deepEqual(page.layout.model().instances.map(({ x, y }) => [x, y]), where);
  assert.deepEqual(problemWhats(page), ['Spacer #1 and Spacer #2 are 7 mm apart; instances need 12 mm between them with supports on.']);
  assert.equal(page.layout.model().figures, '340 × 320 mm, up to 340 mm tall, 12 mm apart');
});

test('a raft asks for 8 mm between instances and takes its own height off the printer\'s, on each nozzle its own', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  const [a, b] = page.layout.model().instances;
  await moveTo(page, b.id, a.x, a.y + 37);     // 7 mm apart
  assert.deepEqual(page.layout.model().problems, []);
  const plate = page.storage.plate();
  await page.storage.update({ settings: { ...plate.settings, changes: { enable_support: '0', raft_layers: '3', raft_contact_distance: '0.24' } } });
  page.layout.settingsChanged();
  await settleAll(page);
  assert.deepEqual(problemWhats(page), ['Spacer #1 and Spacer #2 are 7 mm apart; instances need 8 mm between them with a raft.']);
  // 0.2 first layer + 2 × 0.45 (0.75 of the 0.6 mm nozzle) + 0.24 gap = 1.34 mm, cut to a tenth
  assert.equal(page.layout.model().figures, '340 × 320 mm, up to 338.6 mm tall, 8 mm apart');
  const lift = (entry) => raftLiftFor(page.store.get(), { raft_layers: '3', raft_contact_distance: '0.24' }, entry);
  assert.ok(Math.abs(lift(SMALL) - 1.04) < 1e-9, 'the 0.4 mm nozzle read from the entry\'s name');
  assert.ok(Math.abs(lift({ name: 'Any', nozzle_diameter_mm: 0.4 }) - 1.04) < 1e-9, 'and from its own figure');
  assert.equal(raftLiftFor(page.store.get(), {}, SMALL), 0);
  assert.equal(W.TOO_TALL('Post #1', 338.7, 'mm', 338.66, true).what, 'Post #1 stands 338.7 mm tall; the printer prints up to 338.6 mm on a raft.');
});

// ---- the selection

test('the selection line: one instance\'s name, footprint and height in its part\'s units; several move and turn together', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(page.parts.rows()[0].key, 2);
  await enterLayout(page);
  page.layout.select(ids(page)[0]);
  assert.deepEqual(page.layout.model().selection, { strong: 'Spacer #1', text: ' 40 × 30 mm, 10 mm tall' });
  page.layout.select(ids(page)[1], 'toggle');
  assert.deepEqual(page.layout.model().selection, { strong: '2 instances', text: ' move and turn together' });
  page.layout.clearSelection();
  assert.deepEqual(page.layout.model().selection, { text: '2 instances on the plate.' });
  page.layout.selectAll();
  assert.deepEqual(page.layout.model().selected, ids(page));
});

test('the link: nothing when the instance lies as modelled and that is its best way', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  await enterLayout(page);
  page.layout.select(ids(page)[0]);
  assert.equal(page.layout.model().link, null);
});

test('the link: "Put back as modelled" for an instance laid on a third face, neither as modelled nor its best way', async () => {
  const page = await openPage();
  await addParts(page, [['Slab.stl', boxPart('slab', [10, 250, 200])]]);
  await enterLayout(page);                     // flat on its 200 by 250 face, its best way
  const [a] = ids(page);
  page.layout.select(a);
  assert.equal(page.layout.model().link.label, 'Put back as modelled');
  await page.layout.layOnNormal(a, [0, 1, 0]); // on its end, 10 by 200: neither way
  await settleAll(page);
  page.layout.select(a);
  assert.equal(page.layout.model().link.label, 'Put back as modelled');
  await page.layout.model().link.run();
  await settleAll(page);
  assert.ok(Math.abs(downOf(inst(page, 0).lay)[2]) > 0.999, 'as modelled');
  assert.equal(page.layout.model().link.label, 'Lay it the best way');
});

test('the patches of a selected instance\'s part, found once', async () => {
  const page = await openPage();
  await addParts(page, [['Bracket.stl', contractPart('bracket.stl')]]);
  await enterLayout(page);
  const patches = await page.layout.patches(ids(page)[0]);
  assert.ok(patches.length >= 4);
  assert.ok(patches.every((p) => ['hull', 'box'].includes(p.kind) && p.normal.length === 3 && typeof p.height === 'number'));
  const posted = page.worker.posted.filter((m) => m.message.op === 'faces').length;
  await page.layout.patches(ids(page)[0]);
  assert.equal(page.worker.posted.filter((m) => m.message.op === 'faces').length, posted);
});

test('a lay-down answered before the worker returns the faces: no patches until then, then the patches', async () => {
  const page = await openPage();
  await addParts(page, [['Bracket.stl', contractPart('bracket.stl')]]);
  await enterLayout(page);
  const [a] = ids(page);
  page.layout.select(a);
  page.worker.hold('faces');
  let shown = null;
  const asked = page.layout.patches(a).then((list) => { shown = list; });
  await page.layout.layOnNormal(a, [1, 0, 0]);
  await settleAll(page);
  assert.ok(Math.abs(downOf(inst(page, 0).lay)[0] - 1) < 1e-9, 'the lay-down is done');
  assert.ok(page.worker.posted.some((m) => m.message.op === 'faces'), 'the faces were asked for');
  assert.equal(shown, null, 'no patches while the worker has not returned the faces');
  page.worker.release();
  await asked;
  assert.ok(shown.length >= 4);
  assert.deepEqual(await page.layout.patches(a), shown, 'the part\'s patches, for the instance as it now lies');
  assert.deepEqual(page.panel.notices, []);
});

test('a move to a place that is not a number is not taken', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  await enterLayout(page);
  const before = inst(page, 0);
  for (const bad of [{ x: Number.NaN }, { y: Infinity }, { angle: Number.NaN }, { x: '10' }]) {
    page.layout.place([{ id: before.id, x: before.x, y: before.y, ...bad }]);
    await page.layout.endDrag();
    await settleAll(page);
  }
  assert.deepEqual([inst(page, 0).x, inst(page, 0).y, inst(page, 0).angle], [before.x, before.y, before.angle]);
  assert.deepEqual(page.panel.notices, []);
  assert.equal(statusOf(page).first, '✓ Spacer #1 fits the plate.');
});

// ---- a worker that fails

test('a worker that has failed as a whole ends in its notification, never a frozen step', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  page.worker.fail(new Error('gone'));
  await enterLayout(page);
  const notice = page.panel.notices.find((n) => n.key === 'layout:wizard.layout_failed');
  assert.ok(notice);
  assert.equal(notice.what, 'Something went wrong inside PenguinSlicer.');           // the service's words
  assert.equal(notice.todo, 'Tell PenguinSlicer developers what you were doing when it happened.');
});

// ---- the same face down for every instance of a part (the owner's review, item 30): a lay on a
// face and Auto-orient carry to every instance of the part; with Alt held only the selected
// instances change. Each other instance is laid again where it stands, keeping its own turn, and
// nothing moves by itself.

const ofPart = (page, key) => page.layout.model().instances.filter((i) => i.part === key);
const keyNamed = (page, start) => page.parts.rows().find((r) => r.name.startsWith(start)).key;
const lies = (i, normal) => downOf(i.lay).every((v, k) => Math.abs(v - normal[k]) < 1e-9);
// A tile 60 by 60 mm and 4 mm thick, modelled flat, which is its best way.
const tilePart = () => boxPart('tile', [60, 60, 4]);

// Three spacers and a bracket, the second spacer turned 30 degrees in place by the rotation handle.
async function spacersAndBracket(b = browser()) {
  const page = await openPage(b);
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')], ['Bracket.stl', contractPart('bracket.stl')]]);
  const spacer = keyNamed(page, 'Spacer');
  page.parts.setQuantity(spacer, 3);
  await enterLayout(page);
  const second = ofPart(page, spacer)[1];
  page.layout.place([{ id: second.id, x: second.x, y: second.y, angle: second.angle + 30 }]);
  await page.layout.endDrag();
  await settleAll(page);
  return { page, spacer, bracket: keyNamed(page, 'Bracket') };
}

// Three tiles stood on an edge (a lay carried to all three) and placed on a diagonal, 50 mm apart
// each way: clear of one another standing, overlapping once flat again.
async function standingTiles(page, places = [[100, 100], [150, 150], [200, 200]]) {
  const tile = keyNamed(page, 'Tile');
  const [first] = ofPart(page, tile);
  await page.layout.layOnNormal(first.id, [1, 0, 0]);
  await settleAll(page);
  page.layout.place(ofPart(page, tile).map((i, n) => ({ id: i.id, x: places[n][0], y: places[n][1] })));
  await page.layout.endDrag();
  await settleAll(page);
  assert.ok(ofPart(page, tile).every((i) => lies(i, [1, 0, 0])), 'every tile stands on its edge');
  assert.deepEqual(page.layout.model().problems, []);
  return tile;
}

test('a click on a patch lays every instance of the part on that face, each where it stands with its own turn, and no instance of another part', async () => {
  const { page, spacer } = await spacersAndBracket();
  const before = placed(page);
  const [first] = ofPart(page, spacer);
  page.layout.select(first.id);
  await page.layout.layOnNormal(first.id, [1, 0, 0]);
  await settleAll(page);
  const after = placed(page);
  after.forEach((now, n) => {
    const was = before[n];
    if (now.part !== spacer) { assert.deepEqual(now, was, 'an instance of another part is untouched'); return; }
    assert.deepEqual(now.lay, layOnFace(was.lay, [1, 0, 0]), 'laid as a lay on that face lays the instance clicked');
    assert.equal(now.angle, was.angle, 'its own turn about the vertical kept');
    assert.deepEqual([now.x, now.y], [was.x, was.y], 'where it stood, about its own centre');
  });
  assert.equal(after.filter((i) => i.part === spacer && lies(i, [1, 0, 0])).length, 3);
  assert.deepEqual(page.layout.model().problems, []);
  assert.deepEqual(page.layout.model().notes, []);
  assert.deepEqual(page.layout.model().selected, [first.id], 'the selection stays the instance clicked');
});

test('with Alt held, a click on a patch lays only the instance clicked', async () => {
  const { page, spacer } = await spacersAndBracket();
  const before = placed(page);
  const [first] = ofPart(page, spacer);
  await page.layout.layOnNormal(first.id, [1, 0, 0], { only: true });
  await settleAll(page);
  const after = placed(page);
  assert.ok(lies(page.layout.model().instances[0], [1, 0, 0]));
  assert.deepEqual(after.slice(1), before.slice(1), 'every other instance as it was');
});

test('a lay carried to every instance of a part is one change: stored in one write, and the plate opened again has the new lays', async () => {
  const b = browser();
  const { page, spacer } = await spacersAndBracket(b);
  const writes = [];
  const update = page.storage.update;
  page.storage.update = (patch) => { if ('instances' in patch) writes.push(patch.instances); return update.call(page.storage, patch); };
  await page.layout.layOnNormal(ofPart(page, spacer)[0].id, [0, 1, 0]);
  await settleAll(page);
  page.storage.update = update;
  assert.equal(writes.length, 1, 'one write of the instances');
  assert.deepEqual(writes[0], placed(page));
  assert.deepEqual(page.storage.plate().instances, placed(page));
  const again = await reopened(b, page);
  assert.deepEqual(placed(again), placed(page));
  assert.equal(ofPart(again, spacer).filter((i) => lies(i, [0, 1, 0])).length, 3);
});

test('a carried lay moves nothing: the check runs after it, and the instances then too close turn red with the usual message and Arrange', async () => {
  const page = await openPage();
  await addParts(page, [['Tile.stl', tilePart()]]);
  page.parts.setQuantity(keyNamed(page, 'Tile'), 3);
  await enterLayout(page);
  const tile = await standingTiles(page);
  const [a, b, c] = ofPart(page, tile);
  await page.layout.layOnNormal(a.id, [0, 0, -1]);   // flat again, 60 by 60
  await settleAll(page);
  const m = page.layout.model();
  const [, b2, c2] = ofPart(page, tile);
  assert.ok(ofPart(page, tile).every((i) => lies(i, [0, 0, -1])), 'all three flat');
  assert.deepEqual([b2.x, b2.y, c2.x, c2.y], [b.x, b.y, c.x, c.y], 'the other two stay where they stood');
  // the instance clicked follows the rule of a lay-down: moved to the nearest free spot
  assert.deepEqual(m.notes.map((n) => [n.kind, n.what]), [['ok', 'Tile #1 no longer fitted where it stood, so it was moved to the nearest free spot.']]);
  assert.equal(m.problems.length, 1);
  assert.match(m.problems[0].what, /^Tile #2 and Tile #3 are [\d.]+ mm apart; instances need 5 mm between them with supports off\.$/);
  assert.equal(m.problems[0].action.label, 'Arrange');
  assert.deepEqual([...m.marked].sort(), [b.id, c.id].sort());
  assert.equal(m.status.ok, false);
  assert.equal(page.store.get().layoutProblem, m.problems[0].what);
  // its button arranges, as any too-close message's does
  await m.problems[0].action.run();
  await settleAll(page);
  assert.deepEqual(page.layout.model().problems, []);
  assert.ok(ofPart(page, tile).every((i) => lies(i, [0, 0, -1])));
});

test('instances of the part waiting beside the plate are laid the new way and wait there still, so that the next Arrange places them that way', async () => {
  const page = await openPage();
  await addParts(page, [['Slab.stl', boxPart('slab', [10, 250, 200])]]);
  const slab = keyNamed(page, 'Slab');
  page.parts.setQuantity(slab, 2);
  await enterLayout(page);                     // flat, 200 by 250: one on the plate, one beside it
  const [onPlate, waiting] = page.layout.model().instances;
  assert.deepEqual([onPlate.beside, waiting.beside], [false, true]);
  await page.layout.layOnNormal(onPlate.id, [0, 0, -1]);   // stood as modelled: 10 by 250
  await settleAll(page);
  const [, w] = page.layout.model().instances;
  assert.ok(lies(w, [0, 0, -1]), 'the waiting instance is laid the new way');
  assert.equal(w.beside, true, 'and still waits beside the plate: nothing is put on the plate by itself');
  assert.ok(w.bounds[0] > page.layout.model().printer.max[0], 'wholly beside it');
  assert.deepEqual(page.layout.model().problems, []);
  await page.layout.arrange();
  await settleAll(page);
  const m = page.layout.model();
  assert.ok(m.instances.every((i) => !i.beside && lies(i, [0, 0, -1])), 'Arrange places both, as modelled');
  assert.deepEqual(m.problems, []);
});

test('an instance beside the plate that a carried lay makes wider stays wholly beside the plate, not across its edge', async () => {
  const page = await openPage();
  // a slab 10 by 250 by 300 mm, modelled standing on its 10 by 250 mm edge: 25 of them standing
  // fill the plate's width, and three wait beside it
  await addParts(page, [['Slab.stl', boxPart('slab', [10, 250, 300])]]);
  const slab = keyNamed(page, 'Slab');
  page.parts.setQuantity(slab, 25);
  await enterLayout(page);                     // they arrive flat, 250 by 300: one fits
  const flat = downOf(page.layout.model().instances[0].lay);
  await page.layout.layOnNormal(page.layout.model().instances[0].id, [0, 0, -1]);   // all stood up
  await settleAll(page);
  await page.layout.arrange();
  await settleAll(page);
  const waiting = page.layout.model().instances.filter((i) => i.beside).map((i) => i.id);
  assert.ok(waiting.length > 0 && waiting.length < 25, `${waiting.length} wait beside the plate`);
  const onPlate = page.layout.model().instances.find((i) => !i.beside);
  await page.layout.layOnNormal(onPlate.id, flat);       // every slab flat again, 250 or 300 wide
  await settleAll(page);
  const m = page.layout.model();
  for (const i of m.instances.filter((x) => waiting.includes(x.id))) {
    assert.ok(lies(i, flat));
    assert.equal(i.beside, true, 'still waiting beside the plate');
    assert.ok(i.bounds[0] > m.printer.max[0], `wholly to the right of the plate: ${i.bounds}`);
  }
  assert.deepEqual(m.problems.filter((p) => p.instances.some((id) => waiting.includes(id))).map((p) => p.what), [], 'none named by a problem');
  // Arrange's message still counts them: they never left the side of the plate, even for a moment
  const arranged = m.notes.find((n) => /^Arrange placed/.test(n.what));
  assert.ok(arranged, JSON.stringify(m.notes.map((n) => n.what)));
  assert.deepEqual(arranged.instances, waiting);
});

test('an instance beside the plate that a carried lay leaves too long for the plate as it is turned waits turned to fit, so that Arrange can place it', async () => {
  const page = await openPage();
  // a bar 336 mm long, 40 wide and 10 thick, modelled standing on its end: laid flat it is longer
  // than the plate takes square (334 by 314 mm inside the margin) and fits only turned
  await addParts(page, [['Bar.stl', boxPart('bar', [10, 40, 336])]]);
  page.parts.setQuantity(keyNamed(page, 'Bar'), 3);
  await enterLayout(page);
  const clicked = page.layout.model().instances.find((i) => !i.beside);
  const waiting = page.layout.model().instances.find((i) => i.beside);
  assert.ok(clicked && waiting, 'one on the plate, one beside it');
  const flat = downOf(clicked.lay);           // its best way
  await page.layout.layOnNormal(clicked.id, [0, 0, -1]);   // every bar stood on its end
  await settleAll(page);
  // the waiting one squared in place with the rotation handle: it still waits beside the plate
  const w = page.layout.model().instances.find((i) => i.id === waiting.id);
  const square = w.angle - Math.round(page.layout.plateAngle(w.id));
  page.layout.place([{ id: w.id, x: w.x, y: w.y, angle: ((square % 360) + 360) % 360 }]);
  await page.layout.endDrag();
  await settleAll(page);
  assert.equal(Math.round(page.layout.plateAngle(w.id)) % 90, 0);
  assert.equal(page.layout.model().instances.find((i) => i.id === w.id).beside, true);
  await page.layout.layOnNormal(clicked.id, flat);         // every bar flat again
  await settleAll(page);
  const m = page.layout.model();
  const now = m.instances.find((i) => i.id === w.id);
  assert.ok(lies(now, flat), 'laid the new way');
  assert.equal(now.beside, true, 'still waiting beside the plate');
  assert.notEqual(Math.round(page.layout.plateAngle(w.id)) % 90, 0, 'turned off the square');
  const [x0, y0, x1, y1] = now.bounds;
  assert.ok(x1 - x0 <= 334 + 1e-6 && y1 - y0 <= 314 + 1e-6, `fits the plate as it is turned: ${now.bounds}`);
  assert.ok(!m.problems.some((p) => p.instances.includes(w.id)), 'no message that it is too long');
});

test('Auto-orient of a selected instance lays every instance of its part its best way where each stands; with Alt only the selected one', async () => {
  const page = await openPage();
  await addParts(page, [['Tile.stl', tilePart()], ['Spacer.stl', contractPart('spacer.stl')]]);
  page.parts.setQuantity(keyNamed(page, 'Tile'), 3);
  await enterLayout(page);
  const tile = await standingTiles(page, [[60, 60], [170, 160], [280, 260]]);
  const before = placed(page);
  const [first] = ofPart(page, tile);
  page.layout.select(first.id);
  await page.layout.autoOrient(undefined, { only: true });
  await settleAll(page);
  assert.deepEqual(ofPart(page, tile).map((i) => lies(i, [0, 0, -1])), [true, false, false], 'with Alt, only the selected one');
  page.layout.select(ofPart(page, tile)[1].id);
  await page.layout.autoOrient();
  await settleAll(page);
  const after = placed(page);
  assert.ok(ofPart(page, tile).every((i) => lies(i, [0, 0, -1])), 'every tile its best way, flat');
  after.forEach((now, n) => {
    if (now.part === tile) assert.deepEqual([now.x, now.y, now.angle], [before[n].x, before[n].y, before[n].angle], 'where it stood, its turn kept');
    else assert.deepEqual(now, before[n], 'the spacer untouched');
  });
  assert.deepEqual(page.layout.model().notes, [], 'nothing arranged');
});

test('instances that arrive by a raised quantity lie on the face the part\'s instances all share (the orchestrator\'s ruling on item 30)', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  const spacer = keyNamed(page, 'Spacer');
  page.parts.setQuantity(spacer, 2);
  await enterLayout(page);
  await page.layout.layOnNormal(ofPart(page, spacer)[0].id, [1, 0, 0]);   // both stood on a side
  await settleAll(page);
  page.parts.setQuantity(spacer, 4);
  await settleAll(page);
  assert.equal(ofPart(page, spacer).length, 4);
  assert.ok(ofPart(page, spacer).every((i) => lies(i, [1, 0, 0])), 'the two new ones on the same face');
  assert.deepEqual(page.layout.model().problems, []);
});

test('instances that arrive when the part\'s instances lie on different faces lie the part\'s best way', async () => {
  const page = await openPage();
  await addParts(page, [['Spacer.stl', contractPart('spacer.stl')]]);
  const spacer = keyNamed(page, 'Spacer');
  page.parts.setQuantity(spacer, 2);
  await enterLayout(page);
  const best = downOf(ofPart(page, spacer)[0].lay);
  await page.layout.layOnNormal(ofPart(page, spacer)[0].id, [1, 0, 0], { only: true });
  await settleAll(page);
  page.parts.setQuantity(spacer, 3);
  await settleAll(page);
  assert.ok(lies(ofPart(page, spacer)[2], best), 'the new one its best way');
});

test('Auto-orient with a selection and no Alt arranges nothing, even when only the selected instances change', async () => {
  const page = await openPage();
  await addParts(page, [['Tile.stl', tilePart()], ['Spacer.stl', contractPart('spacer.stl')]]);
  const tile = keyNamed(page, 'Tile');
  page.parts.setQuantity(tile, 2);
  await enterLayout(page);
  const [a, b] = ofPart(page, tile);
  const spacer = ofPart(page, keyNamed(page, 'Spacer'))[0];
  // the first stood on an edge alone, beside the spacer; the second stays flat, its best way
  await page.layout.layOnNormal(a.id, [1, 0, 0], { only: true });
  await settleAll(page);
  page.layout.place([{ id: a.id, x: spacer.x + 24, y: spacer.y }]);
  await page.layout.endDrag();
  await settleAll(page);
  const before = placed(page);
  page.layout.select(a.id);
  await page.layout.autoOrient();                // flat again: over the spacer
  await settleAll(page);
  assert.ok(lies(ofPart(page, tile)[0], [0, 0, -1]));
  assert.deepEqual(placed(page).map(({ x, y }) => [x, y]), before.map(({ x, y }) => [x, y]), 'nothing arranged');
  assert.deepEqual(page.layout.model().notes, []);
  assert.ok(page.layout.model().problems.length > 0, 'the problem is shown with its button');
  void b;
});

test('Auto-orient carried to other instances arranges nothing: those then too close are marked, with Arrange', async () => {
  const page = await openPage();
  await addParts(page, [['Tile.stl', tilePart()]]);
  page.parts.setQuantity(keyNamed(page, 'Tile'), 3);
  await enterLayout(page);
  const tile = await standingTiles(page);       // on a diagonal: overlapping once flat
  const before = placed(page);
  page.layout.select(ofPart(page, tile)[0].id);
  await page.layout.autoOrient();
  await settleAll(page);
  const m = page.layout.model();
  assert.ok(ofPart(page, tile).every((i) => lies(i, [0, 0, -1])));
  placed(page).forEach((now, n) => assert.deepEqual([now.x, now.y], [before[n].x, before[n].y], 'nothing moved'));
  assert.deepEqual(m.notes, [], 'nothing arranged');
  assert.equal(m.problems.length, 1);
  assert.match(m.problems[0].what, /^3 instances are closer than 5 mm with supports off\.$/);
  assert.equal(m.problems[0].action.label, 'Arrange');
  assert.equal(m.marked.size, 3);
});

test('Auto-orient with Alt of the selected instances only arranges again when it must, as before', async () => {
  const page = await openPage();
  await addParts(page, [['Tile.stl', tilePart()]]);
  page.parts.setQuantity(keyNamed(page, 'Tile'), 3);
  await enterLayout(page);
  const tile = await standingTiles(page, [[100, 100], [130, 130], [250, 250]]);
  page.layout.select(ofPart(page, tile)[0].id);
  await page.layout.autoOrient(undefined, { only: true });   // the first flat, over the second
  await settleAll(page);
  assert.deepEqual(page.layout.model().notes.map((n) => n.what), ['Arranged the plate again to make room.']);
  assert.deepEqual(page.layout.model().problems, []);
});

test('Auto-orient of instances of two parts selected: each part\'s instances lie their own part\'s best way, and nothing moves', async () => {
  const page = await openPage();
  await addParts(page, [['Tile.stl', tilePart()], ['Rod.stl', lyingRod()]]);
  page.parts.setQuantity(keyNamed(page, 'Tile'), 3);
  const rod = keyNamed(page, 'Rod');
  page.parts.setQuantity(rod, 2);
  await enterLayout(page);                     // the rods arrive standing on an end, their best way
  const tile = await standingTiles(page, [[60, 60], [170, 160], [280, 260]]);
  const rods = ofPart(page, rod);
  page.layout.place([{ id: rods[0].id, x: 60, y: 200 }, { id: rods[1].id, x: 280, y: 100 }]);
  await page.layout.endDrag();
  await settleAll(page);
  page.layout.select(rods[0].id);
  await page.layout.model().link.run();        // Put back as modelled, carried to both rods: on their sides
  await settleAll(page);
  assert.ok(ofPart(page, rod).every((i) => lies(i, [0, 0, -1])), 'both rods on their sides');
  const before = placed(page);
  page.layout.select([ofPart(page, tile)[0].id, ofPart(page, rod)[1].id], 'set');
  await page.layout.autoOrient();
  await settleAll(page);
  assert.ok(ofPart(page, tile).every((i) => lies(i, [0, 0, -1])), 'every tile flat');
  assert.ok(ofPart(page, rod).every((i) => !lies(i, [0, 0, -1]) && Math.abs(downOf(i.lay)[1]) > 0.999), 'every rod standing on an end');
  placed(page).forEach((now, n) => assert.deepEqual([now.x, now.y, now.angle], [before[n].x, before[n].y, before[n].angle]));
});

test('the link "Put back as modelled" carries to every instance of the part; with Alt only to the selected', async () => {
  const page = await openPage();
  await addParts(page, [['Rod.stl', lyingRod()]]);
  const rod = keyNamed(page, 'Rod');
  page.parts.setQuantity(rod, 3);
  await enterLayout(page);
  const [a] = ofPart(page, rod);
  page.layout.select(a.id);
  await page.layout.model().link.run({ only: true });
  await settleAll(page);
  assert.deepEqual(ofPart(page, rod).map((i) => lies(i, [0, 0, -1])), [true, false, false]);
  page.layout.select(ofPart(page, rod)[1].id);
  await page.layout.model().link.run();
  await settleAll(page);
  assert.deepEqual(ofPart(page, rod).map((i) => lies(i, [0, 0, -1])), [true, true, true]);
});

test('the too-tall message\'s Auto-orient carries to every instance of the part', async () => {
  const page = await openPage();
  await addParts(page, [['Rib.stl', boxPart('rib', [10, 10, 353])]]);   // modelled standing 353 mm tall
  page.parts.setQuantity(keyNamed(page, 'Rib'), 2);
  await enterLayout(page);                     // they arrive lying their best way, flat
  const [a] = page.layout.model().instances;
  await page.layout.layOnNormal(a.id, [0, 0, -1]);   // both stood up as modelled: too tall
  await settleAll(page);
  const tall = page.layout.model().problems.filter((p) => p.action?.label === 'Auto-orient');
  assert.equal(tall.length, 2);
  await tall[0].action.run();
  await settleAll(page);
  assert.deepEqual(page.layout.model().problems.filter((p) => /tall/.test(p.what)), []);
  assert.ok(page.layout.model().instances.every((i) => !lies(i, [0, 0, -1])));
});

test('the pointer line of a patch and the Auto-orient tooltip say that a lay changes every instance and that Alt changes one', () => {
  assert.equal(W.POINTER_PATCH('hull', 6.35, 'in', 1), 'Lay it on this face: 0.250 in tall');
  assert.equal(W.POINTER_PATCH('hull', 6.35, 'in', 4), 'Lay all 4 on this face: 0.250 in tall · Alt-click: only this one');
  assert.equal(W.POINTER_PATCH('box', 10, 'mm', 2), 'Lay both on this side: 10 mm tall · Alt-click: only this one');
  assert.match(W.AUTO_ORIENT_TIP, /Alt-click: only the selected ones\.$/);
  assert.ok(W.MORE_GESTURES.some((t) => /every instance of the part/.test(t) && /Alt/.test(t)));
  for (const text of [W.AUTO_ORIENT_TIP, W.LINK_TIP, ...W.MORE_GESTURES]) assert.doesNotMatch(text, /student|mentor|team/i);
});

test('the Preview step\'s line that the plate was not sliced shows above the usual messages, grey, until the user leaves the step', async () => {
  const page = await openPage();
  await addParts(page, [['a.stl', boxPart('a', [20, 10, 5])]]);
  await enterLayout(page);
  page.layout.notSliced('Not sliced: with Supports on, instances need 12 mm between them.');
  assert.deepEqual(page.layout.model().notes.map((n) => [n.kind, n.what]), [['info', 'Not sliced: with Supports on, instances need 12 mm between them.']]);
  page.store.set({ step: 'parts' });
  await settleAll(page);
  assert.deepEqual(page.layout.model().notes, []);
});
