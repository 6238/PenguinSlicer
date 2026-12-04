// Pairing and unpairing (wizard/README-details.md, "Pairing a printer"), apart from their drawing
// (panel/printer-icon.js): the pairing form's POST /api/printer/pairing and each of its answers,
// the recovery after a lost answer, the wait of a rate limit, and Unpair this printer's
// DELETE /api/printer/pairing with its refusal. Every sentence of a refusal is printer delivery's
// (or the front server's), shown as it is; the page's own are in printer-sentences.js.
//
// The code is sent as typed, trimmed: the front server and the relay read it as printer delivery
// does (spaces and hyphens dropped, small letters as capitals, O as 0, I and L as 1), so the page
// never reads it itself. A pairing whose answer was lost is sent again by the module that makes
// every request; when that resend meets the wrong-code answer (the connector collected its token
// meanwhile, so the code is no longer offered), the page asks GET /api/printer and shows the
// success if the group now has a printer.
import { PAIRING_RATE_LIMIT_FALLBACK_S } from './page-constants.js';
import { isPrinter } from './printer-model.js';
import * as T from './printer-sentences.js';
import { badAnswer } from './sentences.js';

const PATH = '/api/printer/pairing';
const WRONG_CODE = 'delivery.pairing_code_unknown';
const ALREADY_PAIRED = 'delivery.already_paired';
const RATE_LIMITED = 'delivery.rate_limited';
const UNPAIR_WHILE_PRINTING = 'delivery.unpair_while_printing';

// A refusal as one line under its control: what happened, then what to do.
export const sentenceOf = (report) => (report.remedy ? `${report.message} ${report.remedy}` : report.message);

// The current group's name, as GET /api/me gave it, for the page's own sentences.
export function groupName(state) {
  const group = (state.groups ?? []).find((g) => g && g.id === state.group);
  return group && typeof group.name === 'string' && group.name ? group.name : T.YOUR_GROUP;
}

// Whether a print PenguinSlicer follows is going on: a delivery job of the group has not ended.
export function followedPrint(printer) {
  return Boolean(printer && printer.current && printer.current.from_penguinslicer === true);
}

// unpairModel(printer, refused): Unpair this printer, {off, line, refused}: off while a print
// PenguinSlicer follows is going on, with its line, and while a refusal of an unpairing stands, with
// that refusal's sentence in place of the line.
export function unpairModel(printer, refused) {
  const following = followedPrint(printer);
  return {
    off: following || Boolean(refused),
    line: following && !refused ? T.UNPAIR_WHILE_PRINTING(printer.name) : null,
    refused: refused ? sentenceOf(refused) : null,
  };
}

