// Advanced settings' rows and controls (wizard/README-details.md, "Advanced settings"), one copy for
// the two places that draw them: the Settings step's advanced settings (settings-step.js, the plate's
// changes) and a profile's advanced settings in the configuration area (unit 3W3,
// src/config/profiles/profile-advanced.js, a profile's changes). Lifted out of settings-step.js by
// unit 3W3, its behaviour on the Settings step unchanged. Every name and sentence, Orca's words for a
// setting included, is set as text, never as markup.
//
// createSettingRows({doc, prefix, source, tip, refusal, was, notes}) keeps the rows it draws:
//   row(setting)      a setting's row: its label, its control drawn from its kind, the line under a
//                     changed value with Reset, its notes, and a refusal of what was typed
//   refresh(name)     a row drawn again in place after its value changed
//   refreshAll()      every row drawn
//   has(name), get(name)  whether a row is drawn, and {row, input, setting} (input: its first control)
//   names()           the names of the rows drawn
//   clear()           forgets every row (before a new drawing)
// `source` says the values, each read again at every refresh:
//   value(name, flow)        the value shown (flow: 'standard' or 'high_flow' for a cell of a setting
//                            kept for each flow, else undefined)
//   isChanged(name, flow?)   whether the setting (or that flow of it) is changed
//   set(name, text, flow)    what was typed or picked: {ok} or {ok: false, report}
//   reset(name)              the change taken away
//   flows(setting)?          the flows a row shows one field each for, or null for one control
//   readOnly(setting)?       true: the value shown with no control
// `tip(setting)` the label's tooltip, `refusal(setting, text, read)` the sentence under a refused
// value, `was(setting)` the line under a changed value, {text, aria} (aria names Reset), and
// `notes(name, setting)` the notes after it, [[kind, text]].
import { NIL, formatValue } from '../settings.js';
import { ADVANCED_NIL_LABELS, ADVANCED_OWN_VALUE, RESET } from '../sentences.js';
import { el } from './telling.js';

