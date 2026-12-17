// The names in the sentences of a printer and its printer connector (several printers' details,
// "The Printers section", the second part's table): a printer of GET /api/printers is named, and
// so is its printer connector, never in quotation marks; a printer of GET /api/printer (a front
// server of before) keeps the words of before. Every row of the second part's table, from the
// built change's state and result words, with the names.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { lineOf } from '../src/connection-change.js';
import { NO_NAMES, namesOf } from '../src/outage-sentences.js';
import { printerExample, printersExample } from './fakes/front_server.js';

const PT = 480;
const AT = Date.parse('2026-12-17T22:30:00Z');
const SHOP_H2S = printersExample('printers.json').printers.find((p) => p.name === 'Shop H2S');

test('namesOf: the printer\'s name and its printer connector\'s, only for a printer of the printers list', () => {
  assert.deepEqual(namesOf(SHOP_H2S), { printer: 'Shop H2S', connector: 'Shop' });
  assert.equal(namesOf(printerExample('printer-free.json').printer), NO_NAMES);
  assert.equal(namesOf(null), NO_NAMES);
  assert.deepEqual(namesOf({ ...SHOP_H2S, name: ' ', printer_connector: { id: 'd1', name: '' } }), { printer: null, connector: null });
});

const change = (fields = {}) => ({
  id: 'c4e1a9b07d2f3c681', state: 'sending', results: { access_code: null },
  by: { name: 'Alex Chen', you: true }, asked_at: '2026-12-17T22:20:00Z', other_serial_end: null, ...fields,
});
// The page's form holds the fetched IP address and the one typed; the list holds none.
const line = (key, printer, c, mine = null) => {
  const said = lineOf(key, { printer: { ...printer, connection_change: c }, mine, now: AT, offsetMin: PT });
  return said ? said.text : null;
};

test('the second part\'s sentences of the access code, with the names', () => {
  const offline = { ...SHOP_H2S, state: 'offline' };
  const rows = [
    [SHOP_H2S, change(), 'Sending the new access code to Shop.'],
    [offline, change(), 'Shop is offline. PenguinSlicer will keep trying to send the new access code for 10 minutes. Start Shop on its computer to send it sooner.'],
    [SHOP_H2S, change({ state: 'collected' }), 'Sending the new access code to Shop.'],
    [SHOP_H2S, change({ state: 'done', results: { access_code: 'applied' } }), 'Shop H2S accepted the new access code.'],
    [SHOP_H2S, change({ state: 'done', results: { access_code: 'rejected' } }), 'Shop H2S rejected that access code. Read the access code on the printer\'s screen again and enter it.'],
    [SHOP_H2S, change({ state: 'collected', results: { access_code: 'pending' } }), 'PenguinSlicer cannot connect to Shop H2S right now. It will try the new access code as soon as the printer responds.'],
    [offline, change({ state: 'not_collected' }), 'Shop stayed offline, and the new access code was not sent. Start Shop on its computer. Then enter the access code again.'],
    [SHOP_H2S, change({ state: 'forgotten' }), 'Shop restarted before it could try the new access code. Enter the access code again.'],
    [SHOP_H2S, change({ state: 'too_old' }), 'Shop is too old to take changes from this page. Restart it on its computer, then enter the change again.'],
  ];
  for (const [printer, c, expected] of rows) assert.equal(line('access_code', printer, c), expected, `${c.state} ${c.results.access_code}`);
});

test('the second part\'s sentences of the IP address: the fetched one and the one typed, from the form\'s memory', () => {
  const held = { ...SHOP_H2S, address: '192.0.2.41' };
  const mine = { id: 'c4e1a9b07d2f3c681', key: 'address', address: '192.0.2.57', replacedBy: null };
  const at = (results, extra = {}) => line('address', held, change({ results, state: 'done', ...extra }), mine);
  assert.equal(at({ address: 'applied' }), 'Shop H2S is connected at 192.0.2.41.');
  assert.equal(at({ address: 'address_silent' }), 'PenguinSlicer could not find a printer at 192.0.2.57. It is still using 192.0.2.41. Read the IP address on the printer\'s screen again and enter it.');
  assert.equal(at({ address: 'address_other_serial' }, { other_serial_end: '9C31' }), 'The printer at 192.0.2.57 has a different serial number, ending in 9C31. PenguinSlicer is still using 192.0.2.41. Read the IP address on the screen of the printer whose serial number ends in 0001 and enter it.');
  assert.equal(line('address', SHOP_H2S, change({ results: { address: null } }), mine), 'Sending the new IP address to Shop.');
  // without the form's values the list names no address
  assert.equal(line('address', SHOP_H2S, change({ state: 'done', results: { address: 'applied' } })), null);
});

test('another user\'s change that replaced this one', () => {
  const mine = { id: 'c0000000000000001', key: 'access_code', address: null, replacedBy: 'c4e1a9b07d2f3c681' };
  assert.equal(line('access_code', SHOP_H2S, change({ by: { name: 'Sam Rivera', you: false } }), mine), 'Sam Rivera entered a new access code at 2:20 pm, after yours. Yours was not sent.');
});
