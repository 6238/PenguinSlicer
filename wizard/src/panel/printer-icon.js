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
import { DETAILS_CLOSE_MS, DETAILS_OPEN_MS } from '../page-constants.js';
import { groupName, unpairModel } from '../pairing.js';
import { detailsOf, iconOf, isPrinter, stopFollowingOf } from '../printer-model.js';
import * as T from '../printer-sentences.js';
import { el } from './telling.js';

const { CLOSE_DETAILS } = T;

// The details' width at most, and their least gap from the panel's left edge (the mockup's).
const DETAILS_MAX_PX = 340;
const DETAILS_LEFT_GAP_PX = 8;

// createPrinterIcon(root, {store, clock, closeChangeDetails, offsetMin, pairing, confirm, printing}):
// `pairing` is pairing.js's (none: no form and no Unpair), `confirm(anchor, {question, go, keep})`
// the panel's confirmation, `printing` printing.js's (none: no Stop following).
export function createPrinterIcon(root, { store, clock, closeChangeDetails = () => {}, offsetMin, pairing = null, confirm = null, printing = null }) {
  const icon = root.querySelector('#pstat');
  const pop = root.querySelector('#pstat-pop');
  const header = root.querySelector('#wiz-header');
  const brandRow = header.querySelector('.brand-row');
  const advBrand = root.querySelector('#adv-brand');
  let pinned = false;
  let openTimer = null;
  let closeTimer = null;
  let inAdvanced = false;

  // The rows, drawn afresh, and below them the pairing form or Unpair this printer, kept.
  const main = el('div', 'pp-main');
  const tail = el('div', 'pp-tail');
  pop.replaceChildren(main, tail);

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

  function drawIcon(state) {
    const status = state.printerStatus;
    const hidden = Boolean(status && !status.offered);
    icon.hidden = hidden;
    if (hidden) { close(); return; }
    const model = iconOf(status ? status.printer : null);
    icon.className = `pstat s-${model.key}`;
    icon.querySelector('.ptext').textContent = model.text;
    icon.setAttribute('aria-label', model.sentence);
  }

  function drawDetails() {
    const status = store.get().printerStatus;
    const model = detailsOf(status ? status.printer : null, {
      now: clock.now(), answeredAt: status ? status.answeredAt : clock.now(), offsetMin,
      unpairedAt: status && typeof status.unpairedAt === 'number' ? status.unpairedAt : null,
    });
    const head = el('div', 'pp-head');
    head.append(el('span', 'pp-title', model.title ?? ''));
    const x = el('button', 'pp-close', '×');
    x.type = 'button';
    x.setAttribute('aria-label', CLOSE_DETAILS);
    x.addEventListener('click', (event) => { event.stopPropagation(); close(); });
    head.append(x);
    const nodes = [head];
    for (const row of model.rows) {
      if (row.grid) {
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
    main.replaceChildren(...nodes);
    drawTail();
    place();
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
  }

  function close() {
    openTimer = cancel(openTimer);
    closeTimer = cancel(closeTimer);
    pinned = false;
    if (!isOpen()) return;
    pop.hidden = true;
    icon.setAttribute('aria-expanded', 'false');
    // a refusal of an unpairing goes with the details; a code being typed stays
    if (pairing) pairing.detailsClosed();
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

  // Advanced settings fill the panel, header included: the icon and its details move into its name line.
  function placeIcon(advanced) {
    if (!advBrand || advanced === inAdvanced) return;
    inAdvanced = advanced;
    close();
    if (advanced) advBrand.append(icon, pop);
    else { brandRow.append(icon); header.append(pop); }
  }

  // drawn afresh only when the printer's status changes or advanced settings opens or closes, so that nothing is
  // replaced under the pointer for a change elsewhere in the panel
  function draw(state, before) {
    if (before && before.printerStatus === state.printerStatus && before.advanced === state.advanced) return;
    placeIcon(Boolean(state.advanced));
    drawIcon(state);
    if (isOpen()) drawDetails();
  }
  store.subscribe(draw);
  draw(store.get());

  return {
    open: () => open(true),
    // The Send step's link Pair a printer: the details opened and pinned, the field focused when
    // the form is there.
    openPairing() {
      open(true);
      if (!form.hidden && !code.disabled) code.focus();
    },
    close,
    isOpen,
  };
}
