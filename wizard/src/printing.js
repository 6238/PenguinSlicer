// After Send (wizard/README-details.md, "After Send", "A print that has gone quiet", "The user's
// last print", "When a user comes back"): the user's own delivery job, followed on its progress
// stream from the moment a send is accepted, or from the moment a returning page finds it through
// GET /api/printer/mine; the print card worked out from its latest report (printCard), Cancel
// sending and Stop following with each of their answers, and the last-print note. Its drawing is
// panel/print-card.js.
//
// The page follows one delivery job at a time, the user's latest one in whichever of the user's
// configurations. It belongs to the configuration it was sent in, which every request about it names,
// so choosing another printer changes nothing of the following. The card stands while the delivery
// job has not ended; its end, however it ended, is one line where the last-print note stands
// (endedLine), and a real cancel or a print no longer followed a notification. A print the page
// does not follow (another user's, the user's own other plate, one started at the printer) is a
// card drawn from the status's `current` (currentCard). Nothing of it is kept in the browser's
// storage: a returning page asks GET /api/printer/mine.
//
// Every sentence a user reads is the wizard's (printer-sentences.js) or printer delivery's own,
// from its error report or its progress report's stage_label, shown as they are.
import { configurationOf } from './configurations.js';
import { followJob } from './following.js';
import { lastEndingOf, whenOf, whenWords, windowFrom } from './last-ending.js';
import { NEWS_WINDOW_MS, PAIRING_RATE_LIMIT_FALLBACK_S } from './page-constants.js';
import { faultLine, hintLine, hoursMinutes, isPrinter, timeOfDay } from './printer-model.js';
import { kindOf as printerKind } from './printer-kind.js';
import { createPauseWarning, warningParts } from './pause-warning.js';
import { createPrintPicture, pictureParts } from './print-picture.js';
import * as T from './printer-sentences.js';
import { STILL_HERE_NOTICE } from './slicing.js';
import { named, throughClaude } from './with-claude.js';

const MINE = '/api/printer/mine?configurations=all';
const DELIVERIES = '/api/printer/deliveries';
const PRINT_STOP = '/api/printer/print-stop';
const FINAL = new Set(['done', 'failed', 'cancelled']);
// The stages before the relay allows the start: Cancel sending is offered while one of them holds.
const BEFORE_START = new Set(['waiting_for_connector', 'waiting_for_printer', 'waiting_for_earlier_print', 'downloading', 'uploading']);
// The printer's stages a front server of before the stage `preparing` reports under `printing`
// while the printer prepares: shown under Preparing, as it then showed them under Heating.
const HEATING = new Set(['heating_bed', 'heating_nozzle']);
// The step of the printer's own the delivery job's stages stand under (Preparing 2, Printing 3).
const PREPARING_AT = 2;
const PRINTING_AT = 3;
const OUTCOME_UNKNOWN = 'delivery.outcome_unknown';
const START_REFUSALS = new Set(['delivery.start_being_sent', 'delivery.cancel_too_late']);
const STOP_REFUSALS = new Set(['delivery.still_reporting', 'delivery.start_not_shown_yet', 'delivery.not_started', 'delivery.already_finished']);
// The notification "Back where you were … its progress is below", which goes when the print ends.
export const BACK_PRINT_NOTICE = 'back-printing';

const isNumber = (v) => typeof v === 'number' && Number.isFinite(v);
const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
// A delivery job's progress report, as far as the page relies on it.
export const isDeliveryReport = (r) => isObject(r) && typeof r.state === 'string' && Number.isInteger(r.sequence)
  && typeof r.stage === 'string';
// The progress report of delivery job `id`: a report naming another job is never taken as its.
const isReportOf = (r, id) => isDeliveryReport(r) && r.job === id;
const isDeliveryOf = (d) => isObject(d) && typeof d.id === 'string' && isReportOf(d.progress, d.id);
// The user's delivery jobs that have not ended, as an answer of GET /api/printer/mine gives them.
const livesOf = (body) => [body.live, ...(Array.isArray(body.lives) ? body.lives : [])].filter(isDeliveryOf);
const isErrorReport = (r) => isObject(r) && typeof r.code === 'string' && typeof r.message === 'string';
const timeOf = (iso) => {
  const ms = typeof iso === 'string' ? Date.parse(iso) : NaN;
  return Number.isFinite(ms) ? ms : null;
};

// trackOf(report): where the delivery job stands on the print card's track (Sending, Starting,
// Preparing, Printing, Done): {at, mark}, `at` the lit step's place and `mark` its look ('now',
// 'wait' amber while waiting for a person, 'bad' red where a failed one stopped, 'done' when it
// finished). The three waits, the fetch and the upload stand under Sending, and so does a stage the
// page does not know; starting and "start not shown yet" under Starting; `preparing` under
// Preparing, whatever stage of its preparation the printer names and in whatever order; `printing`
// under Printing, with waiting for a person (under Preparing when the card last stood there). A
// front server of before `preparing` reports the preparation as `printing`: under Preparing while
// its printer stage is a heating one, as it then stood under Heating. A running `printing` that
// carries none of the printer's own word (no printer_stage, no percent) stays where the printer's
// word last put the card, `printerAt` (Preparing or Printing): that is the first report after a
// restart of a front server of before `preparing`, whose relay holds no figures until the
// connector's next sync. With no such word yet (`printerAt` null: the connector has acknowledged
// the start, the printer has not reported it), it stays under Starting.
const printerSaid = (r) => r.printer_stage != null || isNumber(r.percent);
export function trackOf(r, printerAt = null) {
  let at = 0;
  if (r.stage === 'starting' || r.stage === 'start_not_shown') at = 1;
  else if (r.stage === 'preparing') at = PREPARING_AT;
  else if (r.stage === 'printing' && r.state === 'running' && !printerSaid(r)) at = printerAt ?? 1;
  else if (r.stage === 'printing') at = HEATING.has(r.printer_stage) ? PREPARING_AT : PRINTING_AT;
  else if (r.stage === 'waiting_for_person') at = printerAt === PREPARING_AT ? PREPARING_AT : PRINTING_AT;
  if (r.state === 'done') return { at: 4, mark: 'done' };
  if (r.state === 'failed') return { at, mark: 'bad' };
  return { at, mark: r.stage === 'waiting_for_person' ? 'wait' : 'now' };
}

function kindOf(r, printerAt = null) {
  if (r.state === 'failed') return 'failed';
  if (r.stage === 'waiting_for_person') return 'waiting';
  return ['sending', 'starting', 'preparing', 'printing'][trackOf(r, printerAt).at] ?? 'printing';
}

// The track's steps with their looks: a step before the present one is ticked ('done'), but a step
// of the printer's own (Preparing, Printing) only once a stage of it is among the stages the printer
// was seen in (`printer_stages_seen`, the relay's stable names, which never hold a stage of a wait):
// `printing` under Printing, every other under Preparing. `seen` not a list (a connector that does
// not pass on the printer's report, or a relay before it): every step before the present one.
// A Prusa never says that it prepares, so its track has no Preparing.
const stepOfStage = (name) => (name === 'printing' ? PRINTING_AT : PREPARING_AT);
function trackSteps(at, mark, seen, printer) {
  const stages = Array.isArray(seen) ? seen.filter((s) => typeof s === 'string') : null;
  return T.TRACK.map((label, i) => {
    let state = i < at ? 'done' : i === at ? mark : '';
    if (state === 'done' && stages && (i === 2 || i === 3) && !stages.some((s) => stepOfStage(s) === i)) state = '';
    return { label, state };
  }).filter((_, i) => i !== PREPARING_AT || printerKind(printer) !== 'prusa');
}

// The amber message of a print waiting for a person: the printer's sentence for the fault, our
// hint beside it when the relay gives one (`hint`, left out when none), then what to do at the
// printer (`at_the_printer`); without a fault, `at_the_printer` alone; without either, `fallback`
// (a report's stage_label) with a full stop.
function waitingMessage(fault, atThePrinter, fallback) {
  const words = (v) => (typeof v === 'string' && v ? v : null);
  const said = faultLine(fault);
  const there = words(atThePrinter);
  const hint = hintLine(fault);
  if (said) return hint ? { what: said, hint, todo: there } : { what: said, todo: there };
  if (there) return { what: there, todo: null };
  const f = words(fallback);
  return f ? { what: /[.!?]$/.test(f) ? f : `${f}.`, todo: null } : null;
}

