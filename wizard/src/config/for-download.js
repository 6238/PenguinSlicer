// For download, at the foot of the Printers section, and the task Add a printer type for download
// (the wider profile catalog's design, "In the configuration area", and details, "Add a printer type
// for download" and "Words"; several printers' details, "The Printers section"), drawn in the area's
// host (src/config/sections.js). What the rows, the menus and the two saves are is download-types.js's.
//
// The Printers section's screens are unit 2W2's: the area draws this part after its list
// (withForDownload), so neither unit edits the other's files.
import { el } from '../panel/telling.js';
import { addChoices, allAdded, downloadAddition, downloadRemoval, downloadRows, rowsOf } from './download-types.js';
import { HOST_METHODS } from './sections.js';
import {
  DOWNLOAD_ADD, DOWNLOAD_ADD_LINE, DOWNLOAD_ADD_TASK, DOWNLOAD_ALL_ADDED, DOWNLOAD_FLOW, DOWNLOAD_FLOW_HIGH,
  DOWNLOAD_FLOW_STANDARD, DOWNLOAD_MODEL, DOWNLOAD_NONE, DOWNLOAD_NOZZLE,
  DOWNLOAD_REMOVE, DOWNLOAD_REMOVE_ASK, FOR_DOWNLOAD, FORM_CANCEL, FORM_SAVING,
  millimetres,
} from '../sentences/config-sentences.js';

export { addChoices, allAdded, downloadRows, entryOf, modelOfPrinter, offeredModels, withAdded, withRemoved } from './download-types.js';

// The screen of the task, among the Printers section's screens.
export const ADD_DOWNLOAD_SCREEN = 'add_download';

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
    const parts = [el('h3', 'cfg-grp', FOR_DOWNLOAD)];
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
          const saved = await configuration.save(downloadRemoval(row, catalog));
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
    save: () => configuration.save({ ...downloadAddition(now.entry, catalogOf(host)), then: { section, screen: null } }),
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
