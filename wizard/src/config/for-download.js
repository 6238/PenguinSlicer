// For download, at the foot of the Printers section, and the task Add a printer type for download
// (the wider profile catalog's design, "In the configuration area", and details, "Add a printer type
// for download" and "Words"; several printers' details, "The Printers section"). A printer type for
// download is an entry {printer, nozzle_flow} of the configuration's `download_printers`: the Orca
// printer profile's name (the model and the nozzle's size) and the flow of the nozzle a new plate
// starts with; at most one for each printer type. The catalog's rows are `catalog.printers` of the
// table of settings in format 2 (printer-type.js reads them the same way).
//
// The Printers section's screens are unit 2W2's: the area draws this part after its list
// (withForDownload), so neither unit edits the other's files.
import { nozzlesOf, printerTypeAndNozzle } from '../printer-type.js';
import { el } from '../panel/telling.js';
import { HOST_METHODS } from './sections.js';
import {
  DOWNLOAD_ADD, DOWNLOAD_ADD_LINE, DOWNLOAD_ADD_TASK, DOWNLOAD_ALL_ADDED, DOWNLOAD_FLOW, DOWNLOAD_FLOW_HIGH,
  DOWNLOAD_FLOW_STANDARD, DOWNLOAD_LOST, DOWNLOAD_MODEL, DOWNLOAD_NO_LONGER_OFFERED, DOWNLOAD_NONE, DOWNLOAD_NOZZLE,
  DOWNLOAD_REMOVE, DOWNLOAD_REMOVE_ASK, DOWNLOAD_TAKEN, FOR_DOWNLOAD, FORM_CANCEL, FORM_SAVING, PRINTER_TYPE_AND_NOZZLE,
  millimetres,
} from '../sentences/config-sentences.js';

// The screen of the task, among the Printers section's screens.
export const ADD_DOWNLOAD_SCREEN = 'add_download';
const PREFERRED_DIAMETER_MM = 0.4;
const FLOW_ORDER = ['standard', 'high_flow'];

const rowsOf = (printers) => (Array.isArray(printers) ? printers.filter((p) => p && typeof p === 'object') : []);
const entriesOf = (list) => (Array.isArray(list) ? list.filter((e) => e && typeof e === 'object') : []);
const nozzleOfName = (printer) => {
  const found = typeof printer === 'string' ? printer.match(/^(.*?)\s+(\d+(?:\.\d+)?) nozzle$/) : null;
  return found ? { model: found[1], diameter_mm: Number(found[2]) } : { model: String(printer ?? ''), diameter_mm: null };
};

// The model an Orca printer profile names: the catalog's, else its name before the nozzle's size.
export function modelOfPrinter(printer, catalogPrinters) {
  const row = rowsOf(catalogPrinters).find((p) => p.name === printer);
  return row && typeof row.model === 'string' ? row.model : nozzleOfName(printer).model;
}

// The rows under "For download": {model, printer, nozzle_flow, text, note}, the note null, or
// {kind: 'muted', text} for a printer type no longer offered, {kind: 'amber', text} for one the
// catalog lost.
export function downloadRows(downloadPrinters, catalogPrinters) {
  return entriesOf(downloadPrinters).map(({ printer, nozzle_flow }) => {
    const row = rowsOf(catalogPrinters).find((p) => p.name === printer && p.nozzle_flow === nozzle_flow);
    const named = nozzleOfName(printer);
    const model = row ? row.model : modelOfPrinter(printer, catalogPrinters);
    const diameter = row ? row.nozzle_diameter_mm : named.diameter_mm;
    const text = diameter === null ? model : PRINTER_TYPE_AND_NOZZLE(model, diameter, nozzle_flow);
    let note = null;
    if (!row) note = { kind: 'amber', text: DOWNLOAD_LOST };
    else if (row.offered === false) note = { kind: 'muted', text: DOWNLOAD_NO_LONGER_OFFERED };
    return { model, printer, nozzle_flow, text, note };
  });
}

// The printer types PenguinSlicer offers, by name: each with an offered nozzle.
export function offeredModels(catalogPrinters) {
  const models = new Set(rowsOf(catalogPrinters).map((p) => p.model).filter((m) => typeof m === 'string' && m));
  return [...models].filter((m) => nozzlesOf(catalogPrinters, m).length > 0).sort((a, b) => a.localeCompare(b));
}

const modelsThere = (downloadPrinters, catalogPrinters) => new Set(entriesOf(downloadPrinters).map((e) => modelOfPrinter(e.printer, catalogPrinters)));

// Whether For download holds every printer type the catalog offers.
export function allAdded(downloadPrinters, catalogPrinters) {
  const there = modelsThere(downloadPrinters, catalogPrinters);
  return offeredModels(catalogPrinters).every((m) => there.has(m));
}

