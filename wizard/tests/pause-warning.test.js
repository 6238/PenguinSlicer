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
import { CAMERA_LIGHT_OFF, CAMERA_NOT_THIS_BROWSER } from '../src/sentences/camera-sentences.js';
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
      return printing.warning.answer(kind, { warning: w && w.warning });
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

const BED_ASKED = (rest = '') => `Is the build plate in place and clear? ${rest}If something is on the build plate, or the build plate is missing, wrong or out of place, the print can damage the printer.`;

for (const [name, example, offered] of [['a camera to look with', BED, 'Take a picture'], ['none', BED_NO_CAMERA, null]]) {
  test(`a bed warning with ${name}: both buttons on with no picture taken, each after a question that speaks of none`, async () => {
    const t = await setUp(example);
    assert.equal(t.warning().picture && t.warning().picture.label, offered);
    assert.deepEqual(labels(t.warning()), OPEN);
    assert.deepEqual(t.warning().buttons.map((b) => b.question), [BED_ASKED('The printer may start printing. '), BED_ASKED()]);
    assert.equal(t.card().waiting.todo, 'Check that the build plate is in place and clear before you answer.');
    await t.press('try_again');
    assert.deepEqual(t.sent(), [{ print: 'j8c03a5f1', warning: 'q2b8f60d4c7a913e5', answer: 'try_again' }]);
  });
}

test('a print that seems to be failing: Ignore and continue alone, after a question that fits it, with a picture offered', async () => {
  const t = await setUp('printer-warning-failing.json');
  assert.deepEqual(labels(t.warning()), [['Ignore and continue', false]]);
  assert.equal(t.warning().buttons[0].question, 'Ignore this warning and go on with the print? If the print is failing, going on wastes filament, and loose plastic can damage the printer.');
  assert.equal(t.warning().picture.label, 'Take a picture');
  assert.equal(t.card().waiting.todo, 'To go on with the print as it is, press Ignore and continue.');
  assert.deepEqual(await t.press('try_again'), { ok: false });
  await t.press('ignore');
  assert.deepEqual(t.sent(), [{ print: 'j8c03a5f1', warning: 'q7c4e19a05b3d8f62', answer: 'ignore' }]);
});

test('a picture stands beside its own pause only, and the buttons are on while it is taken, once it is there and after', async () => {
  const camera = fakeCamera();
  const t = await setUp(BED, { camera });
  const asked = t.printing.warning.takePicture();
  assert.deepEqual([t.warning().picture.label, t.warning().picture.disabled, labels(t.warning())], ['Taking a picture…', true, OPEN]);
  camera.give({ ok: true, id: 'c1', url: 'blob:1', takenAt: Date.UTC(2026, 10, 28, 18, 5), light: 'turned_on' });
  await asked;
  assert.deepEqual(camera.takes, ['p2179899153f1b1a3']);
  assert.deepEqual(t.warning().picture, { label: 'Take a new picture', disabled: false, shown: { id: 'c1', url: 'blob:1', taken: 'Taken at 6:05:00 pm', dark: null }, error: null });
  assert.deepEqual(labels(t.warning()), OPEN);
  await t.show(BED, { id: 'q0000000000000002' });
  assert.deepEqual([t.warning().picture.shown, labels(t.warning())], [null, OPEN]);
});

for (const [name, report, remedy = report.remedy] of [
  ['the camera was turned off since', file('printer-camera-off.json')],
  ['the camera sends no H.264', file('printer-picture-format.json')],
  ['the browser cannot show it', CAMERA_NOT_THIS_BROWSER],
  ['the printer connector got none', file('printer-picture-failed.json'), 'Take a new picture.']]) {
  test(`a picture that failed (${name}) says so and leaves the buttons on`, async () => {
    const camera = fakeCamera();
    const t = await setUp(BED, { camera });
    const asked = t.printing.warning.takePicture();
    camera.give({ ok: false, report });
    await asked;
    const error = { kind: 'error', what: report.message, todo: remedy };
    assert.deepEqual([t.warning().picture, labels(t.warning())], [{ label: 'Take a new picture', disabled: false, shown: null, error }, OPEN]);
    assert.deepEqual(await t.press('ignore'), { ok: true });
  });
}

for (const example of [BED, CAMERA]) {
  test(`a picture taken without light is shown with that said, and leaves the buttons on (${example})`, async () => {
    const camera = fakeCamera();
    const t = await setUp(example, { camera, change: { picture: 'offered' } });
    const asked = t.printing.warning.takePicture();
    camera.give({ ok: true, id: 'c1', url: 'blob:1', takenAt: 0, light: 'off' });
    await asked;
    assert.deepEqual([t.warning().picture.shown.url, t.warning().picture.shown.dark, t.warning().note, labels(t.warning())], ['blob:1', CAMERA_LIGHT_OFF, null, OPEN]);
  });
}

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

test('a picture changes nothing that is said of an answer, nor the wait of a rate limit', async () => {
  const camera = fakeCamera();
  const lapsed = { state: 'lapsed', answer: 'ignore', by: { name: 'Sam Rivera', you: false }, asked_at: '2026-11-28T18:04:12Z', error: { message: 'The answer did not reach the printer.', remedy: 'Answer again.' } };
  const t = await setUp(BED, { camera, change: { answer: lapsed } });
  const fail = async () => {
    const asked = t.printing.warning.takePicture();
    camera.give({ ok: false, report: file('printer-picture-failed.json') });
    await asked;
  };
  await fail();
  assert.equal(t.warning().note.what, 'The answer did not reach the printer.');
  assert.ok(t.warning().picture.error);
  t.server.refuse('warning_answer', 'delivery.rate_limited', { retryAfter: 7 });
  await t.press('ignore');
  const { note } = t.warning();
  await fail();
  assert.deepEqual([t.warning().note, labels(t.warning())], [note, OFF]);
  await t.clock.advance(7000);
  assert.deepEqual(labels(t.warning()), OPEN);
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
  assert.deepEqual(answered, [['ignore', { warning: 'q2b8f60d4c7a913e5' }]]);
  assert.deepEqual([questions[0].go, questions[0].keep], ['Ignore and continue', 'Go back']);
  assert.equal(questions[0].question, BED_ASKED());
});

test('a picture that can no longer be seen goes, which the card says, and the buttons stay on', async () => {
  const camera = fakeCamera();
  const t = await setUp(BED, { camera });
  const asked = t.printing.warning.takePicture();
  camera.give({ ok: true, id: 'c1', url: 'blob:1', takenAt: 0, light: 'as_it_was' });
  await asked;
  t.printing.warning.pictureGone('c0');
  assert.equal(t.warning().picture.shown.id, 'c1', 'another picture\'s going changes nothing');
  t.printing.warning.pictureGone('c1');
  assert.deepEqual([t.warning().picture.shown, labels(t.warning())], [null, OPEN]);
  assert.equal(t.warning().picture.error.what, 'The picture arrived damaged.');
});

test('a question confirmed after the printer moved on to another warning answers neither', async () => {
  const t = await setUp(CAMERA);
  const about = { warning: t.warning().warning };
  await t.show(CAMERA, { id: 'q0000000000000009' });
  assert.deepEqual(await t.printing.warning.answer('ignore', about), { ok: false });
  assert.deepEqual(t.sent(), []);
});
