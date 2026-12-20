// Advanced settings' Filament tab and Save as profile, drawn (unit 3W2; profiles an Onshape group
// makes for itself, "Advanced settings" and "Save as profile"; the mockup "before other Onshape
// groups", screens adv, adv-filament, adv-save, save-as-conflict). settings-step.js draws advanced
// settings and calls these; their rules are advanced-rules.js's and save-as-profile.js's. Every name
// and sentence is set as text, never as markup.
//
//   createFilamentValues({api, settings, onChange})
//                       the Filament tab's values from GET /api/filament-values, asked when advanced
//                       settings opens (or on a change of the plate's catalog filament, printer type
//                       or flow while it is open), kept for the page's life by the table's Orca
//                       version, catalog filament, Orca's printer profile and flow. One attempt,
//                       not retried (the spec: a failure leaves the tab in the service's words and
//                       affects nothing else); a failure is shown until the next opening, which
//                       asks again.
//                         need()  the state for the plate's key: {status: 'asking' | 'ok' |
//                                 'failed' | 'none'}, asking when it must
//                         opening()  a new opening: failures are asked again
//   createSaveDialog({saver, onSaved, onClosed})
//                       the dialog Save as profile: {node, open(), close(), isOpen(), busy()}
import {
  ADVANCED_NAME_TAKEN, ADVANCED_NEW_PROFILE_FOR, ADVANCED_PROFILE_NAME, ADVANCED_PROFILE_PURPOSE, ADVANCED_REPLACE_PROFILE,
  ADVANCED_SAVE_AS_PROFILE, ADVANCED_TAKES_LAYERS, FORM_CANCEL, FORM_SAVE, FORM_SAVING, LEAVE_WITHOUT_SAVING, SAVE_AGAIN,
} from '../sentences.js';
import { filamentValuesPath } from './advanced-rules.js';
import { el, message } from './telling.js';
import { cleanTyped } from './typed-names.js';

export const NAME_CHARS = 40;          // a profile's name: 1 to 40 characters (the configuration's rule)
export const PURPOSE_CHARS = 120;      // what it is for: 1 to 120

export function createFilamentValues({ api, settings, onChange = () => {} }) {
  const kept = new Map();      // key: {status, body}
  let given = null;            // the key whose answer settings holds

  async function ask(key, entry) {
    const [, alias, printer, flow] = JSON.parse(key);
    // one attempt: a failure is the tab's own state, never the panel line's retries
    const answer = await api.get(filamentValuesPath({ alias, printer, nozzle_flow: flow }), { single: true });
    if (answer && answer.ok && answer.body && typeof answer.body === 'object' && answer.body.values && typeof answer.body.values === 'object') {
      entry.status = 'ok';
      entry.body = answer.body;
    } else {
      entry.status = 'failed';
    }
    onChange();
  }

  function need() {
    const key = settings.filamentKey();
    if (!key) return { status: 'none' };
    let entry = kept.get(key);
    if (!entry) {
      entry = { status: 'asking', body: null };
      kept.set(key, entry);
      ask(key, entry);
    }
    if (entry.status === 'ok' && given !== key) {
      given = key;
      settings.setFilamentValues(key, entry.body);
    }
    return entry;
  }

  return {
    need,
    // the answer for the plate's key when it is read, asking nothing
    peek() {
      const entry = kept.get(settings.filamentKey());
      return entry && entry.status === 'ok' ? entry.body : null;
    },
    opening() { for (const [key, entry] of kept) if (entry.status === 'failed') kept.delete(key); },
  };
}

// Text as typed into the dialog's fields: no control or invisible character, and at most its limit in
// characters, counted as the front server counts them (typed-names.js); the box's own maxLength,
// which counts UTF-16 units, is set to twice the limit so that a character outside the BMP counts once.
const typed = (input) => {
  const max = Number(input.dataset.chars) || Infinity;
  const clean = [...cleanTyped(input.value)].slice(0, max).join('');
  if (clean !== input.value) input.value = clean;
  return clean;
};

