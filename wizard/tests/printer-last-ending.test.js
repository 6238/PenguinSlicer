// The last print's ending on each surface (the design of Mon 2026-12-07, "What each surface shows";
// wizard/README-details.md, "The last print's ending"): the printer-status icon's word, its badge
// and what a screen reader hears; the printer details' lines; and the Send step before a send. One
// row for each case of the design's table, each checking the three surfaces at once against the
// design's text, then the sentences of every ending, the honest time forms and the printer notice.
//
// The printer objects are the contract's examples (contracts/examples/wizard-front/), each
// answered at the time its `ended_age_s` gives, and read in Pacific time (480 minutes behind UTC), so that they read as the
// design writes them ("3:12 pm"). News and "seen" are tests/printer-news.test.js's.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { endingSentence, lastEndingOf, whenOf, whenWords } from '../src/last-ending.js';
import { NEWS_WINDOW_MS } from '../src/page-constants.js';
import { detailsOf, iconOf } from '../src/printer-model.js';
import { sendView } from '../src/sending.js';
import { printerExample } from './fakes/front_server.js';

const fixture = (name) => printerExample(name).printer;
// `printer-failed.json` is a front server of before's answer (tests/fakes/before/).
const asBuilt = fixture;
const PACIFIC = 480;
// The moment each example is answered: its end plus its age.
const answeredAtOf = (p) => (p.last_ending && p.last_ending.ended_at ? Date.parse(p.last_ending.ended_at) + p.last_ending.ended_age_s * 1000 : Date.parse('2026-12-07T23:22:40Z'));
const HOUR = 3_600_000;

const NEWS_FAILED = fixture('printer-free-news-failed.json');
const FAILED_ENDING = NEWS_FAILED.last_ending;

// The three surfaces as text: the icon's word, class, badge and sentence; the details' rows; the
// Send step's messages before a send (a printer notice's lines, the plate-clear line), and Send.
function surfaces(printer, { now = null, answeredAt = answeredAtOf(printer), seen = () => false, newsWindowMs = NEWS_WINDOW_MS, cardTells } = {}) {
  const at = { now: now ?? answeredAt, answeredAt, offsetMin: PACIFIC, newsWindowMs };
  const icon = iconOf(printer, { ...at, seen });
  const details = detailsOf(printer, at);
  const view = sendView({ offered: true, printer, answeredAt }, { ...at, filament: 'PETG', cardTells });
  const send = [];
  if (view.notice) send.push(view.notice.what, view.notice.todo, ...view.notice.more);
  if (view.clearLine) {
    const c = view.clearLine;
    const cut = c.rest.indexOf('. ');
    send.push(`${c.lead ? `${c.lead} ` : ''}${c.strong}${c.rest.slice(0, cut + 1)}`, c.rest.slice(cut + 2));
  }
  if (view.message) send.push(view.message.what);
  return {
    word: icon.text, key: icon.key, badge: icon.badge ? icon.badge.kind : null, heard: icon.sentence,
    details: rowsOf(details), detailsShown: details.shown, send, sendOff: view.sendOff, kind: view.kind, sendShown: view.shown,
  };
}
const rowsOf = (d) => d.rows.map((r) => r.ending ?? r.amber ?? r.note ?? r.late ?? (r.grid ? 'grid' : r.heading ?? (r.steps ? 'steps' : null))).filter(Boolean);
const PLATE_CLEAR = ['Check that the plate is clear and PETG is loaded.', 'Send starts the print at once.'];
const withEnding = (printer, ending) => ({ ...printer, last_ending: ending });

