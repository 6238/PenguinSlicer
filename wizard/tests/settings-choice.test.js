// The Settings step's Printer, Nozzle and Filament menus as rows, and what a choice on them writes
// (src/settings-choice.js; several printers' details, "Which printer a plate starts on (the
// wizard)"; the wider profile catalog's details, "What a user sees"), with the page's two lines
// catalog_lost_shown and printer_type_none, by table.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import {
  chooseNozzle, chooseTarget, filamentField, lostLine, nozzleField, nozzleKey, printerField, typeNoneLines,
} from '../src/settings-choice.js';
import { BUILT_IN_TARGET } from '../src/printer-choice.js';

const row = (model, d, flow) => ({ name: `${model} ${d} nozzle`, nozzle_flow: flow, model, nozzle_diameter_mm: d, offered: true });
const CATALOG = [
  row('Bambu Lab H2S', 0.4, 'standard'), row('Bambu Lab H2S', 0.4, 'high_flow'),
  row('Bambu Lab H2S', 0.6, 'standard'), row('Bambu Lab H2S', 0.6, 'high_flow'),
  row('Bambu Lab A1', 0.4, 'standard'), row('Bambu Lab X1 Carbon', 0.4, 'standard'),
];
const STD4 = { diameter_mm: 0.4, flow: 'standard' };
const HF6 = { diameter_mm: 0.6, flow: 'high_flow' };
const STD6 = { diameter_mm: 0.6, flow: 'standard' };
const fits = (...pairs) => pairs.map(([printer, nozzle_flow]) => ({ printer, nozzle_flow }));
const H2S_ALL = CATALOG.filter((r) => r.model === 'Bambu Lab H2S').map((r) => [r.name, r.nozzle_flow]);
const ENTRIES = {
  filaments: [
    { alias: 'Generic PETG', profiles: [{ name: 'Generic PETG @BBL H2S', fits: fits(...H2S_ALL, ['Bambu Lab X1 Carbon 0.4 nozzle', 'standard']) }] },
    { alias: 'Bambu PPA-CF', profiles: [{ name: 'Bambu PPA-CF @BBL H2S', fits: fits(...H2S_ALL) }] },
  ],
  layers: {}, process_values: {}, lost: { printers: [], filaments: ['Old CF'] },
};
const profile = (id, name) => ({ id, name, layers: 'medium', filament: 'x', process: 'y' });
const CONFIGURATION = {
  download_printers: [],
  filaments: [
    { id: 'f1', name: 'Black PPA', catalog_filament: 'Bambu PPA-CF', profiles: [profile('p1', 'Structural')] },
    { id: 'f2', name: 'Lost one', catalog_filament: 'Old CF', profiles: [profile('p2', 'Standard')] },
    { id: 'f3', name: 'PETG', catalog_filament: 'Generic PETG', profiles: [profile('p3', 'Structural')] },
  ],
};
const printer = (id, name, more = {}) => ({
  id, name, state: 'free', current: null, model: 'Bambu Lab H2S', model_standing: 'seen', nozzle: HF6, nozzles: [HF6, STD4], ...more,
});
const SHOP = printer('p1', 'Shop H2S');
const ALEX = printer('p2', "Alex's A1", { model: 'Bambu Lab A1', state: 'offline', nozzle: STD4, nozzles: [STD4] });

function state({ printers = [SHOP], target = { printer: 'p1', name: 'Shop H2S' }, nozzle = HF6, downloads = [], filament = 'PETG', sliceFor = null, removed = [] } = {}) {
  return {
    plate: { filament, profile: 'Structural', target, nozzle, sliceFor },
    configuration: { ...CONFIGURATION, download_printers: downloads },
    catalogEntries: ENTRIES,
    settingsTable: { settings: [], catalog: { printers: CATALOG } },
    printers: printers === null ? null : { printers, connectors: [], additions: [], removed, answeredAt: 0 },
  };
}

// ---- Printer

