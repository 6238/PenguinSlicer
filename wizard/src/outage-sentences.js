// The sentences of a printer that PenguinSlicer cannot connect to (wizard/README-details.md, "A
// printer that cannot be connected to"), word for word from
// docs/specs/2026-12-07-printer-unreachable-design.md: its sections "What a user reads" and
// "Changing the access code or the IP address from the page", and the lines added at the build
// under "How the messages are written". Nothing here is restyled: a value the design writes as an
// example (2:15 pm, 192.168.1.40, 4F2A, Alex Chen) is the argument of the same name. A time comes
// with its own preposition where the design gives one ("at 2:15 pm", "on Sat 2:15 pm": `at`) and
// bare where it gives none (`t`). Every value is the front server's, set as text.

// ---- the names a sentence takes (several printers)
// The sentences below that name the printer or the printer connector take `names`,
// {printer, connector}, each the name to write or null. A null name writes the words of before
// ("the printer", "the printer connector"). namesOf gives a printer of GET /api/printers (one that
// carries `printer_connector`) its `name` and its printer connector's name; a printer of
// GET /api/printer, the one printer of a front server of before, keeps the words of before. A name
// is never put in quotation marks.
export const NO_NAMES = Object.freeze({ printer: null, connector: null });
const nameText = (v) => (typeof v === 'string' && v.trim() ? v : null);
export function namesOf(printer) {
  const connector = printer && typeof printer === 'object' ? printer.printer_connector : null;
  if (!connector || typeof connector !== 'object') return NO_NAMES;
  return { printer: nameText(printer.name), connector: nameText(connector.name) };
}
const printerWord = (names, capital = false) => names?.printer ?? (capital ? 'The printer' : 'the printer');
const connectorWord = (names, capital = false) => names?.connector ?? (capital ? 'The printer connector' : 'the printer connector');

// ---- the icon, a screen reader's sentence, the heading
export const NOT_CONNECTED = 'Not connected';
export const HEARD_NOT_CONNECTED = (name) => `PenguinSlicer is not connected to ${name}.`;
export const SERIAL_ENDING = (end) => `Serial number ending in ${end}`;
export const IP_ADDRESS = (address) => `IP address ${address}`;
// An IP address that is not a private one travels as the word `public`.
export const PUBLIC_ADDRESS = 'a public IP address';
export const HEADING_JOIN = ' · ';

// ---- the last-connected sentence
export const LAST_CONNECTED = (at, names) => `${printerWord(names, true)} was last connected ${at}.`;
export const NOT_CONNECTED_SINCE_PAIRED = (at, names) => `${printerWord(names, true)} has not been connected since it was paired ${at}.`;
export const DISCONNECTED_AT_LEAST = (t, names) => `${printerWord(names, true)} has been disconnected since at least ${t}.`;

// ---- the line about the computer
export const RUNS_ON = {
  Windows: 'The printer connector runs on a Windows computer.',
  macOS: 'The printer connector runs on a Mac.',
  Linux: 'The printer connector runs on a Linux computer.',
};
export const PAIRED_BY = (name, date) => `${name} paired the printer on ${date}.`;

// ---- what to do, and how the user knows it worked
export const WHAT_TO_DO = 'What to do';
// The words of the two links to the guide page (its address is outage-model.js's).
export const HOW_TO_CHECK_AND_START = 'How to check and start the printer connector';
export const HOW_TO_RESTART = 'How to restart the printer connector';
export const WITHIN_1_MINUTE = 'When it works, the printer\'s status appears here within 1 minute.';
export const WITHIN_2_MINUTES = 'When it works, the printer\'s status appears here within 2 minutes.';

// ---- connector_offline
export const OFFLINE_FIRST = (names) => `${connectorWord(names, true)} is offline.`;
export const OFFLINE_HEARD_AT = (at) => `PenguinSlicer last heard from it ${at}.`;
export const OFFLINE_HEARD_FOR_AT_LEAST = (minutes) => `PenguinSlicer has not heard from it for at least ${minutes} ${minutes === 1 ? 'minute' : 'minutes'}.`;
export const OFFLINE_WHAT_IT_IS = 'The printer connector is the program that links PenguinSlicer to the printer. PenguinSlicer cannot tell whether the printer is on until the printer connector is online again.';
export const OFFLINE_STEPS = [
  'Check that this computer is on, awake and connected to the internet.',
  'Check that the printer connector is running on this computer. If it is not, start it.',
];

