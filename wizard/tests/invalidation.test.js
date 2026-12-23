// No change to the inputs may leave an old sliced file on offer (phase 2 review, item 22;
// wizard/README-details.md, "A sliced plate is the plate as it stands"). Each input a slice
// depends on is changed after the plate is sliced, and every use of the sliced file is tried at
// once, before anything is told of the change: the result's figures, the Send step's card, the
// ghost and the sliced file of the layer preview, Download, and Send to a printer. None may use the
// sliced file; the plate is not sliced; and the panel holds every way to the Send step until the
// plate is sliced again. The cases reach the stored plate and the store as the Parts, Settings and
// Layout steps write them (the steps' own writing is in parts.test.js, settings.test.js and
// layout.test.js); the record of this review is
// docs/orchestration/phase-2-feedback/records/invalidation-review.md.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createPrinterStatus } from '../src/printer.js';
import { createSending } from '../src/sending.js';
import { heldBy } from '../src/panel/steps.js';
import { whyNotLeave } from '../src/panel/panel.js';
import * as T from '../src/slicing-sentences.js';
import { events, example, steps } from './fakes/front_server.js';
import {
  A, B, CONFIGURATION, EVENTS, JOB, S, accepted, doneReport, feedStream, hex, openPage, progress,
} from './fakes/preview-page.js';

const SUMMARY = `/api/slices/${JOB}/summary`;
const FILE = `/api/slices/${JOB}/file`;
const C = 'c'.repeat(64);

// A page whose plate is sliced, then on `step`, where the change is made: the Parts, Settings and
// Layout steps are where the plate changes.
async function slicedPage({ step = 'layout', ...options } = {}) {
  const page = await openPage(options);
  feedStream(page, events.progress(progress()), events.progress(doneReport()));
  await page.enter();
  assert.equal(page.view().kind, 'done');
  assert.equal(page.store.get().sliced, true);
  if (step !== 'preview') await page.leave(step);
  return page;
}

const stepOf = (label) => label.split(':')[0].toLowerCase();

const plate = (page) => page.storage.plate();
const instances = (page, change) => page.storage.update({ instances: plate(page).instances.map(change) });
const first = (change) => (i, n) => (n === 0 ? { ...i, ...change } : i);
const settingsOf = (page, patch) => page.storage.update({ settings: { ...plate(page).settings, ...patch } });
const changes = (page, patch) => settingsOf(page, { changes: { ...plate(page).settings.changes, ...patch } });
const quantity = (page, n) => page.storage.update({ parts: plate(page).parts.map((p, k) => (k === 0 ? { ...p, quantity: n } : p)) });
// A configuration the reload glyph reads again, edited by an administrator meanwhile.
const configurationWith = (edit) => { const c = structuredClone(CONFIGURATION); edit(c); return c; };

// Every use of the sliced file, tried at once after the change, before plateChanged is told.
async function nothingOffered(page, label) {
  assert.notEqual(page.view().kind, 'done', `${label}: the step still shows the sliced plate`);
  assert.equal(page.result.preview(), null, `${label}: the result's figures`);
  assert.equal(page.result.send(), null, `${label}: the Send step's card`);
  assert.equal(page.result.slice(), null, `${label}: the sliced plate's id`);
  assert.equal(page.result.ghost(), null, `${label}: the layer preview's ghost`);
  assert.deepEqual(await page.result.download(), { ok: false }, `${label}: Download`);
  assert.deepEqual(await page.result.file(), { ok: false, stopped: true }, `${label}: the layer preview's file`);
  assert.equal(page.server.made('GET', SUMMARY).length, 0, `${label}: the details were asked`);
  assert.equal(page.server.made('GET', FILE).length, 0, `${label}: the file was fetched`);
  assert.deepEqual(page.saved, [], `${label}: a file was saved`);
  page.slicing.plateChanged();
  await page.clock.advance(0);
  assert.equal(page.store.get().sliced, false, `${label}: the plate is still sliced`);
  // every way to the Send step, from every step before it, is held until the plate is sliced again
  for (const from of ['parts', 'settings', 'layout', 'preview']) {
    assert.notEqual(heldBy('send', from, (step) => whyNotLeave(step, page.store.get())), null, `${label}: the way from ${from} to send`);
  }
}

