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
import { NEWS_WINDOW_H } from '../src/page-constants.js';
import { createPrinterStatus } from '../src/printer.js';
import { detailsOf, iconOf, stopFollowingOf } from '../src/printer-model.js';
import * as T from '../src/printer-sentences.js';
import { createPrinting, currentCard, printCard, trackOf } from '../src/printing.js';
import { createSending } from '../src/sending.js';
import { createStore } from '../src/state.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer, errorReport, example, printerExample, steps } from './fakes/front_server.js';

const file = printerExample;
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
  remaining_min: undefined, expected_s: undefined, fraction: undefined, printer_stage: undefined, printer_stage_label: undefined,
  printer_stages_seen: undefined, ...fields,
});
const KEPT = { slice: SLICE, expires_at: '2026-11-28T22:00:00Z', expires_in_s: 7200 };
const doneReport = (sequence) => ({ ...file('printer-delivery-done.json').progress, job: ID, sequence, sliced_file_kept: KEPT });
// The contract's failed report (to be built in PR-10: printer-delivery-failed.json), on this job.
const failedReport = (sequence, fields = {}) => ({
  ...report(sequence), state: 'failed', layer: 51, total_layers: 134, percent: 38, remaining_min: undefined,
  printer_stages_seen: ['heating_bed', 'leveling_bed', 'heating_nozzle', 'printing'],
  printer_fault: { code: '0300-4002', message: null, kind: 'print_error' },
  error: errorReport('delivery.print_failed', {
    message: 'The print failed.',
    remedy: 'Look at the printer and clear its screen, then send the print again.',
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

// no test here answers a warning about the build plate (pause-warning.test.js)
const noPicture = () => assert.fail('no picture is asked for');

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

async function setUp({ printer = 'printer-free.json', start = true, offsetMin = UTC } = {}) {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  server.setPrinter(file(printer));
  const store = createStore();
  store.set({ group: GROUP, groups: file('me.json').groups, step: 'send', plate: { filament: 'PETG' } });
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const printerStatus = createPrinterStatus({ api, clock, store });
  const slicing = fakeSlicing();
  const panel = fakePanel();
  const printing = createPrinting({ api, clock, store, slicing, printerStatus, panel, offsetMin, random: () => 0.5, takePicture: noPicture });
  const sending = createSending({ api, clock, store, slicing, printerStatus, printing, offsetMin });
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

test('each of printer delivery\'s ten stages stands under its word of the track', () => {
  // preparing under Preparing, whatever stage of its preparation the printer names, or none
  assert.deepEqual(trackOf({ state: 'running', stage: 'preparing', printer_stage: 'homing' }), { at: 2, mark: 'now' });
  assert.deepEqual(trackOf({ state: 'running', stage: 'preparing', printer_stage: 'leveling_bed', percent: 27 }), { at: 2, mark: 'now' });
  assert.deepEqual(trackOf({ state: 'running', stage: 'preparing' }), { at: 2, mark: 'now' });
  // a wait during the preparation stands under Preparing, amber
  assert.deepEqual(trackOf({ state: 'running', stage: 'waiting_for_person' }, 2), { at: 2, mark: 'wait' });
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

test('the figures kept through a restart are the last the printer gave: a card that has shown only Preparing keeps Preparing and no percent; one never given figures shows none', async () => {
  let t = await setUp();
  await sent(t);
  await feed(t, report(11, { printer_stage: 'heating_bed', printer_stage_label: 'Heating the bed', percent: 0, layer: 0, total_layers: 200, remaining_min: 40 }));
  t.server.restart({ sequence: 5 });
  await t.clock.advance(0);
  let c = card(t);
  assert.equal(c.kind, 'preparing');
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
  assert.deepEqual(c.cells.map((x) => x[0]), ['not known yet', '6:12 pm']);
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
  assert.deepEqual(card(t).cells.map((x) => x[0]), ['not known yet', '6:12 pm'], 'no layer or time the report does not carry');
  await feed(t, failedReport(60, { layer: undefined, total_layers: undefined, percent: undefined }));
  assert.equal(card(t), null);
  assert.equal(t.printing.model().ended.details.find((x) => x[0] === 'Layer reached'), undefined);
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

test('a front server of before `preparing`: its `printing` with a heating stage stands under Preparing, and stays there at the restart\'s first report', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(11, { printer_stage: 'heating_bed', printer_stage_label: 'Heating the bed', percent: 0, layer: 0 }));
  assert.equal(card(t).kind, 'preparing');
  assert.equal(card(t).track[2].state, 'now');
  await feed(t, stage(12, 'printing', { stage_label: 'Printing' }));
  assert.equal(card(t).kind, 'preparing');
  assert.equal(t.sending.model().button.label, 'Preparing…');
});

test('the H2S\'s first real print on the card: Preparing lit through the stages of its preparation, the printer\'s stage named beneath, and the figures it sends shown, 0 included', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, stage(9, 'starting'));
  const preparing = (sequence, name, words, fields = {}) => stage(sequence, 'preparing', {
    stage_label: 'Preparing', printer_stage: name, printer_stage_label: words, fraction: 0.1,
    percent: 0, layer: 0, total_layers: 74, remaining_min: 18, ...fields,
  });
  for (const [sequence, name, words, fields] of [
    [11, 'preparing_chamber', 'Preparing the chamber'], [12, 'homing', 'Homing'],
    [13, 'changing_filament', 'Changing filament'], [14, 'leveling_bed', 'Levelling the bed', { percent: 27, remaining_min: 13 }]]) {
    await feed(t, preparing(sequence, name, words, fields));
    const c = card(t);
    assert.equal(c.kind, 'preparing', name);
    assert.equal(c.head, 'Preparing to print', name);
    assert.deepEqual(c.track.map((s) => s.state), ['done', 'done', 'now', '', ''], name);
    assert.equal(c.stage, `Preparing: ${words}`, name);
    assert.equal(c.pct, '', 'the printer\'s percent of its preparation is not the print\'s');
    assert.equal(c.cells[0][0], '0 of 74', name);
    assert.equal(t.sending.model().button.label, 'Preparing…');
  }
  // (the fake clock stands at 8:00 pm)
  assert.deepEqual(card(t).cells.slice(1, 3), [['13 min', 'time left'], ['8:13 pm', 'expected finish']]);
  await feed(t, stage(15, 'printing', { stage_label: 'Printing', printer_stage: 'printing', printer_stage_label: 'Printing', percent: 27, layer: 0, total_layers: 74, remaining_min: 13, printer_stages_seen: ['preparing_chamber', 'homing', 'printing'] }));
  assert.equal(card(t).kind, 'printing');
  assert.deepEqual(card(t).track.map((s) => s.state), ['done', 'done', 'done', 'now', '']);
  assert.equal(card(t).pct, '27%');
});

test('a card that has shown Preparing keeps its place and its figures through a report with none of the printer\'s word, and a wait then stands under Preparing', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, stage(11, 'preparing', { stage_label: 'Preparing', printer_stage: 'homing', printer_stage_label: 'Homing', layer: 0, total_layers: 74, remaining_min: 18, percent: 0 }));
  // the first report after a restart: `preparing`, no printer_stage, no figure
  await feed(t, stage(12, 'preparing', { stage_label: 'Preparing' }));
  assert.equal(card(t).kind, 'preparing');
  assert.deepEqual(card(t).cells.slice(0, 2), [['0 of 74', 'layer'], ['18 min', 'time left']], 'the kept figures');
  // a front server of before `preparing` restarted: `printing` with none of the printer's word
  await feed(t, stage(13, 'printing', { stage_label: 'Printing' }));
  assert.equal(card(t).track[2].state, 'now', 'where the printer\'s word last put the card');
  // a pause during the preparation: amber under Preparing
  await feed(t, waitingReport(14, { printer_stages_seen: ['homing'], layer: 0, total_layers: 74 }));
  assert.equal(card(t).track[2].state, 'wait');
});

test('another user\'s print against a front server of before `preparing`: its `heating` is a Preparing card', () => {
  const p = file('printer-printing-anothers.json').printer;
  const c = currentCard({ ...p, state: 'heating' }, { answeredAt: 0, offsetMin: UTC });
  assert.equal(c.kind, 'preparing');
  assert.equal(c.head, 'Preparing to print');
  assert.equal(c.track[2].state, 'now');
});

// ---- after Send: the print card

test('an accepted send shows the print card at once: the plate in words, Sending lit, its stage in printer delivery\'s words, when it was sent, Cancel sending; the stream opened, the expiry held', async () => {
  const t = await setUp();
  await sent(t);
  const c = card(t);
  assert.equal(c.file, '2 instances, on Shop H2S');
  assert.equal(c.head, 'Sending to Shop H2S');
  assert.deepEqual(c.track.map((s) => [s.label, s.state]), [['Sending', 'now'], ['Starting', ''], ['Preparing', ''], ['Printing', ''], ['Done', '']]);
  assert.equal(c.stage, ACCEPTED.progress.stage_label);
  assert.deepEqual(c.cells, [['6:12 pm', 'sent at']]);
  assert.equal(c.cancel.offered, true);
  assert.equal(c.cancel.disabled, false);
  assert.equal(c.kind, 'sending');
  assert.equal(t.server.made('GET', EVENTS).length, 1);
  assert.deepEqual(t.slicing.calls.filter((x) => x[0] === 'hold'), [['hold', SLICE]]);
  assert.deepEqual(t.sending.model().button, { label: 'Sending…', disabled: true, caret: true });
});

test('the card follows the delivery job report by report: the share sent while uploading, Starting with no Cancel, Preparing, then Printing with its figures', async () => {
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
  await feed(t, report(11, { stage: 'preparing', stage_label: 'Preparing', printer_stage: 'homing', printer_stage_label: 'Homing', percent: 0, layer: 0 }));
  assert.equal(card(t).head, 'Preparing to print');
  assert.equal(card(t).track[2].state, 'now');
  assert.equal(card(t).pct, '');
  assert.equal(t.sending.model().button.label, 'Preparing…');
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

// The contract's waiting report (to be built in PR-9: printer-delivery-waiting.json), on this job.
const FAULT = { code: '0500-8061', message: 'No print plate detected. Please make sure it is placed correctly.', kind: 'print_error' };
const AT_THE_PRINTER = 'Fix the error showing on the printer\'s screen, then resume the print from the printer\'s screen.';
const waitingReport = (sequence, fields = {}) => stage(sequence, 'waiting_for_person', {
  stage_label: 'The printer is waiting for someone', printer_stages_seen: ['heating_bed'], printer_fault: FAULT, at_the_printer: AT_THE_PRINTER, ...fields,
});

test('waiting for a person: the head "Waiting for a person", the printer\'s own sentence quoted with its code, then what to do at the printer; the track amber under Printing; the button following', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, waitingReport(60, { remaining_min: 41 }));
  const c = card(t);
  assert.equal(c.kind, 'waiting');
  assert.equal(c.head, 'Waiting for a person');
  assert.equal(c.track[3].state, 'wait');
  assert.deepEqual(c.waiting, { what: 'The printer says: "No print plate detected. Please make sure it is placed correctly." (0500-8061)', todo: AT_THE_PRINTER });
  assert.equal(t.sending.model().button.label, 'Waiting for a person…');
  // a stage, never an end: printing goes on
  await feed(t, report(61));
  assert.equal(card(t).waiting, null);
  assert.equal(card(t).kind, 'printing');
});

test('waiting for a person on a code the relay\'s table holds no sentence for, or an empty one: the code with our words that the printer gave none, never a blank, then what to do at the printer', async () => {
  for (const message of [null, '', '   ']) {
    const t = await setUp();
    await sent(t);
    await feed(t, waitingReport(60, { printer_fault: { code: '0500-0200-0003-000A', message, kind: 'health' } }));
    assert.deepEqual(card(t).waiting, { what: 'The printer reports 0500-0200-0003-000A and gives no description of it.', todo: AT_THE_PRINTER });
  }
});

test('waiting for a person with a hint of ours beside the fault: the printer\'s sentence, then our hint marked as ours, then what to do at the printer', async () => {
  const t = await setUp();
  await sent(t);
  const fault = { code: '0500-8086', message: 'Toolhead Camera is dirty, which affects the AI function; please clean the lens surface.', kind: 'print_error', hint: 'This can also mean that something is still on the plate.' };
  await feed(t, waitingReport(60, { printer_fault: fault }));
  assert.deepEqual(card(t).waiting, {
    what: `The printer says: "${fault.message}" (0500-8086)`,
    hint: "PenguinSlicer's note: This can also mean that something is still on the plate.",
    todo: AT_THE_PRINTER,
  });
  // a hint with no fault the page can read is not shown alone
  await feed(t, waitingReport(61, { printer_fault: { ...fault, code: '' } }));
  assert.equal(card(t).waiting.hint, undefined);
});

test('waiting for a person with no fault the page can read: what to do at the printer alone, and without it the stage_label', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, waitingReport(60, { printer_fault: { code: 42 } }));
  assert.deepEqual(card(t).waiting, { what: AT_THE_PRINTER, todo: null });
  await feed(t, waitingReport(61, { printer_fault: undefined, at_the_printer: undefined }));
  assert.deepEqual(card(t).waiting, { what: 'The printer is waiting for someone.', todo: null });
});

test('a waiting card shows no expected finish, keeps the time left, and its line under the stages names no printer stage', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, waitingReport(60, { printer_stage: 'paused_user', printer_stage_label: 'Paused', layer: 30, total_layers: 134, remaining_min: 52 }));
  const c = card(t);
  assert.deepEqual(c.cells.map((x) => x[1]), ['layer', 'time left', 'sent at']);
  assert.deepEqual(c.cells[1], ['52 min', 'time left']);
  assert.equal(c.stage, 'The printer is waiting for someone');
});

