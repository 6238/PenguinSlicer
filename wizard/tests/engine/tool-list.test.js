// Every tool has what Claude is told of it, within the limits (the rules for all tools of
// docs/specs/2027-01-01-claude-prints-design-details.md), and inputs that the engine can check.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

import { inputFault, unknownWords } from '../../engine/inputs.js';
import { createDecoder } from '../../engine/messages.js';
import { TOOL_FILES, TOOL_NAMES, inOrder } from '../../engine/tools/index.js';

const MOST_DESCRIPTION = 2000;
const TOOLS_AT = new URL('../../engine/tools/', import.meta.url);
const files = TOOL_FILES.filter((file) => existsSync(new URL(file, TOOLS_AT)));
const whole = files.length === TOOL_FILES.length ? {} : { skip: `of the tools' files there are ${files.length} of ${TOOL_FILES.length}` };

// What is wrong with a tool's definition.
function faultsOf(tool) {
  const wrong = [];
  const say = (ok, what) => { if (!ok) wrong.push(`${tool.name}: ${what}`); };
  say(typeof tool.title === 'string' && tool.title.length > 0, 'no title');
  say(typeof tool.description === 'string' && tool.description.length > 0 && tool.description.length < MOST_DESCRIPTION, 'a description outside its limits');
  for (const mark of ['readOnly', 'destructive', 'idempotent']) say(typeof tool[mark] === 'boolean', `${mark} not stated`);
  say(!(tool.readOnly && tool.destructive), 'it only looks and destroys');
  say([true, false, 'new'].includes(tool.needsPlate), 'needsPlate not stated');
  say(typeof tool.run === 'function', 'nothing to run');
  for (const [which, schema] of [['input', tool.inputSchema], ['output', tool.outputSchema]]) {
    say(schema?.type === 'object', `its ${which} is no object`);
    say(!['anyOf', 'allOf', 'oneOf'].some((word) => word in (schema ?? {})), `a choice at the root of its ${which}`);
  }
  say(tool.inputSchema?.additionalProperties === false, 'it takes inputs it does not name');
  say(unknownWords(tool.inputSchema ?? {}).length === 0, `words of its inputs that are not checked: ${unknownWords(tool.inputSchema ?? {}).join(', ')}`);
  for (const name of tool.inputSchema?.required ?? []) say(name in (tool.inputSchema.properties ?? {}), `it requires ${name}, which it does not describe`);
  return wrong;
}

const fine = { name: 'see_plate', title: 'See', description: 'Sees.', readOnly: true, destructive: false, idempotent: true, needsPlate: true, inputSchema: { type: 'object', properties: {}, additionalProperties: false }, outputSchema: { type: 'object' }, run() {} };

test('a definition that lacks something, or goes past a limit, is found', () => {
  assert.deepEqual(faultsOf(fine), []);
  const spoilt = [
    { title: '' }, { description: 'x'.repeat(2000) }, { idempotent: undefined }, { destructive: true }, { needsPlate: undefined }, { run: undefined }, { outputSchema: null },
    { inputSchema: { type: 'object', properties: {} } }, { inputSchema: { ...fine.inputSchema, anyOf: [{}] } },
    { inputSchema: { ...fine.inputSchema, properties: { a: { type: 'array', items: { if: {} } } } } }, { inputSchema: { ...fine.inputSchema, required: ['a'] } },
  ];
  for (const change of spoilt) assert.equal(faultsOf({ ...fine, ...change }).length, 1, JSON.stringify(change));
});

test('the tools of the modules come in the list\'s order, and one missing, twice there or unknown is an error', () => {
  const [a, b] = [{ name: 'a' }, { name: 'b' }];
  assert.deepEqual(inOrder([{ tools: [b] }, { tools: [a] }], ['a', 'b']), [a, b]);
  assert.throws(() => inOrder([{ tools: [a] }], ['a', 'b']), /holds the tools b/);
  assert.throws(() => inOrder([{ tools: [a, a] }], ['a']), /twice/);
  assert.throws(() => inOrder([{ tools: [a, b] }], ['a']), /not on the list/);
});

