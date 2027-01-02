// The print tools: what the Send step says for a printer, sending the sliced plate, following a print,
// answering a printer's warning, stopping, and a picture of the printer's camera. What may be sent and
// every word on it is the page's own (src/sending.js, src/send-lines.js), over a store of this call, so
// that looking at a printer never changes the plate. The relay decides what becomes of a print.
//
// `print` names one print: the delivery job's id, or printer.<printer>.<the watch> for one that
// PenguinSlicer did not send. A tool that acts on a print acts on that one or refuses.
import { buildPlateOf } from '../../src/build-plate.js';
import { configurationComing } from '../../src/configurations.js';
import { faultLine, hintLine } from '../../src/last-ending.js';
import { WARNING_ANSWER, warningParts } from '../../src/pause-warning.js';
import { chosenOf } from '../../src/printer.js';
import { sliceKey } from '../../src/printer-choice.js';
import { filamentSourcesOf, forPlateOf, stateIcon, stateOf } from '../../src/printer-model.js';
import { choiceEntries, entryKey } from '../../src/printer-rows.js';
import { trackOf } from '../../src/printing.js';
import { contextOf, nozzleWords } from '../../src/plate-target.js';
import { changeOutcome, nozzleLineOf } from '../../src/send-choice.js';
import { sendLinesOf } from '../../src/send-lines.js';
import { createSending } from '../../src/sending.js';
import {
  CANNOT_TAKE_A_PRINT, CHANGE_THEN_SLICE, CHOOSE_A_PRINTER, LOAD_OR_SLICE_FOR, LOOK_AFTER_FITTING, NOT_FOR_A_PRINTER, OR_SLICE_FOR, PRINTING_ALREADY, PRINT_ENDED_ALREADY, SEND_CANCELLED, SEND_CANCEL_ASKED, STOP_ASKED,
  cannotPrintNow, notSliced, printNotFollowed, printNotThere, slicedAgain,
} from '../../src/sentences/print-tool-sentences.js';
import { EXTERNAL_SPOOL } from '../../src/printer-sentences.js';
import { BUILD_PLATE_NAMES } from '../../src/sentences/profile-words-sentences.js';
import { badInput, chooseSource, noSourceHolds, noSuchName, personAnswersWarning } from '../../src/sentences/tool-sentences.js';
import { createStore } from '../../src/state.js';
import { whyNotLeave } from '../../src/why-not-leave.js';
import { ENDING_PROPERTIES, SOURCE_PROPERTIES, caseLines, endingFacts, endingLines, heardAt, printIdOf, sourceFacts, tellPersonLines } from '../printer-facts.js';
import { inputOf, isoOf, materialOf, named, orNull, outputOf, readPrinters, refuse } from '../profile-facts.js';
import { findNamed } from '../words.js';

const MINE = '/api/printer/mine?configurations=all';
const PRINT_STOP = '/api/printer/print-stop';
const deliveryPath = (id, action = '') => `/api/printer/deliveries/${encodeURIComponent(id)}${action}`;
const FINAL = new Set(['done', 'failed', 'cancelled']);
const list = (v) => (Array.isArray(v) ? v : []);
const note = (text) => ({ kind: 'note', text });
const caution = (text) => ({ kind: 'caution', text });
const problem = (text) => ({ kind: 'problem', text });
const joined = (...words) => words.flat().filter(Boolean).join(' ');

const printerNamed = (given, printers) => named('printer', given, findNamed(given, printers));

// ---- the Send step

// The plate's sliced file, {slice}, or why there is none to print, {report, fix}.
async function slicedOf({ wizard, input }) {
  await wizard.comeBack();
  const m = wizard.slicing.model();
  if (m.kind === 'done') return { slice: m.slice };
  const fix = { tool: 'slice_plate', arguments: { plate: input.plate } };
  return { report: m.kind === 'expired' && m.report ? m.report : notSliced(whyNotLeave('preview', { ...wizard.store.get(), sliced: false })), fix };
}

