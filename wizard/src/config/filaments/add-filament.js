// The section Add a filament (the wider profile catalog's "In the configuration area": the search of
// the offered catalog filaments, Add in one save, the first new filament opened), unit 3W1.
//
// createAddFilamentSection(deps) gives the section {id: STAGE_3_SECTIONS.addFilament, label 'Add a
// filament', add: true, first: ADD_FILAMENT_SCREENS.search, screens}. deps as filament-sections.js
// says; it takes api (GET /api/catalog/offered), store (the printers list, the table of settings'
// catalog) and, for tests, newId (an item id, differences.js's newItemId).
//
// The search reads the offered catalog filaments when it opens and drops them when it closes (their
// answer is about 345 kB). The count line, the search box and the Brand, Material and Printer menus
// filter as the user types (catalog-search.js); a ticked box stays ticked while hidden. Its form is
// a task's: its one button Add, on while something is ticked and the configuration stays within 20
// filaments, off past them with "The configuration holds at most 20 filaments." as its tooltip;
// leaving once a box is ticked or a word typed asks first (LEAVE_ADD_FILAMENT). Add is one save of
// every ticked row, each a new filament with one profile, and opens the first new filament's
// section, which tells every filament added.
import { el } from '../../panel/telling.js';
import { LEAVE_ADD_FILAMENT, LINE_SENTENCE } from '../../sentences/config-sentences.js';
import {
  ADD_FILAMENT_ADD, ADD_FILAMENT_BRAND, ADD_FILAMENT_LABEL, ADD_FILAMENT_LINE, ADD_FILAMENT_MATERIAL, ADD_FILAMENT_PRINTER,
  ADD_FILAMENT_READING, ADD_FILAMENT_SEARCH,
} from '../../sentences/filaments-sentences.js';
import { YOUR_GROUP } from '../../printer-sentences.js';
import { addFilaments, newItemId } from '../differences.js';
import { ADD_FILAMENT_SCREENS, STAGE_3_SECTIONS, filamentSectionId } from '../sections.js';
import { addLimit, groupScope, newFilaments, searchView } from './catalog-search.js';

export const OFFERED_PATH = '/api/catalog/offered';

const list = (v) => (Array.isArray(v) ? v : []);

function select(label, options, value, onChange) {
  const s = el('select', 'cfg-in');
  for (const [v, words] of options) {
    const o = el('option', null, words);
    o.value = v;
    if (v === value) o.selected = true;
    s.append(o);
  }
  s.value = value;
  s.addEventListener('change', () => onChange(s.value));
  const f = el('div', 'cfg-fld');
  f.append(el('label', null, label), s);
  return f;
}

