// Saving the configuration from the configuration area (src/config/saving.js; the editing design's
// "Saving" and its details' "Reading and saving"): the read the area works from, the save's
// identifier made once for each press and sent unchanged with every try of it, the page editing the
// differences it read by id and never a built-in default, the green message in the history's words,
// a repeat, and a 422 from a screen shown as a failure of the service with the front server's
// detail. The pages run on the fake front server and the fake clock.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { SAVE_ID_RE, createConfigSaving, makeSaveId } from '../src/config/saving.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer, VERSION, builtInDefaultAnswer, example, steps } from './fakes/front_server.js';

const GROUP = 'g-6238';
const SAVED = example('wizard-front/configuration-saved.json');

function page({ ids = ['aaaaaaaaaaaaaaaaaaaa', 'bbbbbbbbbbbbbbbbbbbb', 'cccccccccccccccccccc'] } = {}) {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  // the current group moves on: a save carries the area's own group, never the current one
  const api = createApi({ transport: server.transport, clock, version: VERSION, currentGroup: () => 'g-other', random: () => 0.5 });
  const queue = [...ids];
  const saving = createConfigSaving({ api, clock, newSaveId: () => queue.shift(), offsetMin: 0 });
  return { clock, server, saving };
}

// A read with differences: Black PETG renamed, and the given revision.
function readWith(revision = 'r1', more = {}) {
  const body = builtInDefaultAnswer('6238 (Popcorn Penguins)');
  return {
    ...body, revision,
    differences: { format: 2, saved: { save: 'q7m2c9xk4h8d1v6tz3pa', by: { name: 'Alex Chen' }, at: '2026-11-28T19:00:00Z' }, filaments: { changed: [{ id: 'dpetg', name: 'Black PETG' }] }, ...more },
  };
}

