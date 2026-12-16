# Profiles a group makes for itself: details for the builders

The builder's companion to [the design](2026-12-15-group-profiles-design.md), sectioned like
it; not needed for approval. It holds the code-level names, the shapes that pass between
components (written as changes "To be built" to the named contracts), figures, error codes,
the tests and fakes, and the design process's three lists. A detail marked *proposed* is the
builder's to settle; a shape between components is fixed here. Where an owner's choice bears
on a shape, the recommended form comes first and the other is named.

This design writes into shapes two sister designs own:
[editing a group's configuration](2026-12-15-editing-a-groups-configuration-design.md) (the
configuration document, its identifiers, every save, the rule when another user saved first)
and [the wider profile catalog](2026-12-15-wider-profile-catalog-design.md) (printer profiles
as `(printer, nozzle_flow)`, catalog filaments as `alias`, the table of settings' format 2,
the catalog entries answer, the rule for a process profile not chosen, lost entries). Field
names below that belong to those designs are theirs; where their revision renames one, theirs
wins and this file follows.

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
- Own filament profiles: `slice/src/penguin_slice/profiles/own/filament/*.json`, built by
  `slice/scripts/flatten_orca_profiles.py` with its refusals. Every flattened catalog file,
  G-Flex PETG's included, holds `filament_settings_id` as `[""]`.
- The configuration: `front/src/penguin_front/configuration.py`, `GET`/`PUT
  /api/configuration` (`PUT` unused by the wizard); no check against the catalog or table.
- The relay at Send: `delivery/relay/penguin_delivery_relay/plate_fit.py` (material warns,
  `filament_id` orders the preselection); the start command names only the source.

## Terms, as named in code and contracts

| Design term | Contract and code name |
|---|---|
| group's filament profile | an entry of the editing design's list of group's filament profiles (`group_filament_profiles` in its format 2) |
| configuration profile | an entry of a filament's `profiles` in the editing design's format 2 |
| parent | `catalog_filament` of a group's filament profile, a catalog filament's `alias` |
| replaced filament settings | `settings` of a group's filament profile; `filament_overrides` in a plate configuration |
| the Filament tab's settings | the table's `filament_settings` |
| nozzle flow | `nozzle_flow`, `"standard"` or `"high_flow"`, mapped from Orca's words by `print_config.NOZZLE_FLOWS` alone |

## What a user sees: the wizard

- **Tabs.** Advanced settings draws `settings` (Print settings) and `filament_settings`
  (Filament) from the table, each with its sections from `section`. Orca's option names are
  one namespace (one `PrintConfigDef`), so the plate's `changes` stays one map; the table says
  which kind each is. A stored change whose name is in neither array is dropped on opening.
- **Filament values** come from `GET /api/filament-values` for the plate's catalog filament
  and printer profile, asked when advanced settings opens (or the changes box opens a
  filament setting), kept in memory for the page's life keyed by `orca_version`, alias and
  printer profile. A failure leaves the Filament tab showing the service's two sentences with
  its controls disabled; nothing else is affected. A setting's profile value is, in order:
  the user's change; the group's filament profile's value (for the plate's nozzle flow under
  the recommended form); the answer's value.
- **Per nozzle flow** (recommended form). For a `per_variant` setting the group's filament
  profile changes for one flow only, and only when the answer lists more than one variant,
  the setting carries `Low fan changes this for the High Flow nozzle only.` (or `the standard
  nozzle`) when the plate's printer profile is on the other flow. Orca's variant names map by
  their flow word alone: `Direct Drive Standard` and `Bowden Standard` → `standard`, the two
  `High Flow` ones → `high_flow` (the X2D lists all four). A two-nozzle model's flow is the
  printing nozzle's, as the several printers design reports it. Under the other option, no
  line and one value per setting.
- **"Nil".** An entry with `nil_allowed` offers someone else's value beside a value
  (*proposed* control). `nil_allowed` comes from Orca's nullable type (`def->nullable`), not
  from the page. Its label comes from `nil_label`: `"printer"` → "Printer's value" (the
  retraction overrides), `"process"` → "Print settings' value" (the four ironing overrides).