// The Send step for the plate's sliced file: the page's own, on a copy of the page's state with the
// printers as they are now, and the printer chosen there when `given` names one.
async function sendStep(call, slice, given) {
  const { wizard } = call;
  const printers = await readPrinters(call, { slice });
  const printer = given === undefined ? null : printerNamed(given, printers.printers);
  const store = createStore();
  store.set({ ...wizard.store.get(), printers });
  // as src/printer.js has it: the printer shown follows the one chosen
  const follow = () => {
    const shown = chosenOf(printers, store.get()) ?? { state: 'no_printer' };
    if (store.get().printerStatus?.printer !== shown) store.set({ printerStatus: { offered: true, printer: shown, answeredAt: printers.answeredAt, slice } });
  };
  follow();
  store.subscribe(follow);
  const sending = createSending({
    api: wizard.api, clock: { now: () => call.now, after: () => null, cancel() {} }, store, slicing: wizard.slicing, offsetMin: call.offsetMin,
    printerStatus: { refresh: async () => store.get().printerStatus },
    // the user's own print on the printer chosen is a print that is going there, whichever plate it is
    printing: { live: () => null, sent() {}, elsewhere: () => true, subscribe: () => () => {} },
    changes: () => Object.fromEntries(wizard.settings.changes().map((c) => [c.name, c.value])),
    fitCheck: (type) => {
      const row = contextOf(store.get()).catalogPrinters.find((p) => p.name === type.printer && p.nozzle_flow === type.nozzle_flow);
      return row ? wizard.layout.fitOn(row) : Promise.resolve(null);
    },
  });
  sending.model();           // what the sliced file was made for, before another printer is chosen
  if (printer) {
    const key = `p:${printer.id}`;
    sending.choosePrinter(key);
    if (sending.model().printerChoice?.chosen !== key) refuse(cannotPrintNow(CANNOT_TAKE_A_PRINT(printer.name)));
  }
  await changeWorkedOut(store, sending);
  const model = sending.model();
  const shown = model.printerChoice?.printer ? printers.printers.find((p) => p.id === model.printerChoice.printer) : null;
  return { printers, store, sending, model, printer: shown };
}

// A change of printer that asks for work is worked out with requests; the line says what it asks for.
// The filaments of another configuration are not read here, so there the line is what the printer type
// alone tells.
async function changeWorkedOut(store, sending) {
  const waits = () => {
    const c = sending.model().printerChoice;
    return Boolean(c?.holdsCard) && !c.lines.change?.what;
  };
  if (!waits() || configurationComing(store.get())) return;
  await new Promise((resolve) => {
    const off = sending.subscribe(() => { if (!waits()) { off(); resolve(); } });
  });
}

// What the plate needs before this printer can print it, {what, todo}, or null.
function changesOf({ store, model }) {
  const c = model.printerChoice;
  if (!c?.holdsCard) return null;
  if (c.lines.change?.what) return { what: c.lines.change.what, todo: c.lines.change.todo ?? null };
  const at = contextOf(store.get());
  const entry = choiceEntries(at).find((e) => entryKey(e) === c.chosen);
  const { lines, line } = changeOutcome({ entry, nozzle: store.get().plate.nozzle, catalog: at.catalogPrinters, slicedKey: sliceKey(store.get().plate.sliceFor) });
  const [what, ...more] = lines ?? [line];
  return { what, todo: joined(more) || null };
}

const wordsOf = (line) => joined(line.text ?? line.what, line.hint, line.todo, line.more);

// The Send step's lines, each with how it weighs.
function linesOf({ model }, changed) {
  return sendLinesOf(model, { changed }).flatMap((row) => {
    if (row.as === 'source') return row.warning ? [caution(row.warning)] : [];
    const line = row.as === 'choice' || row.as === 'changed' ? row.line : row.as === 'state' || row.as === 'notice' ? row.message : row;
    const words = typeof line === 'string' ? line : wordsOf(line);
    if (!words) return [];
    if (row.as === 'refusal' || row.as === 'state') return [problem(words)];
    return [line.kind === 'warn' ? caution(words) : note(words)];
  });
}

const sourcesOf = ({ model }) => (model.printerChoice?.holdsCard ? [] : list(model.view.sources)).map((s) => ({
  ...sourceFacts(s), preselected: s.key === model.view.preselected && s.choosable,
  fits: s.empty || s.warning ? false : s.material === null ? null : true,
}));

// Why no source is preselected, as a report: none holds the plate's material, as far as the printer
// reports, or PenguinSlicer cannot tell.
function sourceToChoose({ printer, store }, found) {
  const { plate, configuration, catalogEntries } = store.get();
  const filament = configuration.filaments.find((f) => f.name === plate.filament);
  const material = filament ? materialOf(filament, catalogEntries) : null;
  const none = material !== null && found.every((s) => s.fits === false);
  return none ? noSourceHolds(printer.name, material, LOAD_OR_SLICE_FOR(material), found) : chooseSource(printer.name, found);
}

