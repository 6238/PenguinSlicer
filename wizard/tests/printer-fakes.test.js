// The Node fake front server's printer requests (wizard/README-details.md, "By phase", phase 5
// item 1): each request of the contract answering its example files, case by case from
// tests/fakes/printer-cases.json, which the Python fake's test reads too, so that the two fakes
// answer alike; every code of the contract's table on demand, with the statuses the contract
// gives; a delivery job's stream the test feeds report by report; and a restart that closes every
// stream and lowers a delivery job's sequence.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { EXAMPLES, FakeFrontServer, PRINTER_CODES, VERSION, events, example, steps } from './fakes/front_server.js';
import { printerKind } from './fakes/printer.js';

const HERE = dirname(fileURLToPath(import.meta.url));
const CASES = JSON.parse(readFileSync(join(HERE, 'fakes', 'printer-cases.json'), 'utf8')).cases;
const CONTRACT = readFileSync(join(EXAMPLES, '..', 'wizard-front-server.md'), 'utf8');
const printerExample = (name) => example(`wizard-front/${name}`);

// (a front server of stage 1: the printer's model answers the pairing routes, which a front
// server of now has retired)
function setUp(setup = {}) {
  const server = new FakeFrontServer({ printersBefore: true });
  if (setup.printer) {
    const body = printerExample(setup.printer);
    server.setPrinter({ printer: { ...body.printer, ...setup.printer_with } });
  }
  if (setup.mine) server.setMine(printerExample(setup.mine));
  for (const code of setup.offered ?? []) server.offerCode(code);
  for (const [id, given] of Object.entries(setup.deliveries ?? {})) {
    if (typeof given === 'string') server.setDelivery(id, printerExample(given).progress);
    else server.setDelivery(id, given.report, { slice: given.slice, kept: given.kept });
  }
  return server;
}

async function ask(server, { method, path, body, send_json: json, no_group: noGroup }) {
  // as the page sends them: the current group, and the wizard's mark on a changing request
  const headers = { ...(noGroup ? {} : { 'X-PenguinSlicer-Group': 'g' }), ...(method === 'GET' ? {} : { 'X-PenguinSlicer-Wizard': '1' }) };
  let sent;
  if (body) sent = JSON.stringify(printerExample(body));
  else if (json !== undefined) sent = JSON.stringify(json);
  const answer = await server.transport.send({ method, path, headers, body: sent });
  const text = await answer.text();
  return { status: answer.status, body: text ? JSON.parse(text) : null, header: answer.header };
}

for (const kase of CASES) {
  test(`the Node fake answers as the example files: ${kase.name}`, async () => {
    const server = setUp(kase.setup);
    for (const request of kase.requests) {
      const got = await ask(server, request);
      const where = `${request.method} ${request.path}`;
      assert.equal(got.status, request.status, where);
      if (request.file) assert.deepEqual(got.body, printerExample(request.file), where);
      else if (request.code) assert.equal(got.body.code, request.code, where);
      else assert.deepEqual(got.body, request.body_json, where);
      assert.equal(got.header('X-PenguinSlicer-Version'), VERSION);
      assert.equal(got.header('Cache-Control'), 'no-store');
    }
  });
}

// One request of each kind, as the fake's refusals name them.
const OF_KIND = {
  status: { method: 'GET', path: '/api/printer' },
  mine: { method: 'GET', path: '/api/printer/mine' },
  pair: { method: 'POST', path: '/api/printer/pairing', body: 'printer-pairing-request.json' },
  unpair: { method: 'DELETE', path: '/api/printer/pairing' },
  send: { method: 'POST', path: '/api/printer/deliveries', body: 'printer-send-request.json' },
  delivery: { method: 'GET', path: '/api/printer/deliveries/j5b20e7c4' },
  events: { method: 'GET', path: '/api/printer/deliveries/j5b20e7c4/events' },
  cancel: { method: 'POST', path: '/api/printer/deliveries/j5b20e7c4/cancel' },
  stop_following: { method: 'POST', path: '/api/printer/deliveries/j5b20e7c4/stop-following' },
  print_stop: { method: 'POST', path: '/api/printer/print-stop', send_json: { print: 'j5b20e7c4' } },
  warning_answer: { method: 'POST', path: '/api/printer/warning-answer', send_json: { print: 'j8c03a5f1', warning: 'q5d0c3b7a91e2f486', answer: 'ignore' } },
  connection_change: { method: 'POST', path: '/api/printer/connection-change', body: 'printer-connection-change-request.json' },
};

