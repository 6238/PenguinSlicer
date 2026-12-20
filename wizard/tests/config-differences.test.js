// Edits of an Onshape group's differences by id (src/config/differences.js, unit 3A), each shown by
// what the Onshape group then sees: the differences merged over a made-up built-in default by the
// fake front server's merge (tests/fakes/configuration-merge.js, held to the contract's examples).
// A field the user did not touch keeps following the built-in default; nothing given is changed.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import {
  ItemGone, addFilaments, addProfile, changeProfile, isBuiltInId, newFilament, newItemId, profileOf, removeFilament,
  removeProfile, renameFilament,
} from '../src/config/differences.js';
import { merged } from './fakes/configuration-merge.js';

const DEFAULT = {
  format: 2, upload_units: 'mm',
  filaments: [
    {
      id: 'dpetg', name: 'PETG', catalog_filament: 'Generic PETG',
      profiles: [
        { id: 'dpetgstruct', name: 'Structural', purpose: 'strong parts', layers: 'medium', overrides: { wall_loops: '6', sparse_infill_density: '40%' }, filament_overrides: { nozzle_temperature: { standard: '240', high_flow: '255' } } },
        { id: 'dpetgdraft', name: 'Draft', purpose: 'quick parts', layers: 'thick' },
      ],
    },
    { id: 'dpla', name: 'PLA', catalog_filament: 'Generic PLA', profiles: [{ id: 'dplastd', name: 'Standard', purpose: 'most parts', layers: 'medium' }] },
  ],
  dropped: [],
};
const ADDED = newFilament({ id: 'k3v9q2ma', name: 'Orange PETG', catalogFilament: 'Generic PETG', profile: { id: 'r8t2w5nc', name: 'Standard', purpose: 'most parts' } });

// What the Onshape group sees after an edit made on what it saw before.
function after(differences, edit, base = DEFAULT) {
  const before = merged(base, differences);
  const next = edit(differences, before);
  return { next, seen: merged(base, next) };
}
const profile = (seen, f, p) => profileOf(seen, f, p);

test('an id the page makes is 8 of [a-z0-9], never of the built-in default\'s form', () => {
  const id = newItemId((n) => Uint8Array.from({ length: n }, (_, i) => i * 37));
  assert.match(id, /^[a-z0-9]{8}$/);
  assert.equal(isBuiltInId(id), false);
  assert.equal(isBuiltInId('dpetgstruct'), true);
  assert.equal(isBuiltInId('dabcdefg'), false, 'eight characters is the page\'s form, even beginning with d');
});

test('a built-in profile changed writes only what differs, and its untouched settings keep following the built-in default', () => {
  const { next, seen } = after(null, (d, c) => changeProfile(d, c, 'dpetg', 'dpetgstruct', {
    name: 'Strong', layers: 'medium', purpose: 'strong parts',
    overrides: { wall_loops: '4', sparse_infill_density: '40%', enable_support: '1' },
  }));
  assert.deepEqual(next.filaments.changed, [{ id: 'dpetg', profiles: { changed: [{ id: 'dpetgstruct', name: 'Strong', overrides: { wall_loops: '4', enable_support: '1' } }] } }]);
  assert.deepEqual(profile(seen, 'dpetg', 'dpetgstruct').overrides, { wall_loops: '4', sparse_infill_density: '40%', enable_support: '1' });
  const moved = structuredClone(DEFAULT);
  moved.filaments[0].profiles[0].overrides.sparse_infill_density = '35%';
  assert.equal(profile(merged(moved, next), 'dpetg', 'dpetgstruct').overrides.sparse_infill_density, '35%');
});

test('a setting taken away is null, a flow taken away is null in its flows, and both leave what the group sees', () => {
  const { next, seen } = after(null, (d, c) => changeProfile(d, c, 'dpetg', 'dpetgstruct', {
    overrides: { wall_loops: '6' },
    filament_overrides: { nozzle_temperature: { high_flow: '250' }, fan_max_speed: '50' },
  }));
  const entry = next.filaments.changed[0].profiles.changed[0];
  assert.deepEqual(entry.overrides, { sparse_infill_density: null });
  assert.deepEqual(entry.filament_overrides, { nozzle_temperature: { high_flow: '250', standard: null }, fan_max_speed: '50' });
  assert.deepEqual(profile(seen, 'dpetg', 'dpetgstruct').filament_overrides, { nozzle_temperature: { high_flow: '250' }, fan_max_speed: '50' });
});

test('a second change of a built-in profile keeps the first change of settings it does not touch', () => {
  const first = after(null, (d, c) => changeProfile(d, c, 'dpetg', 'dpetgstruct', { overrides: { wall_loops: '4', sparse_infill_density: '40%' } })).next;
  const { seen } = after(first, (d, c) => changeProfile(d, c, 'dpetg', 'dpetgstruct', { layers: 'thin' }));
  assert.deepEqual(profile(seen, 'dpetg', 'dpetgstruct').overrides, { wall_loops: '4', sparse_infill_density: '40%' });
  assert.equal(profile(seen, 'dpetg', 'dpetgstruct').layers, 'thin');
});

