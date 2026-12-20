// The plate summary (decision 4): none on the Parts step; from the Settings step on, "1 part · 1
// instance", then "PETG · Structural" and, while there are changes, the pill "+2 changes", which
// opens the change details: one plain line for each change; then, from several printers (unit
// 2W3), the plate's target and the nozzle chosen, "Shop H2S · 0.6 mm High Flow nozzle" ("Bambu Lab
// H2S · …" for a printer type, "… · Nozzle not known" with no nozzle chosen). Each line is one line,
// cut with "…" where the panel is narrow, never wrapping.
import { nozzleWords, targetLabel } from '../plate-target.js';
import { CHANGES_PILL, CHANGES_PILL_TIP, PARTS_AND_INSTANCES, SUMMARY_NOZZLE_NOT_KNOWN, SUMMARY_TARGET } from '../sentences.js';

// One change's line: "Quality › Resolution: 0.014 mm (profile 0.012 mm)". The section and label
// come from the table of settings, or a quick change's own words where it has one.
export function changeLine({ section, label, value, profile }) {
  return `${section} › ${label}: ${value} (profile ${profile})`;
}

// The third line, or null while the plate has no target. A change held at the Send step for a
// nozzle its printer type lacks (`heldTarget`, sending.js's) is named in its place.
export function targetLine(plate, ctx = {}) {
  const target = plate.heldTarget ?? plate.target;
  if (!target) return null;
  const label = targetLabel(target, ctx);
  return plate.nozzle ? SUMMARY_TARGET(label, nozzleWords(plate.nozzle)) : SUMMARY_NOZZLE_NOT_KNOWN(label);
}

// What the summary shows on `step` for `plate`: {first, second, secondFull, pill, third}; null on
// the Parts step. `ctx` is {printers, catalogPrinters} (plate-target.js contextOf), for the
// target's name.
export function summaryModel(step, plate, ctx = {}) {
  if (step === 'parts') return null;
  const count = plate.changes.length;
  return {
    first: PARTS_AND_INSTANCES(plate.parts, plate.instances),
    second: `${plate.filament} · ${plate.profile}`,
    secondFull: `${plate.filamentFull ?? plate.filament} · ${plate.profile}`,
    pill: count ? { text: CHANGES_PILL(count), tip: CHANGES_PILL_TIP(plate.profile), lines: plate.changes.map(changeLine) } : null,
    third: targetLine(plate, ctx),
  };
}
