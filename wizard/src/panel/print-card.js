// The print card and the last-print note (wizard/README-details.md, "After Send", "A print that has
// gone quiet", "The user's last print"), drawn from printing.js's model: the card, the mockup's
// .print-card, into the Send step's #send-live at the top of the step (the followed delivery job's,
// or a print the page does not follow, drawn from the status, where the busy card stood); the
// note, the mockup's #last-print line, one line for how the user's print ended, at the top of the
// panel's body, above the notifications, on the Send step and, when the user came back, on the
// step that opened until the user leaves it.
//
// The card is built afresh only when what it holds changes (its stage, its lines, its buttons);
// between, only its figures change in place, so that Cancel sending, Stop print and Stop following
// are never replaced under the pointer at each report. Every sentence is set as text.
import * as T from '../printer-sentences.js';
import { SLICE_AGAIN } from '../slicing-sentences.js';
import { el, message } from './telling.js';

const DOT_COLOUR = { failed: 'var(--danger)', sending: 'var(--accent)', starting: 'var(--accent)', waiting: 'var(--warn-line)' };

// createPrintCard(root, {printing, store, confirm}): `root` the panel; `confirm(anchor, spec)` the
// panel's confirmation, which Stop print and Stop following ask first.
export function createPrintCard(root, { printing, store, confirm }) {
  const live = root.querySelector('#send-live');
  const note = root.querySelector('#last-print');
  let key = null;
  let figures = null;          // the nodes whose text changes between stages

  function button(label, className, onClick) {
    const b = el('button', className, label);
    b.type = 'button';
    b.addEventListener('click', onClick);
    return b;
  }

  // Stop following of the card's delivery job: the followed one's, or another user's print's
  async function stop(anchor, id) {
    const go = confirm ? await confirm(anchor, { question: T.STOP_QUESTION, go: T.STOP_FOLLOWING, keep: T.KEEP_FOLLOWING }) : true;
    if (go) await printing.stopFollowing(id);
    else if (anchor.isConnected) anchor.focus();
  }

  // Stop print of the card's print, after its question; Keep printing changes nothing
  async function halt(anchor, question) {
    const go = confirm ? await confirm(anchor, { question, go: T.STOP_PRINT, keep: T.KEEP_PRINTING }) : true;
    if (go) await printing.stopPrint();
    else if (anchor.isConnected) anchor.focus();
  }

  // The one line for how the user's print ended, in the place of the last-print note: the line, the
  // printer's sentence for its fault, the error report's remedy for a send that failed before the
  // print, the folded Details and Slice again. Built afresh only when it changes, so that Slice
  // again is never replaced under the pointer.
  let noteKey = null;
  function drawNote(m) {
    const e = m.noteShown ? m.ended : null;
    note.hidden = !e;
    const k = e ? JSON.stringify(e) : null;
    if (k === noteKey) return;
    noteKey = k;
    if (!e) { note.replaceChildren(); note.className = 'last-print'; return; }
    note.className = `last-print${e.kind === 'done' ? '' : ' ended'}`;
    const nodes = [el('span', 'lp-line', e.line)];
    if (e.fault) nodes.push(el('span', 'lp-said', e.fault));
    if (e.todo) nodes.push(el('span', 'lp-todo', e.todo));
    if (e.details.length) {
      const folded = el('details');
      folded.append(el('summary', null, T.DETAILS));
      for (const [label, value] of e.details) folded.append(el('div', null, `${label}: ${value}`));
      nodes.push(folded);
    }
    if (e.sliceAgain) {
      const acts = el('div', 'acts');
      acts.append(button(SLICE_AGAIN, 'btn small primary', () => printing.sliceAgain()));
      nodes.push(acts);
    }
    note.replaceChildren(...nodes);
  }

  function build(c) {
    const box = el('div', `print-card${c.kind === 'sending' || c.kind === 'starting' ? ' uploading' : ''}${c.kind === 'waiting' ? ' waiting' : ''}${c.kind === 'failed' ? ' failed' : ''}${c.stale ? ' stale' : ''}`);
    box.dataset.delivery = c.id;
    const head = el('div', 'pc-head');
    const dot = el('span', `dot${c.kind !== 'failed' && !c.stale ? ' pulse' : ''}`);
    if (DOT_COLOUR[c.kind]) dot.style.background = DOT_COLOUR[c.kind];
    if (c.stale) dot.style.background = 'var(--muted)';
    head.append(dot, el('span', 'pc-state', c.head));
    const pct = el('span', 'pc-pct', c.pct);
    pct.hidden = !c.pct;
    head.append(pct);
    box.append(head, el('div', 'pc-file', c.file));
    const track = el('ol', 'pc-track');
    track.setAttribute('aria-label', c.head);
    for (const step of c.track) track.append(el('li', step.state || null, step.label));
    box.append(track);
    if (c.stage) box.append(el('div', 'pc-note pc-stage', c.stage));
    const bar = el('div', 'pc-bar');
    const fill = el('div');
    fill.style.width = `${c.bar * 100}%`;
    bar.append(fill);
    box.append(bar);
    const grid = el('div', 'pc-grid');
    const strongs = [];
    for (const [value, label] of c.cells) {
      const cell = el('div');
      const strong = el('strong', null, value);
      strongs.push(strong);
      cell.append(strong, document.createTextNode(label));
      grid.append(cell);
    }
    box.append(grid);
    if (c.stale) box.append(el('div', 'pc-note pp-late pc-quiet', c.stale));
    if (c.refusal) box.append(message({ kind: c.refusal.kind, what: c.refusal.what, todo: c.refusal.todo }));
    if (c.waiting) box.append(message({ kind: 'warn', what: c.waiting.what, hint: c.waiting.hint, todo: c.waiting.todo }));
    if (c.stopNote) box.append(message({ kind: c.stopNote.kind, what: c.stopNote.what, todo: c.stopNote.todo }));
    if (c.cancel.offered || c.printStop.offered || c.stop.offered) {
      const acts = el('div', 'pc-acts');
      if (c.cancel.offered) {
        const b = button(c.cancel.label, 'btn small danger-outline pc-cancel', () => printing.cancel());
        b.disabled = c.cancel.disabled;
        acts.append(b);
      }
      if (c.printStop.offered) {
        const b = button(c.printStop.label, 'btn small danger-outline pc-halt', (event) => { event.stopPropagation(); halt(b, c.printStop.question); });
        b.disabled = c.printStop.disabled;
        acts.append(b);
      }
      if (c.stop.offered) {
        const b = button(T.STOP_FOLLOWING, 'linkish pc-stop', (event) => { event.stopPropagation(); stop(b, c.id); });
        b.disabled = c.stop.disabled;
        acts.append(b);
      }
      box.append(acts);
    }
    live.replaceChildren(box);
    figures = { pct, fill, strongs };
  }

  function draw() {
    const m = printing.model();
    drawNote(m);
    const c = m.card;
    if (!c) {
      if (key !== null) { live.replaceChildren(); key = null; figures = null; }
      return;
    }
    const k = JSON.stringify({ ...c, pct: Boolean(c.pct), bar: null, cells: c.cells.map((x) => x[1]) });
    if (k === key && figures) {
      figures.pct.textContent = c.pct;
      figures.fill.style.width = `${c.bar * 100}%`;
      c.cells.forEach(([value], i) => { if (figures.strongs[i]) figures.strongs[i].textContent = value; });
      return;
    }
    key = k;
    build(c);
  }

  printing.subscribe(draw);
  store.subscribe((state, before) => { if (!before || state.step !== before.step) draw(); });
  draw();
  return { draw };
}