test('an input is held to every rule its schema states, and the fault names where it is', () => {
  const schema = {
    type: 'object', additionalProperties: false, required: ['plate'],
    properties: {
      plate: { type: 'string', minLength: 1, maxLength: 5, pattern: '^[a-z]+$' }, units: { enum: ['mm', 'in'] }, nozzle: { type: ['number', 'null'], exclusiveMinimum: 0, maximum: 2 },
      changes: { type: 'array', minItems: 1, maxItems: 2, uniqueItems: true, items: { type: 'object', additionalProperties: false, required: ['part'], properties: { part: { type: 'string' }, quantity: { type: 'integer', minimum: 1, multipleOf: 2 } } } },
      value: { anyOf: [{ type: 'boolean' }, { type: 'number' }] }, settings: { type: 'object', additionalProperties: { type: 'string' } },
    },
  };
  const at = (more) => inputFault(schema, { plate: 'a', ...more })?.where ?? null;
  assert.equal(at({ units: 'in', nozzle: null, changes: [{ part: 'x', quantity: 2 }], value: false, settings: { a: 'b' } }), null);
  const wrong = [
    [{ plate: '' }, 'plate'], [{ plate: 'abcdef' }, 'plate'], [{ plate: 'A' }, 'plate'], [{ plate: 3 }, 'plate'], [{ units: 'cm' }, 'units'], [{ nozzle: 0 }, 'nozzle'], [{ nozzle: 3 }, 'nozzle'], [{ nozzle: NaN }, 'nozzle'],
    [{ changes: [] }, 'changes'], [{ changes: [{ part: 'a' }, { part: 'b' }, { part: 'c' }] }, 'changes'], [{ changes: [{ part: 'a' }, { part: 'a' }] }, 'changes'],
    [{ changes: [{}] }, 'changes[0].part'], [{ changes: [{ part: 'a', quantity: 0 }] }, 'changes[0].quantity'], [{ changes: [{ part: 'a', quantity: 3 }] }, 'changes[0].quantity'], [{ changes: [{ part: 'a', x: 1 }] }, 'changes[0].x'],
    [{ value: 'yes' }, 'value'], [{ settings: { a: 1 } }, 'settings.a'], [{ toString: 1 }, 'toString'],
  ];
  for (const [more, where] of wrong) assert.equal(at(more), where, JSON.stringify(more));
  assert.equal(inputFault(schema, {}).where, 'plate');
  assert.ok(inputFault(schema, null));
  assert.ok(inputFault(schema, []));
});

test('every tool there is keeps the rules', async () => {
  const modules = await Promise.all(files.map((file) => import(new URL(file, TOOLS_AT).href)));
  assert.deepEqual(modules.flatMap((m) => m.tools).flatMap(faultsOf), []);
});

// What only the real program shows: that it starts with every tool and ends with its input.
test('the program says its tools in the list\'s order, and ends when its input does', whole, async () => {
  const engine = spawn(process.execPath, [fileURLToPath(new URL('../../engine/main.js', import.meta.url))], { env: {}, stdio: ['pipe', 'pipe', 'inherit'] });
  const over = new Promise((resolve) => { engine.on('exit', resolve); });
  const ready = await new Promise((resolve, reject) => {
    const decoder = createDecoder((head) => resolve(head));
    engine.stdout.on('data', (chunk) => decoder.push(chunk));
    engine.on('exit', (code) => reject(new Error(`the engine ended at once, with ${code}`)));
  });
  assert.equal(ready.kind, 'ready');
  assert.deepEqual(ready.tools.map((t) => t.name), TOOL_NAMES);
  assert.match(ready.code, /^[0-9a-f]{12}$/);
  engine.stdin.end();
  assert.equal(await over, 0);
});
