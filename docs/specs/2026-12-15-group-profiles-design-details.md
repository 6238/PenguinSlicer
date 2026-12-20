# Profiles an Onshape group makes for itself: details for the builders

The builder's companion to [the design](2026-12-15-group-profiles-design.md), sectioned like
it; not needed for approval. It holds the code-level names, the shapes that pass between
components (written as changes "To be built" to the named contracts), figures, error codes,
the tests and fakes, and the design process's three lists. A detail marked *proposed* is the
builder's to settle; a shape between components is fixed here.

This design writes into shapes two sister designs own:
[editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md) (the
built-in default, an Onshape group's differences, the entry of a profile, its identifiers,
every save, the rule when another user saved first) and
[the wider profile catalog](2026-12-15-wider-profile-catalog-design.md) (a printer type and
nozzle as `(printer, nozzle_flow)`, `printer` the name of Orca's printer profile, catalog
filaments as `alias`, the table of settings' format 2, the catalog entries answer, the Orca
print settings each of Orca's printer profiles has, lost entries). Field names
below that belong to those designs are theirs; where their revision renames one, theirs wins
and this file follows.

Facts below were read on Wed 2026-12-16 in the code of the branch `before-other-teams-specs`,
in the pinned Orca 2.4.2's source at `slice/tools/orca-source` (only `Preset.cpp`,
`PrintConfig.cpp`, `Tab.cpp` are fetched; Orca's G-code writer is not), and in Orca's Bambu
Lab profile files at `slice/tools/orca/squashfs-root/resources/profiles/BBL/filament`.

## The problem: what exists today

- Advanced settings: `wizard/src/settings.js` (a change is Orca's name and a value string,
  cleared on a change of filament or profile), `wizard/src/panel/settings-step.js`,
  sentences in `wizard/src/sentences.js`. Stored per plate in `plates/<plate_id>` as
  `settings: {filament, profile, changes}` (`wizard/src/storage.js`).
- The table of settings: `slice/scripts/make_settings_table.py` reads
  `s_Preset_print_options` and `TabPrint::build`, with
  `slice/src/penguin_slice/settings/classification.json` (`programmatic`, `not_offered`);
  334 settings, none of kind `text`, none `per_variant`.
- Overrides: `settings_table.validate_overrides` (numbers by `FORMS`, ASCII digits, at most
  `MAX_NUMBER_CHARS` = 40; control characters and surrogates refused),
  `print_config.write_process_with_overrides` (one value written for every variant when
  `per_variant`, a path no real setting exercises yet), `print_config.plate_needs` (the
  summary's `filament_profile` = `short_profile_name`, the name cut at `" @"`),
  `print_config.NOZZLE_FLOWS` (`Standard` → `standard`, `High Flow` → `high_flow`).
- **G-Flex PETG as built** ([its plan](../plans/2026-12-14-g-flex-petg-filament-plan.md),
  Mon 2026-12-14): the own filament profile
  `slice/src/penguin_slice/profiles/own/filament/` `Polymaker G-Flex PETG @BBL H2S`, parent
  `Generic PETG @BBL H2S`, fitting `Bambu Lab H2S 0.4 nozzle` and `0.6 nozzle`, built by
  `slice/scripts/flatten_orca_profiles.py` with its refusals; `filament_id` `PMPE20` in
  `contracts/examples/filament-profile-names.json` and the relay's copy; the built-in default's
  third filament "G-Flex PETG" with one profile "Standard" naming it; the relay's line `send`
  with `needs.filament_profile`; the log reader's `--report sends` naming the filament profile
  from the table of names. Every flattened catalog file holds `filament_settings_id` as `[""]`.
- The configuration: `front/src/penguin_front/configuration.py`, `GET`/`PUT
  /api/configuration` (`PUT` unused by the wizard); no check against the catalog or table.
- The relay at Send: `delivery/relay/penguin_delivery_relay/plate_fit.py` (material warns,
  `filament_id` orders the preselection); the start command names only the source.

## Terms, as named in code and contracts

| Design term | Contract and code name |
|---|---|
| profile | the entry of a profile in the editing design's format 2 (a filament's `profiles`, in the built-in default or in `added` and `changed` of the differences) |
| Layers (Thin, Medium, Thick) | `layers` of the entry, `"thin"`, `"medium"` or `"thick"` |
| the table of layers | `layers-table.json` (*proposed*), beside the catalog: one row for each of Orca's printer profiles (a printer type and nozzle size), below |
| printer type | a model, the printer object's `model` ("Bambu Lab H2S") |
| Orca's printer profile | Orca's machine profile, named in a plate configuration's `printer` as today |
| Orca print settings | Orca's process profile, named in a plate configuration's `process` as today |
| a profile's changes to settings | `overrides` of the entry; `overrides` in a plate configuration, as today |
| a profile's changes to filament settings | `filament_overrides` of the entry; `filament_overrides` in a plate configuration |
| settings that follow the nozzle | `follows_nozzle` (*proposed*), the table's list of names never held in `overrides`: `layer_height` and the `*line_width` settings at least; the exact list is settled while building |
| a printer's limits | `printer_limits` (*proposed*), keys of Orca's printer profile paired with the settings they bound, checked only for one printer type and nozzle (the Settings step and the slice), never at a save |
| catalog filament | the filament's `catalog_filament`, a catalog filament's `alias` |
| the Filament tab's settings | the table's `filament_settings` |
| nozzle flow | `nozzle_flow`, `"standard"` or `"high_flow"`, mapped from Orca's words by `print_config.NOZZLE_FLOWS` alone |

## What a user sees: the wizard

- **Tabs.** Advanced settings draws `settings` (Print settings) and `filament_settings`
  (Filament) from the table, each with its sections from `section`. Orca's option names are
  one namespace (one `PrintConfigDef`), so the plate's `changes` stays one map; the table says
  which kind each is. A stored change whose name is in neither array is dropped on opening.
- **Filament values** come from `GET /api/filament-values` for the plate's catalog filament
  and printer type and nozzle, asked when advanced settings opens (or the changes box opens a
  filament setting), kept in memory for the page's life keyed by `orca_version`, alias and
  Orca's printer profile with flow. A failure leaves the Filament tab showing the service's two sentences with
  its controls disabled; nothing else is affected. A setting's profile value is, in order:
  the user's change; the profile's `filament_overrides` value (for the plate's nozzle flow);
  the answer's value. The tab's first line is `FILAMENT_BASED_ON` (*proposed*), "Based on
  ${alias}"; the Print settings tab's is "Based on ${the Orca print settings' whole name}"
  ("Based on 0.24mm Balanced Quality @BBL H2S 0.6 nozzle"). A name of the
  profile's `filament_overrides` that is not in `filament_settings` (only a built-in default
  profile holds one) is listed at the tab's foot under "Also set by ${profile}", read-only.
- **Per nozzle flow.** `per_variant` comes from `filament_options_with_variant` (36 names
  besides `filament_extruder_id` and `filament_extruder_variant`; it holds
  `during_print_exhaust_fan_speed` and `complete_print_exhaust_fan_speed` and none of
  `fan_min_speed`, `fan_max_speed`, `overhang_fan_speed`, `additional_cooling_fan_speed`, read
  in the pinned source). In advanced settings a change to a `per_variant` setting is for the
  nozzle chosen's flow; under it `FLOW_ONLY` (*proposed*), "For a High Flow nozzle. Set the
  standard nozzle's in ${profile}'s advanced settings in the configuration." (or the other
  way). On the Settings step, while the chosen profile holds a `per_variant` value for one
  flow only and the nozzle chosen is of the other, one grey line: "${profile} sets the
  ${setting, lower case} for a High Flow nozzle only. On a ${nozzle} nozzle it prints
  ${alias}'s." (one line for each such setting, as the mockup draws them). Where the answer
  lists one variant (an A1), the profile's value for that nozzle's flow applies. Orca's
  variant names map by their flow word alone: `Direct Drive Standard` and `Bowden Standard` →
  `standard`, the two `High Flow` ones → `high_flow` (the
  Bowden forms belong only to a model the catalog leaves out). Tests: the line shown and not
  shown, the one-variant case.
- **"Nil".** An entry with `nil_allowed` offers someone else's value beside a value
  (*proposed* control). `nil_allowed` comes from Orca's nullable type (`def->nullable`), not
  from the page. Its label comes from `nil_label`: `"printer"` → "Printer's value" (the
  retraction overrides), `"process"` → "Print settings' value" (the four ironing overrides).
- **The temperature note.** Under `nozzle_temperature` and `nozzle_temperature_initial_layer`,
  only for a value the user changed or the profile changes, when it is outside the range (the
  profile's `filament_overrides` `nozzle_temperature_range_low` and `_high` where it holds them,
  as G-Flex PETG holds 240; else the answer's, the catalog filament's for the plate's printer
  profile; the two are not offered): `${value} °C is outside the ${low} to ${high} °C that
  ${alias} recommends.` (Generic PETG on the H2S: 220 to 270.) No note when a bound is 0 or
  missing.
- **The changes box.** A filament setting's line is the other settings' line text followed
  by ` (filament)`.
- **The check on the Settings step.** Whenever the Settings step's printer type, nozzle or
  profile changes, the page sends the profile's changes (the plate's own on top) to the front
  server's *proposed* `POST /api/profiles/check`, which passes them to the slice service's
  `POST /profiles/check` for that one printer type and nozzle. A problem shows one amber line,
  `PROFILE_NOT_ALLOWED` (*proposed*): "${profile} sets ${setting label} to ${value} ${unit}. A
  ${model} takes at most ${limit} ${unit}. Choose another nozzle or profile." ("Structural sets
  Outer wall acceleration to 20000 mm/s². A Bambu Lab A1 takes at most 12000 mm/s². Choose
  another nozzle or profile."), and Next is off until another printer, nozzle or profile is
  chosen; the Send step's change of printer shows the same line with Change settings. The
  slice service unreachable leaves Next on, the slice's own check being the backstop. Wizard
  test (*proposed* `settings-step-profile-check.test.js`): the line shown and Next off for a
  refused change, cleared by another nozzle, by another profile, and absent while the check
  answers no problem.
