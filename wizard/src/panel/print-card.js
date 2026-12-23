// The print card, the card of the last print and the last-print note (wizard/README-details.md,
// "After Send", "A print that has gone quiet", "The user's last print"), drawn from printing.js's
// model: the card, the mockup's .print-card, into the Send step's #send-live (the followed delivery
// job's, or a print the page does not follow, drawn from the status, where the busy card stood);
// the card of how the user's last print ended, in the print card's shape, into #send-ended at the
// top of the Send step, with the heading over sending again (#send-again); the note, the mockup's
// #last-print line, one line for how the user's print ended, at the top of the panel's body, above
// the notifications, when the user came back, on the step that opened (but the Send step) until
// the user leaves it.
//
// The card is built afresh only when what it holds changes (its stage, its lines, its buttons);
// between, only its figures change in place, so that Cancel sending, Stop print and Stop following
// are never replaced under the pointer at each report. Every sentence is set as text.
import * as W from '../pause-warning-sentences.js';
import * as T from '../printer-sentences.js';
import { SLICE_AGAIN } from '../slicing-sentences.js';
import { el, message } from './telling.js';

const DOT_COLOUR = { failed: 'var(--danger)', sending: 'var(--accent)', starting: 'var(--accent)', waiting: 'var(--warn-line)' };

// A picture part without the line of its time, which grows older by itself.
const timeless = (p) => (p && p.shown ? { ...p, shown: { ...p.shown, taken: null } } : p);

