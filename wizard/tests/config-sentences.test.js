// The configuration area's sentences that are built from parts (src/sentences/config-sentences.js):
// the history's line as the green message after a save and the History say it, word for word where
// the specs quote it, and the one on-screen form of a printer type and nozzle. The wording rules
// over every export are tests/sentences-rules.test.js's.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { LINE_SENTENCE, PRINTER_TYPE_AND_NOZZLE, millimetres } from '../src/sentences/config-sentences.js';

test('a printer type and nozzle: "<model>, <d> mm <flow> nozzle", the flow always written', () => {
  assert.equal(PRINTER_TYPE_AND_NOZZLE('Bambu Lab X1 Carbon', 0.4, 'standard'), 'Bambu Lab X1 Carbon, 0.4 mm standard nozzle');
  assert.equal(PRINTER_TYPE_AND_NOZZLE('Bambu Lab H2S', 0.6, 'high_flow'), 'Bambu Lab H2S, 0.6 mm High Flow nozzle');
  assert.equal(millimetres(0.6000000001), '0.6');
});

test('the history\'s lines in the specs\' words', () => {
  const cases = [
    [{ what: 'filament', how: 'added', name: 'Generic PETG', profiles: ['Standard'] }, 'Added the filament Generic PETG, with the profile Standard.'],
    [{ what: 'filament', how: 'added', name: 'PETG', profiles: ['Structural', 'Pulley', 'Draft'] }, 'Added the filament PETG, with the profiles Structural, Pulley and Draft.'],
    [{ what: 'filament', how: 'renamed', name: 'Black PETG', old_name: 'PETG' }, 'Renamed the filament PETG to Black PETG.'],
    [{ what: 'filament', how: 'removed', name: 'PETG' }, 'Removed the filament PETG.'],
    [{ what: 'profile', how: 'renamed', name: 'Quick', old_name: 'Draft', filament: 'PETG' }, 'Renamed the profile Draft of PETG to Quick.'],
    [{ what: 'profile', how: 'added', name: 'Quick', filament: 'PETG' }, 'Added the profile Quick of PETG.'],
    [{ what: 'profile', how: 'removed', name: 'Quick', filament: 'PETG' }, 'Removed the profile Quick of PETG.'],
    [{ what: 'profile_layers', how: 'changed', name: 'Structural', filament: 'PETG', value: 'thin' }, 'Changed the layers of Structural of PETG to Thin.'],
    [{ what: 'profile_purpose', how: 'changed', name: 'Structural', filament: 'PETG' }, 'Changed what Structural of PETG is for.'],
    [{ what: 'profile_settings', how: 'changed', name: 'Structural', filament: 'PETG' }, 'Changed the settings of Structural of PETG.'],
    [{ what: 'download_printer', how: 'added', name: 'Bambu Lab X1 Carbon', printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' }, 'Added Bambu Lab X1 Carbon, 0.4 mm standard nozzle under For download.'],
    [{ what: 'download_printer', how: 'removed', name: 'Bambu Lab X1 Carbon', printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' }, 'Removed Bambu Lab X1 Carbon from For download.'],
    [{ what: 'printer_connector', how: 'moved_out', name: 'Shop', configuration: 'FRC 1678' }, 'Moved the printer connector Shop to FRC 1678.'],
    [{ what: 'printer_connector', how: 'moved_in', name: 'Shop', configuration: '6238 (Popcorn Penguins)' }, 'Moved the printer connector Shop here from 6238 (Popcorn Penguins).'],
    [{ what: 'unusable_replaced', how: 'changed', name: '' }, 'Replaced the saved configuration that could not be used.'],
    [{ what: 'section', how: 'changed', name: 'PETG' }, 'Changed PETG.'],
    [{ what: 'a_line_of_later', how: 'changed', name: 'Uploaded files' }, 'Changed Uploaded files.'],
  ];
  for (const [line, sentence] of cases) assert.equal(LINE_SENTENCE(line), sentence, JSON.stringify(line));
});
