// What the tests of design files share: a file of tests/fixtures/design-files/, and the table of
// settings with `for_one_part` as the slice service gives it. The stored table does not hold that
// yet: here it is false for the settings below, which Orca keeps for the whole plate, and true for the rest.
import { readFileSync } from 'node:fs';

const at = (path) => new URL(`../../../${path}`, import.meta.url);
export const example = (path) => JSON.parse(readFileSync(at(`contracts/examples/${path}.json`), 'utf8'));
export const designFile = (name) => new Uint8Array(readFileSync(at(`wizard/tests/fixtures/design-files/${name}`)));

const OF_THE_PLATE = /^(?:travel_speed|travel_acceleration|skirt_.*|enable_prime_tower|prime_tower_.*|print_sequence|spiral_mode)$/;
export function tableOfSettings() {
  const table = JSON.parse(readFileSync(at('slice/src/penguin_slice/settings/table.json'), 'utf8'));
  for (const entry of table.settings) entry.for_one_part = !OF_THE_PLATE.test(entry.name);
  return { ...table, catalog: example('settings-table-2').catalog };
}
