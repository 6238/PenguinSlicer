// The configuration area put together: its registry of sections, Printers first, then those of
// stage 3, and the area itself. main.js makes one call here with the page's modules, so that
// nothing about the configuration area is decided in main.js
// (docs/plans/2027-01-01-printer-choice-plan.md, "What the units share").
//
// createConfiguration({root, api, store, clock, storage, panel, printersList, doc, saveFile, pageLine})
//   gives {sections, area}: the registry (sections.js) and the area (area.js).
import { createConfigArea } from './area.js';
import { createClaudeSections } from './claude/claude-section.js';
import { createPrintersSection } from './printers/section.js';
import { createSectionRegistry } from './sections.js';
import { registerStage3Sections } from './stage-3.js';

export function createConfiguration({ root, api, store, clock, storage, panel, printersList, doc, saveFile, pageLine }) {
  const sections = createSectionRegistry();
  // the Printers section asks the list again after each of its writes
  sections.register(createPrintersSection({ api, store, clock, printersList }));
  // under "Filaments" a section for each filament with its profiles' screens, Add a filament, then
  // History (stage-3.js), all given the same modules
  registerStage3Sections({
    registry: sections,
    deps: {
      api, store, clock, storage, panel, printersList, doc, saveFile, pageLine,
      reloadConfiguration: (options) => panel.reloadConfiguration(options),
    },
  });
  // last, and the user's own whichever configuration is shown: Claude, for who may use it
  sections.registerEach(createClaudeSections({ api, store, clock, doc }));
  const area = createConfigArea({ root, registry: sections, store, api, clock, storage, panel });
  return { sections, area };
}
