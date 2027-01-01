// The module that makes every request (src/api.js): the headers the contract's "Rules for every
// request" require, how an answer becomes what the caller gets, the version on every answer,
// and the wizard's own report for an answer it cannot read.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { fetchTransport, readBody } from '../src/seams/transport.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer, choosingExample, errorReport,errorReportProblems, example, steps } from './fakes/front_server.js';

const PAGE = '20261126T101010Z-abcdef0';
const GROUP = '61a9c0d2e4b7f80012345678';

// (a front server of stage 1, whose pairing routes this file's tests of a request's recovery use)
function setUp({ group = GROUP } = {}) {
  const clock = new FakeClock();
  const server = new FakeFrontServer({ printersBefore: true });
  const api = createApi({ transport: server.transport, clock, version: PAGE, currentGroup: () => group, random: () => 0.5 });
  return { clock, server, api };
}

test('every request carries the page version, and none carries the mark unless it changes something', async () => {
  const { server, api } = setUp();
  await api.get('/api/me');
  await api.get('/api/configuration');
  const [me, configuration] = server.requests;
  assert.equal(me.headers['x-penguinslicer-page'], PAGE);
  assert.equal(configuration.headers['x-penguinslicer-page'], PAGE);
  assert.equal(me.headers['x-penguinslicer-wizard'], undefined);
  assert.equal(configuration.headers['x-penguinslicer-wizard'], undefined);
});

test('every POST, PUT and DELETE carries the wizard mark', async () => {
  const { server, api } = setUp();
  await api.post('/api/slices', { json: example('plate-configuration-phase-2.json') });
  await api.put('/api/configuration', { json: example('wizard-front/configuration-write-request.json') });
  await api.request('DELETE', '/api/printer/pairing');
  assert.deepEqual(server.requests.map((r) => [r.method, r.headers['x-penguinslicer-wizard']]),
    [['POST', '1'], ['PUT', '1'], ['DELETE', '1']]);
});

test('a request that acts for a group names the current group; one that does not, does not', async () => {
  const { server, api } = setUp();
  await api.get('/api/me');
  await api.get('/api/settings-table');
  await api.get('/api/configuration');
  await api.post('/api/slices', { json: {} });
  assert.deepEqual(server.requests.map((r) => [r.path, r.headers['x-penguinslicer-group']]), [
    ['/api/me', undefined], ['/api/settings-table', undefined], ['/api/configuration', GROUP], ['/api/slices', GROUP]]);
});

test('the catalog\'s pass-throughs name no group; a filament\'s values and the shape=new read name the current group', async () => {
  const { server, api } = setUp();
  await api.post('/api/catalog/entries', { json: { printers: [], filaments: [] } });
  await api.get('/api/catalog/offered');
  await api.get('/api/settings-table?format=2');
  await api.get('/api/filament-values?alias=Generic%20PETG&printer=Bambu%20Lab%20H2S%200.6%20nozzle&nozzle_flow=high_flow');
  await api.get('/api/configuration?shape=new');
  assert.deepEqual(server.requests.map((r) => [r.path.split('?')[0], r.headers['x-penguinslicer-group']]), [
    ['/api/catalog/entries', undefined], ['/api/catalog/offered', undefined], ['/api/settings-table', undefined],
    ['/api/filament-values', GROUP], ['/api/configuration', GROUP]]);
});

test('before the current group is known, no group is named', async () => {
  const { server, api } = setUp({ group: null });
  await api.get('/api/configuration');
  assert.equal(server.requests[0].headers['x-penguinslicer-group'], undefined);
});

test('a plain download link names the group in its query', () => {
  const { api } = setUp();
  assert.equal(api.link('/api/slices/3f9a1c2b/file'), `/api/slices/3f9a1c2b/file?group=${GROUP}`);
  assert.equal(api.link('/api/slices/3f9a1c2b/file?x=1'), `/api/slices/3f9a1c2b/file?x=1&group=${GROUP}`);
});

test('forConfiguration names another configuration on every request and link, read at each call, and none where a request acts for none', async () => {
  const { server, api } = setUp();
  let shown = '5f0c2a9e1b7d4c3a8e6f1234';
  const other = api.forConfiguration(() => shown);
  await other.get('/api/configuration');
  await other.put('/api/configuration', { json: {} });
  await other.get('/api/catalog/offered');
  assert.equal(other.link('/api/x'), '/api/x?group=5f0c2a9e1b7d4c3a8e6f1234');
  shown = '6202bb11c0ffee0098765432';
  await other.get('/api/configuration');
  await api.get('/api/configuration');
  assert.deepEqual(server.requests.map((r) => r.headers['x-penguinslicer-group']),
    ['5f0c2a9e1b7d4c3a8e6f1234', '5f0c2a9e1b7d4c3a8e6f1234', undefined, '6202bb11c0ffee0098765432', GROUP]);
});

