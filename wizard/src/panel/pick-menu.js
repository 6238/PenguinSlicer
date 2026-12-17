// The wizard's own menu of rows (the mockup "before other Onshape groups", PS.pickMenu): a button
// showing the chosen row's label and state, opening a list of rows, each with its label, its state
// on the right (coloured by its class: green, blue, amber, muted) and a line under it, a disabled row
// greyed with its tooltip, and headings between rows. Used by the Settings step's Filament, Printer
// and Nozzle menus. The markup takes the mockup's class names (`pick`, `pick-btn`, `pick-list`,
// `pick-item`, `pick-head`, `pick-top`, `pick-label`, `pick-state`, `pick-line`, `pick-chev`), so
// the mockup's style sheet styles it.
//
// The button keeps the id it is given, and the texts inside it take no pointer, so a press on the
// menu is a press on the element of that id. Opened by a click or by Enter, Space or the down arrow
// on the button; closed by a click outside, Escape (back on the button) or a pick. In the list the
// arrows move between the rows that can be picked, Enter or Space picks.
import { el } from './telling.js';

// The mockup's chevron of every dropdown, 16 × 10, 10 px from the right edge.
const CHEVRON = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 10'%3E%3Cpath d='M2 2l6 6 6-6' fill='none' stroke='%232b3440' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") no-repeat center / 16px 10px`;

