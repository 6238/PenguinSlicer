// A printer that PenguinSlicer cannot connect to, in the printer details (wizard/README-details.md,
// "A printer that cannot be connected to"): every case's text and steps word for word from
// docs/specs/2026-12-07-printer-unreachable-design.md, "What a user reads"; each value present and
// absent (the reference's appendix A); the design's worked examples line for line; the followed
// printer's notice for 24 hours; a front server of before; and no flicker while two front servers
// answer. The expected sentences are copied from the design, never built from the page's own
// sentence file, so that a sentence that drifts from the design fails here. Times are read at
// Pacific time's offset in December (480 minutes behind UTC), as the design's examples are.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { createApi } from '../src/api.js';
import { CASES, caseView, moment } from '../src/outage-model.js';
import { createPrinterStatus } from '../src/printer.js';
import { detailsOf, iconOf } from '../src/printer-model.js';
import { createStore } from '../src/state.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer } from './fakes/front_server.js';
import { unreachableFixture } from './fakes/printer.js';

const PT = 480;
// The incident's answer, Sun 2026-12-06 at 2:20:30 pm Pacific: the worked example 1's moment.
const AT = Date.parse('2026-12-06T22:20:30Z');
const NO_ANSWER = unreachableFixture('printer-unreachable-no-answer.json').printer;
const OFFLINE = unreachableFixture('printer-offline-outage.json').printer;

const LC = 'The printer was last connected at 2:15 pm.';
const COMPUTER = 'The printer connector runs on a Windows computer. Alex Chen paired the printer on Dec 5.';
const WITHIN_1 = 'When it works, the printer\'s status appears here within 1 minute.';
const WITHIN_2 = 'When it works, the printer\'s status appears here within 2 minutes.';
// the documentation page the steps link to (src/docs-links.js), a relative address
const GUIDE = '/docs/run-the-printer-connector';
const WLAN = 'On the printer\'s screen, open Settings, then WLAN. Read the name of the Wi-Fi network. It must be the network the computer running the printer connector uses. If the printer is on a guest network, the router may be keeping it apart from devices on the main network, or from other devices on the guest network.';
const NO_ANSWER_STEPS = [
  'Check that the printer is turned on. Its screen lights up when touched.',
  WLAN,
  'Open Settings, then LAN Only. Read the IP address. If it is not 192.168.1.40, type it under "Change the IP address" below and press Save.',
  'Check that the computer running the printer connector is on its usual network and is not using a VPN.',
];

// The printer of a case: the worked example 1's printer with the outage's case and keys replaced.
const unreachable = (outage = {}, printer = {}) => ({ ...NO_ANSWER, ...printer, outage: { ...NO_ANSWER.outage, ...outage } });
const view = (printer, { now = AT, answeredAt = AT } = {}) => caseView(printer, { now, answeredAt, offsetMin: PT });
const said = (v) => ({ paragraphs: v.paragraphs, computer: v.computer, steps: v.steps.map((s) => s.text), works: v.works });

// ---- each case, the design's text and steps