// Where the sliced file is for another nozzle than the one on the printer: {chosen, on}, `on` null when
// the parts cannot be sliced for the one that is on it; else null.
function otherNozzleOn({ printer, store }) {
  const { nozzle } = store.get().plate;
  const line = printer ? nozzleLineOf(printer, nozzle, contextOf(store.get()).catalogPrinters) : null;
  return line?.kind === 'mismatch' ? { chosen: nozzle, on: line.instead?.nozzle ?? null } : null;
}
const sliceForIt = (plate, other) => (other?.on ? { tool: 'choose_settings', arguments: { plate, nozzle: other.on } } : null);

const canPrint = ({ model }) => model.view.kind === 'ready' && !model.printerChoice?.sendOff && !model.printerChoice?.download;

// Why the Send step would not send, as a report.
function refusalOf(step) {
  const { model, printer } = step;
  if (canPrint(step)) return null;
  const change = changesOf(step);
  if (change) return cannotPrintNow(change.what, change.todo ?? CHANGE_THEN_SLICE(printer?.name));
  if (!printer) return cannotPrintNow(NOT_FOR_A_PRINTER, CHOOSE_A_PRINTER);
  const verdict = forPlateOf(printer)?.refusal;
  const other = otherNozzleOn(step);
  const bothWays = other && joined(LOOK_AFTER_FITTING(nozzleWords(other.chosen)), other.on && OR_SLICE_FOR(nozzleWords(other.on)));
  if (model.view.kind === 'nozzle' && verdict) return bothWays ? { ...verdict, remedy: bothWays } : verdict;
  const own = model.printerChoice.lines.nozzle;
  const line = own ?? model.view.message ?? (model.view.line ? { what: model.view.line, todo: model.view.lineTodo } : null);
  return cannotPrintNow(line?.what ?? CANNOT_TAKE_A_PRINT(printer.name), (own && bothWays) ?? line?.todo ?? undefined);
}

const buildPlateFacts = (state) => {
  const word = buildPlateOf(state);
  return word === null ? null : { id: word, name: BUILD_PLATE_NAMES[word] };
};

async function seeChoices(call) {
  const { input, wizard } = call;
  const sliced = await slicedOf(call);
  const build_plate = buildPlateFacts(wizard.store.get());
  if (!sliced.slice) {
    const { report: { code, message, remedy }, fix } = sliced;
    return {
      structured: {
        can_print: false, refusal: { code, message, remedy }, build_plate, sources: [], changes_needed: null, current: false, slice: null, printer: null,
        lines: [{ ...problem(joined(message, remedy)), fix }],
      },
    };
  }
  const step = await sendStep(call, sliced.slice, input.printer);
  const refusal = refusalOf(step);
  const sources = sourcesOf(step);
  const lines = linesOf(step, wizard.result.changed());
  const needed = changesOf(step);
  const { printer } = step;
  if (needed && !lines.some((l) => l.text.startsWith(needed.what))) lines.unshift(problem(joined(needed.what, needed.todo)));
  const fix = needed && printer ? { tool: 'choose_settings', arguments: { plate: input.plate, printer: printer.id } } : null;
  if (fix) lines.find((l) => l.text.startsWith(needed.what)).fix = fix;
  const otherNozzle = needed ? null : otherNozzleOn(step);
  if (otherNozzle?.on) lines.push({ ...note(OR_SLICE_FOR(nozzleWords(otherNozzle.on))), fix: sliceForIt(input.plate, otherNozzle) });
  if (!refusal && sources.length && !sources.some((s) => s.preselected)) {
    const { message, remedy } = sourceToChoose(step, sources);
    lines.push(note(sources.every((s) => s.fits === false) ? joined(message, remedy) : message));
  }
  // the line of a free printer that prints the same sliced file: what its button chooses
  const free = step.model.printerChoice?.lines.free;
  let other = null;
  if (free) {
    free.actions[0].run();
    const target = step.store.get().plate.target;
    other = { id: target.printer, name: step.printers.printers.find((p) => p.id === target.printer).name };
  }
  return {
    structured: {
      can_print: refusal === null, refusal: refusal && { code: refusal.code, message: refusal.message, remedy: refusal.remedy },
      build_plate, sources, ...(other ? { free_printer: other } : {}), changes_needed: needed, current: true, slice: sliced.slice,
      printer: printer ? { id: printer.id, name: printer.name } : null, lines,
    },
  };
}

const EXTERNAL = Object.freeze({
  source: 'external', words: EXTERNAL_SPOOL, material: null, colour: null, name: null, profile: null, from_spool: false, loaded: false, can_choose: true,
});
const namesSource = (given, facts) => [facts.source, facts.words.toLowerCase()].includes(given.trim().toLowerCase());