- **Save as profile.** New sentences in `wizard/src/sentences.js`, exactly as the design
  gives them. Field limits: name 1 to 40 characters, purpose 1 to 120 (the configuration's
  rules; the contract requires `purpose`); both trimmed, control characters removed as typed.
- **What a save writes**, through the editing design's read and `PUT` with `based_on`, into
  the differences:
  - *new profile:* a new entry of a profile in the current filament (`added` of the
    filament's `profiles` for a built-in default filament, or the added filament's own
    `profiles`), with a fresh `id`, `name`, `purpose`, `layers` (the starting profile's; the
    dialog says "It takes ${profile}'s layers, ${Thin|Medium|Thick}, and serves every printer
    and nozzle."), `overrides` (the starting profile's with the plate's changes on top, but no
    name of `follows_nozzle`), `filament_overrides` (the starting profile's with the plate's filament changes on
    top, every value as typed, one equal to Orca's included; a `per_variant` value written
    under the nozzle chosen's flow, the other flow's kept);
  - *replace:* the same written over the current profile, keeping its `id` (for a built-in
    default profile, a `changed` entry holding the changed settings): every setting the plate
    changed is set, for the plate's flow where `per_variant`, and every other setting and flow
    the profile holds is left as it was. A save never removes a setting the user did not touch
    in it. Wizard test: a profile holding flow limit 12 set on an A1 profile (catalog 8),
    replaced from an H2S plate (catalog 12) that changed only the fan, keeps 12;
  - the dialog shows `SAVED_FOR_FLOW` (*proposed*), "Filament settings are saved for a High
    Flow nozzle." (or "a standard nozzle"), while the plate changes a `per_variant` setting,
    and `NOT_SAVED_FOLLOWS_NOZZLE` (*proposed*), "Layer height and line widths are not saved.
    They follow the nozzle and the layers.", while the plate changes a name of
    `follows_nozzle`, which neither choice writes;
  - an Onshape group with no differences writes its first document as the editing design says.
- **On `409 front.configuration_changed`:** the editing design's message and **Save again**.
  Save again rebuilds the same save on the newer document by `id`: a name now taken shows the
  taken-name line; a replaced profile gone turns the choice into a new profile with the old
  name. Only the retry policy's repeat of a lost answer otherwise.
- **A profile's screen** (`profile-screen.js` *proposed*, the mockup's `renderProfile`) is one
  form of the editing design's: the draft `{name, purpose, layers, values, drop}`, where
  `values` is the profile's `overrides` and `filament_overrides` as one map (a `per_variant`
  value as `{standard, high_flow}`); Save writes them by the editing design's save, one entry
  whose lines are each that changed (`profile` `renamed`, `profile_purpose`,
  `profile_layers`, `profile_settings`). "What it changes" lists `values` in the table's
  labels and units, a per-flow value as "<label> 230 °C on a standard nozzle, 245 °C on a High
  Flow nozzle". It marks from the table and the entries answer alone: a lost catalog filament
  (`lost.filaments`), one off the offered list (`offered: false`), a saved setting not in
  `filament_settings` or `settings`, or out of its entry's bounds. **Drop this setting** marks
  one name for removal at the form's Save ("<label> is dropped when you save." with Keep it).
  The quiet example: "For example, on <the first supported printer by name> with a <its fitted
  nozzle, else the first of its list> nozzle, <profile> prints with Orca's <Orca print
  settings> and these changes.", or "on a Bambu Lab H2S with a 0.6 mm High Flow nozzle" with
  no printer.
