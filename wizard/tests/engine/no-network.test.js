// The engine reaches no network: Node's own ways to it are gone before any tool is loaded, and no file
// the engine can load imports a module that has another or that starts a program.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

import { createGeometryPool } from '../../engine/geometry-pool.js';

const ENGINE = new URL('../../engine/', import.meta.url);
const TAKES_AWAY = new URL('seams/no-network.js', ENGINE).href;
// Every module of Node's that the engine may import: none of them opens a connection or a process.
const HARMLESS = new Set(['node:buffer', 'node:crypto', 'node:fs', 'node:url', 'node:util', 'node:worker_threads', 'node:zlib']);

// What a module imports, with no comment taken for code: [what it names, or null for an import() of a
// value].
function importsOf(text) {
  const code = text.replace(/\/\*[^]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
  const named = [...code.matchAll(/^\s*(?:import\s*|(?:import|export)\b[\s\w$*,{}]*?\bfrom\s*)(['"])([^'"]+)\1/gm)].map((m) => m[2]);
  const asked = [...code.matchAll(/\bimport\s*\(\s*(?:(['"`])([^'"`$]*)\1\s*\))?/g)].map((m) => m[2] ?? null);
  return { named, asked };
}

const engineFiles = readdirSync(fileURLToPath(ENGINE), { recursive: true }).filter((name) => name.endsWith('.js')).map((name) => new URL(name, ENGINE).href);

test('the reading of a module\'s imports finds each form of them', () => {
  const text = "import './a.js';\nimport { b } from \"./b.js\";\nimport {\n  c,\n} from './c.js';\nexport * from './d.js';\n// import './not.js';\nawait import('node:net');\nawait import(path);\n";
  assert.deepEqual(importsOf(text), { named: ['./a.js', './b.js', './c.js', './d.js'], asked: ['node:net', null] });
});

test('no file the engine loads imports a module that reaches the network or starts a program', () => {
  const read = new Set();
  const left = [...engineFiles];
  const wrong = [];
  while (left.length) {
    const file = left.pop();
    if (read.has(file)) continue;
    read.add(file);
    const text = readFileSync(fileURLToPath(file), 'utf8');
    const { named, asked } = importsOf(text);
    for (const name of [...named, ...asked.filter(Boolean)]) {
      if (/^\.{1,2}\//.test(name)) left.push(new URL(name, file).href);
      else if (!HARMLESS.has(name)) wrong.push(`${file} imports ${name}`);
    }
    if (/\bprocess\s*\.\s*(getBuiltinModule|binding|dlopen)\b/.test(text)) wrong.push(`${file} takes a module from process`);
  }
  assert.deepEqual(wrong, []);
  assert.ok(read.size > engineFiles.length, 'the page\'s own files were read too');
});

// The two that import by a value name files of the engine: the tools' and the thread's own work.
test('only the list of tools and the geometry thread import by a value', () => {
  const byValue = engineFiles.filter((file) => {
    const text = readFileSync(fileURLToPath(file), 'utf8');
    return importsOf(text).asked.includes(null);
  }).map((file) => file.slice(ENGINE.href.length));
  assert.deepEqual(byValue.sort(), ['geometry-thread.js', 'tools/index.js']);
});

test('the program and its threads take Node\'s own ways to the network away before anything else', async () => {
  for (const file of ['main.js', 'geometry-thread.js']) {
    const url = new URL(file, ENGINE);
    assert.equal(new URL(importsOf(readFileSync(fileURLToPath(url), 'utf8')).named[0], url).href, TAKES_AWAY);
  }
  await import(TAKES_AWAY);
  for (const name of ['fetch', 'WebSocket', 'EventSource']) assert.throws(() => globalThis[name]('http://127.0.0.1:9/'), TypeError);
  const pool = createGeometryPool({ threads: 1 });
  const lease = pool.lease();
  assert.deepEqual(await lease.run(new URL('./heavy.js', import.meta.url), 'reaches'), []);
  await pool.close();
});
