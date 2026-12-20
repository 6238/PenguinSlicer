// A profile's advanced settings in the configuration area (profiles an Onshape group makes for
// itself, "A profile's screen and its advanced settings"; its details' "A profile's advanced
// settings"; the mockup's profile-adv, profile-adv-menu, profile-adv-flow, profile-adv-changed and
// profile-ceiling screens), drawn for profile-screens.js, which keeps the form. The wizard's own two
// tabs and its rows and controls (src/panel/setting-rows.js); the tabs' sections stand in the area's
// list from 480 px and in the band's menu below it (host.groups), each with the count of the values
// the profile changes in it; Orca's values for the plate's printer type and nozzle (the plate's
// target with the nozzle chosen, or the built-in default's): the Orca print settings the profile's
// Layers take there, from the catalog entries the page holds, and the catalog filament's filament
// profile there, from GET /api/filament-values (advanced-settings.js's loader, one attempt, its
// failure shown in the service's words with nothing to change). A setting kept for each flow shows
// two fields, Standard and High Flow; layer height and the line widths show Orca's value with no
// control.
//
// drawProfileAdvanced(host, {filament, profile, draft, table, state, filamentValues, doc})
//   draws into host.body() and returns {redraw(), close()}: redraw() after a Revert of the form.
//   `filamentValues` is {need(key), peek(key), opening(), listen(fn)} over advanced-settings.js's
//   loader (profile-screens.js makes it, for the page's life), or null with no module that makes
//   requests.
import { DEFAULT_TARGET } from '../../configuration.js';
import { TEMPERATURE_NOTED, alsoSetBy, settingName, temperatureNote, typedRefusal } from '../../panel/advanced-rules.js';
import { createSettingRows } from '../../panel/setting-rows.js';
import { el, message } from '../../panel/telling.js';
import { SERVICE_WORDS } from '../../sentences.js';
import {
  ADVANCED_ALSO_SET_BY, ADVANCED_FILAMENT_READING, ADVANCED_TAB_COUNT, ADVANCED_TAB_FILAMENT, ADVANCED_TAB_PRINT,
} from '../../sentences/advanced-sentences.js';
import { AREA_GROUPS } from '../../sentences/config-sentences.js';
import {
  PROFILES_ADVANCED, PROFILES_ADVANCED_LINE, PROFILES_BASED_ON_FILAMENT, PROFILES_BASED_ON_PRINT, PROFILES_FLOW_FIELD, PROFILES_HIGH_FLOW,
  PROFILES_IS_A_NUMBER, PROFILES_ORCA_VALUE, PROFILES_ORCA_VALUE_BOTH, PROFILES_RESET_TO, PROFILES_STANDARD,
} from '../../sentences/profiles-sentences.js';
import { answerValue, formatValue, sectionsOf } from '../../settings.js';
import { FLOWS, entryOf, valueWords } from '../profile-changes.js';
import { createProfileValues } from './profile-model.js';

const TABS = [['print', ADVANCED_TAB_PRINT], ['filament', ADVANCED_TAB_FILAMENT]];
const FIGURE = /^-?[0-9]+(?:\.[0-9]+)?$/;
const FLOW_LABELS = { standard: PROFILES_STANDARD, high_flow: PROFILES_HIGH_FLOW };
const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

// Which tab and section a profile's advanced settings show, kept for the page's life by profile.
const shownOf = new Map();

