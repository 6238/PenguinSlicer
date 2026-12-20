// The History section (src/config/history/; the editing design's "The history", its details' "The
// history"): each line of the contract's one shape as its sentence, the entries newest first with
// "who · when", Download on every entry with the file's name and "Saved <name> to this computer.",
// Put back on every save's entry but the newest and never on PenguinSlicer's or a printer's, the
// question asked in place with "PenguinSlicer's own changes since then stay." when the built-in
// default moved, Put back sent as a new save with `put_back`, the question again under another
// user's newer save, and each refusal in its words. The screens run in the fake host on the fake
// front server, its configuration kept (tests/fakes/configuration-kept.js), at Pacific time in
// December (480 minutes behind UTC). Put back from a file is history-file.test.js's.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { configurationFileName, entryWhen, historyView } from '../src/config/history/history-model.js';
import { HISTORY_PUT_BACK_QUESTION } from '../src/sentences/history-sentences.js';
import { createHistorySection } from '../src/config/history/history-section.js';
import { createConfigSaving } from '../src/config/saving.js';
import { checkSection } from '../src/config/sections.js';
import { LINE_SENTENCE } from '../src/sentences/config-sentences.js';
import { SERVICE_WORDS } from '../src/service-words.js';
import { createStore } from '../src/state.js';
import { FakeClock, settle } from './fakes/clock.js';
import { FakeConfigHost } from './fakes/config-host.js';
import { installDocument } from './fakes/dom.js';
import { FakeFrontServer, VERSION, errorReport, example, steps } from './fakes/front_server.js';

const PT = 480;
const ME = example('wizard-front/me.json');
const GROUP = ME.groups[0].id;
const START = { format: 2, filaments: { changed: [{ id: 'dpetg', name: 'Black PETG' }] } };
const GREY = { format: 2, filaments: { changed: [{ id: 'dpetg', name: 'Grey PETG' }] } };
// the kept configuration's first save (configuration-kept.js) and another user's after it
const FIRST = 'k0start0000000000000';
const SECOND = 'other000000000000002';

// ---- the lines as sentences

test('each line of the contract\'s shape reads as its sentence', () => {
  const cases = [
    [{ what: 'put_back', how: 'changed', name: '6238 (Popcorn Penguins)', value: '2026-12-16T00:32:04Z' }, 'Put back this Onshape group\'s changes as they were on Tue Dec 15, 4:32 pm.'],
    [{ what: 'put_back', how: 'changed', name: '6238 (Popcorn Penguins)' }, 'Put back this Onshape group\'s changes as they were after an earlier save.'],
    [{ what: 'put_back_file', how: 'changed', name: '6238 (Popcorn Penguins)', file_name: 'penguinslicer-6238-2026-12-15.json' }, 'Put back this Onshape group\'s changes from the file penguinslicer-6238-2026-12-15.json.'],
    [{ what: 'replaced_from_file', how: 'changed', name: '6238 (Popcorn Penguins)', value: 'Northside Makers', file_name: 'penguinslicer-northside-2026-12-10.json' }, 'Replaced this Onshape group\'s filaments and profiles with those of Northside Makers, from the file penguinslicer-northside-2026-12-10.json.'],
    [{ what: 'printer', how: 'added', name: 'Alex\'s A1', connector_name: 'Alex\'s house' }, 'Added the printer Alex\'s A1 to the printer connector Alex\'s house.'],
    [{ what: 'printer', how: 'added', name: 'Shop H2S' }, 'Added the printer Shop H2S.'],
    [{ what: 'printer', how: 'renamed', name: 'Garage H2S', old_name: 'Shop H2S' }, 'Renamed the printer Shop H2S to Garage H2S.'],
    [{ what: 'printer', how: 'removed', name: 'Shop H2S', connector_name: 'Shop' }, 'Removed the printer Shop H2S from the printer connector Shop.'],
    [{ what: 'printer', how: 'removed', name: 'Shop H2S' }, 'Removed the printer Shop H2S.'],
    [{ what: 'printer_connector', how: 'added', name: 'Alex\'s house' }, 'Paired the printer connector Alex\'s house.'],
    [{ what: 'printer_connector', how: 'renamed', name: 'Workshop', old_name: 'Shop' }, 'Renamed the printer connector Shop to Workshop.'],
    [{ what: 'printer_connector', how: 'removed', name: 'Shop' }, 'Removed the printer connector Shop.'],
    [{ what: 'nozzle', how: 'added', name: 'Shop H2S', nozzle: { diameter_mm: 0.4, flow: 'standard' } }, 'Added a 0.4 mm standard nozzle to Shop H2S.'],
    [{ what: 'nozzle', how: 'removed', name: 'Shop H2S', nozzle: { diameter_mm: 0.6, flow: 'high_flow' } }, 'Removed the 0.6 mm High Flow nozzle from Shop H2S.'],
    [{ what: 'nozzle', how: 'added', name: 'Shop H2S', nozzle: { diameter_mm: 0.4, flow: null } }, 'Added a 0.4 mm nozzle to Shop H2S.'],
    [{ what: 'more', count: 3 }, 'And 3 more changes.'],
    [{ what: 'more', count: 1 }, 'And 1 more change.'],
    [{ what: 'a_line_of_later', how: 'changed', name: 'Uploaded files' }, 'Changed Uploaded files.'],
  ];
  for (const [line, sentence] of cases) assert.equal(LINE_SENTENCE(line, PT), sentence, JSON.stringify(line));
});