test('each case on the icon, the details and the Send step', () => {
  const free = { ...fixture('printer-free-notice.json'), printer_notice: null };
  const rows = [
    {
      name: 'Free, no last ending', printer: free,
      icon: ['Free', 'idle', null, 'Shop H2S is free'], details: ['Nothing is printing.'], send: PLATE_CLEAR,
    },
    {
      name: 'Free, news, another user\'s print', printer: NEWS_FAILED,
      icon: ['Free', 'idle', 'failed', 'Shop H2S is free. Alex Chen\'s print failed at 3:12 pm.'],
      details: ['Nothing is printing.', 'Alex Chen\'s print of 8 instances of Gusset Plate failed at 3:12 pm, at layer 51 of 74.',
        'The printer reports 0300-4001 and gives no description of it.', 'Check the plate before the next print.'],
      send: ['Alex Chen\'s print failed at 3:12 pm. Check that the plate is clear and PETG is loaded.', 'Send starts the print at once.'],
    },
    {
      name: 'Free, news, a print started at the printer', printer: fixture('printer-free-at-printer-news.json'),
      icon: ['Free', 'idle', 'failed', 'Shop H2S is free. A print someone started on the printer\'s screen failed at 3:12 pm.'],
      details: ['Nothing is printing.', 'A print someone started on the printer\'s screen failed at 3:12 pm.',
        'The printer reports 0300-4001 and gives no description of it.', 'Check the plate before the next print.'],
      send: ['A print someone started on the printer\'s screen failed at 3:12 pm. Check that the plate is clear and PETG is loaded.', 'Send starts the print at once.'],
    },
    {
      // the Send step's card of the last print is printing.js's (tests/printing.test.js): while
      // it tells this ending, the plate-clear line comes after it without the ending
      name: 'Free, news, the user\'s own print, its card drawn', printer: fixture('printer-free-news-finished-yours.json'),
      cardTells: (delivery) => delivery === fixture('printer-free-news-finished-yours.json').last_ending.delivery,
      icon: ['Free', 'idle', 'done', 'Shop H2S is free. Your print finished at 3:12 pm.'],
      details: ['Nothing is printing.', 'Your print of 8 instances of Gusset Plate finished at 3:12 pm.', 'Check the plate before the next print.'],
      send: PLATE_CLEAR,
    },
    {
      // no card tells it (a print no longer followed, then seen to end; the page's own print not
      // yet read; a card of another print): the plate-clear line is led by the ending
      name: 'Free, news, the user\'s own print, no card of it', printer: fixture('printer-free-news-finished-yours.json'),
      cardTells: (delivery) => delivery === 'j00000099',
      icon: ['Free', 'idle', 'done', 'Shop H2S is free. Your print finished at 3:12 pm.'],
      details: ['Nothing is printing.', 'Your print of 8 instances of Gusset Plate finished at 3:12 pm.', 'Check the plate before the next print.'],
      send: ['Your print finished at 3:12 pm. Check that the plate is clear and PETG is loaded.', 'Send starts the print at once.'],
    },
    {
      name: 'Free, in the window and seen by this user', printer: NEWS_FAILED, seen: (id) => id === 'j7c41a9e2',
      icon: ['Free', 'idle', null, 'Shop H2S is free'],
      details: ['Nothing is printing.', 'Alex Chen\'s print of 8 instances of Gusset Plate failed at 3:12 pm, at layer 51 of 74.',
        'The printer reports 0300-4001 and gives no description of it.', 'Check the plate before the next print.'],
      send: ['Alex Chen\'s print failed at 3:12 pm. Check that the plate is clear and PETG is loaded.', 'Send starts the print at once.'],
    },
    {
      // 12 hours after the end: the next day, so the time names its day
      name: 'Free, past the window', printer: NEWS_FAILED, now: answeredAtOf(NEWS_FAILED) - 600_000 + 12 * HOUR,
      icon: ['Free', 'idle', null, 'Shop H2S is free'],
      details: ['Nothing is printing.', 'Last print failed Mon 3:12 pm (Alex Chen).', 'The printer reports 0300-4001 and gives no description of it.'],
      send: PLATE_CLEAR,
    },
    {
      name: 'Free, a span', printer: fixture('printer-free-span.json'),
      icon: ['Free', 'idle', null, 'Shop H2S is free'],
      details: ['Nothing is printing.', 'Last print failed between Sat 6:30 pm and 9:00 am (started on the printer\'s screen).',
        'The printer reports 0300-4001 and gives no description of it.'],
      send: PLATE_CLEAR,
    },
    {
      name: 'Free, a bound', printer: fixture('printer-free-bound.json'),
      icon: ['Free', 'idle', null, 'Shop H2S is free'],
      details: ['Nothing is printing.', 'Last print finished before 9:00 am (Alex Chen).'],
      send: PLATE_CLEAR,
    },
    {
      name: 'Free, rule 3', printer: fixture('printer-free-printer-word.json'),
      icon: ['Free', 'idle', null, 'Shop H2S is free'],
      details: ['Nothing is printing.', 'The printer reports that its last print was stopped. PenguinSlicer does not know when.'],
      send: PLATE_CLEAR,
    },
    {
      name: 'A printer notice', printer: fixture('printer-free-notice.json'),
      icon: ['Free', 'idle', null, 'Shop H2S is free'],
      details: ['Nothing is printing.', 'The printer\'s screen shows a message for a person.',
        'The printer says: "Please pull the external filament from the extruder." (07FF-2000-0002-0004)',
        'Do what the printer\'s screen asks before you send a print.'],
      send: ['The printer\'s screen shows a message for a person.',
        'The printer says: "Please pull the external filament from the extruder." (07FF-2000-0002-0004)',
        'Do what the printer\'s screen asks before you send a print.', ...PLATE_CLEAR],
    },
    {
      name: 'A printer notice beside news', printer: withEnding(fixture('printer-free-notice.json'), FAILED_ENDING),
      icon: ['Free', 'idle', 'failed', 'Shop H2S is free. Alex Chen\'s print failed at 3:12 pm.'],
      details: ['Nothing is printing.', 'The printer\'s screen shows a message for a person.',
        'The printer says: "Please pull the external filament from the extruder." (07FF-2000-0002-0004)',
        'Do what the printer\'s screen asks before you send a print.',
        'Alex Chen\'s print of 8 instances of Gusset Plate failed at 3:12 pm, at layer 51 of 74.',
        'The printer reports 0300-4001 and gives no description of it.', 'Check the plate before the next print.'],
      send: ['The printer\'s screen shows a message for a person.',
        'The printer says: "Please pull the external filament from the extruder." (07FF-2000-0002-0004)',
        'Do what the printer\'s screen asks before you send a print.',
        'Alex Chen\'s print failed at 3:12 pm. Check that the plate is clear and PETG is loaded.', 'Send starts the print at once.'],
    },
    {
      name: 'A print no longer followed', printer: fixture('printer-free-not-followed.json'),
      icon: ['Free', 'idle', null, 'Shop H2S is free'],
      details: ['Nothing is printing.', 'PenguinSlicer stopped following Alex Chen\'s print at 11:40 am. PenguinSlicer does not know how it ended.'],
      send: PLATE_CLEAR,
    },
  ];
  for (const row of rows) {
    const s = surfaces(row.printer, { now: row.now, seen: row.seen, cardTells: row.cardTells });
    assert.deepEqual([s.word, s.key, s.badge, s.heard], row.icon, `${row.name}: the icon`);
    assert.deepEqual(s.details, row.details, `${row.name}: the details`);
    assert.deepEqual(s.send, row.send, `${row.name}: the Send step`);
    assert.equal(s.sendOff, false, `${row.name}: Send on`);
  }
});

