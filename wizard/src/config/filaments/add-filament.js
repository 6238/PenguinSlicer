// The section Add a filament (the wider profile catalog's "In the configuration area": the search of
// the offered catalog filaments, Add in one save, the first new filament opened): unit 3W1 fills
// this module. Unit 3A landed it as a stub that gives no section, so src/config/stage-3.js
// registers nothing for it until 3W1 builds it.
//
// createAddFilamentSection(deps) gives the section {id: STAGE_3_SECTIONS.addFilament, label 'Add a
// filament', add: true, first: ADD_FILAMENT_SCREENS.search, screens}, or null. deps as
// filament-sections.js says.
export function createAddFilamentSection(deps = {}) {
  void deps;
  return null;
}
