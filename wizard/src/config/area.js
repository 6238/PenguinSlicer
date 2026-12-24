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
// What the user did last wins over an answer that arrives late. A screen left while its save is being
// answered is kept, with what was typed in it (`away`), and the user stays where they went: once
// saved, its green message waits in the section it belongs to; refused, the refusal shows where the
// user is, and going back to that section shows the screen as it was left, with its message. Closing
// the area goes back to such a screen first and asks.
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
import { TRY_AGAIN } from '../sentences.js';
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
  let session = null;           // this opening, {group, read}: the read its saves are based on
  let read = null;              // that group's configuration as last read (saving.js)
  let readFault = null;         // the report of a read that failed
  let tryRead = null;           // reads it again, for the failure's Try again
  let page = newPage(null);     // the screen shown
  let away = [];                // the screens left while a save of theirs was being answered
  let leaving = null;           // what to do once the question about changes not saved is answered
  let menuOpen = false;
  let steps = 0;                // counts the user's moves, so that a late answer sees one made since

  // A screen's own state. An `arrived` page is only a place to go to with its green message.
  function newPage(at) {
    return {
      at,                       // {section, screen, params}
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
  const nameOf = () => (read && read.name) || store.get().configName || YOUR_GROUP;
  const button = (label, className, onClick) => {
    const b = el('button', className, label);
    b.type = 'button';
    if (onClick) b.addEventListener('click', onClick);
    return b;
  };

  function setFlags() {
    const dirty = shown && (unsaved(page) || away.some(unsaved));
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
    menuOpen = false;
    drawMenu();
    if (unsaved(page)) {
      leaving = then;
      drawAsk();
      scroller.scrollTop = 0;
      return;
    }
    then();
  }

  // Leaving the area: a screen kept with changes not saved is shown again first, to be asked about.
  function leavingArea() {
    guarded(() => {
      const kept = away.find(unsaved);
      if (!kept) { closeNow(); return; }
      bring(kept);
      leavingArea();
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
        if (action.id === 'leave') { page.form = null; setFlags(); then(); return; }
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
        if (on && page.at.screen === sectionOf(section.id).first) { menuOpen = false; drawMenu(); return; }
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
        menuOpen = false;
        drawMenu();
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

  function drawBand() {
    const name = nameOf();
    caption.textContent = AREA_CAPTION(name);
    caption.title = AREA_CAPTION(name);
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
      const m = button(name, 'cfg-b cfg-menu-btn', (event) => { event.stopPropagation(); menuOpen = !menuOpen; drawMenu(); });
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
      const m = button(label, 'cfg-b cfg-menu-btn', (event) => { event.stopPropagation(); menuOpen = !menuOpen; drawMenu(); });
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
      const kept = away.find((p) => p.at.section === section.id && ((!screenId && page.at?.section !== section.id)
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
    if (page.waiting && !page.done) away.push(page);
    else closeHandle(page);
    page = p;
    leaving = null;
    menuOpen = false;
    column.replaceChild(p.content, placed);
    placed = p.content;
    scroller.scrollTop = 0;
  }

  // Shows a kept screen again, as it was left.
  function bring(p) {
    away = away.filter((other) => other !== p);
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
    away = away.filter((other) => other !== p && !(other.arrived && other.at.section === to.section));
    const screen = to.screen ?? sectionOf(to.section)?.first ?? null;
    const here = page.at?.section === to.section && page.at.screen === screen;
    const at = { section: to.section, screen, params: to.params ?? {} };
    if (here && isStill()) { keepingMenu(() => go(at.section, screen, at.params, { flash, fresh: true })); return; }
    if (here && flash) page.flash = flash;
    else away.push({ ...newPage(at), flash, arrived: true });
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
    if (p.waiting || !away.includes(p)) return;
    if (p.done && p.flash) { arrived(p, p.at, p.flash); return; }
    if (p.done || !(p.outcome || p.flash || p.keep || unsaved(p))) {
      away = away.filter((other) => other !== p);
      closeHandle(p);
    }
    setFlags();
  }
  async function waited(p, work) {
    p.waiting += 1;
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
    const opened = session;
    return waited(p, () => inTurn(() => saveNow(p, spec, opened)));
  }
  async function saveNow(p, spec, opened) {
    const open = () => shown && opened === session;
    const result = await saving.save({ ...spec, group: opened.group, read: opened.read });
    if (!open() && queued < 2) return false;
    if (result.kind === 'saved') {
      const again = await saving.read(opened.group);
      if (again.ok) take(opened, again.read);
      if (!open()) return false;
      const flash = { kind: 'ok', text: result.message };
      // the user's own save: the page takes it at once, even beside a sliced plate (opening.js)
      if (panel && typeof panel.reloadConfiguration === 'function') panel.reloadConfiguration({ ownSave: true });
      p.form = null;
      p.done = true;
      if (p !== page) arrived(p, spec.then ?? p.at, flash);
      else if (spec.then) go(spec.then.section, spec.then.screen ?? null, spec.then.params ?? {}, { flash, fresh: true });
      else redraw({ flash });
      return true;
    }
    if (result.kind === 'conflict') take(opened, result.read);
    if (!open()) return false;
    p.outcome = result;
    // the change no longer fits the newer read (Add a filament past 20 filaments): no Save again;
    // the form's own foot stays, off, and the screen says why
    if (result.kind === 'conflict' && result.again && p.form && !p.form.valid()) {
      p.outcome = { kind: 'conflict', conflict: result.conflict, what: result.what, todo: null, again: false, held: true };
    }
    if (p !== page) page.flash = { kind: result.kind === 'conflict' ? 'warn' : 'error', text: result.what };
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
  // reload(): the area reads its Onshape group's configuration again, for a screen that saved with
  // its own request (History's Put back and Put back from a file), so the next save of any section
  // is based on that save; it resolves to saving.read's answer and draws nothing
  // hold(work): the same for the save itself: it is made in turn with the area's, and its screen,
  // left meanwhile, is kept until it is answered, and after it when `work` resolves to true
  async function reload() {
    const opened = session;
    const got = await saving.read(group);
    if (got.ok && opened) take(opened, got.read);
    return got;
  }
  // The host of the screen `p`: what it says of itself is kept in `p`, and drawn while it is shown.
  function hostOf(p) {
    const ifShown = (draw) => { if (p === page) draw(); };
    const configuration = {
      current: () => read,
      save: (spec) => save(p, spec),
      reload,
      hold: (work) => waited(p, async () => { p.keep = (await inTurn(work)) === true; if (shown && p !== page) refresh(); }),
    };
    return {
      body: () => p.content,
      // {names}: the names in the line under the title to set apart, each found after the one before
      title(text, under = null, { names = [] } = {}) { p.title = text; p.kindLine = under; p.kindNames = names; ifShown(drawChrome); },
      // {keep: true}: the way back keeps the form (a profile's advanced settings back to its screen,
      // which reads "Changes not saved"), so it asks nothing and tells the screen with {kept: true}
      back(label, open, { keep = false } = {}) {
        p.back = { label, open: keep ? () => { menuOpen = false; drawMenu(); open({ kept: true }); } : () => guarded(open) };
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
        else if (away.includes(p)) arrived(p, { section: sectionId, screen: screenId, params });
      },
      tell({ kind: k = 'ok', text }) { p.flash = { kind: k, text }; ifShown(drawTop); },
      groups(spec) { p.groups = spec ?? null; ifShown(() => { menuOpen = false; drawChrome(); }); },
      context: { api, store, clock, storage, configuration },
    };
  }

  // ---- opening and closing
  function firstFocus() {
    const candidates = [...band.querySelectorAll('button')].filter((b) => b.getClientRects().length > 0);
    (candidates[0] ?? $('#cfg-close')).focus();
  }

  async function open(sectionId = null, screenId = null, params = {}) {
    if (shown) { guarded(() => go(sectionId ?? page.at?.section, screenId, params)); return; }
    shown = true;
    group = store.get().group;
    const opened = { group, read: null };
    session = opened;
    read = null;
    readFault = null;
    for (const selector of COVERED) { const covered = $(selector); if (covered) covered.inert = true; }
    view.hidden = false;
    scroller.replaceChildren(column);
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

  function closeNow() {
    if (!shown) return;
    for (const p of [page, ...away]) closeHandle(p);
    away = [];
    shown = false;
    session = null;
    // the content stays until the area is opened again and its configuration read
    page = { ...newPage(null), content: page.content };
    leaving = null;
    menuOpen = false;
    read = null;
    view.hidden = true;
    for (const selector of COVERED) { const covered = $(selector); if (covered) covered.inert = false; }
    setFlags();
    if (gear) gear.focus();
    // the page reads the configuration again on leaving the area
    if (panel && typeof panel.reloadConfiguration === 'function') panel.reloadConfiguration();
  }

  $('#cfg-close').addEventListener('click', () => leavingArea());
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
    if (shown && state.group !== before.group && state.group !== group) leavingArea();
  });

  return {
    open,
    close: () => leavingArea(),
    isOpen: () => shown,
  };
}
