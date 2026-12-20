// A profile's screen, its advanced settings in the area, and Add a profile (profiles an Onshape group
// makes for itself, "A profile's screen and its advanced settings"): unit 3W3 fills this module, after
// unit 3W2's advanced settings, whose rows and controls it takes. Unit 3A landed it as a stub that
// gives no screen.
//
// createProfileScreens(deps) gives the screens a filament's section holds beside its own (3W1's
// filament-sections.js puts them among its screens): {[FILAMENT_SCREENS.profile]: draw,
// [FILAMENT_SCREENS.addProfile]: draw, [FILAMENT_SCREENS.profileAdvanced]: draw}, each
// draw(host, {filament, profile?}) with the configuration's ids. A profile's advanced settings put
// their groups of settings in the list's place with host.groups (src/config/sections.js). deps as
// src/config/filaments/filament-sections.js says.
export function createProfileScreens(deps = {}) {
  void deps;
  return {};
}