test('a figure the relay has not given for this print is left out, never a row of placeholders: with no estimate, "not known yet" once, as the time left', async () => {
  const t = await setUp();
  await sent(t);
  // the start: no figure is this print's yet
  await feed(t, stage(9, 'starting'));
  const notKnown = [['not known yet', 'time left'], ['6:12 pm', 'sent at']];
  assert.deepEqual(card(t).cells, notKnown);
  // the printer reports, its figures withheld (a previous print's left over)
  await feed(t, stage(11, 'printing', { stage_label: 'Printing', printer_stage: 'printing', printer_stage_label: 'Printing', printer_stages_seen: ['printing'] }));
  assert.equal(card(t).kind, 'printing');
  assert.equal(card(t).pct, '');
  assert.deepEqual(card(t).cells, notKnown);
  // the layer given, the time not yet
  await feed(t, stage(12, 'printing', { stage_label: 'Printing', printer_stage: 'printing', percent: 1, layer: 1, total_layers: 200 }));
  assert.deepEqual(card(t).cells, [['1 of 200', 'layer'], ['not known yet', 'time left'], ['6:12 pm', 'sent at']]);
  // a negative remaining_min is not a time either
  await feed(t, report(57, { remaining_min: -5 }));
  assert.deepEqual(card(t).cells.slice(1), notKnown);
  // while the plate is on its way nothing is said of the print's figures
  const u = await setUp();
  await sent(u);
  assert.deepEqual(card(u).cells, [['6:12 pm', 'sent at']]);
});

