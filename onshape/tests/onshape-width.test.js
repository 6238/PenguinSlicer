// The line `width` (contracts/onshape-front-server.md, "POST /api/onshape/lines"): the page's width
// when it changes, at most once in 5 seconds on the fake clock.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { WIDTH_LINE_S, createWidthLine } from '../src/open/open-page.js';
import { FakeClock, recordingLines } from './fakes.js';

test('a change of width is a line at once, then at most once in 5 seconds, as the width then is', async () => {
  const clock = new FakeClock();
  const lines = recordingLines();
  let width = 320;
  const line = createWidthLine({ clock, readWidth: () => width, record: (kind, fields) => lines.add(kind, fields) });
  line.resized();
  assert.deepEqual(lines.lines, [], 'no change, no line');
  width = 400;
  line.resized();
  assert.deepEqual(lines.lines, [{ kind: 'width', width_px: 400 }]);
  width = 410;
  line.resized();
  width = 420;
  line.resized();
  await clock.advance(WIDTH_LINE_S * 1000 - 1);
  assert.equal(lines.lines.length, 1);
  await clock.advance(1);
  assert.deepEqual(lines.lines.map((l) => l.width_px), [400, 420]);
  assert.equal(WIDTH_LINE_S, 5);
});
