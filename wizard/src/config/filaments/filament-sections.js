// A filament's section, one for each filament of the Onshape group (the editing design's "A
// filament's section"; the wider profile catalog's lost and no-longer-offered marks), unit 3W1.
//
// createFilamentSections(deps) gives a provider of sections (src/config/sections.js): {id:
// STAGE_3_SECTIONS.filaments, sections(read)}, read being the area's configuration as last read or
// null. Each section it makes: id filamentSectionId(<filament id>), label the filament's name as
// lists show it, the first (alphabetically) with heading "Filaments", first FILAMENT_SCREENS.section,
// and among its screens deps.profileScreens (3W3's, src/config/profiles/profile-screens.js), each
// drawn as draw(host, {filament: <filament id>, profile: <profile id>, …}).
//
// The section's own screen: its profiles' rows in the Profile menu's order (each opens the profile's
// screen), Add a profile (3W3's task), then "This filament": Name, and From PenguinSlicer's catalog,
// read-only, with the catalog filament's line, which follows the catalog entries the page reads
// (store.catalogEntries) while the screen is shown. One form: Save renames by one save of the
// configuration (host.context.configuration.save), Revert, and Remove this filament at the right,
// asking in place of the foot, off for the only filament. A section has no title of its own and no
// way back (rule 2); the unusable configuration's two lines at its top are the area's.
//
// deps (every factory of stage 3 is given the same; each takes what it needs):
//   api, store, clock, storage, panel   the page's own modules
//   pageLine(what, fields)              the page's lines (reports.pageLine)
//   saveFile(href, name)                the browser saves the answer to href (seams/download.js)
//   doc                                 the document (a file input's, a menu's)
//   printersList                        the printers list (printer.js), refresh() after a change
//   reloadConfiguration(options)        the page reads the configuration again; {ownSave: true}
//                                       after a save of the user's own, taken at once (opening.js)
//   profileScreens                      (for this factory only) 3W3's screens of a profile
import { el } from '../../panel/telling.js';
import { cleanTyped } from '../../panel/typed-names.js';
import {
  FILAMENTS_ADD_PROFILE, FILAMENTS_FROM_CATALOG, FILAMENTS_HEADING, FILAMENTS_NAME, FILAMENTS_ONLY, FILAMENTS_PROFILES,
  FILAMENTS_REMOVE, FILAMENTS_REMOVE_YES, FILAMENTS_THIS,
} from '../../sentences/filaments-sentences.js';
import { filamentOf, removeFilament, renameFilament } from '../differences.js';
import { rowLostLine } from '../profiles/profile-model.js';
import { FILAMENT_SCREENS, STAGE_3_SECTIONS, filamentSectionId } from '../sections.js';
import { isOnlyMe } from '../view.js';
import { groupScopeOf } from './catalog-search.js';
import {
  NAME_MAX, catalogLine, nameProblem, onlyFilament, profileRowLine, removeLine, removeQuestion, renameLine, shownName, sortedFilaments,
} from './filament-model.js';

function button(label, className, onClick) {
  const b = el('button', className, label);
  b.type = 'button';
  if (onClick) b.addEventListener('click', onClick);
  return b;
}

// A row that opens an item: its name, its line, an amber line when given, a chevron (the area's
// classes).
function openRow(name, line, onClick, amber = null) {
  const row = button(null, 'cfg-row cfg-open', onClick);
  const text = el('span', 'cfg-row-text');
  text.append(el('b', null, name), el('small', null, line));
  if (amber) text.append(el('small', 'amber', amber));
  row.append(text, el('span', 'cfg-chev', '›'));
  return row;
}

function field(label, control, after) {
  const f = el('div', 'cfg-fld');
  f.append(el('label', null, label), control, ...after);
  return f;
}

