// The colour of each instance's body in the Layout view (src/panel/layout-colours.js;
// wizard/README-details.md, "The selection's colour"; the owner's review, item 29): a selected
// instance is one strong blue whatever its part, an instance that breaks a rule is red, one that is
// both is a darker red, and every other instance keeps its part's own colour. No part colour may be
// close to the selection's blue.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { PART_COLOURS } from '../src/page-constants.js';
import { BAD, SELECTED, SELECTED_BAD, bodyColour, bodyColours } from '../src/panel/layout-colours.js';

// CIEDE2000, the colour difference a person sees, worked out here and not by the code under test.
const linear = (c) => { const v = c / 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
function lab(hex) {
  const r = linear((hex >> 16) & 255), g = linear((hex >> 8) & 255), b = linear(hex & 255);
  const f = (t) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116);
  const x = f((0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047);
  const y = f(0.2126 * r + 0.7152 * g + 0.0722 * b);
  const z = f((0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883);
  return [116 * y - 16, 500 * (x - y), 200 * (y - z)];
}
function deltaE([L1, a1, b1], [L2, a2, b2]) {
  const rad = Math.PI / 180;
  const cb = (Math.hypot(a1, b1) + Math.hypot(a2, b2)) / 2;
  const g = 0.5 * (1 - Math.sqrt(cb ** 7 / (cb ** 7 + 25 ** 7)));
  const a1p = a1 * (1 + g), a2p = a2 * (1 + g);
  const c1 = Math.hypot(a1p, b1), c2 = Math.hypot(a2p, b2);
  const hue = (b, a) => { const t = Math.atan2(b, a) / rad; return t < 0 ? t + 360 : t; };
  const h1 = hue(b1, a1p), h2 = hue(b2, a2p);
  let dh = h2 - h1;
  if (dh > 180) dh -= 360;
  if (dh < -180) dh += 360;
  const dH = 2 * Math.sqrt(c1 * c2) * Math.sin((dh / 2) * rad);
  const lb = (L1 + L2) / 2, cbp = (c1 + c2) / 2;
  let hb = h1 + h2;
  if (Math.abs(h1 - h2) > 180) hb += 360;
  hb /= 2;
  const t = 1 - 0.17 * Math.cos((hb - 30) * rad) + 0.24 * Math.cos(2 * hb * rad) + 0.32 * Math.cos((3 * hb + 6) * rad) - 0.2 * Math.cos((4 * hb - 63) * rad);
  const sl = 1 + (0.015 * (lb - 50) ** 2) / Math.sqrt(20 + (lb - 50) ** 2), sc = 1 + 0.045 * cbp, sh = 1 + 0.015 * cbp * t;
  const rt = -2 * Math.sqrt(cbp ** 7 / (cbp ** 7 + 25 ** 7)) * Math.sin(60 * Math.exp(-(((hb - 275) / 25) ** 2)) * rad);
  return Math.sqrt(((L2 - L1) / sl) ** 2 + ((c2 - c1) / sc) ** 2 + (dH / sh) ** 2 + rt * ((c2 - c1) / sc) * (dH / sh));
}
const apart = (a, b) => deltaE(lab(a), lab(b));

// A difference of 30 is far more than a glance needs; the palette before item 29 had a slate blue
// 19 from the selection's blue and a sky blue 23 from it.
const FAR = 30;

test('the colour table: a selected instance is the accent blue, one breaking a rule red, one both a darker red', () => {
  assert.equal(SELECTED, 0x2f81f7);
  assert.equal(BAD, 0xd1242f);
  const own = PART_COLOURS[2];
  assert.equal(bodyColour(own, { bad: false, selected: false }), own);
  assert.equal(bodyColour(own, { bad: false, selected: true }), SELECTED);
  assert.equal(bodyColour(own, { bad: true, selected: false }), BAD);
  assert.equal(bodyColour(own, { bad: true, selected: true }), SELECTED_BAD);
  // selected-and-red reads as red and as something other than the plain red
  assert.ok(apart(SELECTED_BAD, BAD) > 12, `selected red ${apart(SELECTED_BAD, BAD)} from red`);
  assert.ok(apart(SELECTED_BAD, SELECTED) > FAR);
});

test('no part colour is close to the selection\'s blue, nor to either red', () => {
  for (const colour of PART_COLOURS) {
    const hex = colour.toString(16).padStart(6, '0');
    assert.ok(apart(colour, SELECTED) >= FAR, `#${hex} is ${apart(colour, SELECTED).toFixed(1)} from the selection's blue`);
    assert.ok(apart(colour, SELECTED_BAD) >= FAR, `#${hex} is ${apart(colour, SELECTED_BAD).toFixed(1)} from the selected red`);
    assert.ok(apart(colour, BAD) >= 25, `#${hex} is ${apart(colour, BAD).toFixed(1)} from the red`);
  }
  // and the parts still tell apart from one another
  for (let i = 0; i < PART_COLOURS.length; i++) {
    for (let j = i + 1; j < PART_COLOURS.length; j++) assert.ok(apart(PART_COLOURS[i], PART_COLOURS[j]) > 10);
  }
});

// A model as the layout gives it: the instances, the selected ids and the marked ids.
const modelOf = (instances, selected, marked = []) => ({ instances, selected, marked: new Set(marked) });
const colourOf = (part) => PART_COLOURS[['a', 'b', 'c'].indexOf(part)];
const PLATE = [{ id: 1, part: 'a' }, { id: 2, part: 'a' }, { id: 3, part: 'b' }, { id: 4, part: 'c' }, { id: 5, part: 'c' }];

test('several selected among several parts: every selected one is the one blue, every other its part\'s own colour', () => {
  const colours = bodyColours(modelOf(PLATE, [1, 3, 5]), colourOf);
  assert.deepEqual([...colours], [[1, SELECTED], [2, colourOf('a')], [3, SELECTED], [4, colourOf('c')], [5, SELECTED]]);
});

test('selected and breaking a rule, breaking a rule alone, and the selection cleared giving each part its own colour back', () => {
  const both = bodyColours(modelOf(PLATE, [1, 2], [2, 3]), colourOf);
  assert.deepEqual([...both], [[1, SELECTED], [2, SELECTED_BAD], [3, BAD], [4, colourOf('c')], [5, colourOf('c')]]);
  const cleared = bodyColours(modelOf(PLATE, []), colourOf);
  assert.deepEqual([...cleared], PLATE.map((i) => [i.id, colourOf(i.part)]));
});

test('each part\'s colour is asked once for one pass over the instances', () => {
  const asked = [];
  bodyColours(modelOf(PLATE, []), (part) => { asked.push(part); return colourOf(part); });
  assert.deepEqual(asked, ['a', 'b', 'c']);
});
