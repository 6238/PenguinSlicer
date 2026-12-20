// The Settings step's drawing and advanced settings' (wizard/README-details.md, "The Settings step",
// "Advanced settings"), into the mockup's markup: the step's #p-filament, #p-profile,
// #p-profile-clears, #p-overrides with its four menus, #adv-entry and #adv-effect, and #advanced.
// Their behaviour is settings.js's; this module draws them and passes on what the user does.
// Every name and sentence, Orca's words for a setting included, is set as text, never as markup.
//   - From several printers (unit 2W3), the menus in the order Filament, Printer, Nozzle, Profile:
//     Filament, Printer and Nozzle the wizard's own menus of rows (pick-menu.js, rows from
//     settings-choice.js), a filament that does not fit greyed; Printer a plain line with one
//     printer, Printer type with none supported; then the quiet line naming the Orca print
//     settings taken, and the amber line that holds Next (a change refused for the printer type and
//     nozzle, or no filament that fits: settings-watch.js).
//   - The Profile menu, each profile's purpose its option's tooltip; the caution under it while
//     there are changes.
//   - The four quick changes; then either the Advanced settings button alone or the changes box: its
//     heading, one line for each change, each a link that opens advanced settings at that setting,
//     and the Advanced settings button.
//   - Advanced settings, filling the panel: its header with Reset all, which asks first; below 480 px
//     of panel an accordion of the table's sections, from 480 px a rail of them; each section's
//     setting groups, each setting's control drawn from its kind; Back to Settings, the only way
//     out. What it covers is inert while it is open. Which sections and setting groups are closed
//     is kept here, in the page's memory only, for as long as the page is loaded.
//   - From stage 3 before other Onshape groups (unit 3W2): the two tabs Print settings and Filament
//     with their counts and first lines, the Filament tab's values (advanced-settings.js, asked on
//     opening, its failure shown in the service's words with nothing to change), someone else's
//     value where a filament setting allows it, the line under a changed setting kept for each flow,
//     the temperature note, a figure past the greatest value refused as typed, "Also set by"; Save
//     as profile beside Reset all with its dialog (save-as-profile.js) and the message after it;
//     " (filament)" at the end of a filament setting's line in the changes box, and the Settings
//     step's grey line for a profile that sets a filament setting for the other flow only. Which
//     sections and setting groups are closed is kept for each tab.
import { NIL, formatValue } from '../settings.js';
import {
  ADVANCED_ALSO_SET_BY, ADVANCED_BASED_ON, ADVANCED_FILAMENT_MARK, ADVANCED_FILAMENT_READING, ADVANCED_FLOW_ONLY, ADVANCED_NIL_LABELS,
  ADVANCED_OWN_VALUE, ADVANCED_SAVE_AS_PROFILE, ADVANCED_SETTINGS, ADVANCED_SUB, ADVANCED_TAB_COUNT, ADVANCED_TAB_FILAMENT,
  ADVANCED_TAB_PRINT, ALSO_QUICK, CHANGED_COUNT, COLLAPSE_ALL, EXPAND_ALL, IN_SECTION, KEEP_CHANGES, OPEN_AT, PROFILE_PURPOSE,
  PROFILE_WAS, RESET, RESET_ALL, RESET_ALL_QUESTION, RESET_TO, SERVICE_WORDS,
} from '../sentences.js';
import { alsoSetBy, settingsFlowLines, temperatureNote, typedRefusal } from './advanced-rules.js';
import { createFilamentValues, createSaveDialog } from './advanced-settings.js';
import { createProfileSaver } from './save-as-profile.js';
import {
  chooseNozzle, chooseTarget, filamentField as filamentChoice, nozzleField as nozzleChoice, printerField as printerChoice, quietLine,
} from '../settings-choice.js';
import { createSettingsWatch } from '../settings-watch.js';
import { FILAMENT_FIELD, NOZZLE_FIELD, PRINTER_FIELD } from '../sentences/settings-sentences.js';
import { createPickMenu } from './pick-menu.js';
import { changeLine } from './summary.js';
import { confirmation, el, message } from './telling.js';

