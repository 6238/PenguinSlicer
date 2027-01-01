// Reading and saving the configuration from the configuration area (the editing design's "Saving"
// and "When another user saved first"; its details' "Reading and saving";
// contracts/wizard-front-server.md, "PUT /api/configuration, format 2").
//
// The area reads GET /api/configuration?shape=new for the Onshape group it was opened for, and
// every save edits the `differences` of that read directly, by id, through the screen's `apply`: the
// page never computes differences from a built-in default, which no route returns, so a built-in
// default that moved between the read and the save is never written. Each call of save() is one
// press of Save: it makes one save identifier (20 characters of [a-z0-9]) and the module that makes
// every request sends it unchanged with every try, retrying by the one retry policy (a lost answer,
// front.slice_unreachable and front.too_many_requests are its quiet retries).
//
// What a save gives, for the area to show:
//   {kind: 'saved', revision, name, repeated, message}  message: the green message, the history's
//                                                       line in words (LINE_SENTENCE)
//   {kind: 'conflict', conflict, read, what, todo, again}
//                                                       a 409: which of the three (conflictOf's
//                                                       kind), the newer read, the amber message and
//                                                       whether Save again is offered
//   {kind: 'failed', what, todo, details}               any other refusal: a 422 from a screen as a
//                                                       failure of the service, the front server's
//                                                       detail under Details; another in its own words
import { configurationNewProblem } from '../configuration.js';
import { SERVICE_WORDS } from '../service-words.js';
import { badAnswer } from '../sentences.js';
import { timeOfDay } from '../time-words.js';
import {
  CONFLICT_OTHER, CONFLICT_OTHER_TODO, CONFLICT_REMOVED, CONFLICT_REMOVED_ITEM_TODO, CONFLICT_REMOVED_SECTION_TODO,
  CONFLICT_SAME, CONFLICT_SAME_TODO, CONFLICT_UNKNOWN, LINE_SENTENCE,
} from '../sentences/config-sentences.js';

export const CONFIGURATION_PATH = '/api/configuration?shape=new';
const SAVE_PATH = '/api/configuration';
export const SAVE_ID_RE = /^[a-z0-9]{20}$/;
const ID_ALPHABET = 'abcdefghijklmnopqrstuvwxyz0123456789';

// A save identifier from a cryptographic generator: `bytes(n)` gives n random bytes.
export function makeSaveId(bytes = (n) => globalThis.crypto.getRandomValues(new Uint8Array(n))) {
  return Array.from(bytes(20), (b) => ID_ALPHABET[b % ID_ALPHABET.length]).join('');
}

const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

// When a save was made, as the area says it: "4:32 pm" on the day it is now, else
// "Tue Dec 15, 4:32 pm", at `offsetMin` minutes behind UTC (the browser's own unless given).
export function savedWhen(atMs, nowMs, offsetMin = new Date(atMs).getTimezoneOffset()) {
  const local = (ms) => new Date(ms - offsetMin * 60_000);
  const at = local(atMs);
  const now = local(nowMs);
  const clock = timeOfDay(atMs, offsetMin);
  const sameDay = at.getUTCFullYear() === now.getUTCFullYear() && at.getUTCMonth() === now.getUTCMonth() && at.getUTCDate() === now.getUTCDate();
  return sameDay ? clock : `${DAYS[at.getUTCDay()]} ${MONTHS[at.getUTCMonth()]} ${at.getUTCDate()}, ${clock}`;
}

