// The Send step (wizard/README-details.md, "The Send step", "When Send is not offered"), into the
// mockup's markup of the step: the card of what will be printed (#send-summary: from phase 5 the
// printer by name, the instances by part, the print time and the grams), the printer's part beside
// it (#send-printer: the plate-clear line, the amber messages, the line of a printer not heard from
// or busy, the message of no printer paired, a refusal of a send; and the expired message in
// place of Send), a refusal shown where the button is (#send-errors); and the footer's button
// (#btn-do) with, while a printer is paired, its caret and menu, built here as the mockup's
// #btn-do-caret and #do-menu. Choosing from the menu changes what the button does and never acts.
// With no printer paired, or none known (a front server of phase 2, or before the first answer),
// the step is as phase 2 built it: Download the sliced file alone, and nothing names a printer.
// The print card (#send-live) above them is panel/print-card.js's. Every sentence is set as text.
import * as R from '../result-sentences.js';
import * as T from '../printer-sentences.js';
import { el, message } from './telling.js';

// createSendStep(section, {slicing, result, store, root, sending}): `root` is the panel, which holds
// the footer's button; `sending` is sending.js's (none: the step as phase 2 built it).
export function createSendStep(section, { slicing, result, store, root, sending = null }) {
  const $ = (selector) => section.querySelector(selector);
  const summary = $('#send-summary');
  const printer = $('#send-printer');
  const errors = $('#send-errors');
  const finalAction = root.querySelector('#final-action');
  const button = root.querySelector('#btn-do');
  button.textContent = R.DOWNLOAD;
  // the button is busy (aria-busy, the progress pointer) while a Download asks its details or a
  // send waits for its answer
  const setBusy = (on) => { downloading = on; drawButton(); };
  let card = null;             // {slice, model}: the card of the sliced plate, kept through its expiry
  let refused = null;           // {slice, report}: a Download refused, shown until the plate changes
  let downloading = false;
  let printerKey = null;        // what the printer's part last drew
  button.setAttribute('aria-busy', 'false');

  // Send's caret and its menu, the mockup's markup, put in while a printer is paired.
  const caret = el('button', 'btn primary split-caret', '▾');
  caret.type = 'button';
  caret.id = 'btn-do-caret';
  caret.setAttribute('aria-label', T.CHOOSE_ACTION);
  caret.setAttribute('aria-haspopup', 'menu');
  caret.setAttribute('aria-expanded', 'false');
  caret.setAttribute('aria-controls', 'do-menu');
  const menu = el('ul', 'do-menu');
  menu.id = 'do-menu';
  menu.setAttribute('role', 'menu');
  menu.hidden = true;
  const items = ['send', 'download'].map((action) => {
    const li = el('li');
    li.setAttribute('role', 'none');
    const item = el('button');
    item.type = 'button';
    item.setAttribute('role', 'menuitem');
    item.dataset.action = action;
    if (action === 'send') item.id = 'do-print';
    item.addEventListener('click', (event) => {
      event.stopPropagation();
      // choosing only changes what the button does; a separate press acts
      sending.choose(action);
      setMenu(false);
      button.focus();
    });
    li.append(item);
    menu.append(li);
    return item;
  });
  function setMenu(open, focusFirst = false) {
    menu.hidden = !open;
    caret.setAttribute('aria-expanded', String(open));
    if (open && focusFirst) items[0].focus();
  }
  // detail 0: a key (Enter or Space), which opens the menu on its first item
  caret.addEventListener('click', (event) => { event.stopPropagation(); setMenu(menu.hidden, event.detail === 0); });
  menu.addEventListener('keydown', (event) => {
    const at = items.indexOf(document.activeElement);
    if (event.key === 'Escape') { event.preventDefault(); event.stopPropagation(); setMenu(false); caret.focus(); }
    else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      items[(at + (event.key === 'ArrowDown' ? 1 : items.length - 1)) % items.length].focus();
    }
  });
  document.addEventListener('click', () => { if (!menu.hidden) setMenu(false); });
  // Escape with the focus still on the caret (the menu opened by the pointer) closes it too
  caret.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && !menu.hidden) { event.preventDefault(); event.stopPropagation(); setMenu(false); }
  });

  function dl(grid, term, ...content) {
    grid.append(el('dt', null, term));
    const dd = el('dd');
    dd.append(...content);
    grid.append(dd);
  }

  function drawCard(c, name) {
    const box = el('div', 'card');
    const grid = el('dl', 'send-sum');
    // the printer by name only, while one is paired: its state is the icon's and the part beside
    if (name) dl(grid, T.PRINTER_ROW, section.ownerDocument.createTextNode(name));
    const list = el('ul');
    list.append(...c.parts.map((p) => el('li', null, p)));
    dl(grid, R.SEND_INSTANCES, el('div', 'big', c.count), list);
    if (c.printTime) dl(grid, R.PRINT_TIME, el('span', 'big', c.printTime));
    if (c.grams) dl(grid, R.FILAMENT, el('span', 'big', c.grams), section.ownerDocument.createTextNode(c.filament));
    box.append(grid);
    summary.replaceChildren(box);
  }

  // The plate-clear line (decision 35), the mockup's .clear-plate.
  function clearLine(c) {
    const box = el('div', 'clear-plate');
    box.append(el('span', null, '⚠'));
    const text = el('div');
    text.append(el('strong', null, c.strong), section.ownerDocument.createTextNode(c.rest));
    box.append(text);
    return box;
  }

  // "Print from" (PR-14): a radio group of the printer's filament sources, one line each: a colour
  // swatch (only a #RRGGBB colour reaches its style), where it is, its material and name as text,
  // "empty" for a slot with no spool, and the relay's reason for any other that cannot be chosen.
  // Under it the warning of the source chosen. Drawn afresh only when the sources change; a choice
  // only moves the check and the warning (setChoice), so that the radio under the pointer or the
  // keyboard's focus is never replaced.
  let fromGroup = null;         // {radios: Map key → input, warning: element}
  function printFrom(sources) {
    const doc = section.ownerDocument;
    const box = el('fieldset', 'print-from');
    box.append(el('legend', null, T.PRINT_FROM));
    const radios = new Map();
    for (const s of sources) {
      const line = el('label', `source${s.choosable ? '' : ' off'}`);
      const input = el('input');
      input.type = 'radio';
      input.name = 'print-from';
      input.value = s.key;
      input.disabled = !s.choosable;
      input.addEventListener('change', () => { if (input.checked) sending.pick(s.key); });
      radios.set(s.key, input);
      const swatch = el('span', 'swatch');
      if (s.colour) swatch.style.background = s.colour; else swatch.classList.add('none');
      const text = el('span', 'what');
      text.append(el('span', 'where', T.PLACE_OF(s.place)));
      const said = s.empty ? T.EMPTY_SLOT : [s.material ?? T.NOT_REPORTED, s.name].filter(Boolean).join(' · ');
      text.append(doc.createTextNode(` ${said}`));
      if (!s.choosable && !s.empty && s.reason) text.append(el('span', 'why', s.reason));
      line.append(input, swatch, text);
      box.append(line);
    }
    const warning = el('div');
    fromGroup = { radios, warning };
    return [box, warning];
  }
  function setChoice(s) {
    if (!fromGroup) return;
    for (const [key, input] of fromGroup.radios) input.checked = key === s.choice;
    fromGroup.warning.replaceChildren(...(s.warning ? [message({ kind: 'warn', what: s.warning })] : []));
  }

  // An amber message of a printer that cannot take a plate now, or of no printer paired, whose
  // one sentence is a link to the page of instructions on GitHub, opened in a new tab.
  function stateMessage(m) {
    const box = message({
      kind: m.kind, what: m.what, todo: m.todo,
      actions: m.download ? [{ label: R.DOWNLOAD, onClick: () => download() }] : [],
    });
    if (m.link) {
      const a = el('a', null, m.link.text);
      a.href = m.link.href;
      a.target = '_blank';
      a.rel = 'noopener';
      const todo = el('div', 'todo');
      todo.append(a);
      box.querySelector('.what').after(todo);
    }
    return box;
  }

  // Send to the printer's name, or Send alone when the whole label does not fit the button (a long
  // printer name at 320 px): never a name cut short. The card above names the printer, and a screen
  // reader hears the whole label. Measured again whenever the footer changes width.
  let whole = null;             // {label, short} while the button says Send to the printer's name
  function setLabel(label, short) {
    whole = short ? { label, short } : null;
    if (button.textContent !== label) button.textContent = label;
    // the whole label is the accessible name only while the button is shortened
    button.removeAttribute('aria-label');
    if (!short) return;
    if (button.clientWidth > 0 && button.scrollWidth > button.clientWidth) {
      button.textContent = short;
      button.setAttribute('aria-label', label);
    }
  }
  if (typeof ResizeObserver === 'function') {
    new ResizeObserver(() => { if (whole) setLabel(whole.label, whole.short); }).observe(finalAction);
  }

  function drawButton() {
    const s = sending ? sending.model() : null;
    const sliced = slicing.model().kind === 'done';
    if (!s) {
      whole = null;
      button.removeAttribute('aria-label');
      button.textContent = R.DOWNLOAD;
      button.disabled = !sliced;
    } else {
      setLabel(s.button.label, s.view.name && s.button.label === T.SEND_TO(s.view.name) ? T.SEND : null);
      button.disabled = s.button.disabled;
      const withCaret = s.button.caret;
      if (withCaret && caret.parentNode !== finalAction) finalAction.append(caret, menu);
      if (!withCaret && caret.parentNode) { setMenu(false); caret.remove(); menu.remove(); }
      caret.disabled = !sliced;
      for (const item of items) {
        const entry = s.menu.find((e) => e.action === item.dataset.action);
        if (entry) item.textContent = entry.label;
      }
    }
    const busy = downloading || Boolean(s && s.busy);
    button.setAttribute('aria-busy', String(busy));
  }

  function draw() {
    const m = slicing.model();
    const s = sending ? sending.model() : null;
    if (m.kind === 'done') {
      const model = result.send();
      if (model) card = { slice: m.slice, model };
    } else if (m.kind !== 'expired') card = null;
    if (card) drawCard(card.model, s && m.kind === 'done' ? s.view.name : null); else summary.replaceChildren();
    // the printer's part is drawn afresh only when what it says changes, so that no button is
    // replaced under the pointer at each answer of GET /api/printer
    const key = JSON.stringify([m.kind, m.kind === 'expired' ? [m.what, m.todo] : null, s && m.kind === 'done' ? [s.view, s.refusalReport, Boolean(s.sent), Boolean(s.following)] : null]);
    if (key === printerKey) { /* unchanged */ } else if (m.kind === 'expired') {
      fromGroup = null;
      printer.replaceChildren(message({
        kind: 'info', what: m.what, todo: m.todo,
        actions: m.actions.map((a) => ({ label: a.label, primary: a.primary, onClick: () => a.run() })),
      }));
    } else if (m.kind === 'done' && s) {
      const nodes = [];
      fromGroup = null;
      if (s.refusalReport) nodes.push(message({ kind: 'warn', what: s.refusalReport.message, todo: s.refusalReport.remedy }));
      const v = s.view;
      const away = s.sent || s.following;
      // "Print from" and the plate-clear line ask for a check before a press: gone while the plate
      // is on its way
      if (v.sources && !away) nodes.push(...printFrom(v.sources));
      if (v.clearLine && !away) nodes.push(clearLine(v.clearLine));
      // the relay's sentence on the nozzle once, when a refused send already said it
      if (v.message && !(s.refusalReport && s.refusalReport.message === v.message.what)) nodes.push(stateMessage(v.message));
      if (v.line) nodes.push(el('p', 'hint', v.line));
      printer.replaceChildren(...nodes);
    } else { fromGroup = null; printer.replaceChildren(); }
    printerKey = key;
    if (s && m.kind === 'done') setChoice(s);
    // the message of a refused Download stays until the plate is no longer this sliced plate: a
    // changed plate reaches this step only through a new slice, which leaves `done` first
    if (refused && (m.kind !== 'done' || refused.slice !== m.slice)) refused = null;
    const report = refused ? refused.report : s && s.error;
    errors.replaceChildren(...(report ? [message({ kind: 'error', what: report.message, todo: report.remedy })] : []));
    drawButton();
  }

  async function download() {
    if (downloading || store.get().step !== 'send') return;
    setBusy(true);
    const slice = result.slice();
    try {
      const outcome = await result.download();
      refused = outcome.report ? { slice, report: outcome.report } : null;
    } finally {
      setBusy(false);
      draw();
    }
  }

  button.addEventListener('click', async () => {
    if (store.get().step !== 'send') return;
    if (sending && sending.model().action === 'send') {
      await sending.send();
      return;
    }
    await download();
  });

  slicing.subscribe(draw);
  if (sending) sending.subscribe(draw);
  // the panel turns the button on and off with the sliced plate at each change of the store: the
  // step's own state is put back after it, and the step drawn afresh when it shows or the printer's
  // status changes
  store.subscribe((state, before) => {
    if (state.step !== before.step || state.printerStatus !== before.printerStatus || state.group !== before.group) draw();
    else drawButton();
  });
  draw();
  return { draw };
}
