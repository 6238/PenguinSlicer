// The sentences of the plate engine's plate tools (wizard/engine/tools/plate.js, settings.js and
// slice.js) that the page has no words for. Held to contracts/error-report.md, "Rules".
import { BAD_INPUT } from './tool-sentences.js';

// ---- lines
export const DESIGN_ASKS = (name) => `${name} asks for settings of its own. None of them is in use.`;
export const ADDED_ALREADY = (name) => `The parts of ${name} are here already, so they are not added again.`;
export const NOT_ADDED = (name, why) => `${name} is not added. ${why}`;
export const PART_SETTINGS_CLEARED = (name, labels) => `${name} no longer has settings of its own. They were ${labels}.`;
export const CHANGES_CLEARED = (labels) => `These changes are gone: ${labels}.`;
export const PLATE_TOTALS = 'Time, grams and metres are for all the parts together. They are not known for each part.';
export const NOT_SLICED_AT_ALL = 'The parts are not sliced yet.';
export const SLICE_IS_OLD = 'The parts or their settings have changed since this slice was made.';
export const SLICED_AGAIN_LOST = 'The slice was lost in a restart of PenguinSlicer, so the same parts are being sliced again.';

// ---- why a value is not taken
export const NOT_IN_USE_YET = (name) => `${name} cannot be used from PenguinSlicer yet.`;
export const NOZZLES_ARE = (nozzles) => `The nozzles to choose from are ${nozzles}.`;
export const NOZZLE_ON_IT_NOW = (name, words) => `The ${words} nozzle is on ${name} now.`;
export const NOZZLE_ONCE_FITTED = (words, name) => `Once a ${words} nozzle is on ${name}, it can be chosen too.`;
export const NOT_A_FILAMENT_SETTING = (label) => `${label} is not a filament setting.`;
export const NO_ONE_PART = (label) => `${label} is the same for all parts printed together, so one part cannot have its own value.`;
export const NO_PART_SETTINGS = 'PenguinSlicer cannot give one part settings of its own yet.';
export const NOTHING_ASKED = (name) => `No design file asked for settings for ${name}.`;
export const NO_SUCH_SETTING = (name) => `PenguinSlicer has no setting called ${name}.`;
export const NOT_A_PRINT_SETTING = (label) => `${label} is not a print setting of a part.`;

// ---- refusals
const refused = (message, remedy) => ({ code: BAD_INPUT, message, remedy, retryable: false });
export const noSuchInstance = (number) => refused(`There is no instance ${number}.`, 'Look at the instances there are, then use one of their numbers.');
export const noSuchFace = (name, number, last) => refused(`${name} has no face ${number}. Its faces are numbered from 1 to ${last}.`, 'Look at the faces of the part, then use one of their numbers.');
// What keeps the parts from being sliced, in the words of the step that holds them.
export const notHeld = (message, remedy = 'Change that first, then slice again.') => ({ code: 'wizard.plate_not_ready', message, remedy, retryable: false });
