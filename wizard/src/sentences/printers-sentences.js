// The Printers section's sentences (unit 2W2: the rows, a printer's screen, a printer connector's
// screen, Add a printer connector, Add a printer, removals), part of the page's text table
// (../sentences.js re-exports every export here). Each sentence added in this build is checked by
// tests/sentences-rules.test.js. No sentence puts a printer connector's name in quotation marks.
// Word for word from docs/specs/2026-12-15-several-printers-design.md and its details, "The
// Printers section", and docs/specs/2026-12-15-other-bambu-models-design.md, "The words for the
// printer's models"; a sentence neither gives is marked "(the build's)". A printer's model comes
// as the printer object gives it, "Bambu Lab H2S"; a nozzle as nozzleWords writes it, "0.4 mm
// standard"; an Onshape group by its name.

// ---- the section's rows
export const PRINTERS_NONE = 'No printer connector is paired yet.';
export const PRINTERS_NONE_HOW = 'A printer connector is the program that links PenguinSlicer to the printers on its network. Pair one, then add its printers.';
export const PRINTERS_BEING_UPDATED = 'PenguinSlicer is being updated. Open this screen again in a minute.';
// (the build's) the list before the first answer of GET /api/printers
export const PRINTERS_READING = 'Reading the printers…';
export const CONNECTORS_HEADING = 'Printer connectors';
// (the build's) the printer connector of a printer's row, when the configuration has several
export const PRINTER_ROW_CONNECTOR = (connector) => `Printer connector: ${connector}`;
// The line under a printer connector's title.
export const CONNECTOR_TITLE_LINE = (status) => `Printer connector · ${status}`;
export const CONNECTOR_ONLINE = 'Online';
export const CONNECTOR_OFFLINE_SINCE = (t) => `Offline since ${t}`;
// (the build's) for a connector whose silence is a lower bound, as DISCONNECTED_AT_LEAST says it
export const CONNECTOR_OFFLINE_SINCE_AT_LEAST = (t) => `Offline since at least ${t}`;
export const CONNECTOR_OFFLINE = 'Offline';
// (the build's) a connector paired and not heard from since, and one whose token waits
export const CONNECTOR_NOT_HEARD = 'Not heard from since it was paired';
export const CONNECTOR_PAIRING = 'Pairing';
export const ADD_PRINTER_TO = (connector) => `Add a printer to ${connector}`;
export const ADD_A_CONNECTOR = 'Add a printer connector';
export const PRINTER_ROW_LINE = (model, state, nozzles) => `${model} · ${state} · ${nozzles}`;
export const NOZZLE_COUNT = (count) => (Number(count) === 1 ? '1 nozzle' : `${count} nozzles`);
// The state words of a printer's row and of its title's line: printer-model.js's icon words, a
// printing one followed by who sent it.
export const STATE_BY = (word, who) => `${word}, ${who}`;
export const NOZZLE_NOT_KNOWN_WORD = 'Nozzle not known';
export const TWO_CONNECTORS = (first, second, model, end) => `${first} and ${second} are both ${model} printers with serial numbers ending ${end}. If they are one printer, remove one of them.`;

// ---- a printer that is not supported, and the lines of a model (other Bambu Lab models)
export const MODEL_NOT_TOLD = (name) => `${name} has not told PenguinSlicer which Bambu Lab model it is.`;
export const CANNOT_SLICE_FOR = (model) => `PenguinSlicer cannot slice for a ${model}.`;
export const DOES_NOT_SLICE_FOR = (model) => `PenguinSlicer does not slice for a ${model} yet.`;
export const TWO_NOZZLES = 'PenguinSlicer cannot slice for or send to a printer with two nozzles yet.';
export const SLICING_ONLY = (model) => `PenguinSlicer cannot send to a ${model} yet. To slice for it, add a ${model} under For download.`;
export const FIRST_PRINTS = "Watch the printer's own screen during the first prints.";
// A fitted nozzle the catalog does not hold for a supported printer, above its nozzles.
export const CANNOT_SLICE_NOZZLE = (model, nozzle) => `PenguinSlicer cannot slice for a ${model} with a ${nozzle} nozzle.`;
export const DOES_NOT_SLICE_NOZZLE = (model, nozzle) => `PenguinSlicer does not slice for a ${model} with a ${nozzle} nozzle yet.`;