test('each case on the icon, the details and the Send step: a print going shows the print, no badge and no line of the ending', () => {
  for (const name of ['printer-printing-anothers.json', 'printer-printing-yours.json', 'printer-sending.json', 'printer-waiting-for-person.json']) {
    const going = withEnding(asBuilt(name), FAILED_ENDING);
    const s = surfaces(going, { answeredAt: answeredAtOf(NEWS_FAILED) });
    assert.equal(s.badge, null, name);
    assert.ok(!s.heard.includes('Alex Chen\'s print failed'), name);
    assert.ok(!s.details.some((t) => t.includes('3:12 pm')), name);
    assert.deepEqual(s.details, rowsOf(detailsOf(asBuilt(name), { now: answeredAtOf(NEWS_FAILED), offsetMin: PACIFIC })), name);
    assert.ok(['busy', 'mine'].includes(s.kind), name);
  }
});

test('each case on the icon, the details and the Send step: Not connected keeps its own text, then the ending\'s lines in the details, and the badge', () => {
  for (const name of ['printer-unreachable-no-answer.json', 'printer-offline-outage.json']) {
    const before = asBuilt(name);
    const at = answeredAtOf(NEWS_FAILED);
    const plain = surfaces(before, { answeredAt: at });
    const s = surfaces(withEnding(before, FAILED_ENDING), { answeredAt: at });
    assert.equal(s.word, 'Not connected', name);
    assert.equal(s.badge, 'failed', name);
    assert.equal(s.heard, `${plain.heard} Alex Chen's print failed at 3:12 pm.`, name);
    assert.deepEqual(s.details, [...plain.details, 'Alex Chen\'s print of 8 instances of Gusset Plate failed at 3:12 pm, at layer 51 of 74.',
      'The printer reports 0300-4001 and gives no description of it.', 'Check the plate before the next print.'], name);
    // the Send step is that design's text alone, Send off as it was
    assert.deepEqual(s.send, plain.send, name);
    assert.equal(s.sendOff, true, name);
  }
});