test('a JSON body is sent as JSON, and bytes as they are', async () => {
  const { server, api } = setUp();
  const bytes = new Uint8Array([1, 2, 3]);
  await api.post('/api/slices', { json: { plate_id: 'p' } });
  await api.post('/api/parts?units=in', { bytes, upload: true });
  assert.equal(server.requests[0].headers['content-type'], 'application/json');
  assert.equal(server.requests[0].body, '{"plate_id":"p"}');
  assert.equal(server.requests[1].headers['content-type'], 'application/octet-stream');
  assert.equal(server.requests[1].body, bytes);
});

test('the page never names the user or a cookie', async () => {
  const { server, api } = setUp();
  await api.get('/api/me');
  await api.post('/api/slices', { json: {} });
  for (const request of server.requests) {
    assert.deepEqual(Object.keys(request.headers).filter((h) => /cookie|user/.test(h)), []);
  }
});

test('a successful answer gives its status and its JSON body', async () => {
  const { api } = setUp();
  assert.deepEqual(await api.get('/api/me'), { ok: true, status: 200, body: choosingExample('wizard-front/me.json') });
  assert.deepEqual(await api.post('/api/reports/failure', { json: {}, once: true }), { ok: true, status: 204, body: null });
});

test('an error report reaches the caller whole, by its code, with its status', async () => {
  const { server, api } = setUp();
  const report = errorReport('slice.busy', { retryable: true });
  server.script('POST', '/api/slices', steps.report(report, { status: 503 }));
  assert.deepEqual(await api.post('/api/slices', { json: {} }), { ok: false, status: 503, report });
});

// A deploy's overlap (the review of the whole of stage 1, finding 4): a front server older than
// the page refuses what only the page's own release takes, the catalog's entries (a route it
// lacks) and a submit with the configuration's ids (which its slice service of now, passed the
// body unchanged, refuses). Each is retried quietly, by the one retry policy, until the page's
// own front server answers; from a front server as new as the page, each is the caller's.
for (const [path, code] of [['/api/catalog/entries', 'front.no_such_request'], ['/api/slices', 'slice.bad_plate_configuration']]) {
  test(`POST ${path} refused ${code} by a front server older than the page is retried quietly until the page's own answers`, async () => {
    const clock = new FakeClock();
    const server = new FakeFrontServer({ before: true });
    const api = createApi({ transport: server.transport, clock, version: PAGE, currentGroup: () => GROUP, random: () => 0.5 });
    server.script('POST', path, steps.report(errorReport(code)), steps.report(errorReport(code)));
    let answer = null;
    api.post(path, { json: {} }).then((a) => { answer = a; });
    await server.arrived(1);
    await clock.advance(1000);
    await server.arrived(2);
    assert.equal(answer, null, 'never handed to the caller');
    assert.equal(api.board.state().kind, 'none', 'nothing on the panel line');
    server.serveAsBefore(false);
    server.script('POST', path, steps.answer(200, { done: true }));
    await clock.advance(1414);
    await server.arrived(3);
    for (let i = 0; i < 20; i += 1) await Promise.resolve();
    assert.deepEqual(answer, { ok: true, status: 200, body: { done: true } });
  });

  test(`POST ${path} refused ${code} by a front server as new as the page is the caller's`, async () => {
    const { server, api } = setUp();
    server.script('POST', path, steps.report(errorReport(code)));
    const answer = await api.post(path, { json: {} });
    assert.equal(answer.ok, false);
    assert.equal(answer.report.code, code);
  });
}

test('a front server older than the page refusing another request, or another code, is the caller\'s', async () => {
  const server = new FakeFrontServer({ before: true });
  const api = createApi({ transport: server.transport, clock: new FakeClock(), version: PAGE, currentGroup: () => GROUP });
  server.script('GET', '/api/printer', steps.report(errorReport('front.no_such_request')));
  server.script('POST', '/api/slices', steps.report(errorReport('slice.busy', { retryable: true }), { status: 503 }));
  assert.equal((await api.get('/api/printer')).report.code, 'front.no_such_request');
  assert.equal((await api.post('/api/slices', { json: {} })).report.code, 'slice.busy');
});

