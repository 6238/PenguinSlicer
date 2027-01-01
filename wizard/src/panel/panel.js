// The panel as a whole (wizard/README-details.md, "The panel as a whole"), drawn into the
// markup of index.html, which is the mockup's from #wizard down: the header (the name,
// the help icon, the gear, which the configuration area binds, and the printer-status icon; the step
// tabs, the panel line), the plate summary
// and its change details, the notifications, each step's body, and Back and Next. Every part is
// drawn from the store, so the panel shows one state.
import { createPanelLine } from './panel-line.js';
import { STEPS, heldBy, stepIndex } from './steps.js';
import { summaryModel } from './summary.js';
import { configurationComing } from '../configurations.js';
import { buildPlateOf } from '../build-plate.js';
import { contextOf } from '../plate-target.js';
import { card, confirmation, el, joinedBox, line, message, notification } from './telling.js';
import { bindTooltips } from './tooltips.js';
import { MAX_INSTANCES } from '../geometry/constants.js';
import { INSTANCES_HELD } from '../sentences.js';
import { CHECKING_HELD } from '../layout-sentences.js';
import { CONFIGURATION_COMING_HELD } from '../sentences/settings-sentences.js';

// Why a step cannot be left, in the words of the panel line after "<Step> first: ", or null.
// The steps' own rules come with their steps; these are the ones the panel knows already.
export function whyNotLeave(step, state) {
  const { plate } = state;
  if (step === 'parts') {
    // a part still arriving never holds Next; its instances will join the plate
    const arriving = plate.arriving ?? 0;
    if (plate.parts === 0 && arriving === 0) return 'add a part.';
    if (plate.instances + (plate.arrivingInstances ?? 0) > MAX_INSTANCES) return INSTANCES_HELD(MAX_INSTANCES);
  }
  // another printer's filaments and profiles on their way: the Settings step waits for them
  if (step === 'settings' && configurationComing(state)) return CONFIGURATION_COMING_HELD;
  // the Settings step's word that the parts cannot be sliced for the printer (unit 2W3,
  // settings-step.js): a change refused for the printer type and nozzle, or no filament that fits
  if (step === 'settings' && state.settingsHeld) return state.settingsHeld;
  if (step === 'layout') {
    if (plate.instances === 0) return 'there are no instances.';
    if (state.layoutChecking) return CHECKING_HELD;
    if (state.layoutProblem) return state.layoutProblem;
  }
  if (step === 'preview' && !state.sliced) return 'the plate is not sliced yet.';
  return null;
}