// ---- a printer's screen
export const PRINTER_ON = (connector) => `Printer on ${connector}`;
// The connector's status after its name while it is not online, its first letter small: " (offline
// since 9:12 am)".
export const CONNECTOR_AWAY = (status) => ` (${status})`;
export const SERIAL_ENDING_PART = (end) => `Serial number ending ${end}`;
export const PRINTERS_JOIN = ' · ';
export const PRINTERS_NAME = 'Name';
export const PRINTER_NAME_TAKEN = (name) => `The configuration already has a printer named ${name}.`;
export const CONNECTOR_NAME_TAKEN = (name) => `The configuration already has a printer connector named ${name}.`;
export const CHOOSE_ANOTHER_NAME = 'Choose another name.';
export const NAME_TOO_LONG = 'A name has 1 to 40 characters.';
export const NAME_EMPTY = 'A name cannot be empty.';
export const NAME_CHARACTER = 'A name cannot hold that character.';
export const SERIAL_NUMBER = 'Serial number';
export const IP_ADDRESS_LABEL = 'IP address';
export const ACCESS_CODE_LABEL = 'Access code';
export const PRINTERS_CHANGE = 'Change';
export const PRINTERS_DO_NOT_CHANGE = 'Do not change';
export const NEW_ACCESS_CODE = 'New access code';
export const NEW_IP_ADDRESS = 'New IP address';
export const ONLY_KEEPS = (connector) => `Only ${connector} keeps it.`;
export const PASSES_IT = (connector) => `PenguinSlicer passes it to ${connector} and does not keep it.`;
export const ASKING = (connector) => `Asking ${connector}…`;
export const VALUES_NOT_CONNECTED = (connector) => `These cannot be shown while ${connector} is not connected.`;
export const VALUES_NO_ANSWER = (connector) => `${connector} did not answer.`;
// The printer connector cannot be asked (started before PenguinSlicer's update): the relay's
// delivery.connector_needs_restart, at once.
export const VALUES_NEEDS_RESTART = (connector) => `${connector} needs a restart to take PenguinSlicer's update. Restart it on its computer, then try again.`;
export const NOZZLES_HEADING = 'Nozzles for this printer';
export const ADD_NOZZLE = 'Add a nozzle';
export const PRINTERS_SIZE = 'Size';
export const PRINTERS_FLOW = 'Flow';
export const PRINTERS_REMOVE = 'Remove';
export const LAST_NOZZLE = 'A printer has at least one nozzle.';
export const NOZZLE_TAKEN = (name, nozzle) => `${name} already has a ${nozzle} nozzle.`;
export const FITTED_NOT_REPORTED = (name, connector) => `${name} has not reported the nozzle fitted now. PenguinSlicer reads it when ${connector} reaches the printer.`;
export const FITTED_NOT_LISTED = (name, nozzle) => `${name} reports a ${nozzle} nozzle fitted now. It is not in this list.`;
export const FITTED_LAST_NOT_LISTED = (name, nozzle) => `${name} last reported a ${nozzle} nozzle. It is not in this list.`;
export const ON_NOW = (name) => `On ${name} now`;
export const LAST_REPORTED_BY = (name) => `Last reported by ${name}`;
export const NO_FLOW_REPORTED = '. It does not report the flow.';
export const PRINTERS_FLOW_WORDS = { standard: 'standard', high_flow: 'High Flow' };
export const PRINTERS_FLOW_MENU = { standard: 'Standard', high_flow: 'High Flow' };
export const PRINTERS_SIZE_MENU = (diameter) => `${diameter} mm`;
export const REMOVE_PRINTER = 'Remove this printer';