// ---- connector_needs_restart (several printers): the printer's connector synced without the
// ability `several_printers`, a printer connector started before PenguinSlicer's update
// (docs/specs/2026-12-15-several-printers-design-details.md, "The outage case
// connector_needs_restart"). Its one step links the guide's "After the update".
const connectorNamed = (names) => (names?.connector ? `the printer connector ${names.connector}` : 'the printer connector');
export const NEEDS_RESTART_FIRST = (names) => `${names?.connector ? `The printer connector ${names.connector}` : 'The printer connector'} needs a restart to take PenguinSlicer's update.`;
export const NEEDS_RESTART_UNTIL = (names) => `It keeps its pairing and its printers. Until it restarts, PenguinSlicer cannot send to ${printerWord(names)} or show its state.`;
export const NEEDS_RESTART_STEP = (names) => `At the computer running ${connectorNamed(names)}, restart it.`;

// ---- access_code_rejected
export const REJECTED_FIRST = (names) => `${printerWord(names, true)} rejected the access code.`;
export const REJECTED_STEPS = [
  'On the printer\'s screen, open Settings, then LAN Only. Read the access code.',
  'Type it under "Change the access code" below and press Save.',
];
export const REJECTED_WORKS = 'When it works, a line under the field says "The printer accepted the new access code."';

// ---- connected_no_status
export const NO_STATUS_FIRST = 'PenguinSlicer connected to the printer, but the printer is not reporting what it is doing.';
export const NO_STATUS_STEPS = [
  'On the printer\'s screen, open Settings, then LAN Only. Turn on LAN Only Mode and Developer Mode if either is off.',
  'If both were already on, look at the printer\'s screen. If it shows a print or a firmware update, wait until that finishes.',
  'If the printer is not printing and not updating, turn it off, wait 10 seconds and turn it on again.',
];

// ---- connector_computer_moved
export const MOVED_FIRST = 'The computer running the printer connector changed networks.';
export const MOVED_WAS = (then, at) => `Its IP address was ${then} when the printer was last connected ${at}.`;
export const MOVED_NOW = (now) => `Its IP address is now ${now}.`;
export const MOVED_ROUTER = (t) => `The computer running the printer connector looks to be on a different network than at ${t}, when the printer was last connected.`;
export const MOVED_STEPS = [
  'Connect this computer to the network the printer is on.',
  'If this computer uses a VPN, turn the VPN off.',
  'If the printer was moved to the new network too, open Settings, then LAN Only, on the printer\'s screen. Read the IP address. Type it under "Change the IP address" below and press Save.',
];

// ---- other_device, when the certificate holds another serial number
export const OTHER_PRINTER_FIRST = (address) => `A different printer is at IP address ${address}.`;
export const OTHER_PRINTER_SERIAL = (other) => `Its serial number ends in ${other}.`;
export const OTHER_PRINTER_PAIRED = (end) => `PenguinSlicer is paired with the printer whose serial number ends in ${end}.`;
export const THAT_PRINTER_LAST_CONNECTED = (at) => `That printer was last connected ${at}.`;
export const OTHER_PRINTER_STEPS = (end) => [
  `Find the printer whose serial number ends in ${end}. A printer shows its serial number on its screen under Settings, then Device and Serial Number.`,
  'On that printer\'s screen, open Settings, then LAN Only. Read the IP address.',
  'Type that IP address under "Change the IP address" below and press Save.',
  `If no printer here has a serial number ending in ${end}, the paired printer is gone or its main board was replaced. Only then, press "Unpair this printer" below and pair the printer you have.`,
];
export const OTHER_PRINTER_WORKS = 'When it works, a line under the field says "The printer is connected at" and the new IP address.';

// ---- other_device, when only the hardware address differs
export const OTHER_DEVICE_FIRST = (address) => `A different device is now at IP address ${address}.`;
export const LAST_CONNECTED_THERE = (at) => `The printer was last connected there ${at}.`;
export const OTHER_DEVICE_STEPS = (address) => [
  'On the printer\'s screen, open Settings, then LAN Only. Read the IP address.',
  `If it is not ${address}, type it under "Change the IP address" below and press Save.`,
  `If it is ${address}, two devices are using the same IP address. That is fixed on the network's router, by reserving an IP address for the printer.`,
];

// ---- blocked_on_computer
export const BLOCKED_FIRST = 'macOS is blocking the printer connector from the local network.';
export const BLOCKED_STEPS = [
  'On this Mac, open System Settings, then Privacy & Security, then Local Network. Turn on the switch for the app that runs the printer connector. This is usually the terminal app.',
  'Restart the printer connector.',
];

