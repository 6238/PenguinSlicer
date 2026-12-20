// The page's line config_file_chosen of stage 3 before other Onshape groups (src/reports.js;
// contracts/wizard-front-server.md, "To be built: stage 3 of the plan before other Onshape groups"):
// sent through pageLine with exactly its example's fields, never a file's name or contents, and a
// refusal by a front server of before it (which answers 400) ends that line alone, never the lines
// of several printers.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { createApi } from '../src/api.js';
import { createReports } from '../src/reports.js';
import { FakeClock } from './fakes/clock.js';
import { EXAMPLES, FakeFrontServer, errorReport, example, steps } from './fakes/front_server.js';

const LINE = JSON.parse(readFileSync(join(EXAMPLES, 'to-be-built', 'wizard-front', 'report-failure-config-file-chosen.json'), 'utf8'));
const HEAD = ['page', 'what', 'step', 'browser', 'browser_version', 'software_3d'];
const fieldsOf = (body) => Object.fromEntries(Object.entries(body).filter(([k]) => !HEAD.includes(k)));

function setUp() {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => 'g-1', random: () => 0.5 });
  const reports = createReports({ api, clock, page: LINE.page, step: () => LINE.step, environment: { browser: 'Chrome', browser_version: '131.0', software_3d: () => false } });
  return { server, reports };
}
const sent = (server) => server.made('POST', '/api/reports/failure').map((r) => JSON.parse(r.body));

test('config_file_chosen carries exactly its example\'s fields, and nothing of the file but its size', async () => {
  const { server, reports } = setUp();
  assert.equal(await reports.pageLine('config_file_chosen', { ...fieldsOf(LINE), file_name: 'penguinslicer-6238-2026-12-15.json', text: '{"kind"' }), true);
  assert.deepEqual(sent(server), [LINE]);
});

test('a press that ended with no file sends null for the file\'s size and reading', async () => {
  const { server, reports } = setUp();
  await reports.pageLine('config_file_chosen', { chooser: 'cancelled' });
  assert.deepEqual(fieldsOf(sent(server)[0]), { chooser: 'cancelled', file_bytes: null, file_read: null });
});

test('a front server that refuses config_file_chosen ends that line, and the lines of several printers still go', async () => {
  const { server, reports } = setUp();
  server.script('POST', '/api/reports/failure', steps.report(errorReport('front.bad_request')));
  assert.equal(await reports.pageLine('config_file_chosen', fieldsOf(LINE)), false);
  assert.equal(await reports.pageLine('config_file_chosen', fieldsOf(LINE)), false);
  const lost = example('wizard-front/report-failure-catalog-lost-shown.json');
  assert.equal(await reports.pageLine('catalog_lost_shown', { lost: lost.lost }), true);
  assert.deepEqual(sent(server).map((b) => b.what), ['config_file_chosen', 'catalog_lost_shown']);
});
