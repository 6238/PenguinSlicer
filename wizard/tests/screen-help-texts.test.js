// The help texts' module equals its sources (src/help/screen-help-texts.js, written by
// docs/user/render.py from docs/user/help/*.md): one help text for each source, each recording the
// SHA-256 of its Markdown as it is now. A source changed without `make -C docs/user render` fails here.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { SCREEN_HELP_TEXTS } from '../src/help/screen-help-texts.js';

const HELP = join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'docs', 'user', 'help');

test('one help text for each source, by its name', () => {
  const sources = readdirSync(HELP).filter((name) => name.endsWith('.md')).map((name) => name.slice(0, -3)).sort();
  assert.deepEqual(Object.keys(SCREEN_HELP_TEXTS), sources);
});

test('each help text\'s recorded source is the SHA-256 of its Markdown now', () => {
  for (const [id, text] of Object.entries(SCREEN_HELP_TEXTS)) {
    const sha = createHash('sha256').update(readFileSync(join(HELP, `${id}.md`))).digest('hex');
    assert.equal(text.source, sha, `${id}: run make -C docs/user render`);
  }
});