test('the icon never reads Failed', () => {
  const printers = [
    ...['printer-free-news-failed.json', 'printer-free-at-printer-news.json', 'printer-free-span.json', 'printer-free-printer-word.json',
      'printer-free-stopped-from-page.json', 'printer-free-bound.json', 'printer-free-notice.json', 'printer-free-not-followed.json'].map(fixture),
    // a front server of before the last ending still sends `failed`
    asBuilt('printer-failed.json'), { ...asBuilt('printer-failed.json'), last_print: null },
  ];
  for (const p of printers) {
    for (const now of [answeredAtOf(p), answeredAtOf(p) + 13 * HOUR]) {
      const icon = iconOf(p, { now, answeredAt: answeredAtOf(p), offsetMin: PACIFIC });
      assert.equal(icon.text, 'Free');
      assert.equal(icon.key, 'idle');
      assert.ok(!/\bFailed\b/.test(icon.sentence));
    }
  }
});

test('a failed or stopped last print leaves Send on', () => {
  const failedNow = asBuilt('printer-failed.json');
  for (const p of [NEWS_FAILED, fixture('printer-free-stopped-from-page.json'), fixture('printer-free-printer-word.json'), failedNow,
    fixture('printer-free-span.json'), fixture('printer-free-notice.json')]) {
    const s = surfaces(p);
    assert.equal(s.kind, 'ready');
    assert.equal(s.sendOff, false);
  }
});

