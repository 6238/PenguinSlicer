// The fake front server: the transport seam's shape (src/seams/transport.js), answering in the
// contract's shapes (contracts/wizard-front-server.md), with its default answers taken whole
// from contracts/examples/, but for an upload, answered with the record of the bytes sent. A test sets, for each request in turn, whether it is answered,
// held, dropped, or answered without the front server's version, so that it puts the events in
// an exact order. Every request is recorded with its headers.
import { createHash } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { KeptConfiguration } from './configuration-kept.js';
import { FakePrinter, PRINTER_CODES } from './printer.js';
import { boxFile } from './stl.js';

export { PRINTER_CODES };
export const EXAMPLES = join(dirname(fileURLToPath(import.meta.url)), '..', '..', '..', 'contracts', 'examples');
export const VERSION = '20261127T221405Z-0000000';
// The version a front server of before answers with (`before`), sorting before VERSION.
export const BEFORE_VERSION = '20261120T090000Z-0000000';

export function example(name) {
  return JSON.parse(readFileSync(join(EXAMPLES, name), 'utf8'));
}

// An example of choosing a printer: the one still to be built while the front server's unit has not
// moved it, then the one built, at the same path, so that the move changes no test of the page.
export function choosingExample(name) {
  return example(existsSync(join(EXAMPLES, 'to-be-built', name)) ? `to-be-built/${name}` : name);
}

// An answer of a front server of before, whose example the contract no longer holds (the state
// `failed`, retired with the last print's ending), kept in tests/fakes/before/ so that the page's
// reading of an old front server stays tested.
export function ofBefore(name) {
  return JSON.parse(readFileSync(join(dirname(fileURLToPath(import.meta.url)), 'before', name), 'utf8'));
}

// The answers of tests/fakes/before/, by name, beside the contract's printer examples.
export const BEFORE = new Set(['printer-failed.json']);

// A printer example by its file name: the contract's (examples/wizard-front/), or for a name of
// BEFORE the answer of a front server of before.
export function printerExample(name) {
  return BEFORE.has(name) ? ofBefore(name) : example(`wizard-front/${name}`);
}

// The front server's own error reports, with each one's status and `retryable` as the
// contract's table "The front server's error reports" gives them.
export const FRONT_CODES = {
  'front.not_signed_in': [401, false],
  'front.sign_in_refused': [401, false],
  'front.sign_in_failed': [401, false],
  'front.sign_in_limited': [429, true],
  'front.sign_in_unavailable': [503, false],
  'front.onshape_unreachable': [503, true],
  'front.group_not_allowed': [403, false],
  'front.not_from_wizard': [403, false],
  'front.configuration_changed': [409, false],
  'front.configuration_invalid': [422, false],
  'front.slice_unknown': [404, false],
  'front.sliced_file_not_ready': [409, false],
  'front.sliced_file_expired': [410, false],
  'front.delivery_unknown': [404, false],
  'front.slice_unreachable': [503, true],
  'front.state_bucket_unreachable': [503, true],
  'front.too_many_requests': [429, true],
  'front.too_many_streams': [429, true],
  'front.too_many_reports': [429, false],
  'front.bad_request': [400, false],
  'front.no_such_request': [404, false],
  'front.unexpected': [500, true],
  // phase 4: renewing Onshape's tokens, and the Onshape integration's refusals of a pick
  'front.sign_in_renewing': [503, true],
  'onshape.export_failed': [502, false],
  'onshape.not_a_solid': [422, false],
  'onshape.standard_content': [422, false],
  'onshape.pick_unreadable': [422, false],
  'onshape.part_too_detailed': [413, false],
  'onshape.unreachable': [503, true],
  'onshape.asked_too_often': [429, true],
  'onshape.took_too_long': [504, true],
  'onshape.still_reading': [503, true],
  'onshape.path_not_followed': [422, false],
  'onshape.document_not_readable': [403, false],
  'onshape.allowance_spent': [503, false],
};

// An error report in the contract's shape (contracts/error-report.md), with sentences the test
// makes up, so that a test can check exactly those sentences reach the user.
export function errorReport(code, fields = {}) {
  return {
    code,
    message: `The fake front server's sentence of what happened for ${code}.`,
    remedy: `The fake front server's sentence of what to do for ${code}.`,
    retryable: code in FRONT_CODES ? FRONT_CODES[code][1] : false,
    detail: `fake detail for ${code}, never shown`,
    ...fields,
  };
}

// What the contract requires of every error report: the fields, their types, nothing else.
export function errorReportProblems(report) {
  const problems = [];
  const required = { code: 'string', message: 'string', remedy: 'string', retryable: 'boolean', detail: 'string' };
  const optional = { where: 'object', action: 'string', orca_sentence: 'string' };
  for (const [field, type] of Object.entries(required)) {
    if (typeof report[field] !== type) problems.push(`${field} is not a ${type}`);
  }
  for (const [field, type] of Object.entries(optional)) {
    if (field in report && typeof report[field] !== type) problems.push(`${field} is not a ${type}`);
  }
  for (const field of Object.keys(report)) {
    if (!(field in required) && !(field in optional)) problems.push(`${field} is not a field of an error report`);
  }
  if (typeof report.code === 'string' && !/^[a-z]+\.[a-z_]+$/.test(report.code)) problems.push('code is not component.what');
  return problems;
}

function jsonAnswer(status, body, headers = {}) {
  return { kind: 'answer', status, body: body === null ? '' : JSON.stringify(body), headers: { 'Content-Type': 'application/json', ...headers } };
}

