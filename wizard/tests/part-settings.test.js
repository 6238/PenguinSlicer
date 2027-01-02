// One part's own settings in the page's modules (the design of prints through Claude, its
// details, "Part settings"):
// kept with the part in the stored plate, over the plate's; cleared with the plate's changes; written
// into the plate configuration as the part's `overrides`; counted by the Layout step for the spacing
// and the height; and asked about in the check of a printer's limits. No screen sets them: the plate
// engine does. The pages run on the fakes of the browser's storage and the real worker's code.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { createGeometryClient } from '../src/geometry-client.js';
import { createLayout } from '../src/layout.js';
import { createParts } from '../src/parts.js';
import { fingerprint, plateConfiguration } from '../src/plate-configuration.js';
import { createSettings } from '../src/settings.js';
import { createSettingsWatch } from '../src/settings-watch.js';
import { createStore } from '../src/state.js';
import { createStorage } from '../src/storage.js';
import { FakeClock, settle } from './fakes/clock.js';
import { FakeFrontServer, example } from './fakes/front_server.js';
import { stlFile } from './fakes/stl.js';
import { FakeLocks, FakeRecords, FakeTab } from './fakes/storage.js';
import { InThreadWorker } from './fakes/worker.js';
import { box } from './geometry/shapes.js';

const ME = example('wizard-front/me.json');
// The example table, every setting one part's but the first layer's line width.
const TABLE = example('settings-table.json');
for (const s of TABLE.settings) s.for_one_part = s.name !== 'initial_layer_line_width';
const WHOLE = TABLE.settings.find((s) => s.name === 'initial_layer_line_width');
// The built-in default with supports left at its processes' own value, off.
const CONFIGURATION = { ...example('configuration-default.json'), upload_units: 'mm' };
for (const f of CONFIGURATION.filaments) for (const p of f.profiles) delete p.overrides?.enable_support;

function browser() {
  let n = 0;
  return { records: new FakeRecords(), locks: new FakeLocks(), clock: new FakeClock(), server: new FakeFrontServer(), tab: new FakeTab(), newId: () => `plate-${(n += 1)}` };
}