// ---- the history's lines, shown in green after a save
export const ADDED_NOZZLE = (nozzle, name) => `Added a ${nozzle} nozzle to ${name}.`;
export const REMOVED_NOZZLE = (nozzle, name) => `Removed the ${nozzle} nozzle from ${name}.`;
export const RENAMED_PRINTER = (from, to) => `Renamed the printer ${from} to ${to}.`;
export const RENAMED_CONNECTOR = (from, to) => `Renamed the printer connector ${from} to ${to}.`;
export const MOVED_CONNECTOR = (name, configuration) => `Moved the printer connector ${name} to ${configuration}.`;

// ---- removing
// (`onshapeGroup` null for the user's own configuration, Only me)
export const REMOVE_PRINTER_QUESTION = (name, onshapeGroup) => `Remove ${name}? ${onshapeGroup === null ? 'You cannot' : `Nobody in ${onshapeGroup} can`} send to it until it is added again.`;
export const REMOVE_PRINTING_QUESTION = (name) => `Remove ${name}?`;
export const PRINT_KEEPS_GOING = (sender) => `${sender}'s print on it keeps printing, but PenguinSlicer stops following it.`;
export const PRINT_WITH_CLAUDE_KEEPS_GOING = (sender) => `The print ${sender} sent to it with Claude keeps printing, but PenguinSlicer stops following it.`;
export const THE_PRINT_KEEPS_GOING = 'The print on it keeps printing, but PenguinSlicer stops following it.';
export const REMOVE_CONNECTOR = 'Remove this printer connector';
export const PRINTER_COUNT = (count) => (Number(count) === 1 ? '1 printer' : `${count} printers`);
// The spec's "delete its folder on that computer, which holds their access codes" says "folder",
// a word the page's words test refuses (tests/user-words.test.js): the build's wording says the
// same without it.
// `secrets`: what its files hold, by the kinds of its printers.
export const REMOVE_CONNECTOR_SECRETS = { bambu: 'access codes', prusa: 'passwords', both: 'access codes and passwords' };
export const REMOVE_CONNECTOR_QUESTION = (name, printers, secrets = REMOVE_CONNECTOR_SECRETS.bambu) => `Remove the printer connector ${name} and its ${printers}? If it will not run again, delete it from that computer. Its files hold their ${secrets}.`;
// (the build's) a printer connector with no printer: the question without its printers
export const REMOVE_CONNECTOR_ALONE = (name) => `Remove the printer connector ${name}? If it will not run again, delete it from that computer.`;
export const CONNECTOR_PRINT_KEEPS_GOING = (sender, printer) => `${sender}'s print on ${printer} keeps printing, but PenguinSlicer stops following it.`;
export const CONNECTOR_PRINT_WITH_CLAUDE_KEEPS_GOING = (sender, printer) => `The print ${sender} sent to ${printer} with Claude keeps printing, but PenguinSlicer stops following it.`;
export const CONNECTOR_THE_PRINT_KEEPS_GOING = (printer) => `The print on ${printer} keeps printing, but PenguinSlicer stops following it.`;
// (the build's) Printers after a removal, in green
export const PRINTER_REMOVED = (name) => `Removed the printer ${name}.`;
export const CONNECTOR_REMOVED = (name) => `Removed the printer connector ${name}.`;
// (the build's) a printer or a printer connector removed by another user while its screen is open
export const GONE_PRINTER = 'This printer is no longer in the configuration.';
export const GONE_CONNECTOR = 'This printer connector is no longer in the configuration.';

// ---- a printer connector's screen
export const CONNECTOR_CONFIGURATION = 'Configuration';
// Once another configuration is chosen for it: who can send to its printers (`names`, one or more)
// after the save, and whose filaments and profiles they use (docs/plans/2027-01-01-printer-choice-plan.md).
const listed = (names) => {
  const all = Array.isArray(names) ? names : [names];
  return all.length <= 1 ? all.join('') : `${all.slice(0, -1).join(', ')} and ${all[all.length - 1]}`;
};
export const MOVE_TO_GROUP = (onshapeGroup, names) => `Everyone in ${onshapeGroup} can send to ${listed(names)}. ${Array.isArray(names) && names.length > 1 ? 'They use' : 'It uses'} the filaments and profiles of ${onshapeGroup}.`;
export const MOVE_TO_ONLY_ME = (names) => `Only you can send to ${listed(names)}.`;
export const RUNS_ON = { Windows: 'Runs on a Windows computer', macOS: 'Runs on a Mac', Linux: 'Runs on a Linux computer' };
export const PAIRED_BY_ON = (name, date) => `Paired by ${name} on ${date}`;
export const ITS_PRINTERS = 'Its printers';
export const ITS_PRINTERS_NONE = 'None yet. Add them in Printers.';
export const MOVING_LINK = 'Moving this printer connector to another computer';

