// The page's reports about its own failures (src/reports.js; wizard/README-details.md, "What the
// wizard reports about itself"): each sent once with exactly the contract's fields, held to
// REPORTS_PER_MIN on the fake clock, and dropped, never retried, when it cannot be sent or is
// refused.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { createApi } from '../src/api.js';
import { REPORTS_PER_MIN, SCREEN_HELP_LINES_PER_MIN, createReports, watchUncaught } from '../src/reports.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer, errorReport, example, steps } from './fakes/front_server.js';
import { unreachableFixture } from './fakes/printer.js';

const ENVIRONMENT = { browser: 'Chrome', browser_version: '131.0', software_3d: () => true };

function setUp({ step = () => 'parts', environment = ENVIRONMENT } = {}) {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => 'g-1', random: () => 0.5 });
  const reports = createReports({ api, clock, page: 'c1e0aa', step, environment });
  return { clock, server, reports };
}

const sent = (server) => server.made('POST', '/api/reports/failure').map((r) => JSON.parse(r.body));

test('the figure is the details file\'s proposal: a few a minute', () => {
  assert.equal(REPORTS_PER_MIN, 4);
});

test('a failure report carries exactly the contract\'s fields, the page\'s mark and its group', async () => {
  const { server, reports } = setUp();
  await reports.failure('part_not_drawable', { part_sha256: '9f2c', detail: 'RangeError at mesh.js:212' });
  const [body] = sent(server);
  assert.deepEqual(body, {
    page: 'c1e0aa', what: 'part_not_drawable', step: 'parts', browser: 'Chrome', browser_version: '131.0',
    software_3d: true, part_sha256: '9f2c', detail: 'RangeError at mesh.js:212',
  });
  assert.deepEqual(Object.keys(body).sort(), Object.keys(example('wizard-front/report-failure-request.json')).sort());
  const [request] = server.made('POST', '/api/reports/failure');
  assert.equal(request.headers['x-penguinslicer-wizard'], '1');
  assert.equal(request.headers['x-penguinslicer-group'], 'g-1');
});

test('last ending lines once an ending: each line once for each ending, with the contract\'s fields, and none again after a refusal', async () => {
  const { server, reports } = setUp({ step: () => 'send' });
  const fields = { ending_id: 'j7c41a9e2', ended: 'failed' };
  assert.equal(await reports.endingLine('last_ending_badge_shown', fields), true);
  assert.equal(await reports.endingLine('last_ending_badge_shown', fields), false, 'once');
  assert.equal(await reports.endingLine('last_ending_seen', fields), true);
  // an id or an ending the contract does not allow is never sent
  assert.equal(await reports.endingLine('last_ending_seen', { ending_id: 'nonsense', ended: 'failed' }), false);
  assert.equal(await reports.endingLine('last_ending_seen', { ending_id: 'e5d0c7a1b29f4e36a', ended: 'given_up' }), false);
  assert.equal(await reports.endingLine('last_ending_seen', { ending_id: 'e5d0c7a1b29f4e36', ended: 'done' }), false, 'fifteen digits');
  const bodies = sent(server);
  assert.deepEqual(bodies, [
    { page: 'c1e0aa', what: 'last_ending_badge_shown', step: 'send', browser: 'Chrome', browser_version: '131.0', software_3d: true, ...fields },
    { page: 'c1e0aa', what: 'last_ending_seen', step: 'send', browser: 'Chrome', browser_version: '131.0', software_3d: true, ...fields },
  ]);
  // the contract's examples have the same fields
  const fixture = (name) => example(`wizard-front/${name}`);
  assert.deepEqual(Object.keys(bodies[1]).sort(), Object.keys(fixture('report-failure-last-ending-seen.json')).sort());
  assert.deepEqual(Object.keys(bodies[0]).sort(), Object.keys(fixture('report-failure-last-ending-badge.json')).sort());
  await assert.rejects(reports.endingLine('page_failed', fields));
});

