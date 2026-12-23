// The fake front server's printer requests (contracts/wizard-front-server.md, "The printer, from
// phase 5"), answered from the contract's example files and a small model of the relay, so that
// a test of the page meets the answers the real front server gives. The Python fake
// (tests_browser/fake_front_server.py) answers alike: both read the table of codes in
// printer-codes.json and are checked against the same cases, printer-cases.json.
//
// The model: the printer's status is what the test sets (`setPrinter`), but for a pairing and an
// unpairing, which set it as the real one would; the user's own delivery jobs (`setMine`) are what
// the test sets; each delivery job known to the fake has its latest report (`setDelivery`,
// `feedDelivery`), from which its report, its stream, a cancel and a stop-following are answered
// by the contract's rules; a send is accepted or refused by the printer's status, in the order of
// the contract's table. A test makes any code of the contract's table the answer to the next
// request of a kind (`refuse`), and restarts the front server (`restart`).
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
export const PRINTER_CODES = JSON.parse(readFileSync(join(HERE, 'printer-codes.json'), 'utf8'));

// A printer that cannot be connected to: the contract's examples
// (contracts/wizard-front-server.md, "A printer that cannot be connected to"), and the route of a
// change with its four codes.
export const UNREACHABLE_FIXTURES = join(HERE, '..', '..', '..', 'contracts', 'examples', 'wizard-front');
export const unreachableFixture = (name) => JSON.parse(readFileSync(join(UNREACHABLE_FIXTURES, name), 'utf8'));
export const CONNECTION_CHANGE = '/api/printer/connection-change';
export const CHANGE_CODES = {
  'delivery.printer_unknown': [404, 'printer-connection-change-printer-unknown.json'],
  'delivery.connection_change_unavailable': [409, 'printer-connection-change-unavailable.json'],
  'delivery.access_code_invalid': [422, 'printer-connection-change-access-code-invalid.json'],
  'delivery.address_invalid': [422, 'printer-connection-change-address-invalid.json'],
};

const FINAL = new Set(['done', 'failed', 'cancelled']);
const NOT_STARTED = new Set(['waiting_for_connector', 'waiting_for_printer', 'waiting_for_earlier_print', 'downloading', 'uploading']);
// The print's figures, which a report read from its record after a restart leaves out until the
// connector's next sync (the contract's "What a restart of the front server does").
export const PRINT_FIGURES = ['percent', 'layer', 'total_layers', 'remaining_min', 'expected_s', 'fraction'];
// The printer's word on a print under way, which the relay's report rebuilt from its record after
// a restart carries none of either (delivery/relay, Relay.restore).
export const PRINTER_WORD = ['printer_stage', 'printer_stage_label', 'waiting_for', 'waiting_label', 'at_the_printer',
  'printer_error', 'printer_error_meaning', 'unrecognised'];
// The code the connector of the example files offers (printer-pairing-request.json, read).
export const OFFERED_CODE = 'B6MQDN77';
// A print stop: the id of a watch of a print started at the printer, the states in which a press
// answers the same print stop, who asks (me.json's user) and when the fake's n-th was asked.
const WATCH = /^w[0-9a-f]{16}$/;
const LIVE_STOP = new Set(['asked', 'given', 'sent']);
const ASKER = 'Alex Chen';
export const askedAt = (n) => new Date(Date.UTC(2026, 10, 28, 18, 40, 1 + n)).toISOString().replace('.000Z', 'Z');

// The kind of a printer request, by its method and route, as printer-codes.json names them; null
// for a route that is not a printer request.
export function printerKind(method, route) {
  if (route === '/api/printer') return method === 'GET' ? 'status' : null;
  if (route === '/api/printer/mine') return method === 'GET' ? 'mine' : null;
  if (route === '/api/printer/pairing') return { POST: 'pair', DELETE: 'unpair' }[method] ?? null;
  if (route === '/api/printer/deliveries') return method === 'POST' ? 'send' : null;
  if (route === '/api/printer/print-stop') return method === 'POST' ? 'print_stop' : null;
  if (route === '/api/printer/warning-answer') return method === 'POST' ? 'warning_answer' : null;
  if (route === CONNECTION_CHANGE) return method === 'POST' ? 'connection_change' : null;
  const m = /^\/api\/printer\/deliveries\/[\w-]+(\/events|\/cancel|\/stop-following)?$/.exec(route);
  if (!m) return null;
  if (!m[1]) return method === 'GET' ? 'delivery' : null;
  if (m[1] === '/events') return method === 'GET' ? 'events' : null;
  return method === 'POST' ? { '/cancel': 'cancel', '/stop-following': 'stop_following' }[m[1]] : null;
}

