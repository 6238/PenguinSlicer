// A printer and its print as a tool gives them, worked out by the page's own modules (src/printer-model.js,
// src/last-ending.js, src/geometry/placement.js). Shared by engine/tools/printers.js and printing.js,
// so that see_printers and see_print never say two things of one print.
//
//   printerFacts(call, printer, {catalogPrinters, answeredAt})
//                          everything see_printers gives of a printer but its filaments
//   placeFacts(row)        what of a printer type's plate can be used, in mm
//   sourceFacts(source)    a filament source: `source` is its key, "ams.0.1" or "external"
//   printIdOf(printer)     the id of what the printer prints now, or null: the delivery job's, or
//                          printer.<printer>.<current.print> for a print PenguinSlicer did not send
//   heardAt(printer, answeredAt)
//                          when the printer itself was last heard from, in milliseconds, or null
//   caseLines(call, printer, answeredAt)
//                          why a printer cannot be reached and the wizard's steps, as `lines`
//   tellPersonLines(printer)
//                          what Claude is to tell the person while the printer waits for one, as `lines`
//   endingFacts(call, printer), endingLines(call, printer, answeredAt)
//                          how its last print ended
import { catalogPrinter } from '../src/configuration.js';
import { bounds } from '../src/geometry/outline.js';
import { plateOf } from '../src/geometry/placement.js';
import { endingSentence, faultLine, hintLine, lastEndingOf, whenOf } from '../src/last-ending.js';
import { caseView } from '../src/outage-model.js';
import { filamentSourcesOf, stateIcon, stateOf } from '../src/printer-model.js';
import { sourceWords } from '../src/send-lines.js';
import { TELL_PERSON_PAUSE, TELL_PERSON_WARNING } from '../src/sentences/print-tool-sentences.js';
import { isoOf, orNull, typeAndNozzleOf } from './profile-facts.js';

const isNumber = (v) => typeof v === 'number' && Number.isFinite(v);
const numberOrNull = (v) => (isNumber(v) ? v : null);
const NOT_CONNECTED = new Set(['offline', 'unreachable', 'not_heard_from']);

export function heardAt(printer, answeredAt) {
  const { current } = printer;
  if (current && current.stale && isNumber(current.stale_age_s)) return answeredAt - current.stale_age_s * 1000;
  if (isNumber(printer.silent_for_s)) return answeredAt - printer.silent_for_s * 1000;
  const lost = Date.parse(printer.outage?.lost_at ?? '');
  if (Number.isFinite(lost)) return lost;
  return NOT_CONNECTED.has(printer.state) ? null : answeredAt;
}

export function printIdOf(printer) {
  const { current } = printer;
  if (!current) return null;
  return current.delivery ?? (current.print ? `printer.${printer.id}.${current.print}` : null);
}

// The printer type's plate less the margin, by the placement check's own function. A part as large as
// `printable_mm` passes that check; with a kept-clear corner, one as large as an entry of
// `printable_beside_mm` passes it beside the corner.
export function placeFacts(row) {
  const area = row.printable_area;
  const [x0, y0, x1, y1] = bounds(area);
  const plate = plateOf({ min: [x0, y0], max: [x1, y1], height: row.printable_height, keep_clear: row.keep_clear }, false);
  const m = plate.margin;
  const size = (a, b) => ({ x: b[0] - a[0], y: b[1] - a[1] });
  const inside = { min: [x0 + m, y0 + m], max: [x1 - m, y1 - m] };
  const facts = {
    printable_mm: { ...size(inside.min, inside.max), z: plate.height }, area_mm: { min: plate.min, max: plate.max }, margin_mm: m, keep_clear_mm: null,
  };
  if (!plate.keep_clear) return facts;
  const [cx0, cy0, cx1, cy1] = bounds(plate.keep_clear);
  const clear = { min: [Math.max(x0, cx0 - m), Math.max(y0, cy0 - m)], max: [Math.min(x1, cx1 + m), Math.min(y1, cy1 + m)] };
  const whole = size(inside.min, inside.max);
  // the strip in front of or behind the corner, and the one to its left or right
  const deep = Math.max(inside.max[1] - clear.max[1], clear.min[1] - inside.min[1]);
  const wide = Math.max(inside.max[0] - clear.max[0], clear.min[0] - inside.min[0]);
  return { ...facts, keep_clear_mm: clear, printable_beside_mm: [{ x: whole.x, y: deep }, { x: wide, y: whole.y }] };
}

