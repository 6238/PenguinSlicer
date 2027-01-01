// The configuration area (editing an Onshape group's configuration: the design's "The configuration
// button" and "The configuration area", its details' "The configuration button and the area"; what
// it shows, docs/plans/2027-01-01-printer-choice-plan.md, "The configuration screen"): the
// view over the panel that the gear opens, drawn into the markup of index.html (#config, from the
// mockup's), with the six rules of the approved navigation:
//   1. one band with Close at its right end: "Configuration · <name>", or, for a user with several
//      configurations, "Configuration" and a menu of them;
//   2. the sections of the registry (sections.js) as one list from 480 px and as the band's menu
//      below 480 px (container queries in css/config.css), scrolling within their place;
//      (a provider's sections, one for each filament, made from the configuration as last read;
//      a section no longer listed opens the first section in its place);
//   3. on an item or a task, a button naming where it goes back to, before the title; nothing
//      deeper but a profile's advanced settings, whose own groups stand in the list's place and
//      in the band's menu while it is shown (host.groups, sections.js);
//   4. the line under an item's title;
//   5. one form with one foot (form.js), a confirmation asked in place of the foot;
//   6. nothing opens below an item: a nozzle is added as a new row of the printer's list, and the
//      access code or the IP address is changed in its own field, each inside the item's form and
//      saved by its Save (navigation-concept-a.html's sixth rule).
// Every way off a form (the back button, a section, Close, the gear, the menu of configurations, a
// screen's own host.open) goes through one guard, which asks at the top of the form when it has
// changes not saved.
//
// What the user did last wins over an answer that arrives late. A screen left while its save is being
// answered is kept, with what was typed in it (`away`), and the user stays where they went: once
// saved, its green message waits in the section it belongs to; refused, the refusal shows where the
// user is, and going back to that section shows the screen as it was left, with its message. Closing
// the area goes back to such a screen first and asks.
//
// Close closes the area at once, whatever is still being answered. A screen whose save has no answer
// yet is kept beyond the closing, with the read it was made on (`left`), for the configuration it
// was made in: saved, it is dropped; refused, the panel's notification says so, with a button back
// to the screen as it was left. That configuration shown again shows it too. Choosing another
// configuration in the menu keeps such a screen the same way.
//
// The configuration shown is known to the area alone: the store's `group` is the one in use, that of
// the chosen printer, and a change of it neither closes the area nor changes what it shows. Each
// opening has one configuration and a view of it (view.js), which its screens read and write through;
// the area reads that configuration (saving.js) and, while it is not the one in use, its catalog
// entries itself. Its state lives in the page's memory only. It keeps three fields in
// the store: `configOpen` while it is open, `configDirty` while a form has changes not saved or a
// save has no answer yet, which reloading for a new version waits on (reloading.js), and `configScreen`, the screen it
// draws, which the help overlay's choice of help text reads (help/screen-help-choice.js). Closing it reads the page's
// configuration again (panel.reloadConfiguration), as a save of the configuration in use does, so the
// page takes the new configuration at once.
//
// createConfigArea({root, registry, store, api, clock, storage, panel, extend, newSaveId}):
//   open(section?, screen?, {configuration, ...params}?)
//                                     opens the area (on a section's screen when named; else on the
//                                     first section, Printers) on `configuration`; left out, on the
//                                     one in use, or on Only me for a user with no printer in any;
//                                     open already, it stays on the one shown unless one is named. A
//                                     section the user chooses before the configuration is read stays
//   close()                           closes it, through the form's guard
//   isOpen()                          whether it is open
//   notSaved()                        the sentence about a form kept beyond the closing for the
//                                     configuration in use, or null
// `extend` maps a section's id to a function that adds to it ({printers: withForDownload}).
import { DEFAULT_TARGET, entriesProblem, entriesRequest } from '../configuration.js';
import { configurationName, severalConfigurations } from '../configurations.js';
import { el, message } from '../panel/telling.js';
import { YOUR_GROUP } from '../printer-sentences.js';
import { NAMED, TRY_AGAIN } from '../sentences.js';
import {
  AREA_BACK_TO, AREA_CAPTION, AREA_CONFIGURATION, AREA_CONFIGURATION_NAMED, AREA_CONFIGURATIONS, AREA_GROUPS, AREA_GROUPS_NAMED, AREA_SECTIONS,
  CONFLICT_NOT_SAVED, FORM_CANCEL, FORM_REVERT, GEAR_TIP, LEAVE_FORM, LEAVE_TASK, SAVE_AGAIN, UNUSABLE_TODO, UNUSABLE_WHAT,
} from '../sentences/config-sentences.js';
import { withForDownload } from './for-download.js';
import { footOf, questionOf } from './form.js';
import { createConfigSaving, makeSaveId } from './saving.js';
import { createConfigurationView } from './view.js';

// What the area covers, which the keyboard cannot reach while it is open (as advanced settings).
const COVERED = ['#wiz-header', '#wiz-body', '#wiz-nav'];
const ENTRIES_PATH = '/api/catalog/entries';

// The line under a title as parts [{text, name}], each of `names` found in turn after the one before
// (a name not found is left in the text): "Profile of PETG" with ['PETG'] is "Profile of " and the
// name PETG.
export function kindParts(line, names = []) {
  const parts = [];
  let rest = String(line ?? '');
  for (const name of names) {
    const at = typeof name === 'string' && name ? rest.indexOf(name) : -1;
    if (at < 0) continue;
    if (at > 0) parts.push({ text: rest.slice(0, at), name: false });
    parts.push({ text: name, name: true });
    rest = rest.slice(at + name.length);
  }
  if (rest) parts.push({ text: rest, name: false });
  return parts;
}

