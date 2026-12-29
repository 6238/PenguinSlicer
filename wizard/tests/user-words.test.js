// Every sentence the wizard itself writes, held to the error report's rule "What a user never
// reads" (contracts/error-report.md; phase 2 review, item 21): nothing of how the service works
// inside, no role words, and every one of the wizard's own failures of the service in exactly the
// service's words. The test walks every export of every sentence file: a string as it is, an
// object or list through its values, a function called with sample arguments (and, for a file's
// error reports, with each of its codes), so a sentence added to any of these files is walked
// without a change here. The slice service's, the front server's and printer delivery's sentences
// are theirs, shown unchanged, and tested in their own suites.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import * as geometryErrors from '../src/geometry/errors.js';
import * as layoutSentences from '../src/layout-sentences.js';
import * as outagePrusaSentences from '../src/outage-prusa-sentences.js';
import * as outageSentences from '../src/outage-sentences.js';
import * as previewErrors from '../src/preview/preview-errors.js';
import * as pauseWarningSentences from '../src/pause-warning-sentences.js';
import * as printerSentences from '../src/printer-sentences.js';
import * as resultSentences from '../src/result-sentences.js';
import * as sentences from '../src/sentences.js';
import * as serviceWords from '../src/service-words.js';
import * as slicingSentences from '../src/slicing-sentences.js';

export const SENTENCE_FILES = {
  'sentences.js': sentences,
  'slicing-sentences.js': slicingSentences,
  'result-sentences.js': resultSentences,
  'printer-sentences.js': printerSentences,
  'pause-warning-sentences.js': pauseWarningSentences,
  'outage-prusa-sentences.js': outagePrusaSentences,
  'outage-sentences.js': outageSentences,
  'layout-sentences.js': layoutSentences,
  'service-words.js': serviceWords,
  'geometry/errors.js': geometryErrors,
  'preview/preview-errors.js': previewErrors,
};

// The parts of the patterns that refuse the printer connector's computer placed by distance: one
// printer or several after an optional determiner and one optional word, never the printer's own
// thing or the printer connector; the words of pure distance; the words of placing allowed
// between the computer and them.
const PRINTERS = String.raw`(?:(?:the|a|an|your|its|each|every|both|all|those|these|that|this|one)\s+)?`
  + String.raw`(?:[\w-]+\s+)?printers?\b(?!['’]s|\s+connector)`;
const DISTANCE = String.raw`(?:beside|next\s+to|near(?:by)?|close\s+to)`;
const PLACING = String.raw`(?:(?:that|which|is|are|was|sits?|sitting|stands?|standing|placed|put|kept|located|`
  + String.raw`set\s+up|right|just|somewhere|physically)\s+){0,3}`;

// What a user never reads, as words: the contract's list (contracts/scripts/check_user_words.py
// holds its unambiguous words, all of them here) and the rest of its items put as words.
export const NEVER_READ = [
  // the contract check's own words
  /\brequests?\b/i, /\bdisk\b/i, /\bmemory\b/i, /\bcrash(?:ed|es)?\b/i, /\bfolders?\b/i, /\bworking files?\b/i,
  /\bscratch\b/i, /\bbucket\b/i, /\bHTTP\b/i, /\bheaders?\b/i, /\bContent-Length\b/i, /\bneeds fixing\b/i,
  /\bnot offered\b/i, /\bkilled\b/i, /\bexit (?:code|status)\b/i, /\bsignal\b/i, /\bserver started\b/i,
  /\bprofiles? (?:could not|cannot) be read\b/i,
  // the service needing anything, or something of it stopping or starting (but "The slicer is
  // restarting." of the slice service stopping, the contract's one exception)
  /\b(?:server|service|slicer)\s+needs\b/i,
  /\b(?:server|service|slicer|process|program)\s+(?:crashed|restarted|stopped|started|failed|was killed)\b/i,
  /\bthe (?:server|service) (?:is|was) restarting\b/i,
  // the names of components, routes, codes, the wire's words
  /\bslice service\b/i, /\bfront server\b/i, /\brelay\b/i, /\bworker\b/i, /\bAPI\b/, /\/api\//,
  /\bJSON\b/, /\bstatus \d{3}\b/i, /\b(?:slice|front|delivery|wizard)\.[a-z_]+\b/,
  /\bstore\b/i, /\bcache\b/i, /\bstack\b/i, /\bexception\b/i,
  // role words
  /\bstudents?\b/i, /\bmentors?\b/i, /\badministrators?\b/i, /\bteams?\b/i,
  // the printer connector's one name (the design of Thu 2026-12-03, "The words a user reads"):
  // never the old names, the bare "connector" or the computer placed by its distance from the
  // printer (contracts/error-report.md, "Rules": the computer is on the same network as the
  // printer). The contracts' list refuses "beside it" too; here an instance waits "beside it",
  // beside the plate, so a computer beside anything is caught by "computer beside" instead. These
  // are the contracts' patterns (contracts/scripts/check_user_words.py): "beside", "next to",
  // "near" or "close to" a printer or printers whoever stands there, and "by" or "at" one only
  // after the computer, since a person "at the printer" and "reported by the printer" are honest.
  /\bdaemons?\b/i, /(?<!printer )\bconnectors?\b/i, /the PenguinSlicer program/i, /PenguinSlicer's printer program/i,
  /\bcomputer beside\b/i,
  new RegExp(String.raw`\b${DISTANCE}\s+${PRINTERS}`, 'i'),
  new RegExp(String.raw`\b(?:computers?|laptops?|PCs?|machines?|connectors?)\s+${PLACING}`
    + String.raw`(?:${DISTANCE}|by|at)\s+${PRINTERS}`, 'i'),
];
const CODE = /^wizard\.[a-z_]+$/;