const EACH_CASE = {
  connector_offline: {
    printer: { ...OFFLINE, silent_for_s: 315 },
    paragraphs: [
      'The printer connector is offline. PenguinSlicer last heard from it at 2:15 pm.',
      'The printer connector is the program that links PenguinSlicer to the printer. PenguinSlicer cannot tell whether the printer is on until the printer connector is online again.',
    ],
    computer: COMPUTER,
    steps: [
      'Check that this computer is on, awake and connected to the internet.',
      'Check that the printer connector is running on this computer. If it is not, start it.',
    ],
    works: WITHIN_1,
  },
  access_code_rejected: {
    printer: unreachable({ case: 'access_code_rejected', rejected_age_s: 20 }),
    paragraphs: ['The printer rejected the access code. The printer was last connected at 2:15 pm.'],
    computer: null,
    steps: [
      'On the printer\'s screen, open Settings, then LAN Only. Read the access code.',
      'Type it under "Change the access code" below and press Save.',
    ],
    works: 'When it works, a line under the field says "The printer accepted the new access code."',
  },
  connected_no_status: {
    printer: unreachable({ case: 'connected_no_status', rejected_age_s: null }),
    paragraphs: ['PenguinSlicer connected to the printer, but the printer is not reporting what it is doing. The printer was last connected at 2:15 pm.'],
    computer: null,
    steps: [
      'On the printer\'s screen, open Settings, then LAN Only. Turn on LAN Only Mode and Developer Mode if either is off.',
      'If both were already on, look at the printer\'s screen. If it shows a print or a firmware update, wait until that finishes.',
      'If the printer is not printing and not updating, turn it off, wait 10 seconds and turn it on again.',
    ],
    works: WITHIN_2,
  },
  connector_computer_moved: {
    printer: unreachable({
      case: 'connector_computer_moved', rejected_age_s: null,
      computer: { address_now: '10.0.0.57', address_then: '192.168.1.23', same_network: false, same_router: false },
    }),
    paragraphs: ['The computer running the printer connector changed networks. Its IP address was 192.168.1.23 when the printer was last connected at 2:15 pm. Its IP address is now 10.0.0.57.'],
    computer: COMPUTER,
    steps: [
      'Connect this computer to the network the printer is on.',
      'If this computer uses a VPN, turn the VPN off.',
      'If the printer was moved to the new network too, open Settings, then LAN Only, on the printer\'s screen. Read the IP address. Type it under "Change the IP address" below and press Save.',
    ],
    works: WITHIN_2,
  },
  other_device: {
    printer: unreachable({ case: 'other_device', rejected_age_s: null, other_serial_end: '9C31', device: 'other' }),
    paragraphs: ['A different printer is at IP address 192.168.1.40. Its serial number ends in 9C31. PenguinSlicer is paired with the printer whose serial number ends in 4F2A. That printer was last connected at 2:15 pm.'],
    computer: null,
    steps: [
      'Find the printer whose serial number ends in 4F2A. A printer shows its serial number on its screen under Settings, then Device and Serial Number.',
      'On that printer\'s screen, open Settings, then LAN Only. Read the IP address.',
      'Type that IP address under "Change the IP address" below and press Save.',
      'If no printer here has a serial number ending in 4F2A, the paired printer is gone or its main board was replaced. Only then, press "Unpair this printer" below and pair the printer you have.',
    ],
    works: 'When it works, a line under the field says "The printer is connected at" and the new IP address.',
  },
  blocked_on_computer: {
    printer: unreachable({ case: 'blocked_on_computer', rejected_age_s: null }, { connector_os: 'macOS' }),
    paragraphs: ['macOS is blocking the printer connector from the local network. The printer was last connected at 2:15 pm.'],
    computer: 'The printer connector runs on a Mac. Alex Chen paired the printer on Dec 5.',
    steps: [
      'On this Mac, open System Settings, then Privacy & Security, then Local Network. Turn on the switch for the app that runs the printer connector. This is usually the terminal app.',
      'Restart the printer connector.',
    ],
    works: WITHIN_1,
  },
  printer_not_accepting: {
    printer: unreachable({ case: 'printer_not_accepting', rejected_age_s: null, device: 'printer', ping: 'answered', ping_ms: 3 }),
    paragraphs: ['The printer is on the network at IP address 192.168.1.40, but PenguinSlicer cannot connect to it. The printer was last connected at 2:15 pm.'],
    computer: null,
    steps: [
      'Look at the printer\'s screen. If it shows a firmware update or is still starting, wait until it finishes. Do not turn the printer off during an update.',
      WLAN,
      'Open Settings, then LAN Only. Turn on LAN Only Mode and Developer Mode if either is off.',
      'On the same page, read the IP address. If it is not 192.168.1.40, type it under "Change the IP address" below and press Save.',
      'If the printer is not printing and not updating, turn it off, wait 10 seconds and turn it on again.',
    ],
    works: WITHIN_2,
  },
  no_answer: {
    printer: unreachable({ rejected_age_s: null }),
    paragraphs: ['PenguinSlicer cannot connect to the printer. Nothing responds at its IP address, 192.168.1.40. The printer was last connected at 2:15 pm.'],
    computer: null,
    steps: NO_ANSWER_STEPS,
    works: WITHIN_2,
  },
  not_known: {
    printer: unreachable({ case: 'not_known', rejected_age_s: null }),
    paragraphs: ['PenguinSlicer cannot connect to the printer. The printer was last connected at 2:15 pm.'],
    computer: null,
    steps: NO_ANSWER_STEPS,
    works: WITHIN_2,
  },
};

