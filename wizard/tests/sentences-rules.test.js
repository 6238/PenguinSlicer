// The wording rules on every sentence the page gains in the build before other Onshape groups
// (the plan's "The wording rules on every new sentence"; contracts/error-report.md, "Rules"): no
// sentence calls the user's work a plate (the plate-clear line, which names the printer's own
// plate, is allowed by name, and "build plate", the thing in the printer, everywhere); none places the printer connector's computer by its distance from
// the printer; no contraction; no "student", "mentor" or "team"; no name in quotation marks;
// "Onshape group", never "group" alone. Read: every export of the four files of src/sentences/,
// and every key the units list in tests/sentence-keys/.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const SRC = join(HERE, '..', 'src');
// every file of src/sentences/ (stage 2's four, and from stage 3 the shared words and one file for
// each unit), each of which the text table re-exports but those of CLAUDE_FILES
const ALL_FILES = readdirSync(join(SRC, 'sentences')).filter((f) => f.endsWith('-sentences.js')).sort();
// What only Claude is told (wizard/engine/): no screen shows it, so it is no part of the text table.
const CLAUDE_FILES = ALL_FILES.filter((file) => ['design-sentences.js', 'print-tool-sentences.js', 'tool-sentences.js'].includes(file));
const UNIT_FILES = ALL_FILES.filter((file) => !CLAUDE_FILES.includes(file));
const NAME = 'Shop H2S';

export const RULES = [
  ['calls the work a plate', /(?<!\bbuild )\bplates?\b/i],
  ['places the computer by distance', /\b(?:beside|next to|near|by|at)\s+(?:the|its|your|a|their)\s+printers?\b/i],
  ['holds a contraction', /\b(?:\w+n['’]t|(?:it|that|there|here|what|who|let)['’]s|(?:I|you|we|they)['’](?:m|re|ll|ve|d)|(?:he|she|it)['’](?:ll|d))\b/i],
  ['says student, mentor or team', /\b(?:students?|mentors?|teams?)\b/i],
  ['puts a name in quotation marks', /"[^"\n]+"|“[^”\n]+”|‘[^’\n]+’/],
  ['says group alone', /(?<!Onshape\s)\bgroups?\b/i],
];

// Every text of a value: a string, a function called with each argument list (or with a name for
// each of its parameters), and the texts inside arrays and objects.
function textsOf(value, argLists) {
  if (typeof value === 'string') return [value];
  if (typeof value === 'function') {
    const lists = argLists ?? [Array.from({ length: value.length }, () => NAME)];
    return lists.flatMap((args) => textsOf(value(...args)));
  }
  if (Array.isArray(value)) return value.flatMap((v) => textsOf(v));
  if (value && typeof value === 'object') return Object.values(value).flatMap((v) => textsOf(v));
  return [];
}

export function faultsOf(where, value, { argLists = null, plate = false } = {}) {
  const faults = [];
  for (const text of textsOf(value, argLists)) {
    for (const [rule, re] of RULES) {
      if (plate && rule === 'calls the work a plate') continue;
      if (re.test(text)) faults.push(`${where} ${rule}: ${text}`);
    }
  }
  return faults;
}

async function keyLists() {
  const folder = join(HERE, 'sentence-keys');
  const lists = [];
  for (const file of readdirSync(folder).filter((f) => f.endsWith('.js')).sort()) {
    const { KEYS } = await import(pathToFileURL(join(folder, file)).href);
    lists.push([file, KEYS]);
  }
  return lists;
}

test('every sentence file of the build is part of the text table, none exporting a name another exports', async () => {
  assert.deepEqual(UNIT_FILES, [
    'advanced-sentences.js', 'camera-sentences.js', 'claude-sentences.js', 'config-sentences.js', 'filaments-sentences.js', 'history-sentences.js', 'import-sentences.js', 'open-plate-sentences.js',
    'printers-sentences.js', 'profile-words-sentences.js', 'profiles-sentences.js', 'screen-help-sentences.js', 'send-sentences.js',
    'settings-sentences.js',
  ]);
  const table = await import(pathToFileURL(join(SRC, 'sentences.js')).href);
  for (const file of UNIT_FILES) {
    const module = await import(pathToFileURL(join(SRC, 'sentences', file)).href);
    for (const key of Object.keys(module)) assert.equal(table[key], module[key], `${file}: ${key}`);
  }
});

test('every sentence of src/sentences/ follows the wording rules', async () => {
  const faults = [];
  for (const file of ALL_FILES) {
    const module = await import(pathToFileURL(join(SRC, 'sentences', file)).href);
    for (const [key, value] of Object.entries(module)) faults.push(...faultsOf(`sentences/${file} ${key}`, value));
  }
  assert.deepEqual(faults, []);
});

test('every sentence the units list follows the wording rules', async () => {
  const faults = [];
  const lists = await keyLists();
  assert.deepEqual(lists.map(([file]) => file), ['2A.js', '2W1.js', '2W2.js', '2W3.js', '2W4.js', '2X.js', '3W1.js', '3W2.js', '3W3.js', '3W4.js', '3W5.js']);
  for (const [file, keys] of lists) {
    for (const { module, key, args, plate } of keys) {
      const source = await import(pathToFileURL(join(SRC, module)).href);
      assert.ok(key in source, `${file}: ${module} has no ${key}`);
      faults.push(...faultsOf(`${file} ${module} ${key}`, source[key], { argLists: args ?? null, plate: plate === true }));
    }
  }
  assert.deepEqual(faults, []);
});

test('each rule finds its planted fault', () => {
  const planted = {
    'calls the work a plate': 'Your plate is sliced.',
    'places the computer by distance': 'Run it on a computer beside the printer.',
    'holds a contraction': 'It can\'t be sent.',
    'says student, mentor or team': 'Ask your team.',
    'puts a name in quotation marks': 'The printer connector "Shop" is offline.',
    'says group alone': 'Everyone in the group can send.',
  };
  assert.deepEqual(Object.keys(planted), RULES.map(([rule]) => rule));
  for (const [rule, text] of Object.entries(planted)) {
    assert.deepEqual(faultsOf('planted', text).map((f) => f.split(':')[0]), [`planted ${rule}`], rule);
  }
  assert.deepEqual(faultsOf('allowed', 'Check that the plate of Shop H2S is clear', { plate: true }), []);
  assert.deepEqual(faultsOf('fine', 'Everyone in the Onshape group can send. Shop H2S is on the same network as the printer connector.'), []);
});