// ---- the entries as the page shows them

const NOW = Date.parse('2026-12-16T23:00:00Z');
const head = (entry, at, by, kind, more = {}) => ({ entry, at, by: { name: by }, kind, put_back: null, has_document: kind === 'save', lines: [{ what: 'section', how: 'changed', name: 'PETG' }], ...more });

test('who and when on each entry: the time alone today, the day before it on another day, a date alone for PenguinSlicer', () => {
  const view = historyView({ entries: [
    head('a'.repeat(20), '2026-12-16T22:05:00Z', 'Alex Chen', 'printers'),
    head('b'.repeat(20), '2026-12-16T01:10:00Z', 'Alex Chen', 'save'),
    head('default2026121400001', '2026-12-14', 'PenguinSlicer', 'default'),
  ] }, { groupId: GROUP, nowMs: NOW, offsetMin: PT });
  assert.deepEqual(view.entries.map((e) => e.head), ['Alex Chen · 2:05 pm', 'Alex Chen · Tue Dec 15, 5:10 pm', 'PenguinSlicer · Mon Dec 14']);
  assert.deepEqual(view.entries[0].lines, ['Changed PETG.']);
});

test('Put back on every save\'s entry but the newest, never on PenguinSlicer\'s, a printer\'s or one without its document; Download on every entry', () => {
  const view = historyView({ entries: [
    head('p'.repeat(20), '2026-12-16T22:05:00Z', 'Alex Chen', 'printers'),
    head('n'.repeat(20), '2026-12-16T21:58:00Z', 'Alex Chen', 'save'),
    head('o'.repeat(20), '2026-12-16T19:20:00Z', 'Sam Rivera', 'save'),
    head('g'.repeat(20), '2026-12-15T23:00:00Z', 'Sam Rivera', 'save', { has_document: false }),
    head('default2026121400001', '2026-12-14', 'PenguinSlicer', 'default'),
  ] }, { groupId: GROUP, nowMs: NOW, offsetMin: PT });
  assert.deepEqual(view.entries.map((e) => e.putBack), [false, false, true, false, false]);
  assert.ok(view.entries.every((e) => e.download && e.download.name.startsWith('penguinslicer-')));
  assert.equal(view.empty, false);
  assert.equal(historyView({ entries: [] }, { groupId: GROUP, nowMs: NOW, offsetMin: PT }).empty, true);
});

test('an entry whose time cannot be read keeps its place with its line and no time; the others are shown as ever', () => {
  // the front server serves such a head, sorted oldest (configuration_history.moment)
  const view = historyView({ entries: [
    head('b'.repeat(20), '2026-12-16T01:10:00Z', 'Alex Chen', 'save'),
    head('x'.repeat(20), null, 'Sam Rivera', 'save'),
    head('y'.repeat(20), 'not a time', 'Sam Rivera', 'save'),
  ] }, { groupId: GROUP, nowMs: NOW, offsetMin: PT });
  assert.deepEqual(view.entries.map((e) => e.head), ['Alex Chen · Tue Dec 15, 5:10 pm', 'Sam Rivera', 'Sam Rivera']);
  assert.deepEqual(view.entries[1].lines, ['Changed PETG.']);
  // the front server names its file by the epoch's day in Pacific time (configuration_history.file_date)
  assert.equal(view.entries[1].download.name, `penguinslicer-${GROUP}-1969-12-31.json`);
  assert.equal(LINE_SENTENCE({ what: 'put_back', how: 'changed', name: '6238 (Popcorn Penguins)', value: 'soon' }, PT),
    'Put back this Onshape group\'s changes as they were after an earlier save.');
  assert.equal(HISTORY_PUT_BACK_QUESTION('Sam Rivera', entryWhen(null, NOW, PT)),
    'Put back this Onshape group\'s changes as they were after Sam Rivera\'s save? Put back undoes later changes. The History keeps them.');
});