const addX1 = (d) => ({ ...d, download_printers: [...(d.download_printers ?? []), { printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' }] });
const X1_LINE = { what: 'download_printer', how: 'added', name: 'Bambu Lab X1 Carbon', printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' };
const bodyOf = (request) => JSON.parse(String(request.body));

test('a save identifier is 20 characters of a to z and 0 to 9, a new one each time', () => {
  const a = makeSaveId();
  const b = makeSaveId();
  assert.match(a, SAVE_ID_RE);
  assert.match(b, SAVE_ID_RE);
  assert.notEqual(a, b);
  assert.equal(makeSaveId(() => new Uint8Array(20).fill(35)), '9'.repeat(20));
});

test('the area reads the configuration of its own Onshape group', async () => {
  const p = page();
  p.server.script('GET', '/api/configuration', steps.answer(200, readWith('r1')));
  const got = await p.saving.read(GROUP);
  assert.equal(got.ok, true);
  assert.equal(got.read.revision, 'r1');
  assert.equal(got.read.name, '6238 (Popcorn Penguins)');
  const [request] = p.server.made('GET', '/api/configuration');
  assert.equal(request.path, '/api/configuration?shape=new');
  assert.equal(request.headers['x-penguinslicer-group'], GROUP);
});

test('a read that cannot be used is the wizard\'s own report', async () => {
  const p = page();
  p.server.script('GET', '/api/configuration', steps.answer(200, { name: 'x' }));
  const got = await p.saving.read(GROUP);
  assert.equal(got.ok, false);
  assert.equal(got.report.code, 'wizard.bad_answer');
});

test('a save edits the differences it read by id, based on their revision, for the area\'s Onshape group, and says the history\'s line in green', async () => {
  const p = page();
  const read = readWith('r1');
  const before = structuredClone(read.differences);
  p.server.script('PUT', '/api/configuration', steps.answer(200, SAVED));
  const outcome = await p.saving.save({ group: GROUP, read, apply: addX1, line: X1_LINE });
  assert.deepEqual(outcome, { kind: 'saved', revision: SAVED.revision, name: SAVED.name, repeated: false, message: 'Added Bambu Lab X1 Carbon, 0.4 mm standard nozzle under For download.' });
  const [request] = p.server.made('PUT', '/api/configuration');
  assert.equal(request.headers['x-penguinslicer-group'], GROUP);
  assert.deepEqual(bodyOf(request), { differences: addX1(before), based_on: 'r1', save: 'aaaaaaaaaaaaaaaaaaaa' });
  assert.deepEqual(read.differences, before, 'the read itself is never changed');
});

test('a line given as a function of the read is said from the read the save applied to (Save again\'s newer one)', async () => {
  const p = page();
  p.server.script('PUT', '/api/configuration', steps.answer(200, SAVED));
  const newer = readWith('r2', { filaments: { changed: [{ id: 'dpetg', name: 'Orange PETG' }] } });
  const nameIn = (at) => at.configuration.filaments.find((f) => f.id === 'dpetg')?.name ?? 'PETG';
  // the merged configuration of the newer read names PETG Orange PETG
  newer.configuration = { ...newer.configuration, filaments: newer.configuration.filaments.map((f) => (f.id === 'dpetg' ? { ...f, name: 'Orange PETG' } : f)) };
  const outcome = await p.saving.save({
    group: GROUP, read: newer, apply: (d) => d,
    line: (at) => ({ what: 'filament', how: 'renamed', name: 'Black PETG', old_name: nameIn(at) }),
  });
  assert.equal(outcome.message, 'Renamed the filament Orange PETG to Black PETG.');
});

test('an Onshape group with no differences saves its one change over nothing, written only if still absent', async () => {
  const p = page();
  p.server.script('PUT', '/api/configuration', steps.answer(200, SAVED));
  await p.saving.save({ group: GROUP, read: builtInDefaultAnswer('6238 (Popcorn Penguins)'), apply: addX1, line: X1_LINE });
  const body = bodyOf(p.server.made('PUT', '/api/configuration')[0]);
  assert.equal(body.based_on, null);
  assert.deepEqual(body.differences, { format: 2, download_printers: [{ printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' }] },
    'only the one change: a built-in default that moved between the read and the save is not written');
});

test('one press is one save identifier, sent unchanged with every try; the next press makes a new one', async () => {
  const p = page();
  p.server.script('PUT', '/api/configuration', steps.drop(), steps.report({ code: 'front.slice_unreachable', message: 'm', remedy: 'r', retryable: true, detail: 'd' }), steps.answer(200, SAVED), steps.answer(200, SAVED));
  const saved = p.saving.save({ group: GROUP, read: readWith(), apply: addX1, line: X1_LINE });
  await p.clock.advance(60_000);
  assert.equal((await saved).kind, 'saved');
  await p.saving.save({ group: GROUP, read: readWith('r2'), apply: addX1, line: X1_LINE });
  const ids = p.server.made('PUT', '/api/configuration').map((r) => bodyOf(r).save);
  assert.deepEqual(ids, ['aaaaaaaaaaaaaaaaaaaa', 'aaaaaaaaaaaaaaaaaaaa', 'aaaaaaaaaaaaaaaaaaaa', 'bbbbbbbbbbbbbbbbbbbb']);
});

test('a repeat after another user\'s save is saved, and says so for the page to read again', async () => {
  const p = page();
  p.server.script('PUT', '/api/configuration', steps.answer(200, example('wizard-front/configuration-save-repeated.json')));
  const outcome = await p.saving.save({ group: GROUP, read: readWith(), apply: addX1, line: X1_LINE });
  assert.equal(outcome.kind, 'saved');
  assert.equal(outcome.repeated, true);
});

test('a 422 from a screen is shown as a failure of the service, with the front server\'s detail under Details', async () => {
  const p = page();
  const invalid = example('wizard-front/configuration-invalid.json');
  p.server.script('PUT', '/api/configuration', steps.answer(422, invalid));
  const outcome = await p.saving.save({ group: GROUP, read: readWith(), apply: addX1, line: X1_LINE });
  assert.deepEqual(outcome, {
    kind: 'failed', what: 'Something went wrong inside PenguinSlicer.', todo: 'Tell PenguinSlicer developers what you were doing when it happened.', details: invalid.detail,
  });
});

test('any other refusal is shown in its own words', async () => {
  const p = page();
  p.server.script('PUT', '/api/configuration', steps.report({ code: 'front.group_not_allowed', message: 'You are not in that Onshape group.', remedy: 'Choose one of your own Onshape groups.', retryable: false, detail: '' }));
  const outcome = await p.saving.save({ group: GROUP, read: readWith(), apply: addX1, line: X1_LINE });
  assert.deepEqual(outcome, { kind: 'failed', what: 'You are not in that Onshape group.', todo: 'Choose one of your own Onshape groups.', details: null });
});