// A pairing code as printer delivery reads it: spaces and hyphens dropped, small letters as
// capitals, O as 0, I and L as 1.
export function readCode(code) {
  return code.replace(/[\s-]/g, '').toUpperCase().replace(/O/g, '0').replace(/[IL]/g, '1');
}

// The refusal of `code` to a request of `kind`: [status, body, headers]. The example file the
// contract gives for that code and kind, else an error report with the fake's own sentences.
export function printerRefusal(kind, code, { retryAfter, example, errorReport }) {
  const known = PRINTER_CODES.codes[code];
  if (!known) throw new Error(`${code} is not a code of the printer requests`);
  const entry = PRINTER_CODES.examples.find((e) => e.code === code && e.kinds.includes(kind));
  let body = entry ? example(`wizard-front/${entry.file}`)
    : errorReport(code, { retryable: known.retryable, ...(known.action ? { action: known.action } : {}) });
  const wait = retryAfter ?? entry?.retry_after ?? (code === 'delivery.rate_limited' ? 30 : undefined);
  // the sentence names the wait the header gives, as the relay writes it
  if (code === 'delivery.rate_limited') body = { ...body, remedy: waitSentence(wait) };
  return [known.status, body, wait === undefined ? {} : { 'Retry-After': String(wait) }];
}

// The remedy of a `delivery.rate_limited` with `Retry-After: wait` (the contract's "Limits":
// the wait in seconds up to 30, a minute from 31 to 60).
export function waitSentence(wait) {
  if (wait <= 30) return `Wait ${wait} ${wait === 1 ? 'second' : 'seconds'}, then try again.`;
  return 'Wait a minute, then try again.';
}

// The relay's model behind the fake's printer requests.
export class FakePrinter {
  constructor({ example, errorReport }) {
    this.example = example;
    this.errorReport = errorReport;
    this.printer = example('wizard-front/printer-no-printer.json');   // the body GET /api/printer answers
    this.mine = example('wizard-front/printer-mine-nothing.json');
    this.deliveries = new Map();          // id: {report, slice, sentAt}
    this.refusals = [];                   // [{kind, code, retryAfter}], each met once
    this.offered = new Set([OFFERED_CODE]);
    this.pairedCode = null;
    this.accepted = 0;
    this.changes = [];                    // the bodies of POST /api/printer/connection-change
    this.changeRefusals = [];             // codes of the four refusals, each met once
    this.changeCount = 0;
  }

  refusal(kind, code, retryAfter) {
    return printerRefusal(kind, code, { retryAfter, example: this.example, errorReport: this.errorReport });
  }

  live() {
    return [...this.deliveries.entries()].find(([, d]) => !FINAL.has(d.report.state)) ?? null;
  }