// createPairing({api, clock, store, panel, printerStatus}):
//   model()        {busy, off, error, unpairBusy, unpairRefused}: the form busy with a pairing,
//                  off (busy, or waiting out a rate limit), the line under the field; an unpairing
//                  under way, and the refusal of the last one (an error report)
//   canPair(code)  whether the field holds a letter or a digit, so that Pair may be pressed
//   pair(code)     resolves to {ok}: true once the group is paired (a notification says so)
//   typed()        the field changed: its line goes, unless a rate limit's wait is running
//   unpair()       resolves to {ok}: true once unpaired; the confirmation is the caller's
//   detailsClosed() the printer details closed: an unpairing's refusal goes with them, except a
//                  rate limit's, which goes when its wait ends
//   subscribe(listener)
export function createPairing({ api, clock, store, panel, printerStatus }) {
  const listeners = new Set();
  let busy = false;
  let error = null;               // the line under the field
  let waitTimer = null;           // a rate limit's wait
  let unpairBusy = false;
  let unpairRefused = null;
  let unpairTimer = null;         // a rate limit's wait on unpairing: its refusal stays until it ends
  let group = store.get().group;

  const tell = () => { for (const listener of [...listeners]) listener(); };
  const waiting = () => waitTimer !== null;
  // An answer about the group that was current when it was asked, after a change of group: it is
  // not about the printer on the icon now, so the page takes nothing of it and asks the current
  // group's status instead. A rate limit is the user's, not the group's, so its wait is kept.
  const limited = (answer) => !answer.ok && Boolean(answer.report) && answer.report.code === RATE_LIMITED;
  function moved(asked) {
    if (store.get().group === asked) return false;
    printerStatus.refresh();
    return true;
  }

  function paired(printer) {
    panel.notify({ kind: 'ok', what: T.PAIRED(printer.name, groupName(store.get())), key: 'paired' });
  }

  function rateLimited(answer) {
    if (waitTimer !== null) clock.cancel(waitTimer);
    const s = answer.retryAfterS > 0 ? answer.retryAfterS : PAIRING_RATE_LIMIT_FALLBACK_S;
    error = sentenceOf(answer.report);
    waitTimer = clock.after(s * 1000, () => { waitTimer = null; error = null; tell(); });
  }

  async function pair(code) {
    const typed = String(code ?? '').trim();
    if (busy || waiting() || !canPair(typed)) return { ok: false };
    busy = true;
    error = null;
    tell();
    let attempts = 0;
    const asked = group;
    try {
      const answer = await api.post(PATH, { json: { code: typed }, onAttempt: () => { attempts += 1; } });
      if (!limited(answer) && moved(asked)) return { ok: false };
      if (answer.ok) {
        const printer = answer.body && answer.body.printer;
        if (isPrinter(printer)) {
          printerStatus.show(printer);
          paired(printer);
          printerStatus.quickly();
          printerStatus.refresh();
          return { ok: true };
        }
        // a 201 whose printer the page cannot read: the status says whether the group is paired
        const shown = await printerStatus.refresh();
        if (store.get().group !== asked) return { ok: false };
        const now = shown && shown.printer;
        if (now && now.state !== 'no_printer') { paired(now); printerStatus.quickly(); return { ok: true }; }
        error = sentenceOf(badAnswer(PATH, answer.status, JSON.stringify(answer.body ?? null)));
        return { ok: false };
      }
      const { report } = answer;
      if (answer.stopped || !report) return { ok: false };
      if (report.code === WRONG_CODE && attempts > 1) {
        // the answer to the first send was lost: the group may be paired by it
        const shown = await printerStatus.refresh();
        // the status came back about another group: it says nothing of this pairing
        if (store.get().group !== asked) return { ok: false };
        const printer = shown && shown.printer;
        if (printer && printer.state !== 'no_printer') { paired(printer); printerStatus.quickly(); return { ok: true }; }
      }
      if (report.code === RATE_LIMITED) rateLimited(answer);
      else error = sentenceOf(report);
      if (report.code === ALREADY_PAIRED) printerStatus.refresh();
      return { ok: false };
    } finally {
      busy = false;
      tell();
    }
  }

  function canPair(code) {
    return /[A-Za-z0-9]/.test(String(code ?? ''));
  }

  async function unpair() {
    if (unpairBusy || unpairTimer !== null) return { ok: false };
    unpairBusy = true;
    unpairRefused = null;
    tell();
    const asked = group;
    try {
      const answer = await api.request('DELETE', PATH);
      if (!limited(answer) && moved(asked)) return { ok: false };
      if (answer.ok) {
        printerStatus.show(answer.body && answer.body.printer);
        printerStatus.refresh();
        return { ok: true };
      }
      if (answer.stopped || !answer.report) return { ok: false };
      const report = answer.report;
      unpairRefused = report;
      if (report.code === UNPAIR_WHILE_PRINTING) printerStatus.refresh();
      if (report.code === RATE_LIMITED) {
        const s = answer.retryAfterS > 0 ? answer.retryAfterS : PAIRING_RATE_LIMIT_FALLBACK_S;
        unpairTimer = clock.after(s * 1000, () => {
          unpairTimer = null;
          if (unpairRefused === report) unpairRefused = null;
          tell();
        });
      }
      return { ok: false };
    } finally {
      unpairBusy = false;
      tell();
    }
  }

  store.subscribe((state) => {
    if (state.group === group) return;
    group = state.group;
    // the sentences were about the other group's printer; a rate limit is the user's, and stays
    if (!waiting()) error = null;
    if (unpairTimer === null) unpairRefused = null;
    tell();
  });

  return {
    model: () => ({ busy, off: busy || waiting(), error, unpairBusy, unpairRefused }),
    canPair,
    pair,
    typed() {
      if (error !== null && !waiting()) { error = null; tell(); }
    },
    unpair,
    detailsClosed() {
      if (unpairRefused && unpairTimer === null) { unpairRefused = null; tell(); }
    },
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
  };
}
