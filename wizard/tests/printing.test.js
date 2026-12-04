// After Send, a print that has gone quiet, and the last-print note (wizard/README-details.md, "By
// phase", phase 5 items 6, 7 and 8; "After Send", "A print that has gone quiet", "The user's last
// print", "When a user comes back"): the print card of the user's own plate on its track, each of
// printer delivery's stages under its word, the figures, Cancel sending and each of its answers,
// waiting for a person, failed and finished, Send again while the sliced file is kept; a report
// gone quiet, Stop following and each of its answers; the last-print note, its 12 hours and the
// next send; and the user's live delivery job and last print found through GET /api/printer/mine.
// The fake front server is the Node fake with its printer's model, on the fake clock. The card
// drawn is in tests_browser/test_print_card.py.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { LAST_PRINT_NOTE_H } from '../src/page-constants.js';
import { createPrinterStatus } from '../src/printer.js';
import { detailsOf, iconOf, stopFollowingOf } from '../src/printer-model.js';
import * as T from '../src/printer-sentences.js';
import { createPrinting, printCard, trackOf } from '../src/printing.js';
import { createSending } from '../src/sending.js';
import { createStore } from '../src/state.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer, errorReport, example, steps } from './fakes/front_server.js';

const file = (name) => example(`wizard-front/${name}`);
const GROUP = '61a9c0d2e4b7f80012345678';
const OTHER_GROUP = '61a9c0d2e4b7f800aaaaaaaa';
const SLICE = '5e2b8c19';
const ID = 'j5b20e7c4';
const EVENTS = `/api/printer/deliveries/${ID}/events`;
const UTC = 0;
const ACCEPTED = file('printer-send-accepted.json').delivery;
const PRINTING = file('printer-delivery-printing.json').progress;
const report = (sequence, fields = {}) => ({ ...PRINTING, job: ID, sequence, ...fields });
const stage = (sequence, name, fields = {}) => report(sequence, {
  stage: name, stage_label: `label of ${name}`, percent: undefined, layer: undefined, total_layers: undefined,
  remaining_min: undefined, expected_s: undefined, fraction: undefined, printer_stage: undefined, printer_stage_label: undefined, ...fields,
});
const KEPT = { slice: SLICE, expires_at: '2026-11-28T22:00:00Z', expires_in_s: 7200 };
const doneReport = (sequence) => ({ ...file('printer-delivery-done.json').progress, job: ID, sequence, sliced_file_kept: KEPT });
const failedReport = (sequence, fields = {}) => ({
  ...report(sequence), state: 'failed', layer: 51, total_layers: 134, percent: 38, remaining_min: undefined,
  error: errorReport('delivery.print_failed', {
    message: 'The print stopped at layer 51 of 134 (38%): the printer reported a filament tangle or a clogged nozzle.',
    remedy: 'Clear the plate and check the filament path at the printer, then send the plate again from here. The sliced file is still here.',
    retryable: true,
  }),
  sliced_file_kept: KEPT,
  ...fields,
});
const yours = (fields = {}) => {
  const p = file('printer-printing-yours.json').printer;
  return { printer: { ...p, ...fields, current: { ...p.current, delivery: ID, ...(fields.current || {}) } } };
};

function fakeSlicing(slice = SLICE) {
  const listeners = new Set();
  const calls = [];
  let m = { kind: 'done', slice, body: { instances: [{}, {}], parts: {} }, details: {} };
  return {
    calls,
    model: () => m,
    set(next) { m = next; for (const l of [...listeners]) l(); },
    subscribe(l) { listeners.add(l); return () => listeners.delete(l); },
    expire(r, s) { calls.push(['expire', r ? r.code : null, s]); },
    hold(s) { calls.push(['hold', s]); },
    kept(s, kept) { calls.push(['kept', s, kept]); },
    sliceAgain() { calls.push(['sliceAgain']); return Promise.resolve(); },
    cameBack: () => Promise.resolve(),
  };
}

function fakePanel() {
  const notices = [];
  const went = [];
  return {
    notices,
    went,
    notify(n) { const at = notices.findIndex((x) => x.key === n.key); if (at >= 0) notices.splice(at, 1); notices.push(n); },
    dropNotice(key) { const at = notices.findIndex((x) => x.key === key); if (at >= 0) notices.splice(at, 1); },
    goTo(step) { went.push(step); },
  };
}

async function setUp({ printer = 'printer-free.json', start = true } = {}) {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  server.setPrinter(file(printer));
  const store = createStore();
  store.set({ group: GROUP, groups: file('me.json').groups, step: 'send', plate: { filament: 'PETG' } });
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const printerStatus = createPrinterStatus({ api, clock, store });
  const slicing = fakeSlicing();
  const panel = fakePanel();
  const printing = createPrinting({ api, clock, store, slicing, printerStatus, panel, offsetMin: UTC, random: () => 0.5 });
  const sending = createSending({ api, clock, store, slicing, printerStatus, printing, offsetMin: UTC });
  if (start) printerStatus.start();
  await clock.advance(0);
  return { clock, server, store, api, printerStatus, slicing, panel, printing, sending };
}

// Sends the plate and lets the delivery job's stream open.
async function sent(t) {
  const outcome = await t.sending.send();
  assert.equal(outcome.ok, true);
  await t.clock.advance(0);
  return outcome;
}
const card = (t) => t.printing.model().card;
const feed = async (t, r) => { t.server.feedDelivery(ID, r); await t.clock.advance(0); };

// ---- the track

test('each of printer delivery\'s nine stages stands under its word of the track', () => {
  for (const name of ['waiting_for_connector', 'waiting_for_printer', 'waiting_for_earlier_print', 'downloading', 'uploading']) {
    assert.deepEqual(trackOf({ state: 'running', stage: name }), { at: 0, mark: 'now' }, name);
  }
  assert.deepEqual(trackOf({ state: 'queued', stage: 'waiting_for_connector' }), { at: 0, mark: 'now' });
  assert.deepEqual(trackOf({ state: 'running', stage: 'starting' }), { at: 1, mark: 'now' });
  assert.deepEqual(trackOf({ state: 'running', stage: 'start_not_shown' }), { at: 1, mark: 'now' });
  assert.deepEqual(trackOf({ state: 'running', stage: 'printing', printer_stage: 'heating_bed' }), { at: 2, mark: 'now' });
  assert.deepEqual(trackOf({ state: 'running', stage: 'printing', printer_stage: 'heating_nozzle' }), { at: 2, mark: 'now' });
  assert.deepEqual(trackOf({ state: 'running', stage: 'printing', printer_stage: 'printing' }), { at: 3, mark: 'now' });
  // `printing` from the connector's acknowledgment of the start, before the printer's own report
  // (no printer_stage and no percent): still under Starting, never Heating lit as done before
  // the printer has heated; the printer's first word takes it on
  assert.deepEqual(trackOf({ state: 'running', stage: 'printing' }), { at: 1, mark: 'now' });
  assert.deepEqual(trackOf({ state: 'running', stage: 'printing', printer_stage: null, percent: null }), { at: 1, mark: 'now' });
  assert.deepEqual(trackOf({ state: 'running', stage: 'printing', percent: 0 }), { at: 3, mark: 'now' });
  assert.deepEqual(trackOf({ state: 'running', stage: 'waiting_for_person' }), { at: 3, mark: 'wait' });
  assert.deepEqual(trackOf({ state: 'done', stage: 'printing' }), { at: 4, mark: 'done' });
  assert.deepEqual(trackOf({ state: 'failed', stage: 'printing' }), { at: 3, mark: 'bad' });
  assert.deepEqual(trackOf({ state: 'failed', stage: 'uploading' }), { at: 0, mark: 'bad' });
  // a stage the page does not know stands under Sending, shown by its stage_label alone
  assert.deepEqual(trackOf({ state: 'running', stage: 'a_new_stage' }), { at: 0, mark: 'now' });
});

test('the start acknowledged before the printer reports it: Starting the print, Sending…, no "Printing" under the track', () => {
  const r = stage(40, 'printing', { stage_label: 'Printing' });
  const c = printCard({ id: ID, report: r, arrivedAt: 0, sentAt: null, endedAt: null, busy: null, limited: false, cancelGone: false, refusal: null, instances: 2 }, { name: 'Shop H2S', offsetMin: UTC });
  assert.equal(c.kind, 'starting');
  assert.equal(c.head, T.CARD_HEAD.starting);
  assert.equal(c.stage, null);
  assert.deepEqual(c.track.map((s) => s.state), ['done', 'now', '', '', '']);
});

test('a `printing` with none of the printer\'s word after the card has shown the printer\'s word (the first report after a restart of the front server) stays where the printer last put it', () => {
  // the place the printer's word last gave is passed as `printerAt`
  assert.deepEqual(trackOf({ state: 'running', stage: 'printing' }, 3), { at: 3, mark: 'now' });
  assert.deepEqual(trackOf({ state: 'running', stage: 'printing' }, 2), { at: 2, mark: 'now' });
  assert.deepEqual(trackOf({ state: 'running', stage: 'printing' }, null), { at: 1, mark: 'now' });
  // the printer's own word always leads, even back to Heating (a printer that heats again)
  assert.deepEqual(trackOf({ state: 'running', stage: 'printing', printer_stage: 'heating_nozzle' }, 3), { at: 2, mark: 'now' });
});

