// The printer choice at the Send step, in its pure parts (src/send-choice.js; several printers'
// details, "The printer choice at the Send step"; other Bambu Lab models' design, "Refusals and
// warnings at Send"): the Printer menu's entries and each row's words (src/printer-rows.js, the
// Settings step's too), the nozzle's lines under the menu, the four
// outcomes of a change and the nozzle another printer type lacks, the nozzle's line in its three
// cases, the free-printer line, the order of the step's lines as one table, the plate-clear line
// naming the printer connector, the signed-commands warning, the lines of no supported printer, and
// a target that went. Every sentence is the design's, word for word where it quotes one.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { choiceEntries, entryKey, entryOf, printerMenuRows, rowOf } from '../src/printer-rows.js';
import {
  LINE_ORDER, changeOutcome, fittedMatches, freeLineOf, guideOf, nozzleLineOf, nozzleLinesOf, noPrinterLines,
  orderedLines, plateClearOf, signedWarningOf, targetGoneLine, typeOf,
} from '../src/send-choice.js';
import { choosingExample, printersExample } from './fakes/front_server.js';

const [ONLY_ME, POPCORN] = choosingExample('wizard-front/me.json').configurations;

// A catalog of three printer types: the H2S (0.4 mm standard, 0.6 mm standard and High Flow), the
// X1 Carbon (0.4 and 0.6 mm standard) and the A1 (0.4 mm standard only).
const row = (model, d, flow, size) => ({
  name: `${model} ${d} nozzle`, nozzle_flow: flow, model, nozzle_diameter_mm: d,
  usable_area: [[0, 0], [size[0], 0], [size[0], size[1]], [0, size[1]]], usable_height: size[1], offered: true,
});
const CATALOG = [
  row('Bambu Lab H2S', 0.4, 'standard', [340, 320]), row('Bambu Lab H2S', 0.6, 'standard', [340, 320]),
  row('Bambu Lab H2S', 0.6, 'high_flow', [340, 320]),
  row('Bambu Lab X1 Carbon', 0.4, 'standard', [256, 256]), row('Bambu Lab X1 Carbon', 0.6, 'standard', [256, 256]),
  row('Bambu Lab A1', 0.4, 'standard', [256, 256]),
];
const HF6 = { diameter_mm: 0.6, flow: 'high_flow' };
const ST4 = { diameter_mm: 0.4, flow: 'standard' };
const BASE = printersExample('printers.json').printers.find((p) => p.name === 'Shop H2S');
let n = 0;
const printer = (name, more = {}) => {
  n += 1;
  return {
    ...BASE, id: `p${String(n).padStart(16, '0')}`, name, state: 'free', current: null, nozzle: HF6, nozzles: [HF6],
    model: 'Bambu Lab H2S', model_standing: 'seen', printer_warnings: [], for_plate: null,
    printer_connector: { id: 'd0000000000000001', name: 'Shop' }, ...more,
  };
};
const printing = (name, more = {}) => printer(name, {
  state: 'printing',
  current: { ...printersExample('printers.json').printers.find((p) => p.name === 'Shop P1S').current, ...(more.current ?? {}) },
  ...Object.fromEntries(Object.entries(more).filter(([k]) => k !== 'current')),
});

// ---- the entries and the rows

test('the entries: the supported printers by name, then the printer types for download the catalog offers', () => {
  const garage = printer('Garage H2S');
  const shop = printer('shop X1C', { model: 'Bambu Lab X1 Carbon', nozzle: ST4, nozzles: [ST4] });
  const p2s = printer('Aardvark P2S', { model: 'Bambu Lab P2S', model_standing: 'slicing_only' });
  const unknown = printer('Bench', { model: null, model_standing: 'model_not_known' });
  const entries = choiceEntries({
    printers: [shop, p2s, garage, unknown], catalogPrinters: CATALOG, group: 'g1',
    downloadPrinters: [{ printer: 'Bambu Lab A1 0.4 nozzle', nozzle_flow: 'standard' }, { printer: 'Bambu Lab P1P 0.4 nozzle', nozzle_flow: 'standard' }],
  });
  assert.deepEqual(entries.map((e) => entryKey(e)), [`p:${garage.id}`, `p:${shop.id}`, 'd:g1|Bambu Lab A1 0.4 nozzle|standard']);
  assert.equal(entries[2].model, 'Bambu Lab A1');
});