// The words of `text` that a user must never read.
export function forbidden(text) {
  return NEVER_READ.filter((pattern) => pattern.test(text)).map((pattern) => text.match(pattern)[0]);
}

const SAMPLES = [['Bracket'], [2], [1], [true], [false], [0.5]];

// Every string a value yields for a user to read, with where it came from; an error report's code
// and detail are not for a user and are left out, its message and remedy walked.
function walk(value, where, out, codes, seen = new Set()) {
  if (typeof value === 'string') { out.push([where, value]); return; }
  if (value === null || value === undefined || typeof value === 'number' || typeof value === 'boolean') return;
  if (typeof value === 'function') {
    const tries = [...SAMPLES.map(([sample]) => Array.from({ length: Math.max(1, value.length) }, () => sample))];
    for (const code of codes) tries.push([code, 'a detail never shown']);
    for (const args of tries) {
      let result;
      try { result = value(...args); } catch { continue; }
      walk(result, `${where}(${args.map((a) => JSON.stringify(a)).join(', ')})`, out, codes, seen);
    }
    return;
  }
  if (typeof value === 'object') {
    if (seen.has(value)) return;
    seen.add(value);
    for (const [key, inner] of Object.entries(value)) {
      if (key === 'detail' || key === 'code') continue;
      walk(inner, `${where}.${key}`, out, codes, seen);
    }
  }
}

// Every error report the sentence files make, keyed by code.
function reportsOf(value, out, codes, seen = new Set()) {
  if (value === null || typeof value !== 'object' && typeof value !== 'function') return;
  if (typeof value === 'function') {
    const tries = [...SAMPLES.map(([sample]) => Array.from({ length: Math.max(1, value.length) }, () => sample))];
    for (const code of codes) tries.push([code, 'a detail never shown']);
    for (const args of tries) {
      try { reportsOf(value(...args), out, codes, seen); } catch { /* a sample the function does not take */ }
    }
    return;
  }
  if (seen.has(value)) return;
  seen.add(value);
  if (typeof value.code === 'string' && CODE.test(value.code) && typeof value.message === 'string') out.push(value);
  for (const inner of Object.values(value)) reportsOf(inner, out, codes, seen);
}

const codesOf = (module) => Object.values(module).filter((v) => typeof v === 'string' && CODE.test(v));

function allSentences() {
  const out = [];
  for (const [file, module] of Object.entries(SENTENCE_FILES)) {
    for (const [name, value] of Object.entries(module)) {
      if (typeof value === 'string' && CODE.test(value)) continue;      // a code's name, not a sentence
      walk(value, `${file} ${name}`, out, codesOf(module));
    }
  }
  return out;
}

function allReports() {
  const out = [];
  for (const module of Object.values(SENTENCE_FILES)) for (const value of Object.values(module)) reportsOf(value, out, codesOf(module));
  return out;
}

// The kind of each of the wizard's own codes, from the contract's table "The wizard's own".
function wizardKinds() {
  const contract = readFileSync(new URL('../../contracts/error-report.md', import.meta.url), 'utf8');
  const table = contract.slice(contract.indexOf('### The wizard\'s own'), contract.indexOf('## Actions'));
  const kinds = new Map();
  for (const row of table.split('\n')) {
    const cells = row.split('|').map((c) => c.trim());
    if (cells.length < 3) continue;
    const kind = cells[2].startsWith('The service\'s') ? 'service' : cells[2].startsWith('Can act on') ? 'user' : null;
    if (kind) for (const [, code] of cells[1].matchAll(/`(wizard\.[a-z_]+)`/g)) kinds.set(code, kind);
  }
  return kinds;
}

