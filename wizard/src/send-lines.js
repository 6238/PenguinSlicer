// The lines of the Send step, apart from their drawing (panel/send-step.js): which ones there are,
// in which order, and which hides another, so that the plate engine says the same about a print as
// the page does.
//
//   sendLinesOf(model, {changed})
//       the lines over sending.js's model of a plate whose sliced file is there, in the order of
//       send-choice.js's LINE_ORDER. Each is {row, as, ...}, `as` how it reads:
//         choice    {key, line}: a line of the printer choice, {kind, what, todo, actions, link} or {text}
//         refusal   {kind, what, todo}: a send refused
//         state     {message}: why the printer cannot take a plate now (sending.js's `view.message`)
//         fact      {kind, what, todo}: the line of a printer not heard from or busy
//         source    {warning}: the place of the warning of the filament source chosen, null for none
//         notice    {message}: the printer's own notice
//         clear     {kind, what, todo}: the plate-clear line
//         changed   {line}: a configuration changed after the slice (result.js's changed())
//   waitingLines(choice)    the lines while a change of printer waits for its work
//   isAway(model)           whether the plate is on its way to a printer or printing there
//   clearWords(line)        the plate-clear line's {what, todo}: "Check that the plate is clear." then
//                           "Send starts the print at once."; while the last ending is news, its
//                           sentence leads the line
//   sourceWords(source)     the words of one line of "Print from", {where, said, mark, tip}: where it
//       is, what the printer says of its spool (its filament profile's name where the relay knows it,
//       else its material, "not reported" for neither; then the spool's name unless it says the same;
//       "empty" alone for a slot with no spool), and the quiet mark under a source whose spool's tag was
//       not read (sending.js's `notReadFromSpool`) with its tooltip, or null
import * as T from './printer-sentences.js';
import { orderedLines } from './send-choice.js';

export function sourceWords(s) {
  const what = s.profile ?? s.material ?? T.NOT_REPORTED;
  return {
    where: T.PLACE_OF(s.place),
    said: s.empty ? T.EMPTY_SLOT : [what, s.name !== what ? s.name : null].filter(Boolean).join(' · '),
    mark: s.notReadFromSpool ? T.NOT_READ_FROM_SPOOL : null,
    tip: s.notReadFromSpool ? T.NOT_READ_FROM_SPOOL_TIP : null,
  };
}

export const isAway = (model) => Boolean(model && (model.sent || model.following));

export function clearWords(c) {
  const at = c.rest.indexOf('. ');
  return {
    what: `${c.lead ? `${c.lead} ` : ''}${c.strong}${at >= 0 ? c.rest.slice(0, at + 1) : c.rest}`,
    todo: at >= 0 ? c.rest.slice(at + 2) : null,
  };
}

const choiceRows = (lines, keys) => Object.fromEntries(keys.filter((k) => lines[k]).map((k) => [k, [{ row: k, as: 'choice', key: k, line: lines[k] }]]));

export const waitingLines = (choice) => orderedLines(choiceRows(choice.lines, Object.keys(choice.lines))).flat();

export function sendLinesOf(model, { changed = null } = {}) {
  const { printerChoice: choice, refusalReport: refused, view: v } = model;
  const own = choice ? choice.lines : {};
  const away = isAway(model);
  const rows = { refusal: [], state: [], clear: [], grey: [], ...choiceRows(own, ['nozzle', 'change', 'free', 'warning', 'grey']) };
  const add = (row, as, rest) => rows[row].push({ row, as, ...rest });
  // a change that waits for its work speaks for the plate: the relay's verdict on the plate,
  // sliced for another printer type, is not shown beside it
  const changing = Boolean(choice && choice.lines.change && choice.holdsCard);
  if (refused) add('refusal', 'refusal', { kind: 'warn', what: refused.message, todo: refused.remedy });
  // the relay's sentence on the nozzle once, when a refused send already said it (or the nozzle's
  // own line says it)
  const said = (refused && refused.message === (v.message && v.message.what)) || (v.kind === 'nozzle' && (changing || own.nozzle));
  if (v.message && !said) add(v.kind === 'nozzle' ? 'refusal' : 'state', 'state', { message: v.message });
  if (v.line) add('state', 'fact', { kind: 'info', what: v.line, todo: v.lineTodo });
  // the plate-clear line and what stands right above it, only while Send can be on
  const sendOn = !(choice && choice.sendOff);
  if (v.sources && !away) add('clear', 'source', { warning: model.warning ?? null });
  // a printer notice: a caution in amber above the plate-clear line, Send left on
  if (v.notice && !away && sendOn) add('clear', 'notice', { message: v.notice });
  if (v.clearLine && !away && sendOn) add('clear', 'clear', { kind: 'warn', ...clearWords(v.clearLine) });
  if (changed) add('grey', 'changed', { line: changed });
  return orderedLines(rows).flat();
}
