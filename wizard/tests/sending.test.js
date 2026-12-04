// The Send step with a printer, in the parts that need no drawing (wizard/README-details.md, "By
// phase", phase 5 item 5; "The Send step", "When Send is not offered", "After Send"): what the step
// shows for every state of the printer (the plate-clear line and Send, the busy card, the amber
// messages, the line, no printer paired), the button with its caret and the choice of Download,
// and every answer of POST /api/printer/deliveries: accepted, each refusal with its action, the
// repeat after a lost answer, and the rate limit's wait on the fake clock. The fake front server is
// the Node fake with its printer's model. The step drawn is in tests_browser/test_send_printer.py.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { createApi } from '../src/api.js';
import { createPrinterStatus } from '../src/printer.js';
import { PAIRING_GUIDE } from '../src/printer-model.js';
import * as T from '../src/printer-sentences.js';
import { createSending, sendView } from '../src/sending.js';
import { createStore } from '../src/state.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer, errorReport, example, steps } from './fakes/front_server.js';

const file = (name) => example(`wizard-front/${name}`);
const GROUP = '61a9c0d2e4b7f80012345678';
const SLICE = '5e2b8c19';
const SEND = '/api/printer/deliveries';
const UTC = 0;
const sentence = (report) => `${report.message} ${report.remedy}`;

const status = (name, answeredAt = Date.UTC(2026, 10, 28, 18, 30)) => ({ offered: true, printer: file(name).printer, answeredAt });
const view = (s, extra = {}) => sendView(s, { now: s ? s.answeredAt : 0, filament: 'PETG', offsetMin: UTC, ...extra });

function fakeSlicing(slice = SLICE) {
  const listeners = new Set();
  const expired = [];
  let m = { kind: 'done', slice, body: { instances: [{}, {}], parts: {} }, details: {} };
  return {
    expired,
    model: () => m,
    set(next) { m = next; for (const l of [...listeners]) l(); },
    subscribe(l) { listeners.add(l); return () => listeners.delete(l); },
    expire(report, s) {
      expired.push([report.code, s]);
      if (m.kind === 'done' && m.slice === s) this.set({ kind: 'expired', what: report.message, todo: report.remedy, actions: [] });
    },
  };
}

async function setUp({ printer = 'printer-free.json' } = {}) {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  server.setPrinter(file(printer));
  const store = createStore();
  store.set({ group: GROUP, groups: file('me.json').groups, step: 'send', plate: { filament: 'PETG' } });
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const printerStatus = createPrinterStatus({ api, clock, store });
  const slicing = fakeSlicing();
  const sending = createSending({ api, clock, store, slicing, printerStatus });
  printerStatus.start();
  await clock.advance(0);
  return { clock, server, store, api, printerStatus, slicing, sending };
}

const asks = (server) => server.made('GET', '/api/printer').length;

// ---- what the step shows

test('before the printer\'s status is known, and against a front server of phase 2, the step is phase 2\'s: Download alone, nothing names a printer', () => {
  for (const s of [null, { offered: false, printer: null, answeredAt: 0 }, { offered: true, printer: null, answeredAt: 0 }]) {
    const v = view(s);
    assert.equal(v.kind, 'none');
    assert.equal(v.name, null);
    assert.equal(v.caret, false);
    assert.equal(v.clearLine, null);
    assert.equal(v.message, null);
  }
});

test('no printer paired: the owner\'s heading, one sentence linking to the instructions on GitHub, Download with no caret, and nothing names a printer', () => {
  const v = view(status('printer-no-printer.json'));
  assert.equal(v.kind, 'unpaired');
  assert.equal(v.name, null);
  assert.equal(v.caret, false);
  assert.equal(v.clearLine, null);
  assert.deepEqual(v.message, {
    kind: 'warn', what: T.NO_PRINTER_WHAT, todo: null, link: { text: T.NO_PRINTER_LINK, href: PAIRING_GUIDE }, download: false,
  });
  // phase 2 review, item 17: the owner's words, "PenguinSlicer" written as one word
  assert.equal(T.NO_PRINTER_WHAT, 'Sliced file cannot be sent directly to printer.');
  assert.equal(T.NO_PRINTER_LINK, 'Follow these instructions to pair a printer with PenguinSlicer.');
  assert.equal(PAIRING_GUIDE, 'https://github.com/6238/PenguinSlicer/blob/main/docs/guides/how-to-pair-a-printer.md');
  // nothing of Orca Slicer or Bambu Studio, nor the group
  assert.doesNotMatch(JSON.stringify(v.message), /Orca|Bambu|Meanwhile|Popcorn/);
});

