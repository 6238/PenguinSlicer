// The wizard's own sentences: the ones no other component writes, because no component
// answered (the server slow or unreachable) or because the failure is the page's own
// (wizard/README-details.md, "Who writes the sentences of a failure"). Every other failure is
// an error report whose sentences the page shows as they are. The geometry's sentences are in
// geometry/errors.js.
import { SERVICE_WORDS } from './service-words.js';
import { fileSize } from './units.js';

export { SERVICE_WORDS };

// The sentences of the build before other Onshape groups, one file for each unit of the page, so
// that units built at the same time never edit one file; the text table is this module with them.
// (Each file's name is unique among the page's, since the build names every asset by its file's.)
export * from './sentences/config-sentences.js';
export * from './sentences/printers-sentences.js';
export * from './sentences/settings-sentences.js';
export * from './sentences/send-sentences.js';
// stage 3 before other Onshape groups: the words shared by its screens (unit 3A), then one file for
// each unit (3W1 to 3W5)
export * from './sentences/profile-words-sentences.js';
export * from './sentences/filaments-sentences.js';
export * from './sentences/advanced-sentences.js';
export * from './sentences/profiles-sentences.js';
export * from './sentences/history-sentences.js';
export * from './sentences/open-plate-sentences.js';
// the help icon and the help overlay (the user documentation's design)
export * from './sentences/screen-help-sentences.js';
// the camera view
export * from './sentences/camera-sentences.js';

// The panel line's lasting use (the guide, "When the server is slow or cannot be reached").
// A no-break space joins the figure to its unit, so a narrow panel never wraps between them.
export const SERVER_SLOW = (seconds) => (seconds > 0
  ? `The server is being slow. Your browser is retrying in ${seconds} s.`
  : 'The server is being slow. Your browser is retrying now.');
// The amber line's two links while the wait before the next attempt is longer than 15 s.
export const TRY_NOW = 'Try now';
export const STOP = 'Stop';
export const SERVER_UNREACHABLE = 'The server could not be reached.';
export const TRY_AGAIN = 'Try again';
// The loop guard stopped something the page kept repeating (loop-guard.js).
export const LOOP_STOPPED = {
  what: 'PenguinSlicer stopped something that was repeating.',
  todo: 'Reload the page to go on. Your plate is kept.',
};
export const RELOAD = 'Reload';

// A part's row while its upload is retried, from ROW_SLOW_S.
export const ROW_SLOW = 'Taking longer than usual; still trying…';

// An answer of the front server that the page cannot read: a body that is not JSON where the
// contract says JSON, or a failure whose body is not an error report. A failure of the service,
// in the service's words, never retried by the page itself; `retryable` true, since the same
// request may well be answered readably next time, so the Preview step offers Slice again. Its
// detail is the path, the status and the first BAD_ANSWER_BODY_CHARS characters of the body.
export const BAD_ANSWER_BODY_CHARS = 200;
export function badAnswer(path, status, body) {
  return {
    code: 'wizard.bad_answer',
    ...SERVICE_WORDS,
    retryable: true,
    detail: `${path} answered ${status}: ${String(body).slice(0, BAD_ANSWER_BODY_CHARS)}`,
  };
}

// The panel line's passing use: the step that holds a click on a tab, and why.
export const STEP_FIRST = (stepName, why) => `${stepName} first: ${why}`;

// The plate summary's first line.
export const PARTS_AND_INSTANCES = (parts, instances) =>
  `${parts} part${parts === 1 ? '' : 's'} · ${instances} instance${instances === 1 ? '' : 's'}`;
export const CHANGES_PILL = (count) => `+${count} change${count === 1 ? '' : 's'}`;
export const CHANGES_PILL_TIP = (profile) => `The settings changed from ${profile}`;

// The header's second line.
export const CONFIG = 'Config: ';
export const RELOAD_CONFIGURATION = 'Reload the configuration';

// The notification after the configuration is read again (the reload glyph, or a page opening on
// a stored plate) when the chosen filament or profile is gone from it: which name went, and what
// the parts use in its place, in the plate summary's words ("plate" is not the user's word for
// the user's work).
export const CONFIG_FILAMENT_GONE = (filament) => `${filament} is no longer in the configuration.`;
export const CONFIG_PROFILE_GONE = (profile, filament) => `${profile} is no longer offered for ${filament}.`;
export const CONFIG_NOW_USES = (filament, profile) => `The parts now use ${filament} · ${profile}.`;

