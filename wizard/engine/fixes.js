// From a button of the page to a tool: what each action that the page's messages and failures carry is
// for Claude, {tool, arguments}; or, for a button that changes a configuration or a printer, which no
// tool does, {place}: a sentence that says where in the page the person does it. A fix holds only ids and
// values the code knows, never text that people wrote; where the tool needs more than the code knows,
// that is left out and Claude gives it.
//
//   fixOf(action, at)    `action` a name of FIXES, or the label of a page's button; null for none.
//                        `at` {plate, instances, printer, nozzle, slice}: the plate's id, the numbers of
//                        the instances the message is about, the id of the printer the button names, the
//                        nozzle {diameter_mm, flow} it names, and the slice's id
//   actionOf(label)      the name of the action a button's label stands for, or null
import * as L from '../src/layout-sentences.js';
import { GO_BACK } from '../src/pause-warning-sentences.js';
import * as S from '../src/sentences/send-sentences.js';
import { ADVANCED_SAVE_AS_PROFILE } from '../src/sentences/advanced-sentences.js';
import { WHERE_TO_ADD_A_PRINTER, WHERE_TO_SAVE_A_PROFILE } from '../src/sentences/tool-sentences.js';
import { HOW_TO_PAIR } from '../src/printer-sentences.js';
import * as T from '../src/slicing-sentences.js';

const arranged = (steps) => ({ plate, instances }) => ({
  tool: 'arrange_plate',
  arguments: { plate, steps: steps.map(([what, some]) => ({ do: what, ...(some && instances?.length ? { instances } : {}) })) },
});
const settings = (more = () => ({})) => (at) => ({ tool: 'choose_settings', arguments: { plate: at.plate, ...more(at) } });
const forPrinter = settings(({ printer }) => (printer ? { printer } : {}));
const choices = ({ slice, printer }) => ({ tool: 'see_print_choices', arguments: { slice, ...(printer ? { printer } : {}) } });
const sliced = ({ plate }) => ({ tool: 'slice_plate', arguments: { plate } });
const partsChanged = ({ plate }) => ({ tool: 'change_parts', arguments: { plate } });

export const FIXES = {
  // the Layout step
  ARRANGE: arranged([['arrange']]),
  AUTO_ORIENT: arranged([['lay_best', true]]),
  LAY_BEST: arranged([['lay_best', true]]),
  PUT_BACK: arranged([['as_modelled', true]]),
  TURN_TO_FIT: arranged([['turn_to_fit', true]]),
  LAY_THEM_BEST: arranged([['lay_best'], ['arrange']]),
  BACK_TO_PARTS: partsChanged,
  // a slice that failed (slicing.js's failureButtons), and one gone or out of date
  again: sliced,
  supports: settings(() => ({ supports: true })),
  layout: arranged([['arrange']]),
  parts: partsChanged,
  settings: settings(),
  // the Send step (sending.js), and the line of a plate laid out for another printer
  CHANGE_SETTINGS: settings(),
  LAY_OUT_FOR: forPrinter,
  SLICE_FOR: forPrinter,
  SLICE_INSTEAD: settings(({ nozzle }) => (nozzle ? { nozzle } : {})),
  GO_BACK_TO: forPrinter,
  GO_BACK: choices,
  CHOOSE: choices,
  // what a person does in the page alone
  SAVE_AS_PROFILE: () => ({ place: WHERE_TO_SAVE_A_PROFILE }),
  HOW_TO_PAIR: () => ({ place: WHERE_TO_ADD_A_PRINTER }),
};

const LABELS = new Map([
  ...['ARRANGE', 'AUTO_ORIENT', 'LAY_BEST', 'PUT_BACK', 'TURN_TO_FIT', 'BACK_TO_PARTS'].map((name) => [L[name], name]),
  [T.SLICE_AGAIN, 'again'], [T.SUPPORTS_AND_SLICE, 'supports'], [T.BACK_TO.layout, 'layout'], [T.BACK_TO.settings, 'settings'],
  [S.CHANGE_SETTINGS, 'CHANGE_SETTINGS'], [GO_BACK, 'GO_BACK'],
  [ADVANCED_SAVE_AS_PROFILE, 'SAVE_AS_PROFILE'], [HOW_TO_PAIR, 'HOW_TO_PAIR'],
]);
// The labels that name something: what stands before and after the name.
const MARK = '\u0001';
const NAMING = [
  ['SLICE_INSTEAD', S.SLICE_INSTEAD(MARK)], ['SLICE_FOR', S.SLICE_FOR(MARK)], ['LAY_OUT_FOR', S.LAY_OUT_FOR(MARK)], ['GO_BACK_TO', S.GO_BACK_TO(MARK)],
  ['CHOOSE', S.CHOOSE(MARK)], ['LAY_THEM_BEST', `${L.LAY_THEM_BEST(true).split(':')[0]}:${MARK}`],
].map(([name, label]) => [name, ...label.split(MARK)]);

export const actionOf = (label) => LABELS.get(label)
  ?? NAMING.find(([, before, after]) => label.startsWith(before) && label.endsWith(after))?.[0] ?? null;

export function fixOf(action, at) {
  const row = FIXES[Object.hasOwn(FIXES, action) ? action : actionOf(String(action))];
  return row ? row(at) : null;
}
