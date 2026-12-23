// What the page does for browsers other than Chrome (wizard/README-details.md, "Browsers"): a browser
// that cannot run the wizard shows one sentence, Safari's pinch zooms the 3D view, and a page the
// browser brings back from its memory loads itself again.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

import { pinchAsWheel } from '../src/pinch.js';
import { reloadWhenBroughtBack } from '../src/seams/location.js';

const CHECK = readFileSync(new URL('../src/browser-check.js', import.meta.url), 'utf8');

function check(missing) {
  const put = [];
  const panel = { style: {}, parentNode: { insertBefore: (node) => put.push(node.text) } };
  const window = {
    WebGL2RenderingContext: class {}, CSS: { supports: () => true },
    DecompressionStream: class { constructor(kind) { if (kind !== 'deflate-raw') throw new TypeError(kind); } },
  };
  const script = { noModule: false };
  if (missing === 'noModule') delete script.noModule;
  else if (missing === 'container') window.CSS.supports = () => false;
  else if (missing) delete window[missing];
  const document = {
    createElement: (tag) => (tag === 'script' ? script : { style: {}, appendChild(node) { this.text = node; } }),
    createTextNode: (text) => text,
    getElementById: () => panel,
  };
  vm.runInNewContext(CHECK, { window, document });
  return { put, hidden: panel.style.display === 'none' };
}

test('a browser that has what the wizard needs is shown the wizard', () => {
  assert.deepEqual(check(null), { put: [], hidden: false });
});

for (const missing of ['noModule', 'WebGL2RenderingContext', 'DecompressionStream', 'CSS', 'container']) {
  test(`a browser without ${missing} is shown one sentence in place of the panel`, () => {
    assert.deepEqual(check(missing), {
      put: ['PenguinSlicer does not work in this browser. Use a current version of Chrome, Edge, Firefox, Safari or Brave.'],
      hidden: true,
    });
  });
}

test('the check is written in JavaScript an old browser can read', () => {
  const code = CHECK.replace(/\/\/.*$/gm, '');
  assert.doesNotMatch(code, /=>|`|\b(?:const|let|class|import|export)\b|\?\?|\?\./);
});

function canvas() {
  const on = {};
  const wheels = [];
  return {
    wheels,
    addEventListener: (type, fn) => { on[type] = fn; },
    dispatchEvent: (event) => wheels.push(event),
    fire(type, scale) {
      let prevented = false;
      on[type]?.({ scale, clientX: 5, clientY: 7, preventDefault: () => { prevented = true; } });
      return prevented;
    },
  };
}
class WheelEvent { constructor(type, init) { Object.assign(this, { type }, init); } }

test('a pinch in Safari is a wheel with Ctrl at the same place, up to zoom in, and the page itself is not zoomed', () => {
  const c = canvas();
  pinchAsWheel(c, { WheelEvent });
  assert.ok(c.fire('gesturestart', 1));
  assert.ok(c.fire('gesturechange', 2));
  assert.ok(c.fire('gesturechange', 1));
  assert.ok(c.fire('gestureend', 1));
  assert.deepEqual(c.wheels.map((w) => [w.type, w.ctrlKey, w.clientX, w.clientY, Math.round(w.deltaY)]),
    [['wheel', true, 5, 7, -69], ['wheel', true, 5, 7, 69]]);
});

test('on a touch screen the fingers are the views\' own', () => {
  const c = canvas();
  pinchAsWheel(c, { WheelEvent, ontouchstart: null });
  assert.equal(c.fire('gesturechange', 2), false);
  assert.deepEqual(c.wheels, []);
});

test('a page brought back whole by Back loads again, and a page loaded afresh does not', () => {
  let reloads = 0;
  let shown = null;
  reloadWhenBroughtBack({ addEventListener: (type, fn) => { if (type === 'pageshow') shown = fn; } }, () => { reloads += 1; });
  shown({ persisted: false });
  assert.equal(reloads, 0);
  shown({ persisted: true });
  assert.equal(reloads, 1);
});
