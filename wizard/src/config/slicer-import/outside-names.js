// The names a preset may hold that PenguinSlicer's table of settings does not (the design of Fri
// 2027-01-01, "What is not taken"): which of them only keep records, and for the rest the label both
// programs show and the value that changes nothing. Names, labels and defaults are facts read in
// Orca 2.4.2's source and Bambu Studio's. tests/slicer-import-outside.test.js holds the list to the
// slice service's classification: every name it leaves out of the table is here.
//
//   isRecord(name)       whether a name only records something (who made the preset and for what, a
//                        colour, a note) or is one neither program uses any longer: never told
//   outsideReason(name)  why its value is not taken: 'gcode', 'script' (a program to run) or 'unknown'
//   changesNothing(name, list)
//                        whether its values leave the print as it is: each one the program's own
//                        default, or G-code or a script that is empty or only comments
//   outsideLabel(name)   the label the user knows, or words made from a name not listed

const RECORDS = new Set([
  // the preset itself
  'type', 'name', 'from', 'version', 'inherits', 'instantiation', 'is_custom_defined', 'setting_id', 'base_id', 'user_id',
  'updated_time', 'sync_info', 'description', 'print_settings_id', 'filament_settings_id', 'printer_settings_id', 'filament_id',
  'filament_ids', 'print_extruder_id', 'print_extruder_variant', 'filament_extruder_variant', 'filament_self_index',
  'compatible_printers', 'compatible_printers_condition', 'compatible_prints', 'compatible_prints_condition', 'different_settings_to_system',
  'renamed_from', 'include',
  // the spool and notes about it
  'filament_vendor', 'filament_colour', 'default_filament_colour', 'filament_multi_colour', 'filament_colour_type', 'filament_notes', 'notes', 'process_notes',
  'nozzle_temperature_range_low', 'nozzle_temperature_range_high', 'impact_strength_z', 'filament_printable', 'filament_extruder_compatibility',
  'filament_ingredients_safe', 'filament_emission_safe', 'filament_contact_safe', 'filament_metal_stickiness',
  'filament_dev_ams_drying_ams_limitations', 'filament_dev_ams_drying_temperature', 'filament_dev_ams_drying_time',
  'filament_dev_ams_drying_heat_distortion_temperature', 'filament_dev_chamber_drying_bed_temperature', 'filament_dev_chamber_drying_time',
  'filament_dev_drying_softening_temperature', 'filament_dev_drying_cooling_temperature',
  // used by neither program any longer
  'adaptive_layer_height', 'bed_temperature', 'bed_temperature_initial_layer', 'bed_temperature_difference', 'max_volumetric_speed', 'max_print_speed',
  'support_sharp_tails', 'support_remove_small_overhangs', 'support_with_sheath', 'support_closing_radius', 'tree_support_collision_resolution',
  'tree_support_with_infill', 'extra_flush_volume', 'spaghetti_detector', 'z_hop_type', 'z_lift_type', 'remove_freq_sweep', 'remove_bed_leveling',
  'remove_extrusion_calibration', 'silent_mode', 'overhang_speed_classic', 'layer_time_smoothing', 'layer_time_smoothing_threshold',
]);

const GCODE = new Set([
  'filament_start_gcode', 'filament_end_gcode', 'filament_change_extrusion_role_gcode', 'process_change_extrusion_role_gcode',
]);

