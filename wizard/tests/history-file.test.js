// Put back from a file (src/config/history/history-file.js and the History section; the editing
// design's "The history", its details' "Put back from a file"), with hostile files: the page reads
// the chosen file itself, at most 300 kB, and refuses a file that is not JSON, of another `kind`, of
// a `format` it does not read or with a heading of another form, with the sentence and nothing sent;
// a file it could not read is a plain sentence of its own; otherwise the preview's answer and the
// file's own record of where it came from make one of the two questions, Put back or Replace, and
// either sends a new save with `from_file`; both refusals of the front server read in their words.
// Each press writes the page's line config_file_chosen once, when it ends. The screens run in the
// fake host on the fake front server, its configuration kept, at Pacific time in December.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { MAX_FILE_BYTES, fromFileOf, readChosenFile } from '../src/config/history/history-file.js';
import { createHistorySection } from '../src/config/history/history-section.js';
import { createConfigSaving } from '../src/config/saving.js';
import { createStore } from '../src/state.js';
import { FakeClock, settle } from './fakes/clock.js';
import { FakeConfigHost } from './fakes/config-host.js';
import { installDocument } from './fakes/dom.js';
import { FakeFrontServer, VERSION, errorReport, example, steps } from './fakes/front_server.js';

const PT = 480;
const ME = example('wizard-front/me.json');
const GROUP = ME.groups[0].id;
const NOW = Date.parse('2026-12-16T23:00:00Z');
const NAME = 'penguinslicer-6238-2026-12-15.json';
const OWN = { ...example('configuration-file.json'), group: GROUP };
const OTHER = { ...example('configuration-file.json'), group: 'northside0000', group_name: 'Northside Makers', by: { name: 'Jo Park' }, at: '2026-12-10T17:05:00Z' };

// A file as the browser's file input gives it: its name, its size and its text.
const fileOf = (name, text, { size, fails = false } = {}) => {
  const read = { count: 0 };
  return {
    name, size: size ?? Buffer.byteLength(text), read,
    text: async () => { read.count += 1; if (fails) throw new Error('NotReadableError'); return text; },
  };
};
const jsonFile = (body, name = NAME) => fileOf(name, JSON.stringify(body));

// ---- reading the chosen file

test('a PenguinSlicer configuration of a form the page reads', async () => {
  const got = await readChosenFile(jsonFile(OWN));
  assert.equal(got.fileRead, 'configuration');
  assert.equal(got.fileBytes, Buffer.byteLength(JSON.stringify(OWN)));
  assert.deepEqual(got.file, OWN);
});

test('a hostile file is refused by its reading, each by its kind', async () => {
  const cases = [
    [fileOf('notes.txt', 'Robot parts, second shelf'), 'not_json'],
    [jsonFile({ ...OWN, kind: 'orca_profile' }), 'not_configuration'],
    [jsonFile({ ...OWN, format: 2 }), 'not_configuration'],
    [jsonFile([OWN]), 'not_configuration'],
    [jsonFile({ ...OWN, differences: 'all of them' }), 'not_configuration'],
    [jsonFile({ ...OWN, entry: '../../etc/passwd' }), 'not_configuration'],
    [jsonFile({ ...OWN, group: 'a/b' }), 'not_configuration'],
    [jsonFile({ ...OWN, group_name: 'Six\u202Eeight' }), 'not_configuration'],
    [jsonFile({ ...OWN, by: { name: '' } }), 'not_configuration'],
    [jsonFile({ ...OWN, at: 'yesterday' }), 'not_configuration'],
    [fileOf(NAME, JSON.stringify(OWN), { fails: true }), 'unreadable'],
  ];
  for (const [file, kind] of cases) {
    const got = await readChosenFile(file);
    assert.equal(got.fileRead, kind, file.name);
    assert.equal(got.file, null);
  }
});

test('a file over 300 kB is refused before it is read', async () => {
  const big = fileOf(NAME, '{}', { size: MAX_FILE_BYTES + 1 });
  const got = await readChosenFile(big);
  assert.deepEqual([got.fileRead, got.fileBytes, big.read.count], ['too_large', MAX_FILE_BYTES + 1, 0]);
  assert.equal((await readChosenFile(fileOf(NAME, JSON.stringify(OWN), { size: MAX_FILE_BYTES }))).fileRead, 'configuration');
  assert.equal(MAX_FILE_BYTES, 300 * 1024);
});

