// The sentences of the printer-status icon and the printer details (wizard/README.md, "The
// printer-status icon"; wizard/README-details.md, "The printer-status icon"), in one place. The
// printer's name, a user's name and a plate's description are the front server's, set as text.

// The icon's word for each kind of state; a percent follows Printing when it is known. The states
// offline and unreachable say "Not connected" (outage-sentences.js). The word says only what the
// printer can do now: never Failed for a print that has ended (the design of Mon 2026-12-07).
export const ICON = {
  idle: 'Free',
  sending: 'Sending',
  preparing: 'Preparing',
  printing: 'Printing',
  waiting: 'Waiting',
  unknown: '?',
  none: 'No printer',
  pending: '…',
};

// What a screen reader hears of the icon: one sentence.
export const HEARD = {
  free: (name) => `${name} is free`,
  sending: (name) => `Sending to ${name}`,
  preparing: (name) => `${name} is getting ready to print`,
  printing: (name) => `${name} is printing`,
  waiting: (name) => `${name} is waiting for a person`,
  notUnderstood: (name) => `PenguinSlicer does not recognise the status ${name} is reporting`,
  noPrinter: () => 'No printer is paired',
  notHeardFrom: (name) => `Waiting to hear from ${name}`,
  unknown: () => 'The printer\'s status is not known yet',
};

// The printer details.
export const NO_PRINTER_TITLE = 'No printer';
export const NEEDS_PAIRING = 'PenguinSlicer needs to be paired with a printer.';
export const HOW_TO_PAIR = 'How to pair a printer';
export const NOTHING_PRINTING = 'Nothing is printing.';
export const YOU = 'you';
export const YOU_FIRST = 'You';
export const WHO = (name, you) => (you ? `${name} (you)` : name);
export const STARTED_AT_PRINTER = 'Started at the printer, not from PenguinSlicer.';

// The last print's ending (the design of Mon 2026-12-07, "What each surface shows"). `when` is the
// honest time form, last-ending.js's: "at 3:12 pm" (or "on Sat 3:12 pm" for another day) when
// exact, "between Sat 6:30 pm and 9:00 am" for a span, "before 9:00 am" for a bound. `print` is
// whose print, "Alex Chen's print" or "your print", with " of <the plate>" in the printer details.
const upper = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const atLayer = (layer, total) => (layer !== null && layer !== undefined && total ? `, at layer ${layer} of ${total}` : '');
export const ENDING = {
  failed: (print, when, layer = null, total = null) => `${upper(print)} failed ${when}${atLayer(layer, total)}.`,
  done: (print, when) => `${upper(print)} finished ${when}.`,
  stoppedByYou: (print, when) => `You stopped ${print} ${when}.`,
  stoppedBy: (name, print, when) => `${name} stopped ${print} ${when}.`,
  stoppedOnScreen: (print, when) => `Someone stopped ${print} on the printer's screen ${when}.`,
  // (the design gives no sentence for a stop the printer does not say who made: the plan's)
  stoppedBySomeone: (print, when) => `Someone stopped ${print} ${when}.`,
};
export const PRINT_OF = (name, you, description = null) => `${you ? 'your print' : `${name}'s print`}${description ? ` of ${description}` : ''}`;
// The same for a print that was sent through Claude.
export const PRINT_WITH_CLAUDE = (name, you, description = null) => `the print${description ? ` of ${description}` : ''} ${you ? 'you' : name} sent with Claude`;
// A print started on the printer's screen, its end seen by the relay.
export const ENDING_AT_PRINTER = {
  failed: (when) => `A print someone started on the printer's screen failed ${when}.`,
  done: (when) => `A print someone started on the printer's screen finished ${when}.`,
  // (the plan's sentences: the design gives none for a stop of a print started at the printer)
  stoppedByYou: (when) => `You stopped a print ${when}. Someone had started it on the printer's screen.`,
  stoppedBy: (name, when) => `${name} stopped a print ${when}. Someone had started it on the printer's screen.`,
  stoppedOnScreen: (when) => `Someone stopped a print on the printer's screen ${when}.`,
  // (this build's, by the same rules: the printer does not say who stopped it)
  stoppedBySomeone: (when) => `Someone stopped a print ${when}. Someone had started it on the printer's screen.`,
};
export const CHECK_PLATE = 'Check the plate before the next print.';
export const NO_REASON = 'The printer gave no reason.';
// The grey line of old news: past the news window, or a time that is a span or a bound.
export const LAST_PRINT_ENDED = {
  failed: (when, who) => `Last print failed ${when} (${who}).`,
  done: (when, who) => `Last print finished ${when} (${who}).`,
  stopped: (when, who) => `Last print stopped ${when} (${who}).`,
};
export const STARTED_ON_SCREEN = 'started on the printer\'s screen';
// The printer's word alone: nothing known under this pairing but what the printer still reports.
export const PRINTER_WORD_FAILED = 'The printer reports that its last print did not finish. PenguinSlicer does not know when it ended.';
export const PRINTER_WORD_STOPPED = 'The printer reports that its last print was stopped. PenguinSlicer does not know when.';
// A print no longer followed, until the next print.
export const STOPPED_FOLLOWING = (print, when) => `PenguinSlicer stopped following ${print} ${when}. PenguinSlicer does not know how it ended.`;
export const GAVE_UP = (print) => `PenguinSlicer stopped following ${print} after 24 hours without news. PenguinSlicer does not know how it ended.`;
// A printer notice: a serious message on the printer's own screen while no print is going.
export const NOTICE_FIRST = 'The printer\'s screen shows a message for a person.';
export const NOTICE_TODO = 'Do what the printer\'s screen asks before you send a print.';
export const NO_NEWS_SINCE = (time) => `No news since ${time}.`;
// The states offline and unreachable, with no print followed, are a printer that cannot be
// connected to: their texts are outage-sentences.js's.
export const NOT_UNDERSTOOD = (name) => `PenguinSlicer does not recognise the status ${name} is reporting, so you cannot send yet. Look at the printer's screen.`;
export const WAITING_TO_HEAR = (name) => `Waiting to hear from ${name}.`;
export const NOT_FINISHED_PAIRING = 'Pairing is not finished. The printer connector has not connected yet. Check that it is still running.';
export const STATUS_NOT_KNOWN = 'Waiting to hear from the printer.';
export const OUTDATED = (name) => `The printer connector for ${name} is out of date.`;
export const HOW_TO_UPDATE = 'How to update it';
export const CLOSE_DETAILS = 'Close the printer details';

