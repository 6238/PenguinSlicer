// The fake front server's answers of stage 1 of the plan before other Onshape groups: the merged
// configuration (`shape=new`) of an Onshape group with no differences, the table of settings in
// format 2 and the catalog's two pass-throughs, made from the contract's examples as the fake's
// head says; and the same fake as a front server of before, which knows none of them.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import {
  DEFAULT_TARGET, configurationNewProblem, entriesProblem, settingsTableProblem,
} from '../src/configuration.js';
import {
  BEFORE_VERSION, FakeFrontServer, VERSION, builtInDefaultAnswer, catalogEntriesFor, choosingExample, example, settingsTable2,
} from './fakes/front_server.js';

const MARKED = { 'X-PenguinSlicer-Wizard': '1' };
const ME = example('wizard-front/me.json');

async function ask(server, method, path, headers = method === 'GET' ? {} : MARKED, body = '{}') {
  const answer = await server.transport.send({ method, path, headers, body: method === 'GET' ? undefined : body });
  return { status: answer.status, version: answer.header('X-PenguinSlicer-Version'), cache: answer.header('Cache-Control'), body: await answer.json() };
}

const TODAYS_CONFIGURATION = () => ({ configuration: example('configuration-default.json'), source: 'default', name: 'PenguinSlicer default', revision: null });

test('shape=new answers the built-in default with no differences, named as the Onshape group the request names; today\'s answer to every other read', async () => {
  const server = new FakeFrontServer();
  const answer = await ask(server, 'GET', '/api/configuration?shape=new', { 'X-PenguinSlicer-Group': ME.groups[1].id });
  assert.deepEqual([answer.status, answer.version, answer.cache], [200, VERSION, 'no-store']);
  assert.deepEqual(answer.body, builtInDefaultAnswer(ME.groups[1].name));
  assert.equal(configurationNewProblem(answer.body), null);
  assert.deepEqual(answer.body.configuration.filaments.map((f) => f.name), ['G-Flex PETG', 'PETG', 'PLA'], 'sorted by name');
  assert.deepEqual([answer.body.revision, answer.body.differences, answer.body.unusable], [null, null, null]);
  assert.equal(answer.body.default_version, example('configuration-default-2.json').default_version);
  assert.equal((await ask(server, 'GET', '/api/configuration?shape=new')).body.name, ME.groups[0].name, 'no group named: the first');
  assert.deepEqual((await ask(server, 'GET', '/api/configuration')).body, TODAYS_CONFIGURATION());
  assert.deepEqual((await ask(server, 'GET', '/api/configuration?shape=old')).body, TODAYS_CONFIGURATION());
});

test('the unusable form is answered to shape=new when the test asks for it, and can be turned on later', async () => {
  const unusable = new FakeFrontServer({ configurationUnusable: true });
  assert.deepEqual((await ask(unusable, 'GET', '/api/configuration?shape=new')).body, example('wizard-front/configuration-unusable.json'));
  assert.deepEqual((await ask(unusable, 'GET', '/api/configuration')).body, TODAYS_CONFIGURATION());
  const server = new FakeFrontServer();
  assert.deepEqual((await ask(server, 'GET', '/api/configuration?shape=new')).body, builtInDefaultAnswer());
  server.configurationUnusable = true;
  assert.deepEqual((await ask(server, 'GET', '/api/configuration?shape=new')).body, example('wizard-front/configuration-unusable.json'));
});