test('the save\'s from_file is copied from the file, its name held to the rule for names', () => {
  assert.deepEqual(fromFileOf(OWN, NAME), { file_name: NAME, group: GROUP, group_name: OWN.group_name, entry: OWN.entry, at: OWN.at, by: { name: 'Alex Chen' } });
  // a control or direction character is dropped, the name cut to 120 characters, a date alone
  // (PenguinSlicer's entry's file) sent as the file holds it, which the front server takes
  // (front/tests/test_configuration_file.py)
  const odd = fromFileOf({ ...OWN, at: '2026-12-14' }, ` a\u0007b\u202E${'c'.repeat(200)}.json `);
  assert.equal(odd.file_name, `ab${'c'.repeat(118)}`);
  assert.equal(odd.at, '2026-12-14');
});

// ---- the section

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
const fire = (node, type) => { for (const listener of node.listeners.get(type) ?? []) listener({ target: node, stopPropagation() {} }); };
const press = (node) => fire(node, 'click');
const bodyOf = (request) => JSON.parse(String(request.body));

async function setUp() {
  installDocument();
  const clock = new FakeClock(NOW);
  const server = new FakeFrontServer();
  server.keepConfiguration({ format: 2, filaments: { changed: [{ id: 'dpetg', name: 'Black PETG' }] } });
  const store = createStore();
  store.set({ group: GROUP });
  const api = createApi({ transport: server.transport, clock, version: VERSION, currentGroup: () => store.get().group, random: () => 0.5 });
  const read = (await createConfigSaving({ api, clock }).read(GROUP)).read;
  const lines = [];
  const reloads = [];
  const ids = ['h6t3p9a2w8r5k1y4m7qd', 'j2k4m6n8p1q3r5s7t9vw'];
  const deps = {
    api, store, clock, doc: globalThis.document, offsetMin: PT,
    saveFile: () => {}, pageLine: (what, fields) => { lines.push({ what, ...fields }); return true; },
    reloadConfiguration: (options) => reloads.push(options), newSaveId: () => ids.shift(),
  };
  const section = createHistorySection(deps);
  const host = new Host({ api, store, clock, configuration: { current: () => read } });
  host.draw(section, 'entries');
  await settle();
  const input = find(host.element, (n) => n.tagName === 'INPUT')[0];
  const opened = { count: 0 };
  input.addEventListener('click', () => { opened.count += 1; });
  // a press of Put back from a file, then the chooser's answer: a file, or its cancel event
  const choose = async (file) => {
    press(control(host.element, 'Put back from a file'));
    input.files = [file];
    fire(input, 'change');
    await settle();
  };
  return { clock, server, host, input, opened, lines, reloads, choose };
}
const box = (host) => find(host.element, (n) => n.className && n.className.includes('cfg-file-box'))[0] ?? { children: [] };

test('Put back from a file opens the browser\'s file chooser for a JSON file', async () => {
  const p = await setUp();
  press(control(p.host.element, 'Put back from a file'));
  assert.equal(p.opened.count, 1);
  assert.equal(p.input.type, 'file');
  assert.equal(p.input.accept, '.json,application/json');
  assert.equal(p.input.hidden, true);
});

test('a hostile file reads the sentence, sends nothing, and writes the press\'s line with what was read', async () => {
  const p = await setUp();
  await p.choose(fileOf('robot-parts.csv', 'name,count'));
  assert.ok(texts(box(p.host)).includes('robot-parts.csv is not a PenguinSlicer configuration, so nothing was put back.'));
  assert.equal(p.server.made('POST', '/api/configuration/file-preview').length, 0);
  assert.equal(p.server.made('PUT', '/api/configuration').length, 0);
  assert.deepEqual(p.lines, [{ what: 'config_file_chosen', chooser: 'file', file_bytes: 10, file_read: 'not_json' }]);
  await p.choose(fileOf(NAME, '{}', { size: MAX_FILE_BYTES + 1 }));
  assert.ok(texts(box(p.host)).includes(`${NAME} is not a PenguinSlicer configuration, so nothing was put back.`));
  assert.deepEqual(p.lines.at(-1), { what: 'config_file_chosen', chooser: 'file', file_bytes: MAX_FILE_BYTES + 1, file_read: 'too_large' });
});