for (const entry of PRINTER_CODES.examples) {
  for (const kind of entry.kinds) {
    test(`on demand, ${entry.code} to a request of kind ${kind} is its example file`, async () => {
      const server = setUp();
      server.refuse(kind, entry.code, { retryAfter: entry.retry_after });
      const got = await ask(server, OF_KIND[kind]);
      assert.equal(got.status, PRINTER_CODES.codes[entry.code].status);
      assert.deepEqual(got.body, printerExample(entry.file));
      assert.equal(got.body.code, entry.code, `${entry.file} is an answer of ${entry.code}`);
      assert.equal(got.header('Retry-After'), entry.retry_after === undefined ? null : String(entry.retry_after));
      // once: the next request of the kind meets the model again
      assert.equal(server.printer.refusals.length, 0);
    });
  }
}

test('a rate-limited refusal names the wait its Retry-After gives, whatever wait the test asks for', async () => {
  const cases = [[1, 'Wait 1 second, then try again.'], [7, 'Wait 7 seconds, then try again.'],
    [45, 'Wait a minute, then try again.']];
  for (const kind of ['send', 'pair', 'cancel']) {
    for (const [wait, remedy] of cases) {
      const server = setUp();
      server.refuse(kind, 'delivery.rate_limited', { retryAfter: wait });
      const got = await ask(server, OF_KIND[kind]);
      assert.equal(got.status, 429);
      assert.equal(got.header('Retry-After'), String(wait));
      assert.equal(got.body.remedy, remedy, `${kind} with Retry-After ${wait}`);
    }
  }
});

test('on demand, every code of the table is refused with its status and retryable, as an error report', async () => {
  for (const [code, { status, retryable, action }] of Object.entries(PRINTER_CODES.codes)) {
    const server = setUp();
    server.refuse('send', code);
    const got = await ask(server, OF_KIND.send);
    assert.equal(got.status, status, code);
    assert.equal(got.body.code, code);
    assert.equal(got.body.retryable, retryable, code);
    if (action) assert.equal(got.body.action, action, code);
    for (const field of ['message', 'remedy', 'detail']) assert.equal(typeof got.body[field], 'string', code);
  }
});

// The codes and statuses of the contract's tables: "The codes of the printer requests", with the
// send's answers for the rows that say "as listed above".
function contractCodes() {
  const section = (heading) => {
    const start = CONTRACT.indexOf(heading);
    const end = CONTRACT.indexOf('\n### ', start + heading.length);
    return CONTRACT.slice(start, end < 0 ? undefined : end);
  };
  const rows = (text) => text.split('\n').filter((l) => l.startsWith('| `') || l.startsWith('| Any'))
    .map((l) => l.split('|').slice(1, -1).map((c) => c.trim()));
  const found = {};
  for (const cells of rows(section('### `POST /api/printer/deliveries` — send'))) {
    const status = /`(\d{3})`/.exec(cells[0]);
    const code = /`([a-z]+\.[a-z_]+)`/.exec(cells[2]);
    const retryable = /`retryable` (true|false)/.exec(cells[2]);
    if (status && code && retryable) found[code[1]] = { status: Number(status[1]), retryable: retryable[1] === 'true' };
  }
  for (const cells of rows(section('### The codes of the printer requests'))) {
    const status = /`(\d{3})`/.exec(cells[1]);
    if (!status) continue;
    for (const [, code] of cells[0].matchAll(/`([a-z]+\.[a-z_]+)`/g)) {
      const retryable = cells[3] === 'true' || cells[3] === 'false' ? cells[3] === 'true' : found[code]?.retryable;
      found[code] = { status: Number(status[1]), retryable };
    }
  }
  return found;
}

test('the fakes\' table of codes has the contract\'s status and retryable for every code the contract lists', () => {
  const contract = contractCodes();
  assert.ok(Object.keys(contract).length >= 24, 'the contract\'s tables were read');
  for (const [code, { status, retryable }] of Object.entries(contract)) {
    assert.ok(code in PRINTER_CODES.codes, `${code} is in the fakes' table`);
    assert.equal(PRINTER_CODES.codes[code].status, status, code);
    if (retryable !== undefined) assert.equal(PRINTER_CODES.codes[code].retryable, retryable, code);
  }
});

