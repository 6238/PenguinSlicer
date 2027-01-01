// An open plate when the configuration changes (unit 3W5; the editing design's "A plate that is open
// when the configuration changes" and its details' "A plate that is open"): the two rules of
// configuration.js (waitsForSlice, takesWaiting) as a table; result.js keeping `sliceRunning` from
// the slicing card and giving the line "The configuration changed after these parts were sliced."
// with Slice again; and the opening (src/opening.js) with the rules as built: no slice yet takes a
// newer configuration at once, a sliced plate holds it back, a move to an editing step takes it, a
// read equal to the configuration held changes nothing, a rename keeps the choice, and a removed
// filament or profile is replaced, with its two sentences, before a slice at once and after a slice
// only once the configuration waiting is taken. On the fake front server and the fake clock.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { takesWaiting, waitsForSlice } from '../src/configuration.js';
import { openWizard } from '../src/opening.js';
import { createResult } from '../src/result.js';
import { CONFIG_CHANGED_AFTER_SLICE } from '../src/sentences.js';
import * as T from '../src/slicing-sentences.js';
import { createStore } from '../src/state.js';
import { createStorage } from '../src/storage.js';
import * as choosing from './fakes/choosing-page.js';
import { FakeClock, settle } from './fakes/clock.js';
import { FakeFrontServer, VERSION, builtInDefaultAnswer, choosingExample, errorReport, events, steps } from './fakes/front_server.js';
import { doneReport, feedStream, failedReport, openPage as openPreviewPage, progress } from './fakes/preview-page.js';
import { FakeLocks, FakeRecords, FakeTab } from './fakes/storage.js';

// ---- a plate a page of before stored

test('a plate of before, whose printer is in another configuration than its group, opens with its parts and its printer\'s configuration', async () => {
  const b = choosing.browser();
  const part = { sha256: 'a'.repeat(64), units: 'mm', name: 'Bracket', quantity: 2, record: null, saved: true };
  // a page of before wrote the target by its printer's id and name alone, and the browser's current group
  b.records.map.set('owner', choosing.ME.user.id);
  b.records.map.set('currentGroup', choosing.POPCORN.id);
  b.records.map.set('plates/old', {
    format: 1, plate_id: 'old', user: choosing.ME.user.id, group: choosing.POPCORN.id, parts: [part], instances: [],
    settings: { filament: 'PETG', profile: 'Structural', changes: {} }, slice: null, step: 'parts', advanced: false, last_used_ms: b.clock.now(),
    target: { printer: choosing.HOME.id, name: choosing.HOME.name }, nozzle: { diameter_mm: 0.6, flow: 'high_flow' },
  });
  const page = await choosing.openPage(b);
  assert.equal(page.store.get().plateId, 'old');
  assert.deepEqual(page.storage.plate().parts, [part]);
  assert.deepEqual(choosing.chosen(page), ['Home H2S', choosing.ONLY_ME.id, 'PETG', 'Structural']);
  assert.equal(page.storage.plate().group, choosing.ONLY_ME.id);
});

// ---- the two rules

test('a newer configuration waits while a slice runs or the plate has a sliced file, and never for an expired one', () => {
  const rows = [
    [{}, false],
    [{ sliced: false, sliceRunning: false }, false],
    [{ sliced: true }, true],
    [{ sliceRunning: true }, true],
    [{ sliced: true, expired: true }, false],
    [{ sliceRunning: true, expired: true }, false],
  ];
  for (const [state, waits] of rows) assert.equal(waitsForSlice(state), waits, JSON.stringify(state));
});

test('a move to the Parts, Settings or Layout step, or the slice waited for gone, takes the configuration waiting', () => {
  const sliced = { step: 'send', sliced: true };
  const rows = [
    [{ ...sliced, step: 'parts' }, sliced, true],
    [{ ...sliced, step: 'settings' }, sliced, true],
    [{ ...sliced, step: 'layout' }, sliced, true],
    [{ ...sliced, step: 'preview' }, sliced, false],
    [{ ...sliced, step: 'send' }, { ...sliced, step: 'preview' }, false],
    // the same step told again (another change of the store) takes nothing
    [{ ...sliced, step: 'layout' }, { ...sliced, step: 'layout' }, false],
    // the slice waited for gone: expired, failed, or no longer the plate as it stands
    [{ ...sliced, expired: true, sliced: false }, sliced, true],
    [{ step: 'preview', sliceRunning: false, sliced: false }, { step: 'preview', sliceRunning: true, sliced: false }, true],
    [{ ...sliced, sliced: false }, sliced, true],
    // a running slice that ends sliced still holds the configuration back
    [{ step: 'preview', sliceRunning: false, sliced: true }, { step: 'preview', sliceRunning: true, sliced: false }, false],
    // nothing waited before
    [{ step: 'preview', sliced: false }, { step: 'preview', sliced: false }, false],
  ];
  for (const [state, before, takes] of rows) assert.equal(takesWaiting(state, before), takes, `${JSON.stringify(before)} → ${JSON.stringify(state)}`);
});