// The amber message of a 409, from the newer read's `saved` and the item the screen edits:
// `item(configuration)` picks it out of a merged configuration (undefined when absent), compared
// in the read the screen worked from (`before`) and the newer one (`after`). `onItem` says whether
// the screen is an item or a task (the way back is the button at the top) or a section's own form.
export function conflictOf({ before, after, item, itemName, onItem, nowMs, offsetMin }) {
  let kind = 'other';
  if (typeof item === 'function') {
    const was = item(before.configuration);
    const now = item(after.configuration);
    if (was !== undefined && now === undefined) kind = 'removed';
    else if (JSON.stringify(was) !== JSON.stringify(now)) kind = 'same';
  }
  const saved = after.differences && after.differences.saved;
  const who = saved && saved.by && typeof saved.by.name === 'string' && saved.by.name ? saved.by.name : null;
  const atMs = saved && typeof saved.at === 'string' ? Date.parse(saved.at) : NaN;
  const when = Number.isFinite(atMs) ? savedWhen(atMs, nowMs, offsetMin) : null;
  const known = who !== null && when !== null;
  if (kind === 'removed') {
    return {
      kind, what: known ? CONFLICT_REMOVED(who, itemName, when) : CONFLICT_UNKNOWN,
      todo: onItem ? CONFLICT_REMOVED_ITEM_TODO : CONFLICT_REMOVED_SECTION_TODO, again: false,
    };
  }
  if (kind === 'same') {
    return { kind, what: known ? CONFLICT_SAME(who, itemName, when) : CONFLICT_UNKNOWN, todo: CONFLICT_SAME_TODO, again: true };
  }
  return { kind, what: known ? CONFLICT_OTHER(who, when) : CONFLICT_UNKNOWN, todo: CONFLICT_OTHER_TODO, again: true };
}

// createConfigSaving({api, clock, newSaveId, offsetMin}):
//   read(group)   resolves to {ok: true, read} (the answer of the shape=new read: configuration,
//                 differences, default_version, name, revision, unusable) or {ok: false, report}
//   save({group, read, apply, line, item, itemName, onItem, refused})
//                 one press of Save: `apply(differences, read)` gives the differences with the
//                 user's one change, made on a copy of read.differences (read: the answer it
//                 applies to, whose merged configuration an edit by id reads); `line` the history's line of that
//                 change, or a function of the read it applies to giving it; `item`, `itemName` and `onItem` for a 409's message (conflictOf);
//                 `refused(report)` a screen's own words, {what, todo}, for a refusal of what was
//                 added (front.configuration_invalid), or null for the service's.
export function createConfigSaving({ api, clock, newSaveId = makeSaveId, offsetMin }) {
  async function read(group) {
    const answer = await api.get(CONFIGURATION_PATH, { group });
    if (!answer.ok) return { ok: false, report: answer.report };
    const fault = configurationNewProblem(answer.body);
    if (fault !== null) {
      return { ok: false, report: { ...badAnswer(CONFIGURATION_PATH, answer.status, JSON.stringify(answer.body)), detail: `${CONFIGURATION_PATH}: ${fault}` } };
    }
    return { ok: true, read: answer.body };
  }

  async function save({ group, read: from, apply, line, item = null, itemName = null, onItem = true, refused = null }) {
    const base = from.differences ? structuredClone(from.differences) : { format: 2 };
    // (the read it applies to, second: an edit by id needs the merged configuration it changes,
    // the newer one at Save again; src/config/differences.js)
    const differences = apply(base, from);
    const answer = await api.put(SAVE_PATH, { json: { differences, based_on: from.revision ?? null, save: newSaveId() }, group });
    if (answer.ok) {
      const body = answer.body ?? {};
      // (a line made from the read it applied to names the item as that read had it: at Save again,
      // as the other user left it)
      const said = typeof line === 'function' ? line(from) : line;
      return { kind: 'saved', revision: body.revision ?? null, name: body.name ?? null, repeated: body.repeated === true, message: LINE_SENTENCE(said) };
    }
    const report = answer.report;
    if (answer.status === 409 && report.code === 'front.configuration_changed') {
      const again = await read(group);
      if (!again.ok) return failed(again.report);
      const now = clock.now();
      const message = conflictOf({ before: from, after: again.read, item, itemName, onItem, nowMs: now, offsetMin: offsetMin ?? new Date(now).getTimezoneOffset() });
      return { ...message, kind: 'conflict', conflict: message.kind, read: again.read };
    }
    if (report.code === 'front.configuration_invalid') {
      // every refusal a screen can cause is prevented on the screen, so one that still arrives is a
      // failure of PenguinSlicer's own; the import, whose values come from a file, names the preset
      const own = refused && refused(report);
      if (own) return { kind: 'failed', what: own.what, todo: own.todo, details: report.detail || null };
      return { kind: 'failed', what: SERVICE_WORDS.message, todo: SERVICE_WORDS.remedy, details: report.detail || null };
    }
    return failed(report);
  }

  const failed = (report) => ({ kind: 'failed', what: report.message, todo: report.remedy, details: null });

  return { read, save };
}