test('the file\'s name is the front server\'s: the Onshape group\'s id and the entry\'s day in Pacific time', () => {
  // 03:30 UTC on the 16th is the evening of the 15th in Pacific time
  assert.equal(configurationFileName('6238', '2026-12-16T03:30:00Z'), 'penguinslicer-6238-2026-12-15.json');
  assert.equal(configurationFileName('6238', '2026-12-14'), 'penguinslicer-6238-2026-12-14.json');
  assert.equal(configurationFileName('a b/c', '2026-07-01T12:00:00Z'), 'penguinslicer-a-b-c-2026-07-01.json');
});

// ---- the section in the fake host, on the fake front server

class Host extends FakeConfigHost {
  constructor(context) {
    super({ context });
    this.element = globalThis.document.createElement('section');
  }
}

function texts(node, out = []) {
  if (node.textContent) out.push(node.textContent);
  for (const child of node.children ?? []) texts(child, out);
  return out;
}
function find(node, test, out = []) {
  if (test(node)) out.push(node);
  for (const child of node.children ?? []) find(child, test, out);
  return out;
}
const control = (node, text) => find(node, (n) => n.tagName === 'BUTTON' && n.textContent === text)[0];
const press = (node) => { for (const listener of node.listeners.get('click') ?? []) listener({ stopPropagation() {} }); };
const entryNode = (host, id) => find(host.element, (n) => n.dataset && n.dataset.entry === id)[0];
// the question's own Put back, under the first save's entry (its head keeps a Put back of its own)
const pressYes = (host) => press(find(entryNode(host, FIRST), (n) => n.dataset && n.dataset.act === 'yes')[0]);

async function setUp({ kept = START } = {}) {
  installDocument();
  const clock = new FakeClock(NOW);
  const server = new FakeFrontServer();
  server.keepConfiguration(kept);
  const store = createStore();
  store.set({ group: GROUP });
  const api = createApi({ transport: server.transport, clock, version: VERSION, currentGroup: () => store.get().group, random: () => 0.5 });
  const saving = createConfigSaving({ api, clock });
  let read = (await saving.read(GROUP)).read;
  const saved = [];
  const reloads = [];
  const lines = [];
  const ids = ['h6t3p9a2w8r5k1y4m7qd', 'j2k4m6n8p1q3r5s7t9vw'];
  const deps = {
    api, store, clock, doc: globalThis.document, offsetMin: PT,
    saveFile: (href, name) => saved.push({ href, name }),
    pageLine: (what, fields) => { lines.push({ what, ...fields }); return true; },
    reloadConfiguration: (options) => reloads.push(options),
    newSaveId: () => ids.shift(),
  };
  const section = createHistorySection(deps);
  const host = new Host({ api, store, clock, configuration: { current: () => read, save: () => { throw new Error('History saves through its own request'); } } });
  const draw = async () => { host.draw(section, 'entries'); await settle(); };
  return { clock, server, store, api, section, host, saved, reloads, lines, draw, reread: async () => { read = (await saving.read(GROUP)).read; } };
}
const bodyOf = (request) => JSON.parse(String(request.body));

test('the section has the interface\'s shape: History, set apart, opening on its entries', async () => {
  const { section } = await setUp();
  assert.doesNotThrow(() => checkSection(section));
  assert.equal(section.id, 'history');
  assert.equal(section.label, 'History');
  assert.equal(section.apart, true);
  assert.equal(section.first, 'entries');
});

test('the entries newest first under Put back from a file, each with its line', async () => {
  const p = await setUp();
  p.server.saveFirst({ differences: GREY, by: 'Jordan Lee' });
  await p.draw();
  const all = texts(p.host.element);
  assert.ok(control(p.host.element, 'Put back from a file'));
  assert.deepEqual(all.filter((t) => t.includes(' · ')), ['Jordan Lee · 2:42 pm', 'Sam Rivera · 2:41 pm']);
  assert.ok(all.includes('Changed Filaments.'));
  assert.equal(p.server.made('GET', '/api/configuration/history')[0].headers['x-penguinslicer-group'], GROUP);
  // Put back on the older save only
  assert.equal(control(entryNode(p.host, SECOND), 'Put back'), undefined);
  assert.ok(control(entryNode(p.host, FIRST), 'Put back'));
});

