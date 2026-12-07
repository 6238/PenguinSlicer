// The sentences of the printer-status icon and the printer details (wizard/README.md, "The
// printer-status icon"; wizard/README-details.md, "The printer-status icon"), in one place. The
// printer's name, a user's name and a plate's description are the front server's, set as text.

// The icon's word for each kind of state; a percent follows Printing when it is known.
export const ICON = {
  idle: 'Free',
  sending: 'Sending',
  preparing: 'Preparing',
  printing: 'Printing',
  waiting: 'Waiting',
  failed: 'Failed',
  offline: 'Offline',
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
  failed: (name) => `The last print on ${name} failed`,
  offline: (name, minutes, atLeast) => `${name}. The printer connector has been offline for ${atLeast ? 'at least ' : ''}${minutesText(minutes)}`,
  unreachable: (name) => `Cannot reach ${name}. The printer connector is running, but the printer is not responding to it`,
  notUnderstood: (name) => `PenguinSlicer does not recognise the status ${name} is reporting`,
  noPrinter: () => 'No printer is paired',
  notHeardFrom: (name) => `Waiting to hear from ${name}`,
  unknown: () => 'The printer\'s status is not known yet',
};

export function minutesText(minutes) {
  return `${minutes} ${minutes === 1 ? 'minute' : 'minutes'}`;
}

// The printer details.
export const NO_PRINTER_TITLE = 'No printer';
export const NEEDS_PAIRING = 'PenguinSlicer needs to be paired with a printer.';
export const HOW_TO_PAIR = 'How to pair a printer';
export const NOTHING_PRINTING = 'Nothing is printing.';
export const LAST_FINISHED = (time, who) => `Last print finished ${time} (${who})`;
export const LAST_STOPPED = (time, who) => `Last print stopped ${time} (${who})`;
export const YOU = 'you';
export const WHO = (name, you) => (you ? `${name} (you)` : name);
export const STARTED_AT_PRINTER = 'Started at the printer, not from PenguinSlicer.';
export const FAILED_AT_PRINTER = 'The last print ended on a fault at the printer.';
export const NO_NEWS_SINCE = (time) => `No news since ${time}.`;
// The check for the computer running the printer connector, one concrete thing that is true
// whatever silenced the printer connector (wizard/README.md, "The printer-status icon").
export const CHECK_CONNECTOR_COMPUTER = 'Check that the computer running the printer connector is on and online.';
// The check for a printer the printer connector cannot reach.
export const CHECK_PRINTER_NETWORK = 'Check that the printer is on and connected to the same network as the computer running the printer connector.';
export const NOT_HEARD_FOR = (minutes, atLeast) => `The printer connector has been offline for ${atLeast ? 'at least ' : ''}${minutesText(minutes)}. ${CHECK_CONNECTOR_COMPUTER}`;
export const UNREACHABLE = (name) => `Cannot reach ${name}. The printer connector is running, but the printer is not responding to it. ${CHECK_PRINTER_NETWORK}`;
export const NOT_UNDERSTOOD = (name) => `PenguinSlicer does not recognise the status ${name} is reporting, so you cannot send yet. Look at the printer's screen.`;
export const WAITING_TO_HEAR = (name) => `Waiting to hear from ${name}.`;
export const NOT_FINISHED_PAIRING = 'Pairing is not finished. The printer connector has not connected yet. Check that it is still running.';
export const STATUS_NOT_KNOWN = 'Waiting to hear from the printer.';
export const STOPPED_FOLLOWING = (whose, time) => `Stopped following ${whose} print at ${time}. How it ended is not known.`;
export const GAVE_UP = (whose) => `Gave up following ${whose} print after 24 hours without news. How it ended is not known.`;
export const WHOSE = (name, you) => (you ? 'your' : `${name}'s`);
export const OUTDATED = (name) => `The printer connector for ${name} is out of date.`;
export const HOW_TO_UPDATE = 'How to update it';
export const CLOSE_DETAILS = 'Close the printer details';

// Pairing and unpairing, in the printer details (wizard/README.md, "Pairing a printer"). A group
// is named by its name from GET /api/me, "your group" when none is known.
export const PAIRING_CODE = 'Pairing code';
export const PAIR = 'Pair';
export const YOUR_GROUP = 'your group';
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
export const CLEAR_PLATE = 'Check that the plate is clear';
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
// Offline's sentence names the printer connector, which is what went quiet, not the printer
// (`name` is kept for the callers).
export const OFFLINE_WHAT = (name, minutes, atLeast) => `The printer connector has been offline for ${atLeast ? 'at least ' : ''}${minutesText(minutes)}, so you cannot send yet.`;
export const OFFLINE_TODO = `${CHECK_CONNECTOR_COMPUTER} Your sliced plate stays ready, and Send comes back when the printer connector is online again. Or download the file.`;
export const UNREACHABLE_WHAT = (name) => `Cannot reach ${name}, so you cannot send yet. The printer connector is running, but the printer is not responding to it.`;
export const UNREACHABLE_TODO = `${CHECK_PRINTER_NETWORK} Your sliced plate stays ready, or download the file.`;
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
  atPrinter: `Stop the print that was started at the printer? ${CANNOT_BE_UNDONE}`,
  unnamed: `Stop this print? ${CANNOT_BE_UNDONE}`,
};
export const STOPPED_YOURS_WHAT = (name) => `Stopped following your print on ${name}.`;
export const STOPPED_YOURS_TODO = 'How it ended is not known.';
export const BACK_PRINTING = (name) => `Back where you were. You had sent your plate to ${name} before you left; its progress is below.`;
export const LAST_PRINT_NOTE = (time) => `Your print finished at ${time}.`;
// The one line for how the user's own print ended, where the last-print note stands (the
// contract's "How a print ended"), in the browser's time; a failure's line is followed by the
// printer's sentence for its fault, and a send that failed before the print is its error report's
// own sentences.
export const ENDED = {
  done: LAST_PRINT_NOTE,
  stoppedByYou: (time) => `Stopped by you at ${time}.`,
  stoppedBy: (name, time) => `Stopped by ${name} at ${time}.`,
  stoppedAtPrinter: (time) => `Stopped at the printer at ${time}.`,
  stopped: (time) => `The print was stopped at ${time}.`,
  failed: (time) => `The print failed at ${time}.`,
  endedWhileWaiting: (time) => `The print ended at ${time} while the printer waited.`,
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
export const ENDED_CELL = { finished: 'finished at', ended: 'ended at', took: 'took', layer: 'layer reached', sentAt: 'sent at' };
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
