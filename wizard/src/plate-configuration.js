// The plate configuration the page submits (wizard/README-details.md, "Submitting a plate";
// contracts/plate-configuration.md, "Fields in phase 2" and "From a profile to a plate
// configuration"), made from the tab's stored plate:
//   plate_id        the stored plate's id
//   submission_id   the submission's value, made by the caller each time the page decides to slice
//   parts           each part an instance names, under the page's own key (p1, p2… in the order of
//                   the plate's parts), with its name, sha256 and units, and `overrides`, its own
//                   changes, only where it has any
//   instances       the Layout step's instances, each with its ref, orientation or rotation, angle
//                   and the centre of its footprint (the stored plate keeps them in the form
//                   p_plate = Rz(angle) M p_part + t, which instanceTurn writes as the contract asks)
//   printer, filament, process   the chosen profile's
//   build_plate     the plate's, when it is another than Textured PEI and the table lists it for the
//                   printer type and nozzle; left out it is Textured PEI, so that a slice of before
//                   keeps its fingerprint
//   nozzle_flow     the chosen profile's, when the configuration names one (its new form,
//                   worked out for the printer type and nozzle by configuration.js)
//   overrides       the chosen profile's own overrides, with the user's changes on top (the
//                   Settings step leaves out a change put back to the profile's value)
//   filament_overrides  the chosen profile's filament changes, written for the nozzle's flow; left
//                   out when it has none
//   local_time      the browser's clock, YYYYMMDD-HHMM
//   config_filament_id, config_profile_id  the configuration's ids of the filament and profile,
//                   when it names them, which the front server writes into the slice job's line
//                   and removes before the plate configuration reaches the slice service
// The fingerprint, by which the page knows whether the plate is already sliced as it stands, is a
// hash of the plate configuration less its two ids, the configuration's two ids (which name the
// profile, not what is sliced) and its local time (which moves every minute).
//
// From stage 3 before other Onshape groups (unit 3W2), given the table of settings: the plate's
// changes of filament settings go into `filament_overrides` over the profile's, the others into
// `overrides`; and a profile holding a saved setting the table lacks, or a value its entry refuses,
// is not made into a plate configuration at all, with the page's own report (profileRefusal), the
// slice service's codes being the backstop. A built-in default profile is never refused (below).
import { TEXTURED_PEI } from './build-plate.js';
import { isBuiltInId } from './config/differences.js';
import { entryOf, settingMarks } from './config/profile-changes.js';
import { MAX_INSTANCES } from './geometry/constants.js';
import { instanceTurn } from './geometry/turn.js';
import { ADVANCED_SETTING_LOST, ADVANCED_SETTING_LOST_TODO, ADVANCED_VALUE_REFUSED } from './sentences.js';
import { formatValue, splitChanges } from './settings.js';

const NAME_CHARS = 200;
const wholeAngle = (deg) => ((Math.round(deg) % 360) + 360) % 360;
const two = (n) => String(n).padStart(2, '0');
const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

// A moment as YYYYMMDD-HHMM in the browser's time zone, or in the one `offsetMin` minutes behind
// UTC (as Date's getTimezoneOffset counts them), for a user whose clock is not this machine's.
export function localTime(ms, offsetMin = new Date(ms).getTimezoneOffset()) {
  // the local time's own figures, read as if they were UTC's
  const local = new Date(ms - offsetMin * 60_000);
  return `${local.getUTCFullYear()}${two(local.getUTCMonth() + 1)}${two(local.getUTCDate())}-${two(local.getUTCHours())}${two(local.getUTCMinutes())}`;
}

// The chosen filament and profile of the configuration, by the stored plate's ids first, then by
// its names (a plate stored before the ids).
function chosen(configuration, settings) {
  if (!configuration || !Array.isArray(configuration.filaments) || !settings) return null;
  const byId = (list, id) => (typeof id === 'string' && id ? list.find((x) => x.id === id) : undefined);
  const filament = byId(configuration.filaments, settings.config_filament_id) ?? configuration.filaments.find((f) => f.name === settings.filament);
  if (!filament || !Array.isArray(filament.profiles)) return null;
  const profile = byId(filament.profiles, settings.config_profile_id) ?? filament.profiles.find((p) => p.name === settings.profile);
  return profile ? { filament, profile } : null;
}

// The page's own report for a profile it will not submit, or null: the first of its saved changes
// the table lacks ("Low fan holds pressure_advance, a setting PenguinSlicer no longer has.") or whose
// value the setting's entry refuses, with every such name in the detail. No table, no refusal.
// A built-in default profile is never refused here: the slice service's fast suite holds every one
// to its checks on every printer type, and it may set filament settings the page does not offer
// (G-Flex PETG's filament id and vendor). Only a profile the Onshape group added is checked, and a
// setting the table lacks held at a value a built-in default profile holds (one copied from G-Flex
// PETG's Standard) is a setting PenguinSlicer has, not refused (settingMarks, heldByBuiltIn).
export function profileRefusal(profile, table) {
  if (!table || !profile || isBuiltInId(profile.id)) return null;
  const values = {
    ...(isObject(profile.overrides) ? profile.overrides : {}),
    ...(isObject(profile.filament_overrides) ? profile.filament_overrides : {}),
  };
  const marks = Object.entries(settingMarks(values, table));
  if (!marks.length) return null;
  const [name, mark] = marks[0];
  const found = mark === 'lost' ? null : entryOf(table, name).entry;
  const message = found === null
    ? ADVANCED_SETTING_LOST(profile.name, name)
    : ADVANCED_VALUE_REFUSED(profile.name, found.full_label || found.label, formatValue(found, values[name]));
  return {
    // the contract's code of a plate the page will not submit for its profile (contracts/
    // error-report.md, "The wizard's own"), with Back to Settings, where another profile is chosen
    code: 'wizard.plate_not_ready',
    message,
    remedy: ADVANCED_SETTING_LOST_TODO(profile.name),
    retryable: false,
    detail: `profile ${profile.id} holds settings the table of settings refuses: ${marks.map(([n, m]) => `${n} (${m})`).join(', ')}`,
  };
}