test('a fresh ending on the icon and on the Send step', () => {
  const s = surfaces(NEWS_FAILED);
  assert.equal(s.badge, 'failed');
  assert.match(s.send[0], /^Alex Chen's print failed at 3:12 pm\. Check that the plate is clear/);
  // both name the same ending for "seen"
  assert.deepEqual(s.detailsShown, { id: 'j7c41a9e2', ended: 'failed' });
  assert.deepEqual(s.sendShown, { id: 'j7c41a9e2', ended: 'failed' });
  // the badge's three kinds: red "!" for a failure, green tick for a finish, grey square for a stop
  assert.equal(surfaces(fixture('printer-free-news-finished-yours.json')).badge, 'done');
  assert.equal(surfaces(fixture('printer-free-stopped-from-page.json')).badge, 'stopped');
});

test('old news in the printer details only', () => {
  const at = answeredAtOf(NEWS_FAILED);
  for (const now of [at - 600_000 + NEWS_WINDOW_MS, at + 2 * NEWS_WINDOW_MS]) {
    const s = surfaces(NEWS_FAILED, { now, answeredAt: at });
    assert.equal(s.badge, null);
    assert.equal(s.heard, 'Shop H2S is free');
    assert.deepEqual(s.send, PLATE_CLEAR);
    assert.equal(s.sendShown, null);
    assert.equal(s.detailsShown, null);
    assert.ok(s.details.some((t) => t.startsWith('Last print failed ')), 'the grey line stays in the details');
  }
});

test('exact, span and bound', () => {
  const at = Date.parse('2026-12-07T23:22:40Z');
  const words = (e, { now = at, bare = false } = {}) => whenWords(whenOf(e, { answeredAt: at }), { now, offsetMin: PACIFIC, bare });
  const end = { ...FAILED_ENDING, ended_at: '2026-12-07T23:12:40Z', ended_age_s: 600 };
  // exact: at most 40 seconds between the last news of the print going and the end read
  assert.equal(whenOf({ ...end, ended_after: '2026-12-07T23:12:00Z' }, { answeredAt: at }).kind, 'exact');
  assert.equal(whenOf({ ...end, ended_after: '2026-12-07T23:11:59Z' }, { answeredAt: at }).kind, 'span');
  assert.equal(words(end), 'at 3:12 pm');
  assert.equal(words(end, { bare: true }), '3:12 pm');
  // the same moment read the next day, and a week on: its day, then its date
  assert.equal(words(end, { now: at + 12 * HOUR }), 'on Mon 3:12 pm');
  assert.equal(words(end, { now: at + 12 * HOUR, bare: true }), 'Mon 3:12 pm');
  assert.equal(words(end, { now: at + 8 * 24 * HOUR, bare: true }), 'Dec 7, 3:12 pm');
  // a span: between the last news of the print going and the end read
  assert.equal(words({ ...end, ended_after: '2026-12-06T02:30:05Z' }), 'between Sat 6:30 pm and 3:12 pm');
  // a bound: the last news of the print going not known
  assert.equal(words({ ...end, ended_after: null }), 'before 3:12 pm');
  // the printer's word alone has no time
  assert.equal(whenOf(fixture('printer-free-printer-word.json').last_ending, { answeredAt: at }).kind, 'unknown');
  // the sentences in each form
  const sentence = (e) => endingSentence(e, whenOf(e, { answeredAt: at }), { now: at, offsetMin: PACIFIC });
  assert.equal(sentence({ ...end, ended_after: '2026-12-06T02:30:05Z' }), 'Alex Chen\'s print failed between Sat 6:30 pm and 3:12 pm.');
  assert.equal(sentence({ ...end, ended_after: null }), 'Alex Chen\'s print failed before 3:12 pm.');
});

test('the ending\'s sentences: failed, finished and every stop, the plate and the layer in the details only', () => {
  const at = answeredAtOf(NEWS_FAILED);
  const say = (fields, plate = false) => {
    const e = { ...FAILED_ENDING, ...fields };
    return endingSentence(e, whenOf(e, { answeredAt: at }), { now: at, offsetMin: PACIFIC, plate });
  };
  assert.equal(say({}), 'Alex Chen\'s print failed at 3:12 pm.');
  assert.equal(say({}, true), 'Alex Chen\'s print of 8 instances of Gusset Plate failed at 3:12 pm, at layer 51 of 74.');
  assert.equal(say({ layer: null }, true), 'Alex Chen\'s print of 8 instances of Gusset Plate failed at 3:12 pm.');
  assert.equal(say({ sender: { name: 'Alex Chen', you: true } }), 'Your print failed at 3:12 pm.');
  assert.equal(say({ ended: 'done', printer_fault: null }), 'Alex Chen\'s print finished at 3:12 pm.');
  const stop = (stopped_by, sender = FAILED_ENDING.sender) => say({ ended: 'stopped', printer_fault: null, stopped_by, sender });
  assert.equal(stop({ kind: 'user', name: 'Sam Rivera', you: false }), 'Sam Rivera stopped Alex Chen\'s print at 3:12 pm.');
  assert.equal(stop({ kind: 'user', name: 'Sam Rivera', you: true }), 'You stopped Alex Chen\'s print at 3:12 pm.');
  assert.equal(stop({ kind: 'user', name: 'Alex Chen', you: true }, { name: 'Alex Chen', you: true }), 'You stopped your print at 3:12 pm.');
  assert.equal(stop({ kind: 'user', name: 'Sam Rivera', you: false }, { name: 'Alex Chen', you: true }), 'Sam Rivera stopped your print at 3:12 pm.');
  assert.equal(stop({ kind: 'printer' }), 'Someone stopped Alex Chen\'s print on the printer\'s screen at 3:12 pm.');
  assert.equal(stop(null), 'Someone stopped Alex Chen\'s print at 3:12 pm.');
  assert.equal(stop(null, { name: 'Alex Chen', you: true }), 'Someone stopped your print at 3:12 pm.');
  // the contract's example of a stop from the page, read from fail_reason after a restart
  const fromPage = fixture('printer-free-stopped-from-page.json');
  assert.equal(surfaces(fromPage).details[1], 'Sam Rivera stopped Alex Chen\'s print of 8 instances of Gusset Plate at 3:12 pm.');
});

test('a print started on the printer\'s screen', () => {
  const e0 = fixture('printer-free-at-printer-news.json').last_ending;
  const at = answeredAtOf(fixture('printer-free-at-printer-news.json'));
  const say = (fields) => {
    const e = { ...e0, ...fields };
    return endingSentence(e, whenOf(e, { answeredAt: at }), { now: at, offsetMin: PACIFIC, plate: true });
  };
  assert.equal(say({}), 'A print someone started on the printer\'s screen failed at 3:12 pm.');
  assert.equal(say({ ended: 'done', printer_fault: null }), 'A print someone started on the printer\'s screen finished at 3:12 pm.');
  const stop = (stopped_by) => say({ ended: 'stopped', printer_fault: null, stopped_by });
  assert.equal(stop({ kind: 'user', name: 'Sam Rivera', you: false }), 'Sam Rivera stopped a print at 3:12 pm. Someone had started it on the printer\'s screen.');
  assert.equal(stop({ kind: 'user', name: 'Sam Rivera', you: true }), 'You stopped a print at 3:12 pm. Someone had started it on the printer\'s screen.');
  assert.equal(stop({ kind: 'printer' }), 'Someone stopped a print on the printer\'s screen at 3:12 pm.');
  assert.equal(stop(null), 'Someone stopped a print at 3:12 pm. Someone had started it on the printer\'s screen.');
  // the grey line names it so
  const s = surfaces(fixture('printer-free-at-printer-news.json'), { now: at + NEWS_WINDOW_MS });
  assert.equal(s.details[1], 'Last print failed Mon 3:12 pm (started on the printer\'s screen).');
});

test('what failed: the printer\'s sentence, its code alone, or no reason; our note under it; amber while news, grey after', () => {
  const at = answeredAtOf(NEWS_FAILED);
  const said = { ...FAILED_ENDING, printer_fault: { code: '0300-4001', message: 'The nozzle is clogged.', kind: 'print_error', hint: 'Check the nozzle.' } };
  const rows = (e, now = at) => detailsOf(withEnding(NEWS_FAILED, e), { now, answeredAt: at, offsetMin: PACIFIC }).rows;
  assert.deepEqual(rows(said).slice(2, 4), [{ amber: 'The printer says: "The nozzle is clogged." (0300-4001)' }, { note: 'PenguinSlicer\'s note: Check the nozzle.' }]);
  assert.deepEqual(rows({ ...FAILED_ENDING, printer_fault: null })[2], { amber: 'The printer gave no reason.' });
  assert.deepEqual(rows(said, at + NEWS_WINDOW_MS).slice(2, 4), [{ note: 'The printer says: "The nozzle is clogged." (0300-4001)' }, { note: 'PenguinSlicer\'s note: Check the nozzle.' }]);
  // a finish or a stop has none
  assert.equal(rows({ ...FAILED_ENDING, ended: 'done', printer_fault: null }).length, 3);
  // the printer's word alone: a failure, with what failed in grey
  const word = { ...fixture('printer-free-printer-word.json').last_ending, ended: 'failed', printer_fault: { code: '0300-4001', message: null, kind: 'print_error' } };
  assert.deepEqual(rows(word).map((r) => r.note), ['Nothing is printing.', 'The printer reports that its last print did not finish. PenguinSlicer does not know when it ended.',
    'The printer reports 0300-4001 and gives no description of it.']);
  // the printer's word alone of a finish is no last ending
  assert.deepEqual(rows({ ...word, ended: 'done', printer_fault: null }).map((r) => r.note), ['Nothing is printing.']);
});

test('the notice: a caution with Send on', () => {
  const notice = fixture('printer-free-notice.json');
  const s = surfaces(notice);
  assert.equal(s.word, 'Free');
  assert.equal(s.kind, 'ready');
  assert.equal(s.sendOff, false);
  const view = sendView({ offered: true, printer: notice, answeredAt: 0 }, { now: 0, filament: 'PETG' });
  assert.equal(view.notice.kind, 'warn');
  // the details' notice lines are amber
  const d = detailsOf(notice, { now: 0, offsetMin: PACIFIC });
  assert.deepEqual(d.rows.filter((r) => r.amber).length, 3);
  // a code with no message reads as "what failed" does; our hint under it
  const bare = { ...notice, printer_notice: { code: '07FF-2000-0002-0004', message: null, kind: 'health', hint: 'Pull the filament out.' } };
  assert.deepEqual(rowsOf(detailsOf(bare, { now: 0, offsetMin: PACIFIC })).slice(1), ['The printer\'s screen shows a message for a person.',
    'The printer reports 07FF-2000-0002-0004 and gives no description of it.', 'PenguinSlicer\'s note: Pull the filament out.',
    'Do what the printer\'s screen asks before you send a print.']);
  // only while the printer is free: never beside a print
  const printing = { ...asBuilt('printer-printing-yours.json'), printer_notice: notice.printer_notice };
  assert.ok(!rowsOf(detailsOf(printing, { now: 0, offsetMin: PACIFIC })).some((t) => t.includes('message for a person')));
});

test('a print no longer followed: until the next print, "your" for the user\'s own, and after 24 hours without news', () => {
  const p = fixture('printer-free-not-followed.json');
  const mine = withEnding(p, { ...p.last_ending, sender: { name: 'Alex Chen', you: true } });
  assert.equal(surfaces(mine).details[1], 'PenguinSlicer stopped following your print at 11:40 am. PenguinSlicer does not know how it ended.');
  const gaveUp = withEnding(p, { ...p.last_ending, ended: 'given_up' });
  assert.equal(surfaces(gaveUp).details[1], 'PenguinSlicer stopped following Alex Chen\'s print after 24 hours without news. PenguinSlicer does not know how it ended.');
  // never news, at any age; gone under the next print's rows
  assert.equal(surfaces(p).badge, null);
  const next = withEnding(asBuilt('printer-printing-anothers.json'), p.last_ending);
  assert.ok(!surfaces(next).details.some((t) => t.includes('stopped following')));
});

test('a last ending of an earlier pairing is left out', () => {
  const at = answeredAtOf(NEWS_FAILED);
  const end = at - 600_000;
  const d = (unpairedAt) => rowsOf(detailsOf(NEWS_FAILED, { now: at, answeredAt: at, offsetMin: PACIFIC, unpairedAt }));
  assert.deepEqual(d(end), ['Nothing is printing.'], 'ended at the very moment the page saw no printer paired');
  assert.equal(d(end - 1).length, 4);
  assert.equal(iconOf(NEWS_FAILED, { now: at, answeredAt: at, unpairedAt: end }).badge, null);
});

test('a last ending the page cannot read shows no line and never greys the icon', () => {
  const bad = [
    'nonsense', { ended: 3 }, { ...FAILED_ENDING, ended_at: 'yesterday' }, { ...FAILED_ENDING, ended_age_s: -5 },
    { ...FAILED_ENDING, sender: null }, { ...FAILED_ENDING, layer: 'fifty' }, { ...FAILED_ENDING, id: 7 },
  ];
  for (const e of bad) {
    const p = withEnding(NEWS_FAILED, e);
    assert.equal(lastEndingOf(p), null, JSON.stringify(e));
    const s = surfaces(p);
    assert.deepEqual([s.word, s.badge], ['Free', null]);
    assert.deepEqual(s.details, ['Nothing is printing.']);
  }
  // a hostile name and description are kept as text, never markup: the sentence is a string the
  // panel sets as text
  const hostile = withEnding(NEWS_FAILED, { ...FAILED_ENDING, sender: { name: '<img src=x onerror=alert(1)>', you: false }, description: '<b>x</b>' });
  assert.equal(surfaces(hostile).details[1], '<img src=x onerror=alert(1)>\'s print of <b>x</b> failed at 3:12 pm, at layer 51 of 74.');
});
