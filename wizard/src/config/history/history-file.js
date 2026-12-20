// Put back from a file: reading the chosen file and what its question and refusals say (the editing
// design's "The history", its details' "Put back from a file"; contracts/configuration.md, "The
// configuration file"). The page reads the file itself, at most 300 kB, and holds it to the
// configuration file's form before anything is sent: a file that is not JSON, of another `kind`, of
// a `format` the page does not read, or whose heading is not of the form the save's `from_file`
// takes, is refused with the sentence and nothing sent. What the file holds is never read from the
// file: the preview works it out from its differences.
//
//   readChosenFile(file)      resolves to {fileRead, fileBytes, file}: fileRead the page line's
//                             `file_read` (configuration, not_json, not_configuration, too_large,
//                             unreadable), fileBytes the file's size, file the parsed configuration
//                             file or null; a file over MAX_FILE_BYTES is never read
//   fromFileOf(file, name)    the save's `from_file`, copied from the file, its name held to the rule
//                             for names
//   previewOf(file)           the body of POST /api/configuration/file-preview
//   fileQuestion({...})       {texts, button, replace}: what the file holds, then Put back's or
//                             Replace's question
//   fileRefusal(report, name, {preview})
//                             {what, todo, details}: a refusal of the preview or of the save; the
//                             preview's front.bad_request (a body nested past what the front server
//                             parses) is a file that is not a PenguinSlicer configuration
import { SERVICE_WORDS } from '../../service-words.js';
import {
  FILE_PUT_BACK_QUESTION, FILE_REPLACE_QUESTION, FILE_VALUE_REFUSED, HISTORY_FILE_HOLDS, HISTORY_FILE_NOT_CONFIGURATION, HISTORY_PUT_BACK, HISTORY_REPLACE,
} from '../../sentences/history-sentences.js';
import { dayAndTime, isDateAlone } from './history-time.js';

export const MAX_FILE_BYTES = 300 * 1024;
export const FILE_KIND = 'penguinslicer_configuration';
export const FILE_FORMATS = Object.freeze([1]);
// the front server's limits on a name a file carries and on an Onshape group's id
export const MAX_NAME_CHARS = 120;
const MAX_GROUP_ID_CHARS = 200;

const ENTRY_ID = /^[a-z0-9]{20}$/;
const UTC_TIME = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?Z$/;
// the characters no name a file carries may hold (the front server's rule): control, format,
// surrogate and line or paragraph separator
const NOT_IN_A_NAME = /[\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}]/u;
// what an Onshape group's id may not hold: no control or space of any kind, no separator
const NOT_IN_A_GROUP_ID = /[\p{C}\p{Z}/\\]/u;

const plainName = (value) => typeof value === 'string' && !NOT_IN_A_NAME.test(value.trim()) && value.trim().length >= 1 && value.trim().length <= MAX_NAME_CHARS;

// What is wrong with a parsed file's form, or null: the configuration file's heading as the save's
// `from_file` takes it, and its differences an object.
export function fileProblem(file) {
  if (!file || typeof file !== 'object' || Array.isArray(file)) return 'not an object';
  if (file.kind !== FILE_KIND) return 'another kind';
  if (!FILE_FORMATS.includes(file.format)) return 'a format the page does not read';
  if (typeof file.group !== 'string' || file.group.length < 1 || file.group.length > MAX_GROUP_ID_CHARS || NOT_IN_A_GROUP_ID.test(file.group)) return 'group';
  if (!plainName(file.group_name)) return 'group_name';
  if (typeof file.entry !== 'string' || !ENTRY_ID.test(file.entry)) return 'entry';
  if (typeof file.at !== 'string' || !(UTC_TIME.test(file.at) || isDateAlone(file.at))) return 'at';
  if (!file.by || typeof file.by !== 'object' || !plainName(file.by.name)) return 'by';
  if (!file.differences || typeof file.differences !== 'object' || Array.isArray(file.differences)) return 'differences';
  return null;
}

export async function readChosenFile(file) {
  const fileBytes = Number.isInteger(file && file.size) ? file.size : null;
  if (fileBytes !== null && fileBytes > MAX_FILE_BYTES) return { fileRead: 'too_large', fileBytes, file: null };
  let text;
  try {
    text = await file.text();
  } catch {
    return { fileRead: 'unreadable', fileBytes, file: null };
  }
  let parsed;
  try {
    parsed = JSON.parse(text);
  } catch {
    return { fileRead: 'not_json', fileBytes, file: null };
  }
  if (fileProblem(parsed) !== null) return { fileRead: 'not_configuration', fileBytes, file: null };
  return { fileRead: 'configuration', fileBytes, file: parsed };
}

// The chosen file's name held to the rule for names: control, format and direction characters
// dropped, trimmed, at most 120 characters; a name left empty reads as "The file".
export function fileNameOf(name) {
  const kept = Array.from(String(name ?? '')).filter((c) => !NOT_IN_A_NAME.test(c)).join('').trim();
  const cut = Array.from(kept).slice(0, MAX_NAME_CHARS).join('').trim();
  return cut || 'The file';
}

export function fromFileOf(file, name) {
  return {
    file_name: fileNameOf(name), group: file.group, group_name: file.group_name.trim(), entry: file.entry,
    // as the file holds it: a time in UTC, or the date alone of PenguinSlicer's own entry's file,
    // both of the form the save's `from_file` takes (contracts/wizard-front-server.md)
    at: file.at,
    by: { name: file.by.name.trim() },
  };
}

export const previewOf = (file) => ({ differences: file.differences, from_file: { group: file.group, entry: file.entry } });

// The question: what the file holds (from the preview's answer and the file's own record of where
// it came from), then Put back for a file of the current Onshape group, else Replace.
export function fileQuestion({ file, fileName, preview, groupId, groupName, offsetMin }) {
  const filaments = Array.isArray(preview && preview.filaments) ? preview.filaments.map(String) : [];
  const profiles = Number.isInteger(preview && preview.profiles) ? preview.profiles : 0;
  const holds = HISTORY_FILE_HOLDS(fileName, file.group_name.trim(), file.by.name.trim(), dayAndTime(file.at, offsetMin), filaments, profiles);
  const replace = file.group !== groupId;
  return {
    texts: [holds, replace ? FILE_REPLACE_QUESTION(groupName) : FILE_PUT_BACK_QUESTION],
    button: replace ? HISTORY_REPLACE : HISTORY_PUT_BACK,
    replace,
  };
}

// A refusal of the preview or of the file's save: front.configuration_file_invalid in the page's
// own words with the file's name (the rule under Details, or the check's sentence under the
// sentence); front.configuration_invalid, which no file should meet, a failure of the service;
// any other in its own words.
export function fileRefusal(report, fileName, { preview = false } = {}) {
  // the preview's body is the file's differences as the file holds them: a body the front server
  // cannot read at all (nested past what it parses) is a file PenguinSlicer cannot read
  if (preview && report.code === 'front.bad_request') return { what: HISTORY_FILE_NOT_CONFIGURATION(fileName), todo: null, details: report.detail || null };
  if (report.code === 'front.configuration_file_invalid') {
    const where = report.where ?? {};
    if (where.why === 'value') return { what: FILE_VALUE_REFUSED(fileName), todo: typeof where.problem === 'string' ? where.problem : null, details: null };
    return { what: HISTORY_FILE_NOT_CONFIGURATION(fileName), todo: null, details: report.detail || null };
  }
  if (report.code === 'front.configuration_invalid') return { what: SERVICE_WORDS.message, todo: SERVICE_WORDS.remedy, details: report.detail || null };
  return { what: report.message, todo: report.remedy, details: null };
}