test('the walk reaches the sentences of every file, and the ones a user reads most', () => {
  const texts = allSentences().map(([, text]) => text);
  assert.ok(texts.length > 300, `only ${texts.length} sentences walked`);
  for (const known of ['Remove all parts', 'Waiting for the slicer', 'Download the sliced file', 'Unpair this printer', 'Arrange', serviceWords.SERVICE_WORDS.message]) {
    assert.ok(texts.includes(known), known);
  }
});

test('no sentence the wizard writes holds anything a user never reads', () => {
  const faults = allSentences().flatMap(([where, text]) => forbidden(text).map((word) => `${where}: "${word}" in ${JSON.stringify(text)}`));
  assert.deepEqual(faults, []);
});

test('the service\'s words are the contract\'s, character for character', () => {
  const contract = readFileSync(new URL('../../contracts/error-report.md', import.meta.url), 'utf8');
  const words = contract.slice(contract.indexOf('## The service\'s words'), contract.indexOf('## What a user never reads'));
  assert.match(words, new RegExp(`\\| \`message\` \\| ${serviceWords.SERVICE_WORDS.message.replaceAll('.', '\\.')} \\|`));
  assert.match(words, new RegExp(`\\| \`remedy\` \\| ${serviceWords.SERVICE_WORDS.remedy.replaceAll('.', '\\.')} \\|`));
  assert.ok(Object.isFrozen(serviceWords.SERVICE_WORDS));
});

test('every one of the wizard\'s own codes is made by its sentence files, a failure of the service in exactly the service\'s words', () => {
  const kinds = wizardKinds();
  assert.equal(kinds.size, 13);
  const made = new Map();
  for (const report of allReports()) if (!made.has(report.code)) made.set(report.code, report);
  assert.deepEqual([...made.keys()].sort(), [...kinds.keys()].sort());
  for (const [code, report] of made) {
    assert.equal(typeof report.retryable, 'boolean', code);
    if (kinds.get(code) === 'service') {
      assert.equal(report.message, serviceWords.SERVICE_WORDS.message, code);
      assert.equal(report.remedy, serviceWords.SERVICE_WORDS.remedy, code);
    } else {
      assert.notEqual(report.message, serviceWords.SERVICE_WORDS.message, code);
      assert.deepEqual(forbidden(`${report.message} ${report.remedy}`), [], code);
    }
  }
});

test('a limit is stated by the rule for sizes, never in bytes: a part over the limit reads in megabytes', () => {
  const report = sentences.partOverSize('bracket.stl', 7_864_321, 7_864_320);
  assert.equal(report.message, 'bracket.stl is 7.6 MB. PenguinSlicer takes parts up to 7.5 MB, so it was not added.');
  assert.doesNotMatch(report.message, /bytes|triangles/);
});

test('the check finds what it is for: each kind of word of the inside, planted, is caught', () => {
  for (const planted of [
    'The slicer crashed.', 'Free some disk space.', 'It ran out of memory.', 'The working files could not be written.',
    'The server needs fixing.', 'Too many requests.', 'The slice service did not answer.', 'wizard.bad_answer happened.',
    'The answer was not JSON.', 'It answered status 502.', 'Ask your mentor.',
    'Tell the team.', 'The worker failed.', 'The process was killed.',
  ]) assert.notDeepEqual(forbidden(planted), [], planted);
  for (const allowed of [
    serviceWords.SERVICE_WORDS.message, serviceWords.SERVICE_WORDS.remedy, 'The slicer is restarting; your plate will start when it is back.',
    'The server is being slow. Your browser is retrying in 5 s.', 'Waiting for the slicer: 2 slices ahead of yours.',
  ]) assert.deepEqual(forbidden(allowed), [], allowed);
});