test('a row for each state of a supported printer: one line under its name, its fitted nozzle in it while connected', () => {
  const HF = ' · 0.6 mm High Flow nozzle';
  const cases = [
    [printer('A'), 'Free', 'green', HF],
    [printer('B', { nozzle: null }), 'Nozzle not known', 'muted', ''],
    [printer('C', { state: 'offline', outage: BASE.outage }), 'Not connected', 'muted', ''],
    [printer('D', { state: 'not_heard_from' }), '…', 'muted', ''],
    [printer('E', { state: 'not_understood' }), '?', 'muted', HF],
    [printing('F'), 'Printing, 61%, Sam Rivera', 'blue', HF],
    [printing('G', { state: 'waiting_for_person' }), 'Waiting for a person', 'amber', HF],
    [printing('H', { current: { sender: { name: 'Alex Chen', you: true }, percent: 12.7 } }), 'Printing, 12%, you', 'blue', HF],
    [printing('I', { current: { sender: null, from_penguinslicer: false } }), 'Printing, 61%', 'blue', HF],
    [printing('J', { state: 'sending', current: { sent_percent: 40 } }), 'Sending, 40%, Sam Rivera', 'blue', HF],
    [printing('K', { state: 'preparing' }), 'Preparing', 'blue', HF],
    [printer('L', { nozzle: { diameter_mm: 0.4, flow: null } }), 'Free', 'green', ' · 0.4 mm nozzle'],
  ];
  for (const [p, state, stateCls, nozzle] of cases) {
    assert.deepEqual(rowOf({ printer: p }), { key: `p:${p.id}`, label: p.name, line: `${state}${nozzle}`, closed: { state, stateCls } });
  }
});