// Each input a slice depends on, and each way it changes on the Parts, Settings and Layout steps.
const CASES = [
  // the Parts step
  ['Parts: a part added', (page) => page.storage.addPart({ sha256: C, units: 'mm', name: 'Gusset', quantity: 1, record: null }, A)],
  ['Parts: a part added and placed', async (page) => {
    await page.storage.addPart({ sha256: C, units: 'mm', name: 'Gusset', quantity: 1, record: null }, A);
    await page.storage.update({ instances: [...plate(page).instances, { part: `${C}.mm`, lay: [1, 0, 0, 0], angle: 0, x: 40, y: 200 }] });
  }],
  ['Parts: a part removed', (page) => page.storage.removePart(hex(B), 'in')],
  ['Parts: a part removed and its instances taken away', async (page) => {
    await page.storage.removePart(hex(B), 'in');
    await page.storage.update({ instances: plate(page).instances.filter((i) => i.part !== `${hex(B)}.in`) });
  }],
  ['Parts: a quantity raised', (page) => quantity(page, 3)],
  ['Parts: a quantity lowered', (page) => quantity(page, 1)],
  ['Parts: a quantity lowered and its instance taken away', async (page) => {
    await quantity(page, 1);
    await page.storage.update({ instances: plate(page).instances.filter((_, n) => n !== 1) });
  }],
  ['Parts: the units changed (the part read again in millimetres)', async (page) => {
    await page.storage.removePart(hex(B), 'in');
    await page.storage.addPart({ sha256: hex(B), units: 'mm', name: 'Spacer', quantity: 1, record: null }, B);
    await instances(page, (i) => (i.part === `${hex(B)}.in` ? { ...i, part: `${hex(B)}.mm` } : i));
  }],
  // the Settings step
  ['Settings: the filament', (page) => settingsOf(page, { filament: 'PLA', profile: 'Standard' })],
  ['Settings: the profile', (page) => settingsOf(page, { profile: 'Draft' })],
  ['Settings: a quick change (Infill)', (page) => changes(page, { sparse_infill_density: '15%' })],
  ['Settings: a quick change (Walls)', (page) => changes(page, { wall_loops: '3' })],
  ['Settings: a quick change (Supports)', (page) => changes(page, { enable_support: '1', support_type: 'tree(auto)' })],
  ['Settings: a quick change (Bed adhesion)', (page) => changes(page, { brim_type: 'outer_only' })],
  ['Settings: a setting in advanced settings', (page) => changes(page, { layer_height: '0.16' })],
  ['Settings: the profile\'s own override edited by an administrator, read again', async (page) => {
    page.store.set({ configuration: configurationWith((c) => { c.filaments[0].profiles[0].overrides.wall_loops = '5'; }) });
  }],
  ['Settings: the profile\'s printer profile changed in the configuration, read again', async (page) => {
    page.store.set({ configuration: configurationWith((c) => { c.filaments[0].profiles[0].process = `${c.filaments[0].profiles[0].process} (edited)`; }) });
  }],
  ['Settings: the filament dropped from the configuration, read again', async (page) => {
    const configuration = configurationWith((c) => { c.filaments = c.filaments.filter((f) => f.name !== 'PETG'); });
    page.store.set({ configuration, plate: { filament: 'PLA', profile: 'Standard' } });
    await settingsOf(page, { filament: 'PLA', profile: 'Standard' });
  }],
  ['Settings: the profile dropped from the configuration, read again', async (page) => {
    const configuration = configurationWith((c) => { c.filaments[0].profiles = c.filaments[0].profiles.filter((p) => p.name !== 'Structural'); });
    page.store.set({ configuration });
  }],
  // the Layout step: what each of its actions writes to an instance
  ['Layout: an instance moved across', (page) => instances(page, first({ x: 81 }))],
  ['Layout: an instance moved up', (page) => instances(page, first({ y: 79.5 }))],
  ['Layout: an instance turned', (page) => instances(page, first({ angle: 45 }))],
  ['Layout: an instance laid on another face', (page) => instances(page, first({ lay: [0.7071067811865476, 0.7071067811865476, 0, 0] }))],
  // a lay on a face carried to every instance of the part (item 30): both brackets laid on
  // another face, each where it stands with its own turn, the spacer untouched
  ['Layout: a lay carried to every instance of a part', (page) => instances(page, (i) => (i.part === `${hex(A)}.mm` ? { ...i, lay: [0.7071067811865476, 0, 0.7071067811865476, 0] } : i))],
  ['Layout: auto-orient (every instance laid and turned)', (page) => instances(page, (i) => ({ ...i, lay: [0, 1, 0, 0], angle: (i.angle + 90) % 360 }))],
  ['Layout: Arrange (every instance placed again)', (page) => instances(page, (i, n) => ({ ...i, x: 60 + 70 * n, y: 60 }))],
  ['Layout: Turn it to fit (an instance turned and placed again)', (page) => instances(page, first({ angle: 270, x: 100, y: 120 }))],
];