test('last ending lines once an ending: a line over the reports a minute waits for the limit, never lost', async () => {
  const { server, reports, clock } = setUp({ step: () => 'send' });
  for (let i = 0; i < REPORTS_PER_MIN; i += 1) assert.equal(await reports.failure('page_failed', { detail: `x${i}` }), true);
  let taken = null;
  reports.endingLine('last_ending_badge_shown', { ending_id: 'j7c41a9e2', ended: 'failed' }).then((v) => { taken = v; });
  await clock.advance(59_999);
  assert.equal(taken, null);
  assert.equal(sent(server).length, REPORTS_PER_MIN);
  await clock.advance(1);
  assert.equal(taken, true);
  assert.equal(sent(server).at(-1).what, 'last_ending_badge_shown');
  // still once an ending
  assert.equal(await reports.endingLine('last_ending_badge_shown', { ending_id: 'j7c41a9e2', ended: 'failed' }), false);
});

test('last ending lines once an ending: a front server of before refuses the line, and the page sends none again', async () => {
  const { server, reports, clock } = setUp();
  server.script('POST', '/api/reports/failure', steps.report(errorReport('front.bad_request')));
  assert.equal(await reports.endingLine('last_ending_badge_shown', { ending_id: 'j7c41a9e2', ended: 'failed' }), false);
  await clock.advance(120_000);
  assert.equal(await reports.endingLine('last_ending_seen', { ending_id: 'j7c41a9e2', ended: 'failed' }), false);
  assert.equal(await reports.endingLine('last_ending_badge_shown', { ending_id: 'e5d0c7a1b29f4e36a', ended: 'done' }), false);
  assert.equal(sent(server).length, 1);
  // the other reports go on
  assert.equal(await reports.failure('page_failed', { detail: 'x' }), true);
});

test('printer_case_shown once a case: once a page load for each case shown, with the contract\'s fields', async () => {
  const { server, reports, clock } = setUp({ step: () => 'send' });
  reports.caseShown('no_answer');
  reports.caseShown('no_answer');
  reports.caseShown('access_code_rejected');
  reports.caseShown('no_answer');
  reports.caseShown('not_a_case');
  await clock.advance(0);
  const bodies = sent(server);
  assert.deepEqual(bodies, [
    { page: 'c1e0aa', what: 'printer_case_shown', step: 'send', browser: 'Chrome', browser_version: '131.0', software_3d: true, printer_case: 'no_answer' },
    { page: 'c1e0aa', what: 'printer_case_shown', step: 'send', browser: 'Chrome', browser_version: '131.0', software_3d: true, printer_case: 'access_code_rejected' },
  ]);
  // the contract's example has the same fields (copied from its examples)
  assert.deepEqual(Object.keys(bodies[0]).sort(), Object.keys(unreachableFixture('report-failure-printer-case.json')).sort());
  await assert.rejects(reports.failure('printer_case_shown', { printer_case: 'offline' }));
});

test('source_chosen: the contract\'s fields, the places and the slice as given', async () => {
  const { server, reports } = setUp({ step: () => 'send' });
  const ams = { kind: 'ams', unit: 0, slot: 2 };
  const external = { kind: 'external' };
  assert.equal(await reports.sourceChosen({ preselected: ams, picked: external, slice: '5e2b8c19' }), true);
  assert.equal(await reports.sourceChosen({ preselected: null, picked: ams, slice: '5e2b8c19' }), true);
  const bodies = sent(server);
  const common = { page: 'c1e0aa', what: 'source_chosen', step: 'send', browser: 'Chrome', browser_version: '131.0', software_3d: true };
  assert.deepEqual(bodies, [
    { ...common, preselected: ams, picked: external, slice: '5e2b8c19' },
    { ...common, preselected: null, picked: ams, slice: '5e2b8c19' },
  ]);
  // the contract's example has the same fields
  assert.deepEqual(Object.keys(bodies[0]).sort(), Object.keys(example('wizard-front/report-failure-source-chosen.json')).sort());
});

test('source_chosen: a place or a slice the contract does not allow is never sent', async () => {
  const { server, reports } = setUp({ step: () => 'send' });
  const ok = { preselected: { kind: 'external' }, picked: { kind: 'ams', unit: 0, slot: 1 }, slice: '5e2b8c19' };
  for (const bad of [
    { picked: null }, { picked: { kind: 'external', unit: 0 } }, { picked: { kind: 'ams', unit: 0 } },
    { picked: { kind: 'ams', unit: '0', slot: 1 } }, { picked: { kind: 'ams', unit: 0, slot: 1.5 } },
    { preselected: undefined }, { preselected: { kind: 'spool' } }, { slice: '' }, { slice: 'a/b' }, { slice: 7 },
  ]) {
    assert.equal(await reports.sourceChosen({ ...ok, ...bad }), false, JSON.stringify(bad));
  }
  assert.deepEqual(sent(server), []);
});

