// The slice tools (engine/tools/slice.js): a plate is submitted once however often it is asked for, a
// slice lost in a restart of the slice service is submitted again once, and what a slice came to is
// said in the page's words. How a slice is submitted and followed is held by the page's own tests.
import { after, test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { tools as plateTools } from '../../engine/tools/plate.js';
import { tools as settingsTools } from '../../engine/tools/settings.js';
import { tools as sliceTools } from '../../engine/tools/slice.js';
import { EXPIRED_WHAT } from '../../src/slicing-sentences.js';
import { errorReport, example, steps } from '../fakes/front_server.js';
import { boxOf, plateBench } from './plate-bench.js';

const DONE = example('wizard-front/slice-done.json').progress;
const going = (state, more = {}) => ({ progress: { job: '3f9a1c2b', state, sequence: 3, elapsed_s: 12.4, expected_s: 75, ...more } });
const RUNNING = going('running', { stage: 'generating_walls', stage_label: 'Generating walls', fraction: 0.428 });
const failed = (code, more = {}) => going('failed', { error: { ...errorReport(code), ...more } });
const HOUR = 3600;

const benches = [];
after(() => Promise.all(benches.map((b) => b.close())));

// A plate with one block. `says(answer)` sets what the front server says of its slice from then on: a
// body, or the code it refuses with; `submitted()` counts the slices asked for.
async function setUp({ parts = true, drawn = false } = {}) {
  const made = plateBench([...plateTools, ...settingsTools, ...sliceTools], { drawn });
  benches.push(made.bench);
  const { front, ask, bench } = made;
  let now = { progress: DONE };
  const own = front.unscripted;
  front.unscripted = (method, path, ...rest) => {
    if (method === 'GET' && path === '/api/slices/3f9a1c2b') return typeof now === 'string' ? steps.report(errorReport(now)) : steps.answer(200, now);
    const step = own(method, path, ...rest);
    if (method === 'POST' && path === '/api/slices') now = typeof now === 'string' ? RUNNING : now;
    return step;
  };
  await made.make();
  if (parts) await ask('add_parts', { units: 'mm' }, { files: [boxOf('block', [60, 40, 10])] });
  return { ...made, says: (answer) => { now = answer; }, submitted: () => front.made('POST', '/api/slices').length, submissions: () => front.made('POST', '/api/slices').map((r) => JSON.parse(String(r.body)).submission_id), later: (s) => { bench.clock.t += s * 1000; } };
}

test('a plate is sliced once, waited for, and its figures come from the slice', async () => {
  const on = await setUp();
  assert.deepEqual([(await on.ask('see_slice')).state, on.submitted()], ['not_sliced', 0]);
  on.says(RUNNING);
  const begun = await on.ask('slice_plate');
  assert.deepEqual([begun.state, begun.slice, begun.stage_label, begun.percent, begun.wait], ['running', '3f9a1c2b', 'Generating walls', 42, { for: 'slice', id: '3f9a1c2b', seen: 'running' }]);
  assert.equal((await on.ask('see_slice')).wait ?? null, null);
  assert.equal((await on.ask('see_slice', { wait: true })).wait.seen, 'running');
  on.says({ progress: DONE });
  const done = await on.ask('slice_plate');
  const { summary } = DONE.sliced_file;
  assert.deepEqual([done.state, done.current, done.time_min, done.grams, done.metres, done.layers, done.warnings, done.wait ?? null], ['done', true, 36, summary.filament_g, summary.filament_m, summary.layer_count, [], null]);
  assert.match(done.good_until, /T\d\d:\d\d:\d\d-0[78]:00$/);
  assert.equal(on.submitted(), 1);
  assert.deepEqual((await on.ask('see_plate')).next.print, { ready: true });
});

test('a plate changed since says so, cannot be printed, and is sliced again when asked', async () => {
  const on = await setUp();
  await on.ask('slice_plate');
  await on.ask('choose_settings', { walls: 9 });
  const seen = await on.ask('see_slice');
  assert.deepEqual([seen.state, seen.current, seen.lines[0].fix.tool], ['done', false, 'slice_plate']);
  assert.equal((await on.ask('see_plate')).next.print.ready, false);
  await on.ask('slice_plate');
  assert.equal(on.submitted(), 2);
});

test('a slice lost in a restart is submitted again once, and one past its two hours is not', async () => {
  const on = await setUp();
  on.says(RUNNING);
  await on.ask('slice_plate');
  on.says('front.slice_unknown');
  const again = await on.ask('see_slice');
  assert.deepEqual([again.state, on.submitted(), again.lines.length], ['running', 2, 1]);
  const [first, second] = on.submissions();
  assert.equal(second, first, 'two calls that find it lost at once make one slice');
  assert.deepEqual([(await on.ask('see_slice')).lines, on.submitted()], [[], 2]);

  on.says('front.slice_unknown');
  on.later(2 * HOUR);
  const late = await on.ask('see_slice');
  assert.deepEqual([late.state, on.submitted(), late.lines.at(-1).fix.tool], ['expired', 2, 'slice_plate']);
  assert.ok(late.lines.at(-1).text.startsWith(EXPIRED_WHAT));
});

test('a lost slice of a plate that has changed since is left alone', async () => {
  const on = await setUp();
  await on.ask('slice_plate');
  await on.ask('choose_settings', { walls: 9 });
  on.says('front.slice_unknown');
  assert.deepEqual([(await on.ask('see_slice')).state, on.submitted()], ['expired', 1]);
});

test('a slice that failed is an answer with the page\'s words and first button, and is not tried again in vain', async () => {
  const on = await setUp();
  on.says(failed('slice.empty_layers', { action: 'enable_supports' }));
  const { failure, state } = await on.ask('slice_plate');
  const report = errorReport('slice.empty_layers');
  assert.deepEqual([state, failure.code, failure.message, failure.remedy, failure.fix.arguments.supports], ['failed', report.code, report.message, report.remedy, true]);
  await on.ask('slice_plate');
  assert.equal(on.submitted(), 1);
  on.says(failed('slice.timeout'));
  await on.ask('slice_plate');
  assert.equal(on.submitted(), 2);
});

test('a plate that cannot be sliced is refused with the line that holds the page, and nothing is submitted', async () => {
  const empty = await setUp({ parts: false });
  assert.match((await empty.ask('slice_plate')).error.message, /^Parts first: /);
  const on = await setUp();
  const shown = await on.ask('arrange_plate', { steps: [{ do: 'move', instances: [1], x: 0, y: 0 }] });
  const { error } = await on.ask('slice_plate');
  assert.deepEqual([error.message, error.fix.tool], [shown.problems[0].line, 'arrange_plate']);
  await on.ask('arrange_plate', { steps: [{ do: 'arrange' }] });
  on.front.profileProblems = [{ printer: 'Bambu Lab H2S 0.6 nozzle', setting: 'outer_wall_speed', value: '900', limit: '600' }];
  const held = (await on.ask('slice_plate')).error;
  assert.deepEqual([held?.fix?.tool, empty.submitted() + on.submitted()], ['choose_settings', 0]);
  delete on.front.profileProblems;
  on.front.script('POST', '/api/slices', steps.report(errorReport('slice.busy')));
  assert.deepEqual([(await on.ask('slice_plate')).error.code, (await on.ask('slice_plate')).state], ['slice.busy', 'done']);
});

test('a layer of the sliced file is drawn', async () => {
  const on = await setUp({ drawn: true });
  await on.ask('slice_plate');
  on.front.script('GET', /\/api\/slices\/3f9a1c2b\/file/, { kind: 'answer', status: 200, body: '', raw: new Uint8Array(readFileSync(new URL('../sliced/spacer-1.gcode.3mf', import.meta.url))).buffer, headers: { 'Content-Type': 'application/octet-stream' } });
  const { pictures } = await on.ask('see_slice', { layer: 'first' });
  assert.equal(String.fromCharCode(...pictures[0].data.slice(1, 4)), 'PNG');
});
