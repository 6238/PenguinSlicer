// The printer-status icon and the printer details for several printers, in the parts that need no
// drawing (src/several-printers.js's severalIconOf, printerRowsOf and printerSubOf; several printers'
// details, "The printer-status icon"): the rules by table, every row's input holding a printer that
// is not supported and a supported printer whose nozzle is not known; the badge of any printer's
// ending; the screen reader's sentence; the details' rows and a printer's second line.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { printerRowsOf, printerSubOf, severalIconOf } from '../src/several-printers.js';
import { choosingExample, printersExample, printerExample } from './fakes/front_server.js';

const CATALOG = ['Bambu Lab H2S', 'Bambu Lab X1 Carbon'].map((model) => ({
  name: `${model} 0.6 nozzle`, nozzle_flow: 'standard', model, nozzle_diameter_mm: 0.6, offered: true,
}));
const NOW = Date.UTC(2026, 10, 28, 20, 0, 0);
const BASE = printersExample('printers.json').printers.find((p) => p.name === 'Shop H2S');
const CURRENT = printersExample('printers.json').printers.find((p) => p.name === 'Shop P1S').current;
const NOZZLE = { diameter_mm: 0.6, flow: 'standard' };
let n = 0;
const printer = (name, more = {}) => {
  n += 1;
  return { ...BASE, id: `p${String(n).padStart(16, '0')}`, name, state: 'free', current: null, last_ending: null, nozzle: NOZZLE, ...more };
};
const busy = (name, state, sender = { name: 'Sam Rivera', you: false }, sentAt = '2026-11-28T18:00:00Z') => printer(name, {
  state, current: { ...CURRENT, sender, sent_at: sentAt },
});
// in every row: a printer that is not supported, and a supported one whose nozzle is not known
const UNSUPPORTED = printer('Aardvark P2S', { model: 'Bambu Lab P2S', model_standing: 'slicing_only', state: 'free' });
const NOZZLE_NOT_KNOWN = printer('Zebra H2S', { nozzle: null });
// (with no printer connected, the one whose nozzle is not known is not connected either)
const NOZZLE_NOT_KNOWN_OFFLINE = printer('Zebra H2S', { nozzle: null, state: 'offline' });
const icon = (printers, nozzleNull = NOZZLE_NOT_KNOWN) => severalIconOf([UNSUPPORTED, nozzleNull, ...printers], CATALOG, { now: NOW });

test('the rules for several printers, in their order', () => {
  const rows = [
    ['a print of the user\'s own goes on: its word', [busy('A', 'printing', { name: 'Alex Chen', you: true }), printer('B')], { rule: 1, key: 'printing', text: 'Printing 61%' }],
    ['two of the user\'s own: the one waiting for a person', [busy('A', 'printing', { name: 'Alex Chen', you: true }), busy('B', 'waiting_for_person', { name: 'Alex Chen', you: true })], { rule: 1, key: 'waiting', text: 'Waiting' }],
    ['two of the user\'s own, none waiting: the latest sent', [
      busy('A', 'printing', { name: 'Alex Chen', you: true }, '2026-11-28T18:00:00Z'),
      busy('B', 'sending', { name: 'Alex Chen', you: true }, '2026-11-28T19:00:00Z'),
    ], { rule: 1, key: 'sending', text: 'Sending' }],
    ['one free of three supported', [printer('A'), busy('B', 'printing')], { rule: 2, key: 'idle', text: '1 of 3 free' }],
    ['none free, one connected and printing: blue', [busy('A', 'printing'), printer('B', { state: 'offline' })], { rule: 3, key: 'busy', text: 'None free' }],
    ['none free, one waiting for a person: amber', [busy('A', 'waiting_for_person'), busy('B', 'printing')], { rule: 3, key: 'waiting', text: 'None free' }],
    ['none connected', [printer('A', { state: 'offline' }), printer('B', { state: 'not_heard_from' })], { rule: 4, key: 'offline', text: 'Not connected' }, NOZZLE_NOT_KNOWN_OFFLINE],
  ];
  for (const [what, printers, want, nozzleNull] of rows) {
    const got = icon(printers, nozzleNull);
    assert.deepEqual({ rule: got.rule, key: got.key, text: got.text }, want, what);
  }
});

test('the nozzle not known counts among the printers, never as free', () => {
  assert.equal(severalIconOf([NOZZLE_NOT_KNOWN, printer('A')], CATALOG, { now: NOW }).text, '1 of 2 free');
  // with the nozzle not known connected and nothing free: none free
  assert.equal(severalIconOf([NOZZLE_NOT_KNOWN, printer('A', { state: 'offline' })], CATALOG, { now: NOW }).text, 'None free');
});