// The source `given` names, by its key or its words; its place as the page keys it.
function sourceKey(given, step, printer) {
  const sources = list(step.model.view.sources);
  const facts = sourcesOf(step);
  const at = facts.findIndex((s) => namesSource(given, s));
  if (at < 0) refuse(noSuchName('source', given, facts));
  if (!sources[at].choosable) refuse(cannotPrintNow(sources[at].reason ?? CANNOT_TAKE_A_PRINT(printer.name), chooseSource(printer.name, []).remedy));
  return sources[at].key;
}

// The user's own print of the slice that is going, and the printer it was sent to: {delivery, printer}, or
// null. One that no printer shows yet counts for whichever printer was asked for, since it may be the lost
// answer's; one that another printer shows does not.
async function goingAlready(call, slice, printer, printers) {
  const got = await call.wizard.api.get(MINE);
  const lives = got.ok && got.body ? [got.body.live, ...list(got.body.lives)].filter(Boolean) : [];
  for (const delivery of lives) {
    const to = printers.find((p) => p.id === delivery.printer);
    if (!to || delivery.slice !== slice || delivery.configuration !== printer.configuration) continue;
    const on = printers.find((p) => p.current?.delivery === delivery.id);
    if (!on || on.id === printer.id) return { delivery, printer: to };
  }
  return null;
}

async function startPrint(call) {
  const { input, wizard } = call;
  const { plate } = input;
  const sliced = await slicedOf(call);
  if (!sliced.slice) refuse(sliced.report, { fix: sliced.fix });
  if (sliced.slice !== input.slice) refuse(slicedAgain(), { fix: { tool: 'see_slice', arguments: { plate } } });
  const now = await readPrinters(call);
  const asked = printerNamed(input.printer, now.printers);
  const build_plate = buildPlateFacts(wizard.store.get());
  const answer = (delivery, printer, source, lines) => ({
    structured: { print: delivery.id, state: stateOfReport(delivery.progress), printer: { id: printer.id, name: printer.name }, source, build_plate, lines },
  });
  const going = await goingAlready(call, sliced.slice, asked, now.printers);
  if (going) return answer(going.delivery, going.printer, null, [note(PRINTING_ALREADY(going.printer.name))]);

  const step = await sendStep(call, sliced.slice, asked.id);
  const { printer, sending } = step;
  const refusal = refusalOf(step);
  if (refusal) {
    const needed = changesOf(step);
    const fix = needed ? { tool: 'choose_settings', arguments: { plate, printer: asked.id } } : sliceForIt(plate, otherNozzleOn(step));
    refuse(refusal, fix ? { fix } : {});
  }
  // a printer that reports no filament sources prints from its external spool, as a send that names none does
  const reported = Boolean(filamentSourcesOf(printer));
  if (!reported && input.source !== undefined && !namesSource(input.source, EXTERNAL)) refuse(noSuchName('source', input.source, [EXTERNAL]));
  if (reported && input.source !== undefined) sending.pick(sourceKey(input.source, step, printer));
  const chosen = sending.model();
  // where the printer reports sources, one is always named: a send that names none means the external spool
  if (reported && !chosen.choice) refuse(sourceToChoose(step, sourcesOf(step)), { fix: { tool: 'see_print_choices', arguments: { plate, printer: printer.id } } });
  const source = reported ? sourceFacts(chosen.view.sources.find((s) => s.key === chosen.choice)) : EXTERNAL;
  const sent = await sending.send();
  if (!sent.ok) {
    const after = sending.model();
    const { report, fix } = after.refusalReport || after.error ? { report: after.refusalReport ?? after.error } : await slicedOf(call);
    refuse(report ?? cannotPrintNow(CANNOT_TAKE_A_PRINT(printer.name)), fix ? { fix } : {});
  }
  return answer(sent.delivery, printer, source, chosen.warning ? [caution(chosen.warning)] : []);
}

// ---- a print that was sent

// A delivery job's progress report in the words of a print's state.
function stateOfReport(r) {
  if (r.state === 'done') return 'done';
  if (r.state === 'failed') return r.error?.code === 'delivery.outcome_unknown' ? 'stopped_following' : 'failed';
  if (r.state === 'cancelled') return r.stopped_by || r.printer_stage ? 'stopped' : 'cancelled';
  if (r.stage === 'waiting_for_person') return 'waiting_for_person';
  return ['sending', 'starting', 'preparing', 'printing'][trackOf(r).at] ?? 'printing';
}