test('while the printer gives no time left, the card estimates it from the sliced plate\'s own print time, marked as an estimate; the printer\'s own figure replaces it', async () => {
  const t = await setUp();
  // the plate on the step was sliced to print in 2 hours; it was sent at 6:12:30 pm and it is 8:00 pm
  t.slicing.set({ ...t.slicing.model(), details: { summary: { print_time_s: 7200 } } });
  await sent(t);
  await feed(t, stage(9, 'starting'));
  assert.deepEqual(card(t).cells, [['about 13 min', 'time left, estimated'], ['about 8:12 pm', 'expected finish, estimated'], ['6:12 pm', 'sent at']]);
  // the estimate counts down on the page's clock; once its moment is less than a minute ahead it
  // says nothing more, and the time left is not known yet, once
  await t.clock.advance(5 * 60_000);
  assert.deepEqual(card(t).cells[0], ['about 8 min', 'time left, estimated']);
  await t.clock.advance(7 * 60_000);
  assert.deepEqual(card(t).cells, [['not known yet', 'time left'], ['6:12 pm', 'sent at']]);
  // the printer's own time left, and layer, replace the estimate
  await feed(t, stage(12, 'printing', { stage_label: 'Printing', printer_stage: 'printing', percent: 0, layer: 0, total_layers: 74, remaining_min: 18 }));
  assert.deepEqual(card(t).cells, [['0 of 74', 'layer'], ['18 min', 'time left'], ['8:30 pm', 'expected finish'], ['6:12 pm', 'sent at']]);
  // a wait for a person has no estimate: only what the printer gives
  await feed(t, waitingReport(13, { remaining_min: undefined, layer: undefined, total_layers: undefined }));
  assert.deepEqual(card(t).cells, [['6:12 pm', 'sent at']]);
  // another plate on the step than the one sent: no estimate from it
  const u = await setUp();
  await sent(u);
  u.slicing.set({ kind: 'done', slice: 'another', body: { instances: [{}], parts: {} }, details: { summary: { print_time_s: 7200 } } });
  await feed(u, stage(9, 'starting'));
  assert.deepEqual(card(u).cells, [['not known yet', 'time left'], ['6:12 pm', 'sent at']]);
});

test('kept figures through a restart never fill a figure the relay withheld', async () => {
  const t = await setUp();
  await sent(t);
  // the percent given, the layer and the time withheld
  await feed(t, stage(11, 'printing', { stage_label: 'Printing', printer_stage: 'printing', percent: 5 }));
  t.server.restart({ sequence: 5 });
  await t.clock.advance(0);
  const c = card(t);
  assert.equal(c.pct, '5%');
  assert.deepEqual(c.cells.slice(0, 2), [['not known yet', 'time left'], ['6:12 pm', 'sent at']]);
});

test('a step of the printer is ticked only once a stage of it was seen and the print has moved past it', async () => {
  const t = await setUp();
  await sent(t);
  const states = () => card(t).track.map((s) => s.state);
  // printing with no stage of the preparation seen: Preparing is not ticked
  await feed(t, report(57, { printer_stages_seen: ['printing'] }));
  assert.deepEqual(states(), ['done', 'done', '', 'now', '']);
  await feed(t, report(58, { printer_stages_seen: ['heating_bed', 'leveling_bed', 'printing'] }));
  assert.deepEqual(states(), ['done', 'done', 'done', 'now', '']);
  // a pause with only a stage of the preparation seen: Preparing ticked, Printing not
  await feed(t, waitingReport(59, { printer_stages_seen: ['homing'] }));
  assert.deepEqual(states(), ['done', 'done', 'done', 'wait', '']);
  // with nothing seen at all, nothing of the printer's ticked
  await feed(t, waitingReport(60, { printer_stages_seen: [] }));
  assert.deepEqual(states(), ['done', 'done', '', 'wait', '']);
  // the stages seen kept through a report that does not carry them (a restart's first)
  await feed(t, report(61, { printer_stages_seen: ['heating_bed', 'printing'] }));
  await feed(t, stage(62, 'printing', { stage_label: 'Printing' }));
  assert.deepEqual(states(), ['done', 'done', 'done', 'now', '']);
  // a connector that reports no stages: every step before the present one, as before
  assert.deepEqual(trackOf({ state: 'running', stage: 'printing', printer_stage: 'printing' }).at, 3);
  const old = printCard({ id: ID, report: report(57), arrivedAt: 0, sentAt: null, endedAt: null, busy: null, limited: false, cancelGone: false, refusal: null, instances: 2 }, { offsetMin: UTC });
  assert.deepEqual(old.track.map((s) => s.state), ['done', 'done', 'done', 'now', '']);
});

test('the details of the icon leave out a figure the relay has not given, and say the printer\'s own sentence of a wait', () => {
  const p = file('printer-printing-yours.json').printer;
  const withheld = { ...p, current: { ...p.current, percent: null, layer: null, total_layers: null, remaining_min: null } };
  const rows = detailsOf(withheld, { now: 0, offsetMin: UTC }).rows;
  assert.deepEqual(rows, [{ grid: [['Sent by', 'Alex Chen (you)']] }]);
  const waiting = { ...withheld, state: 'waiting_for_person', current: { ...withheld.current, printer_fault: FAULT, at_the_printer: AT_THE_PRINTER } };
  assert.deepEqual(detailsOf(waiting, { now: 0, offsetMin: UTC }).rows.at(-1), { late: `The printer says: "${FAULT.message}" (0500-8061). ${AT_THE_PRINTER}` });
  assert.equal(iconOf(waiting).sentence, 'Shop H2S is waiting for a person');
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

// ---- how the print ended: one line where the last-print note stands (the contract's "How a print
// ended"), in a time zone the test sets: 420 minutes behind UTC, so 8:00 pm UTC is 1:00 pm

const ZONE = 420;
const ended = (t) => t.printing.model().ended;
async function endedWith(r, { before = report(57) } = {}) {
  const t = await setUp({ offsetMin: ZONE });
  await sent(t);
  if (before) await feed(t, before);
  await feed(t, r);
  return t;
}
const stoppedReport = (sequence, by) => ({
  ...report(sequence), state: 'cancelled', stopped_by: by, printer_fault: null, layer: 73, total_layers: 120, percent: 61, sliced_file_kept: KEPT,
  printer_stages_seen: ['heating_bed', 'leveling_bed', 'heating_nozzle', 'printing'],
});

test('finished: "Your print finished at 1:00 pm." in the browser\'s time, no card, no red box', async () => {
  const t = await endedWith(doneReport(141));
  assert.equal(card(t), null);
  assert.equal(ended(t).kind, 'done');
  assert.equal(ended(t).line, 'Your print finished at 1:00 pm.');
  assert.equal(ended(t).fault, null);
  assert.deepEqual(ended(t).details, [], 'a finish is the plain line, no Details');
  assert.equal(t.printing.model().note, 'Your print finished at 1:00 pm.');
});

test('stopped by the user from PenguinSlicer: "Stopped by you at 1:00 pm.", never "Sending cancelled"', async () => {
  const t = await endedWith(stoppedReport(70, { kind: 'user', name: 'Alex Chen', you: true }));
  assert.equal(card(t), null);
  assert.equal(ended(t).line, 'Stopped by you at 1:00 pm.');
  assert.equal(t.panel.notices.length, 0, 'no notification that sending was cancelled');
});

test('stopped by another user of the group: "Stopped by Sam Rivera at 1:00 pm."', async () => {
  const t = await endedWith(stoppedReport(70, { kind: 'user', name: 'Sam Rivera', you: false }));
  assert.equal(ended(t).line, 'Stopped by Sam Rivera at 1:00 pm.');
  assert.equal(t.panel.notices.length, 0);
});

test('stopped at the printer\'s screen: "Stopped at the printer at 1:00 pm."', async () => {
  const t = await endedWith(stoppedReport(70, { kind: 'printer' }));
  assert.equal(ended(t).line, 'Stopped at the printer at 1:00 pm.');
  assert.equal(ended(t).fault, null, 'a cancelling code is the sign of a stop, not a fault');
  assert.equal(t.panel.notices.length, 0);
});

test('failed (delivery.print_failed): "The print failed at 1:00 pm.", then the printer\'s fault quoted; Send comes back for the same sliced plate under the plate-clear line', async () => {
  const t = await endedWith(failedReport(70, { printer_fault: FAULT }));
  t.server.setPrinter(file('printer-failed.json'));
  await t.printerStatus.refresh();
  assert.equal(card(t), null, 'no card and no track');
  assert.equal(ended(t).kind, 'failed');
  assert.equal(ended(t).line, 'The print failed at 1:00 pm.');
  assert.equal(ended(t).fault, `The printer says: "${FAULT.message}" (0500-8061)`);
  assert.equal(ended(t).todo, null);
  assert.deepEqual(t.slicing.calls.filter((x) => x[0] === 'kept'), [['kept', SLICE, KEPT]]);
  const s = t.sending.model();
  assert.equal(s.view.kind, 'ready');
  assert.notEqual(s.view.clearLine, null);
  assert.deepEqual(s.button, { label: 'Send to Shop H2S', disabled: false, caret: true });
  // a code the table holds no sentence for is the code, with our words that the printer gave none
  const u = await endedWith(failedReport(70));
  assert.equal(ended(u).fault, 'The printer reports 0300-4002 and gives no description of it.');
});

test('ended while the printer waited (delivery.print_ended_while_waiting): "The print ended at 1:00 pm while the printer waited.", then the fault quoted', async () => {
  const r = {
    ...waitingReport(70), state: 'failed', layer: 30, total_layers: 134, percent: 23, sliced_file_kept: KEPT,
    error: errorReport('delivery.print_ended_while_waiting', { message: 'The print ended while the printer was waiting for someone.', remedy: 'Look at the printer and clear its screen, then send the print again.', retryable: true }),
  };
  const t = await endedWith(r, { before: waitingReport(60) });
  assert.equal(ended(t).line, 'The print ended at 1:00 pm while the printer waited.');
  assert.doesNotMatch(ended(t).line, /stopped|failed/i);
  assert.equal(ended(t).fault, `The printer says: "${FAULT.message}" (0500-8061)`);
});

test('a send that failed before the print: the error report\'s own sentences', async () => {
  const upload = errorReport('delivery.upload_failed', { message: 'The file could not be sent to the printer.', remedy: 'The printer\'s storage may be full: delete old files at the printer\'s screen, then send again.', retryable: true });
  const t = await endedWith({ ...stage(8, 'uploading'), state: 'failed', error: upload, printer_fault: null, sliced_file_kept: KEPT }, { before: null });
  assert.equal(ended(t).line, upload.message);
  assert.equal(ended(t).todo, upload.remedy);
  assert.equal(ended(t).fault, null);
  assert.deepEqual(ended(t).details, []);
});

test('a real cancel still says Sending cancelled, and is no line', async () => {
  const t = await endedWith({ ...stage(8, 'uploading'), state: 'cancelled', sliced_file_kept: KEPT }, { before: null });
  assert.equal(t.panel.notices.at(-1).what, T.CANCELLED_WHAT('Shop H2S'));
  assert.equal(ended(t), null);
});

test('Details hold the layer the stages and the code', async () => {
  const t = await endedWith(failedReport(70, { printer_fault: FAULT }));
  assert.deepEqual(ended(t).details, [
    ['Layer reached', '51 of 134'],
    ['Stages', 'heating bed, leveling bed, heating nozzle, printing'],
    ['Code', '0500-8061'],
  ]);
  const u = await endedWith(stoppedReport(70, { kind: 'printer' }));
  assert.deepEqual(ended(u).details, [['Layer reached', '73 of 120'], ['Stages', 'heating bed, leveling bed, heating nozzle, printing']]);
});

test('the line comes from the status too: the user\'s own last print, stopped at the printer, with its fault and layer', async () => {
  const t = await setUp({ start: false, offsetMin: ZONE });
  const free = file('printer-free.json').printer;
  t.server.setPrinter({ printer: { ...free, last_print: { ...free.last_print, sender: { name: 'Alex Chen', you: true }, delivery: 'j4e7b1d36', ended: 'stopped', stopped_by: { kind: 'printer' }, error: null, printer_fault: null, ended_at: '2026-11-28T19:50:00Z', layer: 73, total_layers: 120 } } });
  t.printerStatus.start();
  await t.clock.advance(0);
  assert.equal(ended(t).line, 'Stopped at the printer at 12:50 pm.');
  assert.deepEqual(ended(t).details, [['Layer reached', '73 of 120']]);
});

test('the card\'s big figure and bar are the share uploaded while the file goes to the printer; nothing while it is fetched', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, stage(10, 'downloading', { bytes_sent: 500, bytes_total: 1000 }));
  assert.deepEqual([card(t).pct, card(t).bar], ['', 0]);
  await feed(t, stage(11, 'uploading', { bytes_sent: 400, bytes_total: 1000 }));
  assert.deepEqual([card(t).pct, card(t).bar], ['40%', 0.4]);
});