test('the front server restarted during a print: its first report, with none of the printer\'s figures, keeps the card on Printing with its last figures and the button on Printing…, never back to Starting', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(11, { printer_stage: 'heating_bed', printer_stage_label: 'Heating the bed', percent: 0, layer: 0 }));
  // (each move of the clock shorter than the stream's silence, so that the stream stays open)
  await t.clock.advance(40_000);
  await feed(t, report(57));
  assert.equal(card(t).kind, 'printing');
  const before = card(t);
  // the figures arrived at 8:00:40 pm with 33 minutes left: expected finish 8:33 pm
  assert.deepEqual(before.cells.find((x) => x[1] === 'expected finish'), ['8:33 pm', 'expected finish']);
  // the restart comes after the last figures, across a minute: the expected finish stays as of
  // their arrival, never moved on by the time between them and the restart
  await t.clock.advance(30_000);
  // the relay's report rebuilt from its record: `printing`, no printer_stage, no percent
  t.server.restart({ sequence: 50 });
  await t.clock.advance(0);
  assert.equal(t.server.made('GET', EVENTS).length, 2, 'the stream reopened');
  assert.equal(t.server.printer.deliveries.get(ID).report.printer_stage, undefined);
  assert.equal(t.server.printer.deliveries.get(ID).report.percent, undefined);
  const c = card(t);
  assert.equal(c.kind, 'printing');
  assert.equal(c.head, 'Printing');
  assert.equal(c.track[3].state, 'now');
  assert.equal(c.pct, '38%', 'the last figures kept');
  assert.equal(c.bar, 0.38);
  assert.deepEqual(c.cells, before.cells, 'layer, time left, expected finish (as of the figures\' arrival) and sent at, as before');
  assert.deepEqual(c.cells.find((x) => x[1] === 'expected finish'), ['8:33 pm', 'expected finish'], 'never 8:34 pm, the restart\'s moment (8:01:10 pm) plus 33 minutes');
  assert.equal(c.stale, null);
  assert.equal(t.sending.model().button.label, 'Printing…');
  // the connector's next sync brings the figures, which replace the kept ones
  await feed(t, report(51, { percent: 40, layer: 80, remaining_min: 30 }));
  assert.equal(card(t).pct, '40%');
  assert.deepEqual(card(t).cells.find((x) => x[1] === 'layer'), ['80 of 200', 'layer']);
});

test('the figures kept through a restart are the last the printer gave: a card that has shown only Heating keeps Heating and no percent; one never given figures shows none', async () => {
  let t = await setUp();
  await sent(t);
  await feed(t, report(11, { printer_stage: 'heating_bed', printer_stage_label: 'Heating the bed', percent: 0, layer: 0, total_layers: 200, remaining_min: 40 }));
  t.server.restart({ sequence: 5 });
  await t.clock.advance(0);
  let c = card(t);
  assert.equal(c.kind, 'heating');
  assert.equal(c.pct, '');
  assert.deepEqual(c.cells.find((x) => x[1] === 'time left'), ['40 min', 'time left']);
  // kept from a print waiting for a person: only its figures, never the printer's words of a pause as news
  t = await setUp();
  await sent(t);
  await feed(t, report(60, { stage: 'waiting_for_person', stage_label: 'The printer is waiting for someone', printer_stage: 'paused_filament_runout', printer_stage_label: 'Paused: the filament ran out', waiting_label: 'Filament ran out', at_the_printer: 'Load new filament.' }));
  t.server.restart({ sequence: 5 });
  await t.clock.advance(0);
  c = card(t);
  assert.equal(c.kind, 'printing');
  assert.equal(c.pct, '38%');
  assert.equal(c.stage, null);
  assert.equal(c.waiting, null);
  // the connector's acknowledgment of the start, before the printer's first report: nothing to keep
  t = await setUp();
  await sent(t);
  await feed(t, stage(12, 'printing', { stage_label: 'Printing' }));
  c = card(t);
  assert.equal(c.kind, 'starting');
  assert.equal(c.pct, '');
  assert.deepEqual(c.cells.map((x) => x[1]), ['sent at']);
});

test('figures kept from a print that had gone quiet are as of its last news: the expected finish after a restart is reckoned from then, never from their arrival', async () => {
  const t = await setUp();
  await sent(t);
  // at 8:00 pm a report gone quiet for 5 minutes: its figures are as of 7:55 pm, 33 minutes left
  await feed(t, report(57, { stale: true, stale_age_s: 300 }));
  assert.deepEqual(card(t).cells.find((x) => x[1] === 'expected finish'), ['8:28 pm', 'expected finish']);
  await t.clock.advance(30_000);
  t.server.restart({ sequence: 50 });
  await t.clock.advance(0);
  const c = card(t);
  assert.equal(c.pct, '38%');
  assert.deepEqual(c.cells.find((x) => x[1] === 'expected finish'), ['8:28 pm', 'expected finish'], 'never 8:33 pm, the quiet report\'s arrival plus 33 minutes');
});

test('the quiet line over kept figures names the moment they are as of: "these figures are from then" stays true', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(57));
  await t.clock.advance(40_000);
  t.server.restart({ sequence: 50 });
  await t.clock.advance(0);
  // at 8:01:20 pm a report gone quiet for 10 s, its last news at 8:01:10 pm: the figures shown are
  // still the 8:00 pm ones
  await t.clock.advance(40_000);
  await feed(t, stage(51, 'printing', { stage_label: 'Printing', stale: true, stale_age_s: 10 }));
  const c = card(t);
  assert.equal(c.pct, '38%');
  assert.equal(c.stale, 'No news from Shop H2S since 8:00 pm. The print may still be running; these figures are from then.');
  assert.deepEqual(c.cells.find((x) => x[1] === 'expected finish'), ['8:33 pm', 'expected finish']);
});

test('the wait after a fetch made again is as before any upload: the earlier upload\'s full bar is not kept once a fetch begins', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, stage(6, 'uploading', { stage_label: 'Sending the file to the printer', bytes_sent: 9437184, bytes_total: 9437184 }));
  await feed(t, stage(7, 'downloading', { stage_label: 'Fetching the file' }));
  await feed(t, stage(8, 'waiting_for_printer', { stage_label: 'Waiting for the printer to answer' }));
  const c = card(t);
  assert.equal(c.pct, '');
  assert.equal(c.bar, 0);
  assert.equal(c.stage, 'Waiting for the printer to answer');
});

test('the kept figures are never another report\'s: a report that carries the printer\'s own figures shows those, and a final report its own', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(57));
  await feed(t, report(58, { percent: 0, layer: undefined, total_layers: undefined, remaining_min: undefined }));
  assert.equal(card(t).pct, '0%');
  assert.deepEqual(card(t).cells.map((x) => x[1]), ['sent at'], 'no layer or time the report does not carry');
  await feed(t, failedReport(60, { layer: undefined, total_layers: undefined, percent: undefined }));
  assert.equal(card(t).kind, 'failed');
  assert.equal(card(t).cells.find((x) => x[1] === 'layer reached'), undefined);
});

test('the wait after the upload keeps the bar full: 100%, with the file said to be on the printer before printer delivery\'s words; a new upload shows its own share', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, stage(6, 'uploading', { stage_label: 'Sending the file to the printer', bytes_sent: 9437184, bytes_total: 9437184 }));
  assert.equal(card(t).pct, '100%');
  for (const [sequence, name, label] of [[7, 'waiting_for_printer', 'Waiting for the printer to answer'], [8, 'waiting_for_earlier_print', 'Waiting for the printer to show that no earlier print is about to start']]) {
    await feed(t, stage(sequence, name, { stage_label: label }));
    const c = card(t);
    assert.equal(c.kind, 'sending', name);
    assert.equal(c.pct, '100%', name);
    assert.equal(c.bar, 1, name);
    assert.equal(c.stage, `The file is on the printer. ${label}`, name);
    assert.equal(c.cancel.offered, true, 'still before the start');
  }
  // the connector fetched and uploads again: its own share, not the earlier upload's
  await feed(t, stage(9, 'uploading', { stage_label: 'Sending the file to the printer', bytes_sent: 1, bytes_total: 4 }));
  assert.equal(card(t).pct, '25%');
  await feed(t, stage(10, 'waiting_for_printer', { stage_label: 'Waiting for the printer to answer' }));
  assert.equal(card(t).pct, '');
  assert.equal(card(t).stage, 'Waiting for the printer to answer');
});

test('the wait before any upload is as before: no figure, an empty bar, printer delivery\'s words alone', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, stage(6, 'waiting_for_printer', { stage_label: 'Waiting for the printer to answer' }));
  const c = card(t);
  assert.equal(c.pct, '');
  assert.equal(c.bar, 0);
  assert.equal(c.stage, 'Waiting for the printer to answer');
});