  // The answer to a printer request: ['answer', status, body, headers], or ['stream', id] for a
  // delivery job's stream to open, or null for a route that is not a printer request.
  answer(method, path, headers, body) {
    const [route, query = ''] = path.split('?');
    if (method === 'POST' && route === CONNECTION_CHANGE) {
      if (!headers['x-penguinslicer-group']) return ['answer', ...this.refusal('status', 'front.group_not_allowed')];
      // a code of the table asked for this kind (`refuse`), as for every printer request
      const at = this.refusals.findIndex((r) => r.kind === 'connection_change');
      if (at >= 0) {
        const [r] = this.refusals.splice(at, 1);
        return ['answer', ...this.refusal('connection_change', r.code, r.retryAfter)];
      }
      return this.connectionChange(parse(body));
    }
    const kind = printerKind(method, route);
    if (!kind) return null;
    const ok = (status, content) => ['answer', status, content, {}];
    const refuse = (code, retryAfter) => ['answer', ...this.refusal(kind, code, retryAfter)];
    if (!headers['x-penguinslicer-group'] && !(method === 'GET' && new URLSearchParams(query).get('group'))) {
      return refuse('front.group_not_allowed');
    }
    const at = this.refusals.findIndex((r) => r.kind === kind);
    if (at >= 0) {
      const [r] = this.refusals.splice(at, 1);
      return refuse(r.code, r.retryAfter);
    }
    const id = /^\/api\/printer\/deliveries\/([\w-]+)/.exec(route)?.[1];
    const delivery = id ? this.deliveries.get(id) : null;
    if (id && !delivery) return refuse('front.delivery_unknown');
    switch (kind) {
      case 'status': return ok(200, this.status(query));
      case 'mine': return ok(200, this.mine);
      case 'pair': return this.pair(parse(body), ok, refuse);
      case 'unpair':
        if (this.live()) return refuse('delivery.unpair_while_printing');
        this.printer = this.example('wizard-front/printer-no-printer.json');
        this.pairedCode = null;
        return ok(200, this.example('wizard-front/printer-unpaired.json'));
      case 'send': return this.send(parse(body), ok, refuse);
      case 'delivery': return ok(200, { progress: delivery.report });
      case 'events': return ['stream', id];
      case 'cancel': return this.cancel(id, delivery, ok, refuse);
      case 'stop_following': return this.stopFollowing(id, delivery, ok, refuse);
      case 'print_stop': return this.printStop(parse(body), ok, refuse);
      case 'warning_answer': return this.warningAnswer(parse(body), ok, refuse);
      default: return null;
    }
  }

  pair(body, ok, refuse) {
    if (!isObject(body) || typeof body.code !== 'string') return refuse('front.bad_request');
    const code = readCode(body.code);
    if (code === this.pairedCode && this.printer.printer.pairing === 'awaiting_connector') return ok(201, this.printer);
    if (!this.offered.has(code)) return refuse('delivery.pairing_code_unknown');
    if (this.printer.printer.state !== 'no_printer') return refuse('delivery.already_paired');
    this.offered.delete(code);
    this.pairedCode = code;
    this.printer = this.example('wizard-front/printer-paired.json');
    return ok(201, this.printer);
  }

  // GET /api/printer, with or without `slice` (PR-13): a printer object the test set with a
  // `for_plate` carries it only when asked with a slice, else null; one set without it is answered
  // as set.
  status(query) {
    const p = this.printer.printer;
    if (!('for_plate' in p)) return this.printer;
    const slice = new URLSearchParams(query).get('slice');
    return { printer: { ...p, for_plate: slice ? p.for_plate : null } };
  }

  // The four refusals after the present ones (PR-13, PR-14), in the contract's order: the nozzle
  // (the relay's refusal the test set in `for_plate`, the same report), then the source `print_from`
  // names: not listed, empty, not choosable. Null when the send passes them.
  plateRefusal(body, refuse) {
    const p = this.printer.printer;
    if (isObject(p.for_plate) && isObject(p.for_plate.refusal)) return ['answer', 409, p.for_plate.refusal, {}];
    const from = body.print_from;
    if (from === undefined || !Array.isArray(p.filament_sources)) return null;
    const same = (a, b) => a.kind === b.kind && a.unit === b.unit && a.slot === b.slot;
    const source = p.filament_sources.find((s) => same(s.place, from));
    if (!source) return refuse('delivery.filament_source_gone');
    if (source.empty) return refuse('delivery.filament_source_empty');
    if (!source.choosable) return refuse('delivery.filament_source_unnamable');
    return null;
  }

