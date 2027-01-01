// The Settings and Layout steps' sentences of several printers (unit 2W3: the Printer and Nozzle
// menus, the quiet line, a change refused for the printer and nozzle, the filament fit marks, the
// summary, the line of figures), part of the page's text table (../sentences.js re-exports every
// export here). Each sentence added in this build is checked by tests/sentences-rules.test.js.
// The words are the specs' (several printers' details, "Which printer a plate starts on (the
// wizard)"; the wider profile catalog's details, "What a user sees"; the profiles design's
// details, "The table of layers" and "The check on the Settings step").

// The Settings step's fields, between Filament and Profile.
export const FILAMENT_FIELD = 'Filament';
export const PRINTER_FIELD = 'Printer';
export const PRINTER_TYPE_FIELD = 'Printer type';
export const NOZZLE_FIELD = 'Nozzle';
export const BUILD_PLATE_FIELD = 'Build plate';
export const FOR_DOWNLOAD_HEADING = 'For download';

// Under Printer type, with no supported printer.
export const FOR_DOWNLOAD_NO_PRINTER = 'For a download. You have no printer yet.';
export const FOR_DOWNLOAD_NONE_SUPPORTED = 'For a download. PenguinSlicer cannot send to your printers yet.';

// A nozzle in words: "0.6 mm High Flow", "0.4 mm standard" (a 0.2 mm nozzle is always standard).
// (one binding with the configuration area's, so that the text table holds it once)
export { FLOW_WORDS } from './config-sentences.js';

// A printer's row in the Printer menu, on the Settings and Send steps.
export const PRINTER_ROW_STATE_AND_NOZZLE = (state, nozzle) => `${state} · ${nozzle} nozzle`;
export const PRINTER_ROW_NOZZLE_NOT_KNOWN = 'Nozzle not known';
export const PRINTER_ROW_FREE = 'Free';
export const PRINTER_ROW_NOT_CONNECTED = 'Not connected';
export const PRINTER_ROW_WAITING_FOR_PERSON = 'Waiting for a person';
export const PRINTER_ROW_PRINTING = (percent) => (percent === null ? 'Printing' : `Printing, ${percent}%`);
export const PRINTER_ROW_SENDING = (percent) => (percent === null ? 'Sending' : `Sending, ${percent}%`);
export const PRINTER_ROW_PREPARING = 'Preparing';
export const PRINTER_ROW_NOT_HEARD = '…';
export const PRINTER_ROW_NOT_UNDERSTOOD = '?';
export const PRINTER_ROW_PRINTING_BY = (state, sender) => `${state}, ${sender}`;
export const PRINTER_ROW_YOU = 'you';

// Another printer chosen whose configuration does not have the filament or the profile chosen: on the
// Settings step what is chosen in its place, on the Send step where to choose one.
export const NO_SUCH_FILAMENT_SET_UP = (printer, filament) => `${printer} has no ${filament} set up.`;
export const NO_SUCH_PROFILE_SET_UP = (printer, profile, filament) => `${printer} has no ${profile} profile for ${filament}.`;
export const ARE_CHOSEN = (filament, profile) => `${filament} and ${profile} are chosen.`;
export const IS_CHOSEN = (profile) => `${profile} is chosen.`;
// Why the Settings step cannot be left yet, after "Settings first: ".
export const CONFIGURATION_COMING_HELD = 'the filaments and profiles of the printer are being read.';
export const CHOOSE_A_FILAMENT = 'Choose a filament on the Settings step.';
export const CHOOSE_A_PROFILE = 'Choose a profile on the Settings step.';

// The Nozzle menu's mark on the fitted nozzle, and a printer that has not reported one.
export const NOZZLE_ON_NOW = (printer) => `on ${printer} now`;
export const NOZZLE_LAST_REPORTED = (printer) => `last reported by ${printer}`;
export const NOZZLE_NOT_REPORTED = (printer) => `${printer} has not reported its nozzle yet.`;

// A build plate chosen that the printer or the filament does not support: on the Settings step followed by
// what is chosen in its place, on the Send step by where to choose one.
export const BUILD_PLATE_NOT_ON_PRINTER = (printer, name) => `${printer} does not take the ${name} build plate.`;
export const BUILD_PLATE_NOT_FOR_FILAMENT = (filament, name) => `${filament} cannot be printed on the ${name} build plate.`;
export const CHOOSE_A_BUILD_PLATE = 'Choose a build plate on the Settings step.';

// The Filament menu's marks.
export const NOT_FOR_THIS_PRINTER = 'Not for this printer';
export const CANNOT_BE_PRINTED_ON = (alias, model) => `${alias} cannot be printed on a ${model}.`;
export const CAN_NO_LONGER_BE_SLICED = 'Can no longer be sliced';
export const NO_FILAMENT_FITS = (printer) => `None of the filaments in this configuration fits ${printer}. Add one with Add a filament in the configuration.`;

// The quiet line under Profile, from the table of layers.
export const ORCA_LINE = (process, profile) => `Print settings: Orca's ${process}, with ${profile}'s changes.`;
export const THIN_AS_MEDIUM = (size) => `Orca has nothing thinner for a ${size} mm nozzle. Thin prints as Medium here.`;
export const THICK_AS_MEDIUM = (size) => `Orca has nothing thicker for a ${size} mm nozzle. Thick prints as Medium here.`;

// A change of the profile the slice service's check refuses for this printer type and nozzle.
// `unit` may be empty.
const withUnit = (value, unit) => (unit ? `${value} ${unit}` : `${value}`);
export const PROFILE_NOT_ALLOWED = (profile, label, value, unit, model, limit) =>
  `${profile} sets ${label} to ${withUnit(value, unit)}. A ${model} takes at most ${withUnit(limit, unit)}. Choose another nozzle or profile.`;

// The summary's third line: the plate's target, the nozzle chosen and the build plate.
export const SUMMARY_BUILD_PLATE = (line, name) => `${line} · ${name}`;
export const SUMMARY_TARGET = (target, nozzle) => `${target} · ${nozzle} nozzle`;
export const SUMMARY_NOZZLE_NOT_KNOWN = (target) => `${target} · Nozzle not known`;

// The Layout step's line of figures: the sizes only.
export const LAYOUT_SIZES = (width, depth, height, spacing) =>
  // the height cut to a tenth: with a raft, which takes its own height off, it is no whole number
  `${Math.round(width)} × ${Math.round(depth)} mm, up to ${Math.floor(height * 10 + 1e-6) / 10} mm tall, ${Math.round(spacing)} mm apart`;

// The plate's target gone before a slice, under the Layout view.
export const TARGET_REMOVED_LAID_OUT = (remover, name, next) => `${remover} removed ${name}. The parts are now laid out for ${next}.`;
export const TARGET_GONE_LAID_OUT = (name, next) => `${name} is no longer among your printers. The parts are now laid out for ${next}.`;