// createPrintCard(root, {printing, store, confirm}): `root` the panel; `confirm(anchor, spec)` the
// panel's confirmation, which Stop print and Stop following ask first.
export function createPrintCard(root, { printing, store, confirm }) {
  const live = root.querySelector('#send-live');
  const note = root.querySelector('#last-print');
  const endedBox = root.querySelector('#send-ended');
  const again = root.querySelector('#send-again');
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

  // An answer to the printer's warning, after its question when it has one; Go back changes nothing
  async function answer(anchor, b, about) {
    const go = confirm && b.question ? await confirm(anchor, { question: b.question, go: b.label, keep: W.GO_BACK }) : true;
    if (go) await printing.warning.answer(b.answer, about);
    else if (anchor.isConnected) anchor.focus();
  }

  // The camera's picture on a card (print-picture.js): what is said of one that failed, the picture
  // with its time, and its buttons. With nothing to put away, Take a picture is returned for the
  // row of the answers. `taken` is the line of its time, which changes in place; `place` the element the
  // card stands in, where the focus goes back to after Close the camera.
  function buildPicture(box, p, place) {
    if (p.error) box.append(message(p.error));
    let taken = null;
    if (p.shown) {
      const shown = el('figure', 'pc-picture');
      const img = el('img');
      img.src = p.shown.url;
      img.alt = W.PICTURE_ALT;
      img.addEventListener('error', () => printing.picture.gone(p.shown.id));
      const said = el('figcaption', 'camera-said');
      taken = el('div', 'camera-taken', p.shown.taken);
      said.append(taken);
      if (p.shown.dark) said.append(el('div', 'camera-dark', p.shown.dark));
      shown.append(img, said);
      box.append(shown);
    }
    const acts = el('div', 'pc-acts pc-answers');
    const take = button(p.take.label, 'btn small pc-take', () => printing.picture.take(p.of));
    take.disabled = p.take.disabled;
    acts.append(take);
    box.append(acts);
    if (!p.close) return { taken, acts };
    acts.append(button(p.close, 'btn small pc-close', () => {
      printing.picture.close();
      const again = place.querySelector('.pc-take');
      if (again) again.focus({ preventScroll: true });
    }));
    return { taken, acts: null };
  }

  // A warning that may be answered here, under the printer's own sentence: what was pressed and what
  // became of it; then, after the picture, its buttons, beside Take a picture in `row` or in their own.
  function buildWarning(box, w) {
    if (w.lines.length) box.append(el('div', 'pc-note pc-warning-lines', w.lines.join(' ')));
    if (w.note) box.append(message({ kind: w.note.kind, what: w.note.what, todo: w.note.todo }));
  }
  function buildAnswers(box, w, row) {
    if (!w.buttons.length) return;
    const acts = row ?? el('div', 'pc-acts pc-answers');
    const about = { warning: w.warning };
    for (const spec of w.buttons) {
      const b = button(spec.label, 'btn small pc-answer', (event) => { event.stopPropagation(); answer(b, spec, about); });
      b.dataset.answer = spec.answer;
      b.disabled = spec.disabled;
      acts.append(b);
    }
    if (!row) box.append(acts);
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

  // The Send step's card of how the user's last print ended (printing.js's `outcome`), the print
  // card's shape in its last state: a mark and the head, what was printed, a full bar for a finish,
  // the figures, the printer's own sentence, the remedy, the folded Details and Slice again. Above
  // it the step's heading; under it the heading over sending again, and the footer's button drawn
  // as a secondary button (`#wizard.print-ended`), so that sending again is reachable but never
  // the first thing the eye meets. Built afresh only when it changes.
  const MARK = { done: '✓', failed: '✕', stopped: '■' };
  let endedKey = null;
  let endedTaken = null;
  function drawOutcome(o) {
    root.classList.toggle('print-ended', Boolean(o));
    if (again) {
      again.hidden = !o;
      again.textContent = !o || !o.samePlate ? T.NEXT_PRINT : o.printed ? T.PRINT_AGAIN : T.SEND_AGAIN;
    }
    if (!endedBox) return;
    const k = o ? JSON.stringify({ ...o, picture: timeless(o.picture) }) : null;
    if (k === endedKey) {
      if (endedTaken) endedTaken.textContent = o.picture.shown.taken;
      return;
    }
    endedKey = k;
    endedTaken = null;
    if (!o) { endedBox.replaceChildren(); return; }
    const box = el('div', `print-card ended ${o.kind}`);
    const head = el('div', 'pc-head');
    const mark = el('span', 'pc-mark', MARK[o.kind] ?? MARK.failed);
    mark.setAttribute('aria-hidden', 'true');
    head.append(mark, el('span', 'pc-state', o.head));
    box.append(head);
    if (o.what) box.append(el('div', 'pc-file', o.what));
    if (o.bar !== null) {
      const bar = el('div', 'pc-bar');
      const fill = el('div');
      fill.style.width = `${o.bar * 100}%`;
      bar.append(fill);
      box.append(bar);
    }
    const grid = el('div', 'pc-grid');
    for (const [value, label] of o.cells) {
      const cell = el('div');
      cell.append(el('strong', null, value), document.createTextNode(label));
      grid.append(cell);
    }
    box.append(grid);
    // (the printer's own sentence in amber, as while it waited: the mark says how it ended, and an
    // ending is never a red box)
    if (o.fault) box.append(message({ kind: 'warn', what: o.fault }));
    if (o.todo) box.append(el('div', 'pc-todo', o.todo));
    if (o.picture) endedTaken = buildPicture(box, o.picture, endedBox).taken;
    if (o.details.length) {
      const folded = el('details');
      folded.append(el('summary', null, T.DETAILS));
      for (const [label, value] of o.details) folded.append(el('div', null, `${label}: ${value}`));
      box.append(folded);
    }
    if (o.sliceAgain) {
      const acts = el('div', 'pc-acts');
      acts.append(button(SLICE_AGAIN, 'btn small primary', () => printing.sliceAgain()));
      box.append(acts);
    }
    endedBox.replaceChildren(box);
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
    // (the quiet line is a message of the step's one family, as every other note on the card)
    if (c.stale) {
      const quiet = message({ kind: 'warn', what: c.stale });
      quiet.classList.add('pc-quiet');
      box.append(quiet);
    }
    if (c.refusal) box.append(message({ kind: c.refusal.kind, what: c.refusal.what, todo: c.refusal.todo }));
    if (c.waiting) box.append(message({ kind: 'warn', what: c.waiting.what, hint: c.waiting.hint, todo: c.waiting.todo }));
    if (c.warning) buildWarning(box, c.warning);
    const picture = c.picture ? buildPicture(box, c.picture, live) : null;
    if (c.warning) buildAnswers(box, c.warning, picture && picture.acts);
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
    figures = { pct, fill, strongs, taken: picture && picture.taken };
  }

  function draw() {
    const m = printing.model();
    drawNote(m);
    drawOutcome(m.outcome);
    const c = m.card;
    if (!c) {
      if (key !== null) { live.replaceChildren(); key = null; figures = null; }
      return;
    }
    const k = JSON.stringify({ ...c, pct: Boolean(c.pct), bar: null, cells: c.cells.map((x) => x[1]), picture: timeless(c.picture) });
    if (k === key && figures) {
      figures.pct.textContent = c.pct;
      figures.fill.style.width = `${c.bar * 100}%`;
      if (figures.taken) figures.taken.textContent = c.picture.shown.taken;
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
