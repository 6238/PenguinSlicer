// The Layout step's drawing (wizard/README-details.md, "What is on the step"), into the mockup's
// markup of the step: the toolbar (Arrange, Auto-orient, and "?" with the list of gestures), the
// status line, the view (panel/layout-view.js, made the first time the step is shown, since it
// takes one of the few WebGL contexts a browser gives a page), the selection line and its link,
// the messages and the figures line. Its behaviour is layout.js's; this module draws the model
// and passes on what the user does. Every name and sentence is set as text, never as markup.
import * as W from '../layout-sentences.js';
import { PART_COLOURS } from '../page-constants.js';
import { el, message } from './telling.js';

// createLayoutStep(section, {layout, parts, geometry, frames, store, createView, reportDrawing}):
// `createView` makes the 3D view (createLayoutView), and is left out where there is no WebGL;
// `reportDrawing(summary)` sends the view's drawing summary when the user leaves the step;
// `observeSize(element, onChange)` calls `onChange` when the element's size changes (a
// ResizeObserver; nothing where the browser has none).
const resizeObserved = (element, onChange) => {
  if (typeof globalThis.ResizeObserver === 'function') new globalThis.ResizeObserver(onChange).observe(element);
};

export function createLayoutStep(section, { layout, parts, geometry, frames, store, createView, reportDrawing = () => {}, observeSize = resizeObserved }) {
  const $ = (selector) => section.querySelector(selector);
  const doc = section.ownerDocument;
  let view = null;

  // ---- the toolbar and its help
  const arrange = $('#btn-arrange');
  arrange.textContent = W.ARRANGE;
  arrange.title = W.ARRANGE_TIP;
  arrange.addEventListener('click', () => layout.arrange());
  const orient = $('#btn-orient');
  orient.textContent = W.AUTO_ORIENT;
  orient.title = W.AUTO_ORIENT_TIP;
  // Auto-orient lays every instance of the selected parts; with Alt held, by the pointer or the
  // keyboard (Alt+Enter, Alt+Space), only the selected instances (item 30)
  orient.addEventListener('click', (e) => layout.autoOrient(undefined, { only: e.altKey }));
  orient.addEventListener('keydown', (e) => {
    if (!e.altKey || (e.key !== 'Enter' && e.key !== ' ')) return;
    e.preventDefault();
    layout.autoOrient(undefined, { only: true });
  });
  const helpButton = $('#btn-layout-help');
  const help = $('#layout-help');
  helpButton.title = W.HELP;
  helpButton.setAttribute('aria-label', W.HELP);
  help.setAttribute('aria-label', W.HELP);
  $('#layout-gestures').textContent = W.GESTURES;
  $('#layout-more').replaceChildren(...W.MORE_GESTURES.map((t) => el('li', null, t)));
  const closeHelp = () => { help.hidden = true; helpButton.setAttribute('aria-expanded', 'false'); };
  helpButton.addEventListener('click', (e) => {
    e.stopPropagation();
    const open = help.hidden;
    help.hidden = !open;
    helpButton.setAttribute('aria-expanded', String(open));
  });
  help.addEventListener('click', (e) => e.stopPropagation());
  doc.addEventListener('click', closeHelp);
  doc.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !help.hidden) { closeHelp(); helpButton.focus(); } });

  // ---- the view's buttons
  const buttons = [['#btn-view', W.VIEW_FIT, W.VIEW_FIT_TIP, () => view?.zoomToInstances()],
    ['#btn-view-plate', W.VIEW_PLATE, W.VIEW_PLATE_TIP, () => view?.viewPlate()],
    ['#btn-top', W.VIEW_TOP, W.VIEW_TOP_TIP, () => view?.topView()]];
  for (const [selector, text, title, run] of buttons) {
    const b = $(selector);
    b.textContent = text;
    b.title = title;
    b.addEventListener('click', run);
  }

  // ---- the status line: a click on a red one brings the messages under the view into sight
  const alert = $('#layout-alert');
  alert.addEventListener('click', () => $('#layout-errors').scrollIntoView({ block: 'nearest' }));

  // The view never moves on the page by itself (feedback items 11 and 13; the final review,
  // round 1). Above it, only the status line, whose height never changes; under it, the selection
  // line and the messages, which may grow and shrink. Growing under the view moves nothing above
  // it; shrinking could, when the panel is scrolled to its end and the browser pulls the page
  // down to fill it. So the step's height only grows while the user is on it: what the messages
  // gave back is kept as room at the end of the step until the user next comes to it. Everything
  // is drawn at every change, during a drag or a turn as well, so that the words always agree
  // with the instances drawn red.
  let floor = 0;
  function keepHeight() {
    const h = section.offsetHeight;
    if (h > floor) { floor = h; section.style.minHeight = `${h}px`; }
  }
  function freeHeight() {
    floor = 0;
    section.style.minHeight = '';
  }
  // The view's height follows the panel's width, so a panel made narrower (a window out of full
  // screen) shortens the step by far more than any message: the kept height is measured afresh
  // then, or the step would keep the wide view's height as empty room, and a panel scrolled down
  // would show nothing but that room.
  const viewBox = $('#layout-view');
  let viewHeight = null;
  observeSize(viewBox, () => {
    const h = viewBox.offsetHeight;
    if (h === viewHeight) return;
    viewHeight = h;
    if (store.get().step !== 'layout') return;
    freeHeight();
    keepHeight();
  });

  // A part's colour on the plate is its colour on the Parts step: by its place in the list.
  const colourOf = (key) => {
    const n = parts.rows().findIndex((r) => r.key === key);
    return PART_COLOURS[(n < 0 ? 0 : n) % PART_COLOURS.length];
  };

  function ensureView() {
    if (view || !createView) return;
    view = createView($('#layout-view'), { layout, geometry, frames, colourOf });
  }

  function drawStatus(m) {
    alert.replaceChildren();
    // checking: neutral, neither green nor red, and nothing to bring into sight
    const quiet = m.status.ok || Boolean(m.status.checking);
    alert.classList.toggle('ok', m.status.ok);
    alert.classList.toggle('checking', Boolean(m.status.checking));
    alert.disabled = quiet;
    alert.append(el('span', 'first', m.status.first));
    alert.title = quiet ? '' : m.status.first;
    if (!quiet && m.status.more) alert.append(el('span', 'more', m.status.more));
  }

  function drawSelection(m) {
    const box = $('#layout-selection');
    $('#layout-selrow').classList.toggle('has-sel', m.selected.length > 0);
    box.replaceChildren();
    if (m.selection.strong) box.append(el('strong', null, m.selection.strong));
    box.append(doc.createTextNode(m.selection.text));
    const link = $('#layout-orient');
    link.replaceChildren();
    link.hidden = !m.link;
    if (m.link) {
      const b = el('button', 'linkish', m.link.label);
      b.type = 'button';
      if (m.link.tip) b.title = m.link.tip;
      b.addEventListener('click', (e) => m.link.run({ only: e.altKey }));
      link.append(b);
    }
  }

  function drawMessages(m) {
    const box = $('#layout-errors');
    const out = [];
    const selecting = (node, ids) => {
      if (!ids || !ids.length) return node;
      node.classList.add('clickable');
      // a click on a message selects the instances it names
      node.addEventListener('click', () => layout.select(ids, 'set'));
      return node;
    };
    // Alt held on a message's button: an Auto-orient changes only the instance it names (item 30).
    // A click made from the keyboard does not carry Alt, so Alt with Enter or Space is taken from
    // the key itself, as on the toolbar's Auto-orient.
    const act = (a) => ({ label: a.label, run: a.run, onClick: (e) => { e.stopPropagation(); a.run({ only: e.altKey }); } });
    const withAltKeys = (node, actions) => {
      node.querySelectorAll('.acts .btn').forEach((b, k) => b.addEventListener('keydown', (e) => {
        if (!e.altKey || (e.key !== 'Enter' && e.key !== ' ') || !actions[k]) return;
        e.preventDefault();
        e.stopPropagation();
        actions[k].run({ only: true });
      }));
      return node;
    };
    // What holds Next comes first, every piece of it a red message (feedback item 2). An instance
    // beside the plate that no problem names (one laid down, or turned, with no free spot left)
    // holds Next too (layout.js's rule, which no problem then names), so it gets a red message of
    // its own, in the status line's words.
    const holds = m.problems.map((p) => ({ what: p.what, todo: p.todo, actions: p.action ? [act(p.action)] : [], instances: p.instances }));
    const beside = m.instances.filter((i) => i.beside).map((i) => i.id);
    if (beside.length && m.problems.every((p) => !p.instances.some((id) => beside.includes(id)))) {
      holds.push({ what: W.DO_NOT_FIT(beside.length), actions: [], instances: beside });
    }
    if (holds.length) {
      out.push(el('div', 'hint fix-first', W.FIX_THESE(holds.length)));
      for (const h of holds) out.push(selecting(withAltKeys(message({ kind: 'error', what: h.what, todo: h.todo, actions: h.actions }), h.actions), h.instances));
    }
    for (const note of m.notes) {
      const actions = (note.actions || []).map(act);
      out.push(selecting(withAltKeys(message({ kind: note.kind, what: note.what, todo: note.todo, actions }), actions), note.kind === 'ok' ? null : note.instances));
    }
    box.replaceChildren(...out);
  }

  function draw() {
    const m = layout.model();
    drawStatus(m);
    drawMessages(m);
    drawSelection(m);
    $('#layout-info').textContent = m.figures;
    keepHeight();
  }

  // drawn at most once a frame: during a drag the layout changes on every pointer move
  let pending = null;
  layout.subscribe(() => {
    if (store.get().step !== 'layout' || pending !== null) return;
    pending = frames.next(() => { pending = null; if (store.get().step === 'layout') draw(); });
  });
  // A part's drawing that arrives after the layout last told the view (a stored plate's part read
  // after its instances were taken up) is drawn when it arrives.
  parts.subscribe(() => { if (store.get().step === 'layout') view?.sync(); });
  // Each use of the view, from showing the step to leaving it, sends one drawing summary.
  store.subscribe((state, before) => {
    if (state.step === 'layout' && before.step !== 'layout') {
      freeHeight();
      ensureView();
      view?.beginUse();
      draw();
      view?.resize();
      view?.sync();
    }
    if (state.step !== 'layout' && before.step === 'layout') {
      closeHelp();
      const summary = view?.endUse();
      if (summary) reportDrawing(summary);
    }
  });
  if (store.get().step === 'layout') { ensureView(); view?.beginUse(); draw(); }

  return { view: () => view, draw };
}