test('a card that has shown only Heating stays on Heating at the restart\'s first report', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(11, { printer_stage: 'heating_bed', printer_stage_label: 'Heating the bed', percent: 0, layer: 0 }));
  await feed(t, stage(12, 'printing', { stage_label: 'Printing' }));
  assert.equal(card(t).kind, 'heating');
  assert.equal(t.sending.model().button.label, 'Heating…');
});

// ---- after Send: the print card

test('an accepted send shows the print card at once: the plate in words, Sending lit, its stage in printer delivery\'s words, when it was sent, Cancel sending; the stream opened, the expiry held', async () => {
  const t = await setUp();
  await sent(t);
  const c = card(t);
  assert.equal(c.file, '2 instances, on Shop H2S');
  assert.equal(c.head, 'Sending to Shop H2S');
  assert.deepEqual(c.track.map((s) => [s.label, s.state]), [['Sending', 'now'], ['Starting', ''], ['Heating', ''], ['Printing', ''], ['Done', '']]);
  assert.equal(c.stage, ACCEPTED.progress.stage_label);
  assert.deepEqual(c.cells, [['6:12 pm', 'sent at']]);
  assert.equal(c.cancel.offered, true);
  assert.equal(c.cancel.disabled, false);
  assert.equal(c.kind, 'sending');
  assert.equal(t.server.made('GET', EVENTS).length, 1);
  assert.deepEqual(t.slicing.calls.filter((x) => x[0] === 'hold'), [['hold', SLICE]]);
  assert.deepEqual(t.sending.model().button, { label: 'Sending…', disabled: true, caret: true });
});

test('the card follows the delivery job report by report: the share sent while uploading, Starting with no Cancel, Heating, then Printing with its figures', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, stage(6, 'uploading', { bytes_sent: 4718592, bytes_total: 9437184 }));
  assert.equal(card(t).pct, '50%');
  assert.equal(card(t).bar, 0.5);
  assert.equal(card(t).cancel.offered, true);
  await feed(t, stage(9, 'starting'));
  assert.equal(card(t).head, 'Starting the print');
  assert.equal(card(t).track[1].state, 'now');
  assert.equal(card(t).track[0].state, 'done');
  assert.equal(card(t).cancel.offered, false, 'from the moment the relay has allowed the start');
  assert.equal(t.sending.model().button.label, 'Sending…');
  await feed(t, report(11, { printer_stage: 'heating_bed', printer_stage_label: 'Heating the bed', percent: 0, layer: 0 }));
  assert.equal(card(t).head, 'Heating the bed and nozzle');
  assert.equal(card(t).track[2].state, 'now');
  assert.equal(card(t).pct, '');
  assert.equal(t.sending.model().button.label, 'Heating…');
  await feed(t, report(57));
  const c = card(t);
  assert.equal(c.head, 'Printing');
  assert.equal(c.track[3].state, 'now');
  assert.equal(c.pct, '38%');
  assert.equal(c.bar, 0.38);
  assert.deepEqual(c.cells, [['76 of 200', 'layer'], ['33 min', 'time left'], ['8:33 pm', 'expected finish'], ['6:12 pm', 'sent at']]);
  assert.equal(c.stage, null, 'the stage in printer delivery\'s words is left out where it says what the head says');
  assert.equal(t.sending.model().button.label, 'Printing…');
  assert.equal(t.sending.model().button.disabled, true);
});

test('a stage the page does not know is shown by its stage_label alone, under Sending', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, stage(4, 'a_new_stage', { stage_label: 'Doing something new' }));
  assert.equal(card(t).track[0].state, 'now');
  assert.equal(card(t).stage, 'Doing something new');
});

test('waiting for a person: an amber message in printer delivery\'s sentences, the track amber under Printing, the button following', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(60, { stage: 'waiting_for_person', stage_label: 'The printer is waiting for someone', waiting_for: 'paused_filament_runout', waiting_label: 'Filament ran out', at_the_printer: 'Load new filament, then resume the print on the printer\'s screen.' }));
  const c = card(t);
  assert.equal(c.kind, 'waiting');
  assert.equal(c.head, 'Waiting for a person: filament ran out');
  assert.equal(c.track[3].state, 'wait');
  assert.deepEqual(c.waiting, { what: 'Filament ran out.', todo: 'Load new filament, then resume the print on the printer\'s screen.' });
  assert.equal(t.sending.model().button.label, 'Waiting for a person…');
  // a stage, never an end: printing goes on
  await feed(t, report(61));
  assert.equal(card(t).waiting, null);
  assert.equal(card(t).kind, 'printing');
});

test('waiting for a person with a waiting_label that is not a string and no at_the_printer: the stage_label in place of the missing sentence', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(60, { stage: 'waiting_for_person', stage_label: 'The printer is waiting for someone', waiting_label: 42, at_the_printer: undefined }));
  const c = card(t);
  assert.equal(c.kind, 'waiting');
  assert.equal(c.waiting.what, 'The printer is waiting for someone.');
  assert.equal(c.waiting.todo, null);
});

test('a negative remaining_min is not a time: no time left and no expected finish', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(57, { remaining_min: -5 }));
  const labels = card(t).cells.map(([, label]) => label);
  assert.ok(!labels.includes('time left'));
  assert.ok(!labels.includes('expected finish'));
});

test('a report naming another job is never shown as the followed delivery job\'s, from its stream or asked', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(57, { percent: 30 }));
  await feed(t, { ...report(58, { percent: 90 }), job: 'jffffffff' });
  assert.equal(card(t).pct, '30%');
  await feed(t, { ...doneReport(141), job: 'jffffffff' });
  assert.notEqual(card(t), null, 'another job\'s end does not end this one');
});

test('Send does nothing while the page follows a delivery job of its own, even when the status shows the printer free', async () => {
  const t = await setUp();
  t.server.setDelivery(ID, report(57), { slice: SLICE });
  t.printing.follow({ ...ACCEPTED, progress: report(57) }, { slice: SLICE });
  await t.clock.advance(0);
  assert.ok(t.printing.live());
  const before = t.server.made('POST', '/api/printer/deliveries').length;
  assert.equal((await t.sending.send()).ok, false);
  assert.equal(t.server.made('POST', '/api/printer/deliveries').length, before);
});

test('failed: the card says so in printer delivery\'s sentences, the track red where it stopped, the layer reached; Send comes back for the same sliced plate, its keeping moved', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(57));
  t.server.setPrinter(file('printer-failed.json'));
  await feed(t, failedReport(70));
  await t.clock.advance(0);
  const c = card(t);
  assert.equal(c.kind, 'failed');
  assert.equal(c.head, 'Print stopped');
  assert.equal(c.track[3].state, 'bad');
  assert.equal(c.failure.what, 'The print stopped at layer 51 of 134 (38%): the printer reported a filament tangle or a clogged nozzle.');
  assert.equal(c.failure.todo, 'Clear the plate and check the filament path at the printer, then send the plate again from here. The sliced file is still here.');
  assert.equal(c.failure.sliceAgain, false);
  assert.equal(c.stage, null, 'the stage it stopped in is the track\'s red step');
  assert.deepEqual(c.cells, [['51 of 134', 'layer reached'], ['8:00 pm', 'stopped at']]);
  assert.equal(c.cancel.offered, false);
  assert.deepEqual(t.slicing.calls.filter((x) => x[0] === 'kept'), [['kept', SLICE, KEPT]]);
  assert.ok(t.server.made('GET', '/api/printer').length >= 2, 'the status asked when the followed delivery job ends');
  // Send again for the same sliced plate, under the plate-clear line
  const s = t.sending.model();
  assert.equal(s.view.kind, 'ready');
  assert.deepEqual(s.button, { label: 'Send to Shop H2S', disabled: false, caret: true });
  assert.equal(s.sent, null);
  assert.equal(s.following, false);
});

test('a failure the printer reported carries its details for the folded Details, as printer delivery wrote them; one without has none', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(57));
  const failed = file('printer-delivery-failed.json').progress;
  await feed(t, failedReport(70, { failure_details: failed.failure_details }));
  assert.equal(card(t).failure.details, "The printer reported error 0300 4002. The printer's screen shows the fault and its own help for it.");
  const u = await setUp();
  await sent(u);
  u.server.feedDelivery(ID, failedReport(70));
  await u.clock.advance(0);
  assert.equal(card(u).failure.details, null);
  const v = await setUp();
  await sent(v);
  v.server.feedDelivery(ID, failedReport(70, { failure_details: 42 }));
  await v.clock.advance(0);
  assert.equal(card(v).failure.details, null, 'details that are not text are not shown');
});

test('the card\'s big figure and bar are the share uploaded while the file goes to the printer; nothing while it is fetched', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, stage(10, 'downloading', { bytes_sent: 500, bytes_total: 1000 }));
  assert.deepEqual([card(t).pct, card(t).bar], ['', 0]);
  await feed(t, stage(11, 'uploading', { bytes_sent: 400, bytes_total: 1000 }));
  assert.deepEqual([card(t).pct, card(t).bar], ['40%', 0.4]);
});