// The examples' README: each phase 5 error report it gives as an answer, with the kinds of the
// requests it names (`POST …/cancel` read by its path's end).
function readmeRefusals() {
  const text = readFileSync(join(EXAMPLES, 'wizard-front', 'README.md'), 'utf8');
  const kindOf = (method, path) => {
    const full = path.startsWith('…') ? `/api/printer/deliveries/j5b20e7c4${path.slice(1)}` : path.replace('<delivery>', 'j5b20e7c4');
    return printerKind(method, full);
  };
  const found = [];
  for (const line of text.split('\n')) {
    const row = /^\| \[([\w.-]+)\]\([^)]+\) \| The `(\d{3})` answer to (.+) \| 5 \|$/.exec(line);
    if (!row) continue;
    const body = printerExample(row[1]);
    if (typeof body.code !== 'string') continue;
    const kinds = [...row[3].matchAll(/`([A-Z]+) ([^`]+)`/g)].map((m) => kindOf(m[1], m[2])).filter(Boolean);
    const retry = /`Retry-After: (\d+)`/.exec(row[3]);
    found.push({ file: row[1], status: Number(row[2]), code: body.code, kinds, retryAfter: retry ? Number(retry[1]) : undefined });
  }
  return found;
}

test('every error report the examples give as an answer is in the fakes\' table, for each request it answers, with its status and Retry-After', () => {
  const refusals = readmeRefusals();
  assert.ok(refusals.length >= 30, 'the README was read');
  for (const { file, status, code, kinds, retryAfter } of refusals) {
    assert.ok(kinds.length > 0, `${file} names a printer request`);
    assert.equal(PRINTER_CODES.codes[code]?.status, status, `${file}: ${code}`);
    // Each file is the fakes' answer to at least one of its requests; where two files answer one
    // request with one code (a send's own limit, and a repeat's counted with the status
    // requests), the fakes give one of them, and it is one the README gives.
    const own = PRINTER_CODES.examples.filter((e) => e.file === file);
    assert.ok(own.length > 0, `${file} is an answer of the fakes`);
    for (const entry of own) assert.equal(entry.retry_after, retryAfter, `${file}'s Retry-After`);
    for (const kind of kinds) {
      const entry = PRINTER_CODES.examples.find((e) => e.code === code && e.kinds.includes(kind));
      assert.ok(entry, `${code} to ${kind} has an example in the fakes`);
      assert.ok(refusals.some((r) => r.file === entry.file && r.kinds.includes(kind)), `${entry.file} answers ${kind}`);
    }
  }
  // and no entry of the table names a file the README does not give for that request, or a file
  // of another code
  for (const entry of PRINTER_CODES.examples) {
    assert.equal(printerExample(entry.file).code, entry.code, `${entry.file} is an answer of ${entry.code}`);
    const row = refusals.find((r) => r.file === entry.file);
    assert.ok(row, `${entry.file} is in the README`);
    for (const kind of entry.kinds) assert.ok(row.kinds.includes(kind), `${entry.file} answers ${kind}`);
  }
});

// The reports of the contract's example stream, in order.
function exampleReports() {
  const text = readFileSync(join(EXAMPLES, 'wizard-front', 'printer-delivery-events.txt'), 'utf8');
  return [...text.matchAll(/^event: progress\nid: \d+\ndata: (.*)$/gm)].map((m) => JSON.parse(m[1]));
}

async function openStream(server, id) {
  const answer = await server.transport.send({ method: 'GET', path: `/api/printer/deliveries/${id}/events`, headers: { 'X-PenguinSlicer-Group': 'g' } });
  const got = { text: '', ended: false, failed: false };
  got.done = answer.chunks((text) => { got.text += text; }).then(() => { got.ended = true; }, () => { got.failed = true; });
  return { answer, got };
}

test('a delivery job\'s stream sends the version and the latest report at once, then each report the test feeds, and closes after the final one', async () => {
  const reports = exampleReports();
  const server = setUp();
  server.setDelivery('j5b20e7c4', reports[0]);
  const { answer, got } = await openStream(server, 'j5b20e7c4');
  assert.equal(answer.status, 200);
  assert.equal(answer.header('Content-Type'), 'text/event-stream');
  await Promise.resolve();
  assert.equal(got.text, events.version() + events.progress(reports[0]));
  for (const report of reports.slice(1)) server.feedDelivery('j5b20e7c4', report);
  await got.done;
  assert.equal(got.ended, true);
  assert.equal(got.text, events.version() + reports.map((r) => events.progress(r)).join(''));
  // the latest report is the final one, asked as well
  const asked = await ask(server, OF_KIND.delivery);
  assert.deepEqual(asked.body, { progress: reports.at(-1) });
});