// The print `id` names: {printer, now, group, report, refused}. `now` whether the printer's `current` is
// it; `report` its progress report when it is a delivery job. A delivery job belongs to one
// configuration, which an ended one's id does not tell, so each is asked.
async function findPrint(call, id) {
  const { printers, answeredAt } = await readPrinters(call);
  const on = printers.find((p) => printIdOf(p) === id);
  const ended = on ?? printers.find((p) => p.last_ending?.delivery === id);
  const found = { printer: ended ?? null, now: Boolean(on), group: ended?.configuration ?? null, report: null, answeredAt, printers };
  if (id.startsWith('printer.')) {
    const p = printers.find((x) => x.id === id.split('.')[1]) ?? null;
    return { ...found, printer: on ?? p };
  }
  let refused = null;
  for (const group of found.group ? [found.group] : call.user.configurations.map((c) => c.id)) {
    const got = await call.wizard.api.get(deliveryPath(id), { group });
    if (got.ok) return { ...found, group, report: got.body.progress };
    refused ??= got.report;
    if (got.report?.code !== 'front.delivery_unknown') { refused = got.report; break; }
  }
  // (what the printer itself says of its print stands without the report)
  if (found.printer) return { ...found };
  return refuse(refused);
}

// The one answer to a warning that Claude gives. Going on in spite of one is a person's to choose.
const CLAUDES_ANSWER = 'try_again';
const WARNING_STATE = { busy: null, limited: false, refusal: null };

function warningFacts(current) {
  const parts = current.pause_warning ? warningParts(current, WARNING_STATE) : null;
  if (!parts?.warning) return { warning: null, lines: [] };
  const w = current.pause_warning;
  return {
    warning: {
      id: w.id, printer_words: faultLine(current.printer_fault), risk: w.risk ?? null, what_to_do: parts.todo, same_again: w.again === true,
      answers: parts.buttons.map(({ answer, question }) => ({ answer, question, by: answer === CLAUDES_ANSWER ? 'claude' : 'person' })),
    },
    lines: [...parts.lines.map(note), ...(parts.note ? [caution(joined(parts.note.what, parts.note.todo))] : [])],
  };
}

// A print that is going, as its printer tells it.
function going(call, { printer, report, answeredAt }) {
  const c = printer.current;
  const state = stateOf(printer);
  const heard = heardAt(printer, answeredAt);
  const needs_person = state === 'waiting_for_person';
  const { warning, lines } = warningFacts(c);
  const left = Number.isFinite(c.remaining_min) && !needs_person && heard !== null ? heard + c.remaining_min * 60_000 : null;
  const fault = needs_person ? [faultLine(c.printer_fault), hintLine(c.printer_fault), warning?.answers.length ? null : c.at_the_printer].filter(Boolean) : [];
  return {
    print: printIdOf(printer), printer: { id: printer.id, name: printer.name }, state,
    stage: report?.printer_stage_label ?? report?.stage_label ?? stateIcon(printer, { now: call.now, answeredAt, offsetMin: call.offsetMin }).text,
    layer: c.layer ?? null, total_layers: c.total_layers ?? null, percent: c.percent ?? null, remaining_min: c.remaining_min ?? null,
    expected_finish: left === null ? null : isoOf(left, call.offsetAt(left)), heard_at: heard === null ? null : isoOf(heard, call.offsetAt(heard)),
    needs_person, warning, ending: null, lines: [...tellPersonLines(printer), ...fault.map(problem), ...lines, ...caseLines(call, printer, answeredAt)],
  };
}

// A delivery job that has not reached its printer's report yet, or has ended.
function byReport(call, { printer, report, print }) {
  const state = stateOfReport(report);
  const facts = {
    print, printer: printer ? { id: printer.id, name: printer.name } : null, state, stage: report.stage_label, layer: report.layer ?? null, total_layers: report.total_layers ?? null,
    percent: report.percent ?? null, remaining_min: FINAL.has(report.state) ? null : report.remaining_min ?? null, expected_finish: null, heard_at: null,
    needs_person: state === 'waiting_for_person', warning: null, ending: null, lines: [],
  };
  if (!FINAL.has(report.state)) return facts;
  const own = printer?.last_ending?.delivery === print ? endingFacts(call, printer) : null;
  const { print: _print, ...ending } = own ?? {
    how: state, at: null, by: report.stopped_by?.name ?? null, via: report.stopped_by?.via ?? null, last_layer: report.layer ?? null,
    printer_words: faultLine(report.printer_fault), code: report.printer_fault?.code ?? report.error?.code ?? null,
  };
  const why = report.error && !(own && own.how === 'failed' && own.printer_words) ? [problem(joined(report.error.message, report.error.remedy))] : [];
  return { ...facts, state: ending.how, ending, lines: [...(own ? endingLines(call, printer, call.now) : []), ...why] };
}

