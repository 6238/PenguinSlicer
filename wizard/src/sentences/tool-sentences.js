// The error reports of the plate engine's tools (wizard/engine/), which answer Claude: every code of
// the design's list that the engine writes ("The codes" in docs/specs/2027-01-01-claude-prints-design-details.md).
// The codes the front server writes for Claude are in front/src/penguin_front/errors.py. Held to
// contracts/error-report.md, "Rules", since Claude passes the words on to the user.
//
// A report here may carry one field beside the error report's own: `found`, the list to choose from
// (printers, filaments, filament sources), each with what tells it apart.

export const PART_TOO_HEAVY = 'claude.part_too_heavy';
export const AMBIGUOUS_NAME = 'claude.ambiguous_name';
export const NO_SUCH_NAME = 'claude.no_such_name';
export const CHOOSE_SOURCE = 'claude.choose_source';
export const DESIGN_UNREADABLE = 'claude.design_unreadable';
export const DESIGN_TOO_LARGE = 'claude.design_too_large';
export const DESIGN_EMPTY = 'claude.design_empty';
export const UNITS_NEEDED = 'claude.units_needed';
export const BAD_INPUT = 'claude.bad_input';
export const PERSON_ANSWERS_WARNING = 'claude.person_answers_warning';

// What a name was given for, as a sentence says it: the inputs `printer`, `printer_connector`,
// `configuration`, `filament` and `profile`, and the others that take a name.
const KINDS = {
  printer: ['printer', 'printers'],
  printer_connector: ['printer connector', 'printer connectors'],
  configuration: ['configuration', 'configurations'],
  filament: ['filament', 'filaments'],
  profile: ['profile', 'profiles'],
  build_plate: ['build plate', 'build plates'],
  source: ['filament source', 'filament sources'],
};
const one = (kind) => (KINDS[kind] ?? [String(kind).replaceAll('_', ' ')])[0];
const many = (kind) => (KINDS[kind] ?? [null, `${one(kind)}s`])[1];

// Where in the page the person does what no tool does.
export const WHERE_TO_ADD_A_PRINTER = 'To add one, press the gear at the top of PenguinSlicer and choose Printers.';
export const WHERE_TO_SAVE_A_PROFILE = 'To keep these settings as a profile, open Advanced settings in PenguinSlicer and press Save as profile.';

// A question of geometry, drawing or reading that a thread worked on past its time.
export const partTooHeavy = (detail = null) => ({
  code: PART_TOO_HEAVY,
  message: 'A part has too much detail for PenguinSlicer to work with.',
  remedy: 'Make the part with fewer triangles, then add it again in place of this one.',
  retryable: false,
  ...(detail === null ? {} : { detail }),
});

// `given` fits several: `found` holds each with its id and what tells it apart.
export const ambiguousName = (kind, given, found) => ({
  code: AMBIGUOUS_NAME,
  message: `More than one ${one(kind)} fits ${given}.`,
  remedy: `Choose one of the ${many(kind)} listed by its id.`,
  retryable: false,
  found,
});

// `given` fits none: `found` holds what there is.
export const noSuchName = (kind, given, found) => (found.length === 0 ? {
  code: NO_SUCH_NAME,
  message: `No ${one(kind)} fits ${given}, and there are no ${many(kind)} to choose from.`,
  remedy: `Add the ${one(kind)} in PenguinSlicer first.`,
  retryable: false,
  found,
} : {
  code: NO_SUCH_NAME,
  message: `No ${one(kind)} fits ${given}.`,
  remedy: `Choose one of the ${many(kind)} listed, by its name or its id.`,
  retryable: false,
  found,
});

// A print with no filament source preselected and none named: `found` holds the sources.
export const chooseSource = (printer, found) => ({
  code: CHOOSE_SOURCE,
  message: `PenguinSlicer does not know which filament source of ${printer} to print from.`,
  remedy: 'Choose one of the filament sources listed, then start the print again.',
  retryable: false,
  found,
});

// The same, where the printer reports the plate's material in none of its sources. It can still print
// from one that the user says holds it.
export const noSourceHolds = (printer, material, todo, found) => ({
  ...chooseSource(printer, found),
  message: `${printer} reports ${material} in none of its filament sources.`,
  remedy: `${todo} If one of them does hold ${material}, choose it and start the print again.`,
});

export const designUnreadable = (file, detail = null) => ({
  code: DESIGN_UNREADABLE,
  message: `PenguinSlicer could not read ${file} as a 3MF or a binary STL.`,
  remedy: 'Save the design again as a 3MF or a binary STL, then send the new file.',
  retryable: false,
  ...(detail === null ? {} : { detail }),
});

export const designTooLarge = (file, detail = null) => ({
  code: DESIGN_TOO_LARGE,
  message: `${file} holds more than PenguinSlicer takes in one file.`,
  remedy: 'Send the parts in several files, or make them with fewer triangles.',
  retryable: false,
  ...(detail === null ? {} : { detail }),
});

export const designEmpty = (file) => ({
  code: DESIGN_EMPTY,
  message: `${file} holds no part that can be printed.`,
  remedy: 'Check that the design has a solid shape, save it again and send the new file.',
  retryable: false,
});

export const unitsNeeded = (file) => ({
  code: UNITS_NEEDED,
  message: `${file} is an STL, which does not say whether it is in mm or inches.`,
  remedy: 'Add the same file again with its units, mm or in.',
  retryable: false,
});

// Ignore and continue, which Claude never chooses, or an answer to a warning that offers Claude none.
export const personAnswersWarning = () => ({
  code: PERSON_ANSWERS_WARNING,
  message: 'Only a person can choose Ignore and continue, in PenguinSlicer or on the printer\'s screen.',
  remedy: 'Tell the person about the warning and ask them to check the printer.',
  retryable: false,
});

// A tool's input that its own description does not allow: `where` names the input, `why` says what
// it must be.
export const badInput = (where, why) => ({
  code: BAD_INPUT,
  message: `The input ${where} ${why}.`,
  remedy: 'Change that input as the tool describes it, then use the tool again.',
  retryable: false,
});
