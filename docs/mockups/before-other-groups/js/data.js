/* PenguinSlicer mockup "before other Onshape groups": invented data. Nothing here is real: the
   people, printers, serial numbers and the catalog are samples made up for the mockup. The
   catalog is a sample of about forty of Orca's 233 catalog filaments, so its counts are the
   sample's, not Orca's. */
(function () {
  var PS = window.PS = window.PS || {};

  PS.GROUP = '6238 (Popcorn Penguins)';
  PS.ME = 'Jordan Lee';
  PS.NOW_TEXT = 'Wed Dec 16';

  /* ---- models: plate size and whether the model has a High Flow nozzle ---- */
  /* maxAccel: the slice service's check's limit on the outer wall acceleration, from the machine
     limits of Orca's printer profiles (the A1's 12000 mm/s² seen in Orca 2.4.2's files; the others
     samples), for the check of a change of printer at the Send step */
  PS.MODELS = {
    'H2S':       { size: [340, 320, 340], flows: true, maxAccel: 20000 },
    'X1 Carbon': { size: [256, 256, 256], flows: true, maxAccel: 20000 },
    'X1':        { size: [256, 256, 256], flows: true, maxAccel: 20000 },
    'X1E':       { size: [256, 256, 256], flows: true, maxAccel: 20000 },
    'P1S':       { size: [256, 256, 256], flows: true, maxAccel: 20000 },
    'P1P':       { size: [256, 256, 256], flows: true, maxAccel: 20000 },
    'P2S':       { size: [256, 256, 256], flows: true, maxAccel: 20000 },
    'A1':        { size: [256, 256, 256], flows: false, maxAccel: 12000 },
    'A1 mini':   { size: [180, 180, 180], flows: false, maxAccel: 10000 }
  };
  PS.NOZZLE_SIZES = [0.2, 0.4, 0.6, 0.8];
  PS.DOWNLOAD_MODELS = ['A1', 'A1 mini', 'H2S', 'P1P', 'P1S', 'P2S', 'X1', 'X1 Carbon', 'X1E'];

  /* the table of layers: for each nozzle size, the Orca print settings each word of Layers takes,
     a layer height and the family word, as the rule gives them on the H2S in Orca 2.4.2's files
     (the families "Strength" and "High Quality" are never taken). A word a nozzle size has no
     Orca print settings for (Thin on a 0.2 mm nozzle) takes Medium's. Other models use the same
     layer heights with their own model code (samples), but for the X1 Carbon family's 0.4 mm
     nozzle, ORCA_LAYERS_X1C (as the rule gives it on Orca's X1C files). */
  PS.LAYERS = ['Thin', 'Medium', 'Thick'];
  /* settings that follow the nozzle and the layers, never saved in a profile's changes */
  PS.FOLLOWS_NOZZLE = ['layer_height', 'line_width'];
  PS.ORCA_LAYERS = {
    '0.2': { Medium: [0.10, 'Standard'], Thick: [0.12, 'Balanced Quality'] },
    '0.4': { Thin: [0.16, 'Standard'], Medium: [0.20, 'Standard'], Thick: [0.24, 'Standard'] },
    '0.6': { Thin: [0.18, 'Balanced Quality'], Medium: [0.24, 'Balanced Quality'], Thick: [0.30, 'Standard'] },
    '0.8': { Thin: [0.24, 'Balanced Quality'], Medium: [0.32, 'Balanced Quality'], Thick: [0.40, 'Standard'] }
  };
  PS.ORCA_LAYERS_X1C = { '0.4': { Thin: [0.16, 'Optimal'], Medium: [0.20, 'Standard'], Thick: [0.24, 'Draft'] } };
  /* the model code in a process profile's name: the P1S and the X1 family use the X1C's */
  PS.ORCA_CODE = { 'H2S': 'H2S', 'X1 Carbon': 'X1C', 'X1': 'X1C', 'X1E': 'X1C', 'P1S': 'X1C', 'P1P': 'P1P', 'P2S': 'P2S', 'A1': 'A1', 'A1 mini': 'A1M' };

  /* ---- the catalog of filaments: a sample. fits: the models it has a filament profile for;
     hf: whether it has a High Flow form ---- */
  var ALL = ['H2S', 'X1 Carbon', 'X1', 'X1E', 'P1S', 'P1P', 'P2S', 'A1', 'A1 mini'];
  var NO_A1 = ['H2S', 'X1 Carbon', 'X1', 'X1E', 'P1S', 'P1P', 'P2S'];
  var HARD = ['H2S', 'X1 Carbon', 'X1', 'X1E', 'P2S'];
  function f(name, brand, material, fits, hf) { return { name: name, brand: brand, material: material, fits: fits, hf: hf !== false }; }
  PS.CATALOG = [
    f('Generic PLA', 'Generic', 'PLA', ALL), f('Generic PLA Silk', 'Generic', 'PLA', ALL), f('Generic PLA-CF', 'Generic', 'PLA-CF', NO_A1),
    f('Generic PETG', 'Generic', 'PETG', ALL), f('Generic PETG-CF', 'Generic', 'PETG-CF', NO_A1), f('Generic ABS', 'Generic', 'ABS', NO_A1),
    f('Generic ASA', 'Generic', 'ASA', NO_A1), f('Generic TPU', 'Generic', 'TPU', ALL, false), f('Generic PA', 'Generic', 'PA', HARD),
    f('Generic PC', 'Generic', 'PC', HARD),
    f('Bambu PLA Basic', 'Bambu Lab', 'PLA', ALL), f('Bambu PLA Matte', 'Bambu Lab', 'PLA', ALL), f('Bambu PLA Silk+', 'Bambu Lab', 'PLA', ALL),
    f('Bambu PLA Tough+', 'Bambu Lab', 'PLA', ALL), f('Bambu PETG HF', 'Bambu Lab', 'PETG', ALL), f('Bambu PETG Translucent', 'Bambu Lab', 'PETG', ALL),
    f('Bambu PETG-CF', 'Bambu Lab', 'PETG-CF', NO_A1), f('Bambu ABS', 'Bambu Lab', 'ABS', NO_A1), f('Bambu ASA', 'Bambu Lab', 'ASA', NO_A1),
    f('Bambu PC', 'Bambu Lab', 'PC', HARD), f('Bambu PA6-CF', 'Bambu Lab', 'PA-CF', HARD), f('Bambu PPA-CF', 'Bambu Lab', 'PPA-CF', ['H2S', 'X1 Carbon', 'X1E']),
    f('Bambu TPU 95A HF', 'Bambu Lab', 'TPU', ALL), f('Bambu Support for PLA', 'Bambu Lab', 'PLA', ALL),
    f('Polymaker PolyLite PLA', 'Polymaker', 'PLA', ALL), f('Polymaker PolyLite PETG', 'Polymaker', 'PETG', ALL), f('Polymaker PolyMax PETG', 'Polymaker', 'PETG', NO_A1),
    f('eSUN PLA+', 'eSUN', 'PLA', ALL), f('eSUN PETG', 'eSUN', 'PETG', ALL),
    f('Overture PLA', 'Overture', 'PLA', ALL), f('Overture PETG', 'Overture', 'PETG', ALL),
    f('SUNLU PLA', 'SUNLU', 'PLA', ALL), f('SUNLU PETG', 'SUNLU', 'PETG', ALL),
    f('Elegoo PLA', 'Elegoo', 'PLA', ALL), f('Elegoo PETG', 'Elegoo', 'PETG', ALL),
    f('addnorth Rigid PLA', 'addnorth', 'PLA', ['H2S', 'X1 Carbon', 'P1S', 'A1'], false), f('addnorth X-PLA', 'addnorth', 'PLA', ['H2S', 'X1 Carbon', 'P1S'], false),
    f('addnorth Textura', 'addnorth', 'PLA', ['A1', 'A1 mini'], false)
  ];
  PS.catalogByName = {};
  PS.CATALOG.forEach(function (c) { PS.catalogByName[c.name] = c; });
  /* the recommended nozzle temperature range of a catalog filament (a sample) */
  PS.RANGE = { 'Generic PETG': [220, 270], 'Generic PLA': [190, 240], 'Bambu PPA-CF': [280, 320] };

  /* ---- the built-in default. A profile belongs to a filament and is tied to no nozzle and no
     printer type: a name, what it is for, its Layers (Thin, Medium or Thick) and its changes. At the
     Settings step PenguinSlicer takes Orca's print settings for the printer type, nozzle size and Layers, then
     applies the profile's changes. ---- */
  PS.DEFAULT = function () {
    return { downloads: [], filaments: [
      { id: 'd-petg', name: 'PETG', catalog: 'Generic PETG', profiles: [
        { id: 'd-petg-structural', name: 'Structural', purpose: 'Strong parts: 6 walls, 40% infill', layers: 'Medium', changes: { wall_loops: 6, sparse_infill_density: 40 }, fchanges: {} },
        { id: 'd-petg-pulley', name: 'Pulley', purpose: 'Round parts that turn: thin layers', layers: 'Thin', changes: { wall_loops: 4 }, fchanges: {} },
        { id: 'd-petg-draft', name: 'Draft', purpose: 'Quick test fits', layers: 'Thick', changes: { sparse_infill_density: 10 }, fchanges: {} }
      ] },
      { id: 'd-pla', name: 'PLA', catalog: 'Generic PLA', profiles: [
        { id: 'd-pla-structural', name: 'Structural', purpose: 'Strong parts: 5 walls, 30% infill', layers: 'Medium', changes: { wall_loops: 5, sparse_infill_density: 30 }, fchanges: {} },
        { id: 'd-pla-draft', name: 'Draft', purpose: 'Quick test fits', layers: 'Thick', changes: { sparse_infill_density: 10 }, fchanges: {} }
      ] },
      { id: 'd-gflex', name: 'G-Flex PETG', catalog: 'Generic PETG', profiles: [
        { id: 'd-gflex-standard', name: 'Standard', purpose: 'Polymaker G-Flex PETG', layers: 'Medium', changes: { wall_loops: 6, sparse_infill_density: 40 }, builtin: true,
          fchanges: { nozzle_temperature: { std: 230, hf: 245 }, nozzle_temperature_initial_layer: { std: 235, hf: 250 }, fan_min_speed: 10, fan_max_speed: 40, filament_max_volumetric_speed: { std: 10, hf: 18 } },
          alsoSet: [['Filament id', 'PMPE20'], ['Vendor', 'Polymaker'], ['Recommended nozzle temperature', '220 to 240 °C']] }
      ] }
    ] };
  };

  /* ---- the settings advanced settings shows (a sample of Orca's) ---- */
  PS.PRINT_SECTIONS = [
    { name: 'Quality', groups: [
      { name: 'Layer height', rows: [
        { key: 'layer_height', label: 'Layer height', unit: 'mm', base: 0.24, step: 0.02 },
        { key: 'initial_layer_print_height', label: 'First layer height', unit: 'mm', base: 0.3, step: 0.02 } ] },
      { name: 'Line width', rows: [
        { key: 'line_width', label: 'Default', unit: 'mm', base: 0.62, step: 0.01 } ] } ] },
    { name: 'Strength', groups: [
      { name: 'Walls', rows: [
        { key: 'wall_loops', label: 'Wall loops', unit: '', base: 3, step: 1 },
        { key: 'top_shell_layers', label: 'Top shell layers', unit: '', base: 5, step: 1 } ] },
      { name: 'Infill', rows: [
        { key: 'sparse_infill_density', label: 'Sparse infill density', unit: '%', base: 15, step: 5 },
        { key: 'sparse_infill_pattern', label: 'Sparse infill pattern', choices: ['Grid', 'Gyroid', 'Cubic', 'Rectilinear'], base: 'Grid' } ] } ] },
    { name: 'Speed', groups: [
      { name: 'Other layers speed', rows: [
        { key: 'outer_wall_speed', label: 'Outer wall', unit: 'mm/s', base: 200, step: 10 },
        { key: 'inner_wall_speed', label: 'Inner wall', unit: 'mm/s', base: 300, step: 10 } ] },
      { name: 'Acceleration', rows: [
        { key: 'outer_wall_acceleration', label: 'Outer wall acceleration', unit: 'mm/s²', base: 10000, step: 500 } ] } ] },
    { name: 'Support', groups: [
      { name: 'Support', rows: [
        { key: 'enable_support', label: 'Enable support', toggle: true, base: false },
        { key: 'support_type', label: 'Type', choices: ['normal(auto)', 'tree(auto)'], base: 'normal(auto)' } ] } ] },
    { name: 'Others', groups: [
      { name: 'Bed adhesion', rows: [
        { key: 'brim_type', label: 'Brim type', choices: ['Auto', 'No-brim', 'Outer brim only'], base: 'Auto' } ] } ] }
  ];
  PS.FILAMENT_SECTIONS = [
    { name: 'Filament', groups: [
      { name: 'Temperature', rows: [
        { key: 'nozzle_temperature', label: 'Nozzle temperature', unit: '°C', base: 250, step: 5, perFlow: true, ceiling: 350 },
        { key: 'nozzle_temperature_initial_layer', label: 'Nozzle temperature, first layer', unit: '°C', base: 255, step: 5, perFlow: true, ceiling: 350 },
        { key: 'hot_plate_temp', label: 'Bed temperature', unit: '°C', base: 70, step: 5, ceiling: 120 } ] },
      { name: 'Flow', rows: [
        { key: 'filament_flow_ratio', label: 'Flow ratio', unit: '', base: 0.95, step: 0.01, perFlow: true },
        { key: 'filament_max_volumetric_speed', label: 'Max volumetric speed', unit: 'mm³/s', base: 12, step: 1, perFlow: true } ] } ] },
    { name: 'Cooling', groups: [
      { name: 'Part cooling fan', rows: [
        { key: 'fan_min_speed', label: 'Fan min speed', unit: '%', base: 20, step: 5 },
        { key: 'fan_max_speed', label: 'Fan max speed', unit: '%', base: 60, step: 5 },
        { key: 'overhang_fan_speed', label: 'Overhang fan speed', unit: '%', base: 100, step: 5 } ] } ] },
    { name: 'Setting Overrides', groups: [
      { name: 'Retraction', rows: [
        { key: 'filament_retraction_length', label: 'Retraction length', unit: 'mm', base: null, nil: "Printer's value", step: 0.1, perFlow: true } ] },
      { name: 'Ironing', rows: [
        { key: 'filament_ironing_flow', label: 'Ironing flow', unit: '%', base: null, nil: "Print settings' value", step: 1 } ] } ] },
    { name: 'Multimaterial', groups: [
      { name: 'Prime tower', rows: [
        { key: 'filament_prime_volume', label: 'Prime volume', unit: 'mm³', base: 45, step: 5 } ] } ] }
  ];
  PS.SETTING = {};
  PS.PRINT_SECTIONS.concat(PS.FILAMENT_SECTIONS).forEach(function (s) {
    s.groups.forEach(function (g) { g.rows.forEach(function (r) { r.section = s.name; r.filament = PS.FILAMENT_SECTIONS.indexOf(s) >= 0; PS.SETTING[r.key] = r; }); });
  });

  /* ---- the parts on the plate: 5 parts, 16 instances, laid out wide on a large plate ---- */
  PS.PARTS = [
    { name: 'Bearing Block', qty: 4, w: 48, d: 30, h: 22, colour: '#8aa4c8' },
    { name: 'Spacer 10 mm', qty: 6, w: 18, d: 18, h: 10, colour: '#9fc29a' },
    { name: 'Camera Mount', qty: 2, w: 70, d: 44, h: 31, colour: '#c8a48a' },
    { name: 'Intake Roller Hub', qty: 2, w: 52, d: 52, h: 38, colour: '#b49ac2' },
    { name: 'Shooter Hood Rib', qty: 2, w: 150, d: 22, h: 6, colour: '#c2b48a' }
  ];
  /* instance places, measured from the centre (mm): spread wide */
  PS.WIDE_PLACES = [
    [-130, -110], [-70, -110], [-10, -110], [50, -110],
    [-140, -50], [-110, -50], [-80, -50], [110, -50], [140, -50], [110, -20],
    [-100, 30], [0, 30],
    [100, 30], [100, 100],
    [-80, 110], [80, 140]
  ];
  /* the same instances after Arrange: packed round the centre */
  PS.PACKED_PLACES = [
    [-80, -90], [-28, -90], [24, -90], [76, -90],
    [-95, -55], [-73, -55], [-51, -55], [51, -55], [73, -55], [95, -55],
    [-40, -12], [40, -12],
    [-70, 48], [0, 48],
    [0, 90], [0, 116]
  ];

  /* ---- invented time words ---- */
  PS.T = {
    now: '2:40 pm', t1: '1:58 pm', t2: '11:20 am', t3: '10:05 am', t4: '9:12 am'
  };
})();