test('with one supported printer the icon is the built one, and "Nozzle not known", grey, while it would read Free', () => {
  const one = printer('Shop H2S');
  assert.deepEqual(pick(severalIconOf([UNSUPPORTED, one], CATALOG, { now: NOW })), { rule: 0, key: 'idle', text: 'Free' });
  assert.deepEqual(pick(severalIconOf([UNSUPPORTED, NOZZLE_NOT_KNOWN], CATALOG, { now: NOW })), { rule: 0, key: 'offline', text: 'Nozzle not known' });
  assert.equal(severalIconOf([NOZZLE_NOT_KNOWN], CATALOG, { now: NOW }).sentence, 'Zebra H2S has not reported its nozzle yet.');
  assert.deepEqual(pick(severalIconOf([busy('Shop H2S', 'printing')], CATALOG, { now: NOW })), { rule: 0, key: 'printing', text: 'Printing 61%' });
});

test('with no supported printer the icon reads No printer', () => {
  assert.deepEqual(pick(severalIconOf([UNSUPPORTED], CATALOG, { now: NOW })), { rule: 0, key: 'none', text: 'No printer' });
  assert.deepEqual(pick(severalIconOf([], CATALOG, { now: NOW })), { rule: 0, key: 'none', text: 'No printer' });
});

const pick = (i) => ({ rule: i.rule, key: i.key, text: i.text });

test('the screen reader hears the summary, then one sentence for each printer that is not free', () => {
  const got = severalIconOf([printer('Garage H2S'), busy('Shop H2S', 'printing'), NOZZLE_NOT_KNOWN, UNSUPPORTED], CATALOG, { now: NOW });
  assert.equal(got.sentence, '1 of 3 printers are free. Shop H2S is printing. Zebra H2S has not reported its nozzle yet.');
});

test('the badge shows while any printer\'s last ending is news, and its sentence follows', () => {
  const ending = printerExample('printer-free-news-failed.json').printer.last_ending;
  const ended = printer('Bench H2S', { last_ending: { ...ending, ended_age_s: 60 } });
  const got = severalIconOf([printer('Garage H2S'), ended], CATALOG, { now: NOW, answeredAt: NOW });
  assert.equal(got.badge.kind, 'failed');
  assert.ok(got.sentence.startsWith('2 of 2 printers are free. '));
  assert.ok(got.sentence.endsWith(got.badge.sentence));
  const seen = severalIconOf([printer('Garage H2S'), ended], CATALOG, { now: NOW, answeredAt: NOW, seen: () => true });
  assert.equal(seen.badge, null);
});

test('a word up to 99 of 99 free is no longer than Not connected', () => {
  assert.ok('99 of 99 free'.length <= 'Not connected'.length);
});

test('the details\' rows: each supported printer with its dot, word, one line and badge', () => {
  const mine = busy('Shop H2S', 'printing', { name: 'Alex Chen', you: true });
  const rows = printerRowsOf([UNSUPPORTED, printer('Garage H2S'), mine, NOZZLE_NOT_KNOWN], CATALOG, { now: NOW });
  assert.deepEqual(rows.map((r) => [r.name, r.key, r.word, r.line, r.badge]), [
    ['Garage H2S', 'idle', 'Free', 'Printer connector: Shop', null],
    ['Shop H2S', 'printing', 'Printing 61%', 'Alex Chen (you), 21 min left', null],
    ['Zebra H2S', 'offline', 'Nozzle not known', 'Printer connector: Shop', null],
  ]);
});

const EVERY = choosingExample('wizard-front/printers-every-configuration.json').printers;
const EVERY_CATALOG = [...CATALOG, { name: 'Bambu Lab P1S 0.4 nozzle', nozzle_flow: 'standard', model: 'Bambu Lab P1S', nozzle_diameter_mm: 0.4, offered: true }];
const { configurations: CONFIGURATIONS } = choosingExample('wizard-front/me.json');

test('headings by configuration: the rows under the names of several, and none for one', () => {
  const rows = (configurations) => printerRowsOf(EVERY, EVERY_CATALOG, { now: NOW, configurations }).map((r) => r.heading ?? `- ${r.name}`);
  assert.deepEqual(rows(CONFIGURATIONS), ['Only me', '- Home P1S', '6238 (Popcorn Penguins)', '- Shop H2S']);
  assert.deepEqual(rows(CONFIGURATIONS.slice(0, 1)), ['- Home P1S', '- Shop H2S']);
});

test('the icon counts every configuration\'s printers', () => {
  assert.equal(severalIconOf(EVERY.map((p) => ({ ...p, current: null })), EVERY_CATALOG, { now: NOW }).text, '1 of 2 free');
});

test('a printer\'s second line: model, fitted nozzle, printer connector and the serial number\'s end, each part only when known', () => {
  assert.equal(printerSubOf(printer('Shop H2S', { nozzle: { diameter_mm: 0.6, flow: 'high_flow' }, serial_end: '7Q2X' })), 'Bambu Lab H2S with a 0.6 mm High Flow nozzle · Printer connector: Shop · Serial number ending 7Q2X');
  assert.equal(printerSubOf(printer('Shop H2S', { nozzle: null, serial_end: null })), 'Bambu Lab H2S · Printer connector: Shop');
});
