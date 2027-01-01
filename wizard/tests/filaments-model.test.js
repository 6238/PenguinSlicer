// The pure words and rules of a filament's section (src/config/filaments/filament-model.js; the
// editing design's "A filament's section", the wider profile catalog's "Lost and no longer
// offered"): the filaments in the list's order, a profile's row, the name's two refusals, the line of
// the catalog filament a filament is on, Remove this filament's question and when it is off, and the
// history's lines of a rename and a removal. The screens drawing them are filaments-section.test.js.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import {
  catalogLine, nameProblem, onlyFilament, profileRowLine, removeLine, removeQuestion, renameLine, shownName, sortedFilaments,
} from '../src/config/filaments/filament-model.js';
import { LINE_SENTENCE } from '../src/sentences/config-sentences.js';
import { groupScope } from '../src/config/filaments/catalog-search.js';
import { cleanTyped } from '../src/panel/typed-names.js';
import { builtInDefaultAnswer, catalogEntriesFor } from './fakes/front_server.js';

const example = (path) => JSON.parse(readFileSync(new URL(`../../contracts/examples/${path}`, import.meta.url), 'utf8'));
const NEW = example('wizard-front/configuration-new.json').configuration;
const DEFAULT = builtInDefaultAnswer().configuration;

test('the filaments stand alphabetically after case folding, a built-in default\'s twin named with its suffix', () => {
  const configuration = {
    filaments: [
      { id: 'b', name: 'petg' }, { id: 'a', name: 'Black PPA' }, { id: 'c', name: 'PA6-CF' }, { id: 'd', name: 'PETG', display_suffix: ' (PenguinSlicer)' },
    ],
  };
  assert.deepEqual(sortedFilaments(configuration).map(shownName), ['Black PPA', 'PA6-CF', 'petg', 'PETG (PenguinSlicer)']);
  assert.deepEqual(sortedFilaments(null), []);
});

test('a profile\'s row reads what it is for, then its Layers', () => {
  assert.equal(profileRowLine({ purpose: 'Strong parts: 6 walls, 40% infill', layers: 'medium' }), 'Strong parts: 6 walls, 40% infill · Medium');
  assert.equal(profileRowLine({ purpose: 'Quick test fits', layers: 'thick' }), 'Quick test fits · Thick');
  assert.equal(profileRowLine({ purpose: 'Odd', layers: 'other' }), 'Odd');
});

test('a filament\'s name: 1 to 40 characters, and no other filament of that name in any case', () => {
  assert.equal(nameProblem('Black PETG', NEW, 'dpetg'), null, 'its own name');
  assert.equal(nameProblem('  Navy PETG ', NEW, 'dpetg'), null);
  assert.equal(nameProblem('', NEW, 'dpetg'), 'A name has 1 to 40 characters.');
  assert.equal(nameProblem('   ', NEW, 'dpetg'), 'A name has 1 to 40 characters.');
  assert.equal(nameProblem('x'.repeat(41), NEW, 'dpetg'), 'A name has 1 to 40 characters.');
  assert.equal(nameProblem('x'.repeat(40), NEW, 'dpetg'), null);
  assert.equal(nameProblem('orange petg', NEW, 'dpetg'), 'Another filament is already named orange petg.');
  assert.equal(nameProblem('G-Flex PETG', NEW, 'dpetg'), 'Another filament is already named G-Flex PETG.');
});

test('a filament\'s name is counted in characters as the front server counts them, and one reading alike through a compatibility form is taken', () => {
  const emoji = '\u{1F9F5}'.repeat(25);
  assert.equal(nameProblem(emoji, NEW, 'dpetg'), null, '25 characters, 50 UTF-16 units');
  assert.equal(nameProblem('\u{1F9F5}'.repeat(41), NEW, 'dpetg'), 'A name has 1 to 40 characters.');
  assert.equal(nameProblem('\uFF4F\uFF52\uFF41\uFF4E\uFF47\uFF45 PETG', NEW, 'dpetg'), 'Another filament is already named \uFF4F\uFF52\uFF41\uFF4E\uFF47\uFF45 PETG.');
});

test('a filament\'s typed name loses its invisible characters before it is compared and saved', () => {
  assert.equal(cleanTyped('Orange\u200B PETG'), 'Orange PETG');
  assert.equal(nameProblem(cleanTyped('Orange P\u200BETG'), NEW, 'dpetg'), 'Another filament is already named Orange PETG.');
});

const entries = (filament) => ({ filaments: filament ? [filament] : [], lost: { printers: [], filaments: [] } });

