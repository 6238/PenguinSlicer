# The wider profile catalog: details for the builders

For the agents who build [the wider profile catalog](2026-12-15-wider-profile-catalog-design.md).
Not needed for approval. Sectioned like the spec. A name marked *proposed* is the builder's to
settle; a shape that passes between components is fixed here and goes into its contract under
"To be built", with its example under `contracts/examples/to-be-built/`.

Every figure below was counted on Tue 2026-12-15 and again on Wed 2026-12-16 from the
installed Orca 2.4.2 (linux-aarch64) in the main checkout,
`slice/tools/orca/squashfs-root/resources/profiles/BBL` and its sibling `OrcaFilamentLibrary`,
with throwaway scripts that read the files the way `flatten_orca_profiles.py` does (same name
index, same inheritance walk, instantiable files of the BBL tree only). Nothing was built and
Orca was not run.

## Terms, as the code names them

| Spec's term | In code and contracts |
|---|---|
| printer type | a model, Orca's `printer_model` ("Bambu Lab H2S"); nine in the catalog |
| Orca's printer profile | a machine profile of Orca's tree, by its `name` ("machine" is Orca's folder and kind): one model with one nozzle size |
| a printer type and nozzle | the pair (`printer`, `nozzle_flow`): the name of Orca's printer profile and `"standard"` or `"high_flow"`, the words of the sliced file's summary (`contracts/sliced-file.md`); 57 in the catalog |
| single-nozzle model | a model not in `TWO_NOZZLE_MODELS` |
| nozzle, flow | the several printers design's `{diameter_mm, flow}`; `flow` is `nozzle_flow`, on screen "standard" and "High Flow" |
| setting | one key of a profile |
| catalog filament | `alias`: the part of a filament profile's `name` before `" @"` (Orca's own word for it, `Preset::label`) |
| the Onshape group's filament | a configuration's filament entry, which names one alias ([editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design-details.md) owns the shape) |
| filament profile | a filament profile's full Orca `name` |
| Orca print settings | a process profile of Orca's tree, by its full `name`, shown whole on screen ("0.30mm Standard @BBL H2S 0.6 nozzle") |
| profile | the entry of a profile in a configuration, with its `layers` and no Orca print settings named (the editing design's shape) |
| printer type for download | a configuration's `download_printers` entry: one per model, `{printer, nozzle_flow}` naming the nozzle a new plate starts with (the editing design owns the shape) |
| the table of layers | the profiles design's `layers-table.json`, written by this design's build ([its section](2026-12-15-group-profiles-design-details.md#the-table-of-layers)) |
| offered list | `slice/src/penguin_slice/profiles/offered.json` (*proposed* path): names only what is not offered (`not_offered`) and what the build leaves out (`removed`); every catalog entry it does not name is offered |
| lost | a name a configuration holds that the entries answer lists under `lost` |

## What the catalog holds on Orca 2.4.2

### The counts

The first figures are of Orca 2.4.2's whole BBL tree, since the build reads it all; the
catalog's own figures follow, without the three models with two nozzles (H2D, H2D Pro, X2D),
which the build leaves out (the backlog entry
[one nozzle of a two-nozzle printer](../plans/penguin-slicer-plan.md#one-nozzle-of-a-two-nozzle-printer)). The figures without
them were counted on Wed 2026-12-16 from the same tree.

- Machine profiles: 63 files, 48 instantiable; 12 `printer_model`s, four `printer_variant`s
  each (0.2, 0.4, 0.6, 0.8). Each `default_print_profile` fits both of its machine's flows.
- `printer_extruder_variant` of the 48: 8 `["Direct Drive Standard"]` (A1, A1 mini);
  28 `["Direct Drive Standard", "Direct Drive High Flow"]` (H2S, P1P, P1S, P2S, X1,
  X1 Carbon, X1E); 8 with that pair twice (H2D, H2D Pro, two Direct Drive nozzles,
  `master_extruder_id` 2); 4 with Direct Drive and Bowden pairs (X2D, `extruder_type`
  `["Direct Drive", "Bowden"]`, `master_extruder_id` 1).
- `extruder_printable_area`: H2D and H2D Pro `0x0,325x0,325x320,0x320` and
  `25x0,350x0,350x320,25x320` (the second, the main nozzle's, is 325 mm wide of the 350 of
  `printable_area`); X2D `0x0,256x0,256x256,0x256` (the main nozzle's) and
  `20.5x0,256x0,256x256,20.5x256`, heights 261 and 256.
- Printer types and nozzles of the catalog: for each of the 7 single-nozzle models with a
  High Flow variant (H2S, P1P, P1S, P2S, X1, X1 Carbon, X1E), 0.4/0.6/0.8 × 2 flows + 0.2
  standard = 7, so 49; A1 and A1 mini 4 each, so 8; 57 pairs in all, from 36 machine profiles
  of 9 printer types. Orca's files carry both flows for the 0.2 mm machine profiles of the
  two-flow models (`Bambu Lab H2S 0.2 nozzle` resolves `printer_extruder_variant` to Standard
  and High Flow); the 0.2 mm nozzle is standard only by `Plater.cpp` (below), believed. Left
  out: the 12 machine profiles (21 pairs) of the H2D, H2D Pro and X2D, the 530
  filament profiles and 48 Orca print settings whose `compatible_printers` name only those
  machines, and those machines' names in every other profile's `compatible_printers`.
- Filament profiles: 2,198 files, 1,997 instantiable in the BBL tree. Every one has a
  non-empty `compatible_printers` naming only machine profiles of the tree, and none has a
  `compatible_printers_condition`. `filament_extruder_variant`: 1,048 Standard and High
  Flow, 769 Standard only, 180 the four Direct Drive and Bowden variants. Inheritance depth
  3 to 5. Of the 1,997, the catalog holds 1,467; no alias fits only the left-out models, so
  the catalog keeps all 233.
- Aliases: 233, matching the 233 `filament_id`s one to one. Profiles per alias: 1 (42
  aliases) to 34 (`Bambu PC`).
- Brands (`filament_vendor[0]` of an alias's first profile): Bambu Lab 47, Polymaker 46,
  BETA 44, Generic 30, addnorth 27, COEX 3D 14, Overture 10, SUNLU 7, Aliz 5, FusRock 1,
  Numakers 1, eSUN 1. Materials (`filament_type[0]`): 35, PLA 100, PETG 29, TPU 18, PA-CF
  10, PETG-CF 8, ABS 8, PA 8, ASA 6, then 27 with 1 to 4 each.
- For every machine profile, no alias has two filament profiles that fit it, and no
  process name before `" @"` has two Orca print settings that fit it.
- Aliases that fit a printer type of the catalog (any nozzle): A1 198, A1 mini 171, H2S 109,
  P1P 209, P1S 220, P2S 100, X1 202, X1 Carbon 220, X1E 213.
- Aliases fitting each printer type and nozzle by `compatible_printers` alone (the rule taken: a
  filament with no High Flow form is offered on a High Flow nozzle with its standard values),
  and of those, the ones with a form for the flow (the variant string present): every
  standard form and every A1 form has all. High Flow forms: H2S and P2S 82 of 109 (the 27
  without are all addnorth's); P1P 0.4 132 of 208, 0.6 116 of 187, 0.8 117 of 188; P1S 0.4
  134 of 219, 0.6 113 of 193, 0.8 106 of 186; X1 0.4 107 of 201, 0.6 85 of 174, 0.8 84 of
  173; X1 Carbon 0.4 133 of 219, 0.6 112 of 193, 0.8 105 of 186; X1E 0.4 130 of 212, 0.6
  109 of 186, 0.8 103 of 180. On the P1S, X1 and X1 Carbon High Flow forms, those without a
  form include Generic ABS, ASA, PA, PA-CF, PETG, PLA, PLA Silk, PLA-CF, PVA, SBS and TPU (and
  Generic PC on the X1 and X1 Carbon); on the X1E all of those but ABS, ASA and PA-CF. Each
  such fit carries `no_high_flow_form`.
- Aliases with a form for every one of the 57 printer type and nozzle pairs: 21, `Bambu PETG
  Basic`, `Bambu PETG HF`, `Bambu PETG Translucent`, `Bambu PLA Basic`, `Bambu PLA Dynamic`,
  `Bambu PLA Galaxy`, `Bambu PLA Glow`, `Bambu PLA Lite`, `Bambu PLA Matte`, `Bambu PLA
  Metal`, `Bambu PLA Silk`, `Bambu PLA Silk+`, `Bambu PLA Tough`, `Bambu PLA Tough+`,
  `Bambu PLA Translucent`, `Bambu Support For PLA`, `Bambu Support For PLA/PETG`,
  `Bambu Support W`, `Generic HIPS`, `Generic PETG HF`, `Generic PLA High Speed` (counted with
  the same rule that gives 20 over all 78 of the whole tree, `Bambu PLA Glow` the one more).
  `Generic PLA` has no form for the High Flow forms of the P1S, X1, X1 Carbon and X1E.
- Process profiles: 243 files, 198 instantiable in the tree; the catalog holds 150 under 45
  names before `" @"`, leaving out the 48 that fit only the two-nozzle models; 29 per model
  for the A1, P1 and X1 families and 16 for the H2S and the P2S; 3 to 10 per machine profile
  (H2S: 0.2 3, 0.4 7, 0.6 3, 0.8 3; A1 0.4 10). Of the 150, 121 fit one model, 27 fit four, 2
  fit three.
- Orca 2.4.2 `print_options_with_variant` (`PrintConfig.cpp`) holds only
  `print_extruder_id` and `print_extruder_variant`; every speed is commented out. So a
  Orca print settings' list of speeds is read as one value, its first. Orca print settings
  whose High Flow speed differs from the standard one: H2S 5 of 16 (`0.16mm Standard`,
  `0.20mm Standard`, `0.24mm Standard` @BBL H2S, `0.30mm Standard @BBL H2S 0.6 nozzle`,
  `0.40mm Standard @BBL H2S 0.8 nozzle`), P2S 8; A1, A1 mini,
  P1P, P1S, X1, X1 Carbon, X1E 0. `filament_options_with_variant` holds the flow ratio,
  `filament_max_volumetric_speed`, the nozzle temperatures, retraction and more, so
  filament values follow the flow.
- Orca's `Plater.cpp` at v2.4.2 (about lines 1357 to 1368), when syncing with a printer:
  the flow starts as standard and is taken from the printer only when the printer supports
  flow types; where it supports them and a nozzle's flow is unset, Orca warns and does not
  sync; a 0.2 mm nozzle is always treated as standard. Read on the web, Tue 2026-12-15
  ([the research note](../research/2026-12-15-how-orca-presents-profiles.md)), not in the
  installed files, so the catalog's 0.2 mm standard-only rule is believed.

### What the build takes

`slice/scripts/flatten_orca_profiles.py`:

- **Printers:** every instantiable machine profile of the BBL tree but those of the models
  in *proposed* `TWO_NOZZLE_MODELS` (H2D, H2D Pro, X2D), which the build skips and lists in
  the index's `skipped`, in place of `H2S_PRINTERS`. For each, the flows it is built for: a flow `F` is in when
  `"<main extruder's type> <F>"` is in its `printer_extruder_variant`, except that a 0.2 mm
  profile (`nozzle_diameter` 0.2) is standard only. The main extruder is
  `extruder_type[master_extruder_id - 1]` (index 0 when the key is absent). The slice
  service writes `nozzle_volume_type` with `F` for every extruder, and `curr_bed_type` and
  `default_bed_type` as today, when it assembles a printer type and nozzle, not into the
  stored file (one stored profile serves both flows). The index records each pair's usable
  area: the main extruder's `extruder_printable_area` and height where present, else
  `printable_area` and `printable_height`.
- **Filaments and processes:** every instantiable one of the BBL tree whose
  `compatible_printers` names at least one machine profile the build takes; the names of
  skipped machines are dropped from its fits. Its fits are the
  pairs `(P, F)` with `P` in its `compatible_printers`. The variant
  `"<P's main extruder type> <F>"` is looked for by its string in the profile's own list
  (`filament_extruder_variant`, `print_extruder_variant`), so the "dropped" check of today
  (index against index) becomes this string check: a filament profile whose list lacks it
  still fits `(P, F)`, and the index marks that fit `no_high_flow_form` (Orca believed to use
  index 0, the standard values). Orca print settings fit `(P, F)` only with its string
  present.
- **The own filament profile of G-Flex PETG** stays, as built, while today's built-in default
  is served to pages of before, and leaves in the release after that read is retired
  ([Onshape group profiles](2026-12-15-group-profiles-design-details.md#g-flex-petg-as-an-entry-of-the-built-in-default)).
  Meanwhile it fits exactly what it fits today (the H2S 0.4 and 0.6 mm nozzles, High Flow, as
  built), is listed in the offered list's `not_offered` from the first release (reason "kept for
  pages of before only"), so "Add a filament" never lists it, and is counted in none of the
  figures (233 catalog filaments, the counts for each printer type and nozzle). A fast test on the
  catalog entries answer holds that it is absent from every list a user adds from.
- **The OrcaFilamentLibrary's own instantiable profiles** (empty `compatible_printers`)
  stay out, as today: the BBL tree holds its own form of each generic filament for every
  Bambu Lab printer.
- **The offered list's `removed`** entries are left out of the catalog (see below).

### How it is stored

`slice/src/penguin_slice/profiles/catalog/`:

| Folder | One file for | Holds | Figures |
|---|---|---|---|
| `printer/` | each `printer_model` (printer type) | `format`, `model`, `shared` (the settings every machine profile of the model has with one value), `profiles` (each machine profile's name to its other settings) | 9 files; under 611 kB, the size measured with the three left-out models, largest 104 kB |
| `filament/` | each alias | `format`, `alias`, `vendor`, `material`, `shared`, `profiles` (each filament profile's name to its other settings and its fits) | 233 (and the G-Flex own file meanwhile); under 5.77 MB, the size measured with the left-out models' 530 profiles; largest at most 110 kB (`Bambu PC`), median 16 kB measured with them |
| `process/` | each set of Orca print settings | the flattened profile, as today | 150 files, about 7.5 kB each (198 files and 1.49 MB with the left-out models) |
| `index.json` | the catalog | `orca_version`, printers (name, model, nozzle diameter, flows, usable area and height, file), aliases (alias, file), processes (name, fits, `standard_speeds_on_high_flow`, file), `skipped` | about 60 kB, *estimated* |

With the index and the offered list, 394 files (395 while the G-Flex own file stays). Their size was measured only
with the left-out models, 446 files and about 7.9 MB; the catalog is smaller than that, and the
build records its real size. Today's 158 files hold 1,116,482 bytes (1.12 MB). Sizes measured
with JSON indented by one space and keys sorted. One flattened file per profile, indented by
four as today, would be 13.2 MB of filaments, 1.49 MB of processes and 1.44 MB of printers in
2,243 files with the left-out models, and 1,653 files without them. A flattened profile is
`shared` updated by its `profiles` entry; the slice service writes it to its scratch folder for
Orca exactly as it does a catalog file today. The page reads only what its Onshape group uses:
its memory already reaches 992 to 1,016 MiB of its 1,024 MiB target on the heaviest plate.

The whole catalog is loaded at the slice service's start and stays in memory (*estimated*
tens of MB of Python objects for 1,653 profiles). Measure both the memory and the start time
at the build, record them in the slice service's details, and hold the start within what
the standing requirement "Deploys" allows for the health check.

### The process values

`slice/src/penguin_slice/settings/table.json` keeps `settings` and gains each setting's
Orca default as written in a profile (`make_settings_table.py` already reads it,
`default_value`). It loses `process_values` and `catalog`. At its start the slice service
works out each set of Orca print settings' value of each setting exactly as `build_table` does now
(the profile's value, its first list value for a setting with no variant, else the default).
About 10 kB each as compact JSON (calculated: 1.98 MB and 21.9 kB compressed for the 198 with
the left-out models), so about 1.5 MB for the catalog's 150; the 16 of today are 160 kB and
4.8 kB.

### The one-off slice per printer type and nozzle

A target of the slice service (*proposed:* `make -C slice catalog-calibration`), run by the
agent who builds a catalog, never by a suite. For each of the 57 printer type and nozzle
pairs it slices
`sample_part.stl` with the machine profile's `default_print_profile` (fitting both flows)
and the profile of the alias `Generic PLA High Speed` that fits (one of the 21 that fit all
57), under the real-Orca lock, one at a time. It records for each: success or Orca's
`error_string`, the summary's `nozzle_diameter_mm` and `nozzle_flow`, the time and
`VmHWM`. It also slices `Generic PLA`
on `Bambu Lab P1S 0.4 nozzle` High Flow and records whether the G-code carries its standard
values (the check behind offering such a filament on a High Flow nozzle; if it does not, the
build stops marking those fits and leaves them out). The record is a dated file under
`docs/orchestration/catalog/records/` (*proposed*). A pair that fails, or whose summary
names another nozzle, is listed in the offered list's `not_offered` (no longer offered) with
the record's words.

## Which printer type and nozzle the parts are sliced for

In the wizard (*proposed:* `wizard/src/printer-type.js`), two pure functions over
`catalog.printers` of the table of settings and the offered list's printers (both names and
the reasons' words below *proposed*, named for what they return):

- **`printerTypeAndNozzle(model, nozzle)`**, from a printer type (model) and a nozzle (the nozzle
  chosen, or a fitted or listed one), to the pair `(printer, nozzle_flow)` or a reason: no
  model, `model_not_known`; a model not in
  the catalog, `model_not_in_catalog` (for a model of `TWO_NOZZLE_MODELS` the page shows other
  Bambu Lab models' line for two nozzles); flow `"standard"` when the diameter is 0.2 (within
  0.01 mm) or the flow is `null`; the catalog printer whose `model` equals the model, whose
  `nozzle_diameter_mm` equals the diameter within 0.01 mm (printer delivery's tolerance) and
  whose `nozzle_flows` holds the flow, else `nozzle_not_in_catalog` (an A1 reporting High
  Flow); a printer type and nozzle listed in the offered list,
  `printer_type_and_nozzle_not_offered`.
- **`nozzlesOf(model)`**, the offered nozzles of a printer type, in the order 0.2, 0.4, 0.6,
  0.8 mm, standard before High Flow: the Size and Flow menus of a printer's nozzles and of Add
  a printer type for download, the Nozzle menu for a printer type for download or a printer
  with an empty list, and the check of a change of printer at Send. A model for which it is
  empty is not a printer type PenguinSlicer slices for, so not supported.
- **A supported printer whose fitted nozzle gives `nozzle_not_in_catalog` or
  `printer_type_and_nozzle_not_offered`** stays supported: its Printers row reads its model, state and
  count of nozzles like any other, and the catalog's line stands above its nozzles on its
  screen. The mockup's rows "Shop A1" and "Old P1P", which show the line alone, are of an
  earlier text.

The model is compared in the form [several printers](2026-12-15-several-printers-design-details.md#terms-in-code)
fixes for the printer object, which is Orca's `printer_model` form ("Bambu Lab H2S"): the relay
adds "Bambu Lab " once, when it writes the printer record, so these functions compare the
printer object's `model` with Orca's `printer_model` as they are and add nothing. They are the
only place the mapping lives; the Printers section, the printer choice, the Settings step
and the plate configuration all take their answer.

### Printer delivery at Send

`delivery/relay/penguin_delivery_relay/plate_fit.py`, `nozzle_refusal`: when the plate's
`nozzle_diameter_mm` rounds to 0.2, the flow is not compared. A fast test for each side of
the rule. The relay runs in the front server; the printer connector does not change.

## The Orca print settings a profile slices with

The catalog's build writes the table of layers beside the catalog, one row for each of Orca's
printer profiles, by [the profiles design's rule](2026-12-15-group-profiles-design-details.md#the-table-of-layers):
the candidates are the general-purpose process profiles (any family word but "Strength" and
"High Quality") whose `compatible_printers` name that machine profile and that the offered
list does not name; three candidates' layer heights give Thin, Medium and Thick in order;
more than three, Medium is the machine profile's `default_print_profile` and Thin and Thick
the next thinner and thicker; fewer, a missing word takes Medium's set (its `…_as_medium`
flag). The build reads nothing it does not already read.
The wizard reads the rows of the Onshape group's printer types and nozzles from the catalog
entries answer and writes the name a row gives into the plate configuration's `process`;
nothing is saved in the configuration.

## The offered list

```json
{
  "format": 1,
  "not_offered": [
    {"printer": "Bambu Lab P1P 0.2 nozzle", "nozzle_flow": "standard",
     "reason": "the one-off slice's summary named a 0.4 mm nozzle"},
    {"alias": "Polymaker G-Flex PETG", "reason": "kept for pages of before only"}
  ],
  "removed": []
}
```

Each entry of `not_offered` and `removed` is a printer type and nozzle (`printer`,
`nozzle_flow`), a filament (`alias`) or Orca print settings (`process`), with a `reason`; Orca
print settings listed in `not_offered` are never a value of the table of layers. The file
names only what is not offered: an entry listed there is no longer offered, and every other
entry is offered. The real file starts
with only what the one-off slices left out. Rules the build and the fast suite check, each
failing with the entry's name: a name the catalog (before `removed`) does not hold, an entry
twice, an entry in both lists, a field not listed above, an empty reason. The slice service
reads it at start, does not start when it fails these rules, and marks each catalog entry
`offered`; it refuses nothing by it.

## What a user sees

- **Page lines** (the wizard's existing lines to the front server's log): `catalog_lost_shown`
  once per page load and Onshape group when the entries answer's `lost` is not empty, with
  the Onshape group and the lost names; `printer_type_none` once per printer, nozzle and
  reason, with the printer's id, model, diameter, flow and reason. None holds a serial number
  or a part name. Whether any reaches Sentry is [Sentry](2026-12-15-sentry-design.md)'s.
- **"Add a filament"'s filtering** is a pure function of the offered answer, the Onshape
  group's models (of its printers and its printer types for download) and the filters: rows
  fitting at least one of those models (or every row with "All printers"), each word of the
  search a case-insensitive substring of alias, brand or material, then the three menus; rows
  sorted by alias. The Printer menu lists models ("Bambu Lab H2S"). The count line counts
  aliases fitting the menu's choice. "Add" makes one save through the editing design's save,
  with every ticked alias, and opens the first new filament's section.
- **The Onshape group's filament made by "Add"** gets the catalog filament's alias as its
  name, no colour, and one profile "Standard", purpose "<alias> as Orca ships it", `layers`
  `medium`, no changes.
- **Add a printer type for download** (a task of the editing design's): Model (the offered
  printer types), Nozzle and Flow from `nozzlesOf(model)`, the nozzle a new plate starts
  with, Add. One entry per printer type: Add is refused with "<model> is already under For
  download." ("Bambu Lab X1 Carbon is already under For download.") when the model has an
  entry, whatever its nozzle. Rows under "For download" in the Printers section read the model
  and its nozzle ("Bambu Lab X1 Carbon, 0.4 mm standard nozzle"); the Settings and Send steps'
  menus read the model alone. Add is off once every offered printer type has an entry, with
  "For download already holds every printer type PenguinSlicer offers." (10, the document's
  bound, is never reached: the catalog offers nine). What the Settings step's menu lists with no printer is
  [several printers](2026-12-15-several-printers-design-details.md)'.
- **Words**, each checked by `contracts/scripts/check_user_words.py`, the design's quoted
  sentences being the authority; `<flow>` is "High Flow" or "standard", always written (one
  on-screen form for a printer type and nozzle, "<model>, <d> mm <flow> nozzle"): "Not for this
  printer"; "<alias> cannot be printed on a <model>."; "None of this Onshape group's filaments
  fits <printer name>. Add one with Add a filament in the configuration."; the count line's three
  forms "<n> filaments fit your printers.", "<n> filaments fit a <model>.", "<n> filaments."
  with "<n> shown."; "In use as <filament>"; "Not for <printer names>."; "Not for a <model>.";
  "Not for your printers."; "No filament matches. Change the search or the menus.";
  "Standard nozzle values on a High Flow nozzle."; "No longer offered. It still slices.";
  "PenguinSlicer can no longer slice with this filament. Add another filament and remove this
  one."; "Can no longer be sliced"; "PenguinSlicer can no longer slice for this printer type.
  Remove it and add another."; "Remove <model> from For download?"; "<model> is already
  under For download."; "Added <model>, <d> mm <flow> nozzle under For download."; "None. Add a printer type to
  slice for a printer PenguinSlicer does not send to."; and the lines of the rows for the
  printer choice: "PenguinSlicer cannot slice for a <model>." and "PenguinSlicer does not
  slice for a <model> yet." for a printer that is not supported, shown at its addition and on
  its screen only; "PenguinSlicer cannot slice for a <model> with a <d> mm High Flow nozzle."
  and "PenguinSlicer does not slice for a <model> with a <d> mm <flow> nozzle yet." under a
  fitted nozzle the catalog lacks or does not offer, on the printer's screen.
- **When the entries request fails,** the main screen behaves as when the table of settings
  fails today: the one retry policy, then the service's failure sentence.

## What the slice service checks

`print_config.choose_profiles` gains `nozzle_flow`:

| Check | Refusal |
|---|---|
| `(printer, nozzle_flow)` is a catalog printer type and nozzle | `slice.unknown_printer`, today's message |
| the filament profile fits `(printer, nozzle_flow)` | `slice.profiles_not_offered`, today's message; `detail` names which and the flow |
| the Orca print settings fit `(printer, nozzle_flow)` | the same |
| `nozzle_flow` is `"standard"` or `"high_flow"` when present | `slice.bad_plate_configuration` |

`nozzle_flow` left out means `"high_flow"`, but `"standard"` when Orca's printer profile's
diameter is 0.2 mm. The slice job's line gains `nozzle_flow`, so a slice's printer type and
nozzle are read from the log (standing requirement "Supportable from the server").

## The contracts, to be built

### The plate configuration

`printer` gains a companion `nozzle_flow`: string, `"standard"` or `"high_flow"`, allowed only
with `printer`, left out meaning `"high_flow"` (`"standard"` for a 0.2 mm nozzle).
The default set is unchanged. The text "on every printer in the catalog as built, x from 0 to
340 and y from 0 to 320" and "340 mm on every printer" become "the usable area of the printer
type and nozzle" (A1 mini 180 × 180 × 180 mm, the smallest; H2S 340 × 320 mm, the largest of the catalog).

### The sliced file

The summary gains `printer_model`: Orca's `printer_model`, the printer type sliced for
("Bambu Lab H2S"), or null. [Several printers](2026-12-15-several-printers-design.md)' rule
and the relay's check of another model read it.

### The table of settings, format 2

`GET /settings-table?format=2` on the slice service, `GET /api/settings-table?format=2` on
the front server, passed through as today (signed in, for no Onshape group, compressed when
accepted):

| Field | Meaning |
|---|---|
| `format` | `2` |
| `orca_version` | as in format 1 |
| `settings` | as in format 1 |
| `catalog.printers` | every catalog printer type and nozzle: `name`, `nozzle_flow`, `model` (Orca's `printer_model`), `nozzle_diameter_mm`, `usable_area`, `usable_height`, `default_process`, `offered` |

About 150 kB compact, about 28 kB compressed (the settings measured at 139,340 bytes and
27,370 compressed, the pairs calculated for the whole tree's 78; the catalog's 57 make it
smaller). Format 1 (`GET /settings-table` with
no `format`) answers today's table, the H2S High Flow entries and their process values,
from a copy of today's stored table kept beside the new one, and is retired by the rule the
editing design states for shapes kept for pages of before, with its tests.

### The catalog entries for a configuration

`POST /catalog/entries` on the slice service, `POST /api/catalog/entries` on the front server,
passed through unchanged. Body: `{"printers": [{"printer", "nozzle_flow"}], "filaments":
[alias]}`, at most 57 printer type and nozzle pairs (the catalog's own count, which the
build writes; an Onshape group's printers' nozzles and its printer types for download can
name them all) and 100 aliases, each name at most 120 characters (`slice.bad_request` past
them, or for a field not listed). These are the route's own bounds, above the configuration's
limits, which the editing design holds. Answer:

| Field | Meaning |
|---|---|
| `filaments` | for each alias asked that the catalog holds: `alias`, `vendor`, `material`, `offered`, `profiles` (each with `name` and `fits` as `[{"printer", "nozzle_flow"}]`, a fit carrying `no_high_flow_form: true` where the filament has no form for that flow) |
| `layers` | for each pair asked, its printer profile's row of the table of layers: `thin`, `medium`, `thick`, `thin_as_medium`, `thick_as_medium` |
| `processes` | each set of Orca print settings the rows name: `name`, `fits`, `standard_speeds_on_high_flow` |
| `process_values` | for each set of Orca print settings of `processes`, as format 1's |
| `lost` | `{"printers": [...], "filaments": [...]}`: the names asked that the catalog does not hold |

For an Onshape group with one H2S and three nozzles, 0.4, 0.6 and 0.8 mm (nine sets of Orca
print settings named, three for each nozzle) the answer holds about 90 kB of values,
*calculated* from the values' 10 kB each.

### The offered catalog filaments, for "Add a filament"

`GET /catalog/offered` on the slice service, `GET /api/catalog/offered` on the front server,
passed through unchanged: every offered alias with `vendor`, `material` and `profiles`
(`name`, `fits` as names of Orca's printer profiles, and `no_high_flow_form`, the names of two-flow
printers whose High Flow form it lacks, present only when not empty). 344,609 bytes compact,
13,323 compressed (calculated on the 2.4.2 files in that shape). The page drops it when the
search closes.

### Examples

Hand-written and short, as `examples/settings-table.json` is: format 2 with five printer
profiles (H2S 0.4 standard and High Flow, H2S 0.6 High Flow, A1 0.4, X1 Carbon 0.4 standard); an
entries answer with one lost alias and the rows of the table of layers for two of Orca's
printer profiles, one with `thin_as_medium`; an offered answer with four
aliases, one with `no_high_flow_form`. The real catalog's counts are asserted from the real
files, never retyped in a test.

## Restarts, deploys, older pages and printer connectors

- Deploy order: slice service, then front server, as today, so a front server of this
  release never stands in front of a slice service of the previous one.
- A page of before calls `GET /api/settings-table` and gets format 1 until it is retired.
- The relay's 0.2 mm rule ships with the front server. The printer connector is untouched.

## New entities and identifiers

| Entity | Identifier | Durability | Documented | Rename and lifecycle |
|---|---|---|---|---|
| printer type and nozzle | `(printer, nozzle_flow)`, two fields | until Orca renames the machine profile | the plate configuration, the table of settings, the configuration | a renamed machine profile under For download is lost; the Onshape group adds the new one |
| catalog filament | `alias` | until Orca renames the profiles | the catalog entries contract, the configuration | a renamed alias is lost; Orca's `renamed_from` (12 files at 2.4.2, 11 filament and 1 process) is not followed |
| offered list entry | the names above | until a pull request changes the file | the offered list's rules here, then the slice service's details | removed from `not_offered`: offered again |

No new id grammar: `nozzle_flow` takes the sliced file's existing words, and the alias is
Orca's own.

## What this design needs from the others

See the spec. The shapes this design depends on and does not own: the configuration's list
of printer types for download and the Onshape group's filament naming an alias (editing an
Onshape group's configuration); a printer's model in one fixed form, its fitted nozzle, its
list of nozzles and the nozzle chosen, and the table of a printer's states (several
printers); the table of layers' rule and a profile's `filament_overrides` over its filament's
alias (Onshape group profiles).

## Tests

At the lowest level that shows each; no fast test uses the real Orca or the installed
profile tree.

- **Slice service, fast,** on a made-up tree: printer flows from the variant list (a
  standard-only model, a two-flow model, a two-nozzle model skipped and listed in `skipped`
  with its filament profiles and Orca print settings, a 0.2 mm profile standard only); filament and process fits by variant string
  (a standard-only filament fits a High Flow nozzle with `no_high_flow_form`, a
  standard-only Orca print settings do not); grouped files, where every assembled profile
  equals the flattened one; the offered list's every
  refusal and `removed` leaving the catalog; no catalog file over 256 kB, checked on the
  real checked-in catalog (a size check, not a time check); the checked-in offered list
  against the checked-in index; process values worked out at start equal the values of
  today's stored table for the 16 H2S Orca print settings; each refusal of the fit check
  including the flow; `nozzle_flow` left out means High Flow, and standard for 0.2 mm;
  format 1 equals the kept copy; the entries answer with lost names, the limits and a name
  past 120 characters; the offered answer; the summary's `printer_model`.
- **Slice service, real Orca:** the existing check that the checked-in catalog equals what
  the build writes now covers the grouped files and the offered list; the existing walk
  with each profile of the built-in default stays; two new slices, the H2S 0.4 mm standard
  nozzle (the owner's) and the A1 0.4 mm, each asserting the summary's diameter, flow and
  model. That adds two slices of the sample part to the suite, a few seconds each.
- **Printer delivery, fast:** `nozzle_refusal` for a 0.2 mm plate against a High Flow report,
  and for a 0.4 mm plate against a flow that differs.
- **Front server, fast:** the three routes pass through unchanged, gzip or plain, signed in,
  for no Onshape group, a slice service that does not answer giving `front.slice_unreachable`, as
  the route of the table of settings is tested today.
- **Wizard, fast:** `printerTypeAndNozzle` and `nozzlesOf`, row by row; the fit marks and the
  sentence; a stored plate following the editing design's rule; "Add a filament"'s filter,
  search by models, order, count, one save and the first new filament opened; Add a printer
  type for download's menus and its refusal of a second entry of one model whatever the
  nozzle; the lost and "No longer offered" marks of each
  kind; the entries request failing; the two page lines.
- **Slice service, fast, the table of layers:** written by the build from the made-up tree
  with a machine of exactly three candidates whose default is the thickest (as the H2S 0.6 mm
  nozzle), one of more than three whose thinner and thicker sets carry other family words
  ("Optimal", "Draft"), one of two candidates (as the H2S 0.2 mm nozzle), a "High Quality"
  and a "Strength" set the rule skips, a tie at one height, a candidate the offered list names,
  and an A1-like "Strength" default; held by the profiles design's test.
- **Joined:** no new test. The existing joined walk reads the table through the real front
  server and slice service; it moves to format 2 and the entries route, which shows that the
  real routes agree.
- **Contracts:** the to-be-built examples held by `check_to_be_built.py`; every sentence
  above in the words check.

## The fakes

- The wizard's fake front servers answer format 2, the entries and the offered routes from
  the contract's examples.
- The front server's fake slice service passes the same examples.
- No fake of Orca changes. What a fake cannot show (Orca accepting each printer type and nozzle,
  standard values on a High Flow nozzle) is the one-off slice's record.

## The three lists

### Principles the design touches

| Principle | Conforms or amends |
|---|---|
| Standing requirement "Deploys" | Conforms: format 1 kept for pages of before, `nozzle_flow` left out keeps today's meaning, deploy order unchanged, the slice service's start measured |
| "Errors" and "Words" | Conforms: existing codes, new sentences through the words check |
| "Supportable from the server" | Conforms: the slice job's line gains `nozzle_flow`; three page lines |
| "Upstream code" | Conforms: Orca's source read for facts (variant lists, the 0.2 mm rule, the main nozzle), paraphrased, none copied. The catalog is Orca's profile data, transformed, as it is today; it grows from 157 to 1,653 profiles |
| "Tests" and the quality bar | Conforms: the one-off slice is a calibration run outside every suite; the real-Orca suite grows by two slices |
| The owner's "no very large files" | Conforms: grouped tree, largest file about 110 kB, a test at 256 kB |
| The architecture's security section | No change: nothing secret, no new store, the configuration's readers unchanged |

### Adversaries

- The offered list is not enforced at the slice service or at a save: it would defend only
  against a user of the same Onshape group enabling a catalog entry by hand, who can already slice
  with any catalog entry. So nothing refuses it.
- The entries route's limits (57, 100, 120 characters a name) and the slice service's
  existing body limit stop a signed-in client from asking for the whole catalog's process
  values in one request, and bound what the page writes back into its log; the offered
  route is the same size for everyone and is compressed.
- No other mechanism is added.

### Assumptions about outside systems

| Assumption | Rests on | Seen or believed | If wrong |
|---|---|---|---|
| Orca's command line slices with the flow named in `nozzle_volume_type` and takes each profile's values at that flow's variant string | `flatten_orca_profiles.py`'s reading of `update_values_to_printer_extruders` | Believed for standard; High Flow seen on the H2S 0.6 mm | The one-off slice and the new real-Orca slice of the 0.4 mm standard show it |
| A filament profile with no High Flow variant, on a High Flow nozzle, is sliced with its standard values (variant index 0) | the build script's reading of Orca's variant lookup | Believed | The one-off check shows it; such fits are then left out on a High Flow nozzle |
| Speeds are read as one value on 2.4.2 | `print_options_with_variant` in the pinned `PrintConfig.cpp` | Seen in source; the phase 2 review guide's section "The High Flow speeds Orca does not use" reports the 120 mm/s outer wall | Plates on High Flow are faster than the spec says |
| A 0.2 mm nozzle is standard in Orca | `Plater.cpp` at v2.4.2 on the web; Orca's installed files carry both flows for 0.2 mm | Believed: read in source on the web, not in the files, not at a printer | Harmless: the check at Send compares only the diameter for 0.2 mm |
| The P1 and X1 families report their nozzle's flow | nothing | Not known | Printer delivery's check skips a flow the printer does not report (`plate_fit.py` lines 82 to 86), so a nozzle chosen with the wrong flow is sent; the Send step's grey line asks the user to check the flow |
| The relay's model names plus "Bambu Lab " equal Orca's `printer_model` | the relay's table and the 12 models | Seen for the names, believed for the printers' answers | A printer's model is no printer type of the catalog and shows "cannot slice for" |

## Differences from the code as built

- `slice/scripts/flatten_orca_profiles.py`: `H2S_PRINTERS`, the forced `nozzle_volume_type`,
  the High Flow skip and the index check of "dropped" go; every printer, the flows, the main
  extruder, the string fit, the grouped files and the offered list's check come in. Its
  docstring changes.
- `slice/src/penguin_slice/profiles/catalog/`: rewritten in the grouped form.
  `profiles/printer.json`, `filament.json` and `process.json` (the default set) stay.
- `slice/src/penguin_slice/print_config.py`: `Catalog` reads the grouped files and fits by
  flow; `choose_profiles` takes `nozzle_flow`; `write_process_with_overrides` and the
  assembly of a printer type and nozzle write `nozzle_volume_type`.
- `slice/scripts/make_settings_table.py` and `settings_table.py`: the stored table loses
  `process_values` and `catalog` and gains defaults, with a kept copy of today's table for
  format 1; values worked out at start; formats 1 and 2; the two new routes in `web.py`.
- The sliced file's summary writer gains `printer_model`.
- `slice/scripts/write_filament_profile_names.py`: its table grows from the H2S's ids to the catalog's 233 (with `PMPE20` while the G-Flex own
  file stays);
  `contracts/examples/filament-profile-names.json` and the relay's copy follow.
- `slice/tests/test_settings_table.py` counts 137 filaments; `tests_orca/test_settings_table.py`
  and the catalog's real-Orca check change with the form.
- `delivery/relay/penguin_delivery_relay/plate_fit.py`: the 0.2 mm rule.
- `front/src/penguin_front/settings_table.py`: `format` passed on; two pass-through routes.
- The wizard: the table's reader takes format 2 and the entries answer; `printerTypeAndNozzle` and
  `nozzlesOf`, the Filament menu's marks, "Add a filament", Add a printer type for download,
  the rows of the table of layers; the plate configuration carries `nozzle_flow` and the
  `process` the table of layers gives.
- `slice/scripts/flatten_orca_profiles.py` also writes the table of layers.
- **From the text before the mockup rounds** (none built): `printerProfile` from the reported
  nozzle, the process function with `chosen`, `same_name` and `default` and its fallback
  line and page line `process_fallback_shown`, the entries route's `processes` asked and its
  lost Orca print settings, the offered route's Orca print settings, a new filament's colour
  `#9aa0a6`, the Printers line of a printer that reports no flow, Orca print settings shown
  by the name before `" @"`, the entries route's bound of 40, and more than one entry of a
  printer type under For download.
- Documents: `slice/README.md` ("Offer profiles: the profile catalog", "Who notices a
  configuration that names a profile the catalog has lost", "Taking a new Orca version"),
  `slice/README-details.md` ("Profiles"), `front/README.md` ("The list of settings and the
  profile catalog's names", "A configuration that names a profile the catalog has lost"),
  `front/README-details.md`, `wizard/README.md` (the Settings step, advanced settings'
  source of the profile's value), `wizard/README-details.md`, `delivery/README.md` and its
  details (the nozzle check); the contracts `settings-table.md`, `slice-http-interface.md`,
  `wizard-front-server.md`, `plate-configuration.md`, `sliced-file.md` and
  `configuration.md` (its paragraph on who checks names against the catalog); `CLAUDE.md`'s
  component table for `slice/`; the plan's backlog entries "Nozzle options, and a test with
  each of the owner's nozzles" (slicing for the nozzle fitted is this work; the built-in
  default's 0.4 mm choices stay there), "Profiles for the real printer" (the High Flow
  speeds, now counted for every model) and "Taking Orca 2.5.x" (the catalog rebuilt, the
  offered list checked, `renamed_from` to consider).

## Adversarial review (folded in)

This design was reviewed once on its own and twice as part of the set of six, before the
owner read it, and revised to every finding judged material; the body of both files states
the result. The records:
[the review of this design](../orchestration/before-other-teams/reviews/wider-profile-catalog-review.md),
[the review of the six as a set](../orchestration/before-other-teams/reviews/whole-set-review.md),
[the rulings that settled where the six met](../orchestration/before-other-teams/rulings-after-review.md)
and [the check of the revised set](../orchestration/before-other-teams/reviews/whole-set-check-2.md).
