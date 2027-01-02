// Submitting and following a plate, and every slice failure (src/slicing.js;
// wizard/README-details.md, "The Preview step": "Submitting a plate", "The slicing card", "While
// the slice service is stopping", "No room to wait", "When a slice fails", "Orca's own sentence
// under Details"). Each row of those tables is reached on purpose here from the fake front server,
// on the fake clock, with the real storage module over the fakes of the browser's storage; the
// Settings and Layout steps are stood in for by what the Preview step asks of them.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { RECONNECTED_LINE_S, SLICED_FILE_KEEP_S, STREAM_SILENT_S } from '../src/page-constants.js';
import { readFileSync } from 'node:fs';

import { SERVICE_CODES, failureButtons, createSlicing, isServiceFailure } from '../src/slicing.js';
import * as T from '../src/slicing-sentences.js';
import { createStore } from '../src/state.js';
import { errorReport, events, example, steps } from './fakes/front_server.js';
import {
  A, B, EVENTS, JOB, S, accepted, doneReport, failedReport, feedStream, hex, openPage, progress,
} from './fakes/preview-page.js';

// ---- submitting

test('entering the Preview step submits the plate configuration, with the plate\'s id and a new submission value', async () => {
  const page = await openPage();
  page.server.script('POST', '/api/slices', steps.answer(202, accepted()));
  feedStream(page);
  await page.enter();
  const [sent] = page.submissions();
  assert.equal(sent.plate_id, 'plate-1');
  assert.equal(sent.submission_id, 'id-1');
  assert.deepEqual(Object.keys(sent), ['plate_id', 'submission_id', 'parts', 'instances', 'printer', 'filament', 'process', 'overrides', 'local_time']);
  assert.deepEqual(sent.parts, { p1: { name: 'Bracket', sha256: hex(A), units: 'mm' }, p2: { name: 'Spacer', sha256: hex(B), units: 'in' } });
  assert.deepEqual(sent.instances, [
    { ref: 'p1', orientation: '+z', angle: 0, x: 80, y: 80 },
    { ref: 'p1', orientation: '+z', angle: 90, x: 150, y: 80 },
    { ref: 'p2', orientation: '+z', angle: 0, x: 240, y: 200 },
  ]);
  // the profile's own overrides, PETG · Structural of the built-in default
  assert.deepEqual(sent.overrides, example('configuration-default.json').filaments[0].profiles[0].overrides);
  assert.equal(sent.local_time.length, 13);
  const request = page.server.made('POST', '/api/slices')[0];
  assert.equal(request.headers['x-penguinslicer-wizard'], '1');
  const kept = page.storage.plate().slice;
  assert.equal(kept.id, JOB);
  assert.equal(kept.submission_id, 'id-1');
  assert.equal(typeof kept.fingerprint, 'string');
  assert.equal(kept.submitted_ms, page.clock.now());
  assert.equal(page.view().kind, 'card');
  assert.equal(page.card().stage, T.WAITING_AHEAD(2));
  assert.equal(page.server.made('GET', EVENTS).length, 1);
});

test('the user\'s changes ride on the profile\'s own overrides', async () => {
  const page = await openPage({ changes: { wall_loops: '3', layer_height: '0.16' } });
  await page.enter();
  const own = example('configuration-default.json').filaments[0].profiles[0].overrides;
  assert.deepEqual(page.submissions()[0].overrides, { ...own, wall_loops: '3', layer_height: '0.16' });
});

test('a submission whose answer was lost is repeated with the same value, and one slice job is followed', async () => {
  const page = await openPage();
  page.server.script('POST', '/api/slices', steps.drop(), steps.answer(202, accepted()));
  feedStream(page);
  await page.enter();
  await page.clock.advance(1 * S);
  const sent = page.submissions();
  assert.equal(sent.length, 2);
  assert.equal(sent[0].submission_id, sent[1].submission_id);
  assert.equal(page.server.made('GET', EVENTS).length, 1);
});

test('front.too_many_requests and front.slice_unreachable are retried quietly with the same value', async () => {
  const page = await openPage();
  page.server.script('POST', '/api/slices', steps.report(errorReport('front.too_many_requests'), { retryAfter: 3 }), steps.report(errorReport('front.slice_unreachable')), steps.answer(202, accepted()));
  feedStream(page);
  await page.enter();
  await page.clock.advance(10 * S);
  const sent = page.submissions();
  assert.equal(sent.length, 3);
  assert.equal(new Set(sent.map((s) => s.submission_id)).size, 1);
  assert.equal(page.view().kind, 'card');
});

test('coming back to a plate unchanged submits nothing; a changed plate submits anew and the old slice is not followed', async () => {
  const page = await openPage();
  const first = feedStream(page, events.progress(progress()));
  await page.enter();
  await page.leave();
  await page.enter();
  assert.equal(page.submissions().length, 1);
  await page.leave();
  const plate = page.storage.plate();
  await page.storage.update({ instances: plate.instances.map((i, n) => (n === 0 ? { ...i, x: 90 } : i)) });
  feedStream(page);
  await page.enter();
  const sent = page.submissions();
  assert.equal(sent.length, 2);
  assert.equal(sent[1].plate_id, sent[0].plate_id);
  assert.notEqual(sent[1].submission_id, sent[0].submission_id);
  assert.equal(first.aborted, true);
});

test('a slice goes on when the user leaves the step: the page keeps following it', async () => {
  const page = await openPage();
  const feed = feedStream(page, events.progress(progress()));
  await page.enter();
  await page.leave('parts');
  feed.send(events.progress(doneReport()));
  await page.clock.advance(0);
  assert.equal(page.view().kind, 'done');
  assert.equal(page.store.get().sliced, true);
});

test('parts the slice service no longer holds are uploaded again from the browser\'s storage and the plate submitted again with the same value', async () => {
  const page = await openPage();
  const missing = errorReport('slice.part_missing', { action: 'refresh_parts', where: { stage: 'checking', missing_parts: [{ key: 'p1', sha256: hex(A), units: 'mm' }, { key: 'p2', sha256: hex(B), units: 'in' }] } });
  page.server.script('POST', '/api/slices', steps.report(missing, { status: 422 }), steps.answer(202, accepted()));
  feedStream(page);
  await page.enter();
  const uploads = page.server.made('POST', '/api/parts');
  assert.deepEqual(uploads.map((r) => r.path), ['/api/parts?units=mm', '/api/parts?units=in']);
  assert.deepEqual(new Uint8Array(uploads[0].body), new Uint8Array(A));
  assert.deepEqual(new Uint8Array(uploads[1].body), new Uint8Array(B));
  const sent = page.submissions();
  assert.equal(sent.length, 2);
  assert.equal(sent[1].submission_id, sent[0].submission_id);
  assert.equal(page.view().kind, 'card');
});