// The steps a test gives a request.
export const steps = {
  answer: (status, body, headers) => jsonAnswer(status, body, headers),
  // A pick turned into a part (contracts/onshape-front-server.md, "POST /api/onshape/parts"): the
  // STL's bytes, the name percent-encoded, the units and the SHA-256 the front server reckoned
  // (by default that of the bytes; a test gives another to make the page's hash differ).
  part: ({ bytes = boxFile('onshape part'), name = 'Shooter Hood Rib', units = 'in', sha256 } = {}) => ({
    kind: 'answer', status: 200, body: '', raw: bytes,
    headers: {
      'Content-Type': 'application/octet-stream', 'X-PenguinSlicer-Part-Name': encodeURIComponent(name), 'X-PenguinSlicer-Part-Units': units,
      'X-PenguinSlicer-Part-Sha256': sha256 ?? createHash('sha256').update(new Uint8Array(bytes)).digest('hex'),
    },
  }),
  report: (report, { status, retryAfter } = {}) => jsonAnswer(
    status ?? (FRONT_CODES[report.code] ? FRONT_CODES[report.code][0] : 422), report,
    retryAfter === undefined ? {} : { 'Retry-After': String(retryAfter) }),
  // The connection fails: refused, reset, or the network gone.
  drop: () => ({ kind: 'drop' }),
  // No answer until the test releases it (with another step) or the page aborts it.
  hold: () => ({ kind: 'hold' }),
  // An answer that is not the front server's: a proxy's error page, without the version.
  noVersion: (status = 502, text = '<html>Bad gateway</html>') => ({ kind: 'answer', status, body: text, headers: { 'Content-Type': 'text/html' }, noVersion: true }),
  // An answer of the front server whose body is not JSON.
  notJson: (status = 200) => ({ kind: 'answer', status, body: 'not json', headers: { 'Content-Type': 'text/plain' } }),
  // The front server's headers arrive and its body stalls: nothing more until the page aborts.
  stallBody: (status = 200) => ({ kind: 'answer', status, body: '', headers: { 'Content-Type': 'application/json' }, bodyFails: 'stall' }),
  // The front server's headers arrive and its body is cut off partway (a restart): reading it
  // fails as the browser's fetch fails, with a TypeError.
  cutBody: (status = 200) => ({ kind: 'answer', status, body: '{"user": {"id"', headers: { 'Content-Type': 'application/json' }, bodyFails: 'cut' }),
  // The front server's headers arrive and its body follows in parts, each when the test calls
  // `step.trickle.next()`, as a large sliced file arrives over a slow connection; between two
  // parts the body stalls.
  trickle: (status, chunks, contentType = 'application/octet-stream') => {
    const feed = {
      given: 0,
      reading: null,
      next() {
        if (!feed.reading) throw new Error('the page is not reading the body');
        const chunk = chunks[feed.given];
        feed.given += 1;
        if (feed.reading.onProgress) feed.reading.onProgress(new TextEncoder().encode(chunk).length);
        if (feed.given === chunks.length) feed.reading.resolve();
      },
    };
    return { kind: 'answer', status, body: chunks.join(''), headers: { 'Content-Type': contentType }, trickle: feed };
  },
  // A progress stream (server-sent events): its headers arrive, then each piece of text the test
  // sends with `step.feed.send(text)`, in order; `feed.end()` closes it as the front server does,
  // `feed.cut()` breaks it as a restart does. `chunks` are sent at once, and `end` closes it after
  // them. `feed.reading` is true while the page reads it; `feed.aborted` once the page gave up on it.
  stream: (chunks = [], { end = false } = {}) => {
    const feed = {
      queued: [...chunks],
      ended: end,
      broken: false,
      aborted: false,
      reader: null,
      get reading() { return feed.reader !== null; },
      send(text) { if (feed.reader) feed.reader.onChunk(text); else feed.queued.push(text); },
      end() { feed.ended = true; if (feed.reader) { const r = feed.reader; feed.reader = null; r.resolve(); } },
      cut() { feed.broken = true; if (feed.reader) { const r = feed.reader; feed.reader = null; r.reject(new TypeError('network error')); } },
    };
    return { kind: 'answer', status: 200, body: '', headers: { 'Content-Type': 'text/event-stream' }, feed };
  },
};

// The text of server-sent events, as the front server writes them (contracts/wizard-front-server.md,
// "Progress streams").
export const events = {
  version: (version = VERSION) => `event: version\ndata: ${JSON.stringify({ version })}\n\n`,
  progress: (report) => `event: progress\nid: ${report.sequence}\ndata: ${JSON.stringify(report)}\n\n`,
  keepAlive: () => ': keep-alive\n\n',
};

export function exampleEvents() {
  return readFileSync(join(EXAMPLES, 'wizard-front', 'slice-events.txt'), 'utf8');
}

// The bytes of a request's body, whatever form the page sent them in.
function bodyBytes(body) {
  if (body === undefined || body === null) return new Uint8Array(0);
  if (body instanceof ArrayBuffer) return new Uint8Array(body);
  if (ArrayBuffer.isView(body)) return new Uint8Array(body.buffer, body.byteOffset, body.byteLength);
  return new TextEncoder().encode(String(body));
}

// The part's record a front server answers for an upload: the example's, with the hash of the
// bytes sent and the units label of the query, as the slice service keeps them, and no warning;
// a test that wants a warning or a refusal scripts it.
export function partRecordOf(path, body) {
  const record = example('wizard-front/part-record.json');
  const units = new URLSearchParams(path.split('?')[1] ?? '').get('units');
  return { ...record, sha256: createHash('sha256').update(bodyBytes(body)).digest('hex'), units, warnings: [] };
}

