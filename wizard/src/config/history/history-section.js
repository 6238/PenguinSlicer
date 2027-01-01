// The section History (the editing design's "The history", its details' "The history"; unit 3W4):
// Put back from a file at the top, then the entries newest first, each with "who · when", Download,
// Put back on every save's entry but the newest, and its lines as sentences; "No changes yet." with
// no entry. Registered by src/config/stage-3.js after Add a filament, set apart by a line.
//
// createHistorySection(deps) gives the section {id: 'history', label: 'History', apart: true,
// first: 'entries', screens: {entries}}. It takes from deps (src/config/filaments/filament-sections.js
// says each): clock, pageLine, saveFile, doc, reloadConfiguration, and the page's store, for whether
// the configuration shown is the one in use; and, for tests, offsetMin (minutes behind UTC; the
// browser's own unless given) and newSaveId. Its requests and the configuration shown come from the
// host's api and store (../view.js).
//
// What it does, screen by screen:
// - Download: the browser saves GET /api/configuration/history/<entry>/file through a plain link
//   naming the configuration in its query (deps.saveFile, the sliced file's download seam), and the
//   entry shows "Saved <name> to this computer.", the name the front server gives the file.
// - Put back: the entry's differences (GET …/<entry>) and its file's default_version (GET …/file:
//   the history's list does not carry it) are read, then the question is asked in place under the
//   entry, with "PenguinSlicer's own changes since then stay." when the built-in default moved since
//   that save. Put back sends PUT /api/configuration with those differences, `based_on` the
//   revision last read, a new save id (sent unchanged with every try) and `put_back`.
// - Put back from a file: the browser's file chooser (a hidden file input); the file read and held
//   to its form by history-file.js; its differences sent to POST /api/configuration/file-preview;
//   the question from the answer and the file's own record, with Put back or Replace; then PUT with
//   `from_file`. Each press writes the page line config_file_chosen once when it ends: a file came
//   back, the chooser's cancel event, or the press was left with neither (the button pressed again,
//   or the History left), never with the file's name or contents.
// - After a save: the green message in the history's words at the top (host.tell), the page told
//   at once when it is of the configuration in use (deps.reloadConfiguration({ownSave: true})), the
//   configuration and the history read
//   again. A 409 reads the configuration again and asks the question again under "<name> saved a
//   change at <time>, after you opened the History.". Every other refusal is shown where it was
//   asked, in its words.
//
// The History saves with its own request, since the area's one save (configuration.save) sends no
// `put_back` or `from_file`; after each save, and after a 409, it has the area read the
// configuration again (configuration.reload), so the next save of any section is based on it.
import { el, message } from '../../panel/telling.js';
import { SERVICE_WORDS } from '../../service-words.js';
import { FORM_CANCEL, FORM_SAVING, LINE_SENTENCE } from '../../sentences/config-sentences.js';
import {
  HISTORY_DOWNLOAD, HISTORY_FILE_NOT_CONFIGURATION, HISTORY_FILE_UNREADABLE, HISTORY_FILE_UNREADABLE_TODO, HISTORY_FROM_FILE, HISTORY_LABEL, HISTORY_NONE,
  HISTORY_PUT_BACK, HISTORY_PUT_BACK_QUESTION, HISTORY_SAVED_AFTER_OPENED, HISTORY_SAVED_AFTER_OPENED_UNKNOWN, HISTORY_SAVED_FILE, PUT_BACK_DEFAULT_MOVED,
} from '../../sentences/history-sentences.js';
import { createConfigSaving, makeSaveId, savedWhen } from '../saving.js';
import { HISTORY_SCREENS, STAGE_3_SECTIONS } from '../sections.js';
import { fileNameOf, fileQuestion, fileRefusal, fromFileOf, previewOf, readChosenFile } from './history-file.js';
import { HISTORY_PATH, entryPath, entryWhen, filePath, historyView } from './history-model.js';

const SAVE_PATH = '/api/configuration';
const PREVIEW_PATH = '/api/configuration/file-preview';