// ---- printer_not_accepting
export const NOT_ACCEPTING_PRINTER = (address) => `The printer is on the network at IP address ${address}, but PenguinSlicer cannot connect to it.`;
export const NOT_ACCEPTING_DEVICE = (address) => `A device responds at IP address ${address}, but PenguinSlicer cannot connect to it. It may be the printer or another device.`;
export const WLAN_STEP = 'On the printer\'s screen, open Settings, then WLAN. Read the name of the Wi-Fi network. It must be the network the computer running the printer connector uses. If the printer is on a guest network, the router may be keeping it apart from devices on the main network, or from other devices on the guest network.';
export const NOT_ACCEPTING_STEPS = (address) => [
  'Look at the printer\'s screen. If it shows a firmware update or is still starting, wait until it finishes. Do not turn the printer off during an update.',
  WLAN_STEP,
  'Open Settings, then LAN Only. Turn on LAN Only Mode and Developer Mode if either is off.',
  `On the same page, read the IP address. If it is not ${address}, type it under "Change the IP address" below and press Save.`,
  'If the printer is not printing and not updating, turn it off, wait 10 seconds and turn it on again.',
];

// ---- no_answer, and not_known with its steps
export const CANNOT_CONNECT = (names) => `PenguinSlicer cannot connect to ${printerWord(names)}.`;
export const NOTHING_RESPONDS = (address) => `Nothing responds at its IP address, ${address}.`;
export const REJECTED_EARLIER = (at) => `Just before it stopped responding, ${at}, the printer rejected the access code. The access code may have changed. You can read it on the printer's screen (Settings, then LAN Only) and enter it under "Change the access code" below now.`;
export const NO_ANSWER_STEPS = (address) => [
  'Check that the printer is turned on. Its screen lights up when touched.',
  WLAN_STEP,
  `Open Settings, then LAN Only. Read the IP address. If it is not ${address}, type it under "Change the IP address" below and press Save.`,
  'Check that the computer running the printer connector is on its usual network and is not using a VPN.',
];

// ---- with a printers list (several printers): the fields to change the access code or the IP
// address, and removing a printer, are on the printer's screen in the configuration's Printers
// section, not below the printer details. Each step or sentence above that points below is read
// with its phrase replaced by the place in the Printers section (`listedText`); `[phrase, words]`,
// `words(names)` the replacement.
const inPrinters = (names) => `in the configuration's Printers section: open it with the gear and choose ${printerWord(names)}`;
export const LISTED_PLACES = [
  ['Type it under "Change the access code" below and press Save.', (names) => `Enter it ${inPrinters(names)}. Press Change beside the access code, type it and press Save.`],
  ['enter it under "Change the access code" below now.', (names) => `enter it now ${inPrinters(names)}.`],
  ['Type it under "Change the IP address" below and press Save.', (names) => `Enter it ${inPrinters(names)}. Press Change beside the IP address, type it and press Save.`],
  ['type it under "Change the IP address" below and press Save.', (names) => `enter it ${inPrinters(names)}. Press Change beside the IP address, type it and press Save.`],
  ['Type that IP address under "Change the IP address" below and press Save.', (names) => `Enter that IP address ${inPrinters(names)}. Press Change beside the IP address, type it and press Save.`],
  ['press "Unpair this printer" below and pair the printer you have.', (names) => `remove ${printerWord(names)} in the configuration's Printers section, which the gear opens, and add the printer you have.`],
];
export const LISTED_WORDS = (names) => LISTED_PLACES.map(([, words]) => words(names));
export const listedText = (text, names) => LISTED_PLACES.reduce((t, [phrase, words]) => t.split(phrase).join(words(names)), text);
export const REJECTED_WORKS_LISTED = (names) => `When it works, a line beside the access code on that screen says that ${printerWord(names)} accepted the new access code.`;
export const OTHER_PRINTER_WORKS_LISTED = (names) => `When it works, a line beside the IP address on that screen says that ${printerWord(names)} is connected at the new IP address.`;

// ---- the Send step
export const SEND_OFF = 'Send is off until the printer is connected.';
export const SEND_OFF_RESTART = 'Send is off until the printer connector is restarted on its computer.';
export const SEND_OFF_CONNECTOR = 'Send is off until the printer connector is online again.';
export const OPEN_DETAILS = 'Open the printer details to see what to do.';
export const KEPT_UNTIL = (t) => `Your sliced plate is kept until ${t}.`;
export const DOWNLOAD_NOW = 'You can download the file now.';