// ---- stage 1 of the plan before other Onshape groups (the contract's "The configuration
// format 2, its history and the catalog"), from contracts/examples/. The default answers are those a front server gives an Onshape
// group with no differences, so that a page opened on the fake meets the configuration it meets
// in production (unit 1W of that plan settled these):
//   - shape=new: the built-in default (configuration-default-2.json) merged with no
//     differences, its filaments sorted by name, named as the user's Onshape group the request
//     names (me.json), with no revision; with `configurationUnusable`, the unusable example. The
//     example with differences (configuration-new.json) is a test's to script;
//   - format=2: the table of settings in format 2, with today's settings (settings-table.json)
//     and the format 2 example's filament settings and catalog;
//   - the catalog entries: worked out from the request over today's catalog (settings-table.json's
//     catalog: each filament profile's alias, fitting each of its printer profiles with either
//     flow, and, as the real answer, fits on a printer type not asked, the P1S's with its High
//     Flow fit marked no_high_flow_form) and the rows of layers and process values of the
//     examples, a name it does not hold under `lost`;
//   - the offered catalog filaments: the example.
// A front server of before (`before`) gives none of them: it ignores `shape=new` and `format=2`
// and answers the catalog's two routes as any unknown request.

const folded = (name) => name.toUpperCase().toLowerCase();
const byName = (a, b) => (folded(a.name) < folded(b.name) ? -1 : (folded(a.name) > folded(b.name) ? 1 : (a.name < b.name ? -1 : (a.name > b.name ? 1 : 0))));

// The shape=new answer for an Onshape group with no differences, named `name`.
export function builtInDefaultAnswer(name = example('wizard-front/me.json').groups[0].name) {
  const d = example('configuration-default-2.json');
  return {
    configuration: { format: 2, upload_units: d.upload_units, download_printers: [], filaments: [...d.filaments].sort(byName) },
    differences: null, default_version: d.default_version, name, revision: null, unusable: null,
  };
}

// The table of settings in format 2 the fake answers: today's settings, each the format 2 example
// also holds taken as that example gives it (its `follows_nozzle` among them, unit 3A), with the
// format 2 example's filament settings and catalog.
export function settingsTable2() {
  const today = example('settings-table.json');
  const two = example('settings-table-2.json');
  const ofTwo = new Map(two.settings.map((s) => [s.name, s]));
  return { format: 2, orca_version: today.orca_version, settings: today.settings.map((s) => ofTwo.get(s.name) ?? s), filament_settings: two.filament_settings, catalog: two.catalog };
}

// The real answer gives each filament's fits on every printer type and nozzle of the catalog it
// fits (all 57 at Orca 2.4.2), whatever printers were asked, some of them marked no_high_flow_form
// (seen in the stage 3 review: Generic PETG's fits on 57, 12 marked, none of the H2S's). The fake
// gives each filament, beside today's H2S profile, a P1S profile with its High Flow fit marked, as the
// slice service's example marks the X1 Carbon's, whatever was asked (the P1S, which the format 2
// example's catalog does not hold, so that a test choosing an X1 Carbon keeps its own fits).
function otherPrinterProfile(alias) {
  return {
    name: `${alias} @BBL P1S`,
    fits: [{ printer: 'Bambu Lab P1S 0.4 nozzle', nozzle_flow: 'standard' }, { printer: 'Bambu Lab P1S 0.4 nozzle', nozzle_flow: 'high_flow', no_high_flow_form: true }],
  };
}

// The catalog entries' answer to a request ({printers, filaments}), worked out as the module's
// head says.
export function catalogEntriesFor(request) {
  const today = example('settings-table.json');
  const ex = example('slice-http/catalog-entries.json');
  const known = new Map(today.catalog.filaments.map((f) => [f.name.split(' @')[0], f]));
  const asked = Array.isArray(request?.filaments) ? request.filaments : [];
  const printers = Array.isArray(request?.printers) ? request.printers : [];
  const filaments = asked.filter((alias) => known.has(alias)).map((alias) => {
    const [vendor, ...material] = alias.split(' ');
    const profile = known.get(alias);
    return {
      alias, vendor, material: material.join(' '), offered: true,
      profiles: [
        { name: profile.name, fits: profile.printers.flatMap((printer) => ['standard', 'high_flow'].map((flow) => ({ printer, nozzle_flow: flow }))) },
        otherPrinterProfile(alias),
      ],
    };
  });
  const layers = {};
  for (const { printer } of printers) if (ex.layers[printer]) layers[printer] = ex.layers[printer];
  const names = new Set(Object.values(layers).flatMap((row) => [row.thin, row.medium, row.thick]));
  const values = { ...ex.process_values, ...today.process_values };
  return {
    format: ex.format, orca_version: ex.orca_version, filaments, layers,
    processes: ex.processes.filter((p) => names.has(p.name)),
    process_values: Object.fromEntries([...names].filter((n) => values[n]).map((n) => [n, values[n]])),
    lost: { printers: printers.map((p) => p.printer).filter((p) => !ex.layers[p]), filaments: asked.filter((alias) => !known.has(alias)) },
  };
}

