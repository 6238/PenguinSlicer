// A profile's screen, its advanced settings in the area, and Add a profile (profiles an Onshape group
// makes for itself, "A profile's screen and its advanced settings"; its details' "A profile's
// screen", "A profile's advanced settings" and "Add a profile"; the mockup's profile, profile-adv and
// add-profile screens), unit 3W3. The rules are profile-model.js's; a profile's advanced settings are
// drawn by profile-advanced.js with advanced settings' own rows and controls (src/panel/setting-rows.js).
//
// createProfileScreens(deps) gives the screens a filament's section holds beside its own (3W1's
// filament-sections.js puts them among its screens): {[FILAMENT_SCREENS.profile]: draw,
// [FILAMENT_SCREENS.addProfile]: draw, [FILAMENT_SCREENS.profileAdvanced]: draw}, each
// draw(host, {filament, profile?}) with the configuration's ids. deps as
// src/config/filaments/filament-sections.js says (this module takes api, store and doc).
//
// A profile's screen and its advanced settings are one form: the draft (profile-model.js's draftOf)
// is kept here while the user moves between the two, and dropped when the user leaves both. The
// move from the profile's screen to its advanced settings passes the area's guard with the form
// reporting no changes for that one move, and the advanced settings' back button asks the area to
// keep the form (`host.back(label, open, {keep: true})`, which calls open({kept: true}) without the
// guard); an area that asks first calls open() with nothing once the user left without saving, and
// the draft is then dropped, as its question said.
import { createFilamentValues } from '../../panel/advanced-settings.js';
import { el } from '../../panel/telling.js';
import { ADVANCED_ALSO_SET_BY } from '../../sentences/advanced-sentences.js';
import {
  PROFILES_ADD, PROFILES_ADD_BUTTON, PROFILES_ADD_LINE, PROFILES_CHANGES, PROFILES_DROP, PROFILES_EDIT_ADVANCED, PROFILES_KEEP,
  PROFILES_LAYERS, PROFILES_NAME, PROFILES_NOTHING_YET, PROFILES_OF, PROFILES_ONLY, PROFILES_PURPOSE, PROFILES_REMOVE,
  PROFILES_REMOVE_YES, PROFILES_START_FROM, PROFILES_STARTS_WITH,
} from '../../sentences/profiles-sentences.js';
import { LAYERS_WORDS } from '../../sentences/profile-words-sentences.js';
import { contextOf } from '../../plate-target.js';
import { addProfile, changeProfile, filamentOf, newItemId, profileOf, removeProfile } from '../differences.js';
import { groupScopeOf } from '../filaments/catalog-search.js';
import { catalogLine, shownName } from '../filaments/filament-model.js';
import { FILAMENT_SCREENS, filamentSectionId } from '../sections.js';
import {
  LAYERS, NAME_MAX, PURPOSE_MAX, addLine, changeList, changeOf, cleanTyped, draftDirty, draftOf, exampleLine, exampleTarget,
  nameProblem, newProfileEntry, purposeProblem, removeLine, removeQuestion, saveLine,
} from './profile-model.js';
import { drawProfileAdvanced } from './profile-advanced.js';

const ENTRIES_PATH = '/api/catalog/entries';
const list = (v) => (Array.isArray(v) ? v : []);

function button(label, className, onClick) {
  const b = el('button', className, label);
  b.type = 'button';
  if (onClick) b.addEventListener('click', onClick);
  return b;
}

// A labelled text box of the area, its refusal under it.
function textField(id, label, value, max) {
  const box = el('div', 'cfg-fld');
  const l = el('label', null, label);
  l.htmlFor = id;
  const input = el('input', 'cfg-in');
  input.type = 'text';
  input.id = id;
  input.value = value;
  input.autocomplete = 'off';
  input.maxLength = max + 20;   // room for spaces trimmed; the refusal says the limit
  const bad = el('div', 'cfg-bad');
  box.append(l, input, bad);
  return { box, input, bad };
}

function selectField(id, label, options, value) {
  const box = el('div', 'cfg-fld');
  const l = el('label', null, label);
  l.htmlFor = id;
  const select = el('select', 'cfg-in');
  select.id = id;
  for (const [v, text] of options) {
    const option = el('option', null, text);
    option.value = v;
    select.append(option);
  }
  select.value = value;
  box.append(l, select);
  return { box, select };
}

// What one typed into a text box: without control characters, the box set again when it held one.
function typedIn(input) {
  const clean = cleanTyped(input.value);
  if (clean !== input.value) input.value = clean;
  return clean;
}