test('with no entry the section reads "No changes yet."', async () => {
  const p = await setUp({ kept: null });
  await p.draw();
  assert.ok(texts(p.host.element).includes('No changes yet.'));
});

test('a history that cannot be read says why in the report\'s words', async () => {
  const p = await setUp();
  p.server.refuseConfiguration('GET', '/api/configuration/history', 'front.bad_request');
  await p.draw();
  const all = texts(p.host.element);
  assert.ok(all.includes(errorReport('front.bad_request').message), all.join('|'));
  assert.ok(control(p.host.element, 'Put back from a file'));
  assert.ok(!all.includes('No changes yet.'));
});

test('Download saves the entry\'s file through a plain link naming the Onshape group, and says so under the entry', async () => {
  const p = await setUp();
  await p.draw();
  press(control(entryNode(p.host, FIRST), 'Download'));
  assert.deepEqual(p.saved, [{ href: `/api/configuration/history/${FIRST}/file?group=${GROUP}`, name: `penguinslicer-${GROUP}-2026-12-16.json` }]);
  assert.ok(texts(entryNode(p.host, FIRST)).includes(`Saved penguinslicer-${GROUP}-2026-12-16.json to this computer.`));
  // a link: the page itself requests nothing for it
  assert.equal(p.server.made('GET', /\/file/).length, 0);
  // the page's line of the press, with the entry's id and nothing of the file
  assert.deepEqual(p.lines, [{ what: 'config_history_downloaded', entry: FIRST }]);
  press(control(entryNode(p.host, FIRST), 'Download'));
  assert.equal(p.lines.length, 2, 'once for each press');
});

test('Put back asks in place under the entry, then sends a new save with put_back and the entry\'s differences', async () => {
  const p = await setUp();
  p.server.saveFirst({ differences: GREY, by: 'Jordan Lee' });
  await p.reread();
  await p.draw();
  press(control(entryNode(p.host, FIRST), 'Put back'));
  await settle();
  const under = texts(entryNode(p.host, FIRST));
  assert.ok(under.includes('Put back this Onshape group\'s changes as they were after Sam Rivera\'s save of 2:41 pm? Put back undoes later changes. The History keeps them.'), under.join('|'));
  assert.equal(p.server.made('PUT', '/api/configuration').length, 0);
  pressYes(p.host);
  await settle();
  const [put] = p.server.made('PUT', '/api/configuration');
  const body = bodyOf(put);
  assert.equal(body.put_back, FIRST);
  assert.equal(body.based_on, 'r2');
  assert.equal(body.save, 'h6t3p9a2w8r5k1y4m7qd');
  assert.deepEqual(body.differences.filaments, START.filaments);
  assert.equal('from_file' in body, false);
  assert.equal(put.headers['x-penguinslicer-group'], GROUP);
  // the green message in the history's words, the page told at once, the history read again
  assert.deepEqual(p.host.told, [{ kind: 'ok', text: 'Put back this Onshape group\'s changes as they were on Wed Dec 16, 2:41 pm.' }]);
  assert.deepEqual(p.reloads, [{ ownSave: true }]);
  assert.equal(p.server.made('GET', '/api/configuration/history').length, 2);
  assert.ok(texts(p.host.element).includes('Alex Chen · 2:43 pm'));
});

test('the question adds that PenguinSlicer\'s own changes stay when the built-in default moved since that save', async () => {
  const p = await setUp();
  p.server.saveFirst({ differences: GREY, by: 'Jordan Lee' });
  p.server.script('GET', `/api/configuration/history/${FIRST}/file`, steps.answer(200, { ...example('configuration-file.json'), entry: FIRST, default_version: '2026-12-01.3' }));
  await p.draw();
  press(control(entryNode(p.host, FIRST), 'Put back'));
  await settle();
  assert.ok(texts(entryNode(p.host, FIRST)).includes('Put back this Onshape group\'s changes as they were after Sam Rivera\'s save of 2:41 pm? Put back undoes later changes. The History keeps them. PenguinSlicer\'s own changes since then stay.'));
});