// The task's menus for a choice {model?, diameter_mm?, flow?}: the offered models, the model (the
// first not yet there when none is chosen), its sizes, the size (0.4 mm when it has one), the
// flows when the size has both (null hides Flow), the flow, the refusal of a printer type already
// there, and the entry Add saves (null while refused).
export function addChoices(catalogPrinters, downloadPrinters, choice = {}) {
  const models = offeredModels(catalogPrinters);
  const there = modelsThere(downloadPrinters, catalogPrinters);
  const model = models.includes(choice.model) ? choice.model : (models.find((m) => !there.has(m)) ?? models[0] ?? null);
  const nozzles = nozzlesOf(catalogPrinters, model);
  const sizes = [...new Set(nozzles.map((n) => n.diameter_mm))];
  const diameter_mm = sizes.includes(choice.diameter_mm) ? choice.diameter_mm : (sizes.includes(PREFERRED_DIAMETER_MM) ? PREFERRED_DIAMETER_MM : sizes[0] ?? null);
  const ofSize = FLOW_ORDER.filter((f) => nozzles.some((n) => n.diameter_mm === diameter_mm && n.flow === f));
  const flow = ofSize.includes(choice.flow) ? choice.flow : ofSize[0] ?? null;
  const refusal = model !== null && there.has(model) ? DOWNLOAD_TAKEN(model) : null;
  const found = model === null || diameter_mm === null ? null : printerTypeAndNozzle(catalogPrinters, model, { diameter_mm, flow });
  const entry = refusal === null && found && found.printer ? { printer: found.printer, nozzle_flow: found.nozzle_flow } : null;
  return { models, model, sizes, diameter_mm, flows: ofSize.length > 1 ? ofSize : null, flow, refusal, entry };
}

// The differences with `entry` under For download, in place of any entry of its printer type.
export function withAdded(differences, entry, catalogPrinters) {
  const model = modelOfPrinter(entry.printer, catalogPrinters);
  const kept = entriesOf(differences.download_printers).filter((e) => modelOfPrinter(e.printer, catalogPrinters) !== model);
  return { ...differences, download_printers: [...kept, { printer: entry.printer, nozzle_flow: entry.nozzle_flow }] };
}

// The differences without the entry of the printer type `model`.
export function withRemoved(differences, model, catalogPrinters) {
  return { ...differences, download_printers: entriesOf(differences.download_printers).filter((e) => modelOfPrinter(e.printer, catalogPrinters) !== model) };
}

// The entry of the printer type `model` in a merged configuration, or undefined.
export function entryOf(configuration, model, catalogPrinters) {
  return entriesOf(configuration && configuration.download_printers).find((e) => modelOfPrinter(e.printer, catalogPrinters) === model);
}

// ---- drawing, in the area's host (src/config/sections.js)

const catalogOf = (host) => {
  const table = host.context.store.get().settingsTable;
  return table && table.catalog ? rowsOf(table.catalog.printers) : [];
};
const button = (label, className, onClick) => {
  const b = el('button', className, label);
  b.type = 'button';
  if (onClick) b.addEventListener('click', onClick);
  return b;
};

// Draws For download into `into`: its heading, a row for each printer type with Remove, whose
// question opens in its own row, then Add a printer type for download, off once all are there.
export function drawForDownload(host, into, { section = 'printers' } = {}) {
  const configuration = host.context.configuration;
  let asking = null;          // the model whose row asks before removing
  function draw() {
    const read = configuration.current();
    const catalog = catalogOf(host);
    const list = read ? read.configuration.download_printers : [];
    const parts = [el('div', 'cfg-grp', FOR_DOWNLOAD)];
    const rows = downloadRows(list, catalog);
    if (!rows.length) parts.push(el('p', 'cfg-note cfg-dl-none', DOWNLOAD_NONE));
    for (const row of rows) {
      const box = el('div', 'cfg-row cfg-dl-row');
      box.setAttribute('data-model', row.model);
      const text = el('div', 'cfg-row-text');
      text.append(el('b', null, row.text));
      if (row.note) text.append(el('small', row.note.kind === 'amber' ? 'amber' : null, row.note.text));
      box.append(text);
      if (asking === row.model) {
        box.classList.add('asking');
        const ask = el('div', 'cfg-confirm');
        ask.append(el('p', null, DOWNLOAD_REMOVE_ASK(row.model)));
        const acts = el('div', 'cfg-foot');
        const yes = button(DOWNLOAD_REMOVE, 'cfg-b danger', async () => {
          yes.disabled = true;
          yes.textContent = FORM_SAVING;
          const saved = await configuration.save({
            apply: (d) => withRemoved(d, row.model, catalog),
            line: { what: 'download_printer', how: 'removed', name: row.model, printer: row.printer, nozzle_flow: row.nozzle_flow },
            item: (c) => entryOf(c, row.model, catalog), itemName: row.model, onItem: false,
          });
          if (!saved) { asking = null; draw(); }
        });
        acts.append(yes, button(FORM_CANCEL, 'cfg-b', () => { asking = null; draw(); }));
        ask.append(acts);
        box.append(ask);
      } else {
        box.append(button(DOWNLOAD_REMOVE, 'cfg-lk cfg-rowlk', () => { asking = row.model; draw(); }));
      }
      parts.push(box);
    }
    const add = button(DOWNLOAD_ADD_TASK, 'cfg-lk cfg-add', () => host.open(section, ADD_DOWNLOAD_SCREEN, {}));
    add.id = 'cfg-add-download';
    if (allAdded(list, catalog)) { add.disabled = true; add.title = DOWNLOAD_ALL_ADDED; }
    parts.push(add);
    into.replaceChildren(...parts);
  }
  draw();
}