export function createPanel(root, { api, clock, store }) {
  const $ = (selector) => root.querySelector(selector);
  const tabs = [...root.querySelectorAll('#stepbar li')];
  const why = (step) => whyNotLeave(step, store.get());
  const notices = [];
  let changeDetails = null;
  let reloadConfiguration = () => {};

  bindTooltips(root, clock);

  // ---- the panel line
  const lineBox = $('#step-why');
  const panelLine = createPanelLine({
    board: api.board,
    clock,
    show(content) {
      lineBox.replaceChildren();
      lineBox.classList.toggle('slow', content.kind === 'slow');
      lineBox.hidden = content.kind === 'none';
      if (content.kind === 'none') return;
      const linked = content.kind === 'unreachable' || (content.kind === 'slow' && content.links.length > 0);
      lineBox.append(document.createTextNode(linked ? `${content.text} ` : content.text));
      if (content.kind === 'slow') {
        // Try now and Stop, the mockup's links, a middle dot between them
        content.links.forEach((link, i) => {
          if (i > 0) lineBox.append(document.createTextNode(' · '));
          const button = el('button', 'linkish', link.label);
          button.type = 'button';
          button.dataset.retry = link.id;
          button.addEventListener('click', () => (link.id === 'stop' ? api.board.stopWaiting() : api.board.tryNow()));
          lineBox.append(button);
        });
      } else if (content.kind === 'unreachable') {
        const again = el('button', 'btn small', content.action);
        again.type = 'button';
        again.addEventListener('click', () => api.board.tryAgain());
        lineBox.append(again);
      }
    },
  });
  // the user's next move ends the passing line; the click that held a tab is not that move
  let holding = false;
  const moved = () => { if (!holding) panelLine.moved(); };
  root.addEventListener('pointerdown', moved, true);
  root.addEventListener('keydown', moved, true);

  // ---- moving between steps
  function goTo(target) {
    const { step } = store.get();
    if (target === step) return;
    const held = heldBy(target, step, why);
    if (held) {
      holding = true;
      panelLine.held(held.text);
      queueMicrotask(() => { holding = false; });
      return;
    }
    store.set({ step: target });
  }
  for (const tab of tabs) {
    tab.addEventListener('click', () => goTo(tab.dataset.step));
    tab.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        holding = true;
        goTo(tab.dataset.step);
        queueMicrotask(() => { holding = false; });
      }
    });
  }
  $('#btn-next').addEventListener('click', () => {
    const i = stepIndex(store.get().step);
    if (i < STEPS.length - 1 && !why(STEPS[i].id)) store.set({ step: STEPS[i + 1].id });
  });
  $('#btn-back').addEventListener('click', () => {
    const i = stepIndex(store.get().step);
    if (i > 0) store.set({ step: STEPS[i - 1].id });
  });

  // ---- drawing
  function drawHeader(state) {
    const current = stepIndex(state.step);
    tabs.forEach((tab, i) => {
      tab.classList.toggle('active', i === current);
      tab.classList.toggle('done', i < current);
      if (i === current) tab.setAttribute('aria-current', 'step'); else tab.removeAttribute('aria-current');
    });
  }

  function drawSteps(state) {
    for (const section of root.querySelectorAll('section.step[data-step]')) section.hidden = section.dataset.step !== state.step;
    const last = state.step === STEPS[STEPS.length - 1].id;
    $('#btn-back').disabled = state.step === STEPS[0].id;
    $('#btn-next').hidden = last;
    $('#btn-next').disabled = Boolean(why(state.step));
    // the expired message takes the place of Send (A sliced plate that expires)
    $('#final-action').hidden = !last || Boolean(state.expired);
    $('#wiz-nav').classList.toggle('on-send', last);
    $('#btn-do').disabled = !state.sliced;
  }

  function drawSummary(state) {
    const box = $('#wiz-summary');
    const ctx = contextOf(state);
    const model = summaryModel(state.plate, { ...ctx, buildPlate: buildPlateOf(state) });
    box.replaceChildren();
    // the three lines keep their places from the moment the plate is taken up, so that nothing
    // below them moves when the filament and the printer are known
    box.hidden = !state.plateId;
    box.append(el('div', 'sum-line', model.first));
    const second = el('div', 'sum-line sum-set');
    const text = el('span', 'sum-text', model.second ?? '');
    if (model.second) text.title = model.secondFull;
    second.append(text);
    box.append(second);
    const third = el('div', 'sum-line sum-target', model.third ?? '');
    if (model.third) third.title = model.third;
    box.append(third);
    if (!model.pill) { if (changeDetails) changeDetails.close(); return; }
    const pill = el('button', 'chip adv chg-chip', model.pill.text);
    pill.type = 'button';
    pill.id = 'chg-chip';
    pill.title = model.pill.tip;
    pill.setAttribute('aria-controls', 'chg-pop');
    const open = Boolean(changeDetails && changeDetails.isOpen());
    pill.setAttribute('aria-expanded', String(open));
    pill.classList.toggle('open', open);
    pill.addEventListener('click', () => toggleChangeDetails(model.pill.lines));
    second.append(pill);
    if (open) fillChangeDetails(model.pill.lines, pill);
  }

  function fillChangeDetails(lines, pill) {
    const pop = $('#chg-pop');
    const list = el('ul');
    for (const text of lines) list.append(el('li', null, text));
    pop.replaceChildren(list);
    if (changeDetails) changeDetails.close();
    // open first, so that the box is placed under the pill as it looks when open
    pill.setAttribute('aria-expanded', 'true');
    pill.classList.add('open');
    changeDetails = joinedBox({
      anchor: pill, box: pop, within: $('.summary-wrap'),
      onClose: () => {
        const chip = $('#chg-chip');
        if (chip) { chip.setAttribute('aria-expanded', 'false'); chip.classList.remove('open'); }
      },
    });
    pill.setAttribute('aria-expanded', 'true');
    pill.classList.add('open');
  }

  function toggleChangeDetails(lines) {
    if (changeDetails && changeDetails.isOpen()) { changeDetails.close(); return; }
    fillChangeDetails(lines, $('#chg-chip'));
  }

  function drawNotices() {
    $('#notices').replaceChildren(...notices.map((n) => notification({
      ...n, onClose: () => { dropNotice(n.key); },
    })));
  }

  function notify({ kind, what, todo, key, action = null }) {
    const id = key ?? `n${notices.length}-${what}`;
    const at = notices.findIndex((n) => n.key === id);
    if (at >= 0) notices.splice(at, 1);
    notices.push({ kind, what, todo, key: id, action });
    drawNotices();
  }

  function dropNotice(key) {
    const at = notices.findIndex((n) => n.key === key);
    if (at >= 0) { notices.splice(at, 1); drawNotices(); }
  }

  function draw(state, before) {
    if (before && before.step !== state.step) {
      notices.length = 0;                // a notification belongs to its step
      panelLine.moved();
      if (changeDetails) changeDetails.close();
      $('#wiz-body').scrollTop = 0;
    }
    drawHeader(state);
    drawSteps(state);
    drawSummary(state);
    drawNotices();
  }

  store.subscribe(draw);
  draw(store.get(), null);

  // A message in place of the step's content (a trip to sign in that failed): the header keeps
  // its first line, and the rest of the panel is not shown (css/wizard.css, `#wizard.in-place`).
  // `centred` (Connect inside Onshape's panel): the sentences and the button centred in the step's
  // area, the sentences above the button, as on the Connect page.
  function showInPlace(node, { centred = false } = {}) {
    let place = $('#in-place');
    if (!place) {
      place = el('section', 'step');
      place.id = 'in-place';
      $('#wiz-body').append(place);
    }
    place.replaceChildren(node);
    place.classList.toggle('centred', centred);
    place.hidden = false;
    if (changeDetails) changeDetails.close();
    root.classList.add('in-place');
  }

  // The step's content shown again in place of what showInPlace put there (inside Onshape's panel,
  // once a trip by Connect ends signed in and the refused requests are made again).
  function clearInPlace() {
    const place = $('#in-place');
    if (place) { place.replaceChildren(); place.hidden = true; }
    root.classList.remove('in-place');
  }

  return {
    goTo,
    notify,
    dropNotice,
    showInPlace,
    clearInPlace,
    onReloadConfiguration(listener) { reloadConfiguration = listener; },
    // a read of the configuration, as a move between steps makes one: the configuration area's on
    // leaving it and after each save (config/area.js), where the reload glyph made one before;
    // `options` passed on: {ownSave: true} after a save of the user's own (stage 3, opening.js)
    reloadConfiguration: (options) => reloadConfiguration(options),
    // the printer details close the change details when they open (decision 44)
    closeChangeDetails() { if (changeDetails) changeDetails.close(); },
    tell: {
      message, card, line,
      confirm: (anchor, spec) => confirmation(root, anchor, spec),
    },
  };
}