// The sign-in trip (wizard/README-details.md, "Signing in and signing out"): an answer of
// front.not_signed_in on an open page sends the page on the trip, which in phase 2 signs the
// development identity in again at once (the front server's restart on one machine with no
// cookie key given); the joined suite found the page showing the refusal instead.
function withTrip({ leaves = true } = {}) {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  const told = [];
  const signIn = { refused: (report) => { told.push(['refused', report.code]); return leaves; }, answered: () => told.push(['answered']) };
  const api = createApi({ transport: server.transport, clock, version: PAGE, currentGroup: () => GROUP, signIn });
  return { clock, server, api, told };
}

test('a request answered front.not_signed_in sends the page on the sign-in trip and shows nothing', async () => {
  const { server, api, told } = withTrip();
  server.script('POST', '/api/slices', steps.report(errorReport('front.not_signed_in')));
  let settled = false;
  api.post('/api/slices', { json: {} }).then(() => { settled = true; });
  await server.arrived(1);
  for (let i = 0; i < 20; i += 1) await Promise.resolve();
  assert.deepEqual(told, [['refused', 'front.not_signed_in']]);
  assert.equal(settled, false, 'the request waits for the trip, which leaves the page');
  assert.equal(api.board.state().kind, 'none');
});

test('once the trip has failed, front.not_signed_in reaches the caller to be shown', async () => {
  const { server, api, told } = withTrip({ leaves: false });
  const report = errorReport('front.not_signed_in');
  server.script('GET', '/api/me', steps.report(report));
  assert.deepEqual(await api.get('/api/me'), { ok: false, status: 401, report });
  assert.deepEqual(told, [['refused', 'front.not_signed_in']]);
});

test('an answer of the front server for a signed-in request ends the trip', async () => {
  const { server, api, told } = withTrip();
  server.script('GET', '/api/configuration', steps.report(errorReport('front.group_not_allowed')));
  await api.get('/api/me');
  await api.get('/api/configuration');
  assert.deepEqual(told, [['answered'], ['answered']]);
});

test('every answer\'s version is told, whatever its status', async () => {
  const { server, api } = setUp();
  const seen = [];
  api.onVersion((version) => seen.push(version));
  server.script('GET', '/api/configuration', steps.report(errorReport('front.group_not_allowed')));
  await api.get('/api/me');
  await api.get('/api/configuration');
  assert.deepEqual(seen, [server.version, server.version]);
});

test('an answer of the front server that is not JSON is the wizard\'s own report, shown and not retried', async () => {
  const { server, api } = setUp();
  server.script('GET', '/api/me', steps.notJson(200));
  const result = await api.get('/api/me');
  assert.equal(result.ok, false);
  assert.equal(result.report.code, 'wizard.bad_answer');
  assert.deepEqual(errorReportProblems(result.report), []);
  assert.equal(server.requests.length, 1);
});

test('the bad answer\'s detail is the path, the status and the start of the body', async () => {
  const { server, api } = setUp();
  server.script('GET', '/api/me', { kind: 'answer', status: 200, body: `<html>${'x'.repeat(400)}`, headers: { 'Content-Type': 'text/html' } });
  server.script('GET', '/api/configuration', steps.answer(404, { not: 'a report' }));
  const html = await api.get('/api/me');
  assert.equal(html.report.detail, `/api/me answered 200: <html>${'x'.repeat(194)}`);
  const notReport = await api.get('/api/configuration');
  assert.equal(notReport.report.detail, '/api/configuration answered 404: {"not":"a report"}');
});

test('an error status whose body is not an error report is the same report of the wizard\'s', async () => {
  const { server, api } = setUp();
  server.script('GET', '/api/me', steps.answer(404, { not: 'a report' }));
  const result = await api.get('/api/me');
  assert.equal(result.report.code, 'wizard.bad_answer');
  assert.equal(result.status, 404);
});

test('the sliced file comes back as bytes', async () => {
  const { server, api } = setUp();
  server.script('GET', '/api/slices/3f9a1c2b/file', { kind: 'answer', status: 200, body: 'G1 X0', headers: { 'Content-Type': 'application/octet-stream' } });
  const result = await api.get('/api/slices/3f9a1c2b/file', { expect: 'bytes' });
  assert.equal(new TextDecoder().decode(result.body), 'G1 X0');
});

