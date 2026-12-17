// The Send step's and the printer-status icon's sentences of several printers (unit 2W4: the
// printer choice, the nozzle's line, the free-printer line, the four outcomes of a change, the other
// models' refusals and warning, the icon and the printer details for several printers), part of the
// page's text table (../sentences.js re-exports every export here). Each sentence added in this
// build is checked by tests/sentences-rules.test.js. The words are several printers' design's
// (docs/specs/2026-12-15-several-printers-design.md), word for word where it quotes one. A
// printer's, a printer connector's and a user's name are the front server's, set as text; a model
// is the printer object's or the catalog's ("Bambu Lab X1 Carbon").

// A nozzle in words: "0.6 mm High Flow", "0.4 mm standard" (a 0.2 mm nozzle is standard); a fitted
// nozzle whose flow the printer does not report is its size alone.
const SIZE = (d) => `${Number(d.toFixed(2))} mm`;
export const NOZZLE_WORDS = (nozzle) => {
  if (!nozzle || !Number.isFinite(nozzle.diameter_mm)) return '';
  if (Math.abs(nozzle.diameter_mm - 0.2) <= 0.011) return `${SIZE(nozzle.diameter_mm)} standard`;
  if (nozzle.flow === 'high_flow') return `${SIZE(nozzle.diameter_mm)} High Flow`;
  if (nozzle.flow === 'standard') return `${SIZE(nozzle.diameter_mm)} standard`;
  return SIZE(nozzle.diameter_mm);
};

// The printer choice: the card's first row, its menu and the lines under it.
export const FOR_DOWNLOAD = 'For download';
export const CHOICE_PRINTER = 'Printer';
export const NOZZLE_CHOSEN = (words) => `Nozzle chosen: ${words}`;
export const ON_NOW = (name, words) => `On ${name} now: ${words}`;
export const ON_NOW_NOT_REPORTED = (name) => `On ${name} now: not reported yet`;
export const LAST_REPORTED_BY = (name, words) => `Last reported by ${name}: ${words}`;
export const ROW_HAS = (words) => `Has a ${words} nozzle.`;
export const ROW_HAS_NOT_CHOSEN = (fitted, chosen) => `Has a ${fitted} nozzle, not the ${chosen} chosen.`;

// A row's state, after the printer's name.
export const ROW_STATE = {
  free: 'Free',
  nozzleNotKnown: 'Nozzle not known',
  notConnected: 'Not connected',
  waitingForPerson: 'Waiting for a person',
  preparing: 'Preparing',
  notHeardFrom: '…',
  notUnderstood: '?',
};
export const ROW_PRINTING = (percent, who) => `Printing${percent === null ? '' : ` ${percent}%`}${who ? `, ${who}` : ''}`;
export const ROW_SENDING = (percent, who) => `Sending${percent === null ? '' : ` ${percent}%`}${who ? `, ${who}` : ''}`;
export const ROW_YOU = 'you';
export const NOT_FOR = (filament) => `Not for ${filament}`;

// The line of a printer that is printing, when it is chosen.
export const PRINTING_LINE = (name) => `${name} can take a new print once this one ends. PenguinSlicer does not queue prints.`;

// The four outcomes of a change of printer, and the nozzle the other printer type lacks.
export const NO_SUCH_NOZZLE = (model, words, name) => `A ${model} has no ${words} nozzle. Choose a nozzle for ${name} on the Settings step.`;
export const NO_HIGH_FLOW = (model, name) => `A ${model} has no High Flow nozzle. Choose a nozzle for ${name} on the Settings step.`;
export const SLICED_AGAIN = (name, model) => `${name} is a ${model}. The parts are sliced again for it.`;
export const SLICED_AGAIN_TYPE = (model) => `The parts are sliced again for a ${model}.`;
export const DO_NOT_FIT = (outside, total, name, width, depth) => `${outside} of ${total} instances do not fit on ${name} (${width} × ${depth} mm) as they are laid out.`;
export const PAST_LIMIT = (profile, setting, value, model, limit) => `${profile} sets ${setting} to ${value}. A ${model} takes at most ${limit}. Choose another nozzle or profile.`;
export const CHANGE_SETTINGS = 'Change settings';
export const SLICE_FOR = (name) => `Slice for ${name}`;
export const LAY_OUT_FOR = (name) => `Lay out for ${name}`;
export const GO_BACK_TO = (name) => `Go back to ${name}`;

// The nozzle's line, once the parts are sliced for the chosen printer type and nozzle.
export const NOZZLE_NOT_REPORTED = (name) => `${name} has not reported its nozzle yet, so PenguinSlicer cannot check it.`;
export const NOZZLE_NOT_REPORTED_TODO = 'Send turns on when it does. You can download the file now.';
export const FIT_THE_NOZZLE = (name, fitted, chosen) => `${name} has a ${fitted} nozzle. Fit the ${chosen} nozzle.`;
export const SLICE_INSTEAD = (words) => `Slice for the ${words} nozzle instead`;
export const FLOW_NOT_REPORTED = (name, chosen) => `${name} does not report its nozzle flow. Check that it has a ${chosen} nozzle.`;

// The free-printer line.
export const FREE_LINE = (name) => `${name} is free and can print these parts as they are laid out.`;
export const CHOOSE = (name) => `Choose ${name}`;

// The other models' signed-commands warning: its link to the guide page's section for the family.
export const HOW_TO_CHECK = 'How to check';

// No supported printer: the Send step's two lines under the built heading, and the line the icon's
// details show above How to pair a printer.
export const NO_PRINTER_YET = 'This Onshape group has no printer yet.';
export const NO_PRINTER_TO_ADD = 'To add one, press No printer at the top of the panel.';
export const CANNOT_SEND_YET = 'PenguinSlicer cannot send to this Onshape group\'s printers yet.';
export const EACH_LINE_SAYS = 'Each printer\'s line in the configuration says why.';

// A plate's target gone, at the Send step with a slice.
export const REMOVED_CHOSEN = (remover, name, next) => `${remover} removed ${name}. ${next} is chosen in its place.`;
export const GONE_CHOSEN = (name, next) => `${name} is no longer among this Onshape group's printers. ${next} is chosen in its place.`;

// The printer-status icon with several printers, and what a screen reader hears of it.
export const ICON_FREE_OF = (free, all) => `${free} of ${all} free`;
export const ICON_NONE_FREE = 'None free';
export const ICON_NOZZLE_NOT_KNOWN = 'Nozzle not known';
export const HEARD_FREE_OF = (free, all) => `${free} of ${all} printers are free.`;
export const HEARD_NOZZLE_NOT_KNOWN = (name) => `${name} has not reported its nozzle yet.`;

// The printer details with several printers: the title, each row's line, and the second line of a
// printer's own details.
export const DETAILS_PRINTER = 'Printer';
export const DETAILS_PRINTERS = 'Printers';
export const ROW_LEFT = (who, left) => `${who}, ${left} left`;
export const ROW_CONNECTOR = (connector) => `Printer connector: ${connector}`;
export const DETAILS_SUB = (model, nozzle, connector, serialEnd) => [
  `${model}${nozzle ? ` with a ${nozzle} nozzle` : ''}`,
  `Printer connector: ${connector}`,
  ...(serialEnd ? [`Serial number ending ${serialEnd}`] : []),
].join(' · ');
export const OPEN_PRINTER = (name) => `Details of ${name}`;
