// The values the built-in default's profiles hold for filament settings the page does not offer
// (names outside the table's filament_settings: G-Flex PETG's filament id, vendor, range and the
// rest), each name with every value a profile of the built-in default gives it. Such a setting came
// with PenguinSlicer: a profile holding one at one of these values (a profile added from G-Flex PETG's
// Standard, or saved from it by Save as profile) holds a setting PenguinSlicer has, which is listed
// under "Also set by" and never marked lost, and the slice service takes it (its own copy,
// slice/src/penguin_slice/default_profile_values.json, by the same rule). Any other value of such a
// name is a setting PenguinSlicer no longer has.
//
// Copied from contracts/examples/configuration-default-2.json, the built-in default in format 2, and
// held equal to it by tests/built-in-held.test.js (no component reads another's files); change the
// two together when the built-in default changes.
export const BUILT_IN_DEFAULT_VERSION = '2026-12-14.1';

export const BUILT_IN_HELD = Object.freeze({
  counter_coef_2: Object.freeze(['0.0058']),
  counter_coef_3: Object.freeze(['0.0107']),
  counter_limit_max: Object.freeze(['0.15']),
  counter_limit_min: Object.freeze(['0.01']),
  filament_id: Object.freeze(['PMPE20']),
  filament_prime_volume: Object.freeze(['50']),
  filament_velocity_adaptation_factor: Object.freeze(['0.5']),
  filament_vendor: Object.freeze(['Polymaker']),
  hole_coef_2: Object.freeze(['-0.0042']),
  hole_coef_3: Object.freeze(['0.2006']),
  hole_limit_max: Object.freeze(['0.2']),
  hole_limit_min: Object.freeze(['0.09']),
  impact_strength_z: Object.freeze(['10.6']),
  nozzle_temperature_range_high: Object.freeze(['240']),
});
