// Unit 3W4's sentences (the History section, Download, Put back, Put back from a file and its
// questions and refusals, "No changes yet."), part of the page's text table (../sentences.js
// re-exports every export here, with `export *`, which drops a name two files export: prefix a
// generic key, HISTORY_…). The history's lines as sentences are LINE_SENTENCE of
// config-sentences.js, which unit 3W4 alone changes in stage 3. Each sentence is held to the
// wording rules by tests/sentences-rules.test.js; its words are the specs' where they quote one (the
// editing design's "The history", its details' "The history"), and stand over the mockup's.

// "A, B and C", as the History lists names.
const listed = (names) => (names.length <= 1 ? names.join('') : `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}`);

// ---- the section and its entries
export const HISTORY_LABEL = 'History';
export const HISTORY_FROM_FILE = 'Put back from a file';
export const HISTORY_NONE = 'No changes yet.';
export const HISTORY_DOWNLOAD = 'Download';
export const HISTORY_PUT_BACK = 'Put back';
export const HISTORY_REPLACE = 'Replace';
// an entry's muted line: "Alex Chen · Tue Dec 15, 4:32 pm"
export const HISTORY_WHO_WHEN = (who, when) => `${who} · ${when}`;
// under an entry, once Download was pressed
export const HISTORY_SAVED_FILE = (name) => `Saved ${name} to this computer.`;

// ---- Put back, asked in place under the entry
// (`when` null for an entry whose time the page cannot read)
export const HISTORY_PUT_BACK_QUESTION = (who, when) => `Put back this Onshape group's changes as they were after ${who}'s save${when === null ? '' : ` of ${when}`}? Put back undoes later changes. The History keeps them.`;
// added to the question when the built-in default moved since that save (the details' proposed name)
export const PUT_BACK_DEFAULT_MOVED = 'PenguinSlicer\'s own changes since then stay.';
// above the question again, when another user saved before Put back or Replace was pressed
export const HISTORY_SAVED_AFTER_OPENED = (who, when) => `${who} saved a change at ${when}, after you opened the History.`;
export const HISTORY_SAVED_AFTER_OPENED_UNKNOWN = (name) => `Another user of ${name} saved a change after you opened the History.`;

// ---- Put back from a file: what the file holds, then one of the two questions (the details'
// proposed FILE_PUT_BACK_QUESTION and FILE_REPLACE_QUESTION)
export function HISTORY_FILE_HOLDS(fileName, groupName, by, when, filaments, profiles) {
  const names = Array.isArray(filaments) ? filaments : [String(filaments)];
  const count = Number(profiles);
  return `${fileName} holds the configuration of ${groupName} after ${by}'s change of ${when}: the filament${names.length === 1 ? '' : 's'} ${listed(names)}, with ${profiles} profile${count === 1 ? '' : 's'}.`;
}
export const FILE_PUT_BACK_QUESTION = 'Put back this Onshape group\'s changes as they were in this file? Put back undoes later changes. The History keeps them.';
export const FILE_REPLACE_QUESTION = (current) => `Replace the filaments and profiles of ${current} with those in this file? Printers stay as they are. The History keeps what is replaced.`;

// ---- a file refused: by the page (not JSON, another kind or format, over 300 kB) or by the front
// server's rules, by the slice service's check (the details' proposed FILE_VALUE_REFUSED, over the
// check's sentence), or a file the browser could not read
export const HISTORY_FILE_NOT_CONFIGURATION = (name) => `${name} is not a PenguinSlicer configuration, so nothing was put back.`;
export const FILE_VALUE_REFUSED = (name) => `${name} holds a value PenguinSlicer does not accept, so nothing was put back.`;
export const HISTORY_FILE_UNREADABLE = (name) => `PenguinSlicer could not read ${name}, so nothing was put back.`;
export const HISTORY_FILE_UNREADABLE_TODO = 'Choose the file again. If it still cannot be read, open PenguinSlicer in a browser tab and put the file back from there.';