test('a failure whose action is slice_again offers Slice again, which goes to the Preview step and slices', async () => {
  const t = await setUp();
  await sent(t);
  const bad = failedReport(70);
  await feed(t, { ...bad, error: { ...bad.error, action: 'slice_again' }, sliced_file_kept: null });
  assert.equal(card(t).failure.sliceAgain, true);
  assert.deepEqual(t.slicing.calls.filter((x) => x[0] === 'kept'), [['kept', SLICE, null]]);
  await t.printing.sliceAgain();
  assert.deepEqual(t.panel.went, ['preview']);
  assert.deepEqual(t.slicing.calls.at(-1), ['sliceAgain']);
});

test('the failed card goes when the plate is sent again, and when the plate is no longer its sliced plate', async () => {
  let t = await setUp();
  await sent(t);
  await feed(t, failedReport(70));
  assert.equal(card(t).kind, 'failed');
  await sent(t);
  assert.equal(card(t).kind, 'sending');
  assert.notEqual(card(t).failure, undefined);
  assert.equal(card(t).failure, null);
  t = await setUp();
  await sent(t);
  await feed(t, failedReport(70));
  t.slicing.set({ kind: 'card' });
  assert.equal(card(t), null);
});

test('finished: no card; the last-print note at the top of the step with the time it finished, and the status asked', async () => {
  const t = await setUp();
  await sent(t);
  t.panel.notify({ kind: 'info', what: 'x', key: 'back-printing' });
  await t.clock.advance(60_000);
  const asked = t.server.made('GET', '/api/printer').length;
  await feed(t, doneReport(141));
  assert.equal(card(t), null);
  assert.equal(t.printing.model().note, 'Your print finished at 8:01 pm.');
  assert.ok(t.server.made('GET', '/api/printer').length > asked);
  assert.deepEqual(t.slicing.calls.filter((x) => x[0] === 'kept'), [['kept', SLICE, KEPT]]);
  assert.equal(t.panel.notices.find((n) => n.key === 'back-printing'), undefined, 'the back notification goes when the print ends');
  // the note's time is the one the status gives once it knows the print ended
  t.server.setPrinter({ printer: { ...file('printer-free.json').printer, last_print: { ...file('printer-free.json').printer.last_print, sender: { name: 'Alex Chen', you: true }, delivery: ID, ended: 'done', ended_at: '2026-11-28T20:00:40Z' } } });
  await t.printerStatus.refresh();
  assert.equal(t.printing.model().note, 'Your print finished at 8:00 pm.');
});

test('the last-print note goes 12 hours after the print finished, and when the user sends another plate', async () => {
  let t = await setUp();
  await sent(t);
  await feed(t, doneReport(141));
  await t.clock.advance(LAST_PRINT_NOTE_H * 3_600_000 - 1);
  assert.ok(t.printing.model().note);
  let told = 0;
  t.printing.subscribe(() => { told += 1; });
  await t.clock.advance(1);
  assert.equal(t.printing.model().note, null);
  assert.ok(told >= 1, 'told at the moment it goes');
  t = await setUp();
  await sent(t);
  await feed(t, doneReport(141));
  assert.ok(t.printing.model().note);
  await sent(t);
  assert.equal(t.printing.model().note, null);
});

test('the note comes from the status too: the user\'s own last print that finished, never another user\'s, hidden while a print of the user\'s goes on', async () => {
  const t = await setUp({ start: false });
  const free = file('printer-free.json').printer;
  t.server.setPrinter({ printer: { ...free, last_print: { ...free.last_print, sender: { name: 'Alex Chen', you: true }, delivery: 'j0e4d27b1', ended: 'done', ended_at: '2026-11-28T19:25:00Z' } } });
  t.printerStatus.start();
  await t.clock.advance(0);
  assert.equal(t.printing.model().note, 'Your print finished at 7:25 pm.');
  t.server.setPrinter(file('printer-free.json'));
  await t.printerStatus.refresh();
  assert.equal(t.printing.model().note, 'Your print finished at 7:25 pm.', 'a later answer naming another user\'s last print does not take it away');
  t.server.setPrinter(yours());
  await t.printerStatus.refresh();
  assert.equal(t.printing.model().note, null, 'hidden while a print of the user\'s own goes on');
  const other = await setUp({ start: false });
  other.server.setPrinter(file('printer-free.json'));
  other.printerStatus.start();
  await other.clock.advance(0);
  assert.equal(other.printing.model().note, null);
});

// ---- Cancel sending

test('Cancel sending while the connector has not collected it: cancelled at once, the card goes, the notification, the keeping moved; it goes when the plate is sent again', async () => {
  const t = await setUp();
  await sent(t);
  const outcome = await t.printing.cancel();
  assert.equal(outcome.ok, true);
  assert.equal(t.server.made('POST', `/api/printer/deliveries/${ID}/cancel`).length, 1);
  assert.equal(t.server.made('POST', `/api/printer/deliveries/${ID}/cancel`)[0].headers['x-penguinslicer-wizard'], '1');
  await t.clock.advance(0);
  assert.equal(card(t), null);
  const notice = t.panel.notices.at(-1);
  assert.equal(notice.what, 'Sending cancelled. Nothing reached Shop H2S and nothing will print.');
  assert.equal(notice.todo, 'Your sliced plate is still here.');
  assert.equal(t.slicing.calls.filter((x) => x[0] === 'kept').length, 1);
  assert.equal(t.sending.model().button.label, 'Send to Shop H2S');
  await sent(t);
  assert.equal(t.panel.notices.find((n) => n.key === notice.key), undefined);
});

test('Cancel sending once the connector holds it: marked (202), the button saying Cancelling…, then the stream\'s cancelled report ends it with the notification', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, stage(6, 'uploading', { bytes_sent: 1, bytes_total: 4, state: 'running' }));
  const outcome = await t.printing.cancel();
  assert.equal(outcome.ok, true);
  await t.clock.advance(0);
  assert.deepEqual(card(t).cancel, { offered: true, disabled: true, label: 'Cancelling…' });
  assert.equal(t.panel.notices.length, 0);
  await feed(t, { ...stage(8, 'uploading'), state: 'cancelled', sliced_file_kept: KEPT });
  assert.equal(card(t), null);
  assert.equal(t.panel.notices.at(-1).what, T.CANCELLED_WHAT('Shop H2S'));
});

test('a cancel answered too late, or while the start is being sent: printer delivery\'s sentence on the card, Cancel sending gone, the card goes on following', async () => {
  for (const code of ['delivery.cancel_too_late', 'delivery.start_being_sent']) {
    const t = await setUp();
    await sent(t);
    t.server.refuse('cancel', code);
    const outcome = await t.printing.cancel();
    assert.equal(outcome.ok, false, code);
    const c = card(t);
    assert.equal(c.cancel.offered, false, code);
    assert.equal(c.refusal.kind, 'warn');
    if (code === 'delivery.cancel_too_late') {
      assert.equal(c.refusal.what, file('printer-cancel-too-late.json').message);
      assert.equal(c.refusal.todo, file('printer-cancel-too-late.json').remedy);
    }
    await feed(t, report(57));
    assert.equal(card(t).pct, '38%', 'still following');
    assert.equal(card(t).refusal.what, c.refusal.what, 'the sentence stays on the card');
    assert.equal(t.panel.notices.length, 0, 'nothing says it was cancelled');
  }
});

test('a cancel answered already finished asks the delivery job\'s report and shows how it ended', async () => {
  const t = await setUp();
  await sent(t);
  t.server.refuse('cancel', 'delivery.already_finished');
  t.server.setDelivery(ID, failedReport(90), { slice: SLICE });
  await t.printing.cancel();
  await t.clock.advance(0);
  assert.equal(t.server.made('GET', `/api/printer/deliveries/${ID}`).length, 1);
  assert.equal(card(t).kind, 'failed');
});

test('a cancel refused by the rate limit: its sentence on the card, Cancel sending off for the Retry-After seconds', async () => {
  const t = await setUp();
  await sent(t);
  t.server.refuse('cancel', 'delivery.rate_limited', { retryAfter: 12 });
  await t.printing.cancel();
  assert.equal(card(t).refusal.kind, 'error');
  assert.equal(card(t).cancel.disabled, true);
  assert.equal((await t.printing.cancel()).ok, false, 'a press during the wait sends nothing');
  assert.equal(t.server.made('POST', `/api/printer/deliveries/${ID}/cancel`).length, 1);
  await t.clock.advance(12_000);
  assert.equal(card(t).cancel.disabled, false);
  assert.equal(card(t).refusal, null);
});

test('a cancel of a delivery job the front server does not know asks the user\'s own jobs and follows what is found', async () => {
  const t = await setUp();
  await sent(t);
  t.server.refuse('cancel', 'front.delivery_unknown');
  t.server.setMine({ live: null, last_print: { ...file('printer-mine.json').last_print, id: ID, slice: SLICE, progress: { ...failedReport(99), sliced_file_kept: KEPT } } });
  await t.printing.cancel();
  await t.clock.advance(0);
  assert.equal(t.server.made('GET', '/api/printer/mine').length, 1);
  assert.equal(card(t).kind, 'failed');
});

// ---- the stream refused, and other ways the delivery job is found