async function openPage(b = browser(), { table = TABLE } = {}) {
  const store = createStore();
  const report = () => Promise.resolve(true);
  const api = createApi({ transport: b.server.transport, clock: b.clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const storage = createStorage({ openRecords: () => b.records.open(), locks: b.locks.forTab('A'), tab: b.tab, clock: b.clock, newId: b.newId, report });
  const geometry = createGeometryClient(new InThreadWorker().port, { report });
  const parts = createParts({ api, storage, geometry, store, panel: { notify() {}, dropNotice() {} }, report });
  const layout = createLayout({ geometry, storage, store, parts, panel: { notify(n) { throw new Error(n.what); } } });
  const settings = createSettings({ store, storage });
  settings.subscribe(() => layout.settingsChanged());
  const { plate, group } = await storage.begin({ user: ME.user.id, configurations: ME.groups });
  const filament = plate.settings.filament ?? 'PETG', profile = plate.settings.profile ?? 'Structural';
  store.set({
    user: ME.user, groups: ME.groups, group, plateId: plate.plate_id, step: plate.step, configuration: CONFIGURATION, settingsTable: table,
    printer: TABLE.catalog.printers[0], plate: { filament, filamentFull: filament, profile },
  });
  await storage.update({ settings: { ...storage.plate().settings, filament, profile } });
  await settings.resume();
  await parts.resume();
  layout.resume();
  const page = { b, store, api, storage, parts, layout, settings };
  page.idle = async () => { for (let k = 0; k < 5; k += 1) { await settle(); await parts.idle(); await layout.idle(); } };
  page.keys = () => storage.plate().parts.map((p) => `${p.sha256}.${p.units}`);
  page.built = () => { const made = plateConfiguration({ plate: storage.plate(), configuration: CONFIGURATION, plateId: 'p', submissionId: 's', now: 0 }); assert.equal(made.problem, null); return made.configuration; };
  page.own = (key) => Object.fromEntries(settings.partChanges(key).map((c) => [c.name, c.value]));
  page.whats = () => layout.model().problems.map((m) => m.what);
  return page;
}

// A page with two parts on the Layout step: Gear, 20 mm a side, and Bracket, 30 mm.
async function withTwoParts(options) {
  const page = await openPage(undefined, options);
  const file = (name, size) => { const bytes = stlFile(box(...size), name); return { name: `${name}.stl`, size: bytes.byteLength, arrayBuffer: async () => bytes }; };
  await page.parts.addFiles([file('Gear', [20, 20, 10]), file('Bracket', [30, 30, 10])]);
  page.store.set({ step: 'layout' });
  await page.idle();
  [page.gear, page.bracket] = page.keys();
  return page;
}

// Puts the two instances `gap` mm apart along x.
async function apart(page, gap) {
  const [a, b] = page.storage.plate().instances;
  await page.storage.update({ instances: [{ ...a, x: 100, y: 160 }, { ...b, x: 100 + 25 + gap, y: 160 }] });
  page.layout.resume();
  await page.idle();
}

test('a part\'s own value takes the place of the plate\'s for it, goes into its overrides, and is kept when equal to the plate\'s', async () => {
  const page = await withTwoParts();
  const { settings, gear, bracket } = page;
  const before = page.built();
  assert.deepEqual(settings.setPartQuick(gear, 'infill', '50%'), { ok: true });
  assert.deepEqual(settings.setPartChange(gear, 'layer_height', '0.20'), { ok: true, value: '0.2' });
  assert.equal(settings.partValue(gear, 'sparse_infill_density'), '50%');
  assert.equal(settings.partValue(bracket, 'sparse_infill_density'), settings.value('sparse_infill_density'));
  assert.deepEqual(settings.changes(), [], 'the plate\'s own changes are untouched');
  const after = page.built();
  assert.deepEqual(after.parts.p1, { ...before.parts.p1, overrides: { sparse_infill_density: '50%', layer_height: '0.2' } });
  assert.deepEqual(after.parts.p2, before.parts.p2);
  assert.notEqual(fingerprint(after), fingerprint(before));
  settings.setQuick('infill', '50%');
  settings.setQuick('infill', '20%');
  assert.equal(settings.partValue(gear, 'sparse_infill_density'), '50%');
  settings.resetPart(gear, ['sparse_infill_density']);
  assert.deepEqual(settings.partChanges(gear), [{ name: 'layer_height', value: '0.2' }]);
  settings.setQuick('infill', settings.profileValue('sparse_infill_density'));
  settings.resetPart(gear);
  assert.equal(JSON.stringify(page.built()), JSON.stringify(before), 'with none left the plate configuration is the same to the byte');
});

test('only a setting the table gives to one part is taken, with a value of its entry\'s', async () => {
  const page = await withTwoParts();
  const { settings, gear } = page;
  const refused = settings.setPartChange(gear, WHOLE.name, '0.5');
  assert.equal(refused.report.message, `${WHOLE.label} cannot be set for one part: it applies to everything printed together.`);
  assert.equal(refused.report.remedy, 'Set it for all the parts.');
  assert.equal(settings.setPartChange(gear, 'wall_loops', 'many').report.code, 'wizard.setting_refused');
  assert.equal(settings.setPartChange(gear, 'no_such_setting', '1').ok, false);
  assert.deepEqual(settings.setPartQuick(gear, 'walls', 'many'), { ok: false });
  assert.deepEqual(settings.setPartQuick('gone.mm', 'walls', '4'), { ok: false });
  assert.deepEqual(settings.partChanges(gear), []);
  const old = await withTwoParts({ table: example('settings-table.json') });
  assert.deepEqual(old.settings.setPartQuick(old.gear, 'walls', '4'), { ok: false }, 'a table that does not say gives a part none');
});

test('a raft for one part brings the values a raft needs, follows the plate\'s, and takes them back', async () => {
  const page = await withTwoParts();
  const { settings, gear } = page;
  const gap = settings.value('support_top_z_distance');
  assert.notEqual(settings.value('raft_contact_distance'), gap);
  settings.setPartQuick(gear, 'adhesion', 'raft');
  assert.deepEqual(page.own(gear), { raft_layers: '3', raft_contact_distance: gap });
  settings.set('support_top_z_distance', '0.3');
  assert.equal(page.own(gear).raft_contact_distance, '0.3');
  settings.setPartQuick(gear, 'adhesion', 'no_brim');
  assert.deepEqual(page.own(gear), { raft_layers: '0', brim_type: 'no_brim' });
  settings.setQuick('adhesion', 'raft');
  assert.equal(settings.partValue(gear, 'raft_layers'), '0', 'a raft for the plate leaves the part without one');
  settings.setPartQuick(gear, 'adhesion', 'raft');
  assert.deepEqual(page.own(gear), { raft_layers: '3' }, 'the plate\'s raft has given the rest');
  settings.setQuick('adhesion', 'auto_brim');
  assert.deepEqual(page.own(gear), { raft_layers: '3', raft_contact_distance: '0.3' });
  settings.setPartChange(gear, 'raft_contact_distance', '0.15');
  settings.set('support_top_z_distance', '0.25');
  assert.equal(page.own(gear).raft_contact_distance, '0.15', 'a value given for the part is no longer the raft\'s');
});

test('a part\'s own settings survive a reload, and go with the plate\'s changes at another profile, another filament and Reset all', async () => {
  const page = await withTwoParts();
  page.settings.setPartQuick(page.gear, 'supports', '1');
  await page.storage.written();
  page.b.locks.closeTab('A');
  const again = await openPage(page.b);
  assert.deepEqual(again.own(page.gear), { enable_support: '1', support_type: 'tree(auto)' });
  for (const change of [(s) => s.chooseProfile('Draft'), (s) => s.chooseFilament('PLA'), (s) => s.resetAll()]) {
    again.settings.setPartQuick(page.gear, 'walls', '6');
    change(again.settings);
    assert.deepEqual(again.settings.partChanges(page.gear), []);
    assert.equal(again.storage.plate().parts.some((p) => 'changes' in p || 'raft_sets' in p), false);
  }
  // the profile moved under the page, as the opening moves it when the chosen one is gone
  again.settings.setPartQuick(page.gear, 'walls', '6');
  again.store.set({ plate: { profile: 'Somewhere else' } });
  assert.deepEqual(again.settings.partChanges(page.gear), []);
});

test('a part\'s supports and raft count for the distance to its instances and for its height, nothing moving by itself', async () => {
  const page = await withTwoParts();
  const { settings, layout, gear, bracket } = page;
  await apart(page, 7);
  assert.deepEqual(page.whats(), []);
  settings.setPartQuick(gear, 'adhesion', 'raft');
  await page.idle();
  assert.deepEqual(page.whats(), ['Gear #1 and Bracket #1 are 7 mm apart; instances need 8 mm between them with a raft.']);
  settings.setPartQuick(bracket, 'supports', '1');
  await page.idle();
  assert.deepEqual(page.whats(), ['Gear #1 and Bracket #1 are 7 mm apart; instances need 12 mm between them with supports on.']);
  layout.arrange();
  await page.idle();
  assert.deepEqual(page.whats(), []);
  settings.resetPart(gear);
  settings.resetPart(bracket);
  // a printer only just tall enough without a raft
  page.store.set({ printer: { ...TABLE.catalog.printers[0], printable_height: 10 } });
  await page.idle();
  assert.deepEqual(page.whats(), []);
  settings.setPartQuick(gear, 'adhesion', 'raft');
  await page.idle();
  assert.equal(page.whats().length, 1);
  // and on another printer type's plate, as the Send step asks
  const tall = { ...TABLE.catalog.printers[0], printable_height: 200 }, low = { ...tall, printable_height: 10 };
  assert.deepEqual([await layout.fitOn(tall), await layout.fitOn(low)], [{ outside: 0, total: 2 }, { outside: 1, total: 2 }]);
  assert.match(page.whats()[0], /^Gear #1 stands 10 mm tall; the printer prints up to [0-9.]+ mm on a raft\.$/);
});

test('the check of a printer\'s limits is asked about the plate\'s changes and each part\'s on top, and any refusal is the line', async () => {
  const page = await withTwoParts();
  const { settings, gear, bracket } = page;
  assert.deepEqual(settings.withPartChanges(), []);
  settings.setQuick('walls', '3');
  settings.setPartChange(gear, 'layer_height', '0.4');
  settings.setPartChange(bracket, 'layer_height', '0.4');
  assert.deepEqual(settings.withPartChanges(), [{ wall_loops: '3', layer_height: '0.4' }], 'two parts alike are asked about once');
  const asked = [];
  const api = { post: async (_path, { json }) => {
    asked.push(json.plate_overrides);
    const problems = json.plate_overrides.layer_height ? [{ setting: 'layer_height', value: '0.4', printer: 'Bambu Lab H2S 0.6 nozzle', limit: '0.3' }] : [];
    return { ok: true, status: 200, body: { problems } };
  } };
  const sliceFor = { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' };
  const configuration = structuredClone(CONFIGURATION);
  configuration.filaments[0].id = 'f'; configuration.filaments[0].profiles[0].id = 'p';
  page.store.set({ step: 'settings', configuration, plate: { filament: configuration.filaments[0].name, profile: configuration.filaments[0].profiles[0].name, filamentId: 'f', profileId: 'p', sliceFor } });
  const changes = () => ({ wall_loops: '3' });
  const watch = createSettingsWatch({ store: page.store, api, changes, withPartChanges: () => [{ wall_loops: '3', layer_height: '0.4' }] });
  await settle();
  assert.deepEqual(asked, [{ wall_loops: '3' }, { wall_loops: '3', layer_height: '0.4' }]);
  assert.match(watch.line(), /Layer height/);
});