// The card's cells of a print under way at the printer: the figures the printer gives for this
// print (layer of total, time left, and the expected finish but while waiting for a person), then
// when it was sent. A figure the relay has not given (left out of the report, or null in
// `current`) is left out, never a row of placeholders (the owner's testing, Sat 2026-12-05). While
// the printer gives no time left, `estimate` ({finishAt, now}: the moment the sliced plate's own
// print time ends, counted from the send) stands in for it while that moment is at least a minute
// ahead, marked as an estimate: the time left and the expected finish; with no estimate, or one
// whose moment has passed, the time left is "not known yet", once. While waiting for a person neither is shown: the wait has no estimate.
const PRINTER_KINDS = new Set(['starting', 'preparing', 'printing', 'waiting']);
function figureCells(f, kind, { asOf, time, sentAt, estimate = null }) {
  const cells = [];
  const atPrinter = PRINTER_KINDS.has(kind);
  if (isNumber(f.layer) && isNumber(f.total_layers) && f.total_layers > 0) cells.push([T.LAYER_OF(f.layer, f.total_layers), T.CARD_CELL.layer]);
  if (isNumber(f.remaining_min) && f.remaining_min >= 0) {
    cells.push([hoursMinutes(f.remaining_min), T.CARD_CELL.timeLeft]);
    if (kind !== 'waiting') cells.push([time(asOf + f.remaining_min * 60_000), T.CARD_CELL.finish]);
  } else if (atPrinter && kind !== 'waiting') {
    const left = estimate ? (estimate.finishAt - estimate.now) / 60_000 : 0;
    if (left >= 1) {
      cells.push([T.ABOUT(hoursMinutes(left)), T.ESTIMATED_CELL.timeLeft]);
      cells.push([T.ABOUT(time(estimate.finishAt)), T.ESTIMATED_CELL.finish]);
    } else cells.push([T.NOT_KNOWN_YET, T.CARD_CELL.timeLeft]);
  }
  if (sentAt !== null) cells.push([time(sentAt), T.CARD_CELL.sentAt]);
  return cells;
}

// The estimate of a followed print's end: its send's moment plus the sliced plate's own print time
// (the slice's `print_time_s`), or null when either is not known.
function estimateOf(job, now) {
  if (!isNumber(job.sentAt) || !isNumber(job.printTimeS) || job.printTimeS <= 0) return null;
  return { finishAt: job.sentAt + job.printTimeS * 1000, now };
}

// Where the printer's own word puts a report on the track (Preparing 2, Printing 3), else the
// place it last gave, `before`: what a delivery job keeps as `printerAt`. A wait keeps the place
// before it (a pause during the preparation stands under Preparing), Printing when there is none.
function printerPlace(r, before) {
  if (r.stage === 'preparing') return PREPARING_AT;
  if (r.stage === 'printing' && printerSaid(r)) return HEATING.has(r.printer_stage) ? PREPARING_AT : PRINTING_AT;
  if (r.stage === 'waiting_for_person' && printerSaid(r)) return before ?? PRINTING_AT;
  return before ?? null;
}

// The printer's own figures of the last report that carried the printer's word, and the moment
// they are as of (the report's arrival, or its last news when it had gone quiet): what a delivery
// job keeps as `figures`, for the first report after a restart of the front server, which carries
// none of them until the connector's next sync (docs/architecture.md, "The front server restarts":
// "a print card keeps its last figures").
// Only the figures: where the card stands on the track after a restart is `printerAt`'s, and the
// printer's words of its stage are never shown again as if new.
const FIGURES = ['percent', 'layer', 'total_layers', 'remaining_min'];
const FOLLOWED = new Set(['preparing', 'printing', 'waiting_for_person']);
function keptFigures(r, now, before) {
  if (r.state !== 'running' || !FOLLOWED.has(r.stage) || !printerSaid(r)) return before ?? null;
  const values = {};
  for (const f of FIGURES) if (r[f] !== undefined && r[f] !== null) values[f] = r[f];
  return { values, at: r.stale === true && isNumber(r.stale_age_s) ? now - r.stale_age_s * 1000 : now };
}
// A running `preparing` or `printing` with none of the printer's word, after the printer has given
// some: the first report after a restart of the front server, shown with the kept figures.
const wantsKept = (r, figures) => figures && r.state === 'running'
  && (r.stage === 'printing' || r.stage === 'preparing') && !printerSaid(r);

// Whether a report shows the whole file uploaded to the printer (the connector may then wait for a
// fresh report of the printer before it asks to start): what a delivery job keeps as `uploaded`
// until a fetch or an upload begins again.
const WAITS = new Set(['waiting_for_printer', 'waiting_for_earlier_print']);
function uploadedOf(r, before) {
  if (r.stage === 'uploading') return isNumber(r.bytes_sent) && isNumber(r.bytes_total) && r.bytes_total > 0 && r.bytes_sent >= r.bytes_total;
  if (r.stage === 'downloading') return false;
  return Boolean(before);
}

// The share the card's big figure and bar show: of the file uploaded to the printer while it
// uploads (the share sent, as `current.sent_percent` of the printer object reckons it; nothing has
// reached the printer while the file is fetched), the whole of it during a wait after the upload,
// else the printer's own percent; null when neither is known.
function shareOf(r, kind, uploaded = false) {
  if (r.stage === 'uploading' && isNumber(r.bytes_sent) && isNumber(r.bytes_total) && r.bytes_total > 0) {
    return Math.min(1, Math.max(0, r.bytes_sent / r.bytes_total));
  }
  if (uploaded && r.state === 'running' && WAITS.has(r.stage)) return 1;
  if ((kind === 'printing' || kind === 'waiting' || kind === 'failed') && isNumber(r.percent)) return Math.min(1, Math.max(0, r.percent / 100));
  return null;
}

// The amber message beside the parts of a warning that may be answered from the card
// (pause-warning.js): while its buttons stand, the relay's words of what to do in place of
// `at_the_printer`.
function withWarning(waiting, w) {
  return waiting && w && w.todo ? { ...waiting, todo: w.todo } : waiting;
}

// ---- Stop print (the contract's "Stopping a print")
// A print stop's states: on its way (the button "Stopping…" and off), and ended without stopping
// the print (the relay's sentences in amber, the button back).
const LIVE_STOP = new Set(['asked', 'given', 'sent']);
const STOP_ENDS = new Set(['lapsed', 'not_stopped']);
const isPrintStop = (s) => isObject(s) && typeof s.state === 'string';
// The later asked of two print stops of one print, and of one print stop the further on (a print
// stop's state only moves forward), `a` on a tie: a delivery job's report and the status may each
// be the one that has not yet heard of the newer.
const STOP_STEP = { asked: 0, given: 1, sent: 2, lapsed: 3, not_stopped: 3 };
function laterStop(a, b) {
  if (!isPrintStop(a)) return isPrintStop(b) ? b : null;
  if (!isPrintStop(b)) return a;
  const ta = timeOf(a.asked_at) ?? -Infinity;
  const tb = timeOf(b.asked_at) ?? -Infinity;
  if (tb !== ta) return tb > ta ? b : a;
  return (STOP_STEP[b.state] ?? -1) > (STOP_STEP[a.state] ?? -1) ? b : a;
}
// stopParts({offered, waiting, printStop, halt, print, question}): the card's Stop print and the
// sentence beside it. `offered`, the status's `stop_offered` for this print; `waiting`, the start
// allowed by the report while the status has not yet said so, for a connector that can stop (the
// button stands, off, so that the card never offers neither); `halt`, the page's own state of its
// press for `print` ({busy, asked, refusal, limited, gone}), or null.
function stopParts({ offered, waiting = false, printStop, halt, print, question }) {
  const going = Boolean(halt && (halt.busy || halt.asked)) || (isPrintStop(printStop) && LIVE_STOP.has(printStop.state));
  let note = null;
  if (halt && halt.refusal) note = { ...halt.refusal };
  else if (!going && isPrintStop(printStop) && STOP_ENDS.has(printStop.state) && isErrorReport(printStop.error)) {
    note = { kind: 'warn', what: printStop.error.message, todo: typeof printStop.error.remedy === 'string' ? printStop.error.remedy : null };
  }
  return {
    printStop: {
      offered: !(halt && halt.gone) && (offered || waiting || going),
      disabled: going || !offered || Boolean(halt && halt.limited),
      label: going ? T.STOPPING : T.STOP_PRINT,
      question,
      print,
    },
    stopNote: note,
  };
}
const words = (v) => (typeof v === 'string' && v ? v : null);
// The question of a print the page does not follow, from the status's `current`.
function questionOf(c) {
  if (!c.from_penguinslicer) return T.STOP_PRINT_QUESTION.atPrinter;
  const description = words(c.description);
  if (throughClaude(c.sender) && words(c.sender.name)) return T.STOP_PRINT_QUESTION.withClaude(T.PRINT_WITH_CLAUDE(c.sender.name, c.sender.you === true, description));
  if (isObject(c.sender) && c.sender.you === true) return T.STOP_PRINT_QUESTION.yours(description);
  if (isObject(c.sender) && words(c.sender.name)) return T.STOP_PRINT_QUESTION.theirs(c.sender.name, description);
  return T.STOP_PRINT_QUESTION.unnamed;
}