export function createConfigArea({ root, registry, store, api, clock, storage, panel, extend = { printers: withForDownload }, newSaveId = makeSaveId }) {
  const $ = (selector) => (root ? root.querySelector(selector) : null);
  const view = $('#config');
  const gear = $('#config-open');
  if (!view) return { open() {}, close() {}, isOpen: () => false, notSaved: () => null };
  const doc = view.ownerDocument;
  const band = $('#cfg-band');
  const caption = view.querySelector('.cfg-cap');
  const line = $('#cfg-line');
  const menu = $('#cfg-menu');
  const nav = $('#cfg-nav');
  const head = $('#cfg-head');
  const scroller = $('#cfg-body');
  const saving = createConfigSaving({ api, clock, newSaveId });

  // ---- the area's state, in the page's memory only
  let shown = false;
  let session = null;           // this opening, {group, read, away, view}: the id of the configuration
                                // shown, the read its saves are based on, the screens left while a
                                // save of theirs was being answered, and its view (view.js)
  const left = new Map();       // configuration → the opening left while a save of it was being answered
  let lastShown = null;         // the configuration shown last
  let read = null;              // the configuration shown as last read (saving.js)
  let readFault = null;         // the report of a read that failed
  let tryRead = null;           // reads it again, for the failure's Try again
  let page = newPage(null);     // the screen shown
  let leaving = null;           // what to do once the question about changes not saved is answered
  let menuOpen = false;         // the menu of sections
  let choosing = false;         // the menu of configurations
  let steps = 0;              // counts the user's moves, so that a late answer sees one made since
  let told = 0;                 // counts the refusals told outside the area, for their notifications' keys

  // A screen's own state. An `arrived` page is only a place to go to with its green message.
  function newPage(at) {
    return {
      at,                       // {section, screen, params}
      opened: session,          // the opening it was drawn in
      left: false,              // the user has left it, and it is kept
      refusal: null,            // its last refusal, {kind, what, todo}
      notice: null,             // the key of the notification that told it
      handle: null,             // what the screen's draw returned
      content: el('div', 'cfg-content'),
      title: null,
      kindLine: null,
      kindNames: [],            // the names in kindLine set apart (host.title's {names})
      back: null,               // {label, open}
      form: null,
      confirmation: null,
      groups: null,             // its own groups in the list's place (host.groups), or null
      flash: null,              // {kind, text}: a message at the top (green after a save)
      outcome: null,            // a save's amber or red message, above the foot
      lastSave: null,           // the save Save again makes again
      busy: false,              // its form is being saved
      waiting: 0,               // the saves and confirmations of it being answered
      done: false,              // saved, or gone: nothing of it is kept
      keep: false,              // it shows something of its own to keep (configuration.hold)
      touched: false,           // the user has clicked or typed in it since it was drawn
      arrived: false,
    };
  }
  const closeHandle = (p) => {
    const { handle } = p;
    p.handle = null;
    if (handle && typeof handle.close === 'function') handle.close();
  };
  const unsaved = (p) => Boolean(p.form && !p.busy && p.form.dirty());
  // whether the opening `p` was drawn in is the one shown
  const inArea = (p) => shown && p.opened === session;
  const everyPage = () => [...(shown ? [page, ...session.away] : []), ...[...left.values()].flatMap((s) => s.away)];

  // ---- the column the screen draws in: the question, the top messages, the line, the screen's
  // own content, the save's message and the foot
  const ask = el('div', 'cfg-ask-place');
  const top = el('div', 'cfg-top');
  const kind = el('div', 'cfg-kind');
  let placed = page.content;
  const said = el('div', 'cfg-said');
  const foot = el('div', 'cfg-foot-place');
  const column = el('div', 'cfg-col');
  column.append(ask, top, kind, placed, said, foot);
  // (heard on the way down: a click that opens another screen touches the one it was made in)
  for (const type of ['click', 'input', 'change', 'focusin']) column.addEventListener(type, () => { page.touched = true; }, true);

  // the sections as the registry makes them for the configuration as last read (a provider's, one
  // for each filament, follow it)
  const listed = () => registry.sections(read);
  const sectionOf = (id) => {
    const section = registry.section(id, read);
    if (!section) return null;
    return extend[id] ? extend[id](section) : section;
  };
  // the name of the configuration of an opening
  function nameIn(opened) {
    const state = store.get();
    return configurationName(state.configurations, opened.group) || (opened.read && opened.read.name)
      || (opened.group === state.group && state.configName) || YOUR_GROUP;
  }
  const nameOf = () => nameIn(session);
  const button = (label, className, onClick) => {
    const b = el('button', className, label);
    b.type = 'button';
    if (onClick) b.addEventListener('click', onClick);
    return b;
  };

  // the menu of configurations, in the band's caption
  const confName = el('span', 'cfg-conf-name');
  const confButton = button(null, 'cfg-conf-btn', (event) => {
    event.stopPropagation();
    const was = choosing;
    closeMenus();
    choosing = !was;
    drawConfigurations();
  });
  confButton.id = 'cfg-conf-btn';
  confButton.setAttribute('aria-haspopup', 'menu');
  confButton.setAttribute('aria-controls', 'cfg-conf-menu');
  confButton.append(confName, el('span', 'cfg-caret'));
  const confLabel = el('span', 'cfg-conf-label', AREA_CONFIGURATION);
  const confMenu = el('div', 'cfg-conf-menu');
  confMenu.id = 'cfg-conf-menu';
  confMenu.hidden = true;
  confMenu.setAttribute('aria-label', AREA_CONFIGURATIONS);
  band.append(confMenu);

  function closeMenus() {
    menuOpen = false;
    choosing = false;
    drawMenu();
    drawConfigurations();
  }

  function setFlags() {
    const dirty = everyPage().some((p) => unsaved(p) || p.busy || p.waiting > 0);
    const state = store.get();
    const screen = screenShown();
    const before = state.configScreen ?? null;
    const sameScreen = screen === before || (screen && before && screen.section === before.section && screen.screen === before.screen);
    if (Boolean(state.configOpen) !== shown || Boolean(state.configDirty) !== dirty || !sameScreen) {
      store.set({ configOpen: shown, configDirty: dirty, configScreen: screen });
    }
  }

  // The screen drawn, {section, screen}, which the store keeps as `configScreen` for the help
  // overlay's choice of help text (help/screen-help-choice.js); before the configuration is read,
  // the screen the area opens on. null while the area is closed.
  function screenShown() {
    if (!shown || !page.at) return null;
    const screen = page.at.screen ?? sectionOf(page.at.section)?.first ?? null;
    return screen ? { section: page.at.section, screen } : null;
  }

  // ---- the guard on every way off a form
  function guarded(then) {
    steps += 1;
    closeMenus();
    if (unsaved(page)) {
      leaving = then;
      drawAsk();
      scroller.scrollTop = 0;
      return;
    }
    then();
  }

  // Leaving the configuration shown, for `then`: closing the area, or showing another. A screen kept
  // with changes not saved is shown again first, to be asked about.
  function leavingArea(then = closeNow) {
    guarded(() => {
      const kept = session.away.find(unsaved);
      if (!kept) { then(); return; }
      bring(kept);
      leavingArea(then);
    });
  }

  function drawAsk() {
    ask.replaceChildren();
    if (!leaving || !page.form) return;
    const then = leaving;
    const q = questionOf(page.form, page.title ?? (page.at ? sectionOf(page.at.section)?.label : ''));
    const box = el('div', 'cfg-ask');
    box.setAttribute('role', 'alert');
    box.append(el('b', null, q.text));
    const acts = el('div', 'cfg-foot');
    for (const action of q.actions) {
      const b = button(action.label, `cfg-b${action.primary ? ' pri' : ''}`, async () => {
        leaving = null;
        drawAsk();
        if (action.id === 'keep') return;
        if (action.id === 'leave') { page.form = null; page.done = true; setFlags(); then(); return; }
        const step = steps;
        if (await pressSave() && step === steps) then();
      });
      b.dataset.ask = action.id;
      b.disabled = !action.on;
      acts.append(b);
    }
    box.append(acts);
    ask.append(box);
  }

  // ---- the band, the list and the menu of sections, the head
  function sectionButtons(into, prefix) {
    if (page.groups) { groupButtons(into, prefix); return; }
    for (const section of listed()) {
      if (section.apart) into.append(el('div', `${prefix}-sep`));
      if (section.heading) into.append(el('div', `${prefix}-lab`, section.heading));
      const on = page.at && page.at.section === section.id;
      const b = button(section.label, `${prefix}-it${section.add ? ' add' : ''}${on ? ' on' : ''}`, (event) => {
        event.stopPropagation();
        if (on && page.at.screen === sectionOf(section.id).first) { closeMenus(); return; }
        guarded(() => go(section.id, null, {}));
      });
      b.dataset.section = section.id;
      if (on) b.setAttribute('aria-current', page.at.screen === sectionOf(section.id).first ? 'page' : 'true');
      into.append(b);
    }
  }

  // a screen's own groups in the list's place (host.groups): a heading, or an item with its count
  function groupButtons(into, prefix) {
    for (const item of page.groups.items) {
      if (item.heading) { into.append(el('div', `${prefix}-lab`, item.heading)); continue; }
      const on = item.id === page.groups.current;
      const b = button(null, `${prefix}-it grp${on ? ' on' : ''}`, (event) => {
        event.stopPropagation();
        closeMenus();
        page.groups.choose(item.id);
        scroller.scrollTop = 0;
      });
      b.append(el('span', 'cfg-it-name', item.label));
      if (item.count) b.append(el('span', 'cfg-n', String(item.count)));
      b.dataset.group = item.id;
      if (on) b.setAttribute('aria-current', 'true');
      into.append(b);
    }
  }
  const currentGroup = () => (page.groups ? page.groups.items.find((item) => !item.heading && item.id === page.groups.current) ?? null : null);

  function backButton() {
    const b = button(`‹ ${page.back.label}`, 'cfg-b cfg-back', () => page.back.open());
    b.setAttribute('aria-label', AREA_BACK_TO(page.back.label));
    return b;
  }

  // the configuration shown: a menu for a user with several, plain text for one
  function drawCaption() {
    const name = nameOf();
    const several = severalConfigurations(store.get().configurations);
    caption.classList.toggle('several', several);
    if (!several) {
      choosing = false;
      const plain = el('span', null, AREA_CAPTION(name));
      plain.title = AREA_CAPTION(name);
      caption.replaceChildren(plain);
      return;
    }
    confName.textContent = name;
    confButton.title = name;
    confButton.setAttribute('aria-label', AREA_CONFIGURATION_NAMED(name));
    // (left in place, where it may have the focus)
    if (!caption.contains(confButton)) caption.replaceChildren(confLabel, confButton);
  }

  function drawConfigurations() {
    const { configurations } = store.get();
    confMenu.hidden = !choosing;
    confButton.setAttribute('aria-expanded', String(choosing));
    confMenu.replaceChildren(...(choosing ? configurations.map(({ id, name }) => {
      const on = id === session.group;
      const b = button(name, `cfg-mn-it${on ? ' on' : ''}`, (event) => {
        event.stopPropagation();
        if (on) { closeMenus(); confButton.focus(); } else choose(id);
      });
      b.dataset.configuration = id;
      if (on) b.setAttribute('aria-current', 'true');
      return b;
    }) : []));
    if (choosing) {
      // under its button, within the band's width
      const left = confButton.offsetLeft;
      confMenu.style.left = `${left}px`;
      confMenu.style.top = `${confButton.offsetTop + confButton.offsetHeight + 4}px`;
      confMenu.style.maxWidth = `calc(100% - ${left + 16}px)`;
    }
  }

  function openMenu(event) {
    event.stopPropagation();
    const was = menuOpen;
    closeMenus();
    menuOpen = !was;
    drawMenu();
  }

  function drawBand() {
    drawCaption();
    drawConfigurations();
    // the band's controls are drawn afresh: the focus stays on the one of the same kind
    const active = doc.activeElement;
    const hadFocus = active && (line.contains(active) || head.contains(active))
      ? (active.id === 'cfg-menu-btn' ? 'menu' : 'back') : null;
    line.replaceChildren();
    if (page.back && page.groups) {
      // a profile's advanced settings below 480 px: the way back, then the menu of its groups,
      // named by the group shown
      line.append(backButton());
      const name = currentGroup()?.label ?? '';
      const m = button(name, 'cfg-b cfg-menu-btn', openMenu);
      m.id = 'cfg-menu-btn';
      m.title = name;
      m.setAttribute('aria-haspopup', 'menu');
      m.setAttribute('aria-controls', 'cfg-menu');
      m.setAttribute('aria-label', AREA_GROUPS_NAMED(name));
      m.append(el('span', 'cfg-caret'));
      line.append(m);
    } else if (page.back) {
      line.append(backButton());
      const t = el('span', 'cfg-line-title', page.title ?? '');
      t.title = page.title ?? '';
      line.append(t);
    } else if (page.at) {
      const label = sectionOf(page.at.section)?.label ?? '';
      const m = button(label, 'cfg-b cfg-menu-btn', openMenu);
      m.id = 'cfg-menu-btn';
      m.title = label;
      m.setAttribute('aria-haspopup', 'menu');
      m.setAttribute('aria-controls', 'cfg-menu');
      m.append(el('span', 'cfg-caret'));
      line.append(m);
    }
    nav.replaceChildren();
    nav.setAttribute('aria-label', page.groups ? (page.groups.label || AREA_GROUPS) : AREA_SECTIONS);
    nav.classList.toggle('adv-groups', Boolean(page.groups));
    sectionButtons(nav, 'cfg-rail');
    head.replaceChildren();
    head.hidden = !page.back;
    if (page.back) {
      head.append(backButton());
      const t = el('span', 'cfg-ttl', page.title ?? '');
      t.title = page.title ?? '';
      head.append(t);
    }
    drawMenu();
    if (hadFocus) {
      const again = hadFocus === 'menu' ? $('#cfg-menu-btn') : [...view.querySelectorAll('.cfg-back')].find((b) => b.getClientRects().length > 0);
      if (again) again.focus();
    }
  }

  function drawMenu() {
    menu.replaceChildren();
    menu.hidden = !(menuOpen && (!page.back || page.groups));
    menu.setAttribute('aria-label', page.groups ? (page.groups.label || AREA_GROUPS) : AREA_SECTIONS);
    const opener = $('#cfg-menu-btn');
    if (opener) opener.setAttribute('aria-expanded', String(!menu.hidden));
    if (menu.hidden) return;
    sectionButtons(menu, 'cfg-mn');
    const current = menu.querySelector('[aria-current]');
    if (current) current.scrollIntoView({ block: 'nearest' });
  }

  // ---- the messages at the top, the line, the save's message and the foot
  function drawTop() {
    top.replaceChildren();
    if (read && read.unusable && !page.back) {
      top.append(message({ kind: 'warn', what: UNUSABLE_WHAT(nameOf()), todo: UNUSABLE_TODO, details: read.unusable.why ?? null }));
    }
    if (page.flash) {
      const m = message({ kind: page.flash.kind, what: page.flash.text });
      m.setAttribute('role', 'status');
      top.append(m);
    }
    // the names the line names (what the item belongs to) in the darker colour, as the mockup's
    // kindLine sets them in a `b` (css/config.css `.cfg-kind b`)
    kind.replaceChildren(...kindParts(page.kindLine ?? '', page.kindNames).map((p) => (p.name ? el('b', null, p.text) : document.createTextNode(p.text))));
    kind.hidden = !page.kindLine;
  }

  function drawSaid() {
    said.replaceChildren();
    if (!page.outcome) return;
    // with no form of the screen's own, Save again and Revert stand in the message
    const actions = !page.form && page.outcome.kind === 'conflict' && page.outcome.again
      ? [{ label: SAVE_AGAIN, primary: true, onClick: () => saveAgain() }, { label: FORM_REVERT, onClick: () => revertToTheirs() }]
      : [];
    const m = message({ kind: page.outcome.kind === 'conflict' ? 'warn' : 'error', what: page.outcome.what, todo: page.outcome.todo, details: page.outcome.details ?? undefined, actions });
    m.setAttribute('role', 'alert');
    said.append(m);
  }

  function drawFoot() {
    foot.replaceChildren();
    if (page.confirmation) {
      const box = el('div', 'cfg-confirm');
      box.append(el('p', null, page.confirmation.question));
      if (page.confirmation.line) box.append(el('p', 'cfg-note', page.confirmation.line));
      const acts = el('div', 'cfg-foot');
      const p = page;
      const spec = p.confirmation;
      const yes = button(spec.yes, 'cfg-b danger', async () => {
        yes.disabled = true;
        const result = await waited(p, () => spec.onYes());
        if (p.confirmation === spec && result !== true) { yes.disabled = false; }
      });
      yes.dataset.confirm = 'yes';
      const no = button(spec.no ?? FORM_CANCEL, 'cfg-b', () => { page.confirmation = null; drawFoot(); });
      no.dataset.confirm = 'no';
      acts.append(yes, no);
      box.append(acts);
      foot.append(box);
      return;
    }
    const model = footOf({ form: page.form, busy: page.busy, outcome: page.outcome });
    setFlags();
    if (!model) return;
    const row = el('div', 'cfg-foot');
    if (model.kind === 'again') {
      for (const b of model.buttons) {
        row.append(button(b.label, `cfg-b${b.primary ? ' pri' : ''}`, () => (b.id === 'again' ? saveAgain() : revertToTheirs())));
      }
    } else if (model.kind === 'task') {
      const b = button(model.button.label, 'cfg-b pri', () => pressSave());
      b.id = 'cfg-task-button';
      b.disabled = !model.button.on;
      if (model.button.title) b.title = model.button.title;
      row.append(b);
    } else {
      const save = button(model.save.label, 'cfg-b pri', () => pressSave());
      save.id = 'cfg-save';
      save.disabled = !model.save.on;
      const revert = button(model.revert.label, 'cfg-b', () => { page.outcome = null; leaving = null; page.form.revert(); drawAsk(); drawSaid(); drawFoot(); });
      revert.id = 'cfg-revert';
      revert.disabled = !model.revert.on;
      const note = el('span', 'cfg-dirty', model.note ?? '');
      note.hidden = !model.note;
      row.append(save, revert, note);
      if (model.remove) {
        const remove = button(model.remove.label, 'cfg-lk cfg-rm', () => { if (page.form.remove.confirm) { page.confirmation = page.form.remove.confirm; drawFoot(); } });
        remove.disabled = !model.remove.on;
        if (model.remove.title) remove.title = model.remove.title;
        row.append(remove);
      }
    }
    foot.append(row);
  }

  function drawChrome() {
    if (!shown) return;
    drawBand();
    drawAsk();
    drawTop();
    drawSaid();
    drawFoot();
  }

  // ---- moving between screens
  function go(sectionId, screenId, params = {}, { flash = null, fresh = false } = {}) {
    // a section no longer listed (a filament removed, by this save or another user's) opens the
    // first section in its place
    let section = sectionOf(sectionId);
    if (!section) {
      const first = listed()[0];
      section = first ? sectionOf(first.id) : null;
      screenId = null;
      params = {};
    }
    if (!section) return;
    const screen = screenId && section.screens[screenId] ? screenId : section.first;
    if (!fresh) {
      const kept = session.away.find((p) => p.at.section === section.id && ((!screenId && page.at?.section !== section.id)
        || (p.at.screen === screen && (p.arrived || JSON.stringify(p.at.params) === JSON.stringify(params)))));
      if (kept) { bring(kept); return; }
    }
    const p = newPage({ section: section.id, screen, params });
    p.flash = flash;
    show(p);
    if (read) {
      p.handle = section.screens[screen](hostOf(p), params) ?? null;
      // the screen moved on while it was drawn (its item gone)
      if (p !== page) closeHandle(p);
    } else if (readFault) {
      drawReadFault();
    }
    drawChrome();
  }

  // Puts `p` in the place of the screen shown, which is kept while a save of it is being answered.
  function show(p) {
    if (page.waiting && !page.done) { page.left = true; session.away.push(page); } else closeHandle(page);
    page = p;
    leaving = null;
    menuOpen = false;
    column.replaceChild(p.content, placed);
    placed = p.content;
    scroller.scrollTop = 0;
  }

  // Shows a kept screen again, as it was left.
  function bring(p) {
    session.away = session.away.filter((other) => other !== p);
    p.left = false;
    if (p.notice && panel && typeof panel.dropNotice === 'function') panel.dropNotice(p.notice);
    if (p.arrived) { go(p.at.section, p.at.screen, p.at.params, { flash: p.flash, fresh: true }); return; }
    show(p);
    drawChrome();
  }

  // the screen drawn again from the configuration as it is now (after a save or a Revert to theirs)
  const redraw = ({ flash = null } = {}) => { if (page.at) go(page.at.section, page.at.screen, page.at.params, { flash, fresh: true }); };

  // Runs `draw`, a drawing made by an answer and not by the user, keeping the menu of sections open
  // and the focus on its section.
  function keepingMenu(draw) {
    const open = menuOpen;
    const active = doc.activeElement;
    const list = active ? [menu, nav].find((l) => l.contains(active)) : null;
    const id = list ? active.dataset.section : null;
    draw();
    if (open) { menuOpen = true; drawMenu(); }
    if (id) [...list.querySelectorAll('[data-section]')].find((b) => b.dataset.section === id)?.focus();
  }

  // ---- a screen the user has left, once its answer comes
  // Its work is done and it would go to `to`: that place waits with its message for the user, who
  // stays; a user already there sees it at once.
  function arrived(p, to, flash = null) {
    closeHandle(p);
    session.away = session.away.filter((other) => other !== p && !(other.arrived && other.at.section === to.section));
    const screen = to.screen ?? sectionOf(to.section)?.first ?? null;
    const here = page.at?.section === to.section && page.at.screen === screen;
    const at = { section: to.section, screen, params: to.params ?? {} };
    if (here && isStill()) { keepingMenu(() => go(at.section, screen, at.params, { flash, fresh: true })); return; }
    if (here && flash) page.flash = flash;
    else session.away.push({ ...newPage(at), flash, arrived: true });
    refresh();
  }
  const isStill = () => !page.touched && !page.waiting && !unsaved(page);
  // A screen the user has not touched is drawn from the newer read; one touched stays as it is.
  function refresh() {
    if (isStill()) keepingMenu(() => { const top = scroller.scrollTop; redraw({ flash: page.flash }); scroller.scrollTop = top; });
    else drawChrome();
  }

  // Nothing of `p` is being answered any more: it is kept only for what it still holds.
  function settle(p) {
    const { opened } = p;
    if (!p.waiting && opened.away.includes(p)) {
      const here = inArea(p);
      if (here && p.done && p.flash) { arrived(p, p.at, p.flash); return; }
      if (!here && p.refusal) tellOutside(p);
      if (p.done || !(p.outcome || (here ? p.flash : p.refusal) || p.keep || unsaved(p))) {
        opened.away = opened.away.filter((other) => other !== p);
        if (!opened.away.length && left.get(opened.group) === opened) left.delete(opened.group);
        closeHandle(p);
      }
    }
    setFlags();
  }

  // What the user made in `p` was refused after they had left it: said where they are.
  // `gone`: there is nothing to go back to.
  function refused(p, { kind: k = 'error', what, todo = null, gone = false }) {
    p.refusal = { kind: k, what, todo };
    p.done = gone;
    if (inArea(p) && p.left) { page.flash = { kind: k, text: what }; drawChrome(); }
  }
  const nameOfPage = (p) => p.form?.task ?? p.form?.name ?? p.title ?? registry.section(p.at.section, p.opened.read)?.label ?? '';
  // With the area closed, or open on another configuration, the panel's notification says it, naming
  // what it is about and, where it is not the one in use, the configuration it was made in. An open
  // area, which covers the notification, says it in the screen shown too.
  function tellOutside(p) {
    if (!panel || typeof panel.notify !== 'function') return;
    const { kind: k, todo } = p.refusal;
    const name = nameOfPage(p);
    let { what } = p.refusal;
    if (name && !what.includes(name)) what = NAMED(name, what);
    if (!p.opened.view.inUse()) what = NAMED(nameIn(p.opened), what);
    told += 1;
    p.notice = `configuration-refused-${told}`;
    const action = p.done ? null : { label: AREA_BACK_TO(name), onClick: () => { panel.dropNotice?.(p.notice); openOn(p); } };
    panel.notify({ kind: k, what, todo, key: p.notice, ...(action ? { action } : {}) });
    if (shown) { page.flash = { kind: k, text: what }; drawChrome(); }
  }

  async function waited(p, work) {
    if (!p.waiting) p.refusal = null;
    p.waiting += 1;
    setFlags();
    try { return await work(); } finally { p.waiting -= 1; settle(p); }
  }

  // ---- saving: the one save of the configuration, for every screen
  // Saves are made one after another, each based on the read the one before it left. One with none
  // before it starts at once.
  let running = null;
  let queued = 0;
  function inTurn(work) {
    queued += 1;
    const run = running ? running.then(work) : (async () => work())();
    const mine = run.catch(() => {}).then(() => { queued -= 1; if (running === mine) running = null; });
    running = mine;
    return run;
  }
  function take(opened, newer) {
    opened.read = newer;
    if (opened === session) read = newer;
    readEntries(opened);
  }

  // The catalog entries of a configuration not in use, for what its filaments fit and their values;
  // those of the one in use are the page's. Without an answer the screens go on without them, as
  // they do before it.
  async function readEntries(opened) {
    const { read: based, view: its } = opened;
    if (!based || its.inUse()) return;
    const { sliceFor } = store.get().plate ?? {};
    const target = sliceFor && typeof sliceFor.printer === 'string' ? sliceFor : DEFAULT_TARGET;
    const got = await its.api.post(ENTRIES_PATH, { json: entriesRequest(based.configuration, target) });
    if (opened.read === based && got.ok && !entriesProblem(got.body)) its.setEntries(got.body);
  }

  // Runs one press of Save of `p`'s form, `work` resolving to whether it was saved.
  async function pressed(p, work) {
    p.busy = true;
    p.outcome = null;
    drawSaid();
    drawFoot();
    const saved = await waited(p, async () => {
      try {
        const answer = await work();
        if (answer === true && p !== page) p.done = true;
        return answer;
      } finally {
        p.busy = false;
      }
    });
    if (shown) drawFoot();
    return saved === true;
  }
  async function pressSave() {
    const p = page;
    if (!p.form || p.busy) return false;
    return pressed(p, () => p.form.save());
  }

  function save(p, spec) {
    p.lastSave = spec;
    const { opened } = p;
    return waited(p, () => inTurn(() => saveNow(p, spec, opened)));
  }
  async function saveNow(p, spec, opened) {
    const result = await saving.save({ ...spec, group: opened.group, read: opened.read });
    if (result.kind === 'saved') {
      const again = await saving.read(opened.group);
      if (again.ok) take(opened, again.read);
      const flash = { kind: 'ok', text: result.message };
      // the user's own save of the configuration in use: the page takes it at once, even beside a
      // sliced plate (opening.js)
      if (opened.view.inUse() && panel && typeof panel.reloadConfiguration === 'function') panel.reloadConfiguration({ ownSave: true });
      p.form = null;
      p.done = true;
      if (!inArea(p)) return true;
      if (p !== page) arrived(p, spec.then ?? p.at, flash);
      else if (spec.then) go(spec.then.section, spec.then.screen ?? null, spec.then.params ?? {}, { flash, fresh: true });
      else redraw({ flash });
      return true;
    }
    if (result.kind === 'conflict') take(opened, result.read);
    p.outcome = result;
    // the change no longer fits the newer read (Add a filament past 20 filaments): no Save again;
    // the form's own foot stays, off, and the screen says why
    if (result.kind === 'conflict' && result.again && p.form && !p.form.valid()) {
      p.outcome = { kind: 'conflict', conflict: result.conflict, what: result.what, todo: null, again: false, held: true };
    }
    // (told away from its foot: a conflict's sentence names buttons that are not there)
    refused(p, result.kind === 'conflict' ? { kind: 'warn', what: result.what, todo: CONFLICT_NOT_SAVED }
      : { what: result.what, todo: [CONFLICT_NOT_SAVED, result.todo].filter(Boolean).join(' ') });
    // the list of sections follows a newer read at once (another user's filament added)
    drawChrome();
    return false;
  }

  async function saveAgain() {
    const p = page;
    if (!p.lastSave || p.busy) return;
    await pressed(p, () => save(p, p.lastSave));
  }

  function revertToTheirs() {
    page.outcome = null;
    redraw();
  }

  // ---- the host the screens draw in (sections.js)
  // reload(): the area reads the configuration of its opening again, for a screen that saved with
  // its own request (History's Put back and Put back from a file), so the next save of any section
  // is based on that save; it resolves to saving.read's answer and draws nothing
  // hold(work): the same for the save itself: it is made in turn with the area's, and its screen,
  // left meanwhile, is kept until it is answered, and after it when `work` resolves to true or to
  // its refusal, {kind, what, todo}
  async function reload(opened) {
    const got = await saving.read(opened.group);
    if (got.ok) take(opened, got.read);
    return got;
  }
  // The host of the screen `p`: what it says of itself is kept in `p`, and drawn while it is shown.
  function hostOf(p) {
    const { opened } = p;
    const ifShown = (draw) => { if (p === page) draw(); };
    const configuration = {
      current: () => opened.read,
      save: (spec) => save(p, spec),
      reload: () => reload(opened),
      hold: (work) => waited(p, async () => {
        const kept = await inTurn(work);
        p.keep = Boolean(kept);
        if (kept && kept.what) refused(p, kept);
        if (inArea(p) && p !== page) refresh();
      }),
    };
    return {
      body: () => p.content,
      // {names}: the names in the line under the title to set apart, each found after the one before
      title(text, under = null, { names = [] } = {}) { p.title = text; p.kindLine = under; p.kindNames = names; ifShown(drawChrome); },
      // {keep: true}: the way back keeps the form (a profile's advanced settings back to its screen,
      // which reads "Changes not saved"), so it asks nothing and tells the screen with {kept: true}
      back(label, open, { keep = false } = {}) {
        p.back = { label, open: keep ? () => { closeMenus(); open({ kept: true }); } : () => guarded(open) };
        ifShown(drawChrome);
      },
      form(spec) { p.form = spec; ifShown(drawFoot); },
      // (called too by a screen that has just moved to another with the same form, once the move is
      // over, for the foot of the screen then shown)
      changed() { drawFoot(); },
      confirm(spec) { p.confirmation = spec; ifShown(drawFoot); },
      // {done: true}: the screen leaves by itself, its work done or its item gone
      open(sectionId, screenId = null, params = {}, { done = false } = {}) {
        if (p === page) guarded(() => { p.done = done; go(sectionId, screenId, params, { fresh: done }); });
        else if (!p.opened.away.includes(p)) return;
        else if (inArea(p)) arrived(p, { section: sectionId, screen: screenId, params });
        else { p.done = true; settle(p); }
      },
      refused(spec) { refused(p, spec); },
      during(work) { return waited(p, work); },
      tell({ kind: k = 'ok', text }) { p.flash = { kind: k, text }; ifShown(drawTop); },
      groups(spec) { p.groups = spec ?? null; ifShown(() => { menuOpen = false; drawChrome(); }); },
      context: { api: opened.view.api, store: opened.view.store, clock, storage, configuration },
    };
  }

  // ---- opening and closing
  function firstFocus() {
    const candidates = [...band.querySelectorAll('button')].filter((b) => b.getClientRects().length > 0);
    (candidates[0] ?? $('#cfg-close')).focus();
  }

  // The area opened on the screen `p` it was left on, where that is still kept.
  function openOn(p) {
    const { opened } = p;
    const back = () => { if (left.get(opened.group)?.away.includes(p)) resume(p); else start(opened.group); };
    if (!shown) back();
    else if (session === opened) guarded(() => { if (opened.away.includes(p)) bring(p); });
    else leavingArea(() => { putAside(); back(); });
  }
  // The opening left while a save of it was being answered goes on, on the read its screens were
  // made on, so that another user's save since is met as a conflict and never written over.
  function resume(p, sectionId = null, screenId = null, params = {}) {
    const opened = p.opened;
    left.delete(opened.group);
    startShowing(opened);
    if (sectionId) go(sectionId, screenId, params);
    else bring(p);
    readEntries(opened);
    firstFocus();
  }
  function startShowing(opened) {
    shown = true;
    session = opened;
    read = opened.read;
    readFault = null;
    for (const selector of COVERED) { const covered = $(selector); if (covered) covered.inert = true; }
    view.hidden = false;
    // what another configuration's screen said is not shown under this one's name
    if (opened.group !== lastShown) page.content.replaceChildren();
    scroller.replaceChildren(column);
    markGear();
  }

  // The configuration the area opens on: the one in use, or the user's own, Only me, while the
  // user has no printer in any configuration.
  function opensOn() {
    const { group, user, printers, configurations } = store.get();
    const none = Boolean(user) && Boolean(printers) && Array.isArray(printers.printers) && printers.printers.length === 0;
    return none && configurationName(configurations, user.id) !== null ? user.id : group;
  }

  async function open(sectionId = null, screenId = null, { configuration = null, ...params } = {}) {
    if (!shown) await start(configuration ?? opensOn(), sectionId, screenId, params);
    else if (configuration === null || configuration === session.group) guarded(() => go(sectionId ?? page.at?.section, screenId, params));
    else choose(configuration, sectionId, screenId, params);
  }

  // Another configuration shown, on the section the user is in.
  function choose(id, sectionId = null, screenId = null, params = {}) {
    leavingArea(() => {
      const section = sectionId ?? page.at?.section ?? null;
      putAside();
      start(id, section, screenId, params);
    });
  }

  async function start(id, sectionId = null, screenId = null, params = {}) {
    const kept = left.get(id)?.away;
    if (kept) { resume([...kept].reverse().find((p) => p.refusal) ?? kept[kept.length - 1], sectionId, screenId, params); return; }
    const opened = { group: id, read: null, away: [] };
    opened.view = createConfigurationView({ store, api, configuration: id, name: () => nameIn(opened) });
    startShowing(opened);
    const first = sectionId ?? (listed()[0] ? listed()[0].id : null);
    const opening = first ? { section: first, screen: null, params } : null;
    page.at = opening;
    drawChrome();
    setFlags();
    firstFocus();
    // a section the user chose before the answer came (go() put it in the page) stays the one shown
    const draw = () => { if (page.at !== opening) redraw(); else if (first) go(first, screenId, params); };
    tryRead = async () => {
      const got = await saving.read(opened.group);
      if (!shown || opened !== session) return;
      readFault = got.ok ? null : got.report;
      if (!got.ok) { drawReadFault(); return; }
      take(opened, got.read);
      keepingMenu(draw);
    };
    await tryRead();
  }

  // The configuration could not be read: said in place of every section's screen.
  function drawReadFault() {
    let asked = false;
    const again = () => { if (!asked) { asked = true; tryRead(); } };
    const actions = readFault.retryable ? [{ label: TRY_AGAIN, primary: true, onClick: again }] : [];
    page.content.replaceChildren(message({ kind: 'error', what: readFault.message, todo: readFault.remedy, actions }));
  }

  // The opening shown ends: its screens whose save has no answer yet are kept.
  function putAside() {
    const kept = [...(page.waiting && !page.done ? [page] : []), ...session.away.filter((p) => p.waiting)];
    for (const p of [page, ...session.away]) { if (kept.includes(p)) p.left = true; else closeHandle(p); }
    session.away = kept;
    if (kept.length) left.set(session.group, session);
    lastShown = session.group;
    session = null;
    // the content stays until the area is opened again and its configuration read, but for a kept
    // screen's, which is its own
    const { content } = page;
    page = newPage(null);
    if (kept.some((p) => p.content === content)) { column.replaceChild(page.content, placed); placed = page.content; } else page.content = content;
    leaving = null;
    read = null;
  }

  function closeNow() {
    if (!shown) return;
    putAside();
    shown = false;
    view.hidden = true;
    for (const selector of COVERED) { const covered = $(selector); if (covered) covered.inert = false; }
    markGear();
    setFlags();
    if (gear) gear.focus();
    // the page reads the configuration again on leaving the area
    if (panel && typeof panel.reloadConfiguration === 'function') panel.reloadConfiguration();
  }

  $('#cfg-close').addEventListener('click', () => leavingArea());
  // the gear, on while the area is open, closes it then
  function markGear() { if (gear) gear.classList.toggle('on', shown); }
  if (gear) {
    gear.addEventListener('click', () => { if (shown) leavingArea(); else open(); });
    gear.setAttribute('aria-label', GEAR_TIP);
  }
  menu.setAttribute('aria-label', AREA_SECTIONS);
  nav.setAttribute('aria-label', AREA_SECTIONS);
  // a menu of the band closes on a choice, a click elsewhere or Escape; Escape closes nothing else
  doc.addEventListener('click', (event) => {
    if (!menuOpen && !choosing) return;
    if (menu.contains(event.target) || confMenu.contains(event.target)) return;
    closeMenus();
  });
  view.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && (menuOpen || choosing)) {
      event.stopPropagation();
      const opener = choosing ? confButton : $('#cfg-menu-btn');
      closeMenus();
      if (opener) opener.focus();
    }
  });
  store.subscribe((state, before) => {
    if (shown && (state.configurations !== before.configurations || state.configName !== before.configName)) { drawCaption(); drawConfigurations(); }
    // a configuration no longer in use keeps the catalog entries the page had of it
    if (state.group !== before.group) {
      for (const opened of [...(session ? [session] : []), ...left.values()]) {
        if (opened.group !== before.group) continue;
        opened.view.setEntries(before.catalogEntries ?? null);
        if (opened === session && !before.catalogEntries) readEntries(opened);
      }
    }
  });

  return {
    open,
    close: () => leavingArea(),
    isOpen: () => shown,
    notSaved() {
      const p = left.get(store.get().group)?.away.find((q) => unsaved(q) || q.busy || q.refusal);
      if (!p) return null;
      return p.form?.task ? LEAVE_TASK(p.form.task) : LEAVE_FORM(nameOfPage(p));
    },
  };
}