test('each case shows the design\'s text and steps', () => {
  assert.deepEqual(Object.keys(EACH_CASE), CASES);
  for (const [name, { printer, ...expected }] of Object.entries(EACH_CASE)) {
    const v = view(printer);
    assert.equal(v.case, name);
    assert.deepEqual(said(v), expected, name);
  }
});

test('the steps that start or restart the printer connector link to the guide page, at its two places, and no other step links', () => {
  const links = (name) => view(EACH_CASE[name].printer).steps.map((s) => s.link);
  assert.deepEqual(links('connector_offline'), [null, { text: 'How to check and start the printer connector', href: `${GUIDE}#check-that-it-is-running` }]);
  assert.deepEqual(links('blocked_on_computer'), [null, { text: 'How to restart the printer connector', href: `${GUIDE}#restart-it` }]);
  for (const name of CASES.filter((c) => c !== 'connector_offline' && c !== 'blocked_on_computer')) {
    assert.ok(links(name).every((l) => l === null), name);
  }
});

test('each link to the documentation page resolves to a heading of the page the front server serves', () => {
  const served = readFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'front', 'src', 'penguin_front', 'docs_pages', 'run-the-printer-connector.html'), 'utf8');
  const hrefs = CASES.flatMap((name) => view(EACH_CASE[name].printer).steps.map((s) => s.link?.href).filter(Boolean));
  assert.ok(hrefs.length >= 2);
  for (const href of hrefs) {
    const [page, anchor] = href.split('#');
    assert.equal(page, GUIDE);
    assert.match(served, new RegExp(`<h[1-6] id="${anchor}">`), href);
  }
});

test('the access code\'s field is open from the start only when the printer rejected the access code', () => {
  for (const name of CASES) assert.equal(view(EACH_CASE[name].printer).open, name === 'access_code_rejected' ? 'access_code' : null, name);
});

test('the icon says Not connected in all nine cases, and a screen reader hears it with the case\'s first sentence', () => {
  const first = {
    connector_offline: 'The printer connector is offline.',
    access_code_rejected: 'The printer rejected the access code.',
    connected_no_status: 'PenguinSlicer connected to the printer, but the printer is not reporting what it is doing.',
    connector_computer_moved: 'The computer running the printer connector changed networks.',
    other_device: 'A different printer is at IP address 192.168.1.40.',
    blocked_on_computer: 'macOS is blocking the printer connector from the local network.',
    printer_not_accepting: 'The printer is on the network at IP address 192.168.1.40, but PenguinSlicer cannot connect to it.',
    no_answer: 'PenguinSlicer cannot connect to the printer.',
    not_known: 'PenguinSlicer cannot connect to the printer.',
  };
  for (const name of CASES) {
    const icon = iconOf(EACH_CASE[name].printer, { now: AT, answeredAt: AT, offsetMin: PT });
    assert.deepEqual([icon.key, icon.text], ['offline', 'Not connected'], name);
    assert.equal(icon.sentence, `PenguinSlicer is not connected to Bambu Lab H2S. ${first[name]}`, name);
  }
});

// ---- each value present and absent

test('the heading: the name, and the serial number\'s end and the IP address, each left out when it does not exist', () => {
  const d = (p) => detailsOf(p, { now: AT, answeredAt: AT, offsetMin: PT });
  assert.equal(d(NO_ANSWER).title, 'Bambu Lab H2S');
  assert.equal(d(NO_ANSWER).sub, 'Serial number ending in 4F2A · IP address 192.168.1.40');
  assert.equal(d({ ...NO_ANSWER, serial_end: null }).sub, 'IP address 192.168.1.40');
  assert.equal(d({ ...NO_ANSWER, address: null }).sub, 'Serial number ending in 4F2A');
  assert.equal(d({ ...NO_ANSWER, address: 'public' }).sub, 'Serial number ending in 4F2A · a public IP address');
  assert.equal(d({ ...NO_ANSWER, address: null, serial_end: null }).sub, null);
  // a front server of before: no line
  const old = { ...NO_ANSWER };
  for (const field of ['id', 'serial_end', 'address', 'address_source', 'connector_os', 'paired', 'outage', 'followed', 'connection_change']) delete old[field];
  assert.equal(d(old).sub, null);
});