async function seePrint(call) {
  const { input } = call;
  if ((input.print === undefined) === (input.printer === undefined)) refuse(badInput('print or printer', 'is needed, and only one of them'));
  let id = input.print;
  if (id === undefined) {
    const { printers, answeredAt } = await readPrinters(call);
    const printer = printerNamed(input.printer, printers);
    id = printIdOf(printer);
    // (a print started at the printer may have no id for a while: what the printer says is all there is)
    if (id === null && printer.current) return { structured: going(call, { printer, report: null, answeredAt }) };
    id ??= printer.last_ending?.delivery ?? null;
    if (id === null) {
      const ending = endingFacts(call, printer);
      const heard = heardAt(printer, answeredAt);
      return {
        structured: {
          print: null, printer: { id: printer.id, name: printer.name }, state: stateOf(printer), stage: null, layer: null, total_layers: null, percent: null, remaining_min: null,
          expected_finish: null, heard_at: heard === null ? null : isoOf(heard, call.offsetAt(heard)), needs_person: false, warning: null, ending,
          lines: [...endingLines(call, printer, answeredAt), ...caseLines(call, printer, answeredAt)],
        },
      };
    }
  }
  const found = await findPrint(call, id);
  if (!found.now && !found.report) {
    if (!found.printer) refuse(noSuchName('printer', id.split('.')[1] ?? id, found.printers.map(({ id: key, name }) => ({ id: key, name }))));
    // a print that is over and whose report is no longer kept: the printer's word of how it ended
    if (found.printer.last_ending?.delivery !== id) refuse(printNotThere(found.printer.name), { fix: { tool: 'see_print', arguments: { printer: found.printer.id } } });
    const { print, ...ending } = endingFacts(call, found.printer);
    return { structured: { print, printer: { id: found.printer.id, name: found.printer.name }, state: ending.how, needs_person: false, warning: null, ending, lines: endingLines(call, found.printer, found.answeredAt) } };
  }
  const structured = found.now ? going(call, found) : byReport(call, { ...found, print: id });
  const wait = input.until === 'news' && !structured.ending
    ? { for: 'print', id, seen: { needs_person: structured.needs_person, warning: structured.warning?.id ?? null } } : null;
  return { structured, ...(wait ? { wait } : {}) };
}

// ---- what is done to a print

// The printer named with the print named on it now; `ended` when that print is its last one and over.
async function printOn(call) {
  const { printers } = await readPrinters(call);
  const printer = printerNamed(call.input.printer, printers);
  if (printIdOf(printer) === call.input.print) return { printer, ended: false };
  if (printer.last_ending?.delivery === call.input.print) return { printer, ended: true };
  return refuse(printNotThere(printer.name), { fix: { tool: 'see_print', arguments: { printer: printer.id } } });
}

async function answerWarning(call) {
  const { input, wizard } = call;
  if (input.answer === 'ignore') refuse(personAnswersWarning());
  if (input.answer !== CLAUDES_ANSWER) refuse(badInput('answer', `must be ${CLAUDES_ANSWER}`));
  const { printer, ended } = await printOn(call);
  if (ended) refuse(printNotThere(printer.name), { fix: { tool: 'see_print', arguments: { printer: printer.id } } });
  // (for a warning without it, as of a print that looks as if it is failing, the relay would send the
  // printer's own command to go on)
  const warning = printer.current.pause_warning;
  if (warning?.id === input.warning && !list(warning.answers).includes(CLAUDES_ANSWER)) refuse(personAnswersWarning());
  const got = await wizard.api.post(WARNING_ANSWER, {
    json: { print: printer.current.print, warning: input.warning, answer: input.answer }, group: printer.configuration,
  });
  if (!got.ok) refuse(got.report);
  return { structured: { outcome: 'asked', lines: got.body?.printer?.current ? warningFacts(got.body.printer.current).lines : [] } };
}

