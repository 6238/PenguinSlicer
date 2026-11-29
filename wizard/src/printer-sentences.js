// The sentences of the printer-status icon and the printer details (wizard/README.md, "The
// printer-status icon"; wizard/README-details.md, "The printer-status icon"), in one place. The
// printer's name, a user's name and a plate's description are the front server's, set as text.

// The icon's word for each kind of state; a percent follows Printing when it is known.
export const ICON = {
  idle: 'Free',
  sending: 'Sending',
  heating: 'Heating',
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
  heating: (name) => `${name} is getting ready to print`,
  printing: (name) => `${name} is printing`,
  waiting: (name, label) => (label ? `${name} is waiting for a person: ${label}` : `${name} is waiting for a person`),
  failed: (name) => `The last print on ${name} failed`,
  offline: (name, minutes, atLeast) => `${name} has not been heard from for ${atLeast ? 'at least ' : ''}${minutesText(minutes)}`,
  unreachable: (name) => `${name} does not answer the computer beside it`,
  notUnderstood: (name) => `${name} reports something PenguinSlicer does not understand yet`,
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
export const YOU = 'you';
export const WHO = (name, you) => (you ? `${name} (you)` : name);
export const STARTED_AT_PRINTER = 'Started at the printer, not from PenguinSlicer.';
export const FAILED_AT_PRINTER = 'The last print ended on a fault at the printer.';
export const NO_NEWS_SINCE = (time) => `No news since ${time}.`;
export const NOT_HEARD_FOR = (minutes, atLeast) => `Not heard from for ${atLeast ? 'at least ' : ''}${minutesText(minutes)}.`;
export const UNREACHABLE = (name) => `${name} does not answer the computer beside it. Check that the printer is switched on and on its network.`;
export const NOT_UNDERSTOOD = (name) => `${name} reports something PenguinSlicer does not understand yet, so Send waits. Look at the printer's screen.`;
export const WAITING_TO_HEAR = (name) => `Waiting to hear from ${name}.`;
export const NOT_FINISHED_PAIRING = 'The PenguinSlicer program on the computer beside the printer has not finished pairing.';
export const STATUS_NOT_KNOWN = 'Waiting to hear from the printer.';
export const STOPPED_FOLLOWING = (whose, time) => `Stopped following ${whose} print at ${time}. How it ended is not known.`;
export const GAVE_UP = (whose) => `Gave up following ${whose} print after 24 hours without news. How it ended is not known.`;
export const WHOSE = (name, you) => (you ? 'your' : `${name}'s`);
export const OUTDATED = (name) => `The PenguinSlicer program on the computer beside ${name} is out of date.`;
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
// the button, the plate-clear line, the busy card and the messages of a printer that cannot take
// a plate now. These are states, not failures, so the sentences are the wizard's.
export const SEND_TO = (name) => `Send to ${name}`;
// The button's words when Send to the printer's name does not fit it.
export const SEND = 'Send';
export const PRINTER_ROW = 'Printer';
export const CHOOSE_ACTION = 'Choose action';
export const CLEAR_PLATE = 'Check that the plate is clear';
export const CLEAR_PLATE_REST = (filament) => ` and ${filament || 'the filament'} is loaded. Send starts the print at once.`;
export const MINE_BUTTON = {
  sending: 'Sending…',
  heating: 'Heating…',
  printing: 'Printing…',
  waiting: 'Waiting for a person…',
};
export const BUSY_PRINTING_FOR = (name, who) => `${name} is busy: printing for ${who}.`;
export const BUSY_RECEIVING_FROM = (name, who) => `${name} is busy: receiving a plate from ${who}.`;
export const BUSY_WAITING_FOR = (name, who) => `${name} is busy: waiting for a person, printing for ${who}.`;
export const BUSY_AT_PRINTER = (name) => `${name} is busy: printing something that was started at the printer, not from PenguinSlicer.`;
// The user's own other plate, sent from another tab or browser.
export const BUSY_PRINTING_YOURS = (name) => `${name} is busy: printing your other plate.`;
export const BUSY_RECEIVING_YOURS = (name) => `${name} is busy: receiving your other plate.`;
export const BUSY_WAITING_YOURS = (name) => `${name} is busy: waiting for a person, printing your other plate.`;
export const SOMEONE = 'another user';
export const NOTHING_QUEUES = 'Send comes back when the printer is free; nothing queues.';
export const CELL = { sent: 'sent', done: 'done', layer: 'layer', timeLeft: 'time left', finish: 'expected finish' };
export const LAYER_OF = (layer, total) => `${layer} of ${total}`;
export const OFFLINE_WHAT = (name, minutes, atLeast) => `${name} has not been heard from for ${atLeast ? 'at least ' : ''}${minutesText(minutes)}, so Send waits.`;
export const OFFLINE_TODO = 'Your sliced plate stays ready, and Send comes back as soon as the printer answers. Or download the file.';
export const UNREACHABLE_WHAT = (name) => `${name} does not answer the computer beside it, so Send waits.`;
export const UNREACHABLE_TODO = 'Check that the printer is switched on and on its network; your sliced plate stays ready. Or download the file.';
export const NOT_UNDERSTOOD_WHAT = (name) => `${name} reports something PenguinSlicer does not understand yet, so Send waits.`;
export const NOT_UNDERSTOOD_TODO = 'Look at the printer\'s screen; your sliced plate stays ready. Or download the file.';
export const NO_PRINTER_WHAT = 'No printer is paired with PenguinSlicer, so nothing can be sent.';
export const NO_PRINTER_TODO = (group) => `Anyone in ${group} can pair one: start the PenguinSlicer program on the computer beside the printer and type the code it shows.`;
export const PAIR_A_PRINTER = 'Pair a printer';
export const MEANWHILE = 'Meanwhile, download the file and print it from Orca Slicer or Bambu Studio.';

// After Send (wizard/README.md, "After Send", "A print that has gone quiet", "The user's last
// print"): the print card of the user's own plate, its track, its figures, Cancel sending, Stop
// following, and the last-print note. The words of the card's head and figures are the mockup's.
export const TRACK = ['Sending', 'Starting', 'Heating', 'Printing', 'Done'];
export const THE_PRINTER = 'the printer';
export const CARD_HEAD = {
  sending: (name) => `Sending to ${name}`,
  starting: 'Starting the print',
  heating: 'Heating the bed and nozzle',
  printing: 'Printing',
  waiting: (label) => (label ? `Waiting for a person: ${label.charAt(0).toLowerCase()}${label.slice(1)}` : 'Waiting for a person'),
  failed: 'Print stopped',
};
export const PLATE_ON = (count, name) => {
  const plate = `${count} ${count === 1 ? 'instance' : 'instances'}`;
  return name ? `${plate}, on ${name}` : plate;
};
export const CARD_CELL = {
  layer: 'layer', timeLeft: 'time left', finish: 'expected finish', sentAt: 'sent at',
  layerReached: 'layer reached', stoppedAt: 'stopped at',
};
// Before printer delivery's words of a wait that comes after the whole file was uploaded.
export const FILE_ON_PRINTER = 'The file is on the printer.';
export const CANCEL_SENDING = 'Cancel sending';
export const CANCELLING = 'Cancelling…';
export const CANCELLED_WHAT = (name) => `Sending cancelled. Nothing reached ${name} and nothing will print.`;
export const CANCELLED_TODO = 'Your sliced plate is still here.';
export const NO_NEWS_FROM = (name, time) => `No news from ${name} since ${time}. The print may still be running; these figures are from then.`;
export const STOP_FOLLOWING = 'Stop following';
export const KEEP_FOLLOWING = 'Keep following';
export const STOP_QUESTION = 'Stop following this print? PenguinSlicer will no longer show its progress and cannot say how it ended. The print itself is not stopped; that is done at the printer\'s screen.';
export const STOPPED_YOURS_WHAT = (name) => `Stopped following your print on ${name}.`;
export const STOPPED_YOURS_TODO = 'How it ended is not known.';
export const BACK_PRINTING = (name) => `Back where you were. You had sent your plate to ${name} before you left; its progress is below.`;
export const LAST_PRINT_NOTE = (time) => `Your print finished at ${time}.`;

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
export const DONE_HEATING = 'heating';
export const STOPPED_AT = (time, layer, total) => (layer !== null && layer !== undefined && total ? `${time}, layer ${layer} of ${total}` : time);
