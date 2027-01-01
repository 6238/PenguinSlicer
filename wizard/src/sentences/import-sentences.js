// The sentences of the import from Bambu Studio or Orca Slicer (src/config/slicer-import/), part of the
// page's text table (../sentences.js re-exports every export here, with `export *`, which drops a
// name two files export: every key is prefixed IMPORT_). Each sentence is held to the wording rules by
// tests/sentences-rules.test.js. "Preset" is both programs' own word for what the user exports.

const counted = (n, one, many) => `${n} ${n === 1 ? one : many}`;

export const IMPORT_LABEL = 'Import from Bambu Studio or Orca Slicer';
export const IMPORT_LINE = (group) => `Your own filament and process presets, for ${group}`;
export const IMPORT_CHOOSE = 'Choose files';
export const IMPORT_CHOOSE_OTHERS = 'Choose other files';
export const IMPORT_READING = 'Reading the presets…';
export const IMPORT_ADD = 'Add';
export const IMPORT_LEAVE = `Leave ${IMPORT_LABEL}? What you chose is not kept.`;

// ---- the presets that can be added
export const IMPORT_FILAMENTS = 'Filaments';
export const IMPORT_PROFILES = 'Profiles';
export const IMPORT_NAME = 'Name';
export const IMPORT_TARGET = 'Filament';
export const IMPORT_TAKE = (name) => `Add ${name}`;
export const IMPORT_BASED_ON = (parent) => `Based on ${parent}`;
// (a parent Bambu Studio names and PenguinSlicer's catalog holds under another name)
export const IMPORT_USED = (used, parent) => `The other settings come from PenguinSlicer's filament ${used}. They can differ from those of ${parent}.`;
export const IMPORT_TAKEN =(n) => `${counted(n, 'changed setting', 'changed settings')} taken.`;
export const IMPORT_LAYERS = (layers, mm) => `${layers} layers, ${mm} mm.`;
export const IMPORT_LAYERS_NEAREST = (layers, mm, own) => `${layers} layers, ${mm} mm, the nearest to the preset's ${own} mm.`;
export const IMPORT_PURPOSE = (parent) => (parent ? `Imported, based on ${parent}` : 'Imported from Bambu Studio or Orca Slicer');
export const IMPORT_PROFILES_AT_MOST = (filament) => `${filament} holds at most 20 profiles.`;
// (another user removed the filament a profile was to go under, seen at a conflict)
export const IMPORT_TARGET_GONE = (name) => `Another user removed the filament of ${name}. Choose another.`;

// ---- the changed settings not taken, by why: the settings' labels, and for a filament's type the
// catalog filament's
export const IMPORT_NOT_TAKEN = {
  gcode: (labels) => `Not taken, because PenguinSlicer does not accept custom G-code: ${labels}.`,
  script: (labels) => `Not taken, because PenguinSlicer runs no post-processing scripts: ${labels}.`,
  nozzle: (labels) => `Not taken, because PenguinSlicer sets these from the nozzle and the layers: ${labels}.`,
  high_flow: (labels) => `PenguinSlicer uses the value for a standard nozzle on every nozzle. The value for a High Flow nozzle is not taken: ${labels}.`,
  value: (labels) => `Not taken, because PenguinSlicer does not accept the value: ${labels}.`,
  material: (type, material) => `The type ${type} is not taken. PenguinSlicer slices this filament as ${material}.`,
  unknown: (labels) => `Not taken, because PenguinSlicer has no such setting: ${labels}.`,
};
export const IMPORT_AND_MORE = (labels, more) => `${labels}, and ${more} more`;

// ---- what cannot be added
export const IMPORT_REFUSED_HEADING = 'Cannot be added';
export const IMPORT_REFUSED_PRINTER = 'A printer preset. Add printers in the Printers section.';
export const IMPORT_REFUSED_PARENT = (parent) => `Based on ${parent}, which PenguinSlicer does not have.`;
export const IMPORT_REFUSED_FILAMENT_ALONE = 'Based on no other preset, and no filament of PenguinSlicer\'s catalog matches its vendor and type.';
export const IMPORT_REFUSED_PRINT_ALONE = 'Based on no other preset, and for no printer PenguinSlicer has.';
export const IMPORT_REFUSED_NOT_A_PRESET = 'Not a preset of Bambu Studio or Orca Slicer.';

// ---- a file that could not be read
export const IMPORT_FILE_FAULTS = {
  kind: 'Not a file PenguinSlicer can import. Choose a .json, .zip, .bbscfg, .bbsflmt, .orca_printer or .orca_filament file.',
  unreadable: 'The browser could not read the file. Choose it again.',
  damaged: 'The file is damaged or incomplete. Export it again.',
  locked: 'The file is locked with a password. Export it again without one.',
  too_large: 'The file is too large, or the files chosen are too large together. Import fewer presets at once.',
  empty: 'The file holds no presets.',
};

// ---- a request or the save refused
export const IMPORT_TRY_AGAIN = 'PenguinSlicer could not look up these presets.';
export const IMPORT_TRY_AGAIN_TODO = 'Choose the files again in a few minutes.';
// (a fault of the page itself, or a browser without what the reading needs)
export const IMPORT_NOT_READ = 'PenguinSlicer could not read these files.';
export const IMPORT_NOT_READ_TODO = 'Choose other files, or update the browser and try again.';
export const IMPORT_SAVE_REFUSED = (preset, setting) => (setting
  ? `PenguinSlicer does not accept the setting ${setting} of ${preset}, so nothing was added.`
  : `PenguinSlicer does not accept ${preset}, so nothing was added.`);
export const IMPORT_SAVE_REFUSED_TODO = 'Clear its tick, then press Add again.';
