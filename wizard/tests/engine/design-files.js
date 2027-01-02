// What the tests of design files share: a file of tests/fixtures/design-files/, and the table of
// settings as the slice service gives it.
import { readFileSync } from 'node:fs';

const at = (path) => new URL(`../../../${path}`, import.meta.url);
export const example = (path) => JSON.parse(readFileSync(at(`contracts/examples/${path}.json`), 'utf8'));
export const designFile = (name) => new Uint8Array(readFileSync(at(`wizard/tests/fixtures/design-files/${name}`)));

export function tableOfSettings() {
  const table = JSON.parse(readFileSync(at('slice/src/penguin_slice/settings/table.json'), 'utf8'));
  return { ...table, catalog: example('settings-table-2').catalog };
}
