// The Send step with a printer (wizard/README-details.md, "The Send step", "When Send is not
// offered", "After Send"), apart from its drawing (panel/send-step.js): what the step shows for the
// printer's status (sendView), and Send's POST /api/printer/deliveries with each of its answers.
// Download stays as phase 2 built it (result.js); this module only says when the button is
// Download.
//
// The states of the printer are not failures, so their sentences are the wizard's
// (printer-sentences.js); a refusal of a send is printer delivery's (or the front server's) error
// report, shown as it is. Nothing queues: a send to a printer that cannot take it is refused, never
// held, and the page never sends again by itself.
import { noticeOf, sendLead } from './last-ending.js';
import { caseView, sendLines } from './outage-model.js';
import { namesOf } from './outage-sentences.js';
import { NEWS_WINDOW_MS, PAIRING_RATE_LIMIT_FALLBACK_S } from './page-constants.js';
import { sentenceOf } from './pairing.js';
import { DOCS_LINKS } from './docs-links.js';
import { filamentSourcesOf, forPlateOf, placeKey } from './printer-model.js';
import * as T from './printer-sentences.js';
import { DOWNLOAD } from './result-sentences.js';
import { buildPlateOf, otherPrinterLine } from './build-plate.js';
import { isConnected, sliceKey } from './printer-choice.js';
import { printersListOf } from './printer.js';
import { configurationComing } from './configurations.js';
import { catalogRowOf, contextOf, filamentFits, modelOf } from './plate-target.js';
import { choiceEntries, entryKey, entryName, entryOf, printerMenuRows, targetOfEntry } from './printer-rows.js';
import {
  changeOutcome, freeLineOf, noPrinterLines, nozzleLineOf, nozzleLinesOf, plateClearOf, signedWarningOf, targetGoneLine, typeOf,
} from './send-choice.js';
import { supportedOf } from './several-printers.js';
import { checkBody, checkLine } from './settings-choice.js';
import { CHECK_PATH } from './settings-watch.js';
import * as S from './sentences/send-sentences.js';
import { CANNOT_BE_PRINTED_ON } from './sentences/settings-sentences.js';

const SEND = '/api/printer/deliveries';
const MINE = '/api/printer/mine?configurations=all';
const AGAIN_FROM_PREVIEW = new Set(['front.slice_unknown', 'front.sliced_file_expired']);

// Whether a source's material and colour were not read from its spool: a spool in it, a material
// reported, and no tag read (`identified` false). They were set on the printer's screen, or are the
// printer's own default; the page cannot tell which, and marks such a source quietly. The relay's
// rules treat it as a tagged one.
export const notReadFromSpool = (s) => !s.identified && !s.empty && s.material !== null;

const NONE = Object.freeze({
  kind: 'none', name: null, caret: false, sendOff: false, label: DOWNLOAD,
  clearLine: null, message: null, line: null, lineTodo: null, sources: null, preselected: null, case: null,
  notice: null, shown: null,
});

// The words of the button while the user's own plate is on its way or printing (decision 37).
function mineLabel(state) {
  if (state === 'sending' || state === 'starting') return T.MINE_BUTTON.sending;
  // (`heating` from a front server of before `preparing`)
  if (state === 'preparing' || state === 'heating') return T.MINE_BUTTON.preparing;
  if (state === 'waiting_for_person') return T.MINE_BUTTON.waiting;
  return T.MINE_BUTTON.printing;
}