test('source_chosen: a line over the reports a minute waits for the limit, never lost', async () => {
  const { server, reports, clock } = setUp({ step: () => 'send' });
  for (let i = 0; i < REPORTS_PER_MIN; i += 1) assert.equal(await reports.failure('page_failed', { detail: `x${i}` }), true);
  let taken = null;
  reports.sourceChosen({ preselected: null, picked: { kind: 'external' }, slice: '5e2b8c19' }).then((v) => { taken = v; });
  await clock.advance(59_999);
  assert.equal(taken, null);
  await clock.advance(1);
  assert.equal(taken, true);
  assert.equal(sent(server).at(-1).what, 'source_chosen');
});

for (const [what, step] of [['refused by a front server of before it', steps.report(errorReport('front.bad_request'))], ['lost', steps.drop()]]) {
  test(`source_chosen: one ${what} is never sent again, and no other is sent this page load`, async () => {
    const { server, reports, clock } = setUp({ step: () => 'send' });
    const line = (slot) => ({ preselected: null, picked: { kind: 'ams', unit: 0, slot }, slice: '5e2b8c19' });
    assert.equal(await reports.sourceChosen(line(0)), true);
    server.script('POST', '/api/reports/failure', step);
    assert.equal(await reports.sourceChosen(line(1)), false);
    await clock.advance(120_000);
    assert.equal(await reports.sourceChosen(line(2)), false);
    assert.equal(sent(server).length, 2);
    assert.equal(clock.pending, 0, 'nothing retried');
    // the other reports go on
    assert.equal(await reports.failure('page_failed', { detail: 'x' }), true);
  });
}

// The page's lines of several printers (contracts/wizard-front-server.md, "The page's lines"):
// each example's own fields, taken from the example and sent as they are.
const PAGE_LINES = ['printer-chosen', 'catalog-lost-shown', 'printer-type-none']
  .map((name) => example(`wizard-front/report-failure-${name}.json`));
const HEAD = ['page', 'what', 'step', 'browser', 'browser_version', 'software_3d'];
const fieldsOf = (line) => Object.fromEntries(Object.entries(line).filter(([k]) => !HEAD.includes(k)));

test('the page lines of several printers: each with exactly its example\'s fields', async () => {
  const { server, reports } = setUp({ step: () => 'send' });
  for (const line of PAGE_LINES) {
    assert.equal(await reports.pageLine(line.what, { ...fieldsOf(line), part_name: 'Bracket', serial: '01P00A' }), true, line.what);
  }
  const bodies = sent(server);
  assert.deepEqual(bodies.map((b) => b.what), PAGE_LINES.map((l) => l.what));
  bodies.forEach((body, n) => {
    assert.deepEqual(Object.keys(body).sort(), Object.keys(PAGE_LINES[n]).sort());
    assert.deepEqual(fieldsOf(body), fieldsOf(PAGE_LINES[n]));
    assert.equal(body.step, 'send');
  });
  await assert.rejects(reports.pageLine('printer_profile_none', {}));
});

test('the page lines of several printers: over the reports a minute a line waits, and one refused ends them for this page load', async () => {
  const { server, reports, clock } = setUp({ step: () => 'settings' });
  const [chosen, lost] = PAGE_LINES;
  for (let i = 0; i < REPORTS_PER_MIN; i += 1) assert.equal(await reports.failure('page_failed', { detail: `x${i}` }), true);
  let taken = null;
  reports.pageLine(lost.what, fieldsOf(lost)).then((v) => { taken = v; });
  await clock.advance(59_999);
  assert.equal(taken, null);
  await clock.advance(1);
  assert.equal(taken, true);
  server.script('POST', '/api/reports/failure', steps.report(errorReport('front.bad_request')));
  await clock.advance(60_000);
  assert.equal(await reports.pageLine(chosen.what, fieldsOf(chosen)), false);
  await clock.advance(60_000);
  assert.equal(await reports.pageLine(chosen.what, fieldsOf(chosen)), false);
  assert.deepEqual(sent(server).slice(REPORTS_PER_MIN).map((b) => b.what), ['catalog_lost_shown', 'printer_chosen']);
  assert.equal(clock.pending, 0, 'nothing retried');
});

