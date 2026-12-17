# Orca Slicer 2.4.2 BBL profiles: model, nozzle, flow, user presets

Root P = `/repos/popcornpenguins/penguin-slicer/slice/tools/orca/squashfs-root/resources/profiles/BBL/`
(catalog `P../BBL.json`). Orca source read for facts: `/repos/popcornpenguins/penguin-slicer/slice/tools/orca-source/src/libslic3r/Preset.cpp`.
Counts below were made by loading every JSON with a script in the scratchpad; nothing was changed.

## Short answer
- A machine profile exists per (model, nozzle size): `Bambu Lab H2S 0.2/0.4/0.6/0.8 nozzle`. High Flow is NOT a separate machine profile and is not a `nozzle_volume_type` field in the files; it is the second entry of per-flow value lists (`printer_extruder_variant`: "Direct Drive Standard", "Direct Drive High Flow") on the 0.4 machine profile and its inheritors. A1 and A1 mini have no High Flow entry.
- A process profile names one machine profile per nozzle size in `compatible_printers` (one name, or four for the X1C family). Names carry the nozzle size ("... @BBL H2S 0.6 nozzle", none for 0.4). The same process profile serves Standard and High Flow: its speed keys hold two values, one per flow.
- Filament profiles also list machine profiles in `compatible_printers`; H2S has one file for 0.4/0.6/0.8 and a separate "... 0.2 nozzle" file. Flow is a two-entry vector (`filament_extruder_variant`). "HF" in a name is a material (high-flow PETG), not the nozzle's flow.
- Between nozzle sizes of one model the process profiles differ in about 19 to 30 resolved keys (line widths, layer height, shells); between models at 0.4 mm Standard 0.20: 9 keys (H2S vs X1C), 43 (H2S vs A1).
- A user preset (source code, not installed files): stored as the difference from its parent, `inherits` names the parent, `from` is "User". A user printer preset inherited from a system printer is treated as compatible with every filament and process profile that lists the parent.
- Not found in the installed files: any example of a user preset (see item 5).

## Findings

### 1. Machine profiles
- Seen: one machine file per (model, nozzle). `P machine/` holds 48 instantiable machine profiles plus 3 shared bases (`fdm_machine_common`, `fdm_bbl_3dp_001_common`, `fdm_bbl_3dp_002_common`); `BBL.json` machine_list = 51, machine_model_list = 12 models.
- Nozzles: H2S 0.2/0.4/0.6/0.8; X1 Carbon 0.2/0.4/0.6/0.8; P1S 0.2/0.4/0.6/0.8; A1 0.2/0.4/0.6/0.8 (files `Bambu Lab <model> <d> nozzle.json`). Each model also has a model file (`Bambu Lab H2S.json`: `"nozzle_diameter": "0.2;0.4;0.6;0.8"`, `model_id` O1S).
- Seen: the 0.4 file is the root; 0.2/0.6/0.8 files inherit it (`"inherits": "Bambu Lab H2S 0.4 nozzle"`), and override `nozzle_diameter`, `printer_variant`, `default_print_profile`, `default_filament_profile` and layer-height limits. `Bambu Lab H2S 0.2 nozzle.json` has 14 own keys.
- High Flow: seen in `Bambu Lab H2S 0.4 nozzle.json`: `"printer_extruder_variant": ["Direct Drive Standard", "Direct Drive High Flow"]`, `"nozzle_volume": ["145","148"]` (P1S and X1C: `["107","107"]`), and 24 other two-entry vectors (retraction, wipe, heating rates...) so each key has a Standard value and a High Flow value. `nozzle_volume_type` and `extruder_type` are absent from every file checked.
- Seen: the A1 0.4 file has no `printer_extruder_variant` (inherits `fdm_bbl_3dp_001_common`: `["Direct Drive Standard"]`, `nozzle_volume ["92"]`): A1 and A1 mini are Standard only. The P1S, X1 Carbon, H2S files all carry both variants, so the files say nothing about whether a real P1S or X1C nozzle can be High Flow (design spec line 524 says "Not known").
- Seen: `default_print_profile` points to one process profile (H2S 0.4: "0.20mm Standard @BBL H2S"; 0.6: "0.30mm Standard @BBL H2S 0.6 nozzle"; A1 0.6: "0.30mm Strength @BBL A1 0.6 nozzle").
- Seen (design doc): PenguinSlicer already recorded the same. `docs/specs/2026-12-15-wider-profile-catalog-design-details.md:40-43`: "Machine profiles: 63 files, 48 instantiable; 12 `printer_model`s" with 28 of the 48 listing Standard and High Flow, 8 Standard only; its catalog turns each (model, nozzle, flow) into a "printer profile" (57 for 9 models, line 74 of the design).