test('the browser\'s transport reads a body whole and tells of each part as it arrives', async () => {
  const parts = ['G1 X0\n', 'G1 X1\n', 'G1 X22\n'].map((p) => new TextEncoder().encode(p));
  const stream = new ReadableStream({ start(c) { for (const p of parts) c.enqueue(p); c.close(); } });
  const told = [];
  const whole = await readBody(new Response(stream), (n) => told.push(n));
  assert.equal(new TextDecoder().decode(whole), 'G1 X0\nG1 X1\nG1 X22\n');
  assert.deepEqual(told, [6, 6, 7]);
  assert.equal((await readBody(new Response(null))).byteLength, 0);
});

// A body whose length is declared is written into one buffer as it arrives (so a 50 MB sliced
// file is held once, not once in parts and again whole); a declared length that is wrong, as
// with a compressed body, still gives the whole body and nothing more.
test('a body of a declared length, right or wrong, is read whole', async () => {
  for (const declared of ['12', '4', '40', 'x', '0']) {
    const stream = new ReadableStream({ start(c) { c.enqueue(new TextEncoder().encode('G1 X0\n')); c.enqueue(new TextEncoder().encode('G1 X1\n')); c.close(); } });
    const whole = await readBody(new Response(stream, { headers: { 'Content-Length': declared } }));
    assert.equal(new TextDecoder().decode(whole), 'G1 X0\nG1 X1\n', `declared ${declared}`);
  }
});

// The browser's own transport, with fetch replaced by one whose answer's body arrives in parts:
// text and bytes must tell the caller of each part, or the page's attempt timer would abort a
// slow body that is still arriving.
async function withFetch(parts, run) {
  const original = globalThis.fetch;
  const calls = [];
  globalThis.fetch = async (path, init) => {
    calls.push({ path, init });
    const stream = new ReadableStream({ start(c) { for (const p of parts) c.enqueue(new TextEncoder().encode(p)); c.close(); } });
    return new Response(stream, { status: 200, headers: { 'X-PenguinSlicer-Version': 'v' } });
  };
  try {
    await run(calls);
  } finally {
    globalThis.fetch = original;
  }
}

test('the browser\'s transport tells of each part of the body through text and bytes', async () => {
  await withFetch(['{"a":', '1}'], async (calls) => {
    const told = [];
    const answer = await fetchTransport.send({ method: 'GET', path: '/api/me', headers: { 'X-PenguinSlicer-Page': PAGE } });
    assert.equal(answer.status, 200);
    assert.equal(answer.header('X-PenguinSlicer-Version'), 'v');
    assert.equal(await answer.text((n) => told.push(n)), '{"a":1}');
    assert.deepEqual(told, [5, 2]);
    assert.equal(calls[0].path, '/api/me');
    assert.equal(calls[0].init.credentials, 'same-origin');
    assert.equal(calls[0].init.cache, 'no-store');
  });
  await withFetch(['G1 X0\n', 'G1 X22\n'], async () => {
    const told = [];
    const answer = await fetchTransport.send({ method: 'GET', path: '/api/slices/3f9a1c2b/file', headers: {} });
    const bytes = await answer.bytes((n) => told.push(n));
    assert.equal(new TextDecoder().decode(bytes), 'G1 X0\nG1 X22\n');
    assert.deepEqual(told, [6, 7]);
  });
});

test('the browser\'s transport sends a body of bytes as a Blob of the same bytes, and any other body as it is', async () => {
  await withFetch(['{}'], async (calls) => {
    const bytes = new Uint8Array([0, 1, 2, 250, 255]);
    await fetchTransport.send({ method: 'POST', path: '/api/parts', headers: {}, body: bytes.buffer });
    await fetchTransport.send({ method: 'POST', path: '/api/parts', headers: {}, body: bytes.subarray(1, 4) });
    await fetchTransport.send({ method: 'POST', path: '/api/plates', headers: {}, body: '{"a":1}' });
    await fetchTransport.send({ method: 'GET', path: '/api/me', headers: {} });
    const [whole, view, text, none] = calls.map((c) => c.init.body);
    assert.ok(whole instanceof Blob && view instanceof Blob);
    assert.deepEqual([...new Uint8Array(await whole.arrayBuffer())], [0, 1, 2, 250, 255]);
    assert.deepEqual([...new Uint8Array(await view.arrayBuffer())], [1, 2, 250]);
    assert.equal(text, '{"a":1}');
    assert.equal(none, undefined);
  });
});

