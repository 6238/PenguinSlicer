// The camera's picture on the print card (print-picture.js, and its part of the card in printing.js and
// panel/print-card.js), against the fake front server's model of the relay and a fake camera.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createPrintCard } from '../src/panel/print-card.js';
import { CAMERA_LIGHT_OFF, CAMERA_NOT_THIS_BROWSER } from '../src/sentences/camera-sentences.js';
import { installDocument } from './fakes/dom.js';
import { BED, CAMERA, fakeCamera, file, labels, OPEN, setUp } from './print-card-fixtures.js';

const REFUSED = 'printer-warning-answer-refused.json';
const HAS_CAMERA = { can_ask: true, why: null };
const at = (t, ago = 0) => t.clock.now() - ago;
const picture = (t, fields = {}) => ({ ok: true, id: 'c1', url: 'blob:1', takenAt: at(t), light: 'turned_on', ...fields });
// The example's printer object, changed by `change(printer)`, shown to the page.
async function showing(t, example, change = () => {}) {
  const body = file(example);
  change(body.printer);
  t.server.setPrinter(body);
  await t.printerStatus.refresh();
  await t.clock.advance(0);
}

for (const [why, example, change] of [
  ['a warning with answers', CAMERA, () => {}],
  ['an answer on its way', CAMERA, (p) => Object.assign(p.current.pause_warning, { answers: [], answer: { state: 'sent', answer: 'ignore', by: { name: 'Sam Rivera', you: false }, asked_at: '2026-11-28T18:04:12Z', error: null } })],
  ['an answer the printer refused', REFUSED, () => {}],
  ['a warning only the printer\'s screen answers', CAMERA, (p) => { p.current.pause_warning = null; }],
  ['a pause with no message', CAMERA, (p) => { p.current.pause_warning = null; p.current.printer_fault = null; }],
  ['a print started at the printer', CAMERA, (p) => Object.assign(p.current, { from_penguinslicer: false, sender: null, delivery: null, description: null, print: 'w00000000000000a1', pause_warning: null })],
  ['a printer connector that needs a restart', CAMERA, (p) => { p.camera = { can_ask: false, why: 'connector_needs_restart' }; }],
]) {
  test(`a print that waits offers a picture: ${why}`, async () => {
    const t = await setUp(CAMERA);
    await showing(t, example, (p) => { p.camera = HAS_CAMERA; change(p); });
    assert.deepEqual([t.picture().take, t.picture().close], [{ label: 'Take a picture', disabled: false }, null]);
    await showing(t, example, (p) => { change(p); p.camera = null; });
    assert.equal(t.picture(), null, 'no camera PenguinSlicer can read');
  });
}

test('a print that goes on offers none, and keeps one already taken until it is closed', async () => {
  const camera = fakeCamera();
  const t = await setUp(BED, { camera });
  await t.take(picture(t));
  const goingOn = (p) => { p.camera = HAS_CAMERA; Object.assign(p.current, { print: 'j8c03a5f1', delivery: 'j8c03a5f1' }); p.current.sender = { name: 'Sam Rivera', you: false }; };
  await showing(t, 'printer-printing-yours.json', goingOn);
  assert.deepEqual([t.card().kind, t.picture().shown.id, t.picture().close], ['printing', 'c1', 'Close the camera']);
  t.printing.picture.close();
  assert.equal(t.picture(), null);
});

