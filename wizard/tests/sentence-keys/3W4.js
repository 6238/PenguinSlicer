// Unit 3W4's sentences outside src/sentences/, as tests/sentence-keys/2A.js describes; its sentences
// in src/sentences/history-sentences.js are read whole. LINE_SENTENCE of config-sentences.js is read
// whole too, but only with a name in place of its line: here each line unit 3W4 gave it a sentence
// for is read as its sentence.
const LINES = [
  { what: 'put_back', how: 'changed', name: 'Shop H2S', value: '2026-12-16T00:32:04Z' },
  { what: 'put_back', how: 'changed', name: 'Shop H2S' },
  { what: 'put_back_file', how: 'changed', name: 'Shop H2S', file_name: 'penguinslicer-6238-2026-12-15.json' },
  { what: 'replaced_from_file', how: 'changed', name: 'Shop H2S', value: 'Northside Makers', file_name: 'penguinslicer-northside-2026-12-10.json' },
  { what: 'printer', how: 'added', name: 'Shop H2S', connector_name: 'Workshop laptop' },
  { what: 'printer', how: 'renamed', name: 'Garage H2S', old_name: 'Shop H2S' },
  { what: 'printer', how: 'removed', name: 'Shop H2S', connector_name: 'Workshop laptop' },
  { what: 'printer_connector', how: 'added', name: 'Workshop laptop' },
  { what: 'printer_connector', how: 'renamed', name: 'Workshop laptop', old_name: 'Shop' },
  { what: 'printer_connector', how: 'removed', name: 'Workshop laptop' },
  { what: 'nozzle', how: 'added', name: 'Shop H2S', nozzle: { diameter_mm: 0.4, flow: 'standard' } },
  { what: 'nozzle', how: 'removed', name: 'Shop H2S', nozzle: { diameter_mm: 0.6, flow: 'high_flow' } },
  { what: 'more', count: 3 },
];

export const KEYS = [
  { module: 'sentences/config-sentences.js', key: 'LINE_SENTENCE', args: LINES.map((line) => [line, 480]) },
];