export function createSaveDialog({ saver, onSaved, onClosed = () => {} }) {
  const node = el('div', 'save-dialog card');
  node.id = 'adv-save-dialog';
  node.hidden = true;
  node.setAttribute('role', 'group');
  node.setAttribute('aria-label', ADVANCED_SAVE_AS_PROFILE);
  let open = false;
  let busy = false;
  let model = null;
  let choice = 'new';
  let takenSaid = null;        // a taken name the save found, until the name is typed again

  const title = el('div', 'sd-title', ADVANCED_SAVE_AS_PROFILE);
  const radio = (value) => {
    const label = el('label', 'sd-choice');
    const input = el('input');
    input.type = 'radio';
    input.name = 'adv-save-choice';
    input.value = value;
    input.id = `adv-save-${value}`;
    const text = el('span');
    label.append(input, text);
    input.addEventListener('change', () => { if (input.checked) { choice = value; draw(); } });
    return { label, input, text };
  };
  const asNew = radio('new');
  const asReplace = radio('replace');
  const field = (labelText, id, max) => {
    const label = el('label', 'field');
    const input = el('input');
    input.type = 'text';
    input.id = id;
    input.maxLength = max * 2;
    input.dataset.chars = String(max);
    input.autocomplete = 'off';
    label.append(el('span', null, labelText), input);
    input.addEventListener('input', () => { typed(input); if (input === name?.input) takenSaid = null; draw(); });
    return { label, input };
  };
  const name = field(ADVANCED_PROFILE_NAME, 'adv-save-name', NAME_CHARS);
  const purpose = field(ADVANCED_PROFILE_PURPOSE, 'adv-save-purpose', PURPOSE_CHARS);
  const taken = el('div', 'field-bad');
  taken.id = 'adv-save-taken';
  const takesLayers = el('p', 'hint');
  const fields = el('div', 'sd-fields');
  fields.append(name.label, taken, purpose.label, takesLayers);
  const lines = el('div', 'sd-lines');
  const said = el('div', 'sd-said');
  said.id = 'adv-save-said';
  const acts = el('div', 'sd-acts');
  const button = (text, className, id, onClick) => {
    const b = el('button', className, text);
    b.type = 'button';
    b.id = id;
    b.addEventListener('click', onClick);
    return b;
  };
  const save = button(FORM_SAVE, 'btn small primary', 'adv-save-go', () => press(() => saver.save({ choice, name: name.input.value, purpose: purpose.input.value })));
  const cancel = button(FORM_CANCEL, 'btn small', 'adv-save-cancel', () => close());
  node.append(title, asNew.label, fields, asReplace.label, lines, said, acts);

  function showSaid(outcome) {
    said.replaceChildren();
    if (outcome.kind === 'taken') { takenSaid = outcome.what; return; }
    if (outcome.kind === 'conflict') {
      const actions = [];
      if (outcome.again) actions.push({ label: SAVE_AGAIN, primary: true, onClick: () => press(() => saver.again()) });
      actions.push({ label: LEAVE_WITHOUT_SAVING, onClick: () => { saver.leave(); close(); } });
      said.append(message({ kind: 'warn', what: outcome.what, todo: outcome.todo, actions }));
      return;
    }
    if (outcome.kind === 'failed') said.append(message({ kind: 'error', what: outcome.what, todo: outcome.todo, details: outcome.details || undefined }));
  }

  async function press(act) {
    if (busy) return;
    busy = true;
    said.replaceChildren();
    draw();
    let outcome;
    try {
      outcome = await act();
    } finally {
      busy = false;
    }
    if (!open) return;
    if (!outcome) { draw(); return; }
    if (outcome.kind === 'saved') { close(); onSaved(outcome.what); return; }
    showSaid(outcome);
    draw();
  }

  function draw() {
    if (!model) return;
    asNew.text.textContent = ADVANCED_NEW_PROFILE_FOR(model.filament);
    asReplace.text.textContent = ADVANCED_REPLACE_PROFILE(model.profile);
    asNew.input.checked = choice === 'new';
    asReplace.input.checked = choice === 'replace';
    fields.hidden = choice !== 'new';
    takesLayers.textContent = ADVANCED_TAKES_LAYERS(model.profile, model.layers);
    lines.replaceChildren(...model.lines.map((text) => el('p', 'hint', text)));
    const nameNow = name.input.value.trim();
    const isTaken = choice === 'new' && nameNow !== '' && saver.taken(nameNow);
    // a name taken in the configuration as last read, or one the save found taken in a newer read
    if (choice !== 'new') taken.textContent = '';
    else taken.textContent = isTaken ? ADVANCED_NAME_TAKEN(model.filament, nameNow) : (takenSaid ?? '');
    const conflict = said.querySelector('.msg.warn');
    // a conflict's own buttons stand in the dialog's while it is shown
    acts.replaceChildren(...(conflict ? [] : [save, cancel]));
    save.textContent = busy ? FORM_SAVING : FORM_SAVE;
    save.disabled = busy || (choice === 'new' && (nameNow === '' || purpose.input.value.trim() === '' || isTaken));
    for (const input of [asNew.input, asReplace.input, name.input, purpose.input]) input.disabled = busy;
  }

  function close() {
    if (!open) return;
    open = false;
    node.hidden = true;
    said.replaceChildren();
    saver.leave();
    onClosed();
  }

  return {
    node,
    open() {
      model = saver.start();
      open = true;
      choice = 'new';
      takenSaid = null;
      name.input.value = '';
      purpose.input.value = '';
      said.replaceChildren();
      taken.textContent = '';
      node.hidden = false;
      draw();
      name.input.focus({ preventScroll: true });
    },
    close,
    isOpen: () => open,
    busy: () => busy,
  };
}