// name: [label, the program's own default (none where it has none a preset writes)]
const OUTSIDE = {
  post_process: ['Post-processing scripts'],
  process_change_extrusion_role_gcode: ['Change extrusion role G-code (process)'],
  filament_start_gcode: ['Start G-code'],
  filament_end_gcode: ['End G-code'],
  filament_change_extrusion_role_gcode: ['Change extrusion role G-code (filament)'],
  filename_format: ['Filename format', '{input_filename_base}_{filament_type[initial_tool]}_{print_time}.gcode', '{input_filename_base}_{filament_type[0]}_{print_time}.gcode'],
  // settings of Orca's that the table leaves out
  sparse_infill_rotate_template: ['Sparse infill rotation template', ''],
  solid_infill_rotate_template: ['Solid infill rotation template', ''],
  extra_solid_infills: ['Insert solid layers', ''],
  travel_speed_z: ['Z travel', '0'],
  enforce_support_layers: ['Enforce support for the first n layers', '0'],
  raft_expansion: ['Raft expansion', '1.5'],
  support_interface_loop_pattern: ['Interface use loop pattern', '0'],
  prime_tower_flat_ironing: ['Flat ironing (Prime tower)', '0'],
  wiping_volumes_extruders: ['Purging volumes', '70'],
  small_area_infill_flow_compensation_model: ['Flow Compensation Model'],
  calib_flowrate_topinfill_special_order: ['Top infill order of a flow calibration', '0'],
  ironing_expansion: ['Ironing expansion', '0'],
  enable_power_loss_recovery: ['Power loss recovery', 'printer_configuration'],
  extruder_clearance_radius: ['Radius (Extruder clearance)'],
  volumetric_speed_coefficients: ['Max volumetric speed multinomial coefficients', '', '0 0 0 0 0 0'],
  close_additional_fan_first_x_layers: ['Auxiliary fan: for the first layers', '1'],
  first_x_layer_fan_speed: ['Auxiliary fan: fan speed of the first layers', '0'],
  additional_fan_full_speed_layer: ['Auxiliary fan: full fan speed at layer', '0'],
  adaptive_pressure_advance_model: ['Adaptive pressure advance measurements (beta)', '0,0,0\n0,0,0'],
  filament_ramming_parameters: ['Ramming parameters',
    '120 100 6.6 6.8 7.2 7.6 7.9 8.2 8.7 9.4 9.9 10.0| 0.05 6.6 0.45 6.8 0.95 7.8 1.45 8.3 1.95 9.7 2.45 10 2.95 7.6 3.45 7.6 3.95 7.6 4.45 7.6 4.95 7.6'],
  filament_flush_volumetric_speed: ['Flush volumetric speed', '0'],
  filament_flush_temp: ['Flush temperature', '0'],
  filament_cooling_before_tower: ['Wipe tower cooling', '10'],
  // settings of Bambu Studio's alone
  avoid_crossing_wall_includes_support: ['Avoid crossing wall - Includes support', '0'],
  bottom_color_penetration_layers: ['Bottom paint penetration layers', '3'],
  circle_compensation_manual_offset: ['User Customized Offset', '0'],
  circle_compensation_speed: ['Circle Compensation Speed', '200'],
  cooling_perimeter_transition_distance: ['Perimeter transition distance', '10'],
  cooling_slowdown_logic: ['Cooling slowdown logic', 'uniform_cooling'],
  counter_coef_1: ['Counter Coef 1', '0'],
  counter_coef_2: ['Contour Coef 2', '0.025'],
  counter_coef_3: ['Contour Coef 3', '-0.11'],
  counter_limit_max: ['Contour limit max', '0.05'],
  counter_limit_min: ['Contour limit min', '-0.04'],
  cross_part_color_penetration: ['Cross-part color penetration', '1'],
  detect_floating_vertical_shell: ['Detect floating vertical shells', '1'],
  diameter_limit: ['Diameter limit', '50'],
  effect_plate_temp: ['Cool Plate (Effect): other layers', '45'],
  effect_plate_temp_initial_layer: ['Cool Plate (Effect): initial layer', '45'],
  embedding_wall_into_infill: ['Embedding the wall into the infill', '0'],
  enable_circle_compensation: ['Auto circle contour-hole compensation', '0'],
  enable_height_slowdown: ['Slow down by height', '0'],
  enable_support_ironing: ['Ironing support interface', '0'],
  filament_bridge_speed: ['Bridge speed of the filament', 'nil'],
  filament_change_length_nc: ['Filament change length: hotend change', '10'],
  filament_enable_overhang_speed: ['Slow down for overhangs (filament)', 'nil'],
  filament_flush_temp_fast: ['Flush temperature (fast mode)', '0'],
  filament_idle_travel_cooling_enabled: ['Idle travel cooling', '1'],
  filament_overhang_1_4_speed: ['Overhang speed 10% (filament)', 'nil'],
  filament_overhang_2_4_speed: ['Overhang speed 25% (filament)', 'nil'],
  filament_overhang_3_4_speed: ['Overhang speed 50% (filament)', 'nil'],
  filament_overhang_4_4_speed: ['Overhang speed 75% (filament)', 'nil'],
  filament_overhang_totally_speed: ['Overhang speed 100% (filament)', 'nil'],
  filament_pre_cooling_temperature: ['Precooling target temperature: extruder change', '0'],
  filament_pre_cooling_temperature_nc: ['Precooling target temperature: hotend change', '0'],
  filament_preheat_temperature_delta: ['Preheat temperature delta', '0'],
  filament_prime_volume: ['Prime volume: filament change', '45'],
  filament_prime_volume_nc: ['Prime volume: hotend change', '60'],
  filament_ramming_travel_time: ['Travel time after ramming: extruder change', '0'],
  filament_ramming_travel_time_nc: ['Travel time after ramming: hotend change', '0'],
  filament_ramming_volumetric_speed: ['Ramming volumetric speed: extruder change', '-1'],
  filament_ramming_volumetric_speed_nc: ['Ramming volumetric speed: hotend change', '-1'],
  filament_retract_length_nc: ['Retraction length: hotend change', '10'],
  filament_scarf_gap: ['Scarf slope gap', '0', '0%'],
  filament_scarf_height: ['Scarf start height', '10%'],
  filament_scarf_length: ['Scarf length', '10'],
  filament_scarf_seam_type: ['Scarf seam type', 'none'],
  filament_velocity_adaptation_factor: ['Velocity Adaptation Factor', '1'],
  hole_coef_1: ['Hole Coef 1', '0'],
  hole_coef_2: ['Hole Coef 2', '-0.025'],
  hole_coef_3: ['Hole Coef 3', '0.28'],
  hole_limit_max: ['Hole limit max', '0.25'],
  hole_limit_min: ['Hole limit min', '0.08'],
  infill_instead_top_bottom_surfaces: ['Use infill instead of top and bottom surfaces', '0'],
  infill_rotate_step: ['Infill rotate step', '0'],
  initial_layer_infill_line_width: ['Initial layer infill line width', '0'],
  internal_bridge_support_thickness: ['Internal bridge support thickness', '0', '0.8'], // 0.8 in Bambu Studio's own presets
  locked_skeleton_infill_pattern: ['Skeleton infill pattern', 'zigzag'],
  locked_skin_infill_pattern: ['Skin infill pattern', 'crosszag'],
  monotonic_travel_into_wall: ['Monotonic line travel extend', '0%', '0'],
  no_slow_down_for_cooling_on_outwalls: ['Do not slow down outer walls', '0'],
  overhang_threshold_participating_cooling: ['Overhang threshold for participating cooling', '95%'],
  overhang_totally_speed: ['Overhang speed 100%', '10'],
  override_filament_scarf_seam_setting: ['Override filament scarf seam setting', '0'],
  override_process_overhang_speed: ['Override overhang speed', '0'],
  pre_start_fan_time: ['Pre start fan time', '0'],
  prime_tower_lift_height: ['Lift height (Prime tower)', '-1'],
  prime_tower_lift_speed: ['Lift speed (Prime tower)', '90'],
  prime_tower_max_speed: ['Max speed (Prime tower)', '90'],
  prime_tower_rib_wall: ['Rib wall (Prime tower)', '1'],
  seam_placement_away_from_overhangs: ['Seam placement away from overhangs (experimental)', '0'],
  seam_slope_gap: ['Scarf slope gap', '0', '0%'],
  skirt_per_object: ['Skirt per object', '1'],
  slowdown_end_acc: ['Acceleration at ending height', '100000'],
  slowdown_end_height: ['Ending height', '400'],
  slowdown_end_speed: ['Speed at ending height', '1000'],
  slowdown_start_acc: ['Acceleration at starting height', '100000'],
  slowdown_start_height: ['Starting height', '0'],
  slowdown_start_speed: ['Speed at starting height', '1000'],
  smooth_coefficient: ['Smooth coefficient', '80'],
  smooth_speed_discontinuity_area: ['Smooth speed discontinuity area', '1'],
  sparse_infill_lattice_angle_1: ['Lattice angle 1', '-45'],
  sparse_infill_lattice_angle_2: ['Lattice angle 2', '45'],
  support_ironing_direction: ['Support ironing direction', '0'],
  support_ironing_inset: ['Support ironing inset', '0'],
  support_ironing_speed: ['Support ironing speed', '20'],
  top_area_threshold: ['Top area threshold', '200%'],
  top_color_penetration_layers: ['Top paint penetration layers', '4'],
  top_z_overrides_xy_distance: ['Z overrides X/Y', '0'],
  travel_short_distance_acceleration: ['Short travel acceleration', '250'],
  vertical_shell_speed: ['Vertical shell speed', '80%'],
  z_direction_outwall_speed_continuous: ['Smoothing wall speed along Z (experimental)', '0'],
  long_retraction_when_cut: ['Long retraction when cut'],
  retraction_distance_when_cut: ['Retraction distance when cut'],
  filament_long_retractions_when_ec: ['Long retraction when extruder change', 'nil'],
  filament_retraction_distances_when_ec: ['Retraction distance when extruder change', 'nil'],
};

const LABEL_CHARS = 60;
const onlyComments = (code) => code.split(/\r\n|\n|\r|\\n/).every((line) => !line.trim() || line.trim().startsWith(';'));
const sameText = (a, b) => a === b || (a.trim() !== '' && b.trim() !== '' && Number(a) === Number(b));

export const OUTSIDE_NAMES = Object.freeze([...Object.keys(OUTSIDE), ...RECORDS, 'filament_type']);

export const isRecord = (name) => RECORDS.has(name);
export const outsideReason = (name) => (GCODE.has(name) ? 'gcode' : (name === 'post_process' ? 'script' : 'unknown'));

export function changesNothing(name, list) {
  if (outsideReason(name) !== 'unknown') return list.every(onlyComments);
  const defaults = Object.hasOwn(OUTSIDE, name) ? OUTSIDE[name].slice(1) : [];
  return list.every((v) => defaults.some((d) => sameText(v, d)));
}

export function outsideLabel(name) {
  if (Object.hasOwn(OUTSIDE, name)) return OUTSIDE[name][0];
  const words = name.replace(/_+/g, ' ').trim().slice(0, LABEL_CHARS);
  return words ? words[0].toUpperCase() + words.slice(1) : name.slice(0, LABEL_CHARS);
}
