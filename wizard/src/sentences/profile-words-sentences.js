// Words shared by the screens of stage 3 that show a profile (unit 3A; used by 3W1's rows, 3W2's
// Save as profile and changes box, and 3W3's profile screen), part of the page's text table
// (../sentences.js re-exports every export here). The words are the specs': a profile's Layers
// (profiles an Onshape group makes for itself, "Terms") and a per-flow value ("<label> 230 °C on a
// standard nozzle, 245 °C on a High Flow nozzle", its details' "A profile's screen").

// a profile's Layers, by the configuration's word
export const LAYERS_WORDS = Object.freeze({ thin: 'Thin', medium: 'Medium', thick: 'Thick' });

// one flow's value of a per-flow setting, the value already in the table's unit ("230 °C")
export const ON_STANDARD_NOZZLE = (value) => `${value} on a standard nozzle`;
export const ON_HIGH_FLOW_NOZZLE = (value) => `${value} on a High Flow nozzle`;

// A setting named in a list of changes (a profile's What it changes) where its label alone
// reads like another's ("Fan speed" is five settings): the label with what tells it apart, "Fan speed
// (min fan speed threshold) 50 %". The words of a setting Orca draws on one line with another, under
// that line's name in Orca's own settings (Tab.cpp at Orca 2.4.2), or that Orca shows in place of
// another of the same label; every other is told apart by its group (advanced-rules.js changeName).
export const SAME_LABEL_WORDS = Object.freeze({
  fan_min_speed: 'min fan speed threshold',
  fan_cooling_layer_time: 'min fan speed threshold',
  fan_max_speed: 'max fan speed threshold',
  slow_down_layer_time: 'max fan speed threshold',
  during_print_exhaust_fan_speed: 'exhaust fan during print',
  complete_print_exhaust_fan_speed: 'exhaust fan on completion',
  tree_support_branch_distance_organic: 'organic tree supports',
  tree_support_branch_diameter_organic: 'organic tree supports',
  tree_support_branch_angle_organic: 'organic tree supports',
  // the build surfaces Orca names in the filament's bed temperatures, without the word the wording
  // rules keep from the user's work ("Textured PEI" for Orca's "Textured PEI Plate")
  supertack_plate_temp_initial_layer: 'Cool SuperTack',
  supertack_plate_temp: 'Cool SuperTack',
  cool_plate_temp_initial_layer: 'Cool',
  cool_plate_temp: 'Cool',
  textured_cool_plate_temp_initial_layer: 'Textured Cool',
  textured_cool_plate_temp: 'Textured Cool',
  eng_plate_temp_initial_layer: 'Engineering',
  eng_plate_temp: 'Engineering',
  hot_plate_temp_initial_layer: 'Smooth PEI or High Temp',
  hot_plate_temp: 'Smooth PEI or High Temp',
  textured_plate_temp_initial_layer: 'Textured PEI',
  textured_plate_temp: 'Textured PEI',
});
export const SAME_LABEL_NAME = (label, words) => `${label} (${words})`;

// a unit of Orca's that a person would not read as written, in the words the screens use
export const SETTING_UNIT_WORDS = Object.freeze({ 'money/kg': 'per kg' });