test('the three last-connected sentences, and another day\'s "on"', () => {
  const first = (outage) => view(unreachable({ case: 'not_known', rejected_age_s: null, ...outage })).paragraphs[0];
  assert.equal(first({}), 'PenguinSlicer cannot connect to the printer. The printer was last connected at 2:15 pm.');
  assert.equal(first({ last_message_from: 'file' }), 'PenguinSlicer cannot connect to the printer. The printer was last connected at 2:15 pm.');
  assert.equal(first({ last_message_from: 'pair' }), 'PenguinSlicer cannot connect to the printer. The printer has not been connected since it was paired at 2:15 pm.');
  assert.equal(first({ lost_at_least: true }), 'PenguinSlicer cannot connect to the printer. The printer has been disconnected since at least 2:15 pm.');
  assert.equal(first({ lost_at: '2026-12-05T22:15:37Z' }), 'PenguinSlicer cannot connect to the printer. The printer was last connected on Sat 2:15 pm.');
  assert.equal(first({ lost_at: '2026-11-28T22:15:37Z' }), 'PenguinSlicer cannot connect to the printer. The printer was last connected on Nov 28, 2:15 pm.');
  assert.equal(first({ lost_at: null }), 'PenguinSlicer cannot connect to the printer.');
});

test('the forms of a time: the day\'s, a weekday within six days, else the month and day; US form, 12-hour clock', () => {
  const m = (iso) => moment(Date.parse(iso), { now: AT, offsetMin: PT });
  assert.deepEqual(m('2026-12-06T22:15:00Z'), { t: '2:15 pm', at: 'at 2:15 pm' });
  assert.deepEqual(m('2026-12-06T08:05:00Z'), { t: '12:05 am', at: 'at 12:05 am' });
  // 6:30 am UTC on the 7th is still the 6th in Pacific time
  assert.deepEqual(m('2026-12-07T06:30:00Z'), { t: '10:30 pm', at: 'at 10:30 pm' });
  assert.deepEqual(m('2026-11-30T22:15:00Z'), { t: 'Mon 2:15 pm', at: 'on Mon 2:15 pm' });
  assert.deepEqual(m('2026-11-29T22:15:00Z'), { t: 'Nov 29, 2:15 pm', at: 'on Nov 29, 2:15 pm' });
});

test('the line about the computer: its first sentence left out when the system is not known, its second when nobody paired', () => {
  const computer = (printer) => view({ ...EACH_CASE.connector_offline.printer, ...printer }).computer;
  assert.equal(computer({}), COMPUTER);
  assert.equal(computer({ connector_os: 'Linux' }), 'The printer connector runs on a Linux computer. Alex Chen paired the printer on Dec 5.');
  assert.equal(computer({ connector_os: 'FreeBSD' }), 'Alex Chen paired the printer on Dec 5.');
  assert.equal(computer({ connector_os: null }), 'Alex Chen paired the printer on Dec 5.');
  assert.equal(computer({ paired: null }), 'The printer connector runs on a Windows computer.');
  assert.equal(computer({ connector_os: null, paired: null }), null);
});

test('connector_offline with no time of the last sync: "for at least", counted on from the answer', () => {
  const p = { ...EACH_CASE.connector_offline.printer, silent_for_s: 720, silent_at_least: true };
  assert.equal(view(p).paragraphs[0], 'The printer connector is offline. PenguinSlicer has not heard from it for at least 12 minutes.');
  assert.equal(view(p, { now: AT + 60_000 }).paragraphs[0], 'The printer connector is offline. PenguinSlicer has not heard from it for at least 13 minutes.');
  assert.equal(view({ ...p, silent_for_s: null }).paragraphs[0], 'The printer connector is offline.');
});

test('the earlier rejection\'s sentence follows no_answer\'s only when the printer rejected the access code in the same outage', () => {
  const v = view(NO_ANSWER);
  assert.equal(v.paragraphs[1], 'Just before it stopped responding, at 2:16 pm, the printer rejected the access code. The access code may have changed. You can read it on the printer\'s screen (Settings, then LAN Only) and enter it under "Change the access code" below now.');
  assert.equal(view(unreachable({ rejected_age_s: null })).paragraphs.length, 1);
});

