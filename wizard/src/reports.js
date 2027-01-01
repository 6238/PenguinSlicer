// The page's reports about itself (wizard/README-details.md, "What the wizard reports about
// itself"; contracts/wizard-front-server.md, "The page's reports about itself"): one module that
// holds the page to REPORTS_PER_MIN, sends each report once, and drops a report that cannot be
// sent or is refused (front.too_many_reports), never retrying it, so a report can never loop;
// but a loop guard's trip, which passes the limit and is sent again until taken (sendTrip).
// Two kinds: the failures in the browser, POST /api/reports/failure, and the drawing summaries,
// POST /api/reports/drawing, one for each use of the Layout view and of the Preview step; and the
// handler that reports every uncaught error and rejected promise as page_failed (watchUncaught).
// A loop guard's trip is the one report sent again until taken (sendTrip). The page's lines
// (printer_case_shown, the ending lines, source_chosen) go by POST /api/reports/failure too, and so
// do the help lines (screenHelpLine), on a budget and in a family of their own.
import { retryWaitS } from './retry.js';

export const REPORTS_PER_MIN = 4;

// The failures the contract lists.
const WHAT = new Set(['part_not_drawable', 'storage_refused', 'storage_cleared', 'drawing_context_lost', 'layout_failed', 'page_failed', 'loop_guard_tripped', 'printer_case_shown']);
// The page's lines for an ending (contracts/wizard-front-server.md, "The last print's ending and
// the printer's state", "The page's lines for an ending"), each with `ending_id` and
// `ended`.
const ENDING_LINES = new Set(['last_ending_badge_shown', 'last_ending_seen']);
const ENDING_ID = /^(?:j[0-9a-f]{8}|e[0-9a-f]{16})$/;
const ENDED = new Set(['done', 'failed', 'stopped']);
// The cases of a printer that cannot be connected to, the field `printer_case` of the line
// printer_case_shown (contracts/wizard-front-server.md, "The page's line when it shows a case").
const PRINTER_CASES = new Set([
  'connector_offline', 'access_code_rejected', 'connected_no_status', 'connector_computer_moved', 'other_device',
  'blocked_on_computer', 'printer_not_accepting', 'no_answer', 'not_known',
  // the tenth, of several printers: a printer connector of before PenguinSlicer's update
  'connector_needs_restart',
  // the two of a Prusa
  'connector_lacks_kind', 'prusalink_without_printer',
]);
// The page's line when a user picks a filament source other than the preselected one
// (contracts/wizard-front-server.md, "The page's line when a user picks another filament source"):
// a place is `{"kind": "external"}` or `{"kind": "ams", "unit": <int>, "slot": <int>}`, and the
// slice job's id is of the front server's form.
const SOURCE_CHOSEN = 'source_chosen';
const SLICE_ID = /^[A-Za-z0-9_-]{1,64}$/;
const isPlace = (p) => p !== null && typeof p === 'object' && !Array.isArray(p) && (
  (p.kind === 'external' && Object.keys(p).length === 1)
  || (p.kind === 'ams' && Number.isInteger(p.unit) && Number.isInteger(p.slot) && Object.keys(p).length === 3));