test('the page the Send step links to is in the repository and tells a user from there what to do, where to type the code and how to unpair', () => {
  const page = readFileSync(new URL('../../docs/guides/how-to-pair-a-printer.md', import.meta.url), 'utf8');
  assert.ok(PAIRING_GUIDE.endsWith('/blob/main/docs/guides/how-to-pair-a-printer.md'));
  assert.ok(page.replace(/\s+/g, ' ').includes(`"${T.NO_PRINTER_WHAT}"`), 'the page names the message that leads to it');
  for (const heading of ['## What you need', '## At the computer the printer connector runs on', '## In PenguinSlicer', '## Unpairing, and pairing again']) {
    assert.ok(page.includes(`\n${heading}\n`), heading);
  }
  assert.match(page, /printer details/);
  assert.match(page, /on every step/);
});

test('the page the Send step links to starts with what to do, names the Send step, writes out the install, and says nothing of the inside of the service', () => {
  const page = readFileSync(new URL('../../docs/guides/how-to-pair-a-printer.md', import.meta.url), 'utf8');
  const flat = page.replace(/\s+/g, ' ');
  // the opening, up to the first section, says what pairing is and does, not what is unconfirmed
  const opening = page.split('\n## ')[0];
  assert.ok(opening.includes('Pairing joins your group to its printer'), 'the page opens with what pairing does');
  assert.ok(opening.split(/\n\n/).length <= 5, 'the opening is short');
  assert.match(flat, /PenguinSlicer's \*\*Send\*\* step/);
  // the unconfirmed steps stand in one section at the end
  const sections = [...page.matchAll(/^## (.+)$/gm)].map((m) => m[1]);
  assert.equal(sections.at(-1), 'What has not been tried at a real printer');
  // the setup is uv, one download of connector.py from PenguinSlicer's own address, and the
  // commands in each system's form, with no address typed into them
  assert.match(page, /uv self update/);
  assert.match(page, /curl -fLo connector\.py ADDRESS\/connector\.py && chmod \+x connector\.py/);
  for (const command of ['pair', 'run', 'status', 'pair --fresh']) {
    assert.ok(flat.includes(`uv run connector.py ${command}`), `uv run connector.py ${command}`);
    assert.ok(flat.includes(`./connector.py ${command}`), `./connector.py ${command}`);
  }
  assert.doesNotMatch(flat, /pip install|python -m|--backend|--dev/);
  for (const heading of ['## Bringing the printer connector up to date', '## When something is wrong']) {
    assert.ok(page.includes(`\n${heading}\n`), heading);
  }
  assert.doesNotMatch(flat, /not yet written: until they are|builders/);
  // nothing of the inside of the service, nor of one kind of user
  assert.doesNotMatch(flat, /server|keys|school|Popcorn|6238 \(/);
});

test('a free printer, and one whose last print failed, take a plate: the plate-clear line above Send to its name, with the caret', () => {
  for (const name of ['printer-free.json', 'printer-failed.json']) {
    const v = view(status(name));
    assert.equal(v.kind, 'ready', name);
    assert.equal(v.name, 'Shop H2S');
    assert.equal(v.caret, true);
    assert.equal(v.sendOff, false);
    assert.equal(v.label, 'Send to Shop H2S');
    assert.deepEqual(v.clearLine, { strong: 'Check that the plate is clear', rest: ' and PETG is loaded. Send starts the print at once.' });
    assert.equal(v.message, null);
    assert.equal(v.busy, null);
  }
});

test('a printer not heard from yet: Send off, with one line', () => {
  for (const name of ['printer-paired.json']) {
    const v = view(status(name));
    assert.equal(v.kind, 'waiting');
    assert.equal(v.sendOff, true);
    assert.equal(v.caret, true);
    assert.equal(v.line, 'Waiting to hear from Shop H2S.');
    assert.equal(v.clearLine, null);
  }
});

test('offline with no print followed: the amber message with the minutes, "at least" when only a bound is known, and Download', () => {
  const at = status('printer-offline-at-least.json');
  const p = at.printer;
  let v = view(at, { now: at.answeredAt + 60_000 });
  assert.equal(v.kind, 'offline');
  assert.equal(v.sendOff, true);
  const minutes = Math.floor((p.silent_for_s + 60) / 60);
  assert.equal(v.message.what, `Shop H2S has not been heard from for at least ${minutes} minutes, so Send waits.`);
  assert.equal(v.message.todo, 'Your sliced plate stays ready, and Send comes back as soon as the printer answers. Or download the file.');
  assert.equal(v.message.download, true);
  const exact = { ...at, printer: { ...p, silent_for_s: 420, silent_at_least: false } };
  v = view(exact);
  assert.equal(v.message.what, 'Shop H2S has not been heard from for 7 minutes, so Send waits.');
});

test('out of the connector\'s reach, and a state not understood: their amber messages with Download, Send off', () => {
  const base = file('printer-free.json').printer;
  let v = view({ offered: true, printer: { ...base, state: 'unreachable' }, answeredAt: 0 });
  assert.equal(v.kind, 'unreachable');
  assert.equal(v.sendOff, true);
  assert.equal(v.message.what, 'Shop H2S does not answer the computer the printer connector runs on, so Send waits.');
  assert.equal(v.message.todo, 'Check that the printer is switched on and on its network; your sliced plate stays ready. Or download the file.');
  assert.equal(v.message.download, true);
  v = view({ offered: true, printer: { ...base, state: 'not_understood' }, answeredAt: 0 });
  assert.equal(v.kind, 'not_understood');
  assert.equal(v.message.what, 'Shop H2S reports something PenguinSlicer does not understand yet, so Send waits.');
  assert.equal(v.message.todo, 'Look at the printer\'s screen; your sliced plate stays ready. Or download the file.');
});

test('busy with another user\'s plate: the busy card with whose, what, the figures and the line; Send off', () => {
  const s = status('printer-waiting-for-person.json');
  const v = view(s);
  assert.equal(v.kind, 'busy');
  assert.equal(v.sendOff, true);
  assert.equal(v.clearLine, null);
  assert.deepEqual(v.busy, {
    title: 'Shop H2S is busy: waiting for a person, printing for Sam Rivera.',
    description: '12 instances: Gusset Plate and L Bracket',
    cells: [['54%', 'done'], ['81 of 150', 'layer'], ['41 min', 'time left'], ['7:11 pm', 'expected finish']],
    late: 'Paused: the filament ran out. Load new filament, then resume the print on the printer\'s screen.',
    line: 'Send comes back when the printer is free; nothing queues.',
  });
  const printing = { ...s, printer: { ...s.printer, state: 'printing', current: { ...s.printer.current, waiting_label: null, at_the_printer: null } } };
  assert.equal(view(printing).busy.title, 'Shop H2S is busy: printing for Sam Rivera.');
  assert.equal(view(printing).busy.late, null);
  const sending = { ...s, printer: { ...s.printer, state: 'sending', current: { ...s.printer.current, percent: null, layer: null, remaining_min: null } } };
  assert.equal(view(sending).busy.title, 'Shop H2S is busy: receiving a plate from Sam Rivera.');
  assert.deepEqual(view(sending).busy.cells, [], 'a figure not known leaves its cell out');
  const starting = { ...sending, printer: { ...sending.printer, state: 'starting' } };
  assert.equal(view(starting).busy.title, 'Shop H2S is busy: receiving a plate from Sam Rivera.');
});

test('busy receiving another user\'s plate: the share sent is its first figure, as the mockup has it', () => {
  const v = view(status('printer-sending.json'));
  assert.equal(v.kind, 'busy');
  assert.equal(v.busy.title, 'Shop H2S is busy: receiving a plate from Sam Rivera.');
  assert.equal(v.busy.description, '4 instances of L Bracket');
  assert.deepEqual(v.busy.cells, [['40%', 'sent']]);
});

test('busy with a print started at the printer: the busy card with no sender or description', () => {
  const v = view(status('printer-busy-at-the-printer.json'));
  assert.equal(v.kind, 'busy');
  assert.equal(v.busy.title, 'Shop H2S is busy: printing something that was started at the printer, not from PenguinSlicer.');
  assert.equal(v.busy.description, null);
  assert.deepEqual(v.busy.cells.map((c) => c[1]), ['done', 'layer', 'time left', 'expected finish']);
});

test('a print followed beside offline: the print\'s rows win, the busy card and not the Offline message', () => {
  const s = status('printer-gone-quiet.json');
  const other = { ...s, printer: { ...s.printer, current: { ...s.printer.current, sender: { name: 'Sam Rivera', you: false }, delivery: null } } };
  const v = view(other);
  assert.equal(v.kind, 'busy');
  assert.equal(v.message, null);
});

test('the user\'s own print of another plate (elsewhere): the busy card in the user\'s own words at each stage, Send off under its own label', () => {
  const s = status('printer-printing-yours.json');
  const at = (state, current = {}) => view({ ...s, printer: { ...s.printer, state, current: { ...s.printer.current, ...current } } }, { elsewhere: (d) => d === 'j5b20e7c4' });
  const v = at('printing');
  assert.equal(v.kind, 'busy');
  assert.equal(v.sendOff, true);
  assert.equal(v.label, 'Send to Shop H2S');
  assert.equal(v.busy.title, 'Shop H2S is busy: printing your other plate.');
  assert.equal(v.busy.line, T.NOTHING_QUEUES);
  assert.equal(at('heating').busy.title, 'Shop H2S is busy: printing your other plate.');
  assert.equal(at('sending').busy.title, 'Shop H2S is busy: receiving your other plate.');
  assert.equal(at('starting').busy.title, 'Shop H2S is busy: receiving your other plate.');
  const waiting = at('waiting_for_person', { waiting_label: 'Filament ran out', at_the_printer: 'Load new filament.' });
  assert.equal(waiting.busy.title, 'Shop H2S is busy: waiting for a person, printing your other plate.');
  assert.equal(waiting.busy.late, 'Filament ran out. Load new filament.');
  // a delivery job not known to be elsewhere is the plate's own
  assert.equal(at('printing', { delivery: 'j0000other' }).kind, 'mine');
  assert.equal(view(s).kind, 'mine', 'without the question, as before');
});

test('the user\'s own print: Send off, the button following the stage', () => {
  const s = status('printer-printing-yours.json');
  const at = (state) => view({ ...s, printer: { ...s.printer, state } });
  assert.equal(at('printing').kind, 'mine');
  assert.equal(at('printing').sendOff, true);
  assert.equal(at('printing').label, 'Printing…');
  assert.equal(at('sending').label, 'Sending…');
  assert.equal(at('starting').label, 'Sending…');
  assert.equal(at('heating').label, 'Heating…');
  assert.equal(at('waiting_for_person').label, 'Waiting for a person…');
  assert.equal(at('offline').label, 'Printing…');
  assert.equal(at('printing').busy, null);
});

test('no sentence of the step says student, mentor or team', () => {
  for (const name of ['printer-no-printer.json', 'printer-free.json', 'printer-offline-at-least.json', 'printer-waiting-for-person.json', 'printer-busy-at-the-printer.json', 'printer-paired.json']) {
    assert.doesNotMatch(JSON.stringify(view(status(name))), /student|mentor|team/i, name);
  }
});

// ---- the button and its caret

test('the button is Send to the printer\'s name, the menu offers Download, and choosing changes what the button does without acting', async () => {
  const { server, sending } = await setUp();
  let m = sending.model();
  assert.equal(m.action, 'send');
  assert.deepEqual(m.button, { label: 'Send to Shop H2S', disabled: false, caret: true });
  assert.deepEqual(m.menu, [{ action: 'send', label: 'Send to Shop H2S' }, { action: 'download', label: 'Download the sliced file' }]);
  sending.choose('download');
  m = sending.model();
  assert.equal(m.action, 'download');
  assert.deepEqual(m.button, { label: 'Download the sliced file', disabled: false, caret: true });
  assert.equal(server.made('POST', SEND).length, 0, 'choosing does not act');
  sending.choose('send');
  assert.equal(sending.model().button.label, 'Send to Shop H2S');
});

test('with Send off, Download chosen from the menu is still on', async () => {
  const { sending } = await setUp({ printer: 'printer-offline-at-least.json' });
  assert.deepEqual(sending.model().button, { label: 'Send to Shop H2S', disabled: true, caret: true });
  sending.choose('download');
  assert.deepEqual(sending.model().button, { label: 'Download the sliced file', disabled: false, caret: true });
});

test('with no printer paired, or none known, the button is Download whatever was chosen, with no caret', async () => {
  const { sending, printerStatus, server } = await setUp();
  sending.choose('send');
  server.setPrinter(file('printer-no-printer.json'));
  await printerStatus.refresh();
  const m = sending.model();
  assert.equal(m.action, 'download');
  assert.deepEqual(m.button, { label: 'Download the sliced file', disabled: false, caret: false });
});

test('with no sliced plate the button is off', async () => {
  const { sending, slicing } = await setUp();
  slicing.set({ kind: 'idle' });
  assert.equal(sending.model().button.disabled, true);
});

// ---- sending

test('Send sends the slice job\'s id and nothing else, with the mark and the group; 202 leaves the button off saying Sending… and asks the status at once', async () => {
  const { clock, server, sending } = await setUp();
  const before = asks(server);
  server.script('GET', '/api/printer', steps.hold());
  const outcome = await sending.send();
  assert.equal(outcome.ok, true);
  assert.equal(outcome.delivery.id, 'j5b20e7c4');
  const [request] = server.made('POST', SEND);
  assert.deepEqual(JSON.parse(request.body), { slice: SLICE });
  assert.equal(request.headers['x-penguinslicer-wizard'], '1');
  assert.equal(request.headers['x-penguinslicer-group'], GROUP);
  await clock.advance(0);
  assert.equal(asks(server), before + 1);
  assert.deepEqual(sending.model().button, { label: 'Sending…', disabled: true, caret: true });
  assert.equal(sending.model().sent.delivery.id, 'j5b20e7c4');
  // the status that follows shows the user's own plate on its way
  server.setPrinter({ printer: { ...file('printer-printing-yours.json').printer, state: 'sending', current: { ...file('printer-printing-yours.json').printer.current, percent: null } } });
  server.made('GET', '/api/printer').at(-1).held.release();
  await clock.advance(0);
  await clock.advance(0);
  assert.equal(sending.model().sent, null);
  assert.equal(sending.model().view.kind, 'mine');
  assert.deepEqual(sending.model().button, { label: 'Sending…', disabled: true, caret: true });
});

test('a second press while a send is under way sends nothing', async () => {
  const { clock, server, sending } = await setUp();
  server.script('POST', SEND, steps.hold());
  const first = sending.send();
  await clock.advance(0);
  assert.equal(sending.model().busy, true);
  assert.equal(sending.model().button.disabled, true);
  assert.deepEqual(await sending.send(), { ok: false });
  server.made('POST', SEND)[0].held.release();
  assert.equal((await first).ok, true);
  assert.equal(server.made('POST', SEND).length, 1);
});

test('a press between a send\'s 202 and the status that follows it sends nothing', async () => {
  const { clock, server, sending } = await setUp();
  server.script('GET', '/api/printer', steps.hold());
  assert.equal((await sending.send()).ok, true);
  await clock.advance(0);
  assert.notEqual(sending.model().sent, null, 'the status has not answered yet');
  assert.equal(sending.model().busy, false);
  assert.deepEqual(await sending.send(), { ok: false });
  assert.equal(server.made('POST', SEND).length, 1);
  server.made('GET', '/api/printer').at(-1).held.release();
  await clock.advance(0);
  await clock.advance(0);
});

for (const [code, state] of [
  ['delivery.not_paired', 'no_printer'],
  ['delivery.connector_never_reported', 'not_heard_from'],
  ['delivery.connector_silent', 'offline'],
  ['delivery.no_printer_status', 'not_heard_from'],
  ['delivery.printer_unreachable', 'unreachable'],
  ['delivery.printer_state_unrecognised', 'not_understood'],
  ['delivery.printer_busy', 'printing'],
  ['delivery.printer_paused', 'waiting_for_person'],
  ['delivery.job_in_flight', 'sending'],
]) {
  test(`a send refused ${code} shows its sentences in place of Send, is never sent again by itself, and asks the status at once`, async () => {
    const { clock, server, sending } = await setUp();
    server.refuse('send', code);
    const before = asks(server);
    const outcome = await sending.send();
    assert.equal(outcome.ok, false);
    const m = sending.model();
    assert.equal(m.refusal, sentence(m.refusalReport));
    assert.equal(m.refusalReport.code, code);
    await clock.advance(0);
    assert.equal(asks(server), before + 1);
    await clock.advance(600_000);
    assert.equal(server.made('POST', SEND).length, 1, 'never sent again by itself');
    void state;
  });
}

test('the refusal of printer_busy is the contract\'s example sentence, and stands beside the busy card that the status then shows', async () => {
  const { clock, server, sending } = await setUp();
  server.refuse('send', 'delivery.printer_busy');
  server.setPrinter(file('printer-busy-at-the-printer.json'));
  await sending.send();
  await clock.advance(0);
  const m = sending.model();
  assert.equal(m.refusal, 'The printer is busy printing L_Bracket-20261128-1625, 38 percent done. Wait for that print to finish, then send this one.');
  assert.equal(m.view.kind, 'busy');
  assert.equal(m.button.disabled, true);
});

test('a refusal goes once the printer, having been unable to take a plate, can take one again; Send stays on beside a refusal the status does not bear out', async () => {
  const { clock, server, sending, printerStatus } = await setUp();
  server.refuse('send', 'delivery.connector_silent');
  await sending.send();
  await clock.advance(0);
  // the status still says free: the refusal stands, and the user may press Send again
  assert.ok(sending.model().refusal);
  assert.equal(sending.model().button.disabled, false);
  server.setPrinter(file('printer-offline-at-least.json'));
  await printerStatus.refresh();
  assert.ok(sending.model().refusal, 'still shown while the printer cannot take a plate');
  server.setPrinter(file('printer-free.json'));
  await printerStatus.refresh();
  assert.equal(sending.model().refusal, null);
});

test('a refusal goes when the user presses Send again, and when the plate is no longer this sliced plate', async () => {
  const { clock, server, sending, slicing } = await setUp();
  server.refuse('send', 'delivery.no_printer_status');
  await sending.send();
  assert.ok(sending.model().refusal);
  server.script('POST', SEND, steps.hold());
  sending.send();
  await clock.advance(0);
  assert.equal(sending.model().refusal, null);
  server.made('POST', SEND).at(-1).held.release();
  await clock.advance(0);
  server.refuse('send', 'delivery.no_printer_status');
  await clock.advance(10_000);
  await sending.send();
  slicing.set({ kind: 'done', slice: 'other', body: { instances: [{}], parts: {} } });
  assert.equal(sending.model().refusal, null);
});

test('job_in_flight to a send that was sent again after a lost answer follows the live delivery job of the same slice job, as if its first answer had come', async () => {
  const { clock, server, sending } = await setUp();
  server.script('POST', SEND, steps.drop(), steps.report(errorReport('delivery.job_in_flight', { retryable: true }), { status: 409 }));
  server.setMine(file('printer-mine.json'));
  server.script('GET', '/api/printer', steps.hold());
  const outcome = sending.send();
  await clock.advance(5000);
  const answer = await outcome;
  assert.equal(answer.ok, true);
  assert.equal(answer.delivery.id, 'j5b20e7c4');
  assert.equal(server.made('GET', '/api/printer/mine').length, 1);
  assert.equal(sending.model().refusal, null);
  assert.equal(sending.model().sent.delivery.id, 'j5b20e7c4');
});

test('job_in_flight after a lost answer, when the live delivery job is another slice job\'s, is the refusal', async () => {
  const { clock, server, sending, slicing } = await setUp();
  slicing.set({ ...slicing.model(), slice: 'another' });
  server.script('POST', SEND, steps.drop(), steps.report(errorReport('delivery.job_in_flight', { retryable: true }), { status: 409 }));
  server.setMine(file('printer-mine.json'));
  const outcome = sending.send();
  await clock.advance(5000);
  assert.equal((await outcome).ok, false);
  assert.equal(sending.model().refusalReport.code, 'delivery.job_in_flight');
});

test('job_in_flight to a first send asks nothing more and is the refusal', async () => {
  const { server, sending } = await setUp();
  server.refuse('send', 'delivery.job_in_flight');
  await sending.send();
  assert.equal(server.made('GET', '/api/printer/mine').length, 0);
  assert.equal(sending.model().refusalReport.code, 'delivery.job_in_flight');
});

test('a send repeated after a lost answer, answered 202 with the same delivery job, is the success', async () => {
  const { clock, server, sending } = await setUp();
  server.script('POST', SEND, steps.drop());
  const outcome = sending.send();
  await clock.advance(5000);
  assert.equal((await outcome).ok, true);
});

test('the slice unknown, and the sliced file expired: shown in place of Send with Slice again, as the expired message', async () => {
  for (const code of ['front.slice_unknown', 'front.sliced_file_expired']) {
    const { server, sending, slicing } = await setUp();
    server.refuse('send', code);
    assert.equal((await sending.send()).ok, false);
    assert.deepEqual(slicing.expired, [[code, SLICE]]);
    assert.equal(slicing.model().kind, 'expired');
    assert.equal(sending.model().refusal, null);
  }
  const { server, slicing, sending } = await setUp();
  server.refuse('send', 'front.sliced_file_expired');
  await sending.send();
  assert.equal(slicing.model().what, file('printer-send-expired.json').message);
});

test('a refusal of printer delivery\'s that the page does not know is shown in place of Send all the same', async () => {
  const { server, sending } = await setUp();
  const report = errorReport('delivery.something_new');
  server.script('POST', SEND, steps.report(report, { status: 409 }));
  await sending.send();
  assert.deepEqual(sending.model().refusalReport, report);
  assert.equal(sending.model().error, null);
});

test('a code of printer delivery\'s the page does not know, answered with a status other than 409, is a red message, the button kept', async () => {
  for (const status of [400, 503]) {
    const { server, sending } = await setUp();
    const report = errorReport('delivery.something_new');
    server.script('POST', SEND, steps.report(report, { status }));
    await sending.send();
    const m = sending.model();
    assert.deepEqual(m.error, report, `${status}`);
    assert.equal(m.refusal, null, `${status}`);
    assert.equal(m.button.disabled, false, `${status}`);
  }
});

test('the sliced file not ready, a fault of the page, and a code of the front server\'s the page does not know are shown as red messages, the button kept', async () => {
  for (const code of ['front.sliced_file_not_ready', 'front.something_new']) {
    const { server, sending } = await setUp();
    const report = errorReport(code);
    server.script('POST', SEND, steps.report(report, { status: 409 }));
    await sending.send();
    const m = sending.model();
    assert.deepEqual(m.error, report);
    assert.equal(m.refusal, null);
    assert.equal(m.button.disabled, false);
  }
});

test('a send refused by the rate limit: its sentence where the button is, Send off for the Retry-After seconds, then on again', async () => {
  const { clock, server, sending } = await setUp();
  server.refuse('send', 'delivery.rate_limited', { retryAfter: 12 });
  await sending.send();
  let m = sending.model();
  assert.equal(m.error.code, 'delivery.rate_limited');
  assert.equal(m.button.disabled, true);
  sending.choose('download');
  assert.equal(sending.model().button.disabled, false, 'Download is not held by the limit of sends');
  sending.choose('send');
  assert.deepEqual(await sending.send(), { ok: false });
  assert.equal(server.made('POST', SEND).length, 1);
  await clock.advance(12_000 - 1);
  assert.equal(sending.model().button.disabled, true);
  await clock.advance(1);
  m = sending.model();
  assert.equal(m.error, null);
  assert.equal(m.button.disabled, false);
});

// The limit of sends is the user's, not the plate's or the group's: its sentence stays as long as
// Send is off for it, whatever changes meanwhile, and both end together.
for (const [what, change] of [
  ['a new sliced plate', ({ slicing }) => slicing.set({ kind: 'done', slice: 'other', body: { instances: [{}], parts: {} }, details: {} })],
  ['a change of the current group', ({ store }) => store.set({ group: '6202bb11c0ffee0098765432' })],
]) {
  test(`the rate limit's sentence stays while Send is off for it, after ${what}, and both end together`, async () => {
    const ctx = await setUp();
    const { clock, server, sending } = ctx;
    server.refuse('send', 'delivery.rate_limited', { retryAfter: 50 });
    await sending.send();
    await clock.advance(0);
    change(ctx);
    await clock.advance(0);
    let m = sending.model();
    assert.equal(m.button.disabled, true);
    assert.equal(m.error && m.error.code, 'delivery.rate_limited', 'Send off says why');
    await clock.advance(50_000);
    m = sending.model();
    assert.equal(m.error, null);
    assert.equal(m.button.disabled, false);
  });
}

test('a send\'s rate limit answered after a new sliced plate keeps its wait and its sentence: the limit is the user\'s', async () => {
  const ctx = await setUp();
  const { clock, server, slicing, sending } = ctx;
  server.script('POST', SEND, steps.hold());
  const outcome = sending.send();
  await clock.advance(0);
  slicing.set({ kind: 'done', slice: 'other', body: { instances: [{}], parts: {} }, details: {} });
  server.refuse('send', 'delivery.rate_limited', { retryAfter: 50 });
  server.made('POST', SEND)[0].held.release();
  assert.deepEqual(await outcome, { ok: false });
  await clock.advance(0);
  let m = sending.model();
  assert.equal(m.button.disabled, true, 'Send off for the wait');
  assert.equal(m.error && m.error.code, 'delivery.rate_limited', 'Send off says why');
  assert.deepEqual(await sending.send(), { ok: false }, 'Send sends nothing during the wait');
  assert.equal(server.made('POST', SEND).length, 1);
  await clock.advance(50_000);
  m = sending.model();
  assert.equal(m.error, null);
  assert.equal(m.button.disabled, false);
});

test('Send does nothing with no sliced plate, or while the printer cannot take a plate', async () => {
  const { server, sending, slicing } = await setUp({ printer: 'printer-offline-at-least.json' });
  assert.deepEqual(await sending.send(), { ok: false });
  const free = await setUp();
  free.slicing.set({ kind: 'idle' });
  assert.deepEqual(await free.sending.send(), { ok: false });
  assert.equal(server.made('POST', SEND).length + free.server.made('POST', SEND).length, 0);
  void slicing;
});

test('a change of the current group takes away the refusal, the red message and Sending…, which were about the other group\'s printer', async () => {
  const OTHER = '6202bb11c0ffee0098765432';
  // the refusal
  {
    const { clock, server, store, sending } = await setUp();
    server.refuse('send', 'delivery.printer_busy');
    await sending.send();
    await clock.advance(0);
    assert.ok(sending.model().refusal);
    store.set({ group: OTHER });
    assert.equal(sending.model().refusal, null);
    assert.equal(sending.model().refusalReport, null);
  }
  // the red message
  {
    const { server, store, sending } = await setUp();
    server.script('POST', SEND, steps.report(errorReport('front.sliced_file_not_ready'), { status: 409 }));
    await sending.send();
    assert.ok(sending.model().error);
    store.set({ group: OTHER });
    assert.equal(sending.model().error, null);
  }
  // Sending…, the status's answer held
  {
    const { clock, server, store, sending } = await setUp();
    server.script('GET', '/api/printer', steps.hold());
    assert.equal((await sending.send()).ok, true);
    await clock.advance(0);
    assert.equal(sending.model().button.label, 'Sending…');
    store.set({ group: OTHER });
    assert.equal(sending.model().sent, null);
    assert.notEqual(sending.model().button.label, 'Sending…');
  }
});

test('a print\'s state with no print the page can show is held: Send off, nothing shown', () => {
  const printer = { ...file('printer-printing-yours.json').printer, current: null };
  const v = view({ offered: true, printer, answeredAt: 0 });
  assert.equal(v.kind, 'held');
  assert.equal(v.sendOff, true);
  assert.equal(v.caret, true);
  assert.equal(v.label, T.SEND_TO(printer.name));
  for (const key of ['clearLine', 'message', 'busy', 'line']) assert.equal(v[key], null, key);
});

test('a send whose answer arrives after the plate changed takes nothing of it', async () => {
  const { clock, server, sending, slicing } = await setUp();
  server.script('POST', SEND, steps.hold());
  const outcome = sending.send();
  await clock.advance(0);
  slicing.set({ kind: 'idle' });
  server.made('POST', SEND)[0].held.release();
  assert.equal((await outcome).ok, true, 'the print was sent all the same');
  assert.equal(sending.model().sent, null);
});
