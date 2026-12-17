// The printer's status (wizard/README-details.md, "The printer, from phase 5"): GET /api/printer
// asked when the page opens (start), every PRINTER_POLL_S after each answer, and at once when
// asked to (refresh: after a pairing, an unpairing, a send, a refused send, a followed delivery
// job's end), its answer kept in the store as `printerStatus` for the icon, the details and the
// Send step. A change of the current group forgets the printer shown and asks at once. A pairing's
// and an unpairing's answers carry the printer too, which `show` puts on the icon at once.
//
// A 429 delivery.rate_limited to it is waited out by the module that makes every request, shown
// nowhere (api.js), so the page keeps what it last showed. A front server without the printer's
// requests (404 front.no_such_request, as a front server of phase 2 answers) hides the icon and
// is not asked again; the page reloads itself for the front server's next version. Any other
// refusal (a sign-in that could not be made among them), and an answer that holds no printer the
// page can show, shows the state as not known yet, the grey dot and "…", and the asking goes on.
//
// After a pairing in this tab (quickly()), the asking is every PAIRED_POLL_S instead (or the
// page's own interval, when the front server's setting gives a shorter one), until an
// answer's state is other than not_heard_from, a change of group, or PAIRED_POLL_FOR_S have
// passed; an answer that holds no printer the page can show does not end it.
import { PAIRED_POLL_FOR_S, PAIRED_POLL_S, PRINTER_POLL_S } from './page-constants.js';
import { isPrinter } from './printer-model.js';

const PATH = '/api/printer';

// The seconds between two asks, from the page's tag `penguinslicer-printer-poll-s` when the
// front server wrote one (its setting PENGUIN_PRINTER_POLL_S, for a joined run that waits on no
// real time); PRINTER_POLL_S when there is none or it is not a number of seconds above zero.
export function pollSecondsOf(content) {
  const seconds = typeof content === 'string' && /^\d+(\.\d+)?$/.test(content) ? Number(content) : NaN;
  return seconds > 0 ? seconds : PRINTER_POLL_S;
}

