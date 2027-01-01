// The printer-status icon and the printer details (wizard/README-details.md, "The printer-status
// icon"; decisions 43 and 44), drawn into the mockup's #pstat and #pstat-pop from the store's
// `printerStatus` (printer.js) by printer-model.js's iconOf and detailsOf. Every sentence is set
// as text.
//
// The details are a joined box that grows down from the icon: they open after the pointer rests
// on the icon for DETAILS_OPEN_MS, stay open while the pointer is over the icon or the details,
// and close DETAILS_CLOSE_MS after it leaves both; a click opens them and pins them until a click
// elsewhere, Escape, × or a second click on the icon; a click on details the pointer opened pins
// them; a tap or Enter is a click (a touch pointer never opens them by resting). Opening them
// closes the change details. The icon has no tooltip; its accessible name is the one sentence a
// screen reader hears. In advanced settings the icon and its details move into advanced settings' own
// name line, as the mockup's do, so that the icon stays on top of every step.
//
// Below the details' rows (phase 5 item 4): with no printer paired, the pairing form (the field
// "Pairing code" and Pair, pairing.js); with a printer paired, Unpair this printer, which asks in a
// confirmation first. Both are built once and kept while the rows above them are drawn afresh, so
// that a code being typed, and the focus in its field, outlive each answer of GET /api/printer.
import { DETAILS_CLOSE_MS, DETAILS_OPEN_MS, NEWS_WINDOW_MS } from '../page-constants.js';
import { groupName, unpairModel } from '../pairing.js';
import * as O from '../outage-sentences.js';
import { detailsOf, iconOf, isPrinter, stopFollowingOf } from '../printer-model.js';
import * as T from '../printer-sentences.js';
import { printerRowsOf, printerSubOf, severalIconOf, supportedOf } from '../several-printers.js';
import * as S from '../sentences/send-sentences.js';
import { el } from './telling.js';

// Several printers (several printers' details, "The printer-status icon"): while the printers list
// is read from a front server of now (the store's `printers`, `before` false), the icon counts the
// supported printers by severalIconOf's rules, and the details list them, each row with its dot,
// word, line and badge; a row opens that printer's details as built (detailsOf), headed by its
// second line (printerSubOf), less the pairing form, Unpair and the two fields of a connection
// change, which the Printers section holds. With no supported printer, "How to pair a printer"
// opens the configuration area on the task that pairs a printer connector (`openConfig`), under
// "PenguinSlicer cannot send to your printers yet." when the user's printers are not
// supported. While the configuration area is open (the store's `configOpen`) the icon and its
// details sit in the area's band, as they do in advanced settings.
const listOf = (state) => (state.printers && !state.printers.before ? state.printers : null);
const catalogOf = (state) => (state.settingsTable && state.settingsTable.catalog && Array.isArray(state.settingsTable.catalog.printers) ? state.settingsTable.catalog.printers : []);

const { CLOSE_DETAILS } = T;

// The details' width at most, and their least gap from the panel's left edge (the mockup's).
const DETAILS_MAX_PX = 340;
const DETAILS_LEFT_GAP_PX = 8;