test('a file the browser could not read is a plain sentence', async () => {
  const p = await setUp();
  await p.choose(fileOf(NAME, '', { fails: true }));
  const shown = texts(box(p.host));
  assert.ok(shown.includes(`PenguinSlicer could not read ${NAME}, so nothing was put back.`));
  assert.ok(shown.includes('Choose the file again. If it still cannot be read, open PenguinSlicer in a browser tab and put the file back from there.'));
  assert.equal(p.lines.at(-1).file_read, 'unreadable');
  assert.equal(p.server.made('POST', '/api/configuration/file-preview').length, 0);
});

test('a file of this Onshape group: the preview, its question with Put back, then a save with from_file', async () => {
  const p = await setUp();
  await p.choose(jsonFile(OWN));
  const [preview] = p.server.made('POST', '/api/configuration/file-preview');
  assert.deepEqual(bodyOf(preview), { differences: OWN.differences, from_file: { group: GROUP, entry: OWN.entry } });
  assert.deepEqual(texts(box(p.host)).filter((t) => t.length > 12), [
    `${NAME} holds the configuration of 6238 (Popcorn Penguins) after Alex Chen's change of Tue Dec 15, 3:32 pm: the filaments Black PETG, G-Flex PETG and PLA, with 5 profiles.`,
    'Put back this Onshape group\'s changes as they were in this file? Put back undoes later changes. The History keeps them.',
  ]);
  assert.equal(p.lines.at(-1).file_read, 'configuration');
  press(control(box(p.host), 'Put back'));
  await settle();
  const [put] = p.server.made('PUT', '/api/configuration');
  const body = bodyOf(put);
  assert.deepEqual(body.from_file, { file_name: NAME, group: GROUP, group_name: OWN.group_name, entry: OWN.entry, at: OWN.at, by: { name: 'Alex Chen' } });
  assert.deepEqual(body.differences, OWN.differences);
  assert.equal(body.based_on, 'r1');
  assert.equal('put_back' in body, false);
  assert.deepEqual(p.host.told, [{ kind: 'ok', text: `Put back this Onshape group's changes from the file ${NAME}.` }]);
  assert.deepEqual(p.reloads, [{ ownSave: true }]);
  assert.equal(texts(box(p.host)).length, 0);
});

test('another Onshape group\'s file asks to Replace, and its save names that Onshape group', async () => {
  const p = await setUp();
  await p.choose(jsonFile(OTHER, 'penguinslicer-northside-2026-12-10.json'));
  assert.deepEqual(texts(box(p.host)).filter((t) => t.length > 12), [
    'penguinslicer-northside-2026-12-10.json holds the configuration of Northside Makers after Jo Park\'s change of Thu Dec 10, 9:05 am: the filaments Black PETG, G-Flex PETG and PLA, with 5 profiles.',
    'Replace the filaments and profiles of 6238 (Popcorn Penguins) with those in this file? Printers stay as they are. The History keeps what is replaced.',
  ]);
  press(control(box(p.host), 'Replace'));
  await settle();
  assert.equal(bodyOf(p.server.made('PUT', '/api/configuration')[0]).from_file.group, 'northside0000');
  assert.deepEqual(p.host.told, [{ kind: 'ok', text: 'Replaced this Onshape group\'s filaments and profiles with those of Northside Makers, from the file penguinslicer-northside-2026-12-10.json.' }]);
});

test('one filament with one profile reads in the singular', async () => {
  const p = await setUp();
  p.server.script('POST', '/api/configuration/file-preview', steps.answer(200, { filaments: ['PETG'], profiles: 1 }));
  await p.choose(jsonFile(OWN));
  assert.ok(texts(box(p.host))[0].endsWith(': the filament PETG, with 1 profile.'));
});

test('a file the preview refuses by a rule: the sentence with the rule under Details, nothing saved', async () => {
  const p = await setUp();
  const refusal = example('wizard-front/configuration-file-invalid-rule.json');
  p.server.refuseConfiguration('POST', '/api/configuration/file-preview', 'configuration-file-invalid-rule.json');
  await p.choose(jsonFile(OWN, 'mine.json'));
  const shown = texts(box(p.host));
  assert.ok(shown.includes('mine.json is not a PenguinSlicer configuration, so nothing was put back.'), shown.join('|'));
  assert.ok(shown.includes(refusal.detail));
  assert.equal(control(box(p.host), 'Put back'), undefined);
  assert.equal(p.server.made('PUT', '/api/configuration').length, 0);
});

