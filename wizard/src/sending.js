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
import { PAIRING_RATE_LIMIT_FALLBACK_S } from './page-constants.js';
import { groupName, sentenceOf } from './pairing.js';
import { hoursMinutes, timeOfDay } from './printer-model.js';
import * as T from './printer-sentences.js';
import { DOWNLOAD } from './result-sentences.js';

const SEND = '/api/printer/deliveries';
const MINE = '/api/printer/mine';
const AGAIN_FROM_PREVIEW = new Set(['front.slice_unknown', 'front.sliced_file_expired']);
const known = (v) => v !== null && v !== undefined;

const NONE = Object.freeze({
  kind: 'none', name: null, caret: false, sendOff: false, label: DOWNLOAD,
  clearLine: null, message: null, busy: null, line: null,
});

// The words of the button while the user's own plate is on its way or printing (decision 37).
function mineLabel(state) {
  if (state === 'sending' || state === 'starting') return T.MINE_BUTTON.sending;
  if (state === 'heating') return T.MINE_BUTTON.heating;
  if (state === 'waiting_for_person') return T.MINE_BUTTON.waiting;
  return T.MINE_BUTTON.printing;
}

// The busy card (decision 41): whose plate, what it is, how far and when it should finish, as of
// the answer, or of the last news for a print gone quiet.
function busyCard(printer, { answeredAt, time }) {
  const { state, name, current: c } = printer;
  let title;
  if (!c.from_penguinslicer) title = T.BUSY_AT_PRINTER(name);
  else if (c.sender && c.sender.you === true) {
    // the user's own other plate, sent from another tab or browser
    if (state === 'sending' || state === 'starting') title = T.BUSY_RECEIVING_YOURS(name);
    else if (state === 'waiting_for_person') title = T.BUSY_WAITING_YOURS(name);
    else title = T.BUSY_PRINTING_YOURS(name);
  } else {
    const who = c.sender && c.sender.name ? c.sender.name : T.SOMEONE;
    if (state === 'sending' || state === 'starting') title = T.BUSY_RECEIVING_FROM(name, who);
    else if (state === 'waiting_for_person') title = T.BUSY_WAITING_FOR(name, who);
    else title = T.BUSY_PRINTING_FOR(name, who);
  }
  const asOf = c.stale && known(c.stale_age_s) ? answeredAt - c.stale_age_s * 1000 : answeredAt;
  const cells = [];
  if (state === 'sending' && known(c.sent_percent)) cells.push([`${Math.floor(c.sent_percent)}%`, T.CELL.sent]);
  if (known(c.percent)) cells.push([`${Math.floor(c.percent)}%`, T.CELL.done]);
  if (known(c.layer) && known(c.total_layers)) cells.push([T.LAYER_OF(c.layer, c.total_layers), T.CELL.layer]);
  if (known(c.remaining_min)) {
    cells.push([hoursMinutes(c.remaining_min), T.CELL.timeLeft], [time(asOf + c.remaining_min * 60_000), T.CELL.finish]);
  }
  const late = state === 'waiting_for_person' && (c.waiting_label || c.at_the_printer)
    ? [c.waiting_label, c.at_the_printer].filter(Boolean).join('. ').replace(/\.\./g, '.') : null;
  return { title, description: c.from_penguinslicer ? c.description ?? null : null, cells, late, line: T.NOTHING_QUEUES };
}

