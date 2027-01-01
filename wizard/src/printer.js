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
import { configurationOf } from './configurations.js';
import { PAIRED_POLL_FOR_S, PAIRED_POLL_S, PRINTER_POLL_S } from './page-constants.js';
import { supported } from './printer-choice.js';
import { addsPrusa, kindOf } from './printer-kind.js';
import { isPrinter } from './printer-model.js';
import { EMPTY_PRINTERS } from './state.js';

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

  // Following the printers list (above): `follow` is 'own' (asking GET /api/printer as built: no
  // list made for this store, or a front server of before), 'list' (the chosen printer of the list
  // shown, nothing asked) or 'waiting' (started, the list's first answer not yet in).
  let follow = 'own';
  const list = () => printersListOf(store);
  function mirror(state) {
    const printers = state.printers;
    if (!printers || printers.before) return;
    const printer = chosenOf(printers, state) ?? { state: 'no_printer' };
    const before = state.printerStatus;
    if (before && before.offered && before.printer === printer && before.answeredAt === printers.answeredAt) return;
    store.set({ printerStatus: shown(printer, printers.answeredAt, printers.slice) });
  }
  store.subscribe((state, prior) => {
    if (follow === 'own') return;
    if (!state.printers) {
      // another Onshape group's list forgotten: so is its printer
      if (follow === 'list' && prior && prior.printers && state.printerStatus && state.printerStatus.printer) {
        store.set({ printerStatus: { offered: true, printer: null, answeredAt: clock.now() } });
      }
      return;
    }
    if (state.printers.before) {
      if (follow === 'waiting') { follow = 'own'; ask(); }
      return;
    }
    follow = 'list';
    if (!prior || state.printers !== prior.printers || targetPrinterOf(state) !== targetPrinterOf(prior) || state.settingsTable !== prior.settingsTable) mirror(state);
  });

  store.subscribe((state) => {
    if (follow !== 'own') { group = state.group; return; }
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
      // with a printers list for this store, its first answer says whether to ask at all
      if (list()) {
        const printers = store.get().printers;
        if (!printers) { follow = 'waiting'; return; }
        if (!printers.before) { follow = 'list'; mirror(store.get()); return; }
      }
      ask();
    },
    // refresh(): asks at once (or once more after an ask under way) and resolves with the
    // store's `printerStatus` once that answer is shown; at once, with what is shown, before
    // the page has opened or against a front server without the printer's requests. Following
    // the printers list, the list is asked.
    refresh() {
      if (follow !== 'own' && list()) return list().refresh().then(() => store.get().printerStatus);
      if (!started || !offered) return Promise.resolve(store.get().printerStatus);
      return new Promise((resolve) => { waitingNext.push(resolve); ask(); });
    },
    // quickly(): this tab has just paired: the status is asked every PAIRED_POLL_S until its state
    // is no longer not_heard_from, for PAIRED_POLL_FOR_S at most; a regular ask waiting is brought
    // forward. Nothing before the page has opened or against a front server without the printer's
    // requests. `until(printer)`, given, says instead what the quicker asking waits for (a
    // connection change that has left `sending` and `collected`: connection-change.js).
    quickly(until = null) {
      if (follow !== 'own' && list()) { list().quickly(until); return; }
      if (!started || !offered) return;
      quickWhile = until ? (printer) => !until(printer) : (printer) => printer.state === 'not_heard_from';
      quickUntil = clock.now() + PAIRED_POLL_FOR_S * 1000;
      if (timer !== null) schedule();
    },
    // show(printer): the printer of a pairing's or an unpairing's answer, shown at once as the
    // latest news; a body the page cannot show changes nothing.
    show(printer) {
      if (follow !== 'own' || !offered || !isPrinter(printer)) return;
      store.set({ printerStatus: shown(printer, clock.now()) });
    },
  };
}

