// The configuration area's sentences (unit 2W1: the gear, the area's frame, saving, For download
// and its task), part of the page's text table (../sentences.js re-exports every export here).
// Each sentence added in this build is checked by tests/sentences-rules.test.js; a unit adds its
// keys beyond these files in tests/sentence-keys/<unit>.js. The words are the specs' (editing an
// Onshape group's configuration, "The configuration button", "The configuration area", "Saving",
// "When another user saved first"; the wider profile catalog's details, "Add a printer type for
// download" and "Words").
import { dayAndTime } from '../config/history/history-time.js';

// ---- the gear and the frame
export const GEAR_TIP = 'Configuration';
export const AREA_CAPTION = (name) => `Configuration · ${name}`;
// the same with a menu of the user's configurations: the caption before it, what the menu's button
// and the menu are to a screen reader
export const AREA_CONFIGURATION = 'Configuration';
export const AREA_CONFIGURATION_NAMED = (name) => `Configuration: ${name}`;
export const AREA_CONFIGURATIONS = 'Configurations';
export const AREA_CLOSE = 'Close';
export const AREA_SECTIONS = 'Sections of the configuration';
export const AREA_BACK_TO = (label) => `Back to ${label}`;
// a profile's advanced settings: its own list in the sections' place, named for a screen reader
// (unit 3A; the mockup's "Groups of settings" says "group" alone, which the words rule refuses)
export const AREA_GROUPS = 'Advanced settings';
export const AREA_GROUPS_NAMED = (name) => `Advanced settings: ${name}`;

// ---- a form's foot and the question when leaving it
export const FORM_SAVE = 'Save';
export const FORM_SAVING = 'Saving…';
export const FORM_REVERT = 'Revert';
export const FORM_CHANGES_NOT_SAVED = 'Changes not saved';
export const FORM_CANCEL = 'Cancel';
export const LEAVE_FORM = (name) => `${name} has changes that are not saved.`;
export const LEAVE_WITHOUT_SAVING = 'Leave without saving';
export const KEEP_EDITING = 'Keep editing';
export const LEAVE_TASK = (task) => `Leave ${task}? What you typed is not kept.`;
export const LEAVE_ADD_FILAMENT = 'Leave Add a filament? What you ticked is not kept.';
export const LEAVE = 'Leave';
export const KEEP_GOING = 'Keep going';

// ---- a saved configuration that cannot be used, at the top of each section
export const UNUSABLE_WHAT = (name) => `The saved configuration of ${name} cannot be used.`;
export const UNUSABLE_TODO = 'PenguinSlicer uses its default until a change is saved here.';

// ---- when another user saved first
export const SAVE_AGAIN = 'Save again';
export const CONFLICT_OTHER = (who, when) => `${who} saved a change at ${when}, after you opened this screen.`;
export const CONFLICT_SAME = (who, item, when) => `${who} changed ${item} at ${when}, after you opened this screen.`;
export const CONFLICT_REMOVED = (who, item, when) => `${who} removed ${item} at ${when}, after you opened this screen.`;
export const CONFLICT_UNKNOWN = (name) => `Another user of ${name} saved a change after you opened this screen.`;
export const CONFLICT_OTHER_TODO = 'Save again to add your change to theirs, or Revert to see theirs.';
export const CONFLICT_SAME_TODO = 'Save again to replace their change with yours, or Revert to see theirs.';
export const CONFLICT_NOT_SAVED = 'Your change is not saved.';
export const CONFLICT_REMOVED_ITEM_TODO = 'Your change is not saved. The button at the top goes back.';
export const CONFLICT_REMOVED_SECTION_TODO = 'Your change is not saved. Choose another section.';

// ---- For download and the task Add a printer type for download
export const FOR_DOWNLOAD = 'For download';
export const DOWNLOAD_NONE = 'None. Add a printer type to slice for a printer PenguinSlicer does not send to.';
export const DOWNLOAD_REMOVE = 'Remove';
export const DOWNLOAD_REMOVE_ASK = (model) => `Remove ${model} from For download?`;
export const DOWNLOAD_NO_LONGER_OFFERED = 'No longer offered. It still slices.';
export const DOWNLOAD_LOST = 'PenguinSlicer can no longer slice for this printer type. Remove it and add another.';
export const DOWNLOAD_ADD_TASK = 'Add a printer type for download';
export const DOWNLOAD_ALL_ADDED = 'For download already holds every printer type PenguinSlicer offers.';
export const DOWNLOAD_ADD_LINE = (name) => `A printer type to slice for and download, for ${name}`;
export const DOWNLOAD_MODEL = 'Model';
export const DOWNLOAD_NOZZLE = 'Nozzle';
export const DOWNLOAD_FLOW = 'Flow';
export const DOWNLOAD_FLOW_STANDARD = 'Standard';
export const DOWNLOAD_FLOW_HIGH = 'High Flow';
export const DOWNLOAD_ADD = 'Add';
export const DOWNLOAD_TAKEN = (model) => `${model} is already under For download.`;

// "<model>, <d> mm <flow> nozzle", the one on-screen form of a printer type and nozzle.
export const FLOW_WORDS = Object.freeze({ standard: 'standard', high_flow: 'High Flow' });
export const millimetres = (d) => String(Number(Number(d).toFixed(2)));
export const PRINTER_TYPE_AND_NOZZLE = (model, diameter, flow) => `${model}, ${millimetres(diameter)} mm ${FLOW_WORDS[flow] ?? flow} nozzle`;