- **A profile's advanced settings** (`C.sub.adv` in the mockup) are the same form, drawn with
  the wizard's advanced settings' components: the two tabs with their counts of `values` in
  each, the table's sections as groups, each row's control the wizard's. Orca's values shown
  are those of the Orca print settings the profile's Layers gives on the plate's printer type
  and nozzle (the target's model with the nozzle chosen, or the built-in default's), and the
  catalog filament's filament profile there, from the answers the wizard already reads; a row
  of `follows_nozzle` shows Orca's value read-only, with no control; a value of `values` is
  marked changed, with "Orca's value <v> Reset" ("…for both flows Reset" on a per-flow row),
  and Reset removes it from `values`. **Per-flow rows** always show two fields, Standard and
  High Flow, checked by `settings-at-bounds.json` as typed; an emptied field removes that
  flow's value. A typed figure past the table's bound is refused in the row ("Nozzle
  temperature must be at most 350, not 2400."), one that is not a figure with "<label> is a
  number, such as <Orca's value>." The groups stand in the configuration area's list from
  480 px and in the band's menu below it, as the editing design's frame allows for this one
  screen. The back button returns to the profile's screen with the draft kept.
- **Add a profile** (the mockup's `renderAddProfile`): Name, What it is for, Start from (the
  filament's profiles, its first chosen), the note "The new profile starts with the layers
  and changes of <profile>. Change them on its screen."; Add profile writes a new entry with
  the starting profile's `layers`, `overrides` and `filament_overrides`, checked by the slice
  service as any new profile with changes, and opens it.
- **Before submitting,** the page refuses to submit a plate whose profile holds a saved
  setting the table lacks or a value its entry refuses, with the design's sentence (*proposed*
  `PROFILE_SETTING_LOST`); the slice service's codes are the backstop.

## The table of layers

- **Made at each catalog build** by the catalog's build script (*proposed*
  `slice/scripts/flatten_orca_profiles.py`, beside the files it already writes), from the same
  Orca files, into `slice/src/penguin_slice/profiles/layers-table.json` (*proposed*), and
  committed with the catalog: `{"orca_version", "rows": {"<Orca's printer profile>":
  {"thin": "<Orca print settings>", "medium": "...", "thick": "...", "thin_as_medium":
  true | false, "thick_as_medium": true | false}}}`, one row for each printer type and nozzle
  size; the flow chooses nothing, Orca print settings serving both flows. The table is data,
  made and checked while building.
- **The candidates** are the Orca print settings listing that printer profile in
  `compatible_printers`, held in the catalog (not named in the offered list), and
  general-purpose: every family but "Strength" and "High Quality" (the **family** is the words
  between "mm " and " @"), whatever the family word ("0.24mm Draft", "0.16mm Optimal",
  "0.24mm Balanced Quality"). A layer height is `layer_height`, resolved through `inherits`.
  Where two candidates share a layer height, one stands for it: the one of the default's
  family, then the first by name. **The default** is the printer profile's
  `default_print_profile` (seen in the H2S's files: 0.2 nozzle "0.10mm Standard @BBL H2S 0.2
  nozzle", 0.4 nozzle "0.20mm Standard @BBL H2S", 0.6 nozzle "0.30mm Standard @BBL H2S 0.6
  nozzle", 0.8 nozzle "0.40mm Standard @BBL H2S 0.8 nozzle"); where it is not a candidate (the
  A1's 0.6 nozzle names "0.30mm Strength @BBL A1 0.6 nozzle"), the default stands for the
  candidate at its layer height, else the nearest to it, the thinner on a tie.
- **The rule, by the count of candidates' layer heights.** Three: `thin`, `medium` and
  `thick` in order of layer height. More than three: `medium` is the default, `thin` the
  candidate next thinner and `thick` the next thicker. Fewer than three: `medium` is the
  default, the other candidate (if any) is `thin` or `thick` by being thinner or thicker, and
  a missing word takes `medium`'s set, the nearest, with its `…_as_medium` flag true.
- **The H2S, seen in Orca 2.4.2's files on Thu 2026-12-17.** 0.2 nozzle, two candidates (its
  "0.08mm High Quality" is not general-purpose): Thin as Medium, Medium "0.10mm Standard @BBL
  H2S 0.2 nozzle", Thick "0.12mm Balanced Quality @BBL H2S 0.2 nozzle". 0.4 nozzle, three
  (its four "High Quality" sets, 0.08 to 0.20 mm, are not candidates): "0.16mm Standard @BBL
  H2S", "0.20mm Standard @BBL H2S", "0.24mm Standard @BBL H2S". 0.6 nozzle, three: "0.18mm
  Balanced Quality @BBL H2S 0.6 nozzle", "0.24mm Balanced Quality @BBL H2S 0.6 nozzle", "0.30mm
  Standard @BBL H2S 0.6 nozzle". 0.8 nozzle, three: "0.24mm Balanced Quality @BBL H2S 0.8
  nozzle", "0.32mm Balanced Quality @BBL H2S 0.8 nozzle", "0.40mm Standard @BBL H2S 0.8
  nozzle". On the 0.6 and 0.8 mm nozzles Medium is not Orca's default; this is what makes every
  built-in default profile convert exactly (below). Every other printer type's rows are
  believed until the table is made and checked while building (on the X1 Carbon's 0.4 mm
  nozzle, more than three: "0.16mm Optimal @BBL X1C", "0.20mm Standard @BBL X1C", "0.24mm
  Draft @BBL X1C", seen as files, not as a built row). No table of every row is written here:
  the build makes it.
- **Checked** by a fast test in the slice service (*proposed* `test_layers_table.py`): every
  row's three names are Orca print settings the catalog holds and that list that printer
  profile; Thin's layer height is below Medium's and Thick's above, unless its flag holds; no
  value is of the families "Strength" or "High Quality"; the table's `orca_version` is the
  catalog's; and a hand-written table of the four H2S rows above equals the built one. The
  real-Orca suite slices the sample part once with each row's three on one nozzle of each
  printer type.
- **Read** by the page from the catalog entries answer, which gains the rows of the Onshape
  group's printer types and nozzle sizes (a few hundred bytes), and by the slice service's
  check. The page writes the chosen name into the plate configuration's `process`, as today;
  the slice service checks only that it is a set of Orca print settings of the catalog
  fitting the plate's printer profile, as built.
- **The quiet line** (`ORCA_LINE` *proposed*): "Print settings: Orca's ${Orca print settings},
  with ${profile}'s changes."; where the word's flag holds, it adds " Orca has nothing
  thinner for a ${size} mm nozzle. Thin prints as Medium here." (for Thick: "nothing
  thicker … Thick prints as Medium here.").
- **The slice job's line** gains `layers` and `process`, so the log shows which Orca print
  settings each slice took. **`layers` is written by the front server** from the merged
  configuration's profile, found by the submit's `config_profile_id` (below), never from the
  page's text.

## Which filament settings are offered: the classification

- `make_settings_table.py` also reads `s_Preset_filament_options` (Preset.cpp, 126 names at
  2.4.2), the pages of `TabFilament::build` (Tab.cpp) with `add_filament_overrides_page` (the
  page "Setting Overrides"), and `filament_options_with_variant` (PrintConfig.cpp: 36 settings
  besides `filament_extruder_variant`) for `per_variant`. Each setting's Orca type at 2.4.2:
  `coBools` 16, `coEnums` 1, `coFloats` 37, `coInts` 37, `coPercents` 3, `coString` 3,
  `coStrings` 13, and 16 retraction overrides made in a loop from the printer's options
  (3 on and off, 2 choices, 11 numbers).
- **The rule for a filament setting's list.** Every filament setting is a list in Orca (one
  value for each filament), which `_entry` refuses today for a setting not kept for each
  variant. For a filament setting the builder reads the list's element type as the entry's
  kind (`coFloats` → number, decimal; `coBools` → choice `"0"`/`"1"`; and so on), since a
  plate has one filament: the entry takes one value, which the slice service writes as a list
  of one, or of the profile's variant count when `per_variant`. Tested on the made-up Orca
  source with one per-variant and one plain list setting.
