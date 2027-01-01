// The Send step (wizard/README-details.md, "The Send step", "When Send is not offered"), into the
// mockup's markup of the step, as one column read from the top (the owner's testing, Sat
// 2026-12-05): the card of what will be printed (#send-summary: from phase 5 the printer by name,
// the instances by part, the print time, the grams and Print from), the step's messages under it
// (#send-printer: a refusal of a send, the amber messages, the line of a printer not heard from or
// busy, the message of no printer paired, the warning of the source chosen, and the plate-clear
// check last; and the expired message in place of Send), a refusal shown where the button is
// (#send-errors); and the footer's button
// (#btn-do) with, while a printer is paired, its caret and menu, built here as the mockup's
// #btn-do-caret and #do-menu. Choosing from the menu changes what the button does and never acts.
// With no printer paired, or none known (a front server of phase 2, or before the first answer),
// the step is as phase 2 built it: Download the sliced file alone, and nothing names a printer.
// The print card (#send-live), the card of the last print (#send-ended) and the heading over sending
// again (#send-again) above them are panel/print-card.js's. Every sentence is set as text.
import * as R from '../result-sentences.js';
import * as T from '../printer-sentences.js';
import { orderedLines } from '../send-choice.js';
import { createPickMenu } from './pick-menu.js';
import { el, message } from './telling.js';

// Several printers (several printers' details, "The printer choice at the Send step"): while
// sending.js's model carries `printerChoice`, the card's Printer row is the printer choice (the
// wizard's own menu of rows, panel/pick-menu.js, or plain text with one entry) with the nozzle's
// lines under it, and the step's messages follow one table (send-choice.js's LINE_ORDER): the
// nozzle's line, a refusal, the chosen printer's line, the change line, the free-printer line, the
// signed-commands warning, the plate-clear line (with the warning of the source chosen and a
// printer notice before it, as built) and the nozzle's grey line. A change that waits for its work
// keeps the card of the last sliced file, with the change line and Go back.

// sourceWords(source): the words of one line of "Print from", {where, said, mark, tip}: where it
// is, what the printer says of its spool (its filament profile's name where the relay knows it,
// else its material, "not reported" for neither; then the spool's name unless it says the same;
// "empty" alone for a slot with no spool), and the quiet mark under a source whose spool's tag was
// not read (sending.js's `notReadFromSpool`) with its tooltip, or null.
export function sourceWords(s) {
  const what = s.profile ?? s.material ?? T.NOT_REPORTED;
  return {
    where: T.PLACE_OF(s.place),
    said: s.empty ? T.EMPTY_SLOT : [what, s.name !== what ? s.name : null].filter(Boolean).join(' · '),
    mark: s.notReadFromSpool ? T.NOT_READ_FROM_SPOOL : null,
    tip: s.notReadFromSpool ? T.NOT_READ_FROM_SPOOL_TIP : null,
  };
}

// configChangedLine(line): the muted line "The configuration changed after these parts were
// sliced." with Slice again as a link-like button after it (the mockup "before other Onshape
// groups", send-config-changed), from result.js's changed() model {text, action, run} (unit 3W5).
// The result on the Preview step draws the same line from the same model.
export function configChangedLine(line) {
  const p = el('p', 'grey-line config-changed', `${line.text} `);
  const again = el('button', 'linkish config-slice-again', line.action);
  again.type = 'button';
  again.addEventListener('click', (event) => { event.stopPropagation(); line.run(); });
  p.append(again);
  return p;
}

