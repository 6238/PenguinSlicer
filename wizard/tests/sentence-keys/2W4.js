// Unit 2W4's sentences outside src/sentences/send-sentences.js, as tests/sentence-keys/2A.js
// describes: the plate-clear line's first words naming the printer and its printer connector, whose
// "plate" is the printer's own.
const PRINTER = { name: 'Shop H2S', printer_connector: { id: 'd3f8a61c09b27e450', name: 'Workshop laptop' } };

export const KEYS = [
  { module: 'send-choice.js', key: 'plateClearOf', args: [[PRINTER, 1], [PRINTER, 2]], plate: true },
];
