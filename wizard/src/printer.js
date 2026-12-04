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
import { PRINTER_POLL_S } from './page-constants.js';
import { isPrinter } from './printer-model.js';

const PATH = '/api/printer';

// The seconds between two asks, from the page's tag `penguinslicer-printer-poll-s` when the
// front server wrote one (its setting PENGUIN_PRINTER_POLL_S, for a joined run that waits on no
// real time); PRINTER_POLL_S when there is none or it is not a number of seconds above zero.
export function pollSecondsOf(content) {
  const seconds = typeof content === 'string' && /^\d+(\.\d+)?$/.test(content) ? Number(content) : NaN;
  return seconds > 0 ? seconds : PRINTER_POLL_S;
}

export function createPrinterStatus({ api, clock, store, pollS = PRINTER_POLL_S }) {
  let started = false;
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
  const shown = (printer, answeredAt) => {
    const before = store.get().printerStatus;
    const unpairedAt = printer && printer.state === 'no_printer' ? answeredAt : (before && before.unpairedAt) ?? null;
    return { offered: true, printer, answeredAt, ...(unpairedAt !== null ? { unpairedAt } : {}) };
  };

  function schedule() {
    if (timer !== null) clock.cancel(timer);
    timer = clock.after(pollS * 1000, () => { timer = null; ask(); });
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
    controller = new AbortController();
    const answer = await api.get(PATH, { signal: controller.signal });
    asking = false;
    controller = null;
    // an ask stopped, or answered for a group no longer current, answers none of its waiters:
    // they wait for the ask that follows
    const unanswered = () => { waitingNext = [...waitingThis, ...waitingNext]; waitingThis = []; };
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
      store.set({ printerStatus: shown(printer, answeredAt) });
      tell(waitingThis.splice(0));
    } else unanswered();
    if (again || waitingNext.length) ask(); else schedule();
  }

  store.subscribe((state) => {
    if (state.group === group) return;
    group = state.group;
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
    // show(printer): the printer of a pairing's or an unpairing's answer, shown at once as the
    // latest news; a body the page cannot show changes nothing.
    show(printer) {
      if (!offered || !isPrinter(printer)) return;
      store.set({ printerStatus: shown(printer, clock.now()) });
    },
  };
}