  send(body, ok, refuse) {
    if (!isObject(body) || typeof body.slice !== 'string') return refuse('front.bad_request');
    if ('print_from' in body && !isPlace(body.print_from)) return refuse('front.bad_request');
    const live = this.live();
    if (live && live[1].slice === body.slice) return ok(202, { delivery: this.object(live[0], live[1]) });
    const { state, pairing, connector } = this.printer.printer;
    // The first refusal of the send's table that the state shows. not_heard_from: never reported
    // when nothing has been heard from the connector since the pairing or the front server's start
    // (`connector` null), else the printer's status not yet known. sending and starting: a delivery
    // job of the group in flight while the printer is not (yet) printing. printing: busy once the
    // printer's own report shows the print, as the relay reads it (the contract's paragraph after
    // the send's order); a delivery job of the group whose stage turned printing on the connector's
    // word, before its next sync brings the printer's report (every figure of the print still
    // null), is still in flight.
    const { current } = this.printer.printer;
    const reportShowsNoPrint = current && current.from_penguinslicer
      && ['percent', 'layer', 'total_layers', 'remaining_min'].every((f) => current[f] === null || current[f] === undefined);
    const byState = {
      no_printer: 'delivery.not_paired',
      not_heard_from: pairing === 'awaiting_connector' || connector === null ? 'delivery.connector_never_reported' : 'delivery.no_printer_status',
      offline: 'delivery.connector_silent',
      unreachable: 'delivery.printer_unreachable',
      not_understood: 'delivery.printer_state_unrecognised',
      sending: 'delivery.job_in_flight',
      starting: 'delivery.job_in_flight',
      preparing: 'delivery.printer_busy',
      heating: 'delivery.printer_busy',
      printing: reportShowsNoPrint ? 'delivery.job_in_flight' : 'delivery.printer_busy',
      waiting_for_person: 'delivery.printer_paused',
    };
    if (byState[state]) return refuse(byState[state]);
    if (live) return refuse('delivery.job_in_flight');
    const plate = this.plateRefusal(body, refuse);
    if (plate) return plate;
    const accepted = this.example('wizard-front/printer-send-accepted.json');
    this.accepted += 1;
    const id = this.accepted === 1 && !this.deliveries.has(accepted.delivery.id) ? accepted.delivery.id
      : `j${(0x10000000 + this.accepted).toString(16).slice(-8)}`;
    const report = { ...accepted.delivery.progress, job: id };
    this.deliveries.set(id, { report, slice: body.slice, sentAt: accepted.delivery.sent_at });
    return ok(202, { delivery: this.object(id, this.deliveries.get(id)) });
  }

  // The delivery job object of a known delivery job.
  object(id, d) {
    return { id, slice: d.slice, sent_at: d.sentAt, ended_at: FINAL.has(d.report.state) ? d.endedAt ?? d.sentAt : null, progress: d.report };
  }

  cancel(id, delivery, ok, refuse) {
    const { report } = delivery;
    if (report.state === 'cancelled') return ok(200, { progress: report });
    if (FINAL.has(report.state)) return refuse('delivery.already_finished');
    if (report.state === 'queued') {
      const final = {
        job: id, state: 'cancelled', stage: report.stage, stage_label: report.stage_label, elapsed_s: report.elapsed_s,
        sequence: report.sequence + 1, file: report.file, printer_fault: null, sliced_file_kept: keptOf(delivery),
      };
      this.feed(id, final);
      return ok(200, { progress: final });
    }
    if (NOT_STARTED.has(report.stage)) {
      if (!report.cancel_requested) this.feed(id, { ...report, cancel_requested: true, sequence: report.sequence + 1 });
      return ok(202, { progress: delivery.report });
    }
    return refuse('delivery.cancel_too_late');
  }

  stopFollowing(id, delivery, ok, refuse) {
    const { report } = delivery;
    if (report.state === 'failed' && report.error && report.error.code === 'delivery.outcome_unknown') return ok(200, { progress: report });
    if (FINAL.has(report.state)) return refuse('delivery.already_finished');
    if (report.state === 'queued' || NOT_STARTED.has(report.stage)) return refuse('delivery.not_started');
    if (!report.stale) return refuse(report.stage === 'printing' || report.stage === 'waiting_for_person' ? 'delivery.still_reporting' : 'delivery.start_not_shown_yet');
    const outcome = this.example('wizard-front/printer-stop-following.json').progress.error;
    const { stale, stale_age_s: age, cancel_requested: c, fraction, expected_s: e, ...rest } = report;
    // Every final report carries `printer_fault` (null: the printer's word stopped before any).
    const final = { ...rest, state: 'failed', sequence: report.sequence + 1, printer_fault: rest.printer_fault ?? null, error: outcome, sliced_file_kept: keptOf(delivery) };
    this.feed(id, final);
    return ok(200, { progress: final });
  }

