// The Printers section of the configuration area (several printers' details, "The Printers
// section"), in the interface of ../sections.js: the lists of printers and of printer
// connectors (`list`), a printer's screen (`printer`), a printer connector's screen (`connector`), the task
// Add a printer connector (`pair`) and the task Add a printer (`add`). Each screen draws in the
// host the area's frame gives it, reads the printers list of the configuration shown from the host's
// state (`printers`, ../view.js over the list printer.js's createPrintersList fills) and writes through the printer routes; nothing here goes through
// the configuration's save. What each screen says is worked out in printers-model.js and the
// forms (printer-form.js, connector-form.js, pair-task.js, add-printer-task.js); this module only
// draws it.
//
// createPrintersSection({api, store, clock, printersList, offsetMin, fill}):
//   printersList  {refresh()}: asked again after every write (optional)
// For download and its task (`add_download`) are the area's (config/for-download.js), drawn after
// the first screen. The host's form gets, beside {dirty, valid, save, revert}, the optional fields
// of config/form.js: an item's `remove` ({label, confirm}, the confirmation worked out when Remove
// is pressed), and a task's `task` and `button` (its one button, the foot's), its dirty() saying
// something was typed.
import { DOCS_LINKS } from '../../docs-links.js';
import { groupName } from '../../pairing.js';
import { CANCEL, TRY_AGAIN } from '../../sentences.js';
import * as P from '../../sentences/printers-sentences.js';
import { createAddPrinterTask } from './add-printer-task.js';
import { createConnectorForm } from './connector-form.js';
import { button, el, field, heading, input, message, note, openRow, pageLink, quiet, select } from './dom.js';
import { createPairTask } from './pair-task.js';
import { createPrinterForm, KEYS } from './printer-form.js';
import { PRUSA_MODELS, modelOfPrusa } from '../../printer-kind.js';
import { isOnlyMe } from '../view.js';
import { catalogPrintersOf, connectorAboutLine, connectorRows, connectorTitleLine, removeConnectorQuestion, removePrinterQuestion } from './printers-model.js';

export const PRINTERS_LABEL = 'Printers';
const SECTION = 'printers';
// The section's screens by name, which its `screens` object is built from and which the help
// overlay's choice of help text imports (help/screen-help-choice.js).
export const PRINTERS_SCREENS = Object.freeze({ list: 'list', printer: 'printer', connector: 'connector', pair: 'pair', add: 'add' });
// the screens' links to documentation pages (../../docs-links.js)
export const LINKS = {
  run: DOCS_LINKS.connectorStart,
  moving: DOCS_LINKS.connectorMoving,
  whatChanges: DOCS_LINKS.modesChange,
  whereToFind: DOCS_LINKS.modesWhere,
};
const LABELS = { access_code: P.ACCESS_CODE_LABEL, address: P.IP_ADDRESS_LABEL, username: P.USERNAME_LABEL, password: P.PASSWORD_LABEL };
const NEW_LABELS = { access_code: P.NEW_ACCESS_CODE, address: P.NEW_IP_ADDRESS, username: P.NEW_USERNAME, password: P.NEW_PASSWORD };