function drawSearch(host, { api, store, newId }) {
  const configuration = host.context.configuration;
  const read = () => configuration.current();
  host.title(null, ADD_FILAMENT_LINE((read() && read().name) || YOUR_GROUP));
  const body = host.body();
  body.classList.add('cfg-search-screen');

  let offered = null;           // the offered catalog filaments, held only while the search is open
  let fault = null;             // the report of a read that failed
  let open = true;
  const filters = { query: '', brand: '', material: '', printer: 'yours' };
  const ticked = new Set();

  const countLine = el('p', 'cfg-count');
  const query = el('input', 'cfg-in cfg-search');
  query.type = 'search';
  query.placeholder = ADD_FILAMENT_SEARCH;
  query.setAttribute('aria-label', ADD_FILAMENT_SEARCH);
  query.autocomplete = 'off';
  query.addEventListener('input', () => { filters.query = query.value; drawRows(); host.changed(); });
  const menus = el('div', 'cfg-pair three cfg-menus');
  const rows = el('ul', 'cfg-results');
  const waiting = el('p', 'cfg-note', ADD_FILAMENT_READING);
  body.append(countLine, query, menus, rows, waiting);

  const context = () => {
    const state = store ? store.get() : {};
    const catalogPrinters = state.settingsTable && state.settingsTable.catalog ? list(state.settingsTable.catalog.printers) : [];
    const printers = state.printers ? list(state.printers.printers) : [];
    const current = read();
    const downloadPrinters = current ? list(current.configuration.download_printers) : [];
    return { catalogPrinters, scope: groupScope({ printers, downloadPrinters, catalogPrinters }), configuration: current ? current.configuration : null };
  };
  const limitNow = () => addLimit(read() && read().configuration, ticked.size);

  function drawMenus(view) {
    menus.replaceChildren(
      select(ADD_FILAMENT_BRAND, view.brands, filters.brand, (v) => { filters.brand = v; drawRows(); }),
      select(ADD_FILAMENT_MATERIAL, view.materials, filters.material, (v) => { filters.material = v; drawRows(); }),
      select(ADD_FILAMENT_PRINTER, view.printers, filters.printer, (v) => { filters.printer = v; drawRows(); }),
    );
  }

  function drawRows() {
    if (!offered) return;
    const { catalogPrinters, scope, configuration: merged } = context();
    const view = searchView(offered, filters, scope, merged, catalogPrinters);
    countLine.textContent = view.count;
    const items = view.rows.map((row) => {
      const li = el('li', 'cfg-result');
      li.dataset.alias = row.alias;
      const label = el('label');
      const box = el('input');
      box.type = 'checkbox';
      box.checked = ticked.has(row.alias);
      box.addEventListener('change', () => {
        if (box.checked) ticked.add(row.alias); else ticked.delete(row.alias);
        host.changed();
      });
      const text = el('span', 'cfg-r-text');
      text.append(el('span', 'cfg-r-name', row.alias), el('span', 'cfg-r-sub', row.sub));
      for (const line of row.lines) text.append(el('span', `cfg-r-line${line.amber ? ' amber' : ''}`, line.text));
      label.append(box, text);
      li.append(label);
      return li;
    });
    if (view.empty) items.push(el('li', 'cfg-none cfg-note', view.empty));
    rows.replaceChildren(...items);
    return view;
  }

  function drawAll() {
    if (fault) {
      const m = el('div', 'msg error');
      m.append(el('div', 'what', fault.message), el('div', 'todo', fault.remedy));
      body.replaceChildren(m);
      return;
    }
    body.replaceChildren(countLine, query, menus, rows);
    const view = drawRows();
    drawMenus(view);
    host.changed();
  }

  api.get(OFFERED_PATH).then((answer) => {
    if (!open) return;
    if (answer && answer.ok) offered = answer.body;
    else fault = (answer && answer.report) || { message: '', remedy: '' };
    drawAll();
  });

  host.form({
    task: ADD_FILAMENT_LABEL,
    button: ADD_FILAMENT_ADD,
    leave: LEAVE_ADD_FILAMENT,
    dirty: () => ticked.size > 0 || filters.query.trim() !== '',
    // on the area's read as it is now, the newer one after another user's save (area.js then offers
    // no Save again); Add off past 20 filaments with the reason as its tooltip
    valid: () => Boolean(offered) && limitNow().on,
    buttonOff: () => (offered ? limitNow().reason : null),
    revert: () => { ticked.clear(); filters.query = ''; query.value = ''; drawRows(); host.changed(); },
    save: () => {
      // the rows in the order shown (by name), each with its two ids made once for the press, so
      // that Save again adds the same filaments
      const aliases = list(offered && offered.filaments).map((r) => r.alias).filter((a) => ticked.has(a)).sort((a, b) => (a < b ? -1 : (a > b ? 1 : 0)));
      const ids = aliases.flatMap(() => [newId(), newId()]);
      const made = (merged) => { const next = [...ids]; return newFilaments(aliases, merged, () => next.shift()); };
      const first = made(read().configuration);
      return configuration.save({
        apply: (differences, at) => addFilaments(differences, made(at.configuration).map((m) => m.filament)),
        line: first[0].line,
        item: null, itemName: first[0].filament.name, onItem: true,
        then: { section: filamentSectionId(ids[0]), screen: null, params: { added: first.map((m) => LINE_SENTENCE(m.line)) } },
      });
    },
  });

  return { close() { open = false; offered = null; } };
}

export function createAddFilamentSection(deps = {}) {
  const used = { api: deps.api, store: deps.store, newId: deps.newId ?? (() => newItemId()) };
  return {
    id: STAGE_3_SECTIONS.addFilament,
    label: ADD_FILAMENT_LABEL,
    add: true,
    first: ADD_FILAMENT_SCREENS.search,
    screens: { [ADD_FILAMENT_SCREENS.search]: (host) => drawSearch(host, used) },
  };
}
