// The fake front server's answers of stage 2 of the plan before other Onshape groups (the
// contract's "Several printers and other Bambu Lab models"): the printers list, the six
// writes and the fetch of a printer's three values, each from the page's examples;
// the retired pairing routes when a test asks for them; and the same fake as a front server of
// before, which knows none of them (GET /api/printers 404).
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { FakeFrontServer, VERSION, choosingExample, example, printersExample } from './fakes/front_server.js';

const GROUP = { 'X-PenguinSlicer-Group': example('wizard-front/me.json').groups[0].id };
const MARKED = { ...GROUP, 'X-PenguinSlicer-Wizard': '1' };

async function ask(server, method, path, body = '{}', headers = method === 'GET' ? GROUP : MARKED) {
  const answer = await server.transport.send({
    method, path, headers, body: method === 'GET' ? undefined : body,
  });
  return { status: answer.status, version: answer.header('X-PenguinSlicer-Version'), cache: answer.header('Cache-Control'), body: await answer.json() };
}

const DEFAULTS = [
  ['GET', '/api/printers', 200, 'printers.json'],
  ['GET', '/api/printers?slice=5e2b8c19', 200, 'printers-for-plate.json'],
  ['POST', '/api/printer/connectors', 201, 'printer-connector-paired.json'],
  ['PATCH', '/api/printer/connectors/d3f8a61c09b27e450', 200, 'printer-connector-renamed.json'],
  ['DELETE', '/api/printer/connectors/d3f8a61c09b27e450?pairing=2026-11-28T18%3A12%3A30Z', 200, 'printer-removed.json'],
  ['POST', '/api/printer/printers', 202, 'printer-add-accepted.json'],
  ['PATCH', '/api/printer/printers/p0c6f2a8e4d19b735', 200, 'printer-updated.json'],
  ['DELETE', '/api/printer/printers/p0c6f2a8e4d19b735', 200, 'printer-removed.json'],
  ['GET', '/api/printer/printers/p0c6f2a8e4d19b735/values', 200, 'printer-values.json'],
  ['POST', '/api/printer/printers/p0c6f2a8e4d19b735/pictures', 202, 'printer-picture-asked.json'],
  ['GET', '/api/printer/printers/p0c6f2a8e4d19b735/pictures/i7c1e9a04b6d2f835', 200, 'printer-picture.json'],
];

for (const [method, path, status, file] of DEFAULTS) {
  test(`${method} ${path} answers ${file} by default`, async () => {
    const answer = await ask(new FakeFrontServer(), method, path);
    assert.deepEqual([answer.status, answer.version, answer.cache], [status, VERSION, 'no-store']);
    assert.deepEqual(answer.body, printersExample(file));
    assert.deepEqual(printersExample(file), example(`wizard-front/${file}`));
  });
}

test('choosing a printer: the list over every configuration, the configurations, and a printer connector moved where the body says', async () => {
  const server = new FakeFrontServer();
  const all = await ask(server, 'GET', '/api/printers?configurations=all&slice=5e2b8c19');
  assert.deepEqual(all.body, choosingExample('wizard-front/printers-every-configuration.json'));
  assert.deepEqual((await ask(server, 'GET', '/api/configurations')).body, choosingExample('wizard-front/configurations.json'));
  const body = JSON.stringify(choosingExample('wizard-front/printer-connector-move-request.json'));
  const moved = await ask(server, 'PATCH', '/api/printer/connectors/d3f8a61c09b27e450', body);
  assert.deepEqual([moved.status, moved.body], [200, choosingExample('wizard-front/printer-connector-moved.json')]);
});

test('a front server of before answers GET /api/printers and every new route 404 front.no_such_request', async () => {
  for (const server of [new FakeFrontServer({ before: true }), new FakeFrontServer({ printersBefore: true })]) {
    for (const [method, path] of DEFAULTS) {
      const answer = await ask(server, method, path);
      assert.equal(answer.status, 404, `${method} ${path}`);
      assert.equal(answer.body.code, 'front.no_such_request');
    }
  }
});

test('a request without the Onshape group is refused front.group_not_allowed, as every printer request', async () => {
  const answer = await ask(new FakeFrontServer(), 'GET', '/api/printers', undefined, {});
  assert.deepEqual([answer.status, answer.body.code], [403, 'front.group_not_allowed']);
});

test('a front server of stage 1 keeps the stage 1 routes but has no printers list', async () => {
  const server = new FakeFrontServer({ printersBefore: true });
  assert.equal((await ask(server, 'GET', '/api/printers')).status, 404);
  assert.equal((await ask(server, 'GET', '/api/configuration?shape=new')).body.configuration.format, 2);
  assert.equal(server.version, VERSION);
});

test('a front server of now has retired the pairing routes: 404 front.no_such_request', async () => {
  for (const retired of [new FakeFrontServer(), new FakeFrontServer({ pairingRetired: true })]) {
    for (const method of ['POST', 'DELETE']) {
      const answer = await ask(retired, method, '/api/printer/pairing', '{"code": "B6MQDN77"}');
      assert.equal(answer.status, 404);
      assert.deepEqual(answer.body, printersExample('printer-pairing-retired.json'));
    }
  }
});

test('a front server of stage 1, of before, or one a test keeps them on, answers the pairing routes as built', async () => {
  for (const server of [new FakeFrontServer({ printersBefore: true }), new FakeFrontServer({ before: true }), new FakeFrontServer({ pairingRetired: false })]) {
    assert.equal((await ask(server, 'POST', '/api/printer/pairing', '{"code": "B6MQDN77"}')).status < 400, true);
  }
});

test('GET /api/printer is answered as built beside the printers list', async () => {
  const answer = await ask(new FakeFrontServer(), 'GET', '/api/printer');
  assert.equal(answer.status, 200);
  assert.ok('printer' in answer.body);
});

test('a test scripts a refusal of a new route with its example', async () => {
  const server = new FakeFrontServer();
  server.refusePrinters('POST', '/api/printer/printers', 'printer-serial-invalid.json');
  const answer = await ask(server, 'POST', '/api/printer/printers');
  assert.deepEqual([answer.status, answer.body], [422, printersExample('printer-serial-invalid.json')]);
  assert.equal((await ask(server, 'POST', '/api/printer/printers')).status, 202, 'once');
});
