// The Printers section of the configuration area (several printers' details, "The Printers
// section"), in the interface of ../sections.js: the rows of printer connectors and printers
// (`list`), a printer's screen (`printer`), a printer connector's screen (`connector`), the task
// Add a printer connector (`pair`) and the task Add a printer (`add`). Each screen draws in the
// host the area's frame gives it, reads the printers list from the state (`printers`, filled by
// printer.js's createPrintersList) and writes through the printer routes; nothing here goes through
// the configuration's save. What each screen says is worked out in printers-model.js and the
// forms (printer-form.js, connector-form.js, pair-task.js, add-printer-task.js); this module only
// draws it.
//
// createPrintersSection({api, store, clock, printersList, downloads, offsetMin, fill}):
//   printersList  {refresh()}: asked again after every write (optional)
//   downloads     downloads(host, element): draws For download's rows and its task's link under
//                 the printer connectors (unit 2W1's, passed by main.js; optional)
// The host's form gets, beside {dirty, valid, save, revert}: `remove` ({label, press}) for the
// foot's Remove at the right, and `task: true` for a task, which has no Save of its own (its button
// is in the body) and whose dirty() says something was typed.
import { CONNECTOR_GUIDE } from '../../outage-model.js';
import { groupName } from '../../pairing.js';
import { CANCEL, TRY_AGAIN } from '../../sentences.js';
import * as P from '../../sentences/printers-sentences.js';
import { createAddPrinterTask } from './add-printer-task.js';
import { createConnectorForm } from './connector-form.js';
import { button, el, field, heading, input, message, note, openRow, pageLink, quiet, select } from './dom.js';
import { createPairTask } from './pair-task.js';
import { createPrinterForm, KEYS } from './printer-form.js';
import { catalogPrintersOf, connectorAboutLine, connectorRows, connectorTitleLine, removeConnectorQuestion, removePrinterQuestion } from './printers-model.js';

export const PRINTERS_LABEL = 'Printers';
const SECTION = 'printers';
const GUIDES = CONNECTOR_GUIDE.replace(/printer-connector$/, '');
export const LINKS = {
  run: `${CONNECTOR_GUIDE}#start-it`,
  moving: `${CONNECTOR_GUIDE}#moving-the-printer-connector-to-another-computer`,
  whatChanges: `${GUIDES}bambu-lab-printer-ready#what-this-changes-on-the-printer`,
  whereToFind: `${GUIDES}bambu-lab-printer-ready#turning-the-two-modes-on`,
};
const LABELS = { access_code: P.ACCESS_CODE_LABEL, address: P.IP_ADDRESS_LABEL };
const NEW_LABELS = { access_code: P.NEW_ACCESS_CODE, address: P.NEW_IP_ADDRESS };