test('the stream refused as unknown asks GET /api/printer/mine: follows live when it uses the plate\'s slice job, else shows last_print when it does, else nothing', async () => {
  // live of the same slice job
  let t = await setUp();
  t.server.script('GET', EVENTS, steps.report(file('printer-delivery-unknown.json'), { status: 404 }));
  const other = 'j0000aaaa';
  t.server.setMine({ live: { ...file('printer-mine.json').live, id: other, slice: SLICE, progress: report(57, { job: other }) }, last_print: null });
  t.server.script('GET', '/api/printer/mine', steps.hold());
  await sent(t);
  // the live one is known to the fake once the page asks (a send beside it would be refused)
  t.server.setDelivery(other, report(57, { job: other }), { slice: SLICE });
  t.server.made('GET', '/api/printer/mine')[0].held.release();
  await t.clock.advance(0);
  assert.equal(t.server.made('GET', '/api/printer/mine').length, 1);
  assert.equal(card(t).pct, '38%');
  assert.equal(card(t).id, other);
  // last_print of the same slice job
  t = await setUp();
  t.server.script('GET', EVENTS, steps.report(file('printer-delivery-unknown.json'), { status: 404 }));
  t.server.setMine({ live: null, last_print: { ...file('printer-mine.json').last_print, id: ID, slice: SLICE, progress: { ...doneReport(141) } } });
  await sent(t);
  await t.clock.advance(0);
  assert.equal(card(t), null);
  assert.ok(t.printing.model().note);
  // neither
  t = await setUp();
  t.server.script('GET', EVENTS, steps.report(file('printer-delivery-unknown.json'), { status: 404 }));
  t.server.setMine(file('printer-mine.json'));
  await sent(t);
  await t.clock.advance(0);
  assert.equal(card(t), null);
  assert.equal(t.printing.model().note, null);
});

test('the stream refused as unknown while GET /api/printer/mine names that same delivery job as live: the card goes, and nothing is asked in a loop', async () => {
  const t = await setUp();
  t.server.script('GET', EVENTS, steps.report(file('printer-delivery-unknown.json'), { status: 404 }));
  t.server.setMine({ live: { ...file('printer-mine.json').live, slice: SLICE }, last_print: null });
  await sent(t);
  await t.clock.advance(60_000);
  assert.equal(card(t), null);
  assert.equal(t.server.made('GET', '/api/printer/mine').length, 1);
  assert.equal(t.server.made('GET', EVENTS).length, 1);
});

test('a 202 without a delivery job the page can read asks the user\'s own jobs and follows the live one of this slice job', async () => {
  const t = await setUp();
  t.server.script('POST', '/api/printer/deliveries', steps.answer(202, { delivery: null }));
  t.server.setMine({ live: { ...file('printer-mine.json').live, slice: SLICE }, last_print: null });
  t.server.setDelivery(ID, report(57), { slice: SLICE });
  await t.sending.send();
  await t.clock.advance(0);
  assert.equal(card(t).pct, '38%');
});

test('a change of the current group ends the following and takes the card away', async () => {
  const t = await setUp();
  await sent(t);
  t.store.set({ group: OTHER_GROUP });
  await t.clock.advance(0);
  assert.equal(card(t), null);
  t.server.feedDelivery(ID, report(57));
  await t.clock.advance(0);
  assert.equal(card(t), null);
});

test('a restart of the front server: the stream reopened, its first report taken though its sequence is lower, the card keeping what it showed', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(57));
  t.server.restart({ sequence: 40 });
  await t.clock.advance(0);
  assert.equal(t.server.made('GET', EVENTS).length, 2);
  const c = card(t);
  assert.equal(c.head, 'Printing');
  assert.equal(c.pct, '38%', 'the last figures kept until the connector\'s next sync');
  await feed(t, report(41, { percent: 39 }));
  assert.equal(card(t).pct, '39%');
});

// ---- a print that has gone quiet

test('a report gone quiet greys the card with the line naming the last news, keeps its last figures, and a fresh report clears it', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(57));
  await t.clock.advance(120_000);
  await feed(t, report(58, { stale: true, stale_age_s: 40 }));
  let c = card(t);
  assert.equal(c.stale, 'No news from Shop H2S since 8:01 pm. The print may still be running; these figures are from then.');
  assert.equal(c.pct, '38%');
  assert.deepEqual(c.cells.find((x) => x[1] === 'expected finish'), ['8:34 pm', 'expected finish']);
  assert.equal(c.stop.offered, true);
  await feed(t, report(59));
  c = card(t);
  assert.equal(c.stale, null);
  assert.equal(c.stop.offered, false);
});

test('Stop following is offered only once a print that had started has gone quiet: before the start, Cancel sending is offered instead', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, stage(6, 'uploading', { stale: true, stale_age_s: 41 }));
  assert.equal(card(t).stop.offered, false);
  assert.equal(card(t).cancel.offered, true);
  await feed(t, stage(9, 'starting', { stale: true, stale_age_s: 41 }));
  assert.equal(card(t).stop.offered, true);
});

test('a print gone quiet at a printer that is Offline: the print\'s rows win, the card kept with its greyed figures while the icon says Offline', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(57));
  t.server.setPrinter(file('printer-gone-quiet.json'));
  await feed(t, report(58, { stale: true, stale_age_s: 154 }));
  await t.printerStatus.refresh();
  assert.equal(iconOf(t.store.get().printerStatus.printer).text, 'Offline');
  assert.ok(card(t).stale);
  assert.equal(card(t).pct, '38%');
  const s = t.sending.model();
  assert.equal(s.view.kind, 'mine', 'not the Offline message');
  assert.equal(s.view.message, null);
  assert.deepEqual(s.button, { label: 'Printing…', disabled: true, caret: true });
});

test('the printer details\' "Last print finished" line goes when the user sends another plate: the status then shows that print, and after it the next one\'s end', () => {
  const free = file('printer-free.json').printer;
  const mineDone = { ...free, last_print: { ...free.last_print, sender: { name: 'Alex Chen', you: true }, delivery: ID, ended_at: '2026-11-28T19:25:00Z' } };
  const now = Date.UTC(2026, 10, 28, 20, 0);
  const notes = (p) => detailsOf(p, { now, offsetMin: UTC }).rows.map((r) => r.note).filter(Boolean);
  assert.ok(notes(mineDone).includes('Last print finished 7:25 pm (you)'));
  const sending = yours({ state: 'sending', current: { percent: null } }).printer;
  assert.ok(!notes({ ...sending, last_print: mineDone.last_print }).some((n) => n.startsWith('Last print finished')));
  const cancelled = { ...mineDone, last_print: { ...mineDone.last_print, delivery: 'j00000002', ended: 'cancelled', ended_at: '2026-11-28T19:59:00Z' } };
  assert.ok(!notes(cancelled).some((n) => n.startsWith('Last print finished')));
});

test('Stop following in the printer details is for the sender of the print only, and only for a print gone quiet', () => {
  const quiet = file('printer-gone-quiet.json').printer;
  assert.equal(stopFollowingOf(quiet), 'j5b20e7c4');
  assert.equal(stopFollowingOf({ ...quiet, current: { ...quiet.current, sender: { name: 'Alex Chen', you: false }, delivery: null } }), null);
  assert.equal(stopFollowingOf({ ...quiet, current: { ...quiet.current, stale: false, stale_age_s: null } }), null);
  assert.equal(stopFollowingOf({ ...quiet, state: 'sending' }), null, 'a plate not yet allowed to start needs Cancel sending');
  assert.equal(stopFollowingOf(file('printer-printing-yours.json').printer), null);
  assert.equal(stopFollowingOf(file('printer-free.json').printer), null);
  assert.equal(stopFollowingOf(null), null);
  assert.equal(stopFollowingOf({ ...quiet, current: { ...quiet.current, sender: { name: 'Alex Chen', you: false } } }), null,
    'another user\'s print is withheld even when its delivery job is named');
});

test('Stop following confirmed: the card goes, the notification, the keeping moved, the status asked', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(57));
  await feed(t, report(58, { stale: true, stale_age_s: 41 }));
  const asked = t.server.made('GET', '/api/printer').length;
  const outcome = await t.printing.stopFollowing();
  assert.equal(outcome.ok, true);
  await t.clock.advance(0);
  const [request] = t.server.made('POST', `/api/printer/deliveries/${ID}/stop-following`);
  assert.equal(request.headers['x-penguinslicer-wizard'], '1');
  assert.equal(card(t), null);
  const notice = t.panel.notices.at(-1);
  assert.equal(`${notice.what} ${notice.todo}`, 'Stopped following your print on Shop H2S. How it ended is not known.');
  assert.ok(t.server.made('GET', '/api/printer').length > asked);
  assert.equal(t.slicing.calls.filter((x) => x[0] === 'kept').length, 1);
  assert.equal(t.printing.model().note, null, 'never shown as a finished print');
});