// ---- the task Add a printer connector
export const PAIR_LINE = (onshapeGroup) => `A new printer connector for ${onshapeGroup}`;
export const PAIR_STEP_RUN = 'On a computer on the same network as the printer, run the printer connector.';
export const HOW_TO_RUN = 'How to run it';
export const PAIR_STEP_CODE = 'Type the code the printer connector shows.';
export const PRINTERS_CODE = 'Code';
export const CONNECTOR_NAME_LABEL = 'Name for this printer connector';
export const PRINTERS_PAIR = 'Pair';
export const CONNECTOR_PAIRED = (name) => `The printer connector ${name} is paired. Add its printers next.`;

// ---- the task Add a printer
export const ADD_PRINTER = 'Add a printer';
export const ADD_PRINTER_LINE = (connector) => `A new printer on ${connector}`;
export const LAN_ONLY = 'PenguinSlicer reaches a printer only when LAN Only Mode and Developer Mode are both on.';
export const WHAT_THIS_CHANGES = 'What this changes on the printer';
export const WHERE_TO_FIND = 'Where to find these on the printer\'s screen';
export const SERIAL_RULE = 'A serial number has 8 to 32 letters and digits.';
export const ADD_PRINTER_BUTTON = 'Add printer';
export const ADDING_PRINTER = 'Adding…';
export const CONNECTING = (connector) => `${connector} is connecting to the printer.`;
// (`onshapeGroup` null for the user's own configuration, Only me)
export const PRINTER_ADDED = (name, onshapeGroup) => (onshapeGroup === null
  ? `${name} is added. Only you can send to it.`
  : `${name} is added. Everyone in ${onshapeGroup} can now send to it.`);
export const ADDED_NOT_SUPPORTED = (name, line) => `${name} is added. ${line}`;
export const REPORTS_NOZZLE = (nozzle) => `It reports a ${nozzle} nozzle, now in its list of nozzles. Add its other nozzles on its screen.`;
// An addition's results but `applied`: [what happened, what to do], the second null when none.
export const ADD_REJECTED = ['The printer rejected the access code.', 'Check the access code on the printer\'s screen, then press Add printer again.'];
export const ADD_ADDRESS_SILENT = ['Nothing answered at that IP address within 15 seconds.', 'Check the IP address on the printer\'s screen, and that the printer is on.'];
export const ADD_OTHER_SERIAL = ['The printer at that IP address has another serial number.', 'Check the serial number and the IP address on the printer\'s screen.'];
export const ADD_NOT_ACCEPTING = ['The printer answered, but the printer connector could not connect to it.', 'Check that LAN Only Mode and Developer Mode are on.'];
export const ADD_ALREADY_ADDED = (connector, existing) => `The printer connector ${connector} already has this printer, as ${existing}.`;
// (the build's) the same when the printer that holds that serial is not in the list the page has
export const ADD_ALREADY_ADDED_UNNAMED = (connector) => `The printer connector ${connector} already has this printer.`;
export const ADD_NOT_ADDED =(connector, name) => `The printer connector ${connector} did not finish adding ${name} within 10 minutes.`;
export const ADD_PRESS_AGAIN = 'Press Add printer again.';
export const ADD_REMOVED = (who, name) => `${who} removed ${name} before it was added.`;
export const ADD_IT_AGAIN = 'Add it again to send to it.';

