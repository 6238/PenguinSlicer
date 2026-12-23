// The sentences of a printer's warning answered from the print card (pause-warning.js). What to do
// and what can go wrong are the relay's words, in `current.pause_warning`; what is said of a picture
// (print-picture.js) is the camera view's (sentences/camera-sentences.js).
export const TRY_AGAIN = 'Try again';
export const IGNORE = 'Ignore and continue';
export const ANSWER = { try_again: TRY_AGAIN, ignore: IGNORE };
export const GO_BACK = 'Go back';
// The question before an answer. `risk` is the relay's sentence of the warning's set.
export const IGNORE_QUESTION = (risk) => `Ignore this warning and go on with the print? ${risk}`;
export const BED_QUESTION = {
  try_again: (risk) => `Is the build plate in place and clear? The printer may start printing. ${risk}`,
  ignore: (risk) => `Is the build plate in place and clear? ${risk}`,
};
export const SAME_AGAIN = 'The same warning came back after the last answer.';
export const ANSWERING_YOU = (answer) => `You pressed ${answer}. Waiting for the printer.`;
export const ANSWERING = (name, answer) => `${name} pressed ${answer}. Waiting for the printer.`;
export const TAKE_PICTURE = 'Take a picture';
// in place of an error report's "Try again", here the button that answers the printer
export const TAKE_ANOTHER = 'Take a new picture.';
export const PICTURE_ALT = 'The build plate, from the printer\'s camera';