test('Stop following from the printer details, of a delivery job the page does not follow, notifies the same', async () => {
  const t = await setUp();
  t.server.setDelivery(ID, report(58, { stale: true, stale_age_s: 41 }), { slice: 'otherslice' });
  const outcome = await t.printing.stopFollowing(ID);
  assert.equal(outcome.ok, true);
  assert.equal(`${t.panel.notices.at(-1).what} ${t.panel.notices.at(-1).todo}`, 'Stopped following your print on Shop H2S. How it ended is not known.');
});

test('Stop following refused while the printer reports, or before it showed the print: the card shows the fresh figures', async () => {
  for (const code of ['delivery.still_reporting', 'delivery.start_not_shown_yet']) {
    const t = await setUp();
    await sent(t);
    await feed(t, report(58, { stale: true, stale_age_s: 41 }));
    t.server.refuse('stop_following', code);
    t.server.setDelivery(ID, report(59, { percent: 40 }), { slice: SLICE });
    const outcome = await t.printing.stopFollowing();
    assert.equal(outcome.ok, false, code);
    await t.clock.advance(0);
    assert.equal(card(t).pct, '40%', code);
    assert.equal(card(t).stale, null, code);
    assert.equal(t.panel.notices.length, 0, code);
  }
});

test('Stop following refused as not started offers Cancel sending; refused as already finished shows how it ended', async () => {
  let t = await setUp();
  await sent(t);
  await feed(t, stage(9, 'starting', { stale: true, stale_age_s: 41 }));
  t.server.refuse('stop_following', 'delivery.not_started');
  t.server.setDelivery(ID, stage(10, 'uploading'), { slice: SLICE });
  await t.printing.stopFollowing();
  await t.clock.advance(0);
  assert.equal(card(t).cancel.offered, true);
  t = await setUp();
  await sent(t);
  await feed(t, report(58, { stale: true, stale_age_s: 41 }));
  t.server.refuse('stop_following', 'delivery.already_finished');
  t.server.setDelivery(ID, doneReport(141), { slice: SLICE });
  await t.printing.stopFollowing();
  await t.clock.advance(0);
  assert.equal(card(t), null);
  assert.ok(t.printing.model().note);
});

test('Stop following refused by the rate limit: its sentence on the card, the link off for the wait', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(58, { stale: true, stale_age_s: 41 }));
  t.server.refuse('stop_following', 'delivery.rate_limited', { retryAfter: 30 });
  await t.printing.stopFollowing();
  assert.equal(card(t).refusal.kind, 'error');
  assert.equal(card(t).stop.disabled, true);
  await t.clock.advance(30_000);
  assert.equal(card(t).stop.disabled, false);
});

test('Stop following pressed again during a rate limit\'s wait, from the card or the printer details, sends nothing; the details\' link is off for the wait', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(58, { stale: true, stale_age_s: 41 }));
  t.server.refuse('stop_following', 'delivery.rate_limited', { retryAfter: 30 });
  await t.printing.stopFollowing();
  assert.equal(t.printing.stopState(ID).off, true);
  assert.equal((await t.printing.stopFollowing()).ok, false);
  assert.equal((await t.printing.stopFollowing(ID)).ok, false);
  assert.equal(t.server.made('POST', `/api/printer/deliveries/${ID}/stop-following`).length, 1, 'one request in the wait');
  await t.clock.advance(30_000);
  assert.equal(t.printing.stopState(ID), null, 'the wait over, the link is on and says nothing');
  assert.equal((await t.printing.stopFollowing(ID)).ok, true);
  assert.equal(t.server.made('POST', `/api/printer/deliveries/${ID}/stop-following`).length, 2);
});

test('Stop following from the printer details refused by the rate limit, for a delivery job the page does not follow: its sentence where the link is, the link off for the wait, nothing sent meanwhile', async () => {
  const t = await setUp();
  t.server.setDelivery(ID, report(58, { stale: true, stale_age_s: 41 }), { slice: 'otherslice' });
  t.server.refuse('stop_following', 'delivery.rate_limited', { retryAfter: 30 });
  const outcome = await t.printing.stopFollowing(ID);
  assert.equal(outcome.ok, false);
  const s = t.printing.stopState(ID);
  assert.equal(s.off, true);
  assert.equal(typeof s.what, 'string');
  assert.ok(s.what.length > 0);
  assert.equal((await t.printing.stopFollowing(ID)).ok, false);
  assert.equal(t.server.made('POST', `/api/printer/deliveries/${ID}/stop-following`).length, 1, 'one request in the wait');
  assert.equal(t.printing.stopState('another'), null, 'the wait is shown for its delivery job only');
  await t.clock.advance(30_000);
  assert.equal(t.printing.stopState(ID), null);
  assert.equal((await t.printing.stopFollowing(ID)).ok, true);
});

test('Stop following from the printer details refused otherwise, for a delivery job the page does not follow: the table\'s refusals ask the status and say nothing; any other refusal is its sentence where the link is', async () => {
  for (const code of ['delivery.still_reporting', 'delivery.start_not_shown_yet', 'delivery.not_started', 'delivery.already_finished', 'front.delivery_unknown']) {
    const t = await setUp();
    t.server.setDelivery(ID, report(58, { stale: true, stale_age_s: 41 }), { slice: 'otherslice' });
    t.server.refuse('stop_following', code);
    const asked = t.server.made('GET', '/api/printer').length;
    assert.equal((await t.printing.stopFollowing(ID)).ok, false, code);
    await t.clock.advance(0);
    assert.ok(t.server.made('GET', '/api/printer').length > asked, code);
    assert.equal(t.printing.stopState(ID), null, code);
    assert.equal(t.panel.notices.length, 0, code);
  }
  const t = await setUp();
  t.server.setDelivery(ID, report(58, { stale: true, stale_age_s: 41 }), { slice: 'otherslice' });
  t.server.refuse('stop_following', 'front.bad_request');
  assert.equal((await t.printing.stopFollowing(ID)).ok, false);
  const s = t.printing.stopState(ID);
  assert.equal(s.off, false);
  assert.equal(s.what, errorReport('front.bad_request').message);
  assert.equal((await t.printing.stopFollowing(ID)).ok, true);
  assert.equal(t.printing.stopState(ID), null, 'a later answer takes the sentence away');
});

test('a print the relay gave up after a day without word: the card goes, the report\'s sentences, never shown as a failed print', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(58, { stale: true, stale_age_s: 41 }));
  const ended = file('printer-stop-following.json').progress;
  await feed(t, { ...ended, sequence: 90, error: { ...ended.error, detail: 'given up after 24 hours' } });
  assert.equal(card(t), null);
  const notice = t.panel.notices.at(-1);
  assert.equal(notice.what, ended.error.message);
  assert.equal(notice.todo, ended.error.remedy);
  assert.equal(t.printing.model().note, null);
});

// ---- coming back

test('find: the user\'s live delivery job of the plate\'s slice job, or its last print while its sliced file is kept, else nothing', async () => {
  const t = await setUp();
  const mine = file('printer-mine.json');
  t.server.setMine(mine);
  assert.equal((await t.printing.find('5e2b8c19')).kind, 'live');
  t.server.setMine({ ...mine, last_print: { ...mine.last_print, progress: { ...mine.last_print.progress, sliced_file_kept: KEPT } } });
  t.printing.forget();
  assert.equal((await t.printing.find('8d41e7a0')).kind, 'ended');
  t.server.setMine(mine);
  t.printing.forget();
  assert.equal(await t.printing.find('8d41e7a0'), null, 'its sliced file no longer kept');
  t.server.setMine({ ...mine, last_print: { ...mine.last_print, progress: { ...mine.last_print.progress, sliced_file_kept: { ...KEPT, expires_in_s: 0 } } } });
  t.printing.forget();
  assert.equal(await t.printing.find('8d41e7a0'), null, 'its sliced file kept for no second more');
  t.server.setMine({ ...mine, live: { ...mine.live, progress: { ...mine.live.progress, job: 'jffffffff' } } });
  t.printing.forget();
  assert.equal(await t.printing.find('5e2b8c19'), null, 'a live report naming another job');
  t.printing.forget();
  assert.equal(await t.printing.find('aaaaaaaa'), null);
  t.server.script('GET', '/api/printer/mine', steps.report(errorReport('front.no_such_request'), { status: 404 }));
  t.printing.forget();
  assert.equal(await t.printing.find('5e2b8c19'), null, 'a front server of phase 2');
});

test('coming back to a running print: the card from the live report, its stream followed, "Back where you were…" until the print ends', async () => {
  const t = await setUp();
  t.server.setMine({ live: { ...file('printer-mine.json').live }, last_print: null });
  t.server.setDelivery(ID, report(57), { slice: SLICE });
  const found = await t.printing.find(SLICE);
  await t.printing.resume(found, { quiet: false });
  await t.clock.advance(0);
  assert.equal(card(t).pct, '38%');
  assert.equal(t.server.made('GET', EVENTS).length, 1);
  const back = t.panel.notices.at(-1);
  assert.equal(back.what, 'Back where you were. You had sent your plate to Shop H2S before you left; its progress is below.');
  await feed(t, doneReport(141));
  assert.equal(t.panel.notices.find((n) => n.key === back.key), undefined);
});