test('the check finds the printer connector\'s old names, planted, and lets its one name through', () => {
  for (const planted of [
    'Start the daemon.', 'The PenguinSlicer program has not finished pairing.', 'the computer beside the printer',
    'PenguinSlicer\'s printer program', 'Restart the connector.', 'Shop H2S does not answer the computer beside it.',
    'No computer beside a printer is showing that code right now.',
    'Wait beside the printer.', 'Stand beside a printer.', 'Two daemons run.', 'Both connectors are paired.',
    'Run the printer connector on a computer next to the printers.', 'Keep the laptop near a printer.',
    'Restart the computer that sits close to your 3D printer.', 'Restart the computer by the printer.',
    'Restart the computer at the printer.', 'Look for a computer nearby the printers.',
  ]) assert.notDeepEqual(forbidden(planted), [], planted);
  for (const allowed of [
    'Pairing is not finished. The printer connector has not connected yet.', 'beside the plate', 'your CAD program',
    'Check that the printer is on and connected to the same network as the computer running the printer connector.',
    'Slab #2 no longer fits on the plate and waits beside it.', '90 instances on the plate, 10 beside it.',
    'Ask someone at the printer to resume or cancel the paused print, then send this one.',
    'Look at the printer and clear its screen, then send the print again.', 'Look at the printer\'s screen.',
  ]) assert.deepEqual(forbidden(allowed), [], allowed);
});

// The page "How to pair a printer" as paragraphs, without its code: its fenced blocks and its
// inline code are commands and addresses a user types, not sentences. A paragraph is a run of
// non-blank lines outside the fenced blocks, joined with single spaces so that a name wrapped
// across a line break is read whole, with the number of its first line.
export function guideParagraphs(text) {
  const out = [];
  let fenced = false;
  let current = null;
  const close = () => {
    // a link's target is an address, not words a reader reads: its text is kept
    if (current) out.push([current.first, current.lines.join(' ').replace(/`[^`]*`/g, '').replace(/\]\([^)]*\)/g, ']')]);
    current = null;
  };
  text.split('\n').forEach((line, index) => {
    if (/^\s*```/.test(line)) { close(); fenced = !fenced; return; }
    if (fenced) return;
    if (line.trim() === '') { close(); return; }
    if (!current) current = { first: index + 1, lines: [] };
    current.lines.push(line.trim());
  });
  close();
  return out;
}

test('guideParagraphs leaves out the page\'s code, fenced and inline, and joins the lines of each paragraph', () => {
  const paragraphs = guideParagraphs('Type this:\n\n   ```\n   python -m daemon\n   ```\n\nThen `daemon run` in\nthe window.\n\n\nAsk the `a\nb` end.');
  assert.deepEqual(paragraphs.map(([, text]) => text), ['Type this:', 'Then  in the window.', 'Ask the  end.']);
  assert.deepEqual(paragraphs.map(([n]) => n), [1, 7, 11]);
  // a link keeps its words and leaves out its address
  assert.deepEqual(guideParagraphs('See [the guide page](printer-connector.md) first.').map(([, t]) => t),
    ['See [the guide page] first.']);
});

test('the page\'s check reads a name wrapped across a line break whole', () => {
  const faultsOf = (text) => guideParagraphs(text).flatMap(([, paragraph]) => forbidden(paragraph));
  assert.notDeepEqual(faultsOf('It shows a new code; ask the PenguinSlicer\nprogram again.'), []);
  assert.notDeepEqual(faultsOf('Ask the computer\nbeside it.'), []);
  assert.deepEqual(faultsOf('Start the printer\nconnector again.'), []);
});

test('the page How to pair a printer, now a pointer to the documentation, says none of the old words', () => {
  const page = readFileSync(new URL('../../docs/guides/how-to-pair-a-printer.md', import.meta.url), 'utf8');
  const paragraphs = guideParagraphs(page);
  assert.ok(paragraphs.length >= 4, `only ${paragraphs.length} paragraphs read`);
  const faults = paragraphs.flatMap(([n, text]) => forbidden(text).map((word) => `paragraph at line ${n}: "${word}" in ${JSON.stringify(text)}`));
  assert.deepEqual(faults, []);
});

// ---- phase 4: only the Onshape integration's sentences name Onshape (the design's "What a user
// reads when a pick fails"; the plan's rule for every unit), but for the term "Onshape group", which
// every sentence a user reads uses for a group (contracts/error-report.md, "Rules")

test('no sentence of the wizard\'s own files names Onshape: those that must are the Onshape integration\'s', async () => {
  const naming = allSentences().filter(([, text]) => /onshape(?! groups?\b)/i.test(text)).map(([where]) => where);
  assert.deepEqual(naming, []);
  const onshape = await import('../../onshape/src/onshape-sentences.js');
  const out = [];
  for (const [name, value] of Object.entries(onshape)) walk(value, `onshape-sentences.js ${name}`, out, []);
  assert.ok(out.length >= 8);
  for (const [where, text] of out) assert.deepEqual(forbidden(text), [], `${where}: ${text}`);
  assert.ok(out.some(([, text]) => text === 'Sign in with Onshape'), 'the failed trip\'s button is the integration\'s');
});