// The plate's verdict (PR-13): on the Send step with a sliced plate, `plateSlice()` names its slice
// job, and the status is asked as GET /api/printer?slice=<id>, so that the printer object carries
// `for_plate`; the answer keeps the slice it was asked with (`slice`, left out without one), so that a
// verdict is only ever read for the plate it was given for (sending.js). A change of that slice
// asks at once; leaving the step asks nothing more than the regular asking.
export function createPrinterStatus({ api, clock, store, pollS = PRINTER_POLL_S, plateSlice = () => null }) {
  let started = false;
  let askedSlice = null;     // the slice the last ask was made with
  let asking = false;
  let again = false;
  let timer = null;
  let offered = true;
  let controller = null;
  let group = store.get().group;
  // refresh()'s callers: those waiting for the ask under way, and those waiting for the next ask,
  // whose answer is the first to reflect what came after their call
  let waitingThis = [];
  let waitingNext = [];

  const tell = (list) => { for (const resolve of list) resolve(store.get().printerStatus); };
  // A printer shown, with `unpairedAt`: the moment this page last saw the current group with no
  // printer paired, kept from answer to answer until the group changes, so that a print that
  // ended before it is never shown as the new pairing's (printing.js, printer-model.js's
  // detailsOf). Left out while the page has seen none.
  const shown = (printer, answeredAt, slice = null) => {
    const before = store.get().printerStatus;
    const unpairedAt = printer && printer.state === 'no_printer' ? answeredAt : (before && before.unpairedAt) ?? null;
    return { offered: true, printer: steadyEnding(steady(printer, before), before, answeredAt), answeredAt, ...(slice ? { slice } : {}), ...(unpairedAt !== null ? { unpairedAt } : {}) };
  };

  // No flicker of the badge during a deploy (contracts/wizard-front-server.md, "The last print's
  // ending and the printer's state", "Old and new versions together"): an answer
  // without the key `last_ending` (a front server of before) keeps the last `last_ending` the page
  // was given, its age counted on from that answer, until two answers in a row lack the key.
  let lackingEnding = 0;
  function steadyEnding(printer, before, answeredAt) {
    if (!printer || printer.state === 'no_printer' || 'last_ending' in printer) { lackingEnding = 0; return printer; }
    lackingEnding += 1;
    const last = before && before.printer;
    if (lackingEnding >= 2 || !last || !('last_ending' in last)) return printer;
    const e = last.last_ending;
    const since = Number.isFinite(before.answeredAt) ? Math.max(0, Math.round((answeredAt - before.answeredAt) / 1000)) : 0;
    const aged = e && typeof e.ended_age_s === 'number' ? { ...e, ended_age_s: e.ended_age_s + since } : e;
    return { ...printer, last_ending: aged };
  }

  // No flicker during a deploy (contracts/wizard-front-server.md, "A printer that cannot be
  // connected to", "Old and new versions together"): while two front servers answer, one
  // of before, an answer in the state offline or unreachable without an `outage` keeps the last
  // outage shown, and the other fields of a printer that cannot be connected to that it lacks,
  // until two answers in a row lack one. (Its ages are then read from the newer answer, a few
  // seconds late at most.)
  let lacking = 0;
  const UNREACHABLE_FIELDS = ['id', 'serial_end', 'address', 'address_source', 'connector_os', 'paired', 'followed'];
  function steady(printer, before) {
    const outage = (p) => p && (p.state === 'offline' || p.state === 'unreachable') && p.outage !== null && typeof p.outage === 'object';
    if (!printer || (printer.state !== 'offline' && printer.state !== 'unreachable') || outage(printer)) { lacking = 0; return printer; }
    lacking += 1;
    const last = before && before.printer;
    if (lacking >= 2 || !outage(last) || last.state !== printer.state) return printer;
    const kept = { ...printer, outage: last.outage };
    for (const field of UNREACHABLE_FIELDS) if (!(field in printer)) kept[field] = last[field];
    return kept;
  }

  // the moment the asking every PAIRED_POLL_S ends, while it goes on, and while what it waits for
  // (`quickWhile(printer)`) is not yet shown
  let quickUntil = null;
  let quickWhile = (printer) => printer.state === 'not_heard_from';
  const quick = () => {
    if (quickUntil !== null && clock.now() >= quickUntil) quickUntil = null;
    return quickUntil !== null;
  };

  function schedule() {
    if (timer !== null) clock.cancel(timer);
    // never slower after a pairing than at any other time: a front server whose setting gives
    // an interval under PAIRED_POLL_S (a joined run) is asked at that interval throughout
    const s = quick() ? Math.min(PAIRED_POLL_S, pollS) : pollS;
    timer = clock.after(s * 1000, () => { timer = null; ask(); });
  }

  async function ask() {
    if (!offered) { tell(waitingNext.splice(0)); return; }
    if (asking) { again = true; return; }
    if (timer !== null) { clock.cancel(timer); timer = null; }
    asking = true;
    again = false;
    waitingThis = waitingNext;
    waitingNext = [];
    const askedFor = store.get().group;
    const slice = plateSlice() || null;
    askedSlice = slice;
    controller = new AbortController();
    const answer = await api.get(slice ? `${PATH}?slice=${encodeURIComponent(slice)}` : PATH, { signal: controller.signal });
    asking = false;
    controller = null;
    // an ask stopped, or answered for a group no longer current, answers none of its waiters:
    // they wait for the ask that follows
    const unanswered = () => { waitingNext = [...waitingThis, ...waitingNext]; waitingThis = []; };
    // the loop guard refused the path: nothing is asked again, and every waiter is answered
    if (answer.guarded) { tell(waitingThis.splice(0)); tell(waitingNext.splice(0)); return; }
    if (answer.stopped) { unanswered(); if (offered) ask(); else tell(waitingNext.splice(0)); return; }
    if (askedFor === store.get().group) {
      const answeredAt = clock.now();
      if (!answer.ok && answer.report && answer.report.code === 'front.no_such_request') {
        offered = false;
        store.set({ printerStatus: { offered: false, printer: null, answeredAt } });
        tell(waitingThis.splice(0));
        tell(waitingNext.splice(0));
        return;
      }
      const printer = answer.ok && answer.body && isPrinter(answer.body.printer) ? answer.body.printer : null;
      if (printer && !quickWhile(printer)) quickUntil = null;
      store.set({ printerStatus: shown(printer, answeredAt, slice) });
      tell(waitingThis.splice(0));
    } else unanswered();
    if (again || waitingNext.length) ask(); else schedule();
  }

  store.subscribe((state) => {
    if (state.group === group) {
      // the Send step shows a sliced plate the last ask was not made for: asked at once
      const want = started && offered ? plateSlice() : null;
      if (want && want !== askedSlice) ask();
      return;
    }
    group = state.group;
    quickUntil = null;
    if (!started || !offered) return;
    // the printer shown was another group's: forgotten, and asked for the new group at once
    store.set({ printerStatus: { offered: true, printer: null, answeredAt: clock.now() } });
    // an ask under way is stopped; one whose answer has already come is dropped by the check of
    // its group, and `again` asks for the new group as soon as it is read
    if (controller) { again = true; controller.abort(); } else ask();
  });

  return {
    start() {
      if (started) return;
      started = true;
      group = store.get().group;
      ask();
    },
    // refresh(): asks at once (or once more after an ask under way) and resolves with the
    // store's `printerStatus` once that answer is shown; at once, with what is shown, before
    // the page has opened or against a front server without the printer's requests.
    refresh() {
      if (!started || !offered) return Promise.resolve(store.get().printerStatus);
      return new Promise((resolve) => { waitingNext.push(resolve); ask(); });
    },
    // quickly(): this tab has just paired: the status is asked every PAIRED_POLL_S until its state
    // is no longer not_heard_from, for PAIRED_POLL_FOR_S at most; a regular ask waiting is brought
    // forward. Nothing before the page has opened or against a front server without the printer's
    // requests. `until(printer)`, given, says instead what the quicker asking waits for (a
    // connection change that has left `sending` and `collected`: connection-change.js).
    quickly(until = null) {
      if (!started || !offered) return;
      quickWhile = until ? (printer) => !until(printer) : (printer) => printer.state === 'not_heard_from';
      quickUntil = clock.now() + PAIRED_POLL_FOR_S * 1000;
      if (timer !== null) schedule();
    },
    // show(printer): the printer of a pairing's or an unpairing's answer, shown at once as the
    // latest news; a body the page cannot show changes nothing.
    show(printer) {
      if (!offered || !isPrinter(printer)) return;
      store.set({ printerStatus: shown(printer, clock.now()) });
    },
  };
}

// The printers list (several printers' details, "The printer choice at the Send step" and "The
// printer-status icon"): GET /api/printers polled at the built rhythm, kept in the store as
// `printers` (state.js), read from GET /api/printer as one printer against a front server of
// before. A stub landed by the contracts unit and started by main.js where the printer's status is
// started: unit 2W4 fills it. Until then it asks nothing and the store's `printers` stays null.
//
// createPrintersList({api, clock, store, pollS, plateSlice}):
//   start()    asks once the page has opened, then every pollS
//   refresh()  asks at once (after a write of the Printers section, a send, a refused send)
//   stop()     asks no more
export function createPrintersList(/* {api, clock, store, pollS, plateSlice} */) {
  return {
    start() {},
    refresh() {},
    stop() {},
  };
}
