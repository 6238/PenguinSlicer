// The review fixes' sentences outside src/sentences/ (as tests/sentence-keys/2A.js describes): the
// tenth case, connector_needs_restart, and the steps of a listed printer pointing to its screen in
// the configuration's Printers section (src/outage-sentences.js).
const NAMES = { printer: 'Shop H2S', connector: 'Workshop laptop' };
const NO_NAMES = { printer: null, connector: null };
const BOTH = [[NAMES], [NO_NAMES]];

export const KEYS = [
  { module: 'outage-sentences.js', key: 'NEEDS_RESTART_FIRST', args: BOTH },
  { module: 'outage-sentences.js', key: 'NEEDS_RESTART_UNTIL', args: BOTH },
  { module: 'outage-sentences.js', key: 'NEEDS_RESTART_STEP', args: BOTH },
  { module: 'outage-sentences.js', key: 'REJECTED_WORKS_LISTED', args: BOTH },
  { module: 'outage-sentences.js', key: 'OTHER_PRINTER_WORKS_LISTED', args: BOTH },
  { module: 'outage-sentences.js', key: 'SEND_OFF_RESTART' },
  // each replacement of a listed printer's steps, said in its own words (the phrase it replaces
  // is the design's sentence of before, which names the field below in quotation marks)
  { module: 'outage-sentences.js', key: 'LISTED_WORDS', args: BOTH },
];