export function createSettingRows({
  doc, prefix = 'adv', source, tip = () => '', refusal = (setting, text, read) => `${read.report.message} ${read.report.remedy}`,
  was, notes = () => [], flowLabel = (flow) => flow, flowName = (setting, flow) => `${setting.label}, ${flow}`,
}) {
  let rows = new Map();                 // name: {row, input, setting, cells, readOnly}
  const flowsOf = (setting) => (typeof source.flows === 'function' ? source.flows(setting) : null);
  const readOnlyOf = (setting) => typeof source.readOnly === 'function' && source.readOnly(setting) === true;

  function control(setting, id) {
    let input;
    let unit = '';
    if (setting.kind === 'choice') {
      input = el('select');
      // someone else's value first, where the setting may be left to it (unit 3W2)
      const choices = setting.nil_allowed === true ? [{ value: NIL, label: ADVANCED_NIL_LABELS[setting.nil_label] ?? NIL }, ...setting.choices] : setting.choices;
      for (const choice of choices) {
        const option = el('option', null, choice.label);
        option.value = choice.value;
        input.append(option);
      }
    } else if (setting.kind === 'number' && setting.number_form !== 'decimal_or_percent') {
      input = el('input');
      input.type = 'number';
      input.step = setting.number_form === 'integer' ? '1' : 'any';
      if ('min' in setting) input.min = String(setting.min);
      if ('max' in setting) input.max = String(setting.max);
      unit = setting.unit ?? '';
    } else {
      // a text, or a number that may be a percentage, which a number field cannot hold
      input = el('input', setting.kind === 'number' ? 'num-text' : 'text-value');
      input.type = 'text';
      if (setting.kind === 'number') input.inputMode = 'decimal';
      // the field counts UTF-16 units, the slice service code points: room for max_length
      // characters of any plane, the exact count readInput's
      else input.maxLength = setting.max_length * 2;
      unit = setting.unit ?? '';
    }
    input.id = id;
    // a number that may be left to someone else's value: a menu of that value or its own before the
    // field, which shows only for a value of its own (unit 3W2)
    let nil = null;
    if (setting.nil_allowed === true && setting.kind === 'number') {
      nil = el('select', 'nil-pick');
      nil.id = id.replace(`${prefix}-`, `${prefix}-nil-`);
      for (const [value, label] of [[NIL, ADVANCED_NIL_LABELS[setting.nil_label] ?? NIL], ['own', ADVANCED_OWN_VALUE]]) {
        const option = el('option', null, label);
        option.value = value;
        nil.append(option);
      }
    }
    return { input, unit, nil };
  }

  // The unit after a control, in a column of one width so that every control keeps one right edge
  // (phase 2 review, item 7): Orca's words, a unit that may also be a percentage on two lines,
  // the unit and then "or %" ("mm/s", "or %").
  function unitNode(orcaUnit) {
    // Orca's ℃ written °C, as every other place the page writes a temperature
    const unit = String(orcaUnit ?? '').replace(/\u2103/g, '°C');
    const node = el('span', 'unit');
    const either = /^(.*) (or %)$/.exec(unit);
    if (!either) { node.textContent = unit; return node; }
    node.append(doc.createTextNode(either[1]), el('span', 'or', ` ${either[2]}`));
    return node;
  }

  function showValue(setting, cell) {
    const { input, nil } = cell;
    const value = source.value(setting.name, cell.flow) ?? '';
    if (nil) {
      const isNil = value === NIL;
      if (isNil || nil.value === NIL) nil.value = isNil ? NIL : 'own';
      input.hidden = nil.value === NIL;
      if (isNil) { input.value = ''; return; }
    }
    if (setting.kind === 'choice' && ![...input.options].some((o) => o.value === value)) {
      const option = el('option', null, formatValue(setting, value));
      option.value = value;
      input.prepend(option);
    }
    input.value = setting.kind === 'number' && setting.number_form === 'percent' ? String(value).replace(/%$/, '') : value;
  }

  // One control of a row (a cell): the whole row's, or one flow's of a setting kept for each flow.
  function cellOf(setting, drawn, flow) {
    const id = flow ? `${prefix}-${setting.name}-${flow}` : `${prefix}-${setting.name}`;
    const { input, unit, nil } = control(setting, id);
    const cell = { flow, input, nil, unit, kept: undefined };
    input.addEventListener('change', () => {
      const read = source.set(setting.name, input.value, flow);
      const bad = drawn.row.querySelector('.bad');
      if (bad) bad.remove();
      input.classList.toggle('invalid', !read.ok);
      // the value the refusal's sentence names, so that the refusal goes when that value changes
      cell.kept = read.ok ? undefined : source.value(setting.name, flow);
      if (!read.ok) drawn.row.append(el('div', 'bad', refusal(setting, input.value, read)));
    });
    if (nil) {
      nil.addEventListener('change', () => {
        if (nil.value === NIL) { source.set(setting.name, NIL, flow); return; }
        input.hidden = false;
        input.focus({ preventScroll: true });
      });
    }
    return cell;
  }

  function row(setting) {
    const node = el('div', 'adv-row');
    node.id = `${prefix}-row-${setting.name}`;
    const label = el('label', null, setting.label);
    const text = tip(setting);
    if (text) label.title = text;
    const ctl = el('div', 'ctl');
    const drawn = { row: node, input: null, setting, cells: [], readOnly: readOnlyOf(setting) };
    const flows = drawn.readOnly ? null : flowsOf(setting);
    if (drawn.readOnly) {
      drawn.value = el('span', 'ro-value');
      drawn.value.id = `${prefix}-${setting.name}`;
      ctl.append(drawn.value);
    } else if (flows) {
      node.classList.add('two');
      for (const flow of flows) {
        const cell = cellOf(setting, drawn, flow);
        cell.input.setAttribute('aria-label', flowName(setting, flow));
        const one = el('span', 'flow-one');
        one.append(el('span', 'flow-l', flowLabel(flow)));
        if (cell.nil) one.append(cell.nil);
        one.append(cell.input, unitNode(cell.unit));
        ctl.append(one);
        drawn.cells.push(cell);
      }
    } else {
      const cell = cellOf(setting, drawn, undefined);
      if (cell.nil) ctl.append(cell.nil);
      ctl.append(cell.input, unitNode(cell.unit));
      drawn.cells.push(cell);
    }
    drawn.input = drawn.cells[0]?.input ?? drawn.value;
    label.htmlFor = drawn.input.id;
    node.append(label, ctl);
    rows.set(setting.name, drawn);
    refresh(setting.name);
    return node;
  }

  // A row drawn again in place after its value changed: its value, its look as changed, and the
  // line under it with the value it was and Reset. A refusal stays, with the text refused, only
  // while the value it names as kept is still the setting's value: Reset all, or anything else
  // that changes that value, drops it and shows the new value.
  function dropRefusal(drawn) {
    for (const cell of drawn.cells) {
      cell.input.classList.remove('invalid');
      cell.kept = undefined;
    }
    const bad = drawn.row.querySelector('.bad');
    if (bad) bad.remove();
  }

  function refresh(name) {
    refreshWas(name);
    refreshNotes(name);
  }

  function refreshNotes(name) {
    const { row: node, setting } = rows.get(name);
    for (const old of node.querySelectorAll('.adv-note')) old.remove();
    const bad = node.querySelector('.bad');
    for (const [kind, text] of notes(name, setting)) node.insertBefore(el('div', `adv-note ${kind}`, text), bad);
  }

  function refreshWas(name) {
    const drawn = rows.get(name);
    const { row: node, setting } = drawn;
    if (drawn.readOnly) { drawn.value.textContent = formatValue(setting, source.value(name)); return; }
    const stale = drawn.cells.some((cell) => cell.input.classList.contains('invalid') && source.value(name, cell.flow) !== cell.kept);
    if (stale) dropRefusal(drawn);
    for (const cell of drawn.cells) {
      if (!cell.input.classList.contains('invalid')) showValue(setting, cell);
      if (cell.flow) cell.input.classList.toggle('differs', source.isChanged(name, cell.flow));
    }
    const changed = source.isChanged(name);
    node.classList.toggle('changed', changed);
    const line = node.querySelector('.was');
    if (!changed) { if (line) line.remove(); return; }
    const words = was(setting);
    if (line) {
      // kept in place, so that a press on Reset that blurs a field and so changes it still lands
      line.firstChild.textContent = words.text;
      line.querySelector('.reset').setAttribute('aria-label', words.aria);
      return;
    }
    const fresh = el('div', 'was');
    fresh.append(doc.createTextNode(words.text));
    const reset = el('button', 'linkish reset', RESET);
    reset.type = 'button';
    reset.id = `${prefix}-reset-${name}`;
    reset.setAttribute('aria-label', words.aria);
    reset.addEventListener('click', () => {
      dropRefusal(drawn);
      source.reset(name);
      drawn.input.focus({ preventScroll: true });       // the Reset link is gone; its setting keeps the focus
    });
    fresh.append(reset);
    node.insertBefore(fresh, node.querySelector('.bad'));
  }

  return {
    row,
    refresh,
    refreshAll() { for (const name of rows.keys()) refresh(name); },
    has: (name) => rows.has(name),
    get: (name) => rows.get(name),
    names: () => [...rows.keys()],
    clear() { rows = new Map(); },
  };
}