function stage1Step(method, path, body, headers, { before, configurationUnusable, configurationBodies }) {
  if (before) return null;
  const [route, query] = [path.split('?')[0], new URLSearchParams(path.split('?')[1] ?? '')];
  if (method === 'GET' && route === '/api/configuration' && query.get('shape') === 'new') {
    const own = configurationBodies[headers['x-penguinslicer-group']];
    if (own) return steps.answer(200, own);
    if (configurationUnusable) return steps.answer(200, example('wizard-front/configuration-unusable.json'));
    const group = choosingExample('wizard-front/me.json').configurations.find((g) => g.id === headers['x-penguinslicer-group']);
    return steps.answer(200, builtInDefaultAnswer(group ? group.name : undefined));
  }
  if (method === 'GET' && route === '/api/settings-table' && query.get('format') === '2') return steps.answer(200, settingsTable2());
  if (method === 'POST' && route === '/api/catalog/entries') {
    let request = null;
    try { request = JSON.parse(String(body)); } catch { request = null; }
    return steps.answer(200, catalogEntriesFor(request));
  }
  if (method === 'GET' && route === '/api/catalog/offered') return steps.answer(200, example('slice-http/catalog-offered.json'));
  return null;
}

// ---- stage 2 of the plan before other Onshape groups (the contract's "Several printers and
// other Bambu Lab models"), from contracts/examples/wizard-front/. The default answers:
// GET /api/printers the list of printers.json (with `slice`, printers-for-plate.json), each of
// the six writes and the fetch its success. A test scripts a
// refusal with `refusePrinters` (the example and its status, the contract's), or any other answer
// with `script`. A front server of before (`before`, or `printersBefore` for one of stage 1, with
// the stage 1 routes) answers every one of them 404 front.no_such_request. The pairing routes are
// retired (`pairingRetired`, 404 front.no_such_request), as a front server of stage 2 retires them
// now that the page pairs from the Printers section; a front server of stage 1 or before answers
// them as built (the printer's model).

// One example of stage 2's page requests.
export function printersExample(name) {
  return example(`wizard-front/${name}`);
}

// The status of each refusal example of stage 2, as the contract gives it.
export const PRINTERS_REFUSALS = {
  'printer-connector-name-taken.json': 409, 'printer-name-taken.json': 409,
  'printer-name-invalid.json': 422, 'printer-serial-invalid.json': 422,
  'printer-connector-unknown.json': 404, 'printer-connector-offline.json': 409,
  'printer-nozzles-invalid.json': 422, 'printer-values-no-answer.json': 504,
  'printer-values-needs-restart.json': 409,
  'printer-was-removed.json': 404, 'printer-too-many-printers.json': 409,
  'printer-too-many-connectors.json': 409, 'printer-send-printer-not-named.json': 409,
  'printer-pairing-retired.json': 404, 'printer-send-model-cannot-be-sent-to.json': 409,
  'printer-send-plate-for-another-model.json': 409, 'printer-send-storage-card-missing.json': 409,
  'printer-send-storage-card-problem.json': 409,
  'printer-camera-none.json': 409, 'printer-camera-off.json': 409, 'printer-picture-unknown.json': 404,
  'printer-picture-failed.json': 502, 'printer-picture-format.json': 502,
};

const CONNECTOR_PATH = /^\/api\/printer\/connectors\/d[0-9a-f]{16}$/;
const PRINTER_PATH = /^\/api\/printer\/printers\/p[0-9a-f]{16}$/;
const VALUES_PATH = /^\/api\/printer\/printers\/p[0-9a-f]{16}\/values$/;
// a camera picture ("A camera picture"): asked for, then given at the first fetch
const PICTURES_PATH = /^\/api\/printer\/printers\/p[0-9a-f]{16}\/pictures$/;
const PICTURE_PATH = /^\/api\/printer\/printers\/p[0-9a-f]{16}\/pictures\/i[0-9a-f]{16}$/;

// The default answer of a stage 2 request, or null for any other request.
// Choosing a printer: with `configurations=all` the list over every configuration
// (printers-every-configuration.json; with `slice` the same printers, `for_plate` null, which a
// test sets by a script), and a PATCH of a printer connector whose body names a `configuration`
// answered as moved there, the rest as the example.
function stage2Step(method, path, body = null) {
  const [route, query] = [path.split('?')[0], new URLSearchParams(path.split('?')[1] ?? '')];
  const answer = (status, file) => steps.answer(status, printersExample(file));
  if (method === 'GET' && route === '/api/printers' && query.get('configurations') === 'all') {
    return steps.answer(200, choosingExample('wizard-front/printers-every-configuration.json'));
  }
  if (method === 'PATCH' && CONNECTOR_PATH.test(route) && body) {
    const asked = JSON.parse(String(body));
    if (asked.configuration !== undefined) {
      return steps.answer(200, { ...choosingExample('wizard-front/printer-connector-moved.json'), connector: route.split('/').at(-1), ...asked });
    }
  }
  if (method === 'GET' && route === '/api/printers') return answer(200, query.get('slice') ? 'printers-for-plate.json' : 'printers.json');
  if (method === 'POST' && route === '/api/printer/connectors') return answer(201, 'printer-connector-paired.json');
  if (CONNECTOR_PATH.test(route)) {
    if (method === 'PATCH') return answer(200, 'printer-connector-renamed.json');
    if (method === 'DELETE') return answer(200, 'printer-removed.json');
  }
  if (method === 'POST' && route === '/api/printer/printers') return answer(202, 'printer-add-accepted.json');
  if (PRINTER_PATH.test(route)) {
    if (method === 'PATCH') return answer(200, 'printer-updated.json');
    if (method === 'DELETE') return answer(200, 'printer-removed.json');
  }
  if (method === 'GET' && VALUES_PATH.test(route)) return answer(200, 'printer-values.json');
  if (method === 'POST' && PICTURES_PATH.test(route)) return answer(202, 'printer-picture-asked.json');
  if (method === 'GET' && PICTURE_PATH.test(route)) return answer(200, 'printer-picture.json');
  return null;
}

