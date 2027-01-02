// From a button of the page to a tool (engine/fixes.js): every action the page's messages and failures
// can carry has a row, each gives a tool there is with inputs it takes, and none holds people's text.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { FIXES, actionOf, fixOf } from '../../engine/fixes.js';
import { inputFault } from '../../engine/inputs.js';
import { TOOL_FILES } from '../../engine/tools/index.js';
import * as L from '../../src/layout-sentences.js';
import { GO_BACK } from '../../src/pause-warning-sentences.js';
import { HOW_TO_PAIR } from '../../src/printer-sentences.js';
import { ADVANCED_SAVE_AS_PROFILE } from '../../src/sentences/advanced-sentences.js';
import * as S from '../../src/sentences/send-sentences.js';
import { failureButtons } from '../../src/slicing.js';

const source = (file) => readFileSync(new URL(`../../src/${file}`, import.meta.url), 'utf8');
const AT = { plate: 'plate-1', instances: [2, 3], printer: 'p1', nozzle: { diameter_mm: 0.6, flow: 'high_flow' }, slice: 's1' };
const TYPED = 'Ben\'s printer';

// The labels of the page's actions, read from the modules that make them.
function labelsOf(file, sentences) {
  return [...source(file).matchAll(/\blabel: (?:[WS]\.)?([A-Z][A-Z_]+)\b(\()?/g)].map(([, name, called]) => {
    const made = sentences[name];
    return made === undefined ? null : called ? made(name === 'LAY_THEM_BEST' ? true : TYPED, 2) : made;
  }).filter(Boolean);
}

// The actions of a slice's failure, for every code that slicing.js names, and the actions a report may hold.
function failures() {
  const codes = [...new Set(source('slicing.js').match(/'(?:slice|front|wizard|onshape|delivery)\.[a-z_]+'/g))].map((c) => c.slice(1, -1));
  assert.ok(codes.length > 40);
  return codes.flatMap((code) => [undefined, 'enable_supports', 'slice_again'].flatMap((action) => [true, false].flatMap((retryable) => failureButtons({ code, action, retryable }))));
}

test('every button of the page has a tool, whose fix holds nothing that people wrote', async () => {
  const buttons = [
    ...labelsOf('layout.js', { ...L, GO_BACK_TO: S.GO_BACK_TO }), ...labelsOf('sending.js', { ...S, DOWNLOAD: undefined, SEND_TO: undefined }), ...labelsOf('send-choice.js', S),
    L.LAY_THEM_BEST(false, 1), L.LAY_THEM_BEST(false, 3), GO_BACK, ...failures().flatMap((b) => [b.id, b.label]),
  ];
  const without = buttons.filter((b) => !fixOf(b, AT));
  assert.deepEqual([...new Set(without)], []);
  const used = new Set(buttons.map((b) => (Object.hasOwn(FIXES, b) ? b : actionOf(b))));
  assert.ok(['ARRANGE', 'TURN_TO_FIT', 'AUTO_ORIENT', 'LAY_BEST', 'PUT_BACK', 'LAY_THEM_BEST', 'BACK_TO_PARTS', 'LAY_OUT_FOR', 'SLICE_FOR', 'SLICE_INSTEAD', 'GO_BACK_TO', 'CHOOSE'].every((a) => used.has(a)), [...used].join());
  assert.equal(buttons.some((b) => JSON.stringify(fixOf(b, AT)).includes(TYPED)), false);
});

test('a fix is an input its tool takes, but for what Claude has to say', async () => {
  const modules = await Promise.all(TOOL_FILES.filter((f) => f !== 'printers.js' && f !== 'printing.js').map((f) => import(`../../engine/tools/${f}`)));
  const tools = new Map(modules.flatMap((m) => m.tools).map((t) => [t.name, t]));
  for (const action of Object.keys(FIXES)) {
    const { tool, arguments: input, place } = fixOf(action, AT);
    if (place) continue;
    if (tool === 'see_print_choices') continue;              // (the print tools', held by their own test)
    assert.equal(inputFault(tools.get(tool).inputSchema, input), null, action);
  }
  assert.deepEqual(fixOf('LAY_BEST', AT), { tool: 'arrange_plate', arguments: { plate: 'plate-1', steps: [{ do: 'lay_best', instances: [2, 3] }] } });
  assert.deepEqual(fixOf('SLICE_INSTEAD', AT).arguments, { plate: 'plate-1', nozzle: AT.nozzle });
  assert.equal(fixOf('Some other button', AT), null);
});

test('a button that changes a configuration or a printer gives the place where the person does it, and no tool', () => {
  for (const [label, place] of [[HOW_TO_PAIR, /choose Printers\.$/], [ADVANCED_SAVE_AS_PROFILE, /press Save as profile\.$/]]) {
    const fix = fixOf(label, AT);
    assert.deepEqual(Object.keys(fix), ['place']);
    assert.match(fix.place, place);
  }
});
