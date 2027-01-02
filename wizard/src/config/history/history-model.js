// The History's entries as the page shows them (the editing design's "The history"; its details'
// "The history"; contracts/wizard-front-server.md, "GET /api/configuration/history"): pure
// functions of the history's answer, so that what each entry says and offers is tested without the
// screen.
//
//   historyView(answer, {groupId, nowMs, offsetMin})
//       {empty, entries: [{entry, at, kind, by, head, lines, putBack, download: {name}}]}, newest
//       first as the answer gives them: `head` "Alex Chen · 4:32 pm" (the day before the time on
//       another day, a date alone for PenguinSlicer's entries), `lines` each line as its sentence,
//       `putBack` on every save's entry that kept its document but the newest save's (never on
//       PenguinSlicer's or a printer's), and Download on every entry
//   configurationFileName(groupId, at)
//       the name the front server gives the entry's file: penguinslicer-<group id>-<YYYY-MM-DD of
//       the entry, Pacific>.json, every character of the id but [A-Za-z0-9._-] a "-"
//   entryPath(entry), filePath(entry)
//       the routes of an entry's differences (for Put back) and of its file (for Download)
import { savedWhen } from '../saving.js';
import { LINE_SENTENCE } from '../../sentences/config-sentences.js';
import { HISTORY_WHO_WHEN } from '../../sentences/history-sentences.js';
import { named } from '../../with-claude.js';
import { dateWords, isDateAlone, momentOf, pacificDate } from './history-time.js';

export const HISTORY_PATH = '/api/configuration/history';
export const entryPath = (entry) => `${HISTORY_PATH}/${encodeURIComponent(entry)}`;
export const filePath = (entry) => `${entryPath(entry)}/file`;

export function configurationFileName(groupId, at) {
  return `penguinslicer-${String(groupId).replace(/[^A-Za-z0-9._-]/g, '-')}-${pacificDate(at)}.json`;
}

// "4:32 pm" today, "Tue Dec 15, 4:32 pm" on another day, "Mon Dec 14" for a date alone; null for a
// time the page cannot read.
export function entryWhen(at, nowMs, offsetMin) {
  if (isDateAlone(at)) return dateWords(at);
  const ms = momentOf(at);
  return ms === null ? null : savedWhen(ms, nowMs, offsetMin);
}

export function historyView(answer, { groupId, nowMs, offsetMin }) {
  const list = Array.isArray(answer && answer.entries) ? answer.entries : [];
  const newestSave = list.find((e) => e && e.kind === 'save');
  const entries = list.filter((e) => e && typeof e.entry === 'string').map((e) => {
    const by = e.by && typeof e.by.name === 'string' ? e.by.name : '';
    const who = by ? named(by, e.by) : '';
    return {
      entry: e.entry, at: e.at, kind: e.kind, by,
      head: ((when) => (when === null ? who : HISTORY_WHO_WHEN(who, when)))(entryWhen(e.at, nowMs, offsetMin)),
      lines: (Array.isArray(e.lines) ? e.lines : []).map((line) => LINE_SENTENCE(line, offsetMin)),
      putBack: e.kind === 'save' && e.has_document === true && e !== newestSave,
      download: { name: configurationFileName(groupId, e.at) },
    };
  });
  return { empty: entries.length === 0, entries };
}
