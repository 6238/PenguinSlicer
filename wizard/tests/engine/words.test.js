// A printer or a filament is matched by id, name, model or material: one is taken, several or none
// choose nothing (engine/words.js).
import test from 'node:test';
import assert from 'node:assert/strict';
import { findFilament, findNamed, findPrinter } from '../../engine/words.js';

const configurations = [{ id: 'c1', name: 'Workshop' }, { id: 'c2', name: 'Only me' }];
const SHOP = { id: 'p1', name: 'Shop printer', model: 'Bambu Lab H2S', configuration: 'c1' };
const CARBON = { id: 'p2', name: 'Corner', model: 'Bambu Lab X1 Carbon', configuration: 'c1' };
const MK4 = { id: 'p3', name: 'Bench', model: 'Prusa MK4', configuration: 'c2' };
const printers = [SHOP, CARBON, MK4];
const printer = (given, list = printers) => findPrinter(given, list, { configurations });

test('an id or a name that is the same counts before a model or a material', () => {
  const named = { id: 'p4', name: 'H2S', model: 'Prusa MK4', configuration: 'c1' };
  assert.deepEqual(printer('H2S', [SHOP, named]), { item: named, matched: { given: 'H2S', id: 'p4', name: 'H2S', by: 'name' } });
  assert.deepEqual(printer('p1').matched, { given: 'p1', id: 'p1', name: 'Shop printer', by: 'id' });
  assert.equal(printer(' shop PRINTER ').matched.by, 'name');
});

test('a printer matches by its model, with or without the maker, whatever its capitals and spaces', () => {
  for (const [given, item] of [['h2s', SHOP], ['Bambu Lab H2S', SHOP], ['bambulab h2s', SHOP], ['x1carbon', CARBON], ['X1 Carbon', CARBON], ['mk4', MK4], ['Prusa MK4', MK4]]) {
    const found = printer(given);
    assert.equal(found.item, item, given);
    assert.equal(found.matched.by, 'model');
  }
});

test('several of one model choose nothing and are told apart', () => {
  const second = { id: 'p9', name: 'Back room', model: 'Bambu Lab H2S', configuration: 'c2' };
  assert.deepEqual(printer('H2S', [...printers, second]), {
    code: 'claude.ambiguous_name',
    choices: [
      { id: 'p1', name: 'Shop printer', configuration: 'Workshop', model: 'Bambu Lab H2S' },
      { id: 'p9', name: 'Back room', configuration: 'Only me', model: 'Bambu Lab H2S' },
    ],
  });
});

test('none is refused with what there is, and the nearest is never taken', () => {
  for (const given of ['X1', 'H2', 'Bambu Lab', '', '-', null]) {
    const found = printer(given);
    assert.equal(found.code, 'claude.no_such_name', String(given));
    assert.deepEqual(found.choices.map((c) => c.id), ['p1', 'p2', 'p3']);
  }
});

test('a filament matches by its material, which is never the material beside it', () => {
  const black = { id: 'f1', name: 'Black PETG', material: 'PETG' };
  const carbon = { id: 'f2', name: 'Stiff', material: 'PETG-CF' };
  assert.deepEqual(findFilament('petg', [black, carbon]), { item: black, matched: { given: 'petg', id: 'f1', name: 'Black PETG', by: 'material' } });
  assert.equal(findFilament('PETG-', [black, carbon]).item, black);
  assert.equal(findFilament('petg-cf', [black, carbon]).item, carbon);
  assert.deepEqual(findFilament('PETG', [black, { id: 'f3', name: 'White', material: 'PETG' }]).choices, [
    { id: 'f1', name: 'Black PETG', material: 'PETG' }, { id: 'f3', name: 'White', material: 'PETG' },
  ]);
  assert.equal(findFilament('PLA', [black, carbon]).code, 'claude.no_such_name');
});

test('what has only a name is matched by id and name alone', () => {
  const list = [{ id: 'a', name: 'Structural' }, { id: 'b', name: 'structural ' }, { id: 'c', name: 'Draft' }];
  assert.equal(findNamed('draft', list).matched.by, 'name');
  assert.deepEqual(findNamed('Structural', list).choices, [{ id: 'a', name: 'Structural' }, { id: 'b', name: 'structural ' }]);
});
