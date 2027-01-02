// The slice tools of the plate engine: a plate sliced as the page's Preview step slices it, by the
// page's own slicing.js, and its slice looked at. A slice is waited for by the front server
// (`wait`, contracts/plate-engine.md), never here.
import { SLICED_FILE_KEEP_S } from '../../src/page-constants.js';
import { NOT_SLICED_AT_ALL, PLATE_TOTALS, SLICED_AGAIN_LOST, SLICE_IS_OLD, notHeld } from '../../src/sentences/plate-tool-sentences.js';
import { EXPIRED_TODO, EXPIRED_WHAT } from '../../src/slicing-sentences.js';
import { failureButtons, isDetails } from '../../src/slicing.js';
import { fixOf } from '../fixes.js';
import { inputOf, isoOf, orNull, outputOf, refuse } from '../profile-facts.js';
import { PLATE } from './plate.js';
import { heldBy, lineOf, sliceOf, withinSize } from './plate-view.js';

const UNKNOWN = 'front.slice_unknown';
const WAITED_FOR = new Set(['queued', 'running']);
const pathOf = (id, more = '') => `/api/slices/${encodeURIComponent(id)}${more}`;
const messageOf = (w) => (typeof w === 'string' ? w : w.message);

const plateOf = ({ wizard }) => wizard.storage.plate().plate_id;
// A failure's first button of the page, for Claude.
function fixOfFailure(call, report) {
  const [button] = failureButtons(report);
  return button ? fixOf(button.id, { plate: plateOf(call) }) : null;
}

// ---- a plate that cannot be sliced as it is
async function refuseHeld(call) {
  const held = await heldBy(call);
  if (!held) return;
  const at = { plate: plateOf(call), numbers: call.wizard.numbers };
  if (held.step === 'layout') {
    const model = call.wizard.layout.model();
    const problem = model.problems[0] ?? model.notes.find((n) => n.kind !== 'info');
    if (problem) refuse(notHeld(problem.what, problem.todo), { fix: lineOf({ ...problem, actions: problem.action ? [problem.action] : problem.actions }, at).fix });
  }
  refuse(notHeld(held.text), held.step === 'settings' ? { fix: fixOf('settings', at) } : {});
}

// Submits the plate as it stands, as Slice again does; refused with the page's own failure. With a
// `submissionId` it is the submission of before once more, which a slice service that knows it answers
// with its slice.
async function submit(call, submissionId) {
  const { slicing } = call.wizard;
  await refuseHeld(call);
  await slicing.sliceAgain({ submissionId });
  const { kind, report } = slicing.model();
  if (kind === 'busy') refuse(report, { fix: fixOf('again', { plate: plateOf(call) }) });
  if (kind === 'failed') refuse(report, { fix: fixOfFailure(call, report) });
  return sliceOf(call);
}

// ---- what a slice is, for Claude
async function detailsOf({ wizard: { api } }, { id, progress }) {
  if (isDetails(progress.sliced_file)) return progress.sliced_file;
  const answer = await api.get(pathOf(id, '/summary'));
  if (!answer.ok) refuse(answer.report);
  return answer.body.sliced_file;
}

async function answerOf(call, slice, { wait = false, layer, lines = [] } = {}) {
  const { api } = call.wizard;
  const plate = plateOf(call);
  const again = fixOf('again', { plate });
  if (!slice) return { structured: { plate, slice: null, state: 'not_sliced', current: false, lines: [...lines, { kind: 'note', text: NOT_SLICED_AT_ALL, fix: again }] } };
  const { id, current, state, progress, report } = slice;
  if (state === null) refuse(report);
  const out = { plate, slice: id, state, current };
  const said = [...lines];
  if (!current) said.push({ kind: 'caution', text: SLICE_IS_OLD, fix: again });
  if (state === 'expired' || state === 'lost') {
    const why = state === 'expired' ? `${report.message} ${report.remedy}` : `${EXPIRED_WHAT} ${EXPIRED_TODO}`;
    return { structured: { ...out, state: 'expired', lines: [...said, { kind: 'caution', text: why, fix: again }] } };
  }
  if (WAITED_FOR.has(state)) {
    return {
      structured: { ...out, ahead: progress.ahead ?? null, stage_label: progress.stage_label ?? null, percent: Number.isFinite(progress.fraction) ? Math.floor(progress.fraction * 100) : null, elapsed_s: Math.round(progress.elapsed_s), lines: said },
      ...(wait ? { wait: { for: 'slice', id, seen: state } } : {}),
    };
  }
  if (state === 'failed') {
    const fix = fixOfFailure(call, report);
    return { structured: { ...out, failure: { code: report.code, message: report.message, remedy: report.remedy, ...(fix ? { fix } : {}) }, lines: said } };
  }
  const { summary, expires_at: until } = await detailsOf(call, slice);
  const ends = typeof until === 'string' ? Date.parse(until) : NaN;
  const structured = {
    ...out, time_min: Math.ceil(summary.print_time_s / 60), grams: summary.filament_g, metres: summary.filament_m, layers: summary.layer_count,
    warnings: [...(summary.warnings ?? []), ...(summary.part_warnings ?? [])].map(messageOf), good_until: Number.isFinite(ends) ? isoOf(ends, call.offsetAt(ends)) : null,
    lines: [...said, { kind: 'note', text: PLATE_TOTALS }],
  };
  if (layer === undefined) return { structured };
  const file = await api.get(pathOf(id, '/file'), { expect: 'bytes' });
  if (!file.ok) refuse(file.report);
  return { structured, pictures: [await call.pictures.layer({ slicedFile: file.body, layer: layer === 'first' ? 1 : layer, share: 1 })] };
}
const sized = (answer) => ({ ...answer, structured: withinSize(answer.structured) });