const placeOf = (p) => (p.kind === 'external' ? { kind: 'external' } : { kind: 'ams', unit: p.unit, slot: p.slot });
// The page's lines of several printers (contracts/wizard-front-server.md, "The page's lines"),
// each with its own fields: a printer or printer type chosen, the catalog's lost names shown, and
// a printer for which no printer type and nozzle can be sliced. None carries a printer's serial
// number, IP address or access code, or a part's name: only these fields are sent.
const PAGE_LINES = {
  printer_chosen: ['where', 'from', 'to', 'nozzle', 'fitted', 'outcome', 'slice'],
  catalog_lost_shown: ['lost'],
  printer_type_none: ['printer', 'model', 'diameter_mm', 'flow', 'reason'],
  // stage 3 (contracts/wizard-front-server.md, "The page's line when a file is chosen …"): how a press of Put back
  // from a file ended, the file's size and whether the page could read it; never its name or text
  config_file_chosen: ['chooser', 'file_bytes', 'file_read'],
  // the History's Download pressed ("The page's line when a History entry's file is downloaded"):
  // the entry's id, nothing of the file
  config_history_downloaded: ['entry'],
  // a camera picture that arrived and could not be shown (contracts/wizard-front-server.md, "The
  // page's line when a camera picture cannot be shown"): its id and why, nothing of the picture
  camera_picture_not_shown: ['printer', 'picture', 'reason'],
  // files chosen for the import from Bambu Studio or Orca Slicer, read ("The page's line when presets
  // are read"): counts and names of settings, nothing else of a file
  slicer_presets_read: [
    'file_kinds', 'file_faults', 'program', 'program_version', 'presets', 'offered', 'refused', 'not_taken', 'not_taken_unknown',
  ],
};
// The help lines (the documentation's details, "The help lines"; contracts/wizard-front-server.md,
// "The user documentation"): each with its own fields, of the forms the contract gives
// (a help id of lower-case letters, digits and hyphens up to 40 characters; a page id up to 64).
// They have their own budget, held apart from take(), and their own family, so that a help line
// never costs a failure report or a printer line its place.
export const SCREEN_HELP_LINES_PER_MIN = 4;
const HELP_ID = /^[a-z0-9-]{1,40}$/;
const DOCS_PAGE = /^[a-z0-9-]{1,64}$/;
const SCREEN_HELP_LINES = {
  screen_help_opened: (f) => (typeof f.in_onshape === 'boolean' ? { in_onshape: f.in_onshape } : null),
  screen_help_link_followed: (f) => (typeof f.docs_page === 'string' && DOCS_PAGE.test(f.docs_page) ? { docs_page: f.docs_page } : null),
};
const BROWSER_CHARS = 40;
const CARD_CHARS = 120;
const DETAIL_CHARS = 1000;

const text = (v, n) => String(v).slice(0, n);
const finite = (v) => typeof v === 'number' && Number.isFinite(v);
const tenth = (v) => Math.round(v * 10) / 10;