export function sourceFacts(s) {
  return {
    source: s.key.replaceAll(':', '.'), words: sourceWords(s).where, material: s.material, colour: s.colour, name: s.name, profile: s.profile,
    from_spool: s.identified, loaded: s.loaded, can_choose: s.choosable, ...(s.choosable || !s.reason ? {} : { why_not: s.reason }),
  };
}

const faultWords = (fault) => ({ printer_words: faultLine(fault), code: fault?.code ?? null });

export function endingFacts(call, printer) {
  const e = lastEndingOf(printer);
  if (!e) return null;
  return {
    print: e.delivery ?? null, how: e.ended, at: isoOf(Date.parse(e.ended_at ?? ''), call.offsetAt(Date.parse(e.ended_at ?? '') || call.now)),
    by: e.stopped_by?.name ?? null, via: e.stopped_by?.via ?? null, last_layer: e.layer ?? null, ...faultWords(e.printer_fault),
  };
}

const note = (text) => ({ kind: 'note', text });
const problem = (text) => ({ kind: 'problem', text });

export function endingLines(call, printer, answeredAt) {
  const e = lastEndingOf(printer);
  if (!e) return [];
  const said = endingSentence(e, whenOf(e, { answeredAt }), { now: call.now, offsetMin: call.offsetMin, plate: true });
  if (!said) return [];
  const fault = e.ended === 'failed' ? [faultLine(e.printer_fault), hintLine(e.printer_fault)].filter(Boolean) : [];
  return [{ kind: e.ended === 'failed' ? 'problem' : 'note', text: said }, ...fault.map(problem)];
}

export function caseLines(call, printer, answeredAt) {
  const view = caseView(printer, { now: call.now, answeredAt, offsetMin: call.offsetMin });
  return view ? [view.first && problem(view.first), ...view.steps.map((s) => note(s.text))].filter(Boolean) : [];
}

// What Claude is to tell the person while a printer waits for one, or nothing.
export const tellPersonLines = (printer) => (!printer.current || stateOf(printer) !== 'waiting_for_person' ? []
  : [problem(printer.current.pause_warning ? TELL_PERSON_WARNING : TELL_PERSON_PAUSE)]);

const currentFacts = (printer) => {
  const c = printer.current;
  return c ? {
    print: printIdOf(printer), what: c.description ?? null, sent_by: c.sender?.name ?? null, yours: c.sender?.you === true, via: c.sender?.via ?? null,
    layer: numberOrNull(c.layer), total_layers: numberOrNull(c.total_layers), percent: numberOrNull(c.percent), remaining_min: numberOrNull(c.remaining_min),
  } : null;
};

export function printerFacts(call, printer, { table, answeredAt }) {
  const { nozzle, type } = typeAndNozzleOf(printer, table.catalog.printers);
  const row = type ? catalogPrinter(table, type.printer, type.nozzle_flow) : null;
  const nozzleFacts = (n) => ({ diameter_mm: n.diameter_mm, flow: n.flow ?? null });
  const heard = heardAt(printer, answeredAt);
  return {
    id: printer.id, name: printer.name, configuration: printer.configuration, model: printer.model ?? null,
    ...(row ? placeFacts(row) : { printable_mm: null, area_mm: null, margin_mm: null, keep_clear_mm: null }),
    worked_out_for: nozzle ? nozzleFacts(nozzle) : null,
    state: stateOf(printer), state_words: stateIcon(printer, { now: call.now, answeredAt, offsetMin: call.offsetMin }).text,
    heard_at: heard === null ? null : isoOf(heard, call.offsetAt(heard)),
    nozzle_fitted: printer.nozzle ? { ...nozzleFacts(printer.nozzle), material: null } : null,
    nozzles: (printer.nozzles ?? []).map(nozzleFacts),
    filament_sources: filamentSourcesOf(printer)?.map((s) => ({ ...sourceFacts(s), remaining_percent: null })) ?? null,
    build_plates: row?.build_plates ?? [], build_plate_fitted: null,
    max_temp_c: { nozzle: null, bed: null, chamber: null }, enclosed: null, surface_error_mm: null, min_sliding_gap_mm: null,
    current: currentFacts(printer), last_ending: endingFacts(call, printer), camera: Boolean(printer.camera),
    printer_warnings: (printer.printer_warnings ?? []).map(({ code, message, remedy }) => ({ code, message, remedy })),
  };
}

