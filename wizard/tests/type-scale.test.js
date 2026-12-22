// The type scale (src/css/type.css) is the only place a size, a line height, a weight or a
// letter spacing is written. Every style sheet under src/css/, and the Connect page's open.css,
// takes each from a token of type.css by name, or inherits it; a text size always comes with its
// own line height. The owner's request of Tue 2026-12-22: a small number of consistent patterns
// across the panel. Each rule is a function that returns what breaks it, run on the real style
// sheets and on sheets that break it.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const CSS = join(HERE, '..', 'src', 'css');
const OPEN_CSS = join(HERE, '..', '..', 'onshape', 'src', 'open', 'open.css');
const INDEX = join(HERE, '..', 'src', 'index.html');

// Values that are not tokens, each with its reason: a glyph whose box is smaller than any line
// height of the scale. { file, selector (the rule's whole selector), property, value, why }.
export const EXCEPTIONS = [
  { file: 'panel.css', selector: '.face-dot', property: 'line-height', value: '14px',
    why: 'a number centred in a 16 px square with a 1 px border: its line is the box\'s 14 px inside' },
  { file: 'config.css', selector: '.pstat-pop .pp-badge', property: 'line-height', value: '14px',
    why: 'a mark (! or a tick) centred in a 14 px circle beside a printer\'s name' },
  { file: 'wizard.css', selector: '#wizard .pstat .pbadge', property: 'font-size', value: '8px',
    why: 'a mark (! or a tick) in a 10 px circle on the printer glyph\'s corner, which adds no width to the header at 320 px' },
  { file: 'wizard.css', selector: '#wizard .pstat .pbadge', property: 'line-height', value: '8px',
    why: 'the same mark\'s line, the circle\'s 8 px inside its 1 px border' },
];

// The kind of token each property takes, and the sizes the panel may use (h2 and h1 are the
// documentation site's).
const KIND = { 'font-size': '--text-', 'line-height': '--lh-', 'font-weight': '--weight-',
  'letter-spacing': '--caps-spacing', 'font-family': '--font-' };
const PANEL_SIZES = ['micro', 'small', 'body', 'lead', 'title'];