test('a second slice.part_missing is handled the same; a third is shown and reported, so that it never loops', async () => {
  const page = await openPage();
  const missing = errorReport('slice.part_missing', { action: 'refresh_parts', where: { stage: 'checking', missing_parts: [{ key: 'p1', sha256: hex(A), units: 'mm' }] } });
  page.server.script('POST', '/api/slices', ...[1, 2, 3].map(() => steps.report(missing, { status: 422 })));
  await page.enter();
  await page.clock.advance(60 * S);
  assert.equal(page.submissions().length, 3);
  assert.equal(page.server.made('POST', '/api/parts').length, 2);
  assert.equal(page.view().kind, 'failed');
  assert.equal(page.view().what, missing.message);
  assert.deepEqual(page.reports.map((r) => r.what), ['page_failed']);
});

test('slice.part_missing with no list of parts is a fault of the page, a failure of the service, shown and reported', async () => {
  const page = await openPage();
  page.server.script('POST', '/api/slices', steps.report(errorReport('slice.part_missing'), { status: 422 }));
  await page.enter();
  assert.equal(page.view().kind, 'failed');
  assert.deepEqual(page.view().actions.map((a) => a.id), []);                // not retryable: no button
  assert.deepEqual(page.reports.map((r) => r.what), ['page_failed']);
  assert.equal(page.server.made('POST', '/api/parts').length, 0);
});

test('a part to upload again that the upload refuses is that refusal, shown', async () => {
  const page = await openPage();
  const missing = errorReport('slice.part_missing', { where: { stage: 'checking', missing_parts: [{ key: 'p1', sha256: hex(A), units: 'mm' }] } });
  page.server.script('POST', '/api/slices', steps.report(missing, { status: 422 }));
  page.server.script('POST', '/api/parts', steps.report(errorReport('slice.part_too_large'), { status: 422 }));
  await page.enter();
  assert.equal(page.view().kind, 'failed');
  assert.equal(page.view().report.code, 'slice.part_too_large');
});

test('a part uploaded again whose record names another hash is uploaded once more; twice is the wizard\'s bad answer, shown and reported', async () => {
  const page = await openPage();
  const missing = errorReport('slice.part_missing', { where: { stage: 'checking', missing_parts: [{ key: 'p1', sha256: hex(A), units: 'mm' }] } });
  const other = { ...example('wizard-front/part-record.json'), sha256: 'e'.repeat(64), units: 'mm', warnings: [] };
  page.server.script('POST', '/api/slices', steps.report(missing, { status: 422 }));
  page.server.script('POST', '/api/parts', steps.answer(201, other), steps.answer(201, { ...other, sha256: hex(A), units: 'in' }));
  await page.enter();
  assert.equal(page.server.made('POST', '/api/parts').length, 2);
  assert.equal(page.submissions().length, 1);
  assert.equal(page.view().kind, 'failed');
  assert.equal(page.view().report.code, 'wizard.bad_answer');
  assert.deepEqual(page.reports.map((r) => r.what), ['page_failed']);
});

test('a part uploaded again whose first record names another hash and whose second is right: the plate is submitted again', async () => {
  const page = await openPage();
  const missing = errorReport('slice.part_missing', { where: { stage: 'checking', missing_parts: [{ key: 'p1', sha256: hex(A), units: 'mm' }] } });
  const other = { ...example('wizard-front/part-record.json'), sha256: 'e'.repeat(64), units: 'mm', warnings: [] };
  page.server.script('POST', '/api/slices', steps.report(missing, { status: 422 }));
  page.server.script('POST', '/api/parts', steps.answer(201, other));
  feedStream(page);
  await page.enter();
  assert.equal(page.server.made('POST', '/api/parts').length, 2);
  assert.equal(page.submissions().length, 2);
  assert.equal(page.view().kind, 'card');
});

test('a missing part whose bytes the browser no longer holds shows the slice service\'s own sentences', async () => {
  const page = await openPage();
  const missing = errorReport('slice.part_missing', { where: { stage: 'checking', missing_parts: [{ key: 'p9', sha256: 'f'.repeat(64), units: 'mm' }] } });
  page.server.script('POST', '/api/slices', steps.report(missing, { status: 422 }));
  await page.enter();
  assert.equal(page.view().kind, 'failed');
  assert.equal(page.view().what, missing.message);
  assert.equal(page.view().todo, missing.remedy);
});

test('a body over 1 MB is not sent: a failure of the service in the service\'s words, its figures in the detail only, no button', async () => {
  const page = await openPage();
  await page.storage.update({ parts: page.storage.plate().parts.map((p) => ({ ...p, name: 'n' })), settings: { filament: 'PETG', profile: 'Structural', changes: { filename_format: 'x'.repeat(1_100_000) } } });
  await page.enter();
  assert.equal(page.submissions().length, 0);
  const view = page.view();
  assert.equal(view.kind, 'failed');
  assert.equal(view.report.code, 'wizard.plate_configuration_over_size');
  assert.equal(view.what, 'Something went wrong inside PenguinSlicer.');
  assert.equal(view.todo, 'Tell PenguinSlicer developers what you were doing when it happened.');
  assert.match(view.report.detail, /^plate configuration \d+ bytes, cap 1048576$/);
  assert.deepEqual(view.actions.map((a) => a.id), []);
});

test('a plate whose profile the configuration no longer offers is not sent: Back to Settings', async () => {
  const page = await openPage();
  await page.storage.update({ settings: { filament: 'Nylon', profile: 'Standard', changes: {} } });
  await page.enter();
  assert.equal(page.submissions().length, 0);
  assert.equal(page.view().report.code, 'wizard.plate_not_ready');
  assert.deepEqual(page.view().actions.map((a) => a.id), ['settings']);
});