test('headings by configuration: each one\'s printers by name, then its printer types for download; with one configuration only For download', () => {
  const types = [{ printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard', configuration: POPCORN.id }];
  const home = printer('Home A1', { model: 'Bambu Lab A1', nozzle: ST4, configuration: ONLY_ME.id });
  const shop = printer('Shop H2S', { configuration: POPCORN.id });
  const attic = printer('Attic H2S', { configuration: POPCORN.id });
  const words = (configurations, entries) => printerMenuRows(entries, configurations).map((r) => r.heading ?? [r.label, r.line ?? null]);
  const entries = choiceEntries({ printers: [shop, home, attic], downloadPrinters: types, catalogPrinters: CATALOG, group: POPCORN.id });
  assert.deepEqual(words([ONLY_ME, POPCORN, { id: 'empty', name: 'FRC 1678' }], entries), [
    'Only me', ['Home A1', 'Free · 0.4 mm standard nozzle'],
    POPCORN.name, ['Attic H2S', 'Free · 0.6 mm High Flow nozzle'], ['Shop H2S', 'Free · 0.6 mm High Flow nozzle'], ['Bambu Lab X1 Carbon', 'For download'],
  ]);
  const one = choiceEntries({ printers: [home], downloadPrinters: [{ ...types[0], configuration: ONLY_ME.id }], catalogPrinters: CATALOG, group: ONLY_ME.id });
  assert.deepEqual(words([ONLY_ME], one), [['Home A1', 'Free · 0.4 mm standard nozzle'], 'For download', ['Bambu Lab X1 Carbon', null]]);
});

test('one type for download in two configurations: a row in each, the chosen one told by the configuration in use', () => {
  const type = { printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' };
  const entries = choiceEntries({ downloadPrinters: [{ ...type, configuration: ONLY_ME.id }, { ...type, configuration: POPCORN.id }], catalogPrinters: CATALOG, group: ONLY_ME.id });
  assert.equal(new Set(entries.map(entryKey)).size, 2);
  const target = { printer_type: type };
  assert.deepEqual([ONLY_ME.id, POPCORN.id].map((id) => entryOf(entries, target, 'Bambu Lab X1 Carbon', id).configuration), [ONLY_ME.id, POPCORN.id]);
});

// ---- the nozzle's lines under the menu

test('under the menu: the nozzle chosen, and the fitted one of a connected printer (amber when it differs) or the one last reported', () => {
  assert.deepEqual(nozzleLinesOf({ printer: printer('Shop H2S') }, HF6), [{ text: 'Nozzle chosen: 0.6 mm High Flow', amber: false }, { text: 'On Shop H2S now: 0.6 mm High Flow', amber: false }]);
  assert.deepEqual(nozzleLinesOf({ printer: printer('Shop H2S', { nozzle: ST4 }) }, HF6)[1], { text: 'On Shop H2S now: 0.4 mm standard', amber: true });
  assert.deepEqual(nozzleLinesOf({ printer: printer('Shop H2S', { nozzle: null }) }, HF6)[1], { text: 'On Shop H2S now: not reported yet', amber: false });
  assert.deepEqual(nozzleLinesOf({ printer: printer('Alex\'s X1C', { state: 'offline' }) }, HF6)[1], { text: 'Last reported by Alex\'s X1C: 0.6 mm High Flow', amber: false });
  assert.deepEqual(nozzleLinesOf({ printer: printer('Alex\'s X1C', { state: 'offline', nozzle: null }) }, HF6), [{ text: 'Nozzle chosen: 0.6 mm High Flow', amber: false }]);
  assert.deepEqual(nozzleLinesOf({ type: { printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' } }, ST4), [{ text: 'Nozzle chosen: 0.4 mm standard', amber: false }]);
});

test('a fitted nozzle matches the one chosen by size and flow, and by size alone when the printer reports no flow', () => {
  assert.equal(fittedMatches(HF6, HF6), true);
  assert.equal(fittedMatches(ST4, HF6), false);
  assert.equal(fittedMatches({ diameter_mm: 0.6, flow: 'standard' }, HF6), false);
  assert.equal(fittedMatches({ diameter_mm: 0.6, flow: null }, HF6), true);
  assert.equal(fittedMatches({ diameter_mm: 0.2, flow: 'high_flow' }, { diameter_mm: 0.2, flow: 'standard' }), true);
  assert.equal(fittedMatches(null, HF6), false);
});

// ---- the four outcomes of a change

const SLICED = 'Bambu Lab H2S 0.6 nozzle|high_flow';

test('the same printer type with the nozzle chosen: the same sliced file, nothing sliced again', () => {
  const other = printer('Garage H2S');
  const o = changeOutcome({ entry: { printer: other }, nozzle: HF6, catalog: CATALOG, slicedKey: SLICED });
  assert.deepEqual(o, { kind: 'same', outcome: 'same_slice', line: null });
});

test('a printer type with no such nozzle: the line and Change settings, nothing sliced', () => {
  const a1 = printer('Alex\'s A1', { model: 'Bambu Lab A1', nozzle: ST4 });
  const o = changeOutcome({ entry: { printer: a1 }, nozzle: HF6, catalog: CATALOG, slicedKey: SLICED });
  assert.deepEqual(o, { kind: 'no_nozzle', outcome: 'change_settings', line: 'A Bambu Lab A1 has no High Flow nozzle. Choose a nozzle for Alex\'s A1 on the Settings step.' });
  const x1 = printer('Alex\'s X1C', { model: 'Bambu Lab X1 Carbon', nozzle: ST4 });
  const o8 = changeOutcome({ entry: { printer: x1 }, nozzle: { diameter_mm: 0.8, flow: 'standard' }, catalog: CATALOG, slicedKey: SLICED });
  assert.equal(o8.line, 'A Bambu Lab X1 Carbon has no 0.8 mm standard nozzle. Choose a nozzle for Alex\'s X1C on the Settings step.');
});

test('another printer type the check refuses: the Settings step\'s sentence, with Change settings', () => {
  const x1 = printer('Alex\'s X1C', { model: 'Bambu Lab X1 Carbon', nozzle: { diameter_mm: 0.6, flow: 'standard' } });
  const line = 'Structural sets Outer wall acceleration to 20000 mm/s². A Bambu Lab X1 Carbon takes at most 12000 mm/s². Choose another nozzle or profile.';
  const o = changeOutcome({ entry: { printer: x1 }, nozzle: { diameter_mm: 0.6, flow: 'standard' }, catalog: CATALOG, slicedKey: SLICED, checkLine: line });
  assert.deepEqual(o, { kind: 'settings', outcome: 'change_settings', line: null, lines: [line] });
});

test('another printer type whose configuration lacks the filament or the profile: the line, and the Settings step to choose', () => {
  const entry = { printer: printer('Home X1C', { model: 'Bambu Lab X1 Carbon', nozzle: ST4 }) };
  const line = (missing) => changeOutcome({ entry, nozzle: ST4, catalog: CATALOG, slicedKey: SLICED, missing });
  assert.deepEqual(line({ filament: 'PLA' }), { kind: 'settings', outcome: 'change_settings', line: 'Home X1C has no PLA set up. Choose a filament on the Settings step.' });
  assert.equal(line({ profile: 'Structural', filament: 'PETG' }).line, 'Home X1C has no Structural profile for PETG. Choose a profile on the Settings step.');
  // parts that go as they are need neither
  assert.equal(changeOutcome({ entry: { printer: printer('Home H2S') }, nozzle: HF6, catalog: CATALOG, slicedKey: SLICED, missing: { filament: 'PLA' } }).kind, 'same');
});

test('another printer type with instances that do not fit as laid out: Lay out for', () => {
  const x1 = printer('Alex\'s X1C', { model: 'Bambu Lab X1 Carbon', nozzle: { diameter_mm: 0.6, flow: 'standard' } });
  const o = changeOutcome({ entry: { printer: x1 }, nozzle: { diameter_mm: 0.6, flow: 'standard' }, catalog: CATALOG, slicedKey: SLICED, fit: { outside: 3, total: 16 } });
  assert.deepEqual(o, { kind: 'layout', outcome: 'lay_out', line: '3 of 16 instances do not fit on Alex\'s X1C (256 × 256 mm) as they are laid out.' });
});

test('another printer type where every instance fits: sliced again for it', () => {
  const x1 = printer('Alex\'s X1C', { model: 'Bambu Lab X1 Carbon', nozzle: { diameter_mm: 0.6, flow: 'standard' } });
  const o = changeOutcome({ entry: { printer: x1 }, nozzle: { diameter_mm: 0.6, flow: 'standard' }, catalog: CATALOG, slicedKey: SLICED, fit: { outside: 0, total: 16 } });
  assert.deepEqual(o, { kind: 'slice', outcome: 'slice_again', line: 'Alex\'s X1C is a Bambu Lab X1 Carbon. The parts are sliced again for it.' });
  const [type] = choiceEntries({ printers: [], catalogPrinters: CATALOG, downloadPrinters: [{ printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' }] });
  assert.equal(changeOutcome({ entry: type, nozzle: ST4, catalog: CATALOG, slicedKey: SLICED }).line, 'The parts are sliced again for a Bambu Lab X1 Carbon.');
});

test('a printer type for download whose sliced file is live: Download only', () => {
  const [type] = choiceEntries({ printers: [], catalogPrinters: CATALOG, downloadPrinters: [{ printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' }] });
  assert.deepEqual(changeOutcome({ entry: type, nozzle: HF6, catalog: CATALOG, slicedKey: SLICED }), { kind: 'same', outcome: 'download_only', line: null });
});

test('the printer type and nozzle of an entry: the plate configuration\'s two fields, or why there are none', () => {
  assert.deepEqual(typeOf({ printer: printer('A') }, HF6, CATALOG), { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' });
  assert.deepEqual(typeOf({ printer: printer('A1', { model: 'Bambu Lab A1' }) }, HF6, CATALOG), { reason: 'nozzle_not_in_catalog' });
});

// ---- the nozzle's line

test('the nozzle\'s line: not reported, another fitted (with Slice for … instead when the catalog holds it), and a flow not reported', () => {
  assert.deepEqual(nozzleLineOf(printer('Shop H2S', { nozzle: null }), HF6, CATALOG), {
    kind: 'not_reported', what: 'PenguinSlicer cannot check the nozzle until Shop H2S reports it.', todo: 'Send turns on when it does. You can download the file now.', sendOff: true, instead: null,
  });
  assert.deepEqual(nozzleLineOf(printer('Shop H2S', { nozzle: ST4 }), HF6, CATALOG), {
    kind: 'mismatch', what: 'Shop H2S has a 0.4 mm standard nozzle. Fit the 0.6 mm High Flow nozzle.', todo: null, sendOff: true,
    instead: { nozzle: ST4, label: 'Slice for the 0.4 mm standard nozzle instead' },
  });
  // an A1 reporting High Flow: no Slice for … instead
  const a1 = printer('Alex\'s A1', { model: 'Bambu Lab A1', nozzle: { diameter_mm: 0.4, flow: 'high_flow' } });
  assert.equal(nozzleLineOf(a1, ST4, CATALOG).instead, null);
  assert.deepEqual(nozzleLineOf(printer('Shop P1S', { nozzle: { diameter_mm: 0.6, flow: null } }), HF6, CATALOG), {
    kind: 'flow_unknown', grey: 'Shop P1S does not report its nozzle flow. Check that it has a 0.6 mm High Flow nozzle.', sendOff: false,
  });
  assert.equal(nozzleLineOf(printer('Shop H2S'), HF6, CATALOG), null);
  // a printer not connected: its lines say why Send is off, not the nozzle
  assert.equal(nozzleLineOf(printer('Shop H2S', { state: 'offline', nozzle: ST4 }), HF6, CATALOG), null);
});

// ---- the free-printer line

test('the free-printer line: the first other printer by name that is free and takes the plate as it is', () => {
  const chosen = printing('Shop H2S');
  const takes = printer('Garage H2S');
  const otherType = printer('Alex\'s X1C', { model: 'Bambu Lab X1 Carbon', nozzle: { diameter_mm: 0.6, flow: 'standard' } });
  const wrongNozzle = printer('Bench H2S', { nozzle: ST4 });
  const refused = printer('Attic H2S', { for_plate: { send_allowed: false, refusal: { code: 'delivery.storage_card_missing', message: 'm', remedy: 'r' }, print_from: null, warnings: [] } });
  const ctx = { nozzle: HF6, catalog: CATALOG, slicedKey: SLICED };
  assert.deepEqual(freeLineOf(chosen, [refused, wrongNozzle, otherType, takes, chosen], ctx), { printer: takes.id, what: 'Garage H2S is free and can print these parts as they are laid out.', label: 'Choose Garage H2S' });
  assert.equal(freeLineOf(printer('Free H2S'), [takes], ctx), null);
  const notConnected = printer('Shop H2S', { state: 'offline' });
  assert.equal(freeLineOf(notConnected, [notConnected, takes], ctx).printer, takes.id);
});

test('a free printer in another configuration is named as one of the same is', () => {
  const chosen = printing('Shop H2S', { configuration: POPCORN.id });
  const home = printer('Home H2S', { configuration: ONLY_ME.id });
  assert.equal(freeLineOf(chosen, [chosen, home], { nozzle: HF6, catalog: CATALOG, slicedKey: SLICED }).printer, home.id);
});

// ---- the order of the lines

test('the order of the Send step\'s lines is one table: each row present or absent, and all in order', () => {
  assert.deepEqual(LINE_ORDER, ['nozzle', 'refusal', 'state', 'change', 'free', 'warning', 'clear', 'grey']);
  const all = Object.fromEntries([...LINE_ORDER].reverse().map((k) => [k, { k }]));
  assert.deepEqual(orderedLines(all).map((l) => l.k), LINE_ORDER);
  for (const k of LINE_ORDER) {
    assert.deepEqual(orderedLines({ [k]: { k } }).map((l) => l.k), [k]);
    const without = Object.fromEntries(Object.entries(all).filter(([key]) => key !== k));
    assert.deepEqual(orderedLines(without).map((l) => l.k), LINE_ORDER.filter((x) => x !== k));
  }
});

// ---- the plate-clear line, the warning, no printer and a target gone

test('the plate-clear line names the printer, and its printer connector when the list has several', () => {
  const p = printer('Alex\'s X1C', { printer_connector: { id: 'd1', name: 'Alex\'s house' } });
  assert.equal(plateClearOf(p, 1), 'Check that the plate of Alex\'s X1C is clear');
  assert.equal(plateClearOf(p, 2), 'Check that the plate of Alex\'s X1C (printer connector Alex\'s house) is clear');
});

test('the signed-commands warning: the printer\'s warning with How to check, to the guide page\'s section for its family', () => {
  const p1s = printersExample('printers.json').printers.find((p) => p.name === 'Shop P1S');
  const w = signedWarningOf(p1s);
  assert.equal(w.what, p1s.printer_warnings[0].message);
  assert.equal(w.todo, p1s.printer_warnings[0].remedy);
  assert.deepEqual(w.link, { text: 'How to check', href: '/docs/printer-models#the-p1-family-the-bambu-lab-p1p-and-p1s' });
  assert.equal(signedWarningOf(printer('Shop H2S')), null);
  assert.equal(guideOf('Bambu Lab H2S'), '/docs/printer-models#the-h2-family-the-bambu-lab-h2s');
  assert.equal(guideOf('Bambu Lab X1E'), '/docs/printer-models#the-x1-family-the-bambu-lab-x1-carbon-x1-and-x1e');
  assert.equal(guideOf('Bambu Lab A1 mini'), '/docs/printer-models#the-a1-family-the-bambu-lab-a1-and-a1-mini');
  assert.equal(guideOf('Bambu Lab P2S'), '/docs/printer-models#the-bambu-lab-p2s');
  assert.equal(guideOf(null), '/docs/printer-models#which-models-penguinslicer-sends-to');
});

test('no supported printer: the two lines when the user has none, and when none the user has is supported', () => {
  assert.deepEqual(noPrinterLines([]), ['You have no printer yet.', 'To add one, press No printer at the top of the panel.']);
  assert.deepEqual(noPrinterLines([printer('Garage P2S', { model_standing: 'slicing_only' })]), [
    'PenguinSlicer cannot send to your printers yet.', 'Each printer\'s line in the configuration says why.',
  ]);
});

test('a target that went: who removed it and what is chosen in its place, or that it is no longer listed', () => {
  assert.equal(targetGoneLine({ name: 'Garage H2S', by: 'Sam Rivera' }, 'Shop H2S'), 'Sam Rivera removed Garage H2S. Shop H2S is chosen in its place.');
  assert.equal(targetGoneLine({ name: 'Old X1C', by: null }, 'Shop H2S'), 'Old X1C is no longer among your printers. Shop H2S is chosen in its place.');
});

test('a fitted nozzle whose flow is not reported reads as its size alone', () => {
  const p = printer('Shop P1S', { nozzle: { diameter_mm: 0.4, flow: null } });
  assert.deepEqual(nozzleLinesOf({ printer: p }, HF6)[1], { text: 'On Shop P1S now: 0.4 mm', amber: true });
});