export const ADVANCED_WIDE_PX = 480;          // from this width of panel, the rail of sections
const COVERED = ['#wiz-header', '#wiz-body', '#wiz-nav'];
const SVG = 'http://www.w3.org/2000/svg';
// The mockup's icons: a chevron, and the double chevrons of Expand all and Collapse all.
const CHEVRON = 'M8.59 16.59 13.17 12 8.59 7.41 10 6l6 6-6 6z';
const UNFOLD_MORE = 'M12 5.83 15.17 9l1.41-1.41L12 3 7.41 7.59 8.83 9zm0 12.34L8.83 15l-1.41 1.41L12 21l4.59-4.59L15.17 15z';
const UNFOLD_LESS = 'M7.41 18.59 8.83 20 12 16.83 15.17 20l1.41-1.41L12 14zm9.18-13.18L15.17 4 12 7.17 8.83 4 7.41 5.41 12 10z';

// A part of an id made from Orca's words for a section or a setting group.
export const idPart = (text) => String(text).replace(/[^A-Za-z0-9]+/g, '-');

function icon(doc, path) {
  const svg = doc.createElementNS(SVG, 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('aria-hidden', 'true');
  const p = doc.createElementNS(SVG, 'path');
  p.setAttribute('fill', 'currentColor');
  p.setAttribute('d', path);
  svg.append(p);
  return svg;
}

function chevron(doc, open) {
  const c = el('span', `chev${open ? ' open' : ''}`);
  c.append(icon(doc, CHEVRON));
  return c;
}

function fillSelect(select, options, value) {
  select.replaceChildren(...options.map((o) => {
    const option = el('option', null, o.text);
    option.value = o.value;
    if (o.title) option.title = o.title;
    return option;
  }));
  select.value = value ?? '';
}

// createSettingsStep({root, settings, store, window, api, report, clock, reloadConfiguration})
// draws the step and advanced settings, and keeps them drawn. `root` is the panel, #wizard. `api`
// (the module that makes every request) asks the check for the printer type and nozzle, the
// Filament tab's values and Save as profile's read and save, and `report(what, fields)` writes the
// page's lines catalog_lost_shown and printer_type_none (settings-watch.js); without them none of
// these is done (no api, or no clock: no Save as profile; no api: the Filament tab says what it
// waits for).
// `clock` and `reloadConfiguration(options)` serve Save as profile: the time of another user's save,
// and the configuration read again as the user's own save. (`storage` is passed by main.js and not
// needed here.)
export function createSettingsStep({
  root, settings, store, window: win = globalThis, api = null, report = null,
  clock = null, reloadConfiguration = () => Promise.resolve(),
}) {
  const doc = root.ownerDocument;
  const $ = (selector) => root.querySelector(selector);
  const section = $('section.step[data-step="settings"]');
  const filamentMenu = $('#p-filament');
  const profileMenu = $('#p-profile');
  const caution = $('#p-profile-clears');
  const entry = $('#adv-entry');
  const box = $('#adv-effect');
  const advanced = $('#advanced');
  const body = $('#adv-body');
  const resetAll = $('#adv-reset-all');

  // ---- Filament, Printer and Nozzle (unit 2W3): the wizard's own menus of rows, in the order
  // Filament, Printer, Nozzle, Profile; each field a <div>, since a <label> would forward a click on
  // a row to the menu's button. Under the fields, the quiet line, a change refused for the printer
  // type and nozzle, and that no filament fits.
  const field = (name) => {
    const box = el('div', 'field');
    box.append(el('span', null, name));
    return box;
  };
  const filamentField = field(FILAMENT_FIELD);
  const filamentPick = createPickMenu({ id: 'p-filament', label: FILAMENT_FIELD, onPick: (name) => settings.chooseFilament(name) });
  filamentField.append(filamentPick.node);
  filamentMenu.closest('label').replaceWith(filamentField);
  const printerField = field(PRINTER_FIELD);
  printerField.id = 'p-printer-field';
  const printerPick = createPickMenu({ id: 'p-printer', label: PRINTER_FIELD, onPick: (key) => choose(chooseTarget(store.get(), key)) });
  const printerPlain = el('div', 'plain-line');
  printerPlain.id = 'p-printer-plain';
  const printerLine = el('p', 'grey-line field-after');
  printerLine.id = 'p-printer-line';
  printerField.append(printerPick.node, printerPlain, printerLine);
  const nozzleField = field(NOZZLE_FIELD);
  nozzleField.id = 'p-nozzle-field';
  const nozzlePick = createPickMenu({ id: 'p-nozzle', label: NOZZLE_FIELD, onPick: (key) => choose(chooseNozzle(store.get(), key)) });
  const nozzleLine = el('p', 'grey-line field-after');
  nozzleLine.id = 'p-nozzle-line';
  nozzleField.append(nozzlePick.node, nozzleLine);
  filamentField.after(printerField, nozzleField);
  const orcaLine = el('p', 'grey-line orca-line');
  orcaLine.id = 'p-orca-line';
  const heldLine = el('p', 'caution');
  heldLine.id = 'p-settings-held';
  // a profile that sets a filament setting for the other flow only: one grey line each (unit 3W2)
  const flowLines = el('div', 'flow-lines');
  flowLines.id = 'p-flow-lines';
  $('.setup-grid').after(orcaLine, flowLines, heldLine);
  function choose(patch) { if (patch) store.set({ plate: patch }); }
  const watch = createSettingsWatch({ store, api, report, changes: () => Object.fromEntries(settings.changes().map((c) => [c.name, c.value])) });

  function drawChoices() {
    const state = store.get();
    const filaments = filamentChoice(state);
    filamentPick.set(filaments.rows, filaments.chosen);
    const printer = printerChoice(state);
    printerField.firstChild.textContent = printer.label;
    printerPick.node.hidden = printer.kind === 'plain';
    printerPlain.hidden = printer.kind !== 'plain';
    if (printer.kind === 'plain') printerPlain.textContent = printer.text;
    else printerPick.set(printer.rows, printer.chosen);
    printerLine.hidden = !printer.line;
    printerLine.textContent = printer.line ?? '';
    const nozzle = nozzleChoice(state);
    nozzleField.hidden = nozzle.rows.length === 0;
    nozzlePick.set(nozzle.rows, nozzle.chosen);
    nozzleLine.hidden = !nozzle.line;
    nozzleLine.textContent = nozzle.line ?? '';
    const quiet = quietLine(state);
    orcaLine.hidden = !quiet;
    orcaLine.textContent = quiet ?? '';
    const flows = settingsFlowLines(state);
    flowLines.hidden = flows.length === 0;
    flowLines.replaceChildren(...flows.map((text) => el('p', 'grey-line', text)));
    const held = state.settingsHeld ?? null;
    heldLine.hidden = !held;
    heldLine.replaceChildren();
    if (held) {
      const mark = el('span', 'caution-icon', '⚠');
      mark.setAttribute('aria-hidden', 'true');
      heldLine.append(mark, doc.createTextNode(held));
    }
  }

  profileMenu.addEventListener('change', () => settings.chooseProfile(profileMenu.value));
  for (const quick of settings.QUICK) {
    const menu = $(`#ov-${quick.id}`);
    menu.addEventListener('change', () => settings.setQuick(quick.id, menu.value));
  }
  $('#btn-advanced').addEventListener('click', () => open(null));

  function drawStep() {
    const { plate } = store.get();
    drawChoices();
    fillSelect(profileMenu, settings.profiles().map((p) => ({ value: p.name, text: p.name, title: p.purpose ? PROFILE_PURPOSE(p.purpose) : null })), plate.profile);

    const warning = settings.caution();
    caution.hidden = !warning;
    caution.replaceChildren();
    if (warning) {
      const mark = el('span', 'caution-icon', '⚠');
      mark.setAttribute('aria-hidden', 'true');
      caution.append(mark, doc.createTextNode(warning));
    }

    for (const quick of settings.quick()) {
      const menu = $(`#ov-${quick.id}`);
      fillSelect(menu, quick.entries, quick.chosen);
      menu.classList.toggle('changed', quick.changed);
      menu.title = quick.title;
    }

    const changes = store.get().plate.changes ?? [];
    entry.hidden = changes.length > 0;
    box.hidden = changes.length === 0;
    box.replaceChildren();
    if (changes.length) {
      box.append(el('strong', null, settings.boxTitle()));
      const list = el('ul');
      for (const change of changes) {
        const item = el('li');
        const link = el('button', 'linkish', `${changeLine(change)}${change.filament ? ADVANCED_FILAMENT_MARK : ''}`);
        link.type = 'button';
        link.id = `chg-line-${change.name}`;
        const setting = settings.entry(change.name);
        link.title = OPEN_AT(setting ? setting.label : change.label);
        link.addEventListener('click', () => open(change.name));
        item.append(link);
        list.append(item);
      }
      const again = el('button', 'btn small', ADVANCED_SETTINGS);
      again.type = 'button';
      again.id = 'adv-effect-btn';
      again.addEventListener('click', () => open(null));
      box.append(list, again);
    }
  }

  // ---- advanced settings
  // Each tab keeps its own closed sections and setting groups and its rail's section.
  const views = {
    print: { sections: new Map(), groups: new Map(), rail: null },
    filament: { sections: new Map(), groups: new Map(), rail: null },
  };
  let tab = 'print';                    // the tab shown: 'print' (Print settings) or 'filament'
  const view = () => views[tab];
  // (the names stage 2 drew with, now the shown tab's)
  const closedSections = { get: (s) => view().sections.get(s), set: (s, v) => view().sections.set(s, v) };   // section: false when closed
  const closedGroups = { get: (k) => view().groups.get(k), set: (k, v) => view().groups.set(k, v) };       // [section, group]: false when closed
  const tabButtons = new Map();         // kind: the tab's button, as last drawn

  // The plate's filament and profile, in the configuration worked out for its printer type and nozzle.
  function plateFilament() {
    const { configuration, plate } = store.get();
    const list = configuration && Array.isArray(configuration.filaments) ? configuration.filaments : [];
    return list.find((f) => f.id === plate.filamentId) ?? list.find((f) => f.name === plate.filament) ?? null;
  }
  function plateProfile() {
    const filament = plateFilament();
    const { plate } = store.get();
    return filament ? filament.profiles.find((p) => p.id === plate.profileId) ?? filament.profiles.find((p) => p.name === plate.profile) ?? null : null;
  }
  // Each tab's first line: the Orca print settings the profile's Layers took, or the catalog filament.
  function basedOn() {
    if (tab === 'filament') return ADVANCED_BASED_ON(plateFilament()?.catalog_filament ?? '');
    return ADVANCED_BASED_ON(plateProfile()?.process ?? '');
  }
  function alsoSetNode(also) {
    const box = el('div', 'also-set');
    box.id = 'adv-also-set';
    box.append(el('div', 'adv-sub', ADVANCED_ALSO_SET_BY(store.get().plate.profile ?? '')));
    for (const { name, value } of also) {
      const row = el('div', 'adv-row');
      row.append(el('label', null, name), el('span', 'ctl', value));
      box.append(row);
    }
    return box;
  }

  // The Filament tab's values, and Save as profile (both need the module that makes requests).
  const filamentValues = api ? createFilamentValues({
    api, settings,
    onChange: () => { if (shown && tab === 'filament') render(); else if (shown) refreshCounts(); },
  }) : null;
  const filamentAnswer = () => (filamentValues ? filamentValues.peek() : null);
  let savedNote = null;                 // the green message after a save, until the next change
  const saver = api && clock ? createProfileSaver({ api, clock, store, settings, reloadConfiguration }) : null;
  const dialog = saver ? createSaveDialog({
    saver,
    onSaved: (text) => { savedNote = text; if (shown) render(); },
    onClosed: () => { if (shown) { render(); saveAs.focus({ preventScroll: true }); } },
  }) : null;
  const saveAs = el('button', 'btn small', ADVANCED_SAVE_AS_PROFILE);
  saveAs.type = 'button';
  saveAs.id = 'adv-save-as';
  saveAs.hidden = !dialog;
  {
    const actions = el('div', 'adv-actions');
    resetAll.replaceWith(actions);
    actions.append(resetAll, saveAs);
  }
  saveAs.addEventListener('click', () => {
    if (!dialog || settings.changes().length === 0) return;
    savedNote = null;
    dialog.open();
    render();
    const nameField = doc.getElementById('adv-save-name');
    if (nameField) nameField.focus({ preventScroll: true });
  });
  let opener = null;                    // the setting whose line opened advanced settings, or null
  let target = null;                    // the setting to bring into sight when it opens
  let shown = false;
  let rows = new Map();                 // name: {row, input, entry}
  let counts = [];                      // [{node, test, rail}] the changed counts drawn

  let usedIds = new Set();              // the ids drawn by this render
  const sectionOpen = (s) => closedSections.get(s) ?? true;
  // a key no two pairs of words share, whatever the words hold
  const groupKey = (s, g) => JSON.stringify([s, g]);
  // An id from Orca's words, made unique among those drawn: words that fold to the same id ("A/B"
  // and "A B") get "-2", "-3" in the table's order, the same at each render.
  function uniqueId(base) {
    let id = base;
    for (let n = 2; usedIds.has(id); n += 1) id = `${base}-${n}`;
    usedIds.add(id);
    return id;
  }
  const groupOpen = (s, g) => closedGroups.get(groupKey(s, g)) ?? true;
  const wide = () => advanced.classList.contains('wide');

  // Opened at a setting (a line of the changes box), on its tab; by the button, on Print settings.
  function open(name) {
    opener = name;
    target = name;
    tab = name && settings.kindOf(name) === 'filament' ? 'filament' : 'print';
    if (name) {
      const setting = settings.entry(name);
      if (setting) {
        view().rail = setting.section;
        closedSections.set(setting.section, true);
        closedGroups.set(groupKey(setting.section, setting.group), true);
      }
    }
    settings.openAdvanced();
  }
  // The first control of the settings shown, where opening puts the focus.
  const firstControl = () => body.querySelector('.adv-area button') ?? body.querySelector('button') ?? $('#adv-done');

  function fit() {
    const width = advanced.clientWidth || root.clientWidth;
    if (!width) return false;
    const isWide = width >= ADVANCED_WIDE_PX;
    if (isWide === wide()) return false;
    advanced.classList.toggle('wide', isWide);
    return true;
  }

  function show() {
    shown = true;
    for (const selector of COVERED) { const covered = $(selector); if (covered) covered.inert = true; }
    advanced.hidden = false;
    savedNote = null;
    if (filamentValues) filamentValues.opening();
    fit();
    render();
    if (target && rows.has(target)) {
      const { row, input } = rows.get(target);
      row.scrollIntoView({ block: 'center' });
      row.classList.remove('flash');
      void row.offsetWidth;            // so that the flash runs again on a second opening
      row.classList.add('flash');
      input.focus({ preventScroll: true });
    } else {
      firstControl().focus();
    }
    target = null;
  }

  function hide() {
    shown = false;
    if (dialog) dialog.close();
    advanced.hidden = true;
    for (const selector of COVERED) { const covered = $(selector); if (covered) covered.inert = false; }
    drawStep();
    const back = (opener && doc.getElementById(`chg-line-${opener}`))
      || (!entry.hidden ? $('#btn-advanced') : doc.getElementById('adv-effect-btn'));
    opener = null;
    if (back) back.focus();
  }

  function countText(n) { return n ? CHANGED_COUNT(n) : ''; }

  function expandButton(sectionName, groups) {
    const allOpen = groups.every((g) => groupOpen(sectionName, g.group));
    const b = el('button', 'icon-btn adv-expand');
    b.type = 'button';
    b.id = uniqueId(`adv-expand-${idPart(sectionName)}`);
    b.append(icon(doc, allOpen ? UNFOLD_LESS : UNFOLD_MORE));
    b.title = allOpen ? COLLAPSE_ALL : EXPAND_ALL;
    b.setAttribute('aria-label', IN_SECTION(b.title, sectionName));
    b.addEventListener('click', (event) => {
      event.stopPropagation();
      for (const g of groups) closedGroups.set(groupKey(sectionName, g.group), !allOpen);
      render();
    });
    return b;
  }

  function control(setting) {
    const id = `adv-${setting.name}`;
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
      nil.id = `adv-nil-${setting.name}`;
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

  function showValue(setting, input, nil = null) {
    const value = settings.value(setting.name) ?? '';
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

  function settingRow(setting) {
    const row = el('div', 'adv-row');
    row.id = `adv-row-${setting.name}`;
    const label = el('label', null, setting.label);
    label.htmlFor = `adv-${setting.name}`;
    const quick = settings.QUICK.find((q) => q.name === setting.name);
    const tip = [setting.explanation, quick ? ALSO_QUICK(quick.label) : ''].filter(Boolean).join(' ');
    if (tip) label.title = tip;
    const ctl = el('div', 'ctl');
    const { input, unit, nil } = control(setting);
    if (nil) ctl.append(nil);
    ctl.append(input, unitNode(unit));
    row.append(label, ctl);
    const drawn = { row, input, nil, setting, kept: undefined };
    const filament = settings.kindOf(setting.name) === 'filament';
    input.addEventListener('change', () => {
      const read = settings.set(setting.name, input.value);
      const bad = row.querySelector('.bad');
      if (bad) bad.remove();
      input.classList.toggle('invalid', !read.ok);
      // the value the refusal's sentence names, so that the refusal goes when that value changes
      drawn.kept = read.ok ? undefined : settings.value(setting.name);
      // a filament setting's figure past its greatest value is said as typed (unit 3W2)
      const asTyped = !read.ok && filament ? typedRefusal(setting, input.value) : null;
      if (!read.ok) row.append(el('div', 'bad', asTyped ?? `${read.report.message} ${read.report.remedy}`));
    });
    if (nil) {
      nil.addEventListener('change', () => {
        if (nil.value === NIL) { settings.set(setting.name, NIL); return; }
        input.hidden = false;
        input.focus({ preventScroll: true });
      });
    }
    rows.set(setting.name, drawn);
    refreshRow(setting.name);
    return row;
  }

  // A row drawn again in place after its value changed: its value, its look as changed, and the
  // line under it with the profile's value and Reset. A refusal stays, with the text refused, only
  // while the value it names as kept is still the setting's value: Reset all, or anything else
  // that changes that value, drops it and shows the new value.
  function dropRefusal(drawn) {
    drawn.input.classList.remove('invalid');
    drawn.kept = undefined;
    const bad = drawn.row.querySelector('.bad');
    if (bad) bad.remove();
  }
  function refreshRow(name) {
    refreshWas(name);
    refreshNotes(name);
  }
  // The notes under a filament setting (unit 3W2): for a changed setting kept for each flow, that the
  // change is for the nozzle chosen's flow; under a nozzle temperature the user or the profile
  // changed, that it is outside the recommended range. Drawn after the profile's value and Reset.
  function refreshNotes(name) {
    const { row, setting } = rows.get(name);
    for (const old of row.querySelectorAll('.adv-note')) old.remove();
    if (settings.kindOf(name) !== 'filament') return;
    const profile = plateProfile();
    const notes = [];
    if (setting.per_variant === true && settings.isChanged(name)) {
      notes.push(['flow-note', ADVANCED_FLOW_ONLY(profile ? profile.nozzle_flow : null, store.get().plate.profile ?? '')]);
    }
    const temperature = temperatureNote({
      entry: setting, value: settings.value(name), changed: settings.isChanged(name),
      profileOverrides: profile ? profile.filament_overrides : null, answer: filamentAnswer(), alias: plateFilament()?.catalog_filament ?? '',
    });
    if (temperature) notes.push(['temp-note', temperature]);
    const bad = row.querySelector('.bad');
    for (const [kind, text] of notes) row.insertBefore(el('div', `adv-note ${kind}`, text), bad);
  }
  function refreshWas(name) {
    const drawn = rows.get(name);
    const { row, input, setting, nil } = drawn;
    if (input.classList.contains('invalid') && settings.value(name) !== drawn.kept) dropRefusal(drawn);
    if (!input.classList.contains('invalid')) showValue(setting, input, nil);
    const changed = settings.isChanged(name);
    row.classList.toggle('changed', changed);
    const was = row.querySelector('.was');
    if (!changed) { if (was) was.remove(); return; }
    const shownValue = formatValue(setting, settings.profileValue(name));
    if (was) {
      // kept in place, so that a press on Reset that blurs a field and so changes it still lands
      was.firstChild.textContent = PROFILE_WAS(shownValue);
      was.querySelector('.reset').setAttribute('aria-label', RESET_TO(setting.label, shownValue));
      return;
    }
    const line = el('div', 'was');
    line.append(doc.createTextNode(PROFILE_WAS(shownValue)));
    const reset = el('button', 'linkish reset', RESET);
    reset.type = 'button';
    reset.id = `adv-reset-${name}`;
    reset.setAttribute('aria-label', RESET_TO(setting.label, shownValue));
    reset.addEventListener('click', () => {
      dropRefusal(drawn);
      settings.reset(name);
      input.focus({ preventScroll: true });       // the Reset link is gone; its setting keeps the focus
    });
    line.append(reset);
    const bad = row.querySelector('.bad');
    row.insertBefore(line, bad);
  }

  function refreshCounts() {
    const n = settings.changes().length;
    $('#adv-sub').textContent = ADVANCED_SUB(store.get().plate.profile ?? '', n);
    resetAll.disabled = n === 0;
    saveAs.disabled = n === 0 || (dialog !== null && dialog.busy());
    for (const [kind, button] of tabButtons) {
      const label = kind === 'print' ? ADVANCED_TAB_PRINT : ADVANCED_TAB_FILAMENT;
      button.textContent = ADVANCED_TAB_COUNT(label, settings.changedIn((e, k) => k === kind));
    }
    for (const count of counts) {
      const c = settings.changedIn(count.test);
      if (count.rail) {
        count.node.textContent = c ? String(c) : '';
        count.node.hidden = !c;
      } else {
        count.node.textContent = countText(c);
        count.node.hidden = !c;
        count.head.classList.toggle('has-changes', c > 0);
      }
    }
  }

  // A count of the changes `test` accepts among the shown tab's settings.
  function countNode(head, test, className = 'ct') {
    const node = el('span', className);
    head.append(node);
    const shownTab = tab;
    counts.push({ node, test: (entry, kind) => kind === shownTab && test(entry), head, rail: className === 'n' });
  }

  function groupsInto(into, sectionName, groups) {
    for (const g of groups) {
      const isOpen = groupOpen(sectionName, g.group);
      const group = el('div', `adv-grp${isOpen ? ' open' : ''}`);
      const head = el('button', 'adv-sub');
      head.type = 'button';
      head.id = uniqueId(`adv-grp-${idPart(`${sectionName} ${g.group}`)}`);
      head.setAttribute('aria-expanded', String(isOpen));
      head.append(chevron(doc, isOpen), el('span', 'nm', g.group));
      countNode(head, (s) => s.section === sectionName && s.group === g.group);
      head.addEventListener('click', () => { closedGroups.set(groupKey(sectionName, g.group), !isOpen); render(); });
      group.append(head);
      if (isOpen) {
        const list = el('div', 'adv-rows');
        for (const setting of g.settings) list.append(settingRow(setting));
        group.append(list);
      }
      into.append(group);
    }
  }

  // Draws advanced settings' body again, keeping the list's scroll and the focus on the control of
  // the same id.
  function render() {
    const kept = body.querySelector('.adv-list');
    const scroll = kept ? kept.scrollTop : 0;
    const active = doc.activeElement;
    const focusId = active && advanced.contains(active) && active.id ? active.id : null;
    rows = new Map();
    counts = [];
    usedIds = new Set();
    body.replaceChildren();
    // above the settings (unit 3W2): the message after a save, the dialog Save as profile, the two
    // tabs and the shown tab's first line; below, the shown tab's settings
    const top = el('div', 'adv-top');
    if (savedNote) top.append(message({ kind: 'ok', what: savedNote }));
    if (dialog && dialog.isOpen()) top.append(dialog.node);
    const tabs = el('div', 'adv-tabs');
    tabs.setAttribute('role', 'tablist');
    tabButtons.clear();
    for (const kind of ['print', 'filament']) {
      const b = el('button', `adv-tab${kind === tab ? ' on' : ''}`);
      b.type = 'button';
      b.id = `adv-kind-${kind}`;
      b.setAttribute('role', 'tab');
      b.setAttribute('aria-selected', String(kind === tab));
      b.addEventListener('click', () => {
        if (tab === kind) return;
        tab = kind;
        render();
        const list = body.querySelector('.adv-list');
        if (list) list.scrollTop = 0;
      });
      tabButtons.set(kind, b);
      tabs.append(b);
    }
    top.append(tabs, el('p', 'adv-based', basedOn()));
    body.append(top);
    const area = el('div', 'adv-area');
    body.append(area);
    // the Filament tab waits for its values, and says the service's words when they cannot be read
    const values = tab === 'filament' ? (filamentValues ? filamentValues.need() : { status: 'none' }) : null;
    if (values && values.status !== 'ok') {
      if (values.status === 'failed') top.append(message({ kind: 'error', what: SERVICE_WORDS.message, todo: SERVICE_WORDS.remedy }));
      else top.append(el('p', 'adv-based adv-reading', ADVANCED_FILAMENT_READING));
      refreshCounts();
      return;
    }
    const sections = settings.sections(tab);
    const also = tab === 'filament' ? alsoSetBy(plateProfile(), store.get().settingsTable) : [];
    if (wide()) {
      const rail = el('div', 'adv-rail');
      rail.setAttribute('role', 'tablist');
      rail.setAttribute('aria-orientation', 'vertical');
      if (!sections.some((s) => s.section === view().rail)) view().rail = sections.length ? sections[0].section : null;
      const railSection = view().rail;
      for (const s of sections) {
        const on = s.section === railSection;
        const b = el('button', on ? 'on' : '', s.section);
        b.type = 'button';
        b.id = uniqueId(`adv-tab-${idPart(s.section)}`);
        b.setAttribute('role', 'tab');
        b.setAttribute('aria-selected', String(on));
        countNode(b, (x) => x.section === s.section, 'n');
        b.addEventListener('click', () => {
          view().rail = s.section;
          render();
          const list = body.querySelector('.adv-list');
          if (list) list.scrollTop = 0;
        });
        rail.append(b);
      }
      area.append(rail);
      const list = el('div', 'adv-list');
      const col = el('div', 'adv-col');
      const chosen = sections.find((s) => s.section === railSection);
      if (chosen) {
        const head = el('div', 'adv-col-top');
        head.append(el('span', 'adv-col-name', chosen.section), expandButton(chosen.section, chosen.groups));
        col.append(head);
        groupsInto(col, chosen.section, chosen.groups);
      }
      // "Also set by" after the last section's settings
      if (also.length && chosen === sections[sections.length - 1]) col.append(alsoSetNode(also));
      list.append(col);
      area.append(list);
      list.scrollTop = scroll;
    } else {
      const accordion = el('div', 'adv-list adv-accordion');
      for (const s of sections) {
        const isOpen = sectionOpen(s.section);
        const card = el('div', `adv-sec${isOpen ? ' open' : ''}`);
        const headRow = el('div', 'adv-sec-head');
        const head = el('button', 'adv-sec-btn');
        head.type = 'button';
        head.id = uniqueId(`adv-sec-${idPart(s.section)}`);
        head.setAttribute('aria-expanded', String(isOpen));
        head.append(chevron(doc, isOpen), el('span', 'nm', s.section));
        countNode(head, (x) => x.section === s.section);
        // only opening a section makes it the rail's section; a closing is not a choosing
        head.addEventListener('click', () => {
          closedSections.set(s.section, !isOpen);
          if (!isOpen) view().rail = s.section;
          render();
        });
        headRow.append(head);
        if (isOpen) headRow.append(expandButton(s.section, s.groups));
        card.append(headRow);
        if (isOpen) {
          const inner = el('div', 'adv-sec-body');
          groupsInto(inner, s.section, s.groups);
          card.append(inner);
        }
        accordion.append(card);
      }
      if (also.length) accordion.append(alsoSetNode(also));
      area.append(accordion);
      accordion.scrollTop = scroll;
    }
    refreshCounts();
    if (focusId) {
      const again = doc.getElementById(focusId);
      if (again && again !== doc.activeElement) again.focus({ preventScroll: true });
    }
  }

  $('#adv-done').addEventListener('click', () => settings.closeAdvanced());
  resetAll.textContent = RESET_ALL;
  resetAll.addEventListener('click', async () => {
    const n = settings.changes().length;
    if (!n) return;
    const go = await confirmation(advanced, resetAll, {
      question: RESET_ALL_QUESTION(n, store.get().plate.profile ?? ''), go: RESET_ALL, keep: KEEP_CHANGES,
    });
    if (go) settings.resetAll();
    // kept: back on Reset all; reset: Reset all is disabled now, so where opening puts the focus
    if (!resetAll.disabled) resetAll.focus();
    else firstControl().focus();
  });
  if (win.ResizeObserver) {
    new win.ResizeObserver(() => { if (fit() && shown) render(); }).observe(advanced);
  }

  // ---- kept drawn
  let changeCount = settings.changes().length;
  let shownKey = settings.filamentKey();
  settings.subscribe(() => {
    drawStep();
    if (!shown) return;
    // the message after a save stays until the next change; the dialog goes with the last change
    const n = settings.changes().length;
    const hadNone = changeCount === 0;
    changeCount = n;
    if (n > 0 && hadNone && savedNote) { savedNote = null; render(); return; }
    if (n === 0 && dialog && dialog.isOpen() && !dialog.busy()) { dialog.close(); return; }
    for (const name of rows.keys()) refreshRow(name);
    refreshCounts();
  });
  store.subscribe((state, before) => {
    if (state.advanced && !shown && state.step === 'settings') show();
    else if (!state.advanced && shown) hide();
    // a new catalog filament, printer type or flow: the Filament tab reads its values again
    const key = settings.filamentKey();
    const keyMoved = key !== shownKey;
    shownKey = key;
    if (state.configuration !== before.configuration || state.settingsTable !== before.settingsTable
        || state.plate.filament !== before.plate.filament || state.plate.profile !== before.plate.profile
        || state.plate.changes !== before.plate.changes) {
      // (the menus of rows and the lines under them are drawn below, at every change they read)
      drawStep();
      if (shown && (state.settingsTable !== before.settingsTable || (keyMoved && tab === 'filament'))) render();
      else if (shown && state.configuration !== before.configuration) { for (const name of rows.keys()) refreshRow(name); refreshCounts(); }
    } else if (state.plate !== before.plate || state.printers !== before.printers || state.catalogEntries !== before.catalogEntries
        || state.settingsHeld !== before.settingsHeld) {
      drawChoices();
    }
  });
  drawStep();

  return { draw: drawStep, open, section, watch };
}