  // POST /api/printer/print-stop (the contract's "Stopping a print"): its answers in the
  // contract's order, after the 400. A print stop accepted is the printer's `current.print_stop`, asked by the example files'
  // user, and the progress report of the delivery job it names carries it; a press while one is
  // asked, given or sent answers that one. The test moves it on with `setPrinter`.
  printStop(body, ok, refuse) {
    if (!isObject(body) || typeof body.print !== 'string') return refuse('front.bad_request');
    const id = body.print;
    const delivery = this.deliveries.get(id);
    if (!WATCH.test(id) && !delivery) return refuse('front.delivery_unknown');
    if (delivery && FINAL.has(delivery.report.state)) return refuse('delivery.already_finished');
    const p = this.printer.printer;
    const current = p.current;
    if (!current || (!delivery && current.print !== id)) return refuse('delivery.nothing_printing');
    if (delivery && (delivery.report.state === 'queued' || NOT_STARTED.has(delivery.report.stage))) return refuse('delivery.not_started');
    if (current.print !== id) return refuse('delivery.nothing_printing');
    if (current.stop_offered !== true) return refuse('delivery.print_stop_unavailable');
    if (current.print_stop && LIVE_STOP.has(current.print_stop.state)) return ok(202, this.printer);
    this.printStops = (this.printStops ?? 0) + 1;
    const printStop = { state: 'asked', by: { name: ASKER, you: true }, asked_at: askedAt(this.printStops), error: null };
    this.printer = { printer: { ...p, current: { ...current, print_stop: printStop } } };
    if (delivery) this.feed(id, { ...delivery.report, print_stop: printStop, sequence: delivery.report.sequence + 1 });
    return ok(202, this.printer);
  }

  // POST /api/printer/warning-answer (the contract's "Answering a warning"): the first answer to
  // the pause going on is kept and answered to every later press. A picture named is taken as one of
  // this pause (which it is, is the relay's to say); a test refuses one with `refuse`, and
  // moves the answer on with `setPrinter`.
  warningAnswer(body, ok, refuse) {
    if (!isObject(body) || typeof body.print !== 'string' || typeof body.warning !== 'string'
      || !['try_again', 'ignore'].includes(body.answer)) return refuse('front.bad_request');
    const p = this.printer.printer;
    const w = p.current && p.current.print === body.print ? p.current.pause_warning : null;
    if (!w || w.id !== body.warning) return refuse('delivery.warning_gone');
    if (w.answer && w.answer.state !== 'lapsed') return ok(202, this.printer);
    if (!w.answers.includes(body.answer)) return refuse('delivery.warning_gone');
    if (w.set === 'bed' && !(typeof body.picture === 'string' && body.bed_checked === true)) return refuse('delivery.warning_needs_picture');
    const answer = { state: 'asked', answer: body.answer, by: { name: ASKER, you: true }, asked_at: '2026-11-28T18:04:12Z', error: null };
    this.printer = { printer: { ...p, current: { ...p.current, pause_warning: { ...w, answers: [], answer } } } };
    return ok(202, this.printer);
  }