test('the configuration of another printer chosen on the Send step waits there though the slice no longer stands', () => {
  const sliced = { step: 'send', sliced: true, configurationOf: 'g1', configurationWaiting: { configuration: 'g2' } };
  const gone = { ...sliced, sliced: false };
  const rows = [
    [gone, sliced, false],
    [{ ...gone, step: 'preview' }, gone, true],
    [{ ...gone, step: 'settings' }, gone, true],
    // the parts still as sliced: seen on the Preview step with the configuration they were sliced with
    [{ ...sliced, step: 'preview' }, sliced, false],
  ];
  for (const [state, before, takes] of rows) assert.equal(takesWaiting(state, before), takes, JSON.stringify(state));
});

// ---- result.js: the slice running, and the line with Slice again

test('a slice running sets sliceRunning until it ends, a wait for parts that are still arriving is no slice', async () => {
  const page = await openPreviewPage();
  const feed = feedStream(page, events.progress(progress()));
  await page.enter();
  await settle();
  assert.equal(page.view().kind, 'card');
  assert.equal(page.store.get().sliceRunning, true);
  feed.send(events.progress(doneReport()));
  await page.clock.advance(0);
  await settle();
  assert.equal(page.view().kind, 'done');
  assert.equal(page.store.get().sliceRunning, false);
  assert.equal(page.store.get().sliced, true);
  // the same running state told again sets nothing
  let told = 0;
  page.store.subscribe(() => { told += 1; });
  page.slicing.plateChanged();
  await settle();
  assert.equal(told, 0);
});

test('a slice that fails ends sliceRunning', async () => {
  const page = await openPreviewPage();
  feedStream(page, events.progress(progress()), events.progress(failedReport(errorReport('slice.orca_failed'))));
  await page.enter();
  await settle();
  assert.equal(page.view().kind, 'failed');
  assert.equal(page.store.get().sliceRunning, false);
});

test('the wait for arriving parts is not a slice running', async () => {
  const slicing = { model: () => ({ kind: 'card', card: { stage: T.WAITING_PARTS } }), subscribe(listener) { this.listener = listener; } };
  const store = createStore();
  createResult({ api: null, slicing, store, panel: {}, geometry: { mesh: () => null }, save() {} });
  slicing.listener();
  await settle();
  assert.notEqual(store.get().sliceRunning, true);
  slicing.model = () => ({ kind: 'card', card: { stage: 'Generating infill' } });
  slicing.listener();
  await settle();
  assert.equal(store.get().sliceRunning, true);
});

test('the line shows on a sliced plate only while a newer configuration waits, and Slice again takes it', async () => {
  const page = await openPreviewPage();
  feedStream(page, events.progress(progress()), events.progress(doneReport()));
  await page.enter();
  await settle();
  const taken = [];
  const result = createResult({ api: page.api, slicing: page.slicing, store: page.store, panel: {}, geometry: { mesh: () => null }, save() {}, takeWaiting: () => { taken.push(1); return Promise.resolve(true); } });
  assert.equal(result.changed(), null, 'nothing waits');
  page.store.set({ configurationWaiting: { revision: 'r2', default_version: 'v2' } });
  const line = result.changed();
  assert.equal(line.text, CONFIG_CHANGED_AFTER_SLICE);
  assert.equal(line.text, 'The configuration changed after these parts were sliced.');
  assert.equal(line.action, T.SLICE_AGAIN);
  assert.equal(await line.run(), true);
  assert.equal(taken.length, 1);
  // a plate not sliced (the expired message, a failure, the card) has no line
  page.slicing.expire(null, page.view().slice);
  assert.equal(result.changed(), null);
});

// ---- the opening with the rules as built

const ME = choosingExample('wizard-front/me.json');

// The built-in default as answered, with `change(filaments)` applied, at revision `revision`.
function answer(revision, change = (filaments) => filaments) {
  const body = builtInDefaultAnswer(ME.configurations[0].name);
  body.configuration.filaments = change(structuredClone(body.configuration.filaments));
  return { ...body, revision };
}
const withTeal = (filaments) => [...filaments, { id: 'x7m2k9qa', name: 'Teal PLA', catalog_filament: 'Generic PLA', profiles: [{ id: 'q2w8e4rt', name: 'Standard', purpose: 'everyday parts', layers: 'medium', overrides: {}, filament_overrides: {} }] }];
const withoutPetg = (filaments) => filaments.filter((f) => f.id !== 'dpetg');
const withoutStructural = (filaments) => filaments.map((f) => (f.id === 'dpetg' ? { ...f, profiles: f.profiles.filter((p) => p.id !== 'dpetgstruct') } : f));
const renamed = (filaments) => filaments.map((f) => (f.id === 'dpetg' ? { ...f, name: 'PETG HF' } : f));
const names = (store) => store.get().configuration.filaments.map((f) => f.name);