// ---- the parts of an output's schema that several tools share
const NOT_KNOWN = 'null means not known to PenguinSlicer.';
const text = { type: 'string' };
const unknown = (type) => orNull(type, NOT_KNOWN);
const size = (names) => Object.fromEntries(names.map((n) => [n, { type: 'number' }]));
const corner = { type: 'array', items: { type: 'number' } };
const box = { type: ['object', 'null'], properties: { min: corner, max: corner } };
const nozzle = { diameter_mm: { type: 'number' }, flow: orNull('string') };

export const SOURCE_PROPERTIES = {
  source: { type: 'string', description: 'The key that start_print takes.' }, words: text, material: unknown('string'), colour: unknown('string'), name: orNull('string'),
  profile: orNull('string'), from_spool: { type: 'boolean', description: 'Whether the printer read this from the tag of the spool.' },
  loaded: { type: 'boolean' }, can_choose: { type: 'boolean' }, why_not: text,
};
export const ENDING_PROPERTIES = {
  how: { type: 'string', enum: ['done', 'failed', 'stopped', 'cancelled', 'stopped_following', 'given_up'] }, at: orNull('string'),
  by: orNull('string', 'Who stopped it, when it was stopped from PenguinSlicer.'), via: orNull('string'), last_layer: orNull('integer'),
  printer_words: orNull('string'), code: orNull('string'),
};
export const PRINTER_PROPERTIES = {
  id: text, name: text, configuration: text, model: orNull('string'),
  printable_mm: { type: ['object', 'null'], properties: size(['x', 'y', 'z']), description: 'The largest part that fits, its width, depth and height. Design to this, not to the build plate.' },
  area_mm: box, margin_mm: orNull('number'),
  keep_clear_mm: { ...box, description: 'The corner of the build plate no part may reach into, the margin counted. null when there is none.' },
  printable_beside_mm: { type: 'array', items: { type: 'object', properties: size(['x', 'y']) }, description: 'The two largest plans that miss keep_clear_mm.' },
  worked_out_for: { type: ['object', 'null'], properties: nozzle, description: 'The nozzle that the sizes and the profiles are worked out for.' },
  state: text, state_words: text, heard_at: orNull('string', 'What the printer reports is as of this time.'),
  nozzle_fitted: { type: ['object', 'null'], properties: { ...nozzle, material: unknown('string') } },
  nozzles: { type: 'array', items: { type: 'object', properties: nozzle } },
  filament_sources: { type: ['array', 'null'], items: { type: 'object', properties: { ...SOURCE_PROPERTIES, remaining_percent: unknown('number') } } },
  build_plates: { type: 'array', items: text }, build_plate_fitted: unknown('string'),
  max_temp_c: { type: 'object', properties: { nozzle: unknown('number'), bed: unknown('number'), chamber: unknown('number') } },
  enclosed: unknown('boolean'), surface_error_mm: unknown('number'), min_sliding_gap_mm: unknown('number'),
  current: {
    type: ['object', 'null'],
    properties: {
      print: orNull('string'), what: orNull('string'), sent_by: orNull('string'), yours: { type: 'boolean' }, via: orNull('string'),
      layer: orNull('integer'), total_layers: orNull('integer'), percent: orNull('number'), remaining_min: orNull('number'),
    },
  },
  last_ending: { type: ['object', 'null'], properties: { print: orNull('string'), ...ENDING_PROPERTIES } },
  camera: { type: 'boolean' },
  printer_warnings: { type: 'array', items: { type: 'object', properties: { code: text, message: text, remedy: text } } },
};