test('the page\'s requests through the browser\'s transport read a slow body in one attempt', async () => {
  // fetch's body arrives a part every 14 s on the fake clock; each part must give the attempt
  // its 15 s afresh, through the transport the page itself runs.
  const clock = new FakeClock();
  const original = globalThis.fetch;
  let fetches = 0;
  globalThis.fetch = async (path, { signal }) => {
    fetches += 1;
    const parts = ['G1 X0\n', 'G1 X1\n', 'G1 X2\n'];
    const stream = new ReadableStream({
      start(c) {                                   // as the real fetch does, an abort fails the body
        signal.addEventListener('abort', () => c.error(new DOMException('aborted', 'AbortError')), { once: true });
      },
      pull(c) {
        if (!parts.length) { c.close(); return undefined; }
        const part = parts.shift();
        return new Promise((resolve) => clock.after(14_000, () => {
          if (!signal.aborted) c.enqueue(new TextEncoder().encode(part));
          resolve();
        }));
      },
    });
    return new Response(stream, { status: 200, headers: { 'X-PenguinSlicer-Version': 'v' } });
  };
  try {
    const api = createApi({ transport: fetchTransport, clock, version: PAGE, random: () => 0.5 });
    const result = api.get('/api/slices/3f9a1c2b/file', { expect: 'bytes' });
    for (let i = 0; i < 4; i += 1) await clock.advance(14_000);
    assert.equal(fetches, 1);                      // before awaiting: a second attempt would never end here
    const answer = await result;
    assert.equal(answer.ok, true);
    assert.equal(new TextDecoder().decode(answer.body), 'G1 X0\nG1 X1\nG1 X2\n');
  } finally {
    globalThis.fetch = original;
  }
});

test('a request counts as pending from its sending until its answer', async () => {
  const { server, api } = setUp();
  server.script('GET', '/api/me', steps.hold());
  const answer = api.get('/api/me');
  const record = await server.arrived(1);
  assert.equal(api.pending(), 1);
  record.held.release();
  await answer;
  assert.equal(api.pending(), 0);
});

test('a report about the page is sent once: a failure drops it and nothing retries it', async () => {
  const { clock, server, api } = setUp();
  server.script('POST', '/api/reports/failure', steps.drop());
  assert.deepEqual(await api.post('/api/reports/failure', { json: {}, once: true }), { ok: false, dropped: true });
  server.script('POST', '/api/reports/failure', steps.report(errorReport('front.unexpected')));
  assert.deepEqual(await api.post('/api/reports/failure', { json: {}, once: true }), { ok: false, dropped: true });
  await clock.advance(600_000);
  assert.equal(server.made('POST', '/api/reports/failure').length, 2);
  assert.equal(api.board.state().kind, 'none');
});

// Phase 5: the pairing's recovery after a lost answer and the send's (wizard/README-details.md,
// "Pairing a printer", "After Send") need to know that the request was sent more than once; a
// refusal's Retry-After is the wait the pairing form and Send are off for.
test('onAttempt is told each attempt, so a caller knows a request was sent again after a lost answer', async () => {
  const { clock, server, api } = setUp();
  server.script('POST', '/api/printer/pairing', steps.drop());
  let attempts = 0;
  const answer = api.post('/api/printer/pairing', { json: { code: 'B6MQ-DN77' }, onAttempt: () => { attempts += 1; } });
  await clock.advance(0);
  assert.equal(attempts, 1);
  await clock.advance(5000);
  assert.equal((await answer).ok, true);
  assert.equal(attempts, 2);
});

test('a refusal with a Retry-After carries its seconds; one without carries none', async () => {
  const { server, api } = setUp();
  const limited = example('wizard-front/printer-pairing-rate-limited.json');
  server.script('POST', '/api/printer/pairing', steps.report(limited, { status: 429, retryAfter: 41 }));
  assert.deepEqual(await api.post('/api/printer/pairing', { json: { code: 'x' } }), { ok: false, status: 429, report: limited, retryAfterS: 41 });
  const unknown = example('wizard-front/printer-pairing-code-unknown.json');
  server.script('POST', '/api/printer/pairing', steps.report(unknown, { status: 404 }));
  assert.deepEqual(await api.post('/api/printer/pairing', { json: { code: 'x' } }), { ok: false, status: 404, report: unknown });
});
