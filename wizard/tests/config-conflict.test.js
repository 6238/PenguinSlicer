// When another user saved first (src/config/saving.js; the editing design's "When another user saved
// first" and its details' "Reading and saving"): a 409 makes the page read the configuration again
// and compose one of the three messages from the newer document's `saved` and from comparing the
// item the screen edits, by id, in the two merged configurations; a newer document without `saved`
// gives its own sentence; Save again applies the user's one change to the newer document with a new
// save identifier, and the times read "4:32 pm", or "Tue Dec 15, 4:32 pm" on another day.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { conflictOf, createConfigSaving, savedWhen } from '../src/config/saving.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer, VERSION, builtInDefaultAnswer, errorReport, example, steps } from './fakes/front_server.js';

const GROUP = 'g-6238';
const NAME = '6238 (Popcorn Penguins)';
const NOW = Date.UTC(2026, 11, 15, 16, 40);    // Tue Dec 15, 4:40 pm at UTC

// A read of the built-in default with these differences and that revision; the merged
// configuration's PETG renamed when the differences rename it, its download printers theirs.
function readOf(revision, differences) {
  const body = builtInDefaultAnswer(NAME);
  const configuration = structuredClone(body.configuration);
  for (const change of differences?.filaments?.changed ?? []) {
    const f = configuration.filaments.find((x) => x.id === change.id);
    if (f && change.name) f.name = change.name;
  }
  configuration.filaments = configuration.filaments.filter((f) => !(differences?.filaments?.removed ?? []).includes(f.id));
  configuration.download_printers = differences?.download_printers ?? [];
  return { ...body, configuration, differences, revision };
}

const by = (name, at) => ({ save: 'q7m2c9xk4h8d1v6tz3pa', by: { name }, at });
const petg = (c) => c.filaments.find((f) => f.id === 'dpetg');

test('a time of today reads "4:32 pm"; of another day "Tue Dec 15, 4:32 pm"', () => {
  assert.equal(savedWhen(Date.UTC(2026, 11, 15, 16, 32), NOW, 0), '4:32 pm');
  assert.equal(savedWhen(Date.UTC(2026, 11, 15, 16, 32), Date.UTC(2026, 11, 16, 9, 0), 0), 'Tue Dec 15, 4:32 pm');
  // 00:05 and 09:00 at UTC are 4:05 pm on Mon Dec 14 and 1:00 am on Tue Dec 15, eight hours behind
  assert.equal(savedWhen(Date.UTC(2026, 11, 15, 0, 5), Date.UTC(2026, 11, 15, 9, 0), 480), 'Mon Dec 14, 4:05 pm', 'the day is the browser\'s own');
  assert.equal(savedWhen(Date.UTC(2026, 11, 15, 0, 5), Date.UTC(2026, 11, 15, 1, 0), 480), '4:05 pm');
});

test('something else changed: who saved and when, with Save again and Revert', () => {
  const before = readOf('r1', null);
  const after = readOf('r2', { format: 2, saved: by('Alex Chen', '2026-12-15T16:32:00Z'), filaments: { changed: [{ id: 'dpla', name: 'Tough PLA' }] } });
  assert.deepEqual(conflictOf({ before, after, item: petg, itemName: 'PETG', onItem: true, nowMs: NOW, offsetMin: 0 }), {
    kind: 'other', what: 'Alex Chen saved a change at 4:32 pm, after you opened this screen.',
    todo: 'Save again to add your change to theirs, or Revert to see theirs.', again: true,
  });
});

test('the same item changed: their change is named, and Save again replaces it', () => {
  const before = readOf('r1', null);
  const after = readOf('r2', { format: 2, saved: by('Alex Chen', '2026-12-15T16:32:00Z'), filaments: { changed: [{ id: 'dpetg', name: 'Blue PETG' }] } });
  assert.deepEqual(conflictOf({ before, after, item: petg, itemName: 'PETG', onItem: false, nowMs: NOW, offsetMin: 0 }), {
    kind: 'same', what: 'Alex Chen changed PETG at 4:32 pm, after you opened this screen.',
    todo: 'Save again to replace their change with yours, or Revert to see theirs.', again: true,
  });
});

