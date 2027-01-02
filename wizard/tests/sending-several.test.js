// The Send step's printer choice, in the parts that need no drawing (src/sending.js's `choice`;
// several printers' details, "The printer choice at the Send step"): the rows and the chosen one,
// a change to each of its outcomes with Go back, the nozzle's line and Slice for … instead, the
// free-printer line, the signed-commands warning, the plate-clear line naming the printer
// connector, the Printing line, no supported printer, a target that went, the send naming the
// printer, the user's last printer, a printer of another configuration, a printer removed dropped at once, and the page line
// printer_chosen. The store holds the printers list as printer.js keeps it; the printer's status
// follows the plate's target as printer.js's does (printers-list.test.js shows that part).
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createPrintersList } from '../src/printer.js';
import { createSending } from '../src/sending.js';
import { createStore } from '../src/state.js';
import { FakeClock, settle } from './fakes/clock.js';
import { printersExample } from './fakes/front_server.js';

const GROUP = '61a9c0d2e4b7f80012345678';
const SLICE = '5e2b8c19';
const row = (model, d, flow, size) => ({
  name: `${model} ${d} nozzle`, nozzle_flow: flow, model, nozzle_diameter_mm: d,
  usable_area: [[0, 0], [size, 0], [size, size], [0, size]], usable_height: size, offered: true,
});
const CATALOG = [
  row('Bambu Lab H2S', 0.4, 'standard', 320), row('Bambu Lab H2S', 0.6, 'high_flow', 320),
  row('Bambu Lab X1 Carbon', 0.4, 'standard', 256), row('Bambu Lab A1', 0.4, 'standard', 256),
];
const TABLE = {
  settings: [{ name: 'outer_wall_acceleration', label: 'Outer wall acceleration', unit: 'mm/s²' }],
  filament_settings: [],
  catalog: { printers: CATALOG },
};
const ST4 = { diameter_mm: 0.4, flow: 'standard' };
const HF6 = { diameter_mm: 0.6, flow: 'high_flow' };
const H2S_ST4 = { printer: 'Bambu Lab H2S 0.4 nozzle', nozzle_flow: 'standard' };
const BASE = printersExample('printers.json').printers.find((p) => p.name === 'Shop H2S');
const BUSY = printersExample('printers.json').printers.find((p) => p.name === 'Shop P1S').current;
const printer = (id, name, more = {}) => ({
  ...BASE, id, name, state: 'free', current: null, last_ending: null, printer_notice: null, nozzle: ST4, nozzles: [ST4],
  model: 'Bambu Lab H2S', model_standing: 'seen', printer_warnings: [], for_plate: null,
  printer_connector: { id: 'd3f8a61c09b27e450', name: 'Shop' }, ...more,
});
const NO_PRINTER = { state: 'no_printer' };
const SHOP = 'p1000000000000001';
const GARAGE = 'p1000000000000002';
const X1C = 'p1000000000000003';
const ENTRIES = { filaments: [{ alias: 'Generic PETG', profiles: [{ name: 'Generic PETG @BBL', fits: [H2S_ST4, { printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' }] }] }] };
const CONFIGURATION = {
  download_printers: [{ printer: 'Bambu Lab A1 0.4 nozzle', nozzle_flow: 'standard' }],
  filaments: [{ id: 'dpetg', name: 'PETG', catalog_filament: 'Generic PETG', profiles: [{ id: 'dpetgstruct', name: 'Structural', layers: 'medium' }] }],
};

function fakeSlicing() {
  const listeners = new Set();
  let m = { kind: 'done', slice: SLICE, body: {}, details: {} };
  return {
    model: () => m,
    set(next) { m = next; for (const l of [...listeners]) l(); },
    subscribe(l) { listeners.add(l); return () => listeners.delete(l); },
    expire() {},
  };
}

// A fake request module: the check answers as `check` says, a send as `send` says.
function fakeApi({ check = { problems: [] }, send = { ok: true, status: 202, body: { delivery: 'j1' } } } = {}) {
  const calls = [];
  return {
    calls,
    get: async (path) => { calls.push(['GET', path]); return { ok: false, report: { code: 'front.no_such_request' } }; },
    post: async (path, { json, group }) => {
      calls.push(['POST', path, json, group]);
      if (path === '/api/profiles/check') return { ok: true, status: 200, body: check };
      return typeof send === 'function' ? send(json) : send;
    },
  };
}

function setUp({
  printers = [printer(SHOP, 'Shop H2S'), printer(GARAGE, 'Garage H2S'), printer(X1C, 'Alex X1C', { model: 'Bambu Lab X1 Carbon' })],
  connectors = [{ id: 'd3f8a61c09b27e450', name: 'Shop' }], removed = [], target = { printer: SHOP, name: 'Shop H2S', model: 'Bambu Lab H2S' },
  nozzle = ST4, nozzlePreselected = false, api = fakeApi(), fitCheck = null, targetGone = null, sliceFor = H2S_ST4, printing = null, withPartChanges,
} = {}) {
  const clock = new FakeClock();
  const store = createStore();
  const lines = [];
  const went = [];
  store.set({
    group: GROUP, step: 'send', settingsTable: TABLE, catalogEntries: ENTRIES, configuration: CONFIGURATION,
    plate: { filament: 'PETG', profile: 'Structural', filamentId: 'dpetg', profileId: 'dpetgstruct', target, nozzle, nozzlePreselected, sliceFor, targetGone },
    printers: { printers, connectors, additions: [], removed, answeredAt: clock.now(), slice: SLICE, before: false },
  });
  // the printer's status follows the plate's target, as printer.js's does
  const follow = () => {
    const s = store.get();
    const id = s.plate.target && s.plate.target.printer;
    const p = (s.printers ? s.printers.printers : []).find((x) => x.id === id) ?? NO_PRINTER;
    const now = s.printerStatus && s.printerStatus.printer;
    if (p !== now) store.set({ printerStatus: { offered: true, printer: p, answeredAt: clock.now(), slice: SLICE } });
  };
  follow();
  store.subscribe(follow);
  const list = createPrintersList({ api, clock, store });
  const slicing = fakeSlicing();
  const sending = createSending({
    api, clock, store, slicing, printerStatus: { refresh: async () => store.get().printerStatus }, offsetMin: 0, fitCheck, printing,
    changes: () => ({ outer_wall_acceleration: '20000' }), withPartChanges, printerChosen: (line) => lines.push(line), goTo: (step) => went.push(step),
  });
  return { clock, store, api, list, slicing, sending, lines, went };
}

const choice = (p) => p.sending.model().printerChoice;
const labels = (c) => c.rows.map((r) => r.heading ?? r.label);

test('the rows: the supported printers by name, then under For download each printer type; the plate\'s target chosen', () => {
  const p = setUp();
  const c = choice(p);
  assert.deepEqual(labels(c), ['Alex X1C', 'Garage H2S', 'Shop H2S', 'For download', 'Bambu Lab A1']);
  assert.equal(c.chosen, `p:${SHOP}`);
  assert.equal(c.single, false);
  assert.deepEqual(c.nozzleLines.map((l) => l.text), ['Nozzle chosen: 0.4 mm standard', 'On Shop H2S now: 0.4 mm standard']);
  assert.deepEqual(p.sending.model().button, { label: 'Send to Shop H2S', disabled: false, caret: true });
});

test('a send names the chosen printer, and an accepted one makes it the user\'s last printer', async () => {
  const p = setUp();
  await p.sending.send();
  const sent = p.api.calls.find(([m, path]) => m === 'POST' && path === '/api/printer/deliveries');
  assert.deepEqual(sent[2], { slice: SLICE, printer: SHOP });
  await settle();
  assert.deepEqual(p.store.get().lastPrinters, [SHOP]);
});

// A printer of another configuration, HOME, with the parts sliced under GROUP's.
const HOME = '9b1f00aa9b1f00aa9b1f00aa';
const atHome = (printers) => {
  const p = setUp({ printers: [printer(SHOP, 'Shop H2S', { configuration: GROUP }), ...printers.map((x) => ({ ...x, configuration: HOME }))] });
  p.store.set({ configurations: [{ id: HOME, name: 'Only me' }, { id: GROUP, name: 'FRC 1678' }], configurationOf: GROUP });
  return p;
};
const deliveries = (p) => p.api.calls.filter(([m, path]) => m === 'POST' && path === '/api/printer/deliveries');

test('a printer of another configuration takes the parts as they are: no line, no check, and its configuration named on the send', async () => {
  const p = atHome([printer(GARAGE, 'Home H2S')]);
  p.sending.choosePrinter(`p:${GARAGE}`);
  assert.equal(p.store.get().group, HOME);
  assert.deepEqual(choice(p).lines, {});
  assert.deepEqual(p.sending.model().button, { label: 'Send to Home H2S', disabled: false, caret: true });
  await p.sending.send();
  assert.deepEqual(deliveries(p).map((c) => c.slice(2)), [[{ slice: SLICE, printer: GARAGE }, HOME]]);
  assert.equal(p.api.calls.some(([, path]) => path === '/api/profiles/check'), false);
});

test('what has to change first: only Go back until the other configuration is read; then the filament or the profile it lacks, chosen on the Settings step', async () => {
  const p = atHome([printer(X1C, 'Home X1C', { model: 'Bambu Lab X1 Carbon' })]);
  p.sending.choosePrinter(`p:${X1C}`);
  assert.equal(p.sending.model().button.disabled, true);
  assert.equal(choice(p).lines.change.what, null);
  assert.deepEqual(choice(p).lines.change.actions.map((a) => a.label), ['Go back to Shop H2S']);
  p.store.set({ configurationWaiting: { configuration: HOME, ids: null, catalog_filament: null, missing: { filament: 'PETG' } } });
  choice(p);
  await settle();
  const { change } = choice(p).lines;
  assert.equal(change.what, 'Home X1C has no PETG set up. Choose a filament on the Settings step.');
  assert.deepEqual(change.actions.map((a) => a.label), ['Change settings', 'Go back to Shop H2S']);
  // Go back: the printer before with its configuration
  change.actions[1].run();
  assert.deepEqual([p.store.get().group, p.store.get().plate.target.printer], [GROUP, SHOP]);
  // and with both, the check in the printer's own configuration
  p.sending.choosePrinter(`p:${X1C}`);
  p.store.set({ configurationWaiting: { configuration: HOME, ids: { config_filament_id: 'hpetg', config_profile_id: 'hstruct' }, catalog_filament: 'Generic PETG', missing: null } });
  choice(p);
  await settle();
  assert.equal(choice(p).lines.change.what, 'Home X1C is a Bambu Lab X1 Carbon. The parts are sliced again for it.');
  const check = p.api.calls.find(([, path]) => path === '/api/profiles/check');
  assert.deepEqual([check[2].config_filament_id, check[2].config_profile_id, check[3]], ['hpetg', 'hstruct', undefined]);
  assert.equal(p.store.get().group, HOME, 'the request names the configuration in use, the printer\'s');
});

test('a print followed on one printer holds Send there only: another printer takes the same sliced file at once', async () => {
  // printing.js follows the user's last accepted send; the button follows its stage
  let live = null;
  const printing = { live: () => live, sent: () => { live = { label: 'Printing 12%', slice: SLICE }; }, subscribe: () => () => {} };
  const p = setUp({ printing });
  await p.sending.send();
  await settle();
  assert.deepEqual(p.sending.model().button, { label: 'Printing 12%', disabled: true, caret: true });
  p.sending.choosePrinter(`p:${GARAGE}`);
  assert.deepEqual(p.sending.model().button, { label: 'Send to Garage H2S', disabled: false, caret: true });
  await p.sending.send();
  const sent = p.api.calls.filter(([m, path]) => m === 'POST' && path === '/api/printer/deliveries').map((c) => c[2].printer);
  assert.deepEqual(sent, [SHOP, GARAGE]);
});

test('the check for another printer type is asked about each part\'s own settings too, after the plate\'s', async () => {
  const p = setUp({ withPartChanges: () => [{ outer_wall_acceleration: '20000', layer_height: '0.3' }] });
  p.sending.choosePrinter(`p:${X1C}`);
  await settle();
  assert.deepEqual(p.api.calls.filter(([, path]) => path === '/api/profiles/check').map(([, , body]) => body.plate_overrides),
    [{ outer_wall_acceleration: '20000' }, { outer_wall_acceleration: '20000', layer_height: '0.3' }]);
});

test('another printer of the same printer type with the nozzle chosen: the same sliced file, and the page line same_slice', () => {
  const p = setUp();
  p.sending.choosePrinter(`p:${GARAGE}`);
  assert.equal(p.store.get().plate.target.printer, GARAGE);
  assert.equal(p.store.get().plate.targetGone, null);
  const c = choice(p);
  assert.equal(c.lines.change, undefined);
  assert.equal(p.sending.model().button.disabled, false);
  assert.deepEqual(p.lines, [{ where: 'send', from: SHOP, to: GARAGE, nozzle: ST4, fitted: ST4, outcome: 'same_slice', slice: SLICE }]);
  assert.equal(p.api.calls.filter(([, path]) => path === '/api/profiles/check').length, 0);
});

test('a preselected nozzle kept across a change of printer no longer follows a report; Go back makes it preselected again', async () => {
  const p = setUp({ nozzlePreselected: true });
  p.sending.choosePrinter(`p:${X1C}`);
  assert.deepEqual([p.store.get().plate.nozzle, p.store.get().plate.nozzlePreselected], [ST4, false]);
  await settle();
  choice(p).lines.change.actions[1].run();
  assert.deepEqual([p.store.get().plate.target.printer, p.store.get().plate.nozzlePreselected], [SHOP, true]);
});

test('another printer type where every instance fits: sliced again, Slice for and Go back, Send off', async () => {
  const p = setUp();
  p.sending.choosePrinter(`p:${X1C}`);
  assert.equal(p.sending.model().button.disabled, true);
  await settle();
  const check = p.api.calls.find(([, path]) => path === '/api/profiles/check');
  assert.equal(check[2].printer, 'Bambu Lab X1 Carbon 0.4 nozzle');
  const c = choice(p);
  assert.equal(c.holdsCard, true);
  assert.equal(c.lines.change.what, 'Alex X1C is a Bambu Lab X1 Carbon. The parts are sliced again for it.');
  assert.deepEqual(c.lines.change.actions.map((a) => a.label), ['Slice for Alex X1C', 'Go back to Shop H2S']);
  assert.equal(p.lines.at(-1).outcome, 'slice_again');
  c.lines.change.actions[0].run();
  assert.deepEqual(p.went, ['preview']);
  choice(p).lines.change.actions[1].run();
  assert.equal(p.store.get().plate.target.printer, SHOP);
  assert.equal(choice(p).lines.change, undefined);
});

test('another printer type the check refuses: the Settings step\'s sentence, Change settings and Go back', async () => {
  const api = fakeApi({ check: { problems: [{ path: 'x', printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard', setting: 'outer_wall_acceleration', value: '20000', limit: '12000' }] } });
  const p = setUp({ api });
  p.sending.choosePrinter(`p:${X1C}`);
  await settle();
  const c = choice(p);
  assert.equal(c.lines.change.what, 'Structural sets Outer wall acceleration to 20000 mm/s². A Bambu Lab X1 Carbon takes at most 12000 mm/s². Choose another nozzle or profile.');
  assert.deepEqual(c.lines.change.actions.map((a) => a.label), ['Change settings', 'Go back to Shop H2S']);
  c.lines.change.actions[0].run();
  assert.deepEqual(p.went, ['settings']);
  assert.equal(p.lines.at(-1).outcome, 'change_settings');
});

test('another printer type that does not take the build plate sliced for: Change settings, before the changes are checked', async () => {
  const p = setUp();
  const printers = CATALOG.map((r) => ({ ...r, build_plates: r.model === 'Bambu Lab H2S' ? ['textured_plate', 'eng_plate'] : ['textured_plate'] }));
  p.store.set({ settingsTable: { ...TABLE, catalog: { printers } }, plate: { buildPlate: 'eng_plate' } });
  p.sending.choosePrinter(`p:${X1C}`);
  await settle();
  const { change } = choice(p).lines;
  assert.equal(change.what, 'Alex X1C does not take the Engineering build plate. Choose a build plate on the Settings step.');
  assert.deepEqual(change.actions.map((a) => a.label), ['Change settings', 'Go back to Shop H2S']);
  assert.deepEqual(p.api.calls, []);
});

test('another printer type with instances that do not fit as laid out: Lay out for', async () => {
  const p = setUp({ fitCheck: async () => ({ outside: 3, total: 16 }) });
  p.sending.choosePrinter(`p:${X1C}`);
  await settle();
  const c = choice(p);
  assert.equal(c.lines.change.what, '3 of 16 instances do not fit on Alex X1C (256 × 256 mm) as they are laid out.');
  assert.deepEqual(c.lines.change.actions.map((a) => a.label), ['Lay out for Alex X1C', 'Go back to Shop H2S']);
  c.lines.change.actions[0].run();
  assert.deepEqual(p.went, ['layout']);
  assert.equal(p.lines.at(-1).outcome, 'lay_out');
  // the Layout step's line and its Go back, kept in the store's plate until a sliced file is made
  assert.deepEqual(p.store.get().plate.laidOutFor, {
    name: 'Alex X1C', fromName: 'Shop H2S', from: { group: GROUP, target: { printer: SHOP, name: 'Shop H2S', model: 'Bambu Lab H2S' }, nozzle: ST4, nozzlePreselected: false, buildPlate: null, buildPlateFor: null },
  });
  p.store.set({ plate: { sliceFor: { printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' } } });
  p.slicing.set({ kind: 'done', slice: '7a1c0d22', body: {}, details: {} });
  assert.equal(p.store.get().plate.laidOutFor, null);
});

test('a printer type with no such nozzle: the nozzle chosen stays, its line with Change settings and Go back, and nothing is sliced', async () => {
  const A1 = 'p1000000000000004';
  const shop = { printer: SHOP, name: 'Shop H2S', model: 'Bambu Lab H2S' };
  const p = setUp({ printers: [printer(SHOP, 'Shop H2S', { nozzle: HF6, nozzles: [HF6] }), printer(A1, 'Garage A1', { model: 'Bambu Lab A1' })], target: shop, nozzle: HF6,
    sliceFor: { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' } });
  p.sending.choosePrinter(`p:${A1}`);
  await settle();
  // the plate's target and nozzle are not changed until Change settings, so nothing settles the
  // nozzle chosen to the other printer type's own
  assert.deepEqual([p.store.get().plate.target, p.store.get().plate.nozzle], [shop, HF6]);
  const c = choice(p);
  assert.equal(c.chosen, `p:${A1}`);
  assert.equal(c.lines.change.what, 'A Bambu Lab A1 has no High Flow nozzle. Choose a nozzle for Garage A1 on the Settings step.');
  assert.deepEqual(c.lines.change.actions.map((a) => a.label), ['Change settings', 'Go back to Shop H2S']);
  assert.deepEqual(p.sending.model().button, { label: 'Send to Garage A1', disabled: true, caret: true });
  // the summary names the printer chosen (panel/summary.js reads `heldTarget`)
  assert.deepEqual(p.store.get().plate.heldTarget, { printer: A1, name: 'Garage A1', model: 'Bambu Lab A1' });
  assert.equal(p.lines.at(-1).outcome, 'change_settings');
  assert.equal(p.api.calls.filter(([, path]) => path === '/api/profiles/check').length, 0);
  // Go back: the printer before, as it was
  c.lines.change.actions[1].run();
  assert.equal(p.store.get().plate.heldTarget, null);
  assert.equal(choice(p).chosen, `p:${SHOP}`);
  assert.equal(choice(p).lines.change, undefined);
  // Change settings: the other printer becomes the target, and the Settings step opens
  p.sending.choosePrinter(`p:${A1}`);
  await settle();
  assert.deepEqual(choice(p).lines.change.actions.map((a) => a.label), ['Change settings', 'Go back to Shop H2S']);
  choice(p).lines.change.actions[0].run();
  assert.equal(p.store.get().plate.target.printer, A1);
  assert.equal(p.store.get().plate.heldTarget, null);
  assert.deepEqual(p.went, ['settings']);
});

test('a printer type for download: Download only, no caret', async () => {
  const p = setUp();
  p.sending.choosePrinter(`d:${GROUP}|Bambu Lab A1 0.4 nozzle|standard`);
  await settle();
  const m = p.sending.model();
  assert.equal(m.printerChoice.download, true);
  assert.equal(m.action, 'download');
  assert.equal(m.button.caret, false);
});

test('the nozzle\'s line: another nozzle fitted holds Send, with Slice for the fitted nozzle instead', () => {
  const p = setUp({ printers: [printer(SHOP, 'Shop H2S', { nozzle: HF6, nozzles: [HF6, ST4] })] });
  const m = p.sending.model();
  assert.equal(m.printerChoice.lines.nozzle.what, 'Shop H2S has a 0.6 mm High Flow nozzle. Fit the 0.4 mm standard nozzle.');
  assert.equal(m.button.disabled, true);
  m.printerChoice.lines.nozzle.actions[0].run();
  assert.deepEqual([p.store.get().plate.nozzle, p.store.get().plate.nozzlePreselected], [HF6, false], 'the user\'s pick');
  assert.deepEqual(p.went, ['preview']);
  assert.equal(p.lines.at(-1).outcome, 'slice_instead');
});

test('the nozzle\'s line: Send turns on at the first status that reports the nozzle chosen', () => {
  const p = setUp({ printers: [printer(SHOP, 'Shop H2S', { nozzle: HF6 })] });
  assert.equal(p.sending.model().button.disabled, true);
  const list = p.store.get().printers;
  p.store.set({ printers: { ...list, printers: [printer(SHOP, 'Shop H2S', { nozzle: ST4 })] } });
  assert.equal(p.sending.model().printerChoice.lines.nozzle, undefined);
  assert.equal(p.sending.model().button.disabled, false);
});

test('the free-printer line, with Choose, while the chosen printer prints', () => {
  const p = setUp({ printers: [printer(SHOP, 'Shop H2S', { state: 'printing', current: BUSY }), printer(GARAGE, 'Garage H2S')] });
  const m = p.sending.model();
  assert.equal(m.printerChoice.lines.free.what, 'Garage H2S is free and can print these parts as they are laid out.');
  assert.deepEqual([m.view.line, m.view.lineTodo], ['Shop H2S can take a new print once this one ends.', 'PenguinSlicer does not queue prints.']);
  m.printerChoice.lines.free.actions[0].run();
  assert.equal(p.store.get().plate.target.printer, GARAGE);
});

test('the signed-commands warning, Send on, with How to check', () => {
  const warning = printersExample('printers.json').printers.find((x) => x.name === 'Shop P1S').printer_warnings[0];
  const p = setUp({ printers: [printer(SHOP, 'Shop H2S', { printer_warnings: [warning] })] });
  const m = p.sending.model();
  assert.equal(m.printerChoice.lines.warning.what, warning.message);
  assert.equal(m.printerChoice.lines.warning.link.text, 'How to check');
  assert.equal(m.button.disabled, false);
});

test('the plate-clear line names the printer connector when the list has several', () => {
  const one = setUp();
  assert.equal(one.sending.model().view.clearLine.strong, 'Check that the plate of Shop H2S is clear');
  const two = setUp({ connectors: [{ id: 'd3f8a61c09b27e450', name: 'Shop' }, { id: 'd81c4e0a7b2f9d365', name: 'Alex\'s house' }] });
  assert.equal(two.sending.model().view.clearLine.strong, 'Check that the plate of Shop H2S (printer connector Shop) is clear');
});

test('no supported printer: the built heading with the two lines and no link, and Download', () => {
  const p2s = printer('p1000000000000009', 'Garage P2S', { model: 'Bambu Lab P2S', model_standing: 'slicing_only' });
  const p = setUp({ printers: [p2s], target: { printer_type: { printer: 'Bambu Lab A1 0.4 nozzle', nozzle_flow: 'standard' } } });
  const m = p.sending.model();
  assert.deepEqual(m.printerChoice.noPrinter, ['PenguinSlicer cannot send to your printers yet.', 'Each printer\'s line in the configuration says why.']);
  assert.deepEqual([m.view.message.what, m.view.message.todo, m.view.message.more, m.view.message.link], [
    'Sliced file cannot be sent directly to printer.', 'PenguinSlicer cannot send to your printers yet.', ['Each printer\'s line in the configuration says why.'], null,
  ]);
  assert.equal(m.action, 'download');
});

test('a target that went: who removed it and what is chosen in its place', () => {
  const p = setUp({ targetGone: { name: 'Bench H2S', by: 'Sam Rivera' } });
  assert.equal(choice(p).lines.change.what, 'Sam Rivera removed Bench H2S. Shop H2S is chosen in its place.');
  p.sending.choosePrinter(`p:${GARAGE}`);
  assert.equal(choice(p).lines.change, undefined);
});

test('a send refused delivery.printer_was_removed drops the printer from the list at once', async () => {
  const report = printersExample('printer-was-removed.json');
  const api = fakeApi({ send: () => ({ ok: false, status: 404, report: { ...report, where: { printer: SHOP } } }) });
  const p = setUp({ api });
  await p.sending.send();
  assert.ok(!p.store.get().printers.printers.some((x) => x.id === SHOP));
});

test('against a front server of before there is no printer choice, and the send names no printer', async () => {
  const p = setUp();
  p.store.set({ printers: { ...p.store.get().printers, before: true } });
  assert.equal(choice(p), null);
  await p.sending.send();
  const sent = p.api.calls.find(([, path]) => path === '/api/printer/deliveries');
  assert.deepEqual(sent[2], { slice: SLICE });
});