// The section's own screen, for the filament `filamentId`. Opened by Add a filament with
// params.added, the green message of each filament added, told once (the save's own message names
// one line; the params are the area's, kept for redrawing, so they are taken as they are told).
function drawFilament(host, filamentId, params, deps) {
  const { configuration, store = deps.store } = host.context;
  const read = configuration.current();
  const filament = read ? filamentOf(read.configuration, filamentId) : undefined;
  if (!filament) return null;
  if (params && Array.isArray(params.added) && params.added.length) {
    const added = params.added;
    delete params.added;
    host.tell({ kind: 'ok', text: added.join(' ') });
  }
  const sectionId = filamentSectionId(filamentId);
  const body = host.body();
  body.classList.add('cfg-filament');

  const parts = [el('div', 'cfg-grp', FILAMENTS_PROFILES)];
  for (const profile of Array.isArray(filament.profiles) ? filament.profiles : []) {
    // a profile holding a setting PenguinSlicer no longer has or takes says so in amber (unit 3W3)
    const lost = rowLostLine(profile, store ? store.get().settingsTable : null);
    const row = openRow(profile.name, profileRowLine(profile), () => host.open(sectionId, FILAMENT_SCREENS.profile, { filament: filamentId, profile: profile.id }), lost);
    row.dataset.profile = profile.id;
    parts.push(row);
  }
  parts.push(button(FILAMENTS_ADD_PROFILE, 'cfg-lk cfg-add', () => host.open(sectionId, FILAMENT_SCREENS.addProfile, { filament: filamentId })));
  parts.push(el('div', 'cfg-grp', FILAMENTS_THIS));

  let typed = filament.name;
  const bad = el('div', 'cfg-bad');
  const name = el('input', 'cfg-in');
  name.type = 'text';
  name.id = 'cfg-filament-name';
  name.value = typed;
  name.autocomplete = 'off';
  name.maxLength = NAME_MAX + 20;   // room for spaces trimmed; the refusal says the limit
  const problem = () => nameProblem(typed, read.configuration, filamentId);
  const showProblem = () => { bad.textContent = problem() ?? ''; };
  name.addEventListener('input', () => {
    // invisible and control characters dropped as typed, the box set again when it held one
    typed = cleanTyped(name.value);
    if (typed !== name.value) name.value = typed;
    showProblem();
    host.changed();
  });
  const nameLabel = el('label', null, FILAMENTS_NAME);
  nameLabel.htmlFor = 'cfg-filament-name';
  const nameField = el('div', 'cfg-fld');
  nameField.append(nameLabel, name, bad);
  parts.push(nameField);

  const lineOf = el('div', 'cfg-catalog-line');
  const drawLine = () => {
    const state = store ? store.get() : {};
    const now = configuration.current();
    const line = catalogLine(filament, state.catalogEntries ?? null, groupScopeOf(state, now ? now.configuration : read.configuration).highFlow);
    lineOf.replaceChildren(...(line ? [el('div', `cfg-note${line.kind === 'amber' ? ' amber' : ''}`, line.text)] : []));
  };
  drawLine();
  parts.push(field(FILAMENTS_FROM_CATALOG, el('div', 'cfg-in ro', filament.catalog_filament), [lineOf]));
  body.append(...parts);

  const remaining = () => sortedFilaments(configuration.current()?.configuration).filter((f) => f.id !== filamentId);
  host.form({
    name: shownName(filament),
    dirty: () => typed.trim() !== filament.name,
    valid: () => problem() === null,
    revert: () => { typed = filament.name; name.value = typed; showProblem(); host.changed(); },
    save: () => {
      const wanted = typed.trim();
      return configuration.save({
        apply: (differences, at) => renameFilament(differences, at.configuration, filamentId, wanted),
        // the old name as the read the save applies to has it (another user's rename at Save again)
        line: (at) => renameLine(filamentOf(at.configuration, filamentId) ?? filament, wanted),
        item: (c) => filamentOf(c, filamentId), itemName: shownName(filament), onItem: false,
      });
    },
    remove: {
      label: FILAMENTS_REMOVE,
      off: onlyFilament(read.configuration) ? FILAMENTS_ONLY : null,
      get confirm() {
        const now = configuration.current();
        return {
          question: removeQuestion(filament, now ? now.name : read.name, { onlyMe: store ? isOnlyMe(store.get()) : false }),
          yes: FILAMENTS_REMOVE_YES,
          onYes: () => {
            const next = remaining()[0];
            return configuration.save({
              apply: (differences, at) => removeFilament(differences, at.configuration, filamentId),
              line: removeLine(filament),
              item: (c) => filamentOf(c, filamentId), itemName: shownName(filament), onItem: false,
              then: { section: next ? filamentSectionId(next.id) : null, screen: null },
            });
          },
        };
      },
    },
  });

  const stop = store ? store.subscribe((state, before) => { if (state.catalogEntries !== before.catalogEntries) drawLine(); }) : () => {};
  return { close: stop };
}

export function createFilamentSections(deps = {}) {
  const profileScreens = deps.profileScreens ?? {};
  return {
    id: STAGE_3_SECTIONS.filaments,
    sections(read) {
      const filaments = sortedFilaments(read && read.configuration);
      return filaments.map((filament, index) => ({
        id: filamentSectionId(filament.id),
        label: shownName(filament),
        ...(index === 0 ? { heading: FILAMENTS_HEADING } : {}),
        first: FILAMENT_SCREENS.section,
        screens: {
          ...profileScreens,
          [FILAMENT_SCREENS.section]: (host, params) => drawFilament(host, filament.id, params, deps),
        },
      }));
    },
  };
}