// The stale printing delivery job of the case "stop following: accepted …", and the case's setup.
const STALE_CASE = CASES.find((c) => c.name.startsWith('stop following: accepted for a stale'));
const QUEUED_CASE = CASES.find((c) => c.name.startsWith('cancel: a queued delivery job'));

for (const [what, kase, path, file] of [
  ['an accepted stop-following', STALE_CASE, '/api/printer/deliveries/j5b20e7c4/stop-following', 'printer-stop-following.json'],
  ['a cancel at once', QUEUED_CASE, '/api/printer/deliveries/j7d03a9e5/cancel', 'printer-cancel-cancelled.json'],
]) {
  test(`${what} sends the final report on the delivery job's open stream, which then ends`, async () => {
    const server = setUp(kase.setup);
    const [id, { report }] = Object.entries(kase.setup.deliveries)[0];
    const { got } = await openStream(server, id);
    await Promise.resolve();
    assert.equal(got.text, events.version() + events.progress(report));
    const answer = await ask(server, { method: 'POST', path });
    await got.done;
    assert.equal(got.ended, true);
    const final = printerExample(file).progress;
    assert.deepEqual(answer.body, { progress: final });
    const opening = events.version() + events.progress(report);
    assert.ok(got.text.startsWith(opening));
    const last = /^event: progress\nid: (\d+)\ndata: (.*)\n\n$/.exec(got.text.slice(opening.length));
    assert.ok(last, got.text);
    assert.equal(Number(last[1]), final.sequence);
    assert.deepEqual(JSON.parse(last[2]), final);
  });
}

test('a stream opened after the final report sends it and closes', async () => {
  const done = printerExample('printer-delivery-done.json').progress;
  const server = setUp();
  server.setDelivery(done.job, done);
  const { got } = await openStream(server, done.job);
  await got.done;
  assert.equal(got.text, events.version() + events.progress(done));
});

test('a restart closes every stream, slice jobs\' included, and lowers each delivery job\'s sequence, its print figures and the printer\'s word left out until the next report, as the real relay rebuilds it', async () => {
  const printing = printerExample('printer-delivery-printing.json').progress;
  const server = setUp();
  server.setDelivery(printing.job, printing);
  const delivery = await openStream(server, printing.job);
  const slice = steps.stream([events.version()]);
  server.script('GET', '/api/slices/3f9a1c2b/events', slice);
  const sliceAnswer = await server.transport.send({ method: 'GET', path: '/api/slices/3f9a1c2b/events', headers: {} });
  const sliceDone = sliceAnswer.chunks(() => {}).then(() => 'ended', () => 'cut');
  server.restart({ sequence: 40 });
  await delivery.got.done;
  assert.equal(delivery.got.failed, true);
  assert.equal(await sliceDone, 'cut');
  const asked = await ask(server, OF_KIND.delivery);
  const { percent, layer, total_layers: totalLayers, remaining_min: remaining, expected_s: expected, fraction,
    printer_stage: printerStage, printer_stage_label: printerStageLabel, ...kept } = printing;
  assert.deepEqual(asked.body, { progress: { ...kept, sequence: 40 } });
  const reopened = await openStream(server, printing.job);
  await Promise.resolve();
  assert.equal(reopened.got.text, events.version() + events.progress({ ...kept, sequence: 40 }));
  server.feedDelivery(printing.job, { ...printing, sequence: 41 });
  assert.ok(reopened.got.text.endsWith(events.progress({ ...printing, sequence: 41 })));
  assert.deepEqual([percent, layer, totalLayers, remaining, expected, fraction], [38, 76, 200, 33, 3629.0, 0.442]);
});

test('the fake\'s printer state follows its own answers: a pairing sets the status, an unpairing clears it', async () => {
  const server = setUp();
  await ask(server, { method: 'POST', path: '/api/printer/pairing', body: 'printer-pairing-request.json' });
  assert.deepEqual((await ask(server, OF_KIND.status)).body, printerExample('printer-paired.json'));
  await ask(server, OF_KIND.unpair);
  assert.deepEqual((await ask(server, OF_KIND.status)).body, printerExample('printer-no-printer.json'));
});

test('the pairing code is read as printer delivery reads it: spaces and hyphens dropped, small letters as capitals', async () => {
  for (const code of ['b6mq dn77', 'B6MQ-DN77', ' b6-mq-dn-77 ']) {
    const server = setUp();
    const got = await ask(server, { method: 'POST', path: '/api/printer/pairing', send_json: { code } });
    assert.equal(got.status, 201, code);
  }
});