// printCard(job, {name, offsetMin, printer, halt}): what the print card shows, as plain data.
// `printer` the printer object of the latest status, whose `current` naming this delivery job says
// whether Stop print is offered; `halt` the page's state of its Stop print (stopParts).
export function printCard(job, { name, offsetMin, printer: p = null, halt = null, now = null, answering = null, picture = null } = {}) {
  const time = (ms) => timeOfDay(ms, offsetMin ?? new Date(ms).getTimezoneOffset());
  const printer = name || T.THE_PRINTER;
  const printerAt = job.printerAt ?? null;
  const r = job.report;
  // the figures: the report's, or after a restart of the front server the kept ones
  const kept = wantsKept(r, job.figures) ? job.figures : null;
  const f = kept ? { ...r, ...kept.values } : r;
  const kind = kindOf(r, printerAt);
  const { at, mark } = trackOf(r, printerAt);
  const head = {
    sending: T.CARD_HEAD.sending(printer), starting: T.CARD_HEAD.starting, preparing: T.CARD_HEAD.preparing,
    printing: T.CARD_HEAD.printing, waiting: T.CARD_HEAD.waiting, failed: T.CARD_HEAD.failed,
  }[kind];
  const afterUpload = job.uploaded === true && r.state === 'running' && WAITS.has(r.stage);
  const share = shareOf(f, kind, afterUpload);
  // the figures are as of the last fresh word: the report's arrival, or, gone quiet, its last news;
  // kept figures, as of the report that brought them
  const lastNews = r.stale === true && isNumber(r.stale_age_s) ? job.arrivedAt - r.stale_age_s * 1000 : job.arrivedAt;
  const asOf = kept ? kept.at : lastNews;
  const cells = figureCells(f, kind, { asOf, time, sentAt: job.sentAt ?? null, estimate: estimateOf(job, now ?? job.arrivedAt) });
  // the stage in printer delivery's words, under the track; left out where it says what the head says;
  // a wait is never joined to the printer's stage
  let stage = typeof r.stage_label === 'string' && r.stage_label ? r.stage_label : null;
  if (stage && kind !== 'waiting' && typeof r.printer_stage_label === 'string' && r.printer_stage_label && r.printer_stage_label !== stage) stage = `${stage}: ${r.printer_stage_label}`;
  // (a failure's stage is the one it stopped in, which its red step on the track already shows)
  if (stage && (kind === 'failed' || stage.toLowerCase() === head.toLowerCase())) stage = null;
  // (nor printer delivery's "Printing" while the card waits under Starting for the printer's word)
  if (kind === 'starting' && r.stage === 'printing') stage = null;
  // a wait after the upload says first that the file is there, so the full bar never reads as a
  // step back to the waits before the upload
  if (afterUpload && stage) stage = `${T.FILE_ON_PRINTER} ${stage}`;
  const live = !FINAL.has(r.state);
  const beforeStart = r.state === 'queued' || (r.state === 'running' && BEFORE_START.has(r.stage));
  const cancelling = r.cancel_requested === true;
  const busy = job.busy !== null || job.limited;
  // the printer's own words of the fault it waits on, then what to do at the printer
  const waiting = kind === 'waiting' ? waitingMessage(r.printer_fault, r.at_the_printer, r.stage_label) : null;
  // Cancel sending until the relay allows the start, Stop print after: never both
  const cancelOffered = live && beforeStart && !job.cancelGone;
  const cur = p && isObject(p.current) && p.current.delivery === job.id ? p.current : null;
  const pastStart = live && !cancelOffered;
  const caughtUp = Boolean(cur) && p.state !== 'sending';
  const print = cur && words(cur.print) ? cur.print : job.id;
  const { printStop, stopNote } = stopParts({
    offered: pastStart && caughtUp && cur.stop_offered === true,
    waiting: pastStart && !caughtUp && Boolean(p && isObject(p.connector) && p.connector.outdated === false),
    printStop: live ? laterStop(r.print_stop, cur ? cur.print_stop : null) : null,
    halt: halt && halt.print === print ? halt : null,
    print,
    question: cur && throughClaude(cur.sender) ? questionOf(cur) : T.STOP_PRINT_QUESTION.yours(cur ? words(cur.description) : null),
  });
  if (!pastStart) printStop.offered = false;
  const warning = pastStart && answering && cur ? warningParts(cur, answering) : null;
  return {
    id: job.id,
    kind,
    head,
    pct: kind === 'preparing' || share === null ? '' : `${Math.floor(share * 100)}%`,
    bar: share ?? 0,
    file: isNumber(job.instances) ? T.PLATE_ON(job.instances, name) : (name || ''),
    track: trackSteps(at, mark, Array.isArray(r.printer_stages_seen) ? r.printer_stages_seen : job.seen, p),
    stage,
    cells,
    cancel: {
      offered: cancelOffered,
      disabled: busy || cancelling,
      label: cancelling ? T.CANCELLING : T.CANCEL_SENDING,
    },
    printStop,
    stopNote,
    stop: { offered: live && !beforeStart && r.stale === true, disabled: busy },
    // "these figures are from then": the moment the figures shown are as of, kept ones' included
    stale: live && r.stale === true ? T.NO_NEWS_FROM(printer, time(asOf)) : null,
    waiting: withWarning(waiting, warning),
    warning,
    // (`cur`: the printer object is of the printer this print is at)
    picture: picture && cur ? pictureParts(picture, { print, printer: p, waits: kind === 'waiting', now, offsetMin }) : null,
    refusal: job.refusal ? { kind: job.refusal.kind, what: job.refusal.what, todo: job.refusal.todo } : null,
  };
}

// currentCard(printer, {answeredAt, offsetMin, other}): the print card of a print this page does not
// follow (another user's, the user's own other plate, or one started at the printer), drawn from
// the printer object's `current` at each status answer, where the busy card stood. `other` is the
// page's state of its buttons for that delivery job: {busy, asked, cancelGone, refusal, limited}.
const CURRENT_KIND = { sending: 'sending', starting: 'starting', preparing: 'preparing', heating: 'preparing', printing: 'printing', waiting_for_person: 'waiting' };
const CURRENT_AT = { sending: 0, starting: 1, preparing: PREPARING_AT, printing: PRINTING_AT, waiting: PRINTING_AT };
export function currentCard(p, { answeredAt, offsetMin, other = null, stopOff = false, halt = null, now = null, answering = null, picture = null } = {}) {
  const time = (ms) => timeOfDay(ms, offsetMin ?? new Date(ms).getTimezoneOffset());
  const c = p.current;
  const kind = CURRENT_KIND[p.state] ?? 'printing';
  const printer = p.name || T.THE_PRINTER;
  const head = {
    sending: T.CARD_HEAD.sending(printer), starting: T.CARD_HEAD.starting, preparing: T.CARD_HEAD.preparing,
    printing: T.CARD_HEAD.printing, waiting: T.CARD_HEAD.waiting,
  }[kind];
  let share = null;
  if (kind === 'sending' && isNumber(c.sent_percent)) share = c.sent_percent / 100;
  else if ((kind === 'printing' || kind === 'waiting') && isNumber(c.percent)) share = c.percent / 100;
  if (share !== null) share = Math.min(1, Math.max(0, share));
  const asOf = c.stale === true && isNumber(c.stale_age_s) ? answeredAt - c.stale_age_s * 1000 : answeredAt;
  const id = typeof c.delivery === 'string' && c.delivery ? c.delivery : null;
  let file = T.STARTED_AT_PRINTER;
  if (c.from_penguinslicer) {
    const who = c.sender ? named(c.sender.you === true ? T.YOU : c.sender.name, c.sender) : null;
    file = who ? T.SENT_BY(typeof c.description === 'string' ? c.description : null, who) : (c.description ?? '');
  }
  const o = other && other.id === id ? other : null;
  const off = Boolean(o && (o.busy || o.limited));
  const cancelOffered = p.state === 'sending' && id !== null && !(o && o.cancelGone);
  const print = words(c.print);
  const { printStop, stopNote } = stopParts({
    offered: p.state !== 'sending' && print !== null && c.stop_offered === true,
    printStop: c.print_stop,
    halt: halt && print !== null && halt.print === print ? halt : null,
    print,
    question: questionOf(c),
  });
  if (cancelOffered || print === null) printStop.offered = false;
  const warning = answering && print !== null ? warningParts(c, answering) : null;
  return {
    id,
    kind,
    head,
    pct: kind === 'preparing' || share === null ? '' : `${Math.floor(share * 100)}%`,
    bar: share ?? 0,
    file,
    track: trackSteps(CURRENT_AT[kind], kind === 'waiting' ? 'wait' : 'now', c.printer_stages_seen, p),
    stage: null,
    cells: figureCells(c, kind, { asOf, time, sentAt: timeOf(c.sent_at) }),
    cancel: {
      offered: cancelOffered,
      disabled: off || Boolean(o && o.asked),
      label: o && o.asked ? T.CANCELLING : T.CANCEL_SENDING,
    },
    printStop,
    stopNote,
    stop: { offered: id !== null && p.state !== 'sending' && c.stale === true, disabled: stopOff },
    stale: c.stale === true ? T.NO_NEWS_FROM(printer, time(asOf)) : null,
    waiting: withWarning(kind === 'waiting' ? waitingMessage(c.printer_fault, c.at_the_printer, null) : null, warning),
    warning,
    picture: picture ? pictureParts(picture, { print: print ?? id, printer: p, waits: kind === 'waiting', now, offsetMin }) : null,
    refusal: o && o.refusal ? { ...o.refusal } : null,
  };
}