// A print not started yet is cancelled; one that is going is stopped at the printer. When it starts, or
// shows not to have started, between the look and the request, the other one is asked.
async function stopPrint(call) {
  const { wizard: { api } } = call;
  const { printer, ended } = await printOn(call);
  const over = { structured: { outcome: 'already_ended', lines: [note(PRINT_ENDED_ALREADY)] } };
  if (ended) return over;
  const { current, configuration: group } = printer;
  const cancel = async () => {
    const got = await api.post(deliveryPath(current.delivery, '/cancel'), { group });
    if (!got.ok) return got;
    const cancelled = got.body?.progress?.state === 'cancelled';
    return { ok: true, outcome: cancelled ? 'stopped' : 'asked', line: cancelled ? SEND_CANCELLED : SEND_CANCEL_ASKED };
  };
  const stop = async () => {
    const got = await api.post(PRINT_STOP, { json: { print: current.print }, group });
    return got.ok ? { ok: true, outcome: 'asked', line: STOP_ASKED(printer.name) } : got;
  };
  const sending = stateOf(printer) === 'sending' && current.delivery;
  let done = await (sending ? cancel() : stop());
  const code = done.report?.code;
  if (sending && (code === 'delivery.start_being_sent' || code === 'delivery.cancel_too_late')) done = await stop();
  else if (!sending && code === 'delivery.not_started' && current.delivery) done = await cancel();
  if (done.ok) return { structured: { outcome: done.outcome, lines: [note(done.line)] } };
  return done.report?.code === 'delivery.already_finished' ? over : refuse(done.report);
}

async function stopFollowing(call) {
  const { print } = call.input;
  if (print.startsWith('printer.')) refuse(printNotFollowed());
  const { group } = await findPrint(call, print);
  const got = await call.wizard.api.post(deliveryPath(print, '/stop-following'), { group });
  if (got.ok) return { structured: { state: stateOfReport(got.body.progress), lines: [] } };
  if (got.report?.code !== 'delivery.already_finished') return refuse(got.report);
  const { report } = await findPrint(call, print);
  return { structured: { state: report ? stateOfReport(report) : 'done', lines: [note(PRINT_ENDED_ALREADY)] } };
}

async function takePicture(call) {
  const { printers } = await readPrinters(call);
  const printer = printerNamed(call.input.printer, printers);
  const got = await call.wizard.camera.takePicture(printer.id);
  if (!got.ok) return refuse({ code: 'delivery.picture_failed', retryable: false, ...got.report });
  return {
    structured: { printer: { id: printer.id, name: printer.name }, taken_at: isoOf(got.takenAt, call.offsetAt(got.takenAt)), light: got.light, lines: [] }, pictures: [got.url],
  };
}

// ---- the tools

const text = { type: 'string' };
const id = { type: 'string', maxLength: 200 };
const plate = { ...id, description: 'The plate\'s id.' };
const printer = { ...id, description: 'The printer\'s id or name.' };
const print = { ...id, description: 'The print\'s id, as start_print, see_print and see_printers give it.' };
const printerOut = { type: ['object', 'null'], properties: { id: text, name: text } };
const buildPlateOut = { type: ['object', 'null'], properties: { id: text, name: text }, description: 'The build plate the parts are sliced for. null when the printer has no such choice.' };
const report = { type: ['object', 'null'], properties: { code: text, message: text, remedy: text } };
const PRINT_STATES = 'sending, starting, preparing, printing, waiting_for_person, or how it ended. A printer that cannot be reached has its own state, and heard_at says since when.';
const WARNING_ANSWERS = { type: 'string', maxLength: 40, description: 'try_again is the only answer this tool gives.' };