// createReports({api, clock, page, step, environment, signedIn}):
//   page         the page's random id, made when it loads
//   step()       the step the user is on, in the contract's words (parts, settings, advanced,
//                layout, preview, send or none)
//   environment  what the browser gives (environment.js, browserEnvironment): browser,
//                browser_version, software_3d(); for the drawing summaries also os,
//                graphics_card(), processors, memory_gb, pixel_ratio(), panel_width_px(), in_onshape
//   signedIn()   whether the page is signed in; a page that is not drops its reports
//   failure(what, {part_sha256, detail}) resolves to true when the report was taken, false
//     when it was dropped (over the limit, refused or not sent). A report never holds a part's
//     name, bytes or geometry, or anything from the storage: its caller names a part by its hash.
//   drawing(summary) sends one drawing summary: `summary` is the view's own figures ({view,
//     fps_typical, fps_worst, longest_hold_ms, instances}, and for the Preview step first_layer_ms,
//     sliced_file_bytes, sliced_file_lines), to which the machine's are added; only the contract's
//     fields are sent, so no part name ever is. A use of the view without a figure the contract
//     requires (no frame drawn while moving, no first layer drawn) is not sent: false.
export function createReports({ api, clock, page, step, environment, signedIn = () => true }) {
  const sentAt = [];

  // Whether the limit lets one more report go now; it is then counted.
  function take() {
    const now = clock.now();
    while (sentAt.length && now - sentAt[0] >= 60_000) sentAt.shift();
    if (sentAt.length >= REPORTS_PER_MIN) return false;
    sentAt.push(now);
    return true;
  }

  async function send(path, body) {
    const answer = await api.post(path, { json: body, once: true });
    return answer.ok === true;
  }

  // A loop guard's trip (one a kind, so few) passes the limit a minute, goes past the guard
  // (`unguarded`), which could otherwise have stopped the reports' own path, and is sent again on
  // the retry policy's waits until it is taken, for as long as the page lives, so that a deploy's
  // gap does not lose it (at most once a minute once the waits reach their ceiling).
  async function sendTrip(path, body) {
    for (let index = 0; ; index += 1) {
      const answer = await api.post(path, { json: body, once: true, unguarded: true });
      if (answer.ok === true) return true;
      await new Promise((resolve) => { clock.after(retryWaitS(index, Math.random) * 1000, resolve); });
    }
  }

  // the cases already reported by this page load
  const casesShown = new Set();
  // the ending lines already sent by this page load, by line and ending; and whether the front
  // server refused one (a front server of before the last ending answers 400): none is sent again
  const endingLinesSent = new Set();
  let endingLinesRefused = false;
  // whether the front server refused a source_chosen (a front server of before it answers 400)
  let sourceChosenRefused = false;
  // whether the front server refused a page line of several printers (one of before them answers
  // 400), and whether it refused config_file_chosen (one of stage 2 answers 400) or
  // config_history_downloaded (one of before it): each ends its own
  const refusedLines = new Set();
  const groupOf = (what) => {
    if (what in SCREEN_HELP_LINES) return 'screen help';
    return ['config_file_chosen', 'config_history_downloaded', 'camera_picture_not_shown', 'slicer_presets_read'].includes(what) ? what : 'several printers';
  };
  // the help lines' own budget: the moments of those sent in the last minute
  const helpSentAt = [];
  function takeHelp() {
    const now = clock.now();
    while (helpSentAt.length && now - helpSentAt[0] >= 60_000) helpSentAt.shift();
    if (helpSentAt.length >= SCREEN_HELP_LINES_PER_MIN) return false;
    helpSentAt.push(now);
    return true;
  }

  // Waits until the limit a minute lets one more report go, and counts it; false when `stop()`
  // says the report is no longer to be sent.
  async function waitForLimit(stop) {
    while (!stop() && !take()) {
      await new Promise((resolve) => { clock.after(Math.max(0, sentAt[0] + 60_000 - clock.now()), resolve); });
    }
    return !stop();
  }
  const headOf = (what) => ({
    page, what, step: step(),
    browser: text(environment.browser, BROWSER_CHARS),
    browser_version: text(environment.browser_version, BROWSER_CHARS),
    software_3d: Boolean(environment.software_3d()),
  });

  const self = {
    async failure(what, { part_sha256: sha256, detail, printer_case: printerCase } = {}) {
      if (!WHAT.has(what)) throw new Error(`${JSON.stringify(what)} is not a failure the contract lists`);
      if (what === 'printer_case_shown' && !PRINTER_CASES.has(printerCase)) throw new Error(`${JSON.stringify(printerCase)} is not a case`);
      const trip = what === 'loop_guard_tripped';
      if (!signedIn() || (!trip && !take())) return false;
      const body = {
        page, what, step: step(),
        browser: text(environment.browser, BROWSER_CHARS),
        browser_version: text(environment.browser_version, BROWSER_CHARS),
        software_3d: Boolean(environment.software_3d()),
      };
      if (what === 'printer_case_shown') body.printer_case = printerCase;
      if (sha256) body.part_sha256 = sha256;
      if (detail !== undefined) body.detail = text(detail, DETAIL_CHARS);
      return trip ? sendTrip('/api/reports/failure', body) : send('/api/reports/failure', body);
    },

    // caseShown(name): the page shows the text of the case `name` (in the printer details or on the
    // Send step): printer_case_shown, once a page load for each case, whatever became of the first.
    caseShown(name) {
      if (!PRINTER_CASES.has(name) || casesShown.has(name)) return;
      casesShown.add(name);
      self.failure('printer_case_shown', { printer_case: name }).catch(() => {});
    },

    // endingLine(what, {ending_id, ended}): last_ending_badge_shown or last_ending_seen, once a page
    // load for each ending, and never again once one was not taken; within the
    // reports a minute, as every report, a line over it held until the limit lets it go. Resolves
    // to whether it was taken. An id or an ending the
    // contract does not allow is never sent.
    async endingLine(what, { ending_id: id, ended } = {}) {
      if (!ENDING_LINES.has(what)) throw new Error(`${JSON.stringify(what)} is not an ending line`);
      const key = `${what} ${id}`;
      if (endingLinesRefused || endingLinesSent.has(key) || typeof id !== 'string' || !ENDING_ID.test(id) || !ENDED.has(ended)) return false;
      endingLinesSent.add(key);
      // (over the reports a minute, the line waits for the limit to let it go rather than being
      // lost: it is the log's count of badges shown and endings seen, and comes at most twice an
      // ending)
      if (!await waitForLimit(() => !signedIn() || endingLinesRefused)) return false;
      const body = { ...headOf(what), ending_id: id, ended };
      // (a report is sent once: the page cannot tell a refusal from a lost answer, so either ends
      // the lines for this page load)
      if (await send('/api/reports/failure', body)) return true;
      endingLinesRefused = true;
      return false;
    },

    // sourceChosen({preselected, picked, slice}): source_chosen, the user's pick on the Send step of
    // a filament source other than the one preselected for the sliced plate `slice` (sending.js says
    // when). `preselected` is the place shown as preselected, or null; `picked` the place picked.
    // Within the reports a minute, a line over it held until the limit lets it go, as the ending
    // lines are: it is the log's only word of a user's choice. Sent once; once one is not taken
    // (refused by a front server of before it, or lost) none is sent again this page load. A place
    // or an id the contract does not allow is never sent. Resolves to whether it was taken.
    async sourceChosen({ preselected, picked, slice } = {}) {
      if (sourceChosenRefused || !(preselected === null || isPlace(preselected)) || !isPlace(picked)
        || typeof slice !== 'string' || !SLICE_ID.test(slice)) return false;
      if (!await waitForLimit(() => !signedIn() || sourceChosenRefused)) return false;
      const body = { ...headOf(SOURCE_CHOSEN), preselected: preselected && placeOf(preselected), picked: placeOf(picked), slice };
      // (as the ending lines: the page cannot tell a refusal from a lost answer, so either ends
      // the lines for this page load)
      if (await send('/api/reports/failure', body)) return true;
      sourceChosenRefused = true;
      return false;
    },

    // pageLine(what, fields): printer_chosen, catalog_lost_shown, printer_type_none or (stage 3)
    // config_file_chosen and config_history_downloaded, with the contract's fields of `what` taken from `fields` and nothing else
    // (its callers say when: once a change, a page load and Onshape group, a printer, nozzle and
    // reason, or a press of Put back from a file). As source_chosen: within the reports a minute, a
    // line over it waiting for the limit; once one is not taken none of its kind (the lines of
    // several printers, or config_file_chosen) is sent again this page load. Resolves to whether it
    // was taken.
    async pageLine(what, fields = {}) {
      const names = PAGE_LINES[what];
      if (!names) throw new Error(`${JSON.stringify(what)} is not a page line the contract lists`);
      const kind = groupOf(what);
      if (refusedLines.has(kind)) return false;
      if (!await waitForLimit(() => !signedIn() || refusedLines.has(kind))) return false;
      const body = { ...headOf(what) };
      for (const name of names) body[name] = fields[name] ?? null;
      if (await send('/api/reports/failure', body)) return true;
      refusedLines.add(kind);
      return false;
    },

    // screenHelpLine(what, fields): screen_help_opened ({help, in_onshape}) or
    // screen_help_link_followed ({help, docs_page}), with those fields and nothing else. Its caller
    // (help/screen-help-overlay.js) sends each at most once per help id per page load. Within
    // SCREEN_HELP_LINES_PER_MIN, apart from the reports a minute: a line over it is dropped, never
    // waited for. Once one is not taken (refused by a front server of before them, or lost), no help
    // line is sent again this page load; the other families go on. Resolves to whether it was taken.
    async screenHelpLine(what, fields = {}) {
      const rest = SCREEN_HELP_LINES[what];
      if (!rest) throw new Error(`${JSON.stringify(what)} is not a help line the contract lists`);
      const kind = groupOf(what);
      const own = typeof fields.help === 'string' && HELP_ID.test(fields.help) ? rest(fields) : null;
      if (!own || refusedLines.has(kind) || !signedIn() || !takeHelp()) return false;
      const body = { ...headOf(what), help: fields.help, ...own };
      if (await send('/api/reports/failure', body)) return true;
      refusedLines.add(kind);
      return false;
    },

    async drawing(summary) {
      const preview = summary.view === 'preview';
      if (summary.view !== 'layout' && !preview) throw new Error(`${JSON.stringify(summary.view)} is not a view the contract lists`);
      const figures = ['fps_typical', 'fps_worst', 'longest_hold_ms', 'instances', ...(preview ? ['first_layer_ms', 'sliced_file_bytes', 'sliced_file_lines'] : [])];
      if (!figures.every((name) => finite(summary[name])) || !signedIn()) return false;
      if (!take()) return false;
      const body = {
        page, view: summary.view, fps_typical: tenth(summary.fps_typical), fps_worst: tenth(summary.fps_worst),
      };
      if (preview) body.first_layer_ms = Math.round(summary.first_layer_ms);
      body.longest_hold_ms = Math.round(summary.longest_hold_ms);
      body.instances = summary.instances;
      if (preview) { body.sliced_file_bytes = summary.sliced_file_bytes; body.sliced_file_lines = summary.sliced_file_lines; }
      body.browser = text(environment.browser, BROWSER_CHARS);
      body.browser_version = text(environment.browser_version, BROWSER_CHARS);
      body.os = text(environment.os, BROWSER_CHARS);
      body.drawing = environment.software_3d() ? 'software' : 'graphics_card';
      const card = environment.graphics_card();
      if (typeof card === 'string' && card) body.graphics_card = text(card, CARD_CHARS);
      if (finite(environment.processors)) body.processors = environment.processors;
      if (finite(environment.memory_gb)) body.memory_gb = environment.memory_gb;
      body.panel_width_px = Math.round(environment.panel_width_px());
      body.pixel_ratio = environment.pixel_ratio();
      body.in_onshape = Boolean(environment.in_onshape);
      return send('/api/reports/drawing', body);
    },
  };
  return self;
}

