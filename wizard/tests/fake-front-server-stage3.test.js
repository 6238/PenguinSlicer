// The fake front server's answers of stage 3 before other Onshape groups (unit 3A; its head's
// "stage 3" says them): the history, its entry and file routes, the file's preview, the filament
// values and the check from the contract's examples, their refusals on demand; and the configuration
// kept: saves written on the revision read, a stale one 409, a repeat answered as the first, another
// user's save first, the history with each save's differences, Put back and Put back from a file.
// The steps are tests/fakes/stage3-scenario.json, which the browser suite's fake plays too
// (tests/python/test_fake_front_server_stage3.py), so the two fakes keep one behaviour.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { configurationNewProblem } from '../src/configuration.js';
import { FakeFrontServer, example } from './fakes/front_server.js';

const SCENARIO = JSON.parse(readFileSync(join(dirname(fileURLToPath(import.meta.url)), 'fakes', 'stage3-scenario.json'), 'utf8'));
const ME = example('wizard-front/me.json');
const HEADERS = { 'X-PenguinSlicer-Wizard': '1', 'X-PenguinSlicer-Group': ME.groups[0].id };

async function ask(server, [method, path, body]) {
  const answer = await server.transport.send({ method, path, headers: HEADERS, body: body === undefined ? undefined : JSON.stringify(body) });
  return { status: answer.status, disposition: answer.header('Content-Disposition'), body: await answer.json() };
}

// What an answer holds of what a step names (stage3-scenario.json's `about` says each name).
function held(answer, expect) {
  const b = answer.body;
  const got = { status: answer.status };
  for (const key of Object.keys(expect)) {
    if (key === 'status') continue;
    if (key === 'code') got.code = b.code;
    else if (key === 'filaments') got.filaments = Array.isArray(b.filaments) ? b.filaments : b.configuration.filaments.map((f) => f.name);
    else if (key === 'entries') got.entries = b.entries.map((e) => e.entry);
    else if (key === 'first_line') got.first_line = b.entries[0].lines[0].what;
    else if (key === 'first_line_whole') got.first_line_whole = b.entries[0].lines[0];
    else if (key === 'filename') got.filename = /filename="([^"]+)"/.exec(answer.disposition ?? '')?.[1] ?? null;
    else if (key === 'saved_by') got.saved_by = b.differences.saved.by.name;
    else if (key === 'removed') got.removed = b.differences.filaments.removed;
    else got[key] = b[key] ?? null;
  }
  return got;
}

async function play(server, steps) {
  for (const [n, step] of steps.entries()) {
    if ('keep' in step) server.keepConfiguration(step.keep);
    else if ('saveFirst' in step) server.saveFirst(step.saveFirst);
    else if ('refuse' in step) server.refuseConfiguration(...step.refuse);
    else if ('set' in step) server[step.set[0]] = step.set[1];
    else assert.deepEqual(held(await ask(server, step.request), step.expect), step.expect, `step ${n}: ${step.request.slice(0, 2).join(' ')}`);
  }
}

test('the routes of stage 3 answer the contract\'s examples by default, and refuse on demand', async () => {
  await play(new FakeFrontServer(), SCENARIO.examples);
});

test('the configuration kept: saves, a stale save, a repeat, another user\'s save first, the history, Put back and a file', async () => {
  const server = new FakeFrontServer();
  await play(server, SCENARIO.kept);
  assert.equal(configurationNewProblem((await ask(server, ['GET', '/api/configuration?shape=new'])).body), null);
});

test('the configuration kept from the start answers as the contract\'s example of a group with differences, and a front server of before knows none of the routes', async () => {
  const server = new FakeFrontServer({ keepsConfiguration: true });
  server.keepConfiguration(example('configuration-differences.json'));
  const answer = (await ask(server, ['GET', '/api/configuration?shape=new'])).body;
  assert.deepEqual(answer.configuration, example('wizard-front/configuration-new.json').configuration);
  const before = new FakeFrontServer({ before: true, keepsConfiguration: true });
  for (const request of [['GET', '/api/configuration/history'], ['POST', '/api/configuration/file-preview', {}], ['GET', '/api/filament-values']]) {
    assert.equal((await ask(before, request)).status, 404, request[1]);
  }
});