test('Cancel takes the question away and sends nothing', async () => {
  const p = await setUp();
  p.server.saveFirst({ differences: GREY, by: 'Jordan Lee' });
  await p.draw();
  press(control(entryNode(p.host, FIRST), 'Put back'));
  await settle();
  press(control(entryNode(p.host, FIRST), 'Cancel'));
  assert.ok(!texts(entryNode(p.host, FIRST)).some((t) => t.startsWith('Put back this')));
  assert.equal(p.server.made('PUT', '/api/configuration').length, 0);
});

test('another user\'s save before Put back shows the question again under it, and the next press saves on the newer revision', async () => {
  const p = await setUp();
  p.server.saveFirst({ differences: GREY, by: 'Jordan Lee' });
  await p.reread();
  await p.draw();
  press(control(entryNode(p.host, FIRST), 'Put back'));
  await settle();
  p.server.saveFirst({ differences: START, by: 'Sam Rivera', at: '2026-12-16T22:50:00Z' });
  pressYes(p.host);
  await settle();
  const under = texts(entryNode(p.host, FIRST));
  assert.ok(under.includes('Sam Rivera saved a change at 2:50 pm, after you opened the History.'), under.join('|'));
  assert.ok(under.some((t) => t.startsWith('Put back this Onshape group\'s changes as they were after Sam Rivera\'s save of 2:41 pm?')));
  assert.deepEqual(p.host.told, []);
  pressYes(p.host);
  await settle();
  const puts = p.server.made('PUT', '/api/configuration').map(bodyOf);
  assert.deepEqual(puts.map((b) => b.based_on), ['r2', 'r3']);
  assert.notEqual(puts[0].save, puts[1].save);
  assert.equal(p.host.told.length, 1);
});

test('a press of Put back sends one save id with every try of it', async () => {
  const p = await setUp();
  p.server.saveFirst({ differences: GREY, by: 'Jordan Lee' });
  await p.reread();
  await p.draw();
  press(control(entryNode(p.host, FIRST), 'Put back'));
  await settle();
  p.server.script('PUT', '/api/configuration', steps.drop());
  pressYes(p.host);
  await p.clock.advance(2_000);
  await settle();
  const puts = p.server.made('PUT', '/api/configuration').map(bodyOf);
  assert.equal(puts.length, 2);
  assert.equal(puts[0].save, puts[1].save);
  assert.equal(p.host.told.length, 1);
});

test('an entry whose document is no longer kept says so under the entry, in the front server\'s words', async () => {
  const p = await setUp();
  p.server.saveFirst({ differences: GREY, by: 'Jordan Lee' });
  await p.draw();
  p.server.script('GET', `/api/configuration/history/${FIRST}`, steps.answer(404, example('wizard-front/configuration-save-unknown.json')));
  press(control(entryNode(p.host, FIRST), 'Put back'));
  await settle();
  const under = texts(entryNode(p.host, FIRST));
  assert.ok(under.includes('That earlier configuration is no longer kept.'));
  assert.ok(under.includes('Choose a newer save from the History.'));
  assert.equal(p.server.made('PUT', '/api/configuration').length, 0);
});

test('a Put back refused by a rule is a failure of the service, the front server\'s detail under Details', async () => {
  const p = await setUp();
  p.server.saveFirst({ differences: GREY, by: 'Jordan Lee' });
  await p.draw();
  press(control(entryNode(p.host, FIRST), 'Put back'));
  await settle();
  p.server.refuseConfiguration('PUT', '/api/configuration', 'configuration-invalid.json');
  pressYes(p.host);
  await settle();
  const under = texts(entryNode(p.host, FIRST));
  assert.ok(under.includes(SERVICE_WORDS.message));
  assert.ok(under.includes(example('wizard-front/configuration-invalid.json').detail));
  assert.deepEqual(p.host.told, []);
});

test('answers that arrive after the History was left change nothing', async () => {
  const p = await setUp();
  p.server.saveFirst({ differences: GREY, by: 'Jordan Lee' });
  await p.draw();
  press(control(entryNode(p.host, FIRST), 'Put back'));
  await settle();
  p.server.script('PUT', '/api/configuration', steps.hold());
  pressYes(p.host);
  await settle();
  const before = texts(p.host.element).join('|');
  p.host.screen.close();
  p.server.made('PUT', '/api/configuration')[0].held.release(steps.answer(200, example('wizard-front/configuration-saved.json')));
  await settle();
  assert.equal(texts(p.host.element).join('|'), before);
  assert.deepEqual(p.host.told, []);
  assert.deepEqual(p.reloads, []);
});