// Where an error arose, as the page's own files name it: the path of its file, without the
// address of the front server, which every line of the log already knows.
function where(filename, line, column) {
  if (!filename) return '';
  let path = String(filename);
  try { path = new URL(path).pathname; } catch { /* not an address: kept as it is */ }
  return ` at ${path}${line ? `:${line}` : ''}${column ? `:${column}` : ''}`;
}

function described(value) {
  if (value && typeof value === 'object' && typeof value.message === 'string') {
    const name = typeof value.name === 'string' && value.name ? value.name : 'Error';
    const stack = typeof value.stack === 'string' ? `\n${value.stack.split('\n').slice(1, 4).join('\n')}` : '';
    return `${name}: ${value.message}${stack}`;
  }
  return String(value);
}

// watchUncaught(target, reports): every error the page's code did not catch and every rejected
// promise nobody handled, on `target` (the window), reported as page_failed: the error's message
// and where in the page's code it arose. The limit of the reports module holds a storm of them to
// a few a minute, and a report that fails is never itself reported.
export function watchUncaught(target, reports) {
  const tell = (detail) => { reports.failure('page_failed', { detail }).catch(() => {}); };
  target.addEventListener('error', (event) => {
    const error = event && event.error;
    const head = error && typeof error.message === 'string'
      ? `${error.name || 'Error'}: ${error.message}` : String(event && event.message);
    tell(`uncaught: ${head}${where(event && event.filename, event && event.lineno, event && event.colno)}`);
  });
  target.addEventListener('unhandledrejection', (event) => {
    tell(`unhandled rejection: ${described(event && event.reason)}`);
  });
}