for (const [label, change] of CASES) {
  test(`after slicing, ${label}: the sliced file is neither shown, previewed, downloaded nor sent, and Send is held`, async () => {
    const page = await slicedPage({ step: stepOf(label) });
    await change(page);
    await nothingOffered(page, label);
  });
}

// The final review, round 1: whether the sliced plate still stands is worked out once for each
// change of the stored plate or of the configuration, not at every reading, and a change is seen at
// the next reading all the same.
test('whether the sliced plate stands is worked out again only after the stored plate or the configuration changes', async () => {
  const page = await slicedPage({ step: 'preview' });
  let read = 0;
  const plateOf = page.storage.plate;
  page.storage.plate = () => { read += 1; return plateOf(); };
  assert.equal(page.view().kind, 'done');
  const once = read;
  for (let k = 0; k < 5; k++) assert.equal(page.view().kind, 'done');
  assert.equal(page.result.send() !== null, true);
  assert.equal(read, once, 'readings with nothing changed read the stored plate again');
  await instances(page, first({ x: 81 }));
  assert.equal(page.view().kind, 'changed', 'a change of the stored plate is seen at the next reading');
  await instances(page, first({ x: 80 }));
  assert.equal(page.view().kind, 'done');
  page.store.set({ configuration: configurationWith((c) => { c.filaments[0].profiles[0].overrides.wall_loops = '5'; }) });
  assert.equal(page.view().kind, 'changed', 'a change of the configuration is seen at the next reading');
});

test('the Settings step\'s Reset all after slicing makes the sliced file out of date', async () => {
  const page = await slicedPage({ step: 'settings', changes: { wall_loops: '6', layer_height: '0.16' } });
  await settingsOf(page, { changes: {} });
  await nothingOffered(page, 'Reset all');
});

test('a change put back makes the plate the sliced plate again: the same inputs, the same sliced file, nothing submitted', async () => {
  const page = await slicedPage();
  const before = plate(page).instances;
  await instances(page, first({ x: 90 }));
  await nothingOffered(page, 'moved');
  await page.storage.update({ instances: before });
  assert.equal(page.view().kind, 'done');
  assert.equal(page.result.slice(), JOB);
  page.slicing.plateChanged();
  await page.clock.advance(0);
  assert.equal(page.store.get().sliced, true);
});

test('a part removed and added again in the same place is the sliced plate again', async () => {
  const page = await slicedPage();
  const was = plate(page);
  await page.storage.removePart(hex(B), 'in');
  await page.storage.update({ instances: plate(page).instances.filter((i) => i.part !== `${hex(B)}.in`) });
  await nothingOffered(page, 'removed');
  await page.storage.addPart({ sha256: hex(B), units: 'in', name: 'Spacer', quantity: 1, record: null }, B);
  await page.storage.update({ instances: was.instances });
  assert.equal(page.view().kind, 'done');
});

test('Remove all parts, then the same parts added and placed the same: another plate, never the old plate\'s sliced file', async () => {
  const page = await slicedPage();
  const was = plate(page);
  await page.storage.newPlate({ keepSettings: true });
  await nothingOffered(page, 'Remove all parts');
  for (const part of was.parts) {
    await page.storage.addPart({ sha256: part.sha256, units: part.units, name: part.name, quantity: part.quantity, record: null }, part.units === 'mm' ? A : B);
  }
  await page.storage.update({ instances: was.instances });
  await nothingOffered(page, 'Remove all parts, the same parts again');
  // entering the Preview step slices the new plate
  page.server.script('POST', '/api/slices', steps.answer(202, { slice: { ...accepted().slice, id: 'job-2' } }));
  feedStream(page);
  await page.leave();
  await page.enter();
  const sent = page.submissions();
  assert.equal(sent.length, 2);
  assert.notEqual(sent[1].plate_id, sent[0].plate_id);
});

