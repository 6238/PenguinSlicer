// What a page does with the browser's storage, step by step, for the boundary between stage 2 and
// stage 3 (tests/stage-boundary-3.test.js, unit 3A): the opening, the user's two choices, a plate
// with a part, a filament, a profile and changes on the Send step, its target, nozzle chosen and a
// sliced plate for a printer type and nozzle, the user's last printer, and an ending's badge drawn
// and seen. tests/fakes/before/stage-2-storage.json is what the page of stage 2 wrote doing these
// (recorded at main 944872d9, the end of stage 2); the test does the same on the page as it is now.
import { createSeenEndings } from '../../src/seen-endings.js';

export const USER = '5f0c2a9e1b7d4c3a8e6f1234';
export const GROUPS = [{ id: '61a9c0d2e4b7f80012345678', name: '6238 (Popcorn Penguins)' }];
export const PART = { sha256: 'ab'.repeat(32), units: 'mm', name: 'Bracket', saved: true };
export const TARGET = { printer: 'p2179899153f1b1a3', name: 'Shop H2S' };
export const NOZZLE = { diameter_mm: 0.6, flow: 'high_flow' };
export const SLICE_KEY = 'Bambu Lab H2S 0.6 nozzle|high_flow';
export const ENDING = { id: 'e0123456789abcdef', ended: 'done' };

export async function playPage(storage, clock) {
  await storage.begin({ user: USER, groups: GROUPS });
  await storage.setChoice('uploadUnits', 'in');
  await storage.setChoice('currentGroup', GROUPS[0].id);
  await storage.update({
    step: 'send', advanced: false, parts: [PART], instances: [],
    settings: { filament: 'PETG', profile: 'Structural', config_filament_id: 'dpetg', config_profile_id: 'dpetgstruct', changes: { wall_loops: '4', nozzle_temperature: '250' } },
  });
  await storage.setPlateTarget({ target: TARGET, nozzle: NOZZLE });
  await storage.setPlateSlice(SLICE_KEY, 's-0001');
  await storage.setLastPrinter(GROUPS[0].id, TARGET.printer);
  const seen = createSeenEndings({ storage, clock, line: () => {}, where: () => ({ group: GROUPS[0].id, printer: TARGET.printer }) });
  await seen.badgeDrawn(ENDING);
  await seen.acted(ENDING);
  await storage.written();
}