test('before the printers list the field is the target\'s name alone', () => {
  assert.deepEqual(printerField(state({ printers: null, target: BUILT_IN_TARGET })), { kind: 'plain', label: 'Printer', text: 'Bambu Lab H2S' });
});

test('with no supported printer, Printer type lists every printer type PenguinSlicer slices for, with its line for each case', () => {
  const none = printerField(state({ printers: [], target: BUILT_IN_TARGET }));
  assert.equal(none.kind, 'types');
  assert.equal(none.label, 'Printer type');
  assert.deepEqual(none.rows.map((r) => [r.key, r.label]), [['Bambu Lab A1', 'Bambu Lab A1'], ['Bambu Lab H2S', 'Bambu Lab H2S'], ['Bambu Lab X1 Carbon', 'Bambu Lab X1 Carbon']]);
  assert.equal(none.chosen, 'Bambu Lab H2S');
  assert.equal(none.line, 'For a download. This Onshape group has no printer yet.');
  const odd = printerField(state({ printers: [printer('p9', 'Odd', { model_standing: 'two_nozzles' })], target: BUILT_IN_TARGET }));
  assert.equal(odd.line, "For a download. PenguinSlicer cannot send to this Onshape group's printers yet.");
});

test('one supported printer and nothing for download is a plain line naming it', () => {
  assert.deepEqual(printerField(state()), { kind: 'plain', label: 'Printer', text: 'Shop H2S' });
});