export function drawProfileAdvanced(host, { filament, profile, draft, table, state, filamentValues = null, doc = null }) {
  const body = host.body();
  const document = doc ?? body.ownerDocument ?? globalThis.document;
  body.classList.add('cfg-profile', 'cfg-profile-adv');
  host.title(PROFILES_ADVANCED, PROFILES_ADVANCED_LINE(profile.name, filament.name), { names: [profile.name, filament.name] });
  const key = `${filament.id}/${profile.id}`;
  if (!shownOf.has(key)) shownOf.set(key, { tab: 'print', section: null });
  const shown = shownOf.get(key);

  // Orca's values for the plate's printer type and nozzle
  const target = () => {
    const s = state().plate?.sliceFor;
    return s && typeof s.printer === 'string' ? s : DEFAULT_TARGET;
  };
  const valuesKey = () => {
    const t = table();
    return JSON.stringify([t && t.orca_version ? t.orca_version : null, filament.catalog_filament, target().printer, target().nozzle_flow]);
  };
  const filamentState = () => (filamentValues ? filamentValues.need(valuesKey()) : { status: 'none' });
  const answer = () => (filamentValues ? filamentValues.peek(valuesKey()) : null);
  function base(name, flow) {
    const found = entryOf(table(), name);
    if (!found) return undefined;
    if (found.kind === 'filament') return answerValue(answer(), name, flow ?? target().nozzle_flow) ?? undefined;
    const process = state().catalogEntries?.layers?.[target().printer]?.[draft.layers];
    const values = process ? state().settingsTable?.process_values?.[process] : null;
    return isObject(values) && typeof values[name] === 'string' ? values[name] : undefined;
  }
  const values = createProfileValues({ draft, table: table(), base });

  const sections = (kind) => sectionsOf(table(), kind === 'filament' ? 'filament_settings' : 'settings');
  const countIn = (test) => Object.keys(draft.values).filter((name) => { const f = entryOf(table(), name); return f && test(f.entry, f.kind); }).length;

  // The rows: the line under a changed value names Orca's value ("for both flows" on a per-flow row);
  // a typed figure past the table's bound is refused as typed, one that is not a figure with an
  // example; the temperature note under each nozzle temperature value outside the recommended range.
  function wasOf(setting) {
    let words;
    if (values.flows(setting)) {
      const [standard, highFlow] = FLOWS.map((f) => base(setting.name, f));
      words = standard === highFlow
        ? PROFILES_ORCA_VALUE_BOTH(formatValue(setting, standard))
        : PROFILES_ORCA_VALUE(valueWords(setting, { standard, high_flow: highFlow }));
    } else {
      words = PROFILES_ORCA_VALUE(formatValue(setting, base(setting.name)));
    }
    return { text: words, aria: PROFILES_RESET_TO(setting.label, words.replace(/^Orca's value /, '')) };
  }
  function refusalOf(setting, text, read) {
    const asTyped = typedRefusal(setting, text);
    if (asTyped) return asTyped;
    if (setting.kind === 'number' && !FIGURE.test(String(text ?? '').trim().replace(/%$/, ''))) {
      const sample = base(setting.name, 'standard') ?? base(setting.name) ?? String(setting.min ?? 0);
      return PROFILES_IS_A_NUMBER(settingName(setting), String(sample).replace(/%$/, ''));
    }
    return read.report ? `${read.report.message} ${read.report.remedy}` : '';
  }
  function notesOf(name, setting) {
    if (!TEMPERATURE_NOTED.includes(name)) return [];
    const out = [];
    for (const flow of values.flows(setting) ?? [undefined]) {
      const note = temperatureNote({
        entry: setting, value: values.value(name, flow), changed: values.isChanged(name, flow),
        profileOverrides: draft.values, answer: answer(), alias: filament.catalog_filament,
      });
      if (note && !out.some(([, text]) => text === note)) out.push(['temp-note', note]);
    }
    return out;
  }
  const rows = createSettingRows({
    doc: document,
    prefix: 'padv',
    source: {
      value: (name, flow) => values.value(name, flow),
      isChanged: (name, flow) => values.isChanged(name, flow),
      flows: (setting) => values.flows(setting),
      readOnly: (setting) => values.readOnly(setting),
      set(name, text, flow) {
        const read = values.set(name, text, flow);
        if (read.ok) changed(name);
        return read;
      },
      reset(name) { values.reset(name); changed(name); },
    },
    tip: (setting) => setting.explanation ?? '',
    refusal: refusalOf,
    was: wasOf,
    notes: notesOf,
    flowLabel: (flow) => FLOW_LABELS[flow],
    flowName: (setting, flow) => PROFILES_FLOW_FIELD(settingName(setting), flow),
  });

  // ---- drawing
  const ttl = el('div', 'cfg-adv-ttl', PROFILES_ADVANCED);
  // (the title and its line stand in the content below 480 px, where the band holds the way back)
  const line = el('div', 'cfg-adv-line', PROFILES_ADVANCED_LINE(profile.name, filament.name));
  const tabs = el('div', 'adv-tabs cfg-adv-tabs');
  tabs.setAttribute('role', 'tablist');
  const tabButtons = new Map();
  for (const [kind, label] of TABS) {
    const b = el('button', 'adv-tab', label);
    b.type = 'button';
    b.id = `padv-kind-${kind}`;
    b.setAttribute('role', 'tab');
    b.addEventListener('click', () => {
      if (shown.tab === kind) return;
      choose(kind, sections(kind)[0]?.section ?? null);
    });
    tabButtons.set(kind, b);
    tabs.append(b);
  }
  const based = el('p', 'adv-based');
  const column = el('div', 'adv-col cfg-adv-col');
  body.append(ttl, line, tabs, based, column);

  function choose(kind, section) {
    shown.tab = kind;
    shown.section = section;
    render();
    host.groups(groupsSpec());
  }

  function groupsSpec() {
    const items = [];
    for (const [kind, label] of TABS) {
      items.push({ heading: label });
      for (const s of sections(kind)) {
        items.push({ id: `${kind}:${s.section}`, label: s.section, count: countIn((e, k) => k === kind && e.section === s.section) });
      }
    }
    return {
      label: AREA_GROUPS,
      items,
      current: `${shown.tab}:${shown.section}`,
      choose: (id) => {
        const at = id.indexOf(':');
        choose(id.slice(0, at), id.slice(at + 1));
      },
    };
  }

  function refreshCounts() {
    for (const [kind, label] of TABS) {
      const b = tabButtons.get(kind);
      b.textContent = ADVANCED_TAB_COUNT(label, countIn((e, k) => k === kind));
      b.classList.toggle('on', kind === shown.tab);
      b.setAttribute('aria-selected', String(kind === shown.tab));
    }
  }

  function changed(name) {
    if (rows.has(name)) rows.refresh(name);
    refreshCounts();
    host.groups(groupsSpec());
    host.changed();
  }

  function render() {
    const list = sections(shown.tab);
    if (!list.some((s) => s.section === shown.section)) shown.section = list[0]?.section ?? null;
    refreshCounts();
    based.textContent = shown.tab === 'print' ? PROFILES_BASED_ON_PRINT : PROFILES_BASED_ON_FILAMENT(filament.catalog_filament);
    rows.clear();
    const parts = [];
    const top = el('div', 'adv-col-top');
    top.append(el('span', 'adv-col-name', shown.section ?? ''));
    parts.push(top);
    const status = shown.tab === 'filament' ? filamentState().status : 'ok';
    if (status === 'failed') {
      parts.push(message({ kind: 'error', what: SERVICE_WORDS.message, todo: SERVICE_WORDS.remedy }));
    } else if (status === 'asking') {
      parts.push(el('p', 'adv-based adv-reading', ADVANCED_FILAMENT_READING));
    } else {
      const chosen = list.find((s) => s.section === shown.section);
      for (const g of chosen ? chosen.groups : []) {
        const group = el('div', 'adv-grp open');
        const rowsBox = el('div', 'adv-rows');
        for (const setting of g.settings) rowsBox.append(rows.row(setting));
        group.append(el('div', 'adv-sub', g.group), rowsBox);
        parts.push(group);
      }
      // "Also set by" after the Filament tab's last section, read-only
      const also = shown.tab === 'filament' && chosen === list[list.length - 1] ? alsoSetBy({ filament_overrides: draft.values }, table()) : [];
      if (also.length) {
        const box = el('div', 'also-set');
        box.append(el('div', 'adv-sub', ADVANCED_ALSO_SET_BY(profile.name)));
        for (const { name, value } of also) {
          const row = el('div', 'adv-row');
          row.append(el('label', null, name), el('span', 'ctl', value));
          box.append(row);
        }
        parts.push(box);
      }
    }
    column.replaceChildren(...parts);
  }

  if (filamentValues) filamentValues.opening();
  const stopValues = filamentValues ? filamentValues.listen(() => { if (shown.tab === 'filament') render(); else rows.refreshAll(); }) : () => {};
  choose(shown.tab, shown.section);
  return {
    redraw() { render(); host.groups(groupsSpec()); },
    // (leaving the screen puts the area's sections back by itself)
    close() { stopValues(); },
  };
}