test('coming back quietly (the page\'s own reload) follows the print and says nothing', async () => {
  const t = await setUp();
  t.server.setMine({ live: { ...file('printer-mine.json').live }, last_print: null });
  t.server.setDelivery(ID, report(57), { slice: SLICE });
  await t.printing.resume(await t.printing.find(SLICE), { quiet: true });
  await t.clock.advance(0);
  assert.equal(card(t).pct, '38%');
  assert.equal(t.panel.notices.length, 0);
});

test('coming back to a print that ended: finished, the last-print note; failed, the failure on the print card; the keeping from its final report', async () => {
  const mine = file('printer-mine.json');
  let t = await setUp();
  t.server.setMine({ live: null, last_print: { ...mine.last_print, slice: SLICE, progress: { ...mine.last_print.progress, sliced_file_kept: KEPT } } });
  await t.printing.resume(await t.printing.find(SLICE), { quiet: false });
  assert.equal(card(t), null);
  assert.equal(t.printing.model().note, 'Your print finished at 3:58 pm.');
  assert.deepEqual(t.slicing.calls.filter((x) => x[0] === 'kept'), [['kept', SLICE, KEPT]]);
  t = await setUp();
  t.server.setMine({ live: null, last_print: { ...mine.last_print, slice: SLICE, progress: { ...failedReport(99), job: mine.last_print.id } } });
  await t.printing.resume(await t.printing.find(SLICE), { quiet: false });
  assert.equal(card(t).kind, 'failed');
  assert.deepEqual(card(t).cells.at(-1), ['3:58 pm', 'stopped at']);
  assert.equal(t.panel.notices.length, 0);
});

test('at the opening, the user\'s last print that finished is the note on whichever step opens, until the user leaves that step; on the Send step it stays', async () => {
  const t = await setUp({ start: false });
  t.store.set({ step: 'parts' });
  t.server.setMine({ live: null, last_print: file('printer-mine.json').last_print });
  const started = t.printing.start();
  await t.clock.advance(0);
  assert.equal(t.server.made('GET', '/api/printer/mine').length, 0, 'not asked before the printer\'s status has answered');
  t.printerStatus.start();
  await started;
  assert.equal(t.printing.model().note, 'Your print finished at 3:58 pm.');
  assert.equal(t.printing.model().noteShown, true);
  t.store.set({ step: 'settings' });
  assert.equal(t.printing.model().noteShown, false);
  t.store.set({ step: 'parts' });
  assert.equal(t.printing.model().noteShown, false, 'gone once the user left the step it opened on');
  t.store.set({ step: 'send' });
  assert.equal(t.printing.model().noteShown, true);
});

test('at the opening, a live delivery job of the user\'s hides the note of the print before it', async () => {
  const t = await setUp({ start: false });
  t.server.setMine(file('printer-mine.json'));
  t.printerStatus.start();
  await t.printing.start();
  assert.equal(t.printing.model().note, null);
});

test('against a front server without the printer\'s requests, GET /api/printer/mine is never asked', async () => {
  const t = await setUp({ start: false });
  t.server.script('GET', '/api/printer', steps.report(errorReport('front.no_such_request'), { status: 404 }));
  t.printerStatus.start();
  await t.printing.start();
  assert.equal(await t.printing.find(SLICE), null);
  assert.equal(t.server.made('GET', '/api/printer/mine').length, 0);
  assert.equal(t.printing.model().note, null);
});

// ---- the user's other plate, printing from another tab

test('the Send step of a plate while the same user\'s other plate prints (sent from another tab): the busy card in the user\'s own words, Send off, never "Printing…" under a plate never sent', async () => {
  const t = await setUp({ printer: 'printer-printing-yours.json' });
  // before the opening has decided what the page follows, the print may be this plate's own
  assert.equal(t.sending.model().view.kind, 'mine');
  await t.printerStatus.refresh();
  assert.equal(t.server.made('GET', '/api/printer/mine').length, 0, 'the opening asks it, not the status before it');
  await t.printing.start();
  const s = t.sending.model();
  assert.equal(s.view.kind, 'busy');
  assert.equal(s.view.busy.title, 'Shop H2S is busy: printing your other plate.');
  assert.equal(s.view.busy.description, '8 instances of Gusset Plate');
  assert.deepEqual(s.view.busy.cells.map((c) => c[1]), ['done', 'layer', 'time left', 'expected finish']);
  assert.equal(s.view.busy.line, 'Send comes back when the printer is free; nothing queues.');
  assert.deepEqual(s.button, { label: 'Send to Shop H2S', disabled: true, caret: true });
  assert.equal(s.following, false);
  assert.equal(card(t), null);
  assert.equal((await t.sending.send()).ok, false, 'a press sends nothing');
  assert.equal(t.server.made('POST', '/api/printer/deliveries').length, 0);
});

test('a print of the user\'s own that this page followed stays the page\'s own after it ended, until the status says the printer is free', async () => {
  const t = await setUp();
  await t.printing.start();
  await sent(t);
  t.server.setPrinter(yours());
  await t.printerStatus.refresh();
  assert.equal(t.sending.model().view.kind, 'mine');
  t.server.script('GET', '/api/printer', steps.hold());
  await feed(t, doneReport(141));
  assert.equal(card(t), null);
  // the status asked at the end has not answered: it still names the delivery job this page followed
  assert.equal(t.sending.model().view.kind, 'mine', 'never "your other plate" for this page\'s own print');
});

test('a send of this page\'s accepted with a 202 it cannot follow at once is never "your other plate", also after the status names its delivery job', async () => {
  const t = await setUp();
  await t.printing.start();
  t.server.script('POST', '/api/printer/deliveries', steps.answer(202, { delivery: null }));
  // GET /api/printer/mine, asked for the delivery job, has not answered
  t.server.script('GET', '/api/printer/mine', steps.hold());
  t.server.setPrinter(yours());
  await t.sending.send();
  await t.clock.advance(0);
  await t.printerStatus.refresh();
  assert.equal(t.store.get().printerStatus.printer.current.delivery, ID);
  assert.equal(t.sending.model().sent, null, 'the status has answered since the 202');
  assert.equal(t.sending.model().view.kind, 'mine', 'never "Shop H2S is busy: printing your other plate." about the plate just sent');
});

test('a print of this plate is never "your other plate" when GET /api/printer/mine refused at the opening: the page cannot know it was another tab\'s', async () => {
  const t = await setUp({ printer: 'printer-printing-yours.json' });
  t.server.script('GET', '/api/printer/mine', steps.report(errorReport('front.group_not_allowed')));
  await t.printing.start();
  assert.equal(t.sending.model().view.kind, 'mine');
});

test('after the group changes and changes back, the user\'s print of this plate that GET /api/printer/mine names is never "your other plate"; another plate\'s is', async () => {
  const t = await setUp();
  await t.printing.start();
  await sent(t);
  t.server.setPrinter(yours());
  await t.printerStatus.refresh();
  t.server.setMine({ live: { ...file('printer-mine.json').live, id: ID, slice: SLICE }, last_print: null });
  t.store.set({ group: OTHER_GROUP });
  await t.clock.advance(0);
  t.store.set({ group: GROUP });
  await t.clock.advance(0);
  await t.printerStatus.refresh();
  assert.equal(t.sending.model().view.kind, 'mine', 'this plate\'s own print, though no longer followed');
  // the same, when GET /api/printer/mine names another plate's slice job
  t.server.setMine({ live: { ...file('printer-mine.json').live, id: ID, slice: 'a0a0a0a0' }, last_print: null });
  t.store.set({ group: OTHER_GROUP });
  await t.clock.advance(0);
  t.store.set({ group: GROUP });
  await t.clock.advance(0);
  await t.printerStatus.refresh();
  assert.equal(t.sending.model().view.kind, 'busy');
  assert.equal(t.sending.model().view.busy.title, 'Shop H2S is busy: printing your other plate.');
});

test('a refusal of GET /api/printer/mine after a change of group leaves the page\'s own print, no longer followed, the page\'s own: never "your other plate"', async () => {
  const t = await setUp();
  await t.printing.start();
  await sent(t);
  t.server.setPrinter(yours());
  await t.printerStatus.refresh();
  // the other group's answer, then the refusal of this group's
  // (and of the one the next status asks again)
  const refused = () => steps.report(errorReport('front.group_not_allowed'));
  t.server.script('GET', '/api/printer/mine', steps.answer(200, { live: null, last_print: null }), refused(), refused());
  t.store.set({ group: OTHER_GROUP });
  await t.clock.advance(0);
  t.store.set({ group: GROUP });
  await t.clock.advance(0);
  await t.printerStatus.refresh();
  await t.clock.advance(0);
  assert.equal(t.server.made('GET', '/api/printer/mine').length, 4, 'the opening\'s, the other group\'s, this group\'s, and this group\'s again at the status');
  assert.equal(t.sending.model().view.kind, 'mine');
});