test('several: the printers by name with their states and fitted nozzles, then For download by model, a printer the filament does not fit greyed', () => {
  const downloads = [{ printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' }];
  const printing = printer('p3', 'Garage H2S', { state: 'printing', current: { percent: 61.4, from_penguinslicer: true, sender: { name: 'Alex Chen', you: false } } });
  const field = printerField(state({ printers: [SHOP, ALEX, printing], downloads }));
  assert.equal(field.kind, 'menu');
  assert.equal(field.chosen, 'p:p1');
  assert.deepEqual(field.rows, [
    { key: 'p:p2', label: "Alex's A1", state: 'Not for PETG', stateCls: 'muted', disabled: true, line: 'Generic PETG cannot be printed on a Bambu Lab A1.' },
    { key: 'p:p3', label: 'Garage H2S', state: 'Printing 61%, Alex Chen', stateCls: 'blue', line: 'Has a 0.6 mm High Flow nozzle.' },
    { key: 'p:p1', label: 'Shop H2S', state: 'Free', stateCls: 'green', line: 'Has a 0.6 mm High Flow nozzle.' },
    { heading: 'For download' },
    { key: 'd:Bambu Lab X1 Carbon 0.4 nozzle|standard', label: 'Bambu Lab X1 Carbon' },
  ]);
});

test('a printer row says its state: not connected (no nozzle line), nozzle not known, waiting for a person, sending, your own print', () => {
  const rows = (p) => printerField(state({ printers: [SHOP, p] })).rows.find((r) => r.key === `p:${p.id}`);
  assert.deepEqual(rows(printer('p4', 'B', { state: 'offline' })), { key: 'p:p4', label: 'B', state: 'Not connected', stateCls: 'muted' });
  assert.deepEqual(rows(printer('p4', 'B', { nozzle: null })), { key: 'p:p4', label: 'B', state: 'Nozzle not known', stateCls: 'muted' });
  assert.equal(rows(printer('p4', 'B', { state: 'waiting_for_person' })).state, 'Waiting for a person');
  assert.equal(rows(printer('p4', 'B', { state: 'waiting_for_person' })).stateCls, 'amber');
  assert.equal(rows(printer('p4', 'B', { state: 'sending', current: { sent_percent: 12.7 } })).state, 'Sending 12%');
  assert.equal(rows(printer('p4', 'B', { state: 'printing', current: { percent: 5, from_penguinslicer: true, sender: { name: 'Jordan Lee', you: true } } })).state, 'Printing 5%, you');
  assert.equal(rows(printer('p4', 'B', { state: 'printing', current: { percent: 5, from_penguinslicer: false } })).state, 'Printing 5%');
});

test('choosing a printer sets its fitted nozzle; a printer type for download its entry\'s nozzle; a printer type with no printer keeps an offered nozzle', () => {
  const s = state({ printers: [SHOP, printer('p5', 'Spare H2S', { nozzle: STD6, nozzles: [STD4, STD6] })], downloads: [{ printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' }] });
  assert.deepEqual(chooseTarget(s, 'p:p5'), { target: { printer: 'p5', name: 'Spare H2S', model: 'Bambu Lab H2S' }, nozzle: STD6, nozzlePreselected: true, targetGone: null });
  assert.deepEqual(chooseTarget(s, 'd:Bambu Lab X1 Carbon 0.4 nozzle|standard'),
    { target: { printer_type: { printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' } }, nozzle: STD4, nozzlePreselected: true, targetGone: null });
  const none = state({ printers: [], target: BUILT_IN_TARGET, nozzle: STD4 });
  assert.deepEqual(chooseTarget(none, 'Bambu Lab X1 Carbon'),
    { target: { printer_type: { printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' } }, nozzle: STD4, targetGone: null });
  const hf = state({ printers: [], target: BUILT_IN_TARGET, nozzle: HF6 });
  assert.deepEqual(chooseTarget(hf, 'Bambu Lab A1').nozzle, STD4, 'the A1 offers no 0.6 mm High Flow nozzle: its first');
  assert.equal(chooseTarget(s, 'p:nobody'), null);
});

// ---- Nozzle

test('a printer\'s nozzles in list order, the fitted one marked on it now, in green', () => {
  const field = nozzleField(state());
  assert.deepEqual(field.rows, [
    { key: '0.6|high_flow', label: '0.6 mm High Flow', state: 'on Shop H2S now', stateCls: 'green' },
    { key: '0.4|standard', label: '0.4 mm standard' },
  ]);
  assert.equal(field.chosen, nozzleKey(HF6));
  assert.equal(field.line, null);
});

test('a fitted nozzle not in the list comes last; one the catalog does not hold is no row; a printer not connected is last reported', () => {
  const extra = nozzleField(state({ printers: [printer('p1', 'Shop H2S', { nozzle: STD6, nozzles: [HF6] })] }));
  assert.deepEqual(extra.rows.map((r) => [r.label, r.state ?? null]), [['0.6 mm High Flow', null], ['0.6 mm standard', 'on Shop H2S now']]);
  const odd = nozzleField(state({ printers: [printer('p1', 'Shop H2S', { nozzle: { diameter_mm: 0.8, flow: 'standard' }, nozzles: [HF6] })] }));
  assert.deepEqual(odd.rows.map((r) => r.label), ['0.6 mm High Flow']);
  const away = nozzleField(state({ printers: [printer('p1', 'Shop H2S', { state: 'offline' })] }));
  assert.deepEqual(away.rows[0], { key: '0.6|high_flow', label: '0.6 mm High Flow', state: 'last reported by Shop H2S', stateCls: 'muted' });
});

test('a printer that does not report its flow marks the standard row of its size, a Prusa the only one of its size; one with no nozzle says so', () => {
  const flowless = nozzleField(state({ printers: [printer('p1', 'Shop H2S', { nozzle: { diameter_mm: 0.4, flow: null }, nozzles: [STD4, { diameter_mm: 0.4, flow: 'high_flow' }] })], nozzle: STD4 }));
  assert.deepEqual(flowless.rows.map((r) => r.state ?? null), ['on Shop H2S now', null]);
  const HF4 = { diameter_mm: 0.4, flow: 'high_flow' };
  const marks = (p) => nozzleField(state({ printers: [printer('p1', 'Shop H2S', p)] })).rows.map((r) => [r.label, r.state ?? null]);
  assert.deepEqual(marks({ nozzle: { diameter_mm: 0.6, flow: null }, nozzles: [HF6] }), [['0.6 mm High Flow', null], ['0.6 mm standard', 'on Shop H2S now']]);
  assert.deepEqual(marks({ kind: 'prusa', nozzle: { diameter_mm: 0.6, flow: null }, nozzles: [HF6] }), [['0.6 mm High Flow', 'on Shop H2S now']]);
  assert.deepEqual(marks({ kind: 'prusa', nozzle: { diameter_mm: 0.4, flow: null }, nozzles: [HF4, STD4] }), [['0.4 mm High Flow', null], ['0.4 mm standard', 'on Shop H2S now']]);
  const silent = nozzleField(state({ printers: [printer('p1', 'Shop H2S', { nozzle: null })] }));
  assert.equal(silent.line, 'Shop H2S has not reported its nozzle yet.');
  assert.deepEqual(silent.rows.map((r) => r.state ?? null), [null, null]);
});

test('a printer type, or a printer with no nozzles listed, offers the catalog\'s sizes and flows', () => {
  const type = nozzleField(state({ printers: [], target: BUILT_IN_TARGET }));
  assert.deepEqual(type.rows.map((r) => r.label), ['0.4 mm standard', '0.4 mm High Flow', '0.6 mm standard', '0.6 mm High Flow']);
  assert.equal(type.chosen, '0.6|high_flow');
  const empty = nozzleField(state({ printers: [printer('p1', 'Shop H2S', { nozzle: null, nozzles: [] })], nozzle: STD4 }));
  assert.equal(empty.rows.length, 4);
});

test('choosing a nozzle sets the nozzle chosen alone, as the user\'s pick', () => {
  assert.deepEqual(chooseNozzle(state(), '0.4|standard'), { nozzle: STD4, nozzlePreselected: false });
  assert.equal(chooseNozzle(state(), '0.8|standard'), null);
});

// ---- Filament

test('a filament that does not fit is greyed with its line and the catalog filament\'s sentence; a lost one cannot be sliced', () => {
  const a1 = state({ printers: [ALEX], target: { printer: 'p2', name: "Alex's A1" }, nozzle: STD4, sliceFor: { printer: 'Bambu Lab A1 0.4 nozzle', nozzle_flow: 'standard' } });
  const field = filamentField(a1);
  assert.deepEqual(field.rows, [
    { key: 'Black PPA', label: 'Black PPA', disabled: true, line: 'Not for this printer', title: 'Bambu PPA-CF cannot be printed on a Bambu Lab A1.' },
    { key: 'Lost one', label: 'Lost one', disabled: true, state: 'Can no longer be sliced', stateCls: 'muted' },
    { key: 'PETG', label: 'PETG', disabled: true, line: 'Not for this printer', title: 'Generic PETG cannot be printed on a Bambu Lab A1.' },
  ]);
  assert.equal(field.chosen, 'PETG');
  assert.equal(field.noneFits, "None of this Onshape group's filaments fits Alex's A1. Add one with Add a filament in the configuration.");
});

test('on a printer type and nozzle a filament fits, it is a plain row and nothing says none fits', () => {
  const field = filamentField(state({ sliceFor: { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' } }));
  assert.deepEqual(field.rows.find((r) => r.key === 'PETG'), { key: 'PETG', label: 'PETG' });
  assert.equal(field.noneFits, null);
});

// ---- the page's lines

test('catalog_lost_shown names what the entries answer lists as lost, and nothing when nothing is', () => {
  assert.deepEqual(lostLine(state()), { lost: { printers: [], filaments: ['Old CF'] } });
  assert.equal(lostLine({ ...state(), catalogEntries: { ...ENTRIES, lost: { printers: [], filaments: [] } } }), null);
});

test('printer_type_none names each supported printer whose fitted nozzle PenguinSlicer cannot slice for, with the reason', () => {
  const a1hf = printer('p7', 'Shop A1', { model: 'Bambu Lab A1', nozzle: { diameter_mm: 0.4, flow: 'high_flow' }, nozzles: [STD4] });
  assert.deepEqual(typeNoneLines(state({ printers: [SHOP, a1hf] })),
    [{ printer: 'p7', model: 'Bambu Lab A1', diameter_mm: 0.4, flow: 'high_flow', reason: 'nozzle_not_in_catalog' }]);
});
