// The error reports of the plate engine's print tools and configuration tools (wizard/engine/tools/)
// that no component wrote before: held to contracts/error-report.md, "Rules", since Claude passes the
// words on to the user. The codes that every tool may give are in tool-sentences.js.
import { BAD_INPUT } from './tool-sentences.js';

export const PRINT_NOT_THERE = 'claude.print_not_there';
export const PRINT_NOT_FOLLOWED = 'claude.print_not_followed';
export const SLICE_NOT_CURRENT = 'claude.slice_not_current';
export const CANNOT_PRINT_NOW = 'claude.cannot_print_now';
export const SAVED_MEANWHILE = (who, when) => `${who} saved a change at ${when}, while this one was being made, so this one is not saved.`;
export const SAVED_MEANWHILE_UNKNOWN = 'Another change was saved while this one was being made, so this one is not saved.';
export const SAVE_CONFLICT_REMEDY ='Look at the configuration as it is now, then make the change again if it is still wanted.';

const report = (code, message, remedy) => ({ code, message, remedy, retryable: false });

// The print named is not the one that is on the printer now.
export const printNotThere = (printer) => report(PRINT_NOT_THERE, `${printer} is not printing that print now.`, `Look at what ${printer} is printing, then choose that print.`);
export const printNotFollowed = () => report(PRINT_NOT_FOLLOWED, 'This print was not sent from PenguinSlicer, so PenguinSlicer does not follow it.', 'Check on the printer\'s own screen how the print goes.');

// A print asked for with a sliced file that is not the one of the parts as they are now.
// `held` is the line that holds the Send step (why-not-leave), "the plate is not sliced yet."
export const notSliced = (held) => report(SLICE_NOT_CURRENT, `Preview first: ${held}`, 'Slice the parts as they are now, look at the result, then start the print.');
export const slicedAgain = () => report(SLICE_NOT_CURRENT, 'The parts were sliced again after that slice was made.', 'Look at the newest slice, then start the print with it.');

// What the Send step says while Send is off, as a report: its first line, and what to do.
export const cannotPrintNow = (what, todo) => report(CANNOT_PRINT_NOW, what, todo ?? 'Look at the printer\'s state, then start the print again once it can take one.');
export const CANNOT_TAKE_A_PRINT = (printer) => `${printer} cannot take a print now.`;
export const NO_PRINTERS_YET = 'No printer is added to PenguinSlicer yet.';
export const NOT_FOR_A_PRINTER = 'These parts are sliced for a printer type, not for one of your printers.';
export const CHANGE_THEN_SLICE = (printer) => `Set the parts up for ${printer ?? 'the printer'} and slice them again, then start the print.`;
export const CHOOSE_A_PRINTER = 'Choose the printer to print on.';
export const STOP_ASKED = (printer) => `PenguinSlicer asked ${printer} to stop this print. The printer has not said yet that it stopped.`;
export const SEND_CANCELLED = 'The print is cancelled. It had not started.';
export const SEND_CANCEL_ASKED = 'The print is being cancelled. It has not started.';
// What Claude is to do while a printer waits for a person: on a warning, and on any other pause.
export const TELL_PERSON_PAUSE = 'The printer has stopped and waits for a person. Tell the person now: give the printer\'s words and the risk, and ask them to go and check the printer.';
export const TELL_PERSON_WARNING = 'The printer has stopped and waits on a warning. Tell the person now: give the printer\'s words and the risk, and ask them to go and check the printer. Only a person can choose Ignore and continue, in PenguinSlicer or on the printer\'s screen.';
export const PRINT_ENDED_ALREADY = 'This print had ended already.';
export const PRINTING_ALREADY = (printer) => `${printer} has this print already, so it is not sent again.`;
export const FILES_CHANGED_NOTHING = 'Nothing is added yet. To add some of these, give their keys in take.';
export const ALREADY_THERE = (name) => `${name} is in the configuration already, so it is not added again.`;
export const NOTHING_TO_CHANGE = 'It was like this already, so nothing changed.';
export const CHANGED_NOT_READ = 'The change is saved. PenguinSlicer could not read the configuration again after it.';
export const CONNECTOR_WAITING = (name) => `${name} is added. The printer connector takes its pairing within some seconds, when it next asks.`;

// An input that a screen would refuse, in the screen's own sentence.
export const refusedInput = (sentence) => report(BAD_INPUT, sentence, 'Change that input, then use the tool again.');