// ---- the history's line, as the green message after a save says it ("Saving") and as the History
// shows it (unit 3W4): the contract's one shape, {what, how, name, ...}. A `what` the page does not
// know reads "Changed <section>.", as the contract asks. The printers' lines are the several printers
// design's ("Added a 0.4 mm standard nozzle to Shop H2S.", "Renamed the printer Shop H2S to Garage
// H2S.") and the mockup's ("Added the printer Alex's A1 to the printer connector Alex's house.",
// "Paired the printer connector Alex's house."). A Put back's time is read at `offsetMin` minutes
// behind UTC (the browser's own unless given).
const listed = (names) => (names.length <= 1 ? names.join('') : `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}`);
// The size of nozzle an Orca printer profile's name ends with ("Bambu Lab X1 Carbon 0.4 nozzle").
const nozzleOfPrinter = (printer) => {
  const found = typeof printer === 'string' ? printer.match(/(\d+(?:\.\d+)?) nozzle$/) : null;
  return found ? Number(found[1]) : null;
};
// "a 0.4 mm standard nozzle", from a printer's nozzle ({diameter_mm, flow}); a flow not known is left out.
const nozzleWords = (nozzle) => {
  const n = nozzle && typeof nozzle === 'object' ? nozzle : {};
  const flow = n.flow ? ` ${FLOW_WORDS[n.flow] ?? n.flow}` : '';
  return `${millimetres(n.diameter_mm)} mm${flow} nozzle`;
};
export function LINE_SENTENCE(line, offsetMin) {
  if (!line || typeof line !== 'object') return 'Changed the configuration.';
  const { what, how, name } = line;
  if (what === 'put_back') {
    // (a value that is not a time the page can read says no time)
    const when = typeof line.value === 'string' && line.value ? dayAndTime(line.value, offsetMin) : null;
    return when !== null
      ? `Put back this Onshape group's changes as they were on ${when}.`
      : 'Put back this Onshape group\'s changes as they were after an earlier save.';
  }
  if (what === 'put_back_file') return `Put back this Onshape group's changes from the file ${line.file_name}.`;
  if (what === 'replaced_from_file') return `Replaced this Onshape group's filaments and profiles with those of ${line.value}, from the file ${line.file_name}.`;
  if (what === 'printer') {
    const connector = line.connector_name ? ` the printer connector ${line.connector_name}` : '';
    if (how === 'added') return `Added the printer ${name}${connector ? ` to${connector}` : ''}.`;
    if (how === 'renamed') return `Renamed the printer ${line.old_name} to ${name}.`;
    if (how === 'removed') return `Removed the printer ${name}${connector ? ` from${connector}` : ''}.`;
  }
  if (what === 'printer_connector') {
    if (how === 'added') return `Paired the printer connector ${name}.`;
    if (how === 'renamed') return `Renamed the printer connector ${line.old_name} to ${name}.`;
    if (how === 'removed') return `Removed the printer connector ${name}.`;
    // (`configuration`: the name of the other one, the History being of one of the two)
    if (how === 'moved_out') return `Moved the printer connector ${name} to ${line.configuration}.`;
    if (how === 'moved_in') return `Moved the printer connector ${name} here from ${line.configuration}.`;
  }
  if (what === 'nozzle' && how === 'added') return `Added a ${nozzleWords(line.nozzle)} to ${name}.`;
  if (what === 'nozzle' && how === 'removed') return `Removed the ${nozzleWords(line.nozzle)} from ${name}.`;
  if (what === 'more') return `And ${line.count} more change${line.count === 1 ? '' : 's'}.`;
  const of = line.filament ? `${name} of ${line.filament}` : name;
  if (what === 'filament' && how === 'added') {
    const profiles = Array.isArray(line.profiles) ? line.profiles : [];
    if (!profiles.length) return `Added the filament ${name}.`;
    return `Added the filament ${name}, with the profile${profiles.length > 1 ? 's' : ''} ${listed(profiles)}.`;
  }
  if (what === 'filament' && how === 'removed') return `Removed the filament ${name}.`;
  if (what === 'filament' && how === 'renamed') return `Renamed the filament ${line.old_name} to ${name}.`;
  if (what === 'profile' && how === 'added') return `Added the profile ${of}.`;
  if (what === 'profile' && how === 'removed') return `Removed the profile ${of}.`;
  if (what === 'profile' && how === 'renamed') return `Renamed the profile ${line.old_name}${line.filament ? ` of ${line.filament}` : ''} to ${name}.`;
  if (what === 'profile_layers') {
    const word = typeof line.value === 'string' && line.value ? line.value[0].toUpperCase() + line.value.slice(1) : '';
    return `Changed the layers of ${of} to ${word}.`;
  }
  if (what === 'profile_purpose') return `Changed what ${of} is for.`;
  if (what === 'profile_settings') return `Changed the settings of ${of}.`;
  if (what === 'download_printer') {
    const diameter = nozzleOfPrinter(line.printer);
    if (how === 'removed') return `Removed ${name} from For download.`;
    const shown = diameter === null ? name : PRINTER_TYPE_AND_NOZZLE(name, diameter, line.nozzle_flow);
    if (how === 'added') return `Added ${shown} under For download.`;
    return `Changed ${name} under For download to ${shown}.`;
  }
  if (what === 'unusable_replaced') return 'Replaced the saved configuration that could not be used.';
  return `Changed ${typeof name === 'string' && name ? name : 'the configuration'}.`;
}
