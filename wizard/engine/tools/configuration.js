// The two tools of the plate engine that read more of a configuration: the filament catalog, searched as
// the page's Add a filament searches it, and the History. No tool changes a filament, a profile, a
// printer or a printer connector: a person does that in the page's configuration area.
import { groupScopeOf, searchView } from '../../src/config/filaments/catalog-search.js';
import { HISTORY_PATH, historyView } from '../../src/config/history/history-model.js';
import { noSuchName } from '../../src/sentences/tool-sentences.js';
import { answered, configurationOf, inputOf, isoOf, named, orNull, outputOf, readPrinters, refuse, savingFor, settingsTableOf } from '../profile-facts.js';
import { findNamed } from '../words.js';

const OFFERED_PATH = '/api/catalog/offered';
const SHOWN_MAX = 50;
const ENTRIES_AT_ONCE = 20;

const offeredOf = (call) => answered(call.wizard.api.get(OFFERED_PATH), OFFERED_PATH, (b) => (Array.isArray(b?.filaments) ? null : 'filaments is not a list'));

async function searchCatalog(call) {
  const { input } = call;
  const { id } = configurationOf(call, input.configuration);
  const [got, settingsTable, list, offered] = await Promise.all([savingFor(call).read(id), settingsTableOf(call), readPrinters(call), offeredOf(call)]);
  if (!got.ok) refuse(got.report);
  const { configuration } = got.read;
  const printers = list.printers.filter((p) => p.configuration === id);
  const catalogPrinters = settingsTable.catalog.printers;
  const among = (kind, given, all) => (given === undefined ? '' : named(kind, given, findNamed(given, [...new Set(all.filter(Boolean))].sort().map((name) => ({ name })))).name);
  let model = 'yours';
  if (input.printer !== undefined) {
    const models = [...new Set(catalogPrinters.map((p) => p.model))].map((name) => ({ name, model: name }));
    ({ model } = named('printer', input.printer, findNamed(input.printer, [...printers, ...models])));
  }
  const filters = {
    query: input.words ?? '',
    brand: among('brand', input.brand, offered.filaments.map((f) => f.vendor)), material: among('material', input.material, offered.filaments.map((f) => f.material)),
  };
  const scope = groupScopeOf({ settingsTable, printers: { printers } }, configuration);
  const look = (printer) => searchView(offered, { ...filters, printer }, scope, configuration, catalogPrinters);
  const fitting = look(model);
  const elsewhere = fitting.rows.length === 0 && input.printer === undefined;
  const view = elsewhere ? look('all') : fitting;
  const shown = view.rows.slice(0, SHOWN_MAX);
  return {
    structured: {
      filaments: shown.map((row) => {
        const own = offered.filaments.find((f) => f.alias === row.alias);
        return { catalog_id: row.alias, name: row.alias, brand: own.vendor ?? null, material: own.material ?? null, fits: !elsewhere, notes: row.lines.map((l) => l.text) };
      }),
      ...(view.rows.length > shown.length ? { more: view.rows.length - shown.length } : {}),
      lines: view.empty ? [{ kind: 'note', text: view.empty }] : [],
    },
  };
}

async function seeHistory(call) {
  const { input } = call;
  const { id } = configurationOf(call, input.configuration);
  const body = await answered(call.wizard.api.get(HISTORY_PATH, { group: id }), HISTORY_PATH, (b) => (Array.isArray(b?.entries) ? null : 'entries is not a list'));
  const all = historyView(body, { groupId: id, nowMs: call.now, offsetMin: call.offsetMin }).entries;
  const placeOf = (given) => {
    const n = all.findIndex((e) => e.entry === given);
    return n === -1 ? refuse(noSuchName('history_entry', given, all.slice(0, ENTRIES_AT_ONCE).map((e) => ({ id: e.entry, name: e.head })))) : n;
  };
  const from = input.entry !== undefined ? placeOf(input.entry) : (input.before !== undefined ? placeOf(input.before) + 1 : 0);
  const shown = all.slice(from, from + (input.entry !== undefined ? 1 : ENTRIES_AT_ONCE));
  const left = input.entry !== undefined ? 0 : all.length - from - shown.length;
  return {
    structured: {
      entries: shown.map((e) => {
        const at = Date.parse(e.at);
        // (an entry of PenguinSlicer's own carries a date alone)
        const time = /^\d{4}-\d\d-\d\d$/.test(e.at) ? e.at : isoOf(at, call.offsetAt ? call.offsetAt(at) : call.offsetMin);
        return { entry: e.entry, at: time, by: e.by, lines: e.lines };
      }),
      ...(left > 0 ? { more: left } : {}),
      lines: [],
    },
  };
}

// ---- what Claude is told of them

const text = (description) => ({ type: 'string', ...(description ? { description } : {}) });
const CONFIGURATION = text('A configuration, by its id or its whole name, from see_printers.');
const look = { readOnly: true, destructive: false, idempotent: true, needsPlate: false };

export const tools = [
  {
    name: 'search_filament_catalog', title: 'Search the filament catalog', ...look,
    description: 'Searches the filaments PenguinSlicer knows, to name one that the person can add to a configuration in PenguinSlicer. Without a printer it gives those that fit the configuration\'s own printers; when none of those has the words, it gives the filaments for other printers, with fits false. At most 50 are given, and more says how many were left out.',
    inputSchema: inputOf({
      configuration: CONFIGURATION, words: text('Words in the name, the brand or the material.'), brand: text('One brand, by its whole name.'),
      material: text('One material, by its whole name, such as PETG.'), printer: text('A printer of the configuration, by its id or name, or a printer model, by its whole name.'),
    }, ['configuration']),
    outputSchema: outputOf({
      filaments: {
        type: 'array',
        items: { type: 'object', properties: { catalog_id: text(), name: text(), brand: orNull('string'), material: orNull('string'), fits: { type: 'boolean' }, notes: { type: 'array', items: text() } } },
      },
      more: { type: 'integer' },
    }, ['filaments']),
    run: searchCatalog,
  },
  {
    name: 'see_configuration_history', title: 'See a configuration\'s History', ...look,
    description: 'Gives who changed a configuration, when and what changed, newest first, 20 at a time; before, an entry\'s id, gives the ones older than it.',
    inputSchema: inputOf({ configuration: CONFIGURATION, entry: text('Only this entry, by its id.'), before: text('The entries older than this one, by its id.') }, ['configuration']),
    outputSchema: outputOf({
      entries: {
        type: 'array',
        items: { type: 'object', properties: { entry: text(), at: orNull('string', 'A time with its zone, or a date alone.'), by: text(), lines: { type: 'array', items: text() } } },
      },
      more: { type: 'integer' },
    }, ['entries']),
    run: seeHistory,
  },
];