// The help lines (the documentation's details, "The help lines"; the contract's examples under
// to-be-built/): their own budget and their own family, so they never cost another report its place.
const HELP_LINES = ['screen-help-opened', 'screen-help-link-followed']
  .map((name) => example(`to-be-built/wizard-front/report-failure-${name}.json`));
const [HELP_OPENED, HELP_FOLLOWED] = HELP_LINES;

test('the help lines: each with exactly its example\'s fields, and nothing else its caller gives', async () => {
  const { server, reports } = setUp({ step: () => 'send' });
  for (const line of HELP_LINES) {
    assert.equal(await reports.screenHelpLine(line.what, { ...fieldsOf(line), title: 'A printer' }), true, line.what);
  }
  const bodies = sent(server);
  bodies.forEach((body, n) => {
    assert.deepEqual(Object.keys(body).sort(), Object.keys(HELP_LINES[n]).sort());
    assert.deepEqual(fieldsOf(body), fieldsOf(HELP_LINES[n]));
  });
  assert.equal(SCREEN_HELP_LINES_PER_MIN, 4);
  await assert.rejects(reports.screenHelpLine('page_failed', {}));
});

test('the help lines: a help id or page of another form, or an in_onshape not a boolean, is never sent', async () => {
  const { server, reports } = setUp();
  assert.equal(await reports.screenHelpLine('screen_help_opened', { help: 'Config Printer', in_onshape: true }), false);
  assert.equal(await reports.screenHelpLine('screen_help_opened', { help: 'x'.repeat(41), in_onshape: true }), false);
  assert.equal(await reports.screenHelpLine('screen_help_opened', { help: 'step-parts', in_onshape: 'yes' }), false);
  assert.equal(await reports.screenHelpLine('screen_help_link_followed', { help: 'step-parts', docs_page: 'parts-step#x' }), false);
  assert.deepEqual(sent(server), []);
});

test('after four help lines in a minute, a failure report is still taken at once', async () => {
  const { server, reports } = setUp();
  for (let i = 0; i < SCREEN_HELP_LINES_PER_MIN; i += 1) {
    assert.equal(await reports.screenHelpLine('screen_help_opened', { help: `step-${i}`, in_onshape: false }), true);
  }
  assert.equal(await reports.failure('page_failed', { detail: 'x' }), true);
  // and the reports' own limit is whole: REPORTS_PER_MIN failures in that minute
  for (let i = 1; i < REPORTS_PER_MIN; i += 1) assert.equal(await reports.failure('page_failed', { detail: `x${i}` }), true);
  assert.equal(sent(server).length, SCREEN_HELP_LINES_PER_MIN + REPORTS_PER_MIN);
});

test('four failure reports in a minute do not hold a help line', async () => {
  const { reports } = setUp();
  for (let i = 0; i < REPORTS_PER_MIN; i += 1) assert.equal(await reports.failure('page_failed', { detail: `x${i}` }), true);
  assert.equal(await reports.screenHelpLine('screen_help_opened', { help: 'step-parts', in_onshape: false }), true);
});

test('a help line over its budget is dropped, not waited for; a minute later one goes', async () => {
  const { server, reports, clock } = setUp();
  for (let i = 0; i < SCREEN_HELP_LINES_PER_MIN; i += 1) {
    await reports.screenHelpLine('screen_help_opened', { help: `step-${i}`, in_onshape: false });
  }
  assert.equal(await reports.screenHelpLine('screen_help_opened', { help: 'step-over', in_onshape: false }), false);
  assert.equal(clock.pending, 0, 'nothing waits');
  await clock.advance(60_000);
  assert.equal(await reports.screenHelpLine('screen_help_opened', { help: 'step-later', in_onshape: false }), true);
  assert.deepEqual(sent(server).map((b) => b.help).slice(-2), ['step-3', 'step-later']);
});