export function createProfileScreens(deps = {}) {
  const { api = null } = deps;
  const drafts = new Map();          // keyOf: the form's draft, across its two screens
  let crossing = false;              // a move between a profile's screen and its advanced settings
  const examples = new Map();        // Orca's printer profile: the row of the table of layers, or 'asking' / 'failed'

  // The catalog filament's filament profile for a profile's advanced settings: advanced settings' own
  // loader (one attempt, kept by key for the page's life), asked for the key the screen gives.
  let valuesKey = null;
  let onValues = () => {};
  const loader = api ? createFilamentValues({ api, settings: { filamentKey: () => valuesKey, setFilamentValues() {} }, onChange: () => onValues() }) : null;
  const filamentValues = loader ? {
    need(key) { valuesKey = key; return loader.need(); },
    peek(key) { valuesKey = key; return loader.peek(); },
    opening() { loader.opening(); },
    listen(fn) { onValues = fn; return () => { if (onValues === fn) onValues = () => {}; }; },
  } : null;

  // the state as the configuration a screen is of sees it (../view.js), and its table of settings
  function seenBy(host) {
    const { store = deps.store ?? null } = host.context;
    const state = () => (store ? store.get() : {});
    return { store, state, table: () => state().settingsTable ?? null };
  }
  // (two configurations hold the built-in default's filaments and profiles under the same ids)
  const keyOf = (host, fid, pid) => `${seenBy(host).state().group}/${fid}/${pid}`;
  function cross(host, move) {
    crossing = true;
    try { move(); } finally { crossing = false; }
    host.changed();                  // the foot as it is once the move is over
  }

  // The profile a screen is for in the area's read, with its filament, or null.
  function found(host, params) {
    const read = host.context.configuration.current();
    const filament = read ? filamentOf(read.configuration, params.filament) : undefined;
    const profile = filament ? profileOf(read.configuration, params.filament, params.profile) : undefined;
    return profile ? { read, filament, profile } : null;
  }

  function draftFor(key, profile) {
    if (!drafts.has(key)) drafts.set(key, draftOf(profile));
    return drafts.get(key);
  }

  // The row of the table of layers for a printer type and nozzle: from the catalog entries the page
  // holds, else asked once for the page's life (one attempt, quiet: no example line on a failure).
  function layersRow(entries, target, alias, onAnswer) {
    const held = entries?.layers?.[target.printer];
    if (held) return held;
    const kept = examples.get(target.printer);
    if (kept && typeof kept === 'object') return kept;
    if (kept || !api) return null;
    examples.set(target.printer, 'asking');
    Promise.resolve(api.post(ENTRIES_PATH, { json: { printers: [{ printer: target.printer, nozzle_flow: target.nozzle_flow }], filaments: [alias] }, single: true }))
      .then((answer) => {
        const row = answer && answer.ok && answer.body && answer.body.layers ? answer.body.layers[target.printer] : null;
        examples.set(target.printer, row && typeof row === 'object' ? row : 'failed');
        if (row) onAnswer();
      }, () => { examples.set(target.printer, 'failed'); });
    return null;
  }

  // The form of a profile's screen and of its advanced settings: one draft, one Save.
  function formOf(host, { filament, profile }, draft, { remove, redraw }) {
    const configuration = host.context.configuration;
    const { table } = seenBy(host);
    const fid = filament.id;
    const pid = profile.id;
    const sectionId = filamentSectionId(fid);
    const itemName = `${profile.name} of ${filament.name}`;
    const spec = {
      name: itemName,
      dirty: () => !crossing && draftDirty(draft, profile),
      valid: () => nameProblem(draft.name, filament, pid) === null && purposeProblem(draft.purpose) === null,
      revert: () => { Object.assign(draft, draftOf(profile)); redraw(); host.changed(); },
      save: () => {
        const change = changeOf(draft, profile, table());
        return configuration.save({
          apply: (differences, at) => changeProfile(differences, at.configuration, fid, pid, change),
          // the line as the read the save applies to has the profile (another user's change at Save again)
          line: (at) => saveLine(draft, profileOf(at.configuration, fid, pid) ?? profile, filamentOf(at.configuration, fid) ?? filament)
            ?? saveLine(draft, profile, filament),
          item: (c) => profileOf(c, fid, pid), itemName, onItem: true,
        });
      },
    };
    if (remove) {
      const only = list(filament.profiles).length <= 1;
      spec.remove = {
        label: PROFILES_REMOVE,
        off: only ? PROFILES_ONLY(filament.name) : null,
        confirm: only ? null : {
          question: removeQuestion(filament, profile),
          yes: PROFILES_REMOVE_YES,
          onYes: () => configuration.save({
            apply: (differences, at) => removeProfile(differences, at.configuration, fid, pid),
            line: removeLine(profile, filament),
            item: (c) => profileOf(c, fid, pid), itemName, onItem: true,
            then: { section: sectionId, screen: null },
          }),
        },
      };
    }
    return spec;
  }

  // ---- a profile's screen
  function drawProfile(host, params) {
    const at = found(host, params);
    if (!at) return null;
    const { filament, profile } = at;
    const fid = filament.id;
    const sectionId = filamentSectionId(fid);
    const { store, state, table } = seenBy(host);
    const key = keyOf(host, fid, profile.id);
    const draft = draftFor(key, profile);
    const body = host.body();
    body.classList.add('cfg-profile');
    host.title(profile.name, PROFILES_OF(filament.name), { names: [filament.name] });
    host.back(shownName(filament), () => host.open(sectionId, FILAMENT_SCREENS.section));

    // the profile's catalog filament lost or no longer offered, as the filament's section says it,
    // following the catalog entries the page reads while the screen is shown
    const catalog = el('div', 'cfg-catalog-line');
    const drawCatalog = () => {
      const now = host.context.configuration.current();
      const line = catalogLine(filament, state().catalogEntries ?? null, groupScopeOf(state(), now ? now.configuration : null).highFlow);
      catalog.replaceChildren(...(line ? [el('p', `cfg-note${line.kind === 'amber' ? ' amber' : ''}`, line.text)] : []));
    };
    drawCatalog();
    const name = textField('cfg-profile-name', PROFILES_NAME, draft.name, NAME_MAX);
    const purpose = textField('cfg-profile-purpose', PROFILES_PURPOSE, draft.purpose, PURPOSE_MAX);
    const layers = selectField('cfg-profile-layers', PROFILES_LAYERS, LAYERS.map((w) => [w, LAYERS_WORDS[w]]), draft.layers);
    const changes = el('div', 'cfg-profile-changes');
    const example = el('p', 'cfg-note cfg-example');
    const also = el('div', 'cfg-profile-also');
    const showProblems = () => {
      name.bad.textContent = nameProblem(draft.name, filament, profile.id) ?? '';
      purpose.bad.textContent = purposeProblem(draft.purpose) ?? '';
    };

    function drawChanges() {
      const { listed, marks, also: alsoSet } = changeList(draft, profile, table());
      const parts = [el('div', 'cfg-grp', PROFILES_CHANGES)];
      if (listed.length) {
        const ul = el('ul', 'cfg-changes');
        for (const text of listed) ul.append(el('li', null, text));
        parts.push(ul);
      } else if (!marks.length) {
        parts.push(el('p', 'cfg-note', PROFILES_NOTHING_YET(filament.catalog_filament)));
      }
      for (const mark of marks) {
        const box = el('div', 'cfg-lost');
        box.dataset.setting = mark.name;
        const toggle = button(mark.dropped ? PROFILES_KEEP : PROFILES_DROP, 'cfg-lk cfg-txtlk', () => {
          draft.drop = mark.dropped ? draft.drop.filter((n) => n !== mark.name) : [...draft.drop, mark.name];
          drawChanges();
          host.changed();
        });
        box.append(el('span', null, mark.text), document.createTextNode(' '), toggle);
        parts.push(box);
      }
      changes.replaceChildren(...parts);
      also.replaceChildren();
      if (alsoSet.length) {
        const box = el('div', 'cfg-fld');
        box.append(el('label', null, ADVANCED_ALSO_SET_BY(profile.name)), el('div', 'cfg-in ro', alsoSet.map((a) => `${a.name} ${a.value}`).join(' · ')));
        also.append(box);
      }
    }

    function drawExample() {
      const ctx = contextOf(state());
      const target = exampleTarget({ printers: ctx.printers, catalogPrinters: ctx.catalogPrinters });
      const row = layersRow(state().catalogEntries, target, filament.catalog_filament, () => { if (drafts.get(key) === draft) drawExample(); });
      const text = exampleLine(target, draft.name.trim() || profile.name, row ? row[draft.layers] ?? null : null);
      example.textContent = text ?? '';
      example.hidden = !text;
    }

    function fill() {
      name.input.value = draft.name;
      purpose.input.value = draft.purpose;
      layers.select.value = draft.layers;
      showProblems();
      drawChanges();
      drawExample();
    }

    name.input.addEventListener('input', () => { draft.name = typedIn(name.input); showProblems(); drawExample(); host.changed(); });
    purpose.input.addEventListener('input', () => { draft.purpose = typedIn(purpose.input); showProblems(); host.changed(); });
    layers.select.addEventListener('change', () => { draft.layers = layers.select.value; drawExample(); host.changed(); });
    const edit = button(PROFILES_EDIT_ADVANCED, 'cfg-b', () => cross(host, () => host.open(sectionId, FILAMENT_SCREENS.profileAdvanced, { filament: fid, profile: profile.id })));
    edit.id = 'cfg-profile-advanced';
    const entry = el('div', 'cfg-adv-entry');
    entry.append(edit);
    body.append(catalog, name.box, purpose.box, layers.box, changes, entry, example, also);
    fill();
    host.form(formOf(host, at, draft, { remove: true, redraw: fill }));
    const stop = store ? store.subscribe((now, before) => { if (now.catalogEntries !== before.catalogEntries) drawCatalog(); }) : () => {};
    return { close() { stop(); if (!crossing) drafts.delete(key); } };
  }

  // ---- a profile's advanced settings
  function drawAdvanced(host, params) {
    const at = found(host, params);
    if (!at) return null;
    const { filament, profile } = at;
    const fid = filament.id;
    const { state, table } = seenBy(host);
    const key = keyOf(host, fid, profile.id);
    const draft = draftFor(key, profile);
    const toProfile = { filament: fid, profile: profile.id };
    host.back(profile.name, (how) => {
      // asked first and left without saving: the draft goes, as the question said
      if (!(how && how.kept)) drafts.delete(key);
      cross(host, () => host.open(filamentSectionId(fid), FILAMENT_SCREENS.profile, toProfile));
    }, { keep: true });
    const drawn = drawProfileAdvanced(host, { ...at, draft, table, state, filamentValues, doc: deps.doc ?? null });
    host.form(formOf(host, at, draft, { remove: false, redraw: drawn.redraw }));
    return { close() { drawn.close(); if (!crossing) drafts.delete(key); } };
  }

  // ---- Add a profile, a task of the filament's section
  function drawAddProfile(host, params) {
    const configuration = host.context.configuration;
    const read = configuration.current();
    const filament = read ? filamentOf(read.configuration, params.filament) : undefined;
    if (!filament) return null;
    const fid = filament.id;
    const sectionId = filamentSectionId(fid);
    const profiles = list(filament.profiles);
    host.title(PROFILES_ADD, PROFILES_ADD_LINE(filament.name), { names: [filament.name] });
    host.back(shownName(filament), () => host.open(sectionId, FILAMENT_SCREENS.section));
    const body = host.body();
    body.classList.add('cfg-profile');
    const typed = { name: '', purpose: '', from: profiles[0]?.id ?? null };
    const name = textField('cfg-add-profile-name', PROFILES_NAME, '', NAME_MAX);
    const purpose = textField('cfg-add-profile-purpose', PROFILES_PURPOSE, '', PURPOSE_MAX);
    const from = selectField('cfg-add-profile-from', PROFILES_START_FROM, profiles.map((p) => [p.id, p.name]), typed.from);
    const note = el('div', 'cfg-note');
    from.box.append(note);
    const start = () => profiles.find((p) => p.id === typed.from) ?? profiles[0];
    const problem = () => (typed.name.trim() ? nameProblem(typed.name, filament, null) : null);
    const update = () => {
      name.bad.textContent = problem() ?? '';
      note.textContent = start() ? PROFILES_STARTS_WITH(start().name) : '';
      host.changed();
    };
    name.input.addEventListener('input', () => { typed.name = typedIn(name.input); update(); });
    purpose.input.addEventListener('input', () => { typed.purpose = typedIn(purpose.input); update(); });
    from.select.addEventListener('change', () => { typed.from = from.select.value; update(); });
    body.append(name.box, purpose.box, from.box);
    host.form({
      task: PROFILES_ADD,
      button: PROFILES_ADD_BUTTON,
      dirty: () => Boolean(typed.name.trim() || typed.purpose.trim()),
      valid: () => Boolean(start()) && nameProblem(typed.name, filament, null) === null && purposeProblem(typed.purpose) === null,
      revert: () => {},
      save: () => {
        // one id for the press, so that Save again adds the same profile
        const id = newItemId();
        const wanted = { name: typed.name.trim(), purpose: typed.purpose.trim(), from: typed.from };
        return configuration.save({
          apply: (differences, now) => {
            const f = filamentOf(now.configuration, fid);
            const base = profileOf(now.configuration, fid, wanted.from) ?? list(f && f.profiles)[0] ?? {};
            return addProfile(differences, now.configuration, fid, newProfileEntry({ id, name: wanted.name, purpose: wanted.purpose, from: base }));
          },
          line: addLine(wanted.name, filament),
          item: (c) => filamentOf(c, fid), itemName: shownName(filament), onItem: false,
          then: { section: sectionId, screen: FILAMENT_SCREENS.profile, params: { filament: fid, profile: id } },
        });
      },
    });
    update();
    return null;
  }

  return {
    [FILAMENT_SCREENS.profile]: drawProfile,
    [FILAMENT_SCREENS.addProfile]: drawAddProfile,
    [FILAMENT_SCREENS.profileAdvanced]: drawAdvanced,
  };
}
