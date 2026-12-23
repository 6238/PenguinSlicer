// A printer's warning answered from the print card (pause-warning.js, and its part of the card in
// printing.js), against the fake front server's model of the relay and a fake camera.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { createApi } from '../src/api.js';
import { GONE_NOTE_MS } from '../src/pause-warning.js';
import { createPrintCard } from '../src/panel/print-card.js';
import { createPrinterStatus } from '../src/printer.js';
import { createPrinting } from '../src/printing.js';
import { createStore } from '../src/state.js';
import { FakeClock } from './fakes/clock.js';
import { installDocument } from './fakes/dom.js';
import { FakeFrontServer } from './fakes/front_server.js';

const file = (name) => JSON.parse(readFileSync(new URL(`../../contracts/examples/wizard-front/${name}`, import.meta.url), 'utf8'));
const ANSWER = '/api/printer/warning-answer';
const CAMERA = 'printer-waiting-with-hint.json';
const BED = 'printer-warning-bed.json';
const BED_NO_CAMERA = 'printer-waiting-for-person.json';

// A camera whose pictures the test hands over: `takes` the printers asked for, `give(result)`.
function fakeCamera() {
  const takes = [];
  let resolve = null;
  return {
    takes,
    takePicture: (id) => { takes.push(id); return new Promise((r) => { resolve = r; }); },
    give: (result) => resolve(result),
  };
}

async function setUp(example, { camera = null, change = {} } = {}) {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  const store = createStore();
  store.set({ group: '61a9c0d2e4b7f80012345678', groups: file('me.json').groups, step: 'send' });
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const printerStatus = createPrinterStatus({ api, clock, store });
  const slicing = { model: () => ({ kind: 'none' }), subscribe: () => () => {} };
  const printing = createPrinting({
    api, clock, store, slicing, printerStatus, panel: { dropNotice() {}, notify() {} }, offsetMin: 0, random: () => 0.5,
    takePicture: camera ? camera.takePicture : null,
  });
  const t = {
    clock, server, printing, printerStatus,
    card: () => printing.model().card,
    warning: () => printing.model().card.warning,
    async show(name, fields = {}) {
      const body = file(name);
      Object.assign(body.printer.current.pause_warning ?? {}, fields);
      server.setPrinter(body);
      await printerStatus.refresh();
      await clock.advance(0);
    },
    sent: () => server.made('POST', ANSWER).map((r) => JSON.parse(r.body)),
  };
  printerStatus.start();
  await clock.advance(0);
  await t.show(example, change);
  return t;
}
const labels = (w) => w.buttons.map((b) => [b.label, b.disabled]);
const OPEN = [['Try again', false], ['Ignore and continue', false]];
const OFF = [['Try again', true], ['Ignore and continue', true]];

test('a camera warning: both buttons, Try again at once and Ignore after a question naming the risk, with what to do in place of the printer\'s screen', async () => {
  const t = await setUp(CAMERA);
  const w = t.warning();
  assert.deepEqual(labels(w), OPEN);
  assert.deepEqual(w.buttons.map((b) => b.question), [null,
    'Ignore this warning and go on with the print? The printer\'s camera checks may miss a problem with this print.']);
  assert.equal(w.picture, null);
  assert.match(t.card().waiting.todo, /^Clean or uncover the camera/);
  assert.equal(t.card().printStop.offered, true, 'Stop print stands beside them');
  assert.deepEqual(await t.printing.warning.answer('ignore'), { ok: true });
  assert.deepEqual(t.sent(), [{ print: 'j8c03a5f1', warning: 'q5d0c3b7a91e2f486', answer: 'ignore' }]);
  // on its way: who pressed what, and nothing more to press
  assert.deepEqual([t.warning().lines, t.warning().buttons], [['You pressed Ignore and continue. Waiting for the printer.'], []]);
  assert.deepEqual(await t.printing.warning.answer('try_again'), { ok: false });
  assert.equal(t.sent().length, 1);
});

test('another user\'s answer names that user, and the same warning back again is said', async () => {
  const t = await setUp(CAMERA, { change: { answers: [], answer: { state: 'sent', answer: 'try_again', by: { name: 'Sam Rivera', you: false }, asked_at: '2026-11-28T18:04:12Z', error: null } } });
  assert.deepEqual(t.warning().lines, ['Sam Rivera pressed Try again. Waiting for the printer.']);
  await t.show(CAMERA, { id: 'q0000000000000001', again: true });
  assert.deepEqual(t.warning().lines, ['The same warning came back after the last answer.']);
  assert.deepEqual(labels(t.warning()), OPEN);
});