// ---- how a print ended (the contract's "How a print ended")
// An ending, from a delivery job's final report or from `last_print`: {kind, by, error, fault,
// layer, total, stages, fromReport}. kind 'done', 'stopped' (with `by`, the contract's
// `stopped_by`), 'failed' (with `error`, the error report), or 'other' (a real cancel, a print no
// longer followed or given up): no line.
const PRINT_ENDINGS = new Set(['delivery.print_failed', 'delivery.print_ended_while_waiting']);
function endingOfReport(r, seen = null) {
  const base = {
    fromReport: true, by: null, error: null,
    fault: isObject(r.printer_fault) ? r.printer_fault : null,
    layer: r.layer, total: r.total_layers, stages: Array.isArray(r.printer_stages_seen) ? r.printer_stages_seen : seen,
  };
  if (r.state === 'done') return { ...base, kind: 'done' };
  if (r.state === 'cancelled') return isObject(r.stopped_by) ? { ...base, kind: 'stopped', by: r.stopped_by } : { ...base, kind: 'other' };
  if (r.state === 'failed' && !(isErrorReport(r.error) && r.error.code === OUTCOME_UNKNOWN)) return { ...base, kind: 'failed', error: isErrorReport(r.error) ? r.error : null };
  return { ...base, kind: 'other' };
}
function endingOfLast(last) {
  const kind = { done: 'done', stopped: 'stopped', failed: 'failed' }[last.ended] ?? 'other';
  return {
    fromReport: false, kind,
    by: isObject(last.stopped_by) ? last.stopped_by : null,
    error: isErrorReport(last.error) ? last.error : null,
    fault: isObject(last.printer_fault) ? last.printer_fault : null,
    layer: last.layer, total: last.total_layers, stages: null,
  };
}

// endedLine(ending, time): {kind, line, todo, fault, details, sliceAgain}, or null for an ending
// that has no line. The wizard writes the line in the browser's time; a failure of the print is
// followed by the printer's sentence for its fault; a send that failed before the print is its
// error report's own sentences. Details (folded): the layer reached, the stages seen, the code.
// `sender` is the print's, when the status named it: who sent it through Claude.
function endedLine(e, time, sender = null) {
  if (!e || e.kind === 'other') return null;
  let line;
  let head;
  let todo = null;
  let fault = null;
  if (e.kind === 'done') { line = (throughClaude(sender) ? T.ENDED.doneWithClaude : T.ENDED.done)(time); head = T.ENDED_HEAD.done; }
  else if (e.kind === 'stopped') {
    const by = e.by || {};
    if (by.kind === 'user' && by.you === true && !throughClaude(by)) { line = T.ENDED.stoppedByYou(time); head = T.ENDED_HEAD.stoppedByYou; }
    else if (by.kind === 'user' && (by.you === true || words(by.name))) {
      const who = named(by.you === true ? T.YOU : by.name, by);
      line = T.ENDED.stoppedBy(who, time);
      head = T.ENDED_HEAD.stoppedBy(who);
    }
    else if (by.kind === 'printer') { line = T.ENDED.stoppedAtPrinter(time); head = T.ENDED_HEAD.stoppedAtPrinter; }
    else { line = T.ENDED.stopped(time); head = T.ENDED_HEAD.stopped; }
  } else if (e.error && e.error.code === 'delivery.print_ended_while_waiting') {
    line = T.ENDED.endedWhileWaiting(time);
    head = T.ENDED_HEAD.endedWhileWaiting;
    fault = faultLine(e.fault);
  } else if (!e.error || PRINT_ENDINGS.has(e.error.code)) {
    line = T.ENDED.failed(time);
    head = T.ENDED_HEAD.failed;
    fault = faultLine(e.fault);
  } else {
    line = e.error.message;
    head = null;
    todo = typeof e.error.remedy === 'string' && e.error.remedy ? e.error.remedy : null;
  }
  // (a finish is the note as it always was: the plain line with its tick, no Details)
  const details = [];
  if (e.kind === 'done') return { kind: e.kind, line, head, todo, fault, details, sliceAgain: false };
  if (isNumber(e.layer) && isNumber(e.total) && e.total > 0) details.push([T.ENDED_DETAILS.layer, T.LAYER_OF(e.layer, e.total)]);
  const stages = Array.isArray(e.stages) ? e.stages.filter((s) => typeof s === 'string' && s) : [];
  if (stages.length) details.push([T.ENDED_DETAILS.stages, stages.map(T.STAGE_WORDS).join(', ')]);
  if (e.fault && typeof e.fault.code === 'string' && e.fault.code) details.push([T.ENDED_DETAILS.code, e.fault.code]);
  return { kind: e.kind, line, head, todo, fault, details, sliceAgain: Boolean(e.error && e.error.action === 'slice_again') };
}

// endedCard(latest, {name, offsetMin, plate}): the Send step's card of the user's last print, the
// most prominent thing on the step once a print has ended (the owner's testing, Sat 2026-12-05):
// {kind, head, what, bar, cells, fault, todo, details, sliceAgain, samePlate}, or null for an ending
// that has no line. Its head says how it ended; `what` what was printed (the front server's
// description, else the instances, on the printer); its cells when it ended, how long it took from
// the send where both moments are known, the layer reached of a print that did not finish, and
// when it was sent; then the printer's own sentence, the remedy, the folded Details and Slice
// again, as the line. `samePlate` says whether the plate on the step is the one printed; `picture`
// is the camera's (print-picture.js), offered for a print that failed.
//
// The time (the design of Mon 2026-12-07): `latest.when` (whenOfLatest), from the status's
// `last_ending` for the same delivery job, is an exact time, a span or a bound; the line says it in
// its honest form, and the cell is the time for an exact one, else "between …" or "before …" under
// "ended" or "finished"; how long it took only for an exact time.
// Whether `delivery` is the last print the printer of printer object `p` had: another printer may be
// chosen since, or another print begun.
function endedThere(p, delivery) {
  return isObject(p) && !p.current && [p.last_ending, p.last_print].some((e) => isObject(e) && e.delivery === delivery);
}
function endedCard(latest, { name, offsetMin, plate, now, printer, picture }) {
  const time = (ms) => timeOfDay(ms, offsetMin ?? new Date(ms).getTimezoneOffset());
  const when = whenOfLatest(latest);
  const e = endedLine(latest.ending, whenWords(when, { now, offsetMin }), latest.sender);
  if (!e) return null;
  // a send that failed before the print: a short head of the page's, printer delivery's two
  // sentences under it, and no time it "took", since nothing printed
  const notStarted = e.head === null;
  let what = null;
  if (words(latest.description)) what = T.PRINTED_ON(latest.description, name);
  else if (isNumber(latest.instances)) what = T.PLATE_ON(latest.instances, name);
  else if (name) what = T.PRINTED_ON(null, name);
  const exact = when.kind === 'exact';
  const cells = [exact
    ? [whenWords(when, { now, offsetMin, bare: true }), e.kind === 'done' ? T.ENDED_CELL.finished : T.ENDED_CELL.ended]
    : [whenWords(when, { now, offsetMin }), e.kind === 'done' ? T.ENDED_CELL.finishedWhen : T.ENDED_CELL.endedWhen]];
  const sentAt = isNumber(latest.sentAt) ? latest.sentAt : null;
  if (exact && !notStarted && sentAt !== null && latest.endedAt - sentAt >= 60_000) cells.push([hoursMinutes((latest.endedAt - sentAt) / 60_000), T.ENDED_CELL.took]);
  const { layer, total } = latest.ending;
  if (e.kind !== 'done' && isNumber(layer) && isNumber(total) && total > 0) cells.push([T.LAYER_OF(layer, total), T.ENDED_CELL.layer]);
  if (sentAt !== null) cells.push([time(sentAt), T.ENDED_CELL.sentAt]);
  return {
    kind: e.kind,
    head: notStarted ? T.ENDED_HEAD.notStarted : e.head,
    what,
    bar: e.kind === 'done' ? 1 : null,
    cells,
    fault: e.fault,
    todo: notStarted ? [e.line, e.todo].filter(Boolean).join(' ') : e.todo,
    printed: !notStarted,
    // of a print that failed at the printer, while the printer has gone on to no other
    picture: e.kind === 'failed' && !notStarted && endedThere(printer, latest.delivery)
      ? pictureParts(picture, { print: latest.delivery, printer, waits: true, now, offsetMin }) : null,
    // (the layer reached is a figure of the card, so Details keep the stages and the code)
    details: e.details.filter(([label]) => label !== T.ENDED_DETAILS.layer),
    sliceAgain: e.sliceAgain,
    samePlate: Boolean(latest.slice) && latest.slice === plate,
  };
}