### 2. Process profiles
- Seen: name = `<layer height>mm <family> @BBL <model code>[ <d> nozzle]`, e.g. `0.20mm Standard @BBL H2S` (0.4 mm has no suffix), `0.30mm Standard @BBL H2S 0.6 nozzle`. The model code is H2S, X1C, A1, A1M, P1P, H2D.
- Seen: tie to printers is `compatible_printers`, a list of machine profile names, never a condition. All 198 instantiable process files have a non-empty `compatible_printers` and none has `compatible_printers_condition` (counted). Lengths: 1 name in 169 files, 3 in 2, 4 in 27.
- Seen: `0.20mm Standard @BBL H2S.json`: `"compatible_printers": ["Bambu Lab H2S 0.4 nozzle"]`. `0.20mm Standard @BBL X1C.json`: `["Bambu Lab X1 Carbon 0.4 nozzle", "Bambu Lab X1 0.4 nozzle", "Bambu Lab P1S 0.4 nozzle", "Bambu Lab X1E 0.4 nozzle"]`: the P1S uses the X1C processes. `0.20mm Standard @BBL A1.json`: `["Bambu Lab A1 0.4 nozzle"]`.
- Seen: yes, process profiles are specific to a nozzle size: the 16 H2S process files split 3 (0.2), 7 (0.4), 3 (0.6), 3 (0.8) by machine profile. Counts for other machines: P1S 0.4 10, X1 Carbon 0.4 10, A1 0.4 10, A1 0.6 6.
- Standard family for the H2S (file name, machine it lists): 0.2 nozzle: `0.10mm Standard @BBL H2S 0.2 nozzle`; 0.4 nozzle: `0.16mm Standard @BBL H2S`, `0.20mm Standard @BBL H2S`, `0.24mm Standard @BBL H2S`; 0.6 nozzle: `0.30mm Standard @BBL H2S 0.6 nozzle`; 0.8 nozzle: `0.40mm Standard @BBL H2S 0.8 nozzle`. The other H2S families are Balanced Quality (0.2: 0.12; 0.6: 0.18, 0.24; 0.8: 0.24, 0.32) and High Quality (0.2: 0.08; 0.4: 0.08, 0.12, 0.16, 0.20).
- High Flow in process files: seen in `0.30mm Standard @BBL H2S 0.6 nozzle.json`: `"print_extruder_variant": ["Direct Drive Standard", "Direct Drive High Flow"]`, `"outer_wall_speed": ["120", "500"]`, `"inner_wall_speed": ["300","600"]`. Of the 198, 92 carry that two-entry list themselves. So one process profile serves both flows. Design spec (details line 97-100) records that Orca 2.4.2 reads only one speed value, so High Flow speeds are not used.

### 3. Inheritance and sizes of the differences
- Seen: chain for `0.20mm Standard @BBL H2S`: itself (50 own keys) -> `fdm_process_single_0.20` (17) -> `fdm_process_single_common` (38) -> `fdm_process_common` (141). Resolved key count 169. Nozzle-specific bases exist: `fdm_process_single_0.30_nozzle_0.6`, `fdm_process_single_0.10_nozzle_0.2`, `fdm_process_single_0.40_nozzle_0.8`. The 3 `fdm_process_*_common` files hold `instantiation: false`.
- Counted (resolved keys, ignoring name, inherits, setting_id, description and compatible printers):
  - same model, different nozzle: `0.20mm Standard @BBL H2S` vs `0.30mm Standard @BBL H2S 0.6 nozzle`: 19 keys (layer_height, line widths, top shells, three speeds, bridge_speed...). vs `0.10mm Standard @BBL H2S 0.2 nozzle`: 30 keys. Layer height itself is among the differing keys, so these are not like-for-like.
  - same nozzle (0.4 mm), different model: `0.20mm Standard @BBL H2S` vs `0.20mm Standard @BBL X1C`: 9 keys (speeds, travel_speed, prime_tower_width/flat_ironing, smooth_coefficient). vs `0.20mm Standard @BBL A1`: 43 keys. At 0.6 mm: `0.30mm Standard @BBL X1C 0.6 nozzle` vs the H2S one: 12 keys.
- Seen: a model's machine profiles inherit from the 0.4 file the same way (item 1).