// ---- a part still arriving when the Preview step is entered

// A page whose Preview step waits, before it reads the plate, until the test opens the gate.
async function gatedPage() {
  let open;
  const gate = new Promise((resolve) => { open = resolve; });
  let page = null;
  page = await openPage({ ready: () => gate.then(() => page.layout.idle()) });
  return { page, open };
}

test('a part still arriving when the Preview step is entered: the card waits for it, and the plate is read with it once it has arrived', async () => {
  const { page, open } = await gatedPage();
  await page.storage.addPart({ sha256: C, units: 'mm', name: 'Gusset', quantity: 1, record: null }, A);
  page.store.set({ plate: { arriving: 1, arrivingInstances: 1 } });
  await page.enter();
  assert.equal(page.view().kind, 'card');
  assert.equal(page.card().stage, T.WAITING_PARTS);
  assert.equal(page.submissions().length, 0);
  // the part arrives and the Layout step's catching up places its instance
  await page.storage.update({ instances: [...plate(page).instances, { part: `${C}.mm`, lay: [1, 0, 0, 0], angle: 0, x: 40, y: 200 }] });
  page.store.set({ plate: { arriving: 0, arrivingInstances: 0 } });
  feedStream(page);
  open();
  await page.clock.advance(0);
  const [sent] = page.submissions();
  assert.equal(Object.keys(sent.parts).length, 3);
  assert.equal(sent.instances.length, 4);
});

test('a part still arriving after slicing, refused while the Preview step waits for it: the sliced plate as it was comes back, and nothing is submitted', async () => {
  const { page, open } = await gatedPage();
  feedStream(page, events.progress(doneReport()));
  open();
  await page.enter();
  assert.equal(page.view().kind, 'done');
  await page.leave('parts');
  await page.storage.addPart({ sha256: C, units: 'mm', name: 'Gusset', quantity: 1, record: null }, A);
  page.store.set({ plate: { arriving: 1, arrivingInstances: 1 } });
  assert.notEqual(page.view().kind, 'done');
  const entering = page.enter();
  assert.equal(page.card().stage, T.WAITING_PARTS);
  // refused: the Parts step takes it off the plate
  await page.storage.removePart(C, 'mm');
  page.store.set({ plate: { arriving: 0, arrivingInstances: 0 } });
  await entering;
  await page.clock.advance(0);
  assert.equal(page.view().kind, 'done');
  assert.equal(page.view().slice, JOB);
  assert.equal(page.submissions().length, 1);
});

// ---- a change while the slice still runs

test('a change made while the slice runs: the slice that ends after it is not the plate\'s, and the way to Send stays held', async () => {
  const page = await openPage();
  const feed = feedStream(page, events.progress(progress()));
  await page.enter();
  await page.leave('layout');
  await instances(page, first({ x: 95 }));
  page.slicing.plateChanged();
  await page.clock.advance(0);
  feed.send(events.progress(doneReport()));
  await page.clock.advance(0);
  // nothing else changes after the done report: the plate is not sliced, and the step tab of the
  // Send step is held on the Layout step
  assert.equal(page.store.get().sliced, false);
  assert.notEqual(heldBy('send', 'layout', (step) => whyNotLeave(step, page.store.get())), null);
  await nothingOffered(page, 'changed while slicing');
  // the Preview step entered again slices the plate as it stands
  page.server.script('POST', '/api/slices', steps.answer(202, { slice: { ...accepted().slice, id: 'job-2' } }));
  feedStream(page);
  await page.enter();
  const sent = page.submissions();
  assert.equal(sent.length, 2);
  assert.equal(sent[1].instances[0].x, 95);
});

test('a change made while the slice runs and put back before it ends: the slice that ends is the plate\'s', async () => {
  const page = await openPage();
  const feed = feedStream(page, events.progress(progress()));
  await page.enter();
  await page.leave('layout');
  const before = plate(page).instances;
  await instances(page, first({ x: 95 }));
  await page.storage.update({ instances: before });
  feed.send(events.progress(doneReport()));
  await page.clock.advance(0);
  assert.equal(page.view().kind, 'done');
  assert.equal(page.store.get().sliced, true);
});