test('the picture shown stays, with its time, when the warning changes, when an answer goes and while a new one is taken', async () => {
  const camera = fakeCamera();
  const t = await setUp(BED, { camera });
  const { of } = t.picture();
  const asked = t.printing.picture.take(of);
  assert.deepEqual([t.picture().take, t.picture().close, labels(t.warning())], [{ label: 'Taking a picture…', disabled: true }, null, OPEN]);
  assert.deepEqual(await t.printing.picture.take(of), { ok: false }, 'one at a time');
  camera.give(picture(t));
  await asked;
  assert.deepEqual(camera.takes, ['p2179899153f1b1a3']);
  assert.deepEqual(t.picture(), { of, take: { label: 'Take a new picture', disabled: false }, close: 'Close the camera', shown: { id: 'c1', url: 'blob:1', taken: 'Taken at 8:00:00 pm', dark: null }, error: null });
  await t.show(BED, { id: 'q0000000000000002' });
  assert.equal(t.picture().shown.id, 'c1');
  await t.press('ignore');
  assert.deepEqual([t.warning().buttons, t.picture().shown.id], [[], 'c1']);
  await showing(t, 'printer-warning-failing.json');
  assert.deepEqual([t.picture().shown.id, labels(t.warning())], ['c1', [['Ignore and continue', false]]]);
  await t.clock.advance(65_000);
  assert.equal(t.picture().shown.taken, 'Taken at 8:00:00 pm, 1 min ago');
  const again = t.printing.picture.take(of);
  assert.deepEqual([t.picture().shown.id, t.picture().take.disabled], ['c1', true]);
  camera.give(picture(t, { id: 'c2', url: 'blob:2' }));
  await again;
  assert.equal(t.picture().shown.id, 'c2');
});

test('a picture is of its own print: another print\'s card starts without one, and a change of group drops it', async () => {
  const t = await setUp(BED);
  await t.take(picture(t));
  await showing(t, BED, (p) => Object.assign(p.current, { print: 'j00000002', delivery: 'j00000002' }));
  assert.equal(t.picture().shown, null);
  await showing(t, BED, (p) => { p.id = 'p0000000000000009'; });
  assert.equal(t.picture().shown, null, 'another printer');
  await showing(t, BED);
  assert.equal(t.picture().shown.id, 'c1');
  t.printing.picture.clear();
  assert.equal(t.picture().shown, null);
});

test('a picture on its way when it is put away is not shown', async () => {
  const camera = fakeCamera();
  const t = await setUp(BED, { camera });
  const asked = t.printing.picture.take(t.picture().of);
  t.printing.picture.clear();
  camera.give(picture(t));
  assert.deepEqual(await asked, { ok: false });
  assert.equal(t.picture().shown, null);
});

for (const [name, report, remedy = report.remedy] of [
  ['the camera was turned off since', file('printer-camera-off.json')],
  ['the camera sends no H.264', file('printer-picture-format.json')],
  ['the browser cannot show it', CAMERA_NOT_THIS_BROWSER],
  ['the printer connector got none', file('printer-picture-failed.json'), 'Take a new picture.']]) {
  test(`a picture that failed (${name}) says so, keeps the one before and leaves the buttons on`, async () => {
    const t = await setUp(BED);
    await t.take(picture(t));
    await t.take({ ok: false, report });
    const { shown, error, take, close } = t.picture();
    assert.deepEqual([shown.id, error, take.label, close, labels(t.warning())],
      ['c1', { kind: 'error', what: report.message, todo: remedy }, 'Take a new picture', 'Close the camera', OPEN]);
    assert.deepEqual(await t.press('ignore'), { ok: true });
  });
}

test('a picture taken without light is shown with that said, and one that can no longer be seen goes', async () => {
  const t = await setUp(BED);
  await t.take(picture(t, { light: 'off' }));
  assert.equal(t.picture().shown.dark, CAMERA_LIGHT_OFF);
  t.printing.picture.gone('c0');
  assert.equal(t.picture().shown.id, 'c1', 'another picture\'s going changes nothing');
  t.printing.picture.gone('c1');
  assert.deepEqual([t.picture().shown, t.picture().error.what, labels(t.warning())], [null, 'The picture arrived damaged.', OPEN]);
});

// ---- the card of a print that failed