// sendView(printerStatus, {now, filament, elsewhere}): what the Send step shows of the printer:
// {kind, name, caret, sendOff, label, clearLine, message, line}. kind is 'none' (no status the page
// can show, or a front server of phase 2: the step as phase 2 drew it), 'unpaired', 'ready' (Send
// offered, under the plate-clear line), 'waiting' (not heard from yet), 'offline', 'unreachable',
// 'not_understood', 'busy' (another user's plate, a print started at the printer, or the user's own
// other plate: Send off with the line that nothing queues, the print itself shown on the print card
// that printing.js draws from the status's `current`, where the busy card stood), 'mine' (the
// user's own plate: the button follows its stage) or 'held' (a state of a print with no print the
// page can show). `elsewhere(delivery)` says whether the user's own delivery job `delivery` is known
// to be another plate's (printing.js's `elsewhere`): its print is then 'busy'. A followed print's
// rows win over Offline and the rest.
//
// `slice` (PR-13, PR-14): the sliced plate on the step. The relay's verdict on it (`for_plate`) is
// read only from a status asked with that slice. A printer that would take a plate gives 'nozzle'
// when the verdict refuses it (Send off, the relay's sentence in amber), and, when it reports
// filament sources, `sources` (each with its `warning`, the relay's sentence for it, and
// `notReadFromSpool`, whether its material and colour were not read from the spool's tag) and
// `preselected` (the key of the relay's preselection, or null) for "Print from". With no verdict
// or no sources the step is as before them.
//
// In the states offline and unreachable (a printer that cannot be connected to), `case` names the
// case shown and the message is the design's four lines: `what`, `todo`, `more` (how long the
// sliced plate is kept, from `expiresAt`, the moment of its deletion on the page's clock, and that
// it can be downloaded now) and `openDetails`, a link that opens the printer details.
//
// The last ending and a printer notice (the design of Mon 2026-12-07): while the printer is free,
// `notice` is a printer notice's amber message, above the plate-clear line, with Send on; the
// plate-clear line is led by the last ending's sentence (`clearLine.lead`) while the ending is in
// the news window, unless it is the user's own print and the card of the last print printing.js
// shows first tells it (`cardTells(delivery)`); `shown` is the ending the step tells ({id, ended},
// for "seen"), or null.
export function sendView(status, { now, filament, elsewhere = () => false, slice = null, expiresAt = null, offsetMin, newsWindowMs = NEWS_WINDOW_MS, cardTells = () => false } = {}) {
  if (!status || !status.offered || !status.printer) return NONE;
  const p = status.printer;
  const answeredAt = status.answeredAt ?? now;
  if (p.state === 'no_printer') {
    return {
      ...NONE, kind: 'unpaired',
      message: { kind: 'warn', what: T.NO_PRINTER_WHAT, todo: null, link: { text: T.NO_PRINTER_LINK, href: DOCS_LINKS.pairPrinter }, download: false },
    };
  }
  const view = (kind, more = {}) => ({ ...NONE, kind, name: p.name, caret: true, sendOff: true, label: T.SEND_TO(p.name), ...more });
  const c = p.current;
  if (c && c.sender && c.sender.you && !elsewhere(c.delivery)) return view('mine', { label: mineLabel(p.state) });
  if (c) return view('busy', { line: T.NOTHING_QUEUES });
  const amber = (what, todo) => ({ kind: 'warn', what, todo, link: null, download: true });
  switch (p.state) {
    // (`failed` only from a front server of before the last ending, read as free)
    case 'free':
    case 'failed': {
      const plate = slice && status.slice === slice ? forPlateOf(p) : null;
      if (plate && plate.refusal) {
        return view('nozzle', { message: { kind: 'warn', what: plate.refusal.message, todo: plate.refusal.remedy, link: null, download: false } });
      }
      const free = { ...p, state: 'free' };
      const n = noticeOf(free);
      const notice = n ? { kind: 'warn', what: n.first, todo: n.says, hint: n.hint, more: [n.todo] } : null;
      const lead = sendLead(free, { now, answeredAt, offsetMin, newsWindowMs, unpairedAt: status.unpairedAt ?? null, cardTells });
      const ending = { notice, shown: lead ? lead.shown : null };
      const leadOf = (line) => (lead && lead.sentence ? { ...line, lead: lead.sentence } : line);
      const sources = plate ? filamentSourcesOf(p) : null;
      if (sources) {
        const warningOf = (key) => plate.warnings.find((w) => placeKey(w.place) === key)?.message ?? null;
        return view('ready', {
          sendOff: false, ...ending,
          clearLine: leadOf({ strong: T.CLEAR_PLATE(namesOf(p)), rest: T.CLEAR_PLATE_REST_SOURCES }),
          sources: sources.map((s) => ({ ...s, warning: warningOf(s.key), notReadFromSpool: notReadFromSpool(s) })),
          preselected: plate.print_from ? placeKey(plate.print_from) : null,
        });
      }
      return view('ready', { sendOff: false, ...ending, clearLine: leadOf({ strong: T.CLEAR_PLATE(namesOf(p)), rest: T.CLEAR_PLATE_REST(filament) }) });
    }
    case 'not_heard_from': return view('waiting', { line: T.WAITING_TO_HEAR(p.name) });
    // a printer that cannot be connected to, in each of its nine cases: the case's first sentence,
    // that Send is off, the way to the printer details, and how long the sliced plate is kept
    case 'offline':
    case 'unreachable': {
      const c = caseView(p, { now, answeredAt, offsetMin });
      const lines = sendLines(c, { expiresAt, now, offsetMin });
      return view(p.state, {
        case: c.case,
        message: { kind: 'warn', what: lines.what, todo: lines.todo, more: [lines.kept], openDetails: lines.open, link: null, download: true },
      });
    }
    case 'not_understood': return view('not_understood', { message: amber(T.NOT_UNDERSTOOD_WHAT(p.name), T.NOT_UNDERSTOOD_TODO) });
    default: return view('held');
  }
}