// ---- The printers list (several printers' details, "The printer choice at the Send step" and "The
// printer-status icon"; contracts/wizard-front-server.md, "To be built: several printers")
//
// GET /api/printers?configurations=all, the printers of every configuration of the user's, asked as
// the page opens, every pollS after each answer (the printer's status's rhythm), and at once when
// asked to; with `slice` while the Send step shows a sliced
// plate (`plateSlice()`), so that each printer carries `for_plate`, and at once when that slice
// changes. Every item kept names its `configuration`. A front server of before knows no
// `configurations` and answers the list of the configuration the request named, its items naming
// none: that answer then speaks for that configuration alone, the others' printers stay as they
// were shown, and another configuration in use is asked for at once. Its answer is kept in the store as `printers` (state.js): the lists as given, but for
// the page's two rules of a deploy, where two front servers answer: a printer an answer lacks is
// kept until two answers in a row lack it, and dropped at once when an answer lists it under
// `removed` or a send answers `delivery.printer_was_removed` (dropped()); and a list once heard is
// kept through one answer of a front server of before (404 front.no_such_request), the second in a
// row making the page read the front server as one of before. Against a front server of before
// (`before` true) the page asks GET /api/printer as built (createPrinterStatus) and reads its
// printer as the list's one printer, or none.
//
// The printer's status (createPrinterStatus) made with the same store follows the list: against a
// front server of now it asks nothing itself and shows, as `printerStatus`, the chosen printer of
// the list (the plate's target printer when listed, else the first supported printer by name, as
// GET /api/printer would give it; `no_printer` when none), so that the print card, the last ending
// and the Send step's lines of the built page read the printer the user chose. The two are paired
// through the store (printersListOf), so main.js makes each as before.
const LIST_PATH = '/api/printers?configurations=all';
const LISTS = ['printers', 'connectors', 'additions', 'removed'];
const lists = new WeakMap();

// The printers list made for a store, or null.
export const printersListOf = (store) => lists.get(store) ?? null;

const foldedName = (name) => String(name ?? '').normalize('NFKC').toLowerCase();
const byName = (a, b) => {
  const x = foldedName(a.name);
  const y = foldedName(b.name);
  if (x !== y) return x < y ? -1 : 1;
  return a.id < b.id ? -1 : (a.id > b.id ? 1 : 0);
};

// Whether a body of GET /api/printers holds the four lists, each printer a printer the page can
// show with its id.
export function isPrintersList(body) {
  if (!body || typeof body !== 'object') return false;
  if (!LISTS.every((k) => Array.isArray(body[k]))) return false;
  return body.printers.every((p) => isPrinter(p) && p.state !== 'no_printer' && typeof p.id === 'string');
}

// withoutAddresses(printer): a printer object of GET /api/printer as the list holds a printer: no IP
// address anywhere (its `address`, `followed`'s `from` and `to`, and `outage.computer`'s
// `address_now` and `address_then` left out), so that no IP address shows outside a printer's own
// screen.
export function withoutAddresses(p) {
  const { address: _address, ...rest } = p;
  if (rest.followed && typeof rest.followed === 'object') {
    const { from: _from, to: _to, ...followed } = rest.followed;
    rest.followed = followed;
  }
  if (rest.outage && typeof rest.outage === 'object' && rest.outage.computer && typeof rest.outage.computer === 'object') {
    const { address_now: _now, address_then: _then, ...computer } = rest.outage.computer;
    rest.outage = { ...rest.outage, computer };
  }
  return rest;
}

// withAdds(printers, connectors): each Prusa with `connector_adds`, its printer connector's word on
// whether it can use one (printer-kind.js's addsPrusa), which the case connector_lacks_kind is told
// from wherever the printer is shown.
export const withAdds = (printers, connectors) => printers.map((p) => (kindOf(p) === 'prusa'
  ? { ...p, connector_adds: addsPrusa(connectors.find((c) => c && p.printer_connector && c.id === p.printer_connector.id), p.model) } : p));

// keepPrinters({shown, lacking, answer, dropped}): the printers to show after an answer of
// GET /api/printers, {printers, lacking}: every printer the answer lists, and each printer shown
// before that it lacks, while fewer than two answers in a row have lacked it (`lacking`, by id, the
// count of answers in a row that lacked it); never one the answer lists under `removed` or one in
// `dropped` (ids). By name, after case folding.
export function keepPrinters({ shown = [], lacking = {}, answer, dropped = new Set() }) {
  const removed = new Set((answer.removed ?? []).map((r) => r && r.printer).filter((id) => typeof id === 'string'));
  const gone = (id) => removed.has(id) || dropped.has(id);
  const listed = answer.printers.filter((p) => !gone(p.id));
  const ids = new Set(listed.map((p) => p.id));
  const kept = [];
  const next = {};
  for (const p of shown) {
    if (ids.has(p.id) || gone(p.id)) continue;
    const count = (lacking[p.id] ?? 0) + 1;
    if (count < 2) { kept.push(p); next[p.id] = count; }
  }
  return { printers: [...listed, ...kept].sort(byName), lacking: next };
}

