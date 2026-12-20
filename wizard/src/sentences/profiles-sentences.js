// Unit 3W3's sentences (a profile's screen, What it changes, Drop this setting, the example line, its
// advanced settings, Add a profile, Remove this profile), part of the page's text table
// (../sentences.js re-exports every export here, with `export *`, which drops a name two files
// export: prefix a generic key, PROFILES_…). Each sentence is held to the wording rules by
// tests/sentences-rules.test.js; its words are the specs' where they quote one (profiles an Onshape
// group makes for itself, "A profile's screen and its advanced settings", and its details' "A
// profile's screen", "A profile's advanced settings" and "Add a profile"; the mockup's profile,
// profile-lost, profile-gflex, profile-remove, profile-adv and add-profile screens). The sentences
// 3W2 already holds (a taken name, a setting lost to a profile, "Also set by") are imported from
// advanced-sentences.js where they are used, never defined twice.

// ---- a profile's screen: its title's line, its fields and What it changes
export const PROFILES_OF = (filament) => `Profile of ${filament}`;
export const PROFILES_NAME = 'Name';
export const PROFILES_PURPOSE = 'What it is for';
export const PROFILES_LAYERS = 'Layers';
export const PROFILES_NAME_LENGTH = 'A name has 1 to 40 characters.';
export const PROFILES_PURPOSE_LENGTH = 'What it is for has 1 to 120 characters.';
export const PROFILES_CHANGES = 'What it changes';
export const PROFILES_NOTHING_YET = (alias) => `Nothing yet: Orca's print settings and ${alias}'s values as they are.`;
// a saved setting PenguinSlicer no longer has ("Pressure advance model 0.02 (filament): a setting
// PenguinSlicer no longer has."), named by Orca's name, since the table no longer holds its label;
// and a saved value PenguinSlicer no longer takes
export const PROFILES_SETTING_LOST = (setting, value, filament) => `${setting} ${value}${filament ? ' (filament)' : ''}: a setting PenguinSlicer no longer has.`;
export const PROFILES_VALUE_REFUSED = (setting, value) => `${setting} ${value}: a value PenguinSlicer no longer takes.`;
export const PROFILES_DROP = 'Drop this setting';
export const PROFILES_DROPPED = (setting) => `${setting} is dropped when you save.`;
export const PROFILES_KEEP = 'Keep it';
export const PROFILES_EDIT_ADVANCED = 'Edit advanced settings';
// the quiet example: on the Onshape group's first printer with its fitted nozzle, or the built-in
// default's printer type and nozzle
export const PROFILES_EXAMPLE = (on, profile, process) => `For example, ${on}, ${profile} prints with Orca's ${process} and these changes.`;
export const PROFILES_ON_PRINTER = (printer, nozzle) => `on ${printer} with a ${nozzle} nozzle`;
export const PROFILES_ON_DEFAULT = 'on a Bambu Lab H2S with a 0.6 mm High Flow nozzle';
// Remove this profile, off for the filament's only profile, and its question in place of the foot
export const PROFILES_REMOVE = 'Remove this profile';
export const PROFILES_ONLY = (filament) => `${filament} needs at least one profile.`;
export const PROFILES_REMOVE_QUESTION = (profile, filament, first) => `Remove ${profile} from ${filament}? Parts set to print with it change to ${first}, the first profile of ${filament}.`;
export const PROFILES_REMOVE_YES = 'Remove';

// ---- a profile's advanced settings in the configuration area
export const PROFILES_ADVANCED = 'Advanced settings';
export const PROFILES_ADVANCED_LINE = (profile, filament) => `Profile ${profile} of ${filament}`;
export const PROFILES_BASED_ON_PRINT = "Based on Orca's print settings for this profile's layers on the printer and nozzle chosen.";
export const PROFILES_BASED_ON_FILAMENT = (alias) => `Based on ${alias}.`;
// the line under a changed value, with Reset: Orca's value, "for both flows" on a per-flow row
export const PROFILES_ORCA_VALUE = (value) => `Orca's value ${value}`;
export const PROFILES_ORCA_VALUE_BOTH = (value) => `Orca's value ${value} for both flows`;
export const PROFILES_RESET_TO = (setting, value) => `Reset ${setting} to Orca's value ${value}`;
// a per-flow row's two fields
export const PROFILES_STANDARD = 'Standard';
export const PROFILES_HIGH_FLOW = 'High Flow';
export const PROFILES_FLOW_FIELD = (setting, flow) => `${setting}, ${flow === 'high_flow' ? 'High Flow nozzle' : 'standard nozzle'}`;
// a typed value that is not a figure, in a number's row
export const PROFILES_IS_A_NUMBER = (setting, example) => `${setting} is a number, such as ${example}.`;

// ---- Add a profile, a task of the filament's section
export const PROFILES_ADD = 'Add a profile';
export const PROFILES_ADD_LINE = (filament) => `A new profile of ${filament}`;
export const PROFILES_START_FROM = 'Start from';
export const PROFILES_STARTS_WITH = (profile) => `The new profile starts with the layers and changes of ${profile}. Change them on its screen.`;
export const PROFILES_ADD_BUTTON = 'Add profile';