- **The temperature note** (both options of the choice). Under `nozzle_temperature` and
  `nozzle_temperature_initial_layer`, only for a value the user changed or the group's
  filament profile replaced, when it is outside the answer's
  `nozzle_temperature_range_low` to `_high` (the parent's, for the plate's printer profile;
  the two are not offered, so never the group's): `${value} °C is outside the ${low} to
  ${high} °C that ${catalog filament} recommends.` No note when a bound is 0 or missing.
- **The changes box.** A filament setting's line is the print setting line's text followed
  by ` (filament)`.
- **Save as profile.** New sentences in `wizard/src/sentences.js`, exactly as the design
  gives them. Field limits: name 1 to 40 characters, purpose 1 to 120 (the configuration's
  rules; the contract requires `purpose`); both trimmed, control characters removed as typed.
- **What a save writes**, through the editing design's read and `PUT` with `based_on`:
  - *new profile:* a new entry in the current filament's `profiles` with a fresh `id`,
    `name`, `purpose`, `overrides` (the starting profile's with the plate's print setting
    changes on top), `processes` (the starting profile's choices, with the plate's printer
    profile set to the process profile the plate used), and `filament_profile`: the
    starting profile's when there are no filament changes, else a new group's filament
    profile (below);
  - *replace:* the same written over the current profile, keeping its `id`; with filament
    changes, into its group's filament profile when it has one (shared, changing every
    profile naming it), else into a new one;
  - *a new group's filament profile:* a fresh `id`; `name` = `${filament name} ${profile
    name}`, the first of that, `… 2`, `… 3` not used by the group's list nor equal to a
    catalog filament profile's name or alias; `catalog_filament` = the current filament's alias;
    `settings` = the starting group's filament profile's settings (if any) with the plate's
    filament changes on top, each value equal to the answer's value for the plate's printer
    profile left out; a `per_variant` value written under the plate's nozzle flow;
  - every group's filament profile no profile names any more is removed in the same write
    (recommended naming option);
  - a group on the built-in default writes its first document as the editing design says.
- **On `409 front.configuration_changed`:** the editing design's message and **Save again**.
  Save again rebuilds the same save on the newer document by `id`: a name now taken shows the
  taken-name line; a replaced profile gone turns the choice into a new profile with the old
  name; a group's filament profile gone is made anew from every filament value the page
  held (the read values plus the plate's changes), never named by an `id` that no longer
  exists. Only the retry policy's repeat of a lost answer otherwise.
- **The Profiles section** sits in the configuration area's frame. It reads the catalog
  entries answer for every printer profile the group slices for, renames, removes and
  changes `processes` by the editing design's save, and marks from the table and the entries
  answer alone: a lost parent (`lost.filaments`), a lost chosen process profile
  (`lost.processes`), one off the offered list (`offered: false`), a saved setting not in
  `filament_settings` or `settings`, or out of its entry's bounds. **Drop this setting**
  removes one name from `settings` or `overrides` in a save.
- **Before submitting,** the page refuses to submit a plate whose profile holds a saved
  setting the table lacks or a value its entry refuses, with the design's sentence (*proposed*
  `PROFILE_SETTING_LOST`); the slice service's codes are the backstop.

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
  replaced.
- **Bounds PenguinSlicer adds** (in the classification, each with its reason, written into
  the table's entries so the bounds file, the page and the slice service share them):
  `filament_diameter` and `filament_max_volumetric_speed` above 0 (`min` 0 with
  `min_exclusive`); under the recommended temperature option, `max` 350 for
  `nozzle_temperature`, `nozzle_temperature_initial_layer`, `idle_temperature` and
  `filament_tower_interface_print_temp`, 120 for the twelve plate temperatures, 70 for
  `chamber_temperature` and `chamber_minimal_temperature`. Figures behind them: Orca's
  `max_temp` 1,500; bed `max` 300; the highest `nozzle_temperature` in Bambu Lab's files 320
  (`Generic PPS @BBL X1E`), highest `nozzle_temperature_range_high` 340 (`fdm_filament_pps`),
  highest plate temperature 110 (`fdm_filament_pc`), highest chamber value 65 (in
  `chamber_temperatures`, a key Orca 2.4.2's list does not hold).
- Orca's Bambu Lab files hold keys the pinned Orca's list does not (`chamber_temperatures`,
  `filament_ramming_volumetric_speed`, `filament_pre_cooling_temperature`,
  `filament_overhang_*_speed` and others). The Filament tab cannot show them, and Orca 2.4.2
  ignores them.
- `contracts/scripts/make_settings_bounds.py` writes `settings-at-bounds.json` for
  `filament_settings` as for `settings` (a `nil_allowed` entry gains `nil` as accepted and
  `NIL` as refused; a `min_exclusive` entry its bound as refused).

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

- **`GET /filament-values?alias=<alias>&printer=<Orca printer profile>&nozzle_flow=<flow>`.**
  `200 {"format": 1, "orca_version": "2.4.2", "alias": "...", "filament_profile": "<Orca
  name>", "variants": ["Direct Drive Standard", ...], "values": {"<setting>": "<value>" |
  ["<one per variant>"]}}`: every entry of `filament_settings` plus the two range settings, a
  list in the order of `variants` for a `per_variant` setting, Orca's default where the
  profile holds none. `404 slice.unknown_filament` for an alias the catalog lacks or one with
  no filament profile for that printer profile. Example under `contracts/examples/to-be-built/`.
- **`POST /profiles/check`.** Body `{"printers": [{"printer", "nozzle_flow"}],
  "filament_profiles": [<entries, as in the configuration>], "profiles": [{"path":
  "filaments[0].profiles[2]", "alias": "...", "filament_profile": "<id>" | null,
  "processes": [{"printer", "nozzle_flow", "process"}], "overrides": {...}}]}`. The front
  server sends only the entries the save adds or changes, and every printer profile the group
  slices for. For each printer profile the entry's alias fits: the group's filament profile's
  `settings` against `filament_settings` (names, values, the per-flow form) and the name
  rules; each chosen process profile fits; `overrides` against `settings`. An alias that does
  not fit a printer profile is skipped there, not refused. Answers `200 {"problems": []}`, or
  `200 {"problems": [{"path", "printer", "report"}]}`, at most 50 (*proposed*). Each report is
  a code below or `slice.profiles_not_offered`, `slice.bad_overrides`,
  `slice.unknown_printer`. Body at most 512 kB (*proposed*). Reads no part and starts nothing;
  the same functions the slice path runs.

### The plate configuration (`contracts/plate-configuration.md`)

Three optional fields:

| Field | Type | Meaning |
|---|---|---|
| `filament_overrides` | object | Settings replacing values of the filament profile `filament`, under Orca's names, one value string each, already resolved for the plate's nozzle flow. Only names of `filament_settings`, each value fitting its entry. A `per_variant` value is written for every variant the filament profile lists. Left out: none. |
| `filament_profile_name` | string | The group's filament profile's name, for the summary's `filament_profile`, the file written for Orca and the log. 1 to 90 characters; none of U+0000 to U+001F, U+007F to U+009F, U+2028, U+2029, nor a surrogate; not equal to a catalog filament profile's name or an alias. Left out: none. |
| `filament_profile_id` | string | The group's filament profile's identifier, of the editing design's form, for the log only. With `filament_profile_name`. |

The rule "Only the process profile's values are ever replaced" becomes "Only the process
profile's and the filament profile's values are ever replaced; the printer profile's never
are." Checks step 3 also checks the three fields. The summary's `filament_profile` is
`filament_profile_name` when given, never cut at `" @"`. `material` and `filament_id` stay
the parent's.

**How the slice service builds it.** In the slice job's scratch folder, under a file name of
its own (*proposed* `filament.json`), the filament profile's flattened catalog form with each
`filament_overrides` value written over it (a list of the profile's variant count for a
`per_variant` setting; otherwise the value in the profile's own form, a list of one where it
holds a list), `name` set to `filament_profile_name` by a JSON writer, and every other field,
`filament_settings_id` (`[""]`), `compatible_printers` and `inherits` among them, left as
the profile's. Orca slices with that file in place of the catalog's.

New error codes (sentences follow the error report's rules):

| Code | Kind | message | remedy |
|---|---|---|---|
| `slice.bad_filament_overrides` | user | `The filament setting ${name} cannot be changed here.` (not offered) or the value's sentence as for `slice.bad_overrides` | as `slice.bad_overrides` |
| `slice.bad_filament_profile_name` | user | `The filament profile name ${name} cannot be used.` | `Choose another name.` |
| `slice.filament_parent_lost` | user | `PenguinSlicer can no longer slice with the filament profile ${name}.` | `Choose another profile for this plate.` |
| `slice.unknown_filament` | user | `PenguinSlicer does not have the filament ${alias} for this printer.` | `Choose a filament from the list.` |

`detail` names the rule broken; none is `retryable`. A parent taken off the offered list is
not refused: the slice service does not read the offered list.

### The configuration (`contracts/configuration.md`, the editing design's format 2)

- An entry of the editing design's list of group's filament profiles (0 to 40):

  | Field | Type | Required | Meaning |
  |---|---|---|---|
  | `id` | string | yes | The editing design's identifier form, unique among the document's group's filament profiles |
  | `name` | string | yes | As `filament_profile_name`; unique among the list |
  | `catalog_filament` | string | yes | The parent: a catalog filament's alias |
  | `settings` | object | yes | Recommended form: each value a string, or for a `per_variant` setting an object with `standard` and/or `high_flow`, each a string; a flow left out keeps the parent's. Other form: each value a string |
  | `note` | string | no | As for the document |

- A configuration profile gains `filament_profile` (optional, an `id` of that list),
  and holds `processes` (optional, at most one for each printer profile:
  `{printer, nozzle_flow, process}`), a shape the editing design owns and this design fills.
- New invalid-document rules (front server, shape only): an entry breaking its row; two
  entries of one `id` or one name; a `settings` name not 1 to 100 characters or a value not
  of the form above; a `filament_profile` naming no entry, or an entry whose
  `catalog_filament` differs from its filament's (the editing design's rule 10). The catalog
  and the table are the slice service's checks.
- The annotated example's sentence "a group that needs another temperature needs another
  Orca filament profile" becomes a pointer to the list.

### The wizard and the front server (`contracts/wizard-front-server.md`)

- **`GET /api/filament-values`** passes the slice service's answer on. Signed in, group,
  repeat safe. `503 front.slice_unreachable` when the slice service cannot be reached.
- **Inside the editing design's `PUT /api/configuration`:** before writing, when the new
  document adds or changes (by `id`, compared by value) a group's filament profile's `catalog_filament`
  or `settings`, or a profile's `filament_profile`, `overrides` or `processes`, the
  front server asks `POST /profiles/check` with those entries and the group's printer
  profiles (its printers' selected ones and those for download). A problem answers `422
  front.configuration_invalid` with the slice service's report as the sentence and `where`
  `{"path", "printer"}`. The slice service unreachable, or answering `404` (a slice service of
  before, during a rollback), answers `503 front.slice_unreachable` and writes nothing. A
  rename, a removal and any other change are written without asking.

## How a plate is sliced: where the checks live

- One function in the slice service checks a group's filament profile for a printer profile
  and is called by `POST /profiles/check` and the plate configuration's step 3 (*proposed*
  beside `settings_table.validate_overrides`, which takes the array to check against).
- At save, a value equal to the parent's is dropped by the page; the check does not refuse
  it (an own filament profile's build does, since its file is hand-written).

## What the printer is told at Send

- No change to the relay, the connector or the start command. `plate_fit.py` reads
  `material` and `filament_id` from the summary as today; both are the parent's.
- The relay's line `send` carries `needs.filament_profile`, the group's name uncut;
  `filament_profile_names.json` is unchanged.

## When things fail

- The page refuses nothing the slice service would accept and accepts nothing it would
  refuse, by `settings-at-bounds.json`. A check refusal at save shows in the dialog or the
  section with its sentence.
- Full: the page refuses before `PUT` at 40 group's filament profiles or a serialized
  document over 262,144 bytes; the front server's rules remain the backstop.

## What is kept where

- The slice job's existing line gains `filament_overrides` (the count),
  `filament_profile_name` and `filament_profile_id`. The editing design's history line kind
  `group_filament_profile` covers the list. No line carries a setting's value beyond what the
  history already keeps.
- Sentry: `filament_profile_name` and a profile's name are allowed fields, as names a group
  gives, in [the Sentry design](2026-12-15-sentry-design.md)'s fixed list; the
  values and `filament_overrides` names are not sent.

## Older pages and deploys

- The page sends `filament_overrides` only when non-empty and the two name fields only for a
  group's filament profile.
- An older page reads the editing design's format 2 without this design's fields. Needed
  from that design: its page leaves out every profile whose `filament_profile` is set, so an
  older page never offers such a profile and never slices its parent in its place. A plate
  on such a profile changes profile with today's `CONFIG_PROFILE_GONE` notice.
- Rollback: the slice service goes back first; until the front server and the page follow,
  plates with filament changes are refused `slice.bad_plate_configuration` (an unknown
  field), others slice, and saves that need the check answer `503`.

## Limits

| Limit | Value | Where |
|---|---|---|
| group's filament profiles in a configuration | 40 (the editing design's table holds it) | configuration rule, page |
| group's filament profile name | 1 to 90 characters, bound above | configuration, plate configuration |
| configuration profile name, purpose | 1 to 40, 1 to 120 | configuration |
| configuration document | 262,144 bytes | configuration rule 1 |
| `POST /profiles/check` body; problems in one answer | 512 kB; 50 (*proposed*) | slice service |

About 110 settings may be offered; a group's filament profile replacing every one at about
60 bytes each is about 7 kB, so 40 of them pass the document's limit, which then binds first.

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
    that is not `per_variant`, a lost parent, an alias not fitting one printer profile
    skipped, a name equal to a catalog name and to an alias;
  - **hostile input:** into every offered filament setting and into the name, values holding
    a G-code line (`M104 S999`), Orca's template braces (`{nozzle_temperature}`), `;`, a line
    break, U+0085, U+2028, `../../etc`, a NUL and a 41-digit figure: every setting refuses
    each (a 39-digit figure is accepted only where no greatest value applies, and the slice
    job's time limit ends such a slice as an error report, which a fast test holds); the
    name refuses the control and line-end characters and writes the rest as plain text in
    the JSON file's `name` field only; the file's own name never changes;
  - the build: the written file equals the profile's catalog form with the overrides over it
    (a `per_variant` value repeated for each variant, including an X2D profile's four), only
    `name` set, `filament_settings_id` untouched; the summary's `filament_profile` is the
    group's name uncut, `material` and `filament_id` the parent's;
  - `POST /profiles/check` for two printer profiles and `GET /filament-values` answers and
    refusals, held to their examples; `settings-at-bounds.json` over `filament_settings`.
- **Slice service, real-Orca suite:** one slice of the sample part with
  `filament_overrides` `{"nozzle_temperature": "240", "fan_max_speed": "50"}` over Generic
  PETG's H2S filament profile, asserting the file's later-layer temperature and the fan
  command, with a `filament_profile_name` holding `M104 S300 {nozzle_temperature} ;x`:
  asserts no line of the G-code starts with `M104 S300`, nothing is expanded, and records
  where the name appears (G-code comment, the 3MF's settings and XML). One more slice each
  with `filament_diameter` and `filament_max_volumetric_speed` at their least accepted value
  records what Orca does. Shows what no fake can: Orca takes the built file.
- **Front server, fast suite:** the save asks the fake slice service's check only for the
  triggering changes, with the group's printer profiles; writes nothing on a problem (`422`,
  path and printer kept), on an unreachable slice service or a `404` (`503`); a rename and a
  removal never ask; `GET /api/filament-values` passes through; the new shape rules each
  produce `configuration_invalid` with the path.
- **Wizard, fast suite:** the tabs and counts; values asked on opening advanced settings
  only, and the tab's failure state; the Filament tab's first line; ` (filament)`; the
  per-flow line shown and not shown (one variant); both nil labels; the temperature note for
  a changed value only, at and past each bound; the save documents for new and replace, with
  and without filament changes, shared, derived name taken (` 2`), orphan removed; each
  Save again case, including a group's filament profile gone; the Profiles section's
  `processes` menu with Automatic, marks for lost and not offered, Drop this setting, remove
  (only profile disabled); the refusal before submitting; the plate configuration's new
  fields sent only when needed; the value check against `settings-at-bounds.json`.
- **Contracts' scripts:** `check_to_be_built.py` over the new examples;
  `check_user_words.py` over the new sentences.
- **No joined test.** The parts' agreement is held by the shared bounds file and the contract
  examples; nothing here needs real processes together to show.

## Fakes

- The wizard's fake front servers: a format 2 configuration with group's filament profiles,
  the editing design's `409` with a given newer document, `GET /api/filament-values` from an
  example and failing on demand, the table with `filament_settings`.
- The front server's fake slice service: `POST /profiles/check` answering a given problem
  list, `404`, or nothing; `GET /filament-values`.
- No fake of an outside system changes: Orca is real in the real-Orca suite, and the printer
  is told nothing new.

## The three lists

### 1. Stated principles the design touches

| Principle | Where stated | Conforms or amends |
|---|---|---|
| Errors: every failure an error report, each with a test | plan, standing requirements | Conforms: four new codes, each tested |
| Words: no "student", "mentor", "team" | plan | Conforms |
| Deploys: no interruption, old and new together | plan; architecture | Conforms: slice service first, optional fields, page reload; the document's format is the editing design's |
| Retrying: one policy | plan | Conforms: Save again is a press; only a lost answer is repeated |
| Supportable from the server | plan | Conforms: the slice job's line names the group's filament profile by id and name and counts its overrides |
| Upstream code: taken routinely, never copied | plan | Conforms; the table's builder reads two more places of Orca's source |
| Uploaded files as hostile input | architecture, Security | Amends by extension: typed filament values reach Orca, bounded by kind; no text setting offered; the name bounded and written by the slice service |
| Nothing read from the state bucket can start a print | architecture, Security | Conforms |
| Inside a group no further limit | architecture, Security | Conforms |
| What reaches Sentry | Sentry design | Conforms: names a group gives are allowed, values not sent |
| What the front server does not check | configuration contract | Amends: a save asks the slice service to check profiles, inside the editing design's save |
| "Only the process profile's values are ever replaced" | plate configuration contract | Amends: the filament profile's are too |

### 2. Which adversary each mechanism defends against

| Mechanism | Adversary | Note |
|---|---|---|
| Only `filament_settings`, no text setting, values by kind, at slice | Any signed-in person, who can make a group of their own, against the slice container | Real: G-code templates go through Orca's macro processing on the server |
| The name's bound, written only into `name` by a JSON writer | The same | Real |
| The slice service names its own files | The same, against a path made of typed text | Real |
| The check inside the save | None; it tells the user at save, for every printer profile | Correctness |
| The check again at slice | None; documents saved before an Orca upgrade | Correctness |
| Name not a catalog name | None; keeps the log and the report of sends unambiguous | Correctness |
| Material not offered | None; keeps the Send step's material check true | Correctness |
| Temperature ceilings (recommended) and note | None; a typing slip by a user of the group | A guard against a mistake, not a defence |
| Save again on a newer document | None; two users of one group at once | Correctness |

No mechanism defends against a user of the same group.

### 3. Load-bearing assumptions about outside systems

| System | Assumption | Ground | If wrong |
|---|---|---|---|
| Orca 2.4.2 | It slices with a filament profile written as a flattened file with replaced settings over it | Seen Sun 2026-12-13 for G-Flex PETG (same form, built at release); the real-Orca test keeps it | The real-Orca test fails; nothing ships |
| Orca 2.4.2 | A `name` other than the catalog's, with `filament_settings_id` `[""]`, is accepted | Believed; the real-Orca test shows it | The real-Orca test fails; the build sets the name differently |
| Orca 2.4.2 | For a `per_variant` setting it slices with the value of the printer's nozzle variant | Seen: G-Flex PETG's 245 °C (High Flow value) in the sliced file | The page writes one value for every variant, so no wrong value prints |
| Orca 2.4.2 | Its `min`/`max` are what it accepts; a strange value inside them ends within the slice job's limits | Believed; the real-Orca test records the least diameter and flow limit | A slice fails with Orca's sentence under Details, or meets the time limit as an error report |
| Orca 2.4.2 | It copies the name into the G-code as a comment and into the 3MF's settings, escaped | Believed; the G-code writer is not in the fetched source | The name's bound keeps it one line; the real-Orca test records where it goes |
| Orca 2.4.2 | Its filament option names never equal a process option's | Read: one `PrintConfigDef` | The table builder fails on a name in both arrays (a test) |
| Orca's profiles | Bowden variants share their flow's values in practice | Believed; only the X2D lists them | The page writes the flow's value to both; a Bowden-specific value is lost on the X2D |
| H2S | It prints a group's filament profile as its parent, the material and id being the parent's | Believed: only catalog profiles printed (a 255 °C PETG file from a slot set to PolyLite PETG, Sun 2026-12-13); G-Flex PETG never printed | The printer waits for a person at the start, which the page shows; the first such print is the calibration run |
| H2S | It refuses or caps a nozzle temperature beyond its hotend's | Believed, no source | Under the recommended option the ceiling binds first; under a note only, a slip reaches the hotend |
| Onshape, Sentry, Railway, R2 | No new assumption | — | — |

## Differences from the code as built

- `wizard/src/panel/settings-step.js`, `settings.js`, `sentences.js`: no tabs, no Save as
  profile, no filament settings, no temperature note, no ` (filament)`; the page never
  `PUT`s the configuration; no Profiles section.
- `slice/scripts/make_settings_table.py` and `classification.json`: print settings only, no
  type rule for text, no added bounds; `contracts/settings-table.md`: no `filament_settings`,
  `nil_allowed`, `nil_label` or `min_exclusive`.
- `slice/src/penguin_slice/settings_table.py`, `print_config.py`, `web.py`: no
  `filament_overrides`, no name fields, no filament build at slice time, no `GET
  /filament-values`, no `POST /profiles/check`, none of the four codes; `plate_needs` cuts
  every name at `" @"`. `contracts/slice-http-interface.md`, `contracts/plate-configuration.md`
  and `contracts/error-report.md` gain them.
- `front/src/penguin_front/configuration.py`: no group's filament profiles, no call to the
  check; no `GET /api/filament-values`; `contracts/configuration.md` and
  `contracts/wizard-front-server.md` gain them.
- `contracts/scripts/make_settings_bounds.py` covers `settings` only.
- The guides and details of the wizard, the front server and the slice service describe
  advanced settings, the configuration and the table as print settings only; each gains this.
- The plan: the backlog entry "Profiles made and edited from advanced settings, and advanced
  settings turned off for some users" keeps only its second half once built; "Cooling for
  stronger PETG layers" keeps its experiment and loses the feature it described.

## Adversarial review (folded in)

This design was reviewed once on its own and twice as part of the set of six, before the
owner read it, and revised to every finding judged material; the body of both files states
the result. The records:
[the review of this design](../orchestration/before-other-teams/reviews/group-profiles-review.md),
[the review of the six as a set](../orchestration/before-other-teams/reviews/whole-set-review.md),
[the rulings that settled where the six met](../orchestration/before-other-teams/rulings-after-review.md)
and [the check of the revised set](../orchestration/before-other-teams/reviews/whole-set-check-2.md).