test('an added filament and its profile are edited in place, an emptied map left out', () => {
  const start = addFilaments(null, [ADDED]);
  const { next, seen } = after(start, (d, c) => changeProfile(d, c, 'k3v9q2ma', 'r8t2w5nc', { name: 'Light', filament_overrides: { fan_max_speed: '40' } }));
  assert.deepEqual(next.filaments.added[0].profiles[0], { id: 'r8t2w5nc', name: 'Light', purpose: 'most parts', layers: 'medium', filament_overrides: { fan_max_speed: '40' } });
  const emptied = after(next, (d, c) => changeProfile(d, c, 'k3v9q2ma', 'r8t2w5nc', { filament_overrides: {} })).next;
  assert.equal('filament_overrides' in emptied.filaments.added[0].profiles[0], false);
  assert.equal(seen.filaments.find((f) => f.id === 'k3v9q2ma').name, 'Orange PETG');
});

test('a profile added under the built-in default\'s filament is edited and removed where it was added', () => {
  const entry = { id: 'm4x7b2qe', name: 'Low fan', purpose: 'tall parts', layers: 'thick', overrides: {}, filament_overrides: { fan_max_speed: '50' } };
  const added = after(null, (d, c) => addProfile(d, c, 'dpetg', entry));
  assert.deepEqual(added.next.filaments.changed[0].profiles.added, [{ id: 'm4x7b2qe', name: 'Low fan', purpose: 'tall parts', layers: 'thick', filament_overrides: { fan_max_speed: '50' } }]);
  assert.deepEqual(added.seen.filaments.find((f) => f.id === 'dpetg').profiles.map((p) => p.name), ['Structural', 'Draft', 'Low fan']);
  const changed = after(added.next, (d, c) => changeProfile(d, c, 'dpetg', 'm4x7b2qe', { layers: 'medium' })).next;
  assert.equal(changed.filaments.changed[0].profiles.added[0].layers, 'medium');
  const removed = after(changed, (d, c) => removeProfile(d, c, 'dpetg', 'm4x7b2qe'));
  assert.equal(removed.next.filaments, undefined, 'nothing left to say');
  assert.deepEqual(removed.seen.filaments.find((f) => f.id === 'dpetg').profiles.map((p) => p.name), ['Structural', 'Draft']);
});

test('a built-in profile removed is named under removed, its own changes dropped with it', () => {
  const changed = after(null, (d, c) => changeProfile(d, c, 'dpetg', 'dpetgdraft', { layers: 'thin' })).next;
  const { next, seen } = after(changed, (d, c) => removeProfile(d, c, 'dpetg', 'dpetgdraft'));
  assert.deepEqual(next.filaments.changed, [{ id: 'dpetg', profiles: { removed: ['dpetgdraft'] } }]);
  assert.deepEqual(seen.filaments.find((f) => f.id === 'dpetg').profiles.map((p) => p.id), ['dpetgstruct']);
});

test('filaments renamed and removed: the built-in default\'s through changed and removed, an added one in place', () => {
  const start = addFilaments(null, [ADDED]);
  const renamed = after(start, (d, c) => renameFilament(renameFilament(d, c, 'dpetg', 'Black PETG'), c, 'k3v9q2ma', 'Bright PETG'));
  assert.deepEqual(renamed.seen.filaments.map((f) => f.name), ['Black PETG', 'Bright PETG', 'PLA']);
  const removed = after(renamed.next, (d, c) => removeFilament(removeFilament(d, c, 'dpetg'), c, 'k3v9q2ma'));
  assert.deepEqual(removed.next.filaments, { removed: ['dpetg'] });
  assert.deepEqual(removed.seen.filaments.map((f) => f.id), ['dpla']);
});

test('an edit of an item no longer in the configuration throws ItemGone, and the differences given are never changed', () => {
  const start = Object.freeze({ format: 2, filaments: Object.freeze({ removed: Object.freeze(['dpla']) }) });
  const seen = merged(DEFAULT, start);
  assert.throws(() => renameFilament(start, seen, 'dpla', 'X'), ItemGone);
  assert.throws(() => changeProfile(start, seen, 'dpetg', 'gone', { layers: 'thin' }), ItemGone);
  assert.throws(() => removeProfile(start, seen, 'dpla', 'dplastd'), ItemGone);
  const next = renameFilament(start, seen, 'dpetg', 'Black PETG');
  assert.deepEqual(start, { format: 2, filaments: { removed: ['dpla'] } });
  assert.deepEqual(next, { format: 2, filaments: { removed: ['dpla'], changed: [{ id: 'dpetg', name: 'Black PETG' }] } });
});