// ---- stage 3 of the plan before other Onshape groups (unit 3A): the routes stage 1 shipped that the
// page of stage 3 calls first, from contracts/examples/. By default:
//   GET  /api/configuration/history              configuration-history.json
//   GET  /api/configuration/history/<entry>      configuration-history-entry.json, named <entry>
//   GET  /api/configuration/history/<entry>/file configuration-file.json, with Content-Disposition
//   POST /api/configuration/file-preview         configuration-file-preview.json
//   GET  /api/filament-values                    the slice service's filament-values.json
//                                                (`filamentValuesFail`: 503 front.slice_unreachable)
//   POST /api/profiles/check                     {problems: profileProblems} (none unless set)
// An <entry> not of the id's form is 400 front.bad_request. With the configuration kept
// (`keepsConfiguration`, or keepConfiguration(differences) mid-test; configuration-kept.js), the
// shape=new read, the save, the history and its two routes answer from what is kept, and
// saveFirst({differences, by}) writes another user's save, so that the page's next save on the
// revision it read meets 409. refuseConfiguration(method, path, file or code) refuses the next such
// request with a refusal example (CONFIGURATION_REFUSALS) or the front server's report of that code.
// A front server of before stage 1 (`before`) answers each 404 front.no_such_request.
export const CONFIGURATION_REFUSALS = {
  'configuration-invalid.json': 422, 'configuration-save-unknown.json': 404,
  'configuration-file-invalid-rule.json': 422, 'configuration-file-invalid-value.json': 422,
};
const HISTORY_ENTRY = /^\/api\/configuration\/history\/([^/]+)$/;
const HISTORY_FILE = /^\/api\/configuration\/history\/([^/]+)\/file$/;
const ENTRY_ID = /^[a-z0-9]{20}$/;

function parsed(body) {
  try { return JSON.parse(String(body)); } catch { return null; }
}

// A refusal of the kept configuration ({code}) as the front server's report of that code.
const keptRefusal = (status, body) => steps.answer(status, body.code === 'front.configuration_save_unknown'
  ? example('wizard-front/configuration-save-unknown.json') : errorReport(body.code));

// The answer of a stage 3 request, or null for any other.
function stage3Step(server, method, path, body) {
  const route = path.split('?')[0];
  const query = new URLSearchParams(path.split('?')[1] ?? '');
  const kept = server.kept;
  if (kept && method === 'GET' && route === '/api/configuration' && query.get('shape') === 'new') return steps.answer(200, kept.answer());
  if (kept && method === 'PUT' && route === '/api/configuration') {
    const [status, answer] = kept.save(parsed(body));
    return status === 200 ? steps.answer(200, answer) : keptRefusal(status, answer);
  }
  if (method === 'GET' && route === '/api/configuration/history') return steps.answer(200, kept ? kept.history() : example('wizard-front/configuration-history.json'));
  const file = HISTORY_FILE.exec(route);
  if (method === 'GET' && file) {
    if (kept) {
      const [status, answer, headers] = kept.file(file[1]);
      return status === 200 ? steps.answer(200, answer, headers) : keptRefusal(status, answer);
    }
    if (!ENTRY_ID.test(file[1])) return steps.report(errorReport('front.bad_request'));
    const group = query.get('group') ?? example('wizard-front/me.json').groups[0].id;
    return steps.answer(200, example('configuration-file.json'), { 'Content-Disposition': `attachment; filename="penguinslicer-${group}-2026-12-15.json"` });
  }
  const entry = HISTORY_ENTRY.exec(route);
  if (method === 'GET' && entry) {
    if (kept) {
      const [status, answer] = kept.entry(entry[1]);
      return status === 200 ? steps.answer(200, answer) : keptRefusal(status, answer);
    }
    if (!ENTRY_ID.test(entry[1])) return steps.report(errorReport('front.bad_request'));
    return steps.answer(200, { ...example('wizard-front/configuration-history-entry.json'), entry: entry[1] });
  }
  if (method === 'POST' && route === '/api/configuration/file-preview') return steps.answer(200, example('wizard-front/configuration-file-preview.json'));
  if (method === 'GET' && route === '/api/filament-values') {
    return server.filamentValuesFail ? steps.report(errorReport('front.slice_unreachable')) : steps.answer(200, example('slice-http/filament-values.json'));
  }
  if (method === 'POST' && route === '/api/profiles/check') return steps.answer(200, { problems: server.profileProblems ?? [] });
  return null;
}

// Whether a request is one of stage 2's new routes, which a front server of before does not know.
function isStage2Route(method, path) {
  return stage2Step(method, path) !== null;
}