  // POST /api/printer/connection-change (contracts/wizard-front-server.md, "A printer that cannot
  // be connected to"), as the relay's call answers it, in its order: a body of another
  // shape is 400 front.bad_request; a test's `refuseChange(code)` answers the next with that code's
  // example; a printer that is not the status's `id` is delivery.printer_unknown; a value that
  // cannot be an access code or an IP address is its 422. Otherwise the change is held, as the
  // relay holds it: a new one replaces any earlier one; one sent again with its `id` is held when
  // the fake holds it or none, and changes nothing when the fake holds another. The 202's printer
  // is the status's, with the change held. Never a value in an answer: the fake keeps only the
  // names of the values (its `changes`, which a test reads, hold the bodies it was sent).
  connectionChange(body) {
    this.changes.push(body);
    const ok = (status, content) => ['answer', status, content, {}];
    const report = (status, name) => ['answer', status, unreachableFixture(name), {}];
    const keys = ['access_code', 'address'];
    const values = isObject(body) ? body.values : null;
    const shape = isObject(body) && typeof body.printer === 'string' && isObject(values)
      && Object.keys(values).length > 0 && Object.keys(values).every((k) => keys.includes(k) && typeof values[k] === 'string' && values[k].length <= 256)
      && (body.id === undefined || (/^c[0-9a-f]{16}$/.test(body.id) && Number.isInteger(body.entered_age_s) && body.entered_age_s >= 0 && body.entered_age_s <= 600));
    if (!shape) return ['answer', 400, this.errorReport('front.bad_request', { retryable: false }), {}];
    if (this.changeRefusals.length) {
      const code = this.changeRefusals.shift();
      return report(CHANGE_CODES[code][0], CHANGE_CODES[code][1]);
    }
    const p = this.printer.printer;
    if (!p || p.state === 'no_printer' || p.id !== body.printer) return report(404, 'printer-connection-change-printer-unknown.json');
    if ('access_code' in values && !/^[!-~]{4,32}$/.test(values.access_code)) return report(422, 'printer-connection-change-access-code-invalid.json');
    if ('address' in values && !/^[A-Za-z0-9.:-]{1,253}$/.test(values.address)) return report(422, 'printer-connection-change-address-invalid.json');
    const held = p.connection_change;
    if (body.id !== undefined && held && held.id !== body.id) return ok(202, this.printer);
    this.changeCount += 1;
    const id = body.id ?? `c${(0x4e1a9b07d2f3c681n + BigInt(this.changeCount)).toString(16).padStart(16, '0').slice(-16)}`;
    const askedAt = new Date(Date.UTC(2026, 11, 6, 22, 30, 11) - (body.entered_age_s ?? 0) * 1000).toISOString().replace('.000Z', 'Z');
    const change = {
      id, state: 'sending', results: Object.fromEntries(Object.keys(values).map((k) => [k, null])),
      by: { name: ASKER, you: true }, asked_at: askedAt, other_serial_end: null,
    };
    this.printer = { printer: { ...p, connection_change: change } };
    return ok(202, this.printer);
  }

  // A delivery job's new latest report, told to `onReport` (the fake's open streams).
  feed(id, report) {
    const d = this.deliveries.get(id);
    d.report = report;
    if (this.onReport) this.onReport(id, report);
  }

  // A restart of the front server: each delivery job's report is read from its record, its
  // sequence the record's (lower than one a page may have seen), its print's figures left out.
  // A print under way comes back as the real relay rebuilds it from its record: `printing`, with
  // none of the printer's word (no printer_stage, no waiting) until the connector's next sync.
  restart(sequence) {
    for (const d of this.deliveries.values()) {
      const report = { ...d.report, sequence };
      for (const field of PRINT_FIGURES) delete report[field];
      if (!FINAL.has(report.state) && (report.stage === 'printing' || report.stage === 'waiting_for_person')) {
        for (const field of PRINTER_WORD) delete report[field];
        report.stage = 'printing';
        report.stage_label = 'Printing';
      }
      d.report = report;
    }
  }
}

function keptOf(delivery) {
  if (delivery.kept) return delivery.kept;
  return delivery.slice ? { slice: delivery.slice, expires_at: '2026-11-28T22:00:00Z', expires_in_s: 7200 } : null;
}

function isObject(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

// A place as the front server takes it in a send (the contract's "The send names its filament
// source"): exactly {"kind": "external"}, or exactly kind "ams" with whole numbers `unit` and `slot`.
function isPlace(p) {
  if (!isObject(p)) return false;
  if (p.kind === 'external') return Object.keys(p).length === 1;
  return p.kind === 'ams' && Number.isInteger(p.unit) && Number.isInteger(p.slot) && Object.keys(p).length === 3;
}

function parse(body) {
  if (body === undefined || body === null) return null;
  try {
    return JSON.parse(typeof body === 'string' ? body : new TextDecoder().decode(body));
  } catch {
    return null;
  }
}
