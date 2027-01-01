// The wiring of stage 3 that unit 3A landed so that no unit of stage 3 edits main.js or another
// unit's file (the plan's 3A): src/config/stage-3.js calls each unit's factory with the page's
// modules and registers what it gives after Printers, in the list's order (a filament's sections,
// Add a filament, the import, History), the profile's screens handed to the filaments' factory; each stub as
// landed gives nothing, so the area lists only Printers until its unit builds it; and main.js passes
// every argument a unit of stage 3 takes (read from its text, since main.js runs only in a browser,
// where the browser suite drives it whole).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { createSectionRegistry } from '../src/config/sections.js';
import { STAGE_3_FACTORIES, registerStage3Sections } from '../src/config/stage-3.js';
import { createFilamentSections } from '../src/config/filaments/filament-sections.js';

const SRC = join(dirname(fileURLToPath(import.meta.url)), '..', 'src');
const MAIN = readFileSync(join(SRC, 'main.js'), 'utf8');
const WIRING = readFileSync(join(SRC, 'config', 'wiring.js'), 'utf8');
const printers = { id: 'printers', label: 'Printers', first: 'list', screens: { list: () => {} } };
const DEPS = Object.freeze({
  api: {}, store: {}, clock: {}, storage: {}, panel: {}, printersList: {}, doc: {}, saveFile() {}, pageLine() {}, reloadConfiguration() {},
});

test('each factory is called with the page\'s modules, and what it gives is registered after Printers in the list\'s order', () => {
  const calls = [];
  const screens = { profile: () => {} };
  const make = {
    profileScreens: (deps) => { calls.push(['profileScreens', deps]); return screens; },
    filamentSections: (deps) => { calls.push(['filamentSections', deps]); return { id: 'filaments', sections: () => [{ id: 'filament_dpetg', label: 'PETG', first: 'filament', screens: { filament: () => {}, ...deps.profileScreens } }] }; },
    addFilament: (deps) => { calls.push(['addFilament', deps]); return { id: 'add_filament', label: 'Add a filament', add: true, first: 'search', screens: { search: () => {} } }; },
    slicerImport: (deps) => { calls.push(['slicerImport', deps]); return { id: 'slicer_import', label: 'Import', add: true, first: 'presets', screens: { presets: () => {} } }; },
    history: (deps) => { calls.push(['history', deps]); return { id: 'history', label: 'History', apart: true, first: 'entries', screens: { entries: () => {} } }; },
  };
  const registry = createSectionRegistry();
  registry.register(printers);
  registerStage3Sections({ registry, deps: DEPS, make });
  assert.deepEqual(registry.sections({}).map((s) => s.id), ['printers', 'filament_dpetg', 'add_filament', 'slicer_import', 'history']);
  assert.deepEqual(calls.map(([name]) => name), ['profileScreens', 'filamentSections', 'addFilament', 'slicerImport', 'history']);
  for (const [name, deps] of calls) {
    for (const key of Object.keys(DEPS)) assert.equal(deps[key], DEPS[key], `${name} is given ${key}`);
  }
  assert.equal(calls[1][1].profileScreens, screens);
  assert.ok('profile' in registry.section('filament_dpetg', {}).screens);
});

// (as landed by 3A every stub gave nothing; each unit's built factory now gives its section, and a
// stub still unbuilt gives null and registers nothing: unit 3W1 made this test read the factories
// rather than name the stubs, so that it holds whichever units are built)
test('the real factories: what each gives is registered after Printers in the list\'s order, a stub giving null registers nothing', () => {
  const read = { configuration: { filaments: [{ id: 'dpetg', name: 'PETG', profiles: [] }] } };
  const registry = createSectionRegistry();
  registry.register(printers);
  registerStage3Sections({ registry, deps: DEPS });
  const given = [STAGE_3_FACTORIES.addFilament(DEPS), STAGE_3_FACTORIES.slicerImport(DEPS), STAGE_3_FACTORIES.history(DEPS)].filter(Boolean).map((s) => s.id);
  const filaments = createFilamentSections({ ...DEPS, profileScreens: {} }).sections(read).map((s) => s.id);
  assert.deepEqual(registry.sections(read).map((s) => s.id), ['printers', ...filaments, ...given]);
  // History is built (unit 3W4): listed last
  assert.equal(given.at(-1), 'history');
  assert.equal(createFilamentSections(DEPS).id, 'filaments');
  assert.deepEqual(Object.keys(STAGE_3_FACTORIES), ['profileScreens', 'filamentSections', 'addFilament', 'slicerImport', 'history']);
});

// The text of one call in a file's text, from its opening to its closing parenthesis.
function callOf(name, text = MAIN) {
  const start = text.indexOf(`${name}(`);
  assert.ok(start >= 0, `${name} is called`);
  let depth = 0;
  for (let i = start + name.length; i < text.length; i += 1) {
    if (text[i] === '(') depth += 1;
    if (text[i] === ')') { depth -= 1; if (depth === 0) return text.slice(start, i + 1); }
  }
  throw new Error(`${name}'s call is not closed`);
}

test('main.js gives each module of stage 3 every argument its unit takes', () => {
  const wanted = {
    createConfiguration: ['root:', 'api', 'store', 'clock: realClock', 'storage', 'panel', 'printersList', 'doc: document', 'saveFile: saveLink', 'pageLine:', 'reports.pageLine(what, fields)'],
    createSettingsStep: ['api', 'report:', 'clock: realClock', 'storage', 'reloadConfiguration: (options) => panel.reloadConfiguration(options)'],
    createResult: ['takeWaiting'],
  };
  for (const [name, parts] of Object.entries(wanted)) {
    const call = callOf(name);
    for (const part of parts) assert.ok(call.includes(part), `${name} is given ${part}`);
  }
  // the Send step reads the line and its Slice again from result.changed(), one model of it
  assert.ok(!callOf('createSendStep').includes('takeWaiting'), 'the Send step is not given takeWaiting');
  assert.match(MAIN, /const takeWaiting = \(\) => opened\.then\(\(outcome\) => \(outcome\.opened && outcome\.takeWaiting \? outcome\.takeWaiting\(\) : false\)\);/);
});

test('config/wiring.js registers Printers first and gives stage 3 every module main.js gave it', () => {
  const call = callOf('registerStage3Sections', WIRING);
  for (const key of Object.keys(DEPS)) assert.ok(call.includes(key), `stage 3 is given ${key}`);
  assert.ok(WIRING.indexOf('registerStage3Sections({') > WIRING.indexOf('sections.register(createPrintersSection('), 'after Printers');
});