// createPickMenu({id, label, onPick}) is {node, button, set(rows, chosen), isOpen(), close()}: `rows`
// as settings-choice.js gives them, `chosen` the chosen row's key; `onPick(key)` is told a row other
// than the chosen one was picked.
export function createPickMenu({ id, label, onPick }) {
  const node = el('div', 'pick');
  const button = el('button', 'pick-btn');
  button.type = 'button';
  button.id = id;
  button.setAttribute('aria-haspopup', 'listbox');
  button.setAttribute('aria-expanded', 'false');
  const list = el('ul', 'pick-list');
  list.setAttribute('role', 'listbox');
  list.setAttribute('aria-label', label);
  list.hidden = true;
  node.append(button, list);
  // The mockup's rules for the box and the list, set on the elements until the wizard's style
  // sheet holds the mockup's `.pick` rules (an ask of unit 2W3's build record); each value is the
  // mockup's, so the style sheet's rules agree with them. The page's policy refuses a <style>.
  Object.assign(node.style, { position: 'relative', display: 'block', minWidth: '0' });
  Object.assign(button.style, {
    display: 'flex', alignItems: 'center', gap: '6px', width: '100%', minWidth: '0', padding: '8px 40px 8px 8px', position: 'relative',
    background: 'var(--panel-2)', border: '1px solid var(--line)', borderRadius: '6px', color: 'var(--ink)', font: 'inherit', textAlign: 'left', cursor: 'pointer',
  });
  Object.assign(list.style, {
    position: 'absolute', left: '0', right: '0', top: 'calc(100% + 2px)', zIndex: '35', margin: '0', padding: '4px', listStyle: 'none', minWidth: '230px',
    background: 'var(--panel)', border: '1px solid var(--line)', borderRadius: '6px', boxShadow: '0 6px 18px rgba(31, 35, 40, 0.18)', maxHeight: '340px', overflowY: 'auto',
  });
  let rows = [];
  let chosen = null;

  const items = () => [...list.querySelectorAll('.pick-item:not(.off)')];
  function open() {
    list.hidden = false;
    button.setAttribute('aria-expanded', 'true');
    (list.querySelector('.pick-item.on:not(.off)') ?? items()[0])?.focus();
  }
  function close(refocus = false) {
    if (list.hidden) return;
    list.hidden = true;
    button.setAttribute('aria-expanded', 'false');
    if (refocus) button.focus();
  }
  function pick(key) {
    close(true);
    if (key !== chosen) onPick(key);
  }

  button.addEventListener('click', (event) => {
    event.stopPropagation();
    if (list.hidden) open(); else close();
  });
  button.addEventListener('keydown', (event) => {
    if (event.key === 'ArrowDown' && list.hidden) { event.preventDefault(); open(); }
  });
  list.addEventListener('keydown', (event) => {
    const all = items();
    const at = all.indexOf(node.ownerDocument.activeElement);
    if (event.key === 'Escape') { event.preventDefault(); close(true); }
    else if (event.key === 'ArrowDown' && all.length) { event.preventDefault(); all[Math.min(at + 1, all.length - 1)].focus(); }
    else if (event.key === 'ArrowUp' && all.length) { event.preventDefault(); all[Math.max(at - 1, 0)].focus(); }
    else if ((event.key === 'Enter' || event.key === ' ') && at >= 0) { event.preventDefault(); pick(all[at].dataset.key); }
  });
  node.ownerDocument.addEventListener('click', (event) => { if (!node.contains(event.target)) close(); });

  // A row's state, in its colour (the mockup's `.pick-state` classes).
  const COLOURS = { green: 'var(--ok)', blue: '#0969da', amber: 'var(--warn)', muted: 'var(--muted)' };
  function stateNode(r) {
    const span = el('span', `pick-state ${r.stateCls ?? ''}`.trim(), ` · ${r.state}`);
    Object.assign(span.style, { fontSize: '12px', color: COLOURS[r.stateCls] ?? 'var(--muted)' });
    return span;
  }

  // A text that takes no pointer, so that a press lands on the button itself.
  const passive = (span) => { span.style.pointerEvents = 'none'; return span; };

  let drawn = null;
  function set(newRows, newChosen) {
    // drawn again only when something changed, so that an open list keeps its focus
    const now = JSON.stringify([newRows, newChosen]);
    if (now === drawn) return;
    drawn = now;
    rows = newRows;
    chosen = newChosen;
    const current = rows.find((r) => r.key !== undefined && r.key === chosen) ?? rows.find((r) => r.key !== undefined) ?? null;
    button.replaceChildren(passive(el('span', 'pick-label', current ? current.label : '')));
    if (current && current.state) button.append(passive(stateNode(current)));
    const chev = passive(el('span', 'pick-chev'));
    Object.assign(chev.style, { position: 'absolute', right: '10px', top: '50%', width: '16px', height: '10px', marginTop: '-5px', background: CHEVRON });
    button.append(chev);
    button.setAttribute('aria-label', current ? `${label}: ${current.label}` : label);
    list.replaceChildren(...rows.map((r) => {
      if (r.heading) return el('li', 'pick-head', r.heading);
      const li = el('li', `pick-item${r.disabled ? ' off' : ''}${current && r.key === current.key ? ' on' : ''}`);
      li.setAttribute('role', 'option');
      li.setAttribute('aria-selected', String(Boolean(current && r.key === current.key)));
      if (r.disabled) li.setAttribute('aria-disabled', 'true');
      li.tabIndex = r.disabled ? -1 : 0;
      li.dataset.key = r.key;
      if (r.title) li.title = r.title;
      Object.assign(li.style, { padding: '6px 8px', borderRadius: '4px', cursor: r.disabled ? 'default' : 'pointer', fontSize: '13px' });
      if (r.disabled) li.style.color = 'var(--muted)';
      const top = el('div', 'pick-top');
      top.append(el('span', 'pick-label', r.label));
      if (r.state) top.append(stateNode(r));
      li.append(top);
      if (r.line) {
        const line = el('div', 'pick-line', r.line);
        Object.assign(line.style, { fontSize: '12px', color: 'var(--muted)' });
        li.append(line);
      }
      if (!r.disabled) li.addEventListener('click', (event) => { event.stopPropagation(); pick(r.key); });
      return li;
    }));
  }

  return { node, button, set, isOpen: () => !list.hidden, close };
}