const FAILED = 'printer-free-news-failed.json';
const mine = (p) => {
  p.camera = HAS_CAMERA;
  for (const e of [p.last_ending, p.last_print]) if (e) { e.delivery = 'j8c03a5f1'; e.sender = { name: 'Alex Chen', you: true }; }
};
const outcome = (t) => t.printing.model().outcome;
async function failed(change = () => {}) {
  const t = await setUp(BED);
  const example = file(FAILED).printer;
  t.clock.t = Date.parse(example.last_print.ended_at) + 60_000;
  await t.take(picture(t));
  await showing(t, FAILED, (p) => { mine(p); change(p); });
  return t;
}

test('the card of a failed print offers a picture and keeps the one taken while the print waited', async () => {
  const t = await failed();
  assert.equal(outcome(t).kind, 'failed');
  assert.deepEqual([outcome(t).picture.shown.id, outcome(t).picture.take.label], ['c1', 'Take a new picture']);
  t.printing.picture.close();
  assert.equal(outcome(t).picture.take.label, 'Take a picture');
});

for (const [why, change] of [
  ['with no camera PenguinSlicer can read', (p) => { p.camera = null; }],
  ['of another printer than the one chosen now', (p) => { p.id = 'p0000000000000009'; p.last_print = null; p.last_ending = null; }],
  ['once the printer has begun another print', (p) => { p.state = 'printing'; p.current = { ...file('printer-printing-anothers.json').printer.current }; }],
]) {
  test(`the card of a failed print offers none ${why}`, async () => {
    const t = await failed();
    t.printing.picture.close();
    await showing(t, FAILED, (p) => { mine(p); change(p); });
    assert.equal(outcome(t).kind, 'failed');
    assert.equal(outcome(t).picture, null);
  });
}

test('the card of a finished or stopped print offers none', async () => {
  for (const ended of ['done', 'stopped']) {
    const t = await failed((p) => { for (const e of [p.last_ending, p.last_print]) if (e) Object.assign(e, { ended, error: null, printer_fault: null }); });
    assert.deepEqual([outcome(t).kind, outcome(t).picture], [ended, null]);
  }
});

// ---- as the card draws it

const all = (node) => [node, ...(node.children ?? []).flatMap(all)];
const buttons = (box) => all(box).filter((n) => n.tagName === 'BUTTON').map((n) => n.textContent);
function drawn(t) {
  installDocument();
  const root = document.createElement('div');
  createPrintCard(root, { printing: t.printing, store: { subscribe() {} }, confirm: null });
  return { live: root.querySelector('#send-live'), ended: root.querySelector('#send-ended') };
}

test('one button takes a picture, beside the answers; its line grows older with the card left standing', async () => {
  const t = await setUp(BED);
  const { live } = drawn(t);
  assert.deepEqual(buttons(live), ['Take a picture', 'Try again', 'Ignore and continue', 'Stop print']);
  await t.take(picture(t));
  assert.deepEqual(buttons(live), ['Take a new picture', 'Close the camera', 'Try again', 'Ignore and continue', 'Stop print']);
  const card = live.children[0];
  const taken = () => all(live).find((n) => n.className === 'camera-taken').textContent;
  assert.equal(taken(), 'Taken at 8:00:00 pm');
  await t.clock.advance(130_000);
  assert.equal(taken(), 'Taken at 8:00:00 pm, 2 min ago');
  assert.equal(live.children[0], card);
  all(live).find((n) => n.textContent === 'Close the camera').click();
  assert.deepEqual(buttons(live), ['Take a picture', 'Try again', 'Ignore and continue', 'Stop print']);
});

test('a warning nobody can answer from here still has the button, alone', async () => {
  const t = await setUp(BED);
  const { live } = drawn(t);
  await showing(t, BED, (p) => { p.current.pause_warning = null; });
  assert.deepEqual(buttons(live), ['Take a picture', 'Stop print']);
});

test('the card of a failed print draws the button and the picture', async () => {
  const t = await failed();
  const { ended } = drawn(t);
  assert.deepEqual(all(ended).filter((n) => n.tagName === 'IMG').map((n) => n.src), ['blob:1']);
  assert.deepEqual(buttons(ended), ['Take a new picture', 'Close the camera']);
});
