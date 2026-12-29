// The sentences of a Prusa that PenguinSlicer cannot connect to, and of a change of its IP address,
// username or password: the forms that take the place of outage-sentences.js's wherever one of those
// names a thing only a Bambu Lab printer has (docs/specs/2026-12-29-prusa-printers-design.md). The
// others are shared. `printer` and `connector` are the names of the printer and of its printer
// connector: a Prusa always comes from a printers list, which gives both.

// Where every value is changed: the printer's screen in the configuration's Printers section.
const inPrinters = (printer) => `in the configuration's Printers section: open it with the gear and choose ${printer}`;

// ---- prusalink_without_printer
export const PRUSA_WITHOUT_PRINTER_FIRST = 'PrusaLink answers, but the printer does not.';
export const PRUSA_WITHOUT_PRINTER_STEP = 'Check that the printer is on and that its cable to the Raspberry Pi is in place.';
// ---- connected_no_status, of a printer with its own PrusaLink
export const BUILT_IN_NO_STATUS_STEP = "Look at the printer's own screen.";
// ---- connected_no_status
export const PRUSA_NO_STATUS_FIRST = 'PrusaLink answers, but it is not reporting what the printer is doing.';

// ---- access_code_rejected
export const PRUSA_REJECTED_FIRST = 'PrusaLink rejected the username or the password.';
export const PRUSA_REJECTED_STEPS = (printer, beside) => [
  beside ? 'Find the username and the password that open the PrusaLink page of the printer.' : BUILT_IN_REJECTED_FIRST_STEP,
  `Enter them ${inPrinters(printer)}. Press Change beside the username and beside the password, type them and press Save.`,
];

// A printer with its own PrusaLink shows them (Prusa's firmware: Settings, Network, PrusaLink).
export const BUILT_IN_REJECTED_FIRST_STEP = "Read the username and the password on the printer's screen, under Settings, Network, PrusaLink.";

// ---- no_answer, printer_not_accepting, other_device, connector_computer_moved, not_known
export const PRUSA_ON_STEP = 'Check that the printer and its Raspberry Pi are on.';
export const BUILT_IN_ON_STEP = 'Check that the printer is on, and that PrusaLink is enabled on its screen under Settings, Network, PrusaLink.';
export const PRUSA_ADDRESS_STEP = (printer) => `Read the IP address on the printer's screen and compare it with the one ${inPrinters(printer)}. If it is another one, press Change beside the IP address, type the new one and press Save.`;
export const PRUSA_NETWORK_STEP = 'Check that the Raspberry Pi and the computer running the printer connector are on the same network, and that this computer is not using a VPN.';
export const BUILT_IN_NETWORK_STEP = 'Check that the printer and the computer running the printer connector are on the same network, and that this computer is not using a VPN.';
export const PRUSA_NOT_PRUSALINK_FIRST = (printer) => `What answers at the IP address of ${printer} is not PrusaLink.`;
export const PRUSALINK_SILENT_FIRST = (printer) => `PrusaLink did not answer at the IP address of ${printer}.`;
export const PRUSA_OTHER_HARDWARE_FIRST = (printer) => `The device at the IP address of ${printer} has a different hardware address than before.`;
export const PRUSA_OTHER_PRINTER_FIRST = (printer) => `A different printer is at the IP address of ${printer}.`;
export const PRUSA_REPLACED_STEP = (printer) => `If ${printer} is gone or its main board was replaced, remove it in the configuration's Printers section, which the gear opens, and add the printer you have.`;

// ---- a change's line under its field
export const PRUSA_VALUE_WORDS = { address: 'IP address', username: 'username', password: 'password' };
export const PRUSA_ACCEPTED = (printer, value) => `${printer} accepted the new ${value}.`;
export const PRUSA_REJECTED = 'PrusaLink rejected the username or the password. Type the ones that open the PrusaLink page of the printer.';
export const PRUSALINK_REJECTED_IT = 'PrusaLink rejected it.';
export const PRUSA_PENDING = (printer, value) => `PenguinSlicer cannot connect to ${printer} right now. It will try the new ${value} as soon as PrusaLink answers.`;
export const PRUSA_RESTARTED_FIRST = (connector, value) => `${connector} restarted before it could try the new ${value}. Enter the ${value} again.`;
export const NOT_PRUSALINK_AT = (entered) => `What answered at ${entered} is not PrusaLink.`;
