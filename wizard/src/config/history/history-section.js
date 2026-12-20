// The section History (the editing design's "The history": Put back from a file, the entries newest
// first with Download and Put back, the lines as sentences): unit 3W4 fills this module. Unit 3A
// landed it as a stub that gives no section, so src/config/stage-3.js registers nothing for it until
// 3W4 builds it.
//
// createHistorySection(deps) gives the section {id: STAGE_3_SECTIONS.history, label 'History',
// apart: true, first: HISTORY_SCREENS.entries, screens}, or null. It writes the page's line
// config_file_chosen through deps.pageLine, saves a configuration file through deps.saveFile (a GET
// may name the Onshape group in its query, `group`, so a plain link downloads it), and opens the
// browser's file chooser on deps.doc. deps as src/config/filaments/filament-sections.js says.
export function createHistorySection(deps = {}) {
  void deps;
  return null;
}