// A part's row when the browser refused to store the part (What the browser keeps).
export const PART_NOT_SAVED = 'This part could not be saved in this browser, so a refresh will lose it.';

// ---- The Settings step and advanced settings (the guide, "The Settings step", "Advanced settings").
// The caution under the Profile menu, the changes box, a quick change's tooltip, advanced settings'
// header and Reset all's confirmation; Orca's own words for each setting come from the table.
const changesWord = (count) => (count === 1 ? 'change' : `${count} changes`);
export const PROFILE_CLEARS = (count) => `Changing the filament or the profile clears your ${changesWord(count)}.`;
export const CHANGES_BOX_TITLE = (count, profile) => `${count} setting${count === 1 ? '' : 's'} changed from ${profile}`;
export const OPEN_AT = (label) => `Open advanced settings at ${label}`;
export const ADVANCED_SETTINGS = 'Advanced settings';
export const IN_ADVANCED_SETTINGS = (label) => `${label} in advanced settings`;
export const PROFILE_PURPOSE = (purpose) => `For ${purpose}`;
export const ADVANCED_SUB = (profile, count) => `${profile}, ${count ? `${count} changed` : 'no changes'}`;
export const CHANGED_COUNT = (count) => `· ${count} changed`;
export const PROFILE_WAS = (value) => `Profile ${value} `;
export const RESET = 'Reset';
export const RESET_TO = (label, value) => `Reset ${label} to the profile’s ${value}`;
export const RESET_ALL = 'Reset all';
export const RESET_ALL_QUESTION = (count, profile) =>
  `Put ${count === 1 ? 'the changed setting' : `all ${count} changed settings`} back to ${profile}’s values?`;
export const KEEP_CHANGES = 'Keep my changes';
export const EXPAND_ALL = 'Expand all';
export const COLLAPSE_ALL = 'Collapse all';
export const IN_SECTION = (what, section) => `${what} in ${section}`;
export const ALSO_QUICK = (label) => `Also on the Settings step as ${label}.`;
export const BACK_TO_SETTINGS = 'Back to Settings';

// A value typed in advanced settings that does not fit its setting, refused where it is typed: the
// page's own check of what the slice service would refuse (contracts/plate-configuration.md,
// "Settings in phase 2"), so nothing is sent. `kept` is the value the setting keeps, as shown.
export function settingRefused(label, why, kept, detail) {
  return {
    code: 'wizard.setting_refused',
    message: `${label} ${why}.`,
    remedy: kept === null || kept === undefined ? 'Type a value that fits.' : `Kept ${kept}.`,
    retryable: false,
    detail,
  };
}

// ---- The Parts step (the guide, "The Parts step", "A part that cannot be used", "The limits on
// a plate"). The upload area, its switch, a row, the line under the list and Remove all parts.
export const UPLOAD_PROMPT = 'Drop STL files here, or click to choose';
export const READ_STL_IN = 'Read STL files in:';
export const UNIT_WORDS = { in: 'inches', mm: 'millimetres' };
export const UPLOADING = 'Uploading…';
export const SIZE_TIP = (units) => `Size as modelled, in ${UNIT_WORDS[units]} (this file was read in ${UNIT_WORDS[units]})`;
export const INSTANCES_OF = (name) => `Instances of ${name}`;
export const REMOVE_PART = (name) => `Remove ${name}`;
export const NO_PARTS = 'No parts yet.';
export const PARTS_LINE = (parts, instances, arriving) =>
  `${parts} part${parts === 1 ? '' : 's'}, ${instances} instance${instances === 1 ? '' : 's'} on one plate${arriving ? `; ${arriving} more arriving.` : '.'}`;
// The button that empties the plate and its confirmation, in the same words and with no "plate"
// in any of them (phase 2 review, item 1).
export const REMOVE_ALL_PARTS = 'Remove all parts';
export const REMOVE_ALL_QUESTION = 'Remove all parts?';
export const REMOVE_ALL = 'Remove all';
export const CANCEL = 'Cancel';

