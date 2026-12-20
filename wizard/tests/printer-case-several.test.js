// A printer of a printers list that cannot be connected to (several printers): the tenth case,
// connector_needs_restart, from the relay's example (docs/specs/2026-12-15-several-printers-design-details.md,
// "The outage case connector_needs_restart"), on the printer details and the Send step; and the
// steps of every case pointing to the printer's screen in the configuration's Printers section,
// where the access code and the IP address are changed and a printer removed, never to a field
// below the printer details, which a printers list does not draw (the stage 2 review's F2 and F3).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { CASES, caseView, outageOf, sendLines } from '../src/outage-model.js';
import { unreachableFixture } from './fakes/printer.js';

const HERE = dirname(fileURLToPath(import.meta.url));
const EXAMPLES = join(HERE, '..', '..', 'contracts', 'examples', 'wizard-front');
const PT = 480;
const AT = Date.parse('2026-12-06T22:20:30Z');
const GUIDE = 'https://penguinslicer.popcornpenguins.com/guides/printer-connector';
const example = (name) => JSON.parse(readFileSync(join(EXAMPLES, name), 'utf8'));
const NEEDS_RESTART = example('printers-needs-restart.json').printers[0];
const LISTED = { name: 'Shop H2S', printer_connector: { id: 'd3f8a61c09b27e450', name: 'Workshop laptop' } };
const view = (printer) => caseView(printer, { now: AT, offsetMin: PT });

test('a printer whose printer connector needs a restart reads so, not offline, with the one step to the guide', () => {
  assert.equal(outageOf(NEEDS_RESTART).case, 'connector_needs_restart');
  assert.equal(outageOf({ ...NEEDS_RESTART, state: 'unreachable' }).case, 'connector_needs_restart');
  assert.ok(!CASES.includes('connector_needs_restart'));     // the design's nine, and this tenth
  const v = view(NEEDS_RESTART);
  assert.equal(v.case, 'connector_needs_restart');
  assert.equal(v.first, "The printer connector Alex Chen's Windows computer needs a restart to take PenguinSlicer's update.");
  assert.deepEqual(v.paragraphs, [
    v.first,
    'It keeps its pairing and its printers. Until it restarts, PenguinSlicer cannot send to Bambu Lab H2S or show its state.',
  ]);
  assert.deepEqual(v.steps, [{
    text: "At the computer running the printer connector Alex Chen's Windows computer, restart it.",
    link: { text: 'How to restart the printer connector', href: `${GUIDE}#after-the-update-getting-your-printer-back` },
  }]);
  assert.equal(v.works, "When it works, the printer's status appears here within 1 minute.");
  assert.equal(v.computer, 'The printer connector runs on a Windows computer. Alex Chen paired the printer on Nov 28.');
  assert.ok(!v.paragraphs.join(' ').includes('offline'));
  const lines = sendLines(v, { now: AT, offsetMin: PT });
  assert.equal(lines.what, v.first);
  assert.equal(lines.todo, 'Send is off until the printer connector is restarted on its computer.');
});

test('a printer of before the list, offline, still reads its printer connector offline', () => {
  const offline = unreachableFixture('printer-offline-outage.json').printer;
  assert.equal(view(offline).case, 'connector_offline');
  assert.equal(view({ ...offline, outage: { ...offline.outage, case: 'no_answer' } }).case, 'connector_offline');
});

test('a listed printer whose access code was rejected is sent to its screen in the Printers section, no field opening', () => {
  const rejected = { ...unreachableFixture('printer-unreachable-access-code-rejected.json').printer, ...LISTED };
  const v = view(rejected);
  assert.deepEqual(v.steps.map((s) => s.text), [
    "On the printer's screen, open Settings, then LAN Only. Read the access code.",
    "Enter it in the configuration's Printers section: open it with the gear and choose Shop H2S. Press Change beside the access code, type it and press Save.",
  ]);
  assert.equal(v.works, 'When it works, a line beside the access code on that screen says that Shop H2S accepted the new access code.');
  assert.equal(v.open, null);
  // the same printer of a front server of before keeps the field below the details
  const before = view(unreachableFixture('printer-unreachable-access-code-rejected.json').printer);
  assert.equal(before.open, 'access_code');
  assert.ok(before.steps[1].text.includes('"Change the access code" below'));
});

test('no case of a listed printer points below the printer details', () => {
  const base = unreachableFixture('printer-unreachable-no-answer.json').printer;
  const outage = base.outage;
  const variants = [
    { case: 'access_code_rejected' },
    { case: 'no_answer', rejected_age_s: 120 },
    { case: 'connector_computer_moved', computer: { address_then: '192.168.1.20', address_now: '10.0.0.5', same_network: false } },
    { case: 'other_device', other_serial_end: '9C31' },
    { case: 'other_device', other_serial_end: null },
    { case: 'printer_not_accepting', device: 'printer' },
    { case: 'not_known' },
  ];
  for (const change of variants) {
    const v = view({ ...base, ...LISTED, outage: { ...outage, ...change } });
    const said = [...v.paragraphs, ...v.steps.map((s) => s.text), v.works].join(' ');
    assert.ok(!/\bbelow\b|"Change the|Unpair this printer/.test(said), `${change.case}: ${said}`);
    assert.equal(v.open, null, change.case);
  }
  const other = view({ ...base, ...LISTED, outage: { ...outage, case: 'other_device', other_serial_end: '9C31' } });
  assert.equal(other.works, 'When it works, a line beside the IP address on that screen says that Shop H2S is connected at the new IP address.');
  assert.match(other.steps[3].text, /remove Shop H2S in the configuration's Printers section, which the gear opens, and add the printer you have\.$/);
});
