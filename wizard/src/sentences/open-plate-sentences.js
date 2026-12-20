// Unit 3W5's sentences (an open plate when the configuration changes: the line after a slice with
// Slice again, a removed filament or profile replaced), part of the page's text table
// (../sentences.js re-exports every export here, with `export *`, which drops a name two files
// export: prefix a generic key, OPEN_PLATE_…). Each sentence is held to the wording rules by
// tests/sentences-rules.test.js; its words are the specs' where they quote one
// (CONFIG_CHANGED_AFTER_SLICE). The two sentences of a removed filament or profile are the page's
// of stage 1 (CONFIG_FILAMENT_GONE, CONFIG_PROFILE_GONE and CONFIG_NOW_USES in ../sentences.js), and
// the line's button is the slicing card's Slice again (SLICE_AGAIN in ../slicing-sentences.js).

// The muted line on the result and on the Send step while a newer configuration waits (the editing
// design's "A plate that is open when the configuration changes"), with Slice again after it.
export const CONFIG_CHANGED_AFTER_SLICE = 'The configuration changed after these parts were sliced.';
