// Which help text the help overlay shows (src/help/screen-help-choice.js; the documentation's details,
// "Which help text"): every screen the configuration area's sections register, advanced settings and
// every step has a help text of its own; no help text is unreachable; and the key follows the state.
// The screens are read from the sections the code registers (the Printers section with For
// download, and stage 3's sections made for a configuration), never from a list written here.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { CLAUDE_SCREENS, CLAUDE_SECTION, createClaudeSections } from '../src/config/claude/claude-section.js';
import { withForDownload, ADD_DOWNLOAD_SCREEN } from '../src/config/for-download.js';
import { createPrintersSection, PRINTERS_SCREENS } from '../src/config/printers/section.js';
import {
  ADD_FILAMENT_SCREENS, FILAMENT_SCREENS, HISTORY_SCREENS, SLICER_IMPORT_SCREENS, STAGE_3_SECTIONS, createSectionRegistry, filamentSectionId,
} from '../src/config/sections.js';
import { registerStage3Sections } from '../src/config/stage-3.js';
import { SCREEN_HELP_TEXTS } from '../src/help/screen-help-texts.js';
import { screenHelpFor, screenKeyOf } from '../src/help/screen-help-choice.js';
import { STEPS } from '../src/panel/steps.js';
import { createStore } from '../src/state.js';
import { builtInDefaultAnswer } from './fakes/front_server.js';

// Every (section, screen) the area can draw, as the code registers it.
function registeredScreens() {
  const registry = createSectionRegistry();
  registry.register(createPrintersSection({}));
  registerStage3Sections({ registry, deps: {} });
  const store = createStore();
  store.set({ claude: true });
  registry.registerEach(createClaudeSections({ store }));
  const out = [];
  for (const section of registry.sections(builtInDefaultAnswer('Quillmont Makers'))) {
    const whole = section.id === 'printers' ? withForDownload(section) : section;
    for (const screen of Object.keys(whole.screens)) out.push({ section: section.id, screen });
  }
  return out;
}

const state = (patch) => ({ ...createStore().get(), ...patch });
const holding = (key) => Object.entries(SCREEN_HELP_TEXTS).filter(([, t]) => t.screens.includes(key)).map(([id]) => id);

test('every screen the configuration area registers has exactly one help text naming it', () => {
  const screens = registeredScreens();
  assert.ok(screens.length >= 12, 'the registry was read');
  for (const at of screens) {
    const key = screenKeyOf(state({ configOpen: true, configScreen: at }));
    assert.equal(holding(key).length, 1, `${at.section}/${at.screen} (${key})`);
  }
});

test('the screens registered are the ones the sections name: the help texts cover them all', () => {
  const names = new Set(registeredScreens().map((s) => s.screen));
  for (const name of [...Object.values(PRINTERS_SCREENS), ADD_DOWNLOAD_SCREEN, ...Object.values(FILAMENT_SCREENS), ...Object.values(ADD_FILAMENT_SCREENS), ...Object.values(HISTORY_SCREENS)]) {
    assert.ok(names.has(name), name);
  }
});

test('advanced settings and every step have exactly one help text', () => {
  assert.equal(holding('advanced').length, 1);
  for (const step of STEPS) assert.equal(holding(`step:${step.id}`).length, 1, step.id);
});

test('no help text is unreachable: each screen key it names is one the panel can be on', () => {
  const keys = new Set([
    ...registeredScreens().map((at) => screenKeyOf(state({ configOpen: true, configScreen: at }))),
    'advanced',
    ...STEPS.map((s) => `step:${s.id}`),
  ]);
  for (const [id, text] of Object.entries(SCREEN_HELP_TEXTS)) {
    assert.ok(text.screens.length > 0, id);
    for (const key of text.screens) assert.ok(keys.has(key), `${id}: ${key}`);
  }
});

test('the key: the configuration area first, then advanced settings, then the step', () => {
  const filament = filamentSectionId('dpetg');
  assert.equal(screenKeyOf(state({ step: 'layout' })), 'step:layout');
  assert.equal(screenKeyOf(state({ step: 'settings', advanced: true })), 'advanced');
  assert.equal(screenKeyOf(state({ step: 'settings', advanced: true, configOpen: true, configScreen: { section: filament, screen: FILAMENT_SCREENS.profileAdvanced } })), 'config:filament/profile_advanced');
  assert.equal(screenKeyOf(state({ configOpen: true, configScreen: { section: STAGE_3_SECTIONS.history, screen: HISTORY_SCREENS.entries } })), 'config:history/entries');
  assert.equal(screenKeyOf(state({ configOpen: true, configScreen: { section: 'printers', screen: ADD_DOWNLOAD_SCREEN } })), 'config:printers/add_download');
  // the area open before it tells its screen: its first section's first screen
  assert.equal(screenKeyOf(state({ configOpen: true, configScreen: null })), 'config:printers/list');
  // a configScreen left over from a closed area is not read
  assert.equal(screenKeyOf(state({ step: 'send', configOpen: false, configScreen: { section: 'printers', screen: 'pair' } })), 'step:send');
});

