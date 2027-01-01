// The configuration area's sections of stage 3, registered after Printers in the list's order
// (the editing design's "The configuration area", rule 2): under "Filaments" a section for each
// filament (unit 3W1, with unit 3W3's screens of a profile among its screens), Add a filament (3W1),
// Import from Bambu Studio or Orca Slicer, then History (3W4). Landed by unit 3A so that no unit of stage 3 edits main.js or another unit's
// file: every factory is called here with the same `deps` and fills its own module; a factory that
// gives null (a stub not yet built) registers nothing.
//
// registerStage3Sections({registry, deps, make}):
//   registry  the area's section registry (src/config/sections.js)
//   deps      {api, store, clock, storage, panel, pageLine, saveFile, doc, printersList,
//             reloadConfiguration}: src/config/filaments/filament-sections.js says each
//   make      the factories, the real ones unless a test gives its own
import { createAddFilamentSection } from './filaments/add-filament.js';
import { createFilamentSections } from './filaments/filament-sections.js';
import { createHistorySection } from './history/history-section.js';
import { createProfileScreens } from './profiles/profile-screens.js';
import { createSlicerImportSection } from './slicer-import/slicer-import.js';

export const STAGE_3_FACTORIES = Object.freeze({
  profileScreens: createProfileScreens,
  filamentSections: createFilamentSections,
  addFilament: createAddFilamentSection,
  slicerImport: createSlicerImportSection,
  history: createHistorySection,
});

export function registerStage3Sections({ registry, deps, make = STAGE_3_FACTORIES }) {
  const profileScreens = make.profileScreens(deps) ?? {};
  const filaments = make.filamentSections({ ...deps, profileScreens });
  if (filaments) registry.registerEach(filaments);
  for (const section of [make.addFilament(deps), make.slicerImport(deps), make.history(deps)]) if (section) registry.register(section);
  return registry;
}