// The default answer to each request of the contract that phase 2 makes, from its examples.
function defaultStep(method, path, body) {
  const route = path.split('?')[0];
  if (method === 'GET' && route === '/api/me') return steps.answer(200, choosingExample('wizard-front/me.json'));
  if (method === 'GET' && route === '/api/configurations') return steps.answer(200, choosingExample('wizard-front/configurations.json'));
  if (method === 'GET' && route === '/api/configuration') {
    return steps.answer(200, { configuration: example('configuration-default.json'), source: 'default', name: 'PenguinSlicer default', revision: null });
  }
  if (method === 'PUT' && route === '/api/configuration') return steps.answer(200, example('wizard-front/configuration-written.json'));
  if (method === 'GET' && route === '/api/settings-table') return steps.answer(200, example('settings-table.json'));
  if (method === 'POST' && route === '/api/parts') return steps.answer(201, partRecordOf(path, body));
  if (method === 'POST' && route === '/api/slices') return steps.answer(202, example('wizard-front/slice-accepted.json'));
  if (method === 'GET' && /^\/api\/slices\/[\w-]+\/events$/.test(route)) return steps.stream([exampleEvents()], { end: true });
  if (method === 'GET' && /^\/api\/slices\/[\w-]+\/summary$/.test(route)) return steps.answer(200, example('wizard-front/slice-summary.json'));
  if (method === 'GET' && /^\/api\/slices\/[\w-]+$/.test(route)) return steps.answer(200, example('wizard-front/slice-done.json'));
  if (method === 'POST' && /^\/api\/reports\/(failure|drawing)$/.test(route)) return { kind: 'answer', status: 204, body: '', headers: {} };
  if (method === 'POST' && route === '/api/signout') return steps.answer(200, example('wizard-front/signout.json'));
  // phase 4: a pick answered with a part (its STL, name, units and hash), and the page's lines kept
  if (method === 'POST' && route === '/api/onshape/parts') return steps.part();
  if (method === 'POST' && route === '/api/onshape/lines') return { kind: 'answer', status: 204, body: '', headers: {} };
  return steps.report(errorReport('front.no_such_request'));
}

// The requests that change something, which carry the wizard's mark (the contract's "The wizard's
// mark and the origin"); the front server checks it from phase 3.
const CHANGING = new Set(['POST', 'PUT', 'PATCH', 'DELETE']);
export const MARK = 'x-penguinslicer-wizard';

export class FakeFrontServer {
  // checksMark: the front server's check of the wizard's mark, from phase 3: a changing request
  // without `X-PenguinSlicer-Wizard: 1` is answered 403 front.not_from_wizard before any script or
  // default answer, so that every test through this fake shows the page sends the mark. BELIEVED:
  // the contract's rule, built by the front server's own lane; the joined run shows it. (The origin
  // half of the check is the browser's to send and is not modelled: the page has no say in it.)
  //
  // before: a front server of before stage 1 (a deploy's overlap): `shape=new` and `format=2`
  // ignored, the catalog's routes 404 front.no_such_request, every answer with BEFORE_VERSION
  // unless `version` is given; `serveAsBefore(on)` turns it on or off mid-test.
  // configurationUnusable: `GET /api/configuration?shape=new` answers the unusable form
  // (configuration-unusable.json) in place of the built-in default; a field a test may set.
  // printersBefore: a front server of stage 1 (the stage 1 routes, not stage 2's): GET
  // /api/printers and stage 2's writes and fetch 404 front.no_such_request. pairingRetired: POST
  // and DELETE /api/printer/pairing answer 404 front.no_such_request, as a front server of stage 2
  // does now that the page pairs from the Printers section; on by default for a front server of
  // now, off for one of stage 1 or before (or when a test turns it off).
  //
  // choosingBefore: a front server of before choosing a printer, with BEFORE_VERSION: /api/me
  // without `configurations` and `last_printer`, GET /api/configurations 404 front.no_such_request,
  // and `configurations=all` ignored, so that a list is that of the configuration named, its items
  // naming none; `serveAsChoosingBefore(on)` turns it on or off mid-test.
  //
  // keepsConfiguration (stage 3): the Onshape group's configuration kept and saved (above,
  // stage3Step); profileProblems: what POST /api/profiles/check answers (none unless set);
  // filamentValuesFail: GET /api/filament-values answers 503 front.slice_unreachable.
  constructor({
    version, checksMark = true, before = false, configurationUnusable = false, printersBefore = false, pairingRetired = !(before || printersBefore),
    keepsConfiguration = false, profileProblems = null, filamentValuesFail = false, choosingBefore = false,
  } = {}) {
    this.choosingBefore = choosingBefore;
    this.configurationBodies = {};    // the shape=new answer of a configuration, by its id; a test sets it
    this.kept = null;
    this.configurationRefusals = [];  // [{method, path, file or code}], each met once
    this.profileProblems = profileProblems;
    this.filamentValuesFail = filamentValuesFail;
    if (keepsConfiguration) this.keepConfiguration();
    this.before = before;
    this.printersBefore = printersBefore;
    this.pairingRetired = pairingRetired;
    this.printersRefusals = [];   // [{method, path, file}], each met once
    this.newerVersion = version ?? VERSION;
    this.version = version ?? (before || choosingBefore ? BEFORE_VERSION : VERSION);
    this.configurationUnusable = configurationUnusable;
    this.checksMark = checksMark;
    this.requests = [];
    this.scripts = [];            // [{method, path, steps: []}]
    this.waiters = [];
    this.transport = { send: (request) => this.receive(request) };
    // The printer's requests (tests/fakes/printer.js), and every progress stream handed out and
    // not yet over, which a restart cuts; a delivery job's open streams by its id.
    this.printer = new FakePrinter({ example, errorReport });
    this.printer.onReport = (id, report) => this.toStreams(id, report);
    this.feeds = new Set();
    this.deliveryFeeds = new Map();
  }

  // From now on a front server of before (on) or the newer one (off), its version with it.
  serveAsBefore(on = true) {
    this.before = on;
    this.version = on ? BEFORE_VERSION : this.newerVersion;
    return this;
  }

  // The same for a front server of before choosing a printer.
  serveAsChoosingBefore(on = true) {
    this.choosingBefore = on;
    this.version = on ? BEFORE_VERSION : this.newerVersion;
    return this;
  }

  // ---- the printer (contracts/wizard-front-server.md, "The printer, from phase 5")

  // The body GET /api/printer answers ({printer: …}), until a pairing or an unpairing sets it.
  setPrinter(body) { this.printer.printer = body; return this; }