### 4. Filament profiles
- Seen: 2,197 filament files, 1,997 instantiable; every instantiable one has a non-empty `compatible_printers` (counted). The catalog tie to a printer is the list of machine profile names, plus the name suffix `@BBL <model code>` and optional ` <d> nozzle`.
- Seen: `Generic PETG @BBL H2S.json` lists `["Bambu Lab H2S 0.4 nozzle", "Bambu Lab H2S 0.6 nozzle", "Bambu Lab H2S 0.8 nozzle"]`; `Generic PETG @BBL H2S 0.2 nozzle.json` lists `["Bambu Lab H2S 0.2 nozzle"]` (differs: `filament_max_volumetric_speed` 1 against 12, `filament_flush_volumetric_speed` 3 against 0). Both inherit `Generic PETG @base`. X1C family: `Generic PETG.json` (0.4, 0.6, 0.8 of X1 Carbon, X1 and others), `Generic PETG @0.2 nozzle.json` (X1 Carbon, X1, P1S, X1E at 0.2).
- Seen: so 0.4, 0.6 and 0.8 share one filament profile on the H2S, but the 0.2 mm nozzle has its own.
- Counts of instantiable filament profiles listing a machine: H2S 0.2: 36; H2S 0.4, 0.6, 0.8: 109 each; P1S 0.4: 219; X1 Carbon 0.4: 219; A1 0.4: 198. 163 list at least one H2S machine.
- High Flow: seen as two-entry vectors with `"filament_extruder_variant": ["Direct Drive Standard", "Direct Drive High Flow"]`. Of the 163 H2S filaments: 136 have both variants, 27 Standard only (design details line 56: "27 H2S filaments are missing ... All are addnorth's"). Example: `Bambu PLA Basic @BBL H2S.json`: `"filament_max_volumetric_speed": ["25", "40"]`. 168 two-entry filament vectors on H2S filaments differ between Standard and High Flow. In `Generic PETG @BBL H2S.json` both entries are equal (12 and 12).
- Seen: "HF" in a filament name is a different material, not the nozzle. 68 names contain an "HF" token (`Generic PETG HF @BBL H2S`, `Bambu PETG HF @BBL X1C 0.8 nozzle`, `Bambu TPU 95A HF @BBL H2D`); no name contains "High Flow".

### 5. User presets
- Not found: no user preset file under P or elsewhere in the installed tree that is a BBL user preset. The 20 files with `"from": "User"` I found belong to other vendors (Eryone, Creality, Artillery, Qidi, Ginger Additive...) and are shipped system data, not saved user presets. `docs/specs/2026-12-15-wider-profile-catalog-design.md` and its details file say nothing on user presets (no match for "user preset", "base_id").
- Seen in Orca source `Preset.cpp` (reading for facts; nothing copied):
  - Saves only the difference: `Preset.cpp:691` "only save difference if it has parent", `:694` `config.diff(*parent_config)`; the cloud form again `:1844` "only save difference for user preset", `:1852`.
  - `from` text is "User" for a user preset (`:677-678`); a project preset "Project", system "System".
  - Parent link: `inherits` holds the parent's name; saving a new preset without detaching sets `inherits = old_name` (`:2930-2931`); with "detach" it is cleared (`:2893`, `:2928`). `base_id` (the parent's `setting_id`) is also stored (`:641`, `:1890`).
  - Compatibility: `is_compatible_with_printer` (`:809-841`) tests `compatible_printers` against the active printer's name; line 840 adds `(!active_printer.preset.is_system && is_compatible_with_parent_printer(...))`, the comment at `:795-798` says a filament or process preset is compatible with every user printer preset inherited from a system printer preset it lists, "Because printer_model and nozzle_diameter in BBL system machine preset can't be changed by user."
  - A user filament preset with no parent gets `compatible_printers` from its name's `@<printer>` suffix (`:1711-1718`). `compatible_printers` is one of the keys compared separately in the dirty test (`:3500`, `:3510`).
- Inferred, not shown in a file: because a user preset stores only the difference, a user process or filament preset that inherits a system preset keeps the parent's `compatible_printers` unless the user changed that key. Whether a given preset keeps it was not tested.
- Inferred: a user preset made from "0.20mm Standard @BBL H2S" would stay tied to the H2S 0.4 machine profile; moving it to another model or nozzle needs a change of `compatible_printers` or a new parent.

## Conflicts and open questions
- Whether the P1S/X1C files' High Flow entries mean anything for a real P1S or X1C nozzle: not shown by the files (design details line 524: "Not known").
- Exact on-disk form of a saved user preset (key list, whether `compatible_printers` is written): not seen; only the source's save path was read. No Orca run was made.
- Process "standard family" is not the same across nozzle sizes (0.2: one profile at 0.10; 0.4: three; 0.6 and 0.8: one each); a single user process preset cannot be a diff against one parent for all four nozzles without changing line widths and layer height.

## Not read
- Orca's GUI code (which preset the user is shown, how compatibility greys out entries) and `PresetBundle.cpp`; the machines with two nozzles (H2D, H2D Pro, X2D) beyond file names; P2S, P1P, X1E, A1 mini in detail.
- The whole of the `-details.md` file's later sections (catalog build, API); the `process/` files of models other than H2S, X1C, A1 beyond counts.
