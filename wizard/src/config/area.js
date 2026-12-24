// The configuration area (editing an Onshape group's configuration: the design's "The configuration
// button" and "The configuration area", its details' "The configuration button and the area"): the
// view over the panel that the gear opens, drawn into the markup of index.html (#config, from the
// mockup's), with the six rules of the approved navigation:
//   1. one band, "Configuration · <Onshape group>", with Close at its right end;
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
// Every way off a form (the back button, a section, Close, a change of Onshape group, a screen's own
// host.open) goes through one guard, which asks at the top of the form when it has changes not saved.
//
// The area belongs to the Onshape group it was opened for: it reads that group's configuration
// (saving.js) when it opens, every save carries that group, and a change of the current Onshape
// group closes it, asking first. Its state lives in the page's memory only. It keeps three fields in
// the store: `configOpen` while it is open, `configDirty` while its form has changes not saved,
// which reloading for a new version waits on (reloading.js), and `configScreen`, the screen it
// draws, which the help overlay's choice of help text reads (help/screen-help-choice.js). Closing it reads the page's
// configuration again (panel.reloadConfiguration), as a save does, so the page takes the new
// configuration at once.
//
// createConfigArea({root, registry, store, api, clock, storage, panel, extend, newSaveId}):
//   open(section?, screen?, params?)  opens the area (on a section's screen when named; else on the
//                                     first section, Printers); a section the user chooses before the
//                                     configuration is read stays
//   close()                           closes it, through the form's guard
//   isOpen()                          whether it is open
// `extend` maps a section's id to a function that adds to it ({printers: withForDownload}).
import { el, message } from '../panel/telling.js';
import { YOUR_GROUP } from '../printer-sentences.js';
import {
  AREA_BACK_TO, AREA_CAPTION, AREA_GROUPS, AREA_GROUPS_NAMED, AREA_SECTIONS, FORM_CANCEL, FORM_REVERT, GEAR_NAME, SAVE_AGAIN, UNUSABLE_TODO,
  UNUSABLE_WHAT,
} from '../sentences/config-sentences.js';
import { withForDownload } from './for-download.js';
import { footOf, questionOf } from './form.js';
import { createConfigSaving, makeSaveId } from './saving.js';