// The changeover: a front server of before answers 400 front.bad_request to a help line.
for (const [what, step] of [['refused by a front server of before them', steps.report(errorReport('front.bad_request'))], ['lost', steps.drop()]]) {
  test(`a help line ${what} ends only the help lines: printer_chosen and the failure reports go on`, async () => {
    const { server, reports, clock } = setUp({ step: () => 'send' });
    server.script('POST', '/api/reports/failure', step);
    assert.equal(await reports.screenHelpLine(HELP_OPENED.what, fieldsOf(HELP_OPENED)), false);
    assert.equal(await reports.screenHelpLine(HELP_FOLLOWED.what, fieldsOf(HELP_FOLLOWED)), false, 'the help lines end');
    const [chosen] = PAGE_LINES;
    assert.equal(await reports.pageLine(chosen.what, fieldsOf(chosen)), true, 'printer_chosen still sendable');
    assert.equal(await reports.failure('page_failed', { detail: 'x' }), true);
    assert.equal(await reports.endingLine('last_ending_seen', { ending_id: 'j7c41a9e2', ended: 'done' }), true);
    assert.deepEqual(sent(server).map((b) => b.what), ['screen_help_opened', 'printer_chosen', 'page_failed', 'last_ending_seen']);
    assert.equal(clock.pending, 0, 'nothing retried');
  });
}

test('a refused printer line does not end the help lines', async () => {
  const { server, reports } = setUp({ step: () => 'send' });
  const [chosen] = PAGE_LINES;
  server.script('POST', '/api/reports/failure', steps.report(errorReport('front.bad_request')));
  assert.equal(await reports.pageLine(chosen.what, fieldsOf(chosen)), false);
  assert.equal(await reports.screenHelpLine(HELP_OPENED.what, fieldsOf(HELP_OPENED)), true);
});

test('a page that is not signed in sends no help line', async () => {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  const api = createApi({ transport: server.transport, clock, version: 'v', random: () => 0.5 });
  const reports = createReports({ api, clock, page: 'c1e0aa', step: () => 'parts', environment: ENVIRONMENT, signedIn: () => false });
  assert.equal(await reports.screenHelpLine(HELP_OPENED.what, fieldsOf(HELP_OPENED)), false);
  assert.deepEqual(sent(server), []);
});

test('a report without a part or a detail leaves those fields out', async () => {
  const { server, reports } = setUp({ step: () => 'none' });
  await reports.failure('storage_cleared');
  assert.deepEqual(sent(server), [{ page: 'c1e0aa', what: 'storage_cleared', step: 'none', browser: 'Chrome', browser_version: '131.0', software_3d: true }]);
});

test('the detail is cut to 1,000 characters and the browser\'s words to 40', async () => {
  const { server, reports } = setUp({ environment: { browser: 'B'.repeat(50), browser_version: '9'.repeat(45), software_3d: () => false } });
  await reports.failure('page_failed', { detail: 'x'.repeat(1500) });
  const [body] = sent(server);
  assert.equal(body.detail.length, 1000);
  assert.equal(body.browser.length, 40);
  assert.equal(body.browser_version.length, 40);
  assert.equal(body.software_3d, false);
});

test('a what the contract does not list is a fault of the page and is not sent', async () => {
  const { server, reports } = setUp();
  await assert.rejects(() => reports.failure('something_else'), /not a failure the contract lists/);
  assert.deepEqual(sent(server), []);
});

test('at REPORTS_PER_MIN reports in a minute, the next in that minute is dropped, and one a minute later is sent', async () => {
  const { clock, server, reports } = setUp();
  for (let i = 0; i < REPORTS_PER_MIN; i += 1) assert.equal(await reports.failure('page_failed', { detail: `${i}` }), true);
  await clock.advance(59_999);
  assert.equal(await reports.failure('page_failed', { detail: 'dropped' }), false);
  assert.equal(sent(server).length, REPORTS_PER_MIN);
  await clock.advance(1);
  assert.equal(await reports.failure('page_failed', { detail: 'sent' }), true);
  assert.deepEqual(sent(server).map((b) => b.detail), ['0', '1', '2', '3', 'sent']);
});

test('a loop guard\'s trip passes the limit a minute and is sent again on the policy\'s waits until it is taken', async () => {
  const { clock, server, reports } = setUp();
  for (let i = 0; i < REPORTS_PER_MIN; i += 1) await reports.failure('page_failed', { detail: `${i}` });
  server.script('POST', '/api/reports/failure', steps.drop(), steps.drop(), steps.answer(200, {}));
  const taken = reports.failure('loop_guard_tripped', { detail: 'request GET /x: 301 in 60 s' });
  await clock.advance(10_000);
  assert.equal(await taken, true);
  const trips = sent(server).filter((b) => b.what === 'loop_guard_tripped');
  assert.equal(trips.length, 3, 'two lost in a deploy\'s gap, the third taken');
  await clock.advance(600_000);
  assert.equal(sent(server).filter((b) => b.what === 'loop_guard_tripped').length, 3);
});