test('a configuration still worked out for the printer type before the plate\'s is never sent to that printer type', async () => {
  const page = await openPage();
  const h2s = { printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' };
  page.store.set({ configurationFor: h2s, plate: { sliceFor: { printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' } } });
  await page.enter();
  assert.equal(page.submissions().length, 0);
  assert.equal(page.view().report.code, 'wizard.plate_not_ready');
  // worked out for it, the plate is sent
  page.store.set({ plate: { sliceFor: h2s } });
  await page.leave();
  await page.enter();
  assert.equal(page.submissions().length, 1);
});

test('parts for a printer whose configuration has not come are never sent with the one before', async () => {
  const page = await openPage();
  const { group } = page.store.get();
  page.store.set({ configurationOf: 'another' });
  await page.enter();
  assert.equal(page.submissions().length, 0);
  assert.equal(page.view().report.code, 'wizard.plate_not_ready');
  page.store.set({ configurationOf: group });
  await page.leave();
  await page.enter();
  assert.equal(page.submissions().length, 1);
});

test('an accepted answer the page cannot use is the wizard\'s bad answer, shown with Slice again', async () => {
  const page = await openPage();
  page.server.script('POST', '/api/slices', steps.answer(202, { slice: { id: 'no spaces allowed' } }));
  await page.enter();
  assert.equal(page.view().kind, 'failed');
  assert.equal(page.view().report.code, 'wizard.bad_answer');
  assert.equal(page.view().what, 'Something went wrong inside PenguinSlicer.');
  assert.deepEqual(page.view().actions.map((a) => a.id), ['again']);
});

// ---- no room to wait

test('slice.busy: an amber message with the slice service\'s sentences, "Your plate is unchanged." and Slice again; never retried by itself', async () => {
  const page = await openPage();
  const busy = errorReport('slice.busy', { retryable: true });
  page.server.script('POST', '/api/slices', steps.report(busy, { status: 503 }));
  await page.enter();
  const view = page.view();
  assert.equal(view.kind, 'busy');
  assert.equal(view.what, busy.message);
  assert.equal(view.todo, `${busy.remedy} ${T.PLATE_UNCHANGED}`);
  assert.deepEqual(view.actions.map((a) => [a.id, a.label]), [['again', T.SLICE_AGAIN]]);
  await page.clock.advance(600 * S);
  assert.equal(page.submissions().length, 1);
  assert.equal(page.api.board.state().kind, 'none');
  feedStream(page);
  await view.actions[0].run();
  await page.clock.advance(0);
  const sent = page.submissions();
  assert.equal(sent.length, 2);
  assert.notEqual(sent[1].submission_id, sent[0].submission_id);
  assert.equal(page.view().kind, 'card');
});

// ---- while the slice service is stopping

test('slice.stopping: the card waits with the restarting line, the same value is sent again at the waits of retrying, the panel line stays empty', async () => {
  const page = await openPage();
  const stopping = errorReport('slice.stopping', { retryable: true });
  page.server.script('POST', '/api/slices', ...Array.from({ length: 4 }, () => steps.report(stopping, { status: 503 })), steps.answer(202, accepted()));
  feedStream(page);
  await page.enter();
  assert.equal(page.view().kind, 'card');
  assert.equal(page.card().stage, T.RESTARTING);
  assert.equal(page.card().fraction, 0);
  assert.equal(page.card().news, '');
  await page.clock.advance(5 * S);
  assert.equal(page.card().elapsed, '0:05');
  assert.equal(page.card().elapsedWord, T.WAITED);
  await page.clock.advance(2 * S);                  // attempts at 0, 1, 3 and 7 s
  assert.equal(page.submissions().length, 4);
  assert.equal(page.api.board.state().kind, 'none');
  await page.clock.advance(8 * S);
  const sent = page.submissions();
  assert.equal(sent.length, 5);
  assert.equal(new Set(sent.map((s) => s.submission_id)).size, 1);
  assert.equal(page.card().stage, T.WAITING_AHEAD(2));
});

test('slice.stopping past 300 s: the red line with Try again, which submits again and starts the 300 s afresh', async () => {
  const page = await openPage();
  const stopping = errorReport('slice.stopping', { retryable: true });
  page.server.script('POST', '/api/slices', ...Array.from({ length: 40 }, () => steps.report(stopping, { status: 503 })));
  await page.enter();
  await page.clock.advance(299 * S);
  assert.equal(page.api.board.state().kind, 'none');
  await page.clock.advance(1 * S);
  assert.equal(page.api.board.state().kind, 'unreachable');
  const before = page.submissions().length;
  await page.clock.advance(600 * S);
  assert.equal(page.submissions().length, before);
  page.api.board.tryAgain();
  await page.clock.advance(0);
  assert.equal(page.submissions().length, before + 1);
  assert.equal(page.api.board.state().kind, 'none');
  await page.clock.advance(299 * S);
  assert.equal(page.api.board.state().kind, 'none');
  assert.equal(new Set(page.submissions().map((s) => s.submission_id)).size, 1);
});

// ---- the slicing card

test('slicing: the percentage, the stage in words, the times and the stages with the current one marked', async () => {
  const page = await openPage();
  const feed = feedStream(page, events.progress(progress()));
  page.server.script('POST', '/api/slices', steps.answer(202, accepted()));
  await page.enter();
  let card = page.card();
  assert.equal(card.pct, '42%');
  assert.equal(card.fraction, 0.42);
  assert.equal(card.stage, 'Generating infill');
  assert.equal(card.elapsed, '0:31');
  assert.equal(card.elapsedWord, T.ELAPSED);
  assert.equal(card.news, '');
  assert.equal(card.stages.length, 13);
  assert.deepEqual(card.stages.slice(6, 9).map((s) => [s.label, s.state]), [['Generating walls', 'done'], ['Generating infill', 'now'], ['Checking and generating supports', '']]);
  assert.equal(card.line, T.SLICING_GOES_ON);
  await page.clock.advance(10 * S);
  card = page.card();
  assert.equal(card.elapsed, '0:41');
  assert.equal(card.news, '');
  feed.send(events.progress(progress({ stage: 'exporting', stage_label: 'Writing the sliced file', fraction: 0.97, elapsed_s: 74.5, sequence: 30 })));
  await page.clock.advance(0);
  assert.equal(page.card().stage, 'Writing the sliced file');
  assert.equal(page.card().pct, '97%');
});

// The seconds expected are a rough estimate, within about a factor of two and five times over on
// the 100 spacers (phase 2 review, item 15):
// the card shows no time left, no "finishing" and no "taking longer", near the estimate or far past it.
test('the card shows nothing of the seconds expected: no time left near the end, nothing late far past it', async () => {
  const page = await openPage();
  const feed = feedStream(page, events.progress(progress()));
  page.server.script('POST', '/api/slices', steps.answer(202, accepted()));
  await page.enter();
  feed.send(events.progress(progress({ stage: 'exporting', stage_label: 'Writing the sliced file', fraction: 0.97, elapsed_s: 74.5, sequence: 30 })));
  await page.clock.advance(0);
  assert.equal(page.card().news, '');
  feed.send(events.progress(progress({ stage: 'exporting', stage_label: 'Writing the sliced file', fraction: 0.98, elapsed_s: 400, sequence: 31 })));
  await page.clock.advance(0);
  const card = page.card();
  assert.equal(card.news, '');
  assert.equal(card.stalled, false);
  assert.equal(card.elapsed, '6:40');
  assert.equal(card.pct, '98%');
  assert.equal('late' in card, false);
  assert.equal('left' in card, false);
  assert.equal(JSON.stringify(card).match(/expected|left|finishing|longer/i), null);
});

test('waiting behind others: the ring empty, how many are ahead as it falls, the time waited counting up', async () => {
  const page = await openPage();
  const feed = feedStream(page);
  await page.enter();
  assert.equal(page.card().stage, T.WAITING_AHEAD(2));
  assert.equal(page.card().fraction, 0);
  assert.equal(page.card().pct, '');
  assert.equal(page.card().news, '');
  assert.equal(page.card().stages[0].state, 'now');
  await page.clock.advance(12 * S);
  assert.equal(page.card().elapsed, '0:12');
  assert.equal(page.card().elapsedWord, T.WAITED);
  feed.send(events.progress(progress({ state: 'queued', stage: 'queued', stage_label: 'Waiting for the slicer', ahead: 1, elapsed_s: 0, sequence: 2, fraction: undefined })));
  await page.clock.advance(0);
  assert.equal(page.card().stage, T.WAITING_AHEAD(1));
  assert.equal(page.card().elapsed, '0:12');
});

test('a stage the page does not know is shown by its words alone, after the last known stage, and the list is not redrawn', async () => {
  const page = await openPage();
  feedStream(page, events.progress(progress()), events.progress(progress({ stage: 'polishing', stage_label: 'Polishing the toolpath', sequence: 18 })));
  await page.enter();
  const card = page.card();
  assert.equal(card.stage, 'Polishing the toolpath');
  assert.equal(card.stages.length, 13);
  assert.deepEqual(card.stages.filter((s) => s.state === 'done').length, 8);
  assert.equal(card.stages.some((s) => s.state === 'now'), false);
});

test('a running report without elapsed_s: the time taken counts from the card\'s start, never "NaN"', async () => {
  const page = await openPage();
  feedStream(page, events.progress(progress({ elapsed_s: undefined })), events.progress(progress({ elapsed_s: 'soon', sequence: 18 })));
  await page.enter();
  assert.equal(page.card().elapsed, '0:00');
  await page.clock.advance(5 * S);
  assert.equal(page.card().elapsed, '0:05');
  assert.equal(page.card().news, '');
});

test('a report about another slice job than the one followed changes nothing', async () => {
  const page = await openPage();
  feedStream(page, events.progress(progress()), events.progress(progress({ job: 'someone-else', fraction: 0.9, sequence: 18 })), events.progress({ ...doneReport(19), job: 'someone-else' }));
  await page.enter();
  assert.equal(page.view().kind, 'card');
  assert.equal(page.card().pct, '42%');
  assert.equal(page.store.get().sliced, false);
});

test('the front server cannot be reached: the figures stop and the time-left line says there is no news; the first report after says Reconnected', async () => {
  const page = await openPage();
  const first = feedStream(page, events.progress(progress()));
  page.server.script('GET', EVENTS, steps.hold());
  await page.enter();
  await page.clock.advance(10 * S);                      // 0:41 on the card
  await page.clock.advance(STREAM_SILENT_S * S);         // silent: counted as failed
  let card = page.card();
  assert.equal(first.aborted, true);
  assert.equal(card.stalled, true);
  assert.equal(card.news, T.NO_NEWS_SINCE('0:31'));           // the last report's moment
  assert.equal(card.elapsed, '1:26');                          // the time taken goes on counting
  assert.equal(card.stage, T.LAST_HEARD('Generating infill'));
  assert.equal(card.pct, '42%');
  assert.equal(card.litLayers, 0);
  const held = page.server.made('GET', EVENTS)[1];
  held.held.release(steps.stream([events.version(), events.progress(progress({ fraction: 0.6, elapsed_s: 90, sequence: 25 }))]));
  await page.clock.advance(0);
  card = page.card();
  assert.equal(card.stalled, false);
  assert.equal(card.pct, '60%');
  assert.equal(card.conn.kind, 'back');
  assert.equal(card.conn.text, T.RECONNECTED('1:30'));
  await page.clock.advance(RECONNECTED_LINE_S * S - 100);
  assert.equal(page.card().conn?.kind, 'back');
  await page.clock.advance(100);
  assert.equal(page.card().conn, null);
});

test('another request failing for 20 s also stops the card\'s figures', async () => {
  const page = await openPage();
  feedStream(page, events.progress(progress()));
  await page.enter();
  page.server.script('GET', '/api/configuration', ...Array.from({ length: 10 }, () => steps.drop()));
  page.api.get('/api/configuration');
  await page.clock.advance(19 * S);
  assert.equal(page.card().stalled, false);
  await page.clock.advance(1 * S);
  assert.equal(page.card().stalled, true);
  assert.match(page.card().news, /^no news since /);
});

// The final review, round 2: "This slice began again from the start." only for a slice that had
// begun; a plate still waiting had never started, and its card says nothing of a restart.
test('the slice service asked to stop ends a slice still waiting: submitted again by itself, the card without the line that the slice began again', async () => {
  const page = await openPage();
  const feed = feedStream(page, events.progress(progress({ state: 'queued', stage: 'queued', stage_label: 'Waiting for the slicer', ahead: 1, elapsed_s: 0, fraction: undefined })));
  await page.enter();
  const again = feedStream(page);
  feed.send(events.progress(progress({ state: 'cancelled', cancel_reason: 'shutdown', elapsed_s: 0, fraction: undefined, sequence: 18 })));
  await page.clock.advance(0);
  assert.equal(page.submissions().length, 2);
  assert.equal(page.card().conn, null);
  assert.equal(again.reading, true);
});

// The final review, round 3: the page saw only "queued", yet the slice ran before it was asked to
// stop (a report the page missed); the cancelled report's own time run says so.
test('a slice seen only waiting whose cancelled report counts time run: submitted again, the card says the slice began again', async () => {
  const page = await openPage();
  const feed = feedStream(page, events.progress(progress({ state: 'queued', stage: 'queued', stage_label: 'Waiting for the slicer', ahead: 1, elapsed_s: 0, fraction: undefined })));
  await page.enter();
  feedStream(page);
  feed.send(events.progress(progress({ state: 'cancelled', cancel_reason: 'shutdown', elapsed_s: 4, fraction: undefined, sequence: 18 })));
  await page.clock.advance(0);
  assert.equal(page.submissions().length, 2);
  assert.equal(page.card().conn.text, T.SLICER_RESTARTED);
});

test('a slice still waiting that the front server no longer knows: submitted again, the card without the line that the slice began again', async () => {
  const page = await openPage();
  const feed = feedStream(page, events.progress(progress({ state: 'queued', stage: 'queued', stage_label: 'Waiting for the slicer', ahead: 1, elapsed_s: 0, fraction: undefined })));
  await page.enter();
  page.server.script('GET', EVENTS, steps.report(errorReport('front.slice_unknown')));
  feedStream(page);
  feed.end();
  await page.clock.advance(0);
  assert.equal(page.submissions().length, 2);
  assert.equal(page.card().conn, null);
});

test('a slice that had begun, ended again while it waits to be sliced once more, keeps the line that it began again', async () => {
  const page = await openPage();
  const feed = feedStream(page, events.progress(progress()));
  await page.enter();
  const again = feedStream(page);
  feed.send(events.progress(progress({ state: 'cancelled', cancel_reason: 'shutdown', sequence: 18 })));
  await page.clock.advance(0);
  assert.equal(page.card().conn.text, T.SLICER_RESTARTED);
  feedStream(page);
  again.send(events.progress(progress({ state: 'cancelled', cancel_reason: 'shutdown', elapsed_s: 0, fraction: undefined, sequence: 2 })));
  await page.clock.advance(0);
  assert.equal(page.submissions().length, 3);
  assert.equal(page.card().conn.text, T.SLICER_RESTARTED);
});

test('the slice service asked to stop ends a running slice: the page submits again by itself with a new value, the card starts again with its line', async () => {
  const page = await openPage();
  const feed = feedStream(page, events.progress(progress()));
  await page.enter();
  const again = feedStream(page);
  feed.send(events.progress(progress({ state: 'cancelled', cancel_reason: 'shutdown', sequence: 18 })));
  await page.clock.advance(0);
  const sent = page.submissions();
  assert.equal(sent.length, 2);
  assert.notEqual(sent[1].submission_id, sent[0].submission_id);
  assert.equal(page.card().conn.text, T.SLICER_RESTARTED);
  assert.equal(page.card().stages[0].state, 'now');
  assert.equal(again.reading, true);
});

test('a slice replaced by the same plate\'s later one shows nothing', async () => {
  const page = await openPage();
  const feed = feedStream(page, events.progress(progress()));
  await page.enter();
  feed.send(events.progress(progress({ state: 'cancelled', cancel_reason: 'replaced', sequence: 18 })));
  await page.clock.advance(0);
  assert.equal(page.submissions().length, 1);
  assert.equal(page.view().kind, 'card');
});

test('a slice job the front server no longer knows, submitted less than two hours ago: the slice service restarted, so the plate is submitted again with its line', async () => {
  const page = await openPage();
  const feed = feedStream(page, events.progress(progress()));
  await page.enter();
  for (let t = 15; t < SLICED_FILE_KEEP_S; t += 15) { await page.clock.advance(15 * S); feed.send(events.keepAlive()); }
  await page.clock.advance(14_900);                      // 7,199.9 s after it was submitted
  page.server.script('GET', EVENTS, steps.report(errorReport('front.slice_unknown')));
  feedStream(page);
  feed.end();
  await page.clock.advance(0);
  assert.equal(page.submissions().length, 2);
  assert.notEqual(page.submissions()[1].submission_id, page.submissions()[0].submission_id);
  assert.equal(page.card().conn.text, T.SLICER_RESTARTED);
});

test('a slice job unknown two hours or more after it was submitted is not a restart: the page does not slice again by itself, it shows Slice again; entering the step again slices', async () => {
  const page = await openPage();
  const feed = feedStream(page, events.progress(progress()));
  await page.enter();
  for (let t = 0; t < SLICED_FILE_KEEP_S; t += 15) { await page.clock.advance(15 * S); feed.send(events.keepAlive()); }
  const unknown = errorReport('front.slice_unknown');
  page.server.script('GET', EVENTS, steps.report(unknown));     // at 7,200 s exactly
  feed.end();
  await page.clock.advance(0);
  assert.equal(page.submissions().length, 1);
  assert.equal(page.view().kind, 'expired');
  assert.deepEqual(page.view().actions.map((a) => a.id), ['again']);
  assert.equal(page.store.get().sliced, false);
  await page.leave();
  feedStream(page);
  await page.enter();
  assert.equal(page.submissions().length, 2);
  assert.equal(page.view().kind, 'card');
  assert.equal(page.card().conn, null);
});

test('done: the step holds the sliced file\'s details, the plate is sliced, and a change to the plate makes it unsliced', async () => {
  const page = await openPage();
  feedStream(page, events.progress(progress()), events.progress(doneReport()));
  await page.enter();
  assert.equal(page.view().kind, 'done');
  assert.deepEqual(page.view().details, doneReport().sliced_file);
  assert.equal(page.view().slice, JOB);
  assert.equal(page.store.get().sliced, true);
  await page.leave();
  const plate = page.storage.plate();
  await page.storage.update({ instances: plate.instances.map((i, n) => (n === 0 ? { ...i, angle: 10 } : i)) });
  page.slicing.plateChanged();
  page.slicing.plateChanged();                     // told twice in one turn, worked out once
  await page.clock.advance(0);
  assert.equal(page.store.get().sliced, false);
  await page.storage.update({ instances: plate.instances });
  page.slicing.plateChanged();
  await page.clock.advance(0);
  assert.equal(page.store.get().sliced, true);
  await page.enter();
  assert.equal(page.submissions().length, 1);
  assert.equal(page.view().kind, 'done');
});

test('a quantity changed after slicing makes the plate unsliced before the Layout step has placed or taken away an instance', async () => {
  const page = await openPage();
  feedStream(page, events.progress(progress()), events.progress(doneReport()));
  await page.enter();
  assert.equal(page.store.get().sliced, true);
  await page.leave('parts');
  const quantity = (n) => page.storage.update({ parts: page.storage.plate().parts.map((p, k) => (k === 0 ? { ...p, quantity: n } : p)) });
  // the Parts step changes only the part's quantity; the instances are still the sliced plate's
  for (const n of [3, 1]) {
    await quantity(n);
    page.slicing.plateChanged();
    await page.clock.advance(0);
    assert.equal(page.store.get().sliced, false, `quantity ${n}`);
  }
  await quantity(2);
  page.slicing.plateChanged();
  await page.clock.advance(0);
  assert.equal(page.store.get().sliced, true);
});

test('a part added after slicing makes the plate unsliced while it has no instance yet', async () => {
  const page = await openPage();
  feedStream(page, events.progress(progress()), events.progress(doneReport()));
  await page.enter();
  await page.leave('parts');
  await page.storage.addPart({ sha256: 'c'.repeat(64), units: 'mm', name: 'Gusset', quantity: 1, record: null }, A);
  page.slicing.plateChanged();
  await page.clock.advance(0);
  assert.equal(page.store.get().sliced, false);
});

test('a page opened on a plate whose stored slice is the plate as it stands follows that slice and submits nothing', async () => {
  const page = await openPage();
  feedStream(page, events.progress(progress()));
  await page.enter();
  const kept = page.storage.plate().slice;
  // a second page on the same stored plate: the stored slice is followed
  const store = createStore();
  store.set({ ...page.store.get(), step: 'layout', sliced: false });
  const slicing = createSlicing({ api: page.api, clock: page.clock, storage: page.storage, store, settings: {}, layout: page.layout, panel: { goTo() {} }, report() {}, newId: () => 'other', random: () => 0.5 });
  feedStream(page, events.progress(progress({ sequence: 20 })));
  store.set({ step: 'preview' });
  await page.clock.advance(0);
  assert.equal(page.submissions().length, 1);
  assert.equal(slicing.model().kind, 'card');
  assert.equal(page.server.made('GET', EVENTS).at(-1).path, `/api/slices/${kept.id}/events`);
});

test('a page opened on a plate changed since its stored slice submits the plate as it stands and never follows the stored slice', async () => {
  const page = await openPage();
  feedStream(page, events.progress(progress()));
  await page.enter();
  const kept = page.storage.plate().slice;
  // the plate changes, then a page opens on it (a reload) before the Preview step is entered again
  const plate = page.storage.plate();
  await page.storage.update({ instances: plate.instances.map((i, n) => (n === 0 ? { ...i, x: 95 } : i)) });
  const store = createStore();
  store.set({ ...page.store.get(), step: 'layout', sliced: false });
  const slicing = createSlicing({ api: page.api, clock: page.clock, storage: page.storage, store, settings: {}, layout: page.layout, panel: { goTo() {} }, report() {}, newId: () => 'other', random: () => 0.5 });
  page.server.script('POST', '/api/slices', steps.answer(202, { slice: { ...accepted().slice, id: 'job-2' } }));
  feedStream(page);
  store.set({ step: 'preview' });
  await page.clock.advance(0);
  const sent = page.submissions();
  assert.equal(sent.length, 2);
  assert.equal(sent[1].submission_id, 'other');
  assert.equal(sent[1].instances[0].x, 95);
  assert.deepEqual(page.server.made('GET', EVENTS).map((r) => r.path), [`/api/slices/${kept.id}/events`, '/api/slices/job-2/events']);
  assert.equal(slicing.model().kind, 'card');
  assert.equal(store.get().sliced, false);
  assert.equal(page.storage.plate().slice.id, 'job-2');
});

// ---- when a slice fails

const ROWS = [
  [['slice.placement_off_plate', 'slice.placement_too_tall', 'slice.placement_too_close', 'slice.crosses_edge', 'slice.nothing_on_plate', 'slice.left_off_plate', 'slice.too_many_instances', 'slice.too_many_parts', 'slice.part_too_large'], ['layout']],
  [['slice.empty_layers'], ['supports', 'layout']],
  [['slice.empty_layers_with_supports'], ['parts']],
  // a filament, a filament setting or a change past the printer's limit, each fixed on the Settings
  // step (the documentation's errors page and Preview step page say Back to Settings)
  [['slice.unknown_printer', 'slice.profiles_not_offered', 'slice.bad_overrides', 'slice.bad_filament_overrides',
    'slice.unknown_filament', 'slice.setting_past_printer_limit', 'wizard.plate_not_ready'], ['settings']],
  [['slice.orca_too_close'], ['layout']],
  [['slice.rests_on_an_edge'], ['layout']],
  [['slice.no_layers', 'slice.print_empty'], ['parts']],
  [['slice.timeout'], ['again', 'parts']],
  [['slice.output_too_large', 'front.sliced_file_too_large', 'slice.out_of_memory'], ['parts']],
  [['slice.orca_failed'], ['again', 'layout']],
  [['slice.some_new_failure', 'front.something_new'], ['again', 'layout']],
];
// The failures of the service a slice can meet (contracts/error-report.md, "Codes a user interface
// acts on", its last rows): Slice again when retryable, no button when not, no Details, and the
// sentences as the component wrote them (phase 2 review, item 21).
const SERVICE_ON_A_SLICE = [
  'slice.bad_plate_configuration', 'slice.profile_unreadable', 'slice.bad_units', 'slice.orca_crashed', 'slice.orca_killed',
  'slice.orca_missing', 'slice.orca_unstartable', 'slice.no_output', 'slice.unreadable_output', 'slice.no_gcode',
  'slice.output_unwritable', 'slice.scratch_unwritable', 'slice.unexpected', 'slice.part_missing',
  'front.slice_unreachable', 'front.unexpected', 'wizard.bad_answer', 'wizard.plate_configuration_over_size',
];
const LABELS = { supports: T.SUPPORTS_AND_SLICE, again: T.SLICE_AGAIN, layout: T.BACK_TO.layout, parts: T.BACK_TO.parts, settings: T.BACK_TO.settings };

test('every code of the table has exactly its buttons, an unknown code those of the last row', () => {
  for (const [codes, ids] of ROWS) {
    for (const code of codes) assert.deepEqual(failureButtons(errorReport(code)).map((b) => b.id), ids, code);
  }
  assert.deepEqual(failureButtons(errorReport('slice.empty_layers')).map((b) => b.label), [T.SUPPORTS_AND_SLICE, T.BACK_TO.layout]);
});

test('a report\'s action enable_supports gives its button on any code; choose_orientation and the others give none of their own', () => {
  assert.deepEqual(failureButtons(errorReport('slice.orca_failed', { action: 'enable_supports' })).map((b) => b.id), ['supports', 'again', 'layout']);
  assert.deepEqual(failureButtons(errorReport('slice.rests_on_an_edge', { action: 'choose_orientation' })).map((b) => b.id), ['layout']);
  assert.deepEqual(failureButtons(errorReport('slice.placement_too_close', { action: 'arrange' })).map((b) => b.id), ['layout']);
  assert.deepEqual(failureButtons(errorReport('slice.timeout', { action: 'lower_quantities' })).map((b) => b.id), ['again', 'parts']);
  assert.deepEqual(failureButtons(errorReport('slice.orca_failed', { action: 'slice_again' })).map((b) => b.id), ['again', 'layout']);
  assert.deepEqual(failureButtons(errorReport('slice.orca_failed', { action: 'a_new_action' })).map((b) => b.id), ['again', 'layout']);
});

for (const [codes, ids] of ROWS) {
  for (const code of codes) {
    test(`a slice that fails with ${code} shows the report's sentences as they are, as text, with ${ids.join(', ')}`, async () => {
      const page = await openPage();
      const error = errorReport(code, { message: `<b>${code}</b> happened & failed.`, orca_sentence: 'Object can\'t be printed for empty layer between 9.9 and 11.34.' });
      feedStream(page, events.progress(progress()), events.progress(failedReport(error)));
      await page.enter();
      const view = page.view();
      assert.equal(view.kind, 'failed');
      assert.equal(view.what, error.message);
      assert.equal(view.todo, error.remedy);
      assert.deepEqual(view.actions.map((a) => a.id), ids);
      assert.deepEqual(view.actions.map((a) => a.label), ids.map((id) => LABELS[id]));
      // what the step draws: never the report's detail
      const drawn = JSON.stringify([view.what, view.todo, view.details, view.actions.map((a) => a.label)]);
      assert.ok(!drawn.includes(error.detail));
      const gap = code === 'slice.empty_layers' || code === 'slice.empty_layers_with_supports';
      assert.equal(view.details, gap ? T.ORCA_SAYS(error.orca_sentence) : null);
      assert.equal(page.store.get().sliced, false);
    });
  }
}

test('a failure of the service has Slice again only when it is retryable, and no button when it is not', () => {
  for (const code of SERVICE_ON_A_SLICE) {
    assert.deepEqual(failureButtons(errorReport(code, { retryable: true })).map((b) => [b.id, b.label, b.primary]), [['again', T.SLICE_AGAIN, true]], code);
    assert.deepEqual(failureButtons(errorReport(code, { retryable: false })), [], code);
    // the report's action gives no button of its own on a failure of the service
    assert.deepEqual(failureButtons(errorReport(code, { retryable: false, action: 'enable_supports' })), [], code);
  }
  // slice.part_missing naming its parts is the user's kind: the page sends them again; failed in the
  // end, it has the last row's buttons
  const named = errorReport('slice.part_missing', { where: { missing_parts: [{ ref: 'p1' }] } });
  assert.equal(isServiceFailure(named), false);
  assert.deepEqual(failureButtons(named).map((b) => b.id), ['again', 'layout']);
});

test('the wizard\'s set of the service\'s codes is the contract\'s, every one of them', () => {
  const contract = readFileSync(new URL('../../contracts/error-report.md', import.meta.url), 'utf8');
  const whole = contract.slice(contract.indexOf('## Every code and its kind'), contract.indexOf('## Actions'));
  // the kinds as built: a subsection headed "To be built" holds kinds no component builds yet
  const toBeBuilt = whole.indexOf('\n### To be built');
  const section = toBeBuilt < 0 ? whole : whole.slice(0, toBeBuilt);
  const service = new Set();
  for (const row of section.split('\n')) {
    const cells = row.split('|').map((c) => c.trim());
    if (cells.length > 2 && cells[2].startsWith('The service\'s')) for (const [, code] of cells[1].matchAll(/`([a-z]+\.[a-z_]+)`/g)) service.add(code);
  }
  // answered to Claude, never to the page
  service.delete('claude.unexpected');
  // printer delivery's one failure of the service is named in prose, not in a table; and
  // slice.part_missing is the service's without its list of parts
  assert.match(section, /except `delivery\.request_too_large`, a failure\s+of\s+the service/);
  service.add('delivery.request_too_large');
  assert.match(section, /`slice\.part_missing` \| Can act on, with `where\.missing_parts`; the service's, without/);
  service.add('slice.part_missing');
  assert.deepEqual([...SERVICE_CODES].sort(), [...service].sort());
});

for (const code of SERVICE_ON_A_SLICE) {
  test(`a slice that fails with ${code}, a failure of the service, shows the component's sentences as they are, no Details`, async () => {
    const page = await openPage();
    const error = errorReport(code, {
      message: 'Something went wrong inside PenguinSlicer.', remedy: 'Tell PenguinSlicer developers what you were doing when it happened.',
      retryable: true, orca_sentence: 'Object can\'t be printed for empty layer between 9.9 and 11.34.',
    });
    feedStream(page, events.progress(progress()), events.progress(failedReport(error)));
    await page.enter();
    const view = page.view();
    assert.equal(view.kind, 'failed');
    assert.equal(view.what, error.message);
    assert.equal(view.todo, error.remedy);
    assert.equal(view.details, null);
    assert.deepEqual(view.actions.map((a) => a.id), ['again']);
  });
}

test('slice.rests_on_an_edge, as the slice service answers it: Back to Layout and no Slice again', async () => {
  const page = await openPage();
  const error = example('error-report-rests-on-an-edge.json');
  feedStream(page, events.progress(failedReport(error)));
  await page.enter();
  const view = page.view();
  assert.equal(view.what, error.message);
  assert.equal(view.todo, error.remedy);
  assert.deepEqual(view.actions.map((a) => a.id), ['layout']);
  assert.equal(view.details, null);
});

test('the empty-layers failure with no sentence of Orca\'s has no Details', async () => {
  const page = await openPage();
  feedStream(page, events.progress(failedReport(errorReport('slice.empty_layers', { action: 'enable_supports' }))));
  await page.enter();
  assert.equal(page.view().details, null);
});

test('the empty-layers failure as the contract\'s example has it: Orca\'s sentence under Details', async () => {
  const page = await openPage();
  const error = example('error-report-orca-sentence.json');
  feedStream(page, events.progress(failedReport(error)));
  await page.enter();
  assert.equal(page.view().details, 'Orca Slicer: Object can\'t be printed for empty layer between 9.9 and 11.34.');
});

test('a plate refused when submitted shows the refusal: Back to Layout for a placement', async () => {
  const page = await openPage();
  const refusal = errorReport('slice.placement_too_close', { action: 'arrange' });
  page.server.script('POST', '/api/slices', steps.report(refusal, { status: 422 }));
  await page.enter();
  assert.equal(page.view().kind, 'failed');
  assert.equal(page.view().what, refusal.message);
  assert.deepEqual(page.view().actions.map((a) => a.id), ['layout']);
  assert.equal(page.server.made('GET', EVENTS).length, 0);
});

test('Back to Layout, Back to Parts and Back to Settings go to their steps', async () => {
  for (const [code, step] of [['slice.placement_off_plate', 'layout'], ['slice.no_layers', 'parts'], ['slice.bad_overrides', 'settings']]) {
    const page = await openPage();
    page.server.script('POST', '/api/slices', steps.report(errorReport(code), { status: 422 }));
    await page.enter();
    page.view().actions.at(-1).run();
    assert.equal(page.store.get().step, step);
  }
});

test('Slice again after a failure submits with a new value', async () => {
  const page = await openPage();
  feedStream(page, events.progress(failedReport(errorReport('slice.timeout', { retryable: true }))));
  await page.enter();
  feedStream(page);
  await page.view().actions[0].run();
  await page.clock.advance(0);
  const sent = page.submissions();
  assert.equal(sent.length, 2);
  assert.notEqual(sent[0].submission_id, sent[1].submission_id);
  assert.equal(page.view().kind, 'card');
});

test('coming back to a failed plate unchanged submits it again with a new value, since it is not sliced', async () => {
  const page = await openPage();
  feedStream(page, events.progress(failedReport(errorReport('slice.timeout', { retryable: true }))));
  await page.enter();
  await page.leave('parts');
  feedStream(page, events.progress(progress({ sequence: 40 })));
  await page.enter();
  const sent = page.submissions();
  assert.equal(sent.length, 2);
  assert.notEqual(sent[1].submission_id, sent[0].submission_id);
  assert.equal(page.view().kind, 'card');
  assert.equal(page.card().pct, '42%');
});

test('coming back to a plate that found no room to wait submits it again with a new value', async () => {
  const page = await openPage();
  page.server.script('POST', '/api/slices', steps.report(errorReport('slice.busy', { retryable: true }), { status: 503 }));
  await page.enter();
  assert.equal(page.view().kind, 'busy');
  await page.leave('settings');
  feedStream(page);
  await page.enter();
  const sent = page.submissions();
  assert.equal(sent.length, 2);
  assert.notEqual(sent[1].submission_id, sent[0].submission_id);
  assert.equal(page.view().kind, 'card');
});

test('Turn on Supports and slice again on a plate laid out 5 mm apart goes to the Layout step with its line and submits nothing', async () => {
  const page = await openPage();
  feedStream(page, events.progress(failedReport(errorReport('slice.empty_layers', { action: 'enable_supports' }))));
  await page.enter();
  page.layout.problem = 'Bracket #1 and Bracket #2 are 5 mm apart.';
  await page.view().actions[0].run();
  assert.equal(page.store.get().step, 'layout');
  assert.deepEqual(page.layout.notes, [T.NOT_SLICED_SUPPORTS(12)]);
  assert.equal(page.submissions().length, 1);
  assert.equal(page.storage.plate().settings.changes.enable_support, '1');
});

// The final review, round 1: Supports turned on on the Settings step and the Preview tab clicked at
// once, before the placement check of the wider spacing had answered, so the tab was not held.
// The step waits for the check, finds the plate held, submits nothing and goes to the Layout step.
test('entering the Preview step on a plate the Layout step\'s check holds, found once its check has run, submits nothing and goes to the Layout step', async () => {
  const page = await openPage({ step: 'settings', changes: { enable_support: '1', support_type: 'tree(auto)' } });
  page.layout.problem = 'Bracket #1 and Bracket #2 are 5 mm apart; instances need 12 mm between them with supports on.';
  assert.equal(page.store.get().layoutProblem, null, 'the tab was not held: the check had not answered');
  await page.enter();
  assert.equal(page.submissions().length, 0);
  assert.equal(page.store.get().step, 'layout');
  assert.deepEqual(page.layout.notes, [T.NOT_SLICED_LAYOUT]);
});

test('Turn on Supports and slice again on a plate 12 mm apart submits with enable_support "1"', async () => {
  const page = await openPage();
  feedStream(page, events.progress(failedReport(errorReport('slice.empty_layers', { action: 'enable_supports' }))));
  await page.enter();
  feedStream(page);
  await page.view().actions[0].run();
  await page.clock.advance(0);
  const sent = page.submissions();
  assert.equal(sent.length, 2);
  assert.equal(sent[1].overrides.enable_support, '1');
  assert.equal(sent[1].overrides.support_type, 'tree(auto)');
  assert.notEqual(sent[1].submission_id, sent[0].submission_id);
  assert.equal(page.store.get().step, 'preview');
});

test('a fifth stream refused: the slice is followed by asking, and nothing of the refusal shows', async () => {
  const page = await openPage();
  page.server.script('GET', EVENTS, steps.report(errorReport('front.too_many_streams'), { status: 429 }));
  page.server.script('GET', `/api/slices/${JOB}`, steps.answer(200, { progress: progress() }), steps.answer(200, { progress: doneReport() }));
  await page.enter();
  assert.equal(page.card().pct, '42%');
  await page.clock.advance(2 * S);
  assert.equal(page.view().kind, 'done');
  assert.equal(page.api.board.state().kind, 'none');
});