// What the wizard adds to a refusal's sentences: that the other parts are fine (only while the
// list holds other parts), and, for a file read in inches and refused as too large, how STL files
// are being read.
export const OTHER_PARTS_FINE = 'Your other parts are fine.';
export const READ_IN_REMINDER = (units) => `STL files are being read in ${UNIT_WORDS[units]}.`;
// A part's notification names it: the part's name before the sentence of the component that
// refused it, which cannot name it (an upload carries no name).
export const NAMED = (name, sentence) => `${name}: ${sentence}`;

// A part that arrived after the user left the Parts step (decision 23).
export const ARRIVED_LATE = (name) => `${name} arrived after you left the Parts step.`;
export const JOINS_LATER = 'It joins the plate when you go back to the Layout step.';

// A chosen or dropped file whose bytes the browser could not read (moved, deleted or locked
// after it was chosen): the page's own failure, since nothing was sent. `detail` is the browser's
// reason.
export function fileUnreadable(fileName, detail) {
  return {
    code: 'wizard.file_unreadable',
    message: `${fileName} could not be read, so it was not added.`,
    remedy: 'Check that the file is still there, then add it again.',
    retryable: false,
    detail,
  };
}

// The page's own checks before sending, each an error report of the wizard's own: the slice
// service's three limits on a plate (contracts/plate-configuration.md, "Limits").
// The file's size and the limit both by the one rule for sizes (units.js, fileSize), with no
// triangle count (phase 2 review, item 20): "bracket.stl is 9.1 MB. PenguinSlicer takes parts up to
// 7.5 MB, so it was not added."
export function partOverSize(fileName, bytes, cap) {
  return {
    code: 'wizard.part_over_size',
    message: `${fileName} is ${fileSize(bytes)}. PenguinSlicer takes parts up to ${fileSize(cap)}, so it was not added.`,
    remedy: 'Export it again from your CAD program at a coarser resolution.',
    retryable: false,
    detail: `${bytes} bytes, cap ${cap}`,
  };
}
// The two limits' sentences say "printed together", not "plate" (phase 2 review, item 2).
export function tooManyParts(name, cap) {
  return {
    code: 'wizard.too_many_parts',
    message: `Up to ${cap} different parts can be printed together, so ${name} was not added.`,
    remedy: 'Remove a part to make room, or print it later.',
    retryable: false,
    detail: `the plate holds ${cap} different parts`,
  };
}
export function tooManyInstances(count, cap) {
  return {
    code: 'wizard.too_many_instances',
    message: `${count} instances are too many to print together.`,
    remedy: `Up to ${cap} can be printed together. Lower some quantities and print the rest later.`,
    retryable: false,
    detail: `${count} instances, cap ${cap}`,
  };
}
// The panel line's reason on the Parts step past the limit: "Parts first: up to 150 …".
export const INSTANCES_HELD = (cap) => `up to ${cap} instances can be printed together.`;

// Signing in and out (the guide's "Signing in" and "Sign-out", from phase 3). A trip that failed
// shows the front server's two sentences, then this one, then the button.
export const WORK_KEPT = 'Your parts, layout and settings are kept in this browser.';
// The button of a failed trip, "Sign in with Onshape", names Onshape: it is the Onshape integration's
// (onshape/src/onshape-sentences.js, SIGN_IN_WITH_ONSHAPE), as every sentence that names Onshape is.
export const SIGN_OUT = 'Sign out';

// The current group, for a user in several groups (the guide's "A user in several groups,
// outside Onshape"): the name's button, the group details, the confirmation when there is work to
// lose, and what the page says after taking the first group in place of one the user left.
export const GROUP_DETAILS_TIP = 'Choose which configuration and printer to use';
export const CHANGE_GROUP_QUESTION = (name) => `Change to ${name}? Your parts, layout and settings are cleared.`;
export const CHANGE_GROUP = 'Change';
export const NOW_USES = (name) => `PenguinSlicer now uses ${name}'s configuration and printer.`;

// A notification's close button.
export const CLOSE_NOTIFICATION = 'Close this notification';
// A closable message's close button.
export const CLOSE_MESSAGE = 'Close this message';