test('connector_computer_moved\'s second form: the same range of addresses and another router', () => {
  const v = view(unreachable({
    case: 'connector_computer_moved', rejected_age_s: null,
    computer: { address_now: '192.168.1.23', address_then: '192.168.1.23', same_network: true, same_router: false },
  }));
  assert.deepEqual(v.paragraphs, ['The computer running the printer connector looks to be on a different network than at 2:15 pm, when the printer was last connected.']);
});

test('other_device\'s second form, when only the hardware address differs', () => {
  const v = view(unreachable({ case: 'other_device', rejected_age_s: null, other_serial_end: null, device: 'other' }));
  assert.deepEqual(said(v), {
    paragraphs: ['A different device is now at IP address 192.168.1.40. The printer was last connected there at 2:15 pm.'],
    computer: null,
    steps: [
      'On the printer\'s screen, open Settings, then LAN Only. Read the IP address.',
      'If it is not 192.168.1.40, type it under "Change the IP address" below and press Save.',
      'If it is 192.168.1.40, two devices are using the same IP address. That is fixed on the network\'s router, by reserving an IP address for the printer.',
    ],
    works: WITHIN_2,
  });
});

test('printer_not_accepting\'s second form, when the printer\'s hardware address is not known', () => {
  for (const device of ['other', 'none', 'not_read', null]) {
    const v = view(unreachable({ case: 'printer_not_accepting', rejected_age_s: null, device }));
    assert.equal(v.paragraphs[0], 'A device responds at IP address 192.168.1.40, but PenguinSlicer cannot connect to it. It may be the printer or another device. The printer was last connected at 2:15 pm.', String(device));
  }
});

test('a case whose first sentence needs an IP address that is not known says not_known\'s, and leaves out a step that names it', () => {
  for (const name of ['other_device', 'printer_not_accepting', 'no_answer']) {
    const v = view({ ...EACH_CASE[name].printer, address: null });
    assert.equal(v.paragraphs[0], `PenguinSlicer cannot connect to the printer. ${LC}`, name);
    assert.deepEqual(v.steps.map((s) => s.text), [NO_ANSWER_STEPS[0], NO_ANSWER_STEPS[1], NO_ANSWER_STEPS[3]], name);
  }
  const moved = view({ ...EACH_CASE.connector_computer_moved.printer, address: null });
  assert.equal(moved.steps.length, 2);
});

test('each troubleshooting line is shown only when its value exists', () => {
  const lines = (outage, printer = {}) => view(unreachable(outage, printer)).trouble;
  const all = lines({});
  assert.deepEqual(all, [
    'Tries since 2:15 pm: 8. Last try at 2:20 pm: no response after 5 seconds.',
    'Port 8883: no response. Port 990: no response.',
    'Ping: no response.',
    'Device at 192.168.1.40: none.',
    'Computer running the printer connector: 192.168.1.23, the same network as at 2:15 pm.',
    'Searched 254 addresses at 2:18 pm. The printer was not found.',
    'IP address typed when the printer was paired.',
  ]);
  assert.equal(lines({ tries: null })[0], 'Last try at 2:20 pm: no response after 5 seconds.');
  assert.equal(lines({ last_try_age_s: null })[0], 'Tries since 2:15 pm: 8.');
  assert.ok(!lines({ tries: null, last_reason: null }).some((l) => l.startsWith('Tries') || l.startsWith('Last try')));
  assert.equal(lines({ ports: { status_port: 'open', file_port: 'refused' } })[1], 'Port 8883: open. Port 990: refused.');
  assert.equal(lines({ ports: { status_port: 'no_route', file_port: 'not_read' } })[1], 'Port 8883: no route to that address.');
  assert.ok(!lines({ ports: null }).some((l) => l.startsWith('Port')));
  assert.equal(lines({ ping: 'answered', ping_ms: 3 })[2], 'Ping: response in 3 ms.');
  for (const ping of ['not_read', null]) assert.ok(!lines({ ping }).some((l) => l.startsWith('Ping')), String(ping));
  assert.equal(lines({ device: 'printer' })[3], 'Device at 192.168.1.40: the printer.');
  assert.equal(lines({ device: 'other' })[3], 'Device at 192.168.1.40: another device.');
  for (const device of ['not_read', null]) assert.ok(!lines({ device }).some((l) => l.startsWith('Device')), String(device));
  assert.ok(!lines({ computer: { address_now: null, address_then: null, same_network: null, same_router: null } }).some((l) => l.startsWith('Computer')));
  assert.ok(lines({ computer: { address_now: '10.0.0.57', address_then: '192.168.1.23', same_network: false, same_router: false } })
    .includes('Computer running the printer connector: 10.0.0.57.'));
  assert.ok(!lines({ search: null }).some((l) => l.startsWith('Searched')));
  // a search that looked nowhere (a connector that reported one) says nothing
  assert.ok(!lines({ search: { age_s: 30, addresses: 0, found: false } }).some((l) => l.startsWith('Searched')));
  // the search's line only in the four cases that search
  for (const name of CASES) {
    const shown = view({ ...EACH_CASE[name].printer, outage: { ...EACH_CASE[name].printer.outage, search: NO_ANSWER.outage.search } }).trouble.some((l) => l.startsWith('Searched'));
    assert.equal(shown, ['no_answer', 'other_device', 'printer_not_accepting', 'connector_computer_moved'].includes(name), name);
  }
});

