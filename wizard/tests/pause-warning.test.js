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
import { CAMERA_LIGHT_OFF, CAMERA_LOOK, CAMERA_NOT_THIS_BROWSER } from '../src/sentences/camera-sentences.js';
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

async function setUp(example, { camera = fakeCamera(), change = {} } = {}) {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  const store = createStore();
  store.set({ group: '61a9c0d2e4b7f80012345678', groups: file('me.json').groups, step: 'send' });
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const printerStatus = createPrinterStatus({ api, clock, store });
  const slicing = { model: () => ({ kind: 'none' }), subscribe: () => () => {} };
  const printing = createPrinting({
    api, clock, store, slicing, printerStatus, panel: { dropNotice() {}, notify() {} }, offsetMin: 0, random: () => 0.5,
    takePicture: camera.takePicture,
  });
  const t = {
    clock, server, printing, printerStatus,
    card: () => printing.model().card,
    warning: () => printing.model().card.warning,
    // a press of the button as the card draws it now
    press(kind) {
      const w = t.warning();
      return printing.warning.answer(kind, { warning: w && w.warning, picture: w && w.picture && w.picture.shown ? w.picture.shown.id : null });
    },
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
  assert.deepEqual(await t.press('ignore'), { ok: true });
  assert.deepEqual(t.sent(), [{ print: 'j8c03a5f1', warning: 'q5d0c3b7a91e2f486', answer: 'ignore' }]);
  // on its way: who pressed what, and nothing more to press
  assert.deepEqual([t.warning().lines, t.warning().buttons], [['You pressed Ignore and continue. Waiting for the printer.'], []]);
  assert.deepEqual(await t.press('try_again'), { ok: false });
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
  assert.deepEqual(await t.press('ignore'), { ok: false });
});

test('a bed warning: the buttons off until a picture of this pause is shown, then each after the question, sent with the picture and the user\'s word', async () => {
  const camera = fakeCamera();
  const t = await setUp(BED, { camera });
  assert.deepEqual(labels(t.warning()), OFF);
  assert.deepEqual(await t.press('ignore'), { ok: false });
  assert.equal(t.warning().picture.label, 'Take a picture');
  const asked = t.printing.warning.takePicture();
  assert.deepEqual([t.warning().picture.label, t.warning().picture.disabled, labels(t.warning())], ['Taking a picture…', true, OFF]);
  camera.give({ ok: true, id: 'c1', url: 'blob:1', takenAt: Date.UTC(2026, 10, 28, 18, 5), light: 'turned_on' });
  await asked;
  assert.deepEqual(camera.takes, ['p2179899153f1b1a3']);
  assert.deepEqual(t.warning().picture, { label: 'Take a new picture', disabled: false, shown: { id: 'c1', url: 'blob:1', taken: 'Taken at 6:05:00 pm', dark: null, look: CAMERA_LOOK } });
  assert.deepEqual(labels(t.warning()), OPEN);
  for (const b of t.warning().buttons) assert.match(b.question, /^Did you look at the picture.*can damage the printer\.$/);
  await t.press('try_again');
  assert.deepEqual(t.sent(), [{ print: 'j8c03a5f1', warning: 'q2b8f60d4c7a913e5', answer: 'try_again', picture: 'c1', bed_checked: true }]);
});

test('a picture does not serve the next pause, nor one the relay refused; a picture that failed says so', async () => {
  const camera = fakeCamera();
  const t = await setUp(BED, { camera });
  const take = async (result) => { const asked = t.printing.warning.takePicture(); camera.give(result); await asked; };
  const good = { ok: true, id: 'c1', url: 'blob:1', takenAt: 0, light: 'as_it_was' };
  await take(good);
  await t.show(BED, { id: 'q0000000000000002' });
  assert.deepEqual([t.warning().picture.shown, labels(t.warning())], [null, OFF]);
  await take(good);
  t.server.refuse('warning_answer', 'delivery.warning_needs_picture');
  await t.press('ignore');
  assert.match(t.warning().note.what, /only after a look at a new picture/);
  assert.deepEqual([t.warning().picture.shown, labels(t.warning())], [null, OFF]);
});

const AT_THE_PRINTER = 'Or check the build plate yourself, then answer on the printer\'s screen.';
for (const [name, report, remedy = report.remedy] of [
  ['the camera was turned off since', file('printer-camera-off.json')],
  ['the camera sends no H.264', file('printer-picture-format.json')],
  ['the browser cannot show it', CAMERA_NOT_THIS_BROWSER],
  ['the printer connector got none', file('printer-picture-failed.json'), 'Take a new picture.']]) {
  test(`a bed warning without a picture (${name}) stays unanswered here, and the printer's screen is named`, async () => {
    const camera = fakeCamera();
    const t = await setUp(BED, { camera });
    const asked = t.printing.warning.takePicture();
    camera.give({ ok: false, report });
    await asked;
    assert.deepEqual(t.warning().note, { kind: 'error', what: report.message, todo: `${remedy} ${AT_THE_PRINTER}` });
    assert.deepEqual([t.warning().picture, labels(t.warning())], [{ label: 'Take a new picture', disabled: false, shown: null }, OFF]);
    assert.deepEqual(await t.press('ignore'), { ok: false });
    assert.deepEqual(t.sent(), []);
  });
}

