// The plate's target kept in step (src/plate-target.js; several printers' details, "Which printer a
// plate starts on (the wizard)"): the words of a target and a nozzle, a target and nozzle to the
// printer type and nozzle sliced for, whether a stored target holds and where it falls with the two
// sentences, a filament's fit, and the controller that keeps the store and the stored plate in step.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import {
  createPlateTarget, filamentFits, filamentLost, goneSentence, nozzleWords, settleTarget, sliceForOf, targetHolds, targetLabel,
} from '../src/plate-target.js';
import { BUILT_IN_TARGET } from '../src/printer-choice.js';
import { createStore } from '../src/state.js';

const row = (model, d, flow, offered = true) => ({ name: `${model} ${d} nozzle`, nozzle_flow: flow, model, nozzle_diameter_mm: d, offered });
const CATALOG = [
  row('Bambu Lab H2S', 0.2, 'standard'),
  row('Bambu Lab H2S', 0.4, 'standard'), row('Bambu Lab H2S', 0.4, 'high_flow'),
  row('Bambu Lab H2S', 0.6, 'standard'), row('Bambu Lab H2S', 0.6, 'high_flow'),
  row('Bambu Lab A1', 0.4, 'standard'),
  row('Bambu Lab X1 Carbon', 0.4, 'standard'), row('Bambu Lab X1 Carbon', 0.8, 'standard', false),
];
const STD4 = { diameter_mm: 0.4, flow: 'standard' };
const HF6 = { diameter_mm: 0.6, flow: 'high_flow' };
const printer = (id, name, more = {}) => ({ id, name, state: 'free', model: 'Bambu Lab H2S', model_standing: 'seen', nozzle: STD4, nozzles: [STD4, HF6], ...more });
const X1C = { printer_type: { printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' } };

test('a nozzle in words: its size and flow, standard for a 0.2 mm nozzle and one whose flow is not reported', () => {
  assert.equal(nozzleWords(HF6), '0.6 mm High Flow');
  assert.equal(nozzleWords(STD4), '0.4 mm standard');
  assert.equal(nozzleWords({ diameter_mm: 0.2, flow: 'high_flow' }), '0.2 mm standard');
  assert.equal(nozzleWords({ diameter_mm: 0.4, flow: null }), '0.4 mm standard');
});

test("a target's name is the printer's name now, else the name it last showed, or the printer type's model", () => {
  const ctx = { printers: [printer('p1', 'Shop H2S')], catalogPrinters: CATALOG };
  assert.equal(targetLabel({ printer: 'p1', name: 'Old name' }, ctx), 'Shop H2S');
  assert.equal(targetLabel({ printer: 'p9', name: 'Garage H2S' }, ctx), 'Garage H2S');
  assert.equal(targetLabel(X1C, ctx), 'Bambu Lab X1 Carbon');
  assert.equal(targetLabel(BUILT_IN_TARGET, ctx), 'Bambu Lab H2S');
});

test('the printer type and nozzle sliced for come from the target\'s model and the nozzle chosen, a stored model serving before the list', () => {
  const ctx = { printers: [printer('p1', 'Shop H2S')], catalogPrinters: CATALOG };
  assert.deepEqual(sliceForOf({ printer: 'p1', name: 'Shop H2S' }, HF6, ctx), { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' });
  assert.deepEqual(sliceForOf({ printer: 'p2', name: 'Alex', model: 'Bambu Lab A1' }, STD4, { printers: [], catalogPrinters: CATALOG }),
    { printer: 'Bambu Lab A1 0.4 nozzle', nozzle_flow: 'standard' });
  assert.deepEqual(sliceForOf(X1C, STD4, ctx), { printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' });
  assert.deepEqual(sliceForOf(X1C, { diameter_mm: 0.8, flow: 'standard' }, ctx), { reason: 'printer_type_and_nozzle_not_offered' });
  assert.deepEqual(sliceForOf({ printer: 'p3', name: 'x' }, STD4, ctx), { reason: 'model_not_known' });
});

test('a target holds while its printer is listed and supported, or its printer type is under For download or no printer is supported', () => {
  const printers = [printer('p1', 'Shop H2S'), printer('p2', 'Odd', { model_standing: 'two_nozzles' })];
  const downloadPrinters = [{ printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' }];
  const rows = [
    [{ printer: 'p1', name: 'Shop H2S' }, { printers, catalogPrinters: CATALOG }, true],
    [{ printer: 'p2', name: 'Odd' }, { printers, catalogPrinters: CATALOG }, false],
    [{ printer: 'p9', name: 'Gone' }, { printers, catalogPrinters: CATALOG }, false],
    [X1C, { printers, downloadPrinters, catalogPrinters: CATALOG }, true],
    [X1C, { printers, catalogPrinters: CATALOG }, false],
    [X1C, { printers: [], catalogPrinters: CATALOG }, true],
    [BUILT_IN_TARGET, { printers: [printers[1]], catalogPrinters: CATALOG }, true],
    [{ printer_type: { printer: 'Bambu Lab X1 Carbon 0.8 nozzle', nozzle_flow: 'standard' } }, { printers: [], catalogPrinters: CATALOG }, false],
    [{ printer_type: { printer: 'Bambu Lab H2D 0.4 nozzle', nozzle_flow: 'standard' } }, { printers: [], catalogPrinters: CATALOG }, false],
    [null, { printers, catalogPrinters: CATALOG }, false],
  ];
  for (const [target, ctx, expected] of rows) assert.equal(targetHolds(target, ctx), expected, JSON.stringify(target));
});

test('a stored target that holds keeps its nozzle chosen while the target offers it, and takes the name it shows now', () => {
  const printers = [printer('p1', 'Shop H2S renamed')];
  const kept = settleTarget({ stored: { target: { printer: 'p1', name: 'Shop H2S' }, nozzle: HF6 }, printers, catalogPrinters: CATALOG });
  assert.deepEqual(kept, { target: { printer: 'p1', name: 'Shop H2S renamed', model: 'Bambu Lab H2S' }, nozzle: HF6, preselected: false, group: null, gone: null });
  const reset = settleTarget({ stored: { target: X1C, nozzle: { diameter_mm: 0.8, flow: 'standard' } }, printers: [], catalogPrinters: CATALOG });
  assert.deepEqual(reset.nozzle, STD4);
});

test('a preselected nozzle is the target printer\'s fitted one as the list stands now; a nozzle the user picked is kept', () => {
  const shop = { printer: 'p1', name: 'Shop H2S' };
  const settle = (stored, printers) => settleTarget({ stored: { target: shop, ...stored }, printers, catalogPrinters: CATALOG });
  const rows = [
    // [what is stored, the printers list, the nozzle chosen, still preselected]
    ['a report arriving', { nozzle: STD4, preselected: true }, [printer('p1', 'Shop H2S', { nozzle: HF6 })], HF6, true],
    ['a nozzle swapped', { nozzle: HF6, preselected: true }, [printer('p1', 'Shop H2S', { nozzle: STD4 })], STD4, true],
    ['still nothing reported', { nozzle: STD4, preselected: true }, [printer('p1', 'Shop H2S', { nozzle: null })], STD4, true],
    ['the user\'s pick', { nozzle: STD4, preselected: false }, [printer('p1', 'Shop H2S', { nozzle: HF6 })], STD4, false],
    ['a plate stored before the mark', { nozzle: STD4 }, [printer('p1', 'Shop H2S', { nozzle: HF6 })], STD4, false],
    ['another printer\'s report', { nozzle: STD4, preselected: true },
      [printer('p1', 'Shop H2S', { nozzle: STD4 }), printer('p2', 'Garage H2S', { nozzle: HF6 })], STD4, true],
    // the A1 has no High Flow nozzle in the catalog: the first of its nozzles the catalog holds
    ['a fitted nozzle the printer type lacks', { nozzle: STD4, preselected: true },
      [printer('p1', 'Shop H2S', { model: 'Bambu Lab A1', nozzle: { diameter_mm: 0.4, flow: 'high_flow' }, nozzles: [STD4] })], STD4, true],
  ];
  for (const [why, stored, printers, nozzle, preselected] of rows) {
    const settled = settle(stored, printers);
    assert.deepEqual([settled.nozzle, settled.preselected], [nozzle, preselected], why);
  }
});

test('a plate with no target takes the rule\'s, and a target that went falls back by the rule naming who removed it', () => {
  const printers = [printer('p1', 'Shop H2S', { nozzle: HF6 })];
  assert.deepEqual(settleTarget({ stored: {}, printers, catalogPrinters: CATALOG }),
    { target: { printer: 'p1', name: 'Shop H2S', model: 'Bambu Lab H2S' }, nozzle: HF6, preselected: true, group: null, gone: null });
  const removed = [{ printer: 'p9', name: 'Garage H2S', by: { name: 'Sam Rivera', you: false } }];
  const fell = settleTarget({ stored: { target: { printer: 'p9', name: 'Garage' }, nozzle: STD4 }, printers, catalogPrinters: CATALOG, removed });
  assert.deepEqual(fell.gone, { name: 'Garage H2S', by: 'Sam Rivera' });
  assert.equal(goneSentence(fell.gone, 'Shop H2S'), 'Sam Rivera removed Garage H2S. The parts are now laid out for Shop H2S.');
  const mine = settleTarget({ stored: { target: { printer: 'p9', name: 'Garage' } }, printers, catalogPrinters: CATALOG, removed: [{ printer: 'p9', name: 'Garage H2S', by: { name: 'Jordan Lee', you: true } }] });
  assert.equal(mine.gone.by, 'You');
  const aged = settleTarget({ stored: { target: { printer: 'p9', name: 'Garage H2S' } }, printers, catalogPrinters: CATALOG });
  assert.equal(goneSentence(aged.gone, 'Shop H2S'), "Garage H2S is no longer among your printers. The parts are now laid out for Shop H2S.");
});

const TWO = [{ id: 'me', name: 'Only me' }, { id: 'a', name: 'Team A' }, { id: 'b', name: 'Team B' }];

test('where new parts start', () => {
  const of = (configuration, ...rest) => printer(...rest.slice(0, 2), { configuration, ...(rest[2] ?? {}) });
  const offline = { state: 'offline' };
  const type = (configuration) => ({ ...X1C.printer_type, configuration });
  const rows = [
    // [why, what is there, the target's printer or printer type, its configuration]
    ['the last printer, of whichever configuration', { printers: [of('me', 'p1', 'Bench'), of('b', 'p2', 'Shop')], lastPrinters: ['p2'] }, 'p2', 'b'],
    ['a browser\'s records of before: the first of them still there', { printers: [of('a', 'p1', 'Bench'), of('b', 'p2', 'Shop')], lastPrinters: ['p9', 'p2', 'p1'] }, 'p2', 'b'],
    ['the first connected, in the configurations\' order and then by name',
      { printers: [of('b', 'p1', 'Attic'), of('a', 'p2', 'Shop'), of('a', 'p3', 'Garage'), of('me', 'p4', 'Home', offline)] }, 'p3', 'a'],
    ['none connected: the first, in the same order', { printers: [of('b', 'p1', 'Attic', offline), of('a', 'p2', 'Shop', offline)] }, 'p2', 'a'],
    ['no printer anywhere: the first type for download, in the configurations\' order', { downloadPrinters: [type('b'), type('a')] }, X1C.printer_type, 'a'],
    ['nothing at all: the built-in default\'s, in Only me', {}, BUILT_IN_TARGET.printer_type, 'me'],
  ];
  for (const [why, there, target, group] of rows) {
    const settled = settleTarget({ configurations: TWO, group: 'b', catalogPrinters: CATALOG, ...there });
    assert.deepEqual([settled.target.printer ?? settled.target.printer_type, settled.group, settled.gone], [target, group, null], why);
  }
});

test('a plate\'s printer type is of its own configuration: for download in another alone it does not hold, and it goes with a configuration the user no longer has', () => {
  const at = { configurations: TWO, catalogPrinters: CATALOG, printers: [printer('p1', 'Bench', { configuration: 'me' })], group: 'a', stored: { target: X1C } };
  const own = settleTarget({ ...at, downloadPrinters: [{ ...X1C.printer_type, configuration: 'a' }] });
  assert.deepEqual([own.target, own.group], [X1C, 'a']);
  const another = settleTarget({ ...at, downloadPrinters: [{ ...X1C.printer_type, configuration: 'b' }] });
  assert.deepEqual([another.target.printer, another.group], ['p1', 'me']);
  const lost = settleTarget({ ...at, lost: true });
  assert.deepEqual([lost.target.printer, lost.group, lost.gone], ['p1', 'me', { name: 'Bambu Lab X1 Carbon', by: null }]);
});

test('with no printer anywhere, a printer type goes with a configuration the user no longer has', () => {
  const a1 = { printer: 'Bambu Lab A1 0.4 nozzle', nozzle_flow: 'standard' };
  const at = { configurations: TWO, catalogPrinters: CATALOG, downloadPrinters: [{ ...a1, configuration: 'b' }], group: 'c', stored: { target: X1C } };
  const lost = settleTarget({ ...at, lost: true });
  assert.deepEqual([lost.target, lost.group, lost.gone], [{ printer_type: a1 }, 'b', { name: 'Bambu Lab X1 Carbon', by: null }]);
});

test('a printer type moved off because the Onshape group now has a printer is no gone target; one no longer offered is', () => {
  const printers = [printer('p1', 'Shop H2S')];
  assert.equal(settleTarget({ stored: { target: X1C }, printers, catalogPrinters: CATALOG }).gone, null);
  const lost = { printer_type: { printer: 'Bambu Lab X1 Carbon 0.8 nozzle', nozzle_flow: 'standard' } };
  assert.deepEqual(settleTarget({ stored: { target: lost }, printers, catalogPrinters: CATALOG }).gone, { name: 'Bambu Lab X1 Carbon', by: null });
});

test("a filament fits a printer type and nozzle when the entries answer lists one of its catalog filament's profiles fitting it", () => {
  const entries = {
    filaments: [{ alias: 'Generic PETG', profiles: [{ name: 'Generic PETG @BBL H2S', fits: [{ printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' }] }] }],
    lost: { printers: [], filaments: ['Old CF'] },
  };
  assert.equal(filamentFits(entries, 'Generic PETG', { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' }), true);
  assert.equal(filamentFits(entries, 'Generic PETG', { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'standard' }), false);
  assert.equal(filamentFits(entries, 'Other', { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' }), false);
  assert.equal(filamentFits(null, 'Generic PETG', null), false);
  assert.equal(filamentLost(entries, 'Old CF'), true);
  assert.equal(filamentLost(entries, 'Generic PETG'), false);
});

// ---- the controller ---------------------------------------------------------------------------

function fakeStorage({ target = null, nozzle = null, preselected, group = 'g1' } = {}) {
  const writes = [];
  return {
    writes,
    plate: { group, target, nozzle, ...(preselected === undefined ? {} : { nozzle_preselected: preselected }) },
    plateTarget() { return { group: this.plate.group, target: this.plate.target, nozzle: this.plate.nozzle, nozzle_preselected: this.plate.nozzle_preselected === true, slices: {} }; },
    setPlateTarget(patch) { writes.push(structuredClone(patch)); this.plate = { ...this.plate, ...patch }; return Promise.resolve(true); },
  };
}

const TABLE = { settings: [], catalog: { printers: CATALOG } };
const listOf = (printers, more = {}) => ({ printers, connectors: [], additions: [], removed: [], answeredAt: 0, ...more });

test('before the printers list a new plate shows the rule\'s target over no printers and writes nothing', () => {
  const store = createStore();
  const storage = fakeStorage();
  createPlateTarget({ store, storage });
  store.set({ plateId: 'plate-1', group: 'g1', settingsTable: TABLE, configuration: { filaments: [], download_printers: [] } });
  const { plate } = store.get();
  assert.deepEqual(plate.target, BUILT_IN_TARGET);
  assert.deepEqual(plate.nozzle, HF6);
  assert.deepEqual(plate.sliceFor, { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' });
  assert.deepEqual(storage.writes, []);
});

test('a printer type for download shown before the printers list is not kept as the plate\'s target once a printer is listed', () => {
  const store = createStore();
  const storage = fakeStorage();
  createPlateTarget({ store, storage });
  store.set({ plateId: 'plate-1', group: 'g1', settingsTable: TABLE, configuration: { filaments: [], download_printers: [X1C.printer_type] } });
  assert.deepEqual(store.get().plate.target, X1C, 'the rule over no printers, written nowhere');
  assert.deepEqual(storage.writes, []);
  store.set({ printers: listOf([printer('p1', 'Shop H2S')]) });
  assert.deepEqual(store.get().plate.target, { printer: 'p1', name: 'Shop H2S', model: 'Bambu Lab H2S' });
  assert.deepEqual(storage.writes, [{ target: { printer: 'p1', name: 'Shop H2S', model: 'Bambu Lab H2S' }, nozzle: STD4, nozzle_preselected: true, group: 'g1' }]);
});

test('once the printers list is read, the rule\'s target and its configuration are written and in use, in one change', () => {
  const store = createStore();
  const storage = fakeStorage({ group: 'a' });
  createPlateTarget({ store, storage });
  store.set({ plateId: 'plate-1', group: 'a', configurations: TWO, lastPrinters: ['p2'], settingsTable: TABLE });
  const changes = [];
  store.subscribe((state, before) => { if (state.group !== before.group || state.plate.target !== before.plate.target) changes.push([state.group, state.plate.target?.printer]); });
  store.set({ printers: listOf([printer('p1', 'A H2S', { configuration: 'a' }), printer('p2', 'B A1', { model: 'Bambu Lab A1', nozzles: [STD4], configuration: 'b' })]) });
  assert.deepEqual(storage.writes, [{ target: { printer: 'p2', name: 'B A1', model: 'Bambu Lab A1' }, nozzle: STD4, nozzle_preselected: true, group: 'b' }]);
  assert.ok(changes.length > 0 && changes.every(([group, id]) => group === 'b' && id === 'p2'), JSON.stringify(changes));
  assert.deepEqual(store.get().plate.sliceFor, { printer: 'Bambu Lab A1 0.4 nozzle', nozzle_flow: 'standard' });
});

test('a printer of a configuration the user no longer has is gone, whatever the list still says', () => {
  const store = createStore();
  const storage = fakeStorage({ group: 'b', target: { printer: 'p2', name: 'Shop H2S', model: 'Bambu Lab H2S' }, nozzle: STD4 });
  createPlateTarget({ store, storage });
  const printers = listOf([printer('p1', 'Bench', { configuration: 'me' }), printer('p2', 'Shop H2S', { configuration: 'b' })]);
  store.set({ plateId: 'plate-1', group: 'b', configurations: TWO, settingsTable: TABLE, printers });
  assert.equal(store.get().plate.target.printer, 'p2');
  store.set({ configurations: TWO.slice(0, 2) });
  assert.deepEqual([store.get().plate.target.printer, store.get().group, store.get().plate.targetGone], ['p1', 'me', { name: 'Shop H2S', by: null }]);
  assert.equal(storage.writes.at(-1).group, 'me');
});

test('a stored target is taken up with the plate, and a target that goes falls back with targetGone, written once', () => {
  const store = createStore();
  const storage = fakeStorage({ target: { printer: 'p9', name: 'Garage H2S', model: 'Bambu Lab H2S' }, nozzle: STD4 });
  createPlateTarget({ store, storage });
  store.set({ plateId: 'plate-1', group: 'g1', settingsTable: TABLE });
  assert.deepEqual(store.get().plate.sliceFor, { printer: 'Bambu Lab H2S 0.4 nozzle', nozzle_flow: 'standard' }, 'from the stored model, before the list');
  store.set({ printers: listOf([printer('p1', 'Shop H2S', { nozzle: HF6 })], { removed: [{ printer: 'p9', name: 'Garage H2S', by: { name: 'Sam Rivera', you: false } }] }) });
  const { plate } = store.get();
  assert.deepEqual(plate.target, { printer: 'p1', name: 'Shop H2S', model: 'Bambu Lab H2S' });
  assert.deepEqual(plate.targetGone, { name: 'Garage H2S', by: 'Sam Rivera' });
  store.set({ printers: listOf([printer('p1', 'Shop H2S', { nozzle: HF6 })]) });
  assert.equal(storage.writes.length, 1);
});

test('a target and nozzle chosen on the Settings step are written to the stored plate, and a new plate takes its own', () => {
  const store = createStore();
  const storage = fakeStorage();
  createPlateTarget({ store, storage });
  store.set({ plateId: 'plate-1', group: 'g1', settingsTable: TABLE, printers: listOf([printer('p1', 'Shop H2S')]) });
  store.set({ plate: { nozzle: HF6, nozzlePreselected: false } });
  assert.deepEqual(storage.writes.at(-1), { target: { printer: 'p1', name: 'Shop H2S', model: 'Bambu Lab H2S' }, nozzle: HF6, nozzle_preselected: false, group: 'g1' });
  assert.deepEqual(store.get().plate.sliceFor, { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' });
  storage.plate = { group: 'g1', target: null, nozzle: null };
  store.set({ plateId: 'plate-2' });
  assert.deepEqual(store.get().plate.nozzle, STD4, 'the new plate starts on the fitted nozzle');
});

// ---- a preselected nozzle follows the target printer's report ---------------------------------

const unreported = (id, name, more = {}) => printer(id, name, { nozzle: null, nozzles: [], ...more });
const STD2 = { diameter_mm: 0.2, flow: 'standard' };

function plateOn(printers, stored = {}) {
  const store = createStore();
  const storage = fakeStorage(stored);
  createPlateTarget({ store, storage });
  store.set({ plateId: 'plate-1', group: 'g1', settingsTable: TABLE, printers: listOf(printers) });
  return { store, storage };
}

test('a plate set up before its printer reports a nozzle takes the nozzle the printer then reports', async () => {
  const { store, storage } = await plateOn([unreported('p1', 'Shop H2S')]);
  assert.deepEqual(store.get().plate.nozzle, STD2, 'nothing reported: the catalog\'s first, preselected');
  store.set({ printers: listOf([printer('p1', 'Shop H2S', { nozzle: HF6, nozzles: [HF6] })]) });
  const { plate } = store.get();
  assert.deepEqual(plate.nozzle, HF6);
  assert.deepEqual(plate.sliceFor, { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' });
  assert.deepEqual(storage.writes.at(-1), { target: { printer: 'p1', name: 'Shop H2S', model: 'Bambu Lab H2S' }, nozzle: HF6, nozzle_preselected: true, group: 'g1' });
});

test('a nozzle the user picked before the printer reports one is kept when the report comes', async () => {
  const { store, storage } = await plateOn([unreported('p1', 'Shop H2S')]);
  store.set({ plate: { nozzle: STD4, nozzlePreselected: false } });
  store.set({ printers: listOf([printer('p1', 'Shop H2S', { nozzle: HF6, nozzles: [HF6] })]) });
  assert.deepEqual([store.get().plate.nozzle, store.get().plate.nozzlePreselected], [STD4, false]);
  assert.deepEqual(storage.writes.at(-1).nozzle, STD4);
});

test('a reloaded plate whose nozzle was preselected takes the nozzle reported since; one stored before the mark keeps its own', async () => {
  const shop = { printer: 'p1', name: 'Shop H2S', model: 'Bambu Lab H2S' };
  const reported = [printer('p1', 'Shop H2S', { nozzle: HF6, nozzles: [HF6] })];
  const preselected = await plateOn(reported, { target: shop, nozzle: STD2, preselected: true });
  assert.deepEqual(preselected.store.get().plate.nozzle, HF6);
  assert.deepEqual(preselected.storage.writes, [{ target: shop, nozzle: HF6, nozzle_preselected: true, group: 'g1' }]);
  const before = await plateOn(reported, { target: shop, nozzle: STD2 });
  assert.deepEqual([before.store.get().plate.nozzle, before.store.get().plate.nozzlePreselected], [STD2, false]);
  assert.deepEqual(before.storage.writes, []);
});
