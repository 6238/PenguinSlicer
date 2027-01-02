// What the panel shows, in one place: the step, who the user is, the configuration in use and its
// name, the table of settings, the plate summary's figures. Each change is
// told to every listener at once, so that every part of the panel is drawn from the same state.
// It lives in the page's memory only: the record of the user's work is the browser's storage
// (storage.js), which opening.js keeps in step with it.
//   step          'parts', 'settings', 'layout', 'preview' or 'send'
//   user          {id, name} from /api/me, or null before it is read
//   groups        the user's Onshape groups from /api/me, [] before it is read
//   configurations every configuration of the user's, [{id, name}] in the front server's order
//                 (configurations.js), [] before /api/me is read
//   claude        whether the user may use PenguinSlicer through Claude, from /api/me
//   lastPrinters  the printer ids new parts start on, the first still listed: that of the user's
//                 last accepted send, or, until the front server has one, this browser's own records
//                 of before (opening.js)
//   group         the id of the configuration in use, that of the plate's target (plate-target.js
//                 keeps the two together), or null before /api/me is read. It may change at any time
//   plateId       the tab's plate's plate_id, or null before the storage is opened
//   configuration the configuration document from /api/configuration, or null
//   configurationOf the id of the configuration `configuration` is of, or null: another than
//                 `group` while the one in use is read, or waits beside the sliced parts
//                 (configurations.js's configurationComing)
//   configSource  its `source`, 'group' or 'default', or null
//   configName    the configuration's `name`, or null
//   downloadPrinters the printer types for download of every configuration, [{printer, nozzle_flow,
//                 configuration}], from GET /api/configurations; null before it is read and against
//                 a front server of before
//   configurationFor the printer type and nozzle ({printer, nozzle_flow}) the configuration is
//                 worked out for (opening.js), which slicing.js holds against `plate.sliceFor`
//   settingsTable the table of settings from /api/settings-table, or null
//   printer       the table's catalog entry of the configuration's printer (its printable area
//                 and height), or null
//   plate         {parts, instances, arriving, arrivingInstances, filament, filamentFull, profile,
//                 changes}: parts and instances count the parts that have arrived, arriving and
//                 arrivingInstances those still arriving (parts.js)
//                 changes, the change details' lines (settings.js); from several printers also
//                 target, nozzle, nozzlePreselected, sliceFor and targetGone, the plate's target,
//                 the nozzle chosen, whether that nozzle is preselected (the nozzle chosen by
//                 default, following the target printer's report until the user picks one), the
//                 printer type and nozzle sliced for, and a target that went ({name, by}),
//                 and the build plate (buildPlate, buildPlateFor, buildPlates, buildPlateReplaced and
//                 buildPlatePicked, build-plate.js's),
//                 which plate-target.js keeps in step with the stored plate (a step that changes
//                 the target writes {target, nozzle, targetGone: null} here, and `group` beside
//                 `plate`); replaced ({name, filament, profile, now: {filament, profile}} or null,
//                 in memory only), what the configuration just taken with the printer `name` did
//                 not have and what was chosen in its place, until the next choice (opening.js);
//                 and the Send step's (sending.js), in memory only: laidOutFor ({name, fromName,
//                 from: {target, nozzle, group}}, the Layout step's line after Lay out for, until a
//                 sliced file is made) and heldTarget (a printer chosen whose printer type lacks the
//                 nozzle chosen, held until Change settings, which the summary names)
//   advanced      whether advanced settings is open, over the Settings step (settings.js)
//   layoutProblem the Layout step's first problem, which holds Next, or null
//   layoutChecking whether the plate's instances wait for their first check (the stored plate's,
//                 from the opening until its check answers), which holds Next (layout.js)
//   sliced        whether the plate has a sliced file
//   sliceRunning  whether a slice of the plate runs: the slicing card follows one, but not while it
//                 only waits for parts still arriving (result.js keeps it; configuration.js's
//                 waitsForSlice reads it beside `sliced`)
//   expired       whether the plate's sliced file has expired, the expired message shown in place of
//                 the result and of Send (slicing.js)
//   printerStatus the plate's printer as GET /api/printer last gave it (printer.js), from
//                 phase 5: null before the first answer; else {offered, printer, answeredAt}, offered
//                 false when the front server has no printer requests (phase 2: no icon), printer
//                 the printer object or null when none could be shown (the grey dot and "…"),
//                 answeredAt the moment the answer arrived, on the page's clock. Not the `printer`
//                 above, which is the configuration's printer model from the catalog
//   printers      the printers list over every configuration of the user's as GET /api/printers last
//                 gave it (printer.js's createPrintersList fills it): null before the
//                 first answer; else {printers, connectors, additions, removed, answeredAt, slice,
//                 before}, the first four the answer's lists as given, each item with its
//                 `configuration` (printers by the page's
//                 rules: kept until two answers lack one, dropped at once when listed under
//                 `removed` or refused delivery.printer_was_removed), answeredAt the moment the
//                 answer arrived, on the page's clock, slice the sliced plate it was asked with
//                 (each printer's `for_plate` is for it) or null, before true against a front
//                 server of before, whose GET /api/printer printer is the list's one printer
//                 Read from GET /api/printers, `printerStatus` is the status of the plate's target
//                 printer (`plate.target.printer`), else of the first supported printer by name
//   catalogEntries the catalog entries' answer for the configuration (opening.js), whose fits say
//                 which printer types and nozzles each catalog filament fits
//   settingsHeld  the Settings step's sentence that holds Next, or null (settings-watch.js)
//   configOpen    whether the configuration area is open over the panel (config/area.js sets it;
//                 the printer-status icon moves into its band while it is)
//   configDirty   whether a form of the configuration area has changes not saved, or a save of it no
//                 answer yet, the area open or closed (config/area.js
//                 sets it; reloading.js waits while it is true)
//   configScreen  the screen the configuration area draws, {section, screen} (config/area.js tells
//                 it at each draw), or null while it is closed: the help overlay's choice of help
//                 text reads it (help/screen-help-choice.js)
//   screenHelpOpen whether the help overlay is open (help/screen-help-overlay.js); reloading.js
//                 waits while it is true
//   configurationWaiting  a newer configuration, or that of another printer just chosen, read and not
//                 taken, {revision, default_version, configuration, missing, ids,
//                 catalog_filament}, `configuration` its id, or null; for another printer's, what of
//                 the plate's filament and profile it does not have (`missing`, configuration.js's
//                 missingFrom), its ids of them and the catalog filament of its filament (stage 3, the editing design's "A plate that is open"): opening.js holds it
//                 back while configuration.js's waitsForSlice says so (unit 3W5 fills that rule),
//                 and takes it with takeWaiting()
export const EMPTY_PRINTERS = Object.freeze({ printers: [], connectors: [], additions: [], removed: [], answeredAt: null, slice: null, before: false });

export function createStore() {
  let state = {
    step: 'parts',
    user: null,
    groups: [],
    configurations: [],
    claude: false,
    lastPrinters: [],
    group: null,
    plateId: null,
    configuration: null,
    configurationOf: null,
    downloadPrinters: null,
    configSource: null,
    configName: null,
    configurationFor: null,
    settingsTable: null,
    printer: null,
    plate: { parts: 0, instances: 0, arriving: 0, arrivingInstances: 0, filament: null, filamentFull: null, profile: null, changes: [] },
    advanced: false,
    layoutProblem: null,
    layoutChecking: false,
    sliced: false,
    sliceRunning: false,
    expired: false,
    printerStatus: null,
    printers: null,
    configurationWaiting: null,
    configScreen: null,
    screenHelpOpen: false,
  };
  const listeners = new Set();
  return {
    get: () => state,
    set(patch) {
      const before = state;
      state = { ...state, ...patch, plate: { ...state.plate, ...(patch.plate ?? {}) } };
      for (const listener of listeners) listener(state, before);
    },
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
  };
}
