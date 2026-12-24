// A fake of the configuration area's host (src/config/sections.js), for testing a section's
// screens without the area's frame: it records every call, keeps the one form a screen gives it,
// and lets a test press what the frame would draw (back, the foot's Save and Revert, a
// confirmation's answers).
//
//   const host = new FakeConfigHost({context});
//   host.draw(section, screenId, params)   draws a screen of a section in this host
//   host.calls                             [{method, args}], in order
//   host.titleText, host.line, host.backLabel, host.formSpec, host.confirmation, host.told, host.refusals, host.opened,
//   host.groupsSpec                        what the screen last gave groups() (null after draw())
//   host.chooseGroup(id)                   an item of those groups chosen
//   host.pressBack()                       the back button
//   await host.pressSave()                 the foot's Save: the form's save(), when dirty and valid
//   host.pressRevert()                     the foot's Revert
//   host.answer(yes)                       answers the confirmation shown
import { HOST_METHODS } from '../../src/config/sections.js';

export class FakeConfigHost {
  constructor({ context = {} } = {}) {
    this.context = context;
    this.calls = [];
    this.element = { children: [], textContent: '' };
    this.titleText = null;
    this.line = null;
    this.backLabel = null;
    this.backOpen = null;
    this.formSpec = null;
    this.changes = 0;
    this.confirmation = null;
    this.told = [];
    this.refusals = [];
    this.opened = [];
    this.screen = null;
    this.groupsSpec = null;
  }

  note(method, args) { this.calls.push({ method, args }); }

  body() { this.note('body', []); return this.element; }
  title(text, line = null) { this.note('title', [text, line]); this.titleText = text; this.line = line; }
  // {keep: true}: the area's back keeps the form and calls open({kept: true}) without its guard
  back(label, open, { keep = false } = {}) {
    this.note('back', [label]);
    this.backLabel = label;
    this.backOpen = keep ? () => open({ kept: true }) : open;
  }
  form(spec) { this.note('form', [spec]); this.formSpec = spec; }
  changed() { this.note('changed', []); this.changes += 1; }
  confirm(spec) { this.note('confirm', [spec]); this.confirmation = spec; }
  open(section, screen, params = {}) { this.note('open', [section, screen, params]); this.opened.push({ section, screen, params }); }
  tell(message) { this.note('tell', [message]); this.told.push(message); }
  refused(refusal) { this.note('refused', [refusal]); this.refusals.push(refusal); }
  during(work) { this.note('during', []); return work(); }
  // a profile's advanced settings: its groups in the list's place (unit 3A); null puts the sections back
  groups(spec) { this.note('groups', [spec]); this.groupsSpec = spec ?? null; }

  // chooses an item of the groups shown, as a click on it in the list or the band's menu would
  chooseGroup(id) { if (this.groupsSpec) this.groupsSpec.choose(id); }

  draw(section, screenId = section.first, params = {}) {
    if (this.screen && typeof this.screen.close === 'function') this.screen.close();
    this.groupsSpec = null;
    this.screen = section.screens[screenId](this, params) ?? null;
    return this.screen;
  }

  pressBack() { if (this.backOpen) this.backOpen(); }
  async pressSave() {
    if (!this.formSpec || !this.formSpec.dirty() || !this.formSpec.valid()) return false;
    return this.formSpec.save();
  }
  pressRevert() { if (this.formSpec) this.formSpec.revert(); }
  answer(yes) {
    const spec = this.confirmation;
    this.confirmation = null;
    if (yes && spec && spec.onYes) return spec.onYes();
    return undefined;
  }
}

// Every method the interface names is a method of the fake.
export const FAKE_HOST_METHODS = HOST_METHODS.filter((m) => typeof FakeConfigHost.prototype[m] === 'function');