test('a report refused with front.too_many_reports is dropped and not sent again', async () => {
  const { clock, server, reports } = setUp();
  server.script('POST', '/api/reports/failure', steps.report(errorReport('front.too_many_reports')));
  assert.equal(await reports.failure('storage_refused'), false);
  await clock.advance(600_000);
  assert.equal(sent(server).length, 1);
});

test('a report that cannot be sent is dropped and never retried', async () => {
  const { clock, server, reports } = setUp();
  server.script('POST', '/api/reports/failure', steps.drop());
  assert.equal(await reports.failure('storage_refused'), false);
  await clock.advance(600_000);
  assert.equal(sent(server).length, 1);
  assert.equal(clock.pending, 0);
});

test('a page that is not signed in drops its reports, sending nothing', async () => {
  let signedIn = false;
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  const api = createApi({ transport: server.transport, clock, version: 'v', random: () => 0.5 });
  const reports = createReports({ api, clock, page: 'p', step: () => 'none', environment: MACHINE, signedIn: () => signedIn });
  assert.equal(await reports.failure('page_failed', { detail: 'before /api/me' }), false);
  assert.equal(await reports.drawing(LAYOUT_SUMMARY), false);
  assert.equal(server.requests.length, 0);
  signedIn = true;
  assert.equal(await reports.failure('page_failed'), true);
});

// ---- the drawing summaries, POST /api/reports/drawing

const MACHINE = {
  ...ENVIRONMENT, os: 'macOS', graphics_card: () => 'Apple M2', processors: 8, memory_gb: 8,
  pixel_ratio: () => 2, panel_width_px: () => 360, in_onshape: false,
};
const LAYOUT_SUMMARY = { view: 'layout', fps_typical: 18.5, fps_worst: 9.4, longest_hold_ms: 212.6, instances: 150 };
const PREVIEW_SUMMARY = {
  view: 'preview', fps_typical: 58.5, fps_worst: 31, first_layer_ms: 412, longest_hold_ms: 96,
  instances: 4, sliced_file_bytes: 1843207, sliced_file_lines: 120345,
};
const drawn = (server) => server.made('POST', '/api/reports/drawing').map((r) => JSON.parse(r.body));

test('a drawing summary of the Preview step carries exactly the contract\'s fields, the machine\'s from the browser', async () => {
  const { server, reports } = setUp({ environment: { ...MACHINE, software_3d: () => false } });
  assert.equal(await reports.drawing(PREVIEW_SUMMARY), true);
  const [body] = drawn(server);
  const want = { ...example('wizard-front/report-drawing-request.json'), page: 'c1e0aa' };
  assert.deepEqual(body, want);
  assert.deepEqual(Object.keys(body), Object.keys(want), 'in the contract\'s order');
  assert.equal(server.made('POST', '/api/reports/drawing')[0].headers['x-penguinslicer-wizard'], '1');
});

test('a drawing summary of the Layout view leaves out the Preview step\'s fields, says software drawing, and rounds the hold', async () => {
  const { server, reports } = setUp({ environment: { ...MACHINE, graphics_card: () => null, processors: undefined, memory_gb: undefined } });
  await reports.drawing({ ...LAYOUT_SUMMARY, first_layer_ms: 5, sliced_file_bytes: 1 });
  assert.deepEqual(drawn(server), [{
    page: 'c1e0aa', view: 'layout', fps_typical: 18.5, fps_worst: 9.4, longest_hold_ms: 213, instances: 150,
    browser: 'Chrome', browser_version: '131.0', os: 'macOS', drawing: 'software', panel_width_px: 360, pixel_ratio: 2, in_onshape: false,
  }]);
});

test('a drawing summary holds no part name, whatever its caller gives it', async () => {
  const { server, reports } = setUp({ environment: MACHINE });
  await reports.drawing({ ...LAYOUT_SUMMARY, name: 'Elevator Block Top', parts: ['Elevator Block Top'] });
  const text = server.made('POST', '/api/reports/drawing')[0].body;
  assert.equal(text.includes('Elevator'), false);
});

