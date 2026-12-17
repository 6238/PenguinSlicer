// What the Printers section needs of the module that makes every request (src/api.js): a PATCH
// carries the wizard's mark as every changing request does (the contract's "The wizard's mark and
// the origin"; a printer's form and a connector's rename are PATCH), and a request made once
// (`single`) gives its one answer, a refusal as it is, and never retries: the fetch of a printer's
// three values, which the page asks again only at Try again.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer, example, printersExample, steps } from './fakes/front_server.js';

const GROUP = example('wizard-front/me.json').groups[0].id;

function setUp() {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => GROUP, random: () => 0.5 });
  return { clock, server, api };
}

test('a PATCH carries the wizard\'s mark and reaches its route', async () => {
  const { server, api } = setUp();
  const answer = await api.request('PATCH', '/api/printer/printers/p0c6f2a8e4d19b735', { json: { save: 'k7p2x9m4q1w8n3b6v0zc', name: 'Garage H2S' } });
  assert.equal(answer.ok, true);
  assert.equal(server.requests[0].headers['x-penguinslicer-wizard'], '1');
});

test('a request made once gives its answer, a refusal as it is, and a failure as dropped, never retried', async () => {
  const { clock, server, api } = setUp();
  const path = '/api/printer/printers/p0c6f2a8e4d19b735/values';
  assert.deepEqual((await api.get(path, { single: true })).body, printersExample('printer-values.json'));
  server.script('GET', path, steps.answer(504, printersExample('printer-values-no-answer.json')));
  const refused = await api.get(path, { single: true });
  assert.deepEqual([refused.ok, refused.status, refused.report.code], [false, 504, 'delivery.values_no_answer']);
  server.script('GET', path, steps.drop());
  assert.deepEqual(await api.get(path, { single: true }), { ok: false, dropped: true });
  await clock.advance(600_000);
  assert.equal(server.made('GET', path).length, 3);
  assert.equal(api.board.state().kind, 'none');
});
