// Put back (the editing design's "The history"), apart from its drawing: an entry of the history read,
// saved over the configuration as last read, and a conflict during it. history-section.js draws it,
// and the plate engine's put_back_configuration does the same.
//
//   readEntry({api, entry, group, read})   the entry's differences, and whether the built-in default
//                                          moved since that save (its file's default_version: the
//                                          history's list does not carry it): {ok: true, differences,
//                                          moved} or {ok: false, stopped, report}
//   putBackFields(entry, differences)      what the save sends beside `based_on` and `save`
//   putBackLine({at, name}, {nowMs, offsetMin})   the history's line of it
//   sendSave({api, group, read, fields, newSaveId})   the one save of the history, which sends
//                                          `put_back` or `from_file`; a new save id for each call,
//                                          sent unchanged with every try
//   isConflict(answer)                     whether another user saved first
//   savedAfterWords(read, {nowMs, offsetMin})   "<name> saved a change at <time>, after you opened the
//                                          History.", from the newer read's `saved`
//   putBackFailure(report)                 what is said of any other refusal: {what, todo, details}
import { SERVICE_WORDS } from '../../service-words.js';
import { HISTORY_SAVED_AFTER_OPENED, HISTORY_SAVED_AFTER_OPENED_UNKNOWN } from '../../sentences/history-sentences.js';
import { savedWhen } from '../saving.js';
import { entryPath, entryWhen, filePath } from './history-model.js';

const SAVE_PATH = '/api/configuration';

export async function readEntry({ api, entry, group, read }) {
  const [got, file] = await Promise.all([api.get(entryPath(entry), { group }), api.get(filePath(entry), { group })]);
  if (!got.ok) return { ok: false, stopped: got.stopped === true, report: got.report };
  return { ok: true, differences: got.body.differences, moved: Boolean(file.ok && file.body && read && file.body.default_version !== read.default_version) };
}

export const putBackFields = (entry, differences) => ({ differences, put_back: entry });

// (an entry whose time the page cannot read gives the line no value: "…after an earlier save.")
export const putBackLine = ({ at, name }, { nowMs, offsetMin }) => ({
  what: 'put_back', how: 'changed', name, ...(entryWhen(at, nowMs, offsetMin) !== null ? { value: at } : {}),
});

export const sendSave = ({ api, group, read, fields, newSaveId }) => api.put(SAVE_PATH, { json: { ...fields, based_on: read ? read.revision ?? null : null, save: newSaveId() }, group });

export const isConflict = (answer) => answer.status === 409 && answer.report.code === 'front.configuration_changed';

export function savedAfterWords(read, { nowMs, offsetMin }) {
  const saved = read && read.differences && read.differences.saved;
  const who = saved && saved.by && typeof saved.by.name === 'string' && saved.by.name ? saved.by.name : null;
  const atMs = saved && typeof saved.at === 'string' ? Date.parse(saved.at) : NaN;
  if (who === null || !Number.isFinite(atMs)) return HISTORY_SAVED_AFTER_OPENED_UNKNOWN;
  return HISTORY_SAVED_AFTER_OPENED(who, savedWhen(atMs, nowMs, offsetMin));
}

export const putBackFailure = (report) => (report.code === 'front.configuration_invalid'
  ? { what: SERVICE_WORDS.message, todo: SERVICE_WORDS.remedy, details: report.detail || null }
  : { what: report.message, todo: report.remedy, details: null });