test('the table of settings in format 2 holds today\'s settings (those of the format 2 example as it gives them) and the example\'s filament settings and catalog; format 1 to every other read', async () => {
  const server = new FakeFrontServer();
  const answer = await ask(server, 'GET', '/api/settings-table?format=2');
  assert.deepEqual([answer.status, answer.version, answer.body], [200, VERSION, settingsTable2()]);
  assert.equal(answer.body.format, 2);
  const two = new Map(example('settings-table-2.json').settings.map((s) => [s.name, s]));
  assert.deepEqual(answer.body.settings, example('settings-table.json').settings.map((s) => two.get(s.name) ?? s));
  assert.equal(answer.body.settings.find((s) => s.name === 'layer_height').follows_nozzle, true);
  assert.deepEqual(answer.body.catalog, example('settings-table-2.json').catalog);
  assert.equal(settingsTableProblem(answer.body), null);
  assert.deepEqual((await ask(server, 'GET', '/api/settings-table')).body, example('settings-table.json'));
  assert.deepEqual((await ask(server, 'GET', '/api/settings-table?format=1')).body, example('settings-table.json'));
});

test('the catalog entries are worked out from the request: each known alias\'s filament profile with its fits, the rows asked, their process values, the rest lost', async () => {
  const server = new FakeFrontServer();
  const request = { printers: [DEFAULT_TARGET, { printer: 'Bambu Lab X9 0.4 nozzle', nozzle_flow: 'standard' }], filaments: ['Generic PETG', 'Generic PLA', 'Northwind PETG Matte'] };
  const answer = await ask(server, 'POST', '/api/catalog/entries', MARKED, JSON.stringify(request));
  assert.deepEqual([answer.status, answer.version], [200, VERSION]);
  assert.deepEqual(answer.body, catalogEntriesFor(request));
  assert.equal(entriesProblem(answer.body), null);
  assert.deepEqual(answer.body.filaments.map((f) => [f.alias, f.profiles[0].name]), [['Generic PETG', 'Generic PETG @BBL H2S'], ['Generic PLA', 'Generic PLA @BBL H2S']]);
  assert.ok(answer.body.filaments[0].profiles[0].fits.some((fit) => fit.printer === DEFAULT_TARGET.printer && fit.nozzle_flow === 'high_flow'));
  // as the real answer, fits on a printer type not asked, its High Flow fit marked
  assert.deepEqual(answer.body.filaments[0].profiles[1].fits[1], { printer: 'Bambu Lab P1S 0.4 nozzle', nozzle_flow: 'high_flow', no_high_flow_form: true });
  assert.deepEqual(answer.body.layers, { [DEFAULT_TARGET.printer]: example('slice-http/catalog-entries.json').layers[DEFAULT_TARGET.printer] });
  assert.deepEqual(answer.body.process_values['0.24mm Balanced Quality @BBL H2S 0.6 nozzle'],
    example('settings-table.json').process_values['0.24mm Balanced Quality @BBL H2S 0.6 nozzle'], 'today\'s whole values');
  assert.deepEqual(answer.body.lost, { printers: ['Bambu Lab X9 0.4 nozzle'], filaments: ['Northwind PETG Matte'] });
  assert.equal((await ask(server, 'POST', '/api/catalog/entries', {})).body.code, 'front.not_from_wizard', 'a POST carries the mark');
});

test('the offered catalog filaments are the slice service\'s example, passed through', async () => {
  const server = new FakeFrontServer();
  assert.deepEqual(await ask(server, 'GET', '/api/catalog/offered'),
    { status: 200, version: VERSION, cache: 'no-store', body: example('slice-http/catalog-offered.json') });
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
  assert.deepEqual((await ask(server, 'GET', '/api/me')).body, choosingExample('wizard-front/me.json'), 'everything else as today');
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
  assert.deepEqual([newer.version, newer.body], [VERSION, builtInDefaultAnswer()]);
});

test('a script still comes before the new answers', async () => {
  const server = new FakeFrontServer();
  server.script('GET', '/api/configuration', { kind: 'answer', status: 503, body: '{"code": "front.slice_unreachable"}', headers: { 'Content-Type': 'application/json' } });
  assert.equal((await ask(server, 'GET', '/api/configuration?shape=new')).status, 503);
  assert.equal((await ask(server, 'GET', '/api/configuration?shape=new')).status, 200);
});