export function tokensOf(text) {
  const root = /:root\s*\{([\s\S]*?)\}/.exec(text.replace(/\/\*[\s\S]*?\*\//g, ''));
  return Object.fromEntries([...(root ? root[1] : '').matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)]
    .map(([, name, value]) => [name, value.trim()]));
}

// The text with its comments blanked, every character but a line break, so offsets keep lines.
function codeOnly(text) {
  return text.replace(/\/\*[\s\S]*?\*\//g, (c) => c.replace(/[^\n]/g, ' '));
}

// Each declaration of a type property: { property, value, line, selector, block }.
export function declarations(text) {
  const code = codeOnly(text);
  const found = [];
  const pattern = /(?<![-\w])(font-size|font-weight|font-family|font|line-height|letter-spacing)\s*:\s*([^;{}]+)/g;
  for (const m of code.matchAll(pattern)) {
    const open = code.lastIndexOf('{', m.index);
    const before = Math.max(code.lastIndexOf('{', open - 1), code.lastIndexOf('}', open - 1));
    const close = code.indexOf('}', m.index);
    found.push({
      property: m[1], value: m[2].trim().replace(/\s*!important$/, ''),
      line: code.slice(0, m.index).split('\n').length,
      selector: code.slice(before + 1, open).trim().replace(/\s+/g, ' '),
      block: open,
      blockText: code.slice(open + 1, close === -1 ? undefined : close),
    });
  }
  return found;
}

function isToken(value, kind, tokens, sizes) {
  const m = /^var\((--[\w-]+)\)$/.exec(value);
  if (!m || !(m[1] in tokens) || !m[1].startsWith(kind)) return false;
  if (kind === '--text-' || kind === '--lh-') return sizes.includes(m[1].slice(kind.length));
  return true;
}

// What breaks the type scale in one style sheet, each "file:line: what".
export function faults(file, text, tokens, exceptions = EXCEPTIONS, sizes = PANEL_SIZES) {
  const out = [];
  const excepted = (d) => exceptions.some((e) => e.file === file && e.selector === d.selector
    && e.property === d.property && e.value === d.value);
  const decls = declarations(text);
  for (const d of decls) {
    if (d.value === 'inherit' || excepted(d)) continue;
    let ok;
    if (d.property === 'font') {
      const m = /^(var\(--[\w-]+\))\s*\/\s*(var\(--[\w-]+\))\s+(var\(--[\w-]+\))$/.exec(d.value);
      ok = m && isToken(m[1], '--text-', tokens, sizes) && isToken(m[2], '--lh-', tokens, sizes)
        && isToken(m[3], '--font-', tokens, sizes) && m[1].slice('var(--text-'.length) === m[2].slice('var(--lh-'.length);
    } else {
      ok = isToken(d.value, KIND[d.property], tokens, sizes);
    }
    if (!ok) out.push(`${file}:${d.line}: ${d.selector} { ${d.property}: ${d.value} } is not a token of type.css`);
  }
  // A text size comes with its own line height, in the same rule.
  for (const d of decls) {
    if (d.property !== 'font-size' || excepted(d)) continue;
    const size = /^var\(--text-([\w-]+)\)$/.exec(d.value);
    if (!size) continue;
    const heights = decls.filter((h) => h.block === d.block && h.property === 'line-height');
    const paired = heights.some((h) => h.value === `var(--lh-${size[1]})` || excepted(h));
    if (!paired) out.push(`${file}:${d.line}: ${d.selector} sets var(--text-${size[1]}) without line-height: var(--lh-${size[1]})`);
  }
  return out;
}

const TYPE = readFileSync(join(CSS, 'type.css'), 'utf8');
const TOKENS = tokensOf(TYPE);
const SHEETS = readdirSync(CSS).filter((f) => f.endsWith('.css') && f !== 'type.css').sort();

test('type.css defines the five sizes of the panel with their line heights, two weights and the caps spacing', () => {
  for (const size of [...PANEL_SIZES, 'h2', 'h1']) {
    assert.match(TOKENS[`--text-${size}`] ?? '', /^\d+px$/, `--text-${size}`);
    assert.match(TOKENS[`--lh-${size}`] ?? '', /^\d+px$/, `--lh-${size}`);
    assert.equal(Number.parseInt(TOKENS[`--lh-${size}`], 10) % 4, 0, `--lh-${size} on the 4 px grid`);
  }
  assert.deepEqual(Object.keys(TOKENS).filter((k) => k.startsWith('--weight-')), ['--weight-regular', '--weight-strong']);
  assert.ok(TOKENS['--caps-spacing']);
});

test('every style sheet of the panel takes its type from type.css', () => {
  assert.ok(SHEETS.length >= 9, `found ${SHEETS.join(', ')}`);
  const all = SHEETS.flatMap((f) => faults(f, readFileSync(join(CSS, f), 'utf8'), TOKENS));
  assert.deepEqual(all, []);
});

test('the Connect page\'s style sheet takes its type from type.css, its copies equal to it', () => {
  const text = readFileSync(OPEN_CSS, 'utf8');
  const copies = tokensOf(text);
  const typeNames = Object.keys(copies).filter((k) => k in TOKENS);
  assert.ok(typeNames.length >= 3, 'open.css copies the tokens it uses');
  for (const name of typeNames) assert.equal(copies[name], TOKENS[name], `open.css ${name}`);
  assert.deepEqual(faults('open.css', text, copies), []);
});

test('every exception names a declaration that exists, with its reason', () => {
  for (const e of EXCEPTIONS) {
    const found = declarations(readFileSync(join(CSS, e.file), 'utf8'))
      .some((d) => d.selector === e.selector && d.property === e.property && d.value === e.value);
    assert.ok(found, `${e.file} ${e.selector} ${e.property}: ${e.value} no longer exists`);
    assert.ok(e.why.length > 20);
  }
});

test('index.html links type.css before every other style sheet', () => {
  const sheets = [...readFileSync(INDEX, 'utf8').matchAll(/<link rel="stylesheet" href="([^"]+)"/g)].map((m) => m[1]);
  assert.equal(sheets[0], 'css/type.css');
  for (const f of SHEETS) assert.ok(sheets.includes(`css/${f}`), `index.html links css/${f}`);
});

test('a size, a line height, a weight or a letter spacing of its own is caught, with file and line', () => {
  const sheet = 'p { color: red; }\n'
    + '.a { font-size: 13px; }\n'
    + '.b { font-weight: 700; }\n'
    + '.c { line-height: 1.45; }\n'
    + '.d { letter-spacing: 0.3px; }\n'
    + '.e { font: 14px/1.45 sans-serif; }\n'
    + '.f { font-size: var(--text-huge); line-height: var(--lh-huge); }\n'
    + '.g { font-size: var(--text-h1); line-height: var(--lh-h1); }\n'
    + '.h { font-weight: var(--text-body); }\n';
  const found = faults('x.css', sheet, TOKENS, []);
  assert.deepEqual(found.map((f) => f.split(' ')[0]),
    ['x.css:2:', 'x.css:3:', 'x.css:4:', 'x.css:5:', 'x.css:6:', 'x.css:7:', 'x.css:7:', 'x.css:8:', 'x.css:8:', 'x.css:9:']);
  assert.match(found[0], /\.a \{ font-size: 13px \}/);
});

test('a size without its own line height is caught; a token, inherit and an exception pass', () => {
  const sheet = '.a { font-size: var(--text-small); }\n'
    + '.b { font-size: var(--text-small); line-height: var(--lh-body); }\n'
    + '/* .c { font-size: 3px } */\n'
    + '@container wiz (min-width: 480px) { .d { font-size: var(--text-body); line-height: var(--lh-body); font-weight: var(--weight-strong); } }\n'
    + '.e { font: inherit; font-size: inherit; letter-spacing: var(--caps-spacing); font-family: var(--font-sans); }\n'
    + '.f { font: var(--text-body)/var(--lh-body) var(--font-sans); }\n'
    + '.g { font: var(--text-body)/var(--lh-small) var(--font-sans); }\n'
    + '.h { font-size: var(--text-micro); line-height: 14px; }\n';
  const exceptions = [{ file: 'x.css', selector: '.h', property: 'line-height', value: '14px', why: 'a glyph in a box of its own size' }];
  const found = faults('x.css', sheet, TOKENS, exceptions);
  assert.deepEqual(found.map((f) => f.split(' ')[0]), ['x.css:7:', 'x.css:1:', 'x.css:2:']);
  assert.match(found[1], /without line-height: var\(--lh-small\)/);
});
