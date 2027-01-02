// "with Claude" after a user's name wherever the wizard says who sent, stopped, answered or saved
// (docs/specs/2027-01-01-claude-prints-design.md, "What others see"), from `via` beside the name
// (contracts/wizard-front-server.md, "What was asked through Claude"). One row for each place; what
// each says without `via` is its own test's.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { historyView } from '../src/config/history/history-model.js';
import { removeConnectorQuestion, removePrinterQuestion, stateWord } from '../src/config/printers/printers-model.js';
import { endingRows, endingSentence, whenOf } from '../src/last-ending.js';
import { warningParts } from '../src/pause-warning.js';
import { detailsOf } from '../src/printer-model.js';
import { rowOf } from '../src/printer-rows.js';
import { currentCard } from '../src/printing.js';
import { printerRowsOf } from '../src/several-printers.js';
import { LIST } from './printers-fixtures.js';
import { BED, file, setUp } from './print-card-fixtures.js';

const PT = 480;
const PRINTING = file('printer-printing-claude.json').printer;
const BY_SAM = { ...PRINTING, current: { ...PRINTING.current, sender: { name: 'Sam Rivera', you: false, via: 'claude' } } };
const AT = Date.parse('2026-11-28T18:30:00Z');
const ENDED = file('printer-free-news-failed.json').printer;
const ENDED_AT = Date.parse(ENDED.last_ending.ended_at) + ENDED.last_ending.ended_age_s * 1000;
const YOU = { name: 'Alex Chen', you: true, via: 'claude' };
const SAM = { name: 'Sam Rivera', you: false, via: 'claude' };
const stoppedBy = (who) => ({ kind: 'user', ...who });

const gridOf = (details) => details.rows.flatMap((r) => r.grid ?? []);

test('who sent the print going: the printer details, the rows of several printers, the card and the menus', () => {
  const at = { now: AT, answeredAt: AT, offsetMin: PT };
  assert.deepEqual(gridOf(detailsOf(PRINTING, at))[0], ['Sent by', 'Alex Chen (you) with Claude']);
  const catalog = [{ name: 'H2S', model: PRINTING.model ?? 'Bambu Lab H2S', nozzle_diameter_mm: 0.6, nozzle_flow: 'high_flow', offered: true }];
  const [listed] = printerRowsOf([{ ...BY_SAM, model: 'Bambu Lab H2S', nozzles: [], printer_connector: null }], catalog, at);
  assert.ok(listed.line.startsWith('Sam Rivera with Claude'), listed.line);
  assert.equal(currentCard(PRINTING, at).file, '8 instances of Gusset Plate, sent by you with Claude');
  const shopP1S = LIST.printers.find((p) => p.current && p.current.sender);
  assert.equal(stateWord({ ...shopP1S, current: { ...shopP1S.current, sender: SAM } }, at), 'Printing 61%, Sam Rivera with Claude');
  assert.match(rowOf({ printer: { ...shopP1S, current: { ...shopP1S.current, sender: SAM } } }).line, /Sam Rivera with Claude/);
});

test('whose print a question is about: stopping it, and removing its printer or printer connector', () => {
  const at = { now: AT, answeredAt: AT, offsetMin: PT };
  assert.equal(currentCard(PRINTING, at).printStop.question, 'Stop the print of 8 instances of Gusset Plate you sent with Claude? This cannot be undone.');
  assert.equal(currentCard(BY_SAM, at).printStop.question, 'Stop the print of 8 instances of Gusset Plate Sam Rivera sent with Claude? This cannot be undone.');
  assert.equal(removePrinterQuestion(BY_SAM, 'Makers').line, 'The print Sam Rivera sent to it with Claude keeps printing, but PenguinSlicer stops following it.');
  assert.equal(removeConnectorQuestion({ name: 'Shop' }, [BY_SAM]).line, 'The print Sam Rivera sent to Shop H2S with Claude keeps printing, but PenguinSlicer stops following it.');
});

test('how a print ended: whose it was and who stopped it', () => {
  const sentence = (ending) => {
    const e = { ...ENDED.last_ending, ...ending };
    return endingSentence(e, whenOf(e, { answeredAt: ENDED_AT }), { now: ENDED_AT, offsetMin: PT });
  };
  const sender = { name: 'Sam Rivera', you: false };
  assert.match(sentence({ sender: SAM }), /^The print Sam Rivera sent with Claude failed at /);
  assert.match(sentence({ sender: YOU }), /^The print you sent with Claude failed at /);
  assert.match(sentence({ sender, ended: 'stopped', stopped_by: stoppedBy(YOU) }), /^You, with Claude, stopped Sam Rivera's print at /);
  assert.match(sentence({ sender, ended: 'stopped', stopped_by: stoppedBy(SAM) }), /^Sam Rivera, with Claude, stopped Sam Rivera's print at /);
  assert.match(sentence({ from_penguinslicer: false, sender: null, ended: 'stopped', stopped_by: stoppedBy(SAM) }), /^Sam Rivera, with Claude, stopped a print at /);
  // the grey line of old news
  const printer = { ...ENDED, last_ending: { ...ENDED.last_ending, sender: SAM } };
  const { rows } = endingRows(printer, { now: ENDED_AT, answeredAt: ENDED_AT, offsetMin: PT, newsWindowMs: 0, unpairedAt: null });
  assert.match(rows[0].note, /^Last print failed .* \(Sam Rivera with Claude\)\.$/);
});

test('the card of the user\'s own last print: sent with Claude, and stopped by somebody with Claude', async () => {
  const free = file('printer-free.json').printer;
  const last = (ended, more = {}) => ({
    printer: { ...free, last_print: { ...free.last_print, sender: YOU, ended, ...more } },
  });
  const outcomeOf = async (body) => {
    const t = await setUp(null);
    body.printer.last_print.ended_at = new Date(t.clock.now() - 60_000).toISOString();
    t.server.setPrinter(body);
    await t.printerStatus.refresh();
    await t.clock.advance(0);
    return t.printing.model();
  };
  assert.match((await outcomeOf(last('done'))).note, /^The print you sent with Claude finished at /);
  assert.equal((await outcomeOf(last('stopped', { stopped_by: stoppedBy(SAM) }))).outcome.head, 'Stopped by Sam Rivera with Claude');
  const mine = await outcomeOf(last('stopped', { stopped_by: stoppedBy(YOU) }));
  assert.equal(mine.outcome.head, 'Stopped by you with Claude');
  assert.match(mine.note, /^Stopped by you with Claude at /);
});

test('who answered the printer\'s warning', () => {
  const { current } = file(BED).printer;
  const answeredBy = (by) => {
    const pause_warning = { ...current.pause_warning, answer: { answer: 'try_again', state: 'asked', by, error: null } };
    return warningParts({ ...current, pause_warning }, { busy: null, limited: false, refusal: null }).lines.at(-1);
  };
  assert.equal(answeredBy(SAM), 'Sam Rivera, with Claude, pressed Try again. Waiting for the printer.');
  assert.equal(answeredBy(YOU), 'You, with Claude, pressed Try again. Waiting for the printer.');
});

test('who saved, in the History', () => {
  const view = historyView(file('configuration-history-claude.json'), { groupId: '6238', nowMs: Date.parse('2026-12-16T23:00:00Z'), offsetMin: PT });
  assert.equal(view.entries[0].head, 'Sam Rivera with Claude · 10:05 am');
});
