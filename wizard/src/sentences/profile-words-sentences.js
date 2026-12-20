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
