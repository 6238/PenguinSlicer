// The page's links to documentation pages (src/docs-links.js; the user documentation's details, "The
// wizard's links"): each a relative /docs address whose page is rendered and whose anchor is a
// heading of it, each already in docs/user/published.json (so rendering after a change of this file
// adds nothing), and no module of the page linking a guide page or GitHub any more.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { DOCS_LINKS, FAMILY_LINKS } from '../src/docs-links.js';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = join(HERE, '..', '..');
const PAGES = join(ROOT, 'front', 'src', 'penguin_front', 'docs_pages');
const ADDRESS = /^\/docs\/([a-z0-9-]+)(?:#([a-z0-9_-]+))?$/;
const ALL = [...Object.values(DOCS_LINKS), ...FAMILY_LINKS.map(([, href]) => href)];

test('each link is a relative address of a rendered documentation page and a heading on it', () => {
  for (const href of ALL) {
    const m = href.match(ADDRESS);
    assert.ok(m, href);
    const page = readFileSync(join(PAGES, `${m[1]}.html`), 'utf8');
    if (m[2]) assert.match(page, new RegExp(`<h[1-3] id="${m[2]}">`), href);
  }
});

test('each link is a published address already', () => {
  const published = new Set(JSON.parse(readFileSync(join(ROOT, 'docs', 'user', 'published.json'), 'utf8')).addresses);
  for (const href of ALL) assert.ok(published.has(href.slice('/docs/'.length)), href);
});

test('the family links find each model\'s section', () => {
  const of = (model) => FAMILY_LINKS.find(([re]) => re.test(model))?.[1];
  assert.equal(of('Bambu Lab H2S'), '/docs/printer-models#the-h2-family-the-bambu-lab-h2s');
  assert.equal(of('Bambu Lab A1 mini'), '/docs/printer-models#the-a1-family-the-bambu-lab-a1-and-a1-mini');
  assert.equal(of('Bambu Lab H2D'), '/docs/printer-models#the-h2-family-the-bambu-lab-h2s');
});

test('no module of the page links a guide page or GitHub: every link is docs-links.js\'s', () => {
  const files = [];
  const walk = (folder) => {
    for (const name of readdirSync(folder)) {
      const path = join(folder, name);
      if (statSync(path).isDirectory()) walk(path);
      else if (name.endsWith('.js')) files.push(path);
    }
  };
  walk(join(HERE, '..', 'src'));
  const faults = files.filter((path) => /\/guides\/|github\.com|penguinslicer\.popcornpenguins\.com/.test(readFileSync(path, 'utf8').replace(/^\s*\/\/.*$/gm, '')));
  assert.deepEqual(faults.map((path) => path.slice(ROOT.length + 1)), []);
});