// ---- troubleshooting details
export const TROUBLESHOOTING = 'Troubleshooting details';
export const TRIES_SINCE = (t, count) => `Tries since ${t}: ${count}.`;
export const LAST_TRY = (at, reason) => `Last try ${at}: ${reason}.`;
export const REASON = {
  timeout: (seconds) => `no response after ${seconds} ${seconds === 1 ? 'second' : 'seconds'}`,
  refused: 'connection refused',
  no_route: 'no route to that address',
  access_code: 'the printer rejected the access code',
  tls: 'the secure connection failed',
  name: 'the name was not found on the network',
  other: 'the connection failed',
};
export const PORT = (port, said) => `Port ${port}: ${said}.`;
export const PORT_SAID = { open: 'open', refused: 'refused', silent: 'no response', no_route: 'no route to that address' };
export const PING_SILENT = 'Ping: no response.';
export const PING_ANSWERED = (ms) => `Ping: response in ${ms} ms.`;
export const DEVICE_AT = (address, said) => `Device at ${address}: ${said}.`;
export const DEVICE_SAID = { printer: 'the printer', other: 'another device', none: 'none' };
export const COMPUTER_SAME = (address, t) => `Computer running the printer connector: ${address}, the same network as at ${t}.`;
export const COMPUTER_ONLY = (address) => `Computer running the printer connector: ${address}.`;
export const SEARCHED = (count, at) => `Searched ${count} addresses ${at}.`;
export const NOT_FOUND = 'The printer was not found.';
export const KNOWN_BY = {
  typed: () => 'IP address typed when the printer was paired.',
  discovered: () => 'IP address found on the network.',
  entered: (name, at) => `IP address entered here by ${name} ${at}.`,
  searched: (at) => `IP address found by the search ${at}.`,
};

// ---- a printer followed to a new IP address, for 24 hours
export const FOLLOWED = (from, to, at) => `The printer's IP address changed from ${from} to ${to} ${at}. PenguinSlicer found the printer by its serial number and reconnected.`;

// ---- changing the access code or the IP address
export const CHANGE = { access_code: 'Change the access code', address: 'Change the IP address' };
export const NEW_VALUE = { access_code: 'New access code', address: 'New IP address' };
export const WHERE_ON_SCREEN = {
  access_code: 'The access code is on the printer\'s screen under Settings, then LAN Only.',
  address: 'The IP address is on the printer\'s screen under Settings, then LAN Only.',
};
export const SAVE = 'Save';
export const VALUE_WORDS = { access_code: 'access code', address: 'IP address' };
export const SENDING = (value, names) => `Sending the new ${value} to ${connectorWord(names)}.`;
export const CONNECTOR_OFFLINE_KEEPS_TRYING = (value, names) => `${connectorWord(names, true)} is offline. PenguinSlicer will keep trying to send the new ${value} for 10 minutes. Start ${connectorWord(names)} on its computer to send it sooner.`;
export const STAYED_OFFLINE = (value, names) => `${connectorWord(names, true)} stayed offline, and the new ${value} was not sent. Start ${connectorWord(names)} on its computer. Then enter the ${value} again.`;
export const ACCEPTED = (names) => `${printerWord(names, true)} accepted the new access code.`;
export const REJECTED_THAT = (names) => `${printerWord(names, true)} rejected that access code. Read the access code on the printer's screen again and enter it.`;
export const PENDING = (names) => `PenguinSlicer cannot connect to ${printerWord(names)} right now. It will try the new access code as soon as the printer responds.`;
export const RESTARTED_FIRST = (names) => `${connectorWord(names, true)} restarted before it could try the new access code. Enter the access code again.`;
export const CONNECTED_AT = (address, names) => `${printerWord(names, true)} is connected at ${address}.`;
export const NOT_FOUND_AT = (entered) => `PenguinSlicer could not find a printer at ${entered}.`;
export const STILL_USING = (address) => `It is still using ${address}.`;
export const READ_IP_AGAIN = 'Read the IP address on the printer\'s screen again and enter it.';
export const OTHER_SERIAL_AT = (entered, other) => `The printer at ${entered} has a different serial number, ending in ${other}.`;
export const PENGUINSLICER_STILL_USING = (address) => `PenguinSlicer is still using ${address}.`;
export const READ_IP_OF = (end) => `Read the IP address on the screen of the printer whose serial number ends in ${end} and enter it.`;
export const TOO_OLD = (names) => `${names?.connector ?? 'This printer connector'} is too old to take changes from this page. Restart it on its computer, then enter the change again.`;
export const ENTERED_BY = (name, value, at) => `${name} entered a new ${value} ${at}.`;
export const THE_PRINTER_REJECTED_IT = 'The printer rejected it.';
export const AFTER_YOURS = (name, value, at) => `${name} entered a new ${value} ${at}, after yours. Yours was not sent.`;
export const DID_NOT_TRY = 'The printer connector did not try this change. Enter it again.';