test('a change of group and back before GET /api/printer/mine answers asks again for the group now current: the user\'s other plate is still "your other plate"', async () => {
  const t = await setUp({ printer: 'printer-printing-yours.json' });
  await t.printing.start();
  assert.equal(t.sending.model().view.kind, 'busy');
  t.store.set({ group: OTHER_GROUP });
  t.store.set({ group: GROUP });
  await t.clock.advance(0);
  await t.printerStatus.refresh();
  assert.equal(t.sending.model().view.kind, 'busy');
  await t.clock.advance(60_000);
  await t.printerStatus.refresh();
  assert.equal(t.sending.model().view.kind, 'busy');
  assert.equal(t.sending.model().view.busy.title, 'Shop H2S is busy: printing your other plate.');
});

test('an answer of GET /api/printer/mine asked before a change of group settles nothing after it, even back in the same group', async () => {
  const t = await setUp({ printer: 'printer-printing-yours.json' });
  await t.printing.start();
  // asked in the other group and held; this group's asked after the change back, and refused
  t.server.script('GET', '/api/printer/mine', steps.hold(), steps.report(errorReport('front.group_not_allowed')));
  t.store.set({ group: OTHER_GROUP });
  await t.clock.advance(0);
  t.store.set({ group: GROUP });
  await t.clock.advance(0);
  const held = t.server.made('GET', '/api/printer/mine').find((r) => r.held);
  assert.ok(held, 'the other group\'s ask is held');
  // the other group's answer, naming the delivery job the status names with another slice job
  held.held.release(steps.answer(200, { live: { ...file('printer-mine.json').live, id: ID, slice: 'a0a0a0a0' }, last_print: null }));
  await t.clock.advance(0);
  assert.equal(t.sending.model().view.kind, 'mine', 'the refused ask of the current group leaves the print the page\'s own');
});

test('a change of group while the opening\'s GET /api/printer/mine is unanswered: its answer, the other group\'s, gives neither the note nor "your other plate"; the new group\'s is asked', async () => {
  const t = await setUp({ printer: 'printer-printing-yours.json' });
  t.server.script('GET', '/api/printer/mine', steps.hold(), steps.report(errorReport('front.group_not_allowed')));
  const opening = t.printing.start();
  await t.clock.advance(0);
  t.store.set({ group: OTHER_GROUP });
  await t.clock.advance(0);
  const [held] = t.server.made('GET', '/api/printer/mine');
  held.held.release(steps.answer(200, { ...file('printer-mine.json'), live: null }));
  await opening;
  await t.clock.advance(0);
  assert.equal(t.server.made('GET', '/api/printer/mine').length, 2, 'the new group\'s asked after the opening');
  assert.equal(t.printing.model().note, null, 'the other group\'s last print is never the note');
  assert.equal(t.sending.model().view.kind, 'mine', 'the new group\'s refused: the print stays the page\'s own');
});

test('a refusal of GET /api/printer/mine after a 202 the page could not read keeps the print the page\'s own, and the next status asks again: then the live delivery job of this slice job is followed', async () => {
  const t = await setUp();
  await t.printing.start();
  t.server.script('POST', '/api/printer/deliveries', steps.answer(202, { delivery: null }));
  // the ask after the 202, and the one the status then asks again
  t.server.script('GET', '/api/printer/mine', steps.report(errorReport('front.group_not_allowed')), steps.report(errorReport('front.group_not_allowed')));
  t.server.setPrinter(yours());
  await t.sending.send();
  await t.clock.advance(0);
  await t.printerStatus.refresh();
  await t.clock.advance(0);
  assert.equal(t.server.made('GET', '/api/printer/mine').length, 3, 'the opening\'s, the 202\'s, the status\'s');
  assert.equal(t.sending.model().view.kind, 'mine', 'never "your other plate" about the plate just sent');
  // the next status asked GET /api/printer/mine again, which now answers
  t.server.setMine({ live: { ...file('printer-mine.json').live, id: ID, slice: SLICE, progress: report(10) }, last_print: null });
  t.server.setDelivery(ID, report(11), { slice: SLICE });
  await t.printerStatus.refresh();
  await t.clock.advance(0);
  assert.equal(t.server.made('GET', '/api/printer/mine').length, 4, 'the opening\'s, the 202\'s, the status\'s twice');
  assert.ok(card(t), 'the plate\'s print is followed');
  assert.equal(card(t).id, ID);
});

test('a refusal of GET /api/printer/mine at the opening is asked again at the next status: the user\'s other plate is then "your other plate"', async () => {
  const t = await setUp({ printer: 'printer-printing-yours.json' });
  t.server.script('GET', '/api/printer/mine', steps.report(errorReport('front.group_not_allowed')));
  await t.printing.start();
  assert.equal(t.sending.model().view.kind, 'mine');
  await t.printerStatus.refresh();
  await t.clock.advance(0);
  assert.equal(t.sending.model().view.kind, 'busy');
});

test('the answer to an earlier 202\'s GET /api/printer/mine never ends the wait of a later one', async () => {
  const t = await setUp();
  await t.printing.start();
  t.server.script('GET', '/api/printer/mine', steps.hold(), steps.hold());
  t.printing.sent(SLICE, null);
  await t.clock.advance(0);
  t.printing.sent(SLICE, null);
  await t.clock.advance(0);
  const [first] = t.server.made('GET', '/api/printer/mine').filter((r) => r.held);
  first.held.release(steps.answer(200, { live: null, last_print: null }));
  await t.clock.advance(0);
  t.server.setPrinter(yours());
  t.server.script('GET', '/api/printer/mine', steps.hold());
  await t.printerStatus.refresh();
  assert.equal(t.sending.model().view.kind, 'mine', 'the later 202 still awaits its answer');
});

// ---- the last print and the pairing

test('Unpair drops the user\'s last print: the note goes, and a new pairing never brings back the note or the details\' "Last print finished" line of a print before it', async () => {
  const t = await setUp();
  await t.printing.start();
  await sent(t);
  await feed(t, doneReport(141));
  const endedAt = new Date(t.clock.now()).toISOString();
  const finished = { ...file('printer-free.json').printer, last_print: { ...file('printer-free.json').printer.last_print, sender: { name: 'Alex Chen', you: true }, delivery: ID, ended_at: endedAt } };
  t.server.setPrinter({ printer: finished });
  await t.printerStatus.refresh();
  assert.equal(t.printing.model().note, 'Your print finished at 8:00 pm.');
  await t.clock.advance(60_000);
  t.server.setPrinter(file('printer-unpaired.json'));
  await t.printerStatus.refresh();
  assert.equal(t.printing.model().note, null, 'gone with the pairing');
  assert.equal(t.store.get().printerStatus.unpairedAt, t.clock.now());
  // paired again: the front server's last_print still names the print before the unpairing
  await t.clock.advance(60_000);
  t.server.setPrinter({ printer: finished });
  await t.printerStatus.refresh();
  assert.equal(t.printing.model().note, null);
  const status = t.store.get().printerStatus;
  const notes = detailsOf(status.printer, { now: t.clock.now(), answeredAt: status.answeredAt, unpairedAt: status.unpairedAt, offsetMin: UTC }).rows.map((r) => r.note).filter(Boolean);
  assert.deepEqual(notes, ['Nothing is printing.']);
  // a print that ends on the new pairing is the note again
  const later = { ...finished, last_print: { ...finished.last_print, delivery: 'j00000002', ended_at: new Date(t.clock.now() + 1000).toISOString() } };
  t.server.setPrinter({ printer: later });
  await t.clock.advance(1000);
  await t.printerStatus.refresh();
  assert.equal(t.printing.model().note, 'Your print finished at 8:02 pm.');
});

test('the details leave out every line of a print that ended before the page saw the printer unpaired: finished, no longer followed, failed', () => {
  const free = file('printer-free.json').printer;
  const now = Date.UTC(2026, 10, 28, 20, 0);
  const unpairedAt = Date.UTC(2026, 10, 28, 19, 0);
  const notes = (p, at) => detailsOf(p, { now, unpairedAt: at, offsetMin: UTC }).rows.map((r) => r.note || (r.grid ? 'grid' : null)).filter(Boolean);
  const before = { ...free.last_print, ended_at: '2026-11-28T18:30:00Z' };
  assert.ok(notes({ ...free, last_print: before }).some((n) => n.startsWith('Last print finished')), 'shown without an unpairing seen');
  assert.deepEqual(notes({ ...free, last_print: before }, unpairedAt), ['Nothing is printing.']);
  assert.deepEqual(notes({ ...free, last_print: { ...before, ended: 'stopped_following' } }, unpairedAt), ['Nothing is printing.']);
  assert.deepEqual(notes({ ...free, state: 'failed', last_print: { ...before, ended: 'failed' } }, unpairedAt), [T.FAILED_AT_PRINTER]);
  // a print that ended at the very moment the page saw the unpairing is the earlier pairing's
  const atIt = { ...free.last_print, ended_at: '2026-11-28T19:00:00Z' };
  assert.deepEqual(notes({ ...free, last_print: atIt }, unpairedAt), ['Nothing is printing.']);
  const after = { ...free.last_print, ended_at: '2026-11-28T19:30:00Z' };
  assert.ok(notes({ ...free, last_print: after }, unpairedAt).some((n) => n.startsWith('Last print finished')));
});