test('each reason of the last try, in the design\'s words', () => {
  const reasons = {
    timeout: 'no response after 5 seconds', refused: 'connection refused', no_route: 'no route to that address',
    access_code: 'the printer rejected the access code', tls: 'the secure connection failed',
    name: 'the name was not found on the network', other: 'the connection failed',
  };
  for (const [reason, words] of Object.entries(reasons)) {
    const first = view(unreachable({ last_reason: reason })).trouble[0];
    assert.equal(first, `Tries since 2:15 pm: 8. Last try at 2:20 pm: ${words}.`, reason);
  }
  assert.equal(view(unreachable({ last_try_took_s: 2 })).trouble[0], 'Tries since 2:15 pm: 8. Last try at 2:20 pm: no response after 2 seconds.');
});

test('how the IP address is known, in each of its four ways', () => {
  const known = (source) => view({ ...NO_ANSWER, address_source: source }).trouble.at(-1);
  assert.equal(known({ found_by: 'typed', age_s: null, by: null }), 'IP address typed when the printer was paired.');
  assert.equal(known({ found_by: 'discovered', age_s: null, by: null }), 'IP address found on the network.');
  // entered 20 s before 2:20:30 pm, found 4 min 30 s before
  assert.equal(known({ found_by: 'entered', age_s: 20, by: { name: 'Alex Chen', you: false } }), 'IP address entered here by Alex Chen at 2:20 pm.');
  assert.equal(known({ found_by: 'searched', age_s: 270, by: null }), 'IP address found by the search at 2:16 pm.');
  assert.ok(!view({ ...NO_ANSWER, address_source: null }).trouble.some((l) => l.startsWith('IP address')));
});

test('a public IP address is shown as "a public IP address", and a sentence never holds the word public alone', () => {
  const v = view({ ...NO_ANSWER, address: 'public' });
  assert.match(v.paragraphs[0], /Nothing responds at its IP address, a public IP address\./);
  assert.ok(!JSON.stringify(v).match(/\bpublic\b(?! IP address)/));
});

test('no step compares with a public IP address: the steps take their form without an IP address', () => {
  for (const name of Object.keys(EACH_CASE)) {
    const steps = view({ ...EACH_CASE[name].printer, address: 'public' }).steps.map((s) => s.text);
    assert.ok(!steps.some((s) => s.includes('a public IP address')), `${name}: ${steps.join(' | ')}`);
  }
});

// ---- the design's worked examples