// Pairing and unpairing, in the printer details (wizard/README.md, "Pairing a printer"). A group
// is named by its name from GET /api/me, "your Onshape group" when none is known.
export const PAIRING_CODE = 'Pairing code';
export const PAIR = 'Pair';
export const YOUR_GROUP = 'your Onshape group';
export const PAIRED = (name, group) => `Paired with ${name}. Everyone in ${group} can now send to it.`;
export const UNPAIR_LINK = 'Unpair this printer';
export const UNPAIR_QUESTION = (name, group) => `Unpair ${name}? Nobody in ${group} can send to it until it is paired again.`;
export const UNPAIR = 'Unpair';
export const KEEP = 'Keep';
export const UNPAIR_WHILE_PRINTING = (name) => `${name} is printing; unpair it when the print has ended.`;

// The Send step with a printer (wizard/README.md, "The Send step", "When Send is not offered"):
// the button, the plate-clear line and the messages of a printer that cannot take a plate now.
// These are states, not failures, so the sentences are the wizard's.
export const SEND_TO = (name) => `Send to ${name}`;
// The button's words when Send to the printer's name does not fit it.
export const SEND = 'Send';
export const PRINTER_ROW = 'Printer';
export const CHOOSE_ACTION = 'Choose action';
// The plate-clear line's start (several printers: "Check that the plate of <printer name> is
// clear"), taking outage-sentences.js's `names`; a null printer name writes today's words. The word
// "plate" here names the printer's own plate.
export const CLEAR_PLATE = (names) => (names?.printer ? `Check that the plate of ${names.printer} is clear` : 'Check that the plate is clear');
export const CLEAR_PLATE_REST = (filament) => ` and ${filament || 'the filament'} is loaded. Send starts the print at once.`;
// The plate-clear line while "Print from" names the filament source (PR-14): without the filament.
export const CLEAR_PLATE_REST_SOURCES = '. Send starts the print at once.';
// "Print from" (PR-14): the filament sources the printer reports, one line each. Where each is
// (*proposed*: the contract gives places, not words), and "empty" for a slot that holds no spool.
export const PRINT_FROM = 'Print from';
export const EXTERNAL_SPOOL = 'External spool';
export const PLACE_OF = (place) => {
  if (place.kind === 'external') return EXTERNAL_SPOOL;
  if (place.unit >= 128) return `AMS HT ${place.unit - 127}`;
  return `AMS ${place.unit + 1}, slot ${place.slot + 1}`;
};
export const EMPTY_SLOT = 'empty';
// The quiet mark under a source whose spool has no tag the printer read, and its tooltip: the page
// knows only that no tag was read; the printer fills such a spool as PLA by itself before anyone
// sets it (Sun 2026-12-06, the first AMS), so its material and colour may be wrong.
export const NOT_READ_FROM_SPOOL = 'Not read from the spool';
export const NOT_READ_FROM_SPOOL_TIP = 'The printer could not read this spool. Its material and colour are what was set on the printer\'s screen, or the printer\'s own default.';
export const NOT_REPORTED = 'not reported';
export const MINE_BUTTON = {
  sending: 'Sending…',
  preparing: 'Preparing…',
  printing: 'Printing…',
  waiting: 'Waiting for a person…',
};
export const NOTHING_QUEUES = 'Send comes back when the printer is free; nothing queues.';
export const LAYER_OF = (layer, total) => `${layer} of ${total}`;
export const NOT_UNDERSTOOD_WHAT = (name) => `PenguinSlicer does not recognise the status ${name} is reporting, so you cannot send yet.`;
export const NOT_UNDERSTOOD_TODO = 'Look at the printer\'s screen; your sliced plate stays ready. Or download the file.';
// No printer paired: the owner's heading and one sentence, the whole sentence a link to the page
// of instructions on GitHub, opened in a new tab (phase 2 review, item 17). Download stays.
export const NO_PRINTER_WHAT = 'Sliced file cannot be sent directly to printer.';
export const NO_PRINTER_LINK = 'Follow these instructions to pair a printer with PenguinSlicer.';

