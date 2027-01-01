// The configuration in use follows the printer (src/opening.js; wizard/README-details.md, "The
// configuration in use"): another printer chosen in another configuration keeps the parts and reads
// that configuration's filaments and profiles, the same filament and profile are found by name, and
// an answer for a configuration no longer in use is dropped. On tests/fakes/choosing-page.js.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { configurationComing } from '../src/configurations.js';
import { settle } from './fakes/clock.js';
import { HOME, ONLY_ME, POPCORN, SHOP, X1C, answerOf, browser, chosen, choosing, openPage } from './fakes/choosing-page.js';
import { steps } from './fakes/front_server.js';

const PART = { sha256: 'a'.repeat(64), units: 'mm', name: 'Bracket', quantity: 1, record: null, saved: true };
const names = (page) => page.store.get().configuration.filaments.map((f) => f.name);
// another configuration's own entries: other ids, the same names where a test keeps them
const otherIds = (filaments) => filaments.map((f) => ({ ...f, id: `o${f.id}`, profiles: f.profiles.map((p) => ({ ...p, id: `o${p.id}` })) }));
const only = (...kept) => (filaments) => otherIds(filaments).filter((f) => kept.includes(f.name));
const withoutProfile = (filament, profile) => (filaments) => otherIds(filaments)
  .map((f) => (f.name === filament ? { ...f, profiles: f.profiles.filter((p) => p.name !== profile) } : f));

async function choose(page, printer) {
  page.store.set(choosing(printer));
  await page.opened.workedOut();
  await settle();
}

test('the parts stay, the menus are the other configuration\'s', async () => {
  const b = browser();
  b.server.configurationBodies[ONLY_ME.id] = answerOf(ONLY_ME.name, (f) => [...otherIds(f), { ...otherIds(f)[1], id: 'oteal', name: 'Teal PLA' }]);
  const page = await openPage(b);
  await page.storage.update({ parts: [PART] });
  assert.ok(!names(page).includes('Teal PLA'));
  const { plateId } = page.store.get();
  const asked = b.server.made('GET', '/api/configuration').length;
  page.store.set(choosing(HOME));
  assert.equal(configurationComing(page.store.get()), true, 'until it came, the menus wait');
  await page.opened.workedOut();
  assert.equal(configurationComing(page.store.get()), false);
  assert.ok(names(page).includes('Teal PLA'));
  const read = b.server.made('GET', '/api/configuration').slice(asked);
  assert.deepEqual(read.map((r) => r.headers['x-penguinslicer-group']), [ONLY_ME.id]);
  assert.deepEqual([page.store.get().plateId, page.storage.plate().parts], [plateId, [PART]]);
  await page.storage.written();
  assert.equal(page.storage.plate().group, ONLY_ME.id);
});

test('by name: the same filament and profile under other ids, with the user\'s own changes and nothing said', async () => {
  const b = browser();
  b.server.configurationBodies[ONLY_ME.id] = answerOf(ONLY_ME.name, otherIds);
  const page = await openPage(b);
  page.settings.setQuick('walls', '4');
  await choose(page, HOME);
  assert.deepEqual(chosen(page), ['Home H2S', ONLY_ME.id, 'PETG', 'Structural']);
  const { plate } = page.store.get();
  assert.deepEqual([plate.filamentId, plate.profileId, plate.replaced ?? null], ['odpetg', 'odpetgstruct', null]);
  assert.equal(page.settings.changes().length, 1);
});

test('no such profile: that filament\'s first profile that fits, the changes gone, and what was replaced until the next choice', async () => {
  const b = browser();
  b.server.configurationBodies[ONLY_ME.id] = answerOf(ONLY_ME.name, withoutProfile('PETG', 'Structural'));
  const page = await openPage(b);
  page.settings.setQuick('walls', '4');
  await choose(page, HOME);
  const now = page.store.get().configuration.filaments.find((f) => f.name === 'PETG').profiles[0].name;
  assert.deepEqual(chosen(page), ['Home H2S', ONLY_ME.id, 'PETG', now]);
  assert.deepEqual(page.store.get().plate.replaced, { name: 'Home H2S', profile: 'Structural', filament: 'PETG', now: { filament: 'PETG', profile: now } });
  assert.deepEqual(page.settings.changes(), []);
  page.settings.chooseFilament('PLA');
  await settle();
  assert.equal(page.store.get().plate.replaced ?? null, null);
});