test('a picture taken without light is shown and does not open a bed warning\'s buttons; a camera warning keeps its own', async () => {
  const dark = { ok: true, id: 'c1', url: 'blob:1', takenAt: 0, light: 'off' };
  const camera = fakeCamera();
  const t = await setUp(BED, { camera });
  const take = async () => { const asked = t.printing.warning.takePicture(); camera.give(dark); await asked; };
  await take();
  assert.equal(t.warning().picture.shown.url, 'blob:1');
  assert.deepEqual([t.warning().note, labels(t.warning())], [{ kind: 'warn', what: CAMERA_LIGHT_OFF, todo: `Take a new picture. ${AT_THE_PRINTER}` }, OFF]);
  assert.deepEqual(await t.press('ignore'), { ok: false });
  assert.deepEqual(t.sent(), []);
  await t.show(CAMERA, { picture: 'offered' });
  await take();
  assert.deepEqual([t.warning().picture.shown.dark, t.warning().note, labels(t.warning())], [CAMERA_LIGHT_OFF, null, OPEN]);
});

test('a warning gone before the press: the sentence stands a while on the card of the print going on', async () => {
  const t = await setUp(CAMERA);
  const going = file('printer-printing-yours.json');
  going.printer.current = { ...going.printer.current, sender: { name: 'Sam Rivera', you: false }, print: 'j8c03a5f1', delivery: 'j8c03a5f1' };
  t.server.refuse('warning_answer', 'delivery.warning_gone');
  t.server.setPrinter(going);
  await t.press('ignore');
  await t.clock.advance(0);
  assert.equal(t.card().kind, 'printing');
  assert.equal(t.warning().note.what, 'The printer is no longer waiting on this warning.');
  await t.clock.advance(GONE_NOTE_MS);
  assert.equal(t.warning(), null);
});

test('the rate limit turns the buttons off for its wait; any other refusal is said and leaves them', async () => {
  const t = await setUp(CAMERA);
  t.server.refuse('warning_answer', 'delivery.rate_limited', { retryAfter: 7 });
  await t.press('ignore');
  assert.deepEqual([t.warning().note.kind, labels(t.warning())], ['error', OFF]);
  await t.clock.advance(7000);
  assert.deepEqual([t.warning().note, labels(t.warning())], [null, OPEN]);
  t.server.refuse('warning_answer', 'front.bad_request');
  await t.press('ignore');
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
  camera.give({ ok: true, id: 'c1', url: 'blob:1', takenAt: 0, light: 'as_it_was' });
  await asked;
  const root = document.createElement('div');
  const printing = { model: t.printing.model, subscribe: t.printing.subscribe, warning: { answer: (kind, about) => { answered.push([kind, about]); } } };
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
  assert.deepEqual(answered, [['ignore', { warning: 'q2b8f60d4c7a913e5', picture: 'c1' }]]);
  assert.deepEqual([questions[0].go, questions[0].keep], ['Ignore and continue', 'Go back']);
  assert.match(questions[0].question, /^Did you look at the picture/);
});

test('a picture that can no longer be seen turns the buttons off, and an answer about it is not sent', async () => {
  const camera = fakeCamera();
  const t = await setUp(BED, { camera });
  const asked = t.printing.warning.takePicture();
  camera.give({ ok: true, id: 'c1', url: 'blob:1', takenAt: 0, light: 'as_it_was' });
  await asked;
  const about = { warning: t.warning().warning, picture: 'c1' };
  t.printing.warning.pictureGone('c0');
  assert.deepEqual(labels(t.warning()), OPEN, 'another picture\'s going changes nothing');
  t.printing.warning.pictureGone('c1');
  assert.deepEqual([t.warning().picture.shown, labels(t.warning())], [null, OFF]);
  assert.equal(t.warning().note.what, 'The picture arrived damaged.');
  assert.deepEqual(await t.printing.warning.answer('ignore', about), { ok: false });
  assert.deepEqual(t.sent(), []);
});

test('a question confirmed after the printer moved on to another warning answers neither', async () => {
  const t = await setUp(CAMERA);
  const about = { warning: t.warning().warning, picture: null };
  await t.show(CAMERA, { id: 'q0000000000000009' });
  assert.deepEqual(await t.printing.warning.answer('ignore', about), { ok: false });
  assert.deepEqual(t.sent(), []);
});

test('a question confirmed after another picture came answers nothing: the user looked at the first', async () => {
  const camera = fakeCamera();
  const t = await setUp(BED, { camera });
  const take = async (id) => { const asked = t.printing.warning.takePicture(); camera.give({ ok: true, id, url: `blob:${id}`, takenAt: 0, light: 'as_it_was' }); await asked; };
  await take('c1');
  const about = { warning: t.warning().warning, picture: 'c1' };
  await take('c2');
  assert.deepEqual(await t.printing.warning.answer('ignore', about), { ok: false });
  assert.deepEqual(t.sent(), []);
});