test('a configuration read again on the Preview step while the slice runs: the plate as it now stands is submitted at once', async () => {
  const page = await openPage();
  feedStream(page, events.progress(progress()));
  await page.enter();
  page.server.script('POST', '/api/slices', steps.answer(202, { slice: { ...accepted().slice, id: 'job-2' } }));
  feedStream(page);
  page.store.set({ configuration: configurationWith((c) => { c.filaments[0].profiles[0].overrides.wall_loops = '5'; }) });
  page.slicing.plateChanged();
  await page.clock.advance(0);
  const sent = page.submissions();
  assert.equal(sent.length, 2);
  assert.equal(sent[1].overrides.wall_loops, '5');
  assert.equal(page.view().kind, 'card');
});

// ---- a change on the Preview and Send steps themselves (the configuration read again)

test('a configuration read again on the Preview step after slicing: the plate as it now stands is sliced, and the old file is not shown', async () => {
  const page = await slicedPage({ step: 'preview' });
  page.server.script('POST', '/api/slices', steps.answer(202, { slice: { ...accepted().slice, id: 'job-2' } }));
  feedStream(page);
  page.store.set({ configuration: configurationWith((c) => { c.filaments[0].profiles[0].overrides.wall_loops = '5'; }) });
  assert.notEqual(page.view().kind, 'done');
  page.slicing.plateChanged();
  await page.clock.advance(0);
  assert.equal(page.submissions().length, 2);
  assert.equal(page.view().kind, 'card');
  assert.equal(page.store.get().sliced, false);
});

test('a configuration read again on the Send step after slicing: the page goes to the Preview step, which slices the plate as it now stands', async () => {
  const page = await slicedPage({ step: 'send' });
  page.server.script('POST', '/api/slices', steps.answer(202, { slice: { ...accepted().slice, id: 'job-2' } }));
  feedStream(page);
  page.store.set({ configuration: configurationWith((c) => { c.filaments[0].profiles[0].overrides.wall_loops = '5'; }) });
  assert.equal(page.result.send(), null);
  assert.deepEqual(await page.result.download(), { ok: false });
  page.slicing.plateChanged();
  await page.clock.advance(0);
  assert.equal(page.store.get().step, 'preview');
  assert.equal(page.submissions().length, 2);
  assert.equal(page.view().kind, 'card');
});

test('the same configuration read again changes nothing: the plate stays sliced and nothing is submitted', async () => {
  const page = await slicedPage({ step: 'send' });
  page.store.set({ configuration: structuredClone(CONFIGURATION) });
  page.slicing.plateChanged();
  await page.clock.advance(0);
  assert.equal(page.store.get().step, 'send');
  assert.equal(page.view().kind, 'done');
  assert.equal(page.submissions().length, 1);
});

// ---- Download and Send to a printer, when the plate changes while they wait

test('a Download whose details arrive after the plate changed saves nothing', async () => {
  const page = await slicedPage({ step: 'send' });
  page.server.script('GET', SUMMARY, steps.hold());
  const asked = page.result.download();
  await page.clock.advance(0);
  const [request] = page.server.made('GET', SUMMARY);
  await instances(page, first({ x: 81 }));
  request.held.release(steps.answer(200, example('wizard-front/slice-summary.json')));
  assert.deepEqual(await asked, { ok: false });
  assert.deepEqual(page.saved, []);
});

test('Send to a printer after the plate changed sends nothing', async () => {
  const page = await slicedPage({ step: 'send' });
  page.server.setPrinter(example('wizard-front/printer-free.json'));
  const printerStatus = createPrinterStatus({ api: page.api, clock: page.clock, store: page.store });
  const sending = createSending({ api: page.api, clock: page.clock, store: page.store, slicing: page.slicing, printerStatus });
  printerStatus.start();
  await page.clock.advance(0);
  assert.equal(sending.model().button.disabled, false);
  await changes(page, { sparse_infill_density: '15%' });
  assert.equal(sending.model().button.disabled, true);
  assert.deepEqual(await sending.send(), { ok: false });
  assert.equal(page.server.made('POST', '/api/printer/deliveries').length, 0);
});