test('a summary of a use with no frame drawn while moving, or no first layer, is not sent: the contract has no figure for it', async () => {
  const { server, reports } = setUp();
  assert.equal(await reports.drawing({ ...LAYOUT_SUMMARY, fps_typical: null, fps_worst: null }), false);
  assert.equal(await reports.drawing({ ...PREVIEW_SUMMARY, first_layer_ms: null }), false);
  assert.equal(await reports.drawing({ ...LAYOUT_SUMMARY, longest_hold_ms: Number.NaN }), false);
  assert.deepEqual(drawn(server), []);
});

test('the machine\'s strings are cut to the contract\'s lengths', async () => {
  const { server, reports } = setUp({ environment: { ...MACHINE, os: 'o'.repeat(60), graphics_card: () => 'g'.repeat(200) } });
  await reports.drawing(LAYOUT_SUMMARY);
  const [body] = drawn(server);
  assert.equal(body.os.length, 40);
  assert.equal(body.graphics_card.length, 120);
});

test('drawing summaries and failures share the one limit of REPORTS_PER_MIN', async () => {
  const { server, reports } = setUp({ environment: MACHINE });
  for (let i = 0; i < REPORTS_PER_MIN - 1; i += 1) await reports.failure('page_failed');
  assert.equal(await reports.drawing(LAYOUT_SUMMARY), true);
  assert.equal(await reports.drawing(LAYOUT_SUMMARY), false);
  assert.equal(await reports.failure('page_failed'), false);
  assert.equal(drawn(server).length, 1);
});

test('a drawing summary that cannot be sent is dropped and never retried', async () => {
  const { clock, server, reports } = setUp({ environment: MACHINE });
  server.script('POST', '/api/reports/drawing', steps.drop());
  assert.equal(await reports.drawing(LAYOUT_SUMMARY), false);
  await clock.advance(600_000);
  assert.equal(server.made('POST', '/api/reports/drawing').length, 1);
});

// ---- the handler for every uncaught error and rejected promise

function fakeWindow() {
  const listeners = new Map();
  return {
    addEventListener: (type, fn) => listeners.set(type, fn),
    fire: (type, event) => listeners.get(type)(event),
    has: (type) => listeners.has(type),
  };
}

test('an uncaught error is reported as page_failed with its message and where it arose', async () => {
  const { server, reports } = setUp({ step: () => 'layout' });
  const target = fakeWindow();
  watchUncaught(target, reports);
  const error = new TypeError('instance.lay is undefined');
  target.fire('error', { message: 'Uncaught TypeError: instance.lay is undefined', filename: 'http://localhost/assets/layout.0123456789ab.js', lineno: 212, colno: 9, error });
  await new Promise((r) => setImmediate(r));
  const [body] = sent(server);
  assert.equal(body.what, 'page_failed');
  assert.equal(body.step, 'layout');
  assert.match(body.detail, /^uncaught: TypeError: instance\.lay is undefined at \/assets\/layout\.0123456789ab\.js:212:9/);
});

test('a rejected promise no one handled is reported as page_failed with its reason', async () => {
  const { server, reports } = setUp();
  const target = fakeWindow();
  watchUncaught(target, reports);
  target.fire('unhandledrejection', { reason: new RangeError('Invalid array length') });
  target.fire('unhandledrejection', { reason: 'a plain string' });
  await new Promise((r) => setImmediate(r));
  assert.deepEqual(sent(server).map((b) => b.detail.split('\n')[0]), ['unhandled rejection: RangeError: Invalid array length', 'unhandled rejection: a plain string']);
});

test('a storm of uncaught errors sends at most REPORTS_PER_MIN reports a minute, and none about a report that failed', async () => {
  const { server, reports } = setUp();
  const target = fakeWindow();
  watchUncaught(target, reports);
  server.script('POST', '/api/reports/failure', steps.drop());
  for (let i = 0; i < 20; i += 1) target.fire('error', { message: `boom ${i}`, error: new Error(`boom ${i}`) });
  await new Promise((r) => setImmediate(r));
  assert.equal(sent(server).length, REPORTS_PER_MIN);
});