// What the area covers, which the keyboard cannot reach while it is open (as advanced settings).
const COVERED = ['#wiz-header', '#wiz-body', '#wiz-nav'];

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
  if (!view) return { open() {}, close() {}, isOpen: () => false };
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
  let group = null;             // the Onshape group it was opened for
  let read = null;              // that group's configuration as last read (saving.js)
  let readFault = null;         // the report of a read that failed
  let at = null;                // {section, screen, params}
  let handle = null;            // what the screen's draw returned
  let title = null;
  let kindLine = null;
  let kindNames = [];           // the names in kindLine set apart (host.title's {names})
  let back = null;             // {label, open}
  let form = null;
  let confirmation = null;
  let leaving = null;           // what to do once the question about changes not saved is answered
  let menuOpen = false;
  let flash = null;             // {kind, text}: a message at the top of the screen (green after a save)
  let outcome = null;           // a save's amber or red message, above the foot
  let lastSave = null;          // the save Save again makes again
  let busy = false;
  let generation = 0;           // which opening a read answers
  let groups = null;            // a screen's own groups in the list's place (host.groups), or null

  // ---- the column the screen draws in: the question, the top messages, the line, the screen's
  // own content, the save's message and the foot
  const ask = el('div', 'cfg-ask-place');
  const top = el('div', 'cfg-top');
  const kind = el('div', 'cfg-kind');
  let content = el('div', 'cfg-content');
  const said = el('div', 'cfg-said');
  const foot = el('div', 'cfg-foot-place');
  const column = el('div', 'cfg-col');
  column.append(ask, top, kind, content, said, foot);

  // the sections as the registry makes them for the configuration as last read (a provider's, one
  // for each filament, follow it)
  const listed = () => registry.sections(read);
  const sectionOf = (id) => {
    const section = registry.section(id, read);
    if (!section) return null;
    return extend[id] ? extend[id](section) : section;
  };
  const nameOf = () => (read && read.name) || store.get().configName || YOUR_GROUP;
  const button = (label, className, onClick) => {
    const b = el('button', className, label);
    b.type = 'button';
    if (onClick) b.addEventListener('click', onClick);
    return b;
  };

  function setFlags() {
    const dirty = Boolean(shown && form && !busy && form.dirty());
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
    if (!shown || !at) return null;
    const screen = at.screen ?? sectionOf(at.section)?.first ?? null;
    return screen ? { section: at.section, screen } : null;
  }

  // ---- the guard on every way off a form
  function guarded(then) {
    menuOpen = false;
    drawMenu();
    if (form && !busy && form.dirty()) {
      leaving = then;
      drawAsk();
      scroller.scrollTop = 0;
      return;
    }
    then();
  }

  function drawAsk() {
    ask.replaceChildren();
    if (!leaving || !form) return;
    const then = leaving;
    const q = questionOf(form, title ?? (at ? sectionOf(at.section)?.label : ''));
    const box = el('div', 'cfg-ask');
    box.setAttribute('role', 'alert');
    box.append(el('b', null, q.text));
    const acts = el('div', 'cfg-foot');
    for (const action of q.actions) {
      const b = button(action.label, `cfg-b${action.primary ? ' pri' : ''}`, async () => {
        leaving = null;
        drawAsk();
        if (action.id === 'keep') return;
        if (action.id === 'leave') { form = null; setFlags(); then(); return; }
        if (await pressSave()) then();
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
    if (groups) { groupButtons(into, prefix); return; }
    for (const section of listed()) {
      if (section.apart) into.append(el('div', `${prefix}-sep`));
      if (section.heading) into.append(el('div', `${prefix}-lab`, section.heading));
      const on = at && at.section === section.id;
      const b = button(section.label, `${prefix}-it${section.add ? ' add' : ''}${on ? ' on' : ''}`, (event) => {
        event.stopPropagation();
        if (on && at.screen === sectionOf(section.id).first) { menuOpen = false; drawMenu(); return; }
        guarded(() => go(section.id, null, {}));
      });
      b.dataset.section = section.id;
      if (on) b.setAttribute('aria-current', at.screen === sectionOf(section.id).first ? 'page' : 'true');
      into.append(b);
    }
  }

  // a screen's own groups in the list's place (host.groups): a heading, or an item with its count
  function groupButtons(into, prefix) {
    for (const item of groups.items) {
      if (item.heading) { into.append(el('div', `${prefix}-lab`, item.heading)); continue; }
      const on = item.id === groups.current;
      const b = button(null, `${prefix}-it grp${on ? ' on' : ''}`, (event) => {
        event.stopPropagation();
        menuOpen = false;
        drawMenu();
        groups.choose(item.id);
        scroller.scrollTop = 0;
      });
      b.append(el('span', 'cfg-it-name', item.label));
      if (item.count) b.append(el('span', 'cfg-n', String(item.count)));
      b.dataset.group = item.id;
      if (on) b.setAttribute('aria-current', 'true');
      into.append(b);
    }
  }
  const currentGroup = () => (groups ? groups.items.find((item) => !item.heading && item.id === groups.current) ?? null : null);

  function backButton() {
    const b = button(`‹ ${back.label}`, 'cfg-b cfg-back', () => back.open());
    b.setAttribute('aria-label', AREA_BACK_TO(back.label));
    return b;
  }

  function drawBand() {
    const name = nameOf();
    caption.textContent = AREA_CAPTION(name);
    caption.title = AREA_CAPTION(name);
    // the band's controls are drawn afresh: the focus stays on the one of the same kind
    const active = doc.activeElement;
    const hadFocus = active && (line.contains(active) || head.contains(active))
      ? (active.id === 'cfg-menu-btn' ? 'menu' : 'back') : null;
    line.replaceChildren();
    if (back && groups) {
      // a profile's advanced settings below 480 px: the way back, then the menu of its groups,
      // named by the group shown
      line.append(backButton());
      const name = currentGroup()?.label ?? '';
      const m = button(name, 'cfg-b cfg-menu-btn', (event) => { event.stopPropagation(); menuOpen = !menuOpen; drawMenu(); });
      m.id = 'cfg-menu-btn';
      m.title = name;
      m.setAttribute('aria-haspopup', 'menu');
      m.setAttribute('aria-controls', 'cfg-menu');
      m.setAttribute('aria-label', AREA_GROUPS_NAMED(name));
      m.append(el('span', 'cfg-caret'));
      line.append(m);
    } else if (back) {
      line.append(backButton());
      const t = el('span', 'cfg-line-title', title ?? '');
      t.title = title ?? '';
      line.append(t);
    } else if (at) {
      const label = sectionOf(at.section)?.label ?? '';
      const m = button(label, 'cfg-b cfg-menu-btn', (event) => { event.stopPropagation(); menuOpen = !menuOpen; drawMenu(); });
      m.id = 'cfg-menu-btn';
      m.title = label;
      m.setAttribute('aria-haspopup', 'menu');
      m.setAttribute('aria-controls', 'cfg-menu');
      m.append(el('span', 'cfg-caret'));
      line.append(m);
    }
    nav.replaceChildren();
    nav.setAttribute('aria-label', groups ? (groups.label || AREA_GROUPS) : AREA_SECTIONS);
    nav.classList.toggle('adv-groups', Boolean(groups));
    sectionButtons(nav, 'cfg-rail');
    head.replaceChildren();
    head.hidden = !back;
    if (back) {
      head.append(backButton());
      const t = el('span', 'cfg-ttl', title ?? '');
      t.title = title ?? '';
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
    menu.hidden = !(menuOpen && (!back || groups));
    menu.setAttribute('aria-label', groups ? (groups.label || AREA_GROUPS) : AREA_SECTIONS);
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
    if (read && read.unusable && !back) {
      top.append(message({ kind: 'warn', what: UNUSABLE_WHAT(nameOf()), todo: UNUSABLE_TODO, details: read.unusable.why ?? null }));
    }
    if (flash) {
      const m = message({ kind: flash.kind, what: flash.text });
      m.setAttribute('role', 'status');
      top.append(m);
    }
    // the names the line names (what the item belongs to) in the darker colour, as the mockup's
    // kindLine sets them in a `b` (css/config.css `.cfg-kind b`)
    kind.replaceChildren(...kindParts(kindLine ?? '', kindNames).map((p) => (p.name ? el('b', null, p.text) : document.createTextNode(p.text))));
    kind.hidden = !kindLine;
  }

  function drawSaid() {
    said.replaceChildren();
    if (!outcome) return;
    // with no form of the screen's own, Save again and Revert stand in the message
    const actions = !form && outcome.kind === 'conflict' && outcome.again
      ? [{ label: SAVE_AGAIN, primary: true, onClick: () => saveAgain() }, { label: FORM_REVERT, onClick: () => revertToTheirs() }]
      : [];
    const m = message({ kind: outcome.kind === 'conflict' ? 'warn' : 'error', what: outcome.what, todo: outcome.todo, details: outcome.details ?? undefined, actions });
    m.setAttribute('role', 'alert');
    said.append(m);
  }

  function drawFoot() {
    foot.replaceChildren();
    if (confirmation) {
      const box = el('div', 'cfg-confirm');
      box.append(el('p', null, confirmation.question));
      if (confirmation.line) box.append(el('p', 'cfg-note', confirmation.line));
      const acts = el('div', 'cfg-foot');
      const spec = confirmation;
      const yes = button(spec.yes, 'cfg-b danger', async () => {
        yes.disabled = true;
        const result = await spec.onYes();
        if (confirmation === spec && result !== true) { yes.disabled = false; }
      });
      yes.dataset.confirm = 'yes';
      const no = button(spec.no ?? FORM_CANCEL, 'cfg-b', () => { confirmation = null; drawFoot(); });
      no.dataset.confirm = 'no';
      acts.append(yes, no);
      box.append(acts);
      foot.append(box);
      return;
    }
    const model = footOf({ form, busy, outcome });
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
      const revert = button(model.revert.label, 'cfg-b', () => { outcome = null; leaving = null; form.revert(); drawAsk(); drawSaid(); drawFoot(); });
      revert.id = 'cfg-revert';
      revert.disabled = !model.revert.on;
      const note = el('span', 'cfg-dirty', model.note ?? '');
      note.hidden = !model.note;
      row.append(save, revert, note);
      if (model.remove) {
        const remove = button(model.remove.label, 'cfg-lk cfg-rm', () => { if (form.remove.confirm) { confirmation = form.remove.confirm; drawFoot(); } });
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
  function go(sectionId, screenId, params = {}, { keepFlash = false } = {}) {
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
    groups = null;
    const screen = screenId && section.screens[screenId] ? screenId : section.first;
    if (handle && typeof handle.close === 'function') handle.close();
    handle = null;
    at = { section: section.id, screen, params };
    title = null;
    kindLine = null;
    kindNames = [];
    back = null;
    form = null;
    confirmation = null;
    leaving = null;
    menuOpen = false;
    outcome = null;
    if (!keepFlash) flash = null;
    const fresh = el('div', 'cfg-content');
    column.replaceChild(fresh, content);
    content = fresh;
    scroller.scrollTop = 0;
    if (read) handle = section.screens[screen](host, params) ?? null;
    drawChrome();
  }

  // the screen drawn again from the configuration as it is now (after a save or a Revert to theirs)
  const redraw = ({ keepFlash = false } = {}) => { if (at) go(at.section, at.screen, at.params, { keepFlash }); };

  // ---- saving: the one save of the configuration, for every screen
  async function pressSave() {
    if (!form || busy) return false;
    busy = true;
    outcome = null;
    drawSaid();
    drawFoot();
    let saved = false;
    try {
      saved = await form.save();
    } finally {
      busy = false;
    }
    if (shown) drawFoot();
    return saved === true;
  }

  async function save(spec) {
    lastSave = spec;
    const opened = generation;
    const result = await saving.save({ ...spec, group, read });
    if (!shown || opened !== generation) return false;
    if (result.kind === 'saved') {
      const again = await saving.read(group);
      if (opened !== generation) return false;
      if (again.ok) read = again.read;
      flash = { kind: 'ok', text: result.message };
      // the user's own save: the page takes it at once, even beside a sliced plate (opening.js)
      if (panel && typeof panel.reloadConfiguration === 'function') panel.reloadConfiguration({ ownSave: true });
      form = null;
      if (spec.then) go(spec.then.section, spec.then.screen ?? null, spec.then.params ?? {}, { keepFlash: true });
      else redraw({ keepFlash: true });
      return true;
    }
    if (result.kind === 'conflict') {
      read = result.read;
      // the list of sections follows the newer read at once (another user's filament added)
      drawChrome();
      // the change no longer fits the newer read (Add a filament past 20 filaments): no Save again;
      // the form's own foot stays, off, and the screen says why
      if (result.again && form && !form.valid()) {
        outcome = { kind: 'conflict', conflict: result.conflict, what: result.what, todo: null, again: false, held: true };
        drawSaid();
        drawFoot();
        return false;
      }
    }
    outcome = result;
    drawSaid();
    drawFoot();
    return false;
  }

  async function saveAgain() {
    if (!lastSave || busy) return;
    outcome = null;
    busy = true;
    drawSaid();
    drawFoot();
    try { await save(lastSave); } finally { busy = false; }
    if (shown) drawFoot();
  }

  function revertToTheirs() {
    outcome = null;
    redraw();
  }

  // ---- the host the screens draw in (sections.js)
  // reload(): the area reads its Onshape group's configuration again, for a screen that saved with
  // its own request (History's Put back and Put back from a file), so the next save of any section
  // is based on that save; it resolves to saving.read's answer and draws nothing
  async function reload() {
    const opened = generation;
    const got = await saving.read(group);
    if (got.ok && shown && opened === generation) read = got.read;
    return got;
  }
  const configuration = {
    current: () => read,
    save: (spec) => save(spec),
    reload,
  };
  const host = {
    body: () => content,
    // {names}: the names in the line under the title to set apart, each found after the one before
    title(text, under = null, { names = [] } = {}) { title = text; kindLine = under; kindNames = names; drawChrome(); },
    // {keep: true}: the way back keeps the form (a profile's advanced settings back to its screen,
    // which reads "Changes not saved"), so it asks nothing and tells the screen with {kept: true}
    back(label, open, { keep = false } = {}) {
      back = { label, open: keep ? () => { menuOpen = false; drawMenu(); open({ kept: true }); } : () => guarded(open) };
      drawChrome();
    },
    form(spec) { form = spec; drawFoot(); },
    changed() { drawFoot(); },
    confirm(spec) { confirmation = spec; drawFoot(); },
    open(sectionId, screenId = null, params = {}) { guarded(() => go(sectionId, screenId, params)); },
    tell({ kind: k = 'ok', text }) { flash = { kind: k, text }; drawTop(); },
    groups(spec) { groups = spec ?? null; menuOpen = false; drawChrome(); },
    context: { api, store, clock, storage, configuration },
  };

  // ---- opening and closing
  function firstFocus() {
    const candidates = [...band.querySelectorAll('button')].filter((b) => b.getClientRects().length > 0);
    (candidates[0] ?? $('#cfg-close')).focus();
  }

  async function open(sectionId = null, screenId = null, params = {}) {
    if (shown) { guarded(() => go(sectionId ?? at?.section, screenId, params)); return; }
    shown = true;
    generation += 1;
    const opened = generation;
    group = store.get().group;
    read = null;
    readFault = null;
    at = null;
    for (const selector of COVERED) { const covered = $(selector); if (covered) covered.inert = true; }
    view.hidden = false;
    scroller.replaceChildren(column);
    groups = null;
    const first = sectionId ?? (listed()[0] ? listed()[0].id : null);
    const opening = first ? { section: first, screen: null, params } : null;
    at = opening;
    drawChrome();
    setFlags();
    firstFocus();
    const got = await saving.read(group);
    if (!shown || opened !== generation) return;
    if (!got.ok) {
      readFault = got.report;
      content.replaceChildren(message({ kind: 'error', what: readFault.message, todo: readFault.remedy }));
      return;
    }
    read = got.read;
    // a section the user chose before the answer came (go() put it in `at`) stays the one shown
    if (at !== opening) redraw();
    else if (first) go(first, screenId, params);
  }

  function closeNow() {
    if (!shown) return;
    if (handle && typeof handle.close === 'function') handle.close();
    handle = null;
    shown = false;
    generation += 1;
    form = null;
    confirmation = null;
    leaving = null;
    menuOpen = false;
    flash = null;
    outcome = null;
    read = null;
    at = null;
    groups = null;
    view.hidden = true;
    for (const selector of COVERED) { const covered = $(selector); if (covered) covered.inert = false; }
    setFlags();
    if (gear) gear.focus();
    // the page reads the configuration again on leaving the area
    if (panel && typeof panel.reloadConfiguration === 'function') panel.reloadConfiguration();
  }

  $('#cfg-close').addEventListener('click', () => guarded(closeNow));
  if (gear) {
    gear.addEventListener('click', () => open());
    const name = () => { gear.setAttribute('aria-label', GEAR_NAME(store.get().configName || YOUR_GROUP)); };
    name();
    store.subscribe((state, before) => { if (state.configName !== before.configName) name(); });
  }
  menu.setAttribute('aria-label', AREA_SECTIONS);
  nav.setAttribute('aria-label', AREA_SECTIONS);
  // the menu of sections closes on a choice, a click elsewhere or Escape; Escape closes nothing else
  doc.addEventListener('click', (event) => {
    if (!menuOpen) return;
    if (menu.contains(event.target)) return;
    menuOpen = false;
    drawMenu();
  });
  view.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && menuOpen) {
      event.stopPropagation();
      menuOpen = false;
      drawMenu();
      const opener = $('#cfg-menu-btn');
      if (opener) opener.focus();
    }
  });
  // the area belongs to the Onshape group it was opened for: a change of the current one closes it
  store.subscribe((state, before) => {
    if (shown && state.group !== before.group && state.group !== group) guarded(closeNow);
  });

  return {
    open,
    close: () => guarded(closeNow),
    isOpen: () => shown,
  };
}