test('a file the preview cannot even read (nested past what the front server parses, 400 front.bad_request) is not a PenguinSlicer configuration', async () => {
  const p = await setUp();
  p.server.script('POST', '/api/configuration/file-preview', steps.answer(400, errorReport('front.bad_request', { detail: 'the body is not JSON the server can read' })));
  await p.choose(jsonFile(OWN, 'deep.json'));
  const shown = texts(box(p.host));
  assert.ok(shown.includes('deep.json is not a PenguinSlicer configuration, so nothing was put back.'), shown.join('|'));
  assert.equal(shown.some((t) => t.includes('Something went wrong inside PenguinSlicer')), false);
  assert.equal(p.server.made('PUT', '/api/configuration').length, 0);
});

test('a file the check refuses: the sentence over the check\'s, by the preview or by the save', async () => {
  const p = await setUp();
  p.server.refuseConfiguration('POST', '/api/configuration/file-preview', 'configuration-file-invalid-value.json');
  await p.choose(jsonFile(OWN, 'mine.json'));
  let shown = texts(box(p.host));
  assert.ok(shown.includes('mine.json holds a value PenguinSlicer does not accept, so nothing was put back.'));
  assert.ok(shown.includes('Structural of PETG: Nozzle temperature must be at most 350, not 2400.'));
  await p.choose(jsonFile(OWN, 'mine.json'));
  p.server.refuseConfiguration('PUT', '/api/configuration', 'configuration-file-invalid-value.json');
  press(control(box(p.host), 'Put back'));
  await settle();
  shown = texts(box(p.host));
  assert.ok(shown.includes('mine.json holds a value PenguinSlicer does not accept, so nothing was put back.'));
  assert.deepEqual(p.host.told, []);
});

test('another user\'s save before Put back shows the file\'s question again under it', async () => {
  const p = await setUp();
  await p.choose(jsonFile(OWN));
  p.server.saveFirst({ differences: { format: 2 }, by: 'Sam Rivera', at: '2026-12-16T22:50:00Z' });
  press(control(box(p.host), 'Put back'));
  await settle();
  const shown = texts(box(p.host));
  assert.ok(shown.includes('Sam Rivera saved a change at 2:50 pm, after you opened the History.'));
  assert.ok(shown.some((t) => t.startsWith(`${NAME} holds the configuration of`)));
  press(control(box(p.host), 'Put back'));
  await settle();
  assert.deepEqual(p.server.made('PUT', '/api/configuration').map((r) => bodyOf(r).based_on), ['r1', 'r2']);
  assert.equal(p.host.told.length, 1);
});

test('Cancel takes the file\'s question away and sends nothing', async () => {
  const p = await setUp();
  await p.choose(jsonFile(OWN));
  press(control(box(p.host), 'Cancel'));
  assert.equal(texts(box(p.host)).length, 0);
  assert.equal(p.server.made('PUT', '/api/configuration').length, 0);
});

test('config_file_chosen once for each press: a cancelled chooser, a press left with no answer, never a name', async () => {
  const p = await setUp();
  press(control(p.host.element, 'Put back from a file'));
  fire(p.input, 'cancel');
  assert.deepEqual(p.lines, [{ what: 'config_file_chosen', chooser: 'cancelled', file_bytes: null, file_read: null }]);
  // pressed again with no answer heard, then the History left with none
  press(control(p.host.element, 'Put back from a file'));
  press(control(p.host.element, 'Put back from a file'));
  assert.deepEqual(p.lines.at(-1), { what: 'config_file_chosen', chooser: 'no_answer', file_bytes: null, file_read: null });
  p.host.screen.close();
  assert.equal(p.lines.length, 3);
  assert.deepEqual(p.lines.at(-1), { what: 'config_file_chosen', chooser: 'no_answer', file_bytes: null, file_read: null });
  // a cancel heard after its press ended writes nothing more
  fire(p.input, 'cancel');
  assert.equal(p.lines.length, 3);
  assert.ok(p.lines.every((l) => Object.keys(l).join() === 'what,chooser,file_bytes,file_read'));
});