// After Send (wizard/README.md, "After Send", "A print that has gone quiet", "The user's last
// print"): the print card of the user's own plate, its track, its figures, Cancel sending, Stop
// following, and the last-print note. The words of the card's head and figures are the mockup's,
// but Preparing, which takes the place of the mockup's Heating: the printer's preparation is more
// than heating (homing, levelling, changing filament), and the H2S reports no heating stage.
export const TRACK = ['Sending', 'Starting', 'Preparing', 'Printing', 'Done'];
export const THE_PRINTER = 'the printer';
export const CARD_HEAD = {
  sending: (name) => `Sending to ${name}`,
  starting: 'Starting the print',
  preparing: 'Preparing to print',
  printing: 'Printing',
  waiting: 'Waiting for a person',
  failed: 'Print stopped',
};
export const PLATE_ON = (count, name) => {
  const plate = `${count} ${count === 1 ? 'instance' : 'instances'}`;
  return name ? `${plate}, on ${name}` : plate;
};
// The card of a print the user did not send from this page: the plate's description and who sent
// it ("you" for the user's own other plate); a print started at the printer is STARTED_AT_PRINTER.
export const SENT_BY = (description, who) => (description ? `${description}, sent by ${who}` : `Sent by ${who}`);
export const CARD_CELL = { layer: 'layer', timeLeft: 'time left', finish: 'expected finish', sentAt: 'sent at' };
// A figure the relay does not yet hold to be this print's (the wizard's words, decision 58), shown
// once, as the time left, while there is no estimate either.
export const NOT_KNOWN_YET = 'not known yet';
// While the printer gives no time left: the estimate from the sliced plate's own print time, marked
// as an estimate (the owner's testing, Sat 2026-12-05).
export const ABOUT = (value) => `about ${value}`;
export const ESTIMATED_CELL = { timeLeft: 'time left, estimated', finish: 'expected finish, estimated' };
// The printer's own sentence for its fault, quoted and marked as the printer's, with its code; when
// the relay's table holds no sentence for it (or an empty one), the code with our words that the
// printer gave none, never a blank.
export const PRINTER_SAYS = (message, code) => `The printer says: "${message}" (${code})`;
export const PRINTER_REPORTS = (code) => `The printer reports ${code} and gives no description of it.`;
// PenguinSlicer's own hint beside a fault (the relay's table of hints), marked as ours and shown
// apart from, and under, the printer's sentence.
export const OUR_HINT = (hint) => `PenguinSlicer's note: ${hint}`;
// Before printer delivery's words of a wait that comes after the whole file was uploaded.
export const FILE_ON_PRINTER = 'The file is on the printer.';
export const CANCEL_SENDING = 'Cancel sending';
export const CANCELLING = 'Cancelling…';
export const CANCELLED_WHAT = (name) => `Sending cancelled. Nothing reached ${name} and nothing will print.`;
export const CANCELLED_TODO = 'Your sliced plate is still here.';
export const NO_NEWS_FROM = (name, time) => `No news from ${name} since ${time}. The print may still be running; these figures are from then.`;
export const STOP_FOLLOWING = 'Stop following';
export const KEEP_FOLLOWING = 'Keep following';
export const STOP_QUESTION = 'Stop following this print? PenguinSlicer will no longer show its progress and cannot say how it ended. The print itself goes on.';
// Stop print (the contract's "Stopping a print"): the button, its look while a print stop is on its
// way, and its question, in the words of whose print it is.
export const STOP_PRINT = 'Stop print';
export const STOPPING = 'Stopping…';
export const KEEP_PRINTING = 'Keep printing';
const CANNOT_BE_UNDONE = 'This cannot be undone.';
export const STOP_PRINT_QUESTION = {
  yours: (description) => `Stop your print${description ? ` of ${description}` : ''}? ${CANNOT_BE_UNDONE}`,
  theirs: (name, description) => `Stop ${name}'s print${description ? ` of ${description}` : ''}? ${CANNOT_BE_UNDONE}`,
  // `print` is PRINT_WITH_CLAUDE's
  withClaude: (print) => `Stop ${print}? ${CANNOT_BE_UNDONE}`,
  atPrinter: `Stop the print that was started at the printer? ${CANNOT_BE_UNDONE}`,
  unnamed: `Stop this print? ${CANNOT_BE_UNDONE}`,
};
export const STOPPED_YOURS_WHAT = (name) => `Stopped following your print on ${name}.`;
export const STOPPED_YOURS_TODO = 'How it ended is not known.';
export const BACK_PRINTING = (name) => `Back where you were. You had sent your plate to ${name} before you left; its progress is below.`;
// `when` is the honest time form ("at 11:25 am", "on Sat 11:25 am", "between Sat 6:30 pm and
// 9:00 am", "before 9:00 am": last-ending.js).
export const LAST_PRINT_NOTE = (when) => `Your print finished ${when}.`;
// The one line for how the user's own print ended, where the last-print note stands (the
// contract's "How a print ended"), in the browser's time; a failure's line is followed by the
// printer's sentence for its fault, and a send that failed before the print is its error report's
// own sentences.
export const ENDED = {
  done: LAST_PRINT_NOTE,
  doneWithClaude: (when) => `The print you sent with Claude finished ${when}.`,
  stoppedByYou: (when) => `Stopped by you ${when}.`,
  stoppedBy: (name, when) => `Stopped by ${name} ${when}.`,
  stoppedAtPrinter: (when) => `Stopped at the printer ${when}.`,
  stopped: (when) => `The print was stopped ${when}.`,
  failed: (when) => `The print failed ${when}.`,
  endedWhileWaiting: (when) => `The print ended ${when} while the printer waited.`,
};
// The Send step's card of the user's last print (the owner's testing, Sat 2026-12-05: how the print
// ended is the most prominent thing on the step): its head for each ending, its figures, and the
// heading over sending again. The one-line sentences above stay the note on any other step.
export const ENDED_HEAD = {
  done: 'Print finished',
  stoppedByYou: 'Stopped by you',
  stoppedBy: (name) => `Stopped by ${name}`,
  stoppedAtPrinter: 'Stopped at the printer',
  stopped: 'Print stopped',
  failed: 'Print failed',
  endedWhileWaiting: 'Print ended while the printer waited',
  // a send that failed before the print, printer delivery's sentences under it
  notStarted: 'Print not started',
};
// (`finishedWhen` and `endedWhen` under a time that is a span or a bound, "between …" or "before …")
export const ENDED_CELL = { finished: 'finished at', ended: 'ended at', finishedWhen: 'finished', endedWhen: 'ended', took: 'took', layer: 'layer reached', sentAt: 'sent at' };
// What was printed: the plate's description (the front server's), on the printer.
export const PRINTED_ON = (what, name) => {
  if (!what) return `On ${name}`;
  return name ? `${what}, on ${name}` : what;
};
export const PRINT_AGAIN = 'Print it again';
export const SEND_AGAIN = 'Send it again';
export const NEXT_PRINT = 'Next print';
// Under the line, folded under Details.
export const ENDED_DETAILS = { layer: 'Layer reached', stages: 'Stages', code: 'Code' };
export const DETAILS = 'Details';
export const STAGE_WORDS = (name) => name.replace(/_/g, ' ');

// The labels of the details' figures (the mockup's).
export const LABEL = {
  sending: 'Sending',
  sentBy: 'Sent by',
  done: 'Done',
  timeLeft: 'Time left',
  finish: 'Expected finish',
  stopped: 'Stopped',
};
export const DONE_SENDING = (percent) => `sending ${percent}%`;
export const DONE_PREPARING = 'preparing';
export const STOPPED_AT = (time, layer, total) => (layer !== null && layer !== undefined && total ? `${time}, layer ${layer} of ${total}` : time);