export function createPrintersSection({ clock, printersList = null, offsetMin, fill, ...page } = {}) {
  const now = () => clock.now();
  // the requests and the state of the configuration a screen is of (../view.js)
  const seenBy = ({ context }) => ({ api: context.api ?? page.api, store: context.store ?? page.store });
  const timing = (store) => ({ now: now(), answeredAt: store.get().printers?.answeredAt ?? now(), offsetMin });
  const toList = (host, told = null) => host.open(SECTION, 'list', told ? { told } : {}, { done: Boolean(told) });
  const back = (host) => host.back(PRINTERS_LABEL, () => toList(host));
  const refusedBy = (host, report) => host.refused({ what: report.message, todo: report.remedy });

  // ---- the rows
  function list(host, params = {}) {
    const { store } = seenBy(host);
    host.title(PRINTERS_LABEL, null);
    if (params.told && params.told.length) host.tell({ kind: 'ok', text: params.told.join(' ') });
    if (!store) return null;
    const body = host.body();
    function draw() {
      const state = store.get();
      const printers = state.printers;
      const parts = [];
      if (!printers) {
        parts.push(note(P.PRINTERS_READING));
      } else if (printers.before === true) {
        parts.push(note(P.PRINTERS_BEING_UPDATED, 'amber'));
      } else {
        const rows = connectorRows(printers, catalogPrintersOf(state), timing(store));
        parts.push(heading(PRINTERS_LABEL));
        if (!rows.length) parts.push(note(P.PRINTERS_NONE, 'cfg-printers-none'));
        for (const p of rows.flatMap((c) => c.printers)) parts.push(openRow(p.name, p.lines, () => host.open(SECTION, 'printer', { id: p.id }), p.supported ? '' : 'unsupported'));
        for (const c of rows) parts.push(quiet(P.ADD_PRINTER_TO(c.name), 'cfg-add', () => host.open(SECTION, 'add', { connector: c.id })));
        parts.push(heading(P.CONNECTORS_HEADING));
        if (!rows.length) parts.push(note(P.PRINTERS_NONE_HOW));
        for (const c of rows) parts.push(openRow(c.name, [{ text: c.status, amber: false }], () => host.open(SECTION, 'connector', { id: c.id }), 'cfg-conn'));
        parts.push(quiet(P.ADD_A_CONNECTOR, 'cfg-add', () => host.open(SECTION, 'pair')));
      }
      body.replaceChildren(...parts);
    }
    draw();
    const unsubscribe = store.subscribe((state, before) => { if (!before || state.printers !== before.printers || state.settingsTable !== before.settingsTable) draw(); });
    return { close: unsubscribe };
  }

  // ---- a printer's screen
  function printer(host, params = {}) {
    const { api, store } = seenBy(host);
    const form = createPrinterForm({ api, store, clock, printerId: params.id, printersList, offsetMin, fill });
    // The screen leaves once, for the list, saying why; a removal of this tab's own says its line.
    let closed = false;
    let removing = false;
    let unsubscribe = () => {};
    const leave = (told) => { if (closed) return; closed = true; unsubscribe(); form.close(); toList(host, told); };
    const body = host.body();
    back(host);
    const start = form.model();
    if (start.gone) { form.close(); toList(host, [P.GONE_PRINTER]); return null; }

    const notes = el('div', 'cfg-notes');
    const nameBad = el('div', 'cfg-bad');
    const nameInput = input(start.draftName, (v) => form.setName(v), { max: 40 });
    const asking = el('div', 'cfg-asking');
    const serialBox = el('div', 'cfg-in ro cfg-whole');
    const secret = {};
    const keys = KEYS[start.kind];
    for (const key of keys) secret[key] = { box: el('div', 'cfg-in cfg-sec'), note: el('div', 'cfg-note'), open: null };
    const nozzles = el('div', 'cfg-nozzles');
    let nozzleSign = null;
    const said = el('div', 'cfg-said');

    body.replaceChildren(
      notes,
      field(P.PRINTERS_NAME, nameInput, nameBad),
      asking,
      // (a Prusa's serial number is not among its values: the title's line ends with its end)
      ...(start.kind === 'bambu' ? [field(P.SERIAL_NUMBER, serialBox)] : []),
      ...keys.map((key) => field(LABELS[key], secret[key].box, secret[key].note)),
      nozzles,
      said,
    );

    function drawSecret(key, f, values) {
      const s = secret[key];
      if (s.open !== f.open) {
        s.open = f.open;
        s.box.className = `cfg-in cfg-sec ${f.open ? 'edit' : 'ro'}`;
        if (f.open) {
          const typed = input(f.typed, (v) => form.type(key, v), { max: 256, className: 'cfg-sec-input', label: NEW_LABELS[key] });
          s.box.replaceChildren(typed, quiet(P.PRINTERS_DO_NOT_CHANGE, 'cfg-inlk', () => form.closeField(key)));
          if (typed.focus) typed.focus();
        } else {
          s.value = el('span', 'cfg-sec-val cfg-whole', '');
          s.box.replaceChildren(s.value, quiet(P.PRINTERS_CHANGE, 'cfg-inlk', () => form.openField(key)));
        }
      }
      if (!f.open) s.value.textContent = values.state === 'shown' ? (f.shown ?? '') : '';
      const line = f.line;
      s.note.textContent = line ? line.text : f.note;
      s.note.className = `cfg-note${line && line.error ? ' bad' : ''}`;
    }

    function drawNozzles(m) {
      const sign = JSON.stringify(m.nozzles);
      if (sign === nozzleSign) return;
      nozzleSign = sign;
      if (!m.nozzles) { nozzles.replaceChildren(); return; }
      const parts = [heading(P.NOZZLES_HEADING)];
      if (m.nozzles.line) parts.push(note(m.nozzles.line.text, `cfg-fitline${m.nozzles.line.amber ? ' amber' : ''}`));
      m.nozzles.rows.forEach((row, i) => {
        const r = el('div', `cfg-row${row.isNew ? ' new' : ''}`);
        if (row.isNew) {
          const pair = el('div', 'cfg-pair cfg-nzrow');
          pair.append(
            select(row.sizes.map((d) => [d, P.PRINTERS_SIZE_MENU(d)]), row.diameter_mm, (v) => form.setNozzle(i, { diameter_mm: Number(v) }), P.PRINTERS_SIZE),
            select(row.flows.map((f) => [f, P.PRINTERS_FLOW_MENU[f]]), row.flow, (v) => form.setNozzle(i, { flow: v }), P.PRINTERS_FLOW),
            quiet(P.PRINTERS_REMOVE, 'cfg-inlk', () => form.removeNozzle(i)),
          );
          r.append(pair, el('div', 'cfg-bad', row.problem ?? ''));
        } else {
          const text = el('div', 'cfg-row-text');
          text.append(el('b', null, row.words));
          if (row.mark) text.append(el('small', null, row.mark));
          const remove = quiet(P.PRINTERS_REMOVE, 'cfg-rowlk', () => form.removeNozzle(i));
          if (row.removeOff) { remove.disabled = true; remove.title = P.LAST_NOZZLE; }
          r.append(text, remove);
        }
        parts.push(r);
      });
      if (m.nozzles.canAdd) parts.push(quiet(P.ADD_NOZZLE, 'cfg-add', () => form.addNozzle()));
      nozzles.replaceChildren(...parts);
    }

    function draw() {
      const m = form.model();
      if (closed) return;
      if (m.gone) { if (!removing) leave([P.GONE_PRINTER]); return; }
      host.title(m.title, m.line);
      notes.replaceChildren(...m.notes.map((n) => note(n.text, `cfg-under-kind${n.amber ? ' amber' : ''}`)));
      nameBad.textContent = m.nameProblem ?? '';
      const v = m.values;
      if (v.state === 'asking') asking.replaceChildren(note(P.ASKING(m.connectorName), 'cfg-asking'));
      else if (v.state === 'not_connected') asking.replaceChildren(note(P.VALUES_NOT_CONNECTED(m.connectorName), 'cfg-asking amber'));
      else if (v.state === 'needs_restart') asking.replaceChildren(note(P.VALUES_NEEDS_RESTART(m.connectorName), 'cfg-asking amber'), quiet(TRY_AGAIN, 'cfg-inlk', () => form.tryAgain()));
      else if (v.state === 'lacks_kind') asking.replaceChildren(note(v.lacks.text, 'cfg-asking amber'), ...(v.lacks.link ? [pageLink(v.lacks.link.text, v.lacks.link.href)] : []));
      else if (v.state === 'no_answer') asking.replaceChildren(note(P.VALUES_NO_ANSWER(m.connectorName), 'cfg-asking amber'), quiet(TRY_AGAIN, 'cfg-inlk', () => form.tryAgain()));
      else asking.replaceChildren();
      serialBox.textContent = v.serial ?? '';
      for (const key of keys) drawSecret(key, m.fields[key], v);
      drawNozzles(m);
      said.replaceChildren(...(m.formError ? [message('error', [m.formError])] : []));
      host.changed();
    }

    // The confirmation Remove this printer opens, worked out when pressed: whether a print is
    // going is read then.
    function removeConfirm() {
      const record = (store.get().printers?.printers ?? []).find((p) => p.id === params.id);
      if (!record) return null;
      const { question, line } = removePrinterQuestion(record, isOnlyMe(store.get()) ? null : groupName(store.get()));
      return {
        question, line, yes: P.PRINTERS_REMOVE, no: CANCEL,
        onYes: async () => {
          const name = record.name;
          removing = true;
          const removed = await form.remove();
          removing = false;
          if (removed.ok) { leave([P.PRINTER_REMOVED(name)]); return true; }
          if (removed.report) {
            host.tell({ kind: 'error', text: [removed.report.message, removed.report.remedy].filter(Boolean).join(' ') });
            refusedBy(host, removed.report);
          }
          return false;
        },
      };
    }

    host.form({
      get name() { return form.model().name ?? start.name; },
      dirty: () => form.dirty(),
      valid: () => form.valid(),
      save: async () => {
        const result = await form.save();
        if (result.gone) { host.refused({ what: P.GONE_PRINTER, gone: true }); leave([P.GONE_PRINTER]); return false; }
        if (result.lines.length) host.tell({ kind: 'ok', text: result.lines.join(' ') });
        if (result.report) refusedBy(host, result.report);
        // a new access code or IP address is tried by the printer connector after this answer
        if (result.ok) host.during(async () => { const refusal = await form.changeEnded(); if (refusal) host.refused(refusal); });
        return result.ok;
      },
      revert: () => { form.revert(); nameInput.value = form.model().draftName ?? ''; },
      remove: { label: P.REMOVE_PRINTER, get confirm() { return removeConfirm(); } },
    });
    unsubscribe = form.subscribe(draw);
    draw();
    return { close() { closed = true; unsubscribe(); form.close(); } };
  }

  // ---- a printer connector's screen
  function connector(host, params = {}) {
    const { api, store } = seenBy(host);
    const form = createConnectorForm({ api, store, connectorId: params.id, printersList });
    let closed = false;
    let removing = false;
    let unsubscribe = () => {};
    const leave = (told) => { if (closed) return; closed = true; unsubscribe(); form.close(); toList(host, told); };
    const body = host.body();
    back(host);
    const start = form.model();
    if (start.gone) { form.close(); toList(host, [P.GONE_CONNECTOR]); return null; }
    const about = el('div', 'cfg-notes');
    const nameBad = el('div', 'cfg-bad');
    const nameInput = input(start.draftName, (v) => form.setName(v), { max: 40 });
    // the configuration it is in, a menu for a user with several
    const several = start.configurations.length > 0;
    const moveLine = el('div', 'cfg-move');
    moveLine.setAttribute('aria-live', 'polite');
    const inMenu = select(start.configurations.map(({ id, name }) => [id, name]), start.configuration, (v) => form.setConfiguration(v), P.CONNECTOR_CONFIGURATION);
    const printers = el('div', 'cfg-in ro');
    const moving = el('p', 'cfg-note cfg-guide');
    moving.append(pageLink(P.MOVING_LINK, LINKS.moving));
    const said = el('div', 'cfg-said');
    body.replaceChildren(
      about, field(P.PRINTERS_NAME, nameInput, nameBad),
      ...(several ? [field(P.CONNECTOR_CONFIGURATION, inMenu, moveLine)] : []),
      field(P.ITS_PRINTERS, printers), moving, said,
    );

    function draw() {
      const m = form.model();
      if (closed) return;
      if (m.gone) { if (!removing) leave([P.GONE_CONNECTOR]); return; }
      host.title(m.connector.name, connectorTitleLine(m.connector, timing(store)));
      const line = connectorAboutLine(m.connector, { offsetMin });
      about.replaceChildren(...(line ? [note(line, 'cfg-under-kind')] : []));
      nameBad.textContent = m.nameProblem ?? '';
      if (inMenu.value !== m.configuration) inMenu.value = m.configuration;
      moveLine.replaceChildren(...(m.movingLine ? [message('info', [m.movingLine])] : []));
      printers.textContent = m.printers.length ? m.printers.map((p) => p.name).join(', ') : P.ITS_PRINTERS_NONE;
      said.replaceChildren(...(m.formError ? [message('error', [m.formError])] : []));
      host.changed();
    }

    function removeConfirm() {
      const m = form.model();
      if (m.gone) return null;
      const { question, line } = removeConnectorQuestion(m.connector, m.printers);
      return {
        question, line, yes: P.PRINTERS_REMOVE, no: CANCEL,
        onYes: async () => {
          removing = true;
          const removed = await form.remove();
          removing = false;
          if (removed.ok) { leave([P.CONNECTOR_REMOVED(m.connector.name)]); return true; }
          if (removed.report) {
            host.tell({ kind: 'error', text: [removed.report.message, removed.report.remedy].filter(Boolean).join(' ') });
            refusedBy(host, removed.report);
          }
          return false;
        },
      };
    }

    host.form({
      get name() { return form.model().connector?.name ?? start.connector.name; },
      dirty: () => form.dirty(),
      valid: () => form.valid(),
      save: async () => {
        const result = await form.save();
        if (result.gone) { host.refused({ what: P.GONE_CONNECTOR, gone: true }); leave([P.GONE_CONNECTOR]); return false; }
        // in another configuration now: nothing of it is left to show here
        if (result.moved) { leave(result.lines); return true; }
        if (result.lines.length) host.tell({ kind: 'ok', text: result.lines.join(' ') });
        if (result.report) refusedBy(host, result.report);
        return result.ok;
      },
      revert: () => { form.revert(); nameInput.value = form.model().draftName ?? ''; },
      remove: { label: P.REMOVE_CONNECTOR, get confirm() { return removeConfirm(); } },
    });
    unsubscribe = form.subscribe(draw);
    draw();
    return { close() { closed = true; unsubscribe(); form.close(); } };
  }

  // ---- the task Add a printer connector
  function pair(host) {
    const { api, store } = seenBy(host);
    const task = createPairTask({ api, store, printersList });
    const body = host.body();
    back(host);
    host.title(P.ADD_A_CONNECTOR, P.PAIR_LINE(groupName(store.get())), { names: [groupName(store.get())] });
    const steps = el('ol', 'cfg-steps');
    const run = el('li', null, `${P.PAIR_STEP_RUN} `);
    run.append(pageLink(P.HOW_TO_RUN, LINKS.run));
    steps.append(run, el('li', null, P.PAIR_STEP_CODE));
    const nameBad = el('div', 'cfg-bad');
    const said = el('div', 'cfg-said');
    // The task's one button is the foot's (the area draws it from `button`).
    const press = async () => {
      const paired = await task.pair();
      if (paired.ok) { toList(host, [P.CONNECTOR_PAIRED(paired.name)]); return true; }
      if (paired.report) refusedBy(host, paired.report);
      return false;
    };
    body.replaceChildren(
      steps,
      field(P.PRINTERS_CODE, input('', (v) => task.setCode(v), { max: 64, className: 'big' })),
      field(P.CONNECTOR_NAME_LABEL, input('', (v) => task.setName(v), { max: 40 }), nameBad),
      said,
    );
    function draw() {
      const m = task.model();
      nameBad.textContent = m.nameProblem ?? '';
      said.replaceChildren(...(m.message ? [message('error', [m.message])] : []));
      host.changed();
    }
    host.form({
      task: P.ADD_A_CONNECTOR, button: P.PRINTERS_PAIR,
      dirty: () => task.typed(), valid: () => task.model().canPair, save: press, revert: () => {},
    });
    const unsubscribe = task.subscribe(draw);
    const unsubscribeList = store.subscribe(draw);
    draw();
    return { close() { unsubscribe(); unsubscribeList(); } };
  }

  // ---- the task Add a printer
  function add(host, params = {}) {
    const { api, store } = seenBy(host);
    const task = createAddPrinterTask({ api, store, clock, connectorId: params.connector, printersList, fill });
    const start = task.model();
    back(host);
    if (start.gone) { task.close(); toList(host, [P.GONE_CONNECTOR]); return null; }
    const body = host.body();
    const kind = select([['bambu', P.BAMBU_LAB], ['prusa', P.PRUSA]], start.kind, (v) => task.setKind(v), P.KIND_OF_PRINTER);
    const kindField = field(P.KIND_OF_PRINTER, kind);
    const prusa = select([['', P.CHOOSE_A_MODEL], ...PRUSA_MODELS.map((m) => [m, modelOfPrusa(m)])], start.prusa ?? '', (v) => task.setPrusa(v), P.MODEL_OF_PRUSA);
    const prusaField = field(P.MODEL_OF_PRUSA, prusa);
    const lan = el('p', 'cfg-note', `${P.LAN_ONLY} `);
    lan.append(pageLink(P.WHAT_THIS_CHANGES, LINKS.whatChanges));
    const where = el('p', 'cfg-note');
    where.append(pageLink(P.WHERE_TO_FIND, LINKS.whereToFind));
    // every field of both kinds, made once, so that what was typed stays; those of the kind chosen are drawn
    const labels = {
      name: P.PRINTERS_NAME, serial: P.SERIAL_NUMBER, address: P.IP_ADDRESS_LABEL, access_code: P.ACCESS_CODE_LABEL,
      username: P.USERNAME_LABEL, password: P.PASSWORD_LABEL,
    };
    const max = { name: 40, serial: 32 };
    const bad = {};
    const fields = {};
    for (const key of Object.keys(labels)) {
      bad[key] = el('div', 'cfg-bad');
      fields[key] = field(labels[key], input('', (v) => task.set(key, v), { max: max[key] ?? 256 }), bad[key]);
    }
    // why no Prusa can be added through this printer connector, in place of the fields
    const lacks = el('div', 'cfg-lacks');
    lacks.setAttribute('aria-live', 'polite');
    let titled = null;
    let lacksKey = null;
    function drawLacks(m) {
      const key = JSON.stringify(m);
      if (key === lacksKey) return;
      lacksKey = key;
      if (!m) { lacks.replaceChildren(); return; }
      const box = message('warn', [m.text]);
      if (m.link) box.append(pageLink(m.link.text, m.link.href));
      const parts = [box];
      for (const other of m.others) {
        const line = el('p', 'cfg-other', `${P.CAN_ADD_IT(other.name)} `);
        line.append(button(P.ADD_IT_TO(other.name), 'cfg-b', () => task.setConnector(other.id)));
        parts.push(line);
      }
      lacks.replaceChildren(...parts);
    }
    const said = el('div', 'cfg-said');
    const asked = el('div', 'cfg-asked');
    let askedKey = null;
    function drawAsked(m) {
      const key = m.lacks ? '' : m.kind;
      if (key === askedKey) return;
      askedKey = key;
      asked.replaceChildren(...(m.kind === 'bambu' ? [lan, where] : []), ...(m.lacks ? [] : m.keys.map((k) => fields[k])));
    }
    body.replaceChildren(kindField, prusaField, asked, lacks, said);
    let closed = false;
    let unsubscribe = () => {};
    const leave = (told) => { if (closed) return; closed = true; unsubscribe(); task.close(); toList(host, told); };
    function draw() {
      if (closed) return;
      const m = task.model();
      if (m.gone) { leave([P.GONE_CONNECTOR]); return; }
      if (titled !== m.connector.name) {
        titled = m.connector.name;
        host.title(P.ADD_PRINTER, P.ADD_PRINTER_LINE(titled), { names: [titled] });
      }
      kindField.hidden = !m.kinds;
      prusaField.hidden = m.kind !== 'prusa';
      for (const menu of [kind, prusa]) menu.disabled = m.busy || m.waiting;
      for (const key of Object.keys(bad)) bad[key].textContent = m.problems[key] ?? '';
      drawAsked(m);
      drawLacks(m.lacks);
      if (m.waiting) {
        const line = el('div', 'msg info');
        line.append(el('span', 'spin'), document.createTextNode(` ${P.CONNECTING(m.connector.name)}`));
        said.replaceChildren(line);
      } else {
        said.replaceChildren(...(m.message ? [message(m.message.kind, m.message.lines)] : []));
      }
      host.changed();
    }
    task.onDone(({ lines }) => leave(lines));
    // The task's one button is the foot's: "Add printer", "Adding…" while the addition waits for
    // its result, which its save waits for: a user who leaves meanwhile is asked nothing, and hears of
    // a refusal where they are.
    host.form({
      task: P.ADD_PRINTER,
      button: P.ADD_PRINTER_BUTTON,
      saving: P.ADDING_PRINTER,
      dirty: () => task.typed(),
      valid: () => task.model().canAdd,
      save: async () => {
        await task.add();
        const refusal = await task.ended();
        if (refusal) host.refused(refusal);
        return false;
      },
      revert: () => {},
    });
    unsubscribe = task.subscribe(draw);
    draw();
    return { close() { closed = true; unsubscribe(); task.close(); } };
  }

  return {
    id: SECTION,
    label: PRINTERS_LABEL,
    first: PRINTERS_SCREENS.list,
    screens: {
      [PRINTERS_SCREENS.list]: list,
      [PRINTERS_SCREENS.printer]: printer,
      [PRINTERS_SCREENS.connector]: connector,
      [PRINTERS_SCREENS.pair]: pair,
      [PRINTERS_SCREENS.add]: add,
    },
  };
}