// createSending({api, clock, store, slicing, printerStatus, offsetMin}):
//   model()       {view, action, button: {label, disabled, caret}, menu, busy, sent, refusal,
//                 refusalReport, error}: the printer's part of the step (sendView), what the button
//                 does ('send' or 'download') and how it reads, the caret's menu, a send under way,
//                 a send accepted and not yet shown by the printer's status, a refusal of printer
//                 delivery's shown in place of Send (its sentence and its report), and a refusal shown
//                 where the button is (a rate limit, a fault of the page, a code not listed), and
//                 under "Print from" (PR-14) the key of the source chosen (`choice`, null while Send
//                 waits for a choice) and its warning (`warning`)
//   choose(action) the caret's menu: changes what the button does, never acts
//   pick(key)     the filament source chosen under "Print from"
//   send()        resolves to {ok, delivery?}
//   subscribe(listener)
//   `printing` (printing.js, phase 5 item 6): told each accepted send, which it follows on the print
//   card; while the delivery job it follows has not ended, the button follows its stage
//   (`following` true). None: an accepted send shows only "Sending…" until the status answers.
//   `sourceChosen({preselected, picked, slice})` (reports.js's, the page's line source_chosen): told
//   when the user picks a source other than the one shown as preselected for the sliced plate, with
//   both places (`preselected` null when none was). Once for each move away from the preselection
//   and each change of the source picked: the same pick again is not told, nor a return to the
//   preselection, after which the next pick of another source is told again, the same one too.
//   Whatever it does or throws, the step goes on.
//
// Several printers (several printers' details, "The printer choice at the Send step"): while the
// printers list is read from a front server of now (the store's `printers`, `before` false), the
// model's `printerChoice` holds the printer choice: its rows (`rows`, the Printer menu's, printer-rows.js,
// over every configuration of the user's), the chosen row (`chosen`, the plate's target), the nozzle's
// lines under the menu (`nozzleLines`), and the step's lines that are several printers' own
// (`lines`: nozzle, change, free, warning, grey; panel/send-step.js puts them in the order of
// send-choice.js's LINE_ORDER among the built ones), `download` (a printer type, or no supported
// printer: Download only), `noPrinter` (the lines of no supported printer), `holdsCard` (a change
// waits for its work, so the card of the last sliced file stays). The target is the store's
// `plate.target` (plate-target.js keeps it with the stored plate); choosePrinter(key) writes {target,
// nozzle, targetGone: null} there and, in the same change, its configuration as the store's `group`.
// That configuration's filaments and profiles wait (opening.js) until the parts are sliced again or
// changed; Go back brings the printer and the configuration before. The printer's status (printer.js)
// follows the target, so the built lines describe the chosen printer. A send names it (`printer`)
// and is made for its configuration; an accepted one is the user's last printer (the store's
// `lastPrinters`; the front server keeps it for the user), where the parts after these start; a refusal delivery.printer_was_removed drops it from the list at once.
//   `changes()`       the plate's changes as a map, for the slice service's check of a change of
//                     printer type and nozzle (POST /api/profiles/check, settings-choice.js's body
//                     and line); none: {}
//   `withPartChanges()` such a map for each part with settings of its own (settings.js), asked about
//                     after the plate's; none: []
//   `fitCheck(type)`  resolves to {outside, total}, the instances that do not fit the plate of
//                     another printer type as they are laid out; none: every instance is taken to
//                     fit, and the slice service's own placement check speaks
//   `printerChosen(line)` the page line printer_chosen's fields; whatever it does, the step goes on
//   `goTo(step)`      opens a step (Change settings, Slice for, Lay out for); none: the store's step
export function createSending({
  api, clock, store, slicing, printerStatus, offsetMin, printing = null, newsWindowMs = NEWS_WINDOW_MS, sourceChosen = () => {},
  changes = () => ({}), withPartChanges = () => [], fitCheck = null, printerChosen = () => {}, goTo = (step) => store.set({ step }),
}) {
  const listeners = new Set();
  let action = 'send';
  let busy = false;
  let refusal = null;       // {slice, report, sawBlocked}: shown until the printer can take a plate again
  let error = null;         // {slice, report}
  let rateTimer = null;
  let sent = null;          // {slice, delivery}
  let picked = null;        // {slice, key}: the filament source the user chose under "Print from"
  let told = null;          // `slice preselected picked` of the last source_chosen told, or null

  const tell = () => { for (const listener of [...listeners]) listener(); };
  const doneSlice = () => {
    const m = slicing.model();
    return m.kind === 'done' ? m.slice : null;
  };
  const view = () => {
    const state = store.get();
    const m = slicing.model();
    return sendView(state.printerStatus, {
      now: clock.now(), filament: state.plate.filament, offsetMin, slice: doneSlice(), newsWindowMs,
      expiresAt: m.kind === 'done' && Number.isFinite(m.expiresAt) ? m.expiresAt : null,
      // (a send of this page's just accepted is never another plate's, also before it is
      // followed: printing.js's `elsewhere` holds that rule)
      elsewhere: printing && printing.elsewhere ? (delivery) => printing.elsewhere(delivery) : undefined,
      cardTells: printing && printing.cardTells ? (delivery) => printing.cardTells(delivery) : undefined,
    });
  };

  // ---- several printers: the printer choice
  const listMode = () => { const p = store.get().printers; return Boolean(p && !p.before); };
  let lastDone = null;             // {slice, key}: the last sliced file shown and what it was sliced for
  let previous = null;             // {group, target, nozzle}: the target before a change that asks for work
  let outcome = null;              // {key, nozzleKey, slicedKey, waiting, value}: a change's outcome, once worked out
  let working = null;              // the same without `value`: what is being worked out
  let chosenTold = null;           // the change whose page line was told
  // {entry}: a row chosen whose printer type has no such nozzle as the one chosen. The nozzle chosen
  // stays across a change of printer, so the change is held here, not written to the plate (whose
  // target would then settle to that printer type's own nozzle, plate-target.js), until Change
  // settings writes it; Go back or another choice drops it.
  let pending = null;
  // The printer of the user's last accepted send, whose delivery job printing.js follows: while
  // it has not ended the button follows its stage there only, and another printer takes a send at
  // once ("A user with a print on one printer may send another plate to another at once").
  let liveOn = null;
  const liveFor = (printerId) => {
    const live = printing ? printing.live() : null;
    return live && (liveOn === null || printerId === null || printerId === liveOn) ? live : null;
  };
  const chosenPrinterId = () => {
    const target = listMode() ? store.get().plate.target : null;
    return target && target.printer ? target.printer : null;
  };
  // The held row is also the store's plate `heldTarget`, which the summary names (panel/summary.js);
  // written after the drawing (`later`) when the held row is dropped while the model is worked out.
  function setPending(next, { later = false } = {}) {
    pending = next;
    const held = next ? targetOfEntry(next.entry) : null;
    const write = () => {
      if (JSON.stringify(store.get().plate.heldTarget ?? null) !== JSON.stringify(held)) store.set({ plate: { heldTarget: held } });
    };
    if (later) queueMicrotask(write); else write();
  }

  const nozzleKeyOf = (n) => (n ? `${n.diameter_mm}|${n.flow}` : '');
  // A sliced file shown: what it was sliced for (the plate's `sliceFor` then), so that a change of
  // printer is weighed against it; whether that was news.
  function noteDone(atOnce = false) {
    const slice = doneSlice();
    const sliceFor = store.get().plate.sliceFor;
    if (!slice || !sliceFor || !sliceFor.printer || (lastDone && lastDone.slice === slice)) return false;
    // a new sliced file after an earlier one: what the change asked for is done, and the Layout
    // step's line of Lay out for goes (at once from the slicing's telling; after this drawing
    // otherwise, since the store is not changed while the model is worked out)
    if (lastDone) { previous = null; outcome = null; }
    if (store.get().plate.laidOutFor) {
      const clear = () => { if (store.get().plate.laidOutFor) store.set({ plate: { laidOutFor: null } }); };
      if (atOnce) clear(); else queueMicrotask(clear);
    }
    lastDone = { slice, key: sliceKey(sliceFor) };
    return true;
  }
  const plateFilament = (state) => {
    const filaments = state.configuration && Array.isArray(state.configuration.filaments) ? state.configuration.filaments : [];
    return (state.plate.filamentId ? filaments.find((f) => f.id === state.plate.filamentId) : null) ?? filaments.find((f) => f.name === state.plate.filament) ?? null;
  };
  // The sentence of a catalog filament that cannot be printed on a printer type and nozzle, or null
  // when it can, or the page holds no catalog entry of it and cannot tell.
  const notPrintedOn = (state, catalog, type, filament) => {
    const entries = state.catalogEntries;
    if (!filament || !entries || !(entries.filaments ?? []).some((f) => f.alias === filament) || filamentFits(entries, filament, type)) return null;
    const row = catalogRowOf(catalog, type);
    return CANNOT_BE_PRINTED_ON(filament, row ? row.model : type.printer);
  };
  const entryFor = (entries, target, group, c) => entryOf(entries, target, modelOf(target, c), group);
  // The configuration of a printer chosen in another one, read and waiting (the store's
  // configurationWaiting), or null: none chosen, or not read yet.
  const waitingFor = (state) => {
    const mark = state.configurationWaiting;
    return configurationComing(state) && mark && mark.configuration === state.group ? mark : null;
  };

  // A change's outcome, worked out once for each target, nozzle and sliced file: at once when it
  // needs no answer, else after the slice service's check and the fit. The filament, the profile and
  // the changes are weighed in the printer's own configuration.
  async function workOut(state, entry, slicedKey) {
    const c = contextOf(state);
    const { nozzle } = state.plate;
    const waiting = waitingFor(state);
    const base = changeOutcome({ entry, nozzle, catalog: c.catalogPrinters, slicedKey, missing: waiting ? waiting.missing : null });
    if (base.kind !== 'slice') return base;
    const type = typeOf(entry, nozzle, c.catalogPrinters);
    let line = notPrintedOn(state, c.catalogPrinters, type, waiting ? waiting.catalog_filament : plateFilament(state)?.catalog_filament);
    line ??= otherPrinterLine(state, {
      type, name: entryName(entry), alias: waiting ? waiting.catalog_filament : plateFilament(state)?.catalog_filament ?? null, changes: changes(),
    });
    const there = { ...state, plate: { ...state.plate, sliceFor: type } };
    for (const each of [changes(), ...withPartChanges()]) {
      const body = checkBody(there, each);
      if (!body || !api || line) break;
      const answer = await api.post(CHECK_PATH, { json: { ...body, ...(waiting ? waiting.ids : {}) } });
      if (answer.ok) line = checkLine(there, answer.body);
    }
    let fit = null;
    if (!line && fitCheck) {
      try { fit = await fitCheck(type); } catch { fit = null; }
    }
    return changeOutcome({ entry, nozzle, catalog: c.catalogPrinters, slicedKey, checkLine: line, fit });
  }

  function tellChosenLine(state, value, key) {
    const id = `${key} ${nozzleKeyOf(state.plate.nozzle)} ${value.outcome}`;
    if (chosenTold === id) return;
    chosenTold = id;
    // (a change held for a nozzle its printer type lacks goes from the plate's target to the held row)
    const before = pending ? state.plate.target : (previous && previous.target) || null;
    const from = before ? (before.printer ?? 'download') : null;
    const target = pending ? targetOfEntry(pending.entry) : state.plate.target;
    const p = target && target.printer && state.printers ? state.printers.printers.find((x) => x.id === target.printer) : null;
    try {
      const result = printerChosen({
        where: 'send', from, to: target && target.printer ? target.printer : 'download', nozzle: state.plate.nozzle,
        fitted: p ? p.nozzle ?? null : null, outcome: value.outcome, slice: lastDone ? lastDone.slice : null,
      });
      if (result && typeof result.catch === 'function') result.catch(() => {});
    } catch { /* a line that cannot be sent never disturbs the step */ }
  }

  // choiceView(v): the printer choice for the model, or null (see createSending's comment).
  function choiceView(v) {
    if (!listMode()) return null;
    const state = store.get();
    const c = contextOf(state);
    const catalog = c.catalogPrinters;
    const { target, nozzle, targetGone } = state.plate;
    const entries = choiceEntries(c);
    const supportedPrinters = supportedOf(c.printers, catalog);
    const rows = printerMenuRows(entries, c.configurations);
    const current = entryFor(entries, target, c.group, c);
    if (pending && !entries.some((e) => entryKey(e) === entryKey(pending.entry))) setPending(null, { later: true });
    const entry = pending ? pending.entry : current;
    noteDone();
    const done = doneSlice();
    const slicedKey = lastDone ? lastDone.key : null;
    const lines = {};
    const noPrinter = supportedPrinters.length ? null : noPrinterLines(c.printers);
    // no supported printer: the built heading with the two lines, and no link
    if (noPrinter && v && v.kind === 'unpaired') v.message = { kind: 'warn', what: T.NO_PRINTER_WHAT, todo: noPrinter[0], more: [noPrinter[1]], link: null, download: false };
    const base = {
      rows, chosen: entry ? entryKey(entry) : null, single: entries.length < 2, label: entry ? entryName(entry) : null,
      nozzleLines: entry && nozzle ? nozzleLinesOf(entry, nozzle, buildPlateOf(state)) : [], lines, noPrinter,
      download: Boolean(noPrinter || (entry && entry.type)), holdsCard: false, sendOff: false, printer: entry && entry.printer ? entry.printer.id : null,
      held: Boolean(pending), configuration: entry ? entry.configuration : null,
    };
    if (!entry || !nozzle || !slicedKey) return base;
    const type = typeOf(entry, nozzle, catalog);
    const key = entryKey(entry);
    const same = !type.reason && sliceKey(type) === slicedKey;
    const prevEntry = pending ? current : (previous ? entryFor(entries, previous.target, previous.group, c) : null);
    const backAction = prevEntry && entryKey(prevEntry) !== key ? { label: S.GO_BACK_TO(entryName(prevEntry)), run: () => goBack() } : null;
    // a change that asks for work
    let value = same ? changeOutcome({ entry, nozzle, catalog, slicedKey }) : null;
    if (!same) {
      const nk = nozzleKeyOf(nozzle);
      const waiting = waitingFor(state);
      const asked = { key, nozzleKey: nk, slicedKey, waiting };
      const isAsked = (o) => Boolean(o) && o.key === key && o.nozzleKey === nk && o.slicedKey === slicedKey && o.waiting === waiting;
      if (isAsked(outcome)) value = outcome.value;
      // (not before the configuration of a printer of another one has been read: until then the line
      // is not known, and only going back is offered; a nozzle the printer type lacks needs none of it)
      else if (!isAsked(working) && (type.reason || !configurationComing(state) || waiting)) {
        working = asked;
        workOut(state, entry, slicedKey).then((worked) => {
          if (working !== asked) return;
          working = null;
          outcome = { ...asked, value: worked };
          tellChosenLine(store.get(), worked, key);
          tell();
        });
      }
    } else if (previous) {
      // a change that needs no work: told, and nothing to go back to
      tellChosenLine(state, value, key);
      previous = null;
    }
    const gone = targetGone && targetGone.name ? targetGoneLine(targetGone, entryName(entry)) : null;
    if (!same) {
      base.holdsCard = true;
      base.sendOff = true;
      const name = entryName(entry);
      const actions = [];
      if (value) {
        if (value.kind === 'no_nozzle' || value.kind === 'settings') actions.push({ label: S.CHANGE_SETTINGS, run: () => { commitPending(); goTo('settings'); } });
        if (value.kind === 'layout') actions.push({ label: S.LAY_OUT_FOR(name), primary: true, run: () => layOutFor(name, prevEntry) });
        if (value.kind === 'slice') actions.push({ label: S.SLICE_FOR(name), primary: true, run: () => goTo('preview') });
      }
      if (backAction) actions.push(backAction);
      const texts = value ? (value.lines ?? [value.line]) : [];
      if (gone || texts.length || actions.length) {
        lines.change = { kind: value && value.kind === 'slice' ? 'info' : 'warn', what: gone ?? texts[0] ?? null, todo: (gone ? texts : texts.slice(1)).join(' ') || null, actions };
      }
      return base;
    }
    if (gone) lines.change = { kind: 'info', what: gone, todo: null, actions: [] };
    if (entry.type) return base;
    // the chosen printer, sliced for: its nozzle's line, the free-printer line, the warning
    const p = entry.printer;
    if (done) {
      const n = nozzleLineOf(p, nozzle, catalog);
      if (n && n.kind === 'flow_unknown') lines.grey = { text: n.grey };
      else if (n) {
        base.sendOff = true;
        lines.nozzle = {
          kind: 'warn', what: n.what, todo: n.todo,
          actions: n.instead ? [{ label: n.instead.label, run: () => sliceInstead(n.instead.nozzle) }] : [],
        };
      }
      const free = freeLineOf(p, supportedPrinters, { nozzle, catalog, slicedKey });
      if (free) lines.free = { kind: 'info', what: free.what, todo: null, actions: [{ label: free.label, run: () => choosePrinter(`p:${free.printer}`) }] };
    }
    const warning = signedWarningOf(p);
    if (warning) lines.warning = { kind: 'warn', what: warning.what, todo: warning.todo, link: warning.link, actions: [] };
    if (v && v.kind === 'busy') {
      v.line = S.PRINTING_LINE(p.name);
      v.lineTodo = S.DOES_NOT_QUEUE;
    }
    if (v && v.clearLine && isConnected(p)) {
      const connectors = state.printers && Array.isArray(state.printers.connectors) ? state.printers.connectors.length : 0;
      v.clearLine = { ...v.clearLine, strong: plateClearOf(p, connectors) };
    }
    return base;
  }

  // choosePrinter(key): another row of the printer choice becomes the plate's target, the nozzle
  // chosen staying; the target before is kept for Go back until the change needs no more work.
  function choosePrinter(key) {
    const state = store.get();
    if (!listMode()) return;
    const c = contextOf(state);
    const entries = choiceEntries(c);
    const entry = entries.find((e) => entryKey(e) === key);
    const now = entryFor(entries, state.plate.target, c.group, c);
    if (!entry) return;
    if (now && entryKey(now) === key) {
      if (pending) { setPending(null); tell(); }
      return;
    }
    const back = previous ? entryFor(entries, previous.target, previous.group, c) : null;
    if (back && entryKey(back) === key) { setPending(null); goBack(); return; }
    // the nozzle chosen stays: a printer type with no such nozzle is held, not written (`pending`)
    if (state.plate.nozzle && typeOf(entry, state.plate.nozzle, c.catalogPrinters).reason === 'nozzle_not_in_catalog') {
      setPending({ entry });
      choiceView(null);
      tell();
      return;
    }
    setPending(null);
    if (!previous && state.plate.target) previous = before(state);
    // the nozzle chosen stays across the change, so it no longer follows a printer's report
    store.set({
      group: entry.configuration,
      plate: { target: targetOfEntry(entry), nozzle: state.plate.nozzle ?? entry.nozzle ?? null, nozzlePreselected: !state.plate.nozzle, targetGone: null },
    });
    // the change's outcome is worked out at once, whoever draws it
    choiceView(null);
    tell();
  }
  // Lay out for: the Layout step opens with its line "Laid out for <name>, chosen on the Send step."
  // and Go back to the printer before (layout.js draws it from the store's plate `laidOutFor`), until
  // a sliced file is made for the plate (noteDone).
  function layOutFor(name, prevEntry) {
    const back = previous ?? null;
    if (back && prevEntry) store.set({ plate: { laidOutFor: { name, fromName: entryName(prevEntry), from: back } } });
    goTo('layout');
  }
  // The plate's target with its configuration and the nozzle chosen before a change of printer, for
  // Go back.
  function before(state) {
    return { group: state.group, target: state.plate.target, nozzle: state.plate.nozzle, nozzlePreselected: state.plate.nozzlePreselected === true, ...buildPlateKept(state) };
  }
  const buildPlateKept = ({ plate }) => ({ buildPlate: plate.buildPlate ?? null, buildPlateFor: plate.buildPlateFor ?? null });
  // Change settings on a printer type with no such nozzle: the held change is written, the target
  // before kept for Go back; the plate's target then settles to that printer type's own nozzle,
  // which the Settings step shows to be chosen.
  function commitPending() {
    if (!pending) return;
    const { entry } = pending;
    pending = null;
    const state = store.get();
    if (!previous && state.plate.target) previous = before(state);
    store.set({ group: entry.configuration, plate: { target: targetOfEntry(entry), heldTarget: null, targetGone: null } });
  }
  function goBack() {
    if (pending) { setPending(null); tell(); return; }
    if (!previous) return;
    const back = previous;
    previous = null;
    store.set({ group: back.group, plate: { target: back.target, nozzle: back.nozzle, nozzlePreselected: back.nozzlePreselected, targetGone: null, ...buildPlateKept({ plate: back }) } });
    tell();
  }
  function sliceInstead(nozzle) {
    const state = store.get();
    tellChosenLine(state, { outcome: 'slice_instead' }, `instead ${nozzleKeyOf(nozzle)}`);
    store.set({ plate: { nozzle, nozzlePreselected: false, targetGone: null } });
    goTo('preview');
  }

  // The filament source chosen under "Print from" (PR-14): the user's pick while its source is
  // listed and choosable, else the relay's preselection while that one is; null when neither, and
  // Send then waits for a choice. The source itself, or null.
  const choosable = (v, key) => (v.sources ? v.sources.find((s) => s.key === key && s.choosable) ?? null : null);
  const choiceOf = (v, slice) => {
    if (!v.sources) return null;
    return (picked && picked.slice === slice ? choosable(v, picked.key) : null) ?? choosable(v, v.preselected);
  };

  // The page's line source_chosen for a pick of `source` on the sliced plate `slice` (see
  // createSending's comment): nothing for the preselection, which forgets the last line told.
  function tellChosen(v, slice, source) {
    if (source.key === v.preselected) { told = null; return; }
    const key = `${slice} ${v.preselected} ${source.key}`;
    if (key === told) return;
    told = key;
    const shown = v.preselected === null ? null : v.sources.find((s) => s.key === v.preselected) ?? null;
    try {
      const result = sourceChosen({ preselected: shown ? shown.place : null, picked: source.place, slice });
      if (result && typeof result.catch === 'function') result.catch(() => {});
    } catch { /* a line that cannot be sent never disturbs the step */ }
  }

  function model() {
    const built = view();
    // the printer choice changes two built lines (the Printing line, the plate-clear line naming
    // the printer connector), on a copy
    const v = built === NONE ? built : { ...built };
    const choice = choiceView(v === NONE ? null : v);
    const slice = doneSlice();
    const source = choiceOf(v, slice);
    const waitsForChoice = Boolean(v.sources) && !source;
    const downloadOnly = Boolean(choice && choice.download);
    const effective = v.kind === 'none' || v.kind === 'unpaired' || downloadOnly ? 'download' : action;
    const caret = v.caret && !downloadOnly;
    const live = liveFor(choice ? choice.printer : null);
    let button;
    if (effective === 'download') button = { label: DOWNLOAD, disabled: !slice, caret };
    else if (live) button = { label: live.label, disabled: true, caret };
    else if (sent && v.kind !== 'mine') button = { label: T.MINE_BUTTON.sending, disabled: true, caret };
    else button = { label: v.label, disabled: !slice || v.sendOff || waitsForChoice || busy || rateTimer !== null || Boolean(choice && choice.sendOff), caret };
    // a change held for a nozzle its printer type lacks: the button, off, names the row chosen
    if (choice && choice.held && button.label === v.label) button = { ...button, label: T.SEND_TO(choice.label), disabled: true };
    return {
      printerChoice: choice,
      view: v,
      choice: source ? source.key : null,
      warning: source ? source.warning : null,
      action: effective,
      button,
      menu: caret ? [{ action: 'send', label: T.SEND_TO(v.name) }, { action: 'download', label: DOWNLOAD }] : [],
      busy,
      sent,
      following: Boolean(live),
      refusal: refusal ? sentenceOf(refusal.report) : null,
      refusalReport: refusal ? refusal.report : null,
      error: error ? error.report : null,
    };
  }

  function accepted(slice, delivery, to) {
    if (doneSlice() !== slice) return;
    sent = { slice, delivery };
    if (printing) printing.sent(slice, delivery, to);
    tell();
    // the button says Sending… until the printer's status shows the plate
    printerStatus.refresh().then(() => {
      if (sent && sent.delivery === delivery) { sent = null; tell(); }
    });
  }

  async function send() {
    const slice = doneSlice();
    if (!slice || busy || rateTimer !== null || sent || liveFor(chosenPrinterId())) return { ok: false };
    const v = view();
    if (v.kind !== 'ready') return { ok: false };
    // with "Print from" shown the send names the source chosen; without it, as before
    const source = choiceOf(v, slice);
    if (v.sources && !source) return { ok: false };
    const json = source ? { slice, print_from: source.place } : { slice };
    // read from the printers list, the send names the chosen printer
    const named = listMode() ? model().printerChoice : null;
    if (named && named.sendOff) return { ok: false };
    const printerId = named && named.printer ? named.printer : null;
    if (printerId) json.printer = printerId;
    busy = true;
    refusal = null;
    error = null;
    tell();
    let attempts = 0;
    let answer;
    // the configuration of the printer named; the page's own for a front server of before
    const group = printerId ? named.configuration : store.get().group;
    try {
      answer = await api.post(SEND, { json, group, onAttempt: () => { attempts += 1; } });
      if (!answer.ok && answer.report && answer.report.code === 'delivery.job_in_flight' && attempts > 1) {
        // the first send's answer was lost: its delivery job may be the live one
        const mine = await api.get(MINE, { group });
        const lives = mine.ok && mine.body ? [mine.body.live, ...(mine.body.lives ?? [])] : [];
        const live = lives.find((job) => job && job.slice === slice && (!job.configuration || job.configuration === group));
        if (live) answer = { ok: true, status: 202, body: { delivery: live } };
      }
    } finally {
      busy = false;
    }
    if (answer.ok) {
      const delivery = answer.body && answer.body.delivery;
      // the user's last printer, where the parts after these start
      if (printerId) store.set({ lastPrinters: [printerId] });
      liveOn = printerId;
      accepted(slice, delivery, { printer: printerId, configuration: group });
      tell();
      return { ok: true, delivery };
    }
    const { report } = answer;
    if (answer.stopped || !report) { tell(); return { ok: false }; }
    // a printer a user removed leaves every menu at once
    if (report.code === 'delivery.printer_was_removed' && printersListOf(store)) {
      printersListOf(store).dropped(report.where && typeof report.where.printer === 'string' ? report.where.printer : printerId);
    }
    // the limit is the user's, so its wait is taken even when the plate changed meanwhile
    if (doneSlice() === slice || report.code === 'delivery.rate_limited') {
      if (AGAIN_FROM_PREVIEW.has(report.code)) slicing.expire(report, slice);
      else if (report.code === 'delivery.rate_limited') {
        // the limit is the user's: its sentence outlives the plate and the group, and ends with the wait
        error = { slice, report, limit: true };
        const s = answer.retryAfterS > 0 ? answer.retryAfterS : PAIRING_RATE_LIMIT_FALLBACK_S;
        rateTimer = clock.after(s * 1000, () => {
          rateTimer = null;
          if (error && error.report === report) error = null;
          tell();
        });
      } else if (report.code.startsWith('delivery.') && answer.status === 409) refusal = { slice, report, sawBlocked: false };
      else error = { slice, report };
    }
    printerStatus.refresh();
    tell();
    return { ok: false };
  }

  // The plate is no longer this sliced plate: what was said of it goes.
  slicing.subscribe(() => {
    const slice = doneSlice();
    let changed = noteDone(true);
    if (picked && picked.slice !== slice) { picked = null; changed = true; }
    for (const held of ['refusal', 'error', 'sent']) {
      const value = { refusal, error, sent }[held];
      if (value && value.slice !== slice && !value.limit) {
        if (held === 'refusal') refusal = null;
        if (held === 'error') error = null;
        if (held === 'sent') sent = null;
        changed = true;
      }
    }
    if (changed) tell();
  });

  // the button follows the followed delivery job's stage
  if (printing) printing.subscribe(() => tell());
  // a sliced file already shown when the step is made
  noteDone();

  store.subscribe((state, before) => {
    if (before && (state.group !== before.group || (state.plate.target?.printer ?? null) !== (before.plate.target?.printer ?? null))) {
      // what was said of a send was said of the printer before; the rate limit is the user's
      refusal = null;
      if (error && !error.limit) error = null;
      sent = null;
    }
    if (before && state.printerStatus === before.printerStatus
      && (state.printers !== before.printers || state.plate.target !== before.plate.target || state.plate.nozzle !== before.plate.nozzle
        || state.plate.buildPlate !== before.plate.buildPlate || state.catalogEntries !== before.catalogEntries || state.group !== before.group || state.configurations !== before.configurations
        || state.configurationWaiting !== before.configurationWaiting || state.configurationOf !== before.configurationOf)) { tell(); return; }
    if (!before || state.printerStatus === before.printerStatus) return;
    // a chosen source the printer no longer reports as choosable is forgotten: the preselection
    // stands in its place, also should the source come back. An answer without the sources (a
    // status not yet asked for this plate, or a printer that cannot take a plate now) keeps it.
    const v = view();
    if (picked && v.sources && !choosable(v, picked.key)) picked = null;
    // a refusal goes once the printer, having been unable to take a plate, can take one again
    if (refusal) {
      if (v.kind !== 'ready') refusal.sawBlocked = true;
      else if (refusal.sawBlocked) refusal = null;
    }
    tell();
  });

  return {
    model,
    // choosePrinter(key): a row of the printer choice picked (`p:<printer id>` or a printer type's
    // `d:<configuration>|<printer>|<nozzle_flow>`)
    choosePrinter,
    choose(next) {
      if ((next === 'send' || next === 'download') && next !== action) { action = next; tell(); }
    },
    send,
    // pick(key): the filament source chosen under "Print from", by its key (printer-model.js's
    // placeKey); one that is not listed or cannot be chosen changes nothing.
    pick(key) {
      const v = view();
      const slice = doneSlice();
      const source = slice ? choosable(v, key) : null;
      if (!source || (picked && picked.slice === slice && picked.key === key)) return;
      picked = { slice, key };
      tellChosen(v, slice, source);
      tell();
    },
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
  };
}

