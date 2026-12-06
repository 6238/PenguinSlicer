// The headers of a page in Onshape's panel (contracts/onshape-front-server.md, "The headers of a
// page in Onshape's panel"), on every request the module that makes them sends: In and Page-Id
// always, the document and the user when the panel context names them (the user while the loop
// guard allows), the current group as in a tab, and the company only on GET /api/me while the
// browser does not remember the user is not in it.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { readPanelContext } from '../../onshape/src/onshape-context.js';
import { createApi } from '../src/api.js';
import { panelHeaders } from '../src/panel-headers.js';
import { createPanelGroup } from '../src/panel-group.js';
import { createUserGuard } from '../src/panel-user-guard.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer } from './fakes/front_server.js';
import { FakeKeep } from './fakes/storage.js';

const PAGE_ID = '7c1d9e2f-3a4b-4c5d-8e6f-0a1b2c3d4e5f';
const DOC = '5f0c2a9e1b7d4c3a8e6f0001';
const USER = '5f0c2a9e1b7d4c3a8e6f1234';
const COMPANY = '61a9c0d2e4b7f80012345678';
const GROUP = '6202bb11c0ffee0098765432';
const PANEL = ['x-penguinslicer-in', 'x-penguinslicer-page-id', 'x-penguinslicer-onshape-document', 'x-penguinslicer-onshape-user', 'x-penguinslicer-onshape-company'];

function page({ search = `?in=onshape&documentId=${DOC}&userId=${USER}&companyId=${COMPANY}`, keep = new FakeKeep() } = {}) {
  const clock = new FakeClock();
  const context = readPanelContext({ search, ancestorOrigins: [] });
  const guard = createUserGuard({ keep, clock, panelUser: context.headers.user, record: () => {} });
  const group = createPanelGroup({ keep, clock, company: context.headers.company, expectedUser: () => context.headers.user, record: () => {} });
  const server = new FakeFrontServer();
  const api = createApi({
    transport: server.transport, clock, version: 'v', currentGroup: () => GROUP,
    extraHeaders: panelHeaders({ context, pageId: PAGE_ID, guard, group }),
  });
  return { api, server, guard, group, keep, clock };
}

const panelOf = (request) => Object.fromEntries(PANEL.filter((h) => h in request.headers).map((h) => [h, request.headers[h]]));

test('GET /api/me carries every header of the panel, the company among them, and no group', async () => {
  const { api, server } = page();
  await api.get('/api/me');
  const [me] = server.made('GET', '/api/me');
  assert.deepEqual(panelOf(me), {
    'x-penguinslicer-in': 'onshape', 'x-penguinslicer-page-id': PAGE_ID, 'x-penguinslicer-onshape-document': DOC,
    'x-penguinslicer-onshape-user': USER, 'x-penguinslicer-onshape-company': COMPANY,
  });
  assert.equal(me.headers['x-penguinslicer-group'], undefined);
});

test('every other request carries the panel\'s headers but the company, and the current group as in a tab', async () => {
  const { api, server } = page();
  await api.get('/api/configuration');
  await api.post('/api/parts?units=mm', { bytes: new Uint8Array(84).buffer, upload: true });
  for (const request of [...server.made('GET', '/api/configuration'), ...server.made('POST', '/api/parts')]) {
    assert.deepEqual(panelOf(request), {
      'x-penguinslicer-in': 'onshape', 'x-penguinslicer-page-id': PAGE_ID, 'x-penguinslicer-onshape-document': DOC, 'x-penguinslicer-onshape-user': USER,
    }, request.path);
    assert.equal(request.headers['x-penguinslicer-group'], GROUP);
  }
  assert.equal(server.made('POST', '/api/parts')[0].headers['x-penguinslicer-wizard'], '1');
});

test('the document and the user only when the panel context names them', async () => {
  const { api, server } = page({ search: '?in=onshape' });
  await api.get('/api/me');
  assert.deepEqual(panelOf(server.made('GET', '/api/me')[0]), { 'x-penguinslicer-in': 'onshape', 'x-penguinslicer-page-id': PAGE_ID });
});

test('no user while the loop guard holds a finding, and none on the question asked after a trip', async () => {
  const keep = new FakeKeep();
  const first = page({ keep });
  await first.api.get('/api/me', { withoutOnshapeUser: true, trip: false });
  assert.equal(first.server.made('GET', '/api/me')[0].headers['x-penguinslicer-onshape-user'], undefined);
  first.guard.afterConnect('aaaaaaaaaaaaaaaaaaaaaaaa');
  await first.api.get('/api/configuration');
  assert.equal(first.server.made('GET', '/api/configuration')[0].headers['x-penguinslicer-onshape-user'], undefined);
  const later = page({ keep });
  await later.api.get('/api/me');
  assert.equal(later.server.made('GET', '/api/me')[0].headers['x-penguinslicer-onshape-user'], undefined);
});

test('no company while the browser remembers the user is not in it', async () => {
  const keep = new FakeKeep();
  const first = page({ keep });
  first.group.companyHeader();
  first.group.choose({ own: null, stored: null, groups: [{ id: GROUP, name: 'g' }], user: USER });
  const later = page({ keep });
  await later.api.get('/api/me');
  assert.equal(later.server.made('GET', '/api/me')[0].headers['x-penguinslicer-onshape-company'], undefined);
});

test('a tab\'s page sends none of them', async () => {
  const server = new FakeFrontServer();
  const api = createApi({ transport: server.transport, clock: new FakeClock(), version: 'v' });
  await api.get('/api/me');
  assert.deepEqual(panelOf(server.made('GET', '/api/me')[0]), {});
});