// plateConfiguration({plate, configuration, plateId, submissionId, now, offsetMin, table}) is {configuration,
// problem}: the plate configuration, or null with what stops the page making one (and `report`, the
// error report to show, when the profile is refused). `table` is the table of settings, null when
// not read; `offsetMin` is localTime's.
export function plateConfiguration({ plate, configuration, plateId, submissionId, now, offsetMin, table = null }) {
  if (!configuration) return { configuration: null, problem: 'the configuration is not read yet' };
  const settings = plate.settings ?? {};
  const found = chosen(configuration, settings);
  if (!found) return { configuration: null, problem: `the configuration has no profile ${settings.profile} of ${settings.filament}` };
  const { filament, profile } = found;
  if (!profile.filament || !profile.process) {
    return { configuration: null, problem: `the catalog gives profile ${profile.name} of ${filament.name} no ${profile.filament ? 'Orca print settings' : 'filament profile'} for ${profile.printer} ${profile.nozzle_flow ?? ''}`.trim() };
  }
  const refusal = profileRefusal(profile, table);
  if (refusal) return { configuration: null, problem: refusal.detail, report: refusal };
  const own = splitChanges(settings.changes, table);
  const filamentOverrides = { ...(isObject(profile.filament_overrides) ? profile.filament_overrides : {}), ...own.filament_overrides };

  const row = (table?.catalog?.printers ?? []).find((p) => p.name === profile.printer && p.nozzle_flow === profile.nozzle_flow);
  const buildPlate = plate.build_plate && plate.build_plate !== TEXTURED_PEI && row?.build_plates?.includes(plate.build_plate) ? plate.build_plate : null;

  const byKey = new Map(plate.parts.map((p) => [`${p.sha256}.${p.units}`, p]));
  const placed = (plate.instances ?? []).filter((i) => byKey.has(i.part));
  const named = new Set(placed.map((i) => i.part));
  const refs = new Map();
  const parts = {};
  for (const part of plate.parts) {
    const key = `${part.sha256}.${part.units}`;
    if (!named.has(key) || refs.has(key)) continue;
    const ref = `p${refs.size + 1}`;
    refs.set(key, ref);
    parts[ref] = {
      name: String(part.name ?? 'part').slice(0, NAME_CHARS) || 'part', sha256: part.sha256, units: part.units,
      ...(isObject(part.changes) && Object.keys(part.changes).length ? { overrides: { ...part.changes } } : {}),
    };
  }
  const instances = placed.map((i) => ({ ref: refs.get(i.part), ...instanceTurn(i.lay, wholeAngle(i.angle)), x: i.x, y: i.y }));
  return {
    configuration: {
      plate_id: plateId,
      submission_id: submissionId,
      parts,
      instances,
      printer: profile.printer,
      ...(profile.nozzle_flow ? { nozzle_flow: profile.nozzle_flow } : {}),
      ...(buildPlate ? { build_plate: buildPlate } : {}),
      filament: profile.filament,
      process: profile.process,
      overrides: { ...(profile.overrides ?? {}), ...own.overrides },
      ...(Object.keys(filamentOverrides).length ? { filament_overrides: filamentOverrides } : {}),
      local_time: localTime(now, offsetMin),
      ...(filament.id && profile.id ? { config_filament_id: filament.id, config_profile_id: profile.id } : {}),
    },
    problem: null,
  };
}

// Whether the stored plate's instances make up its parts' quantities: each part has as many
// instances as its quantity (held at MAX_INSTANCES, as the Layout step holds it). The Parts step
// changes only a part's quantity, and the Layout step places or takes away instances when it
// next joins them, so a plate whose instances do not make up its quantities is a changed plate
// even while its plate configuration is still the sliced plate's.
export function laidOut(plate) {
  const count = new Map();
  for (const i of plate.instances ?? []) count.set(i.part, (count.get(i.part) ?? 0) + 1);
  return plate.parts.every((p) => (count.get(`${p.sha256}.${p.units}`) ?? 0) === Math.min(p.quantity ?? 1, MAX_INSTANCES));
}

// The body's size as sent, in bytes of UTF-8.
export function bodyBytes(configuration) {
  return new TextEncoder().encode(JSON.stringify(configuration)).length;
}

// A hash of the plate configuration less its plate_id, submission_id, local_time and the
// configuration's two ids: 53 bits of cyrb53 over its JSON, written in hexadecimal. It tells one
// plate from a changed one, nothing more.
export function fingerprint(configuration) {
  const { plate_id: _p, submission_id: _s, local_time: _t, config_filament_id: _f, config_profile_id: _c, ...rest } = configuration;
  const text = JSON.stringify(rest);
  let h1 = 0xdeadbeef;
  let h2 = 0x41c6ce57;
  for (let i = 0; i < text.length; i += 1) {
    const ch = text.charCodeAt(i);
    h1 = Math.imul(h1 ^ ch, 2654435761);
    h2 = Math.imul(h2 ^ ch, 1597334677);
  }
  h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
  h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
  return (4294967296 * (2097151 & h2) + (h1 >>> 0)).toString(16);
}