// createPrinterIcon(root, {store, clock, closeChangeDetails, offsetMin, pairing, confirm, printing}):
// `pairing` is pairing.js's (none: no form and no Unpair), `confirm(anchor, {question, go, keep})`
// the panel's confirmation, `printing` printing.js's (none: no Stop following).
//
// `connectionChange` (connection-change.js; none: no fields) gives the two fields "Change the access
// code" and "Change the IP address", for every paired printer whose answer names its `id`, kept as
// the pairing form is, between the rows and the grey "Troubleshooting details" of a printer that
// cannot be connected to; `caseShown(name)` is told each case whose text the details show.
//
// The last ending (the design of Mon 2026-12-07): `seen` (seen-endings.js; none: every ending
// unseen, nothing kept) says whether this user has seen an ending, is told each badge drawn, and is
// told the ending the details show when they open (opening them counts as seeing it); the badge
// sits on the glyph (`.pbadge`), apart from the word. `newsWindowMs` is the news window.
//
// `cameraView({changed})` makes the camera view (panel/camera-view.js; none: no camera), kept here and
// put at the end of the open printer's details at each drawing; it closes with the details.
export function createPrinterIcon(root, {
  store, clock, closeChangeDetails = () => {}, offsetMin, pairing = null, confirm = null, printing = null,
  connectionChange = null, caseShown = () => {}, seen = null, newsWindowMs = NEWS_WINDOW_MS, openConfig = null, cameraView = null,
}) {
  const gear = root.querySelector('#config-open');
  const icon = root.querySelector('#pstat');
  const pop = root.querySelector('#pstat-pop');
  const header = root.querySelector('#wiz-header');
  const brandRow = header.querySelector('.brand-row');
  const advBrand = root.querySelector('#adv-brand');
  const configBrand = root.querySelector('#config .adv-brand');
  let pinned = false;
  let openTimer = null;
  let closeTimer = null;
  let place_ = 'header';        // where the icon sits: 'header', 'advanced' or 'config'
  let openRow = null;           // the printer whose details are open in the list, by id
  const camera = cameraView ? cameraView({ changed: () => place() }) : null;

  // The rows, drawn afresh, and below them the pairing form or Unpair this printer, kept.
  const main = el('div', 'pp-main');
  const tail = el('div', 'pp-tail');
  // the two fields of a change, kept; and the grey "Troubleshooting details", drawn afresh
  const changeBox = el('div', 'pp-change');
  changeBox.hidden = true;
  const trouble = el('div', 'pp-trouble');
  trouble.hidden = true;
  pop.replaceChildren(main, changeBox, trouble, tail);

  // Each field: its toggle ("Change the access code"), and under it, when open, its label, the
  // field and Save, and where the value is on the printer's screen; the line under the field
  // whenever there is one. A field opened or closed by the user stays so; else it is open when the
  // case asks for it (the access code's, when the printer rejected the access code).
  const fields = {};
  const userOpened = {};
  for (const key of ['access_code', 'address']) {
    const box = el('div', `pp-field pp-field-${key}`);
    const toggle = el('button', 'linkish pp-change-toggle', O.CHANGE[key]);
    toggle.type = 'button';
    toggle.setAttribute('aria-expanded', 'false');
    const form = el('form', 'pp-change-form');
    form.noValidate = true;
    form.hidden = true;
    const label = el('label', 'pp-change-label', O.NEW_VALUE[key]);
    const input = el('input');
    input.type = 'text';
    input.id = `pp-change-${key}`;
    input.autocomplete = 'off';
    input.spellcheck = false;
    input.maxLength = 256;
    input.setAttribute('autocapitalize', 'off');
    label.htmlFor = input.id;
    const save = el('button', 'btn small primary', O.SAVE);
    save.type = 'submit';
    const row = el('div', 'pp-change-row');
    row.append(input, save);
    const where = el('div', 'pp-change-where', O.WHERE_ON_SCREEN[key]);
    form.append(label, row, where);
    const line = el('div', 'pp-change-line');
    line.setAttribute('aria-live', 'polite');
    line.hidden = true;
    input.setAttribute('aria-describedby', `pp-change-${key}-line`);
    line.id = `pp-change-${key}-line`;
    box.append(toggle, form, line);
    changeBox.append(box);
    fields[key] = { toggle, form, input, save, line };
    toggle.addEventListener('click', (event) => {
      event.stopPropagation();
      userOpened[key] = form.hidden;
      drawChange();
      if (!form.hidden) input.focus();
    });
    input.addEventListener('input', () => drawChange());
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      if (!connectionChange) return;
      const outcome = await connectionChange.save(key, input.value);
      // an accepted value leaves the field: the tab keeps it in its memory only
      if (outcome.ok) input.value = '';
      drawChange();
    });
  }
  let openByCase = null;

  function drawChange() {
    const m = connectionChange && !listOf(store.get()) ? connectionChange.model() : null;
    changeBox.hidden = !m || !m.offered;
    if (!m || !m.offered) return;
    for (const [key, f] of Object.entries(fields)) {
      const field = m.fields[key];
      const open = userOpened[key] ?? (openByCase === key);
      f.form.hidden = !open;
      f.toggle.setAttribute('aria-expanded', String(open));
      f.input.disabled = field.off && !field.busy;
      f.save.disabled = field.off || field.busy || !f.input.value.trim();
      f.save.setAttribute('aria-busy', String(field.busy));
      const said = field.line;
      const key2 = said ? JSON.stringify(said) : '';
      if (f.line.dataset.said !== key2) {
        f.line.dataset.said = key2;
        f.line.replaceChildren();
        if (said) {
          f.line.append(document.createTextNode(said.text));
          if (said.link) {
            const a = el('a', null, said.link.text);
            a.href = said.link.href;
            a.target = '_blank';
            a.rel = 'noopener';
            f.line.append(document.createTextNode(' '), a);
          }
        }
      }
      f.line.hidden = !said;
      f.line.classList.toggle('pp-change-refused', Boolean(said && said.error));
    }
  }
  if (connectionChange) connectionChange.subscribe(() => { if (!pop.hidden) drawChange(); });

  const form = el('form', 'pp-pair');
  form.noValidate = true;
  const codeLabel = el('label', 'pp-pair-label', T.PAIRING_CODE);
  const code = el('input');
  code.type = 'text';
  code.id = 'pp-code';
  code.name = 'code';
  code.autocomplete = 'off';
  code.spellcheck = false;
  code.maxLength = 32;
  code.setAttribute('autocapitalize', 'characters');
  codeLabel.htmlFor = code.id;
  const pairButton = el('button', 'btn small primary', T.PAIR);
  pairButton.type = 'submit';
  const pairRow = el('div', 'pp-pair-row');
  pairRow.append(code, pairButton);
  const pairError = el('div', 'pp-error');
  pairError.setAttribute('role', 'alert');
  code.setAttribute('aria-describedby', 'pp-code-error');
  pairError.id = 'pp-code-error';
  form.append(codeLabel, pairRow, pairError);

  // Stop following (phase 5 item 7), for the sender of a print gone quiet: kept, as the form is,
  // so that the link is not replaced under the pointer, nor its confirmation's anchor taken away,
  // at each answer of GET /api/printer. It stands right under the rows' "No news since …".
  const stopBox = el('div', 'pp-stop-box');
  const stopLink = el('button', 'linkish pp-stop', T.STOP_FOLLOWING);
  stopLink.type = 'button';
  // its refusal's sentence, where the link is (printing.stopState), and the link off for a rate
  // limit's wait, also for a delivery job the page does not follow
  const stopLine = el('div', 'pp-stop-error');
  stopLine.setAttribute('role', 'alert');
  stopLine.hidden = true;
  stopBox.append(stopLink, stopLine);
  stopBox.hidden = true;

  const unpairBox = el('div', 'pp-unpair');
  const unpairLink = el('button', 'linkish pp-unpair-link', T.UNPAIR_LINK);
  unpairLink.type = 'button';
  const unpairLine = el('div', 'pp-note pp-unpair-line');
  unpairLine.setAttribute('aria-live', 'polite');
  unpairBox.append(unpairLink, unpairLine);
  tail.append(stopBox, form, unpairBox);
  let stopping = false;

  function drawTail() {
    // read from the printers list, the details hold no pairing form, Unpair or Stop following
    if (listOf(store.get())) { tail.hidden = true; return; }
    const status = store.get().printerStatus;
    const printer = status && isPrinter(status.printer) ? status.printer : null;
    const m = pairing ? pairing.model() : null;
    const delivery = printing ? stopFollowingOf(printer) : null;
    stopBox.hidden = !delivery;
    const said = delivery && printing.stopState ? printing.stopState(delivery) : null;
    stopLink.disabled = stopping || Boolean(said && said.off);
    const line = said && said.what ? [said.what, said.todo].filter(Boolean).join(' ') : '';
    if (stopLine.textContent !== line) stopLine.textContent = line;
    stopLine.hidden = !line;
    form.hidden = !m || !printer || printer.state !== 'no_printer';
    unpairBox.hidden = !m || !printer || printer.state === 'no_printer';
    tail.hidden = form.hidden && unpairBox.hidden && stopBox.hidden;
    if (!m) return;
    // the field is off only for a rate limit's wait: while Pair waits for its answer it keeps its
    // focus and its text, so that a wrong code can be corrected at once
    code.disabled = m.off && !m.busy;
    pairButton.disabled = m.off || !pairing.canPair(code.value);
    pairButton.setAttribute('aria-busy', String(m.busy));
    pairError.textContent = m.error ?? '';
    pairError.hidden = !m.error;
    if (printer && printer.state !== 'no_printer') {
      const u = unpairModel(printer, m.unpairRefused);
      unpairLink.disabled = u.off || m.unpairBusy;
      const text = u.refused ?? u.line ?? '';
      unpairLine.textContent = text;
      unpairLine.hidden = !text;
      unpairLine.classList.toggle('pp-error', Boolean(u.refused));
    }
  }

  if (printing) {
    stopLink.addEventListener('click', async (event) => {
      event.stopPropagation();
      const delivery = stopFollowingOf(store.get().printerStatus && store.get().printerStatus.printer);
      const said = delivery && printing.stopState ? printing.stopState(delivery) : null;
      if (!delivery || stopping || (said && said.off)) return;
      const go = confirm ? await confirm(stopLink, { question: T.STOP_QUESTION, go: T.STOP_FOLLOWING, keep: T.KEEP_FOLLOWING }) : true;
      if (!go) { stopLink.focus(); return; }
      stopping = true;
      drawTail();
      try {
        await printing.stopFollowing(delivery);
      } finally {
        stopping = false;
        drawTail();
      }
    });
    // the link's wait and sentence change with printing's state
    if (printing.subscribe) printing.subscribe(() => { if (!pop.hidden) drawTail(); });
  }

  if (pairing) {
    code.addEventListener('input', () => { pairing.typed(); drawTail(); });
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const outcome = await pairing.pair(code.value);
      if (outcome.ok) code.value = '';
      drawTail();
    });
    unpairLink.addEventListener('click', async (event) => {
      event.stopPropagation();
      const printer = store.get().printerStatus && store.get().printerStatus.printer;
      if (!printer || !confirm) return;
      const go = await confirm(unpairLink, {
        question: T.UNPAIR_QUESTION(printer.name, groupName(store.get())), go: T.UNPAIR, keep: T.KEEP,
      });
      if (go) await pairing.unpair();
      else unpairLink.focus();
    });
    pairing.subscribe(() => { drawTail(); place(); });
  }

  const cancel = (timer) => { if (timer !== null) clock.cancel(timer); return null; };
  const isOpen = () => !pop.hidden;

  // the badge on the glyph: red "!" for a failure, a green tick for a finish, a grey square for a
  // stop; hidden from a screen reader, which hears the icon's sentence
  const badge = el('span', 'pbadge');
  badge.setAttribute('aria-hidden', 'true');
  badge.hidden = true;
  icon.querySelector('svg').after(badge);
  const BADGE_TEXT = { failed: '!', done: '✓', stopped: '' };

  const unpairedOf = (status) => (status && typeof status.unpairedAt === 'number' ? status.unpairedAt : null);
  function drawIcon(state) {
    const status = state.printerStatus;
    const hidden = Boolean(status && !status.offered);
    icon.hidden = hidden;
    if (hidden) { close(); return; }
    // (no badge until the browser's record of seen endings has been read once)
    const seenOf = seen ? (id) => !seen.known() || seen.isSeen(id) : () => false;
    const list = listOf(state);
    const model = list
      ? severalIconOf(list.printers, catalogOf(state), { now: clock.now(), answeredAt: list.answeredAt ?? clock.now(), offsetMin, newsWindowMs, seen: seenOf })
      : iconOf(status ? status.printer : null, {
        now: clock.now(), answeredAt: status ? status.answeredAt : clock.now(), offsetMin, newsWindowMs,
        unpairedAt: unpairedOf(status), seen: seenOf,
      });
    icon.className = `pstat s-${model.key}`;
    icon.querySelector('.ptext').textContent = model.text;
    icon.setAttribute('aria-label', model.sentence);
    badge.hidden = !model.badge;
    badge.className = model.badge ? `pbadge b-${model.badge.kind}` : 'pbadge';
    badge.textContent = model.badge ? BADGE_TEXT[model.badge.kind] : '';
    if (model.badge && seen) seen.badgeDrawn(model.badge);
  }

  let shownInDetails = null;   // the ending whose sentence the open details show, for "seen"
  function headOf(title) {
    const head = el('div', 'pp-head');
    head.append(el('span', 'pp-title', title ?? ''));
    const x = el('button', 'pp-close', '×');
    x.type = 'button';
    x.setAttribute('aria-label', CLOSE_DETAILS);
    x.addEventListener('click', (event) => { event.stopPropagation(); close(); });
    head.append(x);
    return head;
  }

  // The details read from the printers list: every supported printer's row, one open at a time.
  function drawList(list) {
    const state = store.get();
    const catalog = catalogOf(state);
    const printers = supportedOf(list.printers, catalog);
    const options = { now: clock.now(), answeredAt: list.answeredAt ?? clock.now(), offsetMin, newsWindowMs };
    const seenOf = seen ? (id) => !seen.known() || seen.isSeen(id) : () => false;
    const title = printers.length === 0 ? T.NO_PRINTER_TITLE : (printers.length === 1 ? S.DETAILS_PRINTER : S.DETAILS_PRINTERS);
    const nodes = [headOf(title)];
    const focused = camera && camera.node.contains(document.activeElement) ? document.activeElement : null;
    shownInDetails = null;
    if (!printers.length) {
      if (list.printers.length) nodes.push(el('div', 'pp-note', S.CANNOT_SEND_YET));
      const note = el('div', 'pp-note', T.NEEDS_PAIRING);
      const how = el('button', 'linkish pp-how-to-pair', T.HOW_TO_PAIR);
      how.type = 'button';
      how.addEventListener('click', (event) => { event.stopPropagation(); close(); if (openConfig) openConfig('printers', 'pair'); });
      note.append(textNode(' '), how);
      nodes.push(note);
    }
    if (openRow && !printers.some((p) => p.id === openRow)) openRow = null;
    const ul = el('ul', 'pp-list');
    for (const r of printerRowsOf(list.printers, catalog, { ...options, seen: seenOf, configurations: state.configurations })) {
      if (r.heading) { ul.append(el('li', 'pp-config', r.heading)); continue; }
      const li = el('li', `pp-row${openRow === r.id ? ' open' : ''}`);
      const b = el('button', 'pp-row-btn');
      b.type = 'button';
      b.dataset.printer = r.id;
      b.setAttribute('aria-expanded', String(openRow === r.id));
      const mid = el('span', 'pp-mid');
      const top = el('span', 'pp-top');
      top.append(el('span', 'pp-name', r.name), el('span', `pp-word s-${r.key}`, r.word));
      mid.append(top);
      if (r.line) mid.append(el('span', 'pp-line', r.line));
      b.append(el('span', `pp-dot s-${r.key}`), mid);
      if (r.badge) {
        const badgeKind = { failed: '!', done: '✓', stopped: '' }[r.badge] ?? '';
        const mark = el('span', `pp-badge b-${r.badge}`, badgeKind);
        mark.setAttribute('aria-hidden', 'true');
        b.append(mark);
      }
      b.addEventListener('click', (event) => {
        event.stopPropagation();
        openRow = openRow === r.id ? null : r.id;
        drawDetails();
        if (openRow && seen && shownInDetails) seen.acted(shownInDetails);
      });
      li.append(b);
      if (openRow === r.id) {
        const p = printers.find((x) => x.id === r.id);
        const model = detailsOf(p, options);
        shownInDetails = model.shown ?? null;
        const detail = el('div', 'pp-detail');
        detail.append(el('div', 'pp-sub', printerSubOf(p)), ...rowNodes(model.rows));
        if (camera) { camera.show(p); detail.append(camera.node); }
        if (model.case) caseShown(model.case);
        li.append(detail);
      }
      ul.append(li);
    }
    if (printers.length) nodes.push(ul);
    if (camera && !openRow) camera.show(null);
    main.replaceChildren(...nodes);
    // the camera view is kept across a drawing, and so is the focus on one of its buttons
    if (focused && camera.node.contains(focused)) focused.focus({ preventScroll: true });
    trouble.hidden = true;
    trouble.replaceChildren();
    drawChange();
    drawTail();
    place();
  }
  const textNode = (text) => document.createTextNode(text);

  function drawDetails() {
    const list = listOf(store.get());
    if (list) { drawList(list); return; }
    const status = store.get().printerStatus;
    const model = detailsOf(status ? status.printer : null, {
      now: clock.now(), answeredAt: status ? status.answeredAt : clock.now(), offsetMin, newsWindowMs,
      unpairedAt: unpairedOf(status),
    });
    shownInDetails = model.shown ?? null;
    const nodes = [headOf(model.title)];
    // the heading's second line: the serial number's end and the IP address
    if (model.sub) nodes.push(el('div', 'pp-sub', model.sub));
    nodes.push(...rowNodes(model.rows));
    main.replaceChildren(...nodes);
    // the grey troubleshooting details, under the two fields
    trouble.hidden = !model.trouble;
    trouble.replaceChildren(...(model.trouble ? [el('div', 'pp-trouble-head', model.trouble.title), ...model.trouble.lines.map((l) => el('div', null, l))] : []));
    openByCase = model.open ?? null;
    if (model.case) caseShown(model.case);
    drawChange();
    drawTail();
    place();
  }

  // The nodes of the details' rows (detailsOf's).
  function rowNodes(rows) {
    const nodes = [];
    for (const row of rows) {
      if (row.heading) {
        nodes.push(el('div', 'pp-todo-head', row.heading));
      } else if (row.steps) {
        const list = el('ol', 'pp-steps');
        for (const s of row.steps) {
          const item = el('li', null, s.text);
          if (s.link) {
            const a = el('a', null, s.link.text);
            a.href = s.link.href;
            a.target = '_blank';
            a.rel = 'noopener';
            item.append(document.createTextNode(' '), a);
          }
          list.append(item);
        }
        nodes.push(list);
      } else if (row.grid) {
        const grid = el('dl', 'pp-grid');
        for (const [label, value] of row.grid) grid.append(el('dt', null, label), el('dd', null, value));
        nodes.push(grid);
      } else if (row.bar !== undefined) {
        const bar = el('div', 'pp-bar');
        const fill = el('div');
        fill.style.width = `${Math.max(0, Math.min(1, row.bar)) * 100}%`;
        bar.append(fill);
        nodes.push(bar);
      } else if (row.late) {
        nodes.push(el('div', 'pp-note pp-late', row.late));
      } else if (row.ending) {
        // the last ending's sentence, in ink
        nodes.push(el('div', 'pp-note pp-ending', row.ending));
      } else if (row.amber) {
        // what failed, and a printer notice: in amber
        nodes.push(el('div', 'pp-note pp-amber', row.amber));
      } else {
        const note = el('div', 'pp-note', row.note);
        if (row.link) {
          const a = el('a', null, row.link.text);
          a.href = row.link.href;
          a.target = '_blank';
          a.rel = 'noopener';
          note.append(document.createTextNode(' '), a);
        }
        nodes.push(note);
      }
    }
    return nodes;
  }

  // Joined to the icon: the details' top-right corner under the icon's right edge, at least
  // DETAILS_LEFT_GAP_PX clear of the panel's left edge (the mockup's placePrinterPop).
  function place() {
    if (!isOpen()) return;
    const host = pop.parentNode.getBoundingClientRect();
    const b = icon.getBoundingClientRect();
    pop.style.top = `${b.bottom - host.top - 1}px`;
    pop.style.right = `${Math.max(0, host.right - b.right)}px`;
    pop.style.left = 'auto';
    // (a camera picture under a long list, in a short panel: the details scroll inside themselves)
    pop.style.maxHeight = `${Math.max(0, window.innerHeight - b.bottom - DETAILS_LEFT_GAP_PX)}px`;
    pop.style.width = `${Math.min(b.right - host.left - DETAILS_LEFT_GAP_PX, DETAILS_MAX_PX)}px`;
  }

  function open(pin) {
    pinned = pinned || pin;
    openTimer = cancel(openTimer);
    closeTimer = cancel(closeTimer);
    if (isOpen() || icon.hidden) return;
    closeChangeDetails();
    pop.hidden = false;
    icon.setAttribute('aria-expanded', 'true');
    drawDetails();
    // opening the details counts as an action: the ending they tell is seen
    if (seen && shownInDetails) seen.acted(shownInDetails);
  }

  function close() {
    openTimer = cancel(openTimer);
    closeTimer = cancel(closeTimer);
    pinned = false;
    if (!isOpen()) return;
    pop.hidden = true;
    icon.setAttribute('aria-expanded', 'false');
    if (camera) camera.close();
    // a refusal of an unpairing goes with the details; a code being typed stays
    if (pairing) pairing.detailsClosed();
    // the fields open again as the case asks, at the next opening
    for (const key of Object.keys(userOpened)) delete userOpened[key];
  }

  icon.addEventListener('click', (event) => {
    event.stopPropagation();
    if (!isOpen()) open(true);
    else if (!pinned) { pinned = true; openTimer = cancel(openTimer); closeTimer = cancel(closeTimer); }
    else close();
  });
  pop.addEventListener('click', (event) => {
    event.stopPropagation();
    pinned = true;
    closeTimer = cancel(closeTimer);
  });
  for (const target of [icon, pop]) {
    target.addEventListener('pointerenter', (event) => {
      if (event.pointerType === 'touch') return;
      closeTimer = cancel(closeTimer);
      if (target === icon && !isOpen()) {
        openTimer = cancel(openTimer);
        openTimer = clock.after(DETAILS_OPEN_MS, () => { openTimer = null; open(false); });
      }
    });
    target.addEventListener('pointerleave', (event) => {
      if (event.pointerType === 'touch') return;
      openTimer = cancel(openTimer);
      if (pinned || !isOpen()) return;
      closeTimer = cancel(closeTimer);
      closeTimer = clock.after(DETAILS_CLOSE_MS, () => { closeTimer = null; if (!pinned) close(); });
    });
  }
  // a click elsewhere closes them, but not one in a confirmation they opened (Unpair's)
  document.addEventListener('click', (event) => {
    if (!isOpen() || pop.contains(event.target) || icon.contains(event.target)) return;
    if (event.target instanceof Element && event.target.closest('[role="alertdialog"]')) return;
    close();
  }, true);
  // Escape closes the details, but not one meant for another box: pressed inside another dialog,
  // or taken by a box that stops it on its way (a confirmation does), as the bubbling phase sees
  document.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape' || !isOpen() || event.defaultPrevented) return;
    const box = event.target instanceof Element ? event.target.closest('[role="dialog"], [role="alertdialog"]') : null;
    if (box && !pop.contains(box)) return;
    close();
  });
  window.addEventListener('resize', place);

  // Advanced settings fill the panel, header included: the gear, the icon and its details move into its
  // name line. The configuration area covers the panel the same way: while it is open they sit there.
  function placeIcon(state) {
    const where = state.configOpen && configBrand ? 'config' : (state.advanced && advBrand ? 'advanced' : 'header');
    if (where === place_) return;
    place_ = where;
    close();
    const line = where === 'config' ? configBrand : (where === 'advanced' ? advBrand : brandRow);
    if (gear) line.append(gear);
    line.append(icon);
    (where === 'header' ? header : line).append(pop);
  }

  // drawn afresh only when the printer's status or the printers list changes, or advanced settings
  // or the configuration area opens or closes, so that nothing is replaced under the pointer for a
  // change elsewhere in the panel
  function draw(state, before) {
    if (before && before.printerStatus === state.printerStatus && before.advanced === state.advanced
      && before.configOpen === state.configOpen && before.printers === state.printers && before.settingsTable === state.settingsTable
      && before.configurations === state.configurations) return;
    placeIcon(state);
    drawIcon(state);
    if (isOpen()) drawDetails();
  }
  store.subscribe(draw);
  draw(store.get());
  // an ending seen, here or in another tab: its badge goes
  if (seen) seen.subscribe(() => drawIcon(store.get()));

  return {
    open: () => open(true),
    close,
    isOpen,
    // the ending whose sentence the open details show ({id, ended}), or null
    endingShown: () => (isOpen() ? shownInDetails : null),
  };
}