- `classification.json` gains a `filament` object with its own `programmatic` and
  `not_offered`, each name with its reason; a filament setting classified nowhere fails the
  build. **The build also fails when a setting whose Orca type is `coString` or `coStrings`
  is offered,** whatever page it is on.
- Fixed by this design:
  - programmatic: `filament_start_gcode`, `filament_end_gcode`,
    `filament_change_extrusion_role_gcode`;
  - not offered, text: `filament_type` (the material), `compatible_printers`,
    `compatible_printers_condition`, `compatible_prints`, `compatible_prints_condition`,
    `inherits`, `filament_extruder_variant`, `filament_notes`, `filament_vendor`,
    `default_filament_colour`, `volumetric_speed_coefficients`,
    `adaptive_pressure_advance_model`, `filament_ramming_parameters`;
  - not offered, other: `nozzle_temperature_range_low`, `nozzle_temperature_range_high` (they
    only feed the note and Orca's warnings), and every setting on no page of
    `TabFilament::build` (among them `filament_flush_temp` and
    `filament_flush_volumetric_speed`, whose lines are commented out there).
- `filament_id` and `filament_settings_id` are not settings of the list; neither can be
  changed on the page (a built-in default profile may set `filament_id`, as G-Flex PETG does).
- **Bounds PenguinSlicer adds** (in the classification, each with its reason, written into
  the table's entries so the bounds file, the page and the slice service share them):
  `filament_diameter` and `filament_max_volumetric_speed` above 0 (`min` 0 with
  `min_exclusive`); `max` 350 for `nozzle_temperature`, `nozzle_temperature_initial_layer`,
  `idle_temperature` and `filament_tower_interface_print_temp`, 120 for the twelve plate
  temperatures, 70 for `chamber_temperature` and `chamber_minimal_temperature`. Figures behind
  them: Orca's `max_temp` 1,500; bed `max` 300; the highest `nozzle_temperature` in Bambu Lab's
  files 320 (`Generic PPS @BBL X1E`), highest `nozzle_temperature_range_high` 340
  (`fdm_filament_pps`), highest plate temperature 110 (`fdm_filament_pc`), highest chamber
  value 65 (in `chamber_temperatures`, a key Orca 2.4.2's list does not hold).
- Orca's Bambu Lab files hold keys the pinned Orca's list does not (`chamber_temperatures`,
  `filament_ramming_volumetric_speed`, `filament_pre_cooling_temperature`,
  `filament_overhang_*_speed` and others). The Filament tab cannot show them, and Orca 2.4.2
  ignores them.
- **Settings that follow the nozzle.** `classification.json` gains `follows_nozzle`
  (*proposed*), names of `settings` that stay offered on a plate (as built) but are never
  written into a profile's `overrides`: `layer_height` and every `*line_width` setting at
  least, the exact list settled while building. The configuration's rule refuses such a name
  in a profile's `overrides` (`front.configuration_invalid`), and the slice service's check
  refuses it in a profile's changes; a plate's own change to one is still sliced as built.
- `contracts/scripts/make_settings_bounds.py` writes `settings-at-bounds.json` for
  `filament_settings` as for `settings` (a `nil_allowed` entry gains `nil` as accepted and
  `NIL` as refused; a `min_exclusive` entry its bound as refused).

## G-Flex PETG as an entry of the built-in default

The built-in default's filament `dgflex` (*proposed* id), name "G-Flex PETG",
`catalog_filament` `Generic PETG`, with one profile `dgflexstd`, name "Standard", purpose as
today, `layers` `"medium"` and `overrides` as PETG's Structural in the format 2 default (the
conversion of its `0.24mm Balanced Quality @BBL H2S 0.6 nozzle`, below), and `filament_overrides` holding
**every one of the 29 values the own filament profile's file replaces**, nothing left out: a
`per_variant` one as `{standard, high_flow}` from the file's two values (`nozzle_temperature`
and `nozzle_temperature_initial_layer` `{"standard": "230", "high_flow": "245"}`,
`filament_flow_ratio`, `filament_retraction_length`, `filament_wipe` with `nil` for the
standard nozzle), each other one as a string: the offered ones (`fan_min_speed` 10,
`overhang_fan_speed` 100, `additional_cooling_fan_speed` 50, `slow_down_layer_time` 4,
`filament_density`, `filament_cost`, `supertack_plate_temp` and the rest the classification
offers) and the ones the page does not offer (`filament_id` `PMPE20`, `filament_vendor`
`Polymaker`, `nozzle_temperature_range_high` 240, `temperature_vitrification`,
`filament_prime_volume`, `filament_tower_ironing_area`, `filament_velocity_adaptation_factor`,
the eight `hole_*` and `counter_*`, `impact_strength_z`, as the classification sorts them).

**Built-in default profiles may hold settings the page does not offer.** The editing design's
rule 10 allows, in the built-in default's file only, any name of `s_Preset_filament_options`
and `filament_id`; a group's differences keep to `filament_settings`. The page sends them in
the plate configuration's `filament_overrides` like any other. **The slice service accepts a
name outside `filament_settings` only with the exact value a built-in default profile holds for
it,** from its own copy of the built-in default's file in the repository (read at start; *proposed*
`slice/src/penguin_slice/default_profile_values.json`, written from the front server's file by
a fast test that fails when the two disagree), and refuses any other with
`slice.bad_filament_overrides`, so no typed text reaches Orca.

What follows: the summary's `material` is PETG and `filament_id` is `PMPE20`, as built, so the
relay's preselection, the plate-clear line, the relay's `send` line and the sends report's name
from `filament-profile-names.json` ("Polymaker G-Flex PETG") are unchanged, and `PMPE20` stays
in that table for good. The written file's `name` (and so the summary's `filament_profile`) is
`Generic PETG @BBL H2S` where it was `Polymaker G-Flex PETG @BBL H2S`, the one difference.
**Tests:** a fast test that the entry's `filament_overrides` equal the own file's `settings`,
every one of the 29; a real-Orca test slicing the sample part with the own filament profile
and with the entry on the H2S 0.6 mm High Flow nozzle, the two G-code files equal but for the
lines that name the filament profile; a hostile test that a page sending `filament_vendor`
other than `Polymaker`, or `filament_id` other than a built-in default's, is refused.

### The built-in default's profiles, converted

The editing design converts every format 1 profile by one rule
([its details](2026-12-15-editing-a-groups-configuration-design-details.md)): its Layers is
the word whose Orca print settings, in the table of layers' row for the profile's printer
profile, are the ones it named; else the word nearest in layer height (Thin on the thinner
side, Thick on the thicker); `overrides` gains every key in which the named Orca print
settings differ from the word's, at the value Orca reads (resolved through `inherits`), but
the names of `follows_nozzle`, the profile's own overrides on top. The requirement is the
outcome; the technique is the builder's. For today's built-in default, on the H2S 0.6 mm
nozzle, every profile converts exactly:

