// The names and values of settings as older versions of Orca Slicer and Bambu Studio write them, as
// the names and values of today (the design of Fri 2027-01-01, "Names and values of other
// versions"). The tables are facts read in Orca 2.4.2's source, which renames the same ones when it
// opens an older preset; none of its code is here.
//
//   currentSettings(values)     a Map of name to list of values, from the preset's own such Map: a
//                               name of before under the name of today (the name of today wins where
//                               the preset holds both), and a value of before as the value of today

const RENAMED = {
  enable_wipe_tower: 'enable_prime_tower', wipe_tower_width: 'prime_tower_width', wiping_volume: 'prime_volume',
  wipe_tower_brim_width: 'prime_tower_brim_width', prime_tower_extra_rib_length: 'wipe_tower_extra_rib_length',
  prime_tower_rib_width: 'wipe_tower_rib_width', prime_tower_fillet_wall: 'wipe_tower_fillet_wall',
  bridge_fan_speed: 'overhang_fan_speed', cooling: 'slow_down_for_layer_cooling', chamber_temperatures: 'chamber_temperature',
  infill_extruder: 'sparse_infill_filament_id', sparse_infill_filament: 'sparse_infill_filament_id',
  solid_infill_extruder: 'internal_solid_filament_id', solid_infill_filament: 'internal_solid_filament_id',
  top_solid_infill_filament: 'top_surface_filament_id', bottom_solid_infill_filament: 'bottom_surface_filament_id',
  perimeter_extruder: 'outer_wall_filament_id', wall_filament: 'outer_wall_filament_id', wall_filament_id: 'outer_wall_filament_id',
  outer_wall_filament: 'outer_wall_filament_id', inner_wall_filament: 'inner_wall_filament_id',
  wipe_tower_extruder: 'wipe_tower_filament', support_material_extruder: 'support_filament',
  support_material_interface_extruder: 'support_interface_filament', support_material_angle: 'support_angle',
  support_material_enforce_layers: 'enforce_support_layers', wall_infill_order: 'wall_sequence',
  rotate_solid_infill_direction: 'solid_infill_rotate_template', sparse_infill_anchor: 'infill_anchor',
  sparse_infill_anchor_max: 'infill_anchor_max', initial_layer_flow_ratio: 'bottom_solid_infill_flow_ratio',
  ironing_direction: 'ironing_angle', counterbole_hole_bridging: 'counterbore_hole_bridging',
  extruder_clearance_max_radius: 'extruder_clearance_radius', timelapse_no_toolhead: 'timelapse_type',
};

// Values of before, by the name the setting has today.
const ONE_LINE = { 'zig-zag': 'rectilinear' };
const VALUES = {
  timelapse_type: { 2: '0' },
  support_type: { normal: 'normal(manual)', tree: 'tree(manual)', 'hybrid(auto)': 'tree(auto)' },
  support_base_pattern: { none: 'hollow' },
  overhang_fan_threshold: { '5%': '10%' },
  ensure_vertical_shell_thickness: { 0: 'ensure_moderate', 1: 'ensure_all' },
  draft_shield: { limited: 'disabled' },
  wall_direction: { auto: 'ccw' },
  wall_sequence: {
    'inner wall/outer wall/infill': 'inner wall/outer wall', 'infill/inner wall/outer wall': 'inner wall/outer wall',
    'outer wall/inner wall/infill': 'outer wall/inner wall', 'infill/outer wall/inner wall': 'outer wall/inner wall',
    'inner-outer-inner wall/infill': 'inner-outer-inner wall',
  },
  sparse_infill_pattern: ONE_LINE, top_surface_pattern: ONE_LINE, bottom_surface_pattern: ONE_LINE,
  internal_solid_infill_pattern: ONE_LINE, ironing_pattern: ONE_LINE, support_ironing_pattern: ONE_LINE,
};
// The names whose filament number 1 meant the one filament, which the names of today write as 0.
const FILAMENT_NUMBERS = new Set(Object.entries(RENAMED).filter(([, now]) => now.endsWith('_filament_id')).map(([before]) => before));

export function currentSettings(values) {
  const now = new Map();
  for (const [name, list] of values) {
    const renamed = Object.hasOwn(RENAMED, name) ? RENAMED[name] : name;
    if (renamed !== name && values.has(renamed)) continue;
    const words = Object.hasOwn(VALUES, renamed) ? VALUES[renamed] : {};
    now.set(renamed, list.map((v) => {
      if (FILAMENT_NUMBERS.has(name) && v === '1') return '0';
      return Object.hasOwn(words, v) ? words[v] : v;
    }));
  }
  // Bambu Studio's own forms of two settings Orca Slicer writes as a switch and a choice
  const oneWall = now.get('top_one_wall_type');
  if (oneWall && !now.has('only_one_wall_top')) {
    now.set('only_one_wall_top', [oneWall[0] === 'none' || oneWall[0] === 'not apply' ? '0' : '1']);
    now.delete('top_one_wall_type');
  }
  const ribs = now.get('prime_tower_rib_wall');
  if (ribs && ribs[0] === '1' && !now.has('wipe_tower_wall_type')) {
    now.set('wipe_tower_wall_type', ['rib']);
    now.delete('prime_tower_rib_wall');
  }
  const ironing = now.get('ironing_angle');
  if (ironing && ironing[0].startsWith('-')) now.set('ironing_angle', ['0']);
  return now;
}