async function openPage() {
  const server = new FakeFrontServer();
  const clock = new FakeClock();
  const store = createStore();
  const notices = [];
  const panel = { notify: (n) => notices.push(n), onReloadConfiguration(listener) { this.reload = listener; } };
  const api = createApi({ transport: server.transport, clock, version: VERSION, currentGroup: () => store.get().group, random: () => 0.5 });
  const storage = createStorage({ openRecords: () => new FakeRecords().open(), locks: new FakeLocks().forTab('A'), tab: new FakeTab(), clock, newId: () => 'plate-1', report: () => {} });
  const opened = await openWizard({ api, store, panel, storage, clock, random: () => 0.5, version: VERSION, doc: null });
  const choice = () => { const p = store.get().plate; return { filament: p.filament, profile: p.profile, filamentId: p.filamentId, profileId: p.profileId }; };
  // reads the configuration answered `body` (twice: a step's move reads it too)
  const read = async (body) => { server.script('GET', '/api/configuration', steps.answer(200, body), steps.answer(200, body)); await panel.reload(); };
  return { server, store, panel, opened, notices, choice, read };
}

test('with no slice yet, a newer configuration is taken at once', async () => {
  const page = await openPage();
  await page.read(answer('r2', withTeal));
  assert.ok(names(page.store).includes('Teal PLA'));
  assert.equal(page.store.get().configurationWaiting, null);
});

test('a sliced plate keeps its configuration, a newer one waits, and a move to the Settings step takes it', async () => {
  const page = await openPage();
  page.store.set({ step: 'send', sliced: true });
  await settle();
  await page.read(answer('r2', withTeal));
  assert.equal(names(page.store).includes('Teal PLA'), false);
  assert.equal(page.store.get().configurationWaiting.revision, 'r2');
  page.store.set({ step: 'settings' });
  await settle();
  assert.ok(names(page.store).includes('Teal PLA'));
  assert.equal(page.store.get().configurationWaiting, null);
});

test('a sliced file that expires takes the configuration waiting', async () => {
  const page = await openPage();
  page.store.set({ step: 'send', sliced: true });
  await settle();
  await page.read(answer('r2', withTeal));
  assert.equal(names(page.store).includes('Teal PLA'), false);
  page.store.set({ sliced: false, expired: true });
  await settle();
  assert.ok(names(page.store).includes('Teal PLA'));
});

test('with a sliced plate, a read whose revision and built-in default\'s version equal the held ones changes nothing', async () => {
  const page = await openPage();
  page.store.set({ step: 'send', sliced: true });
  await settle();
  let told = 0;
  page.store.subscribe(() => { told += 1; });
  await page.read(answer(null));
  assert.equal(told, 0);
  assert.equal(page.store.get().configurationWaiting, null);
});

test('a renamed filament keeps the parts\' choice by its id, with nothing said', async () => {
  const page = await openPage();
  const before = page.choice();
  assert.equal(before.filamentId, 'dpetg');
  await page.read(answer('r2', renamed));
  assert.deepEqual(page.choice(), { ...before, filament: 'PETG HF' });
  assert.deepEqual(page.notices, []);
});

test('a filament removed before a slice is replaced at once by the first that fits, in two sentences', async () => {
  const page = await openPage();
  await page.read(answer('r2', withoutPetg));
  assert.deepEqual(page.choice(), { filament: 'G-Flex PETG', profile: 'Standard', filamentId: 'dgflex', profileId: 'dgflexstd' });
  assert.deepEqual(page.notices.map((n) => [n.what, n.todo]), [['PETG is no longer in the configuration.', 'The parts now use G-Flex PETG · Standard.']]);
});

test('a filament removed after a slice is replaced only when the configuration waiting is taken', async () => {
  const page = await openPage();
  page.store.set({ step: 'send', sliced: true });
  await settle();
  await page.read(answer('r2', withoutPetg));
  assert.equal(page.choice().filamentId, 'dpetg', 'the parts keep the filament they are sliced with');
  assert.deepEqual(page.notices, []);
  assert.equal(await page.opened.takeWaiting(), true);
  assert.equal(page.choice().filamentId, 'dgflex');
  assert.deepEqual(page.notices.map((n) => [n.what, n.todo]), [['PETG is no longer in the configuration.', 'The parts now use G-Flex PETG · Standard.']]);
});

test('a profile removed is replaced by the filament\'s first profile, in two sentences', async () => {
  const page = await openPage();
  await page.read(answer('r2', withoutStructural));
  assert.deepEqual(page.choice(), { filament: 'PETG', profile: 'Pulley', filamentId: 'dpetg', profileId: 'dpetgpulley' });
  assert.deepEqual(page.notices.map((n) => [n.what, n.todo]), [['Structural is no longer offered for PETG.', 'The parts now use PETG · Pulley.']]);
});