  // The body GET /api/printer/mine answers ({live, last_print}).
  setMine(body) { this.printer.mine = body; return this; }

  // A delivery job known to the fake, with its latest report; `slice` the slice job it uses, and
  // `kept` the sliced_file_kept its final report names (by default, one the fake makes up).
  setDelivery(id, report, { slice = null, sentAt = '2026-11-28T18:12:30Z', kept } = {}) {
    this.printer.deliveries.set(id, { report, slice, sentAt, kept });
    return this;
  }

  // The next POST /api/printer/connection-change is refused with `code`, one of its four codes,
  // answered with that code's example.
  refuseChange(code) { this.printer.changeRefusals.push(code); return this; }

  // A pairing code a connector offers, besides the example files' B6MQDN77.
  offerCode(code) { this.printer.offered.add(code); return this; }

  // A delivery job's new report, sent on each of its open streams; a final one closes them.
  feedDelivery(id, report) { this.printer.feed(id, report); }

  // The next request of `kind` (printer-codes.json's kinds) is refused with `code`, its status
  // and example file the contract's, with `Retry-After: retryAfter` when given.
  refuse(kind, code, { retryAfter } = {}) {
    this.printer.refusals.push({ kind, code, retryAfter });
    return this;
  }

  // The next request matching `method` and `path` (a string, or a regular expression) is refused
  // with that stage 2 refusal example, at the status the contract gives it.
  refusePrinters(method, path, file) {
    if (!(file in PRINTERS_REFUSALS)) throw new Error(`${file} is not a refusal of stage 2's routes`);
    this.printersRefusals.push({ method, path, file });
    return this;
  }

  // ---- stage 3: the configuration kept (configuration-kept.js)

  // From now on the Onshape group's configuration is kept, starting from `differences` (none when
  // null) as another user's save; gives the KeptConfiguration, whose addEntry adds a test's entry.
  keepConfiguration(differences = null) {
    const me = example('wizard-front/me.json');
    this.kept = new KeptConfiguration({ def: example('configuration-default-2.json'), group: me.groups[0].id, name: me.groups[0].name, user: me.user.name, differences });
    return this.kept;
  }

  // Another user's save, written now, the configuration kept from now on if it was not.
  saveFirst(spec) { return (this.kept ?? this.keepConfiguration()).saveFirst(spec); }

  // The next request matching `method` and `path` (a string or a regular expression) is refused
  // with a refusal example of CONFIGURATION_REFUSALS, or with the front server's report of a code
  // ('front.slice_unreachable', 'front.too_many_requests', …) at the contract's status.
  refuseConfiguration(method, path, refusal) {
    if (!(refusal in CONFIGURATION_REFUSALS) && !(refusal in FRONT_CODES)) throw new Error(`${refusal} is neither a refusal example of stage 3 nor a front server's code`);
    this.configurationRefusals.push({ method, path, refusal });
    return this;
  }

  // A restart of the front server: every progress stream is cut, and each delivery job's report
  // goes on from `sequence`, its print's figures left out until its next report.
  restart({ sequence }) {
    for (const feed of [...this.feeds]) feed.cut();
    this.feeds.clear();
    this.deliveryFeeds.clear();
    this.printer.restart(sequence);
  }

  toStreams(id, report) {
    const open = this.deliveryFeeds.get(id);
    if (!open) return;
    const final = ['done', 'failed', 'cancelled'].includes(report.state);
    for (const feed of [...open]) {
      feed.send(events.progress(report));
      if (final) { feed.end(); open.delete(feed); this.feeds.delete(feed); }
    }
  }

  // A delivery job's stream: the version and its latest report at once, then what the test feeds.
  deliveryStream(id) {
    const { report } = this.printer.deliveries.get(id);
    const final = ['done', 'failed', 'cancelled'].includes(report.state);
    const step = steps.stream([events.version(this.version), events.progress(report)], { end: final });
    if (!final) {
      if (!this.deliveryFeeds.has(id)) this.deliveryFeeds.set(id, new Set());
      this.deliveryFeeds.get(id).add(step.feed);
    }
    return step;
  }

  // The next requests matching `method` and `path` (a string, or a regular expression) meet
  // these steps, one each, in order; after them, the default answer.
  script(method, path, ...list) {
    this.scripts.push({ method, path, steps: list });
    return this;
  }

  // Resolves with the request once `count` requests in all have arrived: an event, not a wait.
  arrived(count) {
    if (this.requests.length >= count) return Promise.resolve(this.requests[count - 1]);
    return new Promise((resolve) => this.waiters.push({ count, resolve }));
  }

  // The requests that matched `method` and `path`.
  made(method, path) {
    return this.requests.filter((r) => r.method === method && matches(path, r.path));
  }

  stepFor(method, path, body, headers = {}) {
    for (const script of this.scripts) {
      if (script.method === method && matches(script.path, path) && script.steps.length) return script.steps.shift();
    }
    return this.unscripted(method, path, body, headers);
  }