| Profile | Named | Layers | Changes carried from the named Orca print settings |
|---|---|---|---|
| PETG Structural, PETG Mount, PLA Standard, G-Flex PETG Standard | 0.24mm Balanced Quality @BBL H2S 0.6 nozzle | Medium | None: Medium's Orca print settings are those named |
| PETG Draft | 0.30mm Standard @BBL H2S 0.6 nozzle | Thick | None |
| PETG Pulley | 0.18mm Balanced Quality @BBL H2S 0.6 nozzle | Thin | None |

**Tests.** The real-Orca suite slices the sample part with each built-in default profile, as
format 1 named it and as converted, on the H2S 0.6 mm High Flow nozzle, and holds the G-code
equal but for the lines naming the profiles, for every profile without exception, Pulley
included. The G-Flex PETG equality test below still passes. A fast test in the front server converts
today's default file and asserts the table above.

The own filament profile, its folder and `flatten_orca_profiles.py`'s own-profile rules stay
while today's built-in default file is served to pages of before, and leave in the release
after the one that retires that read (the editing design's 7-day rule), never in the same
release, so the slice service and the front server need no deploy order.

## Contracts: To be built

### The table of settings (`contracts/settings-table.md`, the wider catalog's format 2)

- A new field `filament_settings`: an array of Setting entries, same fields, `section` one of
  Orca's filament pages, and three new optional fields, each with a meaning when left out:
  `nil_allowed` (boolean, default `false`: the value `"nil"` is accepted and means someone
  else's value), `nil_label` (`"printer"` or `"process"`, with `nil_allowed`), and
  `min_exclusive` (boolean, default `false`: `min` itself is refused). `min_exclusive` may
  apply to `settings` too.
- The table holds no filament values.

### The slice service's HTTP interface (`contracts/slice-http-interface.md`)

- **`GET /filament-values?alias=<alias>&printer=<Orca's printer profile>&nozzle_flow=<flow>`.**
  `200 {"format": 1, "orca_version": "2.4.2", "alias": "...", "filament_profile": "<Orca
  name>", "variants": ["Direct Drive Standard", ...], "values": {"<setting>": "<value>" |
  ["<one per variant>"]}}`: every entry of `filament_settings` plus the two range settings, a
  list in the order of `variants` for a `per_variant` setting, Orca's default where the
  profile holds none. `404 slice.unknown_filament` for an alias the catalog lacks or one with
  no filament profile for that printer type and nozzle. Example under `contracts/examples/to-be-built/`.
- **`POST /profiles/check`.** Body `{"printers": [{"printer", "nozzle_flow"}], "profiles":
  [{"path": "filaments[0].profiles[2]", "alias": "...", "overrides": {...},
  "filament_overrides": {...}}]}`. **For a save** the front server sends only the profiles the
  save adds or changes, and `printers` empty: the check then holds what is wrong whatever the
  printer, `filament_overrides` against `filament_settings` (names, the per-flow form, each
  value within the entry's own bounds) and `overrides` against `settings` (the same, and no
  name of `follows_nozzle`), and never a printer's limit. **For the Settings step**, one
  profile (the plate's changes on top) and one printer type and nozzle: the same, and, where
  the profile's alias fits that printer profile, each value against the limits of that printer
  profile the check holds (`printer_limits`, *proposed*: a key of Orca's printer profile, such
  as `machine_max_acceleration_extruding`, 12000 on the A1 0.4 nozzle, seen, paired with the
  settings it bounds; a limit enters the list only where the build finds Orca refuses or
  misprints past it; which ones is settled while building). An alias that does not fit is
  skipped there, not refused. Answers `200 {"problems": []}`, or `200 {"problems": [{"path",
  "printer", "nozzle_flow", "setting", "value", "limit", "report"}]}` (`printer` and
  `nozzle_flow` `null` for a problem found with no printer), at most 50 (*proposed*),
  `setting`, `value` and `limit` for the page's sentence. Each report is a code below or
  `slice.profiles_not_offered`, `slice.bad_overrides`, `slice.unknown_printer`,
  `slice.setting_past_printer_limit` (*proposed*; only with a printer). Body at most 512 kB
  (*proposed*). Reads no part and starts nothing; the same functions the slice path runs.

### The plate configuration (`contracts/plate-configuration.md`)

One optional field:

| Field | Type | Meaning |
|---|---|---|
| `filament_overrides` | object | Settings replacing values of the filament profile `filament`, under Orca's names, one value string each, already resolved for the plate's nozzle flow. Names of `filament_settings`, each value fitting its entry, or a name and value a built-in default profile holds (above). A `per_variant` value is written for every variant the filament profile lists. Left out: none. |

The rule "Only the process profile's values are ever replaced" becomes "Only the process
profile's and the filament profile's values are ever replaced; Orca's printer profile's never
are." Checks step 3 also checks the field. `process` must be Orca print settings of the
catalog that list the plate's printer profile, as built: no other name reaches Orca. The summary's `filament_profile` and `material`
stay the catalog filament profile's, and its `filament_id` too unless a built-in default
profile sets it (G-Flex PETG's `PMPE20`).

**How the slice service builds it.** In the slice job's scratch folder, under a file name of
its own (*proposed* `filament.json`), the filament profile's flattened catalog form with each
`filament_overrides` value written over it (a list of the profile's variant count for a
`per_variant` setting; otherwise the value in the profile's own form, a list of one where it
holds a list), by a JSON writer, every other field, `name`, `filament_settings_id` (`[""]`),
`compatible_printers` and `inherits` among them, left as the profile's. Orca slices with that
file in place of the catalog's.

New error codes (sentences follow the error report's rules):

| Code | Kind | message | remedy |
|---|---|---|---|
| `slice.bad_filament_overrides` | user | `The filament setting ${name} cannot be changed here.` (not offered) or the value's sentence as for `slice.bad_overrides` | as `slice.bad_overrides` |
| `slice.unknown_filament` | user | `PenguinSlicer does not have the filament ${alias} for this printer.` | `Choose a filament from the list.` |

`detail` names the rule broken; neither is `retryable`. A catalog filament no longer offered
(listed in the offered list) is not refused: the slice service does not read the offered list. A lost catalog
filament is refused by the wider catalog's fit check (`slice.profiles_not_offered`), after the
page has marked it.

### The configuration (`contracts/configuration.md`, the editing design's format 2)

- The entry of a profile holds `filament_overrides` (optional): each value a string, or for a
  `per_variant` setting an object with `standard` and/or `high_flow`, each a string; a flow
  left out keeps the catalog filament's. The editing design owns the entry and its rule 10.
- The annotated example's sentence "a group that needs another temperature needs another
  Orca filament profile" becomes a pointer to `filament_overrides`.

### The wizard and the front server (`contracts/wizard-front-server.md`)

- **`GET /api/filament-values`** passes the slice service's answer on. Signed in, Onshape
  group checked, repeat safe. `503 front.slice_unreachable` when the slice service cannot be reached.
- **Inside the editing design's `PUT /api/configuration`:** before writing, when the merged
  configuration adds or changes (by profile `id`, compared by value) a profile's `overrides`
  or `filament_overrides`, the front server asks `POST /profiles/check` with those profiles
  and no printer, so a save is never refused for a printer's or a nozzle's limit. A problem
  answers `422 front.configuration_invalid` with the slice service's report as the sentence
  and `where` `{"path"}`; the page prevents every such case it can cause, since it holds each
  typed value to the same bounds, so on a save from a screen it is the editing design's
  failure of the service, and on Put back from a file it is that design's sentence for a file
  refused ([the editing design's details](2026-12-15-editing-a-groups-configuration-design-details.md)).
  The slice service unreachable, or answering `404` (a slice service of before), answers `503
  front.slice_unreachable` and writes nothing. A rename, a removal and any other change are
  written without asking.
- **`POST /api/profiles/check`** (*proposed*), for the Settings step: body `{"printer",
  "nozzle_flow", "config_filament_id", "config_profile_id", "plate_overrides",
  "plate_filament_overrides"}`; the front server takes the profile from the merged
  configuration by id, puts the plate's changes on top and asks `POST /profiles/check` for
  that one printer type and nozzle. `200 {"problems": [...]}` as the slice service gave them;
  `503 front.slice_unreachable`. Signed in, Onshape group checked, repeat safe, counted with
  the page's reads.

## A profile made on the page, shipped with PenguinSlicer

- **The command** (*proposed* `python -m penguin_front profile-to-default --group <id>
  --filament <name> --profile <name>`, with `make -C front profile-to-default ARGS=...`), run by
  an agent with the state bucket's credentials, outside every suite: reads the Onshape group's
  merged configuration, takes the named profile's entry unchanged but for a new fixed id of the
  built-in default's form, and writes it into the built-in default's file under the built-in
  default's filament of the same `name` and `catalog_filament`, else as a new filament with
  that one profile (its name and catalog filament copied, a new fixed id); appends to
  `changes` the line `{"what": "profile", "how": "added", "id", "name", "filament"}` dated in
  Pacific time (so `default_version` moves), never naming the Onshape group or a person. It
  prints the change for the pull request and writes nothing else. Whoever runs it reads the
  profile's name and purpose first: a user typed them, and they reach every Onshape group.
- **Its refusals**, each a sentence on the command's output and exit status 2, nothing
  written: "The built-in default already has a profile named Low fan under PETG."; "The
  built-in default already has a filament named PETG on another catalog filament (Bambu PETG
  HF)."; "The catalog no longer holds the filament Generic PETG that Low fan prints with." (or
  "does not offer"); and "The written file would
  break a rule of the built-in default: <the rule>." after checking the result by the built-in
  default's own rules.
- **The tests** (front server, fast suite), the command's function on a built-in default in a
  temporary folder: a profile saved through `PUT` with every kind of field (a Layers word, print
  and filament changes, a per-flow value) copied **under an existing filament** and **as a new
  filament** (its name and catalog filament carried); in each
  case the written file passes the built-in default's rules and the slice service's fake check,
  its ids are new and of the default's form, `changes` gained the line and `default_version`
  moved; read through `GET ?shape=new` by an Onshape group with no differences, the plate
  configuration the page would build (`process`, `overrides`, `filament_overrides`) equals the
  source Onshape group's for each printer type the source slices for and for one it does
  not; the source Onshape group's own read shows its own entry once, and its history shows no
  PenguinSlicer entry for it; each refusal above produced on purpose.

## How a plate is sliced: where the checks live

- One function in the slice service checks a profile's changes for a printer type and nozzle
  and is called by `POST /profiles/check` and the plate configuration's step 3 (*proposed*
  beside `settings_table.validate_overrides`, which takes the array to check against).
- At save, a value equal to the catalog filament's is kept as typed; the check does not refuse
  it.
- **The Layers and the name.** A profile's Layers is one of three words. The Orca print
  settings a slice names (`process`) must be a catalog entry listing the plate's printer
  profile, which the slice service checks as built; the page chooses it from the table of
  layers, and no other name reaches Orca. The slice job's `layers` comes from the front server.
- **Where a printer's limits are checked.** Only for one printer type and nozzle: at the
  Settings step (and the Send step's change of printer) and at the slice. Never at a save,
  which holds only what is wrong whatever the printer (a value outside the table of settings'
  own bounds, a name taken).
- **Every profile of the built-in default meets the checks, a printer's limits included:** a
  fast test in the slice service runs the check function over each built-in default profile
  for every catalog printer profile and flow its catalog filament fits (beside today's check of the
  configurations' profiles). The real-Orca suite slices each built-in default profile once on
  the H2S 0.6 mm High Flow nozzle (the conversion's test above) and once each on the H2S 0.2
  mm and 0.8 mm nozzles, recording what Orca does (a slice refused shows the Preview step's
  built failure with Orca's sentence under Details, which a fast test of the page holds).

## What the printer is told at Send

- No change to the relay, the connector or the start command. `plate_fit.py` reads
  `material` and `filament_id` from the summary as today; both are the catalog filament's for
  a page-made profile, and G-Flex PETG keeps `PMPE20`, so its Send step is as built.
- The relay's line `send` is unchanged; `needs.filament_profile` is the catalog filament
  profile's short name. The log reader's `--report sends` adds the filament's and the
  profile's names from the slice job's line of the same slice (`filament_name`,
  `profile_name`, below), reading slice lines from two hours before the span (a sliced file's
  life), so "name not known" shows only when that line is lost.
- **Who supplies the names.** The page's submit of a plate (`POST /api/slices`, To be built in
  `contracts/wizard-front-server.md`) carries `config_filament_id` and `config_profile_id`; the
  front server reads the names from the Onshape group's merged configuration and writes them
  into the slice job's line, so no page text is trusted. A front server test: a submit naming a
  renamed profile's id writes the new name; an unknown id writes "name not known".

## When things fail

- The page refuses nothing the slice service would accept and accepts nothing it would
  refuse, by `settings-at-bounds.json`, so a save from a screen is never refused by the
  check: the value is refused in its row as typed ("Nozzle temperature must be at most 350,
  not 2400."). A `422 front.configuration_invalid` on a save from a screen is therefore the
  editing design's failure of the service; on Put back from a file, that design's sentence
  for a file refused. Neither ever names a printer's limit. Front server test (*proposed*
  `test_save_never_checks_printer_limits`): a save adding a profile whose value passes the
  table's bounds and exceeds the A1's limit, in an Onshape group with an H2S and an A1, is
  written, and the fake slice service was asked with `printers` empty.
- Full: the page refuses before `PUT` a serialized document over 262,144 bytes; the front
  server's rules remain the backstop.

## What is kept where

- The slice job's existing line gains `filament_overrides` (the count), `config_filament_id`,
  `filament_name`, `config_profile_id` and `profile_name` (the configuration's identifiers and
  names, named apart from Orca's `filament_id`, which the sliced file's summary and the relay's
  `needs.filament_id` keep). The editing design's history line kind `profile_settings` covers a change of
  settings. No line carries a setting's value beyond what the history already keeps.
- Sentry: a filament's and a profile's name are allowed fields, as names an Onshape group
  gives, in [the Sentry design](2026-12-15-sentry-design.md)'s fixed list; the values and
  `filament_overrides` names are not sent.

## Older pages and deploys

- The page sends `filament_overrides` only when non-empty.
- A page of before reads only today's format 1 document (the editing design), which holds no
  profile with filament changes, so it never slices such a profile's catalog filament plain;
  today's built-in default file, whose G-Flex PETG names the own filament profile, is served to
  it, and that profile stays in the catalog meanwhile.

## Limits

| Limit | Value | Where |
|---|---|---|
| profile name, purpose | 1 to 40, 1 to 120 | configuration |
| configuration document | 262,144 bytes | configuration rule 1 |
| `POST /profiles/check` body; problems in one answer | 512 kB; 50 (*proposed*) | slice service |

About 110 filament settings may be offered; a profile changing every one at about 60 bytes
each is about 7 kB, so the document's limit binds after about 35 such profiles.

## Tests, by level

Each behaviour once, at the lowest level that shows it.

- **Slice service, fast suite:**
  - the table builder on a made-up Orca source: filament settings with their pages,
    `per_variant` from the variant set, `nil_allowed` and `nil_label` from the nullable type
    and the page group, a setting classified nowhere fails, a `coString`/`coStrings` setting
    classified as offered fails, the fixed names hold, the added bounds written;
  - the check, each refusal producing its code: a name outside `filament_settings` (one
    misspelled, `filament_type`, `filament_start_gcode`), a value of the wrong form, out of
    bounds, at an exclusive bound, `nil` where not allowed, a per-flow object on a setting
    that is not `per_variant`, a lost catalog filament, an alias not fitting one printer
    profile skipped;
  - **hostile input:** into every offered filament setting, values holding a G-code line
    (`M104 S999`), Orca's template braces (`{nozzle_temperature}`), `;`, a line break, U+0085,
    U+2028, `../../etc`, a NUL and a 41-digit figure: every setting refuses each (a 39-digit
    figure is accepted only where no greatest value applies, and the slice job's time limit
    ends such a slice as an error report, which a fast test holds); the file's own name never
    changes;
  - the build: the written file equals the profile's catalog form with the overrides over it
    (a `per_variant` value repeated for each variant), `name` and `filament_settings_id`
    untouched; the summary's `filament_profile`, `material` and `filament_id` the catalog
    filament profile's;
  - `POST /profiles/check` with no printer (a value out of the table's bounds refused, a
    value past a held printer limit accepted) and for one printer type and nozzle, a name of
    `follows_nozzle` refused in a profile's changes, a value past a held printer limit
    answered with `setting`, `value` and `limit`, and `GET /filament-values` answers and
    refusals, held to their examples; `settings-at-bounds.json` over `filament_settings`.
- **Slice service, real-Orca suite:** one slice of the sample part with
  `filament_overrides` `{"nozzle_temperature": "240", "fan_max_speed": "50"}` over Generic
  PETG's H2S filament profile, asserting the file's later-layer temperature and the fan
  command; the built-in default's G-Flex PETG Standard sliced on the H2S 0.6 mm High Flow
  nozzle, asserting 245 °C; one more slice each with `filament_diameter` and
  `filament_max_volumetric_speed` at their least accepted value records what Orca does. Shows
  what no fake can: Orca takes the built file.
- **Front server, fast suite:** the save asks the fake slice service's check only for the
  triggering changes, with no printer (`test_save_never_checks_printer_limits` above); `POST
  /api/profiles/check` taking the profile by id and the plate's changes on top; the slice
  job's `layers` written from the merged configuration whatever the page sent; a profile
  `overrides` naming `layer_height` refused; writes nothing on a problem
  (`422`, path kept), on an unreachable slice service or a `404` (`503`); a rename
  and a removal never ask, nor a filament added with its empty profile; `GET
  /api/filament-values` passes through; `filament_overrides` breaking its form (a plain string
  for a `per_variant` setting among them) produces `configuration_invalid` with the path; the
  copy command's tests above; G-Flex PETG's entry against the own file; `--report sends`
  naming filament and profile from the slice job's line.
- **Wizard, fast suite:** the tabs and counts; values asked on opening advanced settings
  only, and the tab's failure state; the Filament tab's first line; ` (filament)`; the
  per-flow line shown and not shown (one variant); both nil labels; the temperature note for
  a changed value only, at and past each bound, and the ceiling's refusal; the save documents
  for new and replace, on a built-in default filament and on an added one, with and without
  filament changes, every typed value kept, the new profile's Layers, and the Replace test
  above; each Save again case; Save as profile leaving out a changed layer height with its
  line; the quiet line from the table of layers in each form (each of the three words, Thin
  as Medium, Thick as Medium), and the `process` written
  into the plate configuration; a profile's screen (dirty and valid, the Layers menu, What it
  changes in both per-flow forms, marks for lost and not offered, Drop this setting and Keep
  it, the example line with and without a printer, remove with the only profile off); its
  advanced settings (changes kept on the way back, the profile's foot then dirty, Reset, both
  per-flow fields, the refusal in the row); Add a profile; the "Also set by" list; the refusal
  before submitting; `filament_overrides` sent only when needed; the value check against
  `settings-at-bounds.json`.
- **Contracts' scripts:** `check_to_be_built.py` over the new examples;
  `check_user_words.py` over the new sentences.
- **No joined test.** The parts' agreement is held by the shared bounds file and the contract
  examples; nothing here needs real processes together to show.

## Fakes

- The wizard's fake front servers: a merged configuration with profiles holding
  `filament_overrides`, the editing design's `409` with a given newer document, `GET
  /api/filament-values` from an example and failing on demand, the table with
  `filament_settings`.
- The front server's fake slice service: `POST /profiles/check` answering a given problem
  list, `404`, or nothing; `GET /filament-values`.
- No fake of an outside system changes: Orca is real in the real-Orca suite, and the printer
  is told nothing new.

## The three lists

### 1. Stated principles the design touches

| Principle | Where stated | Conforms or amends |
|---|---|---|
| Errors: every failure an error report, each with a test | plan, standing requirements | Conforms: two new codes, each tested |
| Words: no "student", "mentor", "team" | plan | Conforms |
| Deploys: no interruption, old and new together | plan; architecture | Conforms: slice service first, optional field, page reload; the own filament profile kept while pages of before are served |
| Retrying: one policy | plan | Conforms: Save again is a press; only a lost answer is repeated |
| Supportable from the server | plan | Conforms: the slice job's line names filament and profile by id and name and counts the filament changes |
| Upstream code: taken routinely, never copied | plan | Conforms; the table's builder reads two more places of Orca's source |
| Uploaded files as hostile input | architecture, Security | Amends by extension: typed filament values reach Orca, bounded by kind; no text setting offered; no typed name reaches Orca |
| Nothing read from the state bucket can start a print | architecture, Security | Conforms |
| Inside an Onshape group no further limit | architecture, Security | Conforms |
| What reaches Sentry | Sentry design | Conforms: names an Onshape group gives are allowed, values not sent |
| What the front server does not check | configuration contract | Amends: a save asks the slice service to check profiles, inside the editing design's save |
| "Only the process profile's values are ever replaced" | plate configuration contract | Amends: the filament profile's are too |

### 2. Which adversary each mechanism defends against

| Mechanism | Adversary | Note |
|---|---|---|
| Only `filament_settings`, no text setting, values by kind, at slice | Any signed-in person, who can make an Onshape group of their own, against the slice container | Real: G-code templates go through Orca's macro processing on the server |
| The slice service names its own files and keeps the catalog's profile name | The same, against a path or a line made of typed text | Real |
| The check inside the save (the table's bounds, no printer), and on the Settings step (a printer's limits) | None; it keeps a value no Orca accepts out of the configuration, and tells the user before slicing what this printer and nozzle do not allow | Correctness |
| The check again at slice | None; documents saved before an Orca upgrade | Correctness |
| Material and filament id not offered | None; keeps the Send step's material check true | Correctness |
| Temperature ceilings and note | None; a typing slip by a user of the Onshape group | A guard against a mistake, not a defence |
| Save again on a newer document | None; two users of one Onshape group at once | Correctness |

No mechanism defends against a user of the same Onshape group.

### 3. Load-bearing assumptions about outside systems

| System | Assumption | Ground | If wrong |
|---|---|---|---|
| Orca 2.4.2 | It slices with a filament profile written as a flattened file with replaced settings over it | Seen Sun 2026-12-13 for G-Flex PETG (same form, built at release); the real-Orca test keeps it | The real-Orca test fails; nothing ships |
| Orca 2.4.2 | For a `per_variant` setting it slices with the value of the printer's nozzle variant | Seen: G-Flex PETG's 245 °C (High Flow value) in the sliced file | The page writes one value for every variant, so no wrong value prints |
| Orca 2.4.2 | Its `min`/`max` are what it accepts; a strange value inside them ends within the slice job's limits | Believed; the real-Orca test records the least diameter and flow limit | A slice fails with Orca's sentence under Details, or meets the time limit as an error report |
| Orca 2.4.2 | Its filament option names never equal a process option's | Read: one `PrintConfigDef` | The table builder fails on a name in both arrays (a test) |
| H2S | It prints a profile's filament changes as its catalog filament, the material and id being the catalog filament's | Believed: only catalog profiles printed (a 255 °C PETG file from a slot set to PolyLite PETG, Sun 2026-12-13); G-Flex PETG never printed | The printer waits for a person at the start, which the page shows; the first such print is the calibration run |
| Orca 2.4.2 | Past a limit of Orca's printer profile (an acceleration above the A1's 12000, a layer height above a 0.2 mm nozzle's 0.14) it refuses or clamps | Believed; the limits are seen in the files, what Orca's command line does past them is not (its `Print.cpp` is not fetched). The real-Orca slices on the 0.2 and 0.8 mm nozzles record it | A limit not held lets a slice fail at the Preview step with Orca's sentence under Details |
| H2S | It refuses or caps a nozzle temperature beyond its hotend's | Believed, no source | The ceiling binds first |
| Onshape, Sentry, Railway, R2 | No new assumption | — | — |

## Differences from the code as built

Everything below is built across the three stages of
[the plan](../plans/2026-12-17-before-other-groups-plan.md) (the page's part in stage 3 on Sun
2026-12-20, its choices in [the wizard's details](../../wizard/README-details.md#advanced-settings)
and the build records 3W2 and 3W3), but for the items "from the text before the mockup rounds",
which are not built, and `contracts/scripts/make_settings_bounds.py`, which now also covers the
filament settings (`filament_tries`). Stage 3's departures from this text: a lost
setting is named by Orca's name; a built-in default profile is never refused before submitting
nor marked, its settings beyond the table listed under "Also set by"; the refusal before
submitting is `wizard.plate_not_ready`, with a second sentence for a value no longer taken; the
filament values are one attempt; and the advanced settings' rows live in `setting-rows.js`, shared
by the Settings step and a profile's advanced settings. What follows is the list as written
before the build.

- `wizard/src/panel/settings-step.js`, `settings.js`, `sentences.js`: no tabs, no Save as
  profile, no filament settings, no temperature note, no ` (filament)`; the page never
  `PUT`s the configuration; no profile's screen.
- `slice/scripts/make_settings_table.py` and `classification.json`: no filament settings, no `follows_nozzle`, no
  type rule for text, no added bounds; `contracts/settings-table.md`: no `filament_settings`,
  `nil_allowed`, `nil_label` or `min_exclusive`.
- `slice/src/penguin_slice/settings_table.py`, `print_config.py`, `web.py`: no
  `filament_overrides`, no filament build at slice time, no `GET /filament-values`, no `POST
  /profiles/check`, neither of the two codes. `contracts/slice-http-interface.md`,
  `contracts/plate-configuration.md` and `contracts/error-report.md` gain them.
- `front/src/penguin_front/configuration.py`: no `filament_overrides`, no call to the check; no
  `GET /api/filament-values`; no copy command; `contracts/configuration.md` and
  `contracts/wizard-front-server.md` gain them. The log reader's `--report sends` names the
  filament profile from `filament-profile-names.json`; the slice job's line names no filament
  or profile of the configuration.
- G-Flex PETG, as listed under "The problem": the own filament profile becomes the built-in
  default's entry above, with all 29 values, fitting every printer type Generic PETG fits
  (as built, the H2S's 0.4 and 0.6 mm nozzles only), its written file named `Generic PETG @BBL
  H2S`; the own filament profiles and their build rules leave in the release after the one that
  stops serving pages of before, with the G-Flex plan's tests of the own profile; `PMPE20`
  stays in `filament-profile-names.json`. The slice service gains its copy of the built-in
  default's values for settings the page does not offer.
- `contracts/scripts/make_settings_bounds.py` covers `settings` only.
- The guides and details of the wizard, the front server and the slice service describe
  advanced settings, the configuration and the table with no filament setting; each gains this.
- The plan: the backlog entry "Profiles made and edited from advanced settings, and advanced
  settings turned off for some users" keeps only its second half once built; "Cooling for
  stronger PETG layers" keeps its experiment and loses the feature it described.
- No Layers and no table of layers exist; a profile names one set of Orca print settings, and
  `flatten_orca_profiles.py` writes no table. No check runs for a printer type and nozzle at
  the Settings step, and nothing holds a printer's limits.
- **From the text before the mockup rounds** (none built): a profile's `processes` for each
  printer type, the menu "Automatic: …" and its rule, the Profiles section saving one change
  at a time, per-flow fields only for the Onshape group's flows, "Set the standard nozzle's in
  Profiles.", the copy command's refusal for chosen Orca print settings, `/profiles/check`'s
  `processes`, a choice named "quality" (`draft`, `standard`, `fine`), now `layers`, and a
  save checked against every printer type's limits.

## Adversarial review (folded in)

This design was reviewed once on its own and twice as part of the set of six, before the
owner read it, and revised to every finding judged material; the body of both files states
the result. The records:
[the review of this design](../orchestration/before-other-teams/reviews/group-profiles-review.md),
[the review of the six as a set](../orchestration/before-other-teams/reviews/whole-set-review.md),
[the rulings that settled where the six met](../orchestration/before-other-teams/rulings-after-review.md)
and [the check of the revised set](../orchestration/before-other-teams/reviews/whole-set-check-2.md).
