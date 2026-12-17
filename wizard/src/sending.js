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
import { PAIRING_GUIDE, filamentSourcesOf, forPlateOf, placeKey } from './printer-model.js';
import * as T from './printer-sentences.js';
import { DOWNLOAD } from './result-sentences.js';

const SEND = '/api/printer/deliveries';
const MINE = '/api/printer/mine';
const AGAIN_FROM_PREVIEW = new Set(['front.slice_unknown', 'front.sliced_file_expired']);

// Whether a source's material and colour were not read from its spool: a spool in it, a material
// reported, and no tag read (`identified` false). They were set on the printer's screen, or are the
// printer's own default; the page cannot tell which, and marks such a source quietly. The relay's
// rules treat it as a tagged one.
export const notReadFromSpool = (s) => !s.identified && !s.empty && s.material !== null;

const NONE = Object.freeze({
  kind: 'none', name: null, caret: false, sendOff: false, label: DOWNLOAD,
  clearLine: null, message: null, line: null, sources: null, preselected: null, case: null,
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
      message: { kind: 'warn', what: T.NO_PRINTER_WHAT, todo: null, link: { text: T.NO_PRINTER_LINK, href: PAIRING_GUIDE }, download: false },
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
export function createSending({ api, clock, store, slicing, printerStatus, offsetMin, printing = null, newsWindowMs = NEWS_WINDOW_MS, sourceChosen = () => {} }) {
  const listeners = new Set();
  let action = 'send';
  let busy = false;
  let refusal = null;       // {slice, report, sawBlocked}: shown until the printer can take a plate again
  let error = null;         // {slice, report}
  let rateTimer = null;
  let sent = null;          // {slice, delivery}
  let picked = null;        // {slice, key}: the filament source the user chose under "Print from"
  let told = null;          // `slice preselected picked` of the last source_chosen told, or null
  let group = store.get().group;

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
    const v = view();
    const slice = doneSlice();
    const source = choiceOf(v, slice);
    const waitsForChoice = Boolean(v.sources) && !source;
    const effective = v.kind === 'none' || v.kind === 'unpaired' ? 'download' : action;
    const live = printing ? printing.live() : null;
    let button;
    if (effective === 'download') button = { label: DOWNLOAD, disabled: !slice, caret: v.caret };
    else if (live) button = { label: live.label, disabled: true, caret: v.caret };
    else if (sent && v.kind !== 'mine') button = { label: T.MINE_BUTTON.sending, disabled: true, caret: v.caret };
    else button = { label: v.label, disabled: !slice || v.sendOff || waitsForChoice || busy || rateTimer !== null, caret: v.caret };
    return {
      view: v,
      choice: source ? source.key : null,
      warning: source ? source.warning : null,
      action: effective,
      button,
      menu: v.caret ? [{ action: 'send', label: T.SEND_TO(v.name) }, { action: 'download', label: DOWNLOAD }] : [],
      busy,
      sent,
      following: Boolean(live),
      refusal: refusal ? sentenceOf(refusal.report) : null,
      refusalReport: refusal ? refusal.report : null,
      error: error ? error.report : null,
    };
  }

  function accepted(slice, delivery) {
    if (doneSlice() !== slice) return;
    sent = { slice, delivery };
    if (printing) printing.sent(slice, delivery);
    tell();
    // the button says Sending… until the printer's status shows the plate
    printerStatus.refresh().then(() => {
      if (sent && sent.delivery === delivery) { sent = null; tell(); }
    });
  }

  async function send() {
    const slice = doneSlice();
    if (!slice || busy || rateTimer !== null || sent || (printing && printing.live())) return { ok: false };
    const v = view();
    if (v.kind !== 'ready') return { ok: false };
    // with "Print from" shown the send names the source chosen; without it, as before
    const source = choiceOf(v, slice);
    if (v.sources && !source) return { ok: false };
    const json = source ? { slice, print_from: source.place } : { slice };
    busy = true;
    refusal = null;
    error = null;
    tell();
    let attempts = 0;
    let answer;
    try {
      answer = await api.post(SEND, { json, onAttempt: () => { attempts += 1; } });
      if (!answer.ok && answer.report && answer.report.code === 'delivery.job_in_flight' && attempts > 1) {
        // the first send's answer was lost: its delivery job may be the live one
        const mine = await api.get(MINE);
        const live = mine.ok && mine.body ? mine.body.live : null;
        if (live && live.slice === slice) answer = { ok: true, status: 202, body: { delivery: live } };
      }
    } finally {
      busy = false;
    }
    if (answer.ok) {
      const delivery = answer.body && answer.body.delivery;
      accepted(slice, delivery);
      tell();
      return { ok: true, delivery };
    }
    const { report } = answer;
    if (answer.stopped || !report) { tell(); return { ok: false }; }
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
    let changed = false;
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

  store.subscribe((state, before) => {
    if (state.group !== group) {
      group = state.group;
      refusal = null;
      if (error && !error.limit) error = null;
      sent = null;
      picked = null;
      told = null;
      tell();
      return;
    }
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