// sendView(printerStatus, {now, group, filament, offsetMin, elsewhere}): what the Send step shows of
// the printer: {kind, name, caret, sendOff, label, clearLine, message, busy, line}. kind is 'none'
// (no status the page can show, or a front server of phase 2: the step as phase 2 drew it),
// 'unpaired', 'ready' (Send offered, under the plate-clear line), 'waiting' (not heard from yet),
// 'offline', 'unreachable', 'not_understood', 'busy' (another user's plate, a print started at the
// printer, or the user's own other plate), 'mine' (the user's own plate: the button follows its
// stage) or 'held' (a state of a print with no print the page can show). `elsewhere(delivery)` says
// whether the user's own delivery job `delivery` is known to be another plate's (printing.js's
// `elsewhere`): its print is then the busy card in the user's own words. A followed print's rows
// win over Offline and the rest.
export function sendView(status, { now, group, filament, offsetMin, elsewhere = () => false } = {}) {
  if (!status || !status.offered || !status.printer) return NONE;
  const p = status.printer;
  const answeredAt = status.answeredAt ?? now;
  const time = (ms) => timeOfDay(ms, offsetMin ?? new Date(ms).getTimezoneOffset());
  if (p.state === 'no_printer') {
    return {
      ...NONE, kind: 'unpaired',
      message: { kind: 'warn', what: T.NO_PRINTER_WHAT, todo: T.NO_PRINTER_TODO(group || T.YOUR_GROUP), pairLink: T.PAIR_A_PRINTER, after: T.MEANWHILE, download: false },
    };
  }
  const view = (kind, more = {}) => ({ ...NONE, kind, name: p.name, caret: true, sendOff: true, label: T.SEND_TO(p.name), ...more });
  const c = p.current;
  if (c && c.sender && c.sender.you && !elsewhere(c.delivery)) return view('mine', { label: mineLabel(p.state) });
  if (c) return view('busy', { busy: busyCard(p, { answeredAt, time }) });
  const amber = (what, todo) => ({ kind: 'warn', what, todo, pairLink: null, after: null, download: true });
  switch (p.state) {
    case 'free':
    case 'failed':
      return view('ready', { sendOff: false, clearLine: { strong: T.CLEAR_PLATE, rest: T.CLEAR_PLATE_REST(filament) } });
    case 'not_heard_from': return view('waiting', { line: T.WAITING_TO_HEAR(p.name) });
    case 'offline': {
      const minutes = Math.floor(((p.silent_for_s ?? 0) + Math.max(0, (now - answeredAt) / 1000)) / 60);
      return view('offline', { message: amber(T.OFFLINE_WHAT(p.name, minutes, p.silent_at_least === true), T.OFFLINE_TODO) });
    }
    case 'unreachable': return view('unreachable', { message: amber(T.UNREACHABLE_WHAT(p.name), T.UNREACHABLE_TODO) });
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
//                 where the button is (a rate limit, a fault of the page, a code not listed)
//   choose(action) the caret's menu: changes what the button does, never acts
//   send()        resolves to {ok, delivery?}
//   subscribe(listener)
//   `printing` (printing.js, phase 5 item 6): told each accepted send, which it follows on the print
//   card; while the delivery job it follows has not ended, the button follows its stage
//   (`following` true). None: an accepted send shows only "Sending…" until the status answers.
export function createSending({ api, clock, store, slicing, printerStatus, offsetMin, printing = null }) {
  const listeners = new Set();
  let action = 'send';
  let busy = false;
  let refusal = null;       // {slice, report, sawBlocked}: shown until the printer can take a plate again
  let error = null;         // {slice, report}
  let rateTimer = null;
  let sent = null;          // {slice, delivery}
  let group = store.get().group;

  const tell = () => { for (const listener of [...listeners]) listener(); };
  const doneSlice = () => {
    const m = slicing.model();
    return m.kind === 'done' ? m.slice : null;
  };
  const view = () => {
    const state = store.get();
    return sendView(state.printerStatus, {
      now: clock.now(), group: groupName(state), filament: state.plate.filament, offsetMin,
      // (a send of this page's just accepted is never another plate's, also before it is
      // followed: printing.js's `elsewhere` holds that rule)
      elsewhere: printing && printing.elsewhere ? (delivery) => printing.elsewhere(delivery) : undefined,
    });
  };

  function model() {
    const v = view();
    const slice = doneSlice();
    const effective = v.kind === 'none' || v.kind === 'unpaired' ? 'download' : action;
    const live = printing ? printing.live() : null;
    let button;
    if (effective === 'download') button = { label: DOWNLOAD, disabled: !slice, caret: v.caret };
    else if (live) button = { label: live.label, disabled: true, caret: v.caret };
    else if (sent && v.kind !== 'mine') button = { label: T.MINE_BUTTON.sending, disabled: true, caret: v.caret };
    else button = { label: v.label, disabled: !slice || v.sendOff || busy || rateTimer !== null, caret: v.caret };
    return {
      view: v,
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
    if (!slice || busy || rateTimer !== null || sent || (printing && printing.live()) || view().kind !== 'ready') return { ok: false };
    busy = true;
    refusal = null;
    error = null;
    tell();
    let attempts = 0;
    let answer;
    try {
      answer = await api.post(SEND, { json: { slice }, onAttempt: () => { attempts += 1; } });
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
      tell();
      return;
    }
    if (!before || state.printerStatus === before.printerStatus) return;
    // a refusal goes once the printer, having been unable to take a plate, can take one again
    if (refusal) {
      if (view().kind !== 'ready') refusal.sawBlocked = true;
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
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
  };
}

