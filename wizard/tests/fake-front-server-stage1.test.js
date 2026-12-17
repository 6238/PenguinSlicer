// The fake front server's answers of stage 1 of the plan before other Onshape groups: the merged
// configuration (`shape=new`), the table of settings in format 2 and the catalog's two
// pass-throughs, each the example of contracts/examples/to-be-built/, whole; and the same fake as
// a front server of before, which knows none of them.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { BEFORE_VERSION, FakeFrontServer, VERSION, example } from './fakes/front_server.js';

const MARKED = { 'X-PenguinSlicer-Wizard': '1' };

async function ask(server, method, path, headers = method === 'GET' ? {} : MARKED) {
  const answer = await server.transport.send({ method, path, headers, body: method === 'GET' ? undefined : '{}' });
  return { status: answer.status, version: answer.header('X-PenguinSlicer-Version'), cache: answer.header('Cache-Control'), body: await answer.json() };
}

const TODAYS_CONFIGURATION = () => ({ configuration: example('configuration-default.json'), source: 'default', name: 'PenguinSlicer default', revision: null });

test('the merged configuration is answered to shape=new, today\'s answer to every other read', async () => {
  const server = new FakeFrontServer();
  assert.deepEqual(await ask(server, 'GET', '/api/configuration?shape=new'),
    { status: 200, version: VERSION, cache: 'no-store', body: example('to-be-built/wizard-front/configuration-new.json') });
  assert.deepEqual((await ask(server, 'GET', '/api/configuration')).body, TODAYS_CONFIGURATION());
  assert.deepEqual((await ask(server, 'GET', '/api/configuration?shape=old')).body, TODAYS_CONFIGURATION());
});

test('the unusable form is answered to shape=new when the test asks for it, and can be turned on later', async () => {
  const unusable = new FakeFrontServer({ configurationUnusable: true });
  assert.deepEqual((await ask(unusable, 'GET', '/api/configuration?shape=new')).body, example('to-be-built/wizard-front/configuration-unusable.json'));
  assert.deepEqual((await ask(unusable, 'GET', '/api/configuration')).body, TODAYS_CONFIGURATION());
  const server = new FakeFrontServer();
  assert.deepEqual((await ask(server, 'GET', '/api/configuration?shape=new')).body, example('to-be-built/wizard-front/configuration-new.json'));
  server.configurationUnusable = true;
  assert.deepEqual((await ask(server, 'GET', '/api/configuration?shape=new')).body, example('to-be-built/wizard-front/configuration-unusable.json'));
});

test('the table of settings in format 2 is answered to format=2, format 1 to every other read', async () => {
  const server = new FakeFrontServer();
  assert.deepEqual(await ask(server, 'GET', '/api/settings-table?format=2'),
    { status: 200, version: VERSION, cache: 'no-store', body: example('to-be-built/settings-table-2.json') });
  assert.deepEqual((await ask(server, 'GET', '/api/settings-table')).body, example('settings-table.json'));
  assert.deepEqual((await ask(server, 'GET', '/api/settings-table?format=1')).body, example('settings-table.json'));
});

test('the catalog\'s entries and offered filaments are the slice service\'s examples, passed through', async () => {
  const server = new FakeFrontServer();
  assert.deepEqual(await ask(server, 'POST', '/api/catalog/entries'),
    { status: 200, version: VERSION, cache: 'no-store', body: example('to-be-built/slice-http/catalog-entries.json') });
  assert.deepEqual(await ask(server, 'GET', '/api/catalog/offered'),
    { status: 200, version: VERSION, cache: 'no-store', body: example('to-be-built/slice-http/catalog-offered.json') });
  assert.equal((await ask(server, 'POST', '/api/catalog/entries', {})).body.code, 'front.not_from_wizard', 'a POST carries the mark');
});

test('a front server of before ignores shape=new and format=2, knows no catalog route, and answers with an older version', async () => {
  const server = new FakeFrontServer({ before: true });
  assert.ok(BEFORE_VERSION < VERSION, 'the version of before sorts before today\'s');
  assert.deepEqual(await ask(server, 'GET', '/api/configuration?shape=new'),
    { status: 200, version: BEFORE_VERSION, cache: 'no-store', body: TODAYS_CONFIGURATION() });
  assert.deepEqual((await ask(server, 'GET', '/api/settings-table?format=2')).body, example('settings-table.json'));
  for (const [method, path] of [['POST', '/api/catalog/entries'], ['GET', '/api/catalog/offered']]) {
    const answer = await ask(server, method, path);
    assert.equal(answer.status, 404, path);
    assert.equal(answer.body.code, 'front.no_such_request', path);
    assert.equal(answer.version, BEFORE_VERSION, path);
  }
  assert.deepEqual((await ask(server, 'GET', '/api/me')).body, example('wizard-front/me.json'), 'everything else as today');
  assert.equal((await ask(new FakeFrontServer({ before: true, version: 'given' }), 'GET', '/api/me')).version, 'given', 'a version given wins');
});

test('a deploy\'s overlap: the same fake answers as the newer server, then as one of before, then newer again', async () => {
  const server = new FakeFrontServer();
  assert.equal((await ask(server, 'GET', '/api/configuration?shape=new')).version, VERSION);
  server.serveAsBefore();
  const older = await ask(server, 'GET', '/api/configuration?shape=new');
  assert.deepEqual([older.version, older.body], [BEFORE_VERSION, TODAYS_CONFIGURATION()]);
  server.serveAsBefore(false);
  const newer = await ask(server, 'GET', '/api/configuration?shape=new');
  assert.deepEqual([newer.version, newer.body], [VERSION, example('to-be-built/wizard-front/configuration-new.json')]);
});

test('a script still comes before the new answers', async () => {
  const server = new FakeFrontServer();
  server.script('GET', '/api/configuration', { kind: 'answer', status: 503, body: '{"code": "front.slice_unreachable"}', headers: { 'Content-Type': 'application/json' } });
  assert.equal((await ask(server, 'GET', '/api/configuration?shape=new')).status, 503);
  assert.equal((await ask(server, 'GET', '/api/configuration?shape=new')).status, 200);
});