  // The answer a request meets when no script gives it one: the printer's model, else the
  // contract's example.
  unscripted(method, path, body, headers = {}) {
    if (this.choosingBefore && method === 'GET') {
      if (path === '/api/me') {
        const { configurations: _configurations, last_printer: _last, ...me } = choosingExample('wizard-front/me.json');
        return steps.answer(200, me);
      }
      if (path === '/api/configurations') return steps.report(errorReport('front.no_such_request'));
      const asked = path.replace(/([?&])configurations=all&?/, '$1').replace(/[?&]$/, '');
      if (asked !== path) return this.unscripted(method, asked, body, headers);
    }
    const refusal = this.printersRefusals.findIndex((r) => r.method === method && matches(r.path, path));
    if (refusal >= 0) {
      const [{ file }] = this.printersRefusals.splice(refusal, 1);
      return steps.answer(PRINTERS_REFUSALS[file], printersExample(file));
    }
    if (this.pairingRetired && path.split('?')[0] === '/api/printer/pairing' && ['POST', 'DELETE'].includes(method)) {
      return steps.answer(404, printersExample('printer-pairing-retired.json'));
    }
    if (isStage2Route(method, path)) {
      if (this.before || this.printersBefore) return steps.report(errorReport('front.no_such_request'));
      // every printer request names the Onshape group, as the printer's model checks it
      if (!headers['x-penguinslicer-group']) return steps.report(errorReport('front.group_not_allowed'));
      return stage2Step(method, path, body);
    }
    const printer = this.printer.answer(method, path, headers, body);
    if (printer && printer[0] === 'stream') return this.deliveryStream(printer[1]);
    if (printer) return steps.answer(printer[1], printer[2], printer[3]);
    if (!this.before) {
      const refused = this.configurationRefusals.findIndex((r) => r.method === method && matches(r.path, path));
      if (refused >= 0) {
        const [{ refusal }] = this.configurationRefusals.splice(refused, 1);
        return refusal in CONFIGURATION_REFUSALS ? steps.answer(CONFIGURATION_REFUSALS[refusal], example(`wizard-front/${refusal}`)) : steps.report(errorReport(refusal));
      }
      const stage3 = stage3Step(this, method, path, body);
      if (stage3) return stage3;
    }
    return stage1Step(method, path, body, headers, this) ?? defaultStep(method, path, body);
  }

  receive({ method, path, headers = {}, body, signal }) {
    const lower = Object.fromEntries(Object.entries(headers).map(([k, v]) => [k.toLowerCase(), v]));
    const record = { method, path, headers: lower, body, at: this.requests.length + 1, held: null };
    this.requests.push(record);
    this.waiters = this.waiters.filter((w) => (this.requests.length >= w.count ? (w.resolve(this.requests[w.count - 1]), false) : true));
    if (this.checksMark && CHANGING.has(method) && lower[MARK] !== '1') {
      return this.play(steps.report(errorReport('front.not_from_wizard')), record, signal);
    }
    return this.play(this.stepFor(method, path, body, lower), record, signal);
  }

  play(step, record, signal) {
    if (signal && signal.aborted) return Promise.reject(abortError());
    if (step.feed && !step.feed.ended && !step.feed.broken) this.feeds.add(step.feed);
    if (step.kind === 'drop') return Promise.reject(new TypeError('Failed to fetch'));
    if (step.kind === 'hold') {
      return new Promise((resolve, reject) => {
        record.held = { release: (next) => resolve(this.play(next ?? this.unscripted(record.method, record.path, record.body, record.headers), record, signal)) };
        if (signal) signal.addEventListener('abort', () => reject(abortError()), { once: true });
      });
    }
    const headers = { ...step.headers };
    if (!step.noVersion) headers['X-PenguinSlicer-Version'] = this.version;
    headers['Cache-Control'] = 'no-store';
    const lower = Object.fromEntries(Object.entries(headers).map(([k, v]) => [k.toLowerCase(), v]));
    const read = (parse, onProgress) => {
      if (step.bodyFails === 'cut') return Promise.reject(new TypeError('network error'));
      if (step.trickle) {
        return new Promise((resolve, reject) => {
          if (signal && signal.aborted) { reject(abortError()); return; }
          step.trickle.reading = { onProgress, resolve: () => resolve(parse(step.body)) };
          if (signal) {
            signal.addEventListener('abort', () => { step.trickle.reading = null; reject(abortError()); }, { once: true });
          }
        });
      }
      if (step.bodyFails === 'stall') {
        return new Promise((resolve, reject) => {
          if (!signal) return;
          if (signal.aborted) { reject(abortError()); return; }
          signal.addEventListener('abort', () => reject(abortError()), { once: true });
        });
      }
      return Promise.resolve().then(() => parse(step.body));
    };
    // A progress stream's body, piece by piece, as the transport seam's chunks(onChunk) reads it.
    const chunks = (onChunk) => new Promise((resolve, reject) => {
      const feed = step.feed;
      if (!feed) { Promise.resolve().then(() => { if (step.body) onChunk(step.body); resolve(); }); return; }
      if (signal && signal.aborted) { feed.aborted = true; reject(abortError()); return; }
      for (const text of feed.queued.splice(0)) onChunk(text);
      if (signal && signal.aborted) { feed.aborted = true; reject(abortError()); return; }
      if (feed.broken) { reject(new TypeError('network error')); return; }
      if (feed.ended) { resolve(); return; }
      feed.reader = { onChunk, resolve, reject };
      if (signal) {
        signal.addEventListener('abort', () => {
          feed.aborted = true;
          if (feed.reader) { feed.reader = null; reject(abortError()); }
        }, { once: true });
      }
    });
    return Promise.resolve({
      status: step.status,
      header: (name) => lower[name.toLowerCase()] ?? null,
      chunks,
      json: () => read((body) => JSON.parse(body)),
      text: (onProgress) => read((body) => body, onProgress),
      bytes: (onProgress) => read((body) => (step.raw ? step.raw.slice(0) : new TextEncoder().encode(body).buffer), onProgress),
    });
  }
}

function matches(pattern, path) {
  return typeof pattern === 'string' ? pattern === path.split('?')[0] : pattern.test(path);
}

function abortError() {
  const error = new Error('The operation was aborted.');
  error.name = 'AbortError';
  return error;
}