test('Slice again is still offered when the sliced file is gone: the line offers it for a failure whose action is slice_again, which goes to the Preview step and slices', async () => {
  const t = await setUp();
  await sent(t);
  const bad = failedReport(70);
  await feed(t, { ...bad, error: { ...bad.error, action: 'slice_again' }, sliced_file_kept: null });
  assert.equal(ended(t).sliceAgain, true);
  assert.deepEqual(t.slicing.calls.filter((x) => x[0] === 'kept'), [['kept', SLICE, null]], 'the sliced file gone: the Send step shows its expired message with Slice again');
  await t.printing.sliceAgain();
  assert.deepEqual(t.panel.went, ['preview']);
  assert.deepEqual(t.slicing.calls.at(-1), ['sliceAgain']);
  const u = await endedWith(failedReport(70));
  assert.equal(ended(u).sliceAgain, false);
});

test('the line of a failure goes when the plate is sent again', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, failedReport(70));
  assert.equal(ended(t).kind, 'failed');
  await sent(t);
  assert.equal(ended(t), null);
  assert.equal(card(t).kind, 'sending');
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
  await t.clock.advance(NEWS_WINDOW_H * 3_600_000 - 1);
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
  assert.equal(card(t), null);
  assert.equal(ended(t).line, 'The print failed at 8:00 pm.');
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
  assert.equal(card(t), null);
  assert.equal(ended(t).kind, 'failed');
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

test('a print gone quiet at a printer that is offline: the print\'s rows win, the card kept with its greyed figures while the icon says Not connected', async () => {
  const t = await setUp();
  await sent(t);
  await feed(t, report(57));
  t.server.setPrinter(file('printer-gone-quiet.json'));
  await feed(t, report(58, { stale: true, stale_age_s: 154 }));
  await t.printerStatus.refresh();
  assert.equal(iconOf(t.store.get().printerStatus.printer).text, 'Not connected');
  assert.ok(card(t).stale);
  assert.equal(card(t).pct, '38%');
  const s = t.sending.model();
  assert.equal(s.view.kind, 'mine', 'not the offline message');
  assert.equal(s.view.message, null);
  assert.deepEqual(s.button, { label: 'Printing…', disabled: true, caret: true });
});

