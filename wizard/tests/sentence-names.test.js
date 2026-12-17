// The sentences that come to take a printer's or a printer connector's name (several printers'
// details, "The Printers section", the second part's sentences; the plate-clear line): their
// signatures, with `names` {printer, connector}. Today every call site passes namesOf(printer),
// which gives no names, so every sentence reads as before; a name, when given, takes the place of
// "the printer" or "the printer connector", never in quotation marks.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import * as O from '../src/outage-sentences.js';
import * as T from '../src/printer-sentences.js';

const NAMES = { printer: 'Shop H2S', connector: 'Workshop laptop' };

test('namesOf gives no names yet, so the page reads as before', () => {
  assert.deepEqual(O.namesOf({ name: 'Shop H2S' }), { printer: null, connector: null });
  assert.equal(O.namesOf({}), O.NO_NAMES);
});

const ROWS = [
  // [sentence, args before the names, today, named]
  [O.OFFLINE_FIRST, [], 'The printer connector is offline.', 'Workshop laptop is offline.'],
  [O.REJECTED_FIRST, [], 'The printer rejected the access code.', 'Shop H2S rejected the access code.'],
  [O.CANNOT_CONNECT, [], 'PenguinSlicer cannot connect to the printer.', 'PenguinSlicer cannot connect to Shop H2S.'],
  [O.LAST_CONNECTED, ['at 2:15 pm'], 'The printer was last connected at 2:15 pm.', 'Shop H2S was last connected at 2:15 pm.'],
  [O.NOT_CONNECTED_SINCE_PAIRED, ['at 2:15 pm'], 'The printer has not been connected since it was paired at 2:15 pm.', 'Shop H2S has not been connected since it was paired at 2:15 pm.'],
  [O.DISCONNECTED_AT_LEAST, ['2:15 pm'], 'The printer has been disconnected since at least 2:15 pm.', 'Shop H2S has been disconnected since at least 2:15 pm.'],
  [O.SENDING, ['access code'], 'Sending the new access code to the printer connector.', 'Sending the new access code to Workshop laptop.'],
  [O.CONNECTOR_OFFLINE_KEEPS_TRYING, ['access code'],
    'The printer connector is offline. PenguinSlicer will keep trying to send the new access code for 10 minutes. Start the printer connector on its computer to send it sooner.',
    'Workshop laptop is offline. PenguinSlicer will keep trying to send the new access code for 10 minutes. Start Workshop laptop on its computer to send it sooner.'],
  [O.STAYED_OFFLINE, ['access code'],
    'The printer connector stayed offline, and the new access code was not sent. Start the printer connector on its computer. Then enter the access code again.',
    'Workshop laptop stayed offline, and the new access code was not sent. Start Workshop laptop on its computer. Then enter the access code again.'],
  [O.ACCEPTED, [], 'The printer accepted the new access code.', 'Shop H2S accepted the new access code.'],
  [O.REJECTED_THAT, [], 'The printer rejected that access code. Read the access code on the printer\'s screen again and enter it.',
    'Shop H2S rejected that access code. Read the access code on the printer\'s screen again and enter it.'],
  [O.PENDING, [], 'PenguinSlicer cannot connect to the printer right now. It will try the new access code as soon as the printer responds.',
    'PenguinSlicer cannot connect to Shop H2S right now. It will try the new access code as soon as the printer responds.'],
  [O.RESTARTED_FIRST, [], 'The printer connector restarted before it could try the new access code. Enter the access code again.',
    'Workshop laptop restarted before it could try the new access code. Enter the access code again.'],
  [O.CONNECTED_AT, ['192.168.1.40'], 'The printer is connected at 192.168.1.40.', 'Shop H2S is connected at 192.168.1.40.'],
  [O.TOO_OLD, [], 'This printer connector is too old to take changes from this page. Restart it on its computer, then enter the change again.',
    'Workshop laptop is too old to take changes from this page. Restart it on its computer, then enter the change again.'],
  [T.CLEAR_PLATE, [], 'Check that the plate is clear', 'Check that the plate of Shop H2S is clear'],
];

for (const [sentence, args, today, named] of ROWS) {
  test(`${sentence.name || 'a sentence'}: today's words without names, the names given`, () => {
    assert.equal(sentence(...args, O.NO_NAMES), today);
    assert.equal(sentence(...args, null), today);
    assert.equal(sentence(...args, NAMES), named);
  });
}