test('the item was removed: nothing to save again, and the way on is named for an item and for a section', () => {
  const before = readOf('r1', null);
  const after = readOf('r2', { format: 2, saved: by('Alex Chen', '2026-12-14T16:32:00Z'), filaments: { removed: ['dpetg'] } });
  const onItem = conflictOf({ before, after, item: petg, itemName: 'PETG', onItem: true, nowMs: NOW, offsetMin: 0 });
  assert.deepEqual(onItem, { kind: 'removed', what: 'Alex Chen removed PETG at Mon Dec 14, 4:32 pm, after you opened this screen.', todo: 'Your change is not saved. The button at the top goes back.', again: false });
  const onSection = conflictOf({ before, after, item: petg, itemName: 'PETG', onItem: false, nowMs: NOW, offsetMin: 0 });
  assert.equal(onSection.todo, 'Your change is not saved. Choose another section.');
});

test('a newer document placed by hand, without `saved`, names no one', () => {
  const before = readOf('r1', null);
  const after = readOf('r2', { format: 2, filaments: { changed: [{ id: 'dpla', name: 'Tough PLA' }] } });
  const got = conflictOf({ before, after, item: null, itemName: null, onItem: true, nowMs: NOW, offsetMin: 0 });
  assert.equal(got.what, 'Another user of 6238 (Popcorn Penguins) saved a change after you opened this screen.');
  assert.equal(got.again, true);
});

test('a 409 reads again and gives the message and the newer read; Save again applies the one change to it with a new save identifier', async () => {
  const clock = new FakeClock(NOW);
  const server = new FakeFrontServer();
  const api = createApi({ transport: server.transport, clock, version: VERSION, random: () => 0.5 });
  const ids = ['aaaaaaaaaaaaaaaaaaaa', 'bbbbbbbbbbbbbbbbbbbb'];
  const saving = createConfigSaving({ api, clock, newSaveId: () => ids.shift(), offsetMin: 0 });
  const theirs = { format: 2, saved: by('Sam Rivera', '2026-12-15T16:39:00Z'), filaments: { changed: [{ id: 'dpla', name: 'Tough PLA' }] } };
  server.script('PUT', '/api/configuration', steps.report(errorReport('front.configuration_changed')), steps.answer(200, example('wizard-front/configuration-saved.json')));
  server.script('GET', '/api/configuration', steps.answer(200, readOf('r2', theirs)));
  const rename = (d) => ({ ...d, filaments: { ...(d.filaments ?? {}), changed: [...(d.filaments?.changed ?? []).filter((c) => c.id !== 'dpetg'), { id: 'dpetg', name: 'Black PETG' }] } });
  const spec = { group: GROUP, apply: rename, line: { what: 'filament', how: 'renamed', name: 'Black PETG', old_name: 'PETG' }, item: petg, itemName: 'PETG', onItem: false };
  const first = await saving.save({ ...spec, read: readOf('r1', null) });
  assert.equal(first.kind, 'conflict');
  assert.equal(first.what, 'Sam Rivera saved a change at 4:39 pm, after you opened this screen.');
  assert.equal(first.read.revision, 'r2');
  const again = await saving.save({ ...spec, read: first.read });
  assert.equal(again.kind, 'saved');
  assert.equal(again.message, 'Renamed the filament PETG to Black PETG.');
  const [, second] = server.made('PUT', '/api/configuration').map((r) => JSON.parse(String(r.body)));
  assert.deepEqual(second, { differences: rename(theirs), based_on: 'r2', save: 'bbbbbbbbbbbbbbbbbbbb' });
});