test('Stop following in the printer details is for any user of the group the delivery job is named to, and only for a print gone quiet', () => {
  const quiet = file('printer-gone-quiet.json').printer;
  assert.equal(stopFollowingOf(quiet), 'j5b20e7c4');
  assert.equal(stopFollowingOf({ ...quiet, current: { ...quiet.current, sender: { name: 'Alex Chen', you: false }, delivery: null } }), null);
  assert.equal(stopFollowingOf({ ...quiet, current: { ...quiet.current, stale: false, stale_age_s: null } }), null);
  assert.equal(stopFollowingOf({ ...quiet, state: 'sending' }), null, 'a plate not yet allowed to start needs Cancel sending');
  assert.equal(stopFollowingOf(file('printer-printing-yours.json').printer), null);
  assert.equal(stopFollowingOf(file('printer-free.json').printer), null);
  assert.equal(stopFollowingOf(null), null);
  assert.equal(stopFollowingOf({ ...quiet, current: { ...quiet.current, sender: { name: 'Alex Chen', you: false } } }), 'j5b20e7c4',
    'another user\'s print, its delivery job named to every user of the group');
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

test('coming back to a print that ended: finished, the last-print note; failed, its line in the same place; the keeping from its final report', async () => {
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
  assert.equal(card(t), null);
  assert.equal(ended(t).line, 'The print failed at 3:58 pm.');
  // on the Send step it is the card of the last print, not the line
  assert.equal(t.printing.model().noteShown, false);
  assert.equal(t.printing.model().outcome.head, 'Print failed');
  assert.equal(t.panel.notices.length, 0);
});

test('at the opening, the user\'s last print that finished is the note on whichever step opens, until the user leaves that step; on the Send step it is the card of the last print', async () => {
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
  assert.equal(t.printing.model().noteShown, false);
  assert.equal(t.printing.model().outcome.head, 'Print finished');
});

// ---- the last ending's honest time on the sender's card and note (the design of Mon 2026-12-07)

// The user's own print as the status gives it after the last ending: `last_print` and the same
// delivery job's `last_ending`, ended a minute ago with `ended_after` as given.
function ownEnding(t, { endedAfterMs, kind = 'done' }) {
  const free = file('printer-free.json').printer;
  const now = t.clock.now();
  const endedAt = new Date(now - 60_000).toISOString();
  const sender = { name: 'Alex Chen', you: true };
  return {
    printer: {
      ...free,
      last_print: { ...free.last_print, sender, delivery: ID, ended: kind, ended_at: endedAt, stopped_by: null, printer_fault: null },
      last_ending: {
        id: ID, ended: kind, from_penguinslicer: true, sender, description: '8 instances of Gusset Plate', delivery: ID,
        stopped_by: null, printer_fault: null, layer: 74, total_layers: 74, ended_at: endedAt,
        ended_after: endedAfterMs === null ? null : new Date(now - 60_000 - endedAfterMs).toISOString(), ended_age_s: 60,
      },
      printer_notice: null,
    },
  };
}

// The status shown once, not asked again: the fake front server's answers do not age, as the
// front server's `ended_age_s` does.
async function shownOwn(options) {
  const t = await setUp({ start: false });
  t.printerStatus.show(ownEnding(t, options).printer);
  return t;
}

test('the sender\'s card and note take the last ending\'s time: a span, and the news window counted from ended_after', async () => {
  const t = await shownOwn({ endedAfterMs: 3 * 3_600_000 });
  assert.equal(t.printing.model().note, 'Your print finished between 4:59 pm and 7:59 pm.');
  const o = t.printing.model().outcome;
  assert.deepEqual(o.cells[0], ['between 4:59 pm and 7:59 pm', 'finished']);
  assert.ok(!o.cells.some(([, label]) => label === 'took'), 'no time it took for a span');
  // the window from ended_after: 12 hours after 4:59 pm
  await t.clock.advance(9 * 3_600_000 - 60_000 - 1);
  assert.notEqual(t.printing.model().note, null);
  await t.clock.advance(1);
  assert.equal(t.printing.model().note, null);
  assert.equal(t.printing.model().outcome, null);
});

test('the sender\'s card and note take the last ending\'s time: a bound, and an exact time on another day names its day', async () => {
  const t = await shownOwn({ endedAfterMs: null });
  assert.equal(t.printing.model().note, 'Your print finished before 7:59 pm.');
  assert.deepEqual(t.printing.model().outcome.cells[0], ['before 7:59 pm', 'finished']);
  // exact, read after midnight: "on Sat"
  const u = await shownOwn({ endedAfterMs: 20_000 });
  assert.equal(u.printing.model().note, 'Your print finished at 7:59 pm.');
  await u.clock.advance(5 * 3_600_000);
  assert.equal(u.printing.model().note, 'Your print finished on Sat 7:59 pm.');
  assert.deepEqual(u.printing.model().outcome.cells[0], ['Sat 7:59 pm', 'finished at']);
});

test('the Send step leaves the ending to the card only while the card tells it: the user\'s own print no longer followed, then seen to fail, leads the plate-clear line', async () => {
  // with the card: no lead, and the step names the ending (for "seen")
  let t = await shownOwn({ endedAfterMs: 20_000, kind: 'failed' });
  assert.equal(t.printing.cardTells(ID), true);
  let v = t.sending.model().view;
  assert.equal(v.clearLine.lead, undefined);
  assert.deepEqual(v.shown, { id: ID, ended: 'failed' });
  // last_print says the page stopped following it: no card, so the line says the ending
  t = await setUp({ start: false });
  const p = ownEnding(t, { endedAfterMs: 20_000, kind: 'failed' }).printer;
  t.printerStatus.show({ ...p, last_print: { ...p.last_print, ended: 'stopped_following' } });
  assert.equal(t.printing.model().outcome, null);
  assert.equal(t.printing.cardTells(ID), false);
  v = t.sending.model().view;
  assert.equal(v.clearLine.lead, 'Your print failed at 7:59 pm.');
  assert.deepEqual(v.shown, { id: ID, ended: 'failed' });
});

test('the sender\'s card and note: a news window set by a test is the one figure', async () => {
  const t = await setUp({ start: false });
  const clock = t.clock;
  const printing = createPrinting({ api: t.api, clock, store: t.store, slicing: t.slicing, printerStatus: t.printerStatus, panel: t.panel, offsetMin: UTC, newsWindowMs: 120_000, takePicture: noPicture });
  t.printerStatus.show(ownEnding(t, { endedAfterMs: 20_000 }).printer);
  assert.equal(printing.model().note, 'Your print finished at 7:59 pm.');
  await clock.advance(60_000);
  assert.equal(printing.model().note, null);
});

// ---- the Send step's card of the user's last print (the owner's testing, Sat 2026-12-05)

test('the card of the last print, from the followed delivery job: how it ended as its head, what was printed, when, how long from the send, and sent at; a full bar for a finish', async () => {
  const t = await setUp();
  await sent(t);
  await t.clock.advance(25 * 60_000);
  await feed(t, doneReport(141));
  const o = t.printing.model().outcome;
  assert.equal(card(t), null);
  assert.deepEqual({ kind: o.kind, head: o.head, what: o.what, bar: o.bar, cells: o.cells, fault: o.fault, details: o.details, samePlate: o.samePlate },
    { kind: 'done', head: 'Print finished', what: '2 instances, on Shop H2S', bar: 1,
      cells: [['8:25 pm', 'finished at'], ['2 h 13 min', 'took'], ['6:12 pm', 'sent at']], fault: null, details: [], samePlate: true });
});

test('the card of the last print says each ending in its head: failed with the printer\'s sentence and the layer reached, stopped by whom, stopped at the printer', async () => {
  let t = await setUp();
  await sent(t);
  await feed(t, failedReport(60, { printer_fault: FAULT }));
  let o = t.printing.model().outcome;
  assert.equal(o.kind, 'failed');
  assert.equal(o.head, 'Print failed');
  assert.equal(o.bar, null);
  assert.equal(o.fault, 'The printer says: "No print plate detected. Please make sure it is placed correctly." (0500-8061)');
  assert.deepEqual(o.cells.map((x) => x[1]), ['ended at', 'took', 'layer reached', 'sent at']);
  assert.deepEqual(o.cells[2], ['51 of 134', 'layer reached']);
  assert.deepEqual(o.details.map((x) => x[0]), ['Stages', 'Code'], 'the layer is a figure of the card, not under Details');
  for (const [by, head] of [[{ kind: 'user', you: true }, 'Stopped by you'], [{ kind: 'user', name: 'Sam Rivera', you: false }, 'Stopped by Sam Rivera'], [{ kind: 'printer' }, 'Stopped at the printer']]) {
    t = await setUp();
    await sent(t);
    await feed(t, { ...report(80), state: 'cancelled', stopped_by: by, sliced_file_kept: KEPT });
    o = t.printing.model().outcome;
    assert.equal(o.kind, 'stopped');
    assert.equal(o.head, head);
  }
  // a send that failed before the print: a short head, printer delivery's sentences under it, no "took"
  t = await setUp();
  await sent(t);
  await t.clock.advance(20 * 60_000);
  await feed(t, failedReport(90, { stage: 'uploading', layer: undefined, total_layers: undefined, printer_fault: null,
    error: errorReport('delivery.upload_failed', { message: 'The file could not be sent to the printer.', remedy: 'Send it again.', retryable: true }) }));
  o = t.printing.model().outcome;
  assert.equal(o.head, 'Print not started');
  assert.equal(o.todo, 'The file could not be sent to the printer. Send it again.');
  assert.equal(o.printed, false);
  assert.deepEqual(o.cells.map((x) => x[1]), ['ended at', 'sent at']);
});

test('across a reload, the card of the last print is built from GET /api/printer/mine and the status: the description, when it was sent and how long it took; another plate on the step says so', async () => {
  const t = await setUp({ start: false });
  t.slicing.set({ kind: 'done', slice: 'another', body: { instances: [{}], parts: {} }, details: {} });
  const mine = file('printer-mine.json');
  t.server.setMine({ live: null, last_print: mine.last_print });
  const free = file('printer-free.json');
  t.server.setPrinter({ printer: { ...free.printer, last_print: { ...free.printer.last_print, sender: { name: 'Alex Chen', you: true },
    delivery: mine.last_print.id, description: '2 instances of Spacer', sent_at: mine.last_print.sent_at, ended_at: mine.last_print.ended_at } } });
  t.printerStatus.start();
  await t.printing.start();
  await t.clock.advance(0);
  const o = t.printing.model().outcome;
  assert.equal(o.head, 'Print finished');
  assert.equal(o.what, '2 instances of Spacer, on Shop H2S');
  assert.deepEqual(o.cells, [['3:58 pm', 'finished at'], ['37 min', 'took'], ['3:20 pm', 'sent at']]);
  assert.equal(o.samePlate, false);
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

test('the Send step of a plate while the same user\'s other plate prints (sent from another tab): its print card from the status, sent by you, Send off, never "Printing…" under a plate never sent', async () => {
  const t = await setUp({ printer: 'printer-printing-yours.json' });
  // before the opening has decided what the page follows, the print may be this plate's own
  assert.equal(t.sending.model().view.kind, 'mine');
  assert.equal(card(t), null);
  await t.printerStatus.refresh();
  assert.equal(t.server.made('GET', '/api/printer/mine').length, 0, 'the opening asks it, not the status before it');
  await t.printing.start();
  const s = t.sending.model();
  assert.equal(s.view.kind, 'busy');
  assert.equal(s.view.line, 'Send comes back when the printer is free; nothing queues.');
  assert.deepEqual(s.button, { label: 'Send to Shop H2S', disabled: true, caret: true });
  assert.equal(s.following, false);
  assert.equal(card(t).file, '8 instances of Gusset Plate, sent by you');
  assert.equal(card(t).pct, '38%');
  assert.equal((await t.sending.send()).ok, false, 'a press sends nothing');
  assert.equal(t.server.made('POST', '/api/printer/deliveries').length, 0);
});

// ---- the card for a user who did not send the print, drawn from the status's `current`

// The contract's printer-printing-anothers.json (to be built in PR-10), as every user of the group sees it.
const anothers = (state = 'printing', current = {}) => {
  const p = file('printer-printing-yours.json').printer;
  return {
    printer: {
      ...p, state, last_print: null,
      current: {
        ...p.current, sender: { name: 'Sam Rivera', you: false }, description: '8 instances of Gusset Plate', delivery: ID,
        sent_at: '2026-11-28T18:12:30Z', percent: 38, sent_percent: null, layer: 76, total_layers: 200, remaining_min: 33,
        printer_stages_seen: ['heating_bed', 'leveling_bed', 'heating_nozzle', 'printing'], printer_fault: null, at_the_printer: null,
        stale: false, stale_age_s: null, ...current,
      },
    },
  };
};

test('another user\'s card shows the same figures as the sender\'s: where the busy card was, on each status answer', async () => {
  const t = await setUp({ printer: 'printer-free.json' });
  t.server.setPrinter(anothers());
  await t.printerStatus.refresh();
  const c = card(t);
  assert.equal(c.id, ID);
  assert.equal(c.kind, 'printing');
  assert.equal(c.head, 'Printing');
  assert.equal(c.file, '8 instances of Gusset Plate, sent by Sam Rivera');
  assert.equal(c.pct, '38%');
  assert.equal(c.bar, 0.38);
  assert.deepEqual(c.track.map((s) => s.state), ['done', 'done', 'done', 'now', '']);
  // the sender's card of the same report
  const own = await setUp();
  await sent(own);
  await feed(own, report(57, { printer_stages_seen: ['heating_bed', 'leveling_bed', 'heating_nozzle', 'printing'] }));
  assert.deepEqual(c.cells, card(own).cells);
  assert.deepEqual(c.track, card(own).track);
  assert.equal(c.cancel.offered, false);
  assert.equal(t.sending.model().view.kind, 'busy');
  // the next answer moves the figures
  t.server.setPrinter(anothers('printing', { percent: 40, layer: 80 }));
  await t.printerStatus.refresh();
  assert.equal(card(t).pct, '40%');
  // waiting: the printer's own words; a figure the relay withholds is left out
  t.server.setPrinter(anothers('waiting_for_person', { printer_fault: FAULT, at_the_printer: AT_THE_PRINTER, layer: null, total_layers: null }));
  await t.printerStatus.refresh();
  assert.equal(card(t).head, 'Waiting for a person');
  assert.deepEqual(card(t).waiting, { what: `The printer says: "${FAULT.message}" (0500-8061)`, todo: AT_THE_PRINTER });
  assert.deepEqual(card(t).cells.map((x) => x[1]), ['time left', 'sent at']);
  // printing with nothing given and no sliced plate of its own to estimate from: "not known yet" once
  t.server.setPrinter(anothers('printing', { layer: null, total_layers: null, remaining_min: null, percent: null }));
  await t.printerStatus.refresh();
  assert.deepEqual(card(t).cells.map((x) => x[0]), ['not known yet', card(t).cells[1][0]]);
  assert.equal(card(t).cells.length, 2);
});

test('Cancel sending from another user cancels: offered while current.state is sending, the delivery job\'s cancel sent, the status asked', async () => {
  const t = await setUp();
  t.server.setDelivery(ID, stage(6, 'uploading', { bytes_sent: 1, bytes_total: 4 }), { slice: 'otherslice' });
  t.server.setPrinter(anothers('sending', { percent: null, layer: null, total_layers: null, remaining_min: null, sent_percent: 25, printer_stages_seen: [] }));
  await t.printerStatus.refresh();
  const c = card(t);
  assert.equal(c.kind, 'sending');
  assert.equal(c.head, 'Sending to Shop H2S');
  assert.equal(c.pct, '25%');
  assert.deepEqual(c.cancel, { offered: true, disabled: false, label: 'Cancel sending' });
  const asked = t.server.made('GET', '/api/printer').length;
  const outcome = await t.printing.cancel();
  assert.equal(outcome.ok, true);
  await t.clock.advance(0);
  assert.equal(t.server.made('POST', `/api/printer/deliveries/${ID}/cancel`).length, 1);
  assert.ok(t.server.made('GET', '/api/printer').length > asked, 'the status asked');
  // once the relay allowed the start, no Cancel sending
  t.server.setPrinter(anothers('starting', { percent: null, layer: null, total_layers: null, remaining_min: null }));
  await t.printerStatus.refresh();
  assert.equal(card(t).cancel.offered, false);
});

test('Cancel sending from another user refused too late: the sentence on the card, Cancel sending gone for that delivery job', async () => {
  const t = await setUp();
  t.server.setDelivery(ID, stage(6, 'uploading', { bytes_sent: 1, bytes_total: 4 }), { slice: 'otherslice' });
  t.server.setPrinter(anothers('sending', { percent: null, layer: null, total_layers: null, remaining_min: null }));
  await t.printerStatus.refresh();
  t.server.refuse('cancel', 'delivery.cancel_too_late');
  assert.equal((await t.printing.cancel()).ok, false);
  assert.equal(card(t).cancel.offered, false);
  assert.equal(card(t).refusal.kind, 'warn');
  assert.equal(card(t).refusal.what, file('printer-cancel-too-late.json').message);
});

test('another user\'s card goes when the print ends, Send is offered, and that user sees no ended line', async () => {
  const t = await setUp();
  t.server.setPrinter(anothers());
  await t.printerStatus.refresh();
  assert.ok(card(t));
  const free = file('printer-free.json').printer;
  t.server.setPrinter({ printer: { ...free, last_print: { ...free.last_print, sender: { name: 'Sam Rivera', you: false }, delivery: ID, ended: 'stopped', stopped_by: { kind: 'printer' }, ended_at: '2026-11-28T19:59:00Z' } } });
  await t.printerStatus.refresh();
  assert.equal(card(t), null);
  assert.equal(ended(t), null);
  assert.equal(t.sending.model().view.kind, 'ready');
  assert.equal(t.sending.model().button.disabled, false);
});

test('a print started at the printer has a card and no name: no sender, no description, no Cancel sending', async () => {
  const t = await setUp();
  t.server.setPrinter(anothers('printing', { from_penguinslicer: false, sender: null, description: null, delivery: null, sent_at: null, percent: 12, layer: 9, total_layers: 160, remaining_min: 95 }));
  await t.printerStatus.refresh();
  const c = card(t);
  assert.equal(c.id, null);
  assert.equal(c.file, 'Started at the printer, not from PenguinSlicer.');
  assert.equal(c.pct, '12%');
  assert.deepEqual(c.cells.map((x) => x[1]), ['layer', 'time left', 'expected finish']);
  assert.equal(c.cancel.offered, false);
  assert.equal(c.stop.offered, false);
});

test('another user\'s print gone quiet: the quiet line, and Stop following offered to any user of the group', async () => {
  const t = await setUp();
  t.server.setDelivery(ID, report(58, { stale: true, stale_age_s: 60 }), { slice: 'otherslice' });
  t.server.setPrinter(anothers('printing', { stale: true, stale_age_s: 60 }));
  await t.printerStatus.refresh();
  const c = card(t);
  assert.equal(c.stale, 'No news from Shop H2S since 7:59 pm. The print may still be running; these figures are from then.');
  assert.equal(c.stop.offered, true);
  assert.equal((await t.printing.stopFollowing(c.id)).ok, true);
  assert.equal(t.server.made('POST', `/api/printer/deliveries/${ID}/stop-following`).length, 1);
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
  assert.equal(card(t).file, '8 instances of Gusset Plate, sent by you');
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
  assert.equal(card(t).file, '8 instances of Gusset Plate, sent by you');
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

// ---- Stop print (wizard/README-details.md, "After Send", "Stop print"; the contract's "Stopping a
// print", to be built in PR-11: the shapes built inline from its examples, not read)

const STOP = '/api/printer/print-stop';
const WATCH_ID = 'w2b7e40c9d1a85f36';
// The status of the user's own followed print in `state`, with the fields of a print stop.
const ownStatus = (state, current = {}, printer = {}) => yours({
  state, ...printer,
  current: { sender: { name: 'Alex Chen', you: true }, print: ID, stop_offered: state !== 'sending', print_stop: null, ...current },
});
const printStopOf = (state, fields = {}) => ({ state, by: { name: 'Sam Rivera', you: false }, asked_at: '2026-11-28T18:40:02Z', error: null, ...fields });
const LAPSED = errorReport('delivery.print_stop_lapsed', {
  message: 'The print could not be stopped from here.', remedy: 'Stop it at the printer\'s screen.', retryable: true,
});
const NOT_STOPPED = errorReport('delivery.printer_did_not_stop', {
  message: 'The printer did not stop.', remedy: 'Stop the print at the printer\'s screen.', retryable: true,
});
const buttons = (c) => [c.cancel.offered && 'cancel', c.printStop.offered && 'stop print'].filter(Boolean);
async function printingWithStop(t, current = {}) {
  await sent(t);
  await feed(t, report(57));
  t.server.setPrinter(ownStatus('printing', current));
  await t.printerStatus.refresh();
}

test('from Send to the print\'s end the card offers exactly one of Cancel sending and Stop print, with a connector that can stop', async () => {
  const t = await setUp();
  await sent(t);
  t.server.setPrinter(ownStatus('sending'));
  await t.printerStatus.refresh();
  assert.deepEqual(buttons(card(t)), ['cancel'], 'sent');
  await feed(t, stage(6, 'uploading', { bytes_sent: 1, bytes_total: 4 }));
  assert.deepEqual(buttons(card(t)), ['cancel'], 'uploading');
  // the start allowed: the report says so before the status does; Stop print stands, off, and
  // the status is asked at once
  const asked = t.server.made('GET', '/api/printer').length;
  await feed(t, stage(9, 'starting'));
  assert.deepEqual(buttons(card(t)), ['stop print'], 'starting, the status not yet');
  assert.equal(card(t).printStop.disabled, true);
  assert.ok(t.server.made('GET', '/api/printer').length > asked, 'the status asked when the start is allowed');
  for (const [state, r] of [
    ['starting', stage(10, 'starting')],
    ['heating', report(11, { printer_stage: 'heating_bed', printer_stage_label: 'Heating the bed', percent: 0, layer: 0 })],
    ['printing', report(57)],
    ['waiting_for_person', waitingReport(60)],
  ]) {
    await feed(t, r);
    t.server.setPrinter(ownStatus(state));
    await t.printerStatus.refresh();
    assert.deepEqual(buttons(card(t)), ['stop print'], state);
    assert.deepEqual(card(t).printStop, { ...card(t).printStop, offered: true, disabled: false, label: 'Stop print', print: ID });
  }
  await feed(t, doneReport(141));
  assert.equal(card(t), null);
});

test('no Stop print without stop_offered: a connector that cannot stop leaves only Cancel sending before the start, and nothing after', async () => {
  const outdated = { connector: { version: '1.0.0', outdated: true } };
  const t = await setUp();
  await sent(t);
  t.server.setPrinter(ownStatus('sending', { stop_offered: false }, outdated));
  await t.printerStatus.refresh();
  await feed(t, stage(9, 'starting'));
  assert.deepEqual(buttons(card(t)), [], 'never pending for a connector that is out of date');
  t.server.setPrinter(ownStatus('printing', { stop_offered: false }, outdated));
  await t.printerStatus.refresh();
  await feed(t, report(57));
  assert.deepEqual(buttons(card(t)), []);
  assert.equal((await t.printing.stopPrint()).ok, false);
  assert.equal(t.server.made('POST', STOP).length, 0);
  // another user's print, and one started at the printer whose watch the connector has not named
  const o = await setUp();
  o.server.setPrinter(anothers('printing', { print: ID, stop_offered: false, print_stop: null }));
  await o.printerStatus.refresh();
  assert.equal(card(o).printStop.offered, false);
  o.server.setPrinter(anothers('printing', { from_penguinslicer: false, sender: null, description: null, delivery: null, print: null, stop_offered: false, print_stop: null }));
  await o.printerStatus.refresh();
  assert.equal(card(o).printStop.offered, false);
});

test('Stop print asks first, in the words of whose print it is: your print, another user\'s, one started at the printer', async () => {
  const t = await setUp();
  await printingWithStop(t);
  assert.equal(card(t).printStop.question, 'Stop your print of 8 instances of Gusset Plate? This cannot be undone.');
  const o = await setUp();
  o.server.setPrinter(anothers('printing', { print: ID, stop_offered: true, print_stop: null }));
  await o.printerStatus.refresh();
  assert.equal(card(o).printStop.question, 'Stop Sam Rivera\'s print of 8 instances of Gusset Plate? This cannot be undone.');
  o.server.setPrinter(anothers('printing', { from_penguinslicer: false, sender: null, description: null, delivery: null, print: WATCH_ID, stop_offered: true, print_stop: null }));
  await o.printerStatus.refresh();
  assert.equal(card(o).printStop.question, 'Stop the print that was started at the printer? This cannot be undone.');
  assert.equal(card(o).printStop.print, WATCH_ID);
  assert.equal(o.server.made('POST', STOP).length, 0, 'nothing is sent by asking');
  // Stop following's question no longer says a print is stopped only at the printer's screen
  assert.ok(!/printer's screen/.test(T.STOP_QUESTION));
});

test('Stop print pressed: the print stop asked with the card\'s print, "Stopping…" and off while it is asked, given or sent, then the print ends stopped by you', async () => {
  const t = await setUp({ offsetMin: ZONE });
  await printingWithStop(t);
  const outcome = await t.printing.stopPrint();
  assert.equal(outcome.ok, true);
  const made = t.server.made('POST', STOP);
  assert.equal(made.length, 1);
  assert.deepEqual(JSON.parse(made[0].body), { print: ID });
  assert.equal(made[0].headers['x-penguinslicer-wizard'], '1');
  await t.clock.advance(0);
  assert.deepEqual([card(t).printStop.offered, card(t).printStop.disabled, card(t).printStop.label], [true, true, 'Stopping…']);
  assert.deepEqual(buttons(card(t)), ['stop print']);
  assert.equal((await t.printing.stopPrint()).ok, false, 'no second press');
  assert.equal(t.server.made('POST', STOP).length, 1);
  for (const state of ['given', 'sent']) {
    t.server.setPrinter(ownStatus('printing', { print_stop: printStopOf(state, { by: { name: 'Alex Chen', you: true } }) }));
    await t.printerStatus.refresh();
    assert.equal(card(t).printStop.label, 'Stopping…', state);
    assert.equal(card(t).printStop.disabled, true, state);
  }
  t.server.setPrinter(file('printer-free.json'));
  await feed(t, stoppedReport(70, { kind: 'user', name: 'Alex Chen', you: true }));
  assert.equal(card(t), null);
  assert.equal(ended(t).line, 'Stopped by you at 1:00 pm.');
});

test('a print stop that lapsed or that the printer did not obey: the relay\'s sentences in amber, and Stop print back to press again', async () => {
  for (const [state, error] of [['lapsed', LAPSED], ['not_stopped', NOT_STOPPED]]) {
    const t = await setUp();
    await printingWithStop(t, { print_stop: printStopOf(state, { error }) });
    const c = card(t);
    assert.deepEqual(c.stopNote, { kind: 'warn', what: error.message, todo: error.remedy }, state);
    assert.deepEqual([c.printStop.offered, c.printStop.disabled, c.printStop.label], [true, false, 'Stop print'], state);
    assert.equal((await t.printing.stopPrint()).ok, true, state);
    await t.clock.advance(0);
    assert.equal(card(t).printStop.label, 'Stopping…', state);
    assert.equal(card(t).stopNote, null, state);
  }
  // the same from the delivery job's report, when the status has not said it yet
  const t = await setUp();
  await printingWithStop(t);
  await feed(t, report(58, { print_stop: printStopOf('lapsed', { error: LAPSED }) }));
  assert.equal(card(t).stopNote.what, LAPSED.message);
  // one print stop, the report still saying asked and the status lapsed: the further on is shown
  const u = await setUp();
  await printingWithStop(u);
  await feed(u, report(58, { print_stop: printStopOf('asked') }));
  assert.equal(card(u).printStop.label, 'Stopping…');
  u.server.setPrinter(ownStatus('printing', { print_stop: printStopOf('lapsed', { error: LAPSED }) }));
  await u.printerStatus.refresh();
  assert.equal(card(u).printStop.label, 'Stop print');
  assert.equal(card(u).stopNote.what, LAPSED.message);
});

test('a print stop asked before a restart of the front server still reads Stopping… after it', async () => {
  const t = await setUp();
  await printingWithStop(t, { print_stop: printStopOf('asked') });
  t.server.restart({ sequence: 40 });
  await t.clock.advance(0);
  await t.printerStatus.refresh();
  assert.equal(t.server.made('GET', EVENTS).length, 2);
  assert.equal(card(t).printStop.label, 'Stopping…');
  assert.equal(card(t).printStop.disabled, true);
});

test('another user stops a print: Stop print on their card names its print, then Stopping…', async () => {
  for (const [current, print] of [[{ print: ID }, ID], [{ from_penguinslicer: false, sender: null, description: null, delivery: null, print: WATCH_ID }, WATCH_ID]]) {
    const t = await setUp();
    if (current.delivery !== null) t.server.setDelivery(ID, report(57), { slice: 'otherslice' });
    t.server.setPrinter(anothers('printing', { stop_offered: true, print_stop: null, ...current }));
    await t.printerStatus.refresh();
    assert.deepEqual(buttons(card(t)), ['stop print']);
    assert.equal((await t.printing.stopPrint()).ok, true, print);
    assert.deepEqual(JSON.parse(t.server.made('POST', STOP)[0].body), { print });
    await t.clock.advance(0);
    assert.equal(card(t).printStop.label, 'Stopping…', print);
  }
  // before the start: Cancel sending, never Stop print, on another user's card
  const t = await setUp();
  t.server.setDelivery(ID, stage(6, 'uploading', { bytes_sent: 1, bytes_total: 4 }), { slice: 'otherslice' });
  t.server.setPrinter(anothers('sending', { percent: null, layer: null, total_layers: null, remaining_min: null, print: ID, stop_offered: false, print_stop: null }));
  await t.printerStatus.refresh();
  assert.deepEqual(buttons(card(t)), ['cancel']);
});

test('Stop print refused: nothing printing, and a connector that cannot stop, each its sentence on the card; the latter takes Stop print away', async () => {
  let t = await setUp();
  await printingWithStop(t);
  const asked = t.server.made('GET', '/api/printer').length;
  t.server.refuse('print_stop', 'delivery.nothing_printing');
  assert.equal((await t.printing.stopPrint()).ok, false);
  await t.clock.advance(0);
  assert.equal(card(t).stopNote.kind, 'warn');
  assert.equal(typeof card(t).stopNote.what, 'string');
  assert.ok(t.server.made('GET', '/api/printer').length > asked, 'the status asked');
  assert.equal(card(t).printStop.offered, true);
  t = await setUp();
  await printingWithStop(t);
  t.server.refuse('print_stop', 'delivery.print_stop_unavailable');
  await t.printing.stopPrint();
  await t.clock.advance(0);
  assert.equal(card(t).printStop.offered, false, 'Stop print goes');
  assert.equal(card(t).stopNote.kind, 'warn');
});

test('Stop print refused as already finished shows how the print ended; as not started offers Cancel sending; as unknown asks the user\'s own jobs', async () => {
  let t = await setUp();
  await printingWithStop(t);
  t.server.refuse('print_stop', 'delivery.already_finished');
  t.server.setDelivery(ID, doneReport(141), { slice: SLICE });
  t.server.setPrinter(file('printer-free.json'));
  await t.printing.stopPrint();
  await t.clock.advance(0);
  assert.equal(card(t), null);
  assert.ok(t.printing.model().note);
  t = await setUp();
  await sent(t);
  await feed(t, stage(9, 'starting'));
  t.server.setPrinter(ownStatus('starting'));
  await t.printerStatus.refresh();
  t.server.refuse('print_stop', 'delivery.not_started');
  t.server.setDelivery(ID, stage(10, 'uploading'), { slice: SLICE });
  await t.printing.stopPrint();
  await t.clock.advance(0);
  assert.deepEqual(buttons(card(t)), ['cancel']);
  t = await setUp();
  await printingWithStop(t);
  t.server.refuse('print_stop', 'front.delivery_unknown');
  await t.printing.stopPrint();
  await t.clock.advance(0);
  assert.ok(t.server.made('GET', '/api/printer/mine').length >= 1);
});

test('Stop print refused by the rate limit: its sentence where Stop print is, the button off for the wait, nothing sent meanwhile', async () => {
  const t = await setUp();
  await printingWithStop(t);
  t.server.refuse('print_stop', 'delivery.rate_limited', { retryAfter: 20 });
  assert.equal((await t.printing.stopPrint()).ok, false);
  assert.equal(card(t).stopNote.kind, 'error');
  assert.equal(card(t).stopNote.todo, 'Wait 20 seconds, then try again.');
  assert.equal(card(t).printStop.disabled, true);
  assert.equal((await t.printing.stopPrint()).ok, false);
  assert.equal(t.server.made('POST', STOP).length, 1);
  await t.clock.advance(20_000);
  assert.equal(card(t).printStop.disabled, false);
  assert.equal(card(t).stopNote, null);
  // another user's card, alike
  const o = await setUp();
  o.server.setPrinter(anothers('printing', { print: ID, stop_offered: true, print_stop: null }));
  await o.printerStatus.refresh();
  o.server.refuse('print_stop', 'delivery.rate_limited', { retryAfter: 5 });
  await o.printing.stopPrint();
  assert.equal(card(o).printStop.disabled, true);
  await o.clock.advance(5_000);
  assert.equal(card(o).printStop.disabled, false);
});