// ---- the tools' work
async function slicePlate(call) {
  await call.wizard.settled();
  let slice = await sliceOf(call);
  const stands = slice?.current && (WAITED_FOR.has(slice.state) || slice.state === 'done' || slice.state === null
    || (slice.state === 'failed' && !failureButtons(slice.report).some((b) => b.id === 'again')));
  if (!stands) slice = await submit(call);
  return sized(await answerOf(call, slice, { wait: true }));
}

// A slice that the slice service no longer knows, less than two hours after it was submitted, was lost
// in a restart: the plate is submitted again, as the page does when it is opened again, and under the
// same id, so that two calls at once make one slice. (One the service cancelled as it stopped it may
// still know under that id, as cancelled: it gets a new one, as on the page.)
async function seeSlice(call) {
  const { input: { wait, layer }, wizard, now } = call;
  await wizard.settled();
  const slice = await sliceOf(call);
  if (slice?.state === 'lost' && slice.current && now - slice.submittedMs < SLICED_FILE_KEEP_S * 1000) {
    const same = slice.report?.code === UNKNOWN ? slice.submissionId : undefined;
    return sized(await answerOf(call, await submit(call, same), { wait, lines: [{ kind: 'note', text: SLICED_AGAIN_LOST }] }));
  }
  return sized(await answerOf(call, slice, { wait, layer }));
}

// ---- the tools
const text = (description) => ({ type: 'string', ...(description ? { description } : {}) });
const SLICE = outputOf({
  plate: text(), slice: orNull('string', 'The id of the slice, which start_print and see_print_choices take. It is good until good_until.'),
  state: { type: 'string', enum: ['not_sliced', 'queued', 'running', 'done', 'failed', 'expired'] },
  current: { type: 'boolean', description: 'Whether the slice is of the plate as it is now.' },
  ahead: orNull('integer', 'How many slices are before this one.'), stage_label: orNull('string'), percent: orNull('number'), elapsed_s: { type: 'number' },
  time_min: { type: 'number', description: 'The printing time of the whole plate, in minutes.' }, grams: orNull('number'), metres: orNull('number'), layers: orNull('integer'),
  warnings: { type: 'array', items: text() }, good_until: orNull('string', 'null while a print of it keeps it.'), download_address: text('Good for a short time, for anyone who has it.'),
  failure: { type: 'object', properties: { code: text(), message: text(), remedy: text(), fix: { type: 'object', properties: { tool: text(), arguments: { type: 'object' } } } } },
  more: { type: 'object' },
}, ['plate', 'slice', 'state', 'current', 'lines']);

export const tools = [
  {
    name: 'slice_plate', title: 'Slice a plate', readOnly: false, destructive: false, idempotent: true, needsPlate: true,
    description: 'Slices a plate as it is and waits up to 45 seconds for the result: the printing time, the filament used, the layers and the slicer\'s warnings. A slice still going on then is followed with see_slice and wait. A plate already sliced as it is gives that slice. A plate that cannot be sliced is refused with what to change. A new slice takes the place of the plate\'s slice before. Nothing is printed by it.',
    inputSchema: inputOf({ plate: PLATE }, ['plate']), outputSchema: SLICE, run: slicePlate,
  },
  {
    name: 'see_slice', title: 'See a slice', readOnly: true, destructive: false, idempotent: true, needsPlate: true,
    description: 'Shows how the last slice of a plate stands: waiting, slicing with its stage and percent, done with its figures, or failed with the reason. With wait, a slice going on is waited for up to 45 seconds. With layer, a finished slice comes with a picture of that layer from above, the paths the nozzle takes. With download, a finished slice comes with an address where its file can be fetched. A sliced file is kept for two hours.',
    inputSchema: inputOf({
      plate: PLATE, wait: { type: 'boolean' }, layer: { description: 'first, or the number of a layer from 1.', anyOf: [{ type: 'string', enum: ['first'] }, { type: 'integer', minimum: 1 }] },
      download: { type: 'boolean', description: 'true asks for an address of the sliced file.' },
    }, ['plate']),
    outputSchema: SLICE, run: seeSlice,
  },
];
