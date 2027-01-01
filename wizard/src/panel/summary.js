// The plate summary (decision 4), on every step: "1 part · 1 instance", then "PETG · Structural" and, while there are changes, the pill "+2 changes", which
// opens the change details: one plain line for each change; then, from several printers (unit
// 2W3), the plate's target and the nozzle chosen, "Shop H2S · 0.6 mm High Flow nozzle" ("Bambu Lab
// H2S · …" for a printer type, "… · Nozzle not known" with no nozzle chosen). The first two
// lines are cut with "…" where the panel is narrow; the third wraps, so that it names the whole build plate.
import { nozzleWords, targetLabel } from '../plate-target.js';
import { BUILD_PLATE_NAMES, CHANGES_PILL, CHANGES_PILL_TIP, PARTS_AND_INSTANCES, SUMMARY_BUILD_PLATE, SUMMARY_NOZZLE_NOT_KNOWN, SUMMARY_TARGET } from '../sentences.js';

// One change's line: "Quality › Resolution: 0.014 mm (profile 0.012 mm)". The section and label
// come from the table of settings, or a quick change's own words where it has one.
export function changeLine({ section, label, value, profile }) {
  return `${section} › ${label}: ${value} (profile ${profile})`;
}

// The third line, or null while the plate has no target. A change held at the Send step for a
// nozzle its printer type lacks (`heldTarget`, sending.js's) is named in its place. The build plate ends it
// where the printer type and nozzle give a choice of one.
export function targetLine(plate, ctx = {}) {
  const target = plate.heldTarget ?? plate.target;
  if (!target) return null;
  const label = targetLabel(target, ctx);
  if (!plate.nozzle) return SUMMARY_NOZZLE_NOT_KNOWN(label);
  const line = SUMMARY_TARGET(label, nozzleWords(plate.nozzle));
  return ctx.buildPlate && !plate.heldTarget ? SUMMARY_BUILD_PLATE(line, BUILD_PLATE_NAMES[ctx.buildPlate]) : line;
}

// What the summary shows for `plate`: {first, second, secondFull, pill, third}; `second` null until
// the filament is known. `ctx` is {printers, catalogPrinters} (plate-target.js contextOf), for the
// target's name, with `buildPlate`, the word to name or null (build-plate.js buildPlateOf).
export function summaryModel(plate, ctx = {}) {
  const count = plate.changes.length;
  return {
    first: PARTS_AND_INSTANCES(plate.parts, plate.instances),
    second: plate.filament && plate.profile ? `${plate.filament} · ${plate.profile}` : null,
    secondFull: `${plate.filamentFull ?? plate.filament} · ${plate.profile}`,
    pill: count ? { text: CHANGES_PILL(count), tip: CHANGES_PILL_TIP(plate.profile), lines: plate.changes.map(changeLine) } : null,
    third: targetLine(plate, ctx),
  };
}