test('no such filament: the filament and profile new parts start on', async () => {
  const b = browser();
  const page = await openPage(b);
  page.settings.chooseFilament('PLA');
  b.server.configurationBodies[ONLY_ME.id] = answerOf(ONLY_ME.name, only('PETG'));
  await choose(page, HOME);
  assert.deepEqual(chosen(page).slice(2), ['PETG', 'Structural']);
  assert.deepEqual(page.store.get().plate.replaced, { name: 'Home H2S', filament: 'PLA', now: { filament: 'PETG', profile: 'Structural' } });
});

test('another printer on the Send step: its configuration waits, Go back finds the filament, the profile and the changes, and Slice for takes it', async () => {
  const b = browser();
  b.server.configurationBodies[ONLY_ME.id] = answerOf(ONLY_ME.name, otherIds);
  const page = await openPage(b);
  page.settings.setQuick('walls', '4');
  page.store.set({ step: 'send', sliced: true });
  await settle();
  const before = page.store.get().plate;
  page.store.set({ ...choosing(X1C), sliced: false });
  await page.opened.workedOut();
  await settle();
  const { configurationOf: of, configurationWaiting: mark } = page.store.get();
  assert.deepEqual([of, mark.configuration, mark.missing, mark.ids, mark.catalog_filament],
    [POPCORN.id, ONLY_ME.id, null, { config_filament_id: 'odpetg', config_profile_id: 'odpetgstruct' }, 'Generic PETG']);
  page.store.set({ ...choosing(SHOP), sliced: true });
  await page.opened.workedOut();
  await settle();
  const { plate } = page.store.get();
  assert.deepEqual([plate.filamentId, plate.profileId, page.store.get().configurationWaiting], [before.filamentId, before.profileId, null]);
  assert.equal(page.settings.changes().length, 1);
  // Slice for Home X1C
  page.store.set({ ...choosing(X1C), sliced: false });
  await page.opened.workedOut();
  page.store.set({ step: 'preview' });
  await page.opened.workedOut();
  await settle();
  assert.deepEqual([page.store.get().configurationOf, page.store.get().plate.filamentId], [ONLY_ME.id, 'odpetg']);
  assert.equal(page.settings.changes().length, 1);
});

test('answers that cross: the one for the configuration no longer in use is dropped', async () => {
  const b = browser();
  b.server.configurationBodies[ONLY_ME.id] = answerOf(ONLY_ME.name, only('PLA'));
  const page = await openPage(b);
  b.server.script('GET', '/api/configuration', steps.hold(), steps.hold());
  page.store.set(choosing(HOME));
  await settle();
  page.store.set(choosing(SHOP));
  await settle();
  const [first, second] = b.server.made('GET', '/api/configuration').slice(-2);
  assert.deepEqual([first, second].map((r) => r.headers['x-penguinslicer-group']), [ONLY_ME.id, POPCORN.id], 'the first is stopped, the second asked');
  second.held.release();
  await page.opened.workedOut();
  await settle();
  assert.deepEqual(chosen(page), ['Shop H2S', POPCORN.id, 'PETG', 'Structural']);
  assert.ok(names(page).includes('PETG'));
  assert.equal(page.store.get().configurationOf, POPCORN.id);
});

test('answers that cross at the catalog entries: a configuration no longer in use is never taken', async () => {
  const b = browser();
  b.server.configurationBodies[ONLY_ME.id] = answerOf(ONLY_ME.name, only('PLA'));
  const page = await openPage(b);
  const taken = [];
  page.store.subscribe((state, before) => { if (state.configurationOf !== before.configurationOf) taken.push(state.configurationOf); });
  b.server.script('POST', '/api/catalog/entries', steps.hold());
  page.store.set(choosing(HOME));
  await settle();
  const entries = b.server.made('POST', '/api/catalog/entries').at(-1);
  page.store.set(choosing(SHOP));
  await settle();
  entries.held.release();
  await page.opened.workedOut();
  await settle();
  assert.deepEqual(taken, []);
  assert.deepEqual(chosen(page), ['Shop H2S', POPCORN.id, 'PETG', 'Structural']);
  assert.equal(page.store.get().configurationOf, POPCORN.id);
});

test('another printer of the same configuration reads nothing of a configuration again', async () => {
  const b = browser();
  const page = await openPage(b);
  await choose(page, HOME);
  const asked = b.server.made('GET', '/api/configuration').length;
  await choose(page, X1C);
  assert.equal(b.server.made('GET', '/api/configuration').length, asked);
  assert.equal(page.store.get().configuration.printer, 'Bambu Lab X1 Carbon 0.4 nozzle');
});