// createSendStep(section, {slicing, result, store, root, sending, openPrinterDetails, caseShown}):
// `root` is the panel, which holds the footer's button; `sending` is sending.js's (none: the step as
// phase 2 built it); `openPrinterDetails()` opens the printer details (the link of a printer that
// cannot be connected to); `caseShown(name)` is told each case whose text the step shows.
// `camera` is the camera view (panel/camera-view.js; none: no camera), under the step's messages while
// the plate-clear line is there: the printer is free and Send can be on. It never holds Send.
// `cardHasPicture()`: the card of the last print offers the camera's picture itself, and this view stands back.
// The line of a configuration changed after the slice (result.js's changed(), with its Slice again)
// is the last of the step's lines, in the table's grey row (stage 3, unit 3W5).
export function createSendStep(section, { slicing, result, store, root, sending = null, openPrinterDetails = () => {}, caseShown = () => {}, camera = null, cardHasPicture = () => false }) {
  const $ = (selector) => section.querySelector(selector);
  const summary = $('#send-summary');
  const printer = $('#send-printer');
  const errors = $('#send-errors');
  if (camera) $('#send-camera').append(camera.node);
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

  // The printer choice's menu, made once and kept, so that a row under the pointer or the focus on
  // the menu outlives each answer of the printers list.
  const pick = createPickMenu({ id: 'send-printer-choice', label: T.PRINTER_ROW, onPick: (key) => { if (sending) sending.choosePrinter(key); } });
  // The Printer row's content: the menu, or the plain name, then the nozzle's lines.
  function printerRow(choice) {
    const parts = [];
    if (choice.single) parts.push(el('span', 'big', choice.label ?? ''));
    else {
      pick.set(choice.rows, choice.chosen);
      parts.push(pick.node);
    }
    if (choice.nozzleLines.length) {
      const nozzle = el('div', 'send-nozzle');
      for (const line of choice.nozzleLines) nozzle.append(el('div', line.amber ? 'amber' : null, line.text));
      parts.push(nozzle);
    }
    return parts;
  }
  // One of the printer choice's own lines: a message with its actions (and a link), or the grey line.
  // The line of a change and the free-printer line are in regular type.
  function choiceLine(line, lines) {
    if (line.text) return el('p', 'grey-line send-grey', line.text);
    const box = message({
      kind: line.kind, what: line.what, todo: line.todo,
      actions: (line.actions ?? []).map((a) => ({ label: a.label, primary: a.primary, onClick: () => a.run() })),
    });
    if (line.link) {
      const a = el('a', null, line.link.text);
      a.href = line.link.href;
      a.target = '_blank';
      a.rel = 'noopener';
      const todo = el('div', 'todo');
      todo.append(a);
      const acts = box.querySelector('.acts');
      if (acts) acts.before(todo); else box.append(todo);
    }
    box.classList.add('send-choice-line');
    if (line === lines.change || line === lines.free) box.classList.add('regular');
    return box;
  }

  // The card of what will be printed, the one card of the step before a send: the printer by name,
  // the instances by part, the print time, the grams, and, when the printer reports its filament
  // sources, Print from as its last row (the owner's testing, Sat 2026-12-05: one card, no heading of
  // its own). Drawn afresh only when what it shows changes, so that a radio under the pointer or the
  // keyboard's focus is never replaced; a choice only moves the check (setChoice).
  let summaryKey = null;
  function drawCard(c, name, sources, choice = null) {
    const k = JSON.stringify([c, name, sources, choice ? [choice.rows, choice.chosen, choice.single, choice.label, choice.nozzleLines] : null]);
    if (k === summaryKey) return;
    summaryKey = k;
    fromRadios = null;
    const box = el('div', 'card');
    const grid = el('dl', 'send-sum');
    // the printer choice, read from the printers list; else the printer by name only, while one is
    // paired: its state is the icon's and the messages'
    if (choice && (choice.rows.length || choice.label)) dl(grid, T.PRINTER_ROW, ...printerRow(choice));
    else if (name) dl(grid, T.PRINTER_ROW, section.ownerDocument.createTextNode(name));
    const list = el('ul');
    list.append(...c.parts.map((p) => el('li', null, p)));
    dl(grid, R.SEND_INSTANCES, el('div', 'big', c.count), list);
    if (c.printTime) dl(grid, R.PRINT_TIME, el('span', 'big', c.printTime));
    if (c.grams) dl(grid, R.FILAMENT, el('span', 'big', c.grams), section.ownerDocument.createTextNode(c.filament));
    if (sources) {
      grid.append(el('dt', 'print-from-term', T.PRINT_FROM));
      const dd = el('dd');
      dd.append(printFrom(sources));
      grid.append(dd);
    }
    box.append(grid);
    summary.replaceChildren(box);
  }
  function clearCard() {
    summaryKey = null;
    fromRadios = null;
    summary.replaceChildren();
  }

  // The plate-clear line (decision 35), a message of the step's one family, the last thing above
  // the button: "Check that the plate is clear." in bold, then "Send starts the print at once."
  // While the last ending is news, its sentence leads the line ("Alex Chen's print failed at
  // 3:12 pm. Check that the plate is clear and PETG is loaded.").
  function clearLine(c) {
    const at = c.rest.indexOf('. ');
    const what = `${c.lead ? `${c.lead} ` : ''}${c.strong}${at >= 0 ? c.rest.slice(0, at + 1) : c.rest}`;
    const box = message({ kind: 'warn', what, todo: at >= 0 ? c.rest.slice(at + 2) : null });
    box.classList.add('plate-clear-line');
    return box;
  }

  // "Print from" (PR-14): a radio group of the printer's filament sources, one line each: a colour
  // swatch (only a #RRGGBB colour reaches its style), where it is, its material and name as text,
  // "empty" for a slot with no spool, the quiet mark of a material and colour set on the printer's
  // screen, and the relay's reason for any other that cannot be chosen.
  // The warning of the source chosen is a message under the card, in `warningBox`.
  let fromRadios = null;        // Map key → input, while Print from is in the card
  let warningBox = null;        // the place of the chosen source's warning, while the printer's part holds one
  function printFrom(sources) {
    const doc = section.ownerDocument;
    const box = el('fieldset', 'print-from');
    // (named by the card's row, "Print from", for a screen reader too)
    box.setAttribute('aria-label', T.PRINT_FROM);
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
      const words = sourceWords(s);
      text.append(el('span', 'where', words.where));
      text.append(doc.createTextNode(` ${words.said}`));
      if (words.mark) {
        const mark = el('span', 'not-read', words.mark);
        mark.title = words.tip;
        text.append(mark);
      }
      if (!s.choosable && !s.empty && s.reason) text.append(el('span', 'why', s.reason));
      line.append(input, swatch, text);
      box.append(line);
    }
    fromRadios = radios;
    return box;
  }
  function setChoice(s) {
    if (fromRadios) for (const [key, input] of fromRadios) input.checked = key === s.choice;
    if (warningBox) warningBox.replaceChildren(...(s.warning ? [message({ kind: 'warn', what: s.warning })] : []));
  }

  // An amber message of a printer that cannot take a plate now, or of no printer paired, whose
  // one sentence is a link to the page of instructions on GitHub, opened in a new tab.
  function stateMessage(m) {
    const box = message({
      kind: m.kind, what: m.what, todo: m.todo, more: m.more ?? [],
      actions: m.download ? [{ label: R.DOWNLOAD, onClick: () => download() }] : [],
    });
    // a printer that cannot be connected to: a link that opens the printer details, where the
    // steps are, as the third line
    if (m.openDetails) {
      const open = el('button', 'linkish open-details', m.openDetails);
      open.type = 'button';
      open.addEventListener('click', (event) => { event.stopPropagation(); openPrinterDetails(); });
      const todo = el('div', 'todo');
      todo.append(open);
      (box.querySelector('.todo') ?? box.querySelector('.what')).after(todo);
    }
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
    const choice = s ? s.printerChoice : null;
    // a change of printer that waits for its work keeps the card of the last sliced file
    const holding = Boolean(choice && choice.holdsCard && card);
    if (m.kind === 'done') {
      const model = result.send();
      if (model) card = { slice: m.slice, model };
    } else if (m.kind !== 'expired' && !holding) card = null;
    // "Print from" and the plate-clear line ask for a check before a press: gone while the plate is
    // on its way
    const away = Boolean(s && (s.sent || s.following));
    const sources = s && m.kind === 'done' && s.view.sources && !away ? s.view.sources : null;
    if (card) drawCard(card.model, s && m.kind === 'done' ? s.view.name : null, sources, choice); else clearCard();
    // the printer's part is drawn afresh only when what it says changes, so that no button is
    // replaced under the pointer at each answer of GET /api/printer
    const changed = m.kind === 'done' && typeof result.changed === 'function' ? result.changed() : null;
    const key = JSON.stringify([m.kind, m.kind === 'expired' ? [m.what, m.todo] : null, s && m.kind === 'done' ? [s.view, s.refusalReport, Boolean(s.sent), Boolean(s.following)] : null,
      choice ? [choice.lines, choice.noPrinter] : null, changed ? changed.text : null]);
    if (key === printerKey) { /* unchanged */ } else if (holding && m.kind !== 'done' && m.kind !== 'expired') {
      warningBox = null;
      printer.replaceChildren(...orderedLines(choice.lines).map((line) => choiceLine(line, choice.lines)));
    } else if (m.kind === 'expired') {
      warningBox = null;
      printer.replaceChildren(message({
        kind: 'info', what: m.what, todo: m.todo,
        actions: m.actions.map((a) => ({ label: a.label, primary: a.primary, onClick: () => a.run() })),
      }));
    } else if (m.kind === 'done' && s) {
      // the step's messages, one family, in one order: a refused send, what keeps the printer from
      // taking a plate now, the line of a busy printer, the warning of the source chosen, and the
      // plate-clear line last, right above the button
      // (with the printer choice, in the order of its table: send-choice.js's LINE_ORDER)
      const rows = { nozzle: [], refusal: [], state: [], change: [], free: [], warning: [], clear: [], grey: [] };
      const own = choice ? choice.lines : {};
      for (const k of ['nozzle', 'change', 'free', 'warning', 'grey']) if (own[k]) rows[k].push(choiceLine(own[k], own));
      warningBox = null;
      // a change that waits for its work speaks for the plate: the relay's verdict on the plate,
      // sliced for another printer type, is not shown beside it
      const changing = Boolean(choice && choice.lines.change && choice.holdsCard);
      if (s.refusalReport) rows.refusal.push(message({ kind: 'warn', what: s.refusalReport.message, todo: s.refusalReport.remedy }));
      const v = s.view;
      // the relay's sentence on the nozzle once, when a refused send already said it (or the
      // nozzle's own line says it)
      const said = (s.refusalReport && s.refusalReport.message === (v.message && v.message.what)) || (v.kind === 'nozzle' && (changing || own.nozzle));
      if (v.message && !said) rows[v.kind === 'nozzle' ? 'refusal' : 'state'].push(stateMessage(v.message));
      if (v.line) {
        // (a fact, so a message of the family with the blue edge, never a grey line of its own)
        const fact = message({ kind: 'info', what: v.line, todo: v.lineTodo });
        fact.classList.add('printer-line');
        rows.state.push(fact);
      }
      // the plate-clear line and what stands right above it, only while Send can be on
      const sendOn = !(choice && choice.sendOff);
      if (v.sources && !away) {
        warningBox = el('div', 'source-warning');
        rows.clear.push(warningBox);
      }
      // a printer notice: a caution in amber above the plate-clear line, Send left on
      if (v.notice && !away && sendOn) {
        const notice = message(v.notice);
        notice.classList.add('printer-notice');
        rows.clear.push(notice);
      }
      if (v.clearLine && !away && sendOn) rows.clear.push(clearLine(v.clearLine));
      if (changed) rows.grey.push(configChangedLine(changed));
      printer.replaceChildren(...orderedLines(rows).flat());
    } else { warningBox = null; printer.replaceChildren(...(changed ? [configChangedLine(changed)] : [])); }
    printerKey = key;
    if (camera) {
      const free = s && m.kind === 'done' && !holding && s.view.clearLine && !away && !(choice && choice.sendOff) && !cardHasPicture();
      const status = store.get().printerStatus;
      camera.show(free && store.get().step === 'send' && status ? status.printer : null);
    }
    if (s && m.kind === 'done') setChoice(s);
    // the page's line when it first shows a case's text, here or in the printer details
    if (s && m.kind === 'done' && s.view.case && store.get().step === 'send') caseShown(s.view.case);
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
    if (state.step !== before.step || state.printerStatus !== before.printerStatus || state.group !== before.group
      || state.configurationWaiting !== before.configurationWaiting) draw();
    else drawButton();
  });
  draw();
  // endingShown(): the last ending the step tells now ({id, ended}: the plate-clear line led by its
  // sentence, or the card of the user's own last print), or null; for "seen" (seen-endings.js).
  function endingShown() {
    const s = sending ? sending.model() : null;
    if (!s || slicing.model().kind !== 'done' || s.sent || s.following) return null;
    return s.view.shown ?? null;
  }
  return { draw, endingShown };
}