export function createPrintersSection({ api, store, clock, printersList = null, downloads = null, offsetMin, fill } = {}) {
  const now = () => (clock ? clock.now() : Date.now());
  const timing = () => ({ now: now(), answeredAt: store.get().printers?.answeredAt ?? now(), offsetMin });
  const toList = (host, told = null) => host.open(SECTION, 'list', told ? { told } : {});
  const back = (host) => host.back(PRINTERS_LABEL, () => toList(host));

  // ---- the rows
  function list(host, params = {}) {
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
        const rows = connectorRows(printers, catalogPrintersOf(state), timing());
        if (!rows.length) parts.push(el('p', 'cfg-empty', P.PRINTERS_NONE), note(P.PRINTERS_NONE_HOW, 'cfg-empty-how'));
        for (const c of rows) {
          parts.push(openRow(c.name, [{ text: P.CONNECTOR_ROW_LINE(c.status), amber: false }], () => host.open(SECTION, 'connector', { id: c.id }), 'cfg-conn'));
          const under = el('div', 'cfg-under');
          for (const p of c.printers) under.append(openRow(p.name, p.lines, () => host.open(SECTION, 'printer', { id: p.id }), p.supported ? '' : 'unsupported'));
          under.append(quiet(P.ADD_PRINTER_TO(c.name), 'cfg-add', () => host.open(SECTION, 'add', { connector: c.id })));
          parts.push(under);
        }
        parts.push(quiet(P.ADD_A_CONNECTOR, 'cfg-add', () => host.open(SECTION, 'pair')));
      }
      const tail = el('div', 'cfg-downloads');
      if (downloads) downloads(host, tail);
      body.replaceChildren(...parts, tail);
    }
    draw();
    const unsubscribe = store.subscribe((state, before) => { if (!before || state.printers !== before.printers || state.settingsTable !== before.settingsTable) draw(); });
    return { close: unsubscribe };
  }

  // ---- a printer's screen
  function printer(host, params = {}) {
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
    for (const key of KEYS) secret[key] = { box: el('div', 'cfg-in cfg-sec'), note: el('div', 'cfg-note'), open: null };
    const nozzles = el('div', 'cfg-nozzles');
    let nozzleSign = null;
    const said = el('div', 'cfg-said');

    body.replaceChildren(
      notes,
      field(P.PRINTERS_NAME, nameInput, nameBad),
      asking,
      field(P.SERIAL_NUMBER, serialBox),
      ...KEYS.map((key) => field(LABELS[key], secret[key].box, secret[key].note)),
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
      else if (v.state === 'no_answer') asking.replaceChildren(note(P.VALUES_NO_ANSWER(m.connectorName), 'cfg-asking amber'), quiet(TRY_AGAIN, 'cfg-inlk', () => form.tryAgain()));
      else asking.replaceChildren();
      serialBox.textContent = v.serial ?? '';
      for (const key of KEYS) drawSecret(key, m.fields[key], v);
      drawNozzles(m);
      said.replaceChildren(...(m.formError ? [message('error', [m.formError])] : []));
      host.changed();
    }

    function askRemove() {
      const record = (store.get().printers?.printers ?? []).find((p) => p.id === params.id);
      if (!record) return;
      const { question, line } = removePrinterQuestion(record, groupName(store.get()));
      host.confirm({
        question, line, yes: P.PRINTERS_REMOVE, no: CANCEL,
        onYes: async () => {
          const name = record.name;
          removing = true;
          const removed = await form.remove();
          removing = false;
          if (removed.ok) leave([P.PRINTER_REMOVED(name)]);
          else if (removed.report) host.tell({ kind: 'error', text: [removed.report.message, removed.report.remedy].filter(Boolean).join(' ') });
        },
      });
    }

    host.form({
      dirty: () => form.dirty(),
      valid: () => form.valid(),
      save: async () => {
        const result = await form.save();
        if (result.gone) { leave([P.GONE_PRINTER]); return false; }
        if (result.lines.length) host.tell({ kind: 'ok', text: result.lines.join(' ') });
        return result.ok;
      },
      revert: () => { form.revert(); nameInput.value = form.model().draftName ?? ''; },
      remove: { label: P.REMOVE_PRINTER, press: askRemove },
    });
    unsubscribe = form.subscribe(draw);
    draw();
    return { close() { closed = true; unsubscribe(); form.close(); } };
  }

  // ---- a printer connector's screen
  function connector(host, params = {}) {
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
    const printers = el('div', 'cfg-in ro');
    const moving = el('p', 'cfg-note cfg-guide');
    moving.append(pageLink(P.MOVING_LINK, LINKS.moving));
    const said = el('div', 'cfg-said');
    body.replaceChildren(about, field(P.PRINTERS_NAME, nameInput, nameBad), field(P.ITS_PRINTERS, printers), moving, said);

    function draw() {
      const m = form.model();
      if (closed) return;
      if (m.gone) { if (!removing) leave([P.GONE_CONNECTOR]); return; }
      host.title(m.connector.name, connectorTitleLine(m.connector, groupName(store.get()), timing()));
      const line = connectorAboutLine(m.connector, { offsetMin });
      about.replaceChildren(...(line ? [note(line, 'cfg-under-kind')] : []));
      nameBad.textContent = m.nameProblem ?? '';
      printers.textContent = m.printers.length ? m.printers.map((p) => p.name).join(', ') : P.ITS_PRINTERS_NONE;
      said.replaceChildren(...(m.formError ? [message('error', [m.formError])] : []));
      host.changed();
    }

    function askRemove() {
      const m = form.model();
      if (m.gone) return;
      const { question, line } = removeConnectorQuestion(m.connector, m.printers);
      host.confirm({
        question, line, yes: P.PRINTERS_REMOVE, no: CANCEL,
        onYes: async () => {
          removing = true;
          const removed = await form.remove();
          removing = false;
          if (removed.ok) leave([P.CONNECTOR_REMOVED(m.connector.name)]);
          else if (removed.report) host.tell({ kind: 'error', text: [removed.report.message, removed.report.remedy].filter(Boolean).join(' ') });
        },
      });
    }

    host.form({
      dirty: () => form.dirty(),
      valid: () => form.valid(),
      save: async () => {
        const result = await form.save();
        if (result.gone) { leave([P.GONE_CONNECTOR]); return false; }
        if (result.lines.length) host.tell({ kind: 'ok', text: result.lines.join(' ') });
        return result.ok;
      },
      revert: () => { form.revert(); nameInput.value = form.model().draftName ?? ''; },
      remove: { label: P.REMOVE_CONNECTOR, press: askRemove },
    });
    unsubscribe = form.subscribe(draw);
    draw();
    return { close() { closed = true; unsubscribe(); form.close(); } };
  }

  // ---- the task Add a printer connector
  function pair(host) {
    const task = createPairTask({ api, store, printersList });
    const body = host.body();
    back(host);
    host.title(P.ADD_A_CONNECTOR, P.PAIR_LINE(groupName(store.get())));
    const steps = el('ol', 'cfg-steps');
    const run = el('li', null, `${P.PAIR_STEP_RUN} `);
    run.append(pageLink(P.HOW_TO_RUN, LINKS.run));
    steps.append(run, el('li', null, P.PAIR_STEP_CODE));
    const nameBad = el('div', 'cfg-bad');
    const said = el('div', 'cfg-said');
    const press = async () => {
      const paired = await task.pair();
      if (paired.ok) toList(host, [P.CONNECTOR_PAIRED(paired.name)]);
    };
    const go = button(P.PRINTERS_PAIR, 'cfg-b pri', press);
    const foot = el('div', 'cfg-foot');
    foot.append(go);
    body.replaceChildren(
      steps,
      field(P.PRINTERS_CODE, input('', (v) => task.setCode(v), { max: 64, className: 'big' })),
      field(P.CONNECTOR_NAME_LABEL, input('', (v) => task.setName(v), { max: 40 }), nameBad),
      said,
      foot,
    );
    function draw() {
      const m = task.model();
      nameBad.textContent = m.nameProblem ?? '';
      said.replaceChildren(...(m.message ? [message('error', [m.message])] : []));
      go.disabled = !m.canPair;
      go.textContent = m.busy ? P.PAIRING_BUSY : P.PRINTERS_PAIR;
      host.changed();
    }
    host.form({ task: true, dirty: () => task.typed(), valid: () => task.model().canPair, save: async () => { await press(); return false; }, revert: () => {} });
    const unsubscribe = task.subscribe(draw);
    const unsubscribeList = store.subscribe(draw);
    draw();
    return { close() { unsubscribe(); unsubscribeList(); } };
  }

  // ---- the task Add a printer
  function add(host, params = {}) {
    const task = createAddPrinterTask({ api, store, clock, connectorId: params.connector, printersList, fill });
    const start = task.model();
    back(host);
    if (start.gone) { task.close(); toList(host, [P.GONE_CONNECTOR]); return null; }
    const body = host.body();
    host.title(P.ADD_PRINTER, P.ADD_PRINTER_LINE(start.connector.name));
    const lan = el('p', 'cfg-note', `${P.LAN_ONLY} `);
    lan.append(pageLink(P.WHAT_THIS_CHANGES, LINKS.whatChanges));
    const where = el('p', 'cfg-note');
    where.append(pageLink(P.WHERE_TO_FIND, LINKS.whereToFind));
    const bad = { name: el('div', 'cfg-bad'), serial: el('div', 'cfg-bad'), address: el('div', 'cfg-bad'), access_code: el('div', 'cfg-bad') };
    const said = el('div', 'cfg-said');
    const go = button(P.ADD_PRINTER_BUTTON, 'cfg-b pri', () => task.add());
    const foot = el('div', 'cfg-foot');
    foot.append(go);
    const labels = { name: P.PRINTERS_NAME, serial: P.SERIAL_NUMBER, address: P.IP_ADDRESS_LABEL, access_code: P.ACCESS_CODE_LABEL };
    const max = { name: 40, serial: 32, address: 256, access_code: 256 };
    body.replaceChildren(
      lan, where,
      ...Object.keys(labels).map((key) => field(labels[key], input('', (v) => task.set(key, v), { max: max[key] }), bad[key])),
      said, foot,
    );
    let closed = false;
    let unsubscribe = () => {};
    const leave = (told) => { if (closed) return; closed = true; unsubscribe(); task.close(); toList(host, told); };
    function draw() {
      if (closed) return;
      const m = task.model();
      if (m.gone) { leave([P.GONE_CONNECTOR]); return; }
      for (const key of Object.keys(bad)) bad[key].textContent = m.problems[key] ?? '';
      if (m.waiting) {
        const line = el('div', 'msg info');
        line.append(el('span', 'spin'), document.createTextNode(` ${P.CONNECTING(m.connector.name)}`));
        said.replaceChildren(line);
      } else {
        said.replaceChildren(...(m.message ? [message(m.message.kind, m.message.lines)] : []));
      }
      go.disabled = !m.canAdd;
      go.textContent = m.busy || m.waiting ? P.ADDING_PRINTER : P.ADD_PRINTER_BUTTON;
      host.changed();
    }
    task.onDone(({ lines }) => leave(lines));
    host.form({ task: true, dirty: () => task.typed(), valid: () => task.model().canAdd, save: async () => { await task.add(); return false; }, revert: () => {} });
    unsubscribe = task.subscribe(draw);
    draw();
    return { close() { closed = true; unsubscribe(); task.close(); } };
  }

  return {
    id: SECTION,
    label: PRINTERS_LABEL,
    first: 'list',
    screens: { list, printer, connector, pair, add },
  };
}