test('the worked examples: example 1, the incident at 2:20 pm, line for line', () => {
  const d = detailsOf(NO_ANSWER, { now: AT, answeredAt: AT, offsetMin: PT });
  const v = view(NO_ANSWER);
  assert.equal(d.title, 'Bambu Lab H2S');
  assert.equal(d.sub, 'Serial number ending in 4F2A · IP address 192.168.1.40');
  assert.equal(iconOf(NO_ANSWER, { now: AT, offsetMin: PT }).text, 'Not connected');
  assert.deepEqual(v.paragraphs, [
    'PenguinSlicer cannot connect to the printer. Nothing responds at its IP address, 192.168.1.40. The printer was last connected at 2:15 pm.',
    'Just before it stopped responding, at 2:16 pm, the printer rejected the access code. The access code may have changed. You can read it on the printer\'s screen (Settings, then LAN Only) and enter it under "Change the access code" below now.',
  ]);
  assert.deepEqual(v.steps.map((s) => s.text), NO_ANSWER_STEPS);
  assert.equal(v.works, WITHIN_2);
  assert.deepEqual(d.trouble, {
    title: 'Troubleshooting details',
    lines: [
      'Tries since 2:15 pm: 8. Last try at 2:20 pm: no response after 5 seconds.',
      'Port 8883: no response. Port 990: no response.',
      'Ping: no response.',
      'Device at 192.168.1.40: none.',
      'Computer running the printer connector: 192.168.1.23, the same network as at 2:15 pm.',
      'Searched 254 addresses at 2:18 pm. The printer was not found.',
      'IP address typed when the printer was paired.',
    ],
  });
  // the rows in the design's order: the text, "What to do", the steps, how the user knows it worked
  const kinds = d.rows.map((r) => (r.heading ? 'heading' : r.steps ? 'steps' : 'note'));
  assert.deepEqual(kinds, ['note', 'note', 'heading', 'steps', 'note']);
  assert.equal(d.rows[2].heading, 'What to do');
});

test('the worked examples: example 2, the printer back on its network and rejecting the access code', () => {
  const p = unreachableFixture('printer-unreachable-access-code-rejected.json').printer;
  // the example's answer: 20 s after the last try at 10:02 pm
  const at = Date.parse('2026-12-07T06:02:20Z');
  const d = detailsOf(p, { now: at, answeredAt: at, offsetMin: PT });
  assert.equal(d.sub, 'Serial number ending in 4F2A · IP address 192.168.1.40');
  assert.deepEqual(d.rows.filter((r) => r.note).map((r) => r.note), [
    'The printer rejected the access code. The printer was last connected at 2:15 pm.',
    'When it works, a line under the field says "The printer accepted the new access code."',
  ]);
  assert.deepEqual(d.rows.find((r) => r.steps).steps.map((s) => s.text), [
    'On the printer\'s screen, open Settings, then LAN Only. Read the access code.',
    'Type it under "Change the access code" below and press Save.',
  ]);
  assert.equal(d.open, 'access_code');
  assert.deepEqual(d.trouble.lines, [
    'Tries since 2:15 pm: 229. Last try at 10:02 pm: the printer rejected the access code.',
    'Port 8883: open. Port 990: open.',
    'IP address typed when the printer was paired.',
  ]);
});

test('the worked examples: example 3, a printer paired and not connected since', () => {
  const v = view(unreachable({ last_message_from: 'pair', lost_at: '2026-12-05T22:15:00Z', rejected_age_s: null }));
  assert.equal(v.paragraphs[0], 'PenguinSlicer cannot connect to the printer. Nothing responds at its IP address, 192.168.1.40. The printer has not been connected since it was paired on Sat 2:15 pm.');
  assert.deepEqual(v.steps.map((s) => s.text), NO_ANSWER_STEPS);
});

test('the incident: the relay\'s printer objects of worked examples 1 and 2 give the design\'s texts', () => {
  // the case of each moment of the reference's table, appendix C, as the page shows it
  const at1416 = view(unreachable({ case: 'access_code_rejected', rejected_age_s: 0, tries: 6, last_reason: 'access_code' }), { now: Date.parse('2026-12-06T22:16:42Z'), answeredAt: Date.parse('2026-12-06T22:16:42Z') });
  assert.equal(at1416.paragraphs[0], 'The printer rejected the access code. The printer was last connected at 2:15 pm.');
  assert.equal(view(NO_ANSWER).paragraphs[0], 'PenguinSlicer cannot connect to the printer. Nothing responds at its IP address, 192.168.1.40. The printer was last connected at 2:15 pm.');
  const back = unreachableFixture('printer-unreachable-access-code-rejected.json').printer;
  assert.equal(caseView(back, { now: Date.parse('2026-12-07T06:02:20Z'), offsetMin: PT }).case, 'access_code_rejected');
});

