// Unit 3W2's sentences (advanced settings' two tabs, the Filament tab, the per-flow line, the
// temperature note, Save as profile, the refusal before submitting), part of the page's text table
// (../sentences.js re-exports every export here, with `export *`, which drops a name two files
// export: prefix a generic key, ADVANCED_…). Each sentence is held to the wording rules by
// tests/sentences-rules.test.js; its words are the specs' where they quote one (profiles an Onshape
// group makes for itself, "Advanced settings", "Save as profile", "When things fail"; its details'
// "What a user sees: the wizard"; the mockup's adv, adv-filament, adv-save and save-as-conflict).

// ---- the two tabs, their counts and their first lines
export const ADVANCED_TAB_PRINT = 'Print settings';
export const ADVANCED_TAB_FILAMENT = 'Filament';
// a tab with its count when it has changes: "Filament · 1 changed"
export const ADVANCED_TAB_COUNT = (label, count) => (count ? `${label} · ${count} changed` : label);
// the Print settings tab's first line names the Orca print settings the Layers took, the Filament
// tab's the catalog filament
export const ADVANCED_BASED_ON = (name) => `Based on ${name}`;
// the Filament tab while its values are being read
export const ADVANCED_FILAMENT_READING = 'Reading the filament settings…';

// ---- the Filament tab's rows
// The end of a filament setting's line in the changes box: "Nozzle temperature 240 °C (filament)".
export const ADVANCED_FILAMENT_MARK = ' (filament)';
// Someone else's value, for a setting that may be left to it (Orca's nullable settings), by the
// table's nil_label; and the choice beside it of a value of the setting's own.
export const ADVANCED_NIL_LABELS = Object.freeze({ printer: "Printer's value", process: "Print settings' value" });
export const ADVANCED_OWN_VALUE = 'Its own value';
// Under a changed setting kept for each flow, on the plate: the change is for the nozzle chosen's flow.
export const ADVANCED_FLOW_ONLY = (flow, profile) => (flow === 'high_flow'
  ? `For a High Flow nozzle. Set the standard nozzle's in ${profile}'s advanced settings in the configuration.`
  : `For a standard nozzle. Set the High Flow nozzle's in ${profile}'s advanced settings in the configuration.`);
// Under a nozzle temperature the user or the profile changed, outside the recommended range.
export const ADVANCED_TEMPERATURE_OUTSIDE = (value, low, high, alias) => `${value} °C is outside the ${low} to ${high} °C that ${alias} recommends.`;
// A figure typed past the table's greatest value (PenguinSlicer's ceilings among them), as typed.
export const ADVANCED_AT_MOST = (label, max, typed) => `${label} must be at most ${max}, not ${typed}.`;
// The filament settings a built-in default profile sets that the page does not offer, read-only.
export const ADVANCED_ALSO_SET_BY = (profile) => `Also set by ${profile}`;

// ---- the Settings step: a profile that sets a filament setting for the other flow only
// ("Warm sets the nozzle temperature for a High Flow nozzle only. On a 0.6 mm standard nozzle it
// prints Generic PETG's."); `nozzle` is the nozzle chosen in words, "0.6 mm standard"
export const ADVANCED_PROFILE_FLOW_ONLY = (profile, setting, flow, nozzle, alias) =>
  `${profile} sets the ${setting} for ${flow === 'high_flow' ? 'a High Flow nozzle' : 'a standard nozzle'} only. On a ${nozzle} nozzle it prints ${alias}'s.`;

// ---- Save as profile
export const ADVANCED_SAVE_AS_PROFILE = 'Save as profile';
export const ADVANCED_NEW_PROFILE_FOR = (filament) => `New profile for ${filament}`;
export const ADVANCED_REPLACE_PROFILE = (profile) => `Replace ${profile}`;
export const ADVANCED_PROFILE_NAME = 'Name';
export const ADVANCED_PROFILE_PURPOSE = 'What it is for';
export const ADVANCED_TAKES_LAYERS = (profile, layers) => `It takes ${profile}'s layers, ${layers}, and serves every printer and nozzle.`;
export const ADVANCED_SAVED_FOR_FLOW = (flow) => `Filament settings are saved for ${flow === 'high_flow' ? 'a High Flow nozzle' : 'a standard nozzle'}.`;
export const ADVANCED_NOT_SAVED_FOLLOWS_NOZZLE = 'Layer height and line widths are not saved. They follow the nozzle and the layers.';
export const ADVANCED_NAME_TAKEN = (filament, name) => `${filament} already has a profile named ${name}. Choose another name.`;
// (`group` null for the user's own configuration, Only me)
export const ADVANCED_SAVED_NEW = (name, filament, group) => (group === null
  ? `Saved ${name} for ${filament}.`
  : `Saved ${name} for ${filament}. Everyone in ${group} can now choose it.`);
export const ADVANCED_SAVED_REPLACED = (profile) => `Saved the new settings of ${profile}.`;
// When another user saved first, in the dialog: Save again, or leave without saving (the mockup's
// save-as-conflict; the configuration area's own say Revert, which the dialog does not have).
export const ADVANCED_CONFLICT_OTHER_TODO = 'Save again to add your change to theirs, or leave without saving.';
export const ADVANCED_CONFLICT_SAME_TODO = 'Save again to replace their change with yours, or leave without saving.';
// The filament gone under the dialog: nothing can be saved.
export const ADVANCED_FILAMENT_GONE = (filament) => `${filament} is no longer in the configuration, so the profile cannot be saved.`;
export const ADVANCED_CHANGES_KEPT = 'Your changes stay in advanced settings.';

// ---- the refusal before submitting (the page's own report, under wizard.plate_not_ready)
export const ADVANCED_SETTING_LOST = (profile, setting) => `${profile} holds ${setting}, a setting PenguinSlicer no longer has.`;
export const ADVANCED_VALUE_REFUSED = (profile, setting, value) => `${profile} sets ${setting} to ${value}, a value PenguinSlicer no longer takes.`;
export const ADVANCED_SETTING_LOST_TODO = (profile) => `Choose another profile, or drop the setting on ${profile}'s screen in the configuration.`;
