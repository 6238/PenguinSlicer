// The sentences unit 2A changed outside src/sentences/, by module and key, with the arguments that
// fill them for tests/sentences-rules.test.js. Each wizard unit of the build lists its own in a file
// of this folder (2W1.js, 2W2.js, 2W3.js, 2W4.js): `KEYS`, each {module, key, args?, plate?}, where
// `module` is a path under src/, `args` the arguments of a sentence that is a function (each
// argument list a call; a name argument may be {printer, connector}), and `plate: true` only for the
// plate-clear line, whose "plate" is the printer's own.
const NAMES = { printer: 'Shop H2S', connector: 'Workshop laptop' };

export const KEYS = [
  { module: 'printer-sentences.js', key: 'CLEAR_PLATE', args: [[null], [NAMES]], plate: true },
  ...['OFFLINE_FIRST', 'REJECTED_FIRST', 'CANNOT_CONNECT', 'ACCEPTED', 'REJECTED_THAT', 'PENDING', 'RESTARTED_FIRST', 'TOO_OLD']
    .map((key) => ({ module: 'outage-sentences.js', key, args: [[null], [NAMES]] })),
  ...['LAST_CONNECTED', 'NOT_CONNECTED_SINCE_PAIRED', 'DISCONNECTED_AT_LEAST']
    .map((key) => ({ module: 'outage-sentences.js', key, args: [['at 2:15 pm', null], ['at 2:15 pm', NAMES]] })),
  ...['SENDING', 'CONNECTOR_OFFLINE_KEEPS_TRYING', 'STAYED_OFFLINE']
    .map((key) => ({ module: 'outage-sentences.js', key, args: [['access code', null], ['access code', NAMES]] })),
  { module: 'outage-sentences.js', key: 'CONNECTED_AT', args: [['192.168.1.40', null], ['192.168.1.40', NAMES]] },
];