test('an answer the printer refused: its sentences, no buttons, and what to do at the printer', async () => {
  const t = await setUp('printer-warning-answer-refused.json');
  const w = t.warning();
  assert.deepEqual(w.note, { kind: 'warn', what: 'The printer did not accept the answer.', todo: 'Answer the warning on the printer\'s screen.' });
  assert.deepEqual(w.buttons, []);
  assert.match(t.card().waiting.todo, /^Fix the error showing on the printer's screen/);
});

test('a bed warning no picture can be taken for: no buttons, and why', async () => {
  const t = await setUp(BED_NO_CAMERA);
  assert.deepEqual([t.warning().buttons, t.warning().picture], [[], null]);
  assert.match(t.card().waiting.todo, /^This warning can be answered here only after a look at the build plate.*Fix the error/);
  assert.deepEqual(await t.printing.warning.answer('ignore'), { ok: false });
  // a page with no camera part, against a relay that has one: no buttons either
  await t.show(BED);
  assert.deepEqual([t.warning().buttons, t.warning().picture], [[], null]);
});

test('a bed warning: the buttons off until a picture of this pause is shown, then each after the question, sent with the picture and the user\'s word', async () => {
  const camera = fakeCamera();
  const t = await setUp(BED, { camera });
  assert.deepEqual(labels(t.warning()), OFF);
  assert.deepEqual(await t.printing.warning.answer('ignore'), { ok: false });
  assert.equal(t.warning().picture.label, 'Take a picture');
  const asked = t.printing.warning.takePicture();
  assert.deepEqual([t.warning().picture.label, t.warning().picture.disabled, labels(t.warning())], ['Taking a picture…', true, OFF]);
  camera.give({ ok: true, id: 'c1', url: 'blob:1', takenAt: Date.UTC(2026, 10, 28, 18, 5) });
  await asked;
  assert.deepEqual(camera.takes, ['p2179899153f1b1a3']);
  assert.deepEqual(t.warning().picture, { label: 'Take a new picture', disabled: false, shown: { url: 'blob:1', taken: 'Taken at 6:05 pm.' } });
  assert.deepEqual(labels(t.warning()), OPEN);
  for (const b of t.warning().buttons) assert.match(b.question, /^Did you look at the picture.*can damage the printer\.$/);
  await t.printing.warning.answer('try_again');
  assert.deepEqual(t.sent(), [{ print: 'j8c03a5f1', warning: 'q2b8f60d4c7a913e5', answer: 'try_again', picture: 'c1', bed_checked: true }]);
});

test('a picture does not serve the next pause, nor one the relay refused; a picture that failed says so', async () => {
  const camera = fakeCamera();
  const t = await setUp(BED, { camera });
  const take = async (result) => { const asked = t.printing.warning.takePicture(); camera.give(result); await asked; };
  const good = { ok: true, id: 'c1', url: 'blob:1', takenAt: 0 };
  await take(good);
  await t.show(BED, { id: 'q0000000000000002' });
  assert.deepEqual([t.warning().picture.shown, labels(t.warning())], [null, OFF]);
  await take(good);
  t.server.refuse('warning_answer', 'delivery.warning_needs_picture');
  await t.printing.warning.answer('ignore');
  assert.match(t.warning().note.what, /only after a look at a new picture/);
  assert.deepEqual([t.warning().picture.shown, labels(t.warning())], [null, OFF]);
  await take({ ok: false, report: { message: 'No picture came.', remedy: 'Try again.' } });
  assert.deepEqual([t.warning().note, labels(t.warning())], [{ kind: 'error', what: 'No picture came.', todo: 'Try again.' }, OFF]);
});

test('a warning gone before the press: the sentence stands a while on the card of the print going on', async () => {
  const t = await setUp(CAMERA);
  const going = file('printer-printing-yours.json');
  going.printer.current = { ...going.printer.current, sender: { name: 'Sam Rivera', you: false }, print: 'j8c03a5f1', delivery: 'j8c03a5f1' };
  t.server.refuse('warning_answer', 'delivery.warning_gone');
  t.server.setPrinter(going);
  await t.printing.warning.answer('ignore');
  await t.clock.advance(0);
  assert.equal(t.card().kind, 'printing');
  assert.equal(t.warning().note.what, 'The printer is no longer waiting on this warning.');
  await t.clock.advance(GONE_NOTE_MS);
  assert.equal(t.warning(), null);
});

test('the rate limit turns the buttons off for its wait; any other refusal is said and leaves them', async () => {
  const t = await setUp(CAMERA);
  t.server.refuse('warning_answer', 'delivery.rate_limited', { retryAfter: 7 });
  await t.printing.warning.answer('ignore');
  assert.deepEqual([t.warning().note.kind, labels(t.warning())], ['error', OFF]);
  await t.clock.advance(7000);
  assert.deepEqual([t.warning().note, labels(t.warning())], [null, OPEN]);
  t.server.refuse('warning_answer', 'front.bad_request');
  await t.printing.warning.answer('ignore');
  assert.deepEqual([t.warning().note.kind, labels(t.warning())], ['error', OPEN]);
});

test('the card draws the picture above the buttons, and Go back sends nothing', async () => {
  installDocument();
  const answered = [];
  const questions = [];
  let go = false;
  const camera = fakeCamera();
  const t = await setUp(BED, { camera });
  const asked = t.printing.warning.takePicture();
  camera.give({ ok: true, id: 'c1', url: 'blob:1', takenAt: 0 });
  await asked;
  const root = document.createElement('div');
  const printing = { model: t.printing.model, subscribe: t.printing.subscribe, warning: { answer: (kind) => { answered.push(kind); } } };
  createPrintCard(root, { printing, store: { subscribe() {} }, confirm: async (_anchor, spec) => { questions.push(spec); return go; } });
  const all = (node) => [node, ...(node.children ?? []).flatMap(all)];
  const nodes = all(root.querySelector('#send-live'));
  assert.deepEqual(nodes.filter((n) => n.tagName === 'IMG').map((n) => [n.src, n.alt]), [['blob:1', 'The build plate, from the printer\'s camera']]);
  const ignore = nodes.find((n) => n.dataset && n.dataset.answer === 'ignore');
  assert.ok(nodes.findIndex((n) => n.tagName === 'IMG') < nodes.indexOf(ignore));
  ignore.isConnected = false;
  ignore.click();
  await new Promise(setImmediate);
  assert.deepEqual(answered, []);
  go = true;
  ignore.click();
  await new Promise(setImmediate);
  assert.deepEqual(answered, ['ignore']);
  assert.deepEqual([questions[0].go, questions[0].keep], ['Ignore and continue', 'Go back']);
  assert.match(questions[0].question, /^Did you look at the picture/);
});
