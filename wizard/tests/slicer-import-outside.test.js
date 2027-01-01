// The names of a preset outside the table of settings (src/config/slicer-import/outside-names.js) held
// to the slice service's classification of every setting of the pinned Orca: each one the table leaves
// out is known here, so that a new Orca's setting is never told by a name made from its code.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { OUTSIDE_NAMES, changesNothing, isRecord, outsideLabel, outsideReason } from '../src/config/slicer-import/outside-names.js';

const read = (name) => JSON.parse(readFileSync(new URL(`../../slice/src/penguin_slice/settings/${name}.json`, import.meta.url), 'utf8'));

test('every setting the slice service classifies as not offered or programmatic is known, and none of the table\'s is', () => {
  const { programmatic, not_offered: notOffered, filament } = read('classification');
  const table = read('table');
  const known = new Set(OUTSIDE_NAMES);
  const left = [programmatic, notOffered, filament.programmatic, filament.not_offered].flatMap((names) => Object.keys(names));
  assert.ok(left.length > 40);
  assert.deepEqual(left.filter((name) => !known.has(name)), []);
  // a process preset's name may be a filament setting of the table and the other way round, but no name here is either
  const offered = new Set([...table.settings, ...table.filament_settings].map((e) => e.name));
  assert.deepEqual(OUTSIDE_NAMES.filter((name) => offered.has(name)), []);
});

test('a value that changes nothing: the program\'s own default, and G-code of comments alone', () => {
  assert.equal(changesNothing('raft_expansion', ['1.50']), true);
  assert.equal(changesNothing('raft_expansion', ['2']), false);
  assert.equal(changesNothing('filament_start_gcode', ['; filament start gcode\n\n']), true);
  assert.equal(changesNothing('filament_start_gcode', ['; a note\nM106 P3 S150']), false);
  assert.equal(changesNothing('not_known_to_anyone', ['']), false);
  assert.equal(isRecord('filament_notes'), true);
});

test('each setting falls under a reason true of it: G-code, a script, or one PenguinSlicer does not have', () => {
  const settings = OUTSIDE_NAMES.filter((name) => !isRecord(name) && name !== 'filament_type');
  const under = (why) => settings.filter((name) => outsideReason(name) === why);
  assert.deepEqual(under('gcode').sort(), settings.filter((name) => name.endsWith('_gcode')).sort());
  assert.equal(under('gcode').length, 4);
  assert.deepEqual(under('script'), ['post_process']);
  assert.equal(under('unknown').length, settings.length - 5);
});

test('a label: the one both programs show, else words made from the name', () => {
  assert.equal(outsideLabel('travel_speed_z'), 'Z travel');
  assert.equal(outsideLabel('a_setting_of_next_year'), 'A setting of next year');
  assert.equal(outsideLabel('constructor'), 'Constructor');
  assert.equal(outsideLabel('x'.repeat(500)).length, 60);
});