// ---- the kind of printer (docs/specs/2026-12-29-prusa-printers-design.md, "What a user sees" and
// "Printer connectors of different ages", word for word)
export const KIND_OF_PRINTER = 'Kind of printer';
export const BAMBU_LAB = 'Bambu Lab';
export const PRUSA = 'Prusa';
export const MODEL_OF_PRUSA = 'Model';
export const CHOOSE_A_MODEL = 'Choose a model';
export const USERNAME_LABEL = 'Username';
export const PASSWORD_LABEL = 'Password';
export const NEW_USERNAME = 'New username';
export const NEW_PASSWORD = 'New password';
// The computer a printer connector runs on, by the system it reports.
export const COMPUTER_OF = { macOS: 'a Mac', Windows: 'a Windows computer', Linux: 'a Linux computer' };
// A printer connector that cannot add a Prusa, by the word of its `adds`; `what` "Prusa printer" or a model.
export const CANNOT_ADD_PRUSA = {
  restart: (connector, what) => `${connector} cannot add a ${what} yet. Restart it on its computer: it then brings itself up to date.`,
  not_out: (connector, what, computer) => `${connector} cannot add a ${what} yet. The printer connector for ${computer} that can add one is not out yet, so a restart does not help. Look here again later.`,
  not_known: (connector, what) => `${connector} cannot add a ${what} yet. Restart it on its computer. If this line is still here after that, the printer connector that can add one is not out yet for that computer.`,
};
// The same of a printer connector whose Prusa was added before: "use" in place of "add".
export const CANNOT_USE_PRUSA = {
  restart: (connector, what) => `${connector} cannot use a ${what} yet. Restart it on its computer: it then brings itself up to date.`,
  not_out: (connector, what, computer) => `${connector} cannot use a ${what} yet. The printer connector for ${computer} that can use one is not out yet, so a restart does not help. Look here again later.`,
  not_known: (connector, what) => `${connector} cannot use a ${what} yet. Restart it on its computer. If this line is still here after that, the printer connector that can use one is not out yet for that computer.`,
};
export const CAN_ADD_IT = (connector) => `${connector} can add it.`;
export const ADD_IT_TO = (connector) => `Add it to ${connector}`;
// The results of a Prusa's addition (contracts/wizard-front-server.md).
// (a printer with its own PrusaLink: the menu is Prusa's firmware's, Settings, Network, PrusaLink)
export const ADD_BUILT_IN_REJECTED = ['PrusaLink rejected the username or the password.', 'Type the ones the printer\'s screen shows under Settings, Network, PrusaLink, then press Add printer again.'];
export const ADD_BUILT_IN_SILENT = ['Nothing answered at that IP address within 15 seconds.', 'Check the IP address on the printer\'s screen, that the printer is on, and that PrusaLink is enabled there under Settings, Network, PrusaLink.'];
export const ADD_BUILT_IN_NOT_TOLD = ['PrusaLink answered, but it did not say which printer it is.', 'Check that the printer has finished starting, then press Add printer again.'];
export const FLOW_NOT_TOLD = (name) => `PrusaLink does not say whether its nozzle is High Flow. If it is, choose ${name} here and add that nozzle.`;
export const STATED_MODEL = (model) => `The printer says that it is a ${model}.`;
export const ADD_PRUSA_REJECTED = ['PrusaLink rejected the username or the password.', 'Type the ones that open the PrusaLink page of the printer, then press Add printer again.'];
export const ADD_PRUSA_SILENT = ['Nothing answered at that IP address within 15 seconds.', 'Check the IP address on the printer\'s screen, and that the printer and its Raspberry Pi are on.'];
export const ADD_NOT_PRUSALINK = ['What answered at that IP address is not PrusaLink.', 'Check the IP address on the printer\'s screen.'];
export const ADD_OTHER_MODEL = ['The printer at that IP address is not a Prusa MK3S+.', 'Choose the right one under Model.'];
export const ADD_PRINTER_NOT_TOLD = ['PrusaLink answered, but it has not reached its printer.', 'Check that the printer is on and that its cable to the Raspberry Pi is in place, then press Add printer again.'];
export const ADD_PRUSALINK_TOO_OLD = ['This PrusaLink is too old for PenguinSlicer.', 'Update PrusaLink to version 0.7 or later, then press Add printer again.'];