// ---- the followed notice

test('the followed notice: in any state, for 24 hours after the connector followed the printer, then gone', () => {
  const p = unreachableFixture('printer-followed.json').printer;
  // 254 s before an answer at 2:20:30 pm
  const d = (now) => detailsOf(p, { now, answeredAt: AT, offsetMin: PT });
  assert.equal(d(AT).rows[0].note, 'The printer\'s IP address changed from 192.168.1.40 to 192.168.1.57 at 2:16 pm. PenguinSlicer found the printer by its serial number and reconnected.');
  assert.equal(d(AT).rows[1].note, 'Nothing is printing.');
  assert.equal(d(AT).sub, 'Serial number ending in 4F2A · IP address 192.168.1.57');
  const end = AT + (24 * 3600 - 254) * 1000;
  assert.match(d(end - 1).rows[0].note, /^The printer's IP address changed/);
  assert.equal(d(end).rows[0].note, 'Nothing is printing.');
  assert.equal(detailsOf({ ...p, followed: null }, { now: AT, offsetMin: PT }).rows[0].note, 'Nothing is printing.');
});

// ---- old and new versions together

test('a front server of before: unreachable is not_known with no time, and no troubleshooting line', () => {
  const old = { ...NO_ANSWER };
  for (const field of ['id', 'serial_end', 'address', 'address_source', 'connector_os', 'paired', 'outage', 'followed', 'connection_change']) delete old[field];
  const v = view(old);
  assert.equal(v.case, 'not_known');
  assert.deepEqual(v.paragraphs, ['PenguinSlicer cannot connect to the printer.']);
  assert.deepEqual(v.steps.map((s) => s.text), [NO_ANSWER_STEPS[0], NO_ANSWER_STEPS[1], NO_ANSWER_STEPS[3]]);
  assert.deepEqual(v.trouble, []);
  assert.equal(detailsOf(old, { now: AT, offsetMin: PT }).trouble, null);
});

test('a printer connector of before, through a relay of now: not_known with the time "at least"', () => {
  const p = unreachableFixture('printer-unreachable-not-known.json').printer;
  const v = view(p);
  assert.equal(v.case, 'not_known');
  assert.deepEqual(v.paragraphs, ['PenguinSlicer cannot connect to the printer. The printer has been disconnected since at least 2:19 pm.']);
});

test('an answer without an outage between two with one: the text does not flicker, until two answers in a row lack one', async () => {
  const clock = new FakeClock(AT);
  const server = new FakeFrontServer();
  const store = createStore();
  store.set({ group: 'g' });
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const status = createPrinterStatus({ api, clock, store });
  const old = { ...NO_ANSWER };
  for (const field of ['id', 'serial_end', 'address', 'address_source', 'connector_os', 'paired', 'outage', 'followed', 'connection_change']) delete old[field];
  const shownCase = () => caseView(store.get().printerStatus.printer, { now: clock.now(), offsetMin: PT });
  server.setPrinter({ printer: NO_ANSWER });
  status.start();
  await clock.advance(0);
  assert.equal(shownCase().case, 'no_answer');
  server.setPrinter({ printer: old });
  await status.refresh();
  assert.equal(shownCase().case, 'no_answer', 'one answer of before keeps the outage');
  assert.equal(store.get().printerStatus.printer.address, '192.168.1.40');
  assert.equal(store.get().printerStatus.printer.connection_change, undefined, 'a change is never carried over');
  server.setPrinter({ printer: NO_ANSWER });
  await status.refresh();
  server.setPrinter({ printer: old });
  await status.refresh();
  assert.equal(shownCase().case, 'no_answer');
  await status.refresh();
  assert.equal(shownCase().case, 'not_known', 'two in a row: what the answer says');
  // another state is never given an outage kept
  server.setPrinter({ printer: NO_ANSWER });
  await status.refresh();
  server.setPrinter({ printer: { ...old, state: 'free' } });
  await status.refresh();
  assert.equal(store.get().printerStatus.printer.outage, undefined);
});