export const tools = [{
  name: 'see_print_choices', title: 'See print choices',
  description: 'What can be chosen and what is in the way before a sliced plate is printed: whether the printer can print it now and why not, the build plate, the filament sources with the one preselected, '
    + 'another printer that is free, and what has to change first. It changes nothing. Call it again after the person says that they changed the nozzle or the filament: it gives what the printer reports now. With no printer, it is for the printer that the plate is set up for.',
  readOnly: true, destructive: false, idempotent: true, needsPlate: true,
  inputSchema: inputOf({ plate, printer }, ['plate']),
  outputSchema: outputOf({
    can_print: { type: 'boolean' }, refusal: report, printer: printerOut, slice: orNull('string'), current: { type: 'boolean', description: 'Whether the slice is of the plate as it is now.' },
    build_plate: buildPlateOut,
    sources: {
      type: 'array',
      items: { type: 'object', properties: { ...SOURCE_PROPERTIES, fits: orNull('boolean', 'Whether the filament reported there is the one sliced for. null when the printer does not report it.'), preselected: { type: 'boolean' } } },
    },
    free_printer: printerOut, changes_needed: { type: ['object', 'null'], properties: { what: text, todo: orNull('string') } },
  }, ['can_print', 'refusal', 'build_plate', 'sources', 'changes_needed']),
  run: seeChoices,
}, {
  name: 'take_camera_picture', title: 'Take a camera picture',
  description: 'A picture of the build plate taken now by the printer\'s camera. The printer may turn its light on for it. Not every printer has a camera that PenguinSlicer can use.',
  readOnly: true, destructive: false, idempotent: false, needsPlate: false,
  inputSchema: inputOf({ printer }, ['printer']),
  outputSchema: outputOf({ printer: printerOut, taken_at: text, light: orNull('string', 'as_it_was, turned_on or off.') }, ['taken_at', 'light']),
  run: takePicture,
}, {
  name: 'start_print', title: 'Start a print',
  description: 'Sends the sliced plate to a printer, which starts to print at once. This moves a real machine and uses filament. The build plate has to be clear. The slice is the one see_slice gives; when the plate has changed since, '
    + 'the print is refused. A source left out is the one preselected; when none is, the refusal lists the sources. The same call repeated while that print goes on gives the same print.',
  readOnly: false, destructive: true, idempotent: false, needsPlate: true,
  inputSchema: inputOf({
    plate, slice: { ...id, description: 'The id of the slice to print.' }, printer,
    source: { ...id, description: 'The filament source to print from: source or words of one that see_print_choices lists.' },
  }, ['plate', 'slice', 'printer']),
  outputSchema: outputOf({ print: text, state: text, printer: printerOut, source: { type: ['object', 'null'], properties: SOURCE_PROPERTIES }, build_plate: buildPlateOut }, ['print', 'state', 'printer', 'source', 'build_plate']),
  run: startPrint,
}, {
  name: 'see_print', title: 'See a print',
  description: 'How a print is going or how it ended: its stage, layer and time left, a warning that the printer waits on with the answers it takes, and who stopped it. Give a print, or a printer for what it prints now, whoever sent it. '
    + 'With until set to news, the answer comes when the print ends, when the printer begins to need a person, or when that need is over.',
  readOnly: true, destructive: false, idempotent: true, needsPlate: false,
  inputSchema: inputOf({ print, printer, until: { type: 'string', enum: ['now', 'news'], default: 'now' } }),
  outputSchema: outputOf({
    print: orNull('string'), printer: printerOut, state: { type: 'string', description: PRINT_STATES }, stage: orNull('string'), layer: orNull('integer'), total_layers: orNull('integer'),
    percent: orNull('number'), remaining_min: orNull('number'), expected_finish: orNull('string'), heard_at: orNull('string', 'What the printer reports is as of this time.'), needs_person: { type: 'boolean' },
    warning: {
      type: ['object', 'null'],
      properties: {
        id: text, printer_words: orNull('string'), risk: orNull('string'), what_to_do: orNull('string'), same_again: { type: 'boolean' },
        answers: { type: 'array', items: { type: 'object', properties: { answer: WARNING_ANSWERS, question: orNull('string', 'What PenguinSlicer asks a person before this answer.') } } },
      },
    },
    ending: { type: ['object', 'null'], properties: ENDING_PROPERTIES },
  }, ['print', 'state', 'needs_person']),
  run: seePrint,
}, {
  name: 'answer_printer_warning', title: 'Answer a printer\'s warning',
  description: 'Lets the printer check again after the warning that a paused print waits on. try_again is the only answer: a person alone can choose Ignore and continue, in PenguinSlicer or on the printer\'s screen. The printer may start to move at once. '
    + 'see_print gives the warning, what can go wrong, its answers, who can give each, and the question for a person before each. A warning that offers no try_again is refused.',
  readOnly: false, destructive: true, idempotent: false, needsPlate: false,
  inputSchema: inputOf({ printer, print, warning: { ...id, description: 'The id of the warning.' }, answer: WARNING_ANSWERS }, ['printer', 'print', 'warning', 'answer']),
  outputSchema: outputOf({ outcome: { type: 'string', enum: ['asked'] } }, ['outcome']),
  run: answerWarning,
}, {
  name: 'stop_print', title: 'Stop a print',
  description: 'Cancels a print that has not started, or stops one that has. A stopped print cannot be continued. asked means that the printer has not said yet that it stopped; see_print tells when it has.',
  readOnly: false, destructive: true, idempotent: true, needsPlate: false,
  inputSchema: inputOf({ printer, print }, ['printer', 'print']),
  outputSchema: outputOf({ outcome: { type: 'string', enum: ['stopped', 'asked', 'already_ended'] } }, ['outcome']),
  run: stopPrint,
}, {
  name: 'stop_following_print', title: 'Stop following a print',
  description: 'Gives up following a print that PenguinSlicer sent and no longer hears from. The print itself goes on at the printer, and PenguinSlicer cannot say how it ends. Refused while the printer still reports the print.',
  readOnly: false, destructive: true, idempotent: true, needsPlate: false,
  inputSchema: inputOf({ print }, ['print']),
  outputSchema: outputOf({ state: text }, ['state']),
  run: stopFollowing,
}];