const select = (options, value, onChange) => {
  const s = el('select', 'cfg-in');
  for (const [v, label] of options) {
    const o = el('option', null, label);
    o.value = String(v);
    if (String(v) === String(value)) o.selected = true;
    s.append(o);
  }
  s.addEventListener('change', () => onChange(s.value));
  return s;
};
const field = (label, control, after = null) => {
  const f = el('div', 'cfg-fld');
  f.append(el('label', null, label), control);
  if (after) f.append(after);
  return f;
};

// The task Add a printer type for download: Model, Nozzle and Flow (shown only where the nozzle has
// both), the refusal of a printer type already there under Model, and Add, one save that goes
// back to the Printers section with its green message.
export function drawAddDownload(host, params = {}, { section = 'printers', sectionLabel = 'Printers' } = {}) {
  const configuration = host.context.configuration;
  const read = configuration.current();
  host.title(DOWNLOAD_ADD_TASK, DOWNLOAD_ADD_LINE(read ? read.name : ''), { names: [read ? read.name : ''] });
  host.back(sectionLabel, () => host.open(section, null, {}));
  let choice = { model: params.model, diameter_mm: params.diameter_mm, flow: params.flow };
  let now = null;
  const body = host.body();
  function draw() {
    const catalog = catalogOf(host);
    const current = configuration.current();
    now = addChoices(catalog, current ? current.configuration.download_printers : [], choice);
    choice = { model: now.model, diameter_mm: now.diameter_mm, flow: now.flow };
    const bad = el('div', 'cfg-bad', now.refusal ?? '');
    const fields = [
      field(DOWNLOAD_MODEL, select(now.models.map((m) => [m, m]), now.model, (v) => { choice = { model: v }; draw(); host.changed(); }), bad),
      field(DOWNLOAD_NOZZLE, select(now.sizes.map((d) => [d, `${millimetres(d)} mm`]), now.diameter_mm, (v) => { choice = { ...choice, diameter_mm: Number(v), flow: undefined }; draw(); host.changed(); })),
    ];
    if (now.flows) {
      const words = { standard: DOWNLOAD_FLOW_STANDARD, high_flow: DOWNLOAD_FLOW_HIGH };
      fields.push(field(DOWNLOAD_FLOW, select(now.flows.map((f) => [f, words[f]]), now.flow, (v) => { choice = { ...choice, flow: v }; draw(); host.changed(); })));
    }
    fields[0].querySelector('select').id = 'cfg-dl-model';
    body.replaceChildren(...fields);
  }
  draw();
  host.form({
    task: DOWNLOAD_ADD_TASK, button: DOWNLOAD_ADD,
    // nothing typed: three menus, which never count as typed
    dirty: () => false,
    valid: () => Boolean(now && now.entry),
    revert: () => { choice = {}; draw(); },
    save: () => {
      const catalog = catalogOf(host);
      const entry = now.entry;
      const model = modelOfPrinter(entry.printer, catalog);
      return configuration.save({
        apply: (d) => withAdded(d, entry, catalog),
        line: { what: 'download_printer', how: 'added', name: model, printer: entry.printer, nozzle_flow: entry.nozzle_flow },
        item: null, itemName: model, onItem: true,
        then: { section, screen: null },
      });
    },
  });
}

// A section with For download after its first screen and the task among its screens: the first
// screen draws into a part of the body of its own, so that its redrawing never touches For download.
export function withForDownload(section) {
  const first = section.screens[section.first];
  return {
    ...section,
    screens: {
      ...section.screens,
      [section.first]: (host, params) => {
        const body = host.body();
        const own = el('div', 'cfg-own');
        const tail = el('div', 'cfg-download');
        body.append(own, tail);
        const inner = { context: host.context };
        for (const method of HOST_METHODS) inner[method] = (...args) => host[method](...args);
        inner.body = () => own;
        const handle = first(inner, params);
        drawForDownload(host, tail, { section: section.id });
        return handle;
      },
      [ADD_DOWNLOAD_SCREEN]: (host, params) => drawAddDownload(host, params, { section: section.id, sectionLabel: section.label }),
    },
  };
}