export function createHistorySection(deps = {}) {
  const { clock, pageLine = () => {}, saveFile = () => {}, reloadConfiguration = () => {}, offsetMin, newSaveId = makeSaveId } = deps;
  const saving = createConfigSaving({ api: deps.api, clock, offsetMin });

  function entries(host) {
    const { api = deps.api, store = deps.store } = host.context;
    const doc = deps.doc ?? host.body().ownerDocument;
    const group = store.get().group;      // the id of the configuration shown
    let read = host.context.configuration.current();
    let answer = null;          // the history's answer, once read
    let fault = null;           // the report of a history read that failed
    let notice = null;          // what is open: {kind: 'downloaded' | 'put_back' | 'file' | 'file_refused', ...}
    let press = null;           // a press of Put back from a file whose end is not yet heard
    let left = false;

    host.title(HISTORY_LABEL, null);
    const body = host.body();
    const input = doc.createElement('input');
    input.type = 'file';
    input.accept = '.json,application/json';
    input.hidden = true;
    input.id = 'cfg-file-input';
    const opener = el('button', 'cfg-b', HISTORY_FROM_FILE);
    opener.type = 'button';
    opener.id = 'cfg-file-open';
    const top = el('div', 'cfg-file-top');
    top.append(input, opener);
    const fileBox = el('div', 'cfg-file-box');
    const list = el('div', 'cfg-history-place');
    body.replaceChildren(top, fileBox, list);

    const button = (label, className, onClick) => {
      const b = el('button', className, label);
      b.type = 'button';
      b.addEventListener('click', onClick);
      return b;
    };
    const now = () => clock.now();

    // ---- the page line of a press, written once when the press ends
    function endPress(chooser, fileBytes = null, fileRead = null) {
      if (!press) return;
      press = null;
      pageLine('config_file_chosen', { chooser, file_bytes: fileBytes, file_read: fileRead });
    }

    // ---- drawing
    function draw() {
      if (left) return;
      drawFileBox();
      list.replaceChildren();
      if (fault) { list.append(message({ kind: 'error', what: fault.message, todo: fault.remedy })); return; }
      if (!answer) return;
      const view = historyView(answer, { groupId: group, nowMs: now(), offsetMin });
      if (view.empty) { list.append(el('p', 'cfg-empty', HISTORY_NONE)); return; }
      const ul = el('ul', 'cfg-history');
      for (const entry of view.entries) ul.append(entryItem(entry));
      list.append(ul);
    }

    function entryItem(entry) {
      const li = el('li', 'cfg-entry');
      li.dataset.entry = entry.entry;
      const head = el('div', 'cfg-e-head');
      head.append(el('span', 'cfg-e-when', entry.head));
      const acts = el('span', 'cfg-e-acts');
      const asking = notice && notice.kind === 'put_back' && notice.entry.entry === entry.entry ? notice : null;
      if (entry.putBack) {
        const b = button(HISTORY_PUT_BACK, 'cfg-lk', () => askPutBack(entry));
        b.dataset.act = 'put-back';
        b.disabled = Boolean(asking);
        acts.append(b);
      }
      const download = button(HISTORY_DOWNLOAD, 'cfg-lk', () => downloadEntry(entry));
      download.dataset.act = 'download';
      acts.append(download);
      head.append(acts);
      li.append(head);
      for (const line of entry.lines) li.append(el('div', 'cfg-e-line', line));
      if (notice && notice.kind === 'downloaded' && notice.entry === entry.entry) li.append(el('p', 'cfg-note cfg-saved', HISTORY_SAVED_FILE(notice.name)));
      if (asking) li.append(putBackBox(asking));
      return li;
    }

    function putBackBox(asking) {
      const box = el('div', 'cfg-confirm cfg-put-back');
      if (asking.failure) {
        box.append(message({ kind: 'error', what: asking.failure.what, todo: asking.failure.todo, details: asking.failure.details ?? undefined }));
        return box;
      }
      if (asking.conflict) box.append(message({ kind: 'warn', what: asking.conflict }));
      if (!asking.differences) return box;
      const when = entryWhen(asking.entry.at, now(), offsetMin);
      const question = HISTORY_PUT_BACK_QUESTION(asking.entry.by, when) + (asking.moved ? ` ${PUT_BACK_DEFAULT_MOVED}` : '');
      box.append(el('p', null, question));
      box.append(answers(asking, HISTORY_PUT_BACK, () => putBack(asking)));
      return box;
    }

    // Put back (or Replace) and Cancel, the first reading "Saving…" while it sends
    function answers(open, label, onYes) {
      const acts = el('div', 'cfg-foot');
      const yes = button(open.busy ? FORM_SAVING : label, 'cfg-b danger', onYes);
      yes.dataset.act = 'yes';
      yes.disabled = Boolean(open.busy);
      const no = button(FORM_CANCEL, 'cfg-b', () => { if (notice === open) { notice = null; draw(); } });
      no.dataset.act = 'no';
      no.disabled = Boolean(open.busy);
      acts.append(yes, no);
      return acts;
    }

    function drawFileBox() {
      fileBox.replaceChildren();
      fileBox.hidden = true;
      if (!notice) return;
      if (notice.kind === 'file_refused') {
        fileBox.hidden = false;
        fileBox.append(message({ kind: 'error', what: notice.what, todo: notice.todo ?? undefined, details: notice.details ?? undefined }));
        return;
      }
      if (notice.kind !== 'file' || !notice.question) return;
      fileBox.hidden = false;
      const box = el('div', 'cfg-confirm cfg-fromfile');
      if (notice.conflict) box.append(message({ kind: 'warn', what: notice.conflict }));
      for (const text of notice.question.texts) box.append(el('p', null, text));
      const open = notice;
      box.append(answers(open, open.question.button, () => saveFromFile(open)));
      fileBox.append(box);
    }

    // ---- reading
    async function readHistory() {
      const got = await api.get(HISTORY_PATH, { group });
      if (left) return;
      if (got.ok) { answer = got.body; fault = null; } else if (!got.stopped) { fault = got.report; }
      draw();
    }

    // the area's own read taken again with it (configuration.reload), so a save in another section
    // after a Put back is based on the Put back
    async function readConfiguration() {
      const areaRead = host.context.configuration;
      const got = typeof areaRead.reload === 'function' ? await areaRead.reload() : await saving.read(group);
      if (got.ok) read = got.read;
      return got.ok;
    }

    // "<name> saved a change at <time>, after you opened the History.", from the newer read's `saved`
    function savedAfter() {
      const saved = read && read.differences && read.differences.saved;
      const who = saved && saved.by && typeof saved.by.name === 'string' && saved.by.name ? saved.by.name : null;
      const atMs = saved && typeof saved.at === 'string' ? Date.parse(saved.at) : NaN;
      if (who === null || !Number.isFinite(atMs)) return HISTORY_SAVED_AFTER_OPENED_UNKNOWN(read ? read.name : '');
      return HISTORY_SAVED_AFTER_OPENED(who, savedWhen(atMs, now(), offsetMin));
    }

    // ---- Download
    function downloadEntry(entry) {
      saveFile(api.link(filePath(entry.entry)), entry.download.name);
      // the page's line of the press (the front server writes none for the file it serves), so the
      // first use inside Onshape's panel shows a Download was pressed
      pageLine('config_history_downloaded', { entry: entry.entry });
      notice = { kind: 'downloaded', entry: entry.entry, name: entry.download.name };
      draw();
    }

    // ---- Put back
    async function askPutBack(entry) {
      const asking = { kind: 'put_back', entry, differences: null, moved: false, conflict: null, failure: null, busy: false };
      notice = asking;
      draw();
      const [got, file] = await Promise.all([api.get(entryPath(entry.entry), { group }), api.get(filePath(entry.entry), { group })]);
      if (left || notice !== asking) return;
      if (!got.ok) {
        if (!got.stopped) asking.failure = { what: got.report.message, todo: got.report.remedy };
      } else {
        asking.differences = got.body.differences;
        asking.moved = Boolean(file.ok && file.body && read && file.body.default_version !== read.default_version);
      }
      draw();
    }

    async function putBack(asking) {
      if (asking.busy) return;
      // (an entry whose time the page cannot read gives the line no value: "…after an earlier save.")
      const readable = entryWhen(asking.entry.at, now(), offsetMin) !== null;
      const line = { what: 'put_back', how: 'changed', name: read ? read.name : '', ...(readable ? { value: asking.entry.at } : {}) };
      await save(asking, { differences: asking.differences, put_back: asking.entry.entry }, line, (report) => saveFailure(report));
    }

    // ---- Put back from a file
    function choose() {
      // a press not yet answered ends here: neither a file nor a cancel was heard
      endPress('no_answer');
      press = { at: now() };
      input.value = '';
      input.click();
    }

    async function chosen() {
      const file = input.files && input.files[0];
      if (!file) { endPress('cancelled'); return; }
      const ended = press;
      const name = fileNameOf(file.name);
      const got = await readChosenFile(file);
      if (ended && press === ended) endPress('file', got.fileBytes, got.fileRead);
      if (left) return;
      if (got.fileRead === 'unreadable') {
        notice = { kind: 'file_refused', what: HISTORY_FILE_UNREADABLE(name), todo: HISTORY_FILE_UNREADABLE_TODO };
        draw();
        return;
      }
      if (got.fileRead !== 'configuration') {
        notice = { kind: 'file_refused', what: HISTORY_FILE_NOT_CONFIGURATION(name) };
        draw();
        return;
      }
      const open = { kind: 'file', file: got.file, fileName: name, question: null, conflict: null, busy: false };
      notice = open;
      draw();
      const preview = await api.post(PREVIEW_PATH, { json: previewOf(got.file), group });
      if (left || notice !== open) return;
      if (!preview.ok) {
        if (!preview.stopped) notice = { kind: 'file_refused', ...fileRefusal(preview.report, name, { preview: true }) };
      } else {
        open.question = fileQuestion({ file: got.file, fileName: name, preview: preview.body, groupId: group, groupName: read ? read.name : '', offsetMin });
      }
      draw();
    }

    async function saveFromFile(open) {
      if (open.busy) return;
      const fromFile = fromFileOf(open.file, open.fileName);
      const line = open.question.replace
        ? { what: 'replaced_from_file', how: 'changed', value: fromFile.group_name, file_name: fromFile.file_name }
        : { what: 'put_back_file', how: 'changed', file_name: fromFile.file_name };
      await save(open, { differences: open.file.differences, from_file: fromFile }, line, (report) => {
        notice = { kind: 'file_refused', ...fileRefusal(report, open.fileName) };
      });
    }

    // ---- the one save of Put back and Put back from a file: a new save id for the press, sent
    // unchanged with every try by the module that makes every request
    // (left while it is being answered, the screen is kept by the area until then, and after it while
    // it has a question or a refusal to show: configuration.hold)
    async function save(...press) {
      const { hold } = host.context.configuration;
      if (typeof hold !== 'function') { await send(...press); return; }
      await hold(async () => { await send(...press); return refusalOf(notice); });
    }
    // what the notice says was refused, in the area's shape; true for a question still open
    const refusalOf = (shown) => {
      if (!shown) return false;
      if (shown.conflict) return { kind: 'warn', what: shown.conflict, todo: null };
      const { what, todo } = shown.failure ?? shown;
      return what ? { what, todo } : true;
    };
    async function send(open, fields, line, refused) {
      open.busy = true;
      open.conflict = null;
      draw();
      const got = await api.put(SAVE_PATH, { json: { ...fields, based_on: read ? read.revision ?? null : null, save: newSaveId() }, group });
      if (left || notice !== open) return;
      open.busy = false;
      if (got.ok) {
        notice = null;
        host.tell({ kind: 'ok', text: LINE_SENTENCE(line, offsetMin) });
        if (deps.store.get().group === group) reloadConfiguration({ ownSave: true });
        await readConfiguration();
        if (left) return;
        await readHistory();
        return;
      }
      if (got.stopped) { draw(); return; }
      if (got.status === 409 && got.report.code === 'front.configuration_changed') {
        await readConfiguration();
        if (left || notice !== open) return;
        open.conflict = savedAfter();
        await readHistory();
        return;
      }
      refused(got.report);
      draw();
    }

    function saveFailure(report) {
      if (!notice || notice.kind !== 'put_back') return;
      notice.failure = report.code === 'front.configuration_invalid'
        ? { what: SERVICE_WORDS.message, todo: SERVICE_WORDS.remedy, details: report.detail || null }
        : { what: report.message, todo: report.remedy, details: null };
    }

    opener.addEventListener('click', choose);
    input.addEventListener('change', () => { chosen(); });
    input.addEventListener('cancel', () => endPress('cancelled'));
    draw();
    readHistory();
    return {
      close() {
        endPress('no_answer');
        left = true;
      },
    };
  }

  return {
    id: STAGE_3_SECTIONS.history,
    label: HISTORY_LABEL,
    apart: true,
    first: HISTORY_SCREENS.entries,
    screens: { [HISTORY_SCREENS.entries]: entries },
  };
}
