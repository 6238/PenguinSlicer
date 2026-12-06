// The origin messages go to and are heard from (contracts/onshape-front-server.md, "The panel
// context"; the design's "Where messages go" and "Whom the page listens to").
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { isOnshapeOrigin, readPanelContext } from '../src/onshape-context.js';

const target = (ancestorOrigins, server, extraOrigin) => readPanelContext({
  search: `?in=onshape${server ? `&server=${encodeURIComponent(server)}` : ''}`, ancestorOrigins, extraOrigin,
}).target;

test('the rule for an Onshape host', () => {
  for (const good of ['https://onshape.com', 'https://cad.onshape.com', 'https://a.b.onshape.com']) assert.equal(isOnshapeOrigin(good), true, good);
  for (const bad of ['http://cad.onshape.com', 'https://cad.onshape.com:443', 'https://cad.onshape.com/', 'https://xonshape.com',
    'https://onshape.com.example.net', 'null', '', undefined, 'https://user@cad.onshape.com', 'HTTPS://CAD.ONSHAPE.COM.']) {
    assert.equal(isOnshapeOrigin(bad), false, String(bad));
  }
  assert.equal(isOnshapeOrigin('http://127.0.0.1:4000', 'http://127.0.0.1:4000'), true);
  assert.equal(isOnshapeOrigin('http://127.0.0.1:4001', 'http://127.0.0.1:4000'), false);
  assert.equal(isOnshapeOrigin('http://127.0.0.1:4000', ''), false);
});

test('messages go to the embedding page\'s origin when the browser gives one that passes', () => {
  assert.deepEqual(target(['https://cad.onshape.com'], 'https://other.onshape.com'), { origin: 'https://cad.onshape.com', how: 'ancestor' });
});

test('else to server, when it passes', () => {
  assert.deepEqual(target([], 'https://cad.onshape.com'), { origin: 'https://cad.onshape.com', how: 'server' });
  assert.deepEqual(target(['https://example.com'], 'https://cad.onshape.com'), { origin: 'https://cad.onshape.com', how: 'server' });
});

test('else to any origin, as PenguinCAM\'s panel sends', () => {
  assert.deepEqual(target([], null), { origin: '*', how: 'any' });
  assert.deepEqual(target(['https://example.com'], 'https://example.com'), { origin: '*', how: 'any' });
});

test('the extra origin a page is told passes for the target too', () => {
  assert.deepEqual(target(['http://127.0.0.1:4000'], null, 'http://127.0.0.1:4000'), { origin: 'http://127.0.0.1:4000', how: 'ancestor' });
});
