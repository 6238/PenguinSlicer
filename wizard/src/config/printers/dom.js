// The Printers section's small builders of markup, in the configuration area's classes (the
// mockup's css/config.css, docs/mockups/before-other-groups/): a row that opens an item, a field
// with its label and the line under it, a quiet link, a group heading, a message. Every text is set
// as text, never as markup: a printer's or a printer connector's name is hostile until shown.
import { el } from '../../panel/telling.js';

export { el };

export function button(label, className, onClick) {
  const b = el('button', className, label);
  b.type = 'button';
  if (onClick) b.addEventListener('click', onClick);
  return b;
}

// A quiet link-like button, and a link to a page that opens in a tab of its own.
export const quiet = (label, className, onClick) => button(label, `cfg-lk${className ? ` ${className}` : ''}`, onClick);
export function pageLink(label, href) {
  const a = el('a', 'cfg-txtlk', label);
  a.href = href;
  a.target = '_blank';
  a.rel = 'noopener';
  return a;
}

// A row that opens an item: its name, a muted line or two ({text, amber}), a chevron.
export function openRow(name, lines, onClick, className = '') {
  const row = button(null, `cfg-row cfg-open${className ? ` ${className}` : ''}`, onClick);
  const text = el('span', 'cfg-row-text');
  text.append(el('b', null, name));
  for (const line of lines) text.append(el('small', line.amber ? 'amber' : null, line.text));
  row.append(text, el('span', 'cfg-chev', '›'));
  return row;
}

// A field: its label, the control, the line under it (an element, kept for updating).
export function field(label, control, note = null) {
  const f = el('div', 'cfg-fld');
  f.append(el('label', null, label), control);
  if (note) f.append(note);
  return f;
}

export function input(value, onInput, { max = null, className = '', label = null } = {}) {
  const i = el('input', `cfg-in${className ? ` ${className}` : ''}`);
  i.type = 'text';
  i.value = value ?? '';
  i.autocomplete = 'off';
  if (max) i.maxLength = max;
  if (label) i.setAttribute('aria-label', label);
  i.addEventListener('input', () => onInput(i.value));
  return i;
}

export function select(options, value, onChange, label = null) {
  const s = el('select', 'cfg-in');
  for (const [v, text] of options) {
    const option = el('option', null, text);
    option.value = String(v);
    if (String(v) === String(value)) option.selected = true;
    s.append(option);
  }
  if (label) s.setAttribute('aria-label', label);
  s.addEventListener('change', () => onChange(s.value));
  return s;
}

export const note = (text, className = '') => el('p', `cfg-note${className ? ` ${className}` : ''}`, text);
export const heading = (text, className = '') => el('h3', `cfg-grp${className ? ` ${className}` : ''}`, text);

// A message: kind 'ok', 'warn' or 'error', its lines.
export function message(kind, lines) {
  const m = el('div', `msg ${kind}`);
  lines.forEach((line, i) => m.append(el('div', i === 0 ? 'what' : 'todo', line)));
  return m;
}
