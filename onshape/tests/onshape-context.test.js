// The panel context read from the page's address (contracts/onshape-front-server.md, "The panel
// context"), and the shape of a value ("The shape of a value").
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { readPanelContext } from '../src/onshape-context.js';
import { shapeOf } from '../src/open/open-context.js';

const DOC = '5f0c2a9e1b7d4c3a8e6f0001';
const WS = '5f0c2a9e1b7d4c3a8e6f0002';
const EL = '5f0c2a9e1b7d4c3a8e6f0003';
const COMPANY = '61a9c0d2e4b7f80012345678';
const USER = '5f0c2a9e1b7d4c3a8e6f1234';

const query = (params) => `?${new URLSearchParams(params).toString()}`;
const read = (params, more = {}) => readPanelContext({ search: query(params), ancestorOrigins: [], ...more });

test('a whole address gives every field in its checked form, and the request, the headers and the ids', () => {
  const c = read({
    in: 'onshape', documentId: DOC, workspaceId: WS, versionId: '{$versionId}', workspaceOrVersion: 'w',
    workspaceOrVersionId: WS, elementId: EL, configuration: 'List_abc=Large', server: 'https://cad.onshape.com',
    companyId: COMPANY, userId: USER, locale: 'en-US', clientId: 'anything',
  });
  assert.equal(c.inOnshape, true);
  assert.equal(c.usable, true);
  assert.deepEqual(c.request, {
    document_id: DOC, workspace_id: WS, workspace_or_version: 'w', workspace_or_version_id: WS, element_id: EL,
    configuration: 'List_abc=Large', server: 'https://cad.onshape.com', company_id: COMPANY, user_id: USER,
  });
  assert.deepEqual(c.fields, ['document_id', 'workspace_id', 'workspace_or_version', 'workspace_or_version_id', 'element_id', 'configuration', 'server', 'company_id', 'user_id']);
  assert.deepEqual(c.headers, { document: DOC, user: USER, company: COMPANY });
  assert.deepEqual(c.messageIds, { documentId: DOC, workspaceId: WS, elementId: EL });
});

test('without in=onshape the page is not in the panel', () => {
  assert.equal(read({ documentId: DOC }).inOnshape, false);
  assert.equal(read({ in: 'tab', documentId: DOC }).inOnshape, false);
});

test('an id is taken only as 24 hexadecimal characters, either case; anything else is absent', () => {
  const upper = DOC.toUpperCase();
  const c = read({ in: 'onshape', documentId: upper, workspaceId: 'abc', elementId: `${EL}0`, userId: 'not-an-id', companyId: `${COMPANY.slice(0, 23)}g` });
  assert.deepEqual(c.request, { document_id: upper });
  assert.deepEqual(c.headers, { document: upper, user: null, company: null });
  assert.equal(c.usable, false);
});

test('a value holding { or $ was not filled in by Onshape and is absent, but the ids travel to Onshape as they arrived', () => {
  const c = read({ in: 'onshape', documentId: DOC, workspaceId: '{$workspaceId}', versionId: WS, elementId: EL, userId: '{$userId}' });
  assert.deepEqual(c.request, { document_id: DOC, version_id: WS, element_id: EL });
  assert.deepEqual(c.messageIds, { documentId: DOC, workspaceId: '{$workspaceId}', elementId: EL });
  assert.equal(c.usable, true, 'a version is a place to read a part from');
});

test('workspaceOrVersion is only w or v', () => {
  assert.equal(read({ in: 'onshape', workspaceOrVersion: 'm' }).request.workspace_or_version, undefined);
  assert.equal(read({ in: 'onshape', workspaceOrVersion: 'v' }).request.workspace_or_version, 'v');
});

test('the configuration is cut to 2,000 characters; unfilled, it is absent and marked unfilled', () => {
  assert.equal(read({ in: 'onshape', configuration: 'x'.repeat(2500) }).request.configuration.length, 2000);
  const unfilled = read({ in: 'onshape', configuration: '{$configuration}' });
  assert.equal(unfilled.request.configuration, undefined);
  assert.equal(unfilled.request.configuration_unfilled, true);
  assert.ok(unfilled.fields.includes('configuration_unfilled'));
  assert.equal(read({ in: 'onshape', configuration: '' }).request.configuration, undefined);
  assert.equal(read({ in: 'onshape' }).request.configuration_unfilled, undefined, 'left out, never false');
});

test('server passes only as an Onshape host: https, onshape.com or under it, no port, no path', () => {
  const s = (server, extraOrigin) => read({ in: 'onshape', server }, { extraOrigin }).request.server;
  assert.equal(s('https://cad.onshape.com'), 'https://cad.onshape.com');
  assert.equal(s('https://onshape.com'), 'https://onshape.com');
  assert.equal(s('https://acme.onshape.com'), 'https://acme.onshape.com');
  for (const bad of ['http://cad.onshape.com', 'https://cad.onshape.com:8443', 'https://cad.onshape.com/', 'https://evilonshape.com', 'https://cad.onshape.com.evil.net', 'https://cad.onshape.com/path']) {
    assert.equal(s(bad), undefined, bad);
  }
  assert.equal(s('http://127.0.0.1:5000', 'http://127.0.0.1:5000'), 'http://127.0.0.1:5000', 'the one extra origin the page is told');
});

test('the context is usable only with a document, an element and a place to read from', () => {
  assert.equal(read({ in: 'onshape', documentId: DOC, elementId: EL }).usable, false);
  assert.equal(read({ in: 'onshape', documentId: DOC, workspaceId: WS }).usable, false);
  assert.equal(read({ in: 'onshape', elementId: EL, workspaceId: WS }).usable, false);
  assert.equal(read({ in: 'onshape', documentId: DOC, elementId: EL, workspaceOrVersion: 'w', workspaceOrVersionId: WS }).usable, true);
  assert.equal(read({ in: 'onshape', documentId: DOC, elementId: EL, workspaceOrVersion: 'w' }).usable, false, 'one of the pair alone is not a place');
});

test('a field whose value is absent is left out, never null or empty', () => {
  const c = read({ in: 'onshape', documentId: '' });
  assert.deepEqual(c.request, {});
  assert.deepEqual(c.fields, []);
  assert.deepEqual(c.messageIds, { documentId: '' }, 'the ids that arrived, as they arrived');
});

test('the shape of a value: its length, its classes in order, and whether it was unfilled', () => {
  assert.deepEqual(shapeOf(DOC), { length: 24, classes: ['digit', 'lower'], unfilled: false });
  assert.deepEqual(shapeOf('{$userId}'), { length: 9, classes: ['lower', 'upper', 'other'], unfilled: true });
  assert.deepEqual(shapeOf(''), { length: 0, classes: [], unfilled: false });
  assert.deepEqual(shapeOf('é1'), { length: 2, classes: ['digit', 'other'], unfilled: false });
});
