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
// screen reader hears. In advanced mode the icon and its details move into advanced mode's own
// name line, as the mockup's do, so that the icon stays on top of every step.
import { DETAILS_CLOSE_MS, DETAILS_OPEN_MS } from '../page-constants.js';
import { detailsOf, iconOf } from '../printer-model.js';
import { CLOSE_DETAILS } from '../printer-sentences.js';
import { el } from './telling.js';

// The details' width at most, and their least gap from the panel's left edge (the mockup's).
const DETAILS_MAX_PX = 340;
const DETAILS_LEFT_GAP_PX = 8;

export function createPrinterIcon(root, { store, clock, closeChangeDetails = () => {}, offsetMin }) {
  const icon = root.querySelector('#pstat');
  const pop = root.querySelector('#pstat-pop');
  const header = root.querySelector('#wiz-header');
  const brandRow = header.querySelector('.brand-row');
  const advBrand = root.querySelector('#adv-brand');
  let pinned = false;
  let openTimer = null;
  let closeTimer = null;
  let inAdvanced = false;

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
    pop.replaceChildren(...nodes);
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
  document.addEventListener('click', (event) => {
    if (isOpen() && !pop.contains(event.target) && !icon.contains(event.target)) close();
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

  // Advanced mode fills the panel, header included: the icon and its details move into its name line.
  function placeIcon(advanced) {
    if (!advBrand || advanced === inAdvanced) return;
    inAdvanced = advanced;
    close();
    if (advanced) advBrand.append(icon, pop);
    else { brandRow.append(icon); header.append(pop); }
  }

  // drawn afresh only when the printer's status or advanced mode changes, so that nothing is
  // replaced under the pointer for a change elsewhere in the panel
  function draw(state, before) {
    if (before && before.printerStatus === state.printerStatus && before.advanced === state.advanced) return;
    placeIcon(Boolean(state.advanced));
    drawIcon(state);
    if (isOpen()) drawDetails();
  }
  store.subscribe(draw);
  draw(store.get());

  return { open: () => open(true), close, isOpen };
}