// createPrintersList({api, clock, store, pollS, plateSlice}):
//   start()        asks, then every pollS; resolves at the first answer or refusal, or once the
//                  first ask is still failing ROW_SLOW_S after its first failure (opening.js)
//   refresh()     asks at once (after a write of the Printers section, a send, a refused send) and
//                  resolves with the store's `printers` once that answer is shown
//   quickly(until) asks every PAIRED_POLL_S (or pollS when shorter) for PAIRED_POLL_FOR_S, or until
//                  `until(printer)` holds for the chosen printer (a connection change)
//   dropped(id)    a send answered delivery.printer_was_removed for printer `id`: it leaves the list
//                  at once and is not shown again in this page
//   stop()         asks no more
export function createPrintersList({ api, clock, store, pollS = PRINTER_POLL_S, plateSlice = () => null }) {
  let started = false;
  let stopped = false;
  let before = null;          // null until an answer says; true: a front server of before
  let refusedInRow = 0;       // answers of before in a row since the list was last heard
  let asking = false;
  let again = false;
  let timer = null;
  let controller = null;
  let askedSlice = null;
  let lacking = {};
  const dropped = new Set();
  let group = store.get().group;
  let heardOf = null;         // the one configuration the last answer spoke for, null for every one
  let firstHeard = null;
  const first = new Promise((resolve) => { firstHeard = resolve; });
  let waitingThis = [];
  let waitingNext = [];
  let quickUntil = null;
  let quickWhile = null;

  const tell = (list) => { for (const resolve of list) resolve(store.get().printers); };
  const quick = () => {
    if (quickUntil !== null && clock.now() >= quickUntil) quickUntil = null;
    return quickUntil !== null;
  };

  function schedule() {
    if (timer !== null) clock.cancel(timer);
    timer = null;
    if (stopped || before) return;
    const s = quick() ? Math.min(PAIRED_POLL_S, pollS) : pollS;
    timer = clock.after(s * 1000, () => { timer = null; ask(); });
  }

  // Against a front server of before the list is the printer's status's one printer, or none,
  // without its IP addresses (withoutAddresses).
  function fromStatus(status) {
    const p = status && status.printer;
    const printers = p && isPrinter(p) && p.state !== 'no_printer' ? [withoutAddresses(p)] : [];
    return { printers, connectors: [], additions: [], removed: [], answeredAt: status ? status.answeredAt : clock.now(), slice: status && status.slice ? status.slice : null, before: true };
  }

  function becomeBefore() {
    before = true;
    if (timer !== null) { clock.cancel(timer); timer = null; }
    store.set({ printers: fromStatus(store.get().printerStatus) });
  }

  async function ask() {
    if (stopped || before) { tell(waitingNext.splice(0)); return; }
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
    const answer = await api.get(slice ? `${LIST_PATH}&slice=${encodeURIComponent(slice)}` : LIST_PATH, { signal: controller.signal, onSlow: firstHeard });
    asking = false;
    controller = null;
    const unanswered = () => { waitingNext = [...waitingThis, ...waitingNext]; waitingThis = []; };
    if (answer.guarded) { firstHeard(); tell(waitingThis.splice(0)); tell(waitingNext.splice(0)); return; }
    if (answer.stopped) { unanswered(); if (!stopped) ask(); else tell(waitingNext.splice(0)); return; }
    const answeredAt = clock.now();
    if (answer.ok && isPrintersList(answer.body)) {
      before = false;
      refusedInRow = 0;
      const last = store.get().printers && !store.get().printers.before ? store.get().printers : EMPTY_PRINTERS;
      const items = LISTS.flatMap((name) => answer.body[name]);
      heardOf = items.length && items.every((item) => item.configuration === undefined) ? askedFor : null;
      const ofAnother = (item) => heardOf !== null && item.configuration !== heardOf;
      const given = Object.fromEntries(LISTS.map((name) => [name, answer.body[name].map((item) => ({ ...item, configuration: configurationOf(item, askedFor) }))]));
      const kept = keepPrinters({ shown: last.printers.filter((p) => !ofAnother(p)), lacking, answer: given, dropped });
      lacking = kept.lacking;
      const [connectors, additions, removed] = LISTS.slice(1).map((name) => [...given[name], ...last[name].filter(ofAnother)]);
      const printers = [...withAdds(kept.printers, connectors), ...last.printers.filter(ofAnother)].sort(byName);
      if (quickWhile) {
        const chosen = chosenOf({ printers }, store.get());
        if (chosen && !quickWhile(chosen)) { quickUntil = null; quickWhile = null; }
      }
      store.set({ printers: { printers, connectors, additions, removed, answeredAt, slice, before: false } });
    } else if (!answer.ok && answer.report && answer.report.code === 'front.no_such_request') {
      refusedInRow += 1;
      if (before === null || refusedInRow >= 2) {
        becomeBefore();
        firstHeard();
        tell(waitingThis.splice(0));
        tell(waitingNext.splice(0));
        return;
      }
    }
    // any other refusal keeps what the page shows, and the asking goes on
    firstHeard();
    tell(waitingThis.splice(0));
    if (again || waitingNext.length || (heardOf !== null && heardOf !== store.get().group && askedFor !== store.get().group)) ask(); else schedule();
  }

  store.subscribe((state, prior) => {
    if (before && prior && state.printerStatus !== prior.printerStatus) {
      store.set({ printers: fromStatus(state.printerStatus) });
      return;
    }
    if (state.group === group) {
      const want = started && !stopped && !before ? plateSlice() : null;
      if (want && want !== askedSlice) ask();
      return;
    }
    group = state.group;
    // a front server of before answered for one configuration: the one now in use is asked for
    if (started && !stopped && !before && !asking && heardOf !== null && heardOf !== group) ask();
  });

  const list = {
    start() {
      if (started) return first;
      started = true;
      group = store.get().group;
      ask();
      return first;
    },
    refresh() {
      if (!started || stopped || before) return Promise.resolve(store.get().printers);
      return new Promise((resolve) => { waitingNext.push(resolve); ask(); });
    },
    quickly(until = null) {
      if (!started || stopped || before) return;
      quickWhile = until ? (printer) => !until(printer) : null;
      quickUntil = clock.now() + PAIRED_POLL_FOR_S * 1000;
      if (timer !== null) schedule();
    },
    dropped(id) {
      if (typeof id !== 'string' || dropped.has(id)) return;
      dropped.add(id);
      const shown = store.get().printers;
      if (shown && !shown.before && shown.printers.some((p) => p.id === id)) {
        store.set({ printers: { ...shown, printers: shown.printers.filter((p) => p.id !== id) } });
      }
    },
    stop() {
      stopped = true;
      if (timer !== null) { clock.cancel(timer); timer = null; }
      if (controller) controller.abort();
    },
    // whether the front server is one of before (null until an answer says)
    before: () => before,
  };
  lists.set(store, list);
  return list;
}

// The printer id of the plate's target (the store's `plate.target`, plate-target.js's), or null.
export const targetPrinterOf = (state) => (state.plate && state.plate.target && typeof state.plate.target.printer === 'string' ? state.plate.target.printer : null);

// chosenOf(printers, state): the printer the printer's status shows from the list: the plate's
// target printer when the list holds it, else the first printer by name whose model is supported
// (as GET /api/printer gives it: `model_standing` seen or believed, and a printer type the
// catalog offers a nozzle for when the table of settings is read), or null.
export function chosenOf(printers, state) {
  const list = printers && Array.isArray(printers.printers) ? printers.printers : [];
  const catalog = state.settingsTable && state.settingsTable.catalog && Array.isArray(state.settingsTable.catalog.printers)
    ? state.settingsTable.catalog.printers : null;
  const usable = (p) => (catalog ? supported(p, catalog) : ['seen', 'believed'].includes(p.model_standing));
  const id = targetPrinterOf(state);
  const chosen = id ? list.find((p) => p.id === id && usable(p)) : null;
  return chosen ?? list.find(usable) ?? null;
}