test('the catalog filament\'s line: lost, no longer offered, standard values on a High Flow nozzle, or none', () => {
  const petg = { id: 'dpetg', name: 'PETG', catalog_filament: 'Generic PETG', profiles: [] };
  const fits = (noHighFlow) => ({ alias: 'Generic PETG', offered: true, profiles: [{ name: 'Generic PETG @BBL H2S', fits: [{ printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow', ...(noHighFlow ? { no_high_flow_form: true } : {}) }] }] });
  const h2s = new Set(['Bambu Lab H2S 0.6 nozzle']);
  assert.equal(catalogLine(petg, entries(fits(false)), h2s), null);
  assert.deepEqual(catalogLine(petg, entries(fits(true)), h2s), { kind: 'muted', text: 'Standard nozzle values on a High Flow nozzle.' });
  assert.deepEqual(catalogLine(petg, entries({ ...fits(true), offered: false }), h2s), { kind: 'muted', text: 'No longer offered. It still slices.' });
  assert.deepEqual(catalogLine({ ...petg, no_longer_offered: true }, entries(fits(false)), h2s), { kind: 'muted', text: 'No longer offered. It still slices.' }, 'one the built-in default dropped');
  const lost = { filaments: [], lost: { printers: [], filaments: ['Generic PETG'] } };
  assert.deepEqual(catalogLine({ ...petg, no_longer_offered: true }, lost, h2s), {
    kind: 'amber', text: 'PenguinSlicer can no longer slice with this filament. Add another filament and remove this one.',
  });
  assert.equal(catalogLine(petg, null, h2s), null, 'before the catalog entries are read');
  assert.equal(catalogLine(petg, entries(null), h2s), null, 'a catalog filament the entries were not asked for');
});

test('standard nozzle values on a High Flow nozzle only for a High Flow nozzle this Onshape group has, never for another printer type\'s fit', () => {
  // the real answer gives each filament's fits on every printer type and nozzle of the catalog,
  // whatever was asked: here the X1 Carbon's High Flow fit is marked, the H2S's are not
  const petg = { id: 'dpetg', name: 'PETG', catalog_filament: 'Generic PETG', profiles: [] };
  const answer = entries({
    alias: 'Generic PETG', offered: true, profiles: [
      { name: 'Generic PETG @BBL H2S', fits: [{ printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'standard' }, { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' }] },
      { name: 'Generic PETG @BBL X1C', fits: [{ printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'high_flow', no_high_flow_form: true }] },
    ],
  });
  assert.equal(catalogLine(petg, answer, new Set(['Bambu Lab H2S 0.6 nozzle'])), null);
  assert.deepEqual(catalogLine(petg, answer, new Set(['Bambu Lab H2S 0.6 nozzle', 'Bambu Lab X1 Carbon 0.4 nozzle'])),
    { kind: 'muted', text: 'Standard nozzle values on a High Flow nozzle.' }, 'once this Onshape group has an X1 Carbon with a High Flow nozzle');
  assert.equal(catalogLine(petg, answer, new Set()), null, 'no High Flow nozzle at all');
  // the same over the fake front server's answer, which carries such a marked fit for every filament
  const asked = catalogEntriesFor({ printers: [{ printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' }], filaments: ['Generic PETG'] });
  assert.ok(asked.filaments[0].profiles.some((p) => p.fits.some((f) => f.no_high_flow_form === true && !f.printer.startsWith('Bambu Lab H2S'))));
  const scope = groupScope({ printers: [], downloadPrinters: [], catalogPrinters: example('settings-table-2.json').catalog.printers });
  assert.equal(catalogLine(petg, asked, scope.highFlow), null, 'the built-in default\'s H2S 0.6 mm High Flow nozzle');
});

test('Remove this filament asks naming every profile, and is off for the only filament', () => {
  const petg = DEFAULT.filaments.find((f) => f.id === 'dpetg');
  assert.equal(removeQuestion(petg, '6238 (Popcorn Penguins)'),
    'Remove PETG and its profiles Structural, Pulley, Mount and Draft? Everyone in 6238 (Popcorn Penguins) loses them.');
  const pla = DEFAULT.filaments.find((f) => f.id === 'dpla');
  assert.equal(removeQuestion(pla, null), 'Remove PLA and its profile Standard? Everyone in your Onshape group loses them.');
  assert.equal(removeQuestion(pla, null, { onlyMe: true }), 'Remove PLA and its profile Standard?');
  assert.equal(onlyFilament(DEFAULT), false);
  assert.equal(onlyFilament({ filaments: [pla] }), true);
});

test('the history\'s lines of a rename and a removal, as the green message says them', () => {
  const petg = NEW.filaments.find((f) => f.id === 'dpetg');
  assert.deepEqual(renameLine(petg, 'Navy PETG'), { what: 'filament', how: 'renamed', name: 'Navy PETG', old_name: 'Black PETG' });
  assert.equal(LINE_SENTENCE(renameLine(petg, 'Navy PETG')), 'Renamed the filament Black PETG to Navy PETG.');
  assert.equal(LINE_SENTENCE(removeLine(petg)), 'Removed the filament Black PETG.');
});