// Every one of the screens to the help id it shows: a swap of two help texts' `screens`
// lines (each still holding exactly one screen, so every coverage test above passes) fails here.
const area = (section, screen) => state({ configOpen: true, configScreen: { section, screen } });
const PAIRING = [
  [state({ step: 'parts' }), 'step-parts'],
  [state({ step: 'settings' }), 'step-settings'],
  [state({ step: 'layout' }), 'step-layout'],
  [state({ step: 'preview' }), 'step-preview'],
  [state({ step: 'send' }), 'step-send'],
  [state({ step: 'settings', advanced: true }), 'advanced-settings'],
  [area('printers', PRINTERS_SCREENS.list), 'config-printers'],
  [area('printers', PRINTERS_SCREENS.printer), 'config-printer'],
  [area('printers', PRINTERS_SCREENS.connector), 'config-connector'],
  [area('printers', PRINTERS_SCREENS.pair), 'config-pair'],
  [area('printers', PRINTERS_SCREENS.add), 'config-add-printer'],
  [area('printers', ADD_DOWNLOAD_SCREEN), 'config-add-download'],
  [area(filamentSectionId('dpetg'), FILAMENT_SCREENS.section), 'config-filament'],
  [area(filamentSectionId('dpetg'), FILAMENT_SCREENS.profile), 'config-profile'],
  [area(filamentSectionId('dpetg'), FILAMENT_SCREENS.addProfile), 'config-add-profile'],
  [area(filamentSectionId('dpetg'), FILAMENT_SCREENS.profileAdvanced), 'config-profile-advanced'],
  [area(STAGE_3_SECTIONS.addFilament, ADD_FILAMENT_SCREENS.search), 'config-add-filament'],
  [area(STAGE_3_SECTIONS.slicerImport, SLICER_IMPORT_SCREENS.presets), 'config-slicer-import'],
  [area(STAGE_3_SECTIONS.history, HISTORY_SCREENS.entries), 'config-history'],
  [area(CLAUDE_SECTION, CLAUDE_SCREENS.connections), 'config-claude'],
];

test('each of the screens shows its own help text', () => {
  assert.equal(PAIRING.length, Object.keys(SCREEN_HELP_TEXTS).length, 'one row for every help text');
  assert.equal(new Set(PAIRING.map(([, id]) => id)).size, PAIRING.length, 'no help text twice');
  for (const [at, id] of PAIRING) assert.equal(screenHelpFor(at, SCREEN_HELP_TEXTS)?.id, id, `${screenKeyOf(at)} shows ${id}`);
});

test('the help text chosen for a state, and the falls for a key no help text holds', () => {
  const texts = SCREEN_HELP_TEXTS;
  assert.equal(screenHelpFor(state({ step: 'parts' }), texts).id, 'step-parts');
  assert.equal(screenHelpFor(state({ step: 'settings', advanced: true }), texts).id, 'advanced-settings');
  assert.equal(screenHelpFor(state({ configOpen: true, configScreen: { section: 'printers', screen: 'pair' } }), texts).id, 'config-pair');
  assert.equal(screenHelpFor(state({ configOpen: true, configScreen: { section: filamentSectionId('dpla'), screen: 'filament' } }), texts).text, texts['config-filament']);
  // a screen of the area no help text names: the Printers list's
  assert.equal(screenHelpFor(state({ configOpen: true, configScreen: { section: 'made_up', screen: 'one' } }), texts).id, 'config-printers');
  // outside the area, a key no help text holds falls to the step's
  const withoutAdvanced = Object.fromEntries(Object.entries(texts).filter(([id]) => id !== 'advanced-settings'));
  assert.equal(screenHelpFor(state({ step: 'settings', advanced: true }), withoutAdvanced).id, 'step-settings');
  // nothing to show at all: null
  assert.equal(screenHelpFor(state({ step: 'parts' }), {}), null);
});