// The time of the user's latest ended print: the status's last ending for the same delivery job,
// when the page has one (`latest.when`), else an exact time at the moment the page knows.
function whenOfLatest(latest) {
  return latest.when ?? { kind: 'exact', end: latest.endedAt, after: latest.endedAt };
}

// createPrinting({api, clock, store, slicing, printerStatus, panel, offsetMin, random, follow,
// newsWindowMs}): `newsWindowMs` is the news window, which the card of the last print and the
// last-print note last for, from the end (from `ended_after` for a span).
//   slicing   {model, kept(slice, kept), hold(slice), sliceAgain(), cameBack()}: the sliced plate,
//             whose keeping a delivery job holds and then moves
//   model()   {card, note, ended, noteShown, button}: the print card (the followed delivery job's,
//             else one drawn from the status's `current` of a print this page does not follow, else
//             null), the one line for how the user's latest print ended (`note`, its words;
//             `ended`, endedLine's whole) and whether it shows on the step the panel shows, and the
//             words of Send while the user's own plate is on its way or printing (null otherwise)
//   follow(delivery, {slice})  a delivery job object (an accepted send's, or `live`): followed
//   sent(slice, delivery, {printer, configuration})  a send accepted for `slice`, to the printer of
//             that id in that configuration (neither from a front server of before): the note goes, a cancel's notification
//             goes, the sliced file's expiry held; the delivery job followed (or, without one the
//             page can read, found through GET /api/printer/mine)
//   live()    {label} while the followed delivery job has not ended, else null
//   cancel(), stopPrint(), stopFollowing(id?), sliceAgain()
//   warning   the page's part of answering the printer's warning (pause-warning.js): answer(kind)
//   picture   the camera's picture on the card (print-picture.js): take(of), gone(id), close()
//   stopState(id)  {off, what, todo} for the printer details' Stop following of delivery job `id`
//             (its rate limit's wait and refusal), or null
//   find(slice), resume(found, {quiet}): coming back, through GET /api/printer/mine
//   start()   at the opening: the user's last print for the note, on the step that opens
//   forget()  forgets the opening's answer of GET /api/printer/mine
//   subscribe(listener)
export function createPrinting({ api, clock, store, slicing, printerStatus, panel, offsetMin, random = Math.random, follow = followJob, newsWindowMs = NEWS_WINDOW_MS, takePicture }) {
  const listeners = new Set();
  let job = null;          // the followed delivery job
  let follower = null;
  let latest = null;       // the user's latest delivery job known to have ended: {delivery, endedAt, ending}
  const dismissed = new Set();
  let noteTimer = null;
  let noteOn = null;       // the step the note shows on besides the Send step, when the user came back
  let openingLive = false; // the opening's GET /api/printer/mine named a live delivery job
  let mineAsked = null;
  let aside = null;        // Stop following refused for a delivery job not followed: {id, what, todo, limited, timer}
  let started = false;     // the opening's coming back has decided what this page follows
  let opened = false;      // GET /api/printer/mine has answered, since `started`
  let settling = null;     // the GET /api/printer/mine in flight that settles `opened` and `awaiting`
  const followedHere = new Set(); // the delivery jobs this page has followed
  const liveSlices = new Map();   // delivery job -> its slice job, as GET /api/printer/mine named those not ended
  let awaiting = null;     // a 202 of this page's whose delivery job it could not read, {slice},
                           // until GET /api/printer/mine answers it
  let other = null;        // the buttons of the card of a print this page does not follow:
                           // {id, busy, asked, cancelGone, refusal, limited, timer}
  let halt = null;         // the page's Stop print of the print `print` (stopParts): {print, busy,
                           // asked (a 202 whose print stop no news has shown yet), refusal,
                           // limited, gone, timer}

  const tell = () => { for (const listener of [...listeners]) listener(); };
  const printer = () => {
    const s = store.get().printerStatus;
    return s && isPrinter(s.printer) ? s.printer : null;
  };
  const nameOf = (p) => (p && typeof p.name === 'string' && p.name ? p.name : null);
  const printerName = () => nameOf(printer());
  // The printer of a delivery job, whichever printer is chosen now: the one of the printers list
  // whose print it is, or the one it was sent to; the chosen one when the list tells neither.
  function printerOf(j) {
    const printers = store.get().printers?.printers ?? [];
    const on = printers.find((p) => p.current && p.current.delivery === j.id);
    if (on) j.printer = on.id;
    const p = on ?? printers.find((x) => x.id === j.printer);
    return isPrinter(p) ? p : printer();
  }
  // The printer of the card shown: the followed delivery job's, else the chosen one.
  const cardPrinter = () => (cardShown() ? printerOf(job) : printer());
  const warning = createPauseWarning({ api, clock, printerStatus, printer: cardPrinter, tell });
  const picture = createPrintPicture({ takePicture, tell });
  const doneSlice = () => {
    const m = slicing.model();
    return m && m.kind === 'done' ? m.slice : null;
  };
  const instancesNow = () => {
    const m = slicing.model();
    const list = m && m.body && Array.isArray(m.body.instances) ? m.body.instances : null;
    return list ? list.length : null;
  };
  // The print time of sliced plate `slice` in seconds, while it is the plate on the step, else null.
  const printTimeOf = (slice) => {
    const m = slicing.model();
    if (!slice || !m || m.kind !== 'done' || m.slice !== slice) return null;
    const s = m.details && isObject(m.details.summary) ? m.details.summary.print_time_s : null;
    return isNumber(s) && s > 0 ? s : null;
  };
  const path = (id, tail = '') => `${DELIVERIES}/${encodeURIComponent(id)}${tail}`;

  // ---- the last-print note
  function noteEnd() {
    if (noteTimer !== null) { clock.cancel(noteTimer); noteTimer = null; }
    if (!latest || !endedLine(latest.ending, '')) return;
    const left = windowFrom(whenOfLatest(latest)) + newsWindowMs - clock.now();
    if (left > 0) noteTimer = clock.after(left, () => { noteTimer = null; tell(); });
  }
  // An end of one of the user's delivery jobs, from any source: the latest is the one the note is about.
  // A print that ended before the page saw the group with no printer paired belongs to an earlier
  // pairing, and is never the note.
  const unpairedAt = () => {
    const s = store.get().printerStatus;
    return s && isNumber(s.unpairedAt) ? s.unpairedAt : null;
  };
  // `ending` is endingOfReport's or endingOfLast's. For the same delivery job, the status's moment
  // replaces the page's, and an ending read from its final report (which carries the stages seen)
  // is kept over the status's shorter one.
  // `about` is what else a source knows of the print, for the Send step's card of it: {sentAt, slice,
  // instances, description, printer, sender}, `printer` the id of the one it was on; for the same delivery job,
  // what one source knows and the other does not is kept.
  const ABOUT_FIELDS = ['sentAt', 'slice', 'instances', 'description', 'printer', 'sender'];
  function ended(delivery, endedAt, ending, about = {}) {
    if (typeof delivery !== 'string' || !delivery || dismissed.has(delivery) || !isNumber(endedAt) || !ending) return;
    const unpaired = unpairedAt();
    if (unpaired !== null && endedAt <= unpaired) return;
    const known = {};
    for (const f of ABOUT_FIELDS) if (about[f] !== undefined && about[f] !== null) known[f] = about[f];
    if (latest && latest.delivery === delivery) {
      const kept = {};
      for (const f of ABOUT_FIELDS) if (latest[f] !== undefined && latest[f] !== null) kept[f] = latest[f];
      latest = {
        ...kept, ...known, delivery, endedAt, ending: latest.ending.fromReport && !ending.fromReport ? latest.ending : ending,
        // (the last ending's honest time, once the status has given it, is kept)
        ...(latest.when ? { when: latest.when } : {}),
      };
    } else if (!latest || endedAt > latest.endedAt) latest = { ...known, delivery, endedAt, ending };
    else return;
    noteEnd();
  }
  function ownLive() {
    if (job && !FINAL.has(job.report.state)) return true;
    const p = printer();
    return Boolean(openingLive || (p && p.current && p.current.sender && p.current.sender.you === true));
  }
  // The one line for how the user's latest print ended, where the last-print note stands, or null.
  function note() {
    if (!latest || ownLive()) return null;
    const when = whenOfLatest(latest);
    if (clock.now() - windowFrom(when) >= newsWindowMs) return null;
    return endedLine(latest.ending, whenWords(when, { now: clock.now(), offsetMin }), latest.sender);
  }

  // ---- the followed delivery job
  function stopFollower() {
    if (follower) { follower.stop(); follower = null; }
  }
  function drop() {
    stopFollower();
    if (job && job.limitTimer !== null) clock.cancel(job.limitTimer);
    job = null;
  }

  // The card stands while the followed delivery job has not ended; its end is one line in the
  // place of the last-print note.
  function cardShown() {
    return Boolean(job) && !FINAL.has(job.report.state);
  }

  function track(delivery, { slice = null, printer: sentTo = null, configuration = null } = {}) {
    drop();
    followedHere.add(delivery.id);
    const jobSlice = typeof delivery.slice === 'string' ? delivery.slice : slice;
    job = {
      id: delivery.id,
      slice: jobSlice,
      printer: sentTo,
      configuration: configurationOf(delivery, configuration ?? store.get().group),
      // the sliced plate's own print time, for the estimate while the printer gives no time left:
      // known only while the plate on the step is the one sent (printTimeOf, asked again until known)
      printTimeS: printTimeOf(jobSlice),
      sentAt: timeOf(delivery.sent_at),
      endedAt: timeOf(delivery.ended_at),
      report: delivery.progress,
      printerAt: isDeliveryReport(delivery.progress) ? printerPlace(delivery.progress, null) : null,
      figures: isDeliveryReport(delivery.progress) ? keptFigures(delivery.progress, clock.now(), null) : null,
      uploaded: isDeliveryReport(delivery.progress) ? uploadedOf(delivery.progress, false) : false,
      seen: isDeliveryReport(delivery.progress) && Array.isArray(delivery.progress.printer_stages_seen) ? delivery.progress.printer_stages_seen : null,
      arrivedAt: clock.now(),
      instances: instancesNow(),
      cancelGone: false,
      refusal: null,
      busy: null,
      limited: false,
      limitTimer: null,
      stopped: false,
    };
    return job;
  }

  // A delivery job's final report: the card goes, the sliced file's keeping moves, the status is
  // asked, and what the user should know of the end is said: its one line where the last-print
  // note stands, or for a real cancel and a print no longer followed, a notification.
  function finish(j, { told }) {
    stopFollower();
    if (j.endedAt === null) j.endedAt = clock.now();
    const r = j.report;
    panel.dropNotice(BACK_PRINT_NOTICE);
    if (Object.prototype.hasOwnProperty.call(r, 'sliced_file_kept') && j.slice) slicing.kept(j.slice, r.sliced_file_kept ?? null);
    const unknown = r.state === 'failed' && isErrorReport(r.error) && r.error.code === OUTCOME_UNKNOWN;
    const name = nameOf(printerOf(j)) || T.THE_PRINTER;
    ended(j.id, j.endedAt, endingOfReport(r, j.seen), { sentAt: j.sentAt, slice: j.slice, instances: j.instances, printer: j.printer });
    // a stopped print's final report is `cancelled` with `stopped_by`: never "Sending cancelled"
    if (told && r.state === 'cancelled' && !isObject(r.stopped_by)) {
      panel.notify({ kind: 'info', what: T.CANCELLED_WHAT(name), todo: T.CANCELLED_TODO, key: STILL_HERE_NOTICE });
    } else if (told && unknown) {
      if (j.stopped) panel.notify({ kind: 'info', what: T.STOPPED_YOURS_WHAT(name), todo: T.STOPPED_YOURS_TODO, key: 'print-not-followed' });
      else panel.notify({ kind: 'warn', what: r.error.message, todo: r.error.remedy, key: 'print-not-followed' });
    }
    if (job === j) drop();
    if (told) printerStatus.refresh();
    tell();
  }

  // A report taken as the delivery job's current one: from its stream, or asked.
  function take(j, r) {
    if (j !== job || !isReportOf(r, j.id)) return;
    // the start allowed: the status is asked at once, for whether Stop print is offered
    const wasBefore = j.report.state === 'queued' || (j.report.state === 'running' && BEFORE_START.has(j.report.stage));
    if (wasBefore && r.state === 'running' && !BEFORE_START.has(r.stage)) printerStatus.refresh();
    if (halt) halt.asked = false;
    j.report = r;
    j.printerAt = printerPlace(r, j.printerAt);
    j.figures = keptFigures(r, clock.now(), j.figures);
    j.uploaded = uploadedOf(r, j.uploaded);
    // the stages seen, kept through a report that does not carry them (a restart's first)
    if (Array.isArray(r.printer_stages_seen)) j.seen = r.printer_stages_seen;
    j.arrivedAt = clock.now();
    if (FINAL.has(r.state)) finish(j, { told: true });
    else tell();
  }

  // The requests about a delivery job name the configuration it was sent in.
  const apiOf = (j) => ({ ...api, ...api.forConfiguration(() => j.configuration) });

  function startFollowing(j) {
    stopFollower();
    if (FINAL.has(j.report.state)) return;
    follower = follow({
      api: apiOf(j), clock, random, path: path(j.id), firstIsCurrent: true,
      onReport: (r) => take(j, r),
      onRefused: (report) => {
        if (j !== job) return;
        follower = null;
        if (report.code === 'front.delivery_unknown') { recover(j); return; }
        j.refusal = { kind: 'error', what: report.message, todo: report.remedy ?? null };
        tell();
      },
    });
  }

  function followDelivery(delivery, options = {}) {
    if (!isDeliveryOf(delivery)) return null;
    const j = track(delivery, options);
    if (FINAL.has(j.report.state)) finish(j, { told: false });
    else { startFollowing(j); tell(); }
    return j;
  }

  // The followed delivery job is not known to the front server: the user's own delivery jobs say
  // what became of it (the contract's front.delivery_unknown).
  async function recover(j) {
    mineAsked = null;
    const answer = await api.get(MINE);
    if (j !== job) return;
    const body = answer.ok && isObject(answer.body) ? answer.body : {};
    // the very delivery job the front server did not know is not followed again, so that two
    // answers that disagree never make the page ask in a loop
    const live = livesOf(body).find((d) => d.slice === j.slice && d.id !== j.id);
    if (live) {
      followDelivery(live);
      return;
    }
    if (isDeliveryOf(body.last_print) && body.last_print.slice === j.slice) {
      const k = track(body.last_print);
      finish(k, { told: true });
      return;
    }
    drop();
    tell();
  }

  async function askReport(j) {
    const answer = await apiOf(j).get(path(j.id));
    if (j !== job) return;
    if (answer.ok && answer.body && isDeliveryReport(answer.body.progress)) take(j, answer.body.progress);
    else if (!answer.ok && answer.report && answer.report.code === 'front.delivery_unknown') recover(j);
  }

  // A refusal that names a wait (the user's limit): its sentence on the card, Cancel sending and
  // Stop following off for its Retry-After.
  function limit(j, answer) {
    const s = answer.retryAfterS > 0 ? answer.retryAfterS : PAIRING_RATE_LIMIT_FALLBACK_S;
    j.refusal = { kind: 'error', what: answer.report.message, todo: answer.report.remedy ?? null, limit: true };
    j.limited = true;
    if (j.limitTimer !== null) clock.cancel(j.limitTimer);
    j.limitTimer = clock.after(s * 1000, () => {
      j.limitTimer = null;
      j.limited = false;
      if (j.refusal && j.refusal.limit) j.refusal = null;
      tell();
    });
  }

  // ---- the card of a print this page does not follow, from the status's `current`
  // Whether the status's print is one of the user's own that this page may follow (the Send step's
  // 'mine'): its card is then the followed delivery job's, never one drawn from the status.
  function currentShown() {
    const p = printer();
    if (!p || !p.current) return null;
    const c = p.current;
    if (c.sender && c.sender.you === true && !elsewhere(c.delivery)) return null;
    return p;
  }
  function otherCard() {
    const p = currentShown();
    if (!p) return null;
    const id = typeof p.current.delivery === 'string' ? p.current.delivery : null;
    // what the page said of another delivery job goes with it
    if (other && other.id !== id) clearOther();
    const s = id ? stopState(id) : null;
    const status = store.get().printerStatus;
    return currentCard(p, { answeredAt: status && isNumber(status.answeredAt) ? status.answeredAt : clock.now(), offsetMin, other, stopOff: Boolean(s && s.off), halt, now: clock.now(), answering: warning.state, picture: picture.state });
  }
  // The card shown: the followed delivery job's, else one drawn from the status's `current`.
  function shownCard() {
    if (!cardShown()) return otherCard();
    // (the sliced plate's details may arrive after the card began: a returning page)
    if (job.printTimeS === null) job.printTimeS = printTimeOf(job.slice);
    const p = printerOf(job);
    return printCard(job, { name: nameOf(p), offsetMin, printer: p, halt, now: clock.now(), answering: warning.state, picture: picture.state });
  }
  function clearOther() {
    if (other && other.timer !== null) clock.cancel(other.timer);
    other = null;
  }
  // Cancel sending on the card of a print this page does not follow: the delivery job's cancel,
  // then the status asked, whose next answer draws the card. Its refusals as on the user's own card.
  async function cancelOther(c) {
    if (!c.cancel.offered || c.cancel.disabled) return { ok: false };
    if (!other || other.id !== c.id) { clearOther(); other = { id: c.id, busy: false, asked: false, cancelGone: false, refusal: null, limited: false, timer: null }; }
    const o = other;
    o.busy = true;
    tell();
    const answer = await api.post(path(o.id, '/cancel'), { group: printer()?.configuration });
    o.busy = false;
    if (answer.ok) {
      o.asked = true;
      o.refusal = null;
      printerStatus.refresh();
      tell();
      return { ok: true };
    }
    if (answer.stopped || other !== o) { tell(); return { ok: false }; }
    const { report } = answer;
    if (START_REFUSALS.has(report.code)) {
      o.cancelGone = true;
      o.refusal = { kind: 'warn', what: report.message, todo: report.remedy ?? null };
    } else if (report.code === 'delivery.already_finished' || report.code === 'front.delivery_unknown') printerStatus.refresh();
    else if (report.code === 'delivery.rate_limited') {
      const s = answer.retryAfterS > 0 ? answer.retryAfterS : PAIRING_RATE_LIMIT_FALLBACK_S;
      o.refusal = { kind: 'error', what: report.message, todo: report.remedy ?? null };
      o.limited = true;
      o.timer = clock.after(s * 1000, () => {
        o.timer = null;
        o.limited = false;
        o.refusal = null;
        tell();
      });
    } else o.refusal = { kind: 'error', what: report.message, todo: report.remedy ?? null };
    tell();
    return { ok: false };
  }

  async function cancel() {
    const j = job;
    if (!cardShown()) {
      const c = otherCard();
      return c ? cancelOther(c) : { ok: false };
    }
    const c = printCard(j, { name: nameOf(printerOf(j)), offsetMin });
    if (!c.cancel.offered || c.cancel.disabled) return { ok: false };
    j.busy = 'cancel';
    tell();
    const answer = await apiOf(j).post(path(j.id, '/cancel'), {});
    j.busy = null;
    // the stream may have brought the cancelled report first, which ended the following
    if (answer.ok) {
      if (answer.body && isDeliveryReport(answer.body.progress)) take(j, answer.body.progress);
      tell();
      return { ok: true };
    }
    if (j !== job || answer.stopped) { tell(); return { ok: false }; }
    const { report } = answer;
    if (START_REFUSALS.has(report.code)) {
      // the start may already be under way: Cancel sending goes, the card goes on following
      j.cancelGone = true;
      j.refusal = { kind: 'warn', what: report.message, todo: report.remedy ?? null };
    } else if (report.code === 'delivery.already_finished') askReport(j);
    else if (report.code === 'front.delivery_unknown') recover(j);
    else if (report.code === 'delivery.rate_limited') limit(j, answer);
    else j.refusal = { kind: 'error', what: report.message, todo: report.remedy ?? null };
    tell();
    return { ok: false };
  }

  // Stop print on the card shown, after its question (panel/print-card.js): POST
  // /api/printer/print-stop naming the card's print; the 202's printer shown at once. Its refusals,
  // as the contract's table of codes says: the sentence beside Stop print; a print that ended, or
  // one not known, asked about as for Cancel sending; a print not started, asked about so that
  // the card offers Cancel sending; a connector that cannot stop, Stop print gone for that print;
  // the rate limit, Stop print off for its wait.
  function clearHalt() {
    if (halt && halt.timer !== null) clock.cancel(halt.timer);
    halt = null;
  }
  async function stopPrint() {
    const c = shownCard();
    if (!c || !c.printStop.offered || c.printStop.disabled || !c.printStop.print) return { ok: false };
    const { print } = c.printStop;
    if (!halt || halt.print !== print) { clearHalt(); halt = { print, busy: false, asked: false, refusal: null, limited: false, gone: false, timer: null }; }
    const h = halt;
    const j = cardShown() && c.id === job.id ? job : null;
    h.busy = true;
    h.refusal = null;
    tell();
    const answer = await api.post(PRINT_STOP, { json: { print }, group: j ? j.configuration : printer()?.configuration });
    h.busy = false;
    if (answer.ok) {
      if (answer.body && isPrinter(answer.body.printer)) printerStatus.show(answer.body.printer);
      else { h.asked = true; printerStatus.refresh(); }
      tell();
      return { ok: true };
    }
    if (answer.stopped || halt !== h) { tell(); return { ok: false }; }
    const { report } = answer;
    const sentence = (kind) => ({ kind, what: report.message, todo: report.remedy ?? null });
    const following = j && j === job;
    if (report.code === 'delivery.already_finished') { if (following) askReport(j); else printerStatus.refresh(); }
    else if (report.code === 'front.delivery_unknown') { if (following) recover(j); else printerStatus.refresh(); }
    else if (report.code === 'delivery.not_started') {
      h.refusal = sentence('warn');
      if (following) askReport(j);
      printerStatus.refresh();
    } else if (report.code === 'delivery.nothing_printing') {
      h.refusal = sentence('warn');
      printerStatus.refresh();
    } else if (report.code === 'delivery.print_stop_unavailable') {
      h.refusal = sentence('warn');
      h.gone = true;
    } else if (report.code === 'delivery.rate_limited') {
      const s = answer.retryAfterS > 0 ? answer.retryAfterS : PAIRING_RATE_LIMIT_FALLBACK_S;
      h.refusal = sentence('error');
      h.limited = true;
      h.timer = clock.after(s * 1000, () => {
        h.timer = null;
        h.limited = false;
        h.refusal = null;
        tell();
      });
    } else h.refusal = sentence('error');
    tell();
    return { ok: false };
  }

  // Stop following of a delivery job the page does not follow (the printer details' link, for
  // another tab's plate): its refusal's sentence and its rate limit's wait, shown where the link is.
  function clearAside() {
    if (aside && aside.timer !== null) clock.cancel(aside.timer);
    aside = null;
  }
  function asideRefused(id, answer) {
    clearAside();
    const { report } = answer;
    if (STOP_REFUSALS.has(report.code) || report.code === 'front.delivery_unknown') return;
    aside = { id, what: report.message, todo: report.remedy ?? null, limited: false, timer: null };
    if (report.code !== 'delivery.rate_limited') return;
    const s = answer.retryAfterS > 0 ? answer.retryAfterS : PAIRING_RATE_LIMIT_FALLBACK_S;
    const a = aside;
    a.limited = true;
    a.timer = clock.after(s * 1000, () => {
      a.timer = null;
      if (aside === a) { aside = null; tell(); }
    });
  }
  // stopState(id): {off, what, todo} for the link of delivery job `id`, or null when it has nothing
  // to say and is on: off while a press is answered or a rate limit's wait runs
  function stopState(id) {
    if (job && job.id === id) {
      const off = job.busy !== null || job.limited;
      const r = job.refusal && job.refusal.limit ? job.refusal : null;
      return off || r ? { off, what: r ? r.what : null, todo: r ? r.todo : null } : null;
    }
    if (aside && aside.id === id) return { off: aside.limited, what: aside.what, todo: aside.todo };
    return null;
  }

  async function stopFollowing(id = job ? job.id : null) {
    if (typeof id !== 'string' || !id) return { ok: false };
    const j = job && job.id === id ? job : null;
    if (j && (j.busy !== null || j.limited)) return { ok: false };
    if (!j && aside && aside.id === id && aside.limited) return { ok: false };
    if (j) { j.busy = 'stop'; j.stopped = true; tell(); }
    const answer = await api.post(path(id, '/stop-following'), { group: j ? j.configuration : printer()?.configuration });
    if (j) j.busy = null;
    if (!j && !answer.stopped) { if (answer.ok) clearAside(); else asideRefused(id, answer); }
    if (answer.ok) {
      // the stream may have brought the final report first, which ended the following and said so
      if (j) take(j, answer.body && answer.body.progress);
      else {
        panel.notify({ kind: 'info', what: T.STOPPED_YOURS_WHAT(printerName() || T.THE_PRINTER), todo: T.STOPPED_YOURS_TODO, key: 'print-not-followed' });
        printerStatus.refresh();
        tell();
      }
      tell();
      return { ok: true };
    }
    if (answer.stopped || (j && j !== job)) { tell(); return { ok: false }; }
    const { report } = answer;
    if (j) j.stopped = false;
    if (!j) {
      printerStatus.refresh();
    } else if (STOP_REFUSALS.has(report.code)) askReport(j);
    else if (report.code === 'front.delivery_unknown') recover(j);
    else if (report.code === 'delivery.rate_limited') limit(j, answer);
    else j.refusal = { kind: 'error', what: report.message, todo: report.remedy ?? null };
    tell();
    return { ok: false };
  }

  // ---- the user's own delivery jobs, for a returning page
  // Resolves once the printer's status has first answered: a front server without the printer's
  // requests (a front server of phase 2) is then known, and is not asked GET /api/printer/mine.
  function statusKnown() {
    if (store.get().printerStatus) return Promise.resolve(store.get().printerStatus);
    return new Promise((resolve) => {
      const off = store.subscribe((state) => {
        if (state.printerStatus) { off(); resolve(state.printerStatus); }
      });
    });
  }
  function mine() {
    if (!mineAsked) {
      mineAsked = statusKnown().then((status) => (status.offered === false ? null : api.get(MINE)))
        .then((answer) => {
          const body = answer && answer.ok && isObject(answer.body) ? answer.body : null;
          if (body) for (const live of livesOf(body)) if (typeof live.slice === 'string') liveSlices.set(live.id, live.slice);
          return body;
        });
    }
    return mineAsked;
  }

  async function find(slice) {
    const body = await mine();
    if (!body) return null;
    const live = livesOf(body).find((d) => d.slice === slice);
    if (live) return { kind: 'live', job: live };
    const last = body.last_print;
    if (isDeliveryOf(last) && last.slice === slice && FINAL.has(last.progress.state)) {
      const kept = last.progress.sliced_file_kept;
      if (isObject(kept) && isNumber(kept.expires_in_s) && kept.expires_in_s > 0) return { kind: 'ended', job: last };
    }
    return null;
  }

  async function resume(found, { quiet }) {
    if (!found) return;
    if (found.kind === 'live') {
      if (!followDelivery(found.job)) return;
      if (!quiet) {
        if (!printerName()) await printerStatus.refresh();
        if (job && !FINAL.has(job.report.state)) {
          panel.notify({ kind: 'info', what: T.BACK_PRINTING(nameOf(printerOf(job)) || T.THE_PRINTER), todo: '', key: BACK_PRINT_NOTICE });
        }
      }
      return;
    }
    const j = track(found.job);
    finish(j, { told: false });
  }

  async function start() {
    if (slicing.cameBack) await slicing.cameBack();
    const body = await mine();
    if (body) {
      if (isObject(body.live)) openingLive = true;
      const last = body.last_print;
      if (isObject(last) && isDeliveryReport(last.progress) && FINAL.has(last.progress.state)) {
        ended(last.id, timeOf(last.ended_at), endingOfReport(last.progress), {
          sentAt: timeOf(last.sent_at), slice: typeof last.slice === 'string' ? last.slice : null,
          instances: last.slice === doneSlice() ? instancesNow() : null,
        });
      }
    }
    noteOn = store.get().step;
    // a refusal leaves unknown whether a print of this page's plate goes on unfollowed, until the
    // status next names a print of the user's that the page cannot place (`unplaced`)
    opened = body !== null;
    started = true;
    tell();
  }

  // Asks GET /api/printer/mine, unless an ask of it is in flight (or `again`, for a 202 asked after
  // that ask): its answer names the slice jobs of the delivery jobs that have not ended, and only an
  // answer lets a print this page does not follow be said to be another plate's (`opened`), and a
  // 202's delivery job be found (`awaiting`). Asked after a 202 the page could not read, and after a
  // refusal at the next status that names a print of the user's the page cannot place; an answer for
  // an earlier 202 settles nothing.
  function settle({ again = false } = {}) {
    if (settling && !again) return;
    const wait = awaiting;
    mineAsked = null;
    const p = mine();
    settling = p;
    p.then((body) => {
      if (settling === p) settling = null;
      if (!body) return;
      if (started) opened = true;
      if (wait && awaiting === wait) {
        awaiting = null;
        const live = livesOf(body).find((d) => d.slice === wait.slice);
        if (live) followDelivery(live, wait);
      }
      tell();
    });
  }

  // A print of the user's, named by the status, that the page cannot yet place: not followed here,
  // while a 202 awaits, or after the opening while `opened` is false.
  function unplaced() {
    const p = printer();
    const c = p && p.current;
    if (!c || !c.sender || c.sender.you !== true || typeof c.delivery !== 'string' || !c.delivery) return false;
    if (followedHere.has(c.delivery)) return false;
    if (awaiting) return true;
    return started && !opened;
  }

  // elsewhere(delivery): whether the user's own delivery job `delivery` (the status's
  // `current.delivery`) is known to be another plate's. Never one this page follows or followed,
  // nor while a 202 of this page's awaits its following; one GET
  // /api/printer/mine named is another plate's when its slice job is not the plate's; any other is
  // another plate's once GET /api/printer/mine has answered (the opening
  // then followed any print of this page's plate), since it was sent from another tab or browser.
  // Until it has, the status asks it again (`unplaced`, `settle`).
  function elsewhere(delivery) {
    if (typeof delivery !== 'string' || delivery === '' || followedHere.has(delivery) || awaiting) return false;
    if (liveSlices.has(delivery)) return liveSlices.get(delivery) !== doneSlice();
    return opened;
  }

  // ---- what changes around it
  store.subscribe((state, before) => {
    if (before && state.step !== before.step && noteOn !== null) { noteOn = null; tell(); }
    if (before && state.printerStatus !== before.printerStatus) {
      openingLive = false;
      // a 202's print stop is the status's from now on
      if (halt) halt.asked = false;
      const p = printer();
      // unpaired: the last print goes with the pairing
      if (p && p.state === 'no_printer' && latest) { latest = null; noteEnd(); }
      const last = p ? p.last_print : null;
      if (last && last.sender && last.sender.you === true) {
        ended(last.delivery, timeOf(last.ended_at), endingOfLast(last), {
          sentAt: timeOf(last.sent_at), description: typeof last.description === 'string' ? last.description : null, printer: p.id, sender: last.sender,
        });
      }
      // the last ending of the same delivery job gives its honest time: exact, a span or a bound
      const le = lastEndingOf(p);
      if (latest && le && le.from_penguinslicer === true && le.delivery === latest.delivery) {
        const when = whenOf(le, { answeredAt: state.printerStatus.answeredAt ?? clock.now() });
        if (when.kind !== 'unknown') { latest = { ...latest, when }; noteEnd(); }
      }
      // a refused GET /api/printer/mine is asked again while a print of the user's waits to be placed
      if (unplaced()) settle();
      tell();
    }
  });
  slicing.subscribe(() => tell());

  return {
    model() {
      const ending = note();
      const step = store.get().step;
      const live = job && !FINAL.has(job.report.state);
      const on = ending ? printerOf({ id: latest.delivery, printer: latest.printer }) : null;
      return {
        card: shownCard(),
        // the one line for how the user's latest print ended, and all of it: the note on the step
        // the page opened on when the user came back, until the user leaves it
        note: ending ? ending.line : null,
        ended: ending,
        noteShown: Boolean(ending) && step !== 'send' && step === noteOn,
        // on the Send step, the card of how it ended in the note's place, above sending again
        outcome: ending ? endedCard(latest, { name: nameOf(on), offsetMin, plate: doneSlice(), now: clock.now(), printer: on, picture: picture.state }) : null,
        button: live ? buttonLabel(job.report, job.printerAt) : null,
      };
    },
    // cardTells(delivery): whether the card of the user's last print (the model's `outcome`, and the
    // note on another step) tells how the delivery job `delivery` ended; the Send step then leaves
    // the ending's sentence out of its plate-clear line (last-ending.js, sendLead)
    cardTells(delivery) {
      return latest !== null && latest.delivery === delivery && note() !== null;
    },
    follow: followDelivery,
    sent(slice, delivery, to = {}) {
      if (latest) { dismissed.add(latest.delivery); latest = null; noteEnd(); }
      panel.dropNotice(STILL_HERE_NOTICE);
      panel.dropNotice('print-not-followed');
      if (slicing.hold) slicing.hold(slice);
      if (followDelivery(delivery, { slice, ...to })) { awaiting = null; return; }
      // a 202 whose delivery job the page cannot read: the live one of this slice job, if any;
      // until GET /api/printer/mine answers, no print of the user's is said to be another plate's
      awaiting = { slice, ...to };
      settle({ again: true });
    },
    live() {
      return job && !FINAL.has(job.report.state) ? { label: buttonLabel(job.report, job.printerAt), slice: job.slice } : null;
    },
    cancel,
    stopPrint,
    warning,
    picture,
    stopFollowing,
    stopState,
    async sliceAgain() {
      panel.goTo('preview');
      await slicing.sliceAgain();
    },
    find,
    resume,
    start,
    elsewhere,
    forget() { mineAsked = null; },
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
  };
}

// The words of Send while the user's own plate is on its way or printing (decision 37).
function buttonLabel(r, printerAt = null) {
  const kind = kindOf(r, printerAt);
  if (kind === 'sending' || kind === 'starting') return T.MINE_BUTTON.sending;
  if (kind === 'preparing') return T.MINE_BUTTON.preparing;
  if (kind === 'waiting') return T.MINE_BUTTON.waiting;
  return T.MINE_BUTTON.printing;
}
