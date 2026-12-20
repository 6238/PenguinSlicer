// A filament's section, one for each filament of the Onshape group (the editing design's "A
// filament's section"; the wider profile catalog's lost and no-longer-offered marks): unit 3W1
// fills this module. Unit 3A landed it as a stub whose provider lists no section, registered by
// src/config/stage-3.js, so the area lists nothing more until 3W1 builds it.
//
// createFilamentSections(deps) gives a provider of sections (src/config/sections.js): {id:
// STAGE_3_SECTIONS.filaments, sections(read)}, read being the area's configuration as last read or
// null. Each section it makes: id filamentSectionId(<filament id>), label the filament's name, the
// first with heading "Filaments", first FILAMENT_SCREENS.section, and among its screens
// deps.profileScreens (3W3's, src/config/profiles/profile-screens.js), each drawn as
// draw(host, {filament: <filament id>, profile: <profile id>, …}).
//
// deps (every factory of stage 3 is given the same; each takes what it needs):
//   api, store, clock, storage, panel   the page's own modules
//   pageLine(what, fields)              the page's lines (reports.pageLine)
//   saveFile(href, name)                the browser saves the answer to href (seams/download.js)
//   doc                                 the document (a file input's, a menu's)
//   printersList                        the printers list (printer.js), refresh() after a change
//   reloadConfiguration(options)        the page reads the configuration again; {ownSave: true}
//                                       after a save of the user's own, taken at once (opening.js)
//   profileScreens                      (for this factory only) 3W3's screens of a profile
import { STAGE_3_SECTIONS } from '../sections.js';

export function createFilamentSections(deps = {}) {
  void deps;
  return { id: STAGE_3_SECTIONS.filaments, sections: () => [] };
}
